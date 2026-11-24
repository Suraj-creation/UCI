# API application, lifecycle and server

## Overview

`deeptutor.api.main` constructs the FastAPI adapter and mounts the [complete route inventory](api-index.md). Importing it is effectful: runtime settings are ensured/exported, logging is configured, and user directories are initialized before router imports. This documentation pass does not import the application. `[deeptutor/api/main.py:app]` disables automatic trailing-slash redirects and installs the lifespan below.

## Key files

- `deeptutor/api/__init__.py` — empty package marker.
- `deeptutor/api/main.py` — application, middleware, mounts, lifespan and health handlers.
- `deeptutor/api/run_server.py` — executable Uvicorn entry point.
- `deeptutor/api/security_guard.py` — optional guard configuration/installation.
- `deeptutor/api/routers/__init__.py` — router package marker; handlers are owned by their individual contracts.

## Interface

- `[deeptutor/api/main.py:app]`: FastAPI title `AVEN API`, API version `1.0.0`, `redirect_slashes=False`, `lifespan=lifespan`.
- `[deeptutor/api/main.py:validate_tool_consistency]`: compare every capability manifest's `tools_used` with the registered tool names and raise on drift or loader failure.
- `[deeptutor/api/main.py:_build_cors_settings]`: localhost/frontend-port origins plus normalized configured origins; auth-enabled mode uses explicit origins, disabled mode permits HTTP(S) origins through its regex.
- `[deeptutor/api/main.py:json_error_boundary]`: catch uncaught HTTP exceptions from the downstream stack and return JSON 500 `{detail,type}`.
- `[deeptutor/api/main.py:selective_access_log]`: log responses whose status is not 200; replace unauthorized Invidious callback responses with a no-store 303 to the reading account result.
- `[deeptutor/api/main.py:root]`: `GET /` returns the welcome message.
- `[deeptutor/api/main.py:health_live]`: `GET /health/live` returns alive.
- `[deeptutor/api/main.py:health_ready]`: `GET /health/ready` returns 503 until ready and a healthy coordinator/container exist; otherwise returns ready.
- `[deeptutor/api/run_server.py:main]`: resolve runtime home/ports/workers and start `deeptutor.api.main:app`; development reload is opt-in and incompatible with multiple workers.
- `[deeptutor/api/security_guard.py:load_guard_settings]`, `[deeptutor/api/security_guard.py:build_security_config]`, `[deeptutor/api/security_guard.py:install_security_guard]`: return effective settings, translate to guard config, and install only when enabled. Enabled-with-missing-package is an error with an installation hint.

### Startup and shutdown sequence

The source of every step is `[deeptutor/api/main.py:lifespan]`; order matters. A local try/except around one step is not a global startup rollback.

| Order | Startup operation | Failure policy |
| --- | --- | --- |
| 1 | Mark not ready; validate manifest tool consistency | Propagates |
| 2 | Resolve/reuse `application_container`; await start | Propagates |
| 3 | Install knowledge progress/task event ports | Propagates |
| 4 | Run legacy-chat/workspace-preference startup migrations and log summaries | Propagates |
| 5 | Reconcile linked assessments | Exception logged, continue |
| 6 | Initialize LLM client | Warning, continue |
| 7 | Start EventBus | Warning, continue |
| 8 | Define Partner/cron/GitHub/web-source start/stop callbacks and background command dispatcher | Dispatcher handles cron reload, Partner start/stop/reload, rejects unknown kinds |
| 9 | Install cron change notifier that submits coordinator background commands | Exception logged, continue |
| 10 | Construct/start BackgroundLeaderSupervisor with recovery and control callbacks | Propagates |
| 11 | Ping configured PocketBase | Warning, continue |
| 12 | Migrate legacy memory Markdown/v1 files and Partner surface | Warning, continue |
| 13 | Set ready true; yield serving lifetime | Serving boundary |

On normal post-yield shutdown: mark not ready; remove progress ports; close background supervisor; close application container; shut down MCP manager; close pooled LLM provider clients; close agentic client pool; stop EventBus. Close operations after port removal have individual warning-and-continue guards. A pre-yield exception does not run this normal post-yield block automatically.

### Middleware and screening

`[deeptutor/api/main.py:app]` adds WorkspaceActivityMiddleware, JSON error boundary, optional guard, selective access log and finally CORS; later-added middleware wraps earlier additions. CORS remains outside error/screening responses. `[deeptutor/api/main.py:_SuppressWsNoise]` filters Uvicorn open/closed chatter.

