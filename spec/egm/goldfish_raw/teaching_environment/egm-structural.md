<!-- Raw reviewer report. Reviewer: egm-structural (Structural Brainstormer). Task/agent id: ae874e84de5a4fe72. tool_uses: 21, duration_ms: 441767. Status: completed. Written verbatim by synthesizer. -->

# Structural Goldfish: BRAINSTORM review of `concepts_brief_teaching_environment.md`

Lens: coupling, brittle state, 2-year maintenance burden. Dimension on every finding: Long-Term Tech Debt & Maintainability.

I read the brief, the three evidence files, the persona and the repo code. I spot-checked these repo claims and they hold:
- Target kinds are closed to `home_unit` and `exploration_answer` (`web/features/chat/model/explanation-types.ts:6-13`, `deeptutor/core/turn_request.py:162`).
- The checkpoint is capped at 64 KB and 128 units (`learning_experience.py:24,61,123`).
- The trace preview is capped at 200 events and 128 KB, and only `ask_user` and `mastery_question` are protected (`event_preview.py:14-15,36`).
- The `/chat` budget is 1020 KB (`route_budgets.mjs:13-14`).
- Narration is one text-only completion with `max_tokens=1800` (`explainer.py:24-40`).
- The coordinator fences stale results by token (`explanation.ts:163-170,319`).

The brief's repo claims are mostly accurate. The problems are what it leaves out and the architecture it recommends.

## Verdict
Do not authorize E1 (the Excalidraw spike) first. Concept C as written is bigger than the flagship needs. Its main parts are an op log, a separate executor, a layout compiler and lanes, and a simpler design may do the same job. The brief also leaves out the existing visualizer registry.

## Findings

### 1. Blocker: the brief never says where the executor runs
- Evidence:
  - The coordinator is "page-local ownership only" and "performs no I/O" (`explanation.ts:21`).
  - The brief puts the stale-op check in the executor (section 2, row 3: the executor "rejects any operation whose lesson intent is no longer current").
  - It also stores a server-side op log in SQLite (section 7).
  - Section 2 labels the board-follows-coordinator rule [P] (proposed), not [V].
- Problem:
  - A server-side executor cannot see the browser's tokens.
  - A browser-side executor means two tabs are two writers. This breaks the "single writer" rule the whole design depends on.
  - The existing checkpoint handles multi-tab with a compare-and-set revision (`PATCH /learning-experience`). The brief reuses none of that and never mentions the problem.
- Requirement: the brief must name the executor's host and its multi-tab behavior before any experiment. Simplest answer: a pure, client-side reducer driven by the coordinator's effects (`subscribeEffects`). The server stores only accepted step records, using a compare-and-set pattern like the checkpoint's.

### 2. Blocker: "the Explainer plans the visuals" has no home in the current code
- Evidence:
  - The brief says the Explainer acts as planner and decides which representation a concept needs (section 4, row 1). It labels this [P].
  - In code, "the Explainer" is three separate things:
    - The lesson-generating chat-loop turn, which has tools and produces the `lu1` units (`capabilities/lesson/loop.py`).
    - The narration derived turn. It has no tools, sees only the text of one unit, and produces one clip of 3000 characters or less (`explainer.py:24-30`, `preparation.py:98-103`).
    - The coordinator, which only sequences units.
- Problem:
  - Narration cannot plan visuals. It runs after the lesson text exists and is blind to anything but text.
  - The only place a visual decision can be made today is the lesson-generating turn.
  - The brief's key promise is "one owner of teaching sequence". The brief never says which of these three pieces is the owner.
- Requirement: state which component emits the visual decision (almost certainly the lesson-generating turn), and say that narration stays blind to the board unless the narration input is widened. Widening it is a change to `ExplanationRequest` and the narration input (`ExplanationRequest` is `extra="forbid"`), and it deserves its own finding.

### 3. Major: "step-level sync" is really "one board step per clip"
- Evidence:
  - The brief's table uses "narration segment" as the sync unit. No such segment exists.
  - One unit becomes one clip, and "completed" requires whole-audio evidence matching a speech receipt (`explanation.ts:466-467`).
  - Playback callbacks are only start, end, error and stop (`speech-playback.ts:6-9`).
- Problem:
  - Backpropagation as "step by step" within one unit cannot be synced.
  - The only workable grain is one board step per lesson unit.
  - Splitting narration into several clips would change the receipt and "completed" semantics. That is the part of the Explainer the brief says it preserves.
