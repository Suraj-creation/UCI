# Institutional platform (`deeptutor.institution`)

## Overview

Organisations get their own AVEN environment on a dedicated deployment (IP-D34). The
package is loaded **only** when `data/user/settings/deployment.json` selects the
`institutional` profile. Personal installs never import it (I14), and import-linter
enforces that.

Design: [spec/egm/institutional_platform/design_draft_institutional_platform.md](../egm/institutional_platform/design_draft_institutional_platform.md),
sub-drafts A, B, C and G. Execution state:
[IMPLEMENTATION_LEDGER.md](../egm/institutional_platform/IMPLEMENTATION_LEDGER.md).

## Key files

| File | Role |
| --- | --- |
| [deeptutor/runtime/deployment_profile.py](../../deeptutor/runtime/deployment_profile.py) | Dependency-free profile switch (`personal` / `institutional`). Lives outside the package so the check itself never imports it. |
| [deeptutor/multi_user/missing_user.py](../../deeptutor/multi_user/missing_user.py) | Fail-closed seam for the five local-admin fallback points; `context_fallback_total`. |
| [deeptutor/institution/__init__.py](../../deeptutor/institution/__init__.py) | `startup()`: database reachable, schema at Alembic head, tenant exists, then fail closed. |
| [deeptutor/institution/settings.py](../../deeptutor/institution/settings.py) | Validated settings; `env:` / `file:` secret references, never inline secrets. |
| [deeptutor/institution/personal_models.py](../../deeptutor/institution/personal_models.py) | Explicit deployment defaults initialize missing personal chat grants for admitted Persons; never institutional routes or admin rights. |
| [deeptutor/institution/context.py](../../deeptutor/institution/context.py) | Principals, `TenantContext`, `ContextRef`, ContextVars, `institution_context()`. |
| [deeptutor/institution/errors.py](../../deeptutor/institution/errors.py) | Error codes and the JSON error envelope. |
| [deeptutor/institution/db/ddl.py](../../deeptutor/institution/db/ddl.py) | Versioned table builders shared by migrations and `tables.py`. |
| [deeptutor/institution/db/tables.py](../../deeptutor/institution/db/tables.py) | Live SQLAlchemy Core metadata. |
| [deeptutor/institution/db/migrations/](../../deeptutor/institution/db/migrations/) | Alembic history (one history, forward-only in production). |
| [deeptutor/institution/db/privileges.py](../../deeptutor/institution/db/privileges.py) | Role grants, re-applied by every migration. |
| [deeptutor/institution/db/catalog.py](../../deeptutor/institution/db/catalog.py) | Global-table allowlist and the append-only tables. |
| [deeptutor/institution/audit.py](../../deeptutor/institution/audit.py) | `AuditRepository` (same-transaction audit). |
| [deeptutor/institution/org.py](../../deeptutor/institution/org.py) | Organization repository; idempotent `create_organization`. |
| [deeptutor/api/institution_setup.py](../../deeptutor/api/institution_setup.py) | Wires the profile into FastAPI: refuses personal auth and admin surfaces, adds error handlers, mounts `/api/inst/*`. |
| [deeptutor/api/routers/institution_health.py](../../deeptutor/api/routers/institution_health.py) | `GET /api/inst/health`. |
| [deeptutor/institution/identity/](../../deeptutor/institution/identity/) | Person, password (argon2id), sessions, rotating refresh, verify, reset, revocation, rate limits (A5). |
| [deeptutor/institution/invites.py](../../deeptutor/institution/invites.py) | Invite create/claim/revoke, role ceiling (A7). |
| [deeptutor/institution/operator.py](../../deeptutor/institution/operator.py) | Operator principal: password + TOTP, no replay, 30-minute token (A8). |
| [deeptutor/institution/mail/](../../deeptutor/institution/mail/) | `Mailer`, `SesMailer`, `RecordingMailer`, templates, outbox, SNS event verification (A12). |
| [deeptutor/institution/jobs.py](../../deeptutor/institution/jobs.py) | Procrastinate app; `context_task` restores tenant, principal and ContextRef or fails closed. |
| [deeptutor/institution/authz/](../../deeptutor/institution/authz/) | Permission table (canonical), `authorize()`, `InstitutionalAccessPolicy` (A6, IP-D38). |
| [deeptutor/multi_user/access_policy.py](../../deeptutor/multi_user/access_policy.py) | The single `AccessPolicy` interface; `GrantsAccessPolicy`; resolver registry. |
| [deeptutor/institution/contexts.py](../../deeptutor/institution/contexts.py) | ContextRef create/resolve; re-validated per request and job (I3). |
| [deeptutor/institution/education/](../../deeptutor/institution/education/) | Education core read model; `learner_enrolled`, `enroll` (C2). |
| [deeptutor/institution/config/](../../deeptutor/institution/config/) | `aven.config/v1` operations, templates, executor, plan/submit/decide/apply/resume (B). |
| [deeptutor/institution/templates/](../../deeptutor/institution/templates/) | Platform templates (`professional-programme@1.0.0`). |
| [deeptutor/institution/content/](../../deeptutor/institution/content/) | ObjectStore (S3/filesystem), content operations, `kb.ingest`, turn assembly, KB access (C4, C5). |
| [deeptutor/institution/people/](../../deeptutor/institution/people/) | Roster import (parse, classify, preview hash, commit, rollback and its plan), per-person operations, membership end with owner protection, people read models, row-PII purge (D). |
| [deeptutor/institution/departure.py](../../deeptutor/institution/departure.py) | Departure processing and the signed Ed25519 export into the learner's personal store (E §E14). |
| [deeptutor/institution/tutor.py](../../deeptutor/institution/tutor.py) | Cohort tutor: gate (E11), C5 assembly, server-side retrieval over bound `org:` KBs, one streamed call on the pinned route. Sealed: no personal user is installed. |
| [deeptutor/institution/conversations/](../../deeptutor/institution/conversations/) | `PgConversationStore` (scoped by tenant, Person, ContextRef; store resolver and SQLite guard), shares, break-glass, visibility, memory opt-in. |
| [deeptutor/institution/evidence.py](../../deeptutor/institution/evidence.py) | Submissions, evaluation job, append-only evidence, instructor judgements, evidence reads. |
| [deeptutor/institution/dashboard.py](../../deeptutor/institution/dashboard.py) | Dashboard read models shaped by the caller's memberships; switcher contexts; materials (F). |
| [deeptutor/institution/llm_routes.py](../../deeptutor/institution/llm_routes.py), [usage.py](../../deeptutor/institution/usage.py) | Approved routes (no default); usage sink and quotas. |
| [deeptutor/institution/llm_client.py](../../deeptutor/institution/llm_client.py) | Isolated Azure/OpenAI provider adapter; bounded streaming/JSON, explicit terminal receipts and secret-safe failures. |
| [deeptutor/institution/tutor_readiness.py](../../deeptutor/institution/tutor_readiness.py) | Route-bound human approval, safe status and explicit cohort activation. |
| [deeptutor/api/institution_streaming.py](../../deeptutor/api/institution_streaming.py) | ASGI disconnect cleanup for started and never-started cohort streams. |
| [deeptutor/institution/llm_client.py](../../deeptutor/institution/llm_client.py) | Isolated approved-route provider adapter for Azure/OpenAI-compatible chat streaming and evaluation JSON; no personal scope or model selection. |
| [deeptutor/api/institution_deps.py](../../deeptutor/api/institution_deps.py) | Cookies, client ip, `current_person`, institutional HTTP/WS authenticators. |
| `deeptutor/api/routers/institution_{auth,invites,people,org,mail_events}.py` | `/api/inst/*` routes (G §5.4). |
| [deeptutor_cli/institution.py](../../deeptutor_cli/institution.py) | `deeptutor inst ...` operator CLI (imports the package lazily). |
| `web/app/(institution)/institution/*`, [web/lib/institution-api.ts](../../web/lib/institution-api.ts) | Login, invite, verify, reset and release-approval pages; typed client. |

