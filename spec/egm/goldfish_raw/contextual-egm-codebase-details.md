# Codebase accuracy and reuse review (brainstorm)

Reviewer: egm-codebase-details (Sonnet, high effort). Raw report, saved verbatim as returned (2026-10-30). Everything is "verified in code" unless marked "assumption". Paths are under the repository root.

## Bottom line
The anchored hypothesis mostly holds, and most of the work already exists. Three claims are wrong or hide a cost:
1. Selection inside Little Aven replies already works (Challenge 1 answer).
2. At depth 3 today the menu silently vanishes, which is exactly the "feels broken" case.
3. The popover is not cleanly reusable: its annotation tool row is unconditional, and source-text tests pin the files.

## Part 1: fact check of the context file

1. Home chat selection: CONFIRMED, incomplete.
- Handler at web/features/chat/components/ChatWorkspace.tsx:1699-1766. Mouseup, pointerup and keyup are wired at 2647-2649. The debounced (150 ms) selectionchange effect is at 1770-1791. One button at 2737-2752. openSelectionTutor is at 1793-1807.
- Missing from the context: it fires for any message role, including user messages (1727-1762 only copies the role). There is no lesson-mode or workspace-mode gate. A new flag must be added deliberately here.
- The button size is hard-coded at 118x38 (1747-1748). The click clears the selection (1806). The reader deliberately does the opposite.

2. Side panel and duplicate-thread rule: CONFIRMED, incomplete.
- The thread key is the normalized quote (first 500 characters), source message id and unit id: selection-tutor.ts:73-95, SessionViewerPanel.tsx:576-581, 650. The action is not part of the key.
- With `explorations` off, `rows` stays empty (SessionViewerPanel.tsx:543). There is then no server-side lookup. Only the client tab id is deterministic (selection-tutor.ts:38-51).
- A prefix collision is possible. Two different long selections sharing the same first 500 characters map to one thread (selection-tutor.ts:85-88, explorations.py:174). This is minor.
- The list holds direct children only (explorations.py:213-218). Nested tabs are not restored after a reload (SessionViewerPanel.tsx:771).

3. Depth limit and anchor: CONFIRMED, location imprecise.
- The limit is enforced in `build_exploration_anchor` (explorations.py:28, 164-169). request_preparer.py:722-745 only calls it.
- It is skipped entirely when the `explorations` flag is off (164).
- The anchor is written once, because a thread that already has one returns None (164). Unit fields are kept only if `unit_matches_source` passes (181-195).
- The client mirrors the limit as MAX_EXPLORATION_DEPTH=3 (QuizFollowupTabBody.tsx:58).

4. Lesson units: CONFIRMED, incomplete.
- Kinds match: lesson-units.ts:18-26 and units.py:127-182.
- Units also attach to Little Aven replies when the reader flag is on (explorations.py:44-69, `tutor=True`), and the tab renders them via LessonUnits (QuizFollowupTabBody.tsx:621-629). "Lesson-mode only" holds only for Home chat (ChatWorkspace.tsx:337).
- Units are character spans of the Markdown source. A DOM selection has no unit identity. Free selection therefore has no structural type except what the DOM shows (for example `.katex`).
- Section units group heading, paragraph and formula (lesson-units.ts:265-266). So "structural kind" is coarser than "what the component is".

5. Reader popover: CONFIRMED, with a correction.
- AnnotationPopover.tsx is 408 lines.
- The AI chip row is at 222-247 (three inline chips, rest behind ⋯, constants at 49). Edge clamping is at 125-142 (desktop only, prefers above, flips below). The mobile sheet with drag-to-close is at 304-335 and 101-123.
- Correction: the swatches and annotation tools (172-220) render unconditionally. `aiActions` only adds a second row, so the chip row cannot be used alone today. The dialog label "Annotate selection" is hard-coded (309, 342). There is no focus move into the popover and no arrow-key navigation.
- ReadingExtensionBar is NOT coupled to the popover. ReaderPane mounts it separately (ReaderPane.tsx:1198). Selection gating lives at ReadingExtensionBar.tsx:211. The coupling is through ReaderPane's `selection` and `popoverOpen` state (ReaderPane.tsx:204-226, 1302-1315). The claimed `requires: ["selection"]` declaration is not in that file (not found by grep).
- The fixed bug is real (ReaderPane.tsx:205-213): dismiss closes only the popover and keeps the selection (1312-1314).
- Existing precedent for a fixed prompt list: web/lib/reading-passage-prompts.ts:85-115 (explain, translate, guide).

