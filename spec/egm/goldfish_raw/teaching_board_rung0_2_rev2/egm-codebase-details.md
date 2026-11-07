<!-- Raw reviewer report. Reviewer: egm-codebase-details. Task id (agentId): aaa7ab5f18187de0c. Status: completed (second launch; first launch died on a rate limit with no report). Saved verbatim from the SubagentHandback message. -->

# Codebase-details review: DetailedRange (lines 364 to 555), revision 2

Reviewer: egm-codebase-details. Standard: implementation-readiness-standard.md. Repo: `C:\Users\Govin\Desktop\deeptutor\DeepTutor`.

## Read receipt (files I actually read)

Persona and standard:
- `...\egm\0.1.0\agents\codebase_details.md`
- `...\egm\0.1.0\resources\document_standards\implementation-readiness-standard.md`

Design files:
- `spec\egm\teaching_board_rung0_2\review_brief.md`
- `spec\egm\design_draft_teaching_board_rung0_2.md`, lines 1-555 in full
- `adr_lesson_figures.md`, `traceability.md`, `owner_decisions.md`, `acceptance_spec.md`, `experiment_protocol.md`, `interruption_walkthrough.md`, all in full
- Raw review report `spec\egm\goldfish_raw\teaching_board_rung0_2_review_report.md`, lines 49-88 only (R01-R04), read after I had my own findings

Not read: the annotated resolution report, the recon files, the v1 folder, the brainstorm material.

Backend code:
- `deeptutor\capabilities\lesson\loop.py` and `units.py`
- `deeptutor\agents\loop\agent_loop.py` (735-775)
- `deeptutor\services\session\turns\executor.py` (1170-1215, 1380-1420)
- `deeptutor\services\session\turns\request_preparer.py` (170-200, 660-710)
- `deeptutor\services\session\_turn_runtime_shared.py` (1185-1235, 1295-1385)
- `deeptutor\services\session\sqlite_store.py` (grep of every `metadata_json` hit, plus 2325-2390 and 2755-2815)
- `deeptutor\services\session\event_preview.py`
- `deeptutor\services\session\explorations.py` (32-100)
- `deeptutor\services\session\learning_experience.py` (15-130)
- `deeptutor\services\session\learning_mode.py` (1-90)
- `deeptutor\services\session\provider_response_state.py` (the private-key set)
- `deeptutor\services\config\runtime_settings.py` (38-57, 930-990, 1385-1425, 1535-1551)
- `deeptutor\services\config\readiness.py` (grep hits)
- `deeptutor\api\routers\sessions.py` (35-125, 520-560)
- `deeptutor\api\routers\visualizers.py` (grep hits)
- `deeptutor\api\contracts\export.py`
- `deeptutor\visualizers\registry.py` and `protocol.py`
- `deeptutor\testing\turn_fixture.py`
- `deeptutor\capabilities\lesson\explainer.py`
- `.importlinter`
- `tests\api\test_frontend_contract_export.py`

Web code:
- `web\components\chat\home\LessonUnits.tsx` (full)
- `SelectionLearningLayer.tsx` (120-300)
- `SessionViewerPanel.tsx` (828-872)
- `web\components\quiz\QuizFollowupTabBody.tsx` (600-630)
- `web\components\visualize\svg-theme.css` (full)
- `web\lib\selection-tutor.ts` (full)
- `web\lib\lesson-units.ts` (60-150, 290-375)
- `web\lib\speech-playback.ts` (1-40)
- `web\lib\session-api.ts` (1-90)
- `web\features\chat\ChatStateAdapter.tsx` (grep hits plus 1360-1400, 2085-2125, 2296-2335)
- `web\features\chat\components\ChatWorkspace.tsx` (360-440, 716-761, 1770-1875, 2835-2880)
- `web\features\chat\messages\ChatMessageList.tsx` (grep hits plus 930-975, 1225-1270)
- `web\features\chat\model\explanation.ts` (205-320, 455-520) and `explanation-types.ts`
- `web\scripts\route_budgets.mjs`, `e2e-fixture-stack.mjs` (56-110, 196-220), `i18n_audit.mjs` (1-235), `generate-contracts.mjs`, `run-node-tests.mjs`
- `web\playwright.config.ts`, `web\vitest.config.mts`, `web\tsconfig.node-tests.json`, `web\.dependency-cruiser.cjs`, `web\eslint.config.mjs`, `web\package.json` (grep)
- `web\tests\e2e\fixtures\explainer-server.py` (full)
- `web\contracts\schema\openapi.json` (5660-5708)

