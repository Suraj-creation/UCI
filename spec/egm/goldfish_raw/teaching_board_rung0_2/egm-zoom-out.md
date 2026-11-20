<!-- Raw Goldfish report. Reviewer: egm-zoom-out. Task id (agentId): ab1210f77c8833df0. Status: completed. Range 1-367. Standard zoom-out-standard.md. Persona note: reviewer reports it read agents\zoom_out.md because agents\egm-zoom-out.md was not present. Read receipts are listed at the end of the report. Written verbatim by the synthesizer (indentation of the hand-back frame removed). -->

# egm-zoom-out REVIEW: design_draft_teaching_board_rung0_2.md (lines 1-367)

Reviewer: egm-zoom-out (Skeptical Architect), fresh Goldfish. Read-only. Standard applied: zoom-out-standard.md. Repo root: C:\Users\Govin\Desktop\deeptutor\DeepTutor.

**Verdict: not approvable as written.** There is no Blocker. There are 8 Majors and 5 Nits.

- **Context sufficiency:** passes. The objective and the why are clear, and the document contains no production code.
- **Main weakness:** it is not the smallest ladder. It builds model-hardening machinery for a producer that does not exist, before the experiment that decides whether any of it is worth building.
- **Second weakness:** the riskiest seams are left as "decided during implementation". Those seams are the Ask path, the web plumbing, and how E0 reaches participants.

"Verified" below means I re-read that file and line in this session. "Inferred" means I reasoned it out and did not observe it.

---

## Findings

### F1. MAJOR. Sequencing and YAGNI: slice S1 builds server-side machinery for a producer that does not exist
- **Where:** Overview line 35; Goals 2 and 3; Detailed Plan items 1-4, 6, 19-21; slice order E3, E4, E5, E2, E0 (protocol §7).
- **Problem:**
  - The design says "build a live planner only if E0 passes". Yet S1 (before E0) builds all of these:
    - a Python JSON Schema and semantic validator;
    - a registry plugin;
    - a server flag with its API model and spec edits;
    - a TS validator with a shared parity fixture;
    - 16 SEC rules aimed at model-written content;
    - a runtime finite-difference verifier.
  - Nothing in Rungs 1-2 writes a plan. There is no attach method; the design lists one under Future Improvements. The only writer is a trusted seed script. So "validate on write" (Goal 2, SEC-5) has no production caller.
  - `acceptance_spec.md` §4 admits this: "in slice S1 the server runs only flag exposure and no figure code path".
  - Verified: the session store exposes only `add_message` (sqlite_store.py:2378; protocol.py:186,258; pocketbase_store.py:903). There is no message-metadata update call.
- **Evidence the seed path needs no server validator:** `sqlite_store._serialize_message` (2794-2814) returns `metadata` unchanged, so a seeded record is read straight back.
- **Recommendation:**
  - Cut S1 to browser-only code plus a seeding fixture.
  - The browser part is: three authored figure components or one small renderer, a stepper, the text version, selection, and a preference. Plan-record binding by `unit_hash` can be kept.
  - Move to S2 (E2 and the live-planner decision) the Python validator, schema, registry entry, server flag, backend spec edits, shared parity fixture, and the model-injection rules SEC-1/2/3/12/14/16.
  - If the owner wants the typed pipeline exercised through the real renderer anyway, say that this costs about 27 plan items before the go/no-go measurement, and have the owner choose.
  - The client-side `off|complete|stepwise` preference already works as the kill switch for E0.

### F2. MAJOR. ADR-2 "reuse the visualizer protocol" is nominal, and the [U] about the catalog is already answerable from the code
- **Where:** ADR-2; Detailed Plan item 4; Open Questions line 65; owner_decisions "settled by repository evidence (no owner gate)".
- **Evidence (all verified):**
  - `VisualizerPlugin.validator` is `Callable[[str], tuple[bool, Any, str]]` (protocol.py:124,142). It takes a raw string and has no unit, no row identity, and no stored-message context. The design's `validate_lesson_figures(metadata, units)` cannot be that validator, so a second validator path exists regardless.
  - `registry.public_catalog()` returns every installed entry, agentic or not (registry.py:72-80). The existing non-agentic `manim_*` entries are listed that way. It feeds `/api/visualizers` and `readiness.visualizer_rows` (readiness.py:541-580, called at 991-995). A `visualizer.figure_plan` readiness row and settings listing would therefore appear. Users could also disable it through `set_enabled` (registry.py:82-87) with no effect on figures.
  - `agentic=False` does keep the entry out of `prompt_catalog` and `agentic()` (registry.py:59-60, 125-131; tool.py:91). That part of the design is right.
  - Registering a plugin buys only manifest metadata and a catalog row. The plan's proposed fix, extending `VisualizerManifest` (which is `extra="forbid"`) with a filter, would touch shared protocol and web catalog types.
