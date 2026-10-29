# Knowledge-base lifecycle

## Overview

KnowledgeBaseManager owns the KB catalog and registrations; initializer and DocumentAdder drive provider-specific initial/incremental indexing. IndexingRun records accepted/parsed/failed/published/unknown boundaries under ownership. Manifest enumerates source inventory independently from retrieval.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/knowledge/__init__.py](../../deeptutor/knowledge/__init__.py) | Knowledge base package exports (lazy-loaded). |
| [deeptutor/knowledge/add_documents.py](../../deeptutor/knowledge/add_documents.py) | Incrementally add documents to an existing knowledge base. |
| [deeptutor/knowledge/indexing_run.py](../../deeptutor/knowledge/indexing_run.py) | Durable per-KB indexing state and ownership at reliable boundaries (#1612). |
| [deeptutor/knowledge/initializer.py](../../deeptutor/knowledge/initializer.py) | Knowledge base initialization through the selected RAG provider. |
| [deeptutor/knowledge/kb_types.py](../../deeptutor/knowledge/kb_types.py) | Knowledge-base kind discriminators. |
| [deeptutor/knowledge/manager.py](../../deeptutor/knowledge/manager.py) | Knowledge Base Manager |
| [deeptutor/knowledge/manifest.py](../../deeptutor/knowledge/manifest.py) | Document inventory of a knowledge base — the facts retrieval cannot answer. |
| [deeptutor/knowledge/naming.py](../../deeptutor/knowledge/naming.py) | Knowledge-base name validation helpers. |
| [deeptutor/knowledge/progress_events.py](../../deeptutor/knowledge/progress_events.py) | Application ports used by knowledge indexing to report live progress. |
| [deeptutor/knowledge/progress_tracker.py](../../deeptutor/knowledge/progress_tracker.py) | Progress Tracker - Tracks knowledge base initialization progress |

## Interface

- `class DocumentIndexFailure()` [deeptutor/knowledge/add_documents.py:DocumentIndexFailure] — One file that could not be added to the provider index.
- `class DocumentIndexResult()` [deeptutor/knowledge/add_documents.py:DocumentIndexResult] — Structured incremental-index result. A task can no longer infer success from "no exception": every staged file is explicitly accounted for as either processed or failed.
- `class RawDocumentRemoval()` [deeptutor/knowledge/add_documents.py:RawDocumentRemoval] — Outcome of removing one raw document from a knowledge base.
- `hashes_for_indexed_files(file_paths: list[str], raw_dir: Path) -> dict[str, str]` [deeptutor/knowledge/add_documents.py:hashes_for_indexed_files] — Hash source files already confirmed in an index, keyed by their raw path.
- `remove_raw_document(kb_dir: Path, file_path: Path) -> RawDocumentRemoval` [deeptutor/knowledge/add_documents.py:remove_raw_document] — Delete one staged raw file and drop its indexed-hash record. Deliberately decoupled from :class:`DocumentAdder` (whose constructor requires a ready provider index): a KB stuck in an *error* state often has no index at all, yet its raw/ files must still be removable so the user can drop an unparse...
- `class DocumentAdder()` [deeptutor/knowledge/add_documents.py:DocumentAdder] — Stage and index new files through a KB's bound RAG provider.
- `async add_documents(kb_name: str, source_files: list[str], base_dir: str=DEFAULT_BASE_DIR, api_key: Optional[str]=None, base_url: Optional[str]=None, allow_duplicates: bool=False, accepted_indexing_snapshot=None) -> int` [deeptutor/knowledge/add_documents.py:add_documents] — Convenience function used by CLI wrappers.
- `async main() -> None` [deeptutor/knowledge/add_documents.py:main].
- `class IndexingBusyError(RuntimeError)` [deeptutor/knowledge/indexing_run.py:IndexingBusyError].
- `class IndexingCancelled(RuntimeError)` [deeptutor/knowledge/indexing_run.py:IndexingCancelled].
- `current_run() -> IndexingRun | None` [deeptutor/knowledge/indexing_run.py:current_run].
- `failure_code(exc: BaseException) -> str` [deeptutor/knowledge/indexing_run.py:failure_code].
- `load_run(kb_dir: Path) -> dict[str, Any] | None` [deeptutor/knowledge/indexing_run.py:load_run].
- `visible_run(kb_dir: Path) -> dict[str, Any] | None` [deeptutor/knowledge/indexing_run.py:visible_run] — Pure projection: a crashed owner's in-flight work becomes unknown.
- `class IndexingRun()` [deeptutor/knowledge/indexing_run.py:IndexingRun].
- `request_cancel(kb_dir: Path, task_id: str) -> bool` [deeptutor/knowledge/indexing_run.py:request_cancel].
- `class KnowledgeBaseInitializer()` [deeptutor/knowledge/initializer.py:KnowledgeBaseInitializer] — Knowledge base initializer.
- `async initialize_knowledge_base(kb_name: str, source_files: list[str], base_dir: str='./data/knowledge_bases', api_key: Optional[str]=None, base_url: Optional[str]=None, rag_provider: Optional[str]=None) -> bool` [deeptutor/knowledge/initializer.py:initialize_knowledge_base] — Convenience initializer used by CLI wrappers.
- `async main() -> None` [deeptutor/knowledge/initializer.py:main].
- `is_connected_kb(entry: Any) -> bool` [deeptutor/knowledge/kb_types.py:is_connected_kb] — True for pointer KBs whose data lives outside ``data/knowledge_bases``.
- `supports_rag_retrieval(entry: Any) -> bool` [deeptutor/knowledge/kb_types.py:supports_rag_retrieval] — Whether the ``rag`` tool can retrieve from this KB. True for every ordinary indexed KB and for the connected kinds that resolve to an index or a retrieval API. Callers that need "can I sweep this KB with ``rag_search``?" must ask this rather than :func:`is_connected_kb`, whose answer is about whe...
- `supports_local_raw_files(entry: Any) -> bool` [deeptutor/knowledge/kb_types.py:supports_local_raw_files] — Whether the KB owns a DeepTutor-managed local ``raw/`` directory. Connected KBs are pointers to external resources. Some point at a local folder and others at a remote service, but neither kind participates in DeepTutor's raw-file upload and management API.
- `external_root_of(entry: Any) -> str | None` [deeptutor/knowledge/kb_types.py:external_root_of] — Absolute path a connected KB points at, or ``None`` for ordinary KBs. ``linked`` KBs store it under ``external_path``; ``obsidian`` vaults under the older ``vault_path`` field. One accessor so callers don't care which.
- `file_lock_shared(file_handle)` [deeptutor/knowledge/manager.py:file_lock_shared] — Acquire a shared (read) lock on a file - cross-platform.
- `class KnowledgeBaseManager()` [deeptutor/knowledge/manager.py:KnowledgeBaseManager] — Manager for knowledge bases
- `main()` [deeptutor/knowledge/manager.py:main] — Command-line interface for knowledge base manager
- `class KbDocument()` [deeptutor/knowledge/manifest.py:KbDocument] — One document in a knowledge base.
- `class KbManifest()` [deeptutor/knowledge/manifest.py:KbManifest] — What one knowledge base actually contains, as facts rather than passages.
- `iter_kb_documents(root: Path) -> Iterator[Path]` [deeptutor/knowledge/manifest.py:iter_kb_documents] — Yield the documents under ``root``, recursing into folders. Order is a depth-first walk with every level sorted — a folder's own files before its subfolders — so a truncated listing always shows the top of the tree and repeated calls agree. A *document* is a non-hidden regular file. Hidden entrie...
- `document_root(kb_dir: Path, entry: Mapping[str, Any]) -> Path | None` [deeptutor/knowledge/manifest.py:document_root] — Where ``entry``'s documents live on this machine, or ``None`` if nowhere. Ordinary indexed KBs own ``<kb_dir>/raw``. A connected KB that points at a real folder (``linked``, ``obsidian``) is enumerated in place. A remote LightRAG server and a connected subagent have no local document set at all.
- `build_manifest(*, name: str, kb_dir: Path, entry: Mapping[str, Any] | None=None, limit: int=MANIFEST_NOTE_LIMIT, pattern: str='') -> KbManifest` [deeptutor/knowledge/manifest.py:build_manifest] — Read ``name``'s document inventory off disk. ``entry`` is the KB's ``kb_config.json`` record (provider / status / type); it is read but never trusted for counts, which come from the filesystem. ``pattern`` filters by name — a glob when it contains wildcards, otherwise a case-insensitive substring...
- `render_manifest_note(manifests: Sequence[KbManifest], *, language: str) -> str` [deeptutor/knowledge/manifest.py:render_manifest_note] — The system-prompt block: one line per KB, plus the authority rule. Empty when there is nothing to describe, so the caller can concatenate it unconditionally.
- `render_manifest_report(manifest: KbManifest, *, language: str) -> str` [deeptutor/knowledge/manifest.py:render_manifest_report] — The ``kb_files`` tool's answer for one knowledge base.
- `validate_knowledge_base_name(name: str) -> str` [deeptutor/knowledge/naming.py:validate_knowledge_base_name] — Validate and normalize a user-facing knowledge-base name. Names may contain Unicode letters, spaces, dots, hyphens, underscores, and common punctuation, but must not contain filesystem or URL-reserved separators that would break KB directories or API route paths.
- `install_progress_ports(*, broadcast: ProgressBroadcast | None, emit_task_event: TaskEventEmitter | None) -> None` [deeptutor/knowledge/progress_events.py:install_progress_ports].
- `async broadcast_progress(kb_name: str, progress: dict[str, Any]) -> None` [deeptutor/knowledge/progress_events.py:broadcast_progress].
- `emit_task_progress(task_id: str, progress: dict[str, Any]) -> None` [deeptutor/knowledge/progress_events.py:emit_task_progress].
- `render_message_template(template: str, params: dict[str, object]) -> str` [deeptutor/knowledge/progress_tracker.py:render_message_template] — Fill an i18next-style ``{{name}}`` template with *params*. Progress lines are shown verbatim in the web log box, so they have to be translatable — but the backend has no viewer language (indexing runs as a detached task, and the language of record lives in the browser). So the wire carries the En...
- `class ProgressStage(Enum)` [deeptutor/knowledge/progress_tracker.py:ProgressStage] — Initialization stage
- `visible_progress(progress: dict, kb_dir: Path) -> dict` [deeptutor/knowledge/progress_tracker.py:visible_progress] — A prepared native terminal record is visible only after publication.
- `class ProgressTracker()` [deeptutor/knowledge/progress_tracker.py:ProgressTracker] — Progress tracker

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.marginnote4`: `deeptutor.capabilities.marginnote4.store`. Import evidence: [deeptutor/knowledge/manager.py](../../deeptutor/knowledge/manager.py).
- `deeptutor.multi_user.context`: `deeptutor.multi_user.context`. Import evidence: [deeptutor/knowledge/manager.py](../../deeptutor/knowledge/manager.py).
- `deeptutor.multi_user.models`: `deeptutor.multi_user.models`. Import evidence: [deeptutor/knowledge/initializer.py](../../deeptutor/knowledge/initializer.py).
- `deeptutor.runtime.mode`: `deeptutor.runtime.mode`. Import evidence: [deeptutor/knowledge/progress_tracker.py](../../deeptutor/knowledge/progress_tracker.py).
- `deeptutor.services.config`: `deeptutor.services.config`. Import evidence: [deeptutor/knowledge/add_documents.py](../../deeptutor/knowledge/add_documents.py).
- `deeptutor.services.embedding`: `deeptutor.services.embedding`, `deeptutor.services.embedding.config`. Import evidence: [deeptutor/knowledge/manager.py](../../deeptutor/knowledge/manager.py).
- `deeptutor.services.file_io`: `deeptutor.services.file_io`. Import evidence: [deeptutor/knowledge/add_documents.py](../../deeptutor/knowledge/add_documents.py).
- `deeptutor.services.pocketbase_client`: `deeptutor.services.pocketbase_client`. Import evidence: [deeptutor/knowledge/manager.py](../../deeptutor/knowledge/manager.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.factory`, `deeptutor.services.rag.file_routing`, `deeptutor.services.rag.index_probe`, `deeptutor.services.rag.index_versioning`, `deeptutor.services.rag.provider_binding`, `deeptutor.services.rag.service`, `deeptutor.services.rag.pipelines.lightrag.pipeline`, `deeptutor.services.rag.pipelines.lightrag.indexing_policy`, `deeptutor.services.rag.embedding_signature`, `deeptutor.services.rag.embedding_binding`, `deeptutor.services.rag.pipelines.kiwix.client`, `deeptutor.services.rag.pipelines.lightrag.storage`, `deeptutor.services.rag.pipelines.ima.inventory`. Import evidence: [deeptutor/knowledge/add_documents.py](../../deeptutor/knowledge/add_documents.py).
- `deeptutor.services.setup`: `deeptutor.services.setup.data_volume`. Import evidence: [deeptutor/knowledge/add_documents.py](../../deeptutor/knowledge/add_documents.py).
- `deeptutor.services.web_source`: `deeptutor.services.web_source.crawler`. Import evidence: [deeptutor/knowledge/manager.py](../../deeptutor/knowledge/manager.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.knowledge`, `deeptutor.services.workspace.context`. Import evidence: [deeptutor/knowledge/manager.py](../../deeptutor/knowledge/manager.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py), [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py), [deeptutor/book/agents/source_explorer.py](../../deeptutor/book/agents/source_explorer.py), [deeptutor/book/kb_health.py](../../deeptutor/book/kb_health.py), [deeptutor/capabilities/ima/binding.py](../../deeptutor/capabilities/ima/binding.py), [deeptutor/capabilities/marginnote4/binding.py](../../deeptutor/capabilities/marginnote4/binding.py), [deeptutor/capabilities/obsidian/binding.py](../../deeptutor/capabilities/obsidian/binding.py), [deeptutor/capabilities/subagent/binding.py](../../deeptutor/capabilities/subagent/binding.py), [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).

## Invariants

- Connected KBs are pointers: obsidian, linked, subagent, lightrag_server, ima, weknora, marginnote4 and kiwix. No local raw-file lifecycle is assumed for them; deletion must preserve the external resource. A manifest reports source document counts and index status, not an invented indexed-document total.

## Side Effects

- Reads/writes KB catalog/metadata/indexing journal, stages raw documents, uses file locks and provider indexing/network/model/embedding services. Removal of a raw document drops its hash record but requires later reindexing to clear vectors.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/knowledge/__init__.py deeptutor/knowledge/add_documents.py deeptutor/knowledge/indexing_run.py deeptutor/knowledge/initializer.py deeptutor/knowledge/kb_types.py deeptutor/knowledge/manager.py deeptutor/knowledge/manifest.py deeptutor/knowledge/naming.py deeptutor/knowledge/progress_events.py deeptutor/knowledge/progress_tracker.py`. These commands are documented, not executed here.
