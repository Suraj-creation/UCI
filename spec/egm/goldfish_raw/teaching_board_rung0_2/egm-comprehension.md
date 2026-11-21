<!-- Raw Goldfish report. Reviewer: egm-comprehension. Task id (agentId): a20c4e11c527d8848. Status: completed. Ranges FeatureRange 1-279 and DetailedRange 280-367. No standard. Persona note: reviewer reports reading agents\comprehension.md. The paraphrase below is kept verbatim as required. Read receipts are at the end of the report. Written verbatim by the synthesizer (hand-back indentation removed). -->

# Comprehension review (egm-comprehension, Mode REVIEW, no document standard)

Target: `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md`. FeatureRange is lines 1-279. DetailedRange is lines 280-367.
I read the target, the persona file, the review brief, and the six linked support files. I did not read the recon files, the research folder or the brainstorm record.
I re-read the code behind claims 1-5, 7-15 and part of 6. Labels below: **VERIFIED** means I read it at file:line. **INFERRED** means reasoning only.

## Paraphrase (the self-containment test)

### What this proposes
The document proposes the smallest experiment that can show whether teaching with figures is worth building further. It does not propose a shared drawing board, an operation log or Excalidraw. Those are "Claim 3" and are deferred.
- **Rung 0** is the existing text, math and diagram lesson, used as the baseline.
- **Rung 1** is one typed figure per lesson unit. Reviewed code draws it, with no model-supplied coordinates. A text equivalent and a no-figure fallback go with it.
- **Rung 2** is the same figure revealed step by step under learner control. Elements have stable ids, so the learner can select one and ask the tutor about it.

For the first build, figure plans are authored and reviewed by people. They are seeded into stored lesson messages under `metadata.lesson_figures`. They are validated when written and again on every read. The browser draws them as SVG from three fixed templates:
- `mlp_backprop_v1`
- `process_flow_v1`
- `circle_parts_v1`

Every displayed number is computed by reviewed code. A verifier recomputes gradients with finite differences and rejects any mismatch.

A within-subject study compares three arms:
- A: no figure.
- B: the completed figure.
- C: the stepwise figure.

It has named stop rules. A separate test of at most five live prompts checks whether gpt-4.1-mini can produce valid plans. A live planner is built only if the visual proves worthwhile.

The Detailed Implementation Plan lists 27 items:
- Backend: a default-off flag `lesson_experience.figures`, a `figure_plan` validator module, and a registered "core, non-agentic" visualizer entry.
- Web: validation, calculation, layout and text modules, a lazy `FigureView` component, and plumbing so `lesson_figures` reaches `LessonUnits`.
- Tests and spec files.

The plan states that none of this is authorized yet.

### How the existing system works, per this document
- A "lesson turn" is an ordinary chat turn. The lesson extension owns no tools. After the final text is stored, the server splits it into "units". Each unit has an id like `3-ab12cd34` and a hash, and the units are saved in `metadata.lesson_units`.
- The browser mounts `LessonUnits`, which renders each unit. A separate "Explainer" speaks units aloud through a browser-only "coordinator". The coordinator is disabled when audio is off, which is the Home default. It tracks completion of a unit by a "receipt rule" tied to whole-clip playback.
- A learner can select text and ask "Little Aven", which the document also calls the Selection Tutor. That is a tool-free tutor turn. The server keeps only a fixed whitelist of context fields, and the selected text must occur in the stored message.
- Message metadata is stored and returned untouched. A "visualizer plugin protocol" with a manifest, a validator and an envelope exists but is not mounted in lesson turns. Mounting it would let tool-round prose leak into the stored lesson text.
- Lesson flags default to true in code, even though a docstring and a spec line say otherwise.

## Findings

Severity scale: Blocker, Major, Nit. None is a Blocker. I could write a paraphrase of every section, but several parts do not connect (F1, F4, F5, F6, F12).

