"""Synthetic planner worker: planner, signing client, guard and run loop (plan T5).

The listener is an in-test stdlib stub that implements the plan's signing
contract with the shared wire module; the real listener is tested elsewhere.
"""

import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import uuid

import pytest

from deeptutor.services.responsibility import handoff
from deeptutor.workers import handoff_wire as wire

REPO = Path(__file__).resolve().parents[2]
WORKERS_DIR = REPO / "deeptutor" / "workers"
WORKER = "w_planner"
SECRET = "ab" * 32
HANDLE = "10000000-0000-4000-8000-000000000001"
ASSIGNMENT = HANDLE
SCOPE_FIELDS = {
    "scope_version": 2,
    "title": "Learn linear algebra",
    "outcome": "Pass the exam",
    "completion_criteria": ["Explain eigenvectors", "Solve 20 problems", "x" * 400],
}
SCOPE = {**SCOPE_FIELDS, "scope_digest": handoff.payload_digest(SCOPE_FIELDS)}
DROP = object()


def planner():
    return import_module("deeptutor.workers.synthetic_planner.planner")


def client_module():
    return import_module("deeptutor.workers.synthetic_planner.client")


def run_module():
    return import_module("deeptutor.workers.synthetic_planner.run")


# ---------------------------------------------------------------- fake listener


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_POST(self):
        self.server.fake.handle(self)


def transport_error(code, outcome="not_applied", status=503):
    return status, {
        "protocol_version": "1.0",
        "error": {"code": code, "message": code, "outcome": outcome},
    }


def receipt(body, outcome="applied", reason="applied", **fields):
    command = body["command"]
    value = {
        "protocol_version": "1.0",
        "command_id": body["command_id"],
        "operation": command["operation"],
        "outcome": outcome,
        "reason": reason,
        "assignment_id": command["assignment_id"],
        "attempt_no": None,
        "fence": None,
        "checkpoint_seq": None,
        "digest": None,
        "closure": None,
        "lease_ms": None,
        "released_scope": None,
        "prior_checkpoints": [],
        "duplicate": False,
    }
    value.update(fields)
    return (200 if outcome == "applied" else 409), value


