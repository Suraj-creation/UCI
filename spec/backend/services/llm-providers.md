# services/llm-providers

## Overview

Provider runtimes convert the common messages/tools/reasoning/usage model to concrete APIs. Runtime construction lazily selects the SDK backend; a bounded event-loop-keyed pool owns reusable HTTP clients. Shared retry/error/compatibility code governs both agentic and service calls.

Azure and OpenAI-compatible Responses requests map Chat Completions `response_format` to `text.format`, including named JSON schemas. An explicit native format takes precedence. JSON object mode includes a developer instruction in `input` because Azure checks that field for the JSON instruction. Tool inputs and source messages keep their original content.

OpenAI-compatible and Azure completion/streaming paths resolve the SDK's lazy
`chat.completions.create` or `responses.create` resource in a worker thread.
The inherited dispatch passes a required explicit wire-resource label into key
rotation. Copilot selects Responses input normalization from that label, without
rereading or comparing cached SDK resource instances: concurrent cold lookups
can return distinct wrappers. Chat requests never warm an unused Responses
resource just to identify their transport.
Cold resource access can synchronously import SDK filesystem modules. Only that
method lookup is offloaded: the SDK async request, stream consumption, callbacks,
usage accounting and existing retry/key rotation remain on the caller's event
loop. Cancellation while lookup is pending prevents the request from starting;
the resource-initialization thread may finish without issuing a request.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/llm/error_mapping.py` | Error Mapping - Map provider-specific errors to unified exceptions. |
| `deeptutor/services/llm/exceptions.py` | LLM Service Exceptions ====================== |
| `deeptutor/services/llm/openai_http_client.py` | HTTP client helpers for OpenAI-compatible SDK providers. |
| `deeptutor/services/llm/provider_factory.py` | Factory for services-layer provider runtime objects. |
| `deeptutor/services/llm/provider_registry.py` | Compatibility re-export for the shared provider registry. |
| `deeptutor/services/llm/reasoning_params.py` | Reasoning/thinking parameters for OpenAI-compatible provider calls. |
| `deeptutor/services/llm/registry.py` | LLM Provider Registry ==================== |
| `deeptutor/services/llm/request_compat.py` | Provider-error classifiers used by retry and graceful-degradation paths. |
| `deeptutor/services/llm/utils.py` | LLM Utilities ============= |
| `deeptutor/services/llm/provider_core/__init__.py` | Services-layer provider runtime with lazy SDK-backed implementations. |
| `deeptutor/services/llm/provider_core/anthropic_provider.py` | Anthropic provider — direct SDK integration for Claude models. |
| `deeptutor/services/llm/provider_core/azure_openai_provider.py` | Azure OpenAI provider backed by the OpenAI SDK Responses API. |
| `deeptutor/services/llm/provider_core/base.py` | Base LLM provider interface. |
| `deeptutor/services/llm/provider_core/codebuddy_http_provider.py` | CodeBuddy provider that talks to the cloud over plain HTTP. |
| `deeptutor/services/llm/provider_core/codebuddy_models.py` | Model catalog lookup for CodeBuddy. |
| `deeptutor/services/llm/provider_core/codebuddy_provider.py` | CodeBuddy Agent SDK provider. |
| `deeptutor/services/llm/provider_core/github_copilot_provider.py` | GitHub Copilot provider backed by a persisted GitHub device login. |
| `deeptutor/services/llm/provider_core/openai_codex_provider.py` | OpenAI Codex Responses provider backed by AVEN's private OAuth service. |
| `deeptutor/services/llm/provider_core/openai_compat_provider.py` | OpenAI-compatible provider for all non-Anthropic LLM APIs. |
| `deeptutor/services/llm/provider_core/openai_responses/__init__.py` | Shared helpers for Responses API providers. |
| `deeptutor/services/llm/provider_core/openai_responses/converters.py` | Convert Chat Completions messages/tools to Responses API format. |
| `deeptutor/services/llm/provider_core/openai_responses/parsing.py` | Parse Responses API SSE streams and SDK response objects. |

## Interface

LLMProvider defines chat/chat_stream, retry wrappers and aclose. LLMResponse retains content/tool calls/reasoning/thinking blocks/usage/provider-specific replay fields; ToolCallRequest preserves tool/function provider fields on serialization. provider_factory selects openai_codex, github_copilot, codebuddy, Azure, Anthropic or OpenAI-compatible backend from the shared ProviderSpec/effective protocol. Generic OpenAI with api_version selects Azure. Provider modules below own native response/stream conversion; compatibility helpers classify unsupported stream options, response format, forced tools, schemas and image input.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `MappingRule` — [deeptutor/services/llm/error_mapping.py:MappingRule].
- `parse_retry_after_seconds(value: object, *, now: datetime | None=None) -> float | None` — [deeptutor/services/llm/error_mapping.py:parse_retry_after_seconds]. Parse a numeric or HTTP-date ``Retry-After`` value into seconds.
- `retry_after_seconds(exc: Exception, *, now: datetime | None=None) -> float | None` — [deeptutor/services/llm/error_mapping.py:retry_after_seconds]. Extract a numeric or HTTP-date Retry-After value from an exception.
- `map_error(exc: Exception, provider: str | None=None) -> LLMError` — [deeptutor/services/llm/error_mapping.py:map_error]. Map provider-specific errors to unified internal exceptions.
- `LLMError` (Exception) — [deeptutor/services/llm/exceptions.py:LLMError]. Base exception for all LLM-related errors.
- `LLMError.__init__(self, message: str, details: dict[str, object] | None=None, provider: str | None=None)` — [deeptutor/services/llm/exceptions.py:LLMError.__init__].
- `LLMConfigError` (LLMError) — [deeptutor/services/llm/exceptions.py:LLMConfigError]. Raised when there's an error in LLM configuration.
- `LLMProviderError` (LLMError) — [deeptutor/services/llm/exceptions.py:LLMProviderError]. Raised when there's an error with the LLM provider.
- `LLMReasoningBudgetExhausted` (LLMProviderError) — [deeptutor/services/llm/exceptions.py:LLMReasoningBudgetExhausted]. The model exhausted its output budget while producing only reasoning.
- `LLMReasoningBudgetExhausted.__init__(self, message: str, *, diagnostics: dict[str, object] | None=None)` — [deeptutor/services/llm/exceptions.py:LLMReasoningBudgetExhausted.__init__].
- `LLMProviderTransportError` (LLMProviderError) — [deeptutor/services/llm/exceptions.py:LLMProviderTransportError]. A retryable provider connection or response-stream failure.
- `LLMProviderTransportError.__init__(self, message: str, *, partial_response: bool=False)` — [deeptutor/services/llm/exceptions.py:LLMProviderTransportError.__init__].
- `LLMCircuitBreakerError` (LLMError) — [deeptutor/services/llm/exceptions.py:LLMCircuitBreakerError]. Raised when circuit breaker blocks LLM execution.
- `LLMAPIError` (LLMError) — [deeptutor/services/llm/exceptions.py:LLMAPIError]. Raised when an API call to an LLM provider fails. Standardizes status_code and provider name.
- `LLMAPIError.__init__(self, message: str, status_code: int | None=None, provider: str | None=None, details: dict[str, object] | None=None)` — [deeptutor/services/llm/exceptions.py:LLMAPIError.__init__].
- `LLMTimeoutError` (LLMAPIError) — [deeptutor/services/llm/exceptions.py:LLMTimeoutError]. Raised when an API call times out.
- `LLMTimeoutError.__init__(self, message: str='Request timed out', timeout: float | None=None, provider: str | None=None)` — [deeptutor/services/llm/exceptions.py:LLMTimeoutError.__init__].
- `LLMRateLimitError` (LLMAPIError) — [deeptutor/services/llm/exceptions.py:LLMRateLimitError]. Raised when rate limited by the API.
- `LLMRateLimitError.__init__(self, message: str='Rate limit exceeded', retry_after: float | None=None, provider: str | None=None)` — [deeptutor/services/llm/exceptions.py:LLMRateLimitError.__init__].
- `LLMAuthenticationError` (LLMAPIError) — [deeptutor/services/llm/exceptions.py:LLMAuthenticationError]. Raised when authentication fails (invalid API key, etc.).
- `LLMAuthenticationError.__init__(self, message: str='Authentication failed', provider: str | None=None)` — [deeptutor/services/llm/exceptions.py:LLMAuthenticationError.__init__].
- `LLMModelNotFoundError` (LLMAPIError) — [deeptutor/services/llm/exceptions.py:LLMModelNotFoundError]. Raised when the requested model is not found.
- `LLMModelNotFoundError.__init__(self, message: str='Model not found', model: str | None=None, provider: str | None=None)` — [deeptutor/services/llm/exceptions.py:LLMModelNotFoundError.__init__].
- `LLMParseError` (LLMError) — [deeptutor/services/llm/exceptions.py:LLMParseError]. Raised when parsing LLM output fails.
- `LLMParseError.__init__(self, message: str='Failed to parse LLM output', provider: str | None=None, details: dict[str, object] | None=None)` — [deeptutor/services/llm/exceptions.py:LLMParseError.__init__].
- `ProviderQuotaExceededError` (LLMRateLimitError) — [deeptutor/services/llm/exceptions.py:ProviderQuotaExceededError].
- `ProviderContextWindowError` (LLMAPIError) — [deeptutor/services/llm/exceptions.py:ProviderContextWindowError].
- `disable_ssl_verify_enabled() -> bool` — [deeptutor/services/llm/openai_http_client.py:disable_ssl_verify_enabled]. Return whether outbound TLS verification should be disabled.
- `sanitize_invalid_ssl_env() -> list[str]` — [deeptutor/services/llm/openai_http_client.py:sanitize_invalid_ssl_env]. Remove CA-bundle env vars that point at non-existent paths.
- `build_openai_http_client(**kwargs: Any) -> httpx.AsyncClient | None` — [deeptutor/services/llm/openai_http_client.py:build_openai_http_client]. Build a custom SDK httpx client when DISABLE_SSL_VERIFY is enabled.
- `openai_client_kwargs(**httpx_kwargs: Any) -> dict[str, httpx.AsyncClient]` — [deeptutor/services/llm/openai_http_client.py:openai_client_kwargs]. Return kwargs to pass into ``AsyncOpenAI`` for custom HTTP behavior.
- `openai_sdk_client_kwargs(*, api_key: str | None, base_url: str | None, extra_headers: dict[str, str] | None=None, spec: 'ProviderSpec | None'=None, disable_ssl_verify: bool | None=None, sdk_max_retries: int | None=None, session_affinity: bool=True) -> dict[str, Any]` — [deeptutor/services/llm/openai_http_client.py:openai_sdk_client_kwargs]. Constructor kwargs for ``AsyncOpenAI`` / ``AsyncAzureOpenAI``.
- `OpenAISDKResource = Literal["chat.completions", "responses"]` — [deeptutor/services/llm/openai_http_client.py:OpenAISDKResource]. Explicit wire identity shared by lazy resource lookup and provider-specific request normalization.
- `async resolve_openai_sdk_create(client: Any, resource: OpenAISDKResource) -> Callable[..., Awaitable[Any]]` — [deeptutor/services/llm/openai_http_client.py:resolve_openai_sdk_create]. Resolve the SDK's lazy create method off-loop without starting a request.
- `build_isolated_provider(config: LLMConfig) -> LLMProvider` — [deeptutor/services/llm/provider_factory.py:build_isolated_provider]. Build an unpooled provider without mutating process-global provider env.
- `get_runtime_provider(config: LLMConfig | None=None) -> LLMProvider` — [deeptutor/services/llm/provider_factory.py:get_runtime_provider]. Return a small event-loop-local pool entry for the supplied config.
- `async close_runtime_provider_pool() -> None` — [deeptutor/services/llm/provider_factory.py:close_runtime_provider_pool]. Close every pooled SDK client during shutdown or config reload.
- `reset_runtime_provider_pool() -> None` — [deeptutor/services/llm/provider_factory.py:reset_runtime_provider_pool]. Clear the pool from synchronous cache-invalidation call sites.
- `runtime_provider_pool_size() -> int` — [deeptutor/services/llm/provider_factory.py:runtime_provider_pool_size]. Expose the bounded size for diagnostics and regression tests.
- `default_reasoning_effort_for(provider: str | None, model: str | None) -> str | None` — [deeptutor/services/llm/reasoning_params.py:default_reasoning_effort_for]. Return the implicit ``reasoning_effort`` for ``provider``/``model``, if any.
- `thinking_off_effort_for(provider: str | None, model: str | None) -> str` — [deeptutor/services/llm/reasoning_params.py:thinking_off_effort_for]. The lowest effort *model* actually accepts as "thinking off".
- `build_openai_compatible_reasoning_kwargs(*, spec: Any, binding: str | None, model: str | None, reasoning_effort: str | None) -> dict[str, Any]` — [deeptutor/services/llm/reasoning_params.py:build_openai_compatible_reasoning_kwargs]. Return reasoning kwargs for OpenAI-compatible Chat Completions calls.
- `register_provider(name: str) -> Callable[[type], type]` — [deeptutor/services/llm/registry.py:register_provider]. Decorator to register an LLM provider class.
- `get_provider_class(name: str) -> type` — [deeptutor/services/llm/registry.py:get_provider_class]. Get a registered provider class by name.
- `list_providers() -> list[str]` — [deeptutor/services/llm/registry.py:list_providers]. List all registered provider names.
- `is_provider_registered(name: str) -> bool` — [deeptutor/services/llm/registry.py:is_provider_registered]. Check if a provider is registered.
- `logged_error_text(exc: Exception) -> str` — [deeptutor/services/llm/request_compat.py:logged_error_text]. ``error_text`` bounded for a log line.
- `error_text(exc: Exception) -> str` — [deeptutor/services/llm/request_compat.py:error_text]. Return the best available lowercase provider error body.
- `is_stream_options_unsupported(exc: Exception) -> bool` — [deeptutor/services/llm/request_compat.py:is_stream_options_unsupported]. Whether a provider rejected OpenAI's ``stream_options`` parameter.
- `is_response_format_unsupported(exc: Exception) -> bool` — [deeptutor/services/llm/request_compat.py:is_response_format_unsupported]. Whether a provider rejected OpenAI's ``response_format`` parameter.
- `is_forced_tool_choice_unsupported(exc: Exception) -> bool` — [deeptutor/services/llm/request_compat.py:is_forced_tool_choice_unsupported]. Whether a provider rejected *naming* the tool it must call.
- `is_tool_schema_unsupported(exc: Exception) -> bool` — [deeptutor/services/llm/request_compat.py:is_tool_schema_unsupported]. Whether a provider rejected native tool/function-calling schemas.
- `is_image_input_unsupported(exc: Exception) -> bool` — [deeptutor/services/llm/request_compat.py:is_image_input_unsupported]. Whether a provider or model rejected multimodal message content.
- `is_transient_transport_error(exc: Exception) -> bool` — [deeptutor/services/llm/request_compat.py:is_transient_transport_error]. Return whether retrying can recover a provider transport failure.
- `is_local_llm_server(base_url: str, allow_private: bool | None=None) -> bool` — [deeptutor/services/llm/utils.py:is_local_llm_server]. Determine whether a URL points to a local LLM server.
- `unreachable_endpoint_hint(base_url: str | None) -> str` — [deeptutor/services/llm/utils.py:unreachable_endpoint_hint]. One sentence naming the likely cause of a failed connection, or ``""``.
- `running_in_container() -> bool` — [deeptutor/services/llm/utils.py:running_in_container]. Whether this process is inside a Docker/Podman container.
- `sanitize_url(base_url: str, model: str='') -> str` — [deeptutor/services/llm/utils.py:sanitize_url]. Sanitize a base URL, normalizing scheme and removing known endpoints.
- `clean_thinking_tags(content: str, binding: str | None=None, model: str | None=None) -> str` — [deeptutor/services/llm/utils.py:clean_thinking_tags]. Remove <think> tags from model output.
- `build_chat_url(base_url: str, api_version: str | None=None, binding: str | None=None) -> str` — [deeptutor/services/llm/utils.py:build_chat_url]. Build a chat-completions endpoint URL.
- `build_completion_url(base_url: str, api_version: str | None=None, binding: str | None=None) -> str` — [deeptutor/services/llm/utils.py:build_completion_url]. Build a legacy completions endpoint URL.
- `extract_response_content(message: object) -> str` — [deeptutor/services/llm/utils.py:extract_response_content]. Extract textual content from response payloads.
- `collect_model_names(entries: Sequence[object]) -> list[str]` — [deeptutor/services/llm/utils.py:collect_model_names]. Collect model names from provider payloads.
- `build_auth_headers(api_key: str | None, binding: str | None=None) -> dict[str, str]` — [deeptutor/services/llm/utils.py:build_auth_headers]. Build auth headers for provider requests.
- `AnthropicProvider` (LLMProvider) — [deeptutor/services/llm/provider_core/anthropic_provider.py:AnthropicProvider]. LLM provider using the native Anthropic SDK for Claude models.
- `AnthropicProvider.__init__(self, api_key: str | None=None, api_base: str | None=None, default_model: str='claude-sonnet-4-20250514', extra_headers: dict[str, str] | None=None, supports_prompt_caching: bool=True)` — [deeptutor/services/llm/provider_core/anthropic_provider.py:AnthropicProvider.__init__].
- `async AnthropicProvider.chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, **extra_kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/anthropic_provider.py:AnthropicProvider.chat].
- `async AnthropicProvider.chat_stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, **extra_kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/anthropic_provider.py:AnthropicProvider.chat_stream].
- `normalize_azure_base_url(api_base: str) -> str` — [deeptutor/services/llm/provider_core/azure_openai_provider.py:normalize_azure_base_url]. Reduce any Azure OpenAI endpoint spelling to the ``/openai/v1`` surface.
- `AzureOpenAIProvider` (LLMProvider) — [deeptutor/services/llm/provider_core/azure_openai_provider.py:AzureOpenAIProvider]. Azure OpenAI provider using the Responses API.
- `AzureOpenAIProvider.__init__(self, api_key: str='', api_base: str='', default_model: str='gpt-5.2-chat', extra_headers: dict[str, str] | None=None, api_version: str | None=None)` — [deeptutor/services/llm/provider_core/azure_openai_provider.py:AzureOpenAIProvider.__init__].
- `async AzureOpenAIProvider.chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, **extra_kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/azure_openai_provider.py:AzureOpenAIProvider.chat].
- `async AzureOpenAIProvider.chat_stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, **extra_kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/azure_openai_provider.py:AzureOpenAIProvider.chat_stream].
- `ToolCallRequest` — [deeptutor/services/llm/provider_core/base.py:ToolCallRequest]. A tool call request from the LLM.
- `LLMResponse` — [deeptutor/services/llm/provider_core/base.py:LLMResponse]. Response from an LLM provider.
- `GenerationSettings` — [deeptutor/services/llm/provider_core/base.py:GenerationSettings]. Default generation parameters for LLM calls.
- `LLMProvider` (ABC) — [deeptutor/services/llm/provider_core/base.py:LLMProvider]. Abstract base class for LLM providers.
- `LLMProvider.__init__(self, api_key: str | None=None, api_base: str | None=None)` — [deeptutor/services/llm/provider_core/base.py:LLMProvider.__init__].
- `async LLMProvider.aclose(self) -> None` — [deeptutor/services/llm/provider_core/base.py:LLMProvider.aclose]. Release an SDK/HTTP client owned by this provider.
- `async LLMProvider.chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/base.py:LLMProvider.chat]. Send a chat completion request.
- `async LLMProvider.chat_stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/base.py:LLMProvider.chat_stream]. Fallback streaming implementation that emits the full response once.
- `async LLMProvider.chat_with_retry(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: object=_SENTINEL, temperature: object=_SENTINEL, reasoning_effort: object=_SENTINEL, tool_choice: str | dict[str, Any] | None=None, retry_delays: Sequence[float] | None=None, allow_image_fallback: bool=True, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/base.py:LLMProvider.chat_with_retry]. Call chat() with retry on transient provider failures.
- `async LLMProvider.chat_stream_with_retry(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: object=_SENTINEL, temperature: object=_SENTINEL, reasoning_effort: object=_SENTINEL, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, retry_delays: Sequence[float] | None=None, allow_image_fallback: bool=True, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/base.py:LLMProvider.chat_stream_with_retry]. Call chat_stream() with the same transient + Stage-2 image retry policy as :meth:`chat_with_retry`.
- `normalize_api_key(api_key: str | None) -> str | None` — [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:normalize_api_key].
- `CodeBuddyHTTPProvider` (OpenAICompatProvider) — [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:CodeBuddyHTTPProvider]. CodeBuddy over HTTP, authenticating with the local login state.
- `CodeBuddyHTTPProvider.__init__(self, api_key: str | None=None, default_model: str=DEFAULT_CODEBUDDY_MODEL, *, configure_env: bool=True)` — [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:CodeBuddyHTTPProvider.__init__].
- `async CodeBuddyHTTPProvider.chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:CodeBuddyHTTPProvider.chat].
- `async CodeBuddyHTTPProvider.chat_stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:CodeBuddyHTTPProvider.chat_stream].
- `codebuddy_http_available(api_key: str | None=None) -> bool` — [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:codebuddy_http_available]. Whether HTTP access can authenticate without the Agent SDK.
- `sdk_installed() -> bool` — [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:sdk_installed].
- `build_codebuddy_provider(api_key: str | None=None, default_model: str=DEFAULT_CODEBUDDY_MODEL, *, configure_env: bool=True) -> Any` — [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:build_codebuddy_provider]. Return the HTTP transport when it can authenticate, else the Agent SDK.
- `async fetch_codebuddy_models(api_key: str | None=None) -> list[str]` — [deeptutor/services/llm/provider_core/codebuddy_models.py:fetch_codebuddy_models]. Return the model ids available to the signed-in CodeBuddy account.
- `CodeBuddyProvider` (LLMProvider) — [deeptutor/services/llm/provider_core/codebuddy_provider.py:CodeBuddyProvider]. Provider backed by the CodeBuddy Agent SDK.
- `CodeBuddyProvider.__init__(self, api_key: str | None=None, default_model: str | None=DEFAULT_CODEBUDDY_MODEL)` — [deeptutor/services/llm/provider_core/codebuddy_provider.py:CodeBuddyProvider.__init__].
- `async CodeBuddyProvider.chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/codebuddy_provider.py:CodeBuddyProvider.chat].
- `async CodeBuddyProvider.chat_stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/codebuddy_provider.py:CodeBuddyProvider.chat_stream].
- `async CodeBuddyProvider.aclose(self) -> None` — [deeptutor/services/llm/provider_core/codebuddy_provider.py:CodeBuddyProvider.aclose].
- `async fetch_codebuddy_models(api_key: str | None=None) -> list[str]` — [deeptutor/services/llm/provider_core/codebuddy_provider.py:fetch_codebuddy_models]. Return the model catalog currently available to the logged-in account.
- `GitHubCopilotProvider` (OpenAICompatProvider) — [deeptutor/services/llm/provider_core/github_copilot_provider.py:GitHubCopilotProvider]. Provider that exchanges a stored GitHub token for Copilot access.
- `GitHubCopilotProvider.__init__(self, default_model: str='github-copilot/gpt-4.1', *, configure_env: bool=True)` — [deeptutor/services/llm/provider_core/github_copilot_provider.py:GitHubCopilotProvider.__init__].
- `async GitHubCopilotProvider.chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/github_copilot_provider.py:GitHubCopilotProvider.chat].
- `async GitHubCopilotProvider.chat_stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/github_copilot_provider.py:GitHubCopilotProvider.chat_stream].
- `async validate_github_copilot_model(model: str) -> None` — [deeptutor/services/llm/provider_core/github_copilot_provider.py:validate_github_copilot_model]. Probe inference through the same authenticated, protocol-aware runtime.
- `CodexHTTPError` (RuntimeError) — [deeptutor/services/llm/provider_core/openai_codex_provider.py:CodexHTTPError].
- `CodexHTTPError.__init__(self, status_code: int, safe_message: str) -> None` — [deeptutor/services/llm/provider_core/openai_codex_provider.py:CodexHTTPError.__init__].
- `OpenAICodexProvider` (LLMProvider) — [deeptutor/services/llm/provider_core/openai_codex_provider.py:OpenAICodexProvider]. Use OpenAI Codex OAuth tokens to call the Responses API.
- `OpenAICodexProvider.__init__(self, default_model: str=CODEX_DEFAULT_MODEL_ID)` — [deeptutor/services/llm/provider_core/openai_codex_provider.py:OpenAICodexProvider.__init__].
- `async OpenAICodexProvider.chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/openai_codex_provider.py:OpenAICodexProvider.chat].
- `async OpenAICodexProvider.chat_stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, **kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/openai_codex_provider.py:OpenAICodexProvider.chat_stream].
- `OpenAICompatProvider` (LLMProvider) — [deeptutor/services/llm/provider_core/openai_compat_provider.py:OpenAICompatProvider]. Unified provider for all OpenAI-compatible APIs.
- `OpenAICompatProvider.__init__(self, api_key: str | list[str] | None=None, api_base: str | None=None, default_model: str='gpt-4o', extra_headers: dict[str, str] | None=None, spec: Any=None, provider_name: str | None=None, wire_api: str='auto', configure_env: bool=True)` — [deeptutor/services/llm/provider_core/openai_compat_provider.py:OpenAICompatProvider.__init__].
- `async OpenAICompatProvider.chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, **extra_kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/openai_compat_provider.py:OpenAICompatProvider.chat].
- `async OpenAICompatProvider.chat_stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None=None, model: str | None=None, max_tokens: int=4096, temperature: float=0.7, reasoning_effort: str | None=None, tool_choice: str | dict[str, Any] | None=None, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, on_tool_args_delta: ToolArgsDeltaHook | None=None, **extra_kwargs: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/openai_compat_provider.py:OpenAICompatProvider.chat_stream].
- `convert_messages(messages: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]` — [deeptutor/services/llm/provider_core/openai_responses/converters.py:convert_messages]. Convert Chat Completions messages to Responses API input items.
- `convert_user_message(content: Any) -> dict[str, Any]` — [deeptutor/services/llm/provider_core/openai_responses/converters.py:convert_user_message]. Convert user message content to Responses API blocks.
- `convert_tools(tools: list[dict[str, Any]], *, native_web_search: bool=False) -> list[dict[str, Any]]` — [deeptutor/services/llm/provider_core/openai_responses/converters.py:convert_tools]. Convert OpenAI function calling schemas to Responses API tools.
- `convert_tool_choice(tool_choice: Any) -> Any` — [deeptutor/services/llm/provider_core/openai_responses/converters.py:convert_tool_choice]. Convert an OpenAI function-calling ``tool_choice`` for the Responses API.
- `split_tool_call_id(tool_call_id: Any) -> tuple[str, str | None]` — [deeptutor/services/llm/provider_core/openai_responses/converters.py:split_tool_call_id]. Split a compound call_id\|item_id tool id.
- `adapt_chat_kwargs_to_responses(extra_kwargs: Mapping[str, Any]) -> dict[str, Any]` — [deeptutor/services/llm/provider_core/openai_responses/converters.py:adapt_chat_kwargs_to_responses]. Translate Chat Completions kwargs to Responses API equivalents.
- `map_finish_reason(status: str | None, incomplete_reason: str | None=None) -> str` — [deeptutor/services/llm/provider_core/openai_responses/parsing.py:map_finish_reason]. Map a Responses terminal status to the chat-completions vocabulary.
- `_ToolCallBuffers.__init__(self) -> None` — [deeptutor/services/llm/provider_core/openai_responses/parsing.py:_ToolCallBuffers.__init__].
- `async iter_sse(response: httpx.Response) -> AsyncGenerator[dict[str, Any], None]` — [deeptutor/services/llm/provider_core/openai_responses/parsing.py:iter_sse]. Yield parsed JSON events from a Responses API SSE stream.
- `async consume_sse(response: httpx.Response, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_provider_event: Callable[[str, dict[str, Any]], None] | None=None, on_tool_args_delta: ToolArgsDeltaHook | None=None) -> tuple[str, list[ToolCallRequest], str]` — [deeptutor/services/llm/provider_core/openai_responses/parsing.py:consume_sse]. Consume a Responses API SSE stream.
- `parse_response_output(response: Any) -> LLMResponse` — [deeptutor/services/llm/provider_core/openai_responses/parsing.py:parse_response_output]. Parse an SDK Response object into LLMResponse.
- `async consume_sdk_stream(stream: Any, on_content_delta: Callable[[str], Awaitable[None]] | None=None, on_reasoning_delta: Callable[[str], Awaitable[None]] | None=None, on_provider_event: Callable[[str, dict[str, Any]], None] | None=None, on_tool_args_delta: ToolArgsDeltaHook | None=None) -> tuple[str, list[ToolCallRequest], str, dict[str, int], str | None]` — [deeptutor/services/llm/provider_core/openai_responses/parsing.py:consume_sdk_stream]. Consume an SDK async stream from client.responses.create(stream=True).


### Data shapes

- [deeptutor/services/llm/error_mapping.py:MappingRule]: `classifier: ErrorClassifier`; `factory: Callable[[Exception, str | None], LLMError]`.
- [deeptutor/services/llm/provider_core/base.py:ToolCallRequest]: `id: str`; `name: str`; `arguments: dict[str, Any]`; `provider_specific_fields: dict[str, Any] | None = None`; `function_provider_specific_fields: dict[str, Any] | None = None`.
- [deeptutor/services/llm/provider_core/base.py:LLMResponse]: `content: str | None`; `tool_calls: list[ToolCallRequest] = field(default_factory=list)`; `finish_reason: str = 'stop'`; `usage: dict[str, int] = field(default_factory=dict)`; `reasoning_content: str | None = None`; `thinking_blocks: list[dict[str, Any]] | None = None`; `provider_specific_fields: dict[str, Any] = field(default_factory=dict)`.
- [deeptutor/services/llm/provider_core/base.py:GenerationSettings]: `temperature: float = 0.7`; `max_tokens: int = 4096`; `reasoning_effort: str | None = None`.
- [deeptutor/services/llm/provider_core/codebuddy_provider.py:_SessionTurn]: `prompt: str`; `on_content_delta: Callable[[str], Awaitable[None]] | None`; `future: asyncio.Future[LLMResponse]`.
- [deeptutor/services/llm/provider_core/codebuddy_provider.py:_CodeBuddySession]: `signature: str`; `messages: list[dict[str, Any]] = field(default_factory=list)`; `last_response: str = ''`; `lock: asyncio.Lock = field(default_factory=asyncio.Lock)`; `client: Any = None`.
- [deeptutor/services/llm/provider_core/openai_responses/parsing.py:_ToolCallBuffer]: `call_id: str`; `item_id: str`; `name: str`; `arguments: str`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.services.codebuddy_credentials`, `deeptutor.services.codex_auth`, `deeptutor.services.codex_auth.constants`, `deeptutor.services.codex_auth.contracts`, `deeptutor.services.config`, `deeptutor.services.github_copilot_auth`, `deeptutor.services.github_copilot_storage`, `deeptutor.services.keypool`, `deeptutor.services.provider_registry`, `deeptutor.services.session.provider_response_state`.
- Observed consumers (static absolute imports): `deeptutor_cli/init_cmd.py`, `deeptutor_cli/init_wizard.py`, `deeptutor_cli/provider_cmd.py`, `deeptutor/agents/base_agent.py`, `deeptutor/api/main.py`, `deeptutor/book/engine.py`, `deeptutor/co_writer/edit_agent.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/semantic_assessment.py`, `deeptutor/learning/topic_generation.py`, `deeptutor/learning/topic_naming.py`, `deeptutor/reading/captions.py`, `deeptutor/reading/quiz.py`, `deeptutor/reading/study_guidance.py`, `deeptutor/reading/translation.py`, `deeptutor/reading/vocabulary.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/chat_hints.py`, `deeptutor/services/doctor.py`, `deeptutor/services/mastery_hints.py`, `deeptutor/services/reading_hints.py`, `deeptutor/services/suggestions.py`, `deeptutor/tools/brainstorm.py`, `deeptutor/tools/reason.py`, `deeptutor/video_learning/marks.py`, `deeptutor/agents/_shared/capability_result.py`, `deeptutor/agents/loop/agent_loop.py`, `deeptutor/agents/loop/context_budget.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/math_animator/capability.py`, `deeptutor/agents/math_animator/utils.py`, `deeptutor/agents/notebook/analysis_agent.py`, `deeptutor/agents/notebook/summarize_agent.py`, `deeptutor/agents/question/capability.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/agents/visualize/capability.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/mastery_path.py`, `deeptutor/api/routers/notebook.py`, `deeptutor/api/routers/question.py`, `deeptutor/api/routers/quiz_judge.py`, `deeptutor/api/routers/reading_extensions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/system.py`, `deeptutor/book/agents/ideation_agent.py`, `deeptutor/book/agents/source_explorer.py`, `deeptutor/book/agents/spine_synthesizer.py`, `deeptutor/book/blocks/_llm_writer.py`, `deeptutor/book/blocks/animation.py`, `deeptutor/book/blocks/figure.py`, `deeptutor/book/blocks/interactive.py`, `deeptutor/capabilities/audio_overview/pipeline.py`, `deeptutor/capabilities/explore_context/explorer.py`, `deeptutor/capabilities/mastery/memory.py`, `deeptutor/capabilities/mastery/tools.py`, `deeptutor/capabilities/reading/figure_view.py`, `deeptutor/runtime/agentic/client.py`, `deeptutor/runtime/agentic/labeled_step.py`, `deeptutor/runtime/agentic/usage.py`, `deeptutor/services/config/context_window_detection.py`, `deeptutor/services/config/provider_runtime.py`, `deeptutor/services/config/settings_spec.py`, `deeptutor/services/config/test_runner.py`, `deeptutor/services/llm/structured_retry.py`, `deeptutor/services/model_selection/reasoning.py`, `deeptutor/services/model_selection/runtime.py`, `deeptutor/services/model_selection/tasks.py`, `deeptutor/services/notebook/service.py`, `deeptutor/services/partners/model_runtime.py`, `deeptutor/services/rag/preflight.py`, `deeptutor/services/rag/query_rewrite.py`, `deeptutor/services/rag/smart_retriever.py`, `deeptutor/services/search/consolidation.py`, `deeptutor/services/session/_turn_runtime_shared.py`, `deeptutor/services/session/context_builder.py`, `deeptutor/services/settings/provider_probe.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/tools/question/exam_mimic.py`, `deeptutor/tools/question/question_extractor.py`, `deeptutor/agents/math_animator/agents/code_generator_agent.py`, `deeptutor/agents/math_animator/agents/concept_analysis_agent.py`, `deeptutor/agents/math_animator/agents/concept_design_agent.py`, `deeptutor/agents/math_animator/agents/summary_agent.py`, `deeptutor/agents/math_animator/agents/visual_review_agent.py`, `deeptutor/services/embedding/adapters/cohere.py`, `deeptutor/services/embedding/adapters/gemini.py`, `deeptutor/services/embedding/adapters/jina.py`, `deeptutor/services/embedding/adapters/ollama.py`, `deeptutor/services/embedding/adapters/openai_compatible.py`, `deeptutor/services/embedding/adapters/openai_sdk.py`, `deeptutor/services/search/providers/doubao.py`, `deeptutor/services/search/providers/perplexity.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/services/session/turns/lifecycle.py`, `deeptutor/services/session/turns/title_service.py`, `deeptutor/services/memory/consolidator/modes/_runtime.py`, `deeptutor/services/rag/pipelines/graphrag/provider.py`, `deeptutor/services/rag/pipelines/lightrag/config.py`, `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py`, `deeptutor/services/rag/pipelines/lightrag/roles.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/pageindex/reasoning.py`.

