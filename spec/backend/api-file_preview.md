# API: file_preview

## Overview

Authenticated, same-origin Office document preview as a paginated PDF.

Transport boundary: 2 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/file_preview.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/file-preview/pdf` | `[deeptutor/api/routers/file_preview.py:preview_office_source]` | mount: `require_auth`; local policy/scope calls: `_assert_surface`, `_resolve_authorized_file`, `_resolve_kb_raw_file_or_404`, `assert_learning_surface` |
| POST | `/api/file-preview/pdf` | `[deeptutor/api/routers/file_preview.py:preview_office_upload]` | mount: `require_auth`; local policy/scope calls: `_assert_surface`, `assert_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/file_preview.py:preview_office_source]`: `async preview_office_source(source: str, request: Request) -> Response`. Render a file URL that this same authenticated user could open.
- `[deeptutor/api/routers/file_preview.py:preview_office_upload]`: `async preview_office_upload(file: UploadFile=File(...)) -> Response`. Render a bounded pending Blob/data attachment that has no file URL.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.knowledge`, `deeptutor.api.routers.outputs`, `deeptutor.api.routers.workspace`, `deeptutor.api.utils.http_headers`, `deeptutor.multi_user.learning_access`, `deeptutor.multi_user.paths`, `deeptutor.services.office_preview`, `deeptutor.services.storage`, `deeptutor.services.workspace`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.knowledge`, `deeptutor.services.workspace.models`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/file-preview`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/file_preview.py:_source_path]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Invalid preview source')`; `HTTPException(status_code=400, detail='Preview source must be a local file URL')`; `HTTPException(status_code=400, detail='Invalid preview source query')`; `HTTPException(status_code=400, detail='Conflicting workspace scopes')`; `HTTPException(status_code=404, detail='Preview source not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_preview.py:_resolve_authorized_file]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Unsupported preview source URL')`; `HTTPException(status_code=501, detail='Attachment backend not servable')`; `HTTPException(status_code=404, detail='Preview source not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_preview.py:_read_bounded]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Preview source not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_preview.py:_assert_surface]` contains explicit failure outcomes: `HTTPException(status_code=403, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_preview.py:_pdf_response]` contains explicit failure outcomes: `HTTPException(status_code=415, detail='Unsupported Office file type')`; `HTTPException(status_code=422, detail=str(exc))`; `HTTPException(status_code=503, detail=str(exc))`; `HTTPException(status_code=504, detail=str(exc))`; `HTTPException(status_code=502, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_preview.py:preview_office_upload]` contains explicit failure outcomes: `HTTPException(status_code=415, detail='Unsupported Office file type')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/file_preview.py:preview_office_source]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_read_bounded, path)`.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
