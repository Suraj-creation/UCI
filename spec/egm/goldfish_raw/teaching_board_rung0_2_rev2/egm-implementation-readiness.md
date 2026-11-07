<!-- Raw reviewer report. Reviewer: egm-implementation-readiness. Task id (agentId): a08bd81821470c730. Status: completed (second launch; first launch died on a rate limit with no report). Saved verbatim from the SubagentHandback message. -->

# Implementation-readiness review, DetailedRange (lines 364-555), revision 2

Target: `spec/egm/design_draft_teaching_board_rung0_2.md`. Repository HEAD d29ff1789. I changed no files.

## 0. Read receipt

Read in full:
- Persona and standard: `agents/implementation_readiness.md`, `resources/document_standards/implementation-readiness-standard.md`
- `teaching_board_rung0_2/review_brief.md`
- The target (all 555 lines)
- `teaching_board_rung0_2/` supporting files: `adr_lesson_figures.md`, `acceptance_spec.md`, `owner_decisions.md`, `experiment_protocol.md`, `interruption_walkthrough.md`, `traceability.md`

Read after forming findings:
- `goldfish_raw/teaching_board_rung0_2_review_report.md`, lines 47-92, 147-159 and 175-214 (R01-R03, R13, R17-R21).
- `goldfish_review_report_teaching_board_rung0_2.md`, lines 84-104 (R01-R03 resolution entries).

Not read:
- The revision-1 folder.
- The recon and research files.
- The brainstorm record.
- The rest of the review reports.

Repository files read (code and config only; never `.env`, `data/` or secrets):
- Backend:
  - `deeptutor/services/config/runtime_settings.py` (lines 36-60, 945-972, 1385-1425, 1540-1555)
  - `deeptutor/api/routers/sessions.py` (lines 40-120, 480-560)
  - `deeptutor/services/config/settings_profile.py`
  - `deeptutor/capabilities/lesson/loop.py`
  - `deeptutor/capabilities/lesson/units.py`
  - `deeptutor/agents/loop/agent_loop.py` (lines 735-775)
  - `deeptutor/services/session/sqlite_store.py` (lines 54-114, 2300-2380, 2620-2660, 2780-2815, 4985-5030, and a grep of every `metadata_json` and `UPDATE messages` site)
  - `deeptutor/services/session/explorations.py` (lines 25-140)
  - `deeptutor/services/session/turns/executor.py` (lines 1170-1220, 1380-1430)
  - `deeptutor/services/session/_turn_runtime_shared.py` (lines 1190-1230, 1300-1375, 1540-1565)
  - `deeptutor/services/session/learning_mode.py`
  - `deeptutor/services/session/selection_actions.py`
  - `deeptutor/services/session/learning_experience.py` (lines 15-45)
  - `deeptutor/services/session/provider_response_state.py` (grep)
  - `deeptutor/visualizers/registry.py` (grep)
  - `deeptutor/api/routers/visualizers.py` (grep)
  - `deeptutor/api/contracts/export.py` (grep)
  - `deeptutor/testing/turn_fixture.py` (partial)
  - `scripts/export_frontend_contracts.py`
  - `.importlinter`
- Web:
  - `web/lib/session-api.ts`, `lesson-units.ts` (lines 1-150), `selection-tutor.ts`, `speech-playback.ts` (lines 1-40)
  - `web/components/chat/home/LessonUnits.tsx`, `SelectionLearningLayer.tsx` (lines 150-280)
  - `web/components/quiz/QuizFollowupTabBody.tsx` (lines 600-630)
  - `web/components/visualize/svg-theme.css` (grep)
  - `web/features/chat/ChatStateAdapter.tsx` (lines 1360-1400, 2060-2130, 2295-2335)
  - `web/features/chat/messages/ChatMessageList.tsx` (lines 170-195, 690-750, 935-975, 1225-1275, grep)
  - `web/features/chat/components/ChatWorkspace.tsx` (lines 370-425, 1770-1860, grep)
  - `web/features/chat/model/explanation.ts` (lines 305-325)
  - `web/context/QuizFollowupContext.tsx` (grep)
  - `web/scripts/route_budgets.mjs`, `e2e-fixture-stack.mjs`, `i18n_audit.mjs` (lines 1-90), `run-node-tests.mjs`, `generate-contracts.mjs`
  - `web/playwright.config.ts`, `web/package.json` (grep), `web/.dependency-cruiser.cjs`, `web/tsconfig.node-tests.json`, `web/vitest.config.mts` (grep)
  - `web/tests/lesson-units.test.ts` (grep)
  - `web/tests/e2e/fixtures/explainer-server.py`
  - `web/contracts/schema/openapi.json` (lines 5495-5710)
