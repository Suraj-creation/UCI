# Distributed runtime coordination

## Overview

Coordinator protocols, memory/Redis implementations, settings, recovery and TurnEventJournal separate live cross-worker coordination from durable session storage. Leases establish execution ownership; commands route cancellation/user replies to that owner.

The optional session reload checkpoint reads the start of one live turn through
`read_event_prefix`. Memory slices the event list and Redis limits `XRANGE` with
`COUNT`. This read leaves coordinator and durable journal state untouched.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/runtime/coordination/__init__.py](../../deeptutor/runtime/coordination/__init__.py) | Package exports/initialization. |
| [deeptutor/runtime/coordination/journal.py](../../deeptutor/runtime/coordination/journal.py) | Canonical live-event publication, batching, persistence, and replay. |
| [deeptutor/runtime/coordination/memory.py](../../deeptutor/runtime/coordination/memory.py) | Single-process coordinator with the same semantics as the Redis adapter. |
| [deeptutor/runtime/coordination/protocol.py](../../deeptutor/runtime/coordination/protocol.py) | Port used by the application layer for process-independent turn control. |
| [deeptutor/runtime/coordination/recovery.py](../../deeptutor/runtime/coordination/recovery.py) | Leader-only recovery of turns whose owner lease has expired. |
| [deeptutor/runtime/coordination/redis.py](../../deeptutor/runtime/coordination/redis.py) | Redis Streams coordinator for multiple Uvicorn worker processes. |
| [deeptutor/runtime/coordination/settings.py](../../deeptutor/runtime/coordination/settings.py) | Validated construction of the process-level runtime coordinator. |
| [deeptutor/runtime/coordination/types.py](../../deeptutor/runtime/coordination/types.py) | Stable value objects for turn and background-runtime coordination. |

## Interface

- `class TurnEventJournal()` [deeptutor/runtime/coordination/journal.py:TurnEventJournal].
- `async publish(self, event: dict[str, Any]) -> dict[str, Any]` [deeptutor/runtime/coordination/journal.py:TurnEventJournal.publish] — Publish to the shared stream before buffering for durable storage.
- `async flush_terminal(self) -> int` [deeptutor/runtime/coordination/journal.py:TurnEventJournal.flush_terminal] — Persist every shared event before a terminal transition is allowed.
- `class MemoryCoordinator()` [deeptutor/runtime/coordination/memory.py:MemoryCoordinator].
- `class RuntimeCoordinator(Protocol)` [deeptutor/runtime/coordination/protocol.py:RuntimeCoordinator].
- `class TurnRecoveryService()` [deeptutor/runtime/coordination/recovery.py:TurnRecoveryService].
- `class CoordinationUnavailableError(RuntimeError)` [deeptutor/runtime/coordination/redis.py:CoordinationUnavailableError] — Raised when Redis cannot uphold the runtime coordination contract.
- `class RedisCoordinator()` [deeptutor/runtime/coordination/redis.py:RedisCoordinator].
- `replace_lease_expiry(lease: TurnLease, expires_ms: Any) -> TurnLease` [deeptutor/runtime/coordination/redis.py:replace_lease_expiry].
- `class RuntimeConfigurationError(ValueError)` [deeptutor/runtime/coordination/settings.py:RuntimeConfigurationError].
- `class CoordinationSettings()` [deeptutor/runtime/coordination/settings.py:CoordinationSettings].
- `validate(self) -> None` [deeptutor/runtime/coordination/settings.py:CoordinationSettings.validate].
- `async create_runtime_coordinator(settings: CoordinationSettings) -> RuntimeCoordinator` [deeptutor/runtime/coordination/settings.py:create_runtime_coordinator].
- `class TurnStatus(StrEnum)` [deeptutor/runtime/coordination/types.py:TurnStatus].
- `class TurnFailureCode(StrEnum)` [deeptutor/runtime/coordination/types.py:TurnFailureCode].
- `class TurnCommandKind(StrEnum)` [deeptutor/runtime/coordination/types.py:TurnCommandKind].
- `class BackgroundCommandKind(StrEnum)` [deeptutor/runtime/coordination/types.py:BackgroundCommandKind].
- `class TurnLease()` [deeptutor/runtime/coordination/types.py:TurnLease].
- `class LeaderLease()` [deeptutor/runtime/coordination/types.py:LeaderLease].
- `class TurnCommand()` [deeptutor/runtime/coordination/types.py:TurnCommand].
- `create(cls, turn_id: str, kind: str, payload: dict[str, Any] | None=None, *, command_id: str | None=None) -> 'TurnCommand'` [deeptutor/runtime/coordination/types.py:TurnCommand.create].
- `class BackgroundCommand()` [deeptutor/runtime/coordination/types.py:BackgroundCommand].
- `create(cls, kind: str, payload: dict[str, Any] | None=None, *, command_id: str | None=None) -> 'BackgroundCommand'` [deeptutor/runtime/coordination/types.py:BackgroundCommand.create].

