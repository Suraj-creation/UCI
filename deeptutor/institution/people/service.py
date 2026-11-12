"""People provisioning services (sub-draft D §D6).

Routers authorize and call these; these open the unit of work and write audit
in the same transaction as the action (I7). Audit ``detail`` never carries an
email or a name (D12 item 15).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.education import enroll, find_enrollment
from deeptutor.institution.errors import Conflict, InstitutionError, NotFound
from deeptutor.institution.identity.pg import MembershipRepository, PersonRepository
from deeptutor.institution.identity.security import now
from deeptutor.institution.ids import new_id
from deeptutor.institution.invites import InviteRepository, ensure_membership, issue_invite

from . import roster as R

PREVIEW_TTL = timedelta(hours=24)
OPEN_PREVIEW_CAP = 5
PII_GRACE_UNCOMMITTED = timedelta(hours=24)
PII_GRACE_COMMITTED = timedelta(days=30)
REASON_CODES = frozenset({"left_programme", "transferred_out", "duplicate_account", "administrative", "other"})


class RosterState(InstitutionError):
    status, code = 409, "roster.state"


class RosterStale(InstitutionError):
    status, code = 409, "roster.stale"


class RosterExpired(InstitutionError):
    status, code = 409, "roster.expired"


class ReadinessMissing(InstitutionError):
    status, code = 409, "readiness.missing"


class MembershipProtected(InstitutionError):
    status, code = 409, "membership.protected"


def _policy(conn: Connection, ctx: TenantContext) -> dict[str, Any]:
    settings = conn.execute(sa.select(T.organization.c.settings).where(
        T.organization.c.id == ctx.tenant_id)).scalar_one() or {}
    return dict(settings.get("policy") or {})


def _lock_tenant(conn: Connection, ctx: TenantContext) -> None:
    conn.execute(sa.text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"roster:{ctx.tenant_id}"})


def _audit(conn: Connection, ctx: TenantContext, action: str, target_type: str, target_id: str, **detail: Any) -> None:
    AuditRepository(conn).record(ctx, action, target_type=target_type, target_id=target_id, detail=detail or None)


def run_by_key(conn: Connection, ctx: TenantContext, run_key: str) -> dict[str, Any]:
    row = conn.execute(T.run.select().where(T.run.c.tenant_id == ctx.tenant_id, T.run.c.key == run_key)).mappings().first()
    if row is None:
        raise NotFound()
    return dict(row)


def _counts(classified: list[R.Classified]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for c in classified:
        counts[c.outcome] = counts.get(c.outcome, 0) + 1
    return counts


def _row_view(c: R.Classified) -> dict[str, Any]:
    """What the preview shows: the file's own values and the outcome; never
    stored Person data (D6 step 7)."""
    return {
        "line_no": c.row.line_no, "email": c.row.email, "name": c.row.display_name,
        "role": c.row.inputs.get("role"), "run": c.row.inputs.get("run"), "outcome": c.outcome,
        "reasons": c.reasons, "warnings": c.warnings,
    }


def _membership_id(conn: Connection, ctx: TenantContext, membership_id: str | None) -> dict[str, Any]:
    if not membership_id:
        raise NotFound()
    membership = MembershipRepository(conn).get(ctx, membership_id)
    if membership is None:
        raise NotFound()
    return membership


# ------------------------------------------------------------------ preview


def preview(engine: Engine, ctx: TenantContext, *, actor_membership_id: str, data: bytes,
            default_run_key: str | None) -> dict[str, Any]:
    with unit_of_work(engine) as conn:
        _expire_previews(conn, ctx)
        open_count = conn.execute(sa.select(sa.func.count()).select_from(T.roster_import).where(
            T.roster_import.c.tenant_id == ctx.tenant_id, T.roster_import.c.status == "previewed")).scalar_one()
        if open_count >= OPEN_PREVIEW_CAP:
            raise R.RosterTooLarge("Too many open previews. Commit or wait for older ones to expire.")
        policy = _policy(conn, ctx)
        default_run = run_by_key(conn, ctx, default_run_key) if default_run_key else None
        rows, ignored = R.parse(data, columns=(policy.get("roster") or {}).get("columns") or {},
                                default_run=default_run_key)
        classified = R.classify(conn, ctx, rows, policy=policy)
        import_id = new_id()
        conn.execute(T.roster_import.insert().values(
            id=import_id, tenant_id=ctx.tenant_id, status="previewed",
            default_run_id=default_run["id"] if default_run else None,
            file_sha256=__import__("hashlib").sha256(data).hexdigest(), row_count=len(rows),
            counts=_counts(classified), preview_hash=R.preview_hash(classified, policy),
            mapping=(policy.get("roster") or {}).get("columns") or {},
            policy_release_id=_latest_release(conn, ctx), created_by_membership_id=actor_membership_id,
            expires_at=now() + PREVIEW_TTL,
        ))
        for c in classified:
            conn.execute(T.roster_import_row.insert().values(
                id=new_id(), tenant_id=ctx.tenant_id, import_id=import_id, line_no=c.row.line_no,
                email=c.row.email or None, display_name=c.row.display_name or None,
                role_key=c.row.inputs.get("role") or None, run_id=c.run["id"] if c.run else None,
                external_user_id=c.row.inputs.get("external_user_id") or None,
                group_id=c.group["id"] if c.group else None, inputs=c.row.inputs, outcome=c.outcome,
                membership_action=c.membership_action, run_action=c.run_action,
                reasons=c.reasons, warnings=c.warnings,
            ))
        _audit(conn, ctx, "roster.preview", "roster_import", import_id, counts=_counts(classified))
    return {"import_id": import_id, "status": "previewed", "counts": _counts(classified),
            "rows": [_row_view(c) for c in classified], "ignored_columns": ignored,
            "expires_at": (now() + PREVIEW_TTL).isoformat()}


def _latest_release(conn: Connection, ctx: TenantContext) -> str | None:
    r = T.release
    return conn.execute(sa.select(r.c.id).where(
        r.c.tenant_id == ctx.tenant_id, r.c.status.in_(("applied", "complete", "degraded")))
        .order_by(r.c.applied_at.desc().nullslast()).limit(1)).scalar_one_or_none()


def _expire_previews(conn: Connection, ctx: TenantContext) -> None:
    ri = T.roster_import
    conn.execute(ri.update().where(ri.c.tenant_id == ctx.tenant_id, ri.c.status == "previewed",
                                   ri.c.expires_at <= now()).values(status="expired"))


def _stored_rows(conn: Connection, ctx: TenantContext, import_id: str) -> list[dict[str, Any]]:
    rr = T.roster_import_row
    return [dict(r) for r in conn.execute(rr.select().where(
        rr.c.tenant_id == ctx.tenant_id, rr.c.import_id == import_id).order_by(rr.c.line_no)).mappings()]


def _reclassify(conn: Connection, ctx: TenantContext, stored: list[dict[str, Any]], policy: dict) -> list[R.Classified]:
    parsed = [R.ParsedRow(row["line_no"], dict(row["inputs"]),
                          [r for r in row["reasons"] if r in R.STATIC_REASONS]) for row in stored]
    return R.classify(conn, ctx, parsed, policy=policy)


def run_ids_in_import(conn: Connection, ctx: TenantContext, import_id: str) -> tuple[set[str], bool]:
    """Runs named by an import, and whether it holds instructor rows (for authorization)."""
    rr = T.roster_import_row
    rows = conn.execute(sa.select(rr.c.run_id, rr.c.role_key).where(
        rr.c.tenant_id == ctx.tenant_id, rr.c.import_id == import_id)).all()
    return {r.run_id for r in rows if r.run_id}, any(r.role_key == "instructor" for r in rows)


# ------------------------------------------------------------------- commit


def commit(engine: Engine, ctx: TenantContext, import_id: str, *, rollback_hours: int | None = None) -> dict[str, Any]:
    """Commit a preview. A retried commit returns the stored result (D6 step 2)."""
    try:
        with unit_of_work(engine) as conn:
            _lock_tenant(conn, ctx)
            ri = T.roster_import
            record = conn.execute(ri.select().where(ri.c.tenant_id == ctx.tenant_id, ri.c.id == import_id)
                                  .with_for_update()).mappings().first()
            if record is None:
                raise NotFound()
            if record["status"] == "committed":
                return _result(conn, ctx, dict(record))
            if record["status"] != "previewed":
                raise RosterState(f"This import is {record['status']}.")
            if record["expires_at"] <= now():
                conn.execute(ri.update().where(ri.c.id == import_id).values(status="expired"))
                result = {"__expired__": True}
            else:
                result = _commit_previewed(conn, ctx, import_id, dict(record), rollback_hours)
    except RosterStale:
        raise
    except (InstitutionError, sa.exc.IntegrityError) as exc:
        if isinstance(exc, (NotFound, RosterState, ReadinessMissing)):
            raise
        _mark_failed(engine, ctx, import_id, "roster.stale")
        raise RosterStale("Something changed while committing. Upload the file again.") from exc
    if result.get("__expired__"):
        raise RosterExpired("This preview expired. Upload the file again.")
    return result


def _commit_previewed(conn: Connection, ctx: TenantContext, import_id: str, record: dict[str, Any],
              rollback_hours: int | None) -> dict[str, Any]:
    ri = T.roster_import
    facts = conn.execute(T.readiness_fact.select().where(
        T.readiness_fact.c.tenant_id == ctx.tenant_id, T.readiness_fact.c.fact_key == "roster_source")).first()
    if facts is None:
        raise ReadinessMissing("State where rosters come from (readiness fact roster_source) first.")
    policy = _policy(conn, ctx)
    stored = _stored_rows(conn, ctx, import_id)
    classified = _reclassify(conn, ctx, stored, policy)
    if R.preview_hash(classified, policy) != record["preview_hash"]:
        raise RosterStale("Something changed since your preview. Upload the file again.")
    outbound: list[str] = []
    for row, c in zip(stored, classified, strict=True):
        if c.outcome == "reject":
            continue
        outbound.extend(_commit_row(conn, ctx, import_id, row, c))
    hours = rollback_hours or int((policy.get("roster") or {}).get("rollback_hours") or 72)
    conn.execute(ri.update().where(ri.c.id == import_id).values(
        status="committed", committed_at=now(), rollback_until=now() + timedelta(hours=hours)))
    _audit(conn, ctx, "roster.commit", "roster_import", import_id, counts=record["counts"])
    result = _result(conn, ctx, {**record, "status": "committed"})
    result["outbound_ids"] = outbound
    return result


def _mark_failed(engine: Engine, ctx: TenantContext, import_id: str, code: str) -> None:
    with unit_of_work(engine) as conn:
        ri = T.roster_import
        conn.execute(ri.update().where(ri.c.tenant_id == ctx.tenant_id, ri.c.id == import_id,
                                       ri.c.status == "previewed").values(status="failed", error_code=code))


def _result(conn: Connection, ctx: TenantContext, record: dict[str, Any]) -> dict[str, Any]:
    return {"import_id": record["id"], "status": record["status"], "counts": record["counts"],
            "rollback_until": record["rollback_until"].isoformat() if record.get("rollback_until") else None}


def _commit_row(conn: Connection, ctx: TenantContext, import_id: str, row: dict[str, Any], c: R.Classified) -> list[str]:
    inputs = c.row.inputs
    undo: dict[str, Any] = {}
    outbound: list[str] = []
    people, memberships = PersonRepository(conn), MembershipRepository(conn)
    role = inputs["role"]
    if c.membership_action == "invite":
        person_before = people.get_by_email(inputs["email"])
        existing = memberships.find(ctx, person_before["id"], role) if person_before else None
        person_id, membership_id = ensure_membership(
            conn, ctx, email=inputs["email"], role_key=role,
            display_name=c.row.display_name if person_before is None else "")
        undo["membership_created"] = existing is None
        undo["person_created"] = person_before is None
        invite_id, outbound_id = issue_invite(conn, ctx, membership_id)
        undo["invite_id"] = invite_id
        outbound.append(outbound_id)
    else:
        person = people.get_by_email(inputs["email"])
        membership = memberships.find(ctx, person["id"], role) if person else None
        if membership is None:
            raise Conflict("membership changed", code="roster.stale")
        person_id, membership_id = person["id"], membership["id"]
        if c.membership_action == "reinvite":
            invite_id, outbound_id = issue_invite(conn, ctx, membership_id)
            undo["invite_id"] = invite_id
            outbound.append(outbound_id)
    membership = memberships.get(ctx, membership_id, for_update=True)
    ext = inputs.get("external_user_id")
    if ext and membership["external_ids"].get(c.sor_key) != ext:
        undo["external_ids_prev"] = membership["external_ids"]
        conn.execute(T.membership.update().where(
            T.membership.c.tenant_id == ctx.tenant_id, T.membership.c.id == membership_id)
            .values(external_ids={**membership["external_ids"], c.sor_key: ext}))
    status = "active" if membership["status"] == "active" else "pending"
    values: dict[str, Any] = {"person_id": person_id, "membership_id": membership_id,
                              "invite_id": undo.get("invite_id")}
    if c.run_action in {"enroll", "re_enroll"}:
        before = find_enrollment(conn, ctx, c.run["id"], membership_id)
        if before is not None:
            undo["enrollment_prev"] = {k: (before[k].isoformat() if before[k] is not None and hasattr(before[k], "isoformat") else before[k])
                                       for k in ("status", "started_at", "ended_at")}
        values["enrollment_id"] = enroll(conn, ctx, c.run["id"], membership_id, status=status,
                                         created_by_import_id=None if before else import_id)
        undo["enrollment_created"] = before is None
    elif c.run_action == "assign":
        values["assignment_id"] = create_assignment(conn, ctx, membership_id, c.run["id"], import_id=import_id)
    if c.group is not None:
        values["group_member_id"], undo["group_member"] = _add_group_member(conn, ctx, c.group["id"], membership_id)
    conn.execute(T.roster_import_row.update().where(
        T.roster_import_row.c.tenant_id == ctx.tenant_id, T.roster_import_row.c.id == row["id"])
        .values(**values, undo=undo))
    return outbound


def create_assignment(conn: Connection, ctx: TenantContext, membership_id: str, run_id: str, *,
                      import_id: str | None = None) -> str:
    """Idempotent ``instructs`` assignment (D5 partial unique index)."""
    a = T.assignment
    existing = conn.execute(sa.select(a.c.id).where(
        a.c.tenant_id == ctx.tenant_id, a.c.membership_id == membership_id, a.c.relation == "instructs",
        a.c.target_type == "run", a.c.target_id == run_id, a.c.valid_to.is_(None))).scalar_one_or_none()
    if existing:
        return existing
    assignment_id = new_id()
    conn.execute(a.insert().values(id=assignment_id, tenant_id=ctx.tenant_id, membership_id=membership_id,
                                   relation="instructs", target_type="run", target_id=run_id,
                                   valid_from=now(), created_by_import_id=import_id))
    _audit(conn, ctx, "assignment.create", "assignment", assignment_id, membership_id=membership_id)
    return assignment_id


def _add_group_member(conn: Connection, ctx: TenantContext, group_id: str, membership_id: str) -> tuple[str, dict]:
    g = T.person_group_member
    row = conn.execute(g.select().where(g.c.tenant_id == ctx.tenant_id, g.c.group_id == group_id,
                                        g.c.membership_id == membership_id)).mappings().first()
    if row is None:
        member_id = new_id()
        conn.execute(g.insert().values(id=member_id, tenant_id=ctx.tenant_id, group_id=group_id,
                                       membership_id=membership_id))
        return member_id, {"created": True}
    if row["removed_at"] is not None:
        conn.execute(g.update().where(g.c.id == row["id"]).values(removed_at=None, added_at=now()))
    return row["id"], {"created": False, "prev_removed_at": row["removed_at"].isoformat() if row["removed_at"] else None}


# ----------------------------------------------------------------- rollback


def rollback(engine: Engine, ctx: TenantContext, import_id: str, *, apply: bool = True) -> dict[str, Any]:
    """Undo what the commit created, row by row, for rows nobody has acted on.
    ``apply=False`` is the dry-run plan (D6, F8)."""
    with unit_of_work(engine) as conn:
        _lock_tenant(conn, ctx)
        ri = T.roster_import
        record = conn.execute(ri.select().where(ri.c.tenant_id == ctx.tenant_id, ri.c.id == import_id)
                              .with_for_update()).mappings().first()
        if record is None:
            raise NotFound()
        if record["status"] != "committed":
            raise RosterState(f"This import is {record['status']}.")
        if record["rollback_until"] is None or record["rollback_until"] <= now():
            raise RosterExpired("The rollback window has passed.")
        results = []
        for row in _stored_rows(conn, ctx, import_id):
            if row["outcome"] == "reject" or not row["membership_id"]:
                continue
            outcome = _rollback_row(conn, ctx, import_id, row, apply=apply)
            results.append({"line_no": row["line_no"], "email": row["email"], "result": outcome})
        counts: dict[str, int] = {}
        for r in results:
            counts[r["result"]] = counts.get(r["result"], 0) + 1
        if apply:
            conn.execute(ri.update().where(ri.c.id == import_id).values(status="rolled_back", rolled_back_at=now()))
            _audit(conn, ctx, "roster.rollback", "roster_import", import_id, counts=counts)
        # apply=False: every write above is guarded by ``apply``; the plan only reads.
    return {"import_id": import_id, "applied": apply, "counts": counts, "rows": results}


def _rollback_row(conn: Connection, ctx: TenantContext, import_id: str, row: dict[str, Any], *, apply: bool) -> str:
    undo = row["undo"] or {}
    kept: list[str] = []
    invite_id = undo.get("invite_id")
    claimed = False
    if invite_id:  # lock order: invite, then Membership (same as the claim)
        invite = InviteRepository(conn).get(ctx, invite_id, for_update=True)
        claimed = bool(invite and invite["claimed_at"])
    membership = MembershipRepository(conn).get(ctx, row["membership_id"], for_update=True)
    if claimed:
        kept.append("kept_claimed")
    elif invite_id and apply:
        InviteRepository(conn).mark(ctx, invite_id, revoked_at=now())
    # enrollment
    if row["enrollment_id"]:
        if _context_opened(conn, ctx, row["membership_id"], row["run_id"]):
            kept.append("kept_used")
        elif apply:
            e = T.enrollment
            if undo.get("enrollment_created"):
                conn.execute(e.update().where(e.c.tenant_id == ctx.tenant_id, e.c.id == row["enrollment_id"])
                             .values(status="ended", ended_at=now()))
            elif undo.get("enrollment_prev"):
                prev = undo["enrollment_prev"]
                conn.execute(e.update().where(e.c.tenant_id == ctx.tenant_id, e.c.id == row["enrollment_id"])
                             .values(status=prev["status"], started_at=prev["started_at"], ended_at=prev["ended_at"]))
    if row["assignment_id"] and apply:
        a = T.assignment
        conn.execute(a.update().where(a.c.tenant_id == ctx.tenant_id, a.c.id == row["assignment_id"],
                                      a.c.created_by_import_id == import_id, a.c.valid_to.is_(None))
                     .values(valid_to=now()))
    if row["group_member_id"] and apply:
        g, info = T.person_group_member, undo.get("group_member") or {}
        value = now() if info.get("created") else info.get("prev_removed_at")
        conn.execute(g.update().where(g.c.tenant_id == ctx.tenant_id, g.c.id == row["group_member_id"])
                     .values(removed_at=value))
    if "external_ids_prev" in undo and apply and not claimed:
        conn.execute(T.membership.update().where(T.membership.c.tenant_id == ctx.tenant_id,
                                                 T.membership.c.id == row["membership_id"])
                     .values(external_ids=undo["external_ids_prev"]))
    if undo.get("membership_created") and not claimed and membership is not None \
            and membership["status"] in {"invited", "pending"}:
        if _membership_has_other_dependents(conn, ctx, row["membership_id"], import_id, invite_id):
            kept.append("kept_dependent")
        elif apply:
            MembershipRepository(conn).set_status(ctx, row["membership_id"], "ended")
    result = kept[0] if kept else "undone"
    if apply:
        conn.execute(T.roster_import_row.update().where(T.roster_import_row.c.id == row["id"])
                     .values(rollback_result=result))
    return result


def _context_opened(conn: Connection, ctx: TenantContext, membership_id: str, run_id: str | None) -> bool:
    if not run_id:
        return False
    c = T.context_ref
    return conn.execute(sa.select(c.c.id).where(
        c.c.tenant_id == ctx.tenant_id, c.c.membership_id == membership_id, c.c.run_id == run_id)).first() is not None


def _membership_has_other_dependents(conn: Connection, ctx: TenantContext, membership_id: str,
                                     import_id: str, invite_id: str | None) -> bool:
    e, a, i = T.enrollment, T.assignment, T.invite
    other_enrollment = conn.execute(sa.select(e.c.id).where(
        e.c.tenant_id == ctx.tenant_id, e.c.membership_id == membership_id,
        e.c.status.in_(("pending", "active")),
        sa.or_(e.c.created_by_import_id.is_(None), e.c.created_by_import_id != import_id))).first()
    other_assignment = conn.execute(sa.select(a.c.id).where(
        a.c.tenant_id == ctx.tenant_id, a.c.membership_id == membership_id, a.c.valid_to.is_(None),
        sa.or_(a.c.created_by_import_id.is_(None), a.c.created_by_import_id != import_id))).first()
    other_invite = conn.execute(sa.select(i.c.id).where(
        i.c.tenant_id == ctx.tenant_id, i.c.membership_id == membership_id, i.c.claimed_at.is_(None),
        i.c.revoked_at.is_(None), i.c.id != (invite_id or ""))).first()
    return bool(other_enrollment or other_assignment or other_invite)


# ------------------------------------------------------- per-person actions


def _learner(conn: Connection, ctx: TenantContext, membership_id: str) -> dict[str, Any]:
    membership = _membership_id(conn, ctx, membership_id)
    if membership["role_key"] != "learner":
        raise Conflict("Only learner memberships can be enrolled.", code="people.role")
    if membership["status"] in {"ended", "suspended"}:
        raise Conflict("This membership is not active.", code="people.state")
    return membership


def enroll_member(engine: Engine, ctx: TenantContext, run_key: str, membership_id: str) -> str:
    with unit_of_work(engine) as conn:
        run = run_by_key(conn, ctx, run_key)
        if run["status"] in {"closed", "archived"}:
            raise Conflict("This cohort is closed.", code="people.run_closed")
        membership = _learner(conn, ctx, membership_id)
        status = "active" if membership["status"] == "active" else "pending"
        enrollment_id = enroll(conn, ctx, run["id"], membership_id, status=status)
        _audit(conn, ctx, "enrollment.create", "enrollment", enrollment_id, run_id=run["id"])
        return enrollment_id


def _enrollment(conn: Connection, ctx: TenantContext, enrollment_id: str) -> dict[str, Any]:
    e = T.enrollment
    row = conn.execute(e.select().where(e.c.tenant_id == ctx.tenant_id, e.c.id == enrollment_id)
                       .with_for_update()).mappings().first()
    if row is None:
        raise NotFound()
    return dict(row)


def withdraw(engine: Engine, ctx: TenantContext, enrollment_id: str, reason_code: str) -> None:
    _check_reason(reason_code)
    with unit_of_work(engine) as conn:
        row = _enrollment(conn, ctx, enrollment_id)
        if row["status"] not in {"pending", "active"}:
            raise Conflict("This enrollment is not active.", code="people.state")
        conn.execute(T.enrollment.update().where(T.enrollment.c.id == enrollment_id)
                     .values(status="withdrawn", ended_at=now()))
        _audit(conn, ctx, "enrollment.withdraw", "enrollment", enrollment_id, reason_code=reason_code)


def transfer(engine: Engine, ctx: TenantContext, enrollment_id: str, to_run_key: str) -> str:
    with unit_of_work(engine) as conn:
        row = _enrollment(conn, ctx, enrollment_id)
        if row["status"] not in {"pending", "active"}:
            raise Conflict("This enrollment is not active.", code="people.state")
        target = run_by_key(conn, ctx, to_run_key)
        if target["status"] in {"closed", "archived"} or target["id"] == row["run_id"]:
            raise Conflict("Choose an open cohort other than the current one.", code="people.run_closed")
        conn.execute(T.enrollment.update().where(T.enrollment.c.id == enrollment_id)
                     .values(status="transferred", ended_at=now()))
        new_id_ = enroll(conn, ctx, target["id"], row["membership_id"], status=row["status"])
        _audit(conn, ctx, "enrollment.transfer", "enrollment", enrollment_id, to_enrollment_id=new_id_)
        return new_id_


def assign_instructor(engine: Engine, ctx: TenantContext, run_key: str, membership_id: str) -> str:
    with unit_of_work(engine) as conn:
        run = run_by_key(conn, ctx, run_key)
        membership = _membership_id(conn, ctx, membership_id)
        if membership["role_key"] != "instructor" or membership["status"] in {"ended", "suspended"}:
            raise Conflict("Only an instructor membership can be assigned.", code="people.role")
        return create_assignment(conn, ctx, membership_id, run["id"])


def end_assignment(engine: Engine, ctx: TenantContext, assignment_id: str) -> None:
    with unit_of_work(engine) as conn:
        a = T.assignment
        found = conn.execute(a.update().where(a.c.tenant_id == ctx.tenant_id, a.c.id == assignment_id,
                                              a.c.valid_to.is_(None)).values(valid_to=now())).rowcount
        if not found:
            raise NotFound()
        _audit(conn, ctx, "assignment.end", "assignment", assignment_id)


def group_member(engine: Engine, ctx: TenantContext, group_key: str, membership_id: str, *, add: bool) -> None:
    with unit_of_work(engine) as conn:
        g = T.person_group
        group = conn.execute(g.select().where(g.c.tenant_id == ctx.tenant_id, g.c.key == group_key)).mappings().first()
        if group is None:
            raise NotFound()
        _learner(conn, ctx, membership_id)
        if add:
            member_id, _ = _add_group_member(conn, ctx, group["id"], membership_id)
            _audit(conn, ctx, "group.member_add", "person_group", group["id"], membership_id=membership_id)
            return
        m = T.person_group_member
        conn.execute(m.update().where(m.c.tenant_id == ctx.tenant_id, m.c.group_id == group["id"],
                                      m.c.membership_id == membership_id, m.c.removed_at.is_(None))
                     .values(removed_at=now()))
        _audit(conn, ctx, "group.member_remove", "person_group", group["id"], membership_id=membership_id)


def resend_invite(engine: Engine, ctx: TenantContext, invite_id: str) -> str:
    with unit_of_work(engine) as conn:
        invite = InviteRepository(conn).get(ctx, invite_id)
        if invite is None:
            raise NotFound()
        membership = _membership_id(conn, ctx, invite["membership_id"])
        if membership["status"] not in {"invited", "pending"}:
            raise Conflict("This invitation was already accepted or withdrawn.", code="people.state")
        _, outbound_id = issue_invite(conn, ctx, membership["id"])
        return outbound_id


def _check_reason(reason_code: str) -> None:
    if reason_code not in REASON_CODES:
        raise InstitutionError("Unknown reason code.", code="config.invalid", status=422)


def end_membership(engine: Engine, ctx: TenantContext, membership_id: str, reason_code: str, *,
                   actor_person_id: str, revoke_sessions) -> dict[str, Any]:
    """D6 "Ending a membership": owner protection, history kept, departure row."""
    _check_reason(reason_code)
    with unit_of_work(engine) as conn:
        memberships = MembershipRepository(conn)
        membership = memberships.get(ctx, membership_id, for_update=True)
        if membership is None:
            raise NotFound()
        if membership["status"] == "ended":
            raise Conflict("This membership has already ended.", code="people.state")
        if membership["person_id"] == actor_person_id:
            raise MembershipProtected("You cannot end your own membership.")
        if membership["role_key"] == "owner":
            m = T.membership
            actor_is_owner = conn.execute(sa.select(m.c.id).where(
                m.c.tenant_id == ctx.tenant_id, m.c.person_id == actor_person_id, m.c.role_key == "owner",
                m.c.status == "active")).first() is not None
            if not actor_is_owner:
                raise MembershipProtected("Only an owner can end an owner membership.")
            owners = conn.execute(sa.select(sa.func.count()).select_from(m).where(
                m.c.tenant_id == ctx.tenant_id, m.c.role_key == "owner", m.c.status == "active")).scalar_one()
            if membership["status"] == "active" and owners <= 1:
                raise MembershipProtected("The last owner cannot be ended.")
        memberships.set_status(ctx, membership_id, "ended")
        e, a = T.enrollment, T.assignment
        conn.execute(e.update().where(e.c.tenant_id == ctx.tenant_id, e.c.membership_id == membership_id,
                                      e.c.status.in_(("pending", "active"))).values(status="ended", ended_at=now()))
        conn.execute(a.update().where(a.c.tenant_id == ctx.tenant_id, a.c.membership_id == membership_id,
                                      a.c.valid_to.is_(None)).values(valid_to=now()))
        InviteRepository(conn).revoke_open_for_membership(ctx, membership_id)
        m = T.membership
        others = conn.execute(sa.select(m.c.id).where(
            m.c.tenant_id == ctx.tenant_id, m.c.person_id == membership["person_id"], m.c.status == "active",
            m.c.id != membership_id)).first()
        if others is None:
            revoke_sessions(conn, ctx, membership["person_id"], "membership_ended")
        departure_id = None
        if membership["role_key"] == "learner":
            departure_id = new_id()
            conn.execute(T.departure.insert().values(id=departure_id, tenant_id=ctx.tenant_id,
                                                     membership_id=membership_id, status="pending",
                                                     updated_at=now()))
        _audit(conn, ctx, "membership.end", "membership", membership_id, reason_code=reason_code,
               role_key=membership["role_key"])
    return {"membership_id": membership_id, "departure_id": departure_id}


# ---------------------------------------------------------------- read models


def list_people(conn: Connection, ctx: TenantContext, *, run_key: str | None = None, role: str | None = None,
                status: str | None = None, q: str | None = None, limit: int = 200, offset: int = 0) -> list[dict]:
    m, p = T.membership, T.person
    stmt = (sa.select(m.c.id.label("membership_id"), m.c.role_key, m.c.status, p.c.display_name,
                      p.c.primary_email.label("email"))
            .join(p, p.c.id == m.c.person_id).where(m.c.tenant_id == ctx.tenant_id))
    if role:
        stmt = stmt.where(m.c.role_key == role)
    if status:
        stmt = stmt.where(m.c.status == status)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(sa.or_(sa.func.lower(p.c.display_name).like(like), p.c.primary_email.like(like)))
    if run_key:
        run = run_by_key(conn, ctx, run_key)
        stmt = stmt.where(m.c.id.in_(_run_member_ids(ctx, run["id"])))
    rows = [dict(r) for r in conn.execute(stmt.order_by(p.c.primary_email).limit(limit).offset(offset)).mappings()]
    _attach_runs(conn, ctx, rows)
    _attach_invites(conn, ctx, rows)
    return rows


def _run_member_ids(ctx: TenantContext, run_id: str):
    e, a = T.enrollment, T.assignment
    return sa.union(
        sa.select(e.c.membership_id).where(e.c.tenant_id == ctx.tenant_id, e.c.run_id == run_id,
                                           e.c.status.in_(("pending", "active"))),
        sa.select(a.c.membership_id).where(a.c.tenant_id == ctx.tenant_id, a.c.target_type == "run",
                                           a.c.target_id == run_id, a.c.valid_to.is_(None)),
    )


def _attach_runs(conn: Connection, ctx: TenantContext, rows: list[dict]) -> None:
    if not rows:
        return
    ids = [r["membership_id"] for r in rows]
    e, a, r = T.enrollment, T.assignment, T.run
    runs: dict[str, list] = {i: [] for i in ids}
    for row in conn.execute(sa.select(e.c.membership_id, e.c.id, e.c.status, r.c.key).join(
            r, sa.and_(r.c.tenant_id == e.c.tenant_id, r.c.id == e.c.run_id))
            .where(e.c.tenant_id == ctx.tenant_id, e.c.membership_id.in_(ids))):
        runs[row.membership_id].append({"run": row.key, "enrollment_id": row.id, "status": row.status})
    for row in conn.execute(sa.select(a.c.membership_id, a.c.id, r.c.key).join(
            r, sa.and_(r.c.tenant_id == a.c.tenant_id, r.c.id == a.c.target_id))
            .where(a.c.tenant_id == ctx.tenant_id, a.c.membership_id.in_(ids), a.c.target_type == "run",
                   a.c.valid_to.is_(None))):
        runs[row.membership_id].append({"run": row.key, "assignment_id": row.id, "status": "assigned"})
    for item in rows:
        item["runs"] = runs[item["membership_id"]]


def _attach_invites(conn: Connection, ctx: TenantContext, rows: list[dict]) -> None:
    for item in rows:
        if item["status"] in {"invited", "pending"}:
            invite = R.usable_invite(conn, ctx, item["membership_id"])
            item["invite"] = invite and {
                "invite_id": invite["id"], "expires_at": invite["expires_at"].isoformat(),
                "delivery": "undeliverable" if invite["delivery"] in {"bounced", "complained", "suppressed", "failed"}
                else invite["delivery"], "usable": invite["usable"]}


def run_people(conn: Connection, ctx: TenantContext, run_id: str, *, include_email: bool) -> list[dict]:
    m, p = T.membership, T.person
    rows = [dict(r) for r in conn.execute(
        sa.select(m.c.id.label("membership_id"), m.c.role_key, m.c.status, p.c.display_name,
                  p.c.primary_email.label("email"))
        .join(p, p.c.id == m.c.person_id)
        .where(m.c.tenant_id == ctx.tenant_id, m.c.id.in_(_run_member_ids(ctx, run_id)))
        .order_by(m.c.role_key, p.c.display_name)).mappings()]
    if not include_email:  # instructors see names only (D6)
        for row in rows:
            row.pop("email")
    return rows


def list_imports(conn: Connection, ctx: TenantContext) -> list[dict]:
    ri = T.roster_import
    return [dict(r) for r in conn.execute(
        sa.select(ri.c.id, ri.c.status, ri.c.row_count, ri.c.counts, ri.c.created_at, ri.c.committed_at,
                  ri.c.rollback_until, ri.c.expires_at)
        .where(ri.c.tenant_id == ctx.tenant_id).order_by(ri.c.created_at.desc()).limit(50)).mappings()]


def get_import(conn: Connection, ctx: TenantContext, import_id: str) -> dict:
    ri, rr = T.roster_import, T.roster_import_row
    record = conn.execute(ri.select().where(ri.c.tenant_id == ctx.tenant_id, ri.c.id == import_id)).mappings().first()
    if record is None:
        raise NotFound()
    rows = conn.execute(sa.select(rr.c.line_no, rr.c.email, rr.c.display_name, rr.c.role_key, rr.c.outcome,
                                  rr.c.reasons, rr.c.warnings, rr.c.rollback_result)
                        .where(rr.c.tenant_id == ctx.tenant_id, rr.c.import_id == import_id)
                        .order_by(rr.c.line_no)).mappings()
    view = {k: record[k] for k in ("id", "status", "row_count", "counts", "created_at", "committed_at",
                                    "rollback_until", "expires_at", "error_code")}
    view["rows"] = [dict(r) for r in rows]
    return view


# ---------------------------------------------------------------- retention


def purge_roster_pii(engine: Engine, ctx: TenantContext) -> int:
    """Null row PII per the D5 retention rules; counts and ids stay."""
    ri, rr = T.roster_import, T.roster_import_row
    stamp = now()
    with unit_of_work(engine) as conn:
        _expire_previews(conn, ctx)
        due = sa.select(ri.c.id).where(
            ri.c.tenant_id == ctx.tenant_id, ri.c.pii_purged_at.is_(None),
            sa.or_(
                sa.and_(ri.c.status.in_(("previewed", "expired", "failed")),
                        ri.c.expires_at <= stamp - PII_GRACE_UNCOMMITTED),
                sa.and_(ri.c.status.in_(("committed", "rolled_back")),
                        ri.c.rollback_until <= stamp - PII_GRACE_COMMITTED),
            ))
        ids = list(conn.execute(due).scalars())
        if ids:
            conn.execute(rr.update().where(rr.c.tenant_id == ctx.tenant_id, rr.c.import_id.in_(ids))
                         .values(email=None, display_name=None, external_user_id=None, inputs={}))
            conn.execute(ri.update().where(ri.c.id.in_(ids)).values(pii_purged_at=stamp))
        return len(ids)
