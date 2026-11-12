"""``kb.ingest`` provisioning item: index one resource version into the
tenant's KB root with the existing engine (C4; SP-3 GO).

Idempotent by resource version: an indexed version is skipped. The source is
always re-read from the object store and its SHA-256 checked, so an index can
be rebuilt from S3 at any time (IP-D39).

ponytail: items run inline at the end of ``apply``/``resume`` (operator
command). Move them onto the job queue when ingestion time hurts.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import hashlib
from pathlib import Path
import tempfile
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Engine

from deeptutor.institution.config import PROVISIONERS
from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work

EXTENSIONS = {"application/pdf": ".pdf", "text/markdown": ".md", "text/plain": ".txt",
              "text/html": ".html", "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx"}


def _real_indexer(kb_key: str, files: list[str], base_dir: str) -> int:
    """The existing pipeline: parsing, chunking, embedding with the deployment's
    configured embedding provider."""
    from deeptutor.knowledge.add_documents import add_documents

    return asyncio.run(add_documents(kb_key, files, base_dir=base_dir))


#: Replaced in tests with a deterministic indexer (no embedding provider calls).
KB_INDEXER: Callable[[str, list[str], str], int] = _real_indexer


def ensure_kb(root: Path, kb_key: str) -> None:
    from deeptutor.knowledge.manager import KnowledgeBaseManager

    (root / kb_key).mkdir(parents=True, exist_ok=True)
    manager = KnowledgeBaseManager(base_dir=str(root.resolve()))
    if manager.get_kb_entry(kb_key) is None:
        manager.register_knowledge_base(kb_key)


def ingest(engine: Engine, ctx: TenantContext, payload: dict[str, Any]) -> None:
    from deeptutor.institution import content

    rv, r = T.resource_version, T.resource
    with engine.connect() as conn:
        row = conn.execute(
            sa.select(rv, r.c.key.label("resource_key"))
            .join(r, r.c.id == rv.c.resource_id)
            .where(rv.c.tenant_id == ctx.tenant_id, rv.c.id == payload["resource_version_id"])
        ).mappings().first()
    if row is None:
        raise LookupError("resource version not found in this tenant")
    if row["processing_status"] == "indexed":
        return
    try:
        # Indexing embeds institutional content: it needs an approved embedding
        # route (E9, S7 amendment). Without one the item fails and stays resumable.
        from deeptutor.institution import get_runtime
        from deeptutor.institution.llm_routes import route_for

        route_for(get_runtime().settings.llm_routes, "embedding")
        data = content.get_store().get(ctx.tenant_id, row["object_key"])
        if hashlib.sha256(data).hexdigest() != row["content_hash"]:
            raise ValueError("object content does not match its recorded hash")
        root = content.tenant_kb_root(ctx.tenant_id)
        kb_key = content.version_kb_key(row["resource_key"], row["version"])
        ensure_kb(root, kb_key)
        suffix = EXTENSIONS.get(row["media_type"] or "", ".bin")
        with tempfile.TemporaryDirectory() as scratch:
            source = Path(scratch) / f"{kb_key}{suffix}"
            source.write_bytes(data)
            KB_INDEXER(kb_key, [str(source)], str(root))
    except Exception as exc:
        with unit_of_work(engine) as conn:
            conn.execute(rv.update().where(rv.c.tenant_id == ctx.tenant_id, rv.c.id == row["id"]).values(
                processing_status="failed", processing_error=f"{type(exc).__name__}: {exc}"[:500]))
        raise
    with unit_of_work(engine) as conn:
        conn.execute(rv.update().where(rv.c.tenant_id == ctx.tenant_id, rv.c.id == row["id"]).values(
            processing_status="indexed", processing_error=None))


PROVISIONERS["kb.ingest"] = ingest