- **Why this matters:** ADR-2 itself names the reversal condition ("registry coupling costs more than a standalone validator module"). That condition is met on the evidence. Labelling the decision "no owner gate" is not justified, because EGM reserves protocol and storage choices for the owner.
- **Recommendation:**
  - Use a standalone module, which is the ADR's own fallback, and drop the registry registration.
  - Or at least record that the catalog and readiness exposure is certain, not [U]. Then list the readiness, settings and web catalog (`visualizers-api.ts`) edits in the file plan, and put the choice to the owner.

### F3. MAJOR. The "fixed-template lower rung" is not fixed, and the A-versus-B framing is inconsistent (owner question 3)
- **Where:** plan table lines 167-169; ADR-4 table and line 113; E2 prompts P1-P4.
- **Problem:**
  - `process_flow_v1` and `circle_parts_v1` carry model-supplied `nodes`, `edges` and `layer`. That is the flexible graph kind under another name.
  - Only `mlp_backprop_v1` is a true preset template.
  - So ADR-4's statement that option B "stays unbuilt unless E2 shows it is valid" cannot hold. The node/edge validator and layered layout are built for `process_flow_v1` in S1.
  - E2's P3 (photosynthesis, "flexible") and P4 (circle, "fixed template") compare nothing meaningful. The photosynthesis case has no fixed-template variant.
  - `layer` (integer 0-7) is a column index, which is a coordinate by another name. Line 180 ("No plan field supplies a coordinate") is overstated. SEC-2 forbids x, y, width, height and points but not `layer`.
- **What templates cannot express:**
  - the learner's own network shape or weights;
  - any backprop variant beyond the preset grid (4 layers, 6 nodes per layer, 4 activations, MSE only);
  - a process with branches or loops that does not fit 8 columns;
  - geometry beyond circle parts.
  - The design defers these in favour of "templates may suffice", which is reasonable for a feasibility ladder. But it defers by building the generic graph path anyway.
- **Recommendation:**
  - State plainly that S1 builds one graph renderer plus one calculator template.
  - Rename or collapse the "template versus flexible" comparison. The real axes are "calculator parameters from presets or from the model" and "graph supplied by author or by model".
  - Rework the E2 prompt matrix to match.

### F4. MAJOR. The "Ask about this" path is not designed, and ADR-6 and the walkthrough misdescribe what it reuses (owner question 6)
- **Where:** ADR-6; Detailed Plan item 18 ("exact attachment point is decided during implementation"); walkthrough §4 step 3; E4 case 3; CUJ 3.
- **Evidence (verified):**
  - `SelectionLearningLayer.run` is a private callback keyed on an `AnswerWindowState`: DOM `range`, rect `anchor`, answer window, `activation`. It sends `content: t(SELECTION_ACTION_REQUESTS[target.action])`, a canned string such as "Explain this" (SelectionLearningLayer.tsx:150-216).
  - The unit anchor comes from `verifiedSelectionUnit(range: Range, ...)` (selection-tutor.ts:22-31). A figure click has no Range.
  - Coordinator interruption on open happens only through `controller.getTutorExplanationObserver()?.begin(selection, "floating", ...)` (SelectionLearningLayer.tsx:254, 277).
    - Walkthrough B step 3 claims the epoch bumps and narration stops on Ask. That is true only if the figure's Ask also calls `begin()`.
    - If it does not, narration keeps playing under the answer window.
    - The design says "no coordinator change", which is fine, but it must say the Ask handler calls `begin()`.
  - On the server, a free question works. When no `action` is sent, `payload["content"]` stays the learner's text. With an action, the server overwrites it with the action label (request_preparer.py:674-696). Tutor turns are tool-free (request_preparer.py:181-192).
  - So the server side is workable. The web side needs these new pieces:
    - a Range-free selection builder;
    - a free-text question entry (the design never says where the learner types a question; CUJ 3 and walkthrough step 3 show "What does this value mean?" with no input);
    - a callback chain from FigureView through `LessonUnits`, `ChatMessageList` and `ChatWorkspace` to the viewer panel's `prepareSelectionTutorTab`.
