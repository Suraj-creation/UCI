<!-- Raw Goldfish report. Reviewer: egm-structural. Task id (agentId): a686cfaab6a5b166e. Status: completed. Range FeatureRange 1-279. Standard feature-spec-standard.md. Persona note: reviewer reports reading agents\structural.md. Read receipts are at the end of the report. Written verbatim by the synthesizer (hand-back indentation removed). -->

# egm-structural review: design_draft_teaching_board_rung0_2.md, FeatureRange lines 1-279

Mode: REVIEW. Read-only. Standard: feature-spec-standard.md. For the template, I also read the EGM draft template at `skills/egm-draft/references/design_doc.md`.

Legend: **V** means I re-read the code line myself. **I** means inferred from the text or the code and not directly observable.

## 0. Structure map and template compliance

Headings in range:
- H1 at line 1.
- H2 sections: Overview, The Problem, Goals, Non-Goals, Open Questions, Critical User Journeys, Technical Plan (Architecture), Alternatives Considered, Non-Functional Requirements, Additional Resources, Future Improvements.
- H3 sections: CUJ 1-6, eight Technical Plan sub-sections, Alternatives A-H.

Findings on the structure:
- No skipped heading levels.
- The one code fence (lines 132-155) is closed.
- All tables are well formed.
- All six relative links resolve. I opened the four predecessor files and the recon files.
- No production code is present. Only ASCII diagrams and schema tables appear.

Standard's required areas:

| Required area | Where in the document | Status |
| --- | --- | --- |
| Problem Statement | "The Problem" | present |
| Goals and Non-Goals | present | present |
| Proposed Architecture | "Technical Plan (Architecture)" | present |
| Alternatives Considered | A-H | present, but see F3 |
| **Risks & Mitigations** | none | **missing** (F1) |

## 1. Findings

### F1. Major. No "Risks & Mitigations" section (lines 254-262)
- **Problem.** The standard says the spec "must explicitly call out its own constraints... failure modes, security implications, scalability limits, and how they will be mitigated." The Non-Functional Requirements block is a one-line-per-topic summary that points to `acceptance_spec.md`. The failure-mode table (F1-F18), the residual risks and the rollback table exist only in that supporting file.
- **Evidence.** A fresh reader of the design alone cannot see the top failure modes.
- **Recommendation.** Add a short "Risks and Mitigations" H2 to the design. List the 6-8 real risks, each with its mitigation and a link to the acceptance spec. Suggested risks:
  - no learning effect;
  - authored best case;
  - lazy-chunk failure;
  - stale record;
  - audio-only gap;
  - unreleased Explainer base;
  - Ask-path rework (F5);
  - label injection into the tutor prompt.

### F2. Major. Owner decisions are silently resolved in the body text (lines 61-63, 161, 188, 192)
- **Problem.**
  - O3 (step-to-unit relation) is "R2-a (default assumption in this design)". CUJ 2, ADR-5, E4 and the walkthrough only work under R2-a.
  - Storage in `metadata_json`, reuse of the visualizer protocol, and "no target kind or checkpoint field" are listed in `owner_decisions.md` as "Decisions settled by repository evidence (no owner gate)".
  - The EGM draft rule, quoted at `owner_decisions.md:8`, says that data model, storage, protocol and component-boundary choices go to the owner as up to three unranked options.
  - ADR-3 weighs three storage options, but then selects one and does not make it an owner gate.
- **Also.** The "Open Questions" list (lines 59-68) omits O1, O4, O5, O8 (does the five-prompt cap count repairs?), O9, O10 and O11. O4 is effectively decided as `complete` in ADR-8 while CUJ 1 assumes `stepwise`.
- **Recommendation.** Either make storage and registry reuse OWNER GATES with unranked options, or have the owner confirm them in writing. Remove "default assumption" from the body text, or keep it labelled as a fallback only. List every open O-id in "Open Questions".

