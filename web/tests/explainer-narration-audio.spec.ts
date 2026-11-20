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
