"use client";
import { useEffect, useMemo, useRef } from "react";
import { speechPlayback, type SpeechLease, type SpeechPlayback } from "@/lib/speech-playback";
import type { ExplanationCoordinator, ExplanationWork, ExplanationCompletion } from "@/features/chat/model/explanation";
/** Lazy media boundary; a mounted/restored Quiet experience acquires no audio. */
export function useExplainerPlayback(coordinator: ExplanationCoordinator, playback: SpeechPlayback = speechPlayback) {
  const owner = useRef<object>({}), lease = useRef<SpeechLease | null>(null);
  useEffect(() => {
    let release: (() => void) | undefined;
    const sync = () => {
      const snapshot = coordinator.getSnapshot();
      const teaching = snapshot.enabled && snapshot.experience !== null && !snapshot.modeExited;
      if (teaching && !release) release = playback.holdTeaching(owner.current);
      else if (!teaching && release) { release(); release = undefined; }
    };
    sync(); const unsubscribe = coordinator.subscribe(sync);
    return () => { unsubscribe(); release?.(); lease.current?.stop(); lease.current = null; };
  }, [coordinator, playback]);
  return useMemo(() => ({
    stopPlayback() { lease.current?.stop(); lease.current = null; },
    pausePlayback() { lease.current?.stop(); lease.current = null; },
    async play(work: Extract<ExplanationWork, { type: "PLAY" }>, blob: Blob,
      context: { signal: AbortSignal; emit(completion: ExplanationCompletion): void }) {
      if (context.signal.aborted) return;
      const current = playback.claim(owner.current, "teaching", {
        minimumDuration: Math.max(0.05, work.receipt.prepared_script_chars / 100),
        onStarted: () => context.emit({ type: "PLAYBACK_STARTED" }),
        onEnded: coverage => context.emit({ type: "PLAYBACK_ENDED", coverage,
          ...(coverage === "whole" ? { wholeDelivery: { attemptId: work.token.attemptId!, coverage: "whole" as const,
            startedFromZero: true as const, naturalEnd: true as const, unskipped: true as const } } : {}) }),
        onError: reason => context.emit({ type: "PLAYBACK_FAILED", code: reason === "autoplay_blocked" ? "playback_blocked" : "playback_failed" }),
      });
      if (!current) { context.emit({ type: "PLAYBACK_FAILED" }); return; }
      lease.current = current;
      const stop = () => current.stop();
      context.signal.addEventListener("abort", stop, { once: true });
      if (context.signal.aborted) stop();
      await current.play(blob);
      // The event callbacks remain fenced until natural end or explicit stop.
    },
  }), [playback]);
}