`[deeptutor/api/security_guard.py:build_security_config]` disables guard Redis, guard CORS/security-header ownership, body scanning and agent functionality; it excludes `ssrf` detection. Screening is process-local and opt-in. Authentication remains the route dependencies/handlers documented in the index.

## Depends on / used by

- Imports application container, configuration/settings, path service, logging, workspace activity, knowledge progress adapters, identity guards and every mounted router.
- The CLI serve path, runtime launcher and container supervisor start the API through this module. Utilities and schema exports have separate [contracts](api-contracts.md) and [progress contracts](api-utils.md).

## Invariants

- `[deeptutor/api/main.py:validate_tool_consistency]` refuses startup when a manifest references unregistered tools.
- `[deeptutor/api/main.py:health_ready]` requires both readiness state and coordinator health; liveness does not substitute for readiness.
- `[deeptutor/api/run_server.py:main]` rejects reload with `backend_workers > 1`; it disables Uvicorn proxy-header trust, configures policy-derived WebSocket size/keep-alive, and uses Windows Proactor event-loop policy for subprocess support. With `DEEPTUTOR_TURN_E2E_FIXTURE=1` it refuses to start, because it binds `0.0.0.0` ([testing](testing.md)).
- `[deeptutor/api/main.py:app]` mounts public UI settings before the gated settings router. Router registration order and HTTP-versus-WebSocket auth differences are preserved in the route inventory.
- `[deeptutor/api/security_guard.py:install_security_guard]` does not import/install optional guard middleware when disabled.

## Side Effects

- Import-time settings file/directory creation, process-environment exports, logger/filter/handler installation and singleton resolution in `[deeptutor/api/main.py:app]`'s module initialization.
- Lifecycle migrations can rewrite/archive data; provider warmup/PocketBase/MCP/background services can use network, processes, tasks and persistence. The application container/coordinator owns durable turn execution; closing a WebSocket subscription is separate from cancelling a turn.
- `[deeptutor/api/run_server.py:main]` changes working directory, runtime mode/logging and starts listening Uvicorn processes. Its module configures stdout/stderr buffering and Windows loop policy.

## Verification

Static source review reconciled all 54 router mounts and 686 explicit registrations without app imports. Startup steps, local catch behavior and normal shutdown were read in source. Suggested application checks (not run): `python -m pytest tests/api tests/app tests/runtime` and `lint-imports` from repository root. Runtime startup/provider/network readiness is not asserted by this documentation pass.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

`deeptutor/api/main.py` includes the additive responsibilities router and creates per-app StreamRegistry. The existing application container starts the independent lifecycle owner; teardown marks readiness false, closes streams and awaits owner close. Startup failure also closes streams and awaits container cleanup, including acquired native owner lifetime. Network/SSE cancellation does not unlock unfinished canonical work. Actual startup-failure and ASGI 2.3/2.4 disconnect tests plus whole-process Windows restart/exit evidence appear in [results](../egm/persistent-personal-agent/implementation/slice_01_results.md); [API owner](api-responsibilities.md).

`deeptutor/api/run_server.py` refuses inspection/evaluation startup with reload or multiple backend workers before Uvicorn launch. The native source checks and topology admission also remain enforced in the owner; launcher refusal is not a substitute for owner qualification.


## Slice 2 implementation delta — 2026-11-15

The preceding text and the Slice 1 delta remain unchanged. This dated addition describes the planner-worker listener lifecycle; the independent implementation review and results record are still being completed.

`deeptutor/api/main.py` starts the private worker listener inside `_running_application`, immediately after `application_container.start()` and only when `responsibility_owner.handoff_enabled` (a version 2 store). The listener is held on `app.state.responsibility_worker_listener`. A bind failure (`handoff_listener_port_unavailable`) raises, so startup fails closed through the existing failure path, which closes the listener, the streams and the container. Shutdown order is: readiness false, listener close (bounded by `queue_wait_ms`), `streams.close()`, then `owner.close()`; a startup failure closes the listener before `application_container.close()`. A version 1 or disabled store starts no listener. The listener is a separate ASGI application, never mounted on the public app and not part of the route surface. [Listener contract](api-responsibilities.md), [workers](core-workers.md).
