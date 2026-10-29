# API: plugins

## Overview

Authenticated introspection and managed plugin HTTP route dispatch.

Transport boundary: 18 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Dynamic routing and policy

Five explicit catch-all method registrations (GET/POST/PUT/PATCH/DELETE) dispatch plugin-owned HTTP requests after `_authenticate_plugin_route` resolves the matched plugin route policy. Managed catalog/state/info and lifecycle routes have their own authenticated/admin dependencies; frontend-page/asset routes use page-specific authentication. A plugin's internal route set depends on the installed registry and is not a fixed source enum. Frontend assets and responses are returned through the module's policy/header helpers; wildcard routing is not blanket unauthenticated access.

## Key files

- `deeptutor/api/routers/plugins.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/plugins/extensions` | `[deeptutor/api/routers/plugins.py:list_extensions]` | handler: `_require_authenticated` |
| GET | `/api/plugins/{plugin_id}/pages/{extension_id}` | `[deeptutor/api/routers/plugins.py:redirect_plugin_frontend_page]` | handler: `_authenticate_plugin_page` |
| GET | `/api/plugins/{plugin_id}/pages/{extension_id}/` | `[deeptutor/api/routers/plugins.py:get_plugin_frontend_page]` | handler: `_authenticate_plugin_page` |
| GET | `/api/plugins/{plugin_id}/pages/{extension_id}/assets/{asset_path:path}` | `[deeptutor/api/routers/plugins.py:get_plugin_frontend_asset]` | handler: `_authenticate_plugin_page` |
| GET | `/api/plugins/catalog` | `[deeptutor/api/routers/plugins.py:plugin_catalog]` | handler: `_require_authenticated` |
| GET | `/api/plugins/state` | `[deeptutor/api/routers/plugins.py:plugin_state]` | handler: `_require_authenticated` |
| GET | `/api/plugins/{plugin_id}/info` | `[deeptutor/api/routers/plugins.py:plugin_info]` | handler: `_require_authenticated` |
| POST | `/api/plugins/{plugin_id}/approve` | `[deeptutor/api/routers/plugins.py:approve_plugin]` | handler: `_require_admin` |
| POST | `/api/plugins/{plugin_id}/enable` | `[deeptutor/api/routers/plugins.py:enable_plugin]` | handler: `_require_admin` |
| POST | `/api/plugins/{plugin_id}/disable` | `[deeptutor/api/routers/plugins.py:disable_plugin]` | handler: `_require_admin` |
| POST | `/api/plugins/{plugin_id}/install` | `[deeptutor/api/routers/plugins.py:install_plugin]` | handler: `_require_admin` |
| POST | `/api/plugins/{plugin_id}/rollback` | `[deeptutor/api/routers/plugins.py:rollback_plugin]` | handler: `_require_admin` |
| DELETE | `/api/plugins/{plugin_id}/installation` | `[deeptutor/api/routers/plugins.py:uninstall_plugin]` | handler: `_require_admin` |
| GET | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| POST | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| PUT | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| PATCH | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |
| DELETE | `/api/plugins/{plugin_id}/{plugin_path:path}` | `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` | handler: `_authenticate_plugin_route` |

### Handler contracts

