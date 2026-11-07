# Generative UI: Goldfish brainstorm synthesis

Date: 2026-11-03 (Asia/Calcutta). Mode: BRAINSTORM. Status: six native lens reports completed; proposed concept revision pending owner alignment. This review resolves no finding, approves no design, and authorizes no implementation.

The first unresolved question is whether one specific learner task benefits from interaction beyond the existing native Markdown table. The reports support native components as a conditional experiment, while challenging the assumption that a new persistent UI contract is already justified. They do not establish learning benefit, working restoration, production security, accessibility, or release readiness.

## Review record and counts

The frozen review packet was the Generative UI working hypothesis and all five Markdown investigation files under `spec/egm/research/generative-ui-2026-11-03/`. Each reviewer also read repository instructions/spec index, the complete mission, and the previous Conversational Explainer brief/amendments/Interactive gap analysis. Full receipts and focused source evidence remain in the raw reports.

| Lens / raw report | Native completion | Original findings |
| --- | --- | --- |
| [Architecture and economics](raw_design_critic.md) | Original completed report preserved | 4 Major |
| [Observability and operations](raw_codebase_details.md) | Original completed report preserved | 4 Major |
| [UX and ergonomics](raw_comprehension.md) | Original completed report preserved | 4 Major, including 1 conditional on audio-led/guided scope; 2 Nit |
| [Contrarian and reuse](raw_zoom_out.md) | Original completed report preserved | 2 Major; 1 Nit; 1 ungraded reuse conclusion |
| [Migration and backward compatibility](raw_implementation_readiness.md) | Fresh replacement completed on retry 1/1 | 4 Major |
| [Long-term maintenance](raw_structural.md) | Fresh replacement completed on retry 1/1 | 5 Major |
| **Total** | **6 completed lenses** | **27 numbered items: 0 Blocker; 23 Major (1 conditional); 3 Nit; 1 ungraded** |

These are raw counts, not 27 independent problems. The synthesis below contains 12 overlapping themes: 10 have Major evidence, 2 carry Nit-only evidence. Deduplication changes neither original severity nor stage impact. No concept-stage Blocker was reported; that is not a claim that an implementation can proceed without the listed decisions and proofs.

The original Synthesizer and two original missing reviewers were interrupted without returning reports. Only those two lenses were retried once, concurrently, in actual `fork_turns: "none"` native contexts. The four earlier reports were not rerun or edited. [The manifest](review_manifest.md) records all native paths, failures and scheduling; [the continuation receipt](continuation-receipt.json) records preserved-report hashes. Root + Synthesizer occupied two of the four available slots, so six-way simultaneous execution was unavailable.

No report from the interrupted tasks was guessed. Shared filesystem access remains a limitation of fresh conversation contexts; replacement reviewers were explicitly barred from other reports, memory/history and root supplements and reported respecting those boundaries.

## S01 — Define a concrete learning task and a stopping rule

**Original evidence:** U1, Z1 (Major), O3 (Major selection diagnosability), T5 (Major maintenance stop rule); also owner questions in D. See the [UX](raw_comprehension.md), [contrarian](raw_zoom_out.md), [operations](raw_codebase_details.md) and [maintenance](raw_structural.md) reports.

“Comparison is useful” does not show why filtering or expansion improves a particular confusion. Existing `RichMarkdownRenderer.tsx:237–261,384–421,657–670` already supplies native tables and disclosures. Select the contrast, the relationship the learner should explain afterward, the local operation, the ordinary-table baseline, and what result would stop expansion. Record objective eligibility and outcome facts without collecting chain-of-thought or presenting model reasons as verified explanations.

**Opposing case retained:** a prototype can discover value and can prove lifecycle engineering even if product value fails. That engineering result must remain separate from the decision to roll out interaction. The brief proposes a comparison task definition process; it does not choose the learner task on the owner's behalf.

