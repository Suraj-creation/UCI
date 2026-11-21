import { apiFetch } from "@/shared/api/client";
import { scopedUrl } from "@/lib/workspace-scope";
import { retentionScopeKey, sameRetentionScope, type RetentionScope } from "../model/retained-input";
import type { ExplanationCoordinator } from "../model/explanation";
import {
  buildExplanationCheckpoint,
  explanationCheckpointOwner,
  isCurrentCheckpointOwner,
  parseExplanationCheckpoint,
  type ExplanationCheckpoint,
  type ExplanationCheckpointDraft,
  type ExplanationCheckpointOwner,
} from "../model/explanation-checkpoint";

export type CheckpointWriteRequest = Readonly<{
  scope: RetentionScope;
  sessionId: string;
  expectedRevision: number;
  checkpoint: ExplanationCheckpointDraft;
}>;
export type CheckpointWriteResult =
  | Readonly<{ outcome: "saved"; checkpoint: ExplanationCheckpoint }>
  | Readonly<{ outcome: "conflict"; currentRevision: number | null }>;
type Write = (request: CheckpointWriteRequest, context: { signal: AbortSignal }) => Promise<CheckpointWriteResult>;
export type ExplanationCheckpointPorts = Readonly<{
  currentScope(): RetentionScope | null;
  write: Write;
}>;

