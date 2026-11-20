# Teaching Environment Brainstorm Review: Synthesis

**Target:** `spec/egm/concepts_brief_teaching_environment.md` (not edited)
**Mode:** BRAINSTORM, six reviewers, fresh subagents, no parent context
**Raw reports:** `spec/egm/goldfish_raw/teaching_environment/<reviewer>.md`
**Repo:** branch `teaching-environment`, commit d29ff1789. Repo code is treated as authoritative over the brief and the evidence files.
**Scope note:** the deferred Generative UI proposal is not reopened. No prior Generative UI finding is treated as resolved here (see S05).

## Reviewer status and read receipts

| Reviewer (short code) | Task id | Tool calls | Status |
| --- | --- | --- | --- |
| `egm-design` (D) | ad657aac018b8232e | 13 | completed |
| `egm-codebase-details` (C) | a9302c3c13afb87c4 | 20 | completed |
| `egm-zoom-out` (Z) | a2698e4a979384490 | 13 | completed |
| `egm-comprehension` (N) | a1b18a116140ee18c | 25 | completed |
| `egm-implementation-readiness` (I) | ad91e08bdba4faf7d | 26 | completed |
| `egm-structural` (S) | ae874e84de5a4fe72 | 21 | completed |

All six read the brief and all three evidence files and spot-checked repo code. None re-verified every line citation in `repo_evidence.md`. Items that rest only on that file are marked "evidence file only".

## Bottom line

The brief is honest and mostly well labelled, and its repo claims about the coordinator, closed target kinds, preview caps and route budget check out. Its recommendation (Concept C, "board log with lanes") is larger than its own flagship needs. It is built on an "Explainer plans and owns" premise that the repo does not support. Its experiments cannot show the board beats the cheapest alternative. All six reviewers independently converge on: define where the visual decision and the writer live, add a stronger baseline, demote Excalidraw and its first spike, and replace the operation log with a per-unit stored plan until a second writer exists.

## Finding counts

| Severity | Count | IDs |
| --- | --- | --- |
| Blocker | 3 | S01, S02, S03 |
| Major | 17 | S04 to S20 |
| Minor | 4 | S21 to S24 |
| Nit | 1 | S25 |
| Ideas (no severity) | 1 | S26 |

Severity was normalized across reviewers. Where reviewers differed, the final severity and the split are stated in the finding and in the Disagreements section.

---

## Findings

### S01. Blocker. "The Explainer plans visuals and owns the sequence" has no home in the repo
- **Raised by:** D (Major), C (Blocker), Z (Major), N (Blocker), I (Blocker), S (Blocker). All six.
- **Evidence:**
  - Brief section 4 ("Explainer ... also acts as planner [P]") and section 5 ("The Explainer decides what to teach and when to ask for a visual").
  - Repo: `deeptutor/capabilities/lesson/explainer.py:1,24-30,39`. The narration "Explainer" is one tool-less completion (`max_tokens=1800`) that sees only `language, delivery_role, maximum_characters, question, target` (text). It rewrites unit text into a TTS script.
  - Lesson text and units come from the chat loop's `lesson` extension (`capabilities/lesson/loop.py:38-40`, `owned_tools = ()`) plus the `lu1` splitter. The coordinator only sequences and fences.
  - `ExplanationRequest` is references-only, `extra="forbid"` (`deeptutor/core/turn_request.py:148-166`).
- **Problem:** "the Explainer" is three existing things (lesson-generation loop, narration completion, page-local coordinator). The brief's single-owner promise never says which one plans visuals. Narration cannot see a board, so "point at this element" has no path.
- **Recommendation:**
  - Rewrite sections 4 and 5 against the real structure.
  - Pick the planning location. Four reviewers favor the lesson-generation loop emitting a typed per-unit plan (a tool in the `lesson` loop extension, like `submit_visualization`). N also lists "narration emits cue markers" as option (b). C also lists a derived execution turn (see Disagreements).
  - State how narration learns what is on the board (text reference at generation time, not a widened `ExplanationRequest`).
  - Relabel the current statements [P] or [U]. They are not [V].

