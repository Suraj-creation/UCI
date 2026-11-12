# D03 recovery follow-up: single-host, stop-confirmed owner replacement

Date: 2026-11-07 (Asia/Calcutta). Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. Status: explicit owner-selected initial recovery boundary; concrete enforcement and qualification remain required.

## Exact owner decision

The owner states in this conversation:

> **Single-host, stop-confirmed recovery:** replace the owner only after it is confirmed stopped or effectively fenced. Restore may require operator assistance and reconciliation before execution resumes.

This selects Option 1 of the [exclusive-owner recovery gate](../owner_recovery_gate_2026-11-07.md#one-owner-choice-initial-owner-recovery-operating-boundary). The choice is operational scope and authority, not proof that current UCI already enforces it or permission to restart/restore a running system.

## Governing initial boundary

1. Support one qualified ledger-owner/dispatcher host at a time. Exactly one current qualified UCI process owns raw ledger access and the logically separate trusted dispatcher. D05 workers keep separately operated lifetimes and owner-mediated access; D11's logical memory owner is not co-located by this choice.
2. Replacement requires authoritative confirmation that the old owner has stopped or is effectively fenced from canonical mutation and fresh effect dispatch. A timeout, failed heartbeat, missing connection, lease expiry, PID observation or database lock by itself is insufficient proof of the complete boundary. If stop/fence cannot be established, remain unavailable to new execution.
3. Safe same-host restart may be designed when the qualified supervision, exclusive-access and current-state prerequisites are demonstrated. No automatic cross-host takeover, cloned live old host or partition-driven reassignment is included. A new host/authority mechanism requires explicit reconsideration and qualification.
4. Restore starts closed to new execution and follows explicitly authorized controlled recovery. Establish obsolete-authority invalidation and current authorization/control, approval-consumption, correction/deletion and effect facts for affected operations before eligible work. Operator assistance may be necessary. Missing newer evidence stays a visible blocking gap; an old snapshot or new generation alone does not reconstruct it.
5. Preserve WAL/FULL, bounded checkpoints and D14 coordinated capture across participating state. Keep database transactions ended before network operations and enforce current authority at the actual non-bypassable send boundary. Storage recovery is not proof of external send/no-send.
6. Preserve original parent/command/action/attempt identities, reservations, consumed approvals, late receipts and unknown outcomes. No blind resend, refunded unknown spend, historical auto-execution, silent reopening or implicit resume follows. Retained authority and finite recovery/aggregate reserves continue to bound maintenance.

The selected boundary accepts host dependence and potentially operator-assisted downtime. It does not select a supervisor, operating-system lock API, credential implementation, epoch generator, wire protocol, storage path, provider, host product, RTO/RPO or uptime guarantee. Deriving such details must preserve the selected trust boundary; materially different mechanisms return to Rule 13.

## Retained alternative and preservation

Retain Option 2, automatic reassignment through an independent live fencing authority, for explicit reconsideration if operational requirements and evidence justify its additional dependency, persistence, partition and actual-send enforcement obligations. It is not an automatic fallback after owner unavailability or an adoption of an existing Redis coordinator. No separate authority service, host or provider is introduced here.

D01-D14, mediated ledger access, SQLite, [WAL/FULL](d03_wal_full_profile.md) and [same-process dispatcher placement](d06_colocated_ledger_dispatcher.md) remain governing and unchanged. UCI remains sole canonical parent authority. Earlier receipts, approvals, reviews, provenance, validation, U2 and source study remain byte-identical. All CAP/LOCAL-W/A-G/GF statuses remain unchanged; actual isolated-computer C remains mandatory and unpassed.

## Authorized continuation and next gate

The next work derives the bounded canonical identity/model, command transaction and startup/closed-restore contracts under these selected boundaries. A new Technical Plan continuation in [the formal draft](../../../design_draft.md) is subject to its exact Section Approval Gate. Appending that section preserves the prior approved full draft as an exact byte prefix; it does not retroactively approve the new content.

[Current verification](../d03_recovery_validation.json) records the original approved hash, appended candidate identity and preservation evidence. This receipt does not approve the resulting section, Step 5, complete specification, implementation, database operations, dependency installation, migration, backup activation, provider connection, provisioning, deployment, staging or commit.
