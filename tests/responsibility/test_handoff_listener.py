"""Private worker listener: bind rule, lifecycle, credentials, sequence and transport.

The real listener serves a real version 2 owner (fake native access, as in
test_handoff_owner.py) on 127.0.0.1. Requests are raw http.client exchanges,
plus the unchanged synthetic planner client driven against the real listener.
"""

import asyncio
from contextlib import asynccontextmanager
import http.client
import json
import socket
from types import SimpleNamespace
import uuid

from fastapi import FastAPI
import pytest
import pytest_asyncio

from deeptutor.workers import handoff_wire as wire
from tests.responsibility.conftest import handoff_registration
from tests.responsibility.test_handoff_owner import Clock, FakeAccess, admitted, owner_v
from tests.responsibility.test_owner import actor

PROTOCOL = "1.0"


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.mark.asyncio
async def test_single_bound_listener_needs_no_platform_version_command(
    tmp_path, registered, monkeypatch
):
    import platform

    from deeptutor.api.responsibility_worker_listener import start_worker_listener

    reg = registered()
    owner = owner_v(tmp_path)
    await owner.start()
    listener = None
    try:

        def no_version_probe():
            raise AssertionError("single-worker socket startup queried the platform version")

        with monkeypatch.context() as patch:
            patch.setattr(platform, "system", no_version_probe)
            listener = await start_worker_listener(owner, owner.handoff_binding())
            assert listener.address == ("127.0.0.1", reg.port)
            assert listener._server.started
        await listener.close()
        listener = None
        # The exact registered port can be acquired again after clean shutdown.
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            probe.bind(("127.0.0.1", reg.port))
        finally:
            probe.close()
    finally:
        if listener is not None:
            await listener.close()
        await owner.close()


@pytest.fixture
def registered(tmp_path, write_marker, write_registration, require_qualified_storage):
    """Write a marker and a version 2 registration on a free loopback port."""
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))

    def make(uids=("u_one",)):
        marker = write_marker(uids)
        data = handoff_registration(
            json.loads(marker.read_text()), port=free_port(), workers=("w_alpha", "w_beta")
        )
        write_registration(marker, data)
        return SimpleNamespace(
            marker=marker,
            data=data,
            port=data["listener_port"],
            secrets={w["worker_id"]: w["secret"] for w in data["workers"]},
        )

    return make


class Wrapped:
    """Owner worker port with optional fault points; everything else delegates."""

    def __init__(self, owner):
        self._owner, self.faults, self.calls = owner, {}, []

    def __getattr__(self, name):
        return getattr(self._owner, name)

    def _wrap(name):
        async def call(self, *args):
            self.calls.append(name)
            fault = self.faults.get(name)
            if fault is not None and fault.get("before"):
                raise fault["before"]
            result = await getattr(self._owner, name)(*args)
            if fault is not None and fault.get("after"):
                exc = fault.pop("after")
                raise exc
            return result

        return call

    worker_hello = _wrap("worker_hello")
    worker_discover = _wrap("worker_discover")
    worker_command = _wrap("worker_command")
    worker_renew = _wrap("worker_renew")
    worker_result = _wrap("worker_result")


@pytest_asyncio.fixture
async def served(tmp_path, registered):
    from deeptutor.api.responsibility_worker_listener import start_worker_listener

    reg = registered()
    clock = Clock()
    owner = owner_v(tmp_path, access=FakeAccess(), clock=clock)
    await owner.start()
    port = Wrapped(owner)
    listener = await start_worker_listener(port, owner.handoff_binding())
    try:
        yield SimpleNamespace(owner=owner, port=port, listener=listener, reg=reg, clock=clock)
    finally:
        await listener.close()
        await owner.close()


def exchange(port, path, body=b"", headers=None, method="POST"):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.request(method, path, body, headers or {})
        response = connection.getresponse()
        return response.status, response.getheader("X-Aven-Signature"), response.read()
    finally:
        connection.close()


def encode(value):
    return json.dumps(value, separators=(",", ":")).encode()


