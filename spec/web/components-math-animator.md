# components/math-animator

## Overview
Single-component package that renders the result of the backend `math_animator` capability (Manim image/video render) inside a chat message or a visualization panel. It is purely presentational: it receives an already-extracted `MathAnimatorResult` (see `web/lib/math-animator-types.ts`, produced by `extractMathAnimatorResult`) and plays/inspects the artifacts.

UI role: an embedded card with (a) `<video controls>` per `artifacts` entry of `type === "video"`, (b) a grid of image thumbnails with a click-to-fullscreen overlay for `type === "image"`, and (c) a collapsible `<details>` "View Manim Code" showing `result.code.content`.

Which pages use it: not routed directly. It is lazy-loaded (`next/dynamic`) by `web/features/chat/messages/ChatMessageList.tsx` (chat transcript, ~line 123) and by `web/components/visualize/VisualizationViewer.tsx` (when the visualize capability routes to Manim via `render_type`). It therefore appears on every chat/workspace page that renders assistant messages.

State/data flow: props -> `useMemo` split of `result.artifacts` into `images`/`videos` -> `resolveAssetUrl` (absolute http(s) URLs pass through; relative ones go through `apiUrl` so they hit the backend origin) -> `<video>/<img>` `src`. The only local state is `fullscreenUrl`.

## Key files

- `web/components/math-animator/MathAnimatorViewer.tsx`.

## Interface

- Result boundary dependencies: `[web/lib/math-animator-types.ts:MathAnimatorResult]`, `[web/lib/math-animator-types.ts:extractMathAnimatorResult]`.
- `[web/components/math-animator/MathAnimatorViewer.tsx:MathAnimatorViewer]` default export; props `{ result: MathAnimatorResult }` (type from `@/lib/math-animator-types`: `response`, `output_mode`, `code{language,content}`, `artifacts[]`, `timings`, `render{...}`, optional `summary`).
- `[web/components/math-animator/MathAnimatorViewer.tsx:resolveAssetUrl]` (inner closure) maps an artifact URL to an absolute URL via `apiUrl`.
- `[web/components/math-animator/MathAnimatorViewer.tsx:Header]` (inner helper, props `icon`, `title`) section header used for "Video Output" / "Image Output".

## Invariants
- Artifact `type` is the only discriminator: `"image"` and `"video"` are rendered; any other type is silently ignored.
- Relative artifact URLs must go through `apiUrl`; never render a raw relative URL (it would resolve against the Next origin, not the backend).
- Wheel handling: a non-passive `wheel` listener on the root forwards vertical scroll to the nearest chat scroll root (`[data-chat-scroll-root='true']`, else the first scrollable ancestor), unless the event target is inside a child that can still scroll in that direction (e.g. the code `<pre>`). The listener is removed on unmount; do not make it passive, or video/code scrolling will trap the chat scroll.
- All visible strings go through `t()` (react-i18next); parity is enforced by `npm run i18n:check`.

## Side Effects
- Adds/removes a DOM `wheel` listener (`{ passive: false }`) on the root element; calls `preventDefault` and `scrollBy` on the chat scroll container.
- No fetch calls itself; the browser fetches video/image bytes from the backend asset URLs produced by `apiUrl(url)`.
- No storage, timers or global state.

## Depends on / used by
- Depends on: `@/lib/api` (`apiUrl`), `@/lib/math-animator-types`, `react-i18next`, `lucide-react`.
- Used by: `features/chat/messages/ChatMessageList.tsx`, `components/visualize/VisualizationViewer.tsx` (both lazy).

## Verification
- Run: `npm run test:unit` (related filename: `tests/visualize/VisualizationViewer.spec.tsx`)
- Run: `npm run typecheck && npm run lint && npm run i18n:check`


- Static review: current source declarations, imports and complete Key files inventory checked; proposed commands above were **not executed**. Working directory is `web/`. Listed test names establish layout only, not behavioral coverage.
