# API: dashboard

## Overview

Dashboard API — what the home screen shows before a conversation starts.

Transport boundary: 7 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/dashboard.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/dashboard/recent` | `[deeptutor/api/routers/dashboard.py:get_recent_activities]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/suggestions` | `[deeptutor/api/routers/dashboard.py:get_starter_suggestions]` | mount: `require_learning_surface` |
| POST | `/api/dashboard/suggestions/refresh` | `[deeptutor/api/routers/dashboard.py:refresh_starter_suggestions]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/learning-index` | `[deeptutor/api/routers/dashboard.py:get_learning_index]` | mount: `require_learning_surface`; local policy/scope calls: `learning_surface_allowed` |
| GET | `/api/dashboard/source-library/{kind}` | `[deeptutor/api/routers/dashboard.py:get_source_library]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/learning-library/{kind}` | `[deeptutor/api/routers/dashboard.py:get_learning_library]` | mount: `require_learning_surface` |
| GET | `/api/dashboard/{entry_id}` | `[deeptutor/api/routers/dashboard.py:get_activity_entry]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/dashboard.py:get_recent_activities]`: `async get_recent_activities(limit: int=50, type: str \| None=None)`. Imported DeepTutor calls: `get_session_store`.
- `[deeptutor/api/routers/dashboard.py:get_starter_suggestions]`: `async get_starter_suggestions()`. The three starting points for the home composer.
- `[deeptutor/api/routers/dashboard.py:refresh_starter_suggestions]`: `async refresh_starter_suggestions()`. Generate a new set now. Backs the reroll control.
- `[deeptutor/api/routers/dashboard.py:get_learning_index]`: `async get_learning_index()`. Read-only, account-wide entry points. Feature libraries remain scoped. Imported DeepTutor calls: `get_session_store`.
- `[deeptutor/api/routers/dashboard.py:get_source_library]`: `async get_source_library(kind: str)`. Read account-owned source indexes; preserve the workspace on every row. Imported DeepTutor calls: `get_session_store`.
- `[deeptutor/api/routers/dashboard.py:get_learning_library]`: `async get_learning_library(kind: str)`. Account-wide discovery. Items retain their source for scoped follow-up requests. Imported DeepTutor calls: `get_session_store`.
- `[deeptutor/api/routers/dashboard.py:get_activity_entry]`: `async get_activity_entry(entry_id: str)`. Imported DeepTutor calls: `get_session_store`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.book`, `deeptutor.api.routers.co_writer`, `deeptutor.api.routers.mastery_path`, `deeptutor.api.routers.reading`, `deeptutor.multi_user.learning_access`, `deeptutor.services.notebook`, `deeptutor.services.session`, `deeptutor.services.session.organization`, `deeptutor.services.suggestions`, `deeptutor.services.workspace.knowledge`, `deeptutor.services.workspace.navigation`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/dashboard`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/dashboard.py:get_source_library]` contains explicit failure outcomes: `HTTPException(404, 'Unknown source library')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/dashboard.py:get_learning_library]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Unknown learning library')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/dashboard.py:get_activity_entry]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Entry not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