- Python tests and specs:
  - `tests/services/config/test_runtime_settings.py`
  - `tests/services/session/test_explorations.py`
  - `tests/services/session/test_learning_mode.py`
  - `spec/backend/services/config.md` (grep)
  - `spec/web/components-chat-home.md` and `features-chat.md` (stale lines)

## 1. Verdict

The plan is not zero-decision. Most of the 38 revision-1 findings are addressed on paper:
- The attach path is named.
- The Ask contract is written.
- The validator signature and hash are fixed.
- The flag is registered at every site that matters.

The defects that remain sit in three places:
- Appendix A is described as "exact", but the `mlp_backprop_v1` drawing is not determined.
- Several file paths and edit sites are wrong.
- The tests and fixtures are named but not specified.

I found no Blocker outside Appendix A. I found no silent Ask pick, no deferred Ask, and no dropped flag. There is mild O14 leakage into S1.3-S1.5 (finding 13).

## 2. Findings (critique first)

### F1. Blocker (for S1.3 and S1.4 only): Appendix A does not determine the `mlp_backprop_v1` drawing
Lines 380-400, 411-416.

The appendix fixes the formulas and presets. It leaves the figure itself open:
- **Node labels and ids.** The plan holds only `preset`, yet the digit rule says labels match `^\p{L}{1,3}[0-9]{0,2}$` and T-C02 "swaps a label". Nothing says what the labels are (x1, h1, o1?), who owns them, or what the `<local>` part of `fig:<id>:<kind>:<local>` is.
- **Index base.** `w1_{j}_{i}`, `x_i` and the `{value:...}` names are 0-based or 1-based? Unstated.
- **Where values are drawn.** The edge midpoints carry weights and gradients. Nothing places `zh/ah/zo/ao`, `do/dh`, the target `t_k`, or the loss `L`. The reveal groups contain no loss element at all.
- **Step to reveal mapping.** The plan gives `reveal` per step, but the appendix does not say which groups each canonical step must or may reveal. A plan could reveal `values_edges` in the `network` step. Nothing ties the step-name sentence to what was revealed.
- **Highlight ids.** `highlight` is a "subset of ids". It is not stated whether those are group ids or element ids. The selectable-element list (`E5-1`, A11Y-2) is also undefined.
- **Glyph marker.** A11Y-5 requires a glyph marker for emphasis. Which glyph is not stated.

Consequence: SEC-9 "layout snapshot tests per preset", T-U and E5-1 ("exactly its highlight ids") cannot be written without the engineer inventing the render model.

Recommendation: add a per-template element table with the following columns: element id, label, kind, position rule, step revealed, and value placeholder drawn on it. Fix the index base. State which element each `reveal` and `highlight` id names.

Evidence: design text only. Inferred, not code.

### F2. Major: the pinned layout puts two value labels at the same point in three of four presets
Lines 411-414.

I computed this from the stated formulas:
- Column x is 80 + 160·rank.
- A box is 120 wide, so the gap between boxes is 40 units.
- Every edge in a rank gap has its midpoint at x = 160 (+160 per rank), so all midpoint labels in one gap sit in a single 40-unit-wide column.
- For `p221_sigmoid` and `p221_relu`: y(x1) = 40, y(x2) = 110, y(h1) = 40, y(h2) = 110. Edge x1→h2 has midpoint y = 75. Edge x2→h1 also has midpoint y = 75. Two labels coincide.
- For `p231_tanh`: x1 at y = 75, x2 at y = 145, hidden nodes at 40, 110, 180. Edge x1→h3 has midpoint y = 127.5. Edge x2→h2 has midpoint y = 127.5. Edge x1→h2 and edge x2→h1 both have midpoint y = 92.5.
- At the `update` step, `w`, `gw` and `nw` all want the same midpoint.

A label such as "-0.600" needs roughly 36 units at 12 px. It cannot fit a 40-unit column with six edges' labels.

Other layout ambiguities:
- Is `x`/`y` a box center or a top-left corner? Unstated.
- `rank_count` for `process_flow_v1` is not defined (max rank + 1, or the number of distinct ranks?).
- Edges that skip ranks are straight lines through intermediate boxes.
- "Rows in order of node appearance" is undefined for mlp, whose nodes are template-generated.

Recommendation: specify label offset along the edge, a stacking rule for multiple values per edge, and edge routing for skipped ranks. Pin it with a snapshot of the p231 layout.

Evidence: arithmetic on the design's own formulas. Inferred, not code.

### F3. Major: step, reveal and limit semantics are internally inconsistent
Lines 373, 399, 404-405.

