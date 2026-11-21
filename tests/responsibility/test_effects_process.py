"""N4 native process evidence: real auth, owner, SQLite, receiver and preparers.

Windows uses a suspended-launch, kill-on-close kernel job, including the venv
launcher and its ASGI child. Linux uses an owned process group. These tests do
not qualify hostile-worker OS isolation, hardware power loss or restore.
Fault controls are local fixture files; no product request has a fault selector.
"""

from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

import pytest

from scripts.verify_responsibility_slice import OS_KEYS, PosixGroup, WindowsProcessTree

REPO = Path(__file__).resolve().parents[2]
APP = REPO / "tests/responsibility/evaluation_app.py"
WORKER_FIXTURE = REPO / "tests/responsibility/effects_worker_fixture.py"
PREFIX = "/api/responsibilities/v1/"
pytestmark = pytest.mark.skipif(
    os.name != "nt" and not sys.platform.startswith("linux"),
    reason="Owned process evidence requires Windows kernel jobs or Linux /proc; harness reports NOT RUN",
)


def wait_for(read, predicate=bool, timeout=40, message="state"):
    until = time.monotonic() + timeout
    while True:
        value = read()
        if predicate(value):
            return value
        if time.monotonic() >= until:
            pytest.fail(f"Timed out waiting for {message}: {value!r}")
        time.sleep(0.1)


def free_port(*taken):
    while True:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            value = sock.getsockname()[1]
        if value >= 1024 and value not in taken:
            return value


