"""PostgreSQL repositories for institutional identity (A5).

``person`` and ``auth_identity`` are global tables and are reachable only from
the identity, invite and operator services. Every tenant table method takes a
``TenantContext`` and filters by its tenant itself (G §5.2).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection

from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables
from deeptutor.institution.ids import new_id

from .security import REFRESH_TTL, new_token, now

T = tables


def _one(row) -> dict[str, Any] | None:
    return dict(row._mapping) if row is not None else None


class PersonRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def get(self, person_id: str) -> dict[str, Any] | None:
        return _one(self.conn.execute(T.person.select().where(T.person.c.id == person_id)).first())

    def get_by_email(self, email: str, *, for_update: bool = False) -> dict[str, Any] | None:
        stmt = T.person.select().where(T.person.c.primary_email == email)
        if for_update:
            stmt = stmt.with_for_update()
        return _one(self.conn.execute(stmt).first())

    def create(self, email: str, *, display_name: str = "", status: str = "pending") -> str:
        person_id = new_id()
        self.conn.execute(
            T.person.insert().values(
                id=person_id, primary_email=email, display_name=display_name, status=status
            )
        )
        return person_id

    def mark_verified(self, person_id: str) -> None:
        self.conn.execute(
            T.person.update()
            .where(T.person.c.id == person_id, T.person.c.email_verified_at.is_(None))
            .values(email_verified_at=now())
        )

    def set_status(self, person_id: str, status: str) -> None:
        self.conn.execute(T.person.update().where(T.person.c.id == person_id).values(status=status))


class AuthIdentityRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def password_identity(self, person_id: str) -> dict[str, Any] | None:
        t = T.auth_identity
        return _one(
            self.conn.execute(
                t.select().where(t.c.person_id == person_id, t.c.provider == "password")
            ).first()
        )

    def set_password(self, person_id: str, password_hash: str) -> None:
        t = T.auth_identity
        existing = self.password_identity(person_id)
        if existing:
            self.conn.execute(
                t.update()
                .where(t.c.id == existing["id"])
                .values(password_hash=password_hash, hash_scheme="argon2id")
            )
        else:
            self.conn.execute(
                t.insert().values(
                    id=new_id(), person_id=person_id, provider="password", subject=person_id,
                    password_hash=password_hash, hash_scheme="argon2id",
                )
            )

    def touch(self, identity_id: str) -> None:
        t = T.auth_identity
        self.conn.execute(t.update().where(t.c.id == identity_id).values(last_used_at=now()))


class AuthSessionRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def create(self, ctx: TenantContext, person_id: str, *, ip_hash: str, user_agent: str) -> str:
        session_id = new_id()
        stamp = now()
        self.conn.execute(
            T.auth_session.insert().values(
                id=session_id, tenant_id=ctx.tenant_id, person_id=person_id,
                last_seen_at=stamp, expires_at=stamp + REFRESH_TTL,
                ip_hash=ip_hash, user_agent=(user_agent or "")[:200],
            )
        )
        return session_id

    def get(self, ctx: TenantContext, session_id: str) -> dict[str, Any] | None:
        t = T.auth_session
        return _one(
            self.conn.execute(
                t.select().where(t.c.tenant_id == ctx.tenant_id, t.c.id == session_id)
            ).first()
        )

    def extend(self, ctx: TenantContext, session_id: str) -> None:
        t = T.auth_session
        stamp = now()
        self.conn.execute(
            t.update()
            .where(t.c.tenant_id == ctx.tenant_id, t.c.id == session_id)
            .values(last_seen_at=stamp, expires_at=stamp + REFRESH_TTL)
        )

    def revoke(self, ctx: TenantContext, session_id: str, reason: str) -> None:
        t = T.auth_session
        self.conn.execute(
            t.update()
            .where(t.c.tenant_id == ctx.tenant_id, t.c.id == session_id, t.c.revoked_at.is_(None))
            .values(revoked_at=now(), revoked_reason=reason)
        )

    def revoke_all_for_person(self, ctx: TenantContext, person_id: str, reason: str) -> int:
        t = T.auth_session
        result = self.conn.execute(
            t.update()
            .where(t.c.tenant_id == ctx.tenant_id, t.c.person_id == person_id, t.c.revoked_at.is_(None))
            .values(revoked_at=now(), revoked_reason=reason)
        )
        return result.rowcount


class RefreshTokenRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def issue(self, ctx: TenantContext, session_id: str) -> tuple[str, str]:
        raw, digest = new_token()
        token_id = new_id()
        stamp = now()
        self.conn.execute(
            T.refresh_token.insert().values(
                id=token_id, tenant_id=ctx.tenant_id, session_id=session_id, token_hash=digest,
                issued_at=stamp, expires_at=stamp + REFRESH_TTL,
            )
        )
        return raw, token_id

    def find_for_update(self, ctx: TenantContext, digest: str) -> dict[str, Any] | None:
        t = T.refresh_token
        return _one(
            self.conn.execute(
                t.select()
                .where(t.c.tenant_id == ctx.tenant_id, t.c.token_hash == digest)
                .with_for_update()
            ).first()
        )

    def mark_used(self, ctx: TenantContext, token_id: str, replaced_by: str) -> None:
        t = T.refresh_token
        self.conn.execute(
            t.update()
            .where(t.c.tenant_id == ctx.tenant_id, t.c.id == token_id)
            .values(used_at=now(), replaced_by=replaced_by)
        )


class EmailTokenRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def create(self, ctx: TenantContext, person_id: str, purpose: str, expires_at: datetime) -> str:
        token_id = new_id()
        self.conn.execute(
            T.email_token.insert().values(
                id=token_id, tenant_id=ctx.tenant_id, person_id=person_id,
                purpose=purpose, expires_at=expires_at,
            )
        )
        return token_id

    def set_hash(self, ctx: TenantContext, token_id: str, digest: str) -> None:
        t = T.email_token
        self.conn.execute(
            t.update().where(t.c.tenant_id == ctx.tenant_id, t.c.id == token_id).values(token_hash=digest)
        )

    def get(self, ctx: TenantContext, token_id: str) -> dict[str, Any] | None:
        t = T.email_token
        return _one(
            self.conn.execute(t.select().where(t.c.tenant_id == ctx.tenant_id, t.c.id == token_id)).first()
        )

    def find_valid_for_update(self, ctx: TenantContext, digest: str, purpose: str) -> dict[str, Any] | None:
        t = T.email_token
        return _one(
            self.conn.execute(
                t.select()
                .where(
                    t.c.tenant_id == ctx.tenant_id, t.c.token_hash == digest, t.c.purpose == purpose,
                    t.c.used_at.is_(None), t.c.expires_at > now(),
                )
                .with_for_update()
            ).first()
        )

    def mark_used(self, ctx: TenantContext, token_id: str) -> None:
        t = T.email_token
        self.conn.execute(
            t.update().where(t.c.tenant_id == ctx.tenant_id, t.c.id == token_id).values(used_at=now())
        )

    def invalidate_open(self, ctx: TenantContext, person_id: str, purpose: str) -> None:
        t = T.email_token
        self.conn.execute(
            t.update()
            .where(
                t.c.tenant_id == ctx.tenant_id, t.c.person_id == person_id,
                t.c.purpose == purpose, t.c.used_at.is_(None),
            )
            .values(used_at=now())
        )


class MembershipRepository:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def get(self, ctx: TenantContext, membership_id: str, *, for_update: bool = False) -> dict[str, Any] | None:
        t = T.membership
        stmt = t.select().where(t.c.tenant_id == ctx.tenant_id, t.c.id == membership_id)
        if for_update:
            stmt = stmt.with_for_update()
        return _one(self.conn.execute(stmt).first())

    def find(self, ctx: TenantContext, person_id: str, role_key: str) -> dict[str, Any] | None:
        t = T.membership
        return _one(
            self.conn.execute(
                t.select().where(
                    t.c.tenant_id == ctx.tenant_id, t.c.person_id == person_id, t.c.role_key == role_key
                )
            ).first()
        )

    def list_for_person(self, ctx: TenantContext, person_id: str) -> list[dict[str, Any]]:
        t = T.membership
        rows = self.conn.execute(
            t.select().where(t.c.tenant_id == ctx.tenant_id, t.c.person_id == person_id).order_by(t.c.created_at)
        )
        return [dict(r._mapping) for r in rows]

    def create(self, ctx: TenantContext, person_id: str, role_key: str, *, unit_id: str | None = None) -> str:
        membership_id = new_id()
        self.conn.execute(
            T.membership.insert().values(
                id=membership_id, tenant_id=ctx.tenant_id, person_id=person_id,
                role_key=role_key, unit_id=unit_id, status="invited",
            )
        )
        return membership_id

    def set_status(self, ctx: TenantContext, membership_id: str, status: str) -> None:
        t = T.membership
        values: dict[str, Any] = {"status": status}
        if status == "active":
            values["valid_from"] = sa.func.coalesce(t.c.valid_from, now())
        if status == "ended":
            values["valid_to"] = now()
        self.conn.execute(
            t.update().where(t.c.tenant_id == ctx.tenant_id, t.c.id == membership_id).values(**values)
        )
