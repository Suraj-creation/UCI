# Responsibility v1 HTTP and SSE

Implementation contract, 2026-11-12. Owns `deeptutor/api/routers/responsibilities.py` and `deeptutor/api/contracts/responsibility_protocol.py`; [service](services/responsibility.md), [browser](../web/features-responsibilities.md), [evaluation](../../docs-for-user/responsibility-lifecycle-evaluation.md).

## Private study review pilot

`/api/study-reviews` uses the existing native actor proof and workspace selector. An operator-confirmed adult account/workspace pair and an approved model are required. All responses that project protected review data use private, no-store caching. A read repeats source access and the pinned selection check. A confirmed withdrawal returns its limited title and status. An unknown or revoked scope withholds the item.

`GET /api/study-reviews/{id}/guided?revision=N` rechecks the exact saved review and its source before returning the current guided state. `POST` to the same path accepts a revision, state version, and one action. Answer and check submissions take 3,000 characters at most. A due check exposes the question with identity and timing metadata. Comparison exposes only the saved reference for that question. Withdrawn, expired, and out-of-scope reviews return 404. A stale command returns 409 unless it exactly repeats the immediately preceding accepted action.

| Method | Path | Result |
| --- | --- | --- |
| GET | `/availability` | Read eligibility and whether new reviews can be accepted. |
| GET | `/source` | Eligible persisted messages on the requested conversation branch. |
| POST | `/preview` | The exact selected-source digest and default review brief. |
| POST | Root | Serialize one private acceptance with the original command ID and source digest. Replays resolve the same revision. Conflicting reuse and a stale digest return 409. |
| GET | `/offers/{offer_id}?version=N` | Read the brief for an active visible Study Suggestion. Return its exact learning label, source link, current digest and default criteria. |
| POST | `/offers/{offer_id}` | Accept with the original command ID, offer version, source digest, title and criteria. Recheck the offer and source before admitting through the private review owner. |
| GET | Root | Origin status items or eligible Ready items when `ready_only=true`. |
| GET | `/commands` or `/commands/{command_id}` | Owner/workspace-scoped original dispositions. An authenticated lookup with confirmed absence returns `receipt_missing`. |
| GET | `/{id}?revision=N` | Redacted status or that exact protected result revision. |
| GET | `/{id}?revision=N&include_custody=true` | Exact revision and its private custody status. |
| GET | `/{id}/guided?revision=N` | Read the current question, comparison, or later check on that saved revision after checking the exact pinned source. |
| POST | `/{id}/guided` | Apply one versioned guided-review action to the exact revision. Advance past the final comparison to schedule a later private check when the pilot and review remain current through the due time. |
| POST | `/{id}/action` | Versioned completion, partial acceptance, change request, retry, or stop. |
| GET | `/{id}/download?revision=N` | Markdown for the requested live and authorized revision. |

Chat and Inbox use the same resource identity. The API keeps the draft checkpoint, model references, and usage outside user result responses.

The opt-in detail returns only `id`, `revision`, `custody: {state, expires_at}`, and `review`. The deadline is the finite Unix timestamp in seconds stored at admission and shared by all revisions. `available` includes the existing exact detail as `review`. `source_withdrawn`, `expired_cleanup_pending`, and `expired_removed` set `review` to null. Expiry can be reported for an authorized exact row after its source pin has been cleared. Confirmed withdrawal requires a current resolver witness or digest mismatch for a live review.

Current native account, workspace and pilot read eligibility apply throughout the request. A scope denial, absent exact row, or indeterminate live source check uses the existing generic unavailable response. Exact detail and Markdown recheck the stored lifetime after the awaited source read and deny expired content. Unflagged detail retains its existing shape and limited withdrawal status. Custody successes and concealed denials use `Cache-Control: private, no-store`.

Review lists, recent commands, and Continue omit expired review projections at the final response check, including when expiry occurs during an awaited source or work read. Exact command recovery past the deadline returns the existing `receipt_missing` response.

The offer brief requires current access to both pilots, an available offer at the shown version, enabled suggestions for its source, and current native learning evidence. Preview leaves the offer and private review ledger untouched. The request accepts no learner-supplied source ID. A changed offer or source digest returns 409 with `offer_changed` or `source_changed`. Exact repeat commands can recover the accepted review after the offer is no longer active. Admission leaves the suggestion available.

An accepted learning review binds one Mastery objective or one Practice question to the digest of the exact source passages. Live native projections include `source_kind`, `source_label`, `source_href` and a null `session_id`. Numeric citation IDs identify passages in that pinned source. The worker and detail/download endpoints repeat the native source check independent of the due schedule. When the source is withdrawn, the result, link and citations are withheld. Chat reviews keep their existing message selection and five-question contract.

The Markdown attachment keeps static section headings and the authorized
revision number. The review title, result text, and exact citation quotes are
literal fenced blocks. Saved prose and excerpts retain their wording and cannot
define Markdown links, images, HTML, or new sections in the download.

