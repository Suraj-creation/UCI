/** Shared data contracts; no React, persistence, coordinator or transport imports. */
export type ExplanationExperience = Readonly<{
  v: 1; id: string; scope: string; rootSessionId: string; mode: "quiet" | "interactive";
}>;
export type ExplanationSource = Readonly<{ sessionId: string; messageId: string; unitId: string; revision: string }>;
export type ExplanationTarget = Readonly<{
  key: string;
  revision: string;
  source: ExplanationSource;
} & ({ kind: "home_unit" } | {
  kind: "exploration_answer";
  answer: Readonly<{ sessionId: string; messageId: string; turnId: string }>;
})>;
export type ExplanationBatch = Readonly<{
  sessionId: string;
  messageId: string;
  turnId: string;
  contentRevision: string;
  unitContract: "lu1";
  /** Renderer-validated ordered teaching units, excluding the Continue/next marker. */
  displayedUnitIds: readonly string[];
}>;
export type ExplanationNarration = Readonly<{
  id: string;
  revision: string;
  targetRevision: string;
  deliveryRole: "full" | "recap" | "clarification";
  scriptDigest: string;
  complete: boolean;
  speechReceipt?: ExplanationSpeechReceipt;
  wholeDelivery?: ExplanationWholeDelivery;
}>;
export type ExplanationSpeechReceipt = Readonly<{
  v: 1; narration_revision: string; target_revision: string;
  raw_script_sha256: string; raw_script_chars: number;
  prepared_script_sha256: string; prepared_script_chars: number;
  preparation_policy: "spoken_prose_v1"; preparation_version: 1; effective_budget: number;
  coverage: "whole"; truncated: false; audio_sha256: string; media_type: string;
}>;
export type ExplanationWholeDelivery = Readonly<{
  attemptId: string; coverage: "whole"; startedFromZero: true; naturalEnd: true; unskipped: true;
}>;
export type ExplanationProgressState = "not_started" | "started" | "completed" | "uncertain";
export type ExplanationProgress = Readonly<{ revision: string; state: ExplanationProgressState }>;
/** Durable-data view of the one coordinator; helpers never create another authority. */
export type ExplanationCheckpointState = Readonly<{
  enabled: boolean;
  experience: ExplanationExperience | null;
  /** Explicit mode exit revokes teaching while preserving readable context. */
  modeExited: boolean;
  epoch: number;
  intentId: string;
  batch: ExplanationBatch | null;
  homeTargets: readonly ExplanationTarget[];
  unitNarrations: Readonly<Record<string, ExplanationNarration>>;
  progress: Readonly<Record<string, ExplanationProgress>>;
}>;
