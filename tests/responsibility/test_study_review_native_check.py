"""Native check: the Practice port (T6) and the service loop around it (T7).

The port tests run against a real temporary Practice database and a real temporary ledger; the
coordination tests (AC-64, AC-67) pause the foreground writer with the port's test hooks and
never sleep. The router tests (T8, `test_route_*`) drive the real routers over ASGI against the
same real stores, with the pilot, access, clock and writer pauses under the test's control.
"""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import itertools
import json
import logging
import sqlite3
import threading
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
import httpx
import pytest

from deeptutor.api.routers import auth as auth_router
from deeptutor.api.routers import continue_targets, study_reviews
from deeptutor.app.study_review import PilotUnavailable, StudyReviewService
from deeptutor.app.study_review_checks import (
    CheckOp,
    NativeResult,
    NativeUnavailable,
    PracticeCheckPort,
)
from deeptutor.app.study_review_learning_source import (
    activate_practice_review,
    resolve_learning_review_source,
)
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.path_service import get_path_service
from deeptutor.services.practice.storage import PracticeStore, ReviewConflict
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.owner import OwnerError
from deeptutor.services.responsibility.study_review_checks import (
    native_request_id,
    objective_rating,
    origin_record,
)
from deeptutor.services.responsibility.study_review_errors import (
    StudyReviewConflict,
    StudyReviewUnavailable,
)
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
from deeptutor.services.session import get_sqlite_session_store
from deeptutor.services.session.resume_places import ResumePlaces
from deeptutor.services.workspace.context import workspace_context
from tests.responsibility.test_study_review_notices import (
    DELAY,
    MONDAY_1920,
    RESULT,
    WINDOW,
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
        self.gone_owners: set[str] = set()  # accounts whose record is missing (others still open)
        self.archived = False
        self.on = True
        self.calls: list[tuple[str, str, bool]] = []
        self.bookkeeping_calls: list[tuple[str, str]] = []

    def enabled(self):
        return self.on

    @contextmanager
    def current_account(self, owner, workspace, *, write):
        self.calls.append((owner, workspace, write))
        if owner in self.gone_owners:
            raise AccessError("access_denied")
        if self.deny or (write and self.archived):
            raise AccessError(self.deny or "access_denied")
        with workspace_context(workspace):
            yield SimpleNamespace(archived=self.archived)

    @contextmanager
    def bookkeeping_account(self, owner, workspace, *, write=False):
        self.bookkeeping_calls.append((owner, workspace))
        if self.gone or owner in self.gone_owners:
            raise AccessError("access_denied")
        with workspace_context(workspace):
            yield SimpleNamespace(archived=False)

    @contextmanager
    def current(self, proof, *, write):
        if self.deny or (write and self.archived):
            raise AccessError(self.deny or "access_denied")
        with workspace_context(proof.workspace_id):
            yield SimpleNamespace(archived=self.archived)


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
        source = await resolve_learning_review_source(env.workspace, pin)
        pin["digest"], pin["source_title"] = source["digest"], source["source_title"]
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


async def _due_check(env, *, answer="B", correct=True, prose=None, scope=None, **seed_changes):
    """A practice-bound review whose check is due and submitted (tx1): a pending link.

    `prose` is the learner's rating for a prose entry (the link then exists after `rate`).
    """
    scope = scope or env.scope
    entry_id, pin, sessions = await _seed(env, **seed_changes)
    rid = publish(env.ledger, scope, entry=entry_id, source=pin)
    scheduled = schedule(env.ledger, rid, scope=scope)
    env.clock.now += DELAY
    if prose is None:
        frozen = env.ledger.submit_check(
            *scope,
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
            *scope,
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
            *scope,
            rid,
            1,
            submitted["version"],
            command_id=f"rate-{rid}",
            rating=prose,
            entry_id=entry_id,
            entry_version=0,
        )
    op = CheckOp.from_frozen(frozen, owner_id=scope[0], review_id=rid, revision=1)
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


async def test_port_recovers_existing_event_when_source_is_temporarily_unreadable(
    port_env, monkeypatch
):
    env = port_env
    check = await _due_check(env)
    store = _store(env)
    store.review(
        check.entry_id,
        check.key,
        0,
        check.op.rating,
        check.op.answer,
        self_report=check.op.self_report,
        origin=check.op.origin,
    )

    def unavailable(*_):
        raise StudySourceUnavailable("source_unavailable")

    monkeypatch.setattr("deeptutor.app.study_review_learning_source._resolve", unavailable)
    result = await _record(env, check)
    assert (result.kind, result.replayed) == ("recorded", True)
    assert len(_events(env, check.entry_id)) == 1
    assert _link(env, check)["state"] == "recorded"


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


async def test_canonical_link_does_not_record_a_mismatched_native_event(port_env):
    from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger

    env = port_env

    def clock():
        return env.clock.now

    env.ledger = StudyReviewLedger(env.tmp_path / "study-reviews-v1.sqlite3", clock=clock)
    check = await _due_check(env)
    _store(env).review(
        check.entry_id,
        check.key,
        0,
        "again",
        "A",
        self_report=check.op.self_report,
        origin=check.op.origin,
    )
    activate_practice_review(env.tmp_path, {env.scope: _store(env).db_path}, clock=clock)
    env.ledger = CanonicalStudyReviewLedger.open_active(env.tmp_path, clock=clock)
    result = await _record(env, check)
    assert (result.kind, result.integrity) == ("transient", "payload_mismatch")
    assert _link(env, check)["state"] == "pending"
    assert len(_events(env, check.entry_id)) == 1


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


async def test_loop_reaches_a_live_link_behind_more_stuck_links_than_one_batch(loop_env):
    """B4 N1: nine gone-account links stay transient; the rotating cursor still records the tenth."""
    from deeptutor.app import study_review

    env = loop_env
    batch = study_review._RECONCILE_BATCH
    gone = [f"gone-{i}" for i in range(batch + 1)]
    env.write_profile(
        members=[_pilot_member(env.workspace)]
        + [_pilot_member(env.workspace, member) for member in gone]
    )
    stuck = []
    for member in gone:  # older than the live link, so they fill the oldest-first batch
        stuck.append(await _due_check(env, scope=(member, env.workspace)))
        env.clock.now += 1
    live = await _due_check(env)
    env.access.gone_owners = set(gone)  # their records are missing: transient, not refused
    env.clock.now += 10
    polls = 0
    while _link(env, live)["state"] == "pending":
        polls += 1
        assert polls <= 3, "the live link starved behind the stuck ones"
        await env.service.reconcile_pending_outcomes()
        assert all(link(env.ledger, each.rid)["state"] == "pending" for each in stuck)
    assert polls == 2  # page one holds eight stuck links, page two the ninth and the live link
    assert _link(env, live)["state"] == "recorded" and len(_events(env, live.entry_id)) == 1
    assert all(_events(env, each.entry_id) == [] for each in stuck)
    # The queue wraps: the next poll starts again from the oldest stuck link.
    seen = []
    real = env.service._reconcile_one

    async def spy(ledger, row):
        seen.append(row["owner_id"])
        return await real(ledger, row)

    env.service._reconcile_one = spy
    await env.service.reconcile_pending_outcomes()
    assert seen == gone[:batch]
    # Once the accounts are readable again every stuck link settles, none left behind.
    env.access.gone_owners = set()
    for _ in range(3):
        await env.service.reconcile_pending_outcomes()
    assert all(link(env.ledger, each.rid)["state"] != "pending" for each in stuck)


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


# -- AC-74: complete verification coverage and the clean-verdict rule (T20) --


def _clone_links(env, check, count, *, state="refused", created_after=None, checked_at=None):
    """`count` synthetic links after `check` in the stable order, copied from its row.

    A refused clone has no Practice event, so it is a clean link; `checked_at` stamps its
    persisted access check. The insert bypasses the ledger on purpose: it builds a cut larger
    than the old 200/1000 bound without running a thousand reviews.
    """
    with sqlite3.connect(env.ledger.path) as raw:
        raw.row_factory = sqlite3.Row
        template = dict(
            raw.execute(
                "SELECT * FROM study_review_check_outcomes WHERE id=?", (check.rid,)
            ).fetchone()
        )
        base = created_after if created_after is not None else template["created_at"]
        for index in range(count):
            row = {
                **template,
                "id": f"synthetic-{index:05d}",
                "revision": 1,
                "native_request_id": f"{index:032x}",
                "state": state,
                "refusal": "native_conflict",
                "pending_answer": None,
                "recorded_at": None,
                "correct": None,
                "native_due_at": None,
                "access_checked_at": checked_at,
                "created_at": base + 1 + index,
                "retain_until": base + 10**7,
            }
            raw.execute(
                f"INSERT INTO study_review_check_outcomes ({','.join(row)}) "
                f"VALUES ({','.join('?' * len(row))})",
                tuple(row.values()),
            )


async def _verify_run(service, limit):
    """Follow `next` to the end; return the pages."""
    pages, after = [], None
    while True:
        page = await service.verify_outcome_links(limit, after)
        pages.append(page)
        after = page["next"]
        if after is None:
            return pages


async def test_verify_pages_a_cut_larger_than_the_old_bound_and_reaches_an_older_pending_link(
    loop_env,
):
    """AC-74 (a), (d): the newest-1000 observation misses an older link that stayed pending and
    resolved late; the complete run reaches it, reports it, and is clean only once it is not
    a finding."""
    env = loop_env
    old = await _due_check(env)  # pending: its link is the oldest of the cut
    _clone_links(env, old, 1205)
    # The old link resolves late, after more links than the old bound were created.
    result = await env.service.port.record(env.workspace, old.pin, old.op, env.ledger)
    assert result.kind == "recorded"
    assert old.rid not in {link["id"] for link in env.ledger.outcome_links(1000)}  # the old bound
    assert env.ledger.outcome_link_count() == 1206

    # Findings run: the recorded link's event is missing in Practice.
    store = _store(env)
    with store.connect() as conn:
        conn.execute(
            "DELETE FROM practice_review_events WHERE request_id=?",
            (old.frozen["native_request_id"],),
        )
    pages = await _verify_run(env.service, 1000)
    assert [page["covered"] for page in pages] == [1000, 1206]
    assert [page["complete"] for page in pages] == [False, True]
    assert pages[0]["next"] is not None and pages[1]["next"] is None
    assert all(page["retained"] == 1206 for page in pages)
    finding = {
        "review_id": old.rid,
        "revision": 1,
        "native_request_id": old.frozen["native_request_id"],
    }
    assert pages[0]["recorded_missing_in_practice"] == [finding]  # the oldest key comes first
    last = pages[-1]
    assert last["run"] == {"checked": 1206, "unreadable": 0, "findings": 1}
    assert [page["clean"] for page in pages] == [False, False]

    # Clean run: the event is back (a restored Practice cut that matches the ledger).
    with sqlite3.connect(env.ledger.path) as raw:
        raw.execute("DELETE FROM study_review_check_outcomes WHERE id=?", (old.rid,))
    clean = await _verify_run(env.service, 1000)
    assert [page["clean"] for page in clean] == [False, True]  # clean only at the end of the run
    assert clean[-1]["run"] == {"checked": 1205, "unreadable": 0, "findings": 0}
    assert clean[-1]["complete"] and clean[-1]["retained"] == 1205


async def test_verify_a_single_page_that_does_not_reach_the_end_is_never_clean(loop_env):
    env = loop_env
    check = await _due_check(env)
    _clone_links(env, check, 5)
    await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    page = await env.service.verify_outcome_links(3)
    assert (page["retained"], page["covered"], page["checked"]) == (6, 3, 3)
    assert page["complete"] is False and page["clean"] is False and page["next"]
    whole = await env.service.verify_outcome_links(1000)
    assert whole["complete"] is True and whole["clean"] is True and whole["next"] is None
    assert (whole["checked"], whole["retained"], whole["covered"]) == (6, 6, 6)


async def test_verify_an_empty_or_all_pending_cut_is_never_clean(loop_env):
    """AC-74: a clean verdict needs checked links greater than zero."""
    env = loop_env
    empty = await env.service.verify_outcome_links()
    assert (empty["retained"], empty["checked"], empty["complete"]) == (0, 0, True)
    assert empty["clean"] is False and empty["run"] == {
        "checked": 0,
        "unreadable": 0,
        "findings": 0,
    }
    await _due_check(env)  # a pending link: skipped, nothing is checked
    pending = await env.service.verify_outcome_links()
    assert (pending["retained"], pending["pending"], pending["checked"]) == (1, 1, 0)
    assert pending["complete"] is True and pending["clean"] is False


async def test_verify_an_unreadable_practice_store_counts_unreadable_and_is_never_clean(
    loop_env, monkeypatch
):
    """AC-74 (c)."""
    env = loop_env
    check = await _due_check(env)
    _clone_links(env, check, 2)
    await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    real = env.service.port.read_event

    def unreadable(owner, workspace, request_id):
        if request_id == f"{1:032x}":
            raise sqlite3.OperationalError("database is locked")
        return real(owner, workspace, request_id)

    monkeypatch.setattr(env.service.port, "read_event", unreadable)
    report = await env.service.verify_outcome_links()
    assert (report["unreadable"], report["checked"]) == (1, 2)
    assert report["complete"] is True and report["clean"] is False
    assert report["run"] == {"checked": 2, "unreadable": 1, "findings": 0}


async def test_verify_refuses_a_cursor_it_did_not_issue(loop_env):
    from deeptutor.app.study_review import InvalidVerifyCursor

    env = loop_env
    for cursor in ("", "not-base64!", "e30=", "WzEsMiwzXQ=="):
        with pytest.raises(InvalidVerifyCursor):
            await env.service.verify_outcome_links(10, cursor)


async def test_verify_refuses_a_cursor_issued_by_another_service(loop_env, monkeypatch):
    from deeptutor.app.study_review import InvalidVerifyCursor

    env = loop_env
    check = await _due_check(env)
    _clone_links(env, check, 2)
    cursor = (await env.service.verify_outcome_links(1))["next"]
    assert cursor

    other = env.make_service(lock=False)
    with pytest.raises(InvalidVerifyCursor):
        await other.verify_outcome_links(1, cursor)

    other_store = StudyReviewLedger(env.tmp_path / "another.sqlite3")
    monkeypatch.setattr(env.service, "ledger", lambda: other_store)
    with pytest.raises(InvalidVerifyCursor):
        await env.service.verify_outcome_links(1, cursor)


async def test_the_revocation_oracle_pages_every_in_scope_link_and_labels_its_coverage(
    loop_env, monkeypatch, caplog
):
    """AC-74: an older pending link resolved late, behind more newer links than one page, is
    still compared against the observed interval; the bounded scan labels scanned of retained."""
    env = loop_env
    await env.service.poll_once()
    check = await _due_check(env)  # the oldest link; its write is forced into the interval below
    env.clock.now += 1
    env.write_profile(members=[])
    await env.service.poll_once()
    (interval,) = env.service.revoked_intervals(*env.scope)
    _clone_links(env, check, 25, checked_at=interval["observed_at"] - 5)
    _force_write_at(env, check, interval["observed_at"] + 0.5)
    monkeypatch.setattr("deeptutor.app.study_review._REVOCATION_SCAN", 10)
    with caplog.at_level(logging.ERROR):
        assert await env.service.revocation_check(env.ledger) == 1  # beyond the newest 10 links
    assert env.service.scan_coverage["revocation_check"] == {
        "scanned": 26,
        "retained": 26,
        "complete": True,
    }
    # A scan bound smaller than the scope is reported as incomplete, never as covered.
    monkeypatch.setattr("deeptutor.app.study_review._REVOCATION_PAGES", 2)
    assert await env.service.revocation_check(env.ledger) == 0
    assert env.service.scan_coverage["revocation_check"] == {
        "scanned": 20,
        "retained": 26,
        "complete": False,
    }
    assert await env.service.revocation_check(env.ledger) == 0
    assert env.service.scan_coverage["revocation_check"] == {
        "scanned": 6,
        "retained": 26,
        "complete": False,
    }
    assert (await env.service.operator_summary())["revocation_check"] == {
        "scanned": 6,
        "retained": 26,
        "complete": False,
    }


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
    assert later["coverage"] == {"scanned": 1, "retained": 1, "complete": True}  # a bounded scan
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


@pytest.mark.parametrize("grace_expired", [False, True])
async def test_close_keeps_the_store_lock_until_an_in_flight_resolver_is_done(
    loop_env, monkeypatch, grace_expired
):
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
    draining = threading.Event()
    real_drain = env.service.port.drain

    def drain(timeout):
        draining.set()  # `close` has reached its wait for the resolver
        return real_drain(timeout)

    env.service.port.drain = drain
    if grace_expired:
        monkeypatch.setattr("deeptutor.app.study_review._CLOSE_DRAIN_SECONDS", 0)
    closing = asyncio.create_task(env.service.close())
    other = env.make_service(lock=False)
    try:
        if grace_expired:
            await closing
        else:
            await _wait(draining)
            assert not closing.done()
        assert env.service.holds_store_lock()
        assert env.service._take_lock() is False
        assert other._take_lock() is False
    finally:
        pause.release.set()
    await closing
    assert await asyncio.to_thread(real_drain, WAIT)
    assert not env.service.holds_store_lock()
    assert _link(env, check)["state"] == "recorded" and len(_events(env, check.entry_id)) == 1
    assert other._take_lock() is True
    await other.close()


@pytest.mark.parametrize("queued_state", ["cancelled", "stopped", "reopened"])
async def test_close_with_a_resolver_queued_for_its_thread(loop_env, monkeypatch, queued_state):
    env = loop_env
    check = await _due_check(env)
    queued, release = asyncio.Event(), asyncio.Event()
    real_to_thread = asyncio.to_thread

    async def defer_resolution(function, *args, **kwargs):
        if function == env.service.port._counted:
            queued.set()
            await release.wait()
        return await real_to_thread(function, *args, **kwargs)

    monkeypatch.setattr(asyncio, "to_thread", defer_resolution)
    monkeypatch.setattr("deeptutor.app.study_review._CLOSE_DRAIN_SECONDS", 0)
    writer = asyncio.create_task(
        env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    )
    await asyncio.wait_for(queued.wait(), WAIT)
    if queued_state == "cancelled":
        writer.cancel()
        with pytest.raises(asyncio.CancelledError):
            await writer
    await env.service.close()
    if queued_state == "reopened":
        assert env.service._take_lock()
    release.set()
    if queued_state != "cancelled":
        assert (await writer).kind == "transient"
    assert env.service.port.drain(0)
    await env.service.close()
    assert not env.service.holds_store_lock()
    assert _link(env, check)["state"] == "pending" and _events(env, check.entry_id) == []


async def test_close_grace_includes_waiting_to_start_the_drain(loop_env, monkeypatch):
    service = loop_env.service
    executor_ready = asyncio.Event()
    real_to_thread = asyncio.to_thread

    async def wait_for_executor(function, *args, **kwargs):
        if function == service.port.drain:
            await executor_ready.wait()
        return await real_to_thread(function, *args, **kwargs)

    monkeypatch.setattr(asyncio, "to_thread", wait_for_executor)
    monkeypatch.setattr("deeptutor.app.study_review._CLOSE_DRAIN_SECONDS", 0.01)
    await asyncio.wait_for(service.close(), timeout=1)
    assert not service.holds_store_lock()


async def _due_notice(env, *, remind=True, question_id="q1", advance=True):
    """A scheduled review whose notice window has opened; the loop has not released it yet."""
    entry_id, pin, _ = await _seed(env, question_id=question_id)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin)
    schedule(env.ledger, rid, remind=remind, scope=env.scope)
    if advance:
        env.clock.now += DELAY + 3600
    return rid


