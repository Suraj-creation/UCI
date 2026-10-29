# API: notebook

## Overview

Notebook API Router

Transport boundary: 14 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/notebook.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/notebooks/health` | `[deeptutor/api/routers/notebook.py:health_check]` | mount: `require_learning_surface` |
| GET | `/api/notebooks` | `[deeptutor/api/routers/notebook.py:list_notebooks]` | mount: `require_learning_surface` |
| GET | `/api/notebooks/statistics` | `[deeptutor/api/routers/notebook.py:get_statistics]` | mount: `require_learning_surface` |
| POST | `/api/notebooks` | `[deeptutor/api/routers/notebook.py:create_notebook]` | mount: `require_learning_surface` |
| GET | `/api/notebooks/{notebook_id}` | `[deeptutor/api/routers/notebook.py:get_notebook]` | mount: `require_learning_surface` |
| PUT | `/api/notebooks/{notebook_id}` | `[deeptutor/api/routers/notebook.py:update_notebook]` | mount: `require_learning_surface` |
| DELETE | `/api/notebooks/{notebook_id}` | `[deeptutor/api/routers/notebook.py:delete_notebook]` | mount: `require_learning_surface` |
| POST | `/api/notebooks/actions/add-record` | `[deeptutor/api/routers/notebook.py:add_record]` | mount: `require_learning_surface` |
| POST | `/api/notebooks/actions/add-record-with-summary` | `[deeptutor/api/routers/notebook.py:add_record_with_summary]` | mount: `require_learning_surface` |
| DELETE | `/api/notebooks/{notebook_id}/records/{record_id}` | `[deeptutor/api/routers/notebook.py:remove_record]` | mount: `require_learning_surface` |
| PUT | `/api/notebooks/{notebook_id}/records/{record_id}` | `[deeptutor/api/routers/notebook.py:update_record]` | mount: `require_learning_surface` |
| POST | `/api/notebooks/{notebook_id}/records/{record_id}/actions/copy` | `[deeptutor/api/routers/notebook.py:copy_record]` | mount: `require_learning_surface` |
| POST | `/api/notebooks/{notebook_id}/records/{record_id}/actions/move` | `[deeptutor/api/routers/notebook.py:move_record]` | mount: `require_learning_surface` |
| GET | `/api/notebooks/{notebook_id}/export` | `[deeptutor/api/routers/notebook.py:export_notebook]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/notebook.py:health_check]`: `async health_check()`. Health check
- `[deeptutor/api/routers/notebook.py:list_notebooks]`: `async list_notebooks()`. Get all notebook list Imported DeepTutor calls: `notebook_manager.list_notebooks`.
- `[deeptutor/api/routers/notebook.py:get_statistics]`: `async get_statistics()`. Get notebook statistics Imported DeepTutor calls: `notebook_manager.get_statistics`.
- `[deeptutor/api/routers/notebook.py:create_notebook]`: `async create_notebook(request: CreateNotebookRequest)`. Create new notebook Imported DeepTutor calls: `notebook_manager.create_notebook`.
- `[deeptutor/api/routers/notebook.py:get_notebook]`: `async get_notebook(notebook_id: str)`. Get notebook details Imported DeepTutor calls: `notebook_manager.get_notebook`.
- `[deeptutor/api/routers/notebook.py:update_notebook]`: `async update_notebook(notebook_id: str, request: UpdateNotebookRequest)`. Update notebook information Imported DeepTutor calls: `notebook_manager.update_notebook`.
- `[deeptutor/api/routers/notebook.py:delete_notebook]`: `async delete_notebook(notebook_id: str)`. Delete notebook Imported DeepTutor calls: `notebook_manager.delete_notebook`.
- `[deeptutor/api/routers/notebook.py:add_record]`: `async add_record(request: AddRecordRequest)`. Add record to notebook Imported DeepTutor calls: `notebook_manager.add_record`.
- `[deeptutor/api/routers/notebook.py:add_record_with_summary]`: `async add_record_with_summary(request: AddRecordRequest)`. Add record to notebook and stream generated summary.
- `[deeptutor/api/routers/notebook.py:remove_record]`: `async remove_record(notebook_id: str, record_id: str)`. Remove record from notebook Imported DeepTutor calls: `notebook_manager.remove_record`.
- `[deeptutor/api/routers/notebook.py:update_record]`: `async update_record(notebook_id: str, record_id: str, request: UpdateRecordRequest)`. Update an existing notebook record in place. Imported DeepTutor calls: `notebook_manager.update_record`.
- `[deeptutor/api/routers/notebook.py:copy_record]`: `async copy_record(notebook_id: str, record_id: str, request: MoveRecordRequest)`. Duplicate a record into another notebook under a fresh id. Imported DeepTutor calls: `notebook_manager.copy_record`.
- `[deeptutor/api/routers/notebook.py:move_record]`: `async move_record(notebook_id: str, record_id: str, request: MoveRecordRequest)`. Move a record from this notebook into another one. Imported DeepTutor calls: `notebook_manager.move_record`.
- `[deeptutor/api/routers/notebook.py:export_notebook]`: `async export_notebook(notebook_id: str)`. Render the whole notebook as a single Markdown document. Imported DeepTutor calls: `notebook_manager.export_markdown`.

### Local schema / class surface

- `[deeptutor/api/routers/notebook.py:CreateNotebookRequest]` extends `BaseModel`. Create notebook request Declared fields/default expressions: `name: str`; `description: str = ''`; `color: str = '#3B82F6'`; `icon: str = 'book'`.
- `[deeptutor/api/routers/notebook.py:UpdateNotebookRequest]` extends `BaseModel`. Update notebook request Declared fields/default expressions: `name: str \| None = None`; `description: str \| None = None`; `color: str \| None = None`; `icon: str \| None = None`.
- `[deeptutor/api/routers/notebook.py:AddRecordRequest]` extends `BaseModel`. Add record request Declared fields/default expressions: `notebook_ids: list[str]`; `record_type: Literal['solve', 'question', 'research', 'chat', 'co_writer', 'tutorbot', 'reading', 'video_learning']`; `title: str`; `summary: str = ''`; `user_query: str`; `output: str`; `metadata: dict = {}`; `kb_name: str \| None = None`.
- `[deeptutor/api/routers/notebook.py:RemoveRecordRequest]` extends `BaseModel`. Remove record request Declared fields/default expressions: `record_id: str`.
- `[deeptutor/api/routers/notebook.py:UpdateRecordRequest]` extends `BaseModel`. Update an existing notebook record. Declared fields/default expressions: `title: str \| None = None`; `summary: str \| None = None`; `user_query: str \| None = None`; `output: str \| None = None`; `metadata: dict \| None = None`; `kb_name: str \| None = None`.
- `[deeptutor/api/routers/notebook.py:MoveRecordRequest]` extends `BaseModel`. Move or copy a record into another notebook. Declared fields/default expressions: `target_notebook_id: str`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.agents.notebook`, `deeptutor.services.llm`, `deeptutor.services.notebook`, `deeptutor.services.notebook.service`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/notebook.py:list_notebooks]` contains explicit failure outcomes: `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:get_statistics]` contains explicit failure outcomes: `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:create_notebook]` contains explicit failure outcomes: `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:get_notebook]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Notebook not found')`; `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:update_notebook]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Notebook not found')`; `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:delete_notebook]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Notebook not found')`; `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:add_record]` contains explicit failure outcomes: `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:remove_record]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Record not found')`; `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:update_record]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='No fields to update')`; `HTTPException(status_code=404, detail='Record not found')`; `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:copy_record]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Record or target notebook not found')`; `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:move_record]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Record or target notebook not found')`; `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/notebook.py:export_notebook]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Notebook not found')`; `_unreadable(exc)`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/notebook.py:add_record_with_summary]` contains these I/O/task/response-producing calls on its execution branches: `StreamingResponse(_stream_add_record_with_summary(request), media_type='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
