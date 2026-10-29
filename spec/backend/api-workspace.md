# API: workspace

## Overview

Content-workspace settings and authenticated presentation delivery.

Transport boundary: 23 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/workspace.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| POST | `/api/settings/workspace/knowledge-bases/preview-move` | `[deeptutor/api/routers/workspace.py:preview_knowledge_move]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/knowledge-bases/move` | `[deeptutor/api/routers/workspace.py:move_knowledge_base]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| GET | `/api/settings/workspace/data/discover` | `[deeptutor/api/routers/workspace.py:discover_workspace_data]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/data/preview` | `[deeptutor/api/routers/workspace.py:preview_workspace_data]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/data/migrate` | `[deeptutor/api/routers/workspace.py:migrate_workspace_data]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/data/export` | `[deeptutor/api/routers/workspace.py:export_workspace_data]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| GET | `/api/settings/workspace/data/operations` | `[deeptutor/api/routers/workspace.py:workspace_data_operations]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| POST | `/api/settings/workspace/data/operations/{operation_id}/recover` | `[deeptutor/api/routers/workspace.py:recover_workspace_migration]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| GET | `/api/settings/workspace/data/exports/{operation_id}` | `[deeptutor/api/routers/workspace.py:download_workspace_export]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_migration_access` |
| GET | `/api/settings/workspace/registrations` | `[deeptutor/api/routers/workspace.py:list_workspaces]` | mount: `require_learning_surface` |
| POST | `/api/settings/workspace/registrations/migrate-root` | `[deeptutor/api/routers/workspace.py:migrate_workspace_root]` | mount: `require_learning_surface`; local policy/scope calls: `assert_no_pending_recovery` |
| POST | `/api/settings/workspace/registrations/{workspace_id}/migrate` | `[deeptutor/api/routers/workspace.py:migrate_registered_workspace]` | mount: `require_learning_surface`; local policy/scope calls: `assert_no_pending_recovery` |
| GET | `/api/settings/workspace/registrations/system-snapshot` | `[deeptutor/api/routers/workspace.py:system_workspace_snapshot]` | mount: `require_learning_surface` |
| POST | `/api/settings/workspace/registrations/system-snapshot` | `[deeptutor/api/routers/workspace.py:system_workspace_snapshot]` | mount: `require_learning_surface` |
| GET | `/api/settings/workspace/resource-usage` | `[deeptutor/api/routers/workspace.py:workspace_resource_usage]` | mount: `require_learning_surface` |
| GET | `/api/settings/workspace/resources` | `[deeptutor/api/routers/workspace.py:workspace_resource_catalog]` | mount: `require_learning_surface` |
| POST | `/api/settings/workspace/registrations` | `[deeptutor/api/routers/workspace.py:create_workspace]` | mount: `require_learning_surface` |
| PATCH | `/api/settings/workspace/registrations/{workspace_id}` | `[deeptutor/api/routers/workspace.py:update_registered_workspace]` | mount: `require_learning_surface`; local policy/scope calls: `assert_no_pending_recovery` |
| GET | `/api/settings/workspace` | `[deeptutor/api/routers/workspace.py:get_workspace_settings]` | mount: `require_learning_surface` |
| POST | `/api/settings/workspace/validate` | `[deeptutor/api/routers/workspace.py:validate_workspace]` | mount: `require_learning_surface` |
| PUT | `/api/settings/workspace` | `[deeptutor/api/routers/workspace.py:update_workspace]` | mount: `require_learning_surface` |
| GET | `/files/workspace-items/{workspace_id}/{workspace_item_id}` | `[deeptutor/api/routers/workspace.py:read_workspace_item]` | handler: `require_auth`; local policy/scope calls: `visible_partners` |
| HEAD | `/files/workspace-items/{workspace_id}/{workspace_item_id}` | `[deeptutor/api/routers/workspace.py:read_workspace_item]` | handler: `require_auth`; local policy/scope calls: `visible_partners` |

### Handler contracts

