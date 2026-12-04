"""I2 request and settlement wire contracts; real admission proofs live in app/store tests."""

from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from deeptutor.api.routers import sessions
from deeptutor.core.turn_request import TurnRequest

INTENT = {"experience_id": "experience-a", "intent_id": "question-c", "epoch": 3}


@pytest.mark.asyncio
async def test_polled_availability_reads_keep_the_request_scope_off_the_event_loop(
    tmp_path, monkeypatch
):
    from threading import get_ident

    from fastapi import Depends
    from httpx import ASGITransport, AsyncClient

    from deeptutor.api.routers import auth, study_reviews
    from deeptutor.multi_user.context import get_current_user
    from deeptutor.multi_user.models import CurrentUser, UserScope
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.config import runtime_settings
    from deeptutor.services.workspace.context import (
        WorkspaceScope,
        get_workspace_scope,
        workspace_context,
    )

    user = CurrentUser("learner", "learner", "user", UserScope("user", "learner", tmp_path))
    workspace = WorkspaceScope("study", tmp_path, tmp_path / "study")
    reads = []

    def record_scope():
        reads.append((get_current_user(), get_workspace_scope(), get_ident()))

    async def scoped_auth():
        with user_context(user), workspace_context(workspace):
            yield

    app = FastAPI()
    app.dependency_overrides[auth.require_auth] = scoped_auth
    app.include_router(
        sessions.router, prefix="/api/sessions", dependencies=[Depends(auth.require_auth)]
    )
    app.include_router(study_reviews.router)
    app.state.application_container = SimpleNamespace(
        study_reviews=SimpleNamespace(profile=record_scope)
    )
    monkeypatch.setattr(sessions, "get_session_store", record_scope)
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for url in ("/api/sessions/capabilities", "/api/study-reviews/availability"):
            response = await client.get(url)
            assert response.status_code == 200
            assert "no-store" in response.headers["Cache-Control"]
    assert len(reads) == 2
    for owner, scope, tid in reads:
        assert (owner, scope) == (user, workspace)
        assert tid != get_ident()


def test_explanation_intent_is_optional_and_does_not_change_ordinary_payload():
    assert TurnRequest(content="Ordinary").to_payload() == {"content": "Ordinary"}
    payload = TurnRequest.model_validate(
        {"content": "Why?", "client_submission_id": "c", "explanation_intent": INTENT}
    ).to_payload()
    assert payload["explanation_intent"] == INTENT
    assert "lesson_start" not in payload


@pytest.mark.parametrize(
    "patch",
    [
        {"client_submission_id": None},
        {"regenerate": True},
        {"persist_user_message": False},
        {"explanation_intent": {**INTENT, "epoch": 0}},
        {"explanation_intent": {**INTENT, "experience_id": ""}},
        {"explanation_intent": {**INTENT, "unknown": True}},
    ],
)
def test_guarded_request_requires_new_question_identity_and_valid_intent(patch):
    with pytest.raises(ValidationError):
        TurnRequest.model_validate(
            {"content": "Why?", "client_submission_id": "c", "explanation_intent": INTENT, **patch}
        )


@pytest.fixture
def settlement_client(monkeypatch):
    calls = []
    result = {"disposition": "fenced_unadmitted", "session_id": "reserved", "turn_id": None}

    async def settle(submission_id, retirement_id, session_id=None):
        calls.append((submission_id, retirement_id, session_id))
        if isinstance(result.get("error"), Exception):
            raise result["error"]
        return result

    monkeypatch.setattr(
        sessions, "_turn_application_service", lambda: SimpleNamespace(settle_submission=settle)
    )
    app = FastAPI()
    app.include_router(sessions.router, prefix="/api/sessions")
    return TestClient(app), calls, result


@pytest.mark.parametrize("disposition", ["waiting", "settled", "fenced_unadmitted"])
def test_settlement_endpoint_forwards_stable_ids_and_typed_evidence(settlement_client, disposition):
    client, calls, result = settlement_client
    result.update(disposition=disposition)
    response = client.post(
        "/api/sessions/submission-settlement",
        json={"submission_id": "a", "retirement_id": "retire-a"},
    )
    assert response.status_code == 200
    assert response.json() == result
    assert calls == [("a", "retire-a", None)]


@pytest.mark.parametrize(
    "body",
    [
        {"submission_id": "", "retirement_id": "r"},
        {"submission_id": "a", "retirement_id": "r" * 101},
        {"submission_id": "a", "retirement_id": "r", "unknown": True},
    ],
)
def test_invalid_retirement_is_rejected_before_service_call(settlement_client, body):
    client, calls, _result = settlement_client
    assert client.post("/api/sessions/submission-settlement", json=body).status_code == 422
    assert calls == []


@pytest.mark.parametrize(
    "error,status",
    [(NotImplementedError("Unsupported"), 501), (RuntimeError("Fence conflict"), 409)],
)
def test_settlement_reports_unsupported_or_conflicting_evidence(settlement_client, error, status):
    client, _calls, result = settlement_client
    result["error"] = error
    response = client.post(
        "/api/sessions/submission-settlement", json={"submission_id": "a", "retirement_id": "r"}
    )
    assert response.status_code == status


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "methods,expected",
    [
        ({}, False),
        ({"retire_submission": lambda: None}, False),
        ({"retire_submission": lambda: None, "begin_explainer_turn": lambda: None}, False),
        (
            {
                "retire_submission": lambda: None,
                "begin_explainer_turn": lambda: None,
                "run_explainer_admission_effect": lambda: None,
            },
            True,
        ),
    ],
)
async def test_atomic_retirement_capability_requires_all_guarded_operations(
    monkeypatch, methods, expected
):
    from deeptutor.services.config import runtime_settings

    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {})
    monkeypatch.setattr(sessions, "get_session_store", lambda: SimpleNamespace(**methods))
    result = await sessions.session_store_capabilities()
    assert result.atomic_submission_retirement is expected
