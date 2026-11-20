import type { ExplanationNarration } from "../../features/chat/model/explanation-types";
import type { ExplanationToken } from "../../features/chat/model/explanation";
export const SCRIPT_HASH = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
export function speechReceipt(narration: ExplanationNarration) {
  return { v: 1 as const, narration_revision: narration.revision, target_revision: narration.targetRevision,
    raw_script_sha256: narration.scriptDigest, raw_script_chars: 30, prepared_script_sha256: SCRIPT_HASH,
    prepared_script_chars: 30, preparation_policy: "spoken_prose_v1" as const, preparation_version: 1 as const,
    effective_budget: 3000, coverage: "whole" as const, truncated: false as const,
    audio_sha256: "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc", media_type: "audio/mpeg" };
}
export function wholeDelivery(token: ExplanationToken) {
  return { attemptId: token.attemptId!, coverage: "whole" as const, startedFromZero: true as const,
    naturalEnd: true as const, unskipped: true as const };
}
