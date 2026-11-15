"""S4 over HTTP: approval in the Institution API, release-gated node access,
readiness facts (B4, B5, C7 item 3, CUJ 2)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
import sqlalchemy as sa

from deeptutor.institution import config as release_flow
from deeptutor.institution.context import OperatorPrincipal, SystemPrincipal, TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.education import enroll
from deeptutor.institution.identity.pg import MembershipRepository

from .conftest import PUBLIC_URL
from .test_authz_context import assign, member
from .test_config_release import FIXTURES, load
from .test_identity import PASSWORD

pytestmark = pytest.mark.pg_integration
ORIGIN = {"Origin": PUBLIC_URL}


@pytest.fixture
def client(inst_runtime):
    from deeptutor.api.institution_setup import configure_app
    from deeptutor.api.routers.auth import install_external_authenticator

    release_flow.EXTRA_TEMPLATE_DIRS[:] = [FIXTURES / "templates"]
    app = FastAPI()
    configure_app(app)
    try:
        with TestClient(app, base_url="https://testserver") as c:
            yield c
    finally:
        install_external_authenticator(None, None)
        release_flow.EXTRA_TEMPLATE_DIRS[:] = []


def login(client, email: str) -> None:
    client.cookies.clear()
    assert client.post("/api/inst/auth/login", json={"email": email, "password": PASSWORD},
                       headers=ORIGIN).status_code == 204


def test_owner_reviews_and_approves_then_operator_applies(client, inst_runtime) -> None:
    member(inst_runtime, "owner")
    op_ctx = TenantContext(inst_runtime.tenant_id, OperatorPrincipal("op", "cli"))
    release_id, _ = release_flow.submit(inst_runtime.engine, op_ctx, load("professional_programme_example.yaml"))
    login(client, "owner@example.org")
    pending = client.get("/api/inst/releases", params={"status": "pending_approval"}).json()
    assert [r["id"] for r in pending] == [release_id]
    detail = client.get(f"/api/inst/releases/{release_id}").json()
    assert detail["plan"]["changes"] and detail["plan"]["impact"]["runs_affected"] == 1
    assert detail["configuration_summary"] is None  # CLI releases use the operations fallback.
    assert client.post(f"/api/inst/releases/{release_id}/approve", json={"comment": "Looks right"},
                       headers=ORIGIN).json() == {"status": "approved"}
    again = client.post(f"/api/inst/releases/{release_id}/approve", json={}, headers=ORIGIN)
    assert again.status_code == 409 and again.json()["error"]["code"] == "release.state"
    assert release_flow.apply(inst_runtime.engine, op_ctx, release_id) == "complete"
    assert [p["key"] for p in client.get("/api/inst/programmes").json()] == ["example-launchpad"]


def test_learner_sees_only_released_nodes_of_own_run(client, inst_runtime) -> None:
    owner_ctx = member(inst_runtime, "owner")
    op_ctx = TenantContext(inst_runtime.tenant_id, OperatorPrincipal("op", "cli"))
    release_id, _ = release_flow.submit(inst_runtime.engine, op_ctx, load("professional_programme_example.yaml"))
    from deeptutor.institution.context import PersonPrincipal

    release_flow.decide(inst_runtime.engine, TenantContext(inst_runtime.tenant_id, PersonPrincipal(owner_ctx[0], "s")),
                        release_id, approve=True)
    release_flow.apply(inst_runtime.engine, op_ctx, release_id)
    _, learner_membership = member(inst_runtime, "learner")
    _, outsider_membership = member(inst_runtime, "learner", email="outsider@example.org")
    _, instructor_membership = member(inst_runtime, "instructor")
    sys_ctx = TenantContext(inst_runtime.tenant_id, SystemPrincipal("test"))
    past = datetime.now(UTC) - timedelta(days=1)
    with unit_of_work(inst_runtime.engine) as conn:
        run = conn.execute(T.run.select()).mappings().one()
        conn.execute(T.run.update().values(status="active"))
        enroll(conn, sys_ctx, run["id"], learner_membership)
        # Release only s01 so far.
        s01 = conn.execute(sa.select(T.definition_node.c.id).where(T.definition_node.c.key == "s01")).scalar_one()
        conn.execute(T.run_schedule.update().where(T.run_schedule.c.node_id == s01).values(release_at=past))

    login(client, "learner@example.org")
    nodes = client.get("/api/inst/runs/cohort-01/nodes").json()
    assert [n["key"] for n in nodes] == ["s01"]
    assert [s["slot_kind"] for s in nodes[0]["slots"]] == ["case", "concept", "lab"]

    login(client, "outsider@example.org")
    assert client.get("/api/inst/runs/cohort-01/nodes").status_code == 404  # not enrolled

    login(client, "instructor@example.org")
    assert client.get("/api/inst/runs/cohort-01").status_code == 404  # no assignment yet
    assign(inst_runtime, instructor_membership, run["id"])
    assert len(client.get("/api/inst/runs/cohort-01/nodes").json()) == 5  # instructors see all nodes
    assert client.get("/api/inst/runs/nope").status_code == 404


def test_readiness_facts_by_owner_only(client, inst_runtime) -> None:
    member(inst_runtime, "owner")
    member(inst_runtime, "advisor")
    op_ctx = TenantContext(inst_runtime.tenant_id, OperatorPrincipal("op", "cli"))
    release_flow.submit(inst_runtime.engine, op_ctx, load("professional_programme_example.yaml"))
    login(client, "advisor@example.org")
    assert client.post("/api/inst/facts", json={"fact_key": "success_criteria", "value": "x"},
                       headers=ORIGIN).status_code == 403
    login(client, "owner@example.org")
    assert client.post("/api/inst/facts", json={"fact_key": "success_criteria", "value": "70% complete labs"},
                       headers=ORIGIN).status_code == 204
    bad = client.post("/api/inst/facts", json={"fact_key": "age_policy", "value": "mixed"}, headers=ORIGIN)
    assert bad.status_code == 422
    with inst_runtime.engine.connect() as conn:
        missing = release_flow.go_live_missing(conn, op_ctx, release_flow.load_template("professional-programme@1.0.0"))
    assert "success_criteria" not in missing and "contract_signed" in missing


def test_operator_cannot_approve_over_http(client, inst_runtime) -> None:
    """Operators have no web identity at all; a learner gets 403 on approval."""
    member(inst_runtime, "learner")
    op_ctx = TenantContext(inst_runtime.tenant_id, OperatorPrincipal("op", "cli"))
    release_id, _ = release_flow.submit(inst_runtime.engine, op_ctx, load("professional_programme_example.yaml"))
    login(client, "learner@example.org")
    assert client.get("/api/inst/releases").status_code == 403
    assert client.post(f"/api/inst/releases/{release_id}/approve", json={}, headers=ORIGIN).status_code == 403
