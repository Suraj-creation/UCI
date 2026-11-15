# Slice 2 design: synthetic planner handoff and recovery

Date: 2026-11-15. Branch `work`, context HEAD `700a234`. Status: **design candidate, not approved**. It authorises no code, schema, dependency, activation or deployment. It asks the owner for five decisions (S2-D1 to S2-D5). The file-level plan is written against the recommended options and is revised if the owner chooses differently.

This is candidate N2 of the [capability synthesis](../research/2026-11-13/capability-synthesis.md) and the "synthetic planner worker handoff and recovery" candidate of the [2026-11-12 backend delta](../research/2026-11-12/backend-reference-delta.md). It builds on the approved Slice 1 and changes none of its behaviour under the existing `evaluation-v1` profile.

## 1. Goal

A separately operated worker process takes one bounded unit of planning work for an admitted responsibility, through the ledger owner only, and returns a synthetic plan proposal. The slice proves the handoff and its recovery, not planning quality:

- The worker never opens the ledger and never becomes an authority over the parent.
- Every claim, attempt and checkpoint is durable and attributable.
- A duplicate, lost, stale or racing worker command resolves to the original outcome or a refusal.
- A killed worker leaves inspectable evidence, and replacement needs stop evidence, not elapsed time.
- Pause, cancel, scope revision and access loss fence outstanding work.
- The user sees who holds the work, how fresh that observation is, and the last checkpoint, separately from the parent state.

## 2. Outside this slice

No model, provider, tool, search, computer, browser, file, socket to anything but the owner, or external effect. No money or token reservation (N3). No effect dispatcher or approval (N4). No research or artifact publication (N5). No schedule or event admission (N6). No memory write (N7). No new channel (N9). No production activation, no migration of an existing store, no availability promise. The parent is never moved to `running` or a terminal state. The plan proposal is not adopted and nothing executes it.

## 3. Owner decisions

Each decision changes a trust boundary, an accepted behaviour or a policy input, so the governing records reserve it for the owner. Sources: [D03 access](../drafting/decisions/d03_ledger_owner_access.md), [D03 stop-confirmed recovery](../drafting/decisions/d03_single_host_stop_confirmed_recovery.md), [D05](../drafting/decisions/d05_separately_provisioned_workers.md), [D07](../drafting/decisions/d07_canonical_polling.md), [D08](../drafting/decisions/d08_http_reads_sse_changes.md) ("does not select private worker-to-owner transport"), [D10](../drafting/decisions/d10_shared_account_aggregate_ceiling.md).

### S2-D1. Private worker-to-owner channel

| Option | Mechanism | Trade-off |
| --- | --- | --- |
| **A. Separate loopback listener (recommended)** | The owning process starts a second HTTP listener bound to `127.0.0.1` on its own port. It serves only the worker commands. It is never mounted on the public application and never proxied. | Works on Linux and Windows with no new dependency. A reverse proxy in front of the public port cannot reach it. Any local process on the host can connect, so the credential (S2-D2) is the gate. Single host only, which matches the selected recovery boundary. |
| B. Routes on the public application | Worker routes under a new prefix on the existing port, with worker credentials. | Smallest code change. Worker commands become reachable wherever the public port is, including through a proxy that makes remote traffic look local. It also puts D07 work discovery on the client surface, which the D08 gate warns against. |
| C. Operating-system local socket | A Unix domain socket on Linux and a named pipe on Windows, protected by file permissions. | Strongest local isolation. Needs two implementations and two qualifications; the Python runtime has no Unix sockets on Windows. |

Recommendation: **A**. It keeps the worker channel off the public surface without a platform split. The plan records that C is the stronger option if local-process isolation later matters.

### S2-D2. Worker and supervisor credentials

| Option | Mechanism | Trade-off |
| --- | --- | --- |
| **A. Operator-registered principals in the evaluation marker (recommended)** | The operator-created marker lists each worker and each supervisor by id, role and the SHA-256 of a random secret. The process presents the secret as a bearer credential on the private listener. The owner binds every accepted command to the principal, its process instance, the current owner incarnation and, for mutations, the current claim fence. | No new dependency. Registration is an explicit operator act, like the synthetic user allowlist. Revocation means reissuing the marker. A bearer secret on loopback is adequate for a controlled evaluation and is not a production credential scheme. |
| B. Owner-minted token file | The owner writes a fresh token to a protected file at each start; workers read it. | Automatic rotation on restart. The worker needs read access to a directory the owner writes, and file placement must be qualified so that it never neighbours the ledger. Any process that can read the file is a worker. |
| C. Reuse native device credentials | Issue a device credential to the worker. | Reuses existing code. Makes the worker a kind of user, which contradicts "a worker credential cannot grant owner control or vice versa", and Slice 1 deliberately refuses device credentials. |

