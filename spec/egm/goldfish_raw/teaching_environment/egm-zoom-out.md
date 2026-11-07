<!-- Raw reviewer report. Reviewer: egm-zoom-out (Simplicity and Scope Brainstormer). Task/agent id: a2698e4a979384490. tool_uses: 13, duration_ms: 420160. Status: completed. Written verbatim by synthesizer. -->

Simplicity and Scope review (BRAINSTORM mode) of `spec/egm/concepts_brief_teaching_environment.md`

Lens: Skeptical Architect, Contrarian / YAGNI & Code Minimization.

Read: the brief, all three evidence files, and the repo spots needed to check the main claims.

Repo spot-checks:
- Coordinator at `web/features/chat/model/explanation.ts:175`, fencing at `:163-170`, `interrupted()` at `:211`.
- Target kinds at `web/features/chat/model/explanation-types.ts:6-13`.
- Narration input at `deeptutor/capabilities/lesson/explainer.py:1,24-30`.
- Route budget at `web/scripts/route_budgets.mjs:13-14`.
- `web/package.json`: no excalidraw, and cytoscape declared.
- `visualizers`, `tool_dispatch` and `event_preview`, from `repo_evidence.md` only. I did not open them myself.

Verdict: the brief's own recommendation (Concept C) is directionally right, but it is still too big. Concept C plus the role table builds a small agent platform for a problem that, for the flagship lesson, one tool call, a deterministic renderer and a step pointer would solve. The brief never states the cheapest baseline, so it can't show the board adds anything over it.

---

### 1. The baseline is missing, so "improves teaching" can't be tested
- **Severity:** Blocker
- **Where:** §2 ("The honest comparison is against the existing Explainer"), §14 E5.
- **Challenge:**
  - The brief says to compare against the existing Explainer, but never defines that baseline.
  - A lesson unit (`lu1`) is already one concept per step. Each unit already gets its own narration and its own whole-clip TTS (`unitNarrations` in the coordinator snapshot).
  - The cheapest rival is "same units, plus a deterministic figure per unit (Mermaid, SVG or KaTeX) revealed as that unit plays".
  - Staged reveal tied to one concept is segmenting plus signaling. That is exactly the evidence the pedagogy file supports.
- **The "live drawing" evidence is weaker than the brief implies.** `pedagogy_and_patterns.md` A5, citing Fiorella & Mayer via a secondary relay, says drawing on a tablet with no hand visible was no better than pre-drawn diagrams. A canvas reveal with no pen cursor, and with no word timing to drive one, gets the signaling and segmenting benefit, not the "dynamic drawing" benefit.
- **Recommendation:** add an explicit **E0** as the control for every experiment: the existing Explainer plus one static or staged deterministic figure per unit. The board only justifies itself if it beats E0, not plain chat. Say so in §2.

### 2. The flagship scenario tests the deterministic lane, not the proposed architecture
- **Severity:** Major
- **Where:** §2, §3, §13, §14.
- **Challenge:**
  - Backpropagation (a small graph, equations and step reveal) needs no shared canvas, no multi-agent coordination, no free sketch and no learner drawing. The brief concedes this itself (§1 point 3, §12).
  - So a pass proves only "a typed figure renderer helps". It cannot validate Excalidraw, parallel specialists, or learner annotation, which are the expensive parts.
  - The same holds for the smaller scenarios:
    - **Circle:** GeoGebra, which is already in the repo, or JSXGraph or SVG.
    - **Photosynthesis:** a Mermaid or SVG process diagram.
    - No scenario named in the brief needs Excalidraw.
- **What would falsify the benefit:** the brief lists no kill criteria. Proposed, in order of strength:
  1. The board does not beat E0 on a short comprehension check plus an "interrupt at step 3, then say where we are" task.
  2. Any numeric label on the board disagrees with the code-computed value. This is a zero-tolerance failure.
  3. The model produces an invalid typed plan in more than 1 of 5 tries after the existing validator-retry loop.
  4. Time to first visual makes the lesson feel slower than the text-only Explainer.
  5. A negative-control topic where drawing should not help, to test the brief's own "often choose not to draw" claim, which is [H] with no mechanism.
