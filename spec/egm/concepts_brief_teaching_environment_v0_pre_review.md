# Agent-Orchestrated Teaching Environment

* **Author:** Claude (Sonnet 5.5), from the owner's mission, the owner's five answers, and three evidence files
* **Date:** 2026-11-04
* **Status:** Draft before Goldfish review. Brainstorm only. No implementation, dependency, provider or model change is authorized.
* **Branch and baseline:** `teaching-environment`, cut from `explainer` at `d29ff1789` (`main` is the same commit). The earlier `Excalidraw` and `openui` branches carry three extra Generative UI documentation commits that this work does not use.
* **Relationship to earlier work:** The existing [`concepts_brief.md`](concepts_brief.md) (Conversational Explainer) is unchanged. The deferred Generative UI proposal is not reopened and none of its 27 open findings is treated as resolved. This brief is a separate candidate direction with its own scope and its own future authorization.
* **Evidence files** (all in `spec/egm/research/teaching-environment/`): [repo_evidence.md](research/teaching-environment/repo_evidence.md), [excalidraw_and_alternatives.md](research/teaching-environment/excalidraw_and_alternatives.md), [pedagogy_and_patterns.md](research/teaching-environment/pedagogy_and_patterns.md).

**Claim labels used below.** **[V]** verified in this repository's code. **[X]** supported by an external project or document. **[P]** proposed DeepTutor functionality (does not exist). **[U]** unverified technical assumption. **[H]** product hypothesis that needs learner validation.

## Overview

The owner wants DeepTutor to teach the way a good teacher does at a whiteboard: talking, drawing, writing equations, pointing at things, answering interruptions, and going deeper on request. The learner should experience one continuous lesson, not a set of tools.

The working position of this brief:

1. **One teacher.** The existing Explainer stays the only owner of what is taught, in what order, and at what pace. Nothing new may decide the lesson. Specialist work (drawing, math, research, checking) produces material for the Explainer to use; it does not make teaching decisions.
2. **One shared board, one writer.** Many things can prepare material at the same time. Only one executor changes the board, in order, after checking each proposed change. This is the answer to "how do several agents contribute without overwriting each other": they do not write; they propose.
3. **Excalidraw is a candidate for one kind of work, not the foundation.** The evidence suggests it fits free-form sketching and annotation. It has no native math, no built-in step-by-step reveal and no automatic layout. The flagship backpropagation lesson is mostly a graph plus equations, which other tools in this repo or cheap additions handle better. This is a challenge to the framing in the owner's mission, and the Goldfish reviewers are asked to test it.
4. **Code does the geometry, the model does the meaning.** With a single small model (Azure gpt-4.1-mini), the model should say "three input nodes, four hidden nodes, one output, these connections" and deterministic code should place, route, name and check them.

## Analysis

### 1. Product vision

DeepTutor becomes a place where a difficult idea is built in front of the learner, in step with the explanation, and where every drawn element can be questioned. The measure of success is understanding, not the amount of visual content produced. The system should often choose not to draw. **[H]**

### 2. Core learner experience and interaction model

The owner's ten-step session model is accepted as the target. The parts that need design decisions, with the evidence that bears on them:

| Question | Working answer | Basis |
| --- | --- | --- |
| How do narration and drawing line up? | Draw a step just before or as it is spoken, reveal in small steps (one idea per step), and let the Explainer point at the element it is talking about. | Design rules from learning research on signaling and contiguity (labelled INFERENCE in the pedagogy file; effect sizes there are secondary-source and unverified) **[U]** |
| Can the system tell when a drawing is word-for-word in sync with speech? | No. Playback progress today is whole-clip start and end only. Word or sentence timing does not exist. Sync therefore means "step-level": a board step is tied to a concept or narration segment, not to a spoken word. | **[V]** `repo_evidence.md` (TTS progress) |
| What happens on interruption? | The existing coordinator already supersedes old teaching, drops stale results and retains the learner's input. A board step in flight must follow the same rule: the executor rejects any operation whose lesson intent is no longer current. | **[V]** coordinator state machine at `web/features/chat/model/explanation.ts:175`; **[P]** board follows it |
| Where does the learner point? | Clicking or selecting a board element becomes a new kind of explanation target. | **[P]** target kinds are closed in four places today (coordinator, checkpoint, `ExplanationRequest`, render validation) **[V]** |
| What stops overload? | A rule that only one new visual idea is introduced per explained concept, with a hard cap on elements per step. | **[H]** needs a learner test |

