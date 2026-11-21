# Design critic report (brainstorm, architecture lens)

Reviewer: egm-design (Sonnet, high effort). Raw report, saved verbatim as returned (2026-10-30). Claims are labelled "verified in code" (read this session) or "assumption". Line numbers are current; some differ from the context file because PR1 code has landed.

## Summary
The hypothesis mostly survives: extend the tutor, do not build a second one. It survives only with five changes. (1) "One thread per passage" is really "one thread per exact quote string". (2) The depth-3 boundary is currently silent. (3) The action list needs a new, server-side request field. (4) The colour system should shrink to structural styling only. (5) The menu must not appear while a selection is still being dragged.

## Challenge 1: second tutor or extension (weight: high)

F1. Extend, do not duplicate. No Blocker.
- Verified in code: one exploration path exists end to end.
  - Selection becomes `openSelectionTutorTab` (ChatWorkspace.tsx:1793-1807).
  - The tab becomes `sendMessage` in `QuizFollowupContext.tsx:497-557`.
  - That creates the child session and writes `exploration_anchor` once (request_preparer.py:715-745; explorations.py:164-196).
  - Grounding is re-checked on every turn (_turn_runtime_shared.py:1306-1352).
  - Tutor turns run with no tools (executor.py:962).
- Verified in code: no duplicate conversation state is needed for the anchored surface.
  - Thread state lives in a React context keyed by `questionKey` (`QuizFollowupStateCtx`, QuizFollowupContext.tsx:246, 715-717).
  - The provider wraps the whole ChatWorkspace (ChatWorkspace.tsx:2476-3010).
  - A floating surface can therefore read `useFollowupThread(questionKey)`, the same record the side-panel tab reads. "Expand" means changing where one view renders, not copying state.
- Rule: the floating surface may render the thread. It must not own it.

F2. Primitive extraction is cheaper than the owner assumes, and riskier in one place. Major.
- Verified in code: AnnotationPopover is not generic.
  - Its props require `onHighlight`, `onUnderline`, `onNote` and `onCitation` (AnnotationPopover.tsx:22-38).
  - Only the chip row (`INLINE_AI_ACTIONS = 3`, line 49), the edge clamp (125-142) and the bottom sheet with drag-to-close (62-68, 311-320) are reusable.
- Verified in code: Home chat already has its own button, with its own positioning (ChatWorkspace.tsx:1742-1757). The tutor body has a near-copy (QuizFollowupTabBody.tsx:235-244, 513-530).
- The two copies already diverge. Chat uses a button width of 118 and clamps against the viewport. The tutor copy uses `top - 46`.
- The reader has a recorded regression: the popover dismisses on a document-level capture pointerdown, so a toolbar click lost the selection (ReaderPane.tsx:201-215).
- Recommendation: extract only a `FloatingSelectionMenu` shell. It takes an anchor rect, a chip list and onDismiss, and holds the clamp and the sheet. Do not change AnnotationPopover in slice 1; leave a reader regression test as the gate for the later extraction. Move the two existing "Ask Little Aven" buttons onto the new shell first. That proves the shell without touching the reader.

F3. A fixed, server-checked action list needs a schema change that is not yet scoped. Major.
- Verified in code: `_extract_selection_tutor_context` keeps a fixed key set and drops unknown keys (_turn_runtime_shared.py:1199-1206). There is no `action` field today.
- Today the client sends free text as the turn content (QuizFollowupContext.tsx:497-511). Nothing server-side checks it against a list.
- To make the list server-checked:
  - add one enum field, `action`, inside `selection_tutor_context`;
  - build the instruction text on the server, from a table in a prompt-block module;
  - store the action key in the user message metadata, so history can show "Explain" instead of a long prompt.
- Assumption: message metadata can carry the action. Metadata is insert-only (F8 in the draft); this holds for user rows but I did not read the user-row insert path.
- "Formula resolves to whole TeX" is partly met. `textFromDomSelection` (selection-tutor.ts:126-174) rewrites KaTeX selections to TeX. It returns the whole formula only when both range ends are inside one KaTeX root (lines 139-146). A partial formula selection on a multi-root range falls back to the cloned-content path. Test both.

