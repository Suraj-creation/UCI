# MarginNote 4 extension

## Overview

A KnowledgeCapability navigates the synced MarginNote library through seven owned tools and a local synchronized store.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/marginnote4/__init__.py](../../deeptutor/capabilities/marginnote4/__init__.py) | MarginNote 4 loop capability -- agentic retrieval over a synced MN4 library. |
| [deeptutor/capabilities/marginnote4/binding.py](../../deeptutor/capabilities/marginnote4/binding.py) | Resolve which connected MarginNote 4 library (if any) the current turn targets. |
| [deeptutor/capabilities/marginnote4/capability.py](../../deeptutor/capabilities/marginnote4/capability.py) | MarginNote 4 loop capability -- agentic retrieval over a synced MN4 library. |
| [deeptutor/capabilities/marginnote4/models.py](../../deeptutor/capabilities/marginnote4/models.py) | Core data models for the MarginNote 4 bridge. |
| [deeptutor/capabilities/marginnote4/prompts/en/system.md](../../deeptutor/capabilities/marginnote4/prompts/en/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/marginnote4/prompts/zh/system.md](../../deeptutor/capabilities/marginnote4/prompts/zh/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/marginnote4/store.py](../../deeptutor/capabilities/marginnote4/store.py) | SQLite-backed storage for synced MarginNote 4 objects. |
| [deeptutor/capabilities/marginnote4/tools.py](../../deeptutor/capabilities/marginnote4/tools.py) | MarginNote 4 tools -- the seam between the chat loop and the synced store. |

## Interface

- `marginnote_binding(context: UnifiedContext) -> dict[str, str] | None` [deeptutor/capabilities/marginnote4/binding.py:marginnote_binding] — Return ``{"name", "db_path"}`` of the selected MN4 KB, or ``None``.
- `marginnote_kb_refs(context: UnifiedContext) -> set[str]` [deeptutor/capabilities/marginnote4/binding.py:marginnote_kb_refs] — Return every selected KB ref that resolves to a connected MN4 library. All MN4 refs are reported so the chat pipeline can exclude them from the ``rag`` surface, exactly like Obsidian vault refs.
- `class MarginNoteCapability(KnowledgeCapability)` [deeptutor/capabilities/marginnote4/capability.py:MarginNoteCapability] — Turn-scoped integration for a connected MarginNote 4 library.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/marginnote4/capability.py:MarginNoteCapability.is_active].
- `owned_kbs(self, context: UnifiedContext) -> set[str]` [deeptutor/capabilities/marginnote4/capability.py:MarginNoteCapability.owned_kbs].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/marginnote4/capability.py:MarginNoteCapability.augment_kwargs].
- `class MarginNoteObject()` [deeptutor/capabilities/marginnote4/models.py:MarginNoteObject] — One synced MarginNote 4 entity. Attributes: object_id: Stable ID from MN4 (its internal ``noteId`` / ``nodeId``). object_type: One of :data:`ALL_TYPES`. title: Display title (note title, card title, node text, doc title). content: Primary text body. For a card this is the front; for an annotation...
- `class SyncBatch()` [deeptutor/capabilities/marginnote4/models.py:SyncBatch] — A batch of objects pushed by a device during incremental sync. Attributes: device_id: The paired device pushing this batch. cursor: Monotonic sync position this batch advances from. objects: New or updated objects since the previous cursor. deleted_ids: IDs tombstoned since the previous cursor.
- `class SyncResult()` [deeptutor/capabilities/marginnote4/models.py:SyncResult] — Outcome of ingesting a :class:`SyncBatch` into the store.
- `class PairedDevice()` [deeptutor/capabilities/marginnote4/models.py:PairedDevice] — A MarginNote 4 device registered with this DeepTutor instance. Attributes: device_id: Stable identifier generated at pairing time. device_name: Human-readable label (e.g. "MacBook Pro", "iPad"). device_kind: ``macos`` or ``ipados``. paired_at: ISO-8601 timestamp. last_seen: ISO-8601 timestamp of ...
- `class LearningEvent()` [deeptutor/capabilities/marginnote4/models.py:LearningEvent] — A study event observed on the MN4 side (Phase 3). Captures a review or study interaction so DeepTutor can track mastery without touching MN4's private FSRS scheduling data. Attributes: event_id: Unique event identifier. object_id: The MN4 object studied (usually a card). event_type: ``review``, `...
- `default_db_path(kb_name: str, *, path_service: Any=None) -> Path` [deeptutor/capabilities/marginnote4/store.py:default_db_path] — Default database location under DeepTutor's data directory. ``path_service`` overrides whose workspace is used. The device-token endpoints carry no session, so they must name the workspace they mean rather than inherit whatever the ambient request context happens to be — see ``api/routers/marginn...
- `resolve_db_path(kb_name: str, *, metadata: dict[str, Any] | None=None, path_service: Any=None) -> Path` [deeptutor/capabilities/marginnote4/store.py:resolve_db_path] — The store a connected MN4 library actually uses. A KB entry may pin ``db_path``; otherwise the path is derived from the name. That rule has three readers — the capability binding, the session endpoints that pair and list devices, and the device endpoints that sync — and a token issued against one...
- `class MarginNoteStore()` [deeptutor/capabilities/marginnote4/store.py:MarginNoteStore] — CRUD + search over synced MN4 objects backed by SQLite. A single store instance serves one connected MarginNote 4 KB. The store owns its SQLite connection and is safe for sequential use from async code (each public method opens a short-lived connection).
- `get(self, object_id: str, *, device_id: str='') -> MarginNoteObject | None` [deeptutor/capabilities/marginnote4/store.py:MarginNoteStore.get] — Fetch a single object by ID.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/marginnote4/tools.py:_MN4Tool.execute].
- `class MarginNoteSearchTool(_MN4Tool)` [deeptutor/capabilities/marginnote4/tools.py:MarginNoteSearchTool] — Full-text search across synced MN4 objects.
- `class MarginNoteReadTool(_MN4Tool)` [deeptutor/capabilities/marginnote4/tools.py:MarginNoteReadTool] — Read a single MN4 object in full.
- `class MarginNoteListTool(_MN4Tool)` [deeptutor/capabilities/marginnote4/tools.py:MarginNoteListTool] — List objects, optionally filtered by type or source document.
- `class MarginNoteDocumentsTool(_MN4Tool)` [deeptutor/capabilities/marginnote4/tools.py:MarginNoteDocumentsTool] — List source documents with their object counts.
- `class MarginNoteLinksTool(_MN4Tool)` [deeptutor/capabilities/marginnote4/tools.py:MarginNoteLinksTool] — Find objects linked to or from a given object.
- `class MarginNoteTagsTool(_MN4Tool)` [deeptutor/capabilities/marginnote4/tools.py:MarginNoteTagsTool] — List all tags ranked by frequency.
- `class MarginNoteCardsTool(_MN4Tool)` [deeptutor/capabilities/marginnote4/tools.py:MarginNoteCardsTool] — List flashcards for review-scope queries.

