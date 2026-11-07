<!-- Raw reviewer report. Reviewer: egm-zoom-out. Task id (agentId): afe5ab737bef3f145. Status: completed (second launch; first launch died on a rate limit with no report). Saved verbatim from the SubagentHandback message. -->

# egm-zoom-out review of design_draft_teaching_board_rung0_2.md (revision 2), lines 1-555

## 0. Read receipt

Read in full:
- zoom_out.md (persona) and zoom-out-standard.md.
- review_brief.md.
- The target, lines 1-555.
- teaching_board_rung0_2/adr_lesson_figures.md.
- teaching_board_rung0_2/experiment_protocol.md.
- teaching_board_rung0_2/acceptance_spec.md.
- teaching_board_rung0_2/interruption_walkthrough.md.
- teaching_board_rung0_2/traceability.md.
- teaching_board_rung0_2/owner_decisions.md.

Code read (repository at C:\Users\Govin\Desktop\deeptutor\DeepTutor):
- deeptutor/capabilities/lesson/loop.py (1-101).
- deeptutor/agents/loop/agent_loop.py (735-774).
- deeptutor/services/session/turns/executor.py (1170-1219 and 1380-1419).
- deeptutor/services/session/explorations.py (the `lesson_units_for_insert` function, and lines 100-179).
- deeptutor/capabilities/lesson/units.py (via grep: `unit_hash`, `unit_id`, `lesson_units_metadata`).
- deeptutor/services/session/sqlite_store.py (2310-2377 and 2780-2814).
- deeptutor/services/session/_turn_runtime_shared.py (1185-1225 and 1295-1380).
- deeptutor/services/session/turns/request_preparer.py (170-199 and 660-710).
- deeptutor/api/routers/sessions.py (grep for `metadata`, and 47-108).
- deeptutor/services/config/runtime_settings.py (38-57, a grep around 955 and 1392-1417, and 1547-1551).
- deeptutor/services/session/learning_experience.py (grep only).
- deeptutor/visualizers/registry.py (50-139), protocol.py (20-170) and builtin.py (270-315).
- deeptutor/testing/turn_fixture.py (10-129).
- web/components/chat/home/LessonUnits.tsx (whole file).
- web/components/chat/home/SelectionLearningLayer.tsx (90-300).
- web/lib/selection-tutor.ts (grep with context).
- web/lib/lesson-units.ts (60-140 and exports).
- web/lib/speech-playback.ts (1-40).
- web/lib/session-api.ts (1-80).
- web/features/chat/model/explanation.ts (205-325).
- web/features/chat/messages/ChatMessageList.tsx (925-975, plus grep).
- web/features/chat/components/ChatWorkspace.tsx (1795-1890).
- web/scripts/route_budgets.mjs (whole file).
- web/scripts/run-node-tests.mjs.
- web/.dependency-cruiser.cjs.
- web/tests/e2e/fixtures/explainer-server.py (85-234).
- tests/services/config/test_runtime_settings.py (60-100).
- Greps of web/features, context, components, lib, hooks, vitest.config.mts, tsconfig.node-tests.json, package.json scripts, and playwright.config.ts.

After forming my own findings I read only the R01-R03 entries and the R06, R08, R14, R18, R21 and R36 headers of goldfish_raw/teaching_board_rung0_2_review_report.md.

Not read:
- The annotated resolution file.
- The v1 directory.
- The recon files and research directories.
- e2e-fixture-stack.mjs, i18n_audit.mjs, readiness.py, VisualizeConfigPanel.tsx and routers/visualizers.py. Claims that depend on them are inferred.

Verified-by-me means I re-read the line. Inferred means design text or my reasoning only.

## 1. Verdict in brief

The structure is sound. Claim 3 infrastructure is not smuggled in. The flag is built. Ask is neither deferred nor given a chosen mechanism in the O14 table. The three former Blockers are fixed on paper, each with residue. The arithmetic I checked is correct: the p111 values, the protocol's sample sizes and the stated limits.