### F3. Major. The cheapest decisive alternatives are missing from "Alternatives Considered", and the build precedes the test (lines 202-250; protocol order E3, E4, E5, E2, E0)
- **Problem.**
  - Alternatives A-H are all variants of the machinery. None asks whether Claim 1 and Claim 2 could be tested without building it. Candidates:
    - hand-made static images or slides per step, shown in the same fixture instance;
    - an authored figure through the existing `svg`/Mermaid core visualizers with a CSS or JS reveal.
  - E0, the only experiment that answers "is visual teaching worth building", runs last. Before it come the validator, calculators, verifier, layout, `FigureView`, the flag, the capabilities model, the registry entry and five spec edits (S1).
  - The design's own wording at `experiment_protocol.md:36` is that E0 estimates the "ceiling" under authored content. A ceiling test needs authored content, not a validator.
- **Evidence.**
  - E0's seeding cannot go through the model. `turn_fixture.py` streams text chunks only (`_chunk(content, finish_reason, usage)`, lines 132-143), and `explainer-server.py` has `seed_home()` only.
  - The backend items 1-6 of the plan therefore serve the product path, not the experiment. The design's own Goal 4 and Goal 5 (reversibility, a flag) justify only a small part of them.
- **Recommendation.** Add alternatives I and J: static slides or images through Arm B/C, and client-only fixtures keyed by unit id with no server change. Say explicitly why S1 backend work must precede E0. Or let the owner choose a phased G1 that builds only the client renderer.

### F4. Major. "Rung 0 ... is measured, not assumed to work" overclaims (line 20)
- **Problem.**
  - Arm A is not Rung 0 as shipped. It is an authored lesson in a fixture instance, with no audio, no live model, and scripted clarification answers (`experiment_protocol.md:36`).
  - The product Rung 0 is the Quiet/Interactive audio Explainer with the concise-stretch prompt, which `loop.py:69-74` switches on.
  - The Overview, "The Problem" (line 31) and the title framing say the baseline is "measured". The protocol measures a convenient synthetic baseline.
  - It also cannot test the owner's stated goal, a tutor that draws in step with speech. The protocol states that audio is deferred, but the Overview does not.
- **Recommendation.** Reword line 20 to "Rung 0-as-authored-text, not the shipped audio Explainer". State in the Overview that no result transfers to audio lessons.

### F5. Major. ADR-6 and CUJ 3 reuse the Selection Tutor "ordinary question" path, but that path is a DOM-range, fixed-action path (lines 88, 190-192)
- **Problem.**
  - The design labels the reuse `[V*]` and describes a learner-typed question of the form `Figure in unit 3, step 3 of 5 ("<caption>"), element "<label>": <learner question>`.
  - The code works differently.
    - `SelectionLearningLayer.run` sends `content: t(SELECTION_ACTION_REQUESTS[target.action])`, a fixed i18n string per action, not a free-text question (`SelectionLearningLayer.tsx:189-199` **V**).
    - The anchor comes from `verifiedSelectionUnit(range, ...)` over a real DOM `Range` (`ChatWorkspace.tsx:1853` **V**).
    - A figure click produces no Range.
  - Where the learner types the question, and how the context object is built without a Range, is unspecified. It is new UI and controller work.
  - The busy-thread rule is also readable in code. If the thread is streaming and there is no input-retention handler, a click produces an error string, not a disabled button (`SelectionLearningLayer.tsx:184-186` **V**).
  - Walkthrough §6 says "Ask is disabled" and marks it `[U]`. The behavior is knowable.
- **Recommendation.** Re-label the reuse as `[U]`. Add a sentence on how Ask builds the selection context without a Range and where the free-text question comes from. Replace the `[U]` busy-thread note with the observed behavior. Add `SelectionLearningLayer.tsx` and `ChatWorkspace.tsx` to the files-touched analysis.

