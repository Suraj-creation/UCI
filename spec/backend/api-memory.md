# API: memory

## Overview

Memory v3 API — workbench backend.

Transport boundary: 27 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/memory.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/memory/overview` | `[deeptutor/api/routers/memory.py:get_overview]` | mount: `require_learning_surface` |
| GET | `/api/memory/resolve_entry/{entry_id}` | `[deeptutor/api/routers/memory.py:resolve_entry]` | mount: `require_learning_surface` |
| GET | `/api/memory/backup` | `[deeptutor/api/routers/memory.py:list_backups]` | mount: `require_learning_surface` |
| GET | `/api/memory/doc/{layer}/{key}` | `[deeptutor/api/routers/memory.py:get_doc]` | mount: `require_learning_surface` |
| PUT | `/api/memory/doc/{layer}/{key}` | `[deeptutor/api/routers/memory.py:put_doc]` | mount: `require_learning_surface` |
| DELETE | `/api/memory/doc/{layer}/{key}/entry/{entry_id}` | `[deeptutor/api/routers/memory.py:delete_entry]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/reset` | `[deeptutor/api/routers/memory.py:reset_doc]` | mount: `require_learning_surface` |
| POST | `/api/memory/runs/start` | `[deeptutor/api/routers/memory.py:start_run]` | mount: `require_learning_surface` |
| GET | `/api/memory/runs/{run_id}` | `[deeptutor/api/routers/memory.py:get_run]` | mount: `require_learning_surface` |
| POST | `/api/memory/runs/{run_id}/cancel` | `[deeptutor/api/routers/memory.py:cancel_run]` | mount: `require_learning_surface` |
| POST | `/api/memory/runs/{run_id}/undo` | `[deeptutor/api/routers/memory.py:undo_run_edit]` | mount: `require_learning_surface` |
| GET | `/api/memory/runs` | `[deeptutor/api/routers/memory.py:list_runs]` | mount: `require_learning_surface` |
| GET | `/api/memory/runs/{run_id}/events` | `[deeptutor/api/routers/memory.py:stream_run_events]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/update` | `[deeptutor/api/routers/memory.py:update_doc]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/audit` | `[deeptutor/api/routers/memory.py:audit_doc]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/dedup` | `[deeptutor/api/routers/memory.py:dedup_doc]` | mount: `require_learning_surface` |
| GET | `/api/memory/doc/{layer}/{key}/lines` | `[deeptutor/api/routers/memory.py:get_doc_lines]` | mount: `require_learning_surface` |
| GET | `/api/memory/settings` | `[deeptutor/api/routers/memory.py:get_memory_settings_endpoint]` | mount: `require_learning_surface` |
| PUT | `/api/memory/settings` | `[deeptutor/api/routers/memory.py:put_memory_settings]` | mount: `require_learning_surface` |
| POST | `/api/memory/doc/{layer}/{key}/apply` | `[deeptutor/api/routers/memory.py:apply_doc_ops]` | mount: `require_learning_surface` |
| GET | `/api/memory/trace/{surface}` | `[deeptutor/api/routers/memory.py:get_trace]` | mount: `require_learning_surface` |
| DELETE | `/api/memory/trace/{surface}` | `[deeptutor/api/routers/memory.py:clear_trace]` | mount: `require_learning_surface` |
| DELETE | `/api/memory/trace/{surface}/day/{day}` | `[deeptutor/api/routers/memory.py:clear_trace_day]` | mount: `require_learning_surface` |
| GET | `/api/memory/snapshot/{surface}` | `[deeptutor/api/routers/memory.py:get_snapshot]` | mount: `require_learning_surface` |
| POST | `/api/memory/snapshot/{surface}/refresh` | `[deeptutor/api/routers/memory.py:refresh_snapshot]` | mount: `require_learning_surface` |
| GET | `/api/memory/snapshot/{surface}/changes` | `[deeptutor/api/routers/memory.py:get_changes]` | mount: `require_learning_surface` |
| DELETE | `/api/memory/snapshot/{surface}/changes` | `[deeptutor/api/routers/memory.py:clear_snapshot_changes]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/memory.py:get_overview]`: `async get_overview()`. Imported DeepTutor calls: `get_memory_store`, `paths.backup_root`.
- `[deeptutor/api/routers/memory.py:resolve_entry]`: `async resolve_entry(entry_id: str)`. Find which L2 doc owns this entry id. Imported DeepTutor calls: `paths.l2_file`.
- `[deeptutor/api/routers/memory.py:list_backups]`: `async list_backups()`. Imported DeepTutor calls: `paths.backup_root`.
- `[deeptutor/api/routers/memory.py:get_doc]`: `async get_doc(layer: str, key: str)`. Imported DeepTutor calls: `get_memory_store`.
- `[deeptutor/api/routers/memory.py:put_doc]`: `async put_doc(layer: str, key: str, payload: DocWriteRequest)`. Imported DeepTutor calls: `get_memory_store`.
- `[deeptutor/api/routers/memory.py:delete_entry]`: `async delete_entry(layer: str, key: str, entry_id: str)`. Imported DeepTutor calls: `get_memory_store`.
- `[deeptutor/api/routers/memory.py:reset_doc]`: `async reset_doc(layer: str, key: str)`. Wipe the doc + its meta sidecar so the next update starts fresh. Imported DeepTutor calls: `paths.l2_file`, `paths.l3_file`.
- `[deeptutor/api/routers/memory.py:start_run]`: `async start_run(req: RunStartRequest)`. Start one consolidator mode and return a run handle.
- `[deeptutor/api/routers/memory.py:get_run]`: `async get_run(run_id: str)`.
- `[deeptutor/api/routers/memory.py:cancel_run]`: `async cancel_run(run_id: str)`.
- `[deeptutor/api/routers/memory.py:undo_run_edit]`: `async undo_run_edit(run_id: str)`.
- `[deeptutor/api/routers/memory.py:list_runs]`: `async list_runs(layer: str \| None=None, key: str \| None=None)`.
- `[deeptutor/api/routers/memory.py:stream_run_events]`: `async stream_run_events(run_id: str, since: int=0)`. SSE-replay events from the next sequence cursor until the run ends.
- `[deeptutor/api/routers/memory.py:update_doc]`: `async update_doc(layer: str, key: str, payload: UpdateRequest \| None=None)`.
- `[deeptutor/api/routers/memory.py:audit_doc]`: `async audit_doc(layer: str, key: str, payload: AuditRequest \| None=None)`.
- `[deeptutor/api/routers/memory.py:dedup_doc]`: `async dedup_doc(layer: str, key: str, payload: DedupRequest \| None=None)`.
- `[deeptutor/api/routers/memory.py:get_doc_lines]`: `async get_doc_lines(layer: str, key: str)`. Return the line-numbered, footnote-stripped view of a doc. Imported DeepTutor calls: `paths.l2_file`, `paths.l3_file`.
- `[deeptutor/api/routers/memory.py:get_memory_settings_endpoint]`: `async get_memory_settings_endpoint()`. Return the current ``memory:`` subtree (defaults merged in).
- `[deeptutor/api/routers/memory.py:put_memory_settings]`: `async put_memory_settings(payload: dict)`. Merge the payload into the ``memory:`` subtree and persist.
- `[deeptutor/api/routers/memory.py:apply_doc_ops]`: `async apply_doc_ops(layer: str, key: str, payload: ApplyOpsRequest)`. Commit a list of previously-previewed ops to a doc atomically. Imported DeepTutor calls: `get_memory_store`.
- `[deeptutor/api/routers/memory.py:get_trace]`: `async get_trace(surface: str, limit: int=200, offset: int=0)`.
- `[deeptutor/api/routers/memory.py:clear_trace]`: `async clear_trace(surface: str)`. Imported DeepTutor calls: `paths.trace_dir`, `paths.trace_dir(surf).glob`.
- `[deeptutor/api/routers/memory.py:clear_trace_day]`: `async clear_trace_day(surface: str, day: str)`. Imported DeepTutor calls: `paths.trace_file`.
- `[deeptutor/api/routers/memory.py:get_snapshot]`: `async get_snapshot(surface: str)`. Return the current entity list for ``surface`` from workspace.
- `[deeptutor/api/routers/memory.py:refresh_snapshot]`: `async refresh_snapshot(surface: str)`. Reconcile persisted state with current workspace; record diffs.
- `[deeptutor/api/routers/memory.py:get_changes]`: `async get_changes(surface: str, limit: int=200, offset: int=0)`.
- `[deeptutor/api/routers/memory.py:clear_snapshot_changes]`: `async clear_snapshot_changes(surface: str)`.

### Local schema / class surface

- `[deeptutor/api/routers/memory.py:DocWriteRequest]` extends `BaseModel`. Declared fields/default expressions: `content: str`.
- `[deeptutor/api/routers/memory.py:LLMSelectionPayload]` extends `BaseModel`. Declared fields/default expressions: `profile_id: str`; `model_id: str`.
- `[deeptutor/api/routers/memory.py:RunStartRequest]` extends `BaseModel`. Declared fields/default expressions: `layer: str`; `key: str`; `mode: Literal['update', 'audit', 'dedup', 'merge']`; `language: str = 'en'`; `budget: int \| None = None`; `iterations: int \| None = None`; `llm_selection: LLMSelectionPayload \| None = None`.
- `[deeptutor/api/routers/memory.py:UpdateRequest]` extends `BaseModel`. Declared fields/default expressions: `language: str = 'en'`; `budget: int \| None = None`; `llm_selection: LLMSelectionPayload \| None = None`.
- `[deeptutor/api/routers/memory.py:AuditRequest]` extends `BaseModel`. Declared fields/default expressions: `language: str = 'en'`; `budget: int \| None = None`; `llm_selection: LLMSelectionPayload \| None = None`.
- `[deeptutor/api/routers/memory.py:DedupRequest]` extends `BaseModel`. Declared fields/default expressions: `language: str = 'en'`; `iterations: int \| None = None`; `llm_selection: LLMSelectionPayload \| None = None`.
- `[deeptutor/api/routers/memory.py:ApplyOpsRequest]` extends `BaseModel`. Declared fields/default expressions: `ops: list[dict]`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.services.memory`, `deeptutor.services.memory.consolidator`, `deeptutor.services.memory.consolidator.line_doc`, `deeptutor.services.memory.consolidator.runs`, `deeptutor.services.memory.document`, `deeptutor.services.memory.settings`, `deeptutor.services.memory.trace`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/memory`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/memory.py:_validate_doc_key]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'unknown surface {key!r}')`; `HTTPException(status_code=404, detail=f'unknown L3 slot {key!r}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:_validate_layer]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='layer must be L2 or L3')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:_validate_surface]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'unknown surface {surface!r}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:resolve_entry]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='entry not found in any L2 doc')`; `HTTPException(status_code=400, detail='not a valid entry id')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:delete_entry]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='entry not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:reset_doc]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='cancel the active run before resetting this doc')`; `HTTPException(status_code=500, detail=f'reset failed: {exc}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:_runner_for]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'unknown mode {req.mode!r}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:start_run]` contains explicit failure outcomes: `HTTPException(status_code=405, detail='preferences is written by the write_memory tool, not consolidated')`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:get_run]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='unknown run_id')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:cancel_run]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='not active')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:undo_run_edit]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='nothing to undo')`; `HTTPException(status_code=404, detail='unknown run_id')`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:stream_run_events]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='unknown run_id')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:apply_doc_ops]` contains explicit failure outcomes: `HTTPException(status_code=405, detail='preferences is written by the write_memory tool, not consolidated')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/memory.py:clear_trace_day]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='no trace for that day')`; `HTTPException(status_code=400, detail='day must be YYYY-MM-DD')`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/memory.py:reset_doc]` contains these I/O/task/response-producing calls on its execution branches: `doc_path.unlink()`; `meta_path.unlink()`.
- `[deeptutor/api/routers/memory.py:stream_run_events]` contains these I/O/task/response-producing calls on its execution branches: `StreamingResponse(producer(), media_type='text/event-stream')`.
- `[deeptutor/api/routers/memory.py:_legacy_run_stream]` contains these I/O/task/response-producing calls on its execution branches: `StreamingResponse(producer(), media_type='text/event-stream')`.
- `[deeptutor/api/routers/memory.py:clear_trace]` contains these I/O/task/response-producing calls on its execution branches: `path.unlink()`.
- `[deeptutor/api/routers/memory.py:clear_trace_day]` contains these I/O/task/response-producing calls on its execution branches: `path.unlink()`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
