# D03 follow-up: SQLite relational responsibility ledger

Date: 2026-11-07 (Asia/Calcutta). Status: owner-selected engine direction recorded from the supplied continuation handover; design and qualification remain open. Branch: `work`; observed HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. This receipt is a working-tree addendum, not a commit or complete-specification approval.

## Owner instruction and provenance

The owner-supplied `pasted-text.txt` handover, Section 8, explicitly states:

> The owner has now explicitly selected Option 1: SQLite relational ledger.

Its Sections 12 and 16 authorize decision reconciliation, recording and documentation validation through EGM. This receipt relies on that supplied instruction; it does not claim independent access to, or authentication of, the earlier conversation. The attachment identity and exact SHA256 are recorded in [the current verification](../d03_engine_validation.json).

Repository reconnaissance found the preceding [D03 access receipt](d03_ledger_owner_access.md) and [engine comparison](../d03_engine_evidence_2026-11-05.md), but no SQLite selection receipt. Their engine-pending wording describes the earlier checkpoint and remains unchanged. This new addendum records the later owner selection without changing historical evidence.

## Selected direction and retained alternative

Develop SQLite as the embedded relational engine for the dedicated canonical responsibility ledger behind the already selected ledger-owning UCI process. Relational identities, relationships, constraints and transactions must support the canonical responsibilities and execution records. Existing Python integration and repository SQLite knowledge are reuse reasons, not proof of ledger readiness or comparative performance.

Separately operated workers submit authenticated, scoped commands and polling/discovery queries through that owner. They must not directly open, read or write database storage. UCI remains the sole parent responsibility and lifecycle authority. This choice neither merges conversation history with the ledger nor moves authoritative learned memory into it.

Retain **LMDB transactional key/value ledger** for explicit reconsideration if measured evidence demonstrates a material advantage that justifies the additional Python binding, application-owned key/index mappings, capacity, format and migration qualification. It is not an automatic fallback on SQLite errors or owner unavailability. The earlier comparison is not rewritten as a ranking or universal rejection.

## Ten mandatory requirements from the owner handover

The following requirements retain the handover's wording and numbering:

1. Define relational schema and canonical identities/relationships across responsibilities, scope/control versions, assignments, attempts, actions/effects, reservations, approvals, evidence and durable dispositions.
2. Define constraints and transaction boundaries for admission, lifecycle transitions, claims, reservations, approval consumption, effect intents and durable command dispositions.
3. Demonstrate atomicity and isolation for concurrent commands submitted through the ledger-owning process.
4. Define handling of busy/locked conditions, interrupted transactions, process termination, crashes and recovery without duplicate admission, reservation or mutation.
5. Specify durability configuration and actual failure assumptions.
6. Define database access profile, ownership, connection lifecycle, transaction scope and direct-access restrictions.
7. Integrate database consistency with D14 coordinated backup, including linked artifacts, blobs and memory references.
8. Preserve D06 dispatch checks, D10 aggregate accounting, D11 logical memory-write ownership and D12 correction/deletion precedence.
9. Define schema versioning, migration, downgrade refusal, integrity verification and interrupted-migration recovery.
10. Establish measurable qualification tests for concurrency, conflicting transitions, reservation conservation, approval consumption, effect uncertainty, crash recovery, backup/restore and stale-authority refusal.

These are binding formal-design and later qualification obligations. Recording them does not supply a schema, demonstrate atomicity, run failure tests or qualify SQLite for AVEN. [The technical reconciliation](../d03_sqlite_reconciliation_2026-11-07.md) traces the transaction, external-effect and recovery implications and classifies remaining work.

## Unselected bindings and preserved scope

The following remain unselected: SQLite version; schema details; journal mode; synchronous/durability settings; filesystem and storage profile; connection strategy; transaction implementation; concrete process; host and deployment topology. No API/transport, driver choice, credential protocol, ownership/fencing algorithm, migration mechanism, numeric policy or recovery target is selected by this engine receipt.