### F6. Major. The lesson_units copy-point claim is understated and mislabelled `[V]` (line 125)
- **Problem.** The design says there are two copy points and a figure "needs the same". Code shows more points on the same data path:
  - Live-turn DONE merge: `ChatStateAdapter.tsx:1370-1387` (lessonUnits are merged onto the live message), and the DONE metadata read at `:2308-2323`.
  - `QuizFollowupContext.tsx:495-502` (DONE), `:852`, `:976`.
  - Prop and type plumbing: `ChatMessageList.tsx:182,712,954`; `ChatStateAdapter.tsx:357,489`; `QuizFollowupContext.tsx:65,204`.
  - A **second `<LessonUnits>` mount site**: `QuizFollowupTabBody.tsx:611-615`. That is the Little Aven surface, whose answers can also carry `lesson_units`.
- **Consequence.** A live-streamed lesson message gets `lessonUnits` from DONE but no `lessonFigures` until a refetch. The design is silent on this. It matters for any E0 fixture that streams the lesson, and for a future live planner.
- **Recommendation.** Fix the label and the count. Decide whether figures must appear without reload, and list the DONE-merge sites in the plan. State that the Little Aven mount renders no figure.

### F7. Major. The chunk-load fallback promises something the architecture cannot deliver (CUJ 5, line 100; failure-mode row F6 in the acceptance spec)
- **Problem.**
  - CUJ 5 and F6 promise "a text-only fallback" or "Text and text version" when the lazy chunk fails.
  - A11Y-1 requires the text equivalent to contain every displayed number. The text is built by `figure-text.ts` from the same render model as the calculators and layout, and those are in the lazy chunk.
  - If the chunk fails, the numbers and the text version cannot be produced.
  - The design also never says which side of the lazy boundary the TS validator sits on. This matters for the `/chat` budget (see claim 12).
- **Related contradiction (I).**
  - Inert records (hash mismatch, bad schema, unknown vocab) are said to show "a text version if one can be shown" (line 94; walkthrough §5).
  - A record that failed validation or is stale for another unit has no trustworthy text to show.
  - Only the render-failure and chunk-failure cases hold a valid plan.
- **Recommendation.** Separate "invalid or stale record" (text only, no figure text) from "valid plan, render failed" (static text from validated data). Decide where the text generator lives. If it sits in the main bundle, it is counted against the `/chat` budget.

### F8. Major. "Validate on write" has no write path in slice S1 (Goal 2, line 40; SEC-5; the diagram at lines 133-142)
- **Problem.**
  - The diagram shows producer, then validate on write, then `metadata_json`. Acceptance §4 says that in S1 "the server runs only flag exposure and no figure code path". `validate_lesson_figures` has no production caller.
  - The only writer would be a test seeder (O5), whose mechanism is unspecified.
  - The `lesson_units` insert hook at `executor.py:1184-1204` is the only place metadata is merged at insert. The cancel path at `:1390-1411` computes it separately.
  - Neither is extended, and a test-only API route is excluded by SEC-7.
- **Consequence.** "Validated on write" currently means "validated by a test helper".
- **Recommendation.** Say so, or specify the seeding mechanism (store write in the fixture server). Do not list write-validation as a security control for S1.

### F9. Major. Flexible-kind validator is circular with E2 (lines 163-176; ADR-4)
- **Problem.** ADR-4 says the validator and layout for B's graph kind are built only if E2 shows flexible planning is valid. E2 prompts P1 and P3 are flexible, and their outputs are validated by the repository validator. G2 requires "G1 complete", and S1 builds only the templates.
- **Related confusion.** `process_flow_v1` already carries model-chosen nodes, edges and layers with a layered layout (line 169). That is what B's "graph" kind is. The A-versus-B comparison therefore compares a template that already is a graph with a graph.
- **Recommendation.** Define B's validator as part of S1 (it is small), or drop P1 and P3 from E2. Say precisely what B adds beyond `process_flow_v1`.

### F10. Major. Limits do not fit the flagship template (lines 170-176)
- **Problem.**
  - `mlp_backprop_v1` presets allow up to 4 layers by 6 nodes. That is 24 nodes (within the limit) but up to 6×6×3 = 108 weight edges, against a hard limit of 48 edges.
  - The "at most 4 newly revealed elements per step" soft limit, with at most 8 steps, gives at most 32 new elements. A 3-layer network with weights, activations and gradients exceeds that. The validator would warn on the flagship scenario by construction.
  - "Element" is undefined (node, edge, label, group?).
  - That soft limit is the stated mechanism behind Claim 2 (one idea per step).
