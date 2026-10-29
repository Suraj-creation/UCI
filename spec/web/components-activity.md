# web/components/activity

## Overview
The shared "work in progress" vocabulary. Every surface that reports ongoing work (chat reasoning trace, book generation, co-writer runs, mastery study, sidebar session avatars) composes these pieces instead of growing its own spinner. The contract is two levels: level one is one line per action (what a reader sees with no clicks); level two is the folded specifics. Nothing opens itself except work the reader is meant to watch (`followOpen`), which folds away once settled.

The state type itself (`ActivityState = "running" | "awaiting" | "error" | "done"`) lives in `[web/shared/ui/activity-state.ts:ActivityState]` so pure logic (`lib/book-activity.ts`, etc.) can name it without importing `components/`. `web/components/activity/types.ts` only re-exports it.

Used by (importers of `@/components/activity`): `features/chat/messages/ChatMessageList.tsx` (`ActivityFold`, `FoldCaret`), `features/chat/trace/{ActivityOrb,TracePresentation}.tsx`, `features/co-writer/components/CoWriterWorkspace.tsx`, `components/sidebar/SessionAvatar.tsx` (`ActivityOrb`), `components/space/learning/MasteryStudy.tsx` (`ActivityHeader`), `components/chat/home/MasteryHandoffCard.tsx` (`ActivityMark`), `app/(workspace)/learning/books/components/{BookGenerationActivity,BookSidebar,PageReader}.tsx`.

## Key files

- `web/components/activity/ActivityDetailGrid.tsx`.
- `web/components/activity/ActivityFold.tsx`.
- `web/components/activity/ActivityHeader.tsx`.
- `web/components/activity/ActivityMark.tsx`.
- `web/components/activity/ActivityOrb.tsx`.
- `web/components/activity/ActivityRow.tsx`.
- `web/components/activity/ActivityStack.tsx`.
- `web/components/activity/StatusDot.tsx`.
- `web/components/activity/index.ts`.
- `web/components/activity/types.ts`.

## Interface
Barrel: `web/components/activity/index.ts` re-exports everything below.
- `[web/components/activity/ActivityHeader.tsx:ActivityHeader]({orb: OrbState, orbSpeed=1, label, duration?, summary?, settled=false, expandable=false, expanded=false, onToggle?, showOrb=true, className?})` — orb + label + `· duration` + `· summary` + optional `FoldCaret`. Renders a `<button aria-expanded aria-live="polite">` when `expandable`, else `<div role="status" aria-live="polite">`. Label breathes (`dt-breathing-text`) unless `settled`.
- `[web/components/activity/ActivityOrb.tsx:ActivityOrb]({state: OrbState, speed=1, box=18, tone: 'brand'|'live'='brand', className?})` — wraps `ThinkingOrb` from `@/vendor/thinking-orbs` at preset 20; `superSample` 3 at 18px box, 4 below 16px; `paused={usePickerOpen()}`; `aria-hidden`; ink via `currentColor` (`--primary` for brand, blue for live). Types `OrbState`, `OrbTone` re-exported.
- `[web/components/activity/ActivityRow.tsx:ActivityRow]({state, title, detail?, detailMono=false, breathing=false, clampTitle?: 2|3, followOpen=false, autoScrollDetail=false, children?, className?})` — one line with `StatusDot`; `children` become the expandable level two (presence = expandable). Internal `StickyScroll` pins to bottom while streaming unless user scrolled up (<30px threshold). Open state = `userOpen ?? followOpen` (a user click wins permanently).
- `[web/components/activity/ActivityStack.tsx:ActivityStack]({children, alignUnderOrb=true, className?})` — `space-y-px` container; `ml-[2px]` aligns mark column under an 18px orb.
- `[web/components/activity/ActivityStack.tsx:ActivityDivider]({label, active=false, className?})` — labelled group break (a divider, not a third fold level).
- `[web/components/activity/ActivityFold.tsx:ActivityFold]({open, children, className?})` — grid-template-rows 0fr/1fr animated disclosure (stays mounted).
- `[web/components/activity/ActivityFold.tsx:FoldCaret]({open})`, `[web/components/activity/ActivityFold.tsx:FOLD_EASE]` — caret and shared `duration-[220ms] ease-[cubic-bezier(0.32,0.72,0,1)]`.
- `[web/components/activity/ActivityDetailGrid.tsx:ActivityDetailGrid]({rows: DetailRow[], className?})`, type `DetailRow {key, value: ReactNode, mono?}`.
- `[web/components/activity/ActivityDetailGrid.tsx:argumentRows](args)` — object -> `DetailRow[]` (mono, JSON-stringifying objects), dropping plumbing args.
- `[web/components/activity/ActivityDetailGrid.tsx:isPlumbingArg](key, value)` — true when value is an absolute path string and key matches `(^|_)(dir|dest|output|workspace|cwd|root)(_|$)`.
- `[web/components/activity/ActivityMark.tsx:ActivityMark]({state, size=12, tone: MarkTone='muted', className?})` — cross-faded `ActivityOrb` (live tone, speed 1.3) when running vs `SettledRing` SVG (ring ratio 0.58) otherwise. `MarkTone = 'muted'|'accent'`.
- `[web/components/activity/StatusDot.tsx:StatusDot]({state, className?})` — 15px mark column with a 5px dot; running = blue + `dt-dot-live`.

## Depends on / used by

Depends on: `@/shared/ui/activity-state`, `@/hooks/usePickerOpen`, `@/vendor/thinking-orbs`, `lucide-react` (`ChevronRight`, `ChevronDown`). CSS utility classes from `app/globals.css`: `dt-breathing-text`, `dt-dot-live`, `dt-detail-in`.

## Invariants
- `ActivityRow` expandability is derived from `children` truthiness; do not pass empty fragments if the row should not expand.
- Status colour mapping: error=`--destructive`, awaiting=`--warning`, running=blue-600/blue-400 (not `--primary`), done=muted. Alpha uses `opacity-*`, never `/NN` modifiers on `var()` colours (compiles to transparent).
- Both `ActivityMark` forms stay mounted and cross-fade; do not convert to conditional rendering.
- Orb animation must freeze while a picker is open (`usePickerOpen`) because `animation-play-state` cannot reach the canvas rAF loop.
- `ActivityHeader` must keep `aria-live="polite"`; the orb is decorative (`aria-hidden`).
- Reduced-motion handling is global in `globals.css`; components need no opt-out.
- `components/` may import `shared/`, never the reverse (state type lives in `shared/`).

## Side Effects
- `ActivityOrb`: canvas animation loop inside `ThinkingOrb` (vendored), paused by picker-open state.
- `ActivityRow.StickyScroll`: two effects that assign `scrollTop` on every render while `stick` and user hasn't scrolled away.
- No network, no storage, no timers owned here.

## Verification
- Run: `npm run typecheck` · `npm run lint` · `npm run architecture:check`
- Related test filenames appear in `web/tests/` (`book-activity.test.ts`, `session-activity.test.ts`, `mastery-path-activity.test.ts`, `partner-channel-activity.test.ts`) via `npm run test:node` / `npm run test:unit`.


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.