def environment(**extra):
    # Winsock needs SystemRoot/WINDIR. Provider/native credentials and homes
    # are never inherited by the preparer, even if present in the caller.
    allowed = {key.upper() for key in OS_KEYS}
    env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
    env.update(PYTHONPATH=str(REPO), PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
    env.update(extra)
    return env


class OwnedProcess:
    def __init__(self, root, label, argv, env, log, cwd):
        self.label, self.log, self.cwd = label, log, cwd
        self.marker = root / (".active-tree-" + label)
        self.marker.touch(exist_ok=False)
        self.closed, self.job = False, None
        args = [str(arg) for arg in argv]
        if os.name == "nt":
            self.job = WindowsProcessTree()
            self.process = self.job.launch(args, env, log, cwd)
        else:
            self.process = PosixGroup(args, env, log, cwd)

    def poll(self):
        return self.process.poll()

    def wait(self, timeout=40):
        return self.process.wait(timeout)

    def close(self):
        if self.closed:
            return
        if self.job is not None:
            self.job.close(self.label)
            for identified in self.job.identified:
                identified.close()
            self.process.wait(20)
            self.process.close()
        else:
            self.process.close(self.label)
        self.marker.unlink()
        self.closed = True

    def kill(self):
        if self.job is not None:
            self.job.checked(self.job.kernel.TerminateJobObject(self.job.handle, 85))
        else:
            os.killpg(self.process.pid, signal.SIGKILL)
        code = self.wait(20)
        assert code != 0
        self.close()
        return code

    def events(self, kind):
        lines = self.log.read_text(errors="replace").splitlines()
        values = [
            json.loads(line[len("EFFECTS_FIXTURE ") :])
            for line in lines
            if line.startswith("EFFECTS_FIXTURE ")
        ]
        return [value for value in values if value["event"] == kind]


class EffectsDeployment:
    def __init__(self):
        import httpx

        self.root = Path(tempfile.mkdtemp(prefix="aven-evaluation-")).resolve()
        self.evidence = Path(tempfile.mkdtemp(prefix="aven-effects-process-evidence-")).resolve()
        print("EFFECTS_PROCESS_EVIDENCE", self.evidence, flush=True)
        (self.root / ".evaluation-owner").write_text(self.root.name)
        self.processes, self.owner, self.tokens, self.generation = [], None, {}, 0
        self.http_port = free_port()
        self.listener_port = free_port(self.http_port)
        self.base = f"http://127.0.0.1:{self.http_port}"
        self.env = environment(DEEPTUTOR_HOME=str(self.root))
        self.http = httpx.Client(base_url=self.base, trust_env=False, timeout=15)
        try:
            settings = self.root / "data/user/settings"
            settings.mkdir(parents=True)
            (settings / "system.json").write_text(
                json.dumps(
                    dict(
                        responsibility_lifecycle=dict(mode="evaluation", profile="evaluation-v1"),
                        version_check_enabled=False,
                        backend_port=self.http_port,
                        backend_workers=1,
                    )
                )
            )
            (settings / "auth.json").write_text(json.dumps(dict(enabled=True, cookie_secure=False)))
            boot = OwnedProcess(
                self.root,
                "bootstrap",
                [
                    sys.executable,
                    APP,
                    "bootstrap",
                    "--effects",
                    "--listener-port",
                    self.listener_port,
                ],
                self.env,
                self.evidence / "bootstrap.log",
                REPO,
            )
            self.processes.append(boot)
            assert boot.wait(120) == 0, boot.log.read_text(errors="replace")
            boot.close()
            self.fixture = json.loads((self.root / "browser-fixture.json").read_text())
            self.registration = json.loads((self.root / "handoff-fixture.json").read_text())
            self.start()
        except BaseException:
            self.close()
            raise

    def start(self):
        for name in ("server.pid", "shutdown-complete", "stop-server"):
            assert not (self.root / name).exists(), name
        self.generation += 1
        self.owner = OwnedProcess(
            self.root,
            "owner-" + str(self.generation),
            [sys.executable, APP, "serve", "--effects", "--port", self.http_port],
            self.env,
            self.evidence / f"owner-{self.generation}.log",
            REPO,
        )
        self.processes.append(self.owner)

        def probe():
            assert self.owner.poll() is None, self.owner.log.read_text(errors="replace")
            try:
                reply = self.http.get("/api/evaluation-instance", timeout=2)
                return reply.json() if reply.status_code == 200 else None
            except (OSError, ValueError):
                return None
            except Exception as error:
                if error.__class__.__module__.startswith("httpx"):
                    return None
                raise

        current = wait_for(probe, timeout=120, message="native backend startup")
        assert current["instance"] == self.fixture["instance"]
        assert current["pid"] == int((self.root / "server.pid").read_text())
        if self.owner.job is not None:
            self.owner.job.identify(current["pid"])
        self.pid = current["pid"]
        assert "Effects store (level 4) bound" in self.owner.log.read_text(errors="replace")

    def stop(self):
        (self.root / "stop-server").touch(exist_ok=False)
        assert self.owner.wait() == 0, self.owner.log.read_text(errors="replace")
        assert (self.root / "shutdown-complete").read_text() == str(self.pid)
        summary = json.loads((self.root / "handoff-fixture-summary.json").read_text())
        assert summary["outbound_attempts"] == summary["process_actions"] == 0, summary
        assert summary["listener"] == ["127.0.0.1", self.listener_port]
        assert summary["lifecycle"] == ["listener_started", "listener_closed", "owner_closed"]
        self.owner.close()
        self.owner = None
        for name in ("server.pid", "shutdown-complete", "stop-server"):
            (self.root / name).unlink()

    def crashed(self, code):
        assert self.owner.wait() == code, self.owner.log.read_text(errors="replace")
        cut = json.loads((self.root / "effects-cut-reached.json").read_text())
        assert cut["outbound_attempts"] == cut["process_actions"] == 0
        self.owner.close()  # Kernel job verifies every launcher/ASGI descendant exited.
        self.owner = None
        assert not (self.root / "shutdown-complete").exists()
        (self.root / "server.pid").unlink()
        (self.root / "effects-crash-cut").unlink()

    def kill(self):
        code = self.owner.kill()
        (self.evidence / f"killed-owner-{self.generation}.json").write_text(
            json.dumps(dict(pid=self.pid, exit_code=code, zero_owned_descendants=True))
        )
        self.owner = None
        assert not (self.root / "shutdown-complete").exists()
        (self.root / "server.pid").unlink()

    def token(self, who):
        if who not in self.tokens:
            user = self.fixture[who]
            reply = self.http.post(
                "/api/auth/login", json={key: user[key] for key in ("username", "password")}
            )
            assert reply.status_code == 200, reply.text
            self.tokens[who] = next(iter(reply.cookies.jar)).value
        return self.tokens[who]

    def api(self, method, route, who="alice", **kwargs):
        headers = {"Authorization": "Bearer " + self.token(who), **kwargs.pop("headers", {})}
        return self.http.request(method, PREFIX + route, headers=headers, **kwargs)

    def parent(self, rid):
        reply = self.api("GET", "responsibilities/" + rid)
        assert reply.status_code == 200, reply.text
        return reply.json()["record"]

    def admit(self):
        reply = self.api(
            "POST",
            "commands",
            json=command(
                "admit",
                request_id=str(uuid4()),
                accept_tracking=True,
                scope=dict(
                    title="Native exact-action evidence",
                    outcome="Inspect a deterministic test action",
                    completion_criteria=["Read original facts"],
                    execution_policy="tracking_only",
                ),
            ),
        )
        assert reply.status_code == 200, reply.text
        record = reply.json()["record"]
        assert record["state"] == "waiting"
        return record

    def effect(self, record, envelope):
        return self.api(
            "POST",
            "responsibilities/" + record["responsibility_id"] + "/effect-commands",
            json=envelope,
        )

    def request(self, record, operation="message.send", **changes):
        draft = (
            dict(
                operation=operation,
                target="test-recipient",
                audience="test-audience",
                subject="  Exact subject  ",
                body="Complete inert <img src=https://invalid.example> text\n  unchanged 世界",
            )
            if operation == "message.send"
            else dict(
                operation=operation,
                target="test-document",
                expected_version=1,
                content="Complete replacement\n  unchanged 世界",
            )
        )
        draft.update(changes)
        expiry = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
        envelope = command(
            "request_intent",
            request_id=str(uuid4()),
            permission_name="One native test action",
            accept_preparation=True,
            forward_expires_at=expiry,
            recovery_expires_at=expiry,
            draft=draft,
            **cut(record),
        )
        reply = self.effect(record, envelope)
        assert reply.status_code == 200, reply.text
        assert reply.json()["outcome"] == "applied", reply.text
        return reply.json()["intent_id"], draft

    def detail(self, record, intent):
        reply = self.api("GET", f"responsibilities/{record['responsibility_id']}/effects/{intent}")
        assert reply.status_code == 200, reply.text
        value = reply.json()
        observed = {
            **value,
            "approval": (
                {**value["approval"], "review_context": None} if value["approval"] else None
            ),
        }
        (self.evidence / ("canonical-effect-" + intent + ".json")).write_text(json.dumps(observed))
        return value

    def worker(self, *args, worker="w_alpha", real=False):
        number = len(self.processes)
        cwd = self.root / ("worker-empty-" + str(number))
        cwd.mkdir()
        env = environment(
            AVEN_WORKER_ID=worker,
            AVEN_WORKER_SECRET=self.registration["workers"][worker],
            AVEN_LISTENER_PORT=str(self.listener_port),
        )
        for key in list(env):
            if key.upper() in {"USERPROFILE", "APPDATA", "LOCALAPPDATA", "TMPDIR"}:
                del env[key]
        assert "DEEPTUTOR_HOME" not in env
        assert not any(key.upper().startswith(("AZURE", "OPENAI", "ANTHROPIC")) for key in env)
        argv = (
            [sys.executable, "-m", "deeptutor.workers.synthetic_effect_preparer", "--once"]
            if real
            else [sys.executable, WORKER_FIXTURE, *args]
        )
        process = OwnedProcess(
            self.root,
            "preparer-" + str(number),
            argv,
            env,
            self.evidence / f"preparer-{number}.log",
            cwd,
        )
        self.processes.append(process)
        return process

    def prepare(self, record=None, operation="message.send", **changes):
        record = record or self.admit()
        intent, draft = self.request(record, operation, **changes)
        worker = self.worker(real=True)
        assert worker.wait() == 0, worker.log.read_text(errors="replace")
        worker.close()
        assert list(worker.cwd.iterdir()) == []
        detail = self.detail(record, intent)
        assert detail["action"] is not None and detail["attempt"] is None
        assert detail["approval"]["status"] == "pending"
        for key, value in draft.items():
            assert detail["action"]["payload"][key] == value
        return record, intent, detail

    def control(self, record, operation):
        values = dict(responsibility_id=record["responsibility_id"], **cut(record))
        if operation == "revise":
            values["scope"] = dict(
                title="Revised native scope",
                outcome="Changed outcome",
                completion_criteria=["Read again"],
                execution_policy="tracking_only",
            )
        reply = self.api("POST", "commands", json=command(operation, **values))
        assert reply.status_code == 200, reply.text
        return reply.json()["record"]

    def accounting(self, record):
        reply = self.api("GET", f"responsibilities/{record['responsibility_id']}/accounting")
        assert reply.status_code == 200, reply.text
        result = reply.json()
        assert result["coverage"] == "planning_preparation_effect_recovery"
        for unit in result["units"]:
            assert all(
                isinstance(unit[name], str)
                for name in (
                    "allowance",
                    "consumed",
                    "reserved",
                    "uncertain",
                    "recovery_remaining",
                    "remaining",
                    "over_limit",
                )
            )
            total = sum(int(unit[name]) for name in ("consumed", "reserved", "uncertain"))
            assert int(unit["remaining"]) == max(0, int(unit["allowance"]) - total)
        (self.evidence / "canonical-accounting.json").write_text(json.dumps(result))
        return result

    def state(self):
        for number in range(10):
            try:
                return json.loads((self.root / "effects-receiver-state.json").read_text())
            except json.JSONDecodeError:
                if number == 9:
                    raise
                time.sleep(0.005)  # A read may overlap a private observation rewrite.

    def close(self):
        try:
            if self.owner is not None and self.owner.poll() is None:
                self.stop()
        finally:
            failures = []
            for process in reversed(self.processes):
                try:
                    process.close()
                except BaseException as error:
                    failures.append(str(error))
            self.http.close()
            for name in (
                "effects-cut-reached.json",
                "effects-receiver-state.json",
                "handoff-fixture-summary.json",
                "effects-worker-observations.jsonl",
            ):
                if (self.root / name).exists():
                    shutil.copyfile(self.root / name, self.evidence / name)
            journal = self.root / "data/system/aven-effects/receiver.jsonl"
            if journal.exists():
                shutil.copyfile(journal, self.evidence / "receiver.jsonl")
            for suffix in ("", "-wal", "-shm"):
                ledger = self.root / ("data/system/aven/responsibilities.sqlite3" + suffix)
                if ledger.is_file():
                    shutil.copyfile(ledger, self.evidence / ledger.name)
            if failures or any(self.root.glob(".active-tree-*")):
                raise RuntimeError(f"Cleanup unconfirmed; retained {self.root}: {failures}")
            resolved = self.root.resolve(strict=True)
            assert resolved.parent == Path(tempfile.gettempdir()).resolve()
            assert resolved.name.startswith("aven-evaluation-")
            assert (resolved / ".evaluation-owner").read_text() == resolved.name
            shutil.rmtree(resolved)
            print("EFFECTS_PROCESS_CLEANUP zero owned descendants; removed", resolved, flush=True)


def command(operation, **values):
    return dict(
        protocol_version="1.0", command_id=str(uuid4()), command=dict(operation=operation, **values)
    )


def cut(record):
    return {
        "expected_" + name: record[name]
        for name in ("record_version", "scope_version", "control_version")
    }


def approval(record, detail):
    return command(
        "approve",
        intent_id=detail["intent"]["intent_id"],
        action_id=detail["action"]["action_id"],
        digest=detail["action"]["digest"],
        approval_id=detail["approval"]["approval_id"],
        review_revision=detail["approval"]["review_revision"],
        review_context=detail["approval"]["review_context"],
        **cut(record),
    )


def units(view, source="effect"):
    return {
        unit["unit"]: unit
        for item in view["attribution"]
        if item["source"] == source
        for unit in item["units"]
    }


@pytest.fixture
def deployment(require_qualified_storage, request):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, runtime.reason)
    instance = EffectsDeployment()
    (instance.evidence / "case.json").write_text(
        json.dumps(dict(test=request.node.nodeid, oracles=request.node.function.__doc__))
    )
    try:
        yield instance
    finally:
        instance.close()


