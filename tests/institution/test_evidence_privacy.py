"""S7 submissions, evidence, sharing, break-glass, departure export
(sub-draft E §E7, §E8, §E14, §E16 items 4, 5, 7, 8, 14)."""

from __future__ import annotations

import base64
import json

import psycopg
import pytest
import sqlalchemy as sa

from deeptutor.institution import departure, evidence
from deeptutor.institution.context import PersonPrincipal, TenantContext
from deeptutor.institution.db import tables as T
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import InstitutionError

from .conftest import as_sqlalchemy_url  # noqa: F401
from .test_api_s4 import ORIGIN, client, login  # noqa: F401  (fixture)
from .test_authz_context import assign, member
from .test_tutor import ask, events, open_cohort, set_policy, tutor_env  # noqa: F401  (fixture)

pytestmark = pytest.mark.pg_integration

RUBRIC = {"criteria": [{"code": "accuracy", "title": "Accuracy", "bands": {
    "not_yet": "Wrong", "developing": "Partly", "meets": "Correct", "exceeds": "Insightful"}}]}


def stub_evaluator(prompt):
    stub_evaluator.prompts.append(prompt)
    return {"band": "meets", "criteria": {"accuracy": "meets", "bogus": "exceeds"},
            "feedback": "Clear explanation of settlement.", "route_id": "eval-stub", "model": "stub-evaluation"}


@pytest.fixture
def submissions(tutor_env, monkeypatch):  # noqa: F811
    rt = tutor_env["rt"]
    stub_evaluator.prompts = []
    monkeypatch.setattr(evidence, "EVALUATOR", [stub_evaluator])
    with unit_of_work(rt.engine) as conn:
        set_policy(conn, rt.tenant_id, submissions="formative_only")
        conn.execute(T.activity_slot.update().where(T.activity_slot.c.key == "s01-lab")
                     .values(settings={"rubric": RUBRIC}))
    return tutor_env


def submit(client, ctx_id, text="UPI settles in real time via NPCI."):  # noqa: F811
    return client.post("/api/inst/runs/cohort-01/nodes/s01/slots/s01-lab/submissions", json={"text": text},
                       headers={**ORIGIN, "X-AVEN-Context": ctx_id})


def evaluate_all(rt):
    with rt.engine.connect() as conn:
        rows = conn.execute(sa.select(T.work_submission.c.id, T.work_submission.c.person_id)).all()
    for submission_id, person_id in rows:
        evidence.evaluate_submission(rt.engine, TenantContext(rt.tenant_id, PersonPrincipal(person_id, "job")),
                                     submission_id)


def test_disabled_policy_refuses_and_no_chat_writes_evidence(client, tutor_env) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    ctx_id = open_cohort(client, tutor_env)
    events(ask(client, ctx_id))
    refused = submit(client, ctx_id)
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "submissions.disabled"
    with rt.engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(T.evidence)).scalar_one() == 0  # IP-D37


def test_submission_evaluation_writes_advisory_evidence_with_provenance(client, submissions) -> None:  # noqa: F811
    rt = submissions["rt"]
    ctx_id = open_cohort(client, submissions)
    created = submit(client, ctx_id)
    assert created.status_code == 201, created.text
    evaluate_all(rt)
    prompt = stub_evaluator.prompts[0]
    assert "learner@example.org" not in json.dumps(prompt) and "Asha" not in json.dumps(prompt)
    with rt.engine.connect() as conn:
        record = conn.execute(T.evidence.select()).mappings().one()
        feedback = conn.execute(sa.select(T.submission_feedback.c.text)).scalar_one()
        purposes = conn.execute(sa.select(T.llm_usage.c.purpose)).scalars().all()
    assert record["advisory"] is True and record["kind"] == "formative_feedback"
    assert record["result"] == {"band": "meets", "criteria": {"accuracy": "meets"}}  # unknown codes dropped
    assert record["route_id"] == "eval-stub" and record["evaluation_version"] == evidence.EVALUATION_VERSION
    assert record["resource_version_ids"]  # material bound at the time (C4)
    assert feedback == "Clear explanation of settlement." and purposes == ["evaluation"]
    mine = client.get("/api/inst/me/evidence", params={"run": "cohort-01"}).json()
    assert mine[0]["result"]["band"] == "meets"
    # re-running the job does nothing
    evaluate_all(rt)
    with rt.engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(T.evidence)).scalar_one() == 1


