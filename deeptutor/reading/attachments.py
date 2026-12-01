"""Chat attachment -> reading material (living document, TP1).

A PDF uploaded in chat already sits in the attachment store, keyed by
``{session_id}/{attachment_id}_{filename}``. This module ingests it into the
caller's :class:`ReadingStore`, so the reading tools can drive it. Ingest is
content-hashed, so repeating it is a no-op that returns the same manifest.

Scope: the attachment store and the reading store both resolve their root from
the ambient user/workspace scope, so an account can only reach its own files;
learner accounts that may not upload reading materials are refused, exactly as
the upload route refuses them.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from deeptutor.multi_user.learning_access import assert_learning_material
from deeptutor.reading.catalog_store import ReadingCatalogStore
from deeptutor.reading.extract import no_text_error
from deeptutor.reading.models import MaterialManifest, MaterialNotFound, ReadingError
from deeptutor.reading.store import ReadingStore

logger = logging.getLogger(__name__)

_PDF_SUFFIX = ".pdf"


def _local_store():
    from deeptutor.services.storage import LocalDiskAttachmentStore, get_attachment_store

    store = get_attachment_store()
    if not isinstance(store, LocalDiskAttachmentStore):
        raise ReadingError("Attachment storage backend cannot be read locally.")
    return store


def _split(stored_name: str) -> tuple[str, str]:
    attachment_id, _, filename = stored_name.partition("_")
    return attachment_id, filename or stored_name


def _ingest_path(path: Path, filename: str) -> MaterialManifest:
    store = ReadingStore()
    manifest = store.ingest(path, filename=filename)
    catalog = ReadingCatalogStore()
    if catalog.get_material(manifest.material_id) is None:
        catalog.register_manifest(manifest)
    _warm_structure(store, manifest.material_id)
    return manifest


def _has_text(material_id: str) -> bool:
    """Whether the stored material has any text once image markers are set aside."""
    from deeptutor.reading.service import text_extractable

    return text_extractable(ReadingStore(), material_id)


def _warm_structure(store: ReadingStore, material_id: str) -> None:
    """Derive and persist the document's structure here, in the worker thread.

    The chat turn's system block reads the outline right after binding; done
    here, that read finds it on disk instead of deriving it on the event loop.
    Best-effort: binding never fails over it.
    """
    try:
        from deeptutor.reading import structure

        structure.warm(store, material_id)
    except Exception:
        logger.info("living document: structure not warmed for %s", material_id, exc_info=True)


async def ingest_chat_attachment(session_id: str, attachment_id: str) -> MaterialManifest:
    """Ingest one PDF chat attachment and return its manifest (idempotent)."""
    assert_learning_material("", upload=True)
    wanted = str(attachment_id or "").strip()
    if not str(session_id or "").strip() or not wanted:
        raise ReadingError("session_id and attachment_id are required.")
    store = _local_store()
    files = await asyncio.to_thread(store.list_session_files, session_id)
    for stored_name, path in files:
        _, filename = _split(stored_name)
        if stored_name.startswith(f"{wanted}_"):
            filename = stored_name[len(wanted) + 1 :]
            if not filename.lower().endswith(_PDF_SUFFIX):
                raise ReadingError("Only PDF attachments can be opened in the reader.")
            return await asyncio.to_thread(_ingest_path, path, filename)
    raise MaterialNotFound(f"attachment {attachment_id!r} not found")


async def latest_pdf_material(session_id: str) -> MaterialManifest | None:
    """Ingest the session's most recent PDF attachment, or ``None`` if there is none.

    An image-only material raises the same :class:`ReadingError` as a new
    scan. Ingest refuses a new scan; one ingested before that refusal existed
    is content-hashed, so ingest returns its stored manifest of marker-only
    pages, and it is refused here instead. An older PDF is not tried in its
    place: the latest attachment is the one the user means.
    """
    assert_learning_material("", upload=True)
    store = _local_store()
    files = await asyncio.to_thread(store.list_session_files, session_id)
    for stored_name, path in files:
        _, filename = _split(stored_name)
        if filename.lower().endswith(_PDF_SUFFIX):
            manifest = await asyncio.to_thread(_ingest_path, path, filename)
            if not await asyncio.to_thread(_has_text, manifest.material_id):
                raise no_text_error(filename)
            return manifest
    return None


async def bind_session_pdf(session_id: str, *, explicit: bool = False) -> str:
    """Material id to bind a plain chat turn to, or ``""``. Never raises.

    ``explicit`` means the turn already names a material or workspace; nothing
    is bound then. The ``living_document`` runtime flag is the kill switch.
    """
    if explicit:
        return ""
    try:
        from deeptutor.services.config.runtime_settings import lesson_flags

        if not lesson_flags()["living_document"]:
            return ""
        manifest = await latest_pdf_material(session_id)
        if manifest is None:
            return ""
        assert_learning_material(manifest.material_id)
    except Exception:
        logger.info("living document: attachment not bindable", exc_info=True)
        return ""
    return manifest.material_id


def _attachment_ids_with_hash(files: list[tuple[str, Path]], material_id: str) -> set[str]:
    from deeptutor.reading.store import content_hash

    ids: set[str] = set()
    for stored_name, path in files:
        attachment_id, filename = _split(stored_name)
        if not filename.lower().endswith(_PDF_SUFFIX):
            continue
        try:
            if content_hash(path.read_bytes()) == material_id:
                ids.add(attachment_id)
        except OSError:
            continue
    return ids


async def material_attachment_ids(session_id: str, material_id: str) -> set[str]:
    """Chat attachment ids in this session whose bytes are ``material_id``. Never raises.

    The reading capability owns a bound material: its tools read and show it.
    The turn uses these ids to keep the same file out of the attached-sources
    inventory, so it is not also briefed by the explore_context pre-pass.
    A material with no extracted text (a scan) returns nothing: the attachment
    parser's text is then the only text the model has, so it must stay. That
    includes a scan stored as marker-only pages before scans were refused,
    whose markers count as characters.
    """
    if not str(session_id or "").strip() or not str(material_id or "").strip():
        return set()
    try:
        if not await asyncio.to_thread(_has_text, material_id):
            return set()
        files = await asyncio.to_thread(_local_store().list_session_files, session_id)
        return await asyncio.to_thread(_attachment_ids_with_hash, files, material_id)
    except Exception:
        logger.info("living document: attachment lookup failed", exc_info=True)
        return set()


__all__ = [
    "bind_session_pdf",
    "ingest_chat_attachment",
    "latest_pdf_material",
    "material_attachment_ids",
]
