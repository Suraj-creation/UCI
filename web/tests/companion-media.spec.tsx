import { act, cleanup, fireEvent, render, renderHook, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { useVoiceRecorder } from "@/hooks/useVoiceRecorder";
import { apiFetch } from "@/lib/api";
import { useSpeechPlayback, stopActiveChatPlayback } from "@/hooks/useSpeechPlayback";
import { StrictMode, useLayoutEffect, useState } from "react";
import { SPEECH_PLAYBACK_FAILURE_MESSAGE, SPEECH_TIMEOUT_MESSAGE } from "@/lib/voice-settings";
import { PlayAudioButton } from "@/features/chat/messages/ChatMessageList";
import { initI18n } from "@/i18n/init";

const autoplayPreference = vi.hoisted(() => ({ enabled: false }));
vi.mock("@/hooks/useVoiceAutoplay", () => ({
  useVoiceAutoplay: () => ({ autoplayEnabled: autoplayPreference.enabled }),
}));
vi.mock("@/lib/notifications", () => ({ notify: vi.fn() }));
vi.mock("@/lib/api", async original => ({
  ...(await original<typeof import("@/lib/api")>()),
  apiUrl: (path: string) => path,
  apiFetch: vi.fn(),
}));
initI18n("en");
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>(yes => { resolve = yes; });
  return { promise, resolve };
}
const recorders: Recorder[] = [];
let recorderFailure: "constructor" | "start" | "stop" | null = null;
let recorderMime = "audio/webm;codecs=opus";
let queueRecorderStop = false;
class Recorder {
  static isTypeSupported = () => true;
  state = "inactive";
  mimeType = recorderMime;
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  onerror: (() => void) | null = null;
  constructor() { if (recorderFailure === "constructor") throw Error("synthetic"); recorders.push(this); }
  start = vi.fn(() => { if (recorderFailure === "start") throw Error("synthetic"); this.state = "recording"; });
  stop = vi.fn(() => { if (recorderFailure === "stop") throw Error("synthetic"); this.state = "inactive"; if (!queueRecorderStop) this.onstop?.(); });
  chunk(size = 3) { this.ondataavailable?.({ data: new Blob([new Uint8Array(size)]) }); }
}
function media() {
  const stop = vi.fn();
  return { stream: { getTracks: () => [{ stop }] } as unknown as MediaStream, stop };
}
let permission: ReturnType<typeof vi.fn>;
let mediaDescriptor: PropertyDescriptor | undefined;
let createUrlDescriptor: PropertyDescriptor | undefined;
let revokeUrlDescriptor: PropertyDescriptor | undefined;
function restoreDescriptor(target: object, key: string, descriptor: PropertyDescriptor | undefined) {
  if (descriptor) Object.defineProperty(target, key, descriptor);
  else Reflect.deleteProperty(target, key);
}
beforeEach(() => {
  autoplayPreference.enabled = false;
  mediaDescriptor = Object.getOwnPropertyDescriptor(navigator, "mediaDevices");
  createUrlDescriptor = Object.getOwnPropertyDescriptor(URL, "createObjectURL");
  revokeUrlDescriptor = Object.getOwnPropertyDescriptor(URL, "revokeObjectURL");
  recorders.length = 0;
  recorderFailure = null;
  recorderMime = "audio/webm;codecs=opus";
  queueRecorderStop = false;
  permission = vi.fn();
  vi.stubGlobal("MediaRecorder", Recorder);
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: { getUserMedia: permission } });
});
afterEach(() => {
  cleanup();
  act(() => stopActiveChatPlayback());
  restoreDescriptor(navigator, "mediaDevices", mediaDescriptor);
  restoreDescriptor(URL, "createObjectURL", createUrlDescriptor);
  restoreDescriptor(URL, "revokeObjectURL", revokeUrlDescriptor);
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.mocked(apiFetch).mockReset();
});

it("reserves permission synchronously and retires a late stream after unmount", async () => {
  const pending = deferred<MediaStream>();
  const clip = media();
  permission.mockReturnValue(pending.promise);
  const { result, unmount } = renderHook(() => useVoiceRecorder(vi.fn()));
  let first!: Promise<void>;
  act(() => { first = result.current.start(); void result.current.start(); });
  expect(permission).toHaveBeenCalledTimes(1);
  unmount();
  await act(async () => { pending.resolve(clip.stream); await first; });
  expect(clip.stop).toHaveBeenCalledTimes(1);
  expect(recorders).toHaveLength(0);
  expect(apiFetch).not.toHaveBeenCalled();
});

it("unmount during capture discards without uploading", async () => {
  const clip = media();
  permission.mockResolvedValue(clip.stream);
  const { result, unmount } = renderHook(() => useVoiceRecorder(vi.fn()));
  await act(() => result.current.start());
  recorders[0].chunk();
  unmount();
  expect(clip.stop).toHaveBeenCalledTimes(1);
  expect(apiFetch).not.toHaveBeenCalled();
});