Spec files: `spec\backend\services\config.md` and `spec\web\...` (grep and line checks).

Tool limits: a few repo-wide Glob/Grep calls timed out (web with `node_modules`, `tests`). I used path-scoped searches instead. The `tool_round_output_policy` grep hit its time limit, so "three other capabilities" is not proven exhaustive. I read `loop.py` in full and it has none.

## Headline

- No Blocker found. The plan's repository claims are mostly accurate.
- It still fails the zero-decision rule in about a dozen places. Several are mechanical: wrong file paths, wrong anchor lines, a missing env change in the wrong file. Some are real defects: a charset rule that rejects its own placeholders, test expectations that cannot occur, a layout that collides labels.
- O14 and the flag were handled as the owner decided (details after the findings). Steps S1.1 to S1.6 do not require an Ask mechanism. I did find four Ask-related gaps (F12).

## Findings

### Major

**F1. File paths and anchor lines in the web file list are wrong (items 21-24, lines 500-507)**
- `web/features/chat/ChatWorkspace.tsx` does not exist. The real file is `web/features/chat/components/ChatWorkspace.tsx`.
- The cited `ChatWorkspace.tsx:1853` is `verifiedSelectionUnit(range, ...)` inside the selection handler. It is not a place where `lessonUnits` or the flag are threaded to `LessonUnits`.
- The real sites for a new capability flag are:
  - the capabilities refresh effect that calls `setLessonReaderFlag` and the other setters (`:387-393`)
  - `lessonReader` derivation (`:418`)
  - the `<ChatMessageList lessonReader=...>` call (`:2861`)
- `ChatMessageList.tsx` also needs the list-level props and pass-through at `:2074/2151/2513`. The plan cites only `:182,712,954`.
- `web/components/chat/home/QuizFollowupTabBody.tsx` (item 24) does not exist. The real file is `web/components/quiz/QuizFollowupTabBody.tsx` (`:611-620`).
- "The reducers and the settled-message path" (item 22) names no reducer. The only `lessonUnits` writers are `RECONCILE_TURN` (`:1370-1384`, the live DONE path) and history hydration (`:2108-2110`). Item 22 also says the DONE path does not carry figures, so "settled-message path" means nothing.
- Evidence: Read of both cited paths (not found), `ChatWorkspace.tsx:387-393,418,1853,2861`, grep of `lessonUnits|lesson_units`.
- Recommendation: correct the paths and cite `:387-393,:418,:2861`, `ChatMessageList.tsx:2074,2151,2513`, and the `RECONCILE_TURN` handling. Drop the "settled-message path" phrase or define it.
- R04 is therefore only partly resolved.

**F2. The OpenAPI refresh path is wrong, and the S1.1 exit check cannot detect schema drift (items 12-13, line 443, line 483)**
- `scripts/export_frontend_contracts.py` does not exist. This is a `[U]` that the author could have answered.
- The real exporter is `deeptutor/api/contracts/export.py`. It has a `main()` with `--check` and `--output-dir` defaulting to `web/contracts/schema` (`:94-110`). Its spec is `spec/backend/api-contracts.md`.
- `npm run contracts:check` only regenerates TypeScript from the committed `openapi.json` and compares (`generate-contracts.mjs:15-89`). It never compares `openapi.json` with the backend models.
- If `figures` is added to `LessonExperienceFlags` but `openapi.json` is not refreshed, S1.1's listed exit checks still pass.
- No `.github` file runs `contracts.export` (grep returned nothing).
- Recommendation: name `python -m deeptutor.api.contracts.export` for refresh and `... --check` as an S1.1 exit check, with the venv interpreter.

**F3. Flag step has two literal defects (item 1-2, lines 457-459)**
- "Add `figures: bool` to `LessonExperienceFlags`" has no default. Every sibling field has `= False`, and `SessionStoreCapabilities.lesson_experience` uses `Field(default_factory=LessonExperienceFlags)` (`sessions.py:47-54,63`). Without a default, that factory raises `TypeError`, and the OpenAPI schema would mark `figures` required.
- The replacement docstring "Supported lesson features default on; explicit disable is respected." is false once `figures` defaults to false. The plan replaces one stale docstring with another. The block comment at `runtime_settings.py:41-43` has the same problem.
- Web side: add `figures?: boolean` to `LessonCapabilities` as optional. Required would break every other place that builds that object.
- Verified: normalisation is per-key, so a missing key in `system.json` falls back to the false default (`runtime_settings.py:1415-1418`). Env override works through the tuple at `:955-963`. No other `lesson_flags()` consumer iterates the dict.

