# API: sessions

## Overview

Unified session history API.

Transport boundary: 18 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Durable conversation adapters

These HTTP handlers delegate session/message/branch/submission/resource-reference operations to the scoped application/store layer. The application service is the admission boundary for starting/replacing/regenerating durable turns; a session read or WebSocket subscription is not an implicit ownership claim. Account/content-workspace state and archived-session semantics belong to the session/workspace implementations. Preserve omitted request fields when passing continuation payloads to the application service.

## Key files

- `deeptutor/api/routers/sessions.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/sessions/capabilities` | `[deeptutor/api/routers/sessions.py:session_store_capabilities]` | mount: `require_learning_surface` |
| POST | `/api/sessions/submission-replacement` | `[deeptutor/api/routers/sessions.py:replace_submission]` | mount: `require_learning_surface` |
| GET | `/api/sessions` | `[deeptutor/api/routers/sessions.py:list_sessions]` | mount: `require_learning_surface` |
| GET | `/api/sessions/search` | `[deeptutor/api/routers/sessions.py:search_sessions]` | mount: `require_learning_surface` |
| GET | `/api/sessions/recycle-bin` | `[deeptutor/api/routers/sessions.py:list_recycle_bin]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/migrate-watching` | `[deeptutor/api/routers/sessions.py:migrate_watching_session]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:get_session]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}/messages/{message_id}/events` | `[deeptutor/api/routers/sessions.py:get_message_events]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}/ask-hint` | `[deeptutor/api/routers/sessions.py:get_session_ask_hint]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:rename_session]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}/reply-language` | `[deeptutor/api/routers/sessions.py:update_session_reply_language]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}/organization` | `[deeptutor/api/routers/sessions.py:update_session_organization]` | mount: `require_learning_surface`; local policy/scope calls: `service.validate_chat_binding` |
| DELETE | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:delete_session]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/restore` | `[deeptutor/api/routers/sessions.py:restore_session]` | mount: `require_learning_surface` |
| DELETE | `/api/sessions/{session_id}/purge` | `[deeptutor/api/routers/sessions.py:purge_session]` | mount: `require_learning_surface` |
| PUT | `/api/sessions/{session_id}/branch-selection` | `[deeptutor/api/routers/sessions.py:update_branch_selection]` | mount: `require_learning_surface` |
| DELETE | `/api/sessions/{session_id}/messages/{message_id}` | `[deeptutor/api/routers/sessions.py:delete_turn_by_message]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/quiz-results` | `[deeptutor/api/routers/sessions.py:record_quiz_results]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/sessions.py:session_store_capabilities]`: `async session_store_capabilities()`. Expose operations the configured store can perform atomically. Imported AVEN calls: `get_session_store`. The response also carries `lesson_experience: {explorations, reader, generation, selection_actions}`, from `lesson_flags()`, and `grounded_exploration_anchors`, which is false for stores without integer ids and branch paths, i.e. PocketBase (spec/egm/design_draft.md TP3.6). `selection_actions: list[str]` (Slice 2, spec/egm/concepts_brief.md) lists the learning-action ids the server accepts now: `available_selection_actions()` when the store is grounded, else `[]`; it is empty unless both `selection_actions` and `explorations` are on.
- `[deeptutor/api/routers/sessions.py:replace_submission]`: `async replace_submission(body: SubmissionReplacementRequest)`. Resolve admission atomically before an edited retry is sent.
- `[deeptutor/api/routers/sessions.py:list_sessions]`: `async list_sessions(limit: int=Query(default=50, ge=1, le=200), offset: int=Query(default=0, ge=0), workspace_id: str \| None=Query(default=None), all_workspaces: bool=False)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:search_sessions]`: `async search_sessions(q: str=Query(..., min_length=1, max_length=MAX_SEARCH_QUERY_CHARS), limit: int=Query(default=50, ge=1, le=100), offset: int=Query(default=0, ge=0), all_workspaces: bool=False)`. Search titles and persisted user/assistant messages for a literal term. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:list_recycle_bin]`: `async list_recycle_bin(limit: int=Query(default=50, ge=1, le=200), offset: int=Query(default=0, ge=0))`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:migrate_watching_session]`: `async migrate_watching_session(session_id: str)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:get_session]`: `async get_session(session_id: str)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:get_message_events]`: `async get_message_events(session_id: str, message_id: str, after_seq: int=Query(default=0, ge=0), limit: int=Query(default=500, ge=1, le=1000))`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:get_session_ask_hint]`: `async get_session_ask_hint(session_id: str) -> dict[str, Any]`. One line the user is likely to type next, for the home composer placeholder.
- `[deeptutor/api/routers/sessions.py:rename_session]`: `async rename_session(session_id: str, payload: SessionRenameRequest)`. Imported AVEN calls: `ReadingCatalogStore`, `get_session_store`.
- `[deeptutor/api/routers/sessions.py:update_session_reply_language]`: `async update_session_reply_language(session_id: str, payload: SessionReplyLanguageRequest)`. Fix this conversation's reply language, or return to the account default. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:update_session_organization]`: `async update_session_organization(session_id: str, payload: SessionOrganizationRequest, request: Request=None)`. Imported AVEN calls: `get_session_store`, `list_all_sessions_snapshot`, `validate_parent_assignment`.
- `[deeptutor/api/routers/sessions.py:delete_session]`: `async delete_session(session_id: str)`. Imported AVEN calls: `get_session_store`, `list_all_sessions_snapshot`.
- `[deeptutor/api/routers/sessions.py:restore_session]`: `async restore_session(session_id: str)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:purge_session]`: `async purge_session(session_id: str)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:update_branch_selection]`: `async update_branch_selection(session_id: str, payload: BranchSelectionRequest)`. Imported AVEN calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/sessions.py:delete_turn_by_message]`: `async delete_turn_by_message(session_id: str, message_id: int)`. Imported AVEN calls: `get_attachment_store`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/sessions.py:record_quiz_results]`: `async record_quiz_results(session_id: str, payload: QuizResultsRequest)`. Imported AVEN calls: `get_sqlite_session_store`.

