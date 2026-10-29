# API: imports

## Overview

Import browser-normalized ChatGPT, Claude Code and Codex conversation history into scoped SQLite sessions.

Transport boundary: 2 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Intake and persistence behavior

`[deeptutor/api/routers/imports.py:ChatHistoryImportRequest._normalize_source]` strips/lowercases the source and accepts only chatgpt, claude_code or codex. `[deeptutor/api/routers/imports.py:import_chat_history]` rejects an empty request and more than1000 sessions, filters blank message content, skips resulting empty sessions and silently truncates each remaining session to10000 messages. It explicitly uses the SQLite store rather than generic backend selection; deterministic imported IDs support deduplication. A per-session import exception records an error/skipped result and continues the batch. Optional agent attribution and source metadata are persisted in session preferences. The GET handler also explicitly reads SQLite imported sessions.

## Key files

- `deeptutor/api/routers/imports.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| POST | `/api/imports/chat-history` | `[deeptutor/api/routers/imports.py:import_chat_history]` | mount: `require_learning_surface` |
| GET | `/api/imports/chat-history` | `[deeptutor/api/routers/imports.py:list_imported_chat_history]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/imports.py:import_chat_history]`: `async import_chat_history(payload: ChatHistoryImportRequest) -> dict[str, Any]`. Imported DeepTutor calls: `get_sqlite_session_store`, `make_imported_session_id`.
- `[deeptutor/api/routers/imports.py:list_imported_chat_history]`: `async list_imported_chat_history(limit: int=Query(default=50, ge=1, le=200), offset: int=Query(default=0, ge=0)) -> dict[str, Any]`. Imported DeepTutor calls: `get_sqlite_session_store`.

### Local schema / class surface

- `[deeptutor/api/routers/imports.py:ImportedMessage]` extends `BaseModel`. Declared fields/default expressions: `role: str = Field(..., pattern='^(user\|assistant)$')`; `content: str = ''`; `created_at: float \| None = None`; `metadata: dict[str, Any] = Field(default_factory=dict)`.
- `[deeptutor/api/routers/imports.py:ImportedSession]` extends `BaseModel`. Declared fields/default expressions: `external_id: str = Field(..., min_length=1, max_length=256)`; `title: str = ''`; `source_cwd: str = ''`; `created_at: float`; `updated_at: float`; `messages: list[ImportedMessage] = Field(default_factory=list)`.
- `[deeptutor/api/routers/imports.py:ChatHistoryImportRequest]` extends `BaseModel`. Declared fields/default expressions: `source: str = Field(..., min_length=1)`; `agent_id: str = Field(default='', max_length=256)`; `agent_name: str = Field(default='', max_length=256)`; `sessions: list[ImportedSession] = Field(default_factory=list)`. Methods: `_normalize_source(cls, value: str) -> str`.

### Schema validation and normalization

These rules come from class-validator bodies as well as Field declarations. Conditions below identify surrounding source control contexts; they do not claim that a condition alone is a complete acceptance predicate.

- `[deeptutor/api/routers/imports.py:ChatHistoryImportRequest._normalize_source]`:
  - Normalization/state: `normalized = (value or '').strip().lower()`.
  - Rejects via `ValueError(f'Unsupported import source: {value!r}')` in `if normalized not in _ALLOWED_SOURCES`.
  - Returns `normalized`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.services.session`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/imports`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/imports.py:import_chat_history]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='No sessions to import')`; `HTTPException(status_code=413, detail=f'Too many sessions in one request (max {_MAX_SESSIONS_PER_REQUEST})')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