### F1. Major. Undefined project vocabulary in the body. Lines 21-35, 82, 88, 100, 112-129, 282.
The CUJs and the evidence table use these terms without a definition in the document. A naive reader cannot follow CUJ 2 and CUJ 3 without opening five support files.
- "Little Aven" (first used line 88).
- "Selection Tutor" (88).
- "Quiet mode" and "Interactive" (78).
- "coordinator" (32, defined only as "browser-only").
- "receipt rule" (82).
- "unit", "unit_hash", "source_revision", "lu1" (first at 331).
- "narration" (124).
- "the `Next:` marker".
- "I8" (31).
- "Continue gate".

The experiment and gate labels are also never defined in the design:
- E0-E5 are used as decision hooks on lines 35 and 282, for example "build a live planner only if E0 shows the visual is worth it".
- The G1-G4 gates are only linked on line 282.
- O1-O12 appear only partly (O2, O3, O6, O7 in the open-questions list).
- S01-S26 are never shown.

Recommendation: add a short glossary table. Add one sentence per E-experiment. Say once that O-numbers live in owner_decisions.md.

### F2. Major. "Rung 0 is measured" is not what the study measures. Lines 20-21, 35; protocol §2.
The design says Rung 0 is "the existing Explainer with text, KaTeX and Mermaid... measured, not assumed to work". Arm A is not the Explainer. It is an authored lesson in a fixture instance with no audio, no live model and no Quiet or Interactive mode (protocol line 36). The design body never says this. A reader of lines 1-279 believes the production baseline is being measured.

The protocol itself says the result is a "ceiling" under best-case authored content. That caveat is not in the design. See my answer to Q1.

### F3. Major. The plan contradicts itself on authorization. Lines 4 and 282.
Line 4 says no implementation is authorized. Line 282 says "[S1] marks the first authorized slice". Slice [S2] is defined ("after E2 authorization") but no file in the 27 items carries an [S2] tag. The scratch E2 script is described as "outside the repository", so S2 is empty. Say so. Also map S1-S3 onto G1-G3 explicitly.

### F4. Major. File-by-file list is incomplete or has no path. Lines 313-326, 328-345.
- **Third and fourth `lesson_units` copy points. VERIFIED.** The design says there are two copy points (ADR-3, line 125, labelled [V]). In the code `lessonUnits` also appears at:
  - `ChatStateAdapter.tsx:357,489,1370-1379` (message type and reducer action) and `:2323` (the DONE-event copy);
  - `QuizFollowupContext.tsx:65,204,502,852`;
  - `ChatMessageList.tsx:182,712,954` (prop pass-through into `<LessonUnits>`);
  - `QuizFollowupTabBody.tsx:611-615` (a second mount of `LessonUnits`).
  - `ChatMessageList.tsx` and `QuizFollowupTabBody.tsx` are not in the file list. The [V] label on line 125 is wrong.
- **Item 18 names no file.** "Wiring of the 'Ask about this' action (Modify)" says the attachment point is "decided during implementation". The existing path needs a DOM `Range`. VERIFIED: `web/lib/selection-tutor.ts:22-31` (`verifiedSelectionUnit(range, ...)`) and `ChatWorkspace.tsx:1853` use one. Item 18 also sends a fixed action request. VERIFIED: `SelectionLearningLayer.tsx:195`, `content: t(SELECTION_ACTION_REQUESTS[action])`. A figure element has no Range, so "no change to selection-tutor.ts" is unsupported. `LessonUnits` only exposes `onExplore`, so a new callback would have to be plumbed through `ChatMessageList` as well.
- **Missing test scripts.** The scripted tutor reply is chosen by a marker in the latest user text. VERIFIED: `deeptutor/testing/turn_fixture.py:106-129`. The scripted lessons are in `SCRIPTS` at lines 58-79, and the only lesson there is recursion. New lessons and new clarification answers need a `turn_fixture.py` edit, or seeding at the store level. The list names neither `turn_fixture.py` nor the way a seeded message gets its figure.
- **Missing CI step.** A11Y-10 requires a CI step `eslint --max-warnings 0` on new files. No CI file is listed.
- **Missing web type.** ADR-2 says "one web renderer-id type", but no web visualization type file is listed.
- **Missing LessonCapabilities type.** `session-api.ts:26` references `LessonCapabilities`. Its file is not listed, and I did not locate its definition.

