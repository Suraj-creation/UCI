# API: question

## Overview

Transport boundary: 2 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/question.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| WEBSOCKET | `/ws/questions/mimic` | `[deeptutor/api/routers/question.py:websocket_mimic_generate]` | local policy/scope calls: `ws_require_auth` |
| WEBSOCKET | `/ws/questions/generate` | `[deeptutor/api/routers/question.py:websocket_question_generate]` | local policy/scope calls: `ws_require_auth` |

### Handler contracts

- `[deeptutor/api/routers/question.py:websocket_mimic_generate]`: `async websocket_mimic_generate(websocket: WebSocket)`. WebSocket endpoint for mimic exam paper question generation. Imported DeepTutor calls: `DocumentValidator.validate_file`, `DocumentValidator.validate_upload_safety`, `ProcessLogEvent`, `bind_log_context`, `capture_process_logs`, `current_log_context`, `format_exception_message`.
- `[deeptutor/api/routers/question.py:websocket_question_generate]`: `async websocket_question_generate(websocket: WebSocket)`. Imported DeepTutor calls: `TaskIDManager.get_instance`, `bind_log_context`, `capture_process_logs`, `format_exception_message`, `get_path_service`, `get_response_language`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.agents.question`, `deeptutor.api.routers.auth`, `deeptutor.api.utils.task_id_manager`, `deeptutor.logging`, `deeptutor.multi_user.context`, `deeptutor.services.config`, `deeptutor.services.llm.config`, `deeptutor.services.path_service`, `deeptutor.services.settings.interface_settings`, `deeptutor.tools.question`, `deeptutor.utils.document_validator`, `deeptutor.utils.error_utils`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/question`, `ws_router` at `/ws/questions`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

None: no local raise/assert contract was found; inherited dependencies and called services still apply.

## Side Effects

- `[deeptutor/api/routers/question.py:websocket_mimic_generate]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.create_task(log_pusher())`; `websocket.send_json({'type': 'status', 'stage': 'init', 'content': 'Initializing...'})`; `batch_dir.mkdir(parents=True, exist_ok=True)`; `websocket.send_json({'type': 'status', 'stage': 'processing', 'content': 'Executing question generation workflow...'})`; `websocket.send_json({'type': 'status', 'stage': 'upload', 'content': f'Saving PDF: {safe_name}'})`; `websocket.send_json({'type': 'status', 'stage': 'parsing', 'content': 'Parsing PDF exam paper (MinerU)...'})`; `websocket.send_json({'type': 'error', 'content': error_msg})`; `websocket.send_json(entry)`; `websocket.send_json({'type': 'error', 'content': 'PDF data is required for upload mode'})`; `pdf_path.unlink(missing_ok=True)`; `websocket.send_json({'type': 'error', 'content': f'Unknown mode: {mode}'})`; `websocket.send_json(message)`; `websocket.send_json({'type': 'complete'})`; `websocket.send_json({'type': 'error', 'content': f'Invalid base64 PDF data: {e}'})`; `websocket.send_json({'type': 'error', 'content': str(e)})`; `websocket.send_json({'type': 'error', 'content': 'paper_path is required for parsed mode'})`.
- `[deeptutor/api/routers/question.py:websocket_question_generate]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.create_task(log_pusher())`; `websocket.send_json({'type': 'task_id', 'task_id': task_id})`; `websocket.send_json({'type': 'error', 'content': 'Requirement is required'})`; `websocket.send_json(entry)`; `websocket.send_json({'type': 'error', 'content': error_msg})`; `websocket.send_json({'type': 'status', 'content': 'started'})`; `websocket.send_json({'type': 'batch_summary', 'requested': count, 'completed': batch_result.get('completed', 0), 'failed': batch_result.get('failed', 0)})`; `websocket.send_json({'type': 'complete'})`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
