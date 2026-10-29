# services/rag-indexing

## Overview

Indexing support converts source documents into engine-native inputs, preserves source evidence and controls publication/recovery. LlamaIndex chunk/embedding construction, GraphRAG text/JSON compatibility, and native LightRAG frozen ingress/policy/worker ownership are separate mechanisms.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/rag/file_routing.py` | File Type Router ================ |
| `deeptutor/services/rag/pipelines/graphrag/compatibility.py` | Resolve and test GraphRAG completion-model candidates without activating them. |
| `deeptutor/services/rag/pipelines/graphrag/completion_adapter.py` | GraphRAG completion adapter with a strict JSON-object compatibility fallback. |
| `deeptutor/services/rag/pipelines/graphrag/ingestion.py` | Turn raw KB files into plain-text input for GraphRAG. |
| `deeptutor/services/rag/pipelines/graphrag/pandas_compat.py` | Scoped compatibility for stale Pandas/Arrow extension registrations. |
| `deeptutor/services/rag/pipelines/graphrag/provider.py` | Resolve DeepTutor model bindings at the GraphRAG/LiteLLM boundary. |
| `deeptutor/services/rag/pipelines/lightrag/block_policy.py` | Versioned MinerU block policy for LightRAG indexing. |
| `deeptutor/services/rag/pipelines/lightrag/cache_reuse.py` | Seed a rebuild with content-bound LightRAG indexing responses (#1577). |
| `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py` | Immutable model identity for native LightRAG indexing writes. |
| `deeptutor/services/rag/pipelines/lightrag/ingress.py` | Freeze DeepTutor parse results into version-local LightRAG ingress bundles. |
| `deeptutor/services/rag/pipelines/lightrag/parser.py` | LightRAG parser that consumes frozen DeepTutor ingress bundles. |
| `deeptutor/services/rag/pipelines/lightrag/sidecar.py` | Map frozen DeepTutor MinerU blocks to LightRAG's public Sidecar IR. |
| `deeptutor/services/rag/pipelines/lightrag/worker.py` | Event-loop isolation helpers for local LightRAG indexing. |
| `deeptutor/services/rag/pipelines/lightrag/write_lock.py` | One nonblocking writer per knowledge base, shared across worker processes. |
| `deeptutor/services/rag/pipelines/llamaindex/document_loader.py` | Document loading for the LlamaIndex RAG pipeline. |
| `deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py` | LlamaIndex embedding adapter backed by DeepTutor's embedding service. |
| `deeptutor/services/rag/pipelines/llamaindex/ingestion.py` | LlamaIndex ingestion helpers. |

## Interface

LlamaIndexDocumentLoader creates Document/ImageNode objects from shared parser output; ingestion builds transformations and inserts embedded nodes once. CustomEmbedding adapts the scoped DeepTutor embedding client and progress callbacks. GraphRAG ingestion writes plain text; completion adapter validates structured JSON and can retry compatibility without switching the active catalog. LightRAG freeze_document copies digest-verified immutable bundles; the parser loads only verified published bundles and sidecar mapping rejects lossy block conversions. IndexingPolicySnapshot freezes initiating user, role models, limits and embedding config; role access is revalidated at write admission. Worker-loop jobs bridge selected callbacks/awaitables to the service owner loop.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `DocumentType` (Enum) — [deeptutor/services/rag/file_routing.py:DocumentType]. Document type classification.
- `FileClassification` — [deeptutor/services/rag/file_routing.py:FileClassification]. Result of file classification.
- `FileTypeRouter` — [deeptutor/services/rag/file_routing.py:FileTypeRouter]. File type router for the RAG pipeline.
- `async probe_configured_completion_model(profile_id: str, model_id: str) -> dict` — [deeptutor/services/rag/pipelines/graphrag/compatibility.py:probe_configured_completion_model]. Probe one configured model by ID while leaving the active catalog unchanged.
- `async probe_active_completion_model() -> dict` — [deeptutor/services/rag/pipelines/graphrag/compatibility.py:probe_active_completion_model]. Probe the globally active chat model without changing catalog state.
- `clear_capability_cache() -> None` — [deeptutor/services/rag/pipelines/graphrag/completion_adapter.py:clear_capability_cache]. Clear process-local compatibility discoveries; intended for deterministic tests.
- `register_completion_adapter() -> None` — [deeptutor/services/rag/pipelines/graphrag/completion_adapter.py:register_completion_adapter]. Register DeepTutor's completion type through GraphRAG's public factory API.
- `async prepare_input(file_paths: Iterable[str], root_dir: Path, *, source_for_input: dict[str, str] | None=None) -> int` — [deeptutor/services/rag/pipelines/graphrag/ingestion.py:prepare_input]. Write parsed text for each supported file into ``root_dir/input``.
- `prepare_pandas_arrow_extensions() -> None` — [deeptutor/services/rag/pipelines/graphrag/pandas_compat.py:prepare_pandas_arrow_extensions]. Import Pandas Arrow extensions, repairing stale registry entries.
- `resolve_completion_provider(llm_cfg: Any) -> str` — [deeptutor/services/rag/pipelines/graphrag/provider.py:resolve_completion_provider]. Map a resolved DeepTutor provider to the narrow LiteLLM transport GraphRAG needs.
- `resolve_completion_model(llm_cfg: Any) -> str` — [deeptutor/services/rag/pipelines/graphrag/provider.py:resolve_completion_model]. Return the model identifier expected by the selected LiteLLM transport.
- `resolve_completion_call_args(llm_cfg: Any) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/graphrag/provider.py:resolve_completion_call_args]. Return the request options shared by GraphRAG probes and indexing.
- `resolve_persisted_completion_provider(model_config: Any) -> str` — [deeptutor/services/rag/pipelines/graphrag/provider.py:resolve_persisted_completion_provider]. Recover a provider for old DeepTutor GraphRAG settings without rewriting them.
- `BlockPolicyDecision` — [deeptutor/services/rag/pipelines/lightrag/block_policy.py:BlockPolicyDecision]. Sanitized policy outcome plus an independent list for indexing.
- `prepare_content_list(blocks: list[dict[str, Any]], *, engine: str, source_hash: str, parser_signature: str) -> BlockPolicyDecision` — [deeptutor/services/rag/pipelines/lightrag/block_policy.py:prepare_content_list]. Derive the indexable content list without mutating parser-owned blocks.
- `write_decision_ledger(working_dir: Path, document_id: str, ledger: dict[str, Any], *, attempt_id: str | None=None) -> Path` — [deeptutor/services/rag/pipelines/lightrag/block_policy.py:write_decision_ledger]. Persist the accepted decision that corresponds to the current index.
- `write_attempt_ledger(kb_dir: Path, document_id: str, ledger: dict[str, Any], *, outcome: str) -> tuple[Path, str]` — [deeptutor/services/rag/pipelines/lightrag/block_policy.py:write_attempt_ledger]. Persist one immutable policy attempt outside a candidate version.
- `inherit_index_cache(kb_dir: Path, target_root: Path, policy: dict[str, Any]) -> bool` — [deeptutor/services/rag/pipelines/lightrag/cache_reuse.py:inherit_index_cache]. Carry only verified indexing responses into a fresh version workspace.
- `IndexingPolicyError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:IndexingPolicyError]. A pinned model can no longer be used without changing index identity.
- `IndexingModelChangedError` (IndexingPolicyError) — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:IndexingModelChangedError]. The selected catalog entry no longer matches the published fingerprint.
- `EmbeddingMismatchError` (IndexingPolicyError) — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:EmbeddingMismatchError]. The selected embedding does not match the published vector space.
- `IndexingLLMSnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:IndexingLLMSnapshot].
- `freeze_snapshot(selection_value: Any=None, *, policy: str | None=None, require_explicit_user: bool=True) -> IndexingLLMSnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:freeze_snapshot]. Resolve and freeze one access-checked indexing model in the caller scope.
- `pending_policy_for_selection(selection_value: Any) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:pending_policy_for_selection].
- `IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:IndexingPolicySnapshot]. Freeze role identities, runtime limits, and accepted indexing target state.
- `freeze_roles(selection_value: Any=None, *, policy: str=POLICY_PINNED) -> IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:freeze_roles]. Freeze create/rebuild choices; old request bodies still mean one model.
- `freeze_default_snapshot() -> IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:freeze_default_snapshot].
- `snapshot_from_persisted(policy: dict[str, Any]) -> IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:snapshot_from_persisted].
- `revalidate_snapshot(snapshot: IndexingPolicySnapshot) -> IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:revalidate_snapshot]. Refresh credentials and permissions without changing frozen task settings.
- `bind_target(snapshot: IndexingPolicySnapshot, kb_dir: Path, *, protect_contents: bool=False) -> IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:bind_target]. Bind a snapshot to the current index and optionally its content revision.
- `validate_target(snapshot: IndexingPolicySnapshot, kb_dir: Path) -> None` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:validate_target]. Reject a queued write if its bound index, policy, or revision changed.
- `with_image_analysis(snapshot: IndexingPolicySnapshot, requested: bool | None) -> IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:with_image_analysis]. Record the requested image mode, rejecting unavailable pinned vision.
- `effective_policy(kb_dir: Path, *, base_dir: str, kb_name: str) -> dict[str, Any] | None` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:effective_policy]. Return published policy first, then pre-publication pending policy.
- `resolve_write_snapshot(kb_dir: Path, *, base_dir: str, kb_name: str, explicit: IndexingPolicySnapshot | None=None) -> IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:resolve_write_snapshot].
- `with_embedding(snapshot: IndexingPolicySnapshot, *, kb_dir: Path | None=None) -> IndexingPolicySnapshot` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:with_embedding]. Freeze embedding configuration once, before accepting an indexing task.
- `public_rebuild_config(snapshot: IndexingPolicySnapshot, embedding_selection: dict | None=None) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:public_rebuild_config]. Bind the confirmation to resolved identities without exposing credentials.
- `cache_identity(snapshot: IndexingLLMSnapshot) -> str` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:cache_identity].
- `cache_identity_for_config(config: LLMConfig) -> str` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:cache_identity_for_config]. Return a credential-free cache identity for a resolved query model.
- `public_policy(policy: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:public_policy]. Expose provenance without private endpoint or owner metadata.
- `IngressError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag/ingress.py:IngressError]. Raised when an ingress bundle crosses or violates its trust boundary.
- `StagedDocument` — [deeptutor/services/rag/pipelines/lightrag/ingress.py:StagedDocument].
- `ingress_root(working_dir: Path) -> Path` — [deeptutor/services/rag/pipelines/lightrag/ingress.py:ingress_root].
- `pending_root(working_dir: Path) -> Path` — [deeptutor/services/rag/pipelines/lightrag/ingress.py:pending_root].
- `bundles_root(working_dir: Path) -> Path` — [deeptutor/services/rag/pipelines/lightrag/ingress.py:bundles_root].
- `freeze_document(working_dir: Path, source: Path, parsed: ParsedDocument) -> StagedDocument` — [deeptutor/services/rag/pipelines/lightrag/ingress.py:freeze_document]. Copy one parsed document into an immutable, digest-verified bundle.
- `load_verified_bundle(working_dir: Path, canonical_name: str) -> tuple[dict[str, Any], Path]` — [deeptutor/services/rag/pipelines/lightrag/ingress.py:load_verified_bundle]. Load and digest-verify one published bundle by canonical basename.
- `remove_unaccepted(staged: StagedDocument) -> None` — [deeptutor/services/rag/pipelines/lightrag/ingress.py:remove_unaccepted]. Remove only a pre-enqueue source/bundle whose doc_status does not exist.
- `DeepTutorParser` (BaseParser) — [deeptutor/services/rag/pipelines/lightrag/parser.py:DeepTutorParser]. Third-party parser registered as ``deeptutor`` in LightRAG rc2.
- `async DeepTutorParser.parse(self, ctx)` — [deeptutor/services/rag/pipelines/lightrag/parser.py:DeepTutorParser.parse].
- `SidecarMappingError` (ValueError) — [deeptutor/services/rag/pipelines/lightrag/sidecar.py:SidecarMappingError]. Raised when a structured block cannot be represented without data loss.
- `build_ir(manifest: dict[str, Any], bundle: Path)` — [deeptutor/services/rag/pipelines/lightrag/sidecar.py:build_ir]. Return an ``IRDoc`` using only LightRAG's public Sidecar types.
- `_WorkerLoopController.__init__(self) -> None` — [deeptutor/services/rag/pipelines/lightrag/worker.py:_WorkerLoopController.__init__].
- `OwnerLoopBridge` — [deeptutor/services/rag/pipelines/lightrag/worker.py:OwnerLoopBridge]. Run selected awaitables and callbacks on the service event loop.
- `OwnerLoopBridge.__init__(self, loop: asyncio.AbstractEventLoop) -> None` — [deeptutor/services/rag/pipelines/lightrag/worker.py:OwnerLoopBridge.__init__].
- `async OwnerLoopBridge.run(self, factory: Callable[[], Awaitable[T]]) -> T` — [deeptutor/services/rag/pipelines/lightrag/worker.py:OwnerLoopBridge.run]. Await ``factory`` on the owner loop and propagate its result/error.
- `async run_in_worker_loop(job: Callable[[OwnerLoopBridge], Awaitable[T]], *, cancel_grace_seconds: float=DEFAULT_WORKER_CANCEL_GRACE_SECONDS) -> T` — [deeptutor/services/rag/pipelines/lightrag/worker.py:run_in_worker_loop]. Run one local LightRAG job on the process-wide worker event loop.
- `write_ownership(kb_dir: Path) -> Iterator[None]` — [deeptutor/services/rag/pipelines/lightrag/write_lock.py:write_ownership]. Hold exclusive nonblocking write ownership for a knowledge base.
- `LlamaIndexDocumentLoader` — [deeptutor/services/rag/pipelines/llamaindex/document_loader.py:LlamaIndexDocumentLoader]. Convert source files into LlamaIndex ``Document`` / ``ImageNode`` objects.
- `LlamaIndexDocumentLoader.__init__(self, logger=None, image_concurrency: int=6) -> None` — [deeptutor/services/rag/pipelines/llamaindex/document_loader.py:LlamaIndexDocumentLoader.__init__].
- `async LlamaIndexDocumentLoader.load(self, file_paths: Iterable[str], image_progress_callback: Callable[[int, int], None] | None=None, *, kb_dir: Path | None=None, visual_candidates: list[VisualAssetCandidate] | None=None) -> list[Any]` — [deeptutor/services/rag/pipelines/llamaindex/document_loader.py:LlamaIndexDocumentLoader.load].
- `CustomEmbedding` (BaseEmbedding) — [deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py:CustomEmbedding]. Custom LlamaIndex embedding adapter for DeepTutor embedding providers.
- `CustomEmbedding.__init__(self, **kwargs)` — [deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py:CustomEmbedding.__init__].
- `current_embedding()` — [deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py:current_embedding].
- `configure_llamaindex_settings(logger=None) -> None` — [deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py:configure_llamaindex_settings]. Configure LlamaIndex globals for DeepTutor's current embedding config.
- `set_progress_callback(callback) -> None` — [deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py:set_progress_callback]. Bind a callback to this indexing context, not a shared adapter slot.
- `async verify_embedding_connectivity(logger=None) -> None` — [deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py:verify_embedding_connectivity]. Quick smoke-test to catch embedding config/network issues before indexing.
- `build_ingestion_pipeline() -> IngestionPipeline` — [deeptutor/services/rag/pipelines/llamaindex/ingestion.py:build_ingestion_pipeline]. Create the default DeepTutor ingestion pipeline.
- `documents_to_nodes(documents: list[Any], *, show_progress: bool | None=None) -> list[Any]` — [deeptutor/services/rag/pipelines/llamaindex/ingestion.py:documents_to_nodes]. Convert LlamaIndex documents into embedded nodes.
- `create_index_from_documents(documents: list[Any], storage_dir: Path, *, show_progress: bool | None=None) -> tuple[VectorStoreIndex, int]` — [deeptutor/services/rag/pipelines/llamaindex/ingestion.py:create_index_from_documents]. Create and persist a VectorStoreIndex from documents.
- `insert_documents_into_index(index: Any, documents: list[Any], *, show_progress: bool | None=None) -> int` — [deeptutor/services/rag/pipelines/llamaindex/ingestion.py:insert_documents_into_index]. Transform documents once, then insert nodes into an existing index.


### Data shapes

- [deeptutor/services/rag/file_routing.py:FileClassification]: `parser_files: List[str]`; `text_files: List[str]`; `image_files: List[str]`; `unsupported: List[str]`.
- [deeptutor/services/rag/pipelines/lightrag/block_policy.py:BlockPolicyDecision]: `content_list: list[dict[str, Any]]`; `ledger: dict[str, Any] | None`; `unknown_type_counts: tuple[tuple[str, int], ...] = ()`.
- [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:IndexingLLMSnapshot]: `config: LLMConfig`; `owner: CurrentUser`; `policy: str`; `selection: LLMSelection | None`; `descriptor: dict[str, Any]`; `fingerprint: str | None`; `vision_available: bool`.
- [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:IndexingPolicySnapshot]: `extract: IndexingLLMSnapshot`; `vlm: IndexingLLMSnapshot | None`; `policy: str = POLICY_PINNED`; `limits: dict[str, dict[str, int]] = field(default_factory=dict)`; `legacy_policy: dict[str, Any] | None = None`; `target_version: str | None = None`; `target_bound: bool = False`; `target_policy: str | None = None`; `image_analysis: bool | None = None`; `target_revision: str | None = None`; `embedding_config: Any | None = field(default=None, repr=False, compare=False)`.
- [deeptutor/services/rag/pipelines/lightrag/ingress.py:StagedDocument]: `canonical_name: str`; `source_path: Path`; `bundle_dir: Path`; `manifest_path: Path`; `process_options: str`; `chunk_options: dict[str, Any]`; `audit_ledger: dict[str, Any] | None`.
- [deeptutor/services/rag/pipelines/llamaindex/document_loader.py:_ImageSource]: `path: Path`; `origin: Path`; `visual: VisualAssetCandidate | None = None`.
- [deeptutor/services/rag/pipelines/llamaindex/embedding_adapter.py:_IndexingProgress]: `total_batches: int`; `provider_batch_size: int`; `completed_batches: int = 0`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.knowledge.indexing_run`, `deeptutor.knowledge.manager`, `deeptutor.multi_user.context`, `deeptutor.multi_user.model_access`, `deeptutor.multi_user.models`, `deeptutor.multi_user.paths`, `deeptutor.services.config`, `deeptutor.services.config.knowledge_base_config`, `deeptutor.services.config.lightrag_roles`, `deeptutor.services.config.provider_runtime`, `deeptutor.services.config.runtime_settings`, `deeptutor.services.embedding`, `deeptutor.services.embedding.config`, `deeptutor.services.embedding.validation`, `deeptutor.services.file_io`, `deeptutor.services.llm.capabilities`, `deeptutor.services.llm.config`, `deeptutor.services.llm.exceptions`, `deeptutor.services.llm.image_caption_batch`, `deeptutor.services.llm.image_caption_cache`, `deeptutor.services.llm.image_description`, `deeptutor.services.llm.reasoning_params`, `deeptutor.services.model_selection.llm`, `deeptutor.services.model_selection.runtime`, `deeptutor.services.parsing`, `deeptutor.services.parsing.engines.factory`, `deeptutor.services.parsing.engines.formats`, `deeptutor.services.parsing.service`, `deeptutor.services.parsing.types`, `deeptutor.services.provider_registry`, `deeptutor.utils.bibtex_converter`, `deeptutor.utils.document_validator`.
- Observed consumers (static absolute imports): `deeptutor_cli/kb.py`, `deeptutor/co_writer/edit_agent.py`, `deeptutor/knowledge/add_documents.py`, `deeptutor/knowledge/indexing_run.py`, `deeptutor/knowledge/initializer.py`, `deeptutor/knowledge/manager.py`, `deeptutor/knowledge/manifest.py`, `deeptutor/knowledge/progress_tracker.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/service.py`, `deeptutor/learning/visual_practice.py`, `deeptutor/reading/captions.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/doctor.py`, `deeptutor/tools/rag_tool.py`, `deeptutor/utils/document_extractor.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/subagents.py`, `deeptutor/book/agents/source_explorer.py`, `deeptutor/book/blocks/_rag_helpers.py`, `deeptutor/capabilities/ima/binding.py`, `deeptutor/capabilities/ima/tools.py`, `deeptutor/capabilities/reading/figure_view.py`, `deeptutor/services/config/knowledge_base_config.py`, `deeptutor/services/config/readiness.py`, `deeptutor/services/github_source/sync.py`, `deeptutor/services/rag/embedding_signature.py`, `deeptutor/services/rag/index_probe.py`, `deeptutor/services/rag/linked_kb.py`, `deeptutor/services/rag/provider_binding.py`, `deeptutor/services/rag/service.py`, `deeptutor/services/rag/source_pages.py`, `deeptutor/services/rag/source_visuals.py`, `deeptutor/services/rag/visual_assets.py`, `deeptutor/services/rag/visual_coverage.py`, `deeptutor/services/web_source/sync.py`, `deeptutor/services/workspace/kb_move.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/services/rag/pipelines/graphrag/pipeline.py`, `deeptutor/services/rag/pipelines/graphrag/storage.py`, `deeptutor/services/rag/pipelines/ima/pipeline.py`, `deeptutor/services/rag/pipelines/kiwix/pipeline.py`, `deeptutor/services/rag/pipelines/lightrag/pipeline.py`, `deeptutor/services/rag/pipelines/lightrag/storage.py`, `deeptutor/services/rag/pipelines/lightrag_server/pipeline.py`, `deeptutor/services/rag/pipelines/llamaindex/pipeline.py`, `deeptutor/services/rag/pipelines/llamaindex/storage.py`, `deeptutor/services/rag/pipelines/pageindex/__init__.py`, `deeptutor/services/rag/pipelines/pageindex/pipeline.py`, `deeptutor/services/rag/pipelines/pageindex/tools.py`, `deeptutor/services/rag/pipelines/weknora/pipeline.py`.