- "1 to 4 groups per step as a soft limit" conflicts with "over-limit values are rejected". It is not stated whether exceeding it rejects, warns or passes.
- For `process_flow_v1`, `reveal` holds node and edge ids, not groups. With 12 nodes and 24 edges (36 elements) and at most 8 steps of at most 4 ids, a maximum-size plan cannot be fully revealed. That is why the limit had to be "soft".
- No rule says every element must be revealed exactly once. An element that is never revealed would be invisible in stepwise mode. Complete mode "shows all steps' elements", which is a different set.
- A plan may reveal the same element twice. Unstated.
- A figure may be attached to a `next` unit. Unstated.

Recommendation: state a partition rule (each element revealed exactly once, in exactly one step), the exact limit action, and the unit kinds that may carry a figure.

Evidence: design text only. Inferred.

### F4. Major: validator behaviour is underspecified where the two languages must agree
Lines 372-374, 418-437.

- **Precedence.** `<script>` is "markup" (`forbidden_field`, row 1) and a disallowed character (`charset_invalid`, row 4). T-V22 hedges with "`forbidden_field` or `charset_invalid`". A single violating record can only have one expected code; no precedence is given. SEC-5 and SEC-12 have the same problem.
- **Placeholder ordering.** The charset excludes `{`, `}` and `_`, yet placeholders like `{value:w1_1_1}` contain all three. The text only says "after removing placeholders" for the digit rule. The order of "remove placeholders" and "check charset" is not stated.
- **Return shapes.** `validate_lesson_figures` "returns accepted items with reason codes for rejected ones", and `validate_plan(plan)` is named with no signature, error shape (first error or all errors), or TS inert-result type. The fixtures assert reason codes; they cannot assert one without knowing whether the first or all are reported.
- **Size measure.** "16 KiB" is not defined as UTF-8 bytes of which serialization. The store writes `json.dumps(..., ensure_ascii=False)` (`sqlite_store.py:54-58`). The browser has only the parsed object and must re-serialize, so key order and whitespace may differ. A 16 KiB boundary fixture would pass in one language and fail in the other.
- **`created_at`.** "ISO date-time" has no pattern. Python `fromisoformat` and JS `Date` disagree on forms like `Z`.

Recommendation: write a precedence list, one return type for each validator, a canonical serialization for the size check, and a `created_at` regex.

Evidence: design text, plus `sqlite_store.py:54-58` (read in code).

### F5. Major: the digit rule has holes and a scope contradiction
Lines 375, 374; ADR-4 line 113; SEC-4.

- Only `Nd` is banned in captions. `No` and `Nl` are allowed by the charset (so "①", "½", "Ⅷ" and superscripts pass), and so does any number written in words. The rule's purpose is that every number shown comes from code.
- `title` and `alt_text` are not covered at all. Numbers there (for example "a 2-layer net, loss 0.42") are neither code-computed nor checked. `alt_text` becomes the SVG's accessible description (A11Y-3), so it is exactly the unchecked channel a screen-reader user reads.
- The design says "calculator templates only" and `circle_parts_v1` has a calculator (r, d, c placeholders). ADR-4 line 113 says `process_flow_v1` **and `circle_parts_v1`** labels "may carry digits". These two statements contradict each other.

Recommendation: extend the rule to `No` and `Nl`, and decide whether title, alt_text and circle captions are inside it. Make ADR-4 and the design agree.

Evidence: design text only. Inferred.

### F6. Major: the E3 and validator test cases are listed but not executable as written
Lines 538-549.

- T-C02 "swapped label" and T-C01 "changed displayed value" give a record that is still valid. Rejecting them needs a reference comparison or a render-model verifier. That verifier's signature is not specified; `verify_failed` is described only as "structural or text-number disagreement at runtime".
- Neither corruption nor any of the others has an expected reason code per case ("Rejected with the reason code").
- T-V01 to T-V20 are "one fixture per rule and reason code", but there are 17 validator codes. `flag_off`, `chunk_load_failed` and `render_error` are browser-only. `verify_failed` is TS-runtime only. They cannot be shared fixtures "in both languages".
- T-N06 is listed under `figure-calc.test.ts`, but the finite-difference check is described in the Python reference (item 7). The calculator entry point must accept explicit weights (the validator rejects arbitrary ones), and no function signature is given. The perturbation distribution, seeds and which presets are not stated. The finite difference is stated as h = 1e-5 only in ADR-4 and the protocol.
- T-P01 "every figure fact and number appears in the lesson text" is checkable for numbers only if the format is normalized. The lesson says "0.4" while the figure formats "0.400", so it needs a stated normalization. "Label relationships" cannot be checked by code at all; that part is a manual review.
- E4-1 to E4-12 and E5-1 to E5-3 are tagged "spec.tsx, e2e" without saying which case runs where. E4-8 "no network request for the chunk" needs a browser test, not vitest.

