# API progress, task streaming and shared utility adapters

## Overview

Framework-facing progress/WebSocket fan-out, bounded task SSE/log replay, legacy in-process task identity and tool-option presentation. These utilities do not replace the durable turn coordinator/session stores.

## Key files

- `deeptutor/api/utils/http_headers.py`.
- `deeptutor/api/utils/progress_broadcaster.py`.
- `deeptutor/api/utils/task_id_manager.py`.
- `deeptutor/api/utils/task_log_stream.py`.
- `deeptutor/api/utils/tool_options.py`.

## Interface

- `[deeptutor/api/utils/http_headers.py:content_disposition]`: `content_disposition(filename: str, *, disposition: str='inline') -> str`. Build a Content-Disposition header that survives non-ASCII filenames.
- `[deeptutor/api/utils/progress_broadcaster.py:ProgressBroadcaster]`: `class ProgressBroadcaster()`. Manages WebSocket broadcasting of knowledge base progress
- `[deeptutor/api/utils/task_id_manager.py:TaskIDManager]`: `class TaskIDManager()`. Singleton class for managing task IDs
- `[deeptutor/api/utils/task_log_stream.py:KnowledgeTaskStreamManager]`: `class KnowledgeTaskStreamManager()`. 
- `[deeptutor/api/utils/task_log_stream.py:capture_task_logs]`: `capture_task_logs(task_id: str)`. Forward all logs bound to ``task_id`` into the task's SSE stream.
- `[deeptutor/api/utils/task_log_stream.py:get_task_stream_manager]`: `get_task_stream_manager() -> KnowledgeTaskStreamManager`. 
- `[deeptutor/api/utils/tool_options.py:build_tool_options]`: `async build_tool_options(*, exclude_builtin: set[str] \| None=None, optional_tools: Iterable[str] \| None=None) -> dict[str, list[dict[str, Any]]]`. Build the configurable-tool surface.

- `[deeptutor/api/utils/progress_broadcaster.py:ProgressBroadcaster.connect]`, `[deeptutor/api/utils/progress_broadcaster.py:ProgressBroadcaster.disconnect]`, `[deeptutor/api/utils/progress_broadcaster.py:ProgressBroadcaster.broadcast]`: per-KB socket sets, async locking and `{type:progress,data:...}` delivery; failed sockets are removed.
- `[deeptutor/api/utils/task_log_stream.py:KnowledgeTaskStreamManager.stream]`: snapshot backlog then live SSE, heartbeat comments every 15 seconds, stop on complete/failed, unsubscribe in finally.
- `[deeptutor/api/utils/task_id_manager.py:TaskIDManager.generate_task_id]`: reuse existing task-key identity, otherwise type/timestamp/UUID ID; metadata/update/cleanup remain in-process.

## Depends on / used by

Knowledge and question routers, process-log capture, runtime memory reclaim, built-in registry/deferred providers and localization. `[deeptutor/api/main.py:lifespan]` installs broadcaster/task-stream methods as domain progress ports, then removes them on shutdown.

## Invariants

- `[deeptutor/api/utils/http_headers.py:content_disposition]` emits UTF-8 filename* plus an ASCII fallback with quotes/backslashes replaced; it does not interpolate arbitrary Unicode directly into a Latin-1 header.
- `[deeptutor/api/utils/task_log_stream.py:KnowledgeTaskStreamManager]` bounds backlog by 500 events and 2 MiB per task; oversized events are compacted with truncated=true. Retained-terminal pruning targets 32 tasks, one-hour terminal retention and up to 256 tombstones with 24-hour TTL. Active/subscribed tasks are protected from terminal pruning, so 32 is not a hard cap on active tasks.
- `[deeptutor/api/utils/task_log_stream.py:KnowledgeTaskStreamManager.subscribe]` uses a 200-item subscriber queue; queue overflow drops the new event. This in-process SSE path does not promise durable lossless delivery.
- `[deeptutor/api/utils/task_id_manager.py:TaskIDManager.cleanup_old_tasks]` removes expired completed/error/cancelled metadata and caps completed entries at 256; running-task metadata is not pruned by that cap.
- `[deeptutor/api/utils/tool_options.py:build_tool_options]` separates user toggles, configurable built-ins and MCP deferred tools. CLI apps are excluded from the MCP grant list; optional/built-in filtering is caller-supplied. Missing MCP startup logs a debug failure and continues.

## Side Effects

Process-local singleton maps, locks and queues; WebSocket sends; thread-safe event-loop enqueue; logging handlers installed/removed by task capture; terminal memory-reclaim scheduling. Tool-option construction can start the MCP manager and inspect deferred definitions. Header formatting is pure string construction.

## Verification

All five utility files were read in full. Bounded buffers, pruning/queue behavior, schema/tool filtering and header formatting were compared with the cited definitions. Suggested application check (not executed): `python -m pytest tests/api tests/knowledge` from repository root.
