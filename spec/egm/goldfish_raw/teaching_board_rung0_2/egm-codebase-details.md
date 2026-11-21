<!-- Raw Goldfish report. Reviewer: egm-codebase-details. Task id (agentId): a3e12867da99fc011. Status: completed. Range DetailedRange 280-367. Standard implementation-readiness-standard.md. Persona note: reviewer reports reading agents\codebase_details.md. Read receipts are at the end of the report. Written verbatim by the synthesizer (hand-back indentation removed). -->

# Codebase Details review: DetailedRange (lines 280 to 367)

**Target:** `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md`
**Standard:** implementation-readiness-standard.md (zero-decision rule, phasing and checkpoints, target scope, actionable steps, test plan)
**Verdict on the range:** it does not meet the standard.
- Three items contradict the code (F1, F2, F8).
- Several steps leave design choices to the implementer.
- The file list omits files that must change.
- There is no phasing inside S1.

Only line 172 of the FeatureRange was checked, as context, because item 4 cites `tool.py:125-127`.

Evidence is tagged **[code]** (I read it at a path:line) or **[inferred]**.

## Findings

### F1. Blocker. Item 3, line 293. `validate_lesson_figures(metadata, units)` cannot check `unit_hash` or `source_revision`
- **Problem.**
  - The text says the function "checks the record against stored units (`unit_hash`, `source_revision`)".
  - A stored unit has no hash and no content. The `units` argument cannot supply either value.
  - Both values depend on the message text.
- **Evidence [code].**
  - `deeptutor/capabilities/lesson/units.py:225-245`: a unit is `{id, start, end, kind}` only. The unit hash is computed from the text by `unit_hash()` (`:69-71`). The id is `ordinal-hash[:8]` (`:74-75`).
  - `source_revision` is the sha256 of the whole message content. See `deeptutor/services/session/turns/narration.py:100` and `web/features/chat/controllers/LittleAvenExplanation.ts:284`.
- **Web side, same gap [code].**
  - `unitHash` is synchronous and exported (`web/lib/lesson-units.ts:126`).
  - `sha256Hex` (`:79`) is not exported.
  - The only exported sha256 is `web/lib/narration-audio.ts:3-7`. It is async and uses `crypto.subtle`, which exists only in secure contexts. The free-tier VM may serve plain http.
  - The plan does not say how `lesson-figures.ts` computes `source_revision` synchronously inside the render path. The `LessonUnits` memo is synchronous.
- **Recommendation.**
  - Give the real signature: `validate_lesson_figures(metadata, message_content)`. State that it recomputes units with `lesson_units_metadata` or `unit_hash`.
  - For the web, either list `web/lib/lesson-units.ts` as Modify (export `sha256Hex` or add a `contentRevision` helper), or drop `source_revision` and bind on `unit_hash` only.
  - If the async path is kept, state the insecure-context behavior.

### F2. Blocker. Item 18, lines 325-326. The "Ask about this" wiring is deferred to the implementer and does not fit the cited pattern
- **Problem.** The step reads "exact attachment point is decided during implementation". That is a decision left to the implementer.
- **Why the cited pattern does not fit [code].**
  - `SelectionLearningLayer.run` (`SelectionLearningLayer.tsx:150-199`) needs a DOM-selection object.
  - It calls `panel.prepareSelectionTutorTab(target.selection, language)`. That function needs `viewerPanelRef` and `controller` from `ChatWorkspace` (`SessionViewerPanel.tsx:834-866`).
  - It returns `unsupported` unless the `explorations` capability and `grounded_exploration_anchors` are on (`:840`).
  - The sent `content` is the translated action text `t(SELECTION_ACTION_REQUESTS[action])` (`SelectionLearningLayer.tsx:195`). A figure question needs custom content.
  - `FigureView` sits under `LessonUnits`, inside `ChatMessageList`. It cannot reach `viewerPanelRef` or `controller`. A prop or callback chain like `onExploreUnit` is needed. None is listed.
