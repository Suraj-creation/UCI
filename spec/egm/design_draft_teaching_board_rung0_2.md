# Lesson Figures: Rung 0 to 2 Validation Path for Visual Teaching

* **Author:** Claude (Sonnet 5.5), for the owner
* **Status:** Draft, revision 2 (after six fresh Goldfish reviews). In Review. Not approved. This document authorizes no code, dependency, provider, model, participant recruitment, live model run or commit. Per-section owner approval gates were not run (the owner asked for one end-to-end pass); the owner's approval before any implementation gate remains open.
* **Date:** 2026-11-05
* **Branch and baseline:** `teaching-environment`, HEAD `d29ff1789` (identical to `explainer` and `main`)
* **Predecessors:** [brainstorm](concepts_brief_teaching_environment.md), [pre-review brainstorm draft](concepts_brief_teaching_environment_v0_pre_review.md), [brainstorm review synthesis S01 to S26](goldfish_raw/teaching_environment_brainstorm_synthesis.md), [Conversational Explainer brief](concepts_brief.md) (unchanged). `spec/egm/design_draft_slice1.md` belongs to the earlier lesson work and is not touched.
* **Review of revision 1:** [consolidated report](goldfish_raw/teaching_board_rung0_2_review_report.md) (R01 to R38) and the [annotated resolution](goldfish_review_report_teaching_board_rung0_2.md). Revision 1 is preserved in `spec/egm/teaching_board_rung0_2_v1_reviewed/`.
* **Supporting files** (`spec/egm/teaching_board_rung0_2/`): [ADR](teaching_board_rung0_2/adr_lesson_figures.md), [experiment protocol E0 to E5](teaching_board_rung0_2/experiment_protocol.md), [acceptance spec](teaching_board_rung0_2/acceptance_spec.md), [interruption walkthrough](teaching_board_rung0_2/interruption_walkthrough.md), [traceability S01 to S26](teaching_board_rung0_2/traceability.md), [owner decisions](teaching_board_rung0_2/owner_decisions.md), [review brief](teaching_board_rung0_2/review_brief.md). Recon: `spec/egm/research/rung0-2-design/`.

**Labels.** Labels appear in tables; prose keeps them to the claims that need them.

| Label | Meaning |
| --- | --- |
| **[V]** | Re-read by the author at this HEAD |
| **[V\*]** | Reported by an agent or reviewer that read the code at this HEAD; not re-read by the author |
| **[X]** | External evidence |
| **[P]** | Proposed design |
| **[U]** | Unverified assumption |
| **[H]** | Product hypothesis needing learner validation |