**F4. Seeding helper and e2e wiring are under-specified or placed in the wrong file (items 9, 10, 26; S1.6)**
- `DEEPTUTOR_LESSON_*` env vars are built in `e2e-fixture-stack.mjs:84-99` (`fixtureEnv`), not in `explainer-server.py`. That file only asserts `DEEPTUTOR_LESSON_INTERACTIVE == "0"` (`:80`). Item 26 mentions only the project ternary at `:206`, and item 10 says to enable the flag inside the Python server. Neither says to add `DEEPTUTOR_LESSON_FIGURES` to `fixtureEnv`.
- `:206` is a two-way ternary, not a "hard-coded project list". A `figure-journeys` project needs a new CLI mode or a decision to reuse `--explainer`. The plan does not choose. In `--explainer` mode the project would be forced to `explainer-journeys`.
- The helper contract is "given a session id, a user turn text, assistant text, plan items".
  - It does not say who creates the session.
  - It does not set `preferences.lesson_mode=true`. Units render only when `state.lessonMode === true` (`ChatStateAdapter.tsx:2792`, `ChatWorkspace.tsx:418`), so a seeded session without it shows no figure.
  - It does not say how it gets the store (`get_session_store()`).
  - It does not say it must write `turn_status: "completed"`, `lesson_units` and optionally the `lesson` stretch marker, as the executor does (`executor.py:1180-1204`, `explorations.py:44-97`). Existing web specs seed `{turn_status, lesson_units}` (`explainer-quiet-pipeline.spec.tsx:125`).
  - It does not say when seeding runs. "At start" in `explainer-server.py` is before the event loop exists (`install(app)` runs ahead of `uvicorn.run`).
- Evidence: `e2e-fixture-stack.mjs:84-99,206`, `explainer-server.py:69-82,201-233`, `sqlite_store.py:2378-2390` (`create_session(title, session_id)` takes no preferences).
- Recommendation: give the helper a signature and a numbered body. Add the env line to `fixtureEnv` (item 26). Pick the stack mode.

**F5. The `unit_hash_mismatch` expectation is wrong for a changed text (lines 431, 539; SEC-7, F2 in the acceptance spec)**
- `unit_id = f"{ordinal}-{unit_hash(text)[:8]}"` (`units.py:74-75`). If the unit's normalised text changes (regenerated message, a record copied to another message), the id changes with it. A validator that looks the unit up by id returns `unit_not_found`, not `unit_hash_mismatch`.
- `unit_hash_mismatch` is reachable only when the id matches and the stored 64-hex `unit_hash` was edited or collided on 32 bits.
- T-V21 ("record copied to a message whose text differs → `unit_hash_mismatch`"), SEC-7 and failure row F2 would therefore fail as written.
- The plan also does not fix the check order or whether the Python side parses the ordinal from the id.
- The validator asymmetry is not stated. Python recomputes units from content. The TypeScript side calls `validateLessonUnits` on stored units (`lesson-units.ts:336-367`), which checks shape, spans and coverage but does not re-derive ids from text. That is what R03 asked to be settled.
- The validator also does not say which text is hashed. It must be the raw stored text (`rawContent`), as `ChatMessageList.tsx:952` passes.
- Recommendation: state the check order and the exact code each fixture yields.

**F6. The text rule rejects the placeholder syntax it requires (lines 374-376, 421-426)**
- Allowed characters are categories Lu, Ll, Lt, Lm, Lo, Nd, Nl, No, Mn, Mc, Zs plus `. , ; : ! ? - ' ( ) /`. Everything else is rejected.
- Placeholders `{value:<name>}` contain `{`, `}` (Ps/Pe) and `_` (Pc), which are not allowed.
- Only the digit rule says "after removing placeholders". The charset rule does not. Read literally, every caption with a placeholder fails `charset_invalid`.
- The digit rule only bans `Nd`. Category `No` and `Nl` characters such as "²", "½" and "Ⅻ" are allowed, so the "numbers only through placeholders" rule (SEC-4) can be bypassed. This matters for model-written plans in E2 and is minor for authored ones.
- Related: the rules for `steps[].reveal` say "1 to 4 groups, soft limit" while the same paragraph says over-limit values are rejected. Is it enforced?
- Recommendation: state the order (extract placeholders, then charset, then digit rule), and decide the soft limit and the digit-like categories.

