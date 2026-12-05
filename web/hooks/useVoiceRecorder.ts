"use client";

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { apiFetch, apiUrl } from "@/lib/api";
import { stripAudioMimeParameters } from "@/lib/voice-mime";
import { beginChatRecording, endChatRecording, type MediaLease } from "./useSpeechPlayback";

export type RecorderState = "idle" | "recording" | "transcribing";
export type RecorderOptions = {
  enabled?: boolean;
  lease?: () => MediaLease | null;
  maxMs?: number;
  maxBytes?: number;
};
type Capture = {
  lease: MediaLease | null;
  stream: MediaStream | null;
  recorder: MediaRecorder | null;
  chunks: Blob[];
  bytes: number;
  abort: AbortController;
  timer: ReturnType<typeof setTimeout> | null;
  deadline: number | null;
  finish: boolean;
  stopped: boolean;
  maxBytes: number;
};
const MIME_TYPES = ["audio/webm", "audio/ogg", "audio/mp4"];
const FAILURE = "Transcription failed. Please try again.";
const SIZE_LIMIT = "Recording exceeds the size limit. Please record a shorter clip.";
const TIME_LIMIT = "Recording reached the time limit. Please record a shorter clip.";
const FORMAT_FAILURE = "The recorded audio format is not supported.";

function captureLimit(value: number | undefined, hardCap?: number): number {
  const finitePositive = value !== undefined && Number.isFinite(value) && value > 0;
  if (hardCap !== undefined) return finitePositive ? Math.min(value, hardCap) : hardCap;
  return finitePositive ? value : Infinity;
}

function recordedMime(value: string | undefined): string | null {
  // The shared sanitizer defaults an empty base to WebM; a recorder must report it.
  if (!value?.split(";", 1)[0].trim()) return null;
  const type = stripAudioMimeParameters(value).toLowerCase();
  return MIME_TYPES.includes(type) ? type : null;
}

function clearAlarm(op: Capture) {
  if (op.timer !== null) clearTimeout(op.timer);
  op.timer = null;
}

function releaseStream(op: Capture) {
  const stream = op.stream;
  op.stream = null;
  stream?.getTracks().forEach(track => track.stop());
}

function transcriptionFailure(status: number): string {
  if (status === 403 || status === 409) return "Voice access changed. Please check your selection.";
  if (status === 413) return SIZE_LIMIT;
  if (status === 504) return "Transcription timed out. Please try again.";
  return FAILURE;
}

