# Sub-draft E — Institutional Conversations, Evidence, Usage and Quotas

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).
Slice: **S7** ([G §4.1](G_detailed_implementation.md#41-slices-and-dependencies)).

**Binding invariants:** I2, I3, I4, I5, I6, I7, I8, I12, I13, I15.
**Decisions implemented:** IP-D09, IP-D10, IP-D11 as amended by IP-D35, IP-D24, IP-D28,
IP-D29, IP-D35, IP-D37.
**Goals and journeys:** G3, G4, G5, G11; CUJ 4, 5, 7, 8, 9.

**Status:** draft for owner review, 2026-11-12. No S7 code exists. Institutional turns stay
refused (`institution.turns_disabled`) until every gate in E10 passes.

Evidence markers: **[V]** verified in the repository on 2026-11-12 with `path:line` (paths
under `deeptutor/`); **[P]** proposed; **[U]** unverified.

--------------------------------------------------------------------------------

## E1. Problem and verified facts

S5 assembles an institutional turn and then refuses it (ledger S5 [V]). Four things stand
between that refusal and a working tutor. Each is grounded in the code below.

| # | Fact | Evidence [V] | Consequence |
|---|---|---|---|
| E-F1 | The `/ws` turn path receives its store by injection: `TurnApplicationService._resolve` calls `StoreProvider.get()`, which is `get_session_store()`. The runtime keeps it as `self.store`. | `app/service.py:108-110`, `app/container.py:32-34,49-60`, `services/session/turns/lifecycle.py:45` | a resolver inside `get_session_store()` covers the whole turn path (SP-2 fallback step 1) |
| E-F2 | A plain `chat` turn calls about 20 store methods (E3 table), not the whole ~60-method protocol | read-only inventory, 2026-11-12 (calls at `request_preparer.py:218,221,880,911,915,1109`; `context_builder.py:632,636,778`; `executor.py:921,1243,1289,1335,1345`; `lifecycle.py:216,743,771`; `title_service.py:52,59,147`; `app/service.py:241,275,334,357`) | the PostgreSQL store implements that subset and refuses the rest |
| E-F3 | During a chat turn, one call reaches SQLite directly: `user_has_question_bank` → `get_sqlite_session_store().has_question_bank_entries()` | `agents/_shared/tool_composition.py:363`, called at `agents/loop/pipeline.py:781` | must be refused or short-circuited in institutional context (SP-2 step 2) |
| E-F4 | Store caches key on `StoreScope.cache_key = f"{backend}:{resource}:{owner_id}"`, which has no context component | `services/session/scope.py:20-26` | the institutional scope key must carry tenant and ContextRef (SP-2 step 3) |
| E-F5 | Turn recovery and per-user preference migration are skipped in the institutional profile | `api/main.py:157-158,321,337` | institutional turns need their own startup recovery; personal recovery for Persons is still off (ledger contradiction 2) |
| E-F6 | A plain chat turn never constructs `LearningStore`. Mastery binding runs only in `MASTERY` workspace mode. | `services/session/turns/request_preparer.py:497-516` | an institutional chat turn can run with no mastery engine change |
| E-F7 | `LearningStore` has 14 public write methods and no interface. Evidence is mirrored into `mastery_learning_evidence` and `mastery_events` inside a SQLite transaction. | `learning/storage.py:726-1238`; no Protocol under `learning/` except `RetentionScheduler` (`learning/scheduler.py:65`) | the full mastery storage interface is a large refactor (E2) |
| E-F8 | LLM usage is written by `record_call` to `<user_root>/usage.sqlite3`. It is called only from `CallMeasurement.finish`. No cost is computed, and there is no sink seam. | `services/llm/usage_ledger.py:37-73`, `services/llm/metrics.py:120-180`, `services/llm/types.py:57` | one sink seam in `CallMeasurement.finish` routes institutional usage to PostgreSQL |
| E-F9 | Personal memory is read during a turn only when the payload asks for it (`read_l3_concat`). The `read_memory` tool is auto-mounted. The model-callable `write_memory` tool writes personal memory files. | `services/session/turns/executor.py:579-587`; `tools/builtin/__init__.py:1129-1159`; `agents/_shared/tool_composition.py:299` | the opt-in reads; `write_memory` must never mount in institutional context (I5) |
| E-F10 | Concurrency is limited per session only (coordinator lease plus one active turn per session). There is no per-user or per-organisation limit. | `request_preparer.py:840-848`; `services/session/sqlite_store.py:1614-1628` | E8 adds the concurrent-turn quota |
| E-F11 | The only post-turn work is title generation, which goes through the store | `executor.py:1348-1361`, `services/session/title_service.py:34` | covered by the store subset |

## E2. Scope decision for the pilot (owner ruling needed: E-Q1)

IP-D35 says "the mastery engine is refactored behind a storage interface, and both
adapters pass a shared behavioural contract". E-F7 shows that refactor touches 14 write
methods plus the transaction and projection code of a 2,000-plus-line module. Fintech's
journey (CUJ 4; decision review 05 §4) needs three things: a tutor grounded in the session's
material, lab help with formative feedback, and evidence events marked advisory. It does
not need mastery paths.

**Proposal [P]:**
- **S7 (this draft):** institutional context enables the `chat` capability only.
  - Evidence is written by a small institutional evidence recorder (E6), not by the mastery
    engine.
  - Mastery workspace mode, practice, quizzes, explainers, imports and books are refused in
    institutional context by the capability allowlist (E10).
  - `LearningStore()` keeps refusing in institutional context, as G §1.2 planned for
    Wave 1.
- **S7b (later, its own approval):** the mastery storage interface and its PostgreSQL
  adapter, as IP-D35 describes. They enable `mastery` in institutional context.

This **sequences** IP-D35; it does not reopen it. Nothing personal changes, and no mastery
data can be written institutionally until the adapter exists. **The owner must confirm
this split (E-Q1).** Without it, S7 grows by the full mastery refactor, about 2–3
engineer-weeks [U].

## E3. Institutional conversation store

### Store routing (SP-2 fallback, adopted)

1. **Resolver.** `get_session_store()` consults a registered resolver first.
   - The institutional profile registers one.
   - When `current_context.zone == "institutional"`, it returns a `PgConversationStore`
     bound to `(tenant_id, person_id, context_ref_id)`.
   - When the zone is personal, it returns the existing personal store for the Person,
     as today.
   - When there is no context, it raises `MissingContextError` (I2).
2. **Direct SQLite access refused.** `get_sqlite_session_store()` and `_for()` raise
   `StoreRefused` when the current context is institutional. E-F3's caller,
   `user_has_question_bank`, returns `False` in institutional context before it reaches the
   store. The question-bank tool is not in the institutional allowlist anyway.
3. **Scope key.** `StoreScope` gains `zone` and `tenant_id`. The institutional key is
   `pg:<tenant_id>:<context_ref_id>:<person_id>`. The runtime and coordinator caches
   (E-F4) therefore never share a store between contexts.
4. **Process-wide loops** name their store explicitly:
   - startup recovery (below);
   - usage statistics (the personal `/usage` route stays personal; institutional usage is
     E8);
   - doctor and workspace-move guards (personal only).

### Store subset

`PgConversationStore` implements exactly the methods a `chat` turn uses (E-F2). Every
other `SessionStoreProtocol` method raises `StoreRefused("not available in institutional
context")`. **It never falls back** (I4).

| Group | Methods |
|---|---|
| Sessions | `create_session`, `get_session`, `ensure_session`, `list_sessions`, `update_session_title`, `update_session_preferences`, `update_summary`, `soft_delete_session`, `restore_session` |
| Turns | `create_turn`, `begin_turn`, `get_turn`, `get_active_turn`, `list_active_turns`, `transition_turn`, `update_turn_status` |
| Events | `append_events`, `append_turn_event`, `get_events`, `get_turn_events` |
| Messages | `add_message`, `delete_message` (regenerate), `get_messages`, `get_messages_for_context`, `get_last_message`, `link_turn_message` |

- **Behaviour.** Behaviour matches the SQLite store for these methods. That includes
  `ActiveTurnConflict` on a second active turn in a session (E-F10) and the summary
  watermark (`get_session` returns `compressed_summary` and `summary_up_to_msg_id`).
- **Conformance (G §6.3).** One behavioural suite for the subset runs against SQLite and
  PostgreSQL.
- `hard_delete_session` and `delete_session` are refused. Institutional conversations are
  soft-deleted only. Physical deletion follows the retention policy (Q-C), run by an
  operator command on metadata, never by the learner's UI.

### Tables (migration `0008_conversations_evidence`)

| Table | Columns | Privileges for `aven_app` |
|---|---|---|
| `inst_session` | `id`, `tenant_id`, `person_id`, `context_ref_id`, `membership_id`, `run_id`, `title`, `preferences` (jsonb), `compressed_summary`, `summary_up_to_msg_id`, `deleted_at`, `created_at`, `updated_at` | SELECT, INSERT, UPDATE |
| `inst_message` | `id`, `tenant_id`, `session_id`, `parent_message_id`, `role`, `content`, `events` (jsonb), `metadata` (jsonb), `turn_id`, `created_at` | SELECT, INSERT, DELETE (regenerate only, by the owning learner's turn) |
| `inst_turn` | `id`, `tenant_id`, `session_id`, `status`, `capability`, `owner_id`, `fencing_token`, `error`, `started_at`, `finished_at` | SELECT, INSERT, UPDATE |
| `inst_turn_event` | `tenant_id`, `turn_id`, `seq`, `event` (jsonb), `created_at` | SELECT, INSERT |

- **Composite foreign keys** throughout. `inst_session.context_ref_id` is `NOT NULL`. A
  check fixes `zone = institutional` through a trigger-free join check in the repository,
  and a test asserts it.
- **One active turn per session** is a partial unique index on `inst_turn(session_id)
  WHERE status IN ('queued','running','waiting_input')`, mirroring SQLite (E-F10).
- **No transcript text** goes into logs, audit `detail` or metrics (IP-D39 condition 3).

### Recovery

At institutional startup, after `startup()` succeeds:
1. **Institutional turns.** Every `inst_turn` in `queued`, `running` or `waiting_input`
   becomes `failed` with `worker_lost`. One worker means none can still be live (IP-D37).
2. **Personal turns.** Each Person's personal store is recovered by iterating `person` ids
   with a personal workspace on disk, using the existing `TurnRecoveryService` per scope.
   This closes ledger contradiction 2.

### Learner conversation routes

Personal session routes refuse institutional context by design
(`api/institution_deps.py:120-123` [V]). The chat UI's history calls therefore go to:

| Route | Permission | Effect |
|---|---|---|
| `GET /api/inst/conversations` | own (context's Person) | the caller's sessions in the current institutional context |
| `GET /api/inst/conversations/{id}` | own | session with messages (same shape as the personal session route) |
| `PATCH /api/inst/conversations/{id}` | own | rename |
| `DELETE /api/inst/conversations/{id}` | own | soft delete |

All four require `X-AVEN-Context`, and the session's `context_ref_id` must equal it (I3).

## E4. Visibility policy (IP-D10)

`policy.visibility` becomes a typed `set_policy` field. Today it is a free dict
(`institution/config/ops.py:189` [V]). Its values are approved through a release.

| Key | Values | Default | Meaning |
|---|---|---|---|
| `evidence_learner_level` | subset of `owner`, `admin`, `advisor` | `[]` | which non-instructor roles see learner-level evidence. Assigned instructors always see their Run's learner-level evidence (G §5.6). |
| `evidence_export` | subset of `owner`, `admin`, `advisor`, `instructor` | `[]` | who may download the evidence CSV |
| `break_glass` | `disabled` or `maker_checker` | `maker_checker` | IP-D10 |
| `break_glass_max_hours` | 1–168 | 72 [P] | time box |

- **Not configurable:** transcripts are never visible by role. The only paths to a
  learner's institutional conversation are the learner's own share (E5) and an approved
  break-glass (E5) (G3).
- Fintech's C7 answer ("what should AVEN return to you") fills the first two keys. Until
  then, the defaults give non-instructors aggregates only.
- **Statement route.** `GET /api/inst/visibility?membership=<id>` (own membership) returns
  the policy as it applies to that membership: which roles see learner-level evidence,
  export, break-glass mode and maximum hours, and whether personal memory is on. F7 renders
  the plain statement from it.

## E5. Sharing and break-glass

### Learner share

- `POST /api/inst/conversations/{id}/share` creates a `conversation_share` row: the
  session, `audience = run_instructors`, `created_by` = the learner, `created_at`.
- `DELETE …/share` sets `revoked_at`. The effect is immediate, because each read checks for
  an unrevoked share.
- **Instructor reads** use `conversation.read.shared`, already in the permission table
  (`institution/authz/permissions.py:27` [V]). The relationship requires both an active
  `instructs` assignment to the session's Run and an unrevoked share. Every read writes
  audit `conversation.read` with `basis = share`.
- **Routes:**
  - `GET /api/inst/runs/{key}/shared-conversations` (list: learner name, title, shared at);
  - `GET /api/inst/shared-conversations/{share_id}` (read-only transcript).

### Break-glass (maker-checker, time-boxed, learner-visible)

| Step | Who | Route | Record |
|---|---|---|---|
| Request | owner or admin | `POST /api/inst/break-glass` (`membership_id` of the learner, `run`, `reason` ≥ 20 chars, `hours` ≤ `break_glass_max_hours`) | `break_glass` row `requested` |
| Approve or deny | a **different** owner or admin | `POST /api/inst/break-glass/{id}/approve` or `…/deny` | `approved` with `expires_at`; or `denied` |
| Notify | system | in the same transaction as approval: queue an email to the learner (template `break_glass_notice`); the learner's privacy page lists it (F7) | `outbound_email`, audit |
| Read | the requester | `GET /api/inst/break-glass/{id}/conversations[/…]` while approved and unexpired | audit per read, `basis = break_glass` |
| Close | either approver, or expiry | `POST …/revoke` | `revoked` |

- **New permissions:** `conversation.break_glass.request` and
  `conversation.break_glass.approve` (owner, admin). The service enforces
  `approver != requester`.
- **One owner or admin only.** If the tenant has a single owner or admin, break-glass
  cannot be approved. This is deliberate: the request stays pending and the dashboard says
  why.
- **Operators never qualify** (I11). Neither do AI components (I8).
- **Learner view.** `GET /api/inst/me/break-glass` lists every break-glass that targeted the
  caller: status, reason, period and requester role. It covers requested, approved, denied,
  revoked and expired requests, so a learner sees attempts as well as grants.
- **Email.** The `break_glass_notice` template names the organisation, the reason
  category, the period, and a link to the privacy page. It never includes transcript text.
  This is mail purpose `notice`, an addition to `MAIL_PURPOSE`
  (`institution/db/ddl.py:181` [V]).
- **Tables:**
  - `conversation_share`: `id`, `tenant_id`, `session_id`, `audience`, `created_by_person_id`,
    `created_at`, `revoked_at`.
  - `break_glass`: `id`, `tenant_id`, `learner_membership_id`, `run_id`,
    `requested_by_membership_id`, `reason`, `hours`, `status`, `approved_by_membership_id`,
    `approved_at`, `expires_at`, `revoked_at`, `created_at`.
  - The app may UPDATE status columns only. Audit carries the reads.

## E6. Evidence (IP-D35, IP-D24, G4)

### Record

`evidence` (append-only; `aven_app` has INSERT and SELECT only; I6):

| Column | Meaning |
|---|---|
| `evidence_id` | ULID assigned by the server before the write |
| `tenant_id`, `person_id`, `membership_id`, `enrollment_id`, `run_id` | who and where |
| `definition_version_id`, `node_id`, `activity_slot_id?` | which session and activity, version-pinned |
| `resource_version_ids` (jsonb array) | the material bound at the time (C4 textbook swap) |
| `kind` | `engagement`, `formative_feedback`, `instructor_judgement` |
| `source` | `system`, `tutor`, `instructor` |
| `advisory` | true for anything an AI produced (IP-D24) |
| `result` (jsonb) | structured only: `band` in `not_yet`, `developing`, `meets`, `exceeds`; `criteria` codes from the slot settings; for instructor judgements, an optional human `comment` of at most 1,000 chars |
| `model`, `model_route`, `evaluation_version` | provenance for advisory records; `evaluation_version` is the tutor rubric prompt version |
| `session_id`, `turn_id` | links to the institutional conversation; never the text |
| `supersedes?` | the record this one corrects |
| `created_at` | |

### Writers

| Kind | Written by | When |
|---|---|---|
| `engagement` | the turn executor (system) | first completed turn per learner, node and UTC day. A partial unique index stops duplicates. |
| `formative_feedback` | the tutor, through one institutional tool, `record_formative_feedback(slot_key, band, criteria[])` | when the model judges the learner's lab or case work in the current session. The tool takes `TenantContext`, person, Run and node **from the server context**. The model supplies only the slot key (validated against the current node's slots), the band and criteria codes (validated against the slot's rubric settings), never ids (I3, I8). |
| `instructor_judgement` | an assigned instructor, through `POST /api/inst/evidence/{id}/judgements` (`band`, `comment?`, `confirms` or `overrides`) | writes a new non-advisory record with `supersedes = <id>`; nothing is edited (IP-D24, I6) |

### Failure behaviour (IP-D35)

- The evidence insert commits in its own transaction, with provenance, before the tool
  returns success.
- If PostgreSQL fails, the tool returns an error. The tutor then tells the learner the
  progress could not be recorded. `store_unavailable_total` increments.
- Nothing is written to SQLite, and nothing claims the evidence was saved. The turn does
  **not** claim to be one transaction with its evidence.

### Read routes

| Route | Permission | Returns |
|---|---|---|
| `GET /api/inst/me/evidence?run=` | own | the learner's records |
| `GET /api/inst/runs/{key}/evidence?view=session|outcome|learner&learner=` | `evidence.read.run`: instructor of the Run; owner, admin or advisor learner-level only if `evidence_learner_level` includes them, otherwise aggregates | F9 views |
| `GET /api/inst/runs/{key}/evidence.csv` | `evidence.read.run` and `evidence_export` | CSV with the D7 formula guard |

**Superseded records.** Views show the latest record of each supersession chain, with the
history available on the learner detail view.

## E7. LLM route policy (IP-D28, Q-B)

No provider, model or region is chosen in this draft. The route list is deployment
configuration that only the operator can set, and it comes from Q-B's approval.

- **Settings.** `institution` settings gain `llm_routes`, a list of approved routes:
  - `route_id`;
  - `provider` and `model` (as resolved by the model catalog);
  - `base_url_host`;
  - `region` (as stated by the provider);
  - `data_classes` (must include `institutional_conversation`);
  - `zero_data_retention` (bool);
  - `price`: `currency`, `input_per_mtok`, `output_per_mtok`, `price_version`.

  The list is validated at startup. **There is no default: an empty list means no
  institutional call can run.**
- **Call guard.** `CallMeasurement` (E-F8) gains a registered pre-call guard. In
  institutional context, it refuses any call whose `(provider, model)` is not in
  `llm_routes`, with `llm.route_unapproved`. This covers chat and title generation.
  Query embedding for KB retrieval uses the same check through the embedding provider's
  measurement path. If a path is found with no measurement, it is refused in institutional
  context until it gets one (test E13-6).
- **Readiness.** The `llm_routes_approved` fact (B5, `go_live`) must be stated by an owner
  before E10's gate opens. The fact records the approval; the setting enforces it.
- **Logs.** Each usage row (E8) records `route_id`, provider, model and region (IP-D28).

## E8. Usage and quotas (IP-D29, I12, G11, Q-G)

### Usage sink

`CallMeasurement.finish` calls the registered usage sink instead of the hard-coded ledger
(E-F8).
- **Personal context:** the existing `record_call` path, unchanged.
- **Institutional context:** an `llm_usage` row in PostgreSQL. Nothing is written to
  `usage.sqlite3`.
  - Columns: `id`, `tenant_id`, `person_id`, `context_ref_id`, `run_id`, `capability`,
    `session_id`, `turn_id`, `route_id`, `model`, `prompt_tokens`, `completion_tokens`,
    `total_tokens`, `estimated_cost`, `price_version`, `at`.
  - `estimated_cost` comes from the route's price (E7).
  - Append-only: INSERT and SELECT only.

### Quotas

`policy.quotas` becomes a typed `set_policy` field, approved through a release. **Values
come from Q-G after the load estimate. None are invented here.**

| Key | Meaning |
|---|---|
| `learner_daily_tokens` | total tokens per learner per UTC day, across institutional contexts in this tenant |
| `org_monthly_cost` | estimated cost per calendar month (UTC), in the route price currency |
| `concurrent_turns` | institutional turns running at once in the tenant |

- **Checked before every institutional LLM call** (I12), by the call guard. A turn is also
  refused before it starts when a limit is already reached.
- **Counters.** Daily and monthly counters are kept in process, seeded from `llm_usage` at
  startup and updated by the sink. One worker makes this exact (IP-D37). It is recorded as
  a multi-worker blocker beside the rate limiter (ADR-014).
- **Concurrency.** `concurrent_turns` is an in-process semaphore checked against
  `inst_turn` running rows at startup.
- **Messages.**
  - An exceeded quota refuses with `quota.exceeded` (429) and a message naming which limit
    and when it resets. There is no degraded answer.
  - A missing quota key refuses every institutional turn with `quota.unconfigured`. A
    turn without a cap cannot run (I12).
- **Overshoot.** One call's tokens are not known until it returns, so a limit can be
  exceeded by at most the last call. This is reported, not hidden.
- **Usage route.** `GET /api/inst/usage?month=` (owner, admin) returns totals by day, Run
  and capability, plus the caps (F5).

## E9. Personal memory opt-in, and departure

### Opt-in (CUJ 5, C5 step 5)

- **Table.** `membership_preference`: `tenant_id`, `membership_id`,
  `personal_memory_enabled` (default false), `updated_at`.
- **Route.** `PUT /api/inst/memberships/{id}/personal-memory` (own membership only),
  audited as `preference.personal_memory`.
- **Effect in an institutional turn:**
  - Off: no memory references, no `read_memory` tool, no learning-journal injection.
  - On: the executor's existing read (E-F9) reads the Person's personal memory **at
    runtime**, and the `read_memory` tool mounts.
  - In both cases, **`write_memory` never mounts** in institutional context. Institutional
    conversation content must not be written into personal stores (I5).
- **Mechanism.** These are flags on the shaped payload from
  `InstitutionalAccessPolicy.apply_turn_policy` (C5), read by `tool_composition` and the
  executor.

### Departure export (CUJ 9)

The `person.departure` job is enqueued by D6 `membership.end`.
1. Re-load the ended Membership. Refuse if it is active again.
2. Collect the learner's institutional records in this tenant: all `evidence` rows, and
   the learner's own institutional conversations (**E-Q2: owner to confirm conversations
   are included**).
3. **Signed bundle.** Write a JSON bundle with `source` (organisation display name, tenant
   key), `exported_at`, `schema: aven.institution-export/v1` and the records. Sign it with
   Ed25519 using the deployment's export signing key (Secrets Manager), and include the
   public key id.
4. **Write into the learner's personal store** under
   `<person workspace>/imports/institution/<tenant_key>-<date>.json`. This runs in a
   personal scope for that Person. It is the one sanctioned flow from institutional to
   personal data, because the export is the learner's own copy (IP-D11) and is labelled
   with its source.
5. Insert `departure_export` (`id`, `tenant_id`, `membership_id`, `sha256`, `signed_at`,
   `key_id`) and audit `departure.export`.

The organisation keeps its rows under its retention policy (Q-C). The job is idempotent per
Membership.

## E10. Turning institutional turns on

`InstitutionalAccessPolicy.apply_turn_policy` stops raising `institution.turns_disabled`
only when **all** of these hold. Each one is checked on every turn, not cached:

1. The setting `institutional_turns_enabled` is true. It is operator-set and false by
   default.
2. `llm_routes` is non-empty (E7), and the readiness fact `llm_routes_approved` is stated.
3. All three `policy.quotas` keys are set (E8).
4. The requested capability is in the institutional allowlist. In S7 that is `chat` only
   (E2). Everything else is refused with `capability.unavailable`.
5. The C5 assembly passes (S5): principal, context, Run, enrollment or assignment, node,
   bindings.

The shaped payload then carries:
- the bound KB ids;
- node material;
- `memory` flags (E9);
- `tools`: the institutional allowlist only, i.e. `record_formative_feedback` plus RAG
  retrieval over the bound KBs. Client-supplied tools are dropped (S5 `shape_payload` [V]).

**Instructors.** An instructor in a Run context may chat to preview the tutor. Their turns
write no evidence: the tool refuses for non-learner memberships.

## E11. Failure behaviour (CUJ 7, CUJ 8)

| Failure | Behaviour |
|---|---|
| PostgreSQL unreachable at turn start | `store.unavailable` (503); the personal context keeps working; `store_unavailable_total` alert |
| PostgreSQL fails mid-turn (event flush, message write) | the turn transitions to `failed` if the store can be written, otherwise the socket gets an error frame; no SQLite write; nothing reports success |
| Evidence write fails | E6 failure behaviour |
| Job without context (`person.departure`, ingestion) | `MissingContext`, no retry, audit (S2 `context_task` [V]) |
| Quota or route gate | refused before the call (E7, E8) |

## E12. Files (S7)

| Path | Change |
|---|---|
| `deeptutor/institution/db/ddl.py`, `tables.py`, `privileges.py`, `migrations/versions/0008_conversations_evidence.py` | E3, E5, E6, E8, E9 tables |
| `deeptutor/institution/conversations/{__init__,store,routes_service}.py` | `PgConversationStore`, sharing, break-glass |
| `deeptutor/institution/evidence/{__init__,repository,tool}.py` | E6 |
| `deeptutor/institution/usage.py`, `deeptutor/institution/llm_routes.py` | E7, E8 |
| `deeptutor/institution/departure.py` | E9 |
| `deeptutor/institution/authz/permissions.py`, `authz/policy.py` | E5 permissions; E10 gate |
| `deeptutor/services/session/__init__.py`, `services/session/scope.py`, `services/session/sqlite_store.py` (`get_sqlite_session_store` refusal) | E3 seams (personal behaviour unchanged) |
| `deeptutor/agents/_shared/tool_composition.py` | E-F3, E9 tool rules |
| `deeptutor/services/llm/metrics.py` | pre-call guard and usage sink seams (no-ops in personal) |
| `deeptutor/services/session/turns/executor.py` | engagement evidence hook; memory flags |
| `deeptutor/api/routers/institution_conversations.py`, `institution_evidence.py` (new) | E3, E5, E6, E8, E9 routes |
| `deeptutor/api/main.py` | institutional startup recovery |
| `spec/backend/institution.md`, ADR-012, ADR-013 | contract and ADRs |

## E13. Tests that define "done" for E

1. **Store placement (G4, I5).**
   - After an institutional turn, rows exist in `inst_session`, `inst_message` and
     `inst_turn`.
   - The Person's `chat_history.db`, `usage.sqlite3` and memory files are byte-identical
     to before (file hash scan).
2. **Routing.**
   - Institutional context returns the PostgreSQL store. Personal context returns SQLite.
   - No context raises.
   - `get_sqlite_session_store()` raises in institutional context.
   - Scope keys differ per context.
3. **Subset conformance.** The shared suite passes on SQLite and PostgreSQL. Each
   unsupported method raises `StoreRefused`.
4. **Privacy (G3).**
   - An instructor without a share gets 404, audited.
   - A share, then a revoke, takes effect immediately.
   - Break-glass: the requester cannot approve their own request; reads before approval
     and after expiry are refused; every read is audited; the learner gets the email and
     the privacy-page entry.
   - Operators are refused everywhere.
5. **Evidence (G4, I6).**
   - `aven_app` UPDATE and DELETE on `evidence` and `llm_usage` are denied.
   - A judgement supersedes and does not edit.
   - The tool rejects a model-supplied slot outside the current node.
   - A PostgreSQL failure makes the tool report failure, with no SQLite write.
6. **Routes (IP-D28).**
   - An unapproved model is refused before the call.
   - An empty `llm_routes` keeps turns refused.
   - Embedding calls in institutional context are covered.
7. **Quotas (I12, G11).**
   - Each limit refuses with the named reason.
   - A missing quota key refuses.
   - Concurrency is enforced.
   - Usage rows carry tenant, context, capability, route and cost.
8. **Gate (E10).** Each of the five conditions on its own keeps turns refused. All five
   together allow a `chat` turn. `mastery` is refused.
9. **Memory opt-in (CUJ 5).**
   - Off: no memory content in the prompt.
   - On: memory is read, and the personal memory files are unchanged after the turn.
   - `write_memory` is never mounted.
10. **Outage (CUJ 7).** Stopping PostgreSQL mid-session refuses the next institutional turn
    with 503. A personal turn in the same browser session succeeds.
11. **Departure (CUJ 9).**
    - After `membership.end`, the export file exists in the personal workspace and its
      signature verifies.
    - Re-running the job makes no second file.
    - The next request in the cohort context is refused.
12. **Recovery.** A turn left `running` before a restart is `failed (worker_lost)` after
    startup.
13. **Live LLM.** At most 4–5 live prompts in total, against an approved test route. All
    other tests use a stubbed provider (project testing rule).

## E14. Owner questions raised by this draft

| ID | Question | Recommendation |
|---|---|---|
| E-Q1 | Split IP-D35's mastery adapter into a later S7b, with institutional context limited to `chat` in S7? | yes (E2) |
| E-Q2 | Does the departure export include the learner's own institutional conversations, or evidence only (CUJ 9 names evidence)? | include them: they are the learner's own words |
| E-Q3 | Default `break_glass_max_hours` | 72 |

Q-B (routes) and Q-G (quota values) stay open. E builds the mechanisms and refuses turns
until they are answered.
