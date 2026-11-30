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

- `[deeptutor/api/routers/practice.py:summary]`: `async summary(timezone: str='UTC', course_id: str='', all_workspaces: bool=False)`. Imported AVEN calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:queue]`: `async queue(timezone: str='UTC', course_id: str='', category_id: int \| None=None, limit: int=Query(default=20, ge=1, le=100), all_workspaces: bool=False)`. Imported AVEN calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:practice_analytics]`: `async practice_analytics(timezone: str='UTC', days: int=30, course_id: str='', all_workspaces: bool=False)`. Imported AVEN calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:practice_question]`: `async practice_question(entry_id: int)`. Imported AVEN calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:check]`: `async check(entry_id: int, payload: AnswerRequest)`. Imported AVEN calls: `check_answer`.
- `[deeptutor/api/routers/practice.py:review]`: `async review(entry_id: int, payload: ReviewRequest)`. Imported AVEN calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:import_template]`: `async import_template(format: Literal['csv', 'xlsx']='csv')`.
- `[deeptutor/api/routers/practice.py:import_preview]`: `async import_preview(file: UploadFile=File(...), target: Literal['bank', 'mistakes']=Form('bank'), course_id: str=Form('', max_length=200))`. Imported AVEN calls: `PracticeStore`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/practice.py:import_commit]`: `async import_commit(payload: CommitRequest)`. Imported AVEN calls: `PracticeStore`, `get_sqlite_session_store`.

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

- Direct AVEN imports: `deeptutor.services.practice.answers`, `deeptutor.services.practice.importing`, `deeptutor.services.practice.scheduler`, `deeptutor.services.practice.storage`, `deeptutor.services.session`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.navigation`.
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

## S1 provenance and read helpers (2026-11-26)

S1 "Verified later check" records a delayed re-attempt of a Practice item **through** Practice: Practice owns the native event, the schedule and the grading of objective items ([plan](../egm/personal-learning-agent/FIRST_SLICE.md) 5.4, 6.5; [build record](../egm/personal-learning-agent/implementation/S1_IMPLEMENTATION_NOTES.md) B1). No Practice route is added or changed, and the HTTP review route keeps its request model: a client cannot set `origin` (an extra `origin` field is ignored, the stored event has none). The only writer that passes it is the study-review owner's `PracticeCheckPort` in the same process (`deeptutor/app/study_review_checks.py`).

- **`origin` on an event.** `PracticeStore.review(..., origin: dict | None = None)` (`deeptutor/services/practice/storage.py:458-468`) stores `origin` under `outcome["origin"]` only when it is not `None` (`:553`); an event without a check has no `origin` key. The check's origin record is written once at tx1 and carries `schema = "aven.guided_check.v1"`, `kind = "guided_check"`, `review_id`, `revision`, `delay_s`, `preceded_by_native`, `aid = "none_offered"`, `exposure = "reviewed_reference"` and `reference_access = "retrievable"`. A check is never classed as independent or unaided: the reference answer and explanation stay retrievable in Practice, and no copy says otherwise. On replay of an existing `request_id` the stored `origin` is compared in addition to the existing rating, answer and version checks, and a different `origin` is a `ReviewConflict` (`storage.py:21`). Objective items are graded by Practice (a wrong choice records `again`, and Practice refuses any other rating for it); a prose answer is rated by the learner after the reference is shown and is stored with `self_report = true`.
- **`last_review` in `state()`.** `PracticeStore.state()` adds `last_review`, reduced from the newest event of the entry to `{reviewed_at, rating, self_report, origin}`, with `origin` itself reduced to `{kind, aid, reference_access, delay_s}` (or `null`) and nothing else (`storage.py:28-40`, `:239`). The existing `GET /questions/{entry_id}` response already passes `state` through (`PracticeQuestion.state: dict`), so the web caption reads it with no route change.
- **Read helpers (all `mode=ro` connections, copied from the `read_due_mistakes` pattern, never writing the notebook).** `read_check_item(entry_id)` returns `question`, `question_type`, `options_json`, `correct_answer`, `explanation`, `withdrawn`, `session_workspace`, `version` (0 before the first review) and `last_review_at`, or `None` for a missing entry (`:356`). `read_native_reviews_since(entry_id, since, *, exclude_origin=(review_id, revision))` is the latest `reviewed_at` after `since` of an event with no `origin` or with another revision's origin (so a later revision's check supersedes an earlier one and a check never supersedes itself; `exclude_origin` is required; `:381`). `read_first_native_review_after(entry_id, after)` is the first origin-free event after `after` as `{reviewed_at, rating, correct}`, used only by the operator summary's next-native-review outcome (`:409`). `read_event(request_id)` returns `{request_id, entry_id, rating, answer, reviewed_at, outcome}` for reconciliation and `verify` (`:430`); the port validates its shape before use and a malformed event leaves the link pending.
- **Existing readers are unchanged.** Practice analytics count a check event as a review; the notebook queue's `last_answer` and `last_rating` may come from a check event. Both are the learner's own Practice activity; the origin breakdown lives only in the operator summary of the study-review API ([api-responsibilities](api-responsibilities.md)). Events survive review expiry, code rollback and restore; account deletion applies to the account's Practice backups.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
