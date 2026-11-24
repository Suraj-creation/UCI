# Slice 2 Synthetic Planner Handoff and Recovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `subagent-driven-development` or `executing-plans` to implement this plan task-by-task **only after explicit coding authorization**. No implementer dispatch, source edit, database operation, dependency/runtime installation or commit is authorized by preparing or reviewing this document.

**Status:** **Plan candidate 1, 2026-11-15. Awaiting independent fresh-context review and the owner's exact-plan approval (together with the S2-D5 limits), followed by a separate coding go-ahead.** This document contains no implementation code, no test code and no applied schema. Table and column specifications below are review obligations, not SQL files.

**Goal:** A separately run synthetic planner worker takes one bounded planning unit for an admitted responsibility through the ledger owner only, over a private signed loopback channel, and returns a synthetic plan proposal; the slice proves durable, attributable, fenced handoff and its recovery from duplicate, lost, stale, racing, killed and restarted parties, and shows ownership, freshness and the last checkpoint separately from the unchanged parent state.

**Architecture:** The existing single FastAPI process keeps the one `ResponsibilityOwner` thread, `G` and the one SQLite ledger. A store created together with an operator handoff registration file has schema version 2 (version 1 plus handoff tables); the owner then also serves worker commands from a second HTTP listener bound to `127.0.0.1`, started in the API lifespan and closed before the owner. The worker is a separate process in a new `deeptutor/workers/` package that imports only the standard library and a shared stdlib-only signing module; it has no storage path and an audit hook that terminates it on any SQLite, data-file, foreign-socket or process-spawn attempt. The public surface gains one additive read, `GET …/responsibilities/{id}/planning-handoff`.

**Tech stack:** Existing Python 3.11–3.14 with stdlib `sqlite3` (qualified build 3.51.3 or newer, as in Slice 1), `hmac`, `hashlib`, `http.client`, threading and `sys.addaudithook`; existing FastAPI/Starlette/uvicorn/Pydantic; existing Next.js/React/i18next; existing pytest, Node test runner, Vitest and Playwright. **No new runtime package is proposed.**

**Spec:** [Slice 2 design, revision 3 (final input)](slice_02_planner_handoff_design_2026-11-15.md); [owner selections S2-D1 to S2-D4](slice_02_owner_decisions_2026-11-15.md); [Slice 1 plan](slice_01_lifecycle_plan.md) and [results](slice_01_results.md) as the preserved baseline; [N1 failure-fixture catalogue](../research/2026-11-15/failure-fixture-catalogue.md); decisions [D02](../drafting/decisions/d02_host_dependent_recovery.md), [D03 access](../drafting/decisions/d03_ledger_owner_access.md), [D03 stop-confirmed](../drafting/decisions/d03_single_host_stop_confirmed_recovery.md), [D05](../drafting/decisions/d05_separately_provisioned_workers.md), [D07](../drafting/decisions/d07_canonical_polling.md), [D08](../drafting/decisions/d08_http_reads_sse_changes.md), [D10](../drafting/decisions/d10_shared_account_aggregate_ceiling.md). The machine-readable [file inventory](slice_02_file_inventory.json) and this plan form one review candidate.

**Review state:** Written against the owner-selected recommended options S2-D1 A, S2-D2 A, S2-D3 C and S2-D4 A, and against the S2-D5 values proposed in the design, carried here as exact required limits for approval with this plan. Where the design left a mechanism open, this plan makes a choice and labels it **PLAN DECISION** (collected in §10.3). No approval is claimed for any of them.

## 1. Delivery boundary and review-significant bindings

This is the second reviewed implementation slice. It builds on the approved Slice 1 and changes none of its reviewed public contracts. All later source work follows the file inventory; a necessary unlisted change is an inventory amendment reviewed before the edit, as in Slice 1.

| Slice 2 binding | Concrete choice and reason | Cost / qualification limit |
| --- | --- | --- |
| Worker-to-owner channel (S2-D1 A) | Second HTTP listener in the owning process, host literal `127.0.0.1`, port from the registration file, served by a second `uvicorn.Server` running a minimal Starlette application defined in `deeptutor/api/responsibility_worker_listener.py`. Started from `deeptutor/api/main.py` lifespan after the container starts and only for a version 2 store; closed before stream registry and owner. The application container cannot import API code, so the lifespan owns it. | Single host. Any local process can connect; the signature is the gate, not the address. No connection-count limit beyond the one-command admission cap; a local connection flood is outside this evaluation's threat model and is stated in the guide. |
| Worker credential (S2-D2 A) | Operator-created registration file listing one or two worker ids with random 256-bit secrets and the S2-D5 limits. HMAC-SHA-256 over a canonical request string and over each response, bound to a one-time challenge at `hello`; owner-minted worker instance ids stored in the ledger. Registration digest pinned in the store, in `owner.lock` and re-read on every operation. | Plain-text secrets in an owner-only file; evaluation grade, not a production credential scheme. Changing workers means a new evaluation store; no in-place revocation. |
| Replacement rule (S2-D3 C) | The only assignment kind, `synthetic_plan`, is recorded as owner-mediated. An expired lease is closed in a write transaction with basis `lease_expired_fenced`, the fence increments and the assignment is re-offered. A kind with unmediated capability cannot be represented: the schema and pure kind table admit only `owner_mediated = 1`. | Lease age alone triggers replacement for this kind. FX-AGE-01, FX-AGE-02 and FX-AGE-04 are **not** satisfied by this slice. |
| Parent state (S2-D4 A) | Parent stays `waiting / execution_unavailable`; assignment, attempts, checkpoints and proposal are subordinate records; handoff writes never touch the parent row, its versions or the change feed. The owner-approved clarification is written into the owning contract. | `planning` remains unused until a slice adopts a real plan. |
| Limits (S2-D5) | Exact values in §2.2, required in the registration file and equal to a code constant, refused at start if absent or different. | Author-proposed fixture values, not production policy. D10 reservation and settlement are disclaimed (N3). |
| Schema coexistence | One ledger module accepts schema versions 1 and 2. The version is fixed in `store_meta` at creation; no in-place upgrade. | An existing Slice 1 store never gains handoff. |
| Worker placement | New package `deeptutor/workers/` (inert `__init__`, stdlib-only `handoff_wire.py`, `synthetic_planner/`), outside `deeptutor/services` so that importing it runs no service package initialiser. | The architecture check and audit hook show the worker *does not* reach storage or other sockets; only the optional unprivileged-user probe shows it *cannot*. |
| Harness | Extend `scripts/verify_responsibility_slice.py` with `handoff-*` phases rather than a sibling script, so the single owner of fresh-home creation, sanitised environments, process-tree kill and guarded deletion is reused, not copied. Existing phases are unchanged. | The kill cases are Linux evidence only; other hosts are recorded as not run. |

These bindings are reviewed together with the plan. A request to change one is a plan revision before implementation.

### Scope that works at the end of the slice

- An operator creates a fresh evaluation store with the marker and a registration file; the owner reports schema version 2 and starts the private listener. Without the file the store is version 1 and behaves exactly as reviewed.
- Each admission or scope revision creates one queued `synthetic_plan` assignment for that scope version in the same transaction. The parent stays `waiting / execution_unavailable`.
- A registered worker process completes `challenge`, `hello`, `discover`, `claim`, `renew`, progress `checkpoint`s and `propose_plan`; the proposal is recorded as `awaiting_result_validation` and never adopted.
- Duplicate or lost replies, an owner crash after commit, two claimers, a `SIGKILL`ed worker, a stale twin, owner restart, pause, cancel, revision, account loss, lease expiry and the attempt limit all resolve to the original outcome, a refusal or a recorded closure, as in design §4.7.
- The detail page shows a section labelled as a synthetic planning exercise whose plan is not adopted, with ownership (`active`, `expired`, `absent`, `unknown`), fence, worker, last contact, last checkpoint, observation time, attempts and the proposal, read at most every 2 s and tied to the parent cut it was read with.

### Outside this slice

From design §2, unchanged: no model, provider, tool, search, computer, browser, file, socket to anything but the owner, or external effect. No money or token reservation (N3). No effect dispatcher or approval (N4). No research or artifact publication (N5). No schedule or event admission (N6). No memory write (N7). No new channel (N9). No production activation, no migration of an existing store, no availability promise. No authority envelope, escalation or specialist selection. The parent is never moved to `running` or a terminal state. The plan proposal is not adopted and nothing executes it.

## 2. Global constraints and controlled evaluation profile

1. **Slice 1 preservation.** `models.py`, `lifecycle.py`, `stream.py`, `arbitration.py`, `deeptutor/api/contracts/responsibility_protocol.py`, `deeptutor/api/contracts/export.py`, `scripts/export_frontend_contracts.py`, `deeptutor/services/config/runtime_settings.py`, `deeptutor/api/run_server.py` and every existing test file except `tests/responsibility/conftest.py` (helper addition only), `tests/architecture/test_import_boundaries.py` (new fixtures only) and `tests/api/test_canonical_route_surface.py` (one added path, one added prohibition) are not modified. The profile id `evaluation-v1`, the marker shape, `_MARKER_FIELDS`, `_REQUIRED_LIMITS`, the marker fingerprint, `ResponsibilityProtocolDocument`, every existing response model, error envelope, state set, control, cursor, SSE frame, operation id, reason literal and the pinned turn-protocol hashes (`TURN_HASHES` in the runner) stay byte-identical. Every existing Slice 1 and companion test runs unchanged and passes.
2. **Store version.** A store created without the registration file is version 1 and stays version 1. A store is version 2 only if the registration file existed and validated when the store was first created. There is no upgrade, downgrade or migration path. §4.1 defines the selection mechanism.
3. **Registration is an operator act.** The application never creates, edits or deletes the registration file. The harness and tests create it before the owner starts, in the same way they create the marker.
4. **The worker receives no storage path.** It is launched with an empty working directory outside `data/`, with the sanitised OS key allowlist of the Slice 1 runner plus `PYTHONPATH` (repository root), `PYTHONUNBUFFERED=1`, `PYTHONDONTWRITEBYTECODE=1` and exactly three worker variables: `AVEN_WORKER_ID`, `AVEN_WORKER_SECRET` (64 lowercase hex characters) and `AVEN_LISTENER_PORT`. `DEEPTUTOR_HOME` is **not** passed to a worker. **PLAN DECISION.**
5. **Qualified storage.** All storage, owner, listener, process and browser cases require the Slice 1 qualified runtime (64-bit CPython, linked SQLite 3.51.3 or newer) and `--require-qualified-storage`; skips fail the runner. No version override or substitute driver.
6. **Hosts.** Kill cases (`SIGKILL`, process-group kill) are Linux evidence. On other hosts the `handoff-process` phase reports NOT RUN with its reason and exits non-zero; it never reports a pass. Windows/NTFS remains the only Slice 1-qualified host and is not re-qualified here.
7. **No reads of developer state.** As in Slice 1: fresh `DEEPTUTOR_HOME` set before imports, sanitised environment, no `.env`, `data/` or keys read.

### 2.1 Registration file

Path: `<DEEPTUTOR_HOME>/data/system/aven-handoff/registration.json`. The design says the file sits "beside the evaluation marker" and also that the secret lives "in a directory separate from the ledger"; this plan satisfies both by using a sibling directory of `data/system/aven` under the same `data/system` parent. **PLAN DECISION.**

Exact closed shape (unknown or missing keys refused; duplicate JSON keys and non-finite numbers refused; at most 64 KiB read, as for the marker):

| Key | Rule |
| --- | --- |
| `profile` | Literal `"evaluation-v1-handoff"` |
| `store_id`, `instance_id` | Equal to the marker's `store_id` and `instance_id` (binds the file to this evaluation instance) |
| `listener_port` | Integer 1024–65535 (**PLAN DECISION**: the port source) |
| `workers` | List of 1 to `registered_workers_max` objects `{worker_id, secret}`; `worker_id` matches `^w_[a-z0-9-]{1,32}$`; `secret` is 64 lowercase hex characters; ids and secrets each unique |
| `limits` | Object equal, by canonical JSON, to the code constant `_REQUIRED_HANDOFF_LIMITS` in `config.py` (§2.2) |

Digest: lowercase hex SHA-256 of the canonical JSON (sorted keys, compact separators, `allow_nan=False`) of the whole validated object. **PLAN DECISION** (mirrors the marker fingerprint method; any change of any field, including a secret, changes it).

Qualification (`config.qualify_handoff_registration(home)`): the directory and file must not be symlinks or reparse points, the file must be a regular file; on POSIX the directory mode must be `0700`, the file mode `0600`, both owned by the effective uid; on Windows no ACL check is made and the guide says so. Failure is `unsupported_storage_path`.

### 2.2 S2-D5 exact required limits

Carried from the design as the exact values to be approved with this plan. Key names are **PLAN DECISION**; values are the design's.

