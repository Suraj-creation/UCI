# Goldfish Annotated Review Report

* **Status: resolved (2026-11-05), by the owner's "auto accept" with two overrides.** All 38 PROPOSE FIX items were applied to the design, ADR, protocol, acceptance spec, walkthrough, traceability and owner-decisions files. Counts: **38 fixes applied; 2 sub-points contested and not applied as the reviewers wrote them** (R03 web hash: the web already exports `unitHash`; R14 `layer`: wording clarified, not a coordinate); **1 sub-point declined** (R36: moving implementation detail out of the architecture section); **0 escalated.** Owner overrides: **Ask about this stays in Rung 2** (fallback O14 rejected) and **a server flag `lesson_experience.figures` is built** (fallback O13 option A rejected; option B settled). Fallbacks applied for O5 (test-support helper), O15 (parity by an authoring rule, not an extra Arm A widget), O16 (`metadata_json`), O4, O9, O10. **Remaining unaddressed:** O14 (Ask mechanism), O2, O3, O6, O7, O8, O11, O1; and the revised design has **not** been re-reviewed by fresh reviewers. Revision 1 is preserved in `spec/egm/teaching_board_rung0_2_v1_reviewed/`.
* **Original status text (before the owner's decision):** awaiting owner decision; no fix applied.
* **Target:** `spec/egm/design_draft_teaching_board_rung0_2.md` (full file, lines 1 to 367) and its supporting files in `spec/egm/teaching_board_rung0_2/`
* **Review source:** [goldfish_raw/teaching_board_rung0_2_review_report.md](goldfish_raw/teaching_board_rung0_2_review_report.md) (38 consolidated findings, R01 to R38), six raw reports in `goldfish_raw/teaching_board_rung0_2/`
* **Date:** 2026-11-05
* **Method:** `egm-resolve` categories. The author wrote the design, so a wish to contest is not evidence. A finding is contested only where the author can cite code or text the reviewer could read.

**The design is not approved.** All six reviewers ended with "does not meet the standard" or "not approvable as written" for their range. Six reviews finishing is not an approval.

## Reconciliation in one paragraph

Every finding is accepted as a defect in the design text except two sub-points, which are contested with evidence (R03 web hash; the claim that `layer` is a coordinate). The three Blockers are real. I re-read the code behind each one: **R01** nothing updates `metadata_json` after insert (the only `UPDATE messages` statements set `parent_message_id`, `sqlite_store.py:521,2715`), and the e2e fixture server seeds settings only. **R02** the existing Selection Tutor `run` takes a DOM `Range` and sends a fixed action string (`SelectionLearningLayer.tsx:176-195`), so "Ask about this" is not a reuse but unwritten design. **R03** is half right: the Python validator cannot check `unit_hash` without the message text, but the web already exports a synchronous `unitHash(text)` (`web/lib/lesson-units.ts:126`), contradicting the reviewer's "no synchronous hash is exported". Beyond the defects, six reviewers converged on a larger point: **the first slice is bigger than the experiment needs** (R06, R08, R37, R36). That is a scope decision the EGM draft rules reserve for the owner, so it appears below as owner gates, not as an edit I make.

## Owner gates created or sharpened by this review (listed first because they need your decision)

Options are unranked per the EGM draft rule. The **fallback default** is provided because you asked for defaults. It is the safest reversible choice, not a recommendation among the options.

### O13. Scope of the first slice (R06, R08, R36, R37)

| Option | Builds | Does not build | Fails when |
| --- | --- | --- | --- |
| A. Client-only first slice | TypeScript validator, calculators, layout, text, `FigureView`, display preference (also the kill switch), web plumbing, test seeding helper that inserts whole assistant messages | Python validator, registry entry, server flag, API change, spec edits for them | A learner-facing rollback needs a server switch, or a model producer arrives before E0 ends |
| B. Client slice plus server flag and standalone Python validator | A, plus `lesson_experience.figures` (default off) through the config, router model and web mapper, and a standalone validator module with fixtures shared with TypeScript | Registry entry | The Python validator has no production caller until a producer exists |
| C. B plus the visualizer registry entry | B, plus a core non-agentic `figure_plan` plugin, catalog or UI filter, tests | n/a | The catalog, readiness row and Render Mode UI list the entry and users can disable it (`registry.py`, `readiness.py:541-580`, `VisualizeConfigPanel.tsx:70-73`, per reviewers) |

* **Fallback default:** A. It is the smallest, it keeps E0 reachable, and nothing in it blocks B or C later.

### O14. How "Ask about this" works in Rung 2 (R02)

| Option | Mechanism | Fails when |
| --- | --- | --- |
| 1. Range-free selection builder | A new builder produces a `selection_tutor_context` without a DOM `Range`; `FigureView` calls `prepareSelectionTutorTab` and `controller.sendMessage`; the learner types the question in a field inside the figure; `begin()` is called so the coordinator interrupts | Several files to thread (`FigureView`, `LessonUnits`, `ChatMessageList`, `ChatWorkspace`); the busy-thread rule drops the send with an error string (`SelectionLearningLayer.tsx:184-187`) |
| 2. Prefill the Little Aven or main composer | `FigureView` places the structured question text in a composer for the learner to edit and send | The main composer path (`dt:visualize-prompt`) leaves the lesson unit; the learner may delete the figure identity |
| 3. Defer Ask | Rung 2 pointing is highlight plus the text cue only; Ask moves to a later slice | The interruption task in E0 then cannot use an element question and uses the typed concept question in every arm |

* **Fallback default:** 3. It removes the largest unwritten piece from the first slice and keeps Claim 2 testable. The interruption task is then identical across arms, which also removes the arm-modality confound in R10.

### O15. Information parity in Arm A (R10)

| Option | Arm A content | Effect on the Claim 1 contrast |
| --- | --- | --- |
| 1. Lesson text only | Authored text, KaTeX and Mermaid where the lesson already uses them | B minus A includes extra information (computed values, relationships in the text version) as well as the drawing |
| 2. Lesson text plus the code-generated text version | Same facts and numbers as the figure's text equivalent, but no drawing | B minus A isolates the drawing from the information |
| 3. Both | Two baseline arms | The sample grows by a third |

* **Fallback default:** 2. It is the harder test and it matches the stop rule "do not advance merely because the renderer works." Say so in the protocol: it changes the baseline from "the existing Explainer" to "the existing Explainer plus the same facts as text".

### O16. Storage form and registry reuse as gates (R22)

The design labelled these "settled by repository evidence", but the EGM draft rule says an owner decision applies where more than one answer is defensible. Reviewers did not dispute that `metadata_json` works (re-read: `sqlite_store.py:2794-2814`, untruncated), but they did dispute that no other answer is defensible.

| Storage option | Fails when |
| --- | --- |
| `messages.metadata_json.lesson_figures` | Branch or export copies drop it; PocketBase size limit unknown |
| A new table with an artifact read path | New DDL with no version table; larger |
| A fence in the lesson text | Splitter and narration effects unverified |

* **Fallback default:** `metadata_json`. Registry reuse is decided by O13.

### O5 (sharpened). Seeding mechanism for E0 and E4

The fixture server `seed_home` seeds settings only (`explainer-server.py:201-216`) and the scripted model streams text (`turn_fixture.py:137,184`). No path attaches metadata after insert, so the only valid path inserts the whole assistant message (text, `lesson_units`, `lesson_figures`) through `add_message`. Options: (a) extend `explainer-server.py`, (b) a seeding helper in `deeptutor/testing/`. Option (c), a test route, stays excluded by SEC-7.

* **Fallback default:** (b), because the helper must compute `lesson_units` from the stored text using the repository's own splitter.

## Findings summary

| Category | Count |
| --- | --- |
| PROPOSE FIX (valid, edits defined) | 38 |
| CONTEST (whole finding) | 0 |
| Partial contests inside a PROPOSE FIX | 2 (R03 web hash; R14 `layer`) |
| ESCALATE | 0 (the owner gates above arise from valid findings, not from missing evidence) |
| DECLINE | 1 sub-point (R36: moving implementation detail out of the architecture section) |

Severity is the reviewers'. I have not changed any.

## Findings

### Blockers

#### R01. No attach path; validate-on-write has no caller; circular `message_id` [`egm-implementation-readiness`, `egm-design`, `egm-comprehension`, `egm-structural`, `egm-zoom-out`] - Blocker (I); Major (others)
* **Affected scope:** design lines 35, 40, 142, 161, 196, items 3, 19, 24; SEC-5, SEC-7; O5.
* **Description:** The stored record carries `message_id` and `source_revision`, which do not exist until the row is inserted; nothing writes `lesson_figures` in production; the seeding mechanism has no file named.
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** Verified. `sqlite_store.py` writes `metadata_json` only in INSERTs (2350, 2499); the only `UPDATE messages` statements set `parent_message_id` (521, 2715); `import_session` writes caller metadata unvalidated (2499-2510). The fixture server seeds settings only.
* ***Proposed Edit:*** Design item 24 and ADR-3: name the attach path as a test-support helper that inserts a whole assistant message with `lesson_units` (from `lesson_units_metadata(content)`) and `lesson_figures` through `store.add_message`. Drop `session_id` and `message_id` from the stored record. Rewrite SEC-5 as "write-time validation is the seeding helper calling the validator; read-time validation is the production control." State that E0 is not runnable at the end of slice S1.

#### R02. "Ask about this" is unwritten design that does not fit the Selection Tutor path [`egm-codebase-details`, `egm-implementation-readiness`; others Major] - Blocker (B, I); Major (Z, S, D, C)
* **Affected scope:** line 88, CUJ 3, ADR-6, item 18, E4 case 3, E5, walkthrough section 4.
* **Description:** Item 18 says the attachment point is decided during implementation. The existing path needs a `Range` and sends a fixed action string; no input exists for the learner's question; the thread key shares figure and ordinary selections; `begin()` must be called for the interrupt.
* ***AI Suggestion:*** PROPOSE FIX, after owner gate O14.
* ***Justification:*** Verified at `SelectionLearningLayer.tsx:176-195,225,254`: `sendMessage` content is `t(SELECTION_ACTION_REQUESTS[target.action])`, `range` is a DOM `Range`, and `begin(...)` is the interrupt. ADR-6's `[V*]` label for "reuse" is wrong; it is `[U]`. The zero-decision rule fails while item 18 leaves the choice open.
* ***Proposed Edit:*** Relabel ADR-6 `[U]`. After O14, write the chosen path as a numbered call chain (files, functions, signatures, input location, `selected_text` rule, tab-key policy, disabled state, `begin()`). If the fallback (3) is chosen, remove Ask from CUJ 3, ADR-6, walkthrough steps, E4 case 3, E5 case 1 and item 18, and move it to "Future Improvements".

#### R03. Validator signature cannot check `unit_hash`; synchronous hash on the web [`egm-codebase-details`, `egm-implementation-readiness`] - Blocker (B); Major (I)
* **Affected scope:** item 3 (line 293), items 7 and 12, SEC-5.
* **Description:** `validate_lesson_figures(metadata, units)` lacks the message text; on the web the only exported SHA-256 is asynchronous.
* ***AI Suggestion:*** PROPOSE FIX, with a partial CONTEST.
* ***Justification:*** The Python half stands: stored units carry `{id, start, end, kind}` only, so the hash needs the message content (`units.py:69-75,233`). **Contested, web half:** `web/lib/lesson-units.ts:78-79` documents a *synchronous* SHA-256 ("ids are needed during render; crypto.subtle is async") and exports it through `unitHash(text)` (`:126`) and `unitId(...)` (`:130`). The reviewer's statement that "no synchronous hash is exported" is wrong for the unit hash. A synchronous *message-level* hash for `source_revision` is not exported, which is the reason to drop `source_revision` (R37).
* ***Proposed Edit:*** Item 3: signature `validate_lesson_figures(metadata, message_content)`, recompute units with `lesson_units_metadata`. Items 7 and 12: bind on `(unit_id, unit_hash)` using `unitHash` and `validateLessonUnits` (`lesson-units.ts:336`); no new hash helper; no `source_revision` (R37).

### Major

#### R04. Wrong copy-point count and label; file list incomplete; live DONE path [`egm-design`, `egm-comprehension`, `egm-structural`, `egm-zoom-out`, `egm-implementation-readiness`, `egm-codebase-details`] - Major
* **Affected scope:** line 125 (`[V]`), 145, items 12 to 14, CUJ 1.
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** Both `ChatStateAdapter.tsx` (357, 489, 1370-1384, 2108, 2308-2323) and `QuizFollowupContext.tsx` (65, 204, 495-502, 852, 976) carry the metadata, and the prop chain runs through `ChatMessageList.tsx`, `ChatWorkspace.tsx` and `QuizFollowupTabBody.tsx`. The label `[V]` for "two copy points" is wrong. A record attached after the turn cannot arrive in the DONE payload, so a live-streamed lesson shows no figure until history reload.
* ***Proposed Edit:*** Correct line 125; rewrite items 12 and 13 with each file, type, reducer and prop; state that figures appear on history load or seeded sessions, not on the live DONE path, and add this to CUJ 1 and E4. Decide the quiz follow-up surface: figures are not shown on tutor replies because nothing writes `lesson_figures` there, so no copy in `QuizFollowupContext.tsx` (reviewer B's position; D4 recorded).

#### R05. `LessonUnits` mount rules unspecified [`egm-design`, `egm-comprehension`, `egm-implementation-readiness`, `egm-structural`, `egm-zoom-out`, `egm-codebase-details`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** Units render only when usable and settled; per-unit DOM is keyed by ordinal and reused on rebuild; keyboard events and selection popovers are handled at the unit host.
* ***Proposed Edit:*** Design item 12: add a numbered mount rule list (flag, `reader`, `explorations` if Ask exists, settled, not provisional, valid units, record present, preference not `off`), a state key built from plan identity, a keyboard stop-propagation rule, a selection-exclusion rule for figure text, and tests for flag off, no record, streaming, rebuild and message-with-tool-segments (units never mount there). State that no figure and no note appear when units do not render.

#### R06. ADR-2 reuse is nominal; registry entry adds a user-visible surface [`egm-design`, `egm-comprehension`, `egm-structural`, `egm-zoom-out`, `egm-implementation-readiness`, `egm-codebase-details`] - Major
* ***AI Suggestion:*** PROPOSE FIX, as owner gate O13 and O16.
* ***Justification:*** The reused parts are the manifest class and a validator type that takes a raw string. The `[U]` about catalog exposure is answered by reviewers: `public_catalog()` does not filter on `agentic`, the entry appears in `/api/visualizers/list`, in `readiness.py` and in the Render Mode select, and users can disable it. ADR-2's own reversal condition is already met. Six reviewers recommend the standalone validator; none argued for the registry.
* ***Proposed Edit:*** Rewrite ADR-2: record the finding, present O13 as the choice; if the owner picks A or B, move registry registration to "Future Improvements". Resolve the `[U]` in the text. Remove item 4 and item 21's registry tests if A or B.

#### R07. S1 has no phasing; S2 and S3 undefined; line 4 versus line 282 [`egm-codebase-details`, `egm-implementation-readiness`, `egm-comprehension`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** Valid by inspection of the plan. Phasing is part of the readiness standard.
* ***Proposed Edit:*** Split the first slice into ordered steps with exit checks, for example: S1.1 flag and contract; S1.2 validator and shared fixtures; S1.3 calculators, layout, text; S1.4 `FigureView` unmounted with tests; S1.5 plumbing and mount; S1.6 seeding helper and e2e; S1.7 specs. Define S2 and S3 against G2 and G3 or remove the tags. Reword line 282 to "the first slice that G1 would authorize"; line 4 stays "nothing is authorized".

#### R08. First slice builds machinery before the experiment that decides it is worth building [`egm-zoom-out`, `egm-structural`, `egm-design`] - Major
* ***AI Suggestion:*** PROPOSE FIX, as owner gate O13.
* ***Justification:*** No producer exists before E0, yet the first slice includes a Python validator and schema, a registry plugin, a server flag and API edits, 16 SEC rules aimed at model content, and a runtime verifier. The "cheaper decisive alternatives" (hand-authored per-step SVG; client-only fixtures; an authored SVG or Mermaid with reveal) are missing from Alternatives A to H. This is a scope decision for the owner.
* ***Proposed Edit:*** Add alternatives for the client-only variants and say why each backend element must precede E0, or adopt O13 option A. Reduce SEC rules that apply to a producer that does not exist (SEC-14, SEC-16) to "applies when a producer exists".

#### R09. "Rung 0 is measured" overclaims; Arm A is not the shipped Explainer [`egm-comprehension`, `egm-structural`, `egm-design`, `egm-zoom-out`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** Arm A has no audio, no live model, no Quiet or Interactive mode and scripted replies. The ceiling caveat is in the protocol only.
* ***Proposed Edit:*** Design line 20: "authored text baseline, not the shipped audio Explainer." Overview: add "No result transfers to audio lessons." Protocol section 9: carry the audio limit into the stop-rule wording.

#### R10. A-to-B contrast is not figure-only [`egm-design`, `egm-comprehension`, `egm-zoom-out`, `egm-structural`] - Major
* ***AI Suggestion:*** PROPOSE FIX, as owner gate O15.
* ***Justification:*** Arm A content rule differs between line 35 and protocol section 3 (Mermaid); B and C add computed values; question modality differs; author and instrument parity are undefined.
* ***Proposed Edit:*** Fix Arm A content per topic in advance; apply O15; make the interruption question modality identical in all arms (O14 fallback does this); add an equal-effort text control or state its absence; state the scope as "authored, audio-off lessons only."

#### R11. Resumption measure and Ask form assume a step that Arm B lacks; Arm C can read ahead [`egm-design`, `egm-comprehension`, `egm-zoom-out`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** In B the figure is complete, so there is no "next unseen step". The text version lists all steps in C, so learners can read ahead and the contrast erodes.
* ***Proposed Edit:*** Protocol section 5: define resumption as a free-response "state the last relationship covered and what comes next", scored 0 to 2 in all arms; make transfer the only Claim 2 stop-rule outcome and resumption descriptive. In C, the text version shows only revealed steps. ADR-6's question form: omit `step n of N` in `complete` mode.

#### R12. Thresholds, stop rules and "do not build further" are over-claimed [`egm-design`, `egm-comprehension`, `egm-zoom-out`, `egm-structural`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** At n = 12 the standard error of d_z is about 0.30; a true effect of 0.5 yields an estimate below 0.3 roughly a quarter of the time; the protocol itself says the pilot cannot confirm effects below about 0.8. My check: Phase L is sized for d_z 0.5 while the threshold of interest is 0.4, which needs about n = 49 under the same normal approximation (t-based: 50 to 60).
* ***Proposed Edit:*** Define the effect scale as d_z. Make the pilot report intervals and usability findings and remove "Stop. Do not build further" from a pilot point estimate; use a CI-based futility rule (stop for futility only if the upper 95% bound of B minus A is below 0.4). Re-size Phase L for 0.4 (n about 54, a multiple of six). Write the six sequences explicitly; state that topic and order are not separable at n = 12. Separate delayed tests by topic or day; state rater blinding limits.

#### R13. Plan limits contradict the flagship template [`egm-design`, `egm-structural`, `egm-comprehension`, `egm-codebase-details`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** 4 layers by 6 nodes gives up to 108 edges against a 48-edge cap; "4 newly revealed elements" is undefined and would warn on a normal forward-pass step; relu kink; `circle_parts_v1` bounds missing.
* ***Proposed Edit:*** Re-derive limits from the real presets (state them in the design); define "element" as a visual group (node, layer, or edge bundle); state template-generated elements count; add a kink rule for relu presets (preset values avoid |z| below 1e-3); write `circle_parts_v1` parameters and bounds; list every validator rule with its reason code (item 3).

#### R14. "Fixed template" is not fixed; B-versus-templates is circular with E2 [`egm-zoom-out`, `egm-structural`, `egm-design`, `egm-comprehension`] - Major
* ***AI Suggestion:*** PROPOSE FIX, with a partial CONTEST of the "layer is a coordinate" point.
* ***Justification:*** `process_flow_v1` carries model-supplied nodes and edges, which is the flexible graph kind; so the plan builds the graph validator and layout in the first slice regardless of E2. **Contested sub-point (Disagreement D5):** `layer` is an integer 0 to 7 rank that the layout code maps to a column; the plan has no `x`, `y`, `width`, `height` or `points`; SEC-2 and SEC-9 forbid those. The wording "no plan field supplies a coordinate" should still say "layout hints (`layer`) are ranks, not positions."
* ***Proposed Edit:*** Say plainly that the first slice builds one graph renderer and one calculator template; rename the axes (calculator parameters from presets or from a model; graph supplied by an author or by a model); rework the E2 prompt matrix; state that deferring the flexible kind rests on build cost; clarify `layer` in SEC-2.

#### R15. Route budget probably does not count the lazy chunk; static and lazy split undecided [`egm-design`, `egm-comprehension`, `egm-structural`, `egm-zoom-out`, `egm-implementation-readiness`, `egm-codebase-details`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** `route_budgets.mjs` sums only script chunks in the server HTML; no reviewer built the app, so "probably not counted" is inference.
* ***Proposed Edit:*** Resolve the `[U]` as "probably not counted; confirm with one build". Define the split: the mount stub, the preference hook and the dynamic import wrapper are static; the validator, calculators, layout, text and component are lazy. Name an instrument for the lazy chunk's gzip size and first-open latency; remove the "2 KB delta" claim (the script rounds to whole KB); state that raising a budget is an owner decision.

#### R16. Fallbacks promise text the architecture cannot produce [`egm-structural`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** The text version is built in the lazy chunk, so a chunk failure or an invalid record cannot show it.
* ***Proposed Edit:*** CUJ 4 and 5, F1 to F7: separate "invalid or stale record" (lesson text only) from "valid plan, render failed" (lesson text and a short note; no figure text). Decide where the text generator lives and count it against the budget if it is in the main bundle (design: lazy).

#### R17. Existing tests, contract sources and test infrastructure missing from the file list [`egm-implementation-readiness`, `egm-codebase-details`, `egm-comprehension`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** Verified by me: `tests/services/config/test_runtime_settings.py:73-82` asserts the exact `lesson_experience` dict, so adding a key breaks it. The other items (openapi regeneration source, Playwright project pickup, `turn_fixture` scripts, locale files, svg-theme import, pytest scope, CI lint step, omitted spec files) are reviewers' code readings.
* ***Proposed Edit:*** Add each file with its edit; delete item 15 or state how `web/contracts/schema/openapi.json` is refreshed (the hand-mapped flags in `session-api.ts` make the generated type unnecessary); widen the pytest scope; name the locale files and key strings; add the `.dt-svg-root` wrapper and CSS import; add the CI lint step; add the omitted spec files. Under O13 option A, most backend items drop.

#### R18. E0 delivery vehicle and seeding mechanism not feasible as specified [`egm-zoom-out`, `egm-codebase-details`, `egm-comprehension`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** The fixture server is opt-in, loopback-only and registers one recursion script; the study harness's preference setting, event capture and test administration are unspecified; seeding must compute unit ids from stored text.
* ***Proposed Edit:*** Pick one seeding path (O5 fallback (b)); name the harness hosting mechanism or mark it an open dependency of G3 in the protocol; state that E0 is not runnable at the end of the first slice and that the e2e fixture stack runs a Next dev server, which affects the timing claim in E5.

#### R19. Test plan is categories, not cases [`egm-codebase-details`, `egm-implementation-readiness`, `egm-comprehension`, `egm-zoom-out`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Proposed Edit:*** Add a table: test id, input, expected reason code or value, file; name the generator that carries Python-computed expected values to TypeScript fixtures; extend E3's 12 corruptions to cover `source_revision` or hash mismatch, message identity mismatch, control and bidirectional characters, `__proto__` keys, URLs and coordinate fields; map items to E3, E4, E5 cases; add tests for `LessonUnits` mount, `session-api.ts` and the capabilities response; remove item 25 ("no change") from the file list.

#### R20. `complete` display mode (Arm B) unspecified [`egm-codebase-details`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Proposed Edit:*** Item 11: one paragraph: in `complete` mode all steps' elements are visible, no stepper, captions listed, step highlight off, element selection and text version available, Ask follows O14; add tests.

#### R21. Core design values missing; two validators need an exact algorithm [`egm-implementation-readiness`, `egm-design`, `egm-structural`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** Presets, the loss definition (1/n mean versus 1/2 sum), activation derivatives, placeholders, id kinds, layout algorithm, digit rule, charset and phrase frames are absent. A shared wrong loss definition would pass both the Python reference and the finite-difference check.
* ***Proposed Edit:*** Add an appendix "fig1 vocabulary" with exact definitions: loss = 1/2 sum of squared errors; derivatives per activation; the preset table (ids, sizes, weights, inputs, targets); the placeholder catalogue; element-id kinds; layout algorithm; digit rule as a regular expression; charset as explicit Unicode categories with the same code-point rules in both languages; step phrase frames.

#### R22. Owner decisions silently resolved in the body; gates and prerequisites inconsistent [`egm-structural`, `egm-comprehension`, `egm-zoom-out`, `egm-design`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** `owner_decisions.md:8` says contested architecture goes to the owner; the file then lists storage, protocol reuse and target kind as "settled". CUJ 1 assumes `stepwise` while O4's fallback is `complete`. The Open Questions list omits O1, O4, O5, O8 to O11. G1 prerequisites omit O4, O5, O9; E3 fixtures and E0 need O11; E3 needs a new test file.
* ***Proposed Edit:*** Turn storage (O16) and registry reuse (O13) into gates; keep R2-a and `complete` labelled as fallbacks only; list every open O-id in "Open Questions"; add one table of prerequisites per gate; reconcile line 4 and line 282.

#### R23. No "Risks & Mitigations" section [`egm-structural`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** `resources/document_standards/feature-spec-standard.md` lists "Risks & Mitigations" under requirements and a "Risks & Limits" rule; the NFR block summarizes and points elsewhere. (Reviewer D read the NFR summary as sufficient: Disagreement D11.)
* ***Proposed Edit:*** Add a short section with 6 to 8 risks (no learning effect; authored best case; lazy-chunk failure; stale record; audio-only gap; unreleased Explainer base; Ask-path rework; label text entering a tutor prompt), each with its mitigation and link.

#### R24. Project vocabulary and labels undefined in the body [`egm-comprehension`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** A fresh reader met "Little Aven", "Selection Tutor", "Quiet", "coordinator", "receipt rule", "`lu1`", "I8" without definition, and E0 to E5, G1 to G4, O1 to O12 and S01 to S26 as hooks. A comprehension gap is not contestable.
* ***Proposed Edit:*** Add a glossary table; one sentence per experiment; one sentence that O-numbers live in `owner_decisions.md`; move evidence labels from prose into tables.

#### R25. Interruption and replay gaps [`egm-design`, `egm-structural`, `egm-zoom-out`, `egm-comprehension`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** Reviewers agree the pointer rule is sound by construction. Gaps: the return target can be another unit; the clip narrates the whole unit while the figure sits at step 1 and E0 has no audio; two tabs diverge; the busy-thread is `[U]` though the code drops the send with an error string (`SelectionLearningLayer.tsx:176-187`); reload leaves pointer and audio position inconsistent.
* ***Proposed Edit:*** Walkthrough: replace the busy-thread `[U]` with the observed behaviour; state two tabs and reload as accepted limits; add a test for pointer state not living in an ordinal-keyed child; add the audio-return and clip-versus-figure mismatch to the E0 log analysis and to the deferred audio session; state that Walkthrough B step 3 holds only if the Ask handler calls `begin()` (O14).

#### R26. Several security, accessibility and cost IDs are not enforced [`egm-design`, `egm-structural`, `egm-comprehension`, `egm-zoom-out`, `egm-implementation-readiness`, `egm-codebase-details`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** SEC-10 and SEC-11 rely on a grep test and a lint rule marked `[U]`; SEC-14 to SEC-16, A11Y-5, A11Y-6, A11Y-8, A11Y-10 and the cost rows are manual, unplanned or apply only when a producer exists.
* ***Proposed Edit:*** Add an "Enforcement class" column to the acceptance spec: automated test, manual review, or "not enforced until a producer exists". Replace the grep test with a typed render model in which plan strings reach only React text children, plus a type test. List the CI step for `--max-warnings 0`. Keep the audio-only gap visible in the design's NFRs and risks.

#### R27. SEC-8 "byte limit before JSON parse on read" cannot hold [`egm-structural`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** The server already parses `metadata_json` (`sqlite_store.py:2810`) and the browser's `response.json()` parses before any validator runs.
* ***Proposed Edit:*** SEC-8: size is enforced at write and at the store boundary; the read path bounds only render cost.

#### R28. Traceability rows marked resolved cite text that does not resolve them [`egm-structural`, `egm-zoom-out`] - Major
* ***AI Suggestion:*** PROPOSE FIX.
* ***Justification:*** S19 relies on a busy-thread `[U]` the code answers; S20 and S24 ask reviewers to verify; S25's soft limit conflicts with R13; S07's "can write only the key" has no write path in S1 (R01); S05 and S21 depend on `[U]`s the code answers (R06, R15).
* ***Proposed Edit:*** Reopen rows S05, S07, S12, S19, S20, S21, S24, S25; mark S20 and S24 "awaiting review"; recompute the status counts.

### Nits

| ID | Finding | Category | Justification | Proposed edit |
| --- | --- | --- | --- | --- |
| R29 | Title and alt-text limits written in the wrong order (line 172); truncate versus reject; 16 KiB scope | PROPOSE FIX | All six reviewers confirmed `tool.py:124-128` truncates `title[:160]` and `alt_text[:2000]`; my row is reversed | Reorder; state reject-not-truncate; align the 16 KiB scope (per item including envelope) across design, ADR-3 and SEC-8 |
| R30 | Alternative B's objection overstated; a discard policy exists elsewhere | PROPOSE FIX | Verified: `tool_round_output_policy` exists in `visualizers/loop_capability.py:109`, `partner_group/capability.py:122`, `course_study/capability.py:422` | State the precedent and that this objection is cheap to remove; keep unit-id, token-competition and usage objections |
| R31 | "No duration or time events exist" is imprecise | PROPOSE FIX | `SpeechAudio` carries `currentTime` and `duration` (`speech-playback.ts:2-6`); the wrapper does not surface them | Reword to "the wrapper does not surface them" in Alternative H, ADR-5 and R2-c |
| R32 | Wrong or stale labels | PROPOSE FIX | `[V]` on "two copy points" is wrong; unit id is `{ordinal}-{hash[:8]}`, not "content hash"; several `[U]` are answerable from code; several `[V*]` were confirmed by reviewers | Correct per R04, R06, R15, R25; upgrade confirmed `[V*]` to `[V]` only for lines I or a reviewer re-read |
| R33 | Deviations from the EGM template headings | PROPOSE FIX | Cheap to align | "Critical User Journeys (CUJs)"; "CUJ 1:"; H3 for Additional Resources and Future Improvements with separators; status line to one of Draft, Proposed, In Review, Approved |
| R34 | Plan-text gaps (docstring text, sentence language, private-memory notes, `sessionStorage` key) | PROPOSE FIX | Valid | Give the corrected docstring text; state that step sentences and the question builder are English-fixed or `t()` keys (choose); replace "per memory" with repository facts (`.venv/Scripts/python.exe`; suite flakiness recorded in I8 notes); name the key format and owner file |
| R35 | Cross-reference slips | PROPOSE FIX | Protocol cites "section 3" of the acceptance spec for accessibility; it is section 2 | Fix references; drop fields and codes with no first-slice consumer or mark "for the live planner" (`store_unsupported`, `timeout`, `provider_error`, prompt version, model binding) |
| R36 | Runtime verifier is tautological; detail leaks into the architecture section; observability scope | PROPOSE FIX for the verifier; **DECLINE** for detail placement | Numbers come from code and text from the same data, so a runtime finite-difference check re-tests reviewed code; E3 is the right place. Detail placement is a style preference; reviewers split | Remove `verify_failed` numeric and `calc_failed` from the runtime path; keep structural id and reference checks and the text-numbers agreement; keep E3's finite-difference test; do not move the detail |
| R37 | Binding fields redundant | PROPOSE FIX | `unit_id` embeds the ordinal and 8 hex of the hash; message content is immutable after insert; the row already identifies session and message | Bind on `(unit_id, unit_hash)` within the row; drop `source_revision`, `session_id`, `message_id`; keep `provenance` minimal (`producer`, `vocab_version`, `created_at`); add model fields only when a producer exists |
| R38 | GeoGebra and Mermaid under-used in the circle and photosynthesis arms | PROPOSE FIX | GeoGebra loads from a CDN and its license is non-commercial only (`excalidraw_and_alternatives.md`, `[U]` for this deployment); the design did not say why | One sentence in the protocol explaining why the circle stimulus is an SVG template and not GeoGebra, and that photosynthesis arm A uses Mermaid only if the authored lesson does (O15) |

## Disagreements between reviewers (author's position)

The consolidated report records thirteen disagreements (D1 to D13). I keep both sides and give my position only where I have evidence.

| ID | Topic | Author's position |
| --- | --- | --- |
| D1, D2 | Blocker or Major for R01 and R02 | Treat both as Blockers. The zero-decision standard fails when the writer or the Ask path is undefined |
| D3 | R03 Python signature found by one reviewer | Accepted on my own reading of `units.py`; the web half contested with `lesson-units.ts:126` |
| D4 | Copy points and the quiz follow-up surface | Decided in R04: no copy in `QuizFollowupContext.tsx`, but the files are listed |
| D5 | Is `layer` a coordinate | Contested in R14 with evidence; wording clarified |
| D6 | Can six sequences balance topic and order | Not resolved by reviewers; R12 requires the sequences to be written out and says they cannot separate topic from order at n = 12 |
| D7 | Walkthrough B on Ask | Depends on O14 |
| D8 | Baseline "stable" | Convenient and reproducible, not strong; R09 wording |
| D9 | Registry reuse acceptable | No reviewer argued for it; owner gate O13 |
| D10 | Gates consistent | Mixed; R22 fixes prerequisites |
| D11 | Risks section needed | R23: the standard names it, so I add it |
| D12 | Pilot disclaimer adequate | R12: keep the disclaimer; remove the stop rule from a pilot point estimate |
| D13 | `source_revision` | Dropped (R37) |

## What happens next (EGM resolve gate)

Reply with one of:

* **"auto accept"**: apply every PROPOSE FIX above to the design, ADR, protocol, acceptance spec, walkthrough, traceability and owner-decisions files, taking the fallback defaults for O5, O13, O14, O15 and O16 (client-only first slice; Ask deferred; Arm A with the text version; `metadata_json` storage; test-support seeding helper). Contested sub-points are noted, not applied.
* **"interactive breakdown"**: walk the findings one at a time.
* **Comment on this file**, or give custom instructions, including a different choice for any owner gate.
* **"continue" or "no changes"**: leave the design as drafted, with the review attached.

Nothing is edited until you choose.
