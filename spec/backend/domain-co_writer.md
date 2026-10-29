# Co-Writer (`deeptutor/co_writer`)

## Overview

Co-Writer is the AI-assisted Markdown drafting feature. The package has three independent pieces, all consumed by the FastAPI router `deeptutor/api/routers/co_writer.py` (routes under `/documents...`):

1. **Document store** — `CoWriterStorage`, a per-document directory + `manifest.json` file store (the draft itself).
2. **EditAgent** — a `BaseAgent` (`module_name="co_writer"`, `agent_name="edit_agent"`) that rewrites / shortens / expands a text selection, optionally grounded by a RAG knowledge base or web search, plus an "auto-mark" annotation call. It also owns the operation *history* and *tool-call* audit files.
3. **DOCX converter** — pure Markdown <-> DOCX interchange (import/export of Word files) with archive-bomb guards.

Data flow for an edit: router -> `EditAgent.process(text, instruction, action, source, kb_name)` -> optional `gather_context` (`rag_search` or `web_search`, result persisted via `save_tool_call`) -> `stream_llm` -> `clean_thinking_tags` -> `append_history` -> `{edited_text, operation_id}`. PageIndex knowledge bases (`is_pageindex_kb`) bypass the prefetch and read inside the reasoning loop via `read_pageindex_with_agent`.

`prompts/{en,zh}/narrator_agent.yaml` (TTS script styles `style_friendly|academic|concise`, `generate_script_*`, `extract_key_points_*`) ships in the package but **no Python module in `deeptutor/co_writer` reads it**; the config loader mentions a "narrator" agent module name [deeptutor/services/config/loader.py](../../deeptutor/services/config/loader.py). Treat it as a prompt bundle without an in-package consumer.

## Key files

| File | Role |
| --- | --- |
| [deeptutor/co_writer/__init__.py](../../deeptutor/co_writer/__init__.py) | Implementation/exports. |
| [deeptutor/co_writer/docx_converter.py](../../deeptutor/co_writer/docx_converter.py) | Markdown <-> DOCX conversion for Co-Writer interchange. |
| [deeptutor/co_writer/edit_agent.py](../../deeptutor/co_writer/edit_agent.py) | EditAgent - Co-writer editing agent. |
| [deeptutor/co_writer/prompts/en/edit_agent.yaml](../../deeptutor/co_writer/prompts/en/edit_agent.yaml) | Localized prompt resource. |
| [deeptutor/co_writer/prompts/en/narrator_agent.yaml](../../deeptutor/co_writer/prompts/en/narrator_agent.yaml) | Localized prompt resource. |
| [deeptutor/co_writer/prompts/zh/edit_agent.yaml](../../deeptutor/co_writer/prompts/zh/edit_agent.yaml) | Localized prompt resource. |
| [deeptutor/co_writer/prompts/zh/narrator_agent.yaml](../../deeptutor/co_writer/prompts/zh/narrator_agent.yaml) | Localized prompt resource. |
| [deeptutor/co_writer/storage.py](../../deeptutor/co_writer/storage.py) | Co-Writer Document Storage |

## Interface

### Storage [deeptutor/co_writer/storage.py](../../deeptutor/co_writer/storage.py)
- `CoWriterDocument(id, title, content, created_at, updated_at)`; `CoWriterDocumentSummary(id, title, created_at, updated_at, preview)`.
- `CoWriterStorage(path_service=None)`: `docs_root`, `doc_root`, `manifest_path`, `ensure_root`, `ensure_doc_root`, `doc_exists`, `list_doc_ids`, `list_documents() -> list[CoWriterDocumentSummary]`, `create_document(title, content)`, `load_document(doc_id)`, `update_document(doc_id, title, content)`, `delete_document(doc_id) -> bool`.
- `get_co_writer_storage()` — one instance per resolved `workspace_root` (per-user routing).
- Title helpers: `_derive_title` (first `#` heading, fallback `"Untitled draft"`), `_build_preview(limit=160)`.

### EditAgent [deeptutor/co_writer/edit_agent.py](../../deeptutor/co_writer/edit_agent.py)
- `EditAgent(language="en", enabled_tools=None)`; `enabled_tools` defaults to `["rag", "web_search"]`.
- `process(text, instruction, action: "rewrite"|"shorten"|"expand", source: "rag"|"web"|None, kb_name) -> {"edited_text", "operation_id"}`.
- `gather_context(*, source, query, kb_name, operation_id) -> (context, tool_call_file|None)` — returns `("", None)` when the tool is disabled, `kb_name` missing, or the call fails (callers degrade to a plain edit).
- `auto_mark(text) -> {"marked_text", "operation_id"}`.
- Module functions: `ensure_dirs`, `load_history`, `save_history`, `append_history(record)`, `save_tool_call(call_id, tool_type, data) -> path`, `tool_calls_dir`, `get_stats`, `reset_stats`, `print_stats`.
- `operation_id` format `YYYYmmdd_HHMMSS_<6hex>`.

