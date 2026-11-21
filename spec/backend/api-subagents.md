# API: subagents

## Overview

Subagent connections API.

When server authentication is enabled, local detection and catalog responses report `available: false` and `blocked_reason: shared_server`. No local CLI probe or catalog read runs. Creating a local connection returns 403. Messaging a legacy local connection streams the shared-server error and a failed completion. Existing connection records can be listed and deleted. The same execution gate covers chat consultations. Configured remote gateway routes keep their own availability checks.

Transport boundary: 9 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/subagents.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/subagents/detect` | `[deeptutor/api/routers/subagents.py:detect_subagents]` | mount: `require_learning_surface` |
| GET | `/api/subagents/backends/options` | `[deeptutor/api/routers/subagents.py:backend_options]` | mount: `require_learning_surface` |
| POST | `/api/subagents/backends/{kind}/sync` | `[deeptutor/api/routers/subagents.py:sync_backend]` | mount: `require_learning_surface` |
| GET | `/api/subagents/connections` | `[deeptutor/api/routers/subagents.py:list_connections]` | mount: `require_learning_surface` |
| POST | `/api/subagents/connections` | `[deeptutor/api/routers/subagents.py:create_connection]` | mount: `require_learning_surface`; local policy/scope calls: `assert_path_allowed` |
| DELETE | `/api/subagents/connections/{name}` | `[deeptutor/api/routers/subagents.py:delete_connection]` | mount: `require_learning_surface` |
| POST | `/api/subagents/connections/{name}/message` | `[deeptutor/api/routers/subagents.py:message_connection]` | mount: `require_learning_surface` |
| GET | `/api/subagents/settings` | `[deeptutor/api/routers/subagents.py:get_settings]` | mount: `require_learning_surface` |
| PUT | `/api/subagents/settings` | `[deeptutor/api/routers/subagents.py:update_settings]` | mount: `require_learning_surface`; handler: `require_admin` |

### Handler contracts

- `[deeptutor/api/routers/subagents.py:detect_subagents]`: `async detect_subagents()`. Report which local and remote agent backends are usable. Imported AVEN calls: `detect_all`.
- `[deeptutor/api/routers/subagents.py:backend_options]`: `async backend_options()`. Synced model + reasoning-effort options per backend (settings page sync).
- `[deeptutor/api/routers/subagents.py:sync_backend]`: `async sync_backend(kind: str)`. Re-pull one backend's model catalog (the settings "sync" button).
- `[deeptutor/api/routers/subagents.py:list_connections]`: `async list_connections()`. List the current user's connected subagents. Imported AVEN calls: `account_kb_manager`.
- `[deeptutor/api/routers/subagents.py:create_connection]`: `async create_connection(payload: ConnectSubagentRequest)`. Connect a local or remote subagent as a selectable KB. Imported AVEN calls: `account_kb_manager`, `assert_path_allowed`, `list_backend_kinds`.
- `[deeptutor/api/routers/subagents.py:delete_connection]`: `async delete_connection(name: str)`. Disconnect a subagent (removes the pointer KB; touches no files). Imported AVEN calls: `account_kb_manager`.
- `[deeptutor/api/routers/subagents.py:message_connection]`: `async message_connection(name: str, payload: SubagentMessageRequest)`. Send a message straight to a connected subagent and stream its run. Imported AVEN calls: `account_kb_manager`, `load_subagent_settings`.
- `[deeptutor/api/routers/subagents.py:get_settings]`: `async get_settings()`. Read the consult budget and per-backend run config. Imported AVEN calls: `load_subagent_settings`.
- `[deeptutor/api/routers/subagents.py:update_settings]`: `async update_settings(payload: SubagentSettingsPayload)`. Update the subagent settings in the resolved runtime scope (admin-gated). Settings edits do not grant local execution on a shared server.

### Local schema / class surface

- `[deeptutor/api/routers/subagents.py:ConnectSubagentRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str`; `agent_kind: str`; `cwd: str = ''`.
- `[deeptutor/api/routers/subagents.py:SubagentSettingsPayload]` extends `BaseModel`. Declared fields/default expressions: `consult_budget: int \| None = None`; `backends: dict[str, dict] \| None = Field(default=None)`.
- `[deeptutor/api/routers/subagents.py:SubagentMessageRequest]` extends `BaseModel`. Declared fields/default expressions: `chat_session_id: str = ''`; `message: str`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.api.routers.auth`, `deeptutor.knowledge.kb_types`, `deeptutor.multi_user.knowledge_access`, `deeptutor.services.rag.linked_kb`, `deeptutor.services.subagent`, `deeptutor.services.subagent.models`, `deeptutor.services.subagent.sessions`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/subagents`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/subagents.py:sync_backend]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'Unknown agent kind: {kind!r}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/subagents.py:create_connection]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Both name and agent_kind are required.')`; `HTTPException(status_code=400, detail=f'Unknown agent kind: {agent_kind!r}')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/subagents.py:delete_connection]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'No connected subagent named {name!r}.')`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/subagents.py:message_connection]` contains explicit failure outcomes: `HTTPException(status_code=400, detail="A non-empty 'message' is required.")`; `HTTPException(status_code=404, detail=f'No connected subagent named {name!r}.')`; `HTTPException(status_code=400, detail=f'Unknown agent kind: {kind!r}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/subagents.py:message_connection]` contains these I/O/task/response-producing calls on its execution branches: `StreamingResponse(event_stream(), media_type='application/x-ndjson')`; `asyncio.create_task(run())`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
