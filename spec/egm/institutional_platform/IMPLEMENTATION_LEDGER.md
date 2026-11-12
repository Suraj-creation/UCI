# Institutional Platform — Implementation Ledger

Execution record for the approved Wave 1 plan
([G — Detailed Implementation](design/G_detailed_implementation.md)). Newest state
first in each section. Nothing here is committed unless the owner authorizes it.

## Environment used for verification

- Branch `B2B2C`, working tree uncommitted.
- Python: project venv `DeepTutor/.venv` (Python 3.12.10, SQLAlchemy 2.1.6, FastAPI 0.162).
- Institution dependency group installed into the venv: psycopg 3.3.8 (binary), Procrastinate
  3.10, Alembic 1.20.1, argon2-cffi, python-ulid, pyotp, boto3.
- **PostgreSQL:** the machine has neither PostgreSQL nor Docker. Tests ran against a local
  PostgreSQL **16.2** started from the `pgserver` pip wheel. That wheel is a dev-only test
  harness and is not a project dependency. CI uses a `postgres:16` service container
  instead. Tests read `DEEPTUTOR_TEST_PG_URL` (superuser URL) and create a disposable
  database per test.
- Windows note: psycopg async needs the Selector event loop. The test conftest sets it.
  Production (Linux EC2) is unaffected.
- **Timing caveat.** Two early runs showed hours of wall time while pytest's own clock
  read about a minute; the host appears to have slept. A re-run of
  `test_db_foundation.py` took 52 s, and no test takes more than 9 s
  (`--durations`). Do not read those two wall times as a hang.

## Session 2026-11-12 — Wave 2 drafting