- **Recommendation:**
  - Specify the Ask contract now: where the question text comes from, how the selection object is built without a Range, and that `begin()` is called.
  - Add the files that carry the callback: `ChatMessageList.tsx` (props at 182, 712, 954), `ChatWorkspace.tsx`, and `SelectionLearningLayer.tsx` or `SessionViewerPanel.tsx`.
  - If that is too heavy for Rung 2, the honest alternative is a prefilled composer message. The design rejects the `dt:visualize-prompt` route for the main composer. State the trade-off.

### F5. MAJOR. The `lesson_units` plumbing is under-counted, the [V] label is wrong, and the file plan misses files (claim 8)
- **Where:** evidence table line 125 ("two copy points" [V]); plan items 12-14.
- **Verified in code:** the web carries `lessonUnits` at least here:
  - ChatStateAdapter.tsx: type at 357 and 489; reducer merge at 1370-1384; load path at 2108-2110; the DONE-event path at 2305-2324 (`doneMeta.lesson_units` into `RECONCILE_TURN`).
  - QuizFollowupContext.tsx: types at 65 and 204; DONE path at 495-502; pass-through at 852; load path at 976-977.
  - ChatMessageList.tsx: types at 182 and 712; prop passed at 954.
  - A second `LessonUnits` mount in `components/quiz/QuizFollowupTabBody.tsx:611-620`.
- **Consequences:**
  - The plan lists only ChatStateAdapter, QuizFollowupContext and LessonUnits. It omits `ChatMessageList.tsx`, `QuizFollowupTabBody.tsx`, the reducer, the DONE paths, the prop types, and `web/contracts/schema/openapi.json` (the generated sources behind `contracts:generate`).
  - `web/lib/session-api.ts` and the `LessonCapabilities` type are listed, but the plumbing that carries the `figures` capability to `LessonUnits` is not.
  - A live (non-reloaded) lesson message will not get figures until reload unless the DONE paths are extended. That is acceptable for seeded fixtures but must be stated.
  - The quiz follow-up surface needs a decision: plumb it, or say figures render only on the main chat surface.
- **Recommendation:** correct the label to [V] for the two load points and "not checked" for the rest. Rewrite plan item 13 with the full list, and state per-surface behaviour.

### F6. MAJOR. E0 comparison confounds (owner questions 1 and 2)
- **Where:** protocol §3-§5, §8 E0, §10.
- **Problems:**
  1. **Resumption measure is undefined for the control arms.** It asks the learner to "state or point to the next unseen step" after step 3 of 5. In Arm B the whole figure is visible, so there is no unseen step. In Arm A there is no figure. The measure exists only because of the stepper. The Claim 2 threshold (+15 points resumption) therefore compares a defined C against undefined B and A scores. Define a task that is meaningful in all three arms, such as "which element did you ask about" or "what comes next in the process".
  2. **Information parity.** B and C add a text version that carries step text and code-computed numbers. A is "the authored lesson". Nothing says A's text contains the same numbers and relationships. B minus A can then be "extra content", not "figure".
  3. **Equal-effort control.** The same author writes the figure, the lesson, and the transfer items. Items such as "why the hidden-node gradient multiplies by the activation derivative" are exactly what the figure shows. No best-effort text-only A (worked example, step table) is defined. The protocol states the A baseline as stable, but it is stable and convenient, not strong.
  4. **C can read ahead.** The full text version is "available at any time" in both B and C. Learners in C can read all steps, which removes the contrast the arm is designed to create. A null C minus B would be uninterpretable.
  5. **Photosynthesis in A.** Protocol line 50 says A uses "Mermaid where the authored lesson uses them". A Mermaid flow in A versus the figure in B and C tests Mermaid against the typed renderer, not "visual versus no visual". Fix A for that topic as either no visual or Mermaid, and say which question that answers.
  6. **Delayed testing.** Three topics are learned in one sitting and tested together after at least 24 hours. Interference between topics is not controlled.
  7. **Carry-over.** Stepper literacy carries from B into C within a participant. The protocol acknowledges order as a model term only.
