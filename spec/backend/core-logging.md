# Logging adapters and usage statistics

## Overview

Logging centralizes console/file formatting, adapter behavior and request statistics. The nested adapters and stats modules remain owned here, including per-module aggregations and compatibility helpers.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/logging/__init__.py](../../deeptutor/logging/__init__.py) | AVEN Logging 2.0: stdlib core plus structured process-log events. |
| [deeptutor/logging/adapters/__init__.py](../../deeptutor/logging/adapters/__init__.py) | Log Adapters |
| [deeptutor/logging/adapters/llamaindex.py](../../deeptutor/logging/adapters/llamaindex.py) | Scoped LlamaIndex stdlib logging configuration. |
| [deeptutor/logging/config.py](../../deeptutor/logging/config.py) | Logging configuration loaded from runtime settings. |
| [deeptutor/logging/configure.py](../../deeptutor/logging/configure.py) | AVEN logging bootstrap. |
| [deeptutor/logging/context.py](../../deeptutor/logging/context.py) | Request-scoped logging context. |
| [deeptutor/logging/events.py](../../deeptutor/logging/events.py) | Allow-listed structured fields per named event (`EVENT_FIELDS`, `event_fields`). |
| [deeptutor/logging/formatters.py](../../deeptutor/logging/formatters.py) | Formatters for AVEN's stdlib logging pipeline. |
| [deeptutor/logging/loguru_bridge.py](../../deeptutor/logging/loguru_bridge.py) | Bridge optional loguru records into stdlib logging. |
| [deeptutor/logging/process_stream.py](../../deeptutor/logging/process_stream.py) | Process-log event capture for user-visible operational logs. |
| [deeptutor/logging/stats/__init__.py](../../deeptutor/logging/stats/__init__.py) | Statistics Tracking |
| [deeptutor/logging/stats/llm_stats.py](../../deeptutor/logging/stats/llm_stats.py) | LLM Stats Tracker |

## Interface