/** Explicit capture; stop finishes once, discard/unmount never uploads. */
export function useVoiceRecorder(onTranscript: (text: string) => void, options: RecorderOptions = {}) {
  const [state, setState] = useState<RecorderState>("idle");
  const [requesting, setRequesting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorKey, setErrorKey] = useState<string | null>(null);
  const active = useRef<Capture | null>(null);
  const mounted = useRef(false);
  const latestTranscript = useRef(onTranscript);
  useLayoutEffect(() => { latestTranscript.current = onTranscript; });

  const { enabled = true, lease: supplier, maxMs, maxBytes } = options;
  const origin = useMemo(() => ({ enabled, supplier, maxMs, maxBytes }), [enabled, supplier, maxMs, maxBytes]);
  const committedOrigin = useRef<typeof origin | null>(null);
  useLayoutEffect(() => {
    committedOrigin.current = origin;
    return () => {
      if (committedOrigin.current === origin) committedOrigin.current = null;
    };
  }, [origin]);

  const current = useCallback((op: Capture) =>
    mounted.current && committedOrigin.current?.enabled === true && active.current === op && (!op.lease || op.lease.current()), []);

  const discard = useCallback(() => {
    const op = active.current;
    active.current = null; // Invalidate before stop can synchronously deliver onstop.
    if (op) {
      op.finish = false;
      clearAlarm(op);
      op.abort.abort();
      if (op.recorder) {
        op.recorder.ondataavailable = null;
        op.recorder.onstop = null;
        op.recorder.onerror = null;
        try {
          if (op.recorder.state !== "inactive") op.recorder.stop();
        } catch { /* A native stop failure must still release every track. */ }
      }
      releaseStream(op);
      op.chunks = [];
      endChatRecording(op);
    }
    if (mounted.current) {
      setState("idle");
      setRequesting(false);
    }
  }, []);

  const fail = useCallback((op: Capture, message: string) => {
    if (!current(op)) {
      if (active.current === op) discard();
      return;
    }
    discard();
    setError(message);
    setErrorKey(message);
  }, [current, discard]);

  const start = useCallback(async () => {
    if (!origin.enabled) return;
    if (!mounted.current || committedOrigin.current !== origin || active.current) return;
    const lease = origin.supplier?.() ?? null;
    if (origin.supplier && (!lease?.selection.trim() || !lease.current())) return;
    if (!mounted.current || committedOrigin.current !== origin || active.current) return;
    const duration = captureLimit(origin.maxMs, origin.supplier ? 60_000 : undefined);
    const op: Capture = {
      lease,
      stream: null,
      recorder: null,
      chunks: [],
      bytes: 0,
      abort: new AbortController(),
      timer: null,
      deadline: null,
      finish: false,
      stopped: false,
      maxBytes: captureLimit(origin.maxBytes, origin.supplier ? 8 * 1024 * 1024 : undefined),
    };
    active.current = op; // Reserve permission before any await or state update.
    setError(null);
    setErrorKey(null);
    if (!beginChatRecording(op, discard)) {
      discard();
      return;
    }
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      fail(op, "Recording is not supported in this browser.");
      return;
    }
    setRequesting(true);
    try {
      if (!current(op)) {
        if (active.current === op) discard();
        return;
      }
      try {
        op.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      } catch {
        if (current(op)) fail(op, "Microphone permission denied.");
        else if (active.current === op) discard();
        return;
      }
      if (!current(op)) {
        releaseStream(op);
        if (active.current === op) discard();
        return;
      }
      setRequesting(false);
      const canSelectMime = typeof MediaRecorder.isTypeSupported === "function";
      const preferredMime = canSelectMime
        ? MIME_TYPES.find(type => MediaRecorder.isTypeSupported(type)) : undefined;
      if (canSelectMime && !preferredMime) {
        fail(op, "Recording is not supported in this browser.");
        return;
      }
      const recorder = new MediaRecorder(op.stream, preferredMime ? { mimeType: preferredMime } : undefined);
      op.recorder = recorder;
      recorder.ondataavailable = event => {
        if (!current(op)) {
          if (active.current === op) discard();
          return;
        }
        if (!op.finish && op.deadline !== null && performance.now() >= op.deadline) {
          fail(op, TIME_LIMIT);
          return;
        }
        if (event.data?.size) {
          op.bytes += event.data.size;
          if (op.bytes >= op.maxBytes) {
            fail(op, SIZE_LIMIT);
            return;
          }
          op.chunks.push(event.data);
        }
      };
      recorder.onerror = () => fail(op, "Recording failed. Please try again.");
      recorder.onstop = async () => {
        if (op.stopped) return;
        op.stopped = true;
        clearAlarm(op);
        releaseStream(op);
        if (!current(op) || !op.finish) {
          if (active.current === op) discard();
          return;
        }
        const type = recordedMime(recorder.mimeType);
        if (!type) {
          fail(op, FORMAT_FAILURE);
          return;
        }
        const chunks = op.chunks;
        op.chunks = [];
        const blob = new Blob(chunks, { type });
        if (!blob.size) {
          fail(op, "No audio was recorded. Please try again.");
          return;
        }
        if (blob.size >= op.maxBytes) {
          fail(op, SIZE_LIMIT);
          return;
        }
        setState("transcribing");
        try {
          const form = new FormData();
          form.append("file", blob, `recording.${type.slice(6)}`);
          if (!current(op)) {
            if (active.current === op) discard();
            return;
          }
          const response = await apiFetch(apiUrl("/api/voice/stt"), {
            method: "POST",
            body: form,
            signal: op.abort.signal,
            ...(lease ? { headers: { "X-DeepTutor-Voice-Selection": lease.selection } } : {}),
          });
          if (!current(op)) {
            if (active.current === op) discard();
            return;
          }
          const body = await response.json().catch(() => null) as { text?: unknown; detail?: unknown } | null;
          if (!current(op)) {
            if (active.current === op) discard();
            return;
          }
          if (!response.ok) {
            const message = !lease && typeof body?.detail === "string"
              ? body.detail : transcriptionFailure(response.status);
            fail(op, message);
            return;
          }
          const text = typeof body?.text === "string" ? body.text.trim() : "";
          if (!text) {
            fail(op, "No speech was recognized. Please try again.");
            return;
          }
          latestTranscript.current(text);
        } catch (err) {
          if (current(op)) fail(op, !lease && err instanceof Error ? err.message : FAILURE);
        } finally {
          if (active.current === op) discard();
        }
      };
      if (!current(op)) {
        if (active.current === op) discard();
        return;
      }
      op.deadline = Number.isFinite(duration) ? performance.now() + duration : null;
      recorder.start(250);
      if (!current(op)) {
        if (active.current === op) discard();
        return;
      }
      if (!recordedMime(recorder.mimeType)) {
        fail(op, FORMAT_FAILURE);
        return;
      }
      setState("recording");
      const deadline = op.deadline;
      if (deadline !== null) {
        const alarm = () => {
          if (op.finish) return;
          if (!current(op)) {
            if (active.current === op) discard();
            return;
          }
          const remaining = deadline - performance.now();
          if (remaining > 0) op.timer = setTimeout(alarm, remaining);
          else fail(op, TIME_LIMIT);
        };
        op.timer = setTimeout(alarm, Math.max(0, deadline - performance.now()));
      }
    } catch {
      if (current(op)) {
        fail(op, "Recording failed. Please try again.");
      } else if (active.current === op) discard();
    }
  }, [origin, current, discard, fail]);

  const stop = useCallback(() => {
    const op = active.current;
    if (!op || !current(op)) {
      if (op) discard();
      return;
    }
    if (!op.recorder || op.finish) return;
    if (op.deadline !== null && performance.now() >= op.deadline) {
      fail(op, TIME_LIMIT);
      return;
    }
    op.finish = true;
    clearAlarm(op); // An accepted Finish survives delayed native stop delivery.
    try {
      if (op.recorder.state !== "inactive") op.recorder.stop();
      else discard();
    } catch {
      fail(op, "Recording failed. Please try again.");
    }
  }, [current, discard, fail]);

  const toggle = useCallback(() => {
    if (active.current?.recorder) stop();
    else if (!active.current) void start();
  }, [start, stop]);

  useLayoutEffect(() => {
    mounted.current = true;
    const hidden = () => { if (document.visibilityState === "hidden") discard(); };
    document.addEventListener("visibilitychange", hidden);
    return () => {
      mounted.current = false;
      discard();
      document.removeEventListener("visibilitychange", hidden);
    };
  }, [discard]);
  useEffect(() => {
    const op = active.current;
    if (op && !current(op)) discard();
  });
  return { state, requesting, error, errorKey, toggle, start, stop, discard, cancel: discard };
}
