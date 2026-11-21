<!-- Raw Goldfish report. Reviewer: egm-design. Task id (agentId): a80450197d68fdbc2. Status: completed. Range FeatureRange 1-279. Standard feature-spec-standard.md. Persona note: reviewer reports egm-design.md was absent and it used agents\design_critic.md. Read receipts are at the end of the report. Written verbatim by the synthesizer (hand-back indentation removed). -->

# Design Critic review: FeatureRange (lines 1 to 279) of design_draft_teaching_board_rung0_2.md

Standard: `feature-spec-standard.md` (alternatives rule, risks and limits, problem statement, goals and non-goals, architecture, mitigations).
Persona: `egm-design.md` was absent, so I used `agents\design_critic.md`.

## Verdict

The range meets the standard's headings. It has a problem statement, goals and non-goals, an architecture, eight alternatives with reasons for rejection, and an NFR summary. The Claim 3 deferral is mostly honored.

It has real design defects, though, and I found no Blockers. The biggest is that the design never says how an authored figure plan gets into a message row. Several specified limits contradict each other. The experiment has a construct-validity flaw in the Claim 2 resumption measure. Its futility and power rules are weaker than the document presents them. The "reuse the visualizer protocol" claim is thinner than ADR-2 states.

**Verified in code** means I read the cited line myself. **Inferred** means reasoning from verified code or from the documents.

## Findings

### F1. No mechanism for attaching an authored plan to a message row (Major)

- **Lines:** 35, 142, 161, 196; also O5 in `owner_decisions.md` and SEC-7 in `acceptance_spec.md`.
- **Problem:**
  - The design says plans are "seeded into sessions" and "validated on write". It names no production path that writes `lesson_figures`.
  - ADR-7 defers any live planner. SEC-7 forbids a new endpoint. Line 272 under Future Improvements defers "the attach method".
  - Yet E3, E4, E5 and E0 all need a message with a valid record.
  - The record includes `message_id` and `source_revision`. `message_id` does not exist until `add_message` returns. The metadata merge happens before that call.
  - "Validate on write" therefore has no writer in Rungs 1 and 2, except test seeding.
- **Evidence (verified):**
  - `executor.py:1184-1212` builds `assistant_provider_metadata` before `store.add_message`.
  - `sqlite_store.py` has `_add_message_sync` at 2310 and an `UPDATE messages` only for parent pointers (521, 2715). I found no method that updates a message's metadata after insert.
  - `web/tests/e2e/fixtures/explainer-server.py:201-216` (`seed_home`) seeds settings and a model catalog only. It does not seed messages.
  - `deeptutor/testing/turn_fixture.py:137,184` streams text with `tool_calls=None`.
  - O5 option (a) therefore does not do what the file claims. The fixture server cannot write message metadata.
- **Recommendation:**
  - State the attach path now. Either a test-only store helper that inserts a whole assistant message with `lesson_units` and `lesson_figures` together, or a narrow metadata-merge method.
  - Drop `message_id` from the stored record, or define who fills it. Compute `source_revision` and `unit_hash` from the seeded text at seed time.
  - Define "validate on write" as "the seeding helper calls the validator". Do not describe it as a production gate.

### F2. A freshly streamed lesson will not show a figure without a refetch (Major)

- **Lines:** 125, 145 (the "two copy points" claim); CUJ 1.
- **Problem:** The design says `lesson_units` has two copy points (`ChatStateAdapter.tsx:2108` and `QuizFollowupContext.tsx:976`). There are four, and the other two are the DONE-event paths. `lesson_figures` is attached after the turn, so the DONE payload cannot carry it. A learner who watches the lesson stream sees no figure until the session is reloaded or refetched. The design does not say so.
- **Evidence (verified):**
  - `ChatStateAdapter.tsx:2108-2110` (history) and `:2308-2323` (DONE: `doneMeta?.lesson_units`).
  - `QuizFollowupContext.tsx:495-502` (DONE) and `:976-977` (history).
- **Recommendation:** List all four sites. State the live-turn behavior, for example that figures appear only on a settled message after a refetch or reload. Add it to CUJ 1 and E4.

### F3. The LessonUnits mount point is wider and narrower than the design assumes (Major)

