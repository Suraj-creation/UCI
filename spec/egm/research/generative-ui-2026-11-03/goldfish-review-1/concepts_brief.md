# Generative UI for controlled learning

* **Author:** Codex, synthesizing six native EGM Goldfish brainstorm reports
* **Date:** 2026-11-03 (Asia/Calcutta)
* **Status:** Proposed concept brief pending owner alignment. Review authorization was granted; concept choices below are not approved, no finding is resolved, and implementation is not authorized.
* **Source baseline:** `explainer`, `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`.

## Overview

The first product question remains open: which concrete learner confusion benefits from local interaction beyond DeepTutor's existing text, native tables and disclosures? A comparison component is a candidate for testing that question. It should earn its place through a declared learning task and a simpler baseline, rather than becoming a platform commitment because the rendering infrastructure can be built.

The proposed direction is one DeepTutor-owned comparison selected by the existing agent, carrying bounded validated data through current turn events and the canonical journal. DeepTutor owns component code, allowed data, source identity, eligibility, rendering, permissions and recovery. The learner retains their question, Stop, return-to-lesson behavior and explicit Continue. Local inspection supplies no evidence of mastery.

Six actual fresh-context lenses returned 27 numbered items: 23 Major (one conditional on audio-led/guided inclusion), 3 Nit and 1 ungraded reuse conclusion; no concept-stage Blocker was reported. The [synthesis and complete finding map](synthesis.md) preserve severity, disagreement, stage impact and unresolved choices. Four original reports were preserved and two missing lenses were retried once after interruption; [the manifest](review_manifest.md) records native identities and failures.

This is a distinct Generative UI proposal. The existing Conversational Explainer brief, owner-adopted return behavior, later availability amendments and live speech evidence history remain separate.

## Analysis

### Three responsibilities

**Adaptive explanation** chooses an appropriate way to express the learner's current question or objective. Text remains a first-class choice. A component should expose a relationship, useful contrast or bounded inspection that the simpler explanation cannot serve as well.

**Interactive understanding** permits deterministic local inspection such as expanding a dimension or focusing subjects. A model request is needed only for an explicit new question, interpretation or evidence request. Local view state may reset on reopening.

**Learning orchestration** remains with the current lesson, question and explanation owners. A comparison cannot award mastery, advance a batch, start speech or acquire microphone permission. New presentation does not imply new pedagogical authority.

### Conditional first experiment

Propose one immutable `learning.compare.v1`, one context-mounted presentation tool, a backend-owned semantic schema and a static native renderer mapping. Home and Little Aven are candidate starting surfaces. The owner still needs to select the exact surface × mode × capability × store matrix.

Before formalizing the first implementation, select one concrete contrast task, the intended misconception or relationship, what the learner should explain afterward, and the local operation that could help. Compare it with the existing native Markdown table/disclosure treatment using the same content. Define a stop rule: if local interaction supplies no useful clarity, control or task/comprehension benefit at acceptable cost, retain the simpler treatment and stop expansion. Engineering success and educational usefulness are separate outcomes.

The proposed schema may begin with 2–4 subjects, 1–20 dimensions, unique bounded IDs/labels and aligned cells. These limits and the existing 16 KiB/part, three-part, 48 KiB/answer proposal are unmeasured starting points, not chosen release ceilings. The first experiment can use a smaller task-specific limit. Do not implement the chart/evidence/question candidates merely because the research catalog describes them.

### Placement, teaching and semantic grounding

The smaller proposal places the comparison beside or after intact authoritative answer text. Home's current lesson units index the complete raw stored answer. Chronological text–UI–text interleaving requires explicit span/receipt work; it cannot be described as already handled by generic segments.

The owner must decide supplemental versus interleaved placement and whether the visual is support or a teaching target. If Quiet/Interactive or other guided modes are included, evaluate the complete listen–inspect–ask–return journey. A principal visual while speech teaches different companion prose needs a coherent attention rule. The first proposal adds no automatic component narration target.

