# Sub-draft A — Tenancy, Identity, Operator

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).

**Binding invariants:** I1, I2, I3, I7, I11, I13, I14.

**Status:** draft for owner review. No code exists.

## A1. Problem this sub-draft solves

Four things are missing in the code today:
1. **Fails open without a user.** It falls back to the local admin user when no request
   user is set (`deeptutor/multi_user/context.py:22-23`).
2. **No identity infrastructure.** Users live in a JSON file with a thread lock
   (`deeptutor/multi_user/identity.py`). There is no email verification, password reset,
   session revocation or rate limiting.
3. **No organisation and no organisation-scoped role.**
4. **No separate operator identity.**

The institutional deployment needs all four, without disturbing personal installs.

## A2. Deployment profile switch

- **Settings file.** `data/user/settings/deployment.json` holds `profile`
  (`personal` | `institutional`), `tenant_key`, `database_settings_ref`,
  `object_storage_ref` and `public_base_url`.
- **Loader.** `deeptutor/institution/profile.py` reads it once at startup and exposes
  `is_institutional()`.
- **`institutional` startup steps:**
  1. Connect to PostgreSQL with the application role.
  2. Verify the schema is at the Alembic head, and refuse to start if not.
  3. Verify the tenant identified by `tenant_key` exists, and refuse if not. The operator
     CLI creates it.
  4. Install the fail-closed context provider (A4).
  5. Mount the institutional routers. Unmount or refuse `/api/auth/users/*` admin
     routes, the grants editor and CSV import.
- **`personal` profile:** none of the above runs, and `deeptutor/institution` is not
  imported (I14). An import-linter contract enforces that `deeptutor.multi_user`,
  `deeptutor.services` and `deeptutor.learning` do not import `deeptutor.institution` at
  module import time. Institutional adapters are registered through a small registry seam
  instead.

## A3. Tenant model

- **Organization** (global row; its id *is* the `tenant_id`): `id` (ULID), `key` (slug,
  unique), `display_name`, `legal_name`, `category`, `country`, `region`, `status`
  (`provisioning|active|suspended|offboarding|closed`), `data_region`, `created_at`.
- **OrgUnit:** `id`, `tenant_id`, `parent_id`, `unit_label`, `name`. The pilot creates one.
- **Repository contract.** Every institutional repository method signature begins with
  `ctx: TenantContext`. `TenantContext` is a frozen dataclass holding `tenant_id` and the
  acting principal. Repositories add `WHERE tenant_id = :ctx.tenant_id` themselves. Callers
  cannot pass raw SQL.
- **Catalog test.** CI inspects the SQLAlchemy metadata. Every table not on the
  global-table allowlist must have:
  - a `tenant_id` column;
  - an index whose first column is `tenant_id`;
  - a foreign key from `tenant_id` to `organization.id`.

  Composite foreign keys `(tenant_id, x_id)` are used between tenant tables, so that a row
  cannot reference another tenant's row (IP-D33 hosted isolation rule, applied here).
- **Two-tenant tests.** The test fixture creates two tenants. Every repository and API test
  in the cross-tenant suite asserts that tenant A's principal receives zero rows of tenant
  B's data, and refusals for writes. This runs even though production has one tenant (I13).
- **Row-level security** is deferred (IP-D34). The schema keeps `tenant_id` on every row,
  so policies can be added later without migration.

## A4. Request, job and WebSocket context

### Objects

- **Principal:** `PersonPrincipal(person_id, session_id)` or
  `OperatorPrincipal(operator_id, cli_session_id)`.
- **ContextRef** (tenant table, immutable once inserted): `id`, `tenant_id`, `person_id`,
  `zone` (`personal|institutional`), `membership_id?`, `run_id?`, `activity_slot_id?`,
  `initiator` (`learner|institution`), `created_at`.
  - A personal ContextRef has `zone=personal` and no membership. Its `tenant_id` is the
    deployment's tenant, used only for bookkeeping. It grants no institutional access.
- **ContextVars** in `deeptutor/institution/context.py`: `current_principal` and
  `current_context`. They follow the `WorkspaceScope` pattern
  (`services/workspace/context.py`): frozen dataclasses that propagate into async tasks and
  `asyncio.to_thread`.

### Resolution

