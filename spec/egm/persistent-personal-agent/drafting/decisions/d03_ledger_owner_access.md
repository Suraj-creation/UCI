# D03 follow-up: canonical access through a ledger-owning UCI process

Date: 2026-11-05 (Asia/Calcutta). Status: explicit owner-selected canonical-access/writer architecture direction; concrete engine, protocol and qualification remain open. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and scope

The owner states:

> I select **Option 2 — Canonical access mediated by a ledger-owning UCI process**.

> The formal design should establish one qualified ledger-owning UCI process that accesses the dedicated embedded responsibility ledger and mediates authenticated, scoped commands and polling/discovery queries for separately operated workers.

This answers the [access/writer follow-up](d14_coordinated_backup_boundary.md#next-required-gate-d03-canonical-access-and-writer-boundary) within the approved D03-B arrangement. Other workers must not directly open, read or write canonical ledger storage, including for polling. They use the qualified command boundary. UCI retains exclusive canonical responsibility ownership and lifecycle authority; the owner process is a UCI access/storage role, not an independent personal agent or authority.

The choice does not select an engine, schema, file path, concrete process implementation, transport, host, provider or topology, nor imply multi-host/shared-network-filesystem support. It does not place the effect dispatcher, memory writer, public API or user interface in that process. One current qualified owner and its replacement/fencing behavior must be designed; no permanent PID or implemented failover is inferred.

## Ten mandatory command and owner requirements

| Owner requirement | Required formal contract and later evidence |
| --- | --- |
| 1. Authenticated command identity | Define authenticated command identity, account/workspace scope, permitted operation and caller role. Untrusted request/model fields do not confer authority or select another account's ledger. |
| 2. Current canonical checks | Enforce current canonical authorization, responsibility/scope/record version, control state, grants, limits and applicable policy at command acceptance and mutation. A once-authenticated caller or cached eligibility result is not current permission. |
| 3. Durable commit authority | Durable canonical commits are authoritative. Ephemeral queues, acknowledgements and worker-local state never substitute for committed responsibility state; D01's complete accepted bundle still precedes an accepted responsibility receipt. |
| 4. Distinct receipt/disposition/effect facts | Distinguish command receipt, command acceptance, durable disposition, polling observation and completed external effect. Neither a query result nor transport/command acknowledgement proves a claim, effect or responsibility completion. |
| 5. Idempotent interrupted-command recovery | Recover retries, duplicate submissions, interrupted commands and lost acknowledgements against their original qualified command identity without duplicate admission, reservation or mutation. Missing replies are not permission to submit a second logical operation blindly. |
| 6. Exclusive recoverable owner | Define failure, restart, recovery and fencing so two processes cannot simultaneously exercise conflicting ledger ownership or stale mutation authority. Qualify ownership/commit/epoch transitions; process death or a file lock alone does not establish every required guarantee. |
| 7. No unavailable-owner bypass | If the owner is unavailable, other workers cannot open/read/write storage directly or use an alternative unqualified writer. Preserve supported committed state and honest stale/unknown observations; do not authorize fresh work from a local cache or projection. |
| 8. Coordinated backup participation | Coordinate owner mutations and participating operations with D14's gated/drained/reconciled consistent boundary. Capture/export and recovery access must respect the qualified ownership boundary; no independent worker file-copy path is granted here. |
| 9. All D01-D14 invariants | Preserve canonical admission/control, allowances, approval consumption, memory authority separation, effect uncertainty and original-attempt reconciliation. The owner process is not automatically the effect sender; D06 remains mandatory at actual mutating-effect handoff. |
| 10. Scoped inspectable failure/recovery | Define durable/uncertain/rejected/unavailable outcomes and recovery inspection within authorized account/workspace scope. Do not expose unrelated records or present owner unavailability as successful command execution or live progress. |

The design must state acceptance/commit/disposition boundaries and how current authorization, idempotency, reservations and ownership fencing remain correct across interrupts. Polling queries use this command boundary under D07, but observing work does not establish ownership. The specific serialized command/transaction/epoch protocol remains open; a single process label is not qualification.

## Preserved architectural boundaries and retained alternative

D03-B remains a dedicated embedded canonical repository ownership/lifecycle boundary. D05 keeps separately provisioned worker lifetime; D06 keeps the trusted dispatcher with current authority at actual effect dispatch; D07 keeps canonical polling; D08 keeps a separate user-facing responsibility command/change contract; D10 keeps parent/grant/shared-account accounting; D11 keeps its separate scoped logical memory write owner; and D14 keeps coordinated backup. Co-location or sharing their process implementation is not inferred.

Retain Option 1, qualified same-host multi-process repository access, for explicit reconsideration if evidence demonstrates a material reliability or operational advantage without weakening canonical authority, transactions, fencing or backup guarantees. It is not an automatic fallback when the chosen owner is unavailable. No worker receives direct storage access through this receipt.

The complete approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`. D01-B through D14 receipt bytes, approved reconciliation, original register decision bodies, reviews/provenance/prior validation, U2 and source study remain unchanged. Earlier access-profile-pending statements retain their checkpoint meaning. [Current verification](../d03_access_validation.json) records fresh artifact/source/preservation checks. No staging, commit, branch switch or history rewrite occurs; context HEAD is not claimed to contain the working-tree artifacts.

All five pillars, existing UCI foundations, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their actual definitions/evidence/status. Real isolated-computer C remains mandatory and unpassed. No implementation, policy/backup activation, runtime qualification, independent/Goldfish review or historical closure is claimed.

## Next consequential gate: D03 embedded ledger engine

The installed `egm-draft` rule 13 reserves defensible architectural alternatives to the owner. Step 5 cannot leave impactful choices unresolved; the existing D03 receipt explicitly leaves engine/schema/support qualification open rather than mechanical. Selecting mediated access resolves one such boundary, not the engine. No Step 5 or full-specification approval is inferred.

A bounded [engine evidence study](../d03_engine_evidence_2026-11-05.md) was prepared for this gap: current repository dependency/storage reads plus primary Python/SQLite and py-lmdb documentation. This is new analysis, not historical reviewer evidence, a package installation or a database experiment. The two engine directions below remain unselected and unranked.

**Decision:** Which embedded engine should the formal design develop for the dedicated ledger behind the selected owner process?

| Option | Mechanism and local implications | Trade-offs and failure/qualification conditions |
| --- | --- | --- |
| 1. SQLite relational ledger | Develop the dedicated ledger with SQLite SQL transactions, using the existing Python SQLite ecosystem as a reuse seam. Reuse engine/transaction knowledge, not conversation-store lifecycle or authority. | Actual canonical commands/schema, uniqueness/version/allowance invariants, connection ownership, error/unknown-commit behavior, durability settings and D14 coordination still need design/qualification. Existing session transactions do not implement this ledger or prove overall cost, latency or safety. |
| 2. LMDB transactional key/value ledger | Develop the dedicated ledger as transactional ordered key/value records behind the same owner, with a newly qualified Python binding and explicit application-owned record/query/index mapping. | Introduces a direct engine/binding dependency and new data-format, index/invariant, capacity and migration support work. Its transaction primitives do not supply UCI permissions or business constraints. No workload advantage is demonstrated; actual engine/binding versions and D14 integration remain unqualified. |

Both directions preserve the selected embedded arrangement and mediated owner boundary; neither chooses a schema, journal/sync/connection configuration, binding version, binary format, API protocol, file path, host/provider or migration mechanism through this gate. Neither exposes storage to other workers. Both must meet D01 atomic admission, current version/control, claim/fencing, D10 reservation/settlement, approval/disposition and coordinated-backup requirements. An engine's single-store transaction or backup primitive is not a complete current-authority sender or multi-store recovery proof.

No engine is selected or preferred. This comparison does not universally reject other engines or reopen D03-A/D03-C arrangements; additional materially different proposals need their evidence/owner gate. Concrete command/handoff protocols, support matrix, remaining qualification and explicit policy/configuration inputs remain open. Stop for the owner's engine decision. The full Implementation Specification is incomplete and unapproved; no later formal section, Detailed Implementation, coding, migration, provisioning, backup/policy activation, provider connection or deployment begins.
