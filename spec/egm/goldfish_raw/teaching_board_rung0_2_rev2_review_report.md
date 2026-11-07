# Goldfish Review Report

**Target:** `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md` (lines 1-555; FeatureRange 1-363, DetailedRange 364-555; revision 2, re-review)

This report consolidates six fresh, independent Goldfish reviewers. The raw reports are saved verbatim in `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\goldfish_raw\teaching_board_rung0_2_rev2\<reviewer>.md`. This report does not approve the design. A design is not approved because six reviewers finished, and eleven of the design's own claims that reviewers re-checked did not fully hold (see "Claims re-checked in code").

Run notes: the first launch of all six reviewers failed on a rate limit (HTTP 429) and left no output. All six were relaunched once as fresh native subagents; all six then returned a full report. No reviewer is `not run`. No design file was edited. One check was done by the synthesizer, not by a reviewer: a file-existence lookup for `scripts/export_frontend_contracts.py` (see Disagreement D4).

## Reviewer Status

| Reviewer | Range | Standard | Task id | Status |
| --- | --- | --- | --- | --- |
| `egm-zoom-out` | 1-555 | zoom-out-standard.md | afe5ab737bef3f145 | completed (retry 1 after rate-limit failure) |
| `egm-comprehension` | 1-363 and 364-555 | none (paraphrase included) | abc704a4db1354ded | completed (retry 1) |
| `egm-design` | 1-363 | feature-spec-standard.md | a71b6362f94d36cf3 | completed (retry 1) |
| `egm-structural` | 1-363 | feature-spec-standard.md | a80a75e65d0da322b | completed (retry 1) |
| `egm-implementation-readiness` | 364-555 | implementation-readiness-standard.md | a08bd81821470c730 | completed (retry 1) |
| `egm-codebase-details` | 364-555 | implementation-readiness-standard.md | aaa7ab5f18187de0c | completed (retry 1) |

Short names used below: ZO = zoom-out, CO = comprehension, DE = design, ST = structural, IR = implementation-readiness, CD = codebase-details. The reviewers numbered their own findings F1, F2, ...; "ZO F4" means zoom-out's F4. Every reviewer began with a read receipt; they are in the raw files. No reviewer read the v1 folder except as stated there; ZO, CO, DE, ST, IR and CD each read the earlier report only after forming findings (CO read R01-R03 only, ST R01-R03 and R28, IR R01-R03/R13/R17-R21, CD R01-R04, DE R01-R36, ZO R01-R03 plus six headers).

## Finding counts by severity

| Severity | Count |
| --- | --- |
| Blocker | 1 (raised as Blocker by one reviewer only; five others rate the same gap Major, see D1) |
| Major | 31 |
| Nit | 10 |
| Total | 42 deduplicated findings (RR01-RR42) |

No reviewer reported a silent deferral of Ask, a dropped `lesson_experience.figures` flag, or any Claim 3 / Excalidraw smuggling. Those three owner-override checks passed in every report, with the caveats listed in RR05, RR07, RR08.

## Prioritized Findings (Blockers -> Major -> Nits)

Evidence tags: **V** verified in code by the named reviewer; **I** inferred or design text only; **A** arithmetic on the design's own numbers.

### Blocker

### RR01. Appendix A does not determine the `mlp_backprop_v1` drawing, so the "zero-decision" rule fails - Severity: Blocker (IR) / Major (ZO, CO, ST, CD, DE); see D1
* **Raised by:** IR F1 (Blocker, "for S1.3 and S1.4 only"), CD F7, CO F1+F2, ST F1, ZO F2, DE F4.
* **Scope:** lines 232-241, 372-416 (Appendix A), SEC-4, A11Y-2, E5-1.
* **Discrepancy:** The `mlp_backprop_v1` plan holds only `preset`. Nothing lists the element `<local>` ids in `fig:<id>:<kind>:<local>`, node labels (x1, h1, o1?), or edge and value element ids. The index base (0 or 1) of `w1_{j}_{i}`, `x_i`, `zh_j` is unstated. No table maps a canonical step (for example `network`, `forward_hidden`) to the groups it reveals or highlights. Nothing places `zh/ah/zo/ao`, `do/dh`, target `t_k` or loss `L`, and the group list has no loss element or `x_i` value group (ST F1 notes `x_i` comes from step `inputs` but no group carries it). The label rule `^\p{L}{1,3}[0-9]{0,2}$` (no spaces) conflicts with CUJ 3 and the walkthrough selecting "output node" (ST F1, DE F4, CO F1). The text version is "one key per canonical step", but a step must list a variable number of values (1-3 hidden nodes, up to 9 weights); how the list, order and joiner are built is unspecified (CD F7). Which of caption or generated sentence is announced (A11Y-3) is unstated (CD F7). A11Y-5's glyph marker is unspecified (IR F1). Circle chord side and 30-degree direction are unstated (CO F5, CD F7).
* **Rationale & Recommendation:** SEC-9 layout snapshots, T-U and E5-1 ("exactly its highlight ids") cannot be written without the engineer inventing the render model. Add a per-template element table (id, label source, display name, group, step revealed, value drawn on it), fix the index base, state whether `reveal`/`highlight` hold group ids or element ids, and define one code-generated display name per element for the element list, live region and Ask text. Evidence: I (design text) for all six; DE's display-name point also I.

### Major

