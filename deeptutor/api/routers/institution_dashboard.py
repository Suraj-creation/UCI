"""Institution dashboard read models (sub-draft F §F10). Thin: authorize, read, map."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from deeptutor.api.institution_deps import current_person
from deeptutor.institution import content, dashboard, get_runtime
from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.context import TenantContext
from deeptutor.institution.errors import NotFound
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.people.service import run_by_key

router = APIRouter()


def _ctx(person: AuthenticatedPerson) -> TenantContext:
    return TenantContext(get_runtime().tenant_id, person.principal)


@router.get("/dashboard")
def overview(person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "dashboard.read")
    with runtime.engine.connect() as conn:
        return dashboard.dashboard(conn, ctx, person.principal.person_id)


@router.get("/programmes/{key}")
def programme(key: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "programme.detail.read", Resource("programme", key))
    with runtime.engine.connect() as conn:
        return dashboard.programme_detail(conn, ctx, key)


@router.get("/runs/{run_key}/summary")
def run_summary(run_key: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        run = run_by_key(conn, ctx, run_key)
    authorize(runtime.engine, ctx, "run.summary.read", Resource("run", run["id"], run_id=run["id"]))
    with runtime.engine.connect() as conn:
        return {"key": run["key"], "label": run["display_label"], "status": run["status"],
                **dashboard.run_counts(conn, ctx, run["id"])}


@router.get("/facts")
def facts(person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "config.read")
    with runtime.engine.connect() as conn:
        return dashboard.facts(conn, ctx)


@router.get("/runs/{run_key}/nodes/{node_key}/materials")
def materials(run_key: str, node_key: str, person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        run = run_by_key(conn, ctx, run_key)
    granted = authorize(runtime.engine, ctx, "content.read", Resource("run", run["id"], run_id=run["id"]))
    with runtime.engine.connect() as conn:
        return dashboard.materials(conn, ctx, run, node_key, learner=granted.membership["role_key"] == "learner")


@router.get("/resources/{version_id}/content")
def resource_content(version_id: str, person: AuthenticatedPerson = Depends(current_person)) -> Response:
    """Streams a bound object through ``content.read`` on a Run that exposes it now."""
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        version, run_ids = dashboard.readable_version(conn, ctx, version_id)
    for run_id in run_ids:
        try:
            authorize(runtime.engine, ctx, "content.read", Resource("run", run_id, run_id=run_id))
        except Exception:
            continue
        data = content.get_store().get(ctx.tenant_id, version["object_key"])
        return Response(content=data, media_type=version["media_type"] or "application/octet-stream",
                         headers={"Content-Disposition": "attachment", "Cache-Control": "no-store",
                                  "X-Content-Type-Options": "nosniff"})
    raise NotFound()
