"""Request plumbing for ``/api/inst/*``: cookies, client ip, authenticated Person.

Cookies follow the amended A5 (G §1.3 item 1): ``HttpOnly; Secure;
SameSite=Lax``, host-only (no ``Domain``); the refresh cookie is path-scoped.
The personal profile's ``SameSite=None`` attributes are never reused.
"""

from __future__ import annotations

import asyncio
import ipaddress
import os

from fastapi import Request, Response

from deeptutor.institution import get_runtime
from deeptutor.institution.context import current_principal
from deeptutor.institution.errors import AuthRequired
from deeptutor.institution.identity import AuthenticatedPerson, IssuedSession
from deeptutor.institution.identity.security import ACCESS_TTL, REFRESH_TTL

ACCESS_COOKIE = "aven_at"
REFRESH_COOKIE = "aven_rt"
REFRESH_PATH = "/api/inst/auth/refresh"


def _trusted_proxies() -> frozenset[str]:
    raw = os.environ.get("AUTH_TRUSTED_FRONTEND_PROXY_IPS", "127.0.0.1,::1")
    out = set()
    for item in raw.split(","):
        try:
            out.add(str(ipaddress.ip_address(item.strip())))
        except ValueError:
            continue
    return frozenset(out)


def client_ip(request: Request) -> str:
    """Peer address; ``X-Forwarded-For`` is honoured only from a trusted proxy."""
    peer = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and peer in _trusted_proxies():
        hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
        for hop in reversed(hops):  # rightmost hop not added by a trusted proxy
            if hop not in _trusted_proxies():
                return hop
    return peer


def _cookie(response: Response, key: str, value: str, *, max_age: int, path: str) -> None:
    response.set_cookie(
        key, value, max_age=max_age, path=path, httponly=True, samesite="lax",
        secure=get_runtime().settings.cookie_secure,
    )


def set_session_cookies(response: Response, issued: IssuedSession) -> None:
    _cookie(response, ACCESS_COOKIE, issued.access_token, max_age=int(ACCESS_TTL.total_seconds()), path="/")
    _cookie(
        response, REFRESH_COOKIE, issued.refresh_token,
        max_age=int(REFRESH_TTL.total_seconds()), path=REFRESH_PATH,
    )


def clear_session_cookies(response: Response) -> None:
    secure = get_runtime().settings.cookie_secure
    response.delete_cookie(ACCESS_COOKIE, path="/", httponly=True, samesite="lax", secure=secure)
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_PATH, httponly=True, samesite="lax", secure=secure)


async def current_person(request: Request) -> AuthenticatedPerson:
    """Authenticated Person or 401. ``async`` so the ContextVar set here is the
    one the endpoint sees (same reasoning as ``auth.require_auth``)."""
    auth = await asyncio.to_thread(get_runtime().identity.authenticate, request.cookies.get(ACCESS_COOKIE))
    current_principal.set(auth.principal)
    request.state.person = auth
    return auth


CONTEXT_HEADER = "x-aven-context"
INSTITUTION_PREFIX = "/api/inst/"


def _resolve_context(auth: AuthenticatedPerson, context_ref_id: str | None):
    from deeptutor.institution.context import TenantContext
    from deeptutor.institution.contexts import personal_context, resolve_context
    from deeptutor.institution.db import unit_of_work

    runtime = get_runtime()
    ctx = TenantContext(runtime.tenant_id, auth.principal)
    with unit_of_work(runtime.engine) as conn:
        if context_ref_id:
            return resolve_context(conn, ctx, person_id=auth.principal.person_id, context_ref_id=context_ref_id)
        return personal_context(conn, ctx, auth.principal.person_id)


def _install_person_user(auth: AuthenticatedPerson):
    """The Person's own personal workspace backs personal-context stores."""
    from deeptutor.multi_user.context import set_current_user
    from deeptutor.multi_user.models import CurrentUser
    from deeptutor.multi_user.paths import scope_for_user

    person_id = auth.principal.person_id
    return set_current_user(
        CurrentUser(
            id=person_id,
            username=auth.person["primary_email"],
            role="user",
            scope=scope_for_user(person_id, is_admin=False),
        )
    )


async def person_and_context(request: Request):
    """Authenticated Person plus a validated ContextRef (header or personal)."""
    from deeptutor.institution.context import current_context
    from deeptutor.institution.errors import ContextInvalid

    auth = await current_person(request)
    ref = await asyncio.to_thread(_resolve_context, auth, request.headers.get(CONTEXT_HEADER))
    if ref.zone != "personal" and not request.url.path.startswith(INSTITUTION_PREFIX):
        # Personal routers run in personal context only; grants govern them (IP-D38).
        raise ContextInvalid("Institutional context is only available on institution routes.")
    current_context.set(ref)
    request.state.context_ref = ref
    return auth, ref


async def institutional_http_auth(request: Request):
    """Replaces ``require_auth`` for every existing route in this profile."""
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.services.auth import TokenPayload

    auth, _ = await person_and_context(request)
    await asyncio.to_thread(ensure_personal_chat_models, auth, get_runtime())
    _install_person_user(auth)
    return TokenPayload(username=auth.person["primary_email"], role="user", user_id=auth.principal.person_id)


async def institutional_ws_auth(ws):
    """WebSocket: cookie session + context before ``accept()``. Returns the
    current-user reset token, or ``None`` after closing the socket."""
    from deeptutor.institution.context import current_context, current_principal
    from deeptutor.institution.errors import InstitutionError
    from deeptutor.institution.personal_models import ensure_personal_chat_models
    from deeptutor.multi_user.missing_user import MissingContextError

    runtime = get_runtime()
    try:
        auth = await asyncio.to_thread(runtime.identity.authenticate, ws.cookies.get(ACCESS_COOKIE))
        ref = await asyncio.to_thread(_resolve_context, auth, ws.query_params.get("context_ref_id"))
    except (InstitutionError, MissingContextError):
        await ws.close(code=4001)
        return None
    if ref.zone != "personal":
        # Institutional turns are disabled until S7 (G §1.3 item 3).
        await ws.close(code=4403)
        return None
    current_principal.set(auth.principal)
    current_context.set(ref)
    await asyncio.to_thread(ensure_personal_chat_models, auth, runtime)
    return _install_person_user(auth)


async def optional_person(request: Request) -> AuthenticatedPerson | None:
    if not request.cookies.get(ACCESS_COOKIE):
        return None
    try:
        return await current_person(request)
    except AuthRequired:
        return None