def test_evidence_is_append_only_for_the_app_role(submissions, migrated_db) -> None:
    urls, _ = migrated_db
    with psycopg.connect(urls["app"], autocommit=True) as conn:
        for statement in ("UPDATE evidence SET advisory = false", "DELETE FROM evidence",
                          "UPDATE llm_usage SET total_tokens = 0", "DELETE FROM inst_message"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute(statement)


def test_instructor_judges_by_superseding_and_staff_see_aggregates(client, submissions) -> None:  # noqa: F811
    rt = submissions["rt"]
    submit(client, open_cohort(client, submissions))
    evaluate_all(rt)
    with rt.engine.connect() as conn:
        evidence_id = conn.execute(sa.select(T.evidence.c.id)).scalar_one()
    _, instructor = member(rt, "instructor")
    assign(rt, instructor, submissions["run"])
    member(rt, "advisor")
    login(client, "instructor@example.org")
    view = client.get("/api/inst/runs/cohort-01/evidence").json()
    assert view["level"] == "learner" and len(view["records"]) == 1
    judged = client.post(f"/api/inst/evidence/{evidence_id}/judgements",
                         json={"band": "exceeds", "confirms": False, "comment": "Strong."}, headers=ORIGIN)
    assert judged.status_code == 201
    again = client.post(f"/api/inst/evidence/{evidence_id}/judgements", json={"band": "meets", "confirms": True},
                        headers=ORIGIN)
    assert again.status_code == 409 and again.json()["error"]["code"] == "evidence.superseded"
    latest = client.get("/api/inst/runs/cohort-01/evidence").json()["records"]
    assert [r["kind"] for r in latest] == ["instructor_judgement"]
    login(client, "advisor@example.org")
    assert client.get("/api/inst/runs/cohort-01/evidence").json()["level"] == "aggregate"  # default policy
    no_header = client.get("/api/inst/runs/cohort-01/evidence.csv")
    assert no_header.status_code == 403
    denied = client.get("/api/inst/runs/cohort-01/evidence.csv", headers={"X-AVEN-Request": "1"})
    assert denied.status_code == 403  # evidence_export is empty by default


def test_snapshot_share_and_instructor_relationship(client, tutor_env) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    ctx_id = open_cohort(client, tutor_env)
    session_id = events(ask(client, ctx_id))[0][1]["session_id"]
    shared = client.post(f"/api/inst/conversations/{session_id}/share", headers={**ORIGIN, "X-AVEN-Context": ctx_id})
    assert shared.status_code == 201
    events(ask(client, ctx_id, "A later private question", session_id=session_id))
    share_id = shared.json()["share_id"]
    _, instructor = member(rt, "instructor")
    login(client, "instructor@example.org")
    assert client.get(f"/api/inst/shared-conversations/{share_id}", headers={"X-AVEN-Request": "1"}).status_code == 404
    assign(rt, instructor, tutor_env["run"])
    read = client.get(f"/api/inst/shared-conversations/{share_id}", headers={"X-AVEN-Request": "1"}).json()
    assert [m["role"] for m in read["messages"]] == ["user", "assistant"]  # snapshot: later turn hidden
    assert "A later private question" not in json.dumps(read)
    login(client, "learner@example.org")
    client.delete(f"/api/inst/conversations/{session_id}/share", headers={**ORIGIN, "X-AVEN-Context": ctx_id})
    login(client, "instructor@example.org")
    assert client.get(f"/api/inst/shared-conversations/{share_id}", headers={"X-AVEN-Request": "1"}).status_code == 404


def test_break_glass_maker_checker_by_person(client, tutor_env) -> None:  # noqa: F811
    rt = tutor_env["rt"]
    ctx_id = open_cohort(client, tutor_env)
    session_id = events(ask(client, ctx_id))[0][1]["session_id"]
    owner_person = _person(rt, "owner@example.org")
    with unit_of_work(rt.engine) as conn:  # the owner also holds admin: one Person, two memberships
        from deeptutor.institution.identity.pg import MembershipRepository

        ctx = TenantContext(rt.tenant_id, PersonPrincipal(owner_person, "s"))
        repo = MembershipRepository(conn)
        repo.set_status(ctx, repo.create(ctx, owner_person, "admin"), "active")
    login(client, "owner@example.org")
    body = {"learner_membership_id": tutor_env["learner"], "run": "cohort-01", "reason_code": "safety",
            "reason": "A safety concern was reported by a peer.", "hours": 4}
    request_id = client.post("/api/inst/break-glass", json=body, headers=ORIGIN).json()["break_glass_id"]
    listed = client.get("/api/inst/break-glass").json()
    assert listed[0]["cannot_be_approved"] == "single_admin"
    self_approve = client.post(f"/api/inst/break-glass/{request_id}/approve", headers=ORIGIN)
    assert self_approve.status_code == 403
    member(rt, "admin", email="second@example.org")
    login(client, "second@example.org")
    assert client.post(f"/api/inst/break-glass/{request_id}/approve", headers=ORIGIN).json() == {"status": "approved"}
    assert client.get(f"/api/inst/break-glass/{request_id}/conversations",
                      headers={"X-AVEN-Request": "1"}).status_code == 404  # only the requester reads
    login(client, "owner@example.org")
    sessions = client.get(f"/api/inst/break-glass/{request_id}/conversations", headers={"X-AVEN-Request": "1"}).json()
    assert [s["session_id"] for s in sessions] == [session_id]
    read = client.get(f"/api/inst/break-glass/{request_id}/conversations/{session_id}",
                      headers={"X-AVEN-Request": "1"}).json()
    assert [m["role"] for m in read["messages"]] == ["user", "assistant"]
    with rt.engine.connect() as conn:
        notice = conn.execute(sa.select(T.outbound_email.c.purpose, T.outbound_email.c.recipient_email)
                              .where(T.outbound_email.c.purpose == "notice")).one()
        reads = conn.execute(sa.select(sa.func.count()).select_from(T.audit_event)
                             .where(T.audit_event.c.action == "conversation.read")).scalar_one()
    assert notice.recipient_email == "learner@example.org" and reads == 1
    login(client, "learner@example.org")
    mine = client.get("/api/inst/me/break-glass").json()
    assert mine[0]["status"] == "approved" and mine[0]["reason_code"] == "safety"
    with unit_of_work(rt.engine) as conn:  # expiry ends access
        conn.execute(T.break_glass.update().values(expires_at=sa.func.now() - sa.text("interval '1 minute'")))
    login(client, "owner@example.org")
    assert client.get(f"/api/inst/break-glass/{request_id}/conversations",
                      headers={"X-AVEN-Request": "1"}).status_code == 403


def _person(rt, email: str) -> str:
    with rt.engine.connect() as conn:
        return conn.execute(sa.select(T.person.c.id).where(T.person.c.primary_email == email)).scalar_one()


def test_departure_export_is_signed_and_lands_in_the_personal_store(client, submissions, tmp_path) -> None:  # noqa: F811
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    rt = submissions["rt"]
    ctx_id = open_cohort(client, submissions)
    events(ask(client, ctx_id))
    submit(client, ctx_id)
    evaluate_all(rt)
    login(client, "owner@example.org")
    ended = client.post(f"/api/inst/members/{submissions['learner']}/end", json={"reason_code": "left_programme"},
                        headers=ORIGIN).json()
    assert departure.run_departure(rt.engine, rt.tenant_id, ended["departure_id"]) == "exported"
    files = list((tmp_path / "personal-users").rglob("imports/institution/*.json"))
    assert len(files) == 1
    bundle = json.loads(files[0].read_text())
    payload = json.dumps(bundle["payload"], sort_keys=True, default=str).encode()
    key = client.get("/api/inst/export-keys").json()
    assert key["key_id"] == bundle["signature"]["key_id"]
    Ed25519PublicKey.from_public_bytes(base64.b64decode(key["public_key"])).verify(
        base64.b64decode(bundle["signature"]["value"]), payload)
    body = bundle["payload"]
    assert body["source"]["tenant_key"] == "tenant-a" and len(body["evidence"]) == 1
    assert body["conversations"][0]["messages"][0]["role"] == "user"
    assert departure.run_departure(rt.engine, rt.tenant_id, ended["departure_id"]) == "exported"
    assert len(list((tmp_path / "personal-users").rglob("imports/institution/*.json"))) == 1  # idempotent


def test_invalid_model_output_leaves_submission_pending(client, submissions, monkeypatch) -> None:  # noqa: F811
    rt = submissions["rt"]
    monkeypatch.setattr(evidence, "EVALUATOR", [lambda prompt: {"band": "excellent", "feedback": "x"}])
    submit(client, open_cohort(client, submissions))
    with pytest.raises(InstitutionError):
        evaluate_all(rt)
    with rt.engine.connect() as conn:
        assert conn.execute(sa.select(T.work_submission.c.status)).scalar_one() == "pending"
        assert conn.execute(sa.select(sa.func.count()).select_from(T.evidence)).scalar_one() == 0


def test_rubric_model_and_template_rubric_slots() -> None:
    from deeptutor.institution.config import load_template
    from deeptutor.institution.config.ops import Rubric

    assert Rubric.model_validate(RUBRIC).criteria[0].code == "accuracy"
    with pytest.raises(ValueError):
        Rubric.model_validate({"criteria": [{"code": "a", "title": "A", "bands": {"meets": "ok"}}]})
    assert load_template("professional-programme@1.1.0").rubric_slots == ("lab", "case")
    assert load_template("professional-programme@1.0.0").rubric_slots == ()