Current source permits explicit Quiet and Interactive use under current policy/store/narration/anchor conditions; the historical gap analysis's universal “Interactive false” statement is stale. This source correction establishes neither S-VOICE qualification nor new Generative UI support. New eligibility must be independent, and disablement must preserve existing mode authorization, checkpoints, ordinary autoplay and silent restoration.

Also choose the semantic scope: re-expression of established material, or an explicitly requested contrast that introduces additional explanation. Preserve qualifications and distinguish source statements, teaching synthesis and illustrative examples. Authorized references establish access and lineage rather than factual entailment. Support meaningful assertion-to-evidence relationships where different cells depend on different evidence; avoid mandatory citation clutter when ordinary explanation does not need it. Never fabricate `lu1` IDs, source claims or semantic concept maps.

### Focused follow-up and authority

Decide whether a learner can ask about a locally focused row/subject in this first slice. If supported, capture bounded immutable block/revision and approved row/subject identity with readable labels only when the learner submits, alongside their retained question. Resolve it through existing authenticated conversation/source preparation and recheck scope after asynchronous work. No per-filter model call or history event is needed. If deferred, local focus must not be presented as context the agent automatically knows.

| Interaction | Proposed authority and initial disposition |
| --- | --- |
| Expand/filter/focus locally | Owned component behavior; no backend execution or learning-state change |
| Ask a follow-up | Explicit learner intent through existing Home/Little Aven submission; focused-context support remains an owner choice |
| Submit a learning response | Existing current question/waiter and assessment path; not a generic completed-card action |
| Open a source | Native authorized resource navigation; no arbitrary model-selected destination |
| Continue a lesson | Existing explicit Continue and coordinator only |
| Mutate task/library/account state | Excluded from first slice; future separately authorized domain contract |
| Trigger external action | Excluded; existing tool/approval authority and a separate design if later needed |

Every accepted component declares its permitted interactions. Unknown callbacks/actions, hidden marking answers, private tool data, executable props, arbitrary HTML/URLs and frontend code remain outside the first catalog.

### Public data, streaming and resource contract

Validate all public stages: argument accumulation, approved inert previews, invocation traces, final results and bounded failure responses. The current dispatcher publishes public invocation arguments before dispatch-time argument rejection, so final-result validation alone is insufficient. Reuse server-owned public projection rather than exposing rejected or oversized arguments and errors.

Keep drafts visibly provisional and read-only. Bind live identity to the authenticated turn/tool call, then link the final persisted message when available; never invent a durable message ID before settlement. Resolve terminal success, failure, cancellation and supersession from existing turn authority. Late or duplicate content cannot reattach to a new target, take focus, start audio or activate actions.

Bound the whole attempt: presentation calls/repairs, cumulative preview count/bytes, provider argument accumulation, parallel accepted-part reservations, public/durable bytes, client reduction/render work and historical hydration. Coalesce previews and stop repeated invalid attempts with readable text recovery. Existing token limits and final-byte limits cover different risks. A presentation tool can add a model round even without a separate selection model.

### History, compatibility and maintenance

The canonical journal remains the sole history authority. A bounded deterministic accepted-part read projection must restore content outside trace disclosure, retain expected-versus-supplied completeness, preserve canonical and legacy message paths and qualify each supported store. SQLite and PocketBase currently select events differently; one compactor change cannot establish parity. Bound initial history hydration and query work, with an explicit older-content loading policy.

Choose the durable readability promise before new writes: complete substantive content for supported predecessor readers, or an enforced minimum reader and rollback floor. A wire-valid unknown metadata field can still disappear into an older client's folded process trace. Complete companion prose must be an enforced condition if it carries the old-reader guarantee.

Choose whether old components retain interactivity forever or may retire to complete text. A deterministic fallback retained with accepted data, or a stable version-independent semantic fallback, could preserve readability when a renderer is removed; no specific encoding is selected. Such derived text is not a second independently generated answer. Do not append it after lesson spans are established without an explicit identity/revision plan.