### S02. Blocker. Where the single writer / executor runs and which side is authoritative is undefined
- **Raised by:** C (Blocker), S (Blocker), I (Major), N (Major), D (Nit, G5), Z (implicit in #4).
- **Evidence:**
  - `web/features/chat/model/explanation.ts:21`: coordinator is "page-local ownership only ... performs no I/O". Fence tokens `{experienceId, epoch, intentId, targetKey, targetRevision, jobId, attemptId}` exist only in the browser (`:34-40`, `:163-170`, stale drop `:319`).
  - Brief section 2 (executor "rejects any operation whose lesson intent is no longer current") and section 7 (server-side SQLite op log).
  - Checkpoint uses compare-and-set for multi-tab (`learning_experience.py`); the brief reuses none of it.
- **Problem:**
  - A server executor cannot see browser tokens. A client executor makes two tabs two writers and breaks "single writer".
  - One accepted or dropped board step could be recorded in two places that disagree, and a client-side stale drop leaves no server trace.
  - "One revision counter" (section 11) hides a second authority beside `targetRevision`, unit revision and checkpoint CAS revision (N).
- **Recommendation:**
  - Server validates schema and size at plan time and stores an immutable plan. The client applies the reveal, fenced by the coordinator token (I, S).
  - Define board revision as a function of the existing `targetRevision` plus step index rather than a new counter (D F2, N).
  - Define reload behavior (reload "remains silent" today) and say cross-device resume is a non-goal.
  - Give every accepted or rejected step a server-visible record with a reason code (see S14).

### S03. Blocker. No defined baseline, no kill criterion, and E5 cannot show the board beats the cheap alternative
- **Raised by:** Z (Blocker), D (Major), C (Major), N (Major), I (Major), S (Major). All six.
- **Evidence:**
  - Brief section 2 ("honest comparison is against the existing Explainer") and section 14 E5 ("paired comparison ... short comprehension check") with no arms, sample size or stop condition.
  - The baseline is unreleased and unmeasured: `spec/egm/conversational_explainer_i8_results.md:3-6` ("I8 incomplete, release held").
  - `pedagogy_and_patterns.md` A5 (evidence file only): drawing with no visible hand was no better than pre-drawn diagrams. Programmatic reveal resembles that condition. Not mentioned in the brief.
- **Problem:** E5 compares a new feature to a moving, unmeasured baseline, and a win would not show whether the shared space, the stepwise reveal or the deterministic rendering helped. A handful of learners cannot detect d about 0.3.
- **Recommendation:**
  - Add a control E0: the existing Explainer plus a static or staged deterministic figure per unit (Z, D).
  - Run named arms: (a) Explainer with text and KaTeX/Mermaid; (b) same plus a static pre-built figure; (c) same figure revealed stepwise with no log or canvas; (d) full board (C, S, I, N).
  - Pre-register stop conditions: no gain over arm (c) on a transfer item and an interrupt-then-resume task means ship (c) and stop. Add zero-tolerance for any board number that disagrees with code, an invalid-plan rate threshold, and a negative-control topic to test "often choose not to draw" (Z).
  - Label E2 and E5 as feasibility and usability checks, not proof of benefit.
  - Include the owner's "ten-step session model" and "five answers" in the brief so a cold reader can judge scope (Z).

### S04. Major. Backpropagation tests the deterministic lane, not the board or Excalidraw
- **Raised by:** D, C, Z, N, I, S. All six.
- **Evidence:** brief section 3 and 13 concede backprop is "a graph plus equations plus a Python check"; Excalidraw has no math and no layout (excalidraw evidence file, evidence file only).
- **Problem:** a pass shows only that "a typed figure renderer helps". Free sketch, annotation and learner drawing, the parts the brief is least sure about, are pushed to the circle and photosynthesis checks, which have no pass criteria. The flagship also invites the strongest static rival (Concept B).
- **Recommendation:**
  - Keep backprop as the structured-lane feasibility scenario. Reword "a good test" (unlabelled, should be [H]) to say what it tests.
  - Make one sketch-dependent scenario (circle with tutor-circled or learner-drawn elements) a co-equal test with its own pass criteria.
  - Add a board-dependent interruption question ("why is this gradient negative?") (C).
  - Add falsifiers: stepwise reveal vs the same figure shown at once; delayed transfer item vs Explainer plus a final static figure; resume correctly after mid-reveal interruption.
  - Add a lower rung to E2: "fixed template and code-computed values; model selects the step and wording only" (N). If it passes while free planning fails, ship the lower rung.

### S05. Major. The existing typed-visualization machinery is absent from the brief and the board duplicates it
- **Raised by:** D, C (B4), Z, N, I, S. All six.
- **Evidence (repo, verified by individual reviewers):**
  - `deeptutor/visualizers/tool.py:22,61-140` (`SubmitVisualizationTool`: validate, return failure text, model retries, commit an envelope) and `visualizers/protocol.py:19` (200,000-character payload cap).
  - Built-in renderers svg, mermaid, mindmap, chartjs, html, geogebra, manim; `VisualizationViewer.tsx`; panel tabs `SessionViewerPanel.tsx:174-203,969-996` (evidence file only for the last two).
  - `ChatMessageList.tsx:831-834` gates the viewer on `msg.capability === "visualize"` (evidence file only). So lessons and Little Aven render markdown only: inline per-unit artifact rendering, step reveal, per-unit attachment and a revision store do not exist.
- **Problem:** "validate a typed proposal, retry, render deterministically" is already built. The brief names none of it, so "a new lane" is never compared with "a new visualizer plugin type with a step field". Two typed-payload protocols means two things to maintain.
- **Recommendation:**
  - Add a section answering "what does the board do that `submit_visualization` plus the envelope does not?" and list the real gaps above.
  - Reuse is not free: name and size the new inline per-unit renderer (C, B4).
  - Treat the registry as a candidate home for a step-reveal "computation graph" type (I B11 idea 1).
  - Do not assume anything about its relation to the deferred Generative UI work. `FREE_TIER_DEPLOYMENT.md:17` says Generative UI is "not shipped runtime" while visualizer code exists (I). That is an unresolved document/repo tension and no prior Generative UI finding is resolved by this review.

### S06. Major. The operation log, executor and revision counter are infrastructure the flagship does not need
- **Raised by:** D (C2), C (B3), Z (#4, #8), N (F7), I (B5), S (#5, #6). All six.
- **Evidence:** the flagship has one writer (a tool call). The research file itself says revisions or leases are needed only "if learner drawing or a second writer is introduced" (pedagogy implication 9, evidence file only). Lesson units are already stored in message metadata (`explorations.py:44`, `units.py:233`, per I and evidence file). Replay of an imperative log depends on a pinned layout compiler and vocabulary version (C A4, S #5).
- **Recommendation (cheapest baseline Concept C must beat):**
  - A typed per-unit figure spec, stored in message metadata beside the lesson units, validated at generation time, drawn deterministically, revealed by a step pointer. Board state is a pure function of (spec, step index); interrupt leaves the index; replay is free; a stale spec is dropped by comparing unit revision.
  - Atomic whole-step reveal, never element-by-element streaming (D F3).
  - Defer the log, executor and revision counter until learner edits or a second writer are authorized.
  - If a stored form must outlive that, store declarative per-step scenes rather than imperative operations (S #5). Mark all of this [P].
  - Correct the claim "the work is not wasted if Excalidraw is dropped" (unlabelled [H]); it holds only for the deterministic lane (Z, D).

### S07. Major. The role table lists seven roles; at most one is a model call; "prepared in parallel" has no scenario that needs it
- **Raised by:** D (C1), C (C1, C3), Z (#4), N (C1, C4), I (B5), S (#9). All six.
- **Evidence:** brief section 4 lists Explainer, board executor, layout compiler, content specialists, verifier, research, coordinator. Layout compiler and verifier are code; research is existing tools; coordinator is a client reducer. Parallel tool calls inside one chat-loop round already exist (`deeptutor/runtime/agentic/tool_dispatch.py:331`, evidence file only). Backprop numbers come from one exec call or plain code. Deployment is a single worker on 2 OCPU (`FREE_TIER_DEPLOYMENT.md:30`). The brief's own cited multi-agent cost figure is about 15 times chat tokens.
- **Problem:** the table and the title "Agent-Orchestrated" suggest a runtime the brief then disclaims. "Specialists prepared in parallel" in the anchored hypothesis is an unlabelled [H] with no latency measurement behind it. "Specialists cannot change mastery, grading or progression" is policy [P], not fact (C).
- **Recommendation:**
  - Reduce section 4 to two columns: the one model-driven step and the code components. Call executor, layout compiler and verifier functions.
  - Move parallel specialists to a "not until measured" list. Measure sequential latency first and add parallelism only if it fails.
  - Enforce the mastery rule with a restricted tool set for the board step (the `visualize` capability already restricts to `submit_visualization`), and label it [P].
  - Use one term for "specialist" throughout (N G3).

### S08. Major. Excalidraw is "only a lane" in the text but the first spike in the plan; its unique value has the weakest evidence
- **Raised by:** D (D1), C (B5), Z (#3), N (D1), I (B4), S (#8). All six.
- **Evidence:**
  - Brief section 13 ("a spike that must earn its place") vs section 14 and the closing decision, which authorize E1 and E2 first.
  - Every scenario has a better deterministic owner (see S09). Excalidraw's remaining unique value is free sketch, circling and learner drawing, which are weakly supported: guided drawing g = 0.35, unguided g = -0.15, and models read hand sketches poorly (pedagogy A6, A7; evidence file only; marked unverified). The brief lists read-back as an open decision.
  - Costs per `excalidraw_and_alternatives.md` (evidence file only, no URLs openable): 46.8 MB unpacked, no screen-reader support, no math, no layout, `updateScene` does not validate, beta skeleton API, `master` ahead of 0.18.1, Next 15.5 + Turbopack crash issue, CDN fonts, Latin/Cyrillic/Greek font subsets only (N D4).
  - Repo: `excalidraw` is not in `web/package.json` (Z).
- **Problem:** circling and arrows are a highlight overlay on deterministic SVG nodes; they do not need a general canvas dependency.
- **Recommendation:**
  - Reorder experiments: E0 and E3 (no install), then E2, then E4. Run E1 only when a named free-sketch or learner-drawing need survives.
  - State the admission test for the lane ("a learner-drawn freehand stroke is needed for a teaching act with measurable benefit") and a drop condition.
  - If adopted: one client-only adapter, pinned version, own vocabulary, text equivalent maintained in parallel, reads back only a typed summary (which element was circled), never pixels.

### S09. Major. Deterministic renderers and code-computed values beat model-generated canvas operations for all three scenarios; the brief does not state the rule
- **Raised by:** D (D2), Z (#7), N (D2, C2), I (B11), S ("where deterministic rendering wins").
- **Mapping converged on by reviewers:**

| Scenario | Preferred deterministic owner | Evidence status |
| --- | --- | --- |
| Backprop graph | Typed nodes/edges drawn as SVG/React by a fixed layered template (x = layer, y = node); numbers computed in code | Template needs no layout library (D C3, N C3). Layout lib fit [U]. |
| Equations | KaTeX via markdown (`enableMath`) | `package.json` declares `rehype-katex` only (see S20) |
| Circle geometry | GeoGebra (already loaded from CDN, `web/components/Geogebra.tsx:37`) or SVG/JSXGraph | Non-commercial license is an existing exposure, [U] |
| Photosynthesis | Mermaid (`securityLevel: "strict"`, `Mermaid.tsx:55`) or fixed-template SVG | Verified by several reviewers |
| Numbers | Code, not the model | Z, I: model emits structure and parameters; code computes and formats |

- **Recommendation:** add the rule "model output is content and intent, never coordinates, wherever a deterministic renderer exists. Free placement only in a sketch lane, only relative to existing element ids." Add one table mapping each scenario to its rung (Excalidraw would be the fourth choice for circle and photosynthesis). Use the pedagogy evidence that computed visuals mitigate diagram errors (A7, A8 rule 5, evidence file only).

### S10. Major. "Step-level sync" is really one board step per lesson unit, fired at clip start
- **Raised by:** D (A3), S (#3), N (B2), Z (#5, nit), C (D, implicit).
- **Evidence:** `web/lib/speech-playback.ts:6-11` exposes only whole-clip start/end/error/stop. One unit becomes one clip with a speech receipt (`web/features/chat/model/explanation.ts:466-467`); narration is a single blob capped at 3000 characters (`preparation.py:98-103`). "Narration segment" as the sync unit does not exist. Splitting clips would change the receipt/"completed" semantics the brief says it preserves (`explanation-types.ts:38`).
- **Recommendation:** state the grain plainly as one board step per unit narration clip. Present sentence-level pointing as [P]/[H], not a working answer. If finer cues are wanted, list candidates with costs: proportional-offset cues from `currentTime`/`duration` [U] (N), narration cue markers, per-step clips (high cost). Make "reveal lands in the right sentence N percent of the time" a measured item. Add "backprop needs many small units" as an [U] assumption (S). Relabel the "draw just before or as it is spoken" row [H] (D).

### S11. Major. A new "board element" target kind costs more than the brief says; the checkpoint must not carry it
- **Raised by:** D (B3), Z (#6), S (#10), N (B4), I (A1, B6).
- **Evidence (verified in repo by multiple reviewers):**
  - Request model `turn_request.py:162` (`home_unit | exploration_answer`); coordinator union `explanation-types.ts:6-13`; render validation `explanation.ts:147,262-264`.
  - Checkpoint is stricter than the brief says: `CheckpointTarget.kind: Literal["home_unit"]`, `extra="forbid"`, `v: Literal[1]`, 64 KB cap (`learning_experience.py:24,38,49,119`). Many coordinator branches test `kind === "home_unit"` (`explanation.ts:159,208,244,471,474,508`).
  - `_checkpoint()` returns `None` on any validation failure (`learning_mode.py:72-76`), so a rolled-back build silently loses mode and resume position if a board field were written to the checkpoint (I).
- **Recommendation:**
  - Correct the wording from "four places" to "request model, coordinator union, render validation, and a stricter home_unit-only checkpoint, with many home_unit branches to review".
  - Ride on `home_unit` plus a step index. The board never enters `learning_experience`; use a separate preferences key if a durable pointer is ever needed.
  - For "learner clicks an element", prefill an ordinary Little Aven / selection-tutor question carrying `{unit id, step, element id/label}` through the existing `exploration_answer` path (D F4, Z, S, I). Defer a typed target until that text path is shown insufficient.

### S12. Major. Persistence: truncation, versioning, PocketBase, growth
- **Raised by:** C (A4, A5, A10), Z (#8), I (A3, A4), N (F1), S (#5), D (B4).
- **Evidence:**
  - `deeptutor/services/session/event_preview.py:14-15,36`: preview caps at 200 events and 128 KB; only `ask_user` and `mastery_question` card keys are protected. A board log in `tool_result` metadata would silently truncate on reload.
  - `sqlite_store.py` migrates ad hoc with `CREATE TABLE IF NOT EXISTS`/`ALTER TABLE ADD COLUMN`, no version table (I). Explainer/Quiet need SQLite and fail on PocketBase (`sessions.py:87-92`, evidence file only); the brief's section 7 [V] omits this.
  - Single worker, single VM (`FREE_TIER_DEPLOYMENT.md:30`); log growth and backups unaddressed.
- **Recommendation:**
  - Do not use stream events or event metadata. Do not add an event type (it would touch `core/stream.py` and `turn_protocol.py`, both `extra="forbid"`, and break cached bundles) (I).
  - Store the plan beside the units in message metadata. Verify `metadata_json` is not preview-truncated [U] (I).
  - Every stored record carries `schema_version`, `vocab_version`, prompt version, model binding and (if a compiler is used) layout-compiler version, plus resolved geometry or a pinned compiler. Reload must never regenerate with the model (C).
  - Validate on read as well as write; replay skips unknown ops and shows the text equivalent (I). Give any board read path an explicit "truncated, N missing" marker (C).
  - Declare PocketBase non-support and set a size bound and retention rule.
  - Relabel "persistence uses SQLite [V]" as [V] for the store and [P] for using it for a board.

### S13. Major. Unit ids are content hashes; board data keyed to them can orphan
- **Raised by:** I (A2), Z (#10), N (E2 nit).
- **Evidence:** `deeptutor/capabilities/lesson/units.py:1-12,69-75`: `unit_id = "{ordinal}-{sha256(normalized text)[:8]}"`, a pure function of stored message text. Regeneration, edit-branching or an `lu1` contract bump changes ids. `ExplanationSource` already carries `(sessionId, messageId, contentRevision, unitId)` (`explanation-types.ts:5`). The prior brief says units are not a validated semantic concept map (`concepts_brief.md:23`).
- **Recommendation:** key board data to `(sessionId, messageId, contentRevision, unitId)`; a revision mismatch means archived/read-only; never remap ids across revisions; any `lu1` bump declares board data stale. Say that board steps map to units and may need sub-ids [U]; do not call units "concept ids".

### S14. Major. No observability, correlation, failure-logging or kill-switch plan
- **Raised by:** C only (A2 to A9). Others touch the flag (I A5, N F6) and cost attribution (C A7).
- **Evidence:** fence token fields live only in the browser (`explanation.ts:34-40`); `run_narration` catches `Exception` and emits only `str(exc)` in an ERROR event with no logger call found (`narration.py:394-395`); `TurnUsage` already carries `session_id, turn_id, source` (`llm/metrics.py:19-26`); narration already stores `prompt_version` and `model_binding` (`narration.py:376-377`); `current_usage` is a context variable, behavior across `asyncio.gather` [U] (`narration.py:333`); the coordinator model has no diagnostics hooks.
- **Recommendation:** add a short telemetry section: counters for proposals received/accepted/rejected by reason (`stale_intent`, `schema_invalid`, `cap_exceeded`, `unresolved_ref`, `unverified`), stale drops, validator retries, elements per step, fallback-to-text count, time to first visual, tokens per unit tagged by `source`; every record carries `session_id, turn_id, unit id, targetRevision, intentId, attemptId, board revision, author`; structured server logs for failures; a client error boundary and lane-load-failure counter with text fallback; a board kill switch; retention cap. Only one reviewer raised this, so treat it as unconfirmed by the others, though it is repo-grounded.

### S15. Major. Cost, quota and free-tier budget are not quantified
- **Raised by:** D (G1, G6), S (#11), N (F4), I (B5), C (A7, A10).
- **Evidence:** `FREE_TIER_DEPLOYMENT.md:30,52` (single worker; AI calls are not free; evidence file only, one reviewer read parts); `DEFAULT_MAX_ROUNDS = 8` (evidence file only); narration already has one retry (`explainer.py:32-54`); the visualize tool retries until valid (`visualizers/tool.py` around lines 95-105). Worst case per concept is lesson generation plus figure tool plus retry plus narration plus narration retry. Azure 429s are the likelier failure than CPU when calls run in parallel.
- **Recommendation:** add a hard per-lesson budget (figure tool calls per concept, e.g. 1 plus 1 retry; steps per figure; elements per step; global tool-call cap), a written token estimate from a 4-5 prompt measurement, a parallel-call limit under quota, and a no-draw fallback so the board never blocks the lesson. State no server-side canvas rendering (no Manim, no headless export) on the free tier.

### S16. Major. Security of model-supplied content is covered only for raw Excalidraw elements
- **Raised by:** D (G2), S (#12), N (F2), I (B7), C (E), Z (#10).
- **Evidence:** brief section 6 covers raw elements and the 5 MB MCP cap. Excalidraw evidence file (not openable): `updateScene` unvalidated, skeleton passes `embeddable`/`iframe`/`freedraw`, `link` check by substring, Mermaid converter XSS fixed in 0.18.1. Repo: `VisualizationViewer.tsx:160,187,246` runs agent HTML in `sandbox="allow-scripts"` iframes; no app-origin CSP (`next.config.js` has no `headers()`, `proxy.ts` sets none, evidence file only); Mermaid `securityLevel: "strict"` at `Mermaid.tsx:55`.
- **Problem not in the brief:** model-supplied labels and KaTeX strings in the deterministic lane; web/search text flowing into labels; learner or board text re-entering a tool-capable prompt (indirect injection); stored-then-replayed payloads accepted under an old validator; per-user scoping.
- **Recommendation:** an allow-list vocabulary with a numbered forbidden list (embeddable, iframe, image from model, link, freedraw, raw customData); no `html` or free `svg` string from the model, SVG from typed fields with escaped text; text only for labels with length and charset caps; KaTeX trust off; board and source text is data, never instruction; validate on write and read, pinned by `vocab_version`; per-user scoped storage; caps on ops per step, elements per scene and text length.

### S17. Major. Accessibility is a mitigation in the brief and should be a requirement
- **Raised by:** D (G3), N (F3), I (B8), S (#15), C (E), Z (#10).
- **Evidence:** Excalidraw 0.18.1 has no screen-reader support for canvas (evidence file only); Quiet mode is audio-first and screen-reader/physical-device qualification of the base is not done (`i8_results.md`); a DOM/SVG lane gives real text nodes.
- **Recommendation:** make "every board step has a text equivalent generated from the same typed data, tested, and carried by the narration" an acceptance criterion for every lane; define the audio-only learner case; reveal respects reduced motion; keyboard-operable step controls; cues not by colour alone (pedagogy rule 12 conflicts); note touch and small screens are in scope (AGENT.md says responsive web, no native mobile); CJK labels need page fonts, Excalifont subsets lack them [U]; model labels language-neutral; i18n en/zh parity gate applies.

### S18. Major. The base is unreleased, and docs disagree with code on flags; the board needs its own flag and a gate
- **Raised by:** D (G4), C (D, E), S (#13), I (A5), N (B7, F6), Z (#10).
- **Evidence:** `conversational_explainer_i8_results.md:3-6` (incomplete, release held; "Quiet production flags remain off", Interactive "hard disabled"). Repo is authoritative: `deeptutor/services/config/runtime_settings.py:41-52` defaults all seven `lesson_experience` flags to True including quiet and interactive; `learning_mode.py:12-39` accepts both modes; a docstring near `:1548` still says "all off by default" (S). So the base is code-enabled and not release-qualified.
- **Recommendation:** record the doc/code conflict as an open item and cite the code reading; give the board its own flag, default off, dependent on the `explainer` and `generation` flags, with rollback "flag off leaves transcripts and narration unchanged"; freeze the board contract only after the Explainer `lu1` and checkpoint contracts are released; gate work beyond the no-install experiments on the base release decision, or accept the rework risk explicitly. State the consequence that "interruptible" today means pause plus Little Aven plus return, a Quiet-mode test, not hands-free barge-in (Z).

### S19. Major. Interruption flow and board placement are unspecified
- **Raised by:** N (B5, blocker-for-design), Z (#10), C (B2), I (implicit), S (#15).
- **Evidence:** Little Aven answers appear in a side panel with a return policy of recap/full/clarification (`explanation.ts:227-293`); brief section 10 leaves "route, panel or layout" open; section 2 says only that the executor "rejects stale ops". Interruption and clarification already exist through the coordinator and the `exploration_answer` target (S #15). Engagement evidence (Khanmigo RCT, pedagogy B5, evidence file only) suggests learners rarely interrupt (N A3).
- **Recommendation:** add a before/during/after walk-through using the existing delivery roles: what the board shows during a clarification, whether a clarification may draw, how the board returns to the right step, and how board, Little Aven, chat, `QuietLessonPlayer` and `InteractiveLessonControls` fit on a responsive page. Say plainly that the board adds visual state to an interruption experience that already exists. Treat interruption as one measured item, not the premise (N). Decide board location before any design phase.

### S20. Major (as a group). Label audit: mislabeled or unlabeled claims
- **Raised by:** D (E1), C (D), Z (#9), N (E1, D3), I (B10), S (#14). All six.
- **Items (repo evidence wins on conflicts):**

| Location | Problem | Fix |
| --- | --- | --- |
| Overview point 4 ("code does geometry, the model does the meaning") | Unlabelled design claim; "model cannot place elements reliably" is [U] (E2 untested) | [P]/[H]/[U] |
| Section 4 conclusion ("a new framework is not justified") | Judgment passes as fact | [P]/[H] |
| Section 4 Explainer row and section 5 opening | [P] label on a statement that misdescribes [V] code (see S01) | Rewrite; [P]/[U] |
| Section 5 mastery/grading/progression invariants | Policy stated as fact | [P] with mechanism (S07) |
| Section 2 "flagship is a good test" | Unlabelled | [H] |
| Section 2 sync row "draw just before or as spoken" | [U] but repo cannot deliver it | [H] |
| "Specialist work prepared in parallel" and its latency/quality benefit | Unlabelled | [H] |
| "System should often choose not to draw" | [H] with no mechanism or test | Add measure and no-draw arm |
| Section 3 equations row "KaTeX in `web/package.json` [V]" | `package.json:58` declares `rehype-katex`; `katex` is imported (`RichMarkdownRenderer.tsx:8`) without a direct declaration | "rehype-katex [V]; katex transitive" |
| Section 3 "Best owner today" for libraries not in repo | "Today" is wrong for non-[V] | Rename column |
| Sections 6 and 10 "1020 of 1020 KB [V]" | Number is from a doc (`interactive_20261102_implementation.md:81`); `route_budgets.mjs:13-14` verifies only the 1,020 KB budget; `i8_results` says 1,003 (I) | See S21 |
| Section 7 "persistence uses SQLite [V]" | Store is [V]; board use is [P]; PocketBase exclusion omitted | See S12 |
| Section 8 diagram study "28 to 68 percent ... depending on the model" | Source (pedagogy A7, evidence file only) shows zero-shot 0.68 (GPT-4o) and 0.60 (o3) context inconsistency, 0.20 and 0.12 hallucination; 0.28 and 0.04 only for the best prompting configuration; 150 Graphviz diagrams, GPT-4o and o3, not drawn boards or gpt-4.1-mini | "Range spans prompting pipelines, [X] figures, [U] applicability" |
| Section 3 geometry row | Mixes [V], [X], [U] in one cell | Split cells |
| Section 8 verifier "Python check" | [P]; free-tier doc says to isolate or disable exec (`FREE_TIER_DEPLOYMENT.md:53`, evidence file only) | See S23 |
| Section 13 "work not wasted if Excalidraw dropped" | Unlabelled; true only for deterministic lane | [H] |
| Section 6 blanket [X] | Mixes registry facts and "as summarized by a fetch tool" claims the evidence file says to re-read | "[X, from summary]" |
| "27 open findings" (brief line 7) | Not checkable from supplied materials (S) | Cite or mark [U] |
| Sections 9/12 architecture table Yes/Weak/No cells | No labels; many [U]/[H] | Label |

- **Conflicts with repo (reported, repo wins):** the brief's "four places" for target kinds understates a stricter home_unit-only checkpoint (S11); the Excalidraw evidence file lists Cytoscape as "already present" but the repo declares it and never imports it (S22); docs say Interactive disabled while code enables it (S18).

### S21. Minor. The "/chat at 1020 of 1020 KB [V]" claim is doc-derived and its effect is misdescribed
- **Raised by:** C (B6), Z, N, I (A7), S, D (G4). Disagreement on the effect (see Disagreements).
- **Evidence:** `web/scripts/route_budgets.mjs:13-14` (1,020 KB each route) verified directly by D, C, Z, N, I, S. Current usage comes from `interactive_20261102_implementation.md:81`. Per the evidence file's reading of `route_budgets.mjs:96-118` (marked PARTIAL there, not re-read by most reviewers) the budget counts only chunks present in route server HTML, so lazy chunks are not counted.
- **Recommendation:** relabel [V] for the number and [U] for the effect; say it constrains static code added to `ChatWorkspace` (mount point, plumbing, eager imports), not lazy lanes; require every new lane (step player, KaTeX-in-SVG path) to load lazily and add a separate size/first-open-latency measurement.

### S22. Minor. Cytoscape is a dead dependency, not a ready renderer
- **Raised by:** D (D3), Z, N (C3), I, S, C.
- **Evidence:** declared in `web/package.json:39`; aliased in `web/next.config.js:142-165` (S cites `:179-196`) for a Mermaid transitive fix; no `.ts/.tsx` imports found per `repo_evidence.md` section 3 (several reviewers' own import greps timed out, so this rests on the evidence file). The Excalidraw evidence file calls it "already present" for concept maps.
- **Recommendation:** note "declared, not used, not an asset" so nobody counts it toward reuse; optionally flag for cleanup.

### S23. Minor. The verifier must be reviewed fixed code, and its runtime must be named
- **Raised by:** I (B9), S (#14), Z (#7).
- **Evidence:** `runtime_settings.py:37` (`sandbox_allow_subprocess: True`) and a deny-list in `exec_tool.py:15-24` (I); free-tier doc says isolate or disable exec (S, evidence file only).
- **Recommendation:** the verifier is a hand-written function over the plan's parameters, not model-written code run through `exec`; consider pure-JS verification in the browser; run before reveal and show unverified elements flagged or hidden. Better still, numbers are never model-authored (Z).

### S24. Minor. Readability and structure for a cold reader
- **Raised by:** N (G1 Major, G2, G3), Z (#9 context, #12 nits).
- **Recommendation:** add a roughly 10-line glossary (Little Aven, Quiet/Interactive, `lu1`, lesson intent, supersede, lane, executor, route budget, I8, E1 to E5) or one link each; move "next decision" and the recommendation to the top; name the three architectures at first use; retitle away from "Agent-Orchestrated" (N C1); state the owner's ten steps and five answers; define the sizing for the E1 to E5 experiments and list the six reviewers in Stage 1 (Z).

### S25. Nit. Smaller inconsistencies
- E3 says "Needs authorization: No" while E4 says yes and the brief says "code needs approval later". Apply one rule (Z, S).
- Overload cap: the pedagogy file gives "at most 3-4 new elements per segment, tuned by A/B" (inference); the brief's "hard cap" carries no number. State a starting cap labelled [H] and tune it in E5 (N A4).
- Concept B's main risk "not a whiteboard" is a product preference [H], not a learning requirement (Z).
- Coordinator row in the role table is not an agent (C C3).
- Evidence-file citation for retained-input should cite `retained-input.ts` as well (N E3).

### S26. Ideas not in the brief (no severity)
1. A parametric "computation graph" visualizer type through the existing registry: model supplies layer sizes, weights and step labels; code computes forward/backward values (I B11, Z, N). Strongest answer for backprop.
2. Board step as an attachment to a lesson unit, so the existing "Continue" gate (`explanation.ts:507-516`) provides pacing (I).
3. Pointing as stable-id highlight with a narration text cue, no canvas (I, D F4).
4. Read-only mastery input into the "draw or not" decision, honouring expertise-reversal and the "specialists never change mastery" rule [H] (S); plus a per-session "skip visual" control (I).
5. A derived execution turn like narration gives a board-plan generator its own `turn_id`, lease, cancellation barrier and `TurnUsage` for free (C C4; evidence file for `app/service.py:541-571`). See Disagreements.
6. Typed scene in a lesson-unit markdown fence (Concept D) as the baseline Concept C must beat (S #6).
7. Use `targetRevision` as the board revision fence (D F2).
8. Treat a render-and-look vision critic as out of scope: gpt-4.1-mini vision configuration is not stated anywhere [U] (N F5).

---

## Disagreements between reviewers

| Topic | Positions | Synthesizer note |
| --- | --- | --- |
| Severity of S01 (Explainer identity) | Blocker: C, N, I, S. Major: D, Z. | Rated Blocker; the repo facts are not in dispute, only how hard to gate on them. |
| Severity of S02 (executor authority) | Blocker: C, S. Major: I, N, D (nit). | Rated Blocker because every proposed experiment past E2 depends on it. |
| Severity of S03 (baseline/kill criteria) | Blocker: Z. Major: D, C, N, I, S. | Rated Blocker because all six raise it and without it E5 cannot falsify anything. A softer reading is Major. |
| Severity of S19 (layout/interruption) | Blocker for the design phase: N. Major or unmentioned elsewhere. | Rated Major here; N's "blocker for design" stands as a gate for the next phase. |
| Where the visual plan is generated | Lesson-generation loop tool: D, Z, S, I (N option a). Narration emits cue markers: N option (b). New derived execution turn: C (C4), which Z says not to build now. | Not resolved. All options need a decision before E2 can be specified. Narration-emits is weakest because narration is tool-less and text-only. |
| Storage form | Message metadata beside units: Z, I, N, D. Lesson-unit markdown fence (Concept D): S. Own read path: C. Declarative scene per step: S. | Not resolved. Fence has unverified issues (splitter keeping fence whole, narration reading JSON aloud, repeated cumulative spec). Metadata `metadata_json` truncation is [U]. |
| Whether lazy Excalidraw is blocked by the route budget | D: any static import fails `perf:check` and every lane is a new budget line. C, Z, I, S, N: budget counts only chunks in server HTML so lazy chunks do not count. | Both rest on the evidence file's PARTIAL reading of the script; no reviewer measured. Real cost of lazy load (first-open latency, mobile memory) is unmeasured [U]. |
| Layout library for backprop | Brief candidates (React Flow, dagre, elkjs, JSXGraph, Mafs) vs D and N: fixed layered template, no library. | D and N are consistent with a fixed 3-4-1 or 2-2-1 net; library need is [U]. |
| Is the brief mostly accurate vs. materially wrong on repo claims | C: repo claims checked are accurate. N, I, S: accurate in spirit, understated in places (checkpoint home_unit only; four places). | No contradiction. Brief's [V] claims hold; its gaps are omissions and premise (S01). |
| Which experiment order | D: E2, E3, static comparison, then E1. Z: E0, E3, E2, E4, E5. I: E3, E2, E4, E1. C: E2, E3, E4. S: E2, E3. | All demote E1; they agree no-install, no-model-cost steps go first. |
| Parallel `current_usage` across tool gather | C flags as [U]. Others do not examine it. | Single reviewer, unverified. |

## Overlap and unconfirmed items

- Raised by exactly one reviewer, repo-grounded but unconfirmed by others: S14 telemetry items (C), the per-unit stored-plan keying detail in S13 (I, partly Z), the `_checkpoint()` silent-None rollback hazard in S11 (I), the Concept D markdown-fence idea (S), the mastery-as-draw-input idea (S).
- Evidence-file-only items (no reviewer read the cited code): `ChatMessageList.tsx:831-834` gating, `tool_dispatch.py:331`, `sessions.py:87-92` PocketBase restriction, the route-budget mechanism, Cytoscape having no imports, all Excalidraw and pedagogy claims (URLs cannot be opened).

---

## The three strongest objections to the recommended Concept C

1. **It builds infrastructure for a writer problem the flagship does not have, and a cheaper design is never weighed.** Concept C's operation log, single-writer executor, revision counter and side table solve concurrent writers (S06, S07). In the flagship there is one tool call, one step pointer and one deterministic figure. A per-unit stored typed plan revealed by the existing coordinator (S06) gives replay, interruption and staleness handling for free, and the existing `visualizers/` pipeline already provides validate-retry-render (S05). Until the brief shows that design loses on a named requirement (learner edits, undo, multi-writer), Concept C is unjustified.
2. **Its premise and its seams are not where the brief puts them.** The "Explainer plans and owns" claim describes a composite that does not exist: narration is tool-less and text-only, planning would have to live in the lesson-generation loop, and the executor's location (client coordinator versus server SQLite) would create two authorities and two writers across tabs (S01, S02). A new target kind would also hit a home_unit-only checkpoint and a base that is unreleased with docs contradicting code (S11, S18).
3. **The plan cannot show Concept C is worth it, and it spends first on the weakest-evidence piece.** The flagship favors the deterministic lane (S04), E5 has no baseline arm, falsifier or power (S03), sync cannot go below one step per unit clip (S10), and the first authorized spike is Excalidraw (E1), whose unique value (learner drawing and free sketch) has the weakest evidence and the heaviest costs (S08). A win over plain chat would not distinguish the board from a stepped static figure.

## The three strongest objections to the owner's framing

1. **"One shared Explainer owns the experience, sequence, narration, context and continuity" and "evolve the existing Explainer" is a hypothesis about a base that is not released, not measured, and not shaped that way.** The Explainer is a tool-less text rewriter with a separate planner and a client-only coordinator, its release is held, and docs disagree with code on whether its flags are on (S01, S03, S18). "Improves teaching versus the existing Explainer" has no stable comparator.
2. **"Specialist work prepared in parallel" is a multi-agent premise with no scenario that requires it.** With one small model, specialists are the same model with different prompts, research is not on the flagship path, numbers are computed by code, the layout is a template, parallel tool calls already exist, and the brief's own sources say parallelism costs about 15 times the tokens and helps reads more than writes (S07, S15). The mastery-protection rule for specialists is policy, not mechanism.
3. **The framing bundles three separable claims and a flagship that tests only one.** "Coordinated multimodal teaching environment" joins a shared space, a stepwise reveal and deterministic rendering; backpropagation tests only the last two, and the live-drawing premise is the weakest-evidenced of the three (no visible hand, programmatic reveal, no word timing). "Excalidraw is a candidate lane, not a predetermined dependency" is not carried through: it is the only scenario-unique capability, and the plan spikes it first (S03, S04, S08).