Recommendation: add an expected-code column, name the verifier and calculator signatures, give the perturbation spec, and allocate each E4 and E5 case to unit or e2e.

Evidence: design and protocol text. Inferred.

### F7. Major: the shared fixture file has no schema, and its lesson text has no owner
Lines 464-471, 546.

`tests/fixtures/lesson_figure_cases.json` is described as "valid plans for the three templates; invalid cases per reason code; hash and id mismatch cases". `unit_id` and `unit_hash` depend on the lesson text, which the file must therefore contain.

Not stated:
- the field names;
- whether hashes are stored or computed at test time in both languages;
- who writes the lesson text;
- where the authored lesson fixtures behind T-P01 live (not in the file list).

S1.2's exit check needs these, but the lesson content is owner gate O11 (Open). The existing `tests/fixtures/lesson_units_cases.json` (`{name, content, expected}`, read by `web/tests/lesson-units.test.ts:17-21`) is the obvious model, but the plan does not name it.

Recommendation: give the schema, state that hashes are computed in the test from the text, and allow placeholder lesson text for S1.2 independent of O11.

Evidence: design text plus the fixture-reading pattern in `lesson-units.test.ts`.

### F8. Major: wrong paths and missing edit sites in the web file list
Items 23 and 24; line 505-507.

- Item 23 names `web/features/chat/ChatWorkspace.tsx`. It does not exist. The file is `web/features/chat/components/ChatWorkspace.tsx` (verified by read).
- Item 24 names `web/components/chat/home/QuizFollowupTabBody.tsx`. It does not exist. It is `web/components/quiz/QuizFollowupTabBody.tsx:611-620` (verified).
- `ChatWorkspace.tsx:1853` is the selection-popover prompt (`verifiedSelectionUnit`), not a prop thread. The real flag and prop sites are:
  - `ChatWorkspace.tsx:374-418`, where `lessonReaderFlag` is set from `getLessonCapabilities` at line 389;
  - `ChatWorkspace.tsx:2861`, where `lessonReader` is passed down.
- `ChatMessageList.tsx` has two prop layers: the row component (about 690-722) and the list (2074-2153, passed at 2513). Only the first appears in the plan (`:182,712,954`).
- Item 13 cites `session-api.ts:32-37,44-58` but not the `LessonCapabilities` interface at lines 9-24, which also needs the new field.

Recommendation: correct both paths, list `ChatWorkspace.tsx:374-418,2861` and `ChatMessageList.tsx:2074,2151,2513`, and add the interface.

Evidence: verified in code.

### F9. Major: selection exclusion has no stated mechanism, and the keyboard rule is unnecessary
Lines 246, 501.

- The figure sits "inside the unit wrapper", which carries `data-unit-id` (`LessonUnits.tsx:186`).
- `verifiedSelectionUnit` (`selection-tutor.ts:24-26`) finds the unit through `closest("[data-unit-id]")`. A selection that starts in unit text and ends in a figure caption therefore resolves to that unit, but the selected text is not in the stored message. The server then rejects it with "Selected text was not found" (`_turn_runtime_shared.py:1307-1366`).
- The popover is created in `ChatWorkspace.handleMessagesSelection` (lines 1788-1858). Excluding figure text means changing that code, or the figure markup, or CSS. The plan assigns exclusion to `LessonUnits.tsx` and names none of these.
- "Keyboard events stop propagation (the unit host handles arrow keys and Enter)" is not needed. The host handler returns when `event.target !== event.currentTarget` (`LessonUnits.tsx:156`). Calling `stopPropagation` could also swallow outer shortcuts.

Recommendation: pick the mechanism (a `data-figure-root` guard in `handleMessagesSelection`/`verifiedSelectionUnit`, or mount the figure as a sibling outside the `data-unit-id` element) and drop the keyboard instruction.

Evidence: verified in code.

### F10. Major: the seeding helper is under-specified, and unguarded in a shipped package
Items 9, 10, lines 472-475.

The helper is "given a session id, a user turn text, assistant text and plan items". It does not say:
- whether it creates the session (`add_message` raises on a missing session, `sqlite_store.py:2326-2327`);
- that it must set `preferences.lesson_mode = True`. Without it `lessonMode` is false and no unit renders (`ChatStateAdapter.tsx:2792`, `ChatWorkspace.tsx:418`);
- the parent chain between the user and assistant rows;
- whether to include the production-stamped `turn_status` or `lesson` (Next gate) metadata. The production path builds these through `lesson_units_for_insert` and `lesson_marker_for_insert` (`explorations.py:44-97`; `executor.py:1185-1204`), both gated on live flags. The plan says "computes `lesson_units` with `lesson_units_metadata`", which skips that gating.