### Local schema / class surface

- `[deeptutor/api/routers/sessions.py:SessionStoreCapabilities]` extends `BaseModel`. Declared fields/default expressions: `submission_replacement: bool`.
- `[deeptutor/api/routers/sessions.py:SubmissionReplacementRequest]` extends `BaseModel`. Declared fields/default expressions: `original_submission_id: str = Field(min_length=1, max_length=100)`; `request: TurnRequest`.
- `[deeptutor/api/routers/sessions.py:SubmissionReplacementResponse]` extends `BaseModel`. Declared fields/default expressions: `status: Literal['started']`; `session_id: str`; `submission_id: str`; `turn: dict[str, Any]`.
- `[deeptutor/api/routers/sessions.py:SessionRenameRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str = Field(..., min_length=1, max_length=100)`.
- `[deeptutor/api/routers/sessions.py:BranchSelectionRequest]` extends `BaseModel`. Edit-branch picker state: `{parent_message_id: chosen_child_id}`. Declared fields/default expressions: `selected_branches: dict[str, int] = Field(default_factory=dict)`.
- `[deeptutor/api/routers/sessions.py:SessionOrganizationRequest]` extends `BaseModel`. User-controlled organization metadata stored with the conversation. Declared fields/default expressions: `course_id: str \| None = None`; `workspace_id: str \| None = None`; `parent_session_id: str \| None = None`; `session_kind: Literal['chat', 'selection_tutor', 'immersive_reading'] \| None = None`; `pinned: bool \| None = None`; `archived: bool \| None = None`.
- `[deeptutor/api/routers/sessions.py:SessionReplyLanguageRequest]` extends `BaseModel`. Declared fields/default expressions: `language: str \| None`. Methods: `_supported_language(cls, value: str \| None) -> str \| None`.
- `[deeptutor/api/routers/sessions.py:QuizResultItem]` extends `BaseModel`. Declared fields/default expressions: `question_id: str = ''`; `question: str = Field(..., min_length=1)`; `question_type: str = ''`; `options: dict[str, str] \| None = None`; `user_answer: str = ''`; `correct_answer: str = ''`; `explanation: str \| None = ''`; `difficulty: str \| None = ''`; `is_correct: bool`. Methods: `_coerce_options(cls, v)`, `_coerce_str(cls, v)`.
- `[deeptutor/api/routers/sessions.py:QuizResultsRequest]` extends `BaseModel`. Declared fields/default expressions: `answers: list[QuizResultItem] = Field(default_factory=list)`; `turn_id: str = ''`.