class Raw:
    """A hand-driven worker: exact headers and signatures, no retries."""

    def __init__(self, reg, worker="w_alpha", secret=None):
        self.reg, self.worker = reg, worker
        self.secret = secret or reg.secrets[worker]
        self.instance = self.incarnation = None
        self.sequence = 0

    def challenge(self, headers=None):
        body = encode({"protocol_version": PROTOCOL, "worker_id": self.worker})
        status, signature, payload = exchange(
            self.reg.port,
            wire.PATH_PREFIX + "challenge",
            body,
            {"X-Aven-Worker": self.worker, "X-Aven-Sequence": "0", **(headers or {})},
        )
        return status, signature, payload

    def hello(self, challenge=None):
        if challenge is None:
            status, _, payload = self.challenge()
            assert status == 200, payload
            challenge = json.loads(payload)["challenge"]
        status, signature, payload, request_signature = self.send(
            "hello", {"protocol_version": PROTOCOL}, sequence=0, challenge=challenge
        )
        if status == 200:
            value = json.loads(payload)
            self.instance, self.incarnation = value["instance_id"], value["owner_incarnation"]
            self.sequence = 0
        return status, signature, payload, request_signature

    def send(
        self, op, value, *, sequence=None, challenge=None, headers=None, body=None, secret=None
    ):
        path = wire.PATH_PREFIX + op
        data = encode(value) if body is None else body
        if op == "hello":
            instance = incarnation = None
        else:
            instance, incarnation = self.instance, self.incarnation
            if sequence is None:
                self.sequence += 1
                sequence = self.sequence
        request_signature = wire.sign(
            secret or self.secret,
            wire.request_string(
                "POST", path, self.worker, instance, incarnation, sequence, challenge, data
            ),
        )
        sent = {
            "Content-Type": "application/json",
            "X-Aven-Worker": self.worker,
            "X-Aven-Instance": instance or "-",
            "X-Aven-Incarnation": incarnation or "-",
            "X-Aven-Sequence": str(sequence),
            "X-Aven-Signature": request_signature,
        }
        if challenge is not None:
            sent["X-Aven-Challenge"] = challenge
        sent.update(headers or {})
        status, signature, payload = exchange(self.reg.port, path, data, sent)
        return status, signature, payload, request_signature

    def signed_by_listener(
        self, status, signature, payload, request_signature, sequence, instance="current"
    ):
        instance = self.instance if instance == "current" else instance
        message = wire.response_string(
            self.worker, instance, sequence, status, payload, request_signature
        )
        return wire.verify(self.secret, message, signature)


def code_of(payload):
    value = json.loads(payload)
    assert set(value) == {"protocol_version", "error"}
    return value["error"]["code"], value["error"]["outcome"]


async def threaded(function, *args, **kwargs):
    return await asyncio.to_thread(function, *args, **kwargs)


# Listener lifecycle (evidence 12)


@pytest.mark.asyncio
async def test_listener_binds_127_0_0_1_on_registered_port_only(served):
    assert served.listener.address == ("127.0.0.1", served.reg.port)
    assert served.owner.handoff_binding().listener_port == served.reg.port
    with pytest.raises(OSError):
        await threaded(socket.create_connection, ("127.0.0.2", served.reg.port), 2)
    status, signature, _ = await threaded(Raw(served.reg).challenge)
    assert status == 200 and signature


@asynccontextmanager
async def minimal_running(app, container):
    """The real start order without the unrelated application services."""
    from deeptutor.api import main

    await container.start()
    await main._start_worker_listener(app, container)
    app.state.ready = True
    yield


def container_for(owner, order, **extra):
    async def close():
        order.append("container")
        await owner.close()

    async def close_pilot():
        return None

    return SimpleNamespace(
        responsibility_owner=owner,
        start=owner.start,
        close=close,
        learning_offers=SimpleNamespace(close=close_pilot),
        study_reviews=SimpleNamespace(close=close_pilot),
        **extra,
    )


@pytest.mark.asyncio
async def test_listener_not_started_for_v1_store(
    tmp_path, write_marker, monkeypatch, require_qualified_storage
):
    from deeptutor.api import main
    from tests.responsibility.test_runtime_profile import owner_for

    write_marker()
    owner = owner_for(tmp_path, access=FakeAccess())
    app = FastAPI()
    app.state.application_container = container_for(owner, [])
    monkeypatch.setattr(main, "_running_application", minimal_running)
    async with main.lifespan(app):
        assert (await owner.availability(actor())).available
        assert not owner.handoff_enabled
        assert app.state.responsibility_worker_listener is None


