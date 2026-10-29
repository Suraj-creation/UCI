# Web components-visualize

## Overview

Visualization configuration and artifact rendering, including delegated Manim results.

## Key files

This contract owns 3 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/visualize/VisualizationViewer.tsx` | `VisualizationViewer` |
| `web/components/visualize/VisualizeConfigPanel.tsx` | `VisualizeConfigPanel` |
| `web/components/visualize/svg-theme.css` | Shipped asset/data/configuration; no JS/TS export declaration |

## Interface

- web/components/visualize/VisualizationViewer.tsx: `[web/components/visualize/VisualizationViewer.tsx:VisualizationViewer]` (default export) — `VisualizationViewer({ result, }: { result: VisualizeResult; })`.
- web/components/visualize/VisualizeConfigPanel.tsx: `[web/components/visualize/VisualizeConfigPanel.tsx:VisualizeConfigPanel]` (default export).

## Depends on / used by

External imports: `lucide-react`, `next/dynamic`, `react`, `react-dom`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/Mermaid.tsx`, `web/components/chat/home/composer-field.tsx`, `web/lib/iframe-html.ts`, `web/lib/visualize-types.ts`, `web/lib/visualizers-api.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/app/(workspace)/learning/books/components/blocks/FigureBlock.tsx`, `web/app/(workspace)/learning/books/components/blocks/InteractiveBlock.tsx`.

## Invariants

- `[web/components/visualize/VisualizationViewer.tsx:HtmlRenderer]` and `[web/components/visualize/VisualizationViewer.tsx:PluginIframeRenderer]` accept bridge messages only from their own iframe contentWindow; heights clamp to240–2400px. Iframes allow scripts without allow-same-origin, keeping generated/plugin content in an isolated origin.
- `[web/components/visualize/VisualizationViewer.tsx:sanitizeSvg]` parses XML SVG, strips executable/embedded/event-handler vectors and unsafe links, scopes ids plus URL/href/ARIA references to prevent cross-figure collisions, and returns empty on invalid roots/parser errors.
- Chart rendering accepts strict JSON then bounded JSON-ish key/quote/trailing-comma normalization, lazy-loads Chart.js and destroys the previous chart on config change/unmount. This is not arbitrary JavaScript evaluation.


## Side Effects

- HTML rendering assigns srcdoc, listens for iframe prompt/height events, dispatches dt:visualize-prompt to the composer and can open a sandboxed Blob wrapper, revoking both URLs after60seconds. Plugin rendering posts the declared payload/presentation/interaction envelope on load. Chart/canvas and SVG DOM updates belong to their renderer lifetimes.


- `web/components/visualize/VisualizationViewer.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`, `URL.createObjectURL`, `window.open`, `setTimeout`, `URL.revokeObjectURL`, `document.addEventListener`, `document.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

