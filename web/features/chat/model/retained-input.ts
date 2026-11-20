import type { ExplanationInput, ExplanationTarget } from "./explanation";
import type { StartTurnMessage, SubmitUserReplyMessage } from "./protocol";
import {
  storeFailedSubmissionDetailed,
  type FailedSubmissionPersistenceReceipt,
  type FailedSubmissionRecord,
} from "@/lib/failed-submissions";
import { randomUuid } from "@/lib/random-uuid";

export type RetentionScope = Readonly<{ principal: string; workspaceId: string }>;
export function retentionScopeKey(scope: RetentionScope): string {
  return JSON.stringify([scope.principal, scope.workspaceId]);
}
export function sameRetentionScope(a: RetentionScope | null, b: RetentionScope): boolean {
  return a?.principal === b.principal && a.workspaceId === b.workspaceId;
}

export type RetainedCommand = StartTurnMessage | SubmitUserReplyMessage;
export type PersistenceFidelity = Readonly<{
  live: "full";
  local: "full" | "text" | "none";
  session: "full" | "text" | "none";
}>;
export type RetainedStatus = "retained" | "awaiting_settlement" | "submitting" | "admitted"
  | "superseded" | "unconfirmed" | "failed";
export type RetirementReceipt = Readonly<{
  disposition: "waiting" | "settled" | "fenced_unadmitted";
  session_id: string;
  turn_id?: string;
}>;
export type SubmissionResult =
  | { outcome: "accepted"; submissionId: string; sessionId: string; turnId: string }
  | { outcome: "retryable"; submissionId: string; sessionId: string; turnId: string; status: "failed" | "cancelled" }
  | { outcome: "busy"; code: "active_turn_conflict" }
  | { outcome: "unconfirmed" | "failed" | "unadmitted" };
export type RetainedSubmission = Readonly<{
  submissionId: string;
  localSequence: number;
  intentId: string;
  scope: RetentionScope;
  target: ExplanationTarget;
  kind: ExplanationInput["kind"];
  payload: Readonly<RetainedCommand>;
  /** Created once, after authoritative routing is known; uncertain retries reuse it. */
  dispatchPayload: Readonly<RetainedCommand> | null;
  storageKey: string;
  status: RetainedStatus;
  generation: number;
  retirementId: string | null;
  retirement: RetirementReceipt | null;
  /** A card command resumes this start submission; it is never itself a server reservation. */
  replyToSubmissionId: string | null;
  sessionId: string | null;
  turnId: string | null;
  /** A matching terminal receipt authorizes a later generation, never a rebinding in this generation. */
  retryFromTurnId: string | null;
  retryAfterGeneration: number | null;
  fidelity: PersistenceFidelity;
}>;
export type RetainInput = Readonly<{
  intentId: string;
  target: ExplanationTarget;
  kind: ExplanationInput["kind"];
  payload: RetainedCommand;
  storageKey?: string;
}>;
export type RetentionReceipt =
  | Readonly<{ accepted: true; input: ExplanationInput; record: RetainedSubmission; fidelity: PersistenceFidelity }>
  | Readonly<{ accepted: false; reason: "scope_changed" | "invalid_payload" | "unsupported_reply_media"
      | "superseded" | "requires_review" | "not_found" }>;
export type AdmissionAttempt = Readonly<{
  submissionId: string;
  generation: number;
  intentId: string;
  scope: RetentionScope;
  payload: Readonly<RetainedCommand>;
}>;

type PersistenceInput = Parameters<typeof storeFailedSubmissionDetailed>[1];
export interface RetainedInputLedgerOptions {
  scope: RetentionScope;
  currentScope(): RetentionScope | null;
  newId?(): string;
  persist?(storageKey: string, input: PersistenceInput): FailedSubmissionPersistenceReceipt | null;
}
export interface RetainedInputLedger {
  readonly scope: RetentionScope;
  getSnapshot(): Readonly<{ latestId: string | null; records: readonly RetainedSubmission[] }>;
  get(submissionId: string): RetainedSubmission | undefined;
  retain(input: RetainInput): RetentionReceipt;
  /** An explicit target/navigation change retires work without inventing a replacement question. */
  supersede(): void;
  retry(submissionId: string): RetentionReceipt;
  restore(submissionId: string, input: {
    intentId: string; target?: ExplanationTarget; explanationIntent?: Record<string, unknown>;
  }): RetentionReceipt;
  /** Full records are recovered paused; stripped recovery is never silently runnable. */
  recover(record: FailedSubmissionRecord, storageKey: string): RetentionReceipt;
  beginDispatch(submissionId: string, sessionId?: string): AdmissionAttempt | null;
  transition(submissionId: string, generation: number, result: SubmissionResult): boolean;
  awaitingSettlement(submissionId: string): void;
  recordRetirement(submissionId: string, receipt: RetirementReceipt): boolean;
}

