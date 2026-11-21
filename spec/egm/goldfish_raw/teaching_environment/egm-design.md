<!-- Raw reviewer report. Reviewer: egm-design (Skeptical Architect Brainstormer). Task/agent id: ad657aac018b8232e. tool_uses: 13, duration_ms: 260269. Status: completed. Written verbatim by synthesizer. -->

DESIGN CRITIC (Skeptical Architect Brainstormer) report, BRAINSTORM mode.
Target: C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\concepts_brief_teaching_environment.md
I read the persona, the brief and all three evidence files in full. I spot-checked repo code only where the brief's claims depend on it: explanation.ts, explanation-types.ts, event_preview.py, route_budgets.mjs, web/package.json and lesson/explainer.py. I did not re-verify every line citation in repo_evidence.md.

OVERALL VERDICT
- The brief is honest and better labelled than most. Its core instincts are right: one writer, code does geometry, tool calls instead of agents, and Excalidraw not as the base.
- It still has one conflict with repo code, plus a framing problem and an unfalsifiable benefit claim.
- It also keeps an architecture (an operation log and a single-writer executor) that is bigger than its own flagship scenario needs.
- It has no Blocker. I count 4 Major findings and several Majors on process and labelling below, with the rest Nits.

Severity scale: Blocker = must change before the brief can go forward. Major = real flaw that changes the recommendation or scope. Nit = wording or labelling.

---
A. DOES IT IMPROVE TEACHING, AND IS THE FLAGSHIP RIGHT?

A1. Major. The baseline is undefined, and the brief names no kill criterion.
- Section 2 says the honest comparison is "against the existing Explainer on the same topic". But the existing Explainer has not passed its own evaluation. `conversational_explainer_i8_results.md:3-6` says I8 is incomplete and release is held (repo_evidence 1.1).
- So E5 compares a new feature against an unreleased, unmeasured baseline. Nothing says what result stops the project. The brief says "the system should often choose not to draw" [H] but defines no test of that.
- Mitigation requirement:
  - Fix the comparator now. Use Explainer text plus an existing Mermaid or KaTeX figure on the same backprop content, not a plain chat answer.
  - Add pre-registered stop conditions. For example: no gain on a 5-item transfer check; or a gain only on learner satisfaction; or a visual error rate above a set bar.
  - The comparison must be able to show "board = no better than Explainer plus static figure". If it can't, it isn't an experiment.

A2. Major. Backpropagation is a good stress test for "can it be built", but a weak test for "does the board help". It also favours the wrong architecture.
- It is a graph plus equations plus number flow. The brief itself admits this (section 3): the lesson maps to typed nodes and edges, KaTeX, and a Python numeric check.
- All of that is deterministic content that does not need a canvas, a shared board or an Excalidraw lane. So the flagship cannot show the value of the part the brief is most uncertain about (free-form sketch and annotation).
- It also invites the strongest possible static baseline: one SVG or React graph per step with KaTeX, rendered by code. That is Concept B, and B will probably win.
- The two scenarios that actually need a spatial lane, the geometry circle and photosynthesis, are demoted to "smaller checks".
- Additional falsifiers to add:
  - Does the stepwise reveal beat the same figure shown all at once, with the same narration? Mayer's dynamic-drawing effect is small, from short lab studies, and the brief's own evidence says animation is null when change specifics don't matter (A5 in the pedagogy file, labelled unverified-S).
  - Does it beat "Explainer text plus a final static figure" on a delayed transfer item?
  - Does an interruption mid-reveal leave the learner able to resume? That is the owner's own scenario and the part with no prior art.
- Recommendation: keep backprop as the build-feasibility scenario. Add one sketch-dependent scenario (the circle with learner-drawn or tutor-circled elements) as a co-equal test of the Excalidraw lane. Reword the claim that backprop is "a good test" to say what it tests.

A3. Major. "Sync" is not meaningfully available, and the brief concedes this but still plans around it.
- Playback has only whole-clip start and end events (`speech-playback.ts:6-9`). The narration is a single whole-script TTS blob capped at 3000 characters (`preparation.py:98-103`).
- Step-level reveal therefore means "draw step N while clip N plays". That is segmenting, not temporal contiguity or signaling in the Mayer sense. Deictic cueing ("this arrow") has no timing hook.
- The effect sizes quoted for signaling and contiguity cannot be assumed to transfer, and the brief correctly marks them [U]. But the design table then treats "point at the element it is talking about" as a working answer. That is [P], not a working answer.
- Recommendation: state plainly that, with the current TTS design, the available pedagogical mechanism is "reveal per narration segment", and test only that.

