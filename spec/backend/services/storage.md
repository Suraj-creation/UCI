# services/storage

## Overview

Session attachments and the reusable File Library have separate storage lifetimes. Execution hosts bytes before extraction and keeps stable URLs; the library deduplicates content and supports soft-delete/restore/explicit hard-delete.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/storage/__init__.py` | Package exports, imports, and module constants; no locally defined class/function. |
| `deeptutor/services/storage/attachment_store.py` | Persistent storage for chat attachments. |
| `deeptutor/services/storage/file_library.py` | Persistent File Library — reusable file storage across conversations (issue #1437). |

## Interface

`AttachmentStore` defines async byte persistence; `LocalDiskAttachmentStore` confines paths and materializes legacy session uploads into a selected workspace. `FileLibraryStore` stores scoped SQLite metadata plus files.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `AttachmentStore` (Protocol) — [deeptutor/services/storage/attachment_store.py:AttachmentStore]. Storage backend for chat attachments.
- `async AttachmentStore.put(self, *, session_id: str, attachment_id: str, filename: str, data: bytes, mime_type: str='') -> str` — [deeptutor/services/storage/attachment_store.py:AttachmentStore.put]. Persist *data* and return a public URL the frontend can fetch.
- `AttachmentStore.resolve_path(self, *, session_id: str, attachment_id: str, filename: str) -> Path | None` — [deeptutor/services/storage/attachment_store.py:AttachmentStore.resolve_path]. Return the absolute path on disk for an attachment, or ``None`` if it does not exist or escapes the storage root.
- `LocalDiskAttachmentStore` — [deeptutor/services/storage/attachment_store.py:LocalDiskAttachmentStore]. Default :class:`AttachmentStore` backend writing to local disk.
- `LocalDiskAttachmentStore.__init__(self, root: Path | None=None, *, legacy_root: Path | None=None) -> None` — [deeptutor/services/storage/attachment_store.py:LocalDiskAttachmentStore.__init__].
- `async LocalDiskAttachmentStore.put(self, *, session_id: str, attachment_id: str, filename: str, data: bytes, mime_type: str='') -> str` — [deeptutor/services/storage/attachment_store.py:LocalDiskAttachmentStore.put].
- `LocalDiskAttachmentStore.resolve_path(self, *, session_id: str, attachment_id: str, filename: str) -> Path | None` — [deeptutor/services/storage/attachment_store.py:LocalDiskAttachmentStore.resolve_path].
- `get_attachment_store() -> AttachmentStore` — [deeptutor/services/storage/attachment_store.py:get_attachment_store]. Return the process-wide :class:`AttachmentStore`.
- `reset_attachment_store() -> None` — [deeptutor/services/storage/attachment_store.py:reset_attachment_store]. Reset the singleton — only meant for tests.
- `FileLibraryStore` — [deeptutor/services/storage/file_library.py:FileLibraryStore]. Persistent file library store.
- `FileLibraryStore.__init__(self, db_path: Path, root: Path | None=None) -> None` — [deeptutor/services/storage/file_library.py:FileLibraryStore.__init__].
- `FileLibraryStore.resolve_path(self, file_id: str) -> Path | None` — [deeptutor/services/storage/file_library.py:FileLibraryStore.resolve_path]. Return the absolute Path to the stored file, or None if not found / deleted.
- `get_file_library_store() -> FileLibraryStore` — [deeptutor/services/storage/file_library.py:get_file_library_store]. Return the FileLibraryStore singleton scoped to the current user.
- `reset_file_library_store() -> None` — [deeptutor/services/storage/file_library.py:reset_file_library_store]. Clear the process-wide singleton (for testing).

## Depends on / used by

- Direct internal import boundaries: `deeptutor.partners.helpers`, `deeptutor.services.config`, `deeptutor.services.path_service`, `deeptutor.services.workspace`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.models`.
- Observed consumers (static absolute imports): `deeptutor/api/routers/attachments.py`, `deeptutor/api/routers/file_library.py`, `deeptutor/api/routers/file_preview.py`, `deeptutor/api/routers/question_notebook.py`, `deeptutor/api/routers/quiz_judge.py`, `deeptutor/api/routers/sessions.py`, `deeptutor/services/llm/multimodal.py`, `deeptutor/services/session/attachment_parsing.py`, `deeptutor/services/subagent/images.py`, `deeptutor/services/workspace/data_migration.py`, `deeptutor/services/session/turns/executor.py`.

## Invariants

- Missing/escaping attachment paths resolve to no path and escaping writes fail [deeptutor/services/storage/attachment_store.py:LocalDiskAttachmentStore._safe_join], [deeptutor/services/storage/attachment_store.py:LocalDiskAttachmentStore.put].
- Library content hashes deduplicate; hard deletion requires prior soft deletion [deeptutor/services/storage/file_library.py:FileLibraryStore.add_file], [deeptutor/services/storage/file_library.py:FileLibraryStore.hard_delete_file].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if target is None` | `ValueError` | [deeptutor/services/storage/attachment_store.py:LocalDiskAttachmentStore.put] |
| `if directory.is_symlink()` | `WorkspaceError` — Chat attachment directories cannot be symbolic links. | [deeptutor/services/storage/attachment_store.py:_attachment_root] |

## Side Effects

Creates/writes/deletes bytes and SQLite metadata, moves old uploads into workspace ownership and caches service instances. API routes serve returned URLs; storage itself supplies locators.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/storage`. This command was not run for this documentation task.
