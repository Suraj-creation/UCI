"""Current native sources and exact request activity scope."""

import json
from types import SimpleNamespace

import pytest


def test_native_record_lookup_never_repairs_invalid_or_missing_identity(tmp_path, monkeypatch):
    from deeptutor.multi_user import identity

    path = tmp_path / "users.json"
    monkeypatch.setattr(identity, "USERS_FILE", path)
    with pytest.raises(identity.NativeIdentityStorageError):
        identity.read_current_native_record("u_one")
    for raw in ("{", "[]", '{"alice":{"hash":"hash","role":"user"}}'):
        path.write_text(raw)
        with pytest.raises(identity.NativeIdentityStorageError):
            identity.read_current_native_record("u_one")
        assert path.read_text() == raw
    path.write_text("{}")
    assert identity.read_current_native_record("u_one") is None


@pytest.mark.parametrize(
    "path,leased",
    [
        ("/api/responsibilities/v1", False),
        ("/api/responsibilities/v1/events", False),
        ("/api/responsibilities/v10/events", True),
        ("/api/responsibilities/v1ish", True),
    ],
)
def test_request_lease_exception_has_segment_boundary(path, leased, monkeypatch):
    from deeptutor.api.routers.auth import _install_request_workspace
    from deeptutor.services.workspace import activity
    from deeptutor.services.workspace.context import workspace_context

    lease = object()
    monkeypatch.setattr(activity, "acquire_activity", lambda: lease)
    request = SimpleNamespace(
        headers={},
        query_params={},
        state=SimpleNamespace(),
        url=SimpleNamespace(path=path),
        method="GET",
    )
    with workspace_context(""):
        _install_request_workspace(request)
    assert (getattr(request.state, "workspace_activity", None) is lease) is leased