Guided review uses the saved questions and existing private owner. Progress is versioned separately for each result revision and expires with that revision. `help` opens the saved worked example and records assistance. `reveal` or `answer` moves to comparison. `advance` moves to the next question or schedules a check 12 hours after finishing. `check` accepts one submitted answer at or after that time. Answers are limited to 3,000 characters. A repeat of the most recent action with the same version and input returns its current state. A competing stale action returns 409. Reads and writes require current access to the original pinned source and review.

The due projection includes the check question, exact review identity, timing and interaction state. Its comparison first exposes the reference after submission. A completed check records private self-comparison evidence. Native Mastery and Practice assessment owners retain authority over their graded learning records. Continue can project the exact guided route for in-progress and due phases. Newer guided progress takes precedence over an older section bookmark. A due check takes precedence over passive activity and appears in place of cue-bearing sibling revisions. The section bookmark can return after submission.

| Method | Path under `/api/responsibilities/v1` | Result |
| --- | --- | --- |
| GET | `/availability` | Current mode, scope/instance/epoch, read-only/expiry and reason; execution_supported is always false. |
| POST | `/commands` | Strict CommandEnvelope v1; applied 200 or canonical rejected 409, immutable original result. |
| GET | `/commands/{command_id}` | Authorized original disposition; actual absence is 404/not_applied. Every failed lookup, including auth/scope/source/storage failure, has unknown disposition. |
| GET | `/snapshot` | Complete bounded scoped cut and opaque cursor. |
| GET | `/inbox` | Current exact decision and owner result references for a reviewed native account and workspace. |
| GET | `/responsibilities/{id}` | Current accepted scope/record and descending paginated history; history_limit default 50, range 1–100; positive history_before. |
| GET | `/events` | Required query cursor, optional Last-Event-ID; detached real SSE. |

Native bearer/cookie auth and workspace selector (`x-deeptutor-workspace` or `dt_workspace`) apply. Authority comes from current native sources/profile under G, never request-supplied account, grants or profile. Only this exact lifecycle prefix is exempt from the legacy activity acquisition; authentication and learning policy remain enforced. Availability does not grant access to reads/writes. Unknown workspace-source faults are sanitized 503, while known scope denials remain 403; legacy auth/404 contracts outside this router are unchanged.

Commands accept no extra fields, duplicate JSON keys, nonfinite JSON, oversized streaming body (>32768 bytes) or invalid IDs/versions. POST captures the validated command ID before owner dispatch so later unexpected failures remain unknown. `X-Responsibility-Duplicate: true|false` accompanies original command responses; the stored result is not modified. Transport errors have `{error:{code, message, outcome, command_id?}}`. 401/403/404/409/422 are typed cases; unavailable/owner/storage/capacity failures use 503. OpenAPI describes 422 as “Unprocessable Content” across supported Python versions. No diagnostic/token leakage. All responses use no-store; 401 adds WWW-Authenticate. Transport not_applied is only used where nonapplication is established; HTTP errors alone never justify automatic resend.

SSE emits `responsibility_changed` with `id` equal to the intact canonical cursor and ChangeEnvelope in data, `access_lost` with generic protocol data, and heartbeat comments. Both query/header cursors are independently validated in current scope; backward header or retained gaps require a snapshot. Replay is ordered, bounded and scoped. Limits: 2 streams/UID, 32 total, 250ms poll, 15s heartbeat, 300s lifetime, 50 events/262144 bytes per batch. Registry reserves before headers. No database transaction, G or activity lease survives into a network send. One receive consumer watches disconnect even on ASGI 2.4; send failure, disconnect, cancellation, timeout and shutdown release capacity. A previously authorized in-flight batch may finish disclosure; storage failure closes without inventing progress, and a backpressured peer may miss closure. HTTP operations remain usable independently of an open SSE socket.

An admitted subscription with no replay events begins with the SSE comment `: connected` so a buffering proxy can flush the response before the first periodic heartbeat. `stream_heartbeat` accompanies each idle heartbeat comment. On level 7 or later, `artifact_access_changed` signals the current scoped artifact access on connection and when its withdrawal set changes. Both named hints have data `{}` and no event ID. The initial comment and both hints leave canonical cursors and owner authority in the existing reads and commands.

Generated OpenAPI adds exactly six paths and 21 schemas to the previous 560 paths/356 schemas; generated frontend DTOs own wire shape. Turn-v2 artifacts stay byte-identical. There is no lifecycle websocket command route, SDK execution surface or provider dispatch. Final scope qualification is in [results](../egm/persistent-personal-agent/implementation/slice_01_results.md); final whole-slice review remains pending.


## November 12, 2026 correction to the initial Slice 1 evidence

For `GET /commands/{command_id}`, every scoped receipt miss returns 503 with `original_unresolved`, `outcome=unknown` and the requested command ID. Only a committed, correlated result resolves an uncertain original. An initial POST may separately receive a definitive pre-application rejection.