## Interface

- `is_institutional() -> bool` — selects the profile; missing file means personal.
- `startup(profile=None, *, engine=None) -> InstitutionalSettings` — raises
  `InstitutionStartupError` when the database is unreachable, the schema is not at head, or
  the tenant is missing. On success it enables fail-closed mode.
- `unit_of_work(engine=None)` — one transaction. Connection failure raises
  `StoreUnavailable` (503). Never falls back.
- **Owner studio (2026-11-14):** `/api/inst/studio` and author-owned
  `/studio/drafts[/{id}]` persist bounded non-roster forms in migration `0009`.
  Owners/admins have explicit `config.write` and `config.apply` permissions.
  Preview uses the existing rollback executor; submission checks revision plus
  a hash bound to all proposed values, then atomically links one pending release.
  `/releases/{id}/apply` and `/resume` use the existing approved-state and stale
  plan checks. Approval is still a separate human `config.approve` action;
  operators/system/AI cannot approve. A human owner may author and approve their
  own proposal, as explicitly requested for self-service institution setup.
  Existing operator CLI operations remain supported. No tenant creation,
  credential changes, student PII or cross-author draft access is exposed.
- Studio forms compile institution name/category, new curriculum sessions or an
  existing published programme, cohort dates, schedules and explicit apply facts.
  Stable identifiers are allocated on save; existing identifiers are preserved.
  Release responses contain a bounded read-only configuration and summary so
  people review actual names/dates rather than only operation identifiers.
  Empty legacy CLI summaries are returned as null so their operation-based
  review remains usable. Studio metadata includes the configured roster column
  mapping; direct student CSV entry preserves that mapping and bulk-import rules.