async def test_loop_the_operator_stop_releases_and_suppresses_no_notice(loop_env):
    """FINAL F1 (8.4): `enabled: false` leaves a due notice deferred; re-enabling releases it."""
    env = loop_env
    rid = await _due_notice(env)
    env.write_profile(enabled=False)
    await env.service.poll_once()
    assert notice(env.ledger, rid)["state"] == "deferred"
    env.write_profile(enabled=True)
    await env.service.poll_once()
    assert notice(env.ledger, rid)["state"] == "available"


async def test_loop_shadow_releases_no_notice_but_still_settles_shadow_rows(loop_env):
    """FINAL F1 (11.2 step 1): `due_notices: "shadow"` releases nothing; shadow rows settle."""
    env = loop_env
    deferred = await _due_notice(env, advance=False)
    silent = await _due_notice(env, remind=False, question_id="q-silent")
    env.write_profile(due_notices="shadow")
    await env.service.poll_once()
    assert notice(env.ledger, deferred)["state"] == "deferred"
    states = table(env.ledger, "SELECT id, state FROM study_review_shadow_notices")
    by_review = {row["id"]: row["state"] for row in states}
    assert sorted([by_review[deferred], by_review[silent]]) == ["would_cap", "would_release"]
    env.write_profile(due_notices="visible")
    await env.service.poll_once()
    row = notice(env.ledger, deferred)
    assert row["available_at"] is None  # its opportunity was observed in shadow


async def test_loop_a_member_denied_in_the_poll_has_the_notice_suppressed_never_released(
    loop_env,
):
    """FINAL F1: suppression runs before release, so a denied member's notice never opens."""
    env = loop_env
    rid = await _due_notice(env)
    env.access.deny = "access_denied"
    await env.service.poll_once()
    row = notice(env.ledger, rid)
    assert (row["state"], row["reason"]) == ("suppressed", "access_lost")
    assert row["available_at"] is None and row["available_day"] is None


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


# -- T8 router: the real routes over ASGI, against the real ledger and Practice stores --

ANSWERS = {
    "prose": {
        "question_id": "q2",
        "question": "Explain photosynthesis.",
        "question_type": "short_answer",
        "options": {},
        "correct_answer": "Light becomes chemical energy.",
    },
}
BASE = "/api/study-reviews"


@pytest.fixture
def route_env(loop_env, monkeypatch, tmp_path):
    env = loop_env
    app = FastAPI()
    app.state.application_container = SimpleNamespace(
        study_reviews=env.service, responsibility_owner=SimpleNamespace(profile=None)
    )
    app.include_router(study_reviews.router)
    app.include_router(continue_targets.router)

    async def signed_in(request: Request):
        device = "dev" if request.headers.get("x-device") else None
        return SimpleNamespace(
            device_credential_id=device, role=request.headers.get("x-role", "learner")
        )

    async def admin(request: Request):
        if request.headers.get("x-role") != "admin":
            raise HTTPException(403, "Admin access required")
        return SimpleNamespace(device_credential_id=None, role="admin")

    app.dependency_overrides[auth_router.require_auth] = signed_in
    app.dependency_overrides[auth_router.require_admin] = admin

    def capture(request, payload):
        if request.headers.get("x-device"):
            raise AccessError("authentication_required")
        return SimpleNamespace(
            principal_id=request.headers.get("x-user", OWNER),
            workspace_id=request.headers.get("x-space", env.workspace),
        )

    monkeypatch.setattr(study_reviews, "_capture", capture)
    where = SimpleNamespace(workspace=env.workspace)

    class Sessions:
        async def list_sessions(self, **_):
            return []

        async def get_session(self, _):
            return None

    monkeypatch.setattr(continue_targets, "current_workspace_id", lambda: where.workspace)
    monkeypatch.setattr(
        continue_targets,
        "get_workspace_scope",
        lambda: SimpleNamespace(archived=env.access.archived),
    )
    monkeypatch.setattr(
        continue_targets, "_places", lambda: ResumePlaces(tmp_path / "places.sqlite3")
    )
    monkeypatch.setattr(continue_targets, "get_session_store", Sessions)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    return SimpleNamespace(**vars(env), client=client, app=app, where=where)


def _who(user=None, space=None, role=None, device=None):
    names = {"x-user": user, "x-space": space, "x-role": role, "x-device": device}
    return {key: value for key, value in names.items() if value is not None}


async def _get(env, path, params=None, **who):
    return await env.client.get(path, params=params, headers=_who(**who))


async def _post(env, path, body, **who):
    return await env.client.post(path, json=body, headers=_who(**who))


async def _routed(env, *, due=True, release=True, remind=True, prose=False, **seed_changes):
    """A practice-bound review of a fresh Practice entry, scheduled (and by default due, with
    its notice released), ready for the router to take the check."""
    if prose:
        seed_changes = {**ANSWERS["prose"], **seed_changes}
    entry_id, pin, sessions = await _seed(env, **seed_changes)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin)
    scheduled = schedule(env.ledger, rid, remind=remind, scope=env.scope)
    if due:
        env.clock.now += DELAY + 3600  # 08:20 on Tuesday, inside the notice window
    if release:
        env.ledger.release_due_notices()
    return SimpleNamespace(
        rid=rid,
        entry_id=entry_id,
        pin=pin,
        sessions=sessions,
        scheduled=scheduled,
        path=f"{BASE}/{rid}/guided",
    )


async def _state(env, review, **who):
    response = await _get(env, review.path, {"revision": 1}, **who)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize("entry", ["due_checks", "continue", "direct"])
async def test_route_check_open_replays_its_disposition_and_keeps_notice_state(route_env, entry):
    env = route_env
    review = await _routed(env, release=False)
    assert (await _state(env, review))["phase"] == "due"
    path = f"{review.path}/open"
    body = {"command_id": str(uuid4()), "revision": 1, "entry": entry}
    first = await _post(env, path, body)
    assert first.status_code == 200 and first.json() == {"counted": False}

    env.ledger.release_due_notices()
    assert (await _post(env, path, body)).json() == {"counted": False}
    opened = {**body, "command_id": str(uuid4())}
    assert (await _post(env, path, opened)).json() == {"counted": True}
    assert (await _post(env, path, opened)).json() == {"counted": True}
    assert (await _post(env, path, {**opened, "command_id": str(uuid4())})).json() == {
        "counted": False
    }
    receipt = await _get(env, f"{BASE}/commands/{opened['command_id']}")
    assert receipt.status_code == 200 and receipt.json()["action"] == f"check_open:{entry}"
    assert notice(env.ledger, review.rid)["state"] == "available"
    env.access.deny = "access_denied"
    assert (await _post(env, path, {**body, "command_id": str(uuid4())})).status_code == 404


@pytest.mark.parametrize(
    ("available", "opened", "missing", "verdict"),
    [(22, 3, 0, "tripped"), (22, 3, 2, "incomplete"), (12, 3, 0, "insufficient")],
)
async def test_route_d6_window_verdict_survives_privacy_suppression(
    route_env, monkeypatch, available, opened, missing, verdict
):
    env = route_env
    counts = {
        "available": available,
        "opened": opened,
        "missing_receipt": missing,
        "retired_in_window": 0,
        "by_entry": {"due_checks": 1, "continue": 1, "direct": 1},
    }
    monkeypatch.setattr(env.ledger, "notice_open_counts", lambda *_: counts, raising=False)
    monkeypatch.setattr(env.ledger, "eligible_check_links", lambda *_: [], raising=False)
    path = f"{BASE}/operator/summary"
    bounds = {"since": env.clock.now - 100, "until": env.clock.now + 100}
    response = await _get(env, path, bounds, role="admin")
    assert response.status_code == 200
    measure = response.json()["due_check_opens"]
    assert measure["verdict"] == verdict
    assert measure["available"] == available and measure["opened"] is None
    assert measure["share"] is None
    for invalid in ({"since": bounds["since"]}, {"since": 20, "until": 10}):
        assert (await _get(env, path, invalid, role="admin")).status_code == 422


@pytest.mark.parametrize("order", [(2, 1), (1, 2)])
async def test_two_authorized_revisions_record_two_native_events_but_one_d6_observation(
    route_env, order
):
    """AC-57/75: the evidence count is about a scoped item, not about receipt volume."""
    env = route_env
    entry, pin, _ = await _seed(env)
    rid = publish(env.ledger, env.scope, entry=entry, source=pin)
    result = env.ledger.get(*env.scope, rid, 1)["result"]
    schedule(env.ledger, rid, scope=env.scope)
    env.ledger.action(*env.scope, rid, 1, "request_changes", note="Explain it again")
    run = env.ledger.claim({env.scope})
    assert run is not None and run["revision"] == 2
    lease = (rid, 2, run["lease_id"])
    assert env.ledger.checkpoint(*lease, phase="verifying", draft={"recap": "Draft"})
    assert env.ledger.finish(*lease, state="ready", result=result)
    schedule(env.ledger, rid, scope=env.scope, revision=2)
    assert notice(env.ledger, rid)["reason"] == "superseded_by_revision"
    env.clock.now += DELAY + 3600
    since = env.clock.now - 1
    path = f"{BASE}/{rid}/guided"

    for index, revision in enumerate(order):
        view = await _get(env, path, {"revision": revision})
        assert view.status_code == 200 and view.json()["phase"] == "due"
        command = {**_check(view.json()), "revision": revision}
        recorded = await _post(env, path, command)
        assert recorded.status_code == 200, recorded.text
        assert recorded.json()["outcome"]["state"] == "recorded"
        snapshot = _store(env).state(entry)
        replay = await _post(env, path, command)
        assert replay.status_code == 200 and replay.json()["outcome"] == recorded.json()["outcome"]
        assert _store(env).state(entry) == snapshot
        assert len(_events(env, entry)) == index + 1
        (link_row,) = table(
            env.ledger,
            "SELECT native_request_id FROM study_review_check_outcomes WHERE id=? AND revision=?",
            rid,
            revision,
        )
        event = _store(env).read_event(link_row["native_request_id"])
        provenance = event["outcome"]["origin"]
        assert provenance["revision"] == revision and provenance["delay_s"] >= DELAY
        assert provenance["reference_access"] == "retrievable"
        assert bool(provenance["preceded_by_native"]) is (index > 0)
        env.clock.now += 1

    events = _events(env, entry)
    assert len(events) == 2
    first = env.ledger.outcome(*env.scope, rid, 2)
    older = env.ledger.outcome(*env.scope, rid, 1)
    assert first["state"] == older["state"] == "recorded"
    assert len({row["request_id"] for row in events}) == 2
    provenance = (
        "SELECT preceded_by_native FROM study_review_check_outcomes WHERE id=? AND revision=?"
    )
    first_link = table(env.ledger, provenance, rid, order[0])
    second_link = table(env.ledger, provenance, rid, order[1])
    assert first_link == [{"preceded_by_native": 0}]
    assert second_link == [{"preceded_by_native": 1}]
    summary = await env.service.operator_summary(since=since, until=env.clock.now)
    assert summary["eligible_checks"]["observations"] == 1
    assert summary["eligible_checks"]["later_checks"] == 1


