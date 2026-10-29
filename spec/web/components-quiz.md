# Web components-quiz

## Overview

Quiz configuration/viewing and contextual follow-up conversation surfaces.

## Key files

This contract owns 4 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/components/quiz/FollowupChatComposer.tsx` | Re-export facade |
| `web/components/quiz/QuizConfigPanel.tsx` | `QuizConfigPanel` |
| `web/components/quiz/QuizFollowupTabBody.tsx` | `QuizFollowupTabBody` |
| `web/components/quiz/QuizViewer.tsx` | `QuizViewer` |

## Interface

- Follow-up state dependencies: `[web/context/QuizFollowupContext.tsx:useFollowupThread]`, `[web/context/QuizFollowupContext.tsx:useQuizFollowupController]`.

- `web/components/quiz/FollowupChatComposer.tsx` forwards `export type { FollowupChatComposerProps };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.
- web/components/quiz/QuizConfigPanel.tsx: `[web/components/quiz/QuizConfigPanel.tsx:QuizConfigPanel]` (default export).
- web/components/quiz/QuizFollowupTabBody.tsx: `[web/components/quiz/QuizFollowupTabBody.tsx:QuizFollowupTabBody]` (default export) — `QuizFollowupTabBody({ context, }: QuizFollowupTabBodyProps)`.
- web/components/quiz/QuizViewer.tsx: `[web/components/quiz/QuizViewer.tsx:QuizViewer]` (default export) — `QuizViewer({ questions, sessionId, turnId, language = "en", }: QuizViewerProps)`.

### Anchor-state banner (PR1)

`QuizFollowupTabBody` shows a one-line banner for each `anchorState`:
- `source_deleted` / `ungrounded`: the composer is removed, so the thread is read-only.
- `off_branch`: the composer stays.
- `source_unverified`, or the store cannot ground anchors: the PocketBase note.

## Depends on / used by

External imports: `lucide-react`, `react`, `react-dom`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/chat/home/AskUserOptions.tsx`, `web/components/chat/home/StandaloneComposer.tsx`, `web/components/chat/home/composer-field.tsx`, `web/components/common/MarkdownRenderer.tsx`, `web/components/space/question-bank/CategoryMenu.tsx`, `web/context/QuizFollowupContext.tsx`, `web/features/chat/trace/index.ts`, `web/hooks/useSmoothStreamText.ts`, `web/lib/api.ts`, `web/lib/ask-user-state.ts`, `web/lib/notebook-api.ts`, `web/lib/quiz-judge.ts`, `web/lib/quiz-question-type.ts`, `web/lib/quiz-types.ts`, `web/lib/random-uuid.ts`, `web/lib/selection-tutor.ts`, `web/lib/session-api.ts`, `web/shared/ui/Tooltip.tsx`.
Observed direct importers: `web/components/chat/home/SessionViewerPanel.tsx`.

## Invariants

- `[web/components/quiz/QuizFollowupTabBody.tsx:QuizFollowupTabBody]` stores threads in QuizFollowupProvider, keyed by question, so tab closure does not destroy them. It hydrates a persisted follow-up session only when the local thread/session is empty, ignores cancelled results and hides system messages from the transcript.
- Auto-follow writes scrollTop in layout phase while within80px of the bottom, avoiding competing smooth-scroll animations. Context cards distinguish selected-text tutoring from quiz question/answer/judgment.


## Side Effects

- Follow-up tab reads a prior session, invokes provider thread hydration, updates scroll/follow refs and delegates sends/replies to the provider/composer. Quiz rendering/judging APIs remain the imported clients' boundaries.


- `web/components/quiz/QuizConfigPanel.tsx`: explicit calls to `document.addEventListener`, `window.addEventListener`, `document.removeEventListener`, `window.removeEventListener`.
- `web/components/quiz/QuizViewer.tsx`: explicit calls to `handle.close`, `existing.close`, `URL.createObjectURL`, `URL.revokeObjectURL`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.

