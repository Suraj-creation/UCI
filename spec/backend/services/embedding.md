# services/embedding

## Overview

Normalized embedding configuration and adapter dispatch serve text and multimodal retrieval. The client batches requests, spaces starts across threads/event loops, reports progress and validates vectors before index writers receive them.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/embedding/__init__.py` | Unified embedding client and adapters for all DeepTutor modules. |
| `deeptutor/services/embedding/client.py` | Unified embedding client backed by normalized provider runtime config. |
| `deeptutor/services/embedding/config.py` | Normalized embedding configuration resolved from the model catalog. |
| `deeptutor/services/embedding/request_options.py` | Shared request-option decisions for embedding transports. |
| `deeptutor/services/embedding/validation.py` | Validation helpers for embedding vectors. |
| `deeptutor/services/embedding/adapters/__init__.py` | Embedding adapter implementations and backend registry. |
| `deeptutor/services/embedding/adapters/base.py` | Base Embedding Adapter ======================= |
| `deeptutor/services/embedding/adapters/cohere.py` | Cohere Embedding Adapter for v1 and v2 API. |
| `deeptutor/services/embedding/adapters/dashscope_native.py` | Aliyun DashScope embedding adapter (text + multimodal). |
| `deeptutor/services/embedding/adapters/gemini.py` | Gemini embeddings via the native batch API with legacy compatibility. |
| `deeptutor/services/embedding/adapters/jina.py` | Jina AI embedding adapter with task-aware embeddings and late chunking. |
| `deeptutor/services/embedding/adapters/ollama.py` | Ollama Embedding Adapter for local embeddings. |
| `deeptutor/services/embedding/adapters/openai_compatible.py` | OpenAI-compatible embedding adapter for OpenAI, Azure, HuggingFace, LM Studio, etc. |
| `deeptutor/services/embedding/adapters/openai_sdk.py` | Legacy embedding adapter using AsyncOpenAI. |

## Interface

`EmbeddingClient.embed` accepts text batches and retrieval role; `embed_contents` handles multimodal input. `EmbeddingRequest`/`EmbeddingResponse` are adapter records. `embedding_config_scope` pins configuration across an operation including worker threads. Adapters include OpenAI-compatible/raw HTTP, legacy SDK, Ollama, Cohere, Gemini, Jina and DashScope.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `EmbeddingClient` — [deeptutor/services/embedding/client.py:EmbeddingClient]. Unified embedding client for RAG and retrieval services.
- `EmbeddingClient.__init__(self, config: Optional[EmbeddingConfig]=None)` — [deeptutor/services/embedding/client.py:EmbeddingClient.__init__].
- `get_embedding_client(config: Optional[EmbeddingConfig]=None) -> EmbeddingClient` — [deeptutor/services/embedding/client.py:get_embedding_client].
- `reset_embedding_client() -> None` — [deeptutor/services/embedding/client.py:reset_embedding_client].
- `EmbeddingConfig` — [deeptutor/services/embedding/config.py:EmbeddingConfig]. Embedding runtime configuration.
- `scoped_embedding_config() -> EmbeddingConfig | None` — [deeptutor/services/embedding/config.py:scoped_embedding_config].
- `embedding_config_scope(config: EmbeddingConfig)` — [deeptutor/services/embedding/config.py:embedding_config_scope]. Bind one operation, including its worker threads, to a resolved model.
- `get_embedding_config(selection: dict | None=None, *, catalog: dict | None=None) -> EmbeddingConfig` — [deeptutor/services/embedding/config.py:get_embedding_config]. Load embedding config from provider runtime resolver.
- `should_send_embedding_dimensions(*, binding: str | None, model: str | None, dimension: int | None, send_dimensions: bool | None) -> bool` — [deeptutor/services/embedding/request_options.py:should_send_embedding_dimensions]. Apply DeepTutor's tri-state ``dimensions`` request policy.
- `validate_embedding_batch(embeddings: Any, *, expected_count: int, binding: str | None=None, model: str | None=None, batch_index: int | None=None, total_batches: int | None=None, start_index: int=0) -> list[list[float]]` — [deeptutor/services/embedding/validation.py:validate_embedding_batch]. Return normalized float vectors or raise a clear provider error.
- `looks_like_multimodal_embedding_model(model_name: Optional[str]) -> bool` — [deeptutor/services/embedding/adapters/base.py:looks_like_multimodal_embedding_model]. Best-effort guard for OpenAI-compatible multimodal embedding models.
- `EmbeddingRequest` — [deeptutor/services/embedding/adapters/base.py:EmbeddingRequest]. Standard embedding request structure.
- `EmbeddingResponse` — [deeptutor/services/embedding/adapters/base.py:EmbeddingResponse]. Standard embedding response structure.
- `EmbeddingProviderError` (RuntimeError) — [deeptutor/services/embedding/adapters/base.py:EmbeddingProviderError]. Structured error raised by embedding adapters on provider failures.
- `EmbeddingProviderError.__init__(self, message: str, *, status: Optional[int]=None, body: Optional[str]=None, model: Optional[str]=None, url: Optional[str]=None, provider: Optional[str]=None) -> None` — [deeptutor/services/embedding/adapters/base.py:EmbeddingProviderError.__init__].
- `BaseEmbeddingAdapter` (ABC) — [deeptutor/services/embedding/adapters/base.py:BaseEmbeddingAdapter]. Base class for all embedding adapters.
- `BaseEmbeddingAdapter.__init__(self, config: Dict[str, Any])` — [deeptutor/services/embedding/adapters/base.py:BaseEmbeddingAdapter.__init__]. Initialize the adapter with configuration.
- `CohereEmbeddingAdapter` (BaseEmbeddingAdapter) — [deeptutor/services/embedding/adapters/cohere.py:CohereEmbeddingAdapter]. Adapter for Cohere Embed API (v1 and v2).
- `DashScopeMultiModalEmbeddingAdapter` (BaseEmbeddingAdapter) — [deeptutor/services/embedding/adapters/dashscope_native.py:DashScopeMultiModalEmbeddingAdapter]. Adapter for Aliyun DashScope (Bailian) text + multimodal embedding.
- `GeminiEmbeddingAdapter` (OpenAICompatibleEmbeddingAdapter) — [deeptutor/services/embedding/adapters/gemini.py:GeminiEmbeddingAdapter]. Use Gemini's native API while preserving saved OpenAI-compatible setups.
- `JinaEmbeddingAdapter` (BaseEmbeddingAdapter) — [deeptutor/services/embedding/adapters/jina.py:JinaEmbeddingAdapter].
- `OllamaEmbeddingAdapter` (BaseEmbeddingAdapter) — [deeptutor/services/embedding/adapters/ollama.py:OllamaEmbeddingAdapter].
- `rejects_absent_encoding_format(status_code: int, body: str) -> bool` — [deeptutor/services/embedding/adapters/openai_compatible.py:rejects_absent_encoding_format]. Whether *body* is a gateway refusing the request for lacking the param.
- `OpenAICompatibleEmbeddingAdapter` (BaseEmbeddingAdapter) — [deeptutor/services/embedding/adapters/openai_compatible.py:OpenAICompatibleEmbeddingAdapter].
- `OpenAISDKEmbeddingAdapter` (BaseEmbeddingAdapter) — [deeptutor/services/embedding/adapters/openai_sdk.py:OpenAISDKEmbeddingAdapter]. Embedding adapter using the official ``AsyncOpenAI`` client.


### Data shapes

- [deeptutor/services/embedding/config.py:EmbeddingConfig]: `model: str`; `api_key: str | list[str]`; `base_url: str | None = None`; `effective_url: str | None = None`; `binding: str = 'openai'`; `provider_name: str = 'openai'`; `provider_mode: str = 'standard'`; `api_version: str | None = None`; `extra_headers: dict[str, str] | None = None`; `dim: int = 0`; `send_dimensions: bool | None = None`; `request_timeout: int = 60`; `batch_size: int = 10`; `batch_delay: float = 0.0`.
- [deeptutor/services/embedding/adapters/base.py:EmbeddingRequest]: `texts: List[str]`; `model: str`; `dimensions: Optional[int] = None`; `input_type: Optional[str] = None`; `encoding_format: Optional[str] = None`; `truncate: Optional[bool] = True`; `normalized: Optional[bool] = True`; `late_chunking: Optional[bool] = False`; `contents: Optional[List[Dict[str, Any]]] = None`; `enable_fusion: Optional[bool] = None`.
- [deeptutor/services/embedding/adapters/base.py:EmbeddingResponse]: `embeddings: List[List[float]]`; `model: str`; `dimensions: int`; `usage: Dict[str, Any]`.

### Additional caller-facing methods

- `async BaseEmbeddingAdapter.embed(self, request: EmbeddingRequest) -> EmbeddingResponse` — [deeptutor/services/embedding/adapters/base.py:BaseEmbeddingAdapter.embed].
- `async DashScopeMultiModalEmbeddingAdapter.embed(self, request: EmbeddingRequest) -> EmbeddingResponse` — [deeptutor/services/embedding/adapters/dashscope_native.py:DashScopeMultiModalEmbeddingAdapter.embed].
- `async GeminiEmbeddingAdapter.embed(self, request: EmbeddingRequest) -> EmbeddingResponse` — [deeptutor/services/embedding/adapters/gemini.py:GeminiEmbeddingAdapter.embed].
- `async OpenAICompatibleEmbeddingAdapter.embed(self, request: EmbeddingRequest) -> EmbeddingResponse` — [deeptutor/services/embedding/adapters/openai_compatible.py:OpenAICompatibleEmbeddingAdapter.embed].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.services.config`, `deeptutor.services.config.embedding_endpoint`, `deeptutor.services.config.provider_runtime`, `deeptutor.services.keypool`, `deeptutor.services.llm.error_mapping`, `deeptutor.services.llm.openai_http_client`.
- Observed consumers (static absolute imports): `deeptutor/knowledge/manager.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/system.py`, `deeptutor/services/config/readiness.py`, `deeptutor/services/config/settings_spec.py`, `deeptutor/services/config/test_runner.py`, `deeptutor/services/rag/embedding_binding.py`, `deeptutor/services/rag/embedding_signature.py`, `deeptutor/services/rag/preflight.py`, `deeptutor/services/rag/pipelines/graphrag/config.py`, `deeptutor/services/rag/pipelines/graphrag/engine.py`, `deeptutor/services/rag/pipelines/lightrag/config.py`, `deeptutor/services/rag/pipelines/lightrag/engine.py`, `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py`, `deeptutor/services/rag/pipelines/lightrag/pipeline.py`, `deeptutor/services/rag/pipelines/lightrag/storage.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py`, `deeptutor/services/rag/pipelines/llamaindex/pipeline.py`, `deeptutor/services/rag/pipelines/llamaindex/storage.py`.