- Requirement: say so plainly. The brief should either accept the "one step per unit, fired at clip start" grain, or list the receipt and progress changes as a cost. It should also list "backpropagation needs many small units" as an assumption [U] to test.

### 4. Major: the existing visualizer machinery is not mentioned, and the proposed executor and lanes duplicate it
- Evidence (`repo_evidence.md` section 2.6 and section 3; I confirmed `SubmitVisualizationTool` at `visualizers/tool.py:22,134` and the 200,000-character cap at `visualizers/protocol.py:19`):
  - A plugin registry with schema validation: `svg`, `mermaid`, `mindmap`, `chartjs`, `html`, `geogebra`, `manim`.
  - A validate-then-retry tool, `submit_visualization`.
  - A `VisualizationEnvelope` and the `VisualizationViewer`.
  - Sandboxed iframe plugins with a postMessage protocol.
  - A panel-tab host in `SessionViewerPanel.tsx:174-203,969-996`.
- Problem:
  - The brief's "validate typed proposal, retry, render deterministically" is already this pipeline.
  - The brief's capability table (section 3) lists Mermaid, Chart.js, KaTeX and GeoGebra but never the registry that already wraps them. The `visualizers/` registry, `VisualizationViewer.tsx`, `submit_visualization` and the `ToolResult.metadata` channel appear nowhere in the brief.
  - A second validator and renderer protocol means two typed-payload systems to maintain.
- Requirement:
  - The brief must say why a new "lane" is not just a new visualizer plugin type, such as a `graph_steps` type.
  - It must also say what the registry cannot do. The evidence names the gaps: the viewer renders only whole `visualize` messages (`ChatMessageList.tsx:832`), and `submit_visualization` is active only in visualize mode.
  - Closing those gaps is smaller work than a new executor and log.

### 5. Major: an op log that "rebuilds visual state by replay" is brittle, and a declarative step snapshot is simpler
- Evidence: section 7 and section 13 of the brief (the log, the executor, and "Interrupt and revision support: Log plus revision numbers" in the comparison table).
- Problems:
  - Replay depends on a deterministic layout compiler. Any upgrade to the layout library, the vocabulary, or the Excalidraw version changes how old logs render, so you need versioned vocabulary, a migration path, and pinned layout versions. The existing checkpoint is `extra="forbid"` with `v:1` for exactly this reason.
  - The log makes ordering and idempotency a problem that the brief then solves with an executor. A declarative scene does not have that problem.
- Recommendation:
  - Store a complete typed scene per step (graph spec plus reveal markers) instead of an imperative operation log. Applying a scene is idempotent and carries no ordering.
  - A late or stale scene is dropped by comparing its unit revision.
  - Interruption and reload become "show scene N".
  - Learner annotations can go in a separate small side record.
  - The "executor" then shrinks to a pure validate-and-diff function.
  - Mark all of this [P]. Get compact, explicit evidence for E2 before deciding.

### 6. Major: the cheapest design for the flagship is not weighed
- Missing option: a typed scene spec carried in the lesson unit's own markdown (a new fence type, like the existing `mermaid` and `geogebra` fences). The repo notes this fence-to-panel path as option D in `repo_evidence.md` section 2.6.
- What it gives for free:
  - Persistence and reload, because the spec is message text.
  - The `lu1` unit identity, so supersession and revision follow the unit hash.
  - No new store, no new event type, no target kind change, and no new coordinator work type.
- Weaknesses to test [U]:
  - The text is unvalidated, so it needs client-side schema validation and a fall-back of showing nothing.
  - Narration receives the unit text, so it must not read the JSON aloud. Narration preparation rejects unsupported formats (`explainer.py:50-54`).
  - Whether the `lu1` splitter keeps a fence whole is unverified.
  - A cumulative diagram would repeat the full spec in each unit.
- Requirement: add this as Concept D and run it as the baseline that Concept C must beat. Without it, E5 proves only "some visual beats none".

### 7. Major: the flagship scenario and E5 cannot falsify the brief's actual thesis
- Evidence: section 2 says the flagship "is a good test because it needs several linked representations". E5 compares only with the existing Explainer.
- Problems:
  - Backpropagation is a graph plus equations. The brief itself says deterministic tools handle it best. So it tests "typed structured visuals", not "a shared board" or "Excalidraw".
  - The only benefit mechanism the pedagogy file singles out for live drawing is the dynamic drawing principle (`pedagogy_and_patterns.md` A5). The same file says drawing on a tablet with no hand visible was no better than pre-drawn. Elements appearing programmatically look like that no-hand condition. The brief never surfaces this.
  - Signaling and segmenting would work in any step-by-step panel. Excalidraw adds nothing to them.
  - The pedagogy file's strongest effect sizes are secondary-source and unverified, and effects were from short, one-topic lab studies.
  - A small paired learner test cannot detect effects of about 0.3 SD. Expecting an E5 outcome in learning gain is unrealistic.
