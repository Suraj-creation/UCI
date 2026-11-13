"use client";

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { apiFetch, apiUrl } from "@/lib/api";
import { SPEECH_PLAYBACK_FAILURE_MESSAGE, SPEECH_TIMEOUT_MESSAGE } from "@/lib/voice-settings";

export type MediaLease = { selection: string; current: () => boolean };
export type SpeechOptions = {
  content: string;
  lease?: () => MediaLease | null;
  onError: (message: string) => void;
};
type Playback = {
  lease: MediaLease | null;
  abort: AbortController;
  audio: HTMLAudioElement | null;
  url: string | null;
  stop: () => void;
};
let activePlayback: Playback | null = null;
let recordingOwner: object | null = null;

export function stopActiveChatPlayback() {
  activePlayback?.stop();
}

/** Capture exclusion includes permission and upload, not just live tracks. */
export function beginChatRecording(owner: object) {
  if (recordingOwner && recordingOwner !== owner) return false;
  stopActiveChatPlayback();
  recordingOwner = owner;
  return true;
}

export function endChatRecording(owner: object) {
  if (recordingOwner === owner) recordingOwner = null;
}

async function errorDetail(response: Response) {
  try {
    const body = await response.json() as { detail?: unknown };
    if (typeof body?.detail === "string" && body.detail.trim()) return body.detail;
    if (Array.isArray(body?.detail)) {
      const message = body.detail[0]?.msg;
      if (typeof message === "string" && message.trim()) return message;
    }
  } catch { /* Native voice endpoints may return a non-JSON error. */ }
  return "";
}

function speechFailure(status: number, detail: string, guarded: boolean) {
  if (!guarded && detail) return detail;
  if (guarded && status === 400 && detail === "voice_input_too_long") return "This reply exceeds the playback limit.";
  if (guarded && (status === 403 || status === 409)) return "Voice access changed. Please check your selection.";
  return status === 504 ? SPEECH_TIMEOUT_MESSAGE : SPEECH_PLAYBACK_FAILURE_MESSAGE;
}

function release(op: Playback) {
  op.abort.abort();
  if (op.audio) {
    const audio = op.audio;
    op.audio = null;
    audio.onended = null;
    audio.onerror = null;
    audio.pause();
    audio.removeAttribute?.("src");
    audio.load?.();
  }
  if (op.url) {
    URL.revokeObjectURL(op.url);
    op.url = null;
  }
}

/** The sole chat audio owner; guarded consumers are always manual. */
export function useSpeechPlayback({ content, lease: supplier, onError }: SpeechOptions) {
  const [state, setState] = useState<"idle" | "loading" | "playing">("idle");
  const mounted = useRef(false);
  const active = useRef<Playback | null>(null);
  const origin = useMemo(() => ({ content, supplier }), [content, supplier]);
  const committedOrigin = useRef<typeof origin | null>(null);
  useLayoutEffect(() => {
    committedOrigin.current = origin;
    return () => {
      if (committedOrigin.current === origin) committedOrigin.current = null;
    };
  }, [origin]);

  const current = useCallback((op: Playback) =>
    mounted.current && active.current === op && (!op.lease || op.lease.current()), []);

  const stop = useCallback(() => {
    const op = active.current;
    active.current = null;
    if (op) {
      if (activePlayback === op) activePlayback = null;
      release(op);
    }
    if (mounted.current) setState("idle");
  }, []);

  const play = useCallback(async () => {
    if (!mounted.current || committedOrigin.current !== origin || active.current || recordingOwner) return;
    const lease = origin.supplier?.() ?? null;
    if (origin.supplier && (!lease?.selection.trim() || !lease.current())) return;
    if (!mounted.current || committedOrigin.current !== origin || active.current || recordingOwner) return;
    if (!origin.content.trim()) return;
    // Count raw Unicode code points, as Python does for native prepared input.
    if (origin.supplier && Array.from(origin.content).length > 4096) {
      onError("This reply exceeds the playback limit.");
      return;
    }
    stopActiveChatPlayback();
    const op: Playback = {
      lease,
      abort: new AbortController(),
      audio: null,
      url: null,
      stop,
    };
    active.current = op;
    activePlayback = op;
    setState("loading");
    const check = () => {
      if (current(op)) return true;
      if (active.current === op) stop();
      return false;
    };
    const fail = (message: string) => {
      if (!check()) return;
      stop();
      onError(message);
    };
    try {
      if (!check()) return;
      const response = await apiFetch(apiUrl("/api/voice/tts"), {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(lease ? { "X-DeepTutor-Voice-Selection": lease.selection } : {}),
        },
        body: JSON.stringify({ text: origin.content }),
        signal: op.abort.signal,
      });
      if (!check()) return;
      if (!response.ok) {
        const detail = await errorDetail(response);
        if (!check()) return;
        fail(speechFailure(response.status, detail, lease !== null));
        return;
      }
      const blob = await response.blob();
      if (!check()) return;
      const invalidType = blob.type && !blob.type.startsWith("audio/") && blob.type !== "application/octet-stream";
      if (!(blob instanceof Blob) || !blob.size || invalidType) {
        fail(SPEECH_PLAYBACK_FAILURE_MESSAGE);
        return;
      }
      op.url = URL.createObjectURL(blob);
      if (!check()) return;
      const audio = new Audio(op.url);
      op.audio = audio;
      audio.onended = () => { if (check()) stop(); };
      audio.onerror = () => fail(SPEECH_PLAYBACK_FAILURE_MESSAGE);
      if (!check()) return;
      await audio.play();
      if (!check()) return;
      setState("playing");
    } catch (err) {
      if (!check()) return;
      if (err instanceof Error && err.name === "AbortError") stop();
      else fail(SPEECH_PLAYBACK_FAILURE_MESSAGE);
    }
  }, [origin, onError, current, stop]);

  useLayoutEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      stop();
    };
  }, [stop]);
  useLayoutEffect(() => () => stop(), [content, stop]);
  useEffect(() => {
    const op = active.current;
    // Release revoked external audio immediately; the reset is bounded to one owner.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (op && !current(op)) stop();
  });
  return { state, play, stop };
}
