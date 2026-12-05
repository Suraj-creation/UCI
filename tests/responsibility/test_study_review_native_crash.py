"""Process-kill cuts of the verified later check (FIRST_SLICE.md 10.1, AC-3P, AC-64, T15).

Every case runs the real evaluation app in its own process (`evaluation_app.py serve --mode
companion --offer-review --native-check`: the real routers, native auth, the real ledger, the
real Practice store and the real loop), drives one practice-bound objective check over HTTP with
the synthetic clock of the existing audit (`guided-review-clock-advanced`), and cuts the process
at a label of the check: `os._exit(97)`, or a real SIGKILL while the writer is parked at the
label. A second process then starts on the same home and the loop reconciles. The oracle is read
from the two SQLite files directly: exactly one Practice event under the original key and one
matching `recorded` link, or a `refused` link with no event under the key, never a refused link
beside a committed event; the original `native_request_id`, frozen answer, rating and origin are
byte-identical; the entry's Practice schedule changed once or not at all; the guidance row is
`checked` for every terminal link; no backend log carries `study_review.write_after_revocation`,
and when a member was removed while the process was dead the recorded link's persisted
`access_checked_at` precedes the removal (the section 9.1 revocation oracle across the restart:
the loop holds intervals in memory only, so this comparison is the cross-restart half).

Revocation and recovery across a real process kill (AC-70, T19). The causes this harness
expresses on Linux, each by editing the stopped or running home's own files: **profile removal**
(the member leaves `study-review-pilot.json`), **account disabled** (`disabled` in the native
`users.json`) and **archived workspace** (`archived` in the account's workspace catalog). Each runs (1) applied while
the process is dead after a cut at `after_tx1` and observed by the restarted loop, (2) applied and
observed by the live loop while the writer is parked after its Practice commit, then SIGKILL, and
(3) applied before a restart and restored after it, the restoration observed before the original
write. The **learning policy** (a valid `learning_policy` in the account's native grant file,
`LEARNING_POLICY`) runs the same three cases. Not expressed here (in-process only, in
`test_study_review_native_check.py`): the OD-22 age refusal.

Linux only (real process kill); the harness reports other hosts NOT RUN.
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
from uuid import uuid4

import httpx
import pytest

REPO = Path(__file__).resolve().parents[2]
APP = REPO / "tests/responsibility/evaluation_app.py"
OS_KEYS = "PATH SystemRoot WINDIR COMSPEC PATHEXT TEMP TMP TMPDIR USERPROFILE APPDATA LOCALAPPDATA LANG LC_ALL".split()
FLAGS = ["--mode", "companion", "--offer-review", "--native-check"]
REVIEWS = "/api/study-reviews"
EXIT = 97

pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux"),
    reason="real-process kill evidence is Linux-only; the harness reports NOT RUN",
)


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def wait_until(predicate, timeout, message):
    deadline = time.monotonic() + timeout
    while True:
        value = predicate()
        if value:
            return value
        if time.monotonic() >= deadline:
            raise AssertionError("Timed out waiting for " + message)
        time.sleep(0.1)


class Run:
    """One owned evaluation home and the app process on it."""

    def __init__(self, *, canonical=False):
        self.canonical = canonical
        self.home = Path(tempfile.mkdtemp(prefix="aven-evaluation-")).resolve()
        (self.home / ".evaluation-owner").write_text(self.home.name)
        self.port = free_port()
        settings = self.home / "data/user/settings"
        settings.mkdir(parents=True)
        (settings / "system.json").write_text(
            json.dumps(
                dict(
                    responsibility_lifecycle=(
                        dict(mode="off", profile=None)
                        if canonical
                        else dict(mode="evaluation", profile="evaluation-v1")
                    ),
                    version_check_enabled=False,
                    backend_port=self.port,
                    backend_workers=1,
                    frontend_port=free_port(),
                    next_public_api_base=self.base,
                )
            )
        )
        (settings / "auth.json").write_text(json.dumps({"enabled": True, "cookie_secure": False}))
        self.env = {key: os.environ[key] for key in OS_KEYS if key in os.environ}
        self.env.update(
            DEEPTUTOR_HOME=str(self.home),
            PYTHONPATH=str(REPO),
            PYTHONUNBUFFERED="1",
            PYTHONDONTWRITEBYTECODE="1",
        )
        self.proc = None
        self.client = None
        self.generation = 0
        self.removed_at = None
        subprocess.run(
            [sys.executable, str(APP), "bootstrap", *FLAGS],
            env=self.env,
            cwd=REPO,
            check=True,
            capture_output=True,
            timeout=120,
        )
        self.fixture = json.loads((self.home / "browser-fixture.json").read_text())
        assert self.fixture["native_check"] is True
        self.workspace = self.fixture["learning_offers"]["workspace"]
        self.entry = self.fixture["learning_offers"]["practice"][0]["id"]
        self.owner = self.fixture["alice"]["uid"]
        self.params = {"dt_workspace": self.workspace}
        if canonical:
            from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
            from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger

            directory = self.ledger_path.parent
            StudyReviewLedger(directory / "study-reviews-v1.sqlite3")
            CanonicalStudyReviewLedger.activate(directory)

    @property
    def base(self):
        return f"http://127.0.0.1:{self.port}"

    @property
    def ledger_path(self):
        name = "responsibilities.sqlite3" if self.canonical else "study-reviews-v1.sqlite3"
        return self.home / "data/system/aven" / name

    @property
    def practice_path(self):
        return next(
            self.home.glob(
                f"data/users/{self.owner}/user/workspaces/{self.workspace}/**/chat_history.db"
            )
        )

    def start(self, login=True):
        self.generation += 1
        log = (self.home / f"backend-{self.generation}.log").open("wb")
        self.proc = subprocess.Popen(
            [sys.executable, str(APP), "serve", "--port", str(self.port), *FLAGS],
            env=self.env,
            cwd=REPO,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        log.close()

        def up():
            assert self.proc.poll() is None, "The evaluation app exited during start"
            try:
                reply = httpx.get(self.base + "/api/evaluation-instance", timeout=2)
            except httpx.TransportError:
                return None
            return reply.status_code == 200 and reply.json()["instance"] == self.fixture["instance"]

        wait_until(up, 90, "the evaluation app to serve")
        self.client = httpx.Client(base_url=self.base, timeout=30, params=self.params)
        if login:
            self.login()

    def login(self):
        alice = self.fixture["alice"]
        login = self.client.post(
            "/api/auth/login", json=dict(username=alice["username"], password=alice["password"])
        )
        assert login.status_code == 200

    def kill(self):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGKILL)
        if self.proc:
            self.proc.wait(30)
        if self.client is not None:
            self.client.close()

    def close(self):
        try:
            self.kill()
        finally:
            assert (self.home / ".evaluation-owner").read_text() == self.home.name
            assert self.home.parent == Path(tempfile.gettempdir()).resolve()
            shutil.rmtree(self.home)

    # -- the learner's journey, steps 1-5 (accept, review, schedule), then due on the synthetic clock --

    def json(self, method, path, status=200, **kwargs):
        reply = self.client.request(method, path, **kwargs)
        assert reply.status_code == status, (method, path, reply.status_code, reply.text[:300])
        return reply.json()

    def offer_command(self):
        offers = self.json("GET", "/api/learning-offers")
        self.json(
            "PUT",
            "/api/learning-offers/preferences",
            json={**offers["preferences"], "enabled": True},
        )
        offer = wait_until(
            lambda: next(
                (
                    row
                    for row in self.json("GET", "/api/learning-offers")["items"]
                    if row["kind"] == "practice"
                ),
                None,
            ),
            60,
            "the practice study suggestion",
        )
        brief = self.json(
            "GET",
            f"{REVIEWS}/offers/{offer['id']}",
            params={**self.params, "version": offer["version"]},
        )
        return f"{REVIEWS}/offers/{offer['id']}", dict(
            offer_version=offer["version"],
            source_revision=brief["source_revision"],
            command_id=str(uuid4()),
            title=brief["title"],
            criteria=brief["criteria"],
        )

    def prepare(self):
        path, command = self.offer_command()
        review = self.json("POST", path, status=201, json=command)
        self.review_id, self.revision = review["id"], review["revision"]
        wait_until(
            lambda: self.detail()["status"] == "ready", 60, "the private review to become ready"
        )
        self.command("answer", answer="I think oxygen")
        self.command("advance", window=dict(tz="UTC", start=0, end=1440), remind=False)
        # The synthetic clock of the existing audit: Alice's guided ledger is 12 h and 5 min ahead.
        (self.home / "guided-review-clock-advanced").write_text("")
        due = wait_until(
            lambda: self.guided()["phase"] == "due" and self.guided(), 30, "the check to be due"
        )
        assert due["binding"] == "practice" and due["check"]["kind"] == "objective"
        self.practice_before = self.practice_state()
        assert self.practice_before["review_count"] == 2
        return due

    def detail(self):
        return self.json(
            "GET", f"{REVIEWS}/{self.review_id}", params={**self.params, "revision": self.revision}
        )

    def guided(self):
        return self.json(
            "GET",
            f"{REVIEWS}/{self.review_id}/guided",
            params={**self.params, "revision": self.revision},
        )

    def command(self, action, **fields):
        return self.json(
            "POST",
            f"{REVIEWS}/{self.review_id}/guided",
            json=dict(
                revision=self.revision,
                version=self.guided()["version"],
                action=action,
                command_id=str(uuid4()),
                **fields,
            ),
        )

    def check_body(self, version):
        return dict(
            revision=self.revision,
            version=version,
            action="check",
            command_id=str(uuid4()),
            answer="B",
            confidence=3,
        )

    def post_check(self, body):
        return self.client.post(f"{REVIEWS}/{self.review_id}/guided", json=body)

    # -- cuts --

    def cut(self, words, body):
        """Post the check with the cut armed; return once the process is gone."""
        (self.home / "study-review-crash-cut").write_text(words)
        hold = "hold" in words.split()
        outcome = {}

        def post():
            try:
                outcome["response"] = httpx.Client(
                    base_url=self.base, timeout=60, params=self.params, cookies=self.client.cookies
                ).post(f"{REVIEWS}/{self.review_id}/guided", json=body)
            except httpx.TransportError as exc:  # the process died under the request
                outcome["error"] = type(exc).__name__

        poster = threading.Thread(target=post, daemon=True)
        poster.start()
        if hold:
            wait_until(
                lambda: (self.home / "study-review-crash-reached").exists(),
                60,
                "the app to park at the cut",
            )
            self.proc.send_signal(signal.SIGKILL)
        self.proc.wait(60)
        poster.join(30)
        assert "response" not in outcome, "The request answered although the process was cut"
        self.client.close()
        return self.proc.returncode

    # -- the oracle, read from the two files of a stopped or running app --

    @staticmethod
    def rows(path, sql, *args):
        connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            return [dict(row) for row in connection.execute(sql, args)]
        finally:
            connection.close()

    def link(self):
        rows = self.rows(
            self.ledger_path,
            "SELECT * FROM study_review_check_outcomes WHERE id=? AND revision=?",
            self.review_id,
            self.revision,
        )
        return rows[0] if rows else None

    def guidance_phase(self):
        rows = self.rows(
            self.ledger_path,
            "SELECT phase FROM study_review_guidance WHERE id=? AND revision=?",
            self.review_id,
            self.revision,
        )
        return rows[0]["phase"] if rows else None

    def incarnations(self):
        return self.rows(self.ledger_path, "SELECT incarnation FROM study_review_incarnations")

    def receipts(self):
        return self.rows(
            self.ledger_path,
            "SELECT * FROM study_review_receipts WHERE id=? ORDER BY command_id",
            self.review_id,
        )

    def events(self):
        return self.rows(
            self.practice_path,
            "SELECT * FROM practice_review_events WHERE entry_id=? ORDER BY reviewed_at",
            self.entry,
        )

    def checks(self):
        return [event for event in self.events() if "origin" in json.loads(event["outcome_json"])]

    def practice_state(self):
        return self.rows(
            self.practice_path, "SELECT * FROM practice_review_state WHERE entry_id=?", self.entry
        )[0]

    FROZEN = (
        "native_request_id",
        "origin_json",
        "rating",
        "entry_id",
        "entry_version",
        "self_report",
        "confidence",
        "offer_id",
        "created_at",
    )

    def frozen(self):
        link = self.link()
        return {key: link[key] for key in self.FROZEN}

    def verify(self):
        """A local re-implementation of the operator's `verify_outcome_links` (AC-36).

        The admin route needs an admin session, and the fixture does not expose one; this reads
        the same two files and applies the same two rules: a `recorded` link needs its event and
        a `refused` link has none under its key.
        """
        keys = {event["request_id"] for event in self.events()}
        links = self.rows(self.ledger_path, "SELECT * FROM study_review_check_outcomes")
        assert [
            row
            for row in links
            if row["state"] == "recorded" and row["native_request_id"] not in keys
        ] == []
        assert [
            row for row in links if row["state"] == "refused" and row["native_request_id"] in keys
        ] == []

    # -- causes applied while the process is dead --

    def remove_member(self):
        path = self.home / "data/system/aven/study-review-pilot.json"
        profile = json.loads(path.read_text())
        self.listed = profile["members"]
        profile["members"] = []
        path.write_text(json.dumps(profile))
        (self.home / "study-review-member-removed").write_text("")
        # The process is dead: every check it persisted precedes this removal.
        self.removed_at = time.time()

    def relist_member(self):
        path = self.home / "data/system/aven/study-review-pilot.json"
        profile = json.loads(path.read_text())
        profile["members"] = self.listed
        replace_json(path, profile)
        self.removed_at = None

    # The account and workspace causes edit the native files themselves (atomically, as the
    # native writers do), so the running or restarted app reads them through its real adapter.

    def disable_account(self, disabled=True):
        path = self.home / "data/system/auth/users.json"
        users = json.loads(path.read_text())
        name = next(n for n, row in users.items() if row["id"] == self.owner)
        users[name]["disabled"] = disabled
        replace_json(path, users)

    def set_learning_policy(self, policy=None):
        path = self.home / f"data/system/grants/{self.owner}.json"
        grant = json.loads(path.read_text())
        grant["learning_policy"] = policy
        replace_json(path, grant)

    def archive_workspace(self, archived=True):
        path = self.home / f"data/users/{self.owner}/user/.runtime/workspaces.sqlite3"
        connection = sqlite3.connect(path, timeout=10)
        try:
            with connection:
                (payload,) = connection.execute(
                    "SELECT payload FROM workspaces WHERE id=?", (self.workspace,)
                ).fetchone()
                row = json.loads(payload)
                row["archived"] = archived
                connection.execute(
                    "UPDATE workspaces SET payload=? WHERE id=?", (json.dumps(row), self.workspace)
                )
        finally:
            connection.close()

    def revoke(self, cause):
        """Apply one revocation cause; the account causes also mark the home for the app's setup."""
        if cause == "member_removed":
            self.remove_member()
            return
        (self.home / "study-review-access-revoked").write_text(cause)
        if cause == "account_disabled":
            self.disable_account()
        elif cause == "learning_policy":
            self.set_learning_policy(LEARNING_POLICY)
        else:
            self.archive_workspace()

    def restore(self, cause):
        """The operator reverses the cause."""
        if cause == "member_removed":
            self.relist_member()
        elif cause == "account_disabled":
            self.disable_account(False)
        elif cause == "learning_policy":
            self.set_learning_policy(None)
        else:
            self.archive_workspace(False)

    def log(self, generation=None):
        return (self.home / f"backend-{generation or self.generation}.log").read_bytes()

    def edit_entry(self):
        connection = sqlite3.connect(self.practice_path, timeout=10)
        try:
            with connection:
                connection.execute(
                    "UPDATE notebook_entries SET explanation='Edited.' WHERE id=?", (self.entry,)
                )
        finally:
            connection.close()


