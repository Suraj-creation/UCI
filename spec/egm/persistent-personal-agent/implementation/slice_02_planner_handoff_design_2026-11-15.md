# Slice 2 design: synthetic planner handoff and recovery

Date: 2026-11-15. Branch `work`. Status: **design candidate, revision 3, not approved**. It authorises no code, schema, dependency, activation or deployment. It asks the owner for five decisions (S2-D1 to S2-D5). The file-level plan is written against the recommended options and is revised if the owner chooses differently.

Revision 1 was rejected by an independent fresh-context review on 2026-11-15 (4 critical, 10 important findings). Revision 2 resolved them. The same reviewer's re-review returned **approve with changes**: no critical finding, seven new important ones. Revision 3 makes those changes. Section 8 lists every finding and its disposition.

This is candidate N2 of the [capability synthesis](../research/2026-11-13/capability-synthesis.md) and the "synthetic planner worker handoff and recovery" candidate of the [2026-11-12 backend delta](../research/2026-11-12/backend-reference-delta.md). It builds on the approved Slice 1 and changes none of its reviewed public contracts.

## 1. Goal

A separately operated worker process takes one bounded unit of planning work for an admitted responsibility, through the ledger owner only, and returns a synthetic plan proposal. The slice proves the handoff and its recovery, not planning quality:

- The worker is given no path to the ledger and never becomes an authority over the parent.
- Every claim, attempt and checkpoint is durable and attributable.
- A duplicate, lost, stale or racing worker command resolves to the original outcome or a refusal.
- A killed worker leaves inspectable evidence, and its replacement continues from verified checkpoints under a new attempt and fence.
- Pause, cancel, scope revision and loss of account access fence outstanding work.
- The user sees who holds the work, how fresh that observation is, and the last checkpoint, separately from the parent state.

## 2. Outside this slice

No model, provider, tool, search, computer, browser, file, socket to anything but the owner, or external effect. No money or token reservation (N3). No effect dispatcher or approval (N4). No research or artifact publication (N5). No schedule or event admission (N6). No memory write (N7). No new channel (N9). No production activation, no migration of an existing store, no availability promise. No authority envelope, escalation or specialist selection. The parent is never moved to `running` or a terminal state. The plan proposal is not adopted and nothing executes it.

## 3. Owner decisions

Each decision changes a trust boundary, an accepted behaviour or a policy input, so the governing records reserve it for the owner. Sources: [D03 access](../drafting/decisions/d03_ledger_owner_access.md), [D03 stop-confirmed recovery](../drafting/decisions/d03_single_host_stop_confirmed_recovery.md), [D02](../drafting/decisions/d02_host_dependent_recovery.md), [D05](../drafting/decisions/d05_separately_provisioned_workers.md), [D07](../drafting/decisions/d07_canonical_polling.md), [D08](../drafting/decisions/d08_http_reads_sse_changes.md) ("does not select private worker-to-owner transport"), [D10](../drafting/decisions/d10_shared_account_aggregate_ceiling.md).

### S2-D1. Private worker-to-owner channel

| Option | Mechanism | Trade-off |
| --- | --- | --- |
| **A. Separate loopback listener (recommended)** | The owning process starts a second HTTP listener bound to `127.0.0.1` on its own port. It serves only worker commands and is never mounted on the public application. | Works on Linux and Windows with no new dependency. It is off the public port, but any local process can connect and a same-host proxy could be configured to forward to it, so the credential (S2-D2) is the gate, not the address. Single host only, which matches the selected recovery boundary. |
| B. Routes on the public application | Worker routes under a new prefix on the existing port, with worker credentials. | Smallest code change. Worker commands become reachable wherever the public port is. It puts D07 work discovery on the client surface, which the D08 gate warns against. |
| C. Operating-system local socket | A Unix domain socket on Linux and a named pipe on Windows, protected by file permissions. | Adds file-permission isolation from other local users. Needs two implementations and two qualifications; the Python runtime has no Unix sockets on Windows. |

Recommendation: **A**.

### S2-D2. Worker credential

