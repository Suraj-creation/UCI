# services/rag-pipeline

## Overview

RAGService routes index/query/delete operations through a KB's bound provider. The [indexing](rag-indexing.md), [retrieval](rag-retrieval.md) and [storage/binding](rag-storage.md) contracts own supporting layers. Runtime providers are llamaindex, pageindex, pageindex-oss, graphrag, lightrag, lightrag-server, ima, weknora and kiwix; the UI list currently omits kiwix even though factory dispatch supports it.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/rag/__init__.py` | RAG service exports. |
| `deeptutor/services/rag/factory.py` | RAG pipeline factory. |
| `deeptutor/services/rag/preflight.py` | Per-engine environment preflight checks. |
| `deeptutor/services/rag/service.py` | Unified RAG service entry point. |
| `deeptutor/services/rag/eval/__init__.py` | Retrieval-quality evaluation for knowledge bases. |
| `deeptutor/services/rag/pipelines/__init__.py` | Pre-configured RAG pipelines. |
| `deeptutor/services/rag/pipelines/base.py` | Structural contract every RAG pipeline implements. |
| `deeptutor/services/rag/pipelines/modes.py` | Shared retrieval-mode resolution for mode-aware pipelines (LightRAG, GraphRAG). |
| `deeptutor/services/rag/pipelines/graphrag/__init__.py` | GraphRAG (microsoft/graphrag) local RAG pipeline. |
| `deeptutor/services/rag/pipelines/graphrag/config.py` | Bridge DeepTutor's runtime config into a GraphRAG ``settings.yaml``. |
| `deeptutor/services/rag/pipelines/graphrag/pipeline.py` | GraphRAG-backed RAG pipeline orchestration. |
| `deeptutor/services/rag/pipelines/ima/__init__.py` | Tencent IMA integration — retrieval, inventory and authoring over a live library. |
| `deeptutor/services/rag/pipelines/ima/config.py` | Connection config for the Tencent IMA engine. |
| `deeptutor/services/rag/pipelines/ima/pipeline.py` | Retrieval-only pipeline backed by a Tencent IMA knowledge base. |
| `deeptutor/services/rag/pipelines/kiwix/__init__.py` | Read-only retrieval from ZIM archives already served by kiwix-serve. |
| `deeptutor/services/rag/pipelines/kiwix/pipeline.py` | Retrieval-only RAG pipeline over an existing kiwix-serve ZIM archive. |
| `deeptutor/services/rag/pipelines/lightrag/__init__.py` | Native LightRAG knowledge-base engine. |
| `deeptutor/services/rag/pipelines/lightrag/config.py` | Bridge DeepTutor runtime configuration into the LightRAG 1.5 native SDK. |
| `deeptutor/services/rag/pipelines/lightrag/pipeline.py` | DeepTutor orchestration for the LightRAG 1.5 native document pipeline. |
| `deeptutor/services/rag/pipelines/lightrag/roles.py` | Resolve native LightRAG role choices inside the initiating user's scope. |
| `deeptutor/services/rag/pipelines/lightrag_server/__init__.py` | Retrieval-only RAG pipeline backed by an external LightRAG server. |
| `deeptutor/services/rag/pipelines/lightrag_server/config.py` | Per-KB connection config and retrieval modes for the LightRAG Server engine. |
| `deeptutor/services/rag/pipelines/lightrag_server/pipeline.py` | Retrieval-only pipeline backed by an external LightRAG server. |
| `deeptutor/services/rag/pipelines/llamaindex/__init__.py` | LlamaIndex RAG pipeline implementation package. |
| `deeptutor/services/rag/pipelines/llamaindex/config.py` | Configuration helpers for DeepTutor's LlamaIndex RAG pipeline. |
| `deeptutor/services/rag/pipelines/llamaindex/pipeline.py` | LlamaIndex-backed RAG pipeline orchestration. |
| `deeptutor/services/rag/pipelines/pageindex/__init__.py` | PageIndex Cloud and OSS knowledge-base lifecycle. |
| `deeptutor/services/rag/pipelines/pageindex/config.py` | Resolve PageIndex Cloud credentials and OSS readiness. |
| `deeptutor/services/rag/pipelines/pageindex/pipeline.py` | PageIndex Cloud and OSS knowledge-base lifecycle orchestration. |
| `deeptutor/services/rag/pipelines/weknora/__init__.py` | Retrieval-only integration with an external Tencent WeKnora server. |
| `deeptutor/services/rag/pipelines/weknora/config.py` | Per-KB connection configuration for Tencent WeKnora. |
| `deeptutor/services/rag/pipelines/weknora/pipeline.py` | Retrieval-only RAG pipeline backed by an external WeKnora knowledge base. |

### Shipped supporting assets

- `deeptutor/services/rag/pipelines/lightrag/README.md`.

## Interface

RAGPipeline is the initialize/add_documents/search/delete protocol. RAGService resolves explicit creation override before KB config/legacy metadata/default and scopes embedding configuration around applicable operations. _index owns IndexingRun receipts/progress when no outer run exists, and requires provider-specific ready output before finishing completed/partial. search applies optional fail-open query rewrite, emits summary/raw logs, normalizes answer/content/provider and records best-effort memory trace. Pipeline cache keys include base directory/provider; custom kwargs create fresh instances.

