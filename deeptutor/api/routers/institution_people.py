"""People routes that need authorization (A6, A7, G §5.4)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from deeptutor.api.institution_deps import current_person
from deeptutor.institution import get_runtime
from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import NotFound
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.identity.pg import MembershipRepository
from deeptutor.institution.invites import create_invite, revoke_invite
from deeptutor.institution.jobs import dispatch_mail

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
