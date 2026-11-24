# AVEN Architecture Continuation Handoff

## 1 Mission for the next session

You are continuing the existing AVEN persistent personal agent architecture and formal specification effort inside DeepTutor / The Inevitable. Act as a principal software architect and rigorous systems/security/reliability reviewer. Preserve the established product direction, owner decisions, exact approvals and evidence history.

The objective is to finish one coherent, independently reviewable, implementation-ready specification through the installed Elephant Goldfish Method, then prepare for implementation that is explicitly authorized at the appropriate stage. Do not restart conceptual architecture, treat a documentation check as a working capability, or jump into application/database development.

The immediate stopping point is important: a new bounded Technical Plan continuation has been drafted, validated and presented for review, but has NOT received clear owner approval. The latest request was to prepare a comprehensive handoff for a new session. That request, and the earlier word “resume,” do not approve the pending section. First verify the exact candidate, then resolve its existing section-approval gate before advancing its formal-design workflow.

This handoff is a navigation and continuity aid. The actual specification, exact decision receipts and validation artifacts govern. Reinspect the repository rather than assuming this snapshot is still current. Do not silently repair discrepancies or change older records to make the history appear consistent.

## 2 Working directory branch and repository identity

Use this worktree for every repository command and edit:

`C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`

Verified branch: `work`.

Verified HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

Short HEAD: `410c82902`.

The checkout reports `work...uci/work [ahead 12]`. This is comparison with the locally recorded tracking ref, not a fresh remote-state claim. No remote fetch, push, branch change, staging, commit or history rewrite was performed in this continuation.

The session's original parent working directory was `C:/Users/Govin/Desktop/deeptutor`. That parent is not itself a Git repository. Always set the command working directory to `DeepTutor-work` or use `git -C` explicitly.

The separate checkout at `C:/Users/Govin/Desktop/deeptutor/DeepTutor` is unrelated to this AVEN specification work. Its inspected branch was `teaching-environment`, HEAD `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`. An independent Generative UI / teaching-environment track has also been described with `openui`; do not conflate any of those names with the AVEN `work` branch. Do not modify that checkout, merge tracks, revert its changes or attribute its activity to this session. Read-only metadata checks observed concurrent status changes there at several checkpoints, while branch/HEAD/index comparisons remained unchanged. Those observations are not a full content audit or proof that other work stopped.

At handoff reconnaissance, `DeepTutor-work` had nine modified tracked files and 55 untracked files, with no staged changes. The nine modified tracked paths were:

- `spec/egm/design_draft.md`
- `spec/egm/persistent-personal-agent/README.md`
- `spec/egm/persistent-personal-agent/acceptance_plan.md`
- `spec/egm/persistent-personal-agent/concepts_brief.md`
- `spec/egm/persistent-personal-agent/drafting/owner_decisions.md`
- `spec/egm/persistent-personal-agent/execution_and_security.md`
- `spec/egm/persistent-personal-agent/requirements_traceability.md`
- `spec/egm/persistent-personal-agent/workflow_state.md`
- `spec/egm/persistent-personal-agent/working_hypothesis.md`

The new handoff and its verification add further untracked documentation files. Later decisions, reviews/provenance, validations and recovery records include untracked working-tree artifacts. Their existence or owner approval does not mean they are committed or protected by the current HEAD. Preserve them. Do not clean/reset/stash/delete them or stage/commit them without explicit authorization.

## 3 Required local instructions and actual EGM workflow

Read repository instructions first: `AGENTS.md`, `AGENT.md`, `CODEX.md` and relevant guidance in `CLAUDE.md`. Read `spec/README.md` before exploring implementation seams; `spec/` is the repository's contract map.

The active formal-drafting skill is:

`C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-draft/SKILL.md`

Its independently checked SHA256 is:

`1718eab3546b0888ef58dcca20c0143cd431a6645da8c6f633840d617b0fb621`

This matched the earlier drafting checkpoints. Verify it again and report any change. The cache directory name alone is not proof of unchanged instructions.

Read the supporting files at their actual locations:

- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md`
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/execution_instructions.md`
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-draft/references/design_doc.md`

The shared execution instructions are under the plugin root's `resources/`, not `skills/egm-draft/resources/`. Do not stop because the latter nonexistent path fails.

Key procedure:

1. Use artifact-first delivery and plain English. Put substantial formal drafting and review material in the repository, then link it.
2. Rule 13 reserves consequential architectural alternatives to the owner. Present mechanisms, trade-offs and failure conditions through one single-select question. Do not silently select a dependency, trust/transaction boundary, public protocol or product promise.
3. Resolve engineering details within approved contracts yourself. Names, formatting and constraints logically required by approved invariants are not reasons to outsource engineering to the owner. A materially different architectural answer returns to Rule 13.
4. Owner decisions and section approvals are separate. A selected direction is not approval of every later mechanism or the complete specification.
5. After writing/updating a formal section in `spec/egm/design_draft.md`, present the installed Section Approval Gate in the same turn, after a visible explanation and file link. Ask one question and stop for the answer.
6. Step 3 is Technical Plan drafting; Step 4 is Alternatives. Earlier sections have their own version-bound approvals. Later reconciliation and decisions supplement their historical snapshots.
7. Step 5 is Detailed Implementation. It requires a detailed unified plan enumerating every file to create/modify/delete, rationale and verification, without leaving impactful choices to the implementer. It has not been started or approved here. It must receive its explicit transition and section approval.
8. Step 6 reconciles the predecessor, handles contradictions/additions, finalizes the design and hands off to `egm-review`. Finalization is not implementation permission.
9. No production implementation files or scratch code inside the source tree during this design workflow. Temporary validation code was kept outside the repository.

The actual review skills are present at:

- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-review/SKILL.md`
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-resolve/SKILL.md`

Read the review workflow when review becomes the next authorized step. Preserve its pipeline/checkpoint requirements. Goldfish reviewers must have actual fresh context and read receipts; never simulate them in the parent conversation or describe a launched review as completed. No new full-design independent/Goldfish review has occurred in this continuation.

The owner earlier explicitly requested an engineering recommendation for D06 placement. That narrow request allowed a recommendation, not default selection or a general waiver of Rule 13. Subsequent choices were explicitly made by the owner. Do not infer permission to decide remaining alternatives yourself.

## 4 Product purpose and invariants to preserve

AVEN is one persistent, proactive personal AI coworker inside UCI. A user delegates an outcome; AVEN accepts bounded responsibility, remembers governed context, coordinates bounded specialist work, executes authorized actions, handles interruption/uncertainty, and returns evidence-backed results.

Preserve all five pillars:

1. Persistent identity and memory.
2. Outcome ownership.
3. Specialist intelligence.
4. Autonomous execution.
5. Trust and human control.

UCI is the sole canonical parent responsibility and lifecycle authority. Conversations are interaction surfaces, not durable parent authorities. Workers, specialists, Task Board projections, memory and linked interfaces cannot independently redefine or complete the parent. A successful tool call or specialist result is evidence to assess, not automatic parent success.

Keep these lifetimes distinct: responsibility; assignment; attempt; action/effect intent; evidence/artifact; opportunity/occurrence; delivery. Logical records do not imply one new service per noun. The ledger, trusted dispatcher and logical learned-memory write owner are distinct roles even where explicitly co-located roles share one process.

The ten parent states are `proposed`, `accepted`, `planning`, `running`, `waiting`, `paused`, `completed`, `partially_completed`, `failed`, and `cancelled`. Use the exact permitted transitions and guards in the corrected concept and execution contract. Do not introduce dispatch/lease/recovery modes as new parent states.

Important semantics:

- `running` means authorized assignment execution remains outstanding within the current revision. It does not prove a living worker, valid lease, available host or useful progress.
- Expose lease/fence, host/dependency observations, last meaningful checkpoint, freshness and unresolved effects separately.
- If no eligible forward or independent work can progress, record `waiting` and the blocker.
- Scope revision while paused preserves pause unless separately authorized, version-bound resume is explicitly supplied. Combined revision-plus-resume still records distinguishable decisions.
- Cancelled work requires explicit reopening authority. Restart, new evidence or a routine trigger cannot supply it.
- Revision cannot erase old spend, reservations, attempts, approvals or uncertain effects.
- Terminal partial/failed closure with uncertainty retains only explicitly bounded maintenance. It cannot silently reopen or change the terminal classification. Retained authority, expiry/revocation, recovery reserve and aggregate limits still apply, including to receipt-processing work.
- Every autonomous mutating effect needs a non-bypassable current-authority check at the actual send boundary. Authentication, cached permissions, a committed intent, approval consumption, a reservation, idempotency or cancellation support cannot replace it.
- A legitimately issued effect can finish after pause/cancel/revocation/lease loss/replacement. Reconcile original action/attempt and reservation. Unknown is not no-effect; never blindly resend.
- Produced, mechanically checked, substantively reviewed, human accepted and delivered are separate dimensions. Do not turn one into another.
- Persistence, recoverability and continuous availability are different promises. Initial availability is host-dependent; no HA, unconditional uptime, RTO or RPO has been approved.

OpenDots, OpenMuse, OpenDuet and potentially the bundled OpenBot supply reference capabilities and lessons. They are not three merged personal agents or proof of AVEN qualification. Read pinned observations and their limits in the source study; do not invent current compatibility or cost superiority.

## 5 Governing primary decisions

All D01-D14 primary directions are recorded at their own limited scopes. Their exact receipts are authoritative. The following is a navigation table, not replacement wording or a claim of implementation:

| Decision | Recorded direction | Receipt under `spec/egm/persistent-personal-agent/drafting/decisions/` |
| --- | --- | --- |
| D01 | Independent atomic canonical responsibility admission, with durable projection intents and idempotent repair | `d01_independent_admission.md` |
| D02 | Host-dependent persistence and recovery; no unconditional continuous availability | `d02_host_dependent_recovery.md` |
| D03 | Dedicated embedded canonical responsibility ledger | `d03_dedicated_embedded_ledger.md` |
| D04 | UCI-native bounded execution as the initial direction; E-B/E-C retained conditionally | `d04_native_bounded_execution.md` |
| D05 | Separately provisioned/operated worker lifetimes | `d05_separately_provisioned_workers.md` |
| D06 | Trusted non-bypassable effect dispatcher within a qualified UCI process | `d06_trusted_uci_dispatcher.md` |
| D07 | Canonical polling for discovery of committed eligible work | `d07_canonical_polling.md` |
| D08 | Separate, linked and separately versioned responsibility API/change stream | `d08_separate_responsibility_interface.md` |
| D09 | Reusable bounded standing admission alongside narrower named grants | `d09_reusable_bounded_standing_admission.md` |
| D10 | Shared-account aggregate ceiling in addition to parent/per-use/grant limits | `d10_shared_account_aggregate_ceiling.md` |
| D11 | One durable scoped logical learned-memory write owner; workers propose | `d11_durable_scoped_memory_write_owner.md` |
| D12 | Record-class lifetimes by purpose/sensitivity, with coordinated correction/deletion | `d12_record_class_lifetimes.md` |
| D13 | Exact-action approval independently qualified for each selected surface and operation | `d13_per_surface_exact_action_approval.md` |
| D14 | Coordinated backup boundary with gating, drain/reconciliation and restore fencing | `d14_coordinated_backup_boundary.md` |

Consequential implications remain mandatory: D01's entire accepted bundle commits before acceptance; projections cannot revoke admission or create authority. D07 reads are not claims. D09 admission is not action permission. D10 reserves all applicable ceilings atomically, preserves unknown consumption and finite recovery reserve, and blocks unbounded/unpriced unsupported dispatch. D11 publication remains separate from the responsibility ledger. D12 does not authorize hidden metadata retention or unsupported external erasure. D13 qualifies neither a brand nor every operation automatically. D14 must coordinate all actual participating stores and preserve current controls and external uncertainty.

## 6 Additional owner decisions recorded during continuation

These follow-ups supplement the primary receipts without editing them:

### D03 mediated ledger access

Receipt: `drafting/decisions/d03_ledger_owner_access.md`.

One qualified ledger-owning UCI process exclusively accesses canonical storage. Other workers submit authenticated scoped commands and polling/discovery queries. They must not directly open/read/write the ledger, including when the owner is unavailable. Durable command disposition, idempotent interrupted-command recovery, exclusive ownership/fencing and scoped inspection remain required.

### D03 SQLite relational engine

Receipt: `drafting/decisions/d03_sqlite_relational_ledger.md`.

SQLite was explicitly selected in the owner-supplied previous handover and was formally recorded here with that provenance. The receipt does not claim independent access to the earlier conversation. LMDB is retained for explicit material-evidence reconsideration, not automatic fallback.

All ten engine obligations remain: relational identities/relationships; constraints and atomic transactions; concurrency isolation; busy/interruption/crash recovery; durability assumptions; access/connection lifecycle; coordinated linked-state backup; D06/D10/D11/D12 preservation; schema/migration/downgrade/integrity behavior; measurable concurrency/effect/crash/restore/stale-authority qualification.

### D06 same-process ledger owner and dispatcher

Receipt: `drafting/decisions/d06_colocated_ledger_dispatcher.md`.

The owner's exact decision was:

> **Same qualified UCI process as the ledger owner.** Keep the roles logically separate; require safe control/send ordering, complete mediation and crash reconciliation. Database transactions must end before network operations.

This places those two roles together. It does not move D05 workers into that process, place the D11 logical memory owner there, pick an executable/supervisor, or qualify containment and send ordering. A separate qualified UCI dispatcher process is retained for explicit reconsideration.

### D03 WAL and FULL durability profile

Receipt: `drafting/decisions/d03_wal_full_profile.md`.

The owner's exact decision was:

> **WAL + FULL synchronization:** supports overlapping reads and writes; requires checkpoint, WAL-file and backup coordination.

The profile is selected for formal design, not activated. Require effective WAL/FULL settings, compatible compiled builds with applicable correctness fixes, bounded readers/checkpoints/WAL growth, original-command busy/error recovery and D14 capture coordination. The durability claim is conditional on a qualified OS/storage stack honoring locking/synchronization with storage intact. Exact build/driver/OS/filesystem and tuning are not yet qualified. Rollback DELETE/EXTRA is retained for explicit reconsideration, not automatic weakening after an error.

### D03 single-host stop-confirmed recovery

Receipt: `drafting/decisions/d03_single_host_stop_confirmed_recovery.md`.

The owner's exact decision was:

> **Single-host, stop-confirmed recovery:** replace the owner only after it is confirmed stopped or effectively fenced. Restore may require operator assistance and reconciliation before execution resumes.

Support one qualified owner host at a time. No automatic cross-host takeover, partition-based reassignment or independent live fencing service is selected. Timeouts, heartbeat loss, expired leases, PID observations and DB locks alone do not prove the complete old-owner stop/fence boundary.

Restore starts closed. Before eligible execution, establish obsolete-authority invalidation and current controls, grants, approval consumption, correction/deletion and effect facts. New generations or owner approval of an old backup cannot reconstruct missing newer evidence. Gaps stay inspectable and blocking. Preserve original identities/reservations/uncertainty and finite recovery limits. Automatic reassignment through an independent live fencing authority is retained, not adopted.

## 7 Exact pending formal section and artifact identities

The formal specification is:

`C:/Users/Govin/Desktop/deeptutor/DeepTutor-work/spec/egm/design_draft.md`

The pending section begins at line 500 in the verified handoff snapshot:

`Technical Plan continuation: canonical identity, transactions and stop-confirmed recovery`

Version: `2026-11-07, candidate 1`.

Approval: **pending**.

Current complete candidate: 113,231 bytes; SHA256:

`8a1c0612436e93e3978b57e64b2c63b94b9966178b3e0a6d435495b6c06fd4a9`

The previous approved complete draft is preserved as the exact first 88,200 bytes. SHA256 of that approved prefix:

`9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`

SHA256 of every appended byte after that prefix, including the two leading newline bytes:

`bfa3ab7ae88689cb8eb7d6c1d3e936a9499b84f088af5dace9aa61752a6468be`

The corrected approved concept is `spec/egm/persistent-personal-agent/concepts_brief.md`, SHA256:

`629839bb0a124b20fda697a9a0d5f8ca9f17ec61ebf90725b8ca2331448dc59c`

The old full-draft hash is no longer the hash of the entire expanded file. It identifies the preserved approved prefix. The current full candidate and new section have their separate hashes. Do not report a discrepancy merely because an older snapshot manifest expects the earlier full file; inspect the controlled append and latest validation. Conversely, do not claim the new section is approved because the prefix was approved.

Verification: `drafting/d03_recovery_validation.json`. It records the prefix length, full and appended identities, 27 passing documentation checks, 318 unchanged protected prior files, explicit remaining bindings and pending Section Approval Gate. The latest handoff verification independently rechecks these identities and preserves the existing evidence.

## 8 Content of the pending canonical section

Read the entire section, not just this description. It is concrete logical-contract progress, while physical schema/wire/enforcement bindings remain open.

It defines `S` as trusted authenticated account/workspace scope. Model/request fields cannot establish it. Shared account/resource accounting needs a separate trusted payer/resource binding and does not grant cross-workspace visibility. Identity keys are non-null; scoped/composite references must bind the correct parent/version. Effective relational constraints do not substitute for authorization.

The logical records cover:

1. Owner incarnation and exclusive/recovery evidence.
2. Canonical responsibility and current versions/state.
3. Immutable accepted scope revision.
4. Scoped command and durable disposition.
5. Parent transition/control history.
6. Bounded assignment and dependencies.
7. Attempt/current claim/fence and backend/session/turn links.
8. Versioned action and durable effect intent.
9. Exact-action approval and one-time consumption.
10. Allowance/reservation/original settlement.
11. Opportunity/occurrence and admission correlation.
12. Evidence/artifact version, integrity/provenance/assurance/access reference.
13. Projection/delivery obligation with stable subject identity.
14. Logical memory publication obligation.
15. Governance/dependency/recovery evidence.

A key reviewed detail is idempotency: logical command identity is `(S, command_id)`, with immutable principal and payload/precondition bindings. A new caller session, worker or process cannot create another idempotency namespace for the same scoped request. D01 admission additionally preserves owner/workspace/request identity even if the transport command wrapper changes. Duplicate inspection still requires current authorization; replay is not a fresh action grant.

The eleven required atomic command bundles are:

1. Initial admission: complete accepted canonical bundle plus disposition and projection intents before acceptance.
2. Lifecycle control: guarded state/control changes, incompatible-authority invalidation, history and disposition.
3. Scope revision: immutable new scope, expected versions and distinct resume/reopening authority.
4. Assignment claim/replacement: one current claim/fence and linked attempt/incarnation without erased old uncertainty/spend.
5. Checkpoint/result acceptance: current attempt/scope/fence and integrity/provenance/disposition.
6. Resource reservation: parent/per-use/grant/account limits reserved together under trustworthy finite bounds.
7. Dispatch preparation: current action/control/preconditions, reservation, required approval consumption, durable intent/authorization disposition.
8. Receipt/settlement: original action/attempt correlation, certainty and idempotent settlement without refunding unknown spend.
9. Proactive admission: current grant, supported occurrence identity and the original atomic admission bundle.
10. Projection/delivery disposition: stable subject/audience/replay identity without regenerating work.
11. Terminal assessment: controller authority, current completion/closure predicates, history and disposition.

It preserves the existing ten-state relation, expected-version semantics, paused revision behavior, cancelled reopening requirement and distinction between controller authority and worker credentials. It requires one logical owner of a full database transaction, bounded readers/busy handling, original-command uncertainty recovery, effective constraints/settings and explicit corrupt/incompatible/unavailable behavior.

Its process/recovery phases are closed startup; exclusive-owner establishment; ordinary restart with intact current ledger; controlled restore; selective return to service. Those are not new parent states. Missing post-backup facts remain blocking gaps. Passing integrity alone cannot release all historical work.

It explicitly does NOT resolve the final actual-send barrier. Persisting intent and consuming approval are necessary but not a stand-alone send permit. Transactions end before network operations, and the later concrete mechanism must safely order actual handoff against controls. Affected autonomous mutations remain unsupported until qualified.

The section gives objective future identity/transaction/race/accounting/restart/restore/late-effect tests, including B-LR01 through B-LR04. These are test contracts, not executed tests or a current independent review.

## 9 Required specification reading order and file map

All paths in this section are relative to `C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`. Do not substitute the other checkout or a same-named top-level draft.

### First pass for current authority and next action

Read in this order:

1. `AGENTS.md`, `AGENT.md`, `CODEX.md`, relevant `CLAUDE.md` and `spec/README.md`.
2. The actual installed EGM files listed in Section 3.
3. `spec/egm/persistent-personal-agent/README.md`.
4. `spec/egm/persistent-personal-agent/workflow_state.md`.
5. `spec/egm/persistent-personal-agent/drafting/owner_decisions.md`.
6. `spec/egm/persistent-personal-agent/concepts_brief.md`.
7. `spec/egm/design_draft.md`, especially the exact pending continuation.
8. `spec/egm/persistent-personal-agent/drafting/d03_recovery_validation.json`.
9. Every primary/follow-up decision receipt listed in Sections 5 and 6.
10. `spec/egm/persistent-personal-agent/drafting/implementation_readiness_2026-11-07.md` and the later deltas below.

### Product requirements and acceptance contracts

- `spec/egm/persistent-personal-agent/working_hypothesis.md`: falsifiable direction and objections.
- `spec/egm/persistent-personal-agent/execution_and_security.md`: lifecycle, claims, effects, approvals, budgets, specialists, capabilities, evidence, memory, proactivity, availability and rollout requirements.
- `spec/egm/persistent-personal-agent/requirements_traceability.md`: CAP-01 through CAP-10, pillars/refinements, GF-01 through GF-12 and corrective follow-up.
- `spec/egm/persistent-personal-agent/acceptance_plan.md`: A-G and B-LR01 through B-LR04, prerequisites, assertions and evidence limits.
- `spec/egm/persistent-personal-agent/u2_workload_decision.md`: exact U2 outcome, four outputs, LOCAL-W01 through LOCAL-W20, required inputs and proposed fixture limits.
- `spec/egm/persistent-personal-agent/source_study.md`: bounded local and pinned upstream observations and unqualified gaps.

### Current continuation and readiness artifacts

- `spec/egm/persistent-personal-agent/drafting/SESSION_HANDOFF_2026-11-07.md`: this continuation prompt.
- `spec/egm/persistent-personal-agent/drafting/SESSION_HANDOFF_2026-11-07_validation.json`: fresh handoff identities and preservation verification.
- `spec/egm/persistent-personal-agent/drafting/reconnaissance_d06_2026-11-07.md`.
- `spec/egm/persistent-personal-agent/drafting/reconnaissance_d06_2026-11-07_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/d03_engine_evidence_2026-11-05.md`.
- `spec/egm/persistent-personal-agent/drafting/d03_sqlite_reconciliation_2026-11-07.md`.
- `spec/egm/persistent-personal-agent/drafting/implementation_readiness_2026-11-07.md`.
- `spec/egm/persistent-personal-agent/drafting/readiness_validation_2026-11-07.json`.
- `spec/egm/persistent-personal-agent/drafting/owner_recovery_gate_2026-11-07.md`.
- `spec/egm/persistent-personal-agent/drafting/d03_access_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/d03_engine_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/d06_placement_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/wal_profile_validation_2026-11-07.json`.
- `spec/egm/persistent-personal-agent/drafting/d03_recovery_validation.json`.

The recovery-gate and readiness documents retain their pre-selection labels. Their later receipts govern the answers. Do not ask the owner to select dispatcher placement, WAL/FULL or stop-confirmed recovery again just because an earlier document says pending.

### Approvals and formal-drafting lineage

- `spec/egm/persistent-personal-agent/owner_alignment.md`.
- `spec/egm/persistent-personal-agent/alignments/corrected_step3_2026-11-04.md`.
- `spec/egm/persistent-personal-agent/alignments/corrected_step3_2026-11-04_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/intake.md`.
- `spec/egm/persistent-personal-agent/drafting/overview_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/technical_evidence.md`.
- `spec/egm/persistent-personal-agent/drafting/technical_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/technical_checkpoint_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/alternatives_owner_approval.md`.
- `spec/egm/persistent-personal-agent/drafting/alternatives_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/owner_gate_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/reintake_corrected_2026-11-04.md`.
- `spec/egm/persistent-personal-agent/drafting/reintake_corrected_2026-11-04_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/technical_reconciliation_owner_approval.md`.
- `spec/egm/persistent-personal-agent/drafting/technical_reconciliation_approval_validation.json`.
- `spec/egm/persistent-personal-agent/drafting/source_inspections/state_inspection.md`.
- `spec/egm/persistent-personal-agent/drafting/source_inspections/execution_inspection.md`.
- Primary decision verifications `drafting/d01_validation.json` through `drafting/d14_validation.json`, each under the same persistent-personal-agent directory.

### Review provenance and recovery history

- `spec/egm/persistent-personal-agent/refinement_review.md`.
- `spec/egm/persistent-personal-agent/reviews/refinement-2026-11-03/lifecycle_review.md`.
- `spec/egm/persistent-personal-agent/reviews/refinement-2026-11-03/product_capability_review.md`.
- `spec/egm/persistent-personal-agent/evidence_manifest.json` and `validation.json`.
- `spec/egm/persistent-personal-agent/corrective-refinement-2026-11-04/lr_dispositions.md`.
- The same corrective directory's `provenance.md`, `provenance.json`, `preservation.json`, `file_changes.json`, `SHA256SUMS`, `validation.json` and `validation_commands.md`.
- `spec/egm/handoff/HANDOFF.md`, `CONTINUE_PROMPT.md` and `evidence.json`: historical handoff, not the current handoff to overwrite.
- `spec/egm/recovery/owner_alignment_2026-11-03.md` and its validation JSON.
- `spec/egm/recovery/local_continuation_2026-11-03.md` and its validation JSON.
- `spec/egm/recovery/recovery_attempt_2_2026-11-03.md` and its validation JSON.

Read relevant frozen-input/archive references through these provenance records. Missing historical raw findings must stay missing rather than reconstructed as original evidence. Preserve ignored evidence and untracked recovery files as well as tracked files.

## 10 Readiness assessment and remaining blockers

The 81-row assessment is already written. Do not create a second vague high-level gap list. Use its ten fields: requirement; source; current state; exact missing detail; classification; dependency; required artifact; objective acceptance criterion; required evidence; blocker stage.

It covers D01-D14 and follow-ups, CAP-01-CAP-10, all 20 LOCAL-W checks, A-G, four B-LR subcases, all 12 GF obligations, U2, security, persistence, observations, operations, configuration, review, rollout and deferred boundaries.

Its classifications are A owner decision, B technical design, C configuration input, D implementation qualification and E deferred/retained capability. Its blocker stages distinguish affected Step 5 design, implementation approval and later qualified capability/release claims. A runtime test cannot pass before implementation exists; missing test design may still block approval.

The shared contract targets are:

- T1 canonical model and lifecycle.
- T2 command transactions and relational constraints.
- T3 process authority, containment and trusted dispatch.
- T4 effects, approval and crash reconciliation.
- T5 workers, specialists, capability/session lifecycle.
- T6 accounting, proactive admission and attention.
- T7 evidence, artifacts, memory publication and governance.
- T8 internal/public interfaces, snapshots/cursors and approval surfaces.
- T9 storage, migrations, backup/restore, deployment and operations.
- T10 verification, configuration, compatibility, observability and rollout.

Storage-profile and owner-recovery direction choices are now closed. Their concrete mechanisms and tests are not complete. The new canonical continuation advances parts of T1/T2/T3/T9 but is pending review and does not close every row.

After the pending section gate, resolve the next actual blocker from the matrix and section's open-binding table. Important unresolved work includes:

1. Physical canonical transaction domain and partitioning, especially parent/grant/shared-account reservations spanning workspaces. Do not split a required atomic bundle across independent commits silently.
2. Concrete host/supervisor/old-owner stop or fence evidence, exclusive startup and credential invalidation. Single-host recovery is selected; a lock/PID/timeout alone is not qualified enforcement.
3. Final non-bypassable control/send ordering outside DB transactions, with explicit before/after-handoff crash states. Co-location does not supply a proof.
4. Exact supported SQLite/driver/Python/OS/filesystem builds; effective settings/constraints; connection ownership; bounded readers/busy handling; checkpoint/space/integrity/corruption behavior.
5. Physical relational schema and constraints, identity/fingerprint canonicalization, migration/interrupted-migration and downgrade contracts within chosen architecture.
6. Authenticated internal worker commands and D08 public protocol/version/compatibility, durable dispositions, snapshots/cursors, gaps/reconnect/replay and scoped inspection.
7. D05 principal/envelope/claim/attempt/checkpoint/result/supervision contracts and capability enforcement. A specialist cannot self-escalate or complete the parent.
8. Whole-parent/per-use/grant/account reservation conservation, original settlement, unknown consumption, recovery reserve and trusted payer/resource mapping.
9. D09 supported trigger equivalence/matching, grant expiry/revocation, bounded catch-up/feedback and separate audience/attention policy.
10. D11 proposal/publication/ACK recovery and stale-owner/version handling; D12 record classes, dependencies/derived copies, correction/deletion precedence and inspectable exceptions.
11. Artifact publication/repair, immutable references/assurance/access and separate delivery uncertainty.
12. D13 actual surface/account/audience/operation matrix, full payload presentation, one-time consumption, linking/revocation and forged/group/forwarded/replayed decision handling.
13. D14 participating-state inventory, gate/drain/capture sequence, WAL-aware database and artifact/blob/memory consistency, restore fencing and reconciliation of missing newer facts.
14. Current configuration inventory, observation freshness/correlation, incident procedures, supported deployment assumptions and compatibility/opt-in rollout.
15. Complete fresh-context design/readiness review, finding dispositions, exact final approvals and a file-complete Step 5 plan.

Actual budgets, grants, expiry, sources, surfaces, audiences, retention durations, recovery targets and operating limits remain explicit inputs where needed. Specify validation and refuse affected operations when absent; do not invent values. An input may remain required configuration if the contract safely blocks activation. Do not relabel mandatory initial capabilities as deferred just to make a readiness table pass.

## 11 U2 acceptance and historical evidence limits

U2 compares three Python API learning resources and produces an evidence-backed recommendation and actionable study plan. Required proposed outputs are `decision_report.md`, `comparison.csv`, `sources.jsonl` and `verification.md`. These are workload deliverables to produce later, not files this design session claims to have generated.

Two bounded research tracks examine the same three resources, followed by synthesis and a separate challenge. Keep resource identities, source versions/cutoff, learner assumptions, grants, host/store/adapter versions, finite limits, interruption point and delivery audience explicit. Do not invent learner background, language, schedule or paid enrollment. Synthetic test assumptions must be labeled. Existing illustrative fixture numbers are proposals, not production policy activation.

LOCAL-W01-W20 remain the authoritative new local checks in `u2_workload_decision.md`. They cover admission identity/deduplication, configured resources, bounded tracks, attempt correlation, checkpoints/restart, retained/reused evidence, uncertain effects, stale-worker denial, whole-parent limits, valid/readable artifacts, source grounding, separate challenge, meaningful uncertainty, feasible plan, control/delivery safety and honest assurance dimensions.

A-G remain separate obligations: A useful research and verified delivery; B safe interruption/unknown effects; C actual isolated computer/browser/files/takeover; D exact-action approval; E proactive deduplication/attention; F ordinary-user cross-scope denial; G authenticated same-parent interface continuity. U2 does not substitute for real C or the whole platform. Screenshots, an ordinary host shell or fake-provider orchestration are not isolation/provider qualification.

GF-01-GF-12 remain open historical obligations. Earlier history reports six reviewers, 37 Major findings, four ready for alignment and two requesting revision, but the raw historical reports are unavailable. The twelve summarized obligations and historical dissent remain as recorded. Focused lifecycle/product reviews read frozen concept snapshots; they are genuine limited historical review evidence, not current full-specification approval or replacement Goldfish closure.

## 12 What was accomplished and what validation means

The continuation independently reconstructed the repository and installed EGM version; verified original/corrected approvals and decision identities; recorded SQLite selection from the supplied handover; created the D06 reconnaissance/gate; recorded the explicit same-process placement; wrote the 81-row readiness matrix, dependency order and proposed formal structure; recorded WAL/FULL; prepared and resolved the single-host recovery gate; and appended the bounded canonical Technical Plan candidate.

Recorded documentation checkpoints include:

| Artifact under `drafting/` | Check count and protected baseline | Interpretation |
| --- | --- | --- |
| `d03_access_validation.json` | 28 checks; earlier mediated-access checkpoint | Historical documentation evidence |
| `d03_engine_validation.json` | 33 checks; 307 protected files | SQLite recording/preservation; 33 checks were independently replayed in scratch before later controlled changes |
| `reconnaissance_d06_2026-11-07_validation.json` | 17 checks; 313 pre-existing spec files preserved | D06 reconnaissance checkpoint |
| `d06_placement_validation.json` | 7 checks; 315 protected files | Placement receipt checkpoint before later readiness/index changes |
| `readiness_validation_2026-11-07.json` | 34 checks; 312 protected files | Matrix coverage/preservation; three metadata documents updated |
| `wal_profile_validation_2026-11-07.json` | 22 checks; 316 protected files | WAL receipt/recovery gate; three metadata documents updated |
| `d03_recovery_validation.json` | 27 checks; 318 protected files | Recovery receipt and appended section; prior draft prefix preserved; three metadata documents updated |

The counts describe different snapshots and protected scopes. A smaller protected count is not proof of deletion. Later controlled changes can legitimately invalidate an older whole-file digest while preserving its approved content as an exact prefix or historical narrative.

Do not rerun a historical checker blindly if it writes its result over an existing validation file or assumes no later files exist. First inspect its scope/paths. Use a new baseline and separate current verification. Temporary checker/baseline paths are provenance, not the only authoritative source; they may be unavailable in the new session. If present, verify them; if absent, report the limit and reconstruct safe read-only checks from retained digests and actual repository bytes. Never manufacture a prior pass.

No application imports/builds/tests, DB connection/schema/migration, dependency installation, live provider/account connection, backup activation, infrastructure, deployment, staging or commit occurred. Documentation tests verify only their stated properties. The full specification remains incomplete and unapproved; the current section and all later qualification remain pending at their exact boundaries.

Useful historical commits, to verify if needed, are original concept `5f8616af0faa0cd411be270742f2790b50ab01e6`, original alignment `690f71941c2723f718c84eb7d5e7d5e95bc2adc2`, Overview `4c1365183339dc8c0ceaa8434ab239abeb613d90`, Q1-Q3 checkpoint `c0f45b83cb0741cc50edd02deb60fb3f6d2df6e8`, Alternatives `bc852c5f3732ece97c522bac6397c145ccd9e561`, D01 receipt `d48c77df1c4131998080e23af871103a11c2b26d`, D02 receipt `e58ffdbb52cb86df6b21485f132bb991465e05c5`, and D03 receipt `7daaf536bc7e5a43237f5bfb08c343b4598b631b`. Later approval/decision artifacts are not claimed to be in HEAD.

## 13 Implementation strategy after design approval

Do not implement now. The eventual sequence is: close consequential bindings; obtain exact formal-section approvals; prepare and approve a unified Step 5 file-complete plan; reconcile/finalize; execute the selected fresh-context EGM review workflow and resolve findings through its gates; obtain required final design and implementation authorization; establish the approved baseline; then implement dependency-aware vertical slices with actual evidence.

The first likely slice is canonical responsibility lifecycle, not an isolated schema: atomic admission and durable identity; immutable scope/expected versions; permitted transitions/current authorization; durable original command disposition; duplicate/conflicting/lost-reply handling; restart and stale-version rejection; one complete authenticated command/read path and compatible opt-in behavior. Fix its actual internal/public surface before enumerating files. Define its test cases before authorized code implementation, run meaningful unit/integration/concurrency/fault tests afterward, and assess it against its acceptance criteria before proceeding.

Subsequent slices should integrate bounded assignment/checkpointing; safe dispatch/intents/receipts with reservations and approval as one coherent safety path; qualified adapters and real computer capability; memory/artifact publication; supported interfaces/proactivity; and coordinated backup/restore. Do not expose external mutating dispatch before its authority/accounting/approval guards exist. Preserve the complete U2/A-G goal through slice sequencing.

Use the existing application foundations through evidence-qualified integration, not assumed reuse. Source navigation begins at `spec/README.md`. Relevant seams identified in earlier evidence include `deeptutor/app/service.py`, `deeptutor/runtime/turn_engine.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/session/sqlite_store.py`, `deeptutor/services/session/turns/request_preparer.py`, `deeptutor/runtime/coordination/`, `deeptutor/services/subagent/`, `deeptutor/services/mcp/`, `deeptutor/services/sandbox/`, `deeptutor/services/memory/`, `deeptutor/api/contracts/turn_protocol.py` and `deeptutor/api/routers/unified_ws.py`. Inspect the corresponding package contracts and actual current source before selecting reuse. Existing conversation transactions, process-local locks, Redis leases, tool allowlists or replay envelopes are narrower mechanisms, not an implemented AVEN ledger/dispatcher/recovery system.

## 14 Authorization and preservation boundary

Current authorized work is repository/skill inspection, architectural research, decision reconciliation/recording, formal specification drafting, readiness analysis and review/gates under EGM. Preserve all approved content, exact decision bodies, receipts, historical validations/reviews/provenance, U2/source study, unrelated tracked/untracked/ignored work, branch and history.

Do not install dependencies, create/open/configure a DB, produce runtime schema/migrations, delete data/untracked files, activate retention/backups/grants, connect providers/accounts, provision infrastructure, deploy, stage/commit, amend/reset/rewrite history or change another checkout without the appropriate new explicit authorization.

Any controlled formal edit must preserve the prior approved content, identify the new candidate/section version, validate its exact scope, and present the required gate. Do not silently edit an approved section to reflect later decisions. Historical labels can remain when later receipts clearly govern them.

Use actual fresh evidence. State source observation, proposed contract, owner direction, section approval, mechanical validation, independent review, runtime qualification and delivered result separately. Do not ask the owner to repeat decisions already recorded, invent configuration values, or infer consent from silence, elapsed time, an ambiguous “one,” or a handoff request.

## 15 Immediate next session procedure

1. Set the workdir explicitly to `DeepTutor-work`; read the local instructions and installed EGM workflow.
2. Verify root, branch, HEAD, index, tracked/untracked changes and relevant paths without modifying anything.
3. Read the current README/workflow/register and the latest receipt/validation; verify the corrected concept, full candidate, approved prefix length/hash and appended-section hash.
4. Confirm all earlier receipts and approvals retain their intended scope, including the five settled follow-ups: mediated access, SQLite, same-process placement, WAL/FULL and single-host stop-confirmed recovery.
5. Read the entire pending canonical continuation and inspect its source requirements and explicit open bindings. It starts at line 500 only in the current snapshot; locate by heading if lines change.
6. If the repository differs materially, explain the precise discrepancy and identify the authoritative evidence. Do not silently normalize it. Do not overwrite earlier validation results.
7. Give a concise verified starting assessment and link the exact pending section. Do not draft another major section or begin Step 5 first.
8. Unless the owner provides a new, unambiguous approval of the verified candidate, present exactly this one existing gate: approve the bounded Technical Plan continuation and proceed to the next applicable design gate, or request revisions to that section.
9. If approved, record the exact owner approval with full/section identity and preservation checks, then continue the dependency-ordered work within that approval. It does not approve remaining architecture, complete specification or implementation. If revisions are requested, apply them to a new precisely identified candidate, validate and repeat the same section gate.
10. After this gate, resolve the smallest genuine next obstacle to the next complete capability. Derive engineering detail within chosen boundaries, present only material architectural alternatives to the owner, and keep the matrix traceable rather than continually expanding high-level prose.

Suggested starting message after successful verification:

“I verified `DeepTutor-work` on `work` at the recorded HEAD. The recovery choices are already recorded. The canonical identity/transaction/recovery continuation remains pending review, with its earlier approved draft prefix preserved. I will resume at that exact section gate.”

Success for the next session means advancing the correct gate or concrete design blocker while retaining all governing decisions and evidence. It does not mean producing more pages, prematurely calling the specification implementation-ready, or starting code to bypass unresolved design.
