# API: question_notebook

## Overview

Question Notebook API — persists quiz questions, bookmarks, and categories.

Transport boundary: 15 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/question_notebook.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| POST | `/api/question-notebook/entries/upsert` | `[deeptutor/api/routers/question_notebook.py:upsert_single_entry]` | mount: `require_learning_surface`; local policy/scope calls: `_answer_image_owner` |
| GET | `/api/question-notebook/entries` | `[deeptutor/api/routers/question_notebook.py:list_entries]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/entries/lookup/by-question` | `[deeptutor/api/routers/question_notebook.py:lookup_entry]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/entries/{entry_id}` | `[deeptutor/api/routers/question_notebook.py:get_entry]` | mount: `require_learning_surface` |
| PATCH | `/api/question-notebook/entries/{entry_id}` | `[deeptutor/api/routers/question_notebook.py:update_entry]` | mount: `require_learning_surface` |
| DELETE | `/api/question-notebook/entries/{entry_id}` | `[deeptutor/api/routers/question_notebook.py:delete_entry]` | mount: `require_learning_surface`; local policy/scope calls: `_answer_image_owner` |
| POST | `/api/question-notebook/entries/categories/bulk` | `[deeptutor/api/routers/question_notebook.py:bulk_link_entries]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/entries/{entry_id}/categories` | `[deeptutor/api/routers/question_notebook.py:add_entry_to_category]` | mount: `require_learning_surface` |
| DELETE | `/api/question-notebook/entries/{entry_id}/categories/{category_id}` | `[deeptutor/api/routers/question_notebook.py:remove_entry_from_category]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/stats` | `[deeptutor/api/routers/question_notebook.py:question_bank_stats]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/materials` | `[deeptutor/api/routers/question_notebook.py:list_question_bank_materials]` | mount: `require_learning_surface` |
| GET | `/api/question-notebook/categories` | `[deeptutor/api/routers/question_notebook.py:list_categories]` | mount: `require_learning_surface` |
| POST | `/api/question-notebook/categories` | `[deeptutor/api/routers/question_notebook.py:create_category]` | mount: `require_learning_surface` |
| PATCH | `/api/question-notebook/categories/{category_id}` | `[deeptutor/api/routers/question_notebook.py:rename_category]` | mount: `require_learning_surface` |
| DELETE | `/api/question-notebook/categories/{category_id}` | `[deeptutor/api/routers/question_notebook.py:delete_category]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/question_notebook.py:upsert_single_entry]`: `async upsert_single_entry(payload: UpsertEntryRequest)`. Imported DeepTutor calls: `get_attachment_store`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:list_entries]`: `async list_entries(category_id: int \| None=Query(default=None), mistakes_only: bool=Query(default=False), uncategorized: bool=Query(default=False, description='Only entries filed under no category — the triage inbox. Ignored when category_id is set.'), bookmarked: bool \| None=Query(default=None), is_correct: bool \| None=Query(default=None), course_id: str=Query(default=''), source: AssessmentSource \| Literal['']=Query(default=''), material_id: str=Query(default='', max_length=500), section_id: str=Query(default='', max_length=500), assessment_type: str=Query(default='', pattern='^(quiz\|focus_check\|qualitative\|review)?$'), result: str=Query(default='', pattern='^(correct\|incorrect\|partial\|ungraded)?$'), mastery_path_id: str=Query(default='', max_length=500), knowledge_point_id: str=Query(default='', max_length=500), resolved: bool \| None=Query(default=None), score_trend: str=Query(default='', pattern='^(new\|improved\|declined\|unchanged)?$'), search: str=Query(default='', max_length=200), sort: str=Query(default='recent', pattern='^(recent\|oldest)$'), limit: int=Query(default=50, ge=1, le=200), offset: int=Query(default=0, ge=0)) -> NotebookEntryListResponse`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:lookup_entry]`: `async lookup_entry(session_id: str=Query(default=''), origin_type: QuestionOriginType=Query(default='conversation'), origin_ref: str=Query(default=''), question_id: str=Query(...), turn_id: str \| None=Query(default=None), missing_ok: bool=Query(default=False, description='Return 204 No Content instead of 404 when the entry is absent — used by the quiz viewer to probe not-yet-saved questions without logging noisy 404s.'))`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:get_entry]`: `async get_entry(entry_id: int) -> NotebookEntryItem`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:update_entry]`: `async update_entry(entry_id: int, payload: EntryUpdateRequest)`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:delete_entry]`: `async delete_entry(entry_id: int)`. Imported DeepTutor calls: `get_attachment_store`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:bulk_link_entries]`: `async bulk_link_entries(payload: BulkCategoryRequest)`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:add_entry_to_category]`: `async add_entry_to_category(entry_id: int, payload: CategoryAddRequest)`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:remove_entry_from_category]`: `async remove_entry_from_category(entry_id: int, category_id: int)`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:question_bank_stats]`: `async question_bank_stats(course_id: str=Query(default='')) -> QuestionBankStats`. Counts behind the filter chips; also the agent's one-call overview. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:list_question_bank_materials]`: `async list_question_bank_materials(course_id: str=Query(default='')) -> list[QuestionBankMaterial]`. Materials represented in the unified review history. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:list_categories]`: `async list_categories(course_id: str=Query(default=''))`. Categories, with their counts scoped the same way the listing is. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:create_category]`: `async create_category(payload: CategoryCreateRequest)`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:rename_category]`: `async rename_category(category_id: int, payload: CategoryRenameRequest)`. Imported DeepTutor calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/question_notebook.py:delete_category]`: `async delete_category(category_id: int)`. Imported DeepTutor calls: `get_sqlite_session_store`.

