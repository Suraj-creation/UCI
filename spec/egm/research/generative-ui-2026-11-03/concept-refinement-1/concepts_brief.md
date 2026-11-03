# Generative UI for controlled learning: first task

* **Author:** Codex, continuing the six-persona EGM brainstorm
* **Date:** 2026-11-03 (Asia/Calcutta)
* **Status:** Proposed refinement; explicit owner alignment pending. No finding is resolved, no design is approved, and implementation is not authorized.
* **Provenance:** Active successor to the unchanged [review-1 brief](../goldfish-review-1/concepts_brief.md), [27-finding synthesis](../goldfish-review-1/synthesis.md) and six raw reports. This refinement has not itself received a new Goldfish review.
* **Code baseline:** `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`; research checkpoint `3a377073f` on `openui`.

## Overview

The open problem is whether a small local interaction helps a learner understand a specific relationship better than DeepTutor's existing text, table and disclosure. A new rendering framework does not answer that question.

The proposed representative task is **explaining why a recursive function that decreases its input still does not stop without an explicit stopping condition**. The repository already contains this focused question as owner-labeled routing case D09 and uses recursion throughout its lesson/exploration fixtures. That establishes product-context fit, not prevalence, current owner priority or a learning improvement. The owner must select or replace this task.

Compare the given function with a matched function containing a zero guard. Both treatments use the same accepted explanation, code, three aligned inspection rows, domain and qualifications. The candidate native control focuses one row, such as “At zero,” while keeping both cases visible. The existing table may already be sufficient. The recommendation is to retain that baseline unless the added operation demonstrates useful inspection or understanding value.

The long-term purpose remains a learning conversation that makes relationships easier to inspect while keeping learner control clear. The existing agent may propose an approved representation; DeepTutor owns validation, source identity, permitted interactions, conversation history and learning authority. Local focus grants no assessment, progression or execution permission.

## Analysis

### Product responsibilities

Adaptive explanation chooses how to express the current question or teaching objective, including choosing ordinary text. Interactive understanding lets the learner inspect accepted material through bounded local operations. Learning orchestration remains with the existing question, lesson and explanation owners. These are responsibilities within the current runtime, not new services or conversation stores.

The [task analysis](learning-task-analysis.md) compares three candidate difficulties, records actual source selectors, states the ten task requirements, supplies identical paper content and defines a future rubric. No learner history was inspected. Tests and scripted fixtures establish intended contexts, not observed comprehension or a passed browser journey.

### Proposed task and intended outcome

The candidate learner can read a function call, condition, return and integer decrement. They ask why the original `count(n)` proceeds below zero. The shared worked example contrasts the given function with one that returns at zero, starting at `n = 3` over a declared non-negative integer domain. The key inspection is what happens at zero in each case. No arbitrary program is executed or analyzed by the component.

Afterward, the learner should explain the missing stopping condition and why the matched case stops for the stated domain. A later transfer item can distinguish a base case from actually making progress toward it. Missing prerequisites call for an ordinary explanation. These outcomes are hypotheses for evaluation, not inferred learner states.

The repository's existing selected-passage Example path already offers an explanation and preserves the parent reading context. D09 is labeled an ordinary focused question: no new lesson or automatic Continue follows from asking it. The worked comparison is additional illustrative teaching content only when explicitly requested. It must be present in the accepted companion answer before the component claims to re-express it; it is not silently attributed to the original selected passage.

### Why interaction might help, and why it may not

Aligned focus could help a learner coordinate the same inspection point in both cases without hiding the surrounding evidence. Its value is specifically local inspection, not an extra example, hint, model explanation or grading result. Filtering away the other case would undermine the task, so both remain available and paired.

The strongest counterargument is that three rows already make the contrast easy to inspect. Native Markdown tables and disclosure exist now. A focus control may add navigation, duplicate content and a permanent compatibility obligation without helping understanding. Existing comparison research motivates examining contrasts; it does not establish an advantage for this control over an aligned static table. Source details and limits are in the [evidence analysis](learning-task-analysis.md).

