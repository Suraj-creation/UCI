"""Worker protocol 1.1: what the real worker reports and what the listener requires.

The run-loop cases drive the real worker against the stand-in listener of
test_planner_worker.py (announcing 1.1 at hello) and against the real listener
over a real level 3 owner. The listener cases use hand-signed requests.
"""

import asyncio
from contextlib import asynccontextmanager
from importlib import import_module
import json
import os
from types import SimpleNamespace
import uuid

import pytest

from deeptutor.services.responsibility import handoff
from deeptutor.services.responsibility.handoff_models import WorkerCommandEnvelope
from tests.responsibility.conftest import accounting_file, evaluation_marker, handoff_registration
from tests.responsibility.test_handoff_http import qualified
from tests.responsibility.test_handoff_ledger import control
from tests.responsibility.test_handoff_listener import Raw, Wrapped, code_of, free_port, threaded
from tests.responsibility.test_handoff_owner import Clock, FakeAccess, admitted, owner_v
from tests.responsibility.test_owner import actor
from tests.responsibility.test_planner_worker import (
    DROP,
    SCOPE,
    Fake,
    make_client,
    planner,
    receipt,
    run_module,
    standard_routes,
    steps,
    transport_error,
    verified,
)

# worker_command_fingerprint("w_alpha", ...) of these 1.0 envelopes, computed on the tree
# before Slice 3 (git f2fd4ee~1): command id and assignment id as below, attempt 1, fence 1.
COMMAND_ID = "00000000-0000-4000-8000-000000000001"
ASSIGNMENT_ID = "00000000-0000-4000-8000-0000000000a1"
V1_FINGERPRINTS = {
    "claim": "ba959656b2a2411579494d0b1a78f32ab51b9441d1bca5006ab94b6f48680f2a",
    "checkpoint": "f970ece78166039c04bab9221a4b27ea87bba0d440fb6661a0b9c934c671ec9c",
    "release": "f961f01239db8d3e2a8395961221661ac8d2f2e4852a3850f2c57eba819c9c43",
}


class Fake11(Fake):
    """The stand-in listener of test_planner_worker.py, announcing protocol 1.1 at hello."""

    def _reply(self, h, status, obj, instance, seq, req_sig):
        if "limits" in obj:
            obj = {**obj, "protocol_version": "1.1"}
        super()._reply(h, status, obj, instance, seq, req_sig)


WRITES = ("checkpoint", "propose-plan", "release")


def writes(fake):
    """(operation, reported fixture units) of every write the stand-in saw, in order."""
    return [
        (r["op"], r["body"]["command"].get("fixture_units", "absent"))
        for r in fake.requests
        if r["op"] in WRITES
    ]


def run_once(fake, **kwargs):
    return run_module().run(make_client(fake), planner(), once=True, **kwargs)


def rejecting(reason, at_seq=2):
    """A checkpoint route that applies the first `at_seq - 1` steps, then rejects."""

    def route(fake, body):
        command = body["command"]
        if command["seq"] >= at_seq:
            return receipt(body, outcome="rejected", reason=reason)
        return receipt(
            body,
            attempt_no=command["attempt_no"],
            fence=command["fence"],
            checkpoint_seq=command["seq"],
            digest=command["digest"],
        )

    return route


def refusing_renewal(routes):
    """A 1 ms lease, so an idle worker renews, and a renewal the owner refuses as closed."""
    claim = routes["claim"]

    def short_lease(fake, body):
        status, value = claim(fake, body)
        return status, {**value, "lease_ms": 1}

    routes["claim"] = short_lease
    routes["renew"] = lambda fake, body: transport_error("attempt_closed", status=409)
    return routes