POST commands and GET original, snapshot and detail accept the optional `X-Responsibility-Context` header. Its only valid value is unpadded base64url of UTF-8 canonical compact JSON `[1,native_account_id,normalized_workspace_id,instance_id,store_epoch]`. The maximum is 2048 characters. Genuine omission retains the existing native-context semantics. An empty, repeated, noncanonical, oversized or mismatched supplied value denies the request. The owner compares against current native scope and the active store under G before mutation or private read. A denied original lookup remains unknown. The value is never returned in errors. Availability bootstraps qualification. SSE uses its current native checks and scope/epoch-bound cursor.


## Slice 2 implementation delta — 2026-11-15

The preceding text and corrections remain unchanged. This dated addition describes the planning-handoff read and the private worker listener; the independent implementation review and results record are still being completed. Adds ownership of `deeptutor/api/responsibility_worker_listener.py`. [Service](services/responsibility.md), [worker](core-workers.md), [browser](../web/features-responsibilities.md).

**Public read.** `GET /api/responsibilities/v1/responsibilities/{id}/planning-handoff` (operation id `responsibility_v1_planning_handoff_get`) takes the same native auth, workspace selector and optional `X-Responsibility-Context` as detail, with no query. It returns `PlanningHandoffView`: `synthetic_exercise: true`, `plan_adopted: false`, `min_read_interval_ms` (2000), the parent cut (state, blocker, record/scope/control versions, `last_seq`) read in the same transaction, `handoff_version`, `observed_at`, and per assignment its status, blocked reason, attempts used and limit, fence, handoff version, ownership `active|expired|absent|unknown`, holder, last contact, last checkpoint time/sequence/attempt, attempts (status, close basis, `effect_certainty: not_dispatched`, fence, usage, checkpoint summaries) and the read-only proposal (`adopted: false`). It never writes: ownership is computed from the owner's leases, and with a read-only store every open attempt is `unknown`. Errors: 404 `not_found` for an unknown or cross-scope id (no existence disclosure), 404 `handoff_unsupported` (`not_applied`) for a version 1 store, and 401/403/503 as detail. `_STATUS` gains `handoff_unsupported: 404`; `_UNAVAILABLE` gains `handoff_registration_mismatch`, `handoff_capacity_exhausted` and `handoff_listener_port_unavailable`. No existing route, response, literal or operation id changes, so an older client is unaffected.

**Private listener.** A separate ASGI application on its own socket, never mounted on the public app and exposing no user route. Bind rule: the literal `127.0.0.1` (never `localhost`, `0.0.0.0` or `::1`) on the registered `listener_port`; after bind the socket address must equal it or the listener stops. `SO_REUSEADDR` is set on POSIX only to rebind after a restart. A port conflict is `handoff_listener_port_unavailable`; the lifespan then fails closed, closing the container and its owner lock. Lifecycle ([api-main](api-main.md)): start after `application_container.start()` only when the owner reports `handoff_enabled` (a version 2 store, including a read-only one), close before `streams.close()` and the owner; graceful shutdown waits at most `queue_wait_ms`.

Only `POST` with JSON and no query under `/aven-handoff/v1/` is served: `challenge`, `hello`, `discover`, `claim`, `renew`, `checkpoint`, `propose-plan`, `release`, `result`; anything else is an unsigned 404. A request carrying `Authorization` or `Cookie` is refused 401 `worker_credential_required`; user routes ignore `X-Aven-*`. Headers: `X-Aven-Worker`, `X-Aven-Instance` and `X-Aven-Incarnation` (`-` for `hello`), `X-Aven-Sequence` (decimal, no leading zeros, at most 2^63-2), `X-Aven-Challenge` (`hello` only), `X-Aven-Signature` (64 lowercase hex). The signed request is nine `\n`-joined lines (`aven-handoff-request-v1`, method, path, worker, instance or `-`, incarnation or `-`, sequence, challenge or `-`, SHA-256 of the body) under HMAC-SHA-256 of the worker's secret, verified in constant time; `challenge` is the only unsigned request. Every response to a registered worker, errors included, carries `X-Aven-Signature` over seven lines binding worker, instance, sequence, status, body digest and the request signature; an unknown worker or malformed header gets an unsigned 401, which a worker treats as an impostor. The listener keeps one single-use 32-byte random challenge per registered worker in memory. Repeated challenge requests return the same signed reply until consumption or the original `queue_wait_ms` deadline. The next challenge request after either event receives a fresh value. The worker signs `hello` over the challenge at sequence 0 and receives the new instance and incarnation ids. Per instance a request is dispatched only if its sequence exceeds the last accepted one, recorded before dispatch, so a retry keeps its `command_id` and takes a new sequence. Sequences are kept only for instances this listener said hello to (a later `hello` drops the worker's earlier entry); any other instance is refused `stale_instance` at the listener without being recorded, and the owner refuses a retired or other-incarnation one `stale_instance`/`stale_incarnation` before any transaction. A receipt conflict compares the claimed digest and the server-computed payload digest, so a changed payload under the original claimed digest is `command_conflict`. The body cap is 65536 bytes (proposal plus ordinary body limit); duplicate keys, non-finite numbers and extra fields are `invalid_request` (422).