| Option | Mechanism | Trade-off |
| --- | --- | --- |
| **A. Operator-registered workers with signed requests (recommended)** | The operator creates a separate handoff registration file beside the evaluation marker. It lists each worker id with a random secret, and the S2-D5 limits. Each request and each response is signed with that secret (HMAC), so the secret is never sent and the worker can tell the real owner from an impostor on the port. At `hello` the owner mints a worker instance id and stores it in the ledger; every later command is bound to that instance, the owner incarnation and, for mutations, the current fence. | No new dependency. Registration is an explicit operator act. The file is kept out of the Slice 1 marker so that the marker, its fingerprint and every stored parent stay exactly as reviewed. It is pinned in its own right: its hash is stored in the store at creation and checked at every start, and its limits must equal the values in code. So adding or removing a worker means ending the evaluation instance and creating a new store; there is no in-place revocation in this slice. The secret is stored in plain text in an owner-only file in a directory separate from the ledger. This is adequate for a controlled two-hour evaluation and is not a production credential scheme. |
| B. Owner-minted token file | The owner writes a fresh token to a protected file at each start; workers read it. | Automatic rotation. Any process that can read the file is a worker, and the file's location must be kept away from the ledger. |
| C. Reuse native device credentials | Issue a device credential to the worker. | Makes the worker a kind of user, which contradicts "a worker credential cannot grant owner control or vice versa". Slice 1 deliberately refuses device credentials. |

Recommendation: **A**. A worker credential authorises only worker commands on the private listener. It is refused on every user route, and a user credential is refused on the listener.

### S2-D3. What permits replacing a worker's attempt

The governing rule is to replace "only after it is confirmed stopped **or effectively fenced**"; a timeout, lost heartbeat or lease expiry is not *proof of stop*. That decision is about the ledger owner. No record decides the rule for workers.

In this slice the owner is the only path to canonical state and the worker has no route to any effect. So when the owner increments the fence, the old holder is effectively fenced: nothing it does afterwards can change anything. Stop evidence adds no safety here. It becomes necessary when a worker can act outside the owner's mediation, for example in a computer session.

| Option | Rule | Trade-off |
| --- | --- | --- |
| A. Recorded stop evidence always | An open attempt is closed only on the worker's own release, an owner control, or an attestation from a supervisor that launched the worker and reaped its exit. Lease expiry only changes displayed ownership. | Exercises the stop-evidence pattern now. Needs a supervisor role, per-instance credentials retired on exit, and a real reaped-exit record to be more than an assertion. A host sleep longer than the lease strands every attempt until a supervisor acts. The mechanism built here would not be the one a computer session needs. |
| B. Fence on lease expiry, for every kind | After expiry the owner closes the attempt, increments the fence and offers the work again. | Simple and live. Safe only while every worker action is owner-mediated; it would be wrong for later kinds and would have to be revisited. |
| **C. By assignment kind (recommended)** | Each assignment kind declares whether everything it can do is owner-mediated. For such kinds (the only kind in this slice) the owner closes an expired attempt with basis `lease_expired_fenced`, increments the fence and requeues. A kind with any unmediated capability may be replaced only with stop evidence for that capability; no such kind exists yet, and the rule is recorded so one cannot be added without it. | Matches the governing wording. Keeps this slice small. Defers building stop evidence to the slice that has something to stop, where the evidence is real (a session torn down). The replaced worker is never *assumed* stopped: every attempt records why it was closed, and the old fence is refused forever. |

Recommendation: **C**, and it is a real choice, not a technicality. Under C a lapsed lease does lead to replacement: the owner commits a fence and offers the work again, without knowing whether the old worker has stopped. That is acceptable here only because the old worker can do nothing that matters. Two things point the other way, and the owner should weigh them:

- The owner's programme instruction of 2026-11-15 (given in conversation, not a repository record) lists "lease age alone cannot authorize takeover" among the checks for this slice. Read literally, that is option A.
- The [N1 catalogue](../research/2026-11-15/failure-fixture-catalogue.md) fixtures FX-AGE-01, FX-AGE-02 and FX-AGE-04 assert that replacement is refused without stop evidence. Under C this slice does not satisfy them; they move to the first slice with an unmediated assignment kind, and the catalogue is updated to say so. Under A this slice satisfies them.