def _check(state, answer="B", **fields):
    return {
        "revision": 1,
        "version": state["version"],
        "action": "check",
        "command_id": str(uuid4()),
        "answer": answer,
        **fields,
    }


def _guided_receipts(env):
    return table(env.ledger, "SELECT * FROM study_review_receipts WHERE action LIKE 'guided:%'")


def _origin_events(env, entry_id):
    store = _store(env)
    with store.connect() as conn:
        return conn.execute(
            "SELECT count(*) FROM practice_review_events WHERE entry_id=?"
            " AND json_extract(outcome_json,'$.origin') IS NOT NULL",
            (entry_id,),
        ).fetchone()[0]


async def test_route_a_practice_review_runs_the_journey_and_records_one_event(route_env):
    """AC-1 and AC-2: binding, schedule with reminder, due, check, replay."""
    env = route_env
    entry_id, pin, _ = await _seed(env)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin)
    path = f"{BASE}/{rid}/guided"
    first = await _get(env, path, {"revision": 1})
    assert first.status_code == 200 and first.headers["cache-control"] == "private, no-store"
    state = first.json()
    assert (state["binding"], state["phase"], state["version"], state["total"]) == (
        "practice",
        "question",
        0,
        1,
    )
    assert table(env.ledger, "SELECT * FROM study_review_guidance") == []  # a read creates no row
    revealed = (await _post(env, path, {"revision": 1, "version": 0, "action": "reveal"})).json()
    assert revealed["phase"] == "comparison" and revealed["used_help"]
    advance = {
        "revision": 1,
        "version": revealed["version"],
        "action": "advance",
        "remind": True,
        "window": WINDOW,
    }
    scheduled = (await _post(env, path, advance)).json()
    assert (scheduled["phase"], scheduled["remind"], scheduled["window"]) == (
        "scheduled",
        True,
        WINDOW,
    )
    assert scheduled["notice"]["state"] == "deferred"  # due 07:20, the window opens at 08:00
    assert scheduled["scheduled_at"] == scheduled["due_at"] - DELAY

    env.clock.now += DELAY + 3600  # 08:20 on Tuesday, inside the window
    env.ledger.release_due_notices()
    due = await _state(env, SimpleNamespace(path=path))
    assert due["phase"] == "due" and due["notice"]["state"] == "available"
    assert due["question"] == "Which gas is released?"
    assert due["check"] == {
        "kind": "objective",
        "options": {"A": "Nitrogen", "B": "Oxygen", "C": "Neon", "D": "Argon"},
        "multi": False,
    }
    for hidden in ("title", "source_title", "source_label", "source_href", "hint", "answer"):
        assert due[hidden] is None
    assert due["reference"] is None and due["outcome"] is None and due["practised_at"] is None

    body = _check(due, "B", confidence=3)
    done = await _post(env, path, body)
    assert done.status_code == 200, done.text
    view = done.json()
    assert (view["phase"], view["answer"], view["reference"]) == ("checked", "B", "B. Oxygen")
    assert view["question"] == "Which gas is released?"
    assert view["outcome"]["state"] == "recorded"
    assert (view["outcome"]["rating"], view["outcome"]["correct"]) == ("good", True)
    assert view["outcome"]["self_report"] is False and view["outcome"]["native_due_at"]
    assert view["notice"]["state"] == "acknowledged" and view["needs_rating"] is False
    row = link(env.ledger, rid)
    assert (row["state"], row["correct"], row["rating"], row["late"], row["confidence"]) == (
        "recorded",
        1,
        "good",
        0,
        3,
    )
    assert row["pending_answer"] is None and row["access_checked_at"] is not None
    assert len(_events(env, entry_id)) == 1 and _origin_events(env, entry_id) == 1
    assert _store(env).state(entry_id)["last_review"]["origin"]["kind"] == "guided_check"
    guidance = table(env.ledger, "SELECT phase FROM study_review_guidance WHERE id=?", rid)
    assert guidance == [{"phase": "checked"}]

    replay = await _post(env, path, body)  # AC-2: same command, same payload
    assert replay.status_code == 200 and replay.json() == view
    assert len(_events(env, entry_id)) == 1 and link(env.ledger, rid) == row
    changed = await _post(env, path, {**body, "answer": "A"})
    assert changed.status_code == 409
    assert len(_events(env, entry_id)) == 1


async def test_route_a_wrong_option_records_again_with_the_short_relearning_step(route_env):
    """AC-26."""
    env = route_env
    review = await _routed(env)
    done = await _post(env, review.path, _check(await _state(env, review), "A"))
    outcome = done.json()["outcome"]
    assert (outcome["state"], outcome["rating"], outcome["correct"]) == ("recorded", "again", False)
    key = link(env.ledger, review.rid)["native_request_id"]
    event = _store(env).read_event(key)
    assert (
        event["rating"] == "again" and 500 < outcome["native_due_at"] - event["reviewed_at"] < 700
    )


async def test_route_a_prose_check_waits_for_the_learners_rating(route_env):
    """AC-25."""
    env = route_env
    review = await _routed(env, prose=True)
    due = await _state(env, review)
    assert due["check"] == {"kind": "prose", "options": None, "multi": False}
    submitted = await _post(env, review.path, _check(due, "It absorbs light"))
    assert submitted.status_code == 200, submitted.text
    view = submitted.json()
    assert (view["phase"], view["needs_rating"], view["outcome"]) == ("submitted", True, None)
    assert view["reference"] == "Light becomes chemical energy."
    assert view["notice"]["state"] == "acknowledged"
    assert _events(env, review.entry_id) == [] and link(env.ledger, review.rid) is None

    rate = {
        "revision": 1,
        "version": view["version"],
        "action": "rate",
        "command_id": str(uuid4()),
        "rating": "hard",
    }
    rated = await _post(env, review.path, rate)
    assert rated.status_code == 200, rated.text
    outcome = rated.json()["outcome"]
    assert (outcome["state"], outcome["rating"], outcome["correct"], outcome["self_report"]) == (
        "recorded",
        "hard",
        None,
        True,
    )
    assert rated.json()["phase"] == "checked" and rated.json()["needs_rating"] is False
    assert (
        _store(env).read_event(link(env.ledger, review.rid)["native_request_id"])["outcome"][
            "self_report"
        ]
        is True
    )
    again = await _post(
        env, review.path, {**rate, "version": rated.json()["version"], "command_id": str(uuid4())}
    )
    assert again.status_code == 409
    assert (await _post(env, review.path, rate)).json() == rated.json()  # replay of the first
    assert len(_events(env, review.entry_id)) == 1


async def test_route_a_confidence_on_a_prose_check_is_409_and_writes_nothing(route_env):
    """B5 m6: the prose path never stores it, so it is refused rather than dropped."""
    env = route_env
    review = await _routed(env, prose=True)
    due = await _state(env, review)
    receipts = table(env.ledger, "SELECT * FROM study_review_receipts")
    refused = await _post(env, review.path, _check(due, "Light becomes energy.", confidence=3))
    assert refused.status_code == 409
    assert table(env.ledger, "SELECT * FROM study_review_receipts") == receipts
    assert link(env.ledger, review.rid) is None and _events(env, review.entry_id) == []
    allowed = await _post(env, review.path, _check(due, "Light becomes energy."))
    assert allowed.status_code == 200 and allowed.json()["needs_rating"] is True


async def test_route_two_clients_one_submits_and_the_other_gets_409_and_the_result(route_env):
    """AC-14: the second device sees the recorded result and exactly one event exists."""
    env = route_env
    review = await _routed(env)
    due = await _state(env, review)
    first = await _post(env, review.path, _check(due, "B"))
    assert first.status_code == 200
    second = await _post(env, review.path, _check(due, "B"))
    assert second.status_code == 409
    refetch = await _state(env, review)
    assert refetch["phase"] == "checked" and refetch["submitted_at"] is not None
    assert refetch["outcome"]["state"] == "recorded"
    assert len(_events(env, review.entry_id)) == 1


async def test_route_a_check_in_a_review_bound_before_native_check_went_off_still_records(
    route_env, monkeypatch
):
    """AC-17: A stays practice-bound, B starts private, and a pending link of A reconciles."""
    env = route_env
    a = await _routed(env)
    b_entry, b_pin, _ = await _seed(env, question_id="q-b")
    b_id = publish(env.ledger, env.scope, entry=b_entry, source=b_pin)
    env.write_profile(native_check=False)
    started = await _post(
        env, f"{BASE}/{b_id}/guided", {"revision": 1, "version": 0, "action": "reveal"}
    )
    assert started.status_code == 200 and started.json()["binding"] == "private"
    assert table(env.ledger, "SELECT binding FROM study_review_guidance WHERE id=?", b_id) == [
        {"binding": "private"}
    ]

    real = PracticeStore.review
    failures = []

    def once(*args, **kwargs):
        if not failures:
            failures.append(True)
            raise sqlite3.OperationalError("database is locked")
        return real(*args, **kwargs)

    monkeypatch.setattr(PracticeStore, "review", once)
    due = await _state(env, a)
    assert due["binding"] == "practice"
    pending = await _post(env, a.path, _check(due, "B"))
    assert pending.status_code == 200 and pending.json()["outcome"]["state"] == "pending"
    assert pending.json()["phase"] == "submitted" and _events(env, a.entry_id) == []
    env.clock.now += 11
    assert await env.service.reconcile_pending_outcomes() == 1
    assert link(env.ledger, a.rid)["state"] == "recorded"
    assert (await _state(env, a))["outcome"]["state"] == "recorded"
    assert len(_events(env, a.entry_id)) == 1


async def test_route_an_unreadable_practice_store_is_503_and_nothing_is_written(route_env):
    """AC-23."""
    env = route_env
    review = await _routed(env)
    due = await _state(env, review)
    with workspace_context(env.workspace):
        get_path_service().get_chat_history_db().unlink()
    refused = await _post(env, review.path, _check(due, "B"))
    assert refused.status_code == 503
    assert refused.json()["detail"] == {
        "code": "native_source_unavailable",
        "message": "Practice is temporarily unavailable. Your check is still due.",
    }
    assert link(env.ledger, review.rid) is None
    assert _guided_receipts(env) == []
    guidance = table(env.ledger, "SELECT phase, version FROM study_review_guidance")
    assert guidance == [{"phase": "scheduled", "version": due["version"]}]
    assert (await _get(env, review.path, {"revision": 1})).status_code == 503


async def test_route_the_stale_notice_write_waits_for_an_enabled_pilot(route_env):
    """FINAL F1: a read under `enabled: false` omits a withdrawn notice and suppresses nothing."""
    env = route_env
    before = await _routed(env)
    _edit_question(before)
    env.write_profile(enabled=False)
    assert (await _get(env, f"{BASE}/notices")).json() == {"items": [], "count": 0}
    assert notice(env.ledger, before.rid)["state"] == "available"  # a stop writes nothing (8.4)
    env.write_profile(enabled=True)
    assert (await _get(env, f"{BASE}/notices")).json() == {"items": [], "count": 0}
    assert notice(env.ledger, before.rid)["reason"] == "stale"


async def test_route_an_edited_entry_withdraws_the_review_or_refuses_the_link(route_env):
    """AC-4: edited before due, and edited after tx1 before the write."""
    env = route_env
    before = await _routed(env)
    assert [item["review_id"] for item in (await _get(env, f"{BASE}/notices")).json()["items"]] == [
        before.rid
    ]
    _edit_question(before)
    assert (await _get(env, before.path, {"revision": 1})).status_code == 404
    listed = await _get(env, f"{BASE}/notices")
    assert listed.json() == {"items": [], "count": 0}
    assert (notice(env.ledger, before.rid)["state"], notice(env.ledger, before.rid)["reason"]) == (
        "suppressed",
        "stale",
    )
    assert _events(env, before.entry_id) == [] and link(env.ledger, before.rid) is None

    after = await _routed(env, question_id="q-after")
    due = await _state(env, after)
    env.service._crash = lambda label: _edit_question(after) if label == "after_tx1" else None
    done = await _post(env, after.path, _check(due, "B"))
    assert done.status_code == 404  # the review is withdrawn by the time the reply is built
    assert _events(env, after.entry_id) == []
    row = link(env.ledger, after.rid)
    assert (row["state"], row["refusal"], row["pending_answer"]) == (
        "refused",
        "native_conflict",
        None,
    )
    guidance = table(env.ledger, "SELECT phase FROM study_review_guidance WHERE id=?", after.rid)
    assert guidance == [{"phase": "checked"}]
    assert (await _get(env, after.path, {"revision": 1})).status_code == 404


async def test_route_a_native_review_before_the_check_is_preceded_and_counted_once(route_env):
    """AC-5."""
    env = route_env
    review = await _routed(env)
    _store(env).review(review.entry_id, "native-1", 0, "good", "B")
    assert await env.service.native_sweep() == 1
    assert notice(env.ledger, review.rid)["reason"] == "superseded_by_native"
    due = await _state(env, review)
    assert due["phase"] == "due" and due["practised_at"] is not None
    assert due["notice"] == {
        "state": "suppressed",
        "reason": "superseded_by_native",
        "available_at": due["notice"]["available_at"],
    }
    done = await _post(env, review.path, _check(due, "B"))
    assert done.status_code == 200, done.text
    assert done.json()["outcome"]["preceded_by_native"] is True
    assert link(env.ledger, review.rid)["entry_version"] == 1  # the current version, not 0
    assert len(_events(env, review.entry_id)) == 2 and _origin_events(env, review.entry_id) == 1
    assert _store(env).state(review.entry_id)["version"] == 2


