# Interruption Walkthrough: Before, During and After a Clarification on a Figure

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Draft, revision 2 (after review). Specifies behavior for Rung 2 under step-to-unit option **R2-a** (owner gate O3): one figure per unit, learner-paced steps. R2-b and R2-c need a different walkthrough. **Ask about this stays in Rung 2 as the owner required; its mechanism (range-free builder or prefilled composer) is owner gate O14 and is still open.** Steps that depend on the mechanism are marked "per O14".
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md). **Decisions:** ADR-5 and ADR-6 in [adr_lesson_figures.md](adr_lesson_figures.md). **Tests:** E4 and E5 in [experiment_protocol.md](experiment_protocol.md).

**Labels.** **[V]** re-read by the author. **[V\*]** recon agent reading (`research/rung0-2-design/recon_frontend.md`, `recon_backend.md`). **[P]** proposed. **[U]** unverified.

## 1. Facts the walkthrough depends on

| Fact | Label | Source |
| --- | --- | --- |
| The coordinator has two target kinds, `home_unit` and `exploration_answer` | [V\*] | `web/features/chat/model/explanation-types.ts:6-13` |
| The coordinator ignores events when the explanation experience is not enabled (audio off, the Home default) | [V] | `web/features/chat/model/explanation.ts:314-315` |
| Any new target, Little Aven open, or voice onset bumps the epoch and interrupts | [V\*] | `explanation.ts:211-215` |
| "Pause" is implemented as stop; resume replays from zero | [V\*] | `web/hooks/useExplainerPlayback.ts:20-21` |
| Closing Little Aven dispatches a return to the first non-completed unit, with recap, full or clarification roles | [V\*] | `explanation.ts:227-293,474-479` |
| A unit completes only with role `full`, whole coverage, a matching speech receipt and attempt id | [V\*] | `explanation.ts:464-472` |
| Continue is not gated on unit completion | [V\*] | `explanation.ts:507-516` |
| After reload, completed units restore as `uncertain` and resume starts at unit 0 | [V\*] | `web/hooks/useQuietFoundation.ts:176-177`; `explanation.ts:360-366,375` |
| Playback reports only start, whole or partial end, error and stop | [V] | `web/lib/speech-playback.ts:6-11` |
| The Selection Tutor path keeps only whitelisted context keys; `selected_text` must be grounded in the stored message | [V] / [V\*] | `services/session/_turn_runtime_shared.py:1195-1225`; `:1307-1322` |
| The existing Selection Tutor send takes a DOM `Range`, sends a fixed action string, and drops a send with an error string when the thread is streaming; the interrupt is `begin(...)` on the explanation observer | [V] | `web/components/chat/home/SelectionLearningLayer.tsx:176-195,225,254` |
| Tutor turns have no tools and never see the figure plan | [V\*] | `services/session/turns/request_preparer.py:181-192` |
| There is no per-unit replay or jump control, and no Resume button once a lesson is completed | [V\*] | `web/features/chat/components/QuietLessonPlayer.tsx:74-86` |

## 2. Design rules (what makes the flow safe)

