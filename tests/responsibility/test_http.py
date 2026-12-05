"""Real native auth and scoped SQLite through the six public v1 routes."""

import asyncio
import base64
from contextlib import asynccontextmanager
import json
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio

from tests.responsibility.test_owner import admit

PREFIX = "/api/responsibilities/v1"


@asynccontextmanager
async def evaluation_http(
    tmp_path,
    write_marker,
    monkeypatch,
    *,
    mode="evaluation",
    occurrence_clock=None,
    roles=("user", "user"),
):
    from deeptutor.api.routers import auth as auth_router
    from deeptutor.api.routers import (
        responsibilities,
        responsibility_computer,
        responsibility_effects,
        responsibility_memory,
        responsibility_occurrences,
        responsibility_u2,
    )
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.multi_user import identity
    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.services import auth
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.responsibility.stream import StreamRegistry
    from deeptutor.services.workspace.activity import WorkspaceActivityMiddleware

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth, "AUTH_SECRET", "synthetic-lifecycle-http-fixture")
    monkeypatch.setattr(auth_router, "AUTH_ENABLED", True)
    identity.save_user("synthetic-http-bootstrap", "fixture", role="admin")
    users = []
    headers = []
    for role in roles:
        name = "http-" + uuid4().hex
        record = identity.save_user(name, "fixture", role=role)
        token = auth.create_token(name, role, record["id"])
        users.append(user_from_token_payload(auth.decode_token(token)))
        headers.append({"Authorization": "Bearer " + token})
    if mode == "evaluation":
        write_marker([user.id for user in users])
    access = NativeResponsibilityAccess()

    def new_owner():
        return ResponsibilityOwner(
            tmp_path,
            {"mode": mode, "profile": "evaluation-v1" if mode != "off" else None},
            workers=1,
            reload=False,
            native_enabled=access.enabled,
            access=access,
            occurrence_clock=occurrence_clock,
        )

    owner = new_owner()
    app = FastAPI()
    app.state.application_container = SimpleNamespace(
        responsibility_owner=owner, responsibility_access=access
    )
    app.state.responsibility_streams = StreamRegistry()
    app.add_middleware(WorkspaceActivityMiddleware)
    app.include_router(responsibilities.router)
    app.include_router(responsibility_effects.router)
    app.include_router(responsibility_memory.router)
    app.include_router(responsibility_computer.router)
    app.include_router(responsibility_occurrences.router)
    app.include_router(responsibility_u2.router)
    await owner.start()
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test" + PREFIX + "/",
            headers=headers[0],
        ) as client:
            surface = SimpleNamespace(
                app=app,
                client=client,
                owner=owner,
                users=users,
                headers=headers,
                db=tmp_path / "data/system/aven/responsibilities.sqlite3",
            )

            async def restart():
                nonlocal owner
                await owner.close()
                owner = new_owner()
                app.state.application_container.responsibility_owner = surface.owner = owner
                await owner.start()

            surface.restart = restart
            yield surface
    finally:
        app.state.responsibility_streams.close()
        await owner.close()


@pytest_asyncio.fixture(name="surface")
async def lifecycle_http_fixture(tmp_path, write_marker, monkeypatch, require_qualified_storage):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))
    async with evaluation_http(tmp_path, write_marker, monkeypatch) as instance:
        yield instance


def error(response, status, outcome):
    assert response.status_code == status, response.text
    value = response.json()
    assert set(value) == {"protocol_version", "error"}
    assert value["protocol_version"] == "1.0"
    assert value["error"]["outcome"] == outcome
    return value["error"]["code"]


