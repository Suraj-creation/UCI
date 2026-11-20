<!-- Raw reviewer report. Reviewer: egm-design. Task id (agentId): a71b6362f94d36cf3. Status: completed (second launch; first launch died on a rate limit with no report). Saved verbatim from the SubagentHandback message. -->

# DESIGN CRITIC REVIEW (egm-design), FeatureRange lines 1-363, revision 2

Target: C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md
Standard: feature-spec-standard.md

## 0. Read receipt (files I actually read)
Persona: ...\egm\0.1.0\agents\design_critic.md. Standard: ...\resource\document_standards\feature-spec-standard.md.
Design: the target, lines 1-365 in full, plus lines 462-555 of the Detailed plan (file list, test table), read only to check dependencies.
Supporting files in spec\egm\teaching_board_rung0_2\: review_brief.md, adr_lesson_figures.md, experiment_protocol.md, acceptance_spec.md, interruption_walkthrough.md, owner_decisions.md, traceability.md.
Earlier review: goldfish_raw\teaching_board_rung0_2_review_report.md, lines 1-314 of 483 (R01-R36 read; R37-R38 and later sections not read). goldfish_review_report_teaching_board_rung0_2.md, lines 1-80 only. I read both after forming my own findings. I did not open the v1_reviewed folder or the recon and research files.
Code read, all in C:\Users\Govin\Desktop\deeptutor\DeepTutor:
- Backend: deeptutor\capabilities\lesson\loop.py, units.py (69-75, 195-245), explainer.py (15-44); deeptutor\agents\loop\agent_loop.py (715-794); deeptutor\services\session\turns\executor.py (1165-1219, 1380-1419), request_preparer.py (170-200, 650-720); deeptutor\services\session\explorations.py (lesson_units_for_insert and lesson_marker_for_insert); deeptutor\services\session\sqlite_store.py (grep of metadata_json and UPDATE messages, 2335-2375, 2705-2725, 2790-2815); event_preview.py (1-60); _turn_runtime_shared.py (1185-1235, 1295-1385, 1540-1565); provider_response_state.py (redaction).
- Config and API: deeptutor\services\config\runtime_settings.py (38-57, 945-970, 1385-1425, 1535-1560); deeptutor\api\routers\sessions.py (47-105 and metadata greps); tests\services\config\test_runtime_settings.py (60-95).
- Visualizers: deeptutor\visualizers\protocol.py (20-170), registry.py (40-140), builtin.py (270-320); deeptutor\services\config\readiness.py (535-580); deeptutor\api\routers\visualizers.py (grep); deeptutor\services\session\learning_experience.py (15-140), learning_mode.py (55-95); deeptutor\testing\turn_fixture.py (20-135); web\tests\e2e\fixtures\explainer-server.py (grep and 196-234).
- Web: web\features\chat\model\explanation.ts (195-335, 440-520), explanation-types.ts (1-30); web\lib\speech-playback.ts (1-60), lesson-units.ts (60-140, 285-375), selection-tutor.ts (grep 22-66), session-api.ts (32-60); web\components\chat\home\LessonUnits.tsx (all), SelectionLearningLayer.tsx (150-280); web\features\chat\controllers\LittleAvenExplanation.ts (130-260); web\features\chat\ChatStateAdapter.tsx (2085-2125); web\features\chat\messages\ChatMessageList.tsx (greps and 935-975); web\features\chat\components\ChatWorkspace.tsx (1790-1865); web\scripts\route_budgets.mjs (all); web\.dependency-cruiser.cjs, .importlinter, web\package.json (greps); a grep of lesson_units across web\.
- Not re-read: web\scripts\i18n_audit.mjs, e2e-fixture-stack.mjs, VisualizationViewer.tsx. Claim 15 is therefore only partly checked (see section 3).

## 1. Verdict
Rungs 0 to 2 are well bounded and the Alternatives Rule and the Risks section are met. Claim 3 and Excalidraw are not smuggled back. I found no Blocker. I found nine Major issues, mostly in the experiment design and the Ask contract. Several revision-2 "applied" rows resolve their finding on paper only. The design is not ready for approval.

## 2. Findings

