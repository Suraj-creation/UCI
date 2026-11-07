# Architecture Decision Record: Lesson Figures, Rungs 0 to 2 (revision 2)

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Proposed. Revised after the six-reviewer review, using the owner's "auto accept" instruction with two overrides (see "Revision 2" below). Not approved. Not an implementation authorization.
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md)
* **Review record:** [goldfish_review_report_teaching_board_rung0_2.md](../goldfish_review_report_teaching_board_rung0_2.md). The reviewed revision 1 is preserved in `spec/egm/teaching_board_rung0_2_v1_reviewed/`.
* **Baseline:** branch `teaching-environment`, HEAD `d29ff1789` (same as `explainer` and `main`).

**Labels.** **[V]** re-read by the author at this HEAD. **[V\*]** reported by an agent that read the code at this HEAD, not re-read by the author. **[X]** external. **[P]** proposed. **[U]** unverified. **[H]** product hypothesis. Line numbers are for this checkout.

**Revision 2 (what changed).** The review accepted into this ADR: a smaller first slice, reject-not-truncate limits, no redundant binding fields, a tested attach path, no registry entry, Ask kept in Rung 2 with its mechanism left to the owner, an exact vocabulary appendix in the design. The owner overrode two fallbacks: **Ask stays in Rung 2** (not deferred) and **a server flag `lesson_experience.figures`, default off, is added** (not client-only). Remaining owner gates: O2 live planner, O3 step-to-unit relation, O14 Ask mechanism, and the study and threshold gates in [owner_decisions.md](owner_decisions.md).

Where more than one answer is defensible and the owner must choose, the decision is marked **OWNER GATE** with unranked options.

---

## ADR-1. Separate the three claims; build only the first two

**Context.** The brainstorm joined three claims: a typed figure helps (Claim 1); stepwise reveal adds benefit over the same completed figure (Claim 2); a shared drawing board adds benefit over a tutor-controlled figure (Claim 3). The review found no baseline or stop rule at first (S03).

**Decision.** Rungs 0 to 2 test Claims 1 and 2. Claim 3, a shared board, an operation log, a board executor, a board revision counter and Excalidraw are out of scope. A named learner-drawing teaching act that survives cheaper alternatives, with a measurable benefit, is required before any Claim 3 work (admission test in the protocol).

**Consequences.** No new agent, no server-side canvas, no new turn type. Each claim has its own comparison arm and stop rule.

**Would reverse it.** E0 shows learners attempt marking that a stable-element highlight cannot serve and that doing it improves transfer.

---

## ADR-2. Do not use the visualizer registry, tool or viewer for Rungs 1 and 2; the lesson owns a single-purpose validator

Revised after review (R06, R08, R37). Revision 1 chose to register a core non-agentic `figure_plan` plugin. Six reviewers found that reuse was nominal and carried user-visible exposure. The decision is now to **not** use the registry, as ADR-2's own reversal condition allowed.

**What the existing pipeline provides and why it does not fit.**

