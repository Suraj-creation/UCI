# Learner-experience and comprehension brainstorm: contextual selection actions in AVEN (2026-10-30)

Reviewer: egm-comprehension (Sonnet, high effort). Raw report, saved verbatim as returned.

Method: I read the two research files and then the code. Items marked "verified" cite file:line. Items marked "assumption" are inferred and not run in a browser.

**Verdict in one line.** Selection plus a small action menu is the right direction for finer control over depth and pace. It is not yet a safe interaction. Today's version has silent dead ends, no keyboard route to the menu, no announcements, and no way to see where you are in a conversation. Those must be specified before building.

## What exists today (verified)

- **Main chat:** one fixed "Ask Little Aven" button, shown after any selection of 2 or more characters in a single message (`web/features/chat/components/ChatWorkspace.tsx:1699-1766`, button 2737-2752).
  - The button is positioned only with the pixel maths at 1747-1757.
  - It has `onPointerDown preventDefault`, no Escape handling in that block, no focus move and no live region.
  - It sits after the messages in the DOM. A keyboard user who selects with Shift+Arrow cannot Tab to it in a sensible order (assumption on tab order; the lack of any focus code is verified).
- **Tutor panel (`web/components/quiz/QuizFollowupTabBody.tsx`):**
  - It has a breadcrumb "Lesson › quote › quote" (312-326) and a "Return to lesson" button (328-335).
  - A selection inside the tutor's reply shows the same single button (513-529).
- **Per-unit explore button (`web/components/chat/home/LessonUnits.tsx:199-214`):** it is `opacity-0` until hover or focus, and `tabIndex={-1}`. Keyboard users must focus the unit and press Enter (155-158). Touch users have no hover (assumption: the icon stays hidden). The focusable unit `div` has no role or label (verified, 176-189).
- **Reader popover (`AnnotationPopover.tsx`):** it already has a mobile bottom sheet, window-edge clamping, and Escape plus outside-pointerdown dismissal (74-160, 304-348). The code comment at 62-68 states that the long-press popover "competes with the system selection menu". The main-chat button does not use this sheet (verified), so it has the unsolved competition problem. The popover is `role="dialog"` but never moves focus into itself (verified by grep: no `focus()` call; the only `autoFocus` is on the note field at line 270). Its chips are 28 px tall (`h-7`), which clears the 24 px minimum in 2.5.8.

## Journey walk-through

**J1. Select a word, open the menu, choose Analogy, read.**

1. A first-time learner sees a dark pill labelled "Ask Little Aven" and may expect it to answer straight away. The new menu shows actions instead, so the label and the wording must change. [Nit]
2. The learner presses an action and the menu vanishes. Today `openSelectionTutor` clears the selection (1805-1806), so the highlighted phrase disappears. The learner no longer sees what they asked about. The anchored surface must echo the quoted phrase and keep a visible highlight on the passage. [Major]
3. "Anchored surface" means a floating card near the passage. With an anchor to the text, an answer, a close button and an "expand to side panel" button, it is a dialog. It must therefore be specified as one: focus moves in, focus returns to the passage on close, and the card has a name. [Major]

**J2. "Derive" on the same passage.**

- The design says one thread per passage, so Derive becomes turn 2 in the same child session.
- Unknown (assumption): does the floating card show only the latest answer, or the whole history? If it shows only the latest, the learner believes Analogy was lost. If it shows all, it grows past the passage and stops being "floating".
- The reuse rule matches (message, unit, quote) (`web/lib/selection-tutor.ts`, per the context note). The learner selects slightly different text, for example one more word, and silently gets a new thread. The learner cannot tell whether this is "the same passage". [Major]
- Required: the card shows the latest answer, a labelled count ("Analogy, Derive: 2 answers"), and one control to open the full history in the side panel. Re-selecting the same text must say "continuing your earlier thread".

**J3. Open in the side panel.**

- Risk of two live copies of one conversation (card and panel). Both must read from one thread state. While the panel is open, the card should collapse to a pointer ("Continued in the side panel") rather than stay interactive. [Major]
- On a phone the side panel is probably a full-screen takeover (assumption). The learner loses the passage. The expand control must preserve scroll position and the quote highlight, and "Back" must return to the same scroll offset. [Major]

**J4. Select inside the tutor's reply.**

- Today a nested selection uses the same button (`QuizFollowupTabBody.tsx:513-529`) and, in the existing code, opens another tab (assumption from `onOpenNested`). The new design wants actions to be turns in the same thread. The learner must know whether an action on tutor text lands in the same thread or a child. This is Challenge 2's biggest ambiguity. The breadcrumb already shows depth, which helps.
- **Dead end, verified:** `openNested` returns silently if the message has no persisted positive id (`QuizFollowupTabBody.tsx:184`). The button still shows and is clickable. During streaming the latest reply is not yet persisted. The learner selects, clicks, and nothing happens. [Blocker]

**J5. Depth limit (Challenge 3).**