- **Server constraints [code].**
  - `_resolve_selection_tutor_context` (`_turn_runtime_shared.py:1364`) rejects any `selected_text` that is not found in the authoritative source message.
  - The tab key is `selectionTutorKey(selectedText, parent, messageId, unitId)` (`web/lib/selection-tutor.ts:53-66`).
  - So ADR-6's `selected_text` rule (use the unit text or its first sentence) makes every figure ask in a unit share one tab and thread with ordinary text selections of the same passage.
  - `findExplorationForSelection` reuses that thread. The plan does not say whether this is intended.
- **Recommendation.** State all of these:
  - The prop chain (see F5).
  - The exact `selected_text` value.
  - Whether to use a figure-specific tab key.
  - The learner-message `content`.
  - What the button does when capabilities are off (disable it with a reason, as the existing explore button does).

### F3. Major. Items 12, 13 and 18. The file list omits files and sites on the path from the flag and metadata to `FigureView`
- **Problem.** The web file list is incomplete. A fresh engineer would not find these.
- **Evidence [code].**
  - **Flag state.** The flag lives in `ChatWorkspace.tsx:374` (`lessonReaderFlag`). `lessonReader` is derived at `:418` and passed at `:2861`.
  - **`ChatMessageList.tsx`.**
    - Props are declared at `:691`, `:719`, `:2074` and `:2151`.
    - The pass-through is at `:2513`.
    - `renderLessonUnits` is at `:949-970`. Neither `ChatWorkspace.tsx` nor `ChatMessageList.tsx` is in the plan.
  - **`ChatStateAdapter.tsx`.**
    - The message type at `:356-357` needs a new field.
    - The reducer at `:1370-1384` is the live DONE path.
    - History load is at `:2108-2111`. The plan names this one.
    - The DONE metadata type is at `:2308-2323`.
  - **`LessonUnitsProps`** (`LessonUnits.tsx:29-48`) has no figure, flag or preference props. Item 12 says "gated by flag, reader, explorations and display preference" but gives no prop names.
  - **`playwright.config.ts`.** A new `*.audit.ts` is not matched by any dedicated project. It falls into `ui-audit` (`web/playwright.config.ts:22-32`), which expects a live server. `web/scripts/e2e-fixture-stack.mjs:206` hardcodes `--project=explainer-journeys` or `lesson-journeys`. Item 24 and the E2E bullet in the Verification Plan ("plus the new figure journeys") need a new project or a fixture-stack change. Neither is listed.
  - **`web/contracts/schema/openapi.json`** (see F7).
- **Other mount sites.** `QuizFollowupTabBody.tsx:611-620` is a second `LessonUnits` mount. It is for Little Aven threads and is guarded by `lessonReader && message.lessonUnits`.
- **Recommendation.** Add the missing files with per-file edits. Name the new prop on `LessonUnitsProps`. Say whether `QuizFollowupTabBody.tsx` is in scope (probably not).

### F4. Major. Item 13, line 315. Copying `lesson_figures` in `QuizFollowupContext.tsx` has no consumer
- **Problem.** [inferred, from code] Figures attach to lesson-turn messages in the main chat. `QuizFollowupContext.tsx:976` copies metadata for Little Aven thread messages.
- **Evidence [code].**
  - Tutor replies get `lesson_units` through `lesson_units_for_insert(..., tutor=True)` (`executor.py:1185-1189`).
  - Nothing in the plan ever writes `lesson_figures` onto a tutor reply.
- **Recommendation.** Drop `QuizFollowupContext.tsx` from item 13 unless a figure can appear in a thread. If it stays, name the consumer.
- **Related.** The brief's "third copy place" is not a copy of `lesson_units` from metadata. It is the type, props and flag chain in F3.

### F5. Major. Items 4 and 21, lines 294-295 and 335. The `figure_plan` registry entry has no runtime consumer and creates a user-visible surface
- **The plan's open question is answerable from code.**
  - `VisualizerRegistry.public_catalog()` (`registry.py:72-80`) does not filter by `agentic`.
  - `/api/visualizers` returns it (`api/routers/visualizers.py:41-44`).
  - `readiness.py:991-995` and `visualizer_rows` (`:541-580`) emit a `visualizer.figure_plan` row for every catalog entry. The row reads `enabled_verified` and is shown in settings.
