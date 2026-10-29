# API: system

## Overview

System Status API Router

Transport boundary: 11 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/system.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/system/runtime` | `[deeptutor/api/routers/system.py:get_runtime_status]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/system/update` | `[deeptutor/api/routers/system.py:get_update_status]` | mount: `require_learning_surface` |
| POST | `/api/system/update/check` | `[deeptutor/api/routers/system.py:check_for_update]` | mount: `require_learning_surface`; handler: `require_admin` |
| PUT | `/api/system/update/settings` | `[deeptutor/api/routers/system.py:update_check_settings]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/system/update/job` | `[deeptutor/api/routers/system.py:get_update_job]` | mount: `require_learning_surface` |
| POST | `/api/system/update` | `[deeptutor/api/routers/system.py:request_managed_update]` | mount: `require_learning_surface`; handler: `require_admin` |
| GET | `/api/system/status` | `[deeptutor/api/routers/system.py:get_system_status]` | mount: `require_learning_surface` |
| GET | `/api/system/memory` | `[deeptutor/api/routers/system.py:get_memory_usage]` | mount: `require_learning_surface` |
| POST | `/api/system/test/llm` | `[deeptutor/api/routers/system.py:test_llm_connection]` | mount: `require_learning_surface` |
| POST | `/api/system/test/embeddings` | `[deeptutor/api/routers/system.py:test_embeddings_connection]` | mount: `require_learning_surface` |
| POST | `/api/system/test/search` | `[deeptutor/api/routers/system.py:test_search_connection]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/system.py:get_runtime_status]`: `async get_runtime_status(request: Request) -> RuntimeStatus`. Return credential-free coordination and worker diagnostics. Imported DeepTutor calls: `RuntimeStatus.model_validate`.
- `[deeptutor/api/routers/system.py:get_update_status]`: `async get_update_status() -> dict[str, Any]`. Return About-page version state, checking at most once per 24 hours.
- `[deeptutor/api/routers/system.py:check_for_update]`: `async check_for_update() -> dict[str, Any]`. Perform an explicit administrator-requested release check.
- `[deeptutor/api/routers/system.py:update_check_settings]`: `async update_check_settings(payload: UpdateSettingsRequest) -> dict[str, Any]`. Imported DeepTutor calls: `get_runtime_settings_service`.
- `[deeptutor/api/routers/system.py:get_update_job]`: `async get_update_job() -> dict[str, Any] \| None`.
- `[deeptutor/api/routers/system.py:request_managed_update]`: `async request_managed_update(_request: ManagedUpdateRequest) -> dict[str, Any]`. Reserve one safe update for the supervising launcher to apply. Imported DeepTutor calls: `get_runtime_settings_service`, `get_version_check_service`, `launcher_available`, `running_under_systemd_service`.
- `[deeptutor/api/routers/system.py:get_system_status]`: `async get_system_status()`. Get overall system status including backend and model configurations Imported DeepTutor calls: `get_current_user`, `resolve_search_runtime_config`, `supported_search_providers_hint`.
- `[deeptutor/api/routers/system.py:get_memory_usage]`: `async get_memory_usage()`. Resident memory of the running DeepTutor process tree. Imported DeepTutor calls: `get_current_user`.
- `[deeptutor/api/routers/system.py:test_llm_connection]`: `async test_llm_connection()`. Test LLM model connection by sending a simple completion request
- `[deeptutor/api/routers/system.py:test_embeddings_connection]`: `async test_embeddings_connection()`. Test Embeddings model connection by sending a simple embedding request
- `[deeptutor/api/routers/system.py:test_search_connection]`: `async test_search_connection()`. Imported DeepTutor calls: `resolve_search_runtime_config`, `supported_search_providers_hint`.

### Local schema / class surface

- `[deeptutor/api/routers/system.py:TestResponse]` extends `BaseModel`. Declared fields/default expressions: `success: bool`; `message: str`; `model: str \| None = None`; `response_time_ms: float \| None = None`; `error: str \| None = None`.
- `[deeptutor/api/routers/system.py:UpdateSettingsRequest]` extends `BaseModel`. Declared fields/default expressions: `enabled: bool`.
- `[deeptutor/api/routers/system.py:ManagedUpdateRequest]` extends `BaseModel`. Declared fields/default expressions: `confirmation: Literal['update-and-restart']`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.contracts.turn_protocol`, `deeptutor.api.routers.auth`, `deeptutor.app.container`, `deeptutor.multi_user.context`, `deeptutor.runtime`, `deeptutor.services.app_update`, `deeptutor.services.config`, `deeptutor.services.embedding.client`, `deeptutor.services.embedding.config`, `deeptutor.services.llm`, `deeptutor.services.llm.config`, `deeptutor.services.search`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/system`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/system.py:_checked_update_payload]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/system.py:request_managed_update]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='Version checks are disabled')`; `HTTPException(status_code=409, detail=SYSTEMD_UPDATE_REASON)`; `HTTPException(status_code=409, detail='Web updates require DeepTutor to be running under `deeptutor start`.')`; `HTTPException(status_code=409, detail=installation.reason or 'This installation cannot update itself safely.')`; `HTTPException(status_code=409, detail='No newer DeepTutor release is available')`; `HTTPException(status_code=409, detail='The installation changed during the update check')`; `HTTPException(status_code=409, detail='Finish the active conversation before updating DeepTutor.')`; `HTTPException(status_code=503, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/system.py:test_search_connection]` contains explicit failure outcomes: `ValueError('Search provider returned no content')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/system.py:get_memory_usage]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(memory_probe.capture)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