6. Markdown and KaTeX: CONFIRMED, but the context overstates the problem.
- The duplicated MathML+HTML text is already handled. `textFromDomSelection` (selection-tutor.ts:126-174) returns the whole formula's TeX (`$$..$$` or `$..$`) when the selection sits inside one formula (139-147). For multi-node selections it replaces each `.katex` with its TeX (149-171). Both Home (ChatWorkspace.tsx:1716) and the tutor body (QuizFollowupTabBody.tsx:225) already use it.
- The server accepts equivalent delimiters (`_turn_runtime_shared.py:1244-1303`).
- The remaining gap is a selection that starts or ends mid-formula (the multi-node branch covers it, but I found no test for it). Only selection-tutor.test.ts mentions KaTeX.
- The renderer passes rehype-katex without options (RichMarkdownRenderer.tsx:713), so the default htmlAndMathml output applies (assumption on library default).
- Mermaid: not checked.

7. Themes and tokens: CONFIRMED.
- globals.css:91 (:root cream), 127 (.dark), 166 (.theme-snow), 203 (.theme-glass). Status tokens at 113-121 and per theme.
- Tokens hold whole colour values. Glass surfaces are rgba (227, 230, 233).
- The mapping file is web/tailwind.config.js, not `*.config.*`. Only success, warning and info have `-surface` variants (90-104). The `alpha()` helper at line 15 uses color-mix.
- New role tokens need an entry per theme in globals.css plus a tailwind entry. Existing components use `bg-[var(--x)]` directly, so a tailwind mapping is optional.

8. Flags: CONFIRMED, with a trap.
- runtime_settings.py:44, 1535-1538, exposed at sessions.py:56-67.
- `lesson_flags()` iterates the defaults, so a fourth key is read automatically. But the capabilities response model `LessonExperienceFlags` is hand-written (sessions.py:42-45). A new key would be silently dropped from `GET /api/sessions/capabilities` unless added there, and the web capability type would need it too. Major if missed.

9. Prior decisions: CONFIRMED. design_draft.md:92 (Non-Goals), 392 (TP3), 768 (TP12), 817 (A1), 828 and 95 (A2, 4 of 6), 875 (A15). Note TP3 is marked "[Proposed]". The spike evidence is in spec/egm/spike_report.md:48.

## Part 2: the path a selection takes today
1. ChatWorkspace.tsx:1699-1766 builds `selectionTutorPrompt` (text, message id, message text, role, position).
2. The click calls `viewerPanelRef.current.openSelectionTutorTab(ctx, language)` (1795). SessionViewerPanel.tsx:716 delegates to `openTutorTab` (636-715).
3. `openTutorTab` looks up existing children (643-656), with a 3-second-style bounded wait fallback (688-690). `buildSelectionTutorTab` builds the tab (566-630), with `questionKey` from selection-tutor.ts:38.
4. Opening a tab sends nothing. The empty state says "Ask anything about the selected text" (QuizFollowupTabBody.tsx:451-457). A turn starts only when the learner types in the composer.
5. FollowupChatComposer.tsx:102-103 calls `buildSelectionTutorConfig` (selection-tutor.ts:53-70) on every turn. QuizFollowupContext.tsx:497-569 then sends `start_turn` with `selection_tutor_context` and `capability: "chat"`. There is no session id on the first turn.
6. Server: request_preparer.py:670-745. It runs `_extract_selection_tutor_context`, then `_resolve_selection_tutor_context` (re-reads the authoritative source message and checks grounding: `_turn_runtime_shared.py:1306-1352`). Then it validates the parent, sets `session_kind=selection_tutor`, and calls `build_exploration_anchor`. The child session is created at that first turn.
7. executor.py:528-533 formats the system context (`_format_selection_tutor_context`, `_turn_runtime_shared.py:1515-1571`). The source passage is per-turn context and is not stored in history (executor.py:535-538). History is the child's own messages (executor.py:566). There are no tools (executor.py:962). No memory or journal is used (503, 579).
8. The reply renders in `AssistantThreadMessage` (QuizFollowupTabBody.tsx:550-644), which is MarkdownRenderer or LessonUnits.

## Part 3: specific questions

