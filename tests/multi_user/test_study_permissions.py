from dataclasses import replace

import pytest

from deeptutor.multi_user import grants, guardians, identity
from deeptutor.multi_user.entitlements import EntitlementError
from deeptutor.multi_user.study_permissions import KIND, PURPOSE, StudyConsent, StudyPermissions


@pytest.fixture
def family(mu_isolated_root):
    identity.save_user("root", "hash", role="admin")
    guardian = identity.save_user("guardian", "hash")["id"]
    learner = identity.save_user("student", "hash", preset="learner")["id"]
    link = guardians.authorize_guardian(guardian, learner, {"manage_restrictions"})
    grants.save_grant(learner, grants.learner_grant(learner))
    consent = StudyConsent(
        "test-consent", "r1", learner, "", link["id"], PURPOSE, "9-12", 300, "verified"
    )
    current = [consent]
    store = StudyPermissions(clock=lambda: 100, consent_reader=lambda *_: current[0])
    return store, current, guardian, learner


def test_approval_is_scoped_restartable_and_separate_from_permission(family):
    store, source, guardian, learner = family
    item = store.propose(learner, "", guardian, 200)
    assert store.current(learner, "", KIND) is None
    reopened = StudyPermissions(store.path, clock=lambda: 105, consent_reader=lambda *_: source[0])
    assert reopened.report(learner, "", learner)["permission"]["state"] == "proposed"
    with pytest.raises(EntitlementError, match="learner_required"):
        reopened.decide(learner, "", guardian, item.entitlement_id, 1, "accept")
    reopened.decide(learner, "", learner, item.entitlement_id, 1, "accept")
    assert store.current(learner, "", KIND).version == 2
    assert store.current(learner, "other", KIND) is None
    assert store.current(learner, "", "guided_check") is None
    with pytest.raises(EntitlementError, match="permission_changed"):
        store.decide(learner, "", learner, item.entitlement_id, 1, "stop")
    reopened.decide(learner, "", learner, item.entitlement_id, 2, "pause")
    assert store.current(learner, "", KIND) is None
    reopened.decide(learner, "", learner, item.entitlement_id, 3, "resume")
    reopened.decide(learner, "", guardian, item.entitlement_id, 4, "limit", expires_at=150)
    assert store.current(learner, "", KIND).expires_at == 150
    assert (
        StudyPermissions(
            store.path, clock=lambda: 150, consent_reader=lambda *_: source[0]
        ).current(learner, "", KIND)
        is None
    )
    reopened.decide(learner, "", guardian, item.entitlement_id, 5, "revoke")
    with pytest.raises(EntitlementError, match="permission_changed"):
        with store.use(learner, "", item.entitlement_id, 5):
            pytest.fail("revoked work was allowed to publish")
    with pytest.raises(EntitlementError, match="permission_changed"):
        store.propose(learner, "", guardian, 200)


@pytest.mark.parametrize(
    "change",
    [
        {"age_band": "unknown"},
        {"age_band": "16-17"},
        {"age_band": "6-8"},
        {"status": "disputed"},
        {"status": "withdrawn"},
        {"expires_at": 100},
        {"workspace": "different"},
        {"relationship": "new-link"},
        {"purpose": "share_with_teacher"},
    ],
)
def test_current_consent_and_age_policy_must_authorize_the_exact_work(family, change):
    store, source, guardian, learner = family
    item = store.propose(learner, "", guardian, 200)
    store.decide(learner, "", learner, item.entitlement_id, 1, "accept")
    source[0] = replace(source[0], **change)
    assert store.current(learner, "", KIND) is None
    assert store.report(learner, "", guardian)["reason"] == "consent_unavailable"


def test_unconfigured_policy_never_issues_and_new_relationship_never_revives(family):
    store, source, guardian, learner = family
    unconfigured = StudyPermissions(store.path, clock=lambda: 100)
    with pytest.raises(EntitlementError, match="policy_unavailable"):
        unconfigured.propose(learner, "", guardian, 200)
    assert not store.path.exists()
    item = store.propose(learner, "", guardian, 200)
    store.decide(learner, "", learner, item.entitlement_id, 1, "decline")
    assert store.current(learner, "", KIND) is None
    item = store.propose(learner, "", guardian, 200, item.entitlement_id, 2)
    store.decide(learner, "", learner, item.entitlement_id, 1, "accept")
    guardians.revoke_relationships_for_user(guardian, reason="test")
    new = guardians.authorize_guardian(guardian, learner, {"manage_restrictions"})
    source[0] = replace(source[0], relationship=new["id"])
    assert store.current(learner, "", KIND) is None
    assert not store.report(learner, "", guardian)["permission"]