@pytest.mark.parametrize("operation", ["claim", "propose"])
def test_lost_preparer_reply_replays_original_receipt_without_second_adoption(
    deployment, operation
):
    """N4-PREP01/02: two real transport deliveries, one immutable action/receipt."""
    d = deployment
    record = d.admit()
    intent, draft = d.request(record)
    (d.root / "cut-worker-reply").write_text(operation)
    claim_id, proposal_id = str(uuid4()), str(uuid4())
    worker = d.worker("--intent", intent, "--claim-id", claim_id, "--proposal-id", proposal_id)
    assert worker.wait() == 0, worker.log.read_text(errors="replace")
    worker.close()
    evidence = json.loads((d.root / "worker-reply-cut").read_text())
    assert evidence["operation"] == operation
    assert evidence["command_id"] == (claim_id if operation == "claim" else proposal_id)
    assert worker.events(operation)[0]["duplicate"] is True
    proposed, original = worker.events("propose")[0], worker.events("original")[0]
    assert original["command_id"] == proposed["command_id"] == proposal_id
    assert original["action_id"] == proposed["action_id"]
    if operation == "propose":
        # A person can keep reading after the real preparer has exited and
        # its former 30 s lease has elapsed. This is wall-clock evidence.
        time.sleep(31)
    detail = d.detail(record, intent)
    assert detail["action"]["action_id"] == original["action_id"]
    assert detail["action"]["payload"]["body"] == draft["body"]
    assert detail["attempt"] is None
    assert detail["approval"]["status"] == "pending"
    assert sum(item["event"] == "action_adopted" for item in detail["audit"]) == 1
    assert d.state()["operations"] == []  # Explicit receiver state, not journal absence.