def replace_json(path, value):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value))
    os.chmod(temporary, path.stat().st_mode & 0o777)  # the native readers check a private mode
    os.replace(temporary, path)


# A learning policy the native grant store accepts (`grants.validate_grant`): with it the real
# adapter's `current_account` refuses the adult practice work (`access_denied`; entitlements are
# off). An invalid policy would make the grant unreadable, a transient result, never a denial.
LEARNING_POLICY = {
    "age_band": "13-15",
    "locked_persona": "teacher",
    "allowed_capabilities": ["chat"],
    "default_capability": "chat",
    "allowed_surfaces": ["chat"],
}
REVOCATIONS = ["member_removed", "account_disabled", "learning_policy", "workspace_archived"]


@pytest.fixture
def run():
    harness = Run()
    try:
        harness.start()
        yield harness
    finally:
        harness.close()


def restart(run, cause):
    """Apply a refusal cause to the stopped home, start a new process and let the loop reconcile."""
    if cause in REVOCATIONS:
        run.revoke(cause)
    elif cause == "entry_changed":
        run.edit_entry()
    (run.home / "study-review-crash-cut").unlink()
    run.start(login=cause != "account_disabled")  # a disabled account cannot sign in
    # The link must be older than the reconciler's minimum; age it on the synthetic clock.
    (run.home / "guided-review-clock-advanced").write_text("30")
    wait_until(lambda: run.link()["state"] != "pending", 60, "the loop to settle the link")


