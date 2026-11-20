import type { ExplanationNarration, ExplanationSpeechReceipt, ExplanationWholeDelivery } from "./explanation-types";
const hash = (value: unknown): value is string => typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
const count = (value: unknown) => Number.isSafeInteger(value) && Number(value) > 0;
export function isSpeechReceipt(value: unknown): value is ExplanationSpeechReceipt {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const r = value as ExplanationSpeechReceipt;
  return Object.keys(r).length === 14 && r.v === 1 && hash(r.narration_revision) && typeof r.target_revision === "string" && !!r.target_revision
    && hash(r.raw_script_sha256) && r.raw_script_sha256 === r.narration_revision
    && hash(r.prepared_script_sha256) && hash(r.audio_sha256)
    && count(r.raw_script_chars) && count(r.prepared_script_chars) && count(r.effective_budget) && r.effective_budget <= 3000
    && r.prepared_script_chars <= r.effective_budget && r.preparation_policy === "spoken_prose_v1" && r.preparation_version === 1
    && r.coverage === "whole" && r.truncated === false && typeof r.media_type === "string" && /^audio\/[a-z0-9.+-]+$/i.test(r.media_type);
}
export function matchesSpeechReceipt(value: unknown, narration: ExplanationNarration): value is ExplanationSpeechReceipt {
  return isSpeechReceipt(value) && narration.complete && value.narration_revision === narration.revision
    && value.raw_script_sha256 === narration.scriptDigest && value.target_revision === narration.targetRevision;
}
export function isWholeDelivery(value: unknown): value is ExplanationWholeDelivery {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const r = value as ExplanationWholeDelivery;
  return Object.keys(r).length === 5 && typeof r.attemptId === "string" && !!r.attemptId && r.attemptId.length <= 512
    && r.coverage === "whole" && r.startedFromZero === true && r.naturalEnd === true && r.unskipped === true;
}
export function hasWholeDelivery(narration: ExplanationNarration) {
  return narration.deliveryRole === "full" && matchesSpeechReceipt(narration.speechReceipt, narration) && isWholeDelivery(narration.wholeDelivery);
}