### F1. The Ask contract is Option 1 in disguise and understates the coordinator lifecycle (Major)
- **Lines:** 143, 173, 260; ADR-6 lines 181-199; walkthrough rules 5-6; owner_decisions O14.
- **What is wrong:**
  - Brief item 1 asks whether the design silently picks an Ask mechanism. It does, partly. ADR-6 says the contract is fixed and both mechanisms "must meet" it. Items 2, 3, 4, 5 and 7 require the following:
    - a question field inside the figure;
    - the unit anchor placed in the whitelisted `selection_tutor_context` fields;
    - `selected_text` from the unit;
    - a `begin()` interrupt;
    - Ask disabled while the thread is streaming.
  - Only the range-free builder (Option 1) can supply a `selection_tutor_context`. Option 2 ("prefill a composer") needs an existing thread and a context object. Those come from `prepareSelectionTutorTab`, which needs the selection. The main-composer variant sends no selection context at all.
  - Option 2 therefore adds a UI variant on top of Option 1's builder. It is not an alternative. O14 is mostly decided by the contract, and the gate presents it as open.
  - Contract item 4 says only "call `begin()`". The code shows more is needed:
    - `begin()` dispatches `SELECT_TARGET` and returns an activation (`LittleAvenExplanation.ts:162-235`).
    - The caller must then drive it with `activation.ready(context)`, `failed()`, `ownsView()` and `current()`. `SelectionLearningLayer.tsx:153-154, 171, 200-209` shows the existing path doing this.
    - `ready()` re-dispatches the target when the context arrives (`:213-218`), and `displayed()` produces the render receipt.
    - A caller that only calls `begin()` would likely leave the coordinator in `preparing` with a pending `exploration_answer` target. I infer this from the lifecycle; I did not run it.
  - The file list (item 28, "expose the `begin()` interrupt") therefore under-scopes S1.7.
- **Recommendation:**
  - State that both options need the same range-free context builder and activation lifecycle.
  - Restate O14 as the UI choice only (field in the figure versus a composer).
  - Write the lifecycle (`begin`, `ready`, `failed`, `ownsView`, dismissal) as numbered contract items.
- **Evidence:** code read by me (verified). The "stuck in `preparing`" consequence is inferred.

### F2. The gates let E0 and Claim 2 proceed without Ask (Major)
- **Lines:** 109, 120, 122-123; protocol E5 "Pass" and G3; owner_decisions O14 fallback.
- **What is wrong:**
  - The owner kept Ask in Rung 2. The O14 fallback is "Neither; S1.7 blocked; E0 runs I1 only until Ask exists".
  - E5 passes on "E5-1 and (when built) E5-2".
  - Protocol G3 requires E3, E4 and E5 passed, with no S1.7 and no O14.
  - E0 can therefore start, and Claim 2 can be concluded, with Ask never built. That defers Ask by omission, against the override.
  - The design G3 row (line 123) also omits the protocol's prerequisites "E3, E4, E5 passed; accessibility audit zero P0".
- **Recommendation:** make S1.7 (or an explicit owner waiver recorded at G3) a prerequisite of G3 and of any Claim 2 conclusion. Align the design's G3 row with the protocol.
- **Evidence:** document text only (inferred).

### F3. The mechanism that keeps figure text out of the selection popover is not specified, and the figure sits inside the unit host (Major)
- **Lines:** 246.
- **What is wrong:**
  - The design places the figure inside the unit wrapper and says "captions and text version are excluded from the selection popover". It gives no mechanism.
  - The unit host carries `data-unit-id` (`LessonUnits.tsx:184-186`).
  - `verifiedSelectionUnit` resolves a selection to its unit with `closest("[data-unit-id]")` (`selection-tutor.ts:24`).
  - `ChatWorkspace.tsx:1805-1853` builds the prompt from any selection inside the message, with `text = textFromDomSelection(selection)`.
  - A selection inside the figure's text version, or spanning unit text and caption, therefore yields a "verified" unit anchor with figure text as `selected_text`. The server then rejects it with "Selected text was not found" (`_turn_runtime_shared.py:1307-1366`).
  - The plan names "selection exclusion" under `LessonUnits.tsx` only (item 21). The code that decides has no owner in the plan.
  - `user-select: none` would also block copy and paste of the text version.
- **Recommendation:** choose a mechanism and name the file:
  - render the figure as a sibling outside the `[data-unit-id]` host; or
  - add an exclusion check in `verifiedSelectionUnit` and the `ChatWorkspace` prompt builder.
  - Add a test (T-U-series).
