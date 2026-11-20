# Learning strategy and controlled expressiveness

Date: 2026-11-03 (Asia/Calcutta). Status: supplementary Elephant research for the expanded mission. This document is not part of the frozen material submitted to the six Goldfish reviewers, is not a formal design, and carries no implementation approval. It supplies explicit proposals to consider alongside their independent findings.

## Product purpose and three distinct responsibilities

The long-term ambition is a learning interface that makes the structure of knowledge easier to inspect while keeping the experience simple. A successful first component must help answer a real question better than the existing text or table. Visual variety alone is not the product outcome.

| Layer | Responsibility | Evidence it can use | What it cannot establish |
| --- | --- | --- | --- |
| Adaptive explanation | Choose a useful explanation strategy and an approved representation for the present question. | Explicit learner request, active concept, authorized sources, current lesson context, and relevant accepted history. | An explanation strategy does not establish mastery, authorization, or the learner's unobserved mental state. |
| Interactive understanding | Let the learner inspect and manipulate a bounded representation: expand an example, focus on a comparison, or examine a parameter. | Current accepted component data and local view state. | Local interaction does not change assessment or lesson state. It does not require another model call unless interpretation or new evidence is needed. |
| Learning orchestration | Govern changes to question, source, teaching target, assessment, and lesson progression through their existing owners. | Explicit new intent, accepted answers/results, verified sources, current capability and coordinator state. | Opening a view, clicking, elapsed time, or completed speech is not proof of understanding or permission to advance. |

These are logical responsibilities, not a proposal for three new services, agents, or stores. The current runtime and capabilities remain the execution path. Representation selection is a decision inside that path, and orchestration remains with the current lesson/question/explanation mechanisms.

## Research evidence and its limits