| Key in `limits` | Value | Meaning |
| --- | --- | --- |
| `attempts_per_assignment` | 3 | Attempts per assignment, every closure counted, including owner restart |
| `checkpoints_per_attempt` | 16 | Checkpoints per attempt, the proposal included |
| `checkpoint_bytes` | 16384 | Canonical payload bytes per progress checkpoint |
| `proposal_bytes` | 32768 | Canonical bytes of the plan proposal |
| `lease_ms` | 30000 | Lease duration, renewable |
| `registered_workers_max` | 2 | Workers listed in the registration file |
| `worker_commands_in_flight` | 1 | Worker commands queued or running at once (sweep and `hello` included) |
| `worker_transaction_ms` | 250 | VM-work budget of every worker transaction and sweep |
| `discovery_rows` | 8 | Handles per discovery result |
| `discovery_interval_ms` | 500 | Minimum interval between discovery calls per worker instance |
| `handoff_bytes` | 8388608 | Handoff payload bytes, separate counter; Slice 1 whole-file limits still apply |
| `sweep_interval_ms` | 5000 | Owner lease-expiry sweep interval |
| `handoff_read_interval_ms` | 2000 | Minimum interval between browser reads of the handoff view |

Derived bounds, introducing no new number: listener request body cap = `proposal_bytes + body_bytes` = 65536 bytes; worker job queue wait = marker `queue_wait_ms` (2000); listener graceful-shutdown bound = `queue_wait_ms`; startup closure transaction budget = marker `transaction_ms` (1000); handoff view assignment list bound = marker `history_max` (100); worker retry interval = `discovery_interval_ms`. **PLAN DECISION** for each derivation.

## 3. Domain contract

### 3.1 Values and identity

