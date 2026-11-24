# D01: independent responsibility admission

Date: 2026-11-04 (Asia/Calcutta). Status: explicitly approved governing design policy, not implemented/qualified behavior. Decision context: `30988bcdca99e2fc49237e6de4715dc90c7f70cf` on `work`.

## Owner decision and scope

The owner states:

> **D01 decision: Option 2 — Independent responsibility admission.**
>
> I approve independent responsibility admission as the governing design policy.
>
> UCI's canonical responsibility boundary must atomically commit the accepted responsibility, accepted scope and initial revision, idempotency identity, initial lifecycle state, durable dispatch eligibility and durable projection intents before returning an accepted receipt.

This is the current conversation's explicit decision, not an inference from the word "independent," a section approval, a reviewer verdict or a selection of a database/platform. It answers the [D01 gate](../owner_decisions.md#d01--decided-independent-responsibility-admission) prepared at the context commit. The [approved design bodies](../../../design_draft.md) remain unchanged; this later decision record governs the formerly open commit/receipt policy.

## Canonical atomic admission contract

Before an accepted receipt is returned, one qualified canonical commit must establish all of:

1. Accepted responsibility and its authoritative owner/scope identity.
2. Accepted scope and initial revision.
3. Idempotency identity binding the scoped request and accepted payload.
4. Initial lifecycle state under the approved responsibility lifecycle.
5. Durable dispatch eligibility.
6. Durable projection intents for the associated conversation/cards/interface views.

These are required logical contents of the commit, not a selected schema, physical repository or new service layout. No conversation/card success can substitute for this commit. Its exact implementation and durability/transaction qualification remain open.

Dispatch derives authority exclusively from current canonical responsibility state and the existing scope/grant/allowance/control rules. Projection success is neither a prerequisite for already accepted work nor an independent dispatch grant. Later valid owner controls and security constraints still apply; projection failure itself cannot revoke responsibility.

## User-facing acceptance and projection outcomes

| Known outcome | User-facing contract | Authority and receipt consequence |
| --- | --- | --- |
| Canonical commit confirmed failed | Responsibility not accepted | No accepted receipt or dispatch authority can be manufactured from a conversation/card/view |
| Canonical commit succeeded; projections pending or unavailable | Responsibility accepted, with one durable receipt; explicitly show pending/unavailable projections | Preserve the original parent, accepted scope/revision, idempotency and dispatch identity; projection lag/failure does not lose, duplicate, revoke or complete work |
| Canonical commit succeeded; projections reconciled | Responsibility accepted and projections reconciled | Same responsibility and durable receipt identity; repaired views do not create a second admission or completion authority |

These are acceptance/projection classifications, not new parent lifecycle states. Reconciliation updates projection status, not the accepted receipt identity. A missing/timed-out acceptance response does not prove commit failure: recover the disposition through the same scoped idempotency identity before declaring not-accepted or retrying admission. This uncertainty handling carries forward the approved idempotency/recovery constraints rather than inventing another successful outcome.

## Projection ownership and reconciliation

Conversation records, responsibility-linked Task Board cards and other interface views project accepted responsibility. They may be created/repaired asynchronously under the same authenticated scope using idempotent durable intents. Existing unadopted manual cards retain their approved manual-planning behavior and cannot activate work by themselves.

Projection retries preserve the original responsibility and dispatch-eligibility/intent identity. They cannot admit a replacement parent, create extra forward work merely because a view is missing, change accepted scope, revoke accepted work, or independently certify completion. Legitimate new execution attempts remain controlled by canonical state and retain the approved attempt/fence/accounting rules; a projection retry is not such an execution decision.

A delayed view must disclose its freshness/projection condition and obtain current canonical control/approval state before a consequential command. Repair obeys current access/audience rules and cannot use an administrator fallback to bypass lost authority. Canonical receipts and durable discovery remain available through the eventual qualified interface even when a projection is unavailable; interface/transport choice remains open.

## Joint admission and unresolved physical choices

D01-A joint admission is retained as a **conditional future alternative for an explicitly chosen and qualified backend combination**. It is not the governing cross-backend policy and has not been universally rejected. A genuine joint transaction can provide immediately consistent required conversation records, but couples availability, support, migration and lifecycle boundaries. An unavailable conversation backend can then prevent that particular joint admission; an unsupported client read/update sequence cannot be called atomic.

Using such a backend-specific variant requires a future explicit decision and qualification; it cannot become an automatic fallback or change receipt semantics silently. A failed projection in the governing D01-B policy cannot be reinterpreted as failed canonical acceptance after the fact.

D01-B does not select S-B as a complete repository implementation, and it does not reject S-A/S-C. Logical independence can be implemented in co-located storage if the selected design provides the required canonical commit and repair contracts; physical independence or a separate service is not implied. E-A/E-B/E-C and S-A/S-B/S-C remain unselected/unranked/not rejected. Worker placement, execution platform, transport, enforcing handoff, provider and topology remain open.

## Evidence, verification and next boundary

The owner decision establishes the design policy, not runtime qualification. Existing [technical evidence](../technical_evidence.md) and [prior gate evidence](../owner_gate_validation.json) remain unchanged historical records; their earlier pending D01 status describes their snapshots. [D01 verification](../d01_validation.json) checks the new record, unchanged approved bodies and existing evidence/scope. No implementation, new investigation/experiment, provider effect, A-G pass or GF closure is claimed.

The next active gate is [D02: execution-availability promise](../owner_decisions.md#d02--active-gate-execution-availability-promise), following the existing dependency register under the installed `egm-draft` owner-choice rule. It is one current question, not permission to choose infrastructure or begin Detailed Implementation. All previous owner-approved pillars, UCI authority, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 remain carried forward with their evidence/closure limitations.