export class ExplanationCheckpointError extends Error {
  constructor(readonly reason: "scope_changed" | "invalid_request" | "invalid_receipt" | "http_error", readonly status?: number) {
    super(`Explanation checkpoint ${reason}`);
    this.name = "ExplanationCheckpointError";
  }
}
function validRevision(value: unknown): value is number {
  return Number.isSafeInteger(value) && Number(value) >= 0;
}
function canonical(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(canonical).join(",")}]`;
  if (value !== null && typeof value === "object") return `{${Object.entries(value)
    .sort(([a], [b]) => a.localeCompare(b)).map(([key, item]) => `${JSON.stringify(key)}:${canonical(item)}`).join(",")}}`;
  return JSON.stringify(value);
}

/** Scoped HTTP CAS only; it grants neither admission nor delivery authority. */
export class ExplanationCheckpointClient {
  private readonly request: typeof apiFetch;
  constructor(private readonly options: { currentScope(): RetentionScope | null; fetch?: typeof apiFetch }) {
    this.request = options.fetch ?? apiFetch;
  }
  async write(request: CheckpointWriteRequest, options: { signal?: AbortSignal } = {}): Promise<CheckpointWriteResult> {
    const scope = { ...request.scope };
    const check = () => {
      if (options.signal?.aborted) throw new DOMException("Checkpoint write aborted", "AbortError");
      if (!scope.principal || !sameRetentionScope(this.options.currentScope(), scope)) throw new ExplanationCheckpointError("scope_changed");
    };
    check();
    const checkpoint = parseExplanationCheckpoint({ ...request.checkpoint, revision: request.expectedRevision + 1 });
    if (!validRevision(request.expectedRevision) || !checkpoint || !request.sessionId || request.sessionId.length > 100
      || (checkpoint.batch && checkpoint.batch.sessionId !== request.sessionId)) throw new ExplanationCheckpointError("invalid_request");
    const { revision: _revision, ...draft } = checkpoint;
    void _revision;
    const response = await this.request(scopedUrl(`/api/sessions/${encodeURIComponent(request.sessionId)}/learning-experience`, scope.workspaceId), {
      method: "PATCH", headers: { "Content-Type": "application/json" }, cache: "no-store", signal: options.signal,
      body: JSON.stringify({ expected_revision: request.expectedRevision, checkpoint: draft }),
    });
    check();
    if (!response.ok && response.status !== 409) throw new ExplanationCheckpointError("http_error", response.status);
    const raw: unknown = await response.json();
    check();
    if (response.status === 409) {
      const detail = (raw as { detail?: { code?: unknown; current_revision?: unknown } } | null)?.detail;
      if (!detail || !["checkpoint_conflict", "invalid_checkpoint"].includes(String(detail.code))
        || !(detail.current_revision === null || validRevision(detail.current_revision))) throw new ExplanationCheckpointError("invalid_receipt");
      return { outcome: "conflict", currentRevision: detail.current_revision as number | null };
    }
    const committed = parseExplanationCheckpoint(raw);
    if (!committed || canonical(committed) !== canonical(checkpoint)) throw new ExplanationCheckpointError("invalid_receipt");
    return { outcome: "saved", checkpoint: committed };
  }
}

/** One in-flight CAS and one latest local snapshot; old callbacks cannot own new progress. */
export function createExplanationCheckpointWriter(options: {
  coordinator: ExplanationCoordinator;
  currentScope(): RetentionScope | null;
  write: Write;
}) {
  type Pending = { scope: RetentionScope; sessionId: string; checkpoint: ExplanationCheckpointDraft;
    owner: ExplanationCheckpointOwner; initialRevision: number; key: string; restorationSequence: number };
  let active = true;
  let pending: Pending | null = null;
  let running: Promise<void> | null = null;
  let completeRunning: (() => void) | null = null;
  let controller: AbortController | null = null;
  let restorationSequence = options.coordinator.getSnapshot().restorationSequence;
  const revisions = new Map<string, number>();
  const conflicts = new Map<string, number | null>();
  const current = (item: Pending) => active && sameRetentionScope(options.currentScope(), item.scope)
    && isCurrentCheckpointOwner(options.coordinator.getSnapshot(), item.owner);
  async function drain() {
    try {
      while (active && pending) {
        const item = pending;
        pending = null;
        if (!current(item)) continue;
        if (conflicts.has(item.key)) {
          options.coordinator.dispatch({ type: "CHECKPOINT_CONFLICT", owner: item.owner, currentRevision: conflicts.get(item.key)! });
          continue;
        }
        controller = new AbortController();
        try {
          const result = await options.write({ scope: item.scope, sessionId: item.sessionId,
            expectedRevision: revisions.get(item.key) ?? item.initialRevision, checkpoint: item.checkpoint }, { signal: controller.signal });
          if (!active || !sameRetentionScope(options.currentScope(), item.scope)
            || options.coordinator.getSnapshot().restorationSequence !== item.restorationSequence) continue;
          if (result.outcome === "conflict") {
            conflicts.set(item.key, result.currentRevision);
            if (current(item)) options.coordinator.dispatch({ type: "CHECKPOINT_CONFLICT", owner: item.owner, currentRevision: result.currentRevision });
          } else {
            // A stale owner's successful CAS still advanced the store. Its receipt
            // may order the next write, but cannot mutate the newer local intent.
            revisions.set(item.key, result.checkpoint.revision);
            if (current(item) && canonical(buildExplanationCheckpoint(options.coordinator.getSnapshot())) === canonical(item.checkpoint)) {
              options.coordinator.dispatch({ type: "CHECKPOINT_SAVED", owner: item.owner, revision: result.checkpoint.revision });
            }
          }
        } catch {
          if (current(item)) options.coordinator.dispatch({ type: "CHECKPOINT_FAILED", owner: item.owner });
        } finally { controller = null; }
      }
    } finally {
      // Clear the queue guard synchronously at the loop boundary. A promise
      // finalizer leaves a microtask gap in which a new save can be stranded.
      const finish = completeRunning;
      completeRunning = null;
      running = null;
      finish?.();
    }
  }
  function save(): Promise<void> {
    const snapshot = options.coordinator.getSnapshot();
    const scope = options.currentScope();
    const checkpoint = buildExplanationCheckpoint(snapshot);
    if (!checkpoint && active && snapshot.enabled && scope?.principal && snapshot.experience
      && snapshot.experience.scope === retentionScopeKey(scope) && snapshot.batch
      && snapshot.homeTargets.length === snapshot.batch.displayedUnitIds.length
      && snapshot.homeTargets.every((target, index) => target.kind === "home_unit"
        && target.source.unitId === snapshot.batch!.displayedUnitIds[index]
        && target.source.sessionId === snapshot.batch!.sessionId && target.source.messageId === snapshot.batch!.messageId
        && target.source.revision === target.revision)) {
      options.coordinator.dispatch({ type: "CHECKPOINT_FAILED", owner: explanationCheckpointOwner(snapshot) });
      return Promise.resolve();
    }
    if (!active || (!snapshot.enabled && !snapshot.modeExited) || !scope?.principal || !snapshot.experience || !checkpoint
      || snapshot.experience.scope !== retentionScopeKey(scope)
      || (snapshot.error === "source_unverified" && !snapshot.modeExited)) return Promise.resolve();
    if (snapshot.restorationSequence !== restorationSequence) {
      restorationSequence = snapshot.restorationSequence;
      revisions.clear();
      conflicts.clear();
    }
    pending = { scope: { ...scope }, sessionId: snapshot.experience.rootSessionId, checkpoint,
      owner: explanationCheckpointOwner(snapshot), initialRevision: snapshot.checkpointRevision,
      key: JSON.stringify([scope.principal, scope.workspaceId, snapshot.experience.rootSessionId]),
      restorationSequence: snapshot.restorationSequence };
    if (snapshot.persistence === "conflict") conflicts.set(pending.key, null);
    if (running) return running;
    running = new Promise<void>(resolve => { completeRunning = resolve; });
    const result = running;
    void drain();
    return result;
  }
  return {
    save,
    exit(): Promise<void> { options.coordinator.dispatch({ type: "EXIT_MODE" }); return save(); },
    dispose() { active = false; pending = null; controller?.abort(); },
  };
}