- `[deeptutor/api/routers/workspace.py:preview_knowledge_move]`: `async preview_knowledge_move(payload: KnowledgeMovePayload) -> dict`.
- `[deeptutor/api/routers/workspace.py:move_knowledge_base]`: `async move_knowledge_base(payload: KnowledgeMovePayload) -> dict`.
- `[deeptutor/api/routers/workspace.py:discover_workspace_data]`: `async discover_workspace_data(source_workspace_id: str='') -> dict`.
- `[deeptutor/api/routers/workspace.py:preview_workspace_data]`: `async preview_workspace_data(payload: DataMigrationPayload) -> dict`.
- `[deeptutor/api/routers/workspace.py:migrate_workspace_data]`: `async migrate_workspace_data(payload: DataMigrationPayload) -> dict`.
- `[deeptutor/api/routers/workspace.py:export_workspace_data]`: `async export_workspace_data(payload: DataMigrationPayload) -> dict`.
- `[deeptutor/api/routers/workspace.py:workspace_data_operations]`: `async workspace_data_operations() -> dict`.
- `[deeptutor/api/routers/workspace.py:recover_workspace_migration]`: `async recover_workspace_migration(operation_id: str) -> dict`.
- `[deeptutor/api/routers/workspace.py:download_workspace_export]`: `async download_workspace_export(operation_id: str) -> FileResponse`.
- `[deeptutor/api/routers/workspace.py:list_workspaces]`: `async list_workspaces() -> dict`. Imported DeepTutor calls: `get_content_workspace_service`.
- `[deeptutor/api/routers/workspace.py:migrate_workspace_root]`: `async migrate_workspace_root(payload: WorkspaceMigrationPayload) -> dict`.
- `[deeptutor/api/routers/workspace.py:migrate_registered_workspace]`: `async migrate_registered_workspace(workspace_id: str, payload: WorkspaceMigrationPayload) -> dict`.
- `[deeptutor/api/routers/workspace.py:system_workspace_snapshot]`: `async system_workspace_snapshot() -> dict`. Imported DeepTutor calls: `get_content_workspace_service`.
- `[deeptutor/api/routers/workspace.py:workspace_resource_usage]`: `async workspace_resource_usage(kind: str, resource_id: str, skill_workspace: str='') -> dict`.
- `[deeptutor/api/routers/workspace.py:workspace_resource_catalog]`: `async workspace_resource_catalog(workspace_id: str='') -> dict`.
- `[deeptutor/api/routers/workspace.py:create_workspace]`: `async create_workspace(payload: CreateWorkspacePayload) -> dict`. Imported DeepTutor calls: `get_content_workspace_service`.
- `[deeptutor/api/routers/workspace.py:update_registered_workspace]`: `async update_registered_workspace(workspace_id: str, payload: UpdateWorkspacePayload) -> dict`. Imported DeepTutor calls: `get_content_workspace_service`.
- `[deeptutor/api/routers/workspace.py:get_workspace_settings]`: `async get_workspace_settings() -> dict`. Imported DeepTutor calls: `get_content_workspace_service`.
- `[deeptutor/api/routers/workspace.py:validate_workspace]`: `async validate_workspace(payload: WorkspacePathPayload) -> dict`. Imported DeepTutor calls: `get_content_workspace_service`.
- `[deeptutor/api/routers/workspace.py:update_workspace]`: `async update_workspace(payload: WorkspacePathPayload) -> dict`. Imported DeepTutor calls: `get_content_workspace_service`.
- `[deeptutor/api/routers/workspace.py:read_workspace_item]`: `async read_workspace_item(workspace_id: str, workspace_item_id: str, _auth: TokenPayload \| None=Depends(require_auth)) -> FileResponse`. Imported DeepTutor calls: `get_content_workspace_service`.

### Local schema / class surface

