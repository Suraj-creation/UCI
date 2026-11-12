"""Education core read model and relationship checks (C2, C5).

Writes to the configured structure happen only through releases
(``deeptutor.institution.config``). Enrollment rows are created by people
provisioning (sub-draft D); ``enroll`` is the primitive D builds on.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection

from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.errors import NotFound
from deeptutor.institution.identity.security import now
from deeptutor.institution.ids import new_id


def learner_enrolled(conn: Connection, ctx: TenantContext, membership_id: str, run_id: str) -> bool:
    e, r = T.enrollment, T.run
    return conn.execute(
        sa.select(e.c.id)
        .join(r, sa.and_(r.c.tenant_id == e.c.tenant_id, r.c.id == e.c.run_id))
        .where(
            e.c.tenant_id == ctx.tenant_id, e.c.membership_id == membership_id, e.c.run_id == run_id,
            e.c.status == "active", r.c.status.in_(("open", "active")),
        )
    ).first() is not None


def run_exists(conn: Connection, ctx: TenantContext, run_id: str) -> bool:
    r = T.run
    return conn.execute(sa.select(r.c.id).where(r.c.tenant_id == ctx.tenant_id, r.c.id == run_id)).first() is not None


def enroll(conn: Connection, ctx: TenantContext, run_id: str, membership_id: str, *,
           status: str = "active", created_by_import_id: str | None = None) -> str:
    """Enroll a learner Membership in a Run (D6). Instructors are Assignments.

    ``status`` follows the Membership: ``active`` when it is active, ``pending``
    until the invite is claimed. An existing row for the pair is re-used
    (``re_enroll``), since enrollment is unique per (tenant, run, membership).
    """
    m = T.membership
    role = conn.execute(
        sa.select(m.c.role_key).where(m.c.tenant_id == ctx.tenant_id, m.c.id == membership_id)
    ).scalar_one_or_none()
    if role != "learner":
        raise NotFound()
    existing = find_enrollment(conn, ctx, run_id, membership_id)
    if existing is not None:
        re_enroll(conn, ctx, existing["id"], status=status)
        return existing["id"]
    enrollment_id = new_id()
    conn.execute(
        T.enrollment.insert().values(
            id=enrollment_id, tenant_id=ctx.tenant_id, run_id=run_id, membership_id=membership_id,
            status=status, started_at=now() if status == "active" else None,
            created_by_import_id=created_by_import_id,
        )
    )
    return enrollment_id


def find_enrollment(conn: Connection, ctx: TenantContext, run_id: str, membership_id: str,
                    *, for_update: bool = False) -> dict[str, Any] | None:
    e = T.enrollment
    stmt = e.select().where(e.c.tenant_id == ctx.tenant_id, e.c.run_id == run_id, e.c.membership_id == membership_id)
    if for_update:
        stmt = stmt.with_for_update()
    row = conn.execute(stmt).mappings().first()
    return dict(row) if row else None


def re_enroll(conn: Connection, ctx: TenantContext, enrollment_id: str, *, status: str) -> None:
    e = T.enrollment
    conn.execute(
        e.update().where(e.c.tenant_id == ctx.tenant_id, e.c.id == enrollment_id)
        .values(status=status, started_at=now() if status == "active" else None, ended_at=None)
    )


def get_run_by_key(conn: Connection, ctx: TenantContext, run_key: str) -> dict[str, Any]:
    r = T.run
    row = conn.execute(r.select().where(r.c.tenant_id == ctx.tenant_id, r.c.key == run_key)).mappings().first()
    if row is None:
        raise NotFound()
    return dict(row)


def list_programmes(conn: Connection, ctx: TenantContext) -> list[dict[str, Any]]:
    d, v = T.definition, T.definition_version
    rows = conn.execute(
        sa.select(d.c.id, d.c.key, d.c.title, d.c.kind_label,
                  sa.func.max(v.c.version).filter(v.c.status == "published").label("published_version"))
        .outerjoin(v, sa.and_(v.c.tenant_id == d.c.tenant_id, v.c.definition_id == d.c.id))
        .where(d.c.tenant_id == ctx.tenant_id)
        .group_by(d.c.id, d.c.key, d.c.title, d.c.kind_label)
        .order_by(d.c.key)
    ).mappings()
    return [dict(r) for r in rows]


def run_nodes(conn: Connection, ctx: TenantContext, run: dict[str, Any], *, released_only: bool,
              at: datetime | None = None) -> list[dict[str, Any]]:
    """Nodes of the Run's pinned version, with schedule; learners see released ones only."""
    n, s, slot = T.definition_node, T.run_schedule, T.activity_slot
    stmt = (
        sa.select(n.c.id, n.c.key, n.c.parent_id, n.c.position, n.c.node_label, n.c.title,
                  n.c.objectives, s.c.release_at, s.c.session_at, s.c.external_link)
        .outerjoin(s, sa.and_(s.c.tenant_id == n.c.tenant_id, s.c.node_id == n.c.id, s.c.run_id == run["id"]))
        .where(n.c.tenant_id == ctx.tenant_id, n.c.version_id == run["definition_version_id"])
        .order_by(n.c.position, n.c.key)
    )
    if released_only:
        stmt = stmt.where(s.c.release_at.is_not(None), s.c.release_at <= (at or now()))
    nodes = [dict(r) for r in conn.execute(stmt).mappings()]
    if nodes:
        slots = conn.execute(
            sa.select(slot.c.node_id, slot.c.key, slot.c.slot_kind)
            .where(slot.c.tenant_id == ctx.tenant_id, slot.c.node_id.in_([x["id"] for x in nodes]))
            .order_by(slot.c.key)
        ).mappings()
        by_node: dict[str, list] = {}
        for row in slots:
            by_node.setdefault(row["node_id"], []).append({"key": row["key"], "slot_kind": row["slot_kind"]})
        for node in nodes:
            node["slots"] = by_node.get(node["id"], [])
    return nodes


def node_released(conn: Connection, ctx: TenantContext, run_id: str, node_id: str, at: datetime | None = None) -> bool:
    s = T.run_schedule
    return conn.execute(
        sa.select(s.c.id).where(
            s.c.tenant_id == ctx.tenant_id, s.c.run_id == run_id, s.c.node_id == node_id,
            s.c.release_at <= (at or now()),
        )
    ).first() is not None
