/** One browser speech owner. Construction and teaching holds create no media. */
export interface SpeechAudio {
  currentTime: number; duration: number; played: TimeRanges;
  onended: ((event: Event) => unknown) | null; onerror: ((event: Event | string) => unknown) | null; onseeking: ((event: Event) => unknown) | null;
  play(): Promise<void>; pause(): void;
}
export type SpeechCallbacks = {
  minimumDuration?: number;
  onStarted?(): void; onEnded?(coverage: "whole" | "partial"): void;
  onError?(reason?: "autoplay_blocked" | "media_error"): void; onStopped?(): void;
};
export type SpeechLease = { readonly signal: AbortSignal; play(blob: Blob): Promise<void>; stop(): void; pause(): void; resume(): Promise<void> };
export function createSpeechPlayback(options: {
  createAudio?(url: string): SpeechAudio;
  createObjectURL?(blob: Blob): string; revokeObjectURL?(url: string): void;
} = {}) {
  const createAudio: (url: string) => SpeechAudio = options.createAudio ?? (url => new Audio(url));
  const createURL = options.createObjectURL ?? (blob => URL.createObjectURL(blob));
  const revokeURL = options.revokeObjectURL ?? (url => URL.revokeObjectURL(url));
  let current: { owner: object; kind: "ordinary" | "teaching"; stop(): void } | null = null;
  const teaching = new Set<object>(), listeners = new Set<() => void>();
  const epsilon = 0.000001;
  return {
    isTeaching: () => teaching.size > 0,
    subscribe(listener: () => void) { listeners.add(listener); return () => { listeners.delete(listener); }; },
    holdTeaching(owner: object) {
      teaching.add(owner);
      if (current?.kind === "ordinary") current.stop();
      for (const listener of listeners) listener();
      let held = true;
      return () => { if (!held) return; held = false; teaching.delete(owner); for (const listener of listeners) listener(); };
    },
    claim(owner: object, kind: "ordinary" | "teaching", callbacks: SpeechCallbacks): SpeechLease | null {
      if (kind === "ordinary" && teaching.size) return null;
      current?.stop();
      // A stop callback can synchronously install another owner. Revoke it as well.
      if (current) return null;
      const controller = new AbortController();
      let audio: SpeechAudio | null = null, url: string | null = null, finished = false, sought = false, started = false;
      const owned = { owner, kind, stop: () => finish("stop") };
      const active = () => current === owned && !finished && !controller.signal.aborted;
      function finish(reason: "stop" | "error" | "end", whole = false, error: "autoplay_blocked" | "media_error" = "media_error") {
        if (!active()) return;
        finished = true; current = null;
        controller.abort();
        if (audio) { audio.onended = null; audio.onerror = null; audio.onseeking = null; audio.pause(); }
        if (url !== null) { const previous = url; url = null; revokeURL(previous); }
        if (reason === "end") callbacks.onEnded?.(whole ? "whole" : "partial");
        else if (reason === "error") callbacks.onError?.(error);
        else callbacks.onStopped?.();
      }
      current = owned;
      return {
        signal: controller.signal,
        stop: owned.stop,
        pause() { if (active()) audio?.pause(); },
        async resume() {
          if (!active() || !audio) return;
          const playing = audio;
          try {
            await playing.play();
            if (!active()) { playing.pause(); return; }
            callbacks.onStarted?.();
          } catch (error) {
            finish("error", false, error instanceof DOMException && error.name === "NotAllowedError" ? "autoplay_blocked" : "media_error");
          }
        },
        async play(blob) {
          if (!active()) return;
          if (audio) { finish("error"); return; }
          try {
            url = createURL(blob);
            const playing = createAudio(url); audio = playing;
            const fromZero = playing.currentTime === 0;
            playing.onseeking = () => { sought = true; };
            playing.onerror = () => finish("error");
            playing.onended = () => {
              if (!active()) return;
              let whole = started && fromZero && !sought && Number.isFinite(playing.duration) && playing.duration > 0
                && playing.duration >= (callbacks.minimumDuration ?? 0)
                && Math.abs(playing.currentTime - playing.duration) <= epsilon;
              try {
                whole = whole && playing.played.length > 0;
                let end = 0;
                for (let index = 0; whole && index < playing.played.length; index++) {
                  if (playing.played.start(index) > end + epsilon) whole = false;
                  end = Math.max(end, playing.played.end(index));
                }
                whole = whole && end >= playing.duration - epsilon;
              } catch { whole = false; }
              finish("end", whole);
            };
            await playing.play();
            if (!active()) { playing.pause(); return; }
            started = true; callbacks.onStarted?.();
          } catch (error) {
            finish("error", false, error instanceof DOMException && error.name === "NotAllowedError" ? "autoplay_blocked" : "media_error");
          }
        },
      };
    },
  };
}
export type SpeechPlayback = ReturnType<typeof createSpeechPlayback>;
export const speechPlayback = createSpeechPlayback();
