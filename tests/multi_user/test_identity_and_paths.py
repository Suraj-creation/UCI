from contextvars import copy_context
from pathlib import Path

import pytest

from deeptutor.multi_user import identity, paths
from deeptutor.multi_user.context import reset_current_user, set_current_user
from deeptutor.multi_user.models import CurrentUser, UserScope
from deeptutor.services.path_service import get_path_service
from deeptutor.services.workspace.activity import WorkspaceActivityMiddleware
from deeptutor.services.workspace.context import WorkspaceScope, workspace_context


@pytest.mark.asyncio
async def test_read_request_prepares_each_current_scope_once(tmp_path, monkeypatch):
    prepared = []
    inherited = []
    first = CurrentUser("a", "a", "user", UserScope("user", "a", tmp_path / "a"))
    moved = CurrentUser("a", "a", "user", UserScope("user", "a", tmp_path / "moved"))
    other = CurrentUser("b", "b", "user", UserScope("user", "b", tmp_path / "b"))
    monkeypatch.setattr(paths, "ensure_scope_workspace", lambda scope: prepared.append(scope))

    async def app(scope, receive, send):
        with paths.user_context(first):
            paths.get_account_path_service()
            paths.get_account_path_service()
            with workspace_context(WorkspaceScope("study", first.scope.root, tmp_path / "study")):
                paths.get_account_path_service()
                paths.get_account_path_service()
            for user in (moved, other, first):
                with paths.user_context(user):
                    paths.get_account_path_service()
            inherited.append(copy_context())

    middleware = WorkspaceActivityMiddleware(app)
    for _ in range(2):
        await middleware({"type": "http", "method": "GET"}, None, None)
    assert prepared == [first.scope, first.scope, moved.scope, other.scope, first.scope] * 2
    for context in inherited:
        context.run(paths.get_account_path_service)
    assert prepared[-2:] == [first.scope, first.scope]
    assert len(prepared) == 12


@pytest.mark.asyncio
async def test_workspace_setup_retries_failures_and_preserves_writes(tmp_path, monkeypatch):
    user = CurrentUser("a", "a", "user", UserScope("user", "a", tmp_path))
    calls = []

    def ensure(scope):
        calls.append(scope)
        if len(calls) == 1:
            raise OSError("workspace unavailable")

    monkeypatch.setattr(paths, "ensure_scope_workspace", ensure)

    async def app(scope, receive, send):
        with paths.user_context(user):
            if not calls:
                with pytest.raises(OSError):
                    paths.get_account_path_service()
            paths.get_account_path_service()
            paths.get_account_path_service()

    middleware = WorkspaceActivityMiddleware(app)
    await middleware({"type": "http", "method": "GET"}, None, None)
    assert len(calls) == 2
    await middleware({"type": "http", "method": "POST"}, None, None)
    assert len(calls) == 4


def test_identity_migrates_legacy_users_with_stable_uid(tmp_path, monkeypatch):
    legacy = tmp_path / "data" / "user" / "auth_users.json"
    legacy.parent.mkdir(parents=True)
    legacy.write_text('{"alice":{"hash":"h1","role":"admin","created_at":"t"},"bob":"h2"}')
    users_file = tmp_path / "data" / "system" / "auth" / "users.json"

    monkeypatch.setattr(identity, "USERS_FILE", users_file)
    monkeypatch.setattr(identity, "LEGACY_USERS_FILE", legacy)

    users = identity.load_users()

    assert users["alice"]["id"].startswith("u_")
    assert users["alice"]["role"] == "admin"
    assert users["bob"]["role"] == "user"
    assert users_file.exists()


def test_path_service_uses_current_user_scope(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "ensure_user_workspace", lambda _uid: tmp_path)
    user_root = tmp_path / "data" / "users" / "u_alice"
    user = CurrentUser(
        id="u_alice",
        username="alice",
        role="user",
        scope=UserScope(kind="user", user_id="u_alice", root=user_root),
    )

    token = set_current_user(user)
    try:
        service = get_path_service()
        assert service.workspace_root == user_root.resolve()
        assert service.get_chat_history_db() == user_root.resolve() / "user" / "chat_history.db"
        assert service.get_knowledge_bases_root() == user_root.resolve() / "knowledge_bases"
    finally:
        reset_current_user(token)


def test_legacy_multi_user_tree_migrates_into_data(tmp_path, monkeypatch):
    legacy = tmp_path / "multi-user"
    (legacy / "_system" / "auth").mkdir(parents=True)
    (legacy / "_system" / "auth" / "users.json").write_text("{}")
    (legacy / "u_alice" / "user").mkdir(parents=True)
    (legacy / "u_alice" / "user" / "chat_history.db").write_text("x")

    users_root = tmp_path / "data" / "users"
    system_root = tmp_path / "data" / "system"
    monkeypatch.setattr(paths, "LEGACY_MULTI_USER_ROOT", legacy)
    monkeypatch.setattr(paths, "USERS_ROOT", users_root)
    monkeypatch.setattr(paths, "SYSTEM_ROOT", system_root)
    monkeypatch.setattr(paths, "_legacy_migration_done", False)

    paths.migrate_legacy_multi_user_tree()

    assert (system_root / "auth" / "users.json").read_text() == "{}"
    assert (users_root / "u_alice" / "user" / "chat_history.db").read_text() == "x"
    assert not legacy.exists()


def test_legacy_migration_never_overwrites_existing_targets(tmp_path, monkeypatch):
    legacy = tmp_path / "multi-user"
    (legacy / "u_alice").mkdir(parents=True)
    (legacy / "u_alice" / "old.txt").write_text("legacy")
    (legacy / "u_bob").mkdir(parents=True)
    (legacy / "u_bob" / "data.txt").write_text("bob")

    users_root = tmp_path / "data" / "users"
    (users_root / "u_alice").mkdir(parents=True)
    (users_root / "u_alice" / "new.txt").write_text("current")

    monkeypatch.setattr(paths, "LEGACY_MULTI_USER_ROOT", legacy)
    monkeypatch.setattr(paths, "USERS_ROOT", users_root)
    monkeypatch.setattr(paths, "SYSTEM_ROOT", tmp_path / "data" / "system")
    monkeypatch.setattr(paths, "_legacy_migration_done", False)

    paths.migrate_legacy_multi_user_tree()

    # Existing target untouched; the colliding legacy dir stays for manual
    # reconciliation while non-colliding siblings still migrate.
    assert (users_root / "u_alice" / "new.txt").read_text() == "current"
    assert (legacy / "u_alice" / "old.txt").read_text() == "legacy"
    assert (users_root / "u_bob" / "data.txt").read_text() == "bob"
    assert legacy.exists()
