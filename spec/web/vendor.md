# Web vendor

## Overview

Vendored thinking-orbs canvas animation implementation, presets, color/math helpers and its source license.

## Key files

This contract owns 17 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/vendor/thinking-orbs/LICENSE` | Shipped asset/data/configuration; no JS/TS export declaration |
| `web/vendor/thinking-orbs/ThinkingOrb.tsx` | `ThinkingOrb` |
| `web/vendor/thinking-orbs/engine/braid.ts` | `frameBraid` |
| `web/vendor/thinking-orbs/engine/core.ts` | `Dot`, `Line`, `OrbFrame`, `Projector`, `lerp`, `frac`, `vnoise`, `hashD`, `fibDir`, `angleDelta`, `makeProj`, `Tint`, `paint`, `paintLines`, `finalizeFrame`, `paintFrame`, `radiusScale` |
| `web/vendor/thinking-orbs/engine/index.ts` | Re-export facade |
| `web/vendor/thinking-orbs/engine/lattice.ts` | `frameGlobe`, `frameRubik`, `frameWave` |
| `web/vendor/thinking-orbs/engine/morph.ts` | `frameMorph` |
| `web/vendor/thinking-orbs/engine/orbits.ts` | `frameOrbits` |
| `web/vendor/thinking-orbs/engine/profiles.ts` | `ModeOpts`, `scaleCounts`, `scaleRadii`, `BASE_PROFILES` |
| `web/vendor/thinking-orbs/engine/registry.ts` | `MODE_FRAMES`, `MODE_DRAWS` |
| `web/vendor/thinking-orbs/engine/ribbon.ts` | `frameRibbon` |
| `web/vendor/thinking-orbs/engine/types.ts` | `ModeFrame`, `ModeDraw` |
| `web/vendor/thinking-orbs/engine/web.ts` | `frameWeb` |
| `web/vendor/thinking-orbs/index.ts` | Re-export facade |
| `web/vendor/thinking-orbs/presets.ts` | `ModeKey`, `STATE_TO_MODE`, `Preset`, `PRESETS`, `Resolved`, `resolvePreset` |
| `web/vendor/thinking-orbs/theme.ts` | `useResolvedDark`, `parseTint`, `useResolvedInk`, `useReducedMotion` |
| `web/vendor/thinking-orbs/types.ts` | `OrbState`, `OrbSize`, `OrbTheme`, `ThinkingOrbProps` |

## Interface

- web/vendor/thinking-orbs/ThinkingOrb.tsx: `[web/vendor/thinking-orbs/ThinkingOrb.tsx:ThinkingOrb]` — `ThinkingOrb({ state = 'working', size = 64, theme = 'auto', speed = 1, paused = false, superSample = 1, style, 'aria-label': ariaLabel, ...rest }: ThinkingOrbProps)`.
- web/vendor/thinking-orbs/engine/braid.ts: `[web/vendor/thinking-orbs/engine/braid.ts:frameBraid]`.
- web/vendor/thinking-orbs/engine/core.ts: `[web/vendor/thinking-orbs/engine/core.ts:Dot]`; `[web/vendor/thinking-orbs/engine/core.ts:Line]`; `[web/vendor/thinking-orbs/engine/core.ts:OrbFrame]`; `[web/vendor/thinking-orbs/engine/core.ts:Projector]`; `[web/vendor/thinking-orbs/engine/core.ts:lerp]` — `lerp(a: number, b: number, f: number): number`; `[web/vendor/thinking-orbs/engine/core.ts:frac]` — `frac(x: number): number`; `[web/vendor/thinking-orbs/engine/core.ts:vnoise]` — `vnoise(x: number, y: number): number`; `[web/vendor/thinking-orbs/engine/core.ts:hashD]` — `hashD(a: number, b: number): number`; `[web/vendor/thinking-orbs/engine/core.ts:fibDir]` — `fibDir(i: number, n: number): [number, number, number]`; `[web/vendor/thinking-orbs/engine/core.ts:angleDelta]` — `angleDelta(a: number, b: number): number`; `[web/vendor/thinking-orbs/engine/core.ts:makeProj]` — `makeProj(yaw: number, tilt: number, cx: number, cy: number, scale: number): Projector`; `[web/vendor/thinking-orbs/engine/core.ts:Tint]`; `[web/vendor/thinking-orbs/engine/core.ts:paint]` — `paint(ctx: CanvasRenderingContext2D, dots: Dot[], dark: boolean, rMin = 0.3, tint?: Tint): void`; `[web/vendor/thinking-orbs/engine/core.ts:paintLines]` — `paintLines(ctx: CanvasRenderingContext2D, lines: Line[], dark: boolean, tint?: Tint): void`; `[web/vendor/thinking-orbs/engine/core.ts:finalizeFrame]` — `finalizeFrame(dots: Dot[], lines: Line[], rMin = 0.3): OrbFrame`; `[web/vendor/thinking-orbs/engine/core.ts:paintFrame]` — `paintFrame(ctx: CanvasRenderingContext2D, frame: OrbFrame, dark: boolean, tint?: Tint): void`; `[web/vendor/thinking-orbs/engine/core.ts:radiusScale]` — `radiusScale(size: number, pow: number): number`.
- `web/vendor/thinking-orbs/engine/index.ts` forwards `export { MODE_FRAMES, MODE_DRAWS } from './registry';`; `export { resolvePreset, STATE_TO_MODE, type ModeKey, type Resolved } from '../presets';`; `export type { Dot, Line, OrbFrame, ModeFrame, ModeDraw } from './types';`; `export type { ModeOpts } from './profiles';`; `export type { OrbState, OrbSize } from '../types';`; `export { finalizeFrame, paintFrame, paint, paintLines, radiusScale, makeProj } from './core';`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/vendor/thinking-orbs/engine/registry.ts:MODE_FRAMES]`, `[web/vendor/thinking-orbs/engine/registry.ts:MODE_DRAWS]`, `[web/vendor/thinking-orbs/presets.ts:resolvePreset]`, `[web/vendor/thinking-orbs/presets.ts:STATE_TO_MODE]`, `[web/vendor/thinking-orbs/presets.ts:ModeKey]`, `[web/vendor/thinking-orbs/presets.ts:Resolved]`, `[web/vendor/thinking-orbs/engine/core.ts:Dot]`, `[web/vendor/thinking-orbs/engine/core.ts:Line]`, `[web/vendor/thinking-orbs/engine/core.ts:OrbFrame]`, `[web/vendor/thinking-orbs/engine/types.ts:ModeFrame]`, `[web/vendor/thinking-orbs/engine/types.ts:ModeDraw]`, `[web/vendor/thinking-orbs/engine/profiles.ts:ModeOpts]`, `[web/vendor/thinking-orbs/types.ts:OrbState]`, `[web/vendor/thinking-orbs/types.ts:OrbSize]`, `[web/vendor/thinking-orbs/engine/core.ts:finalizeFrame]`, `[web/vendor/thinking-orbs/engine/core.ts:paintFrame]`, `[web/vendor/thinking-orbs/engine/core.ts:paint]`, `[web/vendor/thinking-orbs/engine/core.ts:paintLines]`, `[web/vendor/thinking-orbs/engine/core.ts:radiusScale]`, `[web/vendor/thinking-orbs/engine/core.ts:makeProj]`.
- web/vendor/thinking-orbs/engine/lattice.ts: `[web/vendor/thinking-orbs/engine/lattice.ts:frameGlobe]`; `[web/vendor/thinking-orbs/engine/lattice.ts:frameRubik]`; `[web/vendor/thinking-orbs/engine/lattice.ts:frameWave]`.
- web/vendor/thinking-orbs/engine/morph.ts: `[web/vendor/thinking-orbs/engine/morph.ts:frameMorph]`.
- web/vendor/thinking-orbs/engine/orbits.ts: `[web/vendor/thinking-orbs/engine/orbits.ts:frameOrbits]`.
- web/vendor/thinking-orbs/engine/profiles.ts: `[web/vendor/thinking-orbs/engine/profiles.ts:ModeOpts]`; `[web/vendor/thinking-orbs/engine/profiles.ts:scaleCounts]` — `scaleCounts(opts: ModeOpts, scale: number): ModeOpts`; `[web/vendor/thinking-orbs/engine/profiles.ts:scaleRadii]` — `scaleRadii(opts: ModeOpts, scale: number): ModeOpts`; `[web/vendor/thinking-orbs/engine/profiles.ts:BASE_PROFILES]`.
- web/vendor/thinking-orbs/engine/registry.ts: `[web/vendor/thinking-orbs/engine/registry.ts:MODE_FRAMES]`; `[web/vendor/thinking-orbs/engine/registry.ts:MODE_DRAWS]`.
- web/vendor/thinking-orbs/engine/ribbon.ts: `[web/vendor/thinking-orbs/engine/ribbon.ts:frameRibbon]`.
- web/vendor/thinking-orbs/engine/types.ts: `[web/vendor/thinking-orbs/engine/types.ts:ModeFrame]`; `[web/vendor/thinking-orbs/engine/types.ts:ModeDraw]`.
- `web/vendor/thinking-orbs/engine/types.ts` forwards `export type { Dot, Line, OrbFrame, Tint } from './core';`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/vendor/thinking-orbs/engine/core.ts:Dot]`, `[web/vendor/thinking-orbs/engine/core.ts:Line]`, `[web/vendor/thinking-orbs/engine/core.ts:OrbFrame]`, `[web/vendor/thinking-orbs/engine/core.ts:Tint]`.
- web/vendor/thinking-orbs/engine/web.ts: `[web/vendor/thinking-orbs/engine/web.ts:frameWeb]`.
- `web/vendor/thinking-orbs/index.ts` forwards `export { ThinkingOrb } from './ThinkingOrb';`; `export type { ThinkingOrbProps, OrbState, OrbSize, OrbTheme } from './types';`; `export { resolvePreset, STATE_TO_MODE, type ModeKey, type Resolved } from './presets';`; `export { MODE_DRAWS } from './engine/registry';`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/vendor/thinking-orbs/ThinkingOrb.tsx:ThinkingOrb]`, `[web/vendor/thinking-orbs/types.ts:ThinkingOrbProps]`, `[web/vendor/thinking-orbs/types.ts:OrbState]`, `[web/vendor/thinking-orbs/types.ts:OrbSize]`, `[web/vendor/thinking-orbs/types.ts:OrbTheme]`, `[web/vendor/thinking-orbs/presets.ts:resolvePreset]`, `[web/vendor/thinking-orbs/presets.ts:STATE_TO_MODE]`, `[web/vendor/thinking-orbs/presets.ts:ModeKey]`, `[web/vendor/thinking-orbs/presets.ts:Resolved]`, `[web/vendor/thinking-orbs/engine/registry.ts:MODE_DRAWS]`.
- web/vendor/thinking-orbs/presets.ts: `[web/vendor/thinking-orbs/presets.ts:ModeKey]`; `[web/vendor/thinking-orbs/presets.ts:STATE_TO_MODE]`; `[web/vendor/thinking-orbs/presets.ts:Preset]`; `[web/vendor/thinking-orbs/presets.ts:PRESETS]`; `[web/vendor/thinking-orbs/presets.ts:Resolved]`; `[web/vendor/thinking-orbs/presets.ts:resolvePreset]` — `resolvePreset(state: OrbState, size: OrbSize): Resolved`.
- web/vendor/thinking-orbs/theme.ts: `[web/vendor/thinking-orbs/theme.ts:useResolvedDark]` — `useResolvedDark(theme: OrbTheme, hostRef: RefObject<Element | null>): boolean`; `[web/vendor/thinking-orbs/theme.ts:parseTint]` — `parseTint(color: string | undefined): Tint | undefined`; `[web/vendor/thinking-orbs/theme.ts:useResolvedInk]` — `useResolvedInk(hostRef: RefObject<Element | null>): string | undefined`; `[web/vendor/thinking-orbs/theme.ts:useReducedMotion]` — `useReducedMotion(): boolean`.
- web/vendor/thinking-orbs/types.ts: `[web/vendor/thinking-orbs/types.ts:OrbState]`; `[web/vendor/thinking-orbs/types.ts:OrbSize]`; `[web/vendor/thinking-orbs/types.ts:OrbTheme]`; `[web/vendor/thinking-orbs/types.ts:ThinkingOrbProps]`.