def assert_no_revocation_flag(run):
    """The section 9.1 oracle over every incarnation's log: no write after an observed revocation."""
    logs = sorted(run.home.glob("backend-*.log"))
    assert len(logs) == run.generation
    for log in logs:
        assert b"write_after_revocation" not in log.read_bytes(), log.name


def assert_terminal(run):
    assert run.guidance_phase() == "checked"  # tx2 finished the guidance beside the link
    assert_no_revocation_flag(run)


def let_loop_poll(run, incarnation):
    """Wait for the restarted loop's first poll (its incarnation row), then two further periods.

    The loop polls every 2 s (`_POLL_SECONDS`); whatever a regression would write on its first
    polls has been written by then.
    """
    wait_until(
        lambda: len(run.incarnations()) >= incarnation,
        60,
        "the restarted loop to start its incarnation",
    )
    time.sleep(4.5)


def assert_one_event_one_link(run, frozen, receipts, *, late):
    link = run.link()
    assert link["state"] == "recorded" and link["late"] == late
    assert {key: link[key] for key in run.FROZEN} == frozen  # nothing recomputed
    assert link["pending_answer"] is None  # scrubbed by tx2
    assert link["access_checked_at"] is not None  # persisted by the writer before the commit
    if run.removed_at is not None:  # a member removed while the process was dead
        assert link["access_checked_at"] < run.removed_at  # the check came before the revocation
    assert [event["request_id"] for event in run.checks()] == [frozen["native_request_id"]]
    assert len(run.events()) == run.practice_before["review_count"] + 1
    state = run.practice_state()  # the schedule changed exactly once
    assert (state["version"], state["review_count"]) == (
        run.practice_before["version"] + 1,
        run.practice_before["review_count"] + 1,
    )
    assert run.receipts() == receipts  # the original command receipt, untouched
    run.verify()
    assert_terminal(run)


