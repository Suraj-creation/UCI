# Detailed Implementation — Wave 1 pilot

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).

**Status:** draft for owner review, 2026-11-08. This is a design document. It says what to
build and in what order. It contains no code, and nothing here has been implemented.

**Scope rule.**
- Sub-drafts A, B and C (Wave 1) are specified here to implementation-ready depth.
- Sub-drafts D, E and F (Wave 2) are not written yet. This document fixes their slot in the
  sequence, their prerequisites and the interfaces they must plug into. **No Wave 2 slice
  starts until its sub-draft is approved.**
- Nothing deferred by IP-D34 is built:
  - broad RLS;
  - the changeset engine and reconciler;
  - custom entity types;
  - the operator web console;
  - the onboarding agent;
  - multiple workers.
- IP-D38–IP-D40 are not reopened. §1.3 lists two code facts that amend *details* of
  sub-draft A. Neither changes a decision.

Evidence markers:
- **[V]** — verified in the repository on 2026-11-08, with `path:line`.
- **[P]** — proposed change.
- **[U]** — unverified estimate or assumption.

--------------------------------------------------------------------------------

## 1. Repository grounding

### 1.1 Verified code facts

| # | Fact | Evidence [V] | Consequence for the plan |
|---|---|---|---|
| F1 | `get_current_user()` returns the local admin when no user is set | `deeptutor/multi_user/context.py:22-23` | fail-closed seam point 1 (A4) |
| F2 | `user_from_token_payload(None)` also returns the local admin | `deeptutor/multi_user/context.py:30-32` | fail-closed seam point 2. **Not named in A4**, added here |
| F3 | `get_account_path_service()` returns the process-default `PathService` when no user is set | `deeptutor/multi_user/paths.py:153-158` | fail-closed seam point 3. Added here |
| F4 | `_resolve_owner()` returns `LOCAL_ADMIN_ID` and the default workspace when no user is set ("CLI runs and background jobs act as the deployment") | `deeptutor/multi_user/paths.py:186-189` | fail-closed seam point 4. This is the path a context-less job would take (CUJ 8) |
| F5 | `scope_for_user(..., is_admin=True)` returns the admin scope | `deeptutor/multi_user/paths.py:102-104` | fail-closed seam point 5 (already in A4) |
| F6 | `get_session_store()` chooses between PocketBase and SQLite only. It is called at 46 sites in 21 files, none of which pass a context. | `deeptutor/services/session/__init__.py:15-38`; grep count | the store router goes **inside** `get_session_store()`, not at 46 call sites (§4.6) |
| F7 | Turn runtimes are cached per store scope key | `deeptutor/app/container.py:49-60` | the institutional store needs its own `store_scope` key per tenant |
| F8 | `LearningStore()` resolves its own path from the current path service. It is constructed at about 45 non-test sites in 15 files. | `deeptutor/learning/storage.py:400-413`; grep count | in institutional context, construction must refuse until E supplies the evidence-backed adapter (§4.6) |
| F9 | `load_grant()` is called from 11 non-test places: `tool_access.py:41`, `skill_access.py:18`, `partner_access.py:58`, `model_access.py:76`, `learning_access.py:16`, `knowledge_access.py:76` and `:307`, `api/routers/multi_user.py:510`, `:627`, `:776`, `services/workspace/kb_move.py:73`, `services/workspace/data_migration.py:305` | grep | these are the call sites the `AccessPolicy` guard covers (C6, IP-D38) |
| F10 | `apply_learning_policy` has exactly one request-path caller | `deeptutor/services/session/turns/request_preparer.py:398-403` | single insertion point for the institutional policy branch (C5) |
| F11 | Every LLM call is recorded in the owner's `usage.sqlite3` | `deeptutor/services/llm/usage_ledger.py:37-40`; called from `deeptutor/services/llm/metrics.py:168` | institutional usage would land in a per-user SQLite file. It must be routed to PostgreSQL (operational metadata) in E (§4.6) |
| F12 | The session cookie uses `SameSite=None` whenever `cookie_secure` is on | `deeptutor/api/routers/auth.py:36-37`, `:140-145` | **contradicts A5's "same attributes"** for the institutional access cookie (§1.3) |
| F13 | No CSRF defence exists in `deeptutor/api` | grep `csrf`: no matches | institutional state-changing endpoints need one (§5.6) |
| F14 | Routers are mounted statically. The shared auth dependency is `_auth = [Depends(require_learning_surface)]`. Startup runs in `lifespan`. | `deeptutor/api/main.py:584-804`, `:600`, `:105-106` | institutional routers mount conditionally inside the existing structure (§3) |
| F15 | CLI groups are registered with `app.add_typer` | `deeptutor_cli/main.py:52-64` | `inst` is one more group |
| F16 | `.importlinter` has three contracts, none about `deeptutor.institution` | `.importlinter:1-37` | add two contracts (§3) |
| F17 | None of SQLAlchemy, Alembic, psycopg, argon2-cffi, Procrastinate, boto3 or pyotp is declared | grep over `pyproject.toml`, `requirements*.txt`: no matches | new optional dependency group `institution` (§3, ADR-001) |
| F18 | WebSocket auth runs before `accept()` | `deeptutor/api/routers/auth.py:541` | context resolution plugs in here (A4) |
| F19 | Web route groups: `(admin)`, `(auth)`, `(settings)`, `(utility)`, `(workspace)`. Sidebar entries live in `PRIMARY_NAV` with a `surfaces` gate. | `web/app/`; `web/components/sidebar/nav-entries.ts:16-40` | new `(institution)` route group and one `PRIMARY_NAV` entry |
| F20 | CI runs `.github/workflows/tests.yml`. Playwright is configured in `web/`. | `.github/workflows/`; `web/playwright.config.ts` | add a PostgreSQL service job and an institutional e2e project |
| F21 | A `Dockerfile` and three compose files exist | repo root | the pilot image is built from the existing `Dockerfile` |

### 1.2 Disposition of existing modules