The ledger owner, D06 trusted effect dispatcher and D11 logical learned-memory write owner remain distinct roles. Engine selection does not place them in one process. D05 separately operated worker lifetimes, D07 canonical polling and D08 separate linked responsibility interface remain governing. D02 stays host-dependent without a continuous-availability promise.

Every autonomous mutating effect still needs current authority at the actual non-bypassable dispatch boundary. A committed intent, reservation, consumed approval, cached permit or SQLite writer lock cannot replace that check. Legitimate in-flight effects retain original action/attempt identity, reservation and uncertainty through pause, cancellation, replacement and restore; missing evidence cannot authorize blind resend. Terminal partial/failed maintenance retains its scope, expiry, revocation, recovery-reserve and aggregate limits.

All D01-D14 decisions and the D03 access receipt remain unchanged. The complete approved draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; the corrected concept remains `629839bb0a124b20fda697a9a0d5f8ca9f17ec61ebf90725b8ca2331448dc59c`. Earlier section approvals apply to their recorded bytes only. No new formal section has been written or approved here.

The five pillars, UCI foundations, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their definitions and evidence/status. Actual isolated-computer scenario C remains mandatory and unpassed. Documentation checks are neither runtime qualification nor independent/Goldfish review.

## Next required owner gate: D06 dispatcher and ledger-owner process boundary

The installed `egm-draft` Rule 13 reserves consequential alternatives to the owner; Step 5 requires impactful choices resolved. It does not prescribe the order of AVEN's follow-ups. The existing [D06 receipt](d06_trusted_uci_dispatcher.md) explicitly leaves its hosting process and serialized handoff unresolved; the [D03 access receipt](d03_ledger_owner_access.md) explicitly declines to co-locate the dispatcher. This is the next dependency-based gate because it determines where current canonical authority is ordered against the actual effect handoff. SQLite does not resolve it.

**One decision:** Which process boundary should the formal design develop for the trusted UCI effect dispatcher relative to the ledger-owning UCI process?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Same qualified UCI process | Place the ledger-owning role and D06 trusted dispatcher in the same qualified UCI process, preserving separate logical roles. Develop serialized ordering between canonical controls and the final authority check/effect handoff. | Shares a process failure and privilege boundary; avoids a separate inter-process handoff for these roles but couples their availability, containment and supervision. No measured safety, cost or latency advantage is claimed. | Fails if concurrency or a side path bypasses current checks, credentials escape confinement, stale ownership survives restart/restore, or a crash loses effect uncertainty. Requires qualified ordering/fencing, containment and original-effect reconciliation; co-location alone proves none of them. |
| 2. Distinct qualified UCI processes | Keep the ledger-owning role and the within-UCI trusted dispatcher in distinct processes. Develop an authenticated owner-mediated protocol that orders current canonical controls against actual dispatcher handoff without direct database access by the dispatcher. | Keeps process lifetimes and privilege domains distinct; adds inter-process ordering, authority, failure, replay and recovery obligations. This is not adoption of the retained external gateway/broker alternative or permission for multi-host deployment. | Fails if a stale check or transferable permit allows a later new send, either side bypasses the owner, partitions create conflicting authority, or interrupted handoff is blindly retried. Requires a concrete, qualified protocol; an RPC check followed by an unguarded send is insufficient. If qualification fails, affected autonomous mutation stays unsupported. |

Neither option is selected, ranked or defaulted. Both preserve D06's within-UCI trusted dispatcher and D03's exclusive storage owner, D05 separate workers and D11's separate logical memory authority. Neither holds database locks across provider dispatch: the governing execution contract keeps dispatch outside database locks. Formal design must explain the separate serialization/handoff boundary, durable intent and crash ambiguity; database and external service changes are not one atomic transaction. Neither option promises immediate remote cancellation or exactly-once external effects.

After this choice, concrete protocols, storage durability/support, separately versioned command/change contracts and remaining consequential bindings still need their own evidence and gates. The full Implementation Specification remains incomplete and unapproved. No Step 5 transition, installation, application code, database/schema creation, migration, backup/policy activation, provider connection, provisioning, deployment, staging or commit is authorized by this receipt. Stop at this single owner choice.