- **Existing precedent.** `manim_video` and `manim_image` are already non-agentic and listed.
- **Disabling the plugin.**
  - A core plugin cannot be uninstalled but can be disabled (`registry.py:82-87`, `:100-101`).
  - `registry.get()` then returns `None`.
  - If any code validates through `registry.get("figure_plan")`, an admin toggle in settings silently kills figures.
- **No S1 caller.** In S1 nothing calls `plugin.validate_payload` or the registry for this plugin. The envelope builder is inline in `SubmitVisualizationTool.execute` (`tool.py:114-134`). It is not a reusable function. The only callers are tests and the fixture seeder.
- **Manifest contract.** The manifest has required fields (`protocol.py:28-47`): `prompt` min_length 1, `description`, `payload_format` and others. `PayloadValidator` takes a raw `str` and returns `(ok, data, err)` (`:124`). The plan's `validate_lesson_figures(metadata, units)` is a different signature. The plan names no adapter.
- **Recommendation.**
  - Replace the conditional "if the catalog lists non-agentic entries and that is unwanted, add a manifest filter" with a decision.
  - Smallest option: do not register the plugin in S1. Reuse only `VisualizationEnvelope` and `VisualizationPresentation` from `protocol.py`. Add the registry entry when a live producer exists (gate O2).
  - Otherwise state: the filter is required or not; validate by direct import, not `registry.get`; the adapter signature; and the test that settings and readiness still pass.
- **Owner question 4.** The reuse claim is thin. Only the envelope shape and manifest vocabulary are reused. The registry and tool path would sit unused in Rungs 1 and 2.

### F6. Major. Item 3, line 293. The validator rule list is shorter than the data-model limits
- **Problem.** The list reads "id uniqueness and references, step references, digit rule, charset, layer bounds, calculator parameter bounds, template and preset allow-lists". The data model (lines 163-174) also fixes limits the validator must enforce:
  - 16 KiB payload.
  - At most 24 nodes, 48 edges, 8 steps and at least 2 steps.
  - At most 3 figures per message and 1 per unit.
  - Label length of 24 and caption length of 140.
  - The node id regex.
  - No control or bidirectional override characters.
  - Title and alt-text limits.
  - The soft warning of 4 elements per step.
  - Unknown-key handling.
- **Line 172 (context) mismatches the code [code].**
  - It lists `alt_text`, `title` as "<= 160 and <= 2000".
  - `tool.py:125-127` truncates title at 160, description at 1000 and alt_text at 2000.
  - Read in order, the row gives alt_text 160 and title 2000, which is reversed.
  - Those are tool-side truncations. A seeded envelope never passes through the tool. The `figure_plan` validator must enforce them.
- **Recommendation.** Enumerate every rule for `figure_plan.py` and the reason code each produces. Fix line 172.

### F7. Major. Item 15, lines 319-320. `npm run contracts:generate` will not pick up the new `figures` field
- **Evidence [code].**
  - `web/scripts/generate-contracts.mjs:15-27` generates `api.ts` from the committed `web/contracts/schema/openapi.json`. It does not export OpenAPI from FastAPI.
  - That schema contains `LessonExperienceFlags` (`openapi.json:5666-5704`, `:10331`).
  - Adding `figures: bool` in `sessions.py` changes nothing in `api.ts` until `openapi.json` is edited or re-exported.
  - Neither `openapi.json` nor the way to refresh it appears in the plan.
- **Mitigating fact [code].** `web/lib/session-api.ts:45-58` reads the raw JSON by hand and does not use the generated type. So the step is harmless but wrong as written.
- **Also missing.**
  - `spec/backend/api-contracts.md:88` mentions `lesson_experience`.
  - `spec/web/contracts.md:70` documents `openapi.json`.
- **Recommendation.** Either add `web/contracts/schema/openapi.json` as Modify with the exact edit or generation command, or delete item 15 and say the generated type is deliberately left unchanged.

