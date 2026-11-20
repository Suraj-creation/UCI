# Generative UI for controlled learning: first task

* **Author:** Codex, continuing the six-persona EGM brainstorm
* **Date:** 2026-11-03 (Asia/Calcutta)
* **Status:** Overview & Goals, Q1–Q3 Technical Plan and Alternatives Considered approved without revision as documentation; Alternatives remains an unselected comparison. The [latest approval record](../../../generative-ui-technical/alternatives-owner-approval.md) accepts the shared-gap conclusion and expressly stops work. Q1/Q2 remain conditional; Q3 remains insufficiently established; Q4–Q7 and all 27 findings remain Open and mandatory. The original seven requirements remain binding. No mechanism, framework, recommendation, implementation plan or subsequent stage is authorized.
* **Provenance:** Active successor to the unchanged [review-1 brief](../goldfish-review-1/concepts_brief.md), [27-finding synthesis](../goldfish-review-1/synthesis.md) and six raw reports. This refinement has not itself received a new Goldfish review.
* **Code baseline:** `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`; preceding research checkpoint `7addfd359` on `openui`. The [task validation](../recursion-validation-1/recommendation.md) and [owner decision brief](../owner-decision-1/decision-brief.md) remain historical inputs. The [paper walkthrough](../architecture-walkthrough-1/paper-walkthrough.md) and [source/gap map](../architecture-walkthrough-1/evidence-and-decisions.md) trace current ownership without claiming a working integration or new Goldfish review. The [owner alignment and conditional handoff](../owner-alignment-1/decision-and-handoff.md) records the subsequent decision without rewriting those artifacts. Earlier verification records describe their original snapshots.

## Overview

The current investigation traces how one controlled, illustrative comparison could fit the existing learning conversation. It examines architectural ownership and gaps, not educational benefit. Markdown remains the product default; the separate learning-value question is unverified and outside this paper exercise.

The owner-selected starting hypothesis is: **“Why doesn't a recursive function stop when its input reaches zero, even though the input decreases with every call?”** D09 establishes a targeted routing context, not an observed learner's zero-stopping belief. The [validation](../recursion-validation-1/recommendation.md) separates repository probes, external empirical evidence, existing explanations and untested interaction assumptions. External evidence supports plausibility; local unmet need and row-focus benefit remain unestablished.

Compare the given function with a matched function containing a zero guard. Both treatments use the same accepted explanation, code, three aligned inspection rows, domain and qualifications. The candidate native control focuses one row, such as “At zero,” while keeping both cases visible. **Current recommendation: available evidence is insufficient to qualify this control as the first Generative UI learning intervention.** Keep recursion as the selected illustrative candidate and the complete static explanation/table as the preferred treatment. No better-supported replacement was established, and no learning gain is claimed.

The owner has aligned on the documentation-only role recommended in the [decision brief](../owner-decision-1/decision-brief.md), and subsequently on the [paper lifecycle](../architecture-walkthrough-1/paper-walkthrough.md), its ownership flow and unresolved priorities. This settles the research direction, not mechanism feasibility or finding closure. The separate unmet-need/evaluation gate before product progression remains; any later EGM handoff requires an explicit choice.

The owner-endorsed long-term purpose is to let learners inspect information through richer representations within the existing learning conversation. DeepTutor retains ownership of the conversation, source material, ordinary explanation, permissions, persistence and learning authority. Each representation must be a validated, bounded and recoverable extension. The existing agent may propose a permitted representation; local focus grants no assessment, progression or execution permission.

## Analysis

### Owner-aligned principles

- Preserve the complete ordinary answer. A richer representation provides an alternative inspection path; essential explanation cannot exist only in that view. If both cannot be produced safely, keep the ordinary answer and omit the optional view.
- Separate presentation from action authority. Inspect, focus and compare grant no permission to grade, change mastery, advance a lesson, execute code or mutate authoritative learning state.
- Establish architectural need before selecting a framework. Contracts, permissions, persistence and reconstruction remain DeepTutor responsibilities. Revisit OpenUI Lang, A2UI or CopilotKit only for a demonstrated requirement that native capabilities cannot meet cleanly.

### Product responsibilities

