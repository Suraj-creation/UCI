BRAINSTORM report: Learner UX & Ergonomics (read-only; no files written)

Verdict: the concept's learner journey is plausible, but it ignores a feature that already exists and is not touch-safe ("Ask Little Tutor"), and one existing message-layout rule would fold a lesson stretch away. Both must be resolved before design. Everything below is verified in code unless marked UNVERIFIED. Paths are under C:/Users/Govin/Desktop/deeptutor/DeepTutor.

## Findings (Blockers first)

### 1. Blocker: a new segment kind is folded into "Working notes" by default
- `web/features/chat/messages/ChatMessageList.tsx:974-978` sets `answerStart` as the start of the trailing run of `text` segments only.
- `buildMessageBlocks` (:401-455) puts every non-text segment before `answerStart` into a `process` run, rendered by `ProcessFold`. `ProcessFold` is collapsed once the turn settles (:342-379, `open = userOpen ?? !settled`, with the "Working notes" label at :369-371).
- Only `ask_user` (unresolved) and `mastery_question` are exempted (:435-442).
- Under Approach A, the stretch is a tool call, so a `lesson_stretch` segment would likely be the last segment and `answerStart` would equal `segments.length`. The whole lesson would go into the fold and disappear after the turn settles. A lesson that vanishes behind a "Working notes" caret fails journey step 2.
- Ergonomic requirement: the design must say explicitly that lesson-stretch segments are answer-class blocks. It must change `answerStart`/`buildMessageBlocks` and the `hasInlineCards`/`useSegmentLayout` checks (:929-939). `lesson_stretch` must never be foldable.
- The same layout code is a second trap: `layOutAnswerContent` (AskUserOptions.tsx:697-726) rebuilds a settled message from the stored `answerContent` plus offsets. A stretch's unit text lives in tool arguments, so the design must state where that text persists. It also affects reload. Today `ask_user` and mastery cards survive reload via the event preview and `assistant_content_offset`. UNVERIFIED whether tool-call arguments are kept in the persisted event preview (`ChatMessageList.tsx:1061-1064` suggests the preview is truncated).

### 2. Blocker: an existing selection-to-side-panel feature ("Ask Little Tutor") collides with the new action menu
- `ChatWorkspace.tsx:1664-1747` and :2536-2537 attach `onMouseUp` and `onKeyUp` to the message scroll root. A non-collapsed selection of 2 or more characters inside one `[data-chat-message-id]` shows a fixed "Ask Little Tutor" button (:2620-2635). The button calls `openSelectionTutorTab` (`SessionViewerPanel.tsx:478-535`), which opens a "Little Tutor" tab.
- The concept never mentions it. On a lesson message, selecting a term would show two floating affordances (Little Tutor plus the new menu), or the new feature would silently duplicate Little Tutor.
- It is not touch-safe. `mouseup` and `keyup` are the only triggers; there is no `selectionchange` or `touchend`/`pointerup` handler in the chat path. On iOS and Android, dragging selection handles fires no mouseup, so the button likely never appears. UNVERIFIED on real devices, but the code has no other trigger. The new feature cannot copy this trigger and claim touch is first-class.
- The button's own `onPointerDown preventDefault` (:2623) keeps the selection alive on desktop. The system context menu (copy / look up / share) sits near the same spot on touch and will cover or collide with a floating button placed below the selection (:1718-1722).
- The thread is flat. A Little Tutor tab key is `selectionTutorKey(selectedText, sessionId, sourceMessageId)` (SessionViewerPanel.tsx:482-487). `QuizFollowupTabBody.tsx:128-186` shows a "Selected text" card plus a chat thread. There is no breadcrumb, no Back, no nested selection. Tabs sit in `TabBar` (:851-935) as a flat list.
- Ergonomic requirement: the concept must state whether lesson exploration replaces, extends, or coexists with Little Tutor. It must define what a selection on a lesson unit shows, in one affordance only. The trigger must work from `selectionchange` (debounced) or pointer events, not only mouseup/keyup.

### 3. Major: Escape is a single global "close panel" and will fight the breadcrumb and the action menu
- `SessionViewerPanel.tsx:649-660` registers `document` keydown. Escape calls `stopPropagation()` then `onClose()` for the whole panel, regardless of focus.
- `AnnotationPopover.tsx:144-150` has the same pattern for its popover, and also dismisses on any outside `pointerdown` (:151-153, capture phase).
- With nesting (lesson > parameters > analogy > weights), Escape in the panel would discard the whole trail, not go back one level. With the action menu open, which handler wins depends on registration order.
- Ergonomic requirement: define an Escape stack. Action menu closes first, then (if a text field is not focused) the panel goes back one level, then the panel closes. Focus must return to the originating term or unit on close.