The flagship scenario (backpropagation on a small network) is a good test because it needs several linked representations. The honest comparison is against the existing Explainer on the same topic, not against a plain chat answer. The owner's two smaller scenarios (circle geometry, photosynthesis process) are retained as simpler checks of spatial construction.

### 3. Capability map of representations

The question for each is: which existing or candidate component should own it, and does a board need to be involved?

| Representation | Best owner today | Excalidraw needed? | Basis |
| --- | --- | --- | --- |
| Equations, derivations | KaTeX in markdown | No. Excalidraw has no LaTeX (open issue since 2022); equations would have to be images. | **[V]** KaTeX in `web/package.json`; **[X]** excalidraw issue #5265 |
| Flowcharts, process diagrams | Mermaid (already lazy-loaded) or a layout engine | Only through a Mermaid converter, which handles flowcharts only. | **[V]** `Mermaid.tsx`; **[X]** official converter limits |
| Network and computation graphs | Typed nodes and edges, laid out by a deterministic layout library, drawn as SVG or with React Flow | No. Excalidraw has no auto layout. | **[X]** React Flow (MIT); **[U]** fit for the flagship lesson |
| Charts, plots | Chart.js (already present); function plots via a small plotting library | No | **[V]** Chart.js present |
| Geometry constructions | GeoGebra is already loaded from a CDN; its license is non-commercial only, which needs checking. JSXGraph (MIT or LGPL) is an alternative. | Possible for static figures | **[V]** GeoGebra component; **[X]** license text; **[U]** license fit for this deployment |
| Free-form sketch, circling, arrows, learner drawing | Excalidraw (candidate) | Yes: this is where it is strongest | **[X]** |
| Code with highlighting | Existing syntax highlighter; execution through the existing exec sandbox | No | **[V]** |
| Images with provenance | Existing media tool for generation; no image-search tool was found | Excalidraw can display images | **[V]** `media_gen_tool.py`; **[X]** image support; image search **[U]** |
| Research evidence | Existing `web_search`, `paper_search_tool`, `rag_tool` | No | **[V]** |
| Animated explanations | Existing Manim path (`math_animator`), deferred on the free tier | No | **[V]** `FREE_TIER_DEPLOYMENT.md` |

### 4. Agent ecosystem and coordination

The repository does not have a specialist-agent runtime. What exists **[V]**: one capability runs per turn; the `subagent` capability consults the user's local Claude Code or Codex CLI (it is not an internal worker); several tool calls can run at once inside one chat-loop round; and a derived narration turn already runs next to the conversation turn and is journaled. A new framework is not justified by anything found.

Proposed roles, collapsed to what the evidence supports:

| Role | Proposal |
| --- | --- |
| Explainer | The existing one. Also acts as planner: its output says which representation, if any, a concept needs. **[P]** |
| Board executor | Deterministic code, not an agent. Single writer: validates, orders, applies, records revisions. **[P]** |
| Layout compiler | Deterministic code that turns typed content into positions. **[P]** |
| Content specialists | Not separate agents at first. Bounded tool calls with typed outputs: board plan, equations, research lookup. **[P]** |
| Verifier | Mostly code: for the backpropagation example, compute the forward and backward values in Python and compare them with the labels. One model check may support it. **[P]** |
| Research | Existing tools. **[V]** |
| Coordinator / state agent | The existing explanation coordinator, extended with a board target. **[V]** plus **[P]** |