@pytest.mark.asyncio
async def test_listener_port_conflict_fails_startup_and_releases_owner_lock(
    tmp_path, registered, monkeypatch
):
    from deeptutor.api import main
    from deeptutor.services.responsibility.owner import OwnerError

    reg = registered()
    order = []
    app = FastAPI()
    app.state.application_container = container_for(owner_v(tmp_path), order)
    monkeypatch.setattr(main, "_running_application", minimal_running)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupant:
        occupant.bind(("127.0.0.1", reg.port))
        occupant.listen(1)
        with pytest.raises(OwnerError, match="handoff_listener_port_unavailable"):
            async with main.lifespan(app):
                pytest.fail("startup must fail closed")
    assert "container" in order and not app.state.ready
    # The owner lock is free: a successor starts on the same store.
    successor = owner_v(tmp_path)
    await successor.start()
    try:
        assert successor.handoff_enabled
        assert (await successor.availability(actor())).available
    finally:
        await successor.close()


@pytest.mark.asyncio
async def test_listener_closes_before_streams_and_owner(tmp_path, registered, monkeypatch):
    from deeptutor.api import main
    from deeptutor.api.responsibility_worker_listener import WorkerListener
    from deeptutor.services.responsibility.stream import StreamRegistry

    reg = registered()
    order = []
    owner = owner_v(tmp_path)
    original_owner_close, original_listener_close = owner.close, WorkerListener.close
    original_streams_close = StreamRegistry.close

    async def owner_close():
        order.append("owner")
        await original_owner_close()

    async def listener_close(self):
        order.append("listener")
        await original_listener_close(self)

    def streams_close(self):
        order.append("streams")
        return original_streams_close(self)

    owner.close = owner_close
    monkeypatch.setattr(WorkerListener, "close", listener_close)
    monkeypatch.setattr(StreamRegistry, "close", streams_close)
    monkeypatch.setattr(main, "_running_application", minimal_running)
    app = FastAPI()
    app.state.application_container = container_for(owner, order)
    async with main.lifespan(app):
        assert app.state.responsibility_worker_listener.address == ("127.0.0.1", reg.port)
        status, _, _ = await threaded(Raw(reg).challenge)
        assert status == 200
    assert order[:3] == ["listener", "streams", "owner"]
    with pytest.raises(OSError):
        await threaded(socket.create_connection, ("127.0.0.1", reg.port), 2)


@pytest.mark.asyncio
async def test_startup_failure_closes_listener_before_container(tmp_path, registered, monkeypatch):
    from deeptutor.api import main
    from deeptutor.api.responsibility_worker_listener import WorkerListener

    reg = registered()
    order = []
    original = WorkerListener.close

    async def listener_close(self):
        order.append("listener")
        await original(self)

    async def fail_after_listener():
        assert app.state.responsibility_worker_listener.address == ("127.0.0.1", reg.port)
        raise RuntimeError("cut after listener start")

    monkeypatch.setattr(WorkerListener, "close", listener_close)
    owner = owner_v(tmp_path)
    app = FastAPI()
    app.state.application_container = container_for(
        owner, order, run_startup_data_migrations=fail_after_listener
    )
    # The real start sequence: container start, listener, then the rest of startup.
    with pytest.raises(RuntimeError, match="cut after listener start"):
        async with main.lifespan(app):
            pytest.fail("cut must stop startup")
    assert order.index("listener") < order.index("container")
    with pytest.raises(OSError):
        await threaded(socket.create_connection, ("127.0.0.1", reg.port), 2)
    successor = owner_v(tmp_path)
    await successor.start()
    try:
        assert successor.handoff_enabled
    finally:
        await successor.close()


# Credentials (evidence 9)


