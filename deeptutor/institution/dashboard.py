"""Institution dashboard read models (sub-draft F §F7, §F10).

The service shapes every response by the caller's memberships; the UI never
works out access. Counts only on the overview: names appear one click down,
behind their own authorized routes. No transcript text anywhere (G3).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Connection

from .authz.permissions import ROLE_PERMISSIONS
from .context import TenantContext
from .db import tables as T
from .errors import NotFound
from .identity.security import now

STAFF = {"owner", "admin", "advisor"}


def contexts_for(conn: Connection, ctx: TenantContext, person_id: str) -> list[dict[str, Any]]:
    """Switcher entries (F4): one per learner enrollment or instructor assignment,
    one membership-level entry for staff; inactive memberships with their reason."""
    m, r, e, a = T.membership, T.run, T.enrollment, T.assignment
    org = conn.execute(sa.select(T.organization.c.display_name).where(T.organization.c.id == ctx.tenant_id)).scalar_one()
    out: list[dict[str, Any]] = []
    recent = now() - timedelta(days=30)
    for membership in conn.execute(m.select().where(m.c.tenant_id == ctx.tenant_id, m.c.person_id == person_id)
                                   .order_by(m.c.created_at)).mappings():
        status = membership["status"]
        if status == "ended" and (membership["valid_to"] is None or membership["valid_to"] < recent):
            continue
        base = {"membership_id": membership["id"], "role_key": membership["role_key"], "status": status,
                "org_display_name": org}
        if membership["role_key"] in STAFF:
            out.append({**base, "run_key": None, "run_label": None})
            continue
        if membership["role_key"] == "learner":
            runs = conn.execute(sa.select(r.c.key, r.c.display_label, e.c.status.label("enrollment_status"))
                                .join(e, sa.and_(e.c.tenant_id == r.c.tenant_id, e.c.run_id == r.c.id))
                                .where(e.c.tenant_id == ctx.tenant_id, e.c.membership_id == membership["id"],
                                       e.c.status.in_(("pending", "active")))
                                .order_by(r.c.key)).mappings().all()
        else:
            runs = conn.execute(sa.select(r.c.key, r.c.display_label)
                                .join(a, sa.and_(a.c.tenant_id == r.c.tenant_id, a.c.target_id == r.c.id))
                                .where(a.c.tenant_id == ctx.tenant_id, a.c.membership_id == membership["id"],
                                       a.c.target_type == "run", a.c.valid_to.is_(None))
                                .order_by(r.c.key)).mappings().all()
        if not runs:
            out.append({**base, "run_key": None, "run_label": None})
        for run in runs:
            entry_status = status
            if run.get("enrollment_status") == "pending" and status == "active":
                entry_status = "pending"
            out.append({**base, "status": entry_status, "run_key": run["key"], "run_label": run["display_label"]})
    return out


def permissions_for(memberships: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Effective permissions per active membership, for UI shaping only (F10)."""
    return {m["id"]: sorted(ROLE_PERMISSIONS.get(m["role_key"], ())) for m in memberships if m["status"] == "active"}


def _active_roles(conn: Connection, ctx: TenantContext, person_id: str) -> dict[str, str]:
    m = T.membership
    return {row.id: row.role_key for row in conn.execute(sa.select(m.c.id, m.c.role_key).where(
        m.c.tenant_id == ctx.tenant_id, m.c.person_id == person_id, m.c.status == "active"))}


def _assigned_run_ids(conn: Connection, ctx: TenantContext, membership_ids: list[str]) -> list[str]:
    a = T.assignment
    return list(conn.execute(sa.select(a.c.target_id).where(
        a.c.tenant_id == ctx.tenant_id, a.c.membership_id.in_(membership_ids or [""]), a.c.target_type == "run",
        a.c.valid_to.is_(None))).scalars())


def run_counts(conn: Connection, ctx: TenantContext, run_id: str) -> dict[str, int]:
    e, i, o = T.enrollment, T.invite, T.outbound_email
    week = now() - timedelta(days=7)
    enrolled = conn.execute(sa.select(e.c.status, sa.func.count()).where(
        e.c.tenant_id == ctx.tenant_id, e.c.run_id == run_id).group_by(e.c.status)).all()
    by_status = dict(enrolled)
    pending_members = sa.select(e.c.membership_id).where(e.c.tenant_id == ctx.tenant_id, e.c.run_id == run_id,
                                                         e.c.status == "pending")
    undeliverable = conn.execute(sa.select(sa.func.count(sa.distinct(i.c.membership_id)))
                                 .join(o, sa.and_(o.c.tenant_id == i.c.tenant_id, o.c.related_id == i.c.id))
                                 .where(i.c.tenant_id == ctx.tenant_id, i.c.membership_id.in_(pending_members),
                                        i.c.claimed_at.is_(None), i.c.revoked_at.is_(None),
                                        o.c.status.in_(("bounced", "complained", "suppressed", "failed")))).scalar_one()
    w, ev = T.work_submission, T.evidence
    return {
        "learners_active": int(by_status.get("active", 0)),
        "learners_invited": int(by_status.get("pending", 0)),
        "undeliverable": int(undeliverable),
        "instructors": int(conn.execute(sa.select(sa.func.count()).select_from(T.assignment).where(
            T.assignment.c.tenant_id == ctx.tenant_id, T.assignment.c.target_type == "run",
            T.assignment.c.target_id == run_id, T.assignment.c.valid_to.is_(None))).scalar_one()),
        "submissions_week": int(conn.execute(sa.select(sa.func.count()).select_from(w).where(
            w.c.tenant_id == ctx.tenant_id, w.c.run_id == run_id, w.c.created_at >= week)).scalar_one()),
        "feedback_pending": int(conn.execute(sa.select(sa.func.count()).select_from(w).where(
            w.c.tenant_id == ctx.tenant_id, w.c.run_id == run_id, w.c.status == "pending")).scalar_one()),
        "evidence_week": int(conn.execute(sa.select(sa.func.count()).select_from(ev).where(
            ev.c.tenant_id == ctx.tenant_id, ev.c.run_id == run_id, ev.c.created_at >= week)).scalar_one()),
    }


