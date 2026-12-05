# Lesson Figures: Rung 0 to 2 Validation Path for Visual Teaching

* **Author:** Claude (Sonnet 5.5), for the owner
* **Status:** Draft. Not approved. No implementation, dependency, provider, model or runtime change is authorized by this document. Section-by-section owner approval gates were not run (the owner asked for one end-to-end pass); the owner's approval gate before any implementation remains open.
* **Date:** 2026-11-05
* **Branch and baseline:** `teaching-environment`, HEAD `d29ff1789` (identical to `explainer` and `main`; only untracked files differ)
* **Predecessors:** [concepts_brief_teaching_environment.md](concepts_brief_teaching_environment.md) (revised brainstorm), [pre-review draft](concepts_brief_teaching_environment_v0_pre_review.md), [six-reviewer synthesis](goldfish_raw/teaching_environment_brainstorm_synthesis.md) (S01 to S26), [Conversational Explainer brief](concepts_brief.md) (unchanged). `spec/egm/design_draft_slice1.md` belongs to the earlier lesson work and is not touched.
* **Supporting files** (all under `spec/egm/teaching_board_rung0_2/`): [adr_lesson_figures.md](teaching_board_rung0_2/adr_lesson_figures.md), [experiment_protocol.md](teaching_board_rung0_2/experiment_protocol.md), [acceptance_spec.md](teaching_board_rung0_2/acceptance_spec.md), [interruption_walkthrough.md](teaching_board_rung0_2/interruption_walkthrough.md), [traceability.md](teaching_board_rung0_2/traceability.md), [owner_decisions.md](teaching_board_rung0_2/owner_decisions.md), [review_brief.md](teaching_board_rung0_2/review_brief.md). Recon evidence: `spec/egm/research/rung0-2-design/recon_backend.md`, `recon_frontend.md`, `recon_eval_and_specs.md`.

**Labels.** **[V]** re-read by the author at this HEAD. **[V\*]** reported by a recon agent that read the code at this HEAD; not re-read by the author. **[X]** external evidence. **[P]** proposed design. **[U]** unverified assumption. **[H]** product hypothesis. Recon reports found several stale file names and docs in the earlier research; where source and documents disagree, source wins and the conflict is stated.

--------------------------------------------------------------------------------

## Overview

DeepTutor should teach with explanation and useful visual representations, so a learner can follow a figure, interrupt, ask about it and continue without losing their place. The earlier brainstorm proposed a shared drawing board with an operation log and an Excalidraw lane. Six reviewers found that this solves a multi-writer problem the first lesson does not have, and that the test plan could not tell whether a visual helps at all.

This design narrows the first build to the smallest experiment that can answer: **is visual teaching worth building further?** It does that in three rungs:

* **Rung 0.** The existing Explainer with text, KaTeX and Mermaid. This is the baseline. It is measured, not assumed to work.
* **Rung 1.** One typed figure attached to one lesson unit, drawn by deterministic code, with a text equivalent and a no-figure fallback. Tests **Claim 1**: a figure improves the learner's experience over Rung 0.
* **Rung 2.** The same figure revealed step by step under learner control, with stable element ids for highlighting and for asking about an element. Tests **Claim 2**: stepwise reveal adds benefit over the identical completed figure.

**Claim 3** (a shared board the learner and tutor both draw on) is deferred. It needs a named learner-drawing need and its own authorization.

No new agent, no server-side canvas, no operation log, no new turn type and no new coordinator target kind are needed for Rungs 1 and 2.

## The Problem

* Text can explain backpropagation, but the learner must hold the network, the forward values, the computation graph and the gradient flow in mind at once. Whether a figure removes that burden is a **hypothesis [H]**. No published study of a live tutor that draws in step with speech and measures learning gain was found **[X]** (`research/teaching-environment/pedagogy_and_patterns.md`, Part B).
* The review found no stable baseline: the Explainer's I8 evaluation is incomplete, release is held, and the I8 results report transport and AI-reviewed content, not learner outcomes **[V\*]** (`spec/egm/conversational_explainer_i8_results.md:3-6`; `recon_eval_and_specs.md`).
* The "Explainer" in the code is three pieces: the lesson-generation loop, a tool-less text-only narration completion, and a browser-only coordinator **[V]** (`deeptutor/capabilities/lesson/loop.py:40`, `explainer.py:24-30`, `web/features/chat/model/explanation.ts:21`). Nothing today can plan or render a figure.
* Existing visualization machinery exists but is not mounted in lesson turns, and a naive mount would corrupt the stored lesson text (ADR-2).

