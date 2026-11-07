"""`/api/sessions/capabilities` reports `lesson_experience.figures`: off by default, reader-gated."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import sessions as sessions_router
from deeptutor.services.config import runtime_settings
from deeptutor.services.session.sqlite_store import SQLiteSessionStore


def _capabilities(monkeypatch: pytest.MonkeyPatch, tmp_path, flags: dict[str, bool] | None) -> dict:
    store = SQLiteSessionStore(tmp_path / "chat.db")
    monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)
    if flags is not None:
        monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)
    app = FastAPI()
    app.include_router(sessions_router.router, prefix="/api/sessions")
    with TestClient(app) as client:
        response = client.get("/api/sessions/capabilities")
    assert response.status_code == 200
    return response.json()["lesson_experience"]


def test_figures_is_off_by_default_while_supported_features_stay_on(monkeypatch, tmp_path) -> None:
    # No monkeypatched flags: the real defaults, with no process override.
    monkeypatch.delenv("DEEPTUTOR_LESSON_FIGURES", raising=False)
    monkeypatch.setattr(
        runtime_settings,
        "load_system_settings",
        lambda: {
            "lesson_experience": dict(runtime_settings.DEFAULT_SYSTEM_SETTINGS["lesson_experience"])
        },
    )
    flags = _capabilities(monkeypatch, tmp_path, None)
    assert flags["figures"] is False
    assert flags["reader"] is True and flags["explorations"] is True


def test_figures_requires_the_reader(monkeypatch, tmp_path) -> None:
    on = {
        "explorations": True,
        "reader": True,
        "generation": True,
        "selection_actions": True,
        "explainer": True,
        "quiet": True,
        "interactive": True,
        "figures": True,
    }
    assert _capabilities(monkeypatch, tmp_path, on)["figures"] is True
    assert _capabilities(monkeypatch, tmp_path, {**on, "reader": False})["figures"] is False
    assert _capabilities(monkeypatch, tmp_path, {**on, "figures": False})["figures"] is False


def test_figures_is_off_when_the_key_is_missing(monkeypatch, tmp_path) -> None:
    # An older settings payload with no `figures` key must read as off.
    flags = _capabilities(monkeypatch, tmp_path, {"reader": True, "explorations": True})
    assert flags["figures"] is False
