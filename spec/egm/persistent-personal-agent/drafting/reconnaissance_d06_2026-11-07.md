# AVEN continuation: verified baseline and D06 placement gate

Date: 2026-11-07 (Asia/Calcutta). Scope: repository and workflow reconnaissance, existing decision verification, and preparation of the next owner choice. No architecture selection, formal section update, application implementation or independent review occurs here.

## Actual repository and evidence boundary

The verified repository is `C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`, branch `work`, HEAD `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. It is twelve commits ahead of its locally recorded `uci/work` tracking ref; no remote fetch or current remote-state claim is made. The index has no staged changes. Nine tracked specification files are modified, and later approval/decision/validation/recovery records include untracked files. There are 313 existing files under `spec/` in the captured baseline, including ignored files. The current work is not fully preserved in Git history merely because those files exist.

The full [formal draft](../../design_draft.md) hashes to `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`. The [corrected concept](../concepts_brief.md) hashes to `629839bb0a124b20fda697a9a0d5f8ca9f17ec61ebf90725b8ca2331448dc59c`. Both match their recorded exact approvals. Every D01-D14 receipt matches its recorded digest; the mediated-access receipt and SQLite receipt also match the previous verification identities.

The reported [SQLite validation](d03_engine_validation.json) contains 33 passing documentation checks and 307 protected-file digests. Fresh recomputation finds no mismatches in those 307 digests or the five recorded output hashes. A scratch copy of its recorded checker was executed with only the scratch-input and result destinations adjusted, preserving the original checker, baseline and validation file. That recheck independently passes all 33 checks. The separate [continuation verification](reconnaissance_d06_2026-11-07_validation.json) records the copied checker's identity, actual result and current preservation checks. This proves documentation/preservation properties, not ledger correctness or runtime qualification.

The unrelated `DeepTutor` checkout is on `teaching-environment`, HEAD `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`. It already has unrelated work. This continuation performs only read-only Git inspection there; no write operation targets it. Its branch, HEAD, index and status are compared at this turn's boundaries. The previous session explicitly observed unrelated status drift, so unchanged history since that session is not inferred. Any fresh drift is recorded rather than attributed, repaired or reverted.

## Verified decision directions and their limits

Here, **recorded** means the receipt exists, its owner instruction was inspected and its exact bytes match the preserved digest. It does not mean implemented, qualified or approved as part of a complete specification. Earlier pending labels inside historical receipts describe their snapshots; later receipts govern subsequent choices.

| Decision | Verified recorded direction | Governing receipt |
| --- | --- | --- |
| D01 | Independent atomic canonical admission; durable projection intents and repair | [D01](decisions/d01_independent_admission.md) |
| D02 | Host-dependent persistence and recoverability; no continuous availability promise | [D02](decisions/d02_host_dependent_recovery.md) |
| D03 arrangement | Dedicated embedded canonical responsibility ledger | [D03](decisions/d03_dedicated_embedded_ledger.md) |
| D03 access | One ledger-owning UCI process; other workers use authenticated scoped commands/queries and cannot open storage directly | [Access follow-up](decisions/d03_ledger_owner_access.md) |
| D03 engine | SQLite relational ledger, with all ten handover requirements and retained conditional LMDB alternative | [SQLite follow-up](decisions/d03_sqlite_relational_ledger.md) |
| D04 | UCI-native bounded execution as initial direction; retained E-B/E-C conditions | [D04](decisions/d04_native_bounded_execution.md) |
| D05 | Separately provisioned/operated worker lifetimes | [D05](decisions/d05_separately_provisioned_workers.md) |
| D06 primary | Non-bypassable trusted effect dispatcher within a qualified UCI process | [D06](decisions/d06_trusted_uci_dispatcher.md) |
| D07 | Canonical polling for committed eligible work | [D07](decisions/d07_canonical_polling.md) |
| D08 | Separately versioned, linked responsibility API/change stream | [D08](decisions/d08_separate_responsibility_interface.md) |
| D09 | Reusable bounded standing admission alongside narrower grants | [D09](decisions/d09_reusable_bounded_standing_admission.md) |
| D10 | Shared-account aggregate ceiling in addition to parent/grant limits | [D10](decisions/d10_shared_account_aggregate_ceiling.md) |
| D11 | One durable scoped logical memory-write owner; specialists propose | [D11](decisions/d11_durable_scoped_memory_write_owner.md) |
| D12 | Record-class retention/correction/deletion by purpose and sensitivity | [D12](decisions/d12_record_class_lifetimes.md) |
| D13 | Exact-action approval qualified for each selected surface and operation | [D13](decisions/d13_per_surface_exact_action_approval.md) |
| D14 | Coordinated backup boundary with gating, drain/reconciliation and restore fencing | [D14](decisions/d14_coordinated_backup_boundary.md) |

**D06 placement is still open.** The primary D06 Option 1 selects a dispatcher within a qualified UCI process; it expressly does not select which process. The D03 access receipt expressly does not co-locate the dispatcher. The SQLite receipt presents the placement follow-up and records no selection. The owner's current request recommends a direction but explicitly withholds the decision. Reusing the label “Option 1” cannot turn the primary D06 choice into approval of this follow-up.

The SQLite receipt is therefore verified as recorded, with its original owner-supplied handover provenance. No stronger claim about independent access to the earlier conversation is added. Version, schema, journal/sync/storage profile, connections, transaction implementation, process binding and host/topology remain unresolved at their recorded scope.

## Approval, review and workflow reconciliation

The [original alignment](../owner_alignment.md) applies to the older concept; the [corrected alignment](../alignments/corrected_step3_2026-11-04.md) applies to the corrected hash above. The [Alternatives approval](alternatives_owner_approval.md) approves the exact historical section without blanket architecture selection. The [Technical Plan reconciliation approval](technical_reconciliation_owner_approval.md) binds the current complete draft/reconciliation hashes without approving a full Implementation Specification. Fresh hash comparisons preserve these receipts and their earlier validation/provenance artifacts.

The [focused refinement record](../refinement_review.md) and its [lifecycle](../reviews/refinement-2026-11-03/lifecycle_review.md) and [product](../reviews/refinement-2026-11-03/product_capability_review.md) review records identify frozen concept inputs and limited review scopes. They are historical review evidence, not a current independent review of the complete design. Corrective provenance, prior validations, U2 and source study remain unchanged. No GF finding, LOCAL-W check, A-G scenario or actual isolated-computer C is newly passed.

The installed `egm-draft` skill and its Codex integration/shared execution instructions were reread. Skill SHA256 remains `1718eab3546b0888ef58dcca20c0143cd431a6645da8c6f633840d617b0fb621`, identical to the prior checkpoint. Rule 13 reserves consequential alternatives to the owner. Section approval is separate and follows each formal section edit. Step 5 requires a file-complete detailed plan that leaves no impactful implementation choice unresolved. Step 6 reconciles the predecessor, finalizes the document and hands off to `egm-review`; finalization is not permission to implement.

The local review skill exposes staged fresh-context review, with its own selection/checkpoint procedure. No pipeline or completed review is inferred from discovering it. The user's requested independent adversarial review and final implementation approval remain future gates. There is no reason to restart concept intake or reapprove unchanged sections.

As specifically requested in the current owner prompt, the following includes an engineering recommendation. This overrides the skill's default prohibition on ranking for that recommendation only; it supplies no default answer, owner selection or waiver of qualification. The exact installed instruction still governs recording the owner's eventual explicit choice.

## D06 placement: one owner choice

**Engineering recommendation: Option 1 as the initial design direction.** It avoids adding an inter-process authority/handoff protocol between the two selected roles. This is an inference about fewer required mechanisms, not measured evidence of lower cost, better security or higher reliability. No inspected receipt requires these two roles to be in different processes. The strongest objection is the combined privilege/failure domain: co-location is acceptable only if the formal design and later qualification establish containment, non-bypassable current-authority checks and safe control/handoff ordering. If those cannot be established, isolation deserves reconsideration.

| Option | Mechanism and trade-off | Failure condition and required evidence |
| --- | --- | --- |
| 1. Same qualified UCI process as the ledger owner | Keep dispatcher and ledger-owner roles logically separate inside the same qualified process. Design a common ordering boundary for current controls and final effect handoff. Fewer inter-process mechanisms, but a combined privilege/failure domain. | Fails if code or credentials bypass mediation, a control/revocation race permits a stale new send, a database lock spans provider dispatch, or process failure loses original action/attempt uncertainty. Requires containment, ordering/fencing, restart and before/after-send evidence. |
| 2. Separate qualified UCI process | Keep the within-UCI dispatcher separate, with no direct ledger access; use an authenticated, durably ordered owner-mediated protocol. Allows separate process lifetime/privilege containment, but adds handoff, replay and split-failure coordination. | Fails if a cached check/permit authorizes a stale new send, identities/versions/expiry are unbound, replay repeats authority, or lost handoffs are blindly resent. Requires protocol, revocation/cancellation races, partition/restart, duplicate and uncertain-handoff evidence at the actual send boundary. |

Both alternatives retain D03 exclusive canonical storage access, D05 separate worker lifetimes, D06 actual-send authority, D10 finite accounting and D11 logical memory authority. Neither holds SQLite transactions open across network operations. Neither claims a database/provider atomic transaction, immediate remote cancellation or universal exactly-once effects. Legitimate late effects must reconcile to their original action/attempt and reservation. Option 2 here is a placement follow-up inside UCI, not automatic adoption of the previously retained external gateway/broker architecture.

Neither alternative is selected. Upon an explicit owner choice, record the precise direction and conditions in a new receipt, preserve the alternative for explicit reconsideration and validate unchanged previous decisions. Only then proceed to the requested readiness matrix and detailed reconciliation.

## Work after this gate

The next deliverable will be the requested implementation-readiness matrix, with one traceable disposition for every D01-D14/D03 follow-up, CAP-01-CAP-10, LOCAL-W01-LOCAL-W20, A-G, GF-01-GF-12 and U2 obligation, plus security, operations and deployment/recovery assumptions. The existing [SQLite reconciliation](d03_sqlite_reconciliation_2026-11-07.md) is supporting input, not a substitute for that matrix. Each unresolved issue will distinguish owner choice, technical design, required configuration, implementation qualification or expressly deferred capability, with an objective closure condition and blocker stage.

Use that evidence to order remaining decisions and technical work, then propose the coherent architecture structure and Step 5 completion plan for the applicable gate. Do not start Step 5 or manufacture a file inventory while consequential bindings remain unresolved. Runtime tests are later evidence obligations, not prerequisites that can already be declared passed during design. Mandatory initial-scope requirements cannot be quietly relabeled deferred merely to remove blockers.

This turn stops at the placement choice, as requested. The readiness matrix, downstream architecture sections, independent review and implementation are not begun. No dependency installation, database creation/open, schema/migration, backup activation, provider connection, infrastructure, deployment, staging or commit occurs.