Other gaps:
- The module lives under `deeptutor/testing/`, which ships in the package. `turn_fixture.py` has `require_safe_environment()`, which refuses a non-temp `DEEPTUTOR_HOME` (lines 89-97). The plan specifies no equivalent for a module that can write message metadata.
- Item 10 says the fixture server "calls the helper at start". It does not say where: `__main__` has no event loop and the store is lazily scoped. It also does not say where `DEEPTUTOR_LESSON_FIGURES` is set. The env override is read from the process environment when settings load, so it belongs in `e2e-fixture-stack.mjs` `fixtureEnv`, not in `explainer-server.py`.

Recommendation: add a call chain with the exact store calls, the guard, and the env location.

Evidence: verified in code (store, explorations, executor, turn_fixture, explainer-server).

### F11. Major: the e2e launcher is not a "project list"
Item 26, line 511.

`e2e-fixture-stack.mjs:206` is a ternary on `--explainer`: `explainer ? "explainer-journeys" : "lesson-journeys"`. There is no list to extend. Adding `figure-journeys` needs:
- a new CLI flag or an extra branch;
- a decision on whether it runs on the `explainer-server.py` backend (which requires a nonce and `DEEPTUTOR_LESSON_INTERACTIVE=0`) or the default `deeptutor_cli serve` backend, which has no seeding hook;
- `DEEPTUTOR_LESSON_FIGURES` in `fixtureEnv`.

The `ui-audit` `testIgnore` edit at `playwright.config.ts:22-32` is correct.

Recommendation: specify the flag name, backend, and env.

Evidence: verified in code.

### F12. Major: web component contracts are not specified
Items 18-21.

Not stated:
- the `FigureView` props;
- the pointer-store API (module singleton with subscribe, or context? the plan says only "Store keyed by...");
- the preference hook's return shape;
- how `grounded_exploration_anchors` reaches `LessonUnits` for the Ask gate;
- "settled" for the mount rule (non-streaming, non-provisional, positive integer message id, per `ChatMessageList.tsx:947-948`);
- how "unit visible" is detected for `ms_since_unit_visible`;
- how the "below 360 px container" test works (ResizeObserver or CSS).

The unit host also has roving `tabIndex` and `group-focus-within`; the plan does not say how the figure's controls take part.

Recommendation: add a props table and a store interface.

Evidence: design text plus the `LessonUnits.tsx` read. Inferred.

### F13. Major: user-visible strings are not specified, and the i18n audit sees literal keys only
Items 17, 25; line 416.

- The repository's keys are English phrases (`t("Explore this part")`, verified in `web/locales/en/app.json:3093`).
- The plan names "one key per canonical step per template" plus controls and announcements, but supplies no English wording. That includes step sentences, "Selected: output node, step 3", "Selection cleared", the "new" marker, the legend, and the Ask question frame (`Figure in <unit label>, step n of N ...`). The engineer would write the content.
- `i18n_audit.mjs:64-90` only extracts keys from `t("literal")` or conditionals of literals. Keys built dynamically per step are invisible to the audit, so missing translations would not be reported.
- Whether the Ask question text is localized with `t()` (item 17 says the builder "calls `t()`") or fixed English for the model is not stated.

Recommendation: add an appendix of keys with English text, and require literal keys.

Evidence: verified in code (`i18n_audit.mjs`, locales).

### F14. Major: ADR-3 and the plan disagree about the store boundary
ADR-3 line 92 says limits are "enforced at write (helper) and at the store boundary". Line 478 says "No change: ... the store". SEC-8 says "a 5 MB item costs no validation time (measured)", but the browser has only the parsed object. To "check serialized length before validation" it must re-serialize, which itself costs time proportional to the size. The `import_session` path (`sqlite_store.py:2494-2510`) is unvalidated.

Recommendation: either name a store change, or drop the "store boundary" claim and describe the cheap guard (for example, check array and string lengths before `JSON.stringify`).

Evidence: design text plus the store read.

### F15. Major: S1.1-S1.6 are mostly O14-independent, but three plan elements leak
Override check on the Ask gate.

Passes:
- Ask stays in Rung 2 (S1.7, items 28 and 29).
- Neither mechanism is silently picked.
- The flag is built (items 1-3, 12, 13).
- Ask is not deferred.