| Part | Evidence | Fit for Rungs 1 and 2 |
| --- | --- | --- |
| Plugin manifest, registry, `validate_payload` | `deeptutor/visualizers/protocol.py:23-166`, `registry.py` **[V\*]** | The validator takes a raw payload string and returns `(ok, value, error)`; it cannot receive the message text or row identity that `unit_hash` checking needs, so a second validation path exists regardless |
| Catalog, readiness, Render Mode UI | `public_catalog()` does not filter on `agentic`; `/api/visualizers/list`, `readiness.py:541-580` and `VisualizeConfigPanel.tsx:70-73` list every enabled entry **[V\*]** (reviewers' reading) | A registered `figure_plan` would appear to users who can pick it as a render mode and can disable it, with no defined effect on stored figures |
| `submit_visualization` tool | Mounted only by `VisualizationLoopCapability`; lesson extension owns no tools **[V]** (`capabilities/lesson/loop.py:40,87-95`) | A lesson turn would publish prose around a tool round unless a discard policy is added **[V]** (`agents/loop/agent_loop.py:750-762`); a discard hook exists in three other capabilities (`visualizers/loop_capability.py:109`, `partner_group/capability.py:122`, `course_study/capability.py:422` **[V\*]**), so that hazard is cheap to remove; the other hazards stand (ADR-7) |
| Envelope `deeptutor.visualization/v1` | `protocol.py:112-121` **[V\*]** | Its fields (renderer id, presentation, schema version) duplicate the row identity and the vocabulary version; no consumer in Rungs 1 and 2 |
| Web `VisualizationViewer` | Mounted when `msg.capability === "visualize"`; renderer chosen by a fixed if-chain; statically imports Mermaid **[V\*]** (`ChatMessageList.tsx:831-835`, `VisualizationViewer.tsx:7`) | No unit binding, no step model, no per-step text equivalent; heavy static import |

**Decision.**

1. The figure plan is a **lesson-owned, single-purpose vocabulary (`fig1`)** with its own validator in `deeptutor/capabilities/lesson/figures.py` (Python) and `web/lib/lesson-figures.ts` (TypeScript), sharing fixtures (ADR-3, the `lu1` parity pattern **[V\*]**).
2. Nothing is registered in `deeptutor/visualizers/builtin.py`. The envelope is not used.
3. This is **not a second general-purpose visualization protocol**: `fig1` cannot carry arbitrary payloads, has no renderer registry, and describes only lesson-unit figures with fixed templates.
4. If a later live producer uses the tool transport (owner gate O2), a plugin entry can be added then, with the catalog and UI filter work scoped at that time.

**Consequences.** No change to shared protocol or registry files, no catalog or UI exposure, no per-user disable interaction.

**Would reverse it.** The owner wants figures to appear in the Visualize capability's catalog or to be producible through the tool.

---

## ADR-3. Store the plan in message metadata beside `lesson_units`; one minimal record; a tested attach path

**Context.**

* Message `metadata_json` is a free TEXT column, returned unchanged and untruncated **[V]** (`services/session/sqlite_store.py:2794-2814`); no size check at insert **[V\*]** (`:2346-2364`). The event preview (200 events, 128 KiB) applies to events only **[V]** (`services/session/event_preview.py:14-15`).
* No migration is needed for a JSON key; there is no schema-version table **[V\*]**.
* **Nothing updates `metadata_json` after insert.** `metadata_json` is written only in INSERTs (`sqlite_store.py:2350, 2499`); the only `UPDATE messages` statements set `parent_message_id` (`:521, 2715`) **[V]**. `import_session` writes caller metadata unvalidated (`:2499-2510`) **[V\*]**. The unit merge happens before insert (`services/session/turns/executor.py:1184-1204`) **[V]**.
* Units are `{id, start, end, kind}`; the id is `{ordinal}-{sha256(normalized text)[:8]}` and the full `unit_hash` is a separate value **[V\*]** (`capabilities/lesson/units.py:69-75,233-245`). Python has `unit_hash`, `unit_id` and `lesson_units_metadata(content)` **[V]**. The web exports a synchronous `unitHash(text)` and `unitId(ordinal, text)` **[V]** (`web/lib/lesson-units.ts:78-79,126,130`; its comment states ids are needed during render and `crypto.subtle` is async).
* PocketBase has no `get_message_path`, no checkpoint CAS and no narration; `grounded_exploration_anchors` is false there **[V\*]**.

**Options (OWNER GATE O16; the owner's fallback applies).**

| Option | Fails when |
| --- | --- |
| a. `messages.metadata_json.lesson_figures` | Branch or export copies drop it; PocketBase size limit unknown |
| b. New table with an artifact read path | New DDL with no version table; larger footprint |
| c. A fence in the lesson text | Splitter and narration effects unverified; changes unit ids |

**Decision (fallback applied: a).** Store `metadata.lesson_figures = { v: 1, items: [...] }`. Each item holds only:

| Field | Meaning |
| --- | --- |
| `figure_id` | Unique within the message |
| `unit_id`, `unit_hash` | The existing `lu1` identity of the unit |
| `plan` | The `fig1` plan (design appendix A) |
| `provenance` | `producer` (`authored`), `vocab_version`, `created_at`. Model fields (`prompt_version`, `model_binding`) are added only when a model producer exists |

Dropped from revision 1: `session_id`, `message_id`, `source_revision` and the envelope. The message row already identifies session and message, message content is immutable after insert, and `unit_hash` ties the plan to the text. A copied or regenerated message fails the `unit_hash` check.

**Attach path (OWNER GATE O5; the owner's fallback applies).** A **test-support helper** under `deeptutor/testing/` inserts a whole assistant message through `store.add_message` with the stored text, `lesson_units` (computed with `lesson_units_metadata(content)`) and `lesson_figures` together. No production writer exists in Rungs 1 and 2; no endpoint is added (SEC-7). "Validate on write" means the helper calls the validator; read-time validation is the production control.

**Validation signature.** `validate_lesson_figures(metadata, message_content)`: it recomputes units from the content with `lesson_units_metadata`, checks every item's `unit_id` and `unit_hash` against them, validates the plan, and returns accepted items with reason codes for rejected ones. The TypeScript counterpart uses `validateLessonUnits` and `unitHash` (`lesson-units.ts:126,336`) and needs no new hash helper.

A record is **inert** when: schema invalid, a limit exceeded, a forbidden field, `unit_id` not found, `unit_hash` mismatch, unknown `vocab_version`, flag off. Reload never calls a model to repair an inert record **[P]**.

**Size.** At most 16 KiB per item **including** provenance, at most 3 items per message, at most 1 per unit. Limits are enforced at write (helper) and at the store boundary; the read path bounds render cost only, because the response is already parsed before a validator runs (R27).

**Consequences.** No DDL. A rolled-back build ignores the key: web adapters read named keys **[V]** (`ChatStateAdapter.tsx:2108-2110`), checked by test. SQLite only.

**Would reverse it.** Figures must outlive message rows, or a live producer needs a metadata-merge method (added then).

---

## ADR-4. Rendering authority, numeric rule, templates, runtime checks

**Decision.**

| Concern | Owner |
| --- | --- |
| What the figure is about and which steps to show | Plan author (authored fixture or, later, a model), as content and intent |
| Layout | Deterministic layout code. The plan contains integer layout **ranks** (`layer`, 0 to 7) and never a position, size or path. A rank is an input to the layout function, which assigns the column; SEC-2 forbids `x`, `y`, `width`, `height` and `points` |
| Every displayed number | Reviewed deterministic calculator code from plan parameters. The plan holds parameters, not results |
| Markup | React builds SVG elements from validated values. No raw HTML, no free SVG strings, no `dangerouslySetInnerHTML`, no iframe |
| Which step is visible | Browser view state |
| When teaching proceeds | The existing explanation coordinator. The figure never writes coordinator progress |

**Numeric rule.** In calculator templates, labels and captions have no digit runs except an identifier suffix; numbers appear only through code placeholders (`{value:<id>}`, catalogue in design appendix A). `process_flow_v1` and `circle_parts_v1` labels may carry digits (for example `CO2`); those are ordinary factual text, scored by human review in E2 and E0.

**Runtime checks versus E3 (revised after R36).** Numbers come from code and the text equivalent from the same data, so re-running a finite-difference check at every read tests reviewed code against itself. Therefore:

* **At runtime (read):** structural checks only: schema and limits, id uniqueness and references, step references, binding, digit rule, and that every number in the text equivalent equals the number drawn. Reason codes `verify_failed` for structural or text-number disagreement; `calc_failed` is removed.
* **In E3 (tests):** the finite-difference gradient check (`h = 1e-5`, tolerance `1e-6 * max(1, |g|)`), parity against an independent pure-Python reference (`1e-9` relative), and the 12 or more corruption cases.

**Loss definition (R21).** `L = 1/2 * sum over output nodes of (y_hat - target)^2`, so the output-error term is `(y_hat - target)`. The reference and the browser use this exact definition. A shared wrong definition would pass finite differences, so the reference test also pins hand-computed values for one preset (design appendix A).

**Fixed templates versus a flexible graph (restated honestly, R14).** The axes are two: whether the **graph** (nodes, edges, ranks) is supplied by an author or a model, and whether **calculator parameters** come from a named preset or from a model.

| Template | Graph supplied by | Calculator parameters from |
| --- | --- | --- |
| `mlp_backprop_v1` | The template (layer sizes from the preset) | Named authored preset |
| `process_flow_v1` | Author in the fixture (nodes, edges, ranks) | None |
| `circle_parts_v1` | The template (fixed parts) | A bounded integer radius from the fixture |

The first slice therefore builds **one graph renderer (used by `process_flow_v1` and `mlp_backprop_v1`) and one calculator template (`mlp_backprop_v1`) plus the small geometry calculator** (R14). A model-supplied graph or model-chosen parameters (the flexible plan, option B) is not built; the deferral rests on **build cost**, not on evidence that templates suffice. E2 asks whether a model can fill the templates validly; it cannot decide sufficiency with five prompts.

**Would reverse it.** E2 shows the templates cannot express a scenario the owner needs.

---

## ADR-5. Step pointer is browser view state; one figure per unit with learner-paced steps (OWNER GATE O3)

**Context.**

* Playback callbacks are `onStarted`, `onEnded(whole|partial)`, `onError`, `onStopped` **[V]** (`web/lib/speech-playback.ts:6-11`). The internal `SpeechAudio` interface carries `currentTime`, `duration` and `onseeking` (`:2-6`) but the wrapper does not surface them (R31). Narration returns no timings **[V\*]**.
* One unit is one narration clip **[V\*]**; narration is a symbol-free rewrite and cannot mirror figure labels **[V\*]** (`recon_backend.md` Q2).
* "Pause" is stop; resume replays from zero **[V\*]** (`web/hooks/useExplainerPlayback.ts:20-21`).
* With audio off (Home default) the coordinator is disabled **[V]** (`web/features/chat/model/explanation.ts:314-315`).
* On reload, completed units restore as `uncertain` and resume starts at unit 0 **[V\*]**; the checkpoint rejects unknown fields and fixes `v` to 1 **[V\*]** (`learning_experience.py:37-38,117-123`).
* Target kinds are `home_unit` and `exploration_answer` **[V\*]**.

**Decision.**

1. The step pointer is component state in the figure view, keyed by `(message_id, unit_id, unit_hash, figure_id)`, never written to the coordinator, checkpoint or server.
2. It is **not** reset by interruption, Little Aven open or close, pause, resume or epoch change. It resets when the key changes or when the learner chooses "Restart steps".
3. Reaching the last step does **not** complete the unit. Completion follows the narration receipt rule **[V\*]** (`explanation.ts:464-472`).
4. The pointer is persisted across reload in `sessionStorage` under a key `dt:fig:<message_id>:<unit_id>:<unit_hash>:<figure_id>` (try/catch; failure means step 1). The code lives in `web/lib/figure-pointer.ts`. Two tabs diverge by design; reload can leave pointer and audio position inconsistent; both are **accepted limits** (R25).
5. Reveal is atomic per step. v1 has no animation; any later fade is gated by `prefers-reduced-motion: no-preference`.
6. **Reading ahead is blocked in stepwise mode:** the text version lists only the steps revealed so far (R11). In complete mode it lists all steps.
7. **The figure state key must not live in an ordinal-keyed child**, because `LessonUnits` keys per-unit DOM by ordinal and reuses it on rebuild **[V\*]**. State is held in a store keyed as in item 1 (R05).

**Step-to-unit relation (OWNER GATE O3; design and tests assume R2-a as the owner's fallback).**

| Option | Mechanism | Fails when |
| --- | --- | --- |
| R2-a | One figure per unit; steps inside the unit are learner-paced; step 1 visible when the unit's clip starts | The learner never steps, so Claim 2 reduces to "figure available" |
| R2-b | One figure spans N consecutive units; step *i* appears when unit *i*'s clip starts | Lesson text is not one idea per unit; cross-unit state; reload and Continue gaps; needs cross-unit identity |
| R2-c | One figure per unit; steps advance on timers from clip duration | The wrapper surfaces no duration; seeks, rate changes and recap or full scripts drift **[U]** |

**Would reverse it.** E5 or E0 shows learners reach the last step well before the clip ends and ask for pacing.

---

## ADR-6. Ask about an element stays in Rung 2 as an ordinary contextual question; the mechanism is an OWNER GATE (O14)

Revised after R02 and the owner's override. **Ask is not deferred.** The owner's brief requires an element-dependent clarification question as an ordinary contextual question carrying unit, step and element identity. The review found the existing path is not a reuse.

**Evidence.**

* `SelectionLearningLayer.run` sends `content: t(SELECTION_ACTION_REQUESTS[target.action])`, a fixed action string, and its selection state holds a DOM `Range` **[V]** (`web/components/chat/home/SelectionLearningLayer.tsx:176-195,225`). `controller.getTutorExplanationObserver?.()?.begin(selection, "floating", ...)` is the interrupt **[V]** (`:254`). A streaming thread without a retention handler produces an error string and the send is dropped **[V]** (`:176-187`).
* `selectionTutorKey` and `verifiedSelectionUnit(range, ...)` need a range and a unit **[V\*]** (`web/lib/selection-tutor.ts:22-66`). `prepareSelectionTutorTab` returns `unsupported` unless `explorations` and `grounded_exploration_anchors` are on **[V\*]** (`SessionViewerPanel.tsx:834-866`).
* The server keeps only `selected_text`, `parent_session_id`, `source_message_id`, `source_message_text`, `source_message_role`, the unit triple and a known `action`; other keys are dropped **[V]** (`deeptutor/services/session/_turn_runtime_shared.py:1195-1225`). `selected_text` must be grounded in the stored message **[V\*]** (`:1307-1322`). With no `action`, the learner's text stays the content **[V\*]** (`request_preparer.py:674-696`).
* Tutor turns have no tools and never see the plan **[V\*]** (`request_preparer.py:181-192`).
* `onExploreUnit(messageId, unit, text)` carries no question parameter **[V\*]** (`ChatMessageList.tsx:721`).

**Contract both mechanisms must meet.**

1. Select, then Ask: selecting an element highlights it and announces it; only the explicit **Ask about this** button starts a tutor turn.
2. The learner types the question in a field inside the figure (with an editable default such as "What does this show here?"). The question text is built by code as `Figure in <unit label>, step <n> of <N> ("<caption>"), element "<label>": <learner text>`, followed by `Figure facts:` and the step's code-generated sentence for that element, inside a delimited quoted block (SEC-14). In `complete` mode, `step <n> of <N>` is omitted.
3. The unit anchor goes in the whitelisted fields; `selected_text` is a passage that exists in the unit's stored text (the unit's own text, never the element label).
4. The coordinator is interrupted through `begin()` so narration stops (walkthrough B step 3 depends on this).
5. Busy behaviour: while the anchor's thread is streaming, Ask is disabled with an inline note (matching the observed drop-with-error behaviour).
6. Thread-key policy: a figure question and an ordinary selection of the same passage share a thread (existing key); this is accepted and noted in the thread header by the question text.
7. Disabled when `explorations` or `grounded_exploration_anchors` is off.
8. No new target kind, no `ExplanationRequest` change, no checkpoint change, no new request field.

**Mechanisms (OWNER GATE O14, unranked):**

| Option | Mechanism | Fails when |
| --- | --- | --- |
| 1. Range-free selection builder | A new builder produces the `selection_tutor_context` without a `Range`; `FigureView` calls `prepareSelectionTutorTab` and `controller.sendMessage`; threading through `LessonUnits`, `ChatMessageList`, `ChatWorkspace` | Several files to thread; the busy rule above; the unsupported-tab state |
| 2. Prefill a composer | `FigureView` places the structured question text in the Little Aven or main composer for the learner to edit and send | The main composer path (`dt:visualize-prompt`, `ChatWorkspace.tsx:755`) leaves the lesson unit; the learner may delete the figure identity |

The owner has not chosen. Until O14 is decided the Ask files in the Detailed Implementation Plan are marked "blocked by O14" and the first slice's steps S1.1 to S1.5 do not depend on it.

**Would reverse it.** E5 shows the tutor answers wrongly because the question text omits plan data, and a typed path (new request field plus prompt version) is justified.

---

## ADR-7. Plans come from authored fixtures first; a live planner is gated (OWNER GATE O2)

**Context.** E0 asks whether visuals help at all. A live planner adds its own errors, latency and cost and would confound that question.

* **Tool in the lesson loop.** Smallest code change. Hazards: prose around the call is published unless a discard policy is added (the hook exists elsewhere, R30) **[V]**; unit ids unknown at call time **[V]** (units are stamped at insert); the plan competes with prose inside an 8000-token round **[V\*]**; a call before the text makes learners wait; usage `source` is `chat` and not separable **[V\*]**; a validation failure returned as `success=False` is not logged **[V\*]**; the lesson turn keeps the full chat tool surface **[V\*]**.
* **Derived execution turn like narration.** Keeps turn ownership, cancellation and a separate `TurnUsage` source **[V\*]**. Large footprint (request model, preparer, executor, lifecycle, app service, store exclusions, web client, contracts) **[V\*]**; holds the session lease; provider retries can run minutes; unsupported on PocketBase **[V\*]**.
* **Lease-free enrichment call.** A client-started bounded completion after the message settles, writing `lesson_figures` through a new narrow store method. No turn type or contract change; gives up journaling, lease cancellation and replay; usage attributed by hand.

Narration cannot take this role: it is a single tool-less completion seeing five fields **[V]** (`capabilities/lesson/explainer.py:24-30`).

**Decision for Rungs 1 and 2.** Authored, reviewed fixtures only, attached through the test-support helper (ADR-3). E2 measures model planning offline from a scratch script outside the repository.

**OWNER GATE O2 (after E0).** Choose among the three options above if E0 passes.

---

## ADR-8. Flag, display preference and rollback (server flag restored by the owner)

**Context.** Flags default to true in code **[V]** (`services/config/runtime_settings.py:44-52`). The docstring of `lesson_flags()` says "all off by default" **[V]** (`:1548`). `spec/backend/services/config.md:240` says four flags default false and `:23` says all seven true **[V\*]**. The I8 reports say Quiet is off and Interactive hard disabled **[V\*]** (`conversational_explainer_i8_results.md:3-6`), conflicting with `learning_mode.py:12-39` **[V\*]**. Release is held **[V\*]**. A test asserts the exact seven-key dict **[V]** (`tests/services/config/test_runtime_settings.py:73-82`).

**Decision.**

1. Add `lesson_experience.figures`, default **false**, env `DEEPTUTOR_LESSON_FIGURES`. Registration: the defaults dict and env tuple (`runtime_settings.py:44-52,954-966` **[V\*]**), the fixed `LessonExperienceFlags` model (`api/routers/sessions.py:47-54` **[V\*]**), the hand-mapped web reader (`web/lib/session-api.ts:32-37,44-58` **[V\*]**), and the committed OpenAPI schema (`web/contracts/schema/openapi.json:5666-5704`) then `npm run contracts:generate`; how `openapi.json` is refreshed is **[U]** (check `scripts/export_frontend_contracts.py`). Update `tests/services/config/test_runtime_settings.py` for the eighth key.
2. Figure rendering requires `figures`, `reader` (units exist) and, for Ask, `explorations`. A live producer additionally requires `generation`. Missing or unreadable flags fail closed.
3. A browser display preference `off | complete | stepwise` applies when the flag is on; default and storage-failure fallback `complete` (O4 fallback). It is the E0 arm switch and a learner control. `localStorage` in try/catch. It has no cross-tab sync (accepted).
4. Flag off means the web ignores `lesson_figures`. Stored data stays inert. Transcripts, narration (reads only `content` and `lesson_units`), Little Aven threads and lesson behavior are unchanged.
5. The flag does not make the Explainer release-qualified and figure code never starts, stops or gates audio. E0's primary arms run without audio.
6. In the same change, correct the docstring at `runtime_settings.py:1548` to "Supported lesson features default on; explicit disable is respected." and `spec/backend/services/config.md:240` to list all seven (and the new eighth) defaults and env overrides. Other stale statements in historical `spec/egm` records are not edited and are listed in the traceability file.

**Would reverse it.** The owner prefers a per-session server toggle (needs a preference key and an API change).