- **Lines:** 100, 145, CUJ 4 and CUJ 5.
- **Problem:**
  - **(a)** `LessonUnits` falls back to `WholeMessage` whenever units are not usable. That covers streaming, think tags, an invalid `lessonUnits` and a `fallback` status. It then renders no per-unit DOM. CUJ 4's "Figure unavailable" note and the text version have nowhere to mount in that case.
  - **(b)** In `ChatMessageList`, `LessonUnits` is used only when `lessonReader` is true and the text block equals the whole message (`:1243-1246`, `:1259-1260`). Messages with interleaved tool segments never mount units, so they never get figures.
  - **(c)** `LessonUnits` is also used in `QuizFollowupTabBody.tsx:618`, with a different `onExplore` handler. A figure mounted inside `LessonUnits` appears there too. Ask has no wiring there.
  - **(d)** The existing handler is `onExploreUnit(messageId, unit, text)` (`ChatMessageList.tsx:721`). It has no question-text parameter. The ADR-6 Ask therefore needs a new callback through `ChatWorkspace`, two `ChatMessageList` prop chains and the quiz consumer. The architecture diagram does not show this.
- **Evidence (verified):** `LessonUnits.tsx:58-70, 88-145`; `ChatMessageList.tsx:949-970, 1243-1260, 721`; `ChatWorkspace.tsx:2862`; `QuizFollowupTabBody.tsx:474, 545-553, 618`. The component boundary `UnitsBoundary` is whole-message and logs "showing the whole message" (`LessonUnits.tsx:72-86`). That part of CUJ 5 is correct.
- **Recommendation:**
  - State that figures exist only on settled, valid-units, `lessonReader` messages.
  - Decide whether the quiz follow-up surface hides them.
  - Add the Ask callback plumbing to the architecture and to the file list.
  - Rewrite CUJ 4's note as "rendered only when units render".

### F4. Stated plan limits contradict the template bounds (Major)

- **Lines:** 169, 170, 174, 176.
- **Problem:**
  - **(a)** `mlp_backprop_v1` allows 4 layers and 6 nodes per layer. That is 24 nodes. A fully connected net of that size has 6x6x3 = 108 edges. The hard cap is 48 edges. The flexible kind (option B) "within the same bounds" would be invalid by construction. That undermines E2 P1.
  - **(b)** The soft limit of 4 newly revealed elements per step conflicts with the natural forward-pass step of revealing a whole layer plus its edges. The design does not say whether edges count as elements.
  - **(c)** The line 172 table says `alt_text <= 160` and `title <= 2000`. The code and SEC-3 say title <= 160 and alt_text <= 2000. The table has them swapped.
  - **(d)** Line 168 says `preset` is omitted for `process_flow_v1` and `circle_parts_v1` "where the plan carries nodes". Line 169 says only `process_flow_v1` and the graph kind carry nodes. How `circle_parts_v1` is parameterized is not stated.
  - **(e)** A finite-difference check on `relu` can false-fail at a kink. Inputs and weights with one decimal can land a pre-activation exactly on 0, where the analytic gradient and the central difference disagree. The design needs a rule that rejects presets that sit on a kink.
- **Evidence:**
  - (c) verified: `tool.py:124-128` has `title[:160]`, `alt_text[:2000]`.
  - (a), (b), (d), (e) are inferred from the document's own numbers and from arithmetic.
- **Recommendation:** Reconcile the limits (raise the edge cap, or cap layers and widths so the product fits). Define "element" for the soft limit. Fix the title and alt_text limits. Specify the `circle_parts_v1` parameters. State a kink rule for relu.

### F5. The Claim 2 resumption measure is undefined for Arm B (Major)

- **Lines:** 21-22, protocol section 5 (not in my range, but it carries the Claim 2 claim at line 22) and protocol section 9.
- **Problem:**
  - Resumption accuracy is "learner states or points to the next unseen step".
  - In Arm B (complete figure) every element is visible and there is no unseen step.
  - Arm A has no figure at all, and its question is typed rather than clicked.
  - The Claim 2 threshold (C minus B, +15 pp on resumption) therefore compares different objects and different actions. It is not an isolated reveal contrast.
- **Evidence (inferred):** `experiment_protocol.md` lines 79 and 233.
- **Recommendation:**
  - Define resumption in terms that exist in both arms, for example "state which step of the text version you were on" or "answer a question about the content after step 3".
  - Or drop resumption from the Claim 2 stop rule and use only transfer.
  - Make the question modality identical in A, B and C. Use the element list in all figure arms, and a text list in A.