If you want positive stop evidence even for a worker that cannot act, choose A; the plan then grows by the supervisor role, per-instance credentials and a reaped-exit record.

An owner restart is handled the same way under every option: on startup, before any worker command is accepted, the owner closes every attempt opened under an earlier incarnation (`interrupted`, basis `owner_restart`) and increments its fence. The worker then claims a new attempt. No earlier authority is reused.

### S2-D4. Parent state while a synthetic planner works

The lifecycle contract says `planning` "creates/revises bounded assignments" and `waiting` "has no eligible forward work and names the blocker".

| Option | Behaviour | Trade-off |
| --- | --- | --- |
| **A. Parent stays `waiting / execution_unavailable`, with a recorded clarification (recommended)** | The assignment, attempts, checkpoints and proposal are subordinate records under the unchanged parent. `execution_supported` stays `false`. The handoff is read through its own endpoint and shown in a section labelled as a synthetic exercise. | Needs the owner to approve this clarification: *a synthetic planning exercise whose proposal is never adopted is not forward work on the responsibility; the parent's blocker remains `execution_unavailable` because nothing can execute it.* Every reviewed Slice 1 response, state set, control and feed stays byte-compatible. The `planning` state is first used by the slice that adopts a real plan. |
| B. Controller moves the parent `waiting → planning → waiting` | The owner commits `planning` when the claim is accepted and returns to `waiting` when the proposal is recorded or the work is blocked. | Uses the lifecycle as written and exercises pause, cancel and revision from `planning` now. It needs revision handling that Slice 1 refuses from `planning`, a wider public state set, changes to the reviewed read model and browser validation (hence a protocol version), and it shows `planning` for a plan nobody will execute. |

Recommendation: **A**, with the clarification recorded in the owning contract. Under A the slice still shows ownership, fence version, freshness and last checkpoint separately from the parent state, because those belong to the subordinate records.

### S2-D5. Fixture limits and accounting claim

D10 forbids inventing numeric policy, and execution must block when a required limit is absent. The handoff registration file carries required limits as author-proposed fixture values, with the same standing as Slice 1's queue and storage limits. The slice **disclaims** D10 reservation and settlement (that is N3). Usage is recorded on each attempt (commands, discovery calls, checkpoint bytes) and counted against these limits.

| Limit | Proposed value |
| --- | --- |
| Attempts per assignment, counting every closure including owner restart | 3 |
| Checkpoints per attempt | 16 |
| Bytes per checkpoint payload | 16 KiB |
| Plan proposal size | 32 KiB |
| Lease duration, renewable | 30 s |
| Registered workers | 2 |
| Worker commands queued or running at once | 1 |
| Worker transaction budget | 250 ms |
| Discovery result rows | 8 |
| Minimum interval between discovery calls per worker | 500 ms |
| Handoff rows' payload bytes, counted separately (the Slice 1 whole-file limits of 64 MiB still apply on top) | 8 MiB |
| Interval of the owner's lease-expiry sweep | 5 s |
| Minimum interval between browser reads of the handoff view | 2 s |

## 4. Design under the recommended options

### 4.1 Compatibility with Slice 1

The evaluation profile id, the marker, its fingerprint, every existing response shape, the state set, the controls and the change feed are unchanged. The handoff is enabled only when the operator also provides the handoff registration file when the store is first created. Such a store has schema version 2, which is version 1 plus the handoff tables; a store created without the file stays version 1 and behaves exactly as reviewed. There is no in-place upgrade of an existing store in this slice. The ledger accepts exactly these two schema versions. A version 2 store records the hash of the registration file; the owner refuses to start if the file is missing, changed, or present for a version 1 store, and re-checks it on every operation as it does the marker.

### 4.2 Records (schema version 2 adds; nothing in version 1 changes)

