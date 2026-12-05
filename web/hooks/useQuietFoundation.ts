"use client";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import type { StartTurnCommand } from "@/contracts/generated/turn-protocol";
import type { ExplanationCoordinator, ExplanationTarget, RenderReceipt } from "@/features/chat/model/explanation";
import { isCurrentExplanationJob } from "@/features/chat/model/explanation";
import type { ExplanationPorts } from "@/features/chat/components/ExplanationBridge";
import { ExplanationCheckpointClient } from "@/features/chat/transport/ExplanationCheckpointClient";
import { ExplanationNarrationClient, type AcceptedNarration, type NarrationRequest } from "@/features/chat/transport/ExplanationNarrationClient";
import { audioPolicyEnabled, createExplanationPolicyMonitor, type ExplanationPolicy } from "@/lib/explanation-policy";
import { normalizeSelectedText, type SelectionTutorContext } from "@/lib/selection-tutor";
import type { QuizFollowupTabContext } from "@/context/QuizFollowupContext";
import type { RecognizedVoiceQuestion, VoiceQuestionRetention } from "@/features/chat/model/interactive-voice";
import type { StartTurnMessage } from "@/features/chat/model/protocol";
import { getLessonCapabilities } from "@/lib/session-api";
import { recoveryPrincipal, RECOVERY_PRINCIPAL_CHANGED } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";
import { type RetentionScope, retentionScopeKey } from "@/features/chat/model/retained-input";
import { sha256 } from "@/lib/narration-audio";
import { sliceByCodePoints, unitHash, type LessonUnit } from "@/lib/lesson-units";
import { randomUuid } from "@/lib/random-uuid";
import { ExplanationFailure } from "@/lib/explanation-errors";
import { speechPlayback } from "@/lib/speech-playback";
import { useExplainerPlayback } from "./useExplainerPlayback";
import { parseExplanationCheckpoint, type ExplanationCheckpoint } from "@/features/chat/model/explanation-checkpoint";
type Intent = NonNullable<StartTurnCommand["explanation_intent"]>;
type AudioMode = "quiet" | "interactive";
type VoicePorts = {
  source(): { selection: SelectionTutorContext; language: string } | null;
  retain(question: RecognizedVoiceQuestion, context: QuizFollowupTabContext, request: StartTurnMessage,
    guard: { signal: AbortSignal; isCurrent(): boolean }): VoiceQuestionRetention;
  recover(question: RecognizedVoiceQuestion, context: QuizFollowupTabContext, request: StartTurnMessage,
    guard: { signal: AbortSignal; isCurrent(): boolean }): VoiceQuestionRetention;
};
export type QuietDisplayedBatch = { messageId: number; questionMessageId: number; questionIntent?: Intent;
  rawContent: string; units: readonly LessonUnit[]; turnId: string; completed: boolean; language?: string };
