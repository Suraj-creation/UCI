# Cohort Azure tutor and production-readiness verification

User request: enable the same configured Azure model for cohort tutoring and
prove the complete owner setup, student enrollment, sign-in and tutor UI flow.

## Design

- Cohort calls remain sealed: pinned deployment route, explicit credential
  reference, no personal model resolver, no personal user/tool installation.
- Reuse the existing isolated Azure provider with API version, timeout and
  bounded output metadata. Preserve the current OpenAI-compatible route seam.
- Bind human model approval to a fingerprint of all configured route metadata;
  changing provider/model/version/price/reference invalidates approval.
- Local demo mode is explicit deployment configuration, permitted only for a
  localhost profile. Unknown region and unverified retention are disclosed.
  Cost estimates use documented reference rates, not asserted Azure invoices.
- Owners explicitly approve configured local demo routing and quotas, record
  real readiness declarations, and activate a published cohort. No implicit
  production contract or provider-compliance facts are invented.
- Production activation rejects demo/unverified route metadata. Single API
  worker remains required until quota coordination is shared across processes.
- Keep exact tenant/person/context/run ownership on conversation operations.
  Release admission locks atomically, terminalize disconnects, close providers,
  and persist conservative usage when a billable stream has no final receipt.

## HTTP additions

- `GET /api/inst/studio/tutor`: safe model label, configured/approved/tutor_ready,
  local_demo_supported, can_approve, quotas, missing_requirements and limitations.
- `POST /studio/tutor/approve-demo`: owner/admin `config.apply`, explicit
  `{confirmed:true,quotas:{learner_daily_tokens,org_monthly_cost,concurrent_turns}}`.
  Daily1..1000000, monthly USD0.01..1000 (reference estimate in demo), concurrent1..10.
- `POST /studio/tutor/approve`: same explicit action for fully configured
  deployment routes; reference/demo/unverified metadata is refused.
- `GET /runs/{key}/readiness`: relationship-scoped read returning status,
  missing_facts, tutor_ready, can_activate, mode(local_demo/deployment).
- `POST /runs/{key}/activate`: `config.apply`; published configuration, all
  actual template facts, bound route approval and valid quotas required.

## Work and tests

- [x] Azure adapter unit/provider tests, bounded calls and secret-safe failures.
- [x] Route approval/activation/permission/staleness tests against PostgreSQL.
- [x] Atomic quota, partial failure, usage-sink failure and disconnect regressions.
- [x] Exact-context sharing and cross-person/run/tenant denial regressions.
- [x] Owner launch UI and learner stale-stream isolation browser regressions.
- [x] Real full UI test with synthetic data and real Azure reply in an isolated
  PostgreSQL environment; retain a clearly labelled demo cohort/student for testing
  only if it does not replace existing user-entered institution data.
- [x] Record production gates not proven locally: real email delivery, deployment
  region/retention approvals, Azure billing rates, backup/restore targets/drills,
  load testing, TLS/headers and supported one-process operating limits.

Preserve all existing uncommitted B2B2C work. Never print or return API keys or
invitation tokens in logs. Do not automatically enable public/production routes.
