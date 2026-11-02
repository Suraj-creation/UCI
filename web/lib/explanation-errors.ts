/** Application-owned recovery codes. Provider text never becomes player copy. */
export const EXPLANATION_FAILURE_CODES = [
  "tts_quota", "tts_auth", "tts_model", "tts_rate_limit", "tts_timeout", "tts_unavailable",
  "audio_invalid", "playback_blocked", "playback_failed",
  "policy_unavailable", "checkpoint_unavailable",
] as const;
export type ExplanationFailureCode = typeof EXPLANATION_FAILURE_CODES[number];
export class ExplanationFailure extends Error {
  constructor(readonly code: ExplanationFailureCode) { super(code); }
}
export function speechFailureCode(value: unknown): ExplanationFailureCode {
  return typeof value === "string" && EXPLANATION_FAILURE_CODES.some(code => code === value)
    ? value as ExplanationFailureCode : "tts_unavailable";
}