@pytest.mark.asyncio
async def test_real_sources_rechecked_for_every_operation(tmp_path, write_marker, monkeypatch):
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.multi_user import grants, identity
    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services import auth
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.workspace.activity import data_activity
    from deeptutor.services.workspace.context import workspace_context

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "AUTH_SECRET", "isolated-synthetic-token-key")
    admin = identity.save_user("synthetic-bootstrap", "fixture", role="admin")
    users = [identity.save_user("synthetic-" + name, "fixture") for name in ("one", "two")]
    write_marker([admin["id"], *(u["id"] for u in users)])
    access = NativeResponsibilityAccess()
    owner = ResponsibilityOwner(
        tmp_path,
        {"mode": "evaluation", "profile": "evaluation-v1"},
        workers=1,
        reload=False,
        native_enabled=access.enabled,
        access=access,
    )
    await owner.start()
    try:
        proofs = []
        current = []
        for name, record in zip(("one", "two"), users):
            token = auth.create_token("synthetic-" + name, "user", record["id"])
            payload = auth.decode_token(token)
            user = user_from_token_payload(payload)
            current.append(user)
            with user_context(user), workspace_context(""):
                proofs.append(access.capture_actor(payload, token))
        one, two = proofs
        assert (await owner.availability(one)).principal_id == users[0]["id"]
        assert (await owner.availability(two)).principal_id == users[1]["id"]
        assert one.token.get_secret_value() not in repr(one)
        with user_context(current[0]), data_activity(exclusive=True):
            with pytest.raises(AccessError, match="workspace_unavailable"):
                await owner.snapshot(one)
        from dataclasses import replace
        from uuid import uuid4

        from jose import jwt
        from pydantic import SecretStr

        from deeptutor.services.workspace import get_content_workspace_service
        from deeptutor.services.workspace.data_migration import _journal_root
        from tests.responsibility.test_owner import admit

        original = admit()
        accepted = await owner.command(one, original)
        admin_token = auth.create_token("synthetic-bootstrap", "admin", admin["id"])
        admin_payload = auth.decode_token(admin_token)
        with user_context(user_from_token_payload(admin_payload)), workspace_context(""):
            admin_proof = access.capture_actor(admin_payload, admin_token)
        assert (await owner.availability(admin_proof)).principal_id == admin["id"]
        assert await owner.get_command(admin_proof, original.command_id) is None
        assert await owner.detail(admin_proof, accepted.record.responsibility_id) is None
        assert await owner.detail(two, accepted.record.responsibility_id) is None
        assert await owner.get_command(two, original.command_id) is None
        with user_context(current[0]), workspace_context(""):
            bad_device = replace(
                auth.decode_token(one.token.get_secret_value()), device_credential_id="synthetic"
            )
            with pytest.raises(AccessError, match="authentication_required"):
                access.capture_actor(bad_device, one.token.get_secret_value())
            catalog = get_content_workspace_service()
            ws = catalog.create_workspace("Second synthetic workspace")["workspace_id"]
            with workspace_context(ws):
                second_scope = access.capture_actor(
                    auth.decode_token(one.token.get_secret_value()), one.token.get_secret_value()
                )
            with data_activity(exclusive=True):
                catalog.update_workspace(ws, archived=True)
            from deeptutor.services.workspace import activity
            from deeptutor.services.workspace.context import current_workspace_id

            observed_workspaces = []
            acquire = activity.acquire_activity

            def observe_lease(**kwargs):
                observed_workspaces.append(current_workspace_id())
                return acquire(**kwargs)

            with monkeypatch.context() as m:
                m.setattr(activity, "acquire_activity", observe_lease)
                assert (await owner.snapshot(second_scope)).records == ()
            assert observed_workspaces == [ws]
            with pytest.raises(AccessError, match="access_denied"):
                await owner.command(second_scope, admit())
            journal = _journal_root() / str(uuid4()) / "operation.json"
            journal.parent.mkdir()
            journal.write_text('{"status":"recovery_required"}')
            with pytest.raises(AccessError, match="workspace_unavailable"):
                await owner.command(one, admit())
            journal.unlink()
        with pytest.raises(AccessError, match="authentication_required"):
            access.capture_actor(None, one.token.get_secret_value())
        expired = jwt.encode(
            {"sub": current[0].username, "uid": one.principal_id, "role": "user", "exp": 1},
            auth.AUTH_SECRET,
            algorithm="HS256",
        )
        expired_actor = one.model_copy(update={"token": SecretStr(expired)})
        with pytest.raises(AccessError, match="authentication_required"):
            await owner.snapshot(expired_actor)
        with pytest.raises(Exception) as expired_lookup:
            await owner.get_command(expired_actor, original.command_id)
        assert (expired_lookup.value.code, expired_lookup.value.outcome) == (
            "authentication_required",
            "unknown",
        )
        with monkeypatch.context() as m:
            m.setattr(auth, "POCKETBASE_ENABLED", True)
            assert not (await owner.availability(one)).available
        snap = await owner.snapshot(one)
        grants.save_grant(one.principal_id, grants.learner_grant(one.principal_id))
        with pytest.raises(AccessError, match="access_denied"):
            await owner.changes(one, snap.cursor)
        with pytest.raises(Exception) as revoked_lookup:
            await owner.get_command(one, original.command_id)
        assert (revoked_lookup.value.code, revoked_lookup.value.outcome) == (
            "access_denied",
            "unknown",
        )
        grants.save_grant(one.principal_id, grants.empty_grant(one.principal_id))
        assert await owner.get_command(one, original.command_id) == accepted
        identity.set_role("synthetic-one", "teacher")
        with pytest.raises(AccessError, match="access_denied"):
            await owner.snapshot(one)
        assert await owner.snapshot(two)
        # Native identity has no disable mutator. Stage a persisted disabled
        # snapshot in this synthetic fixture, with no operation in flight.
        data = json.loads(identity.USERS_FILE.read_text())
        data["synthetic-two"]["disabled"] = True
        identity.USERS_FILE.write_text(json.dumps(data))
        with pytest.raises(AccessError, match="access_denied"):
            await owner.snapshot(two)
        identity.delete_user("synthetic-two")
        with pytest.raises(AccessError, match="access_denied"):
            await owner.snapshot(two)
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_identity_and_grant_writers_wait_for_canonical_commit(
    tmp_path, write_marker, monkeypatch
):
    import asyncio
    import threading

    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.multi_user import grants, identity
    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services import auth
    from deeptutor.services.responsibility.arbitration import CONTROL
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.workspace import activity
    from deeptutor.services.workspace.context import workspace_context
    from tests.responsibility.test_owner import admit

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "AUTH_SECRET", "isolated-race-key")
    identity.save_user("race-bootstrap", "fixture")
    record = identity.save_user("race-user", "fixture")
    identity.set_role("race-user", "user")
    uid = record["id"]
    token = auth.create_token("race-user", "user", uid)
    payload = auth.decode_token(token)
    access = NativeResponsibilityAccess()
    with user_context(user_from_token_payload(payload)), workspace_context(""):
        proof = access.capture_actor(payload, token)
    write_marker([uid])
    owner = ResponsibilityOwner(
        tmp_path,
        {"mode": "evaluation", "profile": "evaluation-v1"},
        native_enabled=access.enabled,
        workers=1,
        reload=False,
        access=access,
    )
    await owner.start()
    entered, release = threading.Event(), threading.Event()
    observations = []
    original_read = identity.read_current_native_record
    original_acquire = activity.acquire_activity
    execute_sql = SQLiteLedger._run

    def read(uid):
        observations.append(("source", CONTROL.owns_operation(owner)))
        return original_read(uid)

    def lease(**kw):
        observations.append(("activity", CONTROL.owns_operation(owner)))
        return original_acquire(**kw)

    def gated_sql(self, sql, parameters=()):
        result = execute_sql(self, sql, parameters)
        if sql == "BEGIN IMMEDIATE":
            observations.append(("begin", CONTROL.owns_operation(owner)))
            entered.set()
            assert release.wait(8)
        return result

    monkeypatch.setattr(identity, "read_current_native_record", read)
    monkeypatch.setattr(activity, "acquire_activity", lease)
    monkeypatch.setattr(SQLiteLedger, "_run", gated_sql)
    tasks = []
    try:
        command = asyncio.create_task(owner.command(proof, admit()))
        assert await asyncio.to_thread(entered.wait, 4)
        grant_ready, role_ready = threading.Event(), threading.Event()

        def grant():
            grant_ready.set()
            grants.save_grant(uid, grants.learner_grant(uid))

        def role():
            role_ready.set()
            identity.set_role("race-user", "teacher")

        tasks = [asyncio.create_task(asyncio.to_thread(fn)) for fn in (grant, role)]
        assert await asyncio.to_thread(grant_ready.wait, 1)
        assert await asyncio.to_thread(role_ready.wait, 1)
        done, _ = await asyncio.wait(tasks, timeout=0.05)
        assert not done
        release.set()
        assert (await command).outcome == "applied"
        await asyncio.gather(*tasks)
        assert observations[:3] == [("source", True), ("activity", True), ("begin", True)]
        denied = await owner.availability(proof)
        assert not denied.available and denied.principal_id is None
    finally:
        release.set()
        await asyncio.gather(*tasks, return_exceptions=True)
        await owner.close()