**Stage/disposition:** open concept choice C1; exact routing rules and scoring rubric become draft/evaluation work. No learner experiment is authorized now.

## S02 — Choose placement and the actual support matrix

**Original evidence:** U2 (conditional Major), Z3, M3, M4 and T3 (Major). See [UX](raw_comprehension.md), [contrarian](raw_zoom_out.md), [migration](raw_implementation_readiness.md) and [maintenance](raw_structural.md).

Home uses `LessonUnits` only for text equal to the whole message (`ChatMessageList.tsx:1243–1260`). Little Aven has a separate rendering branch (`QuizFollowupTabBody.tsx:584–625`). Chronological interleaving and preserving the intact whole-answer lesson route are distinct commitments. A supplemental comparison beside/after intact text is the smaller candidate. If interleaving is essential, its span/receipt redesign must be explicit.

U2 additionally challenges a principal visual comparison while speech teaches companion prose: intact receipts alone do not create a coherent listen–inspect–ask–return experience. This remains conditional on including audio-led/guided modes. Reviewers did not decide whether those modes belong in the first slice.

**Source correction:** the historical gap analysis's “Interactive false” statement is not current implementation evidence. M4 checked current defaults (`runtime_settings.py:41–51`), policy (`learning_mode.py:12–29`), session capability derivation (`sessions.py:83–107`) and Home gating (`ChatWorkspace.tsx:387–392`). Quiet and Interactive can currently be explicitly available, conditional on store/narration/grounded-anchor support; S-VOICE remains unmeasured. Current availability does not establish Generative UI support or acoustic qualification. The Synthesizer independently confirmed defaults and the policy correction.

**Opposing case retained:** arbitrary interleaving offers expressiveness and a shared renderer reduces divergence; neither removes source/lesson ownership or distinct store and surface admission.

**Stage/disposition:** open concept choices C2/C3. Draft the exact surface × mode × capability × store eligibility, with independent generated-UI disablement preserving current mode authorization, checkpoints, ordinary autoplay and silent restoration. No prior Explainer approval transfers.

## S03 — Bound new teaching claims and semantic evidence

**Original evidence:** D4 and U4 (Major). See [architecture/economics](raw_design_critic.md) and [UX](raw_comprehension.md).

An authorized source ID establishes access and lineage; it does not prove that each cell is supported, that aligned cells are equally evidenced, or that the comparison stays inside the active teaching scope. Lesson constraints are prompts, and `lu1` names raw-text spans rather than a semantic permission system.

Choose whether the first comparison re-expresses established answer/source material or can introduce an explicitly requested contrast/new explanatory material. Distinguish source statements, teaching synthesis and illustrative examples; retain qualifications and meaningful assertion-to-evidence relations where needed.

**Opposing case retained:** mandatory per-cell citations can overwhelm ordinary comparisons and schemas cannot prove entailment. The requirement is proportionate semantic evidence and evaluation, not a new automated truth checker.

**Stage/disposition:** open concept choice C5; precise evidence granularity belongs in the draft, factual quality in later authorized evaluation. Schema acceptance must not be labeled factual verification.

## S04 — Make row-focus follow-up behavior explicit

**Original evidence:** U3 (Major), with the packet's existing context-memory gap. See [UX](raw_comprehension.md).

Disposable local focus is useful, but “Why?” after filtering a row is ambiguous if the subsequent turn receives no selected context. At explicit submission, a bounded immutable capture could include the originating block/revision, approved row/subject IDs and readable labels alongside retained learner text, resolved through existing authenticated conversation/source preparation.

**Opposing case retained:** ordinary explicit questions suffice for a smaller slice. If contextual row questions are deferred, the product must say so; local focus is not automatically understood. No model request or durable record is needed for every hover/filter.

**Stage/disposition:** open concept choice C4; exact submission fields and stale-source rechecks are draft work. This does not justify a generic action endpoint.

## S05 — Validate every public representation of the attempt

