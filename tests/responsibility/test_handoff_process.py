"""Real-process handoff recovery (Slice 2 T7, design §4.6, §4.7 and §5).

Every case runs a real owner process (`evaluation_app.py serve --handoff`: the
real FastAPI routes, native auth, the qualified SQLite ledger and the real
private listener) and real worker processes (`python -m
deeptutor.workers.synthetic_planner`, or `handoff_worker_fixture.py`, which
installs the same guard and runs the same loop with hold hooks). Faults are
injected only from outside: SIGKILL of a whole process group at an observed
state, a reply torn down at the listener, an owner held after commit and killed.
The owner's clock is never faked: lease (30 s) and sweep (5 s) are the required
limits, so the two expiry cases share one module-scoped wait.

Linux only (process groups, /proc); the harness reports other hosts NOT RUN.
"""

import json
import os
from pathlib import Path
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

REPO = Path(__file__).resolve().parents[2]
APP = REPO / "tests/responsibility/evaluation_app.py"
FIXTURE = REPO / "tests/responsibility/handoff_worker_fixture.py"
PREFIX = "/api/responsibilities/v1/"
OS_KEYS = "PATH SystemRoot WINDIR COMSPEC PATHEXT TEMP TMP TMPDIR USERPROFILE APPDATA LOCALAPPDATA LANG LC_ALL".split()
LEASE_S, SWEEP_S, QUEUE_WAIT_S = 30.0, 5.0, 2.0
REFUSED_STALE = {"stale_fence", "attempt_closed"}

pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux"),
    reason="real-process kill evidence is Linux-only; the harness reports NOT RUN",
)


def qualified(config):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    if runtime.version_admissible:
        return
    if config.getoption("--require-qualified-storage"):
        pytest.fail(str(runtime.reason))
    pytest.skip(str(runtime.reason))


def free_port(*taken):
    while True:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            number = probe.getsockname()[1]
        if number not in taken and number >= 1024:
            return number