const validLease = () => ({ selection: "opaque-stt", current: () => true });
it.each([null, { selection: "", current: () => true }, { selection: "opaque", current: () => false }])("refuses a supplied unavailable recording lease", async lease => {
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: () => lease }));
  await act(() => result.current.start());
  expect(permission).not.toHaveBeenCalled();
});
it.each(["discard", "revoke"])("releases a late permission stream after %s", async action => {
  const pending = deferred<MediaStream>(); const clip = media(); let allowed = true;
  permission.mockReturnValue(pending.promise);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: () => ({ selection: "opaque", current: () => allowed }) }));
  let start!: Promise<void>;
  act(() => { start = result.current.start(); });
  expect(result.current.requesting).toBe(true);
  if (action === "discard") act(() => result.current.discard()); else allowed = false;
  await act(async () => { pending.resolve(clip.stream); await start; });
  expect(clip.stop).toHaveBeenCalledTimes(1);
  expect(recorders).toHaveLength(0); expect(apiFetch).not.toHaveBeenCalled();
  expect(result.current.state).toBe("idle"); expect(result.current.requesting).toBe(false);
});
it.each(["constructor", "start", "stop"] as const)("releases tracks after recorder %s failure", async failure => {
  const clip = media(); permission.mockResolvedValue(clip.stream);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn()));
  recorderFailure = failure === "stop" ? null : failure;
  await act(() => result.current.start());
  if (failure === "stop") { recorderFailure = "stop"; act(() => result.current.stop()); }
  expect(clip.stop).toHaveBeenCalledTimes(1); expect(apiFetch).not.toHaveBeenCalled();
  expect(result.current.errorKey).toBe("Recording failed. Please try again.");
});
it("uploads exactly once on explicit Finish with native multipart MIME and scope", async () => {
  permission.mockResolvedValue(media().stream);
  const callback = vi.fn();
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: async () => ({ text: " recognized " }) } as Response);
  const { result } = renderHook(() => useVoiceRecorder(callback, { lease: validLease }));
  expect(permission).not.toHaveBeenCalled(); expect(apiFetch).not.toHaveBeenCalled();
  await act(() => result.current.start());
  expect(recorders[0].start).toHaveBeenCalledWith(250);
  recorders[0].chunk();
  await act(async () => { result.current.stop(); result.current.stop(); });
  expect(apiFetch).toHaveBeenCalledTimes(1);
  const [path, init] = vi.mocked(apiFetch).mock.calls[0];
  expect(path).toBe("/api/voice/stt"); expect(init?.headers).toEqual({ "X-DeepTutor-Voice-Selection": "opaque-stt" });
  const form = init?.body as FormData; expect([...form.keys()]).toEqual(["file"]);
  const file = form.get("file") as File;
  expect(file.type).toBe("audio/webm"); expect(file.name).toBe("recording.webm"); expect(file.size).toBe(3);
  expect(callback).toHaveBeenCalledExactlyOnceWith("recognized"); expect(result.current.state).toBe("idle");
});
it("a discarded JSON continuation cannot append or clear a new recording", async () => {
  permission.mockImplementation(async () => media().stream);
  const body = deferred<{ text: string }>(); const callback = vi.fn();
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: () => body.promise } as Response);
  const { result } = renderHook(() => useVoiceRecorder(callback, { lease: validLease }));
  await act(() => result.current.start()); recorders[0].chunk();
  await act(async () => result.current.stop());
  const signal = vi.mocked(apiFetch).mock.calls[0][1]?.signal;
  act(() => result.current.discard());
  await act(() => result.current.start());
  await act(async () => body.resolve({ text: "late" }));
  expect(signal?.aborted).toBe(true); expect(callback).not.toHaveBeenCalled();
  expect(result.current.state).toBe("recording");
});
it("delivers once to the current editor callback, preserving text typed during STT", async () => {
  permission.mockResolvedValue(media().stream);
  const body = deferred<{ text: string }>();
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: () => body.promise } as Response);
  const { result } = renderHook(() => {
    const [draft, setDraft] = useState("initial");
    const recorder = useVoiceRecorder(text => setDraft(previous => `${previous} ${text}`));
    return { draft, setDraft, recorder };
  });
  await act(() => result.current.recorder.start()); recorders[0].chunk();
  await act(async () => result.current.recorder.stop());
  act(() => result.current.setDraft("newer typing"));
  await act(async () => body.resolve({ text: "recognized" }));
  expect(result.current.draft).toBe("newer typing recognized");
});
it.each(["", "text/plain", ";codecs=opus", " ;codecs=opus"])("refuses unexpected actual MIME without uploading", async mime => {
  permission.mockResolvedValue(media().stream);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn()));
  await act(() => result.current.start()); recorders[0].mimeType = mime; recorders[0].chunk();
  await act(async () => result.current.stop());
  expect(apiFetch).not.toHaveBeenCalled(); expect(result.current.errorKey).toBe("The recorded audio format is not supported.");
});
it("discards at the companion byte cap, without a timer-authorized upload", async () => {
  const clip = media(); permission.mockResolvedValue(clip.stream);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease }));
  await act(() => result.current.start());
  act(() => recorders[0].chunk(8 * 1024 * 1024 + 1));
  expect(apiFetch).not.toHaveBeenCalled(); expect(clip.stop).toHaveBeenCalledTimes(1);
  expect(result.current.state).toBe("idle"); expect(result.current.errorKey).toContain("size limit");
});
it("discards at 60 seconds without transcription", async () => {
  vi.useFakeTimers(); permission.mockResolvedValue(media().stream);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease }));
  await act(() => result.current.start()); recorders[0].chunk();
  act(() => vi.advanceTimersByTime(60_000));
  expect(apiFetch).not.toHaveBeenCalled(); expect(result.current.errorKey).toContain("time limit");
});
it.each([400, 403, 409, 413, 502, 504])("maps guarded STT HTTP %i to a safe category", async status => {
  permission.mockResolvedValue(media().stream); const callback = vi.fn();
  vi.mocked(apiFetch).mockResolvedValue({ ok: false, status, json: async () => ({ detail: "private upstream" }) } as Response);
  const { result } = renderHook(() => useVoiceRecorder(callback, { lease: validLease }));
  await act(() => result.current.start()); recorders[0].chunk(); await act(async () => result.current.stop());
  expect(result.current.errorKey).toBeTruthy(); expect(result.current.errorKey).not.toContain("private");
  expect(callback).not.toHaveBeenCalled(); expect(result.current.state).toBe("idle");
});
it.each(["permission", "unsupported", "empty audio", "empty transcript"])("handles %s without a callback", async kind => {
  const callback = vi.fn(); permission.mockResolvedValue(media().stream);
  if (kind === "permission") permission.mockRejectedValue(new DOMException("denied", "NotAllowedError"));
  if (kind === "unsupported") vi.stubGlobal("MediaRecorder", undefined);
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: async () => ({ text: "  " }) } as Response);
  const { result } = renderHook(() => useVoiceRecorder(callback));
  await act(() => result.current.start());
  if (kind.startsWith("empty")) { if (kind === "empty transcript") recorders[0].chunk(); await act(async () => result.current.stop()); }
  expect(callback).not.toHaveBeenCalled(); expect(result.current.errorKey).toBeTruthy();
  if (kind !== "empty transcript") expect(apiFetch).not.toHaveBeenCalled();
});