Rule for concurrency: preparation may run in parallel (research, drafting a plan, computing numbers). Application to the board is serialized through the executor. Excalidraw's own conflict rule is last-writer-wins per element, which is not a safe basis for several agents writing at once **[X]**.

### 5. The Explainer and the specialists

The Explainer decides what to teach and when to ask for a visual. A specialist call returns a proposal tied to a concept identity (the existing lesson units, `lu1` **[V]**). The Explainer sees the accepted result and narrates it. A proposal that is rejected or late is dropped; it never silently changes the lesson. Specialists cannot change mastery, grading or progression, which stay in DeepTutor's own state.

### 6. Excalidraw assessment

What the sources establish **[X]** (all from primary pages read on 2026-11-04; details in the evidence file):

* Package `@excalidraw/excalidraw` 0.18.1, MIT, React 17/18/19 peer range. The `master` branch is ahead of the release; any design should target 0.18.1 behind an adapter.
* The documented Next.js approach is a client-only dynamic import. Compatibility with Next 16 and Turbopack is not shown; an open issue reports a `window is not defined` failure on Next 15.5 with Turbopack **[U]**.
* Size: 46.8 MB unpacked. No compressed figure was found. The `/chat` route is already at 1020 of 1020 KB budget **[V]**, so anything added must be loaded on demand.
* `updateScene` replaces the element array without validating it. A skeleton helper exists but is marked beta and regenerates ids by default. It passes embeddable, iframe and freedraw elements through unchecked.
* No native math, no step-by-step reveal, no program-controlled laser pointer, no screen-reader support for canvas content in 0.18.1.
* Whether `customData` (the place to hold concept and source ids) survives copy, paste and skeleton conversion has not been verified **[U]**. The safe design keeps our own side table keyed by element id.
* Fonts load from a CDN unless self-hosted. Security notes: link handling is only partly sanitized, embeddable validation can allow any URL, and there are no size limits.

Operation interface implication: expose a small DeepTutor vocabulary (add shape, add text, connect, group, move, restyle, remove, focus, highlight, reveal step) with deterministic ids; compile it to Excalidraw; never accept raw elements from the model. The official Excalidraw MCP accepts raw element JSON up to 5 MB and checks little more **[X]**; the community `mcp_excalidraw` has 26 tools and no authentication on its API **[X]**. Both are useful as vocabulary references, not as dependencies.

### 7. Workspace and artifact model

Three options were weighed (see Alternatives). The working preference is a **board document owned by DeepTutor**: an ordered log of accepted operations tied to a session, concept identities and source references, with the visual state rebuilt from the log. Nothing like this exists today: there is no per-session artifact or revision store, and the only revisioned object is a 64 KB checkpoint **[V]**. Persistence uses the existing per-user SQLite history database **[V]**; tool metadata is already persisted in message events, but reload returns bounded previews (200 events, 128 KB) and only `ask_user` and `mastery_question` are protected from truncation **[V]**. A board therefore needs its own read path rather than riding on event previews **[P]**.

Each accepted operation should carry: concept id, teaching step, author (explainer, executor, learner), source references, and a revision number. A drawing element then points back to the explanation and the evidence behind it. **[P]**

### 8. Grounding and verification

* Sources: the existing research tools produce a source record (URL or document id, retrieval time, what was claimed). Elements that state a factual claim carry the record id. **[P]**
* Diagram accuracy is a real risk. One cited study found context-inconsistency in 28 to 68 percent of generated diagrams and factual hallucination in 4 to 20 percent, depending on the model **[X]** (arXiv 2601.20476, read by the research agent). That study does not use gpt-4.1-mini, so the size of the problem for this deployment is unknown **[U]**.
* Verification that code can do: arithmetic, element references that resolve, labels that match the source plan, geometry constraints. Verification that needs judgment (is this the right analogy for the learner) stays with the Explainer.
* An unverified element is shown as such, or not shown. **[P]**

