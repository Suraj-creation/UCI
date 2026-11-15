"""Explicit route-bound human approval and cohort launch gates. No secret output."""
import hashlib
import json
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert as pg_insert

from . import config, education, usage
from .audit import AuditRepository
from .authz import Resource, authorize
from .context import TenantContext
from .db import tables as T
from .db import unit_of_work
from .errors import ConfigInvalid, Conflict, Denied
from .identity.security import now
from .ids import new_id
from .llm_routes import RouteUnapproved, route_for
from .org import OrganizationRepository


def routes_fingerprint(settings) -> str:
    """Secret references are bound; secret values are never read or returned."""
    raw = [r.model_dump(mode="json") for r in sorted(settings.llm_routes, key=lambda item: item.route_id)]
    return hashlib.sha256(json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def local_demo(settings) -> bool:
    return bool(settings.local and getattr(settings, "local_demo_tutor", False))


def approval_value(settings, actor: str) -> dict:
    return {"route_fingerprint": routes_fingerprint(settings),
            "scope": "local_demo" if local_demo(settings) else "deployment",
            "approved_by": actor, "approved_at": now().isoformat()}


def approved(settings, value: Any) -> bool:
    return bool(isinstance(value, dict)
                and value.get("route_fingerprint") == routes_fingerprint(settings)
                and value.get("scope") == ("local_demo" if local_demo(settings) else "deployment"))


def require_approval(settings, value: Any) -> None:
    if not approved(settings, value):
        raise RouteUnapproved("The configured tutor route needs fresh approval from your institution.")


def _metadata_blocks(settings) -> list[str]:
    if local_demo(settings):
        return []
    blocks = []
    for route in settings.llm_routes:
        if any(marker in route.region.lower() for marker in ("unknown", "unverified", "demo")):
            blocks.append("Deployment model region must be verified before production approval.")
        if "reference" in route.price.price_version.lower() or "demo" in route.price.price_version.lower():
            blocks.append("Deployment-specific model pricing is required before production approval.")
        if route.price.currency != "USD":
            blocks.append("Tutor budgets currently require USD model pricing.")
    return list(dict.fromkeys(blocks))


def _status(conn, ctx: TenantContext, settings) -> dict:
    facts = T.readiness_fact
    value = conn.execute(sa.select(facts.c.value).where(facts.c.tenant_id == ctx.tenant_id,
                                                       facts.c.fact_key == "llm_routes_approved")).scalar_one_or_none()
    org = OrganizationRepository(conn).get(ctx)
    policy = dict((org.get("settings") or {}).get("policy") or {})
    blockers = []
    try:
        route = route_for(settings.llm_routes, "chat")
    except RouteUnapproved:
        route = None
        blockers.append("No deployment chat route is configured.")
    if not settings.institutional_turns_enabled:
        blockers.append("Institutional tutor turns are disabled by the deployment.")
    metadata = _metadata_blocks(settings)
    blockers.extend(metadata)
    is_approved = approved(settings, value)
    if not is_approved:
        blockers.append("The current model routes need explicit institution approval.")
    try:
        limits = usage.quotas(policy)
    except usage.QuotaUnconfigured:
        limits = None
        blockers.append("Tutor usage limits have not been configured.")
    limitations = []
    if local_demo(settings):
        limitations = ["Local demo approval is not production launch approval.",
                       "Azure region and retention are not independently verified.",
                       "Costs use reference estimates; actual Azure billing may differ."]
    return {"model_label": route.model if route else None,
            "configured": bool(route and settings.institutional_turns_enabled and not metadata),
            "approved": is_approved, "tutor_ready": not blockers,
            "local_demo_supported": local_demo(settings),
            "can_approve": bool(route and settings.institutional_turns_enabled and not metadata),
            "quotas": limits, "missing_requirements": blockers, "limitations": limitations}


def status(engine, ctx: TenantContext, settings) -> dict:
    authorize(engine, ctx, "config.read")
    with engine.connect() as conn:
        return _status(conn, ctx, settings)


def approve(engine, ctx: TenantContext, settings, *, confirmed: bool, quotas: dict, demo: bool) -> dict:
    authorize(engine, ctx, "config.apply")
    if demo != local_demo(settings):
        raise Denied("This approval action is not enabled for this deployment.")
    if not confirmed:
        raise ConfigInvalid("Explicitly confirm the displayed model routing and usage limits.")
    route_for(settings.llm_routes, "chat")
    if not settings.institutional_turns_enabled or _metadata_blocks(settings):
        raise ConfigInvalid("The deployment model configuration is incomplete.")
    limits = {key: quotas[key] for key in usage.REQUIRED}
    with unit_of_work(engine) as conn:
        row = conn.execute(T.organization.select().where(T.organization.c.id == ctx.tenant_id)
                           .with_for_update()).mappings().one()
        policy = {**((row.get("settings") or {}).get("policy") or {}), "quotas": limits}
        OrganizationRepository(conn).update_settings(ctx, {"policy": policy})
        actor = f"{ctx.actor_type}:{ctx.actor_id}"
        fact = T.readiness_fact
        conn.execute(pg_insert(fact).values(id=new_id(), tenant_id=ctx.tenant_id,
                     fact_key="llm_routes_approved", value=approval_value(settings, actor),
                     stated_by=actor, stated_at=now()).on_conflict_do_update(
                         index_elements=["tenant_id", "fact_key"],
                         set_={"value": approval_value(settings, actor), "stated_by": actor, "stated_at": now()}))
        AuditRepository(conn).record(ctx, "tutor.routes.approve", target_type="organization", target_id=ctx.tenant_id,
                                     detail={"mode": "local_demo" if demo else "deployment", "route_count": len(settings.llm_routes)})
    return status(engine, ctx, settings)


def _run_state(conn, ctx, settings, run) -> dict:
    release = None
    if run.get("created_by_release_id"):
        release = conn.execute(T.release.select().where(T.release.c.tenant_id == ctx.tenant_id,
                              T.release.c.id == run["created_by_release_id"])).mappings().first()
    if release is None:
        release = conn.execute(T.release.select().where(T.release.c.tenant_id == ctx.tenant_id)
                               .order_by(T.release.c.created_at.desc()).limit(1)).mappings().first()
    missing = []
    if release is None or release["status"] != "complete":
        missing.append("configuration_complete")
    else:
        template = config.load_template(f"{release['template_id']}@{release['template_version']}")
        facts = {r["fact_key"]: r["value"] for r in conn.execute(T.readiness_fact.select()
                 .where(T.readiness_fact.c.tenant_id == ctx.tenant_id)).mappings()}
        for key in template.facts:
            value = facts.get(key)
            if value is None or value is False or (isinstance(value, str) and not value.strip()):
                missing.append(key)
        if facts.get("age_policy") != "adult_only" and "age_policy" not in missing:
            missing.append("age_policy")
    tutor = _status(conn, ctx, settings)
    if not tutor["approved"] and "llm_routes_approved" not in missing:
        missing.append("llm_routes_approved")
    return {"status": run["status"], "missing_facts": missing,
            "tutor_ready": tutor["tutor_ready"],
            "can_activate": run["status"] in {"planned", "open"} and not missing and tutor["tutor_ready"],
            "mode": "local_demo" if local_demo(settings) else "deployment"}


def readiness(engine, ctx: TenantContext, settings, key: str) -> dict:
    with engine.connect() as conn:
        run = education.get_run_by_key(conn, ctx, key)
    authorize(engine, ctx, "programme.read", Resource("run", run["id"], run_id=run["id"]))
    with engine.connect() as conn:
        return _run_state(conn, ctx, settings, run)


def activate(engine, ctx: TenantContext, settings, key: str) -> dict:
    authorize(engine, ctx, "config.apply")
    with unit_of_work(engine) as conn:
        run = conn.execute(T.run.select().where(T.run.c.tenant_id == ctx.tenant_id, T.run.c.key == key)
                           .with_for_update()).mappings().first()
        if run is None:
            from .errors import NotFound
            raise NotFound()
        state = _run_state(conn, ctx, settings, run)
        if run["status"] == "active" and not state["missing_facts"] and state["tutor_ready"]:
            return {"status": "active"}
        if not state["can_activate"]:
            raise Conflict("Complete the cohort's launch requirements and model approval before activation.",
                           code="readiness.missing", details=state)
        conn.execute(T.run.update().where(T.run.c.tenant_id == ctx.tenant_id, T.run.c.id == run["id"])
                     .values(status="active"))
        AuditRepository(conn).record(ctx, "cohort.activate", target_type="run", target_id=run["id"],
                                     detail={"mode": state["mode"]})
    return {"status": "active"}
