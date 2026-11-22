from __future__ import annotations

import asyncio

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from deeptutor.api.routers import sessions as sessions_router
from deeptutor.multi_user.identity import save_user
from deeptutor.multi_user.paths import get_admin_path_service
from deeptutor.services.path_service import PathService
from deeptutor.services.session import get_sqlite_session_store
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.workspace import get_content_workspace_service
from deeptutor.services.workspace.activity import WorkspaceActivityMiddleware
from deeptutor.services.workspace.context import workspace_context
from tests.multi_user.conftest import as_user as as_user
from tests.multi_user.conftest import make_user as make_user
from tests.multi_user.conftest import mu_isolated_root as mu_isolated_root


def test_session_search_route_precedes_dynamic_session_route(tmp_path, monkeypatch) -> None:
    store = SQLiteSessionStore(tmp_path / "history.db")
    session = asyncio.run(store.create_session(title="Older chat", session_id="native"))
    message_id = asyncio.run(
        store.add_message(session["id"], "user", "The remembered equation is x + y")
    )
    monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)
    app = FastAPI()
    app.include_router(sessions_router.router, prefix="/api/sessions")

    with TestClient(app) as client:
        response = client.get("/api/sessions/search", params={"q": "equation", "limit": 5})
        blank = client.get("/api/sessions/search", params={"q": "   "})
        too_long = client.get("/api/sessions/search", params={"q": "x" * 201})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["limit"] == 5
    assert body["offset"] == 0
    assert body["sessions"][0]["match_message_id"] == message_id
    assert blank.status_code == 400
    assert too_long.status_code == 422


def test_authenticated_session_search_keeps_results_private(as_user, monkeypatch) -> None:
    from deeptutor.api.routers import auth as auth_router
    from deeptutor.services import auth as auth_service

    monkeypatch.delenv("DEEPTUTOR_WORKSPACE_ROOT", raising=False)
    monkeypatch.delenv("POCKETBASE_URL", raising=False)
    monkeypatch.setattr(PathService, "_instance", get_admin_path_service())
    monkeypatch.setattr(auth_router, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth_router, "POCKETBASE_ENABLED", False)
    monkeypatch.setattr(auth_router, "PRIVATE_LOGIN_HOSTS", frozenset())
    monkeypatch.setattr(auth_service, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth_service, "POCKETBASE_ENABLED", False)
    monkeypatch.setattr(auth_service, "AUTH_SECRET", "synthetic-test-signing-secret")

    app = FastAPI()
    app.add_middleware(WorkspaceActivityMiddleware)
    app.include_router(auth_router.router, prefix="/api/auth")
    app.include_router(
        sessions_router.router,
        prefix="/api/sessions",
        dependencies=[Depends(auth_router.require_learning_surface)],
    )

    async def seed_conversation(title, role, content):
        store = get_sqlite_session_store()
        await store.create_session(title=title, session_id="same-session")
        await store.add_message("same-session", "user", "An unrelated introduction")
        return await store.add_message("same-session", role, content)

    # Native identity storage makes its first user an admin. Both test clients
    # should have ordinary learner accounts and independent SQLite roots.
    save_user("fixture-admin", "unused-test-hash")
    query = {"q": "vectors", "limit": 5, "offset": 0}
    search_url = "/api/sessions/search"
    detail_url = "/api/sessions/same-session"
    clients = {}
    origins = {}
    success_responses = {}
    conversations = []
    for username, title, role, content in (
        ("alice", "Alice's lesson", "user", "I drew vectors on a blue grid."),
        ("bob", "Bob's lesson", "assistant", "We can plot vectors on an orange grid."),
    ):
        password = f"synthetic-{username}-password"
        user = save_user(username, auth_service.hash_password(password), preset="learner")
        with as_user(user["id"], username=username, role=user["role"]):
            workspace = get_content_workspace_service().create_workspace(f"{username} study")
            workspace_id = workspace["workspace_id"]
            with workspace_context(workspace_id):
                message_id = asyncio.run(seed_conversation(title, role, content))

        client = clients[username] = TestClient(app, base_url="https://testserver")
        login = client.post("/api/auth/login", json={"username": username, "password": password})
        assert login.status_code == 200, login.text
        assert login.json()["user_id"] == user["id"]
        conversations.append((username, workspace_id, title, message_id, role, content))

    for username, workspace_id, title, message_id, role, content in conversations:
        client = clients[username]
        response = client.get(search_url, params={**query, "all_workspaces": True})
        assert response.status_code == 200, response.text
        body = response.json()
        assert (body["total"], body["limit"], body["offset"]) == (1, 5, 0)
        assert body["unavailable_workspaces"] == []
        (result,) = body["sessions"]
        assert result["session_id"] == "same-session"
        assert result["content_workspace_id"] == workspace_id
        assert result["content_workspace_name"] == f"{username} study"
        assert (result["title"], result["match_message_id"], result["match_role"]) == (
            title,
            message_id,
            role,
        )
        assert result["match_excerpt"] == content
        origins[username] = {"dt_workspace": result["content_workspace_id"]}

        detail = client.get(f"/api/sessions/{result['session_id']}", params=origins[username])
        assert detail.status_code == 200, detail.text
        assert detail.json()["title"] == title
        (message,) = [
            row for row in detail.json()["messages"] if row["id"] == result["match_message_id"]
        ]
        assert (message["role"], message["content"]) == (role, content)

        selected = client.get(search_url, params={**query, **origins[username]})
        assert selected.status_code == 200, selected.text
        (selected_match,) = selected.json()["sessions"]
        assert selected_match["match_excerpt"] == content
        success_responses[f"{username} all workspaces"] = response
        success_responses[f"{username} selected workspace"] = selected

    for username, other in (("alice", "bob"), ("bob", "alice")):
        client = clients[username]
        assert client.get(detail_url, params=origins[other]).status_code == 404
        for all_workspaces in (False, True):
            params = {**query, "all_workspaces": all_workspaces}
            assert client.get(search_url, params={**params, **origins[other]}).status_code == 404
            empty = client.get(search_url, params={**params, **origins[username], "q": "unmatched"})
            assert empty.status_code == 200, empty.text
            assert empty.json()["total"] == 0
            assert empty.json()["sessions"] == []
            success_responses[f"{username} empty all_workspaces={all_workspaces}"] = empty

    anonymous = TestClient(app, base_url="https://testserver")
    for all_workspaces in (False, True):
        denied = anonymous.get(search_url, params={**query, "all_workspaces": all_workspaces})
        assert denied.status_code == 401

    assert {
        case: response.headers.get("cache-control") for case, response in success_responses.items()
    } == dict.fromkeys(success_responses, "private, no-store")