- Student entry uses the existing roster source, preview/commit, per-row adult
  confirmation, invitation and enrollment services after a release is `complete`.
  Intermediate `applied` and failed `degraded` states still require provisioning.
- **Cohort launch:** `/studio/tutor` exposes safe readiness only. Owner/admin
  `/studio/tutor/approve-demo` (localhost deployment opt-in only) and `/approve`
  require strict explicit confirmation and bounded quotas. Approval fingerprints
  the entire configured route set. Legacy arbitrary readiness strings do not
  authorize model calls; route changes require new approval.
- `/runs/{key}/readiness` is relationship-scoped; `/runs/{key}/activate` requires
  `config.apply`, completed publication/provisioning and all real template facts,
  bound model approval and configured quotas. Production approval rejects
  unverified/demo region or reference-pricing metadata. Demo limitations are
  disclosed rather than treated as production compliance.
- `tutor.prepare` maps an active conversation to safe `turn.active`409; failed
  user-message/preparation work terminalizes the new turn. SSE producer closure
  explicitly finalizes cancellation, even before the first event; in-progress
  blocking provider advancement retains admission until deferred bounded cleanup.
- Cohort SSE uses `Cache-Control: no-store, no-transform` and
  `X-Accel-Buffering: no`. A real Next-proxy test reproduced gzip batching before
  this header fix, then verified separate session/delta/done network chunks.
- Quota admission is atomic in the supported one-API-process pilot. Interrupted
  calls without receipts persist conservative prompt/output-cap estimates;
  successful receipts count once. A missing receipt write leaves a sticky pause;
  unrelated successful writes do not clear it. Durable cross-crash reconciliation
  and budget reservation remain production blockers.
- HTTP share/unshare validates the exact supplied ContextRef as well as Person
  and tenant ownership. The learner UI aborts and generation-guards old
  history/transcripts when switching context, and blocks history/share midstream.
- Every tenant repository method takes `ctx: TenantContext` first and filters by
  `ctx.tenant_id` itself.
- `AuditRepository.record(ctx, action, *, target_type, target_id, ...)` — must run in the
  same transaction as the action. A `detail` carrying secret or text keys is refused.