def test_real_lease_expiry_replacement_fences_the_original_process(deployment):
    """N4-PREP01/02: actual 30 s lease, separate current holder, stale proposal refused."""
    d = deployment
    record = d.admit()
    intent, _ = d.request(record)
    stale = d.worker("--intent", intent, "--hold-after-claim")
    first = wait_for(lambda: stale.events("held"), message="preparer claim barrier")[0]
    # No owner clock substitution. A read causes only the normal expiry/sweep.
    time.sleep(31)
    d.parent(record["responsibility_id"])
    current = d.worker("--intent", intent, worker="w_beta")
    assert current.wait() == 0, current.log.read_text(errors="replace")
    current.close()
    claim = current.events("claim")[0]
    assert claim["fence"] > first["fence"] and claim["outcome"] == "applied"
    (stale.cwd / "continue").touch()
    assert stale.wait() == 0, stale.log.read_text(errors="replace")
    stale.close()
    assert stale.events("propose")[0]["outcome"] == "rejected"
    detail = d.detail(record, intent)
    assert detail["action"]["action_id"] == current.events("propose")[0]["action_id"]
    assert detail["approval"]["status"] == "pending" and detail["attempt"] is None
    assert d.state()["operations"] == []


def test_native_exact_review_second_user_denial_and_one_consumption(deployment):
    """N4-APR01/02, SEC01: real current_approval, scope/session and one effect."""
    d = deployment
    record, intent, detail = d.prepare()
    route = f"responsibilities/{record['responsibility_id']}/effects/{intent}"
    denied = d.api("GET", route, "bob")
    assert denied.status_code == 404 and intent not in denied.text
    valid = approval(record, detail)
    for field, value in (("digest", "f" * 64), ("review_context", "forged")):
        invalid = {
            **valid,
            "command_id": str(uuid4()),
            "command": {**valid["command"], field: value},
        }
        assert d.effect(record, invalid).status_code == 409
    assert d.state()["operations"] == []
    reply = d.effect(record, valid)
    assert reply.status_code == 200, reply.text
    final = wait_for(
        lambda: d.detail(record, intent),
        lambda item: item["attempt"] and item["attempt"]["outcome"] == "succeeded",
    )
    second = d.effect(record, {**valid, "command_id": str(uuid4())})
    assert second.status_code == 409
    replay = d.effect(record, valid)
    assert replay.status_code == 200 and replay.headers["x-responsibility-duplicate"] == "true"
    receipt = d.api(
        "GET",
        f"responsibilities/{record['responsibility_id']}/effect-commands/{valid['command_id']}",
    )
    assert receipt.json() == reply.json()
    assert final["attempt"]["observed_invocations"] == final["attempt"]["committed_effects"] == 1
    assert [(x["invocations"], x["committed_effects"]) for x in d.state()["operations"]] == [(1, 1)]
    assert d.parent(record["responsibility_id"])["state"] == "waiting"


