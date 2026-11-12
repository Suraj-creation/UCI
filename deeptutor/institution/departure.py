"""Departure processing (CUJ 9). D6 records the trigger durably; the export
itself is sub-draft E §E14 (slice S7). Until S7 the job marks the row
``failed`` with ``export_unavailable`` and it stays retryable."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.engine import Engine

from .context import SystemPrincipal, TenantContext
from .db import tables as T
from .db import unit_of_work
from .identity.security import now

EXPORTERS: list = []  # S7 registers the exporter here


def run_departure(engine: Engine, tenant_id: str, departure_id: str) -> str:
    ctx = TenantContext(tenant_id, SystemPrincipal("departure"))
    d = T.departure
    with unit_of_work(engine) as conn:
        row = conn.execute(d.select().where(d.c.tenant_id == tenant_id, d.c.id == departure_id)
                           .with_for_update()).mappings().first()
        if row is None or row["status"] == "exported":
            return row["status"] if row else "missing"
        membership = conn.execute(T.membership.select().where(
            T.membership.c.tenant_id == tenant_id, T.membership.c.id == row["membership_id"])).mappings().first()
        if membership is None or membership["status"] != "ended":
            conn.execute(d.update().where(d.c.id == departure_id).values(
                status="failed", last_error="membership_not_ended", attempts=d.c.attempts + 1, updated_at=now()))
            return "failed"
        if not EXPORTERS:
            conn.execute(d.update().where(d.c.id == departure_id).values(
                status="failed", last_error="export_unavailable", attempts=d.c.attempts + 1, updated_at=now()))
            return "failed"
        result = EXPORTERS[0](conn, ctx, dict(row), dict(membership))
        conn.execute(d.update().where(d.c.id == departure_id).values(
            status="exported", sha256=result["sha256"], key_id=result["key_id"], exported_at=now(),
            attempts=d.c.attempts + 1, last_error=None, updated_at=now()))
        return "exported"


def pending_departures(engine: Engine, tenant_id: str) -> list[str]:
    d = T.departure
    with engine.connect() as conn:
        return list(conn.execute(sa.select(d.c.id).where(
            d.c.tenant_id == tenant_id, d.c.status.in_(("pending", "failed")))).scalars())
