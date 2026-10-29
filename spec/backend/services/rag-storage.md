# services/rag-storage

## Overview

RAG storage binds a KB to provider/embedding identity and selects compatible published index versions. New writes use flat version-N directories while older root/nested LlamaIndex layouts remain readable. Provider-owned readiness checks validate actual output instead of treating a directory/metadata marker as a universal ready signal.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/rag/embedding_binding.py` | Per-knowledge-base embedding references and compatible legacy migration. |
| `deeptutor/services/rag/embedding_signature.py` | Embedding-signature helpers for RAG index version selection. |
| `deeptutor/services/rag/index_probe.py` | Provider-owned index readiness probes. |
| `deeptutor/services/rag/index_versioning.py` | Flat per-embedding index versions for knowledge bases. |
| `deeptutor/services/rag/kb_paths.py` | Resolve the on-disk directory backing a knowledge base. |
| `deeptutor/services/rag/linked_kb.py` | Probe an external folder before mounting it as a *linked* knowledge base. |
| `deeptutor/services/rag/provider_binding.py` | Resolve a knowledge base's bound RAG provider. |
| `deeptutor/services/rag/source_pages.py` | Page-bound PDF evidence shared by indexing, tutoring and authorized previews. |
| `deeptutor/services/rag/visual_assets.py` | Verified, parser-independent source images owned by a knowledge base. |
| `deeptutor/services/rag/pipelines/graphrag/storage.py` | On-disk layout for a GraphRAG-backed knowledge base. |
| `deeptutor/services/rag/pipelines/lightrag/storage.py` | On-disk layout for a LightRAG-backed knowledge base. |
| `deeptutor/services/rag/pipelines/llamaindex/storage.py` | Storage operations for the LlamaIndex RAG pipeline. |
| `deeptutor/services/rag/pipelines/llamaindex/vector_store.py` | Vector-store backend selection for the LlamaIndex RAG pipeline. |
| `deeptutor/services/rag/pipelines/pageindex/storage.py` | On-disk manifest for a PageIndex-backed knowledge base. |

## Interface

EmbeddingSignature hashes binding/model/dimension/endpoint/API version and optional role semantics; credentials are resolved from current catalog and are never persisted as binding identity. resolve_bound_provider reads authoritative kb_config before legacy metadata/default. with_kb_embedding resolves/migrates a compatible binding, enters an operation-wide embedding scope and publishes binding only after successful writes. Version resolution and provider probes choose usable versions. Local engine storage owns persisted vector/graph/document structures; PageIndex storage owns provider manifests. VisualAssetStore publishes digest-verified parser-independent evidence and page helpers preserve source locators.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `get_embedding_config(selection=None, *, catalog=None)` — [deeptutor/services/rag/embedding_binding.py:get_embedding_config].
- `uses_bound_embedding(entry: dict) -> bool` — [deeptutor/services/rag/embedding_binding.py:uses_bound_embedding].
- `load_catalog() -> dict` — [deeptutor/services/rag/embedding_binding.py:load_catalog].
- `default_selection(catalog: dict | None=None) -> dict | None` — [deeptutor/services/rag/embedding_binding.py:default_selection].
- `binding_fields(selection: dict, config) -> dict` — [deeptutor/services/rag/embedding_binding.py:binding_fields].
- `migrate_binding(entry: dict, kb_dir: Path, catalog: dict | None=None) -> bool` — [deeptutor/services/rag/embedding_binding.py:migrate_binding]. Pin only when existing evidence identifies a compatible catalog model.
- `binding_status(entry: dict, *, catalog: dict | None=None) -> tuple[str, EmbeddingConfig | None]` — [deeptutor/services/rag/embedding_binding.py:binding_status].
- `entry_signature(entry: dict)` — [deeptutor/services/rag/embedding_binding.py:entry_signature]. Resolve a bound signature, falling back only for unbound legacy KBs.
- `bound_graph_storage_root(kb_dir: Path, provider: str, fallback: Path | None) -> Path | None` — [deeptutor/services/rag/embedding_binding.py:bound_graph_storage_root]. Keep graph reads on a compatible version if publishing a new binding failed.
- `reconcile_bindings(entries: dict, base_dir: Path) -> bool` — [deeptutor/services/rag/embedding_binding.py:reconcile_bindings]. Refresh binding health without touching files or changing index identity.
- `persist_binding(base_dir, kb_name: str, selection: dict, config) -> None` — [deeptutor/services/rag/embedding_binding.py:persist_binding].
- `with_kb_embedding(method)` — [deeptutor/services/rag/embedding_binding.py:with_kb_embedding]. Resolve and isolate the model for the entire async RAG operation.
- `signature_from_config(config: Any) -> EmbeddingSignature` — [deeptutor/services/rag/embedding_signature.py:signature_from_config]. Build a stable RAG index signature from an embedding config object.
- `signature_from_embedding_config() -> EmbeddingSignature | None` — [deeptutor/services/rag/embedding_signature.py:signature_from_embedding_config]. Compute the signature for the currently-active embedding config.
- `embedding_meta_fields() -> dict[str, Any]` — [deeptutor/services/rag/embedding_signature.py:embedding_meta_fields]. Embedding identity fields to stamp into a version's ``meta.json``.
- `ProviderIndexProbe` — [deeptutor/services/rag/index_probe.py:ProviderIndexProbe]. Read-only verdict for one provider storage directory.
- `inspect_provider_index(provider: str | None, storage_dir: str | Path | None) -> ProviderIndexProbe` — [deeptutor/services/rag/index_probe.py:inspect_provider_index]. Inspect one provider storage directory using real provider artifacts.
- `inspect_provider_version(entry: dict[str, Any], provider: str | None) -> ProviderIndexProbe` — [deeptutor/services/rag/index_probe.py:inspect_provider_version]. Inspect a version-list entry for ``provider``.
- `inspect_kb_versions(kb_dir: str | Path, provider: str | None) -> list[dict[str, Any]]` — [deeptutor/services/rag/index_probe.py:inspect_kb_versions]. Return version entries annotated with provider-probe readiness.
- `latest_ready_provider_version(kb_dir: str | Path, provider: str | None) -> dict[str, Any] | None` — [deeptutor/services/rag/index_probe.py:latest_ready_provider_version]. Return the newest provider-ready version, if any.
- `has_ready_provider_index(kb_dir: str | Path, provider: str | None) -> bool` — [deeptutor/services/rag/index_probe.py:has_ready_provider_index]. Return whether ``kb_dir`` has a genuinely ready index for ``provider``.
- `provider_failure_summary(kb_dir: str | Path, provider: str | None, *, limit: int=3, versions: list[dict[str, Any]] | None=None) -> str` — [deeptutor/services/rag/index_probe.py:provider_failure_summary]. Return the first provider-specific failure summary under ``kb_dir``.
- `EmbeddingSignature` — [deeptutor/services/rag/index_versioning.py:EmbeddingSignature]. Stable identity of an embedding configuration.
- `kb_versions_dir(kb_dir: Path) -> Path` — [deeptutor/services/rag/index_versioning.py:kb_versions_dir]. Return the legacy nested versions directory.
- `legacy_storage_dir(kb_dir: Path) -> Path` — [deeptutor/services/rag/index_versioning.py:legacy_storage_dir].
- `list_kb_versions(kb_dir: Path) -> list[dict[str, Any]]` — [deeptutor/services/rag/index_versioning.py:list_kb_versions]. Return all index versions for a KB, newest first.
- `read_version_meta(kb_dir: Path, sig_hash: str) -> Optional[dict[str, Any]]` — [deeptutor/services/rag/index_versioning.py:read_version_meta]. Read metadata for a matching signature from any supported layout.
- `find_matching_version(kb_dir: Path, signature: EmbeddingSignature) -> Optional[dict[str, Any]]` — [deeptutor/services/rag/index_versioning.py:find_matching_version]. Return a ready version whose signature matches ``signature``.
- `version_dir_for_signature(kb_dir: Path, sig_hash: str) -> Path` — [deeptutor/services/rag/index_versioning.py:version_dir_for_signature]. Return the existing flat version dir for a signature, or the next flat dir.
- `storage_dir_for_signature(kb_dir: Path, sig_hash: str) -> Path` — [deeptutor/services/rag/index_versioning.py:storage_dir_for_signature]. Return a storage dir for a signature in any supported layout.
- `write_version_meta(kb_dir: Path, signature: EmbeddingSignature, storage_dir: Path | None=None) -> None` — [deeptutor/services/rag/index_versioning.py:write_version_meta]. Persist metadata next to the LlamaIndex store.
- `resolve_storage_dir_for_read(kb_dir: Path, signature: Optional[EmbeddingSignature]) -> Optional[Path]` — [deeptutor/services/rag/index_versioning.py:resolve_storage_dir_for_read]. Return the storage dir to read for the active embedding signature.
- `resolve_storage_dir_for_write(kb_dir: Path, signature: Optional[EmbeddingSignature]) -> Path` — [deeptutor/services/rag/index_versioning.py:resolve_storage_dir_for_write]. Return the flat storage dir to write for the active embedding signature.
- `resolve_storage_dir_for_rebuild(kb_dir: Path, signature: Optional[EmbeddingSignature], *, publication_guard: bool=False) -> Path` — [deeptutor/services/rag/index_versioning.py:resolve_storage_dir_for_rebuild]. Return a fresh flat storage dir for a full index rebuild.
- `resolve_kb_dir(kb_base_dir: str | Path, kb_name: str) -> Path` — [deeptutor/services/rag/kb_paths.py:resolve_kb_dir]. Return the directory holding ``kb_name``'s index.
- `EmbeddingCompat` — [deeptutor/services/rag/linked_kb.py:EmbeddingCompat].
- `ProbeResult` — [deeptutor/services/rag/linked_kb.py:ProbeResult].
- `provider_is_linkable(provider: str) -> bool` — [deeptutor/services/rag/linked_kb.py:provider_is_linkable].
- `allowed_link_roots() -> list[Path]` — [deeptutor/services/rag/linked_kb.py:allowed_link_roots]. Resolved allowlist of roots a linked folder may live under (may be empty).
- `assert_path_allowed(folder_path: str) -> Path` — [deeptutor/services/rag/linked_kb.py:assert_path_allowed]. Resolve ``folder_path`` and enforce the optional root allowlist.
- `probe_linked_folder(folder_path: str, provider: str) -> ProbeResult` — [deeptutor/services/rag/linked_kb.py:probe_linked_folder]. Inspect ``folder_path`` for a ready ``provider`` index.
- `load_kb_config_entry(kb_base_dir: str | Path, kb_name: str) -> dict[str, Any]` — [deeptutor/services/rag/provider_binding.py:load_kb_config_entry]. Return the raw ``kb_config.json`` entry for ``kb_name``, if present.
- `load_metadata_provider(kb_base_dir: str | Path, kb_name: str) -> str | None` — [deeptutor/services/rag/provider_binding.py:load_metadata_provider]. Return the provider stored in legacy ``metadata.json``, if present.
- `resolve_bound_provider(kb_base_dir: str | Path, kb_name: str | None) -> str` — [deeptutor/services/rag/provider_binding.py:resolve_bound_provider]. Resolve the provider DeepTutor has bound to a KB.
- `SourcePageError` (ValueError) — [deeptutor/services/rag/source_pages.py:SourcePageError]. A safe, user-facing source resolution failure.
- `SourceRef` (BaseModel) — [deeptutor/services/rag/source_pages.py:SourceRef].
- `source_digest(path: Path) -> str` — [deeptutor/services/rag/source_pages.py:source_digest].
- `resolve_source(ref: SourceRef) -> Path` — [deeptutor/services/rag/source_pages.py:resolve_source].
- `render_source_page(ref: SourceRef) -> bytes` — [deeptutor/services/rag/source_pages.py:render_source_page].
- `preview_url(ref: SourceRef) -> str` — [deeptutor/services/rag/source_pages.py:preview_url].
- `public_source(ref: SourceRef) -> dict[str, Any]` — [deeptutor/services/rag/source_pages.py:public_source].
- `build_pdf_documents(path: Path, parsed: Any, kb_dir: Path) -> list[Any]` — [deeptutor/services/rag/source_pages.py:build_pdf_documents]. Prefer located IR; native PDF pages provide physical locators otherwise.
- `persist_page_catalog(documents: list[Any], storage_dir: Path) -> None` — [deeptutor/services/rag/source_pages.py:persist_page_catalog].
- `legacy_page_index(kb_dir: Path, storage_dir: Path, document_keys: list[str] | None, *, build: bool=False) -> Path` — [deeptutor/services/rag/source_pages.py:legacy_page_index]. Compatibility sidecar: native page text + cached IR, no OCR or embedding.
- `source_key_for(kb_dir: Path, source: Path) -> str` — [deeptutor/services/rag/visual_assets.py:source_key_for].
- `VisualAssetCandidate` — [deeptutor/services/rag/visual_assets.py:VisualAssetCandidate].
- `collect_visual_assets(parsed: ParsedDocument, source: Path, kb_dir: Path) -> list[VisualAssetCandidate]` — [deeptutor/services/rag/visual_assets.py:collect_visual_assets]. Normalize extracted PDF/EPUB images with provenance and byte identity.
- `VisualAssetStore` — [deeptutor/services/rag/visual_assets.py:VisualAssetStore]. KB-scoped immutable image files plus an atomically replaced manifest.
- `VisualAssetStore.__init__(self, kb_dir: Path)` — [deeptutor/services/rag/visual_assets.py:VisualAssetStore.__init__].
- `VisualAssetStore.read(self, asset_id: str) -> tuple[dict[str, Any], bytes] | None` — [deeptutor/services/rag/visual_assets.py:VisualAssetStore.read].
- `input_dir(root_dir: Path) -> Path` — [deeptutor/services/rag/pipelines/graphrag/storage.py:input_dir].
- `output_dir(root_dir: Path) -> Path` — [deeptutor/services/rag/pipelines/graphrag/storage.py:output_dir].
- `has_output(root_dir: Path | None) -> bool` — [deeptutor/services/rag/pipelines/graphrag/storage.py:has_output]. True when GraphRAG has produced at least its core parquet tables.
- `indexed_input_names(root_dir: Path) -> set[str]` — [deeptutor/services/rag/pipelines/graphrag/storage.py:indexed_input_names]. Input filenames with persisted GraphRAG text units; empty on unknown output.
- `write_meta(root_dir: Path) -> None` — [deeptutor/services/rag/pipelines/graphrag/storage.py:write_meta]. Write a flat-layout ``meta.json`` so the version is listed as ready.
- `working_dir(root_dir: Path) -> Path` — [deeptutor/services/rag/pipelines/lightrag/storage.py:working_dir]. LightRAG's working dir == the version-N root.
- `has_output(root_dir: Path | None) -> bool` — [deeptutor/services/rag/pipelines/lightrag/storage.py:has_output]. True when LightRAG has at least one successfully indexed document.
- `failure_summary(root_dir: Path | None, *, limit: int=3) -> str` — [deeptutor/services/rag/pipelines/lightrag/storage.py:failure_summary]. Return a short human-readable summary of failed LightRAG documents.
- `document_error(root_dir: Path | None, doc_id: str) -> str` — [deeptutor/services/rag/pipelines/lightrag/storage.py:document_error]. Return the stored LightRAG error for one document, if present.
- `has_any_doc_status(root_dir: Path | None) -> bool` — [deeptutor/services/rag/pipelines/lightrag/storage.py:has_any_doc_status].
- `meta_is_native_published(root_dir: Path | None) -> bool` — [deeptutor/services/rag/pipelines/lightrag/storage.py:meta_is_native_published].
- `read_published_policy(root_dir: Path | None) -> dict[str, Any] | None` — [deeptutor/services/rag/pipelines/lightrag/storage.py:read_published_policy].
- `latest_published_root(kb_dir: Path) -> Path | None` — [deeptutor/services/rag/pipelines/lightrag/storage.py:latest_published_root]. Return the newest native published version, ignoring failed candidates.
- `published_root_for_embedding(kb_dir: Path, signature: str | None) -> Path | None` — [deeptutor/services/rag/pipelines/lightrag/storage.py:published_root_for_embedding]. Find provenance for the recorded binding, even after catalog identity drift.
- `embedding_matches(root_dir: Path, signature: EmbeddingSignature | None) -> bool` — [deeptutor/services/rag/pipelines/lightrag/storage.py:embedding_matches]. Compare the published vector identity, never just its dimension.
- `require_compatible_embedding(root_dir: Path, config: EmbeddingConfig) -> None` — [deeptutor/services/rag/pipelines/lightrag/storage.py:require_compatible_embedding]. Reject reads and appends when the published embedding identity differs.
- `write_meta(root_dir: Path, *, indexing_policy: dict[str, Any] | None=None, embedding_config: EmbeddingConfig | None=None) -> None` — [deeptutor/services/rag/pipelines/lightrag/storage.py:write_meta]. Write a flat-layout ``meta.json`` so the version lists as ready.
- `AddStoragePlan` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:AddStoragePlan].
- `cleanup_failed_version_dir(storage_dir: Path) -> bool` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:cleanup_failed_version_dir]. Remove an empty flat version dir created by a failed indexing attempt.
- `resolve_add_storage_plan(kb_dir: Path, signature: EmbeddingSignature | None) -> AddStoragePlan` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:resolve_add_storage_plan]. Choose existing/new storage dirs for incremental adds.
- `create_index(documents: list[Any], storage_dir: Path, *, show_progress: bool | None=None) -> int` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:create_index].
- `insert_documents(existing_storage: Path, storage_dir: Path, documents: list[Any]) -> int` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:insert_documents].
- `validate_storage_embeddings(storage_dir: Path) -> None` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:validate_storage_embeddings]. Validate persisted vector-store files without running a retrieval.
- `clear_index_cache() -> None` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:clear_index_cache]. Drop all cached indexes (used by tests and after destructive edits).
- `prune_index_cache() -> int` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:prune_index_cache]. Drop indexes idle past the single-user warm window.
- `retrieve_nodes(storage_dir: Path, query: str, *, top_k: int=5, document_keys: list[str] | None=None) -> list[Any]` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:retrieve_nodes].
- `delete_kb_dir(kb_dir: Path) -> bool` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:delete_kb_dir].
- `verify_persisted_index(storage_dir: Path) -> None` — [deeptutor/services/rag/pipelines/llamaindex/storage.py:verify_persisted_index].
- `faiss_available() -> bool` — [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:faiss_available]. True when both the FAISS library and its LlamaIndex integration import.
- `faiss_write_index(index: Any, persist_path: str) -> None` — [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:faiss_write_index]. Persist a FAISS index through a Python byte stream (Unicode-path safe).
- `faiss_read_index(persist_path: str) -> Any` — [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:faiss_read_index]. Load a FAISS index written by :func:`faiss_write_index` (or stock FAISS).
- `new_faiss_storage_context(dimension: int, index_config: VectorIndexConfig | None=None) -> Optional[StorageContext]` — [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:new_faiss_storage_context]. Return a StorageContext whose default store is a fresh cosine FAISS index.
- `storage_context_for_nodes(nodes: list[Any], index_config: VectorIndexConfig | None=None) -> Optional[StorageContext]` — [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:storage_context_for_nodes]. Choose the write-time StorageContext for a set of embedded nodes.
- `detect_backend(storage_dir: Path) -> str` — [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:detect_backend]. Detect a persisted index's vector backend from its default store file.
- `load_index(storage_dir: Path) -> Any` — [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:load_index]. Load a persisted index for retrieval.
- `manifest_path(storage_dir: Path) -> Path` — [deeptutor/services/rag/pipelines/pageindex/storage.py:manifest_path].
- `read_manifest(storage_dir: Path | None, *, provider: str=CLOUD_PROVIDER) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/pageindex/storage.py:read_manifest].
- `write_manifest(storage_dir: Path, manifest: dict[str, Any]) -> None` — [deeptutor/services/rag/pipelines/pageindex/storage.py:write_manifest].
- `write_meta(storage_dir: Path, *, provider: str=CLOUD_PROVIDER) -> None` — [deeptutor/services/rag/pipelines/pageindex/storage.py:write_meta]. Write a flat-layout ``meta.json`` so the version is listed as ready.
- `doc_entries(manifest: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/pageindex/storage.py:doc_entries].
- `doc_ids(manifest: dict[str, Any]) -> list[str]` — [deeptutor/services/rag/pipelines/pageindex/storage.py:doc_ids].
- `upsert_doc(manifest: dict[str, Any], file_name: str, doc_id: str, *, size: int | None=None) -> None` — [deeptutor/services/rag/pipelines/pageindex/storage.py:upsert_doc].
- `remove_doc(manifest: dict[str, Any], file_name: str) -> dict[str, Any] | None` — [deeptutor/services/rag/pipelines/pageindex/storage.py:remove_doc].
- `sdk_storage_path(storage_dir: Path) -> Path` — [deeptutor/services/rag/pipelines/pageindex/storage.py:sdk_storage_path].


### Data shapes

- [deeptutor/services/rag/index_probe.py:ProviderIndexProbe]: `provider: str`; `storage_dir: str | None`; `ready: bool`; `failure_summary: str = ''`; `doc_count: int | None = None`; `diagnostics: dict[str, Any] = field(default_factory=dict)`.
- [deeptutor/services/rag/index_versioning.py:EmbeddingSignature]: `binding: str`; `model: str`; `dimension: int`; `base_url: str`; `api_version: str`; `role_semantics: str = ''`.
- [deeptutor/services/rag/linked_kb.py:EmbeddingCompat]: `compatible: Optional[bool] = None`; `index_model: Optional[str] = None`; `current_model: Optional[str] = None`.
- [deeptutor/services/rag/linked_kb.py:ProbeResult]: `provider: str`; `external_path: str`; `ok: bool = False`; `version: Optional[str] = None`; `doc_count: Optional[int] = None`; `embedding: EmbeddingCompat = field(default_factory=EmbeddingCompat)`; `warnings: list[str] = field(default_factory=list)`; `error: Optional[str] = None`.
- [deeptutor/services/rag/visual_assets.py:VisualAssetCandidate]: `path: Path`; `record: dict[str, Any]`.
- [deeptutor/services/rag/pipelines/llamaindex/storage.py:AddStoragePlan]: `existing_storage: Path | None`; `storage_dir: Path`.
- [deeptutor/services/rag/pipelines/llamaindex/storage.py:_CachedIndex]: `index: Any`; `last_used: float`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.knowledge.kb_types`, `deeptutor.multi_user.knowledge_access`, `deeptutor.services.config`, `deeptutor.services.config.knowledge_base_config`, `deeptutor.services.embedding`, `deeptutor.services.embedding.config`, `deeptutor.services.embedding.validation`, `deeptutor.services.file_io`, `deeptutor.services.parsing`, `deeptutor.services.parsing.engines.factory`, `deeptutor.services.parsing.types`, `deeptutor.services.path_service`.
- Observed consumers (static absolute imports): `deeptutor_cli/kb.py`, `deeptutor/co_writer/edit_agent.py`, `deeptutor/knowledge/add_documents.py`, `deeptutor/knowledge/indexing_run.py`, `deeptutor/knowledge/initializer.py`, `deeptutor/knowledge/manager.py`, `deeptutor/knowledge/manifest.py`, `deeptutor/knowledge/progress_tracker.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/service.py`, `deeptutor/learning/visual_practice.py`, `deeptutor/reading/captions.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/doctor.py`, `deeptutor/tools/rag_tool.py`, `deeptutor/utils/document_extractor.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/subagents.py`, `deeptutor/book/agents/source_explorer.py`, `deeptutor/book/blocks/_rag_helpers.py`, `deeptutor/capabilities/ima/binding.py`, `deeptutor/capabilities/ima/tools.py`, `deeptutor/capabilities/reading/figure_view.py`, `deeptutor/services/config/knowledge_base_config.py`, `deeptutor/services/config/readiness.py`, `deeptutor/services/github_source/sync.py`, `deeptutor/services/rag/service.py`, `deeptutor/services/rag/source_visuals.py`, `deeptutor/services/rag/visual_coverage.py`, `deeptutor/services/web_source/sync.py`, `deeptutor/services/workspace/kb_move.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/services/rag/pipelines/graphrag/ingestion.py`, `deeptutor/services/rag/pipelines/graphrag/pipeline.py`, `deeptutor/services/rag/pipelines/ima/pipeline.py`, `deeptutor/services/rag/pipelines/kiwix/pipeline.py`, `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py`, `deeptutor/services/rag/pipelines/lightrag/pipeline.py`, `deeptutor/services/rag/pipelines/lightrag_server/pipeline.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/llamaindex/pipeline.py`, `deeptutor/services/rag/pipelines/pageindex/__init__.py`, `deeptutor/services/rag/pipelines/pageindex/pipeline.py`, `deeptutor/services/rag/pipelines/pageindex/tools.py`, `deeptutor/services/rag/pipelines/weknora/pipeline.py`.

