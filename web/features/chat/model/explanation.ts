import {
  isCurrentCheckpointOwner,
  parseExplanationCheckpoint,
  type ExplanationCheckpoint,
  type ExplanationCheckpointOwner,
} from "./explanation-checkpoint";
import type {
  ExplanationBatch,
  ExplanationCheckpointState,
  ExplanationExperience,
  ExplanationNarration,
  ExplanationProgress as Progress,
  ExplanationSource as Source,
  ExplanationTarget,
} from "./explanation-types";
import type { ExplanationSpeechReceipt, ExplanationWholeDelivery } from "./explanation-types";
import { hasWholeDelivery, isWholeDelivery, matchesSpeechReceipt } from "./explanation-delivery";
import type { ExplanationFailureCode } from "../../../lib/explanation-errors";
export type { ExplanationBatch, ExplanationExperience, ExplanationNarration, ExplanationTarget } from "./explanation-types";

/** Page-local ownership only. Ports supply durable receipts; this model performs no I/O. */
type Json = null | boolean | number | string | readonly Json[] | { readonly [key: string]: Json };
export type ExplanationInput = Readonly<{
  submissionId: string;
  localSequence: number;
  scope: string;
  kind: "new_question" | "ask_user_reply";
  target: ExplanationTarget;
  /** Complete outgoing DTO, already retained by the caller. The durable ledger is I2. */
  payload: Readonly<Record<string, Json>>;
}>;

type Owner = Readonly<{ experienceId: string | null; epoch: number }>;
export type ExplanationToken = Readonly<Owner & {
  intentId: string;
  targetKey: string;
  targetRevision: string;
  jobId: string;
  attemptId: string | null;
}>;
type DeliveryRole = ExplanationNarration["deliveryRole"];
export type RenderReceipt = Readonly<{
  outcome: "completed" | "cancelled" | "failed";
  persisted: boolean;
  displayed: boolean;
  target: ExplanationTarget;
  batch?: ExplanationBatch;
  /** Exact source-verified ordered mapping for the displayed current batch. */
  targets?: readonly ExplanationTarget[];
}>;

export type ExplanationWork = Readonly<{ token: ExplanationToken } & (
  | { type: "PREPARE_TARGET"; target: ExplanationTarget }
  | { type: "ADMIT_INPUT"; input: ExplanationInput }
  | { type: "REQUEST_NARRATION"; target: ExplanationTarget; deliveryRole: DeliveryRole }
  | { type: "SYNTHESIZE"; narration: ExplanationNarration }
  | { type: "PLAY"; narration: ExplanationNarration; audioRef: string; receipt: ExplanationSpeechReceipt }
  | { type: "REQUEST_BATCH"; batch: ExplanationBatch }
)>;
export type ExplanationEffect = ExplanationWork | Readonly<{
  type: "STOP_PLAYBACK" | "PAUSE_PLAYBACK" | "ABORT_PENDING";
  owner: Owner;
}>;

type CompletionEvent =
  | { type: "RENDER_READY"; token: ExplanationToken; receipt: RenderReceipt }
  | { type: "ADMISSION_RESULT"; token: ExplanationToken; submissionId: string;
      outcome: "accepted" | "blocked" | "failed"; sessionId?: string; turnId?: string }
  | { type: "ANSWER_READY"; token: ExplanationToken; submissionId: string; turnId: string; receipt: RenderReceipt }
  | { type: "NARRATION_READY"; token: ExplanationToken; narration: ExplanationNarration }
  | { type: "AUDIO_READY"; token: ExplanationToken; audioRef: string; receipt?: ExplanationSpeechReceipt }
  | { type: "PLAYBACK_STARTED"; token: ExplanationToken }
  | { type: "PLAYBACK_ENDED"; token: ExplanationToken; coverage: "whole" | "partial"; wholeDelivery?: ExplanationWholeDelivery }
  | { type: "PLAYBACK_FAILED"; token: ExplanationToken; code?: "playback_blocked" | "playback_failed" }
  | { type: "WORK_FAILED"; token: ExplanationToken; code: "port_failed" | ExplanationFailureCode };
