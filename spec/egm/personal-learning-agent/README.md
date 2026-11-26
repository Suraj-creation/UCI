# Personal learning agent: design package

| Field | Value |
| --- | --- |
| Purpose | The target architecture for AVEN's personal learning agent, the first slice worth building, and the evidence behind both. It answers the assignment in `research/research/aven/personal-agent-architecture-claude-handoff.md`. |
| Status | **Reviewed design. S1 gate decisions approved by the owner on 2026-11-26** ([OWNER_DECISIONS_2026-11-26.md](./OWNER_DECISIONS_2026-11-26.md)). S1 implementation is authorized against FIRST_SLICE.md. Later-slice decisions remain open. **The owner's approved [continuation brief](./S1_CONTINUATION_PROMPT_2026-11-26.md) (2026-11-26) is applied**: OD-5 purge, account-wide OD-17, OD-2 bounded retry, the D-6 pilot protocol with its one-adult canary, and AC-64 to AC-67 are reconciled into the owner record, FIRST_SLICE.md and ARCHITECTURE.md. |
| Handoff commit | `d5c45ac9847825fe6f66d95a0bcca4561b3591bd` (branch `work`), which added the handoff document |
| Code revision analysed | `d5c45ac`, whose code is identical to `b63d235e9a123eac245c2dc1d472c529c7dd600f`. Every `path:line` citation refers to that code. |
| Audit base | `e796dd104a07920a41fd212573d62e6f6730cd59` (`research/research/aven/backend-architecture-current-state-2026-11-25.md`) |
| Date | 2026-11-25 |

## Reading order

1. [ARCHITECTURE.md](./ARCHITECTURE.md) §0: what AVEN can do today, at which evidence level, and the first slice.
2. [ARCHITECTURE.md](./ARCHITECTURE.md) §16: the owner decisions register.
3. [FIRST_SLICE.md](./FIRST_SLICE.md): the implementable plan for S1.
4. [REVIEW_DISPOSITIONS.md](./REVIEW_DISPOSITIONS.md): what the independent review found and how each finding was handled.
5. The rest of [ARCHITECTURE.md](./ARCHITECTURE.md), by domain (§5 to §12), then [EVIDENCE_MATRIX.md](./EVIDENCE_MATRIX.md) and [BRANCH_RECONCILIATION.md](./BRANCH_RECONCILIATION.md) as references.

## Files

| File | What it is |
| --- | --- |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | The primary proposal: current and target maps, three candidate designs with a scored recommendation (Design A), all eight handoff domains, lifecycles, the data-ownership matrix, migration, owner decisions OD-1 to OD-23, and the slice programme S1 to S6. |
| [FIRST_SLICE.md](./FIRST_SLICE.md) | The S1 "Verified later check" specification: journey, entry and exit gates, owned files, schema v3 DDL and migration, API, controls, recovery, observability, AC-1 to AC-67 (plus AC-3P), rollback, student barrier, tasks T1 to T18, and the architect's answers to its questions. |
| [EVIDENCE_MATRIX.md](./EVIDENCE_MATRIX.md) | Merged comparative-study matrix: patterns P1 onward from AionUi, OpenDots, OpenDuet, OpenFuse and Superbot, with upstream verification, AVEN's current state and a decision per pattern, plus counterexamples under AVEN rules. |
| [BRANCH_RECONCILIATION.md](./BRANCH_RECONCILIATION.md) | Each material claim where the older audit, the branch head, the status documents, the pilots or the closed evaluation disagree, with a verdict and evidence level. |
| [OWNER_DECISIONS_2026-11-26.md](./OWNER_DECISIONS_2026-11-26.md) | The owner's S1 gate decisions, including the OD-5 rule that erasure takes priority over the rollback copy |
| [REVIEW_DISPOSITIONS.md](./REVIEW_DISPOSITIONS.md) | One row per review finding (48): disposition, the change made and where, or the rejection evidence, plus residual risks. |
| [research/R1-studies-aionui-opendots-openduet.md](./research/R1-studies-aionui-opendots-openduet.md) | Study analysis of AionUi, OpenDots and OpenDuet (rows E1 to E24). |
| [research/R2-studies-openfuse-superbot.md](./research/R2-studies-openfuse-superbot.md) | Study analysis of OpenFuse and Superbot (rows F1 to F24). |
| [research/R3-runtime-reconstruction.md](./research/R3-runtime-reconstruction.md) | Reconstruction of AVEN's runtime: turns, cron, leases, recovery, with synthetic probes. |
| [research/R4-learning-evidence-path.md](./research/R4-learning-evidence-path.md) | How learner evidence flows through Mastery, Practice, offers and guided review, and where it breaks. |
| [research/R5-coworker-work-path-and-reconciliation.md](./research/R5-coworker-work-path-and-reconciliation.md) | The Coworker and study-review work path, deployment profile and test baseline (847 pytest, 622 vitest passed). |
| [research/R6-prior-programme-decisions.md](./research/R6-prior-programme-decisions.md) | Prior owner-approved decisions, the seventeen non-negotiables (§4a) and the canonical vocabulary (§5). |
| [research/R7-completeness-critic.md](./research/R7-completeness-critic.md) | Completeness critique of R1 to R6. Its corrections (tests do run; Study Suggestions does not need one worker) override earlier research. |
| [research/R8-gap-fill.md](./research/R8-gap-fill.md) | Gap fill on memory correction, branch abandonment, source deletion and turn recovery. |
| [reviews/REVIEW-evidence-fidelity.md](./reviews/REVIEW-evidence-fidelity.md) | Independent review of citations, evidence tags and evidence levels (EVIDENCE-1 to EVIDENCE-12). |
| [reviews/REVIEW-systems-correctness.md](./reviews/REVIEW-systems-correctness.md) | Independent review of concurrency, recovery, migration and security (SYSTEMS-1 to SYSTEMS-20), with probes. |
| [reviews/REVIEW-learning-product-privacy.md](./reviews/REVIEW-learning-product-privacy.md) | Independent review of learning validity, product journeys, consent and privacy (LEARNING-1 to LEARNING-16). |