### 4. Major: the panel is not a proper dialog and has no focus management
- `SessionViewerPanel.tsx:705-709`: `role="dialog"` with `aria-hidden={!visible}`, but no `aria-modal`, `aria-label`, or focus move/trap/return. UNVERIFIED beyond a grep for `aria-label` and focus; I saw none on the container.
- On desktop the panel is a side-by-side companion, so a focus trap would be wrong. On the narrow sheet (`max-md:!w-full`, h-dvh, fixed, z-30, :709) it fully covers the chat, so focus and screen-reader containment should apply there. `aria-hidden` on the panel while the underlying chat stays reachable is the opposite of what a covering sheet needs.
- Ergonomic requirement: separate the two modes. Desktop is a non-modal complementary region (`role="complementary"` or `region` with a label, focus moved in on open, returned on close). Narrow is a modal sheet (`aria-modal`, the rest of the page `inert`).

### 5. Major: eight actions is too many for an always-visible menu
- The existing precedent caps inline AI actions at 3 and moves the rest into an overflow menu (`AnnotationPopover.tsx:49` `INLINE_AI_ACTIONS = 3`; overflow at :92-93). Same app, same learner.
- "Simpler / intuition / deeper / example / visual" are five rewrites of one intent ("explain differently"), and "prerequisites" and "ask a question" are different intents. A learner choosing among them is a decision on every selection.
- Recommendation for the brief: show at most 3 primary actions by selection type.
  - Term: Explain, Example, Ask.
  - Sentence or formula: Explain, Simpler, Ask.
  - Overflow ("More") holds the rest.
  - "Ask a question" is a free-text field, not an action chip.
- Labels must be verbs a learner reads without a legend ("Why this step?", not "intuition"). "Visual" must be hidden unless a visual path actually exists (`visualize` exists in the repo, but I did not check it is reachable from the home chat panel).

### 6. Major: how discoverability works without making every word a button is undefined
- Nothing in the concept says what a highlighted term looks like. A dotted underline gives a non-colour cue, but touch has no hover. Without hover, learners have no signal that a term is interactive.
- Decision needed: a one-time hint on the first lesson stretch ("Tap a highlighted term to go deeper"); highlighting is persistent for key terms only (not hover-revealed); and plain text selection is the universal path for everything else.
- Ergonomic requirement: key terms render as real `<button>` elements, or as `<span role="button" tabindex=...>`. Never rely on hover alone. Cap the number of highlighted terms per unit (suggest at most 2 or 3) so the paragraph does not become a link farm.

### 7. Major: touch conflicts are unresolved and must be designed, not discovered
- A tap on a highlighted term is a tap target. A long-press on the same text starts native selection and opens the system menu. The two must not both fire. If a term is a button, long-press on iOS can still select the word, and the learner then sees the system menu and the app menu at once.
- Requirements:
  - Tap on a highlighted term opens the small menu. Long-press and drag leave native selection alone.
  - Do not set `user-select: none` or `-webkit-touch-callout: none` on lesson text (the app already disables selection in one reader area, `globals.css:1280`, which is fine there but not in chat).
  - Position the menu above or below with `selectionchange` re-anchoring. Never place it over the system handles; on touch prefer a bottom sheet (the reading `AnnotationPopover` already does this on mobile via `useDevice().isMobile`, :304-336, with a drag handle and `env(safe-area-inset-bottom)`).
  - Pointer hover must never open anything (the concept says it never holds progress; extend that to never opening anything).
  - 44 by 44 px minimum targets for terms is unrealistic inline, so the term hit area needs padding or a line-height-based expansion, or touch uses the sheet pattern after the first tap.
  - `onScroll` in the chat clears the Little Tutor button (`ChatWorkspace.tsx:2530-2533`). The new menu needs the same rule, but on touch, selection handles scrolling should not dismiss a menu the learner is using (UNVERIFIED on devices).

### 8. Major: keyboard model for reaching a term inside a unit is not defined
- Concept says "keyboard focus" but not how. Options for the brief:
  - (a) Each key term is a normal tab stop. A 10-term stretch is a 10-stop detour per stretch, which is hostile.
  - (b) Each unit is one tab stop (roving tabindex across units, arrow keys move between units). Within a focused unit, Enter opens the unit's menu; a second key (e.g. `]` or `ArrowRight`) cycles terms. Esc returns to the unit.