| Record | Identity | Content | Mutability |
| --- | --- | --- | --- |
| Worker instance | instance id minted by the owner | Worker id, owner incarnation, registered time, retired flag | Retire only |
| Planning assignment | parent key + scope version + assignment id | Kind `synthetic_plan` (owner-mediated only); status `queued`, `active`, `awaiting_result_validation`, `blocked` (with a reason), `cancelled`; current fence; attempt count; handoff version | Status, fence, counts and handoff version change |
| Attempt | assignment + attempt number | Worker id and instance; owner incarnation; the parent scope, control and record versions fixed at claim; fence; status `open`, `succeeded`, `failed`, `interrupted`, `cancelled`; effect certainty, fixed to `not_dispatched`; close basis; usage counters; last contact time | Append-only except status, close basis, counters and last contact |
| Checkpoint | attempt + sequence | Kind `progress` or `plan_proposal`; bounded JSON payload; SHA-256 digest | Append-only |
| Worker command receipt | worker id + command id (UUIDv4) | Operation, payload fingerprint, disposition, result | Append-only |

Close bases: `worker_released`, `lease_expired_fenced`, `owner_restart`, `owner_control`, `proposal_rejected`, `account_access_lost`.

There is one assignment per scope version. The owner creates it in the transaction that accepts that scope (admission or revision). A worker never creates one. Handoff rows do not touch the parent row, its versions or the change feed: they are non-parent changes with their own handoff version, as the formal draft allows for claims and other non-parent records. Worker receipts are keyed by worker because a worker command is not scoped to one account until it names an assignment.

Leases are held in the owner's memory against a monotonic clock. They need not survive a restart, because a restart closes every open attempt. Wall-clock times are stored for display only. No claim is made about how the clock behaves across host sleep; if a lease lapses for any reason, the expiry path applies.

Handoff payload bytes and row counts are tracked in their own counter and checked against the handoff limit before each worker write, so a worker is refused long before the whole-file limits that would also stop user commands.

### 4.3 Worker commands

All run on the owner thread, under `G`, in one ledger transaction each, in the existing order: verify the signature and sequence, look up the original command first, check current facts, commit, then reply. Worker commands are refused until the startup closure of old attempts has committed.

| Command | Effect |
| --- | --- |
| `hello` | Verifies the worker, mints and stores a worker instance, returns the owner incarnation and limits. |
| `discover` | Bounded list of opaque handles for `queued` assignments on currently eligible parents. No scope content. Counted and rate-limited. A result is neither a claim nor a permission. |
| `claim` | Creates the next attempt, increments the fence, starts a lease, sets the assignment `active`. Returns the accepted scope and the verified checkpoints of earlier attempts on the same assignment (digests rechecked). Two claimers yield one owner. |
| `renew` | Extends the in-memory lease. No ledger write. Refused with a stale fence or after expiry. |
| `checkpoint` | Appends a `progress` checkpoint. Refused with a stale fence, attempt, scope, control, instance or incarnation, or after lease expiry. |
| `propose_plan` | Appends the `plan_proposal` checkpoint. The owner checks shape, digest and size. Pass: attempt `succeeded`, assignment `awaiting_result_validation`, where it stays because nothing in this slice adopts a plan. Fail: attempt `failed` (`proposal_rejected`), assignment requeued or `blocked` at the limit. The parent does not change. |
| `release` | Closes the caller's own open attempt as `interrupted` (`worker_released`) and requeues. |
| `result` | Returns the original disposition of an earlier command. A missing receipt is `unknown`, never "not applied". |

Expired leases are closed only in write transactions: by the next worker command that touches that assignment, or by the owner's own periodic sweep, which runs on the owner thread as a worker-budget job while the store is writable. The closure sets the attempt `interrupted` (`lease_expired_fenced`), increments the fence, and requeues the assignment or sets it `blocked` at the attempt limit. Reads never write: between expiry and closure the handoff view reports ownership `expired`, computed from the lease at read time. A write from a worker whose lease has expired is refused; an expired lease is never extended.

Signing. Each request carries the worker id, the instance id, the owner incarnation, a per-instance sequence number that must strictly increase, and an HMAC-SHA-256 over those fields plus the method, path and body hash. The response carries an HMAC over the same sequence number, the status and the response body hash. `hello` is signed over a one-time challenge the listener issues first. The owner keeps the last sequence per instance in memory; a repeated or lower sequence is refused, and a retry of the same command uses the same command id with a new sequence.