const audios: Speaker[] = [];
let playPromise: Promise<void> | null = null;
class Speaker {
  pause = vi.fn(); removeAttribute = vi.fn(); load = vi.fn();
  play = vi.fn(() => playPromise ?? Promise.resolve());
  onended: (() => void) | null = null; onerror: (() => void) | null = null;
  constructor() { audios.push(this); }
}
function installAudio() {
  audios.length = 0; playPromise = null;
  vi.stubGlobal("Audio", Speaker);
  Object.defineProperty(URL, "createObjectURL", { configurable: true, value: vi.fn(() => "blob:synthetic") });
  Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: vi.fn() });
}
function speech() { return { ok: true, blob: async () => new Blob(["synthetic"], { type: "audio/mpeg" }) } as Response; }
it.each([null, { selection: "", current: () => true }, { selection: "opaque", current: () => false }])("refuses a supplied unavailable speech lease", async lease => {
  const { result } = renderHook(() => useSpeechPlayback({ content: "reply", lease: () => lease, onError: vi.fn() }));
  await act(() => result.current.play()); expect(apiFetch).not.toHaveBeenCalled();
});
it.each(["", " ", "x".repeat(4097)])("refuses blank or over-limit manual speech", async content => {
  const { result } = renderHook(() => useSpeechPlayback({ content, lease: validLease, onError: vi.fn() }));
  await act(() => result.current.play()); expect(apiFetch).not.toHaveBeenCalled();
});
it("owns pending synthesis synchronously and sends only text and the selection header", async () => {
  installAudio(); const pending = deferred<Response>(); vi.mocked(apiFetch).mockReturnValue(pending.promise);
  const { result, unmount } = renderHook(() => useSpeechPlayback({ content: "x".repeat(4096), lease: validLease, onError: vi.fn() }));
  expect(apiFetch).not.toHaveBeenCalled();
  let first!: Promise<void>;
  act(() => { first = result.current.play(); void result.current.play(); });
  expect(apiFetch).toHaveBeenCalledTimes(1);
  const init = vi.mocked(apiFetch).mock.calls[0][1];
  expect(init?.headers).toEqual({ "Content-Type": "application/json", "X-DeepTutor-Voice-Selection": "opaque-stt" });
  expect(Object.keys(JSON.parse(init?.body as string))).toEqual(["text"]);
  unmount(); await act(async () => { pending.resolve(speech()); await first; });
  expect(audios).toHaveLength(0); expect(URL.createObjectURL).not.toHaveBeenCalled();
});
it("switches the one owner and revokes URLs exactly once", async () => {
  installAudio(); vi.mocked(apiFetch).mockResolvedValue(speech());
  const first = renderHook(() => useSpeechPlayback({ content: "one", onError: vi.fn() }));
  const second = renderHook(() => useSpeechPlayback({ content: "two", lease: validLease, onError: vi.fn() }));
  await act(() => first.result.current.play()); await act(() => second.result.current.play());
  expect(audios[0].pause).toHaveBeenCalledTimes(1); expect(audios[0].onended).toBeNull();
  expect(first.result.current.state).toBe("idle"); expect(second.result.current.state).toBe("playing");
  act(() => second.result.current.stop()); second.unmount(); first.unmount();
  expect(URL.revokeObjectURL).toHaveBeenCalledTimes(2);
});
it.each(["blob", "error", "play"])("checks the captured scope after awaiting %s", async phase => {
  installAudio(); let allowed = true; const body = deferred<Blob>(); const error = deferred<{ detail: string }>(); const played = deferred<void>();
  const onError = vi.fn();
  if (phase === "play") playPromise = played.promise;
  vi.mocked(apiFetch).mockResolvedValue(phase === "error" ? { ok: false, status: 400, json: () => error.promise } as Response
    : phase === "blob" ? { ok: true, blob: () => body.promise } as Response : speech());
  const { result } = renderHook(() => useSpeechPlayback({ content: "reply", lease: () => ({ selection: "opaque", current: () => allowed }), onError }));
  let playing!: Promise<void>;
  await act(async () => { playing = result.current.play(); });
  allowed = false;
  await act(async () => { body.resolve(new Blob(["audio"])); error.resolve({ detail: "voice_input_too_long" }); played.resolve(); await playing; });
  expect(onError).not.toHaveBeenCalled(); expect(result.current.state).toBe("idle");
  if (phase === "play") expect(URL.revokeObjectURL).toHaveBeenCalledTimes(1);
  else expect(URL.createObjectURL).not.toHaveBeenCalled();
});
it.each([400, 403, 409, 413, 502, 504])("handles guarded speech HTTP %i without a retry or audio allocation", async status => {
  installAudio(); const onError = vi.fn();
  vi.mocked(apiFetch).mockResolvedValue({ ok: false, status, json: async () => ({ detail: status === 400 ? "voice_input_too_long" : "private upstream" }) } as Response);
  const { result } = renderHook(() => useSpeechPlayback({ content: "reply", lease: validLease, onError }));
  await act(() => result.current.play());
  expect(onError).toHaveBeenCalledTimes(1);
  if (status === 400) expect(onError).toHaveBeenCalledWith("This reply exceeds the playback limit.");
  expect(onError.mock.calls[0][0]).not.toContain("private"); expect(apiFetch).toHaveBeenCalledTimes(1);
  expect(URL.createObjectURL).not.toHaveBeenCalled(); expect(audios).toHaveLength(0);
});
it.each(["rejection", "onerror", "empty", "malformed"])("cleans up failed playback: %s", async kind => {
  installAudio(); const onError = vi.fn();
  if (kind === "rejection") playPromise = Promise.reject(Error("synthetic"));
  vi.mocked(apiFetch).mockResolvedValue(kind === "empty" || kind === "malformed"
    ? { ok: true, blob: async () => new Blob(kind === "empty" ? [] : ["wrong"], { type: "text/plain" }) } as Response : speech());
  const { result } = renderHook(() => useSpeechPlayback({ content: "reply", lease: validLease, onError }));
  await act(() => result.current.play());
  if (kind === "onerror") act(() => audios[0].onerror?.());
  expect(onError).toHaveBeenCalledTimes(1); expect(result.current.state).toBe("idle");
  expect(URL.revokeObjectURL).toHaveBeenCalledTimes(kind === "empty" || kind === "malformed" ? 0 : 1);
});
it("mic acquisition stops chat speech and excludes playback until capture/upload is discarded", async () => {
  installAudio(); vi.mocked(apiFetch).mockResolvedValue(speech()); permission.mockResolvedValue(media().stream);
  const speaker = renderHook(() => useSpeechPlayback({ content: "reply", onError: vi.fn() }));
  const recorder = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease }));
  await act(() => speaker.result.current.play());
  await act(() => recorder.result.current.start()); expect(audios[0].pause).toHaveBeenCalledTimes(1);
  await act(() => speaker.result.current.play()); expect(apiFetch).toHaveBeenCalledTimes(1);
  const upload = deferred<Response>();
  vi.mocked(apiFetch).mockReturnValueOnce(upload.promise);
  recorders[0].chunk();
  act(() => recorder.result.current.stop());
  expect(recorder.result.current.state).toBe("transcribing");
  await act(() => speaker.result.current.play()); expect(apiFetch).toHaveBeenCalledTimes(2);
  act(() => recorder.result.current.discard());
  await act(() => speaker.result.current.play()); expect(apiFetch).toHaveBeenCalledTimes(3);
  await act(async () => upload.resolve({ ok: true, json: async () => ({ text: "late" }) } as Response));
  expect(speaker.result.current.state).toBe("playing");
});