- **Recommendation:** fix items 1-3 before G3. Items 4-7 are noted as stated validity limits.

### F7. MAJOR. Statistical thresholds, stop rules and conclusions are over-claimed (owner question 7)
- **Where:** protocol §6 and §9.
- **Arithmetic below is my normal approximation (inferred, not observed).**
  - **Phase L is underpowered for its own threshold.**
    - The smallest effect worth building for is 0.4 SD (§9), but Phase L is sized for d_z 0.5.
    - At n=36 power for 0.4 is about 0.67. At n=42 it is about 0.74 for one comparison, and about 0.64 at the two-comparison alpha of 0.025.
    - Power 0.80 for 0.4 needs about 49 participants for one comparison and about 59 at alpha 0.025.
    - The stated n of 36 or 42 cannot support the effect size the design says matters.
  - **"SD" is undefined.** It could be the SD of scores (d) or of paired differences (d_z). The sample-size table is in d_z and the thresholds say "SD".
  - **Pilot stop rule is noisy.**
    - "Point estimate below 0.3 SD, stop" at n=12 has a standard error of about 0.29.
    - If the true d_z is 0.5, the chance of stopping is about 25%.
    - If the true effect is 0, the chance of "proceed" at 0.4 or more is about 8%.
    - The protocol states that the pilot "cannot confirm an effect smaller than 0.8" and then uses it to kill the whole direction ("Stop. Do not build further").
  - **E0 cannot answer the product question.**
    - The Problem section describes a live tutor drawing in step with speech.
    - E0 has no audio, no live model, and learner-paced steps.
    - A negative E0 would end the direction on an authored, silent, read-only form, and cannot speak to synchronized visual and audio teaching. The protocol notes the audio limit in §10. The stop rule does not carry it.
  - **Rater and outcome details:** transfer items are 4-6 per topic with a 0-2 rubric, so 8-12 points per topic. Floor and ceiling and inter-rater reliability on that range are not examined. Kappa 0.7 is a target, not a gate.
  - **E2** is honestly framed (zero failures in five bounds the failure rate below 45%). The 30%-of-lesson-turn cost rule is provisional [U], measured against a ledger that does not separate the sources today.
- **Recommendation:**
  - Define the effect scale (d_z).
  - Align the Phase L n with the stated threshold, or lower the claimed threshold.
  - Make the pilot's rule "futility only when the CI excludes the threshold", or reduce the verdict to "estimate and usability findings only".
  - Add the audio limit to the stop rule's wording.

### F8. MAJOR. E0 delivery vehicle and seeding mechanism are not feasible as specified (owner question 1)
- **Where:** protocol E0 and Arm A; owner_decisions O5; plan item 24; design line 341.
- **Evidence (verified):**
  - `explainer-server.py` is "opt-in, loopback-only ... never imported by the application". `require_environment()` demands `DEEPTUTOR_EXPLAINER_E2E=1`, `DEEPTUTOR_TURN_E2E_FIXTURE=1`, a temp `DEEPTUTOR_HOME`, a nonce, and `DEEPTUTOR_LESSON_INTERACTIVE=0` (lines 69-82). It is test infrastructure, not a participant-facing study host.
  - Its scripted model produces text by marker (`SCRIPTS[...]`, lines 97-101). `turn_fixture` never emits tool calls (`tool_calls=None`, lines 137 and 184).
  - No store call updates message metadata after insert (only `add_message`). Seeding means inserting an authored assistant message with both `lesson_units` (stamped via the existing `lesson_units_for_insert`) and `lesson_figures`, or writing SQLite directly. The design offers "store or fixture-server level" without naming either.
  - The study harness is described as "writes JSONL, assigns arms" outside the repository. How a scratch process sets each participant's `localStorage` preference, listens to window `CustomEvent`s on a participant's browser, and collects pre-tests and delayed tests is not specified. That may belong to O6, but the design should state that E0 is not runnable from what S1 delivers.
- **Recommendation:**
  - Specify the seeding path as `add_message` with stamped metadata in a test-support module, and say who runs it.
  - Name the E0 hosting mechanism (a dedicated study profile, or a Playwright-driven session), or mark it an open dependency of G3.
  - State that E0 is not runnable at the end of S1.