_BAD_COMMANDS = [
    ({"action": "help", "answer": "x"}, "help takes nothing"),
    ({"action": "reveal", "confidence": 2}, "reveal takes nothing"),
    ({"action": "advance", "rating": "good"}, "advance takes only remind and window"),
    ({"action": "advance", "remind": True}, "a reminder needs its hours"),
    ({"action": "answer"}, "an answer is needed"),
    ({"action": "answer", "answer": "x", "confidence": 2}, "confidence belongs to check"),
    ({"action": "check", "answer": "x", "rating": "good"}, "check takes no rating"),
    ({"action": "check", "answer": "x", "confidence": 5}, "confidence is 1 to 4"),
    ({"action": "check", "answer": "x", "confidence": True}, "confidence is a strict integer"),
    ({"action": "check", "answer": "   "}, "a blank answer"),
    ({"action": "check", "answer": "a\0b"}, "a NUL in the answer"),
    ({"action": "rate"}, "a rating is needed"),
    ({"action": "rate", "rating": "great"}, "an unknown rating"),
    ({"action": "rate", "rating": "good", "answer": "x"}, "rate takes no answer"),
    ({"action": "self_assess"}, "a self-assessment is needed"),
    ({"action": "self_assess", "self_assessment": "mostly"}, "an unknown self-assessment"),
    ({"action": "remind"}, "remind needs a choice"),
    ({"action": "remind", "remind": True}, "remind on needs hours"),
    ({"action": "remind", "remind": False, "window": WINDOW}, "remind off takes no hours"),
    ({"action": "remind", "remind": True, "window": {**WINDOW, "tz": "Mars/Base"}}, "unknown zone"),
    ({"action": "remind", "remind": True, "window": {**WINDOW, "end": 520}}, "under an hour"),
    ({"action": "remind", "remind": True, "window": {**WINDOW, "start": 1500}}, "out of the day"),
    ({"action": "help", "item_id": "wrong"}, "an unknown field"),
    ({"action": "help", "command_id": "not-a-uuid"}, "a command id that is no UUID"),
    ({"action": "reveal", "answer": None}, "an explicit null is still a field the action refuses"),
]


@pytest.mark.parametrize(
    "fields", [fields for fields, _ in _BAD_COMMANDS], ids=[why for _, why in _BAD_COMMANDS]
)
async def test_route_the_field_matrix_is_a_422_before_anything_is_written(route_env, fields):
    env = route_env
    review = await _routed(env, due=False, release=False)
    state = await _state(env, review)
    refused = await _post(env, review.path, {"revision": 1, "version": state["version"], **fields})
    assert refused.status_code == 422, refused.text
    after = await _state(env, review)
    assert after == state and _guided_receipts(env) == []


async def test_route_a_value_error_of_the_ledger_is_a_422_never_a_500(route_env, monkeypatch):
    env = route_env
    review = await _routed(env, due=False, release=False)
    state = await _state(env, review)

    def invalid(*args, **kwargs):
        raise ValueError("A reminder needs its hours")

    monkeypatch.setattr(StudyReviewLedger, "guided_action", invalid)
    refused = await _post(
        env,
        review.path,
        {"revision": 1, "version": state["version"], "action": "remind", "remind": False},
    )
    assert refused.status_code == 422
    assert refused.json()["detail"] == "This command is not valid for this review."


async def test_route_a_practice_check_and_a_rating_need_a_command_id(route_env):
    env = route_env
    review = await _routed(env)
    due = await _state(env, review)
    body = _check(due, "B")
    del body["command_id"]
    refused = await _post(env, review.path, body)
    assert refused.status_code == 422
    assert link(env.ledger, review.rid) is None and _events(env, review.entry_id) == []
    # The unchanged web client sends no command id for the private actions: they still work.
    assert (
        await _post(env, review.path, {"revision": 1, "version": due["version"], "action": "help"})
    ).status_code == 409


async def test_route_a_rating_on_a_private_review_and_a_confidence_on_a_private_check_are_409(
    route_env,
):
    env = route_env
    env.write_profile(native_check=False)
    entry_id, pin, _ = await _seed(env)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin, result=RESULT)
    path = f"{BASE}/{rid}/guided"
    started = (await _post(env, path, {"revision": 1, "version": 0, "action": "reveal"})).json()
    assert started["binding"] == "private"
    rate = {
        "revision": 1,
        "version": started["version"],
        "action": "rate",
        "rating": "good",
        "command_id": str(uuid4()),
    }
    assert (await _post(env, path, rate)).status_code == 409
    schedule_state = await _post(
        env, path, {"revision": 1, "version": started["version"], "action": "advance"}
    )
    assert schedule_state.status_code == 200, schedule_state.text
    state = schedule_state.json()
    # Walk the private review to its due check with plain actions.
    while state["phase"] in {"question", "comparison"}:
        action = "reveal" if state["phase"] == "question" else "advance"
        state = (
            await _post(env, path, {"revision": 1, "version": state["version"], "action": action})
        ).json()
    assert state["phase"] == "scheduled"
    env.clock.now += DELAY + 60
    due = await _state(env, SimpleNamespace(path=path))
    assert due["phase"] == "due" and due["binding"] == "private" and due["check"] is None
    with_confidence = await _post(env, path, _check(due, "mine", confidence=2))
    assert with_confidence.status_code == 409
    done = await _post(env, path, {**_check(due, "mine"), "command_id": None})
    assert done.status_code == 200 and done.json()["phase"] == "checked"
    assert link(env.ledger, rid) is None and _events(env, entry_id) == []  # no Practice write


async def test_route_a_check_before_it_is_due_is_409_and_reads_no_practice(route_env, monkeypatch):
    env = route_env
    review = await _routed(env, due=False, release=False)
    state = await _state(env, review)
    reads = []
    real = PracticeStore.read_check_item
    monkeypatch.setattr(
        PracticeStore,
        "read_check_item",
        lambda self, entry: reads.append(entry) or real(self, entry),
    )
    early = await _post(env, review.path, _check(state, "B"))
    assert early.status_code == 409 and reads == []
    assert link(env.ledger, review.rid) is None


async def test_route_a_process_without_the_store_lock_refuses_check_and_rate_before_tx1(route_env):
    """AC-64 route part: only the process holding `study-reviews.lock` writes Practice."""
    env = route_env
    review = await _routed(env)
    prose = await _routed(env, prose=True, question_id="q-prose")
    due = await _state(env, review)
    env.service._release_lock()
    assert not env.service.holds_store_lock()
    refused = await _post(env, review.path, _check(due, "B"))
    assert refused.status_code == 503
    assert refused.json()["detail"] == "Study review is temporarily unavailable."
    assert link(env.ledger, review.rid) is None and _events(env, review.entry_id) == []
    assert _guided_receipts(env) == []
    refused_prose = await _post(env, prose.path, _check(await _state(env, prose), "x"))
    assert refused_prose.status_code == 503
    assert table(env.ledger, "SELECT phase FROM study_review_guidance WHERE id=?", prose.rid) == [
        {"phase": "scheduled"}
    ]
    assert (await _get(env, review.path, {"revision": 1})).status_code == 200  # reads still work
    assert env.service._take_lock()
    assert (await _post(env, review.path, _check(due, "B"))).status_code == 200


@pytest.mark.parametrize("reopen", [False, True])
async def test_route_close_during_a_practice_read_refuses_before_tx1(
    route_env, monkeypatch, reopen
):
    env = route_env
    review = await _routed(env)
    command = _check(await _state(env, review))
    reading, release = asyncio.Event(), asyncio.Event()
    read = env.service.port.check_item

    async def pause(*args):
        item = await read(*args)
        reading.set()
        await release.wait()
        return item

    monkeypatch.setattr(env.service.port, "check_item", pause)
    request = asyncio.create_task(_post(env, review.path, command))
    try:
        await asyncio.wait_for(reading.wait(), WAIT)
        await env.service.close()
        if reopen:
            assert env.service._take_lock()
    finally:
        release.set()
    refused = await request
    assert refused.status_code == 503
    assert link(env.ledger, review.rid) is None and _events(env, review.entry_id) == []
    assert _guided_receipts(env) == []
    await env.service.close()


async def test_route_a_replay_writes_nothing_even_when_practice_is_down(route_env, monkeypatch):
    env = route_env
    review = await _routed(env)
    body = _check(await _state(env, review), "B")
    first = await _post(env, review.path, body)
    assert first.status_code == 200
    reads, writes = [], []
    real_read, real_review = PracticeStore.read_check_item, PracticeStore.review
    monkeypatch.setattr(
        PracticeStore, "read_check_item", lambda self, e: reads.append(e) or real_read(self, e)
    )
    monkeypatch.setattr(
        PracticeStore,
        "review",
        lambda self, *a, **k: writes.append(a) or real_review(self, *a, **k),
    )
    with workspace_context(env.workspace):
        database = get_path_service().get_chat_history_db()
        held = database.with_name("held.db")
        database.rename(held)
        # Practice is unreadable now: the replay is neither a new write nor a new read of the
        # item, and it claims no result it cannot confirm.
        unavailable = await _post(env, review.path, body)
        assert unavailable.status_code == 503
        assert unavailable.json()["detail"] == "Study review is temporarily unavailable."
        assert reads == [] and writes == []
        held.rename(database)
    replay = await _post(env, review.path, body)
    assert replay.status_code == 200 and replay.json() == first.json()
    assert writes == []  # the projection reads the key back; the replay writes nothing
    assert len(_events(env, review.entry_id)) == 1


_ROUTES = {
    "guided_get": ("GET", "{guided}", None),
    "guided_post": ("POST", "{guided}", "help"),
    "detail": ("GET", "{review}", None),
    "download": ("GET", "{review}/download", None),
    "notices": ("GET", "notices", None),
    "acknowledge": ("POST", "notices/{notice}/acknowledge", "ack"),
    "stop": ("POST", "notices/{notice}/stop", "stop"),
    "commands": ("GET", "commands/{command}", None),
}


async def _every_route(env, review, command, **who):
    """Every protected study-review route for one review, with the status each one answers."""
    notice_id = notice(env.ledger, review.rid)["notice_id"]
    statuses = {}
    for name, (method, path, body) in _ROUTES.items():
        url = f"{BASE}/" + path.format(
            guided=f"{review.rid}/guided",
            review=review.rid,
            notice=notice_id,
            command=command,
        )
        params = {"revision": 1} if "{review}" in _ROUTES[name][1] or name == "guided_get" else None
        if method == "GET":
            response = await _get(env, url, params, **who)
        else:
            payload = {
                "help": {"revision": 1, "version": 99, "action": "help"},
                "ack": {"command_id": str(uuid4()), "reason": "opened"},
                "stop": {"command_id": str(uuid4())},
            }[body]
            response = await _post(env, url, payload, **who)
        statuses[name] = response
    return statuses


async def test_route_every_protected_route_is_a_generic_404_for_a_device_credential(route_env):
    """AC-32 (and the device part of AC-9)."""
    env = route_env
    review = await _routed(env)
    done = await _post(env, review.path, _check(await _state(env, review), "B"))
    command = _guided_receipts(env)[0]["command_id"]
    ok = await _every_route(env, review, command)
    assert all(response.status_code in {200, 409} for response in ok.values()), {
        name: response.status_code for name, response in ok.items()
    }
    for name, response in (await _every_route(env, review, command, device="dev")).items():
        assert response.status_code == 404, name
        assert response.json() == {"detail": "This review is unavailable."}, name
    assert (await _get(env, "/api/continue", device="dev")).status_code == 404
    assert done.status_code == 200


def _remove_member(env):
    env.write_profile(members=[])


def _deny_account(env):
    env.access.deny = "access_denied"


def _age_refuse(env):
    env.service._age_refused = lambda account: True


def _archive(env):
    env.access.archived = True


@pytest.mark.parametrize(
    "cause",
    [_remove_member, _deny_account, _age_refuse, _archive],
    ids=["removed_from_pilot", "account_denied_or_policy", "age_refused", "archived_workspace"],
)
async def test_route_after_a_revocation_is_observed_every_protected_read_is_a_404(route_env, cause):
    """AC-8, AC-9, AC-50 and AC-67 (d): no protected projection once access is gone."""
    env = route_env
    review = await _routed(env)
    done = await _post(env, review.path, _check(await _state(env, review), "B"))
    assert done.status_code == 200
    command = _guided_receipts(env)[0]["command_id"]
    cause(env)
    await env.service.poll_once()
    for name, response in (await _every_route(env, review, command)).items():
        assert response.status_code == 404, name
        assert response.json() == {"detail": "This review is unavailable."}, name
    availability = (await _get(env, f"{BASE}/availability")).json()
    assert availability["enabled"] is False
    continued = await _get(env, "/api/continue")
    if cause is _archive:
        assert continued.status_code == 404  # no Continue target at all for an archived space
    else:
        assert continued.status_code == 200 and continued.json() == {"items": []}
    # Native Practice is untouched by S1 (the pilot adds no Practice route and changes none), so
    # its own archive behaviour is not re-tested through an HTTP route here; the store is read
    # directly to show the review's revocation never reached the Practice entry.
    assert _store(env).state(review.entry_id)["review_count"] == 1


async def test_route_availability_names_the_reason_only_to_an_admin(route_env):
    """AC-33 and section 6.6."""
    env = route_env
    member = (await _get(env, f"{BASE}/availability")).json()
    assert member == {"enabled": True, "can_prepare": True, "reason": ""}
    stranger = (await _get(env, f"{BASE}/availability", user="someone-else")).json()
    assert stranger == {"enabled": False, "can_prepare": False, "reason": "not_member"}
    pilot_file = env.home / "data" / "system" / "aven" / "study-review-pilot.json"
    saved = pilot_file.read_bytes()
    pilot_file.unlink()  # no pilot on this home: nothing is opened and nothing is explained
    opened = []
    env.service.owner = SimpleNamespace(study_review_ledger=lambda: opened.append(1))
    no_pilot = (await _get(env, f"{BASE}/availability", role="admin")).json()
    assert no_pilot == {"enabled": False, "can_prepare": False, "reason": "not_member"}
    assert opened == []
    pilot_file.write_bytes(saved)
    env.service.owner = SimpleNamespace(study_review_ledger=lambda: env.ledger)

    second = env.make_service(lock=False)
    second.start()  # the lock is held by the first service: a loop-less process
    assert second._worker is None and second.availability_reason() == "unsupported_topology"
    env.app.state.application_container.study_reviews = second
    learner = (await _get(env, f"{BASE}/availability")).json()
    admin = (await _get(env, f"{BASE}/availability", role="admin")).json()
    assert learner == {"enabled": False, "can_prepare": False, "reason": "unavailable"}
    assert admin == {"enabled": False, "can_prepare": False, "reason": "unsupported_topology"}

    env.app.state.application_container.study_reviews = env.service
    env.access.on = False  # auth disabled: no native session and no loop
    assert (await _get(env, f"{BASE}/availability", role="admin")).json() == {
        "enabled": False,
        "can_prepare": False,
        "reason": "auth_disabled",
    }
    assert (await _get(env, f"{BASE}/availability")).json()["reason"] == "unavailable"
    fresh = env.make_service(lock=False)
    fresh.start()
    assert fresh._worker is None and not fresh.holds_store_lock()


async def test_route_availability_during_shutdown_is_a_200_never_a_500(route_env, monkeypatch):
    """B5 m3: `owner_closed` from the ledger accessor reads as a busy store."""
    env = route_env

    def closed():
        raise OwnerError("owner_closed")

    monkeypatch.setattr(env.service, "ledger", closed)
    member = await _get(env, f"{BASE}/availability")
    assert member.status_code == 200
    assert member.json() == {"enabled": False, "can_prepare": False, "reason": "unavailable"}
    admin = await _get(env, f"{BASE}/availability", role="admin")
    assert admin.json()["reason"] == "store_busy"


