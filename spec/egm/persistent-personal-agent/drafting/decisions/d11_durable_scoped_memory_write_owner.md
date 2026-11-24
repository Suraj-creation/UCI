# D11: one durable scoped logical learned-memory write owner

Date: 2026-11-05 (Asia/Calcutta). Status: explicit owner-selected logical write-ownership/conflict direction; concrete design and qualification remain open. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and scope

The owner states:

> I select **Option 1 — One durable scoped logical write owner** for D11.

> The formal design should develop one current logical write authority per qualified account/workspace/memory scope. Separately operated workers and specialists may propose authorized learned-memory mutations, but publication must pass through that durable, fenced write boundary.

This answers the [D11 gate](../owner_decisions.md#d11--learned-memory-writeconflict-discipline). It chooses logical ownership and write/conflict semantics, not a permanent process, separate service, queue, database, file layout, storage engine or topology. A logical owner can be recoverable and replaced only under the qualified single-current-owner boundary; this is not a permanent agent or an implemented failover mechanism.

## Nine mandatory write-owner conditions

| Owner condition | Required formal contract and later evidence |
| --- | --- |
| 1. Trusted qualified scope | Define account/workspace/memory scope and its current logical write owner using trusted identity and authorization. Model-supplied account, scope or file paths do not confer authority. |
| 2. Durable recoverable ownership | Preserve ownership and acknowledged accepted writes across qualified process/host interruption and restart. The acceptance/durability boundary must make accepted writes recoverable rather than silently losing them. D02's qualified persistence boundary and unresolved D14 guarantees still apply; no unqualified host/storage-loss promise is inferred. |
| 3. Fence old owners | Replaced, expired or stale owners cannot publish new writes after losing authority. Qualify ownership/publication ordering and restored epochs; process termination or elapsed time alone is not proof that an old writer cannot act. |
| 4. Complete write-boundary mediation | Direct or competing writers cannot bypass the current logical owner. Authorized worker/specialist proposals and owner mutations must use the qualified publication boundary. A process-local lock or file replacement operation alone is insufficient. |
| 5. Idempotent acceptance/publication/ACK recovery | Command acceptance, publication and acknowledgement are recoverable and idempotent, with distinguishable dispositions. Reconcile an uncertain acknowledgement against the original write identity, rather than blindly create a second mutation. Accepted-but-unpublished work must recover to a visible valid outcome or explicit rejection/conflict under current controls. |
| 6. Provenance, history and authority basis | Preserve source and producing-work provenance, version history and authorization basis for every accepted mutation. Their retention/inspection and derived-copy handling remain subject to the later qualified D12/D14 governance, not a newly invented forever-retention promise. |
| 7. Current correction/deletion precedence | Current authorized owner corrections and deletions take precedence over stale proposals, delayed updates and replay. Old data cannot silently overwrite a correction or resurrect deleted memory. This logical publication rule does not presume D12 physical-erasure or D14 backup/restore promises. |
| 8. Explicit bounded conflict/rejection | Obsolete, unauthorized or conflicting proposals receive explicit conflict/rejection outcomes. Recovery and retry are bounded; no silent last-write-wins, unlimited replay or authority escalation is supplied by the ownership direction. |
| 9. Isolation and inspection | Enforce account/workspace/audience isolation and appropriate inspection controls at the supported read/write/command boundary. Diagnostics and provenance cannot expose another user's content or grant a privileged fallback. |

The formal design must establish the supported scope, owner identity/epoch and publication protocol, how accepted commands/dispositions survive interruptions, and how new owners reject obsolete or already resolved work. It must qualify crash points around acceptance, publication and ACK without assuming a missing reply means no write. No concrete transaction, fencing mechanism, command schema, queue, process or backend is selected here.

Learned personal memory remains separate from task evidence/instructions and the canonical responsibility/effect ledger. The memory write owner serializes memory publication; it does not accept/complete parent responsibilities, grant execution authority or replace UCI's sole responsibility authority. Retain the existing memory foundations where qualified rather than creating a new service or moving responsibility into memory for convenience.

## Preserved boundaries and retained alternative

D03's supported access/concurrency boundaries remain mandatory and unqualified; embedded responsibility storage is not assumed to qualify memory storage or multi-host writes. D05 separately operated workers may propose authorized mutations but cannot publish through a side path. D06 mediation/current-authority enforcement and D10 finite parent/grant/account accounting continue to constrain admitted mutations and bounded recovery. No allowance is replenished merely because a writer is replaced.

D12 retention/correction/deletion governance and D14 backup/restore guarantees are separate mandatory dependencies. The chosen writer discipline cannot assume their durations, erasure scope, audit retention or restoration promises. It must preserve current correction/deletion precedence and expose unresolved outcomes while those supported guarantees are specified and qualified.

Retain Option 2, qualified versioned cross-process compare/update, for explicit reconsideration if repository/backend evidence shows a durable logical owner cannot meet required availability, concurrency or recovery needs. It is not universally rejected or automatically enabled when a writer is unavailable. Changing the direction requires its owner gate and the same isolation, provenance, correction/deletion and bounded-recovery requirements.

Required future evidence includes competing/replaced writers; crash/restart around acceptance/publication/ACK; duplicate command reconciliation; current owner correction/deletion racing stale or delayed proposals; refusal to resurrect deleted memory on replay/restore; bounded conflict outcomes; and cross-user/audience denial. The preserved [E5 inspection](../technical_evidence.md#e5-artifacts-memory-and-manual-planning) identifies narrower process-local locks and file publication, not this qualified logical-owner contract. No write-race experiment, migration, memory mutation or runtime qualification occurs here.

## Preserved decisions and evidence

[D01-B](d01_independent_admission.md), [D02-A](d02_host_dependent_recovery.md), [D03-B](d03_dedicated_embedded_ledger.md), [D04 E-A](d04_native_bounded_execution.md), [D05](d05_separately_provisioned_workers.md), [D06](d06_trusted_uci_dispatcher.md), [D07](d07_canonical_polling.md), [D08](d08_separate_responsibility_interface.md), [D09](d09_reusable_bounded_standing_admission.md) and [D10](d10_shared_account_aggregate_ceiling.md) remain governing and byte-identical. Their actual scope/qualification/input limits are not reopened.

The complete approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; approved reconciliation, original decision bodies, reviews, provenance, prior validation, U2 and source study remain unchanged. [D11 verification](../d11_validation.json) records fresh local identity/preservation/link checks separately from prior results. Context HEAD is not claimed to contain the working-tree artifacts; no staging, commit or history change occurs.

The five pillars, UCI foundations, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their definitions/evidence/status. Isolated-computer scenario C remains mandatory and unpassed. No policy activation, runtime qualification, independent/Goldfish review or historical closure is claimed.

## Next active gate: D12 retention, correction and deletion governance

The existing [D12 register entry](../owner_decisions.md#d12--retention-correction-and-deletion-policy) supplies the next single owner choice under installed `egm-draft` rule 13. D12 remains unselected. This question selects a primary governance direction; actual durations, exceptions and supported guarantees still require explicit owner inputs and qualification.

**Decision:** Should retention/correction/deletion be primarily coordinated around responsibility units, or governed by record class with explicit dependency/derived-copy coordination?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Coordinated responsibility-unit lifetimes | Coordinate lifecycle/correction/deletion for a responsibility and its owned/produced records, with explicit rules and exceptions for shared/derived memory, artifacts, audit/deduplication, unresolved obligations and copies. This is logical coordination, not one physical store or a default common duration. | Gives an inspectable unit for lifecycle requests; exceptions are necessary where records/copies serve different purposes. Can retain some data longer than needed unless those exceptions and ownership/reference rules are explicit. | Fails if unit deletion hides unresolved effects, breaks required references, silently retains derived copies or deletes unrelated shared data. Requires scoped ownership/dependency inventory, D11 write precedence and D14 qualified restore/backup handling. |
| 2. Record-class lifetimes by purpose/sensitivity | Govern responsibility/control/effect records, evidence/artifacts, learned memory/provenance, audit/deduplication, sessions/profiles and known copies by explicit class/purpose rules, with qualified reference and derived-copy coordination. No classification service or duration is selected. | Can tailor retention to different purposes/sensitivity; adds class/reference, correction propagation and restore-consistency obligations. Whole-responsibility requests still need coordinated handling across the classes involved. | Fails if independent expiry permits blind resend, breaks evidence/repair, leaves undisclosed derived copies or restores corrected/deleted content silently. Requires a qualified dependency policy, scoped inspection and D11/D14 consistency; technical TTL defaults are not product consent. |

Both preserve D11's correction/deletion precedence and keep task/effect authority separate from learned memory. Neither a responsibility reference nor a lifecycle request authorizes deletion of unrelated shared learning/conversation/memory data. The design must identify owned, shared and derived copies and who may inspect, correct or delete them; no existing data is changed by choosing a governance model.

Both must disclose any permitted unresolved-effect/deduplication/audit metadata retained, its purpose, duration and access. If requested erasure conflicts with a remaining effect/replay obligation, expose that conflict for an informed policy decision; do not silently retain raw data, erase uncertainty to permit blind resend, or promise complete erasure while secretly retaining copies. Version history/provenance is governed explicitly rather than assumed immortal. No actual retention exception or duration is approved by this gate alone.

The supported promise must distinguish canonical records from derived memory/artifacts, linked conversations, backups, provider-side logs/copies and computer sessions/profiles. Do not promise immediate complete deletion and immutable audit forever simultaneously, or claim control over unqualified external copies. D14 must address consistent restore, old authority and stale content without undoing current correction/deletion controls or causing historical execution. These are qualification dependencies, not a backup product, erasure mechanism or legal-compliance claim.

The retained [E5 record](../technical_evidence.md#e5-artifacts-memory-and-manual-planning) and [memory/governance contract](../../execution_and_security.md#identity-computer-and-memory-boundaries) identify differing memory, attachment, immutable artifact and session lifetimes. They do not establish an integrated correction/deletion/restore promise. Required later evidence includes derived-copy tracking and correction propagation; shared-reference behavior; deletion with unresolved effects and deduplication; scoped denial; expiry boundaries; and restore without silent resurrection. No deletion, policy activation or test is performed here.

Neither D12 option is preferred or selected. Actual record classes, durations, permitted metadata/copy exceptions, privacy/deletion boundaries and backup/provider guarantees remain explicit owner/design inputs. D03/D06/D07/D08 qualification, D09/D10 inputs, D11 concrete write-owner qualification and D12-D14 remain open. The full Implementation Specification remains incomplete and unapproved; no Detailed Implementation, migration, policy activation, coding, provisioning, provider connection or deployment starts. Stop at D12 for the owner's explicit decision.