**Proposed solution in one paragraph.** Seed reviewed, authored figure plans into lesson messages (`metadata.lesson_figures`), validate them on write and on read, draw them with deterministic browser code, and compare three arms (A: no figure, B: completed figure, C: stepwise figure) in a within-subject study with named stop rules. Model-generated plans (E2) are tested separately and cheaply, so a planning failure cannot be mistaken for a teaching failure. Build a live planner only if E0 shows the visual is worth it.

## Goals

1. Decide, with pre-registered stop rules, whether Claim 1 and Claim 2 justify building further.
2. Deliver a figure that is typed, validated on write and on read, drawn without model-supplied coordinates, with every displayed number computed by reviewed code and a text equivalent for every step.
3. Reuse existing machinery: the visualizer plugin protocol and envelope, the lesson-unit identity, the coordinator, the Selection Tutor path, the e2e fixture stack.
4. Keep the lesson working when a figure is absent, invalid, stale or fails to load.
5. Keep every change reversible behind a default-off flag, with rollback leaving transcripts, narration and lesson behavior unchanged.
6. Keep cost bounded under Azure gpt-4.1-mini only and the free-tier deployment.

## Non-Goals

* Rung 3, a shared board, an operation log, a board executor or revision counter, an Excalidraw or tldraw dependency, learner drawing, freehand annotation.
* Parallel specialist agents, a new agent framework, a new turn type, a new coordinator target kind, any change to the checkpoint.
* Live model planning in the learner-facing build (gated after E0; ADR-7).
* Sentence-level or word-level synchronization with narration.
* Image search or generation, Manim, server-side rendering, hands-free voice control of figures.
* PocketBase support for figures; cross-device resume of a step.
* Declaring the Explainer release-qualified, or changing any provider, model or setting.
* Reopening the deferred Generative UI investigation or treating its findings as resolved.

## Open Questions

Owner gates are specified in [owner_decisions.md](teaching_board_rung0_2/owner_decisions.md). Short list:

* **O2** where a live planner runs (after E0): tool in the lesson loop, derived turn, or lease-free enrichment call.
* **O3** relation of figure steps to units: R2-a (default assumption in this design), R2-b, R2-c.
* **O6** study logistics: participants, consent, rater, voice provider if an audio arm is wanted.
* **O7** provisional thresholds for latency, cost, invalid-plan rate and effect size.
* **[U]** Whether non-agentic core visualizer entries appear in `/api/visualizers` and need a filter.
* **[U]** Whether the route budget counts a lazily imported chunk (`web/scripts/route_budgets.mjs` sums script chunks in server HTML **[V\*]**; `/chat` is at its recorded ceiling, 1020 of 1020 KB, a historical figure from `interactive_20261102_implementation.md:81` **[V\*]**).
* **[U]** Whether an older reader ignores an unknown `lesson_figures` key (verify with a test).
* **[U]** CJK and long-label rendering in SVG with the page font stack.

## Critical User Journeys

### CUJ 1. Learner reads a lesson with a figure, audio off (Home default)

* **Given:** the flag is on, display preference is `stepwise`, the lesson message has a valid `lesson_figures` item for unit 3.
* **When:** the learner scrolls to unit 3 and presses Next step.
* **Then:** unit 3's text shows as today; below it the figure appears at step 1 of N with a step caption and a text version; each Next reveals the elements of the next step together; Back and Restart work; arrow keys and Enter work; no audio starts; no coordinator event is sent.

### CUJ 2. Learner in a Quiet-mode audio lesson

