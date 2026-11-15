"""Real HTTP/PostgreSQL launch readiness, explicit approval and activation."""
import dataclasses

import pytest

from .test_api_s4 import ORIGIN, login
from .test_authz_context import member
from .test_studio import body, client, draft  # noqa: F401

pytestmark = pytest.mark.pg_integration
QUOTAS = {"learner_daily_tokens": 10000, "org_monthly_cost": 10, "concurrent_turns": 1}


def setup_cohort(api):
    saved = draft(api, body())
    plan = api.post(f"/api/inst/studio/drafts/{saved['id']}/preview", headers=ORIGIN).json()
    release = api.post(f"/api/inst/studio/drafts/{saved['id']}/submit",
                       json={"revision": saved["revision"], "plan_hash": plan["plan_hash"]}, headers=ORIGIN).json()["release_id"]
    assert api.post(f"/api/inst/releases/{release}/approve", json={}, headers=ORIGIN).status_code == 200
    assert api.post(f"/api/inst/releases/{release}/apply", headers=ORIGIN).status_code == 200
    return plan["cohort_key"]


def test_status_and_demo_approval_are_explicit_and_secret_free(client, inst_runtime):  # noqa: F811
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    response = client.get("/api/inst/studio/tutor")
    assert response.status_code == 200, response.text
    assert response.json()["approved"] is False
    assert response.json()["local_demo_supported"] is False
    assert "credential_ref" not in response.text and "AVEN_TEST_ROUTE_KEY" not in response.text
    assert client.post("/api/inst/studio/tutor/approve-demo", json={"confirmed": True, "quotas": QUOTAS}, headers=ORIGIN).status_code == 403


def test_owner_can_confirm_demo_then_activate_only_after_all_declarations(client, inst_runtime):  # noqa: F811
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    inst_runtime.settings = dataclasses.replace(inst_runtime.settings, local=True,
                                                local_demo_tutor=True, institutional_turns_enabled=True)
    key = setup_cohort(client)
    path = f"/api/inst/runs/{key}"
    assert client.get(path + "/readiness").json()["can_activate"] is False
    approval = client.post("/api/inst/studio/tutor/approve-demo", json={"confirmed": True, "quotas": QUOTAS}, headers=ORIGIN)
    assert approval.status_code == 200, approval.text
    assert approval.json()["approved"] is True
    assert client.post(path + "/activate", json={}, headers=ORIGIN).status_code == 409
    for fact, value in {"roster_source": "Synthetic demo list", "success_criteria": "Test a tutor response",
                        "contract_signed": "Local demo only, not a production contract"}.items():
        assert client.post("/api/inst/facts", json={"fact_key": fact, "value": value}, headers=ORIGIN).status_code == 204
    ready = client.get(path + "/readiness").json()
    assert ready["missing_facts"] == [] and ready["tutor_ready"] and ready["can_activate"]
    activated = client.post(path + "/activate", json={}, headers=ORIGIN)
    assert activated.status_code == 200 and activated.json()["status"] == "active"


def test_changed_route_invalidates_approval_and_arbitrary_fact_cannot_bypass_it(client, inst_runtime):  # noqa: F811
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    inst_runtime.settings = dataclasses.replace(inst_runtime.settings, local=True,
                                                local_demo_tutor=True, institutional_turns_enabled=True)
    setup_cohort(client)
    assert client.post("/api/inst/studio/tutor/approve-demo", json={"confirmed": True, "quotas": QUOTAS}, headers=ORIGIN).status_code == 200
    inst_runtime.settings = dataclasses.replace(inst_runtime.settings, llm_routes=(
        inst_runtime.settings.llm_routes[0].model_copy(update={"model": "different-model"}),
        *inst_runtime.settings.llm_routes[1:],
    ))
    assert client.get("/api/inst/studio/tutor").json()["approved"] is False
    assert client.post("/api/inst/facts", json={"fact_key": "llm_routes_approved", "value": "yes"}, headers=ORIGIN).status_code == 422


def test_learner_cannot_approve_routes_or_activate_cohorts(client, inst_runtime):  # noqa: F811
    member(inst_runtime, "learner")
    login(client, "learner@example.org")
    assert client.get("/api/inst/studio/tutor").status_code == 403
    assert client.post("/api/inst/studio/tutor/approve-demo", json={"confirmed": True, "quotas": QUOTAS}, headers=ORIGIN).status_code == 403
    assert client.post("/api/inst/runs/unknown/activate", json={}, headers=ORIGIN).status_code == 403


def test_production_approval_rejects_demo_metadata_and_invalid_limits(client, inst_runtime):  # noqa: F811
    member(inst_runtime, "owner")
    login(client, "owner@example.org")
    inst_runtime.settings = dataclasses.replace(inst_runtime.settings, institutional_turns_enabled=True,
        llm_routes=(inst_runtime.settings.llm_routes[0].model_copy(update={"region": "unverified-local-demo"}),))
    assert client.get("/api/inst/studio/tutor").json()["can_approve"] is False
    assert client.post("/api/inst/studio/tutor/approve", json={"confirmed": True, "quotas": QUOTAS}, headers=ORIGIN).status_code == 422
    inst_runtime.settings = dataclasses.replace(inst_runtime.settings, local=True, local_demo_tutor=True)
    for payload in ({"confirmed": "yes", "quotas": QUOTAS},
                    {"confirmed": True, "quotas": {**QUOTAS, "concurrent_turns": True}},
                    {"confirmed": True, "quotas": {**QUOTAS, "org_monthly_cost": 0}},
                    {"confirmed": True, "quotas": {**QUOTAS, "learner_daily_tokens": -1}}):
        assert client.post("/api/inst/studio/tutor/approve-demo", json=payload, headers=ORIGIN).status_code == 422