| Provider | Index lifecycle | Retrieval boundary | Persistence/deletion |
| --- | --- | --- | --- |
| llamaindex | Parsed documents to embedded nodes; full rebuild/new version or compatible add | Structural exercise lookup first, then vector/BM25 and optional reranker | Local versioned docstore/vector files; delete local KB |
| graphrag | Parsed text to local GraphRAG project; settings/preflight then build/update | global/local/drift/basic modes | Local version project/settings/output; delete local KB |
| lightrag | Frozen ingress, pinned role/embedding policy, worker-loop native SDK enqueue/reconcile | naive/local/global/hybrid/mix with compatible published embedding | Native schema-2 publication, status/ingress/graph/vector stores; delete local KB |
| pageindex | Cloud SDK submits supported documents and waits for processing | SDK tools inside caller agent loop; ordinary search fails closed | Local filename→cloud doc-id manifest; delete attempts remote docs best effort |
| pageindex-oss | Local SDK library, PDF only, active model indexing lane | Read-only library SDK tools inside caller agent loop | Library within version plus manifest; local deletion |
| lightrag-server | initialize/add explicitly fail; server owns indexing | Server query_context with no server generation | Connection pointer only; delete is no-op |
| ima | initialize/add fail; IMA owns library indexing | Search passages, hydrate readable source text, report partial/unverified status | Connection pointer only; delete is no-op; authoring through separate IMA tools |
| weknora | initialize/add fail; remote server owns documents | Remote REST search normalized to sources/content | Connection pointer only; delete is no-op |
| kiwix | initialize/add fail; Kiwix owns ZIM/index | Bounded kiwix-serve search and matched article reads | Existing remote archive; pointer deletion never deletes ZIM |

