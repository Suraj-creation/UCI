# services/model_selection

## Overview
`deeptutor/services/model_selection` provides **request-scoped LLM model switching without mutating settings**
([deeptutor/services/model_selection/__init__.py] docstring). It sits between the model catalog (`services/config/model_catalog`,
`services/config/provider_runtime`) and the LLM service (`services/llm/config`), and supplies:

1. A safe reference type (`LLMSelection`: ids only, secrets stay server-side) plus catalog helpers for the chat model picker ([deeptutor/services/model_selection/llm.py]).
2. A runtime that resolves a selection to an `LLMConfig` and installs it as a scoped (ContextVar-backed) config for the current async context ([deeptutor/services/model_selection/runtime.py]).
3. The *task model*: a separate `task` catalog service used for unattended small calls (session titles, hints, reading helpers), with per-call-site overrides (`TaskKind`) and a fail-open `task_llm_scope` context manager ([deeptutor/services/model_selection/tasks.py]).
4. A reasoning-effort capability table (`supported_reasoning_efforts`) used by LightRAG selectors/validation ([deeptutor/services/model_selection/reasoning.py]).

Data flow: caller -> `LLMSelection.from_payload` -> `activate_llm_selection` -> `resolve_llm_runtime_config` ->
`llm_config_from_resolved` -> `llm_config.set_scoped_llm_config` (token) -> all `services.llm` calls in that context use it
-> `reset_llm_selection(token)`.

## Key files

| File | Role |
|---|---|
| [deeptutor/services/model_selection/llm.py] | `LLMSelection`, `VALID_REASONING_EFFORTS`, `list_llm_options`, `apply_llm_selection_to_catalog` |
| [deeptutor/services/model_selection/runtime.py] | `activate_llm_selection`, `reset_llm_selection`, `resolve_llm_config_for_selection`, `llm_config_from_resolved` |
| [deeptutor/services/model_selection/tasks.py] | `TaskKind`, `TASK_KINDS`, `task_llm_scope`, `catalog_for_task`, `task_override`, `task_service_configured`, `task_kind_payload` |
| [deeptutor/services/model_selection/reasoning.py] | `supported_reasoning_efforts` |

### Complete source ownership

- `deeptutor/services/model_selection/__init__.py`.
- `deeptutor/services/model_selection/llm.py`.
- `deeptutor/services/model_selection/reasoning.py`.
- `deeptutor/services/model_selection/runtime.py`.
- `deeptutor/services/model_selection/tasks.py`.

## Interface
Package exports ([deeptutor/services/model_selection/__init__.py:__all__]): `LLMSelection`, `VALID_REASONING_EFFORTS`, `apply_llm_selection_to_catalog`, `list_llm_options`. Other symbols are imported via submodules (`model_selection.runtime`, `.tasks`, `.reasoning`).

- [deeptutor/services/model_selection/llm.py:LLMSelection] frozen dataclass `(profile_id, model_id, reasoning_effort=None)`; `from_payload(value)` accepts `LLMSelection | dict | None` (returns `None` when both ids empty; `ValueError` if only one id given, if not an object, or if `reasoning_effort` not in `VALID_REASONING_EFFORTS`); `to_dict()`.
- [deeptutor/services/model_selection/llm.py:VALID_REASONING_EFFORTS] = `none, minimal, low, medium, high, xhigh, max` (request-validation vocabulary; the actual provider mapping lives in `services/llm/reasoning_params.py`).
- [deeptutor/services/model_selection/llm.py:list_llm_options] `(catalog) -> {"active": {profile_id, model_id}|None, "options": [...]}`; redacted rows with `profile_id, model_id, profile_name, model_name, model, provider, provider_label, is_active_default` and optional `context_window`, `reasoning_effort`, `supported_reasoning_efforts`, `declared_reasoning`, `declared_vision`. Uses `provider_registry.find_by_name` and `config.provider_links.resolve_profile_provider`.
- [deeptutor/services/model_selection/llm.py:apply_llm_selection_to_catalog] `(catalog, selection) -> deep-copied catalog` with `services.llm.active_profile_id/active_model_id` pointed at the selection; raises `ValueError` if profile/model not found; returns an unmodified copy when selection resolves to `None`.
- [deeptutor/services/model_selection/runtime.py:resolve_llm_config_for_selection] `None` -> `get_llm_config()`; else `resolve_llm_runtime_config(llm_selection=...)` converted by [deeptutor/services/model_selection/runtime.py:llm_config_from_resolved].
- [deeptutor/services/model_selection/runtime.py:activate_llm_selection] -> `(LLMConfig, Token)`; [deeptutor/services/model_selection/runtime.py:reset_llm_selection] accepts `None` tokens safely.
- [deeptutor/services/model_selection/tasks.py:TaskKind] `StrEnum`: `session_title, chat_starters, chat_ask_hint, mastery_ask_hint, mastery_goal_name, reading_ask_hint, reading_quiz, reading_vocabulary, reading_translation, reading_guidance`. [deeptutor/services/model_selection/tasks.py:TASK_KINDS] groups them (`chat`, `mastery`, `reading`) for the settings page; [deeptutor/services/model_selection/tasks.py:task_kind_payload].
- [deeptutor/services/model_selection/tasks.py:TASK_MODES] = `inherit | reference | profiles`; `TASK_SERVICE="task"`, `TASK_OVERRIDES_KEY="overrides"` (stored under `services.task.overrides`).
- [deeptutor/services/model_selection/tasks.py:task_override] returns the per-kind pin or `None` (malformed/half-written reads as absent).
- [deeptutor/services/model_selection/tasks.py:catalog_for_task] returns a patched deep copy where `services.task` reflects the per-kind override; otherwise the same catalog.
- [deeptutor/services/model_selection/tasks.py:task_service_configured] `(catalog=None, *, kind=None) -> bool`; never raises.
- [deeptutor/services/model_selection/tasks.py:task_llm_scope] `@contextmanager` yielding the installed `LLMConfig` or `None` when inheriting.
- [deeptutor/services/model_selection/reasoning.py:supported_reasoning_efforts] `(binding, model, *, metadata=None) -> list[str]` preferring `codex_supported_reasoning_levels` metadata, then `capabilities.reasoning`, then family heuristics (gemini, anthropic/claude, deepseek/qwen/minimax-style binary, openai/codex).