class Fake:
    def __init__(self, routes=None, worker_id=WORKER, secret=SECRET):
        self.worker_id, self.secret, self.routes = worker_id, secret, dict(routes or {})
        self.requests, self.errors = [], []
        self.lock = threading.Lock()
        self.inflight = self.max_inflight = 0
        self.sign_mode = "good"
        self.instance = self.incarnation = self.challenge = None
        self.last_seq = -1
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.fake = self
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.incarnation = str(uuid.uuid4())

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()

    def ops(self):
        return [r["op"] for r in self.requests]

    def restart(self):
        self.incarnation = str(uuid.uuid4())

    def _reply(self, h, status, obj, instance, seq, req_sig):
        data = json.dumps(obj, separators=(",", ":")).encode()
        mode = self.sign_mode
        signature = None
        if mode != "none":
            message = wire.response_string(
                self.worker_id,
                instance,
                seq + (1 if mode == "wrong_seq" else 0),
                status,
                b"{}" if mode == "wrong_body" else data,
                req_sig,
            )
            signature = wire.sign("1" * 64 if mode == "wrong_secret" else self.secret, message)
        h.send_response(status)
        h.send_header("Content-Type", "application/json")
        h.send_header("Content-Length", str(len(data)))
        if signature:
            h.send_header("X-Aven-Signature", signature)
        h.end_headers()
        h.wfile.write(data)

    def handle(self, h):
        body = h.rfile.read(int(h.headers.get("Content-Length", "0")))
        path = h.path
        op = path[len(wire.PATH_PREFIX) :]
        worker = h.headers.get("X-Aven-Worker")
        if worker != self.worker_id or op not in wire.OPERATIONS:
            h.send_response(401)
            h.send_header("Content-Length", "0")
            h.end_headers()
            return
        parsed = wire.strict_json(body)
        if op == "challenge":
            self.challenge = os.urandom(32).hex()
            self.requests.append({"op": op, "seq": 0, "body": parsed, "headers": dict(h.headers)})
            return self._reply(
                h, 200, {"protocol_version": "1.0", "challenge": self.challenge}, None, 0, None
            )
        raw_instance, raw_inc = (
            h.headers.get("X-Aven-Instance"),
            h.headers.get("X-Aven-Incarnation"),
        )
        instance = None if raw_instance == "-" else raw_instance
        incarnation = None if raw_inc == "-" else raw_inc
        seq = int(h.headers.get("X-Aven-Sequence"))
        challenge = h.headers.get("X-Aven-Challenge")
        signature = h.headers.get("X-Aven-Signature")
        message = wire.request_string(
            "POST", path, worker, instance, incarnation, seq, challenge, body
        )
        ok = wire.verify(self.secret, message, signature)
        self.requests.append(
            {
                "op": op,
                "seq": seq,
                "body": parsed,
                "sig_ok": ok,
                "instance": instance,
                "incarnation": incarnation,
                "challenge": challenge,
                "headers": dict(h.headers),
            }
        )
        if not ok:
            self.errors.append("bad request signature")
            h.send_response(401)
            h.send_header("Content-Length", "0")
            h.end_headers()
            return
        if op == "hello":
            if challenge != self.challenge:
                status, obj = transport_error("challenge_invalid", status=401)
                return self._reply(h, status, obj, None, 0, signature)
            self.challenge = None
            self.instance, self.last_seq = str(uuid.uuid4()), 0
            obj = {
                "protocol_version": "1.0",
                "worker_id": worker,
                "instance_id": self.instance,
                "owner_incarnation": self.incarnation,
                "limits": {
                    "lease_ms": 30000,
                    "checkpoints_per_attempt": 16,
                    "checkpoint_bytes": 16384,
                    "proposal_bytes": 32768,
                    "discovery_rows": 8,
                    "discovery_interval_ms": 500,
                },
            }
            return self._reply(h, 200, obj, self.instance, 0, signature)
        if incarnation != self.incarnation:
            status, obj = transport_error("stale_incarnation", status=409)
            return self._reply(h, status, obj, instance, seq, signature)
        if instance != self.instance:
            status, obj = transport_error("stale_instance", status=409)
            return self._reply(h, status, obj, instance, seq, signature)
        if seq <= self.last_seq:
            status, obj = transport_error("sequence_replayed", status=409)
            return self._reply(h, status, obj, instance, seq, signature)
        self.last_seq = seq
        with self.lock:
            self.inflight += 1
            self.max_inflight = max(self.max_inflight, self.inflight)
        try:
            outcome = self.routes[op](self, parsed)
        finally:
            with self.lock:
                self.inflight -= 1
        if outcome is DROP:
            h.close_connection = True
            return
        self._reply(h, outcome[0], outcome[1], instance, seq, signature)


def standard_routes(prior=(), handles=(HANDLE,), checkpoint=None):
    state = {"discovered": False}

    def discover(fake, body):
        found = [] if state["discovered"] else list(handles)
        state["discovered"] = True
        return 200, {"protocol_version": "1.0", "handles": found}

    def claim(fake, body):
        return receipt(
            body,
            attempt_no=1,
            fence=1,
            lease_ms=30000,
            released_scope=SCOPE,
            prior_checkpoints=list(prior),
        )

    def checkpoint_route(fake, body):
        command = body["command"]
        return receipt(
            body,
            attempt_no=command["attempt_no"],
            fence=command["fence"],
            checkpoint_seq=command["seq"],
            digest=command["digest"],
        )

    return {
        "discover": discover,
        "claim": claim,
        "checkpoint": checkpoint or checkpoint_route,
        "propose-plan": checkpoint_route,
        "release": lambda fake, body: receipt(
            body, attempt_no=body["command"]["attempt_no"], fence=body["command"]["fence"] + 1
        ),
        "renew": lambda fake, body: (
            200,
            {
                "protocol_version": "1.0",
                **{k: body[k] for k in ("assignment_id", "attempt_no", "fence")},
                "lease_remaining_ms": 29000,
            },
        ),
        "result": lambda fake, body: transport_error("original_unresolved", "unknown"),
    }