it.each([
  [504, { detail: "   " }, SPEECH_TIMEOUT_MESSAGE],
  [502, { detail: [{ msg: "   " }] }, SPEECH_PLAYBACK_FAILURE_MESSAGE],
  [502, { detail: "ordinary provider explanation" }, "ordinary provider explanation"],
] as const)("preserves ordinary speech notification fallback and provider detail", async (status, body, expected) => {
  const onError = vi.fn();
  vi.mocked(apiFetch).mockResolvedValue({ ok: false, status, json: async () => body } as Response);
  const { result } = renderHook(() => useSpeechPlayback({ content: "reply", onError }));
  await act(() => result.current.play());
  expect(onError).toHaveBeenCalledExactlyOnceWith(expected);
});

it("cancels capture on visibility loss without uploading", async () => {
  permission.mockResolvedValue(media().stream);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease }));
  await act(() => result.current.start()); recorders[0].chunk();
  const visibility = vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
  act(() => document.dispatchEvent(new Event("visibilitychange")));
  expect(result.current.state).toBe("idle"); expect(apiFetch).not.toHaveBeenCalled();
  visibility.mockRestore();
});

it("does not leak a guarded STT transport exception", async () => {
  permission.mockResolvedValue(media().stream);
  vi.mocked(apiFetch).mockRejectedValue(Error("private transport detail"));
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease }));
  await act(() => result.current.start()); recorders[0].chunk(); await act(async () => result.current.stop());
  expect(result.current.errorKey).toBe("Transcription failed. Please try again.");
});