def idle_after_first_checkpoint(module, monkeypatch):
    """Hooks that make the worker idle past a third of its lease after its first checkpoint.

    The run loop reads `time.monotonic`; a fake clock the hook advances keeps this exact, with no
    dependence on how fast the machine is."""
    now = [100.0]
    monkeypatch.setattr(module, "time", SimpleNamespace(monotonic=lambda: now[0]))

    class Idle(module.Hooks):
        def after_checkpoint(self, attempt_no, seq):
            now[0] += 1.0  # far beyond a third of the 1 ms lease: the next step renews first

    return Idle()


def one_discovery_then_stop(routes, stop):
    """The first discovery offers the handle; the second ends the run, so a return to discovery is visible."""
    original = routes["discover"]
    calls = []

    def discover(fake, body):
        calls.append(1)
        if len(calls) > 1:
            stop.set()
            return 200, {"protocol_version": "1.0", "handles": []}
        return original(fake, body)

    routes["discover"] = discover


def test_planner_reports_one_unit_per_step_written_in_the_attempt(monkeypatch):
    full = steps()
    with Fake11(standard_routes()) as fake:
        assert run_once(fake) == 0
    # A fresh attempt reports 1, 2, 3, then 4 with the proposal.
    assert writes(fake) == [
        ("checkpoint", 1),
        ("checkpoint", 2),
        ("checkpoint", 3),
        ("propose-plan", 4),
    ]
    # Every envelope speaks the store's protocol; every other message stays 1.0.
    envelopes = {"claim", "checkpoint", "propose-plan", "release"}
    assert {
        r["op"]: r["body"]["protocol_version"] for r in fake.requests if r["op"] in envelopes
    } == {"claim": "1.1", "checkpoint": "1.1", "propose-plan": "1.1"}
    assert {r["body"]["protocol_version"] for r in fake.requests if r["op"] not in envelopes} == {
        "1.0"
    }
    claim = next(r for r in fake.requests if r["op"] == "claim")
    assert "fixture_units" not in claim["body"]["command"]  # the claim reports nothing
    # An attempt resuming after verified checkpoint 1 counts only what it wrote itself: 1, 2, 3.
    with Fake11(standard_routes(prior=[verified(1, 1, full[0][1])])) as fake:
        assert run_once(fake) == 0
    assert writes(fake) == [("checkpoint", 1), ("checkpoint", 2), ("propose-plan", 3)]
    # A stop mid-attempt releases with the count so far.
    module = run_module()
    stop = module.Stop()

    class StopAfterFirst(module.Hooks):
        def after_checkpoint(self, attempt_no, seq):
            stop.set()

    with Fake11(standard_routes()) as fake:
        assert (
            module.run(make_client(fake), planner(), StopAfterFirst(), once=False, stop=stop) == 0
        )
    assert writes(fake) == [("checkpoint", 1), ("release", 1)]
    # A Slice 2 store announces 1.0: byte for byte as before, no report and no final release anywhere,
    # even when the renewal is refused.
    for routes in (standard_routes(), refusing_renewal(standard_routes())):
        with Fake(routes) as fake:
            assert (
                module.run(
                    make_client(fake),
                    planner(),
                    idle_after_first_checkpoint(module, monkeypatch),
                    once=True,
                )
                == 0
            )
        assert {r["body"]["protocol_version"] for r in fake.requests} == {"1.0"}
        assert not [r for r in fake.requests if "fixture_units" in r["body"].get("command", {})]
        assert "release" not in fake.ops()
    assert fake.ops()[-1] == "renew"

    # After the owner closed the attempt, the worker's next command still carries its count, once.
    for reason, final in (
        ("attempt_closed", 1),
        ("lease_expired", 1),
        ("stale_fence", 1),
        ("control_changed", 1),
        ("checkpoint_too_large", 1),
        ("checkpoint_sequence_invalid", 1),
        ("digest_mismatch", 1),
        ("fixture_report_regressed", 1),
        ("scope_changed", 1),
        ("parent_not_eligible", 1),
    ):
        stop = module.Stop()
        routes = standard_routes(checkpoint=rejecting(reason))
        one_discovery_then_stop(routes, stop)
        with Fake11(routes) as fake:
            assert module.run(make_client(fake), planner(), once=False, stop=stop) == 0
        sent = writes(fake)
        assert sent == [("checkpoint", 1), ("checkpoint", 2), *([("release", 2)] * final)], reason
        # The final release is a new command, and the worker then returns to discovery and stays quiet.
        ids = [r["body"]["command_id"] for r in fake.requests if r["op"] in WRITES]
        assert len(set(ids)) == len(ids)
        assert fake.ops()[-1] == "discover" and fake.ops().count("claim") == 1
    # A refused renewal delivers the count with no write to carry it; the release outcome is ignored.
    stop = module.Stop()
    routes = refusing_renewal(standard_routes())
    routes["release"] = lambda f, b: receipt(b, outcome="rejected", reason="attempt_closed")
    one_discovery_then_stop(routes, stop)
    with Fake11(routes) as fake:
        assert (
            module.run(
                make_client(fake),
                planner(),
                idle_after_first_checkpoint(module, monkeypatch),
                once=False,
                stop=stop,
            )
            == 0
        )
    assert writes(fake) == [("checkpoint", 1), ("release", 1)]
    assert fake.ops()[-4:] == ["checkpoint", "renew", "release", "discover"]