def make_client(fake, **kwargs):
    kwargs.setdefault("sleep", lambda seconds: None)
    return client_module().Client(WORKER, SECRET, fake.port, **kwargs)


# --------------------------------------------------------------------- planner


def steps(prior=()):
    return list(planner().plan_steps(SCOPE, list(prior)))


def test_planner_emits_fixed_four_track_plan_with_u2_fixture_limits_as_data():
    plan = steps()[-1][1]
    assert steps()[-1][0] == "propose"
    value = handoff.validate_plan(plan, SCOPE["scope_version"], SCOPE["scope_digest"])
    assert [t.track_id for t in value.tracks] == [
        "research-1",
        "research-2",
        "synthesis",
        "challenge",
    ]
    assert plan["fixture_limits"] == dict(handoff.U2_PLAN_LIMITS)
    assert plan["tracks"][0]["objective"] == "Survey candidate resources for: Learn linear algebra"
    assert (
        plan["tracks"][1]["objective"]
        == "Assess prerequisites and exercises for: Learn linear algebra"
    )
    assert (
        plan["tracks"][2]["objective"]
        == "Combine findings into a study plan for: Learn linear algebra"
    )
    assert plan["tracks"][3]["objective"].startswith(
        "Challenge the plan against the completion criteria of: "
    )
    assert plan["tracks"][0]["expected_evidence"][:2] == [
        "Explain eigenvectors",
        "Solve 20 problems",
    ]
    assert plan["tracks"][0]["expected_evidence"][2] == "x" * 300
    assert planner().payload_digest(plan) == handoff.payload_digest(plan)
    assert planner().payload_digest({"é": [1, 2.5, None]}) == handoff.payload_digest(
        {"é": [1, 2.5, None]}
    )


def test_planner_is_deterministic_for_the_same_scope():
    assert steps() == steps()
    assert planner().payload_digest(steps()[-1][1]) == planner().payload_digest(steps()[-1][1])


def test_planner_writes_progress_checkpoint_after_each_of_first_three_tracks():
    result = steps()
    assert [kind for kind, _ in result] == ["checkpoint", "checkpoint", "checkpoint", "propose"]
    assert [payload["track_id"] for kind, payload in result[:3]] == [
        "research-1",
        "research-2",
        "synthesis",
    ]
    for index, (_, payload) in enumerate(result[:3], start=1):
        assert payload["step"] == index
        assert len(handoff.canonical_json(payload)) <= 16384


def verified(attempt, seq, payload):
    return {
        "attempt_no": attempt,
        "seq": seq,
        "kind": "progress",
        "payload": payload,
        "digest": handoff.payload_digest(payload),
    }


def test_planner_resumes_from_last_verified_checkpoint_to_identical_plan():
    full = steps()
    prior = [verified(1, i + 1, payload) for i, (_, payload) in enumerate(full[:2])]
    resumed = steps(prior)
    assert [kind for kind, _ in resumed] == ["checkpoint", "propose"]
    assert resumed[0][1]["track_id"] == "synthesis"
    assert resumed[-1] == full[-1]
    foreign = [verified(1, 1, {"step": 1, "track_id": "other"})]
    assert [kind for kind, _ in steps(foreign)] == ["checkpoint"] * 3 + ["propose"]
    assert [
        kind for kind, _ in steps([verified(1, 1, full[0][1])] * 1 + [verified(1, 2, full[2][1])])
    ] == (["checkpoint"] * 2 + ["propose"])


# ---------------------------------------------------------------------- client


def test_client_signs_requests_and_verifies_responses():
    with Fake(standard_routes(handles=())) as fake:
        client = make_client(fake)
        hello = client.challenge_hello()
        assert client.discover() == []
        assert hello["instance_id"] == fake.instance
    assert fake.ops() == ["challenge", "hello", "discover"]
    challenge_request, hello_request, discover_request = fake.requests
    assert "X-Aven-Signature" not in challenge_request["headers"]
    assert (
        hello_request["sig_ok"] and hello_request["seq"] == 0 and hello_request["instance"] is None
    )
    assert hello_request["challenge"] and hello_request["body"] == {"protocol_version": "1.0"}
    assert discover_request["sig_ok"] and discover_request["seq"] == 1
    assert (
        discover_request["instance"] == fake.instance
        and discover_request["incarnation"] == fake.incarnation
    )
    assert fake.errors == []