No evidence here establishes which learner difficulty matters most. This task is recommended as the smallest source-supported representative, not selected on the owner's behalf. If the owner identifies a different real lesson/question, reassess the representation rather than forcing it into a comparison.

### Proposed first support boundary

Every row below is a proposal for owner alignment, not a change to current flags or behavior.

| Surface / context | Proposed generated-comparison scope | Existing behavior retained |
| --- | --- | --- |
| Little Aven text conversation from a verified, finished Home passage/answer; SQLite; eligible ordinary text context | First candidate: one immutable comparison with two subjects and three task-specific rows; explicit comparison request and local focus/reset | Existing authenticated turn/submission/source owners; unrestricted typed question; return to original reading position |
| Parent Home answer/lesson | Source and return context; no new comparison renderer or presentation-tool eligibility in Home in this slice | Whole raw text, genuine units/receipts, existing Stop and explicit Continue |
| Quiet, Interactive or other audio-led contexts, including a child opened from one | Generated comparison excluded from this first slice | Existing policy, mode authorization, autoplay, interruption, checkpoint and silent-restoration behavior; no new speech/microphone authority |
| PocketBase or another store without the required verified source/read-projection contracts | No new grounded-comparison production until separately qualified | Existing supported native-format answers; no invented integer IDs, lesson units or universal store promise |
| Research/visualization result branches, Partners, background work, external transcripts, Task Board, CLI and SDK | No new interactive format in the first slice | Complete ordinary-format content where the existing route is supported; no assumed React renderer or generic action support |

Current Quiet/Interactive availability is capability/store-gated and is separate from acoustic qualification. Neither the prior “Interactive false” note nor previous Explainer approval determines support for this new feature. Generation eligibility must be independent of historical read access: disabling new generation must not erase readable saved answers or change existing audio-mode authorization.

One context-mounted tool, one backend-owned semantic schema and a small renderer binding are sufficient candidates. Existing contract generation gives a direction of ownership; it is not already a complete catalog generator. The branch name `openui` is not a framework selection. No OpenUI, A2UI or CopilotKit dependency is installed or chosen.

### Placement, information and identity

Use a supplemental comparison beside or after one intact authoritative answer. It is a support view, not a new narration or progression target. Arbitrary text–component–text interleaving and a principal visual teaching mode are deferred because they would require additional span/receipt and attention design.

Do not require an interactive partial component for this task. Ordinary text may stream through the existing runtime; the proposed comparison mounts only after its generating turn and complete companion answer are settled and persisted. Its first accepted revision is immutable. Draft composition, mutable patches, extra accepted formats and automatic layout changes are outside this slice.

Keep the original verified source session/message/revision, genuine unit identity when present, accepted block/turn identity and new answer identity separate. A row ID is not a lesson unit. No placeholder final message IDs, synthetic `lu1` mapping or claimed source entitlement may be minted by model or browser metadata.

The accepted component must contain no substantive claim absent from its complete ordinary saved answer. If extra worked material is needed, the learner explicitly requests that explanation through the existing path first. Distinguish a quoted source statement from an illustrative example or teaching synthesis; preserve qualifications and the relation between each differing cell and its supporting material. Reference resolution and exact source lineage do not prove semantic entailment or correct alignment.

Use one default presentation and a usable equivalent alternative. Both cases, row labels and essential caveats remain accessible; focus alone does not hide them. Do not show three simultaneous copies of the content. Complete predecessor-readable text and avoiding visual duplication are both requirements: their exact materialization/display contract remains a draft issue, not a solved property of the existing renderer.

### Local focus and explicit questions

Focus and Reset are deterministic local view changes. They create no model call, grade, mastery event or durable filter history. A focused-row question is included in the proposed task because “Why does this happen here?” needs explicit context; it is not assumed to work automatically.

On explicit Send, retain the learner's typed question and show a bounded context description with accepted block/revision and relevant row/subject IDs and labels. The server must resolve that context against the stored part and authenticated originating conversation/source, including current branch/access and stale revision checks. Attach it through the existing new-question path. The exact typed submission fields and admission wiring are formal-design work; there is no current generic row-target API to claim as implemented.