@pytest.mark.asyncio
async def test_http_lifecycle_scope_versions_and_historical_dispositions(surface):
    c = surface.client
    assert (await c.get("availability")).json()["principal_id"] == surface.users[0].id
    item = admit().model_dump(mode="json")
    response = await c.post("commands", json=item)
    assert response.status_code == 200, response.text
    original = response.json()
    rid = original["record"]["responsibility_id"]
    assert original["record"]["state"] == "waiting"
    replay = await c.post("commands", json=item)
    assert replay.json() == original
    assert replay.headers["x-responsibility-duplicate"] == "true"
    changed = {**item, "command": {**item["command"], "request_id": str(uuid4())}}
    assert error(await c.post("commands", json=changed), 409, "not_applied") == "command_conflict"
    control = dict(
        operation="pause",
        responsibility_id=rid,
        expected_record_version=2,
        expected_scope_version=1,
        expected_control_version=1,
    )
    for field in ("expected_record_version", "expected_scope_version", "expected_control_version"):
        stale = dict(command={**control, field: 9}, protocol_version="1.0", command_id=str(uuid4()))
        rejection = await c.post("commands", json=stale)
        assert rejection.status_code == 409 and rejection.json()["outcome"] == "rejected"
        assert (await c.get("commands/" + stale["command_id"])).json() == rejection.json()
    paused = await c.post("commands", json={**item, "command_id": str(uuid4()), "command": control})
    current = paused.json()["record"]
    assert (current["state"], current["control_version"]) == ("paused", 2)
    assert (await c.get("snapshot")).json()["records"] == [current]
    detail = (await c.get(f"responsibilities/{rid}?history_limit=1")).json()
    assert detail["record"] == current and len(detail["history"]) == 1
    assert detail["history_next_before"] is not None
    error(await c.get(f"responsibilities/{rid}?history_limit=101"), 422, "not_applied")
    error(await c.get(f"responsibilities/{rid}?history_limit=1.0"), 422, "not_applied")
    error(await c.get(f"responsibilities/{rid}?history_before=2.0"), 422, "not_applied")
    assert (await c.get("commands/" + item["command_id"])).json() == original
    other = surface.headers[1]
    error(await c.get("commands/" + item["command_id"], headers=other), 503, "unknown")
    error(await c.get("responsibilities/" + rid, headers=other), 404, "not_applied")
    assert (await c.get("snapshot", headers=surface.headers[1])).json()["records"] == []


@pytest.mark.asyncio
async def test_strict_bounded_json_before_validation(surface):
    c = surface.client
    good = admit().model_dump(mode="json")
    for body in (
        '{"protocol_version":"bad",' + json.dumps(good)[1:],
        json.dumps({**good, "protocol_version": "2.0"}),
        json.dumps({**good, "actor": "other"}),
        json.dumps({**good, "command_id": "invalid"}),
        '{"command":1,"command":2}',
        '{"v":NaN}',
        '{"v":Infinity}',
        "[]",
        '{"x":"\\ud800"}',
        "[" * 1500,
    ):
        error(await c.post("commands", content=body.encode()), 422, "not_applied")

    async def oversized():
        yield b" " * 32000
        yield b" " * 1024
        pytest.fail("reader consumed a chunk beyond the configured limit")

    error(
        await c.post("commands", content=oversized(), headers={"content-length": "2"}),
        422,
        "not_applied",
    )
    assert (await c.get("snapshot")).json()["records"] == []
    padded = json.dumps(good).encode().ljust(32768)
    error(await c.post("commands", content=padded + b" "), 422, "not_applied")
    assert (await c.post("commands", content=padded)).status_code == 200


@pytest.mark.asyncio
async def test_lookup_failure_before_and_after_owner_never_proves_absence(surface):
    from deeptutor.multi_user import grants

    c = surface.client
    item = admit().model_dump(mode="json")
    result = (await c.post("commands", json=item)).json()
    path = "commands/" + item["command_id"]
    # An invalid header must override the valid cookie.
    token = surface.headers[0]["Authorization"].split()[1]
    c.cookies.set("dt_token", token)
    assert (
        error(await c.get(path, headers={"Authorization": "Bearer expired"}), 401, "unknown")
        == "authentication_required"
    )
    assert (await c.get(path, headers={"Authorization": ""})).json() == result
    uid = surface.users[0].id
    grants.save_grant(uid, grants.learner_grant(uid))
    assert error(await c.get(path), 403, "unknown") == "access_denied"
    assert uid not in (await c.get(path)).text
    grants.save_grant(uid, grants.empty_grant(uid))
    assert (await c.get(path)).json() == result
    error(
        await c.get(path + "?dt_workspace=invalid", headers={"x-deeptutor-workspace": "other"}),
        422,
        "unknown",
    )
    error(await c.get("commands/invalid"), 422, "unknown")