- Recommend (b), with the unit's focus ring visible and a single `aria-keyshortcuts` hint. A keyboard-only learner also needs a way to open the menu on a unit without selecting text (selecting by keyboard via Shift+Arrow works but is not discoverable).
- The existing `onKeyUp={handleMessagesSelection}` would fire on every Tab/arrow keystroke on a message and can show Little Tutor spuriously. It has to be scoped out for lesson units.
- Message actions are hover-revealed via `group-hover:opacity-100 focus-within:opacity-100` (`ChatMessageList.tsx:1958`), so the app already has a hover-reveal pattern with a focus-within escape hatch. The unit menu should follow the same rule.

### 9. Major: screen-reader semantics are not specified
- Needed:
  - Each unit is an `article` or `li` in a list with an accessible name that includes its kind ("Key term: parameter", "Worked example"). The reading code already queries `role="article"` (`ReaderPane.tsx:697`), so role usage exists but UNVERIFIED for chat.
  - Highlighted terms are buttons with `aria-haspopup="menu"` and `aria-expanded`. The action menu is `role="menu"`/`menuitem` with arrow-key navigation (precedent: `WorkspaceMenu.tsx:89`, `ReaderPane.tsx:1075`).
  - Streaming units must not use `aria-live` per delta (it reads the whole lesson aloud). Use one `role="status"` line for "Unit 3 of 5 ready / Paused".
  - The exploration surface has a heading per level, and the breadcrumb is `<nav aria-label="Exploration trail">` with `aria-current="page"` on the current crumb. Back and Return are real buttons.
  - Math: KaTeX output needs MathML or `aria-label` on the formula unit, or the screen-reader learner has no formula. UNVERIFIED how `MarkdownRenderer` emits math.

### 10. Major: paused, Continue and auto-continue states are not visibly defined, and "hold while focus or selection is inside a unit" can surprise
- The learner needs a persistent, in-flow control at the stretch boundary, not a toast: "Paused here. [Continue]". It should be a real button, reachable by keyboard from the last unit, with auto-continue state shown as text ("Continuing in 5 s"? or "Continue").
- Surprise risks of the hold rule:
  - The learner clicked in a unit to read, leaves focus there, and the lesson "never continues" with no explanation. Show "Paused while you are exploring" with a one-tap Resume.
  - Selection persists silently on touch after the learner has moved on. The hold must release when selection clears, but a collapsed selection on touch is not reliably reported. Cap the hold with a time limit, or tie the hold to an open exploration or menu, not bare selection or focus.
  - Hold by focus makes keyboard users permanently held (focus never leaves). Recommend that focus alone never holds. Only an open menu, an open exploration, or an explicit selection does.
- Recommendation: default to manual Continue for Slice 1. Auto-continue is a surprise generator and can wait. It is also the part with the most touch and screen-reader ambiguity.
- A mid-stretch "checkpoint" (model-marked) and a stretch boundary both look like "paused"; the learner cannot tell whether Continue brings more of the same stretch or a new model call (with a visible wait). Label them differently ("Next part" vs "Continue lesson").

### 11. Major: unit streaming and annotation failure UX are undefined
- A unit appears only after its JSON object validates. While the model writes the first unit, the learner sees nothing (a long blank gap). The existing `ask_user` draft preview (`AskUserOptions.tsx:533-574`, `streaming: true` cards, dropped if the turn settles unfinished, :658-660) is the precedent. The design must say whether partial units show as non-interactive preview text and become interactive on validation (recommended: show text as soon as it is readable, make terms interactive only after validation, and never move the layout).
- Cut-off or malformed: concept says "falls back to ordinary readable, selectable Markdown". Learner-visible detail is missing: does the learner see a notice? Recommend no apology banner for unmatched terms, but a quiet "Interactive terms unavailable for this part" line when a whole stretch falls back, so the missing underlines are not read as a bug. Never show raw JSON.
- A stretch cut at the token limit "loses the stretch" per the concept. The learner must see a retry or "Continue" (not an empty turn). The existing "Not sent / Retry" pattern (`ChatMessageList.tsx:1908-1929`) is the visual precedent.

