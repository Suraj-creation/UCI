# Slice 1 Responsibility Lifecycle Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `subagent-driven-development` or `executing-plans` to implement this plan task-by-task **only after explicit coding authorization**. No implementer dispatch, source edit, database operation, dependency/runtime installation or commit is authorized by preparing or reviewing this document.

**Goal:** Build an authenticated, persistent responsibility tracking workflow with guarded lifecycle controls, original-command recovery and a real HTTP/SSE browser view, then demonstrate it in an isolated local evaluation with interruption and scope tests.

**Architecture:** One optional process-owned service mediates one deployment-wide SQLite ledger on one dedicated database thread. The shared deployment arbitration boundary precedes canonical transactions and native identity/grant invalidators; all transactions end before HTTP/SSE output. This slice owns lifecycle records and blocked planning intents; it has no specialist, provider or computer execution path.

**Tech stack:** Existing Python 3.11–3.14, stdlib `sqlite3`, threading/queues/futures and platform file locks; existing FastAPI/Pydantic; existing Next.js/React, i18next, shared UI primitives and browser EventSource. Existing pytest, Node/Vitest and Playwright. **No new runtime package is proposed.**

**Spec:** [Approved formal design](../../design_draft.md), [slice-by-slice owner direction](../drafting/slice_by_slice_owner_direction_2026-11-07.md), [HTTP/SSE choice](../drafting/decisions/d08_http_reads_sse_changes.md), [preserved 81-row readiness assessment](../drafting/implementation_readiness_2026-11-07.md). The machine-readable [file inventory](slice_01_file_inventory.json) and this plan form one review candidate. The formal Detailed Implementation section incorporates their exact hashes.

**Review state:** Proposed Slice 1 plan, candidate 1, 2026-11-07. The new concrete slice bindings below are proposals for this review, not retroactive owner decisions. The writing-plans task format is used under EGM's design-only rule: exact contracts/schema obligations/test cases are specified, but production implementation code is not generated. Generic automatic-commit and execution-handoff examples do not apply.

## 1. Delivery boundary and review-significant bindings

This is the first reviewed implementation slice, not completion of the entire AVEN specification. Approval preserves every prior direction and leaves the remaining AVEN requirements visible. All later source work follows the file inventory; a necessary unlisted change must be added to the plan and reviewed, not improvised silently.

| Proposed Slice 1 binding | Concrete choice and reason | Cost / qualification limit |
| --- | --- | --- |
| Initial runtime | Explicit `evaluation-v1` profile in a new isolated runtime home, native authenticated synthetic accounts, one backend process, no reload; ordinary configured servers remain disabled by default | No production activation, real-user migration, PocketBase identity, cross-host takeover or data-loss/restore guarantee. The production activation gate remains closed until the outstanding governance/backup/support bindings are qualified. |
| Driver and SQLite work | Existing stdlib `sqlite3`, explicit transactions and one connection created/used/closed on one owned thread; no new driver dependency | Require linked SQLite **3.51.3 or newer**, rejecting earlier/backported builds in this initial support rule. Version alone is not runtime qualification. The current machine reports Python **3.12.10 / SQLite 3.49.1**, so real storage acceptance cannot pass here until a qualified interpreter is supplied. No check bypass or alternate driver is allowed. |
| Deployment ledger | `<DEEPTUTOR_HOME>/data/system/aven/responsibilities.sqlite3`, independent of current account/content paths; an adjacent lifetime lock and evaluation instance marker | Fixed owner-resolved path, no model/client pathname. Local retained NTFS or local POSIX filesystem only, under declared evaluation assumptions. Network/shared filesystems and manual snapshot replacement are unsupported. |
| Owner/public adapter | The existing single FastAPI process's `ApplicationContainer` owns the optional service and public HTTP adapter for this slice; future workers remain separately operated | This is an explicit proposed hosting binding for this evaluation slice. It is not a decision to move workers or the D11 memory owner into that process or support multiple backend owners. |
| Arbitration | One process-wide `ControlArbiter` backed by a thread `RLock`, private logical-operation context and one owner queue; native identity/grant writes enter the same G before their existing locks | The primitive is synchronization, not an authorization token. Native source integration is limited to participating code in the qualified single process. No claim that it fences another host/process or supplies a provider issuing hook. |
| Workspaces and accounts | Records and feeds are bound to authenticated native account UID plus validated content workspace ID; admin also sees only its own scope. Learner-policy accounts remain denied under existing surface rules | No account-global Task Board scoping exception and no automatic `chat` permission inheritance. Native account/policy changes are revalidated under G; external/manual writers and PocketBase coherence are not qualified. |
| UI | One `/responsibilities` route inside the existing workspace shell, selected record in the `responsibility` query parameter; one route-owned feed and explicit accept/controls/history | Existing AppShell/mobile behavior and Task Board remain unchanged. Navigation is driven by server availability, not LLM availability or permissive turn capability catalogs. |

These bindings are part of the proposed plan the owner reviews together. They are not permission to create the database now. A request to change one is a plan revision before implementation, not an implementer's undisclosed alternative.

### Scope that works at the end of the slice

- A verified owner reviews and accepts a tracking contract, receives one durable parent ID/receipt, and sees the same record/version after reload or supported process restart.
- The record shows **waiting for execution support**, with an immutable accepted scope and blocked durable planning intent. No automated work has started. Pausing, resuming to waiting, cancelling and revising work with expected-version guards are real server mutations.
- Cancelled work stays cancelled unless the owner explicitly reviews a new scope with reopening authority. Revision while paused preserves pause unless a distinct explicit resume flag is reviewed and recorded.
- Desktop and mobile views use the same HTTP commands/read models and authenticated SSE changes. Lost command replies recover by original ID; reconnect only repairs reads.
- Two ordinary native users and two workspaces cannot read/control one another's records, receipts or streams. Disabled/unavailable/unknown availability hides the entry and suppresses lifecycle traffic.

**Outside this slice, still required later:** specialist/assignment execution, claims/checkpoints, provider/computer/terminal effects, real isolated-computer C, exact external-action approvals/dispatcher qualification, shared money/resource reservations and settlement, standing admission/proactivity, memory/artifact publication, production retention/correction/deletion, coordinated backup/restore, full deployment qualification and complete U2/A-G/GF closure. They are not replaced with mocks or declared complete. No endpoint can set running/completed/partially_completed/failed in this slice.

## 2. Global constraints and controlled evaluation profile

1. Preserve D01-D14 and all follow-ups, the exact ten-state relation, immutable scope history, pause/reopening rules, original command identity, global G, mediated storage, WAL/FULL and current-auth requirements. Existing ordinary chat/learning/manual tasks and turn protocol `2.0` remain compatible.
2. `system.responsibility_lifecycle` defaults to `{mode: "off", profile: null}`. Supported modes are `off`, `inspection` and `evaluation`; unknown mode is unavailable. The runtime-settings normalizer must preserve and validate this nested setting. No ad hoc `.env` support, model/provider setting, auto-install or new application environment override is introduced. Profile/mode changes require restart. `off` opens no lifecycle directory/lock/DB; `inspection` opens the qualified existing instance for authorized reads/outcome lookup only and refuses new commands. Rollback disables admissions by choosing inspection, retaining access to obligations; it does not erase the ledger.
3. Inspection/evaluation mode requires an operator/test-harness-created `evaluation.json` in the deployment `data/system/aven` directory. It binds `profile: evaluation-v1`, instance/store UUIDs, explicit synthetic UID allowlist, expiry/inspection window and finite limits. The application does not generate it to opt itself in. Missing/malformed/out-of-window profile, native auth disabled, PocketBase enabled, device credential mode, unresolved principal, unsupported OS/storage, reload or multiple configured backend workers makes lifecycle unavailable without falling back to admin or a different store. Only 64-bit CPython on Windows/NTFS or Linux/local POSIX storage is proposed for this controlled evaluation; other hosts remain unqualified. Reject known network/UNC/symlink-redirection paths and require the declared local-storage qualification; a path check alone does not certify a filesystem.
4. The evaluation marker names the store identity. Existing marker plus missing/foreign/corrupt/incompatible ledger is a closed failure, not permission to create an empty replacement. A fresh marker may initialize one new store; retry after interrupted initialization must verify that same store identity. Manual restoration/cloning, stale file replacement, host/storage loss and production D14 recovery are outside this first-slice supported fault model. Explicit restore-required/mismatched-instance input stays closed. Do not claim detection of every undeclared filesystem rollback.
5. The SQLite preflight reads library metadata before opening storage. The current 3.49.1 runtime can exercise disabled/unsupported-start and pure tests; it cannot qualify real lifecycle storage. An implementation worker receives a path to a qualified interpreter as a required environment input. It must not monkeypatch version admission, silently skip the required storage acceptance run, install a substitute binding, or downgrade WAL/FULL.
6. All actual test/app/export processes start with `DEEPTUTOR_HOME` pointing at a new temporary evaluation directory **before imports**. The harness sanitizes inherited provider/auth/runtime secrets and sets only required OS/path variables plus explicit synthetic test configuration. It never reads the developer's real `data/`, `.env` or keys. `web/next.config.js` must honor explicit `DEEPTUTOR_HOME` for settings lookup; its default path remains unchanged.
7. The evaluation directory is test-owned. Its declared lifetime ends at harness teardown; it has no automatic production retention/deletion or backup task. Admission/receipt/change storage has finite fixture caps. A full/expired profile refuses new work truthfully; it cannot fake a committed pause or successful completion. No production rollout is authorized by slice acceptance.

