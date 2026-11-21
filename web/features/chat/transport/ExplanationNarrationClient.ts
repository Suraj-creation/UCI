import type { StartTurnCommand } from "@/contracts/generated/turn-protocol";
import { buildCancelTurn } from "@/contracts/parse/turn-command";
import { apiFetch, apiUrl } from "@/shared/api/client";
import { scopedUrl } from "@/lib/workspace-scope";
import { randomUuid } from "@/lib/random-uuid";
import { sha256, verifyNarrationAudio } from "@/lib/narration-audio";
import { ExplanationFailure, speechFailureCode } from "@/lib/explanation-errors";
import type { ExplanationNarration, ExplanationTarget } from "../model/explanation";
import { createRetainedInputLedger, sameRetentionScope, type RetentionScope, type AdmissionAttempt, type SubmissionResult } from "../model/retained-input";
import { buildStartTurnInput } from "../controllers/buildStartTurnInput";
import { createSubmissionAdmissionPump, SubmissionSettlementClient } from "./SubmissionSettlementClient";
import { TurnRuntimeClient, type TurnRuntimeClientOptions } from "./TurnRuntimeClient";
export type NarrationRequest = NonNullable<StartTurnCommand["explanation_request"]>;
export type AcceptedNarration = { narration: ExplanationNarration; script: string };
function aborted() { return new DOMException("Narration cancelled", "AbortError"); }
function delay(ms: number, signal: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    if (signal.aborted) { reject(aborted()); return; }
    const abort = () => { clearTimeout(timer); reject(aborted()); };
    const timer = setTimeout(() => { signal.removeEventListener("abort", abort); resolve(); }, ms);
    signal.addEventListener("abort", abort, { once: true });
  });
}
/** Derived jobs reuse the I2 latest-slot ledger/admission pump, never a chat reducer. */
export class ExplanationNarrationClient {
  private readonly ledger;
  private readonly settlement;
  private active: AbortController | null = null;
  constructor(private readonly options: { scope: RetentionScope; currentScope(): RetentionScope | null;
    fetch?: typeof apiFetch; createRuntime?(options: TurnRuntimeClientOptions): TurnRuntimeClient }) {
    this.ledger = createRetainedInputLedger({ scope: options.scope, currentScope: options.currentScope, persist: () => null });
    this.settlement = new SubmissionSettlementClient({ currentScope: options.currentScope, fetch: options.fetch });
  }
  private check(signal: AbortSignal) {
    if (signal.aborted || !sameRetentionScope(this.options.currentScope(), this.options.scope)) throw aborted();
  }
  async retire(signal: AbortSignal): Promise<boolean> {
    this.active?.abort();
    // Explicit retirement and the next admission share one ledger identity
    // and receipt. A second retirement ID would conflict with the server fence.
    this.ledger.supersede();
    const controller = new AbortController();
    let expired = false;
    const abort = () => controller.abort();
    signal.addEventListener("abort", abort, { once: true });
    if (signal.aborted) abort();
    const timeout = setTimeout(() => { expired = true; controller.abort(); }, 15000);
    try {
      for (const record of this.ledger.getSnapshot().records) {
        if (!record.dispatchPayload || record.retirement && record.retirement.disposition !== "waiting") continue;
        const retirementId = record.retirementId;
        if (!retirementId) return false;
        while (true) {
          this.check(controller.signal);
          const receipt = await new Promise<Awaited<ReturnType<SubmissionSettlementClient["settle"]>>>((resolve, reject) => {
            const cancelled = () => reject(aborted());
            controller.signal.addEventListener("abort", cancelled, { once: true });
            this.settlement.settle({ scope: this.options.scope, submissionId: record.submissionId, retirementId,
              ...(record.sessionId ? { sessionId: record.sessionId } : {}) }, { signal: controller.signal }).then(value => {
                controller.signal.removeEventListener("abort", cancelled); resolve(value);
              }, error => { controller.signal.removeEventListener("abort", cancelled); reject(error); });
          });
          this.check(controller.signal);
          if (!this.ledger.recordRetirement(record.submissionId, receipt)) return false;
          if (receipt.disposition !== "waiting") break;
          await delay(100, controller.signal);
        }
      }
      return true;
    } catch (error) { if (expired) return false; throw error; }
    finally { clearTimeout(timeout); signal.removeEventListener("abort", abort); }
  }
  async request(input: { sessionId: string; target: ExplanationTarget; request: NarrationRequest; intentId: string }, signal: AbortSignal): Promise<AcceptedNarration> {
    this.check(signal);
    const controller = new AbortController(); this.active?.abort(); this.active = controller;
    const abort = () => controller.abort(); signal.addEventListener("abort", abort, { once: true });
    let runtime: TurnRuntimeClient | undefined;
    let closeAttempt: (() => void) | undefined;
    let terminalResolve!: (value: Record<string, unknown>) => void, terminalReject!: (error: unknown) => void;
    const terminal = new Promise<Record<string, unknown>>((resolve, reject) => { terminalResolve = resolve; terminalReject = reject; });
    void terminal.catch(() => {});
    let result: Record<string, unknown> | null = null;
    const retained = this.ledger.retain({ intentId: input.intentId, target: input.target, kind: "new_question",
      payload: { ...buildStartTurnInput({ content: "Explain the displayed concept.", sessionId: input.sessionId,
        workspaceId: this.options.scope.workspaceId, capability: "explanation_narration", persistUserMessage: false,
        clientSubmissionId: randomUuid(), explanationRequest: input.request, tools: [] }), type: "start_turn" } });
    if (!retained.accepted) throw new Error("Narration could not be retained");
    const start = (attempt: AdmissionAttempt): Promise<SubmissionResult> => new Promise((resolve, reject) => {
      let attemptRuntime: TurnRuntimeClient | undefined;
      let closed = false;
      let admitted = false;
      const close = () => {
        if (closed) return;
        closed = true;
        controller.signal.removeEventListener("abort", stop);
        attemptRuntime?.stop();
        if (runtime === attemptRuntime) runtime = undefined;
      };
      const stop = () => {
        if (closed) return;
        const turnId = attemptRuntime?.cursor.turnId;
        if (turnId) attemptRuntime?.send(buildCancelTurn(turnId));
        close(); reject(aborted()); terminalReject(aborted());
      };
      closeAttempt = close;
      controller.signal.addEventListener("abort", stop, { once: true });
      const configuration: TurnRuntimeClientOptions = {
        expectedSubmissionId: attempt.submissionId, expectedSessionId: input.sessionId, expectedExecutionKind: "explanation_narration",
        isCurrentScope: () => sameRetentionScope(this.options.currentScope(), this.options.scope),
        url: apiUrl(scopedUrl("/ws", this.options.scope.workspaceId)),
        onEvent: event => {
          if (closed || controller.signal.aborted || runtime !== attemptRuntime) return;
          if (event.type === "protocol_error") {
            if (!admitted && !attemptRuntime?.cursor.turnId && !event.turn_id
              && event.error_code === "active_turn_conflict" && event.retryable === true
              && event.client_submission_id === attempt.submissionId && event.session_id === input.sessionId
              && event.execution_kind === "explanation_narration") {
              close();
              resolve({ outcome: "busy", code: "active_turn_conflict" });
              return;
            }
            reject(new Error("Narration admission failed")); terminalReject(new Error("Narration admission failed")); return;
          }
          if (!("metadata" in event)) return;
          if (event.type === "session" && event.turn_id && event.session_id === input.sessionId) {
            admitted = true;
            resolve({ outcome: "accepted", submissionId: attempt.submissionId, sessionId: input.sessionId, turnId: event.turn_id });
          }
          if (event.type === "result" && event.metadata?.result && typeof event.metadata.result === "object") result = event.metadata.result as Record<string, unknown>;
          if (event.type === "error") { terminalReject(new Error("Narration generation failed")); reject(new Error("Narration generation failed")); }
          if (event.type === "done") {
            if (result && event.metadata?.status === "completed") terminalResolve(result);
            else terminalReject(new Error("Narration has no complete result"));
          }
        },
      };
      attemptRuntime = this.options.createRuntime?.(configuration) ?? new TurnRuntimeClient(configuration);
      runtime = attemptRuntime;
      attemptRuntime.connect(); attemptRuntime.send(attempt.payload as StartTurnCommand);
    });
    const pump = createSubmissionAdmissionPump({ ledger: this.ledger, currentScope: this.options.currentScope,
      settle: (request, context) => this.settlement.settle(request, context), start,
      // An uncertain derived admission is recoverable, never automatically restarted.
      reconcile: async () => ({ outcome: "unconfirmed" }) });
    try {
      const admitted = await pump.run({ signal: controller.signal });
      if (admitted.outcome !== "admitted") throw new Error("Narration admission unconfirmed");
      const raw = await terminal; this.check(controller.signal);
      if (raw.v !== 1 || raw.narration_turn_id !== admitted.turnId || raw.target_revision !== input.target.revision
        || raw.delivery_role !== (input.request.delivery_role ?? "full") || raw.prompt_version !== "narration-v1" || raw.finish_reason !== "stop"
        || raw.language !== input.request.language || typeof raw.script !== "string" || !raw.script.trim()
        || typeof raw.script_hash !== "string" || raw.script_hash !== raw.narration_revision || await sha256(raw.script) !== raw.script_hash) throw new Error("Invalid narration result");
      this.check(controller.signal);
      return { script: raw.script, narration: Object.freeze({ id: admitted.turnId, revision: raw.script_hash,
        scriptDigest: raw.script_hash, targetRevision: input.target.revision, deliveryRole: input.request.delivery_role ?? "full", complete: true }) };
    } finally { signal.removeEventListener("abort", abort); closeAttempt?.(); if (this.active === controller) this.active = null; }
  }
  async synthesize(value: AcceptedNarration, signal: AbortSignal) {
    this.check(signal);
    const response = await (this.options.fetch ?? apiFetch)(apiUrl(scopedUrl("/api/voice/narration", this.options.scope.workspaceId)), {
      method: "POST", headers: { "Content-Type": "application/json" }, cache: "no-store", signal,
      body: JSON.stringify({ narration_turn_id: value.narration.id, expected_target_revision: value.narration.targetRevision,
        expected_script_revision: value.narration.revision }),
    });
    this.check(signal);
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new ExplanationFailure(response.status === 504 ? "tts_timeout" : speechFailureCode(body?.detail?.code));
    }
    let verified;
    try { verified = await verifyNarrationAudio(await response.json(), { ...value.narration, script: value.script }); }
    catch { this.check(signal); throw new ExplanationFailure("audio_invalid"); }
    this.check(signal); return verified;
  }
  dispose() { this.active?.abort(); this.active = null; }
}