### 12. Major: "Return to lesson at the same place" needs a definition
- The existing chat scroll root has `onScroll` handling and a "resume following latest" mechanic (`ChatWorkspace.tsx:2530-2533`, `resumeFollowingLatest`), and the scroll root is masked top and bottom (`:2554-2560`). On the desktop side panel, the main lesson never scrolls, so "same place" is free. On the narrow full-height sheet the chat is covered, and the scroll position must be preserved when the sheet closes (the sheet is `fixed`, so the chat DOM stays mounted and scroll is retained; UNVERIFIED, I did not test).
- If the learner scrolls the lesson while the panel is open (desktop), "Return to lesson" should mean: scroll the origin unit into view and focus it, not restore a numeric scroll offset. If the lesson grew (a new stretch arrived), the anchor is still the unit ID. Define "same place" as unit ID plus quoted span, and put focus there.
- Back inside the trail returns to the previous level's scroll position and the previous selection. State that each level keeps its own scroll position. With Back, focus lands on the term that opened the child level.
- Browser Back (history) behaviour is undefined. Does the browser Back button close the sheet on mobile? Decide, because mobile users will press it.

### 13. Major: lesson stretch vs direct answer is not visually distinguishable to the learner
- Nothing tells the learner which one they got. Recommend a small, fixed label on a lesson message header ("Lesson · part 2") and no label on a direct answer. It also tells the learner why terms are underlined. Without it, a mis-routed direct answer (the stated risk of A) looks like a bug.
- A "Treat this as a plain answer" escape, or equivalently "Don't make this a lesson", is cheap and gives the learner control when the model chooses wrongly. Also needed: "Skip this part" on a unit or checkpoint (journey step 1 says learners cannot skip parts today).

### 14. Nit / Major: mastery_path overlap
- Guided Learning already presents teaching, questions and checkpoints (`mastery_question` segment with the study card, `ChatMessageList.tsx:421`, `:1169`). A learner who uses both sees two different "question" UIs. A lesson "question" unit versus a `mastery_question` card needs a clear visual and naming difference. The concept's "must not duplicate `mastery_path`" needs a concrete UI line.

### 15. Nit: other undefined items a designer would have to guess
- Which units get the menu: whole unit, a term, free-text selection only. Selection spanning two units (the existing code rejects cross-message selection at `ChatWorkspace.tsx:1694`; there is no rule for cross-unit).
- Exploration thread limits: depth cap, trail length cap, what happens at depth 6 or 7.
- Whether an exploration is persisted and visible after reload (a learner returns tomorrow and sees underlined terms but no marker that they already explored one).
- What marks explored terms (a visited style).
- Whether Edit, regenerate or branch of the user message (`ChatMessageList.tsx:1947-1972`) invalidates the lesson's explorations.
- Language and RTL for the term matcher (the app has `language` per message, :1185). Case, plural and inflection ("parameters" vs "parameter") in term matching.
- Copy behaviour: `handleMessagesCopy` remaps selections (`ChatWorkspace.tsx:1749-1767`); copied text from units must stay clean.
- The learner-model line ("one basic question must not label a learner a beginner") has no UI representation. Recommend: never display a learner level in Slice 1.

## (a) Concept claims checked in code
- "Only application-defined components render; extend `extractMessageSegments`": CORRECT as a pattern. `MessageSegment` is a closed union (`AskUserOptions.tsx:271-301`) with kinds text, ask_user, mastery_question, trace; `extractMessageSegments` at :313. But WRONG that this alone places a new kind correctly: placement logic lives in `ChatMessageList.tsx:401-455, 974-978` (finding 1).
- "ask_user and mastery_question already render as typed message segments": CORRECT (`AskUserOptions.tsx:286-291, 448-472, 520-531`).
- "AskUserDraftEmitter previews tool arguments while they stream": consistent with the UI side; the frontend consumes drafts via `readAskUserDraft` and flips to resolved on a tool_result (`AskUserOptions.tsx:533-574`). Backend emitter not read. Settled messages drop unfinished previews (:658-660), so a cut-off stretch preview would vanish. Note this behaviour.
- "Existing chat side panel can hold exploration threads": PARTIALLY CORRECT. `SessionViewerPanel.tsx` is a tab host (:186-205 handle, :478-535 `openSelectionTutorTab`), flat tabs, `max-md` full-screen (:696-709). No nesting or breadcrumb exists. Wrong if read as "side panel already supports a trail".
- "Reading-mode `readingSelection` quote-with-locator pattern": CORRECT for user messages only (`ChatMessageList.tsx:1889-1902`, `ReadingPassageQuote` with `readingPassageHref`). It renders a quote plus link above the learner's text. It is a display pattern for sent messages, not a selection toolbar. The Reading selection toolbar is `AnnotationPopover.tsx` (desktop popover, mobile bottom sheet, `INLINE_AI_ACTIONS = 3`) and is the better reuse source.
- "Any existing selection toolbar": WRONG that none exists in chat. "Ask Little Tutor" exists (`ChatWorkspace.tsx:1664-1747, 2620-2635`).
- "On narrow screens it becomes a full-height sheet": CORRECT, it already does (`SessionViewerPanel.tsx:696-709`, `max-md:!w-full`, `h-dvh`). Not yet modal-correct (finding 4).
- "Partner consultation session pattern is a candidate": ConsultationTabBody uses `getPartnerConsultationSession` (`ConsultationTabBody.tsx:12, 151`); it renders status/alert text. Not read in depth for lifecycle; the lifecycle is a separate reviewer's job. UI-wise it is a read-only transcript view, not an interactive exploration thread.
- "Pointer hover alone never holds progress": cannot verify (new behaviour). The existing hover-reveal precedent (`ChatMessageList.tsx:1958`) is for action buttons only.

