# web/components/layout

## Overview
The app frame and the standard feature-page scaffolding.

- `AppShell` is the shared frame of the `(workspace)` and `(utility)` route groups: sidebar + `<main>`. At >= 768px the sidebar is a flex sibling; below 768px it becomes an overlay drawer behind a scrim with a compact top bar owning the toggle. The split is CSS (`max-md:` / `md:`) so server-rendered first paint is correct on phones; JS (`useDevice().isMobile`) only owns the `inert` attribute and the open/closed state.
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
- Closed drawer on mobile gets `inert`; drawer closes on route change (pathname compared during render, not in an effect), on scrim click, and on Escape.
- `useSidebarDrawer` must tolerate a missing provider (returns `null`).
- `pageGridClass` names must stay in sync with `dt-page-grid-*` rules in `app/globals.css`.

## Side Effects
- `window` `keydown` listener (Escape) registered only while the drawer is open.
- No network, no storage.

## Verification
- Run: `npm run typecheck` · `npm run lint` · `npm run architecture:check` · `npm run audit` (configured Playwright ui-audit project).


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.
