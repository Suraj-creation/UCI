"""S3: authorize(), ContextRef, AccessPolicy selection, HTTP/WS/job context
(A4, A6, C6, IP-D38, A11 items 2/3/6, C7 item 7)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, FastAPI, WebSocket
from fastapi.testclient import TestClient
import pytest
import sqlalchemy as sa

from deeptutor.institution.authz import Resource, authorize
from deeptutor.institution.authz.permissions import ALL_PERMISSIONS, ROLE_PERMISSIONS
from deeptutor.institution.authz.policy import InstitutionalAccessPolicy
from deeptutor.institution.context import (
    OperatorPrincipal,
    PersonPrincipal,
    SystemPrincipal,
    TenantContext,
    current_context,
)
from deeptutor.institution.contexts import (
    open_institutional_context,
    personal_context,
    resolve_context,
)
from deeptutor.institution.db import tables, unit_of_work
from deeptutor.institution.errors import ContextInvalid, Denied, NotFound
from deeptutor.institution.identity.pg import MembershipRepository
from deeptutor.institution.ids import new_id
from deeptutor.multi_user.access_policy import current_access_policy, grants_policy
from deeptutor.multi_user.missing_user import MissingContextError

from .conftest import PUBLIC_URL
from .test_identity import PASSWORD, make_person

pytestmark = pytest.mark.pg_integration
ROLES = ("owner", "admin", "advisor", "instructor", "learner")


def member(runtime, role: str, email: str | None = None) -> tuple[str, str]:
    person_id = make_person(runtime, email=email or f"{role}@example.org")
    ctx = TenantContext(runtime.tenant_id, SystemPrincipal("test"))
    with unit_of_work(runtime.engine) as conn:
        repo = MembershipRepository(conn)
        membership_id = repo.create(ctx, person_id, role)
        repo.set_status(ctx, membership_id, "active")
    return person_id, membership_id


def ctx_for(runtime, person_id: str) -> TenantContext:
    return TenantContext(runtime.tenant_id, PersonPrincipal(person_id, "s"))


def assign(runtime, membership_id: str, run_id: str) -> None:
    with unit_of_work(runtime.engine) as conn:
        conn.execute(tables.assignment.insert().values(
            id=new_id(), tenant_id=runtime.tenant_id, membership_id=membership_id, relation="instructs",
            target_type="run", target_id=run_id, valid_from=datetime.now(UTC) - timedelta(days=1),
        ))


def denials(runtime) -> list[dict]:
    a = tables.audit_event
    with runtime.engine.connect() as conn:
        return [dict(r) for r in conn.execute(a.select().where(a.c.action == "authz.denied")).mappings()]


# ------------------------------------------------------------- permission table


ROLE_ONLY = sorted({"config.read", "config.approve", "people.manage", "audit.read"})


@pytest.mark.parametrize("role", ROLES)
def test_role_only_permissions_follow_the_table(inst_runtime, role) -> None:
    person_id, _ = member(inst_runtime, role)
    ctx = ctx_for(inst_runtime, person_id)
    for permission in ROLE_ONLY:
        if permission in ROLE_PERMISSIONS[role]:
            authorize(inst_runtime.engine, ctx, permission)
        else:
            with pytest.raises(Denied):
                authorize(inst_runtime.engine, ctx, permission)


@pytest.mark.parametrize("principal", [OperatorPrincipal("op", "c"), SystemPrincipal("mailer")])
def test_operators_and_systems_pass_no_permission(inst_runtime, principal) -> None:
    ctx = TenantContext(inst_runtime.tenant_id, principal)
    for permission in sorted(ALL_PERMISSIONS):
        with pytest.raises(Denied):
            authorize(inst_runtime.engine, ctx, permission)
    assert len(denials(inst_runtime)) == len(ALL_PERMISSIONS)


def test_no_role_reads_personal_data(inst_runtime) -> None:
    """I5/I11: no permission string grants personal-data access to anyone."""
    assert not any(p.startswith("personal.") for p in ALL_PERMISSIONS)


def test_instructor_reaches_only_assigned_run_and_refusals_are_audited(inst_runtime) -> None:
    person_id, membership_id = member(inst_runtime, "instructor")
    run_a, run_b = new_id(), new_id()
    assign(inst_runtime, membership_id, run_a)
    ctx = ctx_for(inst_runtime, person_id)
    authorize(inst_runtime.engine, ctx, "evidence.read.run", Resource("run", run_a, run_id=run_a))
    with pytest.raises(NotFound):
        authorize(inst_runtime.engine, ctx, "evidence.read.run", Resource("run", run_b, run_id=run_b))
    (row,) = denials(inst_runtime)
    assert row["actor_id"] == person_id and row["target_id"] == run_b
    assert row["reason"] == "relationship missing"


def test_ended_assignment_and_ended_membership_lose_access(inst_runtime) -> None:
    person_id, membership_id = member(inst_runtime, "instructor")
    run = new_id()
    assign(inst_runtime, membership_id, run)
    ctx = ctx_for(inst_runtime, person_id)
    with unit_of_work(inst_runtime.engine) as conn:
        conn.execute(tables.assignment.update().values(valid_to=datetime.now(UTC) - timedelta(seconds=1)))
    with pytest.raises(NotFound):
        authorize(inst_runtime.engine, ctx, "content.read", Resource("run", run, run_id=run))
    with unit_of_work(inst_runtime.engine) as conn:
        MembershipRepository(conn).set_status(ctx, membership_id, "ended")
    with pytest.raises(Denied):
        authorize(inst_runtime.engine, ctx, "evidence.read.run")


def test_advisor_invite_ceiling(inst_runtime) -> None:
    person_id, _ = member(inst_runtime, "advisor")
    ctx = ctx_for(inst_runtime, person_id)
    for role in ("learner", "instructor"):
        authorize(inst_runtime.engine, ctx, "people.invite", Resource("invite", attrs=(("role_key", role),)))
    for role in ("advisor", "admin", "owner"):
        with pytest.raises(Denied):
            authorize(inst_runtime.engine, ctx, "people.invite", Resource("invite", attrs=(("role_key", role),)))


def test_cross_tenant_resource_is_404_and_audited(inst_runtime, two_tenants) -> None:
    person_id, _ = member(inst_runtime, "owner")
    with pytest.raises(NotFound):
        authorize(inst_runtime.engine, ctx_for(inst_runtime, person_id), "config.read",
                  Resource("release", new_id(), tenant_id=two_tenants["b"]))
    assert denials(inst_runtime)[0]["reason"] == "cross-tenant resource"


def test_membership_in_other_tenant_grants_nothing_here(inst_runtime, two_tenants) -> None:
    person_id = make_person(inst_runtime, email="both@example.org")
    ctx_b = TenantContext(two_tenants["b"], SystemPrincipal("test"))
    with unit_of_work(inst_runtime.engine) as conn:
        repo = MembershipRepository(conn)
        repo.set_status(ctx_b, repo.create(ctx_b, person_id, "owner"), "active")
    with pytest.raises(Denied):
        authorize(inst_runtime.engine, ctx_for(inst_runtime, person_id), "config.read")


# ------------------------------------------------------------------ ContextRef


def test_personal_context_is_reused_and_immutable(inst_runtime, migrated_db) -> None:
    person_id = make_person(inst_runtime)
    ctx = ctx_for(inst_runtime, person_id)
    with unit_of_work(inst_runtime.engine) as conn:
        first = personal_context(conn, ctx, person_id)
        assert personal_context(conn, ctx, person_id).id == first.id
    with pytest.raises(sa.exc.ProgrammingError):  # app role: INSERT + SELECT only (I3)
        with inst_runtime.engine.begin() as conn:
            conn.execute(tables.context_ref.update().values(zone="institutional"))


def test_institutional_context_requires_active_own_membership(inst_runtime) -> None:
    person_id, membership_id = member(inst_runtime, "advisor")
    other_id, _ = member(inst_runtime, "learner")
    ctx = ctx_for(inst_runtime, person_id)
    with unit_of_work(inst_runtime.engine) as conn:
        ref = open_institutional_context(conn, ctx, person_id=person_id, membership_id=membership_id)
    assert ref.zone == "institutional"
    with unit_of_work(inst_runtime.engine) as conn:
        with pytest.raises(ContextInvalid):  # someone else's membership
            open_institutional_context(conn, ctx_for(inst_runtime, other_id), person_id=other_id,
                                       membership_id=membership_id)
        with pytest.raises(ContextInvalid):  # someone else's ContextRef
            resolve_context(conn, ctx_for(inst_runtime, other_id), person_id=other_id, context_ref_id=ref.id)
        MembershipRepository(conn).set_status(ctx, membership_id, "ended")
    with unit_of_work(inst_runtime.engine) as conn:
        with pytest.raises(ContextInvalid):  # revoked membership refuses the next request
            resolve_context(conn, ctx, person_id=person_id, context_ref_id=ref.id)


# ----------------------------------------------------------------- AccessPolicy


def test_context_selects_policy_and_never_falls_back(inst_runtime) -> None:
    person_id, membership_id = member(inst_runtime, "advisor")
    ctx = ctx_for(inst_runtime, person_id)
    with unit_of_work(inst_runtime.engine) as conn:
        personal = personal_context(conn, ctx, person_id)
        inst = open_institutional_context(conn, ctx, person_id=person_id, membership_id=membership_id)
    token = current_context.set(None)
    try:
        with pytest.raises(MissingContextError):
            current_access_policy()
        current_context.set(personal)
        assert current_access_policy() is grants_policy()
        with pytest.raises(PermissionError):  # personal grants never reach org: KBs
            current_access_policy().resolve_kb("org:t:kb:handbook")
        current_context.set(inst)
        policy = current_access_policy()
        assert isinstance(policy, InstitutionalAccessPolicy)
        for ref in ("user:kb:notes", "admin:kb:x", "notes"):
            with pytest.raises(PermissionError):  # personal KBs never reach institutional context
                policy.resolve_kb(ref)
        # No principal: fails closed before the S7 gate. The principal-present
        # path (validation, then TurnsDisabled) is covered in test_content.py.
        with pytest.raises(MissingContextError):
            policy.apply_turn_policy({"capability": "chat"})
    finally:
        current_context.reset(token)


# ----------------------------------------------------------- HTTP + WS context


@pytest.fixture
def app_client(inst_runtime):
    from deeptutor.api.institution_setup import configure_app
    from deeptutor.api.routers.auth import (
        install_external_authenticator,
        require_admin,
        require_auth,
    )
    from deeptutor.multi_user.context import get_current_user

    app = FastAPI()
    configure_app(app)
    personal = APIRouter()

    @personal.get("/api/personal/whoami", dependencies=[Depends(require_auth)])
    async def whoami() -> dict:
        user = get_current_user()
        ref = current_context.get()
        return {"user": user.id, "scope": user.scope.kind, "zone": ref.zone}

    @personal.get("/api/personal/admin", dependencies=[Depends(require_admin)])
    async def admin_only() -> dict:
        return {"ok": True}

    app.include_router(personal)
    try:
        with TestClient(app, base_url="https://testserver") as client:
            yield client
    finally:
        install_external_authenticator(None, None)


def _login(client, email) -> None:
    assert client.post("/api/inst/auth/login", json={"email": email, "password": PASSWORD},
                       headers={"Origin": PUBLIC_URL}).status_code == 204


def test_personal_routes_run_as_the_person_in_personal_context(app_client, inst_runtime) -> None:
    person_id, membership_id = member(inst_runtime, "advisor")
    assert app_client.get("/api/personal/whoami").status_code == 401  # fail closed
    _login(app_client, "advisor@example.org")
    body = app_client.get("/api/personal/whoami").json()
    assert body == {"user": person_id, "scope": "user", "zone": "personal"}
    assert app_client.get("/api/personal/admin").status_code == 403  # no deployment admin
    ref = app_client.post("/api/inst/contexts", json={"membership_id": membership_id},
                          headers={"Origin": PUBLIC_URL}).json()["context_ref_id"]
    refused = app_client.get("/api/personal/whoami", headers={"X-AVEN-Context": ref})
    assert refused.status_code == 403 and refused.json()["error"]["code"] == "context.invalid"
    forged = app_client.get("/api/personal/whoami", headers={"X-AVEN-Context": new_id()})
    assert forged.status_code == 403


def test_member_without_role_is_refused_everywhere(app_client, inst_runtime) -> None:
    """Behavioural route coverage: a Person with no membership gets no 2xx from
    any institutional route that needs a permission."""
    make_person(inst_runtime, email="nobody@example.org")
    _login(app_client, "nobody@example.org")
    origin = {"Origin": PUBLIC_URL}
    calls = [
        ("post", "/api/inst/invites", {"email": "x@example.org", "role_key": "learner"}),
        ("delete", f"/api/inst/invites/{new_id()}", None),
        ("post", f"/api/inst/members/{new_id()}/revoke-sessions", None),
        ("post", "/api/inst/contexts", {"membership_id": new_id()}),
    ]
    for method, path, body in calls:
        kwargs = {"headers": origin} | ({"json": body} if body is not None else {})
        response = getattr(app_client, method)(path, **kwargs)
        assert response.status_code in {403, 404}, (path, response.status_code)


def test_owner_invites_and_revokes_sessions_over_http(app_client, inst_runtime) -> None:
    member(inst_runtime, "owner")
    learner_id, learner_membership = member(inst_runtime, "learner")
    learner_session = inst_runtime.identity.login("learner@example.org", PASSWORD, ip="2.2.2.2")
    _login(app_client, "owner@example.org")
    origin = {"Origin": PUBLIC_URL}
    created = app_client.post("/api/inst/invites", json={"email": "new@example.org", "role_key": "instructor"},
                              headers=origin)
    assert created.status_code == 201
    privileged = app_client.post("/api/inst/invites", json={"email": "a@example.org", "role_key": "admin"},
                                 headers=origin)
    assert privileged.status_code == 403  # role ceiling holds even for owners
    assert app_client.post(f"/api/inst/members/{learner_membership}/revoke-sessions",
                           headers=origin).status_code == 204
    from deeptutor.institution.errors import SessionRevoked

    with pytest.raises(SessionRevoked):
        inst_runtime.identity.authenticate(learner_session.access_token)


def test_websocket_requires_session_and_personal_context(app_client, inst_runtime) -> None:
    from starlette.websockets import WebSocketDisconnect

    from deeptutor.api.routers.auth import ws_auth_failed, ws_require_auth

    app = app_client.app

    @app.websocket("/ws/probe")
    async def probe(ws: WebSocket):
        token = await ws_require_auth(ws)
        if token is ws_auth_failed:
            return
        await ws.accept()
        await ws.send_json({"zone": current_context.get().zone})
        await ws.close()

    with pytest.raises(WebSocketDisconnect):  # no session cookie
        with app_client.websocket_connect("/ws/probe", headers={"Origin": PUBLIC_URL}) as ws:
            ws.receive_json()
    person_id, membership_id = member(inst_runtime, "advisor")
    _login(app_client, "advisor@example.org")
    # The test client speaks ws:// and so never attaches the Secure cookie;
    # browsers use wss://. Send it explicitly.
    authed = {"Origin": PUBLIC_URL, "cookie": f"aven_at={app_client.cookies.get('aven_at')}"}
    with app_client.websocket_connect("/ws/probe", headers=dict(authed)) as ws:
        assert ws.receive_json() == {"zone": "personal"}
    with pytest.raises(WebSocketDisconnect):  # cross-site WebSocket hijacking
        with app_client.websocket_connect("/ws/probe", headers={**authed, "Origin": "https://evil.example"}) as ws:
            ws.receive_json()
    ref = app_client.post("/api/inst/contexts", json={"membership_id": membership_id},
                          headers={"Origin": PUBLIC_URL}).json()["context_ref_id"]
    with pytest.raises(WebSocketDisconnect):  # institutional turns disabled until S7
        with app_client.websocket_connect(f"/ws/probe?context_ref_id={ref}", headers=dict(authed)) as ws:
            ws.receive_json()


# ------------------------------------------------------------------- job context


def test_person_job_restores_context_and_refuses_after_membership_ends(inst_runtime) -> None:
    import asyncio

    from deeptutor.institution import jobs

    seen: list = []
    app = jobs.get_app()

    @app.context_task("test.echo")
    def echo() -> None:
        seen.append(current_context.get().id)

    person_id, membership_id = member(inst_runtime, "advisor")
    ctx = ctx_for(inst_runtime, person_id)
    with unit_of_work(inst_runtime.engine) as conn:
        ref = open_institutional_context(conn, ctx, person_id=person_id, membership_id=membership_id)

    def run():
        async def go():
            async with app.open_async():
                await app.run_worker_async(wait=False, install_signal_handlers=False, listen_notify=False)
                return [j.status for j in await app.job_manager.list_jobs_async()]
        statuses = asyncio.run(go())
        app.open()  # closing the async context also closed the API-side sync pool
        return statuses

    echo.defer(**jobs.person_payload(person_id, ref.id))
    assert run() == ["succeeded"] and seen == [ref.id]
    with unit_of_work(inst_runtime.engine) as conn:
        MembershipRepository(conn).set_status(ctx, membership_id, "ended")
    echo.defer(**jobs.person_payload(person_id, ref.id))
    assert sorted(run()) == ["failed", "succeeded"] and seen == [ref.id]