@pytest.mark.asyncio
async def test_unsigned_or_wrong_secret_request_refused_not_applied(served):
    reg = served.reg
    worker = Raw(reg)
    await threaded(worker.hello)
    served.port.calls.clear()
    discover = {"protocol_version": PROTOCOL}
    # Unknown worker id: unsigned 401.
    stranger = Raw(reg, worker="w_stranger", secret="cd" * 32)
    stranger.instance, stranger.incarnation = worker.instance, worker.incarnation
    status, signature, payload, _ = await threaded(stranger.send, "discover", discover)
    assert (status, signature) == (401, None)
    assert code_of(payload) == ("worker_credential_required", "not_applied")
    # Missing signature header: malformed, unsigned 401.
    path = wire.PATH_PREFIX + "discover"
    status, signature, payload = await threaded(
        exchange,
        reg.port,
        path,
        encode(discover),
        {
            "X-Aven-Worker": "w_alpha",
            "X-Aven-Instance": worker.instance,
            "X-Aven-Incarnation": worker.incarnation,
            "X-Aven-Sequence": "5",
        },
    )
    assert (status, signature) == (401, None)
    # Wrong secret for a registered worker: refused, the reply is signed.
    status, signature, payload, request_signature = await threaded(
        worker.send, "discover", discover, secret="ef" * 32
    )
    assert status == 401 and code_of(payload) == ("worker_credential_required", "not_applied")
    assert worker.signed_by_listener(status, signature, payload, request_signature, worker.sequence)
    # A body changed after signing is refused too.
    worker.sequence += 1
    sig = wire.sign(
        worker.secret,
        wire.request_string(
            "POST",
            path,
            "w_alpha",
            worker.instance,
            worker.incarnation,
            worker.sequence,
            None,
            b'{"protocol_version":"1.0"}',
        ),
    )
    status, _, payload = await threaded(
        exchange,
        reg.port,
        path,
        b'{"protocol_version": "1.0"}',
        {
            "X-Aven-Worker": "w_alpha",
            "X-Aven-Instance": worker.instance,
            "X-Aven-Incarnation": worker.incarnation,
            "X-Aven-Sequence": str(worker.sequence),
            "X-Aven-Signature": sig,
        },
    )
    assert status == 401
    assert served.port.calls == []
    # The correctly signed request still works afterwards.
    status, _, payload, _ = await threaded(worker.send, "discover", discover)
    assert status == 200 and json.loads(payload)["handles"] == []


@pytest.mark.asyncio
async def test_user_bearer_or_cookie_refused_on_listener(served):
    worker = Raw(served.reg)
    for extra in ({"Authorization": "Bearer user-token"}, {"Cookie": "dt_token=user-token"}):
        status, signature, payload = await threaded(worker.challenge, extra)
        assert status == 401 and code_of(payload) == ("worker_credential_required", "not_applied")
        assert worker.signed_by_listener(status, signature, payload, None, 0, instance=None)
    await threaded(worker.hello)
    served.port.calls.clear()
    status, _, payload, _ = await threaded(
        worker.send,
        "discover",
        {"protocol_version": PROTOCOL},
        headers={"Authorization": "Bearer x"},
    )
    assert status == 401 and code_of(payload)[0] == "worker_credential_required"
    assert served.port.calls == []


@pytest.mark.asyncio
async def test_worker_signature_headers_refused_on_user_routes(tmp_path, registered, monkeypatch):
    from httpx import ASGITransport, AsyncClient

    from deeptutor.api.main import app

    reg = registered()
    worker = Raw(reg)
    request_string = wire.request_string(
        "POST",
        wire.PATH_PREFIX + "discover",
        "w_alpha",
        str(uuid.uuid4()),
        str(uuid.uuid4()),
        1,
        None,
        b"{}",
    )
    headers = {
        "X-Aven-Worker": "w_alpha",
        "X-Aven-Instance": str(uuid.uuid4()),
        "X-Aven-Incarnation": str(uuid.uuid4()),
        "X-Aven-Sequence": "1",
        "X-Aven-Signature": wire.sign(worker.secret, request_string),
    }
    from deeptutor.api.routers import auth as auth_router
    from deeptutor.services import auth

    monkeypatch.setattr(auth, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth_router, "AUTH_ENABLED", True)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for path in (
            "/api/responsibilities/v1/snapshot",
            "/api/responsibilities/v1/inbox",
            f"/api/responsibilities/v1/responsibilities/{uuid.uuid4()}/planning-handoff",
        ):
            response = await client.get(path, headers=headers)
            assert response.status_code == 401
            assert response.json()["error"]["code"] == "authentication_required"
            assert "x-aven-signature" not in response.headers