The main problems are:
- A pinned layout formula that puts edge labels on top of each other in three of the four presets.
- Gaps in the "zero-decision" Appendix A.
- An Ask contract that quietly assumes one of the two O14 mechanisms.
- A selection-exclusion requirement with no named mechanism or file.
- A runtime check that cannot fail.
- Internal contradictions about what an inert figure shows.
- A whole-slice build ordered before any learner evidence.

I found no Blocker. I rate three items Major but near the top of that band: F1, F3 and F5.

## 2. Findings (critique first)

### F1. Pinned layout puts edge labels on identical points in 3 of 4 presets (Major; verified by arithmetic on the design text, not by running code)
- **Where:** Appendix A "Layout (graph templates)", lines 411-414, with the presets at lines 392-395 and the edge-label rule at line 413.
- **What is wrong:**
  - The weight and gradient labels sit at edge midpoints.
  - Input rank 0 and hidden rank 1 use the same row formula, so rows coincide whenever the counts are equal.
  - For p221 (2 inputs, 2 hidden), edges i0 to h1 and i1 to h0 both have midpoint y = (y0+y1)/2. The two labels land on the same point.
  - For p231 (2 inputs, 3 hidden), the input rows are y = 75 and 145 and the hidden rows are y = 40, 110 and 180. Midpoints at 92.5 and 127.5 each occur twice.
  - So p221_sigmoid, p221_relu and p231_tanh draw overlapping text for `values_edges`. Only p111 is clean.
  - Appendix A "fixes layout" for a zero-decision engineer, yet this needs a design choice (label offset or position along the edge).
- **Other layout ambiguities:**
  - Whether `y` is a box top or centre. With max_rows = 1, y = 40 in a 160-high viewBox is not "vertically centered".
  - What `rank_count` means: the highest rank plus one, or the number of distinct ranks.
  - `process_flow_v1` lets an edge skip ranks (only same-rank and backward edges are forbidden), but the edges are straight lines. They pass through intermediate nodes, and there is no collision rule.
- **Recommendation:** Specify a label position per edge (for example a fraction t along the edge that varies per source node), or put values in node-adjacent slots. Define y and rank_count. Add a snapshot test per preset that asserts no two labels share a bounding box. SEC-9's "layout snapshot tests per preset" would not catch this unless the check is stated.

### F2. Other zero-decision gaps in Appendix A (Major; design text only)
- **Soft limit.** Line 373 says "1 to 4 groups per step as a soft limit", but the same bullet says over-limit values are rejected, not truncated. A "soft" limit has no reason code and no fixture.
- **Charset versus placeholders.**
  - The allowed punctuation (line 374 and SEC-3) excludes `{`, `}` and `_`. Placeholders are `{value:w1_1_2}`.
  - The order of operations is stated only for the digit rule ("after removing placeholders"). For the charset rule it is unspecified. A literal reading rejects every placeholder.
- **Percent and operators.** `%`, `+`, `=` and `×` are rejected. That is acceptable, but it constrains captions for backprop and photosynthesis ("6CO2 + 6H2O") and should be stated.
- **Chord step.** `circle_parts_v1` has no stated rule for a `chord` step when the plan has no `chord` parameter. Is it `dangling_ref` or `step_ref_invalid`?
- **Display precision.**
  - Fixed 3 decimals makes p111's displayed values internally inconsistent when a learner re-multiplies. dh -0.007 × x 0.5 gives -0.0035, but gw1 shows -0.004.
  - This matters because the information-parity rule puts those displayed numbers in the lesson text of all arms. It is the Rung 0 baseline text.
  - It is a Nit on pedagogy, but it is a real teaching weakness of the chosen first preset.
- **Recommendation:** Resolve each in Appendix A with a fixture per resolution.

