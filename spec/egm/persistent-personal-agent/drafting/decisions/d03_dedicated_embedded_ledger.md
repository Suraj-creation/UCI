# D03: dedicated embedded responsibility ledger

Date: 2026-11-04 (Asia/Calcutta). Status: explicit owner-approved repository arrangement for formal design; not implementation readiness or runtime qualification. Context commit: `e58ffdbb52cb86df6b21485f132bb991465e05c5`, branch `work`.

## Explicit owner decision

The owner states:

> **D03 decision: Option 2 — Dedicated embedded responsibility ledger.**
>
> I approve a dedicated embedded responsibility ledger as the canonical repository arrangement to develop in the formal design.
>
> The ledger may be co-located with the existing UCI application and execution host. This decision does not require a separate service, server, broker or independently deployed infrastructure. It establishes a distinct canonical repository ownership/lifecycle boundary, not a deployment topology.

This is the current conversation's owner decision answering D03-B in [the live register](../owner_decisions.md#d03--arrangement-decided-dedicated-embedded-ledger). It selects repository ownership/lifecycle and embedded arrangement, not an engine or provider. The approved [design section bodies](../../../design_draft.md) remain byte-identical; this later receipt governs the previously open arrangement choice.

## Canonical ownership and admission

The ledger must authoritatively own accepted responsibilities, accepted scope and revisions, idempotency receipts, lifecycle/control state, durable dispatch eligibility, assignments and attempts, reservations and consumption, action/effect reconciliation, and durable projection/delivery obligations. Committed progress/evidence and version/provenance/assurance references required to reconstruct that account must remain recoverable. This does not choose a new physical evidence/blob store or replace qualified existing content-publication foundations.

It must implement [D01-B](d01_independent_admission.md) as a required design contract: one qualified canonical commit establishes accepted responsibility, accepted scope/initial revision, scoped idempotency identity, initial lifecycle state, durable dispatch eligibility and durable projection intents before an accepted receipt. The engine/transaction implementation is not supplied or qualified by this decision.

Conversation records, responsibility-linked Task Board cards and interface views remain independently repairable projections. They cannot supply responsibility or dispatch authority, lose/duplicate/revoke accepted work through their own failure, or independently complete it. Cross-store projection repair is not a cross-store atomic transaction. Existing unadopted manual cards and ordinary learning/chat retain their prior roles.

## Required formal design work still open

| Required concern | Contract the design must address; not an implementation selected here |
| --- | --- |
| Transaction boundaries | Canonical transactional admission/control, durable dispatch and current-authority handoff boundaries; atomic allowance/approval/effect operations under the approved contracts |
| Identity and authorization | Trusted account/data-workspace scoping for every command/read/claim/receipt/projection; typed content/runner/remote mappings and no model-supplied principal or privileged fallback |
| Durable intent and repair | Persist dispatch/projection/delivery obligations, stable request/action identities and idempotent repair; discovery from canonical records rather than successful views or ephemeral wakeups |
| Versioning, migration and restore | Explicit schema/version compatibility and backup/restore boundary; recover authority epochs without reviving old workers or treating a missing restored receipt as no effect |
| Conversation/projection coordination | Stable links and independently repairable views with observable lag/unavailability; no unsupported cross-store atomicity claim |
| Multi-process concurrency | Define supported writers/processes/deployment/storage boundary and qualify claim/version/reservation contention; embedded does not imply unrestricted safe shared-filesystem or multi-host access |
| Interrupted and uncertain work | Preserve attempts, committed evidence/progress, reservations/consumption and uncertain effects; reconcile/revalidate before safe retry/replacement, including limited terminal maintenance |
| Data governance | Retention, correction, deletion, derived-copy/reference handling and audit obligations compatible with replay/deduplication/effect reconciliation and the promised privacy boundary |

These are continuing design/evidence obligations, not a Detailed Implementation section, file inventory, engine schema, migration script or proof that the guarantees exist. D03 is resolved only at arrangement level. Engine, schema/configuration, concurrency/support matrix and physical/version/restore qualification remain open and cannot be guessed as later mechanical details.

## Deployment independence and explicit non-selections

The ledger may be co-located with UCI's application/execution host. No separate service/server/broker or independent deployment is required. A distinct repository/lifecycle does not decide the number or location of database files, directories, processes or hosts; physical reuse must still preserve the chosen dedicated ownership boundary. Switching back to the existing-repository alternative requires explicit reconsideration, not an unnoticed layout convenience.

No concrete database engine, schema, SQLite configuration, file layout, storage path, worker placement, execution platform, broker, service, provider, deployment topology or infrastructure budget is selected. SQLite's presence in existing code is not a database decision. Host-dependent [D02-A](d02_host_dependent_recovery.md) remains governing; continuous execution is still only a possible future capability. Background workers or computer sessions can operate within qualified host/dependency availability without becoming a new uptime promise.

## Retained alternatives and their trade-offs

| Alternative | Current disposition and reconsideration condition |
| --- | --- |
| D03-A / existing scoped SQLite | Credible retained alternative, not universally rejected. May be explicitly reconsidered if evidence shows the same canonical ownership, transaction, recovery and lifecycle contracts with materially less complexity. Current transaction primitives are static evidence, not that comparative result |
| D03-C / transactional server-backed repository | Possible future arrangement if qualified multi-worker/shared-host access, concurrency, durability or operational requirements justify it. Not assumed necessary, selected or qualified; actual server-side commands and operating/support costs would need evidence |

Existing-storage reconsideration does not automatically adopt D01-A joint admission; D01-B remains governing unless a separate explicit qualified-backend variant is approved. A dedicated embedded realization is now selected under the independent-ledger direction, but no complete physical database implementation is selected. The historical S-A/S-B/S-C status text in the preserved approved sections describes its earlier snapshot; this receipt records the later arrangement decision without rewriting it.

E-A/E-B/E-C and remaining execution/provider choices are unselected, unranked and not rejected. The ledger choice cannot supply a preferred execution platform or winner. No fallback migration or future server adoption is automatically authorized by unmet qualification.

## Preservation, evidence and next gate

[D01](d01_independent_admission.md), [D02](d02_host_dependent_recovery.md), their evidence and all approved section bodies remain unchanged. All five pillars, UCI authority, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their evidence and closure statuses. Source inspection/abstract traces remain distinct from owner choice and runtime qualification. [D03 verification](../d03_validation.json) records local provenance/preservation/link checks only.

The next primary register gate is [D04: execution integration strategy](../owner_decisions.md#d04--active-gate-execution-integration-strategy). The actual installed `egm-draft` rule 13 reserves consequential choices for the owner; the register, not the plugin, supplies this dependency ordering. D04 can compare common ledger-bound contracts without selecting D03's engine or D06's handoff protocol. Those coupled follow-ups remain mandatory before an implementation-ready design, and are not marked complete by advancing the gate.

No Detailed Implementation, application coding, migrations, infrastructure provisioning, provider effects, deployment, runtime qualification or new experiment is performed or authorized. Stop for the single D04 owner-choice review; do not interpret silence or arrangement approval as downstream authorization.
