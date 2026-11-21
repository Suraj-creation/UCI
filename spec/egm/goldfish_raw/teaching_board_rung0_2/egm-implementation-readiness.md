<!-- Raw Goldfish report. Reviewer: egm-implementation-readiness. Task id (agentId): aaf3b517123289c63. Status: completed. Range DetailedRange 280-367. Standard implementation-readiness-standard.md. Persona note: reviewer reports reading agents\implementation_readiness.md. Read receipts are at the end of the report. Written verbatim by the synthesizer (hand-back indentation removed). -->

# Implementation-readiness review: Detailed Implementation Plan (lines 280-367)

Target: `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md`. Mode REVIEW. Standard: `implementation-readiness-standard.md`.

**Verdict: fails the standard.** An unfamiliar engineer could not execute this plan without making design decisions. Two items block the work. Several file-list gaps would break existing tests and builds. Where I name a code line, I read it myself. Anything marked "inferred" I did not run.

The standard's tests are:
- zero design decisions left to the implementer;
- an explicit, complete file list;
- precise per-file steps;
- phased, buildable increments;
- specific test cases.

## Findings

### F1. Blocker. No mechanism exists to put `lesson_figures` into a stored message (items 19, 24; lines 330-341)
- **Problem.** The record must carry `session_id`, `message_id` and `source_revision`. That is SEC-7, `acceptance_spec.md` line 24. The id exists only after the row is inserted.
- **Evidence (verified).**
  - The session store has no way to change a message's `metadata_json` after insert. The only `messages` writes are the INSERTs at `sqlite_store.py:2350` and `:2499`. The only `add_message` implementations are `sqlite_store.py:2378`, `protocol.py:186,258` and `pocketbase_store.py:903`.
  - Units get their metadata in `executor.py:1184-1204`, before insert, and they carry no `message_id`.
  - The fixture backend `seed_home()` (`explainer-server.py:201-216`) writes only settings.
  - The scripted client always sets `tool_calls=None` (`turn_fixture.py:137,184`).
- **Gap.** Item 24 says "modify `explainer-server.py` or `e2e-fixture-stack.mjs`" and "seeding goes in at the store or fixture-server level". `owner_decisions.md` O5 leaves the choice open. The plan never says how a record reaches a stored message.
  - It could be a new store method, raw SQL, or predicting the autoincrement id.
  - The Python `validate_lesson_figures` has no production caller in S1. "Validate on write" (SEC-5) therefore has no enforcement point.
- **Recommendation.**
  - Decide the seeding path in the plan: file, function, and how the id is obtained.
  - Alternatively, drop `session_id` and `message_id` from the stored record. Let the web check them against the row it already holds. That removes the circular id problem.
  - Name the one file that does the write, and make `validate_lesson_figures` run inside it.

### F2. Blocker. "Ask about this" wiring is left to the implementer (item 18; lines 325-326)
- **Problem.** The text says "the exact attachment point is decided during implementation". This is CUJ 3 and half of E5.
- **Evidence (verified).**
  - `SelectionLearningLayer.run` (`SelectionLearningLayer.tsx:150-216`) is a closure inside the component. It is not exported.
  - It sends `content: t(SELECTION_ACTION_REQUESTS[target.action])`, which is a fixed phrase. See `selection-actions.ts:24-30`.
  - Its input `AnswerWindowState` is built from a DOM `Range` and a selection prompt (`startFromMenu`, `:218-229`).
  - The `Range` is what `verifiedSelectionUnit(range, …)` (`selection-tutor.ts:22-31`) uses to derive the unit anchor. A figure click has no `Range`.
  - `ChatWorkspace.tsx:1848-1857` builds the prompt from a window selection.
  - The server drops everything outside the whitelist (`_turn_runtime_shared.py:1195-1225`). Grounding is checked at `:1307-1371`.
- **Missing decisions.**
  - Who owns the send: `FigureView` (inside `LessonUnits`), `ChatWorkspace`, or `SelectionLearningLayer`.
  - What props and callbacks carry it. The chain is `ChatMessageList` → `LessonUnits` → `FigureView`, and none is listed.
  - Whether Ask sends a fixed question or opens Little Aven for the learner to type. ADR-6 shows `<learner question>`, but CUJ 3 and A11Y-9 imply an auto-send.
  - Which `selected_text` to use. The unit text is up to 12,000 characters, while the anchor quote is kept to 500.
  - How the unit anchor and `unitHash` are built without a `Range`. `verifiedSelectionUnit` cannot be reused as-is.