**Original evidence:** D1 (Major). See [architecture/economics](raw_design_critic.md).

`tool_dispatch.py:192–243` publishes public `tool_call` arguments before dispatch-time argument rejection. Validating only the accepted `ui_part` result leaves attempted/extra/oversized data in invocation traces and canonical events. Existing `ToolEventProjection` and separate public result data provide a reuse path.

The architectural invariant should cover raw-argument handling, approved previews, invocation projection, accepted result and bounded failure responses. Rejected payloads must not be echoed into public diagnostics.

**Opposing case retained:** no initial backend action reduces mutation risk; it does not bound data publication. Exact projection adapters can wait for drafting.

**Stage/disposition:** open draft requirement D1, proposed for the brief. This finding does not reject the concept.

## S06 — Bound the whole attempt, not only accepted parts

**Original evidence:** D2 and T4 (Major). See [architecture/economics](raw_design_critic.md) and [maintenance](raw_structural.md).

The proposed 16 KiB/part, three-part and 48 KiB/answer ceilings constrain final acceptance only. Growing-prefix drafts, attempted calls, repairs, parallel reservations, rejected data, provider argument accumulation, durable-event volume and replay work need an accountable owner and bounds. Existing question throttling and turn/token ceilings are useful but do not establish this full contract.

A normal tool round can add another model completion and keep tool arguments in model context. “No extra UI-selection model” must not imply “no additional model cost.” Coalesce previews, stop repeated invalid attempts and fall back to text within a bounded presentation budget.

**Opposing case retained:** no invented traffic forecast, complete capacity plan or elaborate quota service is needed for one component. Reuse existing ceilings and add missing controls. Numerical limits remain unmeasured proposals.

**Stage/disposition:** open owner budget tolerance C6 and draft requirement D2; measure total rounds, tokens/quality labels, retries, rejected/durable bytes and time to useful content later.

## S07 — Make durable reconstruction complete and bounded

**Original evidence:** D3, O2, M2 and T3 (Major). See [architecture/economics](raw_design_critic.md), [operations](raw_codebase_details.md), [migration](raw_implementation_readiness.md) and [maintenance](raw_structural.md).

The journal is authoritative, but current SQLite selectors privilege named cards and PocketBase first fetches a tail; the shared 200-event/128 KiB compactor cannot recover an event omitted upstream. A deterministic additive accepted-part projection must preserve legacy message-embedded history as well as canonical turn-linked history.

Completeness must distinguish expected accepted parts from supplied, unavailable or rejected parts; a missing part produces no renderer error. The same authority should support bounded diagnostics. A per-answer byte cap also leaves long-session hydration and per-message query growth unbounded: define a visible window, batching/lazy history policy and explicit on-demand older restoration rather than silently loading every payload.

**Opposing case retained:** avoid a whole-chat pagination rewrite and universal reducer. Consolidate only the shared lifecycle exercised by the first slice; store/surface adapters may differ while meeting the same accepted-ID/order/terminal/fallback/receipt fixtures.

**Stage/disposition:** open history/support choices C3/C6 and draft requirement D3. Decide both-store qualification versus explicit independent gating. No backfill of invented UI, raw-text rewrite or journal deletion is justified.

## S08 — Choose old-reader, rollback and retirement guarantees

**Original evidence:** M1 and T2 (Major). See [migration](raw_implementation_readiness.md) and [maintenance](raw_structural.md).

Recognized events can accept unknown metadata while old segment extractors fold the new result into process trace. Wire validity is weaker than semantic readability. Companion prose is not yet guaranteed to contain every accepted cell or caveat, and a removed version's fallback generator cannot guarantee complete future recovery.

Choose supported-predecessor complete text or an enforced minimum reader/rollback floor. Reader-first deployment, later producer enablement, mixed/open older tabs, in-flight turns, producer disablement and historical readability all need a plan. For retirement, consider retaining a deterministic accepted text projection or a stable version-independent semantic fallback; either derives from accepted data and does not create a competing conversation history.

