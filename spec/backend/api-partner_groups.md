# API: partner_groups

## Overview

CRUD and live discussion API for first-class Partner Groups.

Transport boundary: 22 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/partner_groups.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/partner-groups` | `[deeptutor/api/routers/partner_groups.py:list_partner_groups]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/discussion-modes` | `[deeptutor/api/routers/partner_groups.py:list_discussion_modes]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/shared-memory-types` | `[deeptutor/api/routers/partner_groups.py:list_shared_memory_types]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups` | `[deeptutor/api/routers/partner_groups.py:create_partner_group]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}` | `[deeptutor/api/routers/partner_groups.py:get_partner_group]` | mount: `require_learning_surface` |
| PATCH | `/api/partner-groups/{group_id}` | `[deeptutor/api/routers/partner_groups.py:update_partner_group]` | mount: `require_learning_surface` |
| DELETE | `/api/partner-groups/{group_id}` | `[deeptutor/api/routers/partner_groups.py:delete_partner_group]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}/history` | `[deeptutor/api/routers/partner_groups.py:partner_group_history]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}/sessions` | `[deeptutor/api/routers/partner_groups.py:list_partner_group_sessions]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/sessions` | `[deeptutor/api/routers/partner_groups.py:create_partner_group_session]` | mount: `require_learning_surface` |
| DELETE | `/api/partner-groups/{group_id}/sessions/{session_key}` | `[deeptutor/api/routers/partner_groups.py:delete_partner_group_session]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}/whiteboard` | `[deeptutor/api/routers/partner_groups.py:partner_group_whiteboard]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/whiteboard/pins` | `[deeptutor/api/routers/partner_groups.py:pin_partner_group_whiteboard]` | mount: `require_learning_surface` |
| DELETE | `/api/partner-groups/{group_id}/whiteboard/pins/{event_id}` | `[deeptutor/api/routers/partner_groups.py:unpin_partner_group_whiteboard]` | mount: `require_learning_surface` |
| GET | `/api/partner-groups/{group_id}/invocations` | `[deeptutor/api/routers/partner_groups.py:partner_group_invocations]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/invocations` | `[deeptutor/api/routers/partner_groups.py:create_partner_invocation]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/messages` | `[deeptutor/api/routers/partner_groups.py:send_partner_group_message]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/turns/{turn_id}/partners/{partner_id}/retry` | `[deeptutor/api/routers/partner_groups.py:retry_partner_group_seat]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/rounds/{turn_id}/summary` | `[deeptutor/api/routers/partner_groups.py:summarize_partner_group_round]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/invocations/{invocation_id}/approve` | `[deeptutor/api/routers/partner_groups.py:approve_partner_invocation]` | mount: `require_learning_surface` |
| POST | `/api/partner-groups/{group_id}/invocations/{invocation_id}/reject` | `[deeptutor/api/routers/partner_groups.py:reject_partner_invocation]` | mount: `require_learning_surface` |
| WEBSOCKET | `/ws/partner-groups/{group_id}` | `[deeptutor/api/routers/partner_groups.py:partner_group_ws]` | local policy/scope calls: `ws_require_auth` |

### Handler contracts

- `[deeptutor/api/routers/partner_groups.py:list_partner_groups]`: `async list_partner_groups()`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:list_discussion_modes]`: `async list_discussion_modes()`. Imported DeepTutor calls: `discussion_mode_registry.describe`.
- `[deeptutor/api/routers/partner_groups.py:list_shared_memory_types]`: `async list_shared_memory_types()`. Imported DeepTutor calls: `shared_memory_registry.describe`.
- `[deeptutor/api/routers/partner_groups.py:create_partner_group]`: `async create_partner_group(payload: CreatePartnerGroupRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:get_partner_group]`: `async get_partner_group(group_id: str)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:update_partner_group]`: `async update_partner_group(group_id: str, payload: UpdatePartnerGroupRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:delete_partner_group]`: `async delete_partner_group(group_id: str)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:partner_group_history]`: `async partner_group_history(group_id: str, session_key: str=Query('default', min_length=1, max_length=120), limit: int=Query(200, ge=1, le=500))`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:list_partner_group_sessions]`: `async list_partner_group_sessions(group_id: str)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:create_partner_group_session]`: `async create_partner_group_session(group_id: str)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:delete_partner_group_session]`: `async delete_partner_group_session(group_id: str, session_key: str)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:partner_group_whiteboard]`: `async partner_group_whiteboard(group_id: str, limit: int=Query(200, ge=1, le=500))`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:pin_partner_group_whiteboard]`: `async pin_partner_group_whiteboard(group_id: str, payload: WhiteboardPinRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:unpin_partner_group_whiteboard]`: `async unpin_partner_group_whiteboard(group_id: str, event_id: str)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:partner_group_invocations]`: `async partner_group_invocations(group_id: str, session_key: str=Query('default', min_length=1, max_length=120), limit: int=Query(200, ge=1, le=500))`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:create_partner_invocation]`: `async create_partner_invocation(group_id: str, payload: CreatePartnerInvocationRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:send_partner_group_message]`: `async send_partner_group_message(group_id: str, payload: PartnerGroupMessageRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:retry_partner_group_seat]`: `async retry_partner_group_seat(group_id: str, turn_id: str, partner_id: str, payload: PartnerSeatRetryRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:summarize_partner_group_round]`: `async summarize_partner_group_round(group_id: str, turn_id: str, payload: RoundSummaryRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:approve_partner_invocation]`: `async approve_partner_invocation(group_id: str, invocation_id: str, payload: PartnerInvocationActionRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:reject_partner_invocation]`: `async reject_partner_invocation(group_id: str, invocation_id: str, payload: PartnerInvocationActionRequest)`. Imported DeepTutor calls: `get_partner_group_manager`.
- `[deeptutor/api/routers/partner_groups.py:partner_group_ws]`: `async partner_group_ws(ws: WebSocket, group_id: str)`. Stream Group messages plus owner-visible, speaker-scoped traces. Imported DeepTutor calls: `get_partner_group_manager`.

### Local schema / class surface

- `[deeptutor/api/routers/partner_groups.py:CreatePartnerGroupRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str = Field(..., min_length=1, max_length=80)`; `description: str = Field(default='', max_length=500)`; `member_ids: list[str] = Field(..., min_length=2)`; `discussion_mode: str = 'panel_parallel'`; `shared_memory: str = 'whiteboard'`; `emoji: str = '👥'`; `color: str = '#6366f1'`.
- `[deeptutor/api/routers/partner_groups.py:UpdatePartnerGroupRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str \| None = Field(default=None, min_length=1, max_length=80)`; `description: str \| None = Field(default=None, max_length=500)`; `member_ids: list[str] \| None = None`; `discussion_mode: str \| None = None`; `shared_memory: str \| None = None`; `emoji: str \| None = None`; `color: str \| None = None`.
- `[deeptutor/api/routers/partner_groups.py:PartnerGroupMessageRequest]` extends `BaseModel`. Declared fields/default expressions: `content: str = Field(..., min_length=1)`; `session_key: str = Field(default='default', min_length=1, max_length=120)`; `mentions: list[str] \| None = None`.
- `[deeptutor/api/routers/partner_groups.py:PartnerInvocationActionRequest]` extends `BaseModel`. Declared fields/default expressions: `session_key: str = Field(default='default', min_length=1, max_length=120)`.
- `[deeptutor/api/routers/partner_groups.py:CreatePartnerInvocationRequest]` extends `BaseModel`. Declared fields/default expressions: `session_key: str = Field(..., min_length=1, max_length=120)`; `requester_partner_id: str = Field(..., min_length=1, max_length=80)`; `target_partner_id: str = Field(..., min_length=1, max_length=80)`; `question: str = Field(..., min_length=1, max_length=2000)`.
- `[deeptutor/api/routers/partner_groups.py:WhiteboardPinRequest]` extends `BaseModel`. Declared fields/default expressions: `event_id: str = Field(..., min_length=1, max_length=128)`.
- `[deeptutor/api/routers/partner_groups.py:PartnerSeatRetryRequest]` extends `BaseModel`. Declared fields/default expressions: `session_key: str = Field(..., min_length=1, max_length=120)`.
- `[deeptutor/api/routers/partner_groups.py:RoundSummaryRequest]` extends `BaseModel`. Declared fields/default expressions: `session_key: str = Field(..., min_length=1, max_length=120)`; `partner_id: str = Field(..., min_length=1, max_length=80)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.multi_user.context`, `deeptutor.services.partner_groups`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/partner-groups`, `ws_router` at `/ws/partner-groups`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/partner_groups.py:_group_or_404]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Partner Group not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:create_partner_group]` contains explicit failure outcomes: `HTTPException(status_code=422, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:update_partner_group]` contains explicit failure outcomes: `HTTPException(status_code=422, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:delete_partner_group_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Partner Group session not found')`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:pin_partner_group_whiteboard]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:unpin_partner_group_whiteboard]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Whiteboard pin not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:create_partner_invocation]` contains explicit failure outcomes: `HTTPException(status_code=422, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:send_partner_group_message]` contains explicit failure outcomes: `HTTPException(status_code=422, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:retry_partner_group_seat]` contains explicit failure outcomes: `HTTPException(status_code=500, detail=str(failure.get('content') or 'Retry failed'))`; `HTTPException(status_code=500, detail='Retry ended without a result')`; `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`. Assertions: `live.task is not None`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:summarize_partner_group_round]` contains explicit failure outcomes: `HTTPException(status_code=500, detail=str(failure.get('content') or 'Round summary failed'))`; `HTTPException(status_code=500, detail='Round summary ended without a result')`; `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=status_code, detail=str(exc))`. Assertions: `live.task is not None`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:approve_partner_invocation]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/partner_groups.py:reject_partner_invocation]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/partner_groups.py:partner_group_ws]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.create_task(push_live(live))`; `ws.send_json(frame)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