- **Recommendation.** Define an element as a group (layer, edge bundle). State whether template-generated nodes and edges count toward the limits. Re-derive the limits from the real presets.

### F11. Major. Authorization gates are not consistent across files (design line 282; protocol §7; owner_decisions)
- **Problem.**
  - Protocol G1 needs "G0; O1, O3".
  - S1 code needs three more decisions:
    - O4 (default preference, line 199);
    - O5 (seeding mechanism, which owner_decisions says to "decide at G1 preparation");
    - O9 (six-language strings, which `i18n:check` requires).
  - O11 (stimulus authorship) is needed before E3 fixtures and E0.
  - The design says E3 to E5 need no model cost, but E3 needs `tests/visualizers/mlp_reference.py`, which is a new test file.
- **Recommendation.** Put the complete prerequisite list on each gate, in one table.

### F12. Major (outside range, affects the NFR summary at line 258). SEC-8 byte limit "before JSON parse on read" cannot hold
- **Problem.**
  - The server already parses `metadata_json` (`sqlite_store.py:2810`, `_json_loads` **V**) and returns it as a JSON response.
  - The browser's `response.json()` parses it before any TS validator runs.
  - The check can only run on a re-serialized object or on the parsed structure.
  - The claim "a 5 MB blob ... costs no render time (measured)" is true for rendering, not for parsing.
- **Recommendation.** Rewrite SEC-8: size is enforced at write and at the store boundary, and the read path bounds only render cost.

### F13. Nit. Internal field and number inconsistencies in the data-model table (lines 161-174)
- Line 172 lists `alt_text, title` with "<= 160 and <= 2000". By position that reverses the real caps. In `tool.py:125,127` title is cut at 160 and alt_text at 2000 **V**.
- `tool.py` truncates; it does not reject. The new validator must reject over-limit text. The doc calls these "envelope limits".
- Line 161 puts title and alt text in `envelope.presentation`. Line 172 puts them in the plan payload.
- Line 168 says `circle_parts_v1` "carries nodes". Line 169 says nodes and edges exist only for `process_flow_v1` and graph.
- `circle_parts_v1` has a calculator (line 181), but its `calc` bounds are not defined. Only the MLP bounds are (line 176).
- Line 174 says "figure payload <= 16 KiB". ADR-3 and SEC-8 say 16 KiB per item (envelope plus provenance).
- Line 116 says unit ids are "content hashes". The id is `{ordinal}-{first 8 hex of the hash}` (`units.py:74-75` **V**). `unit_hash` is the full 64-hex SHA-256.
- Fix each by editing a single line.

### F14. Nit. Template deviations
- "Critical User Journeys" lacks "(CUJs)". Headings use "CUJ 1." where the template uses "CUJ 1:". Given/When/Then are bold-with-colon inside the bold marks, not `*   **Given**:`.
- "Additional Resources" and "Future Improvements" are H2. The template makes them H3. There is no separator before them (template line 119).
- Status (line 4) is a paragraph where the template allows Draft, Proposed, In Review or Approved.
- The footer provenance comment and "*Drafted with EGM*" are not in this range.
- Future Improvements bullets do not use "**The idea**:".

### F15. Nit. `[U]` labels on items the code answers
These are labelled `[U]`, but I resolved each by reading code:
- **Catalog exposure (line 65).** Non-agentic entries do appear in `/api/visualizers`. `registry.public_catalog()` (`registry.py:72-80`) has no agentic filter, and `router/visualizers.py:44` and `readiness.py:992` consume it. Precedent: `manim_video` and `manim_image` are `agentic=False` (`builtin.py:290,308`).
- **Older reader ignores an unknown key.** The adapter reads only named keys (`ChatStateAdapter.tsx:2108` and nearby).
- **Lazy chunk counting.** See claim 12.
- **Busy-thread behavior.** See F5.
- Conversely, line 125 is `[V]` and understates the points (F6).