Caveats:
- Item 21 puts "the Ask callback after O14" into S1.5, which the plan places before S1.7. It is unclear whether S1.5 adds the prop or leaves it for S1.7.
- Item 20 builds the "Ask button (wired in S1.7)" in S1.4, and item 17 puts the Ask question builder in S1.3. The plan does not say whether the button is hidden, disabled, or absent until S1.7. E4/E5-1 do not need it, but T-U and a11y tests would see it.
- ADR-6's "contract both mechanisms must meet" is shaped like Option 1. A learner-typed field inside the figure (rule 2), a `begin()` call at Ask time (rule 4) and "disabled while streaming" (rule 5) all presuppose the figure sends. Option 2 "prefills a composer for the learner to edit" would make the learner type the question twice, and `begin()` would not fire at prefill time.
- `selected_text` is "a passage in the unit's stored text", but the selection rule is not given. It could be the whole unit, the first sentence, or capped at 500 chars (`MAX_ANCHOR_QUOTE_LENGTH` in `selection-tutor.ts:6`). The server clips and grounds the text, so this choice changes behaviour.
- Item 28 Option 1 "a builder producing the selection context without a Range" overstates the need. `buildSelectionTutorConfig` in `selection-tutor.ts:72-91` already takes a Range-free `SelectionTutorContext`. The `Range` is used in `SelectionLearningLayer` and `verifiedSelectionUnit`; the figure can supply the unit triple directly.

Recommendation: fix S1.5 to say whether the prop exists before O14, state the Ask button's pre-S1.7 behaviour, and soften the contract wording so it does not choose Option 1.

Evidence: verified in code (`SelectionLearningLayer.tsx:150-280`, `selection-tutor.ts`).

### F16. Major: S1.1 misses an existing failing test, and its exit check skips the folder
Item 3, line 443.

`tests/services/session/test_explorations.py:28-38` asserts that `load_system()["lesson_experience"]` equals a seven-key dict of all `False`. Code defaults all seven to `True` (`runtime_settings.py:44-52`), so I infer this test already fails at HEAD. I read it and did not run it. The plan lists only `test_runtime_settings.py:73-82`. After the eighth key is added, this test still fails. The plan says neither "update" nor "leave failing".

S1.1's exit check runs `tests/services/config tests/api`, not `tests/services/session`, so the problem would surface only in the later whole-folder run.

Recommendation: list the test with a disposition.

Evidence: read in code. The failure is inferred, not run.

### F17. Nit: `openapi.json` refresh is marked unknown but is answerable
Lines 113, 483.

`scripts/export_frontend_contracts.py` exists and calls `deeptutor/api/contracts/export.py`, whose `main` takes `--check` and `--output-dir` (lines 94-97). The plan could name the command. It should also say what to do if the refresh produces unrelated drift. `generate-contracts.mjs` reads only the committed `openapi.json` (lines 15-27).

### F18. Nit: A11Y-4 test scope vs the imported CSS
A11Y-4 tests `figure-view.css` for `transition` or `animation`. The imported `svg-theme.css:101` has `transition: opacity 0.15s ease` on `.dt-svg-root .node`. A figure using `.node` inherits it. The test would not catch it.

### F19. Nit: cross-file inconsistencies
- ADR-4 line 107 says `layer` 0 to 7. Design line 404 says `rank` 0 to 5. SEC-2 mentions both words.
- ADR-6 line 199 says S1.1 to S1.5 do not depend on O14. The design and protocol say S1.1 to S1.6.
- Walkthrough rule 2 keys the pointer by `(session_id, message_id, unit_id, unit_hash, figure_id)`. ADR-5 and the design use four fields.
- The design says "`:277`" and "`:440`" spec lines should be fixed but gives no replacement text. Both are stale "default off" statements (`spec/web/components-chat-home.md:277`, `features-chat.md:440`).
- Verification line 528 hardcodes `.venv/Scripts/python.exe` (Windows path). Line 448 cites "the owner's memory" for e2e flakiness; R34 asked for repository facts.

### F20. Nit: "messages with interleaved tool segments never mount units" is overstated
Line 246 carries a `[V*]` label. `ChatMessageList.tsx:1243` mounts units when a text segment equals the whole message content, even in the segmented path. Lesson turns have no tools, so it is harmless in practice, but the claim is not as stated.

### F21. Nit (protocol, outside my range; found by arithmetic)
"A second block with the topic order reversed gives twelve sequences and separates [topic and position]". With only orders T1,T2,T3 and T3,T2,T1, T2 is always in position 2, so T2 stays perfectly collinear with position 2. The arm contrast remains identified by balance; the topic and order terms cannot be fully separated.