function frozen<T>(value: T): T {
  if (value && typeof value === "object") {
    for (const item of Object.values(value)) frozen(item);
    Object.freeze(value);
  }
  return value;
}
/** Match JSON wire omission without converting unsupported objects or losing media bytes. */
function copyJson(value: unknown, visiting = new Set<object>()): unknown {
  if (value === null || typeof value === "string" || typeof value === "boolean") return value;
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (!value || typeof value !== "object" || visiting.has(value)) throw new Error("Invalid JSON payload");
  if (!Array.isArray(value) && Object.getPrototypeOf(value) !== Object.prototype && Object.getPrototypeOf(value) !== null) {
    throw new Error("Unsupported payload object");
  }
  visiting.add(value);
  const copy = Array.isArray(value)
    ? value.map(item => item === undefined ? null : copyJson(item, visiting))
    : Object.fromEntries(Object.entries(value).filter(([, item]) => item !== undefined)
      .map(([key, item]) => [key, copyJson(item, visiting)]));
  visiting.delete(value);
  return frozen(copy);
}
function validId(value: unknown): value is string {
  return typeof value === "string" && value.length > 0 && value.length <= 100;
}
function hasDispatchedRetry(record: RetainedSubmission): boolean {
  return record.kind === "new_question" && record.dispatchPayload !== null && record.turnId !== null
    && record.retryFromTurnId === record.turnId && record.retryAfterGeneration !== null
    && record.generation > record.retryAfterGeneration;
}
const noPersistence: PersistenceFidelity = Object.freeze({ live: "full", local: "none", session: "none" });