- **Evidence:** code read by me (verified). The failure consequence is inferred.

### F4. Learner-readable element names are unspecified and contradict the label rule (Major)
- **Lines:** 143, 241; SEC-4; Appendix A line 375; walkthrough step 2.
- **What is wrong:**
  - CUJ 3 and the walkthrough select "output node". The Ask text contains `element "<label>"`.
  - For calculator templates a plan label must match `^\p{L}{1,3}[0-9]{0,2}$` (for example `ao`, `h1`). "output node" cannot be a plan label.
  - The human-readable name for the A11Y-2 element list and for the Ask question has no stated source. It may come from `t()` keys by element kind. The design does not say.
  - The tutor gets `element "ao"` plus a code-generated fact. Whether that meets the owner's requirement of "element identity" in the ordinary question is untested, and nothing says E5-2 would catch it.
- **Recommendation:** define a code-generated display name per element (template key plus index), and use it in the list, the live region and the Ask text.
- **Evidence:** document text only.

### F5. The twelve-sequence design does not separate topic from position, and the power calculation and stimulus design have gaps (Major)
- **Lines:** 54-57, 67, 177; protocol section 6 and Phase L.
- **What is wrong, in four parts:**
  - **Reversal does not separate topic from position.** Section 6 says a reversed-topic-order block "separates them". In both blocks T2 is always second. Position-2 equals topic T2 exactly, so topic and order are collinear. The Phase L model `score ~ arm + topic + order + ...` is rank-deficient for those two terms. Reversal separates only T1 and T3. A real Latin-square topic order (T1T2T3, T2T3T1, T3T1T2 crossed with the arm permutations) is needed. The six arm-by-topic patterns repeat unchanged in block 2.
  - **The power calculation assumes a simple paired design.** I recomputed all of the following and they are correct under that assumption: n = 12 / 32 / 87 for d_z = 0.8 / 0.5 / 0.3; n = 49 for d_z = 0.4; n = 60 for two comparisons at alpha 0.025; power of about 0.80 and 0.95 at n = 60; SE about 0.29-0.30 at n = 12; 25% chance of a point estimate below 0.3 when the true effect is 0.5. But in this design A and B are measured on different topics for the same person. The paired difference then includes topic-by-person variance, so the real d_z is smaller than the same raw effect would suggest. The calculation also uses 4-6 items on a 0-2 scale, which has low reliability.
  - **One figure per topic.** B minus A estimates the effect of these three hand-built figures. There is no stimulus replication, so "figures help" is not estimable.
  - **Time on task is not controlled.** B and C contain extra material, since the figure restates the text. Self-paced time on task is not logged as a covariate or outcome, and it is an unmodelled confound with the arm.
- **Recommendation:**
  - Use a topic-order Latin square.
  - State the within-person topic variance assumption, or run the power calculation as a mixed model.
  - Log time on task and add it to the model.
  - State "these three figures" in every conclusion.
- **Evidence:** arithmetic recomputed by me. The collinearity follows from the stated design (logic, not run).

### F6. The protocol contradicts itself on gating and on the Claim 2 stop rule (Major)
- **Lines:** protocol section 1 (line 23); section 9 lines 250 and 263; section 6.
- **What is wrong, in three parts:**
  - **Sequential claims versus one study.** Section 1 says "Advancing from Claim 1 to Claim 2 requires Claim 1's stop rule to pass". E0 runs A, B and C in one within-subject study. Phase L estimates both claims at the same time, so no advance step exists.
  - **Resumption is a stop rule and not a stop rule.** Line 250 says "Claim 2's stop rule uses transfer only; resumption ... not a stop rule". Line 263 makes "C is not worse than B on resumption by more than 0.2 d_z" a condition for Claim 2 supported. The measure is custom and unvalidated.
  - **The margin cannot be established.** A 0.2 d_z non-inferiority margin cannot be established at n = 60 (SE about 0.13). It would need about 150 participants. If it is applied to the point estimate, it contradicts "rules apply to a confidence interval".
- **Recommendation:** drop resumption from the "supported" rule, or define it as a CI rule and re-size. Reword section 1 to "the claims are estimated in one study and reported in order".
- **Evidence:** protocol text and arithmetic.