[Mayer and Moreno (2003)](https://carpentries.github.io/instructor-training/files/papers/mayer-reduce-cognitive-load-2003.pdf) analyze limited processing capacity in multimedia instruction. Their work distinguishes relevant processing from unnecessary material and discusses segmentation, signaling, and integration of verbal and pictorial information. This supports investigating focused, coordinated explanations. It does not prove that more pictures, more interactivity, or any particular DeepTutor component improves learning. Full text can remain accessible without displaying a long duplicate transcript beside every animated element.

The [IES practice guide](https://ies.ed.gov/ncee/WWC/Docs/PracticeGuide/20072004.pdf) recommends connecting graphics and verbal descriptions, integrating concrete and abstract representations, alternating worked examples with problem solving, and using retrieval opportunities. Its recommendations have stated evidence levels and apply to instructional practices rather than a particular UI framework. For DeepTutor, these suggest candidate explanation patterns and evaluation questions, not automatic rules that every answer must contain a visual or quiz.

[Roediger and Karpicke's study](https://profiles.wustl.edu/en/publications/test-enhanced-learning-taking-memory-tests-improves-long-term-ret/) compares study and recall conditions with prose passages, including delayed tests. It supports distinguishing retrieval from repeated exposure. It does not establish that expanding a card, answering an arbitrary multiple-choice prompt, or clicking through steps demonstrates retained comprehension.

[W3C's complex-image guidance](https://www.w3.org/WAI/tutorials/images/complex/) calls for meaningful alternatives that convey the essential information in charts and diagrams, including relationships and trends where relevant. A short decorative caption is inadequate when the visual carries the explanation. This is an accessibility requirement and design resource, not a claim about comparative learning effectiveness.

All subsequent policy and layout rules below are DeepTutor hypotheses informed by this research and current source constraints. No live learner experiment is authorized or reported.

## Graduated capability model

All levels retain the same authority ceiling. Greater rendering freedom does not grant more tool access, learning authority, or permission to mutate state.

| Level | Allowed presentation and interaction | Validation and limits | Persistence / recovery | Escalation and fallback |
| --- | --- | --- | --- | --- |
| 0. Text and existing primitives | Native text/Markdown, existing questions, lesson units, progress and approved artifact links. Current question and progression owners remain authoritative. | Existing content policies, safe links, current source/identity rules. | Existing message history, current question receipts and text fallback; diagnose existing limitations separately. | Default for simple questions, unsupported clients, uncertain data, and any failed richer view. Text-only is a valid chosen answer. |
| 1. Individual approved component | One comparison, later a bounded chart or other approved view. Local inspection is deterministic; new explanations are explicit conversation intents. | Exact component/schema version, strictly bounded data, approved sources and local events. No generated code, callback names, CSS, tool names, or external asset URLs. | Canonical accepted event plus deterministic message read projection; preserve companion text and legitimate source bindings. Incomplete output is visibly provisional and inert. | Start here only when the component clarifies the relationship. If it does not add value over a text/table baseline, use level 0. |
| 2. Approved composition | A bounded arrangement of approved parts with host-owned layout, such as an explanation and a supporting comparison/diagram. Components retain their individual action restrictions. | Known containers and relationships; finite depth/count/data budgets; reject cycles, unknown children and unapproved actions. OpenUI or A2UI is a candidate adapter, not the policy owner. | Same canonical history. Specify format/library versions, ordering, data state and reconstruction before adoption. Do not create another conversation store. | Require recurring use cases that individual parts cannot express clearly, plus a measured benefit against the simpler baseline. Fall back to separate native parts or text on unsupported versions/errors. |
| 3. Restricted advanced surface | A specifically approved simulator or external application in an isolated viewer, with an explicit entry/exit and separately declared capabilities. | Separate threat model: network/resource/CSP policy, validated bridge messages, host-function allowlist, resource limits, provenance, and accessibility alternatives. | Saved authorized specification/resource reference with explicit expiration, state/replay policy and text alternative. Mount/replay never authorizes a side effect. | Requires its own owner decision and qualification. It is deferred and unavailable by default, and never necessary for the comparison slice. |

Resource numbers in the original proposal are starting hypotheses. Limits are safety ceilings, not recommended educational density. For the first comparison, two subjects and a few useful dimensions are a better candidate than automatically filling the maximum twenty rows; this is a proposed design choice to evaluate, not a research-derived optimum.

## Inspectable representation-selection policy

Use a deterministic admission boundary around the model's semantic choice:

1. Resolve the current authenticated surface, capability, source, lesson context, and supported catalog. Do not let client or model metadata grant eligibility.
2. Keep text available. Check whether the question expresses a relationship that a representation could make easier to inspect and whether interaction changes what the learner can discover.
3. Let the existing agent propose a representation from that eligible catalog, using the current context. Do not add a separate classifier model for the first slice.
4. Record a bounded proposed purpose and decision category with the turn, such as contrast, quantitative change, sequence, procedure, or text-sufficient. A model's rationale is diagnostic data, not proof of suitability.
5. The server validates the component, data, sources, limits, allowed interactions and version. Invalid or ineligible output falls back safely. Semantic accuracy requires separate domain/model evaluation; schema checks cannot prove it.
6. Keep a learner path to ask for simpler text, more detail, another example, or a new question. These are explicit intents through existing submission/source-preparation owners. Do not silently infer that a different format is a better lesson target.

The decision record can live in the existing event/trace model with a bounded representation of the result. It is not a new learner profile, automatic ability score, or second event stream. The formal design must decide exact fields and redaction, especially where sources or assessment data are private.

| Learning need | Candidate form | When simpler is preferable | Useful controlled interaction |
| --- | --- | --- | --- |
| A simple fact | Concise text | Default case; a UI shell adds no information. | None required. |
| A distinction between related concepts | Aligned comparison | One short difference or only one meaningful dimension. | Focus one subject or disclose an optional example; essential caveats remain visible. |
| Quantities or change | Chart with units, provenance and text/table alternative | Too little trustworthy data, inconsistent scales, or an exact value lookup. | Toggle a known series or inspect an accepted point locally. |
| Sequence or causality | Timeline or causal diagram | A short ordered list suffices, or causality is not supported by the evidence. | Select a known stage for a native detail view; do not invent causal links. |
| Relationships among concepts | Bounded concept map | The relationships are uncertain, numerous, or hard to label clearly. | Approved node navigation with exact source context; no unbounded graph expansion. |
| Procedure or derivation | Worked steps and current lesson units | A direct answer or short explanation is clearer. | Reveal an explanatory step without granting lesson progression or hiding required reasoning. |
| An abstract idea | Concrete example followed by formal statement | The learner already requested a precise definition or proof. | Compare example/counterexample; model reasoning only when a new explanation is requested. |
| A suspected misconception | Focused explanation and an appropriate existing question | Evidence of the misconception is weak. Ask a focused clarification instead. | Submit through the existing question owner; no hidden grading data in props. |
| A dense source passage | Annotated passage with traceable references | The source is unavailable, outdated, or cannot be linked to the current selection. | Open authorized source details, preserving document revision and return path. |
| Skill practice | Existing question/exercise mechanism | The learner wants an explanation rather than practice. | Answer, skip, and feedback through the established capability. |
| A bounded conceptual system | Host-owned deterministic model, much later an approved simulator | Parameter changes add little insight or model correctness is unqualified. | Change a bounded parameter locally; a request for interpretation is explicit. |
| Topic review | Compact summary with optional expansion | A short answer already conveys the needed structure. | Disclose supporting examples without turning every reply into a dashboard. |

These mappings are test cases, not a universal teaching law. Low confidence, missing evidence, accessibility needs, or unsupported clients should push toward a simpler representation rather than an elaborate invented view.

## Presentation and learner control

Present the main explanatory point first, then the useful supporting view, with optional details and provenance close to what they support. The number of visible components should follow the task rather than fill a layout. A larger diagram belongs in the existing viewer with a clear return path; it should not crowd the conversation or open itself because background work completed.

Preserve native theme/type/spacing, keyboard controls, clear names, reduced motion, zoom, and text alternatives. Loading must distinguish an inert preview from an accepted component; a recovered parser tree is not a verified answer. Preserve focus and the learner's reading position as streamed content arrives. Avoid announcing every streamed token to assistive technology.

“Complete text” means the answer and the essential information remain understandable through an accessible textual route. It does not require showing two long competing copies at once. A chart's data table and explanation should be available through a clearly labeled control while the main point and caveats remain visible. Check that collapsed essential information and duplicated screen-reader content do not defeat that goal.

A format change is a new explicit learning intent when it requires generation or interpretation. Local view state changes alone should produce neither a model request nor a persistent progress record. Obsolete results remain readable under their original identity; they do not reclaim attention, restart narration, or become the current source by mounting.

## Seven interaction categories

| Category | Authority and validation | Persistence / replay |
| --- | --- | --- |
| Local inspection | Native component handles approved bounded view operations. No backend permission or model call is created. | Disposable by default; replay restores display without executing anything. |
| Conversation continuation | Existing Home/Little Aven source preparation and submission owners resolve the learner's explicit question and current scope. | Preserve new accepted intent/turn and its source relationship in existing history. Old cards cannot submit into the currently selected thread by accident. |
| Learning response | Existing active question/waiter and assessment contract. Validate exact question identity and current authority. | Save accepted answer/outcome, not local draft as a grade. A server ACK is not assessment success. |
| Navigation | Host resolves an approved destination/resource and rechecks access. No model-supplied callback or arbitrary URL execution. | Saved reference may become unavailable; replay does not navigate. |
| Lesson progression | Existing explicit Continue mechanism only. A comparison step button is local disclosure, not implicit advancement. | Existing authoritative progression records; no inference from exposure/clicks/speech. |
| Application mutation | Existing domain API and separately approved action contract with exact target/revision and idempotency. Excluded from first slice. | Persist actual outcome. Restoration never repeats the write or silently targets a new revision. |
| External action | Existing authoritative tool/grant/approval boundary. Excluded from first slice and not granted by higher presentation levels. | Preserve proposal/approval/execution distinction; replay remains inert. |

## What would justify additional expressiveness

Keep the native comparison as a hypothesis. First identify a real task where interaction helps the learner discover a relationship that an ordinary table does not make equally clear. Evaluate the same question and information in a static table and an interactive comparison. Use correctness, preserved caveats, main-point identification, transfer/explanation performance, accessible task completion, local-interaction cost, and interruption/return behavior. A prettier result or higher click count is insufficient.

Composition becomes worth testing when recurring explanations need coordinated views or local bindings that separate parts cannot express clearly. Before selecting OpenUI, compare a bounded native composition with the same approved catalog and an enforced OpenUI subset. Measure additional prompt/output cost, generation latency, rejected/repaired outputs, bundle/runtime burden, and reproducible history. Current research does not decide that comparison in advance.

Formal design, prototype evaluation and learner studies remain separate future authorizations. This supplementary research narrows the decisions to make; it does not report any of those future gates as passed.
