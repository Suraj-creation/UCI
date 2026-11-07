# Rung 2 backlog: stepwise reveal (Phase 4) and Ask about this (Phase 5)

Status 2026-11-07: Phase 4 (stepwise reveal and learner step controls) and Phase 5 (Ask about this, O14 option 1) are **built and uncommitted**. Current evidence is in [live_figures_evidence.md](live_figures_evidence.md). Entry conditions were in [rev3_resolution.md](rev3_resolution.md) section 4. Ask about this remains part of Rung 2.

## Phase 4: stepwise reveal — built 2026-11-07 (narration-driven minimum)

What exists now is recorded in [phase4_readiness.md](phase4_readiness.md) 7c and [figure_slice_spec.md](figure_slice_spec.md) 8a. Still open from this phase:

* **A live figure writer (O2).** Without it no narrated lesson can carry a figure, so stepwise reveal cannot be seen end to end with real narration. It is the precondition for a real Quiet run, a committed Playwright journey and any learner study. Plan: [figure_writer_plan.md](figure_writer_plan.md). Built, and verified live in the browser on 2026-11-07; current status, quality and gates are in [live_figures_evidence.md](live_figures_evidence.md). No accepted live stepped figure yet. Narrated audio is blocked by the speech provider.
* **Learner step controls: BUILT 2026-11-07** (owner decision reversed "narration only").
  * Previous / Next appear on stepped figures. In reading mode "Step through" starts at step 1, and Next on the last step returns to the complete figure.
  * A learner's own step holds until narration moves to another step. It is view state only.
  * Both buttons are always rendered and use `aria-disabled`, so focus never drops. The step status is announced when the learner presses a control, even during a clip.
  * Lazy chunk only. Tests: `lesson-figures-steps.spec.tsx` ("learner step controls").
* **Richer visuals: BUILT 2026-11-07** (owner approved A and B; no icons). Roles in `process_flow_v1` and the `sequence_lanes_v1` template, contract in [figure_slice_spec.md](figure_slice_spec.md) 8b, live evaluation in [live_figures_evidence.md](live_figures_evidence.md) 8.
* **A screen-reader pass** on the step live region, and a real-audio check of the "figure scrolled away" risk.
* **Committed Playwright journey: BUILT 2026-11-07** (RR12). `figure-journeys.audit.ts` through `e2e-fixture-stack.mjs --figures`, on seeded stored figures. It covers keyboard stepping, the exchange and Ask, 44 px controls at 320, 768 and 1280 px, and contrast in four themes. 9 of 9 passed on the installed Google Chrome, because this machine lacks the Playwright browser build. Before this change the controls did not meet the touch-target rule (A11Y-7). They were styled `py-0.5`, about 24 px tall; that figure comes from the classes and was not measured. They are now `min-h-11 min-w-11`, and the journey asserts at least 44 px. It runs on stored figures, not live narration; per-participant homes and scripted answers (RR13) wait for a study.

The original Phase 4 notes follow for reference.

## Phase 4 notes (pre-build)

Before starting: the owner authorises it after the static slice is validated; choose the template (complete the `mlp_backprop_v1` appendix, or add reveal groups to `process_flow_v1`); decide O3 (design assumes one figure per unit with learner-paced steps).

* Element table per template: stable ids, display names, group membership, which step reveals each group, index base, where each value sits (RR01, RR02, RR04). Reveal limits are hard rejections with reason codes.
* Rounding and display policy for derived numbers so displayed values do not mislead (RR32).
* A display preference (`off | complete | stepwise`) whose control lives **outside** the lazy view, with a named storage key (RR20).
* Step pointer: browser view state, reset on reload unless a claim needs persistence (RR28). One figure step per unit narration clip. Define interruption, replay, supersession and stale-work behaviour against the existing lifecycle events. No coordinator change, no new target kind.
* Announce step changes and selection to assistive technology; reduced motion; keyboard stepping.
* A committed Playwright journey and fixture-stack mode (RR12), with per-participant homes and scripted answers (RR13) once a study needs them.

## Phase 5: Ask about this: BUILT 2026-11-07 (owner chose O14 option 1, range-free)

