# Finding dispositions and requirement coverage

Date: 2026-11-03. Status: root-proposed refinement after review 1. None of the 27 findings is resolved, implemented, tested or owner-approved by this ledger. Original severity and conditionality are retained.

## Disposition meanings

- **Proposed concept decision:** addressed by an explicit proposal in the [refined brief](concepts_brief.md); still requires owner alignment and later design proof.
- **Design requirement:** accepted for carrying into a later formal design; not an accepted implementation, waiver or owner decision. Exact mechanics remain open.
- **Deferred with reason:** outside the proposed first task; retain the concern and reconsideration trigger.
- **Owner alignment unresolved:** available evidence cannot settle the product choice. No mitigation is counted as resolution.

Raw prefixes retain the [synthesis](../goldfish-review-1/synthesis.md) numbering: D = [architecture/economics](../goldfish-review-1/raw_design_critic.md), O = [observability](../goldfish-review-1/raw_codebase_details.md), U = [UX](../goldfish-review-1/raw_comprehension.md), Z = [contrarian/reuse](../goldfish-review-1/raw_zoom_out.md), M = [migration](../goldfish-review-1/raw_implementation_readiness.md), T = [maintenance](../goldfish-review-1/raw_structural.md).

## All 27 original findings

| ID | Original severity | Disposition | Proposed treatment and remaining obligation |
| --- | --- | --- | --- |
| D1 | Major | Design requirement | Protect argument accumulation, invocation projection, final result and bounded errors before publication. Reuse existing public projection; exact adapter and rejection cases remain draft work. |
| D2 | Major | Design requirement | Bound full attempt/repair/generation/publication cost even with component drafts excluded. Budget extra model rounds and concurrent reservations; no inherited numeric ceilings or invented traffic estimate. |
| D3 | Major | Design requirement | Bound current/visible-part hydration and historical on-demand work; ordinary text remains readable. Choose finite read/query limits in design and qualify a long-history case. No general pagination rewrite is presumed. |
| D4 | Major | Proposed concept decision | Component only re-expresses material complete in its accepted companion answer. Additional worked explanation needs explicit learner intent and distinct illustrative provenance. Source IDs do not prove teaching scope or entailment. |
| O1 | Major | Design requirement | Use existing identities/diagnostics across proposal, acceptance, durability, projection, display and fallback. Browser observations remain untrusted operational evidence; access/retention is an owner choice. |
| O2 | Major | Design requirement | Compare expected accepted parts with supplied/unavailable/rejected projection results. Silent omission must be diagnosable; canonical journal remains authoritative. |
| O3 | Major | Proposed concept decision | Text by default; explicit contrast need plus qualified surface/mode/store/source eligibility. Record objective policy/catalog/eligibility outcomes; model rationale is not verified pedagogical reasoning. |
| O4 | Major | Design requirement | Separate request/useful-text, acceptance/view and reload/readability clocks; label usage as provider-reported, estimated or unknown. Resource tolerances and future record policy remain unset. |
| U1 | Major | Owner alignment unresolved | D09 and recursion fixtures support a representative termination task, not its present priority or row-focus benefit. Owner must select/replace the task and agree the meaningful advantage over table/disclosure. |
| U2 | Major, conditional on audio-led/guided inclusion | Deferred with reason | Audio-led generated UI and principal visual teaching targets are excluded from the proposed slice. Existing audio policy is preserved. Reopen the listen–inspect–ask–return journey before adding those contexts; conditional concern is not erased. |
| U3 | Major | Proposed concept decision | Include explicit focused-context capture at Send with retained question and accepted block/revision. Revalidate historical/source scope through current owners; no per-filter model call or generic action endpoint. Exact fields/admission remain design work. |
| U4 | Major | Design requirement | Retain qualifications, distinguish source statements from authored illustrations and evaluate cell/evidence alignment. Authorized refs and schema acceptance are insufficient; proportionate evidence shape remains a draft choice. |
| U5 | Nit | Proposed concept decision | Pair both subjects by row at narrow widths; focus does not hide essential claims. Require one default and accessible equivalents without three simultaneous copies. Exact compatibility-text/display materialization remains unresolved in design. |
| U6 | Nit | Design requirement | Distinguish invalid data, unsupported renderer, stale source and cancelled/superseded context. State what a retry does and preserve typed question/position; no generic Retry that silently resumes an old lesson. |
| Z1 | Major | Owner alignment unresolved | The static three-row table may already solve the task. No interaction advantage or minimum useful benefit has been demonstrated; stop rather than retain infrastructure for its own sake. |
| Z2 | Nit | Proposed concept decision | One immutable component, one schema/tool and a static binding. No mutable revisions, generic action dispatcher, composition language or broad catalog platform prerequisite. |
| Z3 | Major | Proposed concept decision | Supplemental placement after/beside intact text; Home stays a source/return surface. Arbitrary interleaving and any span/receipt refactor are deferred until a task requires them. |
| Z4 | Ungraded reuse conclusion | Proposed concept decision | No framework adoption now. Preserve OpenUI catalog/prompt and CopilotKit lifecycle mechanisms as real reuse options; reconsider for measured maintenance as well as composition needs. This is not a graded defect. |
| M1 | Major | Proposed concept decision | Require complete substantive ordinary saved text for supported predecessor readers; historical interactivity can retire. Reader-first rollout, old tabs, mixed versions, in-flight turns and downgrade must be specified and qualified later. |
| M2 | Major | Design requirement | Additive, bounded accepted-part read projection; preserve canonical and legacy paths. Initial production is SQLite only, with explicit independent store gating; do not rewrite history, invent backfill or delete journal data. |
| M3 | Major | Proposed concept decision | Preserve raw text/revision/unit identities across settlement, reload and rollback. No post-hoc fallback append after spans settle without a revision plan; a visual part is not a lesson unit. |
| M4 | Major | Proposed concept decision | Use the current availability correction and independently gate new presentation by surface/mode/capability/store. Quiet/Interactive availability is not new UI or speech qualification. Unsupported consumers retain existing-format content. |
| T1 | Major | Design requirement | Backend-owned semantic contract and validation; generated artifacts, renderer bindings and host policy remain distinct. Existing exporter is not a general registry generator. Choose the minimal direction in formal design. |
| T2 | Major | Proposed concept decision | Complete ordinary-text readability is the lasting promise; permanent historical interactivity is not proposed. Any extra deterministic fallback derives from accepted data. Prove removal/downgrade without relying on a retired renderer's generator. |
| T3 | Major | Design requirement | Share only the lifecycle exercised by the first part; avoid per-component store/surface special cases. Qualification is explicit, not implied by a common renderer; reusable identity/order/terminal/fallback/source cases remain necessary. |
| T4 | Major | Design requirement | Assign one accountable full-attempt resource boundary from provider arguments through public output and historical reads. Excluding drafts reduces but does not solve this obligation. Exact caps/coalescing, if later needed, belong in design. |
| T5 | Major | Proposed concept decision | Treat interaction as reversible and stop if table/disclosure suffices. Reconsider architecture before adding nesting, expressions, bindings, multiple formats or generic actions. No native platform commitment follows from the branch name. |

