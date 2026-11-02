# API: tools

## Overview

Tools API Router

`list_builtin_tools` retains its async handler interface and delegates the full
synchronous enumeration/payload build to Starlette's worker pool. Constructors,
localized prompt hints, settings/availability reads, deduplication and grant
filtering therefore do not block WebSocket admission on the server event loop.
The worker inherits request context, including the authenticated user and content
workspace. Response fields, ordering, per-tool exception handling, auth
dependencies and fresh-read behavior remain unchanged; this adds no cache.

Transport boundary: 1 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/tools.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/tools` | `[deeptutor/api/routers/tools.py:list_builtin_tools]` | mount: `require_learning_surface`; local policy/scope calls: `capability_tool_owners` |

### Handler contracts

- `[deeptutor/api/routers/tools.py:list_builtin_tools]`: `async list_builtin_tools() -> ToolsListResponse`. Return all built-in tools the chat agent can invoke, plus any coming-soon placeholders for the settings page. Delegates to synchronous `_list_builtin_tools` in the worker pool; imported AVEN calls include `get_enabled_optional_tools`.

### Local schema / class surface

- `[deeptutor/api/routers/tools.py:ToolParameterPayload]` extends `BaseModel`. Declared fields/default expressions: `name: str`; `type: str`; `description: str = ''`; `required: bool = True`; `default: Any = None`; `enum: list[str] \| None = None`.
- `[deeptutor/api/routers/tools.py:ToolAliasPayload]` extends `BaseModel`. Declared fields/default expressions: `name: str`; `description: str = ''`; `input_format: str = ''`; `when_to_use: str = ''`; `phase: str = ''`.
- `[deeptutor/api/routers/tools.py:ToolHintsPayload]` extends `BaseModel`. Declared fields/default expressions: `short_description: str = ''`; `when_to_use: str = ''`; `input_format: str = ''`; `guideline: str = ''`; `note: str = ''`; `phase: str = ''`; `aliases: list[ToolAliasPayload] = []`.
- `[deeptutor/api/routers/tools.py:BuiltinToolPayload]` extends `BaseModel`. Declared fields/default expressions: `name: str`; `description: str`; `description_i18n: dict[Literal['en', 'zh'], str] = {}`; `parameters: list[ToolParameterPayload]`; `hints: dict[Literal['en', 'zh'], ToolHintsPayload]`; `aliases: list[str] = []`; `toggleable: bool = False`; `enabled: bool = True`; `coming_soon: bool = False`; `capability: str \| None = None`; `available: bool = True`; `unavailable_reason: str \| None = None`.
- `[deeptutor/api/routers/tools.py:ToolsListResponse]` extends `BaseModel`. Declared fields/default expressions: `tools: list[BuiltinToolPayload]`; `enabled_optional_tools: list[str]`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.capabilities`, `deeptutor.core.tool_protocol`, `deeptutor.i18n.metadata_i18n`, `deeptutor.multi_user.tool_access`, `deeptutor.services.config`, `deeptutor.services.settings.interface_settings`, `deeptutor.tools.builtin`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/tools`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

None: no local raise/assert contract was found; inherited dependencies and called services still apply.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- `tests/api/test_tools_router.py` holds a fake tool's prompt-hint read while a
  WebSocket opens on the same TestClient portal. It checks admission before the
  read is released, worker execution, user/workspace context propagation and the
  returned localized payload, settings and availability fields.
- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