| Module | Disposition | What changes [P] |
|---|---|---|
| `multi_user/context.py`, `multi_user/paths.py` | **extend** (profile seam) | A registered "missing-user policy" replaces the five fallbacks F1–F5. The default policy keeps today's behaviour (personal). The institutional policy raises `MissingContextError` and counts `context_fallback_total`. |
| `services/session/__init__.py` | **extend** (registry seam) | `get_session_store()` first asks a registered resolver. The institutional resolver returns the PostgreSQL store when the current ContextRef is institutional, and the personal SQLite store when it is personal. No resolver registered = today's behaviour. |
| `services/session/turns/request_preparer.py` | **extend** | Institutional step (C5) at the `apply_learning_policy` call site (F10). The call goes through `AccessPolicy`. |
| `learning/storage.py` | **isolate** (Wave 1), **extend** (E) | Wave 1: construction in institutional context raises. E: a storage interface with SQLite (personal) and evidence-backed (institutional) adapters. |
| `services/llm/metrics.py` / `usage_ledger.py` | **isolate** (Wave 1), **extend** (E) | Wave 1: institutional turns are disabled, so no institutional call reaches the ledger. E: a registered usage sink writes institutional calls to PostgreSQL. |
| `multi_user/grants.py`, `learning_access.py`, `knowledge_access.py`, `tool_access.py`, `skill_access.py`, `model_access.py`, `partner_access.py` | **reuse** for personal context, behind `GrantsAccessPolicy` | Grant schema extended with an adult band and `scope: personal` (IP-D38). |
| `api/routers/auth.py` | **reuse** JWT helpers and `ws_require_auth`; **do not reuse** `_cookie_attrs()` for institutional cookies (F12) | Institutional cookies get their own attribute set (§1.3). |
| `api/routers/auth.py` user admin, CSV import (`:1707`), grants editor in `api/routers/multi_user.py` | **replace by profile** | Refused server-side in `institutional` (A2). |
| `api/routers/multi_user.py:247` `_stage_assigned_materials` | **not used** for institutional content (C4) | — |
| `knowledge/` engine, KB manager cache | **reuse** under tenant roots (C4) | New `org:` id branch in `knowledge_access.resolve_kb`, delegated to `InstitutionalAccessPolicy`. |
| `services/workspace/context.py` (`WorkspaceScope`) | **reuse pattern** | Same ContextVar pattern for `current_principal` and `current_context`. |
| `services/cron/service.py` | **untouched** | Institutional jobs use Procrastinate (IP-D22). |
| `multi_user/audit.py` (JSONL) | **untouched** in personal | Institutional audit is `audit_event` (A9). |
| `users.json` identity (`multi_user/identity.py`) | **untouched** in personal; **never imported** by `deeptutor.institution` | Import-linter contract (A5). |

### 1.3 Contradictions and additions found while grounding

These amend details of sub-draft A. They do not change IP-D38, IP-D39 or IP-D40.

1. **Cookie attributes (F12, F13).** A5 says the institutional access cookie uses "the same
   attributes as `api/routers/auth.py:136-143`". With `cookie_secure` on, those attributes
   are `SameSite=None`, so the browser sends the cookie on cross-site requests, and there is
   no CSRF defence. **Amendment:**
   - Institutional cookies are `HttpOnly; Secure; SameSite=Lax`, host-only (no `Domain`).
   - The refresh cookie is path-scoped to the refresh endpoint.
   - Every non-GET institutional request must carry an `Origin` header (or, failing that, a
     `Referer`) that matches `public_base_url`. Otherwise it is refused (`csrf.origin_mismatch`).
   - The personal profile's cookies are not changed.
2. **Five fail-open points, not two (F1–F5).** A4 centralises the fallback in
   `get_current_user()` and "the `paths.py` admin-root helpers". The code has five such
   points. **Addition:** the missing-user policy seam covers all five, and the fail-closed
   test (A11 item 2) asserts each one raises in the institutional profile.
3. **Usage ledger (F11).** Not a contradiction: E owns LLM usage. **Addition:** until E
   lands, the institutional context is refused at the request preparer
   (`institutional_turns_enabled = false`), so no institutional data can reach per-user
   SQLite in the meantime (I4, I5).

--------------------------------------------------------------------------------

## 2. Traceability

| Component | IP decisions | Invariants | Goals | CUJs | Slice |
|---|---|---|---|---|---|
| Deployment profile and registry seams | IP-D34, IP-D36, IP-D37 | I2, I14 | G2, G5 | all | S1 |
| Fail-closed context (missing-user policy, ContextVars, ContextRef) | IP-D09, IP-D34 | I2, I3 | G5 | 4, 5, 8 | S1, S3 |
| Tenant model, catalog test, two-tenant fixture | IP-D19, IP-D33, IP-D34 | I1, I13 | G2 | 6, 10 | S1 |
| Database package, Alembic, DB roles | IP-D22, IP-D31, IP-D39 | I1, I6, I7 | G4, G10 | 7 | S1 |
| Institutional identity, sessions, rate limiting | IP-D17, IP-D27, IP-D36 | I2, I14 | G7 | 2 | S2 |
| Invite primitive | IP-D26 | I7 | G6 | 1, 2 | S2 |
| Operator principal and CLI | IP-D16, IP-D34, IP-D39 | I11 | G7, G8 | 1, 2 | S2 |
| Audit | IP-D31 | I7 | G8 | 1, 2, 6 | S1 (table), S2 (use) |
| Mail (SES) | IP-D40 | I7 | G6, G7 | 1, 2, 3 | S2 |
| Authorization and `AccessPolicy` | IP-D18, IP-D38 | I8, I13, I15 | G2, G3 | 4, 5, 6 | S3 |
| Configuration and release | IP-D13, IP-D14, IP-D34 | I7, I8, I9, I10 | G1, G8, G9 | 2, 3, 10 | S4 |
| Education core | IP-D23, IP-D24, IP-D25 | I1, I9 | G1, G9 | 2, 3, 10 | S4 |
| Content, object store, tenant KB roots | IP-D12, IP-D38, IP-D39 | I4, I5 | G1 | 4 | S5 |
| Context assembly in the request preparer | IP-D09, IP-D38 | I3, I15 | G1 | 4 | S5 |
| Roster import (D) | IP-D26, IP-D07 | I7 | G6 | 3 | S6 |
| Institutional conversations, store router, evidence, mastery interface, usage, quotas (E) | IP-D10, IP-D11, IP-D35, IP-D37 | I4, I5, I6, I12 | G3, G4, G5, G11 | 4, 5, 7, 9 | S7 |
| Institution UI and dashboard (F) | IP-D15 | I8 | G1, G3 | 2, 4, 6 | S8 |
| Operations, backup, restore, load | IP-D39, IP-D40 | — | G10, G11 | 7 | S9 |

--------------------------------------------------------------------------------

## 3. Files to create or modify

All paths are relative to `DeepTutor/`. "New" files do not exist today.

### Backend: new package `deeptutor/institution/`

