# Expanded mission: requirement-to-evidence map

Date: 2026-11-03 (Asia/Calcutta). This map distinguishes researched proposals, actual independent critique, and future design or implementation evidence. It is not a checklist declaring the architecture approved.

The original six-document investigation is the frozen review input. Its unchanged content hashes are in [review-input-hashes.json](review-input-hashes.json). The prior Conversational Explainer brief and owner amendments are contextual evidence with separate hashes; their approval history is not transferred to Generative UI.

Returned evidence is collected in the [native manifest](review_manifest.md), [synthesis and finding dispositions](synthesis.md), and [proposed concepts brief](concepts_brief.md). The complete original responses remain in the six linked raw reports; their objections are not marked resolved.

## Requested deliverables

| Mission item | Evidence / proposal | Status and remaining gate |
| --- | --- | --- |
| 1. Refined vision and problem | Original working hypothesis; proposed reviewed concepts brief; [learning strategy](learning-strategy-research.md), Product purpose | The long-term ambition is distinct from the first comparison. Owner alignment is still required after review. No outcome benefit has been demonstrated. |
| 2. Explanation, interaction, orchestration | [Learning strategy](learning-strategy-research.md), Three distinct responsibilities | Explicit research proposal. These are logical responsibilities inside current infrastructure, not three new runtime services. Supplement was not in the frozen reviewer packet. |
| 3. OpenUI capabilities/limits | Original upstream comparison plus [capability addendum](upstream-capability-addendum.md) | Pinned source and current official API evidence; compatibility and quality in DeepTutor remain untested. |
| 4. CopilotKit capabilities/limits | Original upstream comparison plus state/tool/HITL/interrupt matrix in [capability addendum](upstream-capability-addendum.md) | Native pattern reuse distinguished from provider/runtime adoption. Backend-dependent state streaming explicitly qualified. |
| 5. Controlled, declarative, open-ended options | Original upstream comparison and architecture proposal; addendum matrix | Comparative research, including application-owned requirements. No framework installation or trial. |
| 6. Capability and authority levels | [Learning strategy](learning-strategy-research.md), Graduated capability model | Levels 0–3 proposed with a constant authority ceiling. Levels 2/3 remain deferred, not prebuilt protocol abstractions. |
| 7. Representation selection | [Learning strategy](learning-strategy-research.md), Inspectable selection policy and learning-need matrix | Deterministic eligibility around a model's semantic choice; rationale is diagnostic, not proof of suitability. Needs expert/model evaluation later. |
| 8. Clarity/hierarchy/disclosure | Original architecture ownership/surface matrix and [learning strategy](learning-strategy-research.md), Presentation | Essential text available without mandatory simultaneous duplication; preserve focus/reading position and clear return. Browser/a11y outcomes unverified. |
| 9. Catalog and schemas | Original architecture proposal, Initial catalog | One comparison is the current candidate; chart/evidence/question adapters are future proposals. Final schema and generated contract require a later approved design. |
| 10. Message, streaming, persistence | Original architecture proposal, Accepted UI part / Transport / Persistence | Canonical journal remains authoritative. Detailed read projection, ordering/revision, early publication, and store compatibility decisions are not resolved merely by the brainstorm. |
| 11. Grounding/provenance | Original codebase readiness and architecture lesson-compatibility section; native source checks during review | Whole-answer lesson span/receipt behavior is a verified constraint. No synthetic `lu1` mapping or proof that schema-valid claims are true. |
| 12. Interaction authority | Original action model plus seven categories in [learning strategy](learning-strategy-research.md) | Local inspection, conversation, response, navigation, progression, mutation, external action remain distinct. First slice excludes backend mutations. |
| 13. Threat model | Original architecture security table and review findings | Server and client boundaries, private data, unapproved actions, partial output, replay and isolation analyzed. This is not a security test result. |
| 14. Framework/integration costs | Original comparison, manifest/peer evidence, addendum | Reuse/adaptation costs separated from ecosystem branding. New compiled dependency graph and runtime tests not performed. |
| 15. Recommendation and rejected alternatives | Original hypothesis alternatives, reviewer synthesis, proposed concepts brief | Preserve counterarguments and dissent; reviewed recommendation still requires owner decision. |
| 16. Implementation/acceptance roadmap | Original verification-and-roadmap and reviewed brief staging | Candidate sequence only. This milestone authorizes no prototype, application edit, package installation, flag change, deployment, commit or push. |
| 17. Evaluation framework | Original acceptance cases plus [learning strategy](learning-strategy-research.md), Research evidence and reconsideration | Deterministic software, accessibility, expert/model, and learner evidence separated. No learner experiment is authorized; small sample thresholds are proposed screening criteria, not reliability guarantees. |
| 18. Risks and owner decisions | Actual reviewer synthesis and disposition records; original G1–G8 | Review completion is separate from resolving findings and approving a design. Open decisions remain explicit. |
| 19. Traceability | This document and raw-finding-to-synthesis traceability | Requirement coverage is research-stage coverage, not implementation completion. |
| 20. Actual EGM review/resolution | Native reviewer manifest, complete raw returns/read receipts, synthesis, and proposed brief | Only returned completed reviews count. Resolution records must distinguish recommendations awaiting owner action from applied/approved fixes. |

## Current evidence boundaries

- Repository baseline was rechecked: branch `explainer`, commit `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`.
- Native fresh contexts and installed BRAINSTORM personas were used; role names do not imply that a formal implementation-readiness audit has passed.
- Six lenses returned complete reports. Four originals survived an interruption unchanged; only the two missing reports were retried once in fresh contexts. The [continuation receipt](continuation-receipt.json) and manifest preserve both interrupted and successful native task identities. There are 27 numbered raw findings: 23 Major (one conditional), 3 Nit, and 1 ungraded conclusion; no concept-stage Blocker was reported. These are raw counts before deduplication, not a readiness score.
- Four host slots require at most two reviewers beside the root and Synthesizer. Lenses do not receive other reviewers' findings. Scheduling constraints are recorded rather than claiming all six ran simultaneously.
- Root supplementary research was kept outside the reviewer packet. It may inform subsequent owner discussion but is not represented as independent Goldfish consensus.
- The [migration report, finding 4](raw_implementation_readiness.md) corrects the older Interactive availability note using current source. Quiet and Interactive are enabled in defaults but remain capability/store-gated; availability is explicitly separate from acoustic qualification and Generative UI support. Root independently checked the cited defaults, policy, capabilities endpoint and Home gates. Historical documents were preserved.
- Existing code/source evidence remains static. No model integration call, app execution, build, browser/a11y qualification, voice test, or learner experiment is part of this milestone.
- Final verification checks document/link integrity, actual native completion evidence, artifact hashes, frozen inputs, Git HEAD/index/tracked diff, and the exact documentation-only output scope. Such checks do not validate a future generated UI implementation.
