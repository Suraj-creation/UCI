# Web components-common-root

## Overview

Loose reusable GeoGebra/Mermaid integrations, session list, theme boot script and user avatar.

## Key files

This contract owns 5 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/Geogebra.tsx` | `GeogebraPayload` |
| `web/components/Mermaid.tsx` | `Mermaid` |
| `web/components/SessionList.tsx` | `SessionList` |
| `web/components/ThemeScript.tsx` | `ThemeScript` |
| `web/components/UserAvatar.tsx` | `AVATAR_ICONS`, `UserAvatar` |

## Interface

- web/components/Geogebra.tsx: `[web/components/Geogebra.tsx:GeogebraPayload]`.
- web/components/Mermaid.tsx: `[web/components/Mermaid.tsx:Mermaid]`.
- web/components/SessionList.tsx: `[web/components/SessionList.tsx:SessionList]` (default export) — `SessionList({ sessions, activeSessionId, loading = false, compact = false, onSelect, onRename, onDelete, }: SessionListProps)`.
- web/components/ThemeScript.tsx: `[web/components/ThemeScript.tsx:ThemeScript]` (default export) — `ThemeScript()`.
- web/components/UserAvatar.tsx: `[web/components/UserAvatar.tsx:AVATAR_ICONS]`; `[web/components/UserAvatar.tsx:UserAvatar]` — `UserAvatar({ username, userId, avatar = "", role, size = 28, className, suppressTitle = false, }: UserAvatarProps)`.
- `web/components/UserAvatar.tsx` forwards `export {
   AVATAR_COLOR_NAMES,
   AVATAR_COLORS,
   AVATAR_ICON_NAMES,
   fallbackAvatarFor,
 };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.

## Depends on / used by

External imports: `lucide-react`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/sidebar/SessionAvatar.tsx`, `web/lib/avatar.ts`, `web/lib/message-content.ts`, `web/lib/profile-api.ts`, `web/lib/relative-time.ts`, `web/lib/session-api.ts`, `web/lib/session-title.ts`, `web/lib/session-unread.ts`, `web/lib/theme.ts`.
Observed direct importers: `web/app/(admin)/admin/users/page.tsx`, `web/app/(utility)/profile/page.tsx`, `web/app/layout.tsx`, `web/components/auth/ProfileLink.tsx`, `web/components/sidebar/SidebarShell.tsx`, `web/components/space/MyAgentsSection.tsx`, `web/components/visualize/VisualizationViewer.tsx`, `web/components/workspaces/WorkspaceChatGroups.tsx`.

## Invariants

- `[web/components/ThemeScript.tsx:ThemeScript]` is server-rendered so its inline pre-hydration script applies stored light/dark/glass/snow classes before React; absent preference resolves system dark versus snow and writes that preference, tolerating unavailable storage.
- `[web/components/Mermaid.tsx:Mermaid]` waits600ms for stable chart text, shares a lazy import, derives diagram theme from current CSS tokens, uses Mermaid strict security/no HTML labels, and ignores cancelled async render results.

- `[web/components/Geogebra.tsx:Geogebra]` has an explicit failure branch: `throw new Error("GGBApplet global missing after script load");`.

## Side Effects

- ThemeScript's emitted browser script reads/writes deeptutor-theme and root classes. Mermaid subscribes to theme changes, schedules/clears debounce timers, cleans orphan renderer nodes and writes rendered SVG/error state. GeoGebra and session/avatar components retain their individual implementation dependencies listed above.


- `web/components/Geogebra.tsx`: explicit calls to `existing.addEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

