## Read-only technical investigation

UCI can retain its application, conversation, coordination, memory and task-board foundations. The inspected implementations supply useful turn-level mechanisms, but they do not establish the approved responsibility contract. The Technical Plan should describe common logical contracts, then leave storage placement and execution architecture as explicit owner decisions.

This report follows the owner’s current Q1–Q3 organization. These are connected questions, not proposed subsystem boundaries.

### Q1 — Responsibility, Canonical Data and Ownership

**Existing implementation**

- `TurnApplicationService.start_turn` resolves workspace context before obtaining a store/runtime. Submission deduplication runs only when the selected store exposes callable `reserve_submission` and `submission_turn`. Its digest excludes session/workspace IDs; the SQLite reservation separately validates those bindings. Preference/dependency updates occur after `runtime.start_turn`, so the complete application operation is not one storage transaction. Sources: `deeptutor/app/service.py`, `_submission_digest`, lines 22–31; `start_turn`, 112–200.
- `SessionStoreProtocol` defines conversation, turn, message and event operations. `TurnRepository.transition_turn` accepts optional expected status and fence, but no expected record version. Submission reservation/replacement, resource reservations, effect intents and exact-action approval are not part of this protocol. Sources: `deeptutor/services/session/protocol.py`, 85–127, 149–258.
- SQLite has concrete transaction mechanisms worth reusing. `_reserve_submission_sync` uses `BEGIN IMMEDIATE` to bind request identity/digest/workspace to a conversation, creating that conversation in the same transaction when necessary. `_begin_turn_sync` separately serializes active-turn admission, inserts the turn and binds its submission. A partial unique index restricts active turns per session. These are **request-identity reservations**, not parent-budget reservations or a durable dispatch outbox. Sources: `deeptutor/services/session/sqlite_store.py`, 1184–1235, 1459–1586; `_migrate_turn_runtime_columns`, 629–664; `_connect`, 1123–1139.
- SQLite `_transition_turn_sync` performs expected-status/fence checks inside `BEGIN IMMEDIATE` and increments `state_version`. It does **not** accept an expected `state_version`; the counter is not a version-based command CAS contract. Fence checks compare with the token saved on that turn, not with the current coordinator lease. `_append_turn_events_sync` similarly checks the stored token when supplied and rejects differing payloads at an existing sequence within its transaction. Sources: same file, 1688–1759, 1761–1877.
- PocketBase is materially different. `begin_turn` reads existing turns and then creates a record. `transition_turn` reads/checks status and token, then sends an ordinary update. `append_events` reads the token and existing events, then creates missing event records individually. No server-side conditional update or encompassing transaction is expressed in these client calls. The selected reads cannot establish what deployed server hooks/indexes might additionally enforce. Event content is truncated to 10,000 characters; event-read exceptions return `[]`. Sources: `deeptutor/services/session/pocketbase_store.py`, 1250–1327, 1450–1504, 1650–1772. Method names and protocol conformance therefore cannot establish parity.
- Scope identities already exist. `StoreScope.cache_key` includes backend, resource and owner; PocketBase’s resource incorporates workspace. `RuntimeRegistry.get` keys runtimes by that scope; the lifecycle derives a coordination namespace from it. Provider-created PocketBase stores reject cross-account ambient reuse and reinstall captured workspace context. SQLite factories cache by resolved database path. Sources: `deeptutor/services/session/scope.py`, 10–55; `deeptutor/app/container.py`, 37–60; `deeptutor/services/session/turns/lifecycle.py`, 44–55; `deeptutor/services/session/pocketbase_store.py`, 51–66, 126–167; `deeptutor/services/session/sqlite_store.py`, 4689–4711.
- Task Board has a separate account-owned SQLite authority for manual cards, workspace assignments and conversation links. Card states are `todo/doing/done`; mutations use `BEGIN IMMEDIATE` and increment board revision, but `update` does not require an expected revision. `context_text` explicitly labels card content user-authored reference data. The factory resolves an account-level database independently of the selected workspace. This is valuable existing behavior, not outcome admission or evidence-based parent completion. Sources: **single file** `deeptutor/services/task_board.py`, 17–74, 96–152, 202–236, 247–291, 372–437.
- Learned memory has process-local per-path `asyncio.Lock`s, read/modify/write operations and a singleton facade. It has no expected-document-version argument in the inspected write operations. Paths resolve from current context or an explicit memory-path override. `atomic_write_text` writes a temporary file and replaces the destination; its fsync helper warns and continues on fsync failure. This supports complete-file publication, not cross-process lost-update prevention, multi-file transactions or unconditional disk durability. Sources: `deeptutor/services/memory/store.py`, 69–74, 107–193, 195–258, 310–325, 432–439; `deeptutor/services/memory/paths.py`, 28–45, 63–66; `deeptutor/services/file_io.py`, 27–47, 111–130.