Recommendation: **A**. A worker credential authorises only worker commands. A supervisor credential authorises only stop attestation. Neither can issue a user control, and a user credential cannot issue a worker command.

### S2-D3. What permits replacing a worker's attempt

The owner's stop-confirmed decision covers replacing the ledger owner. The research extends the same principle to workers ("recovery requires supported stop evidence rather than lease age"), but no record decides it.

| Option | Rule | Trade-off |
| --- | --- | --- |
| **A. Recorded stop basis required (recommended)** | An open attempt is closed, and its assignment offered again, only on one of: the worker's own release; a supervisor's attestation that the worker process instance has exited; or closure by an owner control (pause, cancel, revision, access loss). Lease expiry only changes the displayed ownership to `expired`. With no basis, the assignment stays held and the user sees why. | Matches the recovery decision and sets the pattern later effect-capable workers need. Work can stay blocked until a supervisor or operator acts. The supervisor is a new evaluation role (the process that launched the worker and observed its exit). |
| B. Fence-only replacement after lease expiry | After expiry the owner increments the fence and offers the work again. The old worker's writes are refused. | Simple and live. It is lease-age takeover, which the decision records name as insufficient. It is harmless only while workers have no effect capability, so it would have to be removed before N4. |

Recommendation: **A**. An owner restart is handled separately: a claim made under an earlier owner incarnation is not current authority, its ownership shows as `unknown`, and only the same worker instance may re-present it and receive a new fence for the same attempt. A different worker still needs a stop basis.

### S2-D4. Parent state while a synthetic planner works

| Option | Behaviour | Trade-off |
| --- | --- | --- |
| **A. Parent stays `waiting / execution_unavailable` (recommended)** | The assignment, attempts, checkpoints and plan proposal are subordinate records under the unchanged parent. `execution_supported` stays `false`. The detail view gains a clearly labelled "synthetic planning handoff" section. | Follows the 2026-11-12 research ("the parent remains waiting until a real supported execution slice exists") and Slice 1's "never fabricate running". The public state set, controls and existing read model stay as reviewed. The lifecycle's `planning` state is first used by the slice that adopts a real plan. |
| B. Controller moves the parent `waiting → planning → waiting` | The owner commits `planning` when the claim is accepted and returns to `waiting` when the proposal is validated or the work is blocked. | Uses the lifecycle as written and exercises planning-state pause, cancel and revision now. It widens the public state set, changes the reviewed read model and browser validation, and shows `planning` for a plan nobody will execute. |

Recommendation: **A**. Under A the slice still proves B-LR03's display rule (ownership, fence version, freshness and last checkpoint shown separately), because those are properties of the subordinate records.

### S2-D5. Fixture limits and accounting claim

D10 forbids inventing numeric policy, and execution must block when a required limit is absent. The recommendation is to add required limits to the new evaluation profile as author-proposed fixture values, with the same standing as Slice 1's queue and storage limits, and to **disclaim** D10 reservation and settlement (that is N3). Usage is recorded on each attempt (commands, polls, checkpoint bytes) and counted against the per-assignment limits.

Proposed fixture values, for the owner to accept or change:

| Limit | Value |
| --- | --- |
| Attempts per assignment (first plus replacements) | 2 |
| Checkpoints per attempt | 16 |
| Bytes per checkpoint payload | 16 KiB |
| Plan proposal size | 32 KiB |
| Lease duration, renewable | 30 s |
| Registered workers | 2 |
| Registered supervisors | 1 |
| Worker commands queued at once | 8 (separate from, and never consuming, the user control reserve) |
| Discovery result rows | 8 |
| Minimum poll interval per worker | 500 ms |

## 4. Design under the recommended options

### 4.1 Profiles and compatibility

A new evaluation profile `evaluation-v2` enables the handoff. `evaluation-v1` keeps working exactly as reviewed: same marker, same schema version 1, same behaviour, same tests. A v2 store is created fresh; there is no in-place upgrade from a v1 store in this slice, and each binary refuses a store whose profile and schema version do not match its marker. Store migration belongs to the operations slice.