### F7. The scripted interruption answers have no mechanism in the fixture stack, and per-participant isolation is unspecified (Major)
- **Lines:** protocol sections 3, 8 (E0 hosting); design line 350.
- **What is wrong:**
  - I1 and I2 need "a fixed scripted answer". `turn_fixture.py:58-79` has SCRIPTS only for the recursion lesson, continue and action replies.
  - `select_script` (`:118-129`) chooses by a `[[e2e:name]]` marker in the user text, or "default". "default" returns "This is the fixture reply about the selected passage." (`:63`).
  - A learner typing a free question therefore gets the generic default, not an answer to that concept. The resumption measure is then taken after a meaningless reply.
  - `turn_fixture.py` is not in the file list. A question's fixed reply cannot be made identical across arms without editing it.
  - E0 also seeds once ("at start", item 10). Little Aven threads persist per passage and a later turn "continues" the stored thread (`SelectionLearningLayer.tsx:167`, `selectionTutorKey`). A reused DB lets one participant's question appear in the next participant's thread. A fresh `DEEPTUTOR_HOME` per participant is not stated.
- **Recommendation:**
  - Add `turn_fixture.py` to the file list.
  - Add scripts keyed by the scripted question text.
  - State a fresh home per participant.
  - State that the seed route is not exposed beyond the fixture server (SEC-7).
- **Evidence:** code read by me (verified).

### F8. The build order is not a ladder (Major; the O13 scope itself is settled and not reopened)
- **Lines:** 52-58, 120, 450; protocol section 7.
- **What is wrong:**
  - The design's thesis is "the smallest experiment". G1 builds everything before any learner evidence, and E0 is last:
    - the Rung 2 stepper;
    - the pointer store;
    - `sessionStorage` persistence;
    - the display preference;
    - the six-language strings;
    - the Python and TypeScript validators.
  - The Claim 1 stop rule ("stop at Rung 1") can fire only after all Rung 2 work exists. The cheaper rung-0.5 alternative (Alternative I, static per-step images) is "optional" and sits outside the gate sequence.
  - O13 settles the first slice's contents. It does not settle the order inside the slice, or whether to gate Rung 2 on Rung 1 evidence.
- **Recommendation:** split G1 into G1a (complete mode, no stepper, no Ask) and G1b (stepper and Ask), with the pilot between them. Or state why not, in the design, with the cost.
- **Evidence:** document text only.

### F9. The cost of the study and its alternatives are absent (Major, standard compliance)
- **Lines:** 142; protocol sections 6 and 8; owner_decisions O6.
- **What is wrong:**
  - The Cost NFR covers model cost only. Phase L (n = 60, three lessons, three delayed tests on separate days, two blind raters on 4-6 items per topic) implies roughly 180 lesson sessions, 180 delayed tests and over 1,000 rater item-scorings. That is not estimated, and it is a larger cost than anything in the model budget.
  - No alternative study design is rejected with a reason:
    - think-aloud only;
    - a between-subject design (priced in the sample-size table but never rejected);
    - expert review.
  - Alternative F (flexible graph as the only form) is partly a straw option. The real alternative is flexible plus templates, and `process_flow_v1` already carries a model-supplied graph.
- **Recommendation:** add the participant-hours and rater-hours estimate to O6, and one sentence per rejected study design.
- **Evidence:** document text only.

### F10. "Enforced at the store boundary" has no mechanism (Nit to Major)
- **Lines:** ADR-3 line 92; SEC-8 and plan "No change: ... the store".
- **What is wrong:** ADR-3 says limits are "enforced at write (helper) and at the store boundary". The plan lists the store as unchanged and adds no store-side check, so only the helper enforces. `add_message` takes any metadata (`sqlite_store.py:2346-2364`), and `import_session` bypasses the helper. This is an R27 leftover. The row marked "applied" is not resolved by its cited text.
- **Recommendation:** delete "and at the store boundary", or name the check.
- **Evidence:** code read by me (verified).

### F11. Unneeded persisted state, and key mismatches (Nit to Major)
- **Lines:** 256; ADR-5 item 4; walkthrough rule 2; F8, F15 in the acceptance spec.
- **What is wrong:**
  - `sessionStorage` pointer persistence serves no claim. Interruption and resumption happen within a session. It creates the pointer-versus-audio inconsistency after reload that the design lists as an accepted limit, plus tests E4-10 and F8.
  - Walkthrough rule 2 keys the pointer by `(session_id, message_id, unit_id, unit_hash, figure_id)`. ADR-5 and the design use `(message_id, unit_id, unit_hash, figure_id)`. The `sessionStorage` key text has no `session_id`.
  - The acceptance spec section 4 correlation fields read the coordinator snapshot (`epoch`, `jobId`). That makes `FigureView` re-render on coordinator changes, which sits oddly beside "the figure never reads coordinator state to decide its step".