* **Given:** the Quiet experience is running (coordinator enabled), unit 3's clip starts.
* **When:** playback starts.
* **Then:** step 1 is visible when the clip starts. Steps advance only when the learner presses Next. When the clip ends, unit completion follows the existing receipt rule, and reaching the last step does not complete the unit **[V\*]** (`explanation.ts:464-472`).

### CUJ 3. Learner asks about an element

* **Given:** the figure shows step 3.
* **When:** the learner selects the element "output node" by click or keyboard and presses Ask about this.
* **Then:** the selected element is highlighted and announced; a Selection Tutor question is created with the unit anchor in the whitelisted fields and the step, element label and code-generated figure facts in the question text; Little Aven opens and answers; closing it returns the learner to the same figure step. See [interruption_walkthrough.md](teaching_board_rung0_2/interruption_walkthrough.md).

### CUJ 4. Reload, replay, stale

* **Given:** the learner reloads, or the lesson message is regenerated, or the stored plan no longer matches the unit hash.
* **When:** the page renders the message.
* **Then:** a matching plan renders at the pointer restored from `sessionStorage` (else step 1); a mismatched or invalid plan renders nothing but the lesson text and an unobtrusive "Figure unavailable" note with a text version if one can be shown; no model is called to repair it.

### CUJ 5. Figure fails to load or crashes

* **Given:** the dynamic chunk fails to load or the component throws.
* **When:** the unit renders.
* **Then:** the unit's own text and controls remain; the figure area shows a text-only fallback and the error is counted. The lesson units are not blanked (the `LessonUnits` boundary is whole-message, so the figure needs its own boundary) **[V\*]** (`recon_frontend.md` A2).

### CUJ 6. Topic that does not need a figure

* **Given:** a lesson on a definitional or opinion topic.
* **When:** the lesson is authored (E0) or planned (E2).
* **Then:** no figure is attached or proposed. The absence is correct and is measured (unnecessary visual frequency).

## Technical Plan (Architecture)

### Evidence that shapes the design

| Fact | Label | Source |
| --- | --- | --- |
| A lesson turn is an ordinary chat turn; lesson extension owns no tools | [V] | `capabilities/lesson/loop.py:37-40,87-95` |
| Prose around a tool call in a lesson turn is published into the stored answer | [V] | `agents/loop/agent_loop.py:750-762` |
| Units are stamped at message insert from the final text; ids are content hashes | [V] / [V\*] | `services/session/turns/executor.py:1184-1204`; `capabilities/lesson/units.py:69-75` |
| Message `metadata_json` is returned unchanged, untruncated | [V] | `services/session/sqlite_store.py:2794-2814` |
| Event preview caps at 200 events and 128 KiB and applies to events only | [V] | `services/session/event_preview.py:14-15` |
| Selection-tutor context keeps only a fixed key list; unknown keys are dropped | [V] | `services/session/_turn_runtime_shared.py:1195-1225` |
| Speech playback has start, whole or partial end, error and stop only | [V] | `web/lib/speech-playback.ts:6-11` |
| Coordinator is disabled when the explanation experience is not enabled (audio off) | [V] | `web/features/chat/model/explanation.ts:314-315` |
| Flags default true in code; one docstring and one spec line say otherwise | [V] | `services/config/runtime_settings.py:44-52,1548` |
| Checkpoint rejects unknown fields, `v` fixed at 1, 64 KiB; read failure silently disables the experience | [V\*] | `learning_experience.py:24,37-38,117-123`; `learning_mode.py:69-76` |
| Narration sees only five text fields, no figure data | [V] | `capabilities/lesson/explainer.py:24-30` |
| `lesson_units` reach the UI through two copy points; a figure needs the same | [V] | `web/features/chat/ChatStateAdapter.tsx:2108`; `web/context/QuizFollowupContext.tsx:976` |
| No app-origin CSP; CSP only on visualizer iframe, plugins, workspace files | [V\*] | `recon_frontend.md` Q9 |
| Route budget `/chat` 1020 KB; lazy chunks may not count | [V\*] / [U] | `web/scripts/route_budgets.mjs:13-14` |
| No Excalidraw or tldraw anywhere; `cytoscape` declared and unused | [V\*] | `recon_frontend.md` Q10 |

### Components