async def test_route_a_store_that_cannot_open_is_a_503_and_never_a_conflict_or_a_500(route_env):
    """B2 F4: `StudyReviewUnavailable` and an incompatible store map to 503."""
    env = route_env
    review = await _routed(env)
    healthy = env.service.owner

    def busy():
        raise StudyReviewUnavailable("store_busy")

    def incompatible():
        raise StudyReviewConflict("Incompatible study review store")

    for opener, reason in ((busy, "store_busy"), (incompatible, "store_incompatible")):
        env.service.owner = SimpleNamespace(study_review_ledger=opener)
        for method, url, body in (
            ("GET", review.path, None),
            ("POST", review.path, {"revision": 1, "version": 0, "action": "help"}),
            ("GET", f"{BASE}/notices", None),
            ("GET", f"{BASE}/{review.rid}", None),
        ):
            response = (
                await _get(env, url, {"revision": 1})
                if method == "GET"
                else await _post(env, url, body)
            )
            assert response.status_code == 503, (reason, url, response.text)
            assert response.json() == {"detail": "Study review is temporarily unavailable."}
        admin = (await _get(env, f"{BASE}/availability", role="admin")).json()
        learner = (await _get(env, f"{BASE}/availability")).json()
        assert admin["reason"] == reason and learner["reason"] == "unavailable"
        assert (await _get(env, "/api/continue")).json() == {"items": []}
    env.service.owner = healthy
    assert (await _get(env, review.path, {"revision": 1})).status_code == 200


async def test_route_the_operator_summary_suppresses_small_cells_and_is_admin_only(route_env):
    """AC-35."""
    env = route_env
    for index in range(3):
        check = await _due_check(env, question_id=f"q-op-{index}")
        assert (await _record(env, check)).kind == "recorded"
    admin = await _get(env, f"{BASE}/operator/summary", {"days": 7}, role="admin")
    assert admin.status_code == 200 and admin.headers["cache-control"] == "private, no-store"
    summary = admin.json()
    assert summary["days"] == 7 and summary["suppressed"] is True
    assert summary["practice_events_by_origin"]["guided_check"] is None  # 3 events: below 5
    today = next(day for day in summary["per_day"] if "recorded" in day["outcomes"]["by_state"])
    assert today["outcomes"]["by_state"]["recorded"] is None
    assert all(isinstance(day["day"], str) for day in summary["per_day"])
    for learner_text in ("Which gas", "Oxygen", "scope-test", "Practice notes"):
        assert learner_text not in admin.text
    assert (await _get(env, f"{BASE}/operator/summary", role="learner")).status_code == 403
    assert (
        await _get(env, f"{BASE}/operator/summary", {"days": 14}, role="admin")
    ).status_code == 422
    assert (
        await _get(env, f"{BASE}/operator/summary", role="admin", device="dev")
    ).status_code == 404

    for index in range(3):
        check = await _due_check(env, question_id=f"q-op-more-{index}")
        assert (await _record(env, check)).kind == "recorded"
    more = (await _get(env, f"{BASE}/operator/summary", {"days": 7}, role="admin")).json()
    assert more["practice_events_by_origin"]["guided_check"] == 6  # a cell of 5 or more shows


async def test_route_verify_lists_a_recorded_link_without_its_event_and_a_refused_one_with_it(
    route_env,
):
    """AC-36: bidirectional, identifiers only, and no Practice write."""
    env = route_env
    lost = await _due_check(env)
    assert (await _record(env, lost)).kind == "recorded"
    forced = await _due_check(env, question_id="q-forced")
    assert (await _record(env, forced)).kind == "recorded"
    with sqlite3.connect(env.ledger.path) as connection:  # a refusal forced beside its event
        connection.execute(
            "UPDATE study_review_check_outcomes SET state='refused', refusal='native_conflict',"
            " pending_answer=NULL, recorded_at=NULL, correct=NULL, native_due_at=NULL"
            " WHERE native_request_id=?",
            (forced.key,),
        )
    store = _store(env)
    with store.connect() as conn:  # Practice restored from a cut before the write
        conn.execute("DELETE FROM practice_review_events WHERE request_id=?", (lost.key,))
    before = len(_events(env, forced.entry_id))
    response = await _get(env, f"{BASE}/operator/outcome-links/verify", role="admin")
    assert response.status_code == 200
    report = response.json()
    assert report["checked"] == 2
    assert report["recorded_missing_in_practice"] == [
        {"review_id": lost.rid, "revision": 1, "native_request_id": lost.key}
    ]
    assert report["refused_but_present_in_practice"] == [
        {"review_id": forced.rid, "revision": 1, "native_request_id": forced.key}
    ]
    assert len(_events(env, forced.entry_id)) == before == 1 and _events(env, lost.entry_id) == []
    assert (await _get(env, f"{BASE}/operator/outcome-links/verify")).status_code == 403
    assert (
        await _get(env, f"{BASE}/operator/outcome-links/verify", {"limit": 0}, role="admin")
    ).status_code == 422
    # Complete coverage over the route: one link per page, following `next` (AC-74).
    assert (report["retained"], report["covered"], report["complete"]) == (2, 2, True)
    assert report["clean"] is False and report["next"] is None  # both findings stand
    first = (
        await _get(env, f"{BASE}/operator/outcome-links/verify", {"limit": 1}, role="admin")
    ).json()
    assert (first["covered"], first["complete"], first["clean"]) == (1, False, False)
    second = (
        await _get(
            env,
            f"{BASE}/operator/outcome-links/verify",
            {"limit": 1, "after": first["next"]},
            role="admin",
        )
    ).json()
    assert (second["covered"], second["complete"], second["next"]) == (2, True, None)
    assert second["run"] == {"checked": 2, "unreadable": 0, "findings": 2}
    forged = await _get(
        env, f"{BASE}/operator/outcome-links/verify", {"after": "forged"}, role="admin"
    )
    assert forged.status_code == 422
    for learner_text in ("Which gas", "Oxygen"):
        assert learner_text not in response.text


async def test_route_a_withdrawn_entry_is_a_404_with_no_row_and_an_unreadable_one_stays_private(
    route_env, monkeypatch, caplog
):
    """AC-42."""
    env = route_env
    entry_id, pin, sessions = await _seed(env)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin)
    path = f"{BASE}/{rid}/guided"
    with sessions._connect() as connection:
        connection.execute("UPDATE notebook_entries SET result='voided' WHERE id=?", (entry_id,))
    first = await _post(env, path, {"revision": 1, "version": 0, "action": "reveal"})
    assert first.status_code == 404
    assert table(env.ledger, "SELECT * FROM study_review_guidance") == []

    # The bind step alone names the entry withdrawn (the projection could still resolve it).
    other_id, other_pin, _ = await _seed(env, question_id="q-other")
    other = publish(env.ledger, env.scope, entry=other_id, source=other_pin)

    async def reason(workspace, pin):
        return "withdrawn"

    monkeypatch.setattr(env.service.port, "bind_reason", reason)
    gone = await _post(
        env, f"{BASE}/{other}/guided", {"revision": 1, "version": 0, "action": "reveal"}
    )
    assert (
        gone.status_code == 404
        and table(env.ledger, "SELECT * FROM study_review_guidance WHERE id=?", other) == []
    )

    async def unreadable(workspace, pin):
        return "entry_unreadable"

    monkeypatch.setattr(env.service.port, "bind_reason", unreadable)
    with caplog.at_level(logging.INFO):
        private = await _post(
            env, f"{BASE}/{other}/guided", {"revision": 1, "version": 0, "action": "reveal"}
        )
    assert private.status_code == 200 and private.json()["binding"] == "private"
    bound = _events_logged(caplog, "study_review.guidance_bound")
    assert [(r.binding, r.reason, r.review_id) for r in bound] == [
        ("private", "entry_unreadable", other)
    ]


async def test_route_a_check_receipt_is_available_withdrawn_or_gone(route_env):
    """AC-63."""
    env = route_env
    review = await _routed(env)
    body = _check(await _state(env, review), "B")
    assert (await _post(env, review.path, body)).status_code == 200
    command = body["command_id"]
    found = await _get(env, f"{BASE}/commands/{command}")
    assert found.status_code == 200
    receipt = found.json()
    assert receipt == {
        "command_id": command,
        "action": "guided:check",
        "review_id": review.rid,
        "revision": 1,
        "accepted_at": receipt["accepted_at"],
        "available": True,
    }
    assert (await _get(env, f"{BASE}/commands/{uuid4()}")).json()["detail"]["code"] == (
        "receipt_missing"
    )
    _edit_question(review)  # the source changes: the receipt stands, the check is not available
    withdrawn = await _get(env, f"{BASE}/commands/{command}")
    assert withdrawn.status_code == 200 and withdrawn.json()["available"] is False
    expires = table(env.ledger, "SELECT expires_at FROM study_review_items")[0]["expires_at"]
    env.clock.now = expires + 1
    env.ledger.retire_expired()
    gone = await _get(env, f"{BASE}/commands/{command}")
    assert gone.status_code == 404
    assert gone.json()["detail"] == {
        "code": "review_unavailable",
        "message": "This check is no longer available.",
    }
    never = await _get(env, f"{BASE}/commands/{uuid4()}")
    assert (
        never.json()["detail"]["code"] == "receipt_missing"
    )  # only a command that never committed


async def test_route_a_review_that_a_restore_dropped_is_the_generic_404(route_env):
    """AC-49: an offer row that points at a review the restored store does not hold."""
    env = route_env
    absent = uuid4()
    for method, url, body in (
        ("GET", f"{BASE}/{absent}", {"revision": 1}),
        ("GET", f"{BASE}/{absent}", {"revision": 1, "include_custody": "true"}),
        ("GET", f"{BASE}/{absent}/guided", {"revision": 1}),
        ("GET", f"{BASE}/{absent}/download", {"revision": 1}),
        ("POST", f"{BASE}/{absent}/guided", {"revision": 1, "version": 0, "action": "reveal"}),
        ("POST", f"{BASE}/{absent}/action", {"revision": 1, "action": "cancel"}),
    ):
        response = await _get(env, url, body) if method == "GET" else await _post(env, url, body)
        assert response.status_code == 404, url
        assert response.json() == {"detail": "This review is unavailable."}, url


async def test_route_notices_list_acknowledge_and_stop_with_receipts(route_env):
    """Section 6.2: oldest first, no cue, idempotent actions, and routes before `/{review_id}`."""
    env = route_env
    first = await _routed(env, due=False, release=False)
    second = await _routed(env, question_id="q-second", release=False)  # both are due at 08:20
    env.ledger.release_due_notices()  # one notice a day for the workspace: the other is capped
    listed = await _get(env, f"{BASE}/notices")
    assert listed.status_code == 200 and listed.headers["cache-control"] == "private, no-store"
    body = listed.json()
    assert body["count"] == 1 and len(body["items"]) == 1
    item = body["items"][0]
    open_review = item["review_id"]
    assert open_review in {first.rid, second.rid}
    assert item["href"] == (
        f"/responsibilities?study_review={open_review}&revision=1&guided=1"
        f"&dt_workspace={env.workspace}"
    )
    row = notice(env.ledger, open_review)
    assert item["notice_id"] == row["notice_id"] and item["due_at"] == row["due_at"]
    assert item["why"] == {
        "trigger": "check_due",
        "rule_id": "s1.check_due.v1",
        "scheduled_at": row["due_at"] - DELAY,
        "due_at": row["due_at"],
        "window": WINDOW,
    }
    for cue in ("Which gas", "Oxygen", "Practice notes", "Title"):
        assert cue not in listed.text  # a notice never cues the answer

    ack = {"command_id": str(uuid4()), "reason": "not_now"}
    acknowledged = await _post(env, f"{BASE}/notices/{item['notice_id']}/acknowledge", ack)
    assert acknowledged.status_code == 200
    assert acknowledged.json()["state"] == "acknowledged"
    assert (await _post(env, f"{BASE}/notices/{item['notice_id']}/acknowledge", ack)).json() == (
        acknowledged.json()
    )
    other = {"command_id": str(uuid4()), "reason": "opened"}
    assert (await _post(env, f"{BASE}/notices/{item['notice_id']}/acknowledge", other)).json()[
        "state"
    ] == "acknowledged"  # a repeat on an acknowledged notice is 200
    stopped = await _post(
        env, f"{BASE}/notices/{item['notice_id']}/stop", {"command_id": str(uuid4())}
    )
    assert stopped.status_code == 409  # terminal: nothing to stop
    assert (await _get(env, f"{BASE}/notices")).json() == {"items": [], "count": 0}
    receipt = await _get(env, f"{BASE}/commands/{ack['command_id']}")
    assert receipt.status_code == 200 and receipt.json()["action"] == "notice:acknowledge"
    assert receipt.json()["review_id"] == open_review and receipt.json()["available"] is True
    assert (
        await _post(
            env, f"{BASE}/notices/{item['notice_id']}/acknowledge", {**ack, "reason": "opened"}
        )
    ).status_code == 409  # the same command with another payload
    assert (
        await _post(
            env, f"{BASE}/notices/{'0' * 32}/acknowledge", {**ack, "command_id": str(uuid4())}
        )
    ).status_code == 404
    assert (
        await _post(env, f"{BASE}/notices/not-a-notice/stop", {"command_id": str(uuid4())})
    ).status_code == 422
    assert (
        await _post(env, f"{BASE}/notices/{item['notice_id']}/stop", {"command_id": "x"})
    ).status_code == 422


async def test_route_stopping_a_notice_bumps_the_guided_version_for_stale_tabs(route_env):
    env = route_env
    review = await _routed(env)
    before = await _state(env, review)
    (item,) = (await _get(env, f"{BASE}/notices")).json()["items"]
    command = {"command_id": str(uuid4())}
    stopped = await _post(env, f"{BASE}/notices/{item['notice_id']}/stop", command)
    assert stopped.status_code == 200
    assert (stopped.json()["state"], stopped.json()["reason"]) == ("suppressed", "opt_in_off")
    assert (await _post(env, f"{BASE}/notices/{item['notice_id']}/stop", command)).json() == (
        stopped.json()
    )
    after = await _state(env, review)
    assert after["version"] == before["version"] + 1 and after["remind"] is False
    stale = await _post(env, review.path, _check(before, "B"))
    assert stale.status_code == 409  # the tab that still holds the old version refetches
    assert link(env.ledger, review.rid) is None and _events(env, review.entry_id) == []
    assert (await _post(env, review.path, _check(after, "B"))).status_code == 200


