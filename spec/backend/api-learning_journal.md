# API: learning_journal

## Overview

Read-only view of the workspace's conversational learning journal.

Transport boundary: 1 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/learning_journal.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/learning-journal` | `[deeptutor/api/routers/learning_journal.py:overview]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/learning_journal.py:overview]`: `overview()`. Imported DeepTutor calls: `get_learning_journal_store`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.services.learning_journal`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/learning-journal`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/learning_journal.py:overview]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='Learning journal could not be read. Its original file has been preserved.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
