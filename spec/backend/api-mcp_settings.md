# API: mcp_settings

## Overview

MCP Settings API Router

Transport boundary: 5 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/mcp_settings.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/settings/mcp` | `[deeptutor/api/routers/mcp_settings.py:get_mcp_settings]` | mount: `require_learning_surface`; router: `require_admin` |
| PUT | `/api/settings/mcp` | `[deeptutor/api/routers/mcp_settings.py:update_mcp_settings]` | mount: `require_learning_surface`; router: `require_admin` |
| PUT | `/api/settings/mcp/servers/{name}` | `[deeptutor/api/routers/mcp_settings.py:upsert_mcp_server]` | mount: `require_learning_surface`; router: `require_admin` |
| DELETE | `/api/settings/mcp/servers/{name}` | `[deeptutor/api/routers/mcp_settings.py:delete_mcp_server]` | mount: `require_learning_surface`; router: `require_admin` |
| POST | `/api/settings/mcp/test` | `[deeptutor/api/routers/mcp_settings.py:test_mcp_server]` | mount: `require_learning_surface`; router: `require_admin` |

### Handler contracts

- `[deeptutor/api/routers/mcp_settings.py:get_mcp_settings]`: `async get_mcp_settings() -> dict[str, Any]`. Imported DeepTutor calls: `get_mcp_manager`, `load_mcp_config`.
- `[deeptutor/api/routers/mcp_settings.py:update_mcp_settings]`: `async update_mcp_settings(payload: MCPSettingsPayload) -> dict[str, Any]`. Imported DeepTutor calls: `MCPConfig`, `get_mcp_manager`, `save_mcp_config`.
- `[deeptutor/api/routers/mcp_settings.py:upsert_mcp_server]`: `async upsert_mcp_server(name: str, cfg: MCPServerConfig) -> dict[str, Any]`. Upsert one server, leaving every other entry byte-identical. Imported DeepTutor calls: `MCPConfig`, `get_mcp_manager`, `load_mcp_config`, `save_mcp_config`.
- `[deeptutor/api/routers/mcp_settings.py:delete_mcp_server]`: `async delete_mcp_server(name: str) -> dict[str, Any]`. Imported DeepTutor calls: `MCPConfig`, `get_mcp_manager`, `load_mcp_config`, `save_mcp_config`.
- `[deeptutor/api/routers/mcp_settings.py:test_mcp_server]`: `async test_mcp_server(cfg: MCPServerConfig) -> dict[str, Any]`. Imported DeepTutor calls: `probe_server`, `t`, `validate_mcp_url`.

### Local schema / class surface

- `[deeptutor/api/routers/mcp_settings.py:MCPSettingsPayload]` extends `BaseModel`. Declared fields/default expressions: `servers: dict[str, MCPServerConfig] = Field(default_factory=dict)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.services.i18n`, `deeptutor.services.mcp`, `deeptutor.services.mcp.manager`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/settings/mcp`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/mcp_settings.py:_validate_servers]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=t('mcp.configure_command_or_url', name=name))`; `HTTPException(status_code=400, detail=t('mcp.server_error', name=name, error=error))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mcp_settings.py:update_mcp_settings]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mcp_settings.py:upsert_mcp_server]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mcp_settings.py:test_mcp_server]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=t('mcp.configure_before_testing'))`; `HTTPException(status_code=400, detail=error)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
