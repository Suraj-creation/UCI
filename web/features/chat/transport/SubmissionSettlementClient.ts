import { apiFetch } from "@/shared/api/client";
import { scopedUrl } from "@/lib/workspace-scope";
import {
  sameRetentionScope,
  type AdmissionAttempt,
  type RetainedInputLedger,
  type RetainedSubmission,
  type RetentionScope,
  type RetirementReceipt,
  type SubmissionResult,
} from "../model/retained-input";

export type { AdmissionAttempt } from "../model/retained-input";
export type AdmissionResult = SubmissionResult;
export type SettlementRequest = Readonly<{
  scope: RetentionScope;
  submissionId: string;
  retirementId: string;
  sessionId?: string;
}>;
export class SubmissionSettlementError extends Error {
  constructor(readonly reason: "scope_changed" | "invalid_request" | "invalid_receipt" | "http_error", readonly status?: number) {
    super(`Submission settlement ${reason}`);
    this.name = "SubmissionSettlementError";
  }
}
function validId(value: unknown): value is string {
  return typeof value === "string" && value.length > 0 && value.length <= 100;
}
function abortError() {
  return new DOMException("Submission observation aborted", "AbortError");
}

/** Explicitly scoped, idempotent retirement observation; this never starts a turn. */
export class SubmissionSettlementClient {
  private readonly request: typeof apiFetch;
  constructor(private readonly options: {
    currentScope(): RetentionScope | null;
    fetch?: typeof apiFetch;
  }) {
    this.request = options.fetch ?? apiFetch;
  }

  async settle(request: SettlementRequest, options: { signal?: AbortSignal } = {}): Promise<RetirementReceipt> {
    const scope = { ...request.scope };
    const check = () => {
      if (options.signal?.aborted) throw abortError();
      if (!scope.principal || !sameRetentionScope(this.options.currentScope(), scope)) throw new SubmissionSettlementError("scope_changed");
    };
    check();
    if (!validId(request.submissionId) || !validId(request.retirementId)
      || (request.sessionId !== undefined && !validId(request.sessionId))) throw new SubmissionSettlementError("invalid_request");
    const response = await this.request(scopedUrl("/api/sessions/submission-settlement", scope.workspaceId), {
      method: "POST", headers: { "Content-Type": "application/json" }, cache: "no-store", signal: options.signal,
      body: JSON.stringify({ submission_id: request.submissionId, retirement_id: request.retirementId,
        ...(request.sessionId !== undefined ? { session_id: request.sessionId } : {}) }),
    });
    check();
    if (!response.ok) throw new SubmissionSettlementError("http_error", response.status);
    const raw = await response.json() as Record<string, unknown> | null;
    check();
    if (!raw || !validId(raw.session_id)
      || !["waiting", "settled", "fenced_unadmitted"].includes(String(raw.disposition))
      || (raw.disposition === "fenced_unadmitted" ? raw.turn_id != null : !validId(raw.turn_id))) {
      throw new SubmissionSettlementError("invalid_receipt");
    }
    return Object.freeze({ disposition: raw.disposition as RetirementReceipt["disposition"], session_id: raw.session_id,
      ...(validId(raw.turn_id) ? { turn_id: raw.turn_id } : {}) });
  }
}

export type AdmissionPumpResult =
  | Readonly<{ outcome: "idle" | "stale" }>
  | Readonly<{ outcome: "admitted"; submissionId: string; sessionId: string; turnId: string }>
  | Readonly<{ outcome: "retained"; submissionId: string; reason: "waiting" | "busy" | "unconfirmed" | "failed" }>;
export interface SubmissionAdmissionPumpOptions {
  ledger: RetainedInputLedger;
  currentScope(): RetentionScope | null;
  settle(request: SettlementRequest, context: { signal: AbortSignal }): Promise<RetirementReceipt>;
  start(attempt: AdmissionAttempt, context: { signal: AbortSignal }): Promise<AdmissionResult>;
  /** `unadmitted` is authoritative evidence permitting an identical resend. */
  reconcile(attempt: AdmissionAttempt, context: { signal: AbortSignal }): Promise<AdmissionResult>;
  now?(): number;
  delay?(milliseconds: number, signal: AbortSignal): Promise<void>;
}

function delay(milliseconds: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) { reject(abortError()); return; }
    const abort = () => { clearTimeout(timer); reject(abortError()); };
    const timer = setTimeout(() => { signal.removeEventListener("abort", abort); resolve(); }, milliseconds);
    signal.addEventListener("abort", abort, { once: true });
  });
}
/** Ports may ignore cancellation; their late promise cannot regain local authority. */
function observed<T>(promise: Promise<T>, signal: AbortSignal): Promise<T> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) { reject(abortError()); return; }
    const abort = () => reject(abortError());
    signal.addEventListener("abort", abort, { once: true });
    promise.then(value => { signal.removeEventListener("abort", abort); resolve(value); }, error => {
      signal.removeEventListener("abort", abort); reject(error);
    });
  });
}
function attemptFor(record: RetainedSubmission): AdmissionAttempt {
  return Object.freeze({ submissionId: record.submissionId, generation: record.generation,
    intentId: record.intentId, scope: record.scope, payload: record.dispatchPayload ?? record.payload });
}