- **Branch state.** S1–S5 are committed on `B2B2C` as `d11a69668` ("Implement institutional
  platform foundation"), pushed to `origin/B2B2C`. The 2026-11-12 handoff's "uncommitted"
  note predates that commit.
- **Environment.** A Linux cloud container: Python 3.13.18 in a fresh venv with the
  `institution` extra; system PostgreSQL **16.15** (not `pgserver`).
- **Baseline re-run.** `tests/institution`, `tests/multi_user/test_missing_user_policy.py`
  and `tests/architecture/test_institution_imports.py`: **165 passed**, 0 failed (1 min 51 s).
- **Drafted.** Sub-drafts D ([people and roster](design/D_people_roster.md)),
  E ([conversations, evidence, usage, quotas](design/E_conversations_evidence.md)) and
  F ([dashboard and UI](design/F_dashboard_ui.md)). Each gets a fresh goldfish review,
  then owner approval. **S6–S8 code does not start before approval.**
- **Found while drafting:**
  - G §4.1 labels the Fintech roster inputs "C2" and "C5"; the checklist numbers are C3 and
    C4 (D2).
  - The web shell cannot sign in an institutional user, because `/api/auth/status` is
    refused in that profile (F1).
  - ~~Only `tool_composition.py:363` reaches SQLite directly during a chat turn.~~
    **Corrected after review:** an institutional request currently installs the Person's
    personal user, so personal stores stay reachable through many paths: composed tools,
    the copied payload, `learner_has_topics` → `mastery.sqlite3`, and attachments (E1,
    E-F3 to E-F6). E rev 2 answers this with a sealed turn scope (E3).

## Preflight — 2026-11-08

- **Documents.** All exist and agree: the design index, sub-drafts A, B, C and G, the
  concepts brief, and the register (IP-D01–IP-D40). The EGM step 6 reconciliation is
  recorded in the index. It found no blocking contradiction.
- **Working tree.** Only `spec/egm/institutional_platform/` was untracked before
  implementation began.
- **Blockers for S1–S5.** None in the design. The environment had no PostgreSQL; the local
  harness above solved this.

## Current state (read this first)

| Slice | Status | Exit criteria |
|---|---|---|
| S0 | spikes done; owner prerequisites Q-I, RPO/RTO, Q-B **open** | spikes ✓ |
| S1 Foundation | **complete** | ✓ |
| S2 Identity, operator, audit, mail | **complete** (local mail only) | ✓ |
| S3 Authorization and context | **complete** | ✓ |
| S4 Education core, config and release | **complete** | ✓ (CLI path not separately tested) |
| S5 Content and context assembly | **complete**; the turn gate is lifted only by S7 configuration | ✓ (real embedding pipeline not exercised, see S5) |
| S6 Roster import and people (D) | **complete** | ✓ (Playwright CUJ 3 moves to S8, D12-16) |
| S7 Conversations, evidence, usage, quotas (E) | **complete**; turns run only when every E11 gate is configured | ✓ (live model and real retrieval not exercised, see S7) |
| S8 Institution UI and dashboard (F) | **complete** for the pilot surfaces; gaps listed in S8 | ✓ (full-stack Playwright CUJs not run, see S8) |
| S9 | not started: needs Q-I, RPO/RTO | — |

**Owner approval, 2026-11-12.** The owner instructed implementation of S6, S7 and S8 after
reviewing D, E and F (revision 2). That is recorded as approval of D, E and F **with the
recommended default for every owner question** (D §D14, E §E17), and of the index
amendments table. Fintech facts (C3, C4, C6), Q-B and Q-G remain open: the code refuses
until they are configured.

**Next:** S9 (operations and go-live) once Q-I is named. Turns stay off until Q-B, Q-G,
C3, C4 and C6 are answered and configured.

Infrastructure (S9) can start once Q-I is named.

## Contradictions found during implementation (decisions unchanged)

1. **Deployment configuration lives under the admin root.** Runtime settings, the model
   catalog, MCP config and the plugin state live in `data/user/settings`, the admin
   workspace's settings folder. That folder was resolved through the admin scope, and the
   resolvers had broad `except Exception` fallbacks that would silently read the
   *caller's* settings once the admin scope is refused.
   - **Resolution:** `paths.deployment_settings_paths()` gives the same directory without
     the admin scope, and those fallbacks were narrowed.
   - Admin *workspace data* (chats, KBs, personas, memory) stays unreachable (I2).
   - Personal installs resolve exactly as before; this is verified by their tests.
2. **The personal lifespan assumes a local admin.** Cron, partners, GitHub/web-source sync,
   admin memory migration, linked-assessment reconciliation and admin persona seeding all
   act as the local admin.
   - **Resolution:** in the institutional profile these blocks are skipped explicitly
     (`api/main.py`, "personal deployment only").
   - The real app now boots fail-closed with zero fallbacks and creates no admin
     workspace (`test_real_app_startup.py`).
   - Consequence: per-Person personal-session turn recovery is **not running** in the
     institutional profile until S7 (SP-2 amendment).
3. **The KB engine's moved-KB check assumes an account workspace.** With no account in
   context in the institutional profile, a tenant KB root is treated like a partner
   directory: no workspace id (`services/workspace/knowledge.py`).
4. **`AccessPolicy` placement.** It lives in `deeptutor/multi_user/access_policy.py`, not
   `deeptutor/core/` (G §3), because `core-purity` forbids the `services` imports that the
   grants implementation needs.
5. **The A5 import contract can only check direct imports.** G §3 says
   "`deeptutor.institution` must not import `deeptutor.multi_user.identity`". The final
   full run showed the contract broken *transitively*:
   - the grants policy, through `learning_access` and `grants`;
   - the reused KB engine (SP-3), through dozens of shared personal modules (session
     executor, memory, partners, workspace migration).

   Every such path is a lazy import inside a personal code path. In the institutional
   profile it raises `MissingContextError` before any `users.json` read (I2; tested by
   `test_missing_user_policy.py` and `test_real_app_startup.py`).
   - **Resolution:** the contract now sets `allow_indirect_imports = True`, so a direct
     import from `deeptutor.institution` still breaks it. One needless direct path was
     removed: `content/provisioning.py` now uses `KnowledgeBaseManager` directly, not
     `multi_user.knowledge_access`.
   - **Owner approved 2026-11-08.** The full transitive ban was not chosen. It would need
     the KB engine decoupled from the session, memory and partner modules: a refactor of
     personal code that is outside Wave 1.

## Final verification run (2026-11-08)

- `tests/institution` + `test_missing_user_policy.py` + `test_institution_imports.py` +
  `test_access_policy_guard.py` on PostgreSQL 16.2: **167 passed, 1 failed** (7 min 28 s).
  - The failure was in `test_authz_context.py`. S5 made the institutional policy require a
    principal before the S7 gate. The S3 test set only a context, so the policy correctly
    raised `MissingContextError`.
  - **Fix:** the test now asserts that fail-closed result. The principal-present path
    (validation, then `TurnsDisabled`) is already covered in `test_content.py`.
  - Re-run of `test_authz_context.py` + `test_content.py`: **31 passed.**
- `lint-imports`: first run had **1 broken** (contradiction 5). After the fix: **5 kept,
  0 broken.**
- `ruff check deeptutor/institution tests/institution`: clean.
- Full personal suite, `pytest tests deeptutor/learning/tests --ignore=tests/institution`:
  **11292 passed, 8 failed, 171 skipped** (31 min). **None of the 8 is a regression:**
  - 6 fail the same way on an unchanged `HEAD` checkout (temporary git worktree, removed
    afterwards):
    - Windows path separators: `test_execution_results_expose_only_workspace_relative_paths`
      and the two data-migration warning tests.
    - Symlink privilege `WinError 1314`.
    - File lock `WinError 32`.
    - `test_old_submission_retry_cannot_overwrite_newer_answer`, which is deterministic on
      this host.
  - 2 docs-contract tests (`test_provider_cli`, `test_docker_compose`) read `README.md`. It
    was committed as `Loading!` in `6fd95c7e2`, before this work.

## S8 — Institution UI and dashboard

**Status: COMPLETE for the pilot surfaces (exit criteria pass at the API and component
level; see the limitations).**

What was built:
- **Backend** (`dashboard.py`, `institution_dashboard.py`):
  - `/me` returns switcher contexts (`run_key`, `run_label`, `status`, organisation name;
    recently ended memberships are kept for 30 days) and permissions per membership;
  - `/contexts` accepts `run_key`;
  - `/dashboard` is the union of sections across active memberships;
  - `/programmes/{key}`, `/runs/{key}/summary`, `GET /facts`;
  - session `materials` and an authorized `resources/{id}/content` download;
  - new permissions `dashboard.read`, `run.summary.read` (instructor: assigned Run) and
    `programme.detail.read`;
  - `FileMailer`, localhost only.
- **Shell:**
  - profile detection by the institutional 404 envelope;
  - the institutional auth adapter (runtime-auth flag and recovery principal set);
  - single-flight cross-tab refresh in `apiFetch`, with a re-probe before refresh;
  - the institutional proxy gate (`DEEPTUTOR_DEPLOYMENT_PROFILE`);
  - institutional logout clears context ids.
- **UI:**
  - the space switcher;
  - fourteen pages under `/institution`: overview, cohort home, cohort tutor (SSE,
    materials, submission slots with advisory feedback, share, history), Run tabs, roster
    import (preview, commit, rollback with plan), people, releases, readiness, usage,
    access requests (single-admin state), break-glass reader, shared reader, privacy
    statement and memory toggle, programme detail;
  - transcripts render as plain text.
- **i18n:** 157 keys in en, zh, de, pl and uk. German follows the catalogue's informal
  "du" and glossary rules. fr falls back above its floor.

Deviations from F (recorded):
- **Navigation.** The space switcher is its own sidebar block, not a `PRIMARY_NAV` entry
  with a `profiles` field. It never enters the persisted personal layout, so no derived
  list can leak it (review m11, closed by construction).
- **Transport.** The tutor streams over HTTP SSE (the S7 deviation), not `/ws`.
- **Transcripts.** Rendered as plain text, which is stricter than the "safe Markdown"
  mode.

Tests (actual):
- Backend `test_dashboard.py`: **5 passed**. Coverage:
  - `/me` contexts and permissions, `run_key` contexts;
  - role-shaped dashboard (owner, instructor, advisor; learner 403);
  - programme, summary, facts and their permissions;
  - learner materials and download gated by release and enrollment;
  - `FileMailer` localhost-only.
- Institutional suite total: **216 passed.**
- Web:
  - vitest **218 files / 1177 tests passed**, including `institution-shell.spec.ts`
    (7: switcher rows, SSE parsing, proxy gate, single-flight refresh, re-probe);
  - node tests **1599 passed**;
  - `tsc` clean; eslint 0 errors (warnings pre-existing); dependency-cruiser clean;
    `i18n:check` and `contracts:check` pass.
- Playwright project `institution` (real Next pages, preinstalled Chromium, mocked
  `/api`): **4 passed**. Coverage:
  - a personal backend receives no `/api/inst` request and no switcher renders;
  - learner `/institution` → cohort → session → a tutor turn carrying `X-AVEN-Context`,
    with no personal session route called;
  - a hostile transcript renders inert;
  - the visibility statement.

Limitations (open, owner to schedule):
- **No full-stack browser run of CUJ 2–6** against the real backend and PostgreSQL. API
  behaviour is covered by pytest; the browser flows run against mocks. A stack script is
  needed.
- **Not built:**
  - the strict CSP header on `/institution/*`;
  - the institutional OpenAPI export and generated types (`institution-api.ts` types are
    hand-written);
  - `@axe-core/playwright` scans;
  - mobile-specific layouts beyond the responsive defaults.
- **Personal-auth surfaces** (profile editing, avatar, guardian and handoff pages) are not
  hidden yet in the institutional profile. `/login` and `/register` are redirected by the
  proxy gate only.
- **S4 literals.** The S4 pages (`login`, `invite`, `verify`, `reset`, `releases/[id]`)
  still use English literals.
- **Installs.** `npm ci` needs `--replace-registry-host=registry.npmmirror.com` in
  environments that block that mirror. The lockfile is unchanged.

## S7 — Institutional conversations, evidence, usage and quotas

**Status: COMPLETE (exit criteria pass with a stubbed model).** Institutional turns run
only when **all** of these are true:
- the operator switch `institutional_turns_enabled` is on;
- an approved chat route exists and the `llm_routes_approved` fact is stated;
- every quota is set;
- the C5 assembly passes.

Q-B and Q-G still have no values, so a real deployment stays refused.

### Sealed-turn inventory (E3) and the resulting design change

A read-only inventory traced the personal chat pipeline (`/ws` → `TurnApplicationService` →
preparer → executor → agent loop). It has more than a dozen **unconditional** personal-path
dependencies:
- workspace-writer activity leases (`app/service.py:146`, `request_preparer.py:140`);
- the account workspace service (`request_preparer.py:247-283`, `executor.py:996`);
- model selection and tool grants (`request_preparer.py:572-597`);
- the learning journal (`executor.py:587`);
- skills (`executor.py:624`);
- the task board (`executor.py:957`);
- the attachment store (`executor.py:335`);
- `get_current_user` (`executor.py:602`).

It also mounts tools by composition, and the scoped registry executes any built-in tool
name.

Sealing that pipeline would mean refactoring every one of those personal call sites.
**Implemented instead:** a dedicated cohort-tutor runner, sealed by construction.
- `deeptutor/institution/tutor.py`; route `POST /api/inst/tutor/turns`, which streams
  server-sent events.
- `/api/inst/*` routes never install a personal user. The test asserts that
  `get_current_user()` raises inside the model call.

What this changes against E (owner to note):

| E text | Implemented | Why |
|---|---|---|
| E4 tool set `{rag_search, ask_user}` | no tool loop: retrieval over the bound `org:` KBs runs server-side before one model call; no `ask_user` (E-Q6) | no personal tool can mount, and no model can call one |
| E5 store used by the personal turn path; submission-ledger methods | `PgConversationStore` is used by the tutor runner and the conversation routes; `client_submission_id` is refused | the tutor (F6) has no resubmission |
| E6 `/ws` accepts institutional contexts with new close codes | `/ws` keeps refusing every institutional context (4403); the tutor uses HTTP streaming, so 401 and refresh follow the normal fetch path | stricter than E6, and simpler for F |
| E5 history summarisation; LLM titles | history capped at the last 20 messages; title = first message (60 chars); no extra model call | fewer model calls, each one metered |
| E8 notice email names reason and period | a generic notice links to the privacy page, which shows reason, period and status | nothing about access appears in email |
| E14 file name `<tenant_key>-<date>.json` | `<tenant_key>-<date>-<departure_id>.json` | idempotent per departure |

### What was built

- **Migration `0008`:**
  - `inst_session`, `inst_message` (integer ids), `inst_turn` (one active per session),
    `inst_turn_event`;
  - `conversation_share`, `break_glass` (a check constraint enforces approver ≠ requester);
  - `work_submission`, `submission_feedback`, `evidence` (`uq_evidence_supersedes`),
    `llm_usage`, `membership_preference`;
  - `outbound_email.purpose` gains `notice`.

  `evidence`, `llm_usage` and `inst_turn_event` are append-only. The other tables are
  no-delete.
- **Store** (`conversations/store.py`): the chat subset with the SQLite return shapes; every
  query is scoped by tenant, Person and ContextRef. Other methods raise `StoreRefused`.
  Regenerate supersedes rather than deletes. Startup fails interrupted turns
  (`worker_lost`).
- **Personal-side seams (no-ops in personal):** `register_store_resolver`
  (`get_session_store`) and `register_sqlite_guard` (`get_sqlite_session_store[_for]`). The
  institutional resolver raises without a context.
- **Routes and quotas:**
  - `llm_routes` settings with the `chat` / `evaluation` / `embedding` purposes, an https
    `base_url`, the deployment `credential_ref` and price;
  - the client is built from the route only;
  - usage is recorded synchronously in `llm_usage` with estimated cost;
  - in-process quota counters are seeded from PostgreSQL; a failed sink write pauses
    calls (`store.unavailable`);
  - `quota.unconfigured`, `quota.exceeded` and the concurrency slot.
- **Evidence:** typed `policy.submissions`, `visibility` and `quotas`; template
  `professional-programme@1.1.0` (`rubric_slots`) with rubric validation at release.
  - Submit (`evidence.submit.self`) → job `submission.evaluate` (person principal,
    context re-validated) → gate → evaluation route → feedback plus an advisory record
    with provenance.
  - Model output is validated: unknown bands fail, unknown criteria are dropped.
  - Instructor judgements supersede; a concurrent second judgement → `evidence.superseded`.
  - Staff see aggregates unless `evidence_learner_level` includes them. The CSV needs
    `X-AVEN-Request` and `evidence_export`.
- **Privacy:**
  - snapshot shares with read and audit in one unit of work;
  - break-glass request, list (`cannot_be_approved: single_admin`), approval by a
    different Person, notice email, requester-only reads (audited), revoke, expiry,
    learner listing;
  - memory opt-in (system prompt only, never stored);
  - `GET /visibility`.
- **Departure:** a signed Ed25519 bundle (evidence, submissions, feedback, own
  conversations) written into the learner's personal store; `GET /api/inst/export-keys`;
  exporter errors leave the row `failed` and retryable.
- **S5 amendment:** `kb.ingest` requires an approved embedding route.
- **Permissions:** `evidence.submit.self`, `evidence.judge`, `submission.read.run`,
  `usage.read`, `conversation.break_glass.request`, `conversation.break_glass.approve`.

Tests (actual, PostgreSQL 16.15, stubbed model client, retriever and memory reader):
- `test_tutor.py`: **12 passed**. Coverage:
  - stream, storage and usage, with a sealed-scope assertion;
  - client `llm_selection` and `tools` ignored;
  - no email or name in the prompt;
  - each gate condition on its own;
  - daily quota;
  - sink-failure pause;
  - memory opt-in not stored;
  - unreleased node and foreign session;
  - resolver and SQLite guard;
  - startup recovery;
  - instructor preview without submission.
- `test_evidence_privacy.py`: **9 passed**. Coverage:
  - `submissions.disabled`, and no evidence from chat;
  - evaluation provenance;
  - append-only by privilege;
  - judgement supersedes, concurrent judgement 409;
  - aggregate default and CSV gates;
  - snapshot share and revoke;
  - break-glass with the same Person holding owner and admin, the approver unable to
    read, notice queued, learner listing, expiry;
  - signed export verified with the published key, idempotent;
  - invalid model output leaves the submission pending;
  - rubric model and template.
- Settings: route validation (3 cases) and no default route.
- Full institutional suite: **211 passed.** `lint-imports`: 5 kept, 0 broken. `ruff`: clean.
- Personal regression, `pytest tests/services/session tests/app tests/multi_user`:
  **1042 passed, 3 failed**. The 3 failures (`test_context_builder` ×2,
  `test_model_history` ×1) also fail on the untouched baseline `d11a696` (temporary
  worktree): `data/user/settings/agents.yaml` is absent in this container. **Not
  regressions.**

Limitations:
- **No live model call and no real retrieval were exercised.** `ChatClient` (an
  OpenAI-compatible SDK client on the route) and `_default_retriever` (KB engine
  `retrieve_nodes` on the tenant KB path) need one staging run with an approved route (Q-B).
- **Embedding route provenance is checked, not enforced per call.** The KB engine uses the
  deployment embedding configuration; the embedding route must name the same provider and
  model (ops checklist). Embedding usage is estimated from the query length.
- **CUJ 7 (stopping PostgreSQL mid-session)** is not automated. Store errors surface as
  `store.unavailable`, and nothing writes to SQLite (guarded).
- **The PostgreSQL store is not exercised by the personal pipeline**, so the shared
  protocol conformance suite (G §6.3) covers only the methods the tutor uses.

## S6 — People provisioning and roster import

**Status: COMPLETE (exit criteria pass).**

What was built:
- **Migration `0007`:**
  - new tables `roster_import`, `roster_import_row` (with `inputs`, purged with the PII),
    `departure`;
  - `enrollment_v2` and `assignment_v2` add `created_by_import_id`;
  - partial unique index `uq_assignment_open`;
  - `person_group_member_v2` adds `added_at` and `removed_at`.

  A new `NO_DELETE_TABLES` list revokes DELETE and TRUNCATE from `aven_app`.
- **Invites.** `create_invite` is split into `ensure_membership` and `issue_invite`; the
  role ceiling applies in both. The claim activates the Membership's `pending`
  enrollments. `education.enroll` gains `status` and re-uses an existing row.
- **Roster** (`institution/people/roster.py`):
  - parse with the size and row caps, UTF-8 BOM, strict CSV, sanitised names;
  - outcomes as a membership action × run action;
  - one public `invite` outcome;
  - one invite per person per file;
  - a preview hash over every fact read.
- **Service** (`institution/people/service.py`):
  - preview (writes rows only, five open previews per tenant);
  - commit under `pg_advisory_xact_lock`; a stale hash → `roster.stale` with nothing
    written; a retried commit returns the stored result; precondition errors → `failed`
    plus `roster.stale`; gated on `roster_source`;
  - rollback and its dry-run plan, in the claim's lock order; `kept_claimed`,
    `kept_used` (a ContextRef exists), `kept_dependent`;
  - per-person operations: enroll, withdraw, transfer, assign, unassign, group add and
    remove, resend;
  - membership end with owner protection, departure row and conditional session
    revocation;
  - read models; the row-PII purge.
- **Permissions:** `people.import`, `people.read`, `people.enroll`, `people.assign`,
  `people.end_learner` (owner, admin, advisor); `people.read` for instructors, limited to
  assigned Runs (names only).
- **Config:** typed `policy.roster` (`columns`, `system_of_record`, `rollback_hours`) and
  the `create_group` operation.
- **Jobs:** system principals `departure` and `roster`; tasks `person.departure` and
  `roster.purge`. The departure job marks `failed / export_unavailable` until S7 registers
  the exporter. `dispatch_departures` and the CLI `deeptutor inst departures resend`.
- **API:** 17 new routes in `institution_people.py` (contract updated).

Deviations from D:
- Template `professional-programme@1.1.0` moves to S7, where its rubric schema lands.
  The typed `policy.roster` lives in the operation model, independent of the template.
- `roster_import.policy_release_id` records the latest applied release; the hash covers
  the `policy.roster` content itself.
- SES throttling: verified already transient (`mail/__init__.py:118-122`); no change.

Tests (actual, PostgreSQL 16.15):
- `test_roster.py`: **12 passed**. Coverage:
  - the outcome matrix and every reject code;
  - preview writes nothing;
  - no account enumeration;
  - an active learner added to a second cohort gets access at once;
  - one invite per person per file;
  - claim activates pending enrollments;
  - retry-safe commit;
  - stale (suppression changed) and expired commits;
  - the `roster_source` gate;
  - ended memberships never reinstated;
  - rollback reverts unclaimed rows, keeps claimed ones, and the plan equals the result;
  - re-enroll restored on rollback;
  - two imports on one Membership;
  - caps and unreadable files;
  - PII purge;
  - role conflict and assignment idempotence.
- `test_people_ops.py`: **9 passed**. Coverage:
  - advisor upload, commit, plan and rollback over HTTP;
  - no email in audit;
  - learners and instructors refused;
  - instructor names-only people view, other Runs 404;
  - withdraw refuses the next `POST /contexts`;
  - the advisor ends a learner → `departure` row → job `export_unavailable`;
  - transfer keeps `pending` and refuses closed Runs;
  - owner protection;
  - assign and unassign are idempotent and revoke access;
  - cross-tenant 404.
- Full institutional suite: **186 passed** (2 min 2 s).
- `lint-imports`: **5 kept, 0 broken.** `ruff`: clean.

Limitations:
- Upload and purge rate limiting rely on the open-preview cap. The per-membership upload
  limiter of D7 is not separately implemented [follow-up].
- CUJ 3 in Playwright waits for the S8 screens.

## S5 — Content and context assembly

**Status: COMPLETE (exit criteria pass). Institutional tutor turns remain DISABLED.**

What was built:
- **Migration `0006`:** `resource` (rights basis, attester, provenance), `resource_version`
  (object key + SHA-256, or https URL), `resource_binding` (node or run, purpose, effective
  window).
- **`ObjectStore`:**
  - `S3ObjectStore`: ap-south-1 only, SSE-KMS on every put, content-addressed
    `<tenant>/objects/<sha256>` keys.
  - `FilesystemObjectStore`: localhost and tests only, enforced by settings.
  - Tenant-prefix enforcement on every access.
- **Content operations** registered into the release executor: `register_resource`,
  `add_resource_version` (object existence and hash checked against the store),
  `bind_resource`, `unbind_resource`.
- **`kb.ingest` provisioning item:**
  - indexes one resource version into
    `<storage_root>/<tenant>/knowledge_bases/<resource>-v<version>` with the existing KB
    engine (`add_documents`);
  - re-reads the object from the store and verifies its hash every time;
  - idempotent per version;
  - one index per version, so a textbook swap never mixes content.
- **C5 assembly** (`content/assembly.py`): the ContextRef must be institutional with a run
  → `authorize(content.read)` (enrolled learner, or assigned instructor) → explicit node
  validated, or the latest released node → active bindings now → `org:<tenant>:kb:<key>`
  ids. `shape_payload` drops client KBs, tools and partners. This is what S7 will return.
- **`InstitutionalAccessPolicy`:**
  - `apply_turn_policy` runs the full C5 validation, **then raises
    `institution.turns_disabled`**;
  - `resolve_kb` resolves only bound `org:` KBs of this tenant, read-only.
- **CLI:** `deeptutor inst content upload`.

Tests (actual):
- `test_content.py`: **10 passed**. Coverage:
  - the ObjectStore contract (filesystem; S3 request shape with SSE-KMS via a botocore
    Stubber);
  - ingestion under the tenant root;
  - grounding (C7-4);
  - unreleased, unenrolled and unassigned refusals (C7-3);
  - a withdrawn enrollment refused on the next turn;
  - the textbook swap (C7-5);
  - a hash mismatch refused;
  - ingestion failure → degraded → resume → complete;
  - cross-tenant and unbound KB ids refused;
  - the turn gate.
- Cross-tenant retrieval at engine level: SP-3 (C7-6).

Limitations:
- **The real ingestion pipeline (parsing + embedding provider) is not exercised in
  tests.** The `KB_INDEXER` seam is replaced, because the real one calls the deployment's
  embedding provider. The first staging run must ingest one real document.
- Provisioning items run inline in the operator's `apply`/`resume` command (marked
  `ponytail`), not on the job queue.