### F3. Ask contract silently assumes O14 option 1's UI, and E0 can run to a verdict with no Ask at all (Major, low end of the band; design text, plus a re-read of the Selection Tutor path)
- **Contract item 2 (ADR-6, line 184).**
  - It fixes "the learner types the question in a field inside the figure". That is option 1's design.
  - Option 2 (prefill a composer) is described as "FigureView places the structured question text in the composer for the learner to edit". There, typing happens in the composer.
  - So "contract both mechanisms must meet" pre-selects the field location.
  - Item 28 under option 1 is the only place that lists "question input and send" as FigureView work. Item 29 is silent on the field.
- **What `selected_text` is.**
  - Contract item 3 says "the unit's own text, never the element label", so it is the whole unit.
  - I checked the consequences. `selectionTutorKey` hashes (selected text, parent session, message id, unit id) (`selection-tutor.ts:53-66`). The server clips selected text at 4000 characters (`_turn_runtime_shared.py:308`). Every figure question in a unit therefore shares one thread with a whole-unit selection.
  - Contract item 6 acknowledges the shared thread. It does not state the whole-unit rule or what happens above 4000 characters.
- **S1.4 ships an Ask button "wired in S1.7".** The design does not say whether the button is hidden or disabled when S1.1-S1.6 are on and S1.7 is absent.
- **E0 can run without Ask.**
  - G3 needs "E3, E4, E5 passed", and E5-2 is "when built". O14's fallback is "Neither" (owner_decisions.md line 148).
  - So the decisive study can run with I1 only (protocol line 60). The element-question part of Rung 2 (Overview line 56, CUJ 3) is then untested by the experiment.
  - This is not deferral in text. It is a de facto deferral through the gates, and it should be stated.
- **Not a violation of the owner overrides.** I confirm:
  - Ask is not deferred in the text.
  - The flag is built (ADR-8, items 1-3, 12-13).
  - S1.1-S1.6 do not depend on O14. G1 lists "O14 for S1.7 only" (line 120), and the E4 cases I read avoid Ask (E4-3 uses a text selection).
- **Recommendation:**
  - Reword contract item 2 to be mechanism-neutral ("the question text is editable by the learner before sending").
  - State the `selected_text` rule exactly: whole unit text, clipped at 4000, same thread key.
  - State the unwired-button behaviour for S1.4-S1.6.
  - Add one sentence to G3 saying whether E0 without Ask is accepted.
- **Nit.** ADR-6 line 199 says "S1.1 to S1.5 do not depend on it". The design says S1.1 to S1.6.

### F4. Selection exclusion has no named mechanism, and its file is missing from the plan (Major; verified in code)
- **What the design says.**
  - Line 246 and item 21 say figure captions and the text version are "excluded from the selection popover (the server would reject selections not grounded in the stored text)".
  - Item 21 assigns this to `LessonUnits.tsx`.
- **What the code does.**
  - The popover is built in `ChatWorkspace.tsx:1795-1858` (`handleMessagesSelection`).
  - It uses `textFromDomSelection(selection)` and `closest("[data-chat-message-id]")`.
  - `verifiedSelectionUnit` (`selection-tutor.ts:22-31`) uses `closest("[data-unit-id]")`. The figure is mounted inside the unit wrapper, so a selection inside figure text resolves to the enclosing unit.
  - The selected text is not in the stored text. The server then raises "Selected text was not found in the source message" (`_turn_runtime_shared.py:1307-1366`).
- **Gaps:**
  - A `LessonUnits` prop cannot stop this. The handler lives in `ChatWorkspace.tsx`, and item 23 lists that file for threading only.
  - A drag from unit text into the figure also contaminates the selected text.
- **Recommendation:** Name the mechanism. The smallest is `user-select: none` on the figure root, plus a `data-no-selection` guard in `handleMessagesSelection`. Add the file and a test (a drag selection spanning the unit text and the figure).