**Reuse / extend / new logical contracts**

| Classification | Technical Plan treatment |
|---|---|
| Reuse | Trusted account/workspace context, scoped repository resolution, conversation/turn/message IDs, replay cursors, existing manual Task Board and learned-memory interfaces. |
| Extend | Explicit store capability reporting; guarded command versions; parent/assignment/attempt links; idempotent conversation/task-card projections; memory writer/conflict discipline and derived-data provenance. |
| Genuinely new logical contract | Accepted responsibility and immutable scope revisions; ten-state controller transitions; durable dispatch eligibility/outbox; aggregate allowance reservations/settlement; effect and approval records; version-bound assurance/delivery; coordinated restore. “New logical contract” does not imply a separate service or database. |

**Unranked responsibility-store/ownership options**

These options are independent of native execution versus computer/platform adapters. UCI remains the sole responsibility authority in every option.

| Option | Mechanism | Trade-offs and failure conditions |
|---|---|---|
| Extend a qualified existing scoped SQLite repository | Responsibility records, versions, allowances, approvals, effects and outbox share one database transaction. Conversation admission can participate only through an explicit combined operation using that same database. | Reuses current transaction machinery and scoped placement. Couples responsibility migration/backup to conversation storage and workspace lifecycle. PocketBase conversation deployments need an explicit support rule. Fails qualification if filesystem/deployment/restore cannot meet the declared durability or concurrent-writer boundary. |
| UCI responsibility ledger independent of conversation backend | One qualified repository owns canonical responsibility commands and their outbox. Existing SQLite/PocketBase conversations and Task Board receive idempotent projections or links through durable projection intents. | Avoids requiring equal conversation-store capabilities. Adds projection lag, reconciliation and consistent-restore work. Fails if a conversation/card becomes a competing authority, or cross-store operations are presented as atomic without a recovery protocol. The repository may remain embedded; a new service is not inherent. |
| Qualified transactional server-backed repository | UCI controller calls scoped server-side command endpoints providing uniqueness, transactional multi-record changes, expected-version CAS and fencing. This could extend an existing server backend only after its actual implementation is qualified. | Supports shared authority across hosts but adds server/schema/deployment dependencies and authenticated command design. Current PocketBase client methods are insufficient evidence. Fails if the deployment cannot enforce conditional mutations, restore epochs or atomic approval/reservation/effect/outbox changes. |

Owner decisions remain: canonical placement, supported conversation/store combinations, acknowledgement durability, migration/restore ownership, retention and deletion policy. None is selected here.

### Q2 — Bounded Execution and Architectural Alternatives

**Existing implementation**