### F8. Major. Item 24, lines 340-341. The E2E seeding mechanism is left as "or"
- **Problem.** The step reads "modify `explainer-server.py` or `e2e-fixture-stack.mjs`" and "at the store or fixture-server level". That leaves the design choice to the implementer.
- **Facts the plan does not address [code].**
  - The explainer server is Quiet and TTS specific. It requires `DEEPTUTOR_LESSON_INTERACTIVE=0` and a nonce (`explainer-server.py:69-82`). It only registers `SCRIPTS["explainer-two-concepts"]`, which is about recursion.
  - The default fixture's canned lessons are recursion scripts (`deeptutor/testing/turn_fixture.py:58-79`).
  - A backpropagation lesson needs a new `SCRIPTS` entry in `deeptutor/testing/turn_fixture.py`. That file is not in the list.
  - The seeded unit hash needs the final stored text. Seeding must happen after the turn stores the message, or must compute the hash itself.
  - `lesson_figures` must be seeded onto the stored assistant row.
  - The flag must be enabled in the fixture stack via `DEEPTUTOR_LESSON_FIGURES` or system settings. The plan does not say how.
- **Scripted tool results.** Confirmed absent: `tool_calls=None` at `turn_fixture.py:137,184`.
- **Recommendation.** Pick one seeding path. Name the SCRIPTS key, the lesson text, the code that computes `unit_id` and `unit_hash`, the flag env var and the Playwright project.

### F9. Major. Lines 282 and 284-352. No phasing and no per-phase checkpoints
- **Problem.**
  - The plan labels slices (S1, S2, S3) but S1 holds roughly 27 items with no order.
  - It does not say what is buildable and testable after each step.
  - Example: the backend flag, the plan validator, the web validator, the figure component and the wiring each can land alone. The plan does not sequence them.
- **Recommendation.** Split S1 into ordered steps. For example:
  1. flag, capability and contract.
  2. validator and fixtures (Python and TS parity).
  3. calculators, layout and text.
  4. `FigureView` (not mounted).
  5. mount and prop chain.
  6. Ask wiring.
  7. e2e and spec updates.
  8. For each, give the exit check.

### F10. Major. Items 19-23, lines 330-339 and 363. The test plan is a list of categories, not cases
- **Problem.** The standard requires specific cases. The plan gives topic lists such as "Fixture parity, verifier rejection of corruptions". It names no inputs, expected reason codes or expected numbers.
- **Missing, and cheap to state.**
  - The expected values for the backprop presets.
  - Which corruption cases exist.
  - How the expected values reach the TS tests. Item 20 is Python only; the TS tests cannot import it. Something must emit JSON, and the plan names no generator.
  - Stale-flag coverage.
  - The registry test.
- **File conventions [code, as planned].** `tsconfig.node-tests.json` compiles `tests/**/*.ts` and `run-node-tests.mjs` runs `*.test.js`. So `.test.ts` for node and `.spec.tsx` for vitest is consistent with the repo.
- **Recommendation.** Add a table: test id, input, expected reason code or value.

### F11. Major. Item 11, lines 311-312. The "complete" display mode (Arm B) has no specified behavior
- **Problem.** The `FigureView` description covers the stepper only. The preference hook (item 16) has three values: `off | complete | stepwise`. The plan does not say what `complete` renders:
  - Whether all steps are shown at once.
  - Whether the step list or captions are shown.
  - What highlight state it has.
  - Whether Ask works.
- **Why it matters.** Arm B versus Arm C is the Claim 2 contrast, so this must be pre-decided.
- **Recommendation.** One paragraph on the `complete` render path and its tests.

### F12. Major. Items 11-12 and verification line 359. Route budget is not handled by the plan
- **Evidence [code].**
  - `web/scripts/route_budgets.mjs:100-108` sums only `<script src>` chunks found in server HTML.
  - `:13-14` sets `/chat` and `/chat/[sessionId]` at 1020 KB.
