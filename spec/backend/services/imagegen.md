# services/imagegen

## Overview

Text-to-image generation resolves an active model-catalog profile and dispatches a stateless adapter. Paths cover OpenAI image APIs, chat-completion image output and native DashScope task submission/polling.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/imagegen/__init__.py` | Image-generation service — text-to-image via the active model catalog. |
| `deeptutor/services/imagegen/base.py` | Base abstraction for image-generation adapters. |
| `deeptutor/services/imagegen/config.py` | Resolved runtime configuration for image-generation providers. |
| `deeptutor/services/imagegen/adapters/__init__.py` | Image-generation adapter registry. |
| `deeptutor/services/imagegen/adapters/chat_completions.py` | Chat-completions image-generation adapter (OpenRouter-style). |
| `deeptutor/services/imagegen/adapters/dashscope.py` | Aliyun DashScope native text-to-image adapter. |
| `deeptutor/services/imagegen/adapters/openai_compat.py` | OpenAI-compatible image-generation adapter. |

## Interface

`generate_image` is the chat/tool/probe facade. `BaseImagegenAdapter.generate` returns materialized image bytes; `ImagegenConfig` carries resolved settings. Malformed responses and failed tasks raise `GenerationProviderError`.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `async generate_image(prompt: str, *, catalog: dict[str, Any] | None=None, size: str | None=None, quality: str | None=None, style: str | None=None, n: int=1) -> list[tuple[bytes, str]]` — [deeptutor/services/imagegen/__init__.py:generate_image]. Generate ``n`` images for ``prompt`` using the active imagegen selection.
- `BaseImagegenAdapter` (ABC) — [deeptutor/services/imagegen/base.py:BaseImagegenAdapter]. Abstract text-to-image adapter.
- `ImagegenConfig` — [deeptutor/services/imagegen/config.py:ImagegenConfig]. Resolved text-to-image configuration for one generation call.
- `get_imagegen_adapter(name: str) -> BaseImagegenAdapter` — [deeptutor/services/imagegen/adapters/__init__.py:get_imagegen_adapter].
- `ChatCompletionsImagegenAdapter` (BaseImagegenAdapter) — [deeptutor/services/imagegen/adapters/chat_completions.py:ChatCompletionsImagegenAdapter]. POST ``{base}/chat/completions`` with image modalities; collect image bytes.
- `DashScopeImagegenAdapter` (BaseImagegenAdapter) — [deeptutor/services/imagegen/adapters/dashscope.py:DashScopeImagegenAdapter]. Submit a DashScope image task, poll it, and materialize image bytes.
- `OpenAICompatImagegenAdapter` (BaseImagegenAdapter) — [deeptutor/services/imagegen/adapters/openai_compat.py:OpenAICompatImagegenAdapter]. POST ``{base}/images/generations`` with a JSON body, returning image bytes.


### Data shapes

- [deeptutor/services/imagegen/config.py:ImagegenConfig]: `model: str`; `provider_name: str = 'openai'`; `adapter: str = 'openai_compat'`; `auth_style: str = AUTH_BEARER`; `api_key: str = ''`; `base_url: str = ''`; `api_version: str | None = None`; `extra_headers: dict[str, str] = field(default_factory=dict)`; `size: str = ''`; `quality: str = ''`; `style: str = ''`; `response_format: str = ''`; `request_timeout: int = 120`; `poll_interval: float = 2.0`; `poll_timeout: int = 300`.

### Additional caller-facing methods

- `async BaseImagegenAdapter.generate(self, prompt: str, config: ImagegenConfig, *, n: int=1) -> list[tuple[bytes, str]]` — [deeptutor/services/imagegen/base.py:BaseImagegenAdapter.generate].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.services.config.provider_runtime`, `deeptutor.services.generation_http`.
- Observed consumers (static absolute imports): `deeptutor/tools/media_gen_tool.py`, `deeptutor/services/config/provider_runtime.py`, `deeptutor/services/config/test_runner.py`, `deeptutor/services/settings/service_preview.py`.

## Invariants

- Empty prompts fail before dispatch [deeptutor/services/imagegen/__init__.py:generate_image].
- Unsupported adapter names fail explicitly [deeptutor/services/imagegen/adapters/__init__.py:get_imagegen_adapter].
- Chat data URIs must be images; DashScope requires a task id and successful terminal output [deeptutor/services/imagegen/adapters/chat_completions.py:ChatCompletionsImagegenAdapter], [deeptutor/services/imagegen/adapters/dashscope.py:DashScopeImagegenAdapter].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not prompt` | `GenerationProviderError` — Cannot generate an image from an empty prompt. | [deeptutor/services/imagegen/__init__.py:generate_image] |
| `if adapter is None` | `GenerationProviderError` | [deeptutor/services/imagegen/adapters/__init__.py:get_imagegen_adapter] |
| `if not config.base_url` | `GenerationProviderError` — No endpoint URL configured for image generation. | [deeptutor/services/imagegen/adapters/chat_completions.py:ChatCompletionsImagegenAdapter.generate] |
| `except httpx.HTTPError` | `GenerationProviderError` | [deeptutor/services/imagegen/adapters/chat_completions.py:ChatCompletionsImagegenAdapter.generate] |
| `if not config.base_url` | `GenerationProviderError` — No endpoint URL configured for image generation. | [deeptutor/services/imagegen/adapters/dashscope.py:DashScopeImagegenAdapter.generate] |
| `except httpx.HTTPError` | `GenerationProviderError` | [deeptutor/services/imagegen/adapters/dashscope.py:DashScopeImagegenAdapter.generate] |
| `if not config.base_url` | `GenerationProviderError` — No endpoint URL configured for image generation. | [deeptutor/services/imagegen/adapters/openai_compat.py:OpenAICompatImagegenAdapter.generate] |
| `except httpx.HTTPError` | `GenerationProviderError` | [deeptutor/services/imagegen/adapters/openai_compat.py:OpenAICompatImagegenAdapter.generate] |

## Side Effects

Provider generation/polling HTTP calls and media downloads; adapter singleton state. Publication of returned bytes belongs to callers.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/imagegen`. This command was not run for this documentation task.