def sanitized(**extra):
    env = {key: os.environ[key] for key in OS_KEYS if key in os.environ}
    env.update(PYTHONPATH=str(REPO), PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
    env.update(extra)
    return env


def wait_until(predicate, timeout, interval=0.1, message="condition"):
    deadline = time.monotonic() + timeout
    while True:
        value = predicate()
        if value:
            return value
        if time.monotonic() >= deadline:
            raise AssertionError(f"Timed out waiting for {message}")
        time.sleep(interval)


class Group:
    """One process started in its own session; SIGKILL reaches its whole group.

    The session leader is never reaped before its group is empty, so the
    group id cannot be reused while a member (for example an orphan) lives.
    """

    def __init__(self, label, argv, env, cwd, *, log=None, stdin=False, user=None):
        self.label = label
        self.lines, self.errors = [], []
        self.cond = threading.Condition()
        identity = {} if user is None else dict(user=user, group=user, extra_groups=[])
        sink = log.open("wb") if log else subprocess.PIPE
        try:
            self.process = subprocess.Popen(
                [str(arg) for arg in argv],
                cwd=cwd,
                env=env,
                stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                stdout=sink,
                stderr=subprocess.STDOUT if log else subprocess.PIPE,
                start_new_session=True,
                **identity,
            )
        finally:
            if log:
                sink.close()
        self.pid = self.process.pid
        self.readers = []
        if not log:
            for stream, lines in (
                (self.process.stdout, self.lines),
                (self.process.stderr, self.errors),
            ):
                reader = threading.Thread(target=self._read, args=(stream, lines), daemon=True)
                reader.start()
                self.readers.append(reader)

    def _read(self, stream, lines):
        for raw in stream:
            with self.cond:
                lines.append(raw.decode("utf-8", "replace").rstrip("\n"))
                self.cond.notify_all()
        with self.cond:
            self.cond.notify_all()

    def events(self, name=None):
        with self.cond:
            lines = list(self.lines)
        found = [
            json.loads(line[len("FIXTURE ") :]) for line in lines if line.startswith("FIXTURE ")
        ]
        return [event for event in found if name is None or event["event"] == name]

    def tail(self):
        with self.cond:
            return "\n".join((self.lines + self.errors)[-30:])

    def exited(self):
        info = os.waitid(os.P_PID, self.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        return info is not None

    def wait_event(self, name, timeout=90, count=1, where=None):
        deadline = time.monotonic() + timeout
        with self.cond:
            while True:
                matched = [e for e in self.events(name) if where is None or where(e)]
                if len(matched) >= count:
                    return matched[count - 1]
                if not any(reader.is_alive() for reader in self.readers) and not self.members():
                    raise AssertionError(f"{self.label} ended before {name}:\n{self.tail()}")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise AssertionError(f"{self.label}: no {name} in time:\n{self.tail()}")
                self.cond.wait(min(remaining, 0.2))

    def send(self, text="go"):
        self.process.stdin.write((text + "\n").encode())
        self.process.stdin.flush()

    def members(self):
        found = []
        for proc in Path("/proc").glob("[0-9]*"):
            try:
                fields = (proc / "stat").read_bytes().rsplit(b")", 1)[1].split()
            except (FileNotFoundError, ProcessLookupError, IndexError):
                continue
            if int(fields[2]) == self.pid and fields[0] not in (b"Z", b"X"):
                found.append(int(proc.name))
        return found

    def wait(self, timeout=90):
        """Exit status of the session leader, once its whole group has ended."""
        wait_until(
            lambda: not self.members(), timeout, message=f"{self.label} to exit:\n{self.tail()}"
        )
        code = self.process.wait(timeout=20)
        for reader in self.readers:
            reader.join(timeout=10)
        return code

    def kill(self):
        """SIGKILL every member of the group, then reap the leader."""
        if self.members():
            try:
                os.killpg(self.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        return self.wait(20)

    def close(self):
        try:
            self.kill()
        finally:
            if self.process.stdin:
                try:
                    self.process.stdin.close()
                except OSError:
                    pass


class Deployment:
    """A harness-owned home, one store, an owner generation at a time, and workers."""

    def __init__(self, python=sys.executable, bootstrap_args=("--handoff",)):
        """`bootstrap_args`: the evaluation_app bootstrap options before `--listener-port N`
        (Slice 3 passes `("--handoff", "--accounting")`); the default is the Slice 2 store."""
        import httpx

        self.python = python
        self.root = Path(tempfile.mkdtemp(prefix="aven-evaluation-")).resolve()
        (self.root / ".evaluation-owner").write_text(self.root.name)
        self.groups, self.owner, self.generation = [], None, 0
        try:
            self.http_port = free_port()
            self.listener_port = free_port(self.http_port)
            self.base = f"http://127.0.0.1:{self.http_port}"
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
            (settings / "auth.json").write_text(
                json.dumps({"enabled": True, "cookie_secure": False})
            )
            subprocess.run(
                [
                    python,
                    APP,
                    "bootstrap",
                    *bootstrap_args,
                    "--listener-port",
                    str(self.listener_port),
                ],
                cwd=REPO,
                env=self.env,
                check=True,
                capture_output=True,
                timeout=120,
            )
            self.fixture = json.loads((self.root / "browser-fixture.json").read_text())
            self.handoff = json.loads((self.root / "handoff-fixture.json").read_text())
            self.http = httpx.Client(base_url=self.base, trust_env=False, timeout=20)
            self.tokens = {}
        except BaseException:
            self.close()
            raise

    @property
    def env(self):
        return sanitized(DEEPTUTOR_HOME=str(self.root), NEXT_TELEMETRY_DISABLED="1")

    @property
    def ledger_path(self):
        return self.root / "data/system/aven/responsibilities.sqlite3"

    @property
    def registration_path(self):
        return self.root / "data/system/aven-handoff/registration.json"

    # -- owner generations ---------------------------------------------------

    def start_owner(self, ready=True):
        for name in ("server.pid", "shutdown-complete", "stop-server"):
            assert not (self.root / name).exists(), name
        self.generation += 1
        self.log = self.root / f"owner-{self.generation}.log"
        owner = Group(
            "owner",
            [self.python, APP, "serve", "--port", self.http_port, "--handoff"],
            self.env,
            REPO,
            log=self.log,
        )
        self.groups.append(owner)
        self.owner = owner
        if ready:
            self.wait_instance()
            wait_until(
                lambda: "Handoff listener bound" in self.log.read_text(errors="replace"),
                30,
                message="listener",
            )
        return owner

    def wait_instance(self):
        def probe():
            if not self.owner.members():
                raise AssertionError(
                    "owner exited during startup:\n" + self.log.read_text(errors="replace")
                )
            try:
                response = self.http.get("/api/evaluation-instance", timeout=4)
            except Exception:
                return None
            return response.json() if response.status_code == 200 else None

        actual = wait_until(probe, 120, 0.2, "owner instance")
        assert actual == {
            "instance": self.fixture["instance"],
            "pid": int((self.root / "server.pid").read_text()),
        }
        return actual["pid"]

    def stop_owner(self):
        """Graceful generation end: lifespan shutdown confirmed, nothing forced."""
        pid = int((self.root / "server.pid").read_text())
        (self.root / "stop-server").touch(exist_ok=False)
        assert self.owner.wait(60) == 0, self.log.read_text(errors="replace")
        assert (self.root / "shutdown-complete").read_text() == str(pid)
        for name in ("server.pid", "shutdown-complete", "stop-server"):
            (self.root / name).unlink()
        self.owner = None

    def kill_owner(self):
        assert self.owner.members(), "owner already gone"
        assert self.owner.kill() == -signal.SIGKILL
        for name in ("server.pid", "stop-server"):
            (self.root / name).unlink(missing_ok=True)
        assert not (self.root / "shutdown-complete").exists()
        self.owner = None

    def summary(self):
        return json.loads((self.root / "handoff-fixture-summary.json").read_text())

    # -- public API ----------------------------------------------------------

    def token(self, who="alice"):
        if who not in self.tokens:
            user = self.fixture[who]
            response = self.http.post(
                "/api/auth/login", json={k: user[k] for k in ("username", "password")}
            )
            assert response.status_code == 200, response.text
            self.tokens[who] = next(iter(response.cookies.jar)).value
        return self.tokens[who]

    def api(self, method, route, who="alice", **kwargs):
        headers = {"Authorization": "Bearer " + self.token(who), **kwargs.pop("headers", {})}
        return self.http.request(method, PREFIX + route, headers=headers, **kwargs)

    def post_command(self, command, who="alice"):
        return self.api(
            "POST",
            "commands",
            who,
            json=dict(protocol_version="1.0", command_id=str(uuid4()), command=command),
        )

    def admit(self, title, who="alice"):
        response = self.post_command(
            dict(
                operation="admit",
                request_id=str(uuid4()),
                accept_tracking=True,
                scope=dict(
                    title=title,
                    outcome="Exercise the planner handoff",
                    completion_criteria=["One", "Two"],
                    execution_policy="tracking_only",
                ),
            ),
            who,
        )
        assert response.status_code == 200, response.text
        return response.json()["record"]

    def control(self, record, operation, **extra):
        command = dict(
            operation=operation,
            responsibility_id=record["responsibility_id"],
            expected_record_version=record["record_version"],
            expected_scope_version=record["scope_version"],
            expected_control_version=record["control_version"],
        )
        if operation == "revise":
            command["scope"] = dict(
                title="Revised scope",
                outcome="Other outcome",
                completion_criteria=["Three"],
                execution_policy="tracking_only",
            )
        command.update(extra)
        response = self.post_command(command)
        assert response.status_code == 200, response.text
        return response.json()["record"]

    def detail(self, rid):
        response = self.api("GET", "responsibilities/" + rid)
        assert response.status_code == 200, response.text
        return response.json()["record"]

    def view(self, rid, who="alice"):
        response = self.api("GET", f"responsibilities/{rid}/planning-handoff", who)
        assert response.status_code == 200, response.text
        return response.json()

    def assignment(self, rid, scope_version=None):
        assignments = self.view(rid)["assignments"]
        if scope_version is None:
            return assignments[0]
        return next(a for a in assignments if a["scope_version"] == scope_version)

    # -- workers ---------------------------------------------------------------

    def worker(self, worker_id, *args, real=False, launcher=False, cwd=None, user=None):
        cwd = cwd or Path(tempfile.mkdtemp(prefix="worker-cwd-", dir=self.root))
        env = sanitized(
            AVEN_WORKER_ID=worker_id,
            AVEN_WORKER_SECRET=self.handoff["workers"][worker_id],
            AVEN_LISTENER_PORT=str(self.listener_port),
        )
        assert "DEEPTUTOR_HOME" not in env
        if real:
            argv = [self.python, "-m", "deeptutor.workers.synthetic_planner", *args]
        else:
            argv = [self.python, FIXTURE, *args, *(["--launch-child"] if launcher else [])]
        group = Group(
            f"worker-{worker_id}-{len(self.groups)}", argv, env, cwd, stdin=not real, user=user
        )
        group.cwd = cwd
        self.groups.append(group)
        return group

    def close(self):
        try:
            for group in reversed(self.groups):
                group.close()
        finally:
            http = getattr(self, "http", None)
            if http is not None:
                http.close()
            owned = self.root / ".evaluation-owner"
            if (
                self.root.parent == Path(tempfile.gettempdir()).resolve()
                and self.root.name.startswith("aven-evaluation-")
                and owned.read_text() == self.root.name
            ):
                shutil.rmtree(self.root)


@pytest.fixture
def deployment(request):
    qualified(request.config)
    instance = Deployment()
    try:
        yield instance
    finally:
        instance.close()
    assert not instance.root.exists()


def by_attempt(assignment):
    return {attempt["attempt_no"]: attempt for attempt in assignment["attempts"]}


def progress(attempt):
    return [c for c in attempt["checkpoints"] if c["kind"] == "progress"]


def step_digests(scope):
    """Digests of the deterministic planner's three checkpoints and its plan."""
    from deeptutor.workers.synthetic_planner import planner

    return [planner.payload_digest(payload) for _, payload in planner.plan_steps(scope)]


def store_rows(deployment, query, args=()):
    """Read the stopped store only (immutable, read-only)."""
    assert deployment.owner is None
    connection = sqlite3.connect(f"file:{deployment.ledger_path}?mode=ro&immutable=1", uri=True)
    try:
        return connection.execute(query, args).fetchall()
    finally:
        connection.close()


def stable(view):
    """A handoff view without its observation time."""
    return {key: value for key, value in view.items() if key != "observed_at"}


def parent_cut(record):
    return {
        key: record[key]
        for key in (
            "state",
            "blocker",
            "record_version",
            "scope_version",
            "control_version",
            "last_seq",
        )
    }


# --------------------------------------------------------------- evidence 1


@pytest.mark.parametrize("cut", ["silent", "truncated"])
def test_lost_claim_reply_repeat_returns_original(deployment, cut):
    """FX-LCR-01, FX-LCR-04: the claim committed and its reply was lost on the wire.

    `silent`: no reply at all until the worker's own timeout drops the
    connection. `truncated`: the signed headers arrive, then the connection is
    reset before the body.
    """
    d = deployment
    d.start_owner()
    rid = d.admit("Lost claim reply")["responsibility_id"]
    before = d.detail(rid)
    (d.root / "cut-worker-reply").write_text("claim silent" if cut == "silent" else "claim")
    worker = d.worker("w_alpha", "--once")
    assert worker.wait() == 0, worker.tail()
    lost = json.loads((d.root / "worker-reply-cut").read_text())
    assert (lost["operation"], lost["status"]) == ("claim", 200)
    (claim,) = worker.events("claim")
    assert claim["command_id"] == lost["command_id"]
    assert (claim["outcome"], claim["duplicate"], claim["attempt_no"], claim["fence"]) == (
        "applied",
        True,
        1,
        1,
    )
    # Only the repeat's reply arrived: the original reply never reached the worker.
    claim_replies = [e for e in worker.events("reply") if e["op"] == "claim"]
    assert [(e["command_id"], e["status"]) for e in claim_replies] == [(lost["command_id"], 200)]
    assignment = d.assignment(rid)
    assert (assignment["attempt_count"], assignment["status"]) == (1, "awaiting_result_validation")
    (attempt,) = assignment["attempts"]
    assert (attempt["attempt_no"], attempt["worker_id"], attempt["status"], attempt["fence"]) == (
        1,
        "w_alpha",
        "succeeded",
        1,
    )
    assert assignment["proposal"]["attempt_no"] == 1
    assert parent_cut(d.detail(rid)) == parent_cut(before)
    d.stop_owner()
    receipts = store_rows(
        d, "SELECT command_id, disposition FROM worker_receipts WHERE operation='claim'"
    )
    assert receipts == [(lost["command_id"], "applied")]
    assert store_rows(d, "SELECT count(*) FROM planning_attempts") == [(1,)]


def test_owner_crash_after_claim_commit_recovers_original_attempt(deployment):
    """FX-SKL-04, FX-LCR-01, FX-LCR-03: SIGKILL the owner group after the claim commit."""
    d = deployment
    d.start_owner()
    rid = d.admit("Owner crash after claim")["responsibility_id"]
    before = d.detail(rid)
    (d.root / "hold-after-worker-commit-claim").touch()
    worker = d.worker("w_alpha")  # the loop, not --once: it must claim anew after recovery
    reached = json.loads(
        wait_until(
            lambda: (
                (d.root / "worker-commit-reached").exists()
                and (d.root / "worker-commit-reached").read_text()
            ),
            60,
            message="claim commit",
        )
    )
    assert (reached["operation"], reached["status"]) == ("claim", 200)
    d.kill_owner()
    assert worker.members(), "the worker outlives the owner"
    d.start_owner()  # same store; startup closure runs before the listener exists
    original = worker.wait_event("claim", timeout=60)
    assert original["command_id"] == reached["command_id"]
    assert (original["outcome"], original["attempt_no"], original["fence"]) == ("applied", 1, 1)
    renewed = worker.wait_event("claim", count=2, timeout=60)
    assert renewed["command_id"] != reached["command_id"]
    assert (renewed["outcome"], renewed["attempt_no"], renewed["fence"]) == ("applied", 2, 3)
    hellos = worker.events("hello")
    assert len({h["owner_incarnation"] for h in hellos}) == 2
    assignment = wait_until(
        lambda: (lambda a: a["status"] == "awaiting_result_validation" and a)(d.assignment(rid)),
        60,
        0.25,
        "proposal after recovery",
    )
    attempts = by_attempt(assignment)
    assert set(attempts) == {1, 2} and assignment["attempt_count"] == 2
    assert (attempts[1]["status"], attempts[1]["close_basis"], attempts[1]["worker_id"]) == (
        "interrupted",
        "owner_restart",
        "w_alpha",
    )
    assert attempts[2]["status"] == "succeeded" and assignment["proposal"]["attempt_no"] == 2
    assert parent_cut(d.detail(rid)) == parent_cut(before)
    worker.process.send_signal(signal.SIGTERM)
    assert worker.wait() == 0, worker.tail()
    d.stop_owner()
    receipts = dict(
        store_rows(d, "SELECT command_id, disposition FROM worker_receipts WHERE operation='claim'")
    )
    assert receipts == {reached["command_id"]: "applied", renewed["command_id"]: "applied"}


# --------------------------------------------------------------- evidence 2


def test_two_worker_processes_yield_one_owner(deployment):
    """FX-CLM-01, FX-LCR-02 (same claim id from another identity), FX-CLM-03 restart part."""
    d = deployment
    d.start_owner()
    rid = d.admit("Two claimers")["responsibility_id"]
    shared = str(uuid4())
    workers = [
        d.worker(w, "--once", "--hold-before-claim", "--claim-command-id", shared)
        for w in ("w_alpha", "w_beta")
    ]
    ready = [w.wait_event("ready") for w in workers]
    assert ready[0]["assignment_id"] == ready[1]["assignment_id"]
    for w in workers:
        w.send()
    for w in workers:
        assert w.wait() == 0, w.tail()
    claims = {w.label: w.events("claim") for w in workers}
    flat = [c for found in claims.values() for c in found]
    assert len(flat) == 2 and {c["command_id"] for c in flat} == {shared}
    applied = [c for c in flat if c["outcome"] == "applied"]
    rejected = [c for c in flat if c["outcome"] != "applied"]
    assert len(applied) == 1 and len(rejected) == 1
    assert rejected[0]["reason"] == "assignment_not_claimable"
    # The refusal grants no attempt authority (it may report the current fence only).
    assert (rejected[0]["attempt_no"], rejected[0]["scope"], rejected[0]["prior"]) == (
        None,
        None,
        [],
    )
    winner = next(w for w in workers if w.events("claim")[0]["outcome"] == "applied")
    loser = next(w for w in workers if w is not winner)
    assert not [e for e in loser.events("write") if e["op"] != "claim"]
    assignment = d.assignment(rid)
    (attempt,) = assignment["attempts"]
    winner_id = "w_alpha" if winner is workers[0] else "w_beta"
    assert (assignment["attempt_count"], attempt["worker_id"], attempt["status"]) == (
        1,
        winner_id,
        "succeeded",
    )
    # Evidence 10: another ordinary user learns nothing; handles carry no scope content.
    denied = d.api("GET", f"responsibilities/{rid}/planning-handoff", "bob")
    assert denied.status_code == 404 and denied.json()["error"]["code"] == "not_found"
    assert rid not in denied.text and winner_id not in denied.text
    UUID(ready[0]["assignment_id"], version=4)
    # Restart: still one owner and one attempt; nothing becomes claimable again.
    view = d.view(rid)
    d.stop_owner()
    d.start_owner()
    after = d.view(rid)
    assert after["assignments"] == view["assignments"] and after["parent"] == view["parent"]
    late = d.worker("w_beta", "--once")
    assert late.wait() == 0 and late.events("claim") == []
    d.stop_owner()
    assert store_rows(d, "SELECT count(*) FROM planning_attempts") == [(1,)]
    assert sorted(
        store_rows(d, "SELECT worker_id, disposition FROM worker_receipts WHERE operation='claim'")
    ) == sorted(
        [(winner_id, "applied"), ("w_beta" if winner_id == "w_alpha" else "w_alpha", "rejected")]
    )


# ------------------------------------------------- evidence 5 and 6 (one wait)


@pytest.fixture(scope="module")
def expiry(request):
    """One lease expiry shared by the SIGKILL and orphan cases.

    X: worker A (w_alpha, own group) holds after checkpoint 1 and is SIGKILLed.
    Y: a launcher starts worker w_beta as its child; the child holds after
    checkpoint 1; only the launcher is SIGKILLed, so the child is an orphan
    that can still act. Both leases lapse; the real sweep fences both. The
    orphan then writes with its old fence. Last, a replacement w_beta (after
    the orphan ended) claims both and continues from the verified checkpoints.
    """
    qualified(request.config)
    d = Deployment()
    try:
        d.start_owner()
        x = d.admit("Killed worker")
        a = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1")
        held_x = a.wait_event("held")
        claim_x = a.events("claim")[0]
        y = d.admit("Orphaned child")
        launcher = d.worker(
            "w_beta", "--once", "--hold-after-checkpoint", "1", "--stale-twin", launcher=True
        )
        child = launcher.wait_event("launched")["child"]
        held_y = launcher.wait_event("held")
        claim_y = launcher.events("claim")[0]
        views = {"x_held": d.view(x["responsibility_id"]), "y_held": d.view(y["responsibility_id"])}
        a.kill()
        os.kill(launcher.pid, signal.SIGKILL)
        wait_until(lambda: launcher.exited(), 20, message="launcher death")
        orphan_alive = launcher.members() == [child]
        killed = time.monotonic()
        observed = []

        def closed():
            current = {}
            for key, record in (("x", x), ("y", y)):
                assignment = d.assignment(record["responsibility_id"])
                attempt = by_attempt(assignment)[1]
                observed.append(
                    (
                        round(time.monotonic() - killed, 2),
                        key,
                        assignment["ownership"],
                        attempt["status"],
                        assignment["handoff_version"],
                        assignment["fence_version"],
                    )
                )
                current[key] = attempt["status"] != "open"
            return all(current.values())

        wait_until(closed, LEASE_S + 2 * SWEEP_S + 30, 0.25, "sweep closure of both expired leases")
        closed_at = time.monotonic() - killed
        views["x_closed"] = d.view(x["responsibility_id"])
        views["y_closed"] = d.view(y["responsibility_id"])
        launcher.send()  # the orphan continues with its old fence
        stale = launcher.wait_event("stale_write")
        orphan_exit = launcher.wait_event("exit")
        launcher_code = launcher.wait(30)  # the orphan has ended too; reap the launcher now
        views["y_after_orphan"] = d.view(y["responsibility_id"])
        replacement = d.worker("w_beta", "--once")
        replacement_code = replacement.wait(120)
        views["x_final"] = d.view(x["responsibility_id"])
        views["y_final"] = d.view(y["responsibility_id"])
        details = {"x": d.detail(x["responsibility_id"]), "y": d.detail(y["responsibility_id"])}
        d.stop_owner()
        yield SimpleNamespace(
            d=d,
            x=x,
            y=y,
            held_x=held_x,
            held_y=held_y,
            claim_x=claim_x,
            claim_y=claim_y,
            views=views,
            orphan_alive=orphan_alive,
            child=child,
            observed=observed,
            closed_at=closed_at,
            stale=stale,
            orphan_exit=orphan_exit,
            replacement=replacement,
            launcher_code=launcher_code,
            replacement_code=replacement_code,
            details=details,
            killed_worker=a,
            launcher=launcher,
        )
    finally:
        d.close()


def test_sigkilled_worker_checkpoint_survives_and_replacement_continues_from_digest(expiry):
    """FX-SKL-01, FX-KIL-01, FX-KIL-03, FX-UNK-03."""
    e = expiry
    assert e.killed_worker.process.returncode == -signal.SIGKILL
    held = by_attempt(e.views["x_held"]["assignments"][0])[1]
    (checkpoint,) = progress(held)
    assert (held["status"], checkpoint["seq"]) == ("open", 1)
    # The lease lapsed by itself (never shortened), then the sweep fenced it.
    assert LEASE_S - 5 <= e.closed_at <= LEASE_S + 2 * SWEEP_S + 25, e.observed
    for _, key, ownership, status, _, _ in e.observed:
        if status == "open":
            assert ownership in ("active", "expired")
    # Evidence 6: an `expired` read wrote nothing (same handoff and fence versions as while held).
    held_versions = {
        "x": e.views["x_held"]["assignments"][0],
        "y": e.views["y_held"]["assignments"][0],
    }
    for _, key, ownership, status, version, fence in e.observed:
        if ownership == "expired":
            assert status == "open"
            assert (version, fence) == (
                held_versions[key]["handoff_version"],
                held_versions[key]["fence_version"],
            )
    print(
        "Lease expiry observations (s after kill, key, ownership, attempt status):",
        [
            (t, key, ownership, status)
            for t, key, ownership, status, _, _ in e.observed
            if ownership != "active"
        ],
        "closed after %.1fs" % e.closed_at,
    )
    closed = e.views["x_closed"]["assignments"][0]
    first = by_attempt(closed)[1]
    assert (first["status"], first["close_basis"], first["effect_certainty"]) == (
        "interrupted",
        "lease_expired_fenced",
        "not_dispatched",
    )
    assert (
        progress(first) == [checkpoint]
        and closed["status"] == "queued"
        and closed["fence_version"] == 2
    )
    # The replacement is linked to the same assignment and starts from the checkpoint.
    assert e.replacement_code == 0, e.replacement.tail()
    claims = {c["assignment_id"]: c for c in e.replacement.events("claim")}
    replaced = claims[e.claim_x["assignment_id"]]
    assert (replaced["outcome"], replaced["attempt_no"], replaced["fence"]) == ("applied", 2, 3)
    assert replaced["prior"] == [
        dict(attempt_no=1, seq=1, digest=checkpoint["digest"], payload_digest=checkpoint["digest"])
    ]
    expected = step_digests(replaced["scope"])
    assert checkpoint["digest"] == expected[0]
    final = e.views["x_final"]["assignments"][0]
    attempts = by_attempt(final)
    assert set(attempts) == {1, 2} and progress(attempts[1]) == [checkpoint]
    assert attempts[2]["worker_id"] == "w_beta" and attempts[2]["status"] == "succeeded"
    assert [c["digest"] for c in progress(attempts[2])] == expected[1:3]
    assert final["proposal"]["attempt_no"] == 2 and final["proposal"]["digest"] == expected[3]
    assert final["status"] == "awaiting_result_validation"
    # The parent keeps its identity and versions throughout.
    assert parent_cut(e.details["x"]) == e.views["x_held"]["parent"] == e.views["x_final"]["parent"]


def test_orphan_child_of_killed_launcher_is_fenced(expiry):
    """FX-SKL-03: the launcher died, its child could still act; the fence refuses it."""
    e = expiry
    assert e.orphan_alive and e.held_y["pid"] == e.child
    assert e.launcher_code == -signal.SIGKILL
    closed = e.views["y_closed"]["assignments"][0]
    first = by_attempt(closed)[1]
    assert (first["status"], first["close_basis"]) == ("interrupted", "lease_expired_fenced")
    # The orphan's write with the old fence is refused and changes nothing.
    assert e.stale["outcome"] == "rejected" and e.stale["reason"] in REFUSED_STALE, e.stale
    assert e.stale["fence"] == e.claim_y["fence"] == 1
    assert e.orphan_exit["code"] == 0
    after = e.views["y_after_orphan"]
    assert after["assignments"][0]["attempts"] == closed["attempts"]
    assert after["assignments"][0]["fence_version"] == closed["fence_version"] == 2
    assert after["parent"] == e.views["y_held"]["parent"]
    # The replacement started only after the orphan ended, and only from the verified checkpoint.
    claims = {c["assignment_id"]: c for c in e.replacement.events("claim")}
    replaced = claims[e.claim_y["assignment_id"]]
    (verified,) = progress(first)
    assert replaced["prior"] == [
        dict(attempt_no=1, seq=1, digest=verified["digest"], payload_digest=verified["digest"])
    ]
    final = by_attempt(e.views["y_final"]["assignments"][0])
    assert final[2]["status"] == "succeeded" and progress(final[1]) == [verified]


# --------------------------------------------------------------- evidence 3/4


def test_stale_twin_with_old_fence_refused_and_canonical_unchanged(deployment):
    """FX-STL-03, FX-STL-04: a pause/resume fenced the twin; a replacement took over."""
    d = deployment
    d.start_owner()
    record = d.admit("Stale twin")
    rid = record["responsibility_id"]
    twin = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1", "--stale-twin")
    twin.wait_event("held")
    paused = d.control(d.detail(rid), "pause")
    fenced = d.assignment(rid)
    first = by_attempt(fenced)[1]
    assert (first["status"], first["close_basis"]) == ("cancelled", "owner_control")
    assert (fenced["status"], fenced["blocked_reason"], fenced["ownership"]) == (
        "blocked",
        "parent_not_eligible",
        "absent",
    )
    d.control(paused, "resume")
    assert d.assignment(rid)["status"] == "queued"
    replacement = d.worker("w_beta", "--once", "--hold-after-checkpoint", "1")
    replacement.wait_event("held")
    canonical, view = d.detail(rid), d.view(rid)
    twin.send()
    stale = twin.wait_event("stale_write")
    assert stale["outcome"] == "rejected" and stale["reason"] in REFUSED_STALE, stale
    assert twin.wait() == 0, twin.tail()
    later_writes = [
        e for e in twin.events("reply") if e["op"] == "checkpoint" and e["outcome"] == "applied"
    ]
    assert len(later_writes) == 1  # only its checkpoint before the fence
    assert d.detail(rid) == canonical
    now = d.view(rid)
    assert now["parent"] == view["parent"]
    assert now["assignments"][0]["attempts"] == view["assignments"][0]["attempts"]
    assert now["assignments"][0]["fence_version"] == view["assignments"][0]["fence_version"] == 3
    assert (now["assignments"][0]["ownership"], now["assignments"][0]["holder_worker_id"]) == (
        "active",
        "w_beta",
    )
    replacement.send()
    assert replacement.wait() == 0, replacement.tail()
    final = d.assignment(rid)
    assert (
        final["status"] == "awaiting_result_validation"
        and by_attempt(final)[2]["worker_id"] == "w_beta"
    )
    assert progress(by_attempt(final)[1]) == progress(first)


def test_cancel_and_revision_mid_attempt_close_attempts_and_stop_new_work(deployment):
    """Evidence 4 in process (FX-CPR-01, FX-REV-01 partly): late writes refused, no new work."""
    d = deployment
    d.start_owner()
    cancelled = d.admit("Cancelled mid-attempt")
    a = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1", "--stale-twin")
    a.wait_event("held")
    revised = d.admit("Revised mid-attempt")
    b = d.worker("w_beta", "--once", "--hold-after-checkpoint", "1", "--stale-twin")
    b.wait_event("held")
    d.control(d.detail(cancelled["responsibility_id"]), "cancel")
    after_revision = d.control(d.detail(revised["responsibility_id"]), "revise")
    gone = d.assignment(cancelled["responsibility_id"])
    assert gone["status"] == "cancelled"
    assert (by_attempt(gone)[1]["status"], by_attempt(gone)[1]["close_basis"]) == (
        "cancelled",
        "owner_control",
    )
    old = d.assignment(revised["responsibility_id"], 1)
    new = d.assignment(revised["responsibility_id"], after_revision["scope_version"])
    assert old["status"] == "cancelled" and by_attempt(old)[1]["close_basis"] == "owner_control"
    assert new["status"] == "queued" and new["attempts"] == []
    for worker in (a, b):
        worker.send()
        stale = worker.wait_event("stale_write")
        assert stale["outcome"] == "rejected" and stale["reason"] in REFUSED_STALE | {
            "scope_changed",
            "control_changed",
        }
        assert worker.wait() == 0, worker.tail()
    follower = d.worker("w_alpha", "--once")
    assert follower.wait() == 0, follower.tail()
    claims = follower.events("claim")
    assert [c["assignment_id"] for c in claims] == [new["assignment_id"]]
    assert claims[0]["prior"] == [] and claims[0]["scope"]["title"] == "Revised scope"
    assert d.assignment(cancelled["responsibility_id"])["attempts"] == gone["attempts"]
    assert d.detail(cancelled["responsibility_id"])["state"] == "cancelled"


# --------------------------------------------------------------- evidence 7


def test_owner_restart_closes_attempts_and_rediscovers_queued_work(deployment):
    """FX-CPR-03: restart closes the open attempt before any worker command; paused stays paused."""
    d = deployment
    d.start_owner()
    running = d.admit("Running at restart")
    twin = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1", "--stale-twin")
    twin.wait_event("held")
    queued = d.admit("Queued at restart")
    paused = d.control(d.admit("Paused at restart"), "pause")
    d.kill_owner()
    d.start_owner()
    interrupted = d.assignment(running["responsibility_id"])
    first = by_attempt(interrupted)[1]
    assert (first["status"], first["close_basis"]) == ("interrupted", "owner_restart")
    assert (interrupted["status"], interrupted["fence_version"], interrupted["ownership"]) == (
        "queued",
        2,
        "absent",
    )
    assert d.assignment(queued["responsibility_id"])["status"] == "queued"
    still = d.assignment(paused["responsibility_id"])
    assert (still["status"], still["blocked_reason"]) == ("blocked", "parent_not_eligible")
    assert d.detail(paused["responsibility_id"])["state"] == "paused"
    # The first worker command after restart already meets the closed attempt.
    twin.send()
    stale = twin.wait_event("stale_write")
    assert stale["outcome"] == "rejected" and stale["reason"] in REFUSED_STALE, stale
    assert twin.wait() == 0, twin.tail()
    replacement = d.worker("w_beta", "--once")
    assert replacement.wait(120) == 0, replacement.tail()
    claimed = {c["assignment_id"]: c for c in replacement.events("claim")}
    assert set(claimed) == {
        interrupted["assignment_id"],
        d.assignment(queued["responsibility_id"])["assignment_id"],
    }
    resumed = claimed[interrupted["assignment_id"]]
    assert resumed["attempt_no"] == 2 and [p["digest"] for p in resumed["prior"]] == [
        progress(first)[0]["digest"]
    ]
    for record in (running, queued):
        assert d.assignment(record["responsibility_id"])["status"] == "awaiting_result_validation"
    assert d.assignment(paused["responsibility_id"])["attempts"] == []


def test_commit_just_before_owner_crash_is_discoverable_after_restart(deployment):
    """FX-CPR-03, FX-SKL-04: a release commits, the owner is SIGKILLed before replying."""
    d = deployment
    d.start_owner()
    rid = d.admit("Released before crash")["responsibility_id"]
    worker = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1")
    worker.wait_event("held")
    (d.root / "hold-after-worker-commit-release").touch()
    worker.process.send_signal(signal.SIGTERM)  # the worker finishes its step, then releases
    worker.send()
    reached = json.loads(
        wait_until(
            lambda: (
                (d.root / "worker-commit-reached").exists()
                and (d.root / "worker-commit-reached").read_text()
            ),
            60,
            message="release commit",
        )
    )
    assert (reached["operation"], reached["status"]) == ("release", 200)
    d.kill_owner()
    d.start_owner()
    assert worker.wait() == 0, worker.tail()
    # The worker resolved its release by result lookup after a new hello.
    replies = [e for e in worker.events("reply") if e["op"] == "result"]
    assert replies and replies[-1]["status"] == 200
    requeued = d.assignment(rid)
    first = by_attempt(requeued)[1]
    assert (first["status"], first["close_basis"]) == ("interrupted", "worker_released")
    assert (requeued["status"], requeued["fence_version"]) == ("queued", 2)
    successor = d.worker("w_beta", "--once")
    assert successor.wait() == 0, successor.tail()
    (claim,) = successor.events("claim")
    assert (claim["assignment_id"], claim["attempt_no"]) == (requeued["assignment_id"], 2)
    assert [p["digest"] for p in claim["prior"]] == [progress(first)[0]["digest"]]
    assert d.assignment(rid)["status"] == "awaiting_result_validation"


# --------------------------------------------------------------- evidence 12


def test_registration_change_between_generations_refuses_restart(deployment):
    d = deployment
    d.start_owner()
    rid = d.admit("Registration bound")["responsibility_id"]
    view = d.view(rid)
    d.stop_owner()
    original = d.registration_path.read_bytes()
    changed = json.loads(original)
    changed["workers"][1]["secret"] = "0" * 64
    d.registration_path.write_text(json.dumps(changed))
    assert d.registration_path.stat().st_mode & 0o777 == 0o600
    d.start_owner(ready=False)
    d.wait_instance()
    availability = d.api("GET", "availability").json()
    assert (availability["available"], availability["reason"]) == (
        False,
        "handoff_registration_mismatch",
    )
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", d.listener_port), timeout=2).close()
    assert "Handoff listener bound" not in d.log.read_text(errors="replace")
    d.stop_owner()
    d.registration_path.write_bytes(original)
    d.start_owner()
    assert d.view(rid)["assignments"] == view["assignments"]
    d.stop_owner()


def test_listener_loopback_port_conflict_and_close_before_owner(deployment):
    d = deployment
    with socket.socket() as occupied:
        occupied.bind(("127.0.0.1", d.listener_port))
        occupied.listen(1)
        failed = d.start_owner(ready=False)
        code = failed.wait(120)
        assert code != 0 and "handoff_listener_port_unavailable" in d.log.read_text(
            errors="replace"
        )
    for name in ("server.pid", "stop-server"):
        (d.root / name).unlink(missing_ok=True)
    d.owner = None
    d.start_owner()
    d.stop_owner()
    summary = d.summary()
    assert summary["listener"] == ["127.0.0.1", d.listener_port]
    assert summary["lifecycle"] == ["listener_started", "listener_closed", "owner_closed"]


# --------------------------------------------------------------- evidence 13


def test_pause_resume_after_proposal_offers_no_new_attempt(deployment):
    """FX-CPO-02: a recorded proposal is never re-offered."""
    d = deployment
    d.start_owner()
    rid = d.admit("Proposal then pause")["responsibility_id"]
    first = d.worker("w_alpha", "--once", real=True)
    assert first.wait() == 0, first.tail()
    proposed = d.assignment(rid)
    assert proposed["status"] == "awaiting_result_validation" and proposed["proposal"] is not None
    paused = d.control(d.detail(rid), "pause")
    assert d.assignment(rid)["status"] == "awaiting_result_validation"
    d.control(paused, "resume")
    assert d.detail(rid)["state"] == "waiting"
    second = d.worker("w_beta", "--once")
    assert second.wait() == 0, second.tail()
    assert second.events("claim") == [] and second.events("write") == []
    after = d.assignment(rid)
    assert (
        after["status"] == "awaiting_result_validation"
        and after["attempts"] == proposed["attempts"]
    )
    assert after["proposal"] == proposed["proposal"]


def test_pause_resume_mid_attempt_reuses_verified_checkpoints(deployment):
    """FX-CPO-02, FX-REV-01: the pause fenced the attempt; the next one reuses its checkpoints."""
    d = deployment
    d.start_owner()
    rid = d.admit("Pause mid-attempt")["responsibility_id"]
    worker = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "2")
    worker.wait_event("held")
    paused = d.control(d.detail(rid), "pause")
    blocked = d.assignment(rid)
    first = by_attempt(blocked)[1]
    assert (first["status"], first["close_basis"]) == ("cancelled", "owner_control")
    assert (blocked["status"], blocked["blocked_reason"]) == ("blocked", "parent_not_eligible")
    d.control(paused, "resume")
    worker.kill()
    successor = d.worker("w_beta", "--once")
    assert successor.wait() == 0, successor.tail()
    (claim,) = successor.events("claim")
    verified = progress(first)
    assert [c["seq"] for c in verified] == [1, 2]
    assert claim["prior"] == [
        dict(attempt_no=1, seq=c["seq"], digest=c["digest"], payload_digest=c["digest"])
        for c in verified
    ]
    expected = step_digests(claim["scope"])
    assert [c["digest"] for c in verified] == expected[:2]
    second = by_attempt(d.assignment(rid))[2]
    assert [c["digest"] for c in progress(second)] == expected[2:3]
    assert d.assignment(rid)["proposal"]["digest"] == expected[3]


# --------------------------------------------------------------- evidence 14


def test_transient_account_read_failure_leaves_attempt_open(deployment):
    d = deployment
    d.start_owner()
    rid = d.admit("Transient account read")["responsibility_id"]
    worker = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1")
    worker.wait_event("held")
    armed = d.root / "account-read-unavailable"
    armed.touch()
    worker.send()
    worker.wait_event("reply", count=2, where=lambda e: e["code"] == "native_source_unavailable")
    held = d.assignment(rid)
    attempt = by_attempt(held)[1]
    assert (attempt["status"], held["ownership"], len(progress(attempt))) == ("open", "active", 1)
    armed.unlink()
    assert worker.wait() == 0, worker.tail()
    final = d.assignment(rid)
    assert final["attempt_count"] == 1 and by_attempt(final)[1]["status"] == "succeeded"
    refusals = [e for e in worker.events("reply") if e["code"] == "native_source_unavailable"]
    assert all((e["status"], e["outcome"]) == (503, "not_applied") for e in refusals)


# ----------------------------------------------------------- evidence 8 and 9


def test_worker_process_opens_no_storage_and_no_foreign_socket(deployment):
    """FX-STO-01, FX-SFX-01, FX-UNK-04, FX-CPR-01: the guard ends the process; the owner acts on nothing."""
    d = deployment
    d.start_owner()
    rid = d.admit("Guarded worker")["responsibility_id"]
    view, canonical = d.view(rid), d.detail(rid)
    for probe in (
        f"open:{d.ledger_path}",
        f"sqlite:{d.ledger_path}",
        f"open:{d.registration_path}",
        f"open:{d.root / 'data/system/aven/evaluation.json'}",
        f"connect:{d.http_port}",
    ):
        attempt = d.worker("w_alpha", "--probe", probe)
        assert attempt.wait() == 70, (probe, attempt.tail())
        assert attempt.events("probe_survived") == [] and len(attempt.events("probing")) == 1
        assert any(line.startswith("aven-worker-guard: denied") for line in attempt.errors), (
            attempt.tail()
        )
    assert stable(d.view(rid)) == stable(view) and d.detail(rid) == canonical
    held = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1")
    held.wait_event("held")
    targets = []
    for fd in Path(f"/proc/{held.pid}/fd").iterdir():
        try:
            targets.append(os.readlink(fd))
        except OSError:
            pass
    assert not [t for t in targets if t.startswith(str(d.root / "data"))], targets
    assert not [t for t in targets if t.startswith("socket:")], targets
    held.send()
    assert held.wait() == 0, held.tail()
    assert not [line for line in held.errors if "denied" in line]
    real = d.worker("w_beta", "--once", real=True)
    assert real.wait() == 0 and not [line for line in real.errors if "denied" in line], real.tail()
    assert list(real.cwd.iterdir()) == [] and list(held.cwd.iterdir()) == []
    # Evidence 9: credentials never cross between the listener and the public routes.
    listener = f"http://127.0.0.1:{d.listener_port}/aven-handoff/v1/"
    challenge = {"protocol_version": "1.0", "worker_id": "w_alpha"}
    for header in ({"Authorization": "Bearer " + d.token()}, {"Cookie": "dt_token=" + d.token()}):
        response = d.http.post(
            listener + "challenge", json=challenge, headers={"X-Aven-Worker": "w_alpha", **header}
        )
        assert (
            response.status_code == 401
            and response.json()["error"]["code"] == "worker_credential_required"
        )
    assert d.http.post(d.base + "/aven-handoff/v1/challenge", json=challenge).status_code == 404
    import httpx

    with httpx.Client(trust_env=False, timeout=20) as anonymous:  # no cookie jar
        unsigned = anonymous.get(
            d.base + PREFIX + f"responsibilities/{rid}/planning-handoff",
            headers={"X-Aven-Worker": "w_alpha", "X-Aven-Signature": "0" * 64},
        )
    assert (
        unsigned.status_code == 401
        and unsigned.json()["error"]["code"] == "authentication_required"
    )
    d.stop_owner()
    summary = d.summary()
    assert (summary["outbound_attempts"], summary["process_actions"]) == (0, 0), summary


# --------------------------------------------------------------- evidence 11


def test_controls_meet_deadline_while_worker_process_runs_at_max_rate(deployment):
    d = deployment
    d.start_owner()
    for title in ("Flood alpha", "Flood beta"):
        d.admit(title)
    (d.root / "slow-worker-transaction").write_text("200")
    floods = [d.worker(w, "--flood", "12") for w in ("w_alpha", "w_beta")]
    held = [flood.wait_event("claimed") for flood in floods]
    assert held[0]["assignment_id"] != held[1]["assignment_id"]
    for flood in floods:
        flood.send()
    for flood in floods:
        flood.wait_event("flooding")
    record = d.admit("Controlled during flood")
    latencies, statuses = [], []
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        operation = "pause" if record["state"] == "waiting" else "resume"
        start = time.monotonic()
        response = d.post_command(
            dict(
                operation=operation,
                responsibility_id=record["responsibility_id"],
                expected_record_version=record["record_version"],
                expected_scope_version=record["scope_version"],
                expected_control_version=record["control_version"],
            )
        )
        latencies.append(time.monotonic() - start)
        statuses.append(response.status_code)
        if response.status_code == 200:
            record = response.json()["record"]
    (d.root / "slow-worker-transaction").unlink()
    for flood in floods:
        assert flood.wait() == 0, flood.tail()
    flooded = [flood.events("flooded")[0] for flood in floods]
    print(
        "Control latency under worker flood: n=%d max=%.3fs renewals=%s"
        % (len(latencies), max(latencies), [f["renewals"] for f in flooded])
    )
    assert statuses and set(statuses) == {200}, statuses
    assert max(latencies) < QUEUE_WAIT_S, latencies
    assert all(f["renewals"] > 0 for f in flooded)
    busy = [e for flood in floods for e in flood.events("reply") if e["code"] == "worker_busy"]
    assert busy, "both worker processes competed for the single worker slot"


# ------------------------------------------- unprivileged probe (harness step)

PROBE_OPEN = """
import sqlite3, sys
path = sys.argv[1]
try:
    open(path, "rb").close()
    print("open: opened")
except PermissionError:
    print("open: PermissionError")
try:
    sqlite3.connect("file:" + path + "?mode=ro", uri=True).execute("select count(*) from sqlite_master")
    print("sqlite: opened")
except sqlite3.OperationalError:
    print("sqlite: OperationalError")
"""


def _readable_by_others(path, directory):
    """Mode-bit check (ACLs aside) that every ancestor is traversable by others."""
    path = Path(path)
    for ancestor in (*reversed(path.parents), path):
        mode = ancestor.stat().st_mode
        if ancestor != path and not mode & 0o001:
            return False
    mode = path.stat().st_mode
    return bool(mode & (0o005 if directory else 0o004))


def unprivileged_probe(python=sys.executable):
    """Not a pytest case (the harness fails on any skip): evidence item 8's OS-level half.

    Only on Linux as root with a `nobody` account: the store directory is
    `0700 root`; `python -I -c` as nobody must fail to open the ledger file;
    the real worker as nobody (`w_beta --once`) must still claim and finish
    through the listener. Returns {"status": "passed"|"failed"|"not run", "reason": ...}.
    """
    import pwd

    if not sys.platform.startswith("linux"):
        return dict(status="not run", reason="not a Linux host")
    if os.geteuid() != 0:
        return dict(status="not run", reason="the harness is not running as root")
    try:
        nobody = pwd.getpwnam("nobody")
    except KeyError:
        return dict(status="not run", reason="no nobody account")
    interpreter = Path(os.path.realpath(python))
    if not (_readable_by_others(interpreter, False) and _readable_by_others(REPO, True)):
        return dict(status="not run", reason="interpreter or repository not readable by nobody")
    parents = [Path(tempfile.gettempdir()), Path("/tmp")]
    parent = next((p for p in parents if p.is_dir() and _readable_by_others(p, True)), None)
    if parent is None:
        return dict(status="not run", reason="no temporary directory traversable by nobody")
    checks = {}
    d = Deployment(python)
    cwd = Path(tempfile.mkdtemp(prefix="aven-unprivileged-cwd-", dir=parent))
    try:
        os.chmod(cwd, 0o755)
        d.start_owner()
        rid = d.admit("Unprivileged worker")["responsibility_id"]
        store = d.ledger_path.parent
        os.chmod(store, 0o700)
        checks["store_mode"] = oct(store.stat().st_mode & 0o777)
        checks["store_uid"] = store.stat().st_uid
        # Recorded, not required: whether nobody could even reach the home's directory.
        checks["home_ancestors_traversable"] = _readable_by_others(d.root, True)
        result = subprocess.run(
            [python, "-I", "-c", PROBE_OPEN, str(d.ledger_path)],
            cwd=cwd,
            env={"PATH": os.environ.get("PATH", "")},
            user=nobody.pw_uid,
            group=nobody.pw_gid,
            extra_groups=[],
            capture_output=True,
            text=True,
            timeout=60,
        )
        checks["direct_open"] = result.stdout.split("\n")[:2]
        worker = d.worker("w_beta", "--once", real=True, cwd=cwd, user=nobody.pw_uid)
        checks["worker_exit"] = worker.wait(120)
        checks["worker_stderr"] = worker.errors[-3:]
        assignment = d.assignment(rid)
        checks["attempts"] = [(a["worker_id"], a["status"]) for a in assignment["attempts"]]
        checks["assignment"] = assignment["status"]
        d.stop_owner()
        passed = (
            checks["store_mode"] == "0o700"
            and checks["store_uid"] == 0
            and checks["direct_open"] == ["open: PermissionError", "sqlite: OperationalError"]
            and checks["worker_exit"] == 0
            and checks["attempts"] == [("w_beta", "succeeded")]
            and checks["assignment"] == "awaiting_result_validation"
        )
        return dict(
            status="passed" if passed else "failed",
            reason=None if passed else "unexpected result",
            checks=checks,
            cwd_parent=str(parent),
        )
    finally:
        try:
            d.close()
        finally:
            shutil.rmtree(cwd)


if __name__ == "__main__":
    # `python tests/responsibility/test_handoff_process.py unprivileged-probe`, for the harness.
    if sys.argv[1:] != ["unprivileged-probe"]:
        raise SystemExit("usage: test_handoff_process.py unprivileged-probe")
    print("UNPRIVILEGED_PROBE " + json.dumps(unprivileged_probe()), flush=True)
