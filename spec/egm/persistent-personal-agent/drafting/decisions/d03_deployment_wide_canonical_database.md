# D03/D10 follow-up: one deployment-wide canonical SQLite database

Date: 2026-11-07 (Asia/Calcutta). Branch: `work`. Context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. Status: explicit owner-selected initial physical canonical transaction domain; concrete design and qualification remain required.

## Exact owner decision

The owner states:

> I select **Option 1: one deployment-wide canonical SQLite database** as AVEN's initial physical canonical transaction domain.
>
> The qualified UCI ledger-owner process will mediate one dedicated canonical database containing all authoritative responsibility, assignment, attempt, approval, action/effect disposition, grant, per-use reservation and shared-account resource-limit records required by supported atomic command bundles.
>
> Every required atomic bundle must commit all affected authoritative records in this one database transaction. Logical account, workspace and responsibility scopes remain independently authenticated and enforced; sharing a database does not grant cross-account visibility or authority.
>
> Conversation stores, artifact bytes and learned-memory contents retain their separately governed owners. Workers cannot open canonical storage directly.
>
> This selects the initial design boundary only. It does not approve a physical schema, transaction implementation, final actual-send ordering, supervisor or confinement mechanism, protocol, cross-store publication mechanism, Step 5, complete specification, runtime qualification, database creation/configuration, implementation, activation or deployment.
>
> Proceed to derive the trusted identity mappings, relational constraints, transaction ownership, bounded contention policy, recovery dispositions and qualification criteria within this selected boundary. Preserve all previous decisions and gates.

This selects Option 1 of [the prepared physical-domain gate](../canonical_transaction_domain_gate_2026-11-07.md). It is separate from [approval of the previous formal continuation](../canonical_continuation_owner_approval_2026-11-07.md). Its limited scope is not inferred from the SQLite brand, single-host recovery or same-process placement.

## Governing consequences

1. One dedicated canonical database is the initial deployment-wide commit domain. Each required atomic command bundle commits its affected authoritative records there together. Shared-account/grant/resource counters cannot be copied into workspace-local authorities or settled in independent commits.
2. The qualified ledger-owner process mediates all storage commands and scoped queries. Separately operated workers never open/read/write canonical storage, including during owner unavailability. Sharing the file grants no actor additional read, mutation, resource or approval authority.
3. Preserve D01's complete accepted bundle and original durable disposition before acceptance; D10's atomic parent/per-use/grant/account reservation and original idempotent settlement; D13's exact decision consumption; and D06's distinct final current-authority dispatch boundary. A transaction commit is not a remote-effect receipt or reusable send permit.
4. Preserve the chosen SQLite WAL/FULL profile, bounded connection/reader/checkpoint behavior and qualified storage assumptions. The single file couples canonical write contention, storage failure and maintenance exposure across accounts; no capacity, fairness latency, HA, uptime or recovery-time guarantee is established by the direction.
5. Conversation stores, artifact bytes and learned-memory contents retain their own owners. Canonical projection/publication/repair obligations may reference them, but those references create neither cross-store atomicity nor a second memory owner. Coordinated D14 recovery still includes all actual participants and newer controls/effects.
6. Derive logical trusted mappings, constraints, complete transaction ownership, finite contention behavior, recovery dispositions and objective tests within this boundary. Exact physical schema, driver/build, connection/executor implementation, external/internal protocols, supervisor/confinement, final send ordering and cross-store mechanisms remain unselected or unqualified as previously reserved.

Retain the closed-accounting-domain alternative for explicit evidence-backed reconsideration if a later isolation, capacity or operational requirement justifies its routing, domain-closure and migration obligations. It is not an automatic fallback on a busy result, corruption or owner outage. No new service, budget authority, attached-file atomicity or cross-host takeover is introduced.

## Preservation and next gate

Before this receipt, the preceding research checkpoint, all 343 specification files, complete approved draft and current metadata were independently compared with their recorded identities. The prior complete draft is 113,231 bytes, SHA256 `8a1c0612436e93e3978b57e64b2c63b94b9966178b3e0a6d435495b6c06fd4a9`.

The authorized derivation appends [a new bounded Technical Plan continuation](../../../design_draft.md#technical-plan-continuation-deployment-wide-identity-and-transaction-discipline). The whole 113,231-byte approved draft remains an exact prefix. This domain decision does not approve that later candidate: the installed same-turn Section Approval Gate applies. [Fresh verification](../deployment_domain_validation_2026-11-07.json) binds receipt, candidate/prefix/append identities, preservation and evidence limits.

D01-D14 and all follow-ups, the corrected concept, prior approvals/research/validations, U2, CAP/LOCAL-W/A-G/B-LR/GF obligations retain their scopes and actual statuses. No implementation, database operation, dependency installation, policy activation, provider connection, provisioning, deployment, staging, commit or unrelated-checkout change occurs.
