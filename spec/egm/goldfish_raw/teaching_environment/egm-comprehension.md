<!-- Raw reviewer report. Reviewer: egm-comprehension (Naive Reader Brainstormer). Task/agent id: a1b18a116140ee18c. tool_uses: 25, duration_ms: 447326. Status: completed. Written verbatim by synthesizer. -->

NAIVE READER BRAINSTORM REPORT: teaching-environment brief (concepts_brief_teaching_environment.md)

Scope and method. I read the persona, the brief, the three evidence files and the related concepts_brief.md. I checked repo claims directly in code. Repo code outranks the brief and the evidence files, and I note conflicts. Nothing was run. Every finding uses the persona format: Severity, Dimension (all UX & Developer Ergonomics), Usability Friction (with evidence), Ergonomic Requirement (what the brief or PRD must say). Where a finding needs a label fix, I name the right one of [V], [X], [P], [U], [H].

Headline verdict. The brief's analysis is mostly honest and well labelled. Its recommendation (Concept C, "board log with lanes") is stronger than its evidence. The staged work it describes, "log + executor + deterministic graph lane", is Concept B plus infrastructure. Nothing in it shows that a shared, persistent, operation-logged board teaches better than a progressive-reveal panel. The Explainer's real limits (a text-only narration, one audio blob per unit, no tools) are not reconciled with "Explainer acts as planner". The flagship scenario is chosen so that it favours the deterministic lane, so it cannot falsify the whiteboard thesis.

---------------------------------------------------------------------
A. DOES IT IMPROVE TEACHING? FLAGSHIP AND FALSIFIABILITY

A1. MAJOR. The flagship cannot test the whiteboard hypothesis.
- Friction: §3 and §13 say the backprop lesson is "mostly a graph plus equations", handled by non-Excalidraw tools. Backprop therefore tests Concept B (typed panel, progressive reveal). The whiteboard ideas (free sketch, circling, learner drawing) are pushed onto geometry and photosynthesis. Those two get no pass or fail criteria. The headline experiment E5 is "paired comparison... short comprehension check". It has no stated arms, sample size, success threshold or stop condition.
- Evidence: brief §2 last paragraph, §13, §14 E5. The pedagogy file A5/A6 holds the relevant finding. In Fiorella & Mayer, live drawing beat pre-drawn only when the hand was visible. A drawing with no hand was no better than a pre-drawn one. The brief does not mention this. That result is a direct risk to the "drawn live" premise.
- Requirement: E5 must name its arms before anything is built.
  - Arm 0: the existing Explainer on the same topic.
  - Arm 1: the same final figure shown all at once, with narration.
  - Arm 2: the same figure revealed step by step, with narration.
  - Optional arm 3: add a pointer or annotation.
  - Falsifiers to state: Arm 2 is no better than Arm 1 on a transfer item, or the interruption task shows no gain. Either result means the "live board" investment is not justified, though a static figure might still be.

A2. MAJOR. The baseline is unstable and the brief does not say so up front.
- Friction: §2 says the honest comparison is "against the existing Explainer". The Explainer is unreleased and unevaluated: "I8 is incomplete and release remains held" (spec/egm/conversational_explainer_i8_results.md:3-6). Interactive mode is manual clip capture. You cannot measure a delta against a baseline that has no measured quality.
- Requirement: add a precondition. Either the Explainer baseline is measured first (even five prompts and a rubric), or E5 reports "visual vs no visual on the same Explainer build". It should not claim improvement over a moving target.

A3. MAJOR. Interruptibility may be a smaller benefit than the brief assumes.
- Friction: the evidence file (pedagogy B5) cites the Khanmigo RCT. Engagement is the binding constraint, and most students rarely message. The brief's vision is built around "answering interruptions". The cited evidence suggests learners will rarely interrupt, so the value comes from proactive visuals and pacing, not from interruption handling. The brief does not use this finding.
- Requirement: record it as a risk [H]. Make the interruption task in E5 one measured item, not the product's premise.