### F16. Nit. Walkthrough B overreach (supporting file, matters for CUJ 3 "returns the learner to the same figure step")
- After Little Aven closes, `returnHome` narrates the **first non-completed unit**, which may not be the unit whose figure the learner left (`explanation.ts:274-293` **V**).
- The design documents this as "expected" (walkthrough row 6), but E0's primary protocol has no audio, so the return-to-place behavior is never exercised with a human. E4 case 3 checks only that the pointer state survives.
- CUJ 3's promise to return the learner to the same figure step is a state promise, not a position or focus promise. The scroll position is not specified.

### F17. Nit. "Speech playback exposes ... no duration" (alternative H, ADR-5)
`SpeechAudio` exposes `currentTime`, `duration`, `played` and `onseeking` (`speech-playback.ts:3-4` **V**). The wrapper's `SpeechCallbacks` expose only start, end, error and stop (`:7-11`). The design is right about callbacks. "No duration exists" is not strictly right, but it does not change the R2-c conclusion.

## 2. The 15 claims

| # | Claim | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Lesson turns own no tools; `augment_kwargs` is a no-op | **Held (V)** | `loop.py:40` has `owned_tools = ()`. `:87-94` returns kwargs unchanged. |
| 2 | Tool-round prose is published unless a discard policy exists | **Held (V)** | `agent_loop.py:750-762`. `tool_round_output_policy` is defined only in `visualizers/loop_capability.py:109`, `partner_group/capability.py:122` and `course_study/capability.py:422`, not in lesson. The existing discard-policy pattern makes Alternative B's "unless a policy is added" a small, solved cost. The real B hazard is unit ids unknown at call time. |
| 3 | Units stamped at insert; cancel path separate; id format | **Held (V)** | `executor.py:1184-1204`; cancel `:1390-1411`; `units.py:69-75`. The id format is `{ordinal}-{8hex}` (F13). |
| 4 | Metadata unchanged and untruncated; no other drop | **Held (V)** | `sqlite_store.py:2794-2814`, insert `:2346-2364`; `event_preview.py:14-15`. The only metadata redaction is `provider_response_state` and `model_turn` (`provider_response_state.py:21`). |
| 5 | Selection Tutor whitelist; grounding requirement | **Held (V)** | `_turn_runtime_shared.py:1195-1225`; `_selection_is_grounded` `:1307-1322`; resolution `:1325-1371`. Whether the figure Ask path can reach it is F5. |
| 6 | Coordinator disabled when audio is off; target kinds; return and completion | **Held (V)** | `explanation.ts:314-315` (only checkpoint events pass when `!enabled`). `explanation-types.ts:10-13` has two kinds. `:211-215`, `:274-293`, `:464-472`, `:507-516` confirmed. Nothing in the figure design requires editing them; the observer-only rule is coherent. |
| 7 | Speech playback exposes only start, end, error, stop | **Held with qualification (V)** | `speech-playback.ts:7-11`; underlying audio does have `duration` (F17). |
| 8 | Two places copy `lesson_units`; a third place may exist | **Partly held (V)** | F6. |
| 9 | `LessonUnits` mount point, error boundary, behavior when units do not render | **Held (V)** | The boundary wraps the whole body with a `WholeMessage` fallback (`LessonUnits.tsx:80-86, 231-237`). A per-unit `<div>` at `:184-225` is the natural mount, after `AssistantResponse`. When `units` is null (`:145`), the whole-message path has no unit host, so CUJ 4's "Figure unavailable" note has nowhere to render in that case. Figures must also wait for `!plan.provisional`. Ordinal keys `u-index` (`:152`) persist DOM nodes across rebuilds, so the figure key must carry the hash. |
| 10 | Flag defaults and stale docs | **Held (V)** | Defaults true at `runtime_settings.py:44-52`; stale docstring `:1548`; env tuple `:954-966`; normalisation iterates the defaults `:1415-1417` and `:1550`. `LessonExperienceFlags` (`sessions.py:47-54`) is fixed, so a new key is dropped (`:91,105`). `config.md:240` is stale. In `session-api.ts`, the `disabled` literal (`:32-37`) and the `LessonCapabilities` interface (`:9`) also hand-list flags, not only the mapper at `:44-58`. |
| 11 | Plugin protocol and registry; non-agentic core entry registrable | **Held (V)** | Registering is easy. `agentic` (`protocol.py:43`) and `core` (`:44`) exist, with precedent at `builtin.py:290,308`. The catalog lists it. Reuse is thin, because: `PayloadValidator` takes a raw `str` (`protocol.py:124`), so `validate_lesson_figures(metadata, units)` falls outside the protocol; the manifest requires a non-empty `prompt` for a model-never-called plugin (`:42`); `payload_schema` is capped at 32,000 characters; nothing in the product calls `registry.get("figure_plan")`; and if a user disables a core plugin, `get` returns None (`registry.py:62-70`) with undefined effect on figures. |
| 12 | Route budget script: do lazy chunks count? | **Answered (V + I)** | `scriptChunks` matches only `<script src=...js>` in the server HTML (`route_budgets.mjs:100-108`). The script requests `/chat` against an unreachable backend (`:82`), so no lesson message renders. A lazily loaded figure chunk is therefore not measured. Static imports (TS validator, `LessonUnits.tsx` edits) are. `perf:check` cannot produce the "lazy chunk size (gzip)" the acceptance spec §3 promises, so the spec needs a separate measurement mechanism. |
| 13 | Checkpoint strictness; silent read failure | **Held (V)** | `learning_experience.py:24,37-38,117-123`; `learning_mode.py:69-76` returns None on `ValidationError`. |
| 14 | E2E fixture stack | **Partly checked** | `turn_fixture.py` streams text only (`:132-143`). `explainer-server.py` has `seed_home` (`:201`) and no message seed. `e2e-fixture-stack.mjs` has the `--explainer` mode (`:27,185`). No seeding for `metadata` exists (F8). I did not check the canned-tool-result claim beyond this. |
| 15 | Layering and test gates | **Partly checked** | `.importlinter` has three contracts (core-purity, no-api-backimports, app-adapter-direction). None restricts `deeptutor.visualizers`. `.dependency-cruiser.cjs` has six rules, including `lib-does-not-depend-on-ui` and `no-circular`. `package.json` `check:fast` runs contracts, architecture, typecheck, node tests, unit tests, lint and `i18n:check`. The `--max-warnings 0` lint step in A11Y-10 is not in `check:fast`. I did not read `i18n_audit.mjs`. |

