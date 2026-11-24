"""The WebSocket boundary must preserve omission separately from explicit null."""

import asyncio
import json
from types import SimpleNamespace

from fastapi import WebSocketDisconnect
import pytest

from deeptutor.api.routers.unified_ws import unified_websocket
from tests.app import test_turn_application_service as turn_fixtures
from tests.multi_user import conftest as account_fixtures

mu_isolated_root = account_fixtures.mu_isolated_root
submission_service = turn_fixtures.submission_service


@pytest.mark.asyncio
@pytest.mark.parametrize("binding", [{}, {"workspace_id": None}, {"workspace_id": "ws_test"}])
async def test_start_turn_preserves_workspace_and_parent_field_presence(monkeypatch, binding):
    captured = []

    async def authenticate(_ws):
        return None

    class Turns:
        async def start_turn(self, payload):
            captured.append(payload)
            return {"id": "chat"}, {"id": "turn"}

        async def subscribe_turn(self, *_args, **_kwargs):
            if False:
                yield None

    class Socket:
        app = SimpleNamespace(
            state=SimpleNamespace(application_container=SimpleNamespace(turns=Turns()))
        )

        def __init__(self):
            self.incoming = iter(
                [
                    {
                        "protocol_version": "2.0",
                        "type": "start_turn",
                        "content": "continue",
                        "session_id": "chat",
                        **binding,
                    },
                    {
                        "protocol_version": "2.0",
                        "type": "start_turn",
                        "content": "edit root",
                        "session_id": "chat",
                        "parent_message_id": None,
                        **binding,
                    },
                ]
            )

        async def accept(self):
            pass

        async def receive_text(self):
            try:
                return json.dumps(next(self.incoming))
            except StopIteration:
                raise WebSocketDisconnect()

        async def send_text(self, _text):
            pass

    monkeypatch.setattr("deeptutor.api.routers.auth.ws_require_auth", authenticate)
    await unified_websocket(Socket())
    assert len(captured) == 2
    for payload in captured:
        assert ("workspace_id" in payload) == ("workspace_id" in binding)
        if binding:
            assert payload["workspace_id"] == binding["workspace_id"]
    assert "parent_message_id" not in captured[0]
    assert captured[1]["parent_message_id"] is None


@pytest.mark.asyncio
async def test_native_user_restored_if_websocket_accept_fails(monkeypatch):
    from starlette.datastructures import QueryParams

    from deeptutor.api.routers import auth
    from deeptutor.multi_user.context import get_current_user_or_none

    class Socket:
        headers = {}
        query_params = QueryParams(
            "dt_workspace=&expected_workspace=&expected_principal=single-user"
        )
        url = SimpleNamespace(path="/ws")

        async def accept(self):
            assert get_current_user_or_none() is not None
            raise OSError("transport closed")

    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    before = get_current_user_or_none()
    with pytest.raises(OSError, match="transport closed"):
        await unified_websocket(Socket())
    assert get_current_user_or_none() is before


