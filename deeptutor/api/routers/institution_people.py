"""People routes that need authorization (A6, A7, G §5.4) and people
provisioning: roster import, enrollment, assignment, membership end (D6)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from pydantic import BaseModel, Field

from deeptutor.api.institution_deps import current_person
from deeptutor.institution import get_runtime
from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import NotFound
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.identity.pg import MembershipRepository
from deeptutor.institution.invites import InviteRepository, create_invite, revoke_invite
from deeptutor.institution.jobs import dispatch_departures, dispatch_mail
from deeptutor.institution.people import service as people

router = APIRouter()


class InviteBody(BaseModel):
    email: str = Field(max_length=254)
    role_key: str = Field(max_length=32)


def _ctx(person: AuthenticatedPerson) -> TenantContext:
    return TenantContext(get_runtime().tenant_id, person.principal)


@router.post("/invites", status_code=201)
def create(body: InviteBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.invite", Resource("invite", attrs=(("role_key", body.role_key),)))
    with unit_of_work(runtime.engine) as conn:
        invite_id, outbound_id = create_invite(conn, ctx, email=body.email, role_key=body.role_key)
    failed = dispatch_mail([outbound_id])
    return {"invite_id": invite_id, "mail_queued": not failed}


@router.delete("/invites/{invite_id}", status_code=204)
def revoke(invite_id: str, person: AuthenticatedPerson = Depends(current_person)) -> Response:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.manage", Resource("invite", invite_id))
    with unit_of_work(runtime.engine) as conn:
        revoke_invite(conn, ctx, invite_id)
    return Response(status_code=204)


@router.post("/members/{membership_id}/revoke-sessions", status_code=204)
def revoke_sessions(membership_id: str, person: AuthenticatedPerson = Depends(current_person)) -> Response:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.manage", Resource("membership", membership_id))
    with unit_of_work(runtime.engine) as conn:
        membership = MembershipRepository(conn).get(ctx, membership_id)
        if membership is None:
            raise NotFound()
        runtime.identity.revoke_person_sessions(conn, ctx, membership["person_id"], "revoked_by_admin")
    return Response(status_code=204)


# --------------------------------------------------------------------------- S6 (sub-draft D)


class ReasonBody(BaseModel):
    reason_code: str = Field(max_length=40)


class MembershipBody(BaseModel):
    membership_id: str = Field(max_length=26)


class TransferBody(BaseModel):
    to_run: str = Field(max_length=63)


def _run_resource(runtime, ctx: TenantContext, run_key: str) -> tuple[dict, Resource]:
    with runtime.engine.connect() as conn:
        run = people.run_by_key(conn, ctx, run_key)
    return run, Resource("run", run["id"], run_id=run["id"])


def _authorize_import(runtime, ctx: TenantContext, import_id: str):
    granted = authorize(runtime.engine, ctx, "people.import", Resource("roster_import", import_id))
    with runtime.engine.connect() as conn:
        _, has_instructors = people.run_ids_in_import(conn, ctx, import_id)
    if has_instructors:
        authorize(runtime.engine, ctx, "people.assign", Resource("roster_import", import_id))
    return granted


@router.post("/roster-imports", status_code=201)
async def roster_upload(
    file: UploadFile = File(...), default_run: str | None = Form(default=None, max_length=63),
    person: AuthenticatedPerson = Depends(current_person),
) -> dict:
    import asyncio

    runtime, ctx = get_runtime(), _ctx(person)
    granted = await asyncio.to_thread(authorize, runtime.engine, ctx, "people.import", Resource("roster_import"))
    data = await file.read(people.R.MAX_BYTES + 1)
    return await asyncio.to_thread(
        people.preview, runtime.engine, ctx, actor_membership_id=granted.membership["id"], data=data,
        default_run_key=default_run)


@router.get("/roster-imports")
def roster_list(person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.import", Resource("roster_import"))
    with runtime.engine.connect() as conn:
        return people.list_imports(conn, ctx)


@router.get("/roster-imports/{import_id}")
def roster_get(import_id: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.import", Resource("roster_import", import_id))
    with runtime.engine.connect() as conn:
        return people.get_import(conn, ctx, import_id)


@router.post("/roster-imports/{import_id}/commit")
def roster_commit(import_id: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    _authorize_import(runtime, ctx, import_id)
    result = people.commit(runtime.engine, ctx, import_id)
    failed = dispatch_mail(result.pop("outbound_ids", []))
    return {**result, "mail_queue_failures": len(failed)}


@router.get("/roster-imports/{import_id}/rollback-plan")
def roster_rollback_plan(import_id: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    _authorize_import(runtime, ctx, import_id)
    return people.rollback(runtime.engine, ctx, import_id, apply=False)


@router.post("/roster-imports/{import_id}/rollback")
def roster_rollback(import_id: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    _authorize_import(runtime, ctx, import_id)
    return people.rollback(runtime.engine, ctx, import_id, apply=True)


@router.post("/runs/{run_key}/enrollments", status_code=201)
def enroll_member(run_key: str, body: MembershipBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    _, resource = _run_resource(runtime, ctx, run_key)
    authorize(runtime.engine, ctx, "people.enroll", resource)
    return {"enrollment_id": people.enroll_member(runtime.engine, ctx, run_key, body.membership_id)}


@router.post("/enrollments/{enrollment_id}/withdraw", status_code=204)
def withdraw(enrollment_id: str, body: ReasonBody, person: AuthenticatedPerson = Depends(current_person)) -> Response:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.enroll", Resource("enrollment", enrollment_id))
    people.withdraw(runtime.engine, ctx, enrollment_id, body.reason_code)
    return Response(status_code=204)


@router.post("/enrollments/{enrollment_id}/transfer", status_code=201)
def transfer(enrollment_id: str, body: TransferBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.enroll", Resource("enrollment", enrollment_id))
    return {"enrollment_id": people.transfer(runtime.engine, ctx, enrollment_id, body.to_run)}


@router.post("/runs/{run_key}/assignments", status_code=201)
def assign(run_key: str, body: MembershipBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    _, resource = _run_resource(runtime, ctx, run_key)
    authorize(runtime.engine, ctx, "people.assign", resource)
    return {"assignment_id": people.assign_instructor(runtime.engine, ctx, run_key, body.membership_id)}


@router.delete("/assignments/{assignment_id}", status_code=204)
def unassign(assignment_id: str, person: AuthenticatedPerson = Depends(current_person)) -> Response:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.assign", Resource("assignment", assignment_id))
    people.end_assignment(runtime.engine, ctx, assignment_id)
    return Response(status_code=204)


@router.post("/members/{membership_id}/end")
def end_member(membership_id: str, body: ReasonBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        target = MembershipRepository(conn).get(ctx, membership_id)
    if target is None:
        raise NotFound()
    permission = "people.end_learner" if target["role_key"] == "learner" else "people.manage"
    authorize(runtime.engine, ctx, permission, Resource("membership", membership_id))
    result = people.end_membership(
        runtime.engine, ctx, membership_id, body.reason_code, actor_person_id=person.principal.person_id,
        revoke_sessions=runtime.identity.revoke_person_sessions)
    if result["departure_id"]:
        dispatch_departures([result["departure_id"]])
    return result


@router.post("/groups/{group_key}/members", status_code=204)
def group_add(group_key: str, body: MembershipBody, person: AuthenticatedPerson = Depends(current_person)) -> Response:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.enroll", Resource("person_group", group_key))
    people.group_member(runtime.engine, ctx, group_key, body.membership_id, add=True)
    return Response(status_code=204)


@router.delete("/groups/{group_key}/members/{membership_id}", status_code=204)
def group_remove(group_key: str, membership_id: str, person: AuthenticatedPerson = Depends(current_person)) -> Response:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.enroll", Resource("person_group", group_key))
    people.group_member(runtime.engine, ctx, group_key, membership_id, add=False)
    return Response(status_code=204)


@router.post("/invites/{invite_id}/resend", status_code=202)
def resend(invite_id: str, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    runtime, ctx = get_runtime(), _ctx(person)
    with runtime.engine.connect() as conn:
        invite = InviteRepository(conn).get(ctx, invite_id)
    if invite is None:
        raise NotFound()
    authorize(runtime.engine, ctx, "people.invite", Resource("invite", invite_id, attrs=(("role_key", invite["role_key"]),)))
    failed = dispatch_mail([people.resend_invite(runtime.engine, ctx, invite_id)])
    return {"mail_queued": not failed}


@router.get("/people")
def people_list(run: str | None = None, role: str | None = None, status: str | None = None,
                q: str | None = None, offset: int = 0,
                person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx = get_runtime(), _ctx(person)
    authorize(runtime.engine, ctx, "people.read", Resource("people"))
    with runtime.engine.connect() as conn:
        return people.list_people(conn, ctx, run_key=run, role=role, status=status,
                                  q=(q or "")[:100] or None, offset=max(offset, 0))


@router.get("/runs/{run_key}/people")
def run_people(run_key: str, person: AuthenticatedPerson = Depends(current_person)) -> list[dict]:
    runtime, ctx = get_runtime(), _ctx(person)
    run, resource = _run_resource(runtime, ctx, run_key)
    granted = authorize(runtime.engine, ctx, "people.read", resource)
    with runtime.engine.connect() as conn:
        return people.run_people(conn, ctx, run["id"], include_email=granted.membership["role_key"] != "instructor")