### F6. The A vs B arm contrast is blurred (Major)

- **Lines:** 35 ("A: no figure"), 40.
- **Problem:** The design says Arm A has "no figure". Protocol section 3 says Arm A has "text, KaTeX, Mermaid where the authored lesson uses them". Whether A contains a diagram is left to the author's discretion, per topic.
  - For photosynthesis this changes the question from "figure versus none" to "template figure versus Mermaid".
  - The baseline is stable (fixture, no audio, no model) but it is also an authored best case written by the people testing the figure.
- **Answer to challenge 1:** The baseline is convenient more than stable. It is reproducible. It does not tell us what a real Explainer user would gain. Audio, live-model variance, real lesson text and mastery context are all excluded.
- **Recommendation:**
  - Fix Arm A's content rule per topic in advance. For example, "no diagram of any kind, Mermaid included", with a separate exploratory Mermaid arm.
  - State that the conclusion applies only to authored, audio-off lessons.

### F7. Pilot futility rule and Phase L power (Major)

- **Lines:** protocol sections 6 and 9, referenced by lines 21-22.
- **Problem:**
  - **(a)** With n=12, d_z has a standard error of about 0.30. A rule "stop if the point estimate for B minus A is below 0.3 SD" kills a true 0.5 effect about a quarter of the time.
    - "Stop. Do not build further." is the strongest action in the design.
    - It rests on the point estimate of a pilot the protocol itself says cannot detect effects under about 0.8.
    - The 0.3 to 0.4 gap has no rule.
  - **(b)** Phase L is sized for d_z = 0.5 (about 0.85 power at n=36). The stated smallest effect of interest is 0.4 SD. Power at 0.4 is about 0.67 for one comparison, and about 0.56 for each of two comparisons at alpha 0.025. The study is underpowered for its own threshold.
  - **(c)** d_z is not the effect-size metric when each participant sees a different topic in each arm. Topic difficulty is a random noise source in the contrast, and the paired-design planning numbers understate the needed n.
  - **(d)** The delayed tests for all three topics fall in one later window. That is a carry-over and interference source. Each pretest is also an exposure to the topic.
  - All of the power numbers are my normal-approximation recomputation (inferred).
- **Recommendation:**
  - Make the pilot report intervals and usability findings only. Make the stop decision on a CI-based rule, or on confirmation by a second sample.
  - Re-size Phase L to the smallest effect of interest (about n=55 for one comparison at 0.4 and 80% power).
  - Separate delayed tests by topic or by session.

### F8. The "reuse the visualizer protocol" claim (ADR-2) is thinner than stated (Major)

- **Lines:** 41, 160-161, 196, 233-235 (Alternatives B and C).
- **Problem:** What is actually reused is the manifest class and a `Callable[[str], tuple[bool, Any, str]]` validator.
  - There is no producer in Rungs 1 and 2.
  - The browser has a second, separate TypeScript validator and a separate render path.
  - Nothing in production calls the Python plugin. Its use is seeding validation and the E2 scratch script.
  - Wrapping it as a registry entry adds user-facing surface the design has not accounted for.
- **Evidence (verified):**
  - `registry.py:29-31` adds every core plugin to `installed`.
  - `registry.py:62-70` and `:82-87`: users can disable a core plugin (`set_enabled`). `get()` then returns None under the default `require_enabled`. A write-time validator reached through `registry.get("figure_plan")` would silently fail for a user who disabled it.
  - The `[U]` on line 65 is resolvable now. `public_catalog()` (`registry.py:72-80`) does not filter on `agentic`, and `/api/visualizers` returns it (`routers/visualizers.py:44`). Core, non-agentic entries (`manim_video` and `manim_image`, `builtin.py:290,308`) already appear there. Registering `figure_plan` is mechanically feasible, but it will appear in the catalog and the settings UI.
  - `tool.py:91` confirms non-agentic entries are excluded from the model tool.
- **Answer to challenge 4:** It reuses the pieces, but not a protocol that anything consumes. The design's own "reverse" condition in ADR-2 already concedes a standalone validator module may be better. I would take that option now: a plain function `validate_lesson_figures(...)` and a JSON Schema file, with no manifest and no catalog entry. If the registry route is kept, call the validator directly and do not go through `registry.get`.
- **Recommendation:** Resolve `[U]` using the code facts above. Decide between the standalone validator and the registry entry, and say which one produces the settings-UI change.

