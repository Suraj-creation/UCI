"""Owning a session never substitutes for matching its supplied cohort context."""
import pytest
import sqlalchemy as sa

from deeptutor.institution.context import SystemPrincipal, TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.education import enroll
from deeptutor.institution.ids import new_id

from .test_api_s4 import ORIGIN
from .test_api_s4 import client as client_fixture
from .test_tutor import ask, events, open_cohort
from .test_tutor import tutor_env as tutor_env_fixture

client = client_fixture
tutor_env = tutor_env_fixture
pytestmark = pytest.mark.pg_integration


@pytest.mark.parametrize("method", ["post", "delete"])
def test_share_requires_exact_session_context(client, tutor_env, method):
    rt = tutor_env["rt"]
    first_ref = open_cohort(client, tutor_env)
    response = ask(client, first_ref)
    assert response.status_code == 200, response.text
    session_id = events(response)[0][1]["session_id"]
    second_run = new_id()
    with unit_of_work(rt.engine) as conn:
        original = conn.execute(T.run.select().where(T.run.c.id == tutor_env["run"])).mappings().one()
        conn.execute(T.run.insert().values(id=second_run, tenant_id=rt.tenant_id, key="other-cohort",
                     definition_version_id=original["definition_version_id"], period_id=original["period_id"],
                     display_label="Other cohort", status="active"))
        enroll(conn, TenantContext(rt.tenant_id, SystemPrincipal("test")), second_run, tutor_env["learner"])
    second = client.post("/api/inst/contexts", json={"membership_id": tutor_env["learner"], "run_id": second_run}, headers=ORIGIN)
    assert second.status_code == 200, second.text
    second_ref = second.json()["context_ref_id"]
    endpoint = f"/api/inst/conversations/{session_id}/share"
    if method == "delete":
        assert client.post(endpoint, headers={**ORIGIN, "X-AVEN-Context": first_ref}).status_code == 201
    denied = getattr(client, method)(endpoint, headers={**ORIGIN, "X-AVEN-Context": second_ref})
    assert denied.status_code == 404, denied.text
    if method == "delete":
        with rt.engine.connect() as conn:
            assert conn.execute(sa.select(T.conversation_share.c.revoked_at)).scalar_one() is None
    else:
        assert client.post(endpoint, headers={**ORIGIN, "X-AVEN-Context": first_ref}).status_code == 201