Adaptive explanation chooses how to express the current question or teaching objective, including choosing ordinary text. Interactive understanding lets the learner inspect accepted material through bounded local operations. Learning orchestration remains with the existing question, lesson and explanation owners. These are responsibilities within the current runtime, not new services or conversation stores.

The [task analysis](learning-task-analysis.md) compares three candidate difficulties, records actual source selectors, states the ten task requirements, supplies identical paper content and defines a future rubric. No learner history was inspected. Tests and scripted fixtures establish intended contexts, not observed comprehension or a passed browser journey.

### Proposed task and intended outcome

The candidate learner can read a function call, condition, return and integer decrement. They ask why the original `count(n)` proceeds below zero. The shared worked example contrasts the given function with one that returns at zero, starting at `n = 3` over a declared non-negative integer domain. The key inspection is what happens at zero in each case. No arbitrary program is executed or analyzed by the component.

The earlier product-task hypothesis was that a learner could explain the missing stopping condition and why the matched case stops for the stated domain, with a later transfer item distinguishing a base case from progress toward it. These outcomes remain unverified and are not investigated or measured in the present architecture case. The matched content is retained to make data/source boundaries concrete, not to infer learner state.

The repository's existing selected-passage Example path already offers an explanation and preserves the parent reading context. D09 is labeled an ordinary focused question: no new lesson or automatic Continue follows from asking it. The worked comparison is additional illustrative teaching content only when explicitly requested. It must be present in the accepted companion answer before the component claims to re-express it; it is not silently attributed to the original selected passage.

### Why interaction might help, and why it may not

Aligned focus could help a learner coordinate the same inspection point in both cases without hiding the surrounding evidence. Its value is specifically local inspection, not an extra example, hint, model explanation or grading result. Filtering away the other case would undermine the task, so both remain available and paired.

The strongest counterargument is that three rows already expose the complete contrast. The current Markdown table also has row-hover emphasis; native disclosure and passage-question paths already exist. Persistent emphasis might help keyboard/touch inspection, but that remains a usability hypothesis, not a learning result. A focus control may add navigation, duplicate content and compatibility obligations. Existing comparison research does not establish its advantage over the aligned table. The earlier [evidence analysis](learning-task-analysis.md) is preserved; the [new validation](../recursion-validation-1/recommendation.md) adds provenance, archived explanations and primary evidence limits.

The owner has selected the research topic and narrowed Little Aven scope. That settles investigation focus, not educational effectiveness or an unmet product need. The recommended separation is an illustrative paper case now, with observed or comparably credible baseline difficulty required before prioritizing a product intervention. Later evaluation can test incremental benefit; it is not assumed or required to exist before an evaluation prototype can be separately authorized. Do not replace the topic merely to obtain a more elaborate interface.

### Proposed first support boundary

The owner authorized continuing with the narrowed Little Aven investigation. Rows below retain its proposed detailed eligibility and ownership boundaries; they do not change flags, prove support, or authorize implementation.

| Surface / context | Proposed generated-comparison scope | Existing behavior retained |
| --- | --- | --- |
| Little Aven text conversation from a verified, finished Home passage/answer; SQLite; eligible ordinary text context | First candidate: one immutable comparison with two subjects and three task-specific rows; explicit comparison request and local focus/reset | Existing authenticated turn/submission/source owners; unrestricted typed question; return to original reading position |
| Parent Home answer/lesson | Source and return context; no new comparison renderer or presentation-tool eligibility in Home in this slice | Whole raw text, genuine units/receipts, existing Stop and explicit Continue |
| Quiet, Interactive or other audio-led contexts, including a child opened from one | Generated comparison excluded from this first slice | Existing policy, mode authorization, autoplay, interruption, checkpoint and silent-restoration behavior; no new speech/microphone authority |
| PocketBase or another store without the required verified source/read-projection contracts | No new grounded-comparison production until separately qualified | Existing supported native-format answers; no invented integer IDs, lesson units or universal store promise |
| Research/visualization result branches, Partners, background work, external transcripts, Task Board, CLI and SDK | No new interactive format in the first slice | Complete ordinary-format content where the existing route is supported; no assumed React renderer or generic action support |

Current Quiet/Interactive availability is capability/store-gated and is separate from acoustic qualification. Neither the prior “Interactive false” note nor previous Explainer approval determines support for this new feature. Generation eligibility must be independent of historical read access: disabling new generation must not erase readable saved answers or change existing audio-mode authorization.