1. **The figure is a read-only observer of the coordinator.** It reads the snapshot (position, phase) for display; it never dispatches events and never writes progress, checkpoint or turn state. E4 asserts zero dispatches.
2. **The step pointer is the learner's reading position, not teaching progress.** It lives in the figure view, keyed by `(session_id, message_id, unit_id, unit_hash, figure_id)`.
3. **The pointer changes only by learner action** (Next, Back, Restart) **or on restore**. No coordinator event, no epoch change, no narration event and no timer changes it. This is what prevents skipped, duplicated and falsely completed steps.
4. **Reaching the last step does not complete the unit.** Completion follows the narration receipt rule.
5. **Selecting an element is passive; Ask is the action.** Selection highlights and announces. Only the explicit Ask button starts a tutor turn, because opening Little Aven interrupts narration. The Ask handler **must call the explanation observer's `begin()`**; without it narration continues under the answer window (per O14, the same requirement under both mechanisms).
6. **The question carries the figure identity as text.** The tutor cannot see the plan, so the unit anchor goes in whitelisted fields (with `selected_text` a passage present in the unit's stored text, never the element label) and step, element label and code-generated figure facts go in the question text, in a delimited block, with the learner's own question text (typed in a field inside the figure, with an editable default).
7. **Accepted limits:** two tabs keep separate pointers; after reload the pointer and the audio position can disagree; a live-streamed lesson shows no figure until history reload.

## 3. Walkthrough A: audio off (Home chat default; coordinator disabled)

Scenario: backpropagation lesson, unit 3 has a five-step figure. The learner is on step 3.

| # | Learner or system event | Figure view state | Coordinator | Little Aven | Learner sees |
| --- | --- | --- | --- | --- | --- |
| 1 | Learner presses Next to reach step 3 | pointer 3 of 5, saved to `sessionStorage` | disabled; no events | closed | Step 1 to 3 elements visible; "Step 3 of 5: Loss" in the live region; text for step 3 |
| 2 | Learner selects the "output node" (click, or Enter on the list button) | pointer 3; `selectedElement = output_node` | none | closed | Element emphasized by heavier stroke and a marker; "Selected: output node, step 3" announced |
| 3 | Learner edits the default question (for example "What does this value mean here?") and presses **Ask about this** | unchanged | none (the coordinator is disabled with audio off, so `begin()` has no effect) | opens and sends **per O14** (a range-free builder through `prepareSelectionTutorTab` and `controller.sendMessage`, or a prefilled composer the learner sends) | Little Aven opens beside the lesson with the question: `Figure in unit 3, step 3 of 5 ("<caption>"), element "output node": What does this value mean here? Figure facts: <code-generated text for that element>`. If the anchor's thread is still streaming, Ask is disabled with an inline note instead |
| 4 | Tutor answers (existing turn) | unchanged; the learner may still press Next or Back | none | streaming, then settled | The answer. If the learner moves the figure while waiting, the question already sent is unaffected |
| 5 | Learner closes Little Aven | unchanged | none | closed; thread kept under the existing selection key | The figure is at step 3, as left |
| 6 | Learner reloads | restored from `sessionStorage` to 3; failure means 1 | restart per existing rules | closed | Figure at step 3; units and lesson as the existing reload shows |
| 7 | Learner wants to see it again | Restart steps sets pointer 1; "Text version" opens the full list | none | none | Replay and text recovery both work without any audio |

## 4. Walkthrough B: Quiet audio lesson (coordinator enabled)

Scenario: unit 3's clip is playing; the learner has stepped the figure to step 2 and then 3.

| # | Event | Figure view state | Coordinator and narration | Little Aven | Learner sees and hears |
| --- | --- | --- | --- | --- | --- |
| 1 | Unit 3's clip starts | pointer 1 on first mount (or restored); no auto-advance | `PLAYBACK_STARTED`; phase `playing` | closed | Narration of unit 3; figure at step 1 |
| 2 | Learner presses Next twice | pointer 3 | no event | closed | Steps 2 and 3 appear together as whole steps; narration continues unchanged |
| 3 | Learner selects the element and presses Ask | pointer 3 | **Only if the Ask handler calls `begin()`** (a requirement of the Ask contract): a target change bumps the epoch; playback stops; queued speech is dropped; late results from the old job are discarded by the existing fence **[V\*]** (`explanation.ts:211-215,319`). The existing Selection Tutor path calls `begin(...)` **[V]** (`SelectionLearningLayer.tsx:254`); a new Ask path must too | opens; question sent as in Walkthrough A (per O14) | Narration stops. Little Aven opens. The figure stays at step 3 |
| 4 | Clarification answer arrives | pointer 3 | The coordinator may speak a concise answer and then a fuller clarification, as it does today for any question **[V\*]** | settled | The answer; the figure unchanged |
| 5 | Learner closes Little Aven | pointer 3 | `RETURN_HOME` to the first non-completed unit with a recap role if the position is uncertain **[V\*]** (`explanation.ts:274-293`) | closed | The coordinator re-narrates per its own policy. The figure does not move. Narration is not step-synchronized, so a recap of the whole unit while the figure shows step 3 is expected and is not an error |
| 6 | The first non-completed unit is unit 2, not unit 3 | unit 3's pointer unchanged; unit 2's figure shows its own pointer | Coordinator moves to unit 2 | closed | The learner hears unit 2 while unit 3's figure stays where it was left |
| 7 | Clip for unit 3 ends (whole) | unchanged | Progress for unit 3 becomes completed by the receipt rule, independent of the figure | closed | Whether or not the learner reached step 5 |
| 8 | Learner pauses | unchanged | Pause is stop; resume replays from zero **[V\*]** | any | The figure does not reset on resume |
| 9 | Reload | restored from `sessionStorage`; else 1 | Restores as `uncertain`, resumes at unit 0 **[V\*]** | closed | Existing behavior; the figure does not read coordinator progress to decide its step |

## 5. What the system guarantees, and how each guarantee is tested

| Guarantee | Mechanism | E4 or E5 case |
| --- | --- | --- |
| No skipped step | Pointer changes only by Next, Back, Restart, restore | E4-1, E4-3, E4-4 |
| No duplicated step or announcement | Announce only when the pointer value changes; step n renders the same elements every time | E4-1, E4-2 |
| No false completion | The figure never dispatches or reads-to-write coordinator state; completion stays with the receipt | E4-7 and the zero-dispatch spy |
| Stale content never attaches to a regenerated unit | `unit_id` and `unit_hash` checks on every render (the web recomputes with `unitHash`, `web/lib/lesson-units.ts:126`); inert on mismatch; no model repair; pointer state keyed by plan identity, not by unit ordinal | E4-5, E4-6 |
| Return to a **supported step** | The restored pointer is clamped to [1, N] and revalidated against the current plan; if the plan changed, step 1 | E4-5, E4-10 |
| Clarification keeps its place | Opening and closing Little Aven does not touch pointer state | E4-3 |
| Replay and text recovery stay available | Restart and Text version are always present when the plan is valid; Text version is also shown on the inert fallback when the unit text allows | E4-2, E5-1 |
| Element identity reaches the tutor | ADR-6 question form; unit anchor validated server-side (needs O14) | E5-2 |
| The lesson survives a figure failure | Figure-level error boundary; text fallback | E4-11 |

## 6. Edge cases and their specified behavior

| Case | Behavior |
| --- | --- |
| Learner presses Ask while the Little Aven thread for that anchor is still generating | **Observed behaviour:** the existing path drops the send and shows an error string when a streaming thread has no input-retention handler **[V]** (`SelectionLearningLayer.tsx:176-187`). The figure disables Ask with an inline note until the thread is idle, so no question is dropped; E5-2 asserts it |
| Two tabs | Each tab has its own pointer and preference; accepted limit (no cross-tab sync) |
| Reload | Pointer restored from `sessionStorage`; the coordinator restores units as `uncertain` and resumes at unit 0 **[V\*]**; the two can disagree; accepted limit |
| In an audio lesson the clip narrates the whole unit while the figure sits at step 1 | Not an error (narration is not step-synchronized); not exercised by a human in E0 (no audio); recorded for the deferred audio session |
| Return target is a different unit than the figure the learner left | Not an error; the figure stays where it was left; tested in E4 and noted for the deferred audio session |
| Second interruption during a clarification | The coordinator's existing priority rule applies **[V\*]**; the figure is not involved |
| Learner selects an element, then steps Back past the step that revealed it | Selection is cleared if the element is no longer visible; announcement "Selection cleared" |
| Plan replaced while Little Aven is open (message regenerated) | Pointer resets; old thread stays readable; new Ask uses the new unit's anchor; the server rejects an anchor whose hash no longer matches **[V\*]** (`explorations.py:125-145`) |
| Narrow screen: Little Aven overlays the figure | Pointer unchanged; on close, the figure is visible at the same step; layout is tested at 320 and 768 px |
| Learner reaches the last step well before the clip ends | Allowed; logged (`step_changed`); evidence for R2-b or R2-c at E0 |
| Audio-only learner with no screen reader | Receives no figure information; known gap (A11Y-6) |
| Two figures in one message | Separate pointers by `figure_id` |
| Inert record | Text and a short note; no stepper; no Ask |

## 7. What this walkthrough does not claim

* No synchronization of a step with a sentence or word. The only audio coupling is that step 1 is visible when the unit's clip starts, and that nothing about the figure affects the clip.
* No recovery of position across devices or after clearing browser storage.
* No claim that a clarification answer about a figure element is correct. The tutor sees only the question text and the unit text. Answer quality is part of E0's scripted answers (identical across arms) and a later live-tutor test.