- **Verified:** at depth 3, `canNest` becomes false (174-180), so `handleSelection` returns at line 215 and no button appears at all. The server also throws `RuntimeError("Exploration depth limit reached")` (`deeptutor/services/session/explorations.py:168-169`). The learner just sees text that stopped responding to selection. This is the "menu feels broken" case, and it is the shipped behaviour today. [Blocker]
- The learner cannot distinguish "bug" from "limit". Nothing says what depth they are at.
- Recommended boundary:
  - Keep the menu visible on selection but replace the actions with a single disabled-state message: "You are 3 levels deep. Ask in this thread's text box, or return to the lesson."
  - Offer two buttons: "Return to lesson" and "Ask a typed follow-up here". The second uses the existing composer, so it does not open a fourth conversation.
  - Announce it through a status region (4.1.3).
- Show depth before the limit ("Level 2 of 3") so the wall is not a surprise.
- Evaluating "continue in the current thread" is reasonable for a typed question. For menu actions at the limit, I would run them as turns in the current thread. That avoids a dead end and needs no new conversation. Needs the owner's decision.

**J6. Return to the lesson, then press Continue.**

- "Return to lesson" does a scroll and focus on the source unit (249-265, verified). It silently does nothing if the source message is not in the DOM (`if (!message) return;`, line 254). It is also disabled when the anchor state is off-branch or read-only, with no explanation beside the button (331); the status bar at 339-352 explains only some states. [Major]
- Focus lands on the unit `div`, which has no accessible name, so a screen reader says nothing useful (verified: no role or label).
- Then "Continue": the learner may expect to continue from where they were exploring. Nothing tells them the lesson state is unchanged and that Continue moves the lesson forward, not the tutor thread. Add one line in the panel: "Your lesson place is saved. Continue goes to the next part of the lesson." [Major] Exploration must not change lesson progress (assumption; verify).
- Also check that a panel still open after Continue does not point at a message that has moved. This is the off-branch state.

**J7. Two passages in one message, explored alternately.**

- Each passage is a separate anchor and thread. The learner needs to see which passage a card or panel belongs to. The side-panel header shows only a clipped quote (`clipQuote`, 314), which is weak if two quotes start with the same words.
- Needed: a distinct per-passage marker on the source text (underline or number, not colour alone, per 1.4.1), the same number on the card header and panel tab, and "Back to passage 2" that restores the right scroll and highlight. [Major]
- Switching between them must restore the right history, not the last-opened one.

**J8. Selection while the reply is still streaming.**