### F9. NIT. Binding fields are redundant
- `unit_id` already embeds the ordinal and the first 8 hex of the hash (units.py:69-75). `unit_hash` is the full hash.
- Stored message content does not change after insert. `source_revision` is therefore redundant with `unit_hash` plus `message_id`, yet it requires a message-level sha256 recomputation in the browser on every render.
- `session_id`/`message_id` duplicate the row identity (kept only to reject copied records).
- Recommendation: bind on `(message_id, unit_id, unit_hash)` and drop `source_revision`, or justify keeping it.

### F10. NIT. The "Figure unavailable" note cannot appear in the cases the design promises
- **Where:** CUJ 4; F1-F2 in the failure-mode table.
- **Evidence (verified):** `LessonUnits` (LessonUnits.tsx:97-114, 145) renders `WholeMessage` whenever units are null (streaming with `<think`, invalid units, a missing `lessonUnits`). Figures mount inside the per-unit loop (198-206), so no figure, note, or `figure_inert` count occurs in those cases. The design's own boundary point (own boundary needed) is correct (UnitsBoundary 72-86, 231-236).
- **Recommendation:** state that no figure and no note appear when units do not render.

### F11. NIT. Internal-consistency defects
- **Text limits inverted.** Design line 172 reads "`alt_text`, `title` ... <= 160 and <= 2000". The code truncates `title[:160]` and `alt_text[:2000]` (tool.py:125-127), and SEC-3 says so. Correct line 172.
- **Wrong section reference.** `experiment_protocol.md` lines 86 and 217 cite "section 3 of the acceptance spec" for the accessibility checklist. Accessibility is §2 of `acceptance_spec.md`; §3 is cost.
- **Unreachable reason code.** `store_unsupported` (acceptance spec reason list and F10) has no emitter. PocketBase already fails closed because `grounded_exploration_anchors` is false there (sessions.py:66,107), so explorations and the figure gate are off.
- **Speech facts imprecise.** "No duration or time events exist" (alternative H, R2-c). The callback surface is start, end, error and stop only (speech-playback.ts:7-11, verified). But the internal `SpeechAudio` interface has `currentTime` and `duration` (line 3). "Needs an additive callback" is correct; "no duration" is not.
- **Server logging spec is ahead of code.** The `lesson.figure` log line has no emitter in S1 (see F1).
- **E3's 12 corruptions** do not include the SEC-2/3/12 classes (URL, bidi, `__proto__`, forbidden coordinate fields), which the acceptance spec requires in the same fixture file. State that E3's zero-tolerance rule covers them.
- **Open-question labelling.** Open Questions line 66 puts the lazy-chunk question under [U]. The script counts only `<script src>` chunks in server HTML (route_budgets.mjs:100-108, 152-154), so an `ssr:false` dynamic chunk is very likely not counted (inferred; confirm with one build). That means `perf:check` cannot catch growth in the lazy chunk, and the eager part (`lesson-figures.ts` validator, text builder, preference hook, plumbing imported by `LessonUnits`) does count in a route budgeted at 1020 KB. The design does not say which code is eager and which lazy.

### F12. NIT. Altitude and over-build items
- **Runtime verifier.**
  - Re-checking analytic against finite-difference gradients on every read is a test of reviewed calculators. Numbers come from code, never from the plan, and the text equivalent is generated from the same data (A11Y-1), so that comparison is tautological.
  - Keep the Python reference and the finite-difference check in E3 tests, and drop `verify_failed` and `calc_failed` from the runtime path.
- **Detail leaks into the architecture-level section.** The element-id scheme, tolerances (`h=1e-5`, `1e-6`, `1e-9`), and the 3-decimal formatter belong in implementation notes.
- **Claim 3 hygiene (owner question 9).** I found no Excalidraw, canvas, operation log, executor, board target or revision counter. Two near-misses:
  - `layer` acts as a coordinate (F3).
  - `figure_id`-keyed, `source`-tagged `dt:figure` `step_changed` events are an event log, but local, harness-only and non-authoritative. That is acceptable. Do not let a server-side consumer appear.

### F13. NIT. Existing assets under-used
- GeoGebra (`bundled`, non-default) and Mermaid already exist.
- The circle lesson as a "sketch-need probe" builds a bespoke SVG template where GeoGebra could be the stimulus. The design names GeoGebra only in the admission test.
- For photosynthesis the question "is Mermaid or the template sufficient" is stated but not designed into the arms (F6.5).