/** The bridge stamps the owning token; ports cannot substitute a newer job's identity. */
export type ExplanationCompletion = {
  [K in CompletionEvent["type"]]: Omit<Extract<CompletionEvent, { type: K }>, "token">
}[CompletionEvent["type"]];

export type ExplanationEvent = CompletionEvent
  | { type: "WORK_CANCELLED"; token: ExplanationToken }
  | { type: "POLICY_CHANGED"; enabled: boolean }
  | { type: "POLICY_UNAVAILABLE" }
  | { type: "CONTROL_FAILED"; owner: Owner }
  | { type: "START_AUDIO"; experience: ExplanationExperience }
  | { type: "EXIT_MODE" }
  | { type: "CHECKPOINT_SAVED"; owner: ExplanationCheckpointOwner; revision: number }
  | { type: "CHECKPOINT_FAILED"; owner: ExplanationCheckpointOwner }
  | { type: "CHECKPOINT_CONFLICT"; owner: ExplanationCheckpointOwner; currentRevision: number | null }
  | { type: "RESTORE_CHECKPOINT"; checkpoint: ExplanationCheckpoint; experience: ExplanationExperience;
      verification?: Readonly<{ batch: ExplanationBatch; targets: readonly ExplanationTarget[];
        /** Independently retrieved authorized current narration identities, never copied from the checkpoint. */
        narrations?: Readonly<Record<string, ExplanationNarration>> }> }
  | { type: "RESTORE"; checkpoint: Readonly<{
      v: 1; experience: ExplanationExperience; target: ExplanationTarget; revision: number;
    }> }
  | { type: "SELECT_TARGET"; target: ExplanationTarget; intentId: string; view: ExplanationView }
  | { type: "VOICE_ONSET"; intentId: string; expectedEpoch: number; targetKey: string; targetRevision: string }
  | { type: "INPUT_RETAINED"; input: ExplanationInput; intentId: string; view?: "panel" | "floating" }
  | { type: "VIEW_HANDOFF"; targetKey: string; targetRevision: string; view: ExplanationView }
  | { type: "RETURN_HOME"; target?: ExplanationTarget; intentId: string }
  | { type: "RESUME"; intentId: string }
  | { type: "PAUSE" | "STOP" }
  | { type: "CONTINUE_REQUESTED"; batchRevision: string; intentId: string };

type ExplanationView = "home" | "panel" | "floating";
export type ExplanationSnapshot = Readonly<ExplanationCheckpointState & {
  checkpointRevision: number;
  persistence: "unsaved" | "saved" | "unavailable" | "conflict";
  restorationSequence: number;
  target: ExplanationTarget | null;
  view: ExplanationView;
  runAuthorized: boolean;
  phase: "idle" | "preparing" | "capturing" | "admitting" | "answering" | "narrating" | "synthesizing"
    | "ready" | "playing" | "paused" | "stopped" | "completed" | "failed" | "requesting_batch";
  pending: ExplanationWork["type"] | null;
  current: ExplanationToken | null;
  retainedInput: ExplanationInput | null;
  inputSequence: number;
  admittedTurn: Readonly<{ sessionId: string; turnId: string }> | null;
  narration: ExplanationNarration | null;
  deliveryRole: DeliveryRole;
  error: "port_failed" | "admission_failed" | "source_unverified" | ExplanationFailureCode | null;
}>;

export interface ExplanationCoordinator {
  dispatch(event: ExplanationEvent): readonly ExplanationEffect[];
  getSnapshot(): ExplanationSnapshot;
  subscribe(listener: () => void): () => void;
  /** Synchronous cancellation boundary, independent of React render/effect scheduling. */
  subscribeEffects(listener: (effects: readonly ExplanationEffect[]) => void): () => void;
}