A4. Nit. The brief says the Explainer "also acts as planner: its output says which representation, if any, a concept needs" (section 4). This is the real teaching question, and nothing tests it. Whether gpt-4.1-mini can decide when not to draw is an [H] with no experiment (E2 tests validity of a plan, not the decision to draw).

---
B. RELATIONSHIP TO THE EXISTING EXPLAINER AND COORDINATOR (repo is authoritative)

B1. Major. The brief says the Explainer "also acts as planner" and "owns narration". The repo's Explainer cannot do that without a redesign.
- `deeptutor/capabilities/lesson/explainer.py:1` and `:7-55`: the Explainer is a derived narration completion. It has no tools, runs outside the tool/memory orchestrator, has `max_tokens=1800`, and receives only `language, delivery_role, maximum_characters, question, target` (text) at `:24-30`.
- It rewrites text into a TTS script. It does not "decide what to teach". The lesson text and structure come from the chat loop with the `lesson` loop extension, a prompt block only with `owned_tools = ()` (`lesson/loop.py:38-40`).
- So there are really two existing authorities: the chat-loop lesson author and the narration rewriter. "One shared Explainer owns experience, sequence, narration, context" is a new composite, not a description of what exists. This is a correctness gap in section 5 and the Overview.
- The brief's [V] on "the existing coordinator already supersedes" is correct and I confirmed it: `explanation.ts:163` (`isCurrentExplanationJob`), `:175` (`createExplanationCoordinator`), `:319`. But it supersedes narration and playback, not content authoring. Extending it to a board is [P], correctly labelled.
- Recommendation: rewrite the "one Explainer" sentence so it names which of the two existing components plans visuals, and what it is given. Today the narration step sees text only; the board plan would have to be authored in the chat loop (a tool call with a typed payload, the `submit_visualization` pattern) and passed to narration by reference.

B2. Major. The board, as described, duplicates three things that already exist.
- Validated typed payload tool. `visualizers/tool.py:61-140` already does: schema-validate, return failure text, model retries, commit an envelope. `MAX_PAYLOAD_CHARS=200_000`. The brief's "executor validates each proposed change" is that, with a longer lifetime.
- Visualization renderers. `VisualizationViewer.tsx` already dispatches svg, mermaid, mindmap, chartjs, html and geogebra by `native_renderer` (repo_evidence section 3, `:448-461`). This is Concept B's surface, nearly complete.
- Supersession. The coordinator already fences stale work by token.
- What is genuinely missing, per repo_evidence section "Things that do NOT exist":
  - inline per-event artifact rendering in a lesson message (the viewer is gated by `msg.capability === "visualize"`, `ChatMessageList.tsx:832`);
  - incremental step reveal;
  - a revision store;
  - a board target kind;
  - a text-visible target for the narration model.
- Recommendation: before adding a "board document" and "executor", write down which of these gaps the flagship lesson actually needs. The smallest change that closes them (an inline figure step with an id and a revision on an existing lesson unit) is a much smaller artifact than an operation log.

B3. Major. A new target kind touches more than the brief says, and the data and release implications are understated.
- Verified: target kind is closed in `explanation-types.ts:6-13` (`home_unit | exploration_answer`), `explanation.ts:147,264`, `explanation-checkpoint.ts:13`, `turn_request.py:162`, and the checkpoint schema (`extra="forbid"`, `v:1`). The brief's "four places" is right.
- It does not say that checkpoints already persisted with `v:1` are a migration concern, or that the 64 KB checkpoint cap (`learning_experience.py:24`) means a board can only be referenced by pointer.
- It also stacks this on a base the brief itself calls unreleased (risk list). Every added closed-schema change is made on a base whose API may still move.
- Recommendation: prefer riding on an existing `home_unit` plus a step index, not a new kind. Defer a "board element" target until a learner-points-at-element requirement has been tested.