def test_final_report_keeps_the_original_identity_and_ignores_unavailability(monkeypatch):
    module = run_module()
    for rejected_op in ("renew", "checkpoint"):
        routes = (
            refusing_renewal(standard_routes()) if rejected_op == "renew" else standard_routes()
        )
        calls = []

        def stale_once(fake, body):
            calls.append(1)
            if len(calls) == 1:
                return transport_error("stale_instance", status=409)
            if rejected_op == "renew":
                return transport_error("attempt_closed", status=409)
            return receipt(body, outcome="rejected", reason="attempt_closed")

        routes[rejected_op] = stale_once
        with Fake11(routes) as fake:
            hooks = (
                idle_after_first_checkpoint(module, monkeypatch) if rejected_op == "renew" else None
            )
            assert run_once(fake, hooks=hooks) == 0
        assert fake.ops().count("hello") == 2
        assert "release" not in fake.ops()

    routes = standard_routes(checkpoint=rejecting("attempt_closed"))
    routes["release"] = lambda fake, body: transport_error("storage_unavailable")
    with Fake11(routes) as fake:
        assert run_once(fake) == 0  # failed best-effort evidence must not change the run outcome
    releases = [r for r in fake.requests if r["op"] == "release"]
    assert releases and len({r["body"]["command_id"] for r in releases}) == 1

    routes = standard_routes(checkpoint=rejecting("attempt_closed"))
    routes["release"] = lambda fake, body: transport_error("stale_instance", status=409)
    with Fake11(routes) as fake:
        assert run_once(fake) == 0
    # Even a re-hello during the final release's own retry must not resend it as a new holder.
    assert fake.ops().count("release") == 1


def test_recovered_claim_after_rehello_never_reports_as_the_retired_holder():
    routes = standard_routes(checkpoint=rejecting("stale_fence", at_seq=1))
    held = {}

    def lost_claim(fake, body):
        held["body"] = body
        fake.instance = str(uuid.uuid4())  # original claim committed, but that instance retired
        return DROP

    def original(fake, body):
        assert body["command_id"] == held["body"]["command_id"]
        return receipt(
            held["body"],
            attempt_no=1,
            fence=1,
            lease_ms=30000,
            released_scope=SCOPE,
            duplicate=True,
        )

    routes.update(claim=lost_claim, result=original)
    with Fake11(routes) as fake:
        assert run_once(fake) == 0
    assert fake.ops().count("hello") == 2 and "result" in fake.ops()
    assert writes(fake) == []  # neither a planning step nor a release under the new identity

    # If no original claim committed, a fresh applied claim under the new instance is valid.
    routes = standard_routes(checkpoint=rejecting("checkpoint_too_large", at_seq=1))
    claim = routes["claim"]
    seen = []

    def stale_before_commit(fake, body):
        seen.append(1)
        return (
            transport_error("stale_instance", status=409) if len(seen) == 1 else claim(fake, body)
        )

    routes.update(
        claim=stale_before_commit,
        result=lambda fake, body: transport_error("original_unresolved", status=404),
    )
    with Fake11(routes) as fake:
        assert run_once(fake) == 0
    assert fake.ops().count("hello") == 2
    assert writes(fake) == [("checkpoint", 1), ("release", 1)]