---

## Claims re-checked in code (the brief's 15)

| # | Claim | Result | Evidence or notes |
|---|---|---|---|
| 1 | Lesson owns no tools; `augment_kwargs` is a no-op | HELD, verified | capabilities/lesson/loop.py:40, 87-94 |
| 2 | Tool-round prose published unless a discard policy exists; lesson has none | HELD, verified | agent_loop.py:750-762; `tool_round_output_policy` defined only in visualizers/loop_capability.py:109, course_study/capability.py:422, partner_group/capability.py:122; none in lesson |
| 3 | Units stamped at insert; cancel path; unit id format | HELD, verified | executor.py:1184-1204 and 1390-1411; units.py:69-75 (`{ordinal}-{sha256[:8]}`) |
| 4 | Metadata unchanged and untruncated; preview limits events only | HELD for serializer and preview, verified; PARTIAL for the rest | sqlite_store.py:2794-2814; event_preview.py:14-15. Insert path (2346-2364) not re-read. sessions.py `metadata` hits (283, 425, 463) did not drop keys; web adapters checked only for `lesson_units` |
| 5 | Selection Tutor whitelist; grounding; tutor tool-free | HELD, verified | _turn_runtime_shared.py:1195-1225, 1307-1371; request_preparer.py:181-192, 660-697 |
| 6 | Coordinator disabled with audio off; target kinds; interrupt; completion rule | HELD for kinds, gate and interrupt, verified; completion-rule lines 464-472 NOT read | explanation-types.ts:6-13; explanation.ts:211-215, 274-293, 314-315. Nothing requires editing the coordinator, but Ask must call the observer's `begin()` (F4) |
| 7 | Speech playback exposes start, end, error, stop only | HELD for callbacks, verified | speech-playback.ts:7-11. Internal `SpeechAudio` has `currentTime`/`duration` (line 3) |
| 8 | Two copy points for `lesson_units`; a third place? | DID NOT HOLD | At least six consume or copy sites plus a second LessonUnits mount (F5) |
| 9 | LessonUnits mount point, boundary, behaviour when units do not render | HELD with caveat, verified | LessonUnits.tsx:72-86, 97-114, 145, 198-206, 231-236. No figure or note when units are null (F10) |
| 10 | Flag defaults and stale docs | HELD, verified | runtime_settings.py:44-52 (seven keys, all True), 1548 docstring "all off by default", 955-963 env tuple; sessions.py:47-54 (defaults False); session-api.ts:32-37, 44-58; spec/backend/services/config.md:240 (four flags False) and :23 (partially read) |
| 11 | Visualizer protocol and registry; core non-agentic entry registrable; what the catalog exposes | HELD, with correction | `manim_video`/`manim_image` are core non-agentic precedents (builtin.py:279-314). `public_catalog` exposes non-agentic entries (registry.py:72-80), plus the readiness row. The validator signature does not fit stored-record validation (F2) |
| 12 | Route budget script; does a `next/dynamic` chunk count? | HELD for mechanism, verified; effect INFERRED | route_budgets.mjs:100-108, 152-154: only `<script src>` chunks in the server HTML are counted; `/chat` budget 1020 (line 13). The measured size at HEAD was not checked |
| 13 | Checkpoint strict; silent read failure | HELD, verified | learning_experience.py:24, 37-38, 117-123; learning_mode.py:69-76 (returns None on ValidationError) |
| 14 | E2E fixture stack capabilities | HELD for turn fixture and explainer-server, verified; `e2e-fixture-stack.mjs` NOT read beyond a grep | turn_fixture.py:137,184 (`tool_calls=None`); explainer-server.py:69-82, 97-101, 201-216; no update-message-metadata store call |
| 15 | Unit-test and layering gates | HELD in part | Verified: all npm scripts named in the plan exist (package.json:12-27); the `lesson-journeys` and `explainer-journeys` Playwright projects exist (playwright.config.ts:36,42); vitest includes only `tests/**/*.spec.ts(x)` (vitest.config.mts:19); node-test compile includes `tests/**/*.ts` (tsconfig.node-tests.json:20), so the plan's `.test.ts` and `.spec.tsx` names are consistent; dependency-cruiser rules read (lib may not import components). `.importlinter` only grepped; `scripts/check_architecture.py` and the `tests/visualizers` path not checked |

