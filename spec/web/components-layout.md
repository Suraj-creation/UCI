# web/components/layout

## Overview
The app frame and the standard feature-page scaffolding.

- `AppShell` is the shared frame of the `(workspace)` and `(utility)` route groups: sidebar + `<main>`. At >= 768px the sidebar is a flex sibling; below 768px it becomes an overlay drawer behind a scrim with a compact top bar owning the toggle. The split is CSS (`max-md:` / `md:`) so server-rendered first paint is correct on phones; JS (`useDevice().isMobile`) manages the open/closed state, inertness and keyboard focus.
- `FeaturePage` / `PageContainer` / `PageHeader` implement the "feature page standard" (1180px centered box, 24/36px gutters, serif h1, 12.5px description, one h1 per page, shared grid breakpoints via `dt-page-grid-*` CSS classes defined in `app/globals.css`).

Used by pages: `app/(workspace)/layout.tsx` and `app/(utility)/layout.tsx` (AppShell); `FeaturePage*` is imported by nearly every feature page and component (`components/space/*`, `components/settings/*`, `components/knowledge/KnowledgeHome.tsx`, `components/courses/CoursesShelf.tsx`, `components/learning/*`, `components/agents/ConnectedAgents.tsx`, `components/memory/MemoryHub.tsx`, `components/reading/library/*`, `app/(workspace)/partners/*`, `app/(workspace)/co-writer`, `app/(workspace)/kanban`, `app/(utility)/{agents,memory,profile,courses}`, etc.).

## Key files

- `web/components/layout/AppShell.tsx`.
- `web/components/layout/FeaturePage.tsx`.

## Interface
- `[web/components/layout/AppShell.tsx:AppShell]({sidebar: ReactNode, children})` — frame; wraps content in `SidebarDrawerContext.Provider`.
- `[web/components/layout/AppShell.tsx:useSidebarDrawer]()` — returns `{close}` or `null` outside AppShell/on desktop (so `drawer?.close()` is a safe no-op). Used by `components/sidebar/SidebarShell.tsx`.
- `[web/components/layout/FeaturePage.tsx:PageContainer]({spacing?: 'page'|'toolbar', ...divProps})` — sets `data-page-container`, class `dt-page-container`, max-w 1180.
- `[web/components/layout/FeaturePage.tsx:FeaturePage]({children, className?, scrollRef?, onScroll?})` — `<section data-feature-page>` scroller (h-full, overflow-y-auto, stable scrollbar gutter) wrapping `PageContainer`. Use once per scrolling page.
- `[web/components/layout/FeaturePage.tsx:PageHeader]({title, description?, action?, meta?, level?: 1|2, titleId?, headingTour?})` — `h1` for level 1 else `h2`; `data-tour` attribute from `headingTour`; actions rendered in `data-page-actions`.
- `[web/components/layout/FeaturePage.tsx:PAGE_TITLE_CLASS], [web/components/layout/FeaturePage.tsx:PAGE_DESCRIPTION_CLASS], [web/components/layout/FeaturePage.tsx:PAGE_SECTION_TITLE_CLASS]` — shared class strings.
- `[web/components/layout/FeaturePage.tsx:pageActionClass]('primary'|'secondary')` — class string for header buttons.
- `[web/components/layout/FeaturePage.tsx:pageGridClass](2|3|4|5|'board')` — returns `dt-page-grid dt-page-grid-<n>`.

## Depends on / used by

Depends on: `@/hooks/useDevice`, `next/image` (`/logo.png`, `/banner.png`), `next/link`, `next/navigation`, `react-i18next`, `lucide-react` (`Menu`).

## Invariants
- Exactly one `h1` per feature page (PageHeader `level=1`); secondary sections use `level={2}`.
- Child components must not add their own page gutters inside `FeaturePage`/`PageContainer`.
- Shell uses `h-dvh` (not `vh`) so the composer is not pushed under the iOS Safari address bar.
- The closed mobile drawer is inert. While open it is a named modal dialog, the background is inert, focus starts on the Close button, and Tab and Shift+Tab cycle within the drawer.
- Close, Escape and a scrim click restore focus to the launcher. In-app navigation dismisses the drawer. On resizing to desktop, the sidebar becomes nonmodal and provides a visible focus target if the focused drawer control disappears.
- `useSidebarDrawer` must tolerate a missing provider (returns `null`).
- `pageGridClass` names must stay in sync with `dt-page-grid-*` rules in `app/globals.css`.

## Side Effects
- The drawer registers a `window` `keydown` listener for Escape and Tab while open.
- No network, no storage.

## Verification
- Run: `npm run typecheck` · `npm run lint` · `npm run architecture:check` · `npm run audit` (configured Playwright ui-audit project).


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.