| Path | Purpose |
|---|---|
| `institution/__init__.py` | `install(app)` entry point, called only when the profile is `institutional` |
| `institution/profile.py` | load and validate `deployment.json` (A2) |
| `institution/errors.py` | the error codes in §5.8 |
| `institution/context.py` | `PersonPrincipal`, `OperatorPrincipal`, `TenantContext`, `current_principal`, `current_context`, `institution_context(...)` scope helper |
| `institution/db/engine.py` | engine and session factory (SQLAlchemy 2.0 + psycopg 3, sync and async); pool sized for one worker |
| `institution/db/uow.py` | unit of work: one transaction, audit inside it (I7) |
| `institution/db/models/*.py` | table definitions grouped as `org`, `identity`, `audit`, `context`, `config`, `education`, `content` |
| `institution/db/migrations/` | Alembic environment and versions (§4.2) |
| `institution/db/catalog.py` | the global-table allowlist used by the catalog test |
| `institution/identity/models.py`, `identity/pg.py`, `identity/service.py`, `identity/passwords.py`, `identity/ratelimit.py` | A5 |
| `institution/org/service.py`, `org/pg.py` | Organization, OrgUnit, settings (A3) |
| `institution/invites/service.py`, `invites/pg.py` | A7 |
| `institution/operator/service.py`, `operator/totp.py` | A8 |
| `institution/audit/pg.py` | `AuditRepository` (A9) |
| `institution/authz/permissions.py`, `authz/__init__.py`, `authz/policy.py`, `authz/institutional.py` | static permission table, `authorize()`, `InstitutionalAccessPolicy` (A6, C6) |
| `institution/config/ops.py`, `config/validate.py`, `config/plan.py`, `config/apply.py`, `config/templates.py` | B2–B5 |
| `institution/templates/professional-programme@1.0.0.yaml` | the first template (B2) |
| `institution/education/pg.py`, `education/service.py` | C2 |
| `institution/content/storage.py`, `content/pg.py`, `content/kb.py`, `content/assembly.py` | C4, C5 |
| `institution/mail/__init__.py`, `mail/ses.py`, `mail/sns.py`, `mail/templates/*` | A12 |
| `institution/jobs.py` | Procrastinate app and the context-restoring task wrapper (§5.5) |
| `institution/seams.py` | registers the missing-user policy, the session-store resolver and the `AccessPolicy` resolver into the personal-side registries |

### Backend: personal-side seams (modified)

| Path | Change | Rationale |
|---|---|---|
| `deeptutor/core/access_policy.py` (new) | `AccessPolicy` protocol and the resolver registry, dependency-free | lets personal code call the interface without importing institution (I14, C6) |
| `deeptutor/multi_user/context.py` | `get_current_user()` and `user_from_token_payload(None)` delegate to the registered missing-user policy | F1, F2 |
| `deeptutor/multi_user/paths.py` | `get_account_path_service()`, `_resolve_owner()`, `scope_for_user(is_admin=True)` delegate to the same policy | F3–F5 |
| `deeptutor/multi_user/grants.py` | adult band, `scope: personal` | IP-D38 |
| `deeptutor/multi_user/learning_access.py`, `knowledge_access.py`, `tool_access.py`, `skill_access.py`, `model_access.py`, `partner_access.py` | wrapped by `GrantsAccessPolicy`; `knowledge_access.resolve_kb` gains the `org:` branch, which delegates to the policy | F9, IP-D38 |
| `deeptutor/services/session/__init__.py` | consult the registered store resolver first | F6 |
| `deeptutor/services/session/turns/request_preparer.py` | institutional step at the policy call site; refuses while `institutional_turns_enabled` is false | F10, §1.3 item 3 |
| `deeptutor/learning/storage.py` | `__init__` refuses when the current context is institutional (Wave 1) | F8 |
| `deeptutor/api/main.py` | in `lifespan`: if `is_institutional()`, call `institution.install(app)`; skip the user-admin and grants routers | F14, A2 |
| `deeptutor/api/routers/auth.py` | `ws_require_auth` calls the registered context resolver when one is present | F18 |
| `deeptutor/api/routers/institution_*.py` (new) | `institution_auth`, `institution_org`, `institution_config`, `institution_invites`, `institution_mail_events` | §5.4 |
| `deeptutor_cli/institution.py` (new); `deeptutor_cli/main.py` | `inst` command group | F15 |
| `.importlinter` | contract 1: `deeptutor.multi_user`, `deeptutor.services`, `deeptutor.learning`, `deeptutor.knowledge`, `deeptutor.core` must not import `deeptutor.institution`. Contract 2: `deeptutor.institution` must not import `deeptutor.multi_user.identity` directly (indirect paths through the shared KB engine fail closed at runtime; owner-approved 2026-11-08, ledger contradiction 5). | A2, A5, F16 |
| `pyproject.toml`, `requirements/institution.txt` (new) | optional group `institution`: SQLAlchemy 2.0, psycopg 3, Alembic, argon2-cffi, Procrastinate, boto3, pyotp, python-ulid | F17; not installed for personal users |

### Web

| Path | Change |
|---|---|
| `web/app/(institution)/institution/page.tsx` and children | Wave 1: `invite/[token]`, `login`, `reset`, `releases/[id]` (approval view, B4). Wave 2 (F): dashboard, cohort and evidence views. |
| `web/components/sidebar/nav-entries.ts` | one `PRIMARY_NAV` entry "Institution", shown only when `/api/inst/me` reports a membership with an admin-level role (F19) |
| `web/components/context-switcher/*` (new, S7/S8) | the personal/institutional context switcher (A4) |
| `web/lib/institution-api.ts` (new) | typed client for §5.4 |

### Tests

| Path | Content |
|---|---|
| `tests/institution/conftest.py` | PostgreSQL fixture (CI service container), two tenants, Alembic upgrade to head |
| `tests/institution/test_catalog.py` | I1 catalog test |
| `tests/institution/test_fail_closed.py` | F1–F5 and every entry path (A11-2) |
| `tests/institution/test_cross_tenant.py` | the two-tenant matrix (A11-3) |
| `tests/institution/test_identity.py`, `test_invites.py`, `test_operator.py`, `test_mail.py`, `test_authz.py`, `test_access_policy.py`, `test_config_*.py`, `test_education.py`, `test_content.py`, `test_migrations.py`, `test_privileges.py` | per §6 |
| `tests/institution/fixtures/k12_board_fixture.yaml` | G9 fixture (Q-H) |
| `tests/architecture/test_institution_imports.py` | personal profile does not import `deeptutor.institution`; request-path `load_grant` guard (C7-7) |
| `web/e2e/institution/*.spec.ts` | CUJ acceptance (§6.7) |

### Spec and operations (not source)

| Path | Content |
|---|---|
| `spec/egm/institutional_platform/adr/ADR-0NN-*.md` | §9; each written when its slice starts |
| `spec/backend/institution.md` | package contract, written in S1 and updated in each slice (repo rule: update the contract in the same change) |
| ops repository (outside this repo) | infrastructure definitions, runbooks, the Fintech organisation config (I9) |

--------------------------------------------------------------------------------

## 4. Implementation sequence

### 4.1 Slices and dependencies

