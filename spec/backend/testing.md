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
- `receipt-line` (living document, milestone 2, criteria 6 and 7): replies `The fixture saw a receipt line.` when a system message contains `RECEIPT_LINE_PHRASE` (`"from your last answer was not seen"`, equal to `deeptutor.capabilities.reading.receipt_lines.SEEN_PHRASE`, kept equal by a test), otherwise `The fixture saw no receipt line.` The user's own message never counts. The constant is a string, so the fixture still imports nothing heavier than itself.
- Source scripts (living document, milestone 3, slice S0): `reader-d1-panel`, `reader-d1-peek`, `reader-d2-panel`, `reader-d2-peek` and `reader-d2-bare` in `READER_SCRIPTS` are one `reader_goto` that names its `document` (`d1` the memory textbook, `d2` the probability notes, by attachment order), page, a quote that is a sentence of that document only, and `focused` or `peek`. Their final texts cite `[d1 p.2]` or `[d2 p.3]` (`reader-d2-bare`: `[p.3]`, the form today's chat links). The `document` argument is passed whether or not the tools read it, which is what measures the baseline.
- `sources-echo` (same milestone): replies `sources: d1=<title>,d2=<title>; excluded: <handles>; default: <handle>; open: <file>@<locator>; document: <file>`, each `none` when absent. It reads only the messages the model is given: cards and the excluded line from the system messages (a token `dN · «title»`; a line that says "excluded" names excluded handles), `document` from the "Open document" facts, `default` the card whose title is that file, `open` the file with the viewport locator when the latest user message carries one (the client sent a document and page with the turn). A single-source turn names no sources. A user's own words and replayed history never count. (The contract's "open: material_id" is the file name here: the metadata is out of the fixture's reach.)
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