- `[deeptutor/api/routers/workspace.py:WorkspacePathPayload]` extends `BaseModel`. Declared fields/default expressions: `path: str \| None = None`.
- `[deeptutor/api/routers/workspace.py:CreateWorkspacePayload]` extends `BaseModel`. Declared fields/default expressions: `instructions: str \| None = Field(default=None, max_length=MAX_WORKSPACE_INSTRUCTIONS_CHARS)`; `resources: WorkspaceResources \| None = None`; `name: str = Field(min_length=1, max_length=100)`; `path: str \| None = None`.
- `[deeptutor/api/routers/workspace.py:UpdateWorkspacePayload]` extends `BaseModel`. Declared fields/default expressions: `instructions: str \| None = Field(default=None, max_length=MAX_WORKSPACE_INSTRUCTIONS_CHARS)`; `resources: WorkspaceResources \| None = None`; `name: str \| None = Field(default=None, min_length=1, max_length=100)`; `archived: bool \| None = None`.
- `[deeptutor/api/routers/workspace.py:DataMigrationPayload]` extends `BaseModel`. Declared fields/default expressions: `source_workspace_id: str = ''`; `target_workspace_id: str = ''`; `features: list[str] = Field(min_length=1)`; `include_historical: bool = False`.
- `[deeptutor/api/routers/workspace.py:KnowledgeMovePayload]` extends `BaseModel`. Declared fields/default expressions: `source_id: str = Field(min_length=1)`; `target_workspace_id: str = ''`.
- `[deeptutor/api/routers/workspace.py:WorkspaceMigrationPayload]` extends `BaseModel`. Declared fields/default expressions: `path: str = Field(min_length=1)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.multi_user.learning_access`, `deeptutor.multi_user.partner_access`, `deeptutor.multi_user.paths`, `deeptutor.services.auth`, `deeptutor.services.partners.scope`, `deeptutor.services.session`, `deeptutor.services.workspace`, `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.data_migration`, `deeptutor.services.workspace.kb_move`, `deeptutor.services.workspace.models`, `deeptutor.services.workspace.resources`.
- Used by `[deeptutor/api/main.py:app]` through `files_router` at `/files/workspace-items`, `settings_router` at `/api/settings/workspace`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/workspace.py:_data_operation]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:_assert_migration_access]` contains explicit failure outcomes: `HTTPException(status_code=403, detail='Data migration and export are managed by the guardian for this learning account.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:download_workspace_export]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:_migrate_workspaces]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=str(exc))`; `WorkspaceError('Wait for running conversations to finish before migrating workspace storage.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:system_workspace_snapshot]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:workspace_resource_usage]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:workspace_resource_catalog]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:create_workspace]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:update_registered_workspace]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:update_workspace]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/workspace.py:read_workspace_item]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='File not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/workspace.py:_data_operation]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.create_task(asyncio.to_thread(function, *args, **kwargs))`; `asyncio.to_thread(function, *args, **kwargs)`.
- `[deeptutor/api/routers/workspace.py:workspace_data_operations]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(operations)`.
- `[deeptutor/api/routers/workspace.py:download_workspace_export]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(export_path(operation_id), media_type='application/zip', filename=f'deeptutor-data-{operation_id[:8]}.zip')`.
- `[deeptutor/api/routers/workspace.py:_migrate_workspaces]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.create_task(perform())`; `asyncio.to_thread(service.migrate_workspace, workspace_id, path)`; `asyncio.to_thread(service.migrate_root, path)`.
- `[deeptutor/api/routers/workspace.py:workspace_resource_catalog]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(resource_catalog, workspace_id=workspace_id)`.
- `[deeptutor/api/routers/workspace.py:read_workspace_item]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path, media_type=item.mime_type, filename=item.filename, content_disposition_type='inline', headers={'ETag': f'"{item.sha256}"', 'Cache-Control': 'private, max-age=31536000, immutable', 'X-Content-Type-Options': 'nosniff', 'Content-Security-Policy': "sandbox; default-src 'none'; img-src data: blob:; media-src 'self' blob:; style-src 'unsafe-inline'"})`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