```mermaid
flowchart LR
    S0[S0 Prerequisites<br/>and spikes] --> S1[S1 Foundation]
    S1 --> S2[S2 Identity, operator,<br/>audit, mail]
    S2 --> S3[S3 Authorization,<br/>AccessPolicy, ContextRef]
    S3 --> S4[S4 Education core,<br/>config and release]
    S4 --> S5[S5 Content and<br/>context assembly]
    S4 --> S6[S6 Roster import<br/>Wave 2 D]
    S5 --> S7[S7 Conversations, evidence,<br/>usage, quotas — Wave 2 E]
    S3 --> S7
    S7 --> S8[S8 Institution UI and<br/>dashboard — Wave 2 F]
    S6 --> S8
    S0 -.-> S9[S9 Operations and<br/>go-live]
    S8 --> S9
```

| Slice | Delivers | Prerequisites (hard) | Exit criteria | Estimate [U] |
|---|---|---|---|---|
| **S0 Prerequisites and spikes** | named AWS operator (Q-I); Q-B route search started; RPO/RTO set; `institution` dependency group approved; the three spikes in §4.3 | none | Q-I named; spikes reported go or no-go | 0.5–1 eng-week (spikes), plus owner time |
| **S1 Foundation** | profile loader; registry seams (missing-user policy, store resolver, `AccessPolicy` resolver), all no-ops in personal; db package; Alembic baseline; DB roles; `organization`, `org_unit`, `operator_principal`, `audit_event`, `template_catalog`; ContextVars; catalog test; two-tenant fixture; import-linter contracts; CI PostgreSQL job | S0 dependency approval | personal suite passes unchanged; institutional startup refuses without PostgreSQL at head; F1–F5 raise in institutional; catalog test green | 1–2 |
| **S2 Identity, operator, audit, mail** | A5, A7 (primitive), A8, A9, A12; `institution_auth`, `institution_invites`, `institution_mail_events`; `deeptutor inst login`, `operator create`, `org create`, `invite owner` | S1 | A11 items 1, 4, 5, 7, 8 pass; CUJ 1 passes against the `RecordingMailer` | 2–3 |
| **S3 Authorization and context** | permissions table; `authorize()`; `assignment`, `access_grant`, `context_ref`; `InstitutionalAccessPolicy`; `GrantsAccessPolicy` wrapping F9 sites; the `load_grant` guard; context middleware for HTTP and WS | S2 | A11 item 6; C7 item 7; refusal audit rows | 1–1.5 |
| **S4 Education core, config and release** | C2 tables; B2–B6; `professional-programme@1.0.0`; `deeptutor inst plan / submit / apply / resume`; approval API and `releases/[id]` page | S3 (approval needs `authorize`) | B8 items 1–8; C7 items 1–2; K-12 fixture in CI (needs Q-H) | 2–3 |
| **S5 Content and context assembly** | C4 tables; `ObjectStore` (S3 and filesystem); tenant KB roots; ingestion as provisioning items; C5 step in the request preparer, still behind `institutional_turns_enabled=false` | S4 | C7 items 3–6, tested at the preparer level with turns disabled | 1–2 |
| **S6 Roster import (D)** | per sub-draft D | S4; **D approved**; Fintech answers C2 (roster format) and C5 (age confirmation) | per D | 1 |
| **S7 Conversations, evidence, usage, quotas (E)** | PostgreSQL `SessionStoreProtocol` implementation and resolver; evidence repository; mastery storage interface; usage sink; quotas; departure export; `institutional_turns_enabled` turned on | S3, S5; **E approved**; Q-B (an approved LLM route); Q-G (quota values) | G3, G4, G5, G11 tests; CUJ 4, 5, 7, 8, 9 | 2.5–4 |
| **S8 Institution UI and dashboard (F)** | per sub-draft F: sidebar entry, context switcher, cohort and evidence views, learner visibility statement | S6, S7; **F approved** | CUJ 2–6 end to end in Playwright | 1.5–2.5 |
| **S9 Operations and go-live** | §7; restore drills; load test; production gates | S0 (infrastructure can start once Q-I is named); S8 for the final drills | G10 checklist; go-live gate in §7.8 | 1.5–2 |

Total: about **14–22 engineer-weeks [U]**. The estimates are sized against the sub-drafts
and the code facts in §1. They are not a schedule: calendar time depends on team size and on
Q-A, Q-B and Q-I, which no amount of engineering shortens. IP-D34 sets no fixed date.

### 4.2 Migration order

Alembic, forward-only in production. Each migration ends by re-applying the privilege grants
for `aven_app` and `aven_readonly`, and `test_privileges.py` checks the result.

| # | Migration | Slice |
|---|---|---|
| 0001 | `organization`, `org_unit`, `operator_principal`, `audit_event`, `template_catalog` | S1 |
| 0002 | `person`, `auth_identity`, `auth_session`, `refresh_token`, `email_token`, `membership`, `invite`, `outbound_email`, `email_suppression` | S2 |
| 0003 | Procrastinate schema, applied through Alembic so there is one migration history | S2 (mail is the first job) |
| 0004 | `assignment`, `access_grant`, `context_ref` | S3 |
| 0005 | `release`, `provisioning_item`, `readiness_fact`, education core (C2) | S4 |
| 0006 | `resource`, `resource_version`, `resource_binding` | S5 |
| 0007+ | roster import (D); institutional conversations, evidence, usage, quota (E) | S6, S7 |

Rules:
- **Expand, then contract.** A migration never breaks the previous application image, so an
  application rollback never needs a database rollback (§7.5).
- `downgrade()` exists for tests only. Production rollback is restore, not downgrade.
- `test_migrations.py`:
  - upgrade from empty to head;
  - the autogenerate diff against the models is empty;
  - each migration applies to a database seeded at the previous head.
- Every production migration first runs against a restored copy of production (§7.4).

### 4.3 Spikes (go or no-go gates in S0)

| Spike | Question | Go | No-go fallback |
|---|---|---|---|
| SP-1 Procrastinate | Does Procrastinate run with the sync and async code paths, one worker, the Alembic-managed schema, and context restoration? | the mail job runs and retries, restoring context | `SKIP LOCKED` jobs table (Alternative X). Recorded in ADR-008; IP-D22 stays intact. |
| SP-2 Store router | Do all 46 `get_session_store()` call sites (F6) behave correctly when the resolver returns a context-chosen store? Which assume one store per process (e.g. `list_nonterminal_turns` at startup, usage aggregation in `settings.py:2462`)? | an inventory with each site classed as *per-session*, *per-context* or *process-wide*; process-wide sites have a stated rule | design E to narrow the resolver to per-session sites only. Process-wide sites call both stores explicitly. |
| SP-3 KB engine under tenant roots | Can the existing KB engine index and retrieve under `<institution_storage_root>/<tenant_id>/knowledge_bases/<kb_key>/` with the `org:` id, using the existing manager cache? | one ingest and retrieve round trip in a test | C4 amendment before S5 |