def dashboard(conn: Connection, ctx: TenantContext, person_id: str) -> dict[str, Any]:
    """The union of sections across the caller's active memberships (F7)."""
    from .config import go_live_missing, load_template

    roles = _active_roles(conn, ctx, person_id)
    role_set = set(roles.values())
    staff = role_set & STAFF
    governance = role_set & {"owner", "admin"}
    out: dict[str, Any] = {"roles": sorted(role_set)}
    r = T.run
    if staff:
        run_rows = conn.execute(r.select().where(r.c.tenant_id == ctx.tenant_id).order_by(r.c.key)).mappings().all()
    else:
        assigned = _assigned_run_ids(conn, ctx, [mid for mid, role in roles.items() if role == "instructor"])
        run_rows = conn.execute(r.select().where(r.c.tenant_id == ctx.tenant_id, r.c.id.in_(assigned or [""]))
                                .order_by(r.c.key)).mappings().all()
    out["runs"] = [{"key": run["key"], "label": run["display_label"], "status": run["status"],
                    **run_counts(conn, ctx, run["id"])} for run in run_rows]
    if staff:
        from .education import list_programmes

        out["programmes"] = list_programmes(conn, ctx)
        rel, item = T.release, T.provisioning_item
        out["releases_pending"] = [dict(x) for x in conn.execute(
            sa.select(rel.c.id, rel.c.status, rel.c.template_id, rel.c.created_at)
            .where(rel.c.tenant_id == ctx.tenant_id, rel.c.status == "pending_approval")
            .order_by(rel.c.created_at.desc())).mappings()]
        out["provisioning_failed"] = [dict(x) for x in conn.execute(
            sa.select(item.c.release_id, item.c.item_key, item.c.kind, item.c.last_error, item.c.attempts)
            .where(item.c.tenant_id == ctx.tenant_id, item.c.status == "failed")).mappings()]
        latest = conn.execute(sa.select(rel.c.template_id, rel.c.template_version)
                              .where(rel.c.tenant_id == ctx.tenant_id)
                              .order_by(rel.c.created_at.desc()).limit(1)).first()
        out["readiness_missing"] = (go_live_missing(conn, ctx, load_template(f"{latest[0]}@{latest[1]}"))
                                    if latest else [])
    if governance:
        from .conversations.service import policy
        from .usage import ledger

        month = now().strftime("%Y-%m")
        out["usage"] = {"month": month, "estimated_cost": round(ledger(ctx.tenant_id).org_month.get(month, 0.0), 4),
                        "cap": (policy(conn, ctx).get("quotas") or {}).get("org_monthly_cost")}
        b = T.break_glass
        out["break_glass_requested"] = int(conn.execute(sa.select(sa.func.count()).select_from(b).where(
            b.c.tenant_id == ctx.tenant_id, b.c.status == "requested")).scalar_one())
    return out


def programme_detail(conn: Connection, ctx: TenantContext, key: str) -> dict[str, Any]:
    d, v, n, s = T.definition, T.definition_version, T.definition_node, T.activity_slot
    definition = conn.execute(d.select().where(d.c.tenant_id == ctx.tenant_id, d.c.key == key)).mappings().first()
    if definition is None:
        raise NotFound()
    versions = [dict(x) for x in conn.execute(
        sa.select(v.c.id, v.c.version, v.c.status, v.c.published_at, v.c.pinned_at)
        .where(v.c.tenant_id == ctx.tenant_id, v.c.definition_id == definition["id"]).order_by(v.c.version)).mappings()]
    current = next((x for x in reversed(versions) if x["status"] == "published"), versions[-1] if versions else None)
    nodes = []
    if current:
        rows = conn.execute(n.select().where(n.c.tenant_id == ctx.tenant_id, n.c.version_id == current["id"])
                            .order_by(n.c.position, n.c.key)).mappings().all()
        for node in rows:
            slots = conn.execute(sa.select(s.c.key, s.c.slot_kind).where(
                s.c.tenant_id == ctx.tenant_id, s.c.node_id == node["id"]).order_by(s.c.key)).mappings().all()
            nodes.append({"key": node["key"], "parent_id": node["parent_id"], "id": node["id"],
                          "node_label": node["node_label"], "title": node["title"],
                          "slots": [dict(x) for x in slots], "bindings": _node_bindings(conn, ctx, node["id"])})
    return {"key": definition["key"], "title": definition["title"], "kind_label": definition["kind_label"],
            "versions": [{k: x[k] for k in ("version", "status", "published_at", "pinned_at")} for x in versions],
            "current_version": current["version"] if current else None, "nodes": nodes}