### F5. Seeding helper contract is incomplete, so "R01 resolved" is only partly true (Major; the store behaviour is verified, the e2e consequences are inferred)
- **What is resolved.**
  - `add_message` takes a `metadata` dict and writes it verbatim (`sqlite_store.py:2310-2376`).
  - `_serialize_message` returns it unchanged (2794-2814).
  - Content is stored as `content or ""`, which is consistent with hashing the stored text.
  - The only `lesson_units` merge is `lesson_units_for_insert` before the insert (`explorations.py:44-69`). Inserting `lesson_units` and `lesson_figures` together is the only valid path, and the design is right about that.
- **What is missing (item 9, item 10, O5):**
  - Who creates the session and the preceding user message, and which `parent_message_id` the helper pins.
  - Which user database the helper writes to. SEC-7 says records live in a per-user database. Item 10 calls the helper from `explainer-server.py:install(app)`, but `seed_home` runs before the app exists and seeds settings only.
  - The production insert also merges `lesson_marker_for_insert` and `turn_status` (`executor.py:1178-1204`). Seeded messages will lack the stretch marker and turn status. Neither the "Continue gate" nor "message is settled" behaviour of seeded lessons is specified.
- **E0 scripted answers are not specified.**
  - The protocol says I1 shows a "fixed scripted answer" per topic, identical across arms.
  - `turn_fixture.py` selects a script by a `[[e2e:name]]` marker in the latest user message. Typed Selection Tutor questions get the single `default` reply: "This is the fixture reply about the selected passage." (lines 14-17, 58-64, 118-129).
  - Per-topic scripted answers need new `SCRIPTS` entries and a way to trigger them without showing a marker to the participant. This is not in the file list.
- **Recommendation:** Add a helper contract paragraph covering session, user scope, parent id, marker and status. Add a task for scripted answers, with a decision on how the marker is hidden.

### F6. The runtime "text equals drawing" check is tautological, and 3 of the 12 corruption cases have no defined injection point (Major; design text; R36 only partly resolved)
- **What the design says.**
  - Lines 240 and 117 keep a read-time check that "every number in the text equivalent equals the number drawn" (`verify_failed`).
  - Both are produced from the same calculator output and one formatter.
  - R36 "declined" the sub-point (traceability line 94).
- **Which corruption cases cannot be applied.**
  - T-C01 "changed displayed value".
  - T-C07 "text equivalent disagreeing with the drawing".
  - T-C12 "missing step text".
  - The plan holds parameters and placeholders, not displayed values or step text. Step sentences are generated from `t()` keys. There is nothing stored to corrupt.
  - Either the corruption is applied to an intermediate render model that the design never defines, or the check cannot fail.
- **Recommendation:** Either delete `verify_failed` and the three cases (YAGNI, and a runtime check that cannot fail), or define the intermediate (render model) and say that the corruption cases mutate it.

### F7. Inert and failed-render fallbacks are described inconsistently across documents (Major; design text)
- **The conflict.**
  - CUJ 4 (line 149): an invalid or stale record shows "the lesson text only, with no figure text".
  - Failure table F1 says "Lesson text only, no figure and no figure text".
  - Walkthrough section 5 (line 78) says "Text version is also shown on the inert fallback when the unit text allows".
  - Walkthrough section 6, "Inert record", says "Text and a short note; no stepper; no Ask".
  - CUJ 5 says there is a short note after a render failure.
- **Why it matters.** H3 and the acceptance tests depend on what an inert figure shows. R16 is marked applied, but the text it cites contradicts itself.
- **Smaller inconsistencies:**
  - The walkthrough keys the pointer by `(session_id, message_id, unit_id, unit_hash, figure_id)`. The design and ADR-5 use `(message_id, unit_id, unit_hash, figure_id)`.
  - ADR-4 and SEC-2 say `layer` 0 to 7. Appendix A uses `rank` 0 to 5 for `process_flow_v1`.
- **Recommendation:** Pick one fallback (I suggest lesson text only, no note, with `dt:figure_inert` logged) and fix all four places.