A. Where an "action" field enters.
- Client: add `action?: string` to `SelectionTutorContext` (selection-tutor.ts:6-16) and to `buildSelectionTutorConfig` (53-70). Do NOT add it to `selectionTutorKey`, so all actions share one tab.
- The wire is free-form: the turn-protocol contract types the field as an open dict (web/contracts/generated/turn-protocol.ts:86-88). Python passes it through (turn_request.py:18). I expect no protocol regeneration (assumption).
- Server: `_extract_selection_tutor_context` (`_turn_runtime_shared.py:1170-1206`) drops unknown keys, and it runs twice (request_preparer.py:672, executor.py:264). Allow-list the action there against a fixed enum and add an instruction line in `_format_selection_tutor_context`. This is the single choke point, so the "server-checked list" costs about one function. An unknown action should fall back to plain text or be rejected (a decision for the owner).
- A turn also needs visible user content, since the user bubble shows `message.content` (QuizFollowupTabBody.tsx:461-467). Use a localized label such as "Simplify this". Whether to store the action as message metadata is an assumption I did not verify.
- Auto-send: sending is only available through `controller.sendMessage` (QuizFollowupContext.tsx:497). A menu click must call it after the tab is placed and hydrated. That sequencing is new work.

B. Do several actions on one passage share a child session? Yes, if the selection text is identical. The key has no action (selection-tutor.ts:38-51), the lookup matches only on source id, quote and unit (73-95), and `build_exploration_anchor` returns None once an anchor exists (explorations.py:164). Each action is a new turn in the same child, and later turns see earlier answers as history (executor.py:566). Two risks:
- Clicking a second action while the first streams is dropped silently (QuizFollowupContext.tsx:503, `if (current.isStreaming) return`).
- A slightly different selection of the same paragraph opens a different child. That is how it works today.
- Because the child is created on the first turn, a second action before the session id is known would need the same guard.

C. Depth 3 today.
- Tabs are depth 1 to 3. `canNest` requires `nesting.depth < 3` (QuizFollowupTabBody.tsx:174-180).
- At depth 3 the selection button simply never appears (`handleSelection` exits when `!canNest`, lines 214-224). Unit explore buttons also vanish (`onExploreUnit` undefined at 486-495, LessonUnits.tsx:174). No message is shown.
- If a stale client gets through, the server raises "Exploration depth limit reached" (explorations.py:169), and it surfaces as a thread error (QuizFollowupTabBody.tsx:503).
- "Return to lesson" and Back already exist (303-335), but they are not tied to the limit.
- A graceful boundary therefore needs: a visible limit state in the tutor body, wording, and an action that routes back to the parent tab. The pieces exist, but no UI states the limit.

D. Does selection inside Little Aven replies already work? Yes. QuizFollowupTabBody.tsx:203-245 (handler), 365-367 (events) and 513-530 (button) give the same single "Ask Little Aven" button, scoped to persisted replies via `[data-tutor-message-index]` and a positive integer message id (184, 589). Limits:
- No selectionchange listener, so touch long-press and keyboard selection do not trigger it (only mouseup, pointerup and keyup).
- It is gated by `canNest` and by `readOnly` for deleted or ungrounded sources.
- It is a copy of the Home handler. A unified menu should replace both, not add a third.

E. Reuse and coupling of the reader popover. If extracted, these are touched:
- AnnotationPopover.tsx (split the tool row from the body).
- ReaderPane.tsx:814-849 (`aiActions`), 1302-1315.
- Tests: reading-selection-sheet.spec.tsx, reading-toolbar-selection.spec.tsx, reading-citation-capture.test.ts:20 and reading-extensions.test.ts:7, 33.
- The last two read source text (assumption: they assert on file contents), so a move or rename can break them without a behaviour change.
- ReadingExtensionBar is not touched.

F. Theme tokens. See item 7. Role tokens would be a new set per theme, in both globals.css and optionally tailwind.config.js. Cream, snow and dark use hex. Glass needs rgba surfaces. Glass is also grouped with `.dark` at globals.css:284-285 (what that rule does I did not read).