- `RuntimeCoordinator` covers turn/leader leases, live events, commands, recovery IDs and health. Its event publication API takes no lease/fence. It contains no aggregate resource-reservation or effect-approval operation. Sources: `deeptutor/runtime/coordination/protocol.py`, 10–71; `types.py`, 12–50.
- `MemoryCoordinator` serializes lease operations within one process using an `asyncio.Lock`; its fence counter, known-turn set, events and command deduplication are in memory. A new coordinator starts those structures empty. `health()` reports whether it was closed, not useful execution progress. Sources: `deeptutor/runtime/coordination/memory.py`, 16–56, 58–112, 142–172, 255–259.
- Redis uses Lua to acquire/renew/release leases and increments a Redis fence key. Lease expiry creation uses Redis `TIME`; expired-ID scanning uses the client’s `time.time()`. Event publication enforces sequence/payload identity, not current lease authority. Command deduplication/streams have configured retention. Redis persistence, failover and counter-restoration guarantees were not inspected or exercised. Sources: `deeptutor/runtime/coordination/redis.py`, 16–122, 218–260, 278–411.
- Current request preparation acquires a coordinator lease, then separately writes the durable turn, publishes a session event and creates an `asyncio` execution task. This is not an atomic durable dispatch/outbox commit. Failed admission releases the lease. Sources: `deeptutor/services/session/turns/request_preparer.py`, 733–795, 880–929.
- `_coordinate_execution` polls commands and renews leases; renewal failure or coordination exceptions set `lease_lost` and cancel the coroutine. This is useful cooperative shutdown, but these methods alone do not enforce a non-bypassable check at every external mutating send. Sources: `deeptutor/services/session/turns/lifecycle.py`, 228–303.
- Application cancellation acknowledges command acceptance, including duplicate command IDs; it does not mean the owner has finished teardown. `cancel_turn_and_wait` separately observes terminal status and lease release. These acknowledgement meanings must remain explicit in responsibility controls. Sources: `deeptutor/app/service.py`, 371–426.

**Option-neutral proposed interfaces and consistency boundaries**

These are logical ports with required semantics, not proposed classes/services to implement immediately.

1. **`accept_responsibility(auth_scope, request_id, payload_digest, accepted_scope)`**  
   Atomically establish canonical parent identity, immutable accepted scope, initial record version and durable dispatch eligibility/outbox. Same scoped key/payload returns the same receipt; a different payload conflicts. Return acceptance only after the qualified commit.

2. **`apply_control(command_id, expected_record_version, expected_scope_version, decision)`**  
   Validate trusted actor/policy and the approved transition relation; atomically record the decision, increment record version, invalidate incompatible queued work/approvals and fence replaced authority. Duplicate commands return the original disposition; stale commands do not apply to a changed action.

3. **`claim_assignment(...)` / `renew_authority(...)`**  
   Establish one canonical eligible attempt with changing authority and a declared clock/expiry model. Store and coordinator may share or bridge this mechanism, but the protocol must explain serialization, failures between them and restart/restore fencing. Neither an observer nor an old worker gains authority from a live stream.

4. **`reserve_allowance(...)` / `settle_usage(...)`**  
   Atomically reserve qualifying worst-case consumption against the parent total before dispatch; include retries, replacements, polling, monitoring, computer time, storage, notifications and a finite recovery reserve. Lease expiry does not refund unknown cost. Scope revision does not erase consumption or outstanding reservations.

5. **`prepare_effect(...)` / `authorize_handoff(...)` / `record_effect_observation(...)`**  
   Persist exact action identity/version/digest, account, target/audience, grants/policy/preconditions and reconciliation key. The authorization boundary must serialize against current parent control/scope, authority and approval revocation. In one qualified consistency boundary, consume any one-time approval, validate/associate the allowance reservation, record the attempt and authorize the durable handoff.  
   **Do not** implement this as an unrestricted worker checking a lease and later sending through reusable credentials. The concrete gate/sender protocol must make fresh mutating sends from stale authority impossible. Its process/service placement remains open.

6. **`ingest_contribution(...)` / `publish_artifact_version(...)` / `record_delivery(...)`**  
   Require current scope/envelope and attempt identity; preserve rejected/late contributions. Parent validation separately records mechanical checks, substantive review, human acceptance and agreed delivery evidence. Delivery has its own durable identity and effect certainty.