- **Sample size:** E2's four or five prompts can show feasibility, not reliability, and E5 with a handful of participants cannot detect effects of d about 0.3. Label them as feasibility and usability checks, not proof of benefit.

### 3. Excalidraw is not "only a lane" in the brief's own sequencing
- **Severity:** Major
- **Where:** §13 ("Excalidraw lane treated as a spike"), §14 E1, closing "Next decision".
- **Challenge:**
  - The prose says Excalidraw must earn its place. The staging authorizes **E1 (the Excalidraw build spike) first, alongside E2**. That is the owner's framing re-asserted through ordering.
  - The only capabilities unique to Excalidraw are free-form sketching, circling and learner drawing. Those are the capabilities with the weakest evidence:
    - A 2025 meta-analysis cited in `pedagogy_and_patterns.md` A6 found g = 0.35 for guided drawing and g = -0.15 for unguided drawing. This is UNVERIFIED-S.
    - SketchJudge says models grade learner sketches poorly. The brief itself lists "how a learner's drawing is read back" as an open decision.
  - Excalidraw also brings avoidable costs:
    - A canvas with no screen-reader access, so a parallel DOM description is needed.
    - A 47 MB package (unpacked) with CDN fonts by default.
    - Unvalidated `updateScene`.
    - Unverified `customData` persistence.
    - An unverified Next 16 + Turbopack build.
    - A pinned beta skeleton API.
    - Embeddable and link attack surface.
    - A docs site that is moving.
- **Recommendation:**
  - Demote E1 to conditional: run it only if E0 and the deterministic lane show a concrete need for learner-drawn or free-sketch content. Name that need.
  - Reorder to E0, then E3 (code-verify numbers), then E2 (typed plan), then E4.
  - Reword the Excalidraw statement to "no scenario in scope requires it".

### 4. Concept C builds infrastructure no requirement needs yet
- **Severity:** Major
- **Where:** §4 role table, §7, §9 Concept C, §11.
- **Challenge:**
  - The role table lists seven roles. Only one is a model call (the Explainer, in its lesson-generation step). The rest are deterministic code or existing tools, and one is the existing coordinator.
  - Listing code modules as "roles" inflates the agent count and invites an agent framework.
  - The operation log, revision counter, single-writer executor, side table, author field and "specialists propose, executor applies" all solve a concurrent-writer problem that the design itself creates.
  - In the flagship flow nothing writes concurrently:
    - One tool call returns a complete typed figure spec per unit.
    - The client holds a step index.
    - Board state is a pure function of (spec, step index).
    - Interruption leaves the index where it is.
    - Replay is free.
  - A log, revisions and a single writer become necessary only once a second writer exists (learner drawing) or mid-lesson edits exist. Neither is in scope.
  - **"Prepare in parallel" is [H] and unlabeled.** The anchored hypothesis assumes latency or quality gain from parallel specialists.
    - With one small model, parallel specialists are just N parallel gpt-4.1-mini calls.
    - The numbers (forward and backward values) are computed by code, not a model.
    - The layout is a template.
    - The brief's own cited sources (Cognition, Anthropic) say parallelism helps reads and research, and cost about 15 times the tokens.
    - Parallel tool calls in one chat-loop round already exist and are verified (`tool_dispatch.py:331`), so there is nothing to build.
- **Recommendation:** write Concept C as B-plus-lanes, with the log deferred:
  1. A figure spec is stored per lesson unit.
  2. A deterministic renderer draws it.
  3. A step pointer reveals it.
  4. The log, executor and revision counter are added only when learner edits are authorized.
  5. State plainly that "specialists" are tool calls and that the only model-driven specialist in v1 is the figure-spec tool.