### F9. Alternative B's main objection is stated more strongly than the code supports (Nit)

- **Lines:** 213.
- **Problem:** The "prose is published unless a discard policy is added" objection ignores that the Visualize capability already solved it.
- **Evidence (verified):**
  - `agent_loop.py:750-762` is as the design says.
  - `visualizers/loop_capability.py:22,109` defines `tool_round_output_policy` that discards the prose.
  - `partner_group` and `course_study` do the same. The Lesson extension has none (it appears nowhere in a grep for `tool_round_output_policy`). The hook is a short function, not a large change.
- **Recommendation:** Say that this objection is cheap to remove. Keep the other reasons (unit ids unknown at call time, token competition, usage not separable).

### F10. Route budget gate may not measure the new code (Major)

- **Lines:** 66, 127, 261-262.
- **Problem:** The only automatic route size gate counts `<script src>` tags found in the server-rendered HTML. A `next/dynamic` chunk (especially with `ssr:false`) is typically not referenced there.
  - The "any `/chat` budget failure blocks" rule can pass vacuously while the real user download grows.
  - The design gives the lazy chunk no numeric ceiling. It only says to "report" it.
- **Evidence (verified):** `route_budgets.mjs:100-108` (HTML scan) and `:13-14` (`/chat` budget 1020 KB). Whether a dynamic chunk appears in that HTML is inferred from how Next renders.
- **Recommendation:** Add an explicit gzip ceiling for the figure chunk and a first-open latency number. Do not rely on `perf:check` for it.

### F11. Alternative H's evidence is weaker than stated (Nit)

- **Lines:** 249.
- **Problem:** "No duration or time events exist" is true of the playback callbacks. It is not true of the underlying audio object.
- **Evidence (verified):** `speech-playback.ts:2-6` defines `SpeechAudio` with `currentTime`, `duration` and `onseeking`. `:7-11` exposes only start, end, error and stop.
- **Recommendation:** Say "the wrapper does not surface them". R2-c is then a smaller change than line 249 implies. Rejecting it on learner-pacing grounds still stands.

### F12. Labels and facts to correct (Nit)

- **Lines:** 66, 127, 82, 100, 126.
- `route_budgets.mjs` counting HTML scripts, the 1020 KB budget value, `explanation.ts` `home_unit` and the checkpoint strictness were verified by me. They can carry `[V]`. Measured size of `/chat` stays unverified.
- Line 119 and line 125 are `[V]` and held. Line 123 (checkpoint) held: `learning_experience.py:24,37-38,117-123`, `extra="forbid"`, `v: Literal[1]`, 64 KiB.
- Line 82 cites "`explanation.ts:464-472`" for completion. I did not read that range. I read `:205-335` only.
- **Recommendation:** Upgrade `[V*]` to `[V]` where verified, and mark line 82 as `[V*]` if not re-read.

### F13. Complexity relative to the experiment (Major)

- **Lines:** 35, 130-196; answer to challenge 5.
- **Problem:** The design adds, in two languages, two validators, three calculators with a pure-Python reference, a finite-difference verifier, a layout engine, a text-equivalent generator, a stepper, a selection model, a `dt:figure` event layer, a preference, a flag, contract regeneration and i18n in six languages.
  - For a 12-person pilot with three scenarios that are authored by hand, a hand-authored static SVG per scenario would test Claim 1.
  - A single hand-authored step list would test Claim 2.
  - The calculators and verifier exist to defend against numeric errors that authored values (checked once by a reviewer) cannot have. They matter for a live planner, which is out of scope.
  - The design's own gate means all this code is written before E0 shows whether visuals help.
- **Answer to challenge 5:** Persistence is one metadata key (fine, no new table). The excess is code surface, and the Python validator and registry entry are unused in production (F1, F8).
- **Recommendation:**
  - Offer the owner a cheaper rung 1 and 2 as an explicit option: static authored typed SVG with a step list and no calculators.
  - Build calculators and the verifier only when E2 supports model-chosen parameters.
  - Keep the Python validator only if the E2 script needs it.

### F14. Interruption specification gaps (Major)