An obsolete card cannot submit into the newly selected thread or resume an old waiter. An invalid/stale context leaves the typed question available with a clear recovery action rather than silently retargeting it. The existing `ask_user`/assessment contract remains the owner of any actual learning response. Command acceptance is not grading success.

### Publication, resource and history requirements

Before any publication, constrain raw argument handling, invocation projection, final data and error responses. Final result validation alone misses the existing earlier public invocation path. Reuse server-owned `ToolEventProjection` and public-result controls, strict allowlisting, source/eligibility validation, extra-field rejection and bounded diagnostics. No arbitrary code, HTML, callbacks, tool names, external assets, hidden marking answers or private metadata belong in props.

No component previews in the first slice reduces work but does not remove resource obligations. Bound raw generation, attempted presentation calls/repairs, parallel reservations, public/durable bytes, client work and history reads. Stop invalid retries and keep useful ordinary text. Exact numeric limits belong in a later approved design; the earlier 16 KiB/three-part/48 KiB proposals and 100 ms/18-of-20 targets are historical unmeasured proposals, not adopted release thresholds. A presentation tool can add a model round even without a separate classifier.

The canonical journal and ordinary messages remain authoritative. Add a bounded deterministic accepted-part read projection outside trace disclosure; preserve the legacy message-embedded path. Expected versus supplied/unavailable/rejected parts must be diagnosable. SQLite and PocketBase currently select events differently, so the initial SQLite choice is explicit and does not claim parity.

Prefer bounded current/visible-part hydration with older interactivity loaded on explicit request, while ordinary saved text remains readable. Do not add an unbounded per-message query or eagerly hydrate every old payload. Exact read windows, batching, limits/indexes and client reduction fixtures remain design work; no whole-chat rewrite is required by this concept.

Choose complete ordinary-text readability for supported predecessor readers; historical interactivity may retire. The initial acceptance promise therefore requires every substantive cell, code qualification and explanation to remain in existing-format saved content, independent of a retired renderer. A retained deterministic fallback, if needed, derives from accepted data rather than becoming a separately generated answer or second conversation history. Do not append it after lesson spans settle without an explicit source/revision plan.

Use reader-first deployment followed by gated production. Account for old tabs, mixed versions, in-flight turns and downgrade after new histories exist. Disabling production leaves historical readers/text intact. Unknown versions, revoked access, unavailable sources, cancellation and supersession need distinct recovery. No late result may take focus, activate an action, start audio, change branches or become a new source by mounting. Rollback does not delete journal data or rewrite historical lesson text.

### Operational and educational evidence

Use existing diagnostics to distinguish deliberate text, ineligibility, rejection, accepted/durable/projected/rendered content, unavailable fallback and stale/cancelled outcomes. Record bounded objective policy/catalog/version and identity facts; model rationale is unverified diagnostic data, not chain-of-thought or pedagogical proof. Browser observations never establish mastery. Diagnostic retention/access and future learner-evaluation records need an owner decision before collection.

The [future rubric](learning-task-analysis.md) separates correctness/source meaning, relationship identification, task/comprehension performance, cognitive overhead, accessibility, narrow-screen paired reading, history/recovery, latency/usage and maintenance burden. Match content, prompts, prior knowledge and assistance. Check order/carryover and agree meaningful differences before any experiment. Fixed-content presentation checks and model choice-quality checks are separate.

Do not infer learning from exposure, click counts, completion of speech or preference. A correct durable renderer is engineering evidence only. No model, browser, audio, learner or performance experiment was run here. The existing supplementary strategy/addendum and this refinement are not new Goldfish-reviewed conclusions.

### Capability and stopping rules

Text and existing primitives remain level 0 and the default when they suffice. This task proposes a single approved level-1 component. Level-2 composition remains deferred until an actual task or measured maintenance burden exceeds fixed components. Level-3 sandboxed/generated UI needs a separate specialized purpose, threat model, resource/access/lifecycle rules and approval. More presentation freedom never increases action authority.