const currentBrowserScope = (): RetentionScope | null => {
  const principal = recoveryPrincipal(); return principal ? { principal, workspaceId: activeWorkspaceId() } : null;
};
function saved(coordinator: ExplanationCoordinator, signal: AbortSignal): Promise<boolean> {
  return new Promise(resolve => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    const finish = (value: boolean) => { unsubscribe(); if (timer) clearTimeout(timer); signal.removeEventListener("abort", abort); resolve(value); };
    const check = () => { const s = coordinator.getSnapshot();
      if (signal.aborted || !s.enabled || s.modeExited || s.persistence === "conflict" || s.persistence === "unavailable") finish(false);
      else if (s.checkpointRevision >= 1 && s.persistence === "saved") finish(true);
    };
    const abort = () => finish(false); const unsubscribe = coordinator.subscribe(check);
    timer = setTimeout(() => finish(false), 15000); signal.addEventListener("abort", abort, { once: true }); check();
  });
}
/** I4 Home integration. Pending mode is local until its exact persisted batch commits. */
export function useQuietFoundation(options: { coordinator: ExplanationCoordinator; sessionId: string | null; workspaceId: string;
  mode?: AudioMode;
  availableModes?: readonly AudioMode[];
  available?: boolean; checkpoint?: unknown;
  currentScope?(): RetentionScope | null; fetchPolicy?(options: { fresh: true; signal: AbortSignal }): Promise<ExplanationPolicy>;
  continueBatch?(messageId: number, intent: Intent, mode: AudioMode, isCurrent: () => boolean): boolean | void | Promise<boolean | void> }) {
  const { coordinator } = options;
  const latest = useRef(options); latest.current = options;
  const snapshot = useSyncExternalStore(coordinator.subscribe, coordinator.getSnapshot, coordinator.getSnapshot);
  const playback = useExplainerPlayback(coordinator);
  const [armed, setArmed] = useState(false);
  const activation = useRef(0);
  const preparing = useRef<AbortController | null>(null);
  const cancelPreparation = useCallback(() => { activation.current++; preparing.current?.abort(); }, []);
  const restored = useRef<ExplanationCheckpoint | null>(null);
  const pending = useRef<{ intent: Intent; mode: AudioMode; scope: RetentionScope; generation: number; epoch: number; release(): void } | null>(null);
  const runtime = useRef<{ scope: RetentionScope; client: ExplanationNarrationClient; policy: ReturnType<typeof createExplanationPolicyMonitor> } | null>(null);
  const batches = useRef(new Map<string, { receipt: RenderReceipt; request: NarrationRequest }>());
  const narrations = useRef(new Map<string, AcceptedNarration>());
  const audio = useRef(new Map<string, Awaited<ReturnType<ExplanationNarrationClient["synthesize"]>>>());
  const homeSelections = useRef(new Map<string, { selection: SelectionTutorContext; language: string }>());
  const voicePorts = useRef<VoicePorts | null>(null);
  const setVoicePorts = useCallback((value: VoicePorts | null) => { voicePorts.current = value; }, []);
  const questionRetirement = useRef<((signal: AbortSignal) => Promise<boolean>) | null>(null);
  const setQuestionRetirement = useCallback((retire: typeof questionRetirement.current) => { questionRetirement.current = retire; }, []);
  const currentScope = useCallback(() => (latest.current.currentScope ?? currentBrowserScope)(), []);
  const fetchPolicy = useCallback((request: { fresh: true; signal: AbortSignal }) =>
    (latest.current.fetchPolicy ?? getLessonCapabilities)(request), []);
  const prepareStart = useCallback(async (requestedMode?: AudioMode): Promise<Intent | null> => {
    const mode = requestedMode ?? latest.current.mode ?? "quiet";
    preparing.current?.abort();
    const generation = ++activation.current;
    coordinator.dispatch({ type: "STOP" });
    const startingEpoch = coordinator.getSnapshot().epoch;
    pending.current?.release(); pending.current = null; setArmed(false);
    const scope = currentScope(); if (!scope) return null;
    const controller = new AbortController();
    preparing.current = controller;
    const previous = runtime.current;
    try {
      if (questionRetirement.current && !await questionRetirement.current(controller.signal)) return null;
      if (previous && !await previous.client.retire(controller.signal)) return null;
    } catch { return null; }
    if (generation !== activation.current || runtime.current !== previous || coordinator.getSnapshot().epoch !== startingEpoch) return null;
    if (controller.signal.aborted) return null;
    const deadline = setTimeout(() => controller.abort(), 2000);
    let policy: ExplanationPolicy;
    try { policy = await Promise.race([fetchPolicy({ fresh: true, signal: controller.signal }), new Promise<never>((_, reject) => {
      controller.signal.addEventListener("abort", () => reject(new DOMException("Policy deadline", "AbortError")), { once: true });
    })]); } catch { return null; } finally { clearTimeout(deadline); }
    if (generation !== activation.current || coordinator.getSnapshot().epoch !== startingEpoch || !audioPolicyEnabled(policy, mode) || retentionScopeKey(currentScope() ?? { principal: "", workspaceId: "" }) !== retentionScopeKey(scope)) return null;
    runtime.current?.client.dispose(); runtime.current?.policy.dispose();
    const intent: Intent = { experience_id: randomUuid(), intent_id: randomUuid(), epoch: 1 };
    runtime.current = { scope, client: new ExplanationNarrationClient({ scope, currentScope }),
      policy: createExplanationPolicyMonitor({ coordinator, fetchPolicy: async request => {
        if (retentionScopeKey(currentScope() ?? { principal: "", workspaceId: "" }) !== retentionScopeKey(scope)) throw new Error("Scope changed");
        const policy = await fetchPolicy(request);
        if (retentionScopeKey(currentScope() ?? { principal: "", workspaceId: "" }) !== retentionScopeKey(scope)) throw new Error("Scope changed");
        return policy;
      } }) };
    const selected = { intent, mode, scope, generation, epoch: coordinator.getSnapshot().epoch, release: speechPlayback.holdTeaching({}) };
    pending.current = selected;
    setArmed(true);
    coordinator.dispatch({ type: "POLICY_CHANGED", enabled: true });
    if (pending.current !== selected || generation !== activation.current) return null;
    selected.epoch = coordinator.getSnapshot().epoch;
    return intent;
  }, [coordinator, currentScope, fetchPolicy]);
  const onDisplayed = useCallback(async (batch: QuietDisplayedBatch) => {
    const sessionId = latest.current.sessionId;
    if (!sessionId || !batch.completed || !Number.isInteger(batch.messageId) || batch.messageId <= 0
      || !Number.isInteger(batch.questionMessageId) || batch.questionMessageId <= 0 || !batch.turnId || !batch.units.length
      || batch.units.length > 128 || batch.units.some(unit => unit.kind === "next")) return;
    const active = runtime.current, selected = pending.current;
    if (!active || retentionScopeKey(currentScope() ?? { principal: "", workspaceId: "" }) !== retentionScopeKey(active.scope)) return;
    const experienceId = selected?.intent.experience_id ?? coordinator.getSnapshot().experience?.id;
    const restoration = restored.current;
    if (restoration && restoration.batch?.messageId !== String(batch.messageId)) return;
    const questionIntent = batch.questionIntent ?? (restoration ? { experience_id: restoration.experience_id,
      intent_id: `restore-${batch.messageId}`, epoch: Math.max(1, coordinator.getSnapshot().epoch) } : null);
    if (!questionIntent || questionIntent.experience_id !== experienceId) return;
    if (selected && questionIntent.intent_id !== selected.intent.intent_id) return;
    const before = coordinator.getSnapshot();
    if (!selected && !restoration && (before.pending !== "REQUEST_BATCH" || before.current?.intentId !== questionIntent.intent_id
      || before.batch?.messageId === String(batch.messageId))) return;
    const contentRevision = await sha256(batch.rawContent);
    const after = coordinator.getSnapshot();
    if (runtime.current !== active || selected && pending.current !== selected || coordinator.getSnapshot().modeExited && !selected
      || restoration && (restored.current !== restoration || restoration.batch?.contentRevision !== contentRevision)
      || !selected && !restoration && (after.epoch !== before.epoch || after.intentId !== before.intentId
        || after.current?.jobId !== before.current?.jobId || after.pending !== "REQUEST_BATCH")) return;
    if (selected) {
      coordinator.dispatch({ type: "START_AUDIO", experience: { v: 1, id: experienceId!, scope: retentionScopeKey(active.scope), rootSessionId: sessionId, mode: selected.mode } });
      selected.release(); pending.current = null;
      setArmed(false);
    }
    const state = coordinator.getSnapshot();
    if (state.batch?.contentRevision === contentRevision && state.batch.messageId === String(batch.messageId) && !restored.current) return;
    if (!state.enabled || !state.experience || state.experience.rootSessionId !== sessionId || state.modeExited) return;
    const targets: ExplanationTarget[] = batch.units.map(unit => {
      const revision = unitHash(sliceByCodePoints(batch.rawContent, unit.start, unit.end));
      return { kind: "home_unit", key: `${sessionId}:${batch.messageId}:${unit.id}`, revision,
        source: { sessionId, messageId: String(batch.messageId), unitId: unit.id, revision } };
    });
    const rendered = { sessionId, messageId: String(batch.messageId), turnId: batch.turnId, contentRevision,
      unitContract: "lu1" as const, displayedUnitIds: batch.units.map(unit => unit.id) };
    batches.current.clear(); narrations.current.clear(); audio.current.clear();
    homeSelections.current.clear();
    for (const [index, target] of targets.entries()) {
      const unit = batch.units[index], text = sliceByCodePoints(batch.rawContent, unit.start, unit.end);
      homeSelections.current.set(target.key, { language: batch.language || "en", selection: {
        selectedText: Array.from(normalizeSelectedText(text)).slice(0, 500).join(""),
        parentSessionId: sessionId, sourceMessageId: batch.messageId, sourceMessageText: batch.rawContent,
        sourceMessageRole: "assistant", unitContract: "lu1", unitId: unit.id, unitHash: target.source.revision,
      } });
    }
    for (const target of targets) batches.current.set(target.key, {
      receipt: { outcome: "completed", persisted: true, displayed: true, target, batch: rendered, targets },
      request: { v: 1, source_message_id: batch.messageId, source_revision: contentRevision, unit_id: target.source.unitId,
        unit_hash: target.revision, branch_leaf_message_id: batch.messageId, question_message_id: batch.questionMessageId,
        language: batch.language || "en", prompt_version: "narration-v1", delivery_role: "full" },
    });
    if (restored.current) {
      const checkpoint = restored.current; restored.current = null;
      coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint, experience: state.experience,
        verification: { batch: rendered, targets } });
      return;
    }
    coordinator.dispatch({ type: "SELECT_TARGET", target: targets[0], intentId: questionIntent.intent_id, view: "home" });
  }, [coordinator, currentScope]);
  const checkpointPorts = useMemo(() => {
    const client = new ExplanationCheckpointClient({ currentScope });
    return { currentScope, write: client.write.bind(client) };
  }, [currentScope]);
  const ports = useMemo<ExplanationPorts>(() => ({
    ...playback,
    async authorize(signal) {
      const active = runtime.current;
      if (!active) return false;
      if (!await saved(coordinator, signal)) {
        if (!signal.aborted && coordinator.getSnapshot().enabled) throw new ExplanationFailure("checkpoint_unavailable");
        return false;
      }
      return active.policy.authorize(signal);
    },
    async execute(work, context) {
      const active = runtime.current;
      if (!active || context.signal.aborted) return;
      if (work.type === "PREPARE_TARGET") {
        const entry = batches.current.get(work.target.key);
        if (!entry || entry.receipt.target.revision !== work.target.revision) throw new Error("Displayed source unavailable");
        context.emit({ type: "RENDER_READY", receipt: entry.receipt });
      } else if (work.type === "REQUEST_NARRATION") {
        const entry = batches.current.get(work.target.key);
        if (!entry) throw new Error("Displayed source unavailable");
        const value = await active.client.request({ sessionId: work.target.kind === "exploration_answer" ? work.target.answer.sessionId : work.target.source.sessionId, target: work.target,
          request: { ...entry.request, delivery_role: work.deliveryRole }, intentId: work.token.intentId }, context.signal);
        narrations.current.set(value.narration.id, value); context.emit({ type: "NARRATION_READY", narration: value.narration });
      } else if (work.type === "SYNTHESIZE") {
        const value = narrations.current.get(work.narration.id); if (!value) throw new Error("Narration unavailable");
        const verified = await active.client.synthesize(value, context.signal);
        audio.current.clear(); audio.current.set(work.narration.id, verified);
        context.emit({ type: "AUDIO_READY", audioRef: work.narration.id, receipt: verified.receipt });
      } else if (work.type === "PLAY") {
        const value = audio.current.get(work.audioRef); if (!value || value.receipt.audio_sha256 !== work.receipt.audio_sha256) throw new Error("Audio unavailable");
        await playback.play(work, value.blob, context);
      } else if (work.type === "REQUEST_BATCH") {
        if (!latest.current.continueBatch) throw new Error("Continue unavailable");
        const questionsRetired = !questionRetirement.current || await questionRetirement.current(context.signal);
        const retired = questionsRetired && await active.client.retire(context.signal);
        if (!retired) { context.emit({ type: "WORK_FAILED", code: "port_failed" }); return; }
        const isCurrent = () => !context.signal.aborted && isCurrentExplanationJob(coordinator.getSnapshot(), work.token);
        if (!isCurrent()) return;
        const accepted = await latest.current.continueBatch(Number(work.batch.messageId), { experience_id: work.token.experienceId!, intent_id: work.token.intentId, epoch: work.token.epoch },
          coordinator.getSnapshot().experience!.mode, isCurrent);
        if (accepted === false && isCurrent()) context.emit({ type: "WORK_FAILED", code: "port_failed" });
      } else throw new Error("Input belongs to the existing retained admission boundary");
    },
  }), [coordinator, playback]);
  const beforeInput = useCallback(async () => {
    preparing.current?.abort();
    const generation = ++activation.current;
    coordinator.dispatch({ type: "STOP" });
    const epoch = coordinator.getSnapshot().epoch;
    pending.current?.release(); pending.current = null; setArmed(false);
    const active = runtime.current; if (!active) return true;
    try {
      const signal = new AbortController().signal;
      if (questionRetirement.current && !await questionRetirement.current(signal)) return false;
      return await active.client.retire(signal) && generation === activation.current && coordinator.getSnapshot().epoch === epoch
      && runtime.current === active && retentionScopeKey(currentScope() ?? { principal: "", workspaceId: "" }) === retentionScopeKey(active.scope); } catch { return false; }
  }, [coordinator, currentScope]);
  const stop = useCallback(() => { cancelPreparation(); pending.current?.release(); pending.current = null; setArmed(false);
    coordinator.dispatch({ type: "STOP" }); }, [coordinator, cancelPreparation]);
  const exit = useCallback(() => { cancelPreparation(); pending.current?.release(); pending.current = null; setArmed(false);
    coordinator.dispatch({ type: "EXIT_MODE" }); }, [coordinator, cancelPreparation]);
  useEffect(() => {
    if (pending.current) return;
    const previous = coordinator.getSnapshot().experience;
    if (previous && previous.rootSessionId !== options.sessionId) exit();
    if (!options.available || !options.sessionId || previous?.rootSessionId === options.sessionId) return;
    const checkpoint = parseExplanationCheckpoint(options.checkpoint);
    const scope = currentScope();
    if (!scope || !checkpoint || checkpoint.mode !== "default"
      && !(options.availableModes ?? [options.mode ?? "quiet"]).includes(checkpoint.mode)) return;
    if (checkpoint.mode === "default") {
      coordinator.dispatch({ type: "POLICY_CHANGED", enabled: true });
      coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint, experience: { v: 1, id: checkpoint.experience_id,
        scope: retentionScopeKey(scope), rootSessionId: options.sessionId, mode: "quiet" } });
      return;
    }
    runtime.current?.client.dispose(); runtime.current?.policy.dispose();
    runtime.current = { scope, client: new ExplanationNarrationClient({ scope, currentScope }),
      policy: createExplanationPolicyMonitor({ coordinator, fetchPolicy: async request => {
        if (retentionScopeKey(currentScope() ?? { principal: "", workspaceId: "" }) !== retentionScopeKey(scope)) throw new Error("Scope changed");
        const policy = await fetchPolicy(request);
        if (retentionScopeKey(currentScope() ?? { principal: "", workspaceId: "" }) !== retentionScopeKey(scope)) throw new Error("Scope changed");
        return policy;
      } }) };
    restored.current = checkpoint;
    coordinator.dispatch({ type: "POLICY_CHANGED", enabled: true });
    coordinator.dispatch({ type: "RESTORE_CHECKPOINT", checkpoint, experience: { v: 1, id: checkpoint.experience_id,
      scope: retentionScopeKey(scope), rootSessionId: options.sessionId, mode: checkpoint.mode } });
  }, [coordinator, currentScope, exit, fetchPolicy, options.available, options.availableModes, options.checkpoint, options.mode, options.sessionId]);
  useEffect(() => {
    const revoke = () => { if (runtime.current && retentionScopeKey(currentScope() ?? { principal: "", workspaceId: "" }) !== retentionScopeKey(runtime.current.scope)) exit(); };
    revoke();
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, revoke);
    return () => { cancelPreparation(); window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, revoke);
      pending.current?.release(); runtime.current?.client.dispose(); runtime.current?.policy.dispose(); };
  }, [currentScope, exit, options.workspaceId, cancelPreparation]);
  const registerAnswer = useCallback((target: ExplanationTarget, request: NarrationRequest) => {
    batches.current.set(target.key, { receipt: { outcome: "completed", persisted: true, displayed: true, target }, request });
  }, []);
  const retireNarration = useCallback((signal: AbortSignal) => runtime.current?.client.retire(signal) ?? Promise.resolve(true), []);
  const cancelPendingTarget = useCallback(() => {
    if (pending.current) stop();
    else cancelPreparation();
  }, [stop, cancelPreparation]);
  const voicePolicy = useMemo(() => ({
    authorize: (signal: AbortSignal) => runtime.current?.policy.authorize(signal) ?? Promise.resolve(false),
    registerCapture: (revoke: () => void) => { const policy = runtime.current?.policy;
      if (!policy) { revoke(); return () => {}; } return policy.registerCapture(revoke); },
  }), []);
  const captureVoiceSource = useCallback(() => {
    const state = coordinator.getSnapshot();
    if (!state.enabled || state.modeExited || state.experience?.mode !== "interactive" || !state.target) return null;
    return state.target.kind === "home_unit" ? homeSelections.current.get(state.target.key) ?? null : voicePorts.current?.source() ?? null;
  }, [coordinator]);
  const retainCapturedVoice = useCallback((question: RecognizedVoiceQuestion, context: QuizFollowupTabContext, request: StartTurnMessage,
    guard: { signal: AbortSignal; isCurrent(): boolean }): VoiceQuestionRetention => voicePorts.current?.retain(question, context, request, guard) ?? { accepted: false }, []);
  const retainRecoveredVoice = useCallback((question: RecognizedVoiceQuestion, context: QuizFollowupTabContext, request: StartTurnMessage,
    guard: { signal: AbortSignal; isCurrent(): boolean }): VoiceQuestionRetention => voicePorts.current?.recover(question, context, request, guard) ?? { accepted: false }, []);
  return { prepareStart, onDisplayed, ports, checkpointPorts, beforeInput, exit, stop, registerAnswer, retireNarration, setQuestionRetirement, cancelPendingTarget,
    voicePolicy, captureVoiceSource, retainCapturedVoice, retainRecoveredVoice, setVoicePorts,
    captureInputFence() {
      const generation = activation.current, epoch = coordinator.getSnapshot().epoch, scope = currentScope(), key = scope ? retentionScopeKey(scope) : null;
      return () => { const current = currentScope(); return generation === activation.current
        && (coordinator.getSnapshot().epoch === epoch || pending.current?.generation === generation
          && pending.current.epoch === coordinator.getSnapshot().epoch)
        && key === (current ? retentionScopeKey(current) : null); };
    },
    active: Boolean(armed || snapshot.experience && !snapshot.modeExited),
    mode: pending.current?.mode ?? (snapshot.modeExited ? undefined : snapshot.experience?.mode), snapshot };
}
