# API: co_writer

## Overview

Transport boundary: 14 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/co_writer.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| POST | `/api/documents/actions/edit` | `[deeptutor/api/routers/co_writer.py:edit_text]` | mount: `require_learning_surface`; local policy/scope calls: `PermissionError`, `has_capability_access`, `redacted_model_access` |
| POST | `/api/documents/actions/edit-react` | `[deeptutor/api/routers/co_writer.py:edit_text_react]` | mount: `require_learning_surface`; local policy/scope calls: `PermissionError`, `has_capability_access`, `redacted_model_access` |
| POST | `/api/documents/actions/edit-react/stream` | `[deeptutor/api/routers/co_writer.py:edit_text_react_stream]` | mount: `require_learning_surface`; local policy/scope calls: `PermissionError`, `has_capability_access`, `redacted_model_access` |
| POST | `/api/documents/actions/automark` | `[deeptutor/api/routers/co_writer.py:auto_mark_text]` | mount: `require_learning_surface`; local policy/scope calls: `PermissionError`, `has_capability_access`, `redacted_model_access` |
| GET | `/api/documents/history` | `[deeptutor/api/routers/co_writer.py:get_history]` | mount: `require_learning_surface` |
| GET | `/api/documents/history/{operation_id}` | `[deeptutor/api/routers/co_writer.py:get_operation]` | mount: `require_learning_surface` |
| GET | `/api/documents/tool-calls/{operation_id}` | `[deeptutor/api/routers/co_writer.py:get_tool_call]` | mount: `require_learning_surface` |
| GET | `/api/documents` | `[deeptutor/api/routers/co_writer.py:list_documents]` | mount: `require_learning_surface` |
| POST | `/api/documents` | `[deeptutor/api/routers/co_writer.py:create_document]` | mount: `require_learning_surface` |
| POST | `/api/documents/import/docx` | `[deeptutor/api/routers/co_writer.py:import_docx]` | mount: `require_learning_surface` |
| POST | `/api/documents/export/docx` | `[deeptutor/api/routers/co_writer.py:export_docx]` | mount: `require_learning_surface` |
| GET | `/api/documents/{doc_id}` | `[deeptutor/api/routers/co_writer.py:get_document]` | mount: `require_learning_surface` |
| PUT | `/api/documents/{doc_id}` | `[deeptutor/api/routers/co_writer.py:update_document]` | mount: `require_learning_surface` |
| DELETE | `/api/documents/{doc_id}` | `[deeptutor/api/routers/co_writer.py:delete_document]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/co_writer.py:edit_text]`: `async edit_text(request: EditRequest)`.
- `[deeptutor/api/routers/co_writer.py:edit_text_react]`: `async edit_text_react(request: ReactEditRequest)`.
- `[deeptutor/api/routers/co_writer.py:edit_text_react_stream]`: `async edit_text_react_stream(request: ReactEditRequest)`.
- `[deeptutor/api/routers/co_writer.py:auto_mark_text]`: `async auto_mark_text(request: AutoMarkRequest)`. AI auto-mark text
- `[deeptutor/api/routers/co_writer.py:get_history]`: `async get_history()`. Get all operation history
- `[deeptutor/api/routers/co_writer.py:get_operation]`: `async get_operation(operation_id: str)`. Get single operation details
- `[deeptutor/api/routers/co_writer.py:get_tool_call]`: `async get_tool_call(operation_id: str)`. Get tool call details
- `[deeptutor/api/routers/co_writer.py:list_documents]`: `async list_documents() -> dict[str, list[DocumentSummaryResponse]]`. List all Co-Writer documents (summary view, sorted by recency). Imported DeepTutor calls: `get_co_writer_storage`.
- `[deeptutor/api/routers/co_writer.py:create_document]`: `async create_document(request: CreateDocumentRequest) -> DocumentResponse`. Create a new Co-Writer document. Imported DeepTutor calls: `get_co_writer_storage`.
- `[deeptutor/api/routers/co_writer.py:import_docx]`: `async import_docx(file: UploadFile=File(...)) -> DocumentResponse`. Imported DeepTutor calls: `get_co_writer_storage`.
- `[deeptutor/api/routers/co_writer.py:export_docx]`: `async export_docx(request: ExportDocxRequest) -> Response`.
- `[deeptutor/api/routers/co_writer.py:get_document]`: `async get_document(doc_id: str) -> DocumentResponse`. Get a single Co-Writer document by id. Imported DeepTutor calls: `get_co_writer_storage`.
- `[deeptutor/api/routers/co_writer.py:update_document]`: `async update_document(doc_id: str, request: UpdateDocumentRequest) -> DocumentResponse`. Update a Co-Writer document (title and/or content). Imported DeepTutor calls: `get_co_writer_storage`.
- `[deeptutor/api/routers/co_writer.py:delete_document]`: `async delete_document(doc_id: str) -> dict[str, bool]`. Delete a Co-Writer document. Imported DeepTutor calls: `get_co_writer_storage`.

### Local schema / class surface