@pytest.mark.asyncio
async def test_replayed_or_lower_sequence_refused(served):
    worker = Raw(served.reg)
    await threaded(worker.hello)
    served.port.calls.clear()
    body = {"protocol_version": PROTOCOL}
    status, _, _, _ = await threaded(worker.send, "discover", body, sequence=5)
    assert status == 200
    for sequence in (5, 4, 0):
        status, signature, payload, request_signature = await threaded(
            worker.send, "discover", body, sequence=sequence
        )
        assert status == 409 and code_of(payload) == ("sequence_replayed", "not_applied")
        assert worker.signed_by_listener(status, signature, payload, request_signature, sequence)
    for bad in ("05", "-1", "1.0", str(wire.MAX_SEQUENCE + 1)):
        path = wire.PATH_PREFIX + "discover"
        status, signature, _ = await threaded(
            exchange,
            served.reg.port,
            path,
            encode(body),
            {
                "X-Aven-Worker": "w_alpha",
                "X-Aven-Instance": worker.instance,
                "X-Aven-Incarnation": worker.incarnation,
                "X-Aven-Sequence": bad,
                "X-Aven-Signature": "0" * 64,
            },
        )
        assert (status, signature) == (401, None)
    assert served.port.calls == ["worker_discover"]
    # A higher sequence is accepted (rate limit proves it reached the owner).
    status, _, payload, _ = await threaded(worker.send, "discover", body, sequence=6)
    assert status == 429 and code_of(payload) == ("discovery_rate_limited", "not_applied")
    # Wrong incarnation or a retired instance is refused by the owner without a write.
    stale = Raw(served.reg)
    stale.instance, stale.incarnation = worker.instance, str(uuid.uuid4())
    stale.sequence = 100
    status, _, payload, _ = await threaded(stale.send, "discover", body)
    assert status == 409 and code_of(payload) == ("stale_incarnation", "not_applied")
    old = worker.instance
    await threaded(worker.hello)
    retired = Raw(served.reg)
    retired.instance, retired.incarnation, retired.sequence = old, worker.incarnation, 200
    status, _, payload, _ = await threaded(retired.send, "discover", body)
    assert status == 409 and code_of(payload) == ("stale_instance", "not_applied")


@pytest.mark.asyncio
async def test_hello_requires_single_use_challenge(served, monkeypatch):
    from deeptutor.api import responsibility_worker_listener

    monkeypatch.setattr(responsibility_worker_listener, "_clock", lambda: 1000.0)
    worker = Raw(served.reg)
    status, signature, payload = await threaded(worker.challenge)
    assert status == 200 and worker.signed_by_listener(
        status, signature, payload, None, 0, instance=None
    )
    first = json.loads(payload)["challenge"]
    # A retry after a lost reply can still use the original live challenge.
    status, signature, payload = await threaded(worker.challenge)
    assert worker.signed_by_listener(status, signature, payload, None, 0, instance=None)
    assert status == 200 and json.loads(payload)["challenge"] == first
    status, signature, payload, request_signature = await threaded(worker.hello, first)
    assert status == 200
    assert worker.signed_by_listener(status, signature, payload, request_signature, 0)
    # Single use: the same challenge cannot say hello again.
    status, signature, payload, request_signature = await threaded(worker.hello, first)
    assert status == 401 and code_of(payload) == ("challenge_invalid", "not_applied")
    assert worker.signed_by_listener(
        status, signature, payload, request_signature, 0, instance=None
    )
    # A challenge issued to one worker does not serve another.
    _, _, payload = await threaded(worker.challenge)
    beta = Raw(served.reg, worker="w_beta")
    status, _, payload, _ = await threaded(beta.hello, json.loads(payload)["challenge"])
    assert status == 401 and code_of(payload)[0] == "challenge_invalid"
    assert served.port.calls == ["worker_hello"]