### F5. Major. The stored record carries ids that cannot be known at seeding time, and "validate on write" has no enforcement point. Lines 161, 289-293; ADR-3; SEC-5, SEC-7.
- The record requires `session_id` and `message_id`. The id exists only after the message row is inserted.
- VERIFIED: no code updates `messages.metadata_json` after insert. `sqlite_store.py` has `metadata_json` only in INSERT and SELECT, and the only `UPDATE messages` statements touch `parent_message_id` (`:521`, `:2715`). So seeded fixtures cannot hold a correct `message_id` without a new store method, or a prediction of the autoincrement id. The design does not say which.
- VERIFIED: `import_session` (`sqlite_store.py:2494-2510`) writes arbitrary `metadata` from the caller with new message ids. So records can arrive through an existing path with no validation. "Validate on write" (line 40) is by convention only. Read-time validation is the real defence, and the design should say so.
- Related: the document says "Rungs 1 and 2 add no endpoint" (SEC-7), yet import is an unvalidated writer of `lesson_figures`.

### F6. Major. Arm B has no "step", but the questions and outcomes assume one. Lines 88, 188; ADR-6; protocol §5.
- The ask-question form is `Figure in <unit>, step <n> of <N> ("<caption>")...`. Arm B shows the whole figure at once, so step n is undefined.
- The resumption outcome is "states or points to the next unseen step". In B nothing is unseen. The Claim 2 threshold (+15 percentage points in resumption accuracy) therefore compares C against an arm where the task is meaningless or trivial.
- The Ask action also needs a learner question. The walkthrough shows "What does this value mean?" with no input box, no i18n key and no file.

### F7. Major. The template set is circular and `circle_parts_v1` has no described layout. Lines 163-181; ADR-4.
- The three templates map one-to-one to the three study scenarios. E0 can therefore show only that those three work for those three topics. It cannot show that the fixed lower rung is "sufficient". See Q3.
- The Rendering section describes one layout: "layered columns by `layer`, evenly spaced rows, edges as straight or simple elbow routes". `circle_parts_v1` (radius, diameter, centre, chord) has no layers or nodes. The document never says how its geometry is positioned.
- Preset contents (how many presets, which steps) are not given. E3 asks for "at least 24 cases" (activation x loss x preset), which implies at least 6 presets, with `mse` the only loss.

### F8. Major. Registry reuse is only shape-level, and a [U] can be settled. ADR-2; lines 66, 295.
- VERIFIED: `protocol.py:124` defines `PayloadValidator = Callable[[str], tuple[bool, Any, str]]`. It takes the raw payload string only. The design's `validate_lesson_figures(metadata, units)` needs the unit and row identity (`unit_hash`, `source_revision`, `message_id`). That check cannot live inside the plugin validator. Only the plan-schema part can.
- VERIFIED: `VisualizerManifest` requires a non-empty `prompt` (`protocol.py:42`), even for an entry no model will see.
- VERIFIED: `registry.public_catalog()` (`registry.py:72-80`) lists every catalog entry, agentic or not. Core non-agentic precedents `manim_video` and `manim_image` already appear (`builtin.py:279-314`). The open question on line 66, "do non-agentic core entries appear in `/api/visualizers`", is answered: yes. The proposed "manifest filter" is not needed to learn this.
- VERIFIED: `registry.set_enabled` (`:82-87`) allows a user to disable any installed entry, core included, and then `registry.get` returns None. The design does not say whether figure rendering depends on the registry at read time. It should say no.
- The envelope fields are copied into a metadata record that the tool pipeline never produces for lesson turns. Honest summary: this reuses the manifest schema and envelope shape. It is a lightly coupled module, so "avoids a second protocol" is true but thin. See Q4.