def assert_refused_without_event(run, frozen, refusal):
    link = run.link()
    assert (link["state"], link["refusal"]) == ("refused", refusal)
    assert link["pending_answer"] is None
    assert {key: link[key] for key in run.FROZEN} == frozen
    assert run.checks() == []
    assert len(run.events()) == run.practice_before["review_count"]  # no later write
    state = run.practice_state()
    assert (state["version"], state["review_count"]) == (
        run.practice_before["version"],
        run.practice_before["review_count"],
    )
    run.verify()
    assert_terminal(run)


def assert_replay(run, body):
    """The learner's client retries its original command and meets the true, recovered state."""
    receipt = run.json("GET", f"{REVIEWS}/commands/{body['command_id']}")
    assert receipt["command_id"] == body["command_id"] and receipt["action"] == "guided:check"
    assert receipt["review_id"] == run.review_id and receipt["available"] is True
    replay = run.post_check(body)
    assert replay.status_code == 200 and replay.json()["outcome"]["state"] == "recorded"
    assert len(run.checks()) == 1  # a replay writes nothing


@pytest.mark.parametrize(
    "cause",
    [
        None,
        "member_removed",
        "entry_changed",
        "account_disabled",
        "learning_policy",
        "workspace_archived",
    ],
)
def test_a_process_killed_after_tx1_recovers_the_original_request(run, cause):
    """AC-3P and AC-64 (5): the process dies after tx1 and before the writer takes the key."""
    due = run.prepare()
    body = run.check_body(due["version"])
    assert run.cut("after_tx1", body) == EXIT
    pending = run.link()
    assert pending["state"] == "pending" and pending["pending_answer"] == "B"
    assert run.checks() == []  # no Practice event yet
    frozen, receipts = run.frozen(), run.receipts()
    assert body["command_id"] in {r["command_id"] for r in receipts}  # tx1 committed the receipt
    restart(run, cause)
    if cause is None:
        assert_one_event_one_link(run, frozen, receipts, late=0)
        assert_replay(run, body)
    else:
        # A cut after tx1 with a refusal cause never reaches Practice, however often the loop runs:
        # let it poll again before looking.
        let_loop_poll(run, 2)
        assert run.proc.poll() is None
        assert_refused_without_event(
            run, frozen, "native_conflict" if cause == "entry_changed" else "access_lost"
        )
        if cause in {"account_disabled", "learning_policy", "workspace_archived"}:
            # AC-70: the restarted loop observed the revocation before it refused the link.
            assert b"study_review.revocation_observed" in run.log()