it("a cancelled synthesis continuation never stops or reports over its newer owner", async () => {
  installAudio(); const pending = deferred<Response>(); const onError = vi.fn();
  vi.mocked(apiFetch).mockReturnValueOnce(pending.promise).mockResolvedValue(speech());
  const { result } = renderHook(() => useSpeechPlayback({ content: "reply", lease: validLease, onError }));
  let old!: Promise<void>;
  act(() => { old = result.current.play(); }); act(() => result.current.stop());
  await act(() => result.current.play());
  await act(async () => { pending.resolve({ ok: false, status: 400, json: async () => ({ detail: "voice_input_too_long" }) } as Response); await old; });
  expect(result.current.state).toBe("playing"); expect(onError).not.toHaveBeenCalled();
  expect(audios[0].pause).not.toHaveBeenCalled();
});

it("retires a revoked playing lease once when the host revalidates", async () => {
  installAudio(); vi.mocked(apiFetch).mockResolvedValue(speech());
  let allowed = true; const onError = vi.fn();
  const { result, rerender } = renderHook(() => useSpeechPlayback({ content: "reply", lease: () => ({ selection: "opaque", current: () => allowed }), onError }));
  await act(() => result.current.play());
  allowed = false; rerender(); rerender();
  expect(result.current.state).toBe("idle"); expect(audios[0].pause).toHaveBeenCalledTimes(1);
  expect(URL.revokeObjectURL).toHaveBeenCalledTimes(1); expect(onError).not.toHaveBeenCalled();
});

it.each([
  { elapsed: 59_999, upload: true },
  { elapsed: 60_000, upload: false },
  { elapsed: 60_001, upload: false },
])("admits Finish only before the monotonic hard deadline", async ({ elapsed, upload }) => {
  let now = 0;
  vi.spyOn(performance, "now").mockImplementation(() => now);
  const clip = media();
  permission.mockResolvedValue(clip.stream);
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: async () => ({ text: "recognized" }) } as Response);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease }));
  await act(() => result.current.start());
  recorders[0].chunk();
  now = elapsed; // The browser has not delivered its scheduled timeout task.
  await act(async () => result.current.stop());
  expect(apiFetch).toHaveBeenCalledTimes(upload ? 1 : 0);
  expect(clip.stop).toHaveBeenCalledTimes(1);
  if (!upload) expect(result.current.errorKey).toContain("time limit");
});