- `authorize(engine, ctx, permission, resource=None) -> Authorization` — the only
  decision function. A non-person principal → 403. Cross-tenant → 404. No role → 403.
  Relationship missing → 404 for that resource. Every refusal is audited in its own
  transaction.
- `current_access_policy()` — grants in personal installs. In the institutional profile,
  chosen by `current_context.zone`; raises without a context.
- `release.plan / submit / decide / apply / resume` — see sub-draft B.
  - `apply` refuses a stale plan (change-list hash) and writes nothing.
  - Provisioning items are idempotent per `(release, item_key)`.
- `people.service.preview / commit / rollback(apply=False|True)` — sub-draft D.
  - Preview writes nothing and never returns stored Person data; one public `invite`
    outcome hides whether an account exists.
  - Commit takes the tenant advisory lock, recomputes the preview hash, and refuses with
    `roster.stale` (nothing written). A retried commit returns the stored result.
  - Enrollment status follows the Membership; the invite claim activates `pending`
    enrollments.
  - Rollback undoes only what the import recorded, in the claim's lock order.
- `invites.ensure_membership` / `issue_invite` — the split `create_invite` (role ceiling in both).
- `tutor.prepare(...)` then `tutor.stream(...)`: every refusal happens before the first
  byte; the stream is `session`, `delta`*, then `done` or `error`. Chat never writes evidence.
- `llm_client.ChatClient(route)` uses the application's isolated provider factory;
  `tutor.ChatClient` and `tutor.StreamResult` remain re-exported for existing callers
  and the `CLIENT_FACTORY` test seam. Credentials resolve only from the route's
  `env:`/`file:` reference. Individual subscription providers and unknown providers
  are refused. OpenAI-compatible routes default to `api_format="openai_chat"`;
  Azure uses the shared provider's normalized `/openai/v1` Responses surface and
  API-key headers. `api_version` is passed to that provider, which forwards only
  `preview` on the modern surface. Evaluation uses Responses `text.format` for
  Azure and Chat Completions `response_format` on legacy-compatible routes.
  `request_timeout_seconds` defaults to 120 (positive, at most 600), and
  `max_output_tokens` defaults to 2048 (1–8192). Streaming yields incrementally
  through a bounded queue on a private event loop; cancellation closes its
  isolated provider. Provider failures, timeouts, incomplete responses and invalid
  evaluation JSON become safe institutional errors without raw provider details.
  A success requires explicit provider terminal evidence (`reported_finish_reason`
  equals `stop`); a stream that ends without that evidence is incomplete even if
  the shared compatibility layer supplies a legacy default `stop` value.
- `evidence.submit` → job `submission.evaluate` → advisory `evidence` and feedback;
  `evidence.judge` supersedes.
- `services.session.register_store_resolver` and
  `services.session.sqlite_store.register_sqlite_guard`: institutional seams; no-ops in
  personal installs.
- `assemble_turn(engine, ctx, ref, node_key=None)` — C5. It is called by
  `InstitutionalAccessPolicy.apply_turn_policy`, which then raises
  `institution.turns_disabled` until S7.
