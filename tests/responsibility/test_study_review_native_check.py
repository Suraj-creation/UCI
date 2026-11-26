"""Native check: the Practice port (T6) and the service loop around it (T7).

The port tests run against a real temporary Practice database and a real temporary ledger; the
coordination tests (AC-64, AC-67) pause the foreground writer with the port's test hooks and
never sleep. The router tests of the same file (T8) are added by a later batch.
"""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import logging
import sqlite3
import threading
from types import SimpleNamespace

import pytest

from deeptutor.app.study_review import PilotUnavailable, StudyReviewService
from deeptutor.app.study_review_checks import (
    CheckOp,
    NativeResult,
    NativeUnavailable,
    PracticeCheckPort,
)
from deeptutor.app.study_review_learning_source import resolve_learning_review_source
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.path_service import get_path_service
from deeptutor.services.practice.storage import PracticeStore, ReviewConflict
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.study_review_checks import (
    native_request_id,
    objective_rating,
    origin_record,
)
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
from deeptutor.services.session import get_sqlite_session_store
from deeptutor.services.workspace.context import workspace_context
from tests.responsibility.test_study_review_notices import (
    DELAY,
    MONDAY_1920,
    link,
    notice,
    publish,
    schedule,
    table,
)
from tests.services.workspace.test_data_scope import account as account  # noqa: F401

pytestmark = pytest.mark.asyncio

OWNER = "scope-test"
REVIEW = "7c1e" + "0" * 28
WAIT = 10  # seconds a test waits on an event before it fails (never a sleep)


class SimulatedCrash(BaseException):
    """The process dies here: nothing after this point runs."""


class _Access:
    """Token-free scope like the native adapter: enters the member's workspace context.

    `deny` makes every authority scope raise it; the bookkeeping scope (content-free reads of
    the owner's own store) still opens, as the container's does, unless `gone` is set.
    """

    def __init__(self):
        self.deny: str | None = None
        self.gone = False
        self.calls: list[tuple[str, str, bool]] = []
        self.bookkeeping_calls: list[tuple[str, str]] = []

    def enabled(self):
        return True

    @contextmanager
    def current_account(self, owner, workspace, *, write):
        self.calls.append((owner, workspace, write))
        if self.deny:
            raise AccessError(self.deny)
        with workspace_context(workspace):
            yield SimpleNamespace(archived=False)

    @contextmanager
    def bookkeeping_account(self, owner, workspace, *, write=False):
        self.bookkeeping_calls.append((owner, workspace))
        if self.gone:
            raise AccessError("access_denied")
        with workspace_context(workspace):
            yield SimpleNamespace(archived=False)

    @contextmanager
    def current(self, proof, *, write):
        if self.deny:
            raise AccessError(self.deny)
        with workspace_context(proof.workspace_id):
            yield SimpleNamespace(archived=False)


@pytest.fixture
def port_env(account, tmp_path):  # noqa: F811
    workspace = account.create_workspace("Biology")["workspace_id"]
    access = _Access()
    member = {"state": True}
    clock = SimpleNamespace(now=MONDAY_1920)
    ledger = StudyReviewLedger(tmp_path / "ledger.sqlite3", clock=lambda: clock.now)
    port = PracticeCheckPort(access, lambda owner, ws: member["state"], clock=lambda: 1000.0)
    return SimpleNamespace(
        workspace=workspace,
        access=access,
        member=member,
        port=port,
        clock=clock,
        ledger=ledger,
        scope=(OWNER, workspace),
        tmp_path=tmp_path,
    )


async def _seed(env, **changes):
    """One Practice entry in the workspace and the pin a review of it would hold."""
    item = {
        "question_id": "q1",
        "question": "Which gas is released?",
        "options": {"A": "Nitrogen", "B": "Oxygen", "C": "Neon", "D": "Argon"},
        "question_type": "single_choice",
        "correct_answer": "B",
        "explanation": "Water splitting releases oxygen.",
        "user_answer": "A",
        "result": "incorrect",
        "is_correct": False,
        **changes,
    }
    with workspace_context(env.workspace):
        sessions = get_sqlite_session_store()
        session_id = (await sessions.create_session(title="Practice notes"))["id"]
        await sessions.upsert_notebook_entries(session_id, [item])
        entry = await sessions.find_notebook_entry(session_id, item["question_id"])
        pin = {
            "kind": "practice",
            "resource_id": "",
            "item_id": str(entry["id"]),
            "evidence_id": "",
        }
        pin["digest"] = (await resolve_learning_review_source(env.workspace, pin))["digest"]
        return entry["id"], pin, sessions


def _store(env) -> PracticeStore:
    with workspace_context(env.workspace):
        return PracticeStore(get_path_service().get_chat_history_db())


def _events(env, entry_id):
    store = _store(env)
    with store.connect() as conn:
        return conn.execute(
            "SELECT request_id FROM practice_review_events WHERE entry_id=?", (entry_id,)
        ).fetchall()


async def _due_check(env, *, answer="B", correct=True, prose=None, **seed_changes):
    """A practice-bound review whose check is due and submitted (tx1): a pending link.

    `prose` is the learner's rating for a prose entry (the link then exists after `rate`).
    """
    entry_id, pin, sessions = await _seed(env, **seed_changes)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin)
    scheduled = schedule(env.ledger, rid, scope=env.scope)
    env.clock.now += DELAY
    if prose is None:
        frozen = env.ledger.submit_check(
            *env.scope,
            rid,
            1,
            scheduled["version"],
            command_id=f"cmd-{rid}",
            answer=answer,
            entry_id=entry_id,
            entry_version=0,
            correct=correct,
        )
    else:
        submitted = env.ledger.guided_action(
            *env.scope,
            rid,
            1,
            scheduled["version"],
            "check",
            answer=answer,
            binding="practice",
            pilot_ends_at=4_000_000_000.0,
            due_notices="visible",
        )
        frozen = env.ledger.rate(
            *env.scope,
            rid,
            1,
            submitted["version"],
            command_id=f"rate-{rid}",
            rating=prose,
            entry_id=entry_id,
            entry_version=0,
        )
    op = CheckOp.from_frozen(frozen, owner_id=OWNER, review_id=rid, revision=1)
    return SimpleNamespace(
        rid=rid,
        entry_id=entry_id,
        pin=pin,
        sessions=sessions,
        frozen=frozen,
        scheduled=scheduled,
        op=op,
        key=frozen["native_request_id"],
    )


def _link(env, check):
    return link(env.ledger, check.rid)


def _record(env, check, port=None):
    return (port or env.port).record(env.workspace, check.pin, check.op, env.ledger)


def _crash_at(owner, label):
    """Make the owner's `_crash` hook raise `SimulatedCrash` at one label."""

    def hook(seen):
        if seen == label:
            raise SimulatedCrash(label)

    owner._crash = hook


def _unlink_crash(port):
    port._crash = lambda label: None


async def test_port_bind_reason_names_bound_unreadable_and_withdrawn_entries(port_env):
    env = port_env
    entry_id, pin, sessions = await _seed(env)
    with workspace_context(env.workspace):
        assert await env.port.bind_reason(env.workspace, pin) == "bound"
        assert await env.port.bindable(env.workspace, pin) is True
        assert (
            await env.port.bind_reason(env.workspace, {**pin, "kind": "mastery"}) == "not_practice"
        )
        assert await env.port.bind_reason(env.workspace, {**pin, "item_id": "x1"}) == "not_practice"
        assert await env.port.bind_reason(env.workspace, {**pin, "digest": "0" * 64}) == "withdrawn"
        assert await env.port.bind_reason(env.workspace, {**pin, "item_id": "999"}) == "withdrawn"
        assert await env.port.bind_reason("other-workspace", pin) == "entry_unreadable"
        with sessions._connect() as connection:
            connection.execute(
                "UPDATE notebook_entries SET result='voided' WHERE id=?", (entry_id,)
            )
        assert await env.port.bindable(env.workspace, pin) is False
        assert await env.port.bind_reason(env.workspace, pin) == "withdrawn"


async def test_port_check_item_reads_an_objective_and_a_prose_entry_without_writing(port_env):
    env = port_env
    entry_id, pin, _ = await _seed(env)
    prose_id, prose_pin, _ = await _seed(
        env,
        question_id="q2",
        question="Explain photosynthesis.",
        question_type="short_answer",
        options={},
        correct_answer="Light becomes chemical energy.",
    )
    multi_id, multi_pin, _ = await _seed(
        env, question_id="q3", question_type="multi_choice", correct_answer="A,B"
    )
    with workspace_context(env.workspace):
        item = await env.port.check_item(env.workspace, pin)
        assert (item.kind, item.multi, item.version) == ("objective", False, 0)
        assert item.options == {"A": "Nitrogen", "B": "Oxygen", "C": "Neon", "D": "Argon"}
        assert item.grade("B") is True and item.grade("A") is False and item.grade("") is False
        prose = await env.port.check_item(env.workspace, prose_pin)
        assert (prose.kind, prose.options, prose.grade("anything")) == ("prose", None, None)
        multi = await env.port.check_item(env.workspace, multi_pin)
        assert multi.kind == "objective" and multi.multi is True
        assert multi.grade("A,B") is True and multi.grade("A") is False
        assert item.correct_answer == "B" and item.explanation.startswith("Water")
    assert _events(env, entry_id) == [] and _events(env, prose_id) == []
    assert _store(env).state(entry_id)["review_count"] == 0


async def test_port_check_item_maps_withdrawn_foreign_and_unreadable_sources(port_env):
    env = port_env
    entry_id, pin, sessions = await _seed(env)
    with workspace_context(env.workspace):
        with pytest.raises(StudySourceUnavailable) as gone:
            await env.port.check_item(env.workspace, {**pin, "item_id": "999"})
        assert gone.value.code == "withdrawn"
        with pytest.raises(StudySourceUnavailable):
            await env.port.check_item(env.workspace, {**pin, "item_id": "not-a-number"})
        with sessions._connect() as connection:
            connection.execute(
                "UPDATE notebook_entries SET result='voided' WHERE id=?", (entry_id,)
            )
        with pytest.raises(StudySourceUnavailable) as voided:
            await env.port.check_item(env.workspace, pin)
        assert voided.value.code == "withdrawn"
        # A scope that is not the requested workspace, or a Practice file that cannot be
        # opened, is "unreadable": the caller answers 503 and nothing is written.
        with pytest.raises(NativeUnavailable):
            await env.port.check_item("other-workspace", pin)
        get_path_service().get_chat_history_db().unlink()
        with pytest.raises(NativeUnavailable):
            await env.port.check_item(env.workspace, pin)