async def test_route_notices_and_the_check_stay_inside_their_own_workspace(route_env, account):
    """AC-31 (API part): a due check in workspace A is not listed or accepted in workspace B."""
    env = route_env
    other = account.create_workspace("Algebra")["workspace_id"]
    env.write_profile(members=[_pilot_member(env.workspace), _pilot_member(other)])
    review = await _routed(env)
    due = await _state(env, review)
    assert len((await _get(env, f"{BASE}/notices")).json()["items"]) == 1
    in_b = await _get(env, f"{BASE}/notices", space=other)
    assert in_b.status_code == 200 and in_b.json() == {"items": [], "count": 0}
    env.where.workspace = other
    assert (await _get(env, "/api/continue")).json() == {"items": []}
    env.where.workspace = env.workspace
    listed = (await _get(env, "/api/continue")).json()["items"]
    assert [(item["id"], item["guided"]) for item in listed] == [(review.rid, "due")]
    wrong = await _post(env, review.path, _check(due, "B"), space=other)
    assert wrong.status_code == 404
    assert (await _get(env, review.path, {"revision": 1}, space=other)).status_code == 404
    assert link(env.ledger, review.rid) is None and _events(env, review.entry_id) == []
    # The notice of A is still there for A.
    assert len((await _get(env, f"{BASE}/notices")).json()["items"]) == 1


async def test_route_continue_reports_the_notice_the_outcome_and_the_practice_the_link_has(
    route_env,
):
    """T9 against the real ledger: due, then saving to Practice, then nothing once checked."""
    env = route_env
    review = await _routed(env)
    (due,) = (await _get(env, "/api/continue")).json()["items"]
    assert due["guided"] == "due" and due["title"] is None and due["source_title"] is None
    assert (due["check_notice"], due["check_notice_reason"]) == ("available", None)
    assert "check_outcome" not in due and "practised_at" not in due
    assert due["href"].startswith("/responsibilities?study_review=")

    _store(env).review(review.entry_id, "native-before", 0, "good", "B")
    (practised,) = (await _get(env, "/api/continue")).json()["items"]
    assert practised["practised_at"] is not None and practised["check_notice"] == "available"
    await env.service.native_sweep()
    (swept,) = (await _get(env, "/api/continue")).json()["items"]
    assert (swept["check_notice"], swept["check_notice_reason"]) == (
        "suppressed",
        "superseded_by_native",
    )

    state = await _state(env, review)
    pause = _Pause()
    env.service.port.before_practice_commit = pause.hook
    foreground = asyncio.create_task(_post(env, review.path, _check(state, "B")))
    await _wait(pause.reached)
    (saving,) = (await _get(env, "/api/continue")).json()["items"]
    assert saving["guided"] == "submitted" and saving["check_outcome"] == "pending"
    assert saving["title"] is not None  # a submitted check is not a cue any more
    pause.release.set()
    assert (await foreground).json()["outcome"]["state"] == "recorded"
    checked = (await _get(env, "/api/continue")).json()["items"]
    assert [item for item in checked if "guided" in item] == []  # checked: no check to return to


async def test_route_the_result_hides_the_private_check_question_until_the_check_is_done(route_env):
    """Section 6.3: `held_back` in the detail and the download; a practice binding hides nothing."""
    env = route_env
    env.write_profile(native_check=False)
    entry_id, pin, _ = await _seed(env)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin, result=RESULT)
    path = f"{BASE}/{rid}"
    detail = (await _get(env, path, {"revision": 1})).json()
    assert detail["held_back"] == 1
    assert [q["question"] for q in detail["result"]["questions"]] == [
        f"Question {i}" for i in range(1, 5)
    ]
    assert "Question 5" not in (await _get(env, path, {"revision": 1})).text
    custody = (await _get(env, path, {"revision": 1, "include_custody": "true"})).json()
    assert (
        custody["review"]["held_back"] == 1 and len(custody["review"]["result"]["questions"]) == 4
    )
    download = await _get(env, path + "/download", {"revision": 1})
    assert download.status_code == 200
    assert "One question is held back for your later check." in download.text
    assert "Question 4" in download.text and "Question 5" not in download.text
    assert "Reference 5" not in download.text

    # Walk the private review through its check; afterwards the whole review is readable.
    guided = path + "/guided"
    state = (await _post(env, guided, {"revision": 1, "version": 0, "action": "reveal"})).json()
    while state["phase"] != "scheduled":
        action = "reveal" if state["phase"] == "question" else "advance"
        state = (
            await _post(env, guided, {"revision": 1, "version": state["version"], "action": action})
        ).json()
    env.clock.now += DELAY + 60
    due = await _state(env, SimpleNamespace(path=guided))
    assert (await _get(env, path, {"revision": 1})).json()["held_back"] == 1
    await _post(env, guided, {**_check(due, "mine"), "command_id": str(uuid4())})
    after = (await _get(env, path, {"revision": 1})).json()
    assert after["held_back"] == 0 and len(after["result"]["questions"]) == 5
    assert "Question 5" in (await _get(env, path + "/download", {"revision": 1})).text

    env.write_profile(native_check=True)
    bound_entry, bound_pin, _ = await _seed(env, question_id="q-bound")
    bound = publish(env.ledger, env.scope, entry=bound_entry, source=bound_pin, result=RESULT)
    shown = (await _get(env, f"{BASE}/{bound}", {"revision": 1})).json()
    assert shown["held_back"] == 0 and len(shown["result"]["questions"]) == 5


async def test_route_no_status_of_a_stopped_or_failed_review_claims_what_the_provider_did(
    route_env,
):
    """AC-48 (API part): the codes carry no claim that the provider stopped, finished or billed."""
    env = route_env
    for reason in ("budget_exhausted", "provider_unavailable", "attempts_exhausted"):
        entry_id, pin, _ = await _seed(env, question_id=f"q-{reason}")
        row = env.ledger.admit(
            *env.scope,
            f"admit-{reason}",
            pin,
            "Title",
            ["Explain it"],
            {"profile_id": "pilot", "model_id": "qualified"},
            retention_seconds=5 * 86400,
        )
        run = env.ledger.claim({env.scope})
        assert run is not None and run["id"] == row["id"]
        assert env.ledger.finish(
            run["id"], run["revision"], run["lease_id"], state="failed", reason=reason
        )
        detail = await _get(env, f"{BASE}/{row['id']}", {"revision": 1})
        listing = await _get(env, BASE)
        assert detail.status_code == 200 and listing.status_code == 200
        body = detail.json()
        assert (body["status"], body["reason"]) == ("failed", reason)
        for text in (detail.text.lower(), listing.text.lower()):
            for claim in ("stopped", "billed", "charged", "provider finished", "terminated"):
                assert claim not in text


# -- AC-64 (route part): the foreground request against expiry, reconciliation and refusal --


async def test_route_a_replay_and_a_stale_client_during_a_paused_writer_see_the_true_state(
    route_env,
):
    """The writer holds the key after its recheck; replays and the reconciler change nothing."""
    env = route_env
    review = await _routed(env)
    body = _check(await _state(env, review), "B")
    pause = _Pause()
    env.service.port.before_practice_commit = pause.hook
    waiting = _count_waiters(env.service.port, 1)
    foreground = asyncio.create_task(_post(env, review.path, body))
    await _wait(pause.reached)

    # tx1 committed: the original request id and the frozen payload, an access check persisted.
    row = link(env.ledger, review.rid)
    assert (row["state"], row["pending_answer"], row["late"]) == ("pending", "B", 0)
    assert row["access_checked_at"] is not None and _events(env, review.entry_id) == []
    frozen = {key: row[key] for key in ("native_request_id", "origin_json", "rating", "entry_id")}

    # A replay of the same command answers "saving", never "recorded", and writes nothing.
    replay = await _post(env, review.path, body)
    assert replay.status_code == 200
    assert (replay.json()["phase"], replay.json()["outcome"]["state"]) == ("submitted", "pending")
    assert replay.json()["needs_rating"] is False and replay.json()["reference"] == "B. Oxygen"
    # Another tab with the old version is a 409, not a second write.
    assert (
        await _post(env, review.path, _check({"version": body["version"]}, "B"))
    ).status_code == 409
    assert link(env.ledger, review.rid) == row and _events(env, review.entry_id) == []
    # The receipt lookup says the check was saved, not that it was recorded.
    saved = await _get(env, f"{BASE}/commands/{body['command_id']}")
    assert saved.status_code == 200 and saved.json()["available"] is True

    # The reconciler reaches the same link while the writer holds the key: it waits, no lookup.
    env.clock.now += 11
    reconcile = asyncio.create_task(env.service.reconcile_pending_outcomes())
    await _wait(waiting)
    assert link(env.ledger, review.rid) == row
    pause.release.set()
    done = await foreground
    assert done.status_code == 200 and done.json()["outcome"]["state"] == "recorded"
    await reconcile
    final = link(env.ledger, review.rid)
    assert (final["state"], final["late"]) == ("recorded", 0)  # the writer recorded its own link
    assert {key: final[key] for key in frozen} == frozen
    assert len(_events(env, review.entry_id)) == 1
    assert (await _post(env, review.path, body)).json() == done.json()  # replay after the commit
    verified = await env.service.verify_outcome_links()
    assert verified["recorded_missing_in_practice"] == []
    assert verified["refused_but_present_in_practice"] == []


async def test_route_a_refusal_that_takes_the_key_first_leaves_one_terminal_answer(route_env):
    """The other ordering: expiry or refusal wins the key, finds no event, commits its refusal."""
    env = route_env
    review = await _routed(env)
    state = await _state(env, review)

    def refuse_first(label):
        if label != "after_tx1":
            return
        (pending,) = env.ledger.pending_outcomes(0, 1)
        # The review expired for the loop's resolver, which reaches the key before the writer.
        result = env.service.port.resolve_sync(
            env.workspace,
            None,
            CheckOp.from_frozen(pending),
            env.ledger,
            "native_source_unavailable",
        )
        assert result.kind == "refused"

    env.service._crash = refuse_first
    done = await _post(env, review.path, _check(state, "B"))
    assert done.status_code == 200, done.text
    outcome = done.json()["outcome"]
    assert (outcome["state"], outcome["refusal"]) == ("refused", "native_source_unavailable")
    assert done.json()["phase"] == "checked" and done.json()["notice"]["state"] == "acknowledged"
    assert _events(env, review.entry_id) == []  # the released writer found a refused link
    row = link(env.ledger, review.rid)
    assert (row["state"], row["pending_answer"]) == ("refused", None)
    again = await _post(env, review.path, _check(state, "B"))
    assert again.status_code == 409  # a new command on the old version
    verified = await env.service.verify_outcome_links()
    assert verified["refused_but_present_in_practice"] == []


@pytest.mark.parametrize("label", ["after_tx1", "after_practice", "after_tx2"])
async def test_route_a_process_death_at_each_cut_recovers_one_event_and_the_original_request(
    route_env, label
):
    env = route_env
    review = await _routed(env)
    body = _check(await _state(env, review), "B")
    _crash_at(env.service, label)
    with pytest.raises(SimulatedCrash):
        await _post(env, review.path, body)
    cut = link(env.ledger, review.rid)
    key = cut["native_request_id"]
    frozen = {k: cut[k] for k in ("native_request_id", "origin_json", "rating", "entry_id")}
    assert cut["state"] == ("recorded" if label == "after_tx2" else "pending")
    assert len(_events(env, review.entry_id)) == (0 if label == "after_tx1" else 1)

    restarted = env.make_service()  # the old process released the store lock when it died
    env.app.state.application_container.study_reviews = restarted
    env.clock.now += 11
    await restarted.poll_once()
    row = link(env.ledger, review.rid)
    assert row["state"] == "recorded" and row["native_request_id"] == key
    assert {k: row[k] for k in frozen} == frozen  # nothing recomputed
    assert len(_events(env, review.entry_id)) == 1 and _origin_events(env, review.entry_id) == 1
    state = _store(env).state(review.entry_id)
    assert (state["version"], state["review_count"]) == (1, 1)  # the schedule changed once
    replay = await _post(env, review.path, body)  # the learner's client retries its command
    assert replay.status_code == 200 and replay.json()["outcome"]["state"] == "recorded"
    assert len(_events(env, review.entry_id)) == 1
    verified = await restarted.verify_outcome_links()
    assert verified["recorded_missing_in_practice"] == []
    assert verified["refused_but_present_in_practice"] == []


# -- AC-67 (route part): authority at every new write, and true states under revocation --


async def test_route_a_write_admitted_before_the_revocation_finishes_but_the_reply_is_a_404(
    route_env, caplog
):
    """(a), (b), (c), (e): an admitted transaction may commit; nothing new starts afterwards."""
    env = route_env
    review = await _routed(env, due=False, release=False)
    other = await _routed(env, question_id="q-new", due=False, release=False)
    env.clock.now += DELAY + 3600
    body = _check(await _state(env, review), "B")
    await env.service.poll_once()  # baseline: the member is listed and allowed
    pause = _Pause()
    env.service.port.before_practice_commit = pause.hook
    foreground = asyncio.create_task(_post(env, review.path, body))
    await _wait(pause.reached)
    checked = link(env.ledger, review.rid)["access_checked_at"]
    env.write_profile(members=[])  # the member leaves the pilot
    env.clock.now += 1
    with caplog.at_level(logging.INFO):
        await env.service.poll_once()  # the loop observes the revocation
    observed = [r.observed_at for r in _events_logged(caplog, "study_review.revocation_observed")]
    assert len(observed) == 1 and checked < observed[0]
    pause.release.set()
    done = await foreground
    assert done.status_code == 404  # the request re-validated after the write: revoked
    row = link(env.ledger, review.rid)
    assert (row["state"], row["late"], row["access_checked_at"]) == ("recorded", 0, checked)
    assert len(_events(env, review.entry_id)) == 1
    assert await env.service.revocation_check() == 0  # the writer's check preceded the observation

    # (c) a new write after the observation is not initiated; (e) a stale client sees a 404.
    receipts = table(env.ledger, "SELECT count(*) AS n FROM study_review_receipts")
    fresh = await _post(env, other.path, _check({"version": 2}, "B"))
    assert fresh.status_code == 404
    assert (await _post(env, review.path, body)).status_code == 404
    assert (await _get(env, review.path, {"revision": 1})).status_code == 404
    assert (await _get(env, f"{BASE}/commands/{body['command_id']}")).status_code == 404
    assert link(env.ledger, other.rid) is None and _events(env, other.entry_id) == []
    assert table(env.ledger, "SELECT count(*) AS n FROM study_review_receipts") == receipts
    assert len(_events(env, review.entry_id)) == 1


async def test_route_a_poll_during_the_practice_read_before_tx1_stops_the_ledger_write(
    route_env, monkeypatch, caplog
):
    """AC-8 and AC-67 (c): the loop observes the revocation while the router awaits check_item;
    tx1 must not start afterwards (no receipt, link, guidance change or Practice event)."""
    env = route_env
    review = await _routed(env)
    body = _check(await _state(env, review), "B")
    await env.service.poll_once()  # baseline: the member is listed and allowed
    guidance = table(env.ledger, "SELECT * FROM study_review_guidance")
    receipts = table(env.ledger, "SELECT * FROM study_review_receipts")
    original = env.service.port.check_item

    async def read_then_observe(workspace, pin):
        item = await original(workspace, pin)
        _remove_member(env)
        env.clock.now += 1
        await env.service.poll_once()  # the loop observes the revocation mid-request
        return item

    monkeypatch.setattr(env.service.port, "check_item", read_then_observe)
    with caplog.at_level(logging.INFO):
        done = await _post(env, review.path, body)
    assert len(_events_logged(caplog, "study_review.revocation_observed")) == 1
    assert done.status_code == 404
    assert done.json() == {"detail": "This review is unavailable."}
    assert link(env.ledger, review.rid) is None and _events(env, review.entry_id) == []
    assert table(env.ledger, "SELECT * FROM study_review_receipts") == receipts
    assert table(env.ledger, "SELECT * FROM study_review_guidance") == guidance