- **[inferred]** A `next/dynamic({ssr:false})` chunk is probably not counted. The lazily loaded `FigureView` is therefore invisible to the check.
- **Static imports are counted.** `lesson-figures.ts`, imported by `ChatStateAdapter.tsx` and `LessonUnits.tsx`, and the figure wrapper added to `LessonUnits.tsx` are not lazy. They count against a route the design says is at its ceiling.
- **Recommendation.**
  - State which modules must stay out of the static graph. Candidates: calculators, layout, text, the verifier.
  - State what happens if `perf:check` fails, since raising a budget is an owner decision.

### F13. Nit. Item 1, line 289. The docstring replacement text is not given
- **Evidence [code].**
  - Defaults are in `runtime_settings.py:44-52`.
  - The docstring at `:1548` says "all off by default". It is wrong today and still wrong after adding a default-false key.
  - The plan says to correct it but gives no text.
- **Related fixes.** `spec/backend/services/config.md:240` is confirmed stale (all four keys False; it also contradicts `:5`).
- **Recommendation.** Give the sentence, for example "all default on except `figures`".

### F14. Nit. Item 17, line 324 and the item 10 text builder. The language of the ask question and step text is unspecified
- **Evidence [code].** `web/scripts/i18n_audit.mjs:53-55` scans `lib/` too. The ADR-6 form `Figure in <unit label>, step <n> of <N> ...` is built in `figure-text.ts`.
- **Recommendation.** Say whether this text is English-fixed or goes through `t()`, with the key names. The tutor may reply in a different language from the learner's UI.

### F15. Nit. Line 357. The verification commands lean on "per memory"
- **Problem.** The note "the system Python lacks runtime dependencies, per memory" and the line 360 note about "full suite flaky under memory pressure on this machine" cite a private source. A fresh engineer cannot verify them.
- **Recommendation.** Restate as repository facts, or drop them from the plan.

### F16. Nit. Labels
- Items carrying `[V*]` that I re-read and confirmed:
  - `sessions.py:47-54`.
  - `session-api.ts:32-37,44-58`.
  - `LessonUnits.tsx:198-206`.
  - `turn_fixture.py:137,184`.
  - `config.md:240`.
  - The runtime_settings "automatic normalization" claim at `runtime_settings.py:1415-1418` and `:1550`.
  - These could be `[V]`.
- **Item 4.** The `[V*]` on "catalog" is no longer unverified (F5).
- **AGENT.md:20.** The reference is correct.

## The 15 claims I re-checked

