"""S6 over HTTP: roster routes, per-person operations, authorization and owner
protection (sub-draft D §D6, §D8, §D12 items 9–15)."""

from __future__ import annotations

import pytest
import sqlalchemy as sa

from deeptutor.institution.context import TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.departure import run_departure

from .test_api_s4 import ORIGIN, client, login  # noqa: F401  (fixture)
from .test_authz_context import assign, member
from .test_roster import csv, run_id, setup_programme

pytestmark = pytest.mark.pg_integration


def upload(client, data: bytes, default_run: str | None = None):  # noqa: F811
    form = {"default_run": default_run} if default_run else {}
    return client.post("/api/inst/roster-imports", files={"file": ("roster.csv", data, "text/csv")},
                       data=form, headers=ORIGIN)


def test_advisor_imports_commits_and_rolls_back_over_http(client, inst_runtime) -> None:  # noqa: F811
    rt = inst_runtime
    setup_programme(rt)
    member(rt, "advisor")
    login(client, "advisor@example.org")
    preview = upload(client, csv("ann@example.org,Ann,B,learner,cohort-01,,yes,",
                                 "tom@example.org,,,instructor,cohort-01,,,"))
    assert preview.status_code == 201, preview.text
    body = preview.json()
    assert body["counts"] == {"invite": 2}
    committed = client.post(f"/api/inst/roster-imports/{body['import_id']}/commit", headers=ORIGIN)
    assert committed.status_code == 200 and committed.json()["status"] == "committed"
    assert "outbound_ids" not in committed.json()
    plan = client.get(f"/api/inst/roster-imports/{body['import_id']}/rollback-plan").json()
    assert plan["applied"] is False and plan["counts"] == {"undone": 2}
    done = client.post(f"/api/inst/roster-imports/{body['import_id']}/rollback", headers=ORIGIN).json()
    assert done["counts"] == {"undone": 2}
    listed = client.get("/api/inst/roster-imports").json()
    assert listed[0]["status"] == "rolled_back"
    # audit detail never carries an email (D12-15)
    with rt.engine.connect() as conn:
        details = conn.execute(sa.select(T.audit_event.c.detail)).scalars().all()
    assert not any("@" in str(d) for d in details)


@pytest.mark.parametrize("role", ["learner", "instructor"])
def test_learners_and_instructors_cannot_import(client, inst_runtime, role) -> None:  # noqa: F811
    setup_programme(inst_runtime)
    member(inst_runtime, role)
    login(client, f"{role}@example.org")
    assert upload(client, csv("x@example.org,,,learner,cohort-01,,yes,")).status_code == 403


def test_instructor_sees_assigned_run_people_without_emails(client, inst_runtime) -> None:  # noqa: F811
    rt = inst_runtime
    setup_programme(rt)
    _, instructor = member(rt, "instructor")
    member(rt, "learner")
    assign(rt, instructor, run_id(rt, "cohort-01"))
    login(client, "owner@example.org")
    enrolled = client.post("/api/inst/runs/cohort-01/enrollments", json={"membership_id": _membership(rt, "learner@example.org")},
                           headers=ORIGIN)
    assert enrolled.status_code == 201
    login(client, "instructor@example.org")
    people = client.get("/api/inst/runs/cohort-01/people").json()
    assert {p["role_key"] for p in people} == {"learner", "instructor"}
    assert all("email" not in p for p in people)
    assert client.get("/api/inst/runs/cohort-02/people").status_code == 404  # not assigned
    assert client.get("/api/inst/people").status_code in {403, 404}  # no tenant-wide list


def _membership(rt, email: str, role: str = "learner") -> str:
    with rt.engine.connect() as conn:
        return conn.execute(sa.select(T.membership.c.id).join(T.person, T.person.c.id == T.membership.c.person_id)
                            .where(T.person.c.primary_email == email, T.membership.c.role_key == role)).scalar_one()


def test_withdraw_and_end_take_effect_next_request(client, inst_runtime) -> None:  # noqa: F811
    rt = inst_runtime
    setup_programme(rt)
    member(rt, "advisor")
    member(rt, "learner")
    learner = _membership(rt, "learner@example.org")
    login(client, "advisor@example.org")
    enrollment_id = client.post("/api/inst/runs/cohort-01/enrollments", json={"membership_id": learner},
                                headers=ORIGIN).json()["enrollment_id"]
    login(client, "learner@example.org")
    opened = client.post("/api/inst/contexts", json={"membership_id": learner, "run_id": run_id(rt, "cohort-01")},
                         headers=ORIGIN)
    assert opened.status_code == 200, opened.text
    login(client, "advisor@example.org")
    bad = client.post(f"/api/inst/enrollments/{enrollment_id}/withdraw", json={"reason_code": "because"}, headers=ORIGIN)
    assert bad.status_code == 422
    assert client.post(f"/api/inst/enrollments/{enrollment_id}/withdraw", json={"reason_code": "left_programme"},
                       headers=ORIGIN).status_code == 204
    login(client, "learner@example.org")
    refused = client.post("/api/inst/contexts", json={"membership_id": learner, "run_id": run_id(rt, "cohort-01")},
                          headers=ORIGIN)
    assert refused.status_code == 403
    # the lead (advisor) ends the learner's membership: CUJ 9 trigger
    login(client, "advisor@example.org")
    ended = client.post(f"/api/inst/members/{learner}/end", json={"reason_code": "left_programme"}, headers=ORIGIN)
    assert ended.status_code == 200, ended.text
    departure_id = ended.json()["departure_id"]
    with rt.engine.connect() as conn:
        row = conn.execute(T.departure.select().where(T.departure.c.id == departure_id)).mappings().one()
    assert row["status"] == "pending"
    assert run_departure(rt.engine, rt.tenant_id, departure_id) == "exported"  # S7 exporter (E14)
    assert run_departure(rt.engine, rt.tenant_id, departure_id) == "exported"  # idempotent
    with rt.engine.connect() as conn:
        assert conn.execute(sa.select(T.departure.c.status).where(T.departure.c.id == departure_id)).scalar_one() \
            == "exported"