### 4.4 What may run in parallel

Only work with no unresolved dependency between them:
- S9 infrastructure provisioning (VPC, RDS, S3, SES domain verification, IAM) runs alongside
  S1–S5 once Q-I is named.
- Authoring the K-12 fixture (Q-H) runs alongside S1–S3.
- Writing sub-drafts D, E and F runs alongside S1–S5. E should be approved before S5 ends,
  so S7 does not wait.
- S5 and S6 run in parallel once S4 is done. They touch different files and tables.

Everything else is sequential. The identity, authorization and context code (S2 and S3) is
the base of every later check, so nothing that enforces access is built before it.

--------------------------------------------------------------------------------

## 5. Contracts

Table columns are defined in sub-drafts A, B and C and are not repeated here. This section
fixes how they are used.

### 5.1 Entity conventions

- **Ids.** `id` is a ULID string generated by the application before insert. Configured
  entities also carry `key`, unique per `(tenant_id, table)`.
- **Tenant columns.** Every tenant table has `tenant_id` with a foreign key to
  `organization.id`. References between tenant tables use composite foreign keys
  `(tenant_id, x_id)`, so a row cannot point at another tenant's row.
- **Time.** All timestamps are `timestamptz` in UTC.
- **Provenance.** Configured rows carry `created_by_release_id`. Rows from people actions
  carry the actor in the matching audit row.
- **Retire, never delete.** Rows that evidence or audit can refer to are retired with a
  status, never deleted (B4).
- **Global tables (allowlist).** `organization`, `person`, `auth_identity`,
  `operator_principal`, `template_catalog`, `email_suppression`, and the Procrastinate
  tables.
  - `email_suppression` is global because a hard bounce is a property of the address, not
    the tenant.
  - The Procrastinate tables are global because jobs carry the tenant in their payload. The
    allowlist names each one; nothing else may join it without review.

### 5.2 Repository contract

- Every method's first parameter is `ctx: TenantContext` (`tenant_id` plus the acting
  principal). The repository applies `WHERE tenant_id = :tenant_id` itself.
- No method takes raw SQL, a free-form filter or an unscoped id list.
- Global-table repositories (`PersonRepository`, `OperatorRepository`) take no tenant. They
  are reachable only from the identity and operator services, never from routers.
- Repositories are called inside a unit of work: `with uow(ctx) as tx:`. One PostgreSQL
  transaction covers the action and its audit row (I7).
- Reads that cross a relationship do not decide access. They return data; `authorize()`
  decides. A repository never relaxes its tenant filter.

Repositories by slice:

| Slice | Repositories |
|---|---|
| S1 | `OrganizationRepository`, `AuditRepository`, `TemplateCatalogRepository` |
| S2 | `PersonRepository` (global), `AuthIdentityRepository` (global), `AuthSessionRepository`, `RefreshTokenRepository`, `EmailTokenRepository`, `MembershipRepository`, `InviteRepository`, `OutboundEmailRepository`, `SuppressionRepository` (global), `OperatorRepository` (global) |
| S3 | `AssignmentRepository`, `AccessGrantRepository`, `ContextRefRepository` (insert and read only; no update method exists) |
| S4 | `ReleaseRepository`, `ProvisioningItemRepository`, `ReadinessFactRepository`, `DefinitionRepository` (definitions, versions, nodes, slots), `RunRepository` (runs, schedules, periods, enrollments, groups), `FrameworkRepository` |
| S5 | `ResourceRepository` (resources, versions, bindings) |

### 5.3 Service boundaries

- **Routers** parse input, call one service method, and map the result or error. Routers
  never import repositories. A test enforces this with import-linter.
- **Services** open the unit of work, call `authorize()`, call repositories and write audit.
- **The CLI** calls the same services as the routers, with an `OperatorPrincipal`.
- **The turn pipeline** reaches institutional data only through `content/assembly.py` (C5)
  and, from S7, the store resolver and evidence repository.

| Service | Owns | Called by |
|---|---|---|
| `IdentityService` | login, refresh, logout, verify, reset, revoke, rate limits | `institution_auth` router |
| `InviteService` | create, send (job), claim, revoke | invites router, CLI, roster import (S6) |
| `OperatorService` | operator create, login, TOTP | CLI only |
| `OrgService` | org create, suspend, profile, settings, readiness facts | CLI, org router |
| `ReleaseService` | validate, plan, submit, approve, reject, apply, resume | CLI (plan, submit, apply, resume), config router (approve, reject) |
| `EducationService` | read models for programmes, runs, released nodes | org router, `content/assembly.py` |
| `ContentService` | resource registration, ingestion jobs, binding resolution | `ReleaseService.apply`, `content/assembly.py` |
| `ContextService` | create and resolve ContextRefs | context middleware, `/api/inst/contexts` |

### 5.4 API contracts (Wave 1)

All routes are under `/api/inst`. They are mounted only in the `institutional` profile.
Responses are JSON. Errors use the §5.8 envelope.

| Method and path | Auth | Permission / check | Request | Response | Notable errors |
|---|---|---|---|---|---|
| `POST /auth/login` | none | rate limited per IP and per account | `email`, `password` | 204; sets access and refresh cookies | `auth.invalid_credentials` (401, same body for unknown accounts), `rate_limited` (429) |
| `POST /auth/refresh` | refresh cookie | rotation; reuse revokes the session | — | 204; new cookies | `auth.session_revoked` (401) |
| `POST /auth/logout`, `POST /auth/logout-all` | access cookie | own sessions | — | 204 | — |
| `POST /auth/verify/resend`, `POST /auth/verify/confirm` | none / token | rate limited; single-use token | `email` / `token` | 204 | `token.invalid` (400) |
| `POST /auth/reset/request`, `POST /auth/reset/confirm` | none / token | identical response; confirm revokes all sessions | `email` / `token`, `password` | 204 | `token.invalid` (400) |
| `GET /invites/{token}` | none | token valid, unexpired, unclaimed | — | organisation display name, role label, masked email, whether an account exists | `token.invalid` (404) |
| `POST /invites/{token}/claim` | none (new Person) or access cookie (existing Person) | A7 claim rules | `password` (new Person only) | 204 | `invite.email_mismatch` (403), `invite.account_unverified` (403) |
| `POST /invites` | access cookie | `people.invite`; role ceiling (A7) | `email`, `role_key`, `unit_key?` | `invite_id` | `authz.denied`, `mail.suppressed` (409) |
| `DELETE /invites/{id}` | access cookie | `people.invite` | — | 204 | — |
| `POST /members/{membership_id}/revoke-sessions` | access cookie | `people.manage` | — | 204 | — |
| `GET /me` | access cookie | own data | — | Person summary; memberships with role labels; available contexts | — |
| `POST /contexts` | access cookie | membership active and owned by the caller; Run enrollment, where a Run is named | `membership_id`, `run_key?` | `context_ref_id` (reuses an identical ContextRef) | `context.invalid` (403) |
| `GET /org` | access cookie + context | any active membership | — | profile, settings visible to the role | — |
| `GET /programmes`, `GET /runs/{run_key}`, `GET /runs/{run_key}/nodes` | access cookie + context | learner: enrolled, released nodes only; instructor: `instructs` assignment; admin roles: all | — | read models | `authz.denied` |
| `GET /releases`, `GET /releases/{id}` | access cookie | `config.read` | `status?` | release with plan, diff and impact | — |
| `POST /releases/{id}/approve`, `POST /releases/{id}/reject` | access cookie | `config.approve` (owner, admin); a person principal only (I8) | `comment` | 204 | `release.state` (409), `release.stale` (409) |
| `POST /facts` | access cookie | `config.approve` | `fact_key`, `value` | 204 | `config.invalid` (422) |
| `POST /mail/events` | SNS signature, no cookie | signature valid; topic ARN matches settings | SNS envelope | 204 | `sns.signature_invalid` (403) |
| `GET /health` | none | — | — | `{status, db, schema_head}`; no tenant data | 503 when PostgreSQL is down |