## Invariants

- The configured endpoint is sent exactly; invalid URLs fail instead of receiving hidden route appends [deeptutor/services/embedding/client.py:EmbeddingClient].
- Count, numeric/finite values and dimensions are validated; dimension drift across batches fails [deeptutor/services/embedding/validation.py:validate_embedding_batch], [deeptutor/services/embedding/client.py:EmbeddingClient.embed].
- Multimodal contents require adapter/model support [deeptutor/services/embedding/client.py:EmbeddingClient.embed_contents].
- Dimensions requests follow a tri-state/provider-aware policy [deeptutor/services/embedding/request_options.py:should_send_embedding_dimensions].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if spec is None` | `ValueError` | [deeptutor/services/embedding/client.py:_resolve_adapter_class] |
| `if cls is None` | `ValueError` | [deeptutor/services/embedding/client.py:_resolve_adapter_class] |
| `if selection is not None; if profile is None or model is None` | `ValueError` — The embedding model bound to this knowledge base was deleted. Select another embedding model to re-index it. | [deeptutor/services/embedding/config.py:get_embedding_config] |
| `if not resolved.model` | `ValueError` — Embedding model not set. Configure it in Settings > Embedding models. | [deeptutor/services/embedding/config.py:get_embedding_config] |
| `if embeddings is None or isinstance(embeddings, (str, bytes)) or (not isinstance(embeddings, Sequence))` | `ValueError` | [deeptutor/services/embedding/validation.py:validate_embedding_batch] |
| `if actual_count != expected_count` | `ValueError` | [deeptutor/services/embedding/validation.py:validate_embedding_batch] |
| `if api_version == 'v1'; if request.contents` | `ValueError` — Cohere v1 API does not support multimodal `contents`. Use embed-v4.0 (v2 API) for multimodal. | [deeptutor/services/embedding/adapters/cohere.py:CohereEmbeddingAdapter.embed] |
| `else of api_version == 'v1'; if request.contents and (not bool(model_info.get('multimodal', False)))` | `ValueError` | [deeptutor/services/embedding/adapters/cohere.py:CohereEmbeddingAdapter.embed] |
| `except ImportError` | `ImportError` — dashscope SDK not installed. Run `pip install dashscope` (or add to your project deps) to enable Aliyun DashScope. | [deeptutor/services/embedding/adapters/dashscope_native.py:DashScopeMultiModalEmbeddingAdapter._embed_multimodal] |
| `except ImportError` | `ImportError` — dashscope SDK not installed. Run `pip install dashscope` (or add to your project deps) to enable Aliyun DashScope. | [deeptutor/services/embedding/adapters/dashscope_native.py:DashScopeMultiModalEmbeddingAdapter._embed_text] |
| `if not text.startswith('data:')` | `ValueError` | [deeptutor/services/embedding/adapters/gemini.py:GeminiEmbeddingAdapter._inline_data] |
| `if not payload` | `ValueError` | [deeptutor/services/embedding/adapters/gemini.py:GeminiEmbeddingAdapter._inline_data] |
| `if request.contents; if not self._supports_multimodal(request.model or self.model)` | `ValueError` | [deeptutor/services/embedding/adapters/jina.py:JinaEmbeddingAdapter.embed] |
| `if request.contents` | `ValueError` — Ollama embedding adapter does not support multimodal `contents` input. | [deeptutor/services/embedding/adapters/ollama.py:OllamaEmbeddingAdapter.embed] |
| `if response.status_code == 404; if health_check.status_code == 200` | `ValueError` | [deeptutor/services/embedding/adapters/ollama.py:OllamaEmbeddingAdapter.embed] |
| `if not isinstance(data, dict)` | `ValueError` | [deeptutor/services/embedding/adapters/openai_compatible.py:OpenAICompatibleEmbeddingAdapter._extract_embeddings_from_response] |
| `if 'error' in data; if isinstance(err, dict)` | `ValueError` | [deeptutor/services/embedding/adapters/openai_compatible.py:OpenAICompatibleEmbeddingAdapter._extract_embeddings_from_response] |
| `if request.contents` | `ValueError` — openai_sdk adapter does not support multimodal `contents`. Pick a multimodal-capable provider (cohere, aliyun). | [deeptutor/services/embedding/adapters/openai_sdk.py:OpenAISDKEmbeddingAdapter.embed] |

## Side Effects

Network requests to the selected endpoint, lazy SDK imports, spacing locks/progress callbacks and scoped configuration/cache state. Vector generation itself does not publish an index.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/embedding`. This command was not run for this documentation task.