### F9. Major. Mount conditions are incomplete. Lines 313-314; `LessonUnits.tsx`.
- VERIFIED: units are provisional while streaming (`LessonUnits.tsx:96-114`, `plan.provisional`). The gating list (flag, `reader`, `explorations`, preference) omits `!streaming` and `!plan.provisional`. A figure could bind to a unit id that later changes.
- VERIFIED: when units cannot be used, `LessonUnitsBody` returns `<WholeMessage>` (`:145`). Then no figure and no "Figure unavailable" note appear. CUJ 4 promises the note, and "text version... if one can be shown" cannot be shown there.
- VERIFIED: `UnitsBoundary` (`:72-86`) is whole-message, as the design says, so a separate figure boundary is right.
- INFERRED: text selected inside a figure caption or text version lies inside a `data-unit-id` host. The existing selection popover would offer to ask about it, and the server would reject it (`_turn_runtime_shared.py:1307-1322`, grounding). The design should mark the figure subtree as non-selectable or exclude it.

### F10. Major. Evaluation design: sequences, thresholds and rules (Q2, Q7). Protocol §5, §6, §9; lines 35, 233-242.
- **"Six sequences" is undefined.** It is not stated whether topic order varies. If topic order is fixed and only the arm permutes, `topic` and `order` are collinear in the mixed model `score ~ arm + topic + order + pretest`.
- **"0.4 SD" is ambiguous.** The sample-size table uses d_z (the SD of paired differences). Line 233 gives the threshold as "0.4 SD on the delayed transfer score" without saying whether that is d or d_z.
- **The pilot futility rule is over-confident.** INFERRED, my arithmetic: at n=12 the standard error of d_z is about 1/sqrt(12) = 0.29. A true d_z of 0.5 gives a pilot estimate below 0.3 about 25% of the time. That is the "Stop. Do not build further" rule. A true null gives an estimate of at least 0.4 about 8% of the time. The protocol admits the pilot "cannot confirm an effect smaller than d_z about 0.8", yet it attaches an irreversible stop to a point estimate.
- **Two chances to pass for Claim 2.** The pilot promotes Claim 2 if C passes on transfer OR resumption, which inflates false positives.
- **Arm A and B contrast is not figure-only.** B and C include a code-generated text version with computed values. Arm A does not. The contrast is "figure plus computed text" versus "no figure".
- **Question mode differs.** In A the learner types the question naming the concept. In B and C the learner selects and presses Ask. "Scripted clarification identical across arms" holds only for the reply.
- **Arm A Mermaid is unspecified.** Photosynthesis in arm A may already contain a Mermaid diagram of the same content. That makes the B contrast "Mermaid versus template figure" for that topic.
- **Fixture-stack limits.** VERIFIED: the e2e fixture refuses non-loopback binds (`turn_fixture.py:89-103`), and the stack runs a Next dev server (`e2e-fixture-stack.mjs:4-5`). So E0 as designed runs on the owner's machine in dev mode. That is not stated in O6, and it affects the "200 ms p95" timing claim.
- **Arithmetic is fine.** I recomputed n=12 (d_z 0.8), n=32 (0.5), n=87 (0.3), n=36 (power 0.85), n=42 (0.84), and the 45% bound for 0/5. All match.

### F11. Major. Decisions presented as "settled by repository evidence" are owner decisions by the document's own rule. owner_decisions.md line 8 and lines 12-19; line 62.
owner_decisions.md line 8 says that where several answers are defensible (data model, storage, protocols, component boundaries), the owner chooses. Yet storage in `metadata_json` and reuse of the visualizer protocol are labelled "settled" with no owner gate. Line 62 of the design calls R2-a "the default assumption in this design", while owner_decisions lists R2 options "not ranked". The choice of `complete` as default preference (O4) is also made in an ADR "Decision" line. The author discloses these, but the tone contradicts the stated rule.

