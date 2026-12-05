# D06 follow-up: one deployment-wide control/send arbitration boundary

Date: 2026-11-07 (Asia/Calcutta). Branch: `work`. Context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. Status: explicit owner-selected arbitration scope; concrete protocol expression and qualification remain required.

## Exact owner choice

The owner answers the immediately preceding D06 scope gate with:

> **One deployment-wide arbitration boundary:** simpler coordination coverage; contention can delay unrelated accounts’ controls and sends.

This selects Option 1 of [the prepared control/send arbitration gate](../d06_control_send_scope_gate_2026-11-07.md). The answer chooses the coordination scope within the already selected qualified UCI ledger-owner/dispatcher process. It does not reopen the one deployment-wide SQLite database, separate worker lifetimes, owner-mediated access, logically separate ledger/dispatcher roles or single-host stop-confirmed recovery.

## Governing direction and binding conditions

1. Develop one deployment-wide non-database arbitration boundary shared by all canonical changes that can invalidate a send and by every admitted final effect handoff. Parent/action/approval/reservation, shared allowance/grant/payer, identity/workspace/link, worker/fence and recovery/restore changes are included. An unclassified prerequisite-changing path cannot bypass it.
2. Keep the required canonical intent, authorization/approval consumption, reservations and original disposition atomic in the dedicated database. End database transactions before provider network operations. The separate arbitration boundary may cover the bounded local handoff; it cannot wait for arbitrary remote completion or turn a committed intent into a reusable send permit.
3. At actual irreversible handoff, enforce current actor/account/workspace, parent/scope/control/action, claim/fence/incarnation, grant/binding, approval/preconditions, expiry and reservation requirements. Enqueue, ACK, coroutine creation, task scheduling or an early SDK permission check does not establish that boundary. Hidden retry/reconnect/redirect cannot issue later from cached authority.
4. Preserve complete mediation of mutation-capable credentials, ambient permissions and alternate egress. Process placement or arbitration alone does not qualify confinement. Time expiry and external-source revocation still need qualified actual-hook/current-authority coherence; if unavailable, the affected autonomous mutation class remains unsupported.
5. Accept the shared contention/control-delay exposure across accounts. Require finite admission, transaction/cleanup/handoff and control-service bounds with truthful refusal/unavailability. No throughput, maximum stop latency, HA, RTO/RPO or continuous-availability promise is approved by the choice.
6. Preserve original action/attempt/reservation, consumed approval, legitimate late effects and uncertain outcomes across cancellation, replacement and restart. A pre-issue crash may remain unknown; no blind resend, silent refund, implicit resume/reopening or unbounded terminal maintenance follows.

Retain complete overlapping authority-key arbitration for explicit evidence-backed reconsideration if later concurrency/operating requirements justify its dependency-coverage, key-change and deadlock/recovery obligations. It is not an automatic fallback after contention. No new service, database, external gateway, authority, host or cross-host takeover is selected here.

## Authorized derivation and next gate

The next work derives the integrated logical control/handoff sequence, operation-route coverage, lock/transaction ownership obligations, deadline/revocation/credential qualification, failure cuts and objective tests within this scope. The exact Python/executor/transport primitive, supervisor/confinement implementation, external authority bridge and public/internal protocols remain unselected or unqualified where reserved. A materially different trust/dependency/support boundary returns to its owner gate.

The preceding complete approved draft is 143,819 bytes, SHA256 `ae33d9820f022d9b9f46799a653d99dd49978db051d4e9db5ffd269c9381606d`. The new [Technical Plan continuation](../../../design_draft.md#technical-plan-continuation-deployment-wide-control-and-effect-handoff) must preserve that whole draft as an exact prefix and receive its own Section Approval Gate. This scope choice is not approval of that subsequent section or of a working send primitive.

[Current verification](../d06_handoff_validation_2026-11-07.json) binds the exact owner receipt, appended candidate, prior prefix and preservation evidence. All earlier decisions/approvals/research/validations, the 81-row assessment and CAP/LOCAL-W/A-G/B-LR/GF statuses remain preserved. No Step 5, application/database operation, dependency installation, provider connection, activation, provisioning, deployment, staging, commit or unrelated-checkout change occurs.