## Companion host delta — 2026-11-12 (C2)

The floating launcher pairs the AVEN mark with the localized Coworker name. Both the workspace conversation and the Profile or Settings handoff open from the lower end of the page. On narrow screens the dialog uses the full width as a bottom sheet. Its header stays visible while the body scrolls. The conversation shows the workspace, owner and current title together, gives the visible reply its own reading area, and groups the draft, native model selector, available recording controls and Send in one composer.

`AppShell({sidebar, children, floating?: ReactNode})` has an optional route-local floating slot, removed entirely while its mobile navigation drawer is open. The slot reserves a separate bottom-end rail with a safe-area inset at every width so it cannot cover the primary composer or task controls, including on compact desktops. An empty slot has no painted rail. It does not add a capability gate or another locked notice.

The workspace layout mounts `CompanionHost` inside its existing keyed `WorkspaceRuntimeBoundary`, single `ChatRuntimeProvider` and `ReadingProvider`, preserving `TaskBoardRuntime`. The utility layout mounts handoff mode without a chat adapter or runtime. Standalone Settings keeps its own route gate and navigation; its nested layout supplies a handoff host through SettingsMain's own flow slot, documented in [components-settings](components-settings.md). It never receives another `AppShell`. Root, authentication, admin, public and session-handoff trees own no companion runtime or launcher.

`features/companion/access.ts` owns the uncached scoped `readCompanionAccess` decoder and `useCompanionAccess`. Positive presentation requires fresh runtime auth, matching live recovery principal and requested workspace, writable normalized workspace, positive chat permission, nonempty validated model options and the current route capability. A resolved auth-off single-user principal is valid for ordinary chat; unavailable auth is not. Learners have positive mappings only for permitted chat and reading routes, with chat permission required on both. Focus/visibility/navigation refresh hides the host while unknown; action verification retains the same scoped child while pending, refuses changed proof, and retires it on denial. Superseded requests abort and late results compare live owner, URL scope, path and request generation. The separate access epoch changes on actual proof/boundary changes, retaining equal accepted proof identity across equal re-reads.

`CompanionHost({mode: "workspace" | "handoff", children?})` suspends only its own access consumer with a null fallback. Its local `useCompanionHost()` context exposes resolved `auth`, accepted `access`, fresh `verify`, presentation `open` and `minimize`; children mount only within an eligible host. Workspace children remain mounted across minimize for same-scope typed-draft retention. No root registry, second provider or chat transport is created. Handoff mode uses the AVEN mark, `Button` and focus-trapping `Dialog`, hides the launcher under another modal, and navigates only from explicit Open conversation to a scoped `/chat?companion=open` URL. It sends no session, draft, prompt, role or voice payload. This C2 partial implementation deliberately leaves workspace query consumption and the workspace dialog to C5's qualified same-provider route-readiness bridge. Mount, refresh, open and close perform no microphone, speech, turn, responsibility write, EventSource or draft-persistence operation.

Behavioral coverage is in `tests/companion-access.spec.tsx` and the existing learner/sidebar suites; `tests/chat-provider-topology.test.ts` protects route-local ownership. Task execution evidence and exact commands are recorded in the C2 implementation report; this contract does not claim final C6 browser/build qualification.

### C2 review fix 1 — 2026-11-12

Settings eligibility additionally intersects the resolved native `useSettingsAccess()` owner with `settingsAccessFromAuthStatus` from the fresh companion auth read. Both use the incumbent `visibleSettingsPages` / `resolveSettingsKey` rules for the actual section, including aliases; unknown/deeper sections and unresolved native ownership remain dark. The utility-owned exact `/settings/progress` route keeps its separate host boundary. A resolved native owner alone cannot preserve an admin-only companion affordance after a fresh status downgrade.

Public `verify` callbacks bind the accepted principal/location key, access epoch, presentation lifetime, effect-owner token and accepted object. They refuse before any request if retired by account replacement, denial/regrant, passive child remount, route change or unmount. Cleanup retires the currently active answer only while its unique effect token still owns that scope, including a later account within the same effect; it cannot retire a successor effect. Decoded-proof signatures sort JSON members deterministically, and nonempty normalized workspaces must equal the trimmed raw request. Legitimate empty general normalization remains accepted.

`useCompanionHost()` additionally returns `dialogOwner: string`, a local presentation marker only. C5 must put `data-companion-dialog-owner={dialogOwner}` on its single Dialog root or a wrapper whose first modal descendant is that Dialog, including when portalling it. Nested/additional dialogs are foreign unless independently owned by that local host. This marker conveys no access, server identity, action permission or protocol authority and creates no global registry. The handoff host marks its own Dialog using the same contract.