## Invariants

- A global default change never silently changes an existing embedding binding; missing/unconfigured/changed bindings fail with actionable states. Legacy migration pins only an unambiguous compatible identity [deeptutor/services/rag/embedding_binding.py:migrate_binding], [deeptutor/services/rag/embedding_binding.py:binding_status].
- Graph reads remain on a compatible bound version; an incompatible published candidate cannot supersede it merely because it is newer [deeptutor/services/rag/embedding_binding.py:bound_graph_storage_root].
- Native LightRAG publication requires schema-2 metadata, published state and actual processed output; ingress/status without metadata remains unpublished [deeptutor/services/rag/index_versioning.py:_entry_from_flat_version].
- LightRAG compares full embedding identity, not dimension alone [deeptutor/services/rag/pipelines/lightrag/storage.py:require_compatible_embedding].
- LightRAG binding validate/publish callbacks run under write ownership; failure to publish a new binding withdraws only the new meta marker while retaining its data and previous version [deeptutor/services/rag/embedding_binding.py:with_kb_embedding], [deeptutor/services/rag/pipelines/lightrag/pipeline.py:LightRagPipeline._publish_new_version].
- PageIndex local manifests track filename→provider doc id; Cloud deletion is best effort and OSS library data is local [deeptutor/services/rag/pipelines/pageindex/storage.py:write_manifest], [deeptutor/services/rag/pipelines/pageindex/pipeline.py:PageIndexPipeline.delete].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if selection; if status == 'missing'` | `ValueError` — The embedding model bound to this knowledge base was deleted. Select another embedding model to re-index it. | [deeptutor/services/rag/embedding_binding.py:with_kb_embedding.wrapped] |
| `if selection; if status == 'unconfigured'` | `ValueError` — The bound embedding model is not configured. Check its provider settings. | [deeptutor/services/rag/embedding_binding.py:with_kb_embedding.wrapped] |
| `if not folder.exists()` | `ValueError` | [deeptutor/services/rag/linked_kb.py:assert_path_allowed] |
| `if not folder.is_dir()` | `ValueError` | [deeptutor/services/rag/linked_kb.py:assert_path_allowed] |
| `if path is None or path.suffix.lower() != '.pdf'` | `SourcePageError` — The selected PDF is unavailable or access was revoked. | [deeptutor/services/rag/source_pages.py:resolve_source] |
| `if source_digest(path) != ref.source_digest` | `SourcePageError` — The source document has changed. Refresh its index before continuing. | [deeptutor/services/rag/source_pages.py:resolve_source] |
| `if self.root.is_symlink() or not self.root.resolve().is_relative_to(self.kb_dir.resolve())` | `OSError` — Visual asset directory escapes knowledge base | [deeptutor/services/rag/visual_assets.py:VisualAssetStore._read_manifest] |
| `if self.manifest_path.is_symlink()` | `OSError` — Visual asset manifest must not be a symbolic link | [deeptutor/services/rag/visual_assets.py:VisualAssetStore._read_manifest] |
| `if not embedding_matches(root_dir, signature_from_config(config))` | `EmbeddingMismatchError` — The current embedding configuration does not match this LightRAG index. Restore the original embedding configuration or rebuild with the current embedding before querying or adding | [deeptutor/services/rag/pipelines/lightrag/storage.py:require_compatible_embedding] |
| `except ValueError` | `ValueError` | [deeptutor/services/rag/pipelines/llamaindex/storage.py:_validate_embedding_dict] |
| `except ValueError` | `ValueError` | [deeptutor/services/rag/pipelines/llamaindex/storage.py:_validate_persisted_embeddings] |
| `if fs is not None and (not isinstance(fs, LocalFileSystem))` | `NotImplementedError` — FAISS only supports local storage for now. | [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:_cosine_faiss_cls._CosineFaissVectorStore.persist] |
| `if fs is not None and (not isinstance(fs, LocalFileSystem))` | `NotImplementedError` — FAISS only supports local storage for now. | [deeptutor/services/rag/pipelines/llamaindex/vector_store.py:_cosine_faiss_cls._CosineFaissVectorStore.from_persist_path] |

## Side Effects

Reads/writes KB config, version metadata, engine doc/vector/graph/status stores, PageIndex manifests and immutable visual/source assets. Rebuild allocates candidates; cleanup/delete removes local engine data according to pipeline policy. Embedding binding reconciliation mutates health metadata without changing index identity. Index caches load/evict persisted indexes; probes read files/provider output. Linked-KB probing examines external directories before mounting them.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/rag`. This command was not run for this documentation task.