@pytest.mark.parametrize("cut", ["after_tx1", "after_practice"])
def test_canonical_practice_settlement_survives_process_loss(cut):
    run = Run(canonical=True)
    try:
        run.start()
        due = run.prepare()
        body = run.check_body(due["version"])
        assert run.cut(cut, body) == EXIT
        frozen, receipts = run.frozen(), run.receipts()
        assert run.link()["state"] == "pending"
        assert len(run.checks()) == (cut == "after_practice")
        restart(run, None)
        assert_one_event_one_link(run, frozen, receipts, late=0)
        assert_replay(run, body)
    finally:
        run.close()


def test_canonical_offer_admission_replays_after_lost_http_acknowledgement():
    run = Run(canonical=True)
    try:
        run.start()
        path, command = run.offer_command()
        (run.home / "study-review-crash-cut").write_text("after_offer_admission")
        with pytest.raises(httpx.TransportError):
            run.client.post(path, json=command)
        assert run.proc.wait(timeout=30) == EXIT
        run.client.close()
        (receipt,) = run.rows(
            run.ledger_path,
            "SELECT command_id, id, revision FROM study_review_receipts WHERE action='admit'",
        )
        (run.home / "study-review-crash-cut").unlink()
        run.start()
        saved = run.json("POST", path, status=201, json=command)
        assert (receipt["command_id"], saved["id"], saved["revision"]) == (
            command["command_id"],
            receipt["id"],
            receipt["revision"],
        )
        assert (
            run.client.post(path, json={**command, "title": "Conflicting title"}).status_code == 409
        )
        assert run.rows(
            run.ledger_path,
            "SELECT command_id, id, revision FROM study_review_receipts WHERE action='admit'",
        ) == [receipt]
    finally:
        run.close()


