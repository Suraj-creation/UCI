# Architecture Decision Record: Lesson Figures, Rungs 0 to 2

* **Author:** Claude (Sonnet 5.5)
* **Date:** 2026-11-05
* **Status:** Proposed. Unreviewed by owner or fresh reviewers. Not an implementation authorization.
* **Design:** [design_draft_teaching_board_rung0_2.md](../design_draft_teaching_board_rung0_2.md)
* **Baseline:** branch `teaching-environment`, HEAD `d29ff1789` (same as `explainer` and `main`).

**Labels.** **[V]** re-read by the author at this HEAD. **[V\*]** reported by a recon agent that read the code at this HEAD; the author did not re-read the line (see `research/rung0-2-design/recon_*.md`). **[X]** external evidence. **[P]** proposed. **[U]** unverified assumption. **[H]** product hypothesis. Line numbers are for this checkout only.

Each decision lists the evidence, the choice, what it costs, and what would reverse it. Where more than one answer is defensible and the owner must choose, the decision is marked **OWNER GATE** and the options are given without ranking. Fallback defaults for gates are in [owner_decisions.md](owner_decisions.md), requested by the owner and not an EGM selection.

---

## ADR-1. Separate the three claims; build only the first two

**Context.** The brainstorm joined three claims: a typed figure helps (Claim 1); stepwise reveal adds benefit over the same completed figure (Claim 2); a shared drawing board adds benefit over a tutor-controlled figure (Claim 3). Backpropagation tests the first two only. The review found no baseline or stop rule (S03).

**Decision.** Rungs 0 to 2 test Claims 1 and 2. Claim 3, a shared board, an operation log, a board executor, a board revision counter and Excalidraw are out of scope. A named learner-drawing teaching act that survives cheaper alternatives, with a measurable benefit, is required before any Claim 3 work (admission test in the protocol).

**Consequences.** No new agent, no server-side canvas, no new turn type for Rungs 1 and 2. Each claim has its own comparison arm and its own stop rule.

**Would reverse it.** E0 shows learners attempt freehand marking that a stable-element highlight cannot serve, and that doing it improves the transfer score.

---

## ADR-2. Reuse the visualizer plugin protocol and envelope; do not reuse the tool transport or the viewer

**Context.**

* `SubmitVisualizationTool` validates a payload against a plugin (schema plus optional semantic validator), returns failure text for the model to repair, then commits an envelope `deeptutor.visualization/v1` **[V\*]** (`deeptutor/visualizers/tool.py:61-145`, `protocol.py:112-166`; payload cap `protocol.py:19`).
* The tool is mounted only by `VisualizationLoopCapability`, active only in visualize mode **[V\*]** (`visualizers/loop_capability.py:20-28`). The lesson extension has `owned_tools = ()` **[V]** (`capabilities/lesson/loop.py:40`) and `augment_kwargs` returns kwargs unchanged **[V]** (`:87-95`).
* In a lesson turn, a tool round's prose is published unless the extension returns a discard policy **[V]** (`deeptutor/agents/loop/agent_loop.py:750-762`). The lesson extension defines none **[V\*]**. Prose around a figure call would enter the stored answer, the unit boundaries, the `Next:` marker and the narration source.
* Unit ids are hashes of the final stored text, stamped at message insert **[V]** (`services/session/turns/executor.py:1184-1204`). A figure call made during generation cannot name a unit id.
* The envelope is held only in memory in a chat turn; the payload persists only in `turn_events`, which the session-detail preview can drop **[V\*]** (`recon_backend.md` Q1.5; preview limits **[V]** `services/session/event_preview.py:14-15`).
* The web viewer is mounted for `msg.capability === "visualize"` messages **[V\*]** (`web/features/chat/messages/ChatMessageList.tsx:831-835`), selects a renderer by id in a fixed if-chain **[V\*]**, and statically imports Mermaid **[V\*]** (`VisualizationViewer.tsx:7`). It has no unit binding, no step model and no per-step text equivalent. `alt_text` is parsed and never rendered **[V\*]**.

**Decision.**