function immutable<T>(value: T): T {
  if (Array.isArray(value)) return Object.freeze(value.map(item => immutable(item))) as T;
  if (value !== null && typeof value === "object") {
    return Object.freeze(Object.fromEntries(Object.entries(value).map(([key, item]) => [key, immutable(item)]))) as T;
  }
  return value;
}
function sameSource(a: Source, b: Source) {
  return a.sessionId === b.sessionId && a.messageId === b.messageId && a.unitId === b.unitId && a.revision === b.revision;
}
function sameTarget(a: ExplanationTarget, b: ExplanationTarget) {
  return a.key === b.key && a.revision === b.revision && a.kind === b.kind && sameSource(a.source, b.source)
    && (a.kind !== "exploration_answer" || (b.kind === "exploration_answer"
      && a.answer.sessionId === b.answer.sessionId && a.answer.messageId === b.answer.messageId && a.answer.turnId === b.answer.turnId));
}
function sameBatch(a: ExplanationBatch | null, b: ExplanationBatch) {
  return a !== null && a.sessionId === b.sessionId && a.messageId === b.messageId && a.turnId === b.turnId
    && a.contentRevision === b.contentRevision && a.unitContract === b.unitContract
    && a.displayedUnitIds.length === b.displayedUnitIds.length
    && a.displayedUnitIds.every((id, index) => id === b.displayedUnitIds[index]);
}
function validTargets(batch: ExplanationBatch, targets: readonly ExplanationTarget[]) {
  return targets.length === batch.displayedUnitIds.length && targets.length <= 128
    && new Set(targets.map(target => target.key)).size === targets.length
    && targets.every((target, index) => target.kind === "home_unit" && target.key && target.revision
      && target.source.sessionId === batch.sessionId && target.source.messageId === batch.messageId
      && target.source.unitId === batch.displayedUnitIds[index] && target.source.revision === target.revision);
}
export function isCurrentExplanationJob(snapshot: ExplanationSnapshot, token: ExplanationToken) {
  const current = snapshot.current;
  return snapshot.enabled && current !== null
    && current.experienceId === token.experienceId && current.epoch === token.epoch
    && current.intentId === token.intentId && current.targetKey === token.targetKey
    && current.targetRevision === token.targetRevision && current.jobId === token.jobId
    && current.attemptId === token.attemptId;
}
export function isCurrentExplanationOwner(snapshot: ExplanationSnapshot, owner: Owner) {
  return snapshot.experience?.id === owner.experienceId && snapshot.epoch === owner.epoch;
}

