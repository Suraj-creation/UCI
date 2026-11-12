"""Audit repository (A9). Written inside the caller's transaction (I7)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.engine import Connection

from .context import Principal, TenantContext
from .db import tables
from .ids import new_id

#: Keys never allowed in ``detail`` (no secrets, no conversation text).
_FORBIDDEN_DETAIL_KEYS = frozenset(
    {"password", "token", "secret", "totp", "content", "message", "prompt", "transcript", "url"}
)


def _clean(detail: dict[str, Any] | None) -> dict[str, Any]:
    detail = dict(detail or {})
    bad = sorted(key for key in detail if key.lower() in _FORBIDDEN_DETAIL_KEYS)
    if bad:
        raise ValueError(f"audit detail must not carry {bad}")
    return detail


class AuditRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def record(
        self,
        ctx: TenantContext,
        action: str,
        *,
        target_type: str,
        target_id: str,
        reason: str | None = None,
        detail: dict[str, Any] | None = None,
        context_ref_id: str | None = None,
        on_behalf_of: str | None = None,
    ) -> str:
        event_id = new_id()
        self.conn.execute(
            tables.audit_event.insert().values(
                id=event_id,
                tenant_id=ctx.tenant_id,
                actor_type=ctx.actor_type,
                actor_id=ctx.actor_id,
                on_behalf_of=on_behalf_of,
                action=action,
                target_type=target_type,
                target_id=target_id,
                context_ref_id=context_ref_id,
                reason=reason,
                detail=_clean(detail),
            )
        )
        return event_id

    def list_for_tenant(self, ctx: TenantContext, *, limit: int = 100) -> list[dict[str, Any]]:
        table = tables.audit_event
        rows = self.conn.execute(
            table.select()
            .where(table.c.tenant_id == ctx.tenant_id)
            .order_by(table.c.at.desc(), table.c.id.desc())
            .limit(limit)
        )
        return [dict(row._mapping) for row in rows]

    def record_operator_global(
        self,
        principal: Principal,
        action: str,
        *,
        target_type: str,
        target_id: str,
        detail: dict[str, Any] | None = None,
    ) -> str:
        """Operator actions that precede any tenant (e.g. ``operator create``)."""
        event_id = new_id()
        self.conn.execute(
            tables.operator_audit.insert().values(
                id=event_id,
                actor_type=principal.actor_type,
                actor_id=principal.actor_id,
                action=action,
                target_type=target_type,
                target_id=target_id,
                detail=_clean(detail),
            )
        )
        return event_id
