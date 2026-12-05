# Web components-quiz

## Staged voice question boundary (2026-11-02)

Spoken questions use the existing Little Aven thread, controller and guarded I2
admission. They do not become same-turn quiz/card replies or create a second
history. The adapter freezes the original source and actual audio mode before
retention; observed ledger-owned turns use I2's retirement identity. Existing
ordinary follow-up, card-reply, depth and recorder behavior remain unchanged.
Home's Interactive controls use these same ports. Explicit transcript-to-text
recovery prepares and hydrates the original source thread before creating a new
typed I2 request; pending or uncertain handoffs cannot be resent.

## Overview

Quiz configuration/viewing and contextual follow-up conversation surfaces.

### Follow-up input acceptance (I2, 2026-10-31)

`FollowupChatComposer` propagates actual boolean/async submission acceptance.
Registered retention opts into busy new-question capture and bypasses same-turn
card reply routing. The full config/reference/model payload and first-answer
images are assembled before capture; an optimistic bubble alone does not prove
those images reached persistence. Without the handler, existing busy/card paths
remain available. Attached media cannot be silently consumed as a text card
reply: the draft is retained and a visible refusal explains the limitation.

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

### Tutor replies as units, nesting and breadcrumb (PR2, spec/egm/design_draft.md TP3.3)

When the Living Document is available, interactive tutor answers render comparison tool results through the shared paired evidence card. Exact citation links use the tutor message's own turn and events. Questioning the comparison prefills that tutor thread's composer through its existing prefill bridge.

- **Units.** Props `lessonReader`, `onOpenNested` and `onBack` are optional; without them the body renders as before.
  - An assistant reply with `lesson_units` renders through `LessonUnits` (13px) instead of `MarkdownRenderer`, only when `lessonReader` is true and the reply is not streaming.
  - `QuizFollowupContext` keeps `id` and `lessonUnits` on thread messages. They come from `getSession` on hydration and from the DONE metadata (`assistant_message_id`, `lesson_units`) on a live turn, where the content is trimmed to match the stored text.
- **Nesting.**
  - `context.tutorNesting = {depth, crumbs, parentTabId, root}` is set by `SessionViewerPanel`. `depth` is the anchor depth when the server lists the thread, else parent depth + 1.
  - A nested tab opens from an Explore button on a reply unit, or from the "Ask Little Aven" button shown for a selection inside one persisted reply. The panel calls `listExplorations(<tutor session id>)` to reuse an existing child.
  - The body passes `parentSessionId` = the tutor thread's own session id, `sourceMessageId` = the reply's integer id, and, for a unit, `unitContract: "lu1"`, `unitId` and `unitHash`.
  - The local selection handler is a small copy of `ChatWorkspace`'s: mouse, pointer and key triggers only, with no debounced `selectionchange`.
- **Breadcrumb** (`nav` named "Breadcrumb"): Lesson, then each ancestor quote, then this tab's quote, each cut to 40 characters.
  - **Back** appears only when the parent tab is still open.
  - **Return control styling.** Return to lesson retains its visible label in a compact bordered button with a return-arrow icon and a keyboard focus ring.
  - **Return to lesson** finds `[data-chat-message-id="<root.messageId>"]` in the document, then `[data-unit-id="<root.unitId>"]` inside it. It calls `scrollIntoView({block:"center"})` and `focus()` on the unit, or on the message when the unit is missing. The panel stays open. The button is disabled for `off_branch`, `source_deleted` and `ungrounded`.
- **Depth limit.** At depth 3 (`nesting.depth >= 3`) the unit Explore buttons and the selection affordance are not rendered. A server "Exploration depth limit reached" error shows in the existing inline `thread.error` row.
- **Known limits.** `/explorations` lists direct children only, so nested tabs are not restored after a reload (only depth-1 tabs are stored). Return to lesson does nothing when the lesson message is not in the DOM.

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

## I5 renderer and input boundary

A settled committed Little Aven answer notifies the optional tutor observer after
rendering. Persisted identity, canonical completed status and exact content are
independently revalidated before narration. A renderer notification has no speech
authority without an explicit current activation. The ordinary quiz path remains
owned by the follow-up controller.

The composer retains full new-question requests through the optional I2 handler
before clearing input, continues the known child session even during hydration,
and excludes ordinary microphone capture while Quiet owns teaching. Unsupported
surfaces preserve drafts and show a reason; floating ownership is deferred to I6.
Existing ask-user replies retain their same-turn path.