**Fixed harness values, synthetic evaluation only:** write-profile lifetime 2 hours and inspection window a further 30 minutes, never extended by restart; request body 32 KiB; title 160 characters; outcome 4,000 characters; 1–20 criteria of at most 1,000 characters each; pending owner operations 32 total, at most 4 per UID, with 8 slots reserved for controls/original-disposition recovery; queue wait 2,000 ms; canonical transaction VM-work deadline 1,000 ms; SQLite busy timeout 0 with no automatic statement retry; snapshot cap 100 parents per scope and 256 KiB; history page 50 rows, maximum 100; change batch 50 rows/256 KiB; poll 250 ms; heartbeat 15 seconds; stream lifetime 5 minutes; at most 2 streams per UID and 32 total; client automatic reconnect maximum three attempts with 1/2/4-second controlled retry; ledger space stop 64 MiB, WAL stop 16 MiB, minimum free space 128 MiB; maximum 10,000 change rows and 20,000 command receipts per evaluation scope. These values live in the harness-generated profile, not production defaults. Missing bounds block startup. Expired writing can only reduce to bounded inspection until its existing window ends. OS suspension/blocked I/O does not become a guaranteed one-second completion: unfinished work keeps its ownership and execution remains closed/refused.

No automatic pruning is implemented. Reaching a storage cap or expiry may refuse a control if it cannot be durably recorded; the UI keeps the last committed state and displays the unconfirmed request. With no autonomous executor/effect path in this slice, there is no hidden forward action to keep running. Later resource-reserve/governance slices must provide their stronger production capacity/lifetime behavior before activation.

