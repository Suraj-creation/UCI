# API: agent_config

## Overview

Agent Configuration API - Provides agent metadata for data-driven UI.

Transport boundary: 2 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/agent_config.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/agent-config/agents` | `[deeptutor/api/routers/agent_config.py:get_agent_config]` | mount: `require_learning_surface` |
| GET | `/api/agent-config/agents/{agent_type}` | `[deeptutor/api/routers/agent_config.py:get_single_agent_config]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/agent_config.py:get_agent_config]`: `async get_agent_config()`. Get agent UI configuration.
- `[deeptutor/api/routers/agent_config.py:get_single_agent_config]`: `async get_single_agent_config(agent_type: str)`. Get UI configuration for a specific agent.

## Depends on / used by

- Direct DeepTutor imports: None.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/agent-config`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

None: no local raise/assert contract was found; inherited dependencies and called services still apply.

## Side Effects

None explicitly implemented locally beyond framework request/response handling; see called dependency/service implementation for delegated effects.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
