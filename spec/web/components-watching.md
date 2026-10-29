# Web components-watching

## Overview

Video browsing and mark presentation integrated with the unified reading/learning surfaces.

## Key files

This contract owns 2 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/watching/WatchingBrowser.tsx` | `WatchingBrowser` |
| `web/components/watching/WatchingMarksPanel.tsx` | `WatchingMarksPanel` |

## Interface

- Domain projection dependencies: `[web/lib/video-learning-marks.ts:filterMarks]`, `[web/lib/video-learning-marks.ts:markCoversTime]`, `[web/lib/video-learning-marks.ts:formatMarkRange]`.

- web/components/watching/WatchingBrowser.tsx: `[web/components/watching/WatchingBrowser.tsx:WatchingBrowser]` — `WatchingBrowser({ onDismiss, canDismiss, onSelectUrl, }: { onDismiss(): void canDismiss: boolean onSelectUrl(url: string): void })`.
- web/components/watching/WatchingMarksPanel.tsx: `[web/components/watching/WatchingMarksPanel.tsx:WatchingMarksPanel]` — `WatchingMarksPanel({ marks, suggestions, currentTime = 0, error = null, busy = false, onSeek, onDelete, onReview, onSaveSuggestion, onDismissSuggestion, }: { marks: VideoLearningMark[]; suggestions: VideoMarkSuggestion[]; currentTime?: number; error?: string | null; busy?: boolean; onSeek(seconds: number): void; onDelete(markId: string): void; onReview(mark: VideoLearningMark): void; onSaveSuggestion(suggestion: VideoMarkSuggestion): void; onDismissSuggestion?(suggestion: VideoMarkSuggestion): void; })`.

## Depends on / used by

External imports: `lucide-react`, `react`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/learning/LearningCard.tsx`, `web/components/learning/LearningShell.tsx`, `web/hooks/useAuthStatus.ts`, `web/lib/video-learning-api.ts`, `web/lib/video-learning-marks.ts`, `web/lib/workspace-scope.ts`, `web/shared/storage/index.ts`.
Observed direct importers: `web/components/reading/library/AddMaterialsDialog.tsx`.

## Invariants

- `[web/components/watching/WatchingMarksPanel.tsx:WatchingMarksPanel]` filters marks by all/key_point/question/review, highlights the mark covering current time and displays the unreviewed review action only for review marks without reviewed_at. Suggested marks remain separate until callers save them.


## Side Effects

- The mark panel owns only local filter state and invokes supplied seek/delete/review/save/dismiss callbacks. The caller owns player seeking/persistence; busy disables mutation actions. WatchingBrowser's actual imported API calls and event sites are listed below.


- `web/components/watching/WatchingBrowser.tsx`: explicit calls to `browserStorage.readRaw`, `requestAnimationFrame`, `browserStorage.writeRaw`, `browserStorage.removeRaw`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