- The "use my personal memory here" opt-in (C5 step 5) arrives with E.

## S4 — Education core, configuration and release

**Status: COMPLETE (exit criteria pass).**

What was built:
- **Migration `0005`:** `release`, `provisioning_item`, `readiness_fact` and the C2
  education core (`definition`, `definition_version`, `definition_node`, `activity_slot`,
  `period`, `run`, `run_schedule`, `enrollment`, `person_group`, `person_group_member`,
  `framework`, `framework_node`, `framework_edge`, `node_alignment`). There are composite
  foreign keys throughout. The catalog test passes.
- **`aven.config/v1` operation models** (Pydantic, discriminated union). **Two mechanical
  vocabulary additions:**
  - `new_definition_version`, because B3 requires a new version but B2 had no operation
    to create one;
  - a mandatory `definition` field on node operations, because the B2 example was
    ambiguous.
- **`create_assignment` is not implemented.** It references people, which belongs to D.
- **Shared executor.** `plan` runs it and rolls back; `apply` runs it for real. A
  change-list hash mismatch → `stale`, nothing written. Other behaviour:
  - template constraints (node labels, depth, slot kinds, facet vocabularies);
  - pinned or published versions are immutable;
  - a run pins its version;
  - `upgrade_run` remaps schedules by node key;
  - per-change audit rows in the apply transaction;
  - readiness facts (apply gate enforced; `go_live_missing()` for the go-live gate);
  - `age_policy` limited to `adult_only` (IP-D07).