- **Recommendation:** reset to step 1 on reload and drop persistence, or justify it by a claim. Align the key. Drop the coordinator fields from the event, or mark them "study only".
- **Evidence:** document text and code read by me (the coordinator snapshot fields).

### F12. Small inconsistencies (Nit)
- ADR-4 line 107 says `layer` 0 to 7. Appendix A says `rank` 0 to 5. SEC-2 names both `layer` and `rank`. Pick one name and range.
- ADR-6 line 199 says "S1.1 to S1.5 do not depend on it". The design says S1.1 to S1.6.
- ADR-6 contract item 5 says Ask is disabled while the thread streams. `SelectionLearningLayer.tsx:176-187` shows the drop happens only when `hasInputRetentionHandler` is absent. With a retention handler (Quiet and Interactive) the existing path retains the input. The rule blocks more than it needs to.
- Displayed values round independently. `nw2` shows -0.615, but -0.6 - 0.5 x 0.031 = -0.6155. A learner can find the arithmetic does not close by one unit in the last place.
- The two validators are not one function. Python `validate_lesson_figures` recomputes units from the content (at seed time). The web path uses stored units through `validateLessonUnits` plus `unitHash`. "Both validators agree on every fixture" holds on fixtures and could differ on splitter drift. State this.
- The charset excludes Sm and Po symbols (`=`, `+`, `%`, `−`, `×`, `∂`). Math captions cannot use them.
- The "scheme pattern" scan in SEC-2 is undefined, and `:` and `/` are allowed characters. "Note: x" must not be flagged.

### F13. A wrong consequence is stated for the `LessonUnits` error boundary (Nit)
- **Lines:** 155, 246 ("would blank the whole message").
- **What is wrong:** the boundary renders `WholeMessage` (`LessonUnits.tsx:233`). The message text stays. What is lost is the per-unit DOM, the explore buttons and `onDisplayed` (`:123-128`). In an audio lesson the missing display receipt would stall target preparation, which is worse than "blank". The design's own error boundary is right. The justification is wrong.
- The "figure keyboard events stop propagation" rule is unneeded for the unit host, because its handler ignores non-host targets (`:156`). Stopping propagation can swallow other handlers.
- Mount rules omit that `lessonReader` is "reader flag AND session in lesson mode" (`ChatMessageList.tsx:718-719`). Seeded sessions must be lesson-mode sessions.
- A lazy figure inserted below a unit shifts layout after `onDisplayed`. No reserved height is specified.

### F14. Evidence labels (Nit)
- Several table rows read "[V] / [V*]" and do not say which claim is which (lines 186, 188, 191, 198).
- Claims I re-read and could now mark [V]: `sessions.py:47-54`; `session-api.ts:44-58`; `learning_experience.py:24,37-38,117-123` (extra=forbid, strict, `v` fixed at 1, 64 KiB); `learning_mode.py:69-76` (silent None on read failure); `LessonUnits.tsx` boundary; `turn_fixture.py` tool_calls=None; `registry.public_catalog`; `explanation.ts:464-472`.
- ADR-2 row 1 argues that the plugin validator "cannot receive the message text". A closure could, and the binding check could live outside the validator. The exposure argument is the real reason, and it holds (claim 11).

