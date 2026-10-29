# API: mastery_path

## Overview

Guided Learning API Router.

Transport boundary: 29 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/mastery_path.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/mastery-paths/topics` | `[deeptutor/api/routers/mastery_path.py:list_topics]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/index` | `[deeptutor/api/routers/mastery_path.py:list_topic_index]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/reading/records` | `[deeptutor/api/routers/mastery_path.py:list_reading_learning_records]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/topics/draft` | `[deeptutor/api/routers/mastery_path.py:generate_topic_route]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/topics` | `[deeptutor/api/routers/mastery_path.py:create_topic]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/{path_id}` | `[deeptutor/api/routers/mastery_path.py:get_topic]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/{path_id}/review-settings` | `[deeptutor/api/routers/mastery_path.py:get_review_settings]` | mount: `require_learning_surface` |
| PUT | `/api/mastery-paths/topics/{path_id}/review-settings` | `[deeptutor/api/routers/mastery_path.py:update_review_settings]` | mount: `require_learning_surface` |
| PUT | `/api/mastery-paths/topics/{path_id}/map` | `[deeptutor/api/routers/mastery_path.py:edit_topic_map]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/topics/{path_id}/objectives/{kp_id}/override` | `[deeptutor/api/routers/mastery_path.py:set_learner_override]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/{path_id}/sessions` | `[deeptutor/api/routers/mastery_path.py:list_topic_sessions]` | mount: `require_learning_surface` |
| PUT | `/api/mastery-paths/topics/{path_id}/sessions/{session_id}/mode` | `[deeptutor/api/routers/mastery_path.py:set_session_mode]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/topics/{path_id}/ask-hint` | `[deeptutor/api/routers/mastery_path.py:get_topic_ask_hint]` | mount: `require_learning_surface` |
| WEBSOCKET | `/ws/mastery-paths` | `[deeptutor/api/routers/mastery_path.py:mastery_topic_websocket]` | local policy/scope calls: `ws_require_auth` |
| GET | `/api/mastery-paths/progress` | `[deeptutor/api/routers/mastery_path.py:list_all_progress]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}` | `[deeptutor/api/routers/mastery_path.py:get_progress]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/map` | `[deeptutor/api/routers/mastery_path.py:get_progress_map]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/board` | `[deeptutor/api/routers/mastery_path.py:get_progress_board]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/objectives/{kp_id}` | `[deeptutor/api/routers/mastery_path.py:get_objective_report]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/events` | `[deeptutor/api/routers/mastery_path.py:get_progress_events]` | mount: `require_learning_surface` |
| GET | `/api/mastery-paths/progress/{book_id}/sessions` | `[deeptutor/api/routers/mastery_path.py:get_progress_sessions]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/init-modules` | `[deeptutor/api/routers/mastery_path.py:init_modules]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/import-from-book` | `[deeptutor/api/routers/mastery_path.py:import_from_book]` | mount: `require_learning_surface` |
| PATCH | `/api/mastery-paths/progress/{book_id}` | `[deeptutor/api/routers/mastery_path.py:rename_progress]` | mount: `require_learning_surface` |
| DELETE | `/api/mastery-paths/progress/{book_id}` | `[deeptutor/api/routers/mastery_path.py:delete_progress]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/skip-question` | `[deeptutor/api/routers/mastery_path.py:skip_pending_question]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/redo` | `[deeptutor/api/routers/mastery_path.py:redo_progress]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/generate-from-notebook` | `[deeptutor/api/routers/mastery_path.py:generate_from_notebook]` | mount: `require_learning_surface` |
| POST | `/api/mastery-paths/progress/{book_id}/generate-from-reading` | `[deeptutor/api/routers/mastery_path.py:generate_from_reading]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/mastery_path.py:list_topics]`: `async list_topics()`. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:list_topic_index]`: `async list_topic_index()`. Just enough to *name* a topic: id, title, emoji. Imported DeepTutor calls: `LearningStore`, `learning_policy.path_display_name`.
- `[deeptutor/api/routers/mastery_path.py:list_reading_learning_records]`: `async list_reading_learning_records() -> ReadingLearningRecords`. Reading progress and extension activity for the current account. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:generate_topic_route]`: `async generate_topic_route(body: GenerateTopicDraftRequest)`. Imported DeepTutor calls: `get_response_language`.
- `[deeptutor/api/routers/mastery_path.py:create_topic]`: `async create_topic(body: ConfirmTopicRequest)`. Imported DeepTutor calls: `LearningService`, `LearningStore`, `TopicMetadata`.
- `[deeptutor/api/routers/mastery_path.py:get_topic]`: `async get_topic(path_id: str)`. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:get_review_settings]`: `async get_review_settings(path_id: str)`. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:update_review_settings]`: `async update_review_settings(path_id: str, body: ReviewSettingsRequest)`. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:edit_topic_map]`: `async edit_topic_map(path_id: str, body: EditTopicMapRequest)`. Imported DeepTutor calls: `LearningService`, `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:set_learner_override]`: `async set_learner_override(path_id: str, kp_id: str, body: LearnerOverrideRequest)`. Imported DeepTutor calls: `LearningService`, `LearningStore`, `learning_policy.map_summary`.
- `[deeptutor/api/routers/mastery_path.py:list_topic_sessions]`: `async list_topic_sessions(path_id: str)`. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:set_session_mode]`: `async set_session_mode(path_id: str, session_id: str, body: SetSessionModeRequest)`. Change what a conversation is doing, from the learner's own buttons. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:get_topic_ask_hint]`: `async get_topic_ask_hint(path_id: str, session_id: str='')`. One question the learner could ask here, for the composer placeholder.
- `[deeptutor/api/routers/mastery_path.py:mastery_topic_websocket]`: `async mastery_topic_websocket(ws: WebSocket) -> None`. Subscribe to one living topic with durable revision replay. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:list_all_progress]`: `async list_all_progress()`.
- `[deeptutor/api/routers/mastery_path.py:get_progress]`: `async get_progress(book_id: str)`.
- `[deeptutor/api/routers/mastery_path.py:get_progress_map]`: `async get_progress_map(book_id: str)`. The dashboard view of a path: the gate-decided next step plus a map of every objective's status (new / learning / mastered). The per-type gate lives in ``learning.policy`` so the dashboard and the tutor agree. Imported DeepTutor calls: `learning_policy.map_summary`, `learning_policy.next_objective`, `learning_policy.next_objective(progress, now=moment).to_dict`, `learning_policy.path_display_name`.
- `[deeptutor/api/routers/mastery_path.py:get_progress_board]`: `async get_progress_board(book_id: str)`. The visual learning board: every knowledge point as a card, enriched with its next review time and a deterministic grid position derived from the module order. A read-only projection of the same mastery data the tutor and the map view use. Imported DeepTutor calls: `learning_policy.map_summary`.
- `[deeptutor/api/routers/mastery_path.py:get_objective_report]`: `async get_objective_report(book_id: str, kp_id: str)`. The evidence behind one objective: attempts, schedule, errors, prompts. Imported DeepTutor calls: `LearningStore`, `learning_policy.objective_report`.
- `[deeptutor/api/routers/mastery_path.py:get_progress_events]`: `async get_progress_events(book_id: str, after_revision: int=0)`. Ordered, redacted domain events for reconnect and incremental UI sync. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:get_progress_sessions]`: `async get_progress_sessions(book_id: str)`. Expose the explicit conversation associations for this path. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:init_modules]`: `async init_modules(book_id: str, body: InitModulesRequest)`.
- `[deeptutor/api/routers/mastery_path.py:import_from_book]`: `async import_from_book(book_id: str, body: ImportFromBookRequest)`. Imported DeepTutor calls: `KnowledgePoint`, `KnowledgeType`, `LearningModule`.
- `[deeptutor/api/routers/mastery_path.py:rename_progress]`: `async rename_progress(book_id: str, body: RenamePathRequest)`. Rename a path — the only edit that is the learner's rather than the tutor's. Imported DeepTutor calls: `LearningService`, `LearningStore`, `learning_policy.path_display_name`.
- `[deeptutor/api/routers/mastery_path.py:delete_progress]`: `async delete_progress(book_id: str)`. Imported DeepTutor calls: `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:skip_pending_question]`: `async skip_pending_question(book_id: str)`. Drop an outstanding question the learner can no longer answer. Imported DeepTutor calls: `LearningService`, `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:redo_progress]`: `async redo_progress(book_id: str)`. Imported DeepTutor calls: `LearningService`, `LearningStore`.
- `[deeptutor/api/routers/mastery_path.py:generate_from_notebook]`: `async generate_from_notebook(book_id: str, body: GenerateFromNotebookRequest)`. Imported DeepTutor calls: `KnowledgePoint`, `KnowledgeType`, `LearningModule`, `get_response_language`, `learning_prompts.default_module_name`, `learning_prompts.notebook_generation_prompts`, `parse_json_response`.
- `[deeptutor/api/routers/mastery_path.py:generate_from_reading]`: `async generate_from_reading(book_id: str, body: GenerateFromReadingRequest)`. Create a mastery curriculum from a private reading workspace.

### Local schema / class surface

- `[deeptutor/api/routers/mastery_path.py:KnowledgePointInput]` extends `BaseModel`. Declared fields/default expressions: `id: str \| None = None`; `client_ref: str = ''`; `name: str = Field(..., min_length=1, max_length=200)`; `type: KnowledgeType = KnowledgeType.CONCEPT`; `module_id: str = ''`; `prerequisite_ids: list[str] = Field(default_factory=list)`; `prerequisite_refs: list[str] = Field(default_factory=list)`; `topic_source_ids: list[str] = Field(default_factory=list)`; `topic_source_refs: list[str] = Field(default_factory=list)`.
- `[deeptutor/api/routers/mastery_path.py:ModuleInput]` extends `BaseModel`. Declared fields/default expressions: `id: str \| None = None`; `name: str = Field(..., min_length=1, max_length=200)`; `order: int \| None = None`; `objective: str = Field(default='', max_length=300)`; `pass_threshold: float = 0.7`; `knowledge_points: list[KnowledgePointInput] = Field(default_factory=list)`.
- `[deeptutor/api/routers/mastery_path.py:InitModulesRequest]` extends `BaseModel`. Declared fields/default expressions: `modules: list[ModuleInput]`.
- `[deeptutor/api/routers/mastery_path.py:RenamePathRequest]` extends `BaseModel`. An empty name is a valid request: it restores the derived display name. Declared fields/default expressions: `name: str = ''`.
- `[deeptutor/api/routers/mastery_path.py:ReviewSettingsRequest]` extends `BaseModel`. A per-path recall target; higher values schedule shorter intervals. Declared fields/default expressions: `desired_retention: float = Field(..., ge=0.7, le=0.99, allow_inf_nan=False)`.
- `[deeptutor/api/routers/mastery_path.py:ChapterImport]` extends `BaseModel`. Declared fields/default expressions: `title: str`; `knowledge_points: list[str] = []`.
- `[deeptutor/api/routers/mastery_path.py:ImportFromBookRequest]` extends `BaseModel`. Declared fields/default expressions: `chapters: list[ChapterImport]`.
- `[deeptutor/api/routers/mastery_path.py:TopicSourceRequest]` extends `BaseModel`. Declared fields/default expressions: `id: str = ''`; `client_ref: str = ''`; `kind: TopicSourceKind`; `source_id: str = ''`; `label: str = Field(..., min_length=1, max_length=200)`; `excerpt: str = Field(default='', max_length=8000)`; `available: bool = True`; `metadata: dict = Field(default_factory=dict)`.
- `[deeptutor/api/routers/mastery_path.py:GenerateTopicDraftRequest]` extends `BaseModel`. Declared fields/default expressions: `name: str = Field(..., min_length=1, max_length=120)`; `goal: str = Field(..., min_length=1, max_length=2000)`; `sources: list[TopicSourceRequest] = Field(default_factory=list, max_length=16)`; `must_cover: list[str] = Field(default_factory=list, max_length=40)`.
- `[deeptutor/api/routers/mastery_path.py:ConfirmTopicRequest]` extends `GenerateTopicDraftRequest`. Declared fields/default expressions: `name: str = Field(default='', max_length=120)`; `description: str = Field(default='', max_length=500)`; `emoji: str = Field(default='🧭', max_length=16)`; `modules: list[ModuleInput] = Field(default_factory=list, max_length=MAX_MODULE_LIMIT)`.
- `[deeptutor/api/routers/mastery_path.py:EditTopicMapRequest]` extends `BaseModel`. Declared fields/default expressions: `modules: list[ModuleInput] = Field(..., min_length=1, max_length=MAX_MODULE_LIMIT)`.
- `[deeptutor/api/routers/mastery_path.py:LearnerOverrideRequest]` extends `BaseModel`. Declared fields/default expressions: `mastered: bool`; `note: str = Field(default='', max_length=500)`.
- `[deeptutor/api/routers/mastery_path.py:SetSessionModeRequest]` extends `BaseModel`. Declared fields/default expressions: `mode: str = Field(..., max_length=32)`.
- `[deeptutor/api/routers/mastery_path.py:NotebookRecordInput]` extends `BaseModel`. Declared fields/default expressions: `id: str`; `type: str = 'note'`; `title: str = ''`; `output: str = ''`.
- `[deeptutor/api/routers/mastery_path.py:GenerateFromNotebookRequest]` extends `BaseModel`. Declared fields/default expressions: `notebook_id: str`; `records: list[NotebookRecordInput]`.
- `[deeptutor/api/routers/mastery_path.py:GenerateFromReadingRequest]` extends `BaseModel`. Declared fields/default expressions: `workspace_id: str`; `material_ids: list[str] = Field(default_factory=list, max_length=20)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.app.container`, `deeptutor.capabilities.mastery.mode`, `deeptutor.learning`, `deeptutor.learning.event_hub`, `deeptutor.learning.models`, `deeptutor.learning.navigation`, `deeptutor.learning.objective_relations`, `deeptutor.learning.pending`, `deeptutor.learning.scheduler`, `deeptutor.learning.service`, `deeptutor.learning.storage`, `deeptutor.learning.topic_generation`, `deeptutor.learning.topic_naming`, `deeptutor.multi_user.context`, `deeptutor.reading`, `deeptutor.reading.knowledge_capture`, `deeptutor.services.llm`, `deeptutor.services.mastery_hints`, `deeptutor.services.session`, `deeptutor.services.settings.interface_settings`, `deeptutor.utils.json_parser`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/mastery-paths`, `ws_router` at `/ws`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/mastery_path.py:_validate_book_id]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Invalid book_id')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:_parse_modules]` contains explicit failure outcomes: `HTTPException(status_code=422, detail=f'Invalid knowledge_point data in modules[{i}]: {exc.errors()}')`; `HTTPException(status_code=422, detail=f'Invalid module data in modules[{i}]: {exc.errors()}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:_validate_runnable_modules]` contains explicit failure outcomes: `HTTPException(status_code=status_code, detail='At least one learning module is required')`; `HTTPException(status_code=status_code, detail=f'Module {mod.id!r} must contain at least one knowledge point')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:_cancel_active_learning_turn]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='Active learning turn could not be stopped before changing this path')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:_exclusive_path_mutation]` contains explicit failure outcomes: `HTTPException(status_code=409, detail=f'Mastery path changed activity while the operation was starting; active session: {exc.lease.session_id}')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:_topic_source_aliases]` contains explicit failure outcomes: `ObjectiveRelationError(f'Source reference {alias!r} is ambiguous')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:_topic_payload]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Mastery topic not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:generate_topic_route]` contains explicit failure outcomes: `HTTPException(status_code=502, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:create_topic]` contains explicit failure outcomes: `HTTPException(status_code=422, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:get_review_settings]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Mastery topic not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:update_review_settings]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Mastery topic not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:edit_topic_map]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Mastery topic not found')`; `HTTPException(status_code=422, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:set_learner_override]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:list_topic_sessions]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Mastery topic not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:set_session_mode]` contains explicit failure outcomes: `HTTPException(status_code=422, detail=f"mode must be one of: {', '.join(MODES)}")`; `HTTPException(status_code=409, detail=refusal)`; `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:mastery_topic_websocket]` contains explicit failure outcomes: . Assertions: `subscription is not None`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:get_progress]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Mastery progress not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:get_objective_report]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Progress not found')`; `HTTPException(status_code=404, detail='Objective not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:get_progress_events]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Progress not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:get_progress_sessions]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Progress not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:rename_progress]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Progress not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:delete_progress]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Progress not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:skip_pending_question]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Progress not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:redo_progress]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Progress not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:generate_from_notebook]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='No records provided')`; `HTTPException(status_code=502, detail='LLM returned invalid JSON')`; `HTTPException(status_code=502, detail='LLM returned invalid structure: modules is not a list')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/mastery_path.py:generate_from_reading]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/mastery_path.py:_cancel_active_learning_turn]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(learning_store.get_path_lease, book_id)`; `asyncio.to_thread(learning_store.list_session_ids, book_id)`; `asyncio.to_thread(learning_store.release_path_lease, book_id, turn_id=lease.turn_id)`.
- `[deeptutor/api/routers/mastery_path.py:_exclusive_path_mutation]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.acquire_path_lease, book_id, '__path_api__', operation_id, bind_session=False)`; `asyncio.to_thread(store.release_path_lease, book_id, turn_id=operation_id)`.
- `[deeptutor/api/routers/mastery_path.py:list_topics]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(lambda: [_topic_payload_from_snapshot(*snapshot) for snapshot in store.list_topic_snapshots(status='active')])`.
- `[deeptutor/api/routers/mastery_path.py:list_topic_index]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(lambda: [{'path_id': progress.book_id, 'name': learning_policy.path_display_name(progress), 'emoji': topic.metadata.emoji} for progress, topic, _session_count, _interaction in store.list_topic_snapshots(status='active')])`.
- `[deeptutor/api/routers/mastery_path.py:list_reading_learning_records]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.list_reading_records)`.
- `[deeptutor/api/routers/mastery_path.py:create_topic]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_topic_payload, store, path_id)`; `asyncio.to_thread(service.create_topic, path_id, name=resolved_name, modules=modules, metadata=metadata, sources=sources, relation_refs=_relation_refs(body.modules, modules), source_aliases=source_aliases)`.
- `[deeptutor/api/routers/mastery_path.py:get_topic]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_topic_payload, LearningStore(), path_id)`.
- `[deeptutor/api/routers/mastery_path.py:get_review_settings]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(LearningStore().load, path_id)`.
- `[deeptutor/api/routers/mastery_path.py:update_review_settings]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_topic_payload, LearningStore(), path_id)`; `asyncio.to_thread(LearningStore().exists, path_id)`; `tx.emit('review.settings_changed', {'desired_retention': tx.progress.desired_retention})`; `asyncio.to_thread(store.mutate, path_id, update)`.
- `[deeptutor/api/routers/mastery_path.py:edit_topic_map]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_topic_payload, LearningStore(), path_id)`; `asyncio.to_thread(store.load, path_id)`; `asyncio.to_thread(LearningService(store).replace_modules_for_path, path_id, modules, event_type='topic.map_edited', relation_refs=_relation_refs(body.modules, modules))`.
- `[deeptutor/api/routers/mastery_path.py:set_learner_override]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(LearningService(LearningStore()).set_learner_mastery_override, path_id, kp_id, mastered=body.mastered, note=body.note)`.
- `[deeptutor/api/routers/mastery_path.py:list_topic_sessions]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(learning_store.exists, path_id)`.
- `[deeptutor/api/routers/mastery_path.py:set_session_mode]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.load, path_id)`.
- `[deeptutor/api/routers/mastery_path.py:mastery_topic_websocket]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.create_task(forward(path_id, store))`; `ws.send_json(payload)`; `asyncio.to_thread(store.list_events, path_id, after_revision=cursor)`; `asyncio.to_thread(store.load, path_id)`; `asyncio.to_thread(store.exists, path_id)`.
- `[deeptutor/api/routers/mastery_path.py:list_all_progress]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(service.list_progress)`.
- `[deeptutor/api/routers/mastery_path.py:get_progress]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(service.store.load, book_id)`.
- `[deeptutor/api/routers/mastery_path.py:get_objective_report]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.load_with_learning_evidence, book_id, kp_id, limit=20)`; `asyncio.to_thread(store.list_interactions, book_id)`.
- `[deeptutor/api/routers/mastery_path.py:get_progress_events]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.load, book_id)`; `asyncio.to_thread(store.list_events, book_id, after_revision=max(0, after_revision))`.
- `[deeptutor/api/routers/mastery_path.py:get_progress_sessions]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.list_session_ids, book_id)`; `asyncio.to_thread(store.exists, book_id)`.
- `[deeptutor/api/routers/mastery_path.py:init_modules]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(service.replace_modules_for_path, book_id, modules)`.
- `[deeptutor/api/routers/mastery_path.py:import_from_book]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(service.replace_modules_for_path, book_id, modules)`.
- `[deeptutor/api/routers/mastery_path.py:rename_progress]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.exists, book_id)`; `asyncio.to_thread(LearningService(store).rename_path, book_id, body.name)`.
- `[deeptutor/api/routers/mastery_path.py:delete_progress]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.exists, book_id)`; `asyncio.to_thread(store.delete, book_id)`.
- `[deeptutor/api/routers/mastery_path.py:skip_pending_question]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.exists, book_id)`; `asyncio.to_thread(LearningService(store).abandon_active_question, book_id)`.
- `[deeptutor/api/routers/mastery_path.py:redo_progress]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(store.exists, book_id)`; `asyncio.to_thread(LearningService(store).reset_path, book_id)`.
- `[deeptutor/api/routers/mastery_path.py:generate_from_notebook]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(service.replace_modules_for_path, book_id, modules)`.
- `[deeptutor/api/routers/mastery_path.py:generate_from_reading]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(mastery_source_records, body.workspace_id, material_ids=body.material_ids)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