### Loop-extension binding

Registry name `marginnote4`; [deeptutor/capabilities/marginnote4/capability.py:MarginNoteCapability]. Activation is implemented by [deeptutor/capabilities/marginnote4/capability.py:MarginNoteCapability.is_active]. Return expressions in that implementation: `marginnote_binding(context) is not None`.

Owned tool surface: `marginnote_search`, `marginnote_read`, `marginnote_list`, `marginnote_documents`, `marginnote_links`, `marginnote_tags`, `marginnote_cards`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/marginnote4/capability.py](../../deeptutor/capabilities/marginnote4/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/marginnote4/binding.py](../../deeptutor/capabilities/marginnote4/binding.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/marginnote4/tools.py](../../deeptutor/capabilities/marginnote4/tools.py).
- `deeptutor.knowledge.kb_types`: `deeptutor.knowledge.kb_types`. Import evidence: [deeptutor/capabilities/marginnote4/binding.py](../../deeptutor/capabilities/marginnote4/binding.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/capabilities/marginnote4/binding.py](../../deeptutor/capabilities/marginnote4/binding.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/capabilities/marginnote4/store.py](../../deeptutor/capabilities/marginnote4/store.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.lookup`. Import evidence: [deeptutor/capabilities/marginnote4/capability.py](../../deeptutor/capabilities/marginnote4/capability.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/knowledge/manager.py](../../deeptutor/knowledge/manager.py).

## Invariants

- Selected connected library binding controls activation; _db_path is overwritten server-side. Owned KB refs are excluded from rag. Shared composition still preserves workspace baseline and permitted co-selected rag KBs.

## Side Effects

- Reads synchronized SQLite/library data and local prompt assets; synchronization/persistence operations belong to its store and API consumers.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/marginnote4`. These commands are documented, not executed here.