### 5. The brief understates the integration cost of "the Explainer sees and points at the board"
- **Severity:** Major
- **Where:** §2 rows 1, 3 and 4, §4 ("Explainer ... also acts as planner"), §5.
- **Evidence:**
  - `explainer.py:1` calls narration "one bounded teaching completion, outside the tool/memory orchestrator".
  - Its input is only `{language, delivery_role, maximum_characters, question, target(text)}` (`:24-30`). It has no tools.
  - `ExplanationRequest` is references-only and `extra="forbid"` (`turn_request.py:148-166`, from `repo_evidence.md`).
  - Playback progress is whole-clip start and end only (`speech-playback.ts:6-9`), and narration is one TTS blob per unit.
- **Consequences:**
  - "Explainer acts as planner [P]" is not available at narration time. Planning must live in the lesson-generation loop (the `lesson` loop extension, `capabilities/lesson/loop.py`) or in a tool called there. The brief does not say which "Explainer" it means.
  - "The Explainer sees the accepted result and narrates it" (§5) would need a contract change in Python and in the generated TS contract.
  - Sentence-level "point at the element it is talking about" is not feasible. The honest granularity is one board step per unit narration clip, started at clip start.
- **Recommendation:**
  - State that board step equals lesson unit, so no new target kind is needed. The figure binds to the existing `home_unit` target and its revision. The existing `targetRevision` fencing then drops stale steps for free.
  - If the narration must mention the figure, put that in the unit text at generation time rather than widening `ExplanationRequest`.

### 6. The new target kind for "learner clicks a board element" is expensive and probably unnecessary
- **Severity:** Major
- **Where:** §2 row "Where does the learner point?", §10 open decisions.
- **Evidence:** the brief does verify that target kinds are closed in four places: coordinator, checkpoint (`extra="forbid"`, v:1), `ExplanationRequest`, and render validation. A new kind is a coordinated Python, TS and persisted-data change.
- **Alternative:** a click on a figure element can prefill an ordinary Little Aven or selection-tutor question ("Why does the weight w2 in the figure change by this amount?") using a text label. That reuses the existing selection-tutor path and the retained-input and supersession ledger, with no new target kind. Defer the element-level target until a test shows the text path fails.

### 7. Deterministic components beat model-drawn canvas operations for every scenario, and the brief omits cheaper reuse
- **Severity:** Major
- **Where:** §3, §11.

| Need | Reuse (all verified in `repo_evidence.md` §3 unless noted) |
| --- | --- |
| Typed, validated figure payload | The `visualizers/` plugin registry plus `submit_visualization` (`visualizers/tool.py:61-120`). It already gives schema validation, structured failure text, model retry and a 200,000-character cap. |
| Graph or process diagrams | Mermaid, or the native `svg` renderer, or SVG generated by code. |
| Computing the numbers | The `exec` sandbox and artifacts (`exec` tool). |
| Geometry | GeoGebra, already loaded and used. `geogebra_analysis` exists. |
| Charts | Chart.js, through the visualize `chartjs` renderer. |
| Equations | KaTeX, via the markdown `enableMath` path. |
| Panel host | `ViewerTab` kinds in `SessionViewerPanel.tsx:174-203` (the geogebra tab pattern, `openGeogebraTab` at `:969-996`). |
| Lazy loading | The `next/dynamic` recipe (`ChatWorkspace.tsx:267-270`). |

- **Omissions in the brief:**
  - It never names Cytoscape. `repo_evidence.md` §3 shows it is declared in `web/package.json:39` and aliased in `next.config.js:142-165`. The brief's own grep found no UI imports (my own import grep timed out). It is a dead dependency, not reusable capacity. Either note it as "not an asset" or flag it for cleanup. It is not a reason to add a canvas.
  - It does not mention the `visualizers` registry, the strongest existing typed-payload path. The brief's §2 "typed panel" concept is mostly already there.
