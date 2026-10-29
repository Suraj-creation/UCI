# API: space_mcp

## Overview

Per-user MCP API

Transport boundary: 8 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Owner-scoped server transport

Configuration/authorization/test/catalog operations resolve current_owner_id and per-owner remote MCP state. The router supports credential extraction and OAuth callback state separately from visible public server configuration. Account endpoints are distinct from the administrator MCP settings router. OAuth readiness is not the same as successful tool execution; server lifecycle and credential storage are described by the MCP service contract.

## Key files

- `deeptutor/api/routers/space_mcp.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/space/mcp/servers` | `[deeptutor/api/routers/space_mcp.py:list_servers]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `oauth.oauth_state` |
| PUT | `/api/space/mcp/servers/{name}` | `[deeptutor/api/routers/space_mcp.py:upsert_server]` | mount: `require_learning_surface`; local policy/scope calls: `_extract_credentials`, `assert_name_available`, `current_owner_id`, `oauth.oauth_state` |
| DELETE | `/api/space/mcp/servers/{name}` | `[deeptutor/api/routers/space_mcp.py:remove_server]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `oauth.oauth_state` |
| POST | `/api/space/mcp/servers/{name}/authorize` | `[deeptutor/api/routers/space_mcp.py:authorize_server]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `oauth.begin_authorization`, `oauth.oauth_redirect_uri` |
| GET | `/api/space/mcp/oauth/callback` | `[deeptutor/api/routers/space_mcp.py:oauth_callback]` | mount: `require_learning_surface`; local policy/scope calls: `oauth.complete_authorization` |
| POST | `/api/space/mcp/servers/{name}/test` | `[deeptutor/api/routers/space_mcp.py:test_server]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| GET | `/api/space/mcp/catalog` | `[deeptutor/api/routers/space_mcp.py:get_catalog]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| POST | `/api/space/mcp/catalog/{entry_id}/install` | `[deeptutor/api/routers/space_mcp.py:install_catalog_entry]` | mount: `require_learning_surface`; local policy/scope calls: `assert_name_available`, `current_owner_id`, `oauth.oauth_state` |

### Handler contracts

- `[deeptutor/api/routers/space_mcp.py:list_servers]`: `async list_servers() -> dict[str, Any]`. This surface's servers, in the same shape the admin registry returns. Imported DeepTutor calls: `configured_fields`, `current_owner_id`, `get_mcp_manager`, `load_user_mcp_config`, `oauth.oauth_state`.
- `[deeptutor/api/routers/space_mcp.py:upsert_server]`: `async upsert_server(name: str, payload: ServerPayload) -> dict[str, Any]`. Imported DeepTutor calls: `assert_name_available`, `current_owner_id`, `get_mcp_manager`, `store_secrets`.
- `[deeptutor/api/routers/space_mcp.py:remove_server]`: `async remove_server(name: str) -> dict[str, Any]`. Imported DeepTutor calls: `current_owner_id`, `delete_secrets`, `delete_user_server`, `get_mcp_manager`, `oauth.forget`.
- `[deeptutor/api/routers/space_mcp.py:authorize_server]`: `async authorize_server(name: str, request: Request) -> dict[str, Any]`. Begin an OAuth consent for one of the caller's servers. Imported DeepTutor calls: `current_owner_id`, `describe_connect_failure`, `load_user_mcp_config`, `oauth.begin_authorization`, `oauth.oauth_redirect_uri`, `t`.
- `[deeptutor/api/routers/space_mcp.py:oauth_callback]`: `async oauth_callback(code: str='', state: str='', error: str='', error_description: str='') -> Response`. Where the authorization server sends the browser back. Imported DeepTutor calls: `oauth.complete_authorization`, `t`.
- `[deeptutor/api/routers/space_mcp.py:test_server]`: `async test_server(name: str, payload: ServerPayload) -> dict[str, Any]`. Probe a definition before saving it. Imported DeepTutor calls: `current_owner_id`, `probe_server`.
- `[deeptutor/api/routers/space_mcp.py:get_catalog]`: `async get_catalog(q: str='', category: str='', tier: str='', cursor: str='', limit: int=30) -> dict[str, Any]`. Imported DeepTutor calls: `category_counts`, `current_owner_id`, `load_user_mcp_config`, `search_catalog`.
- `[deeptutor/api/routers/space_mcp.py:install_catalog_entry]`: `async install_catalog_entry(entry_id: str, payload: InstallPayload) -> dict[str, Any]`. Imported DeepTutor calls: `assert_name_available`, `build_server_config`, `current_owner_id`, `get_entry`, `get_mcp_manager`, `store_secrets`, `t`.

### Local schema / class surface

- `[deeptutor/api/routers/space_mcp.py:ServerPayload]` extends `BaseModel`. A server definition plus the credential values to store beside it. Declared fields/default expressions: `config: MCPServerConfig`; `secrets: dict[str, str] = Field(default_factory=dict)`.
- `[deeptutor/api/routers/space_mcp.py:InstallPayload]` extends `BaseModel`. Install a catalog entry, optionally under a different local name. Declared fields/default expressions: `name: str = ''`; `secrets: dict[str, str] = Field(default_factory=dict)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.multi_user.paths`, `deeptutor.services.i18n`, `deeptutor.services.mcp`, `deeptutor.services.mcp.catalog`, `deeptutor.services.mcp.manager`, `deeptutor.services.mcp.secrets`, `deeptutor.services.mcp.user_config`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/space/mcp`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/space_mcp.py:upsert_server]` contains explicit failure outcomes: `_refuse(exc)`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/space_mcp.py:authorize_server]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=t('mcp.server_missing', name=name))`; `HTTPException(status_code=400, detail={'code': 'mcp.not_oauth', 'message': t('mcp.not_oauth')})`; `HTTPException(status_code=400, detail={'code': 'mcp.oauth_start_failed', 'message': describe_connect_failure(exc)})`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/space_mcp.py:install_catalog_entry]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=t('mcp.catalog_entry_missing', id=entry_id))`; `HTTPException(status_code=403, detail={'code': 'mcp.entry_admin_only', 'message': t('mcp.entry_admin_only')})`; `HTTPException(status_code=400, detail={'code': 'mcp.missing_credential', 'message': str(exc)})`; `_refuse(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/space_mcp.py:upsert_server]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(save_user_server, owner, name, cfg)`.
- `[deeptutor/api/routers/space_mcp.py:install_catalog_entry]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(save_user_server, owner, name, built.config)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
