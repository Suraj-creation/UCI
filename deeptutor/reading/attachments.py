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
from collections.abc import Collection
from dataclasses import dataclass
import logging
from pathlib import Path
import re
from typing import Any

from deeptutor.core.context import WorkspaceDocumentScope
from deeptutor.multi_user.learning_access import assert_learning_material, learning_material_allowed
from deeptutor.reading.catalog_store import ReadingCatalogStore
from deeptutor.reading.extract import NoReadableText, no_text_error
from deeptutor.reading.models import MaterialManifest, MaterialNotFound, ReadingError
from deeptutor.reading.store import ReadingStore, content_file_hash

logger = logging.getLogger(__name__)

_PDF_SUFFIX = ".pdf"
_DOCUMENT_HANDLE = re.compile(r"d[1-9][0-9]{0,7}\Z")
_MATERIAL_ID = re.compile(r"(?:[0-9a-f]{16}|[0-9a-f]{64})\Z")
CHAT_SOURCE_LIMIT = 8
CHAT_COLD_IMPORT_LIMIT = 2


@dataclass(frozen=True)
class ChatPdfSources:
    registry: dict[str, Any]
    snapshot: dict[str, Any] | None
    suppressed_attachment_ids: frozenset[str]
    default_from_attachment: bool = False
    workspace_documents: WorkspaceDocumentScope | None = None


def is_reader_owned_attachment(record: dict[str, Any], pdf_attachment_ids: Collection[str]) -> bool:
    """Recognize a scoped PDF and the copies of its images made by the extractor."""
    attachment_id = str(record.get("id") or "")
    if attachment_id in pdf_attachment_ids:
        return True
    if record.get("embedded") is not True:
        return False
    parent, separator, image_number = attachment_id.rpartition("-e")
    return bool(separator and image_number.isdecimal() and parent in pdf_attachment_ids)


@dataclass(frozen=True)
class _PdfAttachment:
    material_id: str
    filename: str
    path: Path
    byte_size: int


def _source_registry(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, dict) or value.get("v") != 1:
        return []
    raw = value.get("sources")
    rows: list[dict[str, Any]] = []
    handles: set[str] = set()
    materials: set[str] = set()
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        handle = str(item.get("handle") or "")
        material_id = str(item.get("material_id") or "")
        if (
            not _DOCUMENT_HANDLE.fullmatch(handle)
            or not _MATERIAL_ID.fullmatch(material_id)
            or handle in handles
            or material_id in materials
        ):
            continue
        aliases = item.get("attachment_ids")
        rows.append(
            {
                "handle": handle,
                "material_id": material_id,
                "attachment_ids": list(
                    dict.fromkeys(value for value in aliases if isinstance(value, str) and value)
                )
                if isinstance(aliases, list)
                else [],
                "included": item.get("included") is True,
                "opened": item.get("opened", not aliases) is True,
                "unreadable": item.get("unreadable") is True,
            }
        )
        handles.add(handle)
        materials.add(material_id)
    return rows


def _manifest(store: ReadingStore, material_id: str) -> MaterialManifest | None:
    try:
        return store.manifest(material_id)
    except (ReadingError, OSError):
        return None


def _source_entry(row: dict[str, Any], manifest: MaterialManifest) -> dict[str, Any]:
    return {
        "handle": row["handle"],
        "material_id": row["material_id"],
        "revision": manifest.revision,
    }


def _included(row: dict[str, Any], inclusions: Any) -> bool:
    if isinstance(inclusions, dict) and isinstance(inclusions.get(row["handle"]), bool):
        return inclusions[row["handle"]]
    return row["included"]


def _session_pdf_files(
    session_id: str, aliases: set[str]
) -> tuple[dict[str, _PdfAttachment], set[str]]:
    try:
        assert_learning_material("", upload=True)
    except PermissionError:
        return {}, set(aliases)
    try:
        files = _local_store().list_session_files(session_id)
    except (ReadingError, OSError):
        return {}, set(aliases)

    known_ids = sorted(aliases, key=len, reverse=True)
    pdfs: dict[str, _PdfAttachment] = {}
    blocked: set[str] = set()
    for stored_name, path in reversed(files):
        attachment_id = next(
            (item for item in known_ids if stored_name.startswith(f"{item}_")),
            _split(stored_name)[0],
        )
        filename = stored_name[len(attachment_id) + 1 :]
        if not filename.lower().endswith(_PDF_SUFFIX):
            continue
        try:
            byte_size = path.stat().st_size
            material_id = content_file_hash(path)
        except OSError:
            blocked.add(attachment_id)
            continue
        if not learning_material_allowed(material_id):
            blocked.add(attachment_id)
            continue
        pdfs[attachment_id] = _PdfAttachment(material_id, filename, path, byte_size)
    return pdfs, blocked