Provider method selectors below are authoritative; package-level config/role declarations are included here while their I/O implementations are assigned once across the sibling contracts.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `normalize_provider_name(name: Optional[str]=None) -> str` — [deeptutor/services/rag/factory.py:normalize_provider_name]. Return a known provider name, falling back to the default.
- `provider_uses_embedding_versions(provider: Optional[str]) -> bool` — [deeptutor/services/rag/factory.py:provider_uses_embedding_versions]. Whether this provider's index versions are keyed by embedding signature.
- `version_matches_provider(entry: dict[str, Any], provider: Optional[str]) -> bool` — [deeptutor/services/rag/factory.py:version_matches_provider]. Return True when a version-list entry belongs to ``provider``.
- `has_ready_provider_index(kb_dir: str | Path, provider: Optional[str]) -> bool` — [deeptutor/services/rag/factory.py:has_ready_provider_index]. Return whether ``kb_dir`` has a ready index for ``provider``.
- `version_has_provider_output(entry: dict[str, Any], provider: Optional[str]) -> bool` — [deeptutor/services/rag/factory.py:version_has_provider_output]. Return True when a version entry is ready and has real provider output.
- `provider_failure_summary(kb_dir: str | Path, provider: Optional[str], *, limit: int=3) -> str` — [deeptutor/services/rag/factory.py:provider_failure_summary]. Return a short provider-specific failure summary, when available.
- `get_pipeline(name: str=DEFAULT_PROVIDER, kb_base_dir: Optional[str]=None, **kwargs: Any)` — [deeptutor/services/rag/factory.py:get_pipeline]. Return a pipeline instance for ``name`` (cached when no custom kwargs).
- `list_pipelines() -> List[Dict[str, Any]]` — [deeptutor/services/rag/factory.py:list_pipelines]. Describe the available pipelines for the UI provider picker.
- `engine_preflight(provider: str) -> dict[str, Any]` — [deeptutor/services/rag/preflight.py:engine_preflight]. Run the requirement checks for ``provider`` and return the report.
- `RAGService` — [deeptutor/services/rag/service.py:RAGService]. Unified RAG service that routes to a KB's bound pipeline.
- `RAGService.__init__(self, kb_base_dir: Optional[str]=None, provider: Optional[str]=None)` — [deeptutor/services/rag/service.py:RAGService.__init__].
- `async RAGService.initialize(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/service.py:RAGService.initialize].
- `async RAGService.add_documents(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/service.py:RAGService.add_documents].
- `async RAGService.search(self, query: str, kb_name: str, event_sink=None, rewrite: bool | None=None, **kwargs) -> Dict[str, Any]` — [deeptutor/services/rag/service.py:RAGService.search].
- `async RAGService.delete(self, kb_name: str) -> bool` — [deeptutor/services/rag/service.py:RAGService.delete].
- `RAGPipeline` (Protocol) — [deeptutor/services/rag/pipelines/base.py:RAGPipeline]. A knowledge-base index/retrieve engine bound to a KB by its provider.
- `async RAGPipeline.initialize(self, kb_name: str, file_paths: List[str], **kwargs: Any) -> bool` — [deeptutor/services/rag/pipelines/base.py:RAGPipeline.initialize]. Build a fresh index for ``kb_name`` from ``file_paths``.
- `async RAGPipeline.add_documents(self, kb_name: str, file_paths: List[str], **kwargs: Any) -> bool` — [deeptutor/services/rag/pipelines/base.py:RAGPipeline.add_documents]. Incrementally add ``file_paths`` to ``kb_name``'s existing index.
- `async RAGPipeline.search(self, query: str, kb_name: str, **kwargs: Any) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/base.py:RAGPipeline.search]. Retrieve grounded context for ``query`` from ``kb_name``.
- `async RAGPipeline.delete(self, kb_name: str, **kwargs: Any) -> bool` — [deeptutor/services/rag/pipelines/base.py:RAGPipeline.delete]. Delete ``kb_name`` and any engine-side resources.
- `resolve_kb_mode(kb_base_dir: str | Path, kb_name: Optional[str], provider: str, *, explicit: Any=None, supported: Sequence[str], default: str) -> str` — [deeptutor/services/rag/pipelines/modes.py:resolve_kb_mode].
- `GraphRagNotAvailableError` (RuntimeError) — [deeptutor/services/rag/pipelines/graphrag/config.py:GraphRagNotAvailableError]. Raised when the optional ``graphrag`` dependency is not installed.
- `GraphRagNotConfiguredError` (RuntimeError) — [deeptutor/services/rag/pipelines/graphrag/config.py:GraphRagNotConfiguredError]. Raised when DeepTutor's LLM / embedding config can't back GraphRAG.
- `is_graphrag_available() -> bool` — [deeptutor/services/rag/pipelines/graphrag/config.py:is_graphrag_available]. True when the optional ``graphrag`` package can be imported.
- `normalize_mode(mode: str | None) -> str` — [deeptutor/services/rag/pipelines/graphrag/config.py:normalize_mode]. Coerce a stored ``search_mode`` to a valid GraphRAG search method.
- `graphrag_embedding_api_base(binding: str | None, endpoint: str | None) -> str` — [deeptutor/services/rag/pipelines/graphrag/config.py:graphrag_embedding_api_base]. Translate a DeepTutor embedding endpoint into GraphRAG ``api_base``.
- `ensure_graphrag_embedding_transport(binding: str | None, endpoint: str | None) -> None` — [deeptutor/services/rag/pipelines/graphrag/config.py:ensure_graphrag_embedding_transport]. Reject native embedding transports that GraphRAG cannot call safely.
- `GraphRagQueryConfig` — [deeptutor/services/rag/pipelines/graphrag/config.py:GraphRagQueryConfig]. Query-time knobs read from the persisted ``graphrag.json`` slice.
- `query_config_from_settings() -> GraphRagQueryConfig` — [deeptutor/services/rag/pipelines/graphrag/config.py:query_config_from_settings]. Load GraphRAG query knobs from runtime settings (defaults on any error).
- `build_settings(*, llm_cfg: Any=None, embedding_cfg: Any=None) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/graphrag/config.py:build_settings]. Assemble the GraphRAG ``settings.yaml`` payload from DeepTutor config.
- `write_settings_payload(root_dir: Path, settings: dict[str, Any]) -> Path` — [deeptutor/services/rag/pipelines/graphrag/config.py:write_settings_payload]. Write a previously-built settings snapshot into ``root_dir``.
- `write_settings(root_dir: Path, *, llm_cfg: Any=None, embedding_cfg: Any=None) -> Path` — [deeptutor/services/rag/pipelines/graphrag/config.py:write_settings]. Build and write ``settings.yaml`` into ``root_dir``.
- `GraphRagPipeline` — [deeptutor/services/rag/pipelines/graphrag/pipeline.py:GraphRagPipeline]. Index/retrieve KB content via a local microsoft/graphrag project.
- `GraphRagPipeline.__init__(self, kb_base_dir: Optional[str]=None, **_: Any) -> None` — [deeptutor/services/rag/pipelines/graphrag/pipeline.py:GraphRagPipeline.__init__].
- `async GraphRagPipeline.initialize(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/graphrag/pipeline.py:GraphRagPipeline.initialize].
- `async GraphRagPipeline.add_documents(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/graphrag/pipeline.py:GraphRagPipeline.add_documents].
- `async GraphRagPipeline.search(self, query: str, kb_name: str, **kwargs) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/graphrag/pipeline.py:GraphRagPipeline.search].
- `async GraphRagPipeline.delete(self, kb_name: str, **kwargs) -> bool` — [deeptutor/services/rag/pipelines/graphrag/pipeline.py:GraphRagPipeline.delete].
- `ImaNotConfiguredError` (RuntimeError) — [deeptutor/services/rag/pipelines/ima/config.py:ImaNotConfiguredError]. Raised when a KB is missing the credentials or the knowledge base id.
- `ImaCredentials` — [deeptutor/services/rag/pipelines/ima/config.py:ImaCredentials]. One IMA account's credential pair.
- `ImaCredentials.complete(self) -> bool` — [deeptutor/services/rag/pipelines/ima/config.py:ImaCredentials.complete].
- `ImaConfig` — [deeptutor/services/rag/pipelines/ima/config.py:ImaConfig]. A KB's resolved connection to one Tencent IMA knowledge base.
- `get_account_credentials() -> ImaCredentials` — [deeptutor/services/rag/pipelines/ima/config.py:get_account_credentials]. Load the account-level credential pair, or an empty one.
- `is_ima_configured() -> bool` — [deeptutor/services/rag/pipelines/ima/config.py:is_ima_configured]. Whether account-level credentials are set (flags the engine as ready).
- `config_from_entry(entry: dict[str, Any], *, fallback: Optional[ImaCredentials]=None) -> ImaConfig` — [deeptutor/services/rag/pipelines/ima/config.py:config_from_entry]. Build an :class:`ImaConfig` from a ``kb_config.json`` KB entry.
- `resolve_kb_config(entry: dict[str, Any]) -> ImaConfig` — [deeptutor/services/rag/pipelines/ima/config.py:resolve_kb_config]. ``config_from_entry`` with the account-level credentials as fallback.
- `ImaPipeline` — [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline]. Query a Tencent IMA knowledge base on behalf of a connected KB.
- `ImaPipeline.__init__(self, kb_base_dir: Optional[str]=None, *, client_factory=None, **_: Any) -> None` — [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline.__init__].
- `async ImaPipeline.search(self, query: str, kb_name: str, **kwargs) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline.search].
- `async ImaPipeline.initialize(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline.initialize].
- `async ImaPipeline.add_documents(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline.add_documents].
- `async ImaPipeline.delete(self, kb_name: str, **kwargs) -> bool` — [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline.delete].
- `KiwixPipeline` — [deeptutor/services/rag/pipelines/kiwix/pipeline.py:KiwixPipeline].
- `KiwixPipeline.__init__(self, kb_base_dir: str | None=None, *, client_factory=None, **_: Any) -> None` — [deeptutor/services/rag/pipelines/kiwix/pipeline.py:KiwixPipeline.__init__].
- `async KiwixPipeline.search(self, query: str, kb_name: str, **kwargs: Any) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/kiwix/pipeline.py:KiwixPipeline.search].
- `async KiwixPipeline.initialize(self, kb_name: str, file_paths: list[str], **kwargs: Any) -> bool` — [deeptutor/services/rag/pipelines/kiwix/pipeline.py:KiwixPipeline.initialize].
- `async KiwixPipeline.add_documents(self, kb_name: str, file_paths: list[str], **kwargs: Any) -> bool` — [deeptutor/services/rag/pipelines/kiwix/pipeline.py:KiwixPipeline.add_documents].
- `async KiwixPipeline.delete(self, kb_name: str, **kwargs: Any) -> bool` — [deeptutor/services/rag/pipelines/kiwix/pipeline.py:KiwixPipeline.delete].
- `LightRagNotAvailableError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag/config.py:LightRagNotAvailableError]. Raised when the optional ``lightrag-hku`` dependency is not installed.
- `LightRagNotConfiguredError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag/config.py:LightRagNotConfiguredError]. Raised when DeepTutor's LLM / embedding config can't back LightRAG.
- `is_lightrag_available() -> bool` — [deeptutor/services/rag/pipelines/lightrag/config.py:is_lightrag_available]. True when the native LightRAG SDK can be imported.
- `normalize_mode(mode: str | None) -> str` — [deeptutor/services/rag/pipelines/lightrag/config.py:normalize_mode]. Coerce a stored ``search_mode`` to a valid LightRAG query mode.
- `query_kwargs_from_settings() -> dict` — [deeptutor/services/rag/pipelines/lightrag/config.py:query_kwargs_from_settings]. ``QueryParam`` values from runtime settings.
- `indexing_kwargs_from_settings() -> dict` — [deeptutor/services/rag/pipelines/lightrag/config.py:indexing_kwargs_from_settings]. Native parser-pool knobs from runtime settings.
- `constructor_kwargs_from_settings() -> dict` — [deeptutor/services/rag/pipelines/lightrag/config.py:constructor_kwargs_from_settings]. Direct LightRAG constructor knobs from runtime settings.
- `lightrag_llm_selection_from_settings() -> dict[str, str] | None` — [deeptutor/services/rag/pipelines/lightrag/config.py:lightrag_llm_selection_from_settings]. Return the released query-model selection with its fallback semantics.
- `lightrag_indexing_selection_from_settings() -> dict[str, str] | None` — [deeptutor/services/rag/pipelines/lightrag/config.py:lightrag_indexing_selection_from_settings]. Return the indexing default, rejecting unreadable or partial settings.
- `resolve_lightrag_query_llm_config()` — [deeptutor/services/rag/pipelines/lightrag/config.py:resolve_lightrag_query_llm_config]. Resolve legacy settings, access-checking the active fallback as well.
- `build_llm_model_func(*, io_bridge: OwnerLoopBridge | None=None, llm_config: LLMConfig | None=None, owner: CurrentUser | None=None)` — [deeptutor/services/rag/pipelines/lightrag/config.py:build_llm_model_func]. Wrap DeepTutor's unified LLM callable for LightRAG.
- `build_vision_model_func(*, io_bridge: OwnerLoopBridge | None=None, llm_config: LLMConfig | None=None, owner: CurrentUser | None=None)` — [deeptutor/services/rag/pipelines/lightrag/config.py:build_vision_model_func]. Map rc2 ``image_inputs`` to DeepTutor's vision callable.
- `vision_model_available() -> bool` — [deeptutor/services/rag/pipelines/lightrag/config.py:vision_model_available]. Return whether the active DeepTutor model is explicitly vision-capable.
- `build_embedding_func(*, io_bridge: OwnerLoopBridge | None=None, embedding_config: EmbeddingConfig | None=None) -> EmbeddingFunc` — [deeptutor/services/rag/pipelines/lightrag/config.py:build_embedding_func]. Wrap one captured embedding configuration in LightRAG's adapter.
- `BatchOutcome` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:BatchOutcome].
- `BatchOutcome.complete(self) -> bool` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:BatchOutcome.complete].
- `LightRagBatchError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagBatchError].
- `LightRagBatchError.__init__(self, outcome: BatchOutcome) -> None` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagBatchError.__init__].
- `LightRagNeedsReindexError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagNeedsReindexError]. Raised when an append targets a pre-native LightRAG index.
- `LightRagPipeline` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline].
- `LightRagPipeline.__init__(self, kb_base_dir: Optional[str]=None, **_: Any) -> None` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline.__init__].
- `async LightRagPipeline.initialize(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline.initialize].
- `async LightRagPipeline.add_documents(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline.add_documents].
- `async LightRagPipeline.search(self, query: str, kb_name: str, **kwargs) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline.search].
- `async LightRagPipeline.delete(self, kb_name: str, **kwargs) -> bool` — [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline.delete].
- `model_options() -> dict[str, Any]` — [deeptutor/services/rag/pipelines/lightrag/roles.py:model_options]. Access-filtered choices shared by the editor and runtime validator.
- `resolve_selection(selection: LLMSelection, *, vision: bool=False, provider_default: bool=True) -> LLMConfig` — [deeptutor/services/rag/pipelines/lightrag/roles.py:resolve_selection]. Resolve an accessible model and validate its reasoning and vision support.
- `settings_models(settings: dict[str, Any]) -> LightRagRoleModels | None` — [deeptutor/services/rag/pipelines/lightrag/roles.py:settings_models]. Parse configured role models, returning None for legacy settings.
- `validate_models(models: LightRagRoleModels) -> None` — [deeptutor/services/rag/pipelines/lightrag/roles.py:validate_models]. Validate access and capabilities for the base and all enabled roles.
- `RoleCall` — [deeptutor/services/rag/pipelines/lightrag/roles.py:RoleCall]. Carry a resolved role model, initiating user, and execution limits.
- `runtime_limits(settings: dict[str, Any]) -> dict[str, dict[str, int]]` — [deeptutor/services/rag/pipelines/lightrag/roles.py:runtime_limits]. Resolve per-role concurrency and timeouts, including legacy defaults.
- `resolve_query_roles() -> dict[str, RoleCall]` — [deeptutor/services/rag/pipelines/lightrag/roles.py:resolve_query_roles]. Resolve keyword and query models within the initiating user scope.
- `LightRagServerNotConfiguredError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag_server/config.py:LightRagServerNotConfiguredError]. Raised when a KB has no LightRAG server URL bound to it.
- `LightRagServerConfig` — [deeptutor/services/rag/pipelines/lightrag_server/config.py:LightRagServerConfig]. A KB's resolved connection to an external LightRAG server.
- `normalize_base_url(url: str | None) -> str` — [deeptutor/services/rag/pipelines/lightrag_server/config.py:normalize_base_url]. Trim and drop any trailing slash so endpoint paths join cleanly.
- `config_from_entry(entry: dict[str, Any]) -> LightRagServerConfig` — [deeptutor/services/rag/pipelines/lightrag_server/config.py:config_from_entry]. Build a :class:`LightRagServerConfig` from a ``kb_config.json`` KB entry.
- `LightRagServerPipeline` — [deeptutor/services/rag/pipelines/lightrag_server/pipeline.py:LightRagServerPipeline]. Query an external LightRAG server on behalf of a connected KB.
- `LightRagServerPipeline.__init__(self, kb_base_dir: Optional[str]=None, *, client_factory=None, **_: Any) -> None` — [deeptutor/services/rag/pipelines/lightrag_server/pipeline.py:LightRagServerPipeline.__init__].
- `async LightRagServerPipeline.search(self, query: str, kb_name: str, **kwargs) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/lightrag_server/pipeline.py:LightRagServerPipeline.search].
- `async LightRagServerPipeline.initialize(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/lightrag_server/pipeline.py:LightRagServerPipeline.initialize].
- `async LightRagServerPipeline.add_documents(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/lightrag_server/pipeline.py:LightRagServerPipeline.add_documents].
- `async LightRagServerPipeline.delete(self, kb_name: str, **kwargs) -> bool` — [deeptutor/services/rag/pipelines/lightrag_server/pipeline.py:LightRagServerPipeline.delete].
- `should_show_progress() -> bool` — [deeptutor/services/rag/pipelines/llamaindex/config.py:should_show_progress]. Whether to emit LlamaIndex ``tqdm`` progress bars.
- `RetrievalConfig` — [deeptutor/services/rag/pipelines/llamaindex/config.py:RetrievalConfig]. Runtime retrieval knobs for the LlamaIndex pipeline.
- `VectorIndexConfig` — [deeptutor/services/rag/pipelines/llamaindex/config.py:VectorIndexConfig]. FAISS construction knobs for the next full index build.
- `normalize_retrieval_profile(value: str | None) -> str` — [deeptutor/services/rag/pipelines/llamaindex/config.py:normalize_retrieval_profile]. Return a supported retrieval profile, defaulting to hybrid.
- `normalize_reranker_model(value: str | None) -> str` — [deeptutor/services/rag/pipelines/llamaindex/config.py:normalize_reranker_model]. Return a bounded Hugging Face model identifier (empty disables rerank).
- `normalize_vector_index_type(value: str | None) -> str` — [deeptutor/services/rag/pipelines/llamaindex/config.py:normalize_vector_index_type]. Return a supported vector index type, defaulting to exact flat search.
- `retrieval_config_from_env() -> RetrievalConfig` — [deeptutor/services/rag/pipelines/llamaindex/config.py:retrieval_config_from_env]. Build retrieval config from environment variables.
- `retrieval_config_from_settings() -> RetrievalConfig` — [deeptutor/services/rag/pipelines/llamaindex/config.py:retrieval_config_from_settings]. Build retrieval config from persisted engine settings.
- `vector_index_config_from_settings() -> VectorIndexConfig` — [deeptutor/services/rag/pipelines/llamaindex/config.py:vector_index_config_from_settings]. Build FAISS construction settings, retaining the exact flat default.
- `default_top_k() -> int` — [deeptutor/services/rag/pipelines/llamaindex/config.py:default_top_k]. The configured default number of chunks a retrieval returns.
- `chunk_geometry() -> tuple[int, int]` — [deeptutor/services/rag/pipelines/llamaindex/config.py:chunk_geometry]. The configured ``(chunk_size, chunk_overlap)`` for indexing.
- `image_description_batch_size() -> int` — [deeptutor/services/rag/pipelines/llamaindex/config.py:image_description_batch_size]. Opt-in images per LlamaIndex caption request; one preserves legacy calls.
- `image_description_limits() -> tuple[int, float]` — [deeptutor/services/rag/pipelines/llamaindex/config.py:image_description_limits]. Return the configured vision-call concurrency and per-image timeout.
- `IndexingStallError` (RuntimeError) — [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:IndexingStallError]. Raised when an indexing operation makes no progress for too long.
- `LlamaIndexPipeline` — [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:LlamaIndexPipeline]. Pipeline that indexes and retrieves KB content via LlamaIndex.
- `LlamaIndexPipeline.__init__(self, kb_base_dir: Optional[str]=None, *, signature_provider: SignatureProvider | None=None, document_loader: LlamaIndexDocumentLoader | None=None)` — [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:LlamaIndexPipeline.__init__].
- `async LlamaIndexPipeline.initialize(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:LlamaIndexPipeline.initialize].
- `async LlamaIndexPipeline.search(self, query: str, kb_name: str, **kwargs) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:LlamaIndexPipeline.search].
- `async LlamaIndexPipeline.add_documents(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:LlamaIndexPipeline.add_documents].
- `async LlamaIndexPipeline.delete(self, kb_name: str) -> bool` — [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:LlamaIndexPipeline.delete].
- `is_pageindex_kb(kb_name: str | None) -> bool` — [deeptutor/services/rag/pipelines/pageindex/__init__.py:is_pageindex_kb].
- `validate_pageindex_oss_selection(knowledge_bases: list[str]) -> None` — [deeptutor/services/rag/pipelines/pageindex/__init__.py:validate_pageindex_oss_selection].
- `PageIndexConfig` — [deeptutor/services/rag/pipelines/pageindex/config.py:PageIndexConfig].
- `get_pageindex_config(*, require_key: bool=True) -> PageIndexConfig` — [deeptutor/services/rag/pipelines/pageindex/config.py:get_pageindex_config]. Load the active PageIndex credential.
- `is_pageindex_configured() -> bool` — [deeptutor/services/rag/pipelines/pageindex/config.py:is_pageindex_configured]. Best-effort check used to flag the provider as ready in the UI.
- `is_supported_file(path: str | Path, provider: str=storage.CLOUD_PROVIDER) -> bool` — [deeptutor/services/rag/pipelines/pageindex/pipeline.py:is_supported_file].
- `PageIndexPipeline` — [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline]. Manage one PageIndex provider while preserving DeepTutor's RAG contract.
- `PageIndexPipeline.__init__(self, kb_base_dir: Optional[str]=None, *, client: Optional[PageIndexClient]=None, config_provider=None, provider: str=storage.CLOUD_PROVIDER) -> None` — [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline.__init__].
- `async PageIndexPipeline.initialize(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline.initialize].
- `async PageIndexPipeline.add_documents(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline.add_documents].
- `async PageIndexPipeline.search(self, query: str, kb_name: str, **_kwargs) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline.search]. Fail closed: PageIndex answering must happen inside an agent loop.
- `async PageIndexPipeline.delete(self, kb_name: str, **_kwargs) -> bool` — [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline.delete].
- `WeKnoraNotConfiguredError` (RuntimeError) — [deeptutor/services/rag/pipelines/weknora/config.py:WeKnoraNotConfiguredError]. Raised when a KB lacks the fields needed to reach WeKnora.
- `WeKnoraConfig` — [deeptutor/services/rag/pipelines/weknora/config.py:WeKnoraConfig].
- `normalize_base_url(url: str | None) -> str` — [deeptutor/services/rag/pipelines/weknora/config.py:normalize_base_url].
- `config_from_entry(entry: dict[str, Any]) -> WeKnoraConfig` — [deeptutor/services/rag/pipelines/weknora/config.py:config_from_entry].
- `WeKnoraPipeline` — [deeptutor/services/rag/pipelines/weknora/pipeline.py:WeKnoraPipeline].
- `WeKnoraPipeline.__init__(self, kb_base_dir: Optional[str]=None, *, client_factory=None, **_: Any) -> None` — [deeptutor/services/rag/pipelines/weknora/pipeline.py:WeKnoraPipeline.__init__].
- `async WeKnoraPipeline.search(self, query: str, kb_name: str, **kwargs) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/weknora/pipeline.py:WeKnoraPipeline.search].
- `async WeKnoraPipeline.initialize(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/weknora/pipeline.py:WeKnoraPipeline.initialize].
- `async WeKnoraPipeline.add_documents(self, kb_name: str, file_paths: List[str], **kwargs) -> bool` — [deeptutor/services/rag/pipelines/weknora/pipeline.py:WeKnoraPipeline.add_documents].
- `async WeKnoraPipeline.delete(self, kb_name: str, **kwargs) -> bool` — [deeptutor/services/rag/pipelines/weknora/pipeline.py:WeKnoraPipeline.delete].


