# Teaching Board: Coordinated Visual Teaching for the Explainer

* **Author:** Claude (Sonnet 5.5), from the owner's mission, the owner's five answers, three evidence files and six Goldfish reviews
* **Date:** 2026-11-05
* **Status:** Revised after Goldfish review. Brainstorm only. No implementation, dependency, provider or model change is authorized. Owner decisions are pending (see "Decisions for the owner").
* **Branch and baseline:** `teaching-environment`, cut from `explainer` at `d29ff1789` (`main` is the same commit). The `Excalidraw` and `openui` branches carry three extra Generative UI documentation commits that this work does not use.
* **Relationship to earlier work:** [`concepts_brief.md`](concepts_brief.md) (Conversational Explainer) is unchanged. The deferred Generative UI proposal is not reopened, and none of its 27 open findings is treated as resolved (the count comes from the owner's mission text and is not re-checked here **[U]**). The pre-review draft of this brief is kept unchanged as [concepts_brief_teaching_environment_v0_pre_review.md](concepts_brief_teaching_environment_v0_pre_review.md).
* **Evidence:** [repo_evidence.md](research/teaching-environment/repo_evidence.md), [excalidraw_and_alternatives.md](research/teaching-environment/excalidraw_and_alternatives.md), [pedagogy_and_patterns.md](research/teaching-environment/pedagogy_and_patterns.md). Review: [synthesis](goldfish_raw/teaching_environment_brainstorm_synthesis.md) and six raw reports in `goldfish_raw/teaching_environment/`. Findings are cited as S01 to S26.

**Labels.** **[V]** verified in this repository's code. **[X]** external project or document (from the saved evidence files; URLs were not re-opened by reviewers). **[P]** proposed, does not exist. **[U]** unverified technical assumption. **[H]** product hypothesis needing learner validation.

## Overview

The owner wants DeepTutor to teach the way a good teacher uses a whiteboard: speak, draw, write equations, point at things, take interruptions, and go deeper on request, as one continuous lesson.

**What the review changed.** The first draft recommended a shared board with an operation log, a single-writer executor and an Excalidraw lane. All six reviewers found that this is larger than the flagship lesson needs, and that its premise ("the Explainer plans and owns the sequence") does not match the code. This revision keeps the owner's goal and ends in a ladder: build the smallest thing that can show a visual helps, and add the shared board only when a named requirement forces it.

**Recommendation in one paragraph.** Treat the work as three separable claims and test them in order. (1) A typed, code-drawn figure attached to a lesson unit helps learners more than text alone. (2) Revealing that figure step by step, in step with the narration, helps more than showing it all at once. (3) A shared board that the learner and the tutor both draw on helps more than a tutor-only figure. Claims 1 and 2 need no new canvas library, no operation log and no new agent. Claim 3 is the only one that justifies Excalidraw, a log and an executor, and it has the weakest evidence. The recommended direction is to build toward claim 3 only if claims 1 and 2 pass.

**Next decision for the owner:** choose the first rung (see "Decisions for the owner"). The brief recommends no-install, no-model-cost checks first.

## Glossary

* **Explainer** (as the code has it): three separate pieces. The lesson-generation loop writes lesson text and units; a narration completion rewrites unit text into a speech script; a browser-side coordinator sequences, cancels and fences stale work **[V]** (S01).
* **Little Aven:** the side panel for questions on a selected passage or concept.
* **Quiet / Interactive:** the two audio-first learning modes. Interactive is manual clip capture, not hands-free **[V]**.
* **`lu1` unit:** a lesson unit with id `{ordinal}-{hash of text}[:8]`, computed from stored message text **[V]**.
* **Supersede:** a new learner action cancels older teaching and drops its late results.
* **Lane:** one renderer of board content (for example SVG graph lane, sketch lane).
* **Rung:** one step of the build ladder in this brief.
* **I8:** the Explainer's evaluation phase, reported incomplete **[V]**.

## The owner's framing (kept in the brief so a cold reader can judge scope)

Session model, as the owner wrote it: the learner asks; the Explainer sets the objective and starts teaching; specialists prepare visuals and writing in parallel; outputs are coordinated and shown step by step; the learner can interrupt at any time; the Explainer knows what is explained and what is being built; agents extend, correct or reorganize existing representations; the learner can ask for more depth without limit; the whole experience stays coherent and grounded.

Owner decisions (2026-11-04): extend the same Explainer and coordinator; workspace location decided later; flagship scenario is backpropagation, with circle geometry and photosynthesis as smaller checks; Azure gpt-4.1-mini only; accepted artifacts and revisions follow the session and proposals are ephemeral; bounded calls and measured budgets on the free tier; branch from `explainer`; this brief is a new file.

## Analysis

### 1. What the repository actually has (verified)

* **Coordinator:** a pure state machine in the browser that sequences concepts and fences stale work with tokens (`web/features/chat/model/explanation.ts:21,34-40,175,319`). It does no I/O. **[V]**
* **Narration:** one tool-less completion (`max_tokens=1800`) that sees only `language, delivery_role, maximum_characters, question, target` text (`deeptutor/capabilities/lesson/explainer.py:1,24-30,39`). It cannot see a board or call tools. **[V]** (S01)
* **Requests and checkpoint:** `ExplanationRequest` is references-only (`turn_request.py:148-166`), with target kinds `home_unit | exploration_answer`. The stored checkpoint is stricter: `kind: Literal["home_unit"]`, `extra="forbid"`, 64 KB cap (`learning_experience.py:24,38,49,119`), and a failed validation silently returns `None` (`learning_mode.py:72-76`). Adding a board target touches the request model, the coordinator union, render validation, and many `home_unit` branches. **[V]** (S11)
* **Typed visual machinery already exists:** `SubmitVisualizationTool` validates a typed payload, returns failures for the model to retry, then commits an envelope (`deeptutor/visualizers/tool.py:22,61-140`, 200,000-character cap in `protocol.py:19`). Renderers: svg, mermaid, mindmap, chartjs, html, geogebra, manim **[V]**. It renders only when the message capability is `visualize` (`ChatMessageList.tsx:831-834`, evidence file only). Lesson messages and Little Aven render markdown only, so inline per-unit figures, step reveal and a per-unit store do not exist. (S05)
* **Sync grain:** playback reports whole-clip start, end, error and stop (`web/lib/speech-playback.ts:6-11`). One unit is one clip, and narration is a single blob capped at 3000 characters (`preparation.py:98-103`). No word or sentence timing exists. (S10)
* **Persistence:** per-user SQLite history. Reload returns bounded event previews (200 events, 128 KB) and protects only `ask_user` and `mastery_question` (`event_preview.py:14-15,36`). Ad hoc migrations, no version table. Explainer and Quiet fail on PocketBase (`sessions.py:87-92`, evidence file only). There is no per-session artifact or revision store. (S12)
* **Concurrency:** one capability per turn; parallel tool calls inside one chat-loop round (`runtime/agentic/tool_dispatch.py:331`, evidence file only); a derived narration turn already runs beside the conversation turn. The `subagent` capability consults the user's local Claude Code or Codex CLI. It is not a worker runtime. **[V]**
* **Base state:** `conversational_explainer_i8_results.md:3-6` says I8 is incomplete and release is held. The code defaults all seven `lesson_experience` flags to True, including quiet and interactive (`runtime_settings.py:41-52`), while a docstring says "all off". The base is code-enabled and not release-qualified. Docs and code disagree. (S18)
* **Frontend:** Next 16.2.3, React 19.2.3. `/chat` has a 1,020 KB budget (`route_budgets.mjs:13-14`). The doc-reported usage is 1,020 KB, `i8_results` says 1,003, and the script counts only chunks in route server HTML per the evidence file, so lazy chunks may not count **[U]** (S21). Excalidraw is not installed and not mentioned anywhere in the repo.
* **Libraries present:** `mermaid`, `chart.js`, `rehype-katex` (with `katex` imported but not directly declared), GeoGebra loaded from a CDN (non-commercial license, an existing exposure **[U]**), `react-syntax-highlighter`. `cytoscape` is declared and aliased in `next.config.js` for a Mermaid fix but has no imports per the evidence file, so it is not a usable asset (S22).

### 2. Corrections to the first draft

| First draft said | Review found |
| --- | --- |
| "The Explainer also acts as planner" | There is no single Explainer. Planning must live in the lesson-generation loop (a tool like `submit_visualization`), because narration is tool-less. Narration learns what is on screen from text at generation time, not from a wider request. (S01) |
| "Board executor on the server, validates stale intent" | Fence tokens exist only in the browser. A server executor cannot see them; a client executor makes two tabs two writers. The proposal now splits it: the server validates schema and stores an immutable plan; the client applies reveals under the coordinator's fence. (S02) |
| "Persist an operation log with one revision counter" | A second revision authority beside `targetRevision`, unit revision and checkpoint CAS. For one writer, board state is a pure function of (stored plan, step index). (S06) |
| "Seven roles" | At most one is a model call. Layout, verification and execution are code; research is existing tools; the coordinator is a browser reducer. (S07) |
| "Four places" for target kinds | Four code locations plus a stricter checkpoint. (S11) |
| "Persistence uses SQLite [V]" | The store is [V]. Using it for a board is [P]. PocketBase is unsupported. (S12) |
| "Diagram error study: 28 to 68 percent" | Those numbers are context inconsistency across prompting pipelines on 150 Graphviz diagrams from GPT-4o and o3 (zero-shot 0.68 and 0.60; 0.28 for the best pipeline). It does not cover gpt-4.1-mini or drawn boards **[X, U]**. (S20) |
| "Step-level sync with narration segments" | Sync grain is one board step per unit clip, fired at clip start. Narration segments do not exist. (S10) |
| "Work is not wasted if Excalidraw is dropped" | True only for the deterministic lane [H]. (S06) |

### 3. Rule: who draws what

**Model output is content and intent, never coordinates, wherever a deterministic renderer exists.** Free placement is allowed only in a sketch lane, and only relative to existing element ids. **[P]** (S09)

| Scenario | Best owner | Status |
| --- | --- | --- |
| Backpropagation graph | Typed nodes and edges drawn as SVG by a fixed layered template (x = layer, y = node). Numbers computed by code, never by the model. | Template needs no layout library [U] |
| Equations | KaTeX through existing markdown | [V] `rehype-katex`; `katex` transitive |
| Circle geometry | SVG or JSXGraph; existing GeoGebra has a license exposure | [U] |
| Photosynthesis process | Mermaid (`securityLevel: "strict"`, `Mermaid.tsx:55`) or a fixed-template SVG | [V] Mermaid present |
| Highlight / circle / arrow on a figure | Overlay on stable element ids in the same SVG | [P] |
| Free sketch, learner drawing | Excalidraw is a candidate; also a plain SVG or canvas layer | [U]; weakest evidence |
| Charts | Chart.js | [V] |
| Code | Existing highlighter; exec sandbox only for fixed, reviewed code | [V], see risks |

Excalidraw facts that matter **[X]** (0.18.1, MIT, React 17/18/19 peers): no native math, no auto layout, no step-by-step reveal, no program-driven laser pointer, no screen-reader support for canvas content; `updateScene` does not validate; the skeleton helper is beta, regenerates ids by default and passes `embeddable`, `iframe` and `freedraw` through unchecked; `master` is ahead of the release; 46.8 MB unpacked; an open issue reports `window is not defined` on Next 15.5 with Turbopack; fonts load from a CDN unless self-hosted; conflict handling is last-writer-wins per element. Whether `customData` survives copy and skeleton conversion is not verified **[U]**.

### 4. Does it improve teaching? What the evidence says

* No published study was found of a live tutor that draws in sync with speech and measures learning gain; the closest work measures only synchronization **[X]**.
* Drawing with a visible hand helped learners in one study; drawing with no visible hand was no better than pre-drawn diagrams **[X, unverified effect sizes]**. A programmatic reveal resembles the second condition. This is the main reason a stepped reveal must be tested against the same figure shown at once (S03).
* Guided learner drawing shows modest gains; unguided drawing can hurt **[X, secondary source]**. Models read hand sketches poorly **[X, secondary]**.
* Design rules such as one new idea per step, signaling the referenced element, and caps on elements per step come from multimedia-learning principles. They are inferences, not tested here **[H]**. A starting cap of three to four new elements per step, to be tuned **[H]**.
* The Khanmigo trial reports small yearly gains and low engagement as the bottleneck **[X]**, so learners may rarely interrupt. Interruption is one measured item, not the premise.

### 5. The ladder (replaces the first draft's Concept C)

| Rung | What exists | Needs | Tests claim |
| --- | --- | --- | --- |
| 0 | Existing Explainer: text, KaTeX, Mermaid | Nothing new | Baseline |
| 1 | One static typed figure per unit, drawn by code, attached to the unit | Planning tool in the lesson loop; stored plan in message metadata; inline renderer | Claim 1 |
| 2 | Same figure revealed one step per unit clip; highlight overlay by element id; text equivalent for each step | A step pointer driven by the coordinator; "Continue" gate gives pacing | Claim 2 |
| 3 | Learner can click or draw; the tutor reads back a typed summary (which element was circled) | Board log, executor, revision rules, sketch lane (maybe Excalidraw), a board target | Claim 3 |

Each rung stores a per-unit **typed figure plan** keyed to `(sessionId, messageId, contentRevision, unitId)`. A revision mismatch makes the plan read-only. Unit ids are content hashes, so regeneration or an `lu1` bump orphans board data; ids are never remapped (S13). Board state at rungs 1 and 2 is a pure function of (plan, step index). Interrupt leaves the index; replay is free; a stale plan is dropped by comparing unit revision. Stored records carry `schema_version`, `vocab_version`, prompt version and model binding, and reload never calls the model (S12).

**Where the visual plan is generated is not decided.** Options: a tool in the `lesson` loop extension (favored by four reviewers); narration emitting cue markers (weakest, narration is tool-less); a derived execution turn like narration, which gives its own turn id, lease and usage record but adds a turn type. **Where the plan is stored is not decided:** message metadata beside units (needs a check that `metadata_json` is not preview-truncated **[U]**), a lesson-unit markdown fence (unverified issues: splitter handling, narration reading JSON aloud), or a separate read path. These are listed as open decisions.

**Pointing and interruption.** A learner clicking an element prefills an ordinary Little Aven / selection-tutor question carrying `{unit id, step, element id or label}` through the existing `exploration_answer` path. A typed board target is deferred until that text path is shown to be insufficient. The checkpoint never carries board fields; a failed validation there would silently drop mode and position (S11).

### 6. Agents and roles

Reduced to what the evidence supports (S07):

* **One model-driven step:** the lesson loop emits the typed figure plan (and, as today, the lesson text).
* **Code:** validator, layout template, numeric verifier, step player, text-equivalent generator.
* **Existing tools:** web search, paper search, RAG.
* **Parallel specialist work:** moved to "not until measured". Measure sequential latency first. The cited multi-agent research system used about 15 times the tokens of a chat, and published guidance warns about parallel writers on shared output **[X]**. The mastery, grading and progression rule is enforced by a restricted tool set for the figure step (the `visualize` capability already restricts to `submit_visualization`) **[P]**.

### 7. Grounding and verification

* Numbers on a figure are computed by code from parameters the model supplies, never written by the model. The backpropagation verifier is a hand-written function, not model-written code run through `exec` (the sandbox allows subprocesses and relies on a deny-list **[V]**, S23).
* A figure element that states a fact carries a source record id from the existing research tools **[P]**. An unverified element is flagged or hidden.
* Judgment checks (is this a good analogy for this learner) stay with the lesson loop and the owner's review process.

### 8. Cross-cutting requirements the first draft under-covered

* **Security (S16):** allow-listed vocabulary; forbidden list (embeddable, iframe, model-supplied image, link, freedraw, raw `customData`, raw HTML or free SVG strings); text labels with length and charset caps; board and web text treated as data, not instructions; validate on write and on read, pinned by `vocab_version`; caps on steps, elements and text length. The existing viewer runs agent HTML in `allow-scripts` iframes and the app has no origin CSP **[V]**.
* **Accessibility (S17):** every step has a text equivalent generated from the same typed data and carried by narration; reduced-motion respected; keyboard-operable step controls; no meaning by color alone; audio-only learners are in scope; the base's screen-reader and device qualification is not done **[V]**; i18n en/zh parity applies; CJK labels need page fonts **[U]**.
* **Cost (S15):** a hard budget per lesson (for example one figure tool call plus one retry per unit, bounded steps and elements, a global tool-call cap), measured from four or five prompts before any claim; no-draw fallback so the figure never blocks the lesson; no server-side canvas rendering or Manim on the free tier (single VM, two OCPU, one worker, 12 GB RAM **[V]** per the deployment doc).
* **Observability (S14, one reviewer, repo-grounded):** counters for plans proposed, accepted and rejected by reason (`stale_intent`, `schema_invalid`, `cap_exceeded`, `unresolved_ref`, `unverified`); tokens per unit tagged by `source`; correlation ids on every record; a kill switch; today narration failures emit only `str(exc)` with no logger call.
* **Release and rollback (S18):** a board flag, default off, dependent on the explainer and generation flags; flag off leaves transcripts and narration unchanged; freeze the board contract only after the Explainer's `lu1` and checkpoint contracts are released, or accept the rework risk in writing.
* **Interruption and placement (S19):** a before, during and after walk-through of a clarification (what the board shows, whether a clarification may draw, how it returns to the right step) must be written before any design phase. The board adds visual state to an interruption experience that already exists. Location (route, panel or responsive layout) stays open.

### 9. Concepts compared

| | A. Narrated Excalidraw board | B. Typed panel only | C. Board log with lanes (first draft) | D. Per-unit typed figure plan, laddered (recommended start) |
| --- | --- | --- | --- | --- |
| Fits backprop and math | Weak | Yes | Yes | Yes |
| Learner can draw | Yes | No | Yes | Only at rung 3 |
| New dependency | Excalidraw | Small or none | Small now, Excalidraw if lane adopted | None through rung 2 |
| New persistence | Scene snapshots | Little | Log and revisions | Plan in message metadata [U] |
| Interruption | Rebuild scene | Re-render | Log plus revision | Step index plus unit revision |
| Reuses existing visualizer pipeline | No | Partly | No | Yes (validate, retry, envelope) |
| Main risk | Model reasons about space; no math | Not a shared space | Builds for a writer problem not yet present | Rung 3 value unproven |

Concept B's surface resembles the deferred Generative UI idea; this brief makes no claim about that proposal's findings. Concept D differs in being driven by lesson-unit steps and carrying a step pointer.

## Goals vs. Non-Goals

* **In-Scope Goals:** Choose the first rung. Define who plans the figure, where the plan is stored and which side applies steps. Define baseline and kill criteria. Define the security, accessibility and cost rules for any figure content. Identify the first experiments.
* **Out-of-Scope Non-Goals:** Code. Installing Excalidraw or any dependency. Changing provider or model. A general agent framework. Parallel specialist agents before latency is measured. Image search and image generation as prerequisites. Hands-free voice control of the board. Treating generated diagrams as automatically correct. Cross-device resume of an in-progress step. Reopening Generative UI findings.

## Alternatives Weighed

* **New visual tutor replacing the Explainer:** rejected; two teaching authorities would diverge.
* **Narrated Excalidraw board (A):** not the base; no math or layout; spike only if a named sketch need survives.
* **Typed panel only (B):** kept as the floor of the ladder (rungs 1 and 2 are close to it), not as the destination.
* **Board log with lanes (C):** deferred to rung 3; it builds for a second writer the flagship lacks. Retained as the design for learner drawing if rung 3 is authorized.
* **tldraw:** not preferred; production license key and a non-OSI license; its agent starter kit is a vocabulary reference only **[X]**.
* **React Flow, JSXGraph, dagre/elkjs, Mafs:** candidates only if the fixed layered template proves too limited **[U]**.
* **Official or community Excalidraw MCP servers:** rejected as a direct interface; they accept raw elements with little validation. Vocabulary references only **[X]**.
* **Multiple autonomous agents writing to one canvas:** rejected pending evidence.
* **Persisting every intermediate drawing:** rejected; only accepted plans are stored.
* **Word-level sync:** rejected for now; no word timing exists **[V]**.
* **Operation log in event metadata:** rejected; preview truncation would lose it on reload, and a new event type would touch `extra="forbid"` models **[V]**.

## Experiments (revised order; no-install and no-model-cost first)

Standing cost rule: live model tests use at most four or five prompts.

| # | Question | Method | Authorization needed |
| --- | --- | --- | --- |
| E0 | Does a static, code-drawn figure beat the existing Explainer on one transfer item? | Small paired check. Arms: (a) text with KaTeX/Mermaid; (b) plus static figure; (c) same figure revealed stepwise with no log or canvas; (d) full board (only if rung 3 is ever reached). Pre-registered stop: no gain of (c) over (b) on a transfer item and an interrupt-then-resume task means ship (b) and stop. A negative-control topic tests "often choose not to draw". Treat E0 as feasibility and usability, not proof of benefit, given the sample. | Protocol and participants |
| E3 | Can code compute and verify the backpropagation numbers and reject a deliberately wrong label? | Fixture test, no model cost | Code approval |
| E2 | Can gpt-4.1-mini emit a valid typed figure plan for backpropagation and one geometry lesson, with the template drawing it? Add a lower rung: fixed template and code-computed values, with the model choosing only steps and wording. If the lower rung passes while free planning fails, ship the lower rung. | Four or five prompts; validity rate, factual match to a hand-made reference, retry count, tokens | Small live model run |
| E4 | Does a step pointer fit the coordinator without breaking supersession and the stale-drop rule? | Fixture-stack test, no model cost, using `home_unit` plus step index | Code approval |
| E5 | Does a stable-id highlight and a text cue give "pointing" without a canvas? | Fixture plus a check of reveal timing against clip start | Code approval |
| E1 | Does Excalidraw 0.18.1 run in a Next 16 + Turbopack page, load on demand, keep `customData`, and what is the real production size and first-open latency? | Throwaway project outside the repo | **Only after** a named sketch or learner-drawing need survives. Install approval needed. |

Pass criteria still to be set by the owner: zero tolerance for any figure number that disagrees with code; a ceiling on invalid-plan rate; a ceiling on added latency per unit; one board-dependent interruption question (for example "why is this gradient negative?").

## Key Decisions & Staging for Next Steps

**Decided by the owner (2026-11-04):** see "The owner's framing".

**Open decisions (not resolved by the review):**

1. Which rung to authorize first (recommended: build the experiments for rungs 0 to 2; do not start rung 3).
2. Where the figure plan is generated: lesson-loop tool, or a derived turn.
3. Where it is stored: message metadata, or another read path.
4. Whether the board is a panel, a route or an expanded Little Aven mode.
5. Whether to wait for the Explainer's release decision before any contract work, or accept rework risk.
6. Whether the sketch lane is worth a spike at all, given that circling and arrows are an overlay on code-drawn SVG.

**Staging:**

1. Owner answers the decisions above.
2. If rung 0 to 2 work is chosen, write a design with `/egm-draft`; the draft must include the interruption walk-through, the security and accessibility requirements, the cost budget, the telemetry and the baseline arms.
3. Run E3, E4, E5 and E2, then E0.
4. Only if a named learner-drawing need survives, run E1.
5. Re-review the design with fresh Goldfish reviewers before any implementation.
