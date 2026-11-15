# Institution route group (`web/app/(institution)/institution`)

## Overview

The web side of the institutional profile (sub-draft F). It is used only when
the backend is an institutional deployment; personal installs never call
`/api/inst/*` and never render the space switcher.

Design: [F — Institution dashboard and UI](../egm/institutional_platform/design/F_dashboard_ui.md).
Backend contract: [spec/backend/institution.md](../backend/institution.md).

## Key files

| File | Role |
| --- | --- |
| `web/lib/auth.ts` | Profile detection: a 404 from `/api/auth/status` carrying the institutional error envelope switches to institutional mode; auth state comes from `/api/inst/me`. |
| `web/shared/api/client.ts` | `setInstitutionalMode`, single-flight cross-tab `refreshInstitutionalSession` (Web Lock, re-probe first), retry once, redirect to `/institution/login`. |
| `web/lib/proxy-policy.ts`, `web/proxy.ts` | `DEEPTUTOR_DEPLOYMENT_PROFILE=institutional` gate: `aven_at`/`aven_rt` let pages load; sign-in pages exempt; `/login`, `/register` redirect. |
| `web/lib/institution-api.ts` | Typed client for `/api/inst/*`; `tutorTurn` reads the tutor's server-sent events; `parseSse`. |
| `web/lib/institution-context.ts` | Context ids per person and Run in memory and `sessionStorage` only; cleared at sign-out and on the auth boundary. |
| `web/components/space-switcher/*` | Personal plus one entry per cohort (learners) or organisation (staff); inactive memberships disabled with a reason. Not part of the persisted sidebar layout. |
| `web/app/(institution)/institution/_shell.tsx` | `useInstitution` guard, permission-shaped header, plain-text `Transcript`, `Table`. |
| `web/app/(institution)/institution/get-started/page.tsx`, `_setup.tsx` | Guided operator/owner setup handoff and programme/cohort terminology using existing dashboard data. No configuration authoring or synthetic readiness state. |
| `web/app/(institution)/institution/studio/*`, `web/lib/institution-studio-api.ts` | Actual owner/admin setup studio: saved drafts, institution/programme/session/cohort forms, rollback preview, submit, explicit approval/application and student roster preview/commit. |
| `_release-review.tsx`, `_configuration-summary.tsx` | Shared human review with real proposed values; terminal `complete` unlocks launch controls, and an active cohort unlocks students. Intermediate `applied` and `degraded` offer refresh/resume. |
| `studio/_launch.tsx` | Post-publication launch declarations, explicit model/quota approval, server-authoritative activation; only active cohorts unlock student enrollment. |
| `web/app/(institution)/institution/**/page.tsx` | Overview, cohort home, cohort tutor, Run (people, evidence, shared), roster import, people, releases, readiness, usage, access requests, break-glass reader, shared reader, privacy, programme. |

## Rules

- The server decides; pages only hide what a role cannot use (I13).
- Successful sign-in replaces the document at the safe `next` destination (default
  `/institution`), so cached signed-out auth state and shared-layout hooks are
  recreated from the new session cookies before the dashboard guard runs.
- Transcripts (tutor, shared, break-glass) render as plain text: no HTML, Markdown or diagrams.
- No institutional text in `localStorage`; the tutor keeps unsent text in memory only.
- Audited reads send `X-AVEN-Request: 1`.
- The institution shell owns vertical scrolling because the global app body does
  not scroll. Desktop navigation and the mobile navigation strip preserve the
  same permission checks; institution-wide People requires staff permissions.
- Shared controls use AVEN theme tokens and the shared Button. Empty readiness
  before the first configuration is explained as waiting, never as launch-ready.
- Readiness inputs retain server fact keys and gate rules; the age-policy select
  submits the supported `adult_only` value only after an explicit choice.
- Every string goes through `t()`; en, zh, de, pl and uk carry translations (German: informal "du", glossary terms).
- Studio drafts are server-owned, tenant/author-scoped and revision checked.
  Editing a form invalidates its preview. Student PII lives in component memory
  and the existing roster service, never browser localStorage or curriculum drafts.
- `config.write` enables the studio; `config.approve` and `config.apply` remain
  explicit separate decisions. The normal owner can perform all three through
  the UI; no CLI/operator identity is fabricated for a web request.
- Cohort launch uses safe tutor status and actual readiness keys. Provider
  approval/completed provisioning are action-owned gates, never editable text.
  Local demo routing has explicit confirmation, editable bounded usage limits
  and visible region/retention/reference-price limitations.
- Learner history loading and streams are scoped by Person/run/node/generation.
  History/share controls cannot retarget an active stream; deltas update their
  own reply identifier and old context completions are ignored.

## Tests

`web/tests/institution-shell.spec.ts` (vitest: switcher rows, SSE parsing, proxy gate,
single-flight refresh); `web/tests/e2e/institution/*.audit.ts` (Playwright project
`institution`, mocked `/api`: personal isolation, cohort tutor with context header,
inert hostile transcript, visibility statement).

`institution-onboarding.audit.ts` covers guided setup, the empty readiness state,
phone navigation and scrolling, and the explicit age-policy save payload. The
[implementation walkthrough](../egm/institutional_platform/IMPLEMENTATION_WALKTHROUGH_2026-11-14.md)
distinguishes the shipped pilot features from the planned onboarding studio.

The launch and learner-safety additions bring the institution browser project
to40 passing cases. Real Azure full-stack evidence and remaining production
conditions are recorded in
[the readiness assessment](../egm/institutional_platform/PRODUCTION_READINESS_2026-11-14.md).
