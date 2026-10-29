# API: space_cli_apps

## Overview

CLI apps API

Transport boundary: 5 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Installation versus per-user use

The main mount applies learning-surface auth. Read/catalog/preference handlers resolve current owner; installation and uninstallation additionally declare require_admin. Account enablement does not grant arbitrary package installation, and a catalog entry is distinct from an installed/deferred runtime provider.

## Key files

- `deeptutor/api/routers/space_cli_apps.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/space/cli-apps/apps` | `[deeptutor/api/routers/space_cli_apps.py:list_apps]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| PUT | `/api/space/cli-apps/apps/{app_id}/enabled` | `[deeptutor/api/routers/space_cli_apps.py:set_enabled]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| GET | `/api/space/cli-apps/catalog` | `[deeptutor/api/routers/space_cli_apps.py:get_catalog]` | mount: `require_learning_surface` |
| POST | `/api/space/cli-apps/catalog/{app_id}/install` | `[deeptutor/api/routers/space_cli_apps.py:install]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `current_owner_id` |
| DELETE | `/api/space/cli-apps/apps/{app_id}` | `[deeptutor/api/routers/space_cli_apps.py:uninstall]` | mount: `require_learning_surface`; handler: `require_admin`; local policy/scope calls: `current_owner_id` |

### Handler contracts

- `[deeptutor/api/routers/space_cli_apps.py:list_apps]`: `async list_apps() -> dict[str, Any]`. Installed apps as *this* caller sees them. Imported DeepTutor calls: `allowed_cli_apps`, `catalog_pin`, `current_owner_id`, `disabled_apps`, `exec_override`, `load_installed`.
- `[deeptutor/api/routers/space_cli_apps.py:set_enabled]`: `async set_enabled(app_id: str, payload: EnabledPayload) -> dict[str, Any]`. Switch one app on or off for the calling account. Imported DeepTutor calls: `allowed_cli_apps`, `current_owner_id`, `load_installed`, `set_app_enabled`, `t`.
- `[deeptutor/api/routers/space_cli_apps.py:get_catalog]`: `async get_catalog(q: str='', category: str='', installable_only: bool=True, cursor: str='', limit: int=24) -> dict[str, Any]`. The store. Readable by anyone; installing is admin-only. Imported DeepTutor calls: `catalog_pin`, `category_counts`, `load_installed`, `search_catalog`.
- `[deeptutor/api/routers/space_cli_apps.py:install]`: `async install(app_id: str) -> dict[str, Any]`. Install one app for the deployment. Administrator only. Imported DeepTutor calls: `get_entry`, `t`.
- `[deeptutor/api/routers/space_cli_apps.py:uninstall]`: `async uninstall(app_id: str) -> dict[str, Any]`. Remove one app from the deployment. Administrator only.

### Local schema / class surface

- `[deeptutor/api/routers/space_cli_apps.py:EnabledPayload]` extends `BaseModel`. Declared fields/default expressions: `enabled: bool`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.multi_user.paths`, `deeptutor.multi_user.tool_access`, `deeptutor.services.cli_apps`, `deeptutor.services.cli_apps.installer`, `deeptutor.services.cli_apps.models`, `deeptutor.services.cli_apps.state`, `deeptutor.services.i18n`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/space/cli-apps`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/space_cli_apps.py:set_enabled]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=t('cli_apps.not_installed', app=app_id))`; `HTTPException(status_code=403, detail={'code': 'cli.not_granted', 'message': t('cli_apps.entry_admin_only')})`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/space_cli_apps.py:install]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=t('cli_apps.not_in_catalog', id=app_id))`; `HTTPException(status_code=400, detail={'code': outcome.code or 'cli.install_failed', 'message': outcome.message, 'log': outcome.log})`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