## (b) Alternatives weighed
- Reuse Little Tutor as the exploration surface (extend it with a breadcrumb): DEFER to design. It is the lowest-code path and avoids two selection UIs, but its thread is keyed by selected text and has no unit anchor. Likely extend, not fork.
- Per-unit "Ask / Explain" button always visible instead of selection-based menu: WEIGH, and I would favour it for touch and keyboard. A visible per-unit control is discoverable with no hover or selection. Reject only if the visual noise is unacceptable in testing. Keep term highlighting and text selection as the faster path for pointer users.
- Bottom sheet for the action menu on touch (as `AnnotationPopover` does for mobile): ADOPT. It avoids the system menu and handles collision.
- Auto-continue in Slice 1: DEFER. Manual Continue only.
- Roving tabindex per unit with a term cycle key: ADOPT (finding 8). Reject tab-stop-per-term.
- Eight-action flat menu: REJECT; 3 primary plus overflow (finding 5).
- Time-limited hold for selection/focus: ADOPT, or drop focus and selection holds entirely and hold only for an open menu/exploration.
- Stacked or tabbed exploration windows: REJECT (matches concept; the trail model is simpler on a narrow sheet).
- Separate "lesson mode" toggle in the composer instead of model-chosen: DEFER. It would make lesson vs direct visible and learner-controlled, but adds a control and conflicts with the "no second router" goal. Worth a user-test as a manual override ("Make this a lesson").

## (c) Open questions that block a formal design
1. Does lesson exploration replace, extend, or coexist with the existing Little Tutor selection flow? One selection affordance only, which one?
2. Are lesson-stretch segments answer-class (never foldable), and where do the unit texts persist so a reloaded settled message shows them (tool arguments vs `msg.content`)?
3. Which touch trigger is used for the menu (`selectionchange` debounce, `pointerup`, tap on a term button), and is the mobile menu a bottom sheet?
4. The keyboard model: tab stop per unit or per term, how a term is reached, the Escape stack, where focus returns.
5. Does focus or selection alone ever hold auto-continue, and is auto-continue in Slice 1 at all?
6. How is a paused stretch boundary shown, and what does the learner see when a stretch is cut off or its JSON is rejected?
7. Maximum number of primary actions, their verbs, and the visibility rule for "Visual".
8. Definition of "return at the same place" (unit ID plus focus, not scroll offset), and the browser Back behaviour on the narrow sheet.
9. How a learner can tell a lesson stretch from a direct answer, and how to opt out of lesson treatment.
10. Is the trail depth capped, and are explorations persisted and marked on reload?

Files read: web/features/chat/messages/ChatMessageList.tsx (lines 340-455, 915-1231, 1305-1334, 1780-1979), web/components/chat/home/AskUserOptions.tsx (260-730), web/features/chat/components/ChatWorkspace.tsx (1640-1809, 2525-2650), web/components/chat/home/SessionViewerPanel.tsx (186-225, 470-730), web/components/quiz/QuizFollowupTabBody.tsx (80-200), web/components/reading/AnnotationPopover.tsx (80-160, 296-349), plus greps of ConsultationTabBody.tsx, globals.css and EpubDocumentView.tsx. I did not read spec files, ConsultationTabBody in full, or any backend code.