def write_store(home, level):
    """Marker, registration and (level 3) accounting file under `home`, on a free loopback port."""
    marker = evaluation_marker(("u_one",))
    (home / "data/system/aven").mkdir(parents=True)
    (home / "data/system/aven/evaluation.json").write_text(json.dumps(marker), encoding="utf-8")
    registration = handoff_registration(marker, port=free_port(), workers=("w_alpha", "w_beta"))
    files = [("aven-handoff/registration.json", registration)]
    if level == 3:
        files.append(("aven-accounting/accounting.json", accounting_file(marker, registration)))
    for name, value in files:
        path = home / "data/system" / name
        path.parent.mkdir(mode=0o700)
        os.chmod(path.parent, 0o700)
        path.write_text(json.dumps(value), encoding="utf-8")
        os.chmod(path, 0o600)
    return SimpleNamespace(
        port=registration["listener_port"],
        secrets={w["worker_id"]: w["secret"] for w in registration["workers"]},
    )


class Recording(Wrapped):
    """The owner worker port, remembering every command the listener passed on."""

    def __init__(self, owner):
        super().__init__(owner)
        self.commands = []

    async def worker_command(self, proof, envelope):
        result = await Wrapped.worker_command(self, proof, envelope)
        command = envelope.command
        self.commands.append(
            (
                command.operation,
                getattr(command, "fixture_units", None),
                result.outcome,
                result.reason,
            )
        )
        return result


@asynccontextmanager
async def listening(home, level, port_class=Wrapped):
    from deeptutor.api.responsibility_worker_listener import start_worker_listener

    home.mkdir(exist_ok=True)
    reg = write_store(home, level)
    clock = Clock()
    owner = owner_v(home, access=FakeAccess(), clock=clock)
    await owner.start()
    assert owner.worker_protocol == ("1.1" if level == 3 else "1.0")
    port = port_class(owner)
    listener = await start_worker_listener(port, owner.handoff_binding())
    try:
        yield SimpleNamespace(owner=owner, port=port, listener=listener, reg=reg, clock=clock)
    finally:
        await listener.close()
        await owner.close()


def body(protocol, operation, assignment_id, **fields):
    return {
        "protocol_version": protocol,
        "command_id": str(uuid.uuid4()),
        "command": {"operation": operation, "assignment_id": assignment_id, **fields},
    }


def checkpoint_body(protocol, assignment_id, fence, seq=1, **fields):
    payload = {"step": seq}
    return body(
        protocol,
        "checkpoint",
        assignment_id,
        attempt_no=1,
        fence=fence,
        seq=seq,
        payload=payload,
        digest=handoff.payload_digest(payload),
        **fields,
    )


def fingerprint_of(protocol, operation, **fields):
    command = dict(operation=operation, assignment_id=ASSIGNMENT_ID, **fields)
    if operation != "claim":
        command.update(attempt_no=1, fence=1)
    if operation == "checkpoint":
        command.update(seq=1, payload={"step": 1}, digest=handoff.payload_digest({"step": 1}))
    envelope = WorkerCommandEnvelope(
        protocol_version=protocol, command_id=COMMAND_ID, command=command
    )
    return handoff.worker_command_fingerprint("w_alpha", envelope)