Current-fact checks at `claim`, `checkpoint` and `propose_plan`: the evaluation window is open; the parent's account is still allowlisted, enabled and a member of the workspace; the parent is `waiting` with the blocked intent for the same scope version; the control version is unchanged; fence, instance and incarnation are current. The account check is a new token-free native recheck. It applies every check Slice 1 applies to a user command except the browser token: allowlist membership, the native account record (enabled, not a learner preset, no learning policy), workspace membership and state, and no pending recovery. It deliberately differs in one respect: an expired browser session does not stop planning. A definite denial closes the attempt (`account_access_lost`). A read that fails or is unavailable refuses the command as not applied and leaves the attempt untouched.

### 4.4 Controls and outstanding work

Every applied user control already withdraws the parent's planning intents. In the same transaction it now also closes any open attempt (`cancelled`, basis `owner_control`) and increments the fence. What happens to the assignment depends on the control:

- **Pause:** the assignment becomes `blocked` with reason `parent_not_eligible`, unless a proposal is already recorded, in which case it stays `awaiting_result_validation`.
- **Resume into `waiting`:** a `blocked (parent_not_eligible)` assignment returns to `queued`. Its earlier verified checkpoints are reused by the next attempt. A recorded proposal is not planned again.
- **Cancel, or a revision:** the assignment for the old scope becomes `cancelled`; its attempts, checkpoints and any proposal stay in history. A revision creates the new scope's assignment.

A restart never resumes paused or cancelled work.

User controls keep priority: at most one worker command is queued or running, its transaction budget is a quarter of a user command's, and handoff rows have their own byte limit, so worker activity cannot exhaust the space or queue a control needs.

### 4.5 What the user sees

A new read, `GET /api/responsibilities/v1/responsibilities/{id}/planning-handoff`, under the same authentication and scope rules as detail. Under a version 1 store it returns the error code `handoff_unsupported`. Existing responses are not changed, so an older client is unaffected and simply never calls it.

It returns the parent's state and its record, scope and control versions as read in the same transaction, so the page can tell which parent state the view belongs to and discards a view older than the parent it already holds from the feed. For the parent's assignments it returns: status, attempt count and handoff version; for each attempt its number, worker id, status, close basis and usage; ownership as `active`, `expired`, `absent` or `unknown` with the fence version; last contact and last checkpoint time and sequence; the time the observation was made; and the proposal, read-only. After the evaluation window closes, any still-open attempt is reported with ownership `unknown`.

The detail page shows this in a section labelled as a synthetic planning exercise whose plan is not adopted. While that page is open the browser re-reads the handoff view at a bounded interval and shows the observation time. A push event for handoff changes is left for the slice that introduces a protocol version.

### 4.6 The synthetic planner worker

A new package under `deeptutor/`, outside the responsibility package, run as its own process. It contains a signing loopback client, a deterministic planner and a run loop. From the scope released at claim, the planner emits a fixed-shape plan modelled on the U2 workload: two research tracks, one synthesis, one challenge, each with objective, expected evidence and the proposed U2 fixture limits as data. It writes progress checkpoints between steps and, when given earlier verified checkpoints, continues from the last one.

What keeps it away from storage and the network, stated at its real strength:

- It receives the listener address and its secret from a sanitised environment, an empty working directory and no storage path.
- The architecture check forbids the package from importing SQLite, the responsibility ledger, owner or configuration modules, any model or provider SDK, or any network client other than the standard HTTP client.
- At start, before planner code runs, the worker installs an audit hook that terminates the process on any SQLite connection, any file open under the application's data directory, and any socket connection to an address other than the listener.
- Where the harness has the privilege (Linux as root), it also runs the worker as an unprivileged user with no read permission on the store directory, and probes that an open fails.

The first three show that the worker *does not* and is given no means; only the fourth shows that it *cannot*. Operating-system isolation of worker hosts in general is left to the operations and computer slices.

### 4.7 Recovery cases