def test_client_sequence_strictly_increases_over_a_conversation():
    with Fake(standard_routes()) as fake:
        client = make_client(fake)
        client.challenge_hello()
        client.discover()
        client.claim(ASSIGNMENT)
        client.renew(ASSIGNMENT, 1, 1)
        client.checkpoint(ASSIGNMENT, 1, 1, 1, {"step": 1})
    sequences = [r["seq"] for r in fake.requests if r["op"] not in ("challenge", "hello")]
    assert sequences == [1, 2, 3, 4]
    checkpoint = fake.requests[-1]["body"]["command"]
    assert checkpoint["digest"] == handoff.payload_digest({"step": 1}) and checkpoint["seq"] == 1


@pytest.mark.parametrize("mode", ["none", "wrong_secret", "wrong_body", "wrong_seq"])
def test_client_rejects_unsigned_or_wrongly_signed_listener(mode):
    with Fake(standard_routes()) as fake:
        fake.sign_mode = mode
        client = make_client(fake)
        with pytest.raises(client_module().ImpostorError):
            client.challenge_hello()
        assert fake.ops() == ["challenge"]
        fake.sign_mode = "good"
        client.challenge_hello()
        fake.sign_mode = mode
        before = len(fake.requests)
        with pytest.raises(client_module().ImpostorError):
            client.claim(ASSIGNMENT)
        assert len(fake.requests) == before + 1


def test_client_rejects_an_unsigned_unknown_worker_response():
    with Fake(standard_routes()) as fake:
        fake.worker_id = "w_other"
        client = make_client(fake)
        with pytest.raises(client_module().ImpostorError):
            client.challenge_hello()
        assert fake.requests == []


def test_client_retries_same_command_id_with_new_sequence_after_unknown():
    routes = standard_routes()
    calls = []

    def claim(fake, body):
        calls.append(body["command_id"])
        if len(calls) == 1:
            return DROP
        status, value = receipt(body, attempt_no=1, fence=1, lease_ms=30000, released_scope=SCOPE)
        value["duplicate"] = True
        return status, value

    routes["claim"] = claim
    with Fake(routes) as fake:
        client = make_client(fake)
        client.challenge_hello()
        result = client.claim(ASSIGNMENT)
    claims = [r for r in fake.requests if r["op"] == "claim"]
    assert len(claims) == 2 and result["duplicate"] is True
    assert (
        claims[0]["body"]["command_id"] == claims[1]["body"]["command_id"] == result["command_id"]
    )
    assert claims[1]["seq"] > claims[0]["seq"]
    assert "result" not in fake.ops()


def test_client_resolves_by_result_after_new_hello_before_claiming_again():
    routes = standard_routes()
    original = {}

    def claim(fake, body):
        original["body"] = body
        fake.restart()
        return DROP

    def result(fake, body):
        assert body["command_id"] == original["body"]["command_id"]
        status, value = receipt(original["body"], attempt_no=1, fence=1, lease_ms=30000)
        return 200, value

    routes.update(claim=claim, result=result)
    with Fake(routes) as fake:
        client = make_client(fake)
        client.challenge_hello()
        value = client.claim(ASSIGNMENT)
    assert value["command_id"] == original["body"]["command_id"]
    # The retry on the old instance is refused as stale before dispatch; the
    # client then re-helloes and asks for the receipt instead of claiming again.
    assert fake.ops() == ["challenge", "hello", "claim", "claim", "challenge", "hello", "result"]
    assert fake.requests[2]["body"]["command_id"] == fake.requests[3]["body"]["command_id"]