### Schema validation and normalization

These rules come from class-validator bodies as well as Field declarations. Conditions below identify surrounding source control contexts; they do not claim that a condition alone is a complete acceptance predicate.

- `[deeptutor/api/routers/sessions.py:SessionReplyLanguageRequest._supported_language]`:
  - Returns `validate_reply_language_override(value)`.
- `[deeptutor/api/routers/sessions.py:QuizResultItem._coerce_options]`:
  - Returns `v if isinstance(v, dict) else {}`.
- `[deeptutor/api/routers/sessions.py:QuizResultItem._coerce_str]`:
  - Returns `v if isinstance(v, str) else ''`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.api.routers.workspace`, `deeptutor.app.container`, `deeptutor.core.turn_request`, `deeptutor.learning.storage`, `deeptutor.reading.catalog_store`, `deeptutor.response_languages`, `deeptutor.services.chat_hints`, `deeptutor.services.courses`, `deeptutor.services.session`, `deeptutor.services.session.organization`, `deeptutor.services.session.provider_response_state`, `deeptutor.services.session.search`, `deeptutor.services.storage.attachment_store`, `deeptutor.services.task_board`, `deeptutor.services.workspace`, `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.navigation`, `deeptutor.services.workspace.session_move`, `deeptutor.video_learning.reading_migration`, `deeptutor.video_learning.service`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/sessions`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

### Explorations (PR1)

- `GET /api/sessions/{session_id}/explorations` (`[deeptutor/api/routers/sessions.py:list_session_explorations]`, response `list[ExplorationThread]`).
  - It returns 404 for an unknown session, and `[]` when `lesson_experience.explorations` is off.
  - Otherwise it calls `[deeptutor/services/session/explorations.py:list_explorations]`. That returns the direct `selection_tutor` children carrying `preferences.exploration_anchor`, each with an `anchor_state` of `source_present`, `source_deleted`, `ungrounded` or `source_unverified`.
  - The server never reports a thread as confirmed `ok`. For `source_present`, the browser decides between `ok` and `off_branch` from the path it renders.
- `PATCH /api/sessions/{session_id}/lesson-mode` (body `{"enabled": bool}`, PR2) writes `preferences.lesson_mode` and returns `{session}`; 404 for an unknown session. The server ignores the preference unless `lesson_experience.reader` is on (owner decision OD1: per-session, internal only).

## Invariants

- `[deeptutor/api/routers/sessions.py:replace_submission]` contains explicit failure outcomes: `HTTPException(status_code=501, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:search_sessions]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Search query cannot be empty')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:migrate_watching_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`; `HTTPException(status_code=409, detail='The legacy video could not be opened in Reading. The original conversation is preserved.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:get_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:get_message_events]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Message not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:rename_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:update_session_reply_language]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:update_session_organization]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`; `HTTPException(status_code=409, detail='Wait for the active turn before moving this conversation.')`; `HTTPException(status_code=400, detail='Move the parent conversation instead.')`; `HTTPException(status_code=400, detail='A session cannot be its own parent')`; `HTTPException(status_code=400, detail='Move the conversation separately from other organization changes.')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`; `HTTPException(status_code=404, detail='Course not found')`; `HTTPException(status_code=404, detail='Parent session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:delete_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`; `HTTPException(status_code=409, detail='Unable to delete conversation')`; `HTTPException(status_code=409, detail='Active conversation turn could not be stopped before deletion')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:restore_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found in recycle bin')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:purge_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found in recycle bin')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:update_branch_selection]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:delete_turn_by_message]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='Cannot delete a message while its turn is running or waiting for input')`; `HTTPException(status_code=404, detail='Message not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:record_quiz_results]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Quiz results are required')`; `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/sessions.py:rename_session]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(ReadingCatalogStore().retitle_session, session_id, payload.title)`.
- `[deeptutor/api/routers/sessions.py:_cleanup_deleted_session]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(LearningStore().detach_session, session_id)`; `asyncio.to_thread(ReadingCatalogStore().forget_session, session_id)`.
- `[deeptutor/api/routers/sessions.py:purge_session]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(get_task_board_store(migrate_legacy=False).remove_session, current_workspace_id(), session_id)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