def _node_bindings(conn: Connection, ctx: TenantContext, node_id: str) -> list[dict[str, Any]]:
    b, rv, r = T.resource_binding, T.resource_version, T.resource
    rows = conn.execute(
        sa.select(r.c.key, r.c.title, r.c.kind, rv.c.version, rv.c.processing_status, b.c.purpose)
        .join(rv, sa.and_(rv.c.tenant_id == b.c.tenant_id, rv.c.id == b.c.resource_version_id))
        .join(r, sa.and_(r.c.tenant_id == rv.c.tenant_id, r.c.id == rv.c.resource_id))
        .where(b.c.tenant_id == ctx.tenant_id, b.c.target_type == "node", b.c.target_id == node_id,
               sa.or_(b.c.effective_to.is_(None), b.c.effective_to > now()))).mappings()
    return [dict(x) for x in rows]


def facts(conn: Connection, ctx: TenantContext) -> list[dict[str, Any]]:
    from .config import load_template

    rel, f = T.release, T.readiness_fact
    latest = conn.execute(sa.select(rel.c.template_id, rel.c.template_version).where(rel.c.tenant_id == ctx.tenant_id)
                          .order_by(rel.c.created_at.desc()).limit(1)).first()
    declared = load_template(f"{latest[0]}@{latest[1]}").facts if latest else {}
    stated = {row["fact_key"]: dict(row) for row in conn.execute(
        f.select().where(f.c.tenant_id == ctx.tenant_id)).mappings()}
    keys = sorted(set(declared) | set(stated))
    return [{"fact_key": k, "gate": declared.get(k), "value": stated.get(k, {}).get("value"),
             "stated_by": stated.get(k, {}).get("stated_by"), "stated_at": stated.get(k, {}).get("stated_at")}
            for k in keys]


def materials(conn: Connection, ctx: TenantContext, run: dict[str, Any], node_key: str, *, learner: bool) -> list[dict]:
    from .content.assembly import active_bindings
    from .education import node_released

    n = T.definition_node
    node = conn.execute(n.select().where(n.c.tenant_id == ctx.tenant_id, n.c.key == node_key,
                                         n.c.version_id == run["definition_version_id"])).mappings().first()
    if node is None:
        raise NotFound()
    if learner and not node_released(conn, ctx, run["id"], node["id"]):
        raise NotFound("This session is not released yet.")
    rv = T.resource_version
    out = []
    for binding in active_bindings(conn, ctx, run_id=run["id"], node_id=node["id"], at=now()):
        version = conn.execute(sa.select(rv.c.external_url, rv.c.object_key, rv.c.media_type).where(
            rv.c.id == binding["resource_version_id"])).mappings().one()
        out.append({"key": binding["resource_key"], "title": binding["title"], "kind": binding["kind"],
                    "purpose": binding["purpose"], "external_link": version["external_url"],
                    "download": (f"/api/inst/resources/{binding['resource_version_id']}/content"
                                 if version["object_key"] and binding["kind"] != "kb" else None),
                    "media_type": version["media_type"]})
    return out


def readable_version(conn: Connection, ctx: TenantContext, version_id: str) -> tuple[dict[str, Any], list[str]]:
    """A resource version and the Runs whose active bindings expose it now."""
    rv, b, n = T.resource_version, T.resource_binding, T.definition_node
    version = conn.execute(rv.select().where(rv.c.tenant_id == ctx.tenant_id, rv.c.id == version_id)).mappings().first()
    if version is None or not version["object_key"]:
        raise NotFound()
    active = sa.and_(b.c.tenant_id == ctx.tenant_id, b.c.resource_version_id == version_id,
                     b.c.effective_from <= now(), sa.or_(b.c.effective_to.is_(None), b.c.effective_to > now()))
    run_ids = set(conn.execute(sa.select(b.c.target_id).where(active, b.c.target_type == "run")).scalars())
    node_ids = list(conn.execute(sa.select(b.c.target_id).where(active, b.c.target_type == "node")).scalars())
    if node_ids:
        versions = conn.execute(sa.select(n.c.version_id).where(n.c.tenant_id == ctx.tenant_id,
                                                                n.c.id.in_(node_ids))).scalars().all()
        run_ids |= set(conn.execute(sa.select(T.run.c.id).where(
            T.run.c.tenant_id == ctx.tenant_id, T.run.c.definition_version_id.in_(versions))).scalars())
    return dict(version), sorted(run_ids)