## Invariants

- LlamaIndex publishes validated visual assets before nodes referencing them, then verifies persisted index/source fingerprints before metadata publication [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:LlamaIndexPipeline.initialize], [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:LlamaIndexPipeline._publish_verified].
- LlamaIndex stall timeout does not kill a synchronous thread. Same-KB retries stay blocked until that worker exits; callbacks go silent and its exception is consumed [deeptutor/services/rag/pipelines/llamaindex/pipeline.py:_run_with_stall_guard].
- LightRAG uses one nonblocking cross-process writer per KB [deeptutor/services/rag/pipelines/lightrag/write_lock.py:write_ownership].
- Frozen ingress uses canonical basenames/digests; verified loads reject tampering [deeptutor/services/rag/pipelines/lightrag/ingress.py:freeze_document], [deeptutor/services/rag/pipelines/lightrag/ingress.py:load_verified_bundle].
- Native batch completeness requires every requested file processed, with no preflight/failed/nonterminal/missing entries. A nonempty track_id alone is insufficient [deeptutor/services/rag/pipelines/lightrag/pipeline.py:BatchOutcome.complete], [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline._run_indexing].
- Cleanup removes only confirmed unaccepted ingress; uncertainty retains staged evidence. Failed accepted work stays available for recovery [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline._run_indexing].
- Existing LightRAG indexes cannot change indexing model on append; legacy/unpublished/corrupt versions require full rebuild [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline.add_documents].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `except (json.JSONDecodeError, TypeError, ValidationError, ValueError); if finish_reason in {'length', 'max_tokens'}` | `GraphRagStructuredOutputTruncatedError` | [deeptutor/services/rag/pipelines/graphrag/completion_adapter.py:_format_response] |
| `except (json.JSONDecodeError, TypeError, ValidationError, ValueError)` | `GraphRagStructuredOutputError` | [deeptutor/services/rag/pipelines/graphrag/completion_adapter.py:_format_response] |
| `if backend in {'openai_codex', 'github_copilot'} or spec.is_oauth` | `GraphRagUnsupportedProviderError` — GraphRAG cannot use this OAuth-only model provider. Choose an API-key profile. | [deeptutor/services/rag/pipelines/graphrag/provider.py:resolve_completion_provider] |
| `if outcome not in {'accepted', 'unknown_types'}` | `ValueError` | [deeptutor/services/rag/pipelines/lightrag/block_policy.py:write_attempt_ledger] |
| `if selection is not None and explicit_user is None and require_explicit_user` | `IndexingPolicyError` — Pinned indexing models require an explicit initiating user scope. | [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:freeze_snapshot] |
| `except (LLMConfigError, PermissionError, ValueError)` | `IndexingPolicyError` | [deeptutor/services/rag/pipelines/lightrag/indexing_policy.py:freeze_snapshot] |
| `if root.is_symlink() or not root.is_dir()` | `IngressError` | [deeptutor/services/rag/pipelines/lightrag/ingress.py:_contained_regular_file] |
| `except ValueError` | `IngressError` | [deeptutor/services/rag/pipelines/lightrag/ingress.py:_contained_regular_file] |
| `if source.is_symlink() or not source.is_file()` | `IngressError` | [deeptutor/services/rag/pipelines/lightrag/parser.py:DeepTutorParser.parse] |
| `if not isinstance(source_record, dict) or digest.hexdigest() != source_record.get('sha256')` | `IngressError` | [deeptutor/services/rag/pipelines/lightrag/parser.py:DeepTutorParser.parse] |
| `if relative.is_absolute() or '..' in relative.parts` | `SidecarMappingError` | [deeptutor/services/rag/pipelines/lightrag/sidecar.py:_resolve_asset] |
| `if len(candidates) > 1` | `SidecarMappingError` | [deeptutor/services/rag/pipelines/lightrag/sidecar.py:_resolve_asset] |
| `else of _WORKER_LOOP is None; if _WORKER_THREAD is None or not _WORKER_THREAD.is_alive()` | `RuntimeError` — LightRAG worker loop stopped; restart DeepTutor. | [deeptutor/services/rag/pipelines/lightrag/worker.py:_worker_loop] |
| `if task is None` | `RuntimeError` — Worker loop has no current task | [deeptutor/services/rag/pipelines/lightrag/worker.py:_WorkerLoopController.bind_current_task] |
| `if kb_dir.is_symlink()` | `IndexingPolicyError` — A writable knowledge-base directory cannot be a symbolic link. | [deeptutor/services/rag/pipelines/lightrag/write_lock.py:write_ownership] |
| `if lock_dir.is_symlink()` | `IndexingPolicyError` — The indexing lock directory cannot be a symbolic link. | [deeptutor/services/rag/pipelines/lightrag/write_lock.py:write_ownership] |
| `if kb_dir is not None and file_path.suffix.lower() == '.pdf'; except (pymupdf.FileDataError, OSError)` | `SourcePageError` | [deeptutor/services/rag/pipelines/llamaindex/document_loader.py:LlamaIndexDocumentLoader._parse_document] |
| `if size > DocumentValidator.MAX_FILE_SIZE` | `OSError` | [deeptutor/services/rag/pipelines/llamaindex/document_loader.py:LlamaIndexDocumentLoader._load_image_payload] |

## Side Effects

Reads/parses source bytes, writes text/ingress/assets/decision ledgers, calls embedding/completion/vision providers and native SDK indexing. Starts worker threads/event loop, locks per KB and invokes progress/file receipts. LightRAG finalize cancels pending tasks on abort; failed candidates can retain accepted evidence. Cache inheritance reuses only content/policy-bound indexing responses.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/rag`. This command was not run for this documentation task.