B4. Nit. The decision to use `tool_result.metadata` as transport (repo_evidence 2.6 path B) is cheap. But it has no protected-card key in `event_preview.py:36` (`_CARD_METADATA_KEYS = ("ask_user", "mastery_question")`, verified), and previews cap at 200 events / 128 KB (`:14-15`). The brief notes this correctly. A step log stored as events is not a reliable store; a separate read path is needed, as the brief says. This is a cost the brief should price into "operation log" before preferring it.

---
C. AGENTS, ROLES AND INFRASTRUCTURE: WHAT IS NOT NEEDED

The brief's own simplifications are mostly right. I would cut further.

C1. Major. The role table still lists seven roles; for the flagship there is one.
- Explainer (exists), board executor, layout compiler, content specialists, verifier, research, coordinator.
- The first of these doing real work is the existing chat loop with one new tool. The "executor" and "layout compiler" are functions, not roles. The "verifier" for backprop is a Python numeric check. "Research" is not on the flagship path at all, since backprop on a 3-4-1 network needs no web search.
- A role table invites roles to be implemented. "Specialists prepared in parallel" has no scenario that needs it: nothing in the flagship is slow enough or independent enough to justify parallel preparation on a single-worker, 2-OCPU free-tier VM (`FREE_TIER_DEPLOYMENT.md:30`).
- Recommendation:
  - Delete the specialists and parallel-preparation language from the working hypothesis, or move it to a "not until measured" list. The anchored hypothesis says specialist work is "prepared in parallel"; the evidence supports that for research reads only, not for drawing.
  - Name two moving parts only: a typed figure-step tool and a client-side step player.
  - Keep "executor" as a word for a deterministic function, not a component with a revision log, until a second writer (learner drawing) exists.

C2. Major. "Single controlled executor with an ordered revision log" is machinery for a problem the flagship does not have yet.
- There is exactly one writer today (the tool call). A single-writer log solves concurrent writers. The research files themselves say optimistic revisions or region leases are only needed "if learner drawing or a second writer is introduced" (pedagogy implications bullet 9).
- Interrupt and replay can be met by simply discarding un-applied steps (the coordinator already does this) and re-rendering from the last accepted step list, which is just an array in the message or session metadata.
- Persisting an operation log is justified only by undo, multi-device or learner-edit merge. None is an owner requirement for the first slice.
- Recommendation: start with "accepted steps = an ordered list of typed figure steps, replayed deterministically". Add op-level revisions only when learner drawing is built.

C3. Nit. "Layout compiler" is not a neutral term. It means a new dependency (dagre or ELK or React Flow, all [X]) whose fit for a 3-4-1 network is [U]. A fixed three-column SVG template needs no layout library at all. Do not adopt a layout dependency for a topology that is fixed-shape.

---
D. DETERMINISTIC RENDERING AND THE "EXCALIDRAW IS ONLY A LANE" CLAIM

D1. Major. The claim that Excalidraw is only "a lane" is not carried through in the structure of the recommendation.
- Concept C is named as the recommendation and described as "Board log with lanes", with Excalidraw "a spike that must earn its place". But Stage 1 of the plan authorizes E1 (the Excalidraw build spike) first, as the first experiment, together with E2.
- Experiments should go in order of the biggest risk to the recommendation. The biggest risk to the recommendation is whether a typed figure-step approach teaches better (E5), and whether the model can produce valid steps (E2). The Excalidraw spike (E1) matters only if a sketch lane is wanted, which depends on the unproven sketch scenarios.
- Excalidraw also carries costs the brief lists but does not weigh:
  - accessibility: none for canvas content in 0.18.1 ([X]);
  - 46.8 MB unpacked ([X]);
  - Next 16 plus Turbopack unknown ([U]);
  - raw element security, since `updateScene` does not validate and skeleton passes embeddable, iframe and freedraw elements through unchecked (excalidraw evidence 2.2, 2.4);
  - fonts from a CDN by default;
  - master and 0.18.1 API divergence, with docs moving.
- For a learner-annotation lane, it is hard to justify these against a plain SVG overlay (a highlight ring, an arrow, a number badge) that the code owns, with DOM text for accessibility. "Circling an element and drawing an arrow" does not require a general canvas.
- Recommendation:
  - Reorder: E2 and E3 first (no install), then the static-figure comparison, then E1 only if a sketch scenario shows a need an SVG overlay cannot meet.
  - State the Excalidraw lane's admission test: "a learner-drawn freehand stroke must be needed for a teaching act that has measurable benefit". Until then, it is a candidate, not part of the recommended architecture.