@pytest.mark.asyncio
async def test_every_registered_worker_response_is_signed_and_bound_to_request(served):
    record, aid = await admitted(served.owner)
    worker = Raw(served.reg)
    await threaded(worker.hello)
    cases = [
        ("discover", {"protocol_version": PROTOCOL}, 200),
        ("discover", {"protocol_version": PROTOCOL}, 429),
        (
            "claim",
            {
                "protocol_version": PROTOCOL,
                "command_id": str(uuid.uuid4()),
                "command": {"operation": "claim", "assignment_id": aid},
            },
            200,
        ),
        (
            "claim",
            {
                "protocol_version": PROTOCOL,
                "command_id": str(uuid.uuid4()),
                "command": {"operation": "claim", "assignment_id": aid},
            },
            409,
        ),
        (
            "renew",
            {"protocol_version": PROTOCOL, "assignment_id": aid, "attempt_no": 1, "fence": 99},
            409,
        ),
        ("result", {"protocol_version": PROTOCOL, "command_id": str(uuid.uuid4())}, 503),
        ("discover", {"protocol_version": PROTOCOL, "extra": 1}, 422),
    ]
    for op, body, expected in cases:
        status, signature, payload, request_signature = await threaded(worker.send, op, body)
        assert status == expected, payload
        assert worker.signed_by_listener(
            status, signature, payload, request_signature, worker.sequence
        )
        # Bound to this request: another request signature or sequence does not verify.
        assert not worker.signed_by_listener(status, signature, payload, "0" * 64, worker.sequence)
        assert not worker.signed_by_listener(
            status, signature, payload, request_signature, worker.sequence + 1
        )
    # Unknown paths and methods are 404 and unsigned.
    for method, path in (
        ("GET", wire.PATH_PREFIX + "discover"),
        ("POST", wire.PATH_PREFIX + "admin"),
        ("POST", wire.PATH_PREFIX + "discover?x=1"),
        ("POST", "/api/responsibilities/v1/snapshot"),
    ):
        status, signature, _ = await threaded(
            exchange, served.reg.port, path, b"{}", {"X-Aven-Worker": "w_alpha"}, method
        )
        assert (status, signature) == (404, None)


def test_worker_paths_absent_from_public_app():
    from deeptutor.api.main import app
    from tests.api.route_introspection import iter_effective_route_paths

    paths = set(iter_effective_route_paths(app))
    assert not {path for path in paths if "aven-handoff" in path}
    assert "/api/responsibilities/v1/responsibilities/{id}/planning-handoff" in paths
    assert not any("aven" in str(getattr(route, "path", "")) for route in app.routes)


# Transport


@pytest.mark.asyncio
async def test_body_over_limit_duplicate_keys_or_nonfinite_refused(served):
    worker = Raw(served.reg)
    await threaded(worker.hello)
    served.port.calls.clear()
    limit = served.reg.data["limits"]["proposal_bytes"] + 32768
    assert limit == 65536
    good = encode({"protocol_version": PROTOCOL})
    for body in (
        good.ljust(limit + 1),
        b'{"protocol_version":"1.0","protocol_version":"1.0"}',
        b'{"protocol_version":"1.0","x":NaN}',
        b'{"protocol_version":"1.0","x":Infinity}',
        b'{"protocol_version":"1.0","x":1e999}',
        b"\xff",
        b"[]",
    ):
        status, signature, payload, request_signature = await threaded(
            worker.send, "discover", None, body=body
        )
        assert status == 422 and code_of(payload) == ("invalid_request", "not_applied")
        assert worker.signed_by_listener(
            status, signature, payload, request_signature, worker.sequence
        )
    # A command body naming another operation than its path is refused too.
    record, aid = await admitted(served.owner)
    mismatch = {
        "protocol_version": PROTOCOL,
        "command_id": str(uuid.uuid4()),
        "command": {"operation": "claim", "assignment_id": aid},
    }
    status, _, payload, _ = await threaded(worker.send, "release", mismatch)
    assert status == 422
    assert served.port.calls == []
    # Exactly at the cap is read and parsed.
    status, _, payload, _ = await threaded(worker.send, "discover", None, body=good.ljust(limit))
    assert status == 200


@pytest.mark.asyncio
async def test_worker_busy_and_handoff_starting_are_not_applied(served, monkeypatch):
    from deeptutor.services.responsibility.owner import OwnerError

    record, aid = await admitted(served.owner)
    worker = Raw(served.reg)
    await threaded(worker.hello)
    body = {
        "protocol_version": PROTOCOL,
        "command_id": str(uuid.uuid4()),
        "command": {"operation": "claim", "assignment_id": aid},
    }
    for code in ("worker_busy", "handoff_starting"):
        served.port.faults["worker_command"] = {"before": OwnerError(code)}
        status, signature, payload, request_signature = await threaded(worker.send, "claim", body)
        assert status == 503
        value = json.loads(payload)["error"]
        assert (value["code"], value["outcome"], value["command_id"]) == (
            code,
            "not_applied",
            body["command_id"],
        )
        assert worker.signed_by_listener(
            status, signature, payload, request_signature, worker.sequence
        )
    served.port.faults.clear()
    view = (await served.owner.planning_handoff(actor(), record.responsibility_id)).assignments[0]
    assert (view.status, view.attempt_count) == ("queued", 0)
    # The real owner refuses a second worker job while one is held.
    import threading

    from deeptutor.services.responsibility.ledger import SQLiteLedger

    entered, release = threading.Event(), threading.Event()
    original = SQLiteLedger.discover_candidates

    def held(self, limit):
        entered.set()
        assert release.wait(10)
        return original(self, limit)

    monkeypatch.setattr(SQLiteLedger, "discover_candidates", held)
    try:
        running = asyncio.create_task(
            threaded(worker.send, "discover", {"protocol_version": PROTOCOL})
        )
        assert await threaded(entered.wait, 5)
        beta = Raw(served.reg, worker="w_beta")
        status, _, payload, _ = await threaded(beta.hello)
        assert status == 503 and code_of(payload) == ("worker_busy", "not_applied")
        release.set()
        assert (await running)[0] == 200
    finally:
        release.set()