A4. MAJOR. The overload guard rests only on [H].
- Friction: "One new visual idea per concept, hard cap on elements per step" is labelled [H]. The pedagogy file's own number is "<= 3-4 new elements per segment, tuned by A/B", and it is INFERENCE. The brief does not carry the number, so a design reader cannot tell what the cap is.
- Requirement: state the starting cap, label it [H], and add it to E5 as a tuned variable.

A5. MINOR/MAJOR. The "28 to 68 percent" diagram-error claim misreads its source.
- Friction: §8 says context inconsistency was 28-68% and factual hallucination 4-20% "depending on the model". The study (arXiv 2601.20476, pedagogy A7) varied the prompting pipeline more than the model. The low end of each range is the best configuration (0.28 and 0.04) and the high end is zero-shot (0.68 and 0.20). The study used Graphviz diagrams from text with GPT-4o and o3, not boards or gpt-4.1-mini. The brief does say "does not use gpt-4.1-mini", which is good.
- Requirement: reword to "zero-shot 60-68% context inconsistency and 12-20% factual hallucination; best prompting 28% and 4%". Label it [X] for the figures and [U] for applicability.

---------------------------------------------------------------------
B. RELATIONSHIP TO THE EXISTING EXPLAINER AND COORDINATOR

B1. BLOCKER for the "Explainer plans visuals" claim. The brief contradicts the Explainer's real shape.
- Friction: §4 says "Explainer... Also acts as planner: its output says which representation, if any, a concept needs [P]". In the code, the Explainer's narration is "One bounded teaching completion, outside the tool/memory orchestrator" (deeptutor/capabilities/lesson/explainer.py:1). It takes only language, delivery_role, maximum_characters, question and target text (explainer.py:24-30). It has no tools and max_tokens=1800 (:39). It returns one script, and TTS is one whole blob (<=3000 chars, one speech receipt). Lesson text comes from a different path: the chat-loop lesson extension.
  - A "specialist tool call with typed output" has no home inside the narration path.
  - The narration path cannot see the board (evidence 1.3 item 3).
  - The brief never says which of the two paths (lesson-generation loop or narration completion) plans the visual.
- Requirement: the brief must say where planning happens. Two options exist:
  - (a) Planning rides on lesson generation. The loop already has tools (`LoopExtension`, capabilities/registry.py) and units are produced there, so the plan is attached to each lu1 unit at generation time.
  - (b) The narration completion emits structured cue markers alongside its script, with no tools.
  - State which is the working assumption. This is the central design question and it is currently undefined.

B2. MAJOR. Step-level sync is promised but the audio model does not support it. The brief also misses a cheap cue source.
- Friction: §2 says sync is "step-level, tied to a narration segment". Today narration is one script per target, synthesized as one blob, with a start event and an end event only (web/lib/speech-playback.ts:7-11). Board steps inside one unit have no clock to hang on. There are two cheap ways out, and the brief names neither:
  - The underlying audio object already exposes `currentTime` and `duration` (speech-playback.ts:3), so reveal times could be estimated from character offsets in the script [U]. The coordinator only forwards started and ended today.
  - Narration cue markers (B1 option b).
  Splitting narration into per-step clips would break the "coverage: whole" receipt model (explanation-types.ts:38), the progress states and the 3000-character budget. The brief should flag it as a high-cost path.
- Requirement: add one paragraph, "Sync mechanism candidates", with proportional-offset cues, cue markers and per-step clips, plus the cost of each. Make step timing a measured item in an experiment ("reveal lands within the right sentence N% of the time").