Metadata admission is necessary, not qualification of every later SQLite build. The fixed-build requirement follows the official [SQLite WAL-reset notice](https://www.sqlite.org/wal.html#walresetbug); [Python sqlite3 documentation](https://docs.python.org/3.11/library/sqlite3.html) describes the selected stdlib interface. No database was opened in planning. `ledger.inspect_sqlite_runtime()` returns metadata without connecting; owner passes that value into config validation, so config does not import/connect SQLite independently. General legacy-suite runs may report unqualified-storage cases skipped with their explicit prerequisite; the dedicated `--require-qualified-storage` run must fail instead of skip until the supplied runtime qualifies. A skipped storage/browser case is never slice acceptance.

The harness child-environment allowlist is PATH, SystemRoot, WINDIR, COMSPEC, PATHEXT, TEMP, TMP, USERPROFILE, APPDATA, LOCALAPPDATA, LANG and LC_ALL when required by the host. Set repository PYTHONPATH explicitly and add only the temporary DEEPTUTOR_HOME, PYTHONUNBUFFERED, PYTHONDONTWRITEBYTECODE, NEXT_TELEMETRY_DISABLED=1 and phase-owned loopback/test URL variables. Do not copy provider/auth secrets, arbitrary PYTHONPATH/NODE_OPTIONS or unrelated process overrides. Before starting Next, reject a worktree containing actual dotenv candidate files by existence check only; do not open/delete them or let the framework load them. Use a clean test checkout if such files exist. Package source/version files are not runtime settings.

## 3. Concrete domain and lifecycle contract

### Values and canonical request identity

Protocol is `responsibility-v1` / envelope `protocol_version: "1.0"`, independent of turn protocol. Models reject unknown fields, invalid UUID-typed parent/command/request identifiers, nonfinite numbers and unsupported enum values; numeric request fields are bounded integers, not floats. Existing account/workspace IDs are opaque validated UCI identities, including the empty default workspace ID, not newly forced UUIDs. Account UID, workspace, actor, source membership and owner incarnation come from trusted capture, never the body. UTC timestamps are server-generated RFC3339 strings; they are not concurrency guards. Unsupported protocol versions refuse; later compatibility changes require explicit version handling.

`ScopeInput` contains exactly `title`, `outcome`, ordered `completion_criteria`, and literal `execution_policy: "tracking_only"`. Strip leading/trailing whitespace from each text field before validation; preserve case, Unicode content and criterion order; empty criteria fail. No tools, providers, accounts, paid budget, proactive grant or execution flags are accepted. The local resource envelope is the finite evaluation profile, referenced by immutable instance ID and profile fingerprint in the accepted scope. The stored/output `AcceptedScope` additionally binds server-generated scope version, evaluation profile ID/fingerprint and expiry; clients cannot submit those authority fields. It grants no external action. The form displays tracking-only support and the evaluation/inspection expiry before acceptance.

`Admit` carries `request_id`, `scope` and `accept_tracking: true`. Other operations are `pause`, `resume`, `cancel` and `revise`, naming `responsibility_id` plus required `expected_record_version`, `expected_scope_version` and `expected_control_version`. `revise` carries the complete new scope and explicit booleans `resume_after_revision` and `reopen_cancelled`, default false. No target account/workspace selector is accepted in a command body.

Envelope: `protocol_version`, `command_id`, discriminated `command`. For a general command, canonical fingerprint is SHA256 over the validated command/operation and fixed expected preconditions using UTF-8 JSON with sorted object keys, compact separators and `allow_nan=False`; array order and text are preserved. The server calculates it. Immutable origin UID is bound separately. Admission also fingerprints the validated scope under `(UID, workspace_id, request_id)` so a new command wrapper cannot create a second parent. New command ID plus the same admission request/payload returns that same parent through a new original-command disposition; changed scope under the request ID conflicts.

Public UUID fields are canonical lowercase RFC4122-v4 strings, validated without a strict-Python-UUID-object coercion assumption; native UID/workspace strings keep existing identity syntax. Integers are bounded below SQLite's signed 64-bit overflow point and never wrap/reset. The command endpoint reads at most the configured body limit plus one byte from `Request.stream()` **before** full JSON/model parsing, rejects duplicate JSON keys and nonfinite JSON constants, then validates the strict command. It must not rely on untrusted Content-Length or let FastAPI parse an unlimited body first. Its OpenAPI requestBody explicitly references the exported CommandEnvelope schema, preserving generated request types despite the bounded manual read.

### Cross-file interfaces and DTO fields

All domain values below live in models.py; the API-only ResponsibilityProtocolDocument references them for export without a service-to-API import. UUID/body parsing remains strict as specified above. No additional runtime schema library is introduced.

| Value / interface | Exact fields or method contract |
| --- | --- |
| Availability | protocol_version, mode, enabled, available, read_only, reason, principal_id/workspace_id when verified, instance_id/store_epoch when available, evaluation_expires_at, inspection_until, tracking_supported, execution_supported=false. Unavailable identity fields are null, never a fallback principal. |
| ResponsibilitySummary | responsibility_id, title, state, blocker, record_version, scope_version, control_version, created_at, updated_at, last_seq, allowed_commands. |
| ResponsibilityDetail | protocol_version, record:ResponsibilitySummary, scope:AcceptedScope, history:HistoryEntry[], history_next_before:int-or-null. |
| Snapshot | protocol_version, instance_id, store_epoch, cursor, last_seq, records:ResponsibilitySummary[]. Cursor is opaque to the browser; explicit last_seq supports monotonic gap checks. |
| CommandResult | protocol_version, command_id, operation, outcome:applied-or-rejected, reason, record:Summary-or-null, scope_version, transition_ids, cursor/last_seq when present; duplicate is response metadata only and does not rewrite original stored result. |
| ChangeEnvelope / internal ChangeBatch | Envelope: protocol_version, event=responsibility_changed, cursor, seq, command_id, record:Summary. Internal batch: events[], head_seq, has_more, next_cursor. |
| HistoryEntry | transition_seq, from_state, to_state, scope_version, record_version, control_version, actor_id, command_id, reason, committed_at. |
| ActorProof / CheckedActor | Private server-only proof carries the verified native UID/workspace, original token for local revalidation, and captured trusted scope. Hide token from repr/log/DTO. CheckedActor is its current under-G source/profile/workspace validation result, never accepted from HTTP. |
| Pure lifecycle functions | validate_scope(ScopeInput)->ScopeInput; command_fingerprint(CommandEnvelope)->hex digest; admission_fingerprint(ScopeInput)->hex digest; decide_transition(current summary/current accepted scope/command)->MutationPlan. MutationPlan has the new accepted scope if any, ordered explicit history edges and final state/version/blocker/intent dispositions. It performs no I/O. |
| ResponsibilityOwner public port | async start()->None; async close()->None; async availability(ActorProof-or-null)->Availability; async command(ActorProof,CommandEnvelope)->CommandResult; async get_command(ActorProof,command_id)->CommandResult; async snapshot(ActorProof)->Snapshot; async detail(ActorProof,id,before,limit)->ResponsibilityDetail; async changes(ActorProof,cursor,limit)->ChangeBatch. Only its worker reaches private ledger methods. |
| Browser transport/model | api.ts exports getAvailability/postCommand/getCommandResult/getSnapshot/getDetail; stream.ts exports openChangeFeed; pending.ts exports savePending/listPending/clearPending/clearPrincipalPending. model.ts validates each generated DTO and applies monotonic snapshots/events; hook state never treats generated type casts as runtime validation. |

### Reachable first-slice transitions

All ten parent state names are represented in the domain and response schema; no old enum is repurposed. The implementation enforces the full approved relation and exposes only this slice's supported operations.

| Operation | Exact behavior |
| --- | --- |
| Admit | In one transaction create the parent/scope/request identity, record logical `proposed -> accepted -> waiting` history, create a blocked `plan_responsibility` intent with reason `execution_unavailable`, canonical view projection obligation and original applied disposition. The committed parent has scope version 1, record version 2 and control version 1. No outside reader observes the intermediate states; history preserves both edges. |
| Pause | From accepted/planning/running/waiting, commit paused, increment record/control versions and invalidate incompatible future authority; first-slice persisted records normally start waiting. Preserve scope. A new pause command against already paused is an explicit invalid-transition rejection, not a hidden second success. Same command ID returns original result. |
| Resume | Only from paused after current auth/versions/limits. Commit waiting with `execution_unavailable`, increment record/control versions and record resume authority separately. Never fabricate running or clear an unresolved authority failure. |
| Cancel | From an allowed nonterminal state commit cancelled, increment record/control versions and mark unsent planning/projection/delivery obligations withdrawn where applicable. Repeat with the same command recovers history; a new invalid transition is refused. No external cancellation call exists. |
| Revise paused | Append immutable scope version; keep paused and increment record/control versions. If explicitly reviewed `resume_after_revision=true`, record distinct revision and resume decisions/edges and end waiting after revalidation. |
| Revise waiting/accepted | Append scope, record allowed revision admission to accepted then waiting, preserve old history/IDs and advance versions for each committed logical edge. |
| Revise cancelled | Without `reopen_cancelled=true`, return `reopening_required` with no accepted-scope mutation; the user's draft remains local. With explicit reopening and new scope, record cancelled-to-accepted revision admission then waiting. Reopening does not reuse old approval/spend or silently revive old execution. |
| Unsupported execution/terminal operation | No public command type, router or background loop can claim work, issue effects, set running or certify completion. An incompatible stored record/schema/intent signals unavailable/upgrade-required, not an enum coercion or auto-reset. |

The accepted receipt explicitly says tracking is accepted and execution is unavailable. The form requires review of that consequence. This delivers a real lifecycle foundation, not the broader promised autonomous outcome; later workers must discover/revalidate the blocked durable intent through D07 and receive separately qualified authority.

## 4. Physical ledger, owner and source-ordering design

### Schema v1 in the single private ledger module

Only `ledger.py` imports `sqlite3` or opens canonical storage. Schema is created programmatically in that module after owner/runtime checks; no loose SQL/data file or new package-data rule is needed. Use explicit `BEGIN IMMEDIATE` for command transactions and bounded explicit read transactions for consistent snapshots/batches; `isolation_level=None`, `check_same_thread=True`, bound parameters, effective `foreign_keys=ON`, WAL and `synchronous=FULL` verified before commands. Disable automatic checkpointing and perform bounded PASSIVE checkpoints on the same owner thread between commands. Do not weaken settings, attach another database, or open another canonical connection to work around contention.

| Table | Required fields / keys / constraints |
| --- | --- |
| `store_meta` | Singleton schema version 1, store/evaluation UUIDs, stable feed epoch, active process incarnation, initialization marker, creation time. Verify SQLite `user_version` and schema/instance metadata agree. Later versions refuse downgrade. Ordinary intact restart changes process incarnation but preserves feed epoch/history. |
| `responsibilities` | Composite PK `(account_id, workspace_id, responsibility_id)`; unique admission `(account_id, workspace_id, request_id)` with immutable request fingerprint; state in exact ten-state set; current scope version, record/control versions, blocker, timestamps and profile reference. All identity components NOT NULL. Current-scope composite FK is deferred until commit. |
| `scope_versions` | Composite PK `(account_id, workspace_id, responsibility_id, scope_version)`; FK to same parent, exact normalized scope JSON/profile binding, author UID/command and accepted time. Immutable; no cascade/TTL deletion. |
| `command_dispositions` | PK `(account_id, workspace_id, command_id)`; immutable actor/operation/fingerprint/expected versions, applied or rejected disposition, canonical result/reference and committed time. Matching replay returns original facts under current permission; changed reuse conflicts. No client-session namespace. |
| `transition_history` | Parent-composite FK and PK plus monotonic per-parent transition number; from/to, scope/record/control versions, actor/command, reason and timestamp. State/current pointers, required history and disposition share the commit. |
| `planning_intents` | One original parent/scope planning intent, current blocked/withdrawn classification, original command and reason `execution_unavailable`. No polling worker or dispatch is started. |
| `projection_intents` | Stable parent/version/canonical-view obligation. In this slice the responsibility UI reads canonical state, so no external conversation/card write is claimed. No associated conversation is fabricated and manual Task Board stays independent. |
| `scope_heads` | PK `(account_id, workspace_id)` and scoped event sequence/head. The counter is not a deployment-wide public traffic counter. |
| `changes` | Composite PK `(account_id, workspace_id, seq)` with parent reference, committed final summary/version and command correlation. Exactly one event for each applied parent-mutating command, inserted with state/history/disposition/head in the same commit. Rejected/duplicate commands do not imply a new parent change; receipt lookup is independent. |

Integers have explicit nonnegative/version checks; JSON is produced from strict validated models. Deferred pointer integrity must hold at commit without disabling foreign keys. Duplicate admission/commands and expected-version checks are performed after write admission, before business mutation. A rejection has a durable disposition only if that refusal transaction committed. Disk/corruption/unsupported schema cannot be described as a durable rejection or missing successful history.

`ledger.execute` begins its write transaction before reading original command/admission identity and current parent/scope/version facts, calls the pure transition decision within that same transaction, then writes the entire result. An owner/UI pre-read is never the authoritative mutation decision. Authorization/body/unknown-scoped-object denials may return a truthful not-applied transport envelope without creating a canonical command receipt; they cannot be misreported as a committed refusal.

No assignment/action/approval/provider-money/memory-content table is implemented just to fill a future noun. Their later qualified schemas extend **this same canonical database**, not separate authorities. No resource grant or accounting guarantee is manufactured from the tracking-only envelope. Current slice resource bounds and event/receipt persistence are still enforced.

### Ownership and G

`ResponsibilityOwner` uses one dedicated worker thread and a finite FIFO request queue. Eight of 32 slots are reserved for lifecycle controls/original-outcome recovery; per-UID occupancy is four. A priority bypass, extra thread/connection or fallback store is forbidden. The worker alone creates/uses/closes the connection. Async HTTP cancellation does not cancel or release actual queued/running work: a `concurrent.futures.Future` tracks real completion and holds its slot until that completion. A not-yet-started expired request is proven not applied; once started, caller timeout is unknown until original disposition resolution.

A process registry also refuses a second live owner for the same normalized canonical path in the same process. The kernel lock covers participating owners in separate processes; stale metadata never authorizes acquisition.

A process registry refuses a second live owner for the same normalized canonical path in one process before native lock acquisition. It is not a substitute for the kernel lock between processes.

Startup order: validate disabled/profile/native identity/topology/OS/SQLite metadata; acquire a lifetime nonblocking native lock on the adjacent owner lock file; establish the matching store; verify integrity/settings/schema; record a fresh incarnation; become available. Windows uses `msvcrt.locking` over a retained byte-range handle; POSIX uses `fcntl.flock(LOCK_EX|LOCK_NB)`. A busy lock refuses the second owner regardless of stale PID/heartbeat. The lock remains held until the actual worker drains, connection closes and no canonical operation can complete afterward. An unconfirmed stop never permits takeover. The proof is limited to this controlled single-host canonical-only slice with no AVEN send routes; it is not D06-wide credential/remote fencing qualification.

G is a process-wide `ControlArbiter` in `arbitration.py`, containing an RLock, private thread-local operation context and bounded owner acquisition. It has no filesystem/database/provider operations. All canonical commands and current native source checks use it. Native `identity.py` user-store mutators and migration/normalization write paths enter G **before** `_USERS_WRITE_LOCK`; grant write/rollback paths enter G before `_grant_write_lock`. `set_role` receives the same read-modify-write ordering as the other mutators. Add `identity.read_current_native_record(user_id)` returning a detached validated existing record or no record, with an explicit storage error for malformed/unavailable input. It performs no migration, bootstrap merge or write; lifecycle access uses it instead of side-effectful `load_users()`. Absent, corrupt, disabled or changed records fail closed.

Resolve/check native source and workspace facts under G before beginning the canonical transaction; participating source writers cannot change them until G releases. No JSON/file publication or network wait is inserted into the canonical transaction. The workspace activity guard is retained only for the bounded local operation and closes before output.

Native source/profile/workspace reads happen under G before the canonical transaction begins. Participating source writers cannot intervene; no source file/network wait is inserted into the canonical transaction.

The supported current-source bridge is participating native file identity/grant code in this one process. Recheck native JWT expiry and current immutable UID, enabled/deleted status, role/preset and learning policy under G for each operation/batch. Existing native session/password semantics are preserved; password changes are not falsely advertised as global immediate JWT revocation. PocketBase, device credential sessions, auth-disabled admin fallback, manual/out-of-process identity writers and external revocation are unavailable for this evaluation slice. This is an explicit initial support restriction, not closure of later D06/D13 authentication requirements.

Auth's automatic request activity lease is skipped **only** for exact `/api/responsibilities/v1` and its slash descendants; similarly prefixed unrelated paths remain unchanged. Keep authenticated content-workspace resolution/conflicting-selector/archived-write checks. Each canonical operation/batch then takes G, installs the captured trusted user/scope, acquires the existing shared workspace activity guard, validates current workspace/archive/migration state, runs its bounded canonical transaction, and closes **both** DB transactions before returning/yielding network data. That prevents workspace archive/move races without holding the legacy activity SQLite transaction through SSE or acquiring it before G. An unavailable activity guard yields a bounded refusal, not admin/path fallback. Maintain the order G → native source locks as needed → workspace activity → canonical transaction; never wait for G while holding any of these inner locks.

Container startup/close integrates this optional owner, leaving turn services separate. Register responsibility cleanup before any later main startup await; startup failure must close/drain it. Normal close first closes admissions/streams, waits for actual worker completion, closes canonical connection, then releases native ownership. Cancellation/timeout cannot force-unlock a possibly active worker. Disabled/error state leaves legacy readiness/turn features functioning and responsibility availability truthful.

## 5. Exact HTTP, snapshot and SSE contract

All paths are under `/api/responsibilities/v1`, are separate from `/ws`, and use current trusted scope from existing cookie/Bearer auth plus workspace selector. `capture_actor` must require an actual verified context rather than `get_current_user()`'s local-admin fallback. For enabled data operations require native non-device JWT, current native UID and allowed evaluation profile membership; configured learning accounts retain default-deny. Admin has no cross-user override. Keep origins/cookies under the existing explicitly supported same-origin evaluation profile.

Use unique operation IDs `responsibility_v1_availability`, `responsibility_v1_commands_post`, `responsibility_v1_command_get`, `responsibility_v1_snapshot_get`, `responsibility_v1_detail_get`, and `responsibility_v1_events_get`. `ResponsibilityProtocolDocument` explicitly references every request/result/error/snapshot/detail/availability/change model, including SSE-only envelopes; the exporter merges that document and its definitions without changing turn protocol metadata. No second handwritten frontend type/schema is created.

| Method/path | Request | Response / behavior |
| --- | --- | --- |
| GET `/availability` | Authenticated context; no command | 200 `Availability`: `protocol_version`, `enabled`, `available`, `read_only`, safe `reason`, current `principal_id`, current `workspace_id`, `tracking_supported`, `execution_supported:false`, instance/store epoch only when applicable. Disabled mode requires no DB. Unknown/native-identity/config/runtime failure never becomes available. |
| POST `/commands` | Strict `CommandEnvelope` | 200 applied `CommandResult`, including original command ID, parent ID, immutable resulting versions/state and current event cursor. 409 known semantic conflict/rejection with its durable disposition when actually committed. Matching duplicate returns original result plus a transport `duplicate` indication without new mutation/event. |
| GET `/commands/{command_id}` | Current scope; no target-owner field | Current authorized original `CommandResult`; 404 `not_found` only after qualified intact-ledger/finished-owner inspection; unavailable/unfinished operation returns 503 `unknown`, not false absence. Cross-scope IDs also deny without existence disclosure. |
| GET `/snapshot` | Current scope | One bounded read cut returns `Snapshot`: `protocol_version`, instance/store epoch, scoped opaque cursor and at most 100 `ResponsibilitySummary` records, sorted by last change then ID. Scope-head and records are read in one transaction and detached before HTTP response. No partial snapshot is called complete. |
| GET `/responsibilities/{id}` | Current scope; optional `history_before` and `history_limit` (1–100, default 50) | `ResponsibilityDetail`: current full scope/summary, server `allowed_commands`, and bounded transition history with stable per-parent history cursor. Cross-scope unknown ID 404. No human accepted/result/assurance flags invented. |
| GET `/events` | Required opaque initial `cursor`; current scope; browser `Last-Event-ID` if present | Authenticated `text/event-stream`, finite lifetime/poll/batch/subscriber limits. Replay committed scoped changes after cursor; heartbeat comments carry no progress/authority. No DB transaction, workspace activity lease or G remains held while yielding/awaiting network. |

Transport error envelope is `{protocol_version:"1.0", error:{code, message, outcome, command_id?, current_versions?}}`; its outcome is `not_applied` or `unknown`, with no provider conclusion. A committed semantic rejection returns HTTP 409 with `CommandResult.outcome="rejected"` and its original reason; later authorized receipt lookup returns HTTP 200 carrying that same rejected result. Schema/body errors are 422/not_applied; absent/expired auth 401; denied source/profile/surface 403; missing scoped object 404; immutable command reuse or cursor-repair conflict 409/error envelope; unsupported/disabled/owner-busy/storage/queue or unfinished-operation state 503 with truthful outcome. A 503 after possible application is unknown. Do not reuse generic `ApiError.retryable` as safe-resend authority. Exact diagnostic IDs/content are scoped and redact credentials.

`ResponsibilitySummary` includes UUID, normalized title, state, blocker, record/scope/control versions, created/updated time, last change sequence and server allowed commands; no owner-selected permission field is accepted. `CommandResult` distinguishes applied/rejected, original operation and historical resulting summary, affected scope version, transition references and cursor. A replayed historical result can resolve uncertainty but must not roll back a newer UI version.

**Cursor:** base64url canonical UTF-8 JSON of `{v:1, store_epoch, account_id, workspace_id, seq}`. It is an opaque view cursor, not a secret or permission. Cap at 1,024 bytes; strict decode/schema and current scope/epoch/head bounds. Sequence is per account/workspace. Wrong scope denies; unknown epoch, malformed/ahead/otherwise unrecoverable cursor returns 409 `snapshot_required` before stream start. No automatic command is sent during repair. Since v1 does not prune events, a hole in retained canonical rows is a storage-integrity/unavailable condition, not silently ignored history.

On native EventSource reconnect, a valid `Last-Event-ID` takes precedence over the initial query cursor's sequence, with the same scope/epoch and no backward/ahead violation. A new EventSource after fresh snapshot has no inherited header. A change event is `event: responsibility_changed`, `id: <opaque committed cursor>`, JSON data with `protocol_version`, cursor and immutable committed summary/command correlation. A duplicate cursor is ignored; the next expected sequence applies; any gap triggers a read-only fresh snapshot and a new generation-fenced stream. After stream-start access loss, emit only a non-sensitive `access_lost` control event where possible and close; missed closure/transport failure still leads to current-auth snapshot recovery.

The owner revalidates current access before each detached event/snapshot batch. Revocation stops later batch acquisition; already authorized/in-flight read bytes cannot be recalled. This bounded read-disclosure contract is not a claim of provider/kernel-byte current-authority fencing or D13 cross-surface approval qualification. Client principal/workspace changes synchronously clear old data and ignore all old-generation HTTP/SSE callbacks.

Before streaming, subscribe capacity and cursor validation complete without canonical acceptance. Response headers use `Cache-Control: no-store, no-transform`, `Content-Encoding: identity`, `X-Accel-Buffering: no`; disconnect closes subscription capacity, never the responsibility. No long-lived credentials are placed in cursor URLs. D07 work polling is not implemented through this client feed.

## 6. Browser behavior and command recovery

The public `principal_id` is the raw verified native UID; browser recovery ownership is `user:` plus that UID, matched against the existing server-resolved recovery principal. Scope keys encode the UID/workspace tuple, not ambiguous concatenated client strings. A mismatch or unresolved principal clears data and closes the stream before any new lifecycle traffic.

Use existing `FeaturePage`, shared Button/Dialog/Field/InlineAlert/EmptyState/Skeleton/StatusChip and AppShell; no new design system or UI dependency. The new nav entry is `Responsibilities`, no LLM requirement and no learner `surfaces` grant. Availability must resolve to available for the verified principal/scope before navigation or data traffic. Unknown/off/error remains hidden; direct page shows a safe reason and retry, with no command/stream.

`/responsibilities?responsibility=<uuid>&dt_workspace=<current>` shares the existing workspace shell. The list and detail/history are one responsive workspace; on mobile use a vertical list/detail flow and existing back navigation, not a second app. A local form reviews title/outcome/criteria and prominently states: **Accepted for tracking; automatic execution is not available in this slice.** The accept button is `Accept and track`. After applied admission, show `Waiting — execution support unavailable`; a live connection/spinner never means working.

Allowed controls come from server state and remain server-enforced. Pause/resume/cancel use confirmation, current versions and one stable command ID. Revision retains the draft on conflict; paused revision's default is stay paused. Explicit resume/reopening checkboxes are separate, unchecked decisions with their scope/version consequences shown. No completion/running control is rendered. History labels distinguish acceptance, waiting blocker, pause, resume, cancel, revision and reopening without deleting older scope.

The new pending module uses **sessionStorage only**, keyed by verified recovery principal plus workspace. Store at most eight minimal `{command_id, request_id?, target_id?, operation, created_at}` records per scope; no goal/criteria/token/credential or broad payload. A storage failure/cap is explicit and blocks another submission until recovery, rather than pretending reload recovery is guaranteed. Set pending before network submission. IDs use `crypto.randomUUID`, or RFC4122-v4 bytes from `crypto.getRandomValues`; unavailable cryptographic randomness blocks submission, with no time/Math.random fallback. Resolve only by the same original command/disposition; aborted request/5xx/disconnect remains unresolved. On reload inspect that ID without resubmitting. Known original success/rejection or qualified not-applied result clears pending; unknown lookup retains a visible unresolved request. If no saved payload exists after a proven non-admission, the user can deliberately create a new reviewed request; nothing reconstructs/resends it automatically. Logout/principal change removes the previous principal's feature-owned pending keys and clears memory without deleting server obligations or touching unrelated browser storage.

SSE is route-owned and scope-fenced, not mounted in TaskBoardRuntime or global ChatRuntime. A stale HTTP snapshot/reply cannot overwrite newer versions. A scope revision event invalidates selected detail until the matching-or-newer detail read arrives; controls stay disabled during that mismatch. Reconnect/gap uses reads only. Current user/workspace changes close streams and clear the old principal's in-memory state; pending metadata is never shown or recovered under another principal. Navigation cleanup, unmount and stream expiration release capacity.

Do not run two reconnect loops. A surviving EventSource uses its native Last-Event-ID path; error attempts are counted and capped by the evaluation profile. A gap, access-loss event, failed current-availability probe or explicit snapshot repair closes that instance before a new source is created. After the three controlled failures, show stale/unavailable with a manual read-only Retry action. No error/reconnect handler resubmits a lifecycle command.

The [locale contract](slice_01_locale_contract.json) supplies the proposed EN/ZH key/value set; the same lifecycle keys must exist in EN/ZH/DE/PL/FR/UK. Implement labels, placeholders, explicit tracking/execution distinction, empty/error/offline/unknown states, version conflict, review/reopening/resume copy, history and accessible names. Translate all six languages; do not rely on partial fallback to pass the slice. Existing locale audits remain authoritative. Raw user text is rendered escaped as text, not executed/unsanitized HTML.

## 7. Unified file inventory

The table generated here from `slice_01_file_inventory.json` is the **only implementation file list**. `create` means absent at this planning baseline; `modify` means an existing checked path; `delete` is empty. Generated contracts have owning generator commands, never handwritten changes. Planning artifacts/receipt/current-state metadata are produced now; they are not permission to edit the approved plan during implementation. The implementer creates the separate results record listed below and retains plan/decision identities.

| ID | Action | Exact repository path | Task | What changes and why |
| --- | --- | --- | --- | --- |
| F001 | create | `deeptutor/services/responsibility/__init__.py` | T1 | Inert package; no import-time owner, DB or provider construction |
| F002 | create | `deeptutor/services/responsibility/arbitration.py` | T3 | One process-wide G, ordered source-update context and private operation ownership |
| F003 | create | `deeptutor/services/responsibility/models.py` | T1 | Strict versioned domain values, commands, receipts, snapshots and change envelopes |
| F004 | create | `deeptutor/services/responsibility/config.py` | T3 | Disabled default, evaluation profile, finite bounds and runtime qualification |
| F005 | create | `deeptutor/services/responsibility/access.py` | T3 | Explicit native principal/scope capture and current revalidation without admin fallback |
| F006 | create | `deeptutor/services/responsibility/lifecycle.py` | T1 | Pure transitions, immutable revision rules and server-side canonical fingerprints |
| F007 | create | `deeptutor/services/responsibility/ledger.py` | T2 | Sole private SQLite connector, schema v1, atomic commands, reads and cursor batches |
| F008 | create | `deeptutor/services/responsibility/owner.py` | T3 | Lifetime OS lock, dedicated DB thread, bounded queue, safe drain and owner incarnation |
| F009 | create | `deeptutor/services/responsibility/stream.py` | T4 | Bounded detached SSE batches, current access, cursor repair and disconnect cleanup |
| F010 | create | `deeptutor/api/contracts/responsibility_protocol.py` | T4 | HTTP transport contracts and exported SSE protocol document over domain values |
| F011 | create | `deeptutor/api/routers/responsibilities.py` | T4 | Six additive v1 HTTP/SSE endpoints using only mediated owner methods |
| F012 | modify | `deeptutor/app/container.py` | T3 | Construct/start/close optional lifecycle owner without changing turn authority |
| F013 | modify | `deeptutor/api/main.py` | T4 | Mount router and guarantee responsibility cleanup on startup failure and shutdown |
| F014 | modify | `deeptutor/api/run_server.py` | T3 | Reject enabled lifecycle evaluation with reload or configured multiple backend workers |
| F015 | modify | `deeptutor/api/routers/auth.py` | T3 | Exact lifecycle-prefix activity exemption; retain auth, scope and archived-workspace rules |
| F016 | modify | `deeptutor/multi_user/identity.py` | T3 | G-before-identity-lock around account-store invalidators; strict existing-record snapshot helper |
| F017 | modify | `deeptutor/multi_user/grants.py` | T3 | Order grant writes/rollback under G before existing grant lock |
| F018 | modify | `deeptutor/services/config/runtime_settings.py` | T3 | Preserve nested responsibility_lifecycle opt-in configuration through normalization |
| F019 | modify | `deeptutor/api/contracts/export.py` | T4 | Merge responsibility SSE/document schemas; retain turn protocol bytes |
| F020 | modify | `.importlinter` | T1 | Forbid lifecycle package imports of API, app and effectful executors |
| F021 | modify | `scripts/check_architecture.py` | T1 | Enforce private ledger ownership and restricted lifecycle effect imports |
| F022 | modify | `tests/architecture/test_import_boundaries.py` | T1 | Exercise forbidden import and direct canonical-storage ownership violations |
| F023 | modify | `tests/services/config/test_runtime_settings.py` | T3 | Disabled defaults, explicit nested profile preservation and fail-closed invalid config |
| F024 | modify | `tests/runtime/test_run_server_memory_mode.py` | T3 | Enabled topology/reload rejection while default-disabled launcher stays compatible |
| F025 | modify | `tests/api/test_canonical_route_surface.py` | T4 | Add six v1 routes while preserving required and retired legacy routes |
| F026 | create | `tests/responsibility/conftest.py` | T1 | Isolated fixtures and explicit qualified-storage acceptance option |
| F027 | create | `tests/responsibility/test_lifecycle.py` | T1 | State guards, pause-preserving revisions, reopening and canonical fingerprints |
| F028 | create | `tests/responsibility/test_ledger.py` | T2 | Schema, scoped keys, atomic admission, original dispositions and consistent snapshots |
| F029 | create | `tests/responsibility/test_owner.py` | T3 | Native ownership, queue cancellation, unfinished-driver cleanup and process restart |
| F030 | create | `tests/responsibility/test_access.py` | T3 | Two ordinary users, current identity/grants and archive/source invalidation ordering |
| F031 | create | `tests/responsibility/test_http.py` | T4 | HTTP validation, versions, loss recovery, structured errors and disabled availability |
| F032 | create | `tests/responsibility/test_stream.py` | T4 | Snapshot/feed correlation, cursors, gaps, reauthentication and detached DB lifetimes |
| F033 | create | `tests/responsibility/test_integration.py` | T4 | Container startup failure, main wiring, activity exemption and source/default-off regressions |
| F034 | create | `tests/responsibility/test_runtime_profile.py` | T3 | Unsupported SQLite/topology/profile/path rejection without opening a database |
| F035 | create | `tests/responsibility/evaluation_app.py` | T7 | Controlled ASGI assembly using actual auth, lifecycle and Task Board adapters |
| F036 | create | `scripts/verify_responsibility_slice.py` | T7 | Qualified-runtime preflight and sanitized temporary-home acceptance runner |
| F037 | create | `web/app/(workspace)/responsibilities/page.tsx` | T5 | Thin Suspense route using responsibility query selection within current workspace shell |
| F038 | create | `web/features/responsibilities/model.ts` | T5 | Runtime DTO parsing, allowed actions and monotonic snapshot/change reconciliation |
| F039 | create | `web/features/responsibilities/api.ts` | T5 | Scoped HTTP calls and original-command lookup with structured uncertainty |
| F040 | create | `web/features/responsibilities/stream.ts` | T5 | Credentialed EventSource lifetime, cursor handling and read-only recovery |
| F041 | create | `web/features/responsibilities/pending.ts` | T5 | Principal/scope-owned minimal sessionStorage command metadata and reload recovery |
| F042 | create | `web/features/responsibilities/useAvailability.ts` | T5 | Fail-closed server-owned availability shared by nav and direct page |
| F043 | create | `web/features/responsibilities/useLifecycle.ts` | T5 | One route-owned scope-fenced snapshot/detail/feed/control state |
| F044 | create | `web/features/responsibilities/ResponsibilitiesPage.tsx` | T5 | Accessible responsive list/detail/history and honest tracking-only state |
| F045 | create | `web/features/responsibilities/ResponsibilityForm.tsx` | T5 | Explicit accept/revise contract review with preserved draft and no automatic submission |
| F046 | create | `web/features/responsibilities/ResponsibilityControls.tsx` | T5 | Version-bound pause/resume/cancel/reopen confirmation and conflict handling |
| F047 | modify | `web/components/sidebar/nav-entries.ts` | T5 | Add non-LLM lifecycle entry without granting learning-policy visibility |
| F048 | modify | `web/components/sidebar/SidebarNav.tsx` | T5 | Filter entry by verified native principal and server availability before layout resolution |
| F049 | modify | `web/locales/en/app.json` | T6 | Lifecycle copy and accessible names |
| F050 | modify | `web/locales/zh/app.json` | T6 | Translate identical lifecycle keys |
| F051 | modify | `web/locales/de/app.json` | T6 | Translate identical lifecycle keys for strict locale parity |
| F052 | modify | `web/locales/pl/app.json` | T6 | Translate identical lifecycle keys for strict locale parity |
| F053 | modify | `web/locales/fr/app.json` | T6 | Translate identical lifecycle keys without relying on partial-locale fallback |
| F054 | modify | `web/locales/uk/app.json` | T6 | Translate identical lifecycle keys without relying on partial-locale fallback |
| F055 | modify | `web/playwright.config.ts` | T6 | Dedicated responsibility desktop/mobile projects; exclude from unrelated default audit project |
| F056 | modify | `web/next.config.js` | T7 | Honor explicit DEEPTUTOR_HOME for evaluation settings without changing default paths |
| F057 | modify | `web/contracts/schema/openapi.json` | T4 | Generated response and SSE document schemas; never hand edit |
| F058 | modify | `web/contracts/generated/api.ts` | T4 | Generated typed lifecycle API contracts; never hand edit |
| F059 | modify | `web/tests/sidebar-defaults.spec.tsx` | T6 | Visibility-aware new-entry expectations and saved order compatibility |
| F060 | modify | `web/tests/learner-navigation.spec.tsx` | T6 | Keep lifecycle hidden for learning-policy accounts |
| F061 | modify | `web/tests/sidebar-prefetch.spec.tsx` | T6 | Deterministic disabled availability and preserved prefetch behavior |
| F062 | create | `web/tests/next-config-runtime-home.test.ts` | T7 | Check isolated settings path and unchanged legacy default path |
| F063 | create | `web/tests/responsibility-model.test.ts` | T5 | Runtime validation, version monotonicity, cursor and operation guards |
| F064 | create | `web/tests/responsibility-api.spec.ts` | T5 | Scope, cookies, stable command identity, original outcome lookup and pending storage |
| F065 | create | `web/tests/responsibility-sync.spec.tsx` | T5 | Controlled stream duplicates, gaps, delayed reads, principal switch and cleanup |
| F066 | create | `web/tests/responsibilities-page.spec.tsx` | T6 | Form, history, controls, unavailable/disabled gate and honest waiting state |
| F067 | create | `web/tests/fixtures/responsibilities.ts` | T5 | Typed deterministic lifecycle fixtures shared by browser unit/render tests |
| F068 | create | `web/tests/e2e/responsibility-lifecycle.audit.ts` | T7 | Actual controlled backend/SQLite lifecycle on desktop and mobile; no provider calls |
| F069 | create | `docs/responsibility-lifecycle-evaluation.md` | T8 | Qualified runtime, isolated evaluation, startup/shutdown and acceptance instructions |
| F070 | create | `spec/backend/services/responsibility.md` | T8 | Own all new lifecycle service files and actual supported fault/operation boundary |
| F071 | create | `spec/backend/api-responsibilities.md` | T8 | Own v1 endpoints, authentication, response/disposition and stream semantics |
| F072 | create | `spec/web/features-responsibilities.md` | T8 | Own lifecycle feature route/state/transport and exact UX behavior |
| F073 | modify | `spec/README.md` | T8 | Add implemented slice navigation without rewriting historical source snapshot claims |
| F074 | modify | `spec/FILE_MANIFEST.md` | T8 | Register three new owning contracts and linked slice evidence |
| F075 | modify | `spec/backend/services/index-c.md` | T8 | Register responsibility service boundary |
| F076 | modify | `spec/backend/api-index.md` | T8 | Register additive lifecycle router and actual method/path inventory |
| F077 | modify | `spec/backend/api-main.md` | T8 | Describe owner startup cleanup and router lifecycle integration |
| F078 | modify | `spec/backend/core-app.md` | T8 | Describe optional container-owned lifecycle facade independently of turns |
| F079 | modify | `spec/backend/api-auth.md` | T8 | Document targeted activity exemption and unchanged legacy auth behavior |
| F080 | modify | `spec/backend/multi-user.md` | T8 | Document native identity/grant barrier integration and evaluation scope |
| F081 | modify | `spec/backend/services/config.md` | T8 | Document disabled opt-in and restart-bound evaluation profile |
| F082 | modify | `spec/backend/api-contracts.md` | T8 | Document generated responsibility SSE/HTTP schemas and turn compatibility |
| F083 | modify | `spec/web/app-features-index.md` | T8 | Register lifecycle feature and its owning contract |
| F084 | modify | `spec/web/app.md` | T8 | Register additive responsibilities query route |
| F085 | modify | `spec/web/components-sidebar.md` | T8 | Document availability and learning-policy visibility |
| F086 | modify | `spec/web/contracts.md` | T8 | Document generated v1 DTO/event ownership |
| F087 | modify | `spec/web/i18n-locales.md` | T8 | Document lifecycle keys in all six locales |
| F088 | modify | `spec/web/tests.md` | T8 | Document lifecycle node/render/browser test boundaries |
| F089 | modify | `spec/web/tooling.md` | T8 | Document dedicated browser projects and isolated settings path |
| F090 | modify | `spec/tests/backend-tests.md` | T8 | Document lifecycle fixtures, qualified-storage gate and acceptance command |
| F091 | modify | `spec/egm/persistent-personal-agent/requirements_traceability.md` | T8 | Append scoped slice evidence without declaring full CAP/GF closure |
| F092 | modify | `spec/egm/persistent-personal-agent/acceptance_plan.md` | T8 | Append first-slice assertions and explicit remaining A-G obligations |
| F093 | modify | `spec/egm/persistent-personal-agent/workflow_state.md` | T8 | Record actual implementation/review/test state after later authorization |
| F094 | modify | `spec/egm/persistent-personal-agent/README.md` | T8 | Link implemented slice evidence and retain remaining AVEN scope |
| F095 | create | `spec/egm/persistent-personal-agent/implementation/slice_01_results.md` | T8 | Record actual later commands, environment, failures, results and unqualified scope |

## 8. Task sequence and exact verification expectations

Tasks are dependency-aware pieces of one slice. Within each task, define the named failing assertions, run their targeted checks under the isolated harness, implement only listed files, then rerun and inspect results. No automatic Git commits are included. Tests below are future assertions, not runs performed during planning. Schema/export/app imports and all real DB work occur only after coding authorization and within the temporary evaluation boundary.

### T1 — Pure contract, transitions and architectural boundary

**Files:** every T1 row in the unified inventory. **Consumes:** approved lifecycle/identity contracts. **Produces:** strict models and pure `validate_scope`, `command_fingerprint`, `admission_fingerprint`, `decide_transition` values; forbidden-import/storage boundary checks.

- [ ] Define `test_admit_contract_is_tracking_only`, `test_nonfinite_extra_fields_and_forged_scope_are_refused`, `test_same_canonical_payload_has_stable_digest`, `test_changed_expected_versions_change_command_digest`.
- [ ] Define `test_paused_revision_preserves_pause`, `test_revision_plus_resume_records_distinct_edges`, `test_cancelled_revision_requires_reopen`, `test_execution_and_completion_commands_are_unrepresentable`.
- [ ] Extend architecture fixtures: new service cannot import API/app/TurnEngine/tools/providers; direct `sqlite3` use in this package is allowed only in ledger.py, and application adapters cannot access its raw connection.
- [ ] Run isolated model/architecture assertions; implement exact models/transition semantics, then verify invalid transitions and immutable/replay behavior. Do not add execution workers or new parent states.

### T2 — Atomic private ledger and durable view cuts

**Files:** every T2 row; consumes T1 models/decisions. **Produces:** private `SQLiteLedger.open`, `execute(actor, command)`, `command_result`, `snapshot`, `detail`, `changes_after`, `checkpoint`, `close`, callable only by owner thread under declared context.

- [ ] First write `test_effective_wal_full_fk_and_schema_gate`, `test_composite_refs_cannot_cross_scope`, `test_admission_bundle_and_history_are_all_or_nothing`.
- [ ] Write `test_duplicate_admit_across_new_command_wrapper_returns_one_parent`, `test_reused_request_or_command_with_changed_binding_conflicts`, `test_original_receipt_survives_lost_reply_and_later_version_changes`.
- [ ] Write `test_conflicting_control_cannot_clear_newer_pause`, `test_snapshot_and_head_share_one_read_cut`, `test_change_insert_and_parent_mutation_commit_together`, `test_rejected_or_duplicate_command_does_not_mint_change`.
- [ ] Under a qualified interpreter run storage tests with `--require-qualified-storage`; implement schema v1 and complete transaction methods. Inject exceptions before/after each bundle component and commit/reply cuts; verify full rollback or original committed facts.
- [ ] Verify unsupported/corrupt/foreign/higher-version store refuses rather than creating/resetting data. All DB handles close before returned DTOs reach HTTP/stream code.

### T3 — Qualified owner, current native access and safe lifecycle integration

**Files:** every T3 row; consumes T1/T2 and existing container/auth/config sources. **Produces:** `ResponsibilityOwner.start/close/availability/submit/read`, private current-actor capture/revalidation, global `ControlArbiter` and explicit disabled/evaluation qualification.

- [ ] Write `test_disabled_mode_opens_no_lock_or_db`, `test_unsupported_sqlite_fails_before_connect`, `test_missing_foreign_or_out_of_window_profile_unavailable`, `test_multiple_workers_reload_pb_device_or_auth_disabled_is_unavailable`, `test_inspection_preserves_outcomes_and_refuses_new_commands`, `test_evaluation_expiry_never_extends_on_restart`.
- [ ] Write actual native two-process `test_second_owner_refuses_even_with_stale_pid`, `test_crashed_owner_releases_native_lock_then_preserves_records`, `test_shutdown_does_not_release_lock_before_real_db_thread_ends`.
- [ ] Write queue/cancellation tests: `test_cancelled_http_await_keeps_actual_command_slot`, `test_queued_expired_request_is_not_applied`, `test_running_timeout_is_unknown_until_original_result`, `test_control_capacity_is_reserved_and_bounded`.
- [ ] Write `test_current_native_deleted_disabled_role_or_learning_policy_denies`, `test_missing_context_never_becomes_admin`, `test_admin_cannot_address_other_uid`, `test_identity_and_grant_updates_order_with_canonical_commit`.
- [ ] Write `test_g_precedes_source_activity_and_canonical_transaction`, `test_archive_or_pending_workspace_recovery_refuses_mutation`, `test_exact_route_exemption_keeps_legacy_activity_behavior`.
- [ ] Implement owner thread/lock/config/access and current source writer wrappers. Integrate optional container field; ensure partial owner start, later main startup failure, cancelled shutdown and legacy runtime close error leave no unsafe unlocked worker.
- [ ] Preserve old auth/session semantics and native source errors; lifecycle does not grant a new learner surface or borrow LLM capability access. Re-run existing config/launcher and identity/grant/scope regressions under isolated fixtures.

### T4 — HTTP/SSE application path and backend-owned export

**Files:** every T4 row; consumes the owner API, T1 domain and six-path contract. **Produces:** typed HTTP responses, detached event batches, structured uncertainty and generated browser contracts.

- [ ] Write HTTP assertions for all six endpoints, strict protocol/version/body guards, three expected versions, native current auth/scope, off/unavailable behavior, archived scope and original result lookup.
- [ ] Write `test_disconnect_after_commit_returns_original_result`, `test_stream_query_header_cursor_precedence`, `test_wrong_scope_epoch_ahead_or_malformed_cursor_requires_read_only_repair`, `test_retained_event_hole_is_unavailable`.
- [ ] Write `test_sse_yield_holds_no_g_db_or_activity_lease`, `test_permission_expiry_or_revoke_stops_next_batch`, `test_stream_capacity_and_disconnect_cleanup_do_not_cancel_parent`, `test_no_queue_or_retry_op_can_issue_effect`.
- [ ] Mount actual adapters and map domain errors exactly; configure response models and merge the SSE protocol document into export. Run the export only in the harness's isolated default-off runtime.
- [ ] Generate OpenAPI and api.ts with the repository generators; verify **turn-protocol schema and generated turn files remain byte-identical**, and no lifecycle model imports API adapters from domain/services.

### T5 — Scoped browser state, original-command recovery and visible lifecycle

**Files:** every T5 row; consumes generated DTOs and canonical v1 contract. **Produces:** one workspace-bound browser feature with server-owned availability, runtime validation, deterministic reconciliation and no automatic action resend.

- [ ] First write model/API assertions: malformed DTO rejects, lower record/scope versions cannot overwrite state, replay resolves the receipt without rolling back view, cookies/current workspace are preserved, stable IDs survive unknown replies, pending storage contains no payload/credentials.
- [ ] Write sync assertions for initial snapshot/feed race, duplicate/gap/foreign epoch, HTTP detail stale after revision, old-generation callbacks, unavailable principal and stream capacity release.
- [ ] Implement runtime parsers and exact read-only repair state machine, pending sessionStorage and single route-owned EventSource. Never use Task Board normalizers or generic retryability as correctness logic.
- [ ] Implement the tracking form/list/detail/history/controls with existing shared components and truthful waiting labels. Guard drafts and explicit resume/reopening decisions; no external-action/running/completed UI is rendered.
- [ ] Implement availability gating in shared navigation before layout resolution. Keep existing layout/AppShell/workspace-scope/chat/Task Board implementations unchanged. Route selection stays in a scoped query URL and remains reloadable on mobile.

### T6 — Locale, navigation, rendered controls and browser project wiring

**Files:** every T6 row; consumes T5 feature and fixtures. **Produces:** accessible EN/ZH/DE/PL/FR/UK views and dedicated desktop/mobile lifecycle projects without broadening unrelated audit suites.

- [ ] Write rendered cases for explicit tracking-only review, waiting after acceptance, version-bound controls, pause-preserving revision, explicit cancelled reopening, preserved draft on rejection/unknown, and no data/command/feed while unavailable.
- [ ] Update sidebar defaults/saved order/prefetch/learner tests with explicit availability fixtures. A feature shipped later must still merge into custom navigation correctly.
- [ ] Add the same lifecycle translation keys to all six app.json files and verify parity/audit/accessibility names. Preserve English fallback behavior for unrelated partial locale keys.
- [ ] Add `responsibilities-desktop` and `responsibilities-mobile` projects selecting only the new lifecycle acceptance file; exclude that file from generic ui-audit to avoid an accidental extra execution mode. Do not change existing turn/EPUB project scope.

### T7 — Controlled acceptance runner and reproducible restart evidence

**Files:** every T7 row; consumes completed adapters/features and an explicitly supplied qualified interpreter. **Produces:** a temporary evaluation app/runtime and actual first-slice acceptance evidence, not provider/full-platform qualification.

- [ ] The runner accepts `--phase model|storage|http|contracts|browser`, optional `--qualified-python`, and `--check` for contract verification. Preflight unsupported runtime before any DB creation for storage/http/browser phases; no auto-install, version override or substitute driver.
- [ ] Create a new temp runtime and native auth configuration before any app import. In a sanitized bootstrap subprocess bound to that home, create one synthetic bootstrap admin, two ordinary native users and two content workspaces using current code; record their real generated UIDs in the harness-owned marker/caps before starting the owner. Build the controlled ASGI app from **actual** auth/lifecycle/Task Board routers and owner objects, not a fake ledger/controller. Compatibility with full main/container startup is tested separately in T3/T4.
- [ ] Spawn every test/app/export process with the explicit temp home and a sanitized environment. The browser phase runs the existing frontend against this controlled real backend; loopback free-port/instance checks must prevent accidentally targeting a developer service. Honor explicit runtime home in Next settings lookup and test its unchanged default behavior.
- [ ] Browser case logs in user A, accepts/pauses/revises/resumes/cancels/reopens, reloads and compares IDs/versions/history on desktop/mobile. It uses the real temporary SQLite/HTTP/SSE path, not mocked success responses. User B cannot read/control/subscribe to A; manual Task Board remains independent. Assert no `/ws`, provider, agent or computer execution from this flow.
- [ ] Minimal surrounding shell runtime/capability responses may use explicitly labelled disabled fixtures in the browser test. Auth, Task Board and every `/api/responsibilities/v1` request remain real controlled backend routes; intercepting lifecycle commands/reads/SSE is forbidden. This fixture does not qualify the entire legacy application or external providers.
- [ ] Stop the first owner, restart on intact retained temp storage, reauthenticate/reload and verify original receipts, pause/cancel, scope revisions and feed continuity. Inject lost reply and startup/driver faults through controlled test hooks. No raw external effect or universal stale-restore claim is made.
- [ ] Teardown stops app/threads, closes browser/processes, releases native owner lock and removes only the known test-owned temp directory after verifying its resolved path. Never delete a supplied runtime home, real data or arbitrary derived path. Save actual outputs to the results record.

### T8 — Contract updates, scope accounting and review handoff

**Files:** every T8 row. **Consumes:** actual implementation and test outcomes, not this planning turn. **Produces:** owning contracts, evaluation instructions and the exact slice results/remaining-requirement ledger.

- [ ] Update each listed owning contract/index to the implemented behavior; preserve historical source-snapshot claims and append clear Slice 1 deltas. Register new service/API/web contracts and generated ownership.
- [ ] Record real test commands, versions/limits/cut points, failed/skipped cases and all environmental blockers in `slice_01_results.md`. No green claim from a skipped storage/browser case or model-only run.
- [ ] Append first-slice mappings to traceability/acceptance without marking full A-G, U2, CAP-01-10 or GF closed. Explicitly retain all later capabilities and missing production qualification.
- [ ] Update workflow/README only with actual reviewed implementation state. Preserve exact prior design/plan/approval receipts; no stage/commit/push without separate explicit authorization.
- [ ] Present code, plan deviations and actual acceptance evidence for slice review. Do not start Slice 2 or enable real-user production operation automatically.

## 9. Later authorized verification commands and passing criteria

Run these through the isolated harness/temporary runtime as specified; they were **not run while planning**. PowerShell must invoke the selected interpreter by its explicit executable path; `--qualified-python` is an input path, not a shell command string. `$qualifiedPython` below is the required operator-supplied path to that interpreter, validated by the harness before a database is opened; it is not an unresolved implementation choice or an application environment override.

| Check | Command / exact expectation |
| --- | --- |
| Pure/domain and architecture | `python scripts/verify_responsibility_slice.py --phase model` → new pure/unsupported/default-off tests plus `tests/architecture/test_import_boundaries.py`; no DB required. |
| Storage/owner acceptance | `python scripts/verify_responsibility_slice.py --phase storage --qualified-python $qualifiedPython` → qualified preflight, then `pytest tests/responsibility/test_ledger.py tests/responsibility/test_owner.py tests/responsibility/test_access.py --require-qualified-storage -q`; no required skip, one canonical store/owner, original outcomes verified. |
| HTTP/SSE/integration | `python scripts/verify_responsibility_slice.py --phase http --qualified-python $qualifiedPython` → `pytest tests/responsibility/test_http.py tests/responsibility/test_stream.py tests/responsibility/test_integration.py --require-qualified-storage -q`. All six routes, original outcome and closed-transaction assertions pass. |
| Backend compatibility | In the same isolated harness environment run `pytest tests/services/config/test_runtime_settings.py tests/runtime/test_run_server_memory_mode.py tests/api/test_canonical_route_surface.py tests/multi_user/test_identity_and_paths.py tests/multi_user/test_grants_and_settings.py tests/multi_user/test_learning_surface_map.py tests/services/workspace/test_data_scope.py -q`. Native-source, learning-policy and legacy activity behavior must remain compatible. |
| Contract regeneration/check | `python scripts/verify_responsibility_slice.py --phase contracts` performs isolated `python scripts/export_frontend_contracts.py` then `npm --prefix web run contracts:generate`; `--check` performs their check modes. Expected only openapi.json and generated/api.ts change; turn-protocol artifacts remain unchanged. |
| Frontend focused | In `web`: `npm run test:unit -- tests/responsibility-api.spec.ts tests/responsibility-sync.spec.tsx tests/responsibilities-page.spec.tsx tests/sidebar-defaults.spec.tsx tests/learner-navigation.spec.tsx tests/sidebar-prefetch.spec.tsx`; then `npm run test:node` (all Node tests; runner does not forward file arguments). |
| Frontend full required checks | `npm --prefix web run check:fast` → contract, architecture, type, Node/Vitest, lint and locale checks all pass. `python scripts/check_architecture.py` passes from root. No new dependency or architecture waiver. |
| Actual browser acceptance | `python scripts/verify_responsibility_slice.py --phase browser --qualified-python $qualifiedPython` launches controlled real backend/frontend and runs `npx playwright test --project=responsibilities-desktop --project=responsibilities-mobile`. No provider/agent/computer call, fake canonical controller or skip. |

Broad legacy suite failures must be reported and attributed from evidence; they cannot be silently ignored or claimed pre-existing without a baseline check. All required dedicated and regression test paths are exact in this plan; no regression discovery is delegated to the implementer as an acceptance shortcut.

### Acceptance gates

The slice is implementation-complete only when the listed new files/changes exist, code review finds no unlisted/unauthorized behavior, all required dedicated storage/HTTP/browser cases actually pass under a named qualified runtime, applicable legacy/default-off and generated-contract checks pass, and the owner can inspect the actual first-slice workflow/results. The current local SQLite 3.49.1 is a disclosed prerequisite failure, not a reason to weaken the gate. Coding authorization and production activation are separate decisions.

## 10. Full AVEN preservation and plan self-review

| Approved obligation | Slice contribution | Still retained later |
| --- | --- | --- |
| D01/D03, T1/T2, CAP-01 | Durable scoped admission, versions/controls, receipts and same-store intent/change bundle | Full planning/assignment/action schemas and all qualified execution/accounting bundles |
| D02/D05/D07, CAP-04 | Intact local process restart and recoverable blocked planning intent | Separately operated workers, claims/checkpoints, actual execution recovery and canonical polling qualification |
| D06/global G, DOM/HND cases | Canonical/native source ordering, no AVEN issuing route, truthful failure/cleanup | Real actual-hook, clock/permission/credential/egress and per-adapter qualification; no full B-LR02/provider claim |
| D08/D13, CAP-06/08 | HTTP/SSE tracking views and guarded owner controls | Consequential action approval surfaces, other-channel/native parity and complete G/D qualification |
| D09/D10, CAP-02/07 | No standing/external action authority; finite evaluation storage/queue bounds | Parent/grant/account resource reservation, workers, proactive occurrence/matching/attention and recovery spend |
| D11/D12/D14, CAP-03/09 | Separate owners preserved; no real memory/blob/production lifecycle activation | Publication, correction/deletion, retained-copy governance, consistent backup/restore and live artifact delivery |
| U2, LOCAL-W01-20, A-G, GF-01-12 | Scoped foundational evidence only, with ordinary-user and restart checks | Entire three-resource workload, actual isolated computer C, complete common acceptance, independent review and historical finding dispositions |

Author self-review before presenting this plan must verify the complete inventory against actual paths, map every contract field and task interface consistently, remove unresolved implementation placeholders, verify no new runtime dependency or automatic Git action, and distinguish proposed new slice bindings from already approved decisions. The current plan is not a completed independent Goldfish review. The [source evidence](slice_01_source_evidence.json) retains backend/web source receipts and actual metadata observations. Record documentation/path/self-review checks in the [plan verification](slice_01_plan_validation_2026-11-07.json).

## 11. Review and authorization boundary

Review this exact Slice 1 plan, file inventory and proposed runtime/API/source-ordering bindings as one scoped Detailed Implementation candidate. Requested changes produce a new candidate before implementation. Prior complete AVEN design bytes remain preserved and the slice-by-slice direction does not waive later requirements.

The next gate is approve this scoped plan as the reviewed design baseline or request revisions. No production code, SQL/schema file, app import/export/test, database connection, runtime install, provider/account operation, activation, stage/commit or deployment is performed by this planning deliverable. After review, implementation requires the owner's explicit go-ahead and the qualified-runtime input for actual storage acceptance. No execution-method question or automatic coding step is substituted for the requested plan review.
