# API: outputs

## Overview

Request-scoped delivery of generated output artifacts.

Transport boundary: 2 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### File delivery scope

`[deeptutor/api/routers/outputs.py:_request_path_service]` requires installed current-user context and fails404 rather than falling back to administrator output. Output resolution uses the path service's allowlisted public-output resolver. If own output resolution fails, `[deeptutor/api/routers/outputs.py:_resolve_partner_output]` searches only visible Partner scopes, only outside an explicitly selected content workspace, and serves a unique match; ambiguity fails closed. GET and HEAD share the same handler/auth policy.

## Key files

- `deeptutor/api/routers/outputs.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/files/outputs/{output_path:path}` | `[deeptutor/api/routers/outputs.py:read_output]` | handler: `require_auth`; local policy/scope calls: `visible_partners` |
| HEAD | `/files/outputs/{output_path:path}` | `[deeptutor/api/routers/outputs.py:read_output]` | handler: `require_auth`; local policy/scope calls: `visible_partners` |

### Handler contracts

- `[deeptutor/api/routers/outputs.py:read_output]`: `async read_output(output_path: str, _auth: TokenPayload \| None=Depends(require_auth)) -> FileResponse`. Serve one allowlisted artifact from the authenticated user's reach.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.multi_user.context`, `deeptutor.multi_user.partner_access`, `deeptutor.multi_user.paths`, `deeptutor.services.auth`, `deeptutor.services.partners.scope`, `deeptutor.services.path_service`, `deeptutor.services.workspace.context`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/files/outputs`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/outputs.py:_request_path_service]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Output not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/outputs.py:_resolve_output]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Output not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/outputs.py:read_output]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path)`.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
