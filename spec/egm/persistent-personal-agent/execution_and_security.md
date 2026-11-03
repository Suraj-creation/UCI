# Execution, evidence and security requirements

Date: 2026-11-03. Proposed concept contracts. Detailed schemas and storage/protocol design remain a later EGM deliverable. [Source observations](source_study.md) motivate these requirements without claiming they already exist.

## Responsibility and admission

The canonical record binds the authenticated account, workspace, immutable parent ID, request identity, scope revision, criteria, execution placement, allowed resources/effects, budget and notification audience. Admission commits the record and its durable dispatch eligibility together or through a recoverable outbox. Return an acceptance receipt only after that commit. A conversation write without that record is not admission.

Idempotency is scoped to the authenticated owner/workspace and request ID. The same payload returns the same parent; a conflicting payload under the same ID fails visibly. Revision requires current authority and an expected version; it invalidates incompatible queued work and approvals. Old task cards remain manual planning records unless explicitly adopted. Imported cards and old conversations do not auto-run. A projection failure may leave a task card temporarily stale without creating another execution authority.

The proposed execution states are `accepted`, `queued`, `running`, `waiting`, `paused`, `cancel_requested`, `cancelled`, `completed`, and `failed`. Waiting records a typed reason such as approval, unknown effect, budget, host or dependency. A documented transition relation and expected-version checks are required in formal design. Human acceptance, artifact verification and delivery are separate records, not aliases for `completed`.

## Worker authority and attempts

Claim work atomically with a lease and changing fencing token. A worker must present current authority for canonical writes and at every effect dispatch boundary. Renewal failure stops new dispatch. A clock timeout, browser disconnect, heartbeat loss or backend error is not evidence an external action did not happen. Two workers racing to claim must yield one canonical owner. The store must reject late finalization by a replaced worker.

Record a new attempt for each concrete execution and replacement. Retain assignment, parent, backend/session/turn identity, source/tool versions, start/end, owner token, consumption, checkpoint references, error and outcome uncertainty. A turn may end while the parent waits or continues. Preserve events from both primary and backup attempts; fallback is subject to the same effect reconciliation and budget rules as retry.

Keep dispatch outside database locks, but persist its intent and authority decision first. A crash between authorization and actual network send remains ambiguous; restoring a row does not prove send/no-send. External providers rarely honor UCI's local fencing token, so qualification needs provider idempotency, cancellable execution, an enforcing gateway, or a documented inability to guarantee stronger behavior. A late remote completion is recorded against the old attempt and reconciled; it cannot silently become the new worker's result.

## Effects and exact-action approval

An effect intent records owner/workspace, parent/assignment, action version and digest, tool/provider/account, target/audience, meaningful payload, policy/grant version, preconditions, stable reconciliation key, deadline and approval identity when required. Dispatch statuses distinguish prepared, possibly dispatched, confirmed succeeded, confirmed failed without effect, unknown and reconciled. Retries preserve the original logical action identity and create a new attempt; a changed action creates a new version.

Pure retrieval may be retried within limits. An operation that can mutate state is never assumed pure from its tool name, a tool annotation, or a returned text envelope. Unknown tool semantics mean no autonomous mutating dispatch until qualified. Provider `isError`, transport status, effect certainty and domain outcome must survive adapter mapping separately; a successful envelope is not domain verification.

Approval displays the complete consequence-bearing payload, current account and audience, action version, expiry and what will happen. Long content may be expandable but not silently truncated. Secrets are masked without hiding what is sent or changed. Reject use when the digest, target, account, scope, precondition, policy, expiry or grant no longer matches. Consume one-time approval atomically with dispatch authorization; duplicate replies cannot authorize duplicate execution. A crash after consumption is reconciled, not treated as permission to send anew. Decline and "I handled it" are distinct outcomes; neither dispatches the action. General approval rules must be explicit, bounded and revocable.

Validate grants and identity at admission, claim, sensitive source acquisition, dispatch, approval re-entry and delivery. Account identity comes from trusted authentication, never an owner field supplied by the model. Authorization errors cannot trigger an automatic more-privileged backend.

## Budget and bounded delegation

All assignments inherit a subset of parent tools/resources/effects and share the parent quota account. Atomically reserve worst-case permitted consumption before dispatch, then settle actual usage without refunding an unconfirmed external cost. Cover model tokens/money, elapsed active execution, attempts, concurrency, recursion, provider requests, polling, computer uptime, retained bytes and notification volume. Reservations held by crashed workers need reconciliation; lease expiry alone cannot prove zero spend.