**What changed after review (owner's "auto accept", with two overrides).** All 38 review findings were accepted as defects except two contested sub-points (the web hash and "`layer` is a coordinate"). The first slice is smaller; the registry entry, the envelope and three redundant record fields are gone; the attach path, mount rules, Ask contract, vocabulary values, test cases and file list are written out; a Risks section, glossary and fuller owner-gate list are added. The owner overrode two fallbacks: **Ask stays in Rung 2** and **a server flag `lesson_experience.figures` is added**. The Ask mechanism (O14) is still an owner choice.

## Glossary

| Term | Meaning |
| --- | --- |
| Explainer | In the code, three pieces: the lesson-generation loop (writes lesson text), a tool-less narration completion (rewrites unit text into speech), and a browser-only coordinator (sequences and cancels) **[V]** |
| Lesson unit, `lu1` | A numbered piece of a lesson reply. Id = `{ordinal}-{first 8 hex of the text hash}`; `unit_hash` = the full SHA-256. Stored at message insert |
| Little Aven / Selection Tutor | The side panel and turn type for questions about a selected passage; tutor turns have no tools |
| Quiet / Interactive | Audio-first lesson modes; Interactive is manual clip capture, not hands-free **[V\*]** |
| Coordinator | The browser state machine that sequences concepts, drops stale work and decides when a unit is complete |
| Receipt rule | A unit completes only with role `full`, whole coverage, a matching speech receipt and attempt id **[V\*]** |
| Supersede | A new learner action cancels older teaching and drops its late results |
| Figure plan (`fig1`) | The typed description of one figure (appendix A) |
| Step | One atomic reveal of part of a figure |
| Rung 0, 1, 2 | Baseline; typed figure per unit; stepwise reveal |
| Claim 1, 2, 3 | Figure helps; reveal helps beyond the completed figure; shared board helps beyond a tutor figure (deferred) |
| Arms A, B, C | No figure; completed figure; stepwise figure |
| E0 to E5 | Experiments: educational comparison, typed-plan feasibility (E2), numeric correctness (E3), coordinator and pointer (E4), pointing without a canvas (E5), Excalidraw spike (E1, not authorized). Details in the protocol |
| G0 to G4 | Authorization gates in the protocol, section 7 |
| O1 to O16 | Owner decisions in [owner_decisions.md](teaching_board_rung0_2/owner_decisions.md) |
| S01 to S26, R01 to R38 | Findings of the brainstorm review and of the review of revision 1 |
| I8 | The Explainer's evaluation phase; incomplete, release held **[V\*]** |

--------------------------------------------------------------------------------

## Overview

DeepTutor should teach with explanation and useful visual representations, so a learner can follow a figure, interrupt, ask about it and continue without losing their place. The earlier brainstorm proposed a shared drawing board with an operation log and an Excalidraw lane. Six reviewers found that this solves a multi-writer problem the first lesson does not have, and that the test plan could not tell whether a visual helps at all.

This design narrows the first build to the smallest experiment that can answer: **is visual teaching worth building further?** It has three rungs:

* **Rung 0.** An authored text baseline with KaTeX and Mermaid, delivered without audio and without a live model. It is **not the shipped audio Explainer**. No result from this design transfers to audio lessons.
* **Rung 1.** One typed figure attached to one lesson unit, drawn by deterministic code, with a text equivalent and a no-figure fallback. Tests **Claim 1**.
* **Rung 2.** The same figure revealed step by step under learner control, with stable element ids for highlighting and for asking Little Aven about an element. Tests **Claim 2**.

**Claim 3** (a shared board the learner and tutor both draw on) is deferred until a named learner-drawing need is evidenced. No new agent, server-side canvas, operation log, new turn type or coordinator target kind is used in Rungs 1 and 2.

## The Problem

* Text can explain backpropagation, but the learner must hold the network, forward values, computation graph, equations and gradient flow in mind at once. Whether a figure removes that burden is a **hypothesis [H]**. No published study of a live tutor that draws in step with speech and measures learning gain was found **[X]** (`research/teaching-environment/pedagogy_and_patterns.md`).
* The Explainer baseline is not stable: its I8 evaluation is incomplete and release is held; I8 reports transport and AI-reviewed content, not learner outcomes **[V\*]** (`spec/egm/conversational_explainer_i8_results.md:3-6`).
* The "Explainer" in code is three pieces **[V]** (`deeptutor/capabilities/lesson/loop.py:40`, `explainer.py:24-30`, `web/features/chat/model/explanation.ts:21`). Nothing today can plan or render a figure.
* Existing visualization machinery is not mounted in lesson turns and does not fit a per-unit figure (ADR-2).

**Proposed solution.** Seed reviewed, authored figure plans into lesson messages (`metadata.lesson_figures`); validate them on write (the seeding helper) and on read (the browser); draw them with deterministic browser code; and compare three arms (A: no figure, B: completed figure, C: stepwise figure) in a within-subject study with pre-registered stop rules. Model-generated plans (E2) are tested separately and cheaply, so a planning failure cannot be mistaken for a teaching failure. A live planner is built only if E0 shows the visual is worth it.

## Goals

1. Decide, with pre-registered stop rules, whether Claim 1 and Claim 2 justify building further.
2. Deliver a figure that is typed, validated on write and on read, drawn without model-supplied positions, with every displayed number computed by reviewed code and a text equivalent for every step.
3. Reuse existing machinery where it fits: lesson-unit identity, the coordinator (read-only), the Selection Tutor path, the e2e fixture stack, the `lu1` parity-fixture pattern.
4. Keep the lesson working when a figure is absent, invalid, stale or fails to load.
5. Keep every change reversible behind a default-off server flag, with rollback leaving transcripts, narration and lesson behavior unchanged.
6. Keep cost bounded under Azure gpt-4.1-mini only and the free-tier deployment.

## Non-Goals

* Rung 3, a shared board, an operation log, a board executor or revision counter, an Excalidraw or tldraw dependency, learner drawing, freehand annotation.
* Parallel specialist agents, a new agent framework, a new turn type, a new coordinator target kind, any change to the checkpoint.
* A live model planner in the learner-facing build (gated after E0; ADR-7).
* A visualizer-registry entry, the visualization envelope, the `submit_visualization` tool or `VisualizationViewer` for figures (ADR-2).
* Sentence-level or word-level synchronization with narration.
* Image search or generation, Manim, server-side rendering, hands-free voice control of figures.
* PocketBase support for figures; cross-device resume; cross-tab sync of the step pointer or preference.
* Declaring the Explainer release-qualified; changing any provider, model or secret.
* Reopening the deferred Generative UI investigation or treating its findings as resolved.

## Open Questions

All owner gates are specified in [owner_decisions.md](teaching_board_rung0_2/owner_decisions.md). Each gate lists its fallback default (requested by the owner; not an EGM selection). "Settled" means the owner chose; "fallback applied" means the owner's "auto accept" took my fallback.

| Gate | Question | Status | Needed before |
| --- | --- | --- | --- |
| O1 | Approve design, ADR and protocol (G0) | Open | G1 |
| O2 | Where a live planner runs | Open (after E0) | A live producer |
| O3 | Relation of steps to units (R2-a, R2-b, R2-c) | Open; this design assumes R2-a | G1 |
| O4 | Default display preference | Fallback applied: `complete` | G1 |
| O5 | Seeding and attach mechanism | Fallback applied: test-support helper | G1 |
| O6 | Study logistics | Open | G3 |
| O7 | Thresholds and Azure quotas | Open; provisional values in the protocol | G2 |
| O8 | Does the five-prompt cap count repairs | Fallback: counts prompts | G2 |
| O9 | Interface strings in six languages | Fallback applied | G1 |
| O10 | Stale flag documentation | Fallback applied: fix in the same change | G1 |
| O11 | Authorship and sign-off of stimulus content | Open | G1 for E3 fixtures; G3 |
| O12 | Cytoscape dead dependency | Fallback: leave | none |
| O13 | First-slice scope | **Settled by the owner:** client slice plus server flag plus standalone validator; no registry entry | done |
| O14 | Ask mechanism (range-free builder or prefilled composer) | **Open**; Ask itself stays in Rung 2 | Step S1.7 |
| O15 | Arm A information parity | Fallback applied through an authoring rule (below) | G1 |
| O16 | Storage form | Fallback applied: message metadata | G1 |

**Other unverified items:** how `web/contracts/schema/openapi.json` is refreshed **[U]**; whether lazy chunks count toward the route budget **[U]**; whether an older reader ignores an unknown `lesson_figures` key beyond the web adapters that read named keys **[V]**; CJK and long-label rendering in the SVG **[U]**; Unicode category parity between Python and Node for the charset rule **[U]**.

**Prerequisites per gate.**

| Gate | Needs | Allows |
| --- | --- | --- |
| G0 | Owner approval after re-review (O1) | Stage planning |
| G1 | G0; O3, O5, O9, O11 (for E3 fixtures); O14 for S1.7 only | Slice steps S1.1 to S1.6 (and S1.7 after O14); E3, E4, E5 |
| G2 | G1 complete; O7, O8 | E2: at most five live prompts |
| G3 | Written protocol finalized; O6, O11 | E0 and its harness |
| G4 | Admission test (protocol section 11) | E1 (not in this phase) |

## Critical User Journeys (CUJs)

### CUJ 1: Learner reads a seeded or reloaded lesson with a figure (audio off)

* **Given:** the flag is on; reader, explorations and capabilities allow figures; the display preference is `stepwise`; the lesson message was loaded from history and carries a valid `lesson_figures` item for unit 3. (A live-streamed lesson shows no figure until history reload, because nothing writes the record before the DONE event.)
* **When:** the learner reaches unit 3 and presses Next step.
* **Then:** unit 3's text appears as today; below it the figure shows step 1 of N with its caption and a text version listing only revealed steps; each Next reveals the next step's elements together; Back and Restart work; no audio starts; no coordinator event is sent.

### CUJ 2: Quiet-mode audio lesson

* **Given:** the Quiet experience is running (coordinator enabled) and unit 3's clip starts.
* **When:** playback starts.
* **Then:** step 1 is visible; steps advance only when the learner presses Next; the clip's end completes the unit by the receipt rule, independent of the figure; reaching the last step never completes a unit.

### CUJ 3: Learner asks about an element

* **Given:** the figure shows step 3 and Ask is available (the mechanism is owner gate O14).
* **When:** the learner selects "output node" (click, or Enter on the list button), edits the default question and presses Ask about this.
* **Then:** the element is highlighted and announced; an ordinary Selection Tutor question is created by the Ask contract (unit anchor in whitelisted fields, step, element label and code-generated facts in the question text); narration stops through the coordinator's interrupt; Little Aven answers; closing it leaves the figure at step 3. See the [walkthrough](teaching_board_rung0_2/interruption_walkthrough.md).

### CUJ 4: Stale, invalid or reloaded record

* **Given:** the learner reloads, or the message was regenerated, or the stored plan fails validation, or `unit_hash` no longer matches.
* **When:** the page renders the message.
* **Then:** a matching valid plan renders at the pointer restored from `sessionStorage` (else step 1); an invalid or stale record shows the lesson text only, with no figure text; no model is called to repair it.

### CUJ 5: Valid plan, but the figure fails to render

* **Given:** the lazy chunk fails to load or the component throws.
* **When:** the unit renders.
* **Then:** the unit's own text and controls remain; the figure area shows a short note and the failure is counted; no figure text is shown (the text generator is in the same lazy chunk); other units are unaffected because the figure has its own error boundary (the `LessonUnits` boundary would blank the whole message **[V\*]**).

### CUJ 6: Topic that does not need a figure

* **Given:** a definitional lesson.
* **When:** it is authored (E0) or planned (E2).
* **Then:** no figure is attached or proposed. The absence is correct and is measured (unnecessary visual frequency).

## Risks and Mitigations

| # | Risk | Mitigation | Where |
| --- | --- | --- | --- |
| 1 | No learning effect from figures | Pre-registered stop rules; stop at Rung 1 or earlier; a pilot never supports "build further" or "do not build further" alone | Protocol sections 6, 9 |
| 2 | Authored content overstates what a live planner delivers | E0 is labeled a ceiling; E2 tests live planning separately | Protocol sections 2, 8 |
| 3 | Lazy chunk fails or is slow | Own error boundary, text fallback, `chunk_load_failed` count, measured first-open latency | CUJ 5; acceptance spec section 3 |
| 4 | Stale record attached to a regenerated unit | `unit_hash` and `unit_id` checks on every render; inert on mismatch; no model repair | ADR-3 |
| 5 | Audio-only learner without a screen reader gets no figure information | Stated as a known gap (A11Y-6); audited manually; not hidden | Acceptance spec section 2 |
| 6 | The unreleased Explainer base is built on | Figure code never starts or gates audio; primary arms use no audio; the flag requires existing gates | ADR-8 |
| 7 | Ask path rework (the mechanism is undecided and the existing path needs a `Range`) | Owner gate O14; the Ask contract is fixed in advance; S1.7 is separate and last | ADR-6 |
| 8 | Label text enters a tutor prompt | Character rules, delimited quoted block, treated as data; residual accepted | SEC-14 |
| 9 | Route budget exceeded | Lazy loading; static stub minimal; one build to confirm; budget raise is an owner decision | Acceptance spec section 3 |
| 10 | Seeding diverges from the production path | The helper inserts through `store.add_message` with units computed by the repository's own splitter | ADR-3 |
| 11 | Pilot is underpowered | Estimation and usability only; confidence intervals; Phase L sized for 0.4 | Protocol section 6 |

## Technical Plan (Architecture)

### Evidence that shapes the design

| Fact | Label | Source |
| --- | --- | --- |
| A lesson turn is an ordinary chat turn; the lesson extension owns no tools and its `augment_kwargs` returns kwargs unchanged | [V] | `capabilities/lesson/loop.py:37-40,87-95` |
| Prose around a tool call in a lesson turn is published unless a discard policy exists; a discard hook exists in three other capabilities | [V] / [V\*] | `agents/loop/agent_loop.py:750-762`; `visualizers/loop_capability.py:109` |
| Units are stamped at message insert from the final text; Python has `unit_hash`, `unit_id`, `lesson_units_metadata(content)` | [V] | `services/session/turns/executor.py:1184-1204`; `capabilities/lesson/units.py:69-75,233` |
| Nothing updates `metadata_json` after insert; only INSERTs write it; `import_session` writes unvalidated metadata | [V] / [V\*] | `services/session/sqlite_store.py:521,2350,2499,2715` |
| Message metadata is returned unchanged and untruncated; the event preview applies to events only | [V] | `sqlite_store.py:2794-2814`; `services/session/event_preview.py:14-15` |
| The web exports a synchronous `unitHash(text)` and `unitId(ordinal, text)` | [V] | `web/lib/lesson-units.ts:78-79,126,130` |
| Selection-tutor context keeps a fixed key list; unknown keys are dropped; `selected_text` must be grounded in the stored message | [V] / [V\*] | `services/session/_turn_runtime_shared.py:1195-1225,1307-1322` |
| The existing Selection Tutor send uses a DOM `Range` and a fixed action string; a streaming thread drops the send with an error string | [V] | `web/components/chat/home/SelectionLearningLayer.tsx:176-195,225` |
| Speech playback has start, whole or partial end, error and stop only | [V] | `web/lib/speech-playback.ts:6-11` |
| The coordinator is disabled when the explanation experience is not enabled (audio off) | [V] | `web/features/chat/model/explanation.ts:314-315` |
| Flags default true in code; one docstring and one spec line say otherwise; a test asserts the exact seven-key dict | [V] | `services/config/runtime_settings.py:44-52,1548`; `tests/services/config/test_runtime_settings.py:73-82` |
| Checkpoint rejects unknown fields; `v` fixed at 1; 64 KiB; read failure silently disables the experience | [V\*] | `learning_experience.py:24,37-38,117-123`; `learning_mode.py:69-76` |
| Narration sees five text fields only | [V] | `capabilities/lesson/explainer.py:24-30` |
| `lesson_units` reach the web through several files (adapter, context, list, workspace, quiz tab) | [V] / [V\*] | `web/features/chat/ChatStateAdapter.tsx:357,2108,2308`; `web/context/QuizFollowupContext.tsx:65,976`; `ChatMessageList.tsx:182,712`; `ChatWorkspace.tsx:1853`; `QuizFollowupTabBody.tsx:611-620` |
| No app-origin CSP; route budget 1020 KB for `/chat`; lazy chunks probably not counted | [V\*] / [U] | `web/scripts/route_budgets.mjs:13-14` |
| No Excalidraw or tldraw in the repo; `cytoscape` declared and unused | [V\*] | `recon_frontend.md` Q10 |

### Components

```text
        authored fixture (E0)               live planner (after E0, gated O2)
                |                                       |
                v                                       v
   test-support helper inserts the whole assistant message (text, lesson_units,
   lesson_figures) through store.add_message  --- validates with figures.py first
                |
                v
   messages.metadata_json.lesson_figures        (session detail returns it unchanged)
                |
                v
   web adapters copy it next to lessonUnits  ->  LessonUnits mount rules (below)
                |
                v   (lazy chunk)
   validate on read -> bind (unit_id, unit_hash) -> calculators -> layout -> SVG
                |
   FigureView: stepper (view state), text version, element select, Ask about this
        |                                              |
        v                                              v
   dt:figure events (local only)          ordinary Selection Tutor question (turn)
```

The coordinator, narration, checkpoint and turn pipeline are unchanged. The figure never writes to them. The coordinator is read for display only.

### Data model

The stored item (ADR-3): `figure_id`, `unit_id`, `unit_hash`, `plan`, `provenance {producer, vocab_version, created_at}`. At most 16 KiB per item including provenance; at most 3 items per message; at most 1 per unit; over-limit values are rejected, never truncated. Appendix A specifies the plan exactly.

### Information parity rule (O15 fallback implemented as an authoring rule)

The owner's arm definitions stay as written: Arm A is the existing text, KaTeX and Mermaid lesson; Arm B is the same lesson plus a static completed figure. To stop B minus A from measuring extra information, **every fact and number the figure shows (and the figure's text version restates) must also appear in the authored lesson text used in all arms**. A fixture parity check (E3) confirms that each `{value:...}` number and each label relationship in a plan appears in the lesson text. The text version in B and C is a restatement, not new information. No extra text widget is added to Arm A.

