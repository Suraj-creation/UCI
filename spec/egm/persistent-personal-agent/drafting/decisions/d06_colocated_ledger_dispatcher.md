# D06 placement follow-up: dispatcher and ledger owner in one qualified UCI process

Date: 2026-11-07 (Asia/Calcutta). Branch: `work`. Context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. Status: explicit owner-selected initial placement direction; concrete ordering, containment, recovery and qualification remain open. This is a new working-tree receipt, not an edit to the primary D06 decision or approval of the complete specification.

## Exact owner decision

The owner states in this conversation:

> **Same qualified UCI process as the ledger owner.** Keep the roles logically separate; require safe control/send ordering, complete mediation and crash reconciliation. Database transactions must end before network operations.

This selects Option 1 in the [placement gate](../reconnaissance_d06_2026-11-07.md#d06-placement-one-owner-choice). It is an explicit owner choice, distinct from the previous engineering recommendation and from primary D06's earlier selection of a within-UCI trusted dispatcher.

The canonical ledger-owning role and trusted effect-dispatcher role will share one qualified UCI process in the initial design direction. They remain separate logical responsibilities and interfaces. UCI remains the sole parent responsibility authority. The decision selects neither a concrete executable/supervisor nor its host, transport, driver, database settings, credential mechanism, synchronization algorithm or deployment.

## Binding conditions

1. **Logical separation.** The ledger role alone mediates canonical storage commands, transactions, queries and durable dispositions. The dispatcher alone mediates admitted external mutating effects under current UCI authority. Shared process placement does not merge responsibility records, conversations, learned memory, artifacts or their lifecycle owners.
2. **Complete mediation.** Confined workers, specialists, CLI/computer/file and connected-service paths cannot bypass the trusted dispatcher through credentials, ambient permissions or alternate egress. No new raw database access is granted to separately operated workers. A process label or optional allowlist is not proof.
3. **Safe control/send ordering.** The actual non-bypassable sending boundary must validate current actor/account/workspace, scope/control versions, grants, lease/fence, action/payload, approval/preconditions, expiry and reservations. Pause, revision, cancellation, revocation, replacement and restore must be safely ordered against a fresh send. A committed intent, old approval or cached eligibility result cannot substitute for current authority.
4. **Transactions end before network operations.** Persist the required canonical intent and authorization/accounting facts under their qualified transaction, then end the database transaction before external network operations. Do not hold SQLite transactions/locks while waiting for providers. The separate final check/handoff ordering mechanism remains to be designed; co-location or a commit followed by an unguarded send does not establish it.
5. **Crash reconciliation.** A failure before, during or after a legitimate handoff may leave the external outcome unknown. Preserve original command/action/attempt, reservation, approval consumption and available receipts. Reconcile against that original identity using only qualified provider lookup/idempotency and retained authority. No blind resend, duplicate admission, silent refund or attribution to a replacement attempt follows.
6. **Late effects and stop controls.** A legitimately handed-off effect may finish after pause, cancellation, lease loss or replacement. Retain its uncertainty and record late evidence without silently reopening work. Terminal partial/failed maintenance remains constrained by original identity, current scope/grants, expiry/revocation, finite recovery reserve and aggregate limits; exhausted reserve stops automation.
7. **Combined failure/privilege domain.** Shared process placement couples the roles' availability and compromise exposure. Qualify exclusive owner recovery/fencing and every admitted mutation route. If current authority, containment or ordering cannot be established, the affected autonomous effect class remains unsupported; documenting a weakness cannot waive it.

## Retained alternative and unchanged directions

Retain Option 2, a trusted dispatcher in a separate qualified UCI process using an authenticated, safely ordered owner-mediated handoff protocol, for explicit reconsideration if evidence demonstrates a material isolation, containment or operational need. It is not an automatic fallback after failure. It requires caller identity, durable ordering, current authority at consumption/send, version/expiry/fencing, replay and revocation safety, and uncertain-handoff recovery. Reconsideration requires its own owner decision.

This retained placement alternative is distinct from primary D06's retained external isolated gateway/broker architecture. Neither is selected here. The primary [D06 receipt](d06_trusted_uci_dispatcher.md), [D03 access receipt](d03_ledger_owner_access.md) and [SQLite receipt](d03_sqlite_relational_ledger.md) remain byte-identical; their older pending-placement language keeps its historical meaning.

D01-D14 remain governing at their recorded scopes. D05 workers retain their separately operated lifetime; they do not move into this process. D11's scoped logical memory-write owner is not placed in this process by this decision. D08's public API/UI hosting, physical database layout, multi-host support and D14's participating-store protocol remain unselected. D02 remains host-dependent without HA, uptime, RTO or RPO promises.

All five pillars, CAP-01-CAP-10, U2/LOCAL-W01-LOCAL-W20, A-G including mandatory real isolated-computer C, and GF-01-GF-12 retain their actual evidence/status. No test, independent/Goldfish closure, configured permission or runtime qualification follows from placement selection.

## Verification and continuation

[Placement-record verification](../d06_placement_validation.json) records fresh exact-byte, decision and scope checks. The approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; no formal section is edited by this receipt. Prior approvals, receipts, reviews, provenance, validation, U2 and source study are preserved.

The owner-authorized next work is the implementation-readiness assessment, dependency ordering and proposed coherent drafting/Step 5 path. Recording this answer does not approve those future artifacts, select further architecture or authorize Step 5, implementation, dependency installation, database creation/open, migration, backup/policy activation, provider connection, provisioning, deployment, staging or commits. Stop at the next genuine owner or section gate identified through that assessment.