def _files_by_material(
    pdfs: dict[str, _PdfAttachment],
) -> dict[str, tuple[str, _PdfAttachment]]:
    by_material: dict[str, tuple[str, _PdfAttachment]] = {}
    for alias, pdf in pdfs.items():
        by_material.setdefault(pdf.material_id, (alias, pdf))
    return by_material


def _workspace_documents(
    session_id: str,
    pdfs: dict[str, _PdfAttachment],
    blocked: set[str],
    manifests: dict[str, MaterialManifest],
) -> WorkspaceDocumentScope | None:
    identities = {
        (pdf.byte_size, pdf.material_id) for alias, pdf in pdfs.items() if alias in blocked
    }
    identities.update((manifest.byte_size, mid) for mid, manifest in manifests.items())
    if not blocked and not identities:
        return None
    return WorkspaceDocumentScope(session_id, frozenset(blocked), tuple(sorted(identities)))


def _source_title(
    row: dict[str, Any],
    file: tuple[str, _PdfAttachment] | None,
    manifest: MaterialManifest | None,
) -> str | None:
    if row["unreadable"] or not learning_material_allowed(row["material_id"]):
        return None
    if file is not None:
        return (manifest.title if manifest else None) or file[1].filename
    if row["opened"] and manifest is not None and manifest.render_mode == "pdf":
        return manifest.title or manifest.filename
    return None


def _list_session_pdf_sources(session_id: str, preferences: dict[str, Any]) -> list[dict[str, Any]]:
    registry = preferences.get("document_sources")
    rows = _source_registry(registry)
    if not rows:
        return []
    pdfs, _ = _session_pdf_files(
        session_id, {alias for row in rows for alias in row["attachment_ids"]}
    )
    files = _files_by_material(pdfs)
    store = ReadingStore()
    active = registry.get("active")
    active_revisions = (
        {
            item["handle"]: item.get("revision")
            for item in active
            if isinstance(item, dict) and isinstance(item.get("handle"), str)
        }
        if isinstance(active, list)
        else None
    )
    pin = preferences.get("document_source_pin")
    inclusions = preferences.get("document_source_inclusions")
    result = []
    for row in rows:
        material_id = row["material_id"]
        file = files.get(material_id)
        manifest = _manifest(store, material_id)
        title = _source_title(row, file, manifest)
        if title is None:
            continue
        included = _included(row, inclusions)
        handle = row["handle"]
        result.append(
            {
                "handle": handle,
                "title": title,
                "material_id": material_id,
                "revision": manifest.revision if manifest is not None else None,
                "attachment_id": file[0] if file is not None else None,
                "included": included,
                "pinned": pin == handle,
                "active": included
                and manifest is not None
                and (active_revisions is None or active_revisions.get(handle) == manifest.revision),
            }
        )
    return result


async def list_session_pdf_sources(
    session_id: str, preferences: dict[str, Any]
) -> list[dict[str, Any]]:
    """List visible registered sources without importing their PDFs."""
    return await asyncio.to_thread(_list_session_pdf_sources, session_id, preferences)


def _replay_sources(
    session_id: str,
    store: ReadingStore,
    registry: dict[str, Any],
    rows: list[dict[str, Any]],
    pdfs: dict[str, _PdfAttachment],
    files: dict[str, tuple[str, _PdfAttachment]],
    blocked: set[str],
    inclusions: Any,
    snapshot: dict[str, Any],
) -> ChatPdfSources:
    registered = {row["handle"]: row for row in rows}
    entries: list[dict[str, Any]] = []
    excluded = []
    inactive = []
    reported: set[str] = set()
    manifests: dict[str, MaterialManifest] = {}
    raw = snapshot.get("sources")
    for saved in raw[:CHAT_SOURCE_LIMIT] if isinstance(raw, list) else []:
        if not isinstance(saved, dict):
            continue
        row = registered.get(str(saved.get("handle") or ""))
        if row is None or row["material_id"] != saved.get("material_id"):
            continue
        manifest = _manifest(store, row["material_id"])
        title = _source_title(row, files.get(row["material_id"]), manifest)
        if title is None:
            continue
        if manifest is not None:
            manifests[row["material_id"]] = manifest
        if not _included(row, inclusions):
            excluded.append({"handle": row["handle"], "title": title})
            reported.add(row["handle"])
        elif manifest is not None and manifest.revision == saved.get("revision"):
            entries.append(_source_entry(row, manifest))
            reported.add(row["handle"])
    for key in ("excluded", "inactive"):
        labels = snapshot.get(key)
        for label in labels if isinstance(labels, list) else []:
            handle = label.get("handle") if isinstance(label, dict) else None
            row = registered.get(handle) if isinstance(handle, str) else None
            if row is None or handle in reported:
                continue
            material_id = row["material_id"]
            file = files.get(material_id)
            manifest = _manifest(store, material_id)
            title = _source_title(row, file, manifest)
            if title is not None:
                if manifest is not None:
                    manifests[material_id] = manifest
                reports = inactive if _included(row, inclusions) else excluded
                reports.append({"handle": handle, "title": title})
                reported.add(handle)
    default = snapshot.get("default")
    if not any(entry["handle"] == default for entry in entries):
        default = None
    result = {"default": default, "sources": entries}
    if excluded:
        result["excluded"] = excluded
    if inactive:
        result["inactive"] = inactive
    blocked.update(
        alias
        for row in rows
        if not row["unreadable"] or not _included(row, inclusions)
        for alias in row["attachment_ids"]
    )
    return ChatPdfSources(
        registry,
        result,
        frozenset(blocked),
        workspace_documents=_workspace_documents(session_id, pdfs, blocked, manifests),
    )