1. Define the figure plan as the payload of a new **core, non-agentic** visualizer plugin with renderer id `figure_plan`. Reuse: manifest, JSON Schema validation, optional semantic validator callable, the 200,000-character cap (tightened by the plan's own limits), and the envelope shape for the stored record. This avoids a second general-purpose visualization protocol.
2. Do **not** mount `submit_visualization` in lesson turns for Rungs 1 and 2, and do **not** use `VisualizationViewer` for figures. The lesson unit mounts its own lazy figure component.
3. `agentic=False` keeps the entry out of the model-facing tool catalog (the tool requires `agentic`, `tool.py:91` **[V\***). Whether non-agentic core entries still appear in `/api/visualizers` and the settings catalog is **[U]**; check during implementation, and add a manifest filter only if they do.

**What the existing pipeline cannot supply, and why this is new work and not a second protocol.** Unit binding, step model, element ids, per-step text equivalent, step view state, inline per-unit mounting and message-metadata persistence do not exist in the pipeline. They live in the plan payload and the stored record. The plugin protocol carries them without change.

**Consequences.** One registry file change, one new validator module, one web renderer-id type. The tool transport remains available later for a live producer (ADR-7) if the owner chooses it.

**Would reverse it.** The registry coupling (catalog exposure, per-user disable) costs more than a standalone validator module. In that case use a standalone module and record that a second schema mechanism was accepted.

---

## ADR-3. Store the plan in message metadata beside `lesson_units`

**Context.**

* Message `metadata_json` is a free TEXT column, read back unchanged and never projected or truncated **[V]** (`services/session/sqlite_store.py:2794-2814`; no size check at insert **[V\*]** `:2346-2364`).
* The only truncation is the event preview (200 events, 128 KiB), which applies to `events`, not `metadata` **[V]** (`event_preview.py:14-15`).
* There is no schema-version table; JSON keys inside `metadata_json` need no migration **[V\*]** (`sqlite_store.py:289-544`).
* The insert hook for `lesson_units` merges into `assistant_provider_metadata` before `add_message` **[V]** (`executor.py:1184-1204`). A cancel path computes units separately **[V\*]** (`:1390-1411`).
* PocketBase has no `get_message_path`, no checkpoint CAS and no narration support; the metadata field size limit is **[U]** **[V\*]** (`recon_backend.md` Q3).
* The web layer copies `metadata.lesson_units` in two places **[V]**: `web/features/chat/ChatStateAdapter.tsx:2108` and `web/context/QuizFollowupContext.tsx:976`.

**Options weighed.** (a) `metadata_json.lesson_figures` (chosen). (b) A new table or artifact store: needs DDL and an ad hoc migration, a new read endpoint, and a copy rule for branches; larger than needed. (c) A fenced block inside the lesson markdown: the splitter's treatment of a fence and the narration step reading JSON aloud are both unverified; the stored text would also change unit ids. Rejected until verified.

**Decision.** Store `metadata.lesson_figures = { v: 1, items: [ ... ] }`. Each item holds:

| Field | Meaning |
| --- | --- |
| `figure_id` | Stable id, unique within the message |
| `unit_id`, `unit_hash` | The existing `lu1` identity of the unit the figure is attached to |
| `source_revision` | sha256 of the stored message content (same value `ExplanationRequest.source_revision` carries) |
| `session_id`, `message_id` | Identity of the message (redundant with the row; stored so a copied record can be rejected) |
| `envelope` | `deeptutor.visualization/v1` shape: renderer `figure_plan`, payload (the plan), presentation title and alt text |
| `provenance` | `producer` (`authored` or `model`), `schema_version`, `vocab_version`, `prompt_version` and `model_binding` (model producers only), `created_at` |

A record is **inert** (not rendered, text-only fallback shown) when any of these fail: schema validation, `unit_hash` mismatch against the stored unit, `source_revision` mismatch, `vocab_version` unknown, flag off. Reload never calls a model to repair an inert record **[P]**.

**Consequences.** No DDL. A rolled-back build ignores the key (readers treat an absent or unknown key as no figure) **[U]**: verify with a test that an older reader copy of `validateLessonUnits` ignores extra keys. SQLite store only; PocketBase is declared unsupported for figures, matching narration. Message-level size bound: at most 3 items and 16 KiB per item (design limits table).

**Would reverse it.** Figures must outlive message rows (copy to branches, export) or grow beyond the bound.

---

## ADR-4. Rendering authority and the numeric rule

**Decision.** Responsibilities are fixed as follows.

| Concern | Owner |
| --- | --- |
| What the figure is about and which steps to show | Plan author (authored fixture or model), as content and intent only |
| Coordinates, sizes, routing | Deterministic layout code. The plan never contains coordinates. |
| Every displayed number | Reviewed deterministic calculator code, computed from plan parameters. The plan contains parameters, not results. |
| Check that the figure is consistent | A verifier that recomputes the gradients independently (central finite differences) and checks ids, references and text agreement |
| Markup | React builds SVG elements from validated values. No raw HTML, no free SVG strings, no `dangerouslySetInnerHTML`, no iframe. |
| Which step is visible | Browser view state |
| When teaching proceeds | The existing explanation coordinator. The figure never writes coordinator progress. |

**Numeric rule.** For any plan with a calculator, labels and captions may not contain digit runs except an identifier suffix (such as `h1`, `w21`). Numbers appear only through code placeholders (for example `{value:loss}`). A plan with no calculator (process flow) may carry digits in labels (for example `CO2`); those are ordinary factual text and carry the same accuracy risk as lesson prose. The protocol scores them by human review (E0 stimuli, E2 outputs).

**Verifier (E3).** For the backpropagation template: analytic gradients must match central finite differences (`h = 1e-5`) within `1e-6 * max(1, |g|)`. The browser calculator must match an independent pure-Python reference within `1e-9` relative on shared fixtures (the `lu1` parity pattern, `tests/fixtures/lesson_units_cases.json` **[V]**, `web/lib/lesson-units.ts` **[V\***]). Verification does not use `exec` or model-written code; the sandbox allows subprocess and relies on a deny-list **[V\*]** (`recon_backend.md` Q9, `FREE_TIER_DEPLOYMENT.md` per `repo_evidence.md`).

**Fixed template versus flexible plan (compared, per owner request).**

| | A. Fixed template | B. Flexible typed plan |
| --- | --- | --- |
| Model chooses | Template id from an allow-list, a named authored preset, which of the template's steps to include (canonical order), caption wording | Node and edge sets, layers, steps, captions, and calculator parameters within bounds |
| Layout | Fixed by template | Deterministic layered layout over the model's graph |
| Numbers | From preset and code | From model-supplied parameters and code |
| Failure surface | Small: wrong template, bad caption | Larger: dangling ids, cycles, bad bounds, wording that contradicts parameters |
| Fits | Backprop, process flow, labeled circle | Anything graph-shaped, including cases no template exists for |
| Cost to build | One template per scenario | One general layout and validator, plus per-calculator code |

Rungs 1 and 2 implement **A** for the three scenarios and implement only the validator and layout needed for **B**'s graph kind if E2 shows flexible planning is valid; otherwise B stays unbuilt. This follows the review's "ship the lower rung" recommendation (S04).

**Would reverse it.** E2 shows the fixed templates cannot express a scenario the owner needs, and flexible planning is valid at an acceptable rate.

---

## ADR-5. Step pointer is browser view state; one figure per unit with learner-paced steps (OWNER GATE O3)

**Context.**

* Playback callbacks are `onStarted`, `onEnded(whole|partial)`, `onError`, `onStopped`; no `currentTime`, `duration` or progress event **[V]** (`web/lib/speech-playback.ts:6-11`). Narration returns no timings **[V\*]**. A step cannot be tied to a spoken sentence.
* One unit is one narration clip **[V\*]**; the narration script is a symbol-free rewrite of unit text and cannot mirror figure labels **[V\*]** (`recon_backend.md` Q2).
* "Pause" is implemented as stop, so resume replays from zero **[V\*]** (`useExplainerPlayback.ts:20-21`).
* With audio off (Home default) the coordinator is disabled **[V]** (`web/features/chat/model/explanation.ts:314-315`).
* On reload, completed units restore as `uncertain` and resume starts at unit 0 **[V\*]**. The checkpoint rejects unknown fields and fixes `v` to 1 **[V\*]** (`learning_experience.py:37-38,117-123`), so a step cannot be saved there.
* The coordinator's target kinds are `home_unit` and `exploration_answer` **[V\*]**; twelve branches test `home_unit` **[V\*]**.

**Decision.**

1. The step pointer is component state in the figure view, keyed by `(session_id, message_id, unit_id, unit_hash, figure_id)`. It is never written to the coordinator, the checkpoint or the server.
2. The pointer is **not** reset by interruption, Little Aven open or close, pause or resume. It resets only when the key changes (plan replaced or hash changed) or when the learner chooses "Restart steps".
3. Reaching the last step does **not** mark the unit complete. Completion stays with the narration receipt rule **[V\*]** (`explanation.ts:464-472`).
4. Persistence of the pointer across reload uses `sessionStorage` under the same key, wrapped in try/catch; a failure means step 0 **[P]**. Cross-device resume is a non-goal.
5. Reveal is atomic per step: the set of elements for step *n* appears together. No per-element streaming. v1 has no animation, so reduced-motion needs no special path; if a fade is added later it is gated by `prefers-reduced-motion: no-preference`.

**Step-to-unit relation (OWNER GATE O3).** Options, not ranked:

| Option | Mechanism | Fails when |
| --- | --- | --- |
| R2-a | One figure per unit. Steps inside the unit are learner-paced (Next, Back, Restart). In an audio experience, step 0 is already visible when the unit's clip starts. No audio-derived advancement. | The learner never steps, so Claim 2 reduces to "figure available" |
| R2-b | One figure spans N consecutive units. Step *i* becomes visible when unit *i*'s clip starts (whole-clip sync). Learner-paced when audio is off. | The lesson text is not one idea per unit; state must cross unit and batch boundaries; reload and Continue gaps break continuity; needs cross-unit identity in the record |
| R2-c | One figure per unit; steps advance on timers derived from the clip's duration | Duration is not exposed today (needs an additive callback); seeks, rate changes and recap/full scripts of different length drift **[U]** |

Rungs 1 and 2 design and the E4 tests assume R2-a. R2-b and R2-c need different records and tests.

**Would reverse it.** E5 shows learners reach the last step well before the clip ends and ask for pacing, supporting R2-b or R2-c.

---

## ADR-6. No new target kind; pointing becomes an ordinary contextual question

**Context.**

* A figure-element click should reach Little Aven. The existing path is `prepareSelectionTutorTab` then `controller.sendMessage` with `buildSelectionTutorConfig` **[V\*]** (`web/components/chat/home/SelectionLearningLayer.tsx:159-199`).
* The server keeps only `selected_text`, `parent_session_id`, `source_message_id`, `source_message_text`, `source_message_role`, the unit triple and a known `action`; other keys are dropped **[V]** (`deeptutor/services/session/_turn_runtime_shared.py:1195-1225`). `selected_text` must be grounded in the stored source message **[V\*]** (`:1307-1322`).
* Tutor turns have no tools and never see the plan **[V\*]** (`request_preparer.py:181-192`).

**Decision.**

1. Keep the unit anchor in the whitelisted fields; set `selected_text` to a passage that exists in the unit text (the unit's own text or its first sentence), never the figure label.
2. Put step and element identity in the question text, in a fixed form: `Figure in <unit label>, step <n> of <N> ("<caption>"), element "<label>": <learner question>`. Append a one-line `Figure facts:` string generated by code from the same typed data (the step's text equivalent for that element). The tutor can only use what is in the question.
3. Clicking or pressing Enter on an element **selects** it (highlight, announce). A separate **Ask about this** button sends the question. This avoids a passive click interrupting narration, because opening Little Aven is an interrupt **[V\*]** (`recon_frontend.md` Q2).
4. Do not add `figure_step` or similar to `selection_tutor_context` (dropped), do not change `ExplanationRequest`, do not touch the checkpoint, and do not add a coordinator target kind. The existing `dt:visualize-prompt` path goes to the main composer and is not used **[V\*]** (`VisualizationViewer.tsx:398`).

**Cost.** Thread listings cannot say which step was asked about (the `exploration_anchor` stores only the unit, `quote <= 500`) **[V\*]**. The tutor's answer quality depends on the question text.

**Would reverse it.** E0 or E5 shows the tutor answers wrongly because the question text omits plan data, and a typed path (new request field plus prompt version) is justified.

---

## ADR-7. Plans come from authored fixtures first; a live planner is gated (OWNER GATE O2)

**Context.** E0 asks whether visuals help at all. A live planner adds its own errors, latency and cost, and would confound that question. Where a live planner would run is contested:

* **Tool in the lesson loop.** Smallest code change. Hazards: tool-round prose published unless a discard policy is added **[V]**; unit ids unknown at call time; figure JSON competes with prose inside an 8000-token round **[V\*]**; if the call precedes the text, learners wait; usage `source` is `chat` so the cost is not separable **[V\*]** (`executor.py:233-235`); a validation failure returned as `success=False` is not logged server-side **[V\*]**; the lesson turn keeps the full chat tool surface **[V\*]**.
* **Derived execution turn like narration.** Keeps turn ownership, cancellation and a separate `TurnUsage` source **[V\*]**. Footprint: new request model field, preparer branch, executor dispatch, lifecycle, app-service result read, session-store exclusion lists, web client, contract regeneration **[V\*]**. It holds the session lease, so a learner message must cancel it first (`ActiveTurnConflict`) **[V\*]**. Provider retries can last minutes (8 retries, base 5 s, cap 120 s) **[V\*]**. Unsupported on PocketBase **[V\*]**.
* **Lease-free enrichment call** (a bounded completion started by the client after the message settles, writing `lesson_figures` through a new narrow store method). Needs no turn type or contract change. Gives up turn journaling, lease-based cancellation and the replay model; usage must be attributed by hand.

Narration cannot take this role: it is a single tool-less completion that sees only the five fields **[V]** (`capabilities/lesson/explainer.py:24-30`) and cannot see figure data.

**Decision for Rungs 1 and 2.** Plans are authored, reviewed and seeded into test sessions. No live planner is built before E0. E2 measures live planning offline from a scratch script outside the repo, using the same validator, so it needs no production planner location.

**OWNER GATE O2 (after E0).** Choose among the three options above if E0 passes. The decision is not needed for E3, E4, E5, E2 or E0.

**Would reverse it.** The owner wants live-generated figures in the first learner-facing build.

---

## ADR-8. Flag, display preference and rollback

**Context.** Flags default to true in code **[V]** (`services/config/runtime_settings.py:44-52`: seven `lesson_experience` keys). The `lesson_flags()` docstring still says "all off by default" **[V]** (`:1548`). `spec/backend/services/config.md:240` says four flags default false and `:23` says all seven true **[V\*]**. I8 reports say Quiet is off and Interactive hard disabled **[V\*]** (`conversational_explainer_i8_results.md:3-6`), which conflicts with the code **[V\*]** (`learning_mode.py:12-39`). Release is held **[V\*]**.

**Decision.**

1. Add `lesson_experience.figures`, default **false**, env `DEEPTUTOR_LESSON_FIGURES`. Registration points: the defaults dict and env tuple **[V\*]** (`runtime_settings.py:44-52,954-966`), the fixed `LessonExperienceFlags` model **[V\*]** (`api/routers/sessions.py:47-54`), the hand-mapped web reader **[V\*]** (`web/lib/session-api.ts:44-58`), regenerated `web/contracts/generated/api.ts`.
2. Figure rendering requires `reader` (units exist) and `explorations` (Little Aven path). A live producer, when it exists, also requires `generation`. Missing or unreadable flags fail closed.
3. A browser display preference, `off | complete | stepwise`, applies when the flag is on. It is the arm switch for E0 and a learner control in the product. Stored in `localStorage` in try/catch; the default value and the fallback on a storage failure are `complete` (owner gate O4, fallback default), because Claim 1 is tested before Claim 2.
4. Flag off means the web ignores `lesson_figures`. Stored data remains inert. Transcripts, narration, Little Aven threads and lesson behavior are unchanged, because narration reads only `content` and `lesson_units` **[V\*]**.
5. The flag does not make the Explainer release-qualified and the figure code never starts, stops, or gates audio. E0's primary arms run without audio.
6. In the same change, correct the stale statements: the docstring at `runtime_settings.py:1548` and `spec/backend/services/config.md:240`. Other stale statements in `spec/egm/*` are historical records and are not edited; the traceability file lists them.

**Would reverse it.** Owner prefers a server-side per-session figure toggle (needs a preference key and an API change).