**F7. Appendix A leaves design choices for the implementer (lines 380-416)**
- The index base of `x_i`, `w1_{j}_{i}`, `zh_j` is unstated. Is it 0 or 1? Placeholder names, element ids and fixtures all depend on it.
- The `mlp_backprop_v1` plan has only `preset`. Node, edge and value local ids (`fig:<id>:node:<local>`), node labels and the ids a step may `reveal`/`highlight` are never listed. Only 8 group names are.
- The text version is "one key per canonical step per template". The step sentence must list a variable number of values (1 to 3 hidden nodes, up to 9 weights), and a fixed key with named placeholders cannot express that. The list, order and joiner are unspecified.
- A caption (author, ≤140) and a text-version sentence (generated) both exist. Which one is announced (A11Y-3)?
- `i18n_audit.mjs` finds only literal `t("...")` keys (`literalKeys`, `:64-73`). Dynamic keys such as `t(`fig.step.${name}`)` are invisible to the audit. The plan must say keys are literals. Repository keys are English sentences.
- `circle_parts_v1`: which side of the centre the chord sits on is not stated.
- Recommendation: add the missing tables.

**F8. Layout appendix is ambiguous and, for fully connected layers, produces colliding labels (line 413)**
- The formulas do not say whether `x = 80 + 160*rank` and `y = ...` are box centres or top-left corners. Under one reading boxes spill outside the 160-wide column; under the other the vertical margins are 20 and 50.
- `rank_count` is not defined as `max_rank + 1`. `process_flow` ranks may be sparse (0, 2, 5).
- Node boxes are 120×40. Labels are ≤24 characters, and `svg-theme.css` fixes `.t/.th` at 14px (`:64-71`). A 24-character label at 14px is wider than 120 units. The plan gives no wrapping, shrinking or truncation rule, and "reject, not truncate" applies to text length.
- Edges are straight lines between box edges, with weight and gradient values at the midpoint. In any layer with two or more nodes on each side, the two crossing edges share the exact midpoint `((xs+xt)/2, (ya+yb)/2)`. For `p221_sigmoid`, the two inter-layer crossings coincide. For `p231_tanh`, input-hidden edges (in0→h1, in1→h0) both have midpoint y 92.5, and (in0→h2, in1→h1) both have midpoint y 127.5. So every preset except `p111_sigmoid` has overlapping labels. I computed this from the plan's own formulas.
- The gap between adjacent columns is only 40 units, narrower than a 3-decimal number at 14px.
- A `process_flow` edge from rank 0 to rank 2 is a straight line through the rank-1 column.
- Recommendation: pin the anchors, define `rank_count`, give a text-fit rule and a label-offset rule for edges, and add layout snapshot tests (none are planned, see F13).

**F9. The lazy chunk's error boundary cannot sit inside the lazy chunk (item 20, line 499; CUJ 5)**
- Item 20 puts the "own error boundary" in `FigureView.tsx` and says the component is loaded with `next/dynamic({ssr:false})` "through a small static stub". The stub has no file entry.
- A chunk-load failure happens when the dynamic wrapper tries to import, outside the lazy module. Only a boundary in the static stub can catch it.
- If the boundary is inside the lazy file, the failure goes to `UnitsBoundary`, which shows `WholeMessage` and discards every unit (`LessonUnits.tsx:72-86,231-236`). That contradicts CUJ 5 and failure row F5, and hard stop H3.
- Next's exact behaviour on a rejected `dynamic()` import is inferred, not verified here.
- Recommendation: list the stub file, put the boundary and `chunk_load_failed` in it, and test it.