@pytest.mark.asyncio
async def test_archived_and_foreign_workspaces(surface):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.workspace import get_content_workspace_service
    from deeptutor.services.workspace.activity import data_activity

    with user_context(surface.users[0]):
        catalog = get_content_workspace_service()
        ws = catalog.create_workspace("Scoped")["workspace_id"]
    headers = {"x-deeptutor-workspace": ws}
    c = surface.client
    item = admit().model_dump(mode="json")
    assert (await c.post("commands", json=item, headers=headers)).status_code == 200
    assert (await c.get("snapshot")).json()["records"] == []
    error(await c.get("commands/" + item["command_id"]), 503, "unknown")
    with user_context(surface.users[0]), data_activity(exclusive=True):
        catalog.update_workspace(ws, archived=True)
    assert len((await c.get("snapshot", headers=headers)).json()["records"]) == 1
    error(
        await c.post("commands", json=admit().model_dump(mode="json"), headers=headers),
        403,
        "not_applied",
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["off", "unsupported"])
async def test_disabled_or_unavailable(tmp_path, write_marker, monkeypatch, mode):
    async with evaluation_http(tmp_path, write_marker, monkeypatch, mode=mode) as s:
        availability = (await s.client.get("availability")).json()
        assert availability["available"] is False and availability["principal_id"] is None
        error(await s.client.get("snapshot"), 503, "not_applied")
        error(await s.client.get("commands/" + str(uuid4())), 503, "unknown")
        assert not s.db.exists()


@pytest.mark.asyncio
async def test_inspection_preserves_reads_and_rejects_new_commands(surface, tmp_path):
    from deeptutor.services.responsibility.owner import ResponsibilityOwner

    item = admit().model_dump(mode="json")
    original = (await surface.client.post("commands", json=item)).json()
    await surface.owner.close()
    container = surface.app.state.application_container
    owner = ResponsibilityOwner(
        tmp_path,
        {"mode": "inspection", "profile": "evaluation-v1"},
        workers=1,
        reload=False,
        native_enabled=container.responsibility_access.enabled,
        access=container.responsibility_access,
    )
    container.responsibility_owner = owner
    try:
        await owner.start()
        status = (await surface.client.get("availability")).json()
        assert status["available"] and status["read_only"] and status["mode"] == "inspection"
        assert (await surface.client.get("commands/" + item["command_id"])).json() == original
        assert (await surface.client.get("snapshot")).json()["records"] == [original["record"]]
        response = await surface.client.post("commands", json=admit().model_dump(mode="json"))
        assert error(response, 503, "not_applied") == "read_only"
        mismatched = await surface.client.post(
            "commands",
            json=admit().model_dump(mode="json"),
            headers={"X-Responsibility-Context": "wrong"},
        )
        assert error(mismatched, 403, "not_applied") == "scope_denied"
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_auth_disabled_off_never_exposes_fallback_admin(tmp_path, write_marker, monkeypatch):
    from deeptutor.api.routers import auth as auth_router
    from deeptutor.services import auth

    async with evaluation_http(tmp_path, write_marker, monkeypatch, mode="off") as surface:
        monkeypatch.setattr(auth, "AUTH_ENABLED", False)
        monkeypatch.setattr(auth_router, "AUTH_ENABLED", False)
        surface.client.headers.pop("authorization")
        metadata = await surface.client.get("availability")
        assert metadata.status_code == 200
        assert metadata.json()["principal_id"] is metadata.json()["workspace_id"] is None
        assert not metadata.json()["available"]
        error(await surface.client.get("snapshot"), 503, "not_applied")
        assert not surface.db.parent.exists()


@pytest.mark.asyncio
async def test_postcommit_storage_failure_is_unknown_then_resolves(surface, monkeypatch):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    item = admit().model_dump(mode="json")
    commit = SQLiteLedger._commit

    def cut(ledger):
        commit(ledger)
        raise OSError("lost commit acknowledgement")

    with monkeypatch.context() as m:
        m.setattr(SQLiteLedger, "_commit", cut)
        response = await surface.client.post("commands", json=item)
    assert error(response, 503, "unknown") == "storage_outcome_unknown"
    assert response.json()["error"]["command_id"] == item["command_id"]
    result = (await surface.client.get("commands/" + item["command_id"])).json()
    assert result["outcome"] == "applied" and result["last_seq"] == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("cut", ["corrupt_catalog", "active_migration"])