**Labels:** the evidence-table claims I re-read and found correct are marked [V] correctly (rows 1-2, 4-9 and the flag rows). The "two copy points ... [V]" claim is wrong (F5). `[V*]` items I could confirm in this pass could be upgraded: the checkpoint strictness and silent failure (claim 13), the 1020 KB `/chat` budget, `turn_fixture` tool calls, and registry exposure.

---

## Owner challenge questions

1. **Is the baseline stable?** It is stable and convenient, not strong. Fixing Arm A in a no-audio, no-live-model fixture removes the Explainer's release gate and provider variance. It also removes the part of the product that motivates figures (speech-coupled teaching). So E0 estimates a ceiling for authored, silent, learner-paced figures, and says nothing about the audio Explainer. It also lacks a best-effort text-only equal-effort control. See F6 and F7.
2. **Does the comparison isolate each rung?** Not yet. A-to-B is confounded by the added text version and by authoring parity. B-to-C is confounded because the text version lets learners read ahead, and the resumption outcome is undefined in B and A. Topic, order and carry-over are controlled only by a Latin square at n=12 to 42. See F6.
3. **Is the fixed-template lower rung sufficient?** It is a sensible scope for a ladder, but it is not fixed. Two of the three templates are graph renderers, and the A-versus-B framing is inconsistent. Templates cannot express learner-chosen networks or weights, branching or looping processes, or geometry beyond circle parts. The deferral is defensible; the way it is built is not. See F3.
4. **Does it reuse existing visualization machinery?** The reuse is thin. Only the manifest and envelope shape are reused, and both are optional metadata. The validator interface does not fit, and the registry adds a visible, user-toggleable catalog and readiness row. ADR-2's fallback (standalone module) should be adopted. It introduces no second protocol, but also reuses almost nothing. See F2.
5. **Unnecessary agents, state or persistence?** No agents, tables, turn types or checkpoint changes. The extras are the dual-language validators, schema, parity fixture, server flag, and runtime verifier, all for a producer that does not exist. See F1 and F12.
6. **Are interruption and replay correctly specified?** The principle holds: the pointer is view state, never written to the coordinator, and the coordinator is disabled when audio is off (explanation.ts:314-315). The Quiet walkthrough B3 depends on an Ask path that is not designed (observer `begin()`, F4). Reload restores the pointer from `sessionStorage` while the coordinator restores units as `uncertain` and starts at unit 0 (design cites this as [V*]; not re-read by me). Two tabs and a narrow screen: the pointer is per-tab `sessionStorage`, so two tabs diverge by design; this is not discussed. The busy Little Aven thread is left [U]. In `SelectionLearningLayer.run` a streaming thread without a retention handler produces an error and drops the send (lines 184-187); the design says "no question is silently lost" but has no specified behaviour.
7. **Can the evaluation support its conclusions?** Not at the stated sample sizes and thresholds. See F7. The E2 five-prompt cap and the zero-failures bound (below 45%) are honestly stated. The over-claim is the pilot stop rule and the final "do not build further" conclusion.
8. **Are security, accessibility and cost controls enforceable?** The structural ones are (React-built SVG, no URL fields, size check before parse, fixtures). Weak ones:
   - SEC-10/11 rely on "source-grep test" and a lint rule marked [U];
   - A11Y-5 contrast relies on "automated assertion if tooling exists [U]";
   - A11Y-6 (audio-only learners get no figure information) is a known gap;
   - cost rows (30% of lesson turn, ledger separation, 45 s deadline) are provisional;
   - there is no mechanism for "per session <= 10 plans per hour" until a producer exists.
   - Most SEC rules guard a model-injection path that S1 does not have (F1).
9. **Is Claim 3 smuggled in?** No board, log, executor, revision, canvas, freehand or Excalidraw requirement. The near-misses are `layer` as a column coordinate and an event stream in the harness (F3 and F12).

---

## Additional checks
- **Authorization boundaries:** consistent across files. The design, ADR, protocol and owner decisions all state that nothing is authorized and list G0-G4.
- **Over-reach:**
  - The design settles storage (ADR-3), protocol reuse (ADR-2), and no-new-target (ADR-5/6) as "settled by evidence". Only ADR-3 and ADR-6 are well supported.
  - R2-a, `complete` default and seeding option (a) are baked into E4, E5 and the file plan before owners decide O3, O4 and O5. This is flagged as fallback defaults, but the plan commits to them.