def test_transfer_keeps_pending_and_refuses_closed_runs(client, inst_runtime) -> None:  # noqa: F811
    rt = inst_runtime
    setup_programme(rt)
    member(rt, "advisor")
    login(client, "advisor@example.org")
    body = upload(client, csv("p@example.org,,,learner,cohort-01,,yes,")).json()
    client.post(f"/api/inst/roster-imports/{body['import_id']}/commit", headers=ORIGIN)
    learner = _membership(rt, "p@example.org")
    with rt.engine.connect() as conn:
        enrollment_id = conn.execute(sa.select(T.enrollment.c.id).where(T.enrollment.c.membership_id == learner)).scalar_one()
    moved = client.post(f"/api/inst/enrollments/{enrollment_id}/transfer", json={"to_run": "cohort-02"}, headers=ORIGIN)
    assert moved.status_code == 201
    with rt.engine.connect() as conn:
        rows = dict(conn.execute(sa.select(T.run.c.key, T.enrollment.c.status).join(T.run, T.run.c.id == T.enrollment.c.run_id)
                                 .where(T.enrollment.c.membership_id == learner)).all())
    assert rows == {"cohort-01": "transferred", "cohort-02": "pending"}
    with unit_of_work(rt.engine) as conn:
        conn.execute(T.run.update().where(T.run.c.key == "cohort-01").values(status="closed"))
    back = client.post(f"/api/inst/enrollments/{moved.json()['enrollment_id']}/transfer", json={"to_run": "cohort-01"},
                       headers=ORIGIN)
    assert back.status_code == 409


def test_owner_protection(client, inst_runtime) -> None:  # noqa: F811
    rt = inst_runtime
    setup_programme(rt)  # owner@example.org is the only owner
    member(rt, "admin")
    owner = _membership(rt, "owner@example.org", "owner")
    admin = _membership(rt, "admin@example.org", "admin")
    login(client, "admin@example.org")
    refused = client.post(f"/api/inst/members/{owner}/end", json={"reason_code": "administrative"}, headers=ORIGIN)
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "membership.protected"
    self_end = client.post(f"/api/inst/members/{admin}/end", json={"reason_code": "administrative"}, headers=ORIGIN)
    assert self_end.status_code == 409
    login(client, "owner@example.org")
    last = client.post(f"/api/inst/members/{owner}/end", json={"reason_code": "administrative"}, headers=ORIGIN)
    assert last.status_code == 409  # cannot end oneself, and the last owner stays
    assert client.post(f"/api/inst/members/{admin}/end", json={"reason_code": "administrative"},
                       headers=ORIGIN).status_code == 200


def test_assign_and_unassign_instructor(client, inst_runtime) -> None:  # noqa: F811
    rt = inst_runtime
    setup_programme(rt)
    member(rt, "advisor")
    _, instructor = member(rt, "instructor")
    login(client, "advisor@example.org")
    first = client.post("/api/inst/runs/cohort-01/assignments", json={"membership_id": instructor}, headers=ORIGIN)
    second = client.post("/api/inst/runs/cohort-01/assignments", json={"membership_id": instructor}, headers=ORIGIN)
    assert first.json() == second.json()  # idempotent
    login(client, "instructor@example.org")
    assert client.get("/api/inst/runs/cohort-01/people").status_code == 200
    login(client, "advisor@example.org")
    assert client.delete(f"/api/inst/assignments/{first.json()['assignment_id']}", headers=ORIGIN).status_code == 204
    login(client, "instructor@example.org")
    assert client.get("/api/inst/runs/cohort-01/people").status_code == 404


def test_cross_tenant_run_is_not_found(client, inst_runtime, two_tenants) -> None:  # noqa: F811
    rt = inst_runtime
    setup_programme(rt)
    other = TenantContext(two_tenants["b"], None)
    with unit_of_work(rt.engine) as conn:
        b_runs = conn.execute(sa.select(sa.func.count()).select_from(T.run).where(T.run.c.tenant_id == other.tenant_id)).scalar_one()
    assert b_runs == 0
    login(client, "owner@example.org")
    assert client.post("/api/inst/runs/cohort-99/enrollments", json={"membership_id": "x" * 26},
                       headers=ORIGIN).status_code == 404