## 3. Hand values for `p111_sigmoid` (verified)
I recomputed every pinned value from the stated formulas, using eta = 0.5 and the stated loss:

| Quantity | Computed | Pinned |
| --- | --- | --- |
| zh | 0.4000 | 0.400 |
| ah | 0.59869 | 0.599 |
| zo | -0.35921 | -0.359 |
| ao | 0.41115 | 0.411 |
| L | 0.02229 | 0.022 |
| do | 0.05112 | 0.051 |
| gw2 | 0.03061 | 0.031 |
| dh | -0.00737 | -0.007 |
| gw1 | -0.00368 | -0.004 |
| nw1 | 0.80184 | 0.802 |
| nw2 | -0.61530 | -0.615 |

All are correct to the stated precision. T-N01's tolerance of 1e-3 covers the 3-decimal rounding (the worst difference is about 3.7e-4).

The relu kink rule holds for `p221_relu` (hidden pre-activations 0.5 and 0.1). Limits are consistent: [3,3,1] gives 7 nodes and 12 edges.

## 4. Protocol arithmetic (brief item 4)
- d_z = 0.4, alpha 0.05, power 0.80: n = ((1.96 + 0.8416)/0.4)^2 = 49.1. That gives 49, so "about 49" is correct under the normal approximation. A t-based figure is about 51, not "50 to 60".
- Two comparisons at alpha 0.025: n = ((2.2414 + 0.8416)/0.4)^2 = 59.4. That gives 60, correct.
- n = 60 power at d_z 0.4 and alpha 0.025: Φ(0.857) ≈ 0.80, correct. At d_z 0.5: Φ(1.63) ≈ 0.95, correct.
- The 12/32/87 table, the smallest-detectable table (n = 6 gives 1.14, n = 12 gives 0.81) and the SE 0.30 are all right. P(estimate below 0.3 | true 0.5) = Φ(-0.67) = 0.25, correct.
- 6 arm permutations times 2 topic orders gives 12 sequences, so n = 60 is 5 per sequence. Correct (but see F21).

## 5. The 15 claims

| # | Claim | Re-checked | Verdict |
| --- | --- | --- | --- |
| 1 | Lesson turns own no tools; `augment_kwargs` is a no-op | `loop.py` read in full | Verified (`owned_tools = ()`, lines 40, 87-94) |
| 2 | Tool-round prose is published without a discard policy | `agent_loop.py:750-762`; `loop.py` has no `tool_round_output_policy` | Verified |
| 3 | Units stamped at insert; cancel path; id format | `executor.py:1185-1204, 1396-1411`; `explorations.py:44-69`; `units.py:65-75, 233-245` | Verified. Hash removes all whitespace and think tags, so whitespace-only edits keep the hash (nit). |
| 4 | Metadata read unchanged and untruncated | `_serialize_message` 2794-2814; `get_session` route; `provider_response_state.py` redaction | Verified for SQLite and the session route. The redaction only pops provider-private keys; I did not read that key list or `event_preview.py`. |
| 5 | Selection Tutor whitelist and grounding | `_turn_runtime_shared.py:1195-1225, 1307-1371` | Verified |
| 6 | Coordinator disabled with audio off | `explanation.ts:314-315` only | Verified for that line. Target kinds and completion rule not re-read. Nothing in the figure design requires editing the coordinator. |
| 7 | Speech playback API | `speech-playback.ts:1-40` | Verified (`onStarted`, `onEnded(whole/partial)`, `onError`, `onStopped`; internal `SpeechAudio` has `currentTime`/`duration`) |
| 8 | `lesson_units` copy points | Grep across `web/features`, `web/context`, `web/components`, `web/hooks`, `web/app` | Verified: `ChatStateAdapter` (type 357, reducer 1370-1385, history 2108-2110, DONE 2308-2323), `QuizFollowupContext` (65, 204, 502, 852, 976), plus `ChatMessageList`. A third reading site is `ChatWorkspace.tsx:1853` (selection only). No other site found. |
| 9 | `LessonUnits` mount and boundary | Full read | Verified (`UnitsBoundary` blanks the message; `WholeMessage` fallback). See F9. |
| 10 | Flag defaults and stale docs | `runtime_settings.py`; `sessions.py:47-54`; `session-api.ts`; `config.md:5,21-25,240`; both web spec lines | Verified |
| 11 | Visualizer registry and exposure | `registry.py:59-86`; `visualizers.py:44,117` | Partly. `public_catalog` exists and the router returns it. I did not read `readiness.py` or `VisualizeConfigPanel.tsx`. |
| 12 | Route budget script | Full read of `route_budgets.mjs` | Verified. It sums `<script src>` chunks found in each route's HTML, so a `next/dynamic({ssr:false})` chunk is probably not counted. No build was run. |
| 13 | Checkpoint strictness and silent read failure | `learning_experience.py:24-38` (64 KiB, `extra="forbid", strict`); `learning_mode.py:12-39` | Partly. Silent read failure at `:69-76` not re-read. |
| 14 | E2e fixture stack | `explainer-server.py` and `e2e-fixture-stack.mjs` in full; `turn_fixture.py` partly | Verified: `seed_home` seeds settings only; the stack hardcodes project selection (F11). |
| 15 | Layering and test gates | `.importlinter`, `.dependency-cruiser.cjs`, `i18n_audit.mjs`, `package.json`, `run-node-tests.mjs`, `vitest.config.mts` | Verified. No new rule is violated. `.importlinter` needs no change, but `lib-does-not-depend-on-ui` forbids `lib/` importing `components/`. Test naming matches (`.test.ts` is node, `.spec.tsx` is vitest). |