**Opposing case retained:** retaining one renderer may be cheap and extra fallback storage adds consistency obligations. There is no consensus that text must be copied into raw lesson text. Doing that after spans are established would itself change lesson identity. Complete readability and permanent historical interactivity are different product promises.

**Stage/disposition:** open owner choice C7. Draft version retention, fallback encoding, deployment and rollback proof before implementation. No migration engine or particular storage layout is selected.

## S09 — Keep contract ownership directional and the native scope small

**Original evidence:** T1/T5 (Major), Z2 (Nit) and Z4 (ungraded reuse conclusion). See [maintenance](raw_structural.md) and [contrarian](raw_zoom_out.md).

One backend-owned serializable semantic schema, generated types/model schema, a dedicated tool, a static renderer mapping and bounded projection can serve the first comparison. Frontend bindings and surface host policy should not become a second authorization registry. Existing contract generation establishes direction; it is not already a general component-catalog generator.

OpenUI supplies real library, prompt, composition and partial-parser facilities. CopilotKit supplies useful controlled-tool registration/lifecycle patterns, but its hook requires its context. Neither resolves DeepTutor history, lesson identities or action authority. Reconsider dependencies for measured maintenance cost as well as concrete composition/interoperability needs.

**Opposing case retained:** colocation can reduce drift; premature universal reducers/generators can create debt. Native expansion can also recreate the language being deferred. Reconsider before adding arbitrary nesting, expressions, bindings, multiple formats or generic action dispatch.

**Stage/disposition:** open architecture/stop-rule choice C8, with minimal draft structure D4. Native-first remains conditional; Z4 is a reuse conclusion, not a graded defect.

## S10 — Diagnose selection, delivery and cost with trustworthy boundaries

**Original evidence:** O1/O3/O4 (Major). See [operations](raw_codebase_details.md).

Use existing logging and stable identities to distinguish proposed, rejected, accepted, durable, projected, rendered, fallback, cancelled and stale-discarded outcomes. Capture objective catalog/policy version and eligibility facts; an absent component can mean deliberate text, no eligibility, rejection or failed rendering. Browser receipts remain untrusted operational observations and never establish mastery.

Define separate clocks for user request to useful text, attempt to acceptance, usable browser event to view, and reload to restored view/fallback; live publication and durable storage are different stages. Label tokens/cost as provider-reported, estimated or unknown, identifying retries and cancelled work where observable.

**Opposing case retained:** no new telemetry platform or model-authored rationale is necessary. Keep bounded redacted error categories, access-controlled correlation, sampling/retention choices, and avoid private content/high-cardinality metric labels.

**Stage/disposition:** open draft requirement D5 and evaluation-data retention choice C9. The frozen 100 ms p95 rendering target and 18/20 representation sample are proposed targets, not results or proof of learning.

## S11 — Preserve information without default duplication

**Original evidence:** U5 (Nit). See [UX](raw_comprehension.md).

Complete accepted data, companion text and an accessible alternative do not require displaying three full copies at once. Choose one default view. At narrow widths, test paired dimensions rather than assuming subject-by-subject stacking preserves the contrast. Check locating a difference and qualification as well as overflow, zoom, keyboard and screen-reader reachability.

**Opposing case retained:** progressive disclosure already permits this; no final layout has selected duplication.

**Stage/disposition:** open draft/prototype detail D6; no concept blocker or catalog expansion.

## S12 — Separate recovery by failure cause

**Original evidence:** U6 (Nit). See [UX](raw_comprehension.md).

Unavailable renderer, invalid data, expired source, cancelled turn and blocked action require different consequences. Distinguish reading saved text, asking another explanation, recovering a source and authorized regeneration. A retry must identify the operation and preserve retained question/lesson position. Developers need bounded structured diagnostics; learner copy needs consequence and next action.