@pytest.mark.parametrize("operation", ["pause", "cancel", "revise", "revoke_permission"])
def test_control_wins_before_handoff_no_receiver_invocation(deployment, operation):
    """N4-SEND02/APR03: accepted invalidation ordered first, independent zero-call state."""
    d = deployment
    record, intent, detail = d.prepare()
    (d.root / "effects-hold-dispatch").touch()
    wait_for(
        lambda: (d.root / "effects-dispatch-held").exists(), message="private scheduling barrier"
    )
    assert d.effect(record, approval(record, detail)).status_code == 200
    assert d.detail(record, intent)["approval"]["status"] == "approved"
    if operation == "revoke_permission":
        reply = d.effect(
            record,
            command(
                operation,
                intent_id=intent,
                permission_id=detail["permission"]["permission_id"],
                **cut(record),
            ),
        )
        assert reply.status_code == 200
    else:
        d.control(record, operation)
    (d.root / "effects-hold-dispatch").unlink()
    assert d.effect(record, approval(record, detail)).status_code == 409
    time.sleep(0.7)  # Pass at least one real dispatch tick.
    assert d.detail(record, intent)["attempt"] is None
    assert d.state()["operations"] == []


def test_handoff_wins_cancel_responsive_during_delayed_completion(deployment):
    """N4-SEND01/02: no owner/G wait; truthful late fact after accepted cancellation."""
    d = deployment
    record, intent, detail = d.prepare()
    (d.root / "effects-hold-completion").touch()
    assert d.effect(record, approval(record, detail)).status_code == 200
    wait_for(
        lambda: d.state()["operations"],
        lambda rows: rows and rows[0]["accepted"],
        message="actual receiver acceptance",
    )
    unknown = d.detail(record, intent)
    assert unknown["attempt"]["outcome"] == "unknown"
    started = time.monotonic()
    cancelled = d.control(record, "cancel")
    elapsed = time.monotonic() - started
    assert elapsed < 2.5, elapsed
    assert cancelled["state"] == "cancelled"
    assert d.detail(record, intent)["attempt"]["outcome"] == "unknown"
    (d.root / "effects-hold-completion").unlink()
    final = wait_for(
        lambda: d.detail(record, intent), lambda item: item["attempt"]["outcome"] == "succeeded"
    )
    assert final["parent"]["state"] == "cancelled"
    assert final["attempt"]["observed_invocations"] == final["attempt"]["committed_effects"] == 1