class NativeSocket:
    """In-process ASGI boundary with the real cookie and workspace installers."""

    def __init__(self, query, commands=(), cookies=None):
        from starlette.datastructures import QueryParams

        self.query_params = QueryParams(query)
        self.headers = {}
        self.cookies = cookies or {}
        self.url = SimpleNamespace(path="/ws")
        self.accepted = False
        self.closed = None
        self.frames = []
        self.commands = iter(commands)
        self.starts = []
        self.container_reads = 0

    @property
    def app(self):
        self.container_reads += 1
        return SimpleNamespace(
            state=SimpleNamespace(application_container=SimpleNamespace(turns=self))
        )

    async def start_turn(self, payload):
        from deeptutor.multi_user.context import get_current_user_or_none
        from deeptutor.services.workspace.context import get_workspace_scope

        self.starts.append(
            (get_current_user_or_none().id, get_workspace_scope().workspace_id, payload)
        )
        return {}, {"id": "deterministic-turn"}

    async def subscribe_turn(self, *_args, **_kwargs):
        if False:
            yield None

    async def accept(self):
        self.accepted = True

    async def close(self, code):
        self.closed = code

    async def receive_text(self):
        command = next(self.commands, None)
        if command is None:
            raise WebSocketDisconnect()
        return json.dumps({"protocol_version": "2.0", **command})

    async def send_text(self, text):
        self.frames.append(json.loads(text))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "query,code",
    [
        ("expected_workspace=&dt_workspace=", 1008),
        ("expected_principal=single-user&dt_workspace=", 1008),
        ("expected_workspace=&expected_principal=single-user", 1008),
        ("expected_workspace=&expected_principal=&dt_workspace=", 1008),
        ("expected_workspace=&expected_principal=user:local-admin&dt_workspace=", 1008),
        ("expected_workspace=named&expected_principal=single-user&dt_workspace=", 1008),
        ("expected_workspace=&expected_principal=single-user&dt_workspace=&dt_workspace=", 1008),
        (
            "expected_workspace=&expected_workspace=&expected_principal=single-user&dt_workspace=",
            1008,
        ),
        (
            "expected_workspace=&expected_principal=single-user&expected_principal=single-user&dt_workspace=",
            1008,
        ),
        ("expected_workspace=&expected_principal=" + "x" * 257 + "&dt_workspace=", 1008),
        ("expected_workspace=" + "x" * 257 + "&expected_principal=single-user&dt_workspace=", 1008),
        ("expected_workspace=&expected_principal=single-user&dt_workspace=" + "+" * 257, 1008),
        ("expected_workspace=&expected_principal=single-user&dt_workspace=missing", 4004),
    ],
)
async def test_upgrade_denial_restores_native_context_before_accept_or_container(
    monkeypatch, query, code
):
    from deeptutor.api.routers import auth
    from deeptutor.multi_user.context import get_current_user_or_none

    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    before = get_current_user_or_none()
    socket = NativeSocket(query)
    await unified_websocket(socket)
    assert socket.closed == code
    assert not socket.accepted and socket.container_reads == 0 and not socket.frames
    assert get_current_user_or_none() is before


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["single-user", "standard", "learner", "admin"])
@pytest.mark.parametrize("general", [True, False])
async def test_guarded_connection_runs_matching_start_in_installed_scope(
    mu_isolated_root, monkeypatch, mode, general
):
    from deeptutor.api.routers import auth
    from deeptutor.multi_user.context import get_current_user_or_none, reset_current_user
    from deeptutor.multi_user.grants import learner_grant, save_grant
    from deeptutor.services import auth as tokens
    from deeptutor.services.workspace import get_content_workspace_service

    enabled = mode != "single-user"
    uid = "local-admin" if mode in {"admin", "single-user"} else f"fixture-{mode}"
    role = "admin" if mode == "admin" else "user"
    from deeptutor.multi_user import identity

    monkeypatch.setattr(auth, "AUTH_ENABLED", enabled)
    monkeypatch.setattr(tokens, "AUTH_SECRET", "fixture-only-local-signing-secret")
    token = tokens.create_token(uid, role=role, user_id=uid)
    before = get_current_user_or_none()
    installed = auth._install_current_user(tokens.decode_token(token) if enabled else None)
    try:
        if mode == "learner":
            identity.USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
            identity.USERS_FILE.write_text(
                json.dumps(
                    {
                        uid: {
                            "id": uid,
                            "role": role,
                            "preset": "learner",
                            "disabled": False,
                            "hash": "fixture-only",
                        }
                    }
                ),
                encoding="utf-8",
            )
            grant = learner_grant(uid)
            grant["learning_policy"]["allowed_capabilities"] = ["chat"]
            grant["learning_policy"]["default_capability"] = "chat"
            save_grant(uid, grant)
        service = get_content_workspace_service()
        raw = (
            service.general_binding().workspace_id
            if general
            else service.create_workspace("Test notes")["workspace_id"]
        )
    finally:
        reset_current_user(installed)
    canonical = "" if general else raw
    query = {
        "dt_workspace": raw,
        "expected_workspace": canonical,
        "expected_principal": f"user:{uid}" if enabled else "single-user",
    }
    commands = [
        {"type": "message", "content": "inherit"},
        {"type": "start_turn", "content": "exact", "workspace_id": canonical},
        {"type": "start_turn", "content": "general", "workspace_id": None},
        {"type": "message", "content": "scope changed", "workspace_id": "different"},
    ]
    socket = NativeSocket(query, commands, {auth._COOKIE_NAME: token} if enabled else {})
    await unified_websocket(socket)
    assert socket.accepted and socket.container_reads == 1
    assert get_current_user_or_none() is before
    assert [row[2]["content"] for row in socket.starts] == (
        ["inherit", "exact", "general"] if general else ["inherit", "exact"]
    )
    assert all(row[:2] == (uid, canonical) for row in socket.starts)
    assert "workspace_id" not in socket.starts[0][2]
    assert [frame["error_code"] for frame in socket.frames] == ["start_turn_rejected"] * (
        1 if general else 2
    )


