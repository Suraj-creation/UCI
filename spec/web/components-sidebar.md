# Web components-sidebar

## Overview

Workspace/utility sidebars, sessions, nav visibility/layout, activity avatars and update version badge.

`SessionAvatar` imports the shared activity orb directly so the sidebar does not eagerly retain trace headers, rows and detail-grid presentation through the activity barrel. Its live/settled marks and animation behavior are unchanged.

## Key files

This contract owns 7 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/sidebar/SessionAvatar.tsx` | `SessionMark`, `deriveSessionMark`, `SessionKind`, `sessionKindOf`, `SessionAvatar` |
| `web/components/sidebar/SidebarNav.tsx` | `SidebarNav`, `SidebarHome` |
| `web/components/sidebar/SidebarShell.tsx` | `SidebarShell` |
| `web/components/sidebar/UtilitySidebar.tsx` | `UtilitySidebar` |
| `web/components/sidebar/VersionBadge.tsx` | `VersionBadge` |
| `web/components/sidebar/WorkspaceSidebar.tsx` | `WorkspaceSidebar` |
| `web/components/sidebar/nav-entries.ts` | `NavEntry`, `PRIMARY_NAV`, `SECONDARY_NAV`, `DEFAULT_COLLAPSED_NAV`, `PRIMARY_NAV_HREFS`, `NAV_BY_HREF`, `isNavActive`, `navVisibleUnderPolicy` |

## Interface

- web/components/sidebar/SessionAvatar.tsx: `[web/components/sidebar/SessionAvatar.tsx:SessionMark]`; `[web/components/sidebar/SessionAvatar.tsx:deriveSessionMark]` — `deriveSessionMark(session: { session_id: string; status?: string }, liveSessionIds: ReadonlySet<string> | undefined, unread: ReadonlySet<string>): SessionMark`; `[web/components/sidebar/SessionAvatar.tsx:SessionKind]`; `[web/components/sidebar/SessionAvatar.tsx:sessionKindOf]` — `sessionKindOf(session: { preferences?: { workspace_mode?: unknown } | null; }): SessionKind`; `[web/components/sidebar/SessionAvatar.tsx:SessionAvatar]` — `SessionAvatar({ sessionId, workspaceId = activeWorkspaceId(), mark = "idle", kind = "chat", size = 12, className = "", }: SessionAvatarProps)`.
- web/components/sidebar/SidebarNav.tsx: `[web/components/sidebar/SidebarNav.tsx:SidebarNav]` — `SidebarNav({ collapsed, scrollRef, onHomeClick, onNavigate, }: SidebarNavProps)`; `[web/components/sidebar/SidebarNav.tsx:SidebarHome]` — `SidebarHome({ collapsed = false, onHomeClick, }: { collapsed?: boolean; onHomeClick: (event: React.MouseEvent) => void; })`.
- web/components/sidebar/SidebarShell.tsx: `[web/components/sidebar/SidebarShell.tsx:SidebarShell]` — `SidebarShell({ sessions = [], activeSessionId = null, liveSessionIds, loadingSessions = false, showSessions = false, onNewChat, onNewWorkspaceChat, onSelectSession, onRenameSession, onDeleteSession, masteryTopics = [], readingCollections = [], onOrganizeSession, footerSlot, }: SidebarShellProps)`.
- web/components/sidebar/UtilitySidebar.tsx: `[web/components/sidebar/UtilitySidebar.tsx:UtilitySidebar]` (default export) — `UtilitySidebar()`.
- web/components/sidebar/VersionBadge.tsx: `[web/components/sidebar/VersionBadge.tsx:VersionBadge]` — `VersionBadge({ onNavigate }: VersionBadgeProps)`.
- web/components/sidebar/WorkspaceSidebar.tsx: `[web/components/sidebar/WorkspaceSidebar.tsx:WorkspaceSidebar]` (default export) — `WorkspaceSidebar()`.
- web/components/sidebar/nav-entries.ts: `[web/components/sidebar/nav-entries.ts:NavEntry]`; `[web/components/sidebar/nav-entries.ts:PRIMARY_NAV]`; `[web/components/sidebar/nav-entries.ts:SECONDARY_NAV]`; `[web/components/sidebar/nav-entries.ts:DEFAULT_COLLAPSED_NAV]`; `[web/components/sidebar/nav-entries.ts:PRIMARY_NAV_HREFS]`; `[web/components/sidebar/nav-entries.ts:NAV_BY_HREF]`; `[web/components/sidebar/nav-entries.ts:isNavActive]` — `isNavActive(pathname: string, href: string)`; `[web/components/sidebar/nav-entries.ts:navVisibleUnderPolicy]` — `navVisibleUnderPolicy(href: string, allowedSurfaces: readonly string[] | null): boolean`.

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `next/image`, `next/link`, `next/navigation`, `react`, `react-dom`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/SessionList.tsx`, `web/components/access/CapabilityAccessContext.tsx`, `web/components/activity/index.ts`, `web/components/auth/AdminLink.tsx`, `web/components/auth/LogoutButton.tsx`, `web/components/auth/ProfileLink.tsx`, `web/components/layout/AppShell.tsx`, `web/context/AppShellContext.tsx`, `web/features/chat/ChatStateAdapter.tsx`, `web/hooks/useAuthStatus.ts`, `web/hooks/useChatWorkspaces.ts`, `web/hooks/useDevice.ts`, `web/hooks/useDragSort.ts`, `web/hooks/useSidebarResize.ts`, `web/lib/app-update.ts`, `web/lib/capability-routes.ts`, `web/lib/courses-api.ts`, `web/lib/floating-menu.ts`, `web/lib/learning-api.ts`, `web/lib/learning-routes.ts`, `web/lib/mastery-session.ts`, `web/lib/reading-workspace-api.ts`, `web/lib/session-api.ts`, `web/lib/session-events.ts`, `web/lib/session-unread.ts`, `web/lib/sidebar-layout.ts`, `web/lib/task-board-api.ts`, `web/lib/task-board-store.ts`, `web/lib/workspace-scope.ts`, `web/lib/workspaces-api.ts`, `web/shared/storage/index.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(utility)/avatar-preview/page.tsx`, `web/app/(utility)/layout.tsx`, `web/app/(workspace)/layout.tsx`, `web/components/SessionList.tsx`, `web/components/courses/OrganizedSessionList.tsx`.