## 3. Owner challenge questions answered

**Q1, baseline stability.** It is convenient, not stable. It is deterministic and cheap, which is good for internal validity. It is not the shipped Rung 0 (F4). It cannot say whether a figure helps the audio Explainer, the interruption flow with narration, or learners who will not read.

**Q2, isolation of each rung.**
- A to B does isolate the figure representation, but confounds added information. The figure and text version in B/C show code-computed numbers. The design never says Arm A's authored text contains the same worked values. If A lacks them, the contrast is information, not representation.
- Latin square: with 3 topics by 3 arms and one topic per arm per participant, six sequences cannot balance both order and the topic-to-arm pairing. The protocol says topic and order enter the model. With n = 12 it cannot separate them.
- Carry-over is only partly controlled.
- The text version is in both B and C, so the C-versus-B contrast is the visible reveal, which is clean. Stepping also changes time on task.
- Scripted clarification is identical across arms, but it is an authored answer, not a tutor answer, so tutor quality is not measured.

**Q3, fixed templates.**
- The three templates map one-to-one onto the three evaluation scenarios. The template set was built from the test scenarios, so it will pass its own test and says nothing about unseen topics.
- `process_flow_v1` already is a flexible graph (F9).
- A flexible kind covers any graph-shaped topic. The design's deferral is defensible on cost, but E2's five prompts include only one unseen-style topic (the negative control).
- The deferral is justified for Rung 1. It is not tested.

