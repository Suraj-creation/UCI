# API: file_library

## Overview

HTTP endpoints for the Persistent File Library (issue #1437).

Transport boundary: 8 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/file_library.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/files/library/` | `[deeptutor/api/routers/file_library.py:list_library_files]` | mount: `require_learning_surface`; handler: `require_auth` |
| POST | `/files/library/` | `[deeptutor/api/routers/file_library.py:add_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| GET | `/files/library/search` | `[deeptutor/api/routers/file_library.py:search_library_files]` | mount: `require_learning_surface`; handler: `require_auth` |
| GET | `/files/library/{file_id}` | `[deeptutor/api/routers/file_library.py:get_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| GET | `/files/library/{file_id}/download` | `[deeptutor/api/routers/file_library.py:download_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| HEAD | `/files/library/{file_id}/download` | `[deeptutor/api/routers/file_library.py:download_library_file_head]` | mount: `require_learning_surface`; handler: `require_auth` |
| DELETE | `/files/library/{file_id}` | `[deeptutor/api/routers/file_library.py:delete_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |
| POST | `/files/library/{file_id}/restore` | `[deeptutor/api/routers/file_library.py:restore_library_file]` | mount: `require_learning_surface`; handler: `require_auth` |

### Handler contracts

- `[deeptutor/api/routers/file_library.py:list_library_files]`: `async list_library_files(limit: int=Query(default=50, ge=1, le=200), offset: int=Query(default=0, ge=0), _auth: TokenPayload=Depends(require_auth)) -> list[dict]`. List active library entries, newest first.
- `[deeptutor/api/routers/file_library.py:add_library_file]`: `async add_library_file(filename: str=File(..., description='Original filename'), mime_type: str=Form(''), file: bytes=File(..., description='Raw file bytes'), _auth: TokenPayload=Depends(require_auth)) -> dict`. Add a file to the library.
- `[deeptutor/api/routers/file_library.py:search_library_files]`: `async search_library_files(q: str=Query(..., min_length=1, max_length=200), _auth: TokenPayload=Depends(require_auth)) -> list[dict]`. Search library entries by filename (case-insensitive substring).
- `[deeptutor/api/routers/file_library.py:get_library_file]`: `async get_library_file(file_id: str, _auth: TokenPayload=Depends(require_auth)) -> dict`. Get a single library entry by id (includes soft-deleted).
- `[deeptutor/api/routers/file_library.py:download_library_file]`: `async download_library_file(file_id: str, _auth: TokenPayload=Depends(require_auth)) -> FileResponse`. Download a library file by id.
- `[deeptutor/api/routers/file_library.py:download_library_file_head]`: `async download_library_file_head(file_id: str, _auth: TokenPayload=Depends(require_auth)) -> None`. Check whether a library file exists (HEAD only).
- `[deeptutor/api/routers/file_library.py:delete_library_file]`: `async delete_library_file(file_id: str, _auth: TokenPayload=Depends(require_auth)) -> dict`. Soft-delete a library file (sets is_deleted=1).
- `[deeptutor/api/routers/file_library.py:restore_library_file]`: `async restore_library_file(file_id: str, _auth: TokenPayload=Depends(require_auth)) -> dict`. Restore a soft-deleted library file.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.services.auth`, `deeptutor.services.storage`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/files/library`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/file_library.py:get_library_file]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='File not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_library.py:download_library_file]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='File not found')`; `HTTPException(status_code=404, detail='File not found on disk')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_library.py:download_library_file_head]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='File not found')`; `HTTPException(status_code=404, detail='File not found on disk')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_library.py:delete_library_file]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='File not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/file_library.py:restore_library_file]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='File not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/file_library.py:download_library_file]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path, media_type=media_type, filename=entry['filename'], headers={'Cache-Control': 'private, max-age=31536000, immutable', 'X-Content-Type-Options': 'nosniff'})`.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