### F8. The arm contrast over-claims what it isolates (Major; design text)
- **The claim.** Protocol line 58 says "The contrast A versus B is the drawing, with information held equal by the parity rule."
- **What B adds beyond the drawing:**
  - A per-step caption list.
  - A code-generated text version that restates each step.
  - An element list.
  - Arm A has none of these.
- **Admission and the effect.**
  - The text version is a structured worked example. That is a known learning aid independent of the picture.
  - O15 admits B minus A "still includes the representation change". The protocol records the missing worked-example arm as a limit.
  - But the sentence in §3 and Claim 1's wording ("a typed deterministic figure ... improves") still attribute the effect to the figure.
- **Recommendation:** Reword Claim 1 as "figure plus its step text". Alternatively add the owner's option 2 or 3 from O15.

### F9. YAGNI at altitude: about 35 files precede any learner evidence (Major; design text. The owner settled O13, so this is about ordering, not the flag)
- **The ordering.**
  - G1 authorizes S1.1-S1.6: two validators plus a Python reference, TS calculators, layout, text, a pointer store, a preference hook, `FigureView`, six locale files and an e2e project.
  - E0 is the only step that tests whether any of it matters.
- **The cheaper path is already in the draft.**
  - Alternative I (hand-authored static per-step images) is described as "a cheaper pre-pilot the owner may run before G1" (line 320).
  - It is not a gate, and it is not in the protocol's order (E3, E4, E5, E2, E0).
  - A ceiling study of Claims 1 and 2 needs authored images in a fixture, not typed validators.
- **What the typed machinery protects.** It protects a product that exists only if E0 succeeds. That is why this is a gate-ordering finding, not a request to cut the design.
- **Recommendation:** Offer the owner an explicit G1a (the pre-pilot or a client-only slice, already Alternative J) before G1. R08 asked for exactly this choice. The text added Alternatives I and J but still puts the whole slice at G1.

### F10. The coordinator is "read" for display with no stated display (Nit; design text)
- The design says "The coordinator is read for display only" (line 226). Walkthrough rule 1 says the figure reads the snapshot "for display".
- Nothing in the CUJs or modes displays coordinator state. The only consumer is the correlation fields in `dt:figure` events (acceptance spec section 4: epoch and jobId).
- That is extra coupling to `useOptionalExplanationCoordinator` for a study-only event field. Either drop it or name the display.
- The 11-type `dt:figure` event layer with correlation fields is likewise study scaffolding. It is acceptable if kept out of the product path, as the scope guard says.

### F11. Smaller verified or design-text items
- **Stop-propagation claim (line 246).** The unit host already ignores events whose target is not the host: `if (event.target !== event.currentTarget) return;` (`LessonUnits.tsx:156`). The explicit stop-propagation is not needed for the unit host. Say that, and say whether other ancestors need it.
- **PocketBase.**
  - `/api/sessions/capabilities` reports the `figures` flag from `lesson_flags()` regardless of store (`sessions.py:91-105`).
  - Mount rules require `figures` and `reader` but not `grounded_exploration_anchors`, which the Ask contract requires.
  - Acceptance spec section 4 removes `store_unsupported` on the grounds that PocketBase "already fails closed because `grounded_exploration_anchors` is false". That holds only for Ask. A figure on a PocketBase message would mount if metadata were present. Harmless today, since nothing writes it, but the F9 failure row and the sentence are not accurate.
- **File list gaps:**
  - `web/tests/lesson-capabilities.spec.ts` needs a `figures` case.
  - Item 12 lists `contracts/generated/api.ts` but not any other generated artifact (I found `turn-protocol.ts` only mentions `generation` in a comment, so likely fine).
  - Item 4 needs a `lesson_flags()` consumer check. I found `learning_mode.py:25` iterates named keys, so likely fine.