@pytest.mark.asyncio
async def test_post_commit_reply_cut_then_result_returns_original(served):
    from deeptutor.services.responsibility.owner import OwnerError

    record, aid = await admitted(served.owner)
    worker = Raw(served.reg)
    await threaded(worker.hello)
    command_id = str(uuid.uuid4())
    body = {
        "protocol_version": PROTOCOL,
        "command_id": command_id,
        "command": {"operation": "claim", "assignment_id": aid},
    }
    # The claim commits, then the reply is lost as an unknown outcome.
    served.port.faults["worker_command"] = {
        "after": OwnerError("operation_unfinished", outcome="unknown")
    }
    status, _, payload, _ = await threaded(worker.send, "claim", body)
    assert status == 503 and json.loads(payload)["error"]["outcome"] == "unknown"
    status, _, payload, _ = await threaded(
        worker.send, "result", {"protocol_version": PROTOCOL, "command_id": command_id}
    )
    assert status == 200
    original = json.loads(payload)
    assert (original["command_id"], original["outcome"], original["attempt_no"]) == (
        command_id,
        "applied",
        1,
    )
    # The same id with a new sequence replays the original; it never claims twice.
    status, _, payload, _ = await threaded(worker.send, "claim", body)
    replay = json.loads(payload)
    assert status == 200 and replay["duplicate"] is True
    assert {**replay, "duplicate": False} == {**original, "duplicate": False}
    view = (await served.owner.planning_handoff(actor(), record.responsibility_id)).assignments[0]
    assert (view.status, view.attempt_count) == ("active", 1)
    # After a new hello the original still resolves by result.
    await threaded(worker.hello)
    status, _, payload, _ = await threaded(
        worker.send, "result", {"protocol_version": PROTOCOL, "command_id": command_id}
    )
    assert status == 200 and json.loads(payload)["fence"] == original["fence"]


@pytest.mark.asyncio
async def test_result_missing_receipt_is_unknown(served):
    worker = Raw(served.reg)
    await threaded(worker.hello)
    command_id = str(uuid.uuid4())
    status, signature, payload, request_signature = await threaded(
        worker.send, "result", {"protocol_version": PROTOCOL, "command_id": command_id}
    )
    assert status == 503
    value = json.loads(payload)["error"]
    assert (value["code"], value["outcome"], value["command_id"]) == (
        "original_unresolved",
        "unknown",
        command_id,
    )
    assert worker.signed_by_listener(status, signature, payload, request_signature, worker.sequence)


@pytest.mark.asyncio
async def test_discovery_reveals_only_opaque_handles(served):
    first, a1 = await admitted(served.owner)
    second, a2 = await admitted(served.owner, uid="u_one")
    worker = Raw(served.reg)
    await threaded(worker.hello)
    status, _, payload, _ = await threaded(worker.send, "discover", {"protocol_version": PROTOCOL})
    value = json.loads(payload)
    assert status == 200 and set(value) == {"protocol_version", "handles"}
    assert sorted(value["handles"]) == sorted([a1, a2])
    text = payload.decode()
    for secret in ("u_one", first.responsibility_id, second.responsibility_id, "Track", "Outcome"):
        assert secret not in text


# The unchanged worker client against the real listener