- **Gap to verify:** `ChatMessageList.tsx:831-834` gates `VisualizationViewer` on `msg.capability === "visualize"`. Lesson and Little Aven render only markdown, so an inline per-unit artifact renderer is new work either way. Cost it honestly.
- **Cheapest seam to check first:** the `geogebra` fence leads to a CTA, which opens a panel tab (`GeogebraOpenCTA` to `ViewerTab`). Check whether lesson-unit validation (`validateLessonUnits`, closed kind set) tolerates a typed fence.
- **Number-hallucination point:** in the flagship lesson the model should emit structure and parameters only, and code should compute and format the numbers. That removes the factual-error class rather than verifying it afterwards. The brief's "Verifier" role (§4) is better framed as "numbers are never model-authored".

### 8. Persistence: the operation-log proposal is heavier than the seams the repo already provides
- **Severity:** Major
- **Where:** §7.
- **Evidence:**
  - Lesson units are already stored in message metadata (`lesson_units_for_insert`, `explorations.py:44`, in `repo_evidence.md` §1.2).
  - Session-detail event preview is capped at 200 events and 128 KB, and only `ask_user` and `mastery_question` cards are protected (`event_preview.py:13-36`). A log in `tool_result` metadata would silently truncate on reload.
  - The checkpoint is 64 KB with `extra="forbid"`.
  - PocketBase deployments cannot run the Explainer at all (`sessions.py:87-92`).
- **Recommendation:**
  - Store the per-unit figure spec in the message metadata next to the lesson units, keyed by unit id and revision. This is bounded, replayable and needs no new store.
  - Do not use event metadata, because of the preview truncation.
  - Do not create a new revision store until learner edits exist.
  - The brief's "needs its own read path [P]" is true for a log, but not for a spec stored with the message.

### 9. Label audit
Repo is authoritative over the evidence files and the brief. I found no outright false [V] claims, but several labels overstate or are missing.

- **Route budget [V]** (§6, §10):
  - It is doc-derived (`interactive_20261102_implementation.md:81`), not measured. `repo_evidence.md` itself marks this PARTIAL.
  - Per the script mechanism (`route_budgets.mjs:96-118`, as reported in the evidence file), the budget counts only chunks present in the route's server HTML. Dynamically imported chunks are not counted, so a lazy canvas does not consume the 1,020 KB.
  - So "/chat is at the limit" constrains static imports, not lazy components. Relabel as [V-doc] and say what it constrains.
- **"Explainer also acts as planner" [P]:** it cannot be the narration step. See item 5. Specify which component, or label it [U].
- **"Specialist work prepared in parallel" and the latency/quality benefit:** unlabeled and effectively [H]. See item 4.
- **"The system should often choose not to draw" [H]:** correctly labeled, but no mechanism or test exists, and gpt-4.1-mini's ability to make that decision is [U].
- **§8 diagram-study numbers [X]:**
  - "28 to 68 percent context inconsistency, 4 to 20 percent factual hallucination" collapses prompt pipelines into a model range.
  - The source (`pedagogy_and_patterns.md` A7) gives GPT-4o and o3 zero-shot at 0.68 and 0.60 for context inconsistency and 0.20 and 0.12 for hallucination. The best configuration reaches 0.28 and 0.04.
  - The study is 150 Graphviz diagrams, not typed plans, so [U] applies. Also state that it is a diagram-from-text study and not evidence about this design.
- **§3 table, geometry row:** mixes [V], [X] and [U] in one cell. GeoGebra is already shipped (`Geogebra.tsx:37`, CDN script). If its licence is non-commercial, the exposure already exists independent of this brief. Flag that as a standing risk.
- **§3 and §14, "Image search [U]":** fine, but it is a deferral, not a proposal.
- **Nit (§14):** E3 says "Needs authorization: No (read-only design; code needs approval later)" while E4 says "Yes, once code is authorized". The rule is inconsistent. Apply "authorization needed for any code or install" uniformly.
- **Context insufficiency for a fresh reader:** the brief cites "the owner's ten-step session model is accepted as the target" and "the owner's five answers" and never states them. A cold reader cannot judge scope. Include the ten steps in a short list.

