"""Organization (tenant) repository and service (A3)."""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection

from .audit import AuditRepository
from .context import OperatorPrincipal, TenantContext
from .db import tables
from .errors import Conflict, Denied, NotFound
from .ids import new_id
from .settings import is_valid_key

ORG_CATEGORIES = (
    "school",
    "college",
    "university",
    "coaching_institute",
    "tutoring_organization",
    "online_learning_platform",
    "training_provider",
    "specialized_institute",
    "other",
)


class OrganizationRepository:
    """``organization`` is global; tenant-facing reads still take a TenantContext."""

    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def get_by_key(self, key: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            tables.organization.select().where(tables.organization.c.key == key)
        ).first()
        return dict(row._mapping) if row else None

    def get(self, ctx: TenantContext) -> dict[str, Any]:
        row = self.conn.execute(
            tables.organization.select().where(tables.organization.c.id == ctx.tenant_id)
        ).first()
        if row is None:
            raise NotFound()
        return dict(row._mapping)

    def insert(self, **values: Any) -> str:
        org_id = new_id()
        self.conn.execute(tables.organization.insert().values(id=org_id, **values))
        return org_id

    def set_status(self, ctx: TenantContext, status: str) -> None:
        self.conn.execute(
            tables.organization.update()
            .where(tables.organization.c.id == ctx.tenant_id)
            .values(status=status)
        )

    def update_settings(self, ctx: TenantContext, patch: dict[str, Any]) -> None:
        org = tables.organization
        self.conn.execute(
            org.update()
            .where(org.c.id == ctx.tenant_id)
            .values(settings=org.c.settings.op("||")(sa.cast(patch, org.c.settings.type)))
        )


def create_organization(
    conn: Connection,
    principal: OperatorPrincipal,
    *,
    key: str,
    display_name: str,
    category: str,
    country: str | None = None,
    region: str | None = None,
    legal_name: str | None = None,
    data_region: str | None = "ap-south-1",
) -> tuple[str, bool]:
    """Idempotent by ``key``. Returns ``(tenant_id, created)`` (CUJ 1)."""
    if not isinstance(principal, OperatorPrincipal):
        raise Denied(audit_reason="organization create requires an operator")
    if not is_valid_key(key):
        raise Conflict("organization key must be a lowercase slug", code="config.invalid")
    if category not in ORG_CATEGORIES:
        raise Conflict(f"unknown category {category!r}", code="config.invalid")
    repo = OrganizationRepository(conn)
    existing = repo.get_by_key(key)
    if existing is not None:
        return existing["id"], False
    tenant_id = repo.insert(
        key=key,
        display_name=display_name,
        legal_name=legal_name,
        category=category,
        country=country,
        region=region,
        data_region=data_region,
    )
    AuditRepository(conn).record(
        TenantContext(tenant_id, principal),
        "organization.create",
        target_type="organization",
        target_id=tenant_id,
        detail={"key": key, "category": category},
    )
    return tenant_id, True