### Local schema / class surface

- `[deeptutor/api/routers/question_notebook.py:AnswerImageItem]` extends `BaseModel`. Persisted reference to one image attached to a learner's answer. Declared fields/default expressions: `id: str = ''`; `url: str = ''`; `filename: str = ''`; `mime_type: str = ''`.
- `[deeptutor/api/routers/question_notebook.py:CategoryItem]` extends `BaseModel`. Declared fields/default expressions: `id: int`; `name: str`; `created_at: float = 0`; `entry_count: int = 0`.
- `[deeptutor/api/routers/question_notebook.py:NotebookEntryItem]` extends `BaseModel`. Declared fields/default expressions: `id: int`; `session_id: str = ''`; `session_title: str = ''`; `origin_type: QuestionOriginType = 'conversation'`; `origin_ref: str = ''`; `turn_id: str = ''`; `question_id: str = ''`; `question: str`; `question_type: str = ''`; `options: dict[str, str] = {}`; `correct_answer: str = ''`; `explanation: str = ''`; `difficulty: str = ''`; `user_answer: str = ''`; `user_answer_images: list[AnswerImageItem] = []`; `source: AssessmentSource = 'deep_question'`; `material_id: str = ''`; `material_title: str = ''`; `section_id: str = ''`; `section_title: str = ''`; `score_trend: ScoreTrend = 'new'`; `assessment_type: str = ''`; `result: AssessmentResult \| str = ''`; `mastery_path_id: str = ''`; `knowledge_point_id: str = ''`; `attempt_count: int = 1`; `hints_used: int = 0`; `confidence: float \| None = None`; `response_time: float \| None = None`; `quality: float \| None = None`; `is_correct: bool = False`; `resolved: bool = False`; `bookmarked: bool = False`; `followup_session_id: str = ''`; `ai_judgment: str = ''`; `created_at: float`; `updated_at: float`; `categories: list[CategoryItem] \| None = None`; `practice: dict[str, Any] \| None = None`.
- `[deeptutor/api/routers/question_notebook.py:NotebookEntryListResponse]` extends `BaseModel`. Declared fields/default expressions: `items: list[NotebookEntryItem]`; `total: int`.
- `[deeptutor/api/routers/question_notebook.py:EntryUpdateRequest]` extends `BaseModel`. Declared fields/default expressions: `bookmarked: bool \| None = None`; `followup_session_id: str \| None = None`; `ai_judgment: str \| None = None`; `resolved: bool \| None = None`.
- `[deeptutor/api/routers/question_notebook.py:CategoryCreateRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str = Field(..., min_length=1, max_length=100)`.
- `[deeptutor/api/routers/question_notebook.py:CategoryRenameRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str = Field(..., min_length=1, max_length=100)`.
- `[deeptutor/api/routers/question_notebook.py:CategoryAddRequest]` extends `BaseModel`. Declared fields/default expressions: `category_id: int`.
- `[deeptutor/api/routers/question_notebook.py:BulkCategoryRequest]` extends `BaseModel`. File (or unfile) many entries at once. Declared fields/default expressions: `entry_ids: list[int] = Field(..., min_length=1, max_length=500)`; `category_id: int`; `link: bool = True`.
- `[deeptutor/api/routers/question_notebook.py:QuestionBankStats]` extends `BaseModel`. Declared fields/default expressions: `total: int = 0`; `wrong: int = 0`; `unresolved: int = 0`; `bookmarked: int = 0`; `uncategorized: int = 0`.
- `[deeptutor/api/routers/question_notebook.py:QuestionBankMaterial]` extends `BaseModel`. Declared fields/default expressions: `source: str`; `material_id: str`; `material_title: str`; `entry_count: int`; `unresolved_count: int`.
- `[deeptutor/api/routers/question_notebook.py:AnswerImageUpload]` extends `BaseModel`. One image attached to the learner's answer. Declared fields/default expressions: `id: str = ''`; `base64: str = ''`; `url: str = ''`; `filename: str = 'answer.png'`; `mime_type: str = 'image/png'`.
- `[deeptutor/api/routers/question_notebook.py:UpsertEntryRequest]` extends `BaseModel`. Declared fields/default expressions: `session_id: str = ''`; `origin_type: QuestionOriginType = 'conversation'`; `origin_ref: str = ''`; `turn_id: str = ''`; `question_id: str`; `question: str`; `question_type: str = ''`; `options: dict[str, str] \| None = None`; `correct_answer: str = ''`; `explanation: str = ''`; `difficulty: str = ''`; `user_answer: str = ''`; `user_answer_images: list[AnswerImageUpload] \| None = None`; `source: AssessmentSource = 'deep_question'`; `material_id: str = ''`; `material_title: str = ''`; `section_id: str = ''`; `section_title: str = ''`; `is_correct: bool = False`; `assessment_type: str = ''`; `result: str = ''`; `mastery_path_id: str = ''`; `knowledge_point_id: str = ''`; `attempt_count: int = 1`; `hints_used: int = 0`; `confidence: float \| None = None`; `response_time: float \| None = None`; `quality: float \| None = None`. Methods: `_validate_origin(self) -> 'UpsertEntryRequest'`.