- `class LlamaIndexLogForwarder(logging.Handler)` [deeptutor/logging/adapters/llamaindex.py:LlamaIndexLogForwarder] — Forward selected LlamaIndex records into a AVEN logger.
- `LlamaIndexLogContext(logger_name: str | None=None, scene: str='llamaindex', min_level: str='INFO') -> Iterator[None]` [deeptutor/logging/adapters/llamaindex.py:LlamaIndexLogContext] — Forward noisy LlamaIndex records to a named stdlib logger while in scope.
- `class LoggingConfig()` [deeptutor/logging/config.py:LoggingConfig].
- `get_default_log_dir() -> Path` [deeptutor/logging/config.py:get_default_log_dir].
- `load_logging_config() -> LoggingConfig` [deeptutor/logging/config.py:load_logging_config] — Loads the logging mapping through services.config.load_config_with_main("main.yaml"); that service owns compatibility filename/settings resolution.
- `get_global_log_level() -> str` [deeptutor/logging/config.py:get_global_log_level].
- `configure_logging(force: bool=False, *, console_stream: TextIO | None=None) -> LoggingConfig` [deeptutor/logging/configure.py:configure_logging] — Configure stdlib logging once for the whole process.
- `current_log_context() -> dict[str, Any]` [deeptutor/logging/context.py:current_log_context] — Return a copy of the active logging context.
- `bind_log_context(**fields: Any) -> Iterator[dict[str, Any]]` [deeptutor/logging/context.py:bind_log_context] — Temporarily bind structured fields to all log records in this context.
- `class ContextFilter(logging.Filter)` [deeptutor/logging/formatters.py:ContextFilter] — Attach contextvars and explicit record fields to each LogRecord.
- `class JsonlFormatter(logging.Formatter)` [deeptutor/logging/formatters.py:JsonlFormatter] — One structured JSON object per line.
- `class ConsoleFormatter(logging.Formatter)` [deeptutor/logging/formatters.py:ConsoleFormatter] — Small human-readable formatter for local development.
- `install_loguru_bridge(level: int=logging.DEBUG) -> bool` [deeptutor/logging/loguru_bridge.py:install_loguru_bridge] — Forward loguru logs to stdlib if loguru is installed.
- `class ProcessLogEvent()` [deeptutor/logging/process_stream.py:ProcessLogEvent].
- `class ProcessLogHandler(logging.Handler)` [deeptutor/logging/process_stream.py:ProcessLogHandler] — Emit structured process-log events from matching records.
- `capture_process_logs(emit: Callable[[ProcessLogEvent], Any], *, task_id: str | None=None, turn_id: str | None=None, min_level: int=logging.INFO) -> Iterator[ProcessLogHandler]` [deeptutor/logging/process_stream.py:capture_process_logs] — Capture matching stdlib log records and emit ``ProcessLogEvent`` objects.
- `get_pricing(model: str) -> dict[str, float]` [deeptutor/logging/stats/llm_stats.py:get_pricing] — Get pricing for a model, preferring the most specific match.
- `estimate_tokens(text: str) -> int` [deeptutor/logging/stats/llm_stats.py:estimate_tokens] — Rough estimate of tokens (1.3 tokens per word).
- `class LLMCall()` [deeptutor/logging/stats/llm_stats.py:LLMCall] — Single LLM call record.
- `class LLMStats()` [deeptutor/logging/stats/llm_stats.py:LLMStats] — LLM usage statistics tracker. Tracks token usage and costs, outputs summary to terminal.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.services.config`: `deeptutor.services.config`. Import evidence: [deeptutor/logging/config.py](../../deeptutor/logging/config.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/logging/config.py](../../deeptutor/logging/config.py).
- `deeptutor.utils.secret_files`: `deeptutor.utils.secret_files`. Import evidence: [deeptutor/logging/configure.py](../../deeptutor/logging/configure.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/base_agent.py](../../deeptutor/agents/base_agent.py), [deeptutor/runtime/agentic/usage.py](../../deeptutor/runtime/agentic/usage.py).

## Invariants

- configure_logging installs managed handlers once; force removes/closes only managed handlers. Root/deeptutor loggers stay at DEBUG while each sink enforces configured level. ContextFilter copies request ContextVars onto records. A record with `event` set to a name in `EVENT_FIELDS` has only that event's allow-listed `extra` attributes written, as `event` and `fields` in JSONL and as `key=value` pairs on the console; unlisted events and keys are never written (S1 section 9.1). [deeptutor/logging/events.py:event_fields] [deeptutor/logging/configure.py:configure_logging] [deeptutor/logging/formatters.py:ContextFilter]

### Study-review backup custody

`study_review.copy_purged` records `purged` or `delete_required` at INFO. The latter retires a cut that cannot be purged safely. The event permits `copy_generation`, `schema`, `accounts`, `named`, `owner_hashes`, `rows`, `sidecars`, `practice_backups` and the counts by disposition (`purged`, `kept`, `delete`, `deleted`). Owner pseudonyms use the deployment key when usable, with a per-run key otherwise. The CLI reports listed members by their position in the private inventory with a role, disposition and keyed owner reference.

A `refused` WARNING carries `refusal`, `copy_generation` (nullable), `accounts = 0`, `named` and `rows = 0`. Refusal reasons cover home and lock checks (`home_unknown`, `store_locked`), operator and inventory records (`operator_record_invalid`, `inventory_invalid`, `inventory_mismatch`, `generation_unknown`), copy eligibility (`copy_unavailable`, `copy_is_live`, `copy_not_cold`), and erasure proof (`identity_wrong_home`, `identity_unverified`, `no_account_named`, `identity_mismatch`, `account_still_current`, `no_evidence`). `fence-restore` reports verification counts and refusal codes through the CLI. [Event allow-list](../../deeptutor/logging/events.py) · [CLI outcomes and codes](../../deeptutor_cli/study_review_cmd.py) · [S1 logging contract](../egm/personal-learning-agent/FIRST_SLICE.md#91-structured-log-events)

## Side Effects

- Console handler writes to supplied stream or stdout. File output creates owner-private log directory and rotating deeptutor.jsonl (default 10 MiB, five backups), formats JSONL and bridges optional loguru to stdlib. Process-log capture adds/removes a matching handler; statistics mutate in-process per-call/aggregate counters.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/logging/__init__.py deeptutor/logging/adapters deeptutor/logging/config.py deeptutor/logging/configure.py deeptutor/logging/context.py deeptutor/logging/formatters.py deeptutor/logging/loguru_bridge.py deeptutor/logging/process_stream.py deeptutor/logging/stats`. These commands are documented, not executed here.
