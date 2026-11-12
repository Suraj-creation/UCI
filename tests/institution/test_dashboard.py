"""S8 backend read models (sub-draft F §F4, §F7, §F10, §F15 item 4)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa

from deeptutor.institution.context import SystemPrincipal, TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.education import enroll
from deeptutor.institution.ids import new_id

from .test_api_s4 import ORIGIN, client, login  # noqa: F401  (fixture)
from .test_authz_context import assign, member
from .test_roster import run_id, setup_programme

pytestmark = pytest.mark.pg_integration


@pytest.fixture
def cohort(client, inst_runtime):  # noqa: F811
    rt = inst_runtime
    setup_programme(rt)
    _, learner = member(rt, "learner")
    _, instructor = member(rt, "instructor")
    member(rt, "advisor")
    run = run_id(rt, "cohort-01")
    assign(rt, instructor, run)
    past = datetime.now(UTC) - timedelta(days=1)
    with unit_of_work(rt.engine) as conn:
        enroll(conn, TenantContext(rt.tenant_id, SystemPrincipal("t")), run, learner)
        s01 = conn.execute(sa.select(T.definition_node.c.id).where(T.definition_node.c.key == "s01")).scalar_one()
        conn.execute(T.run_schedule.update().where(T.run_schedule.c.node_id == s01).values(release_at=past))
        rid, vid = new_id(), new_id()
        conn.execute(T.resource.insert().values(id=rid, tenant_id=rt.tenant_id, key="lab-sheet", kind="lab_template",
                                                title="Lab sheet", rights_basis="owned", rights_attested_by="t",
                                                rights_attested_at=past))
        from deeptutor.institution import content

        info = content.get_store().put(rt.tenant_id, b"lab instructions", media_type="text/plain")
        conn.execute(T.resource_version.insert().values(
            id=vid, tenant_id=rt.tenant_id, resource_id=rid, version=1, object_key=info.key, content_hash="x",
            media_type="text/plain", processing_status="stored"))
        conn.execute(T.resource_binding.insert().values(id=new_id(), tenant_id=rt.tenant_id, resource_version_id=vid,
                                                        target_type="node", target_id=s01, effective_from=past))
    return {"rt": rt, "learner": learner, "instructor": instructor, "version": vid}


def test_me_lists_run_contexts_and_permissions(client, cohort) -> None:  # noqa: F811
    login(client, "learner@example.org")
    me = client.get("/api/inst/me").json()
    entries = [c for c in me["contexts"] if c["zone"] == "institutional"]
    assert entries == [{"zone": "institutional", "membership_id": cohort["learner"], "role_key": "learner",
                        "status": "active", "org_display_name": "Tenant A", "run_key": "cohort-01",
                        "run_label": "Cohort 01"}]
    assert "evidence.submit.self" in me["permissions"][cohort["learner"]]
    opened = client.post("/api/inst/contexts", json={"membership_id": cohort["learner"], "run_key": "cohort-01"},
                         headers=ORIGIN)
    assert opened.status_code == 200
    refused = client.post("/api/inst/contexts", json={"membership_id": cohort["learner"], "run_key": "cohort-02"},
                          headers=ORIGIN)
    assert refused.status_code == 403


def test_dashboard_is_shaped_by_role(client, cohort) -> None:  # noqa: F811
    login(client, "owner@example.org")
    owner = client.get("/api/inst/dashboard").json()
    assert {r["key"] for r in owner["runs"]} == {"cohort-01", "cohort-02"}
    assert "usage" in owner and "programmes" in owner and "readiness_missing" in owner
    assert owner["runs"][0]["learners_active"] == 1
    login(client, "instructor@example.org")
    instructor = client.get("/api/inst/dashboard").json()
    assert [r["key"] for r in instructor["runs"]] == ["cohort-01"]
    assert "usage" not in instructor and "programmes" not in instructor
    login(client, "advisor@example.org")
    advisor = client.get("/api/inst/dashboard").json()
    assert "programmes" in advisor and "usage" not in advisor
    login(client, "learner@example.org")
    assert client.get("/api/inst/dashboard").status_code == 403


def test_programme_summary_facts_and_their_permissions(client, cohort) -> None:  # noqa: F811
    login(client, "advisor@example.org")
    detail = client.get("/api/inst/programmes/example-launchpad").json()
    assert detail["current_version"] == 1 and any(n["bindings"] for n in detail["nodes"])
    assert client.get("/api/inst/runs/cohort-01/summary").json()["learners_active"] == 1
    facts = {f["fact_key"]: f for f in client.get("/api/inst/facts").json()}
    assert facts["roster_source"]["value"] == "lms_csv_export" and facts["contract_signed"]["value"] is None
    login(client, "instructor@example.org")
    assert client.get("/api/inst/programmes/example-launchpad").status_code == 403
    assert client.get("/api/inst/runs/cohort-01/summary").status_code == 200
    assert client.get("/api/inst/runs/cohort-02/summary").status_code == 404


def test_learner_materials_and_download_follow_release_and_enrollment(client, cohort) -> None:  # noqa: F811
    login(client, "learner@example.org")
    items = client.get("/api/inst/runs/cohort-01/nodes/s01/materials").json()
    assert [i["title"] for i in items] == ["Lab sheet"] and items[0]["download"]
    assert client.get(items[0]["download"]).content == b"lab instructions"
    assert client.get("/api/inst/runs/cohort-01/nodes/s03/materials").status_code == 404  # not released
    member(cohort["rt"], "learner", email="outsider@example.org")
    login(client, "outsider@example.org")
    assert client.get(f"/api/inst/resources/{cohort['version']}/content").status_code == 404


def test_file_mailer_is_localhost_only() -> None:
    from deeptutor.institution.errors import InstitutionConfigError
    from deeptutor.institution.settings import MailSettings

    assert MailSettings.from_raw({"provider": "file", "directory": "/tmp/x"}, local=True).provider == "file"
    with pytest.raises(InstitutionConfigError):
        MailSettings.from_raw({"provider": "file", "directory": "/tmp/x"}, local=False)
