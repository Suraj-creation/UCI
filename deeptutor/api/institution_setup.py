"""Wire the institutional profile into the FastAPI app (A2).

Called from ``deeptutor.api.main`` at import time, and only when
``deployment.json`` selects ``institutional``, so personal installs never import
``deeptutor.institution`` (I14). Middleware must be added before the app starts,
hence import time; the database checks run in ``lifespan`` via
``deeptutor.institution.startup``.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from deeptutor.institution.errors import InstitutionError, envelope
from deeptutor.institution.ids import new_id
from deeptutor.multi_user.missing_user import MissingContextError

#: Personal-profile surfaces that do not exist in an institutional deployment:
#: users.json login and user admin, CSV import, the grants editor (A2).
REFUSED_PREFIXES = ("/api/auth", "/api/multi-user")


class RefusePersonalAdminSurfaces:
    """Pure ASGI middleware: 404 for personal admin/auth routes (server-side refusal)."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in {"http", "websocket"}:
            path = scope.get("path", "")
            if any(path == p or path.startswith(p + "/") for p in REFUSED_PREFIXES):
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 4404})
                    return
                response = JSONResponse(
                    envelope("not_found", "Not found.", new_id()), status_code=404
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
#: Server-to-server callbacks without cookies; authenticated by signature instead.
CSRF_EXEMPT = frozenset({"/api/inst/mail/events"})


class RequireSameOrigin:
    """CSRF defence for every state-changing request in the institutional profile
    (G §1.3 item 1, F13). ``Origin`` must equal the public origin; a missing
    ``Origin`` falls back to ``Referer``. WebSocket upgrades are checked too
    (cross-site WebSocket hijacking).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in {"http", "websocket"}:
            await self.app(scope, receive, send)
            return
        method = scope.get("method", "GET")
        path = scope.get("path", "")
        needs_check = scope["type"] == "websocket" or (method not in SAFE_METHODS and path not in CSRF_EXEMPT)
        if needs_check and not _same_origin(scope):
            if scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": 4403})
                return
            response = JSONResponse(
                envelope("csrf.origin_mismatch", "Request origin not allowed.", new_id()),
                status_code=403,
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


def _same_origin(scope: Scope) -> bool:
    from deeptutor.institution import get_settings

    expected = get_settings().public_origin
    headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
    origin = headers.get("origin")
    if origin is not None:
        return origin == expected
    referer = headers.get("referer", "")
    return referer == expected or referer.startswith(expected + "/")


def _request_id(request: Request) -> str:
    rid = getattr(request.state, "request_id", None)
    if rid is None:
        rid = new_id()
        request.state.request_id = rid
    return rid


async def _institution_error(request: Request, exc: InstitutionError) -> JSONResponse:
    return JSONResponse(
        envelope(exc.code, exc.message, _request_id(request), exc.details),
        status_code=exc.status,
        headers=exc.headers,
    )


async def _missing_context(request: Request, exc: MissingContextError) -> JSONResponse:
    return JSONResponse(
        envelope("context.missing", "No request context.", _request_id(request)),
        status_code=403,
    )


def configure_app(app: FastAPI) -> None:
    from deeptutor.api.institution_deps import institutional_http_auth, institutional_ws_auth
    from deeptutor.api.routers import (
        institution_auth,
        institution_conversations,
        institution_dashboard,
        institution_health,
        institution_invites,
        institution_launch,
        institution_mail_events,
        institution_org,
        institution_people,
        institution_studio,
    )
    from deeptutor.api.routers.auth import install_external_authenticator

    # Every existing route now authenticates through institutional sessions and
    # resolves a ContextRef; missing either fails closed (I2).
    install_external_authenticator(institutional_http_auth, institutional_ws_auth)
    app.add_middleware(RefusePersonalAdminSurfaces)
    app.add_middleware(RequireSameOrigin)
    app.add_exception_handler(InstitutionError, _institution_error)
    app.add_exception_handler(MissingContextError, _missing_context)
    for module in (
        institution_health, institution_auth, institution_invites,
        institution_mail_events, institution_people, institution_org, institution_conversations, institution_dashboard, institution_studio, institution_launch,
    ):
        app.include_router(module.router, prefix="/api/inst", tags=["institution"])