/** One page-local latest slot; recovery uses the existing per-submission store. */
export function createRetainedInputLedger(options: RetainedInputLedgerOptions): RetainedInputLedger {
  const scope = frozen({ ...options.scope });
  const newId = options.newId ?? randomUuid;
  const persist = options.persist ?? storeFailedSubmissionDetailed;
  const records = new Map<string, RetainedSubmission>();
  let latestId: string | null = null;
  let sequence = 0;
  const current = () => Boolean(scope.principal) && sameRetentionScope(options.currentScope(), scope);
  const receipt = (record: RetainedSubmission): RetentionReceipt => frozen({ accepted: true,
    input: { submissionId: record.submissionId, localSequence: record.localSequence, scope: retentionScopeKey(scope),
      kind: record.kind, target: record.target, payload: record.payload as unknown as ExplanationInput["payload"] },
    record, fidelity: record.fidelity });
  function sessionMatches(record: RetainedSubmission, sessionId: string) {
    const parent = record.replyToSubmissionId ? records.get(record.replyToSubmissionId) : undefined;
    return [record.sessionId, record.retirement?.session_id, parent?.sessionId,
      record.payload.type === "start_turn" ? record.payload.session_id : null,
      record.dispatchPayload?.type === "start_turn" ? record.dispatchPayload.session_id : null,
    ].every(known => !known || known === sessionId);
  }

  function save(record: RetainedSubmission): RetainedSubmission {
    let fidelity = noPersistence;
    try {
      const command = record.dispatchPayload ?? record.payload;
      const stored = persist(record.storageKey, {
        submissionId: record.submissionId,
        content: "content" in command ? command.content : command.text ?? "",
        capability: "capability" in command ? command.capability : "chat",
        requestSnapshot: { ...command, _explainer_retained: {
          v: 1, scope, localSequence: record.localSequence, intentId: record.intentId, target: record.target,
          kind: record.kind, status: record.status, generation: record.generation,
          retirementId: record.retirementId, retirement: record.retirement, replyToSubmissionId: record.replyToSubmissionId,
          sessionId: record.sessionId, turnId: record.turnId, retryFromTurnId: record.retryFromTurnId,
          retryAfterGeneration: record.retryAfterGeneration, dispatched: record.dispatchPayload !== null,
        } },
      });
      if (stored?.submissionId === record.submissionId) fidelity = frozen({ live: "full", local: stored.local, session: stored.session });
    } catch { /* Full live capture survives unavailable browser storage. */ }
    return frozen({ ...record, fidelity });
  }
  function put(record: RetainedSubmission) {
    const saved = save(record);
    records.set(saved.submissionId, saved);
    return saved;
  }
  function supersede(record: RetainedSubmission) {
    put({ ...record, status: "superseded",
      retirementId: record.kind === "new_question" && record.dispatchPayload ? record.retirementId ?? newId() : null });
  }
  function supersedeLatest(replacement: RetainedSubmission) {
    if (!latestId) return;
    const previous = records.get(latestId)!;
    if (replacement.kind === "ask_user_reply" && previous.kind === "new_question"
      && replacement.payload.type === "submit_user_reply" && replacement.payload.turn_id === previous.turnId) return;
    if (previous.kind === "ask_user_reply" && replacement.kind === "new_question" && previous.replyToSubmissionId) {
      const parent = records.get(previous.replyToSubmissionId);
      if (parent && parent.status !== "superseded") supersede(parent);
    }
    supersede(previous);
  }
  function retain(input: RetainInput): RetentionReceipt {
    if (!current()) return { accepted: false, reason: "scope_changed" };
    let payload: RetainedCommand;
    let target: ExplanationTarget;
    try {
      payload = copyJson(input.payload) as RetainedCommand;
      target = copyJson(input.target) as ExplanationTarget;
    } catch { return { accepted: false, reason: "invalid_payload" }; }
    const raw = payload as unknown as Record<string, unknown>;
    const attachments = Array.isArray(raw.attachments) ? raw.attachments : [];
    if (input.kind === "ask_user_reply" && attachments.length) return { accepted: false, reason: "unsupported_reply_media" };
    if (!input.intentId || !target?.key || !target.revision
      || (input.kind === "new_question" && (payload.type !== "start_turn" || typeof raw.content !== "string"
        || (!raw.content.trim() && !attachments.length)))
      || (input.kind === "ask_user_reply" && (payload.type !== "submit_user_reply" || !validId(raw.turn_id)
        || (typeof raw.text !== "string" && !Array.isArray(raw.answers))))
      || attachments.some(item => item && typeof item === "object"
        && typeof (item as Record<string, unknown>).url === "string"
        && ((item as Record<string, unknown>).url as string).startsWith("blob:")
        && !(item as Record<string, unknown>).base64)) return { accepted: false, reason: "invalid_payload" };
    const idKey = input.kind === "new_question" ? "client_submission_id" : "command_id";
    const submissionId = raw[idKey] ?? newId();
    if (!validId(submissionId)) return { accepted: false, reason: "invalid_payload" };
    payload = frozen({ ...payload, [idKey]: submissionId }) as RetainedCommand;
    const existing = records.get(submissionId);
    if (existing) return existing.status === "superseded" ? { accepted: false, reason: "superseded" }
      : JSON.stringify(existing.payload) === JSON.stringify(payload) ? receipt(existing) : { accepted: false, reason: "invalid_payload" };
    if (!current()) return { accepted: false, reason: "scope_changed" };
    const replyTurnId = payload.type === "submit_user_reply" ? payload.turn_id : null;
    const record = save(frozen({ submissionId, localSequence: sequence + 1, intentId: input.intentId,
      scope, target, kind: input.kind, payload, dispatchPayload: null,
      storageKey: input.storageKey ?? (typeof raw.session_id === "string" && raw.session_id
        ? raw.session_id : `draft:explainer:${retentionScopeKey(scope)}`),
      status: "retained", generation: 0, retirementId: null, retirement: null,
      replyToSubmissionId: replyTurnId
        ? [...records.values()].find(item => item.kind === "new_question" && item.turnId === replyTurnId)?.submissionId ?? null : null,
      sessionId: typeof raw.session_id === "string" ? raw.session_id : null, turnId: null,
      retryFromTurnId: null, retryAfterGeneration: null, fidelity: noPersistence }));
    if (!current()) return { accepted: false, reason: "scope_changed" };
    supersedeLatest(record);
    sequence += 1;
    records.set(submissionId, record);
    latestId = submissionId;
    return receipt(record);
  }

  return {
    scope,
    getSnapshot: () => frozen({ latestId, records: [...records.values()] }),
    get: id => records.get(id),
    retain,
    supersede() {
      if (!current() || !latestId) return;
      const previous = records.get(latestId);
      if (previous) {
        if (previous.replyToSubmissionId) {
          const parent = records.get(previous.replyToSubmissionId);
          if (parent && parent.status !== "superseded") supersede(parent);
        }
        supersede(previous);
      }
      latestId = null;
    },
    retry(id) {
      if (!current()) return { accepted: false, reason: "scope_changed" };
      const record = records.get(id);
      if (!record) return { accepted: false, reason: "not_found" };
      if (record.status === "superseded") return { accepted: false, reason: "superseded" };
      if (record.status === "admitted") return receipt(put({ ...record, status: "unconfirmed" }));
      if (latestId && latestId !== id) supersedeLatest(record);
      latestId = id;
      return receipt(record.status === "failed" ? put({ ...record, status: "retained" }) : record);
    },
    restore(id, input) {
      if (!current()) return { accepted: false, reason: "scope_changed" };
      const record = records.get(id);
      if (!record) return { accepted: false, reason: "not_found" };
      const payload = { ...record.payload } as unknown as Record<string, unknown>;
      payload[record.kind === "new_question" ? "client_submission_id" : "command_id"] = newId();
      if (payload.explanation_intent && !input.explanationIntent) return { accepted: false, reason: "requires_review" };
      if (input.explanationIntent) payload.explanation_intent = input.explanationIntent;
      return retain({ ...input, target: input.target ?? record.target, kind: record.kind,
        payload: payload as unknown as RetainedCommand, storageKey: record.storageKey });
    },
    recover(stored, storageKey) {
      if (!current()) return { accepted: false, reason: "scope_changed" };
      if (stored.retryRequiresReview || !stored.submissionId || !stored.requestSnapshot || typeof stored.requestSnapshot !== "object") {
        return { accepted: false, reason: "requires_review" };
      }
      let snapshot: Record<string, unknown>;
      try { snapshot = copyJson(stored.requestSnapshot) as Record<string, unknown>; }
      catch { return { accepted: false, reason: "requires_review" }; }
      const { _explainer_retained: metadata, ...payload } = snapshot;
      const meta = metadata as Partial<RetainedSubmission> & { v?: number; dispatched?: boolean } | undefined;
      if (meta?.v !== 1 || !meta.scope || !sameRetentionScope(meta.scope, scope)) return { accepted: false, reason: "requires_review" };
      if (!meta.target?.key || !meta.target.revision || !meta.target.source || !meta.intentId
        || !["new_question", "ask_user_reply"].includes(meta.kind ?? "")
        || !Number.isSafeInteger(meta.localSequence) || meta.localSequence! <= 0
        || !Number.isSafeInteger(meta.generation) || meta.generation! < 0
        || !["retained", "awaiting_settlement", "submitting", "admitted", "superseded", "unconfirmed", "failed"].includes(meta.status ?? "")) {
        return { accepted: false, reason: "requires_review" };
      }
      let copied: RetainedCommand;
      try { copied = copyJson(payload) as RetainedCommand; } catch { return { accepted: false, reason: "requires_review" }; }
      const id = copied.type === "start_turn" ? copied.client_submission_id : copied.command_id;
      if (!validId(id) || id !== stored.submissionId
        || (meta.kind === "new_question" ? copied.type !== "start_turn" : copied.type !== "submit_user_reply")) {
        return { accepted: false, reason: "requires_review" };
      }
      if ((meta.sessionId != null && !validId(meta.sessionId)) || (meta.turnId != null && !validId(meta.turnId))
        || (copied.type === "start_turn" && copied.session_id && meta.sessionId && copied.session_id !== meta.sessionId)
        || (copied.type === "submit_user_reply" && meta.turnId && copied.turn_id !== meta.turnId)
        || (meta.status === "superseded" && meta.dispatched && meta.kind === "new_question" && !validId(meta.retirementId))) {
        return { accepted: false, reason: "requires_review" };
      }
      const existing = records.get(id);
      if (existing) return receipt(existing);
      const dispatchedRetry = meta.kind === "new_question" && meta.dispatched === true && validId(meta.turnId)
        && meta.retryFromTurnId === meta.turnId && Number.isSafeInteger(meta.retryAfterGeneration)
        && meta.retryAfterGeneration! >= 0 && meta.retryAfterGeneration! < meta.generation!;
      const record = save(frozen({ submissionId: id, localSequence: meta.localSequence!, intentId: meta.intentId,
        scope, target: copyJson(meta.target) as ExplanationTarget, kind: meta.kind, payload: copied,
        dispatchPayload: meta.dispatched ? copied : null, storageKey,
        status: meta.status === "superseded" ? "superseded" : meta.dispatched ? "unconfirmed" : "retained",
        generation: meta.generation ?? 0, retirementId: meta.retirementId ?? null,
        // Stored observations are not fresh server authority after recovery.
        retirement: null,
        // Preserve already-dispatched attempt lineage, never unused permission to start again.
        retryFromTurnId: dispatchedRetry ? meta.retryFromTurnId! : null,
        retryAfterGeneration: dispatchedRetry ? meta.retryAfterGeneration! : null,
        replyToSubmissionId: meta.replyToSubmissionId ?? null,
        sessionId: meta.sessionId ?? null, turnId: meta.turnId ?? null,
        fidelity: noPersistence }) as RetainedSubmission);
      records.set(id!, record);
      sequence = Math.max(sequence, record.localSequence);
      return receipt(record);
    },
    beginDispatch(id, sessionId) {
      if (!current() || latestId !== id) return null;
      const record = records.get(id);
      if (!record || record.status === "superseded" || record.status === "admitted"
        || record.status === "submitting" || record.status === "unconfirmed") return null;
      if (record.turnId && record.retryFromTurnId !== record.turnId) return null;
      const payload = record.dispatchPayload ?? frozen({ ...record.payload,
        ...(record.payload.type === "start_turn" && !record.payload.session_id && sessionId ? { session_id: sessionId } : {}) });
      const boundSession = record.sessionId ?? (payload.type === "start_turn" ? payload.session_id : null)
        ?? (record.replyToSubmissionId ? records.get(record.replyToSubmissionId)?.sessionId : null) ?? null;
      if (boundSession && !sessionMatches(record, boundSession)) return null;
      const next = put({ ...record, dispatchPayload: payload, sessionId: boundSession,
        generation: record.generation + 1, status: "submitting" });
      return frozen({ submissionId: id, generation: next.generation, intentId: next.intentId, scope, payload });
    },
    transition(id, generation, result) {
      const record = records.get(id);
      if (!current() || !record || record.generation !== generation) return false;
      if (result.outcome === "retryable") {
        if (record.kind !== "new_question" || !record.turnId || result.submissionId !== id
          || result.turnId !== record.turnId || !sessionMatches(record, result.sessionId)
          || !["failed", "cancelled"].includes(result.status)) return false;
        put({ ...record, status: record.status === "superseded" ? "superseded" : "retained",
          retryFromTurnId: record.turnId, retryAfterGeneration: generation });
        return true;
      }
      if (result.outcome === "unadmitted" && record.turnId) return false;
      if (result.outcome === "accepted" && (result.submissionId !== id || !validId(result.sessionId)
        || !validId(result.turnId) || !sessionMatches(record, result.sessionId)
        || (record.payload.type === "submit_user_reply" && record.payload.turn_id !== result.turnId))) return false;
      if (record.status === "admitted") return result.outcome === "accepted"
        && result.sessionId === record.sessionId && result.turnId === record.turnId;
      if (result.outcome === "accepted" && record.turnId && record.turnId !== result.turnId
        && !hasDispatchedRetry(record)) return false;
      const status = result.outcome === "accepted" ? "admitted" : result.outcome === "busy" || result.outcome === "unadmitted"
        ? "retained" : result.outcome;
      put({ ...record, status: record.status === "superseded" ? "superseded" : status,
        ...(result.outcome === "accepted" ? { sessionId: result.sessionId, turnId: result.turnId,
          retryFromTurnId: null, retryAfterGeneration: null } : {}) });
      return true;
    },
    awaitingSettlement(id) {
      const record = records.get(id);
      if (current() && record && latestId === id && record.status !== "superseded") put({ ...record, status: "awaiting_settlement" });
    },
    recordRetirement(id, retirement) {
      const record = records.get(id);
      if (!current() || !record || record.status !== "superseded" || !record.retirementId) return false;
      if (!validId(retirement.session_id)
        || (retirement.disposition === "fenced_unadmitted" ? retirement.turn_id != null
          : !["waiting", "settled"].includes(retirement.disposition) || !validId(retirement.turn_id))) return false;
      if (!sessionMatches(record, retirement.session_id)
        || (record.turnId && (retirement.disposition === "fenced_unadmitted"
          || (record.turnId !== retirement.turn_id && !hasDispatchedRetry(record))))) return false;
      put({ ...record, retirement: frozen({ ...retirement }), sessionId: retirement.session_id,
        turnId: retirement.turn_id ?? record.turnId, retryFromTurnId: null, retryAfterGeneration: null });
      return true;
    },
  };
}