def test_client_reissues_same_command_id_when_result_is_unresolved():
    routes = standard_routes()
    seen = []

    def claim(fake, body):
        seen.append(body["command_id"])
        if len(seen) == 1:
            fake.restart()
            return DROP
        return receipt(body, attempt_no=1, fence=1, lease_ms=30000)

    routes["claim"] = claim
    with Fake(routes) as fake:
        client = make_client(fake)
        client.challenge_hello()
        client.claim(ASSIGNMENT)
    assert fake.ops() == [
        "challenge",
        "hello",
        "claim",
        "claim",
        "challenge",
        "hello",
        "result",
        "claim",
    ]
    assert len(seen) == 2 and seen[0] == seen[1]


@pytest.mark.parametrize("code", ["read_only", "evaluation_expired", "inspection_expired"])
def test_client_treats_expiry_and_read_only_as_terminal_without_retry(code):
    routes = standard_routes()
    routes["claim"] = lambda fake, body: transport_error(code)
    with Fake(routes) as fake:
        client = make_client(fake)
        client.challenge_hello()
        with pytest.raises(client_module().TerminalRefusal) as raised:
            client.claim(ASSIGNMENT)
    assert raised.value.code == code
    assert fake.ops().count("claim") == 1


def test_client_surfaces_renew_refusal_without_retry():
    routes = standard_routes()
    routes["renew"] = lambda fake, body: transport_error("stale_fence", status=409)
    with Fake(routes) as fake:
        client = make_client(fake)
        client.challenge_hello()
        with pytest.raises(client_module().Refused) as raised:
            client.renew(ASSIGNMENT, 1, 1)
    assert raised.value.code == "stale_fence" and fake.ops().count("renew") == 1


def test_client_gives_up_after_bounded_transient_retries():
    routes = standard_routes()
    routes["discover"] = lambda fake, body: transport_error("worker_busy")
    with Fake(routes) as fake:
        client = make_client(fake, retries=3)
        client.challenge_hello()
        with pytest.raises(client_module().Unavailable):
            client.discover()
    assert fake.ops().count("discover") == 3


# -------------------------------------------------------------------- run loop


def test_run_loop_keeps_one_command_in_flight_and_completes_a_plan():
    with Fake(standard_routes()) as fake:
        code = run_module().run(make_client(fake), planner(), once=True)
    assert code == 0 and fake.max_inflight == 1
    assert fake.ops() == [
        "challenge",
        "hello",
        "discover",
        "claim",
        "checkpoint",
        "checkpoint",
        "checkpoint",
        "propose-plan",
    ]
    writes = [
        r["body"]["command"] for r in fake.requests if r["op"] in ("checkpoint", "propose-plan")
    ]
    assert [c["seq"] for c in writes] == [1, 2, 3, 4]
    assert all(c["attempt_no"] == 1 and c["fence"] == 1 for c in writes)
    proposal = writes[-1]
    handoff.validate_plan(proposal["plan"], SCOPE["scope_version"], SCOPE["scope_digest"])
    assert proposal["digest"] == handoff.payload_digest(proposal["plan"])
    ids = [r["body"]["command_id"] for r in fake.requests if "command_id" in r["body"]]
    assert len(set(ids)) == len(ids)


def test_run_loop_continues_from_verified_checkpoints_returned_at_claim():
    full = steps()
    prior = [verified(1, 1, full[0][1]), verified(1, 2, full[1][1])]
    with Fake(standard_routes(prior=prior)) as fake:
        assert run_module().run(make_client(fake), planner(), once=True) == 0
    assert fake.ops()[4:] == ["checkpoint", "propose-plan"]
    command = fake.requests[4]["body"]["command"]
    assert command["seq"] == 1 and command["payload"]["track_id"] == "synthesis"
    assert fake.requests[-1]["body"]["command"]["plan"] == full[-1][1]


def test_run_loop_abandons_assignment_on_stale_fence_without_release():
    def checkpoint(fake, body):
        return receipt(body, outcome="rejected", reason="stale_fence")

    with Fake(standard_routes(checkpoint=checkpoint)) as fake:
        assert run_module().run(make_client(fake), planner(), once=True) == 0
    assert fake.ops()[3:] == ["claim", "checkpoint"]


