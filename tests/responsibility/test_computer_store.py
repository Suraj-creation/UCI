"""Focused transactional tests for the closed N8 computer fixture."""

from concurrent.futures import Future
from contextlib import closing, contextmanager, nullcontext
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import sqlite3
from threading import Event, Thread
from types import SimpleNamespace
from uuid import uuid4

from pydantic import ValidationError
import pytest

from deeptutor.services.responsibility.arbitration import ControlArbiter, ControlBusy
from deeptutor.services.responsibility.computer_models import ComputerEnvelope, ComputerHeartbeat
from deeptutor.services.responsibility.computer_owner import ComputerOwner
from deeptutor.services.responsibility.computer_schema import (
    computer_statements,
    session_control_statements,
)
from deeptutor.services.responsibility.computer_store import ComputerStore
from deeptutor.services.responsibility.effects_accounting import EffectAccounting

PARENT = ("owner", "workspace", str(uuid4()))
OTHER = ("visitor", "workspace", str(uuid4()))
NOW = "2026-11-19T00:00:00Z"
CUTOFF = "2026-11-20T00:00:00Z"
REPORT = b"Reading room: North reading room\nWindow: morning\n"


class Refused(RuntimeError):
    pass


class Owner:
    def __init__(self, db, *, session_control=False):
        self.session_control = session_control
        self.db = db
        self.now = NOW
        self.parents = {
            key: SimpleNamespace(
                scope_version=1, control_version=1, state="waiting", blocker="execution_unavailable"
            )
            for key in (PARENT, OTHER)
        }
        self.db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE responsibilities (
                account_id, workspace_id, responsibility_id,
                PRIMARY KEY(account_id, workspace_id, responsibility_id)
            );
            CREATE TABLE scope_versions (
                account_id, workspace_id, responsibility_id, scope_version,
                PRIMARY KEY(account_id, workspace_id, responsibility_id, scope_version)
            );
            CREATE TABLE accounting_payers (payer_id PRIMARY KEY, slots INTEGER);
            CREATE TABLE accounting_payer_members (payer_id, account_id, PRIMARY KEY(payer_id, account_id));
            INSERT INTO accounting_payers VALUES ('shared', 1);
            INSERT INTO accounting_payer_members VALUES ('shared', 'owner'), ('shared', 'visitor');
        """)
        for key in self.parents:
            self.run("INSERT INTO responsibilities VALUES (?,?,?)", key)
            self.run("INSERT INTO scope_versions VALUES (?,?,?,1),(?,?,?,2)", (*key, *key))
        for sql in computer_statements(session_control=session_control):
            self.run(sql)
        if session_control:
            for sql in session_control_statements():
                self.run(sql)
        # Exercise the real refusal policy against SQLite totals for this record class.
        self.db.executescript("""
            CREATE VIEW effect_combined_parents AS
            SELECT p.*, 30 AS attempts_allowance, 16384 AS checkpoint_bytes_allowance,
              32 AS fixture_units_allowance, 1 AS fixture_units_recovery_reserve,
              count(s.job_id) AS attempts_used, 512*count(s.job_id) AS bytes_consumed,
              0 AS bytes_reserved, 0 AS bytes_unknown, count(s.job_id) AS fixture_consumed,
              0 AS fixture_reserved, 0 AS fixture_unknown, count(s.job_id) AS fixture_forward,
              0 AS fixture_recovery, sum(s.status IN ('reserved','cleanup_required')) AS slots_held,
              0 AS quarantined, 0 AS overrun_count
            FROM responsibilities p LEFT JOIN n8_steps s USING(account_id,workspace_id,responsibility_id)
            GROUP BY p.account_id,p.workspace_id,p.responsibility_id;
            CREATE VIEW effect_combined_payers AS
            SELECT p.payer_id, p.slots AS open_attempts_ceiling, 40 AS fixture_units_ceiling,
              count(s.job_id) AS fixture_consumed, 0 AS fixture_reserved, 0 AS fixture_unknown,
              count(s.job_id) AS fixture_forward, 0 AS fixture_recovery,
              coalesce(sum(s.status IN ('reserved','cleanup_required')),0) AS slots_held,
              0 AS quarantined, 1 AS recovery_reserve
            FROM accounting_payers p LEFT JOIN n8_steps s USING(payer_id) GROUP BY p.payer_id;
        """)
        self.accounting = EffectAccounting(
            run=self.run, insert=None, error=Refused, binding=None, terms=None
        )
        self.store = self.new_store()

    def run(self, sql, args=()):
        return self.db.execute(sql, args).fetchall()

    def new_store(self):
        return ComputerStore(
            run=self.run,
            error=Refused,
            current=lambda *key: (self.parents.get(key), None),
            now=lambda: self.now,
            accounting=self.accounting,
            payer=lambda account: "shared" if account in ("owner", "visitor") else None,
            evaluation_expires_at=CUTOFF,
            session_control=self.session_control,
        )

    @contextmanager
    def transaction(self):
        self.run("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.run("ROLLBACK")
            raise
        else:
            self.run("COMMIT")

    def command(self, operation, key=PARENT, *, session=None, **fields):
        envelope = make_command(operation, **fields)
        with self.transaction():
            return self.store.command(
                key, envelope, session_hash=session, session_expires_at=CUTOFF
            )

    def advance(self, **kwargs):
        with self.transaction():
            return self.store.advance(self.store.active(), **kwargs)

    def settle(self, assignment, *, succeeded=True, cleaned=True, artifact=None, reason=None):
        with self.transaction():
            self.store.settle(
                assignment.job_id,
                cleaned=cleaned,
                succeeded=succeeded,
                artifact=artifact,
                reason=reason,
            )

    def view(self, key=PARENT, *, read_only=False):
        return self.store.view(key, read_only).run


@pytest.fixture
def owner(tmp_path):
    with closing(sqlite3.connect(tmp_path / "n8.sqlite", isolation_level=None)) as db:
        yield Owner(db)


def make_command(operation, *, command_id=None, scope=1, control=1, **fields):
    return ComputerEnvelope.model_validate(
        {
            "command_id": command_id or str(uuid4()),
            "command": {
                "operation": operation,
                "expected_scope_version": scope,
                "expected_control_version": control,
                **fields,
            },
        }
    )


def test_automatic_recipe_and_scoped_artifact(owner):
    assert owner.store.view(PARENT, False).can_start
    started = owner.command("start")
    assert started.run_id == started.command_id
    assert owner.view().stage == "blank"
    assert not owner.store.view(OTHER, False).can_start
    assert owner.advance(fence_only=True) is None

    for action, stage in (("open", "opened"), ("fill", "filled"), ("generate", "generated")):
        before = owner.view().stage
        assignment = owner.advance()
        assert assignment.action == action
        assert assignment.key == PARENT and assignment.run_id == started.run_id
        assert assignment.expires_at.startswith("2026-11-20T00:00:00")
        assert owner.view().in_flight == action and owner.view().stage == before
        assert owner.advance() is None
        if action != "open":
            assert (assignment.draft, assignment.window) == ("North reading room", "morning")
        owner.settle(assignment, artifact=REPORT if action == "generate" else None)
        assert owner.view().stage == stage

    run = owner.view()
    assert not {"job_id", "payer_id"} & run.model_dump().keys()
    assert run.status == "completed" and run.mode == "agent" and run.in_flight is None
    assert [(event.status, event.stage, event.action) for event in run.events] == [
        ("queued", "blank", None),
        ("executing", "blank", "open"),
        ("queued", "opened", "open"),
        ("executing", "opened", "fill"),
        ("queued", "filled", "fill"),
        ("executing", "filled", "generate"),
        ("completed", "generated", "generate"),
    ]
    assert [event.sequence for event in run.events] == list(range(1, run.revision + 1))
    assert run.artifact.model_dump() == {
        "name": "reading-report.txt",
        "sha256": sha256(REPORT).hexdigest(),
        "bytes": len(REPORT),
    }
    assert owner.store.artifact(PARENT, started.run_id) == (REPORT, sha256(REPORT).hexdigest())
    with pytest.raises(Refused, match="not_found"):
        owner.store.artifact(OTHER, started.run_id)
    assert owner.accounting.parent(PARENT)["attempts_used"] == 3
    assert owner.accounting.parent(PARENT)["bytes_consumed"] == 1536
    assert owner.accounting.payer("shared")["fixture_consumed"] == 3
    assert owner.accounting.payer("shared")["slots_held"] == 0
    owner.store.verify()
    owner.command("withdraw", run_id=started.run_id)
    assert owner.view().artifact is None
    with pytest.raises(Refused, match="not_found"):
        owner.store.artifact(PARENT, started.run_id)
    owner.store.verify()


def test_earlier_scope_report_can_be_withdrawn_without_restoring_read_access(owner):
    original = owner.command("start").run_id
    for action in ("open", "fill", "generate"):
        assignment = owner.advance()
        assert assignment.action == action
        owner.settle(assignment, artifact=REPORT if action == "generate" else None)
    owner.parents[PARENT].scope_version = 2
    owner.parents[PARENT].control_version = 2
    replacement = owner.command("start", scope=2, control=2)
    view = owner.store.view(PARENT, False)
    assert view.run.run_id == replacement.run_id
    [previous] = view.previous_reports
    assert previous.run_id == original and not previous.readable
    with pytest.raises(Refused, match="not_found"):
        owner.store.artifact(PARENT, original)
    owner.command("withdraw", scope=2, control=2, run_id=original)
    assert owner.store.view(PARENT, False).previous_reports == ()
    assert owner.run("SELECT body FROM n8_artifacts WHERE run_id=?", (original,)) == [(None,)]


def test_takeover_discards_late_observation_and_owner_can_fill_from_blank(owner):
    started = owner.command("start")
    opened = owner.advance()
    owner.command("takeover", run_id=started.run_id)
    run = owner.view()
    assert (run.status, run.mode, run.stage, run.in_flight) == (
        "stopping",
        "agent",
        "blank",
        "open",
    )
    assert owner.advance() is None
    owner.settle(opened)
    run = owner.view()
    assert (run.status, run.mode, run.stage, run.in_flight) == (
        "owner_control",
        "owner",
        "blank",
        None,
    )
    with pytest.raises(Refused):
        owner.command("generate", run_id=run.run_id, expected_revision=run.revision)
    with pytest.raises(Refused):
        owner.command(
            "fill",
            run_id=run.run_id,
            expected_revision=run.revision - 1,
            draft="South Room 2",
            window="afternoon",
        )
    owner.command(
        "fill",
        run_id=run.run_id,
        expected_revision=run.revision,
        draft="South Room 2",
        window="afternoon",
    )
    filled = owner.advance()
    assert filled.job_id != opened.job_id
    assert (filled.action, filled.draft, filled.window) == ("fill", "South Room 2", "afternoon")
    owner.settle(opened)
    assert owner.view().stage == "blank" and owner.view().in_flight == "fill"
    owner.settle(filled)
    run = owner.view()
    assert (run.status, run.mode, run.stage, run.draft) == (
        "owner_control",
        "owner",
        "filled",
        "South Room 2",
    )
    owner.command("generate", run_id=run.run_id, expected_revision=run.revision)
    generated = owner.advance()
    owner.settle(generated, artifact=REPORT)
    assert owner.view().status == "failed" and owner.view().artifact is None
    owner.store.verify()


def test_cleanup_retry_preserves_slot_and_cancel_wins_over_takeover(owner):
    run_id = owner.command("start").run_id
    assignment = owner.advance()
    owner.command("takeover", run_id=run_id)
    owner.command("cancel", run_id=run_id)
    assert owner.view().status == "stopping"
    owner.settle(assignment, cleaned=False, reason="cleanup_unconfirmed")
    assert owner.view().status == "cleanup_required"
    assert owner.store.active()["job_id"] == assignment.job_id
    assert owner.accounting.payer("shared")["slots_held"] == 1
    owner.settle(assignment)
    assert owner.view().status == "cleanup_required"
    with pytest.raises(Refused):
        owner.command("start", OTHER)
    owner.command("cancel", run_id=run_id)
    assert owner.view().status == "stopping"
    assert owner.advance() is None
    owner.settle(assignment, succeeded=False)
    assert owner.view().status == "cancelled" and owner.view().stage == "blank"
    assert owner.accounting.payer("shared")["slots_held"] == 0
    assert owner.accounting.payer("shared")["fixture_consumed"] == 1
    owner.store.verify()


def test_restart_retains_outstanding_cleanup_and_never_replays(owner):
    owner.command("start")
    assignment = owner.advance()
    owner.store = owner.new_store()
    with owner.transaction():
        owner.store.restart(cleaned=False)
    assert owner.view().status == "cleanup_required"
    assert owner.store.active()["job_id"] == assignment.job_id
    assert owner.advance() is None
    with owner.transaction():
        owner.store.restart(cleaned=True)
    assert owner.view().status == "interrupted"
    assert "unknown" in owner.view().reason
    revision = owner.view().revision
    owner.settle(assignment)
    assert owner.view().revision == revision
    assert owner.store.active() is None

    owner.command("start")
    with owner.transaction():
        owner.store.restart(cleaned=False)
    assert owner.view().status == "interrupted"
    assert owner.view().reason == "owner_restart"
    assert owner.store.active() is None
    owner.store.verify()


def test_restart_preserves_cancelled_disposition_and_original_receipt(owner):
    run = owner.command("start")
    assignment = owner.advance()
    cancel = owner.command("cancel", run_id=run.run_id)
    owner.store = owner.new_store()
    with owner.transaction():
        owner.store.restart(cleaned=False)
    assert owner.view().status == "cleanup_required"
    assert owner.store.active()["job_id"] == assignment.job_id
    assert owner.accounting.payer("shared")["slots_held"] == 1
    assert owner.store.receipt(PARENT, cancel.command_id) == cancel
    with owner.transaction():
        owner.store.restart(cleaned=True)
    assert owner.view().status == "cancelled"
    assert owner.view().stage == "blank"
    assert owner.accounting.payer("shared")["slots_held"] == 0
    assert owner.store.receipt(PARENT, cancel.command_id) == cancel
    owner.store.verify()


def test_known_identity_conflict_keeps_the_slot_and_refuses_name_only_cleanup(owner):
    run = owner.command("start")
    assignment = owner.advance()
    owner.settle(assignment, cleaned=False, reason="job_identity_conflict")
    with pytest.raises(Refused, match="computer_conflict"):
        owner.command("cancel", run_id=run.run_id)
    assert owner.store.active()["job_id"] == assignment.job_id
    assert owner.view().reason == "job_identity_conflict"
    assert owner.accounting.payer("shared")["slots_held"] == 1
    owner.store.verify()


def test_expiry_keeps_collision_evidence_until_the_ledger_accepts_it():
    from concurrent.futures import Future
    from threading import Event

    from deeptutor.services.responsibility.computer_browser import ComputerResult
    from deeptutor.services.responsibility.computer_owner import ComputerOwner

    writes = []

    def restart(**outcome):
        writes.append(outcome)
        if len(writes) == 1:
            raise Refused("rollback")

    result = Future()
    result.set_result(ComputerResult(False, False, None, "job_identity_conflict"))
    task = SimpleNamespace(
        cancelled=Event(), result=result, thread=SimpleNamespace(join=lambda: None)
    )
    runtime = ComputerOwner.__new__(ComputerOwner)
    runtime.owner = SimpleNamespace(
        mode="evaluation", _ledger=SimpleNamespace(computer_restart=restart)
    )
    runtime.task = task
    with pytest.raises(Refused, match="rollback"):
        runtime._expired()
    assert runtime.task is task and task.cancelled.is_set()
    runtime._expired()
    assert runtime.task is None
    assert writes == [{"cleaned": False, "cleanup_reason": "job_identity_conflict"}] * 2


def test_recovery_after_cutoff_discards_the_step_and_records_expiry(owner):
    owner.command("start")
    assignment = owner.advance()
    owner.now = CUTOFF
    with owner.transaction():
        owner.store.restart(cleaned=False)
    assert owner.view().status == "cleanup_required"
    assert owner.store.active()["job_id"] == assignment.job_id
    with owner.transaction():
        owner.store.restart(cleaned=True)
    run = owner.view()
    assert (run.status, run.stage, run.reason) == ("cancelled", "blank", "evaluation_expired")
    assert owner.advance() is None
    assert owner.accounting.payer("shared")["slots_held"] == 0
    owner.store.verify()


def test_parent_control_or_account_denial_fences_without_a_successor(owner):
    run_id = owner.command("start").run_id
    owner.parents[PARENT].control_version = 2
    owner.parents[PARENT].state = "paused"
    assert owner.advance(fence_only=True) is None
    assert owner.view().status == "cancelled"
    with pytest.raises(Refused):
        owner.command("start", control=2)
    owner.parents[PARENT].state = "waiting"
    owner.command("start", control=2)
    assert owner.view().run_id != run_id
    assert owner.advance(denied=True) is None
    assert owner.view().status == "cancelled" and owner.view().reason == "account_access_lost"
    assert owner.accounting.parent(PARENT)["attempts_used"] == 0


def test_parent_fence_participates_in_canonical_transaction(owner):
    run_id = owner.command("start").run_id
    assignment = owner.advance()
    record = owner.parents[PARENT]
    with pytest.raises(RuntimeError, match="rollback"):
        with owner.transaction():
            owner.store.parent_control(PARENT, record, "pause")
            assert owner.view().status == "stopping"
            raise RuntimeError("rollback")
    assert owner.view().status == "executing"
    with owner.transaction():
        owner.store.parent_control(PARENT, record, "pause")
    assert owner.view().reason == "owner_paused"
    owner.settle(assignment)
    assert (owner.view().run_id, owner.view().status, owner.view().stage) == (
        run_id,
        "cancelled",
        "blank",
    )
    owner.store.verify()


def test_takeover_before_reservation_and_verified_owner_report(owner):
    run_id = owner.command("start").run_id
    owner.command("takeover", run_id=run_id)
    run = owner.view()
    assert (run.status, run.mode, run.stage, run.in_flight) == (
        "owner_control",
        "owner",
        "blank",
        None,
    )
    assert owner.advance() is None
    owner.command(
        "fill", run_id=run_id, expected_revision=run.revision, draft="West 42", window="afternoon"
    )
    owner.settle(owner.advance())
    run = owner.view()
    owner.command("generate", run_id=run_id, expected_revision=run.revision)
    report = b"Reading room: West 42\nWindow: afternoon\n"
    owner.settle(owner.advance(), artifact=report)
    assert owner.store.artifact(PARENT, run_id) == (report, sha256(report).hexdigest())
    owner.parents[PARENT].scope_version = 2
    assert owner.view() is None
    with pytest.raises(Refused, match="not_found"):
        owner.store.artifact(PARENT, run_id)
    owner.store.verify()


@pytest.mark.parametrize(
    "reason,expected", (("step_unconfirmed", "step_unconfirmed"), (None, "step_outcome_unknown"))
)
def test_failed_step_preserves_reasons_and_never_replays(owner, reason, expected):
    owner.command("start")
    owner.settle(owner.advance(), succeeded=False, reason=reason)
    assert owner.view().reason == expected
    assert owner.view().status == "failed"
    assert owner.advance() is None
    assert owner.accounting.parent(PARENT)["attempts_used"] == 1


def test_receipts_and_limits_are_scoped_and_replay_safe(owner):
    envelope = make_command("start")
    with owner.transaction():
        receipt = owner.store.command(PARENT, envelope)
    assert not receipt.duplicate
    assert owner.store.receipt(PARENT, envelope.command_id) == receipt
    assert owner.store.original(PARENT, envelope).duplicate
    assert owner.store.receipt(OTHER, envelope.command_id) is None
    with pytest.raises(Refused, match="command_conflict"):
        owner.store.original(
            PARENT, make_command("start", command_id=envelope.command_id, control=2)
        )
    assert not owner.store.view(PARENT, True).can_start
    owner.command("cancel", run_id=receipt.run_id)
    for _ in range(2):
        owner.command("cancel", run_id=owner.command("start").run_id)
    assert not owner.store.view(PARENT, False).can_start
    with pytest.raises(Refused):
        owner.command("start")
    owner.store.verify()


def test_expiry_hides_report_and_confirmed_inputs_in_inspection(owner):
    run_id = owner.command("start").run_id
    owner.settle(owner.advance())
    owner.settle(owner.advance())
    owner.settle(owner.advance(), artifact=REPORT)
    owner.now = CUTOFF
    run = owner.view(read_only=True)
    assert (
        run.status == "completed"
        and run.artifact is None
        and run.draft is None
        and run.window is None
    )
    with pytest.raises(Refused, match="not_found"):
        owner.store.artifact(PARENT, run_id)
    with pytest.raises(Refused, match="evaluation_expired"):
        owner.command("start")
    owner.store.verify()


def test_expiry_fences_already_reserved_report(owner):
    owner.command("start")
    owner.settle(owner.advance())
    owner.settle(owner.advance())
    generated = owner.advance()
    owner.now = CUTOFF
    with owner.transaction():
        owner.store.settle(
            generated.job_id, cleaned=True, succeeded=True, artifact=REPORT, reason=None
        )
    run = owner.view()
    assert (run.status, run.stage, run.reason) == ("cancelled", "filled", "evaluation_expired")
    assert run.artifact is None
    assert owner.accounting.payer("shared")["slots_held"] == 0
    owner.store.verify()


@pytest.mark.parametrize("draft", ("", " X", "X ", "x\ny", "café", "a/b", "A" * 81))
def test_fill_rejects_drafts_outside_closed_fixture(draft):
    with pytest.raises(ValidationError):
        make_command(
            "fill", run_id=str(uuid4()), expected_revision=1, draft=draft, window="morning"
        )


@pytest.fixture
def control_owner(tmp_path):
    with closing(sqlite3.connect(tmp_path / "controlled.sqlite", isolation_level=None)) as db:
        yield Owner(db, session_control=True)


def test_session_handoff_only_after_stop_and_only_from_original_controller(control_owner):
    owner = control_owner
    laptop, phone = "a" * 64, "b" * 64
    run_id = owner.command("start").run_id
    old = owner.advance()
    claim = owner.command("takeover", run_id=run_id, expected_revision=2, session=laptop)
    assert owner.view().status == "stopping"
    assert (
        owner.store.view(PARENT, False, requires=(), session_hash=laptop).session_control.role
        == "watch"
    )
    assert owner.advance() is None
    owner.settle(old)
    view = owner.store.view(PARENT, False, requires=(), session_hash=laptop)
    assert view.session_control.interval_id == claim.command_id
    assert (
        owner.store.view(PARENT, False, requires=(), session_hash=phone).session_control.interval_id
        is None
    )
    heartbeat = ComputerHeartbeat(run_id=run_id, interval_id=claim.command_id)
    for op in ("fill", "handback"):
        payload = dict(draft="Reading practice", window="afternoon") if op == "fill" else {}
        with pytest.raises(Refused, match="computer_conflict"):
            owner.command(
                op, session=phone, run_id=run_id, expected_revision=owner.view().revision, **payload
            )
    with pytest.raises(Refused, match="computer_conflict"):
        owner.store.heartbeat(PARENT, heartbeat, phone)
    owner.store.heartbeat(PARENT, heartbeat, laptop)
    owner.command(
        "fill",
        run_id=run_id,
        expected_revision=owner.view().revision,
        session=laptop,
        draft="Reading practice",
        window="afternoon",
    )
    owner.settle(owner.advance())
    saved = owner.view().revision
    assert owner.advance() is None
    receipt = owner.command("handback", run_id=run_id, expected_revision=saved, session=laptop)
    assert owner.store.receipt(PARENT, receipt.command_id).operation == "handback"
    with pytest.raises(Refused, match="computer_conflict"):
        owner.store.heartbeat(PARENT, heartbeat, laptop)
    with pytest.raises(Refused, match="computer_conflict"):
        owner.command("takeover", run_id=run_id, expected_revision=saved, session=laptop)
    next_job = owner.advance()
    assert next_job.action == "generate" and next_job.job_id != old.job_id
    report = b"Reading room: Reading practice\nWindow: afternoon\n"
    owner.settle(next_job, artifact=report)
    assert owner.store.artifact(PARENT, run_id) == (report, sha256(report).hexdigest())
    owner.new_store().verify()


def test_lost_controller_cannot_renew_or_resume(control_owner):
    owner = control_owner
    laptop = "c" * 64
    run_id = owner.command("start").run_id
    claim = owner.command("takeover", run_id=run_id, expected_revision=1, session=laptop)
    assert datetime.fromisoformat(owner.store.active()["controller_contact_until"]) == (
        datetime.fromisoformat(NOW) + timedelta(seconds=15)
    )
    owner.now = "2026-11-19T00:00:16Z"
    heartbeat = ComputerHeartbeat(run_id=run_id, interval_id=claim.command_id)
    with pytest.raises(Refused, match="computer_conflict"):
        owner.store.heartbeat(PARENT, heartbeat, laptop)
    assert owner.advance() is None
    assert owner.view().status == "cancelled"
    assert owner.view().reason == "controller_contact_lost"
    assert owner.store.receipt(PARENT, claim.command_id).run_id == run_id
    owner.new_store().verify()


def test_running_controller_uses_read_only_ticks_until_contact_ends(monkeypatch):
    from deeptutor.services.responsibility import computer_owner

    now = datetime.now(UTC)
    active = {
        "job_id": "one",
        "status": "executing",
        "mode": "owner",
        "key": PARENT,
        "expires_at": (now + timedelta(minutes=1)).isoformat(),
        "controller_contact_until": (now + timedelta(seconds=15)).isoformat(),
    }
    qualified = []
    profile = SimpleNamespace(authority="current", read_only=lambda _: False)
    monkeypatch.setattr(computer_owner, "qualify_storage", lambda _: qualified.append(True))
    monkeypatch.setattr(computer_owner, "read_profile", lambda _: (profile, None))
    holder = SimpleNamespace(job_id="one", result=Future(), cancelled=Event())
    ledger = SimpleNamespace(
        computer_active=lambda: active,
        computer_advance=lambda *_args, **_kwargs: None,
    )
    owner = ComputerOwner.__new__(ComputerOwner)
    owner.owner = SimpleNamespace(
        _closing=False,
        _terminal=False,
        _ledger=ledger,
        _ledger_context=nullcontext,
        _home=None,
        profile=profile,
        mode="evaluation",
        _check_registration=lambda _: None,
        _with_account=lambda _key, drive: drive(False),
    )
    owner.runtime = SimpleNamespace(available=True)
    owner.session_control, owner.task, owner.next_tick = True, holder, 0
    owner.fence_if_needed = holder.cancelled.set

    owner.tick()
    assert not qualified and not holder.cancelled.is_set()

    active["controller_contact_until"] = now.isoformat()
    owner.next_tick = 0
    owner.tick()
    assert qualified == [True] and holder.cancelled.is_set()


def test_timed_authority_waiter_refuses_a_held_lock_and_proceeds_after_release():
    arbiter = ControlArbiter()
    timed_out, acquired = Event(), Event()

    def wait_for_turn():
        try:
            with arbiter.source_update(timeout=0.05):
                return
        except ControlBusy:
            timed_out.set()
        with arbiter.source_update(timeout=1):
            acquired.set()

    holder = Thread(target=wait_for_turn)
    with arbiter.source_update():
        holder.start()
        assert timed_out.wait(1)
        assert not acquired.is_set()
    holder.join(timeout=2)
    assert acquired.is_set()


def test_contact_renewal_never_outlives_original_login(control_owner):
    owner = control_owner
    laptop = "9" * 64
    run_id = owner.command("start").run_id
    with owner.transaction():
        claim = owner.store.command(
            PARENT,
            make_command("takeover", run_id=run_id, expected_revision=1),
            session_hash=laptop,
            session_expires_at="2026-11-19T00:00:03Z",
        )
    owner.now = "2026-11-19T00:00:02Z"
    owner.store.heartbeat(
        PARENT, ComputerHeartbeat(run_id=run_id, interval_id=claim.command_id), laptop
    )
    owner.now = "2026-11-19T00:00:03Z"
    assert owner.advance() is None
    assert owner.view().reason == "controller_contact_lost"