```text
                 authored fixture (E0)          live planner (after E0, gated)
                         |                                  |
                         v                                  v
              +----------------------- plan producer ----------------+
                         |  (producer id, vocab_version recorded)
                         v
           validate on write (Python): schema, bounds, ids, digit rule
                         |
                         v
        messages.metadata_json.lesson_figures  (beside lesson_units)
                         |  session detail returns it unchanged
                         v
   web adapter copies it next to lessonUnits  ->  LessonUnits mounts, per unit:
                                                    |
                         validate on read (TS) -> bind (unit_id, unit_hash, source_revision)
                                                    |
                         calculators + verifier (finite-difference) -> layout -> SVG
                                                    |
          FigureView: stepper (view state), text version, element select, "Ask about this"
                         |                                         |
                         v                                         v
            dt:figure events (local only)            Selection Tutor question (ordinary turn)
```

The coordinator, narration, checkpoint and turn pipeline are unchanged. The figure never writes to them.

### Data model (the plan record)

Stored item (ADR-3): `figure_id`, `unit_id`, `unit_hash`, `source_revision`, `session_id`, `message_id`, `envelope` (`deeptutor.visualization/v1`, renderer `figure_plan`, payload = plan, presentation title and alt text), `provenance` (`producer`, `schema_version`, `vocab_version`, `prompt_version` and `model_binding` for model producers, `created_at`).

Plan payload, vocabulary `fig1`:

| Field | Rule |
| --- | --- |
| `template` | Allow-list: `mlp_backprop_v1`, `process_flow_v1`, `circle_parts_v1` (fixed-template lower rung, option A) |
| `preset` | Named authored preset id for the template, or omitted for `process_flow_v1` and `circle_parts_v1` where the plan carries nodes |
| `nodes`, `edges` | Present only for `process_flow_v1` and for the optional flexible `graph` kind (option B). Node: `id` (`[a-z][a-z0-9_]{0,23}`), `label` (<= 24 characters), `layer` (integer 0 to 7). Edge: `id`, `from`, `to`, optional `label`. |
| `steps` | 2 to 8 steps. Step: `id`, `reveal` (ids or template step name), `highlight` (ids), `caption` (<= 140 characters). Order is canonical for templates. |
| `calc` | Only for calculator templates: bounded parameters (see below). No result fields exist. |
| `alt_text`, `title` | Plain text, <= 160 and <= 2000 characters (envelope limits, **[V\*]** `visualizers/tool.py:125-127`) |

Hard limits: figure payload <= 16 KiB; <= 24 nodes; <= 48 edges; <= 8 steps; <= 3 figures per message; <= 1 figure per unit. Soft limit **[H]**: at most 4 newly revealed elements per step (from the multimedia-learning inference that one idea per step avoids overload, `pedagogy_and_patterns.md`; unverified effect sizes); the validator warns, and E0 can tune it. Text fields use Unicode letters, digits, space and a short punctuation set; no markup, control or bidirectional override characters. Digit rule: ADR-4.

`mlp_backprop_v1` presets are authored and reviewed: layer sizes up to 4 layers and 6 nodes per layer, an activation (`sigmoid`, `tanh`, `relu`, `linear`), a loss (`mse`), inputs, weights and target in [-2, 2] with at most one decimal. A flexible plan (option B) may supply those parameters within the same bounds; production keeps them from named presets until E2 shows flexible planning is valid.

### Rendering and verification

* **Layout** is deterministic: layered columns by `layer`, evenly spaced rows, edges as straight or simple elbow routes. No plan field supplies a coordinate.
* **Calculators** (browser, TypeScript): forward pass, mean-squared-error loss, backward pass, one gradient-descent update for `mlp_backprop_v1`; geometry for `circle_parts_v1` (radius, diameter = 2r, center). Values formatted by one function (3 decimals, negative zero normalized).
* **Verifier** on read for calculator plans: analytic gradients versus central finite differences; every placeholder resolves; every step references declared ids; the text equivalent's numbers equal the displayed numbers. A failure makes the figure inert and counts a `verify_failed` reason.
* **Markup:** React builds `<svg>` children from validated values, with element `data-fig-id` attributes. No `dangerouslySetInnerHTML`, no iframe, no model-supplied SVG or HTML. Light and dark theming reuses `web/components/visualize/svg-theme.css` classes **[V\*]**.
* **Accessibility basics:** each step has a text equivalent generated from the same typed data; the current step's text is in an `aria-live="polite"` region; the full text version is a disclosure available at any time; controls are buttons with visible focus; emphasis uses stroke weight and a glyph marker, not colour alone. Details: [acceptance_spec.md](teaching_board_rung0_2/acceptance_spec.md).