**Q4, reuse of visualization machinery.** There is no second protocol, but the reuse is nominal (claim 11). Real work happens in a new record-level validator, a mirrored TS validator, a new renderer id and a new web component. Registration gives a catalog entry and a manifest, plus a per-user-disable question that has no defined behavior. ADR-2's own fallback ("a standalone validator module") would be nearly as cheap and cleaner.

**Q5, unnecessary agents, state, persistence.** No agent. Extra surface:
- `provenance.prompt_version` and `model_binding` for a producer that does not exist;
- a 23-code reason enum, including `timeout` and `provider_error`;
- server `lesson.figure` logging with no server code path;
- a registry entry nothing reads;
- `sessionStorage` pointer persistence, which is optional;
- `session_id` and `message_id` redundancy.
Also the whole backend item set of F3.

**Q6, interruption and replay.**
- **Audio off.** Walkthrough A is coherent. Notes: the pointer persists across Ask. Selection clears when stepping Back. The unit div's key handlers act only on the unit itself (`LessonUnits.tsx:156,191`), so they do not collide with inner controls.
- **Audio on.** Walkthrough B matches the coordinator code. `INPUT_RETAINED` calls `interrupted()` (`explanation.ts:416-426`), and `returnHome` targets the first non-completed unit. There is no skipped or duplicated step because the figure never dispatches.
- **Not specified.**
  - Ask with no DOM Range (F5).
  - Two browser tabs: the `sessionStorage` pointer is per tab, the preference is `localStorage`; there is no conflict, but it was not discussed.
  - Narrow screens: Little Aven overlay is tested at 320/768 px, which is good.
  - The busy Little Aven thread: code answers it (F5).
  - Reload: units restore as `uncertain` and resume at unit 0, so the figure pointer and the audio position can disagree after reload. This is acknowledged as an existing gap.
  - E0's audio-off protocol never exercises the audio-return path.

**Q7, can the evaluation support its conclusions?** Briefly, from the protocol, which is outside my range.
- n = 12 pilot SE for d_z is about 0.30. The futility rule (B−A point estimate < 0.3 SD) would stop a true d_z = 0.5 effect about one time in four.
- The decision table has no row for 0.3 to <0.4 SD.
- "SD" is undefined: between-subject SD or d_z.
- The effect "worth building for" is 0.4 SD, but Phase L is powered for d_z = 0.5.
- E2 five prompts cannot support a rate, which the protocol already says.
- The O8 cap ambiguity can double calls.
- Over-claims: "stop. Do not build further" from a pilot estimate; the custom continuity item is unvalidated.

**Q8, enforcement.** Enforced by a mechanism: SEC-1 to SEC-6, SEC-9, SEC-13 (fixtures) and A11Y-1 to A11Y-4 and A11Y-9 (component tests). Hopes or `[U]`:
- SEC-10's lint rules ("if enabled");
- A11Y-5 contrast automation ("if tooling exists");
- A11Y-10's new CI step;
- SEC-15 and SEC-16 (manual checklists);
- the plans-per-hour counter (no producer);
- SEC-8's pre-parse byte check (F12).

**Q9, Claim 3 smuggling.** None found. Excalidraw, boards and operation logs appear only in rejected or deferred sections. `source_revision` is a content hash, not a board revision. No coordinate fields exist.

Over-reach, though, is in F3 (a full product path before the experiment) and F2 (storage and protocol resolved without the owner).

## 4. Traceability notes (supporting file)
- The counts add up. 3+17+4+1+1 = 26. The status counts 23+1+1 cover S01-S25.
- Rows marked "Resolved in design" that cite text which does not resolve them:
  - S19 relies on a busy-thread `[U]` that the code answers (F5).
  - S20 and S24 are marked resolved while asking reviewers to verify.
  - S25's "limit of 4 newly revealed elements" is a warn-only `[H]` and conflicts with F10.
  - S07's "can write only the key" has no write path in S1 (F8).