Coverage: D 4/4; O 4/4; U 6/6; Z 4/4; M 4/4; T 5/5 = 27/27. Original totals: 23 Major (one conditional), 3 Nit, 1 ungraded conclusion, 0 Blocker. Disposition totals: 12 proposed concept decisions, 12 design requirements, 1 reasoned deferral and 2 unresolved owner choices. These are bookkeeping counts, not a quality or readiness score.

Every proposed decision remains open to owner revision. Requirements grouped under one theme still retain their separate original IDs. U1/Z1 are the clearest unresolved product questions; budget, support, diagnostic/evaluation policy and the detailed compatibility/display contract remain consequential owner/draft decisions too.

## Original twenty deliverables carried forward

The historical [mission evidence map](../goldfish-review-1/mission-traceability.md) remains unchanged. The table below states what this narrower refinement adds without dropping the broader investigation.

| Original item | Current evidence / addition | Boundary |
| --- | --- | --- |
| 1. Vision/problem | Brief Overview; task comparison and repository D09 evidence | Representative task proposed; importance not invented |
| 2. Explanation/interaction/orchestration | Brief Product responsibilities | Current owners retained; no new services |
| 3. OpenUI capabilities/limits | Frozen upstream comparison and supplementary addendum; brief alternatives | Source-backed research retained; no adoption or qualification |
| 4. CopilotKit capabilities/limits | Same upstream evidence; lifecycle-pattern alternative | No runtime/provider/store migration |
| 5. Controlled/declarative/open-ended space | Frozen architecture and brief alternatives/capability levels | Richer options retained as deferred alternatives |
| 6. Capability/authority levels | Brief Capability and stopping rules; earlier supplementary matrix | More expressiveness grants no new permission |
| 7. Representation selection | Explicit task need, text default and eligibility/diagnostic proposal | No universal learner diagnosis or hidden classifier |
| 8. Clarity/disclosure | Matched three-row content, paired narrow reading and one default view | Duplication/source-span trade-off remains explicit |
| 9. Catalog/schema | Frozen catalog; task-specific two-subject/three-row scope | Final schema/generation remains later design |
| 10. Messages/streaming/persistence | Brief Publication/history; accepted-final-only proposed scope | Existing text streaming retained; no new partial UI protocol |
| 11. Lesson grounding/provenance | Ten-part task; raw/source/answer identity separation | No fabricated unit/source or semantic guarantee |
| 12. Interaction authority | Local focus versus explicit question; existing assessment/Continue owners | No implicit grading, progression or writes |
| 13. Security/validation | Public projection, strict data boundaries, source/access and stale-context rules | Requirements, not a security test result |
| 14. Integration cost | Matched maintenance/latency rubric and retained upstream comparison | No invented cost or benchmark threshold |
| 15. Recommendation/alternatives | Existing table preferred until value; conditional native candidate | Framework choice remains task-led |
| 16. Roadmap/acceptance | Brief final section, rubric and carried-forward design obligations | Owner alignment first; no drafting/implementation now |
| 17. Evaluation | Separate learning versus engineering rubric with matched content | No experiments/results or arbitrary thresholds |
| 18. Risks/owner choices | All rows above and brief owner section | Proposed mitigation is not resolution |
| 19. Traceability | This map, 27-item ledger and current verification | Coverage is research-stage coverage |
| 20. Actual EGM evidence | Unchanged six raw returns, manifest and continuation receipt | No new reviewer, approval or consensus is invented |

## Current continuation mission

| Step | Output / evidence | Status |
| --- | --- | --- |
| 1. Reconstruct | Current-root source ledger, historical evidence hash checks, unchanged review package | Prior full reads plus current identity/source checks; no new review claim |
| 2. Identify difficulty | Three candidate types and owner-labeled D09/L07/L08 | Representative proposed; owner priority unresolved |
| 3. Specify task | Ten numbered task requirements and exact shared content | Paper proposal; no code execution |
| 4. Fair comparison | Matched treatments and nine-dimension rubric | Future evaluation; benefit/tolerance unset |
| 5. Consequential choices | Proposed support/placement/source/history boundary in brief | Owner alignment and exact draft mechanisms remain open |
| 6. Reconcile findings | 27/27 ledger with original severity and four disposition types | Nothing resolved or implemented |
| 7. Refine artifact | Active successor `concepts_brief.md`, preserving five EGM headings | Review-1 original and Explainer brief unchanged |
| 8. Validate/stop | Current verification and source/evidence checks | Documentation-only; no application/model/browser/audio/learner qualification |
| 9. Owner gate | Brief's open-ended task question and explicit alignment stop | Pending; no automatic handoff, RFC or implementation |
