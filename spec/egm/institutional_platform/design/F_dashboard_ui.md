# Sub-draft F — Institution Dashboard and UI

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).
Slice: **S8** ([G §4.1](G_detailed_implementation.md#41-slices-and-dependencies)).

**Binding invariants:** I2, I3, I5, I8, I13, I14, I15.
**Decisions implemented:**
- IP-D10: visibility statement, learner shares, learner-visible break-glass, submissions
  visible to instructors. Safety-flag excerpts are deferred (E8).
- IP-D38: the server decides the permitted set; the UI only selects.

**Goals and journeys:** G1, G3; CUJ 2–6 end to end in a browser.
**Prerequisites:** S6 (D) and S7 (E). Until S7 lifts the WebSocket gate, the cohort tutor
receives `institution.turns_disabled` (E6, E11).

**Status:** revision 2, 2026-11-12, after the fresh review
([goldfish_review_F.md](../goldfish_review_F.md), 28 findings, resolved in §F17). Awaiting
owner approval. No S8 code exists.

Evidence markers: **[V]** verified in the repository on 2026-11-12 with `path:line`;
**[P]** proposed; **[U]** unverified.

--------------------------------------------------------------------------------

## F1. Problem this sub-draft solves

The web app has five institutional pages: `login`, `invite`, `verify`, `reset` and
`releases/[id]` (`web/app/(institution)/institution/` [V]). There is no Institution entry,
no dashboard, no cohort or evidence view, and no way to study in a cohort.

The shell also cannot hold an institutional session, though the backend already serves the
Person:
- **Auth state.** Personal HTTP routes and `/ws` accept the institutional `aven_at` cookie
  and run as the Person (`deeptutor/api/institution_deps.py:129-158` [V]). But the shell
  learns its auth state only from `GET /api/auth/status`, which the profile refuses with
  404 (`deeptutor/api/institution_setup.py:22` [V]). `fetchAuthStatus` maps any non-OK
  response to `null`, giving `statusAvailable: false` (`web/lib/auth.ts:83-96` [V]).
- **What breaks with `statusAvailable: false`:**
  - the notes tab, watching, partner continuity and KB edit are disabled;
  - the failed-submission recovery principal is unset;
  - nothing redirects an expired session.
- **Expired access token.** It lives 15 minutes (A5), and nothing refreshes it. Refresh
  tokens rotate, and **reusing a spent one revokes the session**
  (`deeptutor/institution/identity/__init__.py:127-139` [V]). Naive parallel refreshes would
  sign the user out.
- **Proxy gate.** When `DEEPTUTOR_AUTH_ENABLED` is set, the Next.js proxy gates pages on the
  personal `dt_token` cookie and redirects to `/login` (`web/proxy.ts:28-30,82-89` [V]).
  `/institution/*` is not exempt.
- **Personal-auth pages.** `/login`, `/register`, `/handoff`, `/session-handoff`,
  `/profile`, the avatar, and the learner-profile, guardian and memory settings sections all
  call `/api/auth/*` or `/api/multi-user/*`, which 404 in this profile.

## F2. Principles

- **The server decides; the UI selects.** Every view calls an authorized `/api/inst/*`
  route. Hidden actions still refuse on the server (I13, IP-D38).
- **Two spaces, not one chat in two modes.**
  - The existing app (chat, notebooks, partners, KBs) is the learner's **personal space**,
    unchanged.
  - Institutional study happens in a dedicated **cohort tutor** inside `/institution`
    (F6). The generic chat UI never runs in institutional context. It calls about fifteen
    personal session routes, plus notebooks, quiz-judge, pickers and attachment stores
    (review B2). Each of those would be a leak path or a broken path.
- **One shell, two profiles.** The personal profile renders and behaves exactly as today
  (I14 on the web).
- **No personal data on institution screens** (G2). **No transcript text on the dashboard**
  (G3).

## F3. Profile, authentication and session lifetime

### Detection (`web/lib/auth.ts`)

- `fetchAuthStatus` keeps calling `GET /api/auth/status`.
- A 404 **with the institutional error envelope** (`{"error": {"code": "not_found"}}`, A §5.8
  envelope) sets the profile to institutional. The adapter then calls `GET /api/inst/me`.
- Any other failure stays `statusAvailable: false`, as today. A personal backend that is
  wired correctly always mounts `/api/auth/status` (`deeptutor/api/main.py:641` [V]), so
  personal installs make no extra call. A misconfigured base URL costs at most one failed
  probe.

### Adapter

The institutional adapter fills the existing `AuthStatusState`:
- `enabled: true`, `authenticated`, `userId` = person id, `isAdmin: false`;
- `institution: {memberships, contexts, permissions}` (F10).

It also performs the shell's side effects that today happen only for personal auth:
- `setRuntimeAuthEnabled(true)`;
- `updateRecoveryPrincipal(person id)`;
- sets the login target to `/institution/login`.

### Refresh (single-flight, cross-tab), in `web/shared/api/client.ts`

In the institutional profile, `apiFetch` handles every 401 with `auth.required` (personal
and `/api/inst` routes alike) as follows:
1. Acquire the Web Lock `aven-refresh`, with a `BroadcastChannel` fallback.
2. **Retry the original request first.** Another tab may already have refreshed, and the
   cookies are shared.
3. Only if it still returns 401, call `POST /api/inst/auth/refresh` once, then retry.
4. Release the lock.
5. If the response is `auth.session_revoked`, or the refresh fails, redirect to
   `/institution/login`.

A refresh token is therefore never presented twice, so no server change is needed. The
WebSocket refreshes the same way before reconnecting after a 4401 close (E6).

### Proxy gate (`web/proxy.ts`, `web/lib/proxy-policy.ts`)

- A web-side setting `DEEPTUTOR_DEPLOYMENT_PROFILE=institutional`, set with the deployment,
  switches the gate to institutional mode:
  - a page passes when `aven_at` or `aven_rt` is present;
  - otherwise it redirects to `/institution/login`;
  - `/institution/{login,invite,verify,reset}` are exempt;
  - `/login` and `/register` redirect to `/institution/login`.
- Personal mode is unchanged.

### Personal-auth surfaces in the institutional profile

| Surface | Disposition |
|---|---|
| `/login`, `/register` | redirect to `/institution/login` |
| `/handoff`, `/session-handoff` | hidden; their routes 404 by design |
| `/profile`, avatar | read name and email from `/api/inst/me`; profile editing hidden in the pilot |
| learner-profile, guardian and memory-admin settings sections | hidden (the personal memory page itself stays: it is the learner's own space) |
| user admin, grants editor, CSV import | hidden (refused server-side, A2) |

### Sign-out

`POST /api/inst/auth/logout` runs, then the existing auth-boundary broadcast
(`web/lib/auth.ts:52-68` [V]) clears every institutional key from `sessionStorage` in all
tabs.

## F4. Spaces and the switcher

- **Placement.** At the top of the sidebar, in the institutional profile only. It is a
  **space** switcher.
  - "Personal" opens the existing app.
  - Each cohort or organisation entry opens the institution space: learners go to
    `/institution/learn/[run]`, staff to `/institution`.
- **Data.** Options come from `/api/inst/me` `contexts[]` (extended, F10). Inactive
  entries are shown disabled with their reason:
  - `pending`: "Accept your invitation";
  - `suspended`: "Access paused by <org>";
  - `ended`: shown for 30 days, "Access ended".
- **Context id.**
  - Inside the institution space, the selected `context_ref_id` comes from
    `POST /api/inst/contexts` with `{membership_id, run_key}` (F10).
  - It is held in memory and `sessionStorage`, keyed by person and run.
  - It is cleared at sign-out and on the boundary broadcast.
- **Header use.** Only the cohort tutor and conversation routes send `X-AVEN-Context`
  (E5). Other `/api/inst` routes authorize by membership and do not read it.
- **Isolation of the personal space.** The personal space never sends an institutional
  context. The workspace switcher (`web/lib/workspace-scope.ts` [V]) stays personal-only,
  and the two never combine.
- **Revocation.** A 403 `context.invalid`, or a WebSocket close 4403, drops the id and shows
  "You no longer have access to <cohort>", with links to the Personal space.

## F5. Information architecture

All routes live under `web/app/(institution)/institution/`.

| Route | Who (permission) | Content | Data |
|---|---|---|---|
| `/institution` | `dashboard.read` | overview (F7) | `GET /dashboard` |
| `/institution/learn/[run]` | learner (enrolled) | cohort home: released sessions with schedule and external links; "My progress" | `GET /runs/{key}`, `GET /runs/{key}/nodes` [V]; `GET /me/evidence`, `GET /me/submissions` (E7) |
| `/institution/learn/[run]/sessions/[node]` | learner; instructor (preview) | **cohort tutor** (F6) beside the session's materials and submission slots | `GET /runs/{key}/nodes/{node}/materials` (F10); E5, E7 routes |
| `/institution/programmes/[key]` | `programme.detail.read` | version, node tree, slots, bindings with processing status | `GET /programmes/{key}` |
| `/institution/runs/[key]` | `run.summary.read` | tabs: Schedule, People (D6), Evidence (F9), Submissions (instructor), Shared conversations (instructor) | `GET /runs/{key}/summary`; D6; E7; E8 |
| `/institution/runs/[key]/import` | `people.import` | roster flow (F8) | D6 |
| `/institution/people` | `people.read` | list; invite, resend, revoke, enroll, withdraw, transfer, end, assign, per the actor's D8 permissions | D6, A7 |
| `/institution/releases`, `/institution/releases/[id]` | `config.read`; approve: `config.approve` | list; existing approval view [V] | [V] |
| `/institution/readiness` | `config.read`; state: `config.approve` | facts per gate, with who stated each and when | `GET /facts` (F10), `POST /facts` [V] |
| `/institution/usage` | `usage.read` | month totals against caps | `GET /usage` (E12) |
| `/institution/access-requests` | `conversation.break_glass.request` | list, request, approve or deny (with the single-admin state), revoke | E8 |
| `/institution/break-glass/[id]` | the requester | read-only transcripts within the approved scope and time | E8 |
| `/institution/shared/[shareId]` | instructor | read-only shared transcript up to its watermark | E8 |
| `/institution/privacy` | anyone with a membership | the visibility statement (F11), memory toggle, break-glass history | `GET /visibility`, `GET /me/break-glass` (E8), E10 route |

**Deferred out of S8** (no CUJ needs them; review m6): the audit viewer and
"active learners" analytics. `audit.read` stays an API permission without a screen.

## F6. Cohort tutor

The only institutional chat surface. It reuses the turn transport and the message
rendering, and nothing else from the personal chat feature.

- **Transport.**
  - One `/ws` socket per open cohort tutor, built by a single helper that appends
    `context_ref_id`.
  - Closed when the user leaves the tutor or switches space. Resume cursors are discarded.
  - Handles close 4401 (refresh, then reconnect), 4403 (revoked, F4) and error frames
    (F12).
- **History.** Session list and history come from `/api/inst/conversations*` (E5). The
  personal session routes are never called.
- **Node.** Each turn carries the page's `node_key`, which C5 validates (E4).
- **Composer.** Text only. These are absent, not merely hidden:
  - attachments;
  - notebook save, question notebook, quiz judge;
  - KB, partner, persona, skill and model pickers;
  - explorations and branch UI beyond regenerate;
  - failed-submission recovery to `localStorage`.

  Unsent text is kept in memory only (review M6).
- **Rendering.** Messages render with `allowHtml=false` and with no Mermaid, visualization
  or interactive-lesson blocks. Tool and event payloads render as plain text. The same
  renderer mode is used for shared and break-glass transcripts (review M7).
- **Share.** "Share with my instructors" calls E8 and states the snapshot rule: "Instructors
  will see this conversation up to now".
- **Submission slots.** Each lab or case slot shows "Submit for feedback". It is enabled
  only when `policy.submissions != disabled`; otherwise it reads "Your institution has not
  enabled submissions". The slot shows:
  - the submission status (`pending`, `feedback ready`);
  - the advisory band and feedback text, marked "AI feedback — advisory";
  - any instructor judgement.
- **Materials panel.** Bound resources for the node (F10): titles, kinds and links.
  Documents open through an authorized download route.
- **Module boundary.** The tutor lives in `web/features/institution-tutor/`. A
  dependency-cruiser rule allows it to import only the turn transport, the safe renderer,
  `lib/institution-api.ts` and UI primitives. A Vitest guard fails if any non-`/api/inst`
  URL is fetched while the tutor is mounted.
- **Instructors** can open the tutor in preview. Submission slots are read-only for them.

## F7. Overview dashboard

`GET /api/inst/dashboard` returns the **union of sections** across the caller's active
memberships. The service shapes it; the UI does not compute access.

| Section | owner/admin | advisor | instructor | Source |
|---|---|---|---|---|
| Readiness: missing `apply` and `go_live` facts | ✓ | ✓ | — | `readiness_fact`, `go_live_missing()` (ledger S4 [V]) |
| Releases pending approval; degraded provisioning items, with item, error code and resume hint | ✓ | ✓ (read) | — | `release`, `provisioning_item` |
| Programmes and their current published version | ✓ | ✓ | — | `list_programmes` [V] |
| Runs: status, dates, learners enrolled, invited, claimed, undeliverable | ✓ | ✓ | assigned Runs | D tables |
| Per Run: submissions this week, feedback pending, evidence records this week | ✓ | ✓ | assigned Runs | E7 counts |
| Usage this month against caps | ✓ | — | — | E12 |
| Break-glass requests awaiting a decision, including "cannot be approved: single admin" | ✓ | — | — | E8 |

Counts only. Names appear one click down, behind their own authorized routes.

## F8. Roster import screens (CUJ 3)

1. **Upload.** Pick a CSV and a default Run. The page states that every learner row needs
   the adult confirmation column (D4), and names the mapped column.
2. **Preview.**
   - Summary chips: `invite`, `already_invited`, `add_to_run`, `no_change`, `reject`.
   - A row table with line, email, name, role, Run, outcome, reasons and warnings
     (`also_active_in`). It can be filtered to rejects.
   - Ignored columns are listed.
   - The commit button states the real count: "Invite 23 people, add 4 to this cohort".
3. **Commit.** Success shows "Roll back until <time>". Errors:
   - `roster.stale`: "Something changed since your preview. Upload the file again."
   - `roster.expired`: "This preview expired."
   - `roster.state`: the current status is shown.
   - `readiness.missing`: links to Readiness.
4. **Rollback.** The confirmation renders `GET /roster-imports/{id}/rollback-plan` (D6):
   what will be undone, and what is kept with reasons (`kept_claimed`, `kept_used`,
   `kept_dependent`).

## F9. Evidence and submission views (CUJ 6)

| View | Rows × columns | Cell | Who |
|---|---|---|---|
| Run by session | learners × released sessions | latest band per slot (advisory marked), feedback pending | assigned instructor; owner, admin and advisor if policy allows learner level, otherwise per-session aggregates |
| Run by outcome | learners × outcomes (via `node_alignment`) | aggregated bands | same |
| Learner detail | one learner's records and submissions | band, criteria, advisory flag, route and evaluation version, submission text, judgements | same, plus `submission.read.run` for the text |
| My progress | own records and submissions | same | learner |

- **Judgements.** Instructors confirm or override an advisory record (E7, IP-D24). The UI
  shows the superseding chain; nothing is edited.
- **CSV export** is a link with the `X-AVEN-Request` header, sent through fetch then
  download (E7).
- **Refusals.** Another Run's evidence returns 404. The page shows "not available", and the
  server audits the refusal (CUJ 6).

## F10. Read-model routes (F's own API) and permissions

| Method and path | Permission | Returns |
|---|---|---|
| `GET /api/inst/me` (extended) | own | adds `contexts[]` = `{membership_id, role_key, status, org_display_name, run_key?, run_label?}` for active, pending, suspended and recently ended memberships, plus `permissions[]` per membership (effective, for UI shaping only) |
| `POST /api/inst/contexts` (extended) | own | also accepts `run_key`; `run_id` is kept for compatibility (amends G §5.4) |
| `GET /api/inst/dashboard` | `dashboard.read` | F7 |
| `GET /api/inst/programmes/{key}` | `programme.detail.read` | version, nodes, slots, bindings with processing status |
| `GET /api/inst/runs/{key}/summary` | `run.summary.read` | Run header counts |
| `GET /api/inst/runs/{key}/nodes/{node}/materials` | `content.read` (learner: enrolled and released; instructor: assigned) | bound resources: key, title, kind, purpose, `external_link` or a download route; never object keys |
| `GET /api/inst/resources/{version_id}/content` | `content.read` for a binding active in a Run the caller may read | streams the object (S5 `ObjectStore`); `Content-Disposition: attachment` |
| `GET /api/inst/facts` | `config.read` | declared facts, gate, value, `stated_by`, `stated_at` |

New permissions (amend G §5.6):

| Permission | owner | admin | advisor | instructor | learner |
|---|---|---|---|---|---|
| `dashboard.read` | ✓ | ✓ | ✓ | ✓ (assigned Runs) | — |
| `run.summary.read` | ✓ | ✓ | ✓ | ✓ (assigned Runs) | — |
| `programme.detail.read` | ✓ | ✓ | ✓ | — | — |

`/api/inst/session`, from revision 1, is dropped: detection uses the 404 envelope (F3).
`/api/inst/export-keys` is E's.

## F11. Visibility statement (CUJ 4)

Rendered from `GET /api/inst/visibility` (E8) **per audience**, never hand-written per
customer (I9). With the default policy, a Fintech learner sees:

> **Who can see what in Fintech School**
> - **Your instructors** for this cohort can see the work you submit for feedback, the
>   feedback (AI feedback is marked advisory), and their own judgements of it.
> - **Programme staff** see totals for the cohort, not your individual results.
> - **Nobody** at Fintech School can read your tutor conversations, unless you share one
>   with your instructors. Sharing shows a conversation up to the moment you share it.
> - In an exceptional case, two different administrators can approve temporary access to
>   your conversations in this cohort. You will be told by email and on this page, with the
>   reason and the end date.
> - **Your personal space** (personal chats, notes, memory, knowledge bases) is never
>   visible to Fintech School.
>
> **Personal memory: off.** If you turn it on, the tutor here can read your personal memory
> while answering. It is not copied, but the tutor's answers here may reflect it, and those
> answers are part of this cohort's conversation.

Sentences change with the policy: for example, when `evidence_learner_level` includes
advisors, "Programme staff can see your individual results". The text is in locale files
and goes to counsel (Q-C) before go-live.

## F12. States

| Code or condition | Where | Message (key) | Action |
|---|---|---|---|
| `institution.turns_disabled` | tutor | "The tutor is not available yet in <org>." | none |
| `quota.exceeded` | tutor, submit | "You've reached today's tutor limit. It resets at <time>." / "<org>'s monthly limit is reached." | none |
| `quota.unconfigured`, `llm.route_unapproved` | tutor | "The tutor is not configured yet. Your institution has been told." | none; staff dashboard shows readiness |
| `store.unavailable` (503) | anywhere | full-page "AVEN is temporarily unavailable." | retry |
| `capability.unavailable` | tutor | "That isn't available in the cohort tutor." | — |
| membership `pending` / `suspended` / `ended` | switcher, deep links | F4 reasons | link to invite email help / Personal |
| enrollment `pending` | cohort home | "Accept your invitation to start." | — |
| Run planned, no released session | cohort home | "Your first session opens on <date>." | — |
| no memberships | `/institution` | "You are not part of an institution here." | Personal |
| unverified email | login | existing verify flow [V] | resend |
| invite expired or undeliverable | People | badge plus Resend | D6 resend |
| provisioning degraded | dashboard | item, error code, "operator resume needed" | none in UI (operator CLI) |
| aggregates-only policy | evidence learner detail | "Your institution shares totals only with your role." | — |
| submissions disabled | slots | F6 text | — |

## F13. Navigation entry

- **Entry.** One `PRIMARY_NAV` entry, "Institution", with a building icon. It goes to
  `/institution`, or to `/institution/learn/[run]` for a learner with exactly one active
  cohort. It is shown only in the institutional profile, with at least one membership. This
  supersedes G §3's "admin-level role".
- **`profiles` field.** `NavEntry` gains an optional `profiles` field (absent = both
  profiles). **The persisted order, reset and "More" lists derive from `PRIMARY_NAV_HREFS`
  and `MODULE_NAV_HREFS`** (`SidebarNav.tsx:61,514`; `nav-entries.ts:94` [V]), so those
  derivations filter by profile too. The `sidebar-defaults` test asserts no `/institution`
  href in a personal layout.
- **Mobile.** The space switcher sits in the mobile drawer header. The evidence matrix
  scrolls horizontally with a sticky learner column. The tutor's materials panel collapses
  above the conversation.

## F14. Internationalisation and accessibility

- **Strings.** All strings use the existing single `app` namespace, keyed by English
  literals (`web/i18n/init.ts:23-26` [V]). This includes S4's 27 literals.
- **Locales.**
  - `en`, `zh`, `de` and `pl` are strict in `i18n:audit`, so S8 ships translations for
    them.
  - `fr` and `uk` have coverage floors (`web/scripts/i18n_audit.mjs:94-147` [V]) and get
    translations as available.
  - The privacy statement (F11) in every language goes to counsel review (Q-C).
- **Accessibility target: WCAG 2.2 AA.**
  - Keyboard access to the switcher and all table actions.
  - Table captions and headers.
  - Status by text, not just colour.
  - Focus moves to the result after preview, commit and submit.
  - An axe scan with `@axe-core/playwright` (a new dev dependency) runs in every
    institution journey.

## F15. Web security rules

- **No secrets or identifiers in URLs.** No token, invite link or email appears in a URL.
  Context ids appear only as the `/ws` query parameter: opaque, person-bound, re-validated
  on upgrade, and refused on other socket paths (E6).
- **Fragment tokens** stay in POST bodies (S4 [V]).
- **Browser storage.** No institutional text is kept in `localStorage`. `sessionStorage`
  holds context ids only, and is cleared at sign-out.
- **Transcripts** use the safe renderer mode (F6). A strict CSP is set on `/institution/*`:
  `default-src 'self'`, no inline script, `frame-ancestors 'none'`. A hostile-transcript
  fixture test covers it.
- **Audited GETs** (`evidence.csv`, transcript reads) send `X-AVEN-Request: 1`. The server
  requires it (E7), so a cross-site navigation cannot cause an audited read.
- **No institutional data** in browser analytics or error reports (route names and codes
  only).

## F16. Files and tests

### Files (S8)

| Path | Change |
|---|---|
| `deeptutor/api/routers/institution_dashboard.py` (new), `deeptutor/institution/dashboard.py` (new) | F10 routes and read models |
| `deeptutor/api/routers/institution_auth.py` | `/me` extension; `/contexts` `run_key` |
| `deeptutor/institution/authz/permissions.py` | F10 permissions |
| `deeptutor/api/contracts/export.py` | export an institutional OpenAPI schema to a separate file; generate its web types |
| `deeptutor/institution/mail/` | `FileMailer`: writes messages to a directory; localhost or tests only, enforced like `RecordingMailer` (ledger S2 [V]), so Playwright can read invite links |
| `web/lib/auth.ts`, `web/hooks/useAuthStatus.ts`, `web/shared/api/client.ts` | F3 |
| `web/proxy.ts`, `web/lib/proxy-policy.ts` | F3 proxy mode |
| `web/lib/institution-api.ts`, `web/lib/institution-context.ts` (new) | client, context ids |
| `web/components/space-switcher/*` (new) | F4 |
| `web/components/sidebar/{nav-entries.ts,SidebarNav.tsx}` and the sidebar-layout consumers | F13 |
| `web/features/institution-tutor/*` (new), `web/.dependency-cruiser.cjs` | F6 and its import boundary |
| `web/app/(institution)/institution/**` | F5 pages |
| personal-auth surfaces listed in F3 | hidden or redirected in the institutional profile |
| `web/locales/*/app.json` | F14 |
| `web/playwright.config.ts`, `web/package.json`, `web/scripts/e2e-institution-stack.mjs` (new) | `institution` project; `ui-audit` gets `testIgnore` for institution files; axe dependency; stack script (app, PostgreSQL, filesystem object store, `FileMailer`, stubbed LLM route) |
| `web/tests/e2e/institution/*.audit.ts` | journeys |
| `spec/web/` contract for the `(institution)` route group (new); G §3 and §6.7 amended | contracts |

### Tests that define "done" for F

1. **Personal profile unchanged.**
   - Existing web unit and e2e suites pass.
   - Against a personal backend, no request goes to `/api/inst/*`.
   - No `/institution` href appears in sidebar layouts.
   - The personal proxy gate is unchanged.
2. **Session lifetime.**
   - Two tabs and twenty parallel requests across an access-token expiry: the session
     survives and exactly one refresh call is made.
   - A revoked session redirects to `/institution/login`.
   - The WebSocket reconnects after a 4401 close.
3. **Spaces.**
   - Choosing a cohort opens the tutor with `context_ref_id` on `/ws`.
   - Personal routes are never called from the tutor (Vitest guard and dependency-cruiser).
   - A 403 or 4403 returns the user to Personal with a message.
4. **Role shaping.**
   - The instructor dashboard holds only assigned Runs.
   - A learner gets 403 from `/dashboard`.
   - Hidden actions return 403 or 404 when called directly.
5. **CUJ 2–6 in Playwright** on the institution stack:
   - CUJ 2: claim the owner invite (link read from `FileMailer`), approve the release, see
     the programme.
   - CUJ 3: upload, preview, commit, roll back, re-upload.
   - CUJ 4: the learner claims, opens a session, asks the tutor, submits a lab, sees
     advisory feedback, reads the statement.
   - CUJ 5: the learner switches to Personal and chats.
   - CUJ 6: the instructor sees their cohort's evidence and submissions; another cohort is
     refused.
6. **XSS.** A hostile transcript (script, HTML, a Mermaid payload) renders inert in the
   tutor, shared and break-glass views.
7. **Accessibility.** The axe scan shows no serious or critical violations.
8. **i18n and contracts.** `npm run i18n:check` and `npm run contracts:check` pass, the
   latter including the institutional schema.

## F17. Review resolution (goldfish_review_F.md)

| Finding | Resolution |
|---|---|
| B1 | single-flight cross-tab refresh in `apiFetch`; WS refresh before reconnect (F3) |
| B2 | dedicated cohort tutor; the generic chat UI stays personal (F2, F6) |
| M1 | `/me` contexts extended; `/contexts` takes `run_key` (F10) |
| M2 | explicit `dashboard.read`, `run.summary.read`, `programme.detail.read`; `/me` permissions (F10) |
| M3 | WS path allowlist and close codes (E6); one helper; socket per tutor; narration client not used in the tutor (F6) |
| M4 | proxy institutional mode; personal-auth surface dispositions (F3) |
| M5 | detection in `lib/auth.ts` with the adapter's side effects (F3) |
| M6 | no `localStorage` recovery in the tutor; `sessionStorage` cleared at sign-out (F6, F15) |
| M7 | safe renderer mode, CSP, hostile fixture (F6, F15) |
| M8 | break-glass list (E8); requester reads; split pages; single-admin state (F5, F7) |
| M9 | materials and download routes; `node_key` per turn (F6, F10) |
| M10 | state table; CUJ 7 amendment in E13 (F12) |
| M11 | submissions visible to instructors (E7, F9); safety flags deferred (E8); per-audience statement (F11) |
| M12 | `FileMailer`, stack script, Playwright project, axe dependency, institutional OpenAPI export (F16) |
| m1 | `app` namespace; strict locales translated (F14) |
| m2 | F1 restated precisely |
| m3 | separate spaces; personal history never shown in the tutor (F2, F4) |
| m4 | cleared at sign-out and boundary (F3, F4) |
| m5 | `/session` dropped (F10) |
| m6 | audit viewer and active-learner analytics deferred (F5) |
| m7 | dashboard is the union across memberships; header only on tutor and conversation routes (F4, F7) |
| m8 | all roster errors handled; resend route (D6, F8) |
| m9 | complete file list; G §3 and §6.7 amended (F16) |
| m10 | prerequisite stated in the header |
| m11 | derived lists filtered; test (F13) |
| m12 | mobile behaviour (F13) |
| n1 | context header citations: `institution_deps.py:80` (constant) and `:120` (read) |
| n2 | audited GETs require `X-AVEN-Request` (F15) |