- **Lines:** 82, 88, 188; answer to challenge 6.
- **Verified** against `explanation.ts:205-335`:
  - The coordinator ignores events when it is disabled (`:314-315`).
  - `beginTarget` and `interrupted` bump the epoch (`:211-215,227-236`).
  - `returnHome` picks the first non-completed unit (`:274-293`).
  - So the walkthrough's "figure is a read-only observer, pointer unaffected" holds. The pointer is outside the coordinator state machine. No skipped or falsely completed step arises from coordinator events.
- **Gaps (inferred):**
  - **(a)** After `returnHome` the coordinator re-narrates a different unit than the one whose figure the learner is looking at. The walkthrough accepts this, but the learner can see a figure at step 3 while hearing unit 2. The design calls it "not an error" without a test for confusion, and E0 has no measure of it.
  - **(b)** In an audio lesson the clip narrates the whole unit while the figure sits at step 1 (CUJ 2). The learner hears content about elements not yet drawn. The design lists it (F15, line 127 of the acceptance spec) but gives no mitigation, and Arm C is the default stepwise display.
  - **(c)** `sessionStorage` is per tab, so two tabs hold independent pointers. That is safe. `localStorage` for the preference has no cross-tab sync, so tab B can show a stale preference. State that this is accepted.
  - **(d)** A rebuilt unit set keeps DOM nodes keyed by ordinal (`LessonUnits.tsx:152`: `u-${index}`). Pointer state must be keyed by the plan identity, not held in an ordinal-keyed component's state, or a regenerated unit will inherit the previous unit's step. The design specifies the key but not that the state must not live in an index-keyed child.
  - **(e)** The busy-thread behavior of `sendMessage` stays `[U]`. If Ask silently drops a question while Little Aven is generating, the clarification task fails and the failure is attributed to the figure.
- **Recommendation:** Add (a) to the E0 log analysis. Add a test for (d). Resolve (e) by reading the controller, since it is read-only to check, before E0.

### F15. Security and cost controls: where enforcement is thin (Major)

- **Lines:** 258-262; answer to challenge 8. Reviewed from the acceptance spec as the range's NFR summary points to it.
- **Problem:**
  - **SEC-10, SEC-11:** The control is a source-grep test and a lint rule that is itself marked `[U]`. A grep test for `fetch`, `href`, `src` in the new files is a weak check. SVG markup uses `href` legitimately and a plan string could reach a React prop without matching.
  - **SEC-14:** The Ask question carries model-written or author-written labels into a tutor prompt. The spec itself says the mitigation "reduces, and does not remove" injection. Authored fixtures make this low risk now. A live planner raises it, and the design should say that this ID is not enforced until then.
  - **A11Y-5, A11Y-8:** The contrast and CJK checks are `[U]` or manual.
  - **Costs:** There is no cost control in the browser path, because there are no model calls. The limits in the cost section apply only to a scratch script and are decision rules. The "<=30% of lesson turn tokens" and similar numbers are provisional and unmeasured.
  - Accessibility has no hard stop other than the manual audit before E0.
- **Recommendation:**
  - Mark which IDs are enforced by automated tests and which by manual review.
  - Replace the grep test with a typed render-model (plan strings only reach React text children) plus a lint rule or type test.
  - Say plainly that audio-only learners get no figure information (A11Y-6). It is acknowledged and should stay visible in the design's NFRs.

### F16. Authorization boundaries and Claim 3 (no finding, notes)

- **Authorization:** The status line says no implementation is authorized. The gates in the protocol (G0 to G4) are consistent with it. I did not find a place where the range authorizes code, installs, live runs or commits.
- **Over-reach, one item:** The ADR-8 plan to edit `runtime_settings.py:1548` and `spec/backend/services/config.md:240` is a code and spec change inside the same implementation change. It is consistent with G1 but is itself a change to documents the owner has not seen. O10 is correctly an owner gate.
- **Claim 3 / Excalidraw (challenge 9):** I found no operation log, executor, board target, revision counter, canvas dependency or freehand requirement in lines 1-279.
  - **Closest items, none of them Claim 3:** the `layer` integer (0 to 7) is a layout hint rather than a coordinate. `source_revision` is a content hash, not a board counter. `dt:figure` events are local only.
  - **One residue to watch:** `provenance`, `session_id`, `message_id` and a full `envelope` in each record is a miniature artifact store. It is more structure than the experiment needs.
- **Generative UI:** Lines 55 and 29 do not rely on the deferred investigation.

### F17. Fixed templates sufficiency (challenge 3)

