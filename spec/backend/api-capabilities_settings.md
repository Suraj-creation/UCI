# API: capabilities_settings

## Overview

Capabilities settings endpoint.

Transport boundary: 2 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/capabilities_settings.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/capabilities/settings` | `[deeptutor/api/routers/capabilities_settings.py:get_capabilities_settings_endpoint]` | mount: `require_learning_surface` |
| PUT | `/api/capabilities/settings` | `[deeptutor/api/routers/capabilities_settings.py:put_capabilities_settings]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/capabilities_settings.py:get_capabilities_settings_endpoint]`: `async get_capabilities_settings_endpoint() -> dict[str, Any]`.
- `[deeptutor/api/routers/capabilities_settings.py:put_capabilities_settings]`: `async put_capabilities_settings(payload: dict[str, Any]) -> dict[str, Any]`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.services.config.capabilities_settings`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/capabilities`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

None: no local raise/assert contract was found; inherited dependencies and called services still apply.

## Side Effects

None explicitly implemented locally beyond framework request/response handling; see called dependency/service implementation for delegated effects.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
