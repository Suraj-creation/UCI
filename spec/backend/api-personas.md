# API: personas

## Overview

Personas API Router

Transport boundary: 5 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/personas.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/personas` | `[deeptutor/api/routers/personas.py:list_personas]` | mount: `require_learning_surface`; local policy/scope calls: `_admin_persona_service`, `get_admin_path_service` |
| GET | `/api/personas/{name}` | `[deeptutor/api/routers/personas.py:get_persona]` | mount: `require_learning_surface`; local policy/scope calls: `_admin_persona_service`, `get_admin_path_service` |
| POST | `/api/personas` | `[deeptutor/api/routers/personas.py:create_persona]` | mount: `require_learning_surface` |
| PUT | `/api/personas/{name}` | `[deeptutor/api/routers/personas.py:update_persona]` | mount: `require_learning_surface` |
| DELETE | `/api/personas/{name}` | `[deeptutor/api/routers/personas.py:delete_persona]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/personas.py:list_personas]`: `async list_personas() -> dict[str, list[dict[str, object]]]`. Imported DeepTutor calls: `get_persona_service`.
- `[deeptutor/api/routers/personas.py:get_persona]`: `async get_persona(name: str) -> dict[str, object]`. Imported DeepTutor calls: `get_persona_service`, `t`.
- `[deeptutor/api/routers/personas.py:create_persona]`: `async create_persona(payload: CreatePersonaRequest) -> dict[str, object]`. Imported DeepTutor calls: `get_persona_service`, `t`.
- `[deeptutor/api/routers/personas.py:update_persona]`: `async update_persona(name: str, payload: UpdatePersonaRequest) -> dict[str, object]`. Imported DeepTutor calls: `get_persona_service`, `t`.
- `[deeptutor/api/routers/personas.py:delete_persona]`: `async delete_persona(name: str) -> dict[str, str]`. Imported DeepTutor calls: `get_persona_service`, `t`.

### Local schema / class surface

- `[deeptutor/api/routers/personas.py:CreatePersonaRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str = Field(..., min_length=1, max_length=64)`; `description: str = ''`; `content: str = ''`.
- `[deeptutor/api/routers/personas.py:UpdatePersonaRequest]` extends `BaseModel`. Declared fields/default expressions: `description: str \| None = None`; `content: str \| None = None`; `rename_to: str \| None = None`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.multi_user.paths`, `deeptutor.services.i18n`, `deeptutor.services.persona`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/personas.py:get_persona]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=t('api.persona_not_found', name=name))`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/personas.py:create_persona]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=t('api.persona_already_exists', name=payload.name))`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/personas.py:update_persona]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=t('api.persona_not_found', name=name))`; `HTTPException(status_code=409, detail=str(exc))`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/personas.py:delete_persona]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=t('api.persona_not_found', name=name))`; `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