**F10. Selection exclusion and key handling in `LessonUnits` (item 21, line 501; mount rules line 246)**
- "Selection exclusion" has no mechanism. `verifiedSelectionUnit` attaches a unit to a selection when both range endpoints have the same `closest("[data-unit-id]")` host (`selection-tutor.ts:24-26`).
- The design places the figure inside the unit wrapper (`LessonUnits.tsx:184-206`). A range from unit text into a caption therefore still yields a unit anchor and `selected_text` containing caption text. The server then rejects it ("Selected text was not found...", `_turn_runtime_shared.py:1362-1366`).
- The handler that decides the popover is `handleMessagesSelection` in `ChatWorkspace.tsx:1788-1858`. It is not in the plan.
- "Figure keyboard events stop propagation (the unit host handles arrow keys and Enter)" is unnecessary. The unit handler already returns when `event.target !== event.currentTarget` (`LessonUnits.tsx:156`). `stopPropagation` can only break app-level shortcuts.
- Recommendation: place the figure outside `[data-unit-id]`, or mark it so the selection handler ignores it (name the file). Drop `stopPropagation`.

**F11. The learner display control has no home (items 19-20, lines 496-499; display modes line 252; ADR-8)**
- ADR-8 calls the preference "a learner control". Mode `off` means "nothing figure-related". Item 20 puts the "display options" control in `FigureView`, which is not mounted when the preference is `off`. A learner who picks `off` has no way back.
- The localStorage key is never named. The E0 launcher must set it from outside the repo, so the name is an interface. (The sessionStorage key is named.)
- Several figures share one preference. A hook with local state will not update the others. The plan names no store pattern.
- Recommendation: put the control in the static layer (or settings), name the key, and share state through the same store as the pointer.

**F12. Ask: gaps despite the O14 gate (items 20, 28-29; lines 449, 514-517, 549)**
- Option 2 (item 29) cannot meet the contract it is supposed to meet.
  - The contract (ADR-6 items 3, 4, 7) needs a Selection Tutor turn with `selection_tutor_context` (unit anchor, `selected_text`) and a `begin()` interrupt.
  - A prefilled main composer (`dt:visualize-prompt` → `handlePrefillComposer`, `ChatWorkspace.tsx:716-761`) sends ordinary chat text with none of that. Item 29 also says "no `selection-tutor.ts` change", so nothing builds the anchor.
  - If Option 2 is meant to prefill Little Aven's composer, the plan must say how the thread and anchor exist.
- Option 1 (item 28) lists `FigureView`, `SelectionLearningLayer` and the threading files, but not the pieces it needs:
  - `prepareSelectionTutorTab` is a method of `SessionViewerPanel` reached through `viewerPanelRef` in `ChatWorkspace` (`SessionViewerPanel.tsx:834-866`; `SelectionLearningLayer.tsx:156-161`).
  - `begin()` returns an activation object used with `ready`, `failed`, `ownsView` and `dismiss` (`SelectionLearningLayer.tsx:171,200-201,207-209,293`). The plan names only `begin()`.
  - `controller.sendMessage` comes from `useQuizFollowupController`.
  - R02 asked for a call chain, and this is not one.
- The Ask control's state during S1.4 to S1.6 is unstated. Item 20 says only "Ask button (wired in S1.7)". Is it hidden or disabled? A visible inert button ships under the flag after S1.6, and E0 runs I1 only. The `ask_clicked` event has no emitter.
- Inconsistency: line 549 says "E5-1 and E5-2 require O14". The protocol says E5-1 has "no dependency on O14" (`experiment_protocol.md:176`). ADR-6 says S1.1-S1.5 are independent of O14, while the design says S1.1-S1.6.
- The Ask question builder (`figure-text.ts`, S1.3) uses `<unit label>`, which is undefined.

**F13. The test plan does not cover the acceptance spec's Auto IDs, and fixtures are under-specified (lines 521-551; item 30)**
- Acceptance IDs with no test case in the plan:
  - SEC-9 layout snapshots per preset (no `figure-layout` test file exists in the plan)
  - SEC-10 and SEC-11 source-token and type tests
  - SEC-13 source-token test
  - SEC-8 "5 MB item costs no validation time"
  - A11Y-1 numbers in SVG equal numbers in text
  - A11Y-2, A11Y-3 (role, aria-live), A11Y-4 (CSS has no transition)
  - A11Y-9 focus
  - SEC-5 "the helper refuses an invalid plan" (`figure_seed.py` has no test at all)
  - "lesson timeline and narration inputs identical with flag on and off"
