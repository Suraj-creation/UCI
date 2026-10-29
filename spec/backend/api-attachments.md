# API: attachments

## Overview

HTTP endpoint for chat attachment downloads / previews.

Transport boundary: 1 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Attachment delivery scope

The actual main mount applies learning-surface authentication; the module's old future-multi-user commentary does not override that mount. `[deeptutor/api/routers/attachments.py:get_attachment]` requires LocalDiskAttachmentStore, resolves the three path components through the store and returns404 for no resolved file,501 for unsupported storage. Content-Disposition is inline with Unicode-safe header construction, guessed MIME fallback and private revalidation caching.

## Key files

- `deeptutor/api/routers/attachments.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/files/attachments/{session_id}/{attachment_id}/{filename:path}` | `[deeptutor/api/routers/attachments.py:get_attachment]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/attachments.py:get_attachment]`: `async get_attachment(session_id: str, attachment_id: str, filename: str)`. Serve a previously uploaded chat attachment. Imported DeepTutor calls: `get_attachment_store`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.utils.http_headers`, `deeptutor.services.storage`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/files/attachments`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/attachments.py:get_attachment]` contains explicit failure outcomes: `HTTPException(status_code=501, detail='Attachment backend not servable')`; `HTTPException(status_code=404, detail='Attachment not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/attachments.py:get_attachment]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path=str(target), media_type=media_type, headers=headers)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