## Challenge 2: one thread per passage (weight: high)

F4. The thread identity is the exact quote, not the passage. Major.
- Verified in code:
  - The tab key hashes `selectedText`, parent session, source message and unit id (selection-tutor.ts:38-51).
  - Reuse matches on `source_message_id`, `quote` and `unit_id` by equality (selection-tutor.ts:89-94).
- Consequences:
  - Selecting a paragraph and then a sentence inside it gives two threads.
  - Re-selecting the same sentence with one more word gives a third.
  - Four actions on the identical selection do reuse one thread, as intended.
- "Two passages in one message explored independently" holds trivially, because each quote has its own child session.
- The real hazard is thread proliferation, not collision. A 6-action menu invites a different selection per action.
- Recommendation: keep the rule as it is. Show per-message thread markers (the explorations list already exists, SessionViewerPanel.tsx:528-560). Do not try to merge overlapping quotes in slice 1.

F5. Latest answer versus full history. Major (design gap, no code conflict).
- Verified in code: the thread is a flat message list (QuizFollowupTabBody.tsx:460-501).
- The floating surface should show only the last assistant message plus a "N earlier answers" link that expands into the side panel. This is a rendering rule, not new state.

F6. Concurrency. Major.
- Verified in code: `sendMessage` returns silently when the thread is streaming (QuizFollowupContext.tsx:503). Clicking a second chip during a stream does nothing, with no message.
- Chips must be disabled and announced as busy while a thread streams.
- Verified in code: nothing limits how many threads stream in parallel. Each is one model call with no tools, carrying up to a 12k-character source excerpt (`_selection_source_excerpt`, limit 12_000, _turn_runtime_shared.py:1213-1241) plus the child history.
- A menu of 6 one-click actions makes fan-out cheap for a learner. Mitigation requirement: one in-flight turn per parent lesson session, and a server-side hourly cap. This repeats M14 of the slice-1 brief and is still unbuilt (assumption: I did not search for a cap).

## Challenge 3: depth limit (weight: high)

F7. The boundary exists but is silent, which is the failure the owner predicted. Major.
- Verified in code:
  - The server raises a bare `RuntimeError("Exploration depth limit reached")` past depth 3 (explorations.py:168-169).
  - The tutor body sets `canNest` false at depth 3, and `handleSelection` then returns without showing any prompt (QuizFollowupTabBody.tsx:174-180, 215-224).
  - So at depth 3 the menu simply disappears. The learner gets no explanation.
- "Continue in the current thread" is not free.
  - Verified in code: every turn must ground `selected_text` in the thread's original source message, or fail with "Selected text was not found" (_turn_runtime_shared.py:1343-1347).
  - Text selected from the tutor's own reply is not in that source, so a same-thread action would be rejected.
  - Enabling it needs a server change: ground against the thread's own messages. That is a new capability, not a flag.
- Smallest graceful boundary, client-only:
  - At depth 3, show the same menu with one chip: "Ask in this thread".
  - Add a status line: "Reached the exploration limit. Continue here, or return to <parent>."
  - The chip copies the selection into the composer as a quoted line. The turn then goes as ordinary chat in that thread, with no `selection_tutor_context` and no new grounding.
  - Include "Return to lesson" (`returnToLesson` already exists, QuizFollowupTabBody.tsx:249-265).
- This keeps the architecture (no silent fourth child) and the menu (nothing disappears). Assumption: the composer can accept a prefilled quote. I did not read FollowupChatComposer.

## Challenge 4: is the colour system semantic (weight: high)