- T-V01 to T-V20 are said to be "one fixture per rule and reason code" but are not enumerated. There are 17 reason codes in the table. `flag_off`, `chunk_load_failed` and `render_error` exist only in the browser, so "each has a fixture in both languages" (line 418) is wrong for them.
- `verify_failed` (text-number disagreement) cannot be raised by Python. Python has no calculators and no text generator.
- The shared fixture schema (case name, message content, metadata, expected code) is not given. Because `unit_hash` depends on the content, every case needs the message text.
- T-P01 needs authored lessons (O11) but has no step, no file, and is not in any exit check.
- `tests/fixtures/lesson_figure_numbers.json` is "generated by item 7", but no command and no drift test is named. The repo's pattern for the existing units fixture is in `tests/capabilities/test_lesson_units.py:19` and `web/tests/lesson-units.test.ts:17`.
- T-N06 does not say which presets the 20 perturbations apply to, or whether a skipped relu perturbation is replaced.
- E4/E5 cases are listed as "figure-view.spec.tsx, e2e". The split between vitest and Playwright is not fixed, which matters for S1.6's exit check.

**F14. Cross-file inconsistency: E2 prompts and the digit rule need vocabulary the appendix does not define**
- E2 P2 requires `mlp_backprop_v1` with "model-supplied weights, inputs and target within bounds" (`experiment_protocol.md:191`). Appendix A has only `preset`, with presets as code constants. The relu kink rule says "the validator rejects a preset", which is vacuous for a fixed enumeration. P2 cannot be expressed in `fig1`, and G2 would need a vocabulary change not in S1.2.
- ADR-4 says labels and captions in `process_flow_v1` and `circle_parts_v1` may carry digits. The appendix says the digit rule applies to "calculator templates only" and exempts only `process_flow_v1`. `circle_parts_v1` has a calculator (item 15).

### Nit

- **F15. ADR-3 "Size" (line 92) still promises enforcement "at the store boundary".** The plan says "No change: ... the store", and SEC-8 says write (the helper) plus a render guard. R27's row is only partly resolved.
- **F16. Step table versus authorization.**
  - G1 authorizes S1.1-S1.6 and S1.7 after O14 (lines 366, 120; protocol line 129). S1.8 has no authorization.
  - S1.1's row says "config spec", but item 11 tags all specs [S1.8].
  - `i18n:check` and `architecture:check` appear only in S1.8, although S1.2-S1.4 add lib files and six locales. A phase can leave the repo failing those checks.
  - "The chunk builds" has no command.
- **F17. Reuse notes.**
  - `svg-theme.css` is imported as `./svg-theme.css` inside `web/components/visualize/`. The plan gives no path.
  - `.dt-svg-root .node` carries `transition: opacity` (`svg-theme.css:100-102`). A11Y-4 tests only `figure-view.css`.
  - `.dt-svg-root text` forces `dominant-baseline: central` and 14px roles.
  - The plan should say which classes `FigureView` uses (`.t`, `.th`, `.box`, `.arr`, `c-*`) and that it avoids `.node`.
- **F18. `rank` in `process_flow_v1`.** It is an author-supplied column index. It could be derived by longest-path layering, which would delete the rank field and two validator rules ("no edge within a rank", "no edge from higher to lower"). It stays a coordinate-like field under SEC-2.
- **F19. Smaller mismatches.**
  - The walkthrough keys the pointer by `(session_id, message_id, unit_id, unit_hash, figure_id)`. ADR-5 and the plan omit `session_id`.
  - The acceptance spec cites `ExplanationContext.tsx:29-32` for the snapshot's `epoch` and `jobId`. That file has only `useOptionalExplanationCoordinator` at `:21`. The plan never says `FigureView` calls it, yet the correlation fields in the events need it.
  - `VisualizeConfigPanel.tsx` is cited without its directory (`web/components/visualize/`).
  - The static mount stub's cheap "is there a record for this unit" pre-check is not defined.

## The 15 claims