| Entry path | Resolution | Failure |
|---|---|---|
| HTTP request | Cookie access token → Session (not revoked, not expired) → Person (active) → requested context. The requested context comes from the session being used (the session's stored `context_ref_id`). For new sessions, it comes from the switcher's `X-AVEN-Context: <context_ref_id>`, validated to belong to the Person and to reference an active Membership. | 401 or 403; audit row `context_refused` |
| WebSocket | Same, inside `ws_require_auth` before `accept()` (`api/routers/auth.py:541`) | close with policy-violation code |
| Job | Payload carries `principal` and `context_ref_id`. The worker re-loads both and checks the membership is still active, then runs inside `institution_context(...)`. | job fails with `MissingContext`; no retry until fixed |
| Operator CLI | Operator login (A8) installs `OperatorPrincipal`. Commands take an explicit `--tenant` that must match the deployment tenant. | command refused |
| Agent / tool call | Inherits the turn's ContextVars. Tools receive `TenantContext` from the server, never from model arguments. | tool refused |

### Fail closed (I2)

- In the `institutional` profile, the provider installed at startup changes
  `deeptutor.multi_user.context.get_current_user()`. Without a request user, it raises
  `MissingContextError` instead of returning `local_admin_user()`.
- `scope_for_user(..., is_admin=True)` raises for any caller.
- A counter `context_fallback_total` is incremented wherever the personal profile still
  falls back. It is exported in both profiles. In `institutional` it must stay at zero, and
  an alert fires above zero.
- **Implementation seam.** The fallback exists at five places: `context.py:22-23`,
  `context.py:30-32`, `paths.py:102-104`, `paths.py:153-158` and `paths.py:186-189`. All
  five delegate to one registered missing-user policy, so only that policy changes behaviour
  by profile (amended 2026-11-08, see
  [G §1.3](G_detailed_implementation.md#13-contradictions-and-additions-found-while-grounding)).

### Session context rule (I3)

- **Binding.** A chat session row stores `context_ref_id` when it is created. It cannot
  change afterwards.
- **Switching.** Picking a different context in the switcher starts a new session.
- **Store selection.** The store router (E) reads the session's ContextRef to choose a
  personal or institutional store.

## A5. Institutional identity (IP-D36)

### Canonical domain model

The domain model in `deeptutor/institution/identity/models.py` is persistence-free:
- `Person`, `AuthIdentity`, `Session`, `RefreshToken`, `Membership`.
- Protocols `PersonRepository`, `SessionRepository` and so on.

PostgreSQL implementations live in `deeptutor/institution/identity/pg.py`. Institutional
code never imports `deeptutor.multi_user.identity`, and an import-linter contract enforces
this.

### Tables

| Table | Columns | Notes |
|---|---|---|
| `person` (global) | `id`, `primary_email` (normalised lowercase, unique), `email_verified_at`, `display_name`, `status` (`pending|active|disabled`), `created_at` | identity is global within the institutional system |
| `auth_identity` (global) | `id`, `person_id`, `provider` (`password`; later `google`, `entra`), `subject`, `password_hash` (argon2id, nullable for non-password), `created_at`, `last_used_at` | unique `(provider, subject)` |
| `auth_session` | `id`, `tenant_id`, `person_id`, `created_at`, `last_seen_at`, `expires_at`, `revoked_at`, `revoked_reason`, `ip_hash`, `user_agent` | one row per login |
| `refresh_token` | `id`, `session_id`, `token_hash`, `issued_at`, `expires_at`, `used_at`, `replaced_by` | rotated on each use; reuse of a used token revokes the whole session |
| `email_token` | `id`, `person_id`, `purpose` (`verify|reset`), `token_hash`, `expires_at`, `used_at` | single use |
| `membership` | `id`, `tenant_id`, `person_id`, `unit_id?`, `role_key`, `status` (`invited|pending|active|suspended|ended`), `valid_from`, `valid_to`, `age_class`, `external_ids` (jsonb), `created_at` | unique `(tenant_id, person_id, role_key)` |

### Flows

- **Cookie attributes (amended 2026-11-08, see [G §1.3](G_detailed_implementation.md#13-contradictions-and-additions-found-while-grounding)).**
  The personal attributes become `SameSite=None` when cookies are secure
  (`api/routers/auth.py:36-37`). Institutional cookies instead use
  `HttpOnly; Secure; SameSite=Lax`, host-only, with an `Origin` check on non-GET requests.
- **Login:** email plus password → argon2id verify → `auth_session` plus access token
  (15 min, httponly cookie with the attributes above) plus refresh
  token (opaque, 14 days, httponly, path-scoped to the refresh endpoint).
- **Per-request check:** each request checks the session is not revoked, and looks up the
  membership for the context (IP-D27). Removing a membership or revoking a session takes
  effect on the next request.
- **Email verification:** required before any membership becomes `active`. The invite
  claim counts as verification for that address (A7).
- **Password reset:** request by email. The response is identical whether or not the
  account exists. A single-use token expires in 30 minutes. A successful reset revokes all
  sessions.
- **Session revocation:** the user can log out of one session or all. An admin can revoke
  a member's sessions. Suspending a Person revokes all sessions.
- **Rate limiting:** per IP and per account, for login, reset request, verification resend
  and invite claim. The pilot keeps the limiter in process memory, which is acceptable
  because the pilot runs one worker (IP-D37). It must move to PostgreSQL before a second
  worker is added, and this is recorded as a multi-worker blocker.
- **Lockout:** progressive delay after failed logins per account. No permanent lockout,
  which would allow denial of service.

### Legacy migration path (documented, not executed in the pilot)

Convergence triggers come from IP-D36: account linking, shared identity across deployments,
or shared hosting. The steps:
1. Import `users.json` rows into `person` and `auth_identity`, keeping bcrypt hashes with
   `provider=password` and `hash_scheme=bcrypt`.
2. Rehash to argon2id on the next successful login.
3. Map guardians and learner profiles to their new homes.
4. Invalidate legacy JWTs.

Rollback means restoring `users.json` from backup and pointing the profile back.

## A6. Memberships, roles and authorization

- **Role keys:** `owner`, `admin`, `advisor`, `instructor`, `learner`. `guest_instructor`
  is reserved. Display labels come from template data, e.g. "Programme lead" maps to
  `advisor`.
- **Permissions:** a static table in code, `deeptutor/institution/authz/permissions.py`.
  It maps role keys to permission strings such as `config.approve`, `people.invite`,
  `evidence.read.run`, `conversation.read.shared` and `audit.read`. Tenant overrides are
  deferred.
- **`assignment` table:** `id`, `tenant_id`, `membership_id`, `relation`
  (`instructs|coordinates|mentors`), `target_type` (`run|unit|definition`), `target_id`,
  `valid_from`, `valid_to`.
- **Decision function:** `authorize(principal, permission, resource, ctx) -> Decision` in
  `deeptutor/institution/authz/__init__.py`. It is the only decision function. It checks:
  1. The principal type.
  2. An active membership in `ctx.tenant_id`.
  3. That the role grants the permission.
  4. The relationship, where the permission is relationship-scoped. For example,
     `evidence.read.run` requires an active `instructs` assignment to that Run.

  Every refusal of a cross-tenant or relationship-scoped request writes an audit row.
- **Hard limits:**
  - Operators never pass `authorize` for `conversation.*`, `personal.*` or learner-level
    evidence.
  - No role has a permission that reads personal data (I5, I11).

## A7. Invitation primitive

Roster import is sub-draft D. A uses the invite primitive for the first owner (CUJ 1) and
for single invites.

- **`invite` table:** `id`, `tenant_id`, `email` (normalised), `role_key`, `membership_id`,
  `token_hash`, `expires_at` (7 days), `sent_at`, `claimed_at`, `revoked_at`,
  `invited_by` (principal ref).
- **Role ceiling:** an invite may not grant `owner` or `admin`, except an `owner` invite
  created by an operator.
- **Claim:**
  - The link proves inbox control and marks `email_verified_at`.
  - If no Person exists for the email: the claimer sets a password, the Person is created
    `active`, and the membership becomes `active`.
  - If a Person exists: the claimer must log in first, with an email-verified account
    matching the invite email. Then the membership activates.
  - A membership is never attached to an unverified account.
- **Re-invite** revokes older tokens for the same membership. **Revoke** ends a pending
  membership.

## A8. Operator access

- **`operator_principal` (global):** `id`, `email`, `display_name`, `password_hash`
  (argon2id), `totp_secret` (encrypted with the deployment key), `status`, `created_at`.
- **CLI-only access:** operators act only through `deeptutor inst ...` on the deployment
  host. Host access goes through IAM-gated AWS SSM Session Manager sessions, one IAM
  identity per operator, with no open SSH (IP-D39 condition 4).
- **CLI login:** `deeptutor inst login` checks password plus TOTP and keeps a short-lived
  token in the CLI process environment. It is not persisted to disk. Every command writes
  an audit row with `actor_type=operator`.
- **Allowed operator commands:**
  - organisation create/suspend;
  - owner invite;
  - template and config plan, submit, apply and resume (B);
  - provisioning status;
  - health and metadata reports (counts, errors).
- **Refused operator commands:** anything that reads conversations, personal data or
  learner-level evidence (I11). Data access for support needs an owner-created
  `access_grant` (IP-D16). The grant table exists in the pilot, and its use is a documented
  manual procedure.
- **Bootstrap:** the first operator is created with `deeptutor inst operator create` run
  as the migration role on the host. This is the only path that does not require an
  existing operator.

## A9. Audit

- **`audit_event` table:** `id` (ULID), `tenant_id`, `at`, `actor_type`
  (`person|operator|system|agent`), `actor_id`, `on_behalf_of?`, `action`, `target_type`,
  `target_id`, `context_ref_id?`, `reason?`, `detail` (jsonb, no secrets, no conversation
  text).
- **Write path:** written through `AuditRepository.record(ctx, ...)` inside the caller's
  transaction (I7).
- **Privileges:** the application role has `INSERT` and `SELECT` only.
- **Retention and shipping:**
  - The audit table keeps a 180-day minimum.
  - Operational logs go to CloudWatch Logs in `ap-south-1` with 180-day retention (CERT-In;
    IP-D39). Logs carry ids and error codes only, never transcripts, prompts or personal
    memory.
- **Personal profile:** the existing JSONL audit (`multi_user/audit.py`) is unchanged.

## A10. Database roles

The database is Amazon RDS for PostgreSQL in private subnets. Only the app instance's
security group can reach it, and credentials come from AWS Secrets Manager (IP-D39).

| Role | Privileges |
|---|---|
| `aven_migrate` (owner) | DDL; used only by Alembic and operator bootstrap |
| `aven_app` | DML on tenant tables; no DDL; `INSERT`+`SELECT` only on `audit_event` and evidence tables; never `BYPASSRLS` |
| `aven_readonly` | `SELECT` on operational metadata views, for monitoring |

## A12. Mail (IP-D40, owner decision TP-3)

- **Provider.** Amazon SES in `ap-south-1`, sending from an AVEN-owned domain.
  - From name: "<Organization display name> on AVEN", e.g. "Fintech School on AVEN".
  - From address: `no-reply@notify.<aven-owned-domain>`.
  - Reply-To: the institution's support address, set only after the institution confirms
    and authorizes it. Stored as an organisation setting.
- **Interface.** `Mailer` protocol in `deeptutor/institution/mail/__init__.py`. `SesMailer`
  is the pilot implementation, and `RecordingMailer` serves tests. Mail is sent from a job
  (Procrastinate), never inline in a request.
- **One recipient per message.** `outbound_email` table: `id`, `tenant_id`, `purpose`
  (`invite|verify|reset`), `recipient_email`, `related_type`, `related_id` (invite or
  `email_token` id), `ses_message_id`, `status` (`queued|sent|delivered|bounced|complained|failed`),
  `template_id`, `template_version`, `created_at`, `updated_at`. The SES message id is
  mapped to the invite or verification record.
- **Events.** SES event notifications go to an SNS topic in `ap-south-1` (it must be the
  same region as SES), then to an authenticated app endpoint or queue. The endpoint
  verifies the SNS message signature, then updates `outbound_email`.
- **Suppression.** `email_suppression` table: `email` (normalised), `reason`
  (`hard_bounce|complaint|manual`), `at`. Hard bounces and complaints add the address. Sends
  to a suppressed address are refused, and the related invite shows "undeliverable" in the
  dashboard. Repeat invitations to suppressed addresses are blocked.
- **Templates.** Invite, verification and password-reset templates are versioned in the
  repo at `deeptutor/institution/mail/templates/`. They are rendered by the app, and SES
  receives the final body. No provider-specific template format is used.
- **Security:**
  - Tokens are single-use and expiring (A5, A7).
  - Raw tokens and full reset or invite URLs are never logged.
  - Email bodies contain no learner data beyond the recipient's own name and the
    institution name.
- **Production gate.** Before pilot invitations are sent:
  - the AVEN sending domain is verified;
  - DKIM, SPF and DMARC are configured;
  - SES production access is granted;
  - delivery is tested to Gmail, Outlook and commonly used Indian providers.
- **Residency.** Using the Mumbai SES endpoint is not proof that all email processing or
  delivery stays in India. AWS terms and sub-processors go to counsel (Q-C).

## A11. Tests that define "done" for A

1. **Profile isolation.** Personal-profile test suite passes unchanged. The import of
   `deeptutor.institution` is absent in the personal profile.
2. **Fail-closed coverage.** In the institutional profile, a request without a cookie, a
   WebSocket without auth, a job without context, and a tool call outside a turn are each
   refused. `context_fallback_total` stays at 0.
3. **Cross-tenant matrix.** Two tenants. For every repository method and institutional
   endpoint, tenant A gets zero B rows and B writes are refused. The catalog test passes.
4. **Identity behaviour:**
   - login, refresh rotation, and refresh-reuse revocation;
   - reset revokes all sessions;
   - rate limits trigger;
   - the reset response is the same for unknown accounts.
5. **Invite security:**
   - claim with a different verified email fails;
   - a pre-registered unverified account cannot capture a membership;
   - expired, revoked and reused tokens fail.
6. **Authorization:**
   - an instructor cannot read an unassigned Run's evidence;
   - an operator cannot read conversations;
   - every refusal is audited.
7. **Audit and privileges:**
   - an audit insert failure rolls back the action;
   - `aven_app` cannot `UPDATE` or `DELETE` audit rows.
8. **Mail:**
   - one recipient per message;
   - a bounce event maps to the right invite and suppresses the address;
   - a send to a suppressed address is refused;
   - an SNS message with a bad signature is rejected;
   - no token or full link appears in logs (log-scan test).