**As built:**
* A figure has an "Ask about this" disclosure. It offers a picker of the elements currently shown, a question field (at most 2,000 characters) and the note "Questions about this part continue the same Little Aven thread."
* **Anchor.** The question is anchored to the unit that explains the element: the unit of the step that reveals it, or the figure's own unit. The quote is that unit's text, sent through the existing `exploreLessonUnit` path, so it is grounded and anchored exactly like "Explore this part". The server is unchanged; it requires `selected_text` to occur in the message, and an element label alone is only matched case-insensitively.
* **Question text.** It is framed as `About “<element>” (step k of n): <question>`, so editing cannot lose the element's identity.
* **Delivery.** `openSelectionTutorTab(selection, language, question)` runs the full existing lifecycle: `begin()` interrupts narration, then the thread lookup, `ready`, `sendMessage` and the reveal. With a question present:
  * it sends the learner's text instead of the automatic explanation, with no `action`;
  * it sends even on an already-answered thread (a follow-up);
  * it skips only the explain-action prerequisites;
  * a streaming thread gives the existing "still answering" message;
  * every Retry keeps the question.
* **Gate.** No Ask control renders unless the unit can be explored now (the same rule as "Explore this part").
* **Static cost:** forwarding one optional argument in `LessonUnits`, `ChatMessageList`, `ChatWorkspace` and `LazySessionViewerPanel`. The rest is lazy.
* **Tests:** `selection-tutor-figure-question.spec.tsx` (panel) and `lesson-figures-steps.spec.tsx` ("ask about a figure element").

The original requirements and the O14 comparison follow for reference.

Requirements (mechanism-neutral):

1. The learner selects a figure element by a stable, validated id and asks; the question is an ordinary Selection Tutor / Little Aven question, not a board backend.
2. The question carries the unit anchor (id and hash), the element's display name and, once Phase 4 exists, the step. The learner can edit the question before sending.
3. It follows the whole existing activation lifecycle: preparation, ready, failure, dismissal, ownership transfer, a `sendMessage` that returns `false`, and the streaming and input-retention rules (`SelectionLearningLayer.tsx`).
4. Bound the selected text (server clips at 4000 characters, client at 12,000); explain that every figure question in a unit shares one thread, and what that costs.
5. No Ask control renders until its handler exists. Any statement that validates the Rung 2 learner interaction needs Ask built, or an owner waiver recorded in `owner_decisions.md` (RR08).

**O14, still the owner's decision.** Present both with their full lifecycle before choosing:

| | Option 1: range-free selection builder | Option 2: prefilled composer |
|---|---|---|
| Mechanism | A builder makes the `selection_tutor_context` without a DOM `Range`; the figure calls the viewer panel's `prepareSelectionTutorTab` and the controller's `sendMessage` | The figure places structured question text in the Little Aven or main composer for the learner to edit and send |
| Context to the server | Unit anchor in the whitelisted fields; `begin()` interrupts narration | Text only, unless the composer path is extended to carry `selection_tutor_context`; narration is not interrupted unless `begin()` is also called |
| Learner editing | Types in a field in the figure | Edits in the composer; may delete the element identity |
| Cost | Threads a ref and props through `LessonUnits`, `ChatMessageList`, `ChatWorkspace`; second consumer `InteractiveLessonControls.tsx` already sends a typed question with a captured selection and could shrink the builder | Smaller; leaves the unit when the main composer is used (`dt:visualize-prompt` path) |
| Fails when | A busy thread drops the send, or the tab is unsupported; the controller returns `false` | The identity is deleted, so the server cannot ground the question; the learner edits twice |

No option is recommended here. Option 2 cannot satisfy requirements 2 and 3 unless it is given a way to carry the anchor, so it is not a like-for-like choice until that is specified.

## Study (outside this slice)

Latin square for topic and position (D3); effect scale versus the analysis model; resumption not a stop rule; participant and rater hours in O6; wording "figure plus its text version" and "these figures"; one negative-control lesson stays in any evaluation (a lesson where a figure adds nothing, and the system gets no credit for drawing one); E2 prompt P2 needs either an extended vocabulary or removal (RR31).
