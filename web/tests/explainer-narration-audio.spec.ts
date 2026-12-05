import { createHash, webcrypto } from "node:crypto";
import { vi } from "vitest";
import { describe, expect, it } from "vitest";
import { verifyNarrationAudio } from "@/lib/narration-audio";
const hash = (value: string) => createHash("sha256").update(value).digest("hex");
vi.stubGlobal("crypto", webcrypto);
const script = "The final clause is included.";
const narration = { id: "derived-turn", revision: hash(script), targetRevision: "a".repeat(64),
  deliveryRole: "full" as const, scriptDigest: hash(script), complete: true, script };
function envelope() {
  return { audio_base64: Buffer.from("complete audio").toString("base64"), media_type: "audio/mpeg", receipt: {
    v: 1, narration_revision: hash(script), target_revision: "a".repeat(64),
    raw_script_sha256: hash(script), raw_script_chars: 29,
    prepared_script_sha256: hash(script), prepared_script_chars: 29,
    preparation_policy: "spoken_prose_v1", preparation_version: 1, effective_budget: 3000,
    coverage: "whole", truncated: false, audio_sha256: hash("complete audio"), media_type: "audio/mpeg",
  } };
}
describe("strict narration audio", () => {
  it("returns decoded audio only after matching script, target and decoded digest", async () => {
    const value = await verifyNarrationAudio(envelope(), narration);
    expect(await value.blob.text()).toBe("complete audio");
    expect(value.receipt.audio_sha256).toBe(hash("complete audio"));
  });
  it("accepts a lesson-sized WAV payload without exhausting the regex stack", async () => {
    const bytes = Buffer.alloc(4 * 1024 * 1024, 0x5a);
    const value = envelope();
    value.audio_base64 = bytes.toString("base64");
    value.media_type = value.receipt.media_type = "audio/wav";
    value.receipt.audio_sha256 = createHash("sha256").update(bytes).digest("hex");

    const { blob } = await verifyNarrationAudio(value, narration);
    expect(blob.size).toBe(bytes.length);
    expect(blob.type).toBe("audio/wav");
  });
  it("verifies a well-formed payload at the server's decoded audio limit", async () => {
    const audio = Buffer.alloc(20 * 1024 * 1024, 0xa7);
    const value = envelope();
    value.audio_base64 = audio.toString("base64");
    value.receipt.audio_sha256 = createHash("sha256").update(audio).digest("hex");

    const verified = await verifyNarrationAudio(value, narration);
    expect(verified.blob.size).toBe(audio.length);
    expect(verified.receipt.audio_sha256).toBe(value.receipt.audio_sha256);
  });
  it("refuses audio above the decoded limit even when its encoded length is within bounds", async () => {
    const audio = Buffer.alloc(20 * 1024 * 1024 + 1, 0xa7);
    const value = envelope();
    value.audio_base64 = audio.toString("base64");
    value.receipt.audio_sha256 = createHash("sha256").update(audio).digest("hex");
    await expect(verifyNarrationAudio(value, narration)).rejects.toThrow();
  });
  it.each(["missing padding", "internal padding", "trailing newline"])("rejects base64 with %s", async issue => {
    const value = envelope();
    if (issue === "missing padding") value.audio_base64 = value.audio_base64.slice(0, -1);
    if (issue === "internal padding") value.audio_base64 = `=${value.audio_base64.slice(1)}`;
    if (issue === "trailing newline") value.audio_base64 += "\n";
    await expect(verifyNarrationAudio(value, narration)).rejects.toThrow("Invalid narration speech receipt");
  });
  it.each(["audio", "target", "script", "prepared", "truncated", "coverage", "budget", "empty", "media", "base64"])("rejects %s mismatch before playback", async field => {
    const value = envelope();
    if (field === "audio") value.receipt.audio_sha256 = "b".repeat(64);
    if (field === "target") value.receipt.target_revision = "b".repeat(64);
    if (field === "script") value.receipt.raw_script_sha256 = "b".repeat(64);
    if (field === "prepared") value.receipt.prepared_script_chars = 1;
    if (field === "truncated") value.receipt.truncated = true;
    if (field === "coverage") value.receipt.coverage = "partial";
    if (field === "budget") value.receipt.effective_budget = 1;
    if (field === "empty") value.audio_base64 = "";
    if (field === "media") value.media_type = "audio/wav";
    if (field === "base64") value.audio_base64 = "!!!!";
    await expect(verifyNarrationAudio(value, narration)).rejects.toThrow();
  });
});