### Step pointer, interruption and replay

Decided in ADR-5 and walked through in [interruption_walkthrough.md](teaching_board_rung0_2/interruption_walkthrough.md). In brief: the pointer is view state keyed by the plan identity, survives interruption, Little Aven open and close, and pause or resume; reset on key change or "Restart steps"; never completes the unit; persisted only in `sessionStorage`.

### Asking about an element

Decided in ADR-6: select (highlight and announce), then an explicit "Ask about this" button creates an ordinary Selection Tutor turn. No new target kind, no request field, no checkpoint change.

### Planner and producers

Rungs 1 and 2 use **authored, reviewed fixtures** seeded into sessions. A live model producer is out of scope until E0 passes (ADR-7, gate O2). The Python validator and the same schema also serve E2, which runs from a scratch script outside the repository.

### Flag, preference and rollback

ADR-8. Default off. Preference `off | complete | stepwise` is the arm switch and a learner control.

## Alternatives Considered

### Alternative A: Shared Excalidraw board with operation log and executor (first brainstorm, Concept C)

* **Pros:** Supports learner drawing, annotation, multi-writer growth.
* **Cons:** Excalidraw has no native math, no auto layout, no reveal, no canvas screen-reader support, an unvalidated `updateScene` and an unverified Next 16 fit **[X]**; builds infrastructure for a second writer that Rungs 1 and 2 do not have; Excalidraw is 46.8 MB unpacked, in a route already at budget **[X]/[V\*]**.
* **Reason for Rejection:** Premature. Admission requires a named learner-drawing act that deterministic SVG, stable-element highlight and existing GeoGebra cannot serve, with a measurable benefit.

### Alternative B: Mount `submit_visualization` in lesson turns

* **Pros:** Smallest code diff; reuses validation and retry loop.
* **Cons:** Tool-round prose published into the stored answer unless a discard policy is added **[V]**; unit ids unknown at call time **[V]**; figure JSON competes with prose in one 8000-token round **[V\*]**; usage not separable **[V\*]**; failures not logged **[V\*]**; waits before text if called first.
* **Reason for Rejection (for Rungs 1 and 2):** No live planner is built before E0. Kept as option 1 of gate O2.

### Alternative C: Derived figure-planning turn like narration

* **Pros:** Preserves turn ownership, cancellation, separate usage source **[V\*]**.
* **Cons:** Large footprint across request model, preparer, executor, lifecycle, app service, store exclusion lists, web client and contracts **[V\*]**; holds the session lease; unsupported on PocketBase **[V\*]**.
* **Reason for Rejection (for Rungs 1 and 2):** Same as B. Option 2 of gate O2.

### Alternative D: Store plans in a new table or artifact store

* **Pros:** Immutable artifacts; no growth of message rows.
* **Cons:** New DDL with no version table **[V\*]**, new read path, branch-copy rules.
* **Reason for Rejection:** `metadata_json` is untruncated **[V]**, needs no migration, and matches the `lesson_units` pattern.

### Alternative E: Typed figure inside a lesson-text fence

* **Pros:** Travels with the message text.
* **Cons:** Splitter treatment of fences and narration reading JSON aloud are unverified **[U]**; changes unit ids.
* **Reason for Rejection:** Unverified, and the metadata path is verified.

### Alternative F: Flexible typed plan as the only form (no fixed templates)

* **Pros:** One general mechanism.
* **Cons:** Larger failure surface (dangling ids, cycles, claims that contradict parameters); layout and validator are bigger.
* **Reason for Rejection as the first build:** The fixed-template lower rung is cheaper and may suffice; E2 compares them.