### 9. Candidate architectures

1. **A. Narrated Excalidraw board.** Excalidraw is the single visual surface. Operations compile to elements.
2. **B. Typed representation panel.** No shared canvas. Each representation (graph, equation, chart, figure) is a typed component rendered by deterministic code beside the narration. This is close to the deferred Generative UI idea in surface, though it differs in being driven by the Explainer's teaching steps; this brief makes no claim about the earlier proposal's findings.
3. **C. Board log with lanes.** DeepTutor owns an operation log (the board document). Renderers are interchangeable lanes: a deterministic graph and equation lane for structured content, and an Excalidraw lane for free sketch and learner annotation.

### 10. Risks and open questions

* **The base is not released.** `i8_results.md` reports the Explainer's evaluation as incomplete, and Interactive mode is manual clip capture, not hands-free **[V]**. A canvas built on it inherits that state.
* **Model capability.** Whether gpt-4.1-mini can produce valid typed board plans for the flagship lesson is untested **[U]**.
* **Next 16 + Turbopack + Excalidraw** compatibility **[U]**.
* **Route budget.** `/chat` is at its limit **[V]**.
* **Accessibility.** Excalidraw canvas content has no screen-reader support in 0.18.1 **[X]**; every board step needs a text equivalent in the transcript.
* **Learning benefit is unproven.** The research agent found no published study of a live tutor that draws in sync with speech and measures learning gain. The closest work measures only synchronization **[X]**. Effect sizes for multimedia principles came from secondary sources and are unverified **[U]**.
* **Open decisions:** the target kind and ids for a board element; how a learner's drawing is read back by the Explainer; whether the board is a route, a panel or a layout of the existing page; GeoGebra license fit.

### 11. Simplifications

* No new agent framework and no new conversation owner.
* Specialists are tool calls with typed output, not autonomous agents.
* Verification is code first.
* One writer, one log, one revision counter.
* Reuse Mermaid, Chart.js, KaTeX, GeoGebra and the exec sandbox before adding any library.
* Defer image search, image generation, Manim and voice-driven board control.

### 12. Competing concepts compared

| | A. Narrated Excalidraw | B. Typed panel | C. Board log with lanes |
| --- | --- | --- | --- |
| Fits free sketch and annotation | Yes | No | Yes (via lane) |
| Fits the flagship graph and equations | Weak (no math, no layout) | Yes | Yes |
| Learner can draw on it | Yes | No | Yes (via lane) |
| New dependency | Excalidraw (large) | Small (layout library) | Small now; Excalidraw only if the lane is adopted |
| New persistence | Scene snapshots | Little | Operation log and revisions |
| Interrupt and revision support | Rebuild from scene | Re-render a component | Log plus revision numbers |
| Main risk | Model must reason about space; no math | Not a "whiteboard"; limited learner interaction | More design work up front |

### 13. Recommendation

Concept C, built in stages, with the Excalidraw lane treated as a spike that must earn its place.

* The log, the executor and the deterministic graph-and-equation lane carry the flagship lesson. They are also what any later canvas will need, so the work is not wasted if Excalidraw is dropped.
* Excalidraw is evaluated for the sketch and annotation lane: circling an element, drawing an arrow, learner drawing, and the geometry and photosynthesis scenarios.
* Do not attach any new agent roles until an experiment shows that a single Explainer plus tool calls cannot do the work.

This is a recommendation to test, not a conclusion. If experiment E2 shows the model cannot produce valid typed plans, the board idea needs a different content source before anything else.

### 14. Experiments (smallest tests of the largest assumptions)

Cost rule from the owner's standing preference: live model tests use at most four or five prompts.

