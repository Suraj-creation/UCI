"""ContextRef creation and per-request resolution (A4, I3).

A ContextRef is inserted once and never updated (the app role has no UPDATE
on ``context_ref``). Institutional contexts are re-validated on every request
and every job: an ended membership or enrollment refuses the next call.
"""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection

from .context import ContextRef, TenantContext
from .db import tables
from .errors import ContextInvalid
from .identity.security import now
from .ids import new_id

T = tables.context_ref


def _ref(row: dict[str, Any]) -> ContextRef:
    return ContextRef(
        id=row["id"], tenant_id=row["tenant_id"], person_id=row["person_id"], zone=row["zone"],
        membership_id=row["membership_id"], run_id=row["run_id"],
        activity_slot_id=row["activity_slot_id"], initiator=row["initiator"],
    )


class ContextRefRepository:
    """Insert and read only; no update method exists (I3)."""

    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def insert(self, ctx: TenantContext, **values: Any) -> ContextRef:
        row = {"id": new_id(), "tenant_id": ctx.tenant_id, "initiator": "learner",
               "membership_id": None, "run_id": None, "activity_slot_id": None, **values}
        self.conn.execute(T.insert().values(**row))
        return _ref(row)

    def get(self, ctx: TenantContext, context_ref_id: str) -> ContextRef | None:
        row = self.conn.execute(
            T.select().where(T.c.tenant_id == ctx.tenant_id, T.c.id == context_ref_id)
        ).mappings().first()
        return _ref(dict(row)) if row else None

    def find(self, ctx: TenantContext, *, person_id: str, zone: str,
             membership_id: str | None = None, run_id: str | None = None) -> ContextRef | None:
        def eq(col, value):
            return col.is_(None) if value is None else col == value

        row = self.conn.execute(
            T.select()
            .where(
                T.c.tenant_id == ctx.tenant_id, T.c.person_id == person_id, T.c.zone == zone,
                eq(T.c.membership_id, membership_id), eq(T.c.run_id, run_id),
                T.c.activity_slot_id.is_(None),
            )
            .order_by(T.c.created_at)
        ).mappings().first()
        return _ref(dict(row)) if row else None


def personal_context(conn: Connection, ctx: TenantContext, person_id: str) -> ContextRef:
    """The Person's personal ContextRef: bookkeeping only, grants no institutional access."""
    repo = ContextRefRepository(conn)
    return repo.find(ctx, person_id=person_id, zone="personal") or repo.insert(
        ctx, person_id=person_id, zone="personal"
    )


def _active_membership(conn: Connection, ctx: TenantContext, person_id: str, membership_id: str) -> dict:
    m = tables.membership
    stamp = now()
    row = conn.execute(
        m.select().where(
            m.c.tenant_id == ctx.tenant_id, m.c.id == membership_id, m.c.person_id == person_id,
            m.c.status == "active",
            sa.or_(m.c.valid_to.is_(None), m.c.valid_to > stamp),
        )
    ).mappings().first()
    if row is None:
        raise ContextInvalid("This context is not available to you.")
    return dict(row)


def _check_run(conn: Connection, ctx: TenantContext, membership: dict, run_id: str) -> None:
    from .authz import has_assignment
    from .education import learner_enrolled

    if membership["role_key"] == "learner":
        ok = learner_enrolled(conn, ctx, membership["id"], run_id)
    elif membership["role_key"] == "instructor":
        ok = has_assignment(conn, ctx, membership["id"], "instructs", "run", run_id)
    else:
        from .education import run_exists

        ok = run_exists(conn, ctx, run_id)
    if not ok:
        raise ContextInvalid("This context is not available to you.")


def open_institutional_context(
    conn: Connection, ctx: TenantContext, *, person_id: str, membership_id: str, run_id: str | None = None
) -> ContextRef:
    membership = _active_membership(conn, ctx, person_id, membership_id)
    if run_id is not None:
        _check_run(conn, ctx, membership, run_id)
    repo = ContextRefRepository(conn)
    return repo.find(ctx, person_id=person_id, zone="institutional", membership_id=membership_id,
                     run_id=run_id) or repo.insert(
        ctx, person_id=person_id, zone="institutional", membership_id=membership_id, run_id=run_id
    )


def resolve_context(conn: Connection, ctx: TenantContext, *, person_id: str, context_ref_id: str) -> ContextRef:
    """Every request and job: the ref belongs to this Person and is still valid."""
    ref = ContextRefRepository(conn).get(ctx, context_ref_id)
    if ref is None or ref.person_id != person_id:
        raise ContextInvalid("This context is not available to you.")
    if ref.zone == "institutional":
        membership = _active_membership(conn, ctx, person_id, ref.membership_id or "")
        if ref.run_id is not None:
            _check_run(conn, ctx, membership, ref.run_id)
    return ref
