# Sub-draft E — Institutional Conversations, Evidence, Usage and Quotas

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).
Slice: **S7** ([G §4.1](G_detailed_implementation.md#41-slices-and-dependencies)).

**Binding invariants:** I2, I3, I4, I5, I6, I7, I8, I11, I12, I13, I15.
**Decisions implemented:** IP-D09, IP-D10, IP-D11 as amended by IP-D35, IP-D24, IP-D28,
IP-D29, IP-D35 (sequenced, E2), IP-D37.
**Goals and journeys:** G3, G4, G5, G11; CUJ 4, 5, 7 (amended, E13), 8, 9.

**Status:** revision 2, 2026-11-12, after the fresh review
([goldfish_review_E.md](../goldfish_review_E.md), 26 findings, resolved in §E16). Awaiting
owner approval. No S7 code exists. Institutional turns stay refused
(`institution.turns_disabled`) until every gate in E11 passes.

Evidence markers: **[V]** verified in the repository on 2026-11-12 with `path:line`
(paths under `deeptutor/`); **[P]** proposed; **[U]** unverified.

--------------------------------------------------------------------------------

## E1. Problem and verified facts

S5 assembles an institutional turn and then refuses it (ledger S5 [V]). The review showed
that the personal chat pipeline cannot simply be pointed at a PostgreSQL store. It reaches
personal data along many paths, because **during an institutional request the Person's
personal user is installed** (`api/institution_deps.py:97-111,158` [V]). Every personal
store therefore resolves, and can be written.

| # | Fact | Evidence [V] |
|---|---|---|
| E-F1 | The `/ws` turn path receives its session store by injection: `StoreProvider.get()` → `get_session_store()`, kept as `self.store` | `app/service.py:108-110`; `app/container.py:32-34,49-60`; `services/session/turns/lifecycle.py:45` |
| E-F2 | A chat turn calls 26 session-store methods, plus the submission methods `reserve_submission`, `submission_turn`, `replace_submission` and `retire_submission` (looked up with `getattr`) | inventory 2026-11-12; `app/service.py:213-216`; `services/session/turns/request_preparer.py:218-1142`; `services/session/context_builder.py:632-778`; `services/session/turns/title_service.py:52-147` |
| E-F3 | The chat pipeline mounts tools by composition. `write_memory`, `learning_update`, `cron`, `web_fetch`, `github`, `ask_user` and workspace tools are always mounted. Notes, mastery navigation, `exec`, `question_bank` and `load_tools` mount by flag. `workspace_export` is added after composition. `builtin_whitelist` cannot remove the workspace tools or `workspace_export`. | `agents/_shared/tool_composition.py:299-318`; `agents/loop/pipeline.py:753-809` |
| E-F4 | `shape_payload` copies the whole client payload and overrides only KBs, tools and partner. `memory_references`, notebook, book, reading and history references, `attachments`, `mcp`, `llm_selection`, `course_id` and `workspace_mode` all survive. | `institution/content/assembly.py:106-125` |
| E-F5 | A chat turn opens the Person's personal `mastery.sqlite3` through `learner_has_topics()`. `LearningStore()` has no context check. | `learning/storage.py:400`; review GF-E3 |
| E-F6 | Attachments uploaded in a chat are written into the personal workspace | `services/session/turns/executor.py:335-363`; `attachment_store.py:282-316` |
| E-F7 | Store caches key on `StoreScope.cache_key = f"{backend}:{resource}:{owner_id}"`, with no context | `services/session/scope.py:20-26` |
| E-F8 | Turn recovery and per-user preference migration are skipped in the institutional profile | `api/main.py:157-158,321,337` |
| E-F9 | `LearningStore` has 14 public write methods across the class and no interface | `learning/storage.py:803-2025` |
| E-F10 | Usage is written by `record_call` to `<user_root>/usage.sqlite3`, from `CallMeasurement.finish`. Write errors are swallowed. No cost is computed. Nested measurement disables itself. Embedding calls are not measured at all. | `services/llm/usage_ledger.py:37-73`; `services/llm/metrics.py:120-180`; `services/llm/types.py:57`; `services/embedding/` (no `CallMeasurement`) |
| E-F11 | `read_memory` output is stored as a `tool_result` event, so it would be persisted with the conversation | `tools/builtin/__init__.py:1129-1152`; event persistence `lifecycle.py:743` |
| E-F12 | The WebSocket handshake closes every institutional context with 4403. Every other `InstitutionError` closes with 4001. | `api/institution_deps.py:146-155` |
| E-F13 | In the institutional profile, *personal* requests also authenticate against PostgreSQL | `institution/identity/__init__.py:164-183` |
| E-F14 | Concurrency is limited per session only | `request_preparer.py:840-848`; `services/session/sqlite_store.py:1614-1628` |

**Ledger correction.** The 2026-11-12 ledger entry said only one call reaches SQLite during
a chat turn. E-F3 to E-F6 show that is wrong. The ledger is corrected in the same change.

## E2. Scope for the pilot, and the amendments it needs (owner ruling E-Q1)

IP-D35 requires "the mastery engine refactored behind a storage interface, both adapters
passing a shared behavioural contract". That is 14 write methods plus transactions and
projections (E-F9), about 2–3 engineer-weeks [U]. Fintech's journey (CUJ 4; 05 §4) needs
three things:
- a tutor grounded in the session's material;
- lab and case help;
- formative feedback recorded as advisory evidence.

**Proposal [P]:**
- **S7:** the institutional surface is one **cohort tutor**:
  - grounded chat over the bound KBs (E4);
  - **formative feedback on submitted work** (E7), which writes the evidence.
  - Mastery, practice, quizzes, explainers, imports, books, notebooks, attachments, web
    tools and memory writes are unavailable in institutional context.
- **S7b (later, its own approval):** the mastery storage interface and PostgreSQL adapter
  (IP-D35), enabling `mastery` in institutional context.

**This changes more than sequencing.** The owner must approve these amendments together:

| Text | Amendment |
|---|---|
| IP-D35 conditions | "the mastery engine is refactored…" applies at S7b. Until then, mastery is unavailable in institutional context and `LearningStore` cannot open in a sealed turn (E3). |
| CUJ 4 "Practice results are written as append-only evidence" | "Feedback on submitted lab and case work is written as append-only evidence" (E7) |
| G §4.1 S7 deliverables | "mastery storage interface" moves to S7b |
| Go-live (G §7.8) | **does not wait for S7b** (recommended); the owner may decide otherwise |

G4 itself is met by the E7 evidence record.

## E3. The sealed institutional turn

The core rule: **an institutional turn runs with no personal user installed.**
- The institutional WebSocket and HTTP authenticators install the Person principal and the
  institutional ContextRef. They **do not** call `_install_person_user` for an institutional
  context. They still do so for the Person's personal context.
- Any code that resolves a personal path during the turn therefore reaches the missing-user
  policy and raises `MissingContextError` (I2, ledger S1 [V]). That covers `LearningStore`,
  memory, attachments, the usage ledger, `get_sqlite_session_store`, partners and workspace
  tools.
- **A personal store cannot be written by accident; the attempt fails loudly.**

What the turn needs is supplied **explicitly**, never by reinstalling the personal user:

| Need | Supplied by |
|---|---|
| Session store | the store resolver (E5) |
| Deployment settings, model catalog | `paths.deployment_settings_paths()` (ledger contradiction 1 [V]) |
| Model client | the pinned route factory (E9) |
| Knowledge | the bound `org:` KBs through `InstitutionalAccessPolicy.resolve_kb` (S5 [V]) |
| Personal memory (opt-in only) | the explicit reader (E10) |

**Sealed-turn inventory (first S7 task).** A test runs a full stubbed-LLM institutional turn
with the scope sealed. Each `MissingContextError` it raises is a site that assumed a
personal user. Each site is fixed by one of:
- short-circuiting it in institutional context (for example `learner_has_topics` → no
  topics);
- supplying the value explicitly (table above);
- refusing the feature in institutional context.

Reinstalling the personal user is never a fix. The inventory and its dispositions are
recorded in the ledger. The number of sites is unknown [U]; the review found at least five.

## E4. Turn construction

`InstitutionalAccessPolicy.apply_turn_policy` **builds** the payload. It never copies the
client's payload (fixes E-F4).
- **Accepted from the client:**
  - `content` (text only);
  - `session_id`;
  - `node_key`, the session the learner opened, validated by C5 assembly (S5 [V]);
  - `regenerate`;
  - `client_submission_id`;
  - an `ask_user` answer.

  Everything else is discarded, including attachments, references, `memory_references`,
  `llm_selection`, `mcp`, `workspace_mode`, `course_id`, tools, KBs and partner. A request
  carrying attachments is refused with `capability.unavailable` rather than silently
  stripped, so the learner knows.
- **Set by the server:**
  - `capability = chat` and `workspace_mode = chat`;
  - KB ids from C5;
  - node material;
  - the pinned route id (E9);
  - the memory flag (E10).
- **Tools.** The institutional turn **replaces** the composed tool list after every
  composition step, including `workspace_export`. Personal tools are never constructed. The
  institutional tool set is exactly:
  - `rag_search`, over the bound `org:` KBs only;
  - `ask_user`.

  A test asserts set **equality**, not just the absence of specific tools.
- **Pseudonymisation (IP-D28).** The prompt names the learner only as "the learner". No
  email, name or external id enters any prompt. The organisation name, session title,
  objectives and bound material may appear.

## E5. Institutional conversation store

### Routing (SP-2 fallback)

1. **Resolver.** `get_session_store()` consults a registered resolver.
   - Institutional context → `PgConversationStore` bound to
     `(tenant_id, person_id, context_ref_id)`.
   - Personal context → the existing personal store.
   - No context → raise.
2. **Direct SQLite refused.** `get_sqlite_session_store()` and `_for()` raise in
   institutional context. In a sealed turn they already raise through the missing-user
   policy (E3); the explicit check gives a clearer error.
3. **Scope key.** `StoreScope` gains `zone` and `tenant_id`. The institutional key is
   `pg:<tenant_id>:<context_ref_id>:<person_id>` (E-F7).
4. **Process-wide loops.** Startup recovery (below) iterates personal and institutional
   stores explicitly. Personal usage statistics, doctor and the workspace-move guard stay
   personal only.

### Methods

`PgConversationStore` implements the E-F2 set. **Every query filters by `tenant_id`,
`person_id` and `context_ref_id`.** Unsupported methods raise `StoreRefused`, and there is
no fallback (I4).

| Group | Methods |
|---|---|
| Sessions | `create_session`, `get_session`, `ensure_session`, `list_sessions`, `search_sessions`, `update_session_title`, `update_session_preferences`, `update_summary`, `soft_delete_session`, `restore_session` |
| Turns | `create_turn`, `begin_turn`, `get_turn`, `get_active_turn`, `list_active_turns`, `transition_turn`, `update_turn_status` |
| Submissions (duplicate send and resend) | `reserve_submission`, `submission_turn`, `replace_submission`, `retire_submission` |
| Events | `append_events`, `append_turn_event`, `get_events`, `get_turn_events` |
| Messages | `add_message`, `delete_message` (regenerate: **marks superseded**, no row deleted), `get_messages`, `get_messages_for_context` (skips superseded), `get_last_message`, `link_turn_message` |

- **Refused:** `hard_delete_session` and `delete_session`. Physical deletion follows
  retention (Q-C) through an operator metadata command.
- **Conformance.** One behavioural suite for this set runs against SQLite and PostgreSQL
  (G §6.3).

### Tables (migration `0008_conversations_evidence`)

| Table | Key columns | `aven_app` |
|---|---|---|
| `inst_session` | `id`, `tenant_id`, `person_id`, `context_ref_id` (not null), `membership_id`, `run_id`, `title`, `preferences`, `compressed_summary`, `summary_up_to_msg_id`, `deleted_at`, `created_at`, `updated_at` | SELECT, INSERT, UPDATE |
| `inst_message` | `id`, `tenant_id`, `session_id`, `parent_message_id`, `role`, `content`, `events`, `metadata`, `turn_id`, `superseded_at`, `created_at` | SELECT, INSERT, UPDATE (`superseded_at`, link) |
| `inst_turn` | mirrors the SQLite turn columns: `id`, `tenant_id`, `session_id`, `status`, `capability`, `owner_id`, `fencing_token`, `failure_code`, `retryable`, `error`, `submission_id`, `started_at`, `updated_at`, `finished_at` | SELECT, INSERT, UPDATE |
| `inst_turn_event` | `tenant_id`, `turn_id`, `seq`, `event`, `created_at` | SELECT, INSERT |
| `inst_submission` | the turn-submission ledger behind the four submission methods | SELECT, INSERT, UPDATE |

- No conversation table grants DELETE. All of them join `NO_DELETE_TABLES` (D5).
- The repository checks that a session's ContextRef is institutional before inserting. This
  is a repository check, not a database check, and a test covers it.
- A partial unique index allows one active turn per session (E-F14).
- No transcript text appears in logs, audit `detail` or metrics (IP-D39 condition 3).

### Recovery

At institutional startup:
1. Every `inst_turn` in `queued`, `running` or `waiting_input` becomes `failed`
   (`worker_lost`). One worker means none of them can still be live (IP-D37).
2. Each Person's personal turns are recovered with the existing `TurnRecoveryService`, once
   per personal scope on disk. This closes ledger contradiction 2.

### Routes

| Route | Permission | Effect |
|---|---|---|
| `GET /api/inst/conversations?run=` | own | the caller's sessions in that Run context |
| `GET /api/inst/conversations/{id}` | own | the session with its non-superseded messages |
| `PATCH /api/inst/conversations/{id}` | own | rename |
| `DELETE /api/inst/conversations/{id}` | own | soft delete |

Each route requires `X-AVEN-Context`, and the session's `context_ref_id` must equal it
(I3).

## E6. WebSocket

- **Path allowlist.** An institutional `context_ref_id` is accepted on `/ws` only. Every
  other WebSocket endpoint (partners, books, the quiz judge, knowledge progress) closes a
  non-personal context with 4403 (fixes the HTTP-only guard).
- **Handshake.** `/ws` no longer closes institutional contexts unconditionally (E-F12).
  Instead, each turn checks the E11 gate and sends an error frame with the refusal code.
- **Close codes:**

| Code | Meaning |
|---|---|
| 4401 | authentication expired. The client refreshes, then reconnects (F). |
| 4403 | context invalid or not allowed on this path |
| 4404 | profile refusal (unchanged) |

- **Turn-level refusals** are error frames, not closes: `institution.turns_disabled`,
  `quota.*`, `llm.route_unapproved`, `store.unavailable`, `capability.unavailable`.

## E7. Submissions, feedback and evidence (IP-D35, IP-D24, IP-D37, G4)

### Why submissions

IP-D37 says "a transcript never automatically becomes evidence". Evidence is therefore
written **only after an explicit learner action**: submitting work on an activity slot for
feedback. Nothing in a chat transcript is turned into evidence, and no chat tool writes
evidence. This removes the path by which a prompt or a bound document could make the model
write evidence.

### Policy gate (Fintech C6)

`policy.submissions` is a typed `set_policy` field, set by release:
- `disabled` is the default. Submission routes refuse until it changes.
- `formative_only`: AVEN holds the submitted text or link for feedback. The learner and the
  Run's assigned instructors can see it. This satisfies IP-D10's "submissions visible to
  instructors".

C6 ("where are labs submitted; should AVEN hold submissions") decides the value. Until it
is answered, nothing is submitted. This is a config gate; no answer is assumed.

### Flow

1. **Submit.** `POST /api/inst/runs/{run_key}/nodes/{node_key}/slots/{slot_key}/submissions`
   with `text` (at most 20,000 characters) or an `https` link. It requires
   `evidence.submit.self` (learner, own active enrollment, released node).
   - Writes a `work_submission` row (institutional record class).
   - Enqueues `submission.evaluate` with the learner as principal and the ContextRef.
   - A resubmission is a new row with `supersedes`.
2. **Evaluate.** The job re-validates the context (S2 `context_task` [V]). It calls the
   **evaluation route** (E9) once, with structured output, using:
   - the slot's rubric;
   - the node objectives;
   - the bound material titles;
   - the submission.

   The prompt never includes the learner's name or email. The model returns `band` and
   `criteria` codes, plus a short feedback text.
3. **Record.** One transaction writes:
   - `submission_feedback`: feedback text, visible to the learner and assigned
     instructors;
   - `evidence`: the advisory record, structured only.
4. **Failure.** If the call fails or PostgreSQL is down, the submission stays `pending`
   and the job retries. The UI shows "feedback pending", never success.

### Rubric

`activity_slot.settings.rubric` = `{criteria: [{code, title, bands: {not_yet, developing,
meets, exceeds}}]}`. It is validated by B3 against a template `slot_settings_schema` for
`lab` and `case`. Template `professional-programme@1.1.0` adds it. The rubric content is
organisation configuration and comes from Fintech's material.

### Evidence record

`evidence` is append-only: INSERT and SELECT only (I6).

| Column | Meaning |
|---|---|
| `evidence_id` | ULID assigned before the write |
| `tenant_id`, `person_id`, `membership_id`, `enrollment_id`, `run_id` | who and where |
| `definition_version_id`, `node_id`, `activity_slot_id` | which session and activity, version-pinned |
| `resource_version_ids` | the material bound at the time |
| `kind` | `formative_feedback` or `instructor_judgement` |
| `source` | `tutor` (the evaluation call) or `instructor` |
| `advisory` | true for `formative_feedback` (IP-D24) |
| `submission_id` | the work evaluated |
| `result` | `band` plus `criteria` codes; for a judgement, an optional human `comment` of at most 1,000 chars |
| `route_id`, `model`, `evaluation_version` | provenance, from the evaluation call's pinned route and the rubric prompt version |
| `supersedes?` | the record this one corrects; a **partial unique index on `supersedes`** allows one successor, so a concurrent second judgement gets `evidence.superseded` (409) |
| `created_at` | |

### Permissions (added to G §5.6)

| Permission | Who | Relationship |
|---|---|---|
| `evidence.submit.self` | learner | own active enrollment; the job writes on the learner's behalf, `actor_type = system`, `on_behalf_of` = the learner (I8: no more than the learner's own authority) |
| `evidence.read.run` (existing) | instructor; owner, admin and advisor per policy (E8) | instructs the Run |
| `evidence.judge` | instructor | instructs the Run |
| `submission.read.run` | instructor | instructs the Run |

### Routes

| Route | Permission |
|---|---|
| `GET /api/inst/me/evidence?run=`, `GET /api/inst/me/submissions?run=` | own |
| `GET /api/inst/runs/{key}/evidence?view=session|outcome|learner&learner=` | `evidence.read.run`; learner-level only per E8, otherwise aggregates |
| `GET /api/inst/runs/{key}/submissions/{id}` | `submission.read.run` |
| `POST /api/inst/evidence/{id}/judgements` (`band`, `comment?`, `confirms` or `overrides`) | `evidence.judge` |
| `GET /api/inst/runs/{key}/evidence.csv` | `evidence.read.run` and `evidence_export` (E8); D7 formula guard; requires the `X-AVEN-Request: 1` header, so a cross-site navigation cannot trigger an audited export |

**Activity counts** for the dashboard (F) come from operational metadata (`inst_turn`,
`work_submission` counts), never from transcripts.

## E8. Visibility, sharing and break-glass (IP-D10)

### Visibility policy

`policy.visibility` becomes a typed `set_policy` field. Today it is a free dict
(`institution/config/ops.py:189` [V]).

| Key | Values | Default |
|---|---|---|
| `evidence_learner_level` | subset of `owner`, `admin`, `advisor` | `[]` (aggregates only; assigned instructors always see learner level) |
| `evidence_export` | subset of `owner`, `admin`, `advisor`, `instructor` | `[]` |
| `break_glass` | `disabled` or `maker_checker` | `maker_checker` |
| `break_glass_max_hours` | 1–168 | 72 [P] |

Fintech's C7 answer fills the first two keys. Transcripts are never visible by role. The
only routes to them are a learner share and an approved break-glass.

`GET /api/inst/visibility?membership=` (own membership) returns the policy **as it applies
to that learner**, per audience. F renders the plain statement from it.

### Share (snapshot)

- `POST /api/inst/conversations/{id}/share` creates `conversation_share` with
  `up_to_message_id` = the latest message. Instructors see the conversation **up to that
  message only**. Sharing again moves the watermark.
- `DELETE …/share` sets `revoked_at`.
- **Instructor read.** It uses `conversation.read.shared` (existing,
  `institution/authz/permissions.py:27` [V]) and requires an active `instructs` assignment to
  the session's Run. The read checks for an unrevoked share and writes audit
  `conversation.read` (`basis = share`) **in one unit of work**.
- **Routes:**
  - `GET /api/inst/runs/{key}/shared-conversations`;
  - `GET /api/inst/shared-conversations/{share_id}`.

### Break-glass (maker-checker, time-boxed, learner-visible)

| Step | Who | Route |
|---|---|---|
| Request | owner or admin (`conversation.break_glass.request`) | `POST /api/inst/break-glass`: `learner_membership_id` (must be a learner Membership), `run`, `reason_code` (`safety`, `conduct_investigation`, `legal_request`, `learner_request`), `reason` text (20–1,000 chars, kept in the row, not in audit), `hours` |
| List | owner or admin | `GET /api/inst/break-glass?status=` |
| Approve or deny | owner or admin (`conversation.break_glass.approve`) **who is a different Person**; the service compares `person_id`, not Memberships, because one Person may hold both owner and admin | `POST /api/inst/break-glass/{id}/approve` or `/deny` |
| Notify | system, in the approval transaction | `break_glass_notice` email (mail purpose `notice`, added to `MAIL_PURPOSE`, `institution/db/ddl.py:181` [V]): organisation, `reason_code`, period, privacy-page link; never transcript text |
| Read | **the requester only** | `GET /api/inst/break-glass/{id}/conversations`, `GET /api/inst/break-glass/{id}/conversations/{session_id}`; audit per read with `basis = break_glass` |
| Close | requester, approver, or expiry | `POST /api/inst/break-glass/{id}/revoke` |
| Learner view | the learner | `GET /api/inst/me/break-glass`: every request about them, in every status |

- **Scope.** The learner's sessions in that Run that exist at approval time, including
  soft-deleted ones. Sessions created later are not included.
- **No second Person.** If the tenant has no second owner or admin Person, the request stays
  pending, and `GET /break-glass` marks it `cannot_be_approved: single_admin`.
- **Exclusions.** Operators never qualify (I11). AI components never qualify (I8).
- **Tables:**
  - `conversation_share`: `id`, `tenant_id`, `session_id`, `up_to_message_id`,
    `created_by_person_id`, `created_at`, `revoked_at`.
  - `break_glass`: `id`, `tenant_id`, `learner_membership_id`, `run_id`,
    `requested_by_person_id`, `requested_by_membership_id`, `reason_code`, `reason`, `hours`,
    `status`, `approved_by_person_id`, `approved_at`, `expires_at`, `revoked_at`,
    `created_at`.
  - Both join `NO_DELETE_TABLES`.

**Safety-flag excerpts (IP-D10)** need a safety classifier, which the register lists as a
future capability (05 §3). They are **deferred**. The register row gets a note (E15).

## E9. LLM routes (IP-D28, Q-B)

No provider, model or region is chosen here.

- **Settings.** The operator-only `llm_routes` setting lists approved routes:
  - `route_id`, `purpose` (`chat`, `evaluation`, `embedding`);
  - provider, model, `base_url_host`, region;
  - `data_classes`;
  - `zero_data_retention`;
  - `price` (`currency`, `input_per_mtok`, `output_per_mtok`, `price_version`);
  - a `credential_ref` (`env:` or `file:` secret reference; settings rule, ledger S1 [V]).

  It is validated at startup. **There is no default.**
- **Pinned.** An institutional call is built by `InstitutionalRouteClientFactory` from the
  route for its purpose, with the **deployment** credential.
  - The learner's `llm_selection`, model profiles and own credentials are never consulted.
  - A learner's API key or base URL therefore cannot serve an "approved" model name.
- **Guard.** It runs at the provider entry points: `measure_provider_call`,
  `instrument_client` and the embedding client entry. In institutional context it refuses
  any call not built by the factory, with `llm.route_unapproved`.
  - It does not depend on `CallMeasurement` nesting (E-F10).
  - Embedding calls get a measurement and usage path through the same factory.
- **KB ingestion (S5 amendment).** `kb.ingest` embeds institutional content, so it must use
  the `embedding` route. Without one, ingestion items fail with
  `llm.route_unapproved` and the release stays `degraded` until a route is set.
- **Readiness.** The `llm_routes_approved` fact (B5) must be stated (E11).

## E10. Personal memory opt-in (CUJ 5, C5 step 5)

- **Storage.** `membership_preference` (`tenant_id`, `membership_id`,
  `personal_memory_enabled` default false, `updated_at`).
- **Route.** `PUT /api/inst/memberships/{id}/personal-memory`, own membership only, audited.
- **When on.** An explicit reader opens **only** the Person's personal memory summary, by
  person id, read-only. Its text goes into the **system prompt** for that turn.
  - It is never a tool. `read_memory` and `write_memory` never mount (E4).
  - It is never stored in `inst_message` or `inst_turn_event` (E-F11). The system prompt is
    not persisted.
- **Disclosure (E-Q4).** The tutor's *answers* may reflect personal memory, and answers are
  part of the institutional transcript. The F statement says so next to the toggle.
- **When off,** no personal data of any kind enters the turn.

## E11. Turning institutional turns on

A `chat` turn or a submission evaluation runs only when **all** of these hold. Each is
checked per turn or job, never cached:
1. `institutional_turns_enabled` is true. It is operator-set and false by default.
2. `llm_routes` has a route for the purpose, and `llm_routes_approved` is stated.
3. All `policy.quotas` keys are set (E12).
4. The surface is allowed. In S7 that is the cohort tutor `chat`, plus evaluation when
   `policy.submissions != disabled`.
5. The C5 assembly passes (S5 [V]).
6. The scope is sealed (E3).

Instructors may chat in a Run context to preview the tutor. They cannot submit.

## E12. Usage and quotas (IP-D29, I12, G11, Q-G)

### Sink

- **Personal context:** the existing `record_call`, unchanged.
- **Institutional context:** a synchronous insert into `llm_usage` (append-only):
  - `tenant_id`, `person_id`, `context_ref_id`, `run_id`, `purpose`, `session_id`,
    `turn_id`, `submission_id`;
  - `route_id`, model, tokens, `estimated_cost`, `price_version`, `at`.
- **Sink failure.** The in-process counters still increment, `usage_unrecorded_total`
  alerts, and **further institutional calls are refused** (`store.unavailable`) until a
  usage write succeeds. Usage can never go uncounted silently.

### Quotas

`policy.quotas` is typed and set by release. **Values come from Q-G; none are invented.**

| Key | Meaning |
|---|---|
| `learner_daily_tokens` | per learner per UTC day, across the tenant |
| `org_monthly_cost` | estimated cost per UTC month, in the route currency |
| `concurrent_turns` | institutional turns plus evaluations running at once |

- **Checked before every institutional call** by the guard (E9) and before each turn or job
  starts.
- **Counters.** Kept in process, seeded from `llm_usage` at startup. Exact with one worker
  (IP-D37). This is a multi-worker blocker (ADR-014).
- **Refusals.**
  - An exceeded limit refuses with `quota.exceeded` (429), naming the limit and when it
    resets.
  - A missing key refuses with `quota.unconfigured`.
- **Overshoot bound.** `concurrent_turns` × one call's tokens. This is stated, not hidden.
- **Route.** `GET /api/inst/usage?month=` requires `usage.read` (owner, admin).

## E13. Failure behaviour, and CUJ 7 in this profile

| Failure | Behaviour |
|---|---|
| PostgreSQL unreachable | every authenticated request fails with `store.unavailable` (503), including personal ones (E-F13); no SQLite write; alert |
| PostgreSQL fails mid-turn | the turn fails; the socket gets an error frame; no fallback; nothing claims success |
| Evaluation fails | the submission stays `pending` and retries |
| Job without context | `MissingContext`, no retry, audit (S2 [V]) |
| Gate, quota or route refusal | refused before the call |

**CUJ 7 amendment (E-Q3).** CUJ 7 says "personal-context use continues". In the
institutional profile, identity lives in PostgreSQL (IP-D36), so personal requests cannot
authenticate during an outage. Accepting an unchecked access token for 15 minutes would
weaken revocation (IP-D27). **Proposal:** in the institutional profile, CUJ 7's "Then" reads:
- institutional and personal requests are refused with a clear 503 page;
- nothing is written to SQLite;
- an alert fires;
- personal data is intact and available when PostgreSQL returns.

The personal profile is unaffected.

## E14. Departure export (CUJ 9)

The job consumes D's `departure` row and runs as D's `departure` system principal. Its
payload carries `tenant_id` and the Membership id, so it has a context; CUJ 8 rules apply.
1. Re-load the Membership. Refuse if it is active again.
2. Collect the learner's institutional records in this tenant:
   - `evidence`;
   - `work_submission` and `submission_feedback`;
   - the learner's own conversations (E-Q2, recommended: include).
3. **Sign the bundle.** Write a JSON bundle (`schema: aven.institution-export/v1`, source
   organisation, `exported_at`, records) and sign it with Ed25519. The export key is a new
   Secrets Manager secret, added to G §7.2. The public key is published at
   `GET /api/inst/export-keys` (public, no tenant data) and its id is embedded in the bundle.
4. **Write into the personal store.** The job writes the bundle to
   `<person workspace>/imports/institution/<tenant_key>-<date>.json` through an explicit
   personal-scope writer for that person id. This is the one sanctioned flow from
   institutional to personal data: the learner's own labelled copy (IP-D11). Nothing ingests
   `imports/` automatically.
5. **Record.** Update `departure`: `status = exported`, `sha256`, `key_id`, `exported_at`.
   Audit `departure.export`. The job is idempotent per `departure` row.

## E15. Files (S7)

| Path | Change |
|---|---|
| `deeptutor/institution/db/*`, `migrations/versions/0008_conversations_evidence.py` | E5, E7, E8, E10, E12 tables |
| `deeptutor/institution/conversations/{store,service}.py` | E5, E8 |
| `deeptutor/institution/turns.py` | E3 sealed scope, E4 construction, E11 gate |
| `deeptutor/institution/evidence/{repository,submissions,evaluate}.py` | E7 |
| `deeptutor/institution/llm_routes.py`, `usage.py` | E9, E12 |
| `deeptutor/institution/departure.py` | E14 |
| `deeptutor/institution/authz/permissions.py`, `authz/policy.py` | permissions; `apply_turn_policy` |
| `deeptutor/institution/content/assembly.py` | `shape_payload` replaced by construction (E4) |
| `deeptutor/institution/config/ops.py`, `templates/professional-programme@1.1.0.yaml` | typed `visibility`, `quotas`, `submissions`; rubric schema |
| `deeptutor/api/institution_deps.py` | no personal user in institutional context; WS path allowlist; close codes |
| `deeptutor/services/session/{__init__,scope}.py`, `sqlite_store.py` | resolver, scope key, refusal |
| `deeptutor/agents/loop/pipeline.py`, `agents/_shared/tool_composition.py` | tool-list replacement seam (no personal behaviour change) |
| `deeptutor/services/llm/metrics.py`, `provider_core/base.py`, `runtime/agentic/client.py`, `services/embedding/*` | guard and sink seams (no-ops in personal) |
| `deeptutor/learning/storage.py` and other sites from the E3 inventory | short-circuits in institutional context |
| `deeptutor/api/routers/institution_conversations.py`, `institution_evidence.py` | routes |
| `deeptutor/api/main.py` | startup recovery |
| `spec/backend/institution.md`, ADR-012, ADR-013, G §7.2 (export key) | contract, ADRs, secrets |

## E16. Tests that define "done" for E

1. **Placement (G4, I5, G §6.5).** Snapshot the entire per-user data tree before an
   institutional turn, a submission and an evaluation. Afterwards, no file is new or changed.
   The departure test expects exactly one new file.
2. **Sealed scope.**
   - The sealed-turn inventory test passes.
   - `LearningStore()`, the memory store, the attachment store and `usage.sqlite3` all raise
     in a sealed turn.
3. **Construction.**
   - The mounted tool set equals `{rag_search, ask_user}` exactly.
   - A client payload carrying `memory_references`, `llm_selection`, `workspace_mode=mastery`,
     `mcp`, references or attachments yields no trace of them. Attachments are refused.
   - No email or name appears in any captured prompt.
4. **Routing.**
   - The resolver picks the store by zone and raises without a context.
   - `get_sqlite_session_store()` raises in institutional context.
   - Every store query is scoped by `context_ref_id`: another context's session id gives
     404.
5. **Conformance.** The shared suite passes on SQLite and PostgreSQL, including the
   submission methods. Regenerate supersedes and deletes nothing.
6. **WebSocket.** The institutional context is refused on non-`/ws` sockets. Close codes are
   4401, 4403 and 4404 as specified. Gate refusals arrive as error frames.
7. **Evidence (G4, I6, IP-D37).**
   - `aven_app` UPDATE and DELETE on `evidence` and `llm_usage` are denied.
   - No chat turn writes evidence.
   - A submission → evaluation → advisory record carries full provenance.
   - A judgement supersedes the record, and a second concurrent judgement gets 409.
   - With `policy.submissions = disabled`, submitting is refused.
   - An evaluation failure leaves the submission `pending`.
8. **Privacy (G3).**
   - An instructor without a share gets 404, audited.
   - A snapshot share hides later messages; revoke is immediate.
   - Break-glass: the same Person holding owner and admin cannot approve their own request;
     only the requester reads; expiry ends access; the learner gets the email and the
     listing; operators are refused.
9. **Routes (IP-D28).**
   - A learner's `llm_selection` and own credentials are ignored.
   - A call not built by the factory is refused.
   - Embeddings and ingestion use the embedding route.
   - An empty route list keeps turns refused.
10. **Quotas (I12, G11).**
    - Each limit refuses with its reason.
    - A missing key refuses.
    - A usage-sink failure refuses further calls.
    - The concurrency limit holds.
11. **Gate (E11).** Each condition on its own keeps turns refused.
12. **Memory opt-in (CUJ 5).**
    - Off: no personal data in the prompt.
    - On: the summary is in the system prompt and absent from every stored row.
    - Personal memory files are unchanged.
13. **Outage (CUJ 7 as amended).** Stopping PostgreSQL gives 503 for institutional and
    personal requests, and nothing is written to SQLite.
14. **Departure (CUJ 9).** The export exists and its signature verifies with the published
    key. A re-run writes nothing new. The next cohort request is refused.
15. **Recovery.** A stale running turn is failed at startup.
16. **Live LLM.** At most 4–5 live prompts against an approved test route. Everything else
    uses a stubbed provider.

## E17. Owner questions

| ID | Question | Recommendation |
|---|---|---|
| E-Q1 | Approve the E2 amendments (IP-D35 sequencing, CUJ 4 wording, G §4.1 S7 scope), and go-live without S7b? | yes |
| E-Q2 | Departure export includes the learner's own conversations? | yes |
| E-Q3 | Amend CUJ 7 for the institutional profile (E13)? | yes |
| E-Q4 | With the memory opt-in, answers may paraphrase personal memory into the institutional transcript. Accept with disclosure? | yes, with the F statement |
| E-Q5 | Default `break_glass_max_hours` | 72 |
| E-Q6 | `ask_user` in the institutional tool set? | yes: clarification only, stored in the institutional conversation |
| E-Q7 | Shares are snapshots (up to a message), not live? | snapshots |

Q-B (routes), Q-G (quota values) and C6 (submissions) stay open. E builds the mechanisms and
refuses until they are answered.

## E18. Review resolution (goldfish_review_E.md)

| Finding | Resolution |
|---|---|
| GF-E1 | tool list replaced; exact-set test (E4, E16-3) |
| GF-E2 | payload built from a whitelist (E4) |
| GF-E3 | sealed scope makes `LearningStore` raise; inventory; ledger corrected (E1, E3) |
| GF-E4 | attachments refused in S7 (E4) |
| GF-E5 | memory in the system prompt only, never a tool or stored event (E10) |
| GF-E6 | pinned route factory with deployment credentials (E9) |
| GF-E7 | embedding route, guard at the embedding entry, ingestion amendment (E9) |
| GF-E8 | Person comparison; requester-only reads (E8) |
| GF-E9 | amendments listed for owner approval (E2) |
| GF-E10 | evidence only from explicit submissions; no chat tool (E7) |
| GF-E11 | D's `departure` row and principal (E14) |
| GF-E12 | WebSocket allowlist, handshake change, close codes; queries scoped by `context_ref_id` (E5, E6) |
| GF-E13 | submission methods implemented (E5) |
| GF-E14 | CUJ 7 amendment (E13) |
| GF-E15 | synchronous sink, refusal on failure, concurrency-aware bound, guard independent of nesting (E9, E12) |
| GF-E16 | whole-tree placement test (E16-1) |
| GF-E17 | citations corrected (E1) |
| GF-E18 | `usage.read`, `evidence.judge`, the break-glass list route (E7, E8, E12) |
| GF-E19 | snapshot share; read and audit in one unit of work (E8) |
| GF-E20 | `reason_code`; scope defined; learner-Membership target (E8) |
| GF-E21 | (a) moot: engagement records removed; (b) rubric schema (E7); (c) route provenance from the factory (E7, E9); (d) unique `supersedes` (E7); (e) no evidence tool exists |
| GF-E22 | `evidence.submit.self`, with the system writing on the learner's behalf (E7) |
| GF-E23 | pseudonymisation rule (E4) |
| GF-E24 | turn columns mirrored; regenerate supersedes (E5) |
| GF-E25 | export key in G §7.2; public key route (E14) |
| GF-E26 | reworded (E5) |