- **`rank` is a coordinate in all but name.** For `process_flow_v1` the author supplies an integer column per node. The design contests that "layer is a coordinate" (R14), and I accept the distinction, but SEC-2's "no position field" is true only by definition. Note it in the Claim 3 smuggling check as a non-issue with a stated reason.
- **d_z is not cleanly defined in this design.** In a design where A, B and C occur on different topics, the paired difference includes topic variance. The sample-size table is for a plain paired t-test, while the analysis is a mixed model. Fine for planning, but say so, or define the smallest effect in rubric points with an assumed SD.
- **Mixed-language output.** Step sentences come from UI-language `t()` keys while captions and lesson text are lesson-language content. A learner whose UI is `de` and whose lesson is `en` gets mixed text. State the behaviour.

## 3. The 15 claims I re-checked

| # | Claim | Result |
|---|---|---|
| 1 | Lesson owns no tools; `augment_kwargs` is a no-op | **Held** (`loop.py:40,87-95`). |
| 2 | A tool round's prose is published unless a discard policy exists | **Held** (`agent_loop.py:750-762`). I did not locate the three other discard hooks. |
| 3 | Units stamped at insert; cancel path; unit id format | **Held** (`executor.py:1184-1204` and `1390-1411`; `units.py:69-75`). |
| 4 | Metadata unchanged and untruncated; no other route caps it | **Held.** `_serialize_message` returns it as is. In `sessions.py` the only metadata handling is redaction of private keys (`provider_response_state.py:111-118`) and per-event tool-metadata caps. I did not read `event_preview.py`. |
| 5 | Whitelist and grounding; tutor turns are tool-free | **Held** (`_turn_runtime_shared.py:1195-1225` and `1307-1371`; `request_preparer.py:181-192`). |
| 6 | Coordinator disabled when audio is off; interrupt and return | **Held** (`explanation.ts:211-215,274-293,314-315`). Nothing in the figure design needs edits there. |
| 7 | Playback exposes start, end, error, stop only | **Held** (`speech-playback.ts:6-11`). The internal `SpeechAudio` type carries `currentTime` and `duration`, as the ADR says. |
| 8 | Copy points of `lesson_units` | **Held, with a note.** Beyond `ChatStateAdapter` and `QuizFollowupContext`, `ChatMessageList`, `ChatWorkspace` and `QuizFollowupTabBody` carry it. I found no other copies in components, context, lib or hooks. |
| 9 | `LessonUnits` mount point and boundary | **Held.** The figure goes inside the per-unit div (lines 184-223). `UnitsBoundary` falls back to `WholeMessage`. A unit's `onKeyDown` already guards on the target. |
| 10 | Flag defaults and stale documentation | **Held** (`runtime_settings.py:44-52`, 955-965 and 1547-1551; `LessonExperienceFlags` at `sessions.py:47-54`; `session-api.ts`; the exact-dict test at `test_runtime_settings.py:73-82`). |
| 11 | ADR-2 registry and catalog exposure | **Held.** `public_catalog()` does not filter on `agentic` (`registry.py:72-80`). `validate_payload` takes a raw string and returns `(ok, value, error)` (`protocol.py:124,136-166`). `manim_*` plugins are a precedent of non-agentic entries. I did not read `readiness.py`, the router or `VisualizeConfigPanel.tsx`. The ADR's choice not to register is justified. |
| 12 | Route budget script and lazy chunks | **Held.** It counts only `<script src>` entries in the served HTML (`route_budgets.mjs:100-108`), so an on-demand chunk is probably not counted. That means the budget cannot see the figure chunk. The design's "confirm with one build" is correct, and the design should say the script cannot measure it. |
| 13 | Checkpoint strictness | **Partly re-read.** `extra="forbid"`, `v: Literal[1]` and the 64 KiB cap are confirmed. I did not re-read the silent-read-failure path in `learning_mode.py`. |
| 14 | E2E fixture capabilities | **Partly re-read.** `turn_fixture.py` streams text only, selects by marker, and gives typed Selection Tutor questions one default reply. `seed_home` seeds settings only (see F5). I did not read `e2e-fixture-stack.mjs`. |
| 15 | Test and layering gates | **Partly re-read.** `architecture:check` covers the new directories, and `lib` may not import from components. Vitest includes only `tests/**/*.spec.ts(x)`. `.test.ts` runs under the node runner via `tsconfig.node-tests.json`, and `lesson-units.test.ts` is a precedent. The design's `.test.ts` and `.spec.tsx` split is correct. I did not read `i18n_audit.mjs`. |

