"""``authorize()`` — the only institutional decision function (A6, I13).

Checks, in order: principal type; tenant of the resource; an active
membership in the tenant whose role grants the permission; and, for
relationship-scoped permissions, the relationship (e.g. an active ``instructs``
assignment to the Run). A dedicated database never replaces these checks.

Every refusal is audited in its own transaction, so the record survives the
caller's rollback. Cross-tenant and unrelated ids are refused as 404, so ids
cannot be probed (G §5.4).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.context import PersonPrincipal, TenantContext
from deeptutor.institution.db import tables, unit_of_work
from deeptutor.institution.errors import Denied, NotFound
from deeptutor.institution.identity.security import now

from .permissions import ADVISOR_INVITABLE, ROLE_PERMISSIONS


@dataclass(frozen=True)
class Resource:
    type: str
    id: str | None = None
    tenant_id: str | None = None
    run_id: str | None = None
    attrs: tuple[tuple[str, Any], ...] = ()

    def attr(self, key: str) -> Any:
        return dict(self.attrs).get(key)


@dataclass(frozen=True)
class Authorization:
    membership: dict[str, Any]


RelationCheck = Callable[[Connection, TenantContext, dict[str, Any], Resource | None], bool]

#: (permission, role_key) -> relationship check. Absent = role alone suffices.
RELATION_CHECKS: dict[tuple[str, str], RelationCheck] = {}


def relation(permission: str, *roles: str):
    def register(fn: RelationCheck) -> RelationCheck:
        for role in roles:
            RELATION_CHECKS[(permission, role)] = fn
        return fn

    return register


def active_memberships(conn: Connection, ctx: TenantContext, person_id: str) -> list[dict[str, Any]]:
    m = tables.membership
    stamp = now()
    rows = conn.execute(
        m.select().where(
            m.c.tenant_id == ctx.tenant_id,
            m.c.person_id == person_id,
            m.c.status == "active",
            sa.or_(m.c.valid_from.is_(None), m.c.valid_from <= stamp),
            sa.or_(m.c.valid_to.is_(None), m.c.valid_to > stamp),
        )
    )
    return [dict(r._mapping) for r in rows]


def has_assignment(conn: Connection, ctx: TenantContext, membership_id: str, relation_: str,
                   target_type: str, target_id: str | None) -> bool:
    if not target_id:
        return False
    a = tables.assignment
    stamp = now()
    return conn.execute(
        sa.select(a.c.id).where(
            a.c.tenant_id == ctx.tenant_id,
            a.c.membership_id == membership_id,
            a.c.relation == relation_,
            a.c.target_type == target_type,
            a.c.target_id == target_id,
            a.c.valid_from <= stamp,
            sa.or_(a.c.valid_to.is_(None), a.c.valid_to > stamp),
        )
    ).first() is not None


@relation("people.invite", "advisor")
def _advisor_invite_ceiling(conn, ctx, membership, resource) -> bool:
    return resource is not None and resource.attr("role_key") in ADVISOR_INVITABLE


@relation("programme.read", "instructor")
@relation("content.read", "instructor")
@relation("evidence.judge", "instructor")
@relation("run.summary.read", "instructor")
@relation("submission.read.run", "instructor")
@relation("evidence.read.run", "instructor")
@relation("conversation.read.shared", "instructor")
def _instructs_run(conn, ctx, membership, resource) -> bool:
    if resource is None or resource.run_id is None:
        return resource is not None and resource.type == "programme" and resource.id is None
    return has_assignment(conn, ctx, membership["id"], "instructs", "run", resource.run_id)


@relation("people.read", "instructor")
def _instructor_reads_assigned_run(conn, ctx, membership, resource) -> bool:
    """Instructors see the people of Runs they instruct, never the tenant list (D8)."""
    return bool(resource is not None and resource.run_id
                and has_assignment(conn, ctx, membership["id"], "instructs", "run", resource.run_id))


@relation("programme.read", "learner")
@relation("content.read", "learner")
@relation("evidence.submit.self", "learner")
def _learner_enrolled(conn, ctx, membership, resource) -> bool:
    """Enrollment lives in the education core (S4); registered there."""
    from deeptutor.institution.education import learner_enrolled

    if resource is None or resource.run_id is None:
        return resource is not None and resource.type == "programme" and resource.id is None
    return learner_enrolled(conn, ctx, membership["id"], resource.run_id)


def _refuse(engine: Engine, ctx: TenantContext, permission: str, resource: Resource | None,
            reason: str, *, not_found: bool) -> None:
    with unit_of_work(engine) as conn:
        AuditRepository(conn).record(
            ctx, "authz.denied",
            target_type=resource.type if resource else "permission",
            target_id=(resource.id if resource and resource.id else permission),
            reason=reason,
            detail={"permission": permission},
        )
    if not_found:
        raise NotFound("Not found.", audit_reason=reason)
    raise Denied("You do not have access to this.", audit_reason=reason)


def authorize(
    engine: Engine, ctx: TenantContext, permission: str, resource: Resource | None = None
) -> Authorization:
    principal = ctx.principal
    if not isinstance(principal, PersonPrincipal):
        # Operators, systems and agents never pass (I8, I11).
        _refuse(engine, ctx, permission, resource, f"principal type {principal.actor_type}", not_found=False)
    if resource is not None and resource.tenant_id and resource.tenant_id != ctx.tenant_id:
        _refuse(engine, ctx, permission, resource, "cross-tenant resource", not_found=True)
    with engine.connect() as conn:
        memberships = active_memberships(conn, ctx, principal.person_id)
        granting = [m for m in memberships if permission in ROLE_PERMISSIONS.get(m["role_key"], ())]
        for membership in granting:
            check = RELATION_CHECKS.get((permission, membership["role_key"]))
            if check is None or check(conn, ctx, membership, resource):
                return Authorization(membership)
    if not granting:
        # A role refusal is 403; 404 is kept for cross-tenant and unrelated ids.
        _refuse(engine, ctx, permission, resource, "no active role grants the permission", not_found=False)
    _refuse(engine, ctx, permission, resource, "relationship missing",
            not_found=bool(resource and (resource.id or resource.run_id)))
    raise AssertionError("unreachable")  # pragma: no cover
