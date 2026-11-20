import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { useVoiceRecorder } from "@/hooks/useVoiceRecorder";

const request = vi.hoisted(() => vi.fn());
vi.mock("@/lib/api", () => ({ apiFetch: request, apiUrl: (path: string) => path }));

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: Error) => void;
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

class Recorder {
  static instances: Recorder[] = [];
  state = "inactive";
  mimeType = "audio/webm;codecs=opus";
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  onstop: (() => unknown) | null = null;
  onerror: (() => void) | null = null;
  constructor() { Recorder.instances.push(this); }
  start() { this.state = "recording"; }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["question"]) });
    void this.onstop?.();
  }
}

const originalDevices = Object.getOwnPropertyDescriptor(navigator, "mediaDevices");
let permission: ReturnType<typeof vi.fn>;
let trackStop: ReturnType<typeof vi.fn>;
let stream: MediaStream;
beforeEach(() => {
  request.mockReset();
  Recorder.instances = [];
  trackStop = vi.fn();
  stream = { getTracks: () => [{ stop: trackStop }] } as unknown as MediaStream;
  permission = vi.fn(async () => stream);
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: { getUserMedia: permission } });
  vi.stubGlobal("MediaRecorder", Recorder);
});
afterEach(() => {
  vi.unstubAllGlobals();
  if (originalDevices) Object.defineProperty(navigator, "mediaDevices", originalDevices);
  else Reflect.deleteProperty(navigator, "mediaDevices");
});

it("cancels pending permission without capturing or transcribing the late stream", async () => {
  const pending = deferred<MediaStream>();
  permission.mockReturnValueOnce(pending.promise);
  const onTranscript = vi.fn();
  const view = renderHook(() => useVoiceRecorder(onTranscript));
  let start!: Promise<void>;
  act(() => { start = view.result.current.start(); });
  act(() => { view.result.current.cancel(); });
  await act(async () => { pending.resolve(stream); await start; });
  expect(trackStop).toHaveBeenCalledOnce();
  expect(Recorder.instances).toHaveLength(0);
  expect(request).not.toHaveBeenCalled();
  expect(onTranscript).not.toHaveBeenCalled();
  expect(view.result.current.state).toBe("idle");
  view.unmount();
});

it("aborts transcription and fences its late result and failure from a newer recording", async () => {
  const oldResponse = deferred<Response>();
  request.mockReturnValueOnce(oldResponse.promise);
  const onTranscript = vi.fn();
  const view = renderHook(() => useVoiceRecorder(onTranscript));
  await act(async () => { await view.result.current.start(); });
  act(() => { view.result.current.stop(); });
  expect(view.result.current.state).toBe("transcribing");
  const signal = request.mock.calls[0][1].signal as AbortSignal;
  act(() => { view.result.current.cancel(); });
  expect(signal.aborted).toBe(true);
  await act(async () => { await view.result.current.start(); });
  await act(async () => { oldResponse.resolve({ ok: true, json: async () => ({ text: "obsolete question" }) } as Response); });
  expect(view.result.current.state).toBe("recording");
  expect(onTranscript).not.toHaveBeenCalled();

  const failedResponse = deferred<Response>();
  request.mockReturnValueOnce(failedResponse.promise);
  act(() => { view.result.current.stop(); });
  act(() => { view.result.current.cancel(); });
  await act(async () => { await view.result.current.start(); });
  await act(async () => { failedResponse.reject(new Error("obsolete provider failure")); });
  expect(view.result.current.state).toBe("recording");
  expect(view.result.current.error).toBeNull();
  view.unmount();
});

it("recovers by explicit retry after permission denial and delivers one ordinary transcript", async () => {
  permission.mockRejectedValueOnce(new DOMException("denied", "NotAllowedError"));
  request.mockResolvedValueOnce({ ok: true, json: async () => ({ text: "  retained question  " }) });
  const onTranscript = vi.fn();
  const view = renderHook(() => useVoiceRecorder(onTranscript));
  await act(async () => { await view.result.current.start(); });
  expect(view.result.current.error).toBe("Microphone permission denied.");
  expect(view.result.current.state).toBe("idle");
  expect(request).not.toHaveBeenCalled();
  await act(async () => { await view.result.current.start(); });
  await act(async () => { view.result.current.stop(); });
  expect(onTranscript).toHaveBeenCalledExactlyOnceWith("retained question");
  expect(view.result.current.state).toBe("idle");
  expect(view.result.current.error).toBeNull();
  expect(trackStop).toHaveBeenCalledOnce();
  view.unmount();
});

it("releases active capture on unmount without uploading the discarded clip", async () => {
  const view = renderHook(() => useVoiceRecorder(vi.fn()));
  await act(async () => { await view.result.current.start(); });
  view.unmount();
  expect(Recorder.instances[0].state).toBe("inactive");
  expect(trackStop).toHaveBeenCalledOnce();
  expect(request).not.toHaveBeenCalled();
});