Network calls occur outside database locks. Consequently a crash after authorization/handoff remains potentially dispatched. Outbox delivery is retryable scheduling, not proof of remote send-once behavior. Receipt lookup or qualified provider idempotency reconciles that ambiguity; it does not replace current-authority enforcement.

**Implications for all three execution alternatives**

- **Native bounded execution:** existing engine/tools remain usable contributions, but every supported mutating route needs the same gate, inherited envelope, accounting and receipts.
- **Narrow computer adapter:** add scoped computer/session identity, action receipts, isolation/credential/egress enforcement and takeover state; remote persistence does not supply UCI approval or outcome authority.
- **Bounded external platform:** map remote jobs/attempts, grants, allowances, artifacts and cancellation through a versioned adapter. Remote success is an observation for UCI validation. Reject independent remote certification of the same parent outcome.

No alternative is ranked. Qualification must test a fresh, different stale-worker action as well as duplicate-send recovery; provider idempotency can mask the latter while leaving the former unsafe.

### Q3 — Recovery, Security and End-to-End Assurance

**Existing implementation and limits**

- `TurnRecoveryService.recover_once` enumerates coordinator-expired IDs. `_recover_turn` publishes worker-loss error/DONE, copies coordinator events to the repository and transitions the active turn to retryable `failed`; it does not reconstruct assignments or automatically continue an outcome. Missing turns are not globally acknowledged until the owning repository is found. Sources: `deeptutor/runtime/coordination/recovery.py`, 25–101.
- The application’s unowned-turn reaper uses a different order: transition to failed, append events, then best-effort live publication. These are separate operations, not one canonical state/event transaction. Sources: `deeptutor/app/service.py`, 458–569.
- After a memory-coordinator restart, its known-turn set is empty while durable active turn rows may survive. The inspected background recovery path scans coordinator IDs rather than `list_nonterminal_turns`; request-driven reclamation provides another path. A responsibility-recovery design therefore needs durable work discovery independent of an intact ephemeral coordinator index. Sources: `memory.py`, 16–29, 90–96; `recovery.py`, 25–31; SQLite’s available `list_nonterminal_turns`, 1670–1686; application reaper above.
- `TurnEventJournal.publish` is live-first and buffers durable writes; `flush_terminal` flushes and copies the live tail; `replay` detects differing duplicate envelopes. A bounded search through `deeptutor/app`, `runtime` and `services/session` found its definition/export, but no instantiation. The inspected active lifecycle implements its own buffering. Do not describe the helper class as proof that every runtime uses its implementation. Sources: `deeptutor/runtime/coordination/journal.py`, 15–94; `deeptutor/services/session/turns/lifecycle.py`, 655–795.
- Lifecycle publication reaches the coordinator before durable batching. Local subscriber DONE waits for flush, while coordinated readers can observe the live publication first. The executor flushes the prefix, separately transitions status, publishes DONE and flushes again. Therefore neither live frames nor turn status/event writes form a universal single atomic ledger commit. Sources: `lifecycle.py`, 655–702, 723–795; `deeptutor/services/session/turns/executor.py`, 1204–1221.
- The application subscriber replays durable events then tails coordinator events, deduplicates sequences and preserves completed post-DONE metadata while leased. Its observer path does not claim ownership. The local lifecycle subscriber has a distinct initial branch that synthesizes DONE for any non-running status when no local execution exists, including queued/waiting input; it must not become a responsibility-state interpretation. Sources: `deeptutor/app/service.py`, 248–344, 358–369; `lifecycle.py`, 402–437, 519–561.
- Shutdown/cancellation preserve partial output best effort; lease-loss cancellation deliberately avoids further publication/persistence. Those behaviors preserve useful turn evidence but do not demonstrate effect reconciliation or parent closure. Sources: `executor.py`, 1254–1348, 1440–1457.

**Proposed recovery/security invariants**

