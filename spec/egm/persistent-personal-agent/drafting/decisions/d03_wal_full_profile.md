# D03 storage profile: SQLite WAL with FULL synchronization

Date: 2026-11-07 (Asia/Calcutta). Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. Status: explicit owner-selected design profile, not an activated configuration, qualified implementation or complete-specification approval.

## Exact owner decision and scope

The owner states in this conversation:

> **WAL + FULL synchronization:** supports overlapping reads and writes; requires checkpoint, WAL-file and backup coordination.

This selects Option 1 of the [SQLite journal/durability gate](../implementation_readiness_2026-11-07.md#next-single-owner-gate-sqlite-journal-and-durability-profile): develop the dedicated canonical SQLite responsibility ledger using WAL and `synchronous=FULL` on the qualified local-storage/OS boundary described there. It is an answer to that gate, not permission to open a database or execute a PRAGMA.

The ledger-owning and trusted dispatch roles remain logically separate inside the [same qualified UCI process](d06_colocated_ledger_dispatcher.md). Other workers access canonical records only through the selected authenticated owner boundary, not by opening SQLite storage. Worker lifetimes and possible locations remain separate from the database access profile.

## Required design and qualification consequences

1. **Effective settings and compatibility.** Specify the exact engine/driver/Python/OS/filesystem support matrix, verify the effective WAL and FULL settings for each applicable connection, and reject unsupported or ineffective configurations. Select a compiled build containing applicable WAL correctness fixes, including the documented WAL-reset fix where relevant. No exact release, driver or installed-binary compatibility is selected or proved here.
2. **Durability assumptions.** Target acknowledged canonical commit durability across process/OS crash and power loss only within the declared, qualified storage stack that honors locking and synchronization and retains its storage. Do not promise survival of destroyed/corrupt storage, HA, continuous availability, universal RPO/RTO or outage-time progress. Missing evidence must block the corresponding claim.
3. **Bounded readers and checkpoints.** Define writer serialization, reader/snapshot lifetime, checkpoint ownership/modes, bounded work and WAL growth/space monitoring. Long readers, checkpoint contention or space exhaustion require explicit bounded/unavailable dispositions, not silent weakening of durability or lost command outcomes. Tuning values remain evidence-based design/configuration, not invented production defaults.
4. **Busy and interrupted commands.** Specify connection lifecycle, bounded busy/locked handling, transaction cleanup and recovery of original durable command dispositions. A timeout or lost reply is not proof of failed commit; preserve scoped command identity and do not duplicate admission, reservations or mutation on retry.
5. **Canonical transaction domain.** Qualify atomic admission, lifecycle/claim versions, all applicable reservations, one-time approval consumption, effect intents and durable dispositions under the chosen canonical boundary. WAL does not establish atomic updates across independent stores, files or providers. A layout that splits an atomic business invariant needs an explicit qualified coordination design, not an assumption about attached databases.
6. **WAL/file and D14 capture coordination.** Define the supported database/WAL/checkpoint and backup sequence through the owner, with a consistent engine-supported database capture and coordinated participating artifacts, blobs, memory and control versions. Do not presume a database-file-only copy is sufficient, indiscriminately delete side files, or call an engine backup an integrated recovery proof. The selected direction remains D14 coordinated backup, not live-backup adoption.
7. **Restore and authority.** Gate relevant operations, preserve legitimate in-flight and unknown effects, original identities, reservations, approval consumption and delivery dispositions, and establish current control/correction/deletion evidence before eligible execution. Fence old worker, dispatcher and memory authority. An old restored counter or missing receipt cannot prove current authority or no remote effect. The concrete exclusive-owner/restore protocol remains open.
8. **Actual-send enforcement.** WAL/FULL never replaces D06 current-authority checks and race-safe control/send ordering. Database transactions end before network operations. Preserve durable intent and original-attempt uncertainty across before/after-send failures; no cached permit, blind resend, silent refund or reopening follows.

The engine facts motivating these obligations are in the [previous official-source assessment](../implementation_readiness_2026-11-07.md#next-single-owner-gate-sqlite-journal-and-durability-profile), including SQLite's transaction, WAL, synchronization and storage-assumption references. This receipt records the owner's profile decision and derives required AVEN design work; it claims no new database experiment, hardware test or independently reviewed proof.

## Retained alternative and unchanged boundaries

Retain Option 2, rollback journaling with `journal_mode=DELETE` and `synchronous=EXTRA`, for explicit reconsideration if qualified evidence demonstrates a material operational or compatibility need. It requires its own bounded reader/writer, journal, synchronization and recovery proof. It is not an automatic fallback after a busy result, checkpoint failure or corruption. No fallback to NORMAL/OFF, another engine or direct worker storage access is authorized.

D01-D14, mediated access, SQLite engine and same-process dispatcher placement remain unchanged at their recorded scope. The D11 logical memory owner and D08 public interface are not co-located or assigned a physical store by this profile. D05 separate worker lifetime and D02 host-dependent availability remain governing. Exact database schema/path, driver/build, connection implementation, process executable, host/provider, restart/restore authority source, public/internal transport, backup schedule and numeric operational policy remain unresolved where previously reserved.

The approved complete draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`. Prior receipts, formal sections, validations, reviews, provenance, U2 and source study remain unchanged. The earlier readiness assessment is preserved as its pre-selection checkpoint. No CAP, LOCAL-W, A-G or GF result changes; real isolated-computer C remains mandatory and unpassed.

## Continuation and verification

[The current readiness delta and next gate](../owner_recovery_gate_2026-11-07.md) close the profile-choice portion of D03/PERSIST-01 while retaining their concrete design and qualification blockers. The dependency-ordered next owner boundary concerns exclusive owner recovery and supported reassignment, not another journal setting.

[Fresh verification](../wal_profile_validation_2026-11-07.json) checks this receipt and preservation. No formal section, Step 5 transition, implementation, dependency installation, database creation/open, migration, backup/policy activation, provider connection, provisioning, deployment, staging or commit is authorized by recording the selection.