## Part 4: the six challenges (where code decides)
1. Extend the tutor, not a second one. The path is already generic enough: passage, source message, unit and anchor flow through one context object, and one server choke point. The one real gap is that nothing sends a turn from a menu click. The anchored floating surface needs no second conversation state if it renders from the same `useFollowupThread(questionKey)` that the tab uses (QuizFollowupTabBody.tsx:90). A second state store would duplicate it. Verdict: extend. Do not build a parallel tutor.
2. One thread per passage. Feasible for identical selections (B). The latest answer versus full history in a floating surface is a UI decision with no code constraint: the thread is a flat list (QuizFollowupTabBody.tsx:460). Two passages in one message are separate threads, because the key includes the quote. Tab restore works for direct children only (SessionViewerPanel.tsx:732-763).
3. Depth limit. Code facts above (C). Continuing in the current thread is technically possible, since `canNest` could instead route to the same child, but it would break the "anchor written once" rule (explorations.py:164) because the new passage would not be anchored. The graceful-boundary option is cheaper and consistent with the architecture.
4. Is the colour system semantic? Code evidence supports Layer A only for Lesson units (structural kinds, lesson mode only, character spans: lesson-units.ts:18-26). Free selections and non-lesson replies have no role information. Spike evidence (spike_report.md:48) shows model marks under-mark. Layer B has no source of truth in the current code. I found none. Recommendation: defer all colour work except what a structural kind can drive.
5. Feel. Code gives these concrete interaction facts: the Home button clears the selection on click (ChatWorkspace.tsx:1806); the reader popover keeps it for toolbar clicks (ReaderPane.tsx:1312-1314); the Home button is one fixed 118x38 box with no keyboard path beyond Tab; the popover has Escape and outside-pointerdown dismissal but no focus move (AnnotationPopover.tsx:144-162); mobile has a sheet only in the reader (304-335), while Home has selectionchange for touch (ChatWorkspace.tsx:1770). A user test is still needed; code cannot decide it.
6. Outcomes. Interaction reliability is testable in code (key stability, one thread per passage, dropped-click guard). Quality and learner experience are not decidable here.

## Part 5: findings by severity
- BLOCKER: none.
- MAJOR 1: A fourth flag is silently invisible to the web unless `LessonExperienceFlags` (sessions.py:42-45) and the web capability type are updated.
- MAJOR 2: A second action while one streams is dropped with no feedback (QuizFollowupContext.tsx:503). The action menu must disable itself or queue.
- MAJOR 3: Depth 3 removes the menu silently (QuizFollowupTabBody.tsx:174-180).
- MAJOR 4: The popover cannot be used without its tool row (AnnotationPopover.tsx:172-220). Source-text tests pin files (reading-citation-capture.test.ts:20, reading-extensions.test.ts:7, 33).
- MAJOR 5: The depth limit and unit checks are skipped when `explorations` is off (explorations.py:164). A new feature flag must require `explorations` on the server, not only in the UI.
- MAJOR 6: Selection handling is duplicated in Home (ChatWorkspace.tsx:1699) and the tutor body (QuizFollowupTabBody.tsx:211). The tutor copy lacks selectionchange.
- NIT: the context's "KaTeX duplicates text" is already handled (selection-tutor.ts:126-174). The context file says tailwind.config.* but the file is .js. The 500-character quote prefix collision. The context says "assistant reply", but user messages are also selectable.

## Part 6: recommendations
- REUSE: the child-session path end to end; `textFromDomSelection`; `findExplorationForSelection`; the single server choke point `_extract_selection_tutor_context`; `useFollowupThread`; the tab body as the "expand to side panel" target; Return to lesson and Back; the reading-passage-prompts pattern for a fixed list.
- EXTRACT: only the chip row, edge clamp and mobile sheet from AnnotationPopover, into a small shared component, with the reader's own tests updated first and run before and after. Do this late, after the Home path works.
- INTRODUCE: an action enum (server list plus client labels), one `action` field, one auto-send helper, an `action_menu` flag that requires `explorations`, and a visible depth-limit state.
- DEFER: the colour system and model-labelled roles (no source of truth); the floating anchored answer surface (needs interaction design; the side panel already holds the history); Practice grading or mastery; extracting the popover for the reader's own use.

## Smallest end-to-end testable slice
Home chat only, flag off by default and requiring `explorations`. Replace the single "Ask Little Aven" button with a menu of three actions (Explain, Simplify, Example) plus the existing free-ask. Choosing one opens or reuses the passage's tab and auto-sends one turn, with the `action` field allow-listed server-side.
Tests:
(a) a backend unit test that `action` survives extraction and unknown values are rejected;
(b) a web test that two actions on one selection produce one `questionKey` and one child;
(c) a test that a second click during streaming is blocked visibly;
(d) a depth-3 test showing the limit message instead of a vanished menu;
(e) the existing reader specs run unchanged, since nothing in the reader is touched.
Not in this slice: the popover extraction, the floating surface, the Little Aven reply menu (uses the same path later), and colours.
