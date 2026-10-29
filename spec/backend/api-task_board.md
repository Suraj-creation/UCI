# API: task_board

## Overview

Independent account task board with workspace/conversation associations.

Transport boundary: 7 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/task_board.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/task-board` | `[deeptutor/api/routers/task_board.py:get_board]` | mount: `require_learning_surface` |
| GET | `/api/task-board/events` | `[deeptutor/api/routers/task_board.py:board_events]` | mount: `require_learning_surface` |
| POST | `/api/task-board/cards` | `[deeptutor/api/routers/task_board.py:create_card]` | mount: `require_learning_surface` |
| PATCH | `/api/task-board/cards/{card_id}` | `[deeptutor/api/routers/task_board.py:update_card]` | mount: `require_learning_surface` |
| PUT | `/api/task-board/colors` | `[deeptutor/api/routers/task_board.py:update_colors]` | mount: `require_learning_surface` |
| PUT | `/api/task-board/sessions/{session_id}` | `[deeptutor/api/routers/task_board.py:link_tasks]` | mount: `require_learning_surface` |
| PATCH | `/api/task-board/sessions/{session_id}/status` | `[deeptutor/api/routers/task_board.py:link_status]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/task_board.py:get_board]`: `get_board() -> TaskBoard`. Imported DeepTutor calls: `get_task_board_store`.
- `[deeptutor/api/routers/task_board.py:board_events]`: `async board_events(request: Request)`.
- `[deeptutor/api/routers/task_board.py:create_card]`: `create_card(payload: CreateCard) -> TaskBoard`. Imported DeepTutor calls: `get_task_board_store`.
- `[deeptutor/api/routers/task_board.py:update_card]`: `update_card(card_id: str, payload: UpdateCard) -> TaskBoard`. Imported DeepTutor calls: `WorkspaceError`, `get_task_board_store`, `workspace_context`.
- `[deeptutor/api/routers/task_board.py:update_colors]`: `update_colors(payload: StatusColors) -> TaskBoard`. Imported DeepTutor calls: `get_task_board_store`.
- `[deeptutor/api/routers/task_board.py:link_tasks]`: `async link_tasks(session_id: str, payload: LinkTasks) -> TaskBoard`. Imported DeepTutor calls: `get_task_board_store`.
- `[deeptutor/api/routers/task_board.py:link_status]`: `async link_status(session_id: str, payload: LinkStatus) -> TaskBoard`. Imported DeepTutor calls: `get_task_board_store`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.services.session`, `deeptutor.services.task_board`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.models`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/task-board`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/task_board.py:update_card]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=404, detail='Task card not found.')`; `WorkspaceError('Restore this workspace before assigning tasks.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/task_board.py:require_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `WorkspaceError('Restore this workspace before changing its conversations.')`; `HTTPException(status_code=404, detail='Conversation not found.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/task_board.py:link_tasks]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Task not found or archived.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/task_board.py:board_events]` contains these I/O/task/response-producing calls on its execution branches: `StreamingResponse(events(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache, no-transform', 'Content-Encoding': 'identity', 'X-Accel-Buffering': 'no'})`; `asyncio.to_thread(get_task_board_store)`; `asyncio.to_thread(store.revision)`; `asyncio.to_thread(store.read)`.
- `[deeptutor/api/routers/task_board.py:link_tasks]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(get_task_board_store().link_tasks, session_id, payload)`.
- `[deeptutor/api/routers/task_board.py:link_status]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(get_task_board_store().link_status, session_id, payload)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