- **Release flow:** `submit` (operator) → `decide` (owner/admin Person via
  `authorize(config.approve)`; operators, systems and agents refused, I8) → `apply`
  (operator) → provisioning → `complete` or `degraded` → `resume`.
- **`professional-programme@1.0.0` template.** Fixture-only `k12-board@1.0.0` plus a
  K-12 fixture (titles and codes only; Q-H still owns the real extract choice).
- **API:** `/org`, `/programmes`, `/runs/{key}`, `/runs/{key}/nodes` (learners see
  released nodes only), `/releases`, `/releases/{id}`, `/releases/{id}/approve|reject`,
  `/facts`.
- **Web:** `(institution)` route group with `institution/login`, `invite`, `verify`,
  `reset` and `releases/[id]` (approval view). Tokens are read from the URL fragment via
  `useSyncExternalStore` and sent only in POST bodies.
- **CLI:** `inst plan --config [--out]`, `inst submit`, `inst apply`, `inst resume`.

Tests (actual):
- `test_config_release.py`: **24 passed**. Coverage:
  - B8 items 1–8 (13 validation error codes);
  - idempotency;
  - stale plan;
  - atomic failure with no audit rows;
  - resume without duplicates;
  - pinned-version immutability;
  - v2 for a new cohort while cohort 01 stays on v1, plus the upgrade remap;
  - approval authority for 4 principal kinds;
  - K-12 fixture applied to tenant B with 4 cross-framework edges, tenant A untouched
    (CUJ 10).
