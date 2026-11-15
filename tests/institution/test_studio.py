"""The owner studio over HTTP uses real PostgreSQL and the release engine."""
from copy import deepcopy

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from .test_api_s4 import ORIGIN, login
from .test_authz_context import member

pytestmark = pytest.mark.pg_integration


@pytest.fixture
def client(inst_runtime):
    from deeptutor.api.institution_setup import configure_app
    from deeptutor.api.routers.auth import install_external_authenticator

    app = FastAPI()
    configure_app(app)
    try:
        with TestClient(app, base_url="https://testserver") as api:
            yield api
    finally:
        install_external_authenticator(None, None)


def body():
    return {
        "organization": {"display_name": "\u0935\u093f\u0926\u094d\u092f\u093e Institute", "category": "training_provider"},
        "programme": {"title": "Data foundations", "key": "", "existing_key": "",
                      "sessions": [{"key": "", "title": "Introduction", "activity": "concept"}]},
        "cohort": {"label": "January intake", "key": "", "starts_on": "2027-01-01", "ends_on": "2027-03-01"},
        "facts": {"age_policy": "adult_only", "content_rights_attested_by": "Owner's explicit attestation"},
    }


def draft(client, payload=None):
    response = client.post("/api/inst/studio/drafts", json={"body": payload or body()}, headers=ORIGIN)
    assert response.status_code == 201, response.text
    return response.json()


def test_owner_can_draft_preview_approve_and_apply_without_cli(client, inst_runtime):
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    original = client.get("/api/inst/org").json()["display_name"]
    saved = draft(client)
    assert saved["revision"] == 1 and saved["body"]["cohort"]["key"]
    preview = client.post(f"/api/inst/studio/drafts/{saved['id']}/preview", headers=ORIGIN)
    assert preview.status_code == 200, preview.text
    plan = preview.json()
    assert any(c["kind"] == "run" for c in plan["changes"])
    assert client.get("/api/inst/org").json()["display_name"] == original
    assert client.get("/api/inst/programmes").json() == []
    result = client.post(f"/api/inst/studio/drafts/{saved['id']}/submit",
                         json={"revision": 1, "plan_hash": plan["plan_hash"]}, headers=ORIGIN)
    assert result.status_code == 200, result.text
    release = result.json()["release_id"]
    assert result.json()["status"] == "pending_approval"
    retry = client.post(f"/api/inst/studio/drafts/{saved['id']}/submit",
                        json={"revision": 1, "plan_hash": plan["plan_hash"]}, headers=ORIGIN)
    assert retry.json()["release_id"] == release
    assert client.post(f"/api/inst/releases/{release}/apply", headers=ORIGIN).status_code == 409
    assert client.post(f"/api/inst/releases/{release}/approve", json={}, headers=ORIGIN).status_code == 200
    applied = client.post(f"/api/inst/releases/{release}/apply", headers=ORIGIN)
    assert applied.status_code == 200 and applied.json()["status"] == "complete", applied.text
    assert client.get("/api/inst/org").json()["display_name"] == body()["organization"]["display_name"]
    programmes = client.get("/api/inst/programmes").json()
    assert len(programmes) == 1 and programmes[0]["title"] == "Data foundations"
    assert client.get(f"/api/inst/runs/{plan['cohort_key']}").status_code == 200
    assert client.post(f"/api/inst/releases/{release}/apply", headers=ORIGIN).json()["status"] == "complete"


def test_draft_revisions_ownership_and_preview_validation(client, inst_runtime):
    member(inst_runtime, "owner")
    member(inst_runtime, "admin")
    login(client, "owner@example.org")
    saved = draft(client, {"organization": {"display_name": "Incomplete"}})
    endpoint = f"/api/inst/studio/drafts/{saved['id']}"
    assert client.post(endpoint + "/preview", headers=ORIGIN).status_code == 422
    changed = client.put(endpoint, json={"revision": 1, "body": body()}, headers=ORIGIN)
    assert changed.status_code == 200 and changed.json()["revision"] == 2
    assert client.put(endpoint, json={"revision": 1, "body": body()}, headers=ORIGIN).status_code == 409
    assert client.post(endpoint + "/submit", json={"revision": 2, "plan_hash": "old"}, headers=ORIGIN).status_code == 409
    login(client, "admin@example.org")
    assert client.get(endpoint).status_code == 404
    assert client.get("/api/inst/studio").json()["drafts"] == []


