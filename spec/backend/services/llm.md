# services/llm

## Overview

The public LLM service resolves catalog/scoped configuration, builds a unified client and dispatches complete/stream calls to a selected provider runtime. Provider transport/retry conversion is documented in [provider contracts](llm-providers.md); stream accounting, caching and budgets are in [streaming/usage](llm-streaming-usage.md).

## Key files

### I4 additive completion receipt

`factory.complete_with_config_receipt(config, prompt, **kwargs)` returns a frozen
`CompletionReceipt(content, finish_reason, usage)`. Existing `complete` and
`complete_with_config` callers still receive strings. Duplicated hidden reasoning
is excluded from visible content. Strict consumers accept only reported `stop`.

Provider `LLMResponse.reported_finish_reason` is additive and defaults to unknown;
it does not reuse legacy `finish_reason="stop"` fallbacks. OpenAI-compatible chat
and assembled chunks, Anthropic, native Responses output and OpenAI/Azure SDK
Responses streams preserve actual terminal evidence. Missing/unknown evidence is
not upgraded to success. Codex and CodeBuddy currently lack this strict evidence
seam and fail narration closed; their ordinary completion behavior is unchanged.

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/llm/__init__.py` | LLM Service =========== |
| `deeptutor/services/llm/capabilities.py` | Provider Capabilities ===================== |
| `deeptutor/services/llm/client.py` | LLM Client ========== |
| `deeptutor/services/llm/cloud_provider.py` | Model discovery for hosted OpenAI-compatible and Anthropic endpoints. |
| `deeptutor/services/llm/config.py` | LLM Configuration ================= |
| `deeptutor/services/llm/context_window.py` | Helpers for reasoning about model context-window budgets. |
| `deeptutor/services/llm/factory.py` | Unified services-layer LLM factory. |
| `deeptutor/services/llm/local_provider.py` | Model discovery for local OpenAI-compatible servers (Ollama, LM Studio, vLLM, llama.cpp). |

## Interface

LLMConfig carries model/key/endpoint/provider/protocol/reasoning/context/output and traffic fields. get_llm_config checks the ContextVar override before its process cache. LLMClient exposes completion/synchronous completion/model-call construction; streaming is the factory.stream boundary; factory.complete accepts per-call overrides and factory.complete_with_config rejects config overrides, creates an isolated provider and closes it in finally. Factory.stream yields text with an optional StreamOutcome terminal reason/usage. Discovery chooses Codex/Copilot/CodeBuddy/local/cloud paths from provider identity; capability tables plus explicit catalog overrides select supported tools/vision/JSON/reasoning.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `set_catalog_capability_overrides(entries: Iterable[tuple[str, str, Mapping[str, bool]]]) -> None` — [deeptutor/services/llm/capabilities.py:set_catalog_capability_overrides]. Replace the user-declared overrides with ``(binding, model, caps)`` rows.
- `catalog_capability_override(binding: str | None, model: str | None, capability: str) -> bool | None` — [deeptutor/services/llm/capabilities.py:catalog_capability_override]. The user's explicit answer for *capability*, or ``None`` when unset.
- `effective_capabilities(binding: str | None, model: str | None) -> dict[str, bool]` — [deeptutor/services/llm/capabilities.py:effective_capabilities]. What the built-in tables say for *binding*/*model*, ignoring overrides.
- `get_capability(binding: str, capability: str, model: str | None=None, default: object=None) -> object` — [deeptutor/services/llm/capabilities.py:get_capability]. Get a capability value for a provider/model combination.
- `disable_response_format_at_runtime(binding: str | None, model: str | None) -> None` — [deeptutor/services/llm/capabilities.py:disable_response_format_at_runtime]. Mark a (binding, model) pair as not supporting ``response_format``.
- `is_response_format_disabled_at_runtime(binding: str | None, model: str | None) -> bool` — [deeptutor/services/llm/capabilities.py:is_response_format_disabled_at_runtime]. Return True if (binding, model) was disabled via :func:`disable_response_format_at_runtime`.
- `disable_forced_tool_choice_at_runtime(binding: str | None, model: str | None) -> None` — [deeptutor/services/llm/capabilities.py:disable_forced_tool_choice_at_runtime]. Mark a (binding, model) pair as unable to have one tool forced.
- `is_forced_tool_choice_disabled_at_runtime(binding: str | None, model: str | None) -> bool` — [deeptutor/services/llm/capabilities.py:is_forced_tool_choice_disabled_at_runtime]. Whether this pair was recorded by :func:`disable_forced_tool_choice_at_runtime`.
- `supports_response_format(binding: str, model: str | None=None) -> bool` — [deeptutor/services/llm/capabilities.py:supports_response_format]. Check if the provider/model supports response_format parameter.
- `supports_streaming(binding: str, model: str | None=None) -> bool` — [deeptutor/services/llm/capabilities.py:supports_streaming]. Check if the provider/model supports streaming responses.
- `system_in_messages(binding: str, model: str | None=None) -> bool` — [deeptutor/services/llm/capabilities.py:system_in_messages]. Check if system prompt should be in messages array (OpenAI style) or as a separate parameter (Anthropic style).
- `has_thinking_tags(binding: str, model: str | None=None) -> bool` — [deeptutor/services/llm/capabilities.py:has_thinking_tags]. Check if the model output may contain thinking tags (<think>...</think>).
- `supports_tools(binding: str, model: str | None=None) -> bool` — [deeptutor/services/llm/capabilities.py:supports_tools]. Check if the provider/model supports function calling / tools.
- `supports_vision(binding: str, model: str | None=None) -> bool` — [deeptutor/services/llm/capabilities.py:supports_vision]. Check if the provider/model supports multimodal (image) input.
- `supports_vision_url(binding: str, model: str | None=None) -> bool` — [deeptutor/services/llm/capabilities.py:supports_vision_url]. Whether the provider accepts remote URL image references.
- `requires_api_version(binding: str, model: str | None=None) -> bool` — [deeptutor/services/llm/capabilities.py:requires_api_version]. Check if the provider requires an API version parameter (e.g., Azure OpenAI).
- `get_effective_temperature(binding: str, model: str | None=None, requested_temp: float=0.7) -> float` — [deeptutor/services/llm/capabilities.py:get_effective_temperature]. Get the effective temperature value for a model.
- `threads_session_id(binding: str | None) -> bool` — [deeptutor/services/llm/capabilities.py:threads_session_id]. Whether *binding* expects ``deeptutor_session_id`` on each request.
- `build_model_func_for_config(config: LLMConfig, *, allow_multimodal: bool) -> Callable[..., object]` — [deeptutor/services/llm/client.py:build_model_func_for_config]. Build a model callable owned solely by one resolved configuration.
- `LLMClient` — [deeptutor/services/llm/client.py:LLMClient]. Unified LLM client for all services.
- `LLMClient.__init__(self, config: LLMConfig | None=None, *, configure_env: bool=True) -> None` — [deeptutor/services/llm/client.py:LLMClient.__init__]. Initialize LLM client.
- `async LLMClient.complete(self, prompt: str, system_prompt: str | None=None, history: list[dict[str, str]] | None=None, **kwargs: object) -> str` — [deeptutor/services/llm/client.py:LLMClient.complete]. Call LLM completion via Factory.
- `get_llm_client(config: LLMConfig | None=None) -> LLMClient` — [deeptutor/services/llm/client.py:get_llm_client]. Get or create the singleton LLM client.
- `reset_llm_client() -> None` — [deeptutor/services/llm/client.py:reset_llm_client]. Reset the singleton LLM client.
- `async fetch_models(base_url: str, api_key: str | None=None, binding: str='openai', api_format: str='auto') -> list[str]` — [deeptutor/services/llm/cloud_provider.py:fetch_models]. Fetch available models from cloud provider.
- `async complete(prompt: str, **kwargs: Any) -> str` — [deeptutor/services/llm/cloud_provider.py:complete]. Deprecated: forwards to :func:`deeptutor.services.llm.factory.complete`.
- `async stream(prompt: str, **kwargs: Any) -> AsyncGenerator[str, None]` — [deeptutor/services/llm/cloud_provider.py:stream]. Deprecated: forwards to :func:`deeptutor.services.llm.factory.stream`.
- `LLMConfigUpdate` (TypedDict) — [deeptutor/services/llm/config.py:LLMConfigUpdate]. Fields allowed when cloning an LLMConfig instance.
- `LLMConfig` — [deeptutor/services/llm/config.py:LLMConfig]. LLM configuration dataclass.
- `set_scoped_llm_config(config: LLMConfig | None) -> Token[LLMConfig | None]` — [deeptutor/services/llm/config.py:set_scoped_llm_config]. Set the LLM config for the current async context.
- `reset_scoped_llm_config(token: Token[LLMConfig | None]) -> None` — [deeptutor/services/llm/config.py:reset_scoped_llm_config]. Reset a scoped LLM config token returned by ``set_scoped_llm_config``.
- `initialize_environment() -> None` — [deeptutor/services/llm/config.py:initialize_environment]. Explicitly initialize environment variables for compatibility.
- `get_llm_config() -> LLMConfig` — [deeptutor/services/llm/config.py:get_llm_config]. Load LLM configuration.
- `async get_llm_config_async() -> LLMConfig` — [deeptutor/services/llm/config.py:get_llm_config_async]. Async wrapper for get_llm_config.
- `clear_llm_config_cache() -> None` — [deeptutor/services/llm/config.py:clear_llm_config_cache]. Clear cached LLM configuration.
- `reload_config() -> LLMConfig` — [deeptutor/services/llm/config.py:reload_config]. Reload and return the LLM configuration.
- `uses_max_completion_tokens(model: str) -> bool` — [deeptutor/services/llm/config.py:uses_max_completion_tokens]. Check if the model uses max_completion_tokens instead of max_tokens.
- `get_token_limit_kwargs(model: str, max_tokens: int) -> dict[str, int]` — [deeptutor/services/llm/config.py:get_token_limit_kwargs]. Get the appropriate token limit parameter for the model.
- `known_context_window(model: str) -> int | None` — [deeptutor/services/llm/context_window.py:known_context_window].
- `coerce_positive_int(value: Any) -> int | None` — [deeptutor/services/llm/context_window.py:coerce_positive_int]. Parse a positive integer from arbitrary input.
- `looks_like_large_context_model(model: str) -> bool` — [deeptutor/services/llm/context_window.py:looks_like_large_context_model]. Return True when a model family is typically backed by a large window.
- `default_context_window_for_model(*, model: str, max_tokens: Any=None) -> int` — [deeptutor/services/llm/context_window.py:default_context_window_for_model]. Return the fallback window used when no explicit model metadata exists.
- `resolve_effective_context_window(*, context_window: Any=None, model: str, max_tokens: Any=None) -> int` — [deeptutor/services/llm/context_window.py:resolve_effective_context_window]. Resolve the bounded history-planning window for the current model.
- `ApiProviderPreset` (TypedDict) — [deeptutor/services/llm/factory.py:ApiProviderPreset]. Typed representation of API provider presets.
- `LocalProviderPreset` (TypedDict) — [deeptutor/services/llm/factory.py:LocalProviderPreset]. Typed representation of local provider presets.
- `async complete(prompt: str, system_prompt: str='You are a helpful assistant.', model: str | None=None, api_key: str | list[str] | None=None, base_url: str | None=None, api_version: str | None=None, binding: str | None=None, messages: list[dict[str, Any]] | None=None, max_retries: int=DEFAULT_MAX_RETRIES, retry_delay: float=DEFAULT_RETRY_DELAY, exponential_backoff: bool=DEFAULT_EXPONENTIAL_BACKOFF, allow_image_fallback: bool | None=None, **kwargs: Any) -> str` — [deeptutor/services/llm/factory.py:complete].
- `async complete_with_config(config: LLMConfig, prompt: str, system_prompt: str='You are a helpful assistant.', messages: list[dict[str, Any]] | None=None, max_retries: int=DEFAULT_MAX_RETRIES, retry_delay: float=DEFAULT_RETRY_DELAY, exponential_backoff: bool=DEFAULT_EXPONENTIAL_BACKOFF, allow_image_fallback: bool | None=None, **kwargs: Any) -> str` — [deeptutor/services/llm/factory.py:complete_with_config]. Complete using only the supplied, fully resolved configuration.
- `async stream(prompt: str, system_prompt: str='You are a helpful assistant.', model: str | None=None, api_key: str | list[str] | None=None, base_url: str | None=None, api_version: str | None=None, binding: str | None=None, messages: list[dict[str, Any]] | None=None, max_retries: int=DEFAULT_MAX_RETRIES, retry_delay: float=DEFAULT_RETRY_DELAY, exponential_backoff: bool=DEFAULT_EXPONENTIAL_BACKOFF, allow_image_fallback: bool | None=None, outcome: StreamOutcome | None=None, **kwargs: Any) -> AsyncGenerator[str, None]` — [deeptutor/services/llm/factory.py:stream]. Stream a completion as text chunks.
- `async fetch_models(binding: str, base_url: str='', api_key: str | None=None, api_format: str='auto') -> list[str]` — [deeptutor/services/llm/factory.py:fetch_models].
- `get_provider_presets() -> ProviderPresetBundle` — [deeptutor/services/llm/factory.py:get_provider_presets].
- `LLMFactory` — [deeptutor/services/llm/factory.py:LLMFactory]. Compatibility factory for legacy integrations.
- `async fetch_models(base_url: str, api_key: str | None=None) -> list[str]` — [deeptutor/services/llm/local_provider.py:fetch_models]. Fetch available models from local LLM server.
- `async complete(prompt: str, **kwargs: Any) -> str` — [deeptutor/services/llm/local_provider.py:complete]. Deprecated: forwards to :func:`deeptutor.services.llm.factory.complete`.
- `async stream(prompt: str, **kwargs: Any) -> AsyncGenerator[str, None]` — [deeptutor/services/llm/local_provider.py:stream]. Deprecated: forwards to :func:`deeptutor.services.llm.factory.stream`.


### Data shapes

- [deeptutor/services/llm/config.py:LLMConfig]: `model: str`; `api_key: str | list[str]`; `base_url: str | None = None`; `effective_url: str | None = None`; `binding: str = 'openai'`; `provider_name: str = 'routing'`; `provider_mode: str = 'standard'`; `api_version: str | None = None`; `extra_headers: dict[str, str] | None = None`; `wire_api: str = 'auto'`; `api_format: str = 'auto'`; `reasoning_effort: str | None = None`; `context_window: int | None = None`; `max_tokens: int = 4096`; `temperature: float = 0.7`; `max_concurrency: int = 20`; `requests_per_minute: int = 600`; `traffic_controller: TrafficController | None = None`.

### Legacy client lifetime

get_llm_client is a process singleton whose config argument is used only on first construction. It does not produce a new facade for every explicit config. complete_sync rejects a running event loop; model-function hooks use complete_with_config for isolated ownership. reset_llm_client clears the facade and retires both service and agentic provider pools [deeptutor/services/llm/client.py:get_llm_client], [deeptutor/services/llm/client.py:LLMClient.complete_sync], [deeptutor/services/llm/client.py:build_model_func_for_config], [deeptutor/services/llm/client.py:reset_llm_client].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.config.settings`, `deeptutor.runtime.agentic.client`, `deeptutor.services.config`, `deeptutor.services.github_copilot_auth`, `deeptutor.services.keypool`, `deeptutor.services.provider_registry`.
- Observed consumers (static absolute imports): `deeptutor_cli/init_cmd.py`, `deeptutor_cli/init_wizard.py`, `deeptutor_cli/provider_cmd.py`, `deeptutor/agents/base_agent.py`, `deeptutor/api/main.py`, `deeptutor/book/engine.py`, `deeptutor/co_writer/edit_agent.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/semantic_assessment.py`, `deeptutor/learning/topic_generation.py`, `deeptutor/learning/topic_naming.py`, `deeptutor/reading/captions.py`, `deeptutor/reading/quiz.py`, `deeptutor/reading/study_guidance.py`, `deeptutor/reading/translation.py`, `deeptutor/reading/vocabulary.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/chat_hints.py`, `deeptutor/services/doctor.py`, `deeptutor/services/mastery_hints.py`, `deeptutor/services/reading_hints.py`, `deeptutor/services/suggestions.py`, `deeptutor/tools/brainstorm.py`, `deeptutor/tools/reason.py`, `deeptutor/video_learning/marks.py`, `deeptutor/agents/_shared/capability_result.py`, `deeptutor/agents/loop/agent_loop.py`, `deeptutor/agents/loop/context_budget.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/math_animator/capability.py`, `deeptutor/agents/math_animator/utils.py`, `deeptutor/agents/notebook/analysis_agent.py`, `deeptutor/agents/notebook/summarize_agent.py`, `deeptutor/agents/question/capability.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/agents/visualize/capability.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/mastery_path.py`, `deeptutor/api/routers/notebook.py`, `deeptutor/api/routers/question.py`, `deeptutor/api/routers/quiz_judge.py`, `deeptutor/api/routers/reading_extensions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/system.py`, `deeptutor/book/agents/ideation_agent.py`, `deeptutor/book/agents/source_explorer.py`, `deeptutor/book/agents/spine_synthesizer.py`, `deeptutor/book/blocks/_llm_writer.py`, `deeptutor/book/blocks/animation.py`, `deeptutor/book/blocks/figure.py`, `deeptutor/book/blocks/interactive.py`, `deeptutor/capabilities/audio_overview/pipeline.py`, `deeptutor/capabilities/explore_context/explorer.py`, `deeptutor/capabilities/mastery/memory.py`, `deeptutor/capabilities/mastery/tools.py`, `deeptutor/capabilities/reading/figure_view.py`, `deeptutor/runtime/agentic/client.py`, `deeptutor/runtime/agentic/labeled_step.py`, `deeptutor/runtime/agentic/usage.py`, `deeptutor/services/config/context_window_detection.py`, `deeptutor/services/config/provider_runtime.py`, `deeptutor/services/config/settings_spec.py`, `deeptutor/services/config/test_runner.py`, `deeptutor/services/llm/openai_http_client.py`, `deeptutor/services/llm/provider_factory.py`, `deeptutor/services/llm/structured_retry.py`, `deeptutor/services/model_selection/reasoning.py`, `deeptutor/services/model_selection/runtime.py`, `deeptutor/services/model_selection/tasks.py`, `deeptutor/services/notebook/service.py`, `deeptutor/services/partners/model_runtime.py`, `deeptutor/services/rag/preflight.py`, `deeptutor/services/rag/query_rewrite.py`, `deeptutor/services/rag/smart_retriever.py`, `deeptutor/services/search/consolidation.py`, `deeptutor/services/session/_turn_runtime_shared.py`, `deeptutor/services/session/context_builder.py`, `deeptutor/services/settings/provider_probe.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/tools/question/exam_mimic.py`, `deeptutor/tools/question/question_extractor.py`, `deeptutor/agents/math_animator/agents/code_generator_agent.py`, `deeptutor/agents/math_animator/agents/concept_analysis_agent.py`, `deeptutor/agents/math_animator/agents/concept_design_agent.py`, `deeptutor/agents/math_animator/agents/summary_agent.py`, `deeptutor/agents/math_animator/agents/visual_review_agent.py`, `deeptutor/services/embedding/adapters/cohere.py`, `deeptutor/services/embedding/adapters/gemini.py`, `deeptutor/services/embedding/adapters/jina.py`, `deeptutor/services/embedding/adapters/ollama.py`, `deeptutor/services/embedding/adapters/openai_compatible.py`, `deeptutor/services/embedding/adapters/openai_sdk.py`, `deeptutor/services/llm/provider_core/anthropic_provider.py`, `deeptutor/services/llm/provider_core/azure_openai_provider.py`, `deeptutor/services/llm/provider_core/base.py`, `deeptutor/services/llm/provider_core/codebuddy_http_provider.py`, `deeptutor/services/llm/provider_core/codebuddy_models.py`, `deeptutor/services/llm/provider_core/codebuddy_provider.py`, `deeptutor/services/llm/provider_core/github_copilot_provider.py`, `deeptutor/services/llm/provider_core/openai_codex_provider.py`, `deeptutor/services/llm/provider_core/openai_compat_provider.py`, `deeptutor/services/search/providers/doubao.py`, `deeptutor/services/search/providers/perplexity.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/services/session/turns/lifecycle.py`, `deeptutor/services/session/turns/title_service.py`, `deeptutor/services/llm/provider_core/openai_responses/parsing.py`, `deeptutor/services/memory/consolidator/modes/_runtime.py`, `deeptutor/services/rag/pipelines/graphrag/provider.py`, `deeptutor/services/rag/pipelines/lightrag/config.py`, `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py`, `deeptutor/services/rag/pipelines/lightrag/roles.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/pageindex/reasoning.py`.