@pytest.mark.asyncio
async def test_level3_listener_requires_reports_and_level2_refuses_them(
    tmp_path, require_qualified_storage
):
    qualified(require_qualified_storage)
    # 1.0 fingerprints are byte-identical to Slice 2's; a 1.1 fingerprint also covers the report.
    for operation, pinned in V1_FINGERPRINTS.items():
        assert fingerprint_of("1.0", operation) == pinned
    assert (
        len(
            {fingerprint_of("1.1", "checkpoint", fixture_units=units) for units in (1, 2)}
            | {V1_FINGERPRINTS["checkpoint"]}
        )
        == 3
    )

    async def send(worker, operation, value, **kwargs):
        status, signature, payload, request_signature = await threaded(
            worker.send, operation, value, **kwargs
        )
        assert worker.signed_by_listener(
            status, signature, payload, request_signature, kwargs.get("sequence", worker.sequence)
        )
        return status, json.loads(payload), payload

    async with listening(tmp_path / "v3", 3) as v3, listening(tmp_path / "v2", 2) as v2:
        for store, protocol, other in ((v3, "1.1", "1.0"), (v2, "1.0", "1.1")):
            store.worker = Raw(store.reg)
            _, _, payload, _ = await threaded(store.worker.hello)
            assert json.loads(payload)["protocol_version"] == protocol
            store.record, store.aid = await admitted(store.owner)
            store.commands = lambda store=store: store.port.calls.count("worker_command")
            # An envelope for the other level is a signed refusal before the owner, and its sequence is spent.
            status, value, payload = await send(
                store.worker, "claim", body(other, "claim", store.aid)
            )
            assert (status, code_of(payload)) == (422, ("worker_protocol_mismatch", "not_applied"))
            assert store.commands() == 0
            spent = store.worker.sequence
            status, value, payload = await send(
                store.worker, "claim", body(other, "claim", store.aid), sequence=spent
            )
            assert (status, code_of(payload)) == (409, ("sequence_replayed", "not_applied"))

        # Level 3: the claim at 1.1 applies; a checkpoint without its count, or a 1.0 one with a count, is invalid.
        status, claimed, _ = await send(v3.worker, "claim", body("1.1", "claim", v3.aid))
        assert (status, claimed["outcome"], claimed["fence"]) == (200, "applied", 1)
        for value in (
            checkpoint_body("1.1", v3.aid, 1),
            checkpoint_body("1.0", v3.aid, 1, fixture_units=1),
            checkpoint_body("1.0", v3.aid, 1, fixture_units=None),
            checkpoint_body("1.0", v3.aid, 1),
        ):
            status, _, payload = await send(v3.worker, "checkpoint", value)
            expected = (
                "worker_protocol_mismatch"
                if value["protocol_version"] == "1.0" and "fixture_units" not in value["command"]
                else "invalid_request"
            )
            assert (status, code_of(payload)) == (422, (expected, "not_applied")), value
        assert v3.commands() == 1
        report = checkpoint_body("1.1", v3.aid, 1, fixture_units=1)
        status, applied, _ = await send(v3.worker, "checkpoint", report)
        assert (status, applied["outcome"], applied["checkpoint_seq"], applied["duplicate"]) == (
            200,
            "applied",
            1,
            False,
        )
        status, again, _ = await send(v3.worker, "checkpoint", report)
        assert (status, again["duplicate"]) == (200, True)
        changed = {**report, "command": {**report["command"], "fixture_units": 2}}
        status, _, payload = await send(v3.worker, "checkpoint", changed)
        assert (status, code_of(payload)) == (409, ("command_conflict", "not_applied"))
        view = await v3.owner.accounting(actor("u_one"), v3.record.responsibility_id)
        assert [
            (a.attempt_no, a.units[2].consumed, a.units[2].reserved) for a in view.attempts
        ] == [(1, 1, 16)]

        # Level 2: a report, and the 1.1 envelope that carries it, are refused; 1.0 traffic is unchanged.
        for value in (
            checkpoint_body("1.1", v2.aid, 1, fixture_units=1),
            checkpoint_body("1.0", v2.aid, 1, fixture_units=1),
            checkpoint_body("1.0", v2.aid, 1, fixture_units=None),
        ):
            status, _, payload = await send(v2.worker, "checkpoint", value)
            expected = (
                "worker_protocol_mismatch"
                if value["protocol_version"] == "1.1"
                else "invalid_request"
            )
            assert (status, code_of(payload)) == (422, (expected, "not_applied")), value
        assert v2.commands() == 0
        status, claimed, _ = await send(v2.worker, "claim", body("1.0", "claim", v2.aid))
        assert (status, claimed["outcome"]) == (200, "applied")
        status, step, _ = await send(v2.worker, "checkpoint", checkpoint_body("1.0", v2.aid, 1))
        assert (status, step["outcome"], step["reason"]) == (200, "applied", "checkpoint_recorded")