**Opposing case retained:** exact copy/codes belong in implementation design and existing fallback principles are useful.

**Stage/disposition:** open draft requirement D7; linked to S08/S10 without upgrading U6's severity.

## Owner and drafting decisions retained

No row below is resolved or accepted by this synthesis.

| ID | Decision | Stage |
| --- | --- | --- |
| C1 | Select one concrete confusion/contrast, useful local operation, native-table baseline, scoring standard and stop rule | Owner concept alignment |
| C2 | Supplemental beside/after intact authoritative text, or interleaving with explicit receipt/span redesign; principal teaching target or support only | Owner concept alignment |
| C3 | Initial surface × mode × capability × store matrix; ordinary Home/Little Aven versus audio-led inclusion; both stores together or independent gating | Owner concept alignment |
| C4 | Capture focused row/subject context only at explicit follow-up, or explicitly defer contextual row questions | Owner concept alignment |
| C5 | Re-expression versus explicitly requested new teaching material; source statements/synthesis/illustration and proportionate evidence | Owner concept alignment |
| C6 | Incremental latency/token/resource tolerance and bounded initial history hydration versus immediate historical interactivity | Owner preference, then draft ceilings |
| C7 | Complete historical readability versus permanent interactivity; supported predecessor readers or minimum reader; rollback/retirement promise | Owner concept alignment |
| C8 | Backend semantic contract authority, small renderer bindings, and stop/reconsideration triggers before custom composition growth | Owner concept alignment |
| C9 | Future evaluation record retention/access; diagnostic supportability without general learner-content collection | Owner policy choice, then draft |
| D1–D7 | Public event projection; full resource lifecycle; bounded complete legacy-safe history projection; minimal generated contract boundary; redacted diagnostics/clocks; accessible density; cause-specific recovery | Formal draft before implementation where applicable |

## Complete finding-to-synthesis and disposition map

Prefixes identify native reports: D = design_critic; O = codebase_details; U = comprehension; Z = zoom_out; M = implementation_readiness; T = structural. Original numbering and severity are retained. Every disposition means carried forward as open; none means resolved, approved or implemented.

| Raw item | Original severity | Synthesis | Proposed disposition / original stage distinction |
| --- | --- | --- | --- |
| D1 | Major | S05 | D1: public-boundary invariant proposed; exact adapter in draft |
| D2 | Major | S06 | C6/D2: full attempt budget; numerical/capacity detail later |
| D3 | Major | S07 | C6/D3: bounded hydration before scalable reopening claim |
| D4 | Major | S03 | C5: teaching scope now; evidence schema in draft |
| O1 | Major | S10 | D5/C9: diagnostic commitment now; delivery/retention in draft |
| O2 | Major | S07 | D3: completeness with G2 projection before implementation |
| O3 | Major | S01, S10 | C1/D5: inspectable eligibility/outcomes; exact policy later |
| O4 | Major | S10 | D5: clocks/quality labels in draft and later instrumentation |
| U1 | Major | S01 | C1: concrete learning task before implementation approval |
| U2 | Major, conditional on audio-led/guided inclusion | S02 | C2/C3: conditional listen–inspect–ask–return requirement; not universal blocker |
| U3 | Major | S04 | C4: support or explicitly defer focused follow-ups; fields later |
| U4 | Major | S03 | C5: semantic evidence rule now; schema/evaluation later |
| U5 | Nit | S11 | D6: default presentation/narrow task acceptance later |
| U6 | Nit | S12, S08, S10 | D7: actionable differentiated recovery in draft |
| Z1 | Major | S01 | C1: specific advantage and explicit stop rule |
| Z2 | Nit | S09 | C8/D4: one immutable component; no general platform prerequisite |
| Z3 | Major | S02 | C2: supplemental/interleaving choice before implementation |
| Z4 | Ungraded reuse conclusion | S09 | Retain conditional native direction and later adoption test; not a graded defect |
| M1 | Major | S08 | C7: older-reader/rollback readability promise now; deployment detail later |
| M2 | Major | S07 | C3/D3: additive canonical/legacy projection and explicit store boundary |
| M3 | Major | S02, S08 | C2/D3: raw text/revision/receipts across settlement and rollback |
| M4 | Major | S02 | C3: current availability correction and independent new-feature support matrix |
| T1 | Major | S09 | C8/D4: backend semantic authority versus renderer/host bindings |
| T2 | Major | S08 | C7: retirement/readability commitment; encoding/migration later |
| T3 | Major | S07, S02 | C3/D3: shared lifecycle contract with minimal qualified adapters |
| T4 | Major | S06 | C6/D2: one accountable full-attempt resource boundary |
| T5 | Major | S01, S09 | C1/C8: reversible experiment and architectural reconsideration trigger |