Wave 2 adds roster import (D), conversations and sharing, break-glass, evidence views and
quotas (E), and dashboard read models (F). Each is specified in its sub-draft before S6–S8.

**Cross-tenant and unrelated ids** return `404 not_found`, not 403, so ids cannot be
enumerated. The refusal is still audited as `authz.denied` with the true reason.

### 5.5 Context propagation

| Path | Mechanism | Fails how |
|---|---|---|
| HTTP | Middleware, institutional profile only: access cookie → `auth_session` (not revoked, not expired) → Person (active). Context: the session's stored `context_ref_id`, or `X-AVEN-Context` for new sessions. Installs `current_principal` and `current_context`. | 401 / 403; audit `context_refused` |
| WebSocket | Same resolution inside `ws_require_auth` before `accept()` (F18). Each turn on the socket re-checks session revocation and membership (C6 item 4). | close with policy-violation code |
| Async tasks, `asyncio.to_thread` | ContextVars propagate automatically | — |
| `loop.run_in_executor`, `ThreadPoolExecutor.submit`, `threading.Thread` | **do not** copy ContextVars. Institutional code must use `asyncio.to_thread` or `contextvars.copy_context().run`. A test greps `deeptutor/institution` and the turn pipeline for bare executor use. | without context, the missing-user policy raises |
| Procrastinate job | Wrapper `context_task`. Enqueue requires `principal` and `context_ref_id` in the payload. The worker re-loads both, re-checks the membership and authorization, then runs inside `institution_context(...)`. | `MissingContext`; no retry until fixed; audit row |
| Operator CLI | `deeptutor inst login` installs an `OperatorPrincipal`. `--tenant` must equal the deployment `tenant_key`. | command refused |
| Agent and tool calls | Inherit the turn's ContextVars. Tools get `TenantContext` from the server, never from model arguments (I3, I8). | tool refused |

### 5.6 Authorization

- **One decision function.** `authorize(principal, permission, resource, ctx)` (A6).
  `AccessPolicy` (C6) calls it for institutional context.
- **Access checks happen in services.** Routers do not decide access. A test lists every
  institutional route and asserts that each one calls `authorize` or is in the explicit
  public list (`login`, `refresh`, `verify`, `reset`, `invites/{token}`, `mail/events`,
  `health`).
- **CSRF.** Every non-GET route checks `Origin`, or `Referer` as a fallback, against
  `public_base_url` (§1.3 item 1).
- **Pilot permission table:**

| Permission | owner | admin | advisor | instructor | learner | Relationship check |
|---|---|---|---|---|---|---|
| `config.read` | ✓ | ✓ | ✓ | — | — | — |
| `config.approve` | ✓ | ✓ | — | — | — | — |
| `people.invite` | ✓ | ✓ | ✓ (learner, instructor only) | — | — | role ceiling (A7) |
| `people.manage` | ✓ | ✓ | — | — | — | — |
| `programme.read` | ✓ | ✓ | ✓ | ✓ | ✓ | learner: enrolled Run; instructor: assigned Run |
| `content.read` | ✓ | ✓ | ✓ | ✓ | ✓ | learner: active Enrollment and released node; instructor: `instructs` the Run |
| `audit.read` | ✓ | ✓ | — | — | — | — |
| `evidence.read.run` (S7) | ✓ (policy) | ✓ (policy) | ✓ (policy) | ✓ | own only | instructor: `instructs` the Run |
| `conversation.read.shared` (S7) | — | — | — | ✓ | own only | a learner share record exists |

- Operators pass no row in this table. They only reach the operator commands (A8).

### 5.7 Storage selection

| Data | Personal context | Institutional context | Selected by |
|---|---|---|---|
| Chat sessions and messages | `SQLiteSessionStore` (or PocketBase, unchanged) | PostgreSQL session store (S7) | the store resolver registered in `get_session_store()`, reading `current_context.zone` |
| Mastery and evidence | `LearningStore` (SQLite) | evidence repository (S7); before S7, `LearningStore()` raises | the context zone |
| LLM usage | `usage.sqlite3` | PostgreSQL usage table (S7) | the usage sink registered in `metrics.py` |
| Knowledge bases | personal KB roots via grants | tenant KB roots via `InstitutionalAccessPolicy` | the `AccessPolicy` resolver |
| Institutional objects | — | S3 (`ObjectStore`) | — |
| Identity | `users.json` | PostgreSQL | the deployment profile |

There is no fallback in either direction (I4). If the resolver cannot determine the zone, it
raises.

### 5.8 Error behaviour

Envelope: `{"error": {"code": "<code>", "message": "<safe text>", "request_id": "<ulid>"}}`.
Messages never contain another person's data, token values or SQL.

| Condition | Code | HTTP | Behaviour |
|---|---|---|---|
| No or expired access cookie | `auth.required` | 401 | — |
| Session revoked | `auth.session_revoked` | 401 | cookies cleared |
| No resolvable context | `context.missing` | 403 | audit `context_refused` |
| Context not owned or membership inactive | `context.invalid` | 403 | audit |
| Permission or relationship missing | `authz.denied` | 403 (404 for cross-tenant or unrelated ids) | audit |
| CSRF origin mismatch | `csrf.origin_mismatch` | 403 | — |
| Config file invalid | `config.invalid` | 422 | machine-readable list (B3) |
| Plan stale or wrong release state | `release.stale` / `release.state` | 409 | — |
| Rate limit | `rate_limited` | 429 | `Retry-After` header |
| Quota exceeded (S7) | `quota.exceeded` | 429 | clear message, no degraded answer (I12) |
| PostgreSQL unavailable | `store.unavailable` | 503 | institutional turn refused; personal context continues; alert (CUJ 7) |
| Institutional turns not yet enabled | `institution.turns_disabled` | 503 | until S7 |
| Audit write fails | — | 500 | the whole transaction rolls back (I7) |
| Missing context in a job | `MissingContext` | — | job fails, no retry, audit, alert |