**Label check.**
- The design marks `lesson_units` copy points "[V] / [V\*]". The count and files are right.
- ADR-2 labels the exposure claims `[V\*] (reviewers' reading)`. I verified the registry and protocol half, so that half is under-labelled.

## 4. Revision 2 specifics

**Owner overrides.**
- Ask is not silently deferred.
- No Ask mechanism is formally chosen (the O14 table is neutral). Contract item 2 leans to option 1, and E0 can run without Ask (F3).
- The flag is built, with files 1-3, 12 and 13.
- S1.1-S1.6 do not depend on O14. One wording mismatch: ADR says S1.1-S1.5.

**Pinned p111_sigmoid values, by hand.**
- zh 0.400, ah 0.5987 (0.599), zo -0.3592 (-0.359), ao 0.4111 (0.411), L 0.02227 (0.022).
- do 0.05112 (0.051), gw2 0.03060 (0.031), dh -0.007369 (-0.007), gw1 -0.003684 (-0.004).
- nw1 0.80184 (0.802), nw2 -0.61530 (-0.615).
- All pinned values hold. p221_relu pre-activations are 0.5 and 0.1, so the relu kink rule is satisfied.
- The limits (7 nodes, 12 edges) follow from n_in ≤ 3, n_hid ≤ 3, n_out = 1.

**Protocol arithmetic.**
- d_z 0.4 for one comparison gives n = 49.06, so about 49. Correct.
- Two comparisons at alpha 0.025 give 59.4, so about 60. Correct.
- At n = 60, power is about 0.80 at 0.4 and 0.95 at 0.5. Correct.
- The other rows are within rounding. Between-subject 63 per arm, d_z 0.8 about 12, d_z 0.5 about 32 and 38, d_z 0.3 about 87.
- The "one in four" claim for the pilot is correct.
- Over-claim risk remains in the stop rules. Phase L's "upper bound below 0.4" needs a point estimate near 0.15 or lower at n = 60. A true effect of 0.2 stops the build about one time in three. That is acceptable, but the protocol does not state that cost.

**Twelve sequences.** The two six-permutation blocks, with topic order reversed in the second, do separate topic from position. At n = 12, topic, position and arm are still partly confounded, as the protocol says. I found no arithmetic error.

**New contradictions.** F7, F3 (S1.5 versus S1.6), and the `layer` and `rank` and pointer-key mismatches. I found no mismatch in the closed reason-code list (17 codes in both the design and the acceptance spec), the limits (16 KiB, 3 per message, 1 per unit, 8 steps) or the case ids (T-C has 12 corruptions plus C13).

## 5. Former findings

| ID | Status | Why |
|---|---|---|
| R01 attach path | Resolved on paper, residue | ADR-3 and item 9 name a whole-message insert through `store.add_message`, which is the only valid path (verified). Residue: session, user scope, parent id, marker and status are not specified (F5). |
| R02 Ask path | Resolved as a contract, mechanism open (by owner) | The contract is written and matches the observed busy behaviour. Residue: contract item 2 leans to option 1, the `selected_text` rule is incomplete, and G3 can bypass Ask (F3). |
| R03 validator signature and hash | Resolved | `validate_lesson_figures(metadata, message_content)` recomputes units. The web already exports a synchronous `unitHash` (`lesson-units.ts:126`; `sha256Hex` at line 79 is a private synchronous implementation), so the author's contest of the web half is correct. Residue: the TS validator binds to stored `lesson_units` through `validateLessonUnits`, while Python recomputes with `lesson_units_metadata`. They agree for helper-written messages. A message stored by an older splitter could differ, which is worth one fixture. |
| R08 machinery before E0 | Partly resolved | Alternatives I and J were added. The phased G1 R08 asked for is not offered (F9). |
| R16 failure states | Not fully resolved | CUJ 4, F1 and the walkthrough contradict each other (F7). |
| R21 exact values | Partly resolved | Values are pinned, but F1 and F2 show gaps. |
| R36 tautological verifier | Declined sub-point still open | See F6. |