| # | Claim | Verdict | Evidence |
| --- | --- | --- | --- |
| 1 | Lesson turns own no tools; `augment_kwargs` no-op | Held | `loop.py:40` (`owned_tools = ()`), `:87-94` returns kwargs |
| 2 | Prose around a lesson tool round is published; no discard policy | Held | `agent_loop.py:750-762`. `loop.py` has no `tool_round_output_policy`. Other implementers found at `visualizers/loop_capability.py:109`, `partner_group/capability.py:122`, `course_study/capability.py:422` (search was cut short, so not proven exhaustive) |
| 3 | Units stamped at insert from final text; cancel path; id format | Held | `executor.py:1184-1204`, `:1390-1411`; `units.py:69-75`. `lesson_units_metadata` returns units without a hash field, so the validator must hash `content[start:end]` |
| 4 | Metadata returned unchanged and untruncated; no other route drops it | Held | `sqlite_store.py:2346-2364` (no size check), `:2794-2814`; `event_preview.py:14-15` (events only); `sessions.py:547-558` returns an untyped dict and only pops `provider_response_state` and `model_turn` (`provider_response_state.py:21`). Only UPDATEs are at `:521,:2715` (both `parent_message_id`) |
| 5 | Selection Tutor whitelist; grounding; tutor tool-free | Held | `_turn_runtime_shared.py:1195-1225,1307-1322`; `request_preparer.py:181-192,674-696` |
| 6 | Coordinator disabled when audio off; target kinds; interrupt/return; completion; nothing requires editing it | Held | `explanation.ts:314-315`, `:211-215`, `:274-293`, `:464-472`; `explanation-types.ts:6-13`. No finding needs a coordinator edit |
| 7 | Speech playback exposes start, end, error, stop only | Held | `speech-playback.ts:7-11` |
| 8 | Two places copy `lesson_units`; whether a third exists | Held (two copy files). No third copy file | `ChatStateAdapter.tsx:357,1370-1384,2108-2110,2308-2323` (several sites); `QuizFollowupContext.tsx:65,502,852,976`; grep of `web/components`, `hooks`, `app` found only the consumer `components/quiz/QuizFollowupTabBody.tsx:611-620`. Plan paths are wrong (F1) |
| 9 | `LessonUnits` mount point, boundary, fallback | Held with consequences | `UnitsBoundary` `:72-86`, `WholeMessage` `:145`, wrapper `:184-206`; key handler `:156` ignores non-self targets; selection host test sees the figure as inside the unit (F9, F10) |
| 10 | Flag defaults and stale docs | Held, partly | `runtime_settings.py:44-52` true; stale docstring `:1548`; `sessions.py:47-54`; `session-api.ts:32-37,44-58`. The plan's new docstring is itself wrong for `figures` (F3) |
| 11 | Visualizer registry exposure; standalone validator is not a second protocol | Held | `registry.py:72-80` has no `agentic` filter; `visualizers.py:39-44`; `readiness.py:566,992`; `VisualizeConfigPanel.tsx:70-83`; `protocol.py:136` takes a raw string. `fig1` is not a general protocol. ADR-2 holds |
| 12 | Route budget mechanism | Partly held | `route_budgets.mjs:100-116` counts only `<script src>` chunks in the route's served HTML; rounding to whole KB `:156-158`. A `next/dynamic({ssr:false})` chunk is not in that HTML, which supports "probably not counted" (inferred), so `[U]` still stands |
| 13 | Checkpoint strictness; silent read failure | Held | `learning_experience.py:24,37-38,117-129`; `learning_mode.py:69-76` returns `None` on `ValidationError` |
| 14 | e2e fixture stack capabilities | Held, with plan errors | `turn_fixture.py:58-79,137-184` (text only, `tool_calls=None`); `explainer-server.py:201-216` seeds settings only; env is built in `e2e-fixture-stack.mjs:84-99` (F4) |
| 15 | Unit-test and layering gates | Partly held | `package.json` has `test:unit`, `test:node`, `typecheck`, `lint`, `architecture:check`, `contracts:check`, `i18n:check`, `perf:check`. `.dependency-cruiser.cjs` forbids `lib → app/components/context` (`:30-35`). `i18n_audit.mjs` scans `lib` and literal `t()` keys only, with `fr`/`uk` floors and `pl` picked up from the locale directory. `.importlinter` has no rule against the proposed modules. `contracts:check` does not check backend drift (F2) |

## Revision 2 specifics