@pytest.mark.parametrize(
    "crash,code,observed,effects",
    [
        ("after_admission", 82, 0, 0),
        ("after_invocation", 84, 1, 0),
        ("after_acceptance", 83, 1, 1),
    ],
)
def test_owner_crash_original_lookup_never_resends(deployment, crash, code, observed, effects):
    """N4-CRASH01/REC01/FAKE01: distinguish admission, invocation, atomic effect and evidence."""
    d = deployment
    record, intent, detail = d.prepare()
    (d.root / "effects-crash-cut").write_text(crash)
    approved = approval(record, detail)
    assert d.effect(record, approved).status_code == 200
    wait_for(lambda: (d.root / "effects-cut-reached.json").exists(), message=crash)
    d.crashed(code)
    d.start()
    original = d.detail(record, intent)
    assert original["approval"]["status"] == "consumed"
    assert (
        original["attempt"]["outcome"]
        == original["attempt"]["usage_state"]
        == original["attempt"]["stop_state"]
        == "unknown"
    )
    assert (
        original["attempt"]["possible_invocations"] == 1
    )  # Zero journal calls does not prove safe resend.
    actual = d.state()["operations"]
    assert sum(x["invocations"] for x in actual) == observed
    assert sum(x["committed_effects"] for x in actual) == effects
    held = units(d.accounting(record))
    assert int(held["fixture_units"]["uncertain"]) == 16
    assert int(held["execution_slots"]["reserved"]) == 1
    assert d.effect(record, {**approved, "command_id": str(uuid4())}).status_code == 409
    lookup = command(
        "lookup", intent_id=intent, action_id=detail["action"]["action_id"], **cut(record)
    )
    assert d.effect(record, lookup).status_code == 200
    final = wait_for(
        lambda: d.detail(record, intent),
        lambda item: item["lookups"] and item["lookups"][0]["state"] != "pending",
    )
    assert final["attempt"]["attempt_id"] == original["attempt"]["attempt_id"]
    assert final["attempt"]["outcome"] == ("succeeded" if effects else "unknown")
    if not effects:
        assert final["attempt"]["usage_state"] == final["attempt"]["stop_state"] == "unknown"
        assert int(units(d.accounting(record))["fixture_units"]["uncertain"]) == 16
    assert d.state() == {"operations": actual}
    assert d.effect(record, lookup).headers["x-responsibility-duplicate"] == "true"
    assert d.parent(record["responsibility_id"])["state"] == "waiting"


