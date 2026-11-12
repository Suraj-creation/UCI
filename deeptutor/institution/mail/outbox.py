"""``outbound_email`` and ``email_suppression`` repositories (A12).

A message row is created *queued* in the business transaction; the mail job
generates the single-use token, sends, and records the result. Raw tokens are
never stored anywhere, the job queue included.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Connection

from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables
from deeptutor.institution.ids import new_id

TEMPLATE_VERSION = "1"


def now() -> datetime:
    return datetime.now(UTC)


class OutboundEmailRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def queue(
        self, ctx: TenantContext, *, purpose: str, recipient: str, related_type: str, related_id: str
    ) -> str:
        message_id = new_id()
        self.conn.execute(
            tables.outbound_email.insert().values(
                id=message_id, tenant_id=ctx.tenant_id, purpose=purpose, recipient_email=recipient,
                related_type=related_type, related_id=related_id, status="queued",
                template_id=purpose, template_version=TEMPLATE_VERSION, updated_at=now(),
            )
        )
        return message_id

    def get_for_update(self, ctx: TenantContext, message_id: str) -> dict[str, Any] | None:
        t = tables.outbound_email
        row = self.conn.execute(
            t.select().where(t.c.tenant_id == ctx.tenant_id, t.c.id == message_id).with_for_update()
        ).first()
        return dict(row._mapping) if row else None

    def update(self, ctx: TenantContext, message_id: str, **values: Any) -> None:
        t = tables.outbound_email
        self.conn.execute(
            t.update()
            .where(t.c.tenant_id == ctx.tenant_id, t.c.id == message_id)
            .values(updated_at=now(), **values)
        )

    def find_by_provider_id(self, provider_message_id: str) -> dict[str, Any] | None:
        """SNS events carry only the SES id; the tenant comes from the matched row."""
        t = tables.outbound_email
        row = self.conn.execute(t.select().where(t.c.ses_message_id == provider_message_id)).first()
        return dict(row._mapping) if row else None

    def latest_for(self, ctx: TenantContext, related_type: str, related_id: str) -> dict[str, Any] | None:
        t = tables.outbound_email
        row = self.conn.execute(
            t.select()
            .where(t.c.tenant_id == ctx.tenant_id, t.c.related_type == related_type, t.c.related_id == related_id)
            .order_by(t.c.created_at.desc(), t.c.id.desc())
        ).first()
        return dict(row._mapping) if row else None


class SuppressionRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def is_suppressed(self, email: str) -> bool:
        t = tables.email_suppression
        return self.conn.execute(sa.select(t.c.email).where(t.c.email == email)).first() is not None

    def suppress(self, email: str, reason: str) -> None:
        stmt = pg_insert(tables.email_suppression).values(email=email, reason=reason)
        self.conn.execute(stmt.on_conflict_do_nothing(index_elements=["email"]))