def test_run_loop_skips_a_rejected_claim_and_continues():
    routes = standard_routes(handles=(HANDLE, "20000000-0000-4000-8000-000000000002"))
    good = routes["claim"]
    routes["claim"] = lambda fake, body: (
        receipt(body, outcome="rejected", reason="assignment_not_claimable")
        if body["command"]["assignment_id"] == HANDLE
        else good(fake, body)
    )
    with Fake(routes) as fake:
        assert run_module().run(make_client(fake), planner(), once=True) == 0
    assert fake.ops().count("claim") == 2 and fake.ops()[-1] == "propose-plan"


@pytest.mark.parametrize(
    "where,code",
    [
        ("claim", "read_only"),
        ("checkpoint", "evaluation_expired"),
        ("discover", "read_only"),
    ],
)
def test_run_loop_stops_on_terminal_refusals(where, code):
    routes = standard_routes()
    routes[where] = lambda fake, body: transport_error(code)
    with Fake(routes) as fake:
        result = run_module().run(make_client(fake), planner(), once=False)
        count = fake.ops().count(where)
    assert result == 71 and count == 1 and fake.max_inflight <= 1
    assert "release" not in fake.ops()


def test_run_loop_exits_on_unauthenticated_listener():
    with Fake(standard_routes()) as fake:
        fake.sign_mode = "wrong_secret"
        assert run_module().run(make_client(fake), planner(), once=True) == 72


def test_run_loop_releases_when_stop_is_requested_mid_attempt():
    module = run_module()
    stop = module.Stop()

    class Hooks(module.Hooks):
        def after_checkpoint(self, attempt_no, seq):
            stop.set()

    with Fake(standard_routes()) as fake:
        assert module.run(make_client(fake), planner(), Hooks(), once=False, stop=stop) == 0
    assert fake.ops()[3:] == ["claim", "checkpoint", "release"]
    release = fake.requests[-1]["body"]["command"]
    assert release == {
        "operation": "release",
        "assignment_id": ASSIGNMENT,
        "attempt_no": 1,
        "fence": 1,
    }


def test_run_hooks_fire_in_order():
    module = run_module()
    events = []

    class Hooks(module.Hooks):
        def before_write(self, op):
            events.append(("before", op))

        def after_claim(self, result):
            events.append(("claim", result["outcome"]))

        def after_checkpoint(self, attempt_no, seq):
            events.append(("cp", attempt_no, seq))

    with Fake(standard_routes()) as fake:
        module.run(make_client(fake), planner(), Hooks(), once=True)
    assert events[:4] == [
        ("before", "claim"),
        ("claim", "applied"),
        ("before", "checkpoint"),
        ("cp", 1, 1),
    ]
    assert events[-1] == ("before", "propose_plan")


# ----------------------------------------------------------- worker subprocess


def isolated_python_env():
    env = {"PYTHONPATH": str(REPO), "PYTHONDONTWRITEBYTECODE": "1"}
    if os.name == "nt":
        env["SystemRoot"] = os.environ["SystemRoot"]  # Required by Winsock.
    return env


def worker_env(port, **extra):
    env = {
        **isolated_python_env(),
        "PYTHONUNBUFFERED": "1",
        "AVEN_WORKER_ID": WORKER,
        "AVEN_WORKER_SECRET": SECRET,
        "AVEN_LISTENER_PORT": str(port),
    }
    env.update(extra)
    return env


