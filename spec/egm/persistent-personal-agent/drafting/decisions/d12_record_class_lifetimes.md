# D12: record-class governance by purpose and sensitivity

Date: 2026-11-05 (Asia/Calcutta). Status: explicit owner-selected data-governance direction; actual classes, values and enforceable guarantees remain to be specified and qualified. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and limits

The owner states:

> I select **Option 2 — Record-class lifetimes by purpose and sensitivity** for D12.

> The formal design should govern retention, correction and deletion through explicit record classes and their purposes/sensitivity, with qualified ownership, reference and derived-copy coordination across the responsibility lifecycle.

This answers the [D12 gate](../owner_decisions.md#d12--retention-correction-and-deletion-policy). It is a governance direction only: no actual class taxonomy, retention duration, deletion schedule, legal-compliance claim, physical erasure mechanism, backup product or provider-side deletion guarantee is selected. No actual data deletion, retention-policy activation or migration is authorized or performed.

## Nine mandatory governance requirements

| Owner requirement | Required formal contract and later evidence |
| --- | --- |
| 1. Purpose/sensitivity class coverage | Define record classes covering at minimum responsibility/control/effect records; evidence/artifacts; learned memory/provenance; audit/deduplication metadata; sessions/profiles; and known derived copies. These are minimum coverage requirements, not an already selected production taxonomy or classification scheme. |
| 2. Ownership/dependency/reference coordination | Establish explicit ownership, dependency and reference relationships so lifecycle requests can coordinate every affected class without deleting unrelated shared data. A reference does not confer authority over its target. |
| 3. Current correction/deletion precedence | Define precedence and propagation across canonical records, derived memory/artifacts, linked conversations and controlled copies. Preserve D11: stale writers, delayed proposals and replay cannot overwrite corrections or resurrect deleted memory. Respect each canonical record's existing authority/version rules. |
| 4. Whole-responsibility requests | Support coordinated lifecycle requests spanning affected classes. Do not assume every class has the same duration, physical owner or deletion outcome. Expose retained, pending, conflicting or completed outcomes honestly rather than assert unsupported cross-store atomicity. |
| 5. Shared and derived records | Identify each shared/derived record's purpose, responsible authority, permitted access and correction/deletion behavior. A responsibility reference/request cannot authorize deletion of unrelated shared learning, conversation or memory data. |
| 6. Explicit metadata exceptions | Disclose every permitted unresolved-effect, deduplication or audit metadata exception: purpose, duration, access boundary and why it remains necessary. Do not silently retain raw data, conceal derived copies or infer an indefinite retention right. |
| 7. Effect certainty and replay safeguards | Preserve unresolved-effect certainty and required replay safeguards. Deletion cannot erase uncertainty so that blind resending, duplicate effects or false completion becomes possible. Conflicting requests require an explicit informed disposition, not hidden retention or silent loss of safety evidence. |
| 8. Qualified copy/erasure boundary | Distinguish canonical records and controlled copies from backups, provider-side logs/copies and computer sessions/profiles. Promise only correction/deletion behavior that is enforceable and qualified within the stated boundary; external copies are not assumed controlled. |
| 9. Scoped inspection and audit | Make retention, expiry, correction, deletion and exception outcomes inspectable/auditable within trusted account/workspace authorization. Diagnostics and lifecycle views must not expose unrelated or sensitive records. |

The formal design must define actual class/purpose/sensitivity mappings, ownership and reference rules, request/repair semantics and qualified outcomes before making a supported product promise. Logical coordination across classes need not create a service per class or replace existing stores. Independent projections and copies require explicit convergence/repair evidence; a source deletion is not proof that every derived/external copy disappeared.

Do not promise immediate complete deletion and immutable audit forever simultaneously. Where erasure conflicts with a remaining effect, deduplication, recovery or legal obligation, expose the specific conflict and retained information for an explicit policy decision. Do not silently choose either outcome. This receipt establishes no legal obligation, compliance status or actual exception; those claims and policy inputs cannot be inferred from technical TTLs or this directional approval.

## D11 and D14 remain mandatory boundaries

Learned personal memory stays separate from task evidence/instructions and the canonical responsibility/effect ledger. Preserve D11's durable scoped logical write owner, fencing and current correction/deletion precedence. Record-class governance does not move responsibility ownership into memory or let a lifecycle view independently complete work.

D14 must separately specify and qualify backup/restore behavior, including authority epochs, stale content, preservation of current correction/deletion controls and prevention of historical execution or silent resurrection. Missing data in an older backup is not proof that an effect never occurred; restoration cannot revive old write/dispatch authority. No backup/provider erasure guarantee outside the qualified boundary is asserted. Actual backup scope, schedules, retention, recovery points and durations remain unselected.

Retain Option 1, coordinated responsibility-unit lifetimes, for explicit reconsideration if evidence shows record-class governance cannot achieve sufficiently reliable dependency/derived-copy coordination. It is not universally rejected, automatically substituted or permission to delete a unit under an unapproved policy. Current whole-responsibility requests remain a required capability within the selected class-based direction.

Required future evidence includes ownership/shared-reference inventory; correction propagation and derived-copy handling; deletion with unresolved effects/deduplication; cross-class expiry and qualified repair; scoped inspection/denial; and restore without stale authority, historical execution or silent content resurrection. The [retained E5 evidence](../technical_evidence.md#e5-artifacts-memory-and-manual-planning) and [memory/governance contract](../../execution_and_security.md#identity-computer-and-memory-boundaries) identify differing lifetimes, not an implemented integrated guarantee. No test, data erasure, policy activation or provider action is performed here.

## Preserved baseline

[D01-B](d01_independent_admission.md), [D02-A](d02_host_dependent_recovery.md), [D03-B](d03_dedicated_embedded_ledger.md), [D04 E-A](d04_native_bounded_execution.md), [D05](d05_separately_provisioned_workers.md), [D06](d06_trusted_uci_dispatcher.md), [D07](d07_canonical_polling.md), [D08](d08_separate_responsibility_interface.md), [D09](d09_reusable_bounded_standing_admission.md), [D10](d10_shared_account_aggregate_ceiling.md) and [D11](d11_durable_scoped_memory_write_owner.md) remain governing and byte-identical. Their input and qualification dependencies stay open at their recorded scope.

The full approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; reconciliation, original register decision bodies, prior reviews/provenance/validation, U2 and source study are preserved. [D12 verification](../d12_validation.json) records fresh local identity/preservation/link checks rather than rerun or invented historical results. Context HEAD is not claimed to contain the working-tree artifacts; no staging, commit or history change occurs.

The five pillars, UCI foundations and sole parent authority, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their definitions/evidence/status. Real isolated-computer C remains mandatory and unpassed. No runtime qualification, independent/Goldfish review, legal-compliance result or historical closure is claimed.

## Next active gate: D13 supported interfaces, audiences and approval surfaces

The existing [D13 register entry](../owner_decisions.md#d13--supported-interfaces-audiences-and-approval-surfaces) supplies the next single owner choice under installed `egm-draft` rule 13. D13 remains unselected. This question chooses an initial approval-surface policy; actual surface/account/audience sets, capabilities and linking rules still require explicit owner inputs and qualification.

**Decision:** Should consequential approval be restricted to qualified first-party surfaces, or may each explicitly selected linked surface be separately qualified for exact-action approval?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Consequential approvals only on qualified first-party surfaces | Permit exact-action decisions on qualified first-party surfaces. Linked channels have only explicitly authorized/qualified narrower notification, read or control permissions and direct the user to a qualified approval surface when needed. First-party branding alone does not qualify a surface. | Concentrates consequence-bearing review/approval in a defined surface set; may require the user to switch surfaces for a decision. Linked-channel operations still need scoped identity and revocation. | Fails if an unbound linked reply counts as approval, first-party views omit meaningful payload/current versions, or links/controls leak or elevate authority. Requires D06/D08 action/identity controls and explicit non-admin, stale/forged/replayed decision tests. |
| 2. Qualify exact-action approval per selected linked surface | Permit approval only after each explicitly supported surface proves complete meaningful payload presentation, trusted actor/account/workspace/audience binding, current action/version/expiry and central canonical authorization. Unqualified surfaces remain unsupported for approval, with only their separately qualified narrower operations. | Can reduce surface switching for the user; adds per-surface linking, identity, payload rendering, replay, privacy and revocation qualification. Supporting one channel does not qualify all channels or operations. | Fails if a channel cannot establish actor/audience or show the complete action, group replies confer owner authority, or stale/duplicate/delayed decisions authorize changed effects. Requires the same canonical checks plus per-surface protocol/behavior evidence; delivery success is not human approval. |

Both retain the same canonical responsibility/identity/history and D08 command/disposition semantics. Exact-action approval binds meaningful payload, account, target/audience, action/version/digest, preconditions and expiry, with current permission and one-time consumption under D06. A transport ACK, “yes” without binding, delivered notification or remote tool result is not approval, provider-effect confirmation or parent completion. Changing the action requires current authority rather than reuse of an obsolete decision.

Both preserve desktop/phone continuity as a G qualification requirement. Native mobile, CLI/SDK/IM or other-channel parity is not assumed. The actual first-party/linked surface and audience set, operation-capability matrix, account linking/revocation and group/forwarding/privacy rules remain explicit inputs; neither option connects a provider or grants a real channel permission. D09 standing admission does not bypass action approvals, and D07 polling is not an approval transport.

The [existing exact-action contract](../../execution_and_security.md#effects-and-exact-action-approval) and [retained E6 inspection](../technical_evidence.md#e6-interfaces-and-scoped-result-access) establish requirements and narrower reuse seams, not completed F/G qualification. Required later evidence includes current/changed payload and versions, full rendering, stale/replayed/expired decisions, forged users/workspaces, group/linked actor confusion, revocation and cross-interface consistency. No such test is performed here.

No D13 option is preferred or selected. D03/D06/D07/D08 qualification, D09/D10 policy values, D11 write-owner qualification, D12 actual governance/guarantees and D13/D14 remain open. The full Implementation Specification remains incomplete and unapproved; no Detailed Implementation, actual deletion, retention-policy activation, migration, coding, provisioning, provider connection or deployment starts. Stop at D13 for the owner's explicit decision.
