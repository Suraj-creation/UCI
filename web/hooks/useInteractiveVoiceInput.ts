"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ExplanationCoordinator } from "@/features/chat/model/explanation";
import { createInteractiveVoiceIntents, type InteractiveCaptureIntent, type InteractiveRequestTemplate, type RecognizedVoiceQuestion, type VoiceQuestionRetention } from "@/features/chat/model/interactive-voice";
import { sameRetentionScope, retentionScopeKey, type RetentionScope } from "@/features/chat/model/retained-input";
import type { SelectionTutorContext } from "@/lib/selection-tutor";
import { openInteractiveVoiceCapture, type InteractiveVoiceCapture } from "@/lib/interactive-voice-capture";
import type { createExplanationPolicyMonitor } from "@/lib/explanation-policy";
import { apiFetch, apiUrl } from "@/lib/api";
import { RECOVERY_PRINCIPAL_CHANGED } from "@/lib/recovery-principal";

type VoiceState = "off" | "authorizing" | "permission" | "listening" | "capturing" | "transcribing" | "routing" | "waiting" | "failed";
export type VoiceQuestion = Readonly<Omit<RecognizedVoiceQuestion, "status"> & {
  status: RecognizedVoiceQuestion["status"] | "routing" | "retained" | "unconfirmed";
}>;
type Options = {
  enabled: boolean; coordinator: ExplanationCoordinator; currentScope(): RetentionScope | null;
  source(): { selection: SelectionTutorContext; language: string; requestTemplate?: InteractiveRequestTemplate } | null;
  policy: Pick<ReturnType<typeof createExplanationPolicyMonitor>, "authorize" | "registerCapture">;
  capture?: typeof openInteractiveVoiceCapture;
  transcribe?(clip: Blob, signal: AbortSignal): Promise<string>;
  /** Acknowledges full immutable local retention, not server admission or playback. */
  retain(question: RecognizedVoiceQuestion, guard: { signal: AbortSignal; isCurrent(): boolean }): VoiceQuestionRetention | Promise<VoiceQuestionRetention>;
};
type Arm = { abort: AbortController; scope: RetentionScope; experienceId: string; rootSessionId: string;
  capture: InteractiveVoiceCapture | null; intent: InteractiveCaptureIntent | null; releasePolicy(): void };
type Transcription = { abort: AbortController; capture: InteractiveCaptureIntent; valid: boolean };

async function transcribeClip(clip: Blob, signal: AbortSignal): Promise<string> {
  const form = new FormData(); form.append("file", clip, "question.wav");
  const response = await apiFetch(apiUrl("/api/voice/stt"), { method: "POST", body: form, signal });
  if (!response.ok) throw new Error("transcription_failed");
  const data: unknown = await response.json();
  if (!data || typeof data !== "object" || !("text" in data) || typeof data.text !== "string") throw new Error("transcription_failed");
  return data.text;
}

