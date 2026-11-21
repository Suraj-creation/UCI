import { describe, expect, it } from "vitest";
import { createSpeechPlayback } from "@/lib/speech-playback";

function fixture(initialTime = 0) {
  const events: string[] = [];
  const pending: Array<() => void> = [];
  const audios: Array<{
    currentTime: number; duration: number; played: TimeRanges;
    onended: (() => void) | null; onerror: (() => void) | null;
    onseeking: (() => void) | null; play(): Promise<void>; pause(): void;
  }> = [];
  const playback = createSpeechPlayback({
    createAudio() {
      const audio = { currentTime: initialTime, duration: 5,
        played: { length: 1, start: () => 0, end: () => 5 } as TimeRanges,
        onended: null as (() => void) | null, onerror: null as (() => void) | null,
        onseeking: null as (() => void) | null,
        play: () => new Promise<void>(resolve => pending.push(resolve)),
        pause: () => { events.push("pause"); },
      };
      audios.push(audio); return audio;
    },
    createObjectURL: () => "blob:audio",
    revokeObjectURL: () => { events.push("revoke"); },
  });
  const callbacks = { onStarted: () => events.push("started"),
    onEnded: (coverage: "whole" | "partial") => events.push(coverage),
    onError: () => events.push("error"), onStopped: () => events.push("stopped") };
  return { playback, events, pending, audios, callbacks };
}

describe("shared speech ownership", () => {
  it("distinguishes browser autoplay denial from invalid media without acquiring a microphone", async () => {
    const reasons: string[] = [];
    const playback = createSpeechPlayback({ createObjectURL: () => "blob:blocked", revokeObjectURL: () => {},
      createAudio: () => ({ currentTime: 0, duration: 5, played: { length: 0, start: () => 0, end: () => 0 } as TimeRanges,
        onended: null, onerror: null, onseeking: null, pause() {},
        play: async () => { throw new DOMException("Play requires a gesture", "NotAllowedError"); } }) });
    const lease = playback.claim({}, "teaching", { onError: reason => reasons.push(reason ?? "unknown") })!;
    await lease.play(new Blob(["audio"]));
    expect(reasons).toEqual(["autoplay_blocked"]);
  });
  it("revokes a delayed request before it can create audio", async () => {
    const f = fixture();
    const first = f.playback.claim({}, "ordinary", f.callbacks)!;
    const second = f.playback.claim({}, "teaching", f.callbacks)!;
    await first.play(new Blob(["old"]));
    expect(first.signal.aborted).toBe(true);
    expect(second.signal.aborted).toBe(false);
    expect(f.audios).toHaveLength(0);
  });
  it("keeps a stale play promise from claiming started after replacement", async () => {
    const f = fixture();
    const first = f.playback.claim({}, "ordinary", f.callbacks)!;
    const promise = first.play(new Blob(["old"]));
    f.playback.claim({}, "teaching", f.callbacks);
    f.pending[0](); await promise;
    expect(f.events).not.toContain("started");
    expect(f.events).toContain("pause");
    expect(f.events).toContain("revoke");
  });
  it("prevents ordinary playback while teaching owns speech and releases without replay", () => {
    const f = fixture(); const owner = {};
    const release = f.playback.holdTeaching(owner);
    expect(f.playback.isTeaching()).toBe(true);
    expect(f.playback.claim({}, "ordinary", f.callbacks)).toBeNull();
    release();
    expect(f.playback.isTeaching()).toBe(false);
    expect(f.audios).toHaveLength(0);
  });
  it.each(["whole", "seek", "gap", "nonzero", "unknown-duration"])("accepts only zero-start continuous natural delivery: %s", async scenario => {
    const f = fixture(scenario === "nonzero" ? 1 : 0);
    const lease = f.playback.claim({}, "teaching", f.callbacks)!;
    const promise = lease.play(new Blob(["audio"]));
    f.pending[0](); await promise;
    const audio = f.audios[0];
    if (scenario === "seek") audio.onseeking?.();
    if (scenario === "gap") audio.played = { length: 2, start: (i: number) => i ? 3 : 0, end: (i: number) => i ? 5 : 2 } as TimeRanges;
    if (scenario === "unknown-duration") audio.duration = NaN;
    audio.currentTime = 5; audio.onended?.();
    expect(f.events).toContain(scenario === "whole" ? "whole" : "partial");
  });
  it("rejects an absurdly short natural end against the accepted speech receipt budget", async () => {
    const f = fixture();
    const lease = f.playback.claim({}, "teaching", { ...f.callbacks, minimumDuration: 0.5 })!;
    const promise = lease.play(new Blob(["audio"]));
    f.pending[0](); await promise;
    f.audios[0].duration = 0.001; f.audios[0].currentTime = 0.001;
    f.audios[0].onended?.();
    expect(f.events).toContain("partial");
    expect(f.events).not.toContain("whole");
  });
  it("retains a real zero start when play resolves after audio has advanced", async () => {
    const f = fixture(); const lease = f.playback.claim({}, "teaching", f.callbacks)!;
    const promise = lease.play(new Blob(["audio"]));
    f.audios[0].currentTime = 0.01;
    f.pending[0](); await promise;
    f.audios[0].currentTime = 5; f.audios[0].onended?.();
    expect(f.events).toContain("whole");
  });
  it.each(["start", "internal", "tail"])("does not call 49ms of unheard %s audio whole delivery", async missing => {
    const f = fixture(); const lease = f.playback.claim({}, "teaching", f.callbacks)!;
    const promise = lease.play(new Blob(["audio"])); f.pending[0](); await promise;
    const audio = f.audios[0];
    audio.played = missing === "internal"
      ? { length: 2, start: (i: number) => i ? 2.049 : 0, end: (i: number) => i ? 5 : 2 } as TimeRanges
      : { length: 1, start: () => missing === "start" ? 0.049 : 0, end: () => missing === "tail" ? 4.951 : 5 } as TimeRanges;
    audio.currentTime = 5; audio.onended?.();
    expect(f.events).toContain("partial"); expect(f.events).not.toContain("whole");
  });
  it("error and explicit stop cannot become natural completion", async () => {
    const f = fixture(); const lease = f.playback.claim({}, "teaching", f.callbacks)!;
    const promise = lease.play(new Blob(["audio"]));
    const ended = f.audios[0].onended;
    f.audios[0].onerror?.(); f.pending[0](); await promise; ended?.();
    expect(f.events).toContain("error");
    expect(f.events).not.toContain("whole");
    expect(f.events).not.toContain("started");
  });
});