| Case | Outcome |
| --- | --- |
| Claim reply lost | Repeating the same command id returns the original attempt and fence. A different payload under the same id is a conflict. |
| Owner crashes between commit and reply | Same as a lost reply, for every worker command, after the worker claims again under the new incarnation and looks up the original id. |
| Two workers claim | One attempt; the other is refused. |
| Worker killed after a checkpoint | The checkpoint and attempt remain. After the lease lapses the owner closes the attempt (`lease_expired_fenced`); a second worker claims attempt 2, receives the verified checkpoint and continues from it. |
| The killed worker's twin continues with the old fence | Refused; canonical state unchanged. |
| Host sleeps longer than the lease | The lease may lapse; the attempt is then closed and replaced as in the killed-worker case. |
| Owner restarts mid-attempt | Attempt closed at startup (`owner_restart`); the worker's old fence is refused; it claims a new attempt and continues from verified checkpoints. Queued work is rediscovered from committed records. |
| Pause, cancel or revise mid-attempt | Attempt cancelled and fenced in the control's transaction; later worker commands refused. |
| Account disabled or removed mid-attempt | Next worker write refused; attempt closed (`account_access_lost`); no new claim. |
| Attempt limit reached | Assignment `blocked`, visibly. No further claim. |
| Evaluation window closes mid-attempt | The store is read-only; the attempt stays open in the final record and is shown with ownership `unknown`. |
| Registration file changed or missing | The owner refuses to start. Changing workers means a new evaluation store. |
| Pause then resume after a proposal is recorded | The proposal stands; no new attempt is offered. |
| Account read fails transiently | The worker command is refused as not applied; the attempt stays open. |
| Owner unavailable | The worker retries the same command ids; it has no other route. |

## 5. Evidence the slice must produce

With real processes and the real SQLite ledger, on the host named in the results (Linux for the kill cases; other hosts recorded as not run unless run):

1. Duplicate and lost claim replies, and an owner crash after commit, recover the original attempt.
2. Concurrent claimers cannot create two owners.
3. Stale fence, attempt, scope, control, instance or incarnation is refused; a write after lease expiry is refused.
4. Pause, cancel, revision and account removal during a handoff close the attempt and prevent new work.
5. A worker killed with `SIGKILL` leaves a durable checkpoint; the replacement attempt is linked, receives the checkpoint with a matching digest and continues from it.
6. An expired lease is shown as `expired` by reads, which never write; the owner's sweep or the next worker command commits the fence; after that the old holder is refused and the closure basis is recorded.
7. Owner restart closes old attempts before accepting worker commands; committed queued work is rediscovered; a commit made just before a crash is discoverable after restart.
8. The worker does not open canonical storage or any other socket (architecture check and audit hook), and, where run as an unprivileged user, cannot.
9. Credential separation: a worker signature is refused on user routes, a user token on the listener, an unsigned or replayed request on the listener; the worker rejects a listener that cannot sign.
10. A second ordinary user cannot read another user's handoff view; discovery reveals no scope content.
11. User controls meet their existing deadline while a worker issues commands at its maximum rate.
12. The listener starts only for a version 2 store, binds loopback only, reports a port conflict, and closes before the owner. A changed or missing registration file stops the owner from starting.
13. Pause and resume after a recorded proposal does not offer the work again; pause and resume mid-attempt reuses verified checkpoints.
14. The handoff view names the parent version it was read with; a transient account-read failure does not close an attempt.

Plus: the unchanged Slice 1 and companion suites; an older-client check that every existing response is byte-compatible; a browser run on desktop and Pixel 7 showing ownership, freshness and the proposal through a kill and replacement; and the exact `npm run check`.

Requirement coverage if the evidence is produced, all partial and for subordinate records only: D03 access, D05, D07; CAP-01 and CAP-04; LOCAL-W06, W07, W08, W09 (checkpoint reuse only) and the canonical-write half of W11; B-LR01 and B-LR03's display rule; GF-07 and GF-11; scenario F for the two new surfaces only. Not covered: LOCAL-W04, W05, W10, W12; CAP-02; GF-04; B-LR02's new-effect half and B-LR04 (need the dispatcher); every A, C, D, E scenario. Under S2-D3 C, fixtures FX-AGE-01, FX-AGE-02 and FX-AGE-04 are not satisfied by this slice. Fixture mapping: [N1 catalogue](../research/2026-11-15/failure-fixture-catalogue.md).