@pytest.fixture
def legacy_book_app(monkeypatch):
    from fastapi import Depends, FastAPI
    from fastapi.testclient import TestClient

    from deeptutor.api.routers import auth as auth_router
    from deeptutor.api.routers import book as book_router
    from deeptutor.book.models import Book
    from deeptutor.book.storage import BookStorage
    from deeptutor.multi_user import identity
    from deeptutor.multi_user.book_permission import BookPermission
    from deeptutor.multi_user.paths import get_admin_path_service
    from deeptutor.services import auth
    from deeptutor.services.workspace.activity import WorkspaceActivityMiddleware

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "AUTH_SECRET", "fixture-native-policy-source")
    monkeypatch.setattr(auth_router, "AUTH_ENABLED", True)
    admin = identity.save_user("book-admin", "fixture", role="admin")
    user = identity.save_user("book-ordinary", "fixture", role="user")
    identity.set_book_permission("book-ordinary", BookPermission(books=(("bk_ordering", "read"),)))
    store = BookStorage(path_service=get_admin_path_service())
    store.save_book(Book(id="bk_ordering", title="Lock order"))
    app = FastAPI()
    app.add_middleware(WorkspaceActivityMiddleware)
    app.include_router(
        book_router.router,
        prefix="/api",
        dependencies=[Depends(auth_router.require_learning_surface)],
    )

    def headers(name, record):
        return {"Authorization": "Bearer " + auth.create_token(name, record["role"], record["id"])}

    with TestClient(app) as client:
        yield client, headers("book-admin", admin), headers("book-ordinary", user), store