## Depends on / used by

External imports: `react`.
Cross-contract implementation dependencies: None declared by import statements.
Observed direct importers: `web/components/activity/ActivityOrb.tsx`, `web/lib/book-activity.ts`.

## Invariants

- `[web/vendor/thinking-orbs/ThinkingOrb.tsx:ThinkingOrb]` draws one frame even when paused/offscreen; reduced-motion draws deterministic time0.6 once. Each instance uses performance.now with preset speed but pauses rAF when hidden/offscreen or explicitly paused.
- Canvas bitmap DPR is min(2,devicePixelRatio)*superSample. `[web/vendor/thinking-orbs/presets.ts:resolvePreset]` caches each state/size resolved draw profile, scaling counts/radii then applying extras. Nine named states map to nine modes with20/64px presets.
- The vendored index records upstream commit/license and local tint, computed-color and supersampling changes; resynchronizing must preserve or deliberately revise those changes.


## Side Effects

- ThinkingOrb writes canvas dimensions/context transforms/frames, owns rAF, IntersectionObserver and visibility listener, and cleans all on effect disposal. Theme hooks observe media/theme changes. Preset resolution mutates only its module cache.

- `web/vendor/thinking-orbs/ThinkingOrb.tsx`: explicit calls to `requestAnimationFrame`, `cancelAnimationFrame`, `document.addEventListener`, `document.removeEventListener`.
- `web/vendor/thinking-orbs/theme.ts`: explicit calls to `mq?.addEventListener`, `mq?.removeEventListener`, `mq.addEventListener`, `mq.removeEventListener`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.