--------------------------------------------------------------------------------

## 6. Testing

CI gets a PostgreSQL 16 service container in `.github/workflows/tests.yml` (F20).
Institutional tests are marked `institution`. Locally they are skipped without a database;
in CI they are required. Live-LLM checks are capped at 4–5 prompts (project testing rule).

### 6.1 Unit
- Config op models, validation error codes, plan diff and hash.
- Permission table and `authorize()` decisions.
- Password hashing parameters, token hashing, TOTP.
- Rate limiter and progressive delay.
- Error envelope mapping.
- Missing-user policy: each of F1–F5 raises in institutional and is unchanged in personal.

### 6.2 Integration (real PostgreSQL)
- Every repository method, with the unit of work and audit in the same transaction.
- Identity flows: A11 item 4.
- Invites: A11 item 5.
- Release flow: B8 items 2–6.
- Content binding resolution: C7 items 3–5.

### 6.3 Contract
- `SessionStoreProtocol` conformance suite, run against SQLite today and against the
  PostgreSQL store in S7. One suite, every implementation.
- `AccessPolicy` conformance: both implementations answer the same calls and refuse each
  other's resources (C6 item 5).
- `Mailer` conformance: `SesMailer` against a stubbed SES client; `RecordingMailer`.
- `ObjectStore` conformance: filesystem and S3 (a local S3-compatible stub).
- API contract: the OpenAPI schema for `/api/inst/*` is snapshotted. The web client types
  are generated from it and checked by `npm run contracts:check`.

### 6.4 Migration
- Empty to head; autogenerate diff empty; each step from a seeded previous head.
- Privileges after every migration: `aven_app` has no `UPDATE` or `DELETE` on `audit_event`
  (and on evidence tables from S7), and no DDL.
- Startup refuses when the schema is not at head.

### 6.5 Isolation and security
- **Catalog test** (I1).
- **Cross-tenant matrix** (A11 item 3). The two-tenant fixture runs every repository method
  and every route.
- **Fail-closed matrix** (A11 item 2). HTTP without a cookie, WebSocket without auth, a job
  without context, a tool call outside a turn, and each F1–F5 point.
- **Data-class tests.** No institutional row reaches personal SQLite: after each
  institutional test, scan the per-user directories and assert no new SQLite writes. No
  institutional role reaches personal data.
- **Import tests.** The personal profile never imports `deeptutor.institution`. No
  request-path `load_grant` exists outside `GrantsAccessPolicy`.
- **CSRF.** A non-GET without a matching `Origin` is refused.
- **Log scan.** No token, reset or invite URL, password, or message text appears in logs
  (A12).

### 6.6 Recovery
- **PostgreSQL outage** (CUJ 7). Stop the database container mid-test. Institutional
  requests return `store.unavailable`. Personal requests still succeed. Nothing is written
  to SQLite.
- **Apply failure.** Inject an error mid-apply: no partial rows (B8 item 4). Resume
  completes failed provisioning items once each (B8 item 5).
- **Job context loss** (CUJ 8). Enqueue with a membership that is ended before the job runs:
  the job refuses.
- **Restore drills** (§7.4). These run in staging, not CI, and are recorded in the ops
  repository.

### 6.7 End-to-end acceptance

A Playwright project `institution` runs against a compose stack (app, PostgreSQL, S3 stub,
`RecordingMailer`).

| CUJ | Slice it becomes runnable | Check |
|---|---|---|
| 1 | S2 | CLI creates the org and invites the owner. Re-run is a no-op. Audit row present. |
| 2 | S4 | Owner claims the invite. Plan, submit, approve in the UI, apply. Programme visible. |
| 3 | S6 | Roster preview, commit and rollback |
| 4, 5 | S7 | Learner studies in both contexts. Store placement asserted. |
| 6 | S8 | Instructor sees only their cohort. A refused cross-cohort request is audited. |
| 7, 8 | S7 | §6.6 |
| 9 | S7 | Departure export written into the personal store |
| 10 | S4 | K-12 fixture in CI |

--------------------------------------------------------------------------------

## 7. Operational readiness

### 7.1 Deployment
- One EC2 instance in `ap-south-1` runs the image built from the repository `Dockerfile`
  (F21): the backend (one worker), the Procrastinate worker in the same container group, and
  the web app.
- Infrastructure is defined as code in the ops repository [P]. The choice of tool belongs to
  the AWS operator (Q-I).
- **Release procedure:**
  1. Build and tag the image.
  2. Run the migration on a restored copy (§7.4).
  3. Run `alembic upgrade head` as `aven_migrate`.
  4. Restart the app.
  5. Check `/api/inst/health`.
- A single worker means a brief restart outage. Deploys happen outside cohort sessions.

### 7.2 Configuration and secrets
- `data/user/settings/deployment.json` holds references only.
- Database credentials, the JWT signing key, the TOTP encryption key and SNS settings come
  from Secrets Manager, injected as process environment by the instance role.
- Nothing is committed (AGENT.md rule).

### 7.3 Observability

Metrics (exported in-process, shipped to CloudWatch):

| Metric | Alert |
|---|---|
| `context_fallback_total` | any value above 0 in institutional |
| `authz_denied_total` by permission | sudden spike (above a baseline set in the load test) |
| `store_unavailable_total` | any |
| `job_failed_total`, queue depth, oldest job age | failed above 0 for `MissingContext`; age above 15 min |
| `mail_bounced_total`, `mail_complained_total` | complaint rate above SES guidance |
| Request latency p95, worker CPU, memory, DB connections, EBS free space | IP-D39 condition 5 thresholds, set from the load test |
| Login failures, rate-limit triggers | brute-force pattern |

Logs:
- Structured JSON with ids and error codes only (IP-D39 condition 3).
- 180-day retention in CloudWatch.
- A log-scan test guards the format (§6.5).

### 7.4 Backup and restore

| Store | Backup | Restore test (G10) |
|---|---|---|
| PostgreSQL | RDS automated backups and PITR; retention set from RPO/RTO (S0) | a point-in-time restore to a new instance, then app smoke tests against it |
| Per-user SQLite | nightly job using SQLite's online backup API to S3 (SSE-KMS); EBS snapshots supplemental only (IP-D39 condition 1) | restore one learner's personal stores to a scratch volume and open them |
| Tenant KB roots | rebuildable from S3 resource versions | rebuild one KB from S3 and run a retrieval check |
| S3 objects | versioning on | restore a deleted object version |
| One learner's institutional data | a filtered export from PostgreSQL by `person_id` and `tenant_id` | export, then verify completeness against the source |