### Alternative G: Add a new coordinator target kind or checkpoint field for figure steps

* **Pros:** Server-visible position; cross-device resume.
* **Cons:** Target kinds are closed in four code locations and the checkpoint is strict with silent read failure **[V\*]**; a new field needs a new checkpoint version, and older readers then treat it as invalid and disable the experience **[V\*]**.
* **Reason for Rejection:** No requirement in Rungs 0 to 2 needs it.

### Alternative H: Time-driven step advance from clip duration

* **Pros:** Hands-free feel.
* **Cons:** No duration or time events exist; seeks, rate changes and different recap and full scripts break alignment **[V\*]**.
* **Reason for Rejection:** Not supported by evidence. Option R2-c of gate O3.

--------------------------------------------------------------------------------

## Non-Functional Requirements

Enforceable specifications, with test or measurement for each, are in [acceptance_spec.md](teaching_board_rung0_2/acceptance_spec.md). Summary:

* **Security:** allow-listed vocabulary, forbidden element list, strict text limits, validate on write and read, vocabulary versioning, per-user scoping through the existing store, bounded steps, elements and bytes, numeric computation in reviewed code, external and learner text treated as data.
* **Accessibility:** per-step text equivalent from the same data, keyboard operation, no animation in v1, no colour-only meaning, audio-only and screen-reader learners in the manual audit, responsive layout, i18n parity (en, zh, de, pl required keys; fr and uk coverage floors) **[V\*]** (`recon_frontend.md` Q7).
* **Cost and deployment:** Azure gpt-4.1-mini only; free-tier single VM; E2 capped at five live prompts; at most two completions per plan; hard deadline per plan; sequential calls; no server rendering.
* **Observability:** structured `lesson.figure` log lines in the existing `lesson.*` style **[V\*]**, local `dt:figure` browser events, reason-code enum, token attribution by a dedicated usage `source`, kill switch, bounded retention.
* **Release and rollback:** default-off flag, stale flag documentation corrected in the same change, rollback table in the acceptance spec.

## Additional Resources

* Evidence: `spec/egm/research/rung0-2-design/`, `spec/egm/research/teaching-environment/`.
* Existing evaluation instruments: the 0/1/2 content rubric and blind pairwise protocol with Cohen's kappa (`spec/egm/design_draft_slice1.md:660-670` **[V\*]**), the routing dataset including a backpropagation prompt, the usage ledger **[V\*]** (`recon_eval_and_specs.md`).
* No-cost scripted turn fixtures: `deeptutor/testing/turn_fixture.py`, `web/scripts/e2e-fixture-stack.mjs --explainer`, `web/tests/e2e/fixtures/explainer-server.py` **[V\*]**.

## Future Improvements

* Live planner (gate O2) and the attach method it needs.
* R2-b figures spanning units, or duration-driven advance (R2-c), if E5 supports them.
* Additional templates and the flexible graph kind if E2 supports them.
* Rung 3, only after the admission test in the protocol. Candidate acts to test: tutor circling an element not expressible as a stable-id highlight; learner drawing a construction line the tutor must read back (models read hand sketches poorly **[X]**, unverified effect sizes).
* Server-visible step position (requires a checkpoint version change and its migration).

--------------------------------------------------------------------------------

## Detailed Implementation Plan

This plan describes work that is **not authorized**. It exists so reviewers can judge readiness. Work proceeds in gated stages (G1 to G4 in [experiment_protocol.md](teaching_board_rung0_2/experiment_protocol.md)). No code is written in this phase. `[S1]` marks the first authorized slice (no-model-cost build for E3, E4, E5); `[S2]` after E2 authorization; `[S3]` for E0 support.

### Target Files to Create/Modify

#### Backend

1. `deeptutor/services/config/runtime_settings.py` (Modify) [S1]
   * Add `lesson_experience.figures` default `False`; add `DEEPTUTOR_LESSON_FIGURES` to the env override tuple; correct the `lesson_flags()` docstring ("all off by default"). Normalization is automatic because it iterates the defaults dict **[V\*]**.
