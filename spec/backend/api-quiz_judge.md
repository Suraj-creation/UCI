# API: quiz_judge

## Overview

AI judge WebSocket — grades a learner's quiz answer.

Transport boundary: 1 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/quiz_judge.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| WEBSOCKET | `/ws/questions/judge` | `[deeptutor/api/routers/quiz_judge.py:websocket_quiz_judge]` | local policy/scope calls: `ws_require_auth` |

### Handler contracts

- `[deeptutor/api/routers/quiz_judge.py:websocket_quiz_judge]`: `async websocket_quiz_judge(websocket: WebSocket)`. Stream an AI judgment for a single quiz answer. Imported DeepTutor calls: `format_exception_message`, `get_response_language`, `llm_stream`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.api.routers.auth`, `deeptutor.multi_user.context`, `deeptutor.services.config`, `deeptutor.services.llm`, `deeptutor.services.llm.capabilities`, `deeptutor.services.settings.interface_settings`, `deeptutor.services.storage`, `deeptutor.utils.error_utils`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/ws`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

None: no local raise/assert contract was found; inherited dependencies and called services still apply.

## Side Effects

- `[deeptutor/api/routers/quiz_judge.py:websocket_quiz_judge]` contains these I/O/task/response-producing calls on its execution branches: `websocket.send_json(payload)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