### Data shapes

- [deeptutor/services/rag/pipelines/graphrag/config.py:GraphRagQueryConfig]: `response_type: str = 'Multiple Paragraphs'`; `community_level: int = 2`; `dynamic_community_selection: bool = False`.
- [deeptutor/services/rag/pipelines/ima/config.py:ImaCredentials]: `client_id: str = ''`; `api_key: str = ''`.
- [deeptutor/services/rag/pipelines/ima/config.py:ImaConfig]: `client_id: str`; `api_key: str`; `knowledge_base_id: str`.
- [deeptutor/services/rag/pipelines/lightrag/pipeline.py:BatchOutcome]: `requested: int`; `preflight_failed: dict[str, str] = field(default_factory=dict)`; `accepted: int = 0`; `processed: tuple[str, ...] = ()`; `failed: dict[str, str] = field(default_factory=dict)`; `nonterminal: dict[str, str] = field(default_factory=dict)`; `missing: tuple[str, ...] = ()`; `track_id: str = ''`; `vlm_used: bool = False`; `indexing_policy: dict[str, Any] = field(default_factory=dict)`.
- [deeptutor/services/rag/pipelines/lightrag/roles.py:RoleCall]: `config: LLMConfig`; `owner: CurrentUser`; `max_async: int`; `timeout: int`.
- [deeptutor/services/rag/pipelines/lightrag_server/config.py:LightRagServerConfig]: `base_url: str`; `api_key: str`.
- [deeptutor/services/rag/pipelines/llamaindex/config.py:RetrievalConfig]: `profile: str = HYBRID_PROFILE`; `vector_top_k_multiplier: int = 2`; `bm25_top_k_multiplier: int = 2`; `fusion_num_queries: int = 1`; `reranker_model: str = ''`; `rerank_top_k: int = 50`.
- [deeptutor/services/rag/pipelines/llamaindex/config.py:VectorIndexConfig]: `type: str = FLAT_VECTOR_INDEX`; `hnsw_m: int = 32`; `hnsw_ef_construction: int = 200`; `hnsw_ef_search: int = 64`.
- [deeptutor/services/rag/pipelines/pageindex/config.py:PageIndexConfig]: `api_key: str`.
- [deeptutor/services/rag/pipelines/weknora/config.py:WeKnoraConfig]: `base_url: str`; `api_key: str`; `knowledge_base_id: str`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.knowledge.indexing_run`, `deeptutor.knowledge.manager`, `deeptutor.logging`, `deeptutor.logging.process_stream`, `deeptutor.multi_user.context`, `deeptutor.multi_user.knowledge_access`, `deeptutor.multi_user.model_access`, `deeptutor.multi_user.models`, `deeptutor.multi_user.paths`, `deeptutor.runtime.home`, `deeptutor.services.config`, `deeptutor.services.config.embedding_endpoint`, `deeptutor.services.config.knowledge_base_config`, `deeptutor.services.config.lightrag_roles`, `deeptutor.services.embedding`, `deeptutor.services.embedding.client`, `deeptutor.services.embedding.config`, `deeptutor.services.embedding.request_options`, `deeptutor.services.file_io`, `deeptutor.services.llm`, `deeptutor.services.llm.capabilities`, `deeptutor.services.llm.client`, `deeptutor.services.llm.config`, `deeptutor.services.llm.error_mapping`, `deeptutor.services.llm.request_compat`, `deeptutor.services.memory`, `deeptutor.services.memory.trace`, `deeptutor.services.model_selection.llm`, `deeptutor.services.model_selection.reasoning`, `deeptutor.services.model_selection.runtime`, `deeptutor.services.parsing`, `deeptutor.services.path_service`.
- Observed consumers (static absolute imports): `deeptutor_cli/kb.py`, `deeptutor/co_writer/edit_agent.py`, `deeptutor/knowledge/add_documents.py`, `deeptutor/knowledge/indexing_run.py`, `deeptutor/knowledge/initializer.py`, `deeptutor/knowledge/manager.py`, `deeptutor/knowledge/manifest.py`, `deeptutor/knowledge/progress_tracker.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/service.py`, `deeptutor/learning/visual_practice.py`, `deeptutor/reading/captions.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/doctor.py`, `deeptutor/tools/rag_tool.py`, `deeptutor/utils/document_extractor.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/subagents.py`, `deeptutor/book/agents/source_explorer.py`, `deeptutor/book/blocks/_rag_helpers.py`, `deeptutor/capabilities/ima/binding.py`, `deeptutor/capabilities/ima/tools.py`, `deeptutor/capabilities/reading/figure_view.py`, `deeptutor/services/config/knowledge_base_config.py`, `deeptutor/services/config/readiness.py`, `deeptutor/services/github_source/sync.py`, `deeptutor/services/rag/embedding_signature.py`, `deeptutor/services/rag/index_probe.py`, `deeptutor/services/rag/linked_kb.py`, `deeptutor/services/rag/provider_binding.py`, `deeptutor/services/rag/source_pages.py`, `deeptutor/services/rag/source_visuals.py`, `deeptutor/services/rag/visual_assets.py`, `deeptutor/services/rag/visual_coverage.py`, `deeptutor/services/web_source/sync.py`, `deeptutor/services/workspace/kb_move.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/services/rag/pipelines/graphrag/ingestion.py`, `deeptutor/services/rag/pipelines/graphrag/storage.py`, `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py`, `deeptutor/services/rag/pipelines/lightrag/storage.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/llamaindex/storage.py`, `deeptutor/services/rag/pipelines/pageindex/tools.py`.

## Invariants

- Unknown/removed provider names normalize to llamaindex; advertised choices and executable factory support are separate sets [deeptutor/services/rag/factory.py:normalize_provider_name], [deeptutor/services/rag/factory.py:list_pipelines].
- KB provider binding wins over an unrelated current global default [deeptutor/services/rag/service.py:RAGService._resolve_provider].
- PageIndex search returns reasoning_as_retrieval_required with no grounded content; callers must use provider tools within an agent loop [deeptutor/services/rag/service.py:RAGService.search], [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline.search].
- Connected providers reject local initialize/add and return success from delete without deleting the external library/archive [deeptutor/services/rag/pipelines/lightrag_server/pipeline.py:LightRagServerPipeline.delete], [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline.delete], [deeptutor/services/rag/pipelines/weknora/pipeline.py:WeKnoraPipeline.delete], [deeptutor/services/rag/pipelines/kiwix/pipeline.py:KiwixPipeline.delete].
- A successful indexing return must still pass readiness before IndexingRun completes [deeptutor/services/rag/service.py:RAGService._index].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if version is None` | `RuntimeError` — Index output did not pass the provider readiness check. | [deeptutor/services/rag/service.py:RAGService._index] |
| `if provider not in OPENAI_COMPATIBLE_EMBEDDING_BINDINGS` | `GraphRagEmbeddingProviderUnsupportedError` | [deeptutor/services/rag/pipelines/graphrag/config.py:ensure_graphrag_embedding_transport] |
| `if provider == 'gemini' and (not urlsplit(str(endpoint or '')).path.rstrip('/').endswith('/embeddings'))` | `GraphRagEmbeddingProviderUnsupportedError` | [deeptutor/services/rag/pipelines/graphrag/config.py:ensure_graphrag_embedding_transport] |
| `if not gr_config.is_graphrag_available()` | `gr_config.GraphRagNotAvailableError` — GraphRAG is not installed. Install it with `pip install 'deeptutor[graphrag]'` to use GraphRAG knowledge bases. | [deeptutor/services/rag/pipelines/graphrag/pipeline.py:GraphRagPipeline._ensure_available] |
| `if missing` | `ImaNotConfiguredError` | [deeptutor/services/rag/pipelines/ima/config.py:config_from_entry] |
| `if not profile_id or not model_id; if strict` | `ValueError` — The LightRAG LLM selection is incomplete. | [deeptutor/services/rag/pipelines/lightrag/config.py:_lightrag_llm_selection_from_settings] |
| `if selection is None` | `LightRagNotConfiguredError` — Choose an accessible LightRAG model in engine settings. | [deeptutor/services/rag/pipelines/lightrag/config.py:resolve_lightrag_query_llm_config] |
| `if not lr_config.is_lightrag_available()` | `lr_config.LightRagNotAvailableError` — LightRAG is not installed. Install it with `pip install 'deeptutor[rag-lightrag]'` to use LightRAG knowledge bases. | [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline._ensure_available] |
| `if not isinstance(rows, dict)` | `engine.LightRagContractError` — aget_docs_by_track_id must return an object | [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline._reconcile] |
| `if option is None` | `ValueError` — The selected model is unavailable. | [deeptutor/services/rag/pipelines/lightrag/roles.py:resolve_selection] |
| `if config.reasoning_effort; if config.reasoning_effort not in option['supported_reasoning_efforts']` | `ValueError` — The selected model does not support this reasoning effort. | [deeptutor/services/rag/pipelines/lightrag/roles.py:resolve_selection] |
| `if not base_url` | `LightRagServerNotConfiguredError` — This knowledge base is not connected to a LightRAG server (no server URL configured). Re-create it with a valid server URL. | [deeptutor/services/rag/pipelines/lightrag_server/config.py:config_from_entry] |
| `if marker is not None and (not marker.is_set())` | `_worker_busy_error` | [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:_ensure_index_worker_available] |
| `if previous is not None and (not previous.is_set())` | `_worker_busy_error` | [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:_claim_index_worker] |
| `if len(selected) > 1` | `ValueError` | [deeptutor/services/rag/pipelines/pageindex/__init__.py:validate_pageindex_oss_selection] |
| `if require_key and (not api_key)` | `RuntimeError` — PageIndex API key is not configured. Add it under Knowledge → RAG pipeline settings before using a PageIndex knowledge base. | [deeptutor/services/rag/pipelines/pageindex/config.py:get_pageindex_config] |
| `if self.provider == storage.OSS_PROVIDER; if storage_dir is None` | `RuntimeError` — PageIndex OSS requires a resolved Local Library path | [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline._get_client] |
| `if storage_dir is None` | `RuntimeError` | [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline.sdk_client_for_read] |

## Side Effects

Creates/indexes/deletes local KB files or calls external SDK/HTTP services according to provider ownership. Emits progress/raw logs, persists indexing-run state and best-effort memory trace; optional query rewrite uses an LLM. Pipeline instances and provider probes maintain process state; failures preserve provider-specific error_type/needs_reindex distinctions.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/rag`. This command was not run for this documentation task.