- All worker DTOs use `StrictModel` (extra fields forbidden, frozen, no non-finite numbers) and `protocol_version: "1.0"`. Every worker `command_id` is a canonical lowercase UUIDv4 (the browser change-event validator requires UUIDs, and receipt keys reuse the format).
- Worker command fingerprint (`handoff.worker_command_fingerprint`): SHA-256 of canonical JSON `{v:1, worker_id, operation, assignment_id, attempt_no, fence, seq, digest}` with absent fields as `null`; a checkpoint or proposal payload enters only through its `digest`. It **excludes** `command_id` (the key), instance id, owner incarnation, wire sequence and signature, so a new instance after an owner restart can look up or replay an original command. **PLAN DECISION** (answers the re-review's open question).
- Receipt key: `(worker_id, command_id)`; a worker command is not scoped to one account until it names an assignment (design §4.2).
- Assignment handle: the assignment's UUIDv4 `assignment_id`, unique store-wide. It encodes no account, workspace, parent or scope. **PLAN DECISION.**
- Scope digest: SHA-256 of canonical JSON `{scope_version, title, outcome, completion_criteria}` of the accepted scope.
- Checkpoint and proposal digest: SHA-256 of the canonical JSON payload bytes; the owner recomputes it and refuses a mismatch.
- Times: wall-clock UTC RFC3339 strings are stored for display only. Lease validity uses `time.monotonic()` in owner memory.

### 3.2 Cross-file interfaces and DTO fields

| Value / interface | Exact fields or contract |
| --- | --- |
| `HandoffLimits` (ledger.py, frozen dataclass like `LedgerLimits`) | The thirteen §2.2 keys as positive integers; constructed only from a validated registration. |
| `HandoffRegistration` (config.py) | `digest`, `store_id`, `instance_id`, `listener_port`, `worker_ids: tuple`, `limits: HandoffLimits`, `secrets: Mapping[worker_id, bytes]` excluded from `repr`, equality and logs. |
| `WorkerProof` (handoff_models.py, server-only) | `worker_id`, `instance_id`, `owner_incarnation`, `sequence`; built only by the listener after signature and sequence checks; never accepted from a body. |
| `CheckedWorker` (handoff_models.py, server-only) | `worker_id`, `instance_id`, `owner_incarnation`, `store instance_id`, `profile fingerprint`, `registration digest`; built by the owner under `G`; the ledger compares it to its own binding as `_check` does for `CheckedActor`. |
| `WorkerCommandEnvelope` | `protocol_version`, `command_id`, `command` discriminated by `operation`: `Claim{assignment_id}`, `Checkpoint{assignment_id, attempt_no, fence, seq, payload: JSON object, digest}`, `ProposePlan{assignment_id, attempt_no, fence, seq, plan: SyntheticPlan, digest}`, `Release{assignment_id, attempt_no, fence}`. |
| `RenewRequest` / `RenewResult` | `{protocol_version, assignment_id, attempt_no, fence}` / `{protocol_version, assignment_id, attempt_no, fence, lease_remaining_ms}`. |
| `ChallengeRequest` / `ChallengeResult` | `{protocol_version, worker_id}` / `{protocol_version, challenge}` (64 hex). |
| `HelloResult` | `{protocol_version, worker_id, instance_id, owner_incarnation, limits: WorkerLimits}`; `WorkerLimits` = `lease_ms, checkpoints_per_attempt, checkpoint_bytes, proposal_bytes, discovery_rows, discovery_interval_ms`. `hello` has an empty JSON object body `{protocol_version}`. |
| `DiscoverResult` | `{protocol_version, handles: tuple[UUID4, ...]}` (0 to `discovery_rows`). No other field. |
| `ResultRequest` | `{protocol_version, command_id}`. |
| `WorkerCommandResult` | `protocol_version, command_id, operation, outcome: applied\|rejected, reason, assignment_id\|null, attempt_no\|null, fence\|null, checkpoint_seq\|null, digest\|null, closure: {attempt_no, close_basis, fence}\|null, lease_ms\|null, released_scope: ReleasedScope\|null, prior_checkpoints: tuple[VerifiedCheckpoint, ...], duplicate: bool`. The stored receipt holds the disposition only; `released_scope` and `prior_checkpoints` are re-materialised at reply time from immutable rows, digests rechecked, and only while the claimed attempt is still open; `duplicate` is reply metadata and is stored as `false`. **PLAN DECISION** (keeps receipts small inside the handoff byte counter). |
| `ReleasedScope` / `VerifiedCheckpoint` | `{scope_version, title, outcome, completion_criteria, scope_digest}` / `{attempt_no, seq, kind: "progress", payload, digest}`. No account, workspace or parent id is released. |
| `WorkerTransportError` | `{protocol_version: "1.0", error: {code, message, outcome: not_applied\|unknown, command_id?}}`. |
| `SyntheticPlan` | `plan_version: 1`, `planner: "synthetic-deterministic-v1"`, `scope_version`, `scope_digest`, `not_adopted: true`, `fixture_limits: PlanFixtureLimits`, `tracks`: exactly four `SyntheticTrack` in order `research-1`, `research-2`, `synthesis`, `challenge`. |
| `SyntheticTrack` | `track_id`, `role: research\|synthesis\|challenge`, `objective` (1–500 chars), `expected_evidence` (1–4 strings of 1–300 chars), `fixture_limits: TrackFixtureLimits`. |
| `PlanFixtureLimits` / `TrackFixtureLimits` | U2 author-proposed values as data, each object carrying `author_proposed_not_policy: true`. Plan: `total_invocations: 60, tokens: 60000, active_execution_minutes: 30, retained_artifact_bytes: 20971520, completion_notifications_per_audience_and_version: 1`. Track: `replacements_max: 1, delegation_depth_max: 1`, and for the two research tracks `invocations_per_attempt: 10` (`null` for synthesis and challenge). The validator requires these exact values. |
| `PlanningHandoffView` (public) | `protocol_version, responsibility_id, parent: HandoffParentCut, handoff_version, observed_at, synthetic_exercise: true, plan_adopted: false, min_read_interval_ms, assignments: tuple[HandoffAssignment, ...]` (newest scope version first, at most `history_max`). `handoff_version` is the sum of the parent's assignment handoff versions, so it never decreases. **PLAN DECISION.** |
| `HandoffParentCut` | `state, blocker, record_version, scope_version, control_version, last_seq`, read in the same transaction as the assignments. |
| `HandoffAssignment` | `assignment_id, scope_version, kind: "synthetic_plan", status, blocked_reason\|null, attempt_count, attempt_limit, fence_version, handoff_version, ownership: active\|expired\|absent\|unknown, holder_worker_id\|null, last_contact_at\|null, last_checkpoint_at\|null, last_checkpoint_seq\|null, last_checkpoint_attempt\|null, attempts: tuple[HandoffAttempt, ...], proposal: HandoffProposal\|null`. |
| `HandoffAttempt` | `attempt_no, worker_id, status, close_basis\|null, effect_certainty: "not_dispatched", fence, opened_at, closed_at\|null, usage: {commands, renewals, discovery_calls, checkpoints, checkpoint_bytes}, checkpoints: tuple[{seq, kind, digest, bytes, committed_at}, ...]` (payloads are not exposed). |
| `HandoffProposal` | `attempt_no, seq, digest, recorded_at, adopted: false, plan: SyntheticPlan`. |
| Pure functions (handoff.py) | `worker_command_fingerprint(worker_id, envelope)`; `scope_digest(scope)`; `payload_digest(obj)`; `validate_plan(plan, scope_version, scope_digest)`; `assignment_after_control(status, blocked_reason, has_proposal, control, final_parent_state)`; `close(status_kind)` pairing table; `KINDS = {"synthetic_plan": owner_mediated=True}` with construction of an unmediated kind refused. No I/O. |
| `LeaseTable` (leases.py) | `grant(key, fence, holder, now)`, `renew(key, fence, now)` (refuses after expiry, never extends an expired lease), `expired(now) -> frozenset`, `drop(keys)`, `snapshot(now) -> Mapping[key, LeaseFact{expired, last_contact_mono, last_contact_wall}]`; the clock is injected; no wall-clock input. |
| Access port (access.py) | Existing `current(proof, *, write)` unchanged. New `current_account(account_id, workspace_id, *, write) -> AbstractContextManager` raising `AccessError("access_denied")` for a definite denial or `AccessError("native_source_unavailable" \| "workspace_unavailable")` for an unavailable read. `DEFINITE_DENIALS = {"access_denied"}`. |
| Owner worker port (owner.py) | `handoff_enabled: bool`; `handoff_binding() -> HandoffRegistration \| None`; `async worker_hello(worker_id) -> HelloResult`; `async worker_discover(proof) -> DiscoverResult`; `async worker_command(proof, envelope) -> WorkerCommandResult`; `async worker_renew(proof, request) -> RenewResult`; `async worker_result(proof, command_id) -> WorkerCommandResult` (errors always `unknown`); user port `async planning_handoff(actor_proof, responsibility_id, reviewed_context) -> PlanningHandoffView \| None`. |
| Ledger handoff methods (ledger.py, owner thread only) | `register_instance(worker, worker_id)`, `close_restart_attempts(incarnation)`, `sweep_expired(expired)`, `discover_candidates(limit)`, `assignment_identity(assignment_id)`, `worker_execute(worker, envelope, expired, account_denied, lease_view) -> WorkerOutcome`, `worker_renew_check(worker, request)`, `worker_result(worker_id, command_id)`, `planning_handoff(actor, responsibility_id, leases, read_only)`. `execute` additionally applies §3.4 in the same transaction for a version 2 store and returns the closed attempt keys in `ExecutionOutcome` (new optional field, default empty; no DTO change). |
| Listener (api) | `start_worker_listener(owner_port, binding) -> WorkerListener`; `WorkerListener.close()`; `WorkerListener.address`. Accepts any object with the owner worker port, so tests wrap it with fault points. |
| Worker (workers/synthetic_planner) | `guard.install(listener_port, allowed_roots)`; `client.Client(worker_id, secret, port)` with `challenge_hello()`, `discover()`, `claim()`, `renew()`, `checkpoint()`, `propose()`, `release()`, `result()`; `planner.plan_steps(scope, prior) -> iterator of steps`; `run.run(client, planner, hooks, once)`. |

### 3.3 Assignment and attempt transitions under worker commands

Attempt status and close-basis pairing (closed set, enforced by `handoff.py` and by table CHECKs):

| Attempt status | Close basis | Set by |
| --- | --- | --- |
| `open` | none | `claim` |
| `succeeded` | none | `propose_plan` pass |
| `failed` | `proposal_rejected` | `propose_plan` shape, digest, scope or size failure |
| `interrupted` | `worker_released` | `release` |
| `interrupted` | `lease_expired_fenced` | sweep or the next worker write touching the assignment |
| `interrupted` | `owner_restart` | startup closure |
| `interrupted` | `account_access_lost` | definite denial at `checkpoint`, `propose_plan` or `release` (**PLAN DECISION**: status for this basis) |
| `cancelled` | `owner_control` | applied pause, cancel or revision |

| Command | Preconditions checked in its one write transaction | Effect when applied | Refusal |
| --- | --- | --- | --- |
| `claim` | instance current; expired attempts of this assignment closed first; assignment `queued`; parent `waiting`, blocker `execution_unavailable`, current scope version equals the assignment's, planning intent `blocked`; account allowlisted and token-free check allowed; `attempt_count < attempts_per_assignment`; handoff bytes available | New attempt `attempt_count+1`, fence+1, pins parent record/scope/control versions, records instance, incarnation and discovery calls since the instance's previous claim or `hello`; assignment `active`; lease granted in memory after commit | Rejected receipt: `assignment_not_claimable` (not queued, including a concurrent claimer), `unknown_assignment`, `parent_not_eligible`, `attempt_limit_reached`, `account_access_lost` (no attempt created) |
| `checkpoint` | as below plus `seq` = next, count `< checkpoints_per_attempt`, payload `<= checkpoint_bytes`, digest matches | Append `progress` checkpoint; usage updated; last contact stored; handoff version+1 | Rejected receipt: `stale_fence`, `attempt_closed`, `lease_expired` (closure committed first), `scope_changed`, `control_changed`, `account_access_lost` (closure committed), `checkpoint_sequence_invalid`, `checkpoint_limit_reached`, `checkpoint_too_large`, `digest_mismatch` |
| `propose_plan` | as `checkpoint`, and proposal `<= proposal_bytes`, `validate_plan` passes for the assignment's scope | Append the single `plan_proposal` checkpoint; attempt `succeeded`; assignment `awaiting_result_validation`; parent unchanged | Shape/digest/scope/size failure: **no payload stored**, attempt `failed / proposal_rejected`, fence+1, assignment `queued` or `blocked(attempt_limit_reached)`; receipt `rejected` with reason `proposal_shape_invalid`, `proposal_digest_mismatch` or `proposal_too_large` and `closure` set (**PLAN DECISION**). Stale/expired/denied as `checkpoint` |
| `release` | caller's own open attempt, current fence | Attempt `interrupted / worker_released`, fence+1, assignment `queued` or `blocked(attempt_limit_reached)` | `stale_fence`, `attempt_closed` |
| `renew` | runs under `G` with a read transaction and the token-free check; **no ledger write** | In-memory lease deadline = now + `lease_ms`; renewal counted in memory and flushed into `renew_count` at the attempt's next write or closure (**PLAN DECISION**) | Not applied, no receipt: `stale_fence`, `attempt_closed`, `lease_expired` (never extended), `parent_not_eligible`, `account_access_lost` (lease left to lapse; the next write or sweep closes it) |
| `discover` | read transaction; candidates = `queued` assignments of `waiting / execution_unavailable` parents whose current scope version matches, account allowlisted; then the token-free check per distinct candidate account (definite or transient failure excludes that account from this result) (**PLAN DECISION**) | Handles only, at most `discovery_rows`; per-instance call counter in memory | `discovery_rate_limited` if within `discovery_interval_ms` of the instance's previous call |
| `hello` | valid challenge signature; worker registered | New `worker_instances` row for the current incarnation; every earlier live instance of the same worker retired in the same transaction (**PLAN DECISION**) | Not applied: `challenge_invalid`, `worker_credential_required` |
| `result` | read only | Original `WorkerCommandResult` for `(worker_id, command_id)` | Missing receipt: `original_unresolved`, outcome `unknown` |

Expiry closure (sweep or next write): attempt `interrupted / lease_expired_fenced`, fence+1, assignment `queued`, or `blocked(attempt_limit_reached)` at the limit. The account-loss closure requeues the assignment (subject to the limit) and discovery and claim refuse while the denial persists. **PLAN DECISION** (no new blocked reason).

### 3.4 Assignment status under user controls (version 2 store, same transaction as the control)

Every applied control first closes any open attempt of the parent (`cancelled / owner_control`, fence+1) and drops its in-memory lease after commit.

| Applied user operation | Current scope's assignment | Other effects |
| --- | --- | --- |
| Admit | Created `queued`, fence 0, `attempt_count` 0, handoff version 1, inserted after the blocked planning intent row | — |
| Pause | `queued`/`active` → `blocked(parent_not_eligible)`; `awaiting_result_validation` unchanged; `blocked(attempt_limit_reached)` unchanged | — |
| Resume into `waiting` | `blocked(parent_not_eligible)` → `queued` (earlier verified checkpoints are reused by the next attempt); `awaiting_result_validation` unchanged, never replanned; `blocked(attempt_limit_reached)` unchanged | — |
| Cancel | → `cancelled` (proposal, attempts and checkpoints retained) | — |
| Revise (any accepted form) | Old scope's assignment → `cancelled` | New assignment for the new scope version: `queued` if the parent ends `waiting`, `blocked(parent_not_eligible)` if it ends `paused` |
| Rejected or duplicate command | No handoff change | — |

A restart never resumes paused or cancelled work: startup closure only closes attempts; it never changes `blocked(parent_not_eligible)` or `cancelled`.

### 3.5 Recovery cases (design §4.7) mapped to mechanisms

| Case | Mechanism in this plan |
| --- | --- |
| Claim reply lost | Same `command_id` replays the receipt (`duplicate: true`); changed fields → `command_conflict`, not applied |
| Owner crash between commit and reply | Startup closure closes the attempt (`owner_restart`); worker `hello`s again and calls `result` with the original id; then claims anew with a new id |
| Two workers claim | The second claim's transaction sees `active` → `assignment_not_claimable`; a partial unique index also forbids two open attempts |
| Worker killed after a checkpoint | Lease lapses; sweep (≤ 5 s later) or the next claim closes it; attempt 2 receives the verified checkpoints |
| Killed worker's twin continues | `stale_fence` / `attempt_closed`, canonical state unchanged |
| Host sleeps longer than the lease | Same as expiry; no claim about clock behaviour across sleep |
| Owner restarts mid-attempt | Startup closure before the listener starts; old fence refused; queued work rediscovered from committed rows |
| Pause, cancel or revise mid-attempt | §3.4 in the control's transaction |
| Account disabled or removed mid-attempt | Next write: definite denial → closure `account_access_lost`; no new claim while denied |
| Attempt limit | `blocked(attempt_limit_reached)`, visible; no further claim |
| Evaluation window closes mid-attempt | Store read-only: worker writes and renewals refused `read_only`/`evaluation_expired`; no sweep or closure; view ownership `unknown` |
| Registration changed or missing | Owner refuses to start; a running owner refuses every operation after the per-operation re-read |
| Pause then resume after a proposal | Assignment stays `awaiting_result_validation`; nothing offered |
| Account read fails transiently | Command refused not applied before any transaction; attempt untouched |
| Owner unavailable | Worker retries the same command id with a new sequence every `discovery_interval_ms`; for lease-bound commands it stops after `lease_ms` and resolves by `result` after a new `hello` (**PLAN DECISION**) |

## 4. Physical ledger, owner and ordering design

### 4.1 Version selection and registration pinning in `ledger.py`

- `SQLiteLedger.open` gains a keyword `handoff: HandoffRegistration | None` (default `None`, so every Slice 1 call is unchanged). The expected schema version is `2` if `handoff` is supplied, else `1`.
- Fresh store: the anchor transaction inserts `store_meta` with `schema_version` set to the expected version (the `_META_SQL` text is unchanged). Promotion runs `_schema_statements(version)`, sets `PRAGMA user_version` to the version and, for version 2 only, inserts the `handoff_registration` and `handoff_usage` singleton rows in the same transaction.
- `_schema_statements(version)`: for version 1 it returns exactly today's list (the function body for version 1 is not edited); for version 2 it returns that list followed by `_handoff_statements()`. A new test pins the SHA-256 of the newline-joined version 1 statement list plus `_META_SQL`, captured from the unmodified file before any edit.
- `_read_meta` accepts `row[:4] == (1, v, store_id, instance_id)` with `v` equal to the expected version and `user_version == (v if initialized else 0)`. A version 1 store opened with a registration, or a version 2 store opened without one, fails `incompatible_store_identity_or_schema`. The store's version is what `store_meta` recorded at creation, not file presence at a later start.
- `_verify_schema` compares against `_schema_statements(self.schema_version)`. Its object pattern is widened from `CREATE (TABLE|TRIGGER)` to also accept `CREATE UNIQUE INDEX` (two partial unique indexes in version 2). Version 1 has no explicit index, so its comparison is unchanged. **PLAN DECISION.**
- After open, a version 2 store compares `handoff_registration.registration_digest` with `handoff.digest` (`handoff_registration_mismatch`), checks `listener_port`, `worker_ids_json` and `limits_json` equal the supplied binding, and runs `_verify_handoff()`: one assignment per parent scope version; at most one open attempt per assignment; `attempt_count` equals attempt rows; fence ≥ number of fence-incrementing events; checkpoint sequences contiguous; at most one proposal per assignment; usage counter equals recomputed bytes. Any failure is `incompatible_stored_context`.

Where the registration digest is stored and checked:

| Place | Rule |
| --- | --- |
| Store | `handoff_registration` singleton row written once at creation; immutable by trigger. |
| Owner lock binding | `owner.lock` byte 0 is the kernel lock byte; bytes 1–64 the marker fingerprint (unchanged); for a version 2 store bytes 65–128 the registration digest, written once when the marker is `fresh` and compared at every start. `_Lifetime.bind` now reads exactly 64 fingerprint bytes and then: no registration → requires end of file (so a version 1 lock with trailing bytes is still refused, as today's 65-byte read refuses it); registration → requires exactly the 64 digest bytes and end of file. A `pending` re-initialisation re-verifies the same digest. **PLAN DECISION.** |
| Per-operation re-read | `_current_operation` (user jobs) and the worker job path re-read the marker (unchanged) and the registration (`read_registration`); for a version 1 owner the file must be absent; for version 2 its digest must equal the started binding. Mismatch → `handoff_registration_mismatch`, not applied. |

### 4.2 Version 2 tables

Style follows version 1: every table `STRICT`; integers bounded by `_RANGE` (1..MAX_INTEGER) or `_NONNEGATIVE`; composite parent key `account_id, workspace_id, responsibility_id` (written `K` below); all identity columns `NOT NULL`; immutable rows protected by `BEFORE UPDATE`/`BEFORE DELETE` triggers raising `'immutable'`.

**`handoff_registration`** — `singleton INTEGER PRIMARY KEY CHECK(singleton=1)`, `registration_digest TEXT NOT NULL CHECK(length(registration_digest)=64)`, `worker_ids_json TEXT NOT NULL`, `limits_json TEXT NOT NULL`, `listener_port INTEGER NOT NULL CHECK(listener_port BETWEEN 1024 AND 65535)`, `recorded_at TEXT NOT NULL`. Triggers: `handoff_registration_no_update`, `handoff_registration_no_delete`. No secrets are stored.

**`handoff_usage`** — `singleton INTEGER PRIMARY KEY CHECK(singleton=1)`, `payload_bytes INTEGER NOT NULL CHECK(payload_bytes _NONNEGATIVE)`, `row_count INTEGER NOT NULL CHECK(row_count _NONNEGATIVE)`. Trigger `handoff_usage_monotonic`: refuse an update that lowers either value; `handoff_usage_no_delete`.

**`worker_instances`** — `instance_id TEXT NOT NULL PRIMARY KEY`, `worker_id TEXT NOT NULL CHECK(length(worker_id) BETWEEN 3 AND 34)`, `owner_incarnation TEXT NOT NULL`, `registered_at TEXT NOT NULL`, `retired INTEGER NOT NULL CHECK(retired IN (0,1))`. Triggers: `worker_instances_identity_immutable` (BEFORE UPDATE OF `instance_id, worker_id, owner_incarnation, registered_at`), `worker_instances_retire_only` (BEFORE UPDATE OF `retired` WHEN NOT (`OLD.retired=0 AND NEW.retired=1`)), `worker_instances_no_delete`.

**`planning_assignments`** — `K`, `scope_version INTEGER NOT NULL CHECK _RANGE`, `assignment_id TEXT NOT NULL`, `kind TEXT NOT NULL CHECK(kind='synthetic_plan')`, `owner_mediated INTEGER NOT NULL CHECK(owner_mediated=1)`, `status TEXT NOT NULL CHECK(status IN ('queued','active','awaiting_result_validation','blocked','cancelled'))`, `blocked_reason TEXT CHECK(blocked_reason IN ('parent_not_eligible','attempt_limit_reached'))`, `CHECK((status='blocked') = (blocked_reason IS NOT NULL))`, `fence INTEGER NOT NULL CHECK _NONNEGATIVE`, `attempt_count INTEGER NOT NULL CHECK _NONNEGATIVE`, `handoff_version INTEGER NOT NULL CHECK _RANGE`, `created_command_id TEXT NOT NULL`, `created_at TEXT NOT NULL`, `updated_at TEXT NOT NULL`. `PRIMARY KEY(K, scope_version, assignment_id)`, `UNIQUE(assignment_id)`, `UNIQUE(K, scope_version)`, `FOREIGN KEY(K, scope_version) REFERENCES planning_intents(K, scope_version)`. Triggers: `planning_assignments_identity_immutable` (BEFORE UPDATE OF `K, scope_version, assignment_id, kind, owner_mediated, created_command_id, created_at`); `planning_assignments_monotonic` (refuse lower `fence`, lower `attempt_count`, or `handoff_version` not greater than the old value); `planning_assignments_cancelled_final` (refuse any update when `OLD.status='cancelled'`); `planning_assignments_no_delete`.

**`planning_attempts`** — `K`, `scope_version`, `assignment_id TEXT NOT NULL`, `attempt_no INTEGER NOT NULL CHECK _RANGE`, `worker_id TEXT NOT NULL`, `instance_id TEXT NOT NULL`, `owner_incarnation TEXT NOT NULL`, `parent_record_version`, `parent_control_version` (each `INTEGER NOT NULL CHECK _RANGE`), `fence INTEGER NOT NULL CHECK _RANGE`, `status TEXT NOT NULL CHECK(status IN ('open','succeeded','failed','interrupted','cancelled'))`, `effect_certainty TEXT NOT NULL CHECK(effect_certainty='not_dispatched')`, `close_basis TEXT CHECK(close_basis IN ('worker_released','lease_expired_fenced','owner_restart','owner_control','proposal_rejected','account_access_lost'))`, `command_count`, `renew_count`, `discovery_calls`, `checkpoint_count`, `checkpoint_bytes` (each `INTEGER NOT NULL CHECK _NONNEGATIVE`), `opened_at TEXT NOT NULL`, `last_contact_at TEXT NOT NULL`, `closed_at TEXT`. CHECK pairing exactly the §3.3 table (open ⇔ no basis and no `closed_at`; succeeded ⇔ no basis with `closed_at`; failed ⇔ `proposal_rejected`; cancelled ⇔ `owner_control`; interrupted ⇔ one of the four interrupted bases). `PRIMARY KEY(K, scope_version, assignment_id, attempt_no)`, `FOREIGN KEY(K, scope_version, assignment_id) REFERENCES planning_assignments(K, scope_version, assignment_id)`, `FOREIGN KEY(instance_id) REFERENCES worker_instances(instance_id)`. Index `planning_attempts_one_open`: `CREATE UNIQUE INDEX … ON planning_attempts(assignment_id) WHERE status='open'`. Triggers: `planning_attempts_pins_immutable` (BEFORE UPDATE OF every key, `worker_id, instance_id, owner_incarnation, parent_record_version, parent_control_version, fence, effect_certainty, opened_at`); `planning_attempts_closed_final` (refuse any update when `OLD.status<>'open'`); `planning_attempts_counters_monotonic`; `planning_attempts_no_delete`.

**`planning_checkpoints`** — `K`, `scope_version`, `assignment_id`, `attempt_no`, `seq INTEGER NOT NULL CHECK _RANGE`, `kind TEXT NOT NULL CHECK(kind IN ('progress','plan_proposal'))`, `payload_json TEXT NOT NULL`, `payload_bytes INTEGER NOT NULL CHECK _RANGE`, `digest TEXT NOT NULL CHECK(length(digest)=64)`, `command_id TEXT NOT NULL`, `committed_at TEXT NOT NULL`. `PRIMARY KEY(K, scope_version, assignment_id, attempt_no, seq)`, `FOREIGN KEY(K, scope_version, assignment_id, attempt_no) REFERENCES planning_attempts(...)`. Index `planning_checkpoints_one_proposal`: `CREATE UNIQUE INDEX … ON planning_checkpoints(assignment_id) WHERE kind='plan_proposal'`. Triggers `planning_checkpoints_no_update`, `planning_checkpoints_no_delete`.

**`worker_receipts`** — `worker_id TEXT NOT NULL`, `command_id TEXT NOT NULL`, `instance_id TEXT NOT NULL`, `owner_incarnation TEXT NOT NULL`, `operation TEXT NOT NULL CHECK(operation IN ('claim','checkpoint','propose_plan','release'))`, `fingerprint TEXT NOT NULL CHECK(length(fingerprint)=64)`, `disposition TEXT NOT NULL CHECK(disposition IN ('applied','rejected'))`, `reason TEXT NOT NULL`, optional `account_id, workspace_id, responsibility_id TEXT`, `scope_version INTEGER CHECK _RANGE`, `assignment_id TEXT`, `attempt_no INTEGER CHECK _RANGE`, `result_json TEXT NOT NULL`, `committed_at TEXT NOT NULL`. `PRIMARY KEY(worker_id, command_id)`, `FOREIGN KEY(instance_id) REFERENCES worker_instances(instance_id)`, `FOREIGN KEY(K, scope_version, assignment_id) REFERENCES planning_assignments(...)` (not enforced while any column is null, e.g. a refused claim on an unknown handle). Triggers `worker_receipts_no_update`, `worker_receipts_no_delete`.

Handoff rows never update `responsibilities`, `scope_heads`, `changes`, `planning_intents` or `command_dispositions`; a test compares those tables before and after every worker command.

### 4.3 Handoff byte counter and capacity

`handoff_usage.payload_bytes` grows by the UTF-8 length of `planning_checkpoints.payload_json` and `worker_receipts.result_json` for every inserted row; `row_count` grows by one per inserted row in any of the five handoff record tables. Before every worker write the ledger refuses with `handoff_capacity_exhausted` (not applied, no receipt) if `payload_bytes + bytes of this write > handoff_bytes`, and also runs the Slice 1 file, WAL and free-space checks (`capacity_exhausted`). Owner-originated writes (assignment creation in controls, control closures, sweep, startup closure) are counted but never refused by this counter, so worker activity cannot block a control. **PLAN DECISION.**

### 4.4 Transaction order for worker commands

Each worker command follows design §4.3: the listener verifies signature and sequence; the owner admits one worker job; on the owner thread, under `G`: (1) re-read marker and registration; (2) if the command names an assignment, a bounded read transaction returns only its immutable identity `(K, scope_version)`, so the native check can run before the canonical transaction as Slice 1 requires (**PLAN DECISION**: one identity pre-read; the decision is still one write transaction); (3) allowlist and `current_account` check inside `user_context`/`data_activity`/`workspace_context`, where an unavailable read refuses not applied with nothing written; (4) one `BEGIN IMMEDIATE` transaction with the `worker_transaction_ms` progress deadline: look up `(worker_id, command_id)` first and return the original or `command_conflict`; close expired attempts of this assignment passed in by the owner; apply a definite denial as a closure; check current facts; commit everything, including a rejected receipt; (5) WAL checkpoint; (6) update the in-memory lease table from the committed outcome; (7) reply. Errors after a possible commit are `unknown`.

### 4.5 Owner integration

- **Start.** `_open` adds, after `read_profile`: `read_registration(directory, profile)` (absent → `None`); `_Lifetime.bind(profile, registration)`; `SQLiteLedger.open(..., handoff=registration)`. For version 2 and a writable store it then runs `close_restart_attempts(incarnation)` as one write transaction (budget `transaction_ms`) inside the same `G` operation, before `_started` resolves. Only after that is `handoff_ready` set. In inspection or after write expiry the closure is skipped; open attempts stay open and are reported `unknown`.
- **Worker jobs.** A separate counter `_worker_pending` capped at `worker_commands_in_flight` (1); excess is `worker_busy`, not applied. Worker jobs do not count against `queue_total`, `queue_reserved` or `queue_per_uid`, so Slice 1 user capacity is unchanged (**PLAN DECISION**). They share the one FIFO, so a control waits behind at most one worker job of at most 250 ms plus its checkpoint.
- **Sweep.** For a writable version 2 owner the loop waits with `queue.get(timeout=…)` until the next sweep time; every `sweep_interval_ms`, if no worker job is pending, it runs `sweep_expired(leases.expired(now))` as a worker-budget job under `G`. No sweep in read-only modes.
- **Leases.** `LeaseTable` in owner memory, keyed by `(assignment_id, attempt_no)`, granted after a committed claim, renewed by `renew`, dropped after any committed closure (including control closures returned by `execute`). Nothing about leases is persisted; restart closes every open attempt.
- **Handoff view.** `planning_handoff` is a normal (non-reserved) user job: same `ActorProof`, allowlist, `access.current` and reviewed-context checks as `detail`; it passes `leases.snapshot(now)` and `read_only` into one read transaction. Ownership: `unknown` if the attempt is open and the store is read-only or no lease exists; `expired` if open and the lease has lapsed; `active` if open and current; `absent` otherwise. Last contact is the later of the stored `last_contact_at` and the in-memory renewal time. **PLAN DECISION.** Reads never write.
- **Token-free recheck** (`NativeResponsibilityAccess.current_account` in `app/container.py`): reads `identity.read_current_native_record(account_id)`; definite denial if absent, disabled, preset `learner`, or `grants.load_grant(...)["learning_policy"]` is not `None`; builds the detached user from that record and `scope_for_user`; enters `user_context`, `data_activity()`, `workspace_context(workspace_id)`; requires `assert_no_pending_recovery(reject_unreadable=True)` and, for writes, a non-archived workspace that belongs to that account (otherwise `access_denied`). Storage or workspace service errors map to `native_source_unavailable` / `workspace_unavailable` exactly as `current` maps them. No JWT is read: an expired browser session does not stop planning; a disabled or removed account does.

## 5. Exact HTTP contracts

### 5.1 Public addition

| Method / path | Request | Response |
| --- | --- | --- |
| GET `/api/responsibilities/v1/responsibilities/{id}/planning-handoff` | Same auth, workspace selector and optional `X-Responsibility-Context` header as detail; `id` UUIDv4; no query | 200 `PlanningHandoffView`. 404 `not_found` for an unknown or cross-scope id (no existence disclosure). 404 `handoff_unsupported` (outcome `not_applied`) for a version 1 store (**PLAN DECISION**: status 404). 401/403/503 exactly as detail. |

- Operation id `responsibility_v1_planning_handoff_get`, added to the router's reviewed-context set. `_STATUS` gains `handoff_unsupported: 404`; `_UNAVAILABLE` gains `handoff_registration_mismatch`, `handoff_capacity_exhausted`, `handoff_listener_port_unavailable`. No existing entry changes.
- Export: the route's `response_model=PlanningHandoffView` puts the new path and its component schemas into OpenAPI. `ResponsibilityProtocolDocument`, `export.py` and `scripts/export_frontend_contracts.py` are not modified. `python scripts/export_frontend_contracts.py` then `npm --prefix web run contracts:generate` regenerate `openapi.json` and `api.ts`; a compatibility test proves every pre-existing path, component schema and the protocol document are byte-identical to the committed baseline, and the runner's turn-protocol hashes are unchanged.
- Older clients never call the new route and receive byte-compatible existing responses.

### 5.2 Private listener

- **Bind rule:** host literal `127.0.0.1` (IPv4 only, never `localhost`, `0.0.0.0` or `::1`), port `listener_port` from the registration; after start the listener checks the bound socket address equals `('127.0.0.1', listener_port)` or stops. Bind failure raises `handoff_listener_port_unavailable`; the lifespan then closes the container (owner and lock) and startup fails closed (**PLAN DECISION**: the whole application does not start for a version 2 store whose listener cannot bind).
- **Lifecycle:** started in `deeptutor/api/main.py` lifespan after `application_container.start()` only if `owner.handoff_enabled`; shutdown order is listener, then `streams.close()`, then `owner.close()`; the startup-failure path closes the listener before `application_container.close()`. Graceful shutdown waits at most `queue_wait_ms`.
- **Paths and methods:** `POST` only, JSON bodies only, no query strings, prefix `/aven-handoff/v1/`: `challenge`, `hello`, `discover`, `claim`, `renew`, `checkpoint`, `propose-plan`, `release`, `result`. Any other method or path: 404, unsigned.
- **Credential separation:** any request with an `Authorization` or `Cookie` header is refused 401 `worker_credential_required` (**PLAN DECISION**). The public application mounts no listener path; user routes ignore `X-Aven-*` headers and still require a native token.
- **Request headers:** `X-Aven-Worker`, `X-Aven-Instance` (`-` for `hello`), `X-Aven-Incarnation` (`-` for `hello`), `X-Aven-Sequence` (decimal, no leading zeros, 0..MAX_INTEGER), `X-Aven-Challenge` (`hello` only), `X-Aven-Signature` (64 lowercase hex). `challenge` is the only unsigned request.
- **Signed request string:** UTF-8 lines joined by `\n`, no trailing newline: `aven-handoff-request-v1`, method, path, worker id, instance id or `-`, owner incarnation or `-`, sequence, challenge or `-`, lowercase hex SHA-256 of the exact body bytes. Signature = HMAC-SHA-256(secret bytes from hex, string); verification by `hmac.compare_digest`.
- **Signed response string:** `aven-handoff-response-v1`, worker id, instance id or `-` (for a successful `hello` the new instance id), echoed sequence, HTTP status, SHA-256 hex of the exact response body, the request's signature (or `-` for `challenge`). Sent as `X-Aven-Signature`. Every response to a request naming a registered worker is signed, errors included; responses to an unknown worker id or malformed headers are unsigned 401, which the worker treats as an impostor.
- **Challenge:** `challenge` returns 32 random bytes as hex; one outstanding challenge per registered worker id, replaced by a newer request, consumed by the first `hello` that presents it, held only in listener memory (**PLAN DECISION**). `hello` signs over it with sequence `0`.
- **Sequence rule:** per instance, the listener keeps the last accepted sequence (0 after `hello`); a request is dispatched only if its sequence is strictly greater, and the new value is recorded before dispatch, so a retry of the same command uses the same `command_id` with a new sequence.
- **Instance and incarnation:** the owner refuses an instance that is unknown, retired, or of another incarnation (`stale_instance`, `stale_incarnation`), before any transaction, writing nothing.
- **Body limit:** reads at most `proposal_bytes + body_bytes` plus one byte from the stream, rejects duplicate keys and non-finite constants, then strict model validation (`invalid_request`).

Error codes (body `WorkerTransportError` unless a receipt exists):

| Code | HTTP | Outcome | Receipt written |
| --- | --- | --- | --- |
| `worker_credential_required`, `challenge_invalid` | 401 | not_applied | no |
| `sequence_replayed`, `stale_instance`, `stale_incarnation` | 409 | not_applied | no |
| `command_conflict` (same id, different fingerprint) | 409 | not_applied | no (original stands) |
| `invalid_request` | 422 | not_applied | no |
| `discovery_rate_limited` | 429 | not_applied | no |
| `worker_busy`, `handoff_starting`, `queue_expired`, `read_only`, `evaluation_expired`, `inspection_expired`, `handoff_capacity_exhausted`, `capacity_exhausted`, `native_source_unavailable`, `workspace_unavailable`, `handoff_registration_mismatch`, `profile_binding_mismatch`, `transaction_deadline`, `storage_unavailable`, `owner_closed` | 503 | not_applied | no |
| `control_busy` | 503 | not_applied, or unknown if a write may have applied | no |
| `operation_unfinished`, `storage_outcome_unknown`, `original_unresolved` | 503 | unknown | unknown |
| Renew refusals (`stale_fence`, `attempt_closed`, `lease_expired`, `parent_not_eligible`, `account_access_lost`) | 409 | not_applied | no |
| Domain rejections of `claim`, `checkpoint`, `propose_plan`, `release` (§3.3) | 409 with `WorkerCommandResult{outcome: "rejected"}` | committed | **yes** |
| Applied `claim`, `checkpoint`, `propose_plan`, `release` | 200 `WorkerCommandResult` | committed | **yes** |

Receipt-writing commands: `claim`, `checkpoint`, `propose_plan`, `release`. `challenge`, `hello`, `discover`, `renew` and `result` write no receipt (`hello` writes only its instance row). **PLAN DECISION.**

## 6. Browser behaviour

- `api.ts` gains `readPlanningHandoff(owner, id, signal)` using the existing `get` helper: scoped URL, `credentials: 'include'`, `cache: 'no-store'`, reviewed-context header. 404 `handoff_unsupported` → `{kind: 'unsupported'}`; 404 `not_found`, 401, 403 → `{kind: 'denied'}`; other failures → `ReadFailure`.
- `handoffModel.ts` validates every field with the existing exact-key style (`object`, `one`, `list`, `text`): literal `synthetic_exercise: true`, `plan_adopted: false`, `adopted: false`, `effect_certainty: 'not_dispatched'`, closed status/basis/ownership sets, the four-track plan shape and the U2 values. `acceptView(previous, next, known)` returns the view to show: reject if `responsibility_id` differs; reject if `next.parent.last_seq < known.last_seq` or `next.parent.record_version < known.record_version` (older than the parent the page already holds from the feed); with the same parent cut, reject if `next.handoff_version < previous.handoff_version`; accept a view whose parent cut is newer than `known` and flag `parentAhead`.
- `useHandoff(owner, selected)` polls only while the detail page shows that responsibility: the interval is `max(2000, view.min_read_interval_ms)` and never shorter (**PLAN DECISION**: the floor is enforced in the browser; the server does not rate-limit this read). When the feed advances the selected parent's `last_seq`, the next read is scheduled at the earliest moment the floor allows. A generation counter discards replies after a principal, workspace or selection change or unmount. `unsupported`, `denied` or a protocol-invalid reply hides the section and stops polling (no retry storm); a network or 5xx failure keeps the last view marked stale with its observation time and keeps polling at the floor.
- `PlanningHandoffSection.tsx` uses existing shared components (StatusChip, InlineAlert, Skeleton) and renders: a heading and the notice that this is a synthetic planning exercise whose plan is not adopted or executed and that the responsibility's state above is unchanged; per assignment its status, ownership chip, fence version, holder, last contact, last checkpoint, observation time, attempts with status, close basis, effect certainty and usage, and the proposal read-only as "Proposal recorded, not adopted" with the four tracks and their fixture limits labelled as author-proposed fixture values. It renders no control and never derives parent state from the view.
- `ResponsibilitiesPage.tsx` mounts the section under the selected detail only. Existing rendering, controls, history, stream and pending logic are not changed. The four existing responsibility web suites must pass unmodified; if one would need an edit, implementation stops for an inventory amendment.
- Locale keys, identical in EN/ZH/DE/PL/FR/UK, all under the existing `responsibilities` object: `handoffTitle`, `handoffSyntheticNotice`, `handoffNotAdopted`, `handoffParentUnchanged`, `handoffLoading`, `handoffStale`, `handoffObservedAt`, `handoffParentAhead`, `handoffEmpty`, `handoffAssignment`, `handoffStatusQueued`, `handoffStatusActive`, `handoffStatusAwaitingValidation`, `handoffStatusBlocked`, `handoffStatusCancelled`, `handoffBlockedParentNotEligible`, `handoffBlockedAttemptLimit`, `handoffOwnershipActive`, `handoffOwnershipExpired`, `handoffOwnershipAbsent`, `handoffOwnershipUnknown`, `handoffFence`, `handoffHolder`, `handoffLastContact`, `handoffLastCheckpoint`, `handoffNoCheckpoint`, `handoffAttempts`, `handoffAttemptLabel`, `handoffAttemptOpen`, `handoffAttemptSucceeded`, `handoffAttemptFailed`, `handoffAttemptInterrupted`, `handoffAttemptCancelled`, `handoffBasisWorkerReleased`, `handoffBasisLeaseExpiredFenced`, `handoffBasisOwnerRestart`, `handoffBasisOwnerControl`, `handoffBasisProposalRejected`, `handoffBasisAccountAccessLost`, `handoffEffectNotDispatched`, `handoffUsage`, `handoffProposal`, `handoffProposalRecorded`, `handoffNoProposal`, `handoffTrackResearch`, `handoffTrackSynthesis`, `handoffTrackChallenge`, `handoffExpectedEvidence`, `handoffFixtureLimits`, `handoffFixtureLimitsNote` (50 keys). All six languages are translated; no partial fallback.

## 7. Unified file inventory

The table below is generated from `slice_02_file_inventory.json` and is the **only implementation file list**: 79 paths, 34 creates, 45 modifications, 0 deletions. Every `modify` path was checked to exist and every `create` path to be absent at commit `79aaf04`. IDs start at `G001` to avoid Slice 1's `F` ids. Generated contracts change only through their generators.

| ID | Action | Exact repository path | Task | What changes and why |
| --- | --- | --- | --- | --- |
| G001 | create | `deeptutor/services/responsibility/handoff_models.py` | T1 | Strict handoff DTOs: worker commands/results, registration limits, handoff view, synthetic plan shape, server-only CheckedWorker; no existing model changes |
| G002 | create | `deeptutor/services/responsibility/handoff.py` | T1 | Pure handoff decisions: worker command fingerprints, control-to-assignment status table, status/close-basis pairing, plan/digest validation, kind rule |
| G003 | create | `deeptutor/services/responsibility/leases.py` | T1 | In-memory monotonic lease table with injectable clock; never extends an expired lease; no I/O |
| G004 | create | `deeptutor/workers/__init__.py` | T1 | Inert separately-run worker namespace; imports nothing |
| G005 | create | `deeptutor/workers/handoff_wire.py` | T1 | Stdlib-only signed-string, HMAC-SHA-256 sign/verify, body hash and strict JSON shared by listener and worker |
| G006 | modify | `scripts/check_architecture.py` | T1 | Worker stdlib allowlist, no deeptutor import outside deeptutor.workers, wire/planner import direction, responsibility cannot import workers |
| G007 | modify | `.importlinter` | T1 | New forbidden contract: deeptutor.workers imports no other deeptutor package |
| G008 | modify | `tests/architecture/test_import_boundaries.py` | T1 | Fixtures proving each new worker boundary rule rejects and the allowed edges pass |
| G009 | create | `tests/responsibility/test_handoff_domain.py` | T1 | Pure handoff models, fingerprints, status tables, plan validator and lease clock tests |
| G010 | create | `tests/responsibility/test_handoff_wire.py` | T1 | Exact signed strings, response binding, challenge use, constant-time verify, strict JSON |
| G011 | modify | `deeptutor/services/responsibility/ledger.py` | T2 | Schema version 1 or 2 fixed at creation; v1 DDL byte-identical; v2 handoff tables, registration digest, worker transactions, control coupling and handoff view read |
| G012 | create | `tests/responsibility/test_handoff_ledger.py` | T2 | v1 preservation, v2 schema/immutability, claim/checkpoint/proposal/release/expiry/restart/control bundles and fault cuts |
| G013 | modify | `deeptutor/services/responsibility/config.py` | T3 | Read and qualify the handoff registration file; exact required handoff limits; canonical registration digest |
| G014 | modify | `deeptutor/services/responsibility/owner.py` | T3 | Registration binding in owner.lock, per-operation re-read, startup closure, worker job budget, leases, 5 s sweep, worker and handoff-view ports |
| G015 | modify | `deeptutor/services/responsibility/access.py` | T3 | Add token-free current_account port method and its definite-denial versus unavailable error classes |
| G016 | modify | `deeptutor/app/container.py` | T3 | Implement NativeResponsibilityAccess.current_account with every Slice 1 predicate except the browser token |
| G017 | modify | `tests/responsibility/conftest.py` | T3 | Registration fixture helpers beside the unchanged evaluation marker helper |
| G018 | create | `tests/responsibility/test_handoff_registration.py` | T3 | Registration shape, exact limits, store binding, path/permission qualification and digest tests |
| G019 | create | `tests/responsibility/test_handoff_owner.py` | T3 | Lock binding, start refusal, startup closure, worker budget, sweep, renew, rate limit and control-latency tests |
| G020 | create | `tests/responsibility/test_handoff_access.py` | T3 | Token-free recheck predicate set, expired-session difference, denial versus transient failure |
| G021 | create | `deeptutor/api/responsibility_worker_listener.py` | T4 | Private 127.0.0.1 listener: signature, challenge and sequence checks, worker command routing to owner port, signed replies |
| G022 | modify | `deeptutor/api/routers/responsibilities.py` | T4 | Additive GET planning-handoff route, reviewed-context header, handoff error codes; existing routes unchanged |
| G023 | modify | `deeptutor/api/main.py` | T4 | Start listener after container start only for a version 2 store; close it before streams and owner |
| G024 | modify | `web/contracts/schema/openapi.json` | T4 | Generated: one new path and new handoff component schemas only; never hand edited |
| G025 | modify | `web/contracts/generated/api.ts` | T4 | Generated: new handoff types and operation only; never hand edited |
| G026 | modify | `tests/api/test_canonical_route_surface.py` | T4 | Require the new public path and forbid any worker-listener path on the public app |
| G027 | create | `tests/responsibility/test_handoff_listener.py` | T4 | Bind rule, start/stop order, port conflict, credential separation, replay, challenge, body limits and lost replies |
| G028 | create | `tests/responsibility/test_handoff_http.py` | T4 | Handoff view contract, v1 unsupported, cross-user denial, expired/unknown ownership without writes |
| G029 | create | `tests/responsibility/test_handoff_compat.py` | T4 | Old-client byte compatibility on a v2 store and unchanged existing OpenAPI/turn artefacts |
| G030 | create | `deeptutor/workers/synthetic_planner/__init__.py` | T5 | Inert worker package |
| G031 | create | `deeptutor/workers/synthetic_planner/__main__.py` | T5 | Entry point: install guard first, read sanitised environment, run loop |
| G032 | create | `deeptutor/workers/synthetic_planner/guard.py` | T5 | Audit hook terminating on SQLite, non-allowlisted file open, foreign socket or process spawn |
| G033 | create | `deeptutor/workers/synthetic_planner/client.py` | T5 | Signing http.client loopback client with response verification and same-id retry |
| G034 | create | `deeptutor/workers/synthetic_planner/planner.py` | T5 | Deterministic four-track synthetic planner with checkpoint continuation |
| G035 | create | `deeptutor/workers/synthetic_planner/run.py` | T5 | Bounded hello/discover/claim/renew/checkpoint/propose loop with injectable test hooks |
| G036 | create | `tests/responsibility/test_planner_worker.py` | T5 | Planner determinism and resume, client signing, guard termination subprocess tests, run-loop bounds |
| G037 | create | `web/features/responsibilities/handoffModel.ts` | T6 | Runtime validators for the handoff view and parent-cut/handoff-version acceptance rules |
| G038 | create | `web/features/responsibilities/useHandoff.ts` | T6 | Polling hook with 2 s floor, parent-version check, feed-advance re-read and principal fencing |
| G039 | create | `web/features/responsibilities/PlanningHandoffSection.tsx` | T6 | Labelled synthetic-exercise section: ownership, fence, freshness, attempts, checkpoints, proposal not adopted |
| G040 | modify | `web/features/responsibilities/api.ts` | T6 | Add readPlanningHandoff with scoped URL, credentials and reviewed-context header |
| G041 | modify | `web/features/responsibilities/ResponsibilitiesPage.tsx` | T6 | Mount the handoff section in the selected detail only; parent rendering unchanged |
| G042 | modify | `web/locales/en/app.json` | T6 | Handoff section keys |
| G043 | modify | `web/locales/zh/app.json` | T6 | Translate identical handoff keys |
| G044 | modify | `web/locales/de/app.json` | T6 | Translate identical handoff keys |
| G045 | modify | `web/locales/pl/app.json` | T6 | Translate identical handoff keys |
| G046 | modify | `web/locales/fr/app.json` | T6 | Translate identical handoff keys |
| G047 | modify | `web/locales/uk/app.json` | T6 | Translate identical handoff keys |
| G048 | create | `web/tests/fixtures/planning-handoff.ts` | T6 | Typed deterministic handoff view fixtures |
| G049 | create | `web/tests/planning-handoff-model.test.ts` | T6 | Validator, parent-cut and handoff-version acceptance tests |
| G050 | create | `web/tests/planning-handoff-api.spec.ts` | T6 | Transport scope, headers and error classification tests |
| G051 | create | `web/tests/planning-handoff-section.spec.tsx` | T6 | Rendered section, polling floor, stale-view discard and cleanup tests |
| G052 | modify | `tests/responsibility/evaluation_app.py` | T7 | Handoff bootstrap (registration, listener port), listener in controlled lifespan, file-armed owner fault points |
| G053 | create | `tests/responsibility/handoff_worker_fixture.py` | T7 | Test-owned worker launcher: installs the real guard, then runs the real loop with hold/twin hooks |
| G054 | create | `tests/responsibility/test_handoff_process.py` | T7 | Real-process recovery: owner crash after commit, two claimers, SIGKILL worker, orphan child, restart closure, latency |
| G055 | modify | `scripts/verify_responsibility_slice.py` | T7 | Phases handoff-model/storage/http/process/browser, worker launching, unprivileged probe, Slice 2 inventory web creates; existing phases unchanged |
| G056 | modify | `web/playwright.config.ts` | T8 | handoff-desktop (Desktop Chrome) and handoff-mobile (Pixel 7) projects; exclude the audit from ui-audit |
| G057 | create | `web/tests/e2e/planning-handoff.audit.ts` | T8 | Real backend, listener and workers: ownership, freshness and proposal through kill and replacement |
| G058 | modify | `spec/backend/services/responsibility.md` | T9 | Own three new modules, schema v2, S2-D3 kind rule and S2-D4 clarification |
| G059 | modify | `spec/backend/api-responsibilities.md` | T9 | Own the handoff read, its errors and the private listener contract |
| G060 | create | `spec/backend/core-workers.md` | T9 | Owning contract for deeptutor/workers: wire, synthetic planner, guard and import boundary |
| G061 | modify | `spec/backend/core-platform-index.md` | T9 | Register the workers contract |
| G062 | modify | `spec/backend/api-main.md` | T9 | Listener start/close order in lifespan |
| G063 | modify | `spec/backend/core-app.md` | T9 | Container token-free access implementation |
| G064 | modify | `spec/backend/api-contracts.md` | T9 | New exported handoff schemas; protocol document and turn artefacts unchanged |
| G065 | modify | `spec/backend/api-index.md` | T9 | Register listener module and new route |
| G066 | modify | `spec/backend/services/index-c.md` | T9 | Register the three new responsibility modules |
| G067 | modify | `spec/web/features-responsibilities.md` | T9 | Own handoff section, model, hook and polling rule |
| G068 | modify | `spec/web/contracts.md` | T9 | Generated handoff DTO ownership |
| G069 | modify | `spec/web/i18n-locales.md` | T9 | Handoff keys in all six locales |
| G070 | modify | `spec/web/tests.md` | T9 | Handoff node, render and browser test boundaries |
| G071 | modify | `spec/web/tooling.md` | T9 | Handoff Playwright projects and runner phases |
| G072 | modify | `spec/tests/backend-tests.md` | T9 | Handoff backend suites, process tests and qualified-storage gate |
| G073 | modify | `spec/FILE_MANIFEST.md` | T9 | Register core-workers contract and Slice 2 evidence |
| G074 | modify | `spec/README.md` | T9 | Navigation to Slice 2 contracts without rewriting history |
| G075 | modify | `docs-for-user/responsibility-lifecycle-evaluation.md` | T9 | Operator registration file, worker launch, listener and handoff phases |
| G076 | modify | `spec/egm/persistent-personal-agent/acceptance_plan.md` | T9 | Dated Slice 2 delta: exercised assertions and retained obligations |
| G077 | modify | `spec/egm/persistent-personal-agent/requirements_traceability.md` | T9 | Dated Slice 2 delta: partial subordinate-record coverage only |
| G078 | modify | `spec/egm/persistent-personal-agent/workflow_state.md` | T9 | Record actual Slice 2 implementation and review state |
| G079 | create | `spec/egm/persistent-personal-agent/implementation/slice_02_results.md` | T9 | Actual commands, host, results, not-run cases and unclaimed scope |
## 8. Task sequence and exact verification expectations

Nine tasks, each with one implementation owner and its own files, reviewable alone. Within each task: write the named failing tests, run them under the isolated harness, implement only the listed files, rerun and inspect. No automatic commits. Fixture ids in brackets cite the [N1 catalogue](../research/2026-11-15/failure-fixture-catalogue.md). Dependencies: T1 → T2 → T3 → T4; T5 needs T1 (wire) and is integration-tested in T7; T6 needs T4's generated types; T7 needs T3–T6; T8 needs T6–T7; T9 last.

### T1 — Handoff domain values, pure decisions, wire and boundaries

**Files:** every T1 row. **Consumes:** design revision 3, owner selections, Slice 1 `models.py` types (imported, not changed). **Produces:** `handoff_models` DTOs, `handoff.worker_command_fingerprint`, `scope_digest`, `payload_digest`, `validate_plan`, `assignment_after_control`, the close-basis pairing table and `KINDS`; `LeaseTable`; `handoff_wire.request_string`, `response_string`, `sign`, `verify`, `body_digest`, `strict_json`; new architecture and import-linter rules.

- [ ] Write `test_handoff_models_reject_extra_fields_nonfinite_and_non_uuid4_command_ids`, `test_worker_command_fingerprint_excludes_instance_incarnation_sequence_and_signature` [FX-LCR-01, FX-LCR-03], `test_worker_command_fingerprint_changes_with_assignment_attempt_fence_seq_or_digest` [FX-LCR-02, FX-DUP-01].
- [ ] Write `test_attempt_status_close_basis_pairs_are_the_closed_set`, `test_assignment_after_control_matches_design_table` [FX-REV-01, FX-REV-03, FX-CPR-03, FX-MNT-04], `test_unmediated_assignment_kind_cannot_be_constructed`.
- [ ] Write `test_validate_plan_accepts_only_fixed_four_track_shape_and_u2_values`, `test_validate_plan_rejects_wrong_scope_digest_or_adopted_flag`, `test_payload_digest_is_sha256_of_canonical_json`.
- [ ] Write `test_lease_table_uses_injected_monotonic_clock`, `test_expired_lease_is_never_extended` [FX-LSE-02, FX-LSE-04], `test_lease_table_has_no_wall_clock_input`.
- [ ] Write wire tests `test_request_string_is_exact_nine_line_format`, `test_response_signature_binds_request_signature_status_and_body`, `test_hello_string_requires_challenge_and_sequence_zero`, `test_verify_is_constant_time_and_rejects_non_hex`, `test_strict_json_rejects_duplicate_keys_and_nonfinite`.
- [ ] Extend `tests/architecture/test_import_boundaries.py`: `test_worker_package_rejects_non_allowlisted_imports` (parametrised: `sqlite3`, `socket`, `ssl`, `asyncio`, `subprocess`, `multiprocessing`, `ctypes`, `httpx`, `requests`, `aiohttp`, `urllib.request`, `urllib3`, `openai`, `anthropic`, `deeptutor.services`, `deeptutor.services.responsibility.ledger`, `deeptutor.services.responsibility.owner`, `deeptutor.services.responsibility.config`, `deeptutor.api`, `deeptutor.app`, `deeptutor.core`), `test_worker_package_allows_http_client_and_handoff_wire`, `test_only_worker_package_imports_synthetic_planner`, `test_handoff_wire_imports_only_stdlib`, `test_responsibility_package_cannot_import_workers`.
- [ ] Implement. `check_architecture.py` adds: modules under `deeptutor.workers` may import only an explicit stdlib allowlist (`__future__, argparse, base64, collections, contextlib, dataclasses, enum, errno, functools, hashlib, hmac, http.client, io, json, math, os, pathlib, re, secrets, signal, struct, sys, time, typing, uuid`) and `deeptutor.workers.*`; `deeptutor.workers.synthetic_planner` may be imported only from inside itself; `deeptutor.workers.handoff_wire` may be imported only by `deeptutor.workers.*` and `deeptutor.api.responsibility_worker_listener`; `deeptutor.services.responsibility` must not import `deeptutor.workers`. `.importlinter` adds a forbidden contract `worker-isolation` with source `deeptutor.workers` and every other top-level `deeptutor` package as forbidden. **PLAN DECISION** for the allowlist.
- [ ] Verify the existing 27 architecture cases and four import contracts still pass unchanged; `python scripts/check_architecture.py` passes.

### T2 — Schema version 2 and ledger handoff transactions

**Files:** every T2 row. **Consumes:** T1 values. **Produces:** `SQLiteLedger.open(..., handoff=)`, `_schema_statements(version)`, `_handoff_statements()`, `_verify_handoff()`, and the ledger handoff methods of §3.2.

- [ ] Before any edit, capture the SHA-256 of the version 1 DDL list from the unmodified file and write `test_v1_expected_ddl_is_byte_identical`. Write `test_store_created_without_registration_stays_version_1_and_has_no_handoff_tables`, `test_v1_store_refuses_handoff_methods`.
- [ ] Write `test_v2_store_records_version_digest_and_exact_handoff_ddl`, `test_v1_store_opened_with_registration_is_refused`, `test_v2_store_opened_without_or_with_changed_registration_is_refused`, `test_interrupted_v2_initialisation_retry_requires_same_digest`, `test_verify_schema_counts_unique_indexes_with_multiplicity`.
- [ ] Write `test_handoff_tables_are_strict_composite_and_immutable` (closed-attempt update, checkpoint update, receipt update, fence decrease, cancelled-assignment update, unmediated kind insert all raise), `test_unique_open_attempt_and_single_proposal_indexes`.
- [ ] Write `test_admission_and_revision_create_one_assignment_per_scope_version`, `test_handoff_writes_never_touch_parent_row_feed_heads_or_receipts`.
- [ ] Write `test_claim_creates_attempt_increments_fence_pins_versions_and_releases_scope_only` [FX-CLM-01], `test_duplicate_claim_returns_original_attempt_and_fence` [FX-LCR-01, FX-LCR-04, FX-DUP-02], `test_changed_fields_under_same_command_id_conflict` [FX-LCR-02, FX-DUP-01], `test_second_claim_on_active_assignment_is_refused_by_ledger` [FX-CLM-01, FX-LCR-02].
- [ ] Write `test_stale_fence_attempt_scope_control_instance_or_incarnation_refused_and_recorded` [FX-STL-04, FX-LSE-02, FX-LSE-04, FX-RCP-03], `test_write_after_expiry_commits_closure_then_refuses` [FX-LSE-01 under S2-D3 C, FX-STO-03], `test_sweep_closes_expired_attempts_with_basis_and_fence` [FX-KIL-01], `test_attempt_limit_counts_every_closure_and_blocks` [FX-UNK-02], `test_release_closes_only_callers_current_attempt` [FX-UNK-01].
- [ ] Write `test_checkpoint_sequence_count_and_byte_limits`, `test_proposal_pass_sets_awaiting_result_validation_and_parent_unchanged`, `test_failed_proposal_stores_no_payload_and_fails_attempt`, `test_claim_returns_prior_verified_checkpoints_with_rechecked_digests` [FX-KIL-03], `test_prior_checkpoint_digest_mismatch_is_integrity_failure`.
- [ ] Write `test_pause_cancel_and_revision_close_open_attempt_in_control_transaction` [FX-CPR-01, FX-CPR-05, FX-REV-01, FX-REV-02, FX-REV-04, FX-MNT-04], `test_resume_requeues_parent_not_eligible_but_never_recorded_proposal`, `test_rejected_control_changes_no_handoff_row` [FX-REV-03].
- [ ] Write `test_restart_closure_interrupts_prior_incarnation_attempts` [FX-SKL-04, FX-CPO-02], `test_handoff_counter_refuses_worker_write_but_not_owner_writes`, `test_handoff_view_reads_parent_cut_in_same_transaction_and_never_writes`, `test_cross_scope_handoff_view_is_not_found`, `test_worker_result_missing_receipt_is_unknown` [FX-UNK-03].
- [ ] Write `test_fault_before_and_after_each_handoff_bundle_component_rolls_back_or_keeps_original` (exceptions injected before/after each insert/update and at the commit/reply cut, as Slice 1's ledger fault tests).
- [ ] Implement under `--require-qualified-storage`. Verify the unchanged `tests/responsibility/test_ledger.py` still passes in full.

### T3 — Registration, owner integration and token-free access

**Files:** every T3 row. **Consumes:** T1, T2, existing container/identity/grant/workspace sources. **Produces:** `config.read_registration`, `config.qualify_handoff_registration`, `_REQUIRED_HANDOFF_LIMITS`; owner `handoff_enabled`, `handoff_binding()`, worker ports and `planning_handoff`; startup closure; worker job budget; sweep; `LeaseTable` integration; `NativeAccess.current_account` and its container implementation; conftest `handoff_registration(marker, port, workers)` and `write_registration` helpers.

- [ ] Registration: `test_registration_requires_exact_limits_and_one_or_two_workers`, `test_registration_must_name_marker_store_and_instance`, `test_registration_path_rejects_symlink_wrong_mode_or_owner`, `test_registration_digest_changes_with_any_field_and_rejects_duplicate_keys`.
- [ ] Owner start: `test_v1_owner_lock_is_unchanged_and_refuses_trailing_bytes`, `test_v2_owner_lock_binds_registration_digest_after_fingerprint`, `test_changed_or_missing_registration_refuses_start`, `test_registration_present_for_v1_store_refuses_start`, `test_per_operation_reread_refuses_after_registration_change` (evidence 12).
- [ ] Closure and readiness: `test_startup_closure_commits_before_handoff_ready` (evidence 7) [FX-SKL-04], `test_read_only_start_skips_closure_and_reports_unknown`, `test_restart_never_resumes_paused_or_cancelled_assignment` [FX-CPR-03, FX-REV-03].
- [ ] Budget and timing: `test_worker_jobs_capped_at_one_and_never_consume_user_slots`, `test_worker_transaction_deadline_is_250_ms`, `test_sweep_runs_only_when_writable_and_slot_free`, `test_discovery_rate_limited_per_instance`, `test_renew_extends_memory_lease_without_ledger_write`, `test_renew_refused_after_expiry_or_definite_denial`, `test_control_closure_drops_memory_leases`.
- [ ] Latency (evidence 11): `test_controls_meet_queue_deadline_under_max_rate_worker_load` — a worker client re-issues commands as fast as admitted, each forced to consume its full 250 ms budget; every pause, resume and cancel completes before `queue_wait_ms`, none `queue_expired`; record the maximum observed latency.
- [ ] Access: `test_token_free_recheck_applies_every_slice1_predicate_except_token` (parametrised: absent record, disabled, learner preset, learning policy, not allowlisted, workspace not owned, workspace archived on write), `test_expired_browser_session_does_not_stop_planning`, `test_definite_denial_closes_attempt_account_access_lost` (evidence 4), `test_transient_identity_or_workspace_failure_refuses_not_applied_and_leaves_attempt_open` (evidence 14), `test_recheck_runs_under_g_before_canonical_transaction`.
- [ ] Implement. Re-run the unchanged `test_owner.py`, `test_access.py`, `test_runtime_profile.py` and Slice 1 compatibility suites.

### T4 — Private listener, public handoff read and export

**Files:** every T4 row. **Consumes:** T3 ports, T1 wire. **Produces:** `start_worker_listener`, `WorkerListener.close`, the public route, lifespan wiring, regenerated contracts.

- [ ] Listener lifecycle (evidence 12): `test_listener_binds_127_0_0_1_on_registered_port_only`, `test_listener_not_started_for_v1_store`, `test_listener_port_conflict_fails_startup_and_releases_owner_lock`, `test_listener_closes_before_streams_and_owner`, `test_startup_failure_closes_listener_before_container`.
- [ ] Credentials (evidence 9): `test_unsigned_or_wrong_secret_request_refused_not_applied`, `test_user_bearer_or_cookie_refused_on_listener`, `test_worker_signature_headers_refused_on_user_routes`, `test_replayed_or_lower_sequence_refused`, `test_hello_requires_single_use_challenge`, `test_every_registered_worker_response_is_signed_and_bound_to_request`, `test_worker_paths_absent_from_public_app`.
- [ ] Transport: `test_body_over_limit_duplicate_keys_or_nonfinite_refused`, `test_worker_busy_and_handoff_starting_are_not_applied`, `test_post_commit_reply_cut_then_result_returns_original` [FX-LCR-01, FX-LCR-04], `test_result_missing_receipt_is_unknown`, `test_discovery_reveals_only_opaque_handles` (evidence 10) [FX-STO-02 non-disclosure].
- [ ] Public read: `test_planning_handoff_returns_parent_cut_and_assignments` (evidence 14), `test_planning_handoff_v1_store_is_handoff_unsupported`, `test_second_user_cannot_read_handoff_view` (evidence 10, scenario F), `test_handoff_view_shows_expired_before_closure_without_write` (evidence 6) [FX-OWN-01, FX-OWN-02, FX-KIL-02], `test_handoff_view_unknown_after_window_closes`, `test_reviewed_context_applies_to_handoff_read`.
- [ ] Compatibility: `test_existing_slice1_responses_byte_compatible_on_v2_store` (same scripted admit/pause/resume/revise/cancel/snapshot/detail/events sequence on version 1 and version 2 stores; bodies equal after normalising generated ids and times), `test_openapi_existing_paths_and_components_unchanged`, `test_protocol_document_schema_unchanged`, `test_turn_protocol_bytes_unchanged`. Modify `test_only_canonical_transport_and_resource_routes_are_registered` to require the new path and forbid any `/aven-handoff` path on the public app.
- [ ] Implement; run the generators in the isolated default-off runtime; confirm only `openapi.json` and `api.ts` change.

### T5 — Synthetic planner worker package

**Files:** every T5 row. **Consumes:** T1 wire and plan shape; the §5.2 contract. **Produces:** `python -m deeptutor.workers.synthetic_planner [--once]`, `guard.install`, `Client`, `plan_steps`, `run(client, planner, hooks, once)` with hook points `after_checkpoint(attempt_no, seq)`, `before_write(op)` and `after_claim(result)` (no-ops in production).

- [ ] Planner: `test_planner_emits_fixed_four_track_plan_with_u2_fixture_limits_as_data`, `test_planner_is_deterministic_for_the_same_scope`, `test_planner_writes_progress_checkpoint_after_each_of_first_three_tracks`, `test_planner_resumes_from_last_verified_checkpoint_to_identical_plan` [FX-KIL-03, LOCAL-W09].
- [ ] Client (against an in-test stdlib signing stub): `test_client_signs_requests_and_verifies_responses`, `test_client_rejects_unsigned_or_wrongly_signed_listener` (evidence 9), `test_client_retries_same_command_id_with_new_sequence_after_unknown`, `test_client_resolves_by_result_after_new_hello_before_claiming_again`.
- [ ] Guard, each in a subprocess: `test_guard_terminates_on_sqlite_connect` [FX-STO-01], `test_guard_terminates_on_open_outside_allowlist` [FX-STO-01, FX-STO-02], `test_guard_terminates_on_socket_to_other_address` [FX-SFX-01, FX-SFX-02, FX-UNK-04], `test_guard_terminates_on_subprocess_exec_or_fork`, `test_guard_allows_stdlib_imports_and_listener_connection`.
- [ ] Run loop: `test_worker_environment_needs_no_storage_path_and_runs_in_empty_cwd`, `test_run_loop_keeps_one_command_in_flight_and_stops_on_terminal_refusals` [FX-KIL-05, FX-KIL-06], `test_run_loop_releases_on_sigterm`.
- [ ] Implement. The guard is installed by `__main__` before any other import and allows: reads under `sys.base_prefix`/`sys.prefix` and the `deeptutor/workers` source directory, the empty working directory; `socket.getaddrinfo`/`socket.connect` only to `127.0.0.1:AVEN_LISTENER_PORT`; it calls `os._exit(70)` after a one-line stderr reason on `sqlite3.connect`, any other `open`, any other socket, `subprocess.Popen`, `os.system`, `os.exec*`, `os.posix_spawn*`, `os.fork`. **PLAN DECISION** (deny by allowlist, exit code 70). Plan text templates: research tracks `"Survey candidate resources for: {title}"` / `"Assess prerequisites and exercises for: {title}"`, synthesis `"Combine findings into a study plan for: {title}"`, challenge `"Challenge the plan against the completion criteria of: {title}"`; expected evidence lists derived from the completion criteria (first four, truncated to 300 characters). **PLAN DECISION.**

### T6 — Browser handoff section, model, hook and locales

**Files:** every T6 row. **Consumes:** T4 generated types. **Produces:** `readPlanningHandoff`, `parsePlanningHandoff`, `acceptView`, `useHandoff`, `PlanningHandoffSection`, 50 keys in six locales, fixtures.

- [ ] `web/tests/planning-handoff-model.test.ts`: `rejects extra keys and unknown status, basis or ownership`, `requires plan_adopted false and not_dispatched`, `validates the four-track plan and fixture values`, `discards a view older than the known parent cut`, `discards a lower handoff_version for the same parent cut`, `accepts and flags a newer parent cut`.
- [ ] `web/tests/planning-handoff-api.spec.ts`: `uses the scoped URL, credentials and reviewed context`, `maps handoff_unsupported to unsupported`, `maps not_found, 401 and 403 to denied`, `keeps other failures as ReadFailure`.
- [ ] `web/tests/planning-handoff-section.spec.tsx`: `never reads more often than every 2 s` (fake timers), `re-reads after the feed advances the parent at the floor`, `stops on unsupported, denied or invalid protocol`, `marks a failed refresh stale with its observation time`, `ignores replies after principal or selection change`, `labels the synthetic exercise and not-adopted proposal`, `renders active, expired, absent and unknown ownership with fence and holder`, `renders attempts with close basis and usage`, `renders no control and leaves the parent state label unchanged`.
- [ ] Implement; add the 50 keys to all six `app.json` files; run `i18n:check`. Run the unmodified `responsibility-model.test.ts`, `responsibility-api.spec.ts`, `responsibility-sync.spec.tsx` and `responsibilities-page.spec.tsx`.

### T7 — Process harness and real-process recovery evidence

**Files:** every T7 row. **Consumes:** T2–T6. **Produces:** `evaluation_app.py bootstrap --handoff --listener-port N` (registration with workers `w_alpha`, `w_beta`, written `0600` in a `0700` directory, plus a harness-only `handoff-fixture.json` holding worker ids, secrets and port, never given to the browser), the listener started in the controlled lifespan in the same order as `main.py`, and file-armed owner faults `cut-worker-reply`, `hold-after-worker-commit-<op>` (commit, write `worker-commit-reached`, block for the harness to `SIGKILL` the owner group), `account-read-unavailable`, `slow-worker-transaction`; `handoff_worker_fixture.py` (installs the real guard, then runs the real loop with `--hold-after-checkpoint k` and `--stale-twin` hooks); runner phases.

- [ ] `test_owner_crash_after_claim_commit_recovers_original_attempt` (evidence 1) [FX-SKL-04, FX-LCR-01, FX-LCR-03], `test_lost_claim_reply_repeat_returns_original` [FX-LCR-01, FX-LCR-04].
- [ ] `test_two_worker_processes_yield_one_owner` (evidence 2; both claims admitted in turn, the ledger refuses the second) [FX-CLM-01, FX-CLM-03 restart part, FX-LCR-02].
- [ ] `test_sigkilled_worker_checkpoint_survives_and_replacement_continues_from_digest` (evidence 5) [FX-SKL-01, FX-KIL-01, FX-KIL-03, FX-UNK-03], `test_orphan_child_of_killed_launcher_is_fenced` [FX-SKL-03], `test_stale_twin_with_old_fence_refused_and_canonical_unchanged` [FX-STL-03, FX-STL-04].
- [ ] `test_owner_restart_closes_attempts_and_rediscovers_queued_work`, `test_commit_just_before_owner_crash_is_discoverable_after_restart` (evidence 7) [FX-CPR-03, FX-SKL-04], `test_registration_change_between_generations_refuses_restart` (evidence 12).
- [ ] `test_pause_resume_after_proposal_offers_no_new_attempt`, `test_pause_resume_mid_attempt_reuses_verified_checkpoints` (evidence 13) [FX-CPO-02, FX-REV-01].
- [ ] `test_worker_process_opens_no_storage_and_no_foreign_socket` (evidence 8; the owner process also denies outbound connections as the companion fixture does, and the summary counts zero provider, socket or computer actions) [FX-STO-01, FX-SFX-01, FX-UNK-04, FX-CPR-01], `test_controls_meet_deadline_while_worker_process_runs_at_max_rate` (evidence 11).
- [ ] Runner: add phases `handoff-model` (T1 and T5 pure tests plus architecture), `handoff-storage` (preflight; ledger, registration, owner, access suites), `handoff-http` (listener, http, compat, route surface), `handoff-process` (Linux only; otherwise NOT RUN and non-zero exit), `handoff-browser`. Workers are started with `start_new_session=True` and killed by `os.killpg(..., SIGKILL)` through the existing process-tree helper (Windows Job Object path unchanged and unused for kill evidence). `approved_creates()` reads both the companion and the Slice 2 inventories so new web files reach the private Next project. Existing phases, `TURN_HASHES` and their selections are unchanged.
- [ ] Optional unprivileged probe (harness step, not a pytest case, because the runner fails on any skip): only on Linux as root with a `nobody` account; set the store directory to `0700 root`, run `python -I -c` opening the ledger file as `nobody` (expect `PermissionError`) and run worker `w_beta` as `nobody` through one claim; record `run: passed`, `run: failed` (phase fails) or `not run: <reason>` in the phase output for the results file. **PLAN DECISION.**
- [ ] Verify teardown removes only the owned temporary home and every worker and owner process group is reaped.

### T8 — Browser acceptance through kill and replacement

**Files:** every T8 row. **Consumes:** T6 section, T7 `handoff-browser` phase. **Produces:** projects `handoff-desktop` (Desktop Chrome) and `handoff-mobile` (Pixel 7), both reduced motion and optional `PW_CHROMIUM_PATH`, selecting only `**/e2e/planning-handoff.audit.ts`, which is added to the `ui-audit` ignore list.

- [ ] Write the Playwright case `planning handoff shows ownership, freshness and proposal through kill and replacement`. Per project: log in as Alice, admit a responsibility, open detail; see the section, assignment queued, ownership absent. Write `handoff-start-a`; the harness starts the fixture worker holding after checkpoint 1; see ownership active, holder `w_alpha`, fence 1, checkpoint 1 and a changing observation time. Write `handoff-kill-a`; the harness `SIGKILL`s A's group and acknowledges; within `lease_ms + sweep_interval_ms` plus two reads see attempt 1 `interrupted / lease_expired_fenced` (an intermediate `expired` view is accepted but not required, because its window is at most 5 s; the deterministic `expired` display is proven in T4 and T6). Write `handoff-start-b`; the harness starts `python -m deeptutor.workers.synthetic_planner --once` as `w_beta`; see attempt 2 linked, starting from checkpoint 1, then "Proposal recorded, not adopted" with four tracks. Throughout, the parent label stays "Waiting for execution support" and its record version is unchanged; reload shows the same. Bob receives no section data. No `/ws`, provider or computer request.
- [ ] The harness checks worker B exits 0 and the guard summary reports zero denied events for B.

### T9 — Owning contracts, user guide, deltas and results

**Files:** every T9 row. **Consumes:** actual implementation and test outcomes. **Produces:** updated contracts, guide and `slice_02_results.md`.

- [ ] `spec/backend/services/responsibility.md`: three new modules, schema version selection, version 2 tables, the S2-D3 C kind rule ("a kind with any unmediated capability may be replaced only with stop evidence; none exists") and the S2-D4 clarification in the owner's words.
- [ ] `spec/backend/api-responsibilities.md`: the new read, its errors and the full §5.2 listener contract. `spec/backend/core-workers.md` (new): wire, worker modules, guard and boundaries; registered in `core-platform-index.md`. `api-main.md`, `core-app.md`, `api-contracts.md`, `api-index.md`, `services/index-c.md`: the specific deltas named in the inventory.
- [ ] Web contracts: `features-responsibilities.md`, `contracts.md`, `i18n-locales.md`, `tests.md`, `tooling.md`; backend tests: `spec/tests/backend-tests.md`; `FILE_MANIFEST.md` and `README.md` navigation without rewriting historical claims.
- [ ] `docs-for-user/responsibility-lifecycle-evaluation.md`: registration file creation and permissions, listener port, worker launch environment, the `handoff-*` phases, the threat-model limits (plain-text secret, local connections, no revocation).
- [ ] Dated deltas (content described here, written only at implementation): `acceptance_plan.md` — a 2026-11 Slice 2 delta listing the exercised assertions per evidence item and the retained A, C, D, E and B-LR02/B-LR04 obligations; `requirements_traceability.md` — partial, subordinate-record coverage for D03 access, D05, D07, CAP-01, CAP-04, LOCAL-W06/W07/W08/W09 (checkpoint reuse only)/W11 (canonical-write half), B-LR01, B-LR03 display, GF-07, GF-11 and scenario F for the two new surfaces, with FX-AGE-01/02/04 recorded as not satisfied under S2-D3 C; `workflow_state.md` — actual state only.
- [ ] Create `slice_02_results.md`: host, interpreter and SQLite version, Node/Playwright/browser build, every command run with counts, the unprivileged-probe result, not-run cases with reasons, maximum observed control latency, plan deviations and inventory amendments, and the unclaimed scope of §10.2. No green claim from a skipped or not-run case.

## 9. Later authorized verification commands and passing criteria

Not run while planning. `$q` is the operator-supplied qualified interpreter path, validated by the runner before any database is opened.

| Check | Command / exact expectation |
| --- | --- |
| Pure, wire, worker and architecture | `python scripts/verify_responsibility_slice.py --phase handoff-model --qualified-python $q` → `test_handoff_domain.py`, `test_handoff_wire.py`, `test_planner_worker.py` and `tests/architecture/test_import_boundaries.py`; no database; zero skips. |
| Storage, registration, owner, access | `--phase handoff-storage` → preflight, then `test_handoff_ledger.py test_handoff_registration.py test_handoff_owner.py test_handoff_access.py --require-qualified-storage`; zero skips. |
| Listener, public read, compatibility | `--phase handoff-http` → `test_handoff_listener.py test_handoff_http.py test_handoff_compat.py` and `tests/api/test_canonical_route_surface.py`; zero skips. |
| Real processes (Linux) | `--phase handoff-process` → `test_handoff_process.py --require-qualified-storage`, then the optional unprivileged probe with its recorded result. On other hosts: NOT RUN, non-zero. |
| Slice 1 and companion unchanged | `--phase model`, `--phase storage`, `--phase http`, `--phase browser` and `--phase companion-browser` with their existing selections and expectations (two expected browser cases each), unchanged. |
| Contracts | `--phase contracts` then `--phase contracts --check`; only `openapi.json` and `api.ts` change; `TURN_HASHES` unchanged; `test_handoff_compat.py` confirms existing schemas byte-identical. |
| Browser handoff | `--phase handoff-browser --qualified-python $q` → `--project=handoff-desktop --project=handoff-mobile`, `--workers=1 --retries=0`; exactly 2 expected, 0 skipped, flaky or unexpected. |
| Frontend | In `web`: `npm run test:unit -- tests/planning-handoff-api.spec.ts tests/planning-handoff-section.spec.tsx tests/responsibility-api.spec.ts tests/responsibility-sync.spec.tsx tests/responsibilities-page.spec.tsx`; `npm run test:node`; `npm run check:fast`; then the exact `npm run check` as design §5 requires (any pre-existing route-budget row is reported, not re-budgeted). |
| Root architecture | `python scripts/check_architecture.py`; `lint-imports` with the new contract; no waiver. |

### 9.1 Evidence coverage (design §5)

| # | Evidence item | Tests |
| --- | --- | --- |
| 1 | Duplicate/lost claim replies; owner crash after commit | T2 duplicate/conflict; T4 reply cut; T7 owner crash, lost reply |
| 2 | Concurrent claimers, one owner | T2 second claim, unique index; T7 two processes |
| 3 | Stale fence/attempt/scope/control/instance/incarnation; write after expiry | T2 stale and expiry tests; T4 instance/incarnation refusals |
| 4 | Pause, cancel, revision, account removal close the attempt | T2 control coupling; T3 definite denial |
| 5 | `SIGKILL`ed worker, durable checkpoint, linked replacement with matching digest | T7 kill, orphan, twin; T8 browser |
| 6 | Expired shown by reads that never write; sweep or next command commits; old holder refused | T2 view/sweep/expiry; T4 expired view; T3 sweep timing |
| 7 | Restart closure before worker commands; rediscovery; commit-before-crash discoverable | T3 closure readiness; T2 closure; T7 restart cases |
| 8 | No storage or foreign socket (check, hook); cannot as unprivileged user | T1 architecture; T5 guard; T7 process audit; T7 probe |
| 9 | Credential separation both ways; unsigned/replayed; worker rejects non-signing listener | T4 credential tests; T5 client |
| 10 | Second user cannot read the view; discovery has no scope content | T4 cross-user, opaque handles; T2 cross-scope |
| 11 | Controls meet deadline under maximum worker rate | T3 in-process latency; T7 process latency |
| 12 | Listener only for v2, loopback, port conflict, closes before owner; registration change stops start | T4 lifecycle; T3 start refusal; T7 generation change |
| 13 | Pause/resume after proposal; pause/resume mid-attempt reuses checkpoints | T2 resume rule; T7 process cases |
| 14 | View names its parent version; transient account failure does not close | T4 parent cut; T3 transient failure |
| + | Old-client byte compatibility; unchanged suites; browser desktop and Pixel 7; exact `npm run check` | T4 compat; §9 rows; T8 |

### Acceptance gates

The slice is implementation-complete only when every inventory change exists and no unlisted file changed; independent review finds no unauthorized behaviour; every required phase above passes with zero skips under a named qualified runtime on Linux, with the Windows/NTFS and other hosts recorded as not run for the kill cases; the Slice 1 and companion phases pass unchanged; generated contracts change only as stated; and the owner can inspect the results. Coding authorization and any activation are separate decisions.

## 10. Full AVEN preservation and plan self-review

### 10.1 Preservation

| Approved obligation | Slice 2 contribution | Still retained later |
| --- | --- | --- |
| D03 access, D05, D07; CAP-01, CAP-04 | Owner-mediated worker commands, durable assignments/attempts/checkpoints, discovery that is not a claim, restart rediscovery | Real assignment kinds with work outside the owner, worker hosts, supervision |
| D02, D03 stop-confirmed | Startup closure of every earlier-incarnation attempt; old fences refused | Stop evidence for unmediated kinds (FX-AGE-01/02/04) |
| D06 / G | All claim, fence and closure changes under `G` before the canonical transaction | Dispatcher, effect fencing, B-LR02 new-effect half, B-LR04 |
| D08 | One additive read; feed and existing DTOs untouched | Push event for handoff changes with a protocol version |
| D09/D10, CAP-02 | Usage recorded per attempt; fixture limits enforced; reservation disclaimed | Whole-parent accounting, reservations, settlement (N3), envelopes and escalation |
| U2, LOCAL-W01–20, A–G, GF-01–12 | Partial: W06, W07, W08, W09 (checkpoint reuse only), W11 canonical-write half; GF-07, GF-11; F for the two new surfaces | W04, W05, W10, W12; GF-04; every A, C, D, E scenario; real research and artifacts |

### 10.2 What this slice does not cover (design §5, stated plainly)

All coverage is partial and for subordinate records only. Not covered: LOCAL-W04, W05, W10, W12; CAP-02; GF-04; B-LR02's new-effect half and B-LR04 (both need the dispatcher); every A, C, D and E scenario. Under S2-D3 C, FX-AGE-01, FX-AGE-02 and FX-AGE-04 are not satisfied; FX-LSE-03 (clock skew) stays blocked; FX-LSE-06 and FX-CPO-01 have no local effect to exercise. The audit hook and the architecture check show only that the worker *does not* reach storage; *cannot* is shown only where the unprivileged probe runs. Kill evidence is Linux only. The plan is synthetic: no planning quality, provider, cost or production claim.

### 10.3 Plan decisions (choices the design left open)

1. Registration file at `data/system/aven-handoff/registration.json` (sibling directory; `0700`/`0600`).
2. Registration closed shape, key names, worker-id pattern, 1–2 workers, canonical-JSON digest.
3. S2-D5 limit key names; derived bounds (64 KiB body cap, `queue_wait_ms` for worker queue wait and listener shutdown, `transaction_ms` for startup closure, `history_max` for the view list, `discovery_interval_ms` for worker retries).
4. Listener port taken from the registration file.
5. Listener as a second `uvicorn.Server` with a Starlette app in `deeptutor/api/responsibility_worker_listener.py`; port conflict fails application startup closed.
6. Listener paths, header names, signed request/response strings, `hello` at sequence 0, one in-memory challenge per worker, `challenge` the only unsigned request; `Authorization`/`Cookie` refused.
7. Receipts only for `claim`, `checkpoint`, `propose_plan`, `release`; instance/incarnation/transport refusals write nothing.
8. Fingerprint excludes instance, incarnation, sequence and signature.
9. `hello` retires the worker's earlier live instances.
10. One immutable-identity pre-read before the single decision transaction, to keep `G` → native → canonical order.
11. `renew` under `G` with reads and the token-free check, no write; renewal counts flushed at the next write.
12. Discovery calls recorded on the attempt at claim; discovery runs the token-free check per candidate account.
13. Last contact: stored on writes, in memory on renew; view shows the later.
14. `account_access_lost` is an `interrupted` basis; the assignment requeues.
15. A failed proposal stores no payload.
16. Claim receipts store the disposition only; scope and checkpoints re-materialised at reply.
17. Worker jobs use a separate counter outside Slice 1 queue caps.
18. Read-only stores keep the listener up but refuse writes and renewals; no sweep or closure.
19. Handoff byte-counter definition; owner-originated writes counted, never refused.
20. `handoff_unsupported` is HTTP 404; view `handoff_version` is the sum of assignment versions; view carries `min_read_interval_ms`; the 2 s floor is browser-enforced.
21. `_verify_schema` admits `CREATE UNIQUE INDEX`; two partial unique indexes; `owner.lock` layout for the digest.
22. Worker package `deeptutor/workers/` with a stdlib import allowlist; shared stdlib-only wire module.
23. Audit hook deny-by-allowlist, exit code 70; worker environment variable names.
24. Fault points via a test-owned worker launcher and file-armed `evaluation_app` wrappers; no fault switch in production code.
25. Harness extended in place; reads both inventories; unprivileged probe as a recorded harness step; non-Linux process phase is NOT RUN.
26. Plan text templates; new contract `spec/backend/core-workers.md`.

### 10.4 Author self-review

Checked before presenting: every `modify` path exists and every `create` path is absent at `79aaf04`; the §7 table is generated from the JSON (same ids, paths, actions, tasks); each design §4 mechanism and §5 evidence item maps to a task and named tests (§9.1); every interface named in §3.2 is produced by exactly one task; Slice 1 files listed as unchanged in §2 do not appear in the inventory; no new runtime dependency; no automatic Git action; no approval is claimed. This is not an independent review.

## 11. Review and authorization boundary

Review this plan, its inventory and the S2-D5 values as one candidate. Requested changes produce a new candidate before implementation. The design, owner selections and Slice 1 records stay byte-identical.

The next gate is independent fresh-context review, then the owner's exact-plan approval with S2-D5, then a separate coding go-ahead. No production code, schema, application import, export, test run, database connection, runtime install, activation, stage, commit or deployment is performed by this planning deliverable.