### Rendering and verification

* **Layout** is deterministic (appendix A). The plan holds integer ranks; the layout function assigns positions.
* **Calculators** (browser, TypeScript): `mlp_backprop_v1` forward, loss, backward and one update; `circle_parts_v1` geometry. One formatter for all values.
* **Runtime checks (read):** schema and limits, id uniqueness and references, step references, binding, digit rule, and equality between numbers drawn and numbers in the text equivalent. A failure makes the figure inert with a reason code.
* **E3 checks (tests):** finite-difference gradient check, parity with an independent pure-Python reference, corruption cases. They are not repeated at runtime (the code under test is the same reviewed code).
* **Markup:** React builds `<svg>` children from validated values; each element has `data-fig-id`. No `dangerouslySetInnerHTML`, no iframe, no free SVG or HTML. Theming reuses `web/components/visualize/svg-theme.css` classes inside a `.dt-svg-root` wrapper **[V\*]**.

### Mount rules (`LessonUnits`)

A figure mounts for a unit only when **all** hold: flag `figures` on; `reader` on; (for Ask) `explorations` on; the message is settled and units are not provisional; the units validate and `LessonUnits` renders per-unit DOM (when it falls back to `WholeMessage`, no figure and no note appear); a validated record binds to this unit's `unit_id` and `unit_hash`; the display preference is not `off`. Messages with interleaved tool segments never mount units, so they never show figures **[V\*]**. The figure sits after `AssistantResponse` inside the unit wrapper; figure keyboard events stop propagation (the unit host handles arrow keys and Enter **[V\*]**); figure captions and text version are excluded from the selection popover (the server would reject selections not grounded in the stored text). Pointer state lives in a store keyed by `(message_id, unit_id, unit_hash, figure_id)`, not in an ordinal-keyed child (ADR-5).