## 3. Code claims re-checked (1-15)
| # | Result | Notes |
| --- | --- | --- |
| 1 | Held (verified) | `owned_tools=()`, `augment_kwargs` returns kwargs (`loop.py:40,87-94`) |
| 2 | Held (verified) | `agent_loop.py:750-762`. Only `loop_capability.py:109`, `partner_group:122`, `course_study:422` define the hook. The lesson extension has none |
| 3 | Held (verified) | Insert merge `executor.py:1184-1204`. Cancel path `:1390-1411` also stamps. Unit id is `{ordinal}-{sha256[:8]}`. Units are stamped only if the `reader` flag is on (`explorations.py:56`). The seed helper bypasses that and calls the splitter itself |
| 4 | Held (verified) | `_serialize_message` (`sqlite_store.py:2794-2814`) returns metadata unchanged. The preview caps are events-only. `sessions.py` redacts only private provider keys. `_cap` at 504 touches `tool_metadata` of events. No other route caps message metadata that I found. I did not read every web adapter |
| 5 | Held (verified) | Whitelist `_turn_runtime_shared.py:1195-1225`. Grounding at `:1307-1371`. Tutor turns are forced to tools `[]` (`request_preparer.py:181-192`). With no `action` the learner text stays the content (`:674-696`) |
| 6 | Held, with F1 caveat | Target kinds, disabled-when-off at `explanation.ts:314-315`, completion rule at `:464-472`, `returnHome` at `:274-293` all match. Nothing in the figure design needs those files edited. The Ask lifecycle (F1) is what is missing |
| 7 | Held (verified) | `speech-playback.ts:7-11`. `SpeechAudio` has `duration` and `onseeking` unexposed |
| 8 | Held (verified) | No third copy of `lesson_units` in the web. The five files listed match my grep |
| 9 | Held, with corrections | Mount points exist. The boundary is `WholeMessage`, not blank (F13). `lessonReader` needs a lesson-mode session |
| 10 | Held (verified) | Flags default true in code. Docstring `:1548` is stale. `LessonExperienceFlags` defaults false. A test asserts the seven keys. A new key in `DEFAULT_SYSTEM_SETTINGS` is picked up automatically by normalisation (`:1415-1418`) and `lesson_flags()` |
| 11 | Held, with a note | `public_catalog` does not filter `agentic`. The Render Mode panel lists installed and enabled entries. `manim_*` (`agentic=False`) is the existing precedent. A standalone `fig1` module is not a second general protocol. The ADR's first-row reason is weak (F14) |
| 12 | Inferred | `route_budgets.mjs` counts only `<script src>` chunks from the route HTML. A `next/dynamic` `ssr:false` chunk is very likely not counted. No build was run. The design's [U] is correct and its mitigation is right |
| 13 | Held (verified) | Checkpoint strict and silent-None as stated |
| 14 | Held, with the F7 gap | `seed_home` seeds settings only. The scripted client streams text only. SCRIPTS cover only the recursion lesson, continue and actions |
| 15 | Partly checked | I read `.importlinter` and `.dependency-cruiser.cjs`. The planned files fit both contracts (lib does not import components; `deeptutor/testing` is unconstrained). I read the `package.json` script names. I did not read `i18n_audit.mjs`, so i18n gate claims are unchecked |

## 4. Owner challenge questions I applied
1. **Is the baseline stable?** It is convenient and reproducible, but it is not stable in the sense the owner means. It is an authored, silent, scripted baseline. The ceiling label is honest. Also missing: the arm differences are not time-matched (F5), and the scripted answers are not scripted in practice (F7). What the comparison cannot tell us is stated in the protocol (no transfer to audio, live generation or learners who do not read). I add that it also cannot tell us about figures in general, only these three.
2. **Does the comparison isolate each rung?** A to B isolates the figure plus a restating text version plus extra time. C to B isolates reveal plus the read-ahead limit. The parity rule is a reasonable fix for information, but the authoring author is the same person who writes the transfer items. The sequence design does not separate topic and order (F5). I2 is descriptive only.
3. **Is the fixed-template lower rung sufficient?** It is sufficient for these three stimuli. The design justifies the deferral by build cost and says so honestly. E2 with five prompts cannot show sufficiency. The three templates are one per scenario, so E0 shows only that these three work. `process_flow_v1` already is a flexible graph. The weak point is generalisation (F5), not the deferral.
4. **Does it reuse visualization machinery?** No, deliberately. The exposure evidence supports ADR-2 (claim 11). `fig1` does not introduce a second general protocol, but it is a second typed-visual path. The cost appears when a live planner arrives.
5. **Unnecessary agents, state or persistence?** No agents. Extra state beyond the owner's list: `sessionStorage` pointer persistence, the `dt:figure` event layer with coordinator fields, and a Python reference with generated fixtures (F11).
6. **Interruption and replay.** I walked the coordinator code. The pointer is view state outside the coordinator, and the coordinator ignores events when audio is off. Skipped, duplicated and falsely completed steps cannot come from coordinator events. `interrupted()` and `returnHome` behave as the walkthrough says. Two real gaps: the Ask lifecycle (F1) and Ask disabled during streaming even when a retention handler exists (F12). Reload, two tabs and narrow screens are accepted limits. The F4 element naming affects the A11Y path.
7. **Can the evaluation support its conclusions?** Not as written: F5 and F6. Over-claims: "build further" or "stop" from a pilot (corrected in revision 2), non-inferiority on resumption, and any conclusion beyond three figures.
8. **Are security, accessibility and cost controls enforceable?** Mostly yes (Auto rows have tests). Weak: SEC-10 source-token test and A11Y-5 contrast are partly manual; SEC-14 is "Later". The cost rows apply to E2 only. Missing: the study's cost (F9).
9. **Is Excalidraw or Claim 3 infrastructure smuggled in?** No. There is no operation log, executor, board target, revision counter, canvas dependency or freehand requirement. A rank integer in `process_flow_v1` is a coarse layout hint, not a coordinate, and I accept the author's partial contest. The `layer` / `rank` naming mismatch should be fixed (F12).

