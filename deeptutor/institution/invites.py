"""Invitation primitive (A7, IP-D26): email-bound, single-use, 7-day expiry,
claimed only with proof of inbox control. Roster import (sub-draft D) builds on it.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.engine import Connection, Engine

from .audit import AuditRepository
from .context import OperatorPrincipal, PersonPrincipal, TenantContext
from .db import tables, unit_of_work
from .errors import AuthRequired, Conflict, Denied, InvalidToken, NotFound
from .identity import AuthenticatedPerson, ratelimit
from .identity.pg import (
    AuthIdentityRepository,
    AuthSessionRepository,
    MembershipRepository,
    PersonRepository,
)
from .identity.security import (
    INVITE_TTL,
    hash_password,
    hash_token,
    mask_email,
    normalise_email,
    now,
)
from .ids import new_id
from .mail.outbox import OutboundEmailRepository, SuppressionRepository
from .org import OrganizationRepository

T = tables.invite
PRIVILEGED_ROLES = frozenset({"owner", "admin"})
INVITABLE_ROLES = frozenset({"owner", "admin", "advisor", "instructor", "learner"})


def check_role_ceiling(principal, role_key: str) -> None:
    """Invites never grant owner/admin, except an owner invite by an operator (A7)."""
    if role_key not in INVITABLE_ROLES:
        raise Conflict(f"role {role_key!r} cannot be invited", code="config.invalid")
    if role_key in PRIVILEGED_ROLES:
        if not (isinstance(principal, OperatorPrincipal) and role_key == "owner"):
            raise Denied("This role cannot be granted by invitation.", audit_reason="role ceiling")


class InviteRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def insert(self, ctx: TenantContext, *, email: str, role_key: str, membership_id: str) -> str:
        invite_id = new_id()
        self.conn.execute(
            T.insert().values(
                id=invite_id, tenant_id=ctx.tenant_id, email=email, role_key=role_key,
                membership_id=membership_id, expires_at=now() + INVITE_TTL,
                invited_by_type=ctx.actor_type, invited_by_id=ctx.actor_id,
            )
        )
        return invite_id

    def get(self, ctx: TenantContext, invite_id: str, *, for_update: bool = False) -> dict[str, Any] | None:
        stmt = T.select().where(T.c.tenant_id == ctx.tenant_id, T.c.id == invite_id)
        if for_update:
            stmt = stmt.with_for_update()
        row = self.conn.execute(stmt).first()
        return dict(row._mapping) if row else None

    def find_by_hash(self, ctx: TenantContext, digest: str, *, for_update: bool = False) -> dict[str, Any] | None:
        stmt = T.select().where(T.c.tenant_id == ctx.tenant_id, T.c.token_hash == digest)
        if for_update:
            stmt = stmt.with_for_update()
        row = self.conn.execute(stmt).first()
        return dict(row._mapping) if row else None

    def revoke_open_for_membership(self, ctx: TenantContext, membership_id: str) -> None:
        self.conn.execute(
            T.update()
            .where(
                T.c.tenant_id == ctx.tenant_id, T.c.membership_id == membership_id,
                T.c.claimed_at.is_(None), T.c.revoked_at.is_(None),
            )
            .values(revoked_at=now())
        )

    def set_token(self, ctx: TenantContext, invite_id: str, digest: str) -> None:
        self.conn.execute(
            T.update()
            .where(T.c.tenant_id == ctx.tenant_id, T.c.id == invite_id)
            .values(token_hash=digest, sent_at=now())
        )

    def mark(self, ctx: TenantContext, invite_id: str, **values: Any) -> None:
        self.conn.execute(T.update().where(T.c.tenant_id == ctx.tenant_id, T.c.id == invite_id).values(**values))


def _usable(invite: dict[str, Any] | None) -> bool:
    return bool(
        invite
        and invite["claimed_at"] is None
        and invite["revoked_at"] is None
        and invite["expires_at"] > now()
    )


def ensure_membership(
    conn: Connection, ctx: TenantContext, *, email: str, role_key: str, unit_id: str | None = None,
    display_name: str = "",
) -> tuple[str, str]:
    """Find or create the Person (pending) and the Membership (``invited``).

    Returns ``(person_id, membership_id)``. A Person is never duplicated: one row
    per normalised email (A5). The role ceiling applies to every caller (A7).
    """
    check_role_ceiling(ctx.principal, role_key)
    email = normalise_email(email)
    if SuppressionRepository(conn).is_suppressed(email):
        raise Conflict("This address cannot receive email.", code="mail.suppressed")
    people = PersonRepository(conn)
    person = people.get_by_email(email, for_update=True)
    person_id = person["id"] if person else people.create(email, display_name=display_name, status="pending")
    memberships = MembershipRepository(conn)
    membership = memberships.find(ctx, person_id, role_key)
    if membership is None:
        return person_id, memberships.create(ctx, person_id, role_key, unit_id=unit_id)
    if membership["status"] == "active":
        raise Conflict("This person already holds that role.", code="invite.already_member")
    if membership["status"] in {"ended", "suspended"}:
        memberships.set_status(ctx, membership["id"], "invited")
    return person_id, membership["id"]


def issue_invite(conn: Connection, ctx: TenantContext, membership_id: str) -> tuple[str, str]:
    """A fresh invite for an ``invited``/``pending`` Membership. Re-inviting revokes
    older tokens (A7). Returns ``(invite_id, outbound_email_id)``."""
    membership = MembershipRepository(conn).get(ctx, membership_id)
    if membership is None:
        raise NotFound()
    check_role_ceiling(ctx.principal, membership["role_key"])
    person = PersonRepository(conn).get(membership["person_id"])
    email = person["primary_email"]
    if SuppressionRepository(conn).is_suppressed(email):
        raise Conflict("This address cannot receive email.", code="mail.suppressed")
    invites = InviteRepository(conn)
    invites.revoke_open_for_membership(ctx, membership_id)
    invite_id = invites.insert(ctx, email=email, role_key=membership["role_key"], membership_id=membership_id)
    outbound_id = OutboundEmailRepository(conn).queue(
        ctx, purpose="invite", recipient=email, related_type="invite", related_id=invite_id
    )
    AuditRepository(conn).record(
        ctx, "invite.create", target_type="invite", target_id=invite_id,
        detail={"role_key": membership["role_key"], "membership_id": membership_id},
    )
    return invite_id, outbound_id


def create_invite(
    conn: Connection, ctx: TenantContext, *, email: str, role_key: str, unit_id: str | None = None
) -> tuple[str, str]:
    """Create (or re-issue) a single invite. Returns ``(invite_id, outbound_email_id)``.

    Authorization (``people.invite``) is the caller's job; the role ceiling is
    enforced here so no caller can skip it.
    """
    _, membership_id = ensure_membership(conn, ctx, email=email, role_key=role_key, unit_id=unit_id)
    return issue_invite(conn, ctx, membership_id)


def revoke_invite(conn: Connection, ctx: TenantContext, invite_id: str) -> None:
    invites = InviteRepository(conn)
    invite = invites.get(ctx, invite_id, for_update=True)
    if invite is None:
        raise NotFound()
    if invite["claimed_at"] is None and invite["revoked_at"] is None:
        invites.mark(ctx, invite_id, revoked_at=now())
        membership = MembershipRepository(conn).get(ctx, invite["membership_id"])
        if membership and membership["status"] in {"invited", "pending"}:
            MembershipRepository(conn).set_status(ctx, membership["id"], "ended")
    AuditRepository(conn).record(ctx, "invite.revoke", target_type="invite", target_id=invite_id)


class InviteClaims:
    """Public claim flow; bound to the deployment tenant."""

    def __init__(self, engine: Engine, tenant_id: str) -> None:
        self.engine = engine
        self.tenant_id = tenant_id
        self.ctx = TenantContext(tenant_id, PersonPrincipal("anonymous", "none"))

    def preview(self, raw_token: str, *, ip: str) -> dict[str, Any]:
        ratelimit.hit("claim.ip", ip)
        with self.engine.connect() as conn:
            invite = InviteRepository(conn).find_by_hash(self.ctx, hash_token(raw_token))
            if not _usable(invite):
                raise InvalidToken("This invitation is invalid or has expired.", status=404)
            org = OrganizationRepository(conn).get(self.ctx)
            person = PersonRepository(conn).get_by_email(invite["email"])
            identity = AuthIdentityRepository(conn).password_identity(person["id"]) if person else None
        return {
            "organization": org["display_name"],
            "role_key": invite["role_key"],
            "email": mask_email(invite["email"]),
            "account_exists": bool(identity and person["email_verified_at"]),
        }

    def claim(
        self,
        raw_token: str,
        *,
        ip: str,
        password: str | None = None,
        authenticated: AuthenticatedPerson | None = None,
    ) -> dict[str, Any]:
        ratelimit.hit("claim.ip", ip)
        password_hash = hash_password(password) if password else None
        with unit_of_work(self.engine) as conn:
            invites = InviteRepository(conn)
            invite = invites.find_by_hash(self.ctx, hash_token(raw_token), for_update=True)
            if not _usable(invite):
                raise InvalidToken("This invitation is invalid or has expired.")
            people = PersonRepository(conn)
            identities = AuthIdentityRepository(conn)
            person = people.get_by_email(invite["email"], for_update=True)
            if person is None:  # pragma: no cover - create_invite always creates one
                raise InvalidToken("This invitation is invalid or has expired.")
            identity = identities.password_identity(person["id"])
            created_account = False
            if identity is None or person["email_verified_at"] is None:
                # No usable account for this address yet. The link proves inbox
                # control, so the claimer sets the credentials. An unverified
                # pre-registered account is overwritten and its sessions revoked:
                # it can never capture the membership (A7).
                if not password_hash:
                    raise InvalidToken("Choose a password to accept this invitation.", code="password.required", status=422)
                if identity is not None:
                    AuthSessionRepository(conn).revoke_all_for_person(
                        self.ctx, person["id"], "invite_claim_unverified_account"
                    )
                identities.set_password(person["id"], password_hash)
                created_account = identity is None
            else:
                # A verified account exists: the claimer must be signed in as it.
                if authenticated is None:
                    raise AuthRequired("Sign in with the invited email address to accept.", code="invite.login_required")
                if authenticated.principal.person_id != person["id"]:
                    raise Denied("This invitation was sent to a different email address.", code="invite.email_mismatch")
            people.mark_verified(person["id"])
            if person["status"] == "pending":
                people.set_status(person["id"], "active")
            memberships = MembershipRepository(conn)
            membership = memberships.get(self.ctx, invite["membership_id"], for_update=True)
            if membership is None or membership["status"] not in {"invited", "pending"}:
                raise InvalidToken("This invitation is no longer valid.")
            memberships.set_status(self.ctx, membership["id"], "active")
            # Pending enrollments (roster import, D6) start with the Membership.
            activate_pending_enrollments(conn, self.ctx, membership["id"])
            invites.mark(self.ctx, invite["id"], claimed_at=now())
            actor = authenticated.principal if authenticated else PersonPrincipal(person["id"], "invite-claim")
            AuditRepository(conn).record(
                TenantContext(self.tenant_id, actor), "invite.claim", target_type="invite",
                target_id=invite["id"], detail={"membership_id": membership["id"], "created_account": created_account},
            )
            return {
                "person_id": person["id"],
                "membership_id": membership["id"],
                "created_account": created_account,
            }


def invite_status(conn: Connection, ctx: TenantContext, invite_id: str) -> dict[str, Any]:
    """For the dashboard: shows 'undeliverable' after a bounce or complaint (A12)."""
    invite = InviteRepository(conn).get(ctx, invite_id)
    if invite is None:
        raise NotFound()
    message = OutboundEmailRepository(conn).latest_for(ctx, "invite", invite_id)
    delivery = message["status"] if message else None
    return {
        "invite_id": invite_id,
        "claimed": invite["claimed_at"] is not None,
        "revoked": invite["revoked_at"] is not None,
        "expired": invite["expires_at"] <= now(),
        "delivery": "undeliverable" if delivery in {"bounced", "complained", "suppressed"} else delivery,
    }


def activate_pending_enrollments(conn: Connection, ctx: TenantContext, membership_id: str) -> int:
    e = tables.enrollment
    result = conn.execute(
        e.update()
        .where(e.c.tenant_id == ctx.tenant_id, e.c.membership_id == membership_id, e.c.status == "pending")
        .values(status="active", started_at=now())
    )
    return result.rowcount or 0


__all__ = [
    "InviteClaims",
    "activate_pending_enrollments",
    "ensure_membership",
    "issue_invite",
    "InviteRepository",
    "check_role_ceiling",
    "create_invite",
    "invite_status",
    "revoke_invite",
]