def test_advisor_and_learner_cannot_author_or_apply(client, inst_runtime):
    member(inst_runtime, "advisor")
    member(inst_runtime, "learner")
    for role in ("advisor", "learner"):
        login(client, f"{role}@example.org")
        assert client.post("/api/inst/studio/drafts", json={"body": body()}, headers=ORIGIN).status_code == 403
        assert client.post("/api/inst/releases/unknown/apply", headers=ORIGIN).status_code == 403


def test_dates_and_policy_must_be_explicit_before_preview(client, inst_runtime):
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    for change in ("dates", "age", "rights"):
        payload = deepcopy(body())
        if change == "dates":
            payload["cohort"]["ends_on"] = "2026-01-01"
        else:
            payload["facts"]["age_policy" if change == "age" else "content_rights_attested_by"] = ""
        saved = draft(client, payload)
        assert client.post(f"/api/inst/studio/drafts/{saved['id']}/preview", headers=ORIGIN).status_code == 422


def test_preview_hash_binds_values_and_submitted_drafts_cannot_be_edited(client, inst_runtime):
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    saved = draft(client)
    endpoint = f"/api/inst/studio/drafts/{saved['id']}"
    original_hash = client.post(endpoint + "/preview", headers=ORIGIN).json()["plan_hash"]
    changed = deepcopy(saved["body"])
    changed["programme"]["title"] = "A different curriculum title"
    assert client.put(endpoint, json={"revision": 1, "body": changed}, headers=ORIGIN).status_code == 200
    assert client.post(endpoint + "/submit", json={"revision": 2, "plan_hash": original_hash}, headers=ORIGIN).status_code == 409
    fresh = client.post(endpoint + "/preview", headers=ORIGIN).json()
    assert fresh["plan_hash"] != original_hash
    result = client.post(endpoint + "/submit", json={"revision": 2, "plan_hash": fresh["plan_hash"]}, headers=ORIGIN)
    assert result.status_code == 200
    assert client.put(endpoint, json={"revision": 2, "body": changed}, headers=ORIGIN).status_code == 409


def test_another_cohort_can_use_an_existing_published_programme(client, inst_runtime):
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    first = draft(client)
    plan = client.post(f"/api/inst/studio/drafts/{first['id']}/preview", headers=ORIGIN).json()
    release = client.post(f"/api/inst/studio/drafts/{first['id']}/submit",
                          json={"revision": 1, "plan_hash": plan["plan_hash"]}, headers=ORIGIN).json()["release_id"]
    client.post(f"/api/inst/releases/{release}/approve", json={}, headers=ORIGIN)
    assert client.post(f"/api/inst/releases/{release}/apply", headers=ORIGIN).status_code == 200
    second_body = body()
    second_body["programme"] = {"existing_key": plan["programme_key"]}
    second_body["cohort"]["label"] = "Second intake"
    second = draft(client, second_body)
    response = client.post(f"/api/inst/studio/drafts/{second['id']}/preview", headers=ORIGIN)
    assert response.status_code == 200, response.text
    assert not any(c["kind"] == "definition" for c in response.json()["changes"])
    assert response.json()["programme_key"] == plan["programme_key"]


def test_session_keys_remain_unique_after_removing_and_adding_a_session(client, inst_runtime):
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    payload = body()
    payload["programme"]["sessions"].append({"title": "Second session", "key": "", "activity": "reading"})
    first = draft(client, payload)
    changed = deepcopy(first["body"])
    changed["programme"]["sessions"] = [changed["programme"]["sessions"][1],
                                         {"title": "New session", "key": "", "activity": "concept"}]
    updated = client.put(f"/api/inst/studio/drafts/{first['id']}",
                         json={"revision": 1, "body": changed}, headers=ORIGIN)
    keys = [s["key"] for s in updated.json()["body"]["programme"]["sessions"]]
    assert len(set(keys)) == 2


def test_studio_exposes_configured_roster_headers_for_direct_student_entry(client, inst_runtime):
    from deeptutor.institution.context import OperatorPrincipal, TenantContext
    from deeptutor.institution.db import unit_of_work
    from deeptutor.institution.org import OrganizationRepository

    member(inst_runtime, "owner")
    columns = {"email": "Email Address", "given_name": "Student Name", "adult_confirmed": "Adult Consent"}
    with unit_of_work(inst_runtime.engine) as conn:
        OrganizationRepository(conn).update_settings(
            TenantContext(inst_runtime.tenant_id, OperatorPrincipal("test", "test")),
            {"policy": {"roster": {"columns": columns}}},
        )
    login(client, "owner@example.org")
    response = client.get("/api/inst/studio")
    assert response.status_code == 200
    assert response.json()["roster_columns"] == columns