2. `deeptutor/api/routers/sessions.py` (Modify) [S1]
   * Add `figures: bool` to the fixed `LessonExperienceFlags` model, or the key is dropped from the capabilities response **[V\*]** (`:47-54`).
3. `deeptutor/visualizers/figure_plan.py` (Create) [S1]
   * Plan limits, JSON Schema, semantic validator (id uniqueness and references, step references, digit rule, charset, layer bounds, calculator parameter bounds, template and preset allow-lists), reason-code enum, `validate_lesson_figures(metadata, units)` that checks the record against stored units (`unit_hash`, `source_revision`). Pure functions, no model calls, no I/O.
4. `deeptutor/visualizers/builtin.py` (Modify) [S1]
   * Register a core, non-agentic `figure_plan` plugin (`native_renderer="figure_plan"`, `payload_kind="json"`) using the schema and validator above. If the catalog lists non-agentic entries and that is unwanted, add a manifest filter (extension to `VisualizerManifest`, which is `extra="forbid"`) and a test **[V\*]**.
5. `deeptutor/capabilities/lesson/` (no change in S1)
   * No change to `loop.py`, `units.py`, `explainer.py`. Narration and tool surface stay as they are. A live planner would touch `loop.py` or a new turn path; that is gate O2.
6. `spec/backend/domain-visualizers.md`, `spec/backend/api-visualizers.md`, `spec/backend/capabilities-lesson.md`, `spec/backend/api-sessions.md`, `spec/backend/services/config.md` (Modify) [S1]
   * Document `figure_plan`, the stored `lesson_figures` shape, the flag, and fix the contradictory defaults at `config.md:240` **[V\*]**. Add a PocketBase non-support line in `spec/backend/services/session-stores.md`.

#### Web

7. `web/lib/lesson-figures.ts` (Create) [S1]
   * Types, reason codes, `validateLessonFigures` (hand-written, as with `validateLessonUnits`; `contracts:check` covers only openapi and turn-protocol schemas **[V\*]**), binding against units.
8. `web/lib/figure-calc.ts` (Create) [S1]
   * `mlp_backprop_v1` forward, loss, backward, update; `circle_parts_v1` geometry; value formatter; finite-difference verifier.
9. `web/lib/figure-layout.ts` (Create) [S1]
   * Deterministic layered layout and edge routes; element id scheme `fig:<figure_id>:<kind>:<local_id>`.
10. `web/lib/figure-text.ts` (Create) [S1]
    * Per-step text equivalent, full text version, and the "ask" question builder (ADR-6 form).
11. `web/components/chat/home/FigureView.tsx` (Create) [S1]
    * SVG component with stepper, text version, element selection, Ask button, `dt:figure` events, own error boundary. Loaded with `next/dynamic({ssr:false})`. Imports nothing from `VisualizationViewer`.
12. `web/components/chat/home/LessonUnits.tsx` (Modify) [S1]
    * After `AssistantResponse` for a unit with a bound record, mount the lazy `FigureView` inside its own boundary; gated by flag, `reader`, `explorations` and the display preference **[V\*]** (`:198-206`).
13. `web/features/chat/ChatStateAdapter.tsx` and `web/context/QuizFollowupContext.tsx` (Modify) [S1]
    * Copy `metadata.lesson_figures` next to `lessonUnits` at the two points that copy `lesson_units` today.
14. `web/lib/session-api.ts` (Modify) [S1]
    * Map `figures` in the hand-whitelisted lesson capabilities and the disabled default **[V\*]** (`:32-37,44-58`).
15. `web/contracts/generated/api.ts` (Regenerate) [S1]
    * `npm run contracts:generate`; verify with `contracts:check`.
16. `web/hooks/useFigureDisplayPreference.ts` (Create) [S1]
    * `off | complete | stepwise` in `localStorage` with try/catch.
17. `web/locales/{en,zh,de,pl,fr,uk}/` (Modify) [S1]
    * Strings: Next step, Back, Restart steps, Text version, Ask about this, Figure unavailable, step N of M, display options. `i18n:check` requires keys in en, zh, de, pl and placeholder parity **[V\*]**.