Stop expansion if the baseline answers the selected difficulty adequately or if focus adds avoidable cognitive/maintenance cost. Reconsider native ownership before adding nesting, expressions, generic bindings, multiple formats or a general action dispatcher. A later framework comparison must use the same task/catalog and include prompt generation, validation, durability, source and support costs; none of those duties disappears through adoption.

## Goals vs. Non-Goals

* **In-Scope Goals:** propose a concrete source-supported task; compare it fairly against existing native content; narrow support and teaching scope; retain explicit source/question/lesson ownership; record all 27 findings and remaining design obligations; preserve prior evidence; obtain owner alignment before the next EGM stage.
* **Out-of-Scope Non-Goals:** implement UI, install dependencies, add a renderer, change flags/runtime behavior, run app/model/browser/audio/learner experiments, infer mastery, introduce generic actions or another history store, qualify every store/surface, publish an RFC or begin `/egm-draft`.

The owner separately authorized the Git merge, branch and local documentation commits. That authorization does not approve this product concept or its implementation. Publishing the research branch remains a separate pending permission after automatic review rejected that push.

## Alternatives Weighed

| Alternative | Proposed disposition | Strongest counterargument / reconsideration condition |
| --- | --- | --- |
| Existing explanation, Markdown table and native disclosure | Preferred available treatment until added value is demonstrated | A real learner has trouble coordinating the aligned cases and useful focus materially helps |
| One approved native comparison | Conditional future experiment for the proposed task; one immutable part, local focus, explicit follow-up context | The tiny table may already suffice; stop if controls do not earn their cost |
| Formula/derivation first | Defer; existing Derive action and numbered explanation already serve a real route | Reconsider if the owner supplies a specific dependency/transform difficulty those tools cannot make clear |
| Simple definition distinction | Use text as a negative control | Additional UI has no established information advantage |
| OpenUI Lang | Reconsider for actual composition or measured catalog/prompt maintenance need | It already offers useful mechanisms; native ownership must not rebuild a language accidentally |
| CopilotKit tool-rendering patterns | Reuse ideas through the existing runtime, with no provider/store migration now | Deliberate interoperability/lifecycle requirements may later justify an adapter |
| A2UI or a hybrid renderer | Defer until a concrete client/portability task justifies versioned surface/composition cost | Do not permanently reject portability, but avoid speculative dual-format recovery |
| Advanced/sandboxed UI or MCP Apps | Outside first task; separate future qualification | Only a specialized need that controlled parts cannot serve justifies the larger authority/isolation work |

These are proposed dispositions, not owner-approved framework decisions or permanent rejections.

## Key Decisions & Staging for Next Steps

The [finding ledger](finding-dispositions.md) retains 27/27 original IDs and severities. Proposed concept decisions are not implemented fixes. Requirements accepted for carrying into design have not been owner-approved or tested. Audio-led behavior and richer composition are reasoned deferrals, not resolved findings.

Proposed alignment package:

- Use the recursion-termination question as the representative task, while leaving educational priority open to the owner.
- Keep the static baseline first-class; admit that interaction may not be preferable.
- If a later bounded comparison is warranted, use a supplemental support view in eligible Little Aven text/SQLite contexts; retain Home as the intact source/return surface.
- Include explicit focused-row question capture; exclude code execution, component drafts, audio-led UI, arbitrary interleaving, assessment/progression authority and domain mutations.
- Require complete predecessor-readable ordinary text, bounded history and explicit renderer retirement/rollback support.
- Carry publication, semantic evidence, resource, diagnostics, accessibility and supportability requirements into a future formal design with explicit unresolved mechanics.

The owner still needs to choose or replace the learning task, agree what useful benefit would justify the control, align on the narrowed surface/mode/store boundary and historical readability promise, and set resource/diagnostic/evaluation policy before later qualification. Source evidence cannot decide those preferences automatically.

**Owner question:** Which concrete learner difficulty should anchor the first comparison, given the proposed recursion-termination case and the limits of the evidence above?

Stop for explicit owner alignment. Only afterward should the installed EGM workflow present its separate handoff choices. A general instruction to continue is not authorization to draft, implement, publish an RFC or run experiments.