Drills run before go-live and then quarterly. Results go in the ops repository.

### 7.5 Rollback
- **Application.** Redeploy the previous image. Expand-then-contract migrations (§4.2) make
  this safe without touching the database.
- **Configuration.** Roll forward with a new release that restores the previous definitions
  (B4). Rows referenced by evidence are retired, never deleted.
- **Database.** A point-in-time restore is the last resort. It is a declared incident, with
  owner sign-off.

### 7.6 Quotas and load
- Quotas (I12) are enforced from S7. Values come from Q-G after the load estimate.
- Before S7, institutional turns are disabled, so there is no uncapped spend.
- **Load test (S9).** Simulate one weekend cohort: N concurrent learners with Fintech's cohort
  size from C1, a scripted prompt mix, and a stubbed LLM, with 4–5 live prompts at most.
  - Measure latency, CPU, memory, connections and queue depth on the pilot instance size.
  - The result sets the concurrent-turn limit and the alert thresholds.
  - If the single worker cannot hold a cohort, that is a go-live blocker. It is resolved by
    a larger instance, not by adding workers (IP-D37).

### 7.7 Failure handling and incidents

| Failure | Handling |
|---|---|
| RDS down | institutional refused (503), personal continues, alert; RDS recovery per runbook |
| EBS or instance loss | new instance; restore SQLite from the nightly backup; rebuild KBs from S3 |
| SES suspended or bouncing | invites queue as `failed`; dashboard shows "undeliverable"; runbook |
| Stuck job | `deeptutor inst resume` or job retry; `MissingContext` jobs are never retried blindly |
| Suspected data exposure | incident runbook: CERT-In report within 6 hours; DPDP breach process (Q-C) |

Runbooks in the ops repository: deploy, migrate, restore each store, rotate secrets, revoke
an operator, suspend an organisation, incident response, SES events.

### 7.8 Go-live gate (all required)
- **Owners and approvals:**
  - Q-I named.
  - Q-B: an approved LLM route.
  - Q-C pilot items cleared by counsel.
  - Readiness facts `contract_signed`, `llm_routes_approved`, `success_criteria` and
    `roster_source` stated (B5).
- **Mail:** the SES production gate passes (A12).
- **Operations:**
  - All §7.4 restore drills pass.
  - The load test passes at Fintech's cohort size.
- **Tests:** all §6 suites are green, including the two-tenant and fail-closed matrices.

--------------------------------------------------------------------------------

## 8. Non-functional requirements

| Area | Requirement |
|---|---|
| Security | argon2id for institutional passwords. Access token 15 min, refresh 14 days, rotating. Institutional cookies `HttpOnly; Secure; SameSite=Lax` with an Origin check. RDS private. Operator access via SSM, password plus TOTP. Secrets only in Secrets Manager. |
| Privacy | Logs hold ids and codes only. Email bodies hold the recipient's name and the institution's name only. Personal data is unreachable from institutional roles and operators (G2). |
| Isolation | `tenant_id` and composite foreign keys everywhere. The two-tenant matrix runs in CI on every change to `deeptutor/institution`. |
| Integrity | Audit in the same transaction as its action (I7). Evidence and audit are append-only by database privilege (I6). |
| Performance | Context resolution and authorization add at most 25 ms p95 per request on the pilot instance [U target, confirmed in the load test]. Turn latency is otherwise unchanged from personal. |
| Availability | Single instance. The target follows the RPO/RTO set in S0. Deploys outside cohort sessions. |
| Capacity | One weekend cohort at Fintech's size on one worker, proven by the load test (§7.6) |
| Maintainability | One migration history. Repository and service layering enforced by import-linter. Package contract `spec/backend/institution.md` kept current. |
| Compatibility | Personal installs: no new dependency, no import, no behaviour change (I14). The personal test suite is unchanged and green. |
| Compliance | 180-day logs (CERT-In). DPDP machinery before 14 May 2027 (Q-C). Residency verified separately from hosting (IP-D39 condition 6). |

--------------------------------------------------------------------------------

## 9. ADRs to record

Each ADR records a decision already made. None opens a new one. Each is written when its
slice starts, at `spec/egm/institutional_platform/adr/`.

| ADR | Decision | Source | Slice |
|---|---|---|---|
| ADR-001 | PostgreSQL 16, SQLAlchemy 2.0, psycopg 3, Alembic; optional `institution` dependency group | Technical Plan; IP-D34 | S1 |
| ADR-002 | Deployment profiles and personal-side registry seams | IP-D36, IP-D37; I14 | S1 |
| ADR-003 | Fail-closed missing-user policy covering F1–F5 | I2; §1.3 | S1 |
| ADR-004 | `tenant_id`, composite foreign keys, catalog test; RLS deferred | IP-D19, IP-D34 | S1 |
| ADR-005 | Institutional identity: argon2id, rotating refresh, cookie attributes (§1.3 amendment) | IP-D27, IP-D36 | S2 |
| ADR-006 | Operator principal, CLI over SSM, TOTP | IP-D16, IP-D39 | S2 |
| ADR-007 | Mail via SES `ap-south-1`, app-owned templates, suppression | IP-D40 | S2 |
| ADR-008 | Procrastinate, with the SP-1 result and the documented fallback | IP-D22 | S2 |
| ADR-009 | `AccessPolicy` hybrid and the `load_grant` guard | IP-D38 | S3 |
| ADR-010 | Template files and release flow as the future changeset payload | IP-D14, IP-D34; I10 | S4 |
| ADR-011 | S3 object store; KB engine under tenant roots (SP-3 result) | IP-D12, IP-D39 | S5 |
| ADR-012 | Context-routed session store (SP-2 result) | IP-D37; I4 | S7 |
| ADR-013 | Append-only evidence enforced by privileges | IP-D35; I6 | S7 |
| ADR-014 | Single-worker constraint and the multi-worker blocker list (rate limiter, personal stores) | IP-D37, IP-D39 | S9 |

--------------------------------------------------------------------------------

## 10. Not built in this plan

These are restated so that no slice drifts into them:
- Everything IP-D34 defers: broad RLS, the changeset engine and reconciler, custom entity
  types, the operator web console, the onboarding agent.
- Multiple workers.
- Migration of personal identity or personal stores (IP-D36, IP-D37).
- SSO, SCIM, LTI, OneRoster, webhooks, a public API.
- Licensing across organisations (schema allowance only).
- Completion rules, certificates.
- A guardian portal, billing.
- Minors in any form (IP-D07).
