# API: visualizers

## Overview

Per-user visualizer catalog, lifecycle and sandbox asset routes.

Transport boundary: 7 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/visualizers.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/visualizers/list` | `[deeptutor/api/routers/visualizers.py:list_visualizers]` | mount: `require_learning_surface` |
| POST | `/api/visualizers/bundled/{visualizer_id}/install` | `[deeptutor/api/routers/visualizers.py:install_bundled]` | mount: `require_learning_surface` |
| POST | `/api/visualizers/{visualizer_id}/enable` | `[deeptutor/api/routers/visualizers.py:enable_visualizer]` | mount: `require_learning_surface` |
| POST | `/api/visualizers/{visualizer_id}/disable` | `[deeptutor/api/routers/visualizers.py:disable_visualizer]` | mount: `require_learning_surface` |
| DELETE | `/api/visualizers/{visualizer_id}` | `[deeptutor/api/routers/visualizers.py:uninstall_visualizer]` | mount: `require_learning_surface` |
| POST | `/api/visualizers/import` | `[deeptutor/api/routers/visualizers.py:import_visualizer]` | mount: `require_learning_surface` |
| GET | `/api/visualizers/{visualizer_id}/assets/{asset_path:path}` | `[deeptutor/api/routers/visualizers.py:get_visualizer_asset]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/visualizers.py:list_visualizers]`: `async list_visualizers() -> dict[str, object]`. Imported DeepTutor calls: `get_visualizer_registry`.
- `[deeptutor/api/routers/visualizers.py:install_bundled]`: `async install_bundled(visualizer_id: str) -> dict[str, object]`. Imported DeepTutor calls: `get_visualizer_registry`.
- `[deeptutor/api/routers/visualizers.py:enable_visualizer]`: `async enable_visualizer(visualizer_id: str) -> dict[str, str]`. Imported DeepTutor calls: `get_visualizer_registry`.
- `[deeptutor/api/routers/visualizers.py:disable_visualizer]`: `async disable_visualizer(visualizer_id: str) -> dict[str, str]`. Imported DeepTutor calls: `get_visualizer_registry`.
- `[deeptutor/api/routers/visualizers.py:uninstall_visualizer]`: `async uninstall_visualizer(visualizer_id: str) -> dict[str, str]`. Imported DeepTutor calls: `get_visualizer_registry`.
- `[deeptutor/api/routers/visualizers.py:import_visualizer]`: `async import_visualizer(file: UploadFile=File(...)) -> dict[str, object]`. Install one declarative ``visualizer.json`` + iframe bundle zip. Imported DeepTutor calls: `get_visualizer_registry`.
- `[deeptutor/api/routers/visualizers.py:get_visualizer_asset]`: `async get_visualizer_asset(visualizer_id: str, asset_path: str) -> FileResponse`. Imported DeepTutor calls: `get_visualizer_registry`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.visualizers.registry`, `deeptutor.visualizers.store`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/visualizers`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/visualizers.py:install_bundled]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/visualizers.py:enable_visualizer]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/visualizers.py:disable_visualizer]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/visualizers.py:uninstall_visualizer]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/visualizers.py:import_visualizer]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='visualizer package must be a zip file')`; `_http_error(exc)`; `HTTPException(status_code=413, detail='visualizer package exceeds 25 MB')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/visualizers.py:get_visualizer_asset]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/visualizers.py:import_visualizer]` contains these I/O/task/response-producing calls on its execution branches: `temp_path.unlink(missing_ok=True)`.
- `[deeptutor/api/routers/visualizers.py:get_visualizer_asset]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path, headers={'Cache-Control': 'private, max-age=300', 'Content-Security-Policy': _IFRAME_CSP, 'Cross-Origin-Resource-Policy': 'same-origin', 'X-Content-Type-Options': 'nosniff'})`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
