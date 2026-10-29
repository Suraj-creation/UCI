# Web components-research

## Overview

Controlled research configuration and editable outline presentation.

## Key files

This contract owns 2 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/research/ResearchConfigPanel.tsx` | `ResearchConfigPanel` |
| `web/components/research/ResearchOutlineEditor.tsx` | `ResearchOutlineEditor` |

## Interface

- Configuration boundary dependencies: `[web/lib/research-types.ts:DeepResearchFormConfig]`, `[web/lib/research-types.ts:normalizeResearchConfig]`, `[web/lib/research-types.ts:validateResearchConfig]`.

- web/components/research/ResearchConfigPanel.tsx: `[web/components/research/ResearchConfigPanel.tsx:ResearchConfigPanel]` (default export).
- web/components/research/ResearchOutlineEditor.tsx: `[web/components/research/ResearchOutlineEditor.tsx:ResearchOutlineEditor]` (default export) — `ResearchOutlineEditor({ outline: initialOutline, topic, onConfirm, status: externalStatus, }: ResearchOutlineEditorProps)`.

## Depends on / used by

External imports: `lucide-react`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/chat/home/composer-field.tsx`, `web/lib/research-types.ts`.
Observed direct importers: No direct importer found in the eligible JS/TS inventory; framework discovery, dynamic import and asset use are separate mechanisms.

## Invariants

- `[web/components/research/ResearchConfigPanel.tsx:ResearchConfigPanel]` is a controlled default export wrapped in memo. Mode is notes/report/comparison/learning_path; depth is quick/standard/deep/manual; only manual depth reveals subtopic(1–10) and iteration(1–8) sliders.


## Side Effects

- Changes call `onChange` with a copied config. `collapsed === undefined` renders bare content; otherwise the common collapsible section owns its wrapper. This panel performs no network operation itself.


## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