it("retires the alarm when in-time Finish is accepted before a queued native stop", async () => {
  vi.useFakeTimers();
  let now = 0;
  vi.spyOn(performance, "now").mockImplementation(() => now);
  queueRecorderStop = true;
  permission.mockResolvedValue(media().stream);
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: async () => ({ text: "recognized" }) } as Response);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease }));
  await act(() => result.current.start());
  recorders[0].chunk();
  now = 59_999;
  act(() => result.current.stop());
  now = 60_001;
  act(() => vi.advanceTimersByTime(60_001));
  await act(async () => recorders[0].onstop?.());
  expect(apiFetch).toHaveBeenCalledTimes(1);
  expect(result.current.errorKey).toBeNull();
});

it("an alarm retires a revoked capture even without a host rerender", async () => {
  vi.useFakeTimers();
  const clip = media();
  let allowed = true;
  permission.mockResolvedValue(clip.stream);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), {
    lease: () => ({ selection: "opaque", current: () => allowed }),
  }));
  await act(() => result.current.start());
  allowed = false;
  act(() => vi.advanceTimersByTime(60_000));
  expect(clip.stop).toHaveBeenCalledTimes(1);
  expect(result.current.state).toBe("idle");
  expect(result.current.errorKey).toBeNull();
  expect(apiFetch).not.toHaveBeenCalled();
});

it.each([
  { maxBytes: 8 * 1024 * 1024, bytes: 8 * 1024 * 1024 - 1, upload: true },
  { maxBytes: 8 * 1024 * 1024, bytes: 8 * 1024 * 1024, upload: false },
  { maxBytes: 5, bytes: 4, upload: true },
  { maxBytes: 5, bytes: 5, upload: false },
  { maxBytes: 5, bytes: 6, upload: false },
  { maxBytes: NaN, bytes: 8 * 1024 * 1024, upload: false },
])("discards on reaching a finite byte cap and keeps the hard cap for NaN", async ({ maxBytes, bytes, upload }) => {
  permission.mockResolvedValue(media().stream);
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: async () => ({ text: "recognized" }) } as Response);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease, maxBytes }));
  await act(() => result.current.start());
  act(() => recorders[0].chunk(bytes));
  await act(async () => result.current.stop());
  expect(apiFetch).toHaveBeenCalledTimes(upload ? 1 : 0);
  if (!upload) expect(result.current.errorKey).toContain("size limit");
});

it.each([
  { maxMs: 25, elapsed: 24, upload: true },
  { maxMs: 25, elapsed: 25, upload: false },
  { maxMs: 25, elapsed: 26, upload: false },
  { maxMs: NaN, elapsed: 60_000, upload: false },
])("enforces a finite custom duration and keeps the hard deadline for NaN", async ({ maxMs, elapsed, upload }) => {
  let now = 0;
  vi.spyOn(performance, "now").mockImplementation(() => now);
  permission.mockResolvedValue(media().stream);
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: async () => ({ text: "recognized" }) } as Response);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn(), { lease: validLease, maxMs }));
  await act(() => result.current.start());
  recorders[0].chunk();
  now = elapsed;
  await act(async () => result.current.stop());
  expect(apiFetch).toHaveBeenCalledTimes(upload ? 1 : 0);
});

it.each(["", "text/plain", ";codecs=opus", " ;codecs=opus"])("requires a nonempty supported actual MIME base at start", async mime => {
  recorderMime = mime;
  const clip = media();
  permission.mockResolvedValue(clip.stream);
  const { result } = renderHook(() => useVoiceRecorder(vi.fn()));
  await act(() => result.current.start());
  expect(result.current.state).toBe("idle");
  expect(result.current.errorKey).toBe("The recorded audio format is not supported.");
  expect(clip.stop).toHaveBeenCalledTimes(1);
  expect(apiFetch).not.toHaveBeenCalled();
});

it.each(["supplier", "unguarded"])("refuses a retained recorder start after its origin changes", async change => {
  const firstLease = () => ({ selection: "first", current: () => true });
  const nextLease = () => ({ selection: "next", current: () => true });
  permission.mockResolvedValue(media().stream);
  const { result, rerender } = renderHook(({ supplier }) => useVoiceRecorder(vi.fn(), { lease: supplier }), {
    initialProps: { supplier: firstLease as (() => ReturnType<typeof firstLease>) | undefined },
  });
  const retainedStart = result.current.start;
  rerender({ supplier: change === "supplier" ? nextLease : undefined });
  await act(() => retainedStart());
  expect(permission).not.toHaveBeenCalled();
  expect(apiFetch).not.toHaveBeenCalled();
});

