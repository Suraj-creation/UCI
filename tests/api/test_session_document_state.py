from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
import pytest

from deeptutor.api.routers import sessions as sessions_router
from deeptutor.services.session.sqlite_store import SQLiteSessionStore


class _Store:
    def __init__(self) -> None:
        self.rows: dict[str, dict[str, Any]] = {"s1": {"id": "s1", "preferences": {"pinned": True}}}

    async def get_session(self, session_id: str):
        return self.rows.get(session_id)

    async def update_session_preferences(self, session_id: str, updates: dict[str, Any]):
        row = self.rows.get(session_id)
        if row is None:
            return False
        row.setdefault("preferences", {}).update(updates)
        return True


@pytest.fixture
def client_and_store(monkeypatch):
    store = _Store()
    monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)
    app = FastAPI()
    app.include_router(sessions_router.router, prefix="/api/sessions")
    return TestClient(app), store


def _doc(**extra: Any) -> dict[str, Any]:
    return {"material_id": "abc123ff", "revision": 1, "locator": 278, **extra}


def test_stores_the_document_session_in_preferences(client_and_store) -> None:
    client, store = client_and_store
    response = client.put(
        "/api/sessions/s1/document-session", json={"document": _doc(presentation="workspace")}
    )
    assert response.status_code == 200
    stored = store.rows["s1"]["preferences"]
    assert stored["document_session"] == {
        "material_id": "abc123ff",
        "revision": 1,
        "locator": 278,
        "presentation": "workspace",
    }
    # Other preferences are merged, not replaced.
    assert stored["pinned"] is True


def test_null_clears_it(client_and_store) -> None:
    client, store = client_and_store
    client.put("/api/sessions/s1/document-session", json={"document": _doc()})
    response = client.put("/api/sessions/s1/document-session", json={"document": None})
    assert response.status_code == 200
    assert store.rows["s1"]["preferences"]["document_session"] is None


@pytest.mark.asyncio
async def test_bookmarks_merge_and_retain_the_legacy_book(tmp_path, monkeypatch) -> None:
    store = SQLiteSessionStore(tmp_path / "bookmarks.sqlite3")
    session = await store.ensure_session(None)
    session_id = session["id"]
    first = _doc(presentation="workspace")
    second = _doc(material_id="abc12300", locator=4, presentation="focused")
    third = _doc(material_id="abc12311", locator=6, presentation="focused")
    await store.update_session_preferences(session_id, {"document_session": first})
    monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)
    app = FastAPI()
    app.include_router(sessions_router.router, prefix="/api/sessions")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        endpoint = f"/api/sessions/{session_id}/document-session"
        assert (await client.put(endpoint, json={"document": second})).status_code == 200
        response = await client.put(endpoint, json={"document": None, "bookmarks": [third]})
        assert response.json()["document_session"] is None
    preferences = (await store.get_session(session_id))["preferences"]
    assert preferences["document_session"] is None
    assert preferences["document_sessions"] == {
        item["material_id"]: item for item in (first, second, third)
    }


def test_unknown_session_is_404(client_and_store) -> None:
    client, _ = client_and_store
    assert (
        client.put("/api/sessions/nope/document-session", json={"document": _doc()}).status_code
        == 404
    )


@pytest.mark.parametrize(
    "document",
    [
        _doc(locator=0),
        _doc(revision=0),
        _doc(material_id="../etc"),
        _doc(presentation="peek"),
        _doc(extra_field=1),
    ],
)
def test_invalid_bodies_are_refused(client_and_store, document) -> None:
    client, store = client_and_store
    response = client.put("/api/sessions/s1/document-session", json={"document": document})
    assert response.status_code == 422
    assert "document_session" not in store.rows["s1"]["preferences"]