export function createExplanationCoordinator(options: { enabled?: boolean } = {}): ExplanationCoordinator {
  let state: ExplanationSnapshot = Object.freeze({
    enabled: options.enabled ?? false, experience: null, modeExited: false,
    checkpointRevision: 0, persistence: "unsaved", restorationSequence: 0,
    epoch: 0, intentId: "",
    target: null, view: "home", runAuthorized: false, phase: "idle", pending: null, current: null,
    batch: null, homeTargets: Object.freeze([]), unitNarrations: Object.freeze({}), retainedInput: null,
    inputSequence: 0, admittedTurn: null, narration: null, deliveryRole: "full",
    progress: Object.freeze({}), error: null,
  });
  let jobSequence = 0;
  const listeners = new Set<() => void>();
  const effectListeners = new Set<(effects: readonly ExplanationEffect[]) => void>();
  const none: readonly ExplanationEffect[] = Object.freeze([]);

  function publish(next: ExplanationSnapshot, effects: readonly ExplanationEffect[] = none) {
    if (next.persistence === "saved" && next.checkpointRevision === state.checkpointRevision
      && (next.progress !== state.progress || next.batch !== state.batch || next.experience !== state.experience || next.modeExited !== state.modeExited)) {
      next = { ...next, persistence: "unsaved" };
    }
    state = Object.freeze(next);
    const frozenEffects = Object.freeze(effects.map(effect => Object.freeze(effect)));
    // Ownership is already visible when ports stop/abort old work.
    if (effects.length) for (const listener of [...effectListeners]) listener(frozenEffects);
    for (const listener of [...listeners]) listener();
    return frozenEffects;
  }
  function controls(next: ExplanationSnapshot, pause = false): ExplanationEffect[] {
    const owner = Object.freeze({ experienceId: next.experience?.id ?? null, epoch: next.epoch });
    return [{ type: pause ? "PAUSE_PLAYBACK" : "STOP_PLAYBACK", owner }, { type: "ABORT_PENDING", owner }];
  }
  function progress(next: ExplanationSnapshot, status: Progress["state"]) {
    const target = next.target;
    if (!target || target.kind !== "home_unit") return next.progress;
    return Object.freeze({ ...next.progress, [target.key]: Object.freeze({ revision: target.revision, state: status }) });
  }
  function interrupted(base = state): ExplanationSnapshot {
    const entry = base.target && base.progress[base.target.key];
    return { ...base, epoch: base.epoch + 1, current: null, pending: null,
      progress: entry?.state === "started" ? progress(base, "uncertain") : base.progress };
  }
  function job(next: ExplanationSnapshot, type: ExplanationWork["type"]): ExplanationToken {
    const id = `explanation-job-${++jobSequence}`;
    return Object.freeze({ experienceId: next.experience!.id, epoch: next.epoch, intentId: next.intentId,
      targetKey: next.target!.key, targetRevision: next.target!.revision, jobId: id,
      attemptId: type === "PLAY" ? `playback-${jobSequence}` : null });
  }
  function prepare(next: ExplanationSnapshot, effects: ExplanationEffect[]) {
    const token = job(next, "PREPARE_TARGET");
    return publish({ ...next, phase: "preparing", pending: "PREPARE_TARGET", current: token },
      [...effects, { type: "PREPARE_TARGET", token, target: next.target! }]);
  }
  function beginTarget(target: ExplanationTarget, intentId: string, view: ExplanationView, runAuthorized = state.runAuthorized, base = state) {
    const previous = interrupted(base);
    const copied = immutable(target);
    const entry = previous.progress[copied.key];
    const deliveryRole: DeliveryRole = copied.kind === "exploration_answer" ? "clarification"
      : entry?.revision === copied.revision && entry.state !== "not_started" ? "recap" : "full";
    const next = { ...previous, intentId, target: copied, view, runAuthorized, narration: null,
      admittedTurn: null, deliveryRole, error: null };
    return prepare(next, controls(next));
  }
  function ready(next: ExplanationSnapshot, receipt: RenderReceipt) {
    let updated = next;
    if (receipt.batch) {
      const batch = immutable(receipt.batch);
      const retained = sameBatch(next.batch, batch) ? next.homeTargets : [];
      const targets = receipt.targets ? immutable(receipt.targets)
        : immutable([...retained.filter(target => target.key !== receipt.target.key), receipt.target]
          .filter(target => target.kind === "home_unit")
          .sort((a, b) => batch.displayedUnitIds.indexOf(a.source.unitId) - batch.displayedUnitIds.indexOf(b.source.unitId)));
      const entries = Object.fromEntries(targets.map(target => {
        const previous = sameBatch(next.batch, batch) ? next.progress[target.key] : null;
        return [target.key, previous?.revision === target.revision ? previous : { revision: target.revision, state: "not_started" as const }];
      }));
      const narrations = Object.fromEntries(targets.flatMap(target => {
        const narration = sameBatch(next.batch, batch) ? next.unitNarrations[target.key] : null;
        return narration?.targetRevision === target.revision ? [[target.key, narration]] : [];
      }));
      updated = { ...next, batch, homeTargets: targets, progress: immutable(entries), unitNarrations: immutable(narrations) };
    }
    if (!updated.runAuthorized) return publish({ ...updated, phase: "ready", current: null, pending: null });
    const token = job(updated, "REQUEST_NARRATION");
    return publish({ ...updated, phase: "narrating", pending: "REQUEST_NARRATION", current: token }, [
      { type: "REQUEST_NARRATION", token, target: updated.target!, deliveryRole: updated.deliveryRole },
    ]);
  }
  function validRender(receipt: RenderReceipt, target: ExplanationTarget) {
    if (receipt.outcome !== "completed" || !receipt.persisted || !receipt.displayed || !sameTarget(receipt.target, target)) return false;
    if (target.kind === "exploration_answer") return Boolean(target.answer.sessionId && target.answer.messageId && target.answer.turnId);
    const batch = receipt.batch;
    return Boolean(batch && batch.unitContract === "lu1" && batch.turnId && batch.contentRevision
      && batch.sessionId === state.experience?.rootSessionId && batch.sessionId === target.source.sessionId
      && batch.messageId === target.source.messageId && target.revision === target.source.revision
      && batch.displayedUnitIds.includes(target.source.unitId)
      && batch.displayedUnitIds.length <= 128 && new Set(batch.displayedUnitIds).size === batch.displayedUnitIds.length
      && (!receipt.targets || (validTargets(batch, receipt.targets)
        && receipt.targets.some(item => sameTarget(item, target)))));
  }
  function returnHome(intentId: string, base = state, fallback?: ExplanationTarget) {
    const next = { ...interrupted(base), intentId, view: "home" as const };
    let target: ExplanationTarget | undefined;
    let missing = false;
    if (next.batch) {
      for (const unitId of next.batch.displayedUnitIds) {
        const candidate = next.homeTargets.find(item => item.source.unitId === unitId);
        if (!candidate) { missing = true; break; }
        const entry = next.progress[candidate.key];
        if (entry?.revision !== candidate.revision || entry.state !== "completed") { target = candidate; break; }
      }
    } else if (fallback?.kind === "home_unit" && fallback.source.sessionId === next.experience?.rootSessionId) {
      target = immutable(fallback);
    } else missing = true;
    if (missing) return publish({ ...next, phase: "paused", runAuthorized: false, error: "source_unverified" }, controls(next));
    if (!target) return publish({ ...next, target: next.homeTargets.at(-1) ?? next.target, narration: null,
      phase: next.runAuthorized ? "completed" : next.phase }, controls(next));
    if (!next.runAuthorized) return publish({ ...next, target: immutable(target), narration: null }, controls(next));
    return beginTarget(target, intentId, "home", true, base);
  }
  function fail(code: "port_failed" | "admission_failed" | ExplanationFailureCode) {
    const next = { ...interrupted(), phase: "failed" as const, runAuthorized: false, error: code };
    return publish(next, controls(next));
  }

  return {
    getSnapshot: () => state,
    subscribe(listener) { listeners.add(listener); return () => { listeners.delete(listener); }; },
    subscribeEffects(listener) { effectListeners.add(listener); return () => { effectListeners.delete(listener); }; },
    dispatch(event) {
      if (event.type === "POLICY_CHANGED") {
        if (state.enabled === event.enabled) return none;
        const next = { ...interrupted(), enabled: event.enabled, runAuthorized: false, phase: "stopped" as const };
        return publish(next, state.experience ? controls(next) : none);
      }
      if (event.type === "EXIT_MODE") {
        if (!state.experience || state.modeExited) return none;
        const next = { ...interrupted(), modeExited: true, runAuthorized: false, phase: "stopped" as const };
        return publish(next, controls(next));
      }
      if (!state.enabled && event.type !== "CHECKPOINT_SAVED" && event.type !== "CHECKPOINT_FAILED"
        && event.type !== "CHECKPOINT_CONFLICT") return none;
      if (event.type === "POLICY_UNAVAILABLE") {
        return state.experience && !state.modeExited && state.error !== "policy_unavailable" ? fail("policy_unavailable") : none;
      }
      if ("token" in event && !isCurrentExplanationJob(state, event.token)) return none;
      switch (event.type) {
        case "START_AUDIO": {
          if (!event.experience.id || !event.experience.scope || !event.experience.rootSessionId) return none;
          const sameRoot = state.experience?.rootSessionId === event.experience.rootSessionId
            && state.experience.scope === event.experience.scope;
          if (sameRoot && (state.persistence === "conflict" || state.error === "source_unverified")) return none;
          const next = { ...interrupted(), experience: immutable(event.experience), modeExited: false,
            checkpointRevision: sameRoot ? state.checkpointRevision : 0, persistence: "unsaved" as const,
            target: null, batch: null, homeTargets: Object.freeze([]), unitNarrations: Object.freeze({}),
            retainedInput: null, inputSequence: 0, admittedTurn: null, narration: null,
            progress: Object.freeze({}), runAuthorized: true, phase: "idle" as const, error: null };
          return publish(next, controls(next));
        }
        case "CHECKPOINT_SAVED":
          if (!isCurrentCheckpointOwner(state, event.owner) || !Number.isSafeInteger(event.revision)
            || event.revision <= state.checkpointRevision) return none;
          return publish({ ...state, checkpointRevision: event.revision, persistence: "saved" });
        case "CHECKPOINT_FAILED":
          return isCurrentCheckpointOwner(state, event.owner) ? publish({ ...state, persistence: "unavailable" }) : none;
        case "CHECKPOINT_CONFLICT": {
          if (!isCurrentCheckpointOwner(state, event.owner)) return none;
          const next = { ...interrupted(), runAuthorized: false, phase: "paused" as const, persistence: "conflict" as const };
          return publish(next, controls(next));
        }
        case "RESTORE_CHECKPOINT": {
          const checkpoint = parseExplanationCheckpoint(event.checkpoint);
          if (!checkpoint || checkpoint.experience_id !== event.experience.id
            || !event.experience.scope || !event.experience.rootSessionId
            || (checkpoint.mode !== "default" && checkpoint.mode !== event.experience.mode)) {
            const next = { ...interrupted(), restorationSequence: state.restorationSequence + 1,
              runAuthorized: false, phase: "paused" as const, error: "source_unverified" as const };
            return publish(next, controls(next));
          }
          const verification = event.verification;
          const verified = checkpoint.batch !== null && checkpoint.batch.sessionId === event.experience.rootSessionId
            && verification !== undefined && sameBatch(checkpoint.batch, verification.batch)
            && validTargets(verification.batch, verification.targets);
          const targets = verified ? immutable(verification!.targets) : Object.freeze([]);
          const entries = Object.fromEntries(targets.map(target => {
            const saved = checkpoint.units.find(unit => sameTarget(unit.target, target));
            const current = verification?.narrations?.[target.key];
            const complete = saved?.state === "completed" && saved.narration && hasWholeDelivery(saved.narration)
              && current && current.id === saved.narration.id && current.revision === saved.narration.revision
              && current.targetRevision === target.revision && current.scriptDigest === saved.narration.scriptDigest
              && current.deliveryRole === "full" && current.complete;
            return [target.key, { revision: target.revision,
              state: complete ? "completed" as const : saved?.state === "not_started" ? "not_started" as const : "uncertain" as const }];
          }));
          const next: ExplanationSnapshot = { ...interrupted(), experience: immutable(event.experience),
            modeExited: checkpoint.mode === "default",
            restorationSequence: state.restorationSequence + 1,
            checkpointRevision: checkpoint.revision,
            persistence: checkpoint.batch === null || (verified && checkpoint.units.every(unit => unit.state === "not_started" && unit.narration === null))
              ? "saved" : "unsaved",
            runAuthorized: false, phase: "paused",
            target: targets[0] ?? null, batch: verified ? immutable(verification!.batch) : null,
            homeTargets: targets, unitNarrations: immutable(Object.fromEntries(targets.flatMap(target => {
              const saved = checkpoint.units.find(unit => sameTarget(unit.target, target));
              return entries[target.key]?.state === "completed" && saved?.narration ? [[target.key, saved.narration]] : [];
            }))), progress: immutable(entries),
            retainedInput: null, inputSequence: 0, admittedTurn: null, narration: null,
            error: checkpoint.mode === "default" || checkpoint.batch === null || verified ? null : "source_unverified" };
          if (checkpoint.mode === "default") {
            return publish({ ...next, target: null, batch: null,
              homeTargets: Object.freeze([]), progress: Object.freeze({}) }, controls(next));
          }
          return publish(next, controls(next));
        }
        case "RESTORE": {
          if (event.checkpoint.v !== 1 || !Number.isSafeInteger(event.checkpoint.revision) || event.checkpoint.revision < 0) {
            const next = { ...interrupted(), restorationSequence: state.restorationSequence + 1,
              runAuthorized: false, phase: "paused" as const, error: "source_unverified" as const };
            return publish(next, controls(next));
          }
          const restored = { ...interrupted(), experience: immutable(event.checkpoint.experience),
            modeExited: false,
            restorationSequence: state.restorationSequence + 1,
            target: immutable(event.checkpoint.target), checkpointRevision: event.checkpoint.revision,
            runAuthorized: false, phase: "paused" as const, batch: null, homeTargets: Object.freeze([]), unitNarrations: Object.freeze({}),
            persistence: "unsaved" as const, retainedInput: null,
            inputSequence: 0, admittedTurn: null, narration: null, progress: Object.freeze({}), error: null };
          const next = { ...restored, progress: progress(restored, "uncertain") };
          return publish(next, controls(next));
        }
        case "SELECT_TARGET":
          return state.experience && !state.modeExited ? beginTarget(event.target, event.intentId, event.view) : none;
        case "VOICE_ONSET": {
          if (state.experience?.mode !== "interactive" || state.modeExited || !event.intentId
            || state.epoch !== event.expectedEpoch || state.target?.key !== event.targetKey
            || state.target.revision !== event.targetRevision) return none;
          const next = { ...interrupted(), intentId: event.intentId, phase: "capturing" as const,
            narration: null, admittedTurn: null, error: null };
          return publish(next, controls(next));
        }
        case "RETURN_HOME":
          return state.experience ? returnHome(event.intentId, state, event.target) : none;
        case "INPUT_RETAINED": {
          if (!state.experience || state.modeExited || event.input.scope !== state.experience.scope || !event.input.submissionId
            || !Number.isSafeInteger(event.input.localSequence) || event.input.localSequence <= state.inputSequence) return none;
          const input = immutable(event.input);
          const next = { ...interrupted(), intentId: event.intentId, target: input.target, retainedInput: input,
            inputSequence: input.localSequence,
            admittedTurn: null, narration: null, deliveryRole: "clarification" as const, view: event.view ?? "panel" as const, error: null };
          const token = job(next, "ADMIT_INPUT");
          return publish({ ...next, current: token, pending: "ADMIT_INPUT", phase: "admitting" },
            [...controls(next), { type: "ADMIT_INPUT", token, input }]);
        }
        case "ADMISSION_RESULT": {
          if (state.pending !== "ADMIT_INPUT" || state.phase !== "admitting" || event.submissionId !== state.retainedInput?.submissionId) return none;
          if (event.outcome !== "accepted" || !event.sessionId || !event.turnId) return fail("admission_failed");
          return publish({ ...state, phase: "answering", admittedTurn: Object.freeze({ sessionId: event.sessionId, turnId: event.turnId }) });
        }
        case "ANSWER_READY": {
          const target = event.receipt.target;
          if (state.phase !== "answering" || event.submissionId !== state.retainedInput?.submissionId
            || event.turnId !== state.admittedTurn?.turnId || target.kind !== "exploration_answer"
            || target.answer.turnId !== event.turnId || target.answer.sessionId !== state.admittedTurn.sessionId
            || !state.target || !sameSource(target.source, state.target.source) || !validRender(event.receipt, target)) return none;
          return ready({ ...state, target: immutable(target) }, event.receipt);
        }
        case "RENDER_READY":
          return state.pending === "PREPARE_TARGET" && state.target && validRender(event.receipt, state.target)
            ? ready(state, event.receipt) : none;
        case "NARRATION_READY": {
          const narration = event.narration;
          if (state.pending !== "REQUEST_NARRATION" || !state.runAuthorized || !narration.complete
            || !narration.id || !narration.revision || !narration.scriptDigest
            || narration.targetRevision !== state.target?.revision || narration.deliveryRole !== state.deliveryRole) return none;
          const token = job(state, "SYNTHESIZE");
          const copied = immutable(narration);
          return publish({ ...state, phase: "synthesizing", narration: copied, pending: "SYNTHESIZE", current: token },
            [{ type: "SYNTHESIZE", token, narration: copied }]);
        }
        case "AUDIO_READY": {
          if (state.pending !== "SYNTHESIZE" || !state.narration || !state.runAuthorized || !event.audioRef
            || !matchesSpeechReceipt(event.receipt, state.narration)) return none;
          const token = job(state, "PLAY");
          const narration = immutable({ ...state.narration, speechReceipt: event.receipt });
          return publish({ ...state, narration, phase: "ready", pending: "PLAY", current: token },
            [{ type: "PLAY", token, narration, audioRef: event.audioRef, receipt: event.receipt }]);
        }
        case "PLAYBACK_STARTED":
          if (state.pending !== "PLAY" || state.phase !== "ready") return none;
          return publish({ ...state, phase: "playing", progress: state.narration?.deliveryRole === "full" ? progress(state, "started") : state.progress });
        case "PLAYBACK_ENDED": {
          if (state.pending !== "PLAY" || state.phase !== "playing") return none;
          const whole = Boolean(event.coverage === "whole" && state.narration && matchesSpeechReceipt(state.narration.speechReceipt, state.narration)
            && isWholeDelivery(event.wholeDelivery) && event.wholeDelivery.attemptId === event.token.attemptId);
          const next: ExplanationSnapshot = { ...state, phase: whole ? "completed" : "stopped", current: null, pending: null,
            runAuthorized: whole && state.runAuthorized,
            progress: state.narration?.deliveryRole === "full" ? progress(state, whole ? "completed" : "uncertain") : state.progress,
            unitNarrations: whole && state.target?.kind === "home_unit" && state.narration?.deliveryRole === "full"
              ? immutable({ ...state.unitNarrations, [state.target.key]: { ...state.narration, wholeDelivery: event.wholeDelivery } }) : state.unitNarrations };
          if (!whole || !next.runAuthorized) return publish(next);
          if (state.narration?.deliveryRole === "recap" && state.target?.kind === "home_unit") {
            const pending = { ...next, deliveryRole: "full" as const, narration: null };
            const token = job(pending, "REQUEST_NARRATION");
            return publish({ ...pending, phase: "narrating", pending: "REQUEST_NARRATION", current: token }, [
              { type: "REQUEST_NARRATION", token, target: state.target, deliveryRole: "full" },
            ]);
          }
          if (state.narration?.deliveryRole === "clarification") return returnHome(`${state.intentId}:return`, next);
          if (state.homeTargets.length === state.batch?.displayedUnitIds.length) return returnHome(`${state.intentId}:next`, next);
          return publish(next);
        }
        case "PLAYBACK_FAILED":
          return state.pending === "PLAY" ? fail(event.code ?? "playback_failed") : none;
        case "WORK_FAILED":
          return fail(event.code);
        case "WORK_CANCELLED": {
          const next = { ...interrupted(), runAuthorized: false, phase: "stopped" as const };
          return publish(next, controls(next));
        }
        case "CONTROL_FAILED":
          return isCurrentExplanationOwner(state, event.owner) && state.phase !== "failed" ? fail("port_failed") : none;
        case "VIEW_HANDOFF":
          if (state.target?.key !== event.targetKey || state.target.revision !== event.targetRevision || state.view === event.view) return none;
          return publish({ ...state, view: event.view });
        case "PAUSE":
        case "STOP": {
          if (!state.experience) return none;
          const next = { ...interrupted(), runAuthorized: false, phase: event.type === "PAUSE" ? "paused" as const : "stopped" as const };
          return publish(next, controls(next, event.type === "PAUSE"));
        }
        case "RESUME":
          if (!state.experience || state.modeExited || !state.target || state.current || state.persistence === "conflict" || state.error === "source_unverified") return none;
          return beginTarget(state.target, event.intentId, state.view, true);
        case "CONTINUE_REQUESTED": {
          if (!state.experience || state.modeExited || !state.target || state.target.kind !== "home_unit" || state.view !== "home"
            || !state.batch || state.batch.contentRevision !== event.batchRevision || state.pending === "REQUEST_BATCH"
            || state.target.source.sessionId !== state.batch.sessionId || state.target.source.messageId !== state.batch.messageId
            || !state.batch.displayedUnitIds.includes(state.target.source.unitId)) return none;
          const next = { ...interrupted(), intentId: event.intentId, phase: "requesting_batch" as const };
          const token = job(next, "REQUEST_BATCH");
          return publish({ ...next, current: token, pending: "REQUEST_BATCH" },
            [...controls(next), { type: "REQUEST_BATCH", token, batch: state.batch }]);
        }
      }
    },
  };
}
