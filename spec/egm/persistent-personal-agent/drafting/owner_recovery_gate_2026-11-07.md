# WAL selection: readiness delta and exclusive-owner recovery gate

Date: 2026-11-07 (Asia/Calcutta). Author analysis supporting the next owner choice; not a selected recovery mechanism, new formal architecture section or implementation plan.

## Readiness changes established by the owner

The owner has selected [SQLite WAL with FULL synchronization](decisions/d03_wal_full_profile.md), including checkpoint, WAL-file and coordinated-backup obligations. The [81-row assessment](implementation_readiness_2026-11-07.md) remains an unchanged, evidence-linked historical checkpoint. This addendum supplies the current delta rather than rewriting the earlier unselected gate or its validation hashes.

| Assessment entry | Current disposition after selection | Still preventing implementation readiness |
| --- | --- | --- |
| D03 SQLite engine / PERSIST-01 | Journal/durability profile choice closed: WAL/FULL; overall concrete design remains Partial | Effective settings and supported builds/storage, relational invariants, transaction/connection/error contracts and qualification |
| D02 host-dependent recovery | Initial availability promise unchanged; overall design remains Partial | Declared process/host/storage recovery scope, truthful unavailable state and supported failure assumptions |
| D03 mediated access / SEC-02 | One canonical storage owner and same-process dispatcher selected; exclusive-owner recovery remains Partial | Startup/replacement authority, stale-owner prevention and restore-safe authority establishment |
| D14 / PERSIST-02 | Coordinated direction unchanged; WAL participation now explicit; concrete recovery design remains Partial | Participant cut/gating, engine-supported capture, current controls/consumed approvals/deletion evidence and original-effect uncertainty |
| D06 placement | Same-process direction remains Verified at decision scope only | Final actual-send ordering, credential/egress mediation and crash reconciliation still need concrete contracts and tests |

All other assessment rows keep their recorded meanings. Configuration values remain required inputs where applicable. No runtime qualification or independent/Goldfish closure is added. The requested design-work order now moves from storage-profile choice to supported exclusive-owner recovery and process/deployment assumptions before affected file-level planning can be called ready.

## Why this is an owner boundary

