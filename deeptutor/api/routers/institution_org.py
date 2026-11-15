"""Organisation, programme and release routes (B4, C2, G §5.4). Thin: authorize, call, map."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
import sqlalchemy as sa

from deeptutor.api.institution_deps import current_person
from deeptutor.institution import config as release_flow
from deeptutor.institution import education, get_runtime
from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.config.templates import load_template
from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import ConfigInvalid
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.identity.security import now
from deeptutor.institution.ids import new_id
from deeptutor.institution.org import OrganizationRepository

router = APIRouter()
ADMIN_VIEW = {"owner", "admin", "advisor"}


def _ctx(person: AuthenticatedPerson) -> TenantContext:
    return TenantContext(get_runtime().tenant_id, person.principal)


@router.get("/org")
def org(person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    granted = authorize(runtime.engine, ctx, "programme.read", Resource("programme"))
    with runtime.engine.connect() as conn:
        row = OrganizationRepository(conn).get(ctx)
    settings = row.get("settings") or {}
    body: dict[str, Any] = {"key": row["key"], "display_name": row["display_name"], "category": row["category"],
                            "role_labels": settings.get("role_labels", {})}
    if granted.membership["role_key"] in ADMIN_VIEW:
        body["status"] = row["status"]
    return body


@router.get("/programmes")
def programmes(person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "programme.read", Resource("programme"))
    with runtime.engine.connect() as conn:
        return education.list_programmes(conn, ctx)


def _run_access(person: AuthenticatedPerson, run_key: str) -> tuple[TenantContext, dict, str]:
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        run = education.get_run_by_key(conn, ctx, run_key)  # 404 if absent
    granted = authorize(runtime.engine, ctx, "programme.read", Resource("run", run["id"], run_id=run["id"]))
    return ctx, run, granted.membership["role_key"]


@router.get("/runs/{run_key}")
def run(run_key: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    ctx, row, _ = _run_access(person, run_key)
    with get_runtime().engine.connect() as conn:
        period = conn.execute(T.period.select().where(T.period.c.tenant_id == ctx.tenant_id,
                                                      T.period.c.id == row["period_id"])).mappings().one()
        version = conn.execute(T.definition_version.select().where(
            T.definition_version.c.id == row["definition_version_id"])).mappings().one()
    return {"key": row["key"], "display_label": row["display_label"], "status": row["status"],
            "version": version["version"], "starts_on": str(period["starts_at"]), "ends_on": str(period["ends_at"])}


@router.get("/runs/{run_key}/nodes")
def run_nodes(run_key: str, person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    """Learners see released nodes only (C5, C7 item 3)."""
    ctx, row, role = _run_access(person, run_key)
    with get_runtime().engine.connect() as conn:
        nodes = education.run_nodes(conn, ctx, row, released_only=role == "learner")
    return [{k: (str(v) if k.endswith("_at") and v is not None else v) for k, v in n.items() if k != "id"}
            for n in nodes]


# ------------------------------------------------------------------- releases


class DecisionBody(BaseModel):
    comment: str = Field(default="", max_length=2000)


class FactBody(BaseModel):
    fact_key: str = Field(max_length=80)
    value: Any


def _release_view(row: dict) -> dict:
    return {
        "id": row["id"], "status": row["status"], "template": f"{row['template_id']}@{row['template_version']}",
        "plan": row["plan"], "configuration": row["config_payload"], "configuration_summary": row["plan"].get("summary") or None, "plan_hash": row["plan_hash"], "submitted_by": row["submitted_by"],
        "approved_by": row["approved_by"], "approval_comment": row["approval_comment"],
        "created_at": str(row["created_at"]), "applied_at": str(row["applied_at"]) if row["applied_at"] else None,
    }


@router.get("/releases")
def releases(status: str | None = Query(default=None, max_length=32),
             person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "config.read")
    with runtime.engine.connect() as conn:
        return [_release_view(r) for r in release_flow.list_releases(conn, ctx, status)]


@router.get("/releases/{release_id}")
def release(release_id: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "config.read", Resource("release", release_id))
    with runtime.engine.connect() as conn:
        return _release_view(release_flow.get_release(conn, ctx, release_id))


@router.post("/releases/{release_id}/approve")
def approve(release_id: str, body: DecisionBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    status = release_flow.decide(get_runtime().engine, _ctx(person), release_id, approve=True, comment=body.comment)
    return {"status": status}


@router.post("/releases/{release_id}/reject")
def reject(release_id: str, body: DecisionBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    status = release_flow.decide(get_runtime().engine, _ctx(person), release_id, approve=False, comment=body.comment)
    return {"status": status}


@router.post("/facts", status_code=204)
def state_fact(body: FactBody, person: AuthenticatedPerson = Depends(current_person)) -> None:
    """An owner/admin states a readiness fact declared by the organisation's template (B5)."""
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "config.approve")
    if body.fact_key == "llm_routes_approved":
        raise ConfigInvalid("Approve the configured tutor routes from the cohort launch controls.")
    with runtime.engine.connect() as conn:
        latest = conn.execute(sa.select(T.release.c.template_id, T.release.c.template_version)
                              .where(T.release.c.tenant_id == ctx.tenant_id)
                              .order_by(T.release.c.created_at.desc())).first()
    if latest is None:
        raise ConfigInvalid("No configuration has been submitted yet.")
    template = load_template(f"{latest[0]}@{latest[1]}", extra_dirs=tuple(release_flow.EXTRA_TEMPLATE_DIRS))
    if body.fact_key not in template.facts:
        raise ConfigInvalid(f"{template.ref} declares no fact {body.fact_key!r}.")
    if body.fact_key == "age_policy" and body.value != "adult_only":
        raise ConfigInvalid("Only adult_only is allowed (IP-D07).")
    from sqlalchemy.dialects.postgresql import insert as pg_insert

    stated_by = f"{ctx.actor_type}:{ctx.actor_id}"
    with unit_of_work(runtime.engine) as conn:
        conn.execute(pg_insert(T.readiness_fact).values(
            id=new_id(), tenant_id=ctx.tenant_id, fact_key=body.fact_key, value=body.value,
            stated_by=stated_by, stated_at=now(),
        ).on_conflict_do_update(index_elements=["tenant_id", "fact_key"],
                                set_={"value": body.value, "stated_by": stated_by, "stated_at": now()}))
        AuditRepository(conn).record(ctx, "readiness_fact.state", target_type="readiness_fact",
                                     target_id=body.fact_key)