it("keeps a retained recorder start for unchanged scope and delivers to the current editor", async () => {
  permission.mockResolvedValue(media().stream);
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: async () => ({ text: "recognized" }) } as Response);
  const first = vi.fn();
  const next = vi.fn();
  const { result, rerender } = renderHook(({ callback }) => useVoiceRecorder(callback, { lease: validLease }), { initialProps: { callback: first } });
  const retainedStart = result.current.start;
  rerender({ callback: next });
  await act(() => retainedStart());
  recorders[0].chunk();
  await act(async () => result.current.stop());
  expect(first).not.toHaveBeenCalled();
  expect(next).toHaveBeenCalledExactlyOnceWith("recognized");
});

it.each(["supplier", "unguarded", "reply"])("refuses a retained speaker action after its origin changes", async change => {
  const firstLease = () => ({ selection: "first", current: () => true });
  const nextLease = () => ({ selection: "next", current: () => true });
  const onError = vi.fn();
  vi.mocked(apiFetch).mockReturnValue(new Promise(() => {}));
  const { result, rerender } = renderHook(({ supplier, content }) => useSpeechPlayback({ content, lease: supplier, onError }), {
    initialProps: { supplier: firstLease as (() => ReturnType<typeof firstLease>) | undefined, content: "first" },
  });
  const retainedPlay = result.current.play;
  rerender({ supplier: change === "unguarded" ? undefined : change === "supplier" ? nextLease : firstLease, content: change === "reply" ? "next" : "first" });
  act(() => { void retainedPlay(); });
  expect(apiFetch).not.toHaveBeenCalled();
  expect(onError).not.toHaveBeenCalled();
});

it("keeps a retained Play for the same committed supplier and reply", async () => {
  installAudio();
  vi.mocked(apiFetch).mockResolvedValue(speech());
  const { result, rerender } = renderHook(({ onError }) => useSpeechPlayback({ content: "same reply", lease: validLease, onError }), { initialProps: { onError: vi.fn() } });
  const retainedPlay = result.current.play;
  rerender({ onError: vi.fn() });
  await act(() => retainedPlay());
  expect(apiFetch).toHaveBeenCalledTimes(1);
  expect(result.current.state).toBe("playing");
});

it.each([
  { points: 4096, upload: true },
  { points: 4097, upload: false },
])("counts the guarded raw limit in Unicode code points", async ({ points, upload }) => {
  installAudio();
  vi.mocked(apiFetch).mockResolvedValue(speech());
  const { result } = renderHook(() => useSpeechPlayback({ content: "😀".repeat(points), lease: validLease, onError: vi.fn() }));
  await act(() => result.current.play());
  expect(apiFetch).toHaveBeenCalledTimes(upload ? 1 : 0);
});

function CommitProbe({ removed, observe }: { removed: boolean; observe: () => void }) {
  useLayoutEffect(() => { if (removed) observe(); }, [removed, observe]);
  return null;
}

it("invalidates a retained idle recorder action before a surviving layout effect", async () => {
  const pending = deferred<MediaStream>();
  const clip = media();
  permission.mockReturnValue(pending.promise);
  let start = async () => {};
  function Owner() {
    const recorder = useVoiceRecorder(vi.fn());
    useLayoutEffect(() => { start = recorder.start; });
    return null;
  }
  const observe = () => { void start(); };
  const { rerender } = render(<><Owner /><CommitProbe removed={false} observe={observe} /></>);
  rerender(<><CommitProbe removed observe={observe} /></>);
  const requestsAtCommit = permission.mock.calls.length;
  await act(async () => pending.resolve(clip.stream));
  expect(requestsAtCommit).toBe(0);
  expect(recorders).toHaveLength(0);
});

it("invalidates retained Play before a surviving layout effect", () => {
  vi.mocked(apiFetch).mockReturnValue(new Promise(() => {}));
  let play = async () => {};
  function Owner() {
    const speaker = useSpeechPlayback({ content: "reply", onError: vi.fn() });
    useLayoutEffect(() => { play = speaker.play; });
    return null;
  }
  const observe = () => { void play(); };
  const { rerender } = render(<><Owner /><CommitProbe removed={false} observe={observe} /></>);
  rerender(<><CommitProbe removed observe={observe} /></>);
  expect(apiFetch).not.toHaveBeenCalled();
});

it("releases capture tracks at layout removal under StrictMode exactly once", async () => {
  const clip = media();
  permission.mockResolvedValue(clip.stream);
  let start = async () => {};
  let retiredAtCommit = false;
  function Owner() {
    const recorder = useVoiceRecorder(vi.fn());
    useLayoutEffect(() => { start = recorder.start; });
    return null;
  }
  const observe = () => { retiredAtCommit = clip.stop.mock.calls.length === 1; };
  const { rerender } = render(<StrictMode><Owner /><CommitProbe removed={false} observe={observe} /></StrictMode>);
  await act(() => start());
  recorders[0].chunk();
  rerender(<StrictMode><CommitProbe removed observe={observe} /></StrictMode>);
  expect(retiredAtCommit).toBe(true);
  expect(clip.stop).toHaveBeenCalledTimes(1);
  expect(permission).toHaveBeenCalledTimes(1);
  expect(apiFetch).not.toHaveBeenCalled();
});