@pytest.mark.parametrize("case", ["read", "normalize", "delete"])
def test_activity_bearing_legacy_book_request_never_waits_for_source_gate(
    legacy_book_app, case, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor
    import threading

    from deeptutor.multi_user import identity
    from deeptutor.services.responsibility.arbitration import CONTROL
    from deeptutor.services.workspace import activity

    client, admin, ordinary, store = legacy_book_app
    if case == "normalize":
        data = json.loads(identity.USERS_FILE.read_text())
        del data["book-ordinary"]["preset"]
        identity.USERS_FILE.write_text(json.dumps(data))
    before = identity.USERS_FILE.read_bytes()
    acquired = threading.Event()
    original_acquire = activity.acquire_activity

    def acquire(**kwargs):
        handle = original_acquire(**kwargs)
        acquired.set()
        return handle

    monkeypatch.setattr(activity, "acquire_activity", acquire)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with CONTROL.operation(object(), timeout=2):
            if case == "delete":
                request = pool.submit(client.delete, "/api/books/bk_ordering", headers=admin)
            else:
                request = pool.submit(client.get, "/api/books", headers=ordinary)
            assert acquired.wait(3), "real legacy workspace lease not acquired"
            response = request.result(timeout=2)
            assert response.status_code == (200 if case == "read" else 503)
            assert store.load_book("bk_ordering") is not None
            assert identity.USERS_FILE.read_bytes() == before
            if case == "delete":
                absent = pool.submit(client.delete, "/api/books/bk_absent", headers=admin)
                assert absent.result(timeout=2).status_code == 404
                unauthorized = pool.submit(
                    client.delete, "/api/books/bk_ordering", headers=ordinary
                )
                assert unauthorized.result(timeout=2).status_code == 404
    if case == "delete":
        assert client.delete("/api/books/bk_ordering", headers=admin).status_code == 200
        assert store.load_book("bk_ordering") is None
        assert "bk_ordering" not in identity.get_user("book-ordinary")["book_permission"]["books"]
    elif case == "normalize":
        assert client.get("/api/books", headers=ordinary).status_code == 200
        assert json.loads(identity.USERS_FILE.read_text())["book-ordinary"]["preset"] == "standard"

def test_empty_store_bootstrap_overlay_needs_no_source_write(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    from deeptutor.multi_user import identity
    from deeptutor.services.responsibility.arbitration import CONTROL

    monkeypatch.setattr(identity, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(identity, "USERS_FILE", tmp_path / "absent.json")
    monkeypatch.setattr(identity, "LEGACY_USERS_FILE", tmp_path / "legacy-absent.json")
    with ThreadPoolExecutor(max_workers=1) as pool, CONTROL.operation(object(), timeout=2):
        users = pool.submit(identity.load_users, "synthetic-operator", "fixture").result(timeout=2)
    assert users["synthetic-operator"]["id"] == "env-admin"
    assert not identity.USERS_FILE.exists()