## Invariants

- Scoped model selection takes precedence over the global cached config [deeptutor/services/llm/config.py:get_llm_config].
- Missing model/endpoint and unconfigured standard OpenAI credentials raise LLMConfigError; OAuth is exempt from the standard endpoint requirement [deeptutor/services/llm/config.py:_get_llm_config_from_resolver].
- Explicit override fields matching the active profile preserve its extra headers, wire protocol and reasoning effort [deeptutor/services/llm/factory.py:_matching_current_config].
- complete_with_config forbids conflicting config kwargs and closes its isolated provider [deeptutor/services/llm/factory.py:complete_with_config].
- Completion never exposes content identical to hidden reasoning as the visible answer [deeptutor/services/llm/factory.py:_complete_with_resolved_config].
- Runtime response-format/tool-choice rejection flags are recorded per binding/model, separately from declarative capability overrides [deeptutor/services/llm/capabilities.py:disable_response_format_at_runtime], [deeptutor/services/llm/capabilities.py:disable_forced_tool_choice_at_runtime].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not resolved.model` | `LLMConfigError` — No active LLM model is configured. Please set it in Settings > Catalog. | [deeptutor/services/llm/config.py:_get_llm_config_from_resolver] |
| `if not resolved.effective_url and resolved.provider_mode != 'oauth'` | `LLMConfigError` — No effective LLM endpoint resolved. Please configure base_url or provider defaults. | [deeptutor/services/llm/config.py:_get_llm_config_from_resolver] |
| `except Exception` | `map_error` | [deeptutor/services/llm/factory.py:_complete_with_resolved_config] |
| `if response.finish_reason == 'error'` | `map_error` | [deeptutor/services/llm/factory.py:_complete_with_resolved_config] |

### Provider request trace (opt-in)

- `deeptutor/services/llm/request_trace.py:trace_provider_request(kind, request, turn_id, session_id)` writes one JSON file per provider request to the directory named by `DEEPTUTOR_PROVIDER_TRACE_DIR`. It is off when the variable is unset.
- Each file holds `kind`, `turn_id`, `session_id`, `model`, `tool_names`, `tool_choice`, full `tools` and `messages`. Nothing else from the request is copied, so no keys, headers or endpoints; inline `data:` URLs are shortened.
- It never raises into the caller.
- Callers:
  - the answer loop (`AgentLoop._call_llm`, kind `answer_<call_kind>`)
  - the explore_context pre-pass (kind `explore_context`)
  - pipeline forced single-function calls, at loop start (kind `loop_start_<function>`) and post loop (kind `post_loop_<function>`)

## Side Effects

Model calls/discovery issue provider requests; public configuration caches and capability overrides mutate process state. Import-time early setup and explicit initialize_environment can assign OPENAI_* process environment values from resolved settings [deeptutor/services/llm/config.py:_setup_openai_env_vars_early]. No project .env is loaded by this path. Public API calls may cause downstream usage-ledger/cache writes.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/llm`. This command was not run for this documentation task.