### F12. Nit. Limit stated backwards. Line 172.
The table row `alt_text`, `title` says "<= 160 and <= 2000". The code truncates title to 160 and alt_text to 2000 (VERIFIED: `tool.py:125-127`). SEC-3 has it right. Reorder the row.

### F13. Nit. Labels.
- Line 116: "ids are content hashes". VERIFIED: `units.py:74-75`, `unit_id = f"{ordinal}-{unit_hash[:8]}"`. The id includes the ordinal. The 64-hex `unit_hash` is a separate value.
- Line 66 and ADR-3: [U] "does an older reader ignore an unknown key". VERIFIED for web: the adapters read only the named `lesson_units` key (`ChatStateAdapter.tsx:2108`, `QuizFollowupContext.tsx:976`). It could be [V] for the web side.
- Almost every sentence carries two or three labels. This hurts a naive reader. Keep labels in tables, drop them from prose.
- Line 66 "[U] route budget counts a lazy chunk": see claim 12 below. It is probably "not counted".

### F14. Nit. Enforcement is a hope in a few places. acceptance_spec SEC-10, A11Y-5, A11Y-10, §3.
- SEC-10 depends on lint rules "if enabled [U]".
- A11Y-5 depends on contrast tooling "if it exists [U]".
- A11Y-10 needs a CI step that is not planned.
- The per-session and per-hour caps for plans (§3) are enforced by "a counter in the producer when it exists". They are vacuous for S1.
- E3's 12 corruptions omit `source_revision` mismatch, `message_identity_mismatch`, control and bidi characters, and `__proto__` keys, all of which SEC-3, SEC-7 and SEC-12 require as fixtures.

### F15. Nit. Observability scope.
The list of ten `dt:figure` event types and the study harness is product code that exists only for the study. It is bounded and local, but it is the largest piece of state-like surface beyond the plan record, a validator, calculators, layout, a component and a preference.

## The 15 claims (re-check status)

1. Held (VERIFIED). `loop.py:40` `owned_tools = ()`. `augment_kwargs` returns kwargs unchanged at `:87-94`.
2. Held (VERIFIED). `agent_loop.py:750-762`: publish unless the policy returns "discard". `tool_round_output_policy` is defined in `visualizers/loop_capability.py:109`, `partner_group` and `course_study`, and not in the lesson extension. That gives a precedent for the discard hook that the design's "four files" estimate for option 1 does not mention.
3. Held (VERIFIED). `executor.py:1184-1204` stamps from the final stored text. The cancel path at `:1390-1411` stamps from partial content. The id format is imprecise (see F13).
4. Mostly held (VERIFIED). `_serialize_message` (`sqlite_store.py:2794-2814`) returns `metadata` unchanged. `event_preview.py:14-15` caps events only. `sessions.py` redaction pops only `provider_response_state` and `model_turn` (`provider_response_state.py:21`). The adapters copy named keys only. I did not check the websocket DONE payload size or PocketBase.
5. Held (VERIFIED). The whitelist is at `_turn_runtime_shared.py:1195-1225`. Grounding is at `:1307-1322` and `:1364-1366`. It also keeps `unit_contract`, so the unit "triple" is four fields.
6. Partly checked. `explanation.ts:314-315` (disabled when not enabled) and `:464-472` (receipt rule) hold. I did not open `explanation-types.ts` or the interrupt and return code. Nothing in the figure design requires editing them, but the Ask path depends on the unchecked interrupt behaviour.
7. Held (VERIFIED). `speech-playback.ts:7-11` exposes `onStarted`, `onEnded`, `onError`, `onStopped`. The internal `SpeechAudio` interface does carry `currentTime` and `duration` (`:2-6`), so an additive duration callback for R2-c is a small change.
8. Did not hold. More than two places carry the units (F4).
9. Held for the boundary and mount point, with gaps (F9).
10. Held (VERIFIED). The defaults dict is at `runtime_settings.py:44-52`. The docstring "all off by default" is stale at `:1548`. `lesson_flags()` iterates the defaults (`:1550`). Normalization coerces with the default (`:1415-1418`), so a new key defaults as declared. `LessonExperienceFlags` (`sessions.py:47-54`) lacks `figures`. The web mapping at `session-api.ts:44-58` is hand-written, and the fail-closed default at `:32-37` lacks it too.
11. Partly held (F8). A core non-agentic entry is registrable. The catalog does expose it (`registry.py:72-80`).
12. Held (VERIFIED). `route_budgets.mjs:100-116` sums `<script src>` chunks found in the server HTML only. A `next/dynamic` chunk loaded on demand is probably not counted. That is INFERRED without a build. The budget applies to `/chat`, `/chat/[sessionId]` and the reading and mastery routes.
13. Held (VERIFIED). `learning_experience.py:38` `extra="forbid", strict=True`, `:24` 64 KiB, `:125-127` exact version. `learning_mode.py:69-76` returns None on any validation error, silently.
14. Partly held. `turn_fixture.py:137,184` has `tool_calls=None`, so there is no scripted tool result. Scripts are selected by user-text marker (F4). The fixture refuses non-loopback binds (F10).
15. Partly held. `web/.dependency-cruiser.cjs` rules: `lib` may not import `app`, `components` or `context` (the planned `lib/figure-*` files do not need to). `.importlinter` has no rule touching `visualizers`. `package.json` has the scripts the plan names (`test:unit`, `test:node`, `lint`, `typecheck`, `architecture:check`, `contracts:check`, `contracts:generate`, `i18n:check`, `perf:check`, `build:perf`). `i18n_audit.mjs` scans JSX text and four attributes only. Strings produced by `figure-text.ts` in `lib/` (step captions, "new", the legend) bypass it. The language of those code-generated sentences is unspecified (A11Y-8 says plan text is not translated). I did not run any of these commands.