Draft reader-first deployment, later producer enablement, open older tabs/mixed versions, in-flight turns, producer disablement and downgrade after new histories exist. Keep projection additive/rebuildable. Rollback does not justify rewriting raw historical answers, inventing past blocks or deleting the journal.

Keep contract ownership directional: backend semantic schema and authoritative validation, generated model/frontend artifacts, explicit React bindings and surface host ports. No new general plugin system, universal reducer or catalog-generator platform is a prerequisite. Reconsider architecture before native nesting, expressions, generic bindings, multiple accepted formats or a general action dispatcher recreate a composition language.

### Capability levels and reconsideration

| Level | Proposed scope and conditions |
| --- | --- |
| 0 — Existing text/primitives | Baseline and complete fallback; current question/progression authority retained |
| 1 — Approved individual part | One comparison candidate; strict data validation, local inspection, complete history/fallback and qualified surface/store matrix |
| 2 — Approved composition | Deferred until actual tasks or measured maintenance burden exceed fixed components; bounded count/depth/data, pinned renderer/language and the same application authority |
| 3 — Advanced/sandboxed UI | Separate future threat model/review for specialized need; explicit network, host callback, CPU, accessibility, resource expiry and replay rules; no inherited action authority |

Increasing expressiveness never increases permission. An optional future OpenUI/A2UI adapter would still need the same lesson, source, journal, fallback and action guarantees. The first slice does not need a speculative multi-format abstraction.

### Evidence and acceptance

Use existing test and logging seams after implementation is separately authorized. Correlate bounded redacted outcomes across selection, rejection, acceptance, durability, projection, rendering, fallback and stale discard. Objective catalog/eligibility facts are useful; model reasons are not verified reasoning and chain-of-thought is unnecessary. Browser observations provide operational evidence, not learning authority.

Measure distinct clocks: request to useful text, attempt to acceptance, usable event to rendered preview/final, and reload to restored view/fallback. Label tokens/cost as provider-reported, estimated or unknown; include extra rounds, rejected attempts and cancelled work where observable. Future real-model/evaluation record retention and access remain an owner decision.

Accessible complete information does not require simultaneous prose/table/linear duplication. Choose one default and preserve a complete usable alternative. Test the actual contrast task at narrow widths, 200% zoom and with keyboard/screen reader; preserve focus through streaming and reduced motion. Recovery must distinguish invalid data, unavailable renderer, stale source and cancelled turn, with a clear operation for any retry.

No tests, app/provider/browser/audio/learner experiments or performance benchmarks were run for this review. Proposed thresholds in the frozen research are not measured results. Root's supplementary learning research, upstream addendum and mission traceability were outside the frozen packet and are not reviewer consensus in this brief.

## Goals vs. Non-Goals

* **In-Scope Goals:** define a useful first learning task; preserve text/table as baseline; stress-test one controlled comparison's data/authority/lifecycle; choose supported contexts and history guarantees; retain source/lesson continuity; document validation, resource, diagnostics, accessibility and rollback obligations; provide a reviewable concept for later drafting.
* **Out-of-Scope Non-Goals:** implement the component, install/adopt dependencies, change flags or existing mode behavior, run experiments, replace chat/turn/lesson/question ownership, add another conversation store, build a general UI language/action system, enable arbitrary generated code/MCP Apps, infer mastery, deploy, commit or push.

## Alternatives Weighed

No alternative has been owner-approved or permanently rejected by this synthesis.