- `test_api_s4.py`: **4 passed.**
- Web: `tsc --noEmit` clean for the new files; dependency-cruiser clean; eslint 0 errors.

Limitations:
- Web strings are English literals: **27 i18n lint warnings.** Translations for 6 locales
  belong with F.
- No Playwright e2e yet. CUJ 2 is covered at the API level.

## S3 — Authorization and context

**Status: COMPLETE (exit criteria pass).**

What was built:
- **Migration `0004`:** `assignment`, `access_grant` (table only; manual procedure),
  `context_ref` (append-only for `aven_app`; a check constraint fixes the zone shape).
- **Permissions.** `authz/permissions.py` is the canonical home of the permission matrix.
- **`authorize()`.** Checks, in order:
  1. principal type (operators, systems and agents never pass);
  2. cross-tenant → 404;
  3. an active membership whose role grants the permission → otherwise 403;
  4. the relationship (an `instructs` assignment to the Run, learner enrollment, the
     advisor's invite ceiling) → otherwise 404 for that resource.

  Every refusal is audited in its own committed transaction.
- **ContextRef service:** a personal context for each Person; institutional contexts need
  an active own membership (and enrollment or assignment for a run); re-validated on
  every request and job.
- **`AccessPolicy` interface** (`multi_user/access_policy.py`). `GrantsAccessPolicy` wraps
  the grants machinery. Resolution:
  - personal installs always resolve to grants;
  - the institutional profile registers a resolver that picks by ContextRef zone and
    raises without a context;
  - `knowledge_access.resolve_kb` and the request preparer go through the interface;
  - grants refuse `org:` ids.
- **Grant format:** `18+` age band and `scope: personal` (validated). *Open:* the "needed
  personal-context capabilities" of IP-D38 are not defined yet, so the capability list is
  unchanged.
- **HTTP and WebSocket:**
  - `auth.require_auth` and `ws_require_auth` delegate to institutional authenticators.
    Cookie session → Person → ContextRef (header `X-AVEN-Context`, or personal) → install
    `CurrentUser` (the Person's own workspace), principal and context.
  - Institutional context is accepted only on `/api/inst/*`.
  - `require_admin` always refuses (there is no deployment admin).
  - Institutional WebSocket contexts are closed (turns disabled).
- **Jobs:** person-principal jobs restore and re-validate the ContextRef; an ended
  membership fails the job.
- **Routes:** `POST /contexts`, `POST /invites`, `DELETE /invites/{id}`,
  `POST /members/{id}/revoke-sessions`; `/me` lists the available contexts.

Tests (actual):
- `test_authz_context.py`: **21 passed**. Coverage:
  - the role × permission matrix;
  - operators and systems refused for every permission;
  - instructor relationship plus audit;
  - an ended assignment or membership;
  - the advisor ceiling;
  - cross-tenant → 404;
  - a membership in another tenant;
  - ContextRef immutability (UPDATE denied);
  - policy selection both ways, without fallback;
  - personal routes run as the Person in personal context;
  - a forged or institutional context on a personal route is refused;
  - a Person without a role gets no 2xx from any permissioned route;
  - WebSocket: no cookie, CSWSH and institutional context refused;
  - a person job refused after the membership ends.
- `test_access_policy_guard.py`: **3 passed** (`load_grant` / `apply_learning_policy`
  allowlist; no ContextVar-dropping thread hops).
- `test_real_app_startup.py`: **1 passed**. The real `deeptutor.api.main` in the
  institutional profile reports `health ok`, `/api/auth/login` 404, anonymous personal
  route 401, `context_fallback_total == 0`, and no admin workspace on disk.
- Personal regression after the S3 changes: `tests/multi_user tests/services/session
  tests/api tests/services/config tests/services/mcp tests/agents tests/knowledge
  tests/video_learning tests/app` — **3375 passed, 1 failed.** The failure was a
  model-catalog path regression, now fixed: personal installs keep the exact previous
  instance. Then `tests/services/config tests/plugins tests/multi_user` — **784 passed.**

## S2 — Identity, operator, audit, mail

**Status: COMPLETE (exit criteria pass, with local mail only; no real email sent).**

What was built:
- **Migration `0002`.**
  - Global: `person`, `auth_identity`, `email_suppression`.
  - Tenant: `auth_session`, `refresh_token`, `email_token`, `membership` (the `age_class`
    check allows `adult` only, IP-D07), `invite`, `outbound_email`.
  - **Deviation:** `refresh_token` and `email_token` carry `tenant_id`. A5 listed none,
    but I1 requires it.
- **Migration `0003`.** The Procrastinate schema is applied through Alembic, so there is one
  history. It goes through the raw psycopg connection, because the SQL contains literal `%`.
- **Identity** (`institution/identity/`):
  - argon2id with a dummy verify for unknown accounts;
  - a 15-minute HS256 access JWT bound to the session and tenant;
  - an opaque 14-day refresh token, rotated on every use; reuse revokes the session;
  - email verification and password reset (a 30-minute single-use token; reset revokes all
    sessions; the response is identical for unknown accounts);
  - logout of one session or all, and admin session revocation;
  - in-process per-IP windows and per-account progressive backoff (one-worker ceiling,
    marked `ponytail`).
- **Invites** (`institution/invites.py`):
  - role ceiling (only an operator may invite `owner`; nobody may invite `admin`);
  - re-invite revokes older tokens;
  - claim rules per A7. A pre-registered *unverified* account is overwritten by the inbox
    owner and its sessions are revoked. A verified account must be signed in as the
    invited Person.
- **Mail** (`institution/mail/`):
  - `Mailer` protocol, `SesMailer` (SES v2, one recipient, institution display name,
    Reply-To only when `reply_to_authorized`), and `RecordingMailer` (localhost or tests
    only, enforced by settings);
  - app-owned templates;
  - the token is generated **inside the send job**, so raw tokens never sit in the
    database or the job queue;
  - links carry the token in the URL fragment, which never reaches server logs;
  - SNS handling: signature (v1/v2), topic, AWS cert-host checks, bounce/complaint
    suppression, delivery status, and "undeliverable" on the invite.
- **Jobs** (`institution/jobs.py`). Procrastinate app with a context-restoring
  `context_task`. The payload must carry `tenant_id` and a restorable principal, or the
  job fails closed with no retry. Enqueue failures are returned, not swallowed. Rows stay
  `queued`, and `inst mail resend-queued` re-dispatches them.
- **Operator** (`institution/operator.py`). Bootstrap via `aven_migrate`; argon2id; the
  TOTP secret is Fernet-encrypted at rest; TOTP replay is blocked (`totp_last_step`); a
  30-minute operator JWT is exported to the shell, never written to disk; global audit of
  logins and failures.
- **API.**
  - `/api/inst/auth/{login,refresh,logout,logout-all,verify/*,reset/*}`, `/api/inst/me`,
    `/api/inst/invites/{preview,claim}` (the token travels in the body, never the URL),
    `/api/inst/mail/events`.
  - Cookies: `HttpOnly; Secure; SameSite=Lax`, host-only, refresh path-scoped.
  - The `RequireSameOrigin` CSRF middleware checks every non-GET request and every
    WebSocket upgrade.
- **CLI** `deeptutor inst`: `db upgrade`, `operator create`, `login`, `org create`,
  `invite owner`, `mail resend-queued`, `worker`. The institution package is imported
  lazily.

Tests (actual, PostgreSQL 16.2):
- `test_identity` 11, `test_invites` 11, `test_mail` 11, `test_jobs` 8, `test_operator` 6,
  `test_api_s2` 16 — **all pass.**
- Coverage includes:
  - refresh reuse;
  - reset parity;
  - the backoff and the IP window;
  - CSRF with five header cases;
  - a log scan for tokens and links;
  - a botocore-stubbed SES request shape;
  - a real Procrastinate worker as `aven_app`.

Limitations and blockers:
- **No real email sent.** No SES, DNS or AWS action was taken.
- The SES production gate (A12) and Q-F (sending domain, reply-to) remain open.
- The CLI has no automated test of its own; its services are tested.

## S1 — Foundation

**Status: COMPLETE (exit criteria pass).**

What was built:
- **Profile switch.** `deeptutor/runtime/deployment_profile.py`. *Deviation from A2's file
  location:* the reader lives in `runtime/`, not `institution/profile.py`, because reading
  the profile must not import the package (I14). The validated settings are in
  `institution/settings.py`.
- **Fail-closed seam.** `multi_user/missing_user.py` covers all five points from G §1.3
  item 2:
  - `context.py` `get_current_user`, `user_from_token_payload`;
  - `paths.py` `get_account_path_service`, `_resolve_owner`, `admin_scope` (which covers
    `local_admin_user` and `scope_for_user(is_admin=True)`).

  `maintenance_admin_users()` keeps the admin scope out of the three startup and recovery
  loops in institutional mode.
- **Database layer.** Engine, `unit_of_work` (connection failure maps to `StoreUnavailable`),
  versioned DDL builders, live metadata, the Alembic history with `0001_foundation`, the role
  grants re-applied per migration, and the `ops_audit_counts` view for `aven_readonly`.
- **Repositories.** `audit.py` (`audit_event` plus the global `operator_audit`, for
  operator actions before a tenant exists; it refuses secret or text keys in `detail`) and
  `org.py` (idempotent `create_organization`, audited).
- **`startup()` and API wiring.** `startup()` checks the database is reachable, the schema
  is at head, and the tenant exists, then fails closed. `api/institution_setup.py` refuses
  `/api/auth/*` and `/api/multi-user/*` with 404, installs the error envelope and handlers,
  and mounts `/api/inst/health`. `api/main.py` hooks run only when `is_institutional()`.
- **Boundaries, packaging, CI.**
  - Import-linter contracts `personal-never-imports-institution` and
    `institution-boundaries`.
  - `requirements/institution.txt` and the `institution` extra.
  - The `pg_integration` marker.
  - CI job `institution-tests` (postgres:16 service).
  - Package contract `spec/backend/institution.md`.

Files created:
- `deeptutor/runtime/deployment_profile.py`, `deeptutor/multi_user/missing_user.py`;
- `deeptutor/institution/{__init__,settings,errors,context,ids,audit,org}.py`;
- `deeptutor/institution/db/{__init__,ddl,tables,catalog,privileges,migrate}.py`,
  `db/migrations/{env.py,script.py.mako,versions/0001_foundation.py}`;
- `deeptutor/api/institution_setup.py`, `deeptutor/api/routers/institution_health.py`;
- `requirements/institution.txt`, `spec/backend/institution.md`;
- tests: `tests/institution/{conftest,test_profile_settings,test_db_foundation}.py`,
  `tests/multi_user/test_missing_user_policy.py`,
  `tests/architecture/test_institution_imports.py`.

Files modified: `deeptutor/multi_user/{context,paths}.py`, `deeptutor/app/container.py`,
`deeptutor/services/session/legacy_migration.py`, `deeptutor/api/main.py`,
`.importlinter`, `pyproject.toml`, `.github/workflows/tests.yml`.

Invariants: I1, I2, I6 (audit part), I7, I13 (two-tenant fixture), I14.

Tests (actual):
- `tests/institution` + missing-user + architecture: **38 passed** on PostgreSQL 16.2. This
  covers the exact schema/model comparison, downgrade/upgrade, the catalog, composite-FK
  refusal, six privilege refusals, the readonly role, audit atomicity, startup refusals
  (unreachable, not at head, unknown tenant) and fail-closed installation.
- `lint-imports`: **5 kept, 0 broken.**
- Personal regression: `tests/multi_user tests/services/session tests/app` — **1044 passed,
  1 skipped.**

Exit criteria:
- ✓ personal suites unchanged and green;
- ✓ institutional startup refuses without PostgreSQL at head;
- ✓ F1–F5 raise in institutional;
- ✓ catalog green.

Limitations: no async engine (one worker; marked `ponytail`). The full repository test
suite is run at the end of Wave 1, not after every slice.

## S0 — Prerequisites and spikes

**Status: spikes complete. Owner prerequisites partly open (they do not block S1–S5).**

| Item | Result | Blocks |
|---|---|---|
| Q-I AWS operations owner | **Not named.** Nothing in the repo or conversation assigns one. | S9 infrastructure, go-live |
| RPO/RTO targets | **Not set.** | RDS backup retention and Multi-AZ choice (S9) |
| `institution` dependency group | Treated as **approved**. G §3 lists it, and the owner approved G on 2026-11-08 ("approve reconcile and then move towards implementations"). | — |
| Q-B LLM route investigation | **Not started / unassigned** (design Open Questions). | S7 (institutional turns stay disabled) |
| SP-1 Procrastinate | **GO.** `tests/institution/test_spike_sp1_procrastinate.py` passes on PostgreSQL 16.2. Results: the schema is plain SQL, so it can be applied by a migration; a transient failure retried once, then succeeded; both attempts ran under the enqueued context; a job without `context_ref_id` failed with 1 attempt and its body never ran. | — |
| SP-2 store router | **NO-GO as designed; fallback adopted** (see below). | design input for E (S7) |
| SP-3 KB under tenant roots | **GO.** `tests/institution/test_spike_sp3_kb_tenant_roots.py` passes. Results: the real FAISS index was created under `<root>/<tenant_id>/knowledge_bases/<kb>/`; the manager's own read-path resolution found it; the cached managers are distinct per tenant; retrieval in tenant A returns no tenant-B chunk, and the reverse. | — |

### SP-2 findings (inventory by a read-only subagent, verified samples by hand)

- `get_session_store()` plus `StoreProvider` have 45 call sites:
  - 26 per-session;
  - 12 per-context;
  - 7 process-wide: `app/container.py:34`, `services/session/turn_runtime.py:47`,
    `services/session/turns/lifecycle.py:45`, `services/session/legacy_migration.py:276`,
    `services/doctor.py:523`, `api/routers/workspace.py:184`,
    `api/routers/settings.py:2462`.
- **47 further call sites use `get_sqlite_session_store()` directly** and bypass the planned
  resolver: question bank, practice, imports, reading quizzes, cron
  (`services/cron/executor.py:145`). A resolver inside `get_session_store()` alone would
  leave these writing personal SQLite in institutional context.
- `store_scope().cache_key` is `sqlite:<db_path>:<owner>`, with no context component
  (`services/session/scope.py:20,44-50`).
- **Adopted fallback, as an input to sub-draft E, not implemented in Wave 1:**
  1. `get_session_store()` consults the context resolver.
  2. `get_sqlite_session_store()` / `_for()` **refuse** when the current context is
     institutional.
  3. The store scope key includes the context zone and tenant.
  4. The process-wide loops (recovery, startup migrations, usage statistics, the
     workspace-migration guard, doctor) iterate personal and institutional stores
     explicitly.

  Wave 1 is safe without this, because institutional turns stay disabled until S7
  (G §1.3 item 3).
- **Found while wiring S1:** `_local_users()`, `migrate_all_workspace_preferences()` and
  `migrate_all_legacy_chat_scopes()` explicitly add `local_admin_user()`. In the
  institutional profile, the new `maintenance_admin_users()` returns none, so these loops
  never touch the admin data root (I2).