| # | Result | Evidence |
| --- | --- | --- |
| 1 | Held | `loop.py:40` `owned_tools=()`. `:87-94` `augment_kwargs` returns kwargs unchanged. |
| 2 | Held | `agent_loop.py:750-762` publishes unless the policy says "discard". Only `partner_group`, `course_study` and `visualizers/loop_capability.py` define the hook. The lesson loop does not. Refinement: the visualizer loop capability already discards tool-round prose (`loop_capability.py:109-116`). The corruption risk concerns mounting `submit_visualization` inside a lesson turn. |
| 3 | Held | `executor.py:1184-1204` (insert) and `:1390-1411` (cancel path). `units.py:69-75` id format. Plan item 5 "no change" is consistent. |
| 4 | Held for SQLite and mostly otherwise | `_serialize_message` (`sqlite_store.py:2794-2814`) returns `_json_loads(metadata_json)` untouched. `redact_private_message_metadata` pops only `provider_response_state` and `model_turn` (`provider_response_state.py:21,111-118`). `event_preview.py:14-15` caps are on events. I grepped `sessions.py` for key-dropping and found none. I did not read PocketBase or every web adapter. |
| 5 | Held | Whitelist at `_turn_runtime_shared.py:1195-1225`. Grounding at `:1307-1322`, enforced at `:1364`. Not re-checked: the "tutor turns are tool-free" claim. |
| 6 | Partly checked | The coordinator ignores events when audio is off (`explanation.ts:314-315`). Whole-delivery completion at `:464-473`. Nothing in the plan edits these files. Target kinds and interrupt/return code not re-read. |
| 7 | Held | `speech-playback.ts:6-11` shows `onStarted`, `onEnded`, `onError`, `onStopped` only. |
| 8 | Held, but incomplete | Two `lesson_units` metadata copies exist (`ChatStateAdapter.tsx:2108`, `QuizFollowupContext.tsx:976`). Further touch points are in F3. |
| 9 | Held | `UnitsBoundary` (`LessonUnits.tsx:72-86`) falls back to `WholeMessage` for the whole message. A figure needs its own boundary. If units do not render (`:145`), no figure or "Figure unavailable" note appears and the plan does not say so. |
| 10 | Held | `runtime_settings.py:44-52` all True. `:1548` docstring "all off". `LessonExperienceFlags` (`sessions.py:47-54`) lacks `figures`. `session-api.ts:32-37,44-58` whitelist. Env override tuple at `:955-963`. |
| 11 | Held with caveats | See F5. `figure_plan` is registrable (`agentic=False`, `native_renderer`, `payload_kind="json"`). It is absent from `prompt_catalog` (`registry.py:59-60,125-130`). It is listed in the public catalog and readiness. `VisualizerManifest` is `extra="forbid"` (`protocol.py:26`). |
| 12 | Mechanism verified | `route_budgets.mjs:100-108`. Whether a `next/dynamic` chunk counts is inferred (probably not). See F12. |
| 13 | Held | `LearningExperienceDraft` forbids extra fields, `v` is `Literal[1]`, 64 KiB (`learning_experience.py:24,37-38,117-129`). `_checkpoint` returns `None` on `ValidationError`, `TypeError` or `ValueError` (`learning_mode.py:69-76`). |
| 14 | Held | No scripted tool result (`turn_fixture.py:137,184`). The explainer fixture is Quiet and TTS specific (F8). |
| 15 | Held | `dependency-cruiser` rules: lib may not import app, components or context. `architecture:check` scans `hooks` and `lib`. `.importlinter` is unaffected. `scripts/check_architecture.py` exists. `i18n_audit.mjs` scans `lib`, `components`, `features`, `hooks`, `shared`. Package scripts exist. |

## Owner challenge questions I addressed

- **Q4 (reuse of visualizer machinery).** Partly. Only the envelope shape and manifest vocabulary are reused. The registry and tool path would be unused in Rungs 1 and 2. Registering a plugin with no consumer adds a settings toggle and readiness row (F5). ADR-2's "second protocol" concern is a lower risk than "dead registration".
- **Q5 (unnecessary state or persistence).**
  - The plan adds no new agent, table or checkpoint field. That held.
  - Items it could drop or merge:
    - The registry plugin in S1 (F5).
    - The `QuizFollowupContext` copy (F4).
    - The duplicated Python and TS validators are intentional, with a shared fixture.
  - Hidden state: `sessionStorage` pointer, `localStorage` preference. The preference doubles as the study arm switch. A participant can change it unless the harness locks it [inferred].
- **Q8 (enforceability), the part in my range.**
  - Mechanisms are in `figure_plan.py` and `lesson-figures.ts`. The rule list is incomplete (F6).
  - The tests are categories, not cases (F10).
  - "Validate on write" has no production caller in S1. The executor is unchanged, so only the seeder and tests call it. "Validate on write" is therefore a test-time property in S1.
- **Q9 (Excalidraw smuggled in).** Not found in my range.
  - No canvas dependency (`package.json` unchanged).
  - Layout takes no coordinates (item 9).
  - No operation log, board executor, revision counter or target kind.
  - Element ids are string identifiers.
  - Item 18 uses only the existing tutor path.
- **Others.** Q1 to Q3, Q6 and Q7 are outside the DetailedRange. I did not answer them.

## Additional checks inside the range

- **No code.** Held. The range has file lists and no production code.
- **Create / Modify / Delete labels.** Items 1-24 are labeled. Item 25 is "(no change)". Item 26 is outside the repo. Item 27 is Modify. Item 21 mentions `test_registry_and_tool.py` (extension) but does not list it as its own Modify target.
- **Authorization boundary.** Line 282 states "not authorized". No live model, install or commit is requested in this range. Item 26 (study harness) is scratch code outside the repo. Consistent with the brief.
- **Plain English.** No promotional wording found in the range.
- **Spec files named exist.** Verified: `domain-visualizers.md`, `api-visualizers.md`, `capabilities-lesson.md`, `api-sessions.md`, `services/config.md`, `services/session-stores.md`, and the four `spec/web` files.