def test_native_guardian_and_learner_http_journey(family, mu_isolated_root, monkeypatch, as_user):
    from types import SimpleNamespace

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from deeptutor.api.routers import auth as auth_router
    from deeptutor.api.routers import study_permissions
    from deeptutor.app import learning_offers
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.services import auth
    from deeptutor.services.path_service import get_path_service
    from deeptutor.services.practice.storage import PracticeStore
    from deeptutor.services.session.sqlite_store import SQLiteSessionStore
    from deeptutor.services.workspace.context import workspace_context
    from tests.api.test_practice import seed

    store, source, guardian, learner = family
    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth_router, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "POCKETBASE_ENABLED", False)
    monkeypatch.setattr(auth, "AUTH_SECRET", "isolated-study-permission-test")
    adult = {"Authorization": "Bearer " + auth.create_token("guardian", user_id=guardian)}
    student = {"Authorization": "Bearer " + auth.create_token("student", user_id=learner)}
    now = [100]
    source[0] = replace(source[0], expires_at=200000)

    def service():
        app = FastAPI()
        permissions = StudyPermissions(
            store.path, clock=lambda: now[0], consent_reader=lambda *_: source[0]
        )
        access = NativeResponsibilityAccess(entitlements_enabled=True, entitlements=permissions)
        app.state.application_container = SimpleNamespace(
            responsibility_access=access,
            study_permissions=permissions,
            learning_offers=learning_offers.LearningOfferService(
                mu_isolated_root, access, clock=lambda: now[0]
            ),
        )
        app.include_router(study_permissions.router)
        return TestClient(app)

    client = service()
    me = "/api/study-permissions/me"
    target = "/api/study-permissions/learners/" + learner
    with as_user(learner, username="student"), workspace_context(""):
        path = get_path_service().get_chat_history_db()
        session = SQLiteSessionStore(path)
        seed(session, source="deep_question")
        with PracticeStore(path).connect() as db:
            db.execute("UPDATE practice_review_state SET due_at=10, first_wrong_at=5")
    assert client.get(me).status_code == 401
    from time import time

    from jose import jwt

    for claims in (
        {"sub": "guardian", "role": "user", "exp": time() + 60},
        {"sub": "guardian", "role": "user", "uid": guardian},
        {"sub": "guardian", "role": "user", "uid": learner, "exp": time() + 60},
    ):
        credential = jwt.encode(claims, auth.AUTH_SECRET, algorithm=auth._ALGORITHM)
        assert client.post(
            target, headers={"Authorization": "Bearer " + credential}, json={"expires_at": 200}
        ).status_code in (401, 403)
    proposed = client.post(target, headers=adult, json={"expires_at": 180000})
    assert proposed.status_code == 200, proposed.text
    permission_id = proposed.json()["permission"]["entitlement_id"]
    revision = {"permission_id": permission_id, "version": 1}
    assert client.get(me, headers=student).json()["permission"]["state"] == "proposed"

    def check(request_id="check-synthetic-0001"):
        return {**revision, "request_id": request_id}

    assert client.post(me + "/check", headers=student, json=check()).status_code in (403, 409)
    assert (
        client.post(
            me + "/choice", headers=student, json={**revision, "action": "accept"}
        ).status_code
        == 200
    )
    revision["version"] = 2
    ready = client.post(me + "/check", headers=student, json=check())
    assert ready.status_code == 200, ready.text
    assert [item["title"] for item in ready.json()] == ["2 + 2?"]
    assert "2 + 2?" not in client.get(target, headers=adult).text
    reopened = service()
    now[0] = 86500
    assert reopened.post(me + "/check", json=check(), headers=student).json() == ready.json()
    second = reopened.post(me + "/check", json=check("check-synthetic-0002"), headers=student)
    assert (
        second.status_code == 200
        and second.json()[0]["checked_at"] != ready.json()[0]["checked_at"]
    )
    assert reopened.get(me + "/result", params=check(), headers=student).json() == ready.json()
    assert reopened.get(me, headers=student).json()["last_request_id"] == "check-synthetic-0002"
    # Revoke after the scan, before publication, using the other authenticated client.
    original_scan = learning_offers.scan_signals

    def revoke_during_scan(*args, **kwargs):
        found = original_scan(*args, **kwargs)
        assert reopened.post(target + "/revoke", headers=adult, json=revision).status_code == 200
        return found

    monkeypatch.setattr(learning_offers, "scan_signals", revoke_during_scan)
    assert client.post(
        me + "/check", headers=student, json=check("check-synthetic-0003")
    ).status_code in (403, 409)
    assert reopened.get(me + "/result", params=check(), headers=student).status_code in (403, 409)
    assert client.get(me, headers=student).json()["permission"]["state"] == "revoked"


def test_disputed_consent_during_final_read_rolls_back_check(family):
    store, source, guardian, learner = family
    item = store.propose(learner, "", guardian, 200)
    store.decide(learner, "", learner, item.entitlement_id, 1, "accept")
    with pytest.raises(EntitlementError, match="permission_changed"):
        with store.use(learner, "", item.entitlement_id, 2) as db:
            store.record_check(db, item.entitlement_id, "one", 2, 100, None, None)
            source[0] = replace(source[0], status="disputed")
    assert store.report(learner, "", learner)["last_request_id"] is None