@pytest.mark.asyncio
async def test_real_planner_client_interoperates_with_listener(served):
    from importlib import import_module

    client_module = import_module("deeptutor.workers.synthetic_planner.client")
    record, aid = await admitted(served.owner)
    # The retry sleep advances the owner's injected clock instead of real time.
    client = client_module.Client(
        "w_alpha",
        served.reg.secrets["w_alpha"],
        served.reg.port,
        sleep=lambda seconds: setattr(served.clock, "offset", served.clock.offset + seconds),
        retries=5,
    )
    hello = await threaded(client.challenge_hello)
    assert hello["worker_id"] == "w_alpha" and client.instance_id == hello["instance_id"]
    assert await threaded(client.discover) == [aid]
    claimed = await threaded(client.claim, aid)
    assert claimed["outcome"] == "applied" and claimed["released_scope"]["title"] == "Track"
    fence = claimed["fence"]
    renewed = await threaded(client.renew, aid, 1, fence)
    assert renewed["lease_remaining_ms"] == 30000
    step = await threaded(client.checkpoint, aid, 1, fence, 1, {"step": 1})
    assert (step["outcome"], step["checkpoint_seq"]) == ("applied", 1)
    # A domain rejection is a signed 409 receipt the client returns.
    again = await threaded(client.claim, aid)
    assert (again["outcome"], again["reason"]) == ("rejected", "assignment_not_claimable")
    # The owner forgets the instance (as after a restart): the client re-helloes and resolves by result.
    lost_id = str(uuid.uuid4())
    original = await threaded(client.release, aid, 1, fence, lost_id)
    assert original["outcome"] == "applied"
    served.owner._instances.clear()
    resolved = await threaded(client.release, aid, 1, fence, lost_id)
    assert resolved["command_id"] == lost_id and resolved["outcome"] == "applied"
    assert client.instance_id != hello["instance_id"]
    assert await threaded(client.result, str(uuid.uuid4())) is None
    # A wrong secret is an impostor listener to the client.
    impostor = client_module.Client(
        "w_alpha", "12" * 32, served.reg.port, sleep=lambda s: None, retries=1
    )
    with pytest.raises(client_module.ImpostorError):
        await threaded(impostor.challenge_hello)


@pytest.mark.asyncio
async def test_challenge_expires_and_sequences_exist_only_for_helloed_instances(
    served, monkeypatch
):
    """Review M2/M3: a challenge is short-lived; the sequence table records no
    instance the owner never registered and drops retired ones."""
    from deeptutor.api import responsibility_worker_listener as module
    from deeptutor.services.responsibility.owner import OwnerError

    now = [1000.0]
    monkeypatch.setattr(module, "_clock", lambda: now[0])
    app = served.listener._server.config.app
    worker = Raw(served.reg)
    _, _, payload = await threaded(worker.challenge)
    first = json.loads(payload)["challenge"]
    lifetime = served.owner.profile.limits["queue_wait_ms"] / 1000
    now[0] += lifetime / 2
    await threaded(worker.challenge)  # Retry must not extend the deadline.
    now[0] += lifetime / 2
    _, _, payload = await threaded(worker.challenge)
    replacement = json.loads(payload)["challenge"]
    assert replacement != first
    status, _, payload, _ = await threaded(worker.hello, first)
    assert status == 401 and code_of(payload) == ("challenge_invalid", "not_applied")
    now[0] += lifetime
    status, _, payload, _ = await threaded(worker.hello, replacement)
    assert status == 401 and code_of(payload) == ("challenge_invalid", "not_applied")
    assert app._challenges == {}
    await threaded(worker.hello)
    assert set(app._sequences) == {worker.instance}
    # An unknown instance is refused before the owner and never recorded, even
    # when the owner would have refused for another reason.
    served.port.faults["worker_discover"] = {"before": OwnerError("worker_busy")}
    served.port.calls.clear()
    stranger = Raw(served.reg)
    stranger.instance, stranger.incarnation = str(uuid.uuid4()), worker.incarnation
    status, _, payload, _ = await threaded(
        stranger.send, "discover", {"protocol_version": PROTOCOL}
    )
    assert status == 409 and code_of(payload) == ("stale_instance", "not_applied")
    assert served.port.calls == [] and set(app._sequences) == {worker.instance}
    served.port.faults.clear()
    old = worker.instance
    served.clock.offset += 1  # past the hello rate limit
    await threaded(worker.hello)
    assert set(app._sequences) == {worker.instance} and old not in app._sequences
