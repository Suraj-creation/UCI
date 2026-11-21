/** Isolated S-VOICE candidate. Energy is not proof of human speech or echo rejection. */
export function createPcmUtteranceDetector(options: {
  sampleRate: number;
  onOnset(): boolean;
  onUtterance(samples: Float32Array, metadata: { reason: "silence" | "duration"; speechSamples: number }): void;
  onDiscard?(): void;
}) {
  const rate = options.sampleRate;
  if (!Number.isInteger(rate) || rate < 8000 || rate > 96000) throw new Error("Unsupported capture sample rate");
  const frameSize = Math.round(rate * 0.02), historyFrames = 13; // 200 ms before 60 ms onset confirmation.
  let disposed = false, active = false, blocked = false, attack = 0, quietFrames = 0;
  let speechSamples = 0, elapsedSamples = 0;
  let partial = new Float32Array(frameSize), partialLength = 0;
  let history: Float32Array[] = [], utterance: Float32Array[] = [];
  function reset() { active = false; attack = 0; quietFrames = 0; speechSamples = 0; elapsedSamples = 0; utterance = []; }
  function process(frame: Float32Array) {
    let energy = 0;
    for (const sample of frame) energy += sample * sample;
    const voiced = Math.sqrt(energy / frame.length) >= 0.015;
    history.push(frame);
    if (history.length > historyFrames) history.shift();
    if (blocked) {
      quietFrames = voiced ? 0 : quietFrames + 1;
      if (quietFrames >= 35) { blocked = false; reset(); }
      return;
    }
    if (!active) {
      attack = voiced ? attack + 1 : 0;
      if (attack < 3) return;
      // The callback synchronously stops the existing player, before any STT work.
      if (!options.onOnset() || disposed) { blocked = true; reset(); return; }
      active = true; utterance = [...history];
      speechSamples = elapsedSamples = 3 * frameSize;
      quietFrames = 0;
      return;
    }
    utterance.push(frame); elapsedSamples += frameSize;
    speechSamples += voiced ? frameSize : 0;
    quietFrames = voiced ? 0 : quietFrames + 1;
    const reason: "duration" | "silence" | null = elapsedSamples >= rate * 15 ? "duration" : quietFrames >= 35 ? "silence" : null;
    if (!reason) return;
    const accepted = speechSamples >= Math.ceil(rate * 0.12);
    const count = utterance.reduce((sum, chunk) => sum + chunk.length, 0);
    const samples = accepted ? new Float32Array(count) : null;
    if (samples) { let offset = 0; for (const chunk of utterance) { samples.set(chunk, offset); offset += chunk.length; } }
    const metadata = { reason, speechSamples };
    reset(); blocked = reason === "duration";
    if (samples) options.onUtterance(samples, metadata);
    else options.onDiscard?.();
  }
  return {
    push(samples: Float32Array) {
      if (disposed) return;
      for (let index = 0; index < samples.length && !disposed; index++) {
        partial[partialLength++] = Number.isFinite(samples[index]) ? samples[index] : 0;
        if (partialLength === frameSize) {
          const frame = partial; partial = new Float32Array(frameSize); partialLength = 0;
          process(frame);
        }
      }
    },
    dispose() { disposed = true; reset(); history = []; partial.fill(0); partialLength = 0; },
  };
}

/** PCM is transient; this complete WAV is passed only to the existing STT route. */
export function pcmWave(samples: Float32Array, sampleRate: number): Blob {
  const bytes = new ArrayBuffer(44 + samples.length * 2), data = new DataView(bytes);
  const tag = (offset: number, value: string) => { for (let n = 0; n < value.length; n++) data.setUint8(offset + n, value.charCodeAt(n)); };
  tag(0, "RIFF"); data.setUint32(4, bytes.byteLength - 8, true); tag(8, "WAVE"); tag(12, "fmt ");
  data.setUint32(16, 16, true); data.setUint16(20, 1, true); data.setUint16(22, 1, true);
  data.setUint32(24, sampleRate, true); data.setUint32(28, sampleRate * 2, true);
  data.setUint16(32, 2, true); data.setUint16(34, 16, true); tag(36, "data"); data.setUint32(40, samples.length * 2, true);
  for (let n = 0; n < samples.length; n++) {
    const value = Number.isFinite(samples[n]) ? Math.max(-1, Math.min(1, samples[n])) : 0;
    data.setInt16(44 + n * 2, value < 0 ? value * 32768 : value * 32767, true);
  }
  return new Blob([bytes], { type: "audio/wav" });
}