/** Explicit foreground voice adapter; physical S-VOICE qualification is tracked separately. */
export function useInteractiveVoiceInput(options: Options) {
  const latest = useRef(options); latest.current = options;
  const mounted = useRef(false), arm = useRef<Arm | null>(null);
  const tasks = useRef(new Set<Transcription>());
  const [state, setState] = useState<VoiceState>("off"), [error, setError] = useState<string | null>(null);
  const [questions, setQuestions] = useState<readonly VoiceQuestion[]>([]);
  const intents = useMemo(() => createInteractiveVoiceIntents({ coordinator: options.coordinator,
    currentScope: () => latest.current.currentScope() }), [options.coordinator]);
  const ownsArm = useCallback((owner: Arm) => {
    const snapshot = latest.current.coordinator.getSnapshot();
    return mounted.current && arm.current === owner && !owner.abort.signal.aborted
      && latest.current.enabled && sameRetentionScope(latest.current.currentScope(), owner.scope)
      && snapshot.enabled && !snapshot.modeExited && snapshot.experience?.id === owner.experienceId
      && snapshot.experience.mode === "interactive" && snapshot.experience.rootSessionId === owner.rootSessionId;
  }, []);
  const disarm = useCallback((failure?: string) => {
    const owner = arm.current; arm.current = null;
    owner?.releasePolicy(); owner?.abort.abort(); owner?.capture?.stop();
    for (const task of tasks.current) { task.valid = false; task.abort.abort(); }
    tasks.current.clear();
    if (mounted.current) { setState(failure ? "failed" : "off"); setError(failure ?? null); }
  }, []);
  const receiveClip = useCallback(async (owner: Arm, capture: InteractiveCaptureIntent, clip: Blob) => {
    if (!ownsArm(owner) || !intents.isCurrent(capture) || !clip.size) return;
    const task: Transcription = { abort: new AbortController(), capture, valid: true };
    let handoffStarted = false;
    tasks.current.add(task);
    const timeout = setTimeout(() => {
      task.valid = false; task.abort.abort();
      if (ownsArm(owner) && intents.isCurrent(capture)) disarm("transcription_timeout");
    }, 15000);
    try {
      if (!await latest.current.policy.authorize(task.abort.signal) || !ownsArm(owner) || !intents.isCurrent(capture)) return;
      setState("transcribing");
      const text = await (latest.current.transcribe ?? transcribeClip)(clip, task.abort.signal);
      if (!ownsArm(owner)) return;
      const recognized = intents.recognize(capture, text);
      if (!recognized) {
        if (task.valid && intents.isCurrent(capture)) { setState("listening"); setError("no_speech"); }
        return;
      }
      const question: RecognizedVoiceQuestion = task.valid ? recognized : { ...recognized, status: "superseded" };
      setQuestions(previous => [...previous.filter(item => item.capture.id !== capture.id), question]);
      if (question.status === "superseded") return;
      const isCurrent = () => ownsArm(owner) && task.valid && !task.abort.signal.aborted && intents.isCurrent(capture);
      if (!isCurrent()) return;
      // The receiving adapter must recheck after routing awaits and freeze I2's final request.
      handoffStarted = true;
      setQuestions(previous => previous.map(item => item.capture.id === capture.id ? { ...item, status: "routing" } : item));
      setState("routing");
      const retained = await latest.current.retain(question, { signal: task.abort.signal, isCurrent });
      // Stop may race with a local commit. Record its receipt without rearming
      // or unlocking a question whose immutable request is now owned by I2.
      if (!mounted.current || !sameRetentionScope(latest.current.currentScope(), capture.scope)) return;
      setQuestions(previous => previous.map(item => item.capture.id === capture.id
        ? { ...item, status: retained.accepted ? "retained" : intents.isCurrent(capture) ? "current" : "superseded" } : item));
      if (!ownsArm(owner) || !task.valid || task.abort.signal.aborted) return;
      if (!retained.accepted) {
        if (intents.isCurrent(capture)) disarm("question_unretained");
        else setState(previous => previous === "routing" ? "listening" : previous);
        return;
      }
      setState(retained.isCurrent() ? "waiting" : "listening"); setError(null);
    } catch {
      if (handoffStarted && mounted.current && sameRetentionScope(latest.current.currentScope(), capture.scope)) {
        setQuestions(previous => previous.map(item => item.capture.id === capture.id ? { ...item, status: "unconfirmed" } : item));
        if (ownsArm(owner) && task.valid && !task.abort.signal.aborted) {
          if (intents.isCurrent(capture)) disarm("retention_unconfirmed");
          else setState(previous => previous === "routing" ? "listening" : previous);
        }
      } else if (ownsArm(owner) && task.valid && intents.isCurrent(capture)) disarm("transcription_failed");
    } finally { clearTimeout(timeout); tasks.current.delete(task); }
  }, [disarm, intents, ownsArm]);
  const start = useCallback(async () => {
    if (arm.current || !mounted.current || !latest.current.enabled || document.visibilityState === "hidden") return;
    const snapshot = latest.current.coordinator.getSnapshot(), scope = latest.current.currentScope();
    if (!scope || !snapshot.enabled || snapshot.modeExited || snapshot.experience?.mode !== "interactive"
      || snapshot.experience.scope !== retentionScopeKey(scope)) return;
    const owner: Arm = { abort: new AbortController(), scope: Object.freeze({ ...scope }),
      experienceId: snapshot.experience.id, rootSessionId: snapshot.experience.rootSessionId,
      capture: null, intent: null, releasePolicy: () => {} };
    arm.current = owner; setState("authorizing"); setError(null);
    try {
      if (!await latest.current.policy.authorize(owner.abort.signal)) { if (ownsArm(owner)) disarm("policy_unavailable"); return; }
      if (!ownsArm(owner)) return;
      owner.releasePolicy = latest.current.policy.registerCapture(() => { if (arm.current === owner) disarm("policy_unavailable"); });
      if (!ownsArm(owner)) return;
      setState("permission");
      const acquired = await (latest.current.capture ?? openInteractiveVoiceCapture)({ signal: owner.abort.signal,
        onOnset() {
          if (!ownsArm(owner)) return false;
          const source = latest.current.source();
          const capture = source && intents.begin(source);
          if (!capture || !ownsArm(owner)) return false;
          for (const task of tasks.current) { task.valid = false; task.abort.abort(); }
          owner.intent = capture; setState("capturing"); setError(null); return true;
        },
        onClip(clip) { const capture = owner.intent; owner.intent = null; if (capture) void receiveClip(owner, capture, clip); },
        onDiscard() { owner.intent = null; if (ownsArm(owner)) { setState("listening"); setError("no_speech"); } },
        onFailure(code) { if (ownsArm(owner)) disarm(code); },
      });
      if (!ownsArm(owner)) { acquired.stop(); return; }
      owner.capture = acquired; setState("listening");
    } catch (failure) {
      if (ownsArm(owner)) disarm(failure instanceof DOMException && failure.name === "NotAllowedError"
        ? "microphone_denied" : failure instanceof DOMException && failure.name === "NotFoundError" ? "microphone_missing" : "capture_failed");
    }
  }, [disarm, intents, ownsArm, receiveClip]);
  useEffect(() => {
    mounted.current = true;
    const observe = () => {
      const snapshot = options.coordinator.getSnapshot(), owner = arm.current;
      if (owner && (!ownsArm(owner) || !snapshot.enabled || snapshot.modeExited
        || ["paused", "stopped", "failed"].includes(snapshot.phase))) disarm();
    };
    const unsubscribe = options.coordinator.subscribe(observe);
    const disconnect = () => disarm();
    const background = () => { if (document.visibilityState === "hidden") disarm(); };
    const principalChanged = () => { disarm(); setQuestions([]); };
    window.addEventListener("offline", disconnect); window.addEventListener("pagehide", disconnect);
    document.addEventListener("visibilitychange", background);
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, principalChanged);
    return () => { mounted.current = false; unsubscribe(); disarm();
      window.removeEventListener("offline", disconnect); window.removeEventListener("pagehide", disconnect);
      document.removeEventListener("visibilitychange", background);
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, principalChanged); };
  }, [disarm, options.coordinator, ownsArm]);
  const scope = options.currentScope(), scopeKey = scope ? retentionScopeKey(scope) : "";
  useEffect(() => { if (!options.enabled || arm.current && !ownsArm(arm.current)) disarm(); }, [disarm, options.enabled, ownsArm, scopeKey]);
  const editQuestion = useCallback((id: string, text: string) => setQuestions(previous => previous.map(question =>
    question.capture.id === id && question.status !== "retained" && question.status !== "unconfirmed" && question.status !== "routing"
      ? { ...question, text } : question)), []);
  return { state, error, start, stop: disarm, editQuestion,
    questions: questions.filter(question => scope && sameRetentionScope(scope, question.capture.scope)),
    microphoneActive: arm.current !== null,
  };
}