D2. Major. Existing deterministic components beat model-generated canvas operations for all three scenarios, and the brief under-uses this.
- Backprop: a typed graph rendered as SVG by code, with KaTeX for the chain-rule lines and a Python (exec sandbox) check of the numbers. The model says "3-4-1 network, these weights, these input values"; code draws, numbers and verifies.
- Circle geometry: GeoGebra, already integrated (`Geogebra.tsx`, panel tab `geogebra`), or a short JSXGraph/SVG construction. Note the brief marks the GeoGebra non-commercial license [U]. That is a real constraint, but it is a reason to resolve the license, not to prefer free-hand canvas coordinates from gpt-4.1-mini.
- Photosynthesis: a Mermaid flowchart, or a fixed-template SVG with named slots (sun, CO2, H2O, glucose, O2). Both are deterministic.
- The pedagogy evidence supports this directly: the one diagram-accuracy study found 28-68% context inconsistency and 4-20% factual hallucination, and the cited mitigation is computed or structured visuals (A7, A8 rule 5). The study used other models, so the size of the problem for gpt-4.1-mini is [U], as the brief says.
- Recommendation: add a rule to the brief: "model output is content and intent, never coordinates, for any representation that has a deterministic renderer". Free-hand placement is allowed only in the sketch lane, and only for annotation relative to existing element ids.

D3. Nit. `cytoscape` is declared in `web/package.json:39` but, per repo_evidence section 3 (grep of `.ts/.tsx`) and `next.config.js:142-165`, it is not imported as a UI feature (an alias for a mermaid transitive fix). The excalidraw evidence file lists Cytoscape as "already present" as a candidate for concept maps. Do not count it as a ready component. (I confirmed only that it is declared; the no-import result is from repo_evidence.) The brief itself does not list Cytoscape in the reuse rule, so this is a risk only for downstream readers of the evidence file.

---
E. LABELLING AUDIT (V / X / P / U / H)

- Mostly well labelled.
- E1. Nit/Major (Major as a group). Several load-bearing statements have no label or the wrong one:
  - Section 4 opening: "The repository does not have a specialist-agent runtime... A new framework is not justified by anything found." The first sentence is [V] (confirmed absence); the second is a judgement and should be [P] or [H]. As written it passes as fact.
  - Overview point 4: "With a single small model... the model should say..., and deterministic code should place, route, name and check them." Unlabelled design claim; should be [P], and the implicit claim that gpt-4.1-mini cannot reliably place elements is [U].
  - Section 2 table, "Can the system tell when a drawing is word-for-word in sync with speech? No." Labelled [V]; fine. The row "Draw a step just before or as it is spoken" cites learning research and is labelled [U]. It is better labelled [H] (a product hypothesis to test), because the repo cannot even deliver it.
  - Section 3 row "Network and computation graphs ... Typed nodes and edges ... React Flow": labelled [X] and [U]. Fine, but the row's "Best owner today" column presents a library that is not in the repo as the "best owner today". "Today" is wrong for anything not [V].
  - Section 3, GeoGebra row: "GeoGebra is already loaded from a CDN" [V]; the license fit is [U]. Fine.
  - Section 8: "One cited study found context-inconsistency in 28 to 68 percent... depending on the model." The pedagogy file says 0.28 was the best-configuration rate and 0.68 the GPT-4o zero-shot rate. "Depending on the model" misdescribes it: it depends mainly on the prompting configuration. Also the study measured GPT-4o and o3 on Graphviz diagrams from texts, not drawn canvases. Mislabelled as [X] general support; it supports "unverified diagrams are risky", not the specific range for this product.
  - Section 7: "Persistence uses the existing per-user SQLite history database [V]". The SQLite store is verified, but using it for a board log is [P]; and the Explainer/Quiet features require SQLite and fail on PocketBase (`sessions.py:87-92`). The brief omits that a board inherits that restriction.
  - Section 13 stage claim "the work is not wasted if Excalidraw is dropped": unlabelled [H]. It is only true if the log and executor are needed at all (see C2).
  - Section 14 E1 "Needs authorization: Yes: installing a dependency (in a scratch project)". Fine. E3 and E4 are labelled "no model cost", but E4 needs a fake board step against a coordinator that exists only on an unreleased base. OK.
  - Section 6 text "the official Excalidraw MCP accepts raw element JSON up to 5 MB and checks little more [X]". The evidence file says that the official MCP validates only JSON-parse and the size cap; "checks little more" is a fair summary. No issue.
