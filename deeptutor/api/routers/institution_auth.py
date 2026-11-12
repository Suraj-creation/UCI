"""``/api/inst/auth/*`` and ``/api/inst/me`` (A5, G §5.4). Thin: parse, call, map."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from deeptutor.api.institution_deps import (
    REFRESH_COOKIE,
    clear_session_cookies,
    client_ip,
    current_person,
    set_session_cookies,
)
from deeptutor.institution import get_runtime
from deeptutor.institution.context import TenantContext
from deeptutor.institution.errors import SessionRevoked, envelope
from deeptutor.institution.identity import AuthenticatedPerson
from deeptutor.institution.identity.pg import MembershipRepository
from deeptutor.institution.ids import new_id
from deeptutor.institution.jobs import dispatch_mail

router = APIRouter()


class LoginBody(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=256)


class EmailBody(BaseModel):
    email: str = Field(max_length=254)


class TokenBody(BaseModel):
    token: str = Field(max_length=256)


class ResetConfirmBody(BaseModel):
    token: str = Field(max_length=256)
    password: str = Field(max_length=256)


@router.post("/auth/login", status_code=204)
def login(body: LoginBody, request: Request) -> Response:
    issued = get_runtime().identity.login(
        body.email, body.password, ip=client_ip(request), user_agent=request.headers.get("user-agent", "")
    )
    response = Response(status_code=204)
    set_session_cookies(response, issued)
    return response


@router.post("/auth/refresh", status_code=204)
def refresh(request: Request) -> Response:
    try:
        issued = get_runtime().identity.refresh(request.cookies.get(REFRESH_COOKIE, ""))
    except SessionRevoked as exc:
        response = JSONResponse(envelope(exc.code, exc.message, new_id()), status_code=exc.status)
        clear_session_cookies(response)
        return response
    response = Response(status_code=204)
    set_session_cookies(response, issued)
    return response


@router.post("/auth/logout", status_code=204)
def logout(person: AuthenticatedPerson = Depends(current_person)) -> Response:
    get_runtime().identity.logout(person.principal)
    response = Response(status_code=204)
    clear_session_cookies(response)
    return response


@router.post("/auth/logout-all", status_code=204)
def logout_all(person: AuthenticatedPerson = Depends(current_person)) -> Response:
    get_runtime().identity.logout(person.principal, everywhere=True)
    response = Response(status_code=204)
    clear_session_cookies(response)
    return response


@router.post("/auth/verify/resend", status_code=204)
def verify_resend(body: EmailBody, request: Request) -> Response:
    dispatch_mail(get_runtime().identity.request_verify(body.email, ip=client_ip(request)))
    return Response(status_code=204)


@router.post("/auth/verify/confirm", status_code=204)
def verify_confirm(body: TokenBody) -> Response:
    get_runtime().identity.confirm_verify(body.token)
    return Response(status_code=204)


@router.post("/auth/reset/request", status_code=204)
def reset_request(body: EmailBody, request: Request) -> Response:
    """Always 204, whether or not the account exists (A5)."""
    dispatch_mail(get_runtime().identity.request_reset(body.email, ip=client_ip(request)))
    return Response(status_code=204)


@router.post("/auth/reset/confirm", status_code=204)
def reset_confirm(body: ResetConfirmBody) -> Response:
    get_runtime().identity.confirm_reset(body.token, body.password)
    response = Response(status_code=204)
    clear_session_cookies(response)
    return response


class ContextBody(BaseModel):
    membership_id: str = Field(max_length=26)
    run_id: str | None = Field(default=None, max_length=26)
    run_key: str | None = Field(default=None, max_length=63)  # F10: the switcher addresses Runs by key


@router.post("/contexts")
def open_context(body: ContextBody, person: AuthenticatedPerson = Depends(current_person)) -> dict:
    """Create (or reuse) an institutional ContextRef for the switcher (A4)."""
    from deeptutor.institution.contexts import open_institutional_context
    from deeptutor.institution.db import unit_of_work

    runtime = get_runtime()
    ctx = TenantContext(runtime.tenant_id, person.principal)
    with unit_of_work(runtime.engine) as conn:
        run_id = body.run_id
        if body.run_key and not run_id:
            from deeptutor.institution.errors import ContextInvalid
            from deeptutor.institution.people.service import run_by_key

            try:
                run_id = run_by_key(conn, ctx, body.run_key)["id"]
            except Exception as exc:
                raise ContextInvalid("This context is not available to you.") from exc
        ref = open_institutional_context(
            conn, ctx, person_id=person.principal.person_id,
            membership_id=body.membership_id, run_id=run_id,
        )
    return {"context_ref_id": ref.id, "zone": ref.zone}


@router.get("/me")
def me(person: AuthenticatedPerson = Depends(current_person)) -> dict:
    from deeptutor.institution.contexts import personal_context
    from deeptutor.institution.db import unit_of_work

    runtime = get_runtime()
    ctx = TenantContext(runtime.tenant_id, person.principal)
    from deeptutor.institution.dashboard import contexts_for, permissions_for

    with unit_of_work(runtime.engine) as conn:
        memberships = MembershipRepository(conn).list_for_person(ctx, person.principal.person_id)
        personal = personal_context(conn, ctx, person.principal.person_id)
        institutional = contexts_for(conn, ctx, person.principal.person_id)
    return {
        "contexts": [{"zone": "personal", "context_ref_id": personal.id}]
        + [{"zone": "institutional", **entry} for entry in institutional],
        "permissions": permissions_for(memberships),
        "person": {
            "id": person.person["id"],
            "email": person.person["primary_email"],
            "display_name": person.person["display_name"],
            "email_verified": person.person["email_verified_at"] is not None,
        },
        "memberships": [
            {"id": m["id"], "role_key": m["role_key"], "status": m["status"]} for m in memberships
        ],
    }