@pytest.mark.parametrize(
    "cut, how, cause",
    [
        ("after_practice contend", "exit", None),
        ("after_practice contend hold", "kill", None),
        ("after_practice contend hold", "kill", "member_removed"),
        ("after_practice contend hold", "kill", "entry_changed"),
    ],
    ids=["exit", "sigkill", "sigkill-member_removed", "sigkill-entry_changed"],
)
def test_a_process_killed_after_the_practice_commit_with_a_resolver_blocked_on_the_key(
    run, cut, how, cause
):
    """AC-64 (5): the writer dies under the key after the commit while a resolver waits on it."""
    due = run.prepare()
    body = run.check_body(due["version"])
    code = run.cut(cut, body)
    assert code == (EXIT if how == "exit" else -signal.SIGKILL)
    # The resolver was still blocked on the key when the process died: it never answered.
    assert not (run.home / "study-review-contend-result").exists()
    pending = run.link()
    assert pending["state"] == "pending"  # the resolver blocked on the key settled nothing
    assert len(run.checks()) == 1  # the writer's Practice commit is durable
    assert run.checks()[0]["request_id"] == pending["native_request_id"]
    committed = run.practice_state()
    persisted = pending["access_checked_at"]
    assert persisted is not None  # recorded by the writer before its commit
    frozen, receipts = run.frozen(), run.receipts()
    restart(run, cause)
    link = run.link()
    assert link["access_checked_at"] == persisted  # kept, never overwritten
    assert run.practice_state() == committed  # no second schedule change
    if cause is None:
        assert_one_event_one_link(run, frozen, receipts, late=0)
        assert_replay(run, body)
    else:
        # An event under the key wins over any refusal cause: recorded from the event, late.
        assert_one_event_one_link(run, frozen, receipts, late=1)


