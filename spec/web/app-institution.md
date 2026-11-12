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
| `web/app/(institution)/institution/**/page.tsx` | Overview, cohort home, cohort tutor, Run (people, evidence, shared), roster import, people, releases, readiness, usage, access requests, break-glass reader, shared reader, privacy, programme. |

## Rules

- The server decides; pages only hide what a role cannot use (I13).
- Transcripts (tutor, shared, break-glass) render as plain text: no HTML, Markdown or diagrams.
- No institutional text in `localStorage`; the tutor keeps unsent text in memory only.
- Audited reads send `X-AVEN-Request: 1`.
- Every string goes through `t()`; en, zh, de, pl and uk carry translations (German: informal "du", glossary terms).

## Tests

`web/tests/institution-shell.spec.ts` (vitest: switcher rows, SSE parsing, proxy gate,
single-flight refresh); `web/tests/e2e/institution/*.audit.ts` (Playwright project
`institution`, mocked `/api`: personal isolation, cohort tutor with context header,
inert hostile transcript, visibility statement).