- `[deeptutor/api/routers/co_writer.py:LLMSelectionPayload]` extends `BaseModel`. Declared fields/default expressions: `model_config = ConfigDict(extra='forbid')`; `profile_id: str`; `model_id: str`; `reasoning_effort: str \| None = None`.
- `[deeptutor/api/routers/co_writer.py:EditRequest]` extends `BaseModel`. Declared fields/default expressions: `text: str = Field(max_length=_MAX_DOC_CHARS)`; `instruction: str = Field(max_length=_MAX_INSTRUCTION_CHARS)`; `action: Literal['rewrite', 'shorten', 'expand'] = 'rewrite'`; `source: Literal['rag', 'web'] \| None = None`; `kb_name: str \| None = None`; `llm_selection: LLMSelectionPayload \| None = None`.
- `[deeptutor/api/routers/co_writer.py:EditResponse]` extends `BaseModel`. Declared fields/default expressions: `edited_text: str`; `operation_id: str`.
- `[deeptutor/api/routers/co_writer.py:ReactEditRequest]` extends `BaseModel`. Declared fields/default expressions: `selected_text: str = Field(max_length=_MAX_SELECTION_CHARS)`; `instruction: str = Field(default='', max_length=_MAX_INSTRUCTION_CHARS)`; `mode: Literal['rewrite', 'shorten', 'expand', 'none'] = 'rewrite'`; `tools: list[Literal['rag', 'web']] = []`; `kb_name: str \| None = None`; `llm_selection: LLMSelectionPayload \| None = None`.
- `[deeptutor/api/routers/co_writer.py:ReactEditResponse]` extends `BaseModel`. Declared fields/default expressions: `edited_text: str`; `operation_id: str`; `tools_used: list[str] = []`.
- `[deeptutor/api/routers/co_writer.py:AutoMarkRequest]` extends `BaseModel`. Declared fields/default expressions: `text: str = Field(max_length=_MAX_DOC_CHARS)`; `llm_selection: LLMSelectionPayload \| None = None`.
- `[deeptutor/api/routers/co_writer.py:AutoMarkResponse]` extends `BaseModel`. Declared fields/default expressions: `marked_text: str`; `operation_id: str`.
- `[deeptutor/api/routers/co_writer.py:CreateDocumentRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str \| None = None`; `content: str = ''`.
- `[deeptutor/api/routers/co_writer.py:UpdateDocumentRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str \| None = None`; `content: str \| None = None`.
- `[deeptutor/api/routers/co_writer.py:DocumentResponse]` extends `BaseModel`. Declared fields/default expressions: `id: str`; `title: str`; `content: str`; `created_at: float`; `updated_at: float`. Methods: `from_model(cls, doc: CoWriterDocument) -> 'DocumentResponse'`.
- `[deeptutor/api/routers/co_writer.py:DocumentSummaryResponse]` extends `BaseModel`. Declared fields/default expressions: `id: str`; `title: str`; `created_at: float`; `updated_at: float`; `preview: str = ''`. Methods: `from_summary(cls, summary: CoWriterDocumentSummary) -> 'DocumentSummaryResponse'`.
- `[deeptutor/api/routers/co_writer.py:ExportDocxRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str = ''`; `content: str = Field(default='', max_length=_MAX_DOC_CHARS)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.co_writer.docx_converter`, `deeptutor.co_writer.edit_agent`, `deeptutor.co_writer.storage`, `deeptutor.multi_user.context`, `deeptutor.multi_user.model_access`, `deeptutor.multi_user.personal_models`, `deeptutor.runtime.stream_bus`, `deeptutor.services.config`, `deeptutor.services.llm`, `deeptutor.services.model_selection`, `deeptutor.services.model_selection.runtime`, `deeptutor.services.rag.pipelines.pageindex`, `deeptutor.services.rag.pipelines.pageindex.reasoning`, `deeptutor.services.settings.interface_settings`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/co_writer.py:_validated_llm_selection]` contains explicit failure outcomes: `HTTPException(status_code=403, detail=str(exc))`; `HTTPException(status_code=422, detail=str(exc))`; `PermissionError('No LLM model is assigned to your account. Please contact an administrator.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:_prepare_react_edit_request]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=detail)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:edit_text]` contains explicit failure outcomes: `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:edit_text_react]` contains explicit failure outcomes: `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:auto_mark_text]` contains explicit failure outcomes: `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:get_history]` contains explicit failure outcomes: `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:get_operation]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Operation not found')`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:get_tool_call]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Tool call not found')`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:_validate_doc_id]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Document not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:list_documents]` contains explicit failure outcomes: `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:create_document]` contains explicit failure outcomes: `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:import_docx]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='The upload has no filename.')`; `HTTPException(status_code=400, detail='Legacy .doc files are not supported yet. Please save the document as .docx and try again.')`; `HTTPException(status_code=400, detail='Only .docx files can be imported.')`; `HTTPException(status_code=400, detail=f'{filename} is empty.')`; `HTTPException(status_code=400, detail=f'{filename} exceeds the {_MAX_DOCX_UPLOAD_BYTES // (1024 * 1024)} MB limit.')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:export_docx]` contains explicit failure outcomes: `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:get_document]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Document not found')`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:update_document]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Document not found')`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/co_writer.py:delete_document]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Document not found')`; `HTTPException(status_code=500, detail=str(e))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/co_writer.py:_stream_react_edit]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.create_task(_run())`.
- `[deeptutor/api/routers/co_writer.py:edit_text_react_stream]` contains these I/O/task/response-producing calls on its execution branches: `StreamingResponse(_stream_react_edit(request, llm_selection=llm_selection), media_type='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})`.
- `[deeptutor/api/routers/co_writer.py:import_docx]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(docx_to_markdown, data, filename)`.
- `[deeptutor/api/routers/co_writer.py:export_docx]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(markdown_to_docx, request.content, request.title)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