A backend-owned semantic schema and small native binding remain candidates, but a presentation tool is not an existing Little Aven mount: selected-text admission clears requested tools and execution supplies an empty built-in allowlist. The paper call therefore depends on an explicitly designed presentation-only exception, or a separately assessed bounded answer adapter. That policy/channel choice is unresolved Q2 in the [evidence map](../architecture-walkthrough-1/evidence-and-decisions.md). Existing contract generation is not a complete catalog generator. The branch name `openui` selects no framework; no rendering dependency is installed or chosen.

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

The canonical journal and ordinary messages remain authoritative. The [paper sequence](../architecture-walkthrough-1/paper-walkthrough.md) exposes an unresolved join: tool-result data is not automatically ordinary answer text, and validated proposal data is not a durably accepted comparison. Q1 must establish complete text, final source/answer identities and a durable acceptance outcome before readiness. Q3 must provide a bounded accepted-part read projection outside trace disclosure while preserving legacy histories and expected/supplied completeness. SQLite scope is explicit; no store parity is claimed.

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
* **Out-of-Scope Non-Goals:** implement UI, install dependencies, add a renderer, change flags/runtime behavior, run app/model/browser/audio/learner experiments, infer mastery, introduce generic actions or another history store, qualify every store/surface, publish an RFC or expand beyond the separately authorized bounded Q1–Q3 technical-feasibility draft.

The previous Git publication was explicitly approved and completed at `7addfd359`. The current research instruction prohibits pushing this continuation and grants no implementation or experiment authorization. These documentation changes remain local.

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

The unchanged [finding ledger](finding-dispositions.md) retains 27/27 original IDs and severities as the preceding refinement record. The latest owner selection addresses U1's topic-choice portion only; U1/Z1's learning-value concerns remain unresolved. The [validation](../recursion-validation-1/recommendation.md) records this distinction without rewriting historical evidence. Proposed concept decisions are not implemented fixes. Audio-led behavior and richer composition remain deferred.

Retained investigation boundaries:

- Use the owner-selected recursion-termination question as the illustrative candidate, without claiming learner prevalence or failure of the baseline.
- Keep the static baseline first-class; admit that interaction may not be preferable.
- If a later bounded comparison is warranted, use a supplemental support view in eligible Little Aven text/SQLite contexts; retain Home as the intact source/return surface.
- Include explicit focused-row question capture; exclude code execution, component drafts, audio-led UI, arbitrary interleaving, assessment/progression authority and domain mutations.
- Require complete predecessor-readable ordinary text, bounded history and explicit renderer retirement/rollback support.
- Carry publication, semantic evidence, resource, diagnostics, accessibility and supportability requirements into a future formal design with explicit unresolved mechanics.

The purpose, paper lifecycle, ownership flow and priority order are aligned, with no educational claim. [Q1–Q7](../architecture-walkthrough-1/evidence-and-decisions.md) and every original finding remain open. The owner now approves Overview & Goals, the unresolved Technical Plan and unselected Alternatives Considered without revision. Historical contracts, the [Technical Plan approval record](../../../generative-ui-technical/technical-plan-owner-approval.md) and all approved bodies remain unchanged. The [latest approval](../../../generative-ui-technical/alternatives-owner-approval.md) reaffirms that producer changes do not resolve the shared semantic, acceptance, persistence-coherence or history gaps. No educational benefit, product readiness or complete feasible architecture is established.

**Current boundary:** Record approval, verify preservation and stop. No revision is requested or performed, and no approval question is pending. Do not begin another section, architecture recommendation, mechanism selection or implementation plan. The cumulative 120-minute budget is not reset; unused time grants no further scope.

The Technical Plan and Alternatives section gates are satisfied. No code, dependencies, model/provider calls, experiments, runtime/database investigation, tests/builds, prototype, implementation planning, RFC, deployment, publication, commit or push is authorized. Earlier verification records remain historical; [latest administrative verification](../../../generative-ui-technical/alternatives-approval-verification.json) checks unchanged approved/obligation bodies, requirements, all finding IDs/severities/Open statuses and prior evidence. The [updated receipt](../../../generative-ui-technical/alternatives-approval-receipt.json) records administrative time only; any future work needs new explicit authorization.