## Owner challenge questions

- **Q1 baseline (answered).** The baseline is stable but not the product. It removes provider variance, audio and the held release. It fails to tell us anything about the shipped Explainer, live generation, real tutor answers, or the audio-off Home default with an unscripted tutor. Authored best-case content in all arms estimates a ceiling, and the document says so only in the protocol (F2).
- **Q2 isolation (answered).** A to B is not figure-only (code-generated text version and numbers appear in B and C but not in A). B to C is isolated on reveal. Topic and order are not shown to be separable (F10). Carry-over is addressed by a delayed test, but three lessons in one sitting plus three delayed tests interfere. The resumption task is meaningless in B (F6).
- **Q3 templates (answered).** The three templates are tied to the three study scenarios, so the study cannot show sufficiency (F7). The flexible kind can express any graph-shaped topic, and gives the E2 prompts P1 and P3 something to test. Deferring it is defensible on build cost. The design should say the E2 result on two prompts cannot establish sufficiency either.
- **Q4 reuse (answered).** ADR-2 reuses the manifest and envelope shape and avoids a second general-purpose protocol. The plugin validator signature cannot carry the unit binding, so a second validation function is needed anyway. Registering adds a settings-catalog row (F8). A standalone module would be about the same size.
- **Q5 unnecessary state (answered).** Beyond the plan record, validator, calculators, layout, component and preference, I found `sessionStorage`, `localStorage`, the `dt:figure` event bus and the study harness. All are small and local. No new agent, table, endpoint or turn type.
- **Q6 interruption (partly answered).** I read the walkthrough against explanation.ts only at the enabled-gate and completion-rule lines. The "pointer changes only by learner action" rule is sound by construction. Not covered: two tabs (per-tab `sessionStorage`, so each tab has its own pointer), and the busy-thread case, which the walkthrough itself marks [U] (`SelectionLearningLayer.tsx:184-186` shows an existing refusal message that the figure Ask would need to reuse).
- **Q7 evaluation (answered).** Over-claimed: the pilot stop rule (F10), "Stop. Do not build further" on 12 people, and two ways to pass Claim 2. Under-specified: sequences, d versus d_z, rater plan for resumption, scoring of 4 to 6 items on a 0-2 rubric. The E2 five-prompt design is honestly labelled as feasibility only.
- **Q8 controls (answered in part).** SEC and A11Y entries each name a mechanism and a test, with the weak spots in F14. The CI step and the lint enforcement are missing.
- **Q9 smuggling (answered).** I found no operation log, executor, board target, revision counter, coordinate field, canvas dependency or freehand requirement. `source_revision` is a content hash, not a board revision. The deferral language is consistent across the files I read.