async def test_native_workspace_outage_is_sanitized_and_inconclusive(surface, cut):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.workspace import get_content_workspace_service

    item = admit().model_dump(mode="json")
    accepted = (await surface.client.post("commands", json=item)).json()
    path = "commands/" + item["command_id"]
    with user_context(surface.users[0]):
        catalog = get_content_workspace_service()
        catalog.create_workspace("Catalog failure fixture")
        db = catalog._catalog_file()
    async with AsyncClient(
        transport=ASGITransport(app=surface.app, raise_app_exceptions=False),
        base_url=surface.client.base_url,
        headers=surface.headers[0],
    ) as c:
        if cut == "corrupt_catalog":
            backup = db.rename(db.with_suffix(".original"))
            db.write_bytes(b"private fixture data, not a catalog")
        else:
            # A real retained migration flag from another host must refuse
            # resolution without attempting to probe or signal a local PID.
            with user_context(surface.users[0]), catalog._catalog_connection() as connection:
                connection.execute(
                    "INSERT INTO metadata VALUES ('migration', ?)",
                    (json.dumps({"host": "synthetic-remote", "pid": 731}),),
                )
        try:
            reads = await c.get(path)
            write = await c.post("commands", json=admit().model_dump(mode="json"))
            assert error(reads, 503, "unknown") in {
                "operation_unavailable",
                "workspace_unavailable",
            }
            error(write, 503, "not_applied")
            for response in (reads, write):
                assert not any(
                    unsafe in response.text
                    for unsafe in (
                        str(db),
                        surface.users[0].id,
                        "migration",
                        "not a database",
                        "sqlite",
                    )
                )
        finally:
            if cut == "corrupt_catalog":
                db.unlink()
                backup.rename(db)
            else:
                with user_context(surface.users[0]), catalog._catalog_connection() as connection:
                    connection.execute("DELETE FROM metadata WHERE key='migration'")
    assert (await surface.client.get(path)).json() == accepted
    assert (await surface.client.get("snapshot")).json()["records"] == [accepted["record"]]
    assert (
        error(await surface.client.get(path, params={"dt_workspace": "ws_missing"}), 403, "unknown")
        == "access_denied"
    )


@pytest.mark.asyncio
async def test_unexpected_error_after_actual_command_preserves_uncertainty(surface, monkeypatch):
    item = admit().model_dump(mode="json")
    submit = surface.owner.command_with_metadata

    async def cut_after_return(*args):
        await submit(*args)
        raise OSError("private post-commit failure")

    monkeypatch.setattr(surface.owner, "command_with_metadata", cut_after_return)
    async with AsyncClient(
        transport=ASGITransport(app=surface.app, raise_app_exceptions=False),
        base_url=surface.client.base_url,
        headers=surface.headers[0],
    ) as c:
        response = await c.post("commands", json=item)
        assert error(response, 503, "unknown") == "operation_unavailable"
        assert "private" not in response.text
        assert (await c.get("commands/" + item["command_id"])).json()["outcome"] == "applied"


@pytest.mark.asyncio
async def test_disconnect_after_commit_returns_original_result(surface):
    # Drop ASGI response delivery at response.start, after the actual commit.
    async def lost_reply(scope, receive, send):
        async def drop(message):
            if message["type"] == "http.response.start":
                raise ConnectionResetError("lost reply")
            await send(message)

        await surface.app(scope, receive, drop)

    item = admit().model_dump(mode="json")
    async with AsyncClient(
        transport=ASGITransport(app=lost_reply), base_url="http://test", headers=surface.headers[0]
    ) as client:
        with pytest.raises(ConnectionResetError):
            await client.post(PREFIX + "/commands", json=item)
    recovered = await surface.client.get("commands/" + item["command_id"])
    assert recovered.status_code == 200 and recovered.json()["outcome"] == "applied"
    assert (await surface.client.get("snapshot")).json()["last_seq"] == 1


@pytest.mark.asyncio
async def test_unseen_original_remains_unknown_until_same_command_commits(surface):
    item = admit().model_dump(mode="json")
    path = "commands/" + item["command_id"]
    response = await surface.client.get(path)
    error(response, 503, "unknown")
    assert response.json()["error"]["command_id"] == item["command_id"]
    accepted = await surface.client.post("commands", json=item)
    assert accepted.status_code == 200
    assert (await surface.client.get(path)).json() == accepted.json()


@pytest.mark.asyncio
async def test_explicit_empty_context_denies_snapshot(surface):
    response = await surface.client.get("snapshot", headers={"X-Responsibility-Context": ""})
    assert error(response, 403, "not_applied") == "scope_denied"


@pytest.mark.asyncio
async def test_partial_body_read_does_not_settle_original(surface):
    item = admit().model_dump(mode="json")
    body = json.dumps(item).encode()
    receiving, complete = asyncio.Event(), asyncio.Event()

    async def partial_body():
        yield body[:1]
        receiving.set()
        await complete.wait()
        yield body[1:]

    post = asyncio.create_task(surface.client.post("commands", content=partial_body()))
    try:
        await asyncio.wait_for(receiving.wait(), timeout=5)
        path = "commands/" + item["command_id"]
        error(await surface.client.get(path), 503, "unknown")
    finally:
        complete.set()
        accepted = await post
    assert accepted.status_code == 200
    assert (await surface.client.get(path)).json() == accepted.json()
    assert (await surface.client.get("snapshot")).json()["last_seq"] == 1


