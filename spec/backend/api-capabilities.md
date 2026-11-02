# API: capabilities

## Overview

What this deployment's capability registry actually resolved at boot.

Transport boundary: 1 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Registry response projection

`[deeptutor/api/routers/capabilities.py:list_registered_capabilities]` returns `{capabilities: [{id, kind, available, manifest, config_schema}]}` sorted by id. `available` is unconditionally true for these resolved registry entries; it is not a provider/optional-dependency readiness probe. The manifest projection removes request_schema and kind; config_schema is the request_schema or an empty object. This differs from the SDK availability probe that checks the optional Manim import for math_animator.

## Key files

- `deeptutor/api/routers/capabilities.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/capabilities/registered` | `[deeptutor/api/routers/capabilities.py:list_registered_capabilities]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/capabilities.py:list_registered_capabilities]`: `list_registered_capabilities() -> dict[str, list[dict[str, object]]]`. The synchronous handler runs in FastAPI's worker pool because registry/plugin discovery reads installed-package metadata. Discovery must not block the event loop that accepts turn WebSockets and serves health requests. The descriptor payload and authorization are unchanged.

## Depends on / used by

- Direct AVEN imports: `deeptutor.runtime.registry.capability_registry`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/capabilities`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

None: no local raise/assert contract was found; inherited dependencies and called services still apply.

## Side Effects

None explicitly implemented locally beyond framework request/response handling; see called dependency/service implementation for delegated effects.

## Verification

- `tests/api/test_capabilities_router.py` holds package discovery pending while opening a WebSocket on the same application. The socket must be accepted before discovery is released. Existing cases retain sorted built-in/plugin descriptors and schema projection.

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