Coverage: D 4/4; O 4/4; U 6/6; Z 4/4; M 4/4; T 5/5 = 27/27. Duplicate themes are linked, never discarded.

## Surviving strengths and disagreement

The reports retain one runtime/journal, existing lesson/question/progression ownership, strict data-versus-code separation, an immutable first accepted comparison, disposable local view state and no initial backend mutations. These boundaries limit cost while still testing the difficult projection/source lifecycle.

They do not establish that native remains cheapest as the catalog grows. Z4 emphasizes existing upstream catalog/prompt facilities and maintenance as an adoption trigger; T1/T5 warn against recreating them. D3/O2/T3 require bounds and completeness while cautioning against whole-chat rewrites. U4/D4 require semantic support while rejecting universal citation clutter or validator entailment claims. M1/T2 expose durable fallback choices without choosing a storage scheme. U2's audio concern remains conditional, and supplemental placement remains a recommendation rather than an owner decision.

The proposed [concept brief](concepts_brief.md) carries these unresolved alternatives forward. It does not replace the repository's existing Conversational Explainer brief or reopen its settled return policy.

## Evidence limits and continuation verification

The Synthesizer read its installed persona first, then complete EGM Codex/BRAINSTORM instructions; all mandatory documents listed in the reports; all four preserved reports and both full replacement native returns; the manifest and continuation receipt. Packet ranges: working hypothesis 1–65; investigation README 1–48; readiness 1–78; upstream comparison 1–132; architecture 1–155; verification/roadmap 1–106. Additional complete reads: AGENTS 1–158, AGENT 1–32, CODEX 1–8, spec README 1–150, previous brief 1–193, amendments 1–57, gap analysis 1–48, mission 1–910.

Independent narrow checks confirmed branch/HEAD, public tool-call publication before argument rejection (`tool_dispatch.py:190–245`), Home whole-message lesson guard (`ChatMessageList.tsx:1238–1262`), preview budgets/card keys (`event_preview.py:10–65`), and current mode defaults/policy correction. Other exact source findings rely on the named native reviewers' scoped reads, not a new whole-repository audit.

Some bounded read calls yielded delayed sessions; combined outputs truncated and were reread individually, including the mission's final tail. No mandatory Synthesizer read remains incomplete. Reviewer-specific Windows failures, wildcard errors, truncated searches, optional missing upstream files and source-revision limitations remain in the raw reports. The four original report hashes matched the continuation receipt after reading. CopilotKit's scratch tree lacks Git metadata for some lenses; no uniform independent byte-to-revision qualification or live upstream update review is claimed.

Root's `learning-strategy-research.md`, `upstream-capability-addendum.md` and `mission-traceability.md` were outside the frozen packet. Their contents were not supplied to reviewers or the resumed Synthesizer and are not reviewed evidence or reviewer consensus here. No app execution/import, dependency action, browser/model/audio/learner experiment, test/build, commit or push was performed. Only artifact documentation was written.
