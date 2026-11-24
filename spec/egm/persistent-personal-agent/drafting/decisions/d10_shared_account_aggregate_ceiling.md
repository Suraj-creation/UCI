# D10: shared-account aggregate ceiling alongside parent and grant limits

Date: 2026-11-05 (Asia/Calcutta). Status: explicit owner-selected allowance-enforcement direction; values, concrete design and qualification remain open. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and scope

The owner states:

> I select **Option 2 — Also enforce an explicit shared-account aggregate ceiling** for D10.

> The formal design should retain all mandatory per-responsibility and D09 per-use/standing-grant aggregate limits, and additionally enforce a shared account/resource aggregate ceiling across concurrent responsibilities charged to the same explicitly qualified scope.

This answers the [D10 gate](../owner_decisions.md#d10--finite-allowance-scope-and-unknown-cost-policy). It adds shared-account/resource enforcement to the mandatory parent and grant limits; it does not replace or weaken them. This is an enforcement-scope direction only: no numeric budgets, account/payer identities, allocation algorithms, pricing sources, production limits or billing integration are selected or activated.

## Nine mandatory accounting requirements

| Owner requirement | Required formal contract and later evidence |
| --- | --- |
| 1. Whole-parent accounting | Account across children, retries, monitoring, polling, sessions/computer uptime, artifacts, delivery and bounded recovery. Changing worker, session, attempt or host cannot reset the parent account. |
| 2. Trusted qualified scope | Define account/resource/payer scope explicitly using trusted identity and authorization. Unrelated accounts or billing identities are not assumed to share an allowance. A model-supplied payer/account field is not authority to charge or pool resources. |
| 3. All applicable limits together | Enforce parent, D09 per-use/standing-grant aggregate and shared-account limits together. No child, retry, replacement worker or newly created parent can evade or replenish an existing allowance. A new accepted responsibility does not reset shared/grant consumption. |
| 4. Atomic worst-case reservation | Atomically reserve qualifying worst-case permitted consumption before dispatch, including competing workers and overlapping responsibilities. The supported canonical transaction/concurrency boundary must prevent oversubscription; independently updated counters do not establish that guarantee. |
| 5. Idempotent original settlement | Settle actual usage idempotently against the original reservation and effect/attempt identities. Unknown external consumption is neither zero nor refundable without evidence. Retain attributable consumption and settlement provenance. |
| 6. Crash/recovery preservation | Preserve reservations and uncertainty across worker crashes, expiry, replacement, restart and recovery. Prevent lost reservations, oversubscription and double settlement. Lease expiry is not evidence of no spend or no remote effect. |
| 7. Finite recovery reserve | Include a finite recovery reserve within the parent total, under applicable grant/account limits. Exhaustion stops new calls and automated maintenance while preserving receipts, uncertainty and an actionable unresolved obligation; it cannot manufacture successful completion. |
| 8. Missing bound blocks dispatch | If a required limit, trustworthy current pricing or qualifying upper bound is unavailable, block the affected dispatch rather than invent a monetary/resource guarantee. No unsupported cost class receives a silent unlimited fallback. |
| 9. Inspectable shared contention | Record reservations, consumption, settlement, denial and exhaustion, including why shared contention prevents a responsibility from proceeding. Scope diagnostic access to trusted account/workspace/audience without leaking unrelated responsibilities or private billing data. |

The [existing budget contract](../../execution_and_security.md#budget-and-bounded-delegation) remains governing. Applicable limit scopes must be enforced together without losing or double-settling the original consumption. D06 current-authority handoff and approval/precondition checks still apply in addition to allowance; a reservation is not action authority. D07 discovery and D08 command/change interfaces neither reserve automatically nor grant direct access to the ledger or credentials.

D03 transaction/concurrency qualification is a mandatory dependency, including the supported account/grant/parent reservation and settlement operations through the canonical-access boundary used by separate workers. D03's embedded arrangement does not itself qualify shared/multi-host access, atomic multi-scope updates, restore or recovery. No engine, schema, index, lock/transaction protocol, allocator, counter layout or budget service is selected here.

## Inputs and qualification still required

No numeric money, token, time, concurrency, retry, byte, attention or other values are authorized. Explicit account/resource/payer mapping, production bounds, pricing/usage support, unknown-cost escalation and shared contention/recovery allocation remain owner-input and formal-design dependencies. U2 fixture numbers are not production defaults. No billing account is linked, priced or charged by this receipt.

Required later evidence includes concurrent parent/grant/account reservation races; overlapping responsibilities under the same qualified scope; correct isolation between unrelated scopes; unknown usage and late receipts; idempotent settlement/replay; worker/authority restart and restore; held reservation recovery; refusal to refund merely on expiry; and finite recovery/exhaustion behavior. Every result must preserve the original responsibility, action/effect, attempt and reservation correlations. These are design/acceptance requirements, not tests executed here.

The existing [execution evidence](../technical_evidence.md#e3-execution-grants-and-specialist-boundaries) and [sandbox evidence](../technical_evidence.md#e4-sandbox-background-work-and-control) describe narrower turn/process controls, not a qualified cross-responsibility accounting implementation. No comparison, monetary guarantee or runtime qualification follows from an owner-selected enforcement direction.

## Preserved decisions and evidence

[D01-B](d01_independent_admission.md), [D02-A](d02_host_dependent_recovery.md), [D03-B](d03_dedicated_embedded_ledger.md), [D04 E-A](d04_native_bounded_execution.md), [D05](d05_separately_provisioned_workers.md), [D06](d06_trusted_uci_dispatcher.md), [D07](d07_canonical_polling.md), [D08](d08_separate_responsibility_interface.md) and [D09](d09_reusable_bounded_standing_admission.md) remain governing and byte-identical. D09's narrow and reusable grant mechanisms are both preserved; this decision creates no actual grant or policy. D03 and D06 qualifications and the D07/D08 boundaries remain mandatory and unchanged.

The complete approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; reconciliation, original decision bodies, reviews, provenance and prior validation records remain unchanged. [D10 verification](../d10_validation.json) records fresh local identity/preservation/link checks, not newly run historical checks. No staging, commit or branch/history change occurs; context HEAD is not claimed to contain the approved working-tree artifacts.

All five pillars, UCI foundations and sole parent authority, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their definitions/evidence/status. Isolated-computer scenario C remains mandatory and unpassed. No policy activation, runtime qualification, independent/Goldfish review or historical closure is claimed.

## Next active gate: D11 learned-memory write/conflict discipline

The existing [D11 register entry](../owner_decisions.md#d11--learned-memory-writeconflict-discipline) supplies the next single owner choice under installed `egm-draft` rule 13. D11 remains unselected.

**Decision:** Which learned-memory write/conflict discipline should the initial formal design develop for separately operated background writers?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. One durable scoped logical write owner | Route learned-memory mutations for the qualified account/workspace/memory scope through one current logical owner, with durable command/ownership recovery and fencing of replaced owners. Workers submit authorized proposals rather than bypassing that write boundary. It need not be a permanent agent or separate service. | Centralizes ordering within a scope; adds write-owner availability, queued-command, failover and recovery obligations. A logical owner does not imply one unrecoverable process or a new physical store. | Fails if multiple owners or direct writers can publish concurrently, accepted writes disappear on restart, or stale replay resurrects corrected/deleted memory. Requires qualified ownership/fencing, idempotent recovery and D12/D14 correction/deletion/restore semantics. |
| 2. Qualified versioned cross-process compare/update | Permit writers through a genuinely atomic expected-version update boundary, with explicit conflict detection/resolution and bounded retry. A stale write cannot silently replace a newer correction/deletion; concrete merge, versioning and storage mechanisms remain open. | Supports explicitly coordinated concurrent writers; adds version/conflict semantics, contention/retry bounds and backend qualification. No throughput or cost advantage is established by the label. | Fails if compare/update is merely a client read/check/write race, conflicts are silently overwritten, retry is unbounded or old data returns after deletion/restore. Requires proven cross-process conditional writes and an explicit conflict policy consistent with current scope, provenance and D12/D14. |

Both keep learned personal memory separate from task evidence/instructions and the canonical responsibility/effect ledger. Current identity/workspace/audience authorization, source/producing-work provenance, owner correction/deletion and derived-copy handling remain required. Neither a process-local lock nor atomic file replacement alone qualifies either discipline. Neither selects a database, file layout, writer process, queue, conflict algorithm, retention duration or deletion promise.

Both must remain compatible with D03's supported boundaries, D05's worker lifetime, D06 mediation for admitted mutating paths and D10 finite accounting. D11 does not choose D12's data-governance promise or D14's backup/restore guarantees; those remain coupled dependencies. Do not create a memory service or move canonical responsibility into memory merely because the write contract needs an owner/version.

The preserved [E5 inspection](../technical_evidence.md#e5-artifacts-memory-and-manual-planning) identifies process-local memory locks and file publication, not a qualified cross-process write/conflict contract. Required future evidence includes two writers racing from the same version; owner correction/deletion racing stale updates; replaced-owner refusal; crash before/after commit/acknowledgement; bounded duplicate/conflict replay; cross-user denial; and restore without silent resurrection or lost provenance. No such test, source experiment or migration is run here.

No D11 option is preferred or selected. D03/D06/D07/D08 qualification, D09 actual policy inputs, D10 numeric/scope/pricing/escalation and transaction qualification, and D11-D14 remain open. The full Implementation Specification remains incomplete and unapproved. No Detailed Implementation, policy activation, coding, migration, provisioning, provider connection or deployment starts. Stop at D11 for the owner's explicit decision.