## 5. Revision 2 specifics
- **Owner overrides.**
  - Ask is kept and not silently deferred in text, but F2 shows the gates allow it to be skipped, and F1 shows the contract picks Option 1.
  - The `lesson_experience.figures` flag (default false) is built and consistent: `runtime_settings.py` (defaults dict, env tuple), the `LessonExperienceFlags` model, `session-api.ts` hand-mapping, the OpenAPI schema and the exact-dict test.
  - S1.1 to S1.6 do not depend on O14. `FigureView` has an Ask button (S1.4) and a callback prop (S1.5) wired in S1.7. E4-3 uses ordinary text selection.
- **R01 (attach path).** Resolved in the cited text, except F10 (the "store boundary") and the per-participant seeding gap (F7). I confirmed that nothing updates `metadata_json` after insert.
- **R02 (Ask path).** The traceability row says "applied" but the cited text does not resolve it: the contract is fixed on paper, the call chain is not written, the lifecycle is under-scoped and the options are not real alternatives (F1).
- **R03 (validator signature and hash).** Resolved. `validate_lesson_figures(metadata, message_content)` recomputes units. The web already exports synchronous `unitHash` (`lesson-units.ts:126`), so the author's contest of the reviewers' "no synchronous hash" is correct. Remaining nit: the two validators are different functions (F12).
- **Other "applied" rows that do not fully resolve:**
  - R05: the selection exclusion has no mechanism (F3).
  - R11 and R12: resumption is still in a stop rule, and the reversed-order block does not separate topic from order (F5, F6).
  - R25: the busy-thread rule is observed but over-blocks (F12).
  - R27: see F10.
- **Zero-decision rule (Appendix A).**
  - I verified every pinned `p111_sigmoid` value by hand. zh 0.400, ah 0.599, zo -0.359, ao 0.411, L 0.022, do 0.051, gw2 0.031, dh -0.007, gw1 -0.004, nw1 0.802, nw2 -0.615 are all correct under the stated formulas (loss 1/2 sum, eta 0.5).
  - The preset size limits (7 nodes, 12 edges for n_in 3, n_hid 3, n_out 1) are correct. `p221_relu` clears the kink rule (pre-activations 0.5 and 0.1).
  - A competent engineer would still need to decide: element display names (F4), the scheme-scan rule, and `layer` or `rank` (F12).
- **Information parity and the twelve sequences.** The parity rule is a sound authoring fix. The d_z 0.4 sample sizes (about 49 for one comparison, 60 for two) are arithmetically right under a plain paired t-test. The sequence design still has the topic/position collinearity (F5).
- **New contradictions from revision 2:** the F12 list, the G3 prerequisites mismatch (F2), the resumption conflict (F6), the walkthrough key (F11), and the "blank the message" statement (F13).

## 6. What rests on design text or inference only
- Verified by me in code: F1 (lifecycle code), F3 (selection code), F7 (fixture), F10, F13, and all claims marked "verified" in section 3.
- Inference only: the F1 stuck-in-`preparing` consequence, the F3 user-visible error, claim 12 (lazy chunk uncounted), and the F5 collinearity (logic from the sequence definition).
- Document text and arithmetic only: F2, F4, F5 (power and confounds), F6, F8, F9, F11 and F12.