The v2 marker adds, as closed fields: registered workers, registered supervisors and the S2-D5 limits. A marker without them cannot enable the handoff.

### 4.2 Records (schema version 2 adds; nothing in version 1 changes)

| Record | Identity | Content | Mutability |
| --- | --- | --- | --- |
| Planning assignment | parent key + scope version + assignment id | Kind `synthetic_plan`; status `queued`, `active`, `awaiting_result_validation`, `satisfied`, `blocked`, `cancelled`; current fence; current attempt number; attempt count | Status and fence change; identity is immutable |
| Attempt | assignment + attempt number | Worker id and process instance; owner incarnation at claim and at last rebind; the parent scope, control and record versions fixed at claim; fence; lease expiry; status `open`, `succeeded`, `failed`, `interrupted`, `cancelled`; effect certainty, fixed to `not_dispatched` in this slice; close basis; usage counters; last contact time | Append-only except status, lease, counters and last contact |
| Checkpoint | attempt + checkpoint sequence | Kind `progress` or `plan_proposal`; bounded JSON payload; SHA-256 digest | Append-only |
| Worker command receipt | principal id + command id | Operation, payload fingerprint, disposition, result | Append-only |
| Stop evidence | attempt | Basis (`worker_released`, `supervisor_stop_attested`, `owner_control`), attesting principal, evidence text | Append-only |

The assignment is created by the owner, in the same transaction that leaves a blocked planning intent for the current scope (admission, revision, or resume into `waiting`). It is never created by a worker. Assignment statuses use the vocabulary of the [execution contract](../execution_and_security.md); the shorter list in the concept brief is treated as a summary of it.

### 4.3 Worker commands

All run on the owner thread, under `G`, in one ledger transaction each, with the existing sequence: authenticate, look up the original command first, check current facts, commit, then reply.

| Command | Principal | Effect |
| --- | --- | --- |
| `hello` | worker, supervisor | Returns the owner incarnation and limits. Registers the caller's process instance. No ledger write. |
| `discover` | worker | Bounded list of `queued` assignments for parents that are currently eligible. A result is neither a claim nor a permission. Counted and rate-limited. |
| `claim` | worker | Creates the next attempt, increments the fence, sets a lease, moves the assignment to `active`. Requires the expected scope and control versions. Two claimers yield one owner. |
| `renew` | worker | Extends the lease and records contact. Refused with a stale fence. |
| `checkpoint` | worker | Appends a `progress` checkpoint. Refused with a stale fence, attempt, scope, control or incarnation. |
| `propose_plan` | worker | Appends the `plan_proposal` checkpoint. The owner validates its shape, digest and size; on success the attempt is `succeeded` and the assignment `satisfied`; on failure the attempt is `failed`. The parent does not change state. |
| `release` | worker | Closes the caller's own open attempt as `interrupted` with basis `worker_released`. |
| `rebind` | worker | After an owner restart, the same worker instance re-presents its attempt and receives a new fence. |
| `result` | worker, supervisor | Returns the original disposition of an earlier command. A missing receipt is `unknown`, never "not applied". |
| `attest_stop` | supervisor | States that a named worker process instance has exited. Closes that instance's open attempts as `interrupted` and returns their assignments to `queued` if the attempt limit allows, otherwise `blocked`. |

Current-fact checks at `claim`, `checkpoint`, `propose_plan` and `rebind`: the evaluation window is open; the parent's account is still allowlisted, enabled and a member of the workspace (a new native recheck that needs no browser token); the parent is `waiting` with the blocked intent for the same scope version; the control version is unchanged; the fence and incarnation are current.

### 4.4 Controls and outstanding work

Every applied user control already withdraws the parent's planning intents. In the same transaction it now also closes any open attempt (`cancelled`, basis `owner_control`), increments the fence and sets the assignment to `cancelled`. Resume into `waiting` or a revision creates a new assignment for the then-current scope. A worker holding the old fence is refused on its next command. A restart never resumes paused or cancelled work.

### 4.5 What the user sees

The responsibility detail gains an optional `planning_handoff` section, present only under `evaluation-v2`:

- assignment status and attempt count;
- for each attempt: number, worker id, status, close basis, usage;
- ownership as `active`, `expired`, `absent` or `unknown`, with the fence version;
- last contact time and last checkpoint time and sequence, each with the time of observation;
- the proposed plan, read-only, labelled as synthetic and not adopted.

