# Testing switches (`deeptutor/testing`)

## Overview

Test-only runtime switches. Nothing in this package is active unless explicitly enabled by environment variable. Design: [spec/egm/design_draft.md](../egm/design_draft.md) TP14.

## Key files

| File | Role |
| --- | --- |
| [deeptutor/testing/__init__.py](../../deeptutor/testing/__init__.py) | Package marker. |
| [deeptutor/testing/turn_fixture.py](../../deeptutor/testing/turn_fixture.py) | Deterministic scripted model for browser end-to-end tests. |

## Interface

- `ENV_VAR = "DEEPTUTOR_TURN_E2E_FIXTURE"`; `is_enabled() -> bool` is true only for the exact value `"1"`.
- `require_safe_environment() -> None` raises `RuntimeError` unless `DEEPTUTOR_HOME` is set and resolves inside the system temp directory.
- `refuse_unsafe_bind(host: str) -> None` raises `SystemExit` when enabled and `host` is not loopback (`127.0.0.1`, `localhost`, `::1`).
- `select_script(messages) -> str` picks a script by the `[[e2e:<name>]]` marker in the latest user message; otherwise `default`.
- `SCRIPTS: dict[str, tuple[text, delay_s]]` holds `lesson-recursion`, `direct`, `slow` and `default`.
- `build_client() -> ScriptedClient`. `ScriptedClient.chat.completions.create(**kwargs)` streams 40-character chunks with the script's delay, a final `finish_reason="stop"`, then a usage-only chunk. Non-streaming calls return one message. It has an awaitable `close()`.

## Depends on / used by

Standard library only. Callers:
- `deeptutor/runtime/agentic/client.py:build_openai_client` (seam);
- `deeptutor/services/session/turns/title_service.py` (title fallback);
- `deeptutor_cli/main.py:serve`, `deeptutor/api/run_server.py:main` and `deeptutor/runtime/launcher.py:start` (bind guard).

## Invariants

- Off by default. Any value other than exactly `"1"` is off, and no caller imports anything heavier than this module.
- Fixture mode never serves beyond loopback and never runs against a non-temporary data home.

## Verification

`tests/testing/test_turn_fixture.py`; the `lesson-journeys` Playwright project through `web/scripts/e2e-fixture-stack.mjs`.