## Invariants

- Sidebar arrangement and conversation action menus open inside the mobile navigation dialog. Keyboard activation focuses the first menu action. Escape dismisses the active menu and restores focus to its trigger before a later Escape can dismiss the drawer.

- `[web/components/sidebar/SidebarNav.tsx:SidebarNav]` hydrates local arrangement after first paint, filters modules by learning policy and capability availability, and edits resolved order so newly shipped nav entries remain present. Collapsed rail mode disables drag ordering.
- Stored arrangement folds features into More rather than removing them. Menu listeners are installed only while a row/rail menu exists, and outside click/Escape/resize/capture-scroll close the menu.


## Side Effects

- SidebarNav writes local nav-layout/More-expanded preferences and React menu/arrangement state, owns document/window menu listeners and delegates drag behavior. The sidebar session surfaces use the session/provider APIs and callbacks listed above; page auth/capability visibility is not server authorization.


- `web/components/sidebar/SidebarNav.tsx`: explicit calls to `browserStorage.readRaw`, `browserStorage.writeRaw`, `document.addEventListener`, `window.addEventListener`, `document.removeEventListener`, `window.removeEventListener`.
- `web/components/sidebar/SidebarShell.tsx`: explicit calls to `drawer?.close`.
- `web/components/sidebar/UtilitySidebar.tsx`: explicit calls to `window.confirm`.
- `web/components/sidebar/WorkspaceSidebar.tsx`: explicit calls to `window.confirm`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.



## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

`web/components/sidebar/nav-entries.ts` adds Responsibilities beside Task Board. SidebarNav gates it on positive current native/feature availability and existing learning-policy visibility; off/failed/unresolved/learner/mismatched contexts hide it. Expanded row, folded More and visible rail links all preserve dt_workspace using the same helper. Saved custom order/folds remain compatible. Positive tests align raw UID, owner principal, workspace, query and pathname rather than using an empty-scope fixture. [Feature owner](features-responsibilities.md), [tests](tests.md).
