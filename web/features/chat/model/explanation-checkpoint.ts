import type {
  ExplanationBatch,
  ExplanationNarration,
  ExplanationCheckpointState,
  ExplanationProgressState,
  ExplanationTarget,
} from "./explanation-types";
import { isWholeDelivery, matchesSpeechReceipt } from "./explanation-delivery";
export type { ExplanationProgressState } from "./explanation-types";

export type ExplanationCheckpointOwner = Readonly<{ experienceId: string | null; epoch: number; intentId: string }>;
export type ExplanationCheckpointUnit = Readonly<{
  target: ExplanationTarget & { kind: "home_unit" };
  state: ExplanationProgressState;
  /** Older identity-only records remain readable but cannot establish delivery. */
  narration: ExplanationNarration | null;
}>;
export type ExplanationCheckpointDraft = Readonly<{
  v: 1;
  mode: "quiet" | "interactive" | "default";
  experience_id: string;
  batch: ExplanationBatch | null;
  return_unit: string | null;
  units: readonly ExplanationCheckpointUnit[];
}>;
export type ExplanationCheckpoint = ExplanationCheckpointDraft & Readonly<{ revision: number }>;

export function explanationCheckpointOwner(snapshot: ExplanationCheckpointState): ExplanationCheckpointOwner {
  return Object.freeze({ experienceId: snapshot.experience?.id ?? null, epoch: snapshot.epoch, intentId: snapshot.intentId });
}
export function isCurrentCheckpointOwner(snapshot: ExplanationCheckpointState, owner: ExplanationCheckpointOwner) {
  return (snapshot.enabled || snapshot.modeExited) && snapshot.experience?.id === owner.experienceId
    && snapshot.epoch === owner.epoch && snapshot.intentId === owner.intentId;
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function exact(value: Record<string, unknown>, fields: readonly string[]) {
  return Object.keys(value).length === fields.length && fields.every(field => Object.hasOwn(value, field));
}
function text(value: unknown, max = 512): value is string {
  return typeof value === "string" && value.length > 0 && Array.from(value).length <= max;
}
function batch(value: unknown): value is ExplanationBatch {
  return record(value) && exact(value, ["sessionId", "messageId", "turnId", "contentRevision", "unitContract", "displayedUnitIds"])
    && text(value.sessionId, 100) && text(value.messageId) && text(value.turnId, 100) && text(value.contentRevision)
    && value.unitContract === "lu1" && Array.isArray(value.displayedUnitIds)
    && value.displayedUnitIds.length > 0 && value.displayedUnitIds.length <= 128
    && value.displayedUnitIds.every(item => text(item)) && new Set(value.displayedUnitIds).size === value.displayedUnitIds.length;
}
function target(value: unknown): value is ExplanationCheckpointUnit["target"] {
  if (!record(value) || !exact(value, ["kind", "key", "revision", "source"]) || value.kind !== "home_unit"
    || !text(value.key) || !text(value.revision) || !record(value.source)) return false;
  const source = value.source;
  return exact(source, ["sessionId", "messageId", "unitId", "revision"])
    && text(source.sessionId, 100) && text(source.messageId) && text(source.unitId) && text(source.revision)
    && source.revision === value.revision;
}
function narration(value: unknown): value is ExplanationNarration {
  const fields = ["id", "revision", "targetRevision", "deliveryRole", "scriptDigest", "complete"];
  return record(value) && exact(value, [...fields,
    ...(Object.hasOwn(value, "speechReceipt") ? ["speechReceipt"] : []), ...(Object.hasOwn(value, "wholeDelivery") ? ["wholeDelivery"] : [])])
    && text(value.id) && text(value.revision) && text(value.targetRevision) && text(value.scriptDigest)
    && ["full", "recap", "clarification"].includes(String(value.deliveryRole)) && typeof value.complete === "boolean"
    && (!Object.hasOwn(value, "speechReceipt") || matchesSpeechReceipt(value.speechReceipt, value as unknown as ExplanationNarration))
    && (!Object.hasOwn(value, "wholeDelivery") || (isWholeDelivery(value.wholeDelivery) && Object.hasOwn(value, "speechReceipt")));
}
function freeze<T>(value: T): T {
  if (Array.isArray(value)) return Object.freeze(value.map(item => freeze(item))) as T;
  if (record(value)) return Object.freeze(Object.fromEntries(Object.entries(value).map(([key, item]) => [key, freeze(item)]))) as T;
  return value;
}

/** Bounded protocol parser, never authorization or source/delivery verification. */
export function parseExplanationCheckpoint(value: unknown): ExplanationCheckpoint | null {
  if (!record(value) || !exact(value, ["v", "revision", "mode", "experience_id", "batch", "return_unit", "units"])
    || value.v !== 1 || !Number.isSafeInteger(value.revision) || (value.revision as number) < 1
    || !["quiet", "interactive", "default"].includes(String(value.mode)) || !text(value.experience_id, 100)
    || !Array.isArray(value.units) || value.units.length > 128) return null;
  try { if (new TextEncoder().encode(JSON.stringify(value)).byteLength > 65536) return null; }
  catch { return null; }
  if (value.batch === null) {
    return value.units.length === 0 && value.return_unit === null ? freeze(value) as ExplanationCheckpoint : null;
  }
  if (value.mode === "default" || !batch(value.batch) || value.units.length !== value.batch.displayedUnitIds.length) return null;
  const currentBatch = value.batch;
  const keys = new Set<string>();
  for (const [index, unit] of value.units.entries()) {
    if (!record(unit) || !exact(unit, ["target", "state", "narration"]) || !target(unit.target)
      || !["not_started", "started", "completed", "uncertain"].includes(String(unit.state))
      || (unit.narration !== null && !narration(unit.narration))) return null;
    if (keys.has(unit.target.key) || unit.target.source.sessionId !== currentBatch.sessionId
      || unit.target.source.messageId !== currentBatch.messageId
      || unit.target.source.unitId !== currentBatch.displayedUnitIds[index]
      || (unit.narration !== null && unit.narration.targetRevision !== unit.target.revision)) return null;
    keys.add(unit.target.key);
  }
  return (value.return_unit === null || (typeof value.return_unit === "string" && keys.has(value.return_unit)))
    ? freeze(value) as ExplanationCheckpoint : null;
}

/** Explicit save only. Refuse to invent identities for unverified rendered units. */
export function buildExplanationCheckpoint(
  snapshot: ExplanationCheckpointState,
  mode: ExplanationCheckpointDraft["mode"] = snapshot.modeExited ? "default" : snapshot.experience?.mode ?? "default",
): ExplanationCheckpointDraft | null {
  if (!snapshot.experience) return null;
  const empty: ExplanationCheckpointDraft = { v: 1, mode, experience_id: snapshot.experience.id,
    batch: null, return_unit: null, units: [] };
  if (mode === "default" || !snapshot.batch) return freeze(empty);
  const units: ExplanationCheckpointUnit[] = [];
  for (const unitId of snapshot.batch.displayedUnitIds) {
    const target = snapshot.homeTargets.find(item => item.source.unitId === unitId);
    if (!target || target.kind !== "home_unit") return null;
    const progress = snapshot.progress[target.key];
    const state = progress?.revision === target.revision ? progress.state : "not_started";
    units.push({ target: target as ExplanationCheckpointUnit["target"], state,
      narration: snapshot.unitNarrations[target.key] ?? null });
  }
  const result = { ...empty, batch: snapshot.batch, units,
    return_unit: units.find(unit => unit.state !== "completed")?.target.key ?? null };
  const checked = parseExplanationCheckpoint({ ...result, revision: 1 });
  if (!checked) return null;
  return freeze(result);
}