def _bind_session_pdf_sources(
    session_id: str,
    stored: Any,
    material_id: str,
    revision: int | None,
    explicit: bool,
    fresh_attachment_ids: frozenset[str],
    replay_snapshot: dict[str, Any] | None,
    inclusions: Any,
    pinned_handle: Any,
) -> ChatPdfSources | None:
    rows = _source_registry(stored)
    aliases = set(fresh_attachment_ids).union(
        alias for row in rows for alias in row["attachment_ids"]
    )
    pdfs, blocked = _session_pdf_files(session_id, aliases)
    files = _files_by_material(pdfs)
    if not (rows or material_id or pdfs or blocked or replay_snapshot is not None):
        return None
    store = ReadingStore()
    if replay_snapshot is not None:
        return _replay_sources(
            session_id,
            store,
            stored if isinstance(stored, dict) else {"v": 1, "sources": []},
            rows,
            pdfs,
            files,
            blocked,
            inclusions,
            replay_snapshot,
        )
    selected = _manifest(store, material_id) if material_id else None
    if material_id and (selected is None or selected.render_mode != "pdf"):
        # An explicit non-PDF context still owns the turn, but it must not
        # expose the existing PDF roster through generic workspace tools.
        blocked.update(
            alias
            for row in rows
            if not row["unreadable"] or not _included(row, inclusions)
            for alias in row["attachment_ids"]
        )
        if not blocked:
            return None
        return ChatPdfSources(
            stored if isinstance(stored, dict) else {"v": 1, "sources": []},
            None,
            frozenset(blocked),
            workspace_documents=_workspace_documents(session_id, pdfs, blocked, {}),
        )
    by_id: dict[str, dict[str, Any]] = {row["material_id"]: row for row in rows}
    alias_owners = {alias: row for row in rows for alias in row["attachment_ids"]}
    next_handle = max((int(row["handle"][1:]) for row in rows), default=0) + 1

    def register(mid: str, *, opened: bool = False) -> dict[str, Any]:
        nonlocal next_handle
        if mid not in by_id:
            row = {
                "handle": f"d{next_handle}",
                "material_id": mid,
                "attachment_ids": [],
                "included": True,
                "opened": opened,
                "unreadable": False,
            }
            by_id[mid] = row
            rows.append(row)
            next_handle += 1
        return by_id[mid]

    for attachment_id, pdf in pdfs.items():
        current_id = pdf.material_id
        previous = alias_owners.get(attachment_id)
        if previous is not None and previous["material_id"] != current_id:
            previous["attachment_ids"].remove(attachment_id)
        row = register(current_id)
        if attachment_id not in row["attachment_ids"]:
            row["attachment_ids"].append(attachment_id)
    if selected is not None:
        register(material_id, opened=material_id not in files)
    if not rows:
        if blocked:
            return ChatPdfSources(
                {"v": 1, "sources": []},
                {"default": None, "sources": []},
                frozenset(blocked),
                workspace_documents=_workspace_documents(session_id, pdfs, blocked, {}),
            )
        return None

    eligible = {
        row["material_id"]
        for row in rows
        if _included(row, inclusions)
        and (
            row["material_id"] in files
            or (row["opened"] and learning_material_allowed(row["material_id"]))
        )
    }
    for row in rows:
        if row["material_id"] not in eligible:
            blocked.update(row["attachment_ids"])

    newest_first = list(dict.fromkeys(pdf.material_id for pdf in reversed(tuple(pdfs.values()))))
    fresh = next(
        (
            pdf.material_id
            for alias, pdf in reversed(tuple(pdfs.items()))
            if alias in fresh_attachment_ids
        ),
        "",
    )
    pinned = next(
        (
            row["material_id"]
            for row in rows
            if row["handle"] == pinned_handle
            and not row["unreadable"]
            and row["material_id"] in eligible
        ),
        "",
    )
    preferred = (
        material_id
        if explicit
        else fresh
        or pinned
        or (
            material_id
            if material_id in eligible
            else next((mid for mid in newest_first if mid in eligible), "")
        )
    )
    candidates = dict.fromkeys((preferred, *newest_first, *reversed(tuple(by_id))))
    entries: list[dict[str, Any]] = []
    default: str | None = None
    cold_attempts = 0
    unavailable: set[str] = set()
    manifests: dict[str, MaterialManifest] = {}
    for candidate_id in candidates:
        if len(entries) == CHAT_SOURCE_LIMIT:
            break
        if candidate_id != preferred and default is None and preferred in unavailable:
            # An unreadable newest upload is still the document the user supplied.
            break
        if candidate_id not in eligible:
            continue
        row = by_id[candidate_id]
        if row["unreadable"]:
            unavailable.add(candidate_id)
            continue
        manifest = selected if candidate_id == material_id else _manifest(store, candidate_id)
        already_warm = manifest is not None
        if manifest is None:
            file = files.get(candidate_id)
            if file is None or cold_attempts >= CHAT_COLD_IMPORT_LIMIT:
                continue
            cold_attempts += 1
            try:
                manifest = _ingest_path(file[1].path, file[1].filename)
            except NoReadableText:
                row["unreadable"] = True
                unavailable.add(candidate_id)
                continue
            except (ReadingError, OSError):
                unavailable.add(candidate_id)
                continue
        if manifest.material_id != candidate_id or manifest.render_mode != "pdf":
            unavailable.add(candidate_id)
            continue
        if not learning_material_allowed(candidate_id):
            blocked.update(row["attachment_ids"])
            continue
        if candidate_id == material_id and revision is not None and manifest.revision != revision:
            continue
        if not _has_text(candidate_id):
            row["unreadable"] = True
            unavailable.add(candidate_id)
            continue
        if already_warm:
            _warm_structure(store, candidate_id)
        entries.append(_source_entry(row, manifest))
        manifests[candidate_id] = manifest
        blocked.update(row["attachment_ids"])
        if candidate_id == preferred:
            default = row["handle"]
    entries.sort(key=lambda row: int(row["handle"][1:]))
    active = {entry["handle"] for entry in entries}
    excluded = []
    inactive = []
    for row in rows:
        if row["handle"] in active or row["material_id"] in unavailable:
            continue
        material_id_for_row = row["material_id"]
        file = files.get(material_id_for_row)
        # A tracked, readable source stays out of generic attachment briefing
        # even if the cold-import budget deferred it. A scan retains its fallback.
        manifest = _manifest(store, material_id_for_row)
        title = _source_title(row, file, manifest)
        if title is None:
            continue
        if manifest is not None:
            manifests[material_id_for_row] = manifest
        blocked.update(row["attachment_ids"])
        labels = inactive if _included(row, inclusions) else excluded
        labels.append({"handle": row["handle"], "title": title})
    snapshot = {"default": default, "sources": entries}
    if excluded:
        snapshot["excluded"] = excluded
    if inactive:
        snapshot["inactive"] = inactive
    return ChatPdfSources(
        {"v": 1, "sources": rows, "active": entries},
        snapshot,
        frozenset(blocked),
        default_from_attachment=not material_id and default is not None,
        workspace_documents=_workspace_documents(session_id, pdfs, blocked, manifests),
    )


async def bind_session_pdf_sources(
    session_id: str,
    *,
    stored: Any,
    material_id: str = "",
    revision: int | None = None,
    explicit: bool = False,
    fresh_attachment_ids: frozenset[str] = frozenset(),
    replay_snapshot: dict[str, Any] | None = None,
    inclusions: Any = None,
    pinned_handle: Any = None,
) -> ChatPdfSources | None:
    """Resolve available PDFs with a bounded cold-import budget off the event loop."""
    try:
        return await asyncio.to_thread(
            _bind_session_pdf_sources,
            session_id,
            stored,
            material_id,
            revision,
            explicit,
            fresh_attachment_ids,
            replay_snapshot,
            inclusions,
            pinned_handle,
        )
    except Exception:
        logger.info("living document: could not bind session sources", exc_info=True)
        return None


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
    "bind_session_pdf_sources",
    "bind_session_pdf",
    "ingest_chat_attachment",
    "latest_pdf_material",
    "list_session_pdf_sources",
    "material_attachment_ids",
]