async def test_port_native_since_ignores_its_own_check_and_counts_another_revision(port_env):
    env = port_env
    entry_id, pin, _ = await _seed(env)
    store = _store(env)
    own = origin_record(REVIEW, 1, 43500.0, False)
    other = origin_record("a" * 32, 1, 43500.0, False)
    store.review(entry_id, "k1", 0, "good", "B", now=2000.0, origin=own)
    with workspace_context(env.workspace):
        exclude = (REVIEW, 1)
        assert await env.port.native_since(env.workspace, entry_id, 0.0, exclude=exclude) is None
        store.review(entry_id, "k2", 1, "good", "B", now=3000.0, origin=other)
        assert await env.port.native_since(env.workspace, entry_id, 0.0, exclude=exclude) == 3000.0
        store.review(entry_id, "k3", 2, "good", "B", now=4000.0)
        assert (
            await env.port.native_since(env.workspace, entry_id, 3500.0, exclude=exclude) == 4000.0
        )
        assert await env.port.native_since(env.workspace, entry_id, 4000.0, exclude=exclude) is None


async def test_port_records_an_objective_check_once_commits_tx2_and_replays_it(port_env):
    env = port_env
    check = await _due_check(env)
    first = await _record(env, check)
    assert (first.kind, first.rating, first.correct, first.late, first.replayed) == (
        "recorded",
        "good",
        True,
        False,
        False,
    )
    assert first.native_due_at is not None and first.link["state"] == "recorded"
    row = _link(env, check)  # tx2 ran in the same closure, before the key was released
    assert (row["state"], row["late"], row["access_checked_at"], row["pending_answer"]) == (
        "recorded",
        0,
        1000.0,
        None,
    )
    guidance = table(env.ledger, "SELECT phase FROM study_review_guidance WHERE id=?", check.rid)
    assert guidance == [{"phase": "checked"}]
    replay = await _record(env, check)
    assert (replay.kind, replay.replayed, replay.rating) == ("recorded", True, "good")
    assert replay.native_due_at == first.native_due_at
    assert len(_events(env, check.entry_id)) == 1
    event = _store(env).read_event(check.key)
    assert event["outcome"]["origin"] == check.op.origin and event["answer"] == "B"
    assert env.access.calls[0] == (OWNER, env.workspace, True)
    assert env.port.key_count() == 0  # the reference-counted key entry is gone


async def test_port_a_wrong_answer_is_recorded_again_with_the_short_relearning_step(port_env):
    env = port_env
    check = await _due_check(env, answer="A", correct=False)
    result = await _record(env, check)
    assert (result.kind, result.rating, result.correct) == ("recorded", "again", False)
    assert 500 < result.native_due_at - _store(env).read_event(check.key)["reviewed_at"] < 700


async def test_port_a_prose_check_is_recorded_as_a_self_report_without_a_grade(port_env):
    env = port_env
    check = await _due_check(
        env,
        answer="It absorbs light",
        prose="hard",
        question_type="short_answer",
        options={},
        correct_answer="Chlorophyll.",
    )
    result = await _record(env, check)
    assert (result.kind, result.rating, result.correct) == ("recorded", "hard", None)
    assert _store(env).read_event(check.key)["outcome"]["self_report"] is True
    assert _link(env, check)["self_report"] == 1


async def test_port_a_native_review_before_the_check_uses_the_current_version(port_env):
    env = port_env
    check = await _due_check(env)
    store = _store(env)
    store.review(check.entry_id, "native-1", 0, "good", "B")
    store.review(check.entry_id, "native-2", 1, "good", "B")
    result = await _record(env, check)
    assert (result.kind, result.attempts) == ("recorded", 1)
    assert store.state(check.entry_id)["version"] == 3
    assert len(_events(env, check.entry_id)) == 3


async def test_port_a_version_race_without_an_event_rereads_and_retries_twice(
    port_env, monkeypatch
):
    env = port_env
    check = await _due_check(env)
    real = PracticeStore.review
    attempts = []

    def raced(self, entry, request_id, version, *args, **kwargs):
        attempts.append(version)
        if len(attempts) < 3:
            raise ReviewConflict("changed in another tab")
        return real(self, entry, request_id, version, *args, **kwargs)

    monkeypatch.setattr(PracticeStore, "review", raced)
    result = await _record(env, check)
    assert (result.kind, result.attempts) == ("recorded", 3) and len(attempts) == 3
    # A third conflict leaves the link pending for the loop.
    second = await _due_check(env, question_id="q2")
    monkeypatch.setattr(
        PracticeStore, "review", lambda *a, **k: (_ for _ in ()).throw(ReviewConflict("again"))
    )
    stuck = await _record(env, second)
    assert (stuck.kind, stuck.reason, stuck.attempts) == ("transient", "version_race", 3)
    assert _link(env, second)["state"] == "pending" and not _events(env, second.entry_id)


@pytest.mark.parametrize("error", [LookupError("gone"), ValueError("disagrees")])
async def test_port_lookup_and_value_errors_refuse_native_conflict_when_no_event_exists(
    port_env, monkeypatch, error
):
    env = port_env
    check = await _due_check(env)

    def failing(*args, **kwargs):
        raise error

    monkeypatch.setattr(PracticeStore, "review", failing)
    result = await _record(env, check)
    assert (result.kind, result.refusal, result.late) == ("refused", "native_conflict", False)
    assert _events(env, check.entry_id) == []
    row = _link(env, check)
    assert (row["state"], row["refusal"], row["pending_answer"]) == (
        "refused",
        "native_conflict",
        None,
    )


@pytest.mark.parametrize("error", [sqlite3.OperationalError("database is locked"), OSError("io")])
async def test_port_sqlite_and_io_errors_are_transient_and_write_nothing(
    port_env, monkeypatch, error
):
    env = port_env
    check = await _due_check(env)

    def failing(*args, **kwargs):
        raise error

    monkeypatch.setattr(PracticeStore, "review", failing)
    result = await _record(env, check)
    assert (result.kind, result.reason) == ("transient", "practice")
    assert _events(env, check.entry_id) == [] and _link(env, check)["state"] == "pending"


async def test_port_a_changed_entry_before_the_write_refuses_native_conflict(port_env):
    env = port_env
    check = await _due_check(env)
    with check.sessions._connect() as connection:
        connection.execute(
            "UPDATE notebook_entries SET correct_answer='A' WHERE id=?", (check.entry_id,)
        )
    result = await _record(env, check)
    assert (result.kind, result.refusal) == ("refused", "native_conflict")
    assert _events(env, check.entry_id) == []
    # A deleted entry reads as withdrawn: the same refusal, never a Practice write.
    other = await _due_check(env, question_id="q2")
    with other.sessions._connect() as connection:
        connection.execute("DELETE FROM notebook_entries WHERE id=?", (other.entry_id,))
    gone = await _record(env, other)
    assert (gone.kind, gone.refusal) == ("refused", "native_conflict")
    assert _link(env, other)["state"] == "refused"


async def test_port_an_event_under_the_key_wins_over_a_content_change_and_is_recorded_late(
    port_env,
):
    """AC-51 (c) at the port: the event exists, the link is pending, the entry then changes."""
    env = port_env
    check = await _due_check(env)
    _crash_at(env.port, "after_practice")
    with pytest.raises(SimulatedCrash):
        await _record(env, check)
    _unlink_crash(env.port)
    assert _link(env, check)["state"] == "pending" and len(_events(env, check.entry_id)) == 1
    persisted = _link(env, check)["access_checked_at"]
    with check.sessions._connect() as connection:
        connection.execute(
            "UPDATE notebook_entries SET explanation='Edited.' WHERE id=?", (check.entry_id,)
        )
    late = await _record(env, check)
    assert (late.kind, late.late, late.rating, late.correct) == ("recorded", True, "good", True)
    assert late.integrity is None and late.native_due_at is not None
    row = _link(env, check)
    assert (row["state"], row["late"], row["access_checked_at"]) == ("recorded", 1, persisted)
    assert len(_events(env, check.entry_id)) == 1


async def test_port_a_member_removed_after_the_write_is_recorded_late_never_refused(port_env):
    env = port_env
    check = await _due_check(env)
    _crash_at(env.port, "after_practice")
    with pytest.raises(SimulatedCrash):
        await _record(env, check)
    _unlink_crash(env.port)
    env.member["state"] = False
    late = await _record(env, check)
    assert (late.kind, late.late, late.refusal) == ("recorded", True, None)
    assert _link(env, check)["state"] == "recorded" and len(_events(env, check.entry_id)) == 1


async def test_port_a_removed_member_with_no_event_is_refused_access_lost_without_a_write(
    port_env,
):
    env = port_env
    check = await _due_check(env)
    env.member["state"] = None  # paused or unreadable pilot file: the write waits
    waiting = await _record(env, check)
    assert (waiting.kind, waiting.reason) == ("transient", "pilot_unavailable")
    assert _link(env, check)["state"] == "pending"
    env.member["state"] = False
    refused = await _record(env, check)
    assert (refused.kind, refused.refusal) == ("refused", "access_lost")
    row = _link(env, check)
    assert (row["state"], row["refusal"], row["access_checked_at"]) == (
        "refused",
        "access_lost",
        None,
    )
    assert _events(env, check.entry_id) == []


async def test_port_a_definite_account_denial_refuses_and_a_transient_one_waits(port_env):
    env = port_env
    check = await _due_check(env)
    for code in ("native_source_unavailable", "workspace_unavailable"):
        env.access.deny = code
        waiting = await _record(env, check)
        assert (waiting.kind, waiting.reason) == ("transient", code)
    assert _link(env, check)["state"] == "pending"
    env.access.deny = "access_denied"
    denied = await _record(env, check)
    assert (denied.kind, denied.refusal) == ("refused", "access_lost")
    assert _events(env, check.entry_id) == []
    assert env.access.bookkeeping_calls  # the event was looked for before the refusal