### Protocol identities and operational constraints

`[deeptutor/runtime/coordination/protocol.py:RuntimeCoordinator]` exposes acquire/renew/release/get turn lease, expired-id listing/acknowledgment, publish/read event tail, submit/read turn commands, background submit/read/ack commands, leader acquire/renew/release/id, health and close. TurnLease contains turn_id/session_id/owner_id/fencing_token/expires_at; LeaderLease contains owner_id/fencing_token/expires_at. Commands carry command_id, kind, payload and creation time.

`[deeptutor/runtime/coordination/types.py:TurnStatus]` values are queued/running/waiting_input/completed/failed/cancelled. TurnFailureCode is worker_lost/lease_lost/coordination_unavailable/provider_error/internal_error/rejected/server_shutdown. Turn commands are cancel/submit_user_reply/user_input; background commands are cron_reload/partner_start/partner_stop/partner_reload.

`[deeptutor/runtime/coordination/settings.py:CoordinationSettings.validate]` requires memory or redis; backend_workers>1 requires redis and Redis requires a URL; lease TTL is at least ten seconds and renewal must be positive and shorter than TTL. Defaults: one worker, memory, TTL30s/renew10s/recovery10s, stream retention86400s. Runtime reports omit Redis URL/credentials.

`[deeptutor/runtime/coordination/journal.py:TurnEventJournal.flush]` restores a failed batch to the pending head; `replay` combines durable/live events by sequence and rejects differing duplicate envelopes. Default batches are 25 events or 0.25 seconds. `[deeptutor/runtime/coordination/recovery.py:TurnRecoveryService.recover_once]` does not acknowledge an expired id absent from the current repository, so another user repository can recover it; live-state rows become retryable worker_lost error+done and failed terminal state under their fence.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.services.session`: `deeptutor.services.session.protocol`. Import evidence: [deeptutor/runtime/coordination/journal.py](../../deeptutor/runtime/coordination/journal.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/app/container.py](../../deeptutor/app/container.py), [deeptutor/app/service.py](../../deeptutor/app/service.py), [deeptutor/runtime/background_leader.py](../../deeptutor/runtime/background_leader.py).

## Invariants

- Journal publication is live-first with buffered durable writes; it is incorrect to promise every live frame is synchronously persisted. Terminal flushing makes pending events durable before terminal transition. [deeptutor/runtime/coordination/journal.py:TurnEventJournal]
- Recovery reconciles durable active turns against missing/expired ownership. Memory and Redis backends satisfy the same coordinator protocol but have different deployment lifetimes.
- Owner-loss recovery timestamps the retryable error and terminal `done` before publishing them. A browser following the shared stream can stop the running indicator and offer Retry, and durable replay uses the same event timestamps.

## Side Effects

- Acquires/renews/releases turn and leader leases, publishes/reads event streams and commands, writes event batches to the store and performs Redis I/O when selected. Recovery updates stale turn state and releases resources.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/runtime/coordination`. These commands are documented, not executed here.