@pytest.mark.asyncio
async def test_real_worker_counts_reach_the_ledger_and_survive_a_pause(
    tmp_path, require_qualified_storage, monkeypatch
):
    qualified(require_qualified_storage)
    client_module = import_module("deeptutor.workers.synthetic_planner.client")
    module, plans = run_module(), planner()
    async with listening(tmp_path, 3, Recording) as s:
        record, aid = await admitted(s.owner)
        loop = asyncio.get_running_loop()
        client = client_module.Client("w_alpha", s.reg.secrets["w_alpha"], s.reg.port, retries=3)

        class PauseAfterFirst(module.Hooks):
            def after_checkpoint(self, attempt_no, seq):
                if seq == 1:
                    asyncio.run_coroutine_threadsafe(
                        s.owner.command(actor("u_one"), control(record, "pause")), loop
                    ).result(10)

        assert await threaded(module.run, client, plans, PauseAfterFirst(), True) == 0
        # The pause closed attempt 1 under the worker after its first report (15 uncertain). Its next
        # checkpoint carried 2 and was refused; the one release it sends after that adds nothing.
        assert s.port.commands == [
            ("claim", None, "applied", "claimed"),
            ("checkpoint", 1, "applied", "checkpoint_recorded"),
            ("checkpoint", 2, "rejected", "attempt_closed"),
            ("release", 2, "rejected", "attempt_closed"),
        ]
        view = await s.owner.accounting(actor("u_one"), record.responsibility_id)
        fixture = view.units[2]
        assert (fixture.used, fixture.in_use_now, fixture.uncertain) == (2, 0, 0)
        (attempt,) = view.attempts
        assert (attempt.state, attempt.outcome) == ("settled", "reported_later")
        assert (
            attempt.units[2].consumed,
            attempt.units[2].settled,
            attempt.units[2].released,
            attempt.units[2].uncertain,
        ) == (2, 2, 14, 0)

        # Exercise worker-detected expiry before the owner's scheduled sweep.
        later, later_aid = await admitted(s.owner)
        monkeypatch.setattr(s.owner, "_maybe_sweep", lambda: None)
        monkeypatch.setattr(s.owner, "_sweep_wait", lambda: None)
        s.port.commands.clear()
        s.clock.offset += 1  # past the discovery interval

        class LapseAfterFirst(module.Hooks):
            def after_checkpoint(self, attempt_no, seq):
                if seq == 1:
                    s.clock.offset += 31  # the owner's clock passes the 30 s lease

        assert await threaded(module.run, client, plans, LapseAfterFirst(), True) == 0
        assert s.port.commands == [
            ("claim", None, "applied", "claimed"),
            ("checkpoint", 1, "applied", "checkpoint_recorded"),
            ("checkpoint", 2, "rejected", "lease_expired"),
            ("release", 2, "rejected", "attempt_closed"),
        ]
        view = await s.owner.accounting(actor("u_one"), later.responsibility_id)
        (attempt,) = view.attempts
        assert (view.units[2].used, view.units[2].uncertain, attempt.outcome) == (
            2,
            0,
            "reported_later",
        )