### Schema validation and normalization

These rules come from class-validator bodies as well as Field declarations. Conditions below identify surrounding source control contexts; they do not claim that a condition alone is a complete acceptance predicate.

- `[deeptutor/api/routers/question_notebook.py:UpsertEntryRequest._validate_origin]`:
  - Normalization/state: `self.session_id = self.session_id.strip()`.
  - Normalization/state: `self.origin_ref = self.origin_ref.strip()`.
  - Normalization/state: `self.origin_ref = self.session_id` in `if self.origin_type == 'conversation'`.
  - Rejects via `ValueError('conversation entries require session_id')` in `if self.origin_type == 'conversation' → if not self.session_id`.
  - Rejects via `ValueError('conversation origin_ref must match session_id')` in `if self.origin_type == 'conversation' → if self.origin_ref and self.origin_ref != self.session_id`.
  - Rejects via `ValueError(f'{self.origin_type} entries require origin_ref')` in `else of self.origin_type == 'conversation' → if not self.origin_ref`.
  - Returns `self`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.core.assessment`, `deeptutor.services.courses`, `deeptutor.services.session`, `deeptutor.services.session.organization`, `deeptutor.services.storage`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/question-notebook`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/question_notebook.py:upsert_single_entry]` contains explicit failure outcomes: `HTTPException(status_code=500, detail='Upsert failed')`; `HTTPException(status_code=404, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:_course_session_ids]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Course not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:lookup_entry]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='session_id or origin_ref is required')`; `HTTPException(status_code=400, detail='conversation origin_ref must match session_id')`; `HTTPException(status_code=404, detail='Entry not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:get_entry]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Entry not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:update_entry]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='No fields to update')`; `HTTPException(status_code=404, detail='Entry not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:delete_entry]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Entry not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:add_entry_to_category]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Entry not found')`; `HTTPException(status_code=400, detail='Failed to add to category')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:remove_entry_from_category]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Link not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:create_category]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:rename_category]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Category not found')`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/question_notebook.py:delete_category]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Category not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