## 5. Read receipts
Design and supporting files read in full:
- `spec/egm/design_draft_teaching_board_rung0_2.md` (1-300)
- `teaching_board_rung0_2/review_brief.md`
- `teaching_board_rung0_2/adr_lesson_figures.md`
- `teaching_board_rung0_2/acceptance_spec.md`
- `teaching_board_rung0_2/experiment_protocol.md`
- `teaching_board_rung0_2/interruption_walkthrough.md`
- `teaching_board_rung0_2/owner_decisions.md`
- `teaching_board_rung0_2/traceability.md`

Persona, standard and template:
- `plugins/cache/egm/egm/0.1.0/agents/structural.md`
- `resources/document_standards/feature-spec-standard.md`
- `skills/egm-draft/references/design_doc.md`

Link targets opened at line 1-3 only:
- `concepts_brief_teaching_environment.md`
- `concepts_brief_teaching_environment_v0_pre_review.md`
- `goldfish_raw/teaching_environment_brainstorm_synthesis.md`
- `concepts_brief.md`
- `research/rung0-2-design/recon_frontend.md`
- `research/teaching-environment/pedagogy_and_patterns.md`

Code, all under `C:\Users\Govin\Desktop\deeptutor\DeepTutor`:
- `deeptutor/capabilities/lesson/loop.py` (1-101)
- `deeptutor/capabilities/lesson/units.py` (55-95)
- `deeptutor/agents/loop/agent_loop.py` (735-775)
- `deeptutor/services/session/turns/executor.py` (1175-1215, 1385-1415)
- `deeptutor/services/config/runtime_settings.py` (38-57, 1540-1556, and grep of 954-966, 1392-1417)
- `deeptutor/services/session/_turn_runtime_shared.py` (1190-1229, 1300-1380)
- `deeptutor/services/session/sqlite_store.py` (2340-2370, 2785-2815, and grep)
- `deeptutor/services/session/event_preview.py` (1-40)
- `deeptutor/services/session/provider_response_state.py` (grep)
- `deeptutor/services/session/learning_experience.py` (15-135)
- `deeptutor/services/session/learning_mode.py` (55-95)
- `deeptutor/api/routers/sessions.py` (40-110, and grep)
- `deeptutor/visualizers/protocol.py`, `registry.py`, `builtin.py` (56-105, 270-320), `tool.py` (grep)
- `deeptutor/visualizers/loop_capability.py` (grep)
- `deeptutor/testing/turn_fixture.py` (grep)
- `.importlinter`

Web:
- `web/lib/speech-playback.ts` (1-30)
- `web/lib/session-api.ts` (30-80)
- `web/features/chat/model/explanation.ts` (205-520)
- `web/features/chat/model/explanation-types.ts` (1-40)
- `web/features/chat/ChatStateAdapter.tsx` (1366-1396, 2095-2120)
- `web/features/chat/messages/ChatMessageList.tsx` (940-970)
- `web/components/chat/home/LessonUnits.tsx` (80-238)
- `web/components/chat/home/SelectionLearningLayer.tsx` (120-220)
- `web/features/chat/components/ChatWorkspace.tsx` (1830-1890)
- `web/components/quiz/QuizFollowupTabBody.tsx` (600-630)
- `web/scripts/route_budgets.mjs` (full)
- `web/.dependency-cruiser.cjs` (grep)
- `web/package.json` (grep)
- `web/tests/e2e/fixtures/explainer-server.py` (grep)
- `web/scripts/e2e-fixture-stack.mjs` (grep)
- Grep over `web` for `lesson_units`/`lessonUnits`.
- `spec/backend/services/config.md` (grep).

Not read: `.env`, `data/`, `azure-openai-setup.json`, secrets. Not checked: `i18n_audit.mjs`, `request_preparer.py:181-192` (tutor tool-free), `explorations.py:125-145`, the `web/context/ExplanationContext.tsx` snapshot fields, and everything web-sourced in the research files.