- **Consequence (inferred).** `selectionTutorKey` and `findExplorationForSelection` key on quote plus unit. Every element question in a unit would land in one shared thread. State whether that is wanted.
- **Recommendation.** Write the call chain as a numbered list of file, function and signature changes. Name the new export that builds the selection object from unit data, with no `Range`.

### F3. Major. The web file list misses sites that carry `lessonUnits`; "two copy points" is wrong (items 12-13; lines 313-316; also design line 125 labelled [V])
- **Evidence (verified).** `lessonUnits` appears in many more places than two.
  - `ChatStateAdapter.tsx`:
    - message type, `:356-357`;
    - action type, `:489`;
    - reducer, `:1370-1379`;
    - history load, `:2108`;
    - done event, `:2308-2323`.
  - `QuizFollowupContext.tsx`:
    - types, `:64` and `:204`;
    - done event, `:495-502`;
    - `:852`;
    - history load, `:976`.
  - `ChatMessageList.tsx`: type `:182`, `:712`, and the prop pass-through at `:954`. This is the only call site that mounts `LessonUnits` in the main chat.
  - `QuizFollowupTabBody.tsx:611-615`: a second `LessonUnits` mount. It has no message or session id props, and it gates on `lessonReader`.
  - `ChatWorkspace.tsx:1853`.
- **Props are also missing.** `LessonUnitsProps` (`LessonUnits.tsx:29-48`) has no figure data, session id, message id, flag state, display preference or ask callback. Item 12 names none of them.
- **Not named in the plan.**
  - `ChatMessageList.tsx`.
  - The type declarations in `ChatStateAdapter.tsx` and `QuizFollowupContext.tsx`.
  - `QuizFollowupTabBody.tsx`. Decide whether figures show in the follow-up tab (the plan should state yes or no).
- **Recommendation.** Rewrite items 12-13 with the exact new fields and props. Decide whether the figure appears in `QuizFollowupTabBody`. Change the design line 125 label from [V] to a corrected statement.

### F4. Major. `source_revision` cannot be computed on render as specified (items 7, 12)
- **Evidence (verified).**
  - The only synchronous SHA-256 in the web is `sha256Hex`, and it is module-private (`web/lib/lesson-units.ts:78-79`, with the comment "crypto.subtle is async"). `lesson-units.ts` is not in the file list.
  - The existing `source_revision` code uses async `sha256(source.content)` (`LittleAvenExplanation.ts:284`).
- **Decision needed.** Export the sync hash or use async state. SEC-5 requires validation "every render". Also say which text is hashed. The stored raw content is the answer. `content` on the adapter message is the display-normalised text.
- **Recommendation.** Add `web/lib/lesson-units.ts` (Modify, export the hash) to the list. Specify the render-time flow.

### F5. Major. Item 4 under-specifies the registration, and the catalog question is already answerable (lines 294-295)
- **Evidence (verified).**
  - `VisualizerManifest` requires `id`, `display_name`, `description`, `payload_format` and `prompt` (`min_length=1`). A native renderer requires `native_renderer` (`protocol.py:23-85`). The plan lists only `native_renderer` and `payload_kind`.
  - A plugin validator has the signature `(raw: str) -> (ok, data, error)` and returns no failure codes (`protocol.py:124,136-143`). `validate_lesson_figures(metadata, units)` is a different function. The plan does not say how they relate, or whether `payload_schema` is also set. The schema is ignored when a validator exists (`protocol.py:142`), and it is capped at 32,000 characters.
  - The [U] "do non-agentic entries show in the catalog" is resolved: yes.
    - `registry.public_catalog` iterates the whole catalog (`registry.py:72-80`).
    - `/api/visualizers/list` returns it unfiltered (`routers/visualizers.py:39-45`).
    - The route is `/list`, not `/api/visualizers`.
    - `VisualizeConfigPanel.tsx:70-73,112-117` builds the Render Mode `<select>` from every installed and enabled entry. A `figure_plan` option would therefore appear. Selecting it would send a render mode the model cannot use. `prompt_catalog` raises for non-agentic types (`registry.py:129-130`). That failure path is inferred.
    - `manim_*` are already non-agentic, but they have their own pipeline.
  - So the "if unwanted, add a filter" branch is not optional. The filter touches `protocol.py` or `registry.py`, plus `VisualizeConfigPanel.tsx`, and needs tests.
  - Existing precedent: `registry.get` also lets users disable `figure_plan` from settings (`registry.py:82-87`). Nothing in the plan says what that does to figures.
