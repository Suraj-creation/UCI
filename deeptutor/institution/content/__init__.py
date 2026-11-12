"""Institutional content (C4): resources with rights and versions, object
storage, tenant-scoped knowledge-base roots, bindings to nodes and runs.

Importing this package registers the content operations into the release
executor and the ``kb.ingest`` provisioner. Content is never copied into a
learner's personal tree (C4; ``_stage_assigned_materials`` is not used).
"""

from __future__ import annotations

from pathlib import Path

from .storage import ObjectStore

KB_PREFIX = "org:"
_store: ObjectStore | None = None
_storage_root: Path | None = None


def configure(store: ObjectStore | None, storage_root: Path | None) -> None:
    global _store, _storage_root
    _store, _storage_root = store, Path(storage_root) if storage_root else None


def get_store() -> ObjectStore:
    if _store is None:
        raise RuntimeError("institutional object store is not configured")
    return _store


def tenant_kb_root(tenant_id: str) -> Path:
    """``<institution_storage_root>/<tenant_id>/knowledge_bases`` on the app volume."""
    if _storage_root is None:
        raise RuntimeError("institution storage root is not configured")
    return _storage_root / tenant_id / "knowledge_bases"


def version_kb_key(resource_key: str, version: int) -> str:
    """One index per resource version: a binding chooses the version, and a
    textbook swap never mixes old and new content (C4 Scenario H)."""
    return f"{resource_key}-v{version}"


def kb_id(tenant_id: str, kb_key: str) -> str:
    return f"{KB_PREFIX}{tenant_id}:kb:{kb_key}"


def parse_kb_id(value: str) -> tuple[str, str] | None:
    head, _, rest = (value or "").partition(KB_PREFIX)
    if head or ":kb:" not in rest:
        return None
    tenant_id, _, kb_key = rest.partition(":kb:")
    return (tenant_id, kb_key) if tenant_id and kb_key else None


from . import ops as _ops  # noqa: E402,F401  (registers content operations)
from . import provisioning as _provisioning  # noqa: E402,F401  (registers kb.ingest)