@pytest.mark.asyncio
async def test_ordinary_bad_cookie_keeps_native_denial(monkeypatch):
    from deeptutor.api.routers import auth

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    socket = NativeSocket("")
    await unified_websocket(socket)
    assert socket.closed == 4001 and not socket.accepted and socket.container_reads == 0


@pytest.mark.asyncio
async def test_guarded_archive_and_native_setup_failure_restore_user(monkeypatch, mu_isolated_root):
    from deeptutor.api.routers import auth
    from deeptutor.multi_user.context import get_current_user_or_none
    from deeptutor.services.workspace import get_content_workspace_service

    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    before = get_current_user_or_none()
    from deeptutor.multi_user.context import reset_current_user

    installed = auth._install_current_user(None)
    try:
        catalog = get_content_workspace_service()
        archived = catalog.create_workspace("Previous notes")["workspace_id"]
        catalog.update_workspace(archived, archived=True)
    finally:
        reset_current_user(installed)
    socket = NativeSocket(
        {
            "dt_workspace": archived,
            "expected_workspace": archived,
            "expected_principal": "single-user",
        }
    )
    await unified_websocket(socket)
    assert get_current_user_or_none() is before
    assert socket.closed == 1008 and not socket.accepted and socket.container_reads == 0

    class UnavailableContainer(NativeSocket):
        @property
        def app(self):
            raise RuntimeError("fixture container unavailable")

    socket = UnavailableContainer(
        {"dt_workspace": "", "expected_workspace": "", "expected_principal": "single-user"}
    )
    with pytest.raises(RuntimeError, match="fixture container unavailable"):
        await unified_websocket(socket)
    assert socket.accepted and get_current_user_or_none() is before


@pytest.mark.asyncio
async def test_guarded_start_materializes_one_native_submission_with_real_turn_service(
    monkeypatch, submission_service
):
    from deeptutor.api.routers import auth

    service, store, _coordinator, _registry, calls = submission_service
    monkeypatch.setattr(auth, "AUTH_ENABLED", False)
    done = asyncio.Event()

    class Connection(NativeSocket):
        @property
        def app(self):
            return SimpleNamespace(
                state=SimpleNamespace(application_container=SimpleNamespace(turns=service))
            )

        async def receive_text(self):
            try:
                return await super().receive_text()
            except WebSocketDisconnect:
                await asyncio.wait_for(done.wait(), timeout=10)
                raise

        async def send_text(self, text):
            await super().send_text(text)
            if self.frames[-1]["type"] == "done":
                done.set()

    socket = Connection(
        {"dt_workspace": "", "expected_workspace": "", "expected_principal": "single-user"},
        [
            {
                "type": "start_turn",
                "content": "Changed scope",
                "workspace_id": "different",
                "client_submission_id": "not-admitted",
            },
            {
                "type": "start_turn",
                "content": "One reviewed turn",
                "workspace_id": "",
                "client_submission_id": "reviewed-only",
            },
        ],
    )
    await unified_websocket(socket)
    assert socket.frames[0]["error_code"] == "start_turn_rejected"
    assert calls["count"] == 1 and len(await store.list_sessions()) == 1
    assert await store.submission_turn("not-admitted") is None
    admitted = await store.submission_turn("reviewed-only")
    terminal = next(frame for frame in socket.frames if frame["type"] == "done")
    assert terminal["turn_id"] == admitted["id"]
    messages = await store.get_messages(terminal["session_id"])
    assert [row["role"] for row in messages] == ["user", "assistant"]
    assert messages[0]["content"] == "One reviewed turn"
    assert terminal["metadata"]["user_message_id"] == messages[0]["id"]
    assert terminal["metadata"]["assistant_message_id"] == messages[1]["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("expectation", ["user:previous", "single-user"])
async def test_named_upgrade_compares_the_installed_cookie_actor_before_accept(
    mu_isolated_root, monkeypatch, expectation
):
    from deeptutor.api.routers import auth
    from deeptutor.multi_user.context import get_current_user_or_none
    from deeptutor.services import auth as tokens

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(tokens, "AUTH_SECRET", "ephemeral-native-upgrade-test")
    token = tokens.create_token("current", user_id="current")
    socket = NativeSocket(
        {"dt_workspace": "", "expected_workspace": "", "expected_principal": expectation},
        cookies={auth._COOKIE_NAME: token},
    )
    before = get_current_user_or_none()
    await unified_websocket(socket)
    assert not socket.accepted and socket.closed == 1008
    assert socket.container_reads == 0 and not socket.frames
    assert get_current_user_or_none() is before