## 6. Risks

- **Second listener in the owning process.** A new socket and lifecycle. Started from the API lifespan, only for a version 2 store, and closed before the owner.
- **Two schema versions in one ledger module.** Version 1's expected schema stays byte-identical; the version is fixed at store creation.
- **Fence-on-expiry is safe only for owner-mediated kinds.** Recorded as a rule on the assignment kind (S2-D3 C) and in the owning contract.
- **Shared secret on one host.** Evaluation-grade; stated in the guide and results.
- **Browser polling for the handoff view.** Bounded by a registered interval; replaced by a push event when a protocol version is introduced.

## 7. What follows

1. Owner decides S2-D1 to S2-D5.
2. The file-level plan and inventory are finalised against those decisions and independently reviewed.
3. Owner approves the exact plan and gives a separate coding go-ahead.
4. Implementation with tests first, independent review, results record, then the next slice design (N3).

## 8. Disposition of the revision 1 review

| Finding | Disposition |
| --- | --- |
| C1 change event cannot work | Removed. Handoff rows are non-parent changes read through a new endpoint; the feed and parent row are untouched (4.2, 4.5). |
| C2 `rebind` contradicts D02 | Removed. Owner restart closes old attempts; a new attempt is claimed (S2-D3, 4.7). |
| C3 marker reissue destroys the store | Worker registration moved to a separate file outside the fingerprint (S2-D2, 4.1). |
| C4 S2-D3 option B mis-described, option missing | S2-D3 rewritten with three options; recommendation changed to C. |
| I1 `waiting` versus the lifecycle contract | Explicit clarification put to the owner in S2-D4; trade-offs rebalanced. |
| I2 protocol and old-client compatibility | No existing response or literal changes; one additive endpoint (4.1, 4.5). |
| I3 lease, clock, host sleep | Monotonic in-memory leases; writes refused after expiry (4.2, 4.3, 4.7). |
| I4 "cannot open storage" unproved | Claim restated by strength; unprivileged-user probe where possible (4.6, evidence 8). |
| I5 supervisor attestation is an assertion | Supervisor role dropped under S2-D3 C; requirements listed under option A. |
| I6 overstated coverage | Checkpoint reuse added; W04, W05, CAP-02, GF-04 removed from claims (5). |
| I7 discovery leak; F uncovered | Opaque handles; scope released at claim; F evidence added (4.3, evidence 10). |
| I8 starvation of user controls | One worker command at a time, smaller budget, latency evidence (4.4, evidence 11). |
| I9 token-free recheck is new code | Stated, with its deliberate difference from user commands (4.3). |
| I10 port squatter | Signed requests and responses; proxy claim corrected (S2-D1, S2-D2). |
| M1 to M7 | Proposal outcome defined; per-parent and storage bounds added; closed startup stated; expiry and race outcomes stated; evidence list extended and host named; listener placement and command id format stated. |

Re-review of revision 2 (same reviewer, approve with changes):

| Finding | Disposition in revision 3 |
| --- | --- |
| N1 registration file unpinned | Its hash is stored in the store and checked at start and on every operation; limits must equal code values; revocation is stated as ending the instance (S2-D2, 4.1). |
| N2 option C drops fixtures and relabels lease expiry | S2-D3 now says plainly that expiry leads to replacement under C, names the three fixtures it does not satisfy and the source of the mandate wording. |
| N3 resume re-runs completed planning | One assignment per scope version; resume requeues it with checkpoint reuse and never replans a recorded proposal; control effects on each status defined (4.2, 4.4). |
| N4 reads that write | Closure happens only in worker commands and an owner sweep; reads compute `expired` (4.3). |
| N5 view not tied to the parent | The view carries the parent's state and versions from the same read (4.5). |
| N6 account recheck too narrow | Full Slice 1 predicate set minus the token; definite denial and transient failure separated (4.3). |
| N7 signing and clock unspecified | Signed content, sequence rule and challenge stated; the sleep claim is withdrawn (4.2, 4.3, 4.7). |
| M2 storage budget | Own byte counter, checked before worker writes (4.2). |
