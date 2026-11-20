import { expect, it } from "vitest";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import path from "node:path";
import { createPcmUtteranceDetector, pcmWave } from "@/lib/interactive-voice-detector";

function fixture() {
  const clips: { samples: Float32Array; reason: string; speechSamples: number }[] = [];
  let onsets = 0, accepted = true;
  const detector = createPcmUtteranceDetector({ sampleRate: 16000,
    onOnset() { onsets++; return accepted; },
    onUtterance(samples, metadata) { clips.push({ samples, ...metadata }); },
  });
  // Hand-derived 20 ms frames: 320 samples at 16 kHz.
  const frame = (value: number, count = 1) => { for (let n = 0; n < count; n++) detector.push(new Float32Array(320).fill(value)); };
  return { clips, frame, detector, onsets: () => onsets, reject: () => { accepted = false; } };
}
it("cuts off at confirmed onset and retains 200 ms preceding the first speech frame", () => {
  const f = fixture(); f.frame(0.001, 20); f.frame(0.1, 3);
  expect(f.onsets()).toBe(1);
  expect(f.clips).toHaveLength(0);
  f.frame(0.1, 7); f.frame(0, 34);
  expect(f.clips).toHaveLength(0);
  f.frame(0);
  expect(f.clips).toHaveLength(1);
  const samples = f.clips[0].samples;
  expect(samples.length).toBe(17600); // 200 + 200 + 700 ms, at 16 kHz.
  expect(samples[3199]).toBeCloseTo(0.001);
  expect(samples[3200]).toBeCloseTo(0.1);
  expect(samples[6399]).toBeCloseTo(0.1);
  expect(samples[6400]).toBe(0);
});
it("bounds continuous speech and recovers for another utterance after silence", () => {
  const f = fixture(); f.frame(0, 10); f.frame(0.1, 750);
  expect(f.clips).toHaveLength(1);
  expect(f.clips[0].reason).toBe("duration");
  expect(f.clips[0].speechSamples).toBe(240000);
  f.frame(0.1, 50); // one long utterance must not become repeated questions.
  expect(f.onsets()).toBe(1);
  f.frame(0, 35); f.frame(0.1, 10); f.frame(0, 35);
  expect(f.onsets()).toBe(2);
  expect(f.clips).toHaveLength(2);
});
it("silence, low noise and a short transient never become submitted clips", () => {
  const f = fixture(); f.frame(0, 500); f.frame(0.002, 500); f.frame(0.1, 2); f.frame(0, 35);
  expect(f.onsets()).toBe(0);
  expect(f.clips).toHaveLength(0);
  f.frame(0.1, 3); f.frame(0, 35); // onset can stop teaching; a too-short clip is discarded.
  expect(f.onsets()).toBe(1);
  expect(f.clips).toHaveLength(0);
});
it("rejected onset and cancellation discard PCM and release buffered speech", () => {
  const f = fixture(); f.reject(); f.frame(0.1, 10); f.frame(0, 35);
  expect(f.clips).toHaveLength(0);
  f.detector.dispose(); f.frame(0.1, 1000);
  expect(f.onsets()).toBe(1);
  expect(f.clips).toHaveLength(0);
});
it("encodes the complete clip as mono little-endian PCM16 WAV without trimming its tail", async () => {
  const blob = pcmWave(new Float32Array([0, 1, -1, 0.5]), 16000);
  const bytes = new DataView(await blob.arrayBuffer());
  expect(blob.type).toBe("audio/wav");
  expect(bytes.byteLength).toBe(52);
  expect(bytes.getUint32(24, true)).toBe(16000);
  expect(bytes.getUint32(40, true)).toBe(8);
  expect(bytes.getInt16(44, true)).toBe(0);
  expect(bytes.getInt16(46, true)).toBe(32767);
  expect(bytes.getInt16(48, true)).toBe(-32768);
  expect(bytes.getInt16(50, true)).toBe(16383);
});
it("the actual worklet mixes every channel into complete 20 ms frames and stops posting on teardown", () => {
  const posted: Float32Array[] = [];
  class WorkletBase {
    port = { onmessage: null as ((event: { data: string }) => void) | null,
      postMessage(samples: Float32Array) { posted.push(new Float32Array(samples)); } };
  }
  let Processor!: new () => WorkletBase & { process(inputs: Float32Array[][]): boolean };
  const source = readFileSync(path.resolve("public/voice/interactive-capture-worklet.js"), "utf8");
  vm.runInNewContext(source, { AudioWorkletProcessor: WorkletBase, sampleRate: 16000,
    registerProcessor(_name: string, value: typeof Processor) { Processor = value; } });
  const processor = new Processor();
  for (const length of [128, 128, 64]) processor.process([[new Float32Array(length).fill(0.5), new Float32Array(length).fill(-0.1)]]);
  expect(posted).toHaveLength(1); expect(posted[0].length).toBe(320);
  expect(posted[0][0]).toBeCloseTo(0.2); expect(posted[0][319]).toBeCloseTo(0.2);
  processor.port.onmessage!({ data: "stop" });
  expect(processor.process([[new Float32Array(320).fill(1)]])).toBe(false);
  expect(posted).toHaveLength(1);
});
