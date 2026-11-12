"""Context assembly for an institutional turn (C5).

From the session's ContextRef: the Run and the learner's active Enrollment
(or the instructor's assignment), the current node (explicit selector checked
against the Run's version, otherwise the latest released node), and the
resources bound to that node and Run right now. Everything runs through
``authorize(..., "content.read", ...)``; client ids are selectors only (I3).

The tutor is grounded only in the returned KB ids and node material. Personal
memory joins only when the learner opts in, which arrives with sub-draft E.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Engine

from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.context import ContextRef, TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.errors import ContextInvalid, Denied, NotFound
from deeptutor.institution.identity.security import now

from . import kb_id, version_kb_key


@dataclass(frozen=True)
class TurnMaterial:
    run_key: str
    node: dict[str, Any]
    knowledge_bases: tuple[str, ...]
    resource_versions: tuple[str, ...]
    references: tuple[dict[str, Any], ...] = field(default_factory=tuple)


def assemble_turn(engine: Engine, ctx: TenantContext, ref: ContextRef, *, node_key: str | None = None) -> TurnMaterial:
    if ref.zone != "institutional" or not ref.run_id or ref.tenant_id != ctx.tenant_id:
        raise ContextInvalid("Open a cohort to study in this institution.")
    granted = authorize(engine, ctx, "content.read", Resource("run", ref.run_id, run_id=ref.run_id))
    learner = granted.membership["role_key"] == "learner"
    stamp = now()
    with engine.connect() as conn:
        run = conn.execute(T.run.select().where(T.run.c.tenant_id == ctx.tenant_id, T.run.c.id == ref.run_id)).mappings().first()
        if run is None:
            raise NotFound()
        n, s = T.definition_node, T.run_schedule
        base = (
            sa.select(n.c.id, n.c.key, n.c.title, n.c.objectives, n.c.node_label, s.c.release_at)
            .outerjoin(s, sa.and_(s.c.tenant_id == n.c.tenant_id, s.c.node_id == n.c.id, s.c.run_id == run["id"]))
            .where(n.c.tenant_id == ctx.tenant_id, n.c.version_id == run["definition_version_id"])
        )
        if node_key is not None:
            node = conn.execute(base.where(n.c.key == node_key)).mappings().first()
            if node is None:
                raise NotFound("That session is not part of this cohort.")
            if learner and (node["release_at"] is None or node["release_at"] > stamp):
                raise Denied("This session is not released yet.", code="content.unreleased")
        else:
            node = conn.execute(
                base.where(s.c.release_at.is_not(None), s.c.release_at <= stamp)
                .order_by(s.c.release_at.desc(), n.c.key).limit(1)
            ).mappings().first()
            if node is None:
                raise Denied("No session is released yet.", code="content.unreleased")
        slots = list(conn.execute(
            sa.select(T.activity_slot.c.slot_kind).where(
                T.activity_slot.c.tenant_id == ctx.tenant_id, T.activity_slot.c.node_id == node["id"])
            .order_by(T.activity_slot.c.key)).scalars())
        bindings = active_bindings(conn, ctx, run_id=run["id"], node_id=node["id"], at=stamp)
    kb_keys = sorted({version_kb_key(b["resource_key"], b["version"])
                      for b in bindings if b["kind"] == "kb" and b["processing_status"] == "indexed"})
    return TurnMaterial(
        run_key=run["key"],
        node={"key": node["key"], "title": node["title"], "objectives": node["objectives"],
              "node_label": node["node_label"], "slot_kinds": slots},
        knowledge_bases=tuple(kb_id(ctx.tenant_id, key) for key in kb_keys),
        resource_versions=tuple(sorted({b["resource_version_id"] for b in bindings})),
        references=tuple({"key": b["resource_key"], "kind": b["kind"], "title": b["title"], "purpose": b["purpose"]}
                         for b in bindings if b["kind"] != "kb"),
    )


def active_bindings(conn, ctx: TenantContext, *, run_id: str, node_id: str, at) -> list[dict[str, Any]]:
    b, rv, r = T.resource_binding, T.resource_version, T.resource
    rows = conn.execute(
        sa.select(b.c.purpose, rv.c.id.label("resource_version_id"), rv.c.processing_status, rv.c.version,
                  r.c.key.label("resource_key"), r.c.kind, r.c.title)
        .join(rv, sa.and_(rv.c.tenant_id == b.c.tenant_id, rv.c.id == b.c.resource_version_id))
        .join(r, sa.and_(r.c.tenant_id == rv.c.tenant_id, r.c.id == rv.c.resource_id))
        .where(
            b.c.tenant_id == ctx.tenant_id,
            sa.or_(sa.and_(b.c.target_type == "run", b.c.target_id == run_id),
                   sa.and_(b.c.target_type == "node", b.c.target_id == node_id)),
            b.c.effective_from <= at,
            sa.or_(b.c.effective_to.is_(None), b.c.effective_to > at),
            r.c.status == "active",
        )
        .order_by(r.c.key)
    ).mappings()
    return [dict(row) for row in rows]


def shape_payload(payload: dict[str, Any], material: TurnMaterial) -> dict[str, Any]:
    """The turn payload S7 will run: grounded only in the bound material.

    Client-supplied KBs, tools, partners and personas are discarded; nothing
    from the personal context (``user:kb:*``, ``admin:kb:*``) can survive.
    """
    return {
        **payload,
        "knowledge_bases": list(material.knowledge_bases),
        "kb_name": material.knowledge_bases[0] if material.knowledge_bases else "",
        "enable_rag": bool(material.knowledge_bases),
        "enable_web_search": False,
        "tools": [],
        "enabled_tools": [],
        "partner_id": None,
        "bot_id": None,
        "institution": {"run": material.run_key, "node": material.node,
                        "resource_versions": list(material.resource_versions),
                        "references": list(material.references)},
    }