### Display modes

* **`complete` (Arm B):** all steps' elements visible; step list with captions; no stepper; no step highlight; element selection and the full text version available; Ask follows O14.
* **`stepwise` (Arm C):** step 1 visible; Next, Back, Restart; the text version lists only revealed steps; highlight for the current step.
* **`off`:** nothing figure-related.

### Step pointer, interruption and replay

ADR-5 and the [walkthrough](teaching_board_rung0_2/interruption_walkthrough.md). The pointer is view state; it survives interruption, Little Aven open and close, and pause or resume; it resets on a key change or "Restart steps"; it never completes the unit; it persists only in `sessionStorage`. Two tabs diverge and reload can leave pointer and audio position inconsistent: accepted limits.

### Asking about an element

ADR-6. Ask is a Rung 2 requirement. Its contract is fixed (select, then Ask; question text form; unit anchor in whitelisted fields; `selected_text` from the unit's stored text; `begin()` interrupt; disabled while the thread is streaming or capabilities are off). The mechanism is owner gate O14.

### Flag, preference and rollback

ADR-8: `lesson_experience.figures` default false; preference `off | complete | stepwise` (default `complete`); fail closed; flag off leaves everything else unchanged.

## Alternatives Considered

### Alternative A: Shared Excalidraw board with operation log and executor

* **Pros:** Learner drawing, annotation, multi-writer growth.
* **Cons:** No native math, layout or reveal; unvalidated `updateScene`; no canvas screen-reader support; unverified Next 16 fit; 46.8 MB unpacked in a route already at budget **[X]/[V\*]**; infrastructure for a second writer the first lesson does not have.
* **Reason for Rejection:** Premature. Admission needs a named learner-drawing act that deterministic SVG, highlight and typed interactions cannot serve, with a measurable benefit.

### Alternative B: Mount `submit_visualization` in lesson turns

* **Pros:** Smallest diff; reuses validation and retry.
* **Cons:** Prose around the call enters the stored answer unless a discard policy is added (cheap; the hook exists elsewhere) **[V]/[V\*]**; unit ids unknown at call time **[V]**; plan competes with prose in an 8000-token round; usage not separable; failures not logged **[V\*]**.
* **Reason for Rejection (Rungs 1 and 2):** No live planner before E0. Option 1 of gate O2.

### Alternative C: Derived figure-planning turn like narration

* **Pros:** Turn ownership, cancellation, separate usage **[V\*]**.
* **Cons:** Large footprint; session lease conflicts; unsupported on PocketBase **[V\*]**.
* **Reason for Rejection (Rungs 1 and 2):** Same. Option 2 of gate O2.

### Alternative D: New table or artifact store

* **Pros:** Immutable artifacts; no growth of message rows.
* **Cons:** New DDL without a version table; new read path; branch-copy rules **[V\*]**.
* **Reason for Rejection:** `metadata_json` works without migration **[V]**. Owner gate O16 (fallback applied).

### Alternative E: Figure inside a lesson-text fence

* **Pros:** Travels with the text.
* **Cons:** Splitter and narration effects unverified; changes unit ids **[U]**.
* **Reason for Rejection:** Unverified; the metadata path is verified.

### Alternative F: Flexible model-supplied graph as the only form

* **Pros:** One general mechanism.
* **Cons:** Larger failure surface; bigger layout and validator.
* **Reason for Rejection as the first build:** Build cost. Templates are built; whether a model can fill them is E2's question. Whether templates *suffice* is not decided by evidence in this phase.

### Alternative G: New coordinator target kind or checkpoint field

* **Pros:** Server-visible position; cross-device resume.
* **Cons:** Target kinds are closed in four code locations; the checkpoint is strict with silent read failure; a new version makes older readers disable the experience **[V\*]**.
* **Reason for Rejection:** No Rung 0 to 2 requirement needs it.

### Alternative H: Timer-driven step advance from clip duration

* **Pros:** Hands-free feel.
* **Cons:** The wrapper does not surface duration or time events (the underlying audio object has them, an additive callback is small); seeks, rate changes and different recap and full scripts drift **[V]/[U]**.
* **Reason for Rejection:** Learner-paced stepping is the Claim 2 contrast; option R2-c of gate O3.

### Alternative I: Hand-authored per-step static images (no code-drawn figure)

* **Pros:** No renderer, validator or calculator; testable with a slide deck.
* **Cons:** Cannot test element highlighting, pointing, a text equivalent from typed data, code-computed numbers, or the stale-record and interruption behaviours the product would need. It tests Claim 1 and a crude Claim 2 only.
* **Reason for Rejection:** It answers whether pictures help, not whether this product design works. It remains a cheaper **pre-pilot** the owner may run before G1, outside the product.

### Alternative J: Client-only fixtures keyed by unit id (no server flag, no Python validator)

* **Pros:** Smallest slice.
* **Cons:** No server switch for a learner-facing rollout; no shared fixtures with the Python splitter.
* **Reason for Rejection:** The owner required a default-off flag respecting existing gates. (Owner gate O13, settled.)

### Alternative K: An authored `svg` or Mermaid visualization with a reveal field

* **Pros:** Uses the existing visualize renderers.
* **Cons:** Raw SVG strings from an author or model are not typed; Mermaid has no stable step or element ids; the viewer is mounted only for visualize messages and statically imports Mermaid **[V\*]**.
* **Reason for Rejection:** Fails the typed, stable-id and text-equivalent requirements.

--------------------------------------------------------------------------------

## Non-Functional Requirements

Enforceable specifications with enforcement class and test for each ID are in [acceptance_spec.md](teaching_board_rung0_2/acceptance_spec.md).

* **Security:** allow-listed vocabulary, forbidden element list, strict text limits, validate on write and read, vocabulary versioning, per-user scoping through the existing store, bounded steps and bytes, numeric computation in reviewed code, external and learner text as data.
* **Accessibility:** text equivalent per step from the same data, keyboard operation, no animation in v1, no colour-only meaning, screen-reader and audio-only learners in the manual audit (the audio-only gap is known), responsive layout, i18n for en, zh, de, pl (required) and fr, uk (floors).
* **Cost and deployment:** Azure gpt-4.1-mini only; free-tier single VM; E2 capped at five prompts; at most two completions per plan; hard deadline; sequential calls; no server rendering. Rungs 1 and 2 as designed add no model call.
* **Observability:** reason-code enum, local `dt:figure` events, structured `lesson.figure` log lines once a producer or attach path exists, dedicated usage source for any model call, kill switch (the flag), bounded retention.
* **Release and rollback:** default-off flag; stale flag documentation corrected in the same change; rollback table in the acceptance spec.

### Additional Resources

* Evidence: `spec/egm/research/rung0-2-design/`, `spec/egm/research/teaching-environment/`.
* Existing evaluation instruments: the 0/1/2 content rubric and blind pairwise protocol with Cohen's kappa (`spec/egm/design_draft_slice1.md:660-670` **[V\*]**), the routing dataset with a backpropagation prompt, the usage ledger **[V\*]**.
* No-cost scripted fixtures: `deeptutor/testing/turn_fixture.py`, `web/scripts/e2e-fixture-stack.mjs --explainer`, `web/tests/e2e/fixtures/explainer-server.py` **[V\*]**.

### Future Improvements

* **The idea:** A live planner and its attach method (gate O2).
* **The idea:** R2-b figures spanning units, or duration-driven advance (R2-c), if E5 supports them.
* **The idea:** A model-supplied graph or model-chosen parameters, if E2 supports them.
* **The idea:** A registry entry or tool path for figures, if the owner wants them in the Visualize capability.
* **The idea:** Rung 3, only after the protocol's admission test. Candidate acts: a tutor circle or learner construction line that a stable-id highlight cannot express (models read hand sketches poorly **[X]**, unverified effect sizes).
* **The idea:** Server-visible step position (needs a checkpoint version and migration).
* **The idea:** GeoGebra for the circle stimulus. It loads from a CDN and its license is non-commercial only **[X]/[U]**, so the circle stimulus is an SVG template instead.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

This plan describes work that is **not authorized**. It exists so reviewers can judge readiness. Work proceeds in gated steps; G1 authorizes S1.1 to S1.6, and S1.7 after owner gate O14. There are no later "slices" in the repository: E2 and E0 run from scratch and harness material outside it. No code is written in this phase.

### Vocabulary specification `fig1` (appendix A, exact)

**Record and common rules**

* Item fields: `figure_id` (`^[a-z][a-z0-9_]{0,23}$`), `unit_id`, `unit_hash` (64 hex), `plan`, `provenance {producer: "authored", vocab_version: "fig1", created_at (ISO date-time)}`. Unknown keys at any nesting level are rejected (`forbidden_field`), including `__proto__`, `constructor`, `prototype`.
* Plan common fields: `template` (enumeration), `title` (<= 160), `alt_text` (<= 2000), `steps` (2 to 8). Step: `id` (`^[a-z][a-z0-9_]{0,23}$`, unique), `reveal` (list of element or group ids, 1 to 4 groups per step as a soft limit), `highlight` (subset of ids already revealed or revealed in this step), `caption` (<= 140). Over-limit values are rejected, not truncated.
* **Text rule.** Text is Unicode NFC (else `charset_invalid`). Allowed characters: general categories Lu, Ll, Lt, Lm, Lo, Nd, Nl, No, Mn, Mc and Zs, plus `. , ; : ! ? - ' ( ) /`. Everything else (controls, format characters such as bidirectional overrides and zero-width characters, `<`, `>`, backtick, `&`, symbols) is rejected. Python and TypeScript use explicit category tests (`unicodedata.category` and `\p{...}`); fixtures use only code points whose category is stable across the Unicode versions of current Python 3 and Node **[U]**; a test pins the allowed and rejected sets.
* **Digit rule** (calculator templates only). After removing placeholders `{value:<name>}`, a caption contains no `Nd` character. A label must match `^\p{L}{1,3}[0-9]{0,2}$`. `process_flow_v1` labels may contain digits.
* **Placeholders.** `{value:<name>}`, at most 6 per caption; a name must be in the template's catalogue and available at that step (below).
* **Number format.** One function: fixed 3 decimals; `-0.000` becomes `0.000`.
* **Element ids** (DOM `data-fig-id`): `fig:<figure_id>:<kind>:<local>` with `<kind>` one of `node`, `edge`, `part`, `value`, `group`.

**Template `mlp_backprop_v1`**

* Plan field `preset` (enumeration). One hidden layer, no biases. Network `[n_in, n_hid, n_out]` with `n_in` <= 3, `n_hid` <= 3, `n_out` = 1; at most 7 nodes and 12 edges; weights `w1_{j}_{i}` (hidden `j`, input `i`) and `w2_{k}_{j}` (output `k`, hidden `j`).
* Forward: `zh_j = sum_i w1_j_i * x_i`; `ah_j = f(zh_j)`; `zo_k = sum_j w2_k_j * ah_j`; `ao_k = g(zo_k)`.
* Loss: `L = 1/2 * sum_k (ao_k - t_k)^2`.
* Backward: `do_k = (ao_k - t_k) * g'(zo_k)`; `gw2_k_j = do_k * ah_j`; `dh_j = (sum_k w2_k_j * do_k) * f'(zh_j)`; `gw1_j_i = dh_j * x_i`.
* Update: `nw = w - eta * gw`, with `eta = 0.5`.
* Activations: sigmoid `s(z)=1/(1+e^-z)`, `s'(z)=s(z)(1-s(z))`; tanh with `1 - tanh^2`; relu with `1` for `z > 0` else `0`; linear with `1`. **Relu kink rule:** every relu pre-activation must satisfy `|z| >= 1e-3`; the validator rejects a preset and the E3 perturbation generator skips a perturbation that violates it.
* Presets (all values in [-2, 2] with one decimal; `eta = 0.5`):

| Preset | `[n_in, n_hid, n_out]` | Hidden / output | Inputs | W1 (rows = hidden) | W2 | Target |
| --- | --- | --- | --- | --- | --- | --- |
| `p111_sigmoid` | [1,1,1] | sigmoid / sigmoid | [0.5] | [[0.8]] | [[-0.6]] | [0.2] |
| `p221_sigmoid` | [2,2,1] | sigmoid / sigmoid | [0.5, 0.8] | [[0.4,-0.2],[0.3,0.6]] | [[0.5,-0.4]] | [1.0] |
| `p231_tanh` | [2,3,1] | tanh / linear | [0.6,-0.5] | [[0.3,0.5],[-0.4,0.2],[0.1,-0.6]] | [[0.7,-0.3,0.4]] | [0.5] |
| `p221_relu` | [2,2,1] | relu / linear | [1.0, 0.5] | [[0.6,-0.2],[-0.3,0.8]] | [[0.5,0.4]] | [1.0] |

* **Pinned hand values** for `p111_sigmoid` (3 decimals; computed by the author with the formulas above, to be re-computed independently in E3): `zh=0.400`, `ah=0.599`, `zo=-0.359`, `ao=0.411`, `L=0.022`, `do=0.051`, `gw2=0.031`, `dh=-0.007`, `gw1=-0.004`, `nw1=0.802`, `nw2=-0.615`. The Python reference must reproduce these before the finite-difference check is trusted.
* Canonical steps (a plan's `steps` must be a prefix of this order starting at `network`, 2 to 8 steps, names fixed): `network` (nodes and edges), `inputs` (input values), `forward_hidden`, `forward_output`, `loss`, `backward_output`, `backward_hidden`, `update`.
* Placeholder availability: `x_i`, `w1_j_i`, `w2_k_j` from `inputs`; `zh_j`, `ah_j` from `forward_hidden`; `zo_k`, `ao_k` from `forward_output`; `loss`, `t_k` from `loss`; `do_k`, `gw2_k_j` from `backward_output`; `dh_j`, `gw1_j_i` from `backward_hidden`; `nw1_j_i`, `nw2_k_j` from `update`. Reveal groups: `inputs`, `hidden_nodes`, `output_nodes`, `edges_l1`, `edges_l2`, `values_hidden`, `values_output`, `values_edges`.
* Layout: ranks 0 (inputs), 1 (hidden), 2 (output), assigned by the template.

**Template `process_flow_v1`**

* Plan fields `nodes` (<= 12), `edges` (<= 24). Node: `id`, `label` (<= 24), `kind` (`input`, `process`, `output`), `rank` (integer 0 to 5). Edge: `id`, `from`, `to`, optional `label` (<= 24). The graph must be acyclic, have no edge within one rank and no edge from a higher to a lower rank. No calculators. Labels may contain digits.
* Reveal ids are node and edge ids.

**Template `circle_parts_v1`**

* Plan fields `radius` (integer 1 to 10), optional `chord` (one decimal, 0 < c < 2r). Parts: `circle`, `center`, `radius`, `diameter`, `chord`. Canonical steps (prefix, 2 to 5): `circle`, `center`, `radius`, `diameter`, `chord`. Placeholders `r`, `d` (= `2r`), `c`. Reveal groups equal the part names. Geometry in a fixed 100 by 100 viewBox: circle at (50, 50) with drawn radius 40, radius line at 30 degrees, diameter horizontal, chord horizontal at distance `sqrt(r^2 - (c/2)^2)` scaled by `40/r` from the center.

**Layout (graph templates)**

* viewBox width `160 * (rank_count)`, height `max(160, 70 * max_rows + 40)`. Node box 120 by 40; column `x = 80 + 160 * rank`; rows in order of node appearance within a rank, vertically centered per rank: `y = 40 + 70 * row + 35 * (max_rows - rows_in_rank)`. Edges are straight lines from the right-middle of the source box to the left-middle of the target box with an arrowhead; weight and gradient values appear on edge midpoints for `mlp_backprop_v1`.
* The SVG scales by viewBox to the container width; below a 360 px container, the text version is shown first and the drawing is optional.

**Text version.** Step sentences are built from `t()` keys in `web/locales/<lang>/app.json` with named placeholders (one key per canonical step per template, plus generic keys for process and element sentences), so number formatting and phrase frames come from the same code path; machine-drafted translations are flagged for native review (O9).

**Validator rules and reason codes** (both languages; each has a fixture):

| Rule | Reason code |
| --- | --- |
| Unknown key, forbidden field, coordinate field, URL or scheme string, markup | `forbidden_field` |
| Type or shape wrong, missing field, template or preset unknown | `schema_invalid`, `unknown_template`, `unknown_preset` |
| Over any limit (bytes, items, steps, nodes, edges, text length) | `limit_exceeded` |
| Non-NFC or disallowed character | `charset_invalid` |
| Digit rule violated in a calculator template | `digit_rule` |
| Duplicate id | `duplicate_id` |
| Unknown reference (edge endpoint, reveal, highlight, placeholder) | `dangling_ref` |
| Steps not a canonical prefix or placeholder unavailable at that step | `step_ref_invalid` |
| `unit_id` not found | `unit_not_found` |
| `unit_hash` differs from the recomputed hash | `unit_hash_mismatch` |
| `vocab_version` not `fig1` | `unknown_vocab` |
| Structural or text-number disagreement at runtime | `verify_failed` |
| Flag off | `flag_off` |
| Lazy chunk fails to load; component throws | `chunk_load_failed`, `render_error` |

Reason codes `timeout` and `provider_error` apply only when a live producer exists.

### Ordered steps with exit checks

| Step | Work | Exit check |
| --- | --- | --- |
| S1.1 Flag and contract | Flag, env override, docstring fix, router model, web mapper, OpenAPI schema and generated types, flag tests, config spec | `pytest tests/services/config tests/api`; `npm run contracts:check`; `npm run typecheck`; default is false |
| S1.2 Vocabulary and validators | `figures.py`, `lesson-figures.ts`, shared fixture file, Python reference, validator tests in both languages | Both validators agree on every fixture; reason codes match |
| S1.3 Calculators, layout, text | `figure-calc.ts`, `figure-layout.ts`, `figure-text.ts`, locale strings, E3 tests | E3 passes: 4 presets and 20 perturbations within tolerance; every corruption rejected |
| S1.4 `FigureView` (unmounted) | Component, pointer store, preference hook, CSS | Component tests pass; `eslint --max-warnings 0` on the new files; the chunk builds |
| S1.5 Plumbing and mount | Adapters, list, workspace, `LessonUnits` props and mount rules | E4 cases 1 to 12 pass; flag off mounts nothing and fetches no chunk |
| S1.6 Seeding helper and e2e | Test-support helper, fixture-stack extension, Playwright project | Figure journeys run individually (the full e2e suite is flaky under memory pressure on this machine, per the owner's memory) |
| S1.7 Ask (blocked by O14) | Mechanism per the chosen option; contract tests | E5 cases pass; question text matches the contract |
| S1.8 Specs and docs | Contract and spec updates | `contracts:check`, `architecture:check`, `i18n:check` pass; stale flag docs corrected |

### Target Files to Create/Modify

#### Backend

1. `deeptutor/services/config/runtime_settings.py` (Modify) [S1.1]
   * Add `"figures": False` to `lesson_experience` defaults (`:44-52`); add `DEEPTUTOR_LESSON_FIGURES` to the env override tuple (`:954-966`); replace the `lesson_flags()` docstring (`:1548`) with "Supported lesson features default on; explicit disable is respected."
2. `deeptutor/api/routers/sessions.py` (Modify) [S1.1]
   * Add `figures: bool` to `LessonExperienceFlags` (`:47-54`).
3. `tests/services/config/test_runtime_settings.py` (Modify) [S1.1]
   * Update the exact dict assertion (`:73-82`) for the eighth key; add: `figures` default false, env override honored, explicit false respected.
4. `deeptutor/capabilities/lesson/figures.py` (Create) [S1.2]
   * Constants (limits, enumerations, presets as data), `validate_lesson_figures(metadata, message_content)` (recomputes units with `lesson_units_metadata`), `validate_plan(plan)`, reason-code enum. Pure functions: no model calls, no I/O, no registry.
5. `tests/capabilities/test_lesson_figures.py` (Create) [S1.2]
   * Runs `tests/fixtures/lesson_figure_cases.json` through the validator.
6. `tests/fixtures/lesson_figure_cases.json` (Create) [S1.2]
   * Valid plans for the three templates; invalid cases per reason code; hash and id mismatch cases; text-rule cases.
7. `tests/capabilities/mlp_reference.py` (Create, tests only) [S1.2]
   * Independent pure-Python forward, backward, finite-difference and the update, with the stated loss; generates the numeric fixtures `tests/fixtures/lesson_figure_numbers.json` consumed by the TypeScript tests.
8. `tests/fixtures/lesson_figure_numbers.json` (Create, generated by item 7) [S1.2]
   * Expected values for the four presets and 20 seeded perturbations.
9. `deeptutor/testing/figure_seed.py` (Create) [S1.6]
   * Test-support helper: given a session id, a user turn text, assistant text and a list of plan items, computes `lesson_units` with `lesson_units_metadata`, binds each item's `unit_id` and `unit_hash`, calls `validate_lesson_figures`, and inserts the whole assistant message through `store.add_message`.
10. `web/tests/e2e/fixtures/explainer-server.py` (Modify) [S1.6]
    * Call the helper to seed lessons with figures at start; enable `DEEPTUTOR_LESSON_FIGURES`; the current `seed_home` seeds settings only (`:201-216`).
11. Specs (Modify) [S1.8]: `spec/backend/capabilities-lesson.md`, `spec/backend/api-sessions.md`, `spec/backend/services/config.md` (fix `:240`, list the eighth key and env), `spec/backend/services/session-stores.md` (figures unsupported on PocketBase), `spec/backend/services/session-turns.md`, `spec/backend/api-contracts.md`, `spec/backend/testing.md`.

No change: `deeptutor/visualizers/*`, `deeptutor/capabilities/lesson/loop.py`, `units.py`, `explainer.py`, the executor, the store, the checkpoint, narration, `.importlinter`.

#### Web

12. `web/contracts/schema/openapi.json` (Modify) and `web/contracts/generated/api.ts` (Regenerate) [S1.1]
    * Add `figures` to `LessonExperienceFlags` (`:5666-5704`); refresh by the repository's export process **[U]** (`scripts/export_frontend_contracts.py`), then `npm run contracts:generate`; check with `contracts:check`.
13. `web/lib/session-api.ts` (Modify) [S1.1]
    * Map `figures` in the lesson capabilities type and the disabled default (`:32-37,44-58`).
14. `web/lib/lesson-figures.ts` (Create) [S1.2]
    * Types, limits, `validateLessonFigures(meta, content)` using `validateLessonUnits` and `unitHash`, reason codes, inert result.
15. `web/lib/figure-calc.ts` (Create) [S1.3]
    * `mlp_backprop_v1` and `circle_parts_v1` calculators, the formatter.
16. `web/lib/figure-layout.ts` (Create) [S1.3]
    * The layout algorithm in appendix A.
17. `web/lib/figure-text.ts` (Create) [S1.3]
    * Per-step text, text version, Ask question builder (calls `t()`).
18. `web/lib/figure-pointer.ts` (Create) [S1.4]
    * Store keyed by `(message_id, unit_id, unit_hash, figure_id)`; `sessionStorage` persistence in try/catch.
19. `web/hooks/useFigureDisplayPreference.ts` (Create) [S1.4]
    * `off | complete | stepwise` in `localStorage` in try/catch; default `complete`.
20. `web/components/chat/home/FigureView.tsx` and `web/components/chat/home/figure-view.css` (Create) [S1.4]
    * SVG component inside a `.dt-svg-root` wrapper importing the `svg-theme.css` classes; stepper, text version, element list, Ask button (wired in S1.7), `dt:figure` events, own error boundary, `complete` and `stepwise` modes. Loaded with `next/dynamic({ssr:false})` through a small static stub.
21. `web/components/chat/home/LessonUnits.tsx` (Modify) [S1.5]
    * Add props (`figures`, `messageId`, `flags`, `preference`, and the Ask callback after O14); apply the mount rules; keyboard stop-propagation; selection exclusion; per-figure state keyed as ADR-5.
22. `web/features/chat/ChatStateAdapter.tsx` (Modify) [S1.5]
    * Carry `metadata.lesson_figures` next to `lessonUnits` at the history path (`:2108-2110`), the type (`:357`), the reducers and the settled-message path; the live DONE path does not carry figures (stated limit).
23. `web/features/chat/messages/ChatMessageList.tsx`, `web/features/chat/ChatWorkspace.tsx` (Modify) [S1.5]
    * Thread `lessonFigures`, the flag and the preference to `LessonUnits` (`ChatMessageList.tsx:182,712,954`; `ChatWorkspace.tsx:1853`).
24. `web/context/QuizFollowupContext.tsx`, `web/components/chat/home/QuizFollowupTabBody.tsx` (No change; decision recorded) [S1.5]
    * Figures are not shown on tutor replies (nothing writes `lesson_figures` there). A test confirms `LessonUnits` in this surface renders no figure.
25. `web/locales/{en,zh,de,pl,fr,uk}/app.json` (Modify) [S1.3, S1.4]
    * Keys for step frames, controls (Next step, Back, Restart steps, Text version, Ask about this, Figure unavailable, "step N of M", display options). `i18n:check` requires keys in en, zh, de, pl and placeholder parity; fr and uk have floors **[V\*]**. The `lib/` strings are scanned by `i18n_audit.mjs` and go through `t()`.
26. `web/playwright.config.ts` and `web/scripts/e2e-fixture-stack.mjs` (Modify) [S1.6]
    * Add a `figure-journeys` project and add the new audit file to the `ui-audit` `testIgnore` list (`playwright.config.ts:22-32`); extend the hard-coded project list (`e2e-fixture-stack.mjs:206`).
27. Specs (Modify) [S1.8]: `spec/web/lib-chat-session.md`, `spec/web/components-chat-home.md` (also fix `:277`), `spec/web/features-chat.md` (also fix `:440`), `spec/web/tests.md`, `spec/web/context.md`, `spec/web/components-quiz.md`, `spec/web/hooks.md`, `spec/web/contracts.md`.

#### Ask (blocked by owner gate O14) [S1.7]

28. Option 1 (range-free builder): `web/lib/selection-tutor.ts` (Modify: a builder producing the selection context without a `Range`), `web/components/chat/home/FigureView.tsx` (Modify: question input and send), `web/components/chat/home/SelectionLearningLayer.tsx` or its caller (Modify: expose the `begin()` interrupt), `LessonUnits.tsx`, `ChatMessageList.tsx`, `ChatWorkspace.tsx` (Modify: thread the callback).
29. Option 2 (prefill composer): `FigureView.tsx` (Modify: structured question text), the composer prefill hook in `ChatWorkspace.tsx` (Modify); no `selection-tutor.ts` change.

#### Tests

30. `web/tests/lesson-figures.test.ts`, `web/tests/figure-calc.test.ts` (Create) [S1.2, S1.3]; `web/tests/figure-view.spec.tsx` (Create) [S1.4, S1.5]; `web/tests/e2e/figure-journeys.audit.ts` (Create) [S1.6]; extend the existing explainer e2e only if needed.

Experiment harness and scripts (outside the repository, scratch; not committed): the E2 prompt script and the E0 study harness (arm assignment, `dt:figure` listener, JSONL writer).

### Verification Plan

* **Build:** `npm run build` in `web/`; `python scripts/check_architecture.py`.
* **Backend tests:** `.venv/Scripts/python.exe -m pytest tests/capabilities tests/services/config tests/api tests/services/session` (the owner's environment uses this interpreter; the system Python lacks runtime dependencies).
* **Web tests:** `npm run test:unit`, `npm run test:node`, `npm run typecheck`, `npm run lint`, `npm run architecture:check`, `npm run contracts:check`, `npm run i18n:check`.
* **New-file lint:** `npx eslint --max-warnings 0 <the new web files>`; the repository's a11y rules are warn-level only **[V\*]**.
* **Route budget:** `npm run perf:check` before and after; confirm with one build whether the lazy chunk is counted; report its gzip size and first-open latency separately; raising a budget is an owner decision.
* **E2E:** `explainer-journeys`, `lesson-journeys` and the new `figure-journeys`, each run individually.
* **Baseline integrity:** record the pre-change suite state first; the earlier baseline had 14 or more failures **[V\*]**, so no "clean suite" claim is made.
* **Test cases (ids map to protocol cases):**

| Id | File | Input | Expected |
| --- | --- | --- | --- |
| T-V01 to T-V20 | `test_lesson_figures.py`, `lesson-figures.test.ts` | One fixture per validator rule and reason code (appendix A) | The exact reason code, in both languages |
| T-V21 | both | Record copied to a message whose text differs | `unit_hash_mismatch` |
| T-V22 | both | `__proto__`, URL, coordinate field, bidirectional override, control character, non-NFC text | `forbidden_field` or `charset_invalid` |
| T-N01 | `figure-calc.test.ts` | Preset `p111_sigmoid` | The pinned hand values within `1e-3` (3-decimal display) and `1e-9` against the reference |
| T-N02 to T-N05 | same | Each of 4 presets | All quantities match `lesson_figure_numbers.json` |
| T-N06 | same | 20 seeded perturbations (relu kink skipped) | Analytic gradient equals finite difference within `1e-6*max(1,|g|)` |
| T-C01 to T-C12 | same | 12 corruptions: changed displayed value; swapped label; label to absent node; duplicate id; step references undeclared id; caption with a digit run; text equivalent disagreeing with the drawing; unknown vocab; hash mismatch; oversize payload; forbidden field; missing step text | Rejected with the reason code |
| T-C13 | same | Radius 1 to 10; chord bounds | `d = 2r`; out-of-range rejected |
| T-P01 | fixture parity | Each authored lesson fixture | Every figure fact and number appears in the lesson text (information parity rule) |
| T-U01 to T-U08 | `figure-view.spec.tsx` | Flag off; no record; streaming; unit rebuild; fallback `WholeMessage`; message with tool segments; quiz tab; stale hash | No figure mounts or the figure is inert as specified |
| E4-1 to E4-12 | `figure-view.spec.tsx`, e2e | The twelve cases in the protocol | As the protocol states, with a spy showing zero coordinator dispatches |
| E5-1 to E5-3 | same, e2e | Highlight, keyboard selection, question text, server acceptance, timing | As the protocol states (E5-1 and E5-2 require O14) |

* **Coverage requirement:** every reason code and every inert condition above has a case.

--------------------------------------------------------------------------------

*Drafted with EGM*