F8. Layer C stays deferred. Layer B has one honest source. Layer A is mostly already there. Major (scope), no Blocker.
- Verified in code: no content-role tokens exist. A search of globals.css for `definition`, `misconception`, `--content-` and `--role-` found nothing.
- Verified in code: the status tokens that do exist (`--success`, `--warning`, `--info` with `-surface` variants) are defined per theme (globals.css:113-121, 149-157, 188-196, 225-233). Glass uses translucent `rgba` surfaces (227, 230, 233), so contrast depends on whatever is behind the surface.
- Verified in code: unit kinds are structural only: section, paragraph, list, formula, code, table, quote and next (units.py:196-228). Units exist only when `lessonReader` is true, meaning the flag is on and `state.lessonMode === true` (ChatWorkspace.tsx:337). Ordinary Home chat replies have no units.
- Consequences:
  - For "every Home chat reply", Layer A cannot use units. It must style the Markdown renderer's own elements: code, table, math and blockquote. Assumption: the renderer already emits distinguishable elements. I did not read MarkdownRenderer.
  - The only role the app knows by construction is Layer B from the action itself. A reply to an Example or Practice action is, by request, an example or a practice problem. Label it with the action name ("Example", "Practice") as a text label plus an icon or border, not a hue.
  - Whether the model complied is unknown. The label says what was requested, which is honest.
  - Hue for roles is not justified. The research file supports signalling only for genuinely different content kinds, and says nothing about hue.
- Recommendation: slice 1 adds no new role colours.
  - Reuse `--info-surface` and `--warning-surface` where a structural block needs a tint.
  - Do not introduce a role-token set until a first real use exists.
  - Layer C needs a precision gate. Set the threshold before collecting data, and size the run within TP12's cost rule (4-5 prompts by default; larger runs need approval each time).

## Challenge 5: interaction states (selection, menu, action, surface, side panel, dismiss/return)

F9. Menu timing, touch and the keyboard path are unproven. Major.
- Verified in code: the menu trigger fires on mouseup, pointerup, keyup and a 150 ms-debounced `selectionchange` (ChatWorkspace.tsx:1770-1791, 2647-2649). On touch, the menu can appear while the learner is still dragging selection handles. That competes with the native menu.
- The reader solved this with a bottom sheet below 768 px (AnnotationPopover.tsx:62-68). Chat has no sheet. Assumption: mid-drag appearance on a real device; it needs a device test.
- Verified in code: the selection-keeping guard exists on both buttons (`onPointerDown preventDefault`, ChatWorkspace.tsx:2740; QuizFollowupTabBody.tsx:516). Keep it on every chip and on the overflow control.
- Assumption: the keyboard user cannot reach the menu. It is a fixed button rendered after the messages container (ChatWorkspace.tsx:2737-2752), so Tab order probably runs through every message first. Nothing in the code moves focus to it. A keyboard path (for example Alt+Enter or a documented shortcut that focuses the menu) must be shown to work.
- Verified in code: on click, `openSelectionTutor` clears the selection and the prompt (ChatWorkspace.tsx:1805-1806). For an action surface, that clears the visual anchor. The surface needs its own highlight of the quoted range, or the learner loses where the passage is.
- Dismiss and return: `returnToLesson` scrolls to the message or unit by data attribute (QuizFollowupTabBody.tsx:249-265). For a free selection with no unit, it returns to the message top, not the quote.
- Escape: the panel closes everything on a document Escape (SessionViewerPanel.tsx:926; brief M21). The surface, the menu and the panel need a defined stacking order.

## Challenge 6: right outcomes (brief)
Reliability and explanation quality can be tested. The learner-experience signal is thread count per message, which the brief already says not to read as learning. Report the three levels separately.

## Other findings
- Major: PocketBase. Unit anchors are refused on string message ids (design TP3.6). The action menu on Home chat works through free selections. On PocketBase those are ungrounded and show a warning label (as TP3.6 already says). Do not claim grounding there.
- Nit: the "Ask Little Aven" wording in two places. The menu replaces both buttons, so keep one i18n key.
- Nit: three copies of selection-to-position maths exist (chat, tutor body, popover). Fold them into the shell.