- **No code:** passes. Plain English: broadly good.
- **Traceability:** S01-S26 mapped consistently. "Resolved in design" for S05 and S21 depends on the [U]s answered above (F2, F11). S12's PocketBase point is handled by fail-closed (F11). I read the file once and did not cross-check each citation.
- **Deferred Generative UI investigation:** not leaned on.

---

## Read receipts (files I actually read)

**Design and supporting files:**
- spec/egm/teaching_board_rung0_2/review_brief.md
- spec/egm/design_draft_teaching_board_rung0_2.md
- spec/egm/teaching_board_rung0_2/adr_lesson_figures.md
- spec/egm/teaching_board_rung0_2/experiment_protocol.md
- spec/egm/teaching_board_rung0_2/acceptance_spec.md
- spec/egm/teaching_board_rung0_2/owner_decisions.md
- spec/egm/teaching_board_rung0_2/interruption_walkthrough.md
- spec/egm/teaching_board_rung0_2/traceability.md

**Persona and standard** (the persona file at `...\agents\zoom_out.md` was read; the `egm-zoom-out.md` path from the task was not present):
- C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/zoom_out.md
- C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/zoom-out-standard.md

**Backend code:**
- deeptutor/capabilities/lesson/loop.py (full)
- deeptutor/agents/loop/agent_loop.py (725-784)
- deeptutor/services/session/turns/executor.py (1170-1219, 1380-1419)
- deeptutor/services/config/runtime_settings.py (38-57, 1535-1559; env tuple via grep 952-973)
- deeptutor/visualizers/builtin.py, protocol.py, registry.py (full); tool.py (55-155)
- deeptutor/api/routers/sessions.py (35-121, 270-310); api/routers/visualizers.py (100-140)
- deeptutor/services/config/readiness.py (541-581, 885-915, 980-999)
- deeptutor/services/session/_turn_runtime_shared.py (1190-1229, 1300-1375)
- deeptutor/services/session/turns/request_preparer.py (170-199, 655-765)
- deeptutor/services/session/sqlite_store.py (2785-2825); event_preview.py (1-40)
- deeptutor/services/session/learning_experience.py (15-135); learning_mode.py (55-90)
- deeptutor/capabilities/lesson/units.py (grep only for lines 14-75, 233)
- deeptutor/testing/turn_fixture.py (grep only)

**Web code:**
- web/components/chat/home/LessonUnits.tsx (full)
- web/components/chat/home/SelectionLearningLayer.tsx (140-300)
- web/components/quiz/QuizFollowupTabBody.tsx (595-635)
- web/features/chat/messages/ChatMessageList.tsx (925-975)
- web/features/chat/ChatStateAdapter.tsx (1362-1392, 2296-2335; plus grep hits)
- web/context/QuizFollowupContext.tsx (grep hits only)
- web/lib/selection-tutor.ts (1-130); web/lib/selection-actions.ts (full)
- web/lib/speech-playback.ts (1-40); web/lib/session-api.ts (25-70)
- web/features/chat/model/explanation.ts (205-330); explanation-types.ts (1-40)
- web/scripts/route_budgets.mjs (full); scripts/run-node-tests.mjs (full); scripts/i18n_audit.mjs (1-70)
- web/package.json; web/tsconfig.node-tests.json; web/.dependency-cruiser.cjs (grep only); web/playwright.config.ts and vitest.config.mts (grep only)
- web/tests/lesson-units.test.ts (1-30)
- web/tests/e2e/fixtures/explainer-server.py (1-230)
- spec/backend/services/config.md (grep only)

**Not read:**
- the recon files (recon_backend, recon_frontend, recon_eval_and_specs);
- research/teaching-environment/*;
- the brainstorm record and concepts briefs;
- `web/scripts/e2e-fixture-stack.mjs` (a glob timed out and a grep hit only);
- `.importlinter` (a grep only);
- the locale directories;
- the sqlite_store insert path (2346-2364);
- explanation.ts lines 464-516;
- hooks and players cited in the walkthrough (useExplainerPlayback, useQuietFoundation, QuietLessonPlayer).

I made no edits.