@pytest.mark.parametrize(
    "scenario,expected",
    [
        ("reject", "failed"),
        ("timeout_before_accept", "unknown"),
        ("timeout_after_accept", "succeeded"),
        ("lost_result", "succeeded"),
    ],
)
def test_fake_outcomes_and_original_reconciliation_conserve_exposure(
    deployment, scenario, expected
):
    """N4-FAKE02/REC01: failed, pre/post acceptance timeout, lost result, original-only lookup."""
    d = deployment
    record, intent, detail = d.prepare(
        operation="document.update", expected_version=99 if scenario == "reject" else 1
    )
    (d.root / "effects-scenario").write_text(scenario)
    assert d.effect(record, approval(record, detail)).status_code == 200
    wait_for(lambda: d.state()["operations"], message="receiver invocation")
    initial = d.detail(record, intent)
    if scenario == "reject":
        initial = wait_for(
            lambda: d.detail(record, intent), lambda item: item["attempt"]["outcome"] == "failed"
        )
    else:
        assert initial["attempt"]["outcome"] == "unknown"
    assert (
        d.effect(
            record,
            command(
                "lookup", intent_id=intent, action_id=detail["action"]["action_id"], **cut(record)
            ),
        ).status_code
        == 200
    )
    final = wait_for(
        lambda: d.detail(record, intent),
        lambda item: item["lookups"] and item["lookups"][0]["state"] != "pending",
    )
    assert final["attempt"]["outcome"] == expected
    actual = d.state()["operations"]
    assert sum(x["invocations"] for x in actual) == 1
    assert sum(x["committed_effects"] for x in actual) == int(expected == "succeeded")
    assert actual[0]["accepted"] == (scenario != "timeout_before_accept")
    amounts = units(d.accounting(record))
    assert int(amounts["fixture_units"]["uncertain"]) == (16 if expected == "unknown" else 0)
    assert int(amounts["execution_slots"]["reserved"]) == int(expected == "unknown")


def test_lookup_crash_and_unavailable_receiver_preserve_original_obligation(deployment):
    """N4-REC01/CRASH01: no-result and crashed lookup retain original unknown; no journal recreation."""
    d = deployment
    record, intent, detail = d.prepare()
    (d.root / "effects-scenario").write_text("lost_result")
    assert d.effect(record, approval(record, detail)).status_code == 200
    wait_for(lambda: d.state()["operations"], lambda rows: rows and rows[0]["accepted"])
    (d.root / "effects-hold-lookup").touch()
    lookup = command(
        "lookup", intent_id=intent, action_id=detail["action"]["action_id"], **cut(record)
    )
    assert d.effect(record, lookup).status_code == 200
    pending = d.detail(record, intent)
    assert pending["lookups"][0]["state"] == "pending"
    d.kill()  # Kill the complete native tree while the detached lookup is held.
    (d.root / "effects-hold-lookup").unlink()
    d.start()
    restarted = d.detail(record, intent)
    assert restarted["attempt"]["outcome"] == "unknown"
    assert restarted["lookups"][0]["state"] == "unknown"
    assert d.effect(record, lookup).headers["x-responsibility-duplicate"] == "true"
    (d.root / "effects-lookup-no-result").touch()
    assert d.effect(record, {**lookup, "command_id": str(uuid4())}).status_code == 200
    final = wait_for(
        lambda: d.detail(record, intent),
        lambda item: len(item["lookups"]) == 2 and item["lookups"][1]["state"] == "unknown",
    )
    assert (
        final["attempt"]["outcome"] == "unknown" and final["attempt"]["possible_invocations"] == 1
    )
    assert int(units(d.accounting(record))["fixture_units"]["uncertain"]) == 16
    d.stop()
    journal = d.root / "data/system/aven-effects/receiver.jsonl"
    journal.rename(d.evidence / "retained-receiver.jsonl")
    d.start()
    summary = d.api("GET", f"responsibilities/{record['responsibility_id']}/effects")
    assert summary.status_code == 200 and summary.json()["provider_available"] is False
    refused = d.effect(record, {**lookup, "command_id": str(uuid4())})
    assert refused.status_code == 409 and refused.json()["reason"] == "receiver_unavailable"
    assert not journal.exists()
    assert d.detail(record, intent)["attempt"]["attempt_id"] == pending["attempt"]["attempt_id"]
    assert int(units(d.accounting(record))["fixture_units"]["uncertain"]) == 16