- **Answer:** The three templates are enough for the three authored scenarios, which is the only thing Rungs 1 and 2 need to show. They tell us nothing about whether model-chosen figures work, which E2 tests on five prompts.
- **What the flexible kind can express that templates cannot (inferred):** any graph-shaped explanation for which no template exists. The design rightly defers it (Alternative F) because the failure surface is larger.
- **Gap:** The justification at line 238 ("may suffice; E2 compares them") cannot be answered by E2. Five prompts cannot compare two kinds. The stated 45% upper bound at zero failures applies, so E2 can only reject flexible planning on a gross failure.
- **Recommendation:** Say the deferral rests on build cost, not on evidence.

### F18. Challenge 2: does the comparison isolate each rung?

- A to B: not cleanly. Different topics per arm (topic difficulty is confounded with arm within each participant), the Mermaid ambiguity (F6), and a scripted clarification identical in answer but not in how it is asked (typed in A, clicked in B and C).
- B to C: isolates the stepper only if the text version is identical (it is). The resumption measure does not apply in B (F5). Transfer is the only clean measure.
- Order and carry-over: Latin square handles order balance. Fatigue across three lessons in one sitting is acknowledged.

### F19. Challenge 7: can the evaluation support its conclusions?

Over-claimed or weak:
- The futility stop (F7a).
- Phase L power for the stated smallest effect (F7b).
- Resumption measure (F5).
- Rater blinding: the figure arms are visually obvious to a rater who sees the sessions, and the design itself says the owner is unlikely to be blind for the interruption log.
- E2 is described honestly as a feasibility signal on five prompts. The rate bound (about 45%) is right.
- The pilot disclaimer ("a pilot result is never reported as a demonstrated learning effect") is good practice and appropriately cautious.

## Claims re-checked (of the 15)

| # | Claim | Result |
|---|---|---|
| 1 | Lesson turns own no tools; `augment_kwargs` is a no-op | **Held** (`lesson/loop.py:40,87-95`) |
| 2 | Tool-round prose published unless a discard policy exists | **Held** (`agent_loop.py:750-762`). The lesson extension defines no `tool_round_output_policy`. Visualize, partner_group and course_study do. See F9 |
| 3 | Units stamped at insert from final text; cancel path | **Held** (`executor.py:1184-1204`, `:1390-1411`; `units.py:69-75`, id format `{ordinal}-{hash[:8]}`). The metadata is merged before `add_message`, which matters for F1 |
| 4 | Metadata read unchanged; event preview applies to events only | **Held for the store** (`sqlite_store.py:2794-2814`; `event_preview.py:14-15`). I checked `sessions.py`. It only pops provider-private keys (`provider_response_state.py:111-118`) and does not cap other keys. I did not check other serializers or web adapters beyond the copy points |
| 5 | Selection Tutor whitelist and grounding | **Held** (`_turn_runtime_shared.py:1195-1225`, `:1307-1371`). Grounding raises if `selected_text` is absent from the stored source. The `is_active` check in `lesson/loop.py:42-55` excludes lesson generation on tutor turns |
| 6 | Coordinator disabled when audio off; target kinds; return behavior | **Held** (`explanation.ts:211-236,274-293,314-315`). Nothing in the figure design requires editing them, as long as the figure never dispatches. I did not read the completion rule at `:464-472` |
| 7 | Speech playback exposes only start, end, error, stop | **Held for the callbacks** (`speech-playback.ts:7-11`). The underlying `SpeechAudio` object has `currentTime`/`duration` (F11) |
| 8 | Two copy points for `lesson_units` | **Did not hold.** Four sites, two of them DONE-event paths (F2). I found no third place beyond those in `web/` (my first grep was truncated by a time limit, so the count may be incomplete) |
| 9 | `LessonUnits` mount point and boundary | **Partly held.** Boundary is whole-message (held). Mount conditions and the second consumer are not in the design (F3) |
| 10 | Flag defaults and stale docs | **Held.** `runtime_settings.py:44-52` all seven true; the docstring at `:1548` says "all off by default". `LessonExperienceFlags` (`sessions.py:47-54`) defaults all false and is a fixed model. `session-api.ts:45-53` reads each key with `=== true`. `lesson_flags()` returns false for a key missing from stored settings (`:1550`), so a new default-off key fails closed |
| 11 | Core non-agentic entry is registrable | **Held, with caveats** (F8). The catalog exposes it and users can disable it |
| 12 | Route budget counts dynamic chunks? | **Verified mechanism** (`route_budgets.mjs:100-108`: HTML script tags only). Whether a dynamic chunk appears there is inferred (F10) |
| 13 | Checkpoint strictness and silent read failure | **Strictness held** (`learning_experience.py:24,37-38,117-123`). I did not read `learning_mode.py:69-76`, so silent read failure is not checked |
| 14 | E2E fixture capabilities | **Partly checked.** The fixture server seeds settings only; the scripted model streams text with no tool calls. It cannot seed message metadata (F1) |
| 15 | Unit-test and layering gates | **Partly checked.** I read `web/.dependency-cruiser.cjs`. I did not read `.importlinter`, `i18n_audit.mjs` or `package.json` scripts. Nothing in the range depends on the rules I read |