- No label conflict found between the brief and repo code except B1 and the Section-2 table (the "Where does the learner point? ... new target kind" row is correctly [P] and [V]).

---
F. OVERLOOKED CAPABILITIES AND BETTER COORDINATION IDEAS

F1. Major. The brief does not pick the cheapest existing transport and renderer path, though its evidence file lists it.
- repo_evidence 2.6 and the seams list show: path A (`submit_visualization` envelope, `VisualizationEnvelope`, 200 KB cap, schema retry) and path B (`tool_result.metadata`) both persist and replay today. `LessonLoopCapability` is an existing loop-extension seam (`owned_tools = ()` now) where one tool can be added.
- The brief mentions none of these by name in the architecture section, only that "the board needs its own read path".
- Recommendation: add an explicit "smallest slice" paragraph: one new loop-extension tool `lesson_figure_step`, typed output validated like `submit_visualization`, rendered inline by a client step player, with steps stored with the message. That slice exercises the flagship, the interrupt rule and the revision fence without a new target kind, log or lane.

F2. Nit. Better coordination idea: use the coordinator's existing `targetRevision` as the board revision. A board step is valid iff its `(unit id, revision, step index)` matches the current target. No new revision counter is needed. The brief proposes "one revision counter" as a new thing; there already is one on the target.

F3. Nit. Interruption semantics (finish the current step, never leave half-drawn objects) are easy with typed whole-step reveals and hard with element-by-element streaming. The brief should choose whole-step atomic reveal as the rule. This avoids needing the tldraw-style cancel/schedule primitives.

F4. Nit. Learner pointing could use a much simpler primitive first: click an element id in a rendered SVG figure, which becomes a normal question carrying `{unit id, step, element id}` through the existing exploration path (Little Aven), rather than a new coordinator target kind.

---
G. RISKS (COST, QUOTA, TOKEN, SECURITY, ACCESSIBILITY, RELEASE STATE)

