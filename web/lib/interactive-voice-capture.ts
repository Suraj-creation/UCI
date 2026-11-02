import { createPcmUtteranceDetector, pcmWave } from "./interactive-voice-detector";

export type InteractiveCaptureFailure = "capture_unavailable" | "capture_failed" | "microphone_disconnected" | "capture_backgrounded";
export type InteractiveCaptureOptions = {
  signal: AbortSignal;
  onOnset(): boolean;
  onClip(clip: Blob): void;
  onDiscard(): void;
  onFailure(code: InteractiveCaptureFailure): void;
};
export type InteractiveVoiceCapture = {
  stop(): void;
  settings: Readonly<{ sampleRate: number; echoCancellation: boolean; noiseSuppression: boolean; autoGainControl: boolean }>;
};

/** Candidate only: explicit acquisition, transient PCM and no speech/admission ownership. */
export async function openInteractiveVoiceCapture(options: InteractiveCaptureOptions): Promise<InteractiveVoiceCapture> {
  const backgrounded = () => document.visibilityState === "hidden";
  if (typeof window === "undefined" || !globalThis.isSecureContext || backgrounded()
    || !navigator.mediaDevices?.getUserMedia || typeof AudioContext === "undefined" || typeof AudioWorkletNode === "undefined") {
    throw new Error("capture_unavailable");
  }
  let closed = false, stream: MediaStream | null = null, context: AudioContext | null = null;
  let source: MediaStreamAudioSourceNode | null = null, node: AudioWorkletNode | null = null, gain: GainNode | null = null;
  let detector: ReturnType<typeof createPcmUtteranceDetector> | null = null;
  const cleanups: (() => void)[] = [];
  const stop = () => {
    if (closed) return;
    closed = true;
    options.signal.removeEventListener("abort", stop);
    for (const cleanup of cleanups.splice(0)) cleanup();
    detector?.dispose(); detector = null;
    if (node) { node.port.onmessage = null; node.onprocessorerror = null;
      try { node.port.postMessage("stop"); node.port.close(); node.disconnect(); } catch { /* Release remaining resources. */ } }
    try { source?.disconnect(); gain?.disconnect(); } catch { /* A disconnected graph still needs track release. */ }
    if (context) { context.onstatechange = null; void context.close().catch(() => {}); }
    stream?.getTracks().forEach(track => track.stop()); stream = null;
  };
  const assertOpen = () => { if (closed || options.signal.aborted) throw new DOMException("Capture cancelled", "AbortError"); };
  const fail = (code: InteractiveCaptureFailure) => { if (closed) return; stop(); options.onFailure(code); };
  options.signal.addEventListener("abort", stop, { once: true });
  try {
    assertOpen();
    const background = () => { if (backgrounded()) fail("capture_backgrounded"); };
    const pagehide = () => fail("capture_backgrounded");
    document.addEventListener("visibilitychange", background); window.addEventListener("pagehide", pagehide);
    cleanups.push(() => { document.removeEventListener("visibilitychange", background); window.removeEventListener("pagehide", pagehide); });
    const acquired = await navigator.mediaDevices.getUserMedia({ audio: {
      channelCount: 1, echoCancellation: { exact: true }, noiseSuppression: true, autoGainControl: true,
    }, video: false });
    if (closed || options.signal.aborted) { acquired.getTracks().forEach(track => track.stop()); assertOpen(); }
    stream = acquired;
    const track = stream.getAudioTracks()[0];
    if (!track || track.getSettings().echoCancellation !== true) throw new Error("capture_unavailable");
    const ended = () => fail("microphone_disconnected");
    track.addEventListener("ended", ended); cleanups.push(() => track.removeEventListener("ended", ended));
    context = new AudioContext();
    await context.audioWorklet.addModule("/voice/interactive-capture-worklet.js"); assertOpen();
    await context.resume(); assertOpen();
    if (backgrounded() || context.state !== "running") throw new Error("capture_unavailable");
    const rate = context.sampleRate;
    detector = createPcmUtteranceDetector({ sampleRate: rate,
      onOnset: () => !closed && options.onOnset(),
      onUtterance: samples => { if (!closed) options.onClip(pcmWave(samples, rate)); },
      onDiscard: () => { if (!closed) options.onDiscard(); },
    });
    node = new AudioWorkletNode(context, "aven-interactive-capture", { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1] });
    node.port.onmessage = (event: MessageEvent<unknown>) => {
      if (closed || !(event.data instanceof Float32Array)) return;
      try { detector?.push(event.data); } catch { fail("capture_failed"); }
    };
    node.onprocessorerror = () => fail("capture_failed");
    context.onstatechange = () => { if (context?.state !== "running") fail("capture_backgrounded"); };
    source = context.createMediaStreamSource(stream); gain = context.createGain(); gain.gain.value = 0;
    source.connect(node); node.connect(gain); gain.connect(context.destination);
    const settings = track.getSettings();
    return { stop, settings: Object.freeze({ sampleRate: rate, echoCancellation: settings.echoCancellation === true,
      noiseSuppression: settings.noiseSuppression === true, autoGainControl: settings.autoGainControl === true }) };
  } catch (error) { stop(); throw error; }
}