/** Fake/live admission ports share one latest-slot pump; there is no FIFO generation queue. */
export function createSubmissionAdmissionPump(options: SubmissionAdmissionPumpOptions): {
  run(context?: { signal?: AbortSignal }): Promise<AdmissionPumpResult>;
} {
  const { ledger } = options;
  const now = options.now ?? Date.now;
  const wait = options.delay ?? delay;
  let generation = 0;
  let previous: AbortController | null = null;
  return {
    async run(context = {}) {
      const runGeneration = ++generation;
      previous?.abort();
      const controller = new AbortController();
      previous = controller;
      const { signal } = controller;
      const abort = () => controller.abort();
      context.signal?.addEventListener("abort", abort, { once: true });
      if (context.signal?.aborted) abort();
      const started = now();
      let waited = 0;
      let retries = 0;
      let expired = false;
      const deadline = setTimeout(() => { expired = true; abort(); }, 15_000);
      const active = () => generation === runGeneration && !signal.aborted
        && sameRetentionScope(options.currentScope(), ledger.scope);
      const latest = () => {
        const id = ledger.getSnapshot().latestId;
        return id ? ledger.get(id) : undefined;
      };
      const retained = (reason: "waiting" | "busy" | "unconfirmed" | "failed"): AdmissionPumpResult => {
        const record = latest() ?? ledger.getSnapshot().records.find(item => item.status === "superseded"
          && item.dispatchPayload && item.retirementId && (!item.retirement || item.retirement.disposition === "waiting"));
        return record ? { outcome: "retained", submissionId: record.submissionId, reason } : { outcome: "idle" };
      };
      const backoff = async () => {
        const remaining = 15_000 - Math.max(now() - started, waited);
        if (remaining <= 0) return false;
        const milliseconds = Math.min(100 * 2 ** Math.min(retries++, 4), 1_000, remaining);
        await observed(wait(milliseconds, signal), signal);
        waited += milliseconds;
        return active() && Math.max(now() - started, waited) < 15_000;
      };
      let waitingReason: "waiting" | "busy" | "unconfirmed" | "failed" = "unconfirmed";
      try {
        while (active()) {
          let waiting = false;
          for (const obsolete of ledger.getSnapshot().records) {
            if (obsolete.status !== "superseded" || !obsolete.dispatchPayload || !obsolete.retirementId
              || (obsolete.retirement && obsolete.retirement.disposition !== "waiting")) continue;
            const current = latest();
            if (current?.status === "retained") ledger.awaitingSettlement(current.submissionId);
            const receipt = await observed(options.settle({ scope: obsolete.scope, submissionId: obsolete.submissionId,
              retirementId: obsolete.retirementId, ...(obsolete.sessionId ? { sessionId: obsolete.sessionId } : {}) }, { signal }), signal);
            if (!active()) return { outcome: "stale" };
            if (!ledger.recordRetirement(obsolete.submissionId, receipt)) return retained("unconfirmed");
            if (receipt.disposition === "waiting") { waiting = true; break; }
          }
          if (waiting) {
            waitingReason = "waiting";
            if (!await backoff()) return active() ? retained("waiting") : { outcome: "stale" };
            continue;
          }
          const record = latest();
          if (!active()) return { outcome: "stale" };
          if (!record) return { outcome: "idle" };
          if (record.status === "admitted" && record.sessionId && record.turnId) return {
            outcome: "admitted", submissionId: record.submissionId, sessionId: record.sessionId, turnId: record.turnId,
          };
          const uncertain = record.status === "unconfirmed" || record.status === "submitting";
          const sessionBinding = ledger.getSnapshot().records.filter(item => item.status === "superseded"
            && item.target.key === record.target.key
            && item.retirement && item.retirement.disposition !== "waiting").at(-1)?.retirement?.session_id;
          const attempt = uncertain ? attemptFor(record) : ledger.beginDispatch(record.submissionId, sessionBinding);
          if (!attempt || !active()) return { outcome: "stale" };
          let result: AdmissionResult;
          try {
            result = await observed(uncertain ? options.reconcile(attempt, { signal }) : options.start(attempt, { signal }), signal);
          } catch {
            if (!active()) return expired ? retained(waitingReason) : { outcome: "stale" };
            ledger.transition(attempt.submissionId, attempt.generation, { outcome: "unconfirmed" });
            return retained("unconfirmed");
          }
          if (!active()) return { outcome: "stale" };
          // Only reconciliation can authorize a resend; a start's negative result is uncertain delivery.
          if (!uncertain && (result.outcome === "unadmitted" || result.outcome === "retryable")) result = { outcome: "unconfirmed" };
          if (!ledger.transition(attempt.submissionId, attempt.generation,
            uncertain && result.outcome === "busy" ? { outcome: "unconfirmed" } : result)) {
            ledger.transition(attempt.submissionId, attempt.generation, { outcome: "unconfirmed" });
            if (latest()?.submissionId !== attempt.submissionId) continue;
            return retained("unconfirmed");
          }
          // Historical admission may bind its own record; it never completes a newer input.
          if (latest()?.submissionId !== attempt.submissionId) continue;
          if (result.outcome === "accepted") return { outcome: "admitted", submissionId: result.submissionId,
            sessionId: result.sessionId, turnId: result.turnId };
          if (result.outcome === "unadmitted" || result.outcome === "retryable") continue;
          if (result.outcome === "busy" && result.code === "active_turn_conflict") {
            waitingReason = "busy";
            if (!await backoff()) return active() ? retained("busy") : { outcome: "stale" };
            continue;
          }
          return retained(result.outcome === "failed" ? "failed" : "unconfirmed");
        }
        return { outcome: "stale" };
      } catch {
        return active() || expired ? retained(waitingReason) : { outcome: "stale" };
      } finally {
        clearTimeout(deadline);
        context.signal?.removeEventListener("abort", abort);
        if (previous === controller) previous = null;
      }
    },
  };
}