B3. MAJOR. "One revision counter" (§11) is an overclaim. A second state authority is implied.
- Friction: the coordinator already carries epoch, intentId, targetRevision, narration revision, unit revision and a checkpoint CAS revision (explanation.ts token and fencing, 163-170; explanation-types.ts; learning_experience.py). The board log adds another. §11 says "one writer, one log, one revision counter". The brief also never says where the executor runs.
  - The coordinator is "Page-local ownership only... performs no I/O" (explanation.ts:21). Client memory is authoritative.
  - A persisted board log with a server-side revision (§7) would create a second authority for "what is current".
  - If the executor is in the browser, a reload cannot rebuild the board without the server log.
  - If it is on the server, the coordinator's synchronous cancel-before-listeners behaviour (explanation.ts:190-205) no longer covers board effects.
- Requirement: decide and state which side applies board operations. Say how board revisions relate to targetRevision. Replace "one revision counter" with an explicit mapping (for example, the board revision is derived from the unit's target revision plus an operation sequence number).

B4. MAJOR. Target-kind claim: partly overstated. Verified in code.
- The brief says target kinds are closed in four places. Checking code:
  - ExplanationRequest: `Literal["home_unit","exploration_answer"]` (turn_request.py:162).
  - Coordinator: `ExplanationTarget` union (explanation-types.ts:6-13) and `validRender` (explanation.ts:262).
  - Checkpoint: only `Literal["home_unit"]` (learning_experience.py:49). It is closed more tightly than the brief says. The checkpoint does not carry exploration_answer at all, and many coordinator branches test `kind === "home_unit"` (explanation.ts:159, 208, 244, 471, 474, 508).
  - Adding a board target kind therefore touches more call sites than "four places". The brief's [V] holds in spirit but understates the change.
- Requirement: fix the wording to "closed in the request model, the coordinator union, render validation and a stricter checkpoint (home_unit only)", and note that many `home_unit` branches would need review.

B5. MAJOR. Interruption flow with Little Aven is unspecified, and the layout is unspecified.
- Friction: when a learner asks a question mid-board, the Little Aven answer appears in the side panel and the existing return policy is "recap vs full vs clarification" (explanation.ts:227-293). Missing in the brief:
  - what the board shows during the clarification;
  - whether the clarification can draw (a second writer context);
  - how the board returns to the right step after the panel closes. The §2 interrupt row says only that "the executor rejects stale ops".
  - how the board, Little Aven, chat, QuietLessonPlayer and InteractiveLessonControls fit on a responsive page. §10 leaves "route, panel or layout" open.
- Requirement: add a short interruption walk-through (board state before, during, after) using the existing delivery roles. Treat "where the board lives" as a Blocker for any design phase, not just an open question.

B6. MAJOR. The brief omits the repo's existing validated-figure pipeline, and the "board" partly duplicates it.
- Friction: §3's table never mentions `deeptutor/visualizers/` or the `visualize` capability. Per evidence §3 and §2.6, the repo already has:
  - a plugin registry with built-ins svg, mermaid, mindmap, chartjs, html, manim, geogebra;
  - a validated envelope with schema-checked retry (`submit_visualization`, visualizers/tool.py);
  - a 200,000-character payload cap (visualizers/protocol.py:19, verified);
  - `VisualizationViewer` rendering svg, mermaid, chartjs, html (sandboxed iframe) and geogebra;
  - sandboxed user-package iframes with a postMessage protocol.
  "Typed output validated by deterministic code" is exactly what this already does. The evidence file even calls it "the closest thing to a canvas protocol". Its limits are real and should be the brief's argument: whole-message render keyed to `msg.capability === "visualize"`, one-shot, no step reveal, no per-unit attachment.
- Requirement: add a row for it to §3. State in §7 and §13 what the board adds over extending that registry with a stepwise-reveal field and a per-unit attachment. If the answer is "persistence plus revisions", say that plainly.

B7. MINOR. Interactive-mode state is described inconsistently across docs, and the brief doesn't say which governs.
- Per evidence 1.1: spec docs say "unavailable" and code enables it (learning_mode.py:12-39). The brief says "manual clip capture, not hands-free", which matches the code. Fine, but add the doc-vs-code note because §10 relies on it.

---------------------------------------------------------------------
C. ARE MULTIPLE AGENTS OR ROLES NECESSARY?

C1. MAJOR. The role table has seven rows but only one agent. This inflates the apparent design.
- Friction: §4 lists Explainer, Board executor, Layout compiler, Content specialists, Verifier, Research and Coordinator as "roles". Five are deterministic code or existing things. The title "Agent-Orchestrated Teaching Environment" promises orchestration that §11 and §13 then disclaim ("Do not attach any new agent roles"). A naive reader gets the wrong picture.
- Requirement: rename the file and heading (for example "Narrated Teaching Board"). Reduce §4 to two columns: "the one model-driven step" and "code components". Drop the word "specialists" until E2 shows one model call cannot do it.

C2. MAJOR. For the flagship, no specialist is needed. A fixed worked example computed in code removes the model from the numbers.
- Friction: a backprop lesson on a small fixed network (2-2-1 with chosen weights) has forward and backward values that code can compute exactly, in the exec sandbox or in plain browser code. The model then only chooses which step to explain and narrates it. E2 asks whether gpt-4.1-mini can "emit a valid typed board plan (nodes, edges, equations, concept ids)". That tests the hardest version (model invents the network, the labels and the plan) before testing the easy version (model picks from a computed set).
- Requirement: add a lower rung to E2: "template and computed values, model selects step and wording only". If that rung passes and the free-plan rung fails, ship the lower rung. This is the cheapest answer to the flagship.

C3. NIT. A "layout compiler" for a layered network is arithmetic.
- A feed-forward net needs x = layer index and y = node index. No dagre or elkjs is needed for it. The brief's candidate list (React Flow, JSXGraph, dagre, elkjs, Mafs; §Alternatives) is longer than the flagship needs. Plain SVG from React plus KaTeX labels suffices. Cytoscape is already in package.json but unused; the evidence (web/next.config.js alias only, no imports) shows it is a dead dependency, and the brief omits it. State that. Do not pick React Flow before showing that SVG fails.

C4. MINOR. Verifier as a "role" is a function.
- Compare computed values to the labels: a fixture test (E3). Keep it a function in the executor and drop it from the role table.

---------------------------------------------------------------------
D. DETERMINISTIC RENDERING VS MODEL-GENERATED CANVAS OPERATIONS; IS EXCALIDRAW "ONLY A LANE"?

D1. MAJOR. The brief itself shows Excalidraw is the main reason for a "board" at all. The "only a lane" framing hides this.
- Friction: with Excalidraw out, a "shared board" becomes a vertical or tabbed stack of typed components (graph, equation, chart, figure). That is Concept B, which the brief rates "No" on learner drawing only. So the board concept is justified by two features: learner drawing and teacher annotation (circling, arrows). Evidence on those is thin or negative:
  - unguided learner drawing can hurt (drawing meta-analysis g = -0.15 when support did not aid integration; pedagogy A6, UNVERIFIED-S);
  - multimodal LLMs grade hand-drawn diagrams poorly (SketchJudge, UNVERIFIED-S);
  - how the Explainer reads a learner's drawing is listed as an open decision (§10);
  - the Explainer sees only text today (B1).
  The brief's own Excalidraw findings (no math, no layout, no screen-reader support, an unvalidated updateScene, a beta skeleton API, an open Next 15.5 + Turbopack crash, 46.8 MB unpacked, master ahead of release) all weigh against it.
- Requirement: state plainly that the Excalidraw lane is justified only if E5 shows annotation or learner drawing helps. Until then, the build target is a progressive-reveal panel. The "lane" should be a spike with a kill criterion (not "must earn its place" without saying how).

D2. MAJOR. The deterministic wins are underused in the brief, and one cheap one is missing.
- Equations: KaTeX already renders in markdown (RichMarkdownRenderer.tsx imports it). A derivation reveal is a list of markdown math blocks revealed in order, with no canvas.
- Charts: Chart.js via the visualize envelope.
- Flow and process (photosynthesis): Mermaid already lazy-loaded, or a generated image through the existing `imagegen` tool.
- Geometry circle: GeoGebra is already shipped and has a vision-solver and commands (Geogebra.tsx); the licence question is an existing exposure, not only a new one.
- Code or numbers: exec sandbox.
- The brief says "reuse before adding any library" (§11) but does not map each of the three scenarios to a rung. Do that mapping in one small table. For photosynthesis and the circle, Excalidraw would be the fourth choice.

D3. MINOR. A packaging error in a [V] label.
- §3 row 1 says "KaTeX in web/package.json [V]". Only `rehype-katex` is declared there (package.json:58). `katex` itself is imported (RichMarkdownRenderer.tsx:8) without a direct declaration. Fix the label to "rehype-katex declared; katex pulled transitively". Not harmful but it is a "verified" claim that does not match.

D4. MINOR. Non-Latin text in Excalidraw.
- The Excalifont subsets cover Latin, Cyrillic and Greek (excalidraw_and_alternatives §1.4). The app ships zh, de, fr, pl, uk and en locales, and i18n parity is enforced for en and zh. Chinese board labels would use a fallback font [U]. Not in the brief's risk list. A DOM/SVG lane handles CJK with the page fonts.

---------------------------------------------------------------------
E. LABELS AND EVIDENCE HYGIENE

E1. MAJOR. Unlabelled or mislabelled proposals.
- §Overview point 4 "Code does the geometry, the model does the meaning": a design principle with no label. It should be [P] or [H].
- §2 "The flagship scenario is a good test because it needs several linked representations": unlabelled [H]. It is the claim A1 questions.
- §3 "other tools in this repo or cheap additions handle better" and "[U] fit for the flagship lesson" for React Flow: fine, but the sentence in the Overview is unlabelled.
- §9 and §12 (architecture table): the "Yes/Weak/No" cells carry no labels. Most are [U] or [H]. "Interrupt and revision support: Rebuild from scene" is [U].
- §6 uses one blanket [X] for facts that came from different evidence methods. The 46.8 MB figure is a registry value. `updateScene` behaviour is "as summarized by a fetch tool", which the evidence file itself says to re-read before relying (excalidraw_and_alternatives caveat line 5 and §2.2). Add "[X, from summary]" for those.
- §10: "/chat at 1020 of 1020 KB [V]" comes from a spec doc (interactive_20261102_implementation.md:81, which I confirmed) and the budget script (route_budgets.mjs:13-14 confirmed 1_020). The budget counts only chunks present in the route's server HTML. Dynamic chunks may not be counted (evidence marks this PARTIAL). So the budget forces lazy loading but is not itself proof of a size problem. Label it [V] for the number and [U] for the effect.
- Requirement: add labels to the items above. The doc's own rule is that every major proposal carries one.

E2. NIT. "Concept identity (lu1)" is used loosely.
- §5 and §7 attach board steps to "concept ids" and call lu1 units "lesson units [V]". The prior brief (concepts_brief.md:23) says units are "not treated as a validated semantic concept map". lu1 units are structural text units. A backprop lesson might put forward and backward passes in one unit or split a derivation across several. State that board steps map to units and may need sub-ids [U].

E3. NIT. Evidence-file wording versus the brief's [V] for coordinator interruption (§2): "[V] coordinator ... [P] board follows it". Fine. But "retains the learner's input" refers to the retained-input ledger, a different file (web/features/chat/model/retained-input.ts). Cite both.

---------------------------------------------------------------------
F. RISKS AND OVERLOOKED CAPABILITIES

F1. MAJOR. Persistence path: the brief's reading is correct and I confirmed it, but it understates the cost of the preferred option.
- Confirmed: event previews cap at 200 events / 128 KB (event_preview.py:14-15), and only `ask_user` and `mastery_question` are protected (:36). A board needs its own read path, as §7 says.
- Missing: PocketBase deployments cannot run Quiet or Explainer (sessions.py; evidence 4). A board log table is a third SQLite table family to migrate and back up on the free-tier VM. The brief mentions SQLite but not backup and growth. FREE_TIER_DEPLOYMENT.md notes SQLite-aware backups.
- Requirement: add a size bound for the board log per session and a retention rule. Say whether proposals are ever stored (the brief says no, which is good).

F2. MAJOR. Security of agent-supplied content goes beyond Excalidraw elements.
- The brief's rule "never accept raw elements from the model" is correct. Also needed:
  - Text from `web_search` and `web_fetch` flows into labels. That is a prompt-injection path from the web into a surface the learner treats as authoritative. The brief lists "research evidence" as an input but not this risk.
  - Any Mermaid source goes through the Excalidraw converter, which had an XSS fix in 0.18.1 (excalidraw_and_alternatives §4.1).
  - `link`, `embeddable`, `iframe`, `freedraw` and `image` must be rejected from agent ops (evidence §7.2). The brief states only "small DeepTutor vocabulary".
  - The existing HTML visualization path is a sandboxed iframe (`sandbox="allow-scripts"`, VisualizationViewer.tsx) with CSP on its own routes. A board in the main page has no CSP at all (web/next.config.js has no headers; evidence §5).
- Requirement: add a short "forbidden content" list and a statement of where untrusted text is rendered (DOM text with escaping, not HTML).

F3. MAJOR. Accessibility is right in direction but one-sided.
- The brief requires a transcript text equivalent per board step. Good. It does not note that the deterministic SVG/DOM lane gets screen-reader and keyboard support almost free (real DOM text, aria labels), while Excalidraw cannot. That is an additional reason to prefer lane order B-then-A. Also unmentioned: the app is a responsive web app with no native mobile (AGENT.md), so touch drawing and small screens are in scope. Excalidraw has open mobile issues (#9705).

F4. MINOR. Cost is stated for multi-agent systems and not for this design.
- The "about 15x tokens" figure is for Anthropic's research system, not for this design. For gpt-4.1-mini the per-step cost is the extra calls for the board plan, the retries on validation failure (the visualize tool already retries) and the narration that must now also reference the board. Free-tier means free hosting, not free tokens (FREE_TIER_DEPLOYMENT.md:52). Add a "calls per lesson step" budget as a measured item in E2, with a ceiling.

F5. MINOR. Vision/critic ideas are risky under the model constraint.
- The pedagogy file recommends a render-and-look critic. Whether gpt-4.1-mini vision is configured in this deployment is not stated anywhere in the brief [U]. Prefer code checks (the brief already says so) and mark any screenshot critic as out of scope.

F6. NIT. "Release state of the Explainer base" is listed as a risk but without a consequence.
- Say: nothing built on this should be exposed unless the Explainer's release gates pass, and the board should sit behind its own flag, so it cannot hold up or destabilise the Quiet-mode release.

F7. Better coordination idea (cheap).
- Treat each board step as data on the unit, not as live "operations". A per-unit "visual plan" (list of steps with ids and cue anchors) is generated once with the lesson or narration, validated once, and then replayed deterministically on the client when the unit plays. Interruption means stop advancing steps. Return means re-render from the plan up to the last completed step. This needs no operation log, no revision counter and no concurrent writers, and it fits the coordinator's existing "start, stop, token fences" model. The log-with-revisions design is only needed if the learner or a second writer can change the board. Make that the explicit trigger for building the log (consistent with the pedagogy file's own point 9, "add revision numbers only if learner drawing or a second writer is introduced").

---------------------------------------------------------------------
G. READABILITY FOR A NEW TEAM MEMBER (persona focus)

G1. MAJOR. Undefined project terms.
- The following appear without definition or link in the brief: "Little Aven", "Quiet/Interactive mode" (linked only through the old brief), "lu1", "lesson intent" (a coordinator term, used in §2), "supersede", "lane" (first used in the Overview; defined only in §9), "executor", "route budget", "Home /chat", "I8" (`i8_results.md` cited with no explanation), "Goldfish reviewers", and "E1 to E5" (defined in §14 but used from §13).
- Requirement: add a 10-line glossary under the label legend, or link each term once to concepts_brief.md and the relevant spec file.

G2. MINOR. The brief is hard to scan for a decision.
- The "Next decision for the owner" is on the last line. Move it to the top with the recommendation and the two experiments. Give the three architectures names in the first use ("A. narrated Excalidraw / B. typed panel / C. log with lanes"), since the Overview refers to "Concept C" only at §13.

G3. NIT. Terminology collision.
- "Specialist agents" (owner mission), "specialists" (§4), "content specialists" and "tool calls with typed output" (§11) name the same thing in four ways. Use one term.

---------------------------------------------------------------------
H. WHAT IS SOUND (so it is not changed by accident)

- Single writer and proposals-not-writes is well supported (Cognition, Anthropic, LangChain in the pedagogy file Part C).
- Rejecting raw Excalidraw JSON from the model, owning the operation vocabulary and keeping a side table keyed by element id are well grounded in the evidence.
- The coordinator claims check out in code: `createExplanationCoordinator` at explanation.ts:175, `isCurrentExplanationJob` at :163, the stale-token drop at :319.
- Parallel tool calls inside one chat round, one capability per turn, 1020/1020 KB, SQLite persistence and the 64 KB checkpoint match what I confirmed.
- The experiment cost rule (four or five prompts) is respected.

---------------------------------------------------------------------
PRIORITISED REQUIREMENTS FOR THE NEXT REVISION
1. (Blocker) Say which path plans the visual (lesson-generation loop or narration completion) and how the narration sees or emits board cues (B1, B2).
2. (Blocker) Decide where the board lives on the page and what it shows during a Little Aven clarification (B5).
3. (Major) Restate E5 with named arms and falsifiers, including "same final figure at once" as the control (A1, A2).
4. (Major) Add a "template + computed values" rung to E2 (C2).
5. (Major) Decide where the executor runs and how board revision relates to targetRevision (B3). Replace "one revision counter".
6. (Major) Add the existing visualizers/visualize pipeline to §3 and §13 (B6). Retitle away from "Agent-Orchestrated" (C1).
7. (Major) Reframe Excalidraw as a kill-criterion spike justified only by annotation and learner drawing (D1). Map each scenario to its existing renderer (D2).
8. (Major) Fix labels (E1, D3), the diagram-error range (A5), and the target-kind wording (B4). Add a forbidden-content list (F2), a log size bound (F1) and a glossary (G1).
9. Consider the "per-unit visual plan, replayed" alternative to an operation log (F7) as the default until a second writer exists.

Files read (absolute): C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\concepts_brief_teaching_environment.md; ...\spec\egm\concepts_brief.md; ...\spec\egm\research\teaching-environment\{repo_evidence,excalidraw_and_alternatives,pedagogy_and_patterns}.md. Code checked: web\features\chat\model\explanation.ts, explanation-types.ts; deeptutor\core\turn_request.py; deeptutor\services\session\learning_experience.py, event_preview.py; deeptutor\capabilities\lesson\explainer.py; web\lib\speech-playback.ts; web\package.json; web\scripts\route_budgets.mjs; web\components\Geogebra.tsx; deeptutor\runtime\agentic\tool_dispatch.py; deeptutor\visualizers\protocol.py; spec\egm\interactive_20261102_implementation.md:81.

Limits: I did not re-verify web claims (cannot open URLs). I did not read .env, data/ or keys. A glob over spec/egm timed out, so I did not list the other files in that folder.
