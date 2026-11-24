"""Real account writes must leave the ASGI event loop available."""

import asyncio
import json
import threading

from fastapi import FastAPI
from fastapi.testclient import TestClient
import httpx
import pytest


@pytest.mark.parametrize("needs_repair", [False, True])
def test_login_during_partial_migration(mu_isolated_root, monkeypatch, seed_user, needs_repair):
    from fastapi.websockets import WebSocketDisconnect
    from jose import jwt
    from starlette.testclient import WebSocketDenialResponse

    from deeptutor.api.main import app
    from deeptutor.api.routers import auth
    from deeptutor.multi_user import identity, paths
    from deeptutor.services import auth as service
    from deeptutor.services.responsibility.arbitration import CONTROL

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(service, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "PRIVATE_LOGIN_HOSTS", frozenset())
    monkeypatch.setattr(service, "AUTH_SECRET", "synthetic-test-signing-secret")
    record = seed_user("alice")
    legacy = paths.LEGACY_MULTI_USER_ROOT
    (legacy / "_system").mkdir(parents=True)
    (legacy / "moved-user").mkdir()
    monkeypatch.setattr(paths, "_legacy_migration_done", False)
    paths.migrate_legacy_multi_user_tree()
    assert (paths.USERS_ROOT / "moved-user").is_dir() and (legacy / "_system").is_dir()
    if needs_repair:
        users = json.loads(identity.USERS_FILE.read_text(encoding="utf-8"))
        del users["alice"]["id"]
        identity.USERS_FILE.write_text(json.dumps(users), encoding="utf-8")

    client = TestClient(app, raise_server_exceptions=False)
    credentials = {"username": "alice", "password": "password1234"}
    legacy_token = jwt.encode(
        {"sub": "alice", "role": "admin"}, service.AUTH_SECRET, algorithm="HS256"
    )
    with CONTROL.source_update():
        response = client.post("/api/auth/login", json=credentials)
        profile = client.get(
            "/api/auth/profile", headers={"Authorization": f"Bearer {legacy_token}"}
        )
        assert profile.status_code == (503 if needs_repair else 200)
        if needs_repair:
            with (
                pytest.raises(WebSocketDenialResponse) as denied,
                client.websocket_connect("/ws", params={"token": legacy_token}),
            ):
                pytest.fail("a busy legacy identity was admitted")
            assert denied.value.status_code == 503
            assert "set-cookie" not in denied.value.headers

            async def without_denial_extension(scope, receive, send):
                await app({**scope, "extensions": {}}, receive, send)

            fallback = TestClient(without_denial_extension)
            with (
                pytest.raises(WebSocketDisconnect) as closed,
                fallback.websocket_connect("/ws", params={"token": legacy_token}),
            ):
                pytest.fail("an unsupported upgrade was admitted")
            assert not isinstance(closed.value, WebSocketDenialResponse)
    assert response.status_code == (503 if needs_repair else 200)
    if needs_repair:
        assert "id" not in json.loads(identity.USERS_FILE.read_text())["alice"]
        assert "set-cookie" not in response.headers
        response = client.post("/api/auth/login", json=credentials)
        assert response.status_code == 200
    else:
        assert response.json()["user_id"] == record["id"]
    assert service.authenticate(**credentials).user_id == response.json()["user_id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["register", "avatar", "grant"])
async def test_account_write_leaves_event_loop_responsive(mu_isolated_root, monkeypatch, operation):
    from deeptutor.api.routers import auth, multi_user
    from deeptutor.multi_user import identity
    from deeptutor.multi_user.context import get_current_user
    from deeptutor.services import auth as service

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(service, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "PRIVATE_LOGIN_HOSTS", frozenset())
    monkeypatch.setattr(service, "AUTH_SECRET", "synthetic-test-signing-secret")
    app = FastAPI()
    app.include_router(auth.router, prefix="/api/auth")
    app.include_router(multi_user.router, prefix="/api/multi-user")
    kwargs = {}
    if operation == "register":
        module, point = auth, "is_first_user"
        method, url = "POST", "/api/auth/register"
        kwargs["json"] = {"username": "alice", "password": "new-secret-1234"}
    else:
        admin = identity.save_user("alice", "fixture")
        ordinary = identity.save_user("bob", "fixture")
        token = service.create_token("alice", "admin", admin["id"])
        kwargs["headers"] = {"Authorization": f"Bearer {token}"}
        if operation == "avatar":
            module, point = auth, "get_user_info"
            method, url = "PUT", "/api/auth/profile/avatar"
            kwargs["files"] = {"file": ("avatar.png", b"\x89PNG\r\n\x1a\n")}
        else:
            module, point = multi_user, "_require_assignable_user"
            method, url = "PUT", f"/api/multi-user/users/{ordinary['id']}/grants"
            kwargs["json"] = {"grant": {"skills": [{"id": "math"}]}}

    loop = asyncio.get_running_loop()
    seen = []
    original = getattr(module, point)

    def observe(*args, **kwargs):
        tick = threading.Event()
        loop.call_soon_threadsafe(tick.set)
        seen.append((tick.wait(3), get_current_user().username))
        return original(*args, **kwargs)

    monkeypatch.setattr(module, point, observe)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.request(method, url, **kwargs)
    assert response.status_code == (201 if operation == "register" else 200), response.text
    assert seen and all(ticked for ticked, _ in seen)
    if operation != "register":
        assert {name for _, name in seen} == {"alice"}
    if operation == "register":
        assert identity.get_user("alice")["role"] == "admin"
    elif operation == "avatar":
        assert identity.get_user("alice")["avatar"] == "img:1"
    else:
        assert multi_user.load_grant(ordinary["id"])["skills"] == [{"id": "math"}]


def test_account_creation_preserves_unmigrated_system_accounts(mu_isolated_root, monkeypatch):
    from deeptutor.multi_user import identity, paths

    old_auth = paths.LEGACY_MULTI_USER_ROOT / "_system" / "auth"
    old_auth.mkdir(parents=True)
    (old_auth / "users.json").write_text(
        json.dumps({"first": {"id": "u_first", "hash": "fixture", "role": "admin"}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(paths, "_legacy_migration_done", False)
    second = identity.save_user("second", "fixture")
    assert second["role"] == "user"
    assert identity.get_user("first")["id"] == "u_first"


def test_only_legacy_accounts_require_reconciliation_before_registration(
    mu_isolated_root, monkeypatch
):
    from deeptutor.api.main import app
    from deeptutor.api.routers import auth
    from deeptutor.multi_user import identity, paths

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "PRIVATE_LOGIN_HOSTS", frozenset())
    old_auth = paths.LEGACY_MULTI_USER_ROOT / "_system" / "auth"
    old_auth.mkdir(parents=True)
    legacy_users = old_auth / "users.json"
    legacy_users.write_text(
        json.dumps({"existing": {"id": "u_existing", "hash": "fixture", "role": "admin"}})
    )
    grants_dir = paths.SYSTEM_ROOT / "grants"
    grants_dir.mkdir(parents=True)
    (grants_dir / "existing.json").write_text("{}")
    monkeypatch.setattr(paths, "_legacy_migration_done", False)
    paths.migrate_legacy_multi_user_tree()
    original = legacy_users.read_bytes()

    client = TestClient(app, raise_server_exceptions=False)
    first_user = client.get("/api/auth/is_first_user")
    assert first_user.status_code == 503
    assert "reconcil" in first_user.json()["detail"].lower()
    refused = client.post(
        "/api/auth/register", json={"username": "fixture", "password": "fixture-password"}
    )
    assert refused.status_code == 503
    assert "set-cookie" not in refused.headers
    with pytest.raises(identity.IdentityReconciliationRequired):
        identity.save_user("fixture", "fixture")
    assert not identity.USERS_FILE.exists()
    assert legacy_users.read_bytes() == original
    assert (grants_dir / "existing.json").read_text() == "{}"

    identity.USERS_FILE.parent.mkdir(parents=True)
    identity.USERS_FILE.write_bytes(original)
    assert client.get("/api/auth/is_first_user").json() == {"is_first_user": False}
    assert identity.get_user("existing")["id"] == "u_existing"