G1. Major. Cost, Quota and Token Economics: the token budget is not estimated.
- The brief says "bounded calls, measured budgets" but gives no per-lesson estimate. A figure-step plan adds at least one extra chat-loop tool turn per concept, with up to a validator retry, on top of the existing narration completion (which already has a one-retry rewrite, `explainer.py:32-54`). The loop is capped at 8 rounds (`DEFAULT_MAX_ROUNDS = 8`, repo_evidence 2.1).
- Narration is a separate completion per target. Worst case per concept is therefore about: lesson generation + figure tool + one retry + narration + one narration retry. For a 6-8 step backprop lesson, that is several times today's per-concept cost on a single provider with funded quota (`FREE_TIER_DEPLOYMENT.md:52`: AI calls are not free).
- Multi-agent token overhead (the 15x figure from Anthropic) is cited as an argument against agents. The same arithmetic applies to "parallel specialist preparation" and should be stated as a hard budget.
- Mitigation requirement:
  - Hard per-lesson caps: figure tool calls per concept (suggest 1 plus 1 retry), steps per figure, elements per step, and a global cap on tool calls per lesson turn.
  - A written token estimate per lesson before any design is approved, from a 4-5 prompt measurement (the owner's standing preference).
  - A cheap no-draw fallback: if validation fails twice, the Explainer proceeds with text, and the board never blocks the lesson.

G2. Major. Security of agent-supplied elements.
- The brief addresses this correctly in outline (small vocabulary, never raw elements). The evidence file adds concrete holes: `updateScene` does not validate; skeleton passes `embeddable`, `iframe` and `freedraw` unchecked; `link` sanitization relies on `sanitize-url` and has a substring origin check; `validateEmbeddable: true` allows anything.
- The more important point for this repo: if the structured lane follows the existing visualizer HTML path, agent HTML runs in `sandbox="allow-scripts"` iframes (`VisualizationViewer.tsx:160,187,246`). The brief should say that the typed figure lane must not allow an `html` or free `svg` payload. An SVG string from the model is an XSS surface. Render SVG from typed fields only, escaping all text.
- There is no app-origin CSP (`next.config.js` has no `headers()`, `proxy.ts` sets none, per repo_evidence 5). A host-page canvas component has no network or font restriction, and the brief notes no mitigation for CDN font fetches or the third-party GeoGebra script.
- Mitigation requirement: the executor schema must be an allow-list; forbidden element classes (embeddable, iframe, image from model, link, freedraw, custom data) must be written into the brief as non-negotiable, not only left to the evidence file. Learner-drawn content that the Explainer "reads back" is a prompt-injection channel (text on the board entering the narration prompt). This is not mentioned at all in the brief.

G3. Major. Accessibility.
- The brief says every board step needs a text equivalent in the transcript. That is the right rule, but it is placed in the risk list rather than as a design requirement. With a typed figure step, the text equivalent can be generated deterministically from the same typed data. With a canvas lane it must be maintained in parallel, and any mismatch between the model's narration and the drawn state is invisible to screen-reader users.
- Also unaddressed: motion and reduced-motion preferences for step reveals, keyboard operability of the step controls, and colour use (cues must not rely on colour alone; the pedagogy rule 12 on "red force" colour mapping conflicts with this).
- Recommendation: make "text equivalent generated from typed data, tested" and "reveal respects reduced motion" acceptance criteria for any lane.

G4. Major. Route budget and release state.
- `/chat` is at 1020 of 1020 KB (`route_budgets.mjs:13-14` confirmed; the last recorded measurement is from `interactive_20261102_implementation.md:81`). Any static import into the chat route fails `perf:check`. The brief notes on-demand loading, which is correct.
- The brief does not say that the step player and the KaTeX-in-SVG path are themselves new client code that must also be lazy. Every new lane is a new budget line.
- The base is unreleased: I8 incomplete, Interactive is manual clip capture, release held (repo_evidence 1.1, `i8_results.md:3-6`). Stacking a surface on top before the base gate passes means any change to the coordinator contract will break the board work.
- Recommendation: gate board work on the base release decision, or explicitly decide to build on the held base and accept the rework risk.

G5. Nit. Client-authoritative coordination. The coordinator state lives in browser memory; reload "remains silent" (repo_evidence risk 10). A board with a revision log suggests server-side truth; the repo does not have it. If the board is client-replayed from stored steps, say so, and say that cross-device resume is a non-goal.

G6. Nit. Single-worker 2 OCPU VM: any server-side rendering (Manim, headless Excalidraw SVG export for snapshots) competes with the backend. The brief defers Manim; it should also say "no server-side canvas rendering".

---
H. PRIORITISED RECOMMENDATIONS FOR THE BRIEF

1. (B1) Correct the description of the Explainer. Name which existing component plans visuals, and what it receives.
2. (C1, C2, F1) Add a smallest-slice paragraph (one typed figure-step tool, one client step player, steps stored with the message, target revision as the fence) and move the operation log, executor and specialist roles to "not until a second writer exists".
3. (A1, A2) Fix the comparator and add stop criteria. Add a sketch-dependent scenario to test the Excalidraw lane's actual claim.
4. (D1) Reorder experiments: E2, E3, static-figure comparison first; E1 only if a sketch need survives. State an admission test for the Excalidraw lane.
5. (D2) Add the rule "model output is content, never coordinates, wherever a deterministic renderer exists".
6. (G1) Add a per-lesson token and call budget with caps and a no-draw fallback.
7. (G2, G3) Promote the allow-list, no-HTML/SVG-from-model, prompt-injection-from-board, and text-equivalent-from-typed-data rules to requirements.
8. (E1) Fix the labels listed above (section 4 conclusion, Overview point 4, "best owner today" for non-repo libraries, the 28-68% study characterisation).

FILES REFERENCED
- C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\concepts_brief_teaching_environment.md
- C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\repo_evidence.md
- C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\excalidraw_and_alternatives.md
- C:\Users\Govin\Desktop\deeptutor\DeepTutor\spec\egm\research\teaching-environment\pedagogy_and_patterns.md
- Code spot-checked: C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\features\chat\model\explanation.ts, explanation-types.ts, explanation-checkpoint.ts; C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\capabilities\lesson\explainer.py and loop.py; C:\Users\Govin\Desktop\deeptutor\DeepTutor\deeptutor\services\session\event_preview.py; C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\scripts\route_budgets.mjs; C:\Users\Govin\Desktop\deeptutor\DeepTutor\web\package.json.