- **Challenge Q4 and Q5 apply.** In S1 nothing consumes the registered plugin. The tool refuses it (`tool.py:91`). The envelope is never built in Python. The plan says ADR-2 "reuses the protocol", but in S1 it reuses only the manifest dataclass. It buys a visible UI regression in exchange. ADR-2's own "would reverse it" condition already names the standalone-module alternative.
- **Recommendation.** For S1, put the validator in standalone `figure_plan.py` and skip the `builtin.py` registration until a live producer exists. If registration stays, list the complete manifest fields and the catalog and UI filter files, and say what disabling the type does.

### F6. Major. Existing tests and contract sources are missing from the list and would break (items 1, 2, 14, 15, 21)
- **Evidence (verified).**
  - `tests/services/config/test_runtime_settings.py:73-77` asserts the exact seven-key `lesson_experience` dict. Adding `figures` breaks it. It is not in the plan.
  - `generate-contracts.mjs:15-26` reads only the checked-in `web/contracts/schema/openapi.json` to produce `api.ts`. It does not export from the backend. Item 15 ("regenerate api.ts") does nothing unless `openapi.json` is edited first. That file is missing from the list, and so is how it is produced.
  - The verification command `pytest tests/visualizers tests/capabilities` (line 357) skips `tests/services/config`, `tests/api` and `tests/services/session`. These are where the flag, the capabilities response and the registry change land.
- **What did hold.** The flag default, the env tuple (`runtime_settings.py:954-966`) and the normalisation loop (`:1415-1418`) match item 1. `LessonExperienceFlags` (`sessions.py:47-54`) and the hand-mapped reader (`session-api.ts:32-37,44-58`) match items 2 and 14. The "all off by default" docstring is at `:1548`.
- **Recommendation.** Add the test update, the `openapi.json` edit and the broader pytest scope. Also name the `LessonCapabilities` interface edit in `session-api.ts`. It sits above line 20.

### F7. Major. Playwright, locale files and CSS are missing or wrong (items 17, 24; also item 11)
- **Playwright.**
  - `playwright.config.ts:22-31` has a `ui-audit` project matching `**/*.audit.ts`. It ignores five named files. A new `web/tests/e2e/figure-journeys.audit.ts` would be picked up there and run without the fixture backend. It would fail.
  - `e2e-fixture-stack.mjs:206` selects only `explainer-journeys` or `lesson-journeys`.
  - The plan lists neither `web/playwright.config.ts` nor the launcher changes.
- **Locales.**
  - Item 17 names `web/locales/{en,zh,de,pl,fr,uk}/` with no filename. The audit reads `app.json` only (`i18n_audit.mjs:141`). `common.json` also exists in some languages.
  - The audit strictness is: en, zh, de and pl strict; fr at least 65 percent; uk at least 75 percent (`:94-100,134-136,177-196`). `pl` is not in `REQUIRED_LOCALES`, but the directory scan adds it.
  - The key string list omits every phrase generated by `figure-text.ts` ("new", legend text, per-step sentence frames). The plan does not say whether those are translated or fixed English. `lib/` is scanned for `t()` keys, so the answer matters.
- **CSS.**
  - `svg-theme.css` rules are scoped under `.dt-svg-root` (`svg-theme.css:11-96`). `FigureView` needs that wrapper, and the CSS import. Item 11 says nothing about either.
  - The acceptance spec tests "figure CSS" (A11Y-4, A11Y-5) but no CSS file is listed.
- **Recommendation.** Add the Playwright project and launcher changes. Name `app.json`. List every translatable string. Name the CSS file.

### F8. Major. Core design values are not in the plan (items 7-10; lines 303-310)
These must be fixed before coding. They are mentioned only as "named presets" or "calculators".
- The `mlp_backprop_v1` presets: ids, layer sizes, weights, inputs and targets.
- The `process_flow_v1` and `circle_parts_v1` content, and each template's canonical step names ("template step name").
- The loss definition. A 1/n mean and a 1/2 sum differ, so the gradients differ.
- The activation derivatives.
- The `{value:<id>}` placeholder catalogue.
- The exact element-id `<kind>` values.
- The layout algorithm ("simple elbow routes").
- The text-equivalent phrase frames.
- The digit rule: what counts as an "identifier suffix".
- The "short punctuation set" in the charset (design line 174).