def start_worker(port, cwd, *args, env=None):
    return subprocess.Popen(
        [sys.executable, "-m", "deeptutor.workers.synthetic_planner", *args],
        cwd=cwd,
        env=env if env is not None else worker_env(port),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def test_worker_environment_needs_no_storage_path_and_runs_in_empty_cwd(tmp_path):
    cwd = tmp_path / "empty"
    cwd.mkdir()
    routes = standard_routes(handles=())
    with Fake(routes) as fake:
        process = start_worker(fake.port, cwd, "--once")
        out, err = process.communicate(timeout=60)
    assert process.returncode == 0, err
    assert fake.ops() == ["challenge", "hello", "discover"] and fake.errors == []
    assert list(cwd.iterdir()) == []
    # Missing or malformed worker variables fail closed before any network use.
    for missing in ("AVEN_WORKER_ID", "AVEN_WORKER_SECRET", "AVEN_LISTENER_PORT"):
        env = worker_env(1)
        del env[missing]
        failed = start_worker(1, cwd, "--once", env=env)
        failed.communicate(timeout=60)
        assert failed.returncode == 64
    bad = start_worker(1, cwd, "--once", env=worker_env(1, AVEN_WORKER_SECRET="XYZ"))
    bad.communicate(timeout=60)
    assert bad.returncode == 64


@pytest.mark.skipif(not hasattr(signal, "SIGTERM") or os.name == "nt", reason="POSIX signal")
def test_run_loop_releases_on_sigterm(tmp_path):
    cwd = tmp_path / "empty"
    cwd.mkdir()
    reached, proceed = threading.Event(), threading.Event()
    routes = standard_routes()
    base = routes["checkpoint"]

    def slow_checkpoint(fake, body):
        reached.set()
        proceed.wait(30)
        return base(fake, body)

    routes["checkpoint"] = slow_checkpoint
    with Fake(routes) as fake:
        process = start_worker(fake.port, cwd)
        try:
            assert reached.wait(60), "worker never reached its first checkpoint"
            process.send_signal(signal.SIGTERM)
            proceed.set()
            out, err = process.communicate(timeout=60)
        finally:
            proceed.set()
            if process.poll() is None:
                process.kill()
    assert process.returncode == 0, err
    assert fake.ops()[-1] == "release" and fake.ops().count("checkpoint") == 1
    assert fake.requests[-1]["body"]["command"]["fence"] == 1


# ----------------------------------------------------------------------- guard


def run_guarded(code, tmp_path, port=1, home=None):
    cwd = tmp_path / "cwd"
    cwd.mkdir(exist_ok=True)
    env = isolated_python_env()
    if home is not None:
        env["DEEPTUTOR_HOME"] = str(home)
    prelude = (
        "import os, sys\n"
        "from deeptutor.workers.synthetic_planner import guard\n"
        f"guard.install({port}, [sys.base_prefix, sys.prefix, sys.base_exec_prefix, {str(WORKERS_DIR)!r}, os.getcwd()])\n"
    )
    return subprocess.run(
        [sys.executable, "-c", prelude + code],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_guard_terminates_on_sqlite_connect(tmp_path):
    result = run_guarded("import sqlite3\nsqlite3.connect(':memory:')\nprint('survived')", tmp_path)
    assert result.returncode == 70 and "survived" not in result.stdout
    assert result.stderr.strip().count("\n") == 0 and "sqlite3" in result.stderr


def test_guard_terminates_on_open_outside_allowlist(tmp_path):
    home = tmp_path / "home"
    (home / "data").mkdir(parents=True)
    secret = home / "data" / "state.db"
    secret.write_bytes(b"x")
    for target in (secret, Path("/etc/passwd")):
        result = run_guarded(
            f"open({str(target)!r}, 'rb').read()\nprint('survived')", tmp_path, home=home
        )
        assert result.returncode == 70 and "survived" not in result.stdout, target
    inside = tmp_path / "cwd"
    inside.mkdir(exist_ok=True)
    (inside / "w.txt").write_text("hi")
    writing = run_guarded("open('new.txt', 'w').write('x')\nprint('survived')", tmp_path)
    assert writing.returncode == 70 and not (inside / "new.txt").exists()


def test_guard_terminates_on_socket_to_other_address(tmp_path):
    with socket.socket() as listener, socket.socket() as other, contextlib.ExitStack() as cleanup:
        listener.bind(("127.0.0.1", 0))
        other.bind(("127.0.0.1", 0))
        listener.listen(1)
        other.listen(1)
        port, other_port = listener.getsockname()[1], other.getsockname()[1]
        cases = [
            f"import socket\nsocket.create_connection(('127.0.0.1', {other_port}))",
            f"import socket\ns = socket.socket()\ns.connect(('127.0.0.1', {other_port}))",
            "import socket\nsocket.create_connection(('203.0.113.9', 80))",
            "import socket\nsocket.getaddrinfo('example.com', 80)",
        ]
        if hasattr(socket, "AF_UNIX"):
            # Keep the path under the Unix-domain socket length limit.
            short = cleanup.enter_context(tempfile.TemporaryDirectory(prefix="ag", dir="/tmp"))
            cases.append(
                f"import socket\ns = socket.socket(socket.AF_UNIX)\ns.connect('{short}/x.sock')"
            )
        for code in cases:
            result = run_guarded(code + "\nprint('survived')", tmp_path, port=port)
            assert result.returncode == 70 and "survived" not in result.stdout, code


def test_guard_terminates_on_storage_effects_other_than_open(tmp_path):
    """Delete, rename, truncate, chmod/chown, mkdir/rmdir and listing of the
    data directory are denied without opening anything; nothing changes."""
    home = tmp_path / "home"
    data = home / "data"
    (data / "empty").mkdir(parents=True)
    store = data / "canonical.sqlite"
    store.write_bytes(b"ledger")
    before = sorted(str(p.relative_to(home)) for p in home.rglob("*"))
    modes = (data.stat().st_mode, store.stat().st_mode)
    cases = [
        "os.listdir(DATA)",
        "list(os.scandir(DATA))",
        "os.remove(STORE)",
        "os.rename(STORE, STORE + '.x')",
        "os.truncate(STORE, 0)",
        "os.chmod(DATA, 0o777)",
        "os.mkdir(DATA + '/new')",
        "os.rmdir(DATA + '/empty')",
        "import shutil\nshutil.rmtree(DATA)",
    ]
    if hasattr(os, "chown"):
        cases.append("os.chown(STORE, -1, -1)")
    for code in cases:
        prelude = f"DATA, STORE = {str(data)!r}, {str(store)!r}\n"
        result = run_guarded(prelude + code + "\nprint('survived')", tmp_path, home=home)
        assert result.returncode == 70 and "survived" not in result.stdout, (code, result.stderr)
    assert sorted(str(p.relative_to(home)) for p in home.rglob("*")) == before
    assert store.read_bytes() == b"ledger" and (data.stat().st_mode, store.stat().st_mode) == modes
    # Listing inside the allowed roots (imports need it) still works.
    listed = run_guarded("print(sorted(os.listdir('.')))", tmp_path)
    assert listed.returncode == 0 and listed.stdout.strip() == "[]", listed.stderr


@pytest.mark.parametrize(
    "code",
    [
        "import subprocess\nsubprocess.Popen(['true'])",
        "import subprocess\nsubprocess.run(['true'])",
        "import os\nos.system('true')",
        pytest.param(
            "import os\nos.fork()",
            marks=pytest.mark.skipif(not hasattr(os, "fork"), reason="fork is unavailable"),
        ),
        "import os\nos.execv('/bin/true', ['true'])",
        pytest.param(
            "import os\nos.posix_spawn('/bin/true', ['true'], {})",
            marks=pytest.mark.skipif(
                not hasattr(os, "posix_spawn"), reason="posix_spawn is unavailable"
            ),
        ),
    ],
)
def test_guard_terminates_on_subprocess_exec_or_fork(tmp_path, code):
    result = run_guarded(code + "\nprint('survived')", tmp_path)
    assert result.returncode == 70 and "survived" not in result.stdout


def test_guard_allows_stdlib_imports_and_listener_connection(tmp_path):
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    (cwd / "note.txt").write_text("hello")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        code = (
            "import argparse, base64, collections, contextlib, dataclasses, enum, errno, functools, hashlib, "
            "hmac, http.client, io, json, math, pathlib, re, secrets, signal, struct, time, typing, uuid\n"
            "import socket\n"
            "from deeptutor.workers.synthetic_planner import client, planner, run\n"
            "assert open('note.txt').read() == 'hello'\n"
            f"conn = http.client.HTTPConnection('127.0.0.1', {port}, timeout=5)\n"
            "conn.connect()\n"
            "conn.close()\n"
            "print('ok')\n"
        )
        result = run_guarded(code, tmp_path, port=port)
    assert result.returncode == 0 and result.stdout.strip() == "ok", result.stderr
