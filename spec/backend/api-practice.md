# API: practice

## Overview

Practice workflow. Every operation resolves the current user's scoped store.

Transport boundary: 9 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/practice.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/question-notebook/practice/summary` | `[deeptutor/api/routers/practice.py:summary]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/queue` | `[deeptutor/api/routers/practice.py:queue]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/analytics` | `[deeptutor/api/routers/practice.py:practice_analytics]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/questions/{entry_id}` | `[deeptutor/api/routers/practice.py:practice_question]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/practice/questions/{entry_id}/check` | `[deeptutor/api/routers/practice.py:check]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/practice/questions/{entry_id}/review` | `[deeptutor/api/routers/practice.py:review]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/practice/import/template` | `[deeptutor/api/routers/practice.py:import_template]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/practice/import/preview` | `[deeptutor/api/routers/practice.py:import_preview]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/practice/import/commit` | `[deeptutor/api/routers/practice.py:import_commit]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/practice.py:summary]`: `async summary(timezone: str='UTC', course_id: str='', all_workspaces: bool=False)`. Imported DeepTutor calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:queue]`: `async queue(timezone: str='UTC', course_id: str='', category_id: int \| None=None, limit: int=Query(default=20, ge=1, le=100), all_workspaces: bool=False)`. Imported DeepTutor calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:practice_analytics]`: `async practice_analytics(timezone: str='UTC', days: int=30, course_id: str='', all_workspaces: bool=False)`. Imported DeepTutor calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:practice_question]`: `async practice_question(entry_id: int)`. Imported DeepTutor calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:check]`: `async check(entry_id: int, payload: AnswerRequest)`. Imported DeepTutor calls: `check_answer`.
- `[deeptutor/api/routers/practice.py:review]`: `async review(entry_id: int, payload: ReviewRequest)`. Imported DeepTutor calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:import_template]`: `async import_template(format: Literal['csv', 'xlsx']='csv')`.
- `[deeptutor/api/routers/practice.py:import_preview]`: `async import_preview(file: UploadFile=File(...), target: Literal['bank', 'mistakes']=Form('bank'), course_id: str=Form('', max_length=200))`. Imported DeepTutor calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:import_commit]`: `async import_commit(payload: CommitRequest)`. Imported DeepTutor calls: `PracticeStore`, `get_sqlite_session_store`.

### Local schema / class surface

- `[deeptutor/api/routers/practice.py:PracticeSummary]` extends `BaseModel`. Declared fields/default expressions: `total: int`; `mistakes: int`; `due: int`; `overdue: int`; `reviewed_today: int`; `next_due_at: float \| None`; `day_end: float`; `timezone: str`; `unavailable_workspaces: list[str] = Field(default_factory=list)`.
- `[deeptutor/api/routers/practice.py:PracticeQuestion]` extends `BaseModel`. Declared fields/default expressions: `entry: NotebookEntryItem`; `state: dict`; `content_workspace_id: str = ''`; `content_workspace_name: str = ''`.
- `[deeptutor/api/routers/practice.py:PracticeCounts]` extends `BaseModel`. Declared fields/default expressions: `questions: int`; `mistakes: int`; `reviews: int`.
- `[deeptutor/api/routers/practice.py:PracticeDailyCounts]` extends `PracticeCounts`. Declared fields/default expressions: `date: str`.
- `[deeptutor/api/routers/practice.py:PracticeSourceCounts]` extends `PracticeCounts`. Declared fields/default expressions: `source: str`.
- `[deeptutor/api/routers/practice.py:PracticeAnalytics]` extends `BaseModel`. Declared fields/default expressions: `timezone: str`; `days: int`; `start_date: str`; `end_date: str`; `updated_at: float`; `daily: list[PracticeDailyCounts]`; `sources: list[PracticeSourceCounts]`; `totals: PracticeCounts`.
- `[deeptutor/api/routers/practice.py:AnswerRequest]` extends `BaseModel`. Declared fields/default expressions: `answer: str = Field(default='', max_length=20000)`.
- `[deeptutor/api/routers/practice.py:ReviewRequest]` extends `AnswerRequest`. Declared fields/default expressions: `self_report: bool = False`; `request_id: str = Field(min_length=16, max_length=100, pattern='^[a-zA-Z0-9_-]+$')`; `version: int = Field(ge=0)`; `rating: Rating`.
- `[deeptutor/api/routers/practice.py:CommitRequest]` extends `BaseModel`. Declared fields/default expressions: `token: str = Field(min_length=32, max_length=32, pattern='^[a-f0-9]+$')`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.services.practice.answers`, `deeptutor.services.practice.importing`, `deeptutor.services.practice.scheduler`, `deeptutor.services.practice.storage`, `deeptutor.services.session`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.navigation`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/question-notebook/practice`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/practice.py:_validate_timezone]` contains explicit failure outcomes: `HTTPException(422, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/practice.py:_entry]` contains explicit failure outcomes: `HTTPException(404, 'Question not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/practice.py:summary]` contains explicit failure outcomes: `HTTPException(422, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/practice.py:queue]` contains explicit failure outcomes: `HTTPException(422, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/practice.py:practice_analytics]` contains explicit failure outcomes: `HTTPException(422, 'Days must be 7, 30, or 90')`; `HTTPException(422, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/practice.py:review]` contains explicit failure outcomes: `HTTPException(404, str(exc))`; `HTTPException(409, str(exc))`; `HTTPException(422, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/practice.py:import_preview]` contains explicit failure outcomes: `HTTPException(422, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/practice.py:import_commit]` contains explicit failure outcomes: `HTTPException(404, str(exc))`; `HTTPException(422, str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/practice.py:_entry]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(PracticeStore(store.db_path).is_visible, entry_id)`.
- `[deeptutor/api/routers/practice.py:summary]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(PracticeStore(store.db_path).overview, timezone, sessions)`.
- `[deeptutor/api/routers/practice.py:queue]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(practice.queue, timezone, sessions, category_id, limit)`; `asyncio.to_thread(practice.state, entry_id)`.
- `[deeptutor/api/routers/practice.py:practice_analytics]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(PracticeStore(store.db_path).analytics, timezone, days, sessions)`.
- `[deeptutor/api/routers/practice.py:practice_question]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(PracticeStore(get_sqlite_session_store().db_path).state, entry_id)`.
- `[deeptutor/api/routers/practice.py:review]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(PracticeStore(get_sqlite_session_store().db_path).review, entry_id, payload.request_id, payload.version, payload.rating, payload.answer, self_report=payload.self_report)`.
- `[deeptutor/api/routers/practice.py:import_preview]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(preview, data, file.filename or '')`; `asyncio.to_thread(PracticeStore(get_sqlite_session_store().db_path).stage_import, file.filename or '', target, parsed['questions'], course_id)`.
- `[deeptutor/api/routers/practice.py:import_commit]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(PracticeStore(get_sqlite_session_store().db_path).commit_import, payload.token)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