it("aborts a pending JSON owner at layout removal before any passive cleanup", async () => {
  const body = deferred<{ text: string }>();
  const callback = vi.fn();
  permission.mockResolvedValue(media().stream);
  vi.mocked(apiFetch).mockResolvedValue({ ok: true, json: () => body.promise } as Response);
  let controls: ReturnType<typeof useVoiceRecorder> | undefined;
  let abortedAtCommit = false;
  function Owner() {
    const recorder = useVoiceRecorder(callback);
    useLayoutEffect(() => { controls = recorder; });
    return null;
  }
  const observe = () => { abortedAtCommit = vi.mocked(apiFetch).mock.calls[0][1]?.signal?.aborted === true; };
  const { rerender } = render(<><Owner /><CommitProbe removed={false} observe={observe} /></>);
  await act(() => controls!.start());
  recorders[0].chunk();
  await act(async () => controls!.stop());
  rerender(<><CommitProbe removed observe={observe} /></>);
  await act(async () => body.resolve({ text: "late" }));
  expect(abortedAtCommit).toBe(true);
  expect(callback).not.toHaveBeenCalled();
});

it("releases playing audio at layout removal under StrictMode exactly once", async () => {
  installAudio();
  vi.mocked(apiFetch).mockResolvedValue(speech());
  let play = async () => {};
  let retiredAtCommit = false;
  function Owner() {
    const speaker = useSpeechPlayback({ content: "reply", onError: vi.fn() });
    useLayoutEffect(() => { play = speaker.play; });
    return null;
  }
  const observe = () => { retiredAtCommit = audios[0].pause.mock.calls.length === 1; };
  const { rerender } = render(<StrictMode><Owner /><CommitProbe removed={false} observe={observe} /></StrictMode>);
  await act(() => play());
  rerender(<StrictMode><CommitProbe removed observe={observe} /></StrictMode>);
  expect(retiredAtCommit).toBe(true);
  expect(audios[0].pause).toHaveBeenCalledTimes(1);
  expect(URL.revokeObjectURL).toHaveBeenCalledTimes(1);
});

it("ordinary autoplay survives a same-props rerender before its timer and runs once", async () => {
  vi.useFakeTimers();
  installAudio();
  autoplayPreference.enabled = true;
  vi.mocked(apiFetch).mockResolvedValue(speech());
  const row = () => <PlayAudioButton content="eligible reply" conversationKey="same" autoPlayFresh />;
  const { rerender } = render(row());
  rerender(row());
  const requests = () => vi.mocked(apiFetch).mock.calls.filter(([url]) => String(url).includes("/api/voice/tts"));
  expect(requests()).toHaveLength(0);
  await act(async () => { vi.advanceTimersByTime(0); });
  expect(requests()).toHaveLength(1);
  expect(audios).toHaveLength(1);
  expect(screen.getByRole("button", { name: "Stop" })).toBeVisible();
  rerender(row());
  await act(async () => { vi.advanceTimersByTime(0); });
  expect(requests()).toHaveLength(1);
});

it.each(["loading", "playing"])("a suppressed row stays manual with autoplay enabled and Stop during %s", async phase => {
  vi.useFakeTimers();
  installAudio();
  autoplayPreference.enabled = true;
  const response = deferred<Response>();
  vi.mocked(apiFetch).mockImplementation(() => phase === "loading" ? response.promise : Promise.resolve(speech()));
  const row = () => <PlayAudioButton content="manual reply" conversationKey="same" autoPlayFresh={false} />;
  const { rerender } = render(row());
  rerender(row());
  await act(async () => { vi.advanceTimersByTime(0); });
  const requests = () => vi.mocked(apiFetch).mock.calls.filter(([url]) => String(url).includes("/api/voice/tts"));
  expect(requests()).toHaveLength(0);
  const button = screen.getByRole("button", { name: "Play aloud" });
  await act(async () => { fireEvent.click(button); });
  expect(requests()).toHaveLength(1);
  fireEvent.click(button);
  expect(requests()[0][1]?.signal?.aborted).toBe(true);
  if (phase === "loading") {
    await act(async () => response.resolve(speech()));
    expect(audios).toHaveLength(0);
    expect(URL.createObjectURL).not.toHaveBeenCalled();
  } else {
    expect(audios[0].pause).toHaveBeenCalledTimes(1);
    expect(URL.revokeObjectURL).toHaveBeenCalledTimes(1);
  }
  rerender(row());
  await act(async () => { vi.advanceTimersByTime(0); });
  expect(requests()).toHaveLength(1);
});
