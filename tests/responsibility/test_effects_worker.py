"""N4 sibling transport, current-holder preparation and Windows-safe processes."""

import asyncio
import hashlib
import http.client
from importlib import import_module
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

import pytest
import pytest_asyncio

from deeptutor.workers import handoff_wire
from tests.responsibility.test_effects_ledger import cut, envelope
from tests.responsibility.test_effects_owner import v4 as v4
from tests.responsibility.test_handoff_listener import free_port, registered
from tests.responsibility.test_handoff_listener import served as served
from tests.responsibility.test_owner import actor, admit

REPO = Path(__file__).resolve().parents[2]
WORKERS = REPO / "deeptutor/workers"


def module(name):
    return import_module("deeptutor.workers." + name)


def body(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def test_effects_wire_exact_domains_and_old_wire_bytes_unchanged():
    wire = module("effects_wire")
    worker, instance, incarnation = "w_one", str(uuid4()), str(uuid4())
    payload = b'{"protocol_version":"1.0"}'
    old = handoff_wire.request_string(
        "POST", "/aven-handoff/v1/discover", worker, instance, incarnation, 1, None, payload
    )
    assert old == "\n".join(
        (
            "aven-handoff-request-v1",
            "POST",
            "/aven-handoff/v1/discover",
            worker,
            instance,
            incarnation,
            "1",
            "-",
            hashlib.sha256(payload).hexdigest(),
        )
    )
    new = wire.request_string(
        "POST", "/aven-effects/v1/discover", worker, instance, incarnation, 1, None, payload
    )
    assert new == "\n".join(
        (
            "aven-effects-request-v1",
            "POST",
            "/aven-effects/v1/discover",
            worker,
            instance,
            incarnation,
            "1",
            "-",
            hashlib.sha256(payload).hexdigest(),
        )
    )
    key = secrets.token_bytes(32)
    assert not wire.verify(key, new, handoff_wire.sign(key, old))
    signed = wire.sign(key, new)
    assert wire.response_string(worker, instance, 1, 200, payload, signed).split("\n") == [
        "aven-effects-response-v1",
        worker,
        instance,
        "1",
        "200",
        hashlib.sha256(payload).hexdigest(),
        signed,
    ]
    assert (
        handoff_wire.response_string(worker, instance, 1, 200, payload, signed).split("\n")[0]
        == "aven-handoff-response-v1"
    )
    assert set(wire.OPERATIONS) == {"discover", "claim", "renew", "propose", "release", "result"}
    for op in ("approve", "grant", "dispatch", "provider", "hello", "challenge"):
        with pytest.raises(ValueError):
            wire.request_string(
                "POST", wire.PATH_PREFIX + op, worker, instance, incarnation, 1, None, payload
            )


@pytest.mark.parametrize(
    "draft",
    [
        dict(
            operation="message.send",
            target="test-recipient",
            audience="test-audience",
            subject="  Exact  ",
            body="世界",
        ),
        dict(
            operation="document.update",
            target="test-document",
            expected_version=2,
            content="  Full content  ",
        ),
    ],
)
def test_pure_one_step_preparation_preserves_every_consequence_field(draft):
    prepare = module("synthetic_effect_preparer.prepare")
    assert prepare.prepare(draft) == draft
    first = prepare.prepare(draft)
    first[next(k for k in first if k in ("body", "content"))] = "changed local copy"
    assert prepare.prepare(draft) == draft
    with pytest.raises(ValueError, match="^invalid_preparation_input$"):
        prepare.prepare({**draft, "scenario": "success"})


class Port:
    def __init__(self, owner):
        self.owner, self.calls, self.after = owner, [], None

    def __getattr__(self, name):
        return getattr(self.owner, name)

    async def worker_effect_command(self, proof, envelope):
        self.calls.append((proof, envelope))
        result = await self.owner.worker_effect_command(proof, envelope)
        if self.after:
            callback, self.after = self.after, None
            await callback(proof, envelope, result)
        return result


@pytest_asyncio.fixture
async def served_effects(v4, tmp_path):
    from deeptutor.api.responsibility_worker_listener import start_worker_listener

    owner, access, clock = v4()
    # Keep the root's fixture contract but bind a free private listener port.
    registration_path = tmp_path / "data/system/aven-handoff/registration.json"
    accounting_path = tmp_path / "data/system/aven-accounting/accounting.json"
    effects_path = tmp_path / "data/system/aven-effects/effects.json"
    registration = json.loads(registration_path.read_text())
    registration["listener_port"] = free_port()
    registration_path.write_text(json.dumps(registration))
    accounting = json.loads(accounting_path.read_text())
    accounting["registration_digest"] = hashlib.sha256(body(registration)).hexdigest()
    accounting_path.write_text(json.dumps(accounting))
    effects = json.loads(effects_path.read_text())
    effects["accounting_digest"] = hashlib.sha256(body(accounting)).hexdigest()
    effects_path.write_text(json.dumps(effects))
    await owner.start()
    wrapped = Port(owner)
    listener = await start_worker_listener(wrapped, owner.handoff_binding())
    try:
        yield SimpleNamespace(
            owner=owner,
            access=access,
            clock=clock,
            port=wrapped,
            listener=listener,
            registration=registration,
            number=registration["listener_port"],
            root=tmp_path,
        )
    finally:
        await listener.close()
        await owner.close()


def client_for(env, worker="w_alpha"):
    secret = next(w["secret"] for w in env.registration["workers"] if w["worker_id"] == worker)
    return module("synthetic_effect_preparer.client").Client(worker, secret, env.number, retries=3)


async def native_intent(env):
    from datetime import UTC, datetime, timedelta

    record = (await env.owner.command(actor("u_alice"), admit())).record
    expiry = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
    result = await env.owner.effect_command(
        actor("u_alice"),
        record.responsibility_id,
        envelope(
            "request_intent",
            request_id=str(uuid4()),
            permission_name="Prepare one exact action",
            accept_preparation=True,
            forward_expires_at=expiry,
            recovery_expires_at=expiry,
            draft=dict(
                operation="message.send",
                target="test-recipient",
                audience="test-audience",
                subject="Review me",
                body="Exact content",
            ),
            **cut(record),
        ),
    )
    assert result.outcome == "applied"
    return record, result


async def thread(call, *args, **kwargs):
    return await asyncio.to_thread(call, *args, **kwargs)


@pytest.mark.asyncio
async def test_real_listener_hello_then_preparation_has_no_worker_approval_or_dispatch(
    served_effects,
):
    env = served_effects
    record, requested = await native_intent(env)
    client = client_for(env)
    await thread(client.challenge_hello)
    handles = await thread(client.discover)
    assert handles == [{"intent_id": requested.intent_id, "generation": 1}]
    claimed = await thread(client.claim, requested.intent_id, 1)
    assert claimed["draft"]["body"] == "Exact content"
    assert await thread(
        client.renew, requested.intent_id, 1, claimed["preparation_no"], claimed["fence"]
    )
    adopted = await thread(
        client.propose,
        requested.intent_id,
        1,
        claimed["preparation_no"],
        claimed["fence"],
        claimed["draft"],
        fixture_units=1,
    )
    assert adopted["outcome"] == "applied" and adopted["action_id"]
    env.clock.offset += 31
    detail = await env.owner.effect_detail(
        actor("u_alice"), record.responsibility_id, requested.intent_id
    )
    assert detail.approval.status == "pending" and detail.attempt is None
    assert not env.owner._effects_runtime.receiver._operations
    assert await thread(client.result, adopted["command_id"])


@pytest.mark.asyncio
async def test_lost_proposal_reply_recovers_original_receipt_without_another_adoption(
    served_effects,
):
    from deeptutor.services.responsibility.owner import OwnerError

    env = served_effects
    record, requested = await native_intent(env)
    client = client_for(env)
    await thread(client.challenge_hello)
    claimed = await thread(client.claim, requested.intent_id, 1)

    async def drop_after(proof, command, result):
        raise OwnerError("operation_unavailable", outcome="unknown")

    env.port.after = drop_after
    command_id = str(uuid4())
    result = await thread(
        client.propose,
        requested.intent_id,
        1,
        claimed["preparation_no"],
        claimed["fence"],
        claimed["draft"],
        command_id=command_id,
        fixture_units=1,
    )
    assert result["duplicate"] and result["outcome"] == "applied"
    assert [c.command_id for _, c in env.port.calls if c.command.operation == "propose"] == [
        command_id,
        command_id,
    ]
    detail = await env.owner.effect_detail(
        actor("u_alice"), record.responsibility_id, requested.intent_id
    )
    assert detail.action.action_id == result["action_id"] and detail.attempt is None
    assert not env.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
async def test_two_authenticated_holders_stale_fence_never_adopts_or_dispatches(served_effects):
    env = served_effects
    record, requested = await native_intent(env)
    first, second = client_for(env), client_for(env, "w_beta")
    await thread(first.challenge_hello)
    await thread(second.challenge_hello)
    a = await thread(first.claim, requested.intent_id, 1)
    env.clock.offset += 31
    await env.owner.snapshot(actor("u_alice"))
    b = await thread(second.claim, requested.intent_id, 1)
    assert b["outcome"] == "applied" and b["fence"] > a["fence"]
    stale = await thread(
        first.propose,
        requested.intent_id,
        1,
        a["preparation_no"],
        a["fence"],
        a["draft"],
        fixture_units=1,
    )
    assert stale["outcome"] == "rejected"
    current = await thread(
        second.propose,
        requested.intent_id,
        1,
        b["preparation_no"],
        b["fence"],
        b["draft"],
        fixture_units=1,
    )
    assert current["outcome"] == "applied"
    detail = await env.owner.effect_detail(
        actor("u_alice"), record.responsibility_id, requested.intent_id
    )
    assert detail.action.action_id == current["action_id"] and detail.attempt is None
    assert not env.owner._effects_runtime.receiver._operations


def worker_env(env, worker="w_alpha"):
    allowed = {
        "SYSTEMROOT",
        "WINDIR",
        "SYSTEMDRIVE",
        "COMSPEC",
        "PATH",
        "PATHEXT",
        "TEMP",
        "TMP",
        "PROCESSOR_ARCHITECTURE",
        "PROCESSOR_IDENTIFIER",
        "PROCESSOR_LEVEL",
        "PROCESSOR_REVISION",
        "NUMBER_OF_PROCESSORS",
        "OS",
    }
    clean = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    secret = next(w["secret"] for w in env.registration["workers"] if w["worker_id"] == worker)
    clean.update(
        PYTHONPATH=str(REPO),
        PYTHONUNBUFFERED="1",
        PYTHONDONTWRITEBYTECODE="1",
        AVEN_WORKER_ID=worker,
        AVEN_WORKER_SECRET=secret,
        AVEN_LISTENER_PORT=str(env.number),
    )
    return clean


@pytest.mark.asyncio
async def test_windows_native_sanitized_empty_cwd_worker_adopts_once_and_exits(served_effects):
    env = served_effects
    record, requested = await native_intent(env)
    cwd = env.root / "worker-empty"
    cwd.mkdir()
    clean = worker_env(env)
    assert "DEEPTUTOR_HOME" not in clean and not any(k.startswith("AZURE") for k in clean)
    result = await thread(
        subprocess.run,
        [sys.executable, "-m", "deeptutor.workers.synthetic_effect_preparer", "--once"],
        cwd=cwd,
        env=clean,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert list(cwd.iterdir()) == []
    detail = await env.owner.effect_detail(
        actor("u_alice"), record.responsibility_id, requested.intent_id
    )
    assert (
        detail.action is not None and detail.approval.status == "pending" and detail.attempt is None
    )
    assert not env.owner._effects_runtime.receiver._operations


@pytest.mark.parametrize("probe", ["open", "sqlite", "socket", "process"])
def test_effects_owned_guard_denies_storage_other_socket_and_process(tmp_path, probe):
    # OS-portable probes only. No claim of Linux unprivileged containment.
    guard = "from deeptutor.workers.synthetic_effect_preparer import guard\n"
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    outside = tmp_path / "private-store.sqlite"
    outside.write_bytes(b"synthetic")
    cases = {
        "open": f"open({str(outside)!r}, 'rb').read()",
        "sqlite": "import sqlite3\nsqlite3.connect(':memory:')",
        "socket": "import socket\nsocket.create_connection(('127.0.0.1', 1))",
        "process": "import subprocess\nsubprocess.Popen([sys.executable, '-c', 'pass'])",
    }
    prelude = (
        "import os,sys\n"
        + guard
        + f"guard.install(47001, [sys.base_prefix,sys.prefix,sys.base_exec_prefix,{str(WORKERS)!r},os.getcwd()])\n"
    )
    sample = SimpleNamespace(
        registration={"workers": [{"worker_id": "w_alpha", "secret": secrets.token_hex(32)}]},
        number=47001,
    )
    result = subprocess.run(
        [sys.executable, "-c", prelude + cases[probe] + "\nprint('survived')"],
        cwd=cwd,
        env=worker_env(sample),
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 70 and "survived" not in result.stdout, result.stderr
    assert outside.read_bytes() == b"synthetic"


def raw_call(
    env,
    client,
    operation,
    value,
    *,
    sequence,
    namespace="effects",
    old_signature=False,
    headers=None,
    raw=None,
):
    effects = module("effects_wire")
    wire = effects if namespace == "effects" else handoff_wire
    payload = body(value) if raw is None else raw
    signature_wire = handoff_wire if old_signature else wire
    message = signature_wire.request_string(
        "POST",
        signature_wire.PATH_PREFIX + operation,
        client.worker_id,
        client.instance_id,
        client.incarnation,
        sequence,
        None,
        payload,
    )
    secret = next(
        w["secret"] for w in env.registration["workers"] if w["worker_id"] == client.worker_id
    )
    signature = wire.sign(secret, message)
    sent = {
        "Content-Type": "application/json",
        "X-Aven-Worker": client.worker_id,
        "X-Aven-Instance": client.instance_id,
        "X-Aven-Incarnation": client.incarnation,
        "X-Aven-Sequence": str(sequence),
        "X-Aven-Signature": signature,
        **(headers or {}),
    }
    connection = http.client.HTTPConnection("127.0.0.1", env.number, timeout=5)
    try:
        connection.request("POST", wire.PATH_PREFIX + operation, payload, sent)
        response = connection.getresponse()
        result = response.read()
        status, returned = response.status, response.getheader("X-Aven-Signature")
    finally:
        connection.close()
    expected = wire.response_string(
        client.worker_id,
        client.instance_id,
        int(sent["X-Aven-Sequence"]),
        status,
        result,
        signature,
    )
    authenticated = wire.verify(secret, expected, returned)
    assert authenticated, "private reply signature invalid"
    return status, json.loads(result)


@pytest.mark.asyncio
async def test_namespace_signature_isolated_and_sequence_is_global(served_effects):
    env = served_effects
    client = client_for(env)
    await thread(client.challenge_hello)
    status, error = await thread(
        raw_call,
        env,
        client,
        "discover",
        {"protocol_version": "1.0"},
        sequence=1,
        old_signature=True,
    )
    assert status == 401 and error["error"]["code"] == "worker_credential_required"
    status, result = await thread(
        raw_call,
        env,
        client,
        "result",
        {"protocol_version": "1.0", "command_id": str(uuid4())},
        sequence=1,
    )
    assert result["error"]["code"] == "original_unresolved"
    status, replay = await thread(
        raw_call,
        env,
        client,
        "discover",
        {"protocol_version": "1.0"},
        sequence=1,
        namespace="handoff",
    )
    assert status == 409 and replay["error"]["code"] == "sequence_replayed"
    status, result = await thread(
        raw_call,
        env,
        client,
        "result",
        {"protocol_version": "1.0", "command_id": str(uuid4())},
        sequence=2,
        namespace="handoff",
    )
    assert result["error"]["code"] != "sequence_replayed"
    status, replay = await thread(
        raw_call, env, client, "discover", {"protocol_version": "1.0"}, sequence=2
    )
    assert status == 409 and replay["error"]["code"] == "sequence_replayed"


@pytest.mark.asyncio
@pytest.mark.parametrize("header", ["Authorization", "Cookie", "X-Api-Key", "X-Aven-Secret"])
async def test_effect_routes_reject_native_and_provider_credentials(served_effects, header):
    env = served_effects
    client = client_for(env)
    await thread(client.challenge_hello)
    status, result = await thread(
        raw_call,
        env,
        client,
        "discover",
        {"protocol_version": "1.0"},
        sequence=1,
        headers={header: "synthetic-never-authority"},
    )
    assert status == 401 and result["error"]["code"] == "worker_credential_required"
    assert not env.port.calls and not env.owner._effects_runtime.receiver._operations


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "payload",
    [
        b'{"protocol_version":"1.0","protocol_version":"1.0"}',
        b'{"protocol_version":"1.0","actor":"u_alice"}',
        b" " * 32769,
    ],
)
async def test_effect_body_bounds_and_unique_keys_refuse_before_owner(served_effects, payload):
    env = served_effects
    client = client_for(env)
    await thread(client.challenge_hello)
    status, result = await thread(raw_call, env, client, "discover", {}, sequence=1, raw=payload)
    assert status == 422 and result["error"]["code"] == "invalid_request"
    assert not env.port.calls


@pytest.mark.asyncio
async def test_zero_sequence_gets_signed_refusal_not_connection_failure(served_effects):
    env = served_effects
    client = client_for(env)
    await thread(client.challenge_hello)
    status, response = await thread(
        raw_call,
        env,
        client,
        "discover",
        {"protocol_version": "1.0"},
        sequence=1,
        headers={"X-Aven-Sequence": "0"},
    )
    assert status in (401, 409) and response["error"]["code"] in {
        "worker_credential_required",
        "sequence_replayed",
    }


@pytest.mark.asyncio
async def test_rehello_only_recovers_committed_proposal_and_never_resends_under_new_holder(
    served_effects,
):
    from deeptutor.services.responsibility.owner import OwnerError

    env = served_effects
    record, requested = await native_intent(env)
    client = client_for(env)
    await thread(client.challenge_hello)
    claimed = await thread(client.claim, requested.intent_id, 1)
    previous = client.instance_id

    async def retire_after(proof, command, result):
        replacement = client_for(env)
        await thread(replacement.challenge_hello)
        raise OwnerError("stale_instance", outcome="unknown")

    env.port.after = retire_after
    result = await thread(
        client.propose,
        requested.intent_id,
        1,
        claimed["preparation_no"],
        claimed["fence"],
        claimed["draft"],
        fixture_units=1,
    )
    assert result["outcome"] == "applied" and result["duplicate"] and client.instance_id != previous
    assert [c.command.operation for _, c in env.port.calls] == ["claim", "propose"]
    detail = await env.owner.effect_detail(
        actor("u_alice"), record.responsibility_id, requested.intent_id
    )
    assert detail.action.action_id == result["action_id"] and detail.attempt is None


@pytest.mark.asyncio
async def test_old_store_explicitly_refuses_effect_namespace(served):
    secret = served.reg.secrets["w_alpha"]
    client = module("synthetic_effect_preparer.client").Client("w_alpha", secret, served.reg.port)
    await thread(client.challenge_hello)
    with pytest.raises(
        module("synthetic_effect_preparer.client").Refused, match="effects_unsupported"
    ):
        await thread(client.discover)


@pytest.mark.asyncio
async def test_bad_effect_reply_signature_is_terminal_without_retry(served_effects, monkeypatch):
    from deeptutor.api.responsibility_worker_listener import _Exchange

    env = served_effects
    client = client_for(env)
    await thread(client.challenge_hello)
    original, sent = _Exchange.reply, []

    def bad_reply(exchange, *args, **kwargs):
        status, payload, signature = original(exchange, *args, **kwargs)
        if exchange.namespace is module("effects_wire"):
            sent.append(exchange.operation)
            return status, payload, "0" * 64
        return status, payload, signature

    monkeypatch.setattr(_Exchange, "reply", bad_reply)
    with pytest.raises(module("synthetic_effect_preparer.client").ImpostorError):
        await thread(client.discover)
    assert sent == ["discover"]


class _LoopClient:
    """Detached worker-port fixture. It models holder changes, not a provider."""

    def __init__(self, *, rehello=None, rejected=True):
        self.instance_id, self.incarnation = str(uuid4()), str(uuid4())
        self.intent_id, self.rehello, self.rejected = str(uuid4()), rehello, rejected
        self.calls, self.retry_s = [], 0.5
        self.sleep = lambda _: None

    def challenge_hello(self):
        self.calls.append(("hello",))

    def discover(self):
        self.calls.append(("discover",))
        return [dict(intent_id=self.intent_id, generation=1)]

    def claim(self, intent_id, generation):
        self.calls.append(("claim", intent_id, generation))
        if self.rehello == "claim":
            self.instance_id = str(uuid4())
        return dict(
            outcome="applied",
            intent_id=intent_id,
            generation=generation,
            preparation_no=1,
            fence=1,
            lease_ms=30000,
            draft=dict(
                operation="message.send",
                target="test-recipient",
                audience="test-audience",
                subject="s",
                body="b",
            ),
        )

    def propose(self, *args, fixture_units):
        self.calls.append(("propose", fixture_units))
        if self.rehello == "propose":
            self.instance_id = str(uuid4())
            raise module("synthetic_effect_preparer.client").Refused("stale_instance")
        return dict(outcome="rejected" if self.rejected else "applied")

    def release(self, *args, fixture_units):
        self.calls.append(("release", fixture_units))
        return dict(outcome="applied")


@pytest.mark.parametrize(
    "reauth,expected",
    [(None, [("propose", 1), ("release", 1)]), ("propose", [("propose", 1)]), ("claim", [])],
)
def test_one_step_report_is_once_and_never_crosses_holder_reauthentication(reauth, expected):
    loop, prepare = (
        module("synthetic_effect_preparer.run"),
        module("synthetic_effect_preparer.prepare"),
    )
    client = _LoopClient(rehello=reauth)
    assert loop.run(client, prepare, once=True) == 0
    assert [call for call in client.calls if call[0] in ("propose", "release")] == expected


def test_signal_after_one_preparation_step_releases_one_unit_without_proposal():
    loop, prepare = (
        module("synthetic_effect_preparer.run"),
        module("synthetic_effect_preparer.prepare"),
    )
    client, stop = _LoopClient(), loop.Stop()

    def step(draft):
        result = prepare.prepare(draft)
        stop.set()
        return result

    assert loop.run(client, SimpleNamespace(prepare=step), once=True, stop=stop) == 0
    assert [call for call in client.calls if call[0] in ("propose", "release")] == [("release", 1)]


@pytest.mark.parametrize("forbidden", ["AZURE_OPENAI_API_KEY", "OPENAI_API_KEY", "DEEPTUTOR_HOME"])
def test_worker_rejects_inherited_nonworker_credentials_before_start(tmp_path, forbidden):
    cwd = tmp_path / "empty"
    cwd.mkdir()
    sample = SimpleNamespace(
        registration={"workers": [{"worker_id": "w_alpha", "secret": secrets.token_hex(32)}]},
        number=47001,
    )
    env = worker_env(sample)
    env[forbidden] = "synthetic-never-read"
    result = subprocess.run(
        [sys.executable, "-m", "deeptutor.workers.synthetic_effect_preparer", "--once"],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 64 and "synthetic-never-read" not in result.stderr
    assert list(cwd.iterdir()) == []
