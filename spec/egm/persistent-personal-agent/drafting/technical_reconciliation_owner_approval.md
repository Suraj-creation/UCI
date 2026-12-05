# Technical Plan reconciliation approval and separate D05 gate

Date: 2026-11-04. Branch: `work`. Context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. This is a new explicit section-approval record. D05 remains unselected.

## Exact approval and preserved baseline

The owner states:

> I approve the Technical Plan reconciliation in `design_draft.md`, limited to its exact current contents and the verified baseline described in `reintake_corrected_2026-11-04_validation.json`.

> Proceed to the D05 owner-decision gate as a separate decision. Preserve all previously approved decision bodies byte-identically.

Fresh comparisons against [the preserved re-intake validation](reintake_corrected_2026-11-04_validation.json) confirm:

| Artifact/scope | Approved or supporting SHA256 |
| --- | --- |
| Complete `spec/egm/design_draft.md` at the approval boundary | `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64` |
| Technical Plan reconciliation, from its heading up to `## Overview` | `f89670afcbf4e6231da6b926ec6d456df09ba35d482482d8532a846eb178ebfd` |
| Earlier approved body, `## Overview` through original EOF | `5b221d7c4ea6f8cba963fd73ac2c911febea50268a33070cd5235d10376dd209` |
| Re-intake validation record | `1ae8fe8d34009d15219129a70cc8b01fe02e83b10e7dfd4a6c06eb63565cc661` |
| Governing corrected concept | `629839bb0a124b20fda697a9a0d5f8ca9f17ec61ebf90725b8ca2331448dc59c` |

The approval is of the exact reconciliation in that draft context, not the full Implementation Specification. The complete draft is left byte-identical during approval recording, including its pending-review heading and earlier stop wording. Those are pre-approval snapshot labels; this later receipt records the actual decision. The approved working-tree bytes are not claimed contained in context HEAD. No staging, commit or history rewrite occurs.

The corrected concept, all prior approved sections/decision bodies, D01-D04 receipts, original owner-decision register, U2/source study and old validation/review/provenance records are preserved. The prior validation's 23 checks remain historical; [current approval verification](technical_reconciliation_approval_validation.json) records new identity, preservation and link checks separately. No independent/Goldfish review, runtime qualification, A-G/LOCAL-W pass or GF closure is claimed.

## Why D05 is the next separate gate

The installed `egm-draft` Section Approval Gate permits continuing after explicit section approval. Its rule 13, **Owner Decides Architecture**, requires presenting defensible alternatives and asking the owner to choose, without a default or ranking. The installed rule does not choose a worker deployment. The existing [dependency register](owner_decisions.md#d05--worker-placement-and-operational-lifetime) supplies D05 as the next architecture question. This receipt records section approval and presents that existing question; it does not answer it or change the decision bodies.

## D05: worker placement and operational lifetime — awaiting owner choice

**Decision:** Which initial worker placement/lifetime boundary should the formal design develop for E-A native bounded execution?

| Option | Mechanism and boundary | Implications | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Application-host workers | Qualified workers share the application host and application-managed operational lifetime, while all dispatch eligibility and responsibility authority remain canonical. Concrete process/supervision details are not selected here. | Fewer independently operated deployment/identity boundaries. Execution depends on the available application-host/lifetime; an application restart may interrupt work and require qualified recovery. This is no measured cost or reliability ranking. | Fails if an ephemeral asynchronous task is treated as durable dispatch, authority is bypassed, or the host/lifetime is unavailable but progress is advertised. Requires qualified ledger concurrency, durable recovery, reservations, stale-worker rejection and the still-open D06 enforcement boundary. |
| 2. Separately provisioned workers | Workers have a separately operated lifetime and use explicit authenticated access to the same UCI canonical authority. Host location, transport and provider remain unselected; separation does not imply an external agent platform. | Worker lifetime can be independent of a UI/API process, provided the canonical authority/store, worker host and required dependencies remain available. Adds supervision, authentication, coordination, monitoring and operational obligations. | Fails if canonical authority/access is unavailable or unqualified, credentials permit bypass, or separate placement is advertised as continuous availability. D03's embedded arrangement does not itself qualify shared-filesystem/multi-host access: its supported access/concurrency boundary must be established. D06 still governs every new effect handoff. |

Both options retain D02-A host-dependent persistence/recovery. Neither is a continuous-availability, HA, uptime, RTO or RPO promise. A worker that cannot reach the current canonical authority cannot turn an old permit, a projection or a cached observation into new dispatch authority. Already legitimate in-flight effects still require original-attempt reconciliation.

Neither option selects a database engine/schema/storage layout, a concrete worker process/supervisor, transport, trusted sender/gateway, lease protocol, credential arrangement, computer provider, deployment topology or infrastructure budget. Neither qualifies real isolated-computer scenario C. D01-B admission, D03-B embedded ledger ownership and D04 E-A remain governing; E-B/E-C retain their actual conditional dispositions. D05 must not silently change those other decision axes.

## Available evidence, limits and subsequent dependencies

The existing [E2 source record](technical_evidence.md#e2-coordination-recovery-and-observation) identifies separate turn admission/coordination/task-creation operations, process-local and Redis coordination seams, and turn-level worker-loss recovery. The prior re-intake found all 51 recorded source hashes unchanged and freshly reread the bounded interactive-admission/recovery methods. These are retained static observations; this approval step performs no new runtime experiment or repeated architecture investigation. They identify qualification work, not a comparative placement winner.

No measured workload capacity, restart tolerance, host support matrix, multi-process ledger qualification or lifecycle-cost evidence currently selects an option. The owner is choosing a formal-design direction under those limitations. Later design must establish supported lifetime/failure behavior, canonical-access feasibility under D03, finite resource limits, observation freshness and the recovery evidence for the chosen boundary. Do not claim those qualifications already exist merely because an option is selected.

After an explicit D05 decision, the existing register next addresses [D06 enforcing handoff and credential boundary](owner_decisions.md#d06--enforcing-handoff-and-credential-boundary). It remains unresolved now. D03's engine/physical/concurrency/restore follow-ups, D07-D14 and all evidence obligations remain open. The complete Implementation Specification is not approved or implementation-ready. Detailed Implementation, coding, migrations, provisioning, provider connections and deployment remain unauthorized.

Stop at this single D05 choice. No option is preferred, selected or inferred from silence, section approval or the earlier `egm-draft` handoff.