| Alternative | Proposed disposition and reason | Strongest reason to reconsider |
| --- | --- | --- |
| Existing text/native Markdown table and disclosure | Retain as first-class baseline; it may satisfy the task without a new content contract | A specific local inspection materially improves the selected task |
| One native controlled comparison | Conditional first experiment; least runtime disruption, but DeepTutor owns schema, projection, compatibility and maintenance | Stop if value fails; reconsider before catalog/platform complexity grows |
| OpenUI Lang with native catalog | Defer adoption; real library/prompt/composition/partial-parser capability, with language, state, validation and version obligations | Demonstrated composition needs or measured native maintenance burden justify a same-task/catalog trial |
| CopilotKit controlled-tool patterns | Reuse architecture ideas; no provider/runtime migration for one part | Broader lifecycle/AG-UI interoperability need can justify a deliberate adapter |
| A2UI/declarative protocol | Defer; useful portability, but protocol/catalog/renderer versions and surface/action lifecycle add cost | A concrete cross-client requirement warrants version-pinned qualification |
| Native plus optional composition renderer now | Avoid speculative dual-format support and duplicated recovery paths | Reconsider only after one format proves insufficient on accepted tasks |
| Advanced sandboxed/generated UI or MCP Apps | Separate future capability, excessive for first comparison | A specialized model/simulator/editor proves value and passes its own isolation/lifecycle review |

Frameworks provide useful mechanisms; none removes DeepTutor's application-owned history, semantic grounding or authority work. Native-first is a reversible proposal rather than a settled long-term platform choice.

## Key Decisions & Staging for Next Steps

The review is complete; these product and architectural choices remain open:

| Choice | Owner alignment required | Drafting detail afterward |
| --- | --- | --- |
| Concrete task and simpler baseline | Target confusion/relationship, meaningful local operation, learning/task standard and stopping rule | Fixed cases, scoring rubric and inspectable eligibility/outcome policy |
| Placement and teaching role | Supplemental versus interleaved; support versus principal teaching target | Span mapping, final source identities and displayed-unit receipts |
| Initial support | Surface × mode × capability × store matrix; audio-led inclusion; both-store or independently gated launch | Per-context tool mounting, shared renderer/host ports and exact fixtures |
| Follow-up context | Focused row questions supported or explicitly deferred | Immutable submission capture and stale/scope checks |
| Semantic scope | Established-material re-expression versus explicitly requested additional explanation; evidence/synthesis distinctions | Proportionate assertion/ref shape and teaching review |
| Resources and history | Incremental cost/latency tolerance, bounded initial hydration and on-demand older views | Full-attempt ceilings, coalescing, query/index/projection selection |
| Readability and rollback | Predecessor-reader or minimum-reader promise; historical text versus permanent interactivity | Version retention, deterministic fallback/migration, reader-first deployment and downgrade proof |
| Ownership and expansion | Backend semantic contract authority; stop/reconsideration triggers before a custom language | Minimal generation boundary, static bindings and narrow shared lifecycle cases |
| Support and evidence records | Diagnose failures without general learner-content collection; future evaluation retention/access | Redacted outcome categories, clocks, sampling and operational access |

Proposed staging, subject to those choices and later authorization:

1. Owner reviews this proposed brief and the unresolved choices; retain or revise the working hypothesis. This alignment has not occurred.
2. Use the installed EGM drafting/review/resolution stages to specify the accepted scope. Map every carried-forward finding to a design change, explicit acceptance or reasoned deferral; writing this brief alone resolves none.
3. After explicit implementation authorization, build one bounded end-to-end comparison slice. Prove complete public validation, safe preview/final reduction, source/lesson continuity, durable/store/legacy reconstruction, mixed-version fallback, cancellation/supersession and no new action authority.
4. Separately authorize model/browser/accessibility and learning evaluation. Compare the selected task against native text/table with matched content, model/settings and quality; report latency, resource and measurement uncertainty separately from comprehension.
5. Stop expansion if interaction fails its value rule. Consider charts, existing question adapters or richer composition only for demonstrated need, with their own provenance/lifecycle and support decisions.

The smallest future acceptance suite should exercise text-only output, one useful comparison, malformed/oversized and leaked-field rejection, split-stream preview/final identity, trace-budget pressure and long-session hydration, supported stores and legacy history, reader downgrade/producer disablement, late events after cancellation/scope change, and the actual accessible learning journey. Audio-led inclusion additionally requires the coherent listen–inspect–ask–return case; this review grants no speech release evidence.

The next action for this artifact is owner alignment through the parent workflow. No final design approval, RFC publication, implementation, dependency change or experiment follows automatically from the completed review.
