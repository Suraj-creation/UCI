# D13: exact-action approval qualified per selected surface and operation

Date: 2026-11-05 (Asia/Calcutta). Status: explicit owner-selected initial approval-surface policy direction; no surface or operation is qualified or activated. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and scope

The owner states:

> I select **Option 2 — Qualify exact-action approval per selected linked surface**.

This answers the [D13 gate](../owner_decisions.md#d13--supported-interfaces-audiences-and-approval-surfaces). Consequential approval is permitted only after the explicitly selected surface **and operation** independently meet the requirements below. Channel category, brand, delivery success and account linking alone grant no approval capability. An unqualified surface/operation remains unsupported for consequential approval and may have only its separately authorized and qualified narrower notification, read or control permissions.

This is formal design direction only. No actual surface/account/audience set, capability matrix, provider, account link, channel permission or policy is selected, connected, granted or activated. No existing interface, including a first-party surface, is claimed qualified by this decision.

## Eight mandatory per-surface and per-operation conditions

| Owner condition | Required design and qualification evidence |
| --- | --- |
| 1. Trusted actor and scope binding | Establish trusted actor, account, workspace and audience binding for the selected surface/operation. Model-supplied identifiers, membership or an unverified sender field do not confer owner authority. |
| 2. Complete meaningful presentation | Present the complete exact action and its meaningful consequences, including account/target/audience and consequence-bearing content. A surface unable to present the necessary payload cannot qualify merely because it can deliver a reply. |
| 3. Canonical action binding | Bind to canonical action identity, target, payload/digest, version, preconditions and expiry. A decision for an obsolete or changed action cannot authorize a new meaningful payload. |
| 4. Current central checks | Enforce current central authorization/permissions at decision consumption and the actual effect-dispatch boundary under D06. A previously authenticated session or cached approval does not replace current authority. |
| 5. One-time and delayed-decision safety | Consume the decision once, with replay/duplicate protection and safe handling of delayed or expired decisions. A lost reply or repeated click is not permission to consume or dispatch again. |
| 6. Revocation and link changes | Revocation or account-link changes prevent stale/unauthorized approval. Reconnect/replay must re-enter current canonical identity, action and permission controls rather than revive old authority. |
| 7. Adversarial audience/actor protection | Deny forged actors, unauthorized group replies, forwarding/audience confusion and cross-account/workspace substitution. A group message or forwarded action is not automatically the owner's exact-action decision. |
| 8. Canonical history and disposition | Preserve consistent canonical decision history/disposition across interfaces, with scoped inspection and durable identity/version correlation. Different surfaces cannot create competing approval or responsibility authority. |

UCI remains the sole canonical authorization and responsibility authority. D06's current-authority/dispatch requirements and D08's canonical identity, command and durable-disposition semantics remain mandatory. D09 standing admission never bypasses required exact-action approval. Transport ACK, unbound “yes”, delivered notification and remote tool result are neither human approval, provider-effect confirmation nor parent completion.

Changing an action or meaningful payload requires a new current-authority decision; obsolete approval cannot authorize that change. One-time consumption and current authorization must be qualified together with the trusted handoff, not merely a channel-side button state. Legitimately handed-off effects still retain original-attempt reconciliation and uncertainty; revocation cannot be represented as proof that a remote effect was undone.

## Qualification boundary and unresolved inputs

Desktop/phone continuity remains required under G, not demonstrated here. Native mobile, CLI/SDK/IM and other-channel parity are not implied. Actual surface/account/audience sets, per-operation capability matrix, linking/revocation rules and group/forwarding/privacy policies remain explicit future inputs. A proposed supported capability must state whether it can inspect, notify, control or approve; qualification of one does not grant the others or every operation on that surface.

Retain Option 1, consequential approvals restricted to qualified first-party surfaces, for explicit reconsideration if per-surface qualification is infeasible or unjustifiably costly. It is not universally rejected or automatically substituted, and first-party branding still does not waive qualification.

The [exact-action contract](../../execution_and_security.md#effects-and-exact-action-approval) and [retained E6 source record](../technical_evidence.md#e6-interfaces-and-scoped-result-access) supply requirements and narrower transport/identity seams, not completed per-surface evidence. Required future F/G/D evidence includes full payload/version rendering, current/changed action identity, ordinary-user cross-scope denial, forged/group/forwarded decisions, delayed/expired/duplicate decisions, revocation/link changes and consistent canonical disposition across interfaces. No provider is connected and no surface test or runtime qualification is performed here.

## Preserved decisions and evidence

[D01-B](d01_independent_admission.md), [D02-A](d02_host_dependent_recovery.md), [D03-B](d03_dedicated_embedded_ledger.md), [D04 E-A](d04_native_bounded_execution.md), [D05](d05_separately_provisioned_workers.md), [D06](d06_trusted_uci_dispatcher.md), [D07](d07_canonical_polling.md), [D08](d08_separate_responsibility_interface.md), [D09](d09_reusable_bounded_standing_admission.md), [D10](d10_shared_account_aggregate_ceiling.md), [D11](d11_durable_scoped_memory_write_owner.md) and [D12](d12_record_class_lifetimes.md) remain governing and byte-identical. Their actual-input and qualification dependencies remain open at their recorded scope.

The complete approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; reconciliation, original register decision bodies, reviews/provenance/prior validation, U2 and source study are unchanged. [D13 verification](../d13_validation.json) records fresh local decision identity, preservation and link checks, not new historical results. Context HEAD is not claimed to contain the working-tree artifacts; no staging, commit, branch switch or history rewrite occurs.

All five pillars, UCI foundations, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 keep their definitions/evidence/status. Isolated-computer C remains mandatory and unpassed. No policy activation, runtime qualification, independent/Goldfish review or historical closure is claimed.

## Next active gate: D14 consistent backup, restore and migration direction

The existing [D14 register entry](../owner_decisions.md#d14--consistent-backup-restore-and-migration-promise) supplies the next single owner choice under installed `egm-draft` rule 13. D14 remains unselected. This chooses a design direction, not actual RPO/RTO, downtime, backup schedules, retention, storage services or a qualified recovery guarantee.

**Decision:** Should the initial backup/restore design develop a coordinated backup boundary with explicit suspension/drain/reconciliation, or a live version/watermark/replay boundary across participating records and blobs?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Coordinated backup boundary | Establish a qualified consistent boundary with explicit suspension/drain/reconciliation for the participating admissions/writes/dispatch and linked stores/blobs. Specify which operations pause and how legitimate in-flight effects remain recorded; do not assume remote cancellation proves stop. | Can impose downtime or waiting to establish the boundary. Requires a supported coordination and recovery procedure, not simply a paused UI or file copy. No suspension duration or concrete snapshot protocol is selected. | Fails if participating writes escape coordination, canonical records and artifact/memory versions disagree, uncertain effects/reservations/approvals disappear, or old authority returns after restore. Requires D03 storage/access/concurrency, D06 handoff and D11/D12 publication/governance coordination. |
| 2. Live version/watermark/replay backup | Define a qualified live consistent cut and replay/reconciliation across canonical state, linked stores, immutable artifact references and memory/control versions while supported work can continue. The actual log/version/watermark mechanism is unselected. | Adds live-history, ordering, gap/retention and reference-consistency obligations. It may reduce a need for broad suspension only where qualified; it promises neither zero downtime nor HA. | Fails if history/cursors have gaps, blobs do not match recorded versions, replay undoes current controls/corrections, or backup is called consistent merely because files were copied while live. Requires the same D03/D06/D11/D12 boundaries plus proven version/replay/restore behavior. |

Both must preserve or explicitly reconcile canonical responsibilities/scope/control, attempts, handed-off/unknown effects, reservations/consumption, exact-action approval consumption and delivery obligations. Missing a receipt in an older backup is never proof of no remote effect or permission for blind resend. Restore must fence old worker/dispatcher/memory-writer authority, revalidate current grants/controls, and refuse automatic execution of paused, cancelled, expired or historical imported work.

Both must retain D11/D12 correction/deletion precedence across stale content and restore, expose any recovery gaps and respect qualified account/workspace/audience and retention boundaries. D14 cannot secretly undo an erasure/correction or invent provider/backups deletion guarantees that D12 leaves unqualified. Backing up conversations alone does not establish a responsibility/effect/artifact/memory restore boundary.

D02-A remains host-dependent persistence/recovery. Neither option is continuous availability, unconditional survival, HA or a numeric recovery-point/time guarantee. The owner must still supply acceptable recovery-point/time/downtime and backup/retention inputs through explicit policy; the formal design must qualify actual backend versions, consistent records/blobs, restored authority epochs, late effects, reservations, approval replay and downgrade/import behavior. No backup product, schedule, protocol, provider or physical layout is selected.

The [retained source evidence](../technical_evidence.md#e1-canonical-data-and-store-boundaries) and [persistence/restore contract](../../execution_and_security.md#persistence-recovery-and-execution-host-availability) identify narrower transaction/publication/recovery primitives, not an integrated backup or restore qualification. No new backup/restore experiment, migration or provider effect is performed to record D13.

Neither D14 option is preferred or selected. This is the last currently listed primary question, not complete-design approval: D03's concrete engine/access/transaction decisions and other mandatory bindings/qualification still need resolution or an explicitly accepted bounded disposition before an implementation-ready plan. The full Implementation Specification remains incomplete and unapproved; no later section, Detailed Implementation, coding, migration, provisioning, policy activation, provider connection or deployment starts. Stop at D14 for the owner's explicit decision.