Missing finite limits, current pricing for a hard spend cap, or a qualifying upper bound stops dispatch with an actionable reason. A child cannot replenish its own budget or create a new parent to avoid limits. Allocate a finite recovery reserve within the parent total. Exhaustion stops new work but preserves receipts and uncertainty; it cannot convert partial work to success. Suggested engineering fixture values are in [U2](u2_workload_decision.md#proposed-finite-fixture-limits).

## Evidence, artifacts and delivery

Store source identity, edition/time, acquisition attempt and relevant locator with each evidence item. Treat retrieved pages, documents and computer output as untrusted data, not tool/permission instructions. Claims reference evidence IDs; contradictions and limitations remain visible. Separate the synthesizer from the challenge assignment and retain objections. Neither independent challenge nor a citation guarantees truth; human review remains a distinct decision.

Publish artifact versions atomically with their digest and owner scope; a partially written file cannot be the delivered version. Verify parser expectations, referenced evidence IDs, bytes and owner access. Attachment/file-library lifetimes differ; choose explicit retention and deletion behavior rather than relying on a temporary chat URL. Path normalization, traversal, symlink escape, malicious previews and CSV formula injection are part of artifact qualification. Machine and substantive checks must name the version they checked.

Delivery uses a durable intent keyed by responsibility, output version and authenticated audience. Local outbox uniqueness prevents duplicate local scheduling. Remote send-once behavior needs channel idempotency or receipt lookup; without either, an uncertain send waits for reconciliation. A sent message is not evidence it was read or accepted. Permission/audience change invalidates unsent payloads and forces a fresh access check. Failed notification must not erase a completed artifact. Cancellation withdraws unsent intents; known in-flight delivery may still land and must be disclosed.

## Identity, computer and memory boundaries

Every operation scopes by account and workspace, including subscriptions, evidence lookup, preview/download, approvals, source credentials, quotas, routines and adapter callbacks. Test with two ordinary users and forged IDs; administrator fixtures cannot establish isolation. A linked channel carries authenticated owner, workspace and audience binding, plus a revocation path. Revoked or unsupported interfaces cannot silently fall back to a shared administrator.

A computer adapter declares its exact service/runtime version, owner mapping, actual isolation level, filesystem roots, network/credential policy, action receipts, snapshot freshness, human takeover and cancellation limits. Control takeover pauses agent input; release requires fresh state before resuming. Revalidate permissions immediately before dispatch and while long operations run where supported. Returning a screenshot or accepting a shell command is insufficient qualification. Persistent profiles must be owner scoped, revocable and removable. Host shell execution is distinct from a qualified isolated browser/desktop.

Task evidence and instructions remain separate from learned personal memory. Do not use the memory store as the authoritative task/effect ledger. Background memory updates need one write owner or a versioned cross-process conflict discipline, current user/audience scope and provenance. Deleting or correcting task evidence must identify derived memory and artifact copies; audit retention is a separate policy. Backups, provider-side logs, conversation copies and computer profiles all need stated deletion limits. Do not promise immutable audit forever and complete immediate deletion simultaneously.

## Proactivity, pause, cancellation and availability

A routine has explicit purpose, owner, permitted inputs/actions, schedule/timezone and daylight-saving behavior, limits, destination, quiet-hours policy, and missed-run/overlap policy. Each due occurrence has a stable deduplication identity distinct from its retries. Bound both retries per occurrence and repeated failures across occurrences; disable or ask after a stated threshold. A missed-run policy must avoid an unbounded catch-up flood. Recheck current grants and pause status when claiming due work, not only when it was scheduled.

Pause stops new dispatch and requests supported in-flight suspension; describe the effects that may still finish. Resume checks scope, grants, budgets, host and outstanding effects before new work. Cancellation fences new work, requests backend cancellation and records known/unknown outcomes. Cancellation does not imply rollback. A routine pause is distinct from cancelling an already admitted responsibility. User attention policy differentiates actionable decisions, completion, exceptions and silent progress.

Durable state survives qualified process restart. Continued progress requires a running execution host and reachable dependencies. Report last meaningful checkpoint, last worker contact and host condition separately. Restore/migration must fence the old authority, reconcile outstanding intents, account for clock skew and preserve unknown outcomes. Backup of a conversation alone is insufficient: responsibility state, evidence/artifact versions, delivery and effect receipts need a consistent restore point or an explicit reconciliation procedure. Do not auto-execute historical imports. Store format, schema upgrades, backup/restore and rollback are design obligations before release.

## Regression and rollout requirements

Introduce opt-in admission; retain existing interactive chat, learning and manual task behavior. A backend or store lacking the new contract reports unsupported capability. Do not make all conversation backends appear equivalent. Reversible rollout can disable new admissions while retaining inspection and controlled reconciliation of accepted work. Rollback cannot erase uncertain effects or allow an older worker to reclaim them. Protocol versions and old-client behavior must be specified before exposing new events or commands.
