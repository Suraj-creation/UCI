# Sub-draft F — Institution Dashboard and UI

Part of [design_draft_institutional_platform.md](../design_draft_institutional_platform.md).
Slice: **S8** ([G §4.1](G_detailed_implementation.md#41-slices-and-dependencies)).

**Binding invariants:** I2, I3, I5, I8, I13, I14, I15.
**Decisions implemented:** IP-D10 (visibility matrix; learner-visible break-glass),
IP-D15 is *not* in scope (custom entities are deferred by IP-D34), IP-D38 (the server
decides the permitted set; the UI only selects).
**Goals and journeys:** G1, G3; CUJ 2, 3, 4, 5, 6 end to end in a browser.

**Status:** draft for owner review, 2026-11-12. No S8 code exists.

Evidence markers: **[V]** verified in the repository on 2026-11-12 with `path:line`;
**[P]** proposed; **[U]** unverified.

--------------------------------------------------------------------------------

## F1. Problem this sub-draft solves

The web app has five institutional pages: `login`, `invite`, `verify`, `reset`, and the
release approval view `releases/[id]` (`web/app/(institution)/institution/` [V]). There is
no Institution entry, no dashboard, no cohort or evidence view, and no context switcher.

Two gaps go beyond missing screens:

1. **The app shell cannot sign in an institutional user.**
   - The institutional profile refuses every `/api/auth/*` route with 404
     (`deeptutor/api/institution_setup.py:22`, `REFUSED_PREFIXES` [V]).
   - The shell resolves its auth state only from `GET /api/auth/status`
     (`web/hooks/useAuthStatus.ts:53-75` [V]). Against an institutional backend it gets
     `statusAvailable: false`.
   - So a Fintech learner who signs in on `/institution/login` cannot use the personal
     workspace or chat UI at all. The backend already serves personal routes as the Person
     (ledger S3 [V]); only the web side is missing.
2. **Nothing in the UI binds a chat to a context.** I3 says a session's context is fixed at
   creation and switching starts a new session (A4). The backend accepts the context on
   WebSocket upgrade as the `context_ref_id` query parameter
   (`deeptutor/api/institution_deps.py:148` [V]) and on HTTP as `X-AVEN-Context`
   (`:80` [V]). No client sends either.

## F2. Principles

- **The server decides; the UI selects.** Every list and every action comes from an
  `/api/inst/*` route that calls `authorize` (G §5.6). The UI hides what a role cannot do,
  but hiding is never the control. A hidden button's route still refuses (I13, IP-D38).
- **One shell, two profiles.** The personal profile renders exactly as today. No
  institutional request is made, and no institutional module affects the personal bundle's
  behaviour (I14 on the web side).
- **No personal data on institution screens.** No dashboard view reads personal-class
  data (G2). The learner's personal space appears only in the learner's own switcher.
- **Plain language about visibility.** Every institutional context shows what the
  institution can and cannot see (CUJ 4).

## F3. Profile detection and the shell

- **Detection without a probe in personal installs.** The shell keeps calling
  `GET /api/auth/status` first.
  - 2xx → personal profile; nothing changes.
  - 404 → call `GET /api/inst/session` once (new, public, no tenant data):
    `{profile: "institutional", authenticated, organization_display_name}`. A personal
    backend never returns 404 on `/api/auth/status`, so personal installs never make this
    second call.
- **Institutional auth state.** `useAuthStatus` gains an institutional adapter.
  - Its source is `GET /api/inst/me` (exists [V]).
  - It maps to the existing `AuthStatusState`: `enabled: true`, `authenticated`, `userId`
    = person id, `isAdmin: false` (there is no deployment admin, ledger S3 [V]).
  - It adds `institution: {memberships, contexts}`.
  - Unauthenticated users are sent to `/institution/login`, not `/login`.
- **Refresh.** The access cookie lives 15 minutes (A5). On a 401 `auth.required`, the
  institutional client calls `POST /api/inst/auth/refresh` once, then retries. If that
  fails, it sends the user to `/institution/login`.
- **Sign-out** calls `POST /api/inst/auth/logout`.
- **Hidden personal-admin affordances.** User admin, grants editor and CSV import are
  already refused server-side (A2). The shell hides their entries when the profile is
  institutional.

## F4. Context switcher

- **Placement.** At the top of the sidebar, above `PRIMARY_NAV`
  (`web/components/sidebar/SidebarNav.tsx` [V]), shown only in the institutional profile.
- **Options.**
  - "Personal" is always first. It is the Person's personal ContextRef (A4).
  - Then one option per row in `/me.contexts`. Each is a membership and, for learners and
    instructors, a Run: e.g. "Fintech School · Launchpad cohort 03".
  - Owners, admins and advisors get a membership-level option, "Fintech School", that opens
    the dashboard and starts no tutor session.
- **Selecting an option:**
  1. `POST /api/inst/contexts` (exists [V]) returns the `context_ref_id`.
  2. The id is kept in memory and `sessionStorage` for the tab, under a per-person key.
     It is never put in a URL path or `localStorage`, because another person may use the
     same browser later.
  3. The chat view **starts a new session**. It never moves an existing one (I3).
- **Transport:**
  - The WebSocket URL for `/ws` carries `?context_ref_id=<id>` (the backend already reads
    it).
  - `/api/inst/*` HTTP calls carry `X-AVEN-Context: <id>`.
  - Personal routes never carry it. The backend refuses an institutional context on a
    personal route anyway (`institution_deps.py:120-123` [V]).
- **Banner.** In an institutional context, the chat header shows the organisation and
  cohort name and a "What <org> can see" link to F7. The banner cannot be dismissed.
- **Revocation.** A 403 `context.invalid` on any call (membership ended, enrollment
  withdrawn) drops the stored id, switches to Personal, and shows "You no longer have
  access to <cohort>". The user's place in the personal space is unaffected.

## F5. Information architecture

New routes live under `web/app/(institution)/institution/`. Each page gates on the
permissions `/me` reports and on the route's own response.

| Route | Who | Content | Data (route) |
|---|---|---|---|
| `/institution` | owner, admin, advisor, instructor | Overview (F6) | `GET /dashboard` (new) |
| `/institution/learn/[run]` | learner | cohort home: released sessions, schedule and external links, bound materials, "Ask the tutor about this session", "My progress" | `GET /runs/{key}`, `GET /runs/{key}/nodes` [V]; `GET /me/evidence?run=` (E) |
| `/institution/programmes/[key]` | owner, admin, advisor | version, node tree, slots, bound resources and processing status | `GET /programmes/{key}` (new read model) |
| `/institution/runs/[key]` | owner, admin, advisor; instructor (assigned) | tabs: Schedule, People, Evidence, Shared conversations (instructor) | `GET /runs/{key}/summary` (new); D6 people; E evidence and shares |
| `/institution/runs/[key]/import` | owner, admin, advisor | roster upload → preview → commit; rollback while in window | D6 roster routes |
| `/institution/people` | owner, admin, advisor | all memberships; single invite, resend, revoke, withdraw, end, assign | D6, A7 routes |
| `/institution/releases`, `/institution/releases/[id]` | owner, admin, advisor (read); owner, admin (approve) | list, then the existing approval view [V] | `GET /releases` [V] |
| `/institution/readiness` | owner, admin (state); advisor (read) | readiness facts per gate, with who stated each and when | `GET /facts` (new read), `POST /facts` [V] |
| `/institution/usage` | owner, admin | institutional LLM usage this month against caps (E) | `GET /usage` (E) |
| `/institution/audit` | owner, admin | paginated audit events with filters; `detail` as stored (no secrets or text by construction, A9) | `GET /audit` (new) |
| `/institution/access-requests` | owner, admin | break-glass requests and approvals (E) | E routes |
| `/institution/privacy` | everyone with a membership | the visibility statement (F7) and the learner's own break-glass notices | `GET /visibility` (E), `GET /me/break-glass` (E) |
| `/institution/conversations/[id]` | instructor (shared), approver of an active break-glass | read-only transcript, with a banner naming the basis (share or break-glass id and expiry) | E routes |

The learner's tutor chat is **not** a new page. It is the existing chat UI running in the
institutional context (F4), with E's conversation store behind it.

## F6. Overview dashboard

One read-model call, `GET /api/inst/dashboard`, returns only the sections the caller's role
permits. The service builds it; the UI does not combine calls to work out access.

| Section | owner/admin | advisor | instructor | Source |
|---|---|---|---|---|
| Readiness: missing `apply` and `go_live` facts | ✓ | ✓ | — | `readiness_fact`, `go_live_missing()` (ledger S4 [V]) |
| Releases pending approval, degraded provisioning items | ✓ | ✓ (read) | — | `release`, `provisioning_item` |
| Programmes with current published version | ✓ | ✓ | — | `list_programmes` [V] |
| Runs: status, dates, learners enrolled / invited / claimed / undeliverable | ✓ | ✓ | assigned Runs only | `enrollment`, `membership`, `invite`, `outbound_email` |
| Evidence summary per Run: active learners this week, evidence records this week | ✓ | ✓ | assigned Runs only | E evidence repository (counts only) |
| Usage this month against the organisation cap | ✓ | — | — | E usage table |
| Open break-glass requests | ✓ | — | — | E |

- **Counts, not people.** The overview shows counts. Names appear only one click down, in
  views that call their own authorized routes.
- **No transcript or message text** appears anywhere on the dashboard (G3).

## F7. Visibility statement (CUJ 4 "plain statement")

Generated from the organisation's visibility policy (E §E4, `GET /api/inst/visibility`) and the caller's membership,
never hand-written per customer (I9). For a Fintech learner with the default policy:

> **What Fintech School can see**
> - Your progress on the sessions and labs they assigned: which activities you attempted,
>   and the results. Results judged by the AI tutor are marked as *advisory*.
> - Anything you choose to share with your instructors.
>
> **What Fintech School cannot see**
> - Your conversations with the tutor in this cohort, unless you share one. In an
>   exceptional case, two administrators can approve temporary access. You will be told,
>   here and by email, with the reason and the end time.
> - Anything in your personal space: personal chats, notes, memory and knowledge bases.
>
> **Your personal memory** is off here. Turn it on to let the tutor read (not copy) your
> personal memory in this cohort.

The toggle calls E's opt-in route. The statement text lives in the locale files; the
policy decides which sentences appear.

## F8. Roster import screens (CUJ 3)

1. **Upload.** Pick a CSV and a default Run. In `importer_attests` mode, a required
   checkbox reads "I confirm every person in this file is 18 or older", with the basis from
   the readiness fact shown beside it (D9).
2. **Preview.**
   - Counts by outcome as summary chips.
   - A table of rows with line number, email, name, role, Run, outcome and reason
     messages. It can be filtered to `reject` rows.
   - Ignored columns are listed.
   - The commit button reads, for example, "Invite 23 people", using the real number.
3. **Commit.**
   - On success, the page shows the import with a "Roll back until <time>" action.
   - On `roster.stale`, the page asks the user to upload again and explains why.
4. **Rollback.** A confirmation names what will be undone and lists claimed rows that will
   be kept (D6).

Large tables are paginated client-side; the preview response holds at most 2,000 rows
(D7).

## F9. Evidence views (CUJ 6)

| View | Rows × columns | Cell | Who |
|---|---|---|---|
| Run by session | learners × released sessions | count of evidence records; latest result band; advisory marker | instructor (assigned), owner/admin/advisor per policy |
| Run by outcome | learners × framework outcomes (via `node_alignment`) | same, aggregated over aligned nodes | same |
| Learner detail | one learner's records, newest first | activity, source, advisory flag, model/evaluation version, any instructor judgement | same |
| My progress | the learner's own records | same, own only | learner |

- **Instructor judgement (IP-D24).** On an advisory record, an instructor can add a
  confirmation or an override. This calls E's judgement route, which writes a new record;
  nothing is edited (I6).
- **CSV export.** `GET /runs/{key}/evidence.csv` (E) uses the D7 formula guard. The UI
  only links to it.
- **Refusals.**
  - Opening another Run's evidence returns 404 from the server (cross-relationship, G §5.4).
  - The page shows a generic "not available" state.
  - The refusal is audited server-side (CUJ 6).

## F10. New read-model routes (F's own API)

| Method and path | Permission | Returns |
|---|---|---|
| `GET /api/inst/session` | public | `{profile, authenticated, organization_display_name}`; no other tenant data |
| `GET /api/inst/dashboard` | any of `config.read`, `programme.read` with a relationship | role-shaped sections (F6) |
| `GET /api/inst/programmes/{key}` | `programme.read` (owner, admin, advisor) | version, nodes, slots, bindings with processing status |
| `GET /api/inst/runs/{key}/summary` | `programme.read` + relationship | counts for the Run page header |
| `GET /api/inst/facts` | `config.read` | declared facts, gate, stated value, `stated_by`, `stated_at` |
| `GET /api/inst/audit?action=&actor=&target=&before=` | `audit.read` | paginated `audit_event` rows for this tenant |

The new routes follow G §5.3: thin routers, services that call `authorize`, and the
route-inventory test.

## F11. Navigation entry

- **Entry.** One entry in `PRIMARY_NAV`, "Institution", with a building icon. It links to
  `/institution`, or to `/institution/learn/[run]` for a learner with exactly one cohort.
- **Visibility.** It is shown only in the institutional profile and only when `/me` lists
  an active membership. This supersedes G §3, which said "admin-level role": learners
  need their cohort home, and instructors need their Runs.
- **Personal profile.** The `NavEntry` gains an optional `profiles` field. Absent means
  `["personal", "institutional"]`. The Institution entry sets `["institutional"]`. The
  personal sidebar is unchanged.

## F12. Internationalisation and accessibility

- **Strings.** Every string comes from locale files, under a new `institution` namespace.
  S4's 27 English literals (ledger S4 [V]) move there too.
- **Locales.** The repo ships `de`, `en`, `fr`, `pl`, `uk` and `zh` (`web/locales/` [V]),
  and `i18n:parity` requires the same keys in each. **[P] Owner decision:** non-English
  values start as English text marked `needs_translation` in the i18n audit. Fintech
  operates in English, and machine translation of the privacy statement (F7) would need
  review anyway.
- **Accessibility target: WCAG 2.2 AA.**
  - Keyboard access to the switcher and every table action.
  - Table headers and captions.
  - Status shown by text as well as colour (advisory, undeliverable, degraded).
  - Focus moves to the result after preview and commit.
  - An axe check runs inside each Playwright journey.

## F13. Web security rules

- No token, invite link, context id or email in a URL path or query string. The one
  exception is the WebSocket `context_ref_id`, which is an opaque, person-bound id that is
  re-validated on every upgrade. It is not a secret.
- **Fragment tokens.** Tokens from email links stay in the URL fragment and travel only in
  POST bodies (S4 behaviour [V]).
- **No institutional data in browser analytics or error reporting.** Error reports carry
  route names and error codes only.
- **CSRF.** The browser sends `Origin` on every non-GET fetch, and the backend checks it
  (ledger S2 [V]). The UI adds no token.
- **Shared transcripts render as text, never HTML.** Markdown rendering uses the existing
  sanitised renderer.

## F14. Files (S8)

| Path | Change |
|---|---|
| `deeptutor/api/routers/institution_dashboard.py` (new) | F10 routes |
| `deeptutor/institution/dashboard.py` (new) | read-model service |
| `deeptutor/api/institution_setup.py` | mount the router; `GET /api/inst/session` |
| `web/hooks/useAuthStatus.ts`, `web/lib/institution-api.ts`, `web/lib/institution-context.ts` (new) | F3, F4 |
| `web/components/context-switcher/*` (new) | F4 |
| `web/components/sidebar/nav-entries.ts`, `SidebarNav.tsx` | F11 |
| `web/features/chat/transport/TurnRuntimeClient.ts` | carry `context_ref_id` on `/ws` |
| `web/app/(institution)/institution/**` | F5 pages |
| `web/locales/*/institution.json` | F12 |
| `web/tests/e2e/institution/*.audit.ts` and a Playwright project `institution` | F15 |
| `spec/web/` contract for the institution route group | updated in the same change |

## F15. Tests that define "done" for F

1. **Personal profile unchanged.**
   - The existing web unit and e2e suites pass.
   - With a personal backend, no request goes to `/api/inst/*`.
   - The sidebar has no Institution entry.
2. **Shell sign-in.** Against an institutional backend, an unauthenticated visit to `/chat`
   goes to `/institution/login`. After login, personal chat works as the Person.
3. **Switcher.** Choosing a cohort starts a new session. The `/ws` URL carries
   `context_ref_id`. Switching back to Personal starts a personal session. A 403
   `context.invalid` returns the user to Personal with a message.
4. **Role shaping.**
   - The dashboard response for an instructor holds only assigned Runs.
   - For a learner, `GET /dashboard` is refused.
   - Hidden actions still return 403 or 404 when called directly (API test).
5. **CUJ 2–6 in Playwright** against a stack with PostgreSQL, the filesystem object store,
   `RecordingMailer` and a stubbed LLM route:
   - CUJ 2: claim the owner invite, approve the release, see the programme.
   - CUJ 3: upload, preview, commit and roll back.
   - CUJ 4: learner claims, switches to the cohort, asks the tutor, and sees the visibility
     statement.
   - CUJ 5: learner switches to Personal and chats.
   - CUJ 6: instructor sees their cohort's evidence; another cohort is refused.
6. **Accessibility.** An axe scan of each page has no serious or critical violations.
7. **i18n.** `npm run i18n:check` passes, with no hard-coded strings in
   `app/(institution)`.
8. **Contracts.** `npm run contracts:check` includes the `/api/inst` types.