The summary, the state set, the controls and the event shape are unchanged. A handoff change that the user should see (claim, attempt closed, proposal validated, assignment blocked) appends one change event carrying the unchanged parent summary, so open pages refetch detail. Lease renewals and progress checkpoints do not emit events. Availability gains `synthetic_planning_supported`; `execution_supported` stays `false`.

### 4.6 The synthetic planner worker

A new package outside the responsibility package, run as its own process (`python -m`). It contains a loopback client for the private listener, a deterministic planner and a run loop. Given the accepted scope, the planner emits a fixed-shape plan modelled on the U2 workload: two research tracks, one synthesis, one challenge, each with objective, expected evidence and the proposed fixture limits as data. It calls nothing else.

The architecture check is extended so that this package cannot import SQLite, the responsibility ledger, owner or configuration modules, any model or provider SDK, or any network client other than the standard HTTP client it uses for loopback. It receives the listener address and its secret from its environment and no storage path.

### 4.7 Recovery cases

| Case | Outcome |
| --- | --- |
| Claim reply lost | Repeating the same command id returns the original attempt and fence. A different payload under the same id is a conflict. |
| Two workers claim | One attempt; the other receives a refusal naming the current holder state. |
| Worker killed after a checkpoint | The checkpoint and the open attempt remain. Ownership shows `expired` once the lease lapses. Nothing is offered again until a stop basis is recorded. |
| Supervisor attests the exit | The attempt closes as `interrupted`; a second worker claims attempt 2 with a new fence; attempt 1 stays in history with its checkpoints. |
| Killed worker's twin continues with the old fence | Refused; canonical state unchanged. |
| Owner restarts mid-attempt | Attempt stays open with ownership `unknown`; the same worker instance rebinds, or a supervisor attests its stop. |
| Pause, cancel or revise mid-attempt | Attempt cancelled and fenced in the control's transaction; later worker commands refused. |
| Account disabled or removed mid-attempt | Next worker command refused; no new claim. |
| Attempt limit reached | Assignment `blocked`, visibly. No further claim. |
| Owner unavailable | Worker retries the same command ids; it cannot read or write storage. |

## 5. Evidence the slice must produce

The eight acceptance candidates of the backend delta, each with real processes and the real SQLite ledger:

1. Duplicate and lost claim replies recover the original attempt.
2. Concurrent claimers cannot create two owners.
3. Stale attempt, scope, control or incarnation results are refused.
4. Pause, cancel and access revocation during a handoff prevent new work.
5. A worker killed with `SIGKILL` leaves a durable checkpoint and an interrupted attempt.
6. Replacement requires a recorded stop basis; lease age alone does nothing.
7. A worker cannot open canonical storage (architecture check, and a process-level probe).
8. No provider, socket (other than the private listener) or computer action is emitted.

Plus: the unchanged Slice 1 and companion suites; a browser run on desktop and Pixel 7 showing ownership, freshness and the proposed plan through a kill and replacement; and the exact `npm run check`.

Requirement coverage if the evidence is produced, all partial: D03 access, D05, D07, CAP-01/02/04, LOCAL-W04 to W09 and the canonical-write half of W11, B-LR01 and B-LR03 for subordinate records, GF-04/07/11. Not covered: B-LR02's new-effect half and B-LR04 (need the dispatcher), LOCAL-W10/W12, every A, C, D, E scenario. Fixture mapping: [N1 catalogue](../research/2026-11-15/failure-fixture-catalogue.md).

## 6. Risks

- **Second listener in the owning process.** A new socket and lifecycle to shut down cleanly. Mitigated by binding loopback only, refusing to start under any profile but `evaluation-v2`, and tests for start, stop and port conflict.
- **Queue starvation.** Worker traffic shares the owner thread. Mitigated by a separate worker queue budget that cannot consume the user control reserve, and a poll-rate floor.
- **Blocked work with no supervisor.** By design under S2-D3 A. The user sees `expired` ownership and the reason.
- **Two schema versions in one ledger module.** Mitigated by keeping version 1's expected schema byte-identical and selecting by profile.
- **Bearer secret on loopback.** Evaluation-grade only; stated as such in the user guide and results.

## 7. What follows

1. Owner decides S2-D1 to S2-D5.
2. The file-level plan and inventory are finalised against those decisions and independently reviewed.
3. Owner approves the exact plan and gives a separate coding go-ahead.
4. Implementation with tests first, independent review, results record, then the next slice design (N3).