## Internal consistency mismatches found

- `alt_text`/`title` limits: swapped at design line 172 versus `tool.py:125-127` and SEC-3 (F4c).
- Arm A content: "no figure" (line 35) versus "Mermaid where the authored lesson uses them" (protocol section 3) (F6).
- Twenty-four nodes at four layers by six nodes versus the 48-edge cap (F4a).
- Smallest effect of interest (0.4 SD) versus Phase L sized for 0.5 (F7b).
- Design line 168 and line 169 on which templates carry nodes (F4d).
- "Two copy points" (lines 125, 145) versus four (F2).

## Not checked

- `.importlinter`, `i18n_audit.mjs`, `package.json` scripts.
- The `explanation.ts` completion rule (`:464-472`) and `learning_mode.py`.
- `traceability.md` accuracy against S01-S26. I read it and it looks internally consistent. I did not re-verify the source synthesis.
- The Detailed Implementation Plan (lines 280-367), outside my range.
- Web-sourced claims `[X]`, which I cannot open.

## Read receipts

- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\teaching_board_rung0_2\review_brief.md`
- `C:\Users\Govin\.claude\plugins\cache\egm\egm\0.1.0\agents\design_critic.md` (`egm-design.md` absent)
- `C:\Users\Govin\.claude\plugins\cache\egm\egm\0.1.0\resources\document_standards\feature-spec-standard.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\design_draft_teaching_board_rung0_2.md` (lines 1-279)
- Supporting files: `adr_lesson_figures.md`, `experiment_protocol.md`, `acceptance_spec.md`, `interruption_walkthrough.md`, `owner_decisions.md`, `traceability.md`
- Backend: `deeptutor\capabilities\lesson\loop.py`, `deeptutor\capabilities\lesson\units.py` (lines 55-95), `deeptutor\agents\loop\agent_loop.py` (725-784), `deeptutor\services\session\turns\executor.py` (1170-1215, 1380-1420), `deeptutor\services\session\_turn_runtime_shared.py` (1190-1230, 1300-1375), `deeptutor\services\session\sqlite_store.py` (2310-2390, 2705-2730, 2780-2815), `deeptutor\services\session\event_preview.py` (1-60), `deeptutor\services\session\learning_experience.py` (15-145), `deeptutor\services\config\runtime_settings.py` (38-57, 1540-1556), `deeptutor\api\routers\sessions.py` (grep: flags model and metadata handling), `deeptutor\services\session\provider_response_state.py` (grep, 111-118)
- Visualizers: `deeptutor\visualizers\protocol.py`, `registry.py`, `tool.py` (80-149), `builtin.py` (150-180, 280-320), `api\routers\visualizers.py` (grep), `loop_capability.py` (grep), `agents\loop\pipeline.py` (grep)
- Web: `web\components\chat\home\LessonUnits.tsx` (28-229), `web\features\chat\messages\ChatMessageList.tsx` (935-975, 1230-1270, grep), `web\features\chat\model\explanation.ts` (205-335), `web\lib\speech-playback.ts` (1-30), `web\scripts\route_budgets.mjs`, `web\.dependency-cruiser.cjs`, `web\lib\session-api.ts` (grep), `web\features\chat\ChatStateAdapter.tsx` and `web\context\QuizFollowupContext.tsx` (grep), `web\tests\e2e\fixtures\explainer-server.py` (150-230), `deeptutor\testing\turn_fixture.py` (grep)
- Not read, per instruction: `.env`, `data/`, `azure-openai-setup.json`, secrets.