### DOCX [deeptutor/co_writer/docx_converter.py](../../deeptutor/co_writer/docx_converter.py)
- `docx_to_markdown(data: bytes, filename) -> str` — validates magic bytes (`PK\x03\x04` OOXML; legacy OLE `.doc` rejected), runs `_validate_docx_archive`, converts headings/lists (via numbering formats)/tables/hyperlinks/code runs; on python-docx failure falls back to `_plain_ooxml_fallback` (`deeptutor.utils.document_extractor.extract_text_from_bytes`).
- `markdown_to_docx(content, title="") -> bytes` — headings, lists, quotes, fenced code, pipe tables, inline bold/italic/code/strike/links; `title` is ignored.
- Limits: `_DOCX_MAX_MEMBERS=4096`, `_DOCX_MAX_MEMBER_BYTES=20 MiB`, `_DOCX_MAX_TOTAL_UNCOMPRESSED=200 MiB`, `_DOCX_MAX_COMPRESSION_RATIO=200`, `_MAX_MARKDOWN_CHARS=600_000`.

### HTTP surface (consumer, for orientation) [deeptutor/api/routers/co_writer.py](../../deeptutor/api/routers/co_writer.py)
`POST /documents/actions/edit`, `/edit-react`, `/edit-react/stream`, `/automark`; `GET /documents/history`, `/documents/history/{operation_id}`, `/documents/tool-calls/{operation_id}`; document CRUD `GET|POST /documents`, `GET|PUT|DELETE /documents/{doc_id}`; `POST /documents/import/docx`, `POST /documents/export/docx`.

### Exact source anchors

- [deeptutor/co_writer/storage.py:CoWriterDocument] and [deeptutor/co_writer/storage.py:CoWriterDocumentSummary] define full document and listing projection.
- [deeptutor/co_writer/storage.py:CoWriterStorage] owns CRUD; [deeptutor/co_writer/storage.py:get_co_writer_storage] selects the scoped singleton.
- [deeptutor/co_writer/edit_agent.py:EditAgent.process] and [deeptutor/co_writer/edit_agent.py:EditAgent.auto_mark] own edit and annotation calls.
- [deeptutor/co_writer/edit_agent.py:append_history] and [deeptutor/co_writer/edit_agent.py:save_tool_call] own bounded audit artifacts.
- [deeptutor/co_writer/docx_converter.py:docx_to_markdown] and [deeptutor/co_writer/docx_converter.py:markdown_to_docx] own interchange; [deeptutor/co_writer/docx_converter.py:DocxConversionError] is its explicit failure type.

## Depends on / used by

**Depends on**: `deeptutor.agents.base_agent`, `runtime.registry.tool_registry`, `services.{file_io,llm,path_service}`, `services.rag.pipelines.pageindex(.reasoning)`, `tools.rag_tool.rag_search`, `tools.web_search.web_search`, `utils.document_extractor`; third-party `pydantic`, `python-docx` (lazy import via `_docx_module`).

**Used by**: `deeptutor/api/routers/co_writer.py`, `deeptutor/agents/__init__.py`, `deeptutor/learning/topic_materials.py`.

## Invariants

- `python-docx` is imported **lazily** inside `_docx_module()` so importing the API surface does not load the OOXML stack (guarded by `tests/runtime/test_api_import_memory_boundary.py`).
- Storage is single-process: writes go through `atomic_write_text`; a corrupt/invalid manifest yields `None` from `load_document` rather than raising.
- Paths are resolved per call through `get_path_service()` so a per-user `PathService` routes history/tool-calls/documents under the caller's workspace; `get_co_writer_storage()` caches per workspace root.
- History is an audit trail, not a primary store: capped at `_HISTORY_MAX_ENTRIES=200` entries and text clipped at `_HISTORY_TEXT_LIMIT=20_000` chars; written atomically.
- `update_document` keeps the title in sync with the first heading only when the title is empty or `"Untitled draft"` and no explicit title is given.
- `auto_mark` output containing `data-rough-notation` is discarded in favour of the original text (`_readable_automark_output`) — unsupported markup must never reach a Markdown draft.
- RAG / web failures never fail an edit; the edit proceeds without context. `web_search` is synchronous and is run through `asyncio.to_thread`.
- Legacy `.doc` and corrupt/zip-bomb archives raise `DocxConversionError` (never partially converted).

## Side Effects

- Disk under `PathService.get_co_writer_dir()` = `data/user/workspace/co-writer/` (per user): `documents/doc_{id}/manifest.json`, `history.json`, `tool_calls/{operation_id}_{rag|web|pageindex}.json` (written non-atomically with `json.dump`). `delete_document` does `shutil.rmtree`. (`get_co_writer_audio_dir` exists in `PathService` but is not used here.)
- Network: LLM via `BaseAgent.stream_llm`; `rag_search` (local KB retrieval); `web_search` (external provider).
- Process state: module-level `_storages` cache; shared `BaseAgent` stats tracker keyed `"co_writer"`.

## Verification

Documentation review preserved the prior source-grounded notes, repaired the generator class citation, and expanded every eligible file/resource owner. Source/selector/link checks are static; no application tests were run in this pass.

- Run: `pytest tests/api/test_co_writer.py tests/api/routers/test_co_writer_contract.py tests/runtime/test_api_import_memory_boundary.py`