The [D03 access receipt](decisions/d03_ledger_owner_access.md#ten-mandatory-command-and-owner-requirements) reserves exclusive recoverable ownership/fencing; it says process death or a file lock alone does not establish every guarantee. [D14](decisions/d14_coordinated_backup_boundary.md#ten-mandatory-backup-and-restore-requirements) requires old-authority refusal and current controls after restore. [The readiness work order](implementation_readiness_2026-11-07.md#dependency-ordered-blocker-closure) explicitly places supported host/process recovery next.

An incrementing value stored only in a restored old ledger cannot by itself establish that newer authority never existed. Likewise, the current design cannot promise safe automatic takeover merely because a connection, heartbeat or lease times out. These are consequences of the approved stale-authority and restore requirements, not a newly reproduced defect in a particular implementation.

There are materially different defensible operating boundaries: stop-confirmed recovery with no automatic cross-host takeover, or automatic reassignment backed by an independent live fencing authority. They differ in required trusted dependencies, outage behavior and operator responsibility. This is Rule 13 owner judgment. Exact lock APIs, packet names, retry intervals and schema/index details inside the selected boundary remain engineering work; they are not additional owner questions here.

## One owner choice: initial owner-recovery operating boundary

**Decision:** Which exclusive-owner recovery boundary should the initial formal design develop?

| Option | Mechanism and scope | Trade-offs | Failure conditions and required evidence |
| --- | --- | --- | --- |
| 1. Single-host ownership with stop-confirmed recovery | Support one qualified owner host at a time for the ledger/dispatcher process. Restart/replacement requires authoritative confirmation that the prior owner has stopped or has been effectively fenced; no timeout-only or automatic cross-host takeover. Restore begins closed to new execution and follows an explicitly authorized controlled recovery that invalidates obsolete authority and reconciles current controls/effects before eligible work. | Adds no independent online authority service solely for owner reassignment. Accepts host dependence and potentially operator-assisted downtime, especially after restore or uncertain owner loss. Safe automatic same-host process restart may be designed only when its stop/fencing and current-state prerequisites are established. | Fails if a duplicate/old process or restored host can still dispatch or open storage with competing authority, stop is merely assumed, or restore treats old grants/approvals/control rows as current. Requires exclusive-host/supervision and credential/egress containment proof, confirmed-stop/fence evidence, closed startup/restore and safe unresolved-obligation inspection. Cloned/live old hosts and partition-driven cross-host takeover are outside this initial profile unless separately qualified and approved. |
| 2. Reassignment through an independent live fencing authority | Develop automatic reassignment using a separately maintained trusted live authority for current owner generation/exclusive grants, independent of the restored ledger image. A replacement must acquire current authority; actual storage mutation and effect sending must enforce it. Availability of the required authority is a prerequisite for new work. | Adds a trusted dependency, authenticated grant/revocation protocol, failure/partition handling and operations. Can target automatic recovery across a declared qualified host boundary, but neither uptime nor multi-host storage access is implied. Product/provider/transport and concrete topology remain unselected. | Fails if expired/partitioned owners can still use credentials to send, the authority itself rolls back unsafely, conflicting grants exist, or a cached lease substitutes for current authority. Requires end-to-end fencing at writes and actual send, split-brain/partition/restore tests and declared persistence/availability behavior of the authority. A coordinator or lease name alone proves none of this. |

Neither option is selected, ranked or defaulted. Option 2 is not adoption of an existing Redis coordinator, a new canonical responsibility database or a competing parent authority. The canonical ledger remains the sole parent state authority, with exactly one current ledger-owning/dispatch process; any separate fencing role is narrowly scoped process-authority machinery. No provider or extra dependency is installed or selected by preparing this gate.

## Requirements common to either answer

- Preserve D05 separately operated workers and D06 same-process ledger/dispatcher placement. A process restart or owner-host reassignment cannot create a new parent or erase original attempts, reservations or consumption.
- Preserve WAL/FULL on a qualified local storage boundary. Neither option permits workers or multiple hosts to share-open a database file. Replacement storage transfer/capture, if supported, needs the D14 consistency and authority protocol rather than shared-network-filesystem inference.
- Block new execution during restore until current authorization, revocation/control, approval-consumption and correction/deletion facts are established for the affected work. Neither owner approval of a backup nor a fencing generation reconstructs missing newer facts. Where evidence is unavailable, expose the recovery gap and keep affected operations blocked; do not revive old approvals, grants or deleted memory.
- Fence stale owner/worker/dispatcher/memory authority before fresh mutation. Keep databases out of network waits and serialize the final current-authority send boundary against controls. A grant, lock or heartbeat observation cannot replace the complete mechanism.
- Preserve legitimate late external effects and original command/action/attempt identity, unknown outcomes and reservations. No blind resend, silent refund, historical execution or reopening follows from restart, restore or reassignment. Finite retained authority and recovery reserves continue to bound maintenance.
- Define inspectable unavailable/rejected/uncertain/committed outcomes within account/workspace scope. Neither profile promises HA, uninterrupted execution, immediate remote cancellation or survival outside the qualified persistence boundary.

## Work unlocked after the choice

Record the explicit answer as an addendum and derive the smallest concrete startup/replacement/closed-restore protocol consistent with it. Separate a true architecture change from mechanical synchronization and record-layout detail. Then develop the canonical model and atomic command bundles, plus actual-send ordering, under those fixed boundaries. Required current-control evidence and safe blocked outcomes must be specified, not assumed recoverable from an old image.

The public/internal interface, learned-memory publication and cross-store coordinated backup mechanisms remain later consequential bindings where materially different answers exist. No later choice is answered by this gate. Controlled formal sections still require their exact Section Approval Gate; Step 5, independent review, complete-specification approval and implementation authorization remain separate.

[Current verification](wal_profile_validation_2026-11-07.json) records preservation and link/scope checks. No database, process-recovery or failover experiment, application test, new independent review, infrastructure, activation, staging, commit or deployment occurs here. Stop at this one owner choice.