## Additional checks
- **No production code:** held. Only schemas, a pseudocode form string and tables.
- **Internal consistency:** I found one mismatch (F12). Reason codes, 16 KiB, 3 per message, 24/48 nodes/edges, 8 steps and the five-prompt cap agree across design, ADR, protocol and acceptance spec. I did not check traceability.md S01 to S26.
- **Authorization gates:** consistent except F3.
- **Generative UI:** not relied on in the text I read.

## Read receipts
Documents:
- target (full)
- `C:\Users\Govin\.claude\plugins\cache\egm\egm\0.1.0\agents\comprehension.md` (the persona file)
- `...\spec\egm\teaching_board_rung0_2\review_brief.md`
- `...\teaching_board_rung0_2\adr_lesson_figures.md`
- `...\teaching_board_rung0_2\experiment_protocol.md`
- `...\teaching_board_rung0_2\acceptance_spec.md`
- `...\teaching_board_rung0_2\interruption_walkthrough.md`
- `...\teaching_board_rung0_2\owner_decisions.md`

Not read: `traceability.md`, the recon and research files, the brainstorm record, `concepts_brief.md`.

Code (repo root `C:\Users\Govin\Desktop\deeptutor\DeepTutor`):
- `deeptutor\capabilities\lesson\loop.py`
- `deeptutor\capabilities\lesson\units.py` (lines 40-100)
- `deeptutor\capabilities\lesson\explainer.py` (lines 20-35)
- `deeptutor\agents\loop\agent_loop.py` (735-775)
- `deeptutor\services\session\turns\executor.py` (1175-1215, 1380-1420)
- `deeptutor\services\session\sqlite_store.py` (2470-2520, 2785-2815, grep of `metadata_json` and `UPDATE messages`)
- `deeptutor\services\session\event_preview.py`
- `deeptutor\services\session\_turn_runtime_shared.py` (1190-1230, 1300-1375)
- `deeptutor\services\session\provider_response_state.py` (grep)
- `deeptutor\services\session\learning_mode.py` (55-90)
- `deeptutor\services\session\learning_experience.py` (grep)
- `deeptutor\services\config\runtime_settings.py` (38-57, 954-966, 1385-1425, 1535-1560)
- `deeptutor\api\routers\sessions.py` (40-65 and grep)
- `deeptutor\visualizers\protocol.py`, `registry.py`, `builtin.py`, `tool.py` (60-150)
- `deeptutor\testing\turn_fixture.py` (40-190)
- `.importlinter`
- `web\lib\session-api.ts` (25-70), `web\lib\speech-playback.ts` (1-40), `web\lib\selection-tutor.ts` (grep with context)
- `web\scripts\route_budgets.mjs`, `web\scripts\i18n_audit.mjs` (1-80), `web\scripts\e2e-fixture-stack.mjs` (grep)
- `web\tests\e2e\fixtures\explainer-server.py` (grep)
- `web\package.json` (grep)
- `web\.dependency-cruiser.cjs`
- `web\components\chat\home\LessonUnits.tsx`, `SelectionLearningLayer.tsx` (150-210)
- `web\features\chat\model\explanation.ts` (310-318, 460-478, grep)
- `web\features\chat\messages\ChatMessageList.tsx` (930-975)
- grep of `lessonUnits` and `lesson_units` across `web\`

Not checked: `explanation-types.ts`, `QuietLessonPlayer.tsx`, PocketBase, the websocket DONE serializer, `e2e-fixture-stack.mjs` beyond the grep.