- `[deeptutor/api/routers/plugins.py:list_extensions]`: `list_extensions() -> dict[str, Any]`.
- `[deeptutor/api/routers/plugins.py:redirect_plugin_frontend_page]`: `redirect_plugin_frontend_page(request: Request) -> RedirectResponse`.
- `[deeptutor/api/routers/plugins.py:get_plugin_frontend_page]`: `get_plugin_frontend_page(request: Request) -> FileResponse`. Imported DeepTutor calls: `load_frontend_page_manifest`, `resolve_frontend_page_asset`.
- `[deeptutor/api/routers/plugins.py:get_plugin_frontend_asset]`: `get_plugin_frontend_asset(request: Request) -> FileResponse`. Imported DeepTutor calls: `load_frontend_page_manifest`, `resolve_frontend_page_asset`.
- `[deeptutor/api/routers/plugins.py:plugin_catalog]`: `plugin_catalog()`. Imported DeepTutor calls: `load_catalog`.
- `[deeptutor/api/routers/plugins.py:plugin_state]`: `plugin_state()`.
- `[deeptutor/api/routers/plugins.py:plugin_info]`: `plugin_info(plugin_id: str)`.
- `[deeptutor/api/routers/plugins.py:approve_plugin]`: `approve_plugin(plugin_id: str, payload: ApprovalRequest)`.
- `[deeptutor/api/routers/plugins.py:enable_plugin]`: `enable_plugin(plugin_id: str)`.
- `[deeptutor/api/routers/plugins.py:disable_plugin]`: `disable_plugin(plugin_id: str)`.
- `[deeptutor/api/routers/plugins.py:install_plugin]`: `install_plugin(plugin_id: str, payload: InstallRequest)`. Imported DeepTutor calls: `CatalogInstallManager`, `PluginLifecycleManager`.
- `[deeptutor/api/routers/plugins.py:rollback_plugin]`: `rollback_plugin(plugin_id: str)`. Imported DeepTutor calls: `PluginLifecycleManager`.
- `[deeptutor/api/routers/plugins.py:uninstall_plugin]`: `uninstall_plugin(plugin_id: str)`. Imported DeepTutor calls: `PluginLifecycleManager`.
- `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]`: `async dispatch_plugin_route(request: Request) -> Response`. Imported DeepTutor calls: `PluginWorkerHttpRoute`.

### Local schema / class surface

- `[deeptutor/api/routers/plugins.py:ApprovalRequest]` extends `BaseModel`. Declared fields/default expressions: `snapshot_digest: str = Field(pattern='^[0-9a-f]{64}$')`.
- `[deeptutor/api/routers/plugins.py:InstallRequest]` extends `BaseModel`. Declared fields/default expressions: `version: str = Field(default='latest', max_length=64)`; `allow_deprecated: bool = False`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.plugins.catalog`, `deeptutor.plugins.distribution`, `deeptutor.plugins.frontend`, `deeptutor.plugins.lifecycle`, `deeptutor.plugins.manifest`, `deeptutor.plugins.registry`, `deeptutor.plugins.runtime`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/plugins`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/plugins.py:redirect_plugin_frontend_page]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Plugin page not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:get_plugin_frontend_page]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Plugin page not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:get_plugin_frontend_asset]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Plugin page not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Plugin route not found')`; `HTTPException(status_code=405, detail='Method not allowed', headers={'Allow': ', '.join(extension.methods)})`; `HTTPException(status_code=413, detail='Plugin request body is too large')`; `HTTPException(status_code=500, detail='Plugin route failed')`; `HTTPException(status_code=400, detail='Request body must be JSON')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:plugin_info]` contains explicit failure outcomes: `HTTPException(404, 'Plugin not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:approve_plugin]` contains explicit failure outcomes: `HTTPException(409, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:enable_plugin]` contains explicit failure outcomes: `HTTPException(409, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:disable_plugin]` contains explicit failure outcomes: `HTTPException(409, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:install_plugin]` contains explicit failure outcomes: `HTTPException(409, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:rollback_plugin]` contains explicit failure outcomes: `HTTPException(409, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/plugins.py:uninstall_plugin]` contains explicit failure outcomes: `HTTPException(409, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(worker.handle, method=request.method, path=extension.path, query=query, body=body)`.
- `[deeptutor/api/routers/plugins.py:_frontend_file_response]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path, media_type=media_type, headers={'Cache-Control': 'no-store', 'Vary': 'Authorization, Cookie', 'Content-Security-Policy': _FRONTEND_CSP, 'Cross-Origin-Resource-Policy': 'cross-origin' if asset else 'same-origin', 'Permissions-Policy': 'camera=(), microphone=(), geolocation=()', 'Referrer-Policy': 'no-referrer', 'X-Content-Type-Options': 'nosniff'})`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