def test_a_resolver_whose_key_wait_expires_is_transient_and_the_writer_is_recovered(run):
    """AC-64 (5): `key_wait_seconds = 0`; the resolver gives up (transient) and the process dies."""
    due = run.prepare()
    body = run.check_body(due["version"])
    assert run.cut("after_practice contend-expired", body) == EXIT
    result = json.loads((run.home / "study-review-contend-result").read_text())
    assert result == {"kind": "transient", "reason": "key_wait"}
    assert run.link()["state"] == "pending" and len(run.checks()) == 1
    frozen, receipts = run.frozen(), run.receipts()
    restart(run, None)
    assert_one_event_one_link(run, frozen, receipts, late=0)
    assert_replay(run, body)


def test_a_process_killed_after_tx2_leaves_one_recorded_link_and_one_event(run):
    """AC-3P: the last label; nothing is left to recover and nothing is repeated."""
    due = run.prepare()
    body = run.check_body(due["version"])
    assert run.cut("after_tx2", body) == EXIT
    link = run.link()
    assert (link["state"], link["late"]) == ("recorded", 0)
    frozen, receipts = run.frozen(), run.receipts()
    restart_without_wait(run)
    let_loop_poll(run, 2)
    assert_one_event_one_link(run, frozen, receipts, late=0)
    assert_replay(run, body)


def restart_without_wait(run):
    (run.home / "study-review-crash-cut").unlink()
    run.start()


# -- AC-70 (T19): revocation and recovery across a real process kill, each cause labelled --


