import type { ExplanationNarration, ExplanationSpeechReceipt } from "@/features/chat/model/explanation-types";
import { matchesSpeechReceipt } from "@/features/chat/model/explanation-delivery";

const MAX_AUDIO_BYTES = 20 * 1024 * 1024;

export async function sha256(value: string | Uint8Array): Promise<string> {
  const data = typeof value === "string" ? new TextEncoder().encode(value) : value;
  const digest = await globalThis.crypto.subtle.digest("SHA-256", data as BufferSource);
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
}
export async function verifyNarrationAudio(envelope: unknown, narration: ExplanationNarration & { script: string }): Promise<{
  blob: Blob; receipt: ExplanationSpeechReceipt;
}> {
  const fail = () => { throw new Error("Invalid narration speech receipt"); };
  if (!envelope || typeof envelope !== "object" || Array.isArray(envelope)) return fail();
  const raw = envelope as Record<string, unknown>, receipt = raw.receipt;
  const encoded = raw.audio_base64;
  if (!matchesSpeechReceipt(receipt, narration) || raw.media_type !== receipt.media_type
    || typeof encoded !== "string" || !encoded || encoded.length % 4 !== 0) return fail();
  const padding = encoded.endsWith("==") ? 2 : encoded.endsWith("=") ? 1 : 0;
  const decodedLength = encoded.length / 4 * 3 - padding;
  // A scan for invalid characters keeps the stack bounded for long audio.
  if (decodedLength > MAX_AUDIO_BYTES
    || /[^A-Za-z0-9+/]/.test(encoded.slice(0, encoded.length - padding))) return fail();
  const script = narration.script;
  const normalized = script.replace(/\r\n/g, "\n").normalize("NFC");
  if (/[\p{Cc}\p{Cf}\p{Cs}]/u.test(normalized.replace(/[\t\n]/g, ""))) return fail();
  const prepared = normalized.replace(/[^\S\n]+/gu, " ").trim();
  if (Array.from(script).length !== receipt.raw_script_chars || Array.from(prepared).length !== receipt.prepared_script_chars
    || await sha256(script) !== receipt.raw_script_sha256 || await sha256(prepared) !== receipt.prepared_script_sha256) return fail();
  const binary = atob(encoded);
  if (binary.length !== decodedLength) return fail();
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < bytes.length; index++) bytes[index] = binary.charCodeAt(index);
  if (await sha256(bytes) !== receipt.audio_sha256) return fail();
  return { blob: new Blob([bytes], { type: receipt.media_type }), receipt: Object.freeze({ ...receipt }) };
}