No other "applied" row in the traceability table failed on the items I checked. I did not re-verify R04-R07, R09-R13, R15, R17, R19-R20 or R22-R35 line by line.

## 6. Owner challenge questions I applied

1. **Baseline stability.**
   - Arm A is stable because it is fixed and silent, not because it reflects the product.
   - The comparison cannot say anything about audio lessons, a live planner, an unscripted tutor or non-reading learners. The protocol states these limits.
   - Arm A also lacks a worked-example text (F8).
2. **Isolation.**
   - B versus C isolates the reveal reasonably, since both use the same record, with only the stepper and the read-ahead limit differing.
   - A versus B does not isolate "the drawing" (F8). Topic is partly confounded at n = 12. The design admits this.
3. **Fixed templates.**
   - They are sufficient for a ceiling experiment on three authored scenarios.
   - They cannot express an arbitrary graph, model-chosen parameters or a tutor mark. The deferral rests on build cost. ADR-4 and E2 say so honestly. I raise no objection.
   - The layout under the templates is where the actual weakness is (F1).
4. **Reuse of visualization machinery.** The ADR-2 decision holds against the code I read. The validator signature cannot take the message text, the catalog lists every enabled entry, and the lesson owns no tools. `fig1` is not a second general-purpose protocol. It has no registry and no envelope. I agree with the decision.
5. **Unnecessary state or agents.** No agents. The state is the record, a pointer store, a preference and event logging. The pointer store and the preference hook are small. The coordinator read is unexplained (F10). Nothing here is a Claim 3 smuggle: no operation log, no revision counter, no target kind, no canvas dependency, no freehand input. `rank` is a column index, noted above.
6. **Interruption and replay.**
   - The pointer design (view state, never written to the coordinator) holds against the coordinator code I read: `beginTarget`, `interrupted`, `returnHome` and the disabled-when-audio-off path.
   - I did not run the walkthrough scenarios. Walkthrough step 3 of scenario B depends on calling `begin()`, which exists at `SelectionLearningLayer.tsx:254`. The design states that requirement.
   - Open risks: selection exclusion (F4) and the Ask mechanism.
7. **Educational evaluation.** The arithmetic is right. The pilot is correctly limited. Over-claim risks are in F8 and the d_z definition (F11). Ask is absent from the Claim 2 stop rule (F3).
8. **Security, accessibility, cost.**
   - Each ID has an enforcement class and a test.
   - Hope-class items: SEC-10 and SEC-11 (source-token grep, with the lint rule `[U]`), SEC-14 (Later), A11Y-5 (manual contrast) and A11Y-10 (a manual command). The spec labels them honestly.
   - The gaps are F4 (selection contamination has no test) and F6 (a check that cannot fail).
9. **Claim 3 smuggling.** None found. See question 5.

## 7. What rests only on design text or inference

- **Design text only:** F2, F3 (the Ask-in-G3 point), F6, F7, F8, F9, F10, and the d_z comment.
- **Arithmetic on the design text:** F1, which I did not run.
- **Verified in code plus inference:** F4 (the handler, `closest`, grounding error, all re-read; the missing file in the plan is from the file list). F5 (store behaviour and `turn_fixture.py` re-read; the e2e user-scope consequences are inferred).
- **Verified in code:** the claims table in section 3, and the three Blocker re-checks in section 5.