### RR02. The pinned layout draws two value labels at the same point in three of four presets, and the layout formulas are ambiguous - Severity: Major
* **Raised by:** ZO F1, IR F2, CD F8, CO F5, ST F1 (layout part).
* **Scope:** lines 392-395, 411-414 (Appendix A layout), SEC-9.
* **Discrepancy:** Weight and gradient labels sit at edge midpoints in a 40-unit gap between 120-wide boxes. With equal row formulas the crossing edges share a midpoint: `p221_sigmoid` and `p221_relu` both have y = 75 for x1-h2 and x2-h1; `p231_tanh` has duplicate midpoints at y = 92.5 and 127.5 (IR, CD, ZO each computed this independently from the stated formulas). Only `p111_sigmoid` is clean. At the `update` step `w`, `gw`, `nw` share one midpoint. A "-0.600" label needs about 36 units. Also unstated: whether `x`/`y` is a box centre or top-left; what `rank_count` means for sparse ranks; vertical order of mlp rows ("node appearance"); that a 24-character label at 14 px exceeds a 120-unit box (CD F8, no wrap or fit rule); that straight edges skipping ranks cross intermediate boxes.
* **Rationale & Recommendation:** Appendix A claims to fix layout yet needs a design choice. Specify a label offset or position fraction per edge, a stacking rule, a text-fit rule, define `y` and `rank_count`, and add a snapshot test per preset asserting no two label boxes overlap. Evidence: A (arithmetic on the design's own formulas) by ZO, IR, CD; not rendered by any reviewer.

### RR03. The text charset rule rejects the placeholder syntax; the digit rule has holes and contradicts ADR-4 - Severity: Major
* **Raised by:** CO F4, ST F1, IR F4+F5, CD F6+F14, ZO F2.
* **Scope:** lines 374-376, 413, 416, ADR-4 line 113, SEC-3/SEC-4.
* **Discrepancy:** Allowed characters exclude `{`, `}` and `_`, but placeholders are `{value:w1_1_2}`. Only the digit rule says "after removing placeholders"; the order (extract placeholders, charset, digit rule) is unstated for the charset check, so a literal reading fails every caption with a placeholder. The digit rule bans only `Nd`; `No`/`Nl` characters (①, ½, Ⅷ, superscripts) and numbers in words pass (IR F5, CD F6). `title` and `alt_text` are not covered at all, yet `alt_text` is the accessible description (IR F5). The design says the digit rule applies to "calculator templates only" and exempts `process_flow_v1`; ADR-4 line 113 says labels and captions in both `process_flow_v1` and `circle_parts_v1` may carry digits, while `circle_parts_v1` has a calculator (CO F4, IR F5, CD F14). `%`, `+`, `=`, `×` are rejected, which blocks captions such as "6CO2 + 6H2O" and is not stated as an expressiveness limit (CO F4, ZO F2). The "scheme pattern" scan in SEC-2 is undefined and `:` `/` are allowed (DE F12).
* **Recommendation:** State the order of checks, extend the digit rule to `No`/`Nl`, decide coverage of title, alt_text and circle captions, make ADR-4 and the design agree, and add one fixture per resolution. Evidence: I (design text); CD F6 additionally read the rule against Unicode categories.

### RR04. The "soft limit" of 1-4 reveal groups per step contradicts rejection, is undefined for `process_flow_v1`, and the `network` step already exceeds it - Severity: Major
* **Raised by:** CO F3, ST F1, IR F3, ZO F2, CD F6.
* **Scope:** lines 373, 399, 404-405; traceability S25, R13.
* **Discrepancy:** The same bullet says "soft limit" and "over-limit values are rejected". No reason code or fixture exists for a soft limit. ST counts five groups in step `network` (inputs, hidden_nodes, output_nodes, edges_l1, edges_l2). For `process_flow_v1`, `reveal` holds node and edge ids; 12 nodes plus 24 edges cannot be revealed in 8 steps of at most 4 ids (IR F3). No rule says each element is revealed exactly once, whether twice is allowed, or which unit kinds may carry a figure (IR F3). The `circle_parts_v1` step `chord` rule when the plan has no `chord` is unstated (ZO F2, CO F2).
* **Recommendation:** State a partition rule, the exact action on exceeding the limit, and the fixture. The traceability rows S25 and R13 ("soft limit now defined on reveal groups") are not resolved by their cited text (CO, ST). Evidence: I.

### RR05. The "Ask contract both mechanisms must meet" is shaped like O14 Option 1 and is incomplete - Severity: Major (owner-override relevant)
* **Raised by:** DE F1, CO F8, ST F5, ZO F3, IR F15, CD F12. See D2 for the split on whether this is a "silent pick".
* **Scope:** lines 143, 173, 260, ADR-6 lines 181-199, walkthrough rules 5-6, owner_decisions O14.
* **Discrepancy:** Contract item 2 (learner types in a field inside the figure), item 3 (anchor in whitelisted `selection_tutor_context` fields) and item 4 (`begin()` interrupt) are met naturally by Option 1; a main-composer prefill (Option 2) carries no `selection_tutor_context` and no `begin()`, and makes the learner edit twice (CO, DE, ST, IR, CD). ADR line 197 itself says the learner may delete the figure identity (CO). CUJ 3 "an ordinary Selection Tutor question is created by the Ask contract" fixes the Selection Tutor path (ST). Contract gaps, verified in `SelectionLearningLayer.tsx` by DE, ST, CD: `begin()` returns an activation that must be driven with `ready(context)`, `failed()`, `ownsView()`, `dismiss`; a caller that only calls `begin()` may leave the coordinator in `preparing` (DE, inferred); `controller.sendMessage` can return `false` (a third failure state, ST); the streaming drop applies only when no input-retention handler exists, so "disabled while streaming" over-blocks (DE F12, ST); the server clips `selected_text` at 4000 characters (ZO, ST, `_turn_runtime_shared.py:308`) and the client at 12,000, and the contract says "the unit's own text" without a bound; every figure question in a unit shares one thread (`selectionTutorKey`) and the cost (Ask disabled for all elements while one answer streams) is not stated (ST, ZO); `<unit label>` in the question builder is undefined (CD).
* **Recommendation:** Split the contract into mechanism-neutral requirements and option-specific text; write the activation lifecycle as numbered items; bound `selected_text`; state the thread-sharing cost. Evidence: V (DE, ST, CD, ZO re-read the code), consequences I.

### RR06. The Option 1 file list for Ask is incomplete - Severity: Major
* **Raised by:** CO F9, CD F12, DE F1.
* **Scope:** items 28-29, lines 514-517, ADR-6.
* **Discrepancy:** `prepareSelectionTutorTab` lives on the `SessionViewerPanel` handle (`SessionViewerPanel.tsx:834-866`, lazy wrapper `LazySessionViewerPanel.tsx`) reached via `viewerPanelRef` in `ChatWorkspace`, which `LessonUnits` does not have. Neither file nor the ref threading is listed. `controller.sendMessage` comes from `useQuizFollowupController`. How the figure learns that the anchor's thread is streaming is not in the file list or props. `InteractiveLessonControls.tsx:29-74` already sends a learner-typed question through this path with a captured selection object (not a DOM `Range`); the ADR evidence "needs a Range" does not mention this second consumer, which could shrink the new builder (CO). CD notes `buildSelectionTutorConfig` already takes a Range-free context (IR F15 also).
* **Recommendation:** List the missing files and the ref threading; add the call chain R02 asked for. Evidence: V (CO, CD).

### RR07. Ask-control state during S1.4-S1.6, the S1.5/S1.6 independence statement, and the Auto-class A11Y rows - Severity: Major (owner-override relevant)
* **Raised by:** ST F4, CO F10, ZO F3, IR F15, CD F12.
* **Scope:** lines 120, 366, 447-449, 499-501; ADR-6 line 199; A11Y-2, A11Y-9; protocol E5; line 549.
* **Discrepancy:** S1.4 builds an Ask button "wired in S1.7"; item 21 adds "the Ask callback after O14" to `LessonUnits` in S1.5. No text says whether the control is hidden or disabled when no handler exists; a visible inert button would ship under the flag. ADR-6 line 199 says S1.1-S1.5 do not depend on O14; the design, protocol G1 and owner_decisions say S1.1-S1.6. A11Y-2 and A11Y-9 list Ask as "Auto" but cannot run before O14 (they should carry a "Later" class like SEC-14). Line 549 says E5-1 and E5-2 require O14; protocol line 176 says E5-1 has no O14 dependency (CD). The `ask_clicked` event has no emitter before S1.7 (CD). The Ask question builder is placed in S1.3 (CD, item 17).
* **Recommendation:** State "Ask renders only when an `onAsk` handler is supplied; none until S1.7"; fix ADR-6 to S1.6; reclass the Ask parts of A11Y-2 and A11Y-9 as Later; fix line 549. No reviewer found a true code dependency of S1.1-S1.6 on O14. Evidence: I.

### RR08. The gates let E0 and Claim 2 proceed with no Ask built; the design's G3 row omits the protocol's prerequisites - Severity: Major (owner-override relevant)
* **Raised by:** DE F2, ZO F3, CO F10.
* **Scope:** lines 109, 120, 122-123; protocol E5 and G3; owner_decisions O14 fallback.
* **Discrepancy:** E5 passes on "E5-1 and (when built) E5-2"; protocol G3 requires E3, E4, E5 only; the O14 fallback ("Neither") lets E0 run I1 only. Claim 2 can therefore be concluded with element-question Ask never built, which is a de facto deferral by omission against the owner override. The design's G3 row also omits "E3, E4, E5 passed; accessibility audit zero P0" (DE). CO adds that arms B and C are defined "Ask per O14" but G3 prerequisites list no O14.
* **Recommendation:** Make S1.7 or an explicit recorded owner waiver a prerequisite of G3 and of any Claim 2 conclusion; align the design G3 row with the protocol. Evidence: I (design text and protocol).

### RR09. Selection exclusion for figure text has no named mechanism or file, and the figure sits inside the unit host - Severity: Major
* **Raised by:** ZO F4, DE F3, ST F3, IR F9, CD F10.
* **Scope:** line 246, items 21 and 23, `ChatWorkspace.tsx`, `selection-tutor.ts`.
* **Discrepancy:** The popover is built in `ChatWorkspace.handleMessagesSelection` (`ChatWorkspace.tsx:1788-1858`) and accepts any selection inside `[data-chat-message-id]`. `verifiedSelectionUnit` (`selection-tutor.ts:22-31`) resolves the unit through `closest("[data-unit-id]")`; the figure is mounted inside that host (`LessonUnits.tsx:184-206`), so a selection inside figure text or spanning unit text and caption yields a unit anchor with `selected_text` that is not in the stored message, and the server rejects it ("Selected text was not found", `_turn_runtime_shared.py:1307-1366`). No `data-` guard or `user-select` rule exists in `web/` (ST). `user-select: none` would also block copying the text version (DE). The plan assigns exclusion to `LessonUnits.tsx` only; the deciding code is in `ChatWorkspace.tsx`, listed only for prop threading, and item 23 cites `:1853`, which is the selection code, not a prop site (ST, IR, CD).
* **Recommendation:** Pick one mechanism: mount the figure as a sibling outside the `[data-unit-id]` element, or add a `data-` guard in `handleMessagesSelection`/`verifiedSelectionUnit`; list the file; add a test (a drag spanning unit text and figure). Also drop the "figure keyboard events stop propagation" rule: the unit host already ignores events whose target is not the host (`LessonUnits.tsx:156`), as ZO, ST, DE, IR, CD all verified. Evidence: V by all five.

### RR10. Inert and failed-render fallbacks are described inconsistently across the design, acceptance spec and walkthrough; units-unavailable has no reason code - Severity: Major
* **Raised by:** ZO F7, CO F13, ST F6.
* **Scope:** CUJ 4 (line 149), CUJ 5 (line 155), mount rules (line 246), acceptance F1/F5, walkthrough lines 78 and 98.
* **Discrepancy:** CUJ 4 and F1: lesson text only, no figure text. Mount rules: `WholeMessage` fallback, no figure and no note. Walkthrough section 6: "Text and a short note; no stepper; no Ask". Walkthrough line 78: "Text version is also shown on the inert fallback when the unit text allows". CUJ 5: a short note after a render failure. The text generator is in the lazy chunk, so an inert record has no figure view to show a text version (ST). When `validateLessonUnits` rejects, `LessonUnits` renders `WholeMessage` silently (`LessonUnits.tsx:101-105`), so no `figure_inert` event or reason code can be emitted and the E0 log cannot tell this from "no record" (ST, verified). Traceability R16 is marked applied but its cited text contradicts itself.
* **Recommendation:** Pick one behaviour per case, propagate to all four places, add a unit-level reason or state the case is intentionally unlogged. Evidence: I for the contradiction; V for the `WholeMessage` path (ST).

### RR11. The seeding helper contract is incomplete (R01 residue) - Severity: Major
* **Raised by:** ZO F5, ST F2, IR F10, CD F4, DE F7 (per-participant isolation), CO (residual note).
* **Scope:** items 9, 10; lines 472-475; risk 10; mount rules.
* **Discrepancy:** The helper is "given a session id, a user turn text, assistant text and plan items". Unstated: who creates the session (`add_message` raises on a missing session, `sqlite_store.py:2326-2327`); that the session needs `preferences.lesson_mode = true` or no unit renders (`ChatStateAdapter.tsx:2792`, `ChatWorkspace.tsx:418`); the parent chain; `turn_status: "completed"` and the optional `lesson` stretch marker the production path adds via `lesson_units_for_insert` and `lesson_marker_for_insert` (`explorations.py:44-97`, `executor.py:1178-1204`); which user database is written; where seeding runs ("at start" in `explainer-server.py:install(app)` is before the event loop; `seed_home` seeds settings only); an equivalent of `require_safe_environment()` for a metadata-writing module under `deeptutor/testing/` that ships in the package (IR F10). Risk 10 ("seeding does not diverge from production") overstates parity because the helper calls `lesson_units_metadata` directly and skips the live-flag gating (ST F2, IR F10).
* **Recommendation:** Add a numbered helper body with exact store calls, the guard, the lesson-mode preference, the status fields, and the env location; reword risk 10. Evidence: V (store, explorations, executor, turn_fixture, explainer-server re-read by ZO, ST, IR, CD, DE).

### RR12. The e2e launcher has no "project list" to extend, and the env override is placed in the wrong file - Severity: Major
* **Raised by:** IR F11, CD F4.
* **Scope:** items 10, 26, line 511; S1.6.
* **Discrepancy:** `e2e-fixture-stack.mjs:206` is a ternary (`explainer ? "explainer-journeys" : "lesson-journeys"`), not a list. `DEEPTUTOR_LESSON_*` env vars are built in `fixtureEnv` (`:84-99`), not in `explainer-server.py` (which only asserts `DEEPTUTOR_LESSON_INTERACTIVE == "0"`, `:80`). Adding `figure-journeys` needs a new CLI mode or a reuse decision, a choice between `explainer-server.py` (nonce, interactive 0) and the default backend (no seeding hook), and `DEEPTUTOR_LESSON_FIGURES` in `fixtureEnv`. In `--explainer` mode the project would be forced to `explainer-journeys` (CD).
* **Recommendation:** Specify the flag name, backend and env. The `playwright.config.ts:22-32` `testIgnore` edit is correct (IR). Evidence: V.

### RR13. Scripted interruption answers (I1, I2) have no mechanism in the fixture stack; per-participant isolation is not stated - Severity: Major
* **Raised by:** DE F7, ZO F5.
* **Scope:** protocol sections 3 and 8; line 350; `turn_fixture.py`.
* **Discrepancy:** `turn_fixture.py` selects a script by a `[[e2e:name]]` marker in the user text; typed Selection Tutor questions get the single default "This is the fixture reply about the selected passage." (`:58-79,118-129`). A learner's free question gets the generic default, so the resumption measure is taken after a meaningless reply. `turn_fixture.py` is not in the file list. Per-topic scripted answers need new `SCRIPTS` entries and a way to trigger them without a visible marker. E0 seeds once, and Little Aven threads persist per passage (`selectionTutorKey`), so a reused database leaks one participant's question into the next; a fresh `DEEPTUTOR_HOME` per participant is not stated.
* **Recommendation:** Add `turn_fixture.py` to the file list, add scripts keyed to the scripted question text, state a fresh home per participant, and state the seed route is not exposed beyond the fixture server. Evidence: V (DE, ZO read `turn_fixture.py`).

### RR14. Wrong file paths and edit sites in the web file list (R04 only partly applied) - Severity: Major
* **Raised by:** CO F14, IR F8, CD F1, ST F3 (anchor).
* **Scope:** items 21-24, lines 500-507, line 198.
* **Discrepancy:** `web/features/chat/ChatWorkspace.tsx` does not exist; the file is `web/features/chat/components/ChatWorkspace.tsx`. `web/components/chat/home/QuizFollowupTabBody.tsx` does not exist; it is `web/components/quiz/QuizFollowupTabBody.tsx:611-620`. `ChatWorkspace.tsx:1853` is the selection handler, not a prop thread; the real sites are `:387-393`, `:418`, `:2861`. `ChatMessageList.tsx` has a second prop layer at `:2074/2151/2513` not in the plan. The `LessonCapabilities` interface (`session-api.ts:9-24`) needs the new field and is not cited. Item 22's "settled-message path" names no reducer; the only `lessonUnits` writers are `RECONCILE_TURN` (`ChatStateAdapter.tsx:1370-1384`) and history hydration (`:2108-2110`) (CD, ST). Line 198 gives bare file names without directories (CO). `VisualizeConfigPanel.tsx` cited without directory (CD).
* **Recommendation:** Correct the paths and cite the sites above. Evidence: V (CO by grep; IR, CD by reading; ST for the anchor).

### RR15. "Enforced at the store boundary" contradicts "No change: the store"; SEC-8 "measured" is unsupported - Severity: Major
* **Raised by:** CO F12, DE F10, ST F7.1, IR F14, CD F15 (Nit).
* **Scope:** ADR-3 line 92, design line 478, SEC-8, traceability R27.
* **Discrepancy:** ADR-3 says limits are enforced "at write (helper) and at the store boundary"; the plan lists the store as unchanged and SEC-8 says helper plus render guard. `add_message` writes any metadata (`sqlite_store.py:2346-2364`) and `import_session` (`:2447-2510`) bypasses the helper. SEC-8 says a 5 MB item "costs no validation time (measured)", but the browser has only a parsed object and must re-serialise to check length (IR); nothing in the plan measures it. CD rates this part Nit (D8).
* **Recommendation:** Delete "and at the store boundary" or name the check; replace "measured" with the guard (array and string length checks before `JSON.stringify`). R27's row is not resolved by its cited text (DE, IR, CD). Evidence: V (store read by DE, IR, ST).

### RR16. Validator behaviour is underspecified where the two languages must agree; `unit_hash_mismatch` is unreachable for a changed text - Severity: Major
* **Raised by:** IR F4, CD F5, ST (R03 residual), DE F12, CO F15.
* **Scope:** lines 372-374, 418-437, 431, 539; SEC-7, acceptance F2, T-V21.
* **Discrepancy:** `unit_id = {ordinal}-{unit_hash(text)[:8]}` (`units.py:74-75`), so a unit whose normalised text changes gets a different id and a lookup by id returns `unit_not_found`, not `unit_hash_mismatch`; the latter is reachable only when the id matches and the stored 64-hex hash was edited (CD F5, verified). T-V21, SEC-7 and failure row F2 would fail as written. No precedence among codes exists for one violating record (for example `<script>` is both `forbidden_field` and `charset_invalid`; T-V22 hedges, IR F4). `validate_plan(plan)` has no signature, error shape (first or all) or TS inert-result type. "16 KiB" has no canonical serialisation: the store writes `json.dumps(..., ensure_ascii=False)` (`sqlite_store.py:54-58`) while the browser re-serialises, so a boundary fixture can pass in one language and fail in the other (IR). `created_at` "ISO date-time" has no pattern (IR). Python recomputes units from content; TypeScript calls `validateLessonUnits` on stored units (`lesson-units.ts:336-367`) and does not re-derive ids, so they can disagree on splitter drift (ST, DE, CD). Which text is hashed (raw stored text) is unstated (CD).
* **Recommendation:** Write the check order, a precedence list, one return type per validator, canonical size serialisation, a `created_at` pattern, and the exact code each fixture yields. Evidence: V (CD, IR, ST, DE on the code facts).

### RR17. The test plan is not executable as written: corruption cases, verifier, fixtures and Auto-ID coverage - Severity: Major
* **Raised by:** ZO F6, CO F6+F15, IR F6+F7, CD F13.
* **Scope:** lines 240, 418, 521-551, protocol 144; acceptance IDs; R36 (declined sub-point).
* **Discrepancy:** The plan holds parameters, not displayed values or step text (step sentences come from `t()` keys), so T-C01 "changed displayed value", T-C02 "swapped label", T-C07 "text equivalent disagreeing with the drawing" and T-C12 "missing step text" have no injection point unless an undefined render model exists (ZO, CO, IR). The runtime `verify_failed` check compares two outputs of one calculator and one formatter, which cannot fail; it is the self-check R36 was declined for (ZO, CO). T-V01-T-V20 are "one fixture per rule and reason code" but 17 codes exist and `flag_off`, `chunk_load_failed`, `render_error` are browser-only; `verify_failed` is TS-only, so "in both languages" is wrong for them (CO, IR, CD). No expected reason code per case. `tests/fixtures/lesson_figure_cases.json` has no schema, and `unit_id`/`unit_hash` need lesson text owned by gate O11 (IR F7); the model `tests/fixtures/lesson_units_cases.json` is not named. `tests/fixtures/lesson_figure_numbers.json` has no generation command or drift test (CD). T-P01 "label relationships" cannot be machine-checked, and "0.4" vs "0.400" needs a stated normalisation (IR, CO). T-N06 lacks calculator signature, seeds, presets, and relu skip policy. Acceptance IDs with no planned test (CD F13): SEC-5 helper refusal, SEC-8, SEC-9 layout snapshots, SEC-10/11/13 source-token tests, A11Y-1, A11Y-2, A11Y-3, A11Y-4, A11Y-9, timeline-identical-with-flag-on/off. E4/E5 cases are tagged "spec.tsx, e2e" without allocation; E4-8 needs a browser test (IR).
* **Recommendation:** Delete `verify_failed` and the three uninjectable cases, or define the intermediate render model; add an expected-code column; give the fixture schema; allocate each case to unit or e2e; add tests for the Auto IDs listed. Evidence: I (design text) with V for the fixture-stack facts.

### RR18. S1.1 flag-step defects: missing default, a false replacement docstring, an unlisted test, wrong refresh command, and an exit check that cannot detect schema drift - Severity: Major
* **Raised by:** CD F2+F3, IR F16+F17. See D4.
* **Scope:** items 1-3, 12-13, lines 443, 457-459, 483.
* **Discrepancy:** "Add `figures: bool` to `LessonExperienceFlags`" has no default; every sibling has `= False` and `SessionStoreCapabilities.lesson_experience` uses `default_factory=LessonExperienceFlags` (`sessions.py:47-54,63`), so no default would raise and mark the OpenAPI field required (CD, verified). The replacement docstring "Supported lesson features default on; explicit disable is respected" becomes false once `figures` defaults false; the block comment at `runtime_settings.py:41-43` has the same problem (CD). The web `LessonCapabilities` field must be optional (CD). `tests/services/session/test_explorations.py:28-38` asserts a seven-key all-False dict while code defaults all to True, so the test appears to already fail at HEAD and still fails with an eighth key; it is not listed and S1.1's exit check (`tests/services/config tests/api`) skips `tests/services/session` (IR F16, read not run). The design's `[U]` about `openapi.json` refresh is answerable: the exporter is `deeptutor/api/contracts/export.py` with `--check` and `--output-dir` (CD, IR). `npm run contracts:check` regenerates TypeScript from the committed `openapi.json` only and never compares against backend models, so S1.1's exit checks pass even if `openapi.json` is stale (CD). IR says `scripts/export_frontend_contracts.py` exists; CD says it does not; the synthesizer's lookup found none (D4).
* **Recommendation:** Give `figures` a default, fix the docstrings, list the test with a disposition, and add `python -m deeptutor.api.contracts.export --check` as an S1.1 exit check. Evidence: V (CD); IR's failing-test claim is inferred.

### RR19. The error boundary for a lazy-chunk load failure cannot sit inside the lazy module; the static stub has no file entry - Severity: Major
* **Raised by:** CD F9.
* **Scope:** item 20, line 499, CUJ 5, failure row F5, hard stop H3.
* **Discrepancy:** Item 20 puts the boundary in `FigureView.tsx` loaded with `next/dynamic({ssr:false})` "through a small static stub" that has no file. A chunk-load failure occurs in the wrapper outside the lazy module, so only a boundary in the stub catches it; otherwise the failure reaches `UnitsBoundary` and discards every unit (`LessonUnits.tsx:72-86,231-236`), contradicting CUJ 5. Next's behaviour on a rejected `dynamic()` import is inferred (CD).
* **Recommendation:** List the stub file, put the boundary and `chunk_load_failed` in it, and test it. Evidence: I for the Next behaviour; V for the `UnitsBoundary` path.

### RR20. The display control has no home when the preference is `off` - Severity: Major
* **Raised by:** CD F11.
* **Scope:** items 19-20, lines 496-499, line 252, ADR-8.
* **Discrepancy:** ADR-8 calls the preference a learner control; mode `off` means nothing figure-related, yet the "display options" control lives in `FigureView`, which is not mounted when `off`, so a learner who picks `off` cannot return. The localStorage key is not named (the E0 launcher must set it). Several figures share one preference but no shared-store pattern is named.
* **Recommendation:** Put the control in the static layer or settings, name the key, share state through the same store as the pointer. Evidence: I.

### RR21. Web component contracts are not specified - Severity: Major
* **Raised by:** IR F12.
* **Scope:** items 18-21.
* **Discrepancy:** Unstated: `FigureView` props; pointer-store API (singleton with subscribe, or context); preference hook return shape; how `grounded_exploration_anchors` reaches `LessonUnits`; "settled" for the mount rule (non-streaming, non-provisional, positive integer message id per `ChatMessageList.tsx:947-948`); how "unit visible" is detected for `ms_since_unit_visible`; how the below-360 px test works; how figure controls take part in the unit host's roving `tabIndex` and `group-focus-within`. DE F13 adds that a lazily inserted figure shifts layout after `onDisplayed` with no reserved height.
* **Recommendation:** Add a props table and a store interface. Evidence: I (with `LessonUnits.tsx` read).

### RR22. User-visible strings are not written, and the i18n audit cannot see dynamic keys - Severity: Major
* **Raised by:** IR F13, CD F7.
* **Scope:** items 17, 25, line 416.
* **Discrepancy:** Repository keys are English phrases (`web/locales/en/app.json:3093`). The plan names "one key per canonical step per template" plus controls and announcements but gives no English wording (step sentences, "Selected: output node, step 3", "Selection cleared", the "new" marker, the legend, the Ask frame). `i18n_audit.mjs:64-90` extracts only `t("literal")` keys, so keys built per step are invisible and missing translations go unreported. Whether the Ask question text is localised or fixed English is unstated.
* **Recommendation:** Add an appendix of keys with English text and require literal keys. Evidence: V (IR, CD read the audit and locale).

### RR23. The twelve sequences leave topic collinear with position, and carry-over is unbalanced - Severity: Major
* **Raised by:** DE F5, IR F21 (Nit by IR, outside its range), CO F16 (carry-over). See D3.
* **Scope:** protocol section 6, Phase L, lines 54-57.
* **Discrepancy:** Two six-permutation blocks with topic order T1T2T3 and T3T2T1 keep T2 always in position 2, so the Phase L term `score ~ arm + topic + order` is rank-deficient for topic and order (DE: reversal separates only T1 and T3). The six arm-by-topic patterns repeat unchanged in block 2. CO: the sequences balance topic, position and arm but not first-order carry-over, which the threats section cites. ZO and ST found no arithmetic error and describe topic and position as "partly confounded, as the protocol says".
* **Recommendation:** Use a topic-order Latin square and say what remains unseparated. Evidence: I (logic from the described sequence design; no reviewer re-ran an analysis; synthesizer did not re-read protocol section 6).

### RR24. The effect scale does not match the analysis model; stop and resumption rules over-reach - Severity: Major
* **Raised by:** CO F16, DE F5+F6, ZO F11, IR (Q7).
* **Scope:** protocol sections 1, 6, 9; lines 54-57, 67.
* **Discrepancy:** Sample sizes are arithmetic-correct for a plain paired t-test (see "Revision 2 specifics"), but arms are measured on different topics, so the paired difference includes topic-by-person variance and the true d_z is smaller for the same raw effect (CO, DE, ZO). The decision rule compares a CI bound to 0.4 d_z without saying what SD converts the mixed-model contrast to d_z (CO). Section 1 says advancing from Claim 1 to Claim 2 requires Claim 1's stop rule to pass, but Phase L estimates both at once with split alpha (CO, DE). Line 250 says resumption is "not a stop rule" while line 263 makes "C not worse than B on resumption by more than 0.2 d_z" a condition for "Claim 2 supported"; a 0.2 margin needs about 150 participants at SE about 0.13 with n = 60 (DE). The pilot futility rule at n = 12 (half-width about 0.65) needs a point estimate near -0.25 or lower (CO). Phase L's "upper bound below 0.4" needs a point estimate near 0.15 or lower, so a true effect of 0.2 stops the build about one time in three, a cost not stated (ZO). 4-6 items on a 0-2 scale have low reliability and time on task is not logged (DE).
* **Recommendation:** State the conversion to d_z or size by mixed model; drop resumption from "supported" or re-size it as a CI rule; reword section 1; log time on task. Evidence: A and I.

### RR25. The A-to-B contrast over-claims "the drawing"; the parity rule makes arm A a best-case numeric text; only three stimuli - Severity: Major
* **Raised by:** ZO F8, CO F17, DE F5, ST F8.
* **Scope:** protocol line 58 and section 3, lines 54, 232-234, 234, O15.
* **Discrepancy:** B adds per-step captions, a code-generated text version and an element list that arm A lacks; the text version is a structured worked example independent of the picture (ZO). O15 admits B minus A "still includes the representation change", but section 3 and Claim 1 wording attribute the effect to the figure. The parity rule puts every figure number (all of zh, ah, zo, ao, L, do, gw2, dh, gw1, nw1, nw2 at 3 decimals) into arm A's lesson text, making A number-dense and unlike a natural text lesson (ST F8, CO F17). One figure per topic means "figures help" is not estimable beyond "these three figures" (DE). Same author writes lesson, figure and transfer items (DE). T-P01's "label relationship" check is manual (ST, CO).
* **Recommendation:** Reword Claim 1 as "figure plus its step text", state "these three figures" in every conclusion, or add the owner's O15 option 2 or 3. Evidence: I.

### RR26. The cost of the study and alternative study designs are absent - Severity: Major
* **Raised by:** DE F9.
* **Scope:** line 142, protocol sections 6 and 8, owner_decisions O6.
* **Discrepancy:** The Cost NFR covers model cost only. Phase L (n = 60, three lessons, three delayed tests on separate days, two blind raters on 4-6 items per topic) implies about 180 lesson sessions, 180 delayed tests and over 1,000 rater item-scorings, unestimated. No alternative study design (think-aloud only, between-subject priced in the table but not rejected, expert review) is rejected with a reason. Alternative F (flexible graph as the only form) is partly a straw option because `process_flow_v1` already carries a model-supplied graph.
* **Recommendation:** Add participant-hours and rater-hours to O6 and one sentence per rejected study design. Evidence: I.

### RR27. The build order is not a ladder: about 35 files precede any learner evidence - Severity: Major
* **Raised by:** ZO F9, DE F8.
* **Scope:** lines 52-58, 120, 320, 450; protocol section 7; Alternatives I and J; R08.
* **Discrepancy:** G1 authorises S1.1-S1.6 (two validators plus a Python reference, TS calculators, layout, text, pointer store, preference hook, `FigureView`, six locale files, an e2e project) before E0, the only step that tests whether any of it matters. The Claim 1 stop rule ("stop at Rung 1") can fire only after all Rung 2 work exists. The cheaper path is in the draft (Alternative I static per-step images, "optional", outside the gate sequence) but not a gate. Both reviewers state the O13 scope is settled; the finding is about order inside the slice.
* **Recommendation:** Offer an explicit G1a (complete mode, no stepper, no Ask; or the Alternative I/J pre-pilot) before G1b (stepper and Ask), or state in the design why not and at what cost (R08). Evidence: I.

### RR28. Pointer persistence in `sessionStorage` serves no claim; its key differs across documents; the coordinator read has no stated display - Severity: Major (DE: Nit to Major)
* **Raised by:** DE F11, ZO F10 (Nit), ST F7.3, CO F13, IR F19, CD F19.
* **Scope:** line 256, ADR-5 item 4, walkthrough rule 2, acceptance F8/F15/section 4, line 226.
* **Discrepancy:** Interruption and resumption happen within a session, so persistence creates the pointer-versus-audio inconsistency after reload that the design lists as an accepted limit, plus tests E4-10 and F8 (DE). The walkthrough keys the pointer by `(session_id, message_id, unit_id, unit_hash, figure_id)`; ADR-5 and the design omit `session_id`; the `sessionStorage` key text omits it (ST, IR, CO, CD, DE, ZO). The figure reads the coordinator snapshot "for display" (line 226, walkthrough rule 1) but no CUJ or mode displays coordinator state; the only consumer is the study-only `epoch`/`jobId` correlation fields in `dt:figure` events, which adds coupling to `useOptionalExplanationCoordinator` (ZO F10, DE F11, CD F19). The acceptance spec cites `ExplanationContext.tsx:29-32` for `epoch` and `jobId`, but that file has only `useOptionalExplanationCoordinator` at `:21` (CD).
* **Recommendation:** Reset to step 1 on reload and drop persistence, or justify it by a claim; align the key; drop the coordinator fields from the event or mark them study-only. Evidence: I with V for the coordinator-field citation (CD).

### RR29. Cross-file mismatches in gate prerequisites, case ids and cross-references - Severity: Major (as a group, per ST; each item Minor or Nit)
* **Raised by:** ST F7, CD F16, IR F19.
* **Scope:** Open Questions table versus G1 row; protocol section 5 line 92; rollback rows; mount rules versus ADR-6.
* **Discrepancy:** (a) G1 prerequisites list O3, O5, O9, O11, while the Open Questions table also marks O4, O10, O15, O16 as needed before G1. (b) Protocol section 5 points to "acceptance_spec.md section 3" for the accessibility checklist; accessibility is section 2 (protocol H2 is right). (c) The rollback row "Explainer release decision changes" cites E4-9 ("audio off: coordinator disabled; figure still works"), which does not test release decoupling; the kill-switch row cites E4-8, which only checks "no mount, no chunk request". (d) Mount rules require `explorations` for Ask; ADR-6 item 7 also requires `grounded_exploration_anchors`; CUJ 1 lists `explorations` as a precondition for a plain figure. (e) Line 549 versus protocol line 176 on E5-1 (RR07). (f) Verification line 528 hardcodes `.venv/Scripts/python.exe`, and line 448 cites "the owner's memory" for e2e flakiness where R34 asked for repository facts (IR F19, nit).
* **Recommendation:** Reconcile each; the traceability row for gate prerequisites (R22) is not resolved by its cited text (ST). Evidence: I.

### RR30. Mount rules omit the lesson-mode and reader preconditions the code requires - Severity: Major
* **Raised by:** ST F2, DE F13, CD F4, IR F10.
* **Scope:** line 246, CUJ 1 (line 129), risk 10.
* **Discrepancy:** `lessonReader = lessonReaderFlag && state.lessonMode === true` (`ChatWorkspace.tsx:418`); `LessonUnits` mounts only when `lessonReader` is true (`ChatMessageList.tsx:1243/1259`); `lessonMode` comes from `session.preferences?.lesson_mode === true` (`ChatStateAdapter.tsx:2792`). Neither the mount rules nor CUJ 1 mentions lesson mode. Units are stamped in production only when `lesson_mode or tutor` and the reader flag is on (`explorations.py:44-69`, ST), while the helper bypasses that (ZO/DE/CD).
* **Recommendation:** Add lesson mode and `turn_status` to the mount rules and helper contract. Evidence: V (ST read these lines).

### RR31. E2 prompt P2 needs vocabulary Appendix A does not have; the digit rule and templates for E2 diverge - Severity: Major
* **Raised by:** CD F14.
* **Scope:** protocol line 191 (E2 P2), Appendix A, G2, S1.2.
* **Discrepancy:** E2 P2 requires `mlp_backprop_v1` with "model-supplied weights, inputs and target within bounds", but Appendix A has only `preset`, with presets as code constants; "the validator rejects a preset" for the relu kink rule is vacuous over a fixed enumeration. P2 cannot be expressed in `fig1`, and G2 would need a vocabulary change not in S1.2.
* **Recommendation:** Either extend the vocabulary now or remove P2. Evidence: I (protocol text vs Appendix A; CD read both).

### RR32. Zero-decision gap: rendering of 3-decimal values loses closure and integer formatting - Severity: Major (ZO) / Nit (ST, DE); see D9
* **Raised by:** ZO F2, ST F9, DE F12.
* **Scope:** lines 232-241, Appendix A formatter, pinned values.
* **Discrepancy:** Fixed 3 decimals makes displayed values fail simple checks a learner would make: dh -0.007 x 0.5 = -0.0035 but gw1 shows -0.004 (ZO, ST); -0.6 - 0.5 x 0.031 = -0.6155 but nw2 shows -0.615 (DE); an integer radius prints as "5.000" under the one-formatter rule (ST). The parity rule places these numbers in the Rung 0 lesson text of every arm (ZO).
* **Recommendation:** State the display policy (for example show more digits for derived values or say rounding is independent) in the text version. Evidence: A.

### Nits

### RR33. `layer` versus `rank` naming and range (R14 not fully applied) - Severity: Nit (CO: Minor)
* **Raised by:** CO F11, ST F7.2, ZO F7, DE F12, IR F19.
* **Scope:** ADR-4 line 107 (`layer` 0 to 7), line 404 and Appendix A (`rank` 0 to 5), SEC-2 (names both), template ranks 0 to 2 for mlp.
* **Discrepancy:** Traceability R14 says "wording clarified", but ADR-4 still says `layer`. CD F18 adds that `rank` is an author-supplied column index that could be derived by longest-path layering (deleting the field and two validator rules); ZO F11 notes `rank` is coordinate-like but accepts the author's distinction.
* **Recommendation:** Pick one name and range everywhere. Evidence: I.

### RR34. The stated reason for the `LessonUnits` error boundary and the key-event rule is wrong - Severity: Nit
* **Raised by:** DE F13, ST F9, ZO F11, IR F9, CD F10.
* **Scope:** lines 155, 246.
* **Discrepancy:** The text says a figure error would "blank the whole message"; `UnitsBoundary` falls back to `WholeMessage` (`LessonUnits.tsx:233`), so the text stays and what is lost is the per-unit DOM, explore buttons and `onDisplayed` (`:123-128`). In an audio lesson the missing display receipt stalls target preparation, which is worse than blank (DE). The keyboard stop-propagation reason is covered in RR09.
* **Recommendation:** Restate the consequence. Evidence: V.

### RR35. Evidence labels and verified claims that do not hold as written - Severity: Nit
* **Raised by:** ST F9, DE F14, ZO (label check), IR F20, CO F18.
* **Scope:** lines 113, 186, 188, 191, 198, 246; ADR-2; acceptance F9.
* **Discrepancy:** Line 113 lists "whether an older reader ignores an unknown `lesson_figures` key" under unverified items but tags it `[V]` (ST, CO); no reviewer ran the rollback test (ST). Rows labelled "[V] / [V*]" do not say which claim is which (DE). Claims several reviewers re-read could now be `[V]` (DE lists them). ZO: ADR-2's exposure claims are `[V*]` but the registry and protocol half was verified, so it is under-labelled. ADR-2 row 1's "validator cannot receive the message text" is weak (a closure could; DE) and the catalog-exposure argument omits that non-agentic core entries such as `manim_video`, `manim_image` already exist (`builtin.py:290,308`, ST). Acceptance F9 says PocketBase "units already fail closed"; `lesson_units_for_insert` has no store check and `/api/sessions/capabilities` reports the flag regardless of store (ST, ZO, `sessions.py:91-105`). Line 246's "messages with interleaved tool segments never mount units" is overstated (`ChatMessageList.tsx:1243`, IR F20).
* **Recommendation:** Correct the labels and statements. Evidence: V for the code parts.

### RR36. Terms used without definition; the document is not self-contained in places - Severity: Nit (CO: Major per item)
* **Raised by:** CO F18, ST F10 (d_z).
* **Scope:** lines 98, 113, 120, 143, 177, 246, 314, 355, 463, 482.
* **Discrepancy:** R2-a/R2-b/R2-c, "Phase L", "d_z", "twelve sequences", "I1/I2" (and glossary "I8" resembling them), `WholeMessage`, `begin()`, "unit anchor", "whitelisted fields", `selected_text`, "Little Aven", PocketBase, and "first slice" (used for S1.1-S1.6 while the plan has S1.1-S1.8) are used without definition. `web/lib/figure-text.ts` is both text builder and Ask builder, with no statement whether the Ask builder exists before O14.
* **Recommendation:** Add a glossary entry or one-line definition at first use. Evidence: I.

### RR37. Structural nits - Severity: Nit
* **Raised by:** ST F10.
* **Scope:** document layout.
* **Discrepancy:** Glossary and change log precede Overview (template starts with Overview); answered questions are retained in Open Questions (O4, O5, O9, O10, O13, O15); a `--------` separator is missing before "Additional Resources"; "Appendix A" is cited at least 8 times in FeatureRange but sits inside the Detailed Implementation Plan with no anchor link; Alternatives B and C reject by "no live planner before E0" (a deferral), Alternative J by an owner mandate; "d_z" defined only in the protocol. ST found hierarchy clean, all five required areas present, 11 alternatives, 11 risk rows, all relative links resolving, and no code or URLs in range.
* **Recommendation:** Tidy as listed. Evidence: V (links) / I.

### RR38. Step table versus authorisation, and exit checks - Severity: Nit
* **Raised by:** CD F16.
* **Scope:** lines 366, 120, step table, item 11.
* **Discrepancy:** G1 authorises S1.1-S1.6, S1.7 after O14; S1.8 has no authorisation. S1.1's row says "config spec" but item 11 tags all specs [S1.8]. `i18n:check` and `architecture:check` appear only in S1.8 although S1.2-S1.4 add lib files and six locales, so a phase can leave the repo failing them. "The chunk builds" has no command. The spec lines `:277` and `:440` are to be fixed with no replacement text (IR F19).
* **Recommendation:** Add checks to the phases that need them and name the commands. Evidence: I.

### RR39. CSS reuse: the imported theme transitions `.node`, and A11Y-4 tests only the new stylesheet - Severity: Nit
* **Raised by:** CD F17, IR F18.
* **Scope:** A11Y-4, `web/components/visualize/svg-theme.css:100-102`.
* **Discrepancy:** `.dt-svg-root .node` carries `transition: opacity 0.15s ease`; a figure using `.node` inherits it and A11Y-4 (which scans `figure-view.css`) would not catch it. The plan gives no import path and does not say which classes `FigureView` uses (`.t`, `.th`, `.box`, `.arr`, `c-*`) or that it avoids `.node`; `.dt-svg-root text` forces `dominant-baseline: central` and 14 px roles.
* **Recommendation:** State the classes and extend A11Y-4's scan to the imported theme. Evidence: V.

### RR40. Mixed-language output between UI-language step sentences and lesson-language content - Severity: Nit
* **Raised by:** ZO F11.
* **Scope:** step sentences from UI-language `t()` keys versus lesson text and captions.
* **Discrepancy:** A learner whose UI is `de` and lesson is `en` gets mixed text; behaviour is unstated.
* **Recommendation:** State the behaviour. Evidence: I.

### RR41. The route-budget script cannot measure an on-demand chunk - Severity: Nit
* **Raised by:** ZO F11 (claim 12), CO, DE, ST, IR, CD (claim 12; all inferred).
* **Scope:** claim 12, the design's `[U]`.
* **Discrepancy:** `route_budgets.mjs:100-116` sums only `<script src>` chunks in the route's served HTML; a `next/dynamic({ssr:false})` chunk is probably not in it, so the budget cannot see the figure chunk. The design's "confirm with one build" is right (ZO) but should say the script cannot measure it. No reviewer ran a build.
* **Recommendation:** Say so in the design and name the actual measurement. Evidence: I (V for the script mechanism).

### RR42. Hash normalisation nit: whitespace-only edits keep the unit hash - Severity: Nit
* **Raised by:** IR (claim 3 note).
* **Scope:** `units.py:65-75`, claim 3.
* **Discrepancy:** The hash removes all whitespace and think tags, so a whitespace-only edit leaves id and hash unchanged; harmless for the binding but worth one sentence in ADR-3.
* **Recommendation:** Note it. Evidence: V.

## Disagreements between reviewers

* **D1. Severity of the Appendix A `mlp_backprop_v1` gap (RR01).** IR rates it **Blocker** for S1.3 and S1.4 only, because SEC-9 snapshots, T-U and E5-1 cannot be written without inventing the render model. CD, ZO, ST, CO rate the same gaps **Major**; DE reports the display-name part as Major. All agree the "zero-decision" claim does not hold. No reviewer thinks it is resolved.
* **D2. Does the Ask contract silently pick a mechanism (RR05)?** DE: partly yes; the contract is Option 1 in disguise, so O14 is "mostly decided by the contract". CO: yes in effect ("the contract is in effect Option 1 or nothing"). ST: Option 1 is built into the contract text; Option 2 cannot meet it. ZO: no mechanism formally chosen in the O14 table, but contract item 2 leans to Option 1; low-end Major. IR: not silently picked (items 28 and 29 both present) but "shaped like Option 1"; fix the wording. CD: not silently picked; Option 2 cannot satisfy the contract it is supposed to. Both sides preserved; the common ground is that Option 2 as written cannot meet the stated contract.
* **D3. Do the twelve sequences separate topic from position (RR23)?** ZO: the two six-permutation blocks with reversed topic order "do separate topic from position"; found no arithmetic error. ST: balanced for arm and topic, not audited beyond the protocol. DE: reversal separates only T1 and T3; T2 is always second, so topic and order are collinear and the Phase L model is rank-deficient. IR (F21): same as DE. The synthesizer did not re-read protocol section 6; this needs one look by the author.
* **D4. Does `scripts/export_frontend_contracts.py` exist (RR18)?** IR: it exists and calls `deeptutor/api/contracts/export.py`. CD: it does not exist; the real exporter is `deeptutor/api/contracts/export.py`. Synthesizer lookup (a Glob for `scripts/export_frontend_contracts.py` under the repo root) found no file, which supports CD. This was checked once and is not a reviewer finding.
* **D5. Does claim 8 ("two places copy `lesson_units`") hold?** DE, CD: held (two copy files, no third copy file; the consumers `ChatMessageList`, `ChatWorkspace`, `QuizFollowupTabBody` are additional). ZO, IR: held with a note (more sites). ST: "not as stated" (more sites exist; not exhaustive). CO: partly (grep timed out). All agree on the sites; they differ on whether the design's "two" counts as accurate.
* **D6. What `UnitsBoundary` does on failure.** IR's claims table says it "blanks the message" while also listing the `WholeMessage` fallback; CD, DE, ST, CO say it renders `WholeMessage` (text stays, per-unit DOM lost). DE's reading (RR34) is the one the code lines cited by four reviewers support.
* **D7. What `selected_text` is.** ZO reads contract item 3 as "the whole unit text". IR says the selection rule is not given (whole unit, first sentence, or capped at 500 characters via `MAX_ANCHOR_QUOTE_LENGTH`, `selection-tutor.ts:6`). ST and ZO agree the server clips at 4000. Preserved; the design should state the rule (RR05).
* **D8. Severity of the store-boundary wording (RR15).** CD Nit; CO, DE, ST (as part of a Major group), IR Major (IR adds the "measured" 5 MB claim).
* **D9. Severity of the rounded-values closure (RR32).** ZO Major (it affects the Rung 0 baseline text under the parity rule); ST and DE Nit.
* **D10. Is the pointer persistence justified (RR28)?** DE: unneeded, serves no claim; ZO: small, extra coupling only through the event fields; IR, CD: part of the stated surface; owner list. Preserved; no one defends the key mismatch.

## Former findings R01 to R38: resolved, partly resolved or not resolved by revision 2

R01-R03 are the three former Blockers. For the others, only rows that at least one reviewer examined are listed; I did not assess any row no reviewer touched, and ZO explicitly says it did not verify R06, R07, R09, R10, R15, R18 and R23-R35 (other than the headers read) line by line. Where a reviewer is not named, it did not state a verdict.

| Former finding | Verdict (synthesised) | Reviewer evidence |
| --- | --- | --- |
| **R01 attach path** (former Blocker) | **Partly resolved** (resolved on paper; helper contract incomplete) | ZO: resolved on paper, residue (session, user scope, parent id, marker, status; verified `add_message` writes `metadata` verbatim, `sqlite_store.py:2310-2376`). CO: resolved (helper, whole-message insert, `add_message` signature hold in code); residual that a seeded message needs `capability`/lesson settings to render. DE: resolved in cited text except the store-boundary wording and per-participant seeding gap; nothing updates `metadata_json` after insert. ST: resolved on paper with gaps (`lesson_mode`, `turn_status`, parity with `lesson_units_for_insert`; `import_session` writes unvalidated metadata, `:2447-2510`). IR: resolved at the "a helper exists and inserts the whole message" level; the helper is under-specified (RR11). CD: resolved on paper, partly in practice (SEC-5 and ADR-3 lines 84-86 drop `message_id`/`session_id`; contract incomplete, RR11/RR12). |
| **R02 Ask path** (former Blocker) | **Partly resolved** (contract written, mechanism an open owner gate as decided; contract and file list gaps remain) | DE: the traceability row says "applied" but the cited text does not resolve it (contract on paper, call chain unwritten, lifecycle under-scoped, options not real alternatives; RR05/RR06). CO: only partly resolved on paper. ZO: resolved as a contract, mechanism open by owner; contract item 2 leans to Option 1, G3 can bypass Ask. ST: contract written, mechanism open by owner choice; does not fully satisfy zero-decision. IR: resolved as an open owner gate with a written contract; numbered call chain deferred to O14. CD: partly; Option 2 cannot satisfy the contract and Option 1's chain is incomplete. |
| **R03 validator signature and hash** (former Blocker) | **Resolved** (signature and hash facts verified; check order and which-text gaps remain, RR16) | All six: `validate_lesson_figures(metadata, message_content)` is stated and recomputes units; the web already exports a synchronous `unitHash` (`lesson-units.ts:126`; `unitId` at `:130`; `sha256Hex` at `:79`), so the author's contest of the earlier "no synchronous hash" point holds; Python `unit_hash`/`unit_id` at `units.py:69-75` use the same NFC, think-tag, whitespace normalisation (CO, ST, ZO, DE, IR, CD). Residual: Python recomputes units while TypeScript checks stored units via `validateLessonUnits`, so splitter drift needs a fixture (ZO, ST, DE); CD adds that `unit_hash_mismatch` is unreachable for a changed text (id differs first) and the check order and hashed text are unstated. |
| R04 file list and copy points | Partly resolved | CO: wrong paths remain. ST: DONE-path reducer `ChatStateAdapter.tsx:1370-1387` and QuizFollowupContext sites not mentioned. IR: two wrong paths and omitted sites. CD: wrong paths and omitted sites. (RR14) |
| R05 mount rules | Partly resolved | ST: lesson-mode precondition and selection-exclusion mechanism missing. DE: exclusion has no mechanism. IR: keyboard rule unnecessary, exclusion mechanism missing. CD: exclusion mechanism missing. (RR09, RR30) |
| R08 machinery before E0 | Partly resolved | ZO: Alternatives I and J added but the phased G1 R08 asked for is not offered (RR27). |
| R11 / R12 (resumption, topic order) | Not fully resolved | DE: resumption is still in a stop rule; the reversed-order block does not separate topic from order (RR23, RR24). |
| R13 / S25 (limits, soft limit) | Not resolved | CO: the cited text has no `[H]` label and no definition for `process_flow_v1`. ST: the soft limit of 4 contradicts the `network` step's 5 groups. (RR04) |
| R14 (layer is not a coordinate wording) | Not fully applied | CO, ST, ZO, DE, IR: ADR-4 still says `layer` 0 to 7; Appendix A says `rank` 0 to 5; SEC-2 names both. (RR33) |
| R16 (inert and failure fallbacks) | Not resolved | ZO, ST: CUJ 4, F1, mount rules and walkthrough contradict each other. (RR10) |
| R17 (locale files, project list) | Partly resolved | IR: locale file list gives no key strings; project-list description wrong. CD: env line, stub, tests for helper, layout and text missing. (RR12, RR19, RR22) |
| R19 (test cases) | Partly resolved | IR, CD: cases have ids and inputs but no expected reason codes; T-V cases not enumerated. (RR17) |
| R20 (display preference) | Not resolved | CD: preference `off` is unreachable. (RR20) |
| R21 (exact values) | Partly resolved | ZO: values pinned but gaps (RR01-RR04). IR, CD: marked "exact" but open choices remain. All six verified the pinned `p111_sigmoid` values by hand, and they hold. |
| R22 (gate prerequisites) | Not resolved | ST: the prerequisites table still disagrees with the G1 row. (RR29) |
| R25 (busy-thread rule) | Partly resolved | DE: the rule is observed but over-blocks when a retention handler exists (RR05). |
| R27 (size limits at the store) | Not resolved | DE, IR, CD: the "store boundary" wording and "measured" claim do not hold. (RR15) |
| R34 (repository facts, [U] answerable) | Partly resolved | CD: the `[U]` for the export script is answerable and the path is wrong; IR: "owner's memory" cited instead of repository facts. (RR18, RR29) |
| R36 (tautological verifier) | Declined sub-point still open | ZO, CO: `verify_failed` compares two outputs of one code path; three corruption cases have no injection point. (RR17) |
| S11 / S19 (traceability) | Honestly marked | ST: marked "Resolved in design" while the Ask half hangs on O14; the residual column is honest. |
| S01-S26 mapping | Arithmetic right | ST: 21 resolved, 1 deferred, 1 accepted, 2 awaiting review; no row maps to a different finding. |
| All other R rows (R06, R07, R09, R10, R15, R18, R23, R24, R26, R28-R33, R35, R37, R38) | Not assessed by the reviewers; no verdict | No reviewer reports evidence on them (ZO states it did not re-verify R04-R07, R09-R13, R15, R17, R19-R20, R22-R35 line by line; ST read R28 only). |

"Applied" rows that, in a reviewer's reading, do not resolve their finding: R02 (DE), R04, R05, R11, R12, R13/S25, R14, R16, R17, R19, R20, R21, R22, R25, R27, R34, R36. The three former Blockers are not reopened as Blockers by any reviewer; none says R01 or R02 is unresolved, only incomplete in the ways above.

## Claims re-checked in code

Legend: held = the design's statement matches the code; partly = some part held or only part was read; not re-read = the reviewer did not check it; inferred = no build or run. No reviewer ran a test, build or browser.

| # | Claim | ZO | CO | DE | ST | IR | CD | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Lesson owns no tools; `augment_kwargs` no-op (`loop.py`) | held (`loop.py:40,87-95`) | held | held | held (`:40,87-94`) | held | held | Unanimous. |
| 2 | Tool-round prose is published unless a discard policy exists (`agent_loop.py:750-762`; no lesson `tool_round_output_policy`) | held | not re-read | held | held | held | held | DE and CD name other implementers (`visualizers/loop_capability.py:109`, `partner_group/capability.py:122`, `course_study/capability.py:422`); CD's search was cut short, so "three others" is not proven exhaustive. |
| 3 | Units stamped at insert; merge point; cancel path; id format | held (`executor.py:1184-1204,1390-1411`; `units.py:69-75`) | partly (id format only) | held | partly (cancel path not read) | held | held | New: units are stamped only when `lesson_mode or tutor` and the reader flag is on (`explorations.py:44-69`; ST, DE). IR: hash drops whitespace so whitespace-only edits keep it (RR42). |
| 4 | Metadata returned unchanged and untruncated; no other route drops it | held | partly (serializer only) | held | partly | held (event_preview not read) | held | `sessions.py` only redacts provider-private keys (`provider_response_state.py:21`); event caps touch events only. The only `UPDATE messages` sites touch `parent_message_id` (CD). |
| 5 | Selection Tutor whitelist and grounding; tutor tool-free | held | not read | held | held | held | held | New: server clips `selected_text` at 4000 (`_turn_runtime_shared.py:308`; ZO, ST). |
| 6 | Coordinator disabled when audio off; target kinds; interrupt/return; completion | held | not re-read | held (F1 caveat: Ask lifecycle) | held (audio-off line only) | held (`:314-315` only) | held | Nothing in the figure design requires editing the coordinator (ZO, DE, CD). |
| 7 | Speech playback exposes only start, end, error, stop | held | not re-read | held | held | held | held | Internal `SpeechAudio` carries `currentTime`/`duration` (ZO, DE). |
| 8 | Two places copy `lesson_units`; whether a third exists | held with a note (more sites) | partly (grep timeout) | held (no third copy; five files) | not as stated (more sites; not exhaustive) | held (extra sites, incl. `ChatWorkspace.tsx:1853` reading site) | held (two copy files; no third file) | See D5. Plan paths wrong (RR14). |
| 9 | `LessonUnits` mount point, error boundary, no-units behaviour | held | held | held with corrections (boundary shows `WholeMessage`, not blank) | held | held ("blanks the message", see D6) | held with consequences | Figure sits inside the unit host, which is what breaks selection exclusion (RR09). |
| 10 | Flag defaults and stale documentation | held | held (docstring at `:1548`) | held | held | held | held, partly (plan's new docstring itself false) | Added: normalisation is per-key so a missing key defaults false (`runtime_settings.py:1415-1418`); the seven-key exact-dict test exists (`test_runtime_settings.py:73-82`). |
| 11 | Visualizer registry / catalog / UI exposure; standalone validator is not a second protocol | held (`registry.py:72-80` no `agentic` filter; `protocol.py:124,136`) | not re-read | held with a note | partly | partly (`readiness.py`, panel not re-read) | held | `manim_*` (`agentic=False`) is an existing non-agentic precedent (ZO, DE, ST). `fig1` is a lesson-scoped closed vocabulary, not a general protocol. |
| 12 | Route budget script: does a `next/dynamic` chunk count? | held, inferred (likely not counted) | partly, inferred | inferred | partly, inferred | verified mechanism, inferred conclusion | partly held, inferred | No reviewer ran a build (RR41). |
| 13 | Checkpoint strictness; silent read failure | partly (`extra="forbid"`, `v: Literal[1]`, 64 KiB; silent-failure path not re-read) | not re-read | held | not re-checked | partly (`learning_mode.py:69-76` not re-read) | held | `learning_mode.py:69-76` returns `None` on `ValidationError` (DE, CD). |
| 14 | E2E fixture stack capabilities | partly | not re-read | held with the F7 gap | not re-checked | held (verified) | held with plan errors | `seed_home` seeds settings only; scripted client streams text only (RR13); env built in `e2e-fixture-stack.mjs:84-99` (RR12). |
| 15 | Unit-test and layering gates the plan names | partly | partly (`.importlinter`, dep-cruiser grep) | partly (i18n audit not read) | not re-checked | held (verified) | partly | No new rule violated (IR, DE). `contracts:check` does not detect backend drift (CD, RR18). `i18n_audit.mjs` sees only literal keys (IR, CD, RR22). |

Claims or statements that did not hold as written (each cited in the findings): claim 8 ("two places", see D5); claim 9 consequence ("would blank the whole message" is wrong); claim 10's replacement docstring; the plan's file paths for `ChatWorkspace.tsx` and `QuizFollowupTabBody.tsx` and the `:1853` anchor; `scripts/export_frontend_contracts.py` and the `[U]` about refresh; the statement that PocketBase units "already fail closed"; "messages with interleaved tool segments never mount units"; the SEC-8 "5 MB costs no validation time (measured)"; "store boundary" enforcement; the design's `[V]` tag on an unverified item at line 113; the "figure keyboard events stop propagation" reason; and the expectation `unit_hash_mismatch` for a changed text.

## Answers to the nine owner challenge questions

1. **Is the baseline stable?** No reviewer calls it stable in the sense the owner means. ZO, CO, DE, ST: stable only because fixed, silent and scripted; convenient and reproducible; says nothing about the shipped audio Explainer, live generation, an unscripted tutor, or non-reading learners (the protocol states these limits). The information parity rule makes arm A a best-case, number-dense text (ST, CO, ZO), and arm A lacks the worked-example text B has (ZO). DE adds the scripted answers are not scripted in practice (RR13) and arms are not time-matched. No split.
2. **Does the comparison isolate each rung?** A to B does not isolate "the drawing": it adds captions, a restating text version and an element list (ZO, DE, CO, ST; RR25). B to C isolates reveal plus the read-ahead block (a second variable, stated in the protocol; ZO, CO, DE, ST). Topic and position: split (D3). Carry-over is unbalanced (CO); the same author writes lesson, figure and test items (CO, DE); only three stimuli (DE); time on task is unlogged (DE); I2 is descriptive only (DE).
3. **Is the fixed-template lower rung sufficient?** ZO, DE, IR, ST, CO: sufficient for a ceiling experiment on three authored scenarios; the deferral rests on build cost and ADR-4 and E2 say so; E2 with five prompts cannot show sufficiency (DE). Limits named: no arbitrary graphs, model-chosen parameters or tutor marks (ZO); `mlp_backprop_v1` has one hidden layer, one output, no biases, so it cannot show gradient flow over two hidden layers or multiple outputs (IR); the charset rule blocks math and chemistry captions and the mlp plan has no label field (CO); `process_flow_v1` already is a flexible graph (DE); E2 P2 cannot be expressed in `fig1` (CD, RR31). The real weakness reviewers name is underspecification (RR01-RR04), not template count.
4. **Does it reuse the existing visualization machinery?** All reviewers who checked (ZO, DE, ST, IR, CD; CO did not re-read the registry): no, deliberately, and ADR-2 holds against the code: `validate_payload` takes a raw string and returns `(ok, value, error)` (`protocol.py:124,136-166`), has no access to message text or row identity; `public_catalog()` does not filter on `agentic` (`registry.py:72-80`) so a registered plugin would appear in the Render Mode UI. `fig1` is a lesson-scoped, closed, two-language validator, not a second general-purpose protocol (no registry, no envelope), but a second typed-visual path whose cost appears when a live planner arrives (DE). It reuses `svg-theme.css`, the hash and unit helpers and the fixture pattern (CD). Weak parts of ADR-2: row 1's reason (a closure could carry the message text; DE) and the exposure argument's omission of `manim_*` (ST).
5. **Unnecessary agents, state or persistence?** No agents (all). State beyond the owner's list: `sessionStorage` pointer persistence, the 11-type `dt:figure` event layer with coordinator correlation fields, a Python reference with generated fixtures, a localStorage preference needing a shared store (DE, ZO, CD). Split (D10): IR and CD call the surface acceptable or owner-chosen (O13); DE and ZO say the pointer persistence and coordinator read serve no claim.
6. **Are interruption and replay correctly specified?** The pointer-as-view-state design holds against the coordinator code as read: skipped, duplicated or falsely completed steps cannot come from coordinator events, `interrupted()`/`returnHome`/audio-off behave as the walkthrough says (DE, ZO, ST, CD). No reviewer ran either scenario. Gaps: the Ask activation lifecycle (RR05), Ask disabled during streaming even with a retention handler (RR05), the pointer key (RR28), inert behaviour (RR10), selection contamination (RR09), seeded sessions needing lesson mode (RR30). Reload, two tabs and narrow screen are stated accepted limits, not tested (ST).
7. **Can the evaluation support its conclusions?** The sample-size arithmetic is correct (all six reviewers who computed it); the conclusions are over-reachable in these places: effect scale versus the mixed model, topic/position collinearity, the 0.2 d_z resumption margin, the pilot futility rule and a stop rule that halts a true 0.2 effect about one time in three, one figure per topic, an E2 five-prompt cap that cannot show sufficiency (RR23-RR26; DE, CO, ZO). The pilot disclaimer is good (ZO) and the pilot's n = 12 SE about 0.30 with "below 0.3 about one time in four" is right (CO, ZO, ST, IR).
8. **Are security, accessibility and cost controls enforceable?** Each ID has an enforcement class and many have tests (ZO, ST, DE). Weak or "hope-class": SEC-10/SEC-11 (source-token grep with the lint rule `[U]`), SEC-14 (Later), A11Y-5 (manual contrast), A11Y-10 (a manual command) (ZO, ST); SEC-8 "measured" (IR); the digit rule with `No`/`Nl` and `title`/`alt_text` holes (IR); A11Y-2 and A11Y-9 labelled Auto but including Ask (ST). CD: many Auto IDs have no planned test (SEC-5, SEC-8, SEC-9, SEC-10/11/13, A11Y-1/2/3/4/9). Gaps: selection contamination has no test (ZO) and a check that cannot fail (ZO, RR17); the study's cost is missing (DE). The cost rows apply to E2 only.
9. **Is Excalidraw or Claim 3 infrastructure smuggled in?** No reviewer found an operation log, executor, board target, revision counter, canvas dependency or freehand requirement. All six say so. `rank` (and `layer`) are integer column indices rather than coordinates, and SEC-2 forbids `x`, `y`, `width`, `height`, `points`; ZO, DE, CD and IR note `rank` is coordinate-like in all but name and CD notes it could be derived, so the naming split (RR33) is worth fixing.

### Owner-override and zero-decision checks

* **Ask stays in Rung 2, mechanism open (O14):** not deferred in the text (all six); a de facto deferral through the gates (RR08; DE, ZO); contract leans to Option 1 (RR05; D2).
* **`lesson_experience.figures` flag, default off, built:** present in every reviewer's check (items 1-3, 12-13 and ADR-8); defects only in the S1.1 details (RR18).
* **S1.1-S1.6 do not depend on O14:** no reviewer found a real code dependency, but the text blurs it (RR07).
* **Zero-decision rule (Appendix A):** fails (RR01-RR04, RR32), with the pinned values correct. All six verified the pinned `p111_sigmoid` values by hand: zh 0.400, ah 0.599, zo -0.359, ao 0.411, L 0.022, do 0.051, gw2 0.031, dh -0.007, gw1 -0.004, nw1 0.802, nw2 -0.615 all hold; `p221_relu` hidden pre-activations are 0.5 and 0.1 so the kink rule holds; 7 nodes and 12 edges follow from [3,3,1]. The small differences in the reviewers' fifth digit of L (0.02227 to 0.02229) all round to 0.022.
* **Protocol arithmetic:** d_z 0.4 one comparison n about 49 (49.0-49.1); two comparisons at alpha 0.025 n about 59.4, so 60; power at n = 60 about 0.80 at 0.4 and 0.95 at 0.5; SE at n = 12 about 0.29-0.30; "below 0.3 about 1 time in 4"; 45% upper bound for zero failures in five (CO); n = 12/32/87 for d_z 0.8/0.5/0.3. All hold under a plain paired t-test; the effect-scale issue is RR24. IR notes a t-based n is about 51.

## Findings whose evidence is only the design text or inference

Findings resting on design text, arithmetic on the design's own numbers, or inference (not verified in code by any reviewer): RR01 (all six; DE's display-name point), RR02 (A: ZO, IR, CD; not rendered), RR03, RR04, RR07, RR08, RR10 (contradiction itself; the `WholeMessage` path is V by ST), RR17 (V for fixture-stack facts only), RR19 (Next's behaviour on a rejected `dynamic()` import, inferred; the `UnitsBoundary` path is V), RR20, RR21, RR23 (logic from the sequence description; protocol not re-read by the synthesizer), RR24 (A and I), RR25, RR26, RR27, RR28 (partly V), RR29, RR31, RR32 (A), RR33, RR36, RR37, RR38, RR40, RR41 (the `next/dynamic` chunk not being counted is inferred; no build was run).

Mixed evidence: RR05 (code re-read by DE, ST, CD; the "stuck in `preparing`" consequence is DE's inference, and Option 2's inability to meet the contract is inferred from ADR wording and the walkthrough, not run); RR09 (V by five; the user-visible failure is inferred); RR11 (V for store facts, e2e user-scope consequences inferred by ZO); RR18 (V for the defaults and docstring; IR's already-failing test is inferred, read not run); RR16 (V for the id format and store serialisation; the cross-language size mismatch is inferred).

Not verified by any reviewer: whether any listed test passes or fails today; a render of any preset; a browser run of either walkthrough scenario; a `next build` chunk accounting; the web adapters beyond the grep scope (CO's grep timed out, CD's repo-wide searches partly timed out).

## Next steps for the author

The report lists no required changes the reviewers did not state. The author reconciles D1-D10 explicitly and decides, without these reviewers, whether to edit the design. The earlier annotated resolution file and the v1 folder were not edited. This report does not approve the design.