## Invariants

- Provider pool keys include the event loop, configuration, credential fingerprint and Copilot owner identity; pool size is bounded to two and evictions close clients [deeptutor/services/llm/provider_factory.py:_provider_cache_key], [deeptutor/services/llm/provider_factory.py:get_runtime_provider].
- Isolated construction disables process-env configuration and remains unpooled [deeptutor/services/llm/provider_factory.py:build_isolated_provider].
- Base retries classify explicit HTTP status first: 408/429/500/502/503/504 are transient. Cancellation propagates; permanent failures do not consume the transient loop [deeptutor/services/llm/provider_core/base.py:LLMProvider._is_transient_error], [deeptutor/services/llm/provider_core/base.py:LLMProvider._call_with_retry].
- Optional image fallback retries a non-transient error once with text-only messages; successful fallback mutates the request projection so later calls agree [deeptutor/services/llm/provider_core/base.py:LLMProvider._call_with_retry].
- The base streaming retry passes the original delta callbacks into each attempt; it has no common rollback or duplicate-delta suppression for output emitted before a retried failure [deeptutor/services/llm/provider_core/base.py:LLMProvider.chat_stream_with_retry].
- Common lifecycle accepts close/aclose SDK clients and awaits asynchronous cleanup [deeptutor/services/llm/provider_core/base.py:LLMProvider.aclose].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if os.getenv('ENVIRONMENT', '').strip().lower() in {'prod', 'production'}` | `LLMConfigError` — DISABLE_SSL_VERIFY is not allowed in production | [deeptutor/services/llm/openai_http_client.py:disable_ssl_verify_enabled] |
| `if name in _provider_registry` | `ValueError` | [deeptutor/services/llm/registry.py:register_provider.decorator] |
| `if binding_lower in {'anthropic', 'claude'}` | `ValueError` — Anthropic does not support /completions endpoint | [deeptutor/services/llm/utils.py:build_completion_url] |
| `if target is None` | `AttributeError` | [deeptutor/services/llm/provider_core/__init__.py:__getattr__] |
| `if not api_key` | `ValueError` — Azure OpenAI api_key is required | [deeptutor/services/llm/provider_core/azure_openai_provider.py:AzureOpenAIProvider.__init__] |
| `if not api_base` | `ValueError` — Azure OpenAI api_base is required | [deeptutor/services/llm/provider_core/azure_openai_provider.py:AzureOpenAIProvider.__init__] |
| `if isinstance(exc, AuthenticationError)` | `exc` | [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:CodeBuddyHTTPProvider._handle_error] |
| `if credentials is None` | `CodeBuddyAuthUnavailable` | [deeptutor/services/llm/provider_core/codebuddy_http_provider.py:CodeBuddyHTTPProvider._ensure_auth] |
| `if self._owner is None or self._owner.done()` | `RuntimeError` — CodeBuddy session owner is not running | [deeptutor/services/llm/provider_core/codebuddy_provider.py:_CodeBuddySession.run_turn] |
| `except ImportError` | `RuntimeError` — codebuddy-agent-sdk is not installed. Install it with `python -m pip install codebuddy-agent-sdk` or `pip install -e .[codebuddy]`. | [deeptutor/services/llm/provider_core/codebuddy_provider.py:_load_sdk] |
| `if stored is None` | `RuntimeError` — GitHub Copilot is not logged in for this owner. Run: deeptutor provider login github-copilot | [deeptutor/services/llm/provider_core/github_copilot_provider.py:GitHubCopilotProvider._exchange_token] |
| `if discovered is None` | `ValueError` | [deeptutor/services/llm/provider_core/github_copilot_provider.py:GitHubCopilotProvider._should_use_responses_api] |
| `except CodexHTTPError; if exc.status_code == 401; except CodexAuthError; if refresh_error.code in {'authentication_required', 'token_refresh_rejected'}` | `CodexHTTPError` | [deeptutor/services/llm/provider_core/openai_codex_provider.py:OpenAICodexProvider._call_codex] |
| `except Exception; if is_transient_transport_error(exc)` | `LLMProviderTransportError` — Codex transport request failed. | [deeptutor/services/llm/provider_core/openai_codex_provider.py:OpenAICodexProvider._call_codex] |
| `if provider_name == 'openai' and (not endpoint or endpoint == 'https://api.openai.com/v1') and placeholder_key` | `LLMConfigError` — OpenAI API key is not configured. Set it in Settings > Catalog, or select a local provider such as Ollama. | [deeptutor/services/llm/provider_core/openai_compat_provider.py:OpenAICompatProvider.__init__] |

## Side Effects

HTTP/SDK calls, authorized OAuth credential refresh and provider stream consumption; provider-local/env/key-pool state and runtime rejection flags. Pool reset/shutdown closes all owned clients. Custom TLS behavior may sanitize invalid CA environment variables or disable verification when explicitly configured [deeptutor/services/llm/openai_http_client.py:sanitize_invalid_ssl_env]. Provider errors map into typed LLM exceptions; Retry-After accepts numeric/date forms [deeptutor/services/llm/error_mapping.py:retry_after_seconds].

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/llm`. This command was not run for this documentation task.