async def test_route_a_poll_during_the_bind_read_of_a_first_command_stops_the_ledger_write(
    route_env, monkeypatch, caplog
):
    """The same guarantee for the first command, whose bind step awaits Practice too."""
    env = route_env
    entry_id, pin, _ = await _seed(env)
    rid = publish(env.ledger, env.scope, entry=entry_id, source=pin)
    await env.service.poll_once()
    receipts = table(env.ledger, "SELECT * FROM study_review_receipts")
    original = env.service.port.bind_reason

    async def read_then_observe(workspace, pin):
        reason = await original(workspace, pin)
        _remove_member(env)
        env.clock.now += 1
        await env.service.poll_once()
        return reason

    monkeypatch.setattr(env.service.port, "bind_reason", read_then_observe)
    with caplog.at_level(logging.INFO):
        done = await _post(
            env, f"{BASE}/{rid}/guided", {"revision": 1, "version": 0, "action": "reveal"}
        )
    assert len(_events_logged(caplog, "study_review.revocation_observed")) == 1
    assert done.status_code == 404
    assert table(env.ledger, "SELECT * FROM study_review_guidance") == []
    assert table(env.ledger, "SELECT * FROM study_review_receipts") == receipts


def _source_unreadable(env, monkeypatch):
    """A switch that makes the review's source unreadable for the projection (a brief outage)."""
    down = SimpleNamespace(on=False)
    real = env.service.projection_source

    async def projection_source(record):
        if down.on:
            raise StudySourceUnavailable("unavailable")
        return await real(record)

    monkeypatch.setattr(env.service, "projection_source", projection_source)
    return down


async def test_route_a_saved_check_whose_reply_cannot_be_built_is_503_not_a_404(
    route_env, monkeypatch
):
    """B5 m1: the check committed; the reply must not claim the review is unavailable."""
    env = route_env
    review = await _routed(env)
    down = _source_unreadable(env, monkeypatch)
    body = _check(await _state(env, review), "B")
    real_record = env.service.port.record

    async def record_then_outage(*args, **kwargs):
        result = await real_record(*args, **kwargs)
        down.on = True  # Practice becomes unreadable once the link is recorded
        return result

    monkeypatch.setattr(env.service.port, "record", record_then_outage)
    done = await _post(env, review.path, body)
    assert done.status_code == 503
    assert done.json() == {"detail": "Study review is temporarily unavailable."}
    assert link(env.ledger, review.rid)["state"] == "recorded"
    assert len(_events(env, review.entry_id)) == 1
    down.on = False
    again = await _post(env, review.path, body)  # the replay now shows the saved result
    assert again.status_code == 200 and again.json()["phase"] == "checked"


async def test_route_a_receipt_lookup_during_a_source_outage_is_503_not_a_404(
    route_env, monkeypatch
):
    """B5 m1: neither receipt_missing nor review_unavailable while the source cannot be read."""
    env = route_env
    review = await _routed(env)
    body = _check(await _state(env, review), "B")
    assert (await _post(env, review.path, body)).status_code == 200
    down = _source_unreadable(env, monkeypatch)
    down.on = True
    outage = await _get(env, f"{BASE}/commands/{body['command_id']}")
    assert outage.status_code == 503
    assert outage.json() == {"detail": "Study review is temporarily unavailable."}
    down.on = False
    found = await _get(env, f"{BASE}/commands/{body['command_id']}")
    assert found.status_code == 200 and found.json()["available"] is True


async def test_route_readmission_restores_true_states_and_new_checks_follow_the_restoration(
    route_env, caplog
):
    """(e), (f): after a poll, and before any poll."""
    env = route_env
    ticks = itertools.count()  # a clock that moves on every read, as a real one does
    env.service._clock = env.service.port._clock = lambda: env.clock.now + next(ticks) * 0.001
    first = await _routed(env, due=False, release=False)
    second = await _routed(env, question_id="q-second", due=False, release=False)
    third = await _routed(env, question_id="q-third", due=False, release=False)
    env.clock.now += DELAY + 3600  # all three checks are due
    body = _check(await _state(env, first), "B")
    assert (await _post(env, first.path, body)).status_code == 200
    await env.service.poll_once()
    env.write_profile(members=[])
    env.clock.now += 1
    await env.service.poll_once()
    assert (await _post(env, first.path, body)).status_code == 404  # unavailable, not "recorded"

    env.write_profile()  # the operator lists the member again
    env.clock.now += 1
    with caplog.at_level(logging.INFO):
        await env.service.poll_once()
    restored = _events_logged(caplog, "study_review.access_restored_observed")
    assert len(restored) == 1 and restored[0].restored_at > restored[0].observed_at
    replay = await _post(env, first.path, body)  # the stale client's replay: the true state
    assert replay.status_code == 200 and replay.json()["outcome"]["state"] == "recorded"
    due = await _state(env, second)
    env.clock.now += 1
    done = await _post(env, second.path, _check(due, "B"))
    assert done.status_code == 200 and done.json()["outcome"]["state"] == "recorded"
    assert link(env.ledger, second.rid)["access_checked_at"] > restored[0].restored_at

    # Before any poll: the readmitted member's own request closes the interval.
    env.write_profile(members=[])
    env.clock.now += 1
    await env.service.poll_once()
    env.write_profile()
    env.clock.now += 1
    caplog.clear()
    with caplog.at_level(logging.INFO):
        again = await _post(env, third.path, _check(await _state(env, third), "B"))
    assert again.status_code == 200 and again.json()["outcome"]["state"] == "recorded"
    closed = _events_logged(caplog, "study_review.access_restored_observed")
    assert len(closed) == 1
    assert link(env.ledger, third.rid)["access_checked_at"] > closed[0].restored_at
    assert await env.service.revocation_check() == 0
    assert env.service.profile().enabled is True


@pytest.mark.parametrize("cause", ["entry_edited", "review_expired"])
async def test_route_a_cut_after_the_write_is_recorded_late_never_refused_when_the_cause_applies(
    route_env, cause
):
    """AC-51 (a), (c) through the route: the event under the key wins over the refusal cause."""
    env = route_env
    review = await _routed(env)
    body = _check(await _state(env, review), "B")
    _crash_at(env.service, "after_practice")
    with pytest.raises(SimulatedCrash):
        await _post(env, review.path, body)
    persisted = link(env.ledger, review.rid)["access_checked_at"]
    assert persisted is not None and link(env.ledger, review.rid)["state"] == "pending"
    if cause == "entry_edited":
        _edit_question(review)
    else:
        env.clock.now = (
            table(env.ledger, "SELECT expires_at FROM study_review_items")[0]["expires_at"] + 1
        )
    restarted = env.make_service()
    env.app.state.application_container.study_reviews = restarted
    env.clock.now += 11
    await restarted.poll_once()
    row = link(env.ledger, review.rid)
    assert (row["state"], row["late"], row["refusal"]) == ("recorded", 1, None)
    assert row["access_checked_at"] == persisted and row["pending_answer"] is None
    assert len(_events(env, review.entry_id)) == 1
    verified = await restarted.verify_outcome_links()
    assert verified["recorded_missing_in_practice"] == []
    assert verified["refused_but_present_in_practice"] == []
    assert await restarted.revocation_check() == 0
    # The learner's client is told the review is gone (withdrawn or expired), never "recorded".
    gone = await _post(env, review.path, body)
    assert gone.status_code == 404
    receipt = await _get(env, f"{BASE}/commands/{body['command_id']}")
    if cause == "entry_edited":
        assert receipt.status_code == 200 and receipt.json()["available"] is False
    else:
        assert receipt.status_code == 404
        assert receipt.json()["detail"]["code"] == "review_unavailable"


# -- T19 (H1): a final admission before every new Practice transaction (AC-68, AC-69) --


def _undo(env, cause):
    """Readmission: the operator reverses the cause."""
    if cause is _remove_member:
        env.write_profile()
    elif cause is _deny_account:
        env.access.deny = None
    elif cause is _archive:
        env.access.archived = False
    else:
        env.service._age_refused = lambda account: False


_CAUSES = pytest.mark.parametrize(
    "cause",
    [_remove_member, _deny_account, _archive, _age_refuse],
    ids=["removed_from_pilot", "account_disabled_or_learning_policy", "archived", "age_refused"],
)


def _spy_writes(env, monkeypatch):
    """Every persisted witness and every Practice transaction the port starts."""
    seen = SimpleNamespace(witnesses=[], reviews=[])
    real_note = env.ledger.note_access_check

    def note(*args):
        seen.witnesses.append(args[3])
        return real_note(*args)

    monkeypatch.setattr(env.ledger, "note_access_check", note)
    real_review = PracticeStore.review

    def review(self, *args, **kwargs):
        seen.reviews.append(args[1])
        return real_review(self, *args, **kwargs)

    monkeypatch.setattr(PracticeStore, "review", review)
    return seen


def _one_conflict(monkeypatch):
    """The test-only Practice fault: exactly one version-race `ReviewConflict`, no event.

    Install it before `_spy_writes`, so the spy also counts the transaction that conflicts.
    """
    real_review = PracticeStore.review
    calls = []

    def review(self, *args, **kwargs):
        calls.append(args[1])
        if len(calls) == 1:
            raise ReviewConflict("changed in another tab")
        return real_review(self, *args, **kwargs)

    monkeypatch.setattr(PracticeStore, "review", review)


def _usage_rows(env):
    return table(env.ledger, "SELECT count(*) AS n FROM study_review_usage")[0]["n"]


async def _assert_no_guided_write(env, review, body, before, usage, caplog):
    """AC-68 / AC-69 oracle once the resumed writer stopped: nothing new reached Practice."""
    assert _events(env, review.entry_id) == []  # no event under the key
    assert _practice_row(env, review.entry_id) == before  # no hidden scheduled mutation
    assert body["command_id"] in {r["command_id"] for r in _guided_receipts(env)}  # receipt kept
    lookup = await _get(env, f"{BASE}/commands/{body['command_id']}")
    assert lookup.status_code == 404 or lookup.json()["available"] is False
    command = body["command_id"]
    for name, response in (await _every_route(env, review, command)).items():
        assert response.status_code == 404, name  # protected projections unavailable
    assert _usage_rows(env) == usage  # no provider reservation for an operation never admitted
    assert await env.service.revocation_check() == 0
    assert _events_logged(caplog, "study_review.write_after_revocation") == []


@_CAUSES
async def test_route_a_revocation_observed_before_the_final_admission_starts_no_guided_write(
    route_env, monkeypatch, caplog, cause
):
    """AC-68: the writer pauses after the link read and the source check, before its admission."""
    env = route_env
    caplog.set_level(logging.INFO)
    review = await _routed(env)
    await env.service.poll_once()  # baseline: the member is listed and allowed
    body = _check(await _state(env, review), "B")
    before, usage = _practice_row(env, review.entry_id), _usage_rows(env)
    seen = _spy_writes(env, monkeypatch)
    pause = _Pause()
    env.service.port.before_final_admission = pause.hook
    foreground = asyncio.create_task(_post(env, review.path, body))
    await _wait(pause.reached)
    row = link(env.ledger, review.rid)
    assert (row["state"], row["access_checked_at"]) == ("pending", None)  # tx1 only
    cause(env)
    env.clock.now += 1
    await env.service.poll_once()  # one poll observes the revocation
    (observed,) = _events_logged(caplog, "study_review.revocation_observed")
    pause.release.set()  # the original code path resumes
    done = await foreground
    assert done.status_code == 404
    assert seen.witnesses == [] and seen.reviews == []  # no admission, no Practice transaction
    row = link(env.ledger, review.rid)
    assert (row["state"], row["refusal"], row["pending_answer"], row["access_checked_at"]) == (
        "refused",
        "access_lost",
        None,
        None,
    )  # one terminal disposition, through the keyed refusal path
    await _assert_no_guided_write(env, review, body, before, usage, caplog)
    assert observed.observed_at <= env.clock.now
    # Readmission: the receipt lookup and the replay answer the link's true state.
    _undo(env, cause)
    env.clock.now += 1
    await env.service.poll_once()
    assert len(_events_logged(caplog, "study_review.access_restored_observed")) == 1
    assert (await _get(env, f"{BASE}/commands/{body['command_id']}")).status_code == 200
    replay = await _post(env, review.path, body)
    assert replay.status_code == 200 and replay.json()["outcome"]["state"] == "refused"
    assert seen.reviews == [] and _events(env, review.entry_id) == []


@pytest.mark.parametrize(
    "cause", [_remove_member, _deny_account, _archive], ids=["removed", "denied", "archived"]
)
async def test_loop_a_revocation_observed_before_the_reconcilers_admission_starts_no_write(
    loop_env, monkeypatch, caplog, cause
):
    """AC-68, the reconciler: the same final admission before its write."""
    env = loop_env
    caplog.set_level(logging.INFO)
    check = await _due_check(env)
    await env.service.poll_once()  # baseline; the link is too young to reconcile
    before = _practice_row(env, check.entry_id)
    seen = _spy_writes(env, monkeypatch)
    env.clock.now += 11
    env.service.port.key_wait_seconds = 0  # the observing poll's own resolver gives up at once
    pause = _Pause()
    env.service.port.before_final_admission = pause.hook
    reconciler = asyncio.create_task(env.service.reconcile_pending_outcomes())
    await _wait(pause.reached)
    cause(env)
    env.clock.now += 1
    await env.service.poll_once()
    assert len(_events_logged(caplog, "study_review.revocation_observed")) == 1
    pause.release.set()
    assert await reconciler == 1
    row = _link(env, check)
    assert (row["state"], row["refusal"], row["pending_answer"], row["access_checked_at"]) == (
        "refused",
        "access_lost",
        None,
        None,
    )
    assert seen.witnesses == [] and seen.reviews == []
    assert _events(env, check.entry_id) == [] and _practice_row(env, check.entry_id) == before
    assert await env.service.revocation_check(env.ledger) == 0