- **Pinned hand values for `p111_sigmoid` re-computed.** zh=0.4, ah=0.598688→0.599, zo=-0.359213→-0.359, ao=0.411139→0.411, L=0.022290→0.022, do=0.051117→0.051, gw2=0.030603→0.031, dh=-0.007369→-0.007, gw1=-0.003685→-0.004, nw1=0.801842→0.802, nw2=-0.615301→-0.615. All eleven match. The `p221_relu` pre-activations are 0.5 and 0.1, which satisfy the kink rule. The 1e-3 tolerance is loose for the tiny gradients but consistent.
- **Sample-size arithmetic.** n≈49 for one comparison (0.4 d_z, α 0.05, power 0.80) and n≈60 for two comparisons at α 0.025 both hold. Power at n=60 for d_z 0.5 is about 0.95. The smaller-n table also checks out.
- **Owner overrides.**
  - Ask: the design does not silently pick a mechanism (items 28 and 29 both present), does not defer Ask, and `figure-text.ts` builds the question text independent of the mechanism. S1.1 to S1.6 have no code dependency on O14, with the F12 caveats (inert Ask control, E5-1 mismatch).
  - Flag: `lesson_experience.figures` (default false) is built in S1.1, not dropped.
  - Registration points verified: the defaults dict, env tuple, `LessonExperienceFlags`, `session-api.ts`, `openapi.json`. `settings_profile.py:51` lists the group only, so no change there.

## Previous review's three Blockers, and traceability rows that do not resolve

| Finding | Verdict | Why |
| --- | --- | --- |
| R01 attach path | Resolved on paper, partly in practice | ADR-3 lines 84-86 and SEC-5 name the helper and drop `message_id`/`session_id`. The helper's contract is incomplete (F4) |
| R02 Ask path | Partly | Contract fixed in ADR-6 and the mechanism is an open gate (as decided). Option 2 cannot satisfy that contract and Option 1's chain is incomplete (F12) |
| R03 validator signature and hash | Signature resolved | `validate_lesson_figures(metadata, message_content)`. The author's contest holds: the web does export a synchronous `unitHash` (`lesson-units.ts:126`). Unresolved: check order and which text is hashed (F5) |

Other "applied" rows whose cited text does not fully resolve them:
- **R04**: wrong paths and omitted sites (F1).
- **R05**: selection exclusion has no mechanism (F10).
- **R17**: the file list misses the env line, the stub, and tests for the seeding helper, layout and text (F4, F9, F13).
- **R19**: T-V cases are not enumerated (F13).
- **R20**: preference `off` is unreachable (F11).
- **R21**: appendix gaps (F6, F7, F8).
- **R27**: ADR-3 still says "store boundary" (F15).
- **R34**: the `[U]` for the export script is answerable and the path is wrong (F2).

## Owner challenge questions I answered

- **Q4, reuse of existing visualization machinery.** ADR-2's reasons check out against the code. The registry validator takes a raw string and has no access to the message text or row identity. `public_catalog` lists every installed plugin, so a registered figure plugin would appear in the Render Mode UI. `fig1` is a lesson-owned, closed vocabulary rather than a general second protocol. It reuses `svg-theme.css`, the `lu1` hash and unit helpers, and the existing fixture pattern. I found no missed existing helper that would shrink the plan. F17 lists the CSS classes to use and avoid.
- **Q5, unnecessary agents, state or persistence.** None found. It uses one metadata key, one sessionStorage pointer, one localStorage preference and one validator pair. The preference store needs to be shared (F11).
- **Q8, enforceability.** Many Auto IDs have no planned test (F13). SEC-10/11/13 source-token tests and A11Y tests are not in the test table.
- **Q9, Claim 3 smuggled in.** No operation log, executor, board target, revision counter, canvas dependency or freehand requirement appears in the Detailed Plan. The remaining coordinate-like field is `rank` (F18).
- **Q3, templates.** A reading of the three templates: `mlp_backprop_v1` is capped at `[3,3,1]` and its layout would put overlapping labels in every preset except `p111` (F8). The deferral of a flexible graph rests on build cost, as ADR-4 states honestly.
- **Q6, interruption and replay.** I checked the figure only against the coordinator code (claim 6). Nothing in the plan requires coordinator edits.

## What rests only on design text or inference

- F9 (Next's behaviour on a rejected `dynamic()` import) is inferred.
- F11 and the E0 launcher interface rest on the design text.
- F12's analysis of Option 2 rests on the design text plus the code at `ChatWorkspace.tsx:716-761`.
- F13 is a comparison of two documents.
- F8's collision result is arithmetic from the plan's own formulas, not a rendered check.
- The remaining findings (F1-F6, F10, F14, F15) were verified by reading the cited code.
