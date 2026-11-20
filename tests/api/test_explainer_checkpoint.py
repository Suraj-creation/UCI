"""I3 HTTP adapter tests, backed by the real checkpoint transaction."""

import asyncio
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import sessions
from deeptutor.services.session.sqlite_store import SQLiteSessionStore


def draft(sid):
    return {
        "v": 1,
        "mode": "quiet",
        "experience_id": "experience-a",
        "batch": None,
        "return_unit": None,
        "units": [],
    }


@pytest.fixture
def client(tmp_path, monkeypatch):
    store = SQLiteSessionStore(tmp_path / "checkpoint-api.db")
    sid = asyncio.run(store.create_session())["id"]
    monkeypatch.setattr(sessions, "get_session_store", lambda: store)
    app = FastAPI()
    app.include_router(sessions.router, prefix="/api/sessions")
    with TestClient(app) as http:
        yield http, store, sid


def test_real_checkpoint_cas_endpoint_returns_increment_and_structured_conflict(client):
    http, store, sid = client
    body = {"expected_revision": 0, "checkpoint": draft(sid)}
    first = http.patch(f"/api/sessions/{sid}/learning-experience", json=body)
    assert first.status_code == 200
    assert first.json() == {**draft(sid), "revision": 1}
    stale = http.patch(f"/api/sessions/{sid}/learning-experience", json=body)
    assert stale.status_code == 409
    assert stale.json() == {"detail": {"code": "checkpoint_conflict", "current_revision": 1}}
    assert asyncio.run(store.get_session(sid))["preferences"]["learning_experience"] == first.json()


@pytest.mark.parametrize(
    "patch",
    [
        {"expected_revision": -1},
        {"expected_revision": True},
        {"expected_revision": 0.0},
        {"expected_revision": 2**53},
        {"checkpoint": {"v": 99}},
        {"unknown": True},
    ],
)
def test_invalid_checkpoint_wire_shape_is_rejected_before_write(client, patch):
    http, store, sid = client
    response = http.patch(
        f"/api/sessions/{sid}/learning-experience",
        json={"expected_revision": 0, "checkpoint": draft(sid), **patch},
    )
    assert response.status_code == 422
    assert "learning_experience" not in asyncio.run(store.get_session(sid))["preferences"]


def test_checkpoint_api_reports_missing_and_unsupported(client, monkeypatch):
    http, _store, sid = client
    body = {"expected_revision": 0, "checkpoint": draft(sid)}
    assert http.patch("/api/sessions/missing/learning-experience", json=body).status_code == 404
    monkeypatch.setattr(sessions, "get_session_store", lambda: SimpleNamespace())
    assert http.patch(f"/api/sessions/{sid}/learning-experience", json=body).status_code == 501


@pytest.mark.asyncio
@pytest.mark.parametrize("supported", [False, True])
async def test_checkpoint_capability_is_optional_and_does_not_enable_modes(monkeypatch, supported):
    from deeptutor.services.config import runtime_settings

    operation = {"compare_and_swap_learning_experience": lambda: None} if supported else {}
    monkeypatch.setattr(sessions, "get_session_store", lambda: SimpleNamespace(**operation))
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {})
    result = await sessions.session_store_capabilities()
    assert result.learning_experience_cas is supported
    assert result.lesson_experience.generation is False