## Invariants
- A selection carries ids only; secrets are never placed in `LLMSelection`/`list_llm_options` output.
- `apply_llm_selection_to_catalog` never mutates its input (deep copy) and fails loudly on unknown profile/model.
- `task_llm_scope` is **fail-open**: unreadable catalog, unconfigured task service, or activation failure all yield `None` and callers keep the ambient LLM config; it must never raise into title/hint callers.
- An empty task service is the default and means every `TaskKind` follows existing behaviour; adding a task call site requires adding a `TaskKind` member (and a `TASK_KINDS` row) so the settings page lists it.
- Scoped config set via `activate_llm_selection` must be reset with the returned token (consumers wrap in try/finally, e.g. `memory/consolidator/modes/update.py:run_update`).
- Reasoning level ordering in `supported_reasoning_efforts` is fixed: `none, minimal, low, medium, high, xhigh, max, adaptive`; the family defaults must stay aligned with `web/lib/reasoning-effort.ts` (per module docstring).
- For OpenAI-compatible/azure backends where the wire mapper only supports a binary control, choices collapse to `["minimal","high"]`.



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not isinstance(value, dict)` | `ValueError` — Invalid LLM selection: expected an object. | [deeptutor/services/model_selection/llm.py:LLMSelection.from_payload] |
| `if not profile_id or not model_id` | `ValueError` — Invalid LLM selection: profile_id and model_id are required. | [deeptutor/services/model_selection/llm.py:LLMSelection.from_payload] |

## Side Effects
- ContextVar mutation: `set_scoped_llm_config` / `reset_scoped_llm_config` in `services/llm/config` (per async context).
- Reads the model catalog from disk via `get_model_catalog_service().load()` (in `tasks.py`).
- No network and no disk writes of its own. `debug`-level logging on task-catalog failures.


### Data shapes

- [deeptutor/services/model_selection/llm.py:LLMSelection]: `profile_id: str`; `model_id: str`; `reasoning_effort: str | None = None`.
- [deeptutor/services/model_selection/tasks.py:TaskKindSpec]: `kind: TaskKind`; `group: str`.

## Depends on / used by
Depends on: `services.config.model_catalog`, `services.config.provider_runtime`, `services.config.provider_links`, `services.llm.config`, `services.llm.reasoning_params`, `services.provider_registry`.

Used by (non-exhaustive, from imports): `api/routers/{co_writer,knowledge,partners,settings}.py`, `multi_user/{model_access,personal_models}.py`, `learning/topic_naming.py`, `reading/{quiz,study_guidance,translation,vocabulary}.py`, `services/{chat_hints,mastery_hints,reading_hints,suggestions,doctor}.py`, `services/config/{model_catalog,provider_runtime,test_runner}.py`, `services/memory/consolidator/modes/{update,audit,dedup}.py`, `services/partners/{commands,model_runtime,runtime}.py`, `services/rag/pipelines/lightrag/{config,indexing_policy,roles}.py`, `services/session/turns/{executor,request_preparer,title_service}.py`, `services/session/_turn_runtime_shared.py`, `services/settings/registry_edit.py`.

## Verification

- Source selectors/ownership and target existence were checked statically; no application imports or tests were run.
- Run: `pytest tests/services/model_selection tests/services/test_task_models.py tests/services/test_task_model_call_sites.py`
