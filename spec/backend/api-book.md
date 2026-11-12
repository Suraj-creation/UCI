# API: book

## Overview

Book Engine API Router

Transport boundary: 34 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/book.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/books/health` | `[deeptutor/api/routers/book.py:health_check]` | mount: `require_learning_surface` |
| GET | `/api/books/estimate-basis` | `[deeptutor/api/routers/book.py:estimate_basis]` | mount: `require_learning_surface` |
| GET | `/api/books/block-types` | `[deeptutor/api/routers/book.py:block_types]` | mount: `require_learning_surface` |
| GET | `/api/books` | `[deeptutor/api/routers/book.py:list_books]` | mount: `require_learning_surface`; local policy/scope calls: `accessible_books` |
| GET | `/api/books/{book_id}/learning-captures` | `[deeptutor/api/routers/book.py:list_learning_captures]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/{book_id}/learning-captures` | `[deeptutor/api/routers/book.py:create_learning_capture]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| PATCH | `/api/books/{book_id}/learning-captures/{capture_id}` | `[deeptutor/api/routers/book.py:update_learning_capture]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}` | `[deeptutor/api/routers/book.py:get_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}/spine` | `[deeptutor/api/routers/book.py:get_spine]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}/pages/{page_id}` | `[deeptutor/api/routers/book.py:get_page]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| DELETE | `/api/books/{book_id}` | `[deeptutor/api/routers/book.py:delete_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `remove_book_permission_overrides`, `resolve_book` |
| POST | `/api/books` | `[deeptutor/api/routers/book.py:create_book]` | mount: `require_learning_surface` |
| POST | `/api/books/confirm-proposal` | `[deeptutor/api/routers/book.py:confirm_proposal]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/confirm-spine` | `[deeptutor/api/routers/book.py:confirm_spine]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/compile-page` | `[deeptutor/api/routers/book.py:compile_page]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/regenerate-block` | `[deeptutor/api/routers/book.py:regenerate_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/insert-block` | `[deeptutor/api/routers/book.py:insert_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/delete-block` | `[deeptutor/api/routers/book.py:delete_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/move-block` | `[deeptutor/api/routers/book.py:move_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/change-block-type` | `[deeptutor/api/routers/book.py:change_block_type]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/deep-dive` | `[deeptutor/api/routers/book.py:deep_dive]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/quiz-attempt` | `[deeptutor/api/routers/book.py:quiz_attempt]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/update-block` | `[deeptutor/api/routers/book.py:update_block]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/progress/visit` | `[deeptutor/api/routers/book.py:mark_visited]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/progress/bookmark` | `[deeptutor/api/routers/book.py:toggle_bookmark]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}/export` | `[deeptutor/api/routers/book.py:export_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| GET | `/api/books/{book_id}/health` | `[deeptutor/api/routers/book.py:book_health]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/{book_id}/refresh-fingerprints` | `[deeptutor/api/routers/book.py:refresh_fingerprints]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/supplement` | `[deeptutor/api/routers/book.py:supplement]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/page-chat-session` | `[deeptutor/api/routers/book.py:set_page_chat_session]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `resolve_book` |
| POST | `/api/books/resume` | `[deeptutor/api/routers/book.py:resume_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/pause` | `[deeptutor/api/routers/book.py:pause_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| POST | `/api/books/rebuild` | `[deeptutor/api/routers/book.py:rebuild_book]` | mount: `require_learning_surface`; local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book` |
| WEBSOCKET | `/ws/books` | `[deeptutor/api/routers/book.py:book_websocket]` | local policy/scope calls: `_auth_enabled`, `_resolve_book_or_404`, `log_admin_action`, `resolve_book`, `ws_require_auth` |

### Handler contracts

- `[deeptutor/api/routers/book.py:health_check]`: `async health_check() -> dict[str, str]`.
- `[deeptutor/api/routers/book.py:estimate_basis]`: `async estimate_basis(depth: str='standard') -> dict[str, Any]`. Per-chapter generation cost, keyed by content type.
- `[deeptutor/api/routers/book.py:block_types]`: `async block_types() -> dict[str, list[dict[str, str \| bool]]]`.
- `[deeptutor/api/routers/book.py:list_books]`: `async list_books() -> dict[str, Any]`. Imported DeepTutor calls: `accessible_books`, `can_create_book`.
- `[deeptutor/api/routers/book.py:list_learning_captures]`: `async list_learning_captures(book_id: str, status: str \| None=Query(default=None)) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:create_learning_capture]`: `async create_learning_capture(book_id: str, req: LearningCaptureCreateRequest) -> dict[str, Any]`. Imported DeepTutor calls: `LearningCapture`.
- `[deeptutor/api/routers/book.py:update_learning_capture]`: `async update_learning_capture(book_id: str, capture_id: str, req: LearningCaptureUpdateRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:get_book]`: `async get_book(book_id: str, include_blocks: bool=True) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:get_spine]`: `async get_spine(book_id: str) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:get_page]`: `async get_page(book_id: str, page_id: str) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:delete_book]`: `async delete_book(book_id: str) -> dict[str, Any]`. Imported DeepTutor calls: `get_current_user`, `log_admin_action`, `remove_book_permission_overrides`.
- `[deeptutor/api/routers/book.py:create_book]`: `async create_book(req: CreateBookRequest) -> dict[str, Any]`. Stage 1: capture inputs + run IdeationAgent. Imported DeepTutor calls: `can_create_book`.
- `[deeptutor/api/routers/book.py:confirm_proposal]`: `async confirm_proposal(req: ConfirmProposalRequest) -> dict[str, Any]`. Stage 2: user confirms (and possibly edits) the proposal → SpineAgent. Imported DeepTutor calls: `BookProposal.model_validate`.
- `[deeptutor/api/routers/book.py:confirm_spine]`: `async confirm_spine(req: ConfirmSpineRequest) -> dict[str, Any]`. Stage 3: user confirms the spine → create pending page shells. Imported DeepTutor calls: `Spine.model_validate`.
- `[deeptutor/api/routers/book.py:compile_page]`: `async compile_page(req: CompilePageRequest) -> dict[str, Any]`. Drive the compiler for the page the user just opened (current-page priority).
- `[deeptutor/api/routers/book.py:regenerate_block]`: `async regenerate_block(req: RegenerateBlockRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:insert_block]`: `async insert_block(req: InsertBlockRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:delete_block]`: `async delete_block(req: DeleteBlockRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:move_block]`: `async move_block(req: MoveBlockRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:change_block_type]`: `async change_block_type(req: ChangeBlockTypeRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:deep_dive]`: `async deep_dive(req: DeepDiveRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:quiz_attempt]`: `async quiz_attempt(req: QuizAttemptRequest) -> dict[str, Any]`. Imported DeepTutor calls: `progress_ops.record_attempt`.
- `[deeptutor/api/routers/book.py:update_block]`: `async update_block(req: UpdateBlockRequest) -> dict[str, Any]`. Edit a block's prose in place.
- `[deeptutor/api/routers/book.py:mark_visited]`: `async mark_visited(req: ProgressRequest) -> dict[str, Any]`. Remember the reader's position so the book can be resumed later. Imported DeepTutor calls: `progress_ops.mark_visited`.
- `[deeptutor/api/routers/book.py:toggle_bookmark]`: `async toggle_bookmark(req: ProgressRequest) -> dict[str, Any]`. Imported DeepTutor calls: `progress_ops.toggle_bookmark`.
- `[deeptutor/api/routers/book.py:export_book]`: `async export_book(book_id: str) -> Response`. Download the whole book as a single Markdown file. Imported DeepTutor calls: `content_disposition`, `export_filename`, `render_book_markdown`.
- `[deeptutor/api/routers/book.py:book_health]`: `async book_health(book_id: str) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:refresh_fingerprints]`: `async refresh_fingerprints(book_id: str, force: bool=False, expected_revision: int \| None=Query(default=None, ge=1)) -> dict[str, Any]`. Mark the current KB state as seen.
- `[deeptutor/api/routers/book.py:supplement]`: `async supplement(req: SupplementRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:set_page_chat_session]`: `async set_page_chat_session(req: PageChatSessionRequest) -> dict[str, Any]`. Imported DeepTutor calls: `log_usage`.
- `[deeptutor/api/routers/book.py:resume_book]`: `async resume_book(req: ResumeBookRequest) -> dict[str, Any]`. Re-queue unfinished pages without discarding what already compiled.
- `[deeptutor/api/routers/book.py:pause_book]`: `async pause_book(req: PauseBookRequest) -> dict[str, Any]`. Persist a manual pause, cancel in-flight work, and keep completed output.
- `[deeptutor/api/routers/book.py:rebuild_book]`: `async rebuild_book(req: RebuildBookRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/book.py:book_websocket]`: `async book_websocket(ws: WebSocket) -> None`. Streaming endpoint. Imported DeepTutor calls: `BookProposal.model_validate`, `Spine.model_validate`, `StreamBus`, `can_create_book`.

### Local schema / class surface

- `[deeptutor/api/routers/book.py:CreateBookRequest]` extends `BaseModel`. Declared fields/default expressions: `source_refs: list[dict[str, Any]] = Field(default_factory=list, max_length=32)`; `user_intent: str = Field(default='')`; `chat_session_id: str = Field(default='')`; `chat_selections: list[dict[str, Any]] = Field(default_factory=list)`; `notebook_refs: list[dict[str, Any]] = Field(default_factory=list)`; `knowledge_bases: list[str] = Field(default_factory=list)`; `question_categories: list[int] = Field(default_factory=list)`; `question_entries: list[int] = Field(default_factory=list)`; `language: str = Field(default='en')`; `fallback_language: str = Field(default='en')`; `depth: str = Field(default='standard')`.
- `[deeptutor/api/routers/book.py:ConfirmProposalRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `proposal: dict[str, Any] \| None = None`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:ConfirmSpineRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `spine: dict[str, Any] \| None = None`; `auto_compile: bool = True`; `block_types: list[str] \| None = None`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:CompilePageRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `force: bool = False`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:RegenerateBlockRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `block_id: str`; `params_override: dict[str, Any] \| None = None`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:InsertBlockRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `block_type: str`; `params: dict[str, Any] \| None = None`; `position: int \| None = None`; `compile_now: bool = True`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:DeleteBlockRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `block_id: str`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:MoveBlockRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `block_id: str`; `new_position: int`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:ChangeBlockTypeRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `block_id: str`; `new_type: str`; `params_override: dict[str, Any] \| None = None`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:DeepDiveRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `parent_page_id: str`; `topic: str`; `block_id: str \| None = None`; `content_type: str = 'concept'`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:QuizAttemptRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `block_id: str`; `question_id: str = ''`; `user_answer: str = ''`; `is_correct: bool \| None = None`; `submission_id: str = Field(default='', max_length=200)`.
- `[deeptutor/api/routers/book.py:UpdateBlockRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `block_id: str`; `title: str \| None = None`; `body: str \| None = None`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:ProgressRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`.
- `[deeptutor/api/routers/book.py:SupplementRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `topic: str`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:PageChatSessionRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `page_id: str`; `session_id: str`.
- `[deeptutor/api/routers/book.py:RebuildBookRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `auto_compile: bool = True`; `block_types: list[str] \| None = None`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:ResumeBookRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:PauseBookRequest]` extends `BaseModel`. Declared fields/default expressions: `book_id: str`; `expected_revision: int \| None = Field(default=None, ge=1)`.
- `[deeptutor/api/routers/book.py:LearningCaptureCreateRequest]` extends `BaseModel`. Declared fields/default expressions: `page_id: str`; `block_id: str = ''`; `source_text: str`; `context_before: str = ''`; `context_after: str = ''`; `source_locator: str = ''`; `book_title: str = ''`; `chapter_title: str = ''`; `user_note: str = ''`; `status: str \| None = None`.
- `[deeptutor/api/routers/book.py:LearningCaptureUpdateRequest]` extends `BaseModel`. Declared fields/default expressions: `status: str \| None = None`; `user_note: str \| None = None`; `rejected_reason: str \| None = None`.
- `[deeptutor/api/routers/book.py:_SocketFanout]`. Forwards several buses into one socket, at most one task per bus.  Methods: `__init__(self, send) -> None`, `attach(self, bus: StreamBus, *, after_seq: int=0) -> None`, `async _forward(self, bus: StreamBus, *, after_seq: int) -> None`, `async close(self) -> None`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.api.utils.http_headers`, `deeptutor.book`, `deeptutor.book.agents.page_planner`, `deeptutor.book.engine`, `deeptutor.book.errors`, `deeptutor.book.estimate`, `deeptutor.book.event_hub`, `deeptutor.book.export`, `deeptutor.book.models`, `deeptutor.book.storage`, `deeptutor.book.streaming`, `deeptutor.learning.assessment`, `deeptutor.multi_user.audit`, `deeptutor.multi_user.book_access`, `deeptutor.multi_user.context`, `deeptutor.multi_user.identity`, `deeptutor.runtime.stream_bus`, `deeptutor.services.auth`, `deeptutor.services.session`, `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.models`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api`, `ws_router` at `/ws`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/book.py:_resolve_book_or_404]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:_claim_content_mutation]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book not found')`; `HTTPException(status_code=409, detail={'code': 'book_revision_required', 'message': 'Refresh the shared book before editing.', 'current_revision': current})`; `HTTPException(status_code=409, detail={'code': 'book_revision_conflict', 'message': 'The book was updated by another collaborator.' if resolved.is_shared else 'This book changed since your last action — reloading the latest version.', 'expected_revision': expected_revision, 'current_revision': current})`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:_persist_requested_block_types]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:_coerce_capture_status]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'Invalid capture status: {raw}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:_derive_capture_title_values]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book not found')`; `HTTPException(status_code=404, detail='Page not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:create_learning_capture]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Page not found')`; `HTTPException(status_code=400, detail='source_text is required')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:update_learning_capture]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Learning capture not found')`; `HTTPException(status_code=400, detail=f'Invalid state transition: {capture.status} -> {requested_status}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:get_book]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:get_spine]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Spine not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:get_page]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Page not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:delete_book]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:create_book]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='user_intent is required')`; `HTTPException(status_code=403, detail='Book creation is not allowed')`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:confirm_proposal]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`; `HTTPException(status_code=400, detail=f'Invalid proposal: {exc}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:confirm_spine]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`; `HTTPException(status_code=400, detail=f'Invalid spine: {exc}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:compile_page]` contains explicit failure outcomes: `_book_paused_http(exc)`; `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:regenerate_block]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Block not found')`; `_book_paused_http(exc)`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:_coerce_block_type]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'Unknown block type: {name}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:_coerce_content_type]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=f'Unknown content type: {name}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:insert_block]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Page or chapter not found')`; `_book_paused_http(exc)`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:delete_block]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Block not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:move_block]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Block not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:change_block_type]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Block not found')`; `_book_paused_http(exc)`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:deep_dive]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Parent page not found')`; `_book_paused_http(exc)`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:quiz_attempt]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=str(exc))`; `HTTPException(status_code=500, detail='Failed to save Focus-Check evidence')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:update_block]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Block not found or not editable')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:export_book]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:refresh_fingerprints]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book not found')`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:supplement]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Page not found')`; `_book_paused_http(exc)`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:set_page_chat_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Book or page not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:resume_book]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:pause_book]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:rebuild_book]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/book.py:book_websocket]` contains explicit failure outcomes: `WorkspaceError('Restore this workspace before changing its data.')`; `ValueError('Book not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/book.py:list_books]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_collect)`.
- `[deeptutor/api/routers/book.py:get_book]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_read)`.
- `[deeptutor/api/routers/book.py:export_book]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(lambda: render_book_markdown(book, engine.load_spine(book_id), engine.list_pages(book_id)))`.
- `[deeptutor/api/routers/book.py:book_websocket]` contains these I/O/task/response-producing calls on its execution branches: `ws.send_json(data)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.

## 2026-11-07 | Admin deletion and native account updates

On `DELETE /api/books/{book_id}`, the existing scoped authorization and book lookup run first. An admin, including the local single-user admin, then tries to acquire the native source-update lock without waiting while workspace activity is held. Contention returns HTTP 503 before book deletion or ACL cleanup. On acquisition, the same thread holds the lock through synchronous engine deletion and removal of explicit book permissions. It releases the lock before publishing the audit entry or response. [Book deletion handler](../../deeptutor/api/routers/book.py)
