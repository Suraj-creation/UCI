"""Sharing, break-glass, visibility and the memory preference (sub-draft E §E8, §E10).

Transcripts are never visible by role (G3). The only routes to a learner's
institutional conversation are the learner's own snapshot share and an approved,
time-boxed, learner-visible break-glass whose approver is a different Person.
Every read is audited in the same unit of work as the check (GF-E19).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import Conflict, Denied, InstitutionError, NotFound
from deeptutor.institution.identity.security import now
from deeptutor.institution.ids import new_id
from deeptutor.institution.mail.outbox import OutboundEmailRepository

REASON_CODES = ("safety", "conduct_investigation", "legal_request", "learner_request")


def policy(conn: Connection, ctx: TenantContext) -> dict[str, Any]:
    settings = conn.execute(sa.select(T.organization.c.settings).where(
        T.organization.c.id == ctx.tenant_id)).scalar_one() or {}
    return dict(settings.get("policy") or {})


def visibility(conn: Connection, ctx: TenantContext) -> dict[str, Any]:
    raw = policy(conn, ctx).get("visibility") or {}
    return {
        "evidence_learner_level": list(raw.get("evidence_learner_level") or []),
        "evidence_export": list(raw.get("evidence_export") or []),
        "break_glass": raw.get("break_glass") or "maker_checker",
        "break_glass_max_hours": int(raw.get("break_glass_max_hours") or 72),
    }


def _own_session(conn: Connection, ctx: TenantContext, session_id: str, *, for_update: bool = False,
                 context_ref_id: str | None = None) -> dict:
    s = T.inst_session
    stmt = s.select().where(s.c.tenant_id == ctx.tenant_id, s.c.id == session_id,
                            s.c.person_id == ctx.principal.person_id)
    if context_ref_id is not None:
        stmt = stmt.where(s.c.context_ref_id == context_ref_id)
    if for_update:
        stmt = stmt.with_for_update()
    row = conn.execute(stmt).mappings().first()
    if row is None:
        raise NotFound()
    return dict(row)


def _transcript(conn: Connection, ctx: TenantContext, session_id: str, *, up_to: int | None = None) -> list[dict]:
    m = T.inst_message
    stmt = (sa.select(m.c.id, m.c.role, m.c.content, m.c.created_at)
            .where(m.c.tenant_id == ctx.tenant_id, m.c.session_id == session_id, m.c.superseded_at.is_(None))
            .order_by(m.c.id))
    if up_to is not None:
        stmt = stmt.where(m.c.id <= up_to)
    return [dict(r) for r in conn.execute(stmt).mappings()]


# ------------------------------------------------------------------ shares


def share(engine: Engine, ctx: TenantContext, session_id: str, *, context_ref_id: str | None = None) -> dict[str, Any]:
    """Snapshot share up to the latest message; sharing again moves the watermark."""
    with unit_of_work(engine) as conn:
        session = _own_session(conn, ctx, session_id, for_update=True, context_ref_id=context_ref_id)
        latest = conn.execute(sa.select(sa.func.max(T.inst_message.c.id)).where(
            T.inst_message.c.tenant_id == ctx.tenant_id, T.inst_message.c.session_id == session_id)).scalar_one()
        if latest is None:
            raise Conflict("There is nothing to share yet.", code="share.empty")
        cs = T.conversation_share
        conn.execute(cs.update().where(cs.c.tenant_id == ctx.tenant_id, cs.c.session_id == session_id,
                                       cs.c.revoked_at.is_(None)).values(revoked_at=now()))
        share_id = new_id()
        conn.execute(cs.insert().values(id=share_id, tenant_id=ctx.tenant_id, session_id=session["id"],
                                        up_to_message_id=latest, created_by_person_id=ctx.principal.person_id))
        AuditRepository(conn).record(ctx, "conversation.share", target_type="inst_session", target_id=session_id)
    return {"share_id": share_id, "up_to_message_id": latest}


def unshare(engine: Engine, ctx: TenantContext, session_id: str, *, context_ref_id: str | None = None) -> None:
    with unit_of_work(engine) as conn:
        _own_session(conn, ctx, session_id, context_ref_id=context_ref_id)
        cs = T.conversation_share
        conn.execute(cs.update().where(cs.c.tenant_id == ctx.tenant_id, cs.c.session_id == session_id,
                                       cs.c.revoked_at.is_(None)).values(revoked_at=now()))
        AuditRepository(conn).record(ctx, "conversation.unshare", target_type="inst_session", target_id=session_id)


def shared_list(engine: Engine, ctx: TenantContext, run_id: str) -> list[dict[str, Any]]:
    authorize(engine, ctx, "conversation.read.shared", Resource("run", run_id, run_id=run_id))
    cs, s, p = T.conversation_share, T.inst_session, T.person
    with engine.connect() as conn:
        rows = conn.execute(
            sa.select(cs.c.id.label("share_id"), cs.c.created_at.label("shared_at"), s.c.title,
                      p.c.display_name.label("learner"))
            .join(s, sa.and_(s.c.tenant_id == cs.c.tenant_id, s.c.id == cs.c.session_id))
            .join(p, p.c.id == s.c.person_id)
            .where(cs.c.tenant_id == ctx.tenant_id, s.c.run_id == run_id, cs.c.revoked_at.is_(None),
                   s.c.deleted_at.is_(None))
            .order_by(cs.c.created_at.desc())).mappings()
        return [dict(r) for r in rows]


def read_shared(engine: Engine, ctx: TenantContext, share_id: str) -> dict[str, Any]:
    cs, s = T.conversation_share, T.inst_session
    with engine.connect() as conn:
        found = conn.execute(sa.select(s.c.run_id).join(cs, sa.and_(cs.c.tenant_id == s.c.tenant_id,
                                                                     cs.c.session_id == s.c.id))
                             .where(cs.c.tenant_id == ctx.tenant_id, cs.c.id == share_id)).scalar_one_or_none()
    if found is None:
        raise NotFound()
    authorize(engine, ctx, "conversation.read.shared", Resource("run", found, run_id=found))
    with unit_of_work(engine) as conn:
        row = conn.execute(sa.select(cs, s.c.title).join(s, sa.and_(s.c.tenant_id == cs.c.tenant_id,
                                                                     s.c.id == cs.c.session_id))
                           .where(cs.c.tenant_id == ctx.tenant_id, cs.c.id == share_id)
                           .with_for_update(of=cs)).mappings().first()
        if row is None or row["revoked_at"] is not None:
            raise NotFound()
        AuditRepository(conn).record(ctx, "conversation.read", target_type="inst_session",
                                     target_id=row["session_id"], detail={"basis": "share"})
        return {"title": row["title"], "shared_at": row["created_at"],
                "messages": _transcript(conn, ctx, row["session_id"], up_to=row["up_to_message_id"])}


# ------------------------------------------------------------- break-glass


def _person_of(conn: Connection, ctx: TenantContext, membership_id: str) -> str:
    return conn.execute(sa.select(T.membership.c.person_id).where(
        T.membership.c.tenant_id == ctx.tenant_id, T.membership.c.id == membership_id)).scalar_one()


def _expire(conn: Connection, ctx: TenantContext) -> None:
    b = T.break_glass
    conn.execute(b.update().where(b.c.tenant_id == ctx.tenant_id, b.c.status == "approved",
                                  b.c.expires_at <= now()).values(status="expired"))


def request_break_glass(engine: Engine, ctx: TenantContext, *, learner_membership_id: str, run_key: str,
                        reason_code: str, reason: str, hours: int) -> str:
    granted = authorize(engine, ctx, "conversation.break_glass.request", Resource("break_glass"))
    if reason_code not in REASON_CODES or not 20 <= len(reason.strip()) <= 1000:
        raise InstitutionError("Choose a reason code and explain in 20-1000 characters.", code="config.invalid", status=422)
    with unit_of_work(engine) as conn:
        rules = visibility(conn, ctx)
        if rules["break_glass"] == "disabled":
            raise Denied("Break-glass access is disabled by your institution's policy.", code="break_glass.disabled")
        if not 1 <= hours <= rules["break_glass_max_hours"]:
            raise InstitutionError(f"Choose 1-{rules['break_glass_max_hours']} hours.", code="config.invalid", status=422)
        membership = conn.execute(T.membership.select().where(
            T.membership.c.tenant_id == ctx.tenant_id, T.membership.c.id == learner_membership_id)).mappings().first()
        run = conn.execute(T.run.select().where(T.run.c.tenant_id == ctx.tenant_id, T.run.c.key == run_key)).mappings().first()
        if membership is None or membership["role_key"] != "learner" or run is None:
            raise NotFound()
        if membership["person_id"] == ctx.principal.person_id:
            raise Denied("You cannot request access to your own conversations.")
        request_id = new_id()
        conn.execute(T.break_glass.insert().values(
            id=request_id, tenant_id=ctx.tenant_id, learner_membership_id=learner_membership_id, run_id=run["id"],
            requested_by_person_id=ctx.principal.person_id, requested_by_membership_id=granted.membership["id"],
            reason_code=reason_code, reason=reason.strip(), hours=hours, status="requested"))
        AuditRepository(conn).record(ctx, "break_glass.request", target_type="break_glass", target_id=request_id,
                                     detail={"reason_code": reason_code, "hours": hours})
    return request_id


def decide_break_glass(engine: Engine, ctx: TenantContext, request_id: str, *, approve: bool) -> str:
    authorize(engine, ctx, "conversation.break_glass.approve", Resource("break_glass", request_id))
    with unit_of_work(engine) as conn:
        b = T.break_glass
        row = conn.execute(b.select().where(b.c.tenant_id == ctx.tenant_id, b.c.id == request_id)
                           .with_for_update()).mappings().first()
        if row is None:
            raise NotFound()
        if row["status"] != "requested":
            raise Conflict(f"This request is {row['status']}.", code="break_glass.state")
        if row["requested_by_person_id"] == ctx.principal.person_id:
            # Persons, not memberships: one Person may hold owner and admin (GF-E8).
            raise Denied("A different administrator must decide this request.", code="break_glass.maker_checker")
        if not approve:
            conn.execute(b.update().where(b.c.id == request_id).values(status="denied"))
            AuditRepository(conn).record(ctx, "break_glass.deny", target_type="break_glass", target_id=request_id)
            return "denied"
        stamp = now()
        conn.execute(b.update().where(b.c.id == request_id).values(
            status="approved", approved_by_person_id=ctx.principal.person_id, approved_at=stamp,
            expires_at=stamp + timedelta(hours=row["hours"])))
        learner_person = _person_of(conn, ctx, row["learner_membership_id"])
        email = conn.execute(sa.select(T.person.c.primary_email).where(T.person.c.id == learner_person)).scalar_one()
        outbound_id = OutboundEmailRepository(conn).queue(ctx, purpose="notice", recipient=email,
                                                          related_type="break_glass", related_id=request_id)
        AuditRepository(conn).record(ctx, "break_glass.approve", target_type="break_glass", target_id=request_id,
                                     detail={"hours": row["hours"]})
    from deeptutor.institution.jobs import dispatch_mail

    dispatch_mail([outbound_id])
    return "approved"


def revoke_break_glass(engine: Engine, ctx: TenantContext, request_id: str) -> None:
    authorize(engine, ctx, "conversation.break_glass.request", Resource("break_glass", request_id))
    with unit_of_work(engine) as conn:
        b = T.break_glass
        row = conn.execute(b.select().where(b.c.tenant_id == ctx.tenant_id, b.c.id == request_id)
                           .with_for_update()).mappings().first()
        if row is None:
            raise NotFound()
        if ctx.principal.person_id not in {row["requested_by_person_id"], row["approved_by_person_id"]}:
            raise Denied("Only the requester or the approver can close this access.")
        if row["status"] in {"requested", "approved"}:
            conn.execute(b.update().where(b.c.id == request_id).values(status="revoked", revoked_at=now()))
            AuditRepository(conn).record(ctx, "break_glass.revoke", target_type="break_glass", target_id=request_id)


def list_break_glass(engine: Engine, ctx: TenantContext, status: str | None = None) -> list[dict[str, Any]]:
    authorize(engine, ctx, "conversation.break_glass.request", Resource("break_glass"))
    with unit_of_work(engine) as conn:
        _expire(conn, ctx)
        b, m = T.break_glass, T.membership
        stmt = b.select().where(b.c.tenant_id == ctx.tenant_id).order_by(b.c.created_at.desc())
        if status:
            stmt = stmt.where(b.c.status == status)
        rows = [dict(r) for r in conn.execute(stmt).mappings()]
        approvers = set(conn.execute(sa.select(m.c.person_id).where(
            m.c.tenant_id == ctx.tenant_id, m.c.status == "active", m.c.role_key.in_(("owner", "admin")))).scalars())
    for row in rows:
        row["cannot_be_approved"] = (
            "single_admin" if row["status"] == "requested" and not (approvers - {row["requested_by_person_id"]})
            else None)
    return rows


def _approved(conn: Connection, ctx: TenantContext, request_id: str) -> dict[str, Any]:
    _expire(conn, ctx)
    b = T.break_glass
    row = conn.execute(b.select().where(b.c.tenant_id == ctx.tenant_id, b.c.id == request_id)).mappings().first()
    if row is None or row["requested_by_person_id"] != ctx.principal.person_id:
        raise NotFound()  # only the requester reads (E8)
    if row["status"] != "approved":
        raise Denied("This access is not active.", code="break_glass.state")
    return dict(row)


def _scope(conn: Connection, ctx: TenantContext, row: dict[str, Any]):
    s = T.inst_session
    person = _person_of(conn, ctx, row["learner_membership_id"])
    return s.select().where(s.c.tenant_id == ctx.tenant_id, s.c.person_id == person, s.c.run_id == row["run_id"],
                            s.c.created_at <= row["approved_at"])


def break_glass_sessions(engine: Engine, ctx: TenantContext, request_id: str) -> list[dict[str, Any]]:
    authorize(engine, ctx, "conversation.break_glass.request", Resource("break_glass", request_id))
    with unit_of_work(engine) as conn:
        row = _approved(conn, ctx, request_id)
        sessions = [{"session_id": r["id"], "title": r["title"], "created_at": r["created_at"]}
                    for r in conn.execute(_scope(conn, ctx, row)).mappings()]
        AuditRepository(conn).record(ctx, "conversation.list", target_type="break_glass", target_id=request_id,
                                     detail={"basis": "break_glass", "sessions": len(sessions)})
        return sessions


def break_glass_read(engine: Engine, ctx: TenantContext, request_id: str, session_id: str) -> dict[str, Any]:
    authorize(engine, ctx, "conversation.break_glass.request", Resource("break_glass", request_id))
    with unit_of_work(engine) as conn:
        row = _approved(conn, ctx, request_id)
        session = conn.execute(_scope(conn, ctx, row).where(T.inst_session.c.id == session_id)).mappings().first()
        if session is None:
            raise NotFound()
        AuditRepository(conn).record(ctx, "conversation.read", target_type="inst_session", target_id=session_id,
                                     detail={"basis": "break_glass", "break_glass_id": request_id})
        return {"title": session["title"], "expires_at": row["expires_at"],
                "messages": _transcript(conn, ctx, session_id)}


def my_break_glass(conn: Connection, ctx: TenantContext) -> list[dict[str, Any]]:
    """Every request about the caller, in every status (learner view)."""
    _expire(conn, ctx)
    b, m = T.break_glass, T.membership
    mine = sa.select(m.c.id).where(m.c.tenant_id == ctx.tenant_id, m.c.person_id == ctx.principal.person_id)
    rows = conn.execute(sa.select(b.c.id, b.c.status, b.c.reason_code, b.c.hours, b.c.created_at, b.c.approved_at,
                                  b.c.expires_at, b.c.revoked_at)
                        .where(b.c.tenant_id == ctx.tenant_id, b.c.learner_membership_id.in_(mine))
                        .order_by(b.c.created_at.desc())).mappings()
    return [dict(r) for r in rows]


# ------------------------------------------------------------ memory opt-in


def personal_memory_enabled(conn: Connection, ctx: TenantContext, membership_id: str) -> bool:
    mp = T.membership_preference
    return bool(conn.execute(sa.select(mp.c.personal_memory_enabled).where(
        mp.c.tenant_id == ctx.tenant_id, mp.c.membership_id == membership_id)).scalar_one_or_none())


def set_personal_memory(engine: Engine, ctx: TenantContext, membership_id: str, enabled: bool) -> None:
    with unit_of_work(engine) as conn:
        owner = conn.execute(sa.select(T.membership.c.person_id).where(
            T.membership.c.tenant_id == ctx.tenant_id, T.membership.c.id == membership_id)).scalar_one_or_none()
        if owner != ctx.principal.person_id:
            raise NotFound()
        from sqlalchemy.dialects.postgresql import insert

        mp = T.membership_preference
        stmt = insert(mp).values(id=new_id(), tenant_id=ctx.tenant_id, membership_id=membership_id,
                                 personal_memory_enabled=enabled, updated_at=now())
        conn.execute(stmt.on_conflict_do_update(index_elements=["tenant_id", "membership_id"],
                                                set_={"personal_memory_enabled": enabled, "updated_at": now()}))
        AuditRepository(conn).record(ctx, "preference.personal_memory", target_type="membership",
                                     target_id=membership_id, detail={"enabled": enabled})


def visibility_for(conn: Connection, ctx: TenantContext, membership_id: str) -> dict[str, Any]:
    owner = conn.execute(sa.select(T.membership.c.person_id).where(
        T.membership.c.tenant_id == ctx.tenant_id, T.membership.c.id == membership_id)).scalar_one_or_none()
    if owner != ctx.principal.person_id:
        raise NotFound()
    rules = visibility(conn, ctx)
    return {**rules, "personal_memory_enabled": personal_memory_enabled(conn, ctx, membership_id),
            "submissions": policy(conn, ctx).get("submissions") or "disabled"}