async def test_port_a_payload_mismatch_under_the_key_is_recorded_late_and_logged_as_integrity(
    port_env, caplog
):
    env = port_env
    check = await _due_check(env)
    # An event already exists under the key with a different origin: cannot happen with a
    # frozen payload, but if it does the link follows the event.
    _store(env).review(
        check.entry_id,
        check.key,
        0,
        "good",
        "B",
        origin=origin_record(REVIEW, 1, 99999.0, False),
    )
    with caplog.at_level(logging.ERROR):
        result = await _record(env, check)
    assert (result.kind, result.late, result.integrity) == ("recorded", True, "payload_mismatch")
    assert len(_events(env, check.entry_id)) == 1
    logged = [
        r for r in caplog.records if getattr(r, "event", "") == "study_review.native_integrity"
    ]
    assert logged and logged[0].kind == "payload_mismatch"
    assert logged[0].native_request_id == check.key


async def test_port_a_late_rating_that_differs_from_the_frozen_one_is_logged_as_integrity(
    port_env, caplog
):
    """B3 open issue: a late link takes the event's rating; a different one is an integrity event."""
    env = port_env
    check = await _due_check(env)
    _store(env).review(
        check.entry_id, check.key, 0, "again", "B", origin=check.op.origin
    )  # same origin, but the event holds `again` where the frozen rating is `good`
    with caplog.at_level(logging.ERROR):
        result = await _record(env, check)
    assert (result.kind, result.late, result.rating, result.integrity) == (
        "recorded",
        True,
        "again",
        "payload_mismatch",
    )
    assert any(getattr(r, "event", "") == "study_review.native_integrity" for r in caplog.records)
    assert _link(env, check)["rating"] == "again"


async def test_port_a_malformed_event_under_the_key_is_never_recorded(port_env, caplog):
    env = port_env
    check = await _due_check(env)
    _store(env).review(check.entry_id, check.key, 0, "good", "B", origin=check.op.origin)
    with _store(env).connect() as conn:
        conn.execute(
            "UPDATE practice_review_events SET outcome_json=? WHERE request_id=?",
            (json.dumps({"due_at": "soon", "correct": True}), check.key),
        )
    with caplog.at_level(logging.ERROR):
        result = await _record(env, check)
    assert (result.kind, result.reason) == ("transient", "malformed_event")
    assert _link(env, check)["state"] == "pending"