18. Wiring of the "Ask about this" action (Modify) [S1]
    * Reuse the `SelectionLearningLayer.run` pattern: `prepareSelectionTutorTab` then `controller.sendMessage` with `buildSelectionTutorConfig` **[V\*]** (`web/components/chat/home/SelectionLearningLayer.tsx:159-199`). The exact attachment point is decided during implementation; no change to `web/lib/selection-tutor.ts` contracts.

#### Tests and fixtures

19. `tests/fixtures/lesson_figure_cases.json` (Create) [S1]
    * Shared valid and invalid plans, backpropagation presets with expected values from the Python reference, corruption cases. Both languages' validators run it (the `lu1` parity pattern **[V\*]**).
20. `tests/visualizers/mlp_reference.py` (Create, tests only) [S1]
    * Independent pure-Python forward, backward and finite-difference reference. Not imported by product code.
21. `tests/visualizers/test_figure_plan.py` (Create) [S1]
    * Validator tests (E3 backend side) and registry tests (extend `test_registry_and_tool.py`: `figure_plan` registered, not agentic, absent from the tool's catalog).
22. `web/tests/lesson-figures.test.ts`, `web/tests/figure-calc.test.ts` (Create) [S1]
    * Fixture parity, verifier rejection of corruptions, digit rule, hash mismatch inert, unknown key ignored.
23. `web/tests/figure-view.spec.tsx` (Create) [S1]
    * Stepper behavior, keyboard operation, text version, error boundary, flag off, selection and Ask question text, no coordinator dispatch (spy).
24. `web/tests/e2e/figure-journeys.audit.ts` and a seeding fixture (Create, modify `web/tests/e2e/fixtures/explainer-server.py` or `web/scripts/e2e-fixture-stack.mjs`) [S1/S3]
    * Scripted lesson with seeded `lesson_figures`; no scripted tool result exists today **[V\*]** (`turn_fixture.py:137,184`), so seeding goes in at the store or fixture-server level, not through the scripted model.
25. `tests/capabilities/test_narration_prompt_boundary.py` (no change)
    * Confirms narration still receives only five fields.
26. Study harness (outside the repository, scratch) [S3]
    * Listens for `dt:figure` events, writes pseudonymous JSONL, assigns arms. Not product code.

#### Documentation

27. `spec/web/lib-chat-session.md`, `spec/web/components-chat-home.md`, `spec/web/features-chat.md`, `spec/web/tests.md` (Modify) [S1]
    * Contract updates required by `AGENT.md:20` **[V\*]**.

No change: `package.json`, lockfiles, provider or model settings, `deeptutor/capabilities/lesson/*`, the coordinator, the checkpoint, narration, `.importlinter`, `.dependency-cruiser.cjs` (verify layering with `architecture:check`).

### Verification Plan

* **Compilation/Build:** `npm run build` in `web/`; `python scripts/check_architecture.py`.
* **Unit tests:** `pytest tests/visualizers tests/capabilities`; `npm run test:unit`, `npm run test:node` in `web/`. Use `.venv/Scripts/python.exe -m pytest` (the system Python lacks runtime dependencies, per memory).
* **Static analysis and linting:** `npm run lint`, `npm run typecheck`, `npm run architecture:check`, `npm run contracts:check`, `npm run i18n:check`.
* **Route budget:** `npm run perf:check` before and after; additionally measure first-open latency of the lazy chunk, because the budget script may not count it **[U]**.
* **E2E:** `explainer-journeys` and `lesson-journeys` Playwright projects plus the new figure journeys, run individually (full suite is flaky under memory pressure on this machine, per memory).
* **Baseline integrity:** before any slice, record the pre-change suite state. The earlier baseline had 14 or more failures **[V\*]** (`recon_eval_and_specs.md`), so a clean-suite claim is not made.
* **Experiments:** E3, E4, E5, E2, E0 per the protocol, with authorization gates.
* **Coverage requirement:** every validator reason code and every inert condition (hash mismatch, revision mismatch, unknown vocab, flag off, verify failure) has a test.

--------------------------------------------------------------------------------

*Drafted with EGM*