@pytest.mark.asyncio
async def test_late_original_resolves_after_same_store_restart(surface, tmp_path):
    from deeptutor.services.responsibility.owner import ResponsibilityOwner

    c = surface.client
    item = admit().model_dump(mode="json")
    path = "commands/" + item["command_id"]
    before = (await c.get("snapshot")).json()
    error(await c.get(path), 503, "unknown")
    await surface.owner.close()
    container = surface.app.state.application_container
    replacement = ResponsibilityOwner(
        tmp_path,
        {"mode": "evaluation", "profile": "evaluation-v1"},
        workers=1,
        reload=False,
        native_enabled=container.responsibility_access.enabled,
        access=container.responsibility_access,
    )
    container.responsibility_owner = replacement
    try:
        await replacement.start()
        assert before == (await c.get("snapshot")).json()
        error(await c.get(path), 503, "unknown")
        result = await c.post("commands", json=item)
        assert result.status_code == 200
        assert result.json() == (await c.get(path)).json()
        assert (await c.get("snapshot")).json()["last_seq"] == 1
    finally:
        await replacement.close()


@pytest.mark.asyncio
async def test_reviewed_context_checked_against_authenticated_native_store(surface):
    c = surface.client
    context = (await c.get("availability")).json()
    fields = [
        1,
        context["principal_id"],
        context["workspace_id"],
        context["instance_id"],
        context["store_epoch"],
    ]
    assert fields[2] == ""

    def encode(values):
        data = json.dumps(values, separators=(",", ":"), ensure_ascii=False).encode()
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    header = "X-Responsibility-Context"
    value = encode(fields)
    reviewed = {header: value}
    cut = (await c.get("snapshot", headers=reviewed)).json()
    assert cut == (await c.get("snapshot")).json()
    for index, different in [(2, "ws_different"), (3, str(uuid4())), (4, str(uuid4()))]:
        other = fields.copy()
        other[index] = different
        response = await c.get("snapshot", headers={header: encode(other)})
        assert error(response, 403, "not_applied") == "scope_denied"
    for supplied in [
        [(header, value), (header, value)],
        [(header, value + "=")],
        [(header, "!" * 2049)],
        [(header, "%%%")],
        [(header, encode([True, *fields[1:]]))],
    ]:
        refused = await c.get("snapshot", headers=supplied)
        assert error(refused, 403, "not_applied") == "scope_denied"
        assert value not in refused.text

    envelope = admit().model_dump(mode="json")
    original = (await c.post("commands", json=envelope, headers=reviewed)).json()
    path = "commands/" + envelope["command_id"]
    detail_path = "responsibilities/" + original["record"]["responsibility_id"]
    assert (await c.get(path, headers=reviewed)).json() == original
    assert (await c.get(detail_path, headers=reviewed)).status_code == 200

    # Authentic native second session in the same default workspace.
    c.headers.pop("authorization")
    c.cookies.set("dt_token", surface.headers[1]["Authorization"].split()[1])
    native = (await c.get("availability")).json()
    assert native["principal_id"] == surface.users[1].id and native["workspace_id"] == ""
    native_cut = (await c.get("snapshot")).json()
    for route in ("snapshot", detail_path, path):
        response = await c.get(route, headers=reviewed)
        assert error(response, 403, "unknown" if route == path else "not_applied") == "scope_denied"
    refused = await c.post("commands", json=admit().model_dump(mode="json"), headers=reviewed)
    assert error(refused, 403, "not_applied") == "scope_denied"
    assert (
        error(await c.get("events", params={"cursor": cut["cursor"]}), 403, "not_applied")
        == "scope_denied"
    )
    assert native_cut == (await c.get("snapshot")).json()
    assert (await c.get(path, headers={**surface.headers[0], **reviewed})).json() == original


@pytest.mark.asyncio
async def test_test_message_cost_opt_in_keeps_tracking_store_unsupported(surface):
    response = await surface.client.post("commands", json=admit().model_dump(mode="json"))
    assert response.status_code == 200, response.text
    record = response.json()["record"]
    path = f"responsibilities/{record['responsibility_id']}/effects/{uuid4()}"
    for query in (
        "",
        "?include_decision=true&include_cost=true",
        "?include_decision=true&include_review_expiry=true",
        "?include_decision=true&include_cost=true&include_review_expiry=true",
    ):
        assert (
            error(await surface.client.get(path + query), 404, "not_applied")
            == "effects_unsupported"
        )