| # | Question | Method | Needs authorization |
| --- | --- | --- | --- |
| E1 | Does Excalidraw 0.18.1 run in a Next 16 + Turbopack page, load on demand, keep `customData` through our conversion, and what is the real production size? | Throwaway project outside this repo; measure, then delete. | Yes: installing a dependency (in a scratch project) |
| E2 | Can gpt-4.1-mini emit a valid typed board plan (nodes, edges, equations, concept ids) for the backpropagation lesson and one geometry lesson, with a deterministic layout compiler producing usable output? | Four or five prompts; score validity and factual match against a hand-built reference. | Yes: a small live model run |
| E3 | Can code verify the backpropagation numbers and catch a deliberately wrong label? | Fixture test, no model cost. | No (read-only design; code needs approval later) |
| E4 | Does a board target fit the coordinator without breaking supersession? | Fixture-stack test with a fake board step; no model cost. | Yes, once code is authorized |
| E5 | Does the board improve understanding over the existing Explainer? | Small paired comparison with a short comprehension check and an interruption task. | Yes: needs participants and protocol |

## Goals vs. Non-Goals

* **In-Scope Goals:** Decide which architecture to prototype. Define the board's single-writer rule, operation vocabulary approach and revision model. Choose which representation each scenario uses. Define evaluation against the existing Explainer. Identify the first experiment.
* **Out-of-Scope Non-Goals:** Writing code. Installing Excalidraw or any dependency. Changing provider or model. Replacing the Explainer or its brief. A general agent framework. Reopening Generative UI findings. Image search and image generation as prerequisites. Hands-free voice control of the board. Treating generated diagrams as automatically correct.

## Alternatives Weighed

* **Replace the Explainer with a new visual tutor.** Rejected: two teaching authorities would drift apart on terms, identities and history.
* **Excalidraw as the only surface (Concept A).** Not chosen as the base: no native math, no layout, and gpt-4.1-mini would be asked to reason about coordinates. Kept as a lane to test.
* **Typed panel only (Concept B).** Not chosen as the base: simplest, but weak for learner drawing and annotation, and it gives no continuous shared space.
* **tldraw as the canvas.** Not preferred: its license needs a key for production use and is not OSI-approved; its typed agent starter kit is useful as a design reference only **[X]**.
* **React Flow, JSXGraph, dagre or elkjs with SVG, Mafs.** Kept as candidates for the structured lane. React Flow is the likely graph surface; none is adopted.
* **Official or community Excalidraw MCP servers as the agent interface.** Rejected for direct use: they accept raw elements and have little validation; they serve as vocabulary references.
* **Multiple autonomous specialist agents writing to the canvas.** Rejected pending evidence: the repository has no runtime for them, published guidance reviewed warns that parallel writers on shared output are risky **[X]**, and the token cost is high (the cited multi-agent research system used about 15 times the tokens of a chat) **[X]**.
* **Persisting every intermediate drawing.** Rejected: only accepted operations are recorded. Proposals are ephemeral.
* **Word-level synchronization of drawing with speech.** Rejected for now: no word timing exists **[V]**.

## Key Decisions & Staging for Next Steps

Decisions already made by the owner (2026-11-04):

1. Extend the same Explainer and coordinator; no second owner of explanation.
2. Location decided later: Home `/chat` stays the entry point, Little Aven keeps its role, a dedicated workspace is likely.
3. Flagship scenario is backpropagation, with geometry and photosynthesis as smaller checks.
4. Azure gpt-4.1-mini only; no new provider or model.
5. Persistence: accepted artifacts and revisions follow the session; proposals are ephemeral.
6. Resource policy: bounded calls, measured budgets, lazy loading, free-tier objective kept.
7. Branch `teaching-environment` from `explainer`; this brief is a new file.

Stages:

1. Run the Goldfish review of this brief (six reviewers). Update this file with the synthesis.
2. Decide which experiments to authorize (E1 and E2 first).
3. If E1 and E2 pass, write a design with `/egm-draft` that covers the board log, executor, one lane, and the board target in the coordinator.
4. If either fails, change the plan before any other work.

**Next decision for the owner:** authorize E1 (Excalidraw build spike in a scratch project) and E2 (typed board plan test, four or five prompts), or choose another starting experiment.