async def test_port_a_transient_result_at_the_final_admission_leaves_the_link_pending(
    port_env, monkeypatch
):
    """AC-68: transient uncertainty at the admission is pending, never a refusal or a write."""
    env = port_env
    check = await _due_check(env)
    seen = _spy_writes(env, monkeypatch)
    pause = _Pause()
    env.port.before_final_admission = pause.hook
    writer = asyncio.create_task(_record(env, check))
    await _wait(pause.reached)
    env.access.deny = "workspace_unavailable"  # unknown, not a denial
    pause.release.set()
    result = await writer
    assert (result.kind, result.reason) == ("transient", "workspace_unavailable")
    assert seen.witnesses == [] and seen.reviews == [] and _events(env, check.entry_id) == []
    assert (_link(env, check)["state"], _link(env, check)["access_checked_at"]) == ("pending", None)
    env.access.deny = None
    env.port.before_final_admission = lambda key: None
    assert (await _record(env, check)).kind == "recorded"
    assert len(_events(env, check.entry_id)) == 1


_ROLLBACK_CAUSES = pytest.mark.parametrize(
    "cause",
    [_remove_member, _deny_account, _archive, _age_refuse],
    ids=["removed", "denied", "archived", "age_refused"],
)


@_ROLLBACK_CAUSES
async def test_route_a_revocation_after_the_first_version_rollback_stops_the_retry(
    route_env, monkeypatch, caplog, cause
):
    """AC-69 (a): the retry needs a new admission, which the observed revocation denies."""
    env = route_env
    caplog.set_level(logging.INFO)
    review = await _routed(env)
    await env.service.poll_once()
    body = _check(await _state(env, review), "B")
    before, usage = _practice_row(env, review.entry_id), _usage_rows(env)
    _one_conflict(monkeypatch)
    seen = _spy_writes(env, monkeypatch)
    pause = _Pause()
    env.service.port.after_version_rollback = pause.hook
    foreground = asyncio.create_task(_post(env, review.path, body))
    await _wait(pause.reached)
    (first,) = seen.witnesses  # the first transaction was admitted, then rolled back
    assert link(env.ledger, review.rid)["access_checked_at"] == first
    cause(env)
    env.clock.now += 1
    await env.service.poll_once()
    (observed,) = _events_logged(caplog, "study_review.revocation_observed")
    assert first < observed.observed_at
    pause.release.set()
    done = await foreground
    assert done.status_code == 404
    assert seen.witnesses == [first]  # no second witness: the retry was never admitted
    assert len(seen.reviews) == 1  # no further guided Practice transaction started
    row = link(env.ledger, review.rid)
    assert (row["state"], row["refusal"], row["pending_answer"]) == (
        "refused",
        "access_lost",
        None,
    )
    assert row["access_checked_at"] == first  # the rolled-back transaction's witness, unreplaced
    await _assert_no_guided_write(env, review, body, before, usage, caplog)


@_ROLLBACK_CAUSES
async def test_loop_a_revocation_after_the_first_version_rollback_stops_the_reconcilers_retry(
    loop_env, monkeypatch, caplog, cause
):
    """AC-69 (a), the reconciler: its retry after a rollback needs a new admission too."""
    env = loop_env
    caplog.set_level(logging.INFO)
    check = await _due_check(env)
    await env.service.poll_once()  # baseline; the link is too young to reconcile
    before = _practice_row(env, check.entry_id)
    _one_conflict(monkeypatch)
    seen = _spy_writes(env, monkeypatch)
    env.clock.now += 11
    env.service.port.key_wait_seconds = 0  # the observing poll's own resolver gives up at once
    pause = _Pause()
    env.service.port.after_version_rollback = pause.hook
    reconciler = asyncio.create_task(env.service.reconcile_pending_outcomes())
    await _wait(pause.reached)
    (first,) = seen.witnesses  # the first transaction was admitted, then rolled back
    assert _link(env, check)["access_checked_at"] == first
    cause(env)
    env.clock.now += 1
    await env.service.poll_once()
    (observed,) = _events_logged(caplog, "study_review.revocation_observed")
    assert first < observed.observed_at
    pause.release.set()
    assert await reconciler == 1
    assert seen.witnesses == [first]  # no second witness: the retry was never admitted
    assert len(seen.reviews) == 1  # no further Practice transaction started
    row = _link(env, check)
    assert (row["state"], row["refusal"], row["pending_answer"], row["access_checked_at"]) == (
        "refused",
        "access_lost",
        None,
        first,
    )
    assert _events(env, check.entry_id) == [] and _practice_row(env, check.entry_id) == before
    assert await env.service.revocation_check(env.ledger) == 0
    assert _events_logged(caplog, "study_review.write_after_revocation") == []


async def test_port_a_version_retry_earns_a_new_admission_and_keeps_the_committed_witness(
    port_env, monkeypatch
):
    """AC-69 (b): with no revocation the retry is admitted again and records once."""
    env = port_env
    check = await _due_check(env)
    ticks = itertools.count(1)
    env.port._clock = lambda: 1000.0 + next(ticks)
    _one_conflict(monkeypatch)
    seen = _spy_writes(env, monkeypatch)
    marks = []
    env.port.before_final_admission = lambda key: marks.append(key)
    result = await _record(env, check)
    assert (result.kind, result.attempts, result.late) == ("recorded", 2, False)
    assert len(marks) == 2 and len(seen.reviews) == 2  # one admission per transaction
    first, second = seen.witnesses
    assert first < second
    row = _link(env, check)
    assert (row["state"], row["access_checked_at"]) == ("recorded", second)
    assert row["access_checked_at"] < _store(env).read_event(check.key)["reviewed_at"]
    assert len(_events(env, check.entry_id)) == 1


async def test_port_a_replay_of_a_committed_event_writes_no_witness_and_replaces_none(
    port_env, monkeypatch
):
    """AC-69 (c): reconciliation under the original key keeps the commit's admission evidence."""
    env = port_env
    check = await _due_check(env)
    _crash_at(env.port, "after_practice")
    with pytest.raises(SimulatedCrash):
        await _record(env, check)
    _unlink_crash(env.port)
    committed = _link(env, check)["access_checked_at"]
    assert committed == 1000.0 and _link(env, check)["state"] == "pending"
    env.port._clock = lambda: 5000.0  # a later admission would persist a different time
    seen = _spy_writes(env, monkeypatch)
    admissions = []
    env.port.before_final_admission = lambda key: admissions.append(key)
    for _ in range(2):  # the reconciliation, then a replay of the recorded link
        result = await _record(env, check)
        assert (result.kind, result.late, result.replayed) == ("recorded", False, True)
    assert seen.witnesses == [] and seen.reviews == [] and admissions == []
    assert _link(env, check)["access_checked_at"] == committed
    assert len(_events(env, check.entry_id)) == 1


async def test_loop_a_revocation_observed_between_the_mark_and_the_confirm_stops_the_write(
    loop_env, monkeypatch, caplog
):
    """6.9 step 7: no observation may fall between the decision and its witness unnoticed."""
    env = loop_env
    caplog.set_level(logging.INFO)
    check = await _due_check(env)
    await env.service.poll_once()
    seen = _spy_writes(env, monkeypatch)
    noted = env.ledger.note_access_check

    def witness_then_observe(*args):
        result = noted(*args)
        env.clock.now += 1
        env.write_profile(members=[])  # a poll observes the removal while the witness is written
        env.service._observe_members(env.service.profile(), set(), {})
        return result

    monkeypatch.setattr(env.ledger, "note_access_check", witness_then_observe)
    result = await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    assert (result.kind, result.refusal) == ("refused", "access_lost")
    assert seen.reviews == [] and _events(env, check.entry_id) == []
    (interval,) = env.service.revoked_intervals(*env.scope)
    witness = _link(env, check)["access_checked_at"]
    assert witness <= interval["observed_at"]  # taken under the mutex before the observation
    assert await env.service.revocation_check(env.ledger) == 0


async def test_loop_the_admission_gate_holds_no_mutex_across_reads_or_writes(loop_env, monkeypatch):
    """6.9 step 7: the revoked-interval mutex covers in-memory decisions only."""
    env = loop_env
    check = await _due_check(env)
    await env.service.poll_once()
    mutex = env.service._intervals_mutex
    held = []

    def watch(name, real):
        def call(*args, **kwargs):
            held.append((name, mutex.locked()))
            return real(*args, **kwargs)

        return call

    monkeypatch.setattr(env.access, "current_account", watch("account", env.access.current_account))
    monkeypatch.setattr(env.service, "profile", watch("profile", env.service.profile))
    monkeypatch.setattr(
        env.ledger, "note_access_check", watch("witness", env.ledger.note_access_check)
    )
    monkeypatch.setattr(PracticeStore, "review", watch("practice", PracticeStore.review))
    monkeypatch.setattr(PracticeStore, "read_event", watch("event", PracticeStore.read_event))
    result = await env.service.port.record(env.workspace, check.pin, check.op, env.ledger)
    assert result.kind == "recorded"
    names = {name for name, _ in held}
    assert {"account", "profile", "witness", "practice", "event"} <= names
    assert [name for name, locked in held if locked] == []


# -- T19 (H1): one settlement path; AC-15 on the product loop (AC-71) --


async def test_loop_expiry_scrubs_content_and_the_reconciler_settles_every_link_ac15(
    loop_env, monkeypatch
):
    """AC-15 on the product path: expiry deletes content and settles nothing; the reconciler
    settles each pending link through the keyed resolver; retention later deletes links."""
    env = loop_env
    recorded = await _due_check(env)
    assert (
        await env.service.port.record(env.workspace, recorded.pin, recorded.op, env.ledger)
    ).kind == "recorded"
    unsent = await _due_check(env, question_id="q-unsent")  # tx1 only: no event
    committed = await _due_check(env, question_id="q-committed")
    await _write_then_cut(env, committed)  # event committed, tx2 never ran
    witness = _link(env, committed)["access_checked_at"]
    shadow_only = publish(env.ledger, env.scope, entry=99)
    schedule(env.ledger, shadow_only, remind=False, scope=env.scope)  # a notice-free shadow row
    assert table(env.ledger, "SELECT count(*) AS n FROM study_review_notices")[0]["n"] >= 1
    assert table(env.ledger, "SELECT count(*) AS n FROM study_review_shadow_notices")[0]["n"] >= 1
    events = {c.key: len(_events(env, c.entry_id)) for c in (recorded, unsent, committed)}
    lookups = []
    real_read = PracticeStore.read_event
    monkeypatch.setattr(
        PracticeStore, "read_event", lambda self, key: lookups.append(key) or real_read(self, key)
    )
    expires = max(
        r["expires_at"] for r in table(env.ledger, "SELECT expires_at FROM study_review_items")
    )
    env.clock.now = expires + 1
    await env.service.poll_once()
    assert table(env.ledger, "SELECT * FROM study_review_guidance") == []
    assert table(env.ledger, "SELECT * FROM study_review_notices") == []
    assert table(env.ledger, "SELECT * FROM study_review_shadow_notices") == []
    assert {unsent.key, committed.key} <= set(lookups)  # the resolver read the event first
    gone = _link(env, unsent)
    assert (gone["state"], gone["refusal"], gone["pending_answer"]) == (
        "refused",
        "native_source_unavailable",
        None,
    )
    late = _link(env, committed)
    assert (late["state"], late["late"], late["access_checked_at"], late["pending_answer"]) == (
        "recorded",
        1,
        witness,
        None,
    )
    kept = _link(env, recorded)
    assert (kept["state"], kept["entry_id"], kept["native_request_id"]) == (
        "recorded",
        recorded.entry_id,
        recorded.key,
    )
    assert {c.key: len(_events(env, c.entry_id)) for c in (recorded, unsent, committed)} == events
    retain = max(
        r["retain_until"]
        for r in table(env.ledger, "SELECT retain_until FROM study_review_check_outcomes")
    )
    env.clock.now = retain + 1
    for _ in range(3):
        await env.service.poll_once()
    assert table(env.ledger, "SELECT * FROM study_review_check_outcomes") == []
    assert {c.key: len(_events(env, c.entry_id)) for c in (recorded, unsent, committed)} == events


_GOOD = {"rating": "good", "outcome": {"correct": True, "due_at": 1.0}}


@pytest.mark.parametrize(
    "fault",
    [
        "unreadable",
        {"rating": "bogus", "outcome": {}},
        {"rating": "good"},
        {**_GOOD, "outcome": "good"},
        {**_GOOD, "outcome": {"correct": True, "due_at": "tomorrow"}},
        {**_GOOD, "outcome": {"correct": True, "due_at": float("inf")}},
        {**_GOOD, "outcome": {"correct": True, "due_at": float("nan")}},
        {**_GOOD, "outcome": {"correct": "yes", "due_at": 1.0}},
        "good",
    ],
    ids=[
        "unreadable",
        "bogus_rating",
        "no_outcome",
        "outcome_not_a_dict",
        "string_due_at",
        "infinite_due_at",
        "nan_due_at",
        "string_correct",
        "event_not_a_dict",
    ],
)
async def test_loop_an_expired_link_stays_pending_while_its_event_cannot_be_read(
    loop_env, monkeypatch, fault
):
    """AC-15 / AC-71: an unreadable or malformed event read never settles the link.

    The malformed shapes are those the removed ledger expiry callback rejected (FINAL F5),
    now on the product path: the reconciler's event read through the port.
    """
    env = loop_env
    check = await _due_check(env)
    real_read = PracticeStore.read_event

    def failing(self, key):
        if fault == "unreadable":
            raise sqlite3.OperationalError("database is locked")
        return fault

    monkeypatch.setattr(PracticeStore, "read_event", failing)
    expires = table(env.ledger, "SELECT expires_at FROM study_review_items")[0]["expires_at"]
    env.clock.now = expires + 1
    await env.service.poll_once()
    assert table(env.ledger, "SELECT * FROM study_review_guidance") == []  # content still expires
    assert _link(env, check)["state"] == "pending"
    monkeypatch.setattr(PracticeStore, "read_event", real_read)
    env.clock.now += 1
    await env.service.poll_once()
    row = _link(env, check)
    assert (row["state"], row["refusal"], row["pending_answer"]) == (
        "refused",
        "native_source_unavailable",
        None,
    )


async def test_no_code_outside_the_port_settles_an_outcome_link():
    """AC-71 (a): one settlement path; the test-only expiry callback is gone."""
    import ast
    import inspect
    from pathlib import Path

    assert list(inspect.signature(StudyReviewLedger.retire_expired).parameters) == ["self"]
    root = Path(__file__).resolve().parents[2]
    callers = set()
    for package in ("deeptutor", "deeptutor_cli"):
        for path in (root / package).rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            assert "native_event=" not in text, path
            for node in ast.walk(ast.parse(text)):
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                for call in ast.walk(node):
                    if (
                        isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Attribute)
                        and call.func.attr in {"record_outcome", "refuse_outcome", "_settle_link"}
                    ):
                        callers.add((path.relative_to(root).as_posix(), node.name, call.func.attr))
    ledger = "deeptutor/services/responsibility/study_review_ledger.py"
    port = "deeptutor/app/study_review_checks.py"
    # Only the ledger's own tx2 methods move a link to a terminal state ...
    assert {(path, name) for path, name, attr in callers if attr == "_settle_link"} == {
        (ledger, "record_outcome"),
        (ledger, "refuse_outcome"),
    }
    # ... and only the port's keyed resolver calls them.
    assert {path for path, _, attr in callers if attr != "_settle_link"} == {port}