- Canonical responsibility changes and their audit/replay/outbox records need a declared atomic commit boundary. Distinguish committed sequence/version from provisional progress events. A live progress message cannot certify acceptance, effect success or completion.
- Recovery discovers accepted work from durable records, validates current stop state/scope/grants/allowances, establishes new authority, reconstructs dispatch and reconciles possibly dispatched effects before replacement.
- Pause/cancel/revision prevent new forward dispatch; restart never supplies resume permission. Late receipts and bounded authorized reconciliation append evidence without reopening terminal work.
- Scope every command, claim, callback, event subscription, evidence/artifact lookup and delivery by trusted owner/workspace. Model-supplied owner fields and compatibility local-admin fallback are not authentication.
- Memory keeps learned context separately from task/effect authority. Select one write owner or a tested cross-process version/conflict protocol; track derived-memory references for correction/deletion and audience changes.
- Task Board stays a manual planning authority. Explicit adoption creates a responsibility link/receipt. Projection failure may produce a stale card, never a second execution owner or permission to duplicate admission.
- A restore must cover responsibility versions, authority epoch, allowances/consumption, approvals, pending effects/delivery receipts and evidence/artifact versions, or declare reconciliation gaps. Fence the old execution authority before enabling restored work. An absent receipt in an older backup is not proof that an external action did not occur.

**Required future failure/restore evidence**

| Case | Evidence required |
|---|---|
| Duplicate/conflicting admission; crash before/after acceptance commit | One scoped receipt, visible payload conflict, durable dispatch discoverability, no execution from unaccepted state. |
| Concurrent claims/reservations; delayed stale worker | One canonical owner; total bounds hold; old finalization and a fresh different mutating action are refused. |
| Approval double reply, expiry, revision, revocation or consumption crash | Exact version/account/target binding; one consumption; changed action refused; uncertain handoff reconciled without granting a new send. |
| Coordinator loss/restart, clock skew, lost expired-ID index | Durable work discovery; explicit availability/freshness; no authority from stale health; specified lease/clock behavior. |
| Partial event batch, sequence conflict, PocketBase failure mid-batch | Committed prefix is distinguishable from missing/unavailable data; replay cannot manufacture canonical acceptance/completion. |
| Provider applied action but response was lost | Original intent, attempt and reservation retained; qualified receipt lookup/idempotency or explicit waiting decision; no blind retry. |
| Cancel/pause plus late effect/result | No new forward work; known in-flight effects disclosed; late observations retained without implicit resume. |
| Two ordinary users, forged IDs, revoked workspace/audience | Reads, callbacks, approvals, source credentials, artifacts and delivery remain isolated; no privileged fallback. |
| Cross-process memory writes/correction/deletion | Lost-update/conflict behavior established; provenance and derived copies accounted for under stated retention limits. |
| Consistent backup/restore, migration and downgrade | Old authority fenced; reservations/unknown effects preserved or reconciled; imports stay inert; older workers cannot reclaim unsupported records. |

These requirements follow the approved contracts in `execution_and_security.md`, lines 5–59, 100–116, 134–150, and `concepts_brief.md`, 56–105. The frozen overview retains them as future evidence and owner choices at lines 44–87. `requirements_traceability.md`, 42–61, explicitly leaves all historical GF obligations open.

### Read and verification limits

Inspected the requested concept/security/traceability documents and frozen overview; relevant architecture/session/coordination/memory/task-board contracts; all of application service/container, session protocol/scope, coordination protocol/types/settings/journal/recovery/memory, lifecycle, memory store and Task Board. SQLite, PocketBase and Redis were selectively read at the cited symbols/ranges; additional selected reads covered request preparation, executor terminal/cancellation paths, session factories, memory paths and file publication.

This was static source inspection using file reads and bounded text searches. No production edits, report file, application imports, runtime-data/secret reads, network calls, service starts, tests, builds or commits were performed. Deployed database schemas/hooks, storage hardware, Redis persistence/failover and provider behavior remain unverified. **No runtime test passed in this investigation. All A–G, LOCAL-W and GF obligations remain unpassed/unclosed; no architecture was selected.**