## 6. Former Blockers and traceability

- **R01 (attach path):** Resolved at the level of "a helper exists and inserts the whole message" (item 9, verified against the INSERT-only metadata writes). The helper itself is under-specified (F10).
- **R02 (Ask path):** Resolved as an open owner gate with a written contract (ADR-6). The text matches the owner override. It still lacks the numbered call chain R02 asked for, which the plan defers until O14 (F15).
- **R03 (validator signature and hash):** Resolved. `validate_lesson_figures(metadata, message_content)` recomputes units. `unitHash` and `unitId` are exported and synchronous (`lesson-units.ts:79,126,130`), and match Python's NFC then whitespace-strip order. See F4 for the remaining validator gaps.

"Applied" rows whose cited text does not fully resolve the finding:
- **R04:** The file list still has two wrong paths and omits `ChatWorkspace.tsx:374-418,2861` and the second prop layer (F8).
- **R05:** Mount rules exist, but the keyboard rule is unnecessary and the selection exclusion mechanism is missing (F9).
- **R17:** "Locale files added" lists no key strings (R17 asked for them), and the project-list description is wrong (F11, F13).
- **R19:** Cases have ids and inputs, but expected reason codes per case are missing (F6).
- **R21:** Marked "exact", but F1-F5 show open choices.
- **R27:** The "measured" claim and the "store boundary" wording do not hold (F14).

## 7. Owner challenge questions I can answer

- **Q3 (fixed templates).** `mlp_backprop_v1` has one hidden layer, one output and no biases. That is enough for the E0 target ("gradient at a hidden node multiplies by the derivative of the activation"). It cannot show gradient flow across two hidden layers or a multi-output network. ADR-4 states honestly that sufficiency is not decided by evidence, and I agree. The vocabulary's real weakness is F1-F3, not template count.
- **Q4 (second protocol).** The standalone `fig1` validator is not a general protocol. It cannot carry arbitrary payloads and has no renderer registry. ADR-2's reasons not to register hold in code as far as I read (F8 aside): the validator signature cannot take message text, and the catalog is returned by the router. Exposure details in `readiness.py` and the UI panel were not re-read.
- **Q5 (unneeded surface).** The additions are the metadata key, a validator pair, calculators, layout, a component and a preference. The Python reference and the Python validator have no production consumer beyond the seeding helper and E2. That was an owner choice (O13), so I do not call it a defect.
- **Q6 (interruption).** In the code I read, the unit host ignores events not aimed at itself, so figure controls cannot trigger its Enter and arrow handling. The interruption guarantees depend on a coordinator spy; I did not run any of it.
- **Q8 (enforcement).** The SEC-8 "5 MB costs no validation time (measured)" claim is a hope as written (F14). The digit rule is not complete (F5).
- **Q9 (Excalidraw smuggled in).** I found none: no operation log, executor, board revision, canvas dependency or freehand requirement. `process_flow_v1` does take an author-supplied integer `rank`, which is column placement but not a coordinate.
- **Q1, Q2, Q7** are protocol questions outside my lens beyond the arithmetic and F21.

## 8. What rests on text or inference rather than code

- **Design text only:** F1, F3, F4 (apart from the `ensure_ascii` point), F5, F6, F7, F12, F14, F19, F21, and the Q-answers.
- **Computation from the design's own formulas (I did the arithmetic, not the code):** F2, the hand values, and the protocol sample sizes.
- **Verified in code:** F8, F9, F10 (store, explorations, executor, turn_fixture), F11, F13 (audit and locale), F15 (selection code), F17, F18, F20.
- **Read but not run:** F16 (the failing test and every "verified" item above; no test, build or browser was run).