## The first-slice decision

S1 turns the delayed check of guided review into a native Practice re-attempt of the pinned question, for adult pilot members who accept a Practice-sourced Study Suggestion. Practice grades and records the attempt with origin, aid, reference-access and exposure provenance, and an outcome link ties it to the offer and the review. The attempt is recorded as delayed retrieval after review, not as unaided performance. S1 also adds an opt-in in-app due notice and repairs the study-review executor (lease renewal, restart closure under a store lock, timeout handling, a per-member access recheck and a spend ceiling), while adding no student access, external delivery, new parent state or model call.

## Owner decisions that blocked implementation

Gate G1 ([ARCHITECTURE.md §12.8](./ARCHITECTURE.md)) needed these decisions. All were **approved on 2026-11-26** with the recommended defaults, and OD-14 was added, see [OWNER_DECISIONS_2026-11-26.md](./OWNER_DECISIONS_2026-11-26.md):

| Decision | Subject |
| --- | --- |
| OD-1 | Study-review store as a closed domain, WAL and FULL, folded in S2 |
| OD-2 | Owner-hosted model-only executor tier, and stop confirmed as `fenced_no_effect` for timeouts and process death |
| OD-3 | Guided check recorded through Practice with provenance, classified as delayed retrieval, never independent |
| OD-5 | Retention of outcome links, the pre-upgrade copy and backups; keyed log hash |
| OD-6 | Opt-in in-app due notice, one per account per workspace per day |
| OD-7 | `cron` unmounted for Coworker sends and learning-policy accounts; their existing jobs skipped |
| OD-17 | The S1 reserved-token ceiling value (per account across enrolled workspaces, clarified 2026-11-26) |
| OD-20 | Approval of S1 and of FIRST_SLICE.md as the plan |
| OD-21 | Whether S3-D2 binds closed domains, which allows the in-place v2 → v3 upgrade with restore fencing |
| OD-22 | Pilot adult attestation and refusal of a recorded age below 18 |
| OD-14 | Offers stay a derived per-workspace suggestion store outside the canonical domain |

The other decisions (OD-4, OD-8 to OD-16, OD-18, OD-19, OD-23) gate later slices.

## How to resume

1. **Owner approval.** The owner reviews this package and records the G1 decisions above, starting with OD-20. A rejected or changed decision goes back to the architect, who revises ARCHITECTURE.md and FIRST_SLICE.md together.
2. **Implementation.** After approval, implement [FIRST_SLICE.md](./FIRST_SLICE.md) tasks T1 to T18 through the repository's implementation phase ([WORKFLOW.md](../../../WORKFLOW.md)). Each task runs test-first, uses focused test runs with a fresh `DEEPTUTOR_HOME`, passes `python scripts/check_architecture.py`, and updates the contracts in T16.
3. **Independent review.** A separate review phase checks the implementation against FIRST_SLICE.md §3.2 (exit gate G2) and §10.3, then hands the results to the owner before the pilot opens.
