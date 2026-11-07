"""The figure seeding helper: refuses real data homes, and what it writes reads back over the real API."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import sessions as sessions_router
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.testing.figure_seed import seed_figure_lesson

DATA = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures" / "lesson_figure_cases.json").read_text(
        encoding="utf-8"
    )
)
TEXT = DATA["contents"]["c1"]
GOOD = next(c for c in DATA["cases"] if c["name"] == "valid_figure")["figures"][0]


@pytest.fixture(autouse=True)
def _throwaway_home(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))


def _seed(store, **kwargs):
    return asyncio.run(
        seed_figure_lesson(
            store,
            user_text="Teach me photosynthesis",
            assistant_text=TEXT,
            figures=[GOOD],
            **kwargs,
        )
    )


def test_refuses_without_a_throwaway_home(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    store = SQLiteSessionStore(tmp_path / "chat.db")
    monkeypatch.delenv("DEEPTUTOR_HOME")
    with pytest.raises(RuntimeError):
        _seed(store)
    # A home outside the system temp directory is refused too (a real data home).
    monkeypatch.setenv("DEEPTUTOR_HOME", str(Path.home()))
    with pytest.raises(RuntimeError):
        _seed(store)


def test_seeded_message_reads_back_through_the_real_session_route(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    store = SQLiteSessionStore(tmp_path / "chat.db")
    ids = _seed(store)
    monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)
    app = FastAPI()
    app.include_router(sessions_router.router, prefix="/api/sessions")
    with TestClient(app) as client:
        body = client.get(f"/api/sessions/{ids['session_id']}").json()
    assert body["preferences"]["lesson_mode"] is True
    user, assistant = body["messages"]
    assert (user["role"], assistant["role"]) == ("user", "assistant")
    assert assistant["id"] == ids["assistant_message_id"]
    assert assistant["parent_message_id"] == user["id"]
    assert assistant["content"] == TEXT
    meta = assistant["metadata"]
    assert meta["turn_status"] == "completed"
    assert meta["lesson_units"]["status"] == "ok"
    # Returned unchanged and untruncated: exactly what was stored.
    assert meta["lesson_figures"] == [GOOD]


def test_an_invalid_plan_is_refused_unless_validation_is_turned_off(tmp_path) -> None:
    store = SQLiteSessionStore(tmp_path / "chat.db")
    bad = {**GOOD, "unit_hash": "0" * 64}
    with pytest.raises(ValueError, match="unit_hash_mismatch"):
        asyncio.run(seed_figure_lesson(store, user_text="x", assistant_text=TEXT, figures=[bad]))
    ids = asyncio.run(
        seed_figure_lesson(store, user_text="x", assistant_text=TEXT, figures=[bad], validate=False)
    )
    stored = asyncio.run(store.get_session_with_messages(ids["session_id"]))
    assert stored["messages"][1]["metadata"]["lesson_figures"] == [bad]


def test_two_seeds_in_two_homes_do_not_share_state(tmp_path) -> None:
    first, second = SQLiteSessionStore(tmp_path / "a.db"), SQLiteSessionStore(tmp_path / "b.db")
    _seed(first)
    assert asyncio.run(second.list_sessions()) == []