Two separate problems follow.
- **Parity (inferred).** Python's stdlib `re` has no `\p{L}`. A Python validator would likely use `str.isalpha()`, which differs from JS `\p{L}` on some marks and scripts. The two validators must give identical results on one shared fixture (item 19), so give exact code-point rules or an exact algorithm.
- **Independence.** E3 compares the browser calculator against `mlp_reference.py` (item 20). Both are written by the same implementer from the same unspecified definition. A shared wrong loss definition passes both the reference and the finite-difference check, because finite differences test only consistency with the chosen loss. State the loss formula in the plan, and have the reference follow it.

### F9. Major. No phasing inside S1; S2 and S3 are undefined (line 282)
- S1 is a single slice of 27 items. There are no ordered steps and no buildable intermediate state.
  - Example order: flag, then Python validator and fixture, then web lib, then `FigureView` unmounted, then mount, then Ask.
  - A checkpoint is the check to run before moving on.
- `[S2]` is defined at line 282 but no item carries it. `[S3]` is tagged on items 24 and 26 and is not defined in `experiment_protocol.md` (only G1-G4 appear there).
- **Recommendation.** Split S1 into ordered sub-steps, each with a run-before-next-step check. Define or remove S2 and S3.

### F10. Major. Which modules are statically imported by the `/chat` route is undecided (items 7-12; line 359)
- **Evidence (verified).**
  - `route_budgets.mjs:102-107` sums only `<script src>` chunks present in the server HTML. A `next/dynamic({ssr:false})` chunk is not in the HTML (inferred from Next behaviour, not built here). So the [U] is mostly answered: it will not be counted.
  - Sizes are rounded to whole KB (`:156-158`). The spec's "HTML-script delta <= 2 KB" (acceptance spec line 78) cannot be measured by this script.
  - `/chat` is budgeted at 1,020 KB (`:13`).
- **Gap.**
  - `lesson-figures.ts`, the SHA hash and the validator must run on every render (SEC-5). They are therefore statically imported by the route. Only `FigureView`, `figure-calc.ts`, `figure-layout.ts` and `figure-text.ts` can be lazy.
  - The plan does not say which modules are static.
  - The plan does not say how the lazy chunk's size is measured. "Report gzip size" has no tool.
- **Recommendation.** State the static and lazy split in the file list. Name the measurement method. Drop the 2 KB claim or name the instrument.

### F11. Major. `LessonUnits` mounting rules are unspecified (item 12; lines 313-314)
- **Evidence (verified), `LessonUnits.tsx`.**
  - When `plan.units` is null, it renders `WholeMessage` (`:145`). There is then nowhere for a figure or for the "Figure unavailable" note that CUJ 4 promises.
  - During streaming, units are provisional (`:110-113`). Figures must mount only when `!streaming && !plan.provisional`.
  - Unit nodes have ordinal keys `u-${index}` and are reused on a rebuild (`:149-152`). A `FigureView` inside would keep its step state across a rebuild. The pointer key must change, or the component must be remounted with a key based on plan identity.
  - Unit `div`s handle arrow keys and Enter (`:155-167`) but ignore events whose target is not the unit (`:156`). The figure's own arrow-key handling needs `stopPropagation`, or it relies on that guard. The plan does not say which.
  - Placement is also open: inside the unit `div`, which has the focus ring and the hover button at `:196-222`, or as a sibling.
  - `UnitsBoundary` (`:72-86`) wraps the whole message, which matches the design's claim that a separate figure boundary is needed.
- **Recommendation.** Add a numbered mount rule list with each of these conditions. Add tests for `lesson-units-render.spec.tsx`-style cases (flag off, no record, streaming, rebuild).

### F12. Minor-to-Major. Test plan gaps
- Item 21 names registry tests but not which existing file is extended. `tests/visualizers/test_registry_and_tool.py` exists, and its `test_core_visualizer_quality_gates` checks specific plugins (inferred: adding a plugin would not break it).
- Item 25 lists a test with "no change". That is not an item to implement.
- No test is planned for `LessonUnits` changes (F11), `session-api.ts`, or the capabilities response including `figures`.
- Items 22-23 name topics ("hash mismatch inert") rather than cases with inputs and expected outputs. The protocol (`experiment_protocol.md:131,139-152`) lists 12 corruptions and 12 E4 cases, but the plan does not reference them.
- The plan's pass criterion for S1 is E3, E4 and E5 (protocol G1). The plan does not map items to those cases.

