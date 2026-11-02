import { afterEach, expect, it, vi } from "vitest";
import { openInteractiveVoiceCapture } from "@/lib/interactive-voice-capture";

const originalDevices = Object.getOwnPropertyDescriptor(navigator, "mediaDevices");
afterEach(() => {
  vi.unstubAllGlobals();
  if (originalDevices) Object.defineProperty(navigator, "mediaDevices", originalDevices);
  else Reflect.deleteProperty(navigator, "mediaDevices");
});
function devices(permission: () => Promise<MediaStream>) {
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: { getUserMedia: permission } });
  vi.stubGlobal("isSecureContext", true);
}
function stream() {
  const track = { stop: vi.fn(), getSettings: () => ({ echoCancellation: true, noiseSuppression: true, autoGainControl: true }),
    addEventListener: vi.fn(), removeEventListener: vi.fn() };
  return { media: { getTracks: () => [track], getAudioTracks: () => [track] } as unknown as MediaStream, track };
}
const callbacks = () => ({ onOnset: vi.fn(() => true), onClip: vi.fn(), onDiscard: vi.fn(), onFailure: vi.fn() });
it("releases permission granted after cancellation without creating an audio graph", async () => {
  let grant!: (value: MediaStream) => void;
  devices(() => new Promise(resolve => { grant = resolve; }));
  const context = vi.fn(); vi.stubGlobal("AudioContext", context); vi.stubGlobal("AudioWorkletNode", vi.fn());
  const controller = new AbortController(), media = stream();
  const start = openInteractiveVoiceCapture({ signal: controller.signal, ...callbacks() });
  controller.abort(); grant(media.media);
  await expect(start).rejects.toMatchObject({ name: "AbortError" });
  expect(media.track.stop).toHaveBeenCalledOnce();
  expect(context).not.toHaveBeenCalled();
});
it("backgrounding a permission prompt cannot be undone by returning before its stream arrives", async () => {
  let grant!: (value: MediaStream) => void;
  devices(() => new Promise(resolve => { grant = resolve; }));
  const context = vi.fn(); vi.stubGlobal("AudioContext", context); vi.stubGlobal("AudioWorkletNode", vi.fn());
  const original = Object.getOwnPropertyDescriptor(document, "visibilityState"), media = stream();
  const start = openInteractiveVoiceCapture({ signal: new AbortController().signal, ...callbacks() });
  try {
    Object.defineProperty(document, "visibilityState", { configurable: true, value: "hidden" }); document.dispatchEvent(new Event("visibilitychange"));
    Object.defineProperty(document, "visibilityState", { configurable: true, value: "visible" });
    grant(media.media);
    await expect(start).rejects.toMatchObject({ name: "AbortError" });
    expect(context).not.toHaveBeenCalled();
    expect(media.track.stop).toHaveBeenCalledOnce();
  } finally { if (original) Object.defineProperty(document, "visibilityState", original); else Reflect.deleteProperty(document, "visibilityState"); }
});
it("detaches processor callbacks, ends tracks and closes the graph on device loss", async () => {
  const media = stream(); devices(async () => media.media);
  const source = { connect: vi.fn(), disconnect: vi.fn() };
  const gain = { gain: { value: 1 }, connect: vi.fn(), disconnect: vi.fn() };
  const port = { onmessage: null as ((event: MessageEvent<Float32Array>) => void) | null, postMessage: vi.fn(), close: vi.fn() };
  const processor = { port, connect: vi.fn(), disconnect: vi.fn(), onprocessorerror: null };
  const context = { sampleRate: 16000, state: "running", destination: {}, onstatechange: null,
    audioWorklet: { addModule: vi.fn(async () => {}) }, createMediaStreamSource: () => source,
    createGain: () => gain, resume: vi.fn(async () => {}), close: vi.fn(async () => {}) };
  vi.stubGlobal("AudioContext", class { constructor() { return context; } });
  vi.stubGlobal("AudioWorkletNode", class { constructor() { return processor; } });
  const events = callbacks();
  const capture = await openInteractiveVoiceCapture({ signal: new AbortController().signal, ...events });
  const deliver = port.onmessage!;
  expect(capture.settings).toEqual({ sampleRate: 16000, echoCancellation: true, noiseSuppression: true, autoGainControl: true });
  const ended = media.track.addEventListener.mock.calls.find(call => call[0] === "ended")![1] as () => void;
  ended();
  expect(events.onFailure).toHaveBeenCalledWith("microphone_disconnected");
  expect(port.onmessage).toBeNull();
  expect(media.track.stop).toHaveBeenCalledOnce();
  expect(context.close).toHaveBeenCalledOnce();
  expect(port.close).toHaveBeenCalledOnce();
  expect(processor.disconnect).toHaveBeenCalledOnce();
  deliver({ data: new Float32Array(960).fill(0.1) } as MessageEvent<Float32Array>);
  expect(events.onOnset).not.toHaveBeenCalled();
  expect(events.onClip).not.toHaveBeenCalled();
  capture.stop();
  expect(media.track.stop).toHaveBeenCalledOnce();
});