- **Routes** (`/api/inst`):
  - auth: `auth/{login,refresh,logout,logout-all,verify/*,reset/*}`, `me`, `contexts`;
  - invites and people: `invites/{preview,claim}`, `invites`, `invites/{id}`,
    `invites/{id}/resend`, `members/{id}/revoke-sessions`, `members/{id}/end`;
  - roster: `roster-imports`, `roster-imports/{id}`, `roster-imports/{id}/{commit,rollback,rollback-plan}`;
  - enrollment and assignment: `runs/{key}/enrollments`, `enrollments/{id}/{withdraw,transfer}`,
    `runs/{key}/assignments`, `assignments/{id}`, `groups/{key}/members[/{membership_id}]`;
  - people reads: `people`, `runs/{key}/people` (instructors: names only);
  - tutor and conversations: `tutor/turns` (SSE), `conversations[/{id}]`,
    `conversations/{id}/share`, `runs/{key}/shared-conversations`, `shared-conversations/{id}`;
  - break-glass: `break-glass`, `break-glass/{id}/{approve,deny,revoke}`,
    `break-glass/{id}/conversations[/{session_id}]`, `me/break-glass`;
  - evidence: `runs/{key}/nodes/{node}/slots/{slot}/submissions`, `me/{evidence,submissions}`,
    `runs/{key}/evidence[.csv]`, `runs/{key}/submissions/{id}`, `evidence/{id}/judgements`;
  - `usage`, `visibility`, `memberships/{id}/personal-memory`, `export-keys` (public);
  - dashboard (F10): `dashboard`, `programmes/{key}`, `runs/{key}/summary`, `facts` (GET),
    `runs/{key}/nodes/{node}/materials`, `resources/{version_id}/content`; `me` returns run
    contexts and per-membership permissions; `contexts` accepts `run_key`;
  - organisation and programmes: `org`, `programmes`, `runs/{key}`, `runs/{key}/nodes`;
  - configuration: `releases`, `releases/{id}`, `releases/{id}/{approve,reject}`, `facts`;
  - system: `mail/events`, `health`.
- **Every non-GET request** (and every WebSocket upgrade) must carry a same-origin
  `Origin` (or `Referer`), except `mail/events`.
- **Process-level config reads** in the institutional profile use
  `paths.deployment_settings_paths()`. Admin workspace data is refused.

### Optional personal chat defaults

`deployment.json` may explicitly declare `personal_chat_models` as a list of
`{"profile_id": "...", "model_id": "..."}` selections from the deployment LLM
catalog. Its default is empty. Unknown fields, secret/path material and duplicate
selections are rejected without echoing their values. Provider credentials remain
in the server-side catalog and never enter grants or model option responses.

On the first authenticated personal HTTP request or WebSocket connection,
`ensure_personal_chat_models(auth, runtime)` initializes an absent personal grant
only for a verified, active Person with a currently active membership in the
deployment tenant. The ContextRef and principal must belong to that Person and
tenant. Existing grants, including explicit empty grants, remain authoritative;
the initialization uses the normal grant writer's lock and atomic file write.
Deleted/unavailable models and individual subscription providers are excluded.
The installed account role stays `user` and missing identity still fails closed.

`personal_chat_model_status(settings, catalog=None)` returns only configured and
available booleans and model counts. It describes catalog resolution, not remote
provider connectivity. Personal model defaults do not configure approved
institutional `llm_routes`, enable institutional turns, assert region/ZDR, or
replace institutional route approval and quota checks.

## Invariants enforced in code and tests

- **I1:** catalog test over the live database. Every non-allowlisted table has
  `tenant_id NOT NULL`, a foreign key to `organization`, and an index that starts with
  `tenant_id`. Composite foreign keys block cross-tenant references.
- **I2:** in the institutional profile, `get_current_user`, `user_from_token_payload(None)`,
  `get_account_path_service`, `_resolve_owner` and `admin_scope` raise
  `MissingContextError`. The maintenance loops skip the admin scope.
- **I6/I7:** `aven_app` cannot `UPDATE`, `DELETE` or `TRUNCATE` `audit_event` or
  `operator_audit`, and cannot run DDL. A failed audit insert rolls back the action.
  `NO_DELETE_TABLES` (roster, departure, enrollment, assignment, group members) have no
  `DELETE` either: rows are retired, never removed.
- **I14:** `tests/architecture/test_institution_imports.py`, plus import-linter contracts
  `personal-never-imports-institution` and `institution-boundaries`.

## Tests

`tests/institution/` (real PostgreSQL, marker `pg_integration`, `DEEPTUTOR_TEST_PG_URL`),
`tests/multi_user/test_missing_user_policy.py`,
`tests/architecture/test_institution_imports.py`. CI job: `institution-tests` in
`.github/workflows/tests.yml`.