Codes: 401 `worker_credential_required`, `challenge_invalid`; 404 `not_found`; 409 `sequence_replayed`, `stale_instance`, `stale_incarnation`, `command_conflict`, `stale_fence`, `attempt_closed`, `lease_expired`, `parent_not_eligible`, `account_access_lost` and rejected commands carrying a committed `WorkerCommandResult`; 422 `invalid_request`; 429 `discovery_rate_limited` (also a `hello` within `discovery_interval_ms` of that worker's last one); every other owner or storage code (`worker_busy`, `handoff_starting`, `read_only`, `evaluation_expired`, `storage_unavailable`, …) 503, with `outcome` `not_applied` or `unknown`. `claim`, `checkpoint`, `propose_plan` and `release` write a receipt keyed `(worker_id, command_id)`; `challenge`, `hello`, `discover` and `renew` do not, and `result` returns an earlier receipt with every failure `unknown`. Responses are no-store.

**Export.** The route's response model adds exactly one path and 11 schemas (`AttemptUsage`, `CheckpointSummary`, `HandoffAssignment`, `HandoffAttempt`, `HandoffParentCut`, `HandoffProposal`, `PlanFixtureLimits`, `PlanningHandoffView`, `SyntheticPlan`, `SyntheticTrack`, `TrackFixtureLimits`) to the 566 paths/377 schemas present after Slice 1 (567/388 now); worker wire models are never exported. [Contract export](api-contracts.md).


## Slice 3 implementation delta — 2026-11-16

The preceding text, corrections and Slice 2 delta remain unchanged. This dated addition describes the accounting read, worker protocol 1.1 and the new codes; the independent implementation review and the results record (`slice_03_results.md`) are still being completed. [Service](services/responsibility.md), [worker](core-workers.md), [browser](../web/features-responsibilities.md), [evaluation](../../docs-for-user/responsibility-lifecycle-evaluation.md).

**Public read.** `GET /api/responsibilities/v1/responsibilities/{id}/accounting` (operation id `responsibility_v1_accounting_get`) takes the same native auth, workspace selector and optional `X-Responsibility-Context` as detail, with no query. It is one owner read transaction and never writes. It returns `ResponsibilityAccountingView`: `protocol_version` `1.0`, `responsibility_id`, `observed_at`, `synthetic_exercise: true`, the `parent` cut (`HandoffParentCut`, read in the same transaction), `accounting_revision` (never decreases), exactly three `units` in order `attempts`, `checkpoint_bytes`, `fixture_units` (`measured_by` `owner` or `work_report`, `allowance`, `used`, `in_use_now`, `uncertain`, `set_aside_for_recovery`, `remaining` with floor 0 and the recovery reserve excluded, `overrun`; only fixture units are uncertain or set aside), this responsibility's `attempts` newest first at most `history_max` (`scope_version`, `attempt_no`, `state` `open|settled`, `outcome` `in_progress|reported|stopped_without_full_report|reported_later|reported_more_than_set_aside`, and per unit `reserved`, `consumed`, `settled`, `uncertain`, `released`, `overrun`), `waiting` (closed set `attempts_used_up`, `saved_progress_space_used_up`, `test_units_used_up`, `test_units_uncertain`, `overrun_recorded`, `shared_capacity_in_use`, `no_payer`, `more_than_one_payer`), `constraint` (`own_allowance`, `shared`, `setup` or null, named exactly when something waits) and the literal `uncertain_resolution: "original_work_report_only"`. `waiting` is computed by the same pure function the claim uses and is empty unless the current scope version's assignment is queued and the parent eligible. The view names no payer, payer balance, other responsibility, account or attempt; every payer-leg refusal shows as `shared_capacity_in_use`, which is the permitted shared-contention fact (a payer's other members' work and its timing), not zero disclosure. No existing DTO gains a field; `AttemptUsage` and the handoff view keep their Slice 2 meaning, and the 3-attempt, 16-checkpoint and 8 MiB caps stay operational rather than accounting. Errors: 404 `not_found` for an unknown or cross-scope id (no existence disclosure), **404 `accounting_unsupported`** (`not_applied`) for a level 1 or 2 store, and 401/403/503 as detail. `_STATUS` gains `accounting_unsupported: 404`; `_UNAVAILABLE` (503) gains **`accounting_binding_mismatch`, `invalid_accounting_file` and `accounting_requires_handoff`**, the start-refusal codes for the accounting file ([service](services/responsibility.md)). No existing route, response, literal or operation id changes.

**Worker protocol 1.1 (private listener).** The store's level fixes the protocol: a level 2 owner answers `hello` with `1.0` and requires `1.0` command envelopes; a level 3 owner answers `1.1` and requires `1.1`. Only `WorkerCommandEnvelope.protocol_version` and `HelloResult.protocol_version` accept `1.0` or `1.1`; every other worker message, including the `hello` request, stays `1.0`. At 1.1 `checkpoint`, `propose-plan` and `release` carry the worker's cumulative `fixture_units` (`0..2^53-1`), required there and absent at 1.0 (an explicit `null` counts as present). A **well-formed envelope that speaks the other level's protocol** is refused by the listener as **`worker_protocol_mismatch`** (422, `not_applied`, a signed refusal before the owner, no receipt; its request sequence is spent), and `worker_execute` refuses the same mismatch itself, so a direct owner call cannot apply a report-less checkpoint at level 3 or a report at level 2. An envelope whose body is malformed for its own protocol (a 1.0 body with the key, a 1.1 body without it) is `invalid_request` (422). The fingerprint is unchanged for 1.0 envelopes; for 1.1 it is `{v: 2, ..., fixture_units}`, so a replay with a different count is `command_conflict`. `WorkerCommandResult`, `WorkerLimits` and level 2 traffic are byte-identical. A Slice 2 worker against a level 3 store sends 1.0 envelopes and is refused. A worker cannot reserve, release or settle: the operation set stays closed, and it can only report on its own attempt.

**Codes.** The 409 rejected `WorkerCommandResult` (a committed receipt, not an error code) gains the reasons `payer_unresolved`, `payer_ambiguous`, `parent_overrun_recorded`, `parent_attempts_exhausted`, `parent_checkpoint_bytes_exhausted`, `parent_fixture_units_exhausted`, `parent_fixture_units_held_unknown`, `payer_open_attempts_in_use`, `payer_fixture_units_exhausted`, `payer_fixture_units_held_unknown` (claim refusals: durable, no attempt, assignment still queued), `fixture_report_regressed` (attempt left open), `overrun_recorded` and `fixture_report_out_of_range` (the attempt is closed `failed / proposal_rejected` and carried in `closure`). The listener's 422 set gains `worker_protocol_mismatch`; every other listener code is unchanged.

**Export.** The route adds exactly one OpenAPI path and four schemas (`AccountingAttempt`, `AccountingAttemptUnit`, `AccountingUnitView`, `ResponsibilityAccountingView`; `HandoffParentCut` is reused), taking the generated totals from 567 paths/388 schemas to 568/392. No existing schema changes; worker wire models are never exported. [Contract export](api-contracts.md).


## Slice 3 review correction — 2026-11-16

The accounting view adds `constraint: "setup"` for an unresolved or ambiguous usage-account mapping; `shared` continues to collapse genuine payer-capacity reasons without disclosing balances or promising continuation. Parent-limit precedence and every waiting-reason literal remain unchanged. The established exporter regenerated only the accounting enum in `openapi.json` and `api.ts`; path/schema counts and turn-v2 bytes are unchanged. [Slice 3 results](../egm/persistent-personal-agent/implementation/slice_03_results.md) records the actual review and checks.

## Slice 4 exact test-effect HTTP surface — 2026-11-16

Ownership additionally includes `deeptutor/api/routers/responsibility_effects.py` and `deeptutor/api/contracts/effects_protocol.py`. The new router imports existing native capture, reviewed-context, bounded body and privacy-safe error helpers one way; it is mounted alongside the old router. Four additive paths under `/api/responsibilities/v1/responsibilities/{id}` are `GET /effects` (`EffectsView`), `GET /effects/{intent_id}` (`EffectDetail`), `POST /effect-commands` (`EffectCommandResult`) and `GET /effect-commands/{command_id}` (authorized original result). A scoped original miss remains `original_unresolved / unknown`; no GET invokes a mutation or new lookup. Old public commands, SSE and operation IDs retain their meanings.

Closed `EffectCommandEnvelope` operations are request/revise intent, renew review, approve/reject, revoke forward permission (optionally recovery), stop outcome checks and request original lookup. Explicit version cuts and one command UUID apply throughout. Decisions additionally bind intent/action/digest/approval/review revision and the opaque session-bound review context from the selected full detail GET. It is deny-only context, not user-supplied authority. Approve enables guarded fake execution; no separate send endpoint exists. Every test action requires its own current exact human decision. Full typed content/precondition remains inspectable as inert data.

Native bearer/cookie auth, current workspace/native predicates and optional `X-Responsibility-Context` apply to all new routes. Unsupported pre-level-4 stores and foreign scoped IDs use closed 404s. Body parsing remains unique-key, finite, strict and bounded at 32,768 streamed bytes. Canonical request rejections use durable 409 receipts, including finite witness/lookup capacity refusals. A lost POST remains unknown until its authorized original is recovered; a new wrapper cannot reinterpret a prior refusal/approval as fresh consent. Responses are no-store and never reveal JWTs, receiver keys, payer identities or another account's target catalogue. Only explicit public models merge into live/exported OpenAPI; private provider/worker/session models do not export.

The existing accounting GET deliberately returns `ResponsibilityAccountingView` v1.0 below level 4 or `CombinedAccountingView` v1.1 at level 4. The latter uses decimal strings for exact 64-bit quantities, planning/content/preparation/effect/recovery attribution, protected remaining recovery and quarantine status. Turn-v2 artifacts remain byte-identical. The separate listener's sibling `/aven-effects/v1/` namespace exposes only preparation discover/claim/renew/propose/release/result with distinct signing domains and shared current worker session/sequence checks. It is never mounted on the public app; workers cannot approve, grant or dispatch. [Implementation/results](../egm/persistent-personal-agent/implementation/slice_04_results.md).

The same detail GET additionally accepts optional UUID `action_id` and `approval_id` query parameters. Lists expose at most 100 saved action metadata entries and 100 reviews of the selected action; known older IDs can still be requested directly. An approval-only request derives its action within the scoped intent. Mismatched action/review, foreign intent or foreign ownership returns 404. Historical replies retain current intent/parent cuts, but expose the selected complete old payload/digest, original permission and immutable human decision with decision/consumption timestamps. They set `historical=true`; historical selected reviews and every history-list entry have no `review_context`. Only the selected consumed review can carry its matching admitted attempt. GET remains read-only and has no dispatch, provider query or TTL-extension effect.

The selected pending review includes a `review_context` only while the current Inbox review predicates and the current native approval session qualify. Eligibility requires a writable workspace, current parent and permission versions, a pending unexpired approval, no admitted effect attempt, and permission under any linked occurrence policy, including quiet hours. When eligibility ends, authorized detail retains the exact action and saved review facts with a null context.

Public audit sequences and revisions are scoped to the selected parent. Accounting v1.1 reports all four planning units, including its held execution slot; recovery remaining is its own protected remainder. Shared contention is generic and does not reveal payer identity, another member's exact remaining reserve, event count or resource balance. `remaining` is remaining within the allowance, not a promise of forward capacity. The source-qualified range/error rules and nonrefundable admitted-check lookup unit are owned by the [service contract](services/responsibility.md); final tests/review remain separately recorded.


### N4 Windows listener and uncertain-delivery correction

The private listener's qualified topology is explicitly one worker/reload off and one already verified registered loopback socket. Its application-owned startup passes that same socket to `asyncio.create_server` with Uvicorn's loaded h11 protocol, server state and LifespanOff state, then retains the same `servers`/`started` fields for the unchanged Uvicorn shutdown. This avoids the library's irrelevant multiworker Windows-version probe without changing bind addresses, socket-sharing, signals, protocol bytes, HMAC, sequence or native authority. The deterministic platform-probe denial/exact-port-rebind regression and old/new listener/wire tests pass65 cases; actual native process/browser oracles remain independent gates. No platform emulation, cache warmup or audit exemption is used.

N4 browser disposition handling accepts a native positive preapplication refusal only from the strict recognized-code/protocol shape, current qualified owner and exact submitted command ID, including a503 explicitly marked not_applied. Intrinsically uncertain reasons, missing-ID5xx, malformed/uncorrelated bodies and original-GET absence stay unknown. The sole no-ID predispatch exception is native422 invalid_request/not_applied from bounded body parsing. No status alone authorizes retry; any new attempt is an explicit human action. Unknown delivery is inspected through the original ID with read-only UI commands and never reposted. Existing parent transport semantics and all old API response contracts remain unchanged.

### Current U2 artifact access

Current and historical U2 reads list only currently downloadable files. With `?delivery=current`, a completed run keeps verification and reports `owner_download_available`, `owner_download_partial`, or `owner_download_withdrawn`. The default shape retains the prior delivery value when at least one artifact is available and omits the optional verification object when every download was withdrawn. N7 retains immutable provenance; the original withdrawn URL returns 404.

`GET /api/responsibilities/v1/responsibilities/{responsibility_id}/occurrences` includes a nullable `report` manifest on each occurrence. An available manifest identifies `decision_report.md`, its SHA-256 and its length. The row supplies the immutable producing run and scope version. The same scoped withdrawal and artifact checks serve the original U2 download. Withdrawal clears the report manifest while preserving completion and the notice, including its acknowledgment.

### Typed availability on the exact action read

The exact test-action detail GET accepts `include_decision=true`, which adds
`decision_availability` to the scoped response. The default response keeps its
existing fields. `review_required` accompanies the current session-bound review
context. `waiting_for_window` identifies a pending current review whose linked
occurrence policy is holding it during quiet hours. That response keeps the
exact payload readable and withholds the context. `permission_refused` identifies
a current action whose forward permission has ended. `occurrence_policy_refused`
identifies a current linked notice that its standing policy refuses.
`blocked_before_invocation` requires saved owner evidence of a final refusal
before the receiver recorded a call. It accompanies the original failed attempt
with final usage, confirmed stop and zero observed calls and committed effects.
`unavailable` covers the remaining withheld-context states, including historical
detail and already invoked failures. The current review query, Inbox selection, and command
authorization still share the existing account, workspace, version and policy
checks. The availability field grants no command authority.

The detail GET also accepts `include_review_expiry=true` alongside
`include_decision=true`. A current exact pending review for the sealed
`message.send` or `document.update` can return `review_expired` at or after
its saved deadline. The strict `EffectDetailWithReviewExpiry` keeps the saved
payload and approval readable with a null context and no attempt.
`EffectDetailWithReviewExpiryAndCost` includes the existing prospective quote
when requested and available. The old decision arms still use `unavailable`
for this cut. Sending the expiry flag alone keeps the default shape. The
Inbox and command and receiver contracts keep their existing cutoffs.
On a tracking-only store with no effects runtime, the detail GET returns
404 `effects_unsupported` with or without these flags. The 2026-11-23
correction passes the expiry flag to the ledger positionally so that this
path no longer fails as a 503 `operation_unavailable`.

A request or revision outside the approved test destination catalogue can return
a stored `unsupported_target` command receipt. That reason echoes neither the
excluded draft nor the catalogue's private registration details. A scoped GET
of the original command returns its original disposition. Replaying the same
command preserves it and marks it duplicate.

### G5 outbound test-message refusals

The bounded native command route returns a scoped durable 409 receipt with
`outbound_content_refused` for a closed, correctly scoped message draft that
fails the text policy. A mismatched recipient and audience still uses
`unsupported_target`. The explicit `attachment` and `attachments` draft
fields return a bounded 422 `outbound_attachment_unsupported` before a
validated command ID or owner write. Other unknown fields fail strict
validation. The refusal body and the original receipt omit rejected text,
attachment names and locations.

The opt-in detail read adds `outbound_content_refused` for a current
unattempted draft and `outbound_notice_content_refused` for an immutable
linked notice held by the same text policy. It returns a null action and no usable review context.
A prepared action keeps its scoped review and action history metadata.
Current classification can also withhold a saved payload from historical and
original outcome reads. Those reads retain their existing disposition, scoped
metadata and attempt evidence. The default read keeps the same field set.
The current Inbox decision query omits reviews that fail the text policy.
Read, replay and original lookup cannot reauthorize a forward operation.
[G5 design and evidence](../egm/persistent-personal-agent/coworker-programme/OUTBOUND_DATA_REVIEW.md)

### H4 native test-message usage

For the current exact test-message read, request `include_decision=true&include_cost=true` to receive the additive `EffectDetailWithCost` response when a quote or original attempt is available. `work_cost` has the local `test_message_v1` meter, unavailable pricing, a dispatch deadline, maximum attempts/slots, exact decimal strings for accounted bytes and test units (maximum, counted, reserved, held), and protected recovery test units remaining on this parent. The existing attempt usage state identifies when the counted total is confirmed. The original attempt ID is null before admission. A typed capacity refusal describes why this message cannot proceed without reporting another payer member, payer identifiers or balances. Both prior GET forms and accounting 1.0/1.1 keep their wire shapes. An older backend can return the prior detail. Inspection never issues an effect command.

An approval sent after capacity has changed can receive a 409 with an original `EffectCommandResult` and a capacity reason. An already recorded approval and its replay retain their original disposition. Parent controls, expiry, payload review, and original-only lookup use their existing contracts. See the [H4 design and evidence](../egm/persistent-personal-agent/coworker-programme/WORK_COST.md).

## Scoped Inbox

`GET /api/responsibilities/v1/inbox` requires native auth and the exact `X-Responsibility-Context` for the selected account, workspace, instance and store epoch. Level 4 and later support the decision projection, with occurrence results available at level 6 and later. The owner rechecks current scope and reads the projection in one read-only transaction. The response contains `read_only`, `items` and `has_more`. There are at most 50 rows and no cross-scope counts, action payloads, review contexts or detached authority tokens.

Decision rows refer to the current prepared intent, action, approval and review revision. They include the operation, target and nullable audience from the current scoped permission. Current parent and permission versions, pending disposition, approver, expiry and any linked occurrence policy must still match. Decisions sort by earliest expiry and approval ID. The exact review destination verifies current private authority and supplies the complete consequence-bearing review. Read-only mode omits active decisions.

Result rows use the original N6 occurrence, producing scope version, U2 run, notice ID and availability and acknowledgment timestamps. Only available and acknowledged notices appear. Results follow decisions and sort by newest availability and notice ID. `report` is a nullable manifest from the same verified report and withdrawal checks as the occurrence view. The existing N6 acknowledgment command on the exact notice records acknowledgment. Inbox reads leave the original review, notice and acknowledgment untouched.

Filtered Inbox reads accept `filter=decisions`, `filter=results` for available results, or `filter=acknowledged` for acknowledged results. Each returns the same 50-row bound for that filter and `next_after` when another page exists. Pass this value unchanged as `after` with the same filter. The cursor is bound to the account, workspace, instance, store epoch, filter and order version, and the read transaction verifies its current row before seeking after that row. A malformed, foreign or retired anchor returns `409 inbox_cursor_stale` so the client can restart from the first page. An `after` supplied without a filter is invalid. Unfiltered reads keep the combined response shape.

The scoped reconciliation filter returns original N4 attempts with unknown or conflicting effect, usage or stop evidence, ordered by admission time and attempt ID. Rows include original scope, intent, action, approval and attempt identities with the operation type and evidence disposition. These remain visible after a parent revision or cancellation while the authorized operation still has unresolved evidence. While the current owner is still waiting for a known original completion runner or its reserved ingress, the row stays out of this attention filter. The cursor binds to the scope, store, filter and original attempt and is stale after the anchor resolves. Reads issue no command, create no receipt and do not change accounting. Outcome checks use the existing exact-action recovery command, which targets the original operation and cannot resend it. The response without a filter keeps its decision and result projection.

## Governed memory and artifact lifecycle

The native level-7 routes share the required `X-Responsibility-Context` check and `Cache-Control: no-store`. The base path is `/api/responsibilities/v1/responsibilities/{responsibility_id}/memory`.

| Relative path | Behavior |
| --- | --- |
| `GET /` (base path) | Scoped pending reviews, memory history and a bounded artifact page. Optional `artifact_offset` selects an artifact page. |
| `POST /commands` | Closed command envelope for proposal, exact approve/reject, version-series deletion, or artifact withdrawal. An approval refers to the digest shown in its pending review. |
| `GET /commands/{command_id}` | Original scoped disposition with opaque IDs and time. This is also the reconciliation path after text-derived fingerprints have been cleared. |
| `POST /recall` | Read-only bounded lexical matching in the current responsibility scope. Search terms remain in the request body. Responses preserve the statement/interpretation distinction and source provenance. |

The existing U2 scoped download returns the usual not-found disposition after the owner withdraws its version. Native scope, worker, and transport boundaries and the inspection-cut limits are recorded in the [N7 design](../egm/persistent-personal-agent/implementation/slice_07_design.md).

## Closed computer evaluation

Fresh level-8 stores expose the owner-only `/api/responsibilities/v1/responsibilities/{responsibility_id}/computer` resource. All routes require the reviewed native context and return `Cache-Control: no-store`.

| Operation | Contract |
| --- | --- |
| `GET /computer` | Read the latest scoped run, confirmed stage, current controller, pending cleanup, action history and eligible report. |
| `GET /computer/runtime` | Read the scoped state with the worksheet runtime qualification, readiness and start refusal. Repeated `requires` parameters return the exact missing capabilities. While cancellation retries a retained cleanup, the stopping run reports `cleanup_retry_in_progress`. |
| `POST /computer/commands` | Submit an exact start, takeover, cancel, fill, generate or withdrawal command. Start can include `requires` and `expected_runtime`. Unsupported requirements and stale qualification refuse before creating a run. The receipt signifies a recorded decision. |
| `GET /computer/commands/{command_id}` | Recover a scoped original disposition after an ambiguous response. The command is never reissued. |
| `GET /computer/runs/{run_id}/artifact` | Read the verified plain text report as an attachment with its SHA-256 ETag. Scope mismatch, expiry or withdrawal closes the original URL. |

The existing scope-bound `/events` stream can send a content-free `computer_changed` hint. It leaves the parent change cursor in place. Clients reread through the reviewed context. The browser fixture has neither external effect dispatch nor memory mutation.

During `cleanup_required`, the runtime read uses `process_stop_unconfirmed` for an unresolved process witness. `scratch_cleanup_unconfirmed` confirms job stop. `profile_cleanup_unconfirmed` confirms both job stop and scratch removal. Generic cleanup and identity-conflict reasons leave the witnesses unknown. The original `GET /computer` response keeps the aggregate `cleanup_unconfirmed` reason and the original shape. A valid level-8 store supports legacy command fingerprints. A missing qualified image disables forward execution while keeping the canonical read, receipt and governance paths available when their own authority checks pass. [N9 design](../egm/persistent-personal-agent/implementation/slice_09_design.md)

## Original test-message request and receipt

For `request_intent` on a test message, the first stored disposition is
scoped to the account, workspace, parent and `request_id`. An identical
request submitted under another command ID gets the original disposition,
intent and generation under the submitted command ID. A changed request
returns `request_conflict`. The existing duplicate flag describes replay of
the command ID. An original command GET requires current scoped access and
preserves the recorded outcome even after a parent change.

The manual request and revision routes can return a stored
`occurrence_notice_requires_original` refusal for the generated notice
format. The occurrence route retains the linked `intent_id` in its existing
receipt and notice view. Scoped effect detail and original lookup still use
their existing fields and authorization. [G3 design and evidence](../egm/persistent-personal-agent/coworker-programme/SINGLE_DISPATCH_OWNER.md)