- Requirement:
  - Add comparison arms: (a) existing Explainer; (b) existing Explainer plus a static pre-computed figure; (c) the typed step panel with no log and no canvas. The board must beat arm (c), not just arm (a).
  - Define falsifiers before the study:
    - The model's board-plan validity rate is below a stated threshold.
    - The deterministic checker rejects more than X percent of backpropagation labels.
    - Interrupt-then-resume leaves the board in a wrong state in any of N trials.
    - A learner cannot say, after an interruption, which element the Explainer was discussing.
  - Treat learning gain as exploratory. Use process criteria as the decision criteria.
  - Keep the circle and photosynthesis checks. They are the right place to test Excalidraw's strength (annotation), because backpropagation does not.

### 8. Major: Excalidraw is a lane in the brief but a first spike in the plan
- Evidence:
  - Section 13 calls it a "spike that must earn its place", yet E1 and E2 are the first two authorized steps (section 14, "Next decision for the owner").
  - Brief section 6 and the evidence (`excalidraw_and_alternatives.md` sections 1-3): 46.8 MB unpacked, no math, no layout, no accessibility, `updateScene` does not validate, skeleton API is beta, `master` is ahead of 0.18.1, docs are moving, and an open `window is not defined` issue on Next 15.5 with Turbopack.
  - The shipped package pulls in `@excalidraw/mermaid-to-excalidraw`, which had an XSS fix in 0.18.1 (`excalidraw_and_alternatives.md` section 4.1, [X]). Whether it adds a second Mermaid copy is unverified [U].
  - The npm install also has React 19 and radix peer-dependency friction (issue #11500).
- Maintenance cost, which the brief names but never prices:
  - Pinning 0.18.1 behind an adapter.
  - Writing the same vocabulary compiler twice if the flagship lane is deterministic and the Excalidraw lane is separate.
  - Security patching for a dependency the free-tier operator must track.
  - The need for a parallel accessible text version of every canvas element.
- Requirement: reorder. Run E2 and E3 (no Excalidraw, no install) first. Authorize E1 only if the circle or photosynthesis scenario shows a real need for free-form annotation that the typed lane cannot provide. The brief should also state a drop condition, such as "if the learner-annotation need is not demonstrated in the geometry and photosynthesis checks, delete the Excalidraw lane".

### 9. Major: multiple roles are listed that the code does not need
- Evidence: section 4 lists seven rows (Explainer, board executor, layout compiler, content specialists, verifier, research, coordinator).
- Reduction:
  - Research is existing tools, and the brief says so. It is not a role.
  - The coordinator is existing code. It is not a role.
  - "Content specialists" are described as tool calls. They are not agents.
  - The verifier is mostly code.
  - What remains is one model decision (the typed spec), one pure function (validate and lay out), and one coordinator hook.
- Requirement: remove "specialist" and "role" as terms in the recommendation. Say plainly: one lesson-generation turn emits a typed spec; deterministic code validates and lays out; code verifies numbers; existing research tools feed the lesson turn. Keep the "specialists never change progression, grading or mastery" rule as an invariant.
- The brief's own text already rejects a multi-agent runtime (Alternatives). The leftover role table creates the impression that one is planned.

### 10. Major: new-target-kind change is under-weighed
- Evidence: section 2 notes four closed places: the coordinator, the checkpoint, `ExplanationRequest` and render validation. Section 10 lists "target kind and ids for a board element" as an open decision.
- Problem: a fifth kind (`board_element`) changes four Python and TypeScript contract places, the generated TS contracts and persisted checkpoints that are already `v:1`. This is the most expensive single step in the plan, and it is only for "click an element to ask about it".
- Cheaper alternative [P]: a learner click opens a normal Little Aven question (`exploration_answer`) with the element label and its unit id in the question text. This needs no new kind. Add the typed kind later if the cheap path proves too weak.

### 11. Major: free-tier and cost are not quantified
- Evidence: gpt-4.1-mini only, single worker on 2 OCPU and 12 GB (`FREE_TIER_DEPLOYMENT.md:21,30`), and a retry-until-valid loop (`visualizers/tool.py:~95-105`).
- Problems:
  - "Prepared in parallel" means more simultaneous Azure calls on one deployment. Quota limits (429s) are the likelier failure than CPU. The brief never mentions rate limits.
  - Each board step may mean a plan call, a repair retry, narration, and a verifier call. The cited research system used about 15 times the tokens of a chat. The brief cites this for rejecting multi-agent, but does not apply it to its own pipeline.
  - Layout code on the client is free, but SQLite growth, backup size and the per-user data layout (`StoreScope`) are not addressed for a persisted log.
- Requirement: add a per-lesson call and token budget to the brief (for example "no more than N extra model calls per lesson batch"), and measure it in E2.

### 12. Major: indirect prompt injection and agent-supplied content are under-treated
- Evidence: the brief's security text is about element JSON, `customData` and the 5 MB MCP cap (section 6). It leaves the read-back path open (section 10, "how a learner's drawing is read back by the Explainer").
- Problem:
  - Research results from `web_search` and `web_fetch` land in labels.
  - Board text and learner annotations may then be fed to the narration or chat prompt. The chat loop has tools (`exec`, workspace, others). Text from the web or the learner is then an instruction path into a tool-capable model.
  - For deterministic rendering, React escaping and Mermaid `securityLevel: "strict"` (`Mermaid.tsx:55`) cover display XSS, but not this path.
- Requirement: treat board text as data. Never put board or source text into a tool-capable prompt as instructions. Cap and sanitize label length and charset. Block `link`, `embeddable`, `iframe`, `image` and raw `customData` from the model (the evidence already lists these). Add this as a numbered principle.

### 13. Major: the release state of the base is understated
- Evidence:
  - The brief cites `i8_results.md` (incomplete, release held) and manual-clip Interactive.
  - `i8_results.md:4` says "Quiet production flags remain off".
  - `runtime_settings.py:41-52` defaults all lesson flags to True. The docstring at `:1548` still says "all off by default".
  - Docs and code disagree on whether Interactive is enabled. The repo is authoritative, so the code reading wins.
- Problem:
  - The brief builds on a feature whose own documentation disagrees with its code defaults.
  - An unreleased base changes under the board work, so any board contract (target kinds, checkpoint) may move.
  - PocketBase deployments cannot run the Explainer at all (`sessions.py:87-92`).
- Requirement: record the flag drift as a precondition, and add an explicit dependency: "the board contract is frozen only after the Explainer's `lu1` and checkpoint contracts are released".

### 14. Nit-level labeling and accuracy issues
- Section 3, equations row: labeled "[V] KaTeX in `web/package.json`". `package.json` lists `rehype-katex` (line 58); KaTeX is a transitive dependency. Reword to "rehype-katex [V]".
- Section 3: the brief omits Cytoscape from the capability table, though the owner named it. In the repo it is declared (`package.json:39`) but only aliased in `next.config.js:179-196` for Mermaid. It has no component imports (`rg` over `web/components` found none). Say so, so nobody counts it as a usable renderer.
- Section 10: "Route budget `/chat` is at its limit [V]". The 1020 of 1020 figure comes from a spec doc (`interactive_20261102_implementation.md:81`), not a fresh measurement. The budget script counts only chunks in the route's server HTML (`repo_evidence.md` section 5). Dynamic imports likely do not count. So the budget does not forbid Excalidraw as a lazy import. The real cost of a lazy 47 MB package is first-open latency and mobile memory, which nobody has measured. Relabel the budget claim [V, doc-derived] and add "cost of lazy load unmeasured [U]".
- Section 2, first row: "Draw a step just before or as it is spoken" cites signaling and contiguity but labels the basis [U]. Fine. The next row on word timing is correctly [V].
- Section 2, "Where does the learner point?" labels [P] and [V] correctly.
- "The flagship is a good test" (section 2): unlabeled. It is an [H].
- Section 6: the 28-68 percent and 4-20 percent figures come from a Graphviz study with GPT-4o and o3 (`pedagogy_and_patterns.md` A7). Label them [X] with that scope.
- Section 7 "Nothing like this exists today" is correctly [V]. "A board therefore needs its own read path" is [P].
- Section 8: "Verification that code can do" is [P]. Say that the Python check runs in the exec sandbox, or in-process. The free-tier doc says to disable or isolate exec, so this has a dependency (`FREE_TIER_DEPLOYMENT.md:53`). Pure-JS verification in the browser avoids that.
- Section 14, E3 says "Needs authorization: No". E3 writes test code and the brief itself says "code needs approval later". Fix the contradiction.
- Brief line 7: "27 open findings". I could not check this from the supplied materials. Mark it [U] or cite the file.

### 15. Minor additions the brief overlooks
- Interactive mode and Little Aven already cover interruption and clarification (`LittleAvenExplanation.ts`, the `exploration_answer` target). The brief should say plainly that the interruption experience already exists and the board only adds visual state to it.
- Mastery state exists (`mastery_path` capability). The pedagogy file's expertise-reversal rule ("don't over-scaffold strong learners") suggests a read-only mastery input into the "draw or not" decision. This respects the "specialists never change mastery" rule and adds the one adaptive lever the brief currently lacks. Mark it [H].
- The pedagogy file's research-supported alternative to live drawing is code-computed visuals (`Interactive Sketchpad`, `pedagogy_and_patterns.md` A7). The brief reaches the same conclusion ("code does geometry") but credits it to design preference. Cite it.
- Accessibility: Quiet mode is audio-first. A deictic narration ("this arrow") with a canvas-only board is unusable without sight. A DOM-based lane with real text and aria gives this for free. This is another reason the deterministic lane should be the base.
- Language: narration prompts are only `zh` and `en` (`explainer.py:18`). Board UI strings fall under the en/zh i18n parity gate. Labels from the model should be language-neutral.
- Learner drawing: the brief's biggest concession to Excalidraw is learner drawing and annotation. The pedagogy file (A6) says unguided drawing is not reliably helpful, and that models also read learner sketches poorly (SketchJudge, [U]). The brief should say the Explainer reads back only a typed summary (which element was circled), not pixels.

## Where deterministic rendering wins (answer to the owner's question)
- Backpropagation graph: typed nodes and edges with deterministic layout (a layout library plus SVG or React). Excalidraw has no layout, and the model would be placing coordinates.
- Equations: KaTeX, beside or inside the typed lane. Excalidraw has no LaTeX (open issue since 2022).
- Flow and process (photosynthesis): Mermaid, already lazy and `strict`, then optionally the Excalidraw converter if hand-drawn style matters (flowcharts only).
- Plots: Chart.js (already present) or a small plot library.
- Geometry (circle): GeoGebra is already loaded, but the license is non-commercial and a CDN dependency (`Geogebra.tsx:37`); the brief flags it [U]. JSXGraph (MIT or LGPL) is the alternative.
- Numbers: code verification (E3).
- Excalidraw wins only for free-form sketch, circling and arrows, and learner drawing. The brief should not say "Excalidraw is only a lane" and then plan the first spike around it. That claim contradicts its own table, where Excalidraw is the preferred owner of just one row.

## Required decoupling principles for the Concepts Brief / PRD
1. State where the executor runs, and how multiple tabs are handled (Finding 1).
2. Name which component decides visuals (Finding 2), and the sync grain: one board step per lesson unit (Finding 3).
3. No second typed-payload protocol. New representations are visualizer plugin types or lesson fences (Findings 4, 6).
4. Persist declarative step scenes, not an imperative replay log. Version the scene schema from day one (Finding 5).
5. No new coordinator target kind until the cheap `exploration_answer` path is shown insufficient (Finding 10).
6. Excalidraw, if adopted, lives behind one client-only adapter with an agent vocabulary of our own, pinned to 0.18.1, and with an explicit drop condition (Finding 8).
7. Board and source text is data, never instruction (Finding 12).
8. Freeze the board contract only after the Explainer base is released (Finding 13).
9. Per-lesson call budget and a parallel-call limit under Azure quota (Finding 11).
10. Experiments: reorder to E2 and E3 first, add comparison arms (b) and (c) and the falsifiers in Finding 7, and defer E1.

## Files referenced
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\concepts_brief_teaching_environment.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\repo_evidence.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\excalidraw_and_alternatives.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\pedagogy_and_patterns.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\features\chat\model\explanation.ts`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\features\chat\model\explanation-types.ts`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\capabilities\lesson\explainer.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\core\turn_request.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\services\session\learning_experience.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\services\session\event_preview.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\services\config\runtime_settings.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\visualizers\tool.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\visualizers\protocol.py`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\package.json`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\next.config.js`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\scripts\route_budgets.mjs`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\conversational_explainer_i8_results.md`
- `C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\interactive_20261102_implementation.md`