## (1) Verdict on the intended learner experience
Sound if scoped down. Selection, then a small menu, then an answer in place that can expand, is feasible on the existing infrastructure. It becomes a real experience only if the four gaps close: thread identity by exact quote (learners will see many threads), the silent depth-3 end, the missing server-side action field, and an unproven touch and keyboard path. Colour should not be a selling point of slice 1.

## (2) Reuse / extract / introduce / defer
- Reuse: the child session and `exploration_anchor`; `GET /explorations`; the duplicate-thread rule; the thread context and its provider; the grounding checks; `returnToLesson`; `textFromDomSelection`; the depth limit of 3; the lesson flags.
- Extract: a small selection-menu shell, with edge clamp, the mobile sheet and the chip row. Move the two existing "Ask Little Aven" buttons onto it first. Leave AnnotationPopover untouched until a reader regression test exists.
- Introduce: a server-validated `action` enum and server-built instruction text; the action key in message metadata; the latest-answer floating surface bound to `useFollowupThread`; a depth-3 boundary state; chip busy and disabled states; one-in-flight and rate caps; a feature flag.
- Defer: any role colour or Layer C; same-thread grounding of new selections; a broad taxonomy; Practice grading or mastery; quote merging; a second selection affordance in the reader.

## (3) Smallest end-to-end testable slice
- Scope: Home chat only (not Little Aven's own replies yet), flag off by default.
- Menu: two actions, Explain and Simplify, plus the existing free-text ask. They cover grounding and history without the Practice or Derive prompts.
- Flow:
  - selection on an assistant reply opens the shell menu;
  - choosing an action sends one turn with the server-validated `action`;
  - the floating surface shows the streaming latest answer and an "Open in side panel" control that focuses the existing tab for the same `questionKey`;
  - Escape and a Return control return the learner to the selection.
- Tests:
  - the flag gating test;
  - an API test that rejects an unknown action;
  - a test that two actions on the same quote reuse one child session;
  - a test that a second chip during streaming is disabled;
  - a test that the reader's popover is unchanged;
  - one Playwright run on a narrow viewport for the sheet.
- Slice 2: Little Aven's replies, the depth-3 boundary and the remaining actions.

## (4) What must be demonstrated before implementation
- On a real touch device, the menu does not appear mid-drag and does not collide with the native menu.
- A keyboard-only user can select text, reach the menu, run an action and get back to the same place.
- A single thread for the same quote survives a reload: reopen shows the earlier answers and history.
- The depth-3 boundary shows the specified message and keeps the menu usable (the composer prefill is a click-through, not a server change).
- The action field round-trips: client enum, server check, instruction text and message metadata, with an unknown value rejected.
- A rate or in-flight cap exists for parallel actions.
- Every selection in the first test set grounds. Include a partial formula, a code block and a table cell; the context notes KaTeX duplicates MathML and HTML text, and `textFromDomSelection` handles only the cases listed in F3.
- Layer C stays dormant unless a precision protocol with a pre-set threshold and a cost-approved sample is written.

Files read: spec/egm/research/contextual_learning_review_context.md, spec/egm/research/contextual_learning_design_research.md, spec/egm/design_draft.md (lines 1-550, 768-817), spec/egm/concepts_brief_slice1.md, and, under DeepTutor/, web/features/chat/components/ChatWorkspace.tsx, web/components/quiz/QuizFollowupTabBody.tsx, web/components/chat/home/SessionViewerPanel.tsx, web/context/QuizFollowupContext.tsx, web/lib/selection-tutor.ts, web/components/reading/AnnotationPopover.tsx, web/components/reading/ReaderPane.tsx, web/app/globals.css (grep), deeptutor/services/session/explorations.py, deeptutor/services/session/_turn_runtime_shared.py, deeptutor/services/session/turns/request_preparer.py, deeptutor/capabilities/lesson/units.py (grep).

Not read, so assumptions: the design_draft.md section between lines 550 and 768; MarkdownRenderer internals; FollowupChatComposer; the user-message insert path; the message-list copy at ChatWorkspace.tsx:1831 onward.