## Read receipts (files I read)

**Design and persona**
- `...\agents\codebase_details.md` (persona)
- `...\resources\document_standards\implementation-readiness-standard.md`
- `...\spec\egm\teaching_board_rung0_2\review_brief.md`
- `...\spec\egm\design_draft_teaching_board_rung0_2.md` (whole file)
- `...\teaching_board_rung0_2\adr_lesson_figures.md` (ADR-6 and binding lines by grep)
- `...\experiment_protocol.md` (lines 1-60)

**Backend**
- `deeptutor/capabilities/lesson/loop.py`
- `deeptutor/capabilities/lesson/units.py` (grep and lines 225-245)
- `deeptutor/visualizers/builtin.py`, `protocol.py`, `registry.py`, `tool.py`, `loop_capability.py`
- `deeptutor/api/routers/sessions.py` (lines 40-115), `api/routers/visualizers.py` (lines 100-145)
- `deeptutor/services/config/runtime_settings.py` (lines 35-65, 948-970, 1385-1425, 1530-1570), `readiness.py` (lines 541-580, 885-1000), `settings_profile.py` (lines 35-75)
- `deeptutor/services/session/sqlite_store.py` (grep, lines 2790-2818), `event_preview.py`, `provider_response_state.py` (grep)
- `deeptutor/services/session/_turn_runtime_shared.py` (lines 1185-1375)
- `deeptutor/services/session/selection_actions.py`, `learning_experience.py` (lines 15-130), `learning_mode.py` (lines 55-90)
- `deeptutor/services/session/turns/executor.py` (lines 1175-1215, 1380-1420)
- `deeptutor/agents/loop/agent_loop.py` (lines 735-775)
- `deeptutor/testing/turn_fixture.py` (lines 55-130, plus grep)
- `scripts/check_architecture.py` (head), `.importlinter`
- `tests/visualizers/test_registry_and_tool.py` (grep), `tests/capabilities/test_narration_prompt_boundary.py` (grep), `tests/fixtures/lesson_units_cases.json` (head)

**Web**
- `web/components/chat/home/LessonUnits.tsx`, `SelectionLearningLayer.tsx` (lines 120-220), `SessionViewerPanel.tsx` (lines 828-900)
- `web/features/chat/ChatStateAdapter.tsx` (1362-1392, 2095-2120)
- `web/features/chat/messages/ChatMessageList.tsx` (925-975, 1225-1270)
- `web/components/quiz/QuizFollowupTabBody.tsx` (600-630)
- `web/features/chat/model/explanation.ts` (305-325, 455-480)
- `web/lib/speech-playback.ts`, `lib/selection-tutor.ts`, `lib/session-api.ts` (20-70), `lib/narration-audio.ts` (head)
- `web/scripts/route_budgets.mjs`, `generate-contracts.mjs` (head), `i18n_audit.mjs` (head), `run-node-tests.mjs`
- `web/.dependency-cruiser.cjs`, `web/playwright.config.ts`, `web/tsconfig.node-tests.json`, `web/package.json` (scripts, by grep)
- `web/tests/e2e/fixtures/explainer-server.py` (lines 1-120), `web/scripts/e2e-fixture-stack.mjs` (grep)
- `web/contracts/schema/openapi.json` (grep for `LessonExperienceFlags`)
- `spec/backend/services/config.md` (grep)

**Not read.** `.env`, `data/`, `azure-openai-setup.json` and any secrets. Several grep and glob calls timed out on the whole repo, so searches were narrowed. I did not read the recon files, ADR-2 to ADR-5, the acceptance spec, the walkthrough, the traceability file or the owner decisions in full. I did not check the claims about `web/features/chat/model/explanation-types.ts`, `request_preparer.py:181-192`, or PocketBase.