@pytest.mark.parametrize("cause", REVOCATIONS)
def test_a_revocation_observed_by_the_live_loop_before_a_kill_after_the_commit_records_late(
    run, cause
):
    """The writer parks after its Practice commit; the cause is applied and the live loop observes
    it; SIGKILL. The restarted loop records the committed event late under the original key: the
    admitted transaction finished, and its persisted witness precedes the observation."""
    due = run.prepare()
    body = run.check_body(due["version"])
    (run.home / "study-review-crash-cut").write_text("after_practice hold")
    poster = threading.Thread(target=run.post_check, args=(body,), daemon=True)
    poster.start()
    wait_until(lambda: (run.home / "study-review-crash-reached").exists(), 60, "the writer to park")
    persisted = run.link()["access_checked_at"]
    assert persisted is not None and len(run.checks()) == 1  # admitted, then committed
    applied = time.time()
    run.revoke(cause)
    wait_until(
        lambda: b"study_review.revocation_observed" in run.log(),
        60,
        "the live loop to observe the revocation",
    )
    run.proc.send_signal(signal.SIGKILL)
    run.proc.wait(60)
    poster.join(30)
    run.client.close()
    assert persisted < applied  # the witness precedes the revocation and its observation
    frozen, receipts = run.frozen(), run.receipts()
    run.removed_at = None  # compared against `applied` above
    (run.home / "study-review-crash-cut").unlink()
    run.start(login=cause != "account_disabled")
    (run.home / "guided-review-clock-advanced").write_text("30")
    wait_until(lambda: run.link()["state"] != "pending", 60, "the loop to settle the link")
    link = run.link()
    assert link["access_checked_at"] == persisted  # kept, never replaced by the reconciliation
    assert_one_event_one_link(run, frozen, receipts, late=1)


@pytest.mark.parametrize("cause", REVOCATIONS)
def test_access_restored_after_a_restart_lets_the_original_write_follow_the_restoration(run, cause):
    """A cut after tx1; the cause is applied while the process is dead; the restarted loop
    observes it (account causes; a profile removal is not an interval after a restart, because
    intervals are in memory and the new process never listed the member), the operator restores
    access and the loop observes the restoration, and only then does the link age past the
    reconciler's minimum. The original request records once, after the restoration.

    This case checks only the order after the restoration: the synthetic clock keeps the link
    younger than the reconciler's minimum while the cause holds, so no write is attempted inside
    the interval and `access_checked_at > restored` follows from that gate. The guarantee that no
    write starts inside an observed interval across a restart is carried by case (1),
    `test_a_process_killed_after_tx1_recovers_the_original_request` (refused, no event), and
    in-process by the AC-68 tests in `test_study_review_native_check.py`."""
    due = run.prepare()
    body = run.check_body(due["version"])
    assert run.cut("after_tx1", body) == EXIT
    frozen, receipts = run.frozen(), run.receipts()
    run.revoke(cause)
    # Keep the pending link younger than the reconciler's minimum until access is restored.
    (run.home / "guided-review-clock-advanced").write_text("-3600")
    (run.home / "study-review-crash-cut").unlink()
    run.start(login=cause != "account_disabled")
    let_loop_poll(run, 2)
    held = run.link()
    assert held["state"] == "pending" and run.checks() == []
    assert held["access_checked_at"] is None  # no witness persisted while the cause held
    if cause != "member_removed":
        assert b"study_review.revocation_observed" in run.log()
    run.restore(cause)
    if cause != "member_removed":
        wait_until(
            lambda: b"study_review.access_restored_observed" in run.log(),
            60,
            "the loop to observe the restoration",
        )
    restored = time.time()
    (run.home / "guided-review-clock-advanced").write_text("30")
    wait_until(lambda: run.link()["state"] != "pending", 60, "the loop to settle the link")
    link = run.link()
    assert link["access_checked_at"] > restored  # the admission follows the restoration
    assert_one_event_one_link(run, frozen, receipts, late=0)
    if cause == "account_disabled":
        run.login()
    assert_replay(run, body)