### F13. Nit and consistency
- `spec/` update list (item 27 and item 6) omits `spec/web/context.md`, `spec/web/components-quiz.md`, `spec/web/hooks.md` and `spec/backend/services/session-turns.md`. These also mention the touched code. If the visualizer filter is added, `spec/web/components-visualize.md` also applies.
- Verification line 357 cites "per memory" for `.venv/Scripts/python.exe`. That is the author's private note, not a repository fact. Cite the repo's documented command or drop it.
- Design line 172 (FeatureRange, for the author's attention): "alt_text, title ... <= 160 and <= 2000". The order is reversed. The code is title 160, description 1,000, alt_text 2,000 (`tool.py:125-127`). `acceptance_spec.md` SEC-3 has it right.
- The sessionStorage pointer key format, prefix and cleanup are unspecified (ADR-5 item 4). The file that owns the storage code is not listed.
- Item 18 is written as a file entry but names no file.
- "No change: `.dependency-cruiser.cjs`" is plausible. The rules I read (`web/.dependency-cruiser.cjs`) forbid `lib/` importing UI and `components/` importing pages. The new files respect that if `figure-*.ts` stay in `lib/` and `FigureView` in `components/`.

## Verification of the 15 claims

I re-read the code for each. "Held" means the design's statement matches the code at the cited lines.

| # | Claim | Result |
|---|-------|--------|
| 1 | Lesson turns own no tools; `augment_kwargs` is a no-op | **Held.** `loop.py:40,87-94` |
| 2 | Tool-round prose is published unless a discard policy exists | **Held** at `agent_loop.py:750-762`. I did not search the lesson extension for a policy hook; inferred from `loop.py` having none |
| 3 | Units stamped at insert from final text; cancel path computes separately; id format | **Held.** `executor.py:1184-1204` and `:1390-1411`; id is `ordinal-sha8` (`units.py:69-75`) |
| 4 | Metadata returned unchanged; no other route drops it | **Held.** `sqlite_store.py:2794-2814`; preview caps are events only (`event_preview.py:14-15`). `sessions.py` has no key filter on message metadata. I did not check web adapters beyond the lesson keys. **Found:** no code can update metadata after insert (F1) |
| 5 | Selection Tutor whitelist and grounding | **Held.** `_turn_runtime_shared.py:1195-1225,1307-1371`. "Tutor turns tool-free" not re-checked (lesson loop is inactive when `selection_tutor_context` is present, `loop.py:50`) |
| 6 | Coordinator disabled when audio off; completion rule; nothing needs editing | **Held.** `explanation.ts:314-315,464-472`. Nothing in the plan edits it. Target kinds and interrupt/return not re-walked |
| 7 | Speech playback exposes only start, end, error, stop | **Held.** `speech-playback.ts:7-11` (the audio interface has `currentTime` and `duration`, but the callbacks do not expose them) |
| 8 | Two places copy `lesson_units`; is there a third | **Did not hold.** There are many more (F3) |
| 9 | `LessonUnits` mount point, boundary, no-render case | **Held with gaps** (F11): boundary is whole-message; no figure site when units are not used |
| 10 | Flag defaults and stale documentation | **Held.** `runtime_settings.py:44-52,1548`; `sessions.py:47-54`; `session-api.ts:32-58`; `config.md:240` lists four flags default false. Note the existing test that breaks (F6) |
| 11 | Plugin protocol and registry; core non-agentic entry registrable; catalog exposure | **Held** for registrability (`manim_*` precedent, `builtin.py:290,308`). **Not as the design implies** for exposure: the catalog and the Render Mode UI list it (F5) |
| 12 | Route budget script and lazy chunks | **Partly resolved.** Only HTML-referenced script chunks count (`route_budgets.mjs:100-108`). A `next/dynamic` chunk is probably not counted; not built here |
| 13 | Checkpoint strictness and silent read failure | **Held.** `learning_experience.py:24,38,118,151`; `learning_mode.py:69-76` returns `None` on a validation error. Nothing in the plan touches it |
| 14 | Fixture stack capabilities | **Held.** No scripted tool result, and no seeding (F1). `explainer-server.py:201-216` seeds settings only |
| 15 | Unit-test and layering gates | **Mostly held.** `check:fast` and the scripts exist (`package.json:12-27`). Layering rules do not block the plan. Gaps in locales, Playwright and `contracts:generate` (F6, F7) |

## Owner challenge questions I addressed

- **Q4. Does it reuse the visualization machinery?** Only nominally in S1. The manifest dataclass and the envelope shape are reused on paper. Python never builds the envelope. The tool refuses the plugin. A UI regression is the real cost (F5). It does not introduce a second protocol. The standalone-module alternative would be cheaper for S1.
- **Q5. Unnecessary state, agents or persistence?** No agent, executor or table. Fields with no S1 consumer: `provenance.prompt_version`, `provenance.model_binding`, and the registered plugin. `session_id` and `message_id` in the record cause the F1 problem.
- **Q8. Are controls enforceable?** From my range only: SEC-5 "validate on write" has no caller in S1 (F1). SEC-10 and SEC-11 depend on source-grep tests the plan does not list as files. A11Y-4 and A11Y-5 refer to figure CSS that no file defines (F7). The 2 KB route-budget limit has no instrument (F10).
- **Q9. Is Excalidraw or Claim 3 infrastructure smuggled in?** I found none in the plan. There is no operation log, canvas dependency, board target or coordinate field. `layer` is an integer, not a coordinate. `source_revision` is a content hash, not a counter. The `dt:figure` events stay local.
- **Q6 (partial).** I checked the code path only. Interrupt and return rely on the unchanged coordinator, and nothing in the plan edits it. I did not run the walkthrough scenarios.
- **Authorization boundary.** The plan states no work is authorized (line 282). It plans no installs and no provider change.
- **Not addressed.** Q1, Q2, Q3 and Q7 are outside the implementation-readiness lens.

## Read receipts
- Persona and standard: `C:\Users\Govin\.claude\plugins\cache\egm\egm\0.1.0\agents\implementation_readiness.md`; `...\resources\document_standards\implementation-readiness-standard.md`.
- Spec files: the review brief; the target (whole file); `adr_lesson_figures.md`; `acceptance_spec.md`; `owner_decisions.md` (lines 38-87); `experiment_protocol.md` (lines 112-201).
- Backend: `deeptutor/visualizers/{builtin,protocol,registry,tool}.py`; `api/routers/visualizers.py`; `api/routers/sessions.py` (40-115); `services/config/runtime_settings.py` (36-60, 948-972, 1385-1425, 1544-1551); `services/session/{learning_mode,learning_experience,event_preview,selection_actions}.py` (parts); `services/session/_turn_runtime_shared.py` (1185-1380); `services/session/sqlite_store.py` (2794-2820, plus greps); `services/session/turns/executor.py` (1170-1220, 1380-1420); `capabilities/lesson/{loop,units}.py`; `agents/loop/agent_loop.py` (735-775); `testing/turn_fixture.py` (120-200); `.importlinter` (grep); `spec/backend/services/config.md` (236-243).
- Web: `components/chat/home/{LessonUnits,SelectionLearningLayer}.tsx`; `components/quiz/QuizFollowupTabBody.tsx` (600-635); `components/visualize/{VisualizeConfigPanel.tsx,svg-theme.css}`; `features/chat/{ChatStateAdapter,messages/ChatMessageList,components/ChatWorkspace,controllers/LittleAvenExplanation}.ts*` (ranges); `features/chat/model/explanation.ts` (305-320, 455-480); `lib/{session-api,selection-tutor,selection-actions,speech-playback,lesson-units}.ts` (ranges); `context/QuizFollowupContext.tsx` (grep); `scripts/{route_budgets,generate-contracts,i18n_audit,run-node-tests}.mjs`; `scripts/e2e-fixture-stack.mjs` (grep); `playwright.config.ts` (14-54); `.dependency-cruiser.cjs`; `package.json` (grep); `tsconfig.node-tests.json`; `tests/e2e/fixtures/explainer-server.py` (196-234); `tests/services/config/test_runtime_settings.py`, `tests/visualizers/test_registry_and_tool.py` (ranges); `locales` directory listing.
- Not read: `.env`, `data/`, `azure-openai-setup.json`, recon files, the other supporting spec files, or `interruption_walkthrough.md` and `traceability.md`.