Foreign modal arrival retires pending open/navigation operation tickets and minimizes an open companion; removing the foreign modal cannot replay or reopen those operations. Activation and post-verification completion also check live modal ownership, covering the interval before the DOM observer runs. The foreign modal keeps its native focus owner; companion close-to-launcher restoration is suppressed for that precedence transition. Component tests exercise foreign modals both before and after a deferred read settles, transient blockers removed before completion, and an owned synthetic workspace portal. No C5 workspace conversation or native runtime behavior is implemented by this marker.

## Companion access read repeats a busy answer — 2026-11-14 (final fixes)

The preceding snapshot is unchanged. `readCompanionAccess` in `web/features/companion/access.ts` repeats its `GET /api/settings/llm-options?companion_workspace=` read when, and only when, the answer is HTTP 503, at most twice, after 300 ms and then 1 s. The wait ends immediately when the caller's signal aborts. Any other failed answer, an invalid body, and a third 503 fail closed exactly as before. The server keeps its non-blocking account-policy read; nothing is cached, and no command or other request is repeated.

Without this, a busy answer during page load left the launcher hidden until the window was refocused and could leave a `companion=open` hint unconsumed. A pre-action verification can now take up to about 1.3 s longer while the server is busy; the staleness checks that follow the read are unchanged.

## A refocus hides the companion instead of rebuilding it — 2026-11-14 (whole-review fix)

The preceding snapshot is unchanged except where this section says so. The approved design asks the host to revalidate on focus or return to the tab and to hide private state during a pending refresh. Until now that recheck unmounted the eligible host, so an open panel, its typed draft and an active recording were destroyed every time the window regained focus, even when access was unchanged (and a microphone permission prompt closing is itself a refocus).

`useCompanionAccess` now distinguishes three reads. A boundary read (mount, path or workspace change, principal change) behaves as before: the view is withdrawn and rebuilt. A pre-action `verify` behaves as before. A refocus recheck of an already accepted view keeps that view mounted: `hidden` is true while the read is pending, the accepted answer is withdrawn so every captured `verify` refuses before any request, and the outcome decides:

| Recheck outcome | Effect |
| --- | --- |
| Same proof signature for the same key | The same accepted object is restored; nothing remounts; captured verifiers are valid again. |
| A different proof for the same owner | The presentation lifetime advances and the host is rebuilt from scratch (the lifetime is part of its key). |
| Denial, invalid answer, exhausted busy retries, account change | The view and its draft are retired as before. |

`HostAccess` renders the eligible host inside a wrapper that is `hidden` and `inert` while the recheck is pending and `display: contents` otherwise, and returns keyboard focus to the element that had it when the same view comes back. The sentence above that lists "passive child remount" among the events that retire a verifier now applies to boundary reads and to rechecks that return a different proof; a recheck that returns the same proof no longer remounts the child or retires its verifier. The handoff record is still cleared on refocus.

The two buttons of the handoff dialog are 44 px high like the panel's controls.

## Refocus recheck: deadline, bounded retry, keys and focus — 2026-11-15

The preceding snapshot is unchanged except where this section says so. Owner-requested completion of the parked residuals:

- A refocus recheck has a 10 s deadline. A recheck that times out, meets a network fault or a 5xx answer (including a 503 that outlasted the read's own two repeats), or gets no auth status, is retried while the view stays hidden: after 2 s, then after 5 s. Only when those are exhausted is the view retired. A denial (401/403/404, a refused scope, a changed account) still retires it at once. `readCompanionAccess` now throws `CompanionAccessUnavailable` with a `transient` flag that separates the two. This supersedes "exhausted busy retries" in the outcome table of the 2026-11-14 section, which now applies only after these further retries.
- While the view is hidden, an Escape key press that targets the page body or the hidden panel is consumed before the shared `Dialog` sees it, so the panel cannot be closed unseen. Escape aimed at any other dialog is untouched.
- When the same view returns, keyboard focus goes back to its previous element only if focus was lost while hidden (it rests on the body). Focus the user moved elsewhere stays there.
- A recording or playback that was running continues for at most the recheck's duration (deadline plus retries, about 17 s, within the recorder's 60 s cap); its controls return with the view.

Correction (same day, after independent review): a refocus recheck whose auth-status read fails is **not** retried. A failed auth read clears the recovery principal for the whole app, which the app treats as an identity boundary by design (the chat runtime resets on it too), so the companion view is retired as on an account change. The retry covers faults of the companion projection read only: a network fault, a 5xx answer, or an exceeded deadline. Each attempt has its own 10 s deadline, so in the worst case a hidden view, and any recording or playback behind it, lasts about 37 s (three attempts plus the 2 s and 5 s waits), still within the recorder's 60 s cap.