async def test_port_a_ledger_failure_in_tx2_leaves_the_link_pending_behind_its_event(
    port_env, monkeypatch
):
    env = port_env
    check = await _due_check(env)
    real = env.ledger.record_outcome

    def broken(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(env.ledger, "record_outcome", broken)
    stuck = await _record(env, check)
    assert (stuck.kind, stuck.reason) == ("transient", "ledger")
    assert _link(env, check)["state"] == "pending" and len(_events(env, check.entry_id)) == 1
    persisted = _link(env, check)["access_checked_at"]
    monkeypatch.setattr(env.ledger, "record_outcome", real)
    healed = await _record(env, check)  # replays the committed event; no second write
    assert (healed.kind, healed.late, healed.replayed) == ("recorded", False, True)
    row = _link(env, check)
    assert (row["state"], row["late"], row["access_checked_at"]) == ("recorded", 0, persisted)
    assert len(_events(env, check.entry_id)) == 1


async def test_port_the_foreground_and_the_reconciler_race_makes_one_event(port_env):
    """AC-56: both resolvers released together; the key serialises them."""
    env = port_env
    check = await _due_check(env)
    pause = _Pause()
    env.port.before_practice_commit = pause.hook
    waiting = _count_waiters(env.port, 1)
    pending = [asyncio.create_task(_record(env, check)) for _ in range(2)]
    await _wait(pause.reached)
    await _wait(waiting)  # one resolver holds the key, the other is blocked behind it
    pause.release.set()
    first, second = await asyncio.gather(*pending)
    assert [first.kind, second.kind] == ["recorded", "recorded"]
    assert (first.rating, first.correct, first.native_due_at) == (
        second.rating,
        second.correct,
        second.native_due_at,
    )
    assert not first.late and not second.late
    assert sorted([first.replayed, second.replayed]) == [False, True]
    assert len(_events(env, check.entry_id)) == 1
    assert _link(env, check)["state"] == "recorded" and env.port.key_count() == 0


async def test_port_read_event_validates_the_event_and_never_reads_an_unreadable_store_as_none(
    port_env,
):
    env = port_env
    check = await _due_check(env)
    assert env.port.read_event(OWNER, env.workspace, check.key) is None
    await _record(env, check)
    event = env.port.read_event(OWNER, env.workspace, check.key)
    view = env.port.event_view(event, self_report=False)
    assert view["rating"] == "good" and view["correct"] is True and view["native_due_at"] > 0
    for malformed in (
        {**event, "rating": "perfect"},
        {**event, "outcome": {"due_at": float("nan"), "correct": True}},
        {**event, "outcome": {"due_at": 1.0, "correct": "yes"}},
        {**event, "outcome": {"due_at": 1.0}},
    ):
        with pytest.raises(ValueError):
            env.port.event_view(malformed, self_report=False)
    assert (
        env.port.event_view({**event, "outcome": {"due_at": 1.0}}, self_report=True)["correct"]
        is None
    )
    _store(env).db_path.unlink()
    with workspace_context(env.workspace), pytest.raises(NativeUnavailable):
        env.port.read_event(OWNER, env.workspace, check.key)
    env.access.gone = True
    with pytest.raises(AccessError):
        env.port.read_event(OWNER, env.workspace, check.key)


# -- AC-64 / AC-67 (port part): one coordination path per native request, deterministic hooks --


class _Pause:
    """Pauses the writer inside its thread until the test releases it."""

    def __init__(self):
        self.reached = threading.Event()
        self.release = threading.Event()
        self.key = None

    def hook(self, key):
        self.key = key
        self.reached.set()
        assert self.release.wait(WAIT), "the test never released the writer"


async def _wait(event: threading.Event):
    assert await asyncio.to_thread(event.wait, WAIT), "timed out waiting for an event"


def _count_waiters(port, expected: int):
    """`key_waiting` hook: set the returned event once `expected` resolvers wait on the key."""
    seen, done, mutex = [], threading.Event(), threading.Lock()

    def hook(key):
        with mutex:
            seen.append(key)
            if len(seen) >= expected:
                done.set()

    port.key_waiting = hook
    return done


@pytest.mark.parametrize("cause", ["reconciler", "member_removed", "entry_changed", "expired"])
async def test_port_a_refusal_path_waits_on_the_key_while_the_writer_can_still_commit(
    port_env, cause
):
    """AC-64 (2), (3): no lookup while the writer holds the key; the writer records its own link."""
    env = port_env
    check = await _due_check(env)
    pause = _Pause()
    env.port.before_practice_commit = pause.hook
    observed = {}

    def at_pause(key):
        link_now = env.ledger.outcome_link(check.rid, 1, key)
        observed["access_checked_at"] = link_now["access_checked_at"]
        observed["events"] = len(_events(env, check.entry_id))
        pause.hook(key)

    env.port.before_practice_commit = at_pause
    waiting = _count_waiters(env.port, 1)
    writer = asyncio.create_task(_record(env, check))
    await _wait(pause.reached)
    assert observed == {"access_checked_at": 1000.0, "events": 0}  # persisted before the commit
    assert env.port.key_count() == 1

    if cause == "member_removed":
        env.member["state"] = False
    elif cause == "entry_changed":
        with check.sessions._connect() as connection:
            connection.execute(
                "UPDATE notebook_entries SET explanation='Edited.' WHERE id=?", (check.entry_id,)
            )
    lookups = []
    real_read = PracticeStore.read_event

    def spying(self, request_id):
        lookups.append(request_id)
        return real_read(self, request_id)

    PracticeStore.read_event = spying
    try:
        if cause == "expired":
            resolver = asyncio.create_task(env.port.settle(env.workspace, check.op, env.ledger))
        else:
            resolver = asyncio.create_task(_record(env, check))
        await _wait(waiting)  # observed blocked on the key
        assert lookups == [] and not resolver.done()  # it performed no lookup of the event
        assert _link(env, check)["state"] == "pending"
        pause.release.set()
        written, resolved = await asyncio.gather(writer, resolver)
    finally:
        PracticeStore.read_event = real_read
    assert (written.kind, written.late, written.replayed) == ("recorded", False, False)
    assert (resolved.kind, resolved.replayed) == ("recorded", True)  # found it recorded
    row = _link(env, check)
    assert (row["state"], row["late"], row["access_checked_at"]) == ("recorded", 0, 1000.0)
    assert len(_events(env, check.entry_id)) == 1
    assert env.port.key_count() == 0


async def test_port_a_resolver_whose_key_wait_expires_is_transient_and_changes_nothing(port_env):
    env = port_env
    check = await _due_check(env)
    pause = _Pause()
    env.port.before_practice_commit = pause.hook
    waiting = _count_waiters(env.port, 1)
    env.port.key_wait_seconds = 0  # injected: the wait expires at once, no sleeping
    writer = asyncio.create_task(_record(env, check))
    await _wait(pause.reached)
    for resolve in (
        _record(env, check),
        env.port.settle(env.workspace, check.op, env.ledger),
    ):
        result = await resolve
        assert (result.kind, result.reason) == ("transient", "key_wait")
    assert waiting.is_set() and _link(env, check)["state"] == "pending"
    assert env.port.key_count() == 1  # the writer's entry survives the waiters leaving
    pause.release.set()
    assert (await writer).kind == "recorded"
    assert _link(env, check)["state"] == "recorded" and len(_events(env, check.entry_id)) == 1


async def test_port_the_refuser_that_holds_the_key_first_leaves_no_event_and_no_later_write(
    port_env,
):
    """AC-64 (4): a valid empty read, then the refusal is committed before the key is released."""
    env = port_env
    check = await _due_check(env)
    reached, release = threading.Event(), threading.Event()
    real = env.ledger.refuse_outcome

    def slow_refuse(*args, **kwargs):
        reached.set()  # the refuser holds the key; its `read_event` already saw no event
        assert release.wait(WAIT)
        return real(*args, **kwargs)

    env.ledger.refuse_outcome = slow_refuse
    committed = []
    env.port.before_practice_commit = lambda key: committed.append(key)
    waiting = _count_waiters(env.port, 1)
    refuser = asyncio.create_task(env.port.settle(env.workspace, check.op, env.ledger))
    await _wait(reached)
    assert _events(env, check.entry_id) == []
    writer = asyncio.create_task(_record(env, check))
    await _wait(waiting)  # the writer is blocked on the key behind the refuser
    release.set()
    refused, written = await asyncio.gather(refuser, writer)
    assert (refused.kind, refused.refusal) == ("refused", "native_source_unavailable")
    assert (written.kind, written.refusal) == ("refused", "native_source_unavailable")
    assert committed == [] and _events(env, check.entry_id) == []  # the writer wrote nothing
    row = _link(env, check)
    assert (row["state"], row["access_checked_at"]) == ("refused", None)
    assert env.port.key_count() == 0


async def test_port_cancelling_the_request_cannot_skip_tx2_or_release_the_key(port_env):
    env = port_env
    check = await _due_check(env)
    pause, done = _Pause(), threading.Event()
    env.port.before_practice_commit = pause.hook
    env.port._crash = lambda label: done.set() if label == "after_tx2" else None
    writer = asyncio.create_task(_record(env, check))
    await _wait(pause.reached)
    writer.cancel()  # the client disconnects while the Practice transaction can still commit
    with pytest.raises(asyncio.CancelledError):
        await writer
    assert env.port.key_count() == 1  # the thread, not the coroutine, owns the key
    pause.release.set()
    await _wait(done)  # tx2 ran in the thread
    assert _link(env, check)["state"] == "recorded" and len(_events(env, check.entry_id)) == 1
    follow_up = await _record(env, check)
    assert (follow_up.kind, follow_up.replayed) == ("recorded", True)


async def test_port_one_key_never_has_two_locks_and_the_entry_is_removed_at_zero_references(
    port_env,
):
    env = port_env
    check = await _due_check(env)
    pause = _Pause()
    env.port.before_practice_commit = pause.hook
    waiting = _count_waiters(env.port, 3)
    writer = asyncio.create_task(_record(env, check))
    await _wait(pause.reached)
    entry = env.port._keys[check.key]
    waiters = [asyncio.create_task(_record(env, check)) for _ in range(3)]
    await _wait(waiting)
    assert env.port.key_count() == 1 and env.port._keys[check.key] is entry
    assert entry.refs == 4  # the writer and three waiters share one entry
    pause.release.set()
    results = await asyncio.gather(writer, *waiters)
    assert [r.kind for r in results] == ["recorded"] * 4
    assert env.port.key_count() == 0 and entry.refs == 0
    assert len(_events(env, check.entry_id)) == 1


async def test_port_a_pending_link_of_another_account_or_workspace_is_never_resolved(port_env):
    env = port_env
    check = await _due_check(env)
    foreign = CheckOp.from_frozen(
        check.frozen, owner_id="someone-else", review_id=check.rid, revision=1
    )
    result = await env.port.record(env.workspace, check.pin, foreign, env.ledger)
    assert (result.kind, result.reason) == ("transient", "no_link")
    result = await env.port.record("other-workspace", check.pin, check.op, env.ledger)
    assert (result.kind, result.reason) == ("transient", "no_link")
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []


async def test_port_a_resolver_that_gives_up_while_the_writer_crashes_changes_nothing(port_env):
    """AC-64 (5), in-process: a contender with `key_wait_seconds = 0` at `after_practice`."""
    env = port_env
    check = await _due_check(env)
    contender = {}

    def crash(label):
        if label != "after_practice":
            return
        # The writer holds the key; another thread's resolver cannot wait and gives up.
        waited = threading.Event()
        env.port.key_waiting = lambda key: waited.set()
        env.port.key_wait_seconds = 0

        def contend():
            contender["result"] = env.port.resolve_sync(
                env.workspace, check.pin, check.op, env.ledger
            )

        thread = threading.Thread(target=contend)
        thread.start()
        thread.join(WAIT)
        contender["waited"] = waited.is_set()
        raise SimulatedCrash(label)

    env.port._crash = crash
    with pytest.raises(SimulatedCrash):
        await _record(env, check)
    result = contender["result"]
    assert contender["waited"] and (result.kind, result.reason) == ("transient", "key_wait")
    assert _link(env, check)["state"] == "pending" and len(_events(env, check.entry_id)) == 1
    assert env.port.key_count() == 0  # the dying writer's closure still released its key
    # Restart: a new port and a new ledger object on the same files record the original event.
    committed = _practice_row(env, check.entry_id)
    fresh = StudyReviewLedger(env.tmp_path / "ledger.sqlite3", clock=lambda: env.clock.now)
    restarted = PracticeCheckPort(env.access, lambda owner, ws: True, clock=lambda: 1000.0)
    recovered = await restarted.record(env.workspace, check.pin, check.op, fresh)
    assert (recovered.kind, recovered.late) == ("recorded", False)
    assert (
        len(_events(env, check.entry_id)) == 1 and _practice_row(env, check.entry_id) == committed
    )
    assert _link(env, check)["state"] == "recorded"


# -- AC-67 (port part): authority is rechecked immediately before a NEW native write --


async def test_port_an_admitted_write_may_finish_after_a_revocation_is_observed(port_env):
    """AC-67 (a): the recheck passed before the observation; the commit lands after it."""
    env = port_env
    check = await _due_check(env)
    tick = {"now": 1000.0}
    env.port._clock = lambda: tick["now"]
    pause = _Pause()
    env.port.before_practice_commit = pause.hook
    writer = asyncio.create_task(_record(env, check))
    await _wait(pause.reached)
    env.member["state"] = False  # the revocation is observed while the writer is paused
    tick["now"] = 2000.0
    pause.release.set()
    result = await writer
    assert (result.kind, result.late) == ("recorded", False)
    row = _link(env, check)
    assert (row["state"], row["late"], row["access_checked_at"]) == ("recorded", 0, 1000.0)
    assert (
        _store(env).read_event(check.key)["reviewed_at"] > 2000.0
    )  # committed after `observed_at`
    assert row["access_checked_at"] < 2000.0  # the revocation oracle compares this value


async def test_port_a_new_write_after_observed_revocation_is_neither_checked_nor_written(
    port_env,
):
    """AC-67 (c): the recheck refuses it; no access check time is persisted; no Practice event."""
    env = port_env
    check = await _due_check(env)
    persisted = []
    real = env.ledger.note_access_check
    env.ledger.note_access_check = lambda *args: persisted.append(args) or real(*args)
    env.member["state"] = False
    result = await _record(env, check)
    assert (result.kind, result.refusal) == ("refused", "access_lost")
    assert persisted == [] and _events(env, check.entry_id) == []
    assert _link(env, check)["access_checked_at"] is None


@pytest.mark.parametrize("cause", ["member_removed", "account_denied"])
async def test_port_reconciliation_of_an_already_committed_event_proceeds_after_revocation(
    port_env, cause
):
    """AC-67 (b): content-free bookkeeping records the committed event under its own scope."""
    env = port_env
    check = await _due_check(env)
    _crash_at(env.port, "after_practice")
    with pytest.raises(SimulatedCrash):
        await _record(env, check)
    _unlink_crash(env.port)
    if cause == "member_removed":
        env.member["state"] = False
    else:
        env.access.deny = "access_denied"
    result = await _record(env, check)
    assert (result.kind, result.late) == ("recorded", True)
    assert env.access.bookkeeping_calls  # read through the bookkeeping scope, not authority
    assert len(_events(env, check.entry_id)) == 1
    assert _link(env, check)["state"] == "recorded"


async def test_port_a_definite_denial_from_the_bookkeeping_scope_is_never_a_refusal(
    port_env, monkeypatch
):
    """A missing account record or workspace is no proof that no event exists (F1)."""
    env = port_env
    check = await _due_check(env)
    env.member["state"] = False
    monkeypatch.setattr(
        PracticeStore,
        "read_event",
        lambda *a: (_ for _ in ()).throw(sqlite3.OperationalError("io")),
    )
    stuck = await _record(env, check)  # absence is not established: no refusal
    assert (stuck.kind, stuck.reason) == ("transient", "practice")
    assert _link(env, check)["state"] == "pending"
    monkeypatch.undo()
    env.access.gone = True  # the scope reports the account or workspace as missing
    gone = await _record(env, check)
    assert (gone.kind, gone.reason) == ("transient", "access_denied")
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []
    env.access.gone = False
    assert (await _record(env, check)).kind == "refused"  # readable again and still no event


@pytest.mark.parametrize("settle", [False, True])
async def test_port_a_committed_event_survives_a_missing_account_record(port_env, settle):
    """P1: the Practice store outlives a missing or misdirected `users.json` record."""
    env = port_env
    check = await _due_check(env)
    _crash_at(env.port, "after_practice")  # the writer commits Practice and dies before tx2
    with pytest.raises(SimulatedCrash):
        await _record(env, check)
    _unlink_crash(env.port)
    assert len(_events(env, check.entry_id)) == 1 and _link(env, check)["state"] == "pending"
    env.access.deny = "access_denied"
    env.access.gone = True
    if settle:
        result = await env.port.settle(env.workspace, check.op, env.ledger)
    else:
        result = await _record(env, check)
    assert result.kind == "transient"
    assert _link(env, check)["state"] == "pending"  # never refused beside a committed event
    assert len(_events(env, check.entry_id)) == 1
    env.access.gone = False  # the record is readable again: the event wins
    recorded = await _record(env, check)
    assert (recorded.kind, recorded.late) == ("recorded", True)
    assert len(_events(env, check.entry_id)) == 1 and _link(env, check)["state"] == "recorded"


async def test_port_op_is_built_only_from_the_outcome_row():
    row = {
        "native_request_id": "k" * 32,
        "entry_id": 7,
        "entry_version": 3,
        "payload": {
            "answer": "B",
            "rating": "good",
            "self_report": False,
            "origin": origin_record(REVIEW, 1, 43500.0, False),
        },
        "owner_id": "adult",
        "review_id": REVIEW,
        "revision": 2,
    }
    op = CheckOp.from_frozen(row)
    assert (op.owner_id, op.review_id, op.revision, op.entry_id) == ("adult", REVIEW, 2, 7)
    assert (op.answer, op.rating, op.self_report) == ("B", "good", False)
    assert op.origin == row["payload"]["origin"] and op.origin is not row["payload"]["origin"]
    foreground = CheckOp.from_frozen(
        {k: v for k, v in row.items() if k not in {"owner_id", "review_id", "revision"}},
        owner_id="adult",
        review_id=REVIEW,
        revision=2,
    )
    assert foreground == op
    assert NativeResult("recorded", replayed=True).log_result == "replayed"


async def test_port_the_payload_is_rebuilt_from_the_row_whatever_the_caller_passes(port_env):
    env = port_env
    check = await _due_check(env)
    tampered = CheckOp(
        owner_id=OWNER,
        review_id=check.rid,
        revision=1,
        native_request_id=check.key,
        entry_id=check.entry_id,
        answer="A",  # not what the learner submitted
        rating="again",
        self_report=False,
        origin=origin_record(check.rid, 1, 1.0, True),
    )
    result = await env.port.record(env.workspace, check.pin, tampered, env.ledger)
    assert (result.kind, result.rating, result.correct) == ("recorded", "good", True)
    event = _store(env).read_event(check.key)
    assert (event["answer"], event["rating"]) == ("B", "good")
    assert event["outcome"]["origin"] == check.op.origin


def _pilot_member(workspace, account_id=OWNER):
    return {
        "account_id": account_id,
        "workspace_id": workspace,
        "adult_confirmed": True,
        "profile_id": "pilot",
        "model_id": "qualified",
    }


@pytest.fixture
def loop_env(port_env, tmp_path):
    env = port_env
    home = tmp_path / "service-home"
    profile_path = home / "data" / "system" / "aven" / "study-review-pilot.json"
    profile_path.parent.mkdir(parents=True)

    def write_profile(**changes):
        now = datetime.now(timezone.utc)
        profile = {
            "version": 1,
            "enabled": True,
            "starts_at": (now - timedelta(hours=1)).isoformat(),
            "ends_at": (now + timedelta(hours=1)).isoformat(),
            "retention_days": 7,
            "native_check": True,
            "due_notices": "visible",
            "members": [_pilot_member(env.workspace)],
        }
        profile_path.write_text(json.dumps({**profile, **changes}), encoding="utf-8")

    services = []

    def make_service(ledger=None, *, lock=True, **options):
        """A service and a new ledger object on the same files, as a restarted process builds.

        With `lock` the service holds `study-reviews.lock`, after the earlier services (the
        processes this one replaces) released theirs; without it the lock is left to the caller.
        """
        if lock:
            for earlier in services:
                earlier._release_lock()
        held = ledger or StudyReviewLedger(
            env.tmp_path / "ledger.sqlite3", clock=lambda: env.clock.now
        )
        service = StudyReviewService(
            home,
            SimpleNamespace(study_review_ledger=lambda: held),
            env.access,
            None,
            None,
            clock=lambda: env.clock.now,
            age_refused=lambda account: False,
            **options,
        )
        if lock:
            assert service._take_lock()
        services.append(service)
        return service

    write_profile()
    return SimpleNamespace(
        **vars(env),
        service=make_service(env.ledger),
        make_service=make_service,
        write_profile=write_profile,
        home=home,
    )


async def _write_then_cut(env, check, label="after_practice", service=None):
    """The foreground writer commits Practice and dies at `label` (before or after tx2)."""
    service = service or env.service
    _crash_at(service, label)
    with pytest.raises(SimulatedCrash):
        await service.port.record(env.workspace, check.pin, check.op, env.ledger)
    service._crash = lambda seen: None


async def test_loop_a_transient_practice_write_leaves_the_link_pending_and_the_next_step_records(
    loop_env, monkeypatch
):
    """AC-24 (loop part): first write fails, one loop step records it, one event."""
    env = loop_env
    check = await _due_check(env)
    real = PracticeStore.review
    failures = []

    def once(*args, **kwargs):
        if not failures:
            failures.append(True)
            raise sqlite3.OperationalError("database is locked")
        return real(*args, **kwargs)

    monkeypatch.setattr(PracticeStore, "review", once)
    first = await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    assert (first.kind, first.reason) == ("transient", "practice")
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []

    assert await env.service.reconcile_pending_outcomes() == 0  # younger than 10 s: not yet
    env.clock.now += 10
    assert await env.service.reconcile_pending_outcomes() == 1
    row = _link(env, check)
    assert (row["state"], row["rating"], row["correct"], row["late"]) == ("recorded", "good", 1, 0)
    assert row["pending_answer"] is None
    assert row["access_checked_at"] == env.clock.now  # the persisted recheck time (service clock)
    assert len(_events(env, check.entry_id)) == 1
    guidance = table(env.ledger, "SELECT phase FROM study_review_guidance WHERE id=?", check.rid)
    assert guidance == [{"phase": "checked"}]
    assert await env.service.reconcile_pending_outcomes() == 0  # idempotent


async def test_loop_records_a_link_whose_event_exists_but_tx2_never_ran(loop_env):
    """AC-3 recovery shape: crash after the Practice write, before tx2."""
    env = loop_env
    check = await _due_check(env)
    await _write_then_cut(env, check)
    assert _link(env, check)["state"] == "pending"
    persisted = _link(env, check)["access_checked_at"]
    env.clock.now += 11
    await env.service.poll_once()
    row = _link(env, check)
    assert (row["state"], row["late"], row["access_checked_at"]) == ("recorded", 0, persisted)
    assert len(_events(env, check.entry_id)) == 1
    assert env.access.calls  # the port rechecked access in the write thread


async def test_loop_an_expired_review_records_late_from_the_event_never_refuses_it(loop_env):
    """AC-51 (a): crash after the write, review expires before reconciliation."""
    env = loop_env
    check = await _due_check(env)
    await _write_then_cut(env, check)
    persisted = _link(env, check)["access_checked_at"]
    expires = table(env.ledger, "SELECT expires_at FROM study_review_items")[0]["expires_at"]
    env.clock.now = expires + 1
    await env.service.poll_once()
    row = _link(env, check)
    assert (row["state"], row["late"], row["refusal"]) == ("recorded", 1, None)
    assert row["pending_answer"] is None and row["access_checked_at"] == persisted
    assert table(env.ledger, "SELECT count(*) AS n FROM study_review_guidance")[0]["n"] == 0
    assert len(_events(env, check.entry_id)) == 1
    verified = await env.service.verify_outcome_links()
    assert (
        verified["recorded_missing_in_practice"] == []
        and verified["refused_but_present_in_practice"] == []
    )


async def test_loop_an_expired_review_with_no_event_is_refused_source_unavailable_and_scrubbed(
    loop_env,
):
    """AC-15 timing: expiry asks Practice first, then refuses."""
    env = loop_env
    check = await _due_check(env)
    expires = table(env.ledger, "SELECT expires_at FROM study_review_items")[0]["expires_at"]
    env.clock.now = expires + 1
    await env.service.poll_once()
    row = _link(env, check)
    assert (row["state"], row["refusal"], row["pending_answer"]) == (
        "refused",
        "native_source_unavailable",
        None,
    )
    assert _events(env, check.entry_id) == []


async def test_loop_a_member_removed_after_the_write_is_recorded_late(loop_env):
    """AC-51 (b): removal between the Practice write and tx2."""
    env = loop_env
    check = await _due_check(env)
    await _write_then_cut(env, check)
    env.write_profile(members=[])
    env.clock.now += 11
    await env.service.poll_once()
    row = _link(env, check)
    assert (row["state"], row["late"]) == ("recorded", 1)
    assert len(_events(env, check.entry_id)) == 1


async def test_loop_an_edited_entry_after_the_write_is_recorded_late(loop_env):
    """AC-51 (c): content edited between the Practice write and tx2."""
    env = loop_env
    check = await _due_check(env)
    await _write_then_cut(env, check)
    with check.sessions._connect() as connection:
        connection.execute(
            "UPDATE notebook_entries SET explanation='Edited.' WHERE id=?", (check.entry_id,)
        )
    env.clock.now += 11
    await env.service.reconcile_pending_outcomes()
    row = _link(env, check)
    assert (row["state"], row["late"]) == ("recorded", 1)
    assert len(_events(env, check.entry_id)) == 1


async def test_loop_an_edited_entry_before_the_write_refuses_native_conflict(loop_env):
    """AC-4 (second case): the key is edited after tx1 and before the write."""
    env = loop_env
    check = await _due_check(env)
    with check.sessions._connect() as connection:
        connection.execute(
            "UPDATE notebook_entries SET correct_answer='A' WHERE id=?", (check.entry_id,)
        )
    env.clock.now += 11
    await env.service.reconcile_pending_outcomes()
    row = _link(env, check)
    assert (row["state"], row["refusal"], row["pending_answer"]) == (
        "refused",
        "native_conflict",
        None,
    )
    assert _events(env, check.entry_id) == []


@pytest.mark.parametrize("cause", ["profile_removed", "account_denied"])
async def test_loop_a_revoked_member_refuses_a_pending_link_access_lost_without_a_write(
    loop_env, cause
):
    """AC-8 (loop, link part): refused `access_lost`, answer scrubbed, no Practice event."""
    env = loop_env
    check = await _due_check(env)
    if cause == "profile_removed":
        env.write_profile(members=[])
    else:
        env.access.deny = "access_denied"
    env.clock.now += 11
    await env.service.poll_once()
    row = _link(env, check)
    assert (row["state"], row["refusal"], row["pending_answer"]) == ("refused", "access_lost", None)
    assert _events(env, check.entry_id) == []


async def test_loop_a_transient_access_error_leaves_the_link_pending(loop_env):
    env = loop_env
    check = await _due_check(env)
    env.access.deny = "native_source_unavailable"
    env.clock.now += 11
    await env.service.poll_once()
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []


async def test_loop_a_pending_link_follows_the_pilot_end_the_stop_switch_and_the_reenable(loop_env):
    """AC-39: records after `ends_at`; waits while disabled with no write; records on re-enable."""
    env = loop_env
    check = await _due_check(env)
    past = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    env.write_profile(
        starts_at=(datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(), ends_at=past
    )
    assert not env.service.profile().active()
    env.write_profile(enabled=False)
    env.clock.now += 11
    await env.service.poll_once()
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []
    env.write_profile(
        starts_at=(datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(), ends_at=past
    )
    await env.service.poll_once()  # `enabled` and listed, window over: still reconciled
    assert _link(env, check)["state"] == "recorded"
    assert len(_events(env, check.entry_id)) == 1


async def test_loop_enabled_false_stops_the_reconciler_and_reenabling_records(loop_env):
    env = loop_env
    check = await _due_check(env)
    env.write_profile(enabled=False)
    env.clock.now += 11
    await env.service.poll_once()
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []
    env.write_profile(enabled=True)
    await env.service.poll_once()
    assert _link(env, check)["state"] == "recorded"


async def test_loop_a_payload_mismatch_under_the_key_records_late_and_logs_integrity(
    loop_env, caplog
):
    env = loop_env
    check = await _due_check(env)
    key = check.frozen["native_request_id"]
    _store(env).review(
        check.entry_id, key, 0, "again", "A", origin=origin_record(check.rid, 1, 1.0, False)
    )
    env.clock.now += 11
    with caplog.at_level(logging.ERROR):
        await env.service.reconcile_pending_outcomes()
    row = _link(env, check)
    assert (row["state"], row["late"], row["rating"], row["correct"]) == ("recorded", 1, "again", 0)
    assert any(getattr(r, "event", "") == "study_review.native_integrity" for r in caplog.records)
    assert len(_events(env, check.entry_id)) == 1


async def test_loop_pending_links_log_their_age_at_60_and_300_seconds(loop_env, caplog):
    env = loop_env
    check = await _due_check(env)
    env.access.deny = "native_source_unavailable"  # stays pending
    for seconds, level in ((30, None), (61, logging.WARNING), (301, logging.ERROR)):
        env.clock.now = _link(env, check)["created_at"] + seconds
        caplog.clear()
        with caplog.at_level(logging.WARNING):
            await env.service.reconcile_pending_outcomes()
        aged = [
            r
            for r in caplog.records
            if getattr(r, "event", "") == "study_review.native_pending_age"
        ]
        assert [r.levelno for r in aged] == ([] if level is None else [level])
        if aged:
            assert aged[0].native_request_id == check.frozen["native_request_id"]


async def test_loop_native_review_supersedes_the_notice_after_one_sweep(loop_env):
    """AC-5 (sweep part): a native Practice review suppresses the due notice, not the check."""
    env = loop_env
    entry_id, pin, _ = await _seed(env)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin)
    schedule(env.ledger, rid, scope=env.scope)
    assert notice(env.ledger, rid)["state"] == "deferred"
    allowed = {env.scope}
    assert await env.service.native_sweep(env.ledger, allowed) == 0
    _store(env).review(entry_id, "native-before-due", 0, "good", "B")
    assert await env.service.native_sweep(env.ledger, set()) == 0  # not an allowed member: unread
    assert await env.service.native_sweep(env.ledger, allowed) == 1
    row = notice(env.ledger, rid)
    assert (row["state"], row["reason"]) == ("suppressed", "superseded_by_native")
    assert await env.service.native_sweep(env.ledger, allowed) == 0
    env.clock.now += DELAY
    assert env.ledger.guided_targets(*env.scope) == [(rid, 1)]  # still listed in Continue


async def test_loop_the_sweep_runs_every_60_seconds_inside_the_poll(loop_env, monkeypatch):
    env = loop_env
    calls = []

    async def sweep(ledger, allowed):
        calls.append("native")
        return 0

    async def erase(ledger):
        calls.append("erasure")
        return []

    monkeypatch.setattr(env.service, "native_sweep", sweep)
    monkeypatch.setattr(env.service, "erasure_sweep", erase)
    await env.service.poll_once()
    await env.service.poll_once()
    assert calls == ["native", "erasure"]
    env.clock.now += 59
    await env.service.poll_once()
    assert len(calls) == 2
    env.clock.now += 1
    await env.service.poll_once()
    assert calls == ["native", "erasure", "native", "erasure"]


async def test_verify_reports_a_recorded_link_without_its_event_and_a_refused_link_with_one(
    loop_env,
):
    """AC-36: bidirectional verification; it never writes to Practice."""
    env = loop_env
    first = await _due_check(env)
    second = await _due_check(env, question_id="q2")
    for check in (first, second):
        result = await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
        assert result.kind == "recorded"
    # The port recorded both links; force `second` back to a refused link with its event present.
    clean = await env.service.verify_outcome_links()
    assert (clean["checked"], clean["recorded_missing_in_practice"]) == (2, [])
    with sqlite3.connect(env.ledger.path) as raw:
        raw.execute(
            "UPDATE study_review_check_outcomes SET state='refused', refusal='native_conflict',"
            " pending_answer=NULL, recorded_at=NULL, correct=NULL, native_due_at=NULL WHERE id=?",
            (second.rid,),
        )
    store = _store(env)
    with store.connect() as conn:
        conn.execute(
            "DELETE FROM practice_review_events WHERE request_id=?",
            (first.frozen["native_request_id"],),
        )
    before = len(_events(env, first.entry_id)) + len(_events(env, second.entry_id))
    report = await env.service.verify_outcome_links()
    assert report["recorded_missing_in_practice"] == [
        {
            "review_id": first.rid,
            "revision": 1,
            "native_request_id": first.frozen["native_request_id"],
        }
    ]
    assert report["refused_but_present_in_practice"] == [
        {
            "review_id": second.rid,
            "revision": 1,
            "native_request_id": second.frozen["native_request_id"],
        }
    ]
    assert (report["checked"], report["refused"], report["pending"]) == (2, 1, 0)
    assert len(_events(env, first.entry_id)) + len(_events(env, second.entry_id)) == before


async def test_operator_summary_separates_check_events_by_origin_and_reports_next_native_review(
    loop_env,
):
    """AC-52 (summary part): origin breakdown and the next native review outcome."""
    env = loop_env
    check = await _due_check(env)
    result = await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    assert result.kind == "recorded"
    created = _link(env, check)["created_at"]
    store = _store(env)
    store.review(check.entry_id, "native-later", 1, "good", "B", now=created + 2 * 86400)
    env.clock.now = created + 3 * 86400
    # Practice events carry real timestamps here, so count over a window that includes them.
    summary = await env.service.operator_summary(days=90)
    assert summary["days"] == 90 and len(summary["per_day"]) == 90
    assert summary["practice_events_by_origin"] == {
        "guided_check": 1,
        "none": 1,
        "other": 0,
        "unreadable_members": 0,
    }
    later = summary["next_native_review"]
    assert (later["links"], later["with_native_review"], later["correct"]) == (1, 1, 1)
    assert later["delay_buckets"]["1-3d"] == 1
    flat = json.dumps(summary)
    assert "Which gas" not in flat and "Oxygen" not in flat and check.rid not in flat


# -- AC-64 (loop part): expiry, reconciliation and restart go through the same key --


def _practice_row(env, entry_id):
    """Everything Practice schedules for the entry: version, interval, due date, history."""
    state = _store(env).state(entry_id)
    keys = ("version", "review_count", "interval_days", "due_at", "last_review")
    return {key: state[key] for key in keys}


def _frozen_columns(env, check):
    keys = (
        "native_request_id",
        "entry_id",
        "entry_version",
        "rating",
        "self_report",
        "origin_json",
    )
    row = _link(env, check)
    return {key: row[key] for key in keys}


async def test_loop_expiry_passes_no_callback_so_an_expired_link_stays_pending_for_the_resolver(
    loop_env, monkeypatch
):
    """AC-64 / B3 M1: `retire_expired()` resolves nothing; the reconciler settles the link."""
    env = loop_env
    check = await _due_check(env)
    calls = []
    real = env.ledger.retire_expired
    monkeypatch.setattr(
        env.ledger, "retire_expired", lambda **kwargs: calls.append(kwargs) or real(**kwargs)
    )
    expires = table(env.ledger, "SELECT expires_at FROM study_review_items")[0]["expires_at"]
    env.clock.now = expires + 1
    await env.service._retire_expired(env.ledger)
    assert calls == [{}]  # no `native_event`
    assert table(env.ledger, "SELECT count(*) AS n FROM study_review_guidance")[0]["n"] == 0
    assert _link(env, check)["state"] == "pending"  # content expired; the link waits for the key
    assert await env.service.reconcile_pending_outcomes() == 1
    row = _link(env, check)
    assert (row["state"], row["refusal"]) == ("refused", "native_source_unavailable")


async def test_loop_expiry_while_the_foreground_writer_can_still_commit_waits_for_its_record(
    loop_env,
):
    """AC-64 (2): the clock passes review expiry with the writer paused after its recheck."""
    env = loop_env
    check = await _due_check(env)
    pause = _Pause()
    env.service.port.before_practice_commit = pause.hook
    waiting = _count_waiters(env.service.port, 1)
    writer = asyncio.create_task(
        env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    )
    await _wait(pause.reached)
    expires = table(env.ledger, "SELECT expires_at FROM study_review_items")[0]["expires_at"]
    env.clock.now = expires + 1
    poll = asyncio.create_task(env.service.poll_once())  # retires content, then reconciles
    await _wait(waiting)  # the resolver is blocked on the key; it looked at nothing
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []
    pause.release.set()
    await asyncio.gather(writer, poll)
    row = _link(env, check)
    assert (row["state"], row["late"], row["refusal"]) == ("recorded", 0, None)
    assert row["pending_answer"] is None
    assert len(_events(env, check.entry_id)) == 1
    report = await env.service.verify_outcome_links()
    assert report["recorded_missing_in_practice"] == [] == report["refused_but_present_in_practice"]


async def test_loop_a_service_without_the_store_lock_resolves_no_link(loop_env):
    """8.1 item 5: only the process holding `study-reviews.lock` runs the resolver."""
    env = loop_env
    check = await _due_check(env)
    assert env.service.holds_store_lock() is True
    other = env.make_service(lock=False)
    assert other._take_lock() is False  # `start` finds the lock busy: this process resolves nothing
    assert other.holds_store_lock() is False
    env.clock.now += 11
    assert await other.reconcile_pending_outcomes() == 0
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []
    assert await env.service.reconcile_pending_outcomes() == 1


@pytest.mark.parametrize("cause", [None, "member_removed", "entry_changed"])
async def test_loop_a_cut_after_tx1_recovers_the_original_request_without_recomputing(
    loop_env, cause
):
    """AC-64 (5): the app dies after tx1 and before the Practice write."""
    env = loop_env
    check = await _due_check(env)
    frozen = _frozen_columns(env, check)
    before = _practice_row(env, check.entry_id)
    receipt = table(env.ledger, "SELECT * FROM study_review_receipts WHERE id=?", check.rid)
    if cause == "member_removed":
        env.write_profile(members=[])
    elif cause == "entry_changed":
        with check.sessions._connect() as connection:
            connection.execute(
                "UPDATE notebook_entries SET explanation='Edited.' WHERE id=?", (check.entry_id,)
            )
    # The foreground died at `after_tx1`: the coroutine never reached the port.
    restarted = env.make_service()
    env.clock.now += 11
    await restarted.poll_once()
    row = _link(env, check)
    if cause is not None:  # a terminal refusal, backed by "no event, and none can follow"
        refusal = {"member_removed": "access_lost", "entry_changed": "native_conflict"}[cause]
        assert (row["state"], row["refusal"]) == ("refused", refusal)
        assert _events(env, check.entry_id) == []
        assert _practice_row(env, check.entry_id)["version"] >= before["version"]
        assert (
            table(env.ledger, "SELECT * FROM study_review_receipts WHERE id=?", check.rid)
            == receipt
        )
        report = await restarted.verify_outcome_links()
        assert report["refused_but_present_in_practice"] == []
        return
    assert (row["state"], row["late"]) == ("recorded", 0)
    assert {key: row[key] for key in frozen} == frozen  # byte-identical frozen payload
    assert row["native_request_id"] == check.key
    assert len(_events(env, check.entry_id)) == 1
    after = _practice_row(env, check.entry_id)
    assert after["version"] == before["version"] + 1  # the schedule changed exactly once
    assert after["review_count"] == before["review_count"] + 1
    assert (await restarted.poll_once()) is None and _practice_row(env, check.entry_id) == after
    guidance = table(env.ledger, "SELECT phase FROM study_review_guidance WHERE id=?", check.rid)
    assert guidance == [{"phase": "checked"}]


@pytest.mark.parametrize("cause", [None, "member_removed", "entry_changed"])
async def test_loop_a_cut_after_the_practice_commit_recovers_the_event_and_the_original_receipt(
    loop_env, cause
):
    """AC-64 (5): the writer dies under the key after the commit and before tx2."""
    env = loop_env
    check = await _due_check(env)
    frozen = _frozen_columns(env, check)
    receipt = table(env.ledger, "SELECT * FROM study_review_receipts WHERE id=?", check.rid)
    await _write_then_cut(env, check, "after_practice")
    persisted = _link(env, check)["access_checked_at"]
    assert persisted == env.clock.now and _link(env, check)["state"] == "pending"
    committed = _practice_row(env, check.entry_id)
    assert len(_events(env, check.entry_id)) == 1
    if cause == "member_removed":
        env.write_profile(members=[])
    elif cause == "entry_changed":
        with check.sessions._connect() as connection:
            connection.execute(
                "UPDATE notebook_entries SET explanation='Edited.' WHERE id=?", (check.entry_id,)
            )
    committed = _practice_row(env, check.entry_id)
    restarted = env.make_service()  # the old service's loop is gone; its resolver thread joined
    env.clock.now += 11
    await restarted.poll_once()
    row = _link(env, check)
    assert (row["state"], row["late"]) == ("recorded", 0 if cause is None else 1)
    assert row["access_checked_at"] == persisted  # kept, never overwritten with NULL
    assert {key: row[key] for key in frozen} == frozen
    assert len(_events(env, check.entry_id)) == 1
    assert _practice_row(env, check.entry_id) == committed  # no second schedule change
    assert table(env.ledger, "SELECT * FROM study_review_receipts WHERE id=?", check.rid) == receipt
    report = await restarted.verify_outcome_links()
    assert report["recorded_missing_in_practice"] == [] == report["refused_but_present_in_practice"]


async def test_loop_a_cut_after_tx2_leaves_one_recorded_link_and_one_event(loop_env):
    env = loop_env
    check = await _due_check(env)
    await _write_then_cut(env, check, "after_tx2")
    row = _link(env, check)
    assert (row["state"], row["late"]) == ("recorded", 0)
    committed = _practice_row(env, check.entry_id)
    restarted = env.make_service()
    env.clock.now += 11
    await restarted.poll_once()
    assert _link(env, check) == row and _practice_row(env, check.entry_id) == committed
    assert len(_events(env, check.entry_id)) == 1


async def test_loop_the_crash_hook_reaches_the_port_under_the_key(loop_env):
    env = loop_env
    check = await _due_check(env)
    seen = []
    env.service._crash = lambda label: seen.append((label, env.service.port.key_count()))
    await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    assert seen == [("after_practice", 1), ("after_tx2", 1)]  # both fire with the key held


# -- AC-67 (loop part): per-member revoked intervals, readmission, flap, stale actor --


def _proof(workspace=None):
    return SimpleNamespace(principal_id=OWNER, workspace_id=workspace)


def _events_logged(caplog, name):
    return [r for r in caplog.records if getattr(r, "event", "") == name]


def _force_write_at(env, check, at):
    """A write whose persisted access check time is forced to `at` (the recheck bypassed)."""
    assert env.ledger.note_access_check(check.rid, 1, check.key, at)
    env.ledger.record_outcome(check.rid, 1, check.key, "good", True, at + 1, late=True)


async def test_loop_a_writer_admitted_before_the_observation_finishes_and_the_oracle_is_silent(
    loop_env, caplog
):
    """AC-67 (a): the commit lands after `observed_at`, the access check time before it."""
    env = loop_env
    check = await _due_check(env)
    await env.service.poll_once()  # baseline: the member is listed and allowed
    pause = _Pause()
    env.service.port.before_practice_commit = pause.hook
    writer = asyncio.create_task(
        env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    )
    await _wait(pause.reached)
    checked = _link(env, check)["access_checked_at"]
    env.clock.now += 1
    env.write_profile(members=[])
    with caplog.at_level(logging.INFO):
        await env.service.poll_once()  # observes the removal while the writer is paused
    (interval,) = env.service.revoked_intervals(*env.scope)
    assert interval["cause"] == "profile_removed" and interval["restored_at"] is None
    assert checked < interval["observed_at"]
    pause.release.set()
    result = await writer
    assert (result.kind, result.late) == ("recorded", False)  # the admitted write may finish
    row = _link(env, check)
    assert (row["state"], row["access_checked_at"]) == ("recorded", checked)
    assert await env.service.revocation_check(env.ledger) == 0
    assert _events_logged(caplog, "study_review.write_after_revocation") == []


@pytest.mark.parametrize("readmit", ["after_poll", "before_poll"])
async def test_loop_readmission_closes_the_interval_once_and_later_checks_are_not_flagged(
    loop_env, caplog, readmit
):
    """AC-67 (f): re-enabled or re-listed members write again without a false integrity stop."""
    env = loop_env
    caplog.set_level(logging.INFO)
    await env.service.poll_once()
    first = await _due_check(env)
    env.access.deny = "access_denied"  # adult-disable
    env.clock.now += 1
    with caplog.at_level(logging.INFO):
        await env.service.poll_once()
    (interval,) = env.service.revoked_intervals(*env.scope)
    assert (interval["cause"], interval["restored_at"]) == ("access_denied", None)
    assert env.service.profile().enabled  # the loop only logs; `enabled` is the operator's
    env.access.deny = None
    env.clock.now += 1
    if readmit == "after_poll":
        await env.service.poll_once()
    else:
        with env.service.actor(_proof(env.workspace), write=True):
            pass  # a request that started after the observation closes it before any poll
        interval = env.service.revoked_intervals(*env.scope)[0]
    assert env.service.revoked_intervals(*env.scope)[0]["restored_at"] == env.clock.now
    second = await _due_check(env, question_id="q2")
    env.clock.now += 11
    await env.service.poll_once()
    assert _link(env, first)["state"] == "recorded" and _link(env, second)["state"] == "recorded"
    assert _link(env, second)["access_checked_at"] > interval["observed_at"]
    restored = _events_logged(caplog, "study_review.access_restored_observed")
    assert len(restored) == 1 and restored[0].restored_at > restored[0].observed_at
    assert restored[0].cause == "access_denied" and len(restored[0].owner_hash) == 16
    assert await env.service.revocation_check(env.ledger) == 0
    assert _events_logged(caplog, "study_review.write_after_revocation") == []
    assert env.service.profile().enabled


async def test_loop_a_removed_member_listed_again_is_restored_by_the_next_poll(loop_env, caplog):
    env = loop_env
    await env.service.poll_once()
    env.write_profile(members=[])
    env.clock.now += 1
    with caplog.at_level(logging.INFO):
        await env.service.poll_once()
        (interval,) = env.service.revoked_intervals(*env.scope)
        assert interval["cause"] == "profile_removed"
        env.write_profile()
        env.clock.now += 1
        await env.service.poll_once()
    restored = _events_logged(caplog, "study_review.access_restored_observed")
    assert [r.cause for r in restored] == ["profile_removed"]
    assert env.service.revoked_intervals(*env.scope)[0]["restored_at"] == env.clock.now


async def test_loop_a_flap_between_two_polls_reopens_the_interval_and_flags_a_forced_write(
    loop_env, caplog
):
    """AC-67 (g): denied at P1, readmitted by a request, denied again before P2."""
    env = loop_env
    await env.service.poll_once()
    env.access.deny = "access_denied"
    env.clock.now += 1
    with caplog.at_level(logging.INFO):
        await env.service.poll_once()  # P1: the denied set is {member}
        env.access.deny = None
        env.clock.now += 1
        with env.service.actor(_proof(env.workspace), write=True):
            pass  # closes the first interval
        assert env.service.revoked_intervals(*env.scope)[0]["restored_at"] is not None
        env.access.deny = "access_denied"  # revoked again, same denied set and digest as P1
        env.clock.now += 1
        await env.service.poll_once()  # P2
    observed = _events_logged(caplog, "study_review.revocation_observed")
    assert len(observed) == 2 and observed[1].observed_at > observed[0].observed_at
    first, second = env.service.revoked_intervals(*env.scope)
    assert first["restored_at"] is not None and second["restored_at"] is None
    check = await _due_check(env)
    _force_write_at(env, check, second["observed_at"] + 0.5)
    assert await env.service.revocation_check(env.ledger) == 1
    (flag,) = _events_logged(caplog, "study_review.write_after_revocation")
    assert flag.observed_at == second["observed_at"] and flag.restored_at is None
    assert flag.table == "study_review_check_outcomes" and len(flag.owner_hash) == 16
    assert await env.service.revocation_check(env.ledger) == 0  # flagged once


async def test_loop_a_stale_actor_cannot_close_an_interval_and_the_recheck_refuses_its_write(
    loop_env, caplog
):
    """AC-67 (h): the request read the profile and the account before P1 observed the removal."""
    env = loop_env
    await env.service.poll_once()
    check = await _due_check(env)
    real_current = env.access.current

    @contextmanager
    def current_then_p1(proof, *, write):
        with real_current(proof, write=write) as scope:
            # P1 observes the removal after the actor's checks started and before it takes the mutex.
            env.clock.now += 1
            env.write_profile(members=[])
            env.service._observe_members(env.service.profile(), set(), {})
            yield scope

    env.access.current = current_then_p1
    with caplog.at_level(logging.INFO), pytest.raises(PilotUnavailable):
        with env.service.actor(_proof(env.workspace), write=True):
            pytest.fail("a stale request must not be admitted")
    (interval,) = env.service.revoked_intervals(*env.scope)
    assert interval["restored_at"] is None  # still open: nothing was restored
    assert _events_logged(caplog, "study_review.access_restored_observed") == []
    result = await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    assert (result.kind, result.refusal) == ("refused", "access_lost")  # the in-thread recheck
    assert _events(env, check.entry_id) == []
    other = await _due_check(env, question_id="q2")
    _force_write_at(env, other, interval["observed_at"] + 0.5)  # recheck bypassed by the test
    assert await env.service.revocation_check(env.ledger) == 1
    assert len(_events_logged(caplog, "study_review.write_after_revocation")) == 1


async def test_loop_a_denied_account_with_a_committed_event_is_still_reconciled(loop_env, caplog):
    """AC-67 (b): an account denied after the commit; the bookkeeping scope records the event."""
    env = loop_env
    check = await _due_check(env)
    await _write_then_cut(env, check)
    await env.service.poll_once()
    env.access.deny = "access_denied"
    env.clock.now += 11
    with caplog.at_level(logging.INFO):
        await env.service.poll_once()
    row = _link(env, check)
    assert (row["state"], row["late"]) == ("recorded", 1)
    assert [r.cause for r in _events_logged(caplog, "study_review.revocation_observed")] == [
        "access_denied"
    ]
    assert len(_events(env, check.entry_id)) == 1


# -- B4 review round 1: the version guards the digest recheck (F2) --


def _edit_question(check, text="Edited question?"):
    with check.sessions._connect() as connection:
        connection.execute(
            "UPDATE notebook_entries SET question=? WHERE id=?", (text, check.entry_id)
        )


async def test_port_a_question_edited_after_the_digest_recheck_is_refused_not_written(port_env):
    """AC-4 (second case), P2: an edit at `before_practice_commit` bumps Practice's version."""
    env = port_env
    check = await _due_check(env)
    env.port.before_practice_commit = lambda key: _edit_question(check)
    result = await _record(env, check)
    assert (result.kind, result.refusal) == ("refused", "native_conflict")
    assert _events(env, check.entry_id) == []
    assert _link(env, check)["state"] == "refused"


async def test_port_a_version_race_caused_by_an_edit_rechecks_the_digest_before_the_retry(
    port_env, monkeypatch
):
    """A `ReviewConflict` with no event under the key re-resolves the digest before retrying."""
    env = port_env
    check = await _due_check(env)
    real_review, real_read = PracticeStore.review, PracticeStore.read_event
    state = {"conflicted": False, "edited": False}

    def review(store, entry_id, request_id, version, *args, **kwargs):
        if not state["conflicted"]:
            # Another tab reviews natively first: the writer's version is now stale.
            real_review(store, entry_id, "other-tab", version, "good", "B", self_report=False)
            state["conflicted"] = True
        return real_review(store, entry_id, request_id, version, *args, **kwargs)

    def read_event(store, request_id):
        if state["conflicted"] and not state["edited"] and request_id == check.key:
            state["edited"] = True
            _edit_question(check)  # edited after the conflict, before the digest recheck
        return real_read(store, request_id)

    monkeypatch.setattr(PracticeStore, "review", review)
    monkeypatch.setattr(PracticeStore, "read_event", read_event)
    result = await _record(env, check)
    assert state["edited"] and (result.kind, result.refusal) == ("refused", "native_conflict")
    monkeypatch.undo()
    assert [row[0] for row in _events(env, check.entry_id)] == ["other-tab"]
    assert _link(env, check)["state"] == "refused"


async def test_port_a_native_version_race_without_an_edit_retries_and_records(
    port_env, monkeypatch
):
    env = port_env
    check = await _due_check(env)
    real_review = PracticeStore.review
    raced = []

    def review(store, entry_id, request_id, version, *args, **kwargs):
        if not raced:
            raced.append(real_review(store, entry_id, "other-tab", version, "good", "B"))
        return real_review(store, entry_id, request_id, version, *args, **kwargs)

    monkeypatch.setattr(PracticeStore, "review", review)
    result = await _record(env, check)
    assert (result.kind, result.attempts) == ("recorded", 2)
    monkeypatch.undo()
    assert sorted(row[0] for row in _events(env, check.entry_id)) == sorted(
        [check.key, "other-tab"]
    )


# -- B4 review round 1: no write inside an open revoked interval (F3) --


async def test_loop_a_restored_member_waits_for_the_restoration_to_be_observed(loop_env, caplog):
    """§6.9, P3: the reconciler starts no write while the interval is open."""
    env = loop_env
    caplog.set_level(logging.INFO)
    await env.service.poll_once()
    check = await _due_check(env)
    env.access.deny = "access_denied"
    env.clock.now += 1
    await env.service.poll_once()  # observes the denial
    (interval,) = env.service.revoked_intervals(*env.scope)
    assert interval["restored_at"] is None
    env.access.deny = None  # restored, but no poll or request has seen it yet
    env.clock.now += 11
    assert await env.service.reconcile_pending_outcomes() == 0
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []
    assert env.service.revoked_intervals(*env.scope)[0]["restored_at"] is None
    await env.service.poll_once()  # observes the restoration, then reconciles
    (interval,) = env.service.revoked_intervals(*env.scope)
    row = _link(env, check)
    assert row["state"] == "recorded" and interval["restored_at"] is not None
    assert row["access_checked_at"] >= interval["restored_at"]  # after, never inside, the interval
    assert [r.cause for r in _events_logged(caplog, "study_review.access_restored_observed")] == [
        "access_denied"
    ]


# -- B4 review round 1: close keeps the store lock for in-flight resolvers (m1), clock (m3) --


async def test_close_keeps_the_store_lock_until_an_in_flight_resolver_is_done(loop_env):
    env = loop_env
    check = await _due_check(env)
    pause = _Pause()
    env.service.port.before_practice_commit = pause.hook
    writer = asyncio.create_task(
        env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    )
    await _wait(pause.reached)
    writer.cancel()  # the request is cancelled; its thread is not
    with pytest.raises(asyncio.CancelledError):
        await writer
    closing = asyncio.create_task(env.service.close())
    await asyncio.sleep(0.05)
    assert not closing.done() and env.service.holds_store_lock()
    other = env.make_service(lock=False)
    assert other._take_lock() is False  # no other service resolves the key meanwhile
    pause.release.set()
    await closing
    assert not env.service.holds_store_lock()
    assert _link(env, check)["state"] == "recorded" and len(_events(env, check.entry_id)) == 1
    assert env.service.port.drain(0) is True


async def test_loop_the_injected_clock_drives_pilot_end_notice_suppression(loop_env):
    env = loop_env
    profile = env.service.profile()
    calls = []

    class Ledger:
        def suppress_ineligible_notices(self, reachable, reason):
            calls.append((set(reachable), reason))

    env.clock.now = profile.ends_at.timestamp() - 1
    env.service._suppress_for_profile(Ledger(), profile, {env.scope})
    assert calls == [({env.scope}, "access_lost")]
    env.clock.now = profile.ends_at.timestamp() + 1
    env.service._suppress_for_profile(Ledger(), profile, {env.scope})
    assert calls[-2:] == [({env.scope}, "access_lost"), (set(), "expired")]


async def test_port_a_busy_ledger_at_a_terminal_link_is_transient(port_env):
    env = port_env
    check = await _due_check(env)
    assert (await _record(env, check)).kind == "recorded"

    def busy(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked")

    env.ledger.outcome = busy
    again = await _record(env, check)
    assert (again.kind, again.reason) == ("transient", "ledger")