- Verified: the main chat captures `sourceMessageText: sourceMessage.content` at selection time (1761). During streaming that is partial text, so the server cannot ground it, or grounds against a truncated message (assumption on server behaviour).
- Streaming re-renders can drop the selection (assumption; `LessonUnits.tsx:141-144` says unchanged units keep their DOM nodes, but whole-message mode is different).
- Lesson mode already handles this: the unit button is disabled with the reason "Available when this part finishes" (139). Free text selection has no equivalent. [Major]
- Required: while a message streams, either show no menu, or show the menu disabled with that same plain reason. Never show an enabled button that cannot work (the owner's own "never offer what cannot be fulfilled").

**J9. Phone.**

- A long-press selects and summons the native menu (copy, share). Our floating menu competes at the same pixels. The reader already concluded the sheet must go to the bottom of the screen below 768 px (`AnnotationPopover.tsx:62-68`). The main-chat button does not do this (verified, 2737-2752), so Home chat repeats the bug the reader fixed. [Major]
- Selection handles stay on screen, and the learner can adjust the selection while the sheet is open. The sheet must not clear it (the `ReaderPane.tsx` ~200-225 fixed bug, per the context note).
- The `selectionchange` debounce is 150 ms (1784), but touch handles drag for seconds. The menu will appear mid-drag and jump. Show it only after the selection has been stable (for example 400 ms) or on release (assumption).
- The sheet covers the bottom of the screen where the learner's thumb is and where the composer sits. It must not hide the focused element (2.4.11) and should dismiss with a swipe down, a visible close button and Escape.
- A sheet with 6 actions plus the explanation must still work at 320 px and 400% zoom (1.4.10).

**J10. Dismiss with Escape and return to the same place.**

- Verified pattern in the reader: Escape dismisses through a document listener (`AnnotationPopover.tsx:144-150`). For a card that holds focus, Escape must close the card and put focus back on the passage or the selection start. It must also close the menu without discarding the selection.
- 1.4.13: the menu must stay while the pointer moves onto it, stay until dismissed, and Escape must dismiss it without moving focus. The current main-chat button shows on selection rather than hover, so it is acceptable, but the new card must follow the same rule.
- Escape order: close the menu first, then the card, then the panel. State it once.

## Keyboard and screen reader (all three journeys)

- **No route to the menu (verified absence).** A reliable keyboard route is needed, for example a documented shortcut that opens the menu for the current selection, and a rule that Tab from the selection reaches the menu first.
- **Menu semantics:** use `role="menu"` with arrow keys, or a plain toolbar of buttons. Pick one. Each action needs a text label (not an icon), which also satisfies 2.5.8.
- **4.1.3:** "Menu available", "Explanation loading", "Answer ready", "Limit reached" and errors need a polite status region that does not move focus. The existing `role="status"` at line 341 covers only anchor problems.
- **Streamed answers:** do not announce every token. Announce start and finish.
- **2.4.11:** the fixed menu at `z-[45]` and the card must not cover the focused element. If the selection is at the bottom of the screen, the existing flip-above logic helps (1753-1757), but on mobile the sheet is the safer option.
- **Per-unit icon:** hidden until hover and not in the tab order (`LessonUnits.tsx:203-209`). If it stays, it must be reachable. If the selection menu replaces it, say which one wins on a unit, to keep exactly one affordance (Challenge 5).

## Colour cues (Challenge 4, learner lens)

- **What does a coloured block mean?** A naive learner will assume colour carries meaning and ask "what is the green box?". If the block has no label, they guess. 1.4.1 requires a text or icon cue next to every coloured role, such as a small label "Definition". Without it, the colour is decoration the learner tries to decode.
- **Unknown role.** The plan says unknown roles stay neutral. For a learner this means "no colour" reads as "nothing special", even when the content is a definition the system failed to recognise. Inconsistency teaches mistrust: two definitions, one blue and one plain, look like a difference in importance. So: colour only roles that are reliable for the whole lesson, or nothing, rather than sometimes. Structural types (formula, code, table) are a safe start because the learner already sees them as different shapes.
- **Four themes.** The glass theme is translucent, so contrast needs measuring on rendered pixels (research note section 1). A role that is distinguishable in cream may disappear in glass.
- **Learner test question for each coloured role:** "Without being told, can you say what this block is, and what you would do with it?"
- No claim in the design should say a hue helps focus or calm (the research note's own limit).

## Challenges 2, 3, 5, 6 summary

- **Challenge 2 (one thread per passage):** workable if the card shows latest-plus-count and the side panel holds the history; the risky parts are the "same passage" boundary and per-passage restore.
- **Challenge 3 (depth limit):** the shipped behaviour is a silent disappearance. Replace it with the explained boundary above.
- **Challenge 5 (feels better):** blockers are streaming selection, dead clicks, and no keyboard route. The mobile and focus rules need writing.
- **Challenge 6 (outcomes):** more exploration is ambiguous. Count abandonment and confusion signals next to usage.

## Interaction states the design must specify

1. Idle, selecting (stable or dragging), menu open, action running, answer streaming, answer ready, error, retry.
2. Selection during streaming: menu absent or disabled with a reason.
3. Menu items disabled with a stated reason (never hidden without one).
4. Card collapsed, card expanded, side panel open (card becomes a pointer), panel closed (card restores).
5. Same passage reselected (continuing) versus a different passage (new).
6. Two passages, each with its own marker and restore state.
7. Depth 1, 2 and 3, and the at-limit state.
8. Source gone, off-branch, read-only, with the reason shown beside the disabled "Return to lesson".
9. Focus map: where focus goes on open, on close, on expand, on return, and on Continue.
10. Escape order across menu, card and panel.
11. Mobile: sheet height, handle, close button, native-menu coexistence, and scroll lock.
12. Offline or failed request: keep the quote and the action and offer retry.

## Usability metrics to define before evaluation

Targets must be set before data is seen.

- **Interaction reliability:**
  - Selection-to-menu success rate, per input type (mouse, touch, keyboard).
  - Dead-click rate (target: 0 clicks on an enabled control that does nothing).
  - Selection retained after menu action (%).
  - Dismiss-and-return to the same scroll position and focus (%).
  - Time and steps to first answer, menu versus typing a question (the research note's hypothesis 2).
- **Comprehension of the interface (think-aloud, 5 or more naive learners):**
  - Can they say what each action does before choosing.
  - Can they say where Analogy went after pressing Derive.
  - Can they say why the menu stopped at depth 3.
  - Can they get back to the lesson and press Continue without asking for help (task success and time).
- **Accessibility pass criteria:** keyboard-only completion of J1 to J6, a screen-reader run with announcements checked, and the 1.4.13, 2.4.11, 2.5.8, 4.1.3 and 1.4.1 checks, with glass measured on composited pixels.
- **Experience:** a short post-task question ("I knew where I was", "I could go back") plus abandonment (open card closed without reading) and repeat-reselect rate. Report engagement separately and never as learning.

Suggested minimum for the first slice: the single-thread card with latest-plus-count, the explained depth boundary, streaming-disabled state, a keyboard route to the menu, status announcements, and the mobile sheet. Defer role colours until a labelling rule is agreed.

Files read: `web/features/chat/components/ChatWorkspace.tsx`, `web/components/quiz/QuizFollowupTabBody.tsx`, `web/components/chat/home/LessonUnits.tsx`, `web/components/reading/AnnotationPopover.tsx`, `deeptutor/services/session/explorations.py`, and the two research notes.