### 10. Risks and overlooked items
- **Security of agent-supplied elements**
  - The brief's vocabulary approach (never raw elements) is correct and should stay.
  - Further simplification: rendering a typed spec as React SVG escapes text by construction. It avoids the whole class of Excalidraw issues listed in `excalidraw_and_alternatives.md` §6: link handling, embeddables, `updateScene` without validation, and the Mermaid XSS history that is already patched in 0.18.1.
  - Mermaid in this repo is already `securityLevel: "strict"` (`Mermaid.tsx:55`).
- **Accessibility:** a DOM or SVG board yields accessible text for free. A canvas requires a parallel description. This is another point against making the canvas the base. The brief's rule "every board step needs a text equivalent in the transcript" should be a hard requirement of every lane.
- **Cost and free tier:**
  - Client-side rendering costs the VM nothing.
  - The costs are extra output tokens per unit for the figure spec, and a bigger lesson-generation round.
  - Cap tokens, and measure tokens per unit on the E2 run.
  - Do not adopt anything that needs a server render. Manim is already deferred by `FREE_TIER_DEPLOYMENT.md`.
- **Release state of the base:**
  - The brief notes the Explainer is not released (`i8_results.md:3-6`) and that Interactive is manual clip capture.
  - It should draw the consequence that "interruptible" in the flagship means pause plus Little Aven plus return-to-batch today. It does not mean hands-free barge-in.
  - So the interruption test is a Quiet-mode test.
- **Unit identity fragility:** `lu1` ids are content-hashed (`{ordinal}-{sha256[:8]}`, `units.py:74`). If a unit's text is regenerated, its figure is orphaned. Bind the figure spec to unit revision, and drop it when the revision changes. The coordinator's existing revision fencing covers the in-flight case.
- **Coordination idea that stays simple:**
  1. At lesson generation, one chat-loop round calls tools in parallel (`exec` for numbers, `rag` or `web_search` for evidence, `submit_figure` for the spec).
  2. The existing dispatcher joins them.
  3. The client reveals by step pointer.
  4. A derived-turn narration-style execution (`turns/narration.py`) is a documented precedent if work ever must outlive a round. Do not build it now.

### 11. Recommended scope cut (summary)
Keep the brief's principles (one teacher, code does geometry, no raw model elements, no new agent framework, only accepted state persisted). Change the plan to:

| Do now | Defer until a named requirement | Drop |
| --- | --- | --- |
| E0 baseline | Operation log and revision counter | A separate "Layout compiler" and "Verifier" role listing (they are functions, not roles) |
| Typed figure spec per lesson unit, via the existing `visualizers` registry and validator-retry loop | Excalidraw lane (gated on a named free-sketch or learner-drawing need) | Parallel specialists as a v1 goal |
| Code-computed numbers (exec sandbox) | New "board element" target kind | |
| Deterministic renderer (SVG or React, or Mermaid or GeoGebra) behind a step pointer | Learner drawing and read-back | |
| Step equals lesson unit, so no new target kind | | |

- **Do-now spec location:** store the spec in message metadata beside the lesson units.
- **Do-now accessibility:** a text alternative is mandatory.
- **Do-now experiments:** E0, E3, E2 (feasibility only), E4 with a fake step on the existing coordinator, then E5 as a usability check.

### 12. Nits
- §2 "Basis" for sync: the whole-clip limitation is correctly [V]. The conclusion that sync means "tied to a narration segment" overstates what exists. The only segment is the unit clip (Quiet mode, `unitNarrations`).
- §13 "the work is not wasted if Excalidraw is dropped" holds only for the deterministic lane. The log and executor are wasted if learner drawing never arrives.
- §12 comparison table scores Concept B's main risk as "not a whiteboard". A whiteboard feel is a product preference [H]. It is not a learning requirement and should not drive architecture.
- Stage 1 plans "six reviewers" without listing them. Not a defect, but the reader can't confirm coverage.

Files consulted:
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\concepts_brief_teaching_environment.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\repo_evidence.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\excalidraw_and_alternatives.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\pedagogy_and_patterns.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\features\chat\model\explanation.ts`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\features\chat\model\explanation-types.ts`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\capabilities\lesson\explainer.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\scripts\route_budgets.mjs`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\package.json`
