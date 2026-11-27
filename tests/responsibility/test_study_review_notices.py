"""Ledger-level guidance, outcome links and due notices (FIRST_SLICE.md T5).

Everything here runs against a real ledger with a synthetic clock; no Practice store is read.
The Practice side is represented by the values the port would pass in.
"""

from contextlib import closing
from datetime import datetime, timezone
import json
import logging
import sqlite3
from types import SimpleNamespace

import pytest

from deeptutor.services.responsibility import study_review_checks as checks
from deeptutor.services.responsibility.study_review_errors import (
    StudyReviewConflict,
    StudyReviewNotFound,
)
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger

OWNER = ("adult", "biology")
OTHER_SPACE = ("adult", "algebra")
OTHER_OWNER = ("neighbor", "biology")
CHOICES = {"profile_id": "authorized-pilot", "model_id": "authorized-model"}
WINDOW = {"tz": "Europe/London", "start": 480, "end": 1260}
FAR = 4_000_000_000.0
DELAY = 12 * 3600
MONDAY_1920 = datetime(2026, 11, 23, 19, 20, tzinfo=timezone.utc).timestamp()
RESULT = {
    "recap": [{"text": "Recap", "citations": []}],
    "worked_example": {"text": "Worked example", "citations": []},
    "checks": [],
    "questions": [
        {"question": f"Question {i}", "answer": f"Reference {i}", "citations": []}
        for i in range(1, 6)
    ],
}
ONE_QUESTION = {**RESULT, "questions": RESULT["questions"][:1]}


def pin(entry=7):
    return {
        "kind": "practice",
        "resource_id": "",
        "item_id": str(entry),
        "evidence_id": "",
        "offer_id": f"offer-{entry}",
        "offer_version": 3,
        "digest": "d" * 64,
        "source_title": "Source",
    }


@pytest.fixture
def clock():
    return SimpleNamespace(now=MONDAY_1920)


@pytest.fixture
def ledger(tmp_path, clock):
    return StudyReviewLedger(tmp_path / "reviews.sqlite3", clock=lambda: clock.now)


@pytest.fixture
def seq():
    counter = iter(range(10_000))
    return lambda prefix="cmd": f"{prefix}-{next(counter)}"


def publish(ledger, scope=OWNER, *, entry=7, result=ONE_QUESTION, retention=5 * 86400, source=None):
    row = ledger.admit(
        *scope,
        f"admit-{entry}-{datetime.now().timestamp()}",
        source if source is not None else pin(entry),
        "Title",
        ["Explain it"],
        CHOICES,
        retention_seconds=retention,
    )
    run = ledger.claim({scope})
    assert run is not None and run["id"] == row["id"]
    assert ledger.checkpoint(
        run["id"], run["revision"], run["lease_id"], phase="verifying", draft={"recap": "d"}
    )
    assert ledger.finish(run["id"], run["revision"], run["lease_id"], state="ready", result=result)
    return row["id"]


def act(ledger, rid, version, action, *, scope=OWNER, revision=1, **fields):
    fields.setdefault("pilot_ends_at", FAR)
    fields.setdefault("binding", "practice")
    fields.setdefault("due_notices", "visible")
    return ledger.guided_action(*scope, rid, revision, version, action, **fields)


def schedule(ledger, rid, *, remind=True, window=WINDOW, scope=OWNER, revision=1, **fields):
    started = act(ledger, rid, 0, "reveal", scope=scope, revision=revision, **fields)
    options = {"remind": remind}
    if window is not None:
        options["window"] = window
    return act(
        ledger,
        rid,
        started["version"],
        "advance",
        scope=scope,
        revision=revision,
        **options,
        **fields,
    )


def table(ledger, sql, *params):
    with sqlite3.connect(ledger.path) as connection:
        connection.row_factory = sqlite3.Row
        return [dict(row) for row in connection.execute(sql, params).fetchall()]


def notice(ledger, rid, revision=1):
    rows = table(
        ledger, "SELECT * FROM study_review_notices WHERE id=? AND revision=?", rid, revision
    )
    return rows[0] if rows else None


def link(ledger, rid, revision=1):
    rows = table(
        ledger, "SELECT * FROM study_review_check_outcomes WHERE id=? AND revision=?", rid, revision
    )
    return rows[0] if rows else None


# -- AC-6: a notice is deferred outside the window and released within two seconds of opening --


def test_notice_is_deferred_until_the_window_opens_and_released_within_two_seconds(
    ledger, clock, seq
):
    rid = publish(ledger)
    scheduled = schedule(ledger, rid)
    assert scheduled["phase"] == "scheduled" and scheduled["remind"] is True
    assert scheduled["window"] == WINDOW
    assert scheduled["scheduled_at"] == MONDAY_1920 and scheduled["due_at"] == MONDAY_1920 + DELAY
    assert scheduled["notice"] == {"state": "deferred", "reason": "quiet", "available_at": None}
    row = notice(ledger, rid)
    assert row["notice_id"] == checks.notice_id(rid, 1)
    assert row["due_at"] == MONDAY_1920 + DELAY  # Tue 07:20 London (GMT)

    window_opens = datetime(2026, 11, 24, 8, 0, tzinfo=timezone.utc).timestamp()
    clock.now = window_opens - 1
    assert ledger.release_due_notices() == []
    assert notice(ledger, rid)["state"] == "deferred"
    clock.now = window_opens + 1.5
    (event,) = ledger.release_due_notices()
    assert (event["from"], event["to"], event["reason"]) == ("deferred", "available", None)
    assert event["lag_s"] <= 2
    row = notice(ledger, rid)
    assert (row["state"], row["reason"], row["available_day"]) == ("available", None, "2026-11-24")
    assert row["available_at"] == clock.now
    assert ledger.release_due_notices() == []  # released once


def test_a_notice_due_inside_the_window_is_pending_then_released_at_due(ledger, clock):
    clock.now = datetime(2026, 11, 23, 8, 0, tzinfo=timezone.utc).timestamp()  # due 20:00
    rid = publish(ledger)
    assert schedule(ledger, rid)["notice"]["state"] == "pending"
    assert ledger.release_due_notices() == []
    clock.now += DELAY
    assert [e["to"] for e in ledger.release_due_notices()] == ["available"]


# -- AC-7: one notice a day per owner and workspace --


def test_the_second_notice_of_a_day_is_capped_without_taking_the_day(ledger, clock):
    first, second = publish(ledger, entry=1), publish(ledger, entry=2)
    for rid in (first, second):
        schedule(ledger, rid)
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    events = ledger.release_due_notices()
    assert sorted(e["to"] for e in events) == ["available", "suppressed"]
    rows = {row["id"]: row for row in table(ledger, "SELECT * FROM study_review_notices")}
    states = sorted((row["state"], row["reason"]) for row in rows.values())
    assert states == [("available", None), ("suppressed", "cap")]
    capped = next(row for row in rows.values() if row["state"] == "suppressed")
    assert capped["available_at"] is None and capped["available_day"] is None
    # No IntegrityError on a later poll, and both checks stay listed in Continue.
    clock.now += 60
    assert ledger.release_due_notices() == []
    assert sorted(ledger.guided_targets(*OWNER)) == sorted([(first, 1), (second, 1)])
    assert len(ledger.list_notices(*OWNER)) == 1


def test_each_workspace_gets_its_own_daily_notice(ledger, clock):
    in_a, in_b = publish(ledger, OWNER, entry=1), publish(ledger, OTHER_SPACE, entry=2)
    schedule(ledger, in_a, scope=OWNER)
    schedule(ledger, in_b, scope=OTHER_SPACE)
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    assert sorted(e["to"] for e in ledger.release_due_notices()) == ["available", "available"]
    assert [n["review_id"] for n in ledger.list_notices(*OWNER)] == [in_a]
    assert [n["review_id"] for n in ledger.list_notices(*OTHER_SPACE)] == [in_b]
    assert ledger.list_notices(*OTHER_OWNER) == []


def test_a_stopped_released_notice_keeps_its_day_so_the_cap_still_holds(ledger, clock, seq):
    first, second = publish(ledger, entry=1), publish(ledger, entry=2)
    for rid in (first, second):
        schedule(ledger, rid)
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    ledger.release_due_notices()
    released = next(
        row
        for row in table(ledger, "SELECT * FROM study_review_notices")
        if row["state"] == "available"
    )
    ledger.suppress_notices(*OWNER, "access_lost", review_id=released["id"], revision=1)
    row = notice(ledger, released["id"])
    assert (row["state"], row["reason"], row["available_day"]) == (
        "suppressed",
        "access_lost",
        "2026-11-24",
    )
    # The suppressed notice's day still counts: a third notice due the same local day is capped.
    third = publish(ledger, entry=3)
    schedule(ledger, third, window={**WINDOW, "start": 0, "end": 1440})
    clock.now += DELAY + 60  # 21:01 UTC, still 24 Nov in London
    assert [e["reason"] for e in ledger.release_due_notices()] == ["cap"]
    assert notice(ledger, third)["available_day"] is None
    fourth = publish(ledger, entry=4)
    schedule(ledger, fourth)
    clock.now = datetime(2026, 11, 25, 10, 0, tzinfo=timezone.utc).timestamp()
    # A new local day: a fresh review can release; nothing collides with the old day.
    assert [e["to"] for e in ledger.release_due_notices()] == ["available"]


# -- AC-27 and AC-61: acknowledge, stop and re-enable --


def released_notice(ledger, clock, rid):
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    ledger.release_due_notices()
    return notice(ledger, rid)["notice_id"]


def test_acknowledge_not_now_is_idempotent_and_leaves_the_check_in_continue(ledger, clock, seq):
    rid = publish(ledger)
    schedule(ledger, rid)
    notice_id = released_notice(ledger, clock, rid)
    shown = ledger.acknowledge_notice(*OWNER, notice_id, seq(), "not_now")
    assert shown["state"] == "acknowledged"
    assert ledger.acknowledge_notice(*OWNER, notice_id, seq(), "opened")["state"] == "acknowledged"
    assert ledger.list_notices(*OWNER) == []
    assert ledger.guided_targets(*OWNER) == [(rid, 1)]
    command = seq()
    ledger.acknowledge_notice(*OWNER, notice_id, command, "opened")
    assert (
        ledger.acknowledge_notice(*OWNER, notice_id, command, "opened")["state"] == "acknowledged"
    )
    with pytest.raises(StudyReviewConflict):
        ledger.acknowledge_notice(*OWNER, notice_id, command, "not_now")  # changed payload
    assert ledger.command(*OWNER, command)["action"] == "notice:acknowledge"


def test_acknowledging_a_notice_that_is_not_available_is_refused(ledger, clock, seq):
    rid = publish(ledger)
    schedule(ledger, rid)
    pending = notice(ledger, rid)["notice_id"]
    with pytest.raises(StudyReviewConflict):
        ledger.acknowledge_notice(*OWNER, pending, seq(), "opened")
    with pytest.raises(StudyReviewNotFound):
        ledger.acknowledge_notice(*OTHER_OWNER, pending, seq(), "opened")
    with pytest.raises(StudyReviewNotFound):
        ledger.acknowledge_notice(*OWNER, "0" * 32, seq(), "opened")


def test_stop_suppresses_with_opt_in_off_bumps_the_version_and_blocks_a_released_reenable(
    ledger, clock, seq
):
    rid = publish(ledger)
    view = schedule(ledger, rid)
    notice_id = released_notice(ledger, clock, rid)
    stopped = ledger.stop_notice(*OWNER, notice_id, seq())
    assert (stopped["state"], stopped["reason"]) == ("suppressed", "opt_in_off")
    current = ledger.guided(*OWNER, rid, 1, "practice")
    assert current["version"] == view["version"] + 1 and current["remind"] is False
    assert ledger.stop_notice(*OWNER, notice_id, seq())["reason"] == "opt_in_off"
    assert ledger.guided(*OWNER, rid, 1, "practice")["version"] == current["version"]
    # A stale tab holding the pre-stop version is refused.
    with pytest.raises(StudyReviewConflict):
        act(ledger, rid, view["version"], "remind", remind=False)
    # Released once, so reminders are not offered again for this check (AC-61, second case).
    with pytest.raises(StudyReviewConflict):
        act(ledger, rid, current["version"], "remind", remind=True, window=WINDOW)


def test_stop_before_release_can_be_reversed_into_pending_or_deferred(ledger, clock, seq):
    rid = publish(ledger)
    view = schedule(ledger, rid)
    notice_id = notice(ledger, rid)["notice_id"]
    ledger.stop_notice(*OWNER, notice_id, seq())
    stopped = ledger.guided(*OWNER, rid, 1, "practice")
    assert stopped["notice"]["reason"] == "opt_in_off"
    again = act(ledger, rid, stopped["version"], "remind", remind=True, window=WINDOW)
    assert again["remind"] is True
    assert again["notice"] == {"state": "deferred", "reason": "quiet", "available_at": None}
    # The same behaviour through the guided remind=false action.
    off = act(ledger, rid, again["version"], "remind", remind=False)
    assert off["remind"] is False and off["notice"]["reason"] == "opt_in_off"
    wider = {**WINDOW, "start": 0, "end": 1440}
    on = act(ledger, rid, off["version"], "remind", remind=True, window=wider)
    assert on["notice"]["state"] == "pending" and on["window"] == wider
    assert notice(ledger, rid)["window_json"] == json.dumps(
        wider, sort_keys=True, separators=(",", ":")
    )
    assert view["version"] < on["version"]


def test_remind_needs_a_visible_mode_a_window_and_a_scheduled_check(ledger, clock):
    rid = publish(ledger)
    view = schedule(ledger, rid, remind=False, window=None)
    assert view["remind"] is False and view["notice"] is None
    with pytest.raises(ValueError):
        act(ledger, rid, view["version"], "remind", remind=True)  # no window
    with pytest.raises(StudyReviewConflict):
        act(
            ledger, rid, view["version"], "remind", remind=True, window=WINDOW, due_notices="shadow"
        )
    with pytest.raises(ValueError):
        act(
            ledger,
            rid,
            view["version"],
            "remind",
            remind=True,
            window={"tz": "Nowhere", "start": 1, "end": 900},
        )
    with pytest.raises(StudyReviewConflict):
        act(ledger, rid, view["version"], "remind", remind=False)  # nothing to turn off


# -- AC-28: shadow mode and reminder-off measurement --


def test_reminder_off_writes_no_notice_but_a_shadow_row_that_would_release(ledger, clock):
    rid = publish(ledger)
    view = schedule(ledger, rid, remind=False)
    assert view["remind"] is False and view["notice"] is None
    assert table(ledger, "SELECT * FROM study_review_notices") == []
    (shadow,) = table(ledger, "SELECT * FROM study_review_shadow_notices")
    assert shadow["state"] == "waiting" and shadow["due_at"] == MONDAY_1920 + DELAY
    clock.now = datetime(2026, 11, 24, 7, 30, tzinfo=timezone.utc).timestamp()
    ledger.release_due_notices()
    assert table(ledger, "SELECT state FROM study_review_shadow_notices")[0]["state"] == "waiting"
    clock.now = datetime(2026, 11, 24, 8, 5, tzinfo=timezone.utc).timestamp()
    ledger.release_due_notices()
    (shadow,) = table(ledger, "SELECT * FROM study_review_shadow_notices")
    assert (shadow["state"], shadow["would_release_day"]) == ("would_release", "2026-11-24")
    assert shadow["would_release_at"] == clock.now
    assert ledger.list_notices(*OWNER) == []  # never surfaces to the learner


def test_shadow_mode_rejects_a_reminder_and_records_shadow_rows_only(ledger, clock):
    rid = publish(ledger)
    started = act(ledger, rid, 0, "reveal", due_notices="shadow")
    with pytest.raises(StudyReviewConflict):
        act(
            ledger,
            rid,
            started["version"],
            "advance",
            due_notices="shadow",
            remind=True,
            window=WINDOW,
        )
    view = act(
        ledger,
        rid,
        started["version"],
        "advance",
        due_notices="shadow",
        remind=False,
        window=WINDOW,
    )
    assert view["remind"] is False and view["notice"] is None
    assert [row["state"] for row in table(ledger, "SELECT * FROM study_review_shadow_notices")] == [
        "waiting"
    ]
    assert table(ledger, "SELECT * FROM study_review_notices") == []


def test_a_shadow_row_counts_the_cap_against_real_notices_and_other_shadow_rows(ledger, clock):
    real, shadowed, second_shadow = (publish(ledger, entry=n) for n in (1, 2, 3))
    schedule(ledger, real)
    schedule(ledger, shadowed, remind=False)
    schedule(ledger, second_shadow, remind=False)
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    ledger.release_due_notices()
    states = {
        r["id"]: r["state"] for r in table(ledger, "SELECT * FROM study_review_shadow_notices")
    }
    assert states == {shadowed: "would_cap", second_shadow: "would_cap"}
    shadow_rows = table(ledger, "SELECT * FROM study_review_shadow_notices")
    assert all(row["would_release_day"] == "2026-11-24" for row in shadow_rows)
    assert notice(ledger, real)["state"] == "available"


def test_submitting_the_check_closes_its_shadow_row_and_settles_its_notice(ledger, clock, seq):
    shadowed, reminded = publish(ledger, entry=1), publish(ledger, entry=2)
    schedule(ledger, shadowed, remind=False)
    schedule(ledger, reminded)
    clock.now += DELAY - 3600  # before the due time of both
    clock.now = datetime(2026, 11, 24, 8, 30, tzinfo=timezone.utc).timestamp()
    for rid, entry in ((shadowed, 1), (reminded, 2)):
        version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
        ledger.submit_check(
            *OWNER,
            rid,
            1,
            version,
            command_id=seq(),
            answer="a",
            entry_id=entry,
            entry_version=0,
            correct=True,
        )
    assert table(ledger, "SELECT state FROM study_review_shadow_notices")[0]["state"] == "closed"
    assert notice(ledger, reminded)["state"] == "suppressed"
    assert notice(ledger, reminded)["reason"] == "stale"  # never released: nothing to acknowledge


def test_an_available_notice_is_acknowledged_by_a_submitted_check(ledger, clock, seq):
    rid = publish(ledger)
    schedule(ledger, rid)
    notice_id = released_notice(ledger, clock, rid)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="a",
        entry_id=7,
        entry_version=2,
        correct=True,
    )
    row = notice(ledger, rid)
    assert (row["notice_id"], row["state"]) == (notice_id, "acknowledged")
    assert row["acknowledged_at"] == clock.now and row["available_day"] == "2026-11-24"


# -- AC-57: a later revision supersedes the earlier revision's notice --


def test_a_later_revision_scheduling_supersedes_the_earlier_open_notice(ledger, clock):
    rid = publish(ledger, result=ONE_QUESTION)
    schedule(ledger, rid)
    assert notice(ledger, rid)["state"] == "deferred"
    ledger.action(*OWNER, rid, 1, "request_changes")
    run = ledger.claim({OWNER})
    ledger.checkpoint(run["id"], 2, run["lease_id"], phase="verifying", draft={"recap": "d"})
    assert ledger.finish(run["id"], 2, run["lease_id"], state="ready", result=ONE_QUESTION)
    schedule(ledger, rid, revision=2)
    first, second = notice(ledger, rid, 1), notice(ledger, rid, 2)
    assert (first["state"], first["reason"]) == ("suppressed", "superseded_by_revision")
    assert second["state"] == "deferred"
    assert first["notice_id"] != second["notice_id"]
    assert ledger.guided(*OWNER, rid, 1, "practice")["phase"] == "scheduled"  # check stays valid


# -- native checks: tx1, tx2, recovery --


def due_check(ledger, clock, *, entry=7, result=ONE_QUESTION, remind=True, scope=OWNER):
    rid = publish(ledger, scope, entry=entry, result=result)
    schedule(ledger, rid, remind=remind, scope=scope)
    clock.now += DELAY + 840  # 08:14 on Tuesday
    return rid


def test_objective_check_freezes_the_payload_then_records_the_outcome(ledger, clock, seq):
    rid = due_check(ledger, clock)
    due = ledger.guided(*OWNER, rid, 1, "practice")
    assert due["phase"] == "due" and due["question"] is None and due["reference"] is None
    assert due["binding"] == "practice" and due["total"] == 1
    command = seq()
    first = ledger.submit_check(
        *OWNER,
        rid,
        1,
        due["version"],
        command_id=command,
        answer="  B  ",
        confidence=3,
        entry_id=7,
        entry_version=4,
        correct=True,
        preceded_by_native=False,
    )
    assert first["replayed"] is False and first["version"] == due["version"] + 1
    key = checks.native_request_id(rid, 1, due["version"])
    assert first["native_request_id"] == key
    origin = first["payload"]["origin"]
    assert first["payload"]["answer"] == "B" and first["payload"]["rating"] == "good"
    assert first["payload"]["self_report"] is False
    assert origin == checks.origin_record(rid, 1, DELAY + 840, False)
    row = link(ledger, rid)
    assert (row["state"], row["pending_answer"], row["confidence"], row["entry_version"]) == (
        "pending",
        "B",
        3,
        4,
    )
    assert (row["offer_id"], row["offer_version"], row["aid"], row["reference_access"]) == (
        "offer-7",
        3,
        "none_offered",
        "retrievable",
    )
    assert row["retain_until"] == clock.now + 180 * 86400 and row["delay_seconds"] == DELAY + 840
    view = ledger.guided(*OWNER, rid, 1, "practice")
    assert view["phase"] == "submitted" and view["answer"] == "B" and view["needs_rating"] is False
    assert view["outcome"]["state"] == "pending" and view["version"] == first["version"]
    assert ledger.guided_targets(*OWNER) == [(rid, 1)]  # "Saving to Practice..."
    assert ledger.guided_status(*OWNER, rid, 1)["phase"] == "submitted"
    assert ledger.command(*OWNER, command)["action"] == "guided:check"

    outcome = ledger.record_outcome(
        rid, 1, key, "good", True, clock.now + 3 * 86400, access_checked_at=clock.now + 1
    )
    assert outcome["state"] == "recorded" and outcome["correct"] is True
    assert outcome["native_due_at"] == clock.now + 3 * 86400
    row = link(ledger, rid)
    assert row["pending_answer"] is None and row["access_checked_at"] == clock.now + 1
    assert row["recorded_at"] == clock.now and row["late"] == 0
    done = ledger.guided(*OWNER, rid, 1, "practice")
    assert done["phase"] == "checked" and done["version"] == first["version"] + 1
    assert done["outcome"]["rating"] == "good"
    assert table(ledger, "SELECT last_command FROM study_review_guidance")[0]["last_command"] == (
        "native:recorded"
    )
    assert ledger.guided_targets(*OWNER) == []
    # Idempotent on a terminal link, whatever the second caller thinks happened.
    assert ledger.record_outcome(rid, 1, key, "good", True, None, access_checked_at=1.0) == outcome
    assert ledger.refuse_outcome(rid, 1, key, "access_lost") == outcome
    assert ledger.guided(*OWNER, rid, 1, "practice")["version"] == done["version"]


def test_a_wrong_answer_freezes_the_rating_again(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    frozen = ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="C",
        entry_id=7,
        entry_version=0,
        correct=False,
    )
    assert frozen["payload"]["rating"] == "again"
    with pytest.raises(StudyReviewConflict):  # the recorded rating must be the frozen one
        ledger.record_outcome(
            rid, 1, frozen["native_request_id"], "good", False, None, access_checked_at=1.0
        )
    outcome = ledger.record_outcome(
        rid, 1, frozen["native_request_id"], "again", False, clock.now + 600, access_checked_at=1.0
    )
    assert outcome["correct"] is False and outcome["rating"] == "again"


def test_the_same_command_replays_and_a_changed_payload_or_stale_version_conflicts(
    ledger, clock, seq
):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    command = seq()
    options = dict(command_id=command, entry_id=7, entry_version=0, correct=True)
    first = ledger.submit_check(*OWNER, rid, 1, version, answer="B", **options)
    replay = ledger.submit_check(*OWNER, rid, 1, version, answer="B", **options)
    assert replay["replayed"] is True
    assert replay["native_request_id"] == first["native_request_id"]
    assert replay["payload"] == first["payload"]
    assert len(table(ledger, "SELECT * FROM study_review_check_outcomes")) == 1
    with pytest.raises(StudyReviewConflict):
        ledger.submit_check(*OWNER, rid, 1, version, answer="A different one", **options)
    with pytest.raises(StudyReviewConflict):  # another device, same version, new command
        ledger.submit_check(
            *OWNER,
            rid,
            1,
            version,
            command_id=seq(),
            answer="B",
            entry_id=7,
            entry_version=0,
            correct=True,
        )
    assert len(table(ledger, "SELECT * FROM study_review_check_outcomes")) == 1


def test_submit_check_refuses_a_check_that_is_not_due_practice_bound_or_for_the_entry(
    ledger, clock, seq
):
    rid = publish(ledger)
    scheduled = schedule(ledger, rid)
    options = dict(command_id=seq(), answer="B", entry_id=7, entry_version=0, correct=True)
    with pytest.raises(StudyReviewConflict):  # scheduled, not yet due
        ledger.submit_check(*OWNER, rid, 1, scheduled["version"], **options)
    clock.now += DELAY
    with pytest.raises(StudyReviewConflict):  # another entry than the pin
        ledger.submit_check(
            *OWNER, rid, 1, scheduled["version"], **{**options, "command_id": seq(), "entry_id": 8}
        )
    with pytest.raises(StudyReviewNotFound):  # another member
        ledger.submit_check(
            *OTHER_OWNER, rid, 1, scheduled["version"], **{**options, "command_id": seq()}
        )
    private = publish(ledger, entry=5)
    started = act(ledger, private, 0, "reveal", binding="private")
    ready = act(ledger, private, started["version"], "advance", binding="private")
    clock.now += DELAY
    with pytest.raises(StudyReviewConflict):  # a private binding never writes to Practice
        ledger.submit_check(
            *OWNER,
            private,
            1,
            ready["version"],
            **{**options, "command_id": seq(), "entry_id": 5},
        )
    assert table(ledger, "SELECT * FROM study_review_check_outcomes") == []


def test_prose_check_is_submitted_then_rated_once_with_a_self_report(ledger, clock, seq):
    rid = due_check(ledger, clock, entry=9)
    due = ledger.guided(*OWNER, rid, 1, "practice")
    submitted = act(ledger, rid, due["version"], "check", answer="My own words", confidence=2)
    assert submitted["phase"] == "submitted" and submitted["needs_rating"] is True
    assert submitted["answer"] == "My own words" and submitted["outcome"] is None
    assert table(ledger, "SELECT * FROM study_review_check_outcomes") == []
    assert ledger.guided_targets(*OWNER) == [(rid, 1)]
    rated = ledger.rate(
        *OWNER,
        rid,
        1,
        submitted["version"],
        command_id=seq(),
        rating="hard",
        entry_id=9,
        entry_version=1,
        preceded_by_native=True,
    )
    assert rated["payload"]["self_report"] is True and rated["payload"]["rating"] == "hard"
    assert rated["payload"]["answer"] == "My own words"
    assert rated["payload"]["origin"]["preceded_by_native"] is True
    row = link(ledger, rid)
    assert (row["self_report"], row["correct"], row["confidence"], row["preceded_by_native"]) == (
        1,
        None,
        None,
        1,
    )
    pending = ledger.guided(*OWNER, rid, 1, "practice")
    assert pending["needs_rating"] is False and pending["outcome"]["self_report"] is True
    outcome = ledger.record_outcome(
        rid, 1, rated["native_request_id"], "hard", None, clock.now + 86400, access_checked_at=2.0
    )
    assert outcome["state"] == "recorded" and outcome["correct"] is None
    assert ledger.guided(*OWNER, rid, 1, "practice")["phase"] == "checked"
    with pytest.raises(StudyReviewConflict):  # a second rating
        ledger.rate(
            *OWNER,
            rid,
            1,
            ledger.guided(*OWNER, rid, 1, "practice")["version"],
            command_id=seq(),
            rating="easy",
            entry_id=9,
            entry_version=1,
        )


def test_rate_refuses_a_check_not_submitted_or_a_stale_version(ledger, clock, seq):
    rid = due_check(ledger, clock, entry=9)
    due = ledger.guided(*OWNER, rid, 1, "practice")
    options = dict(command_id=seq(), rating="good", entry_id=9, entry_version=0)
    with pytest.raises(StudyReviewConflict):  # still due: nothing to rate
        ledger.rate(*OWNER, rid, 1, due["version"], **options)
    submitted = act(ledger, rid, due["version"], "check", answer="x")
    with pytest.raises(StudyReviewConflict):
        ledger.rate(*OWNER, rid, 1, submitted["version"] - 1, **{**options, "command_id": seq()})


def test_refusing_scrubs_the_answer_and_finishes_guidance(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    frozen = ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="secret answer",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    refused = ledger.refuse_outcome(rid, 1, frozen["native_request_id"], "native_conflict")
    assert refused["state"] == "refused" and refused["refusal"] == "native_conflict"
    row = link(ledger, rid)
    assert row["pending_answer"] is None and row["recorded_at"] is None
    assert ledger.guided(*OWNER, rid, 1, "practice")["phase"] == "checked"
    with pytest.raises(ValueError):
        ledger.refuse_outcome(rid, 1, frozen["native_request_id"], "unknown")
    with pytest.raises(StudyReviewNotFound):
        ledger.refuse_outcome(rid, 1, "f" * 32, "access_lost")


def test_a_late_link_takes_the_events_rating_without_an_access_check(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    frozen = ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    with pytest.raises(ValueError):  # not late: the foreground must have checked access
        ledger.record_outcome(rid, 1, frozen["native_request_id"], "good", True, None)
    outcome = ledger.record_outcome(
        rid, 1, frozen["native_request_id"], "easy", True, clock.now + 5, late=True
    )
    assert outcome["state"] == "recorded" and outcome["rating"] == "easy"
    row = link(ledger, rid)
    assert (row["late"], row["access_checked_at"], row["rating"]) == (1, None, "easy")


def _pending_link(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    frozen = ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    return rid, frozen["native_request_id"]


def test_note_access_check_persists_the_time_on_a_pending_link_and_changes_nothing_else(
    ledger, clock, seq
):
    """T6: the writer persists `access_checked_at` before the Practice write (content-free)."""
    rid, key = _pending_link(ledger, clock, seq)
    before = link(ledger, rid)
    guidance = table(ledger, "SELECT * FROM study_review_guidance WHERE id=?", rid)
    assert before["access_checked_at"] is None
    assert ledger.note_access_check(rid, 1, key, clock.now + 1) is True
    assert ledger.note_access_check(rid, 1, key, clock.now + 2) is True  # a later recheck wins
    after = link(ledger, rid)
    assert after["access_checked_at"] == clock.now + 2
    assert {k: v for k, v in after.items() if k != "access_checked_at"} == {
        k: v for k, v in before.items() if k != "access_checked_at"
    }
    assert table(ledger, "SELECT * FROM study_review_guidance WHERE id=?", rid) == guidance
    with pytest.raises(StudyReviewNotFound):
        ledger.note_access_check(rid, 1, "f" * 32, clock.now)
    with pytest.raises(ValueError):
        ledger.note_access_check(rid, 1, key, "now")
    ledger.refuse_outcome(rid, 1, key, "access_lost")
    assert ledger.note_access_check(rid, 1, key, clock.now + 3) is False  # terminal: untouched
    assert link(ledger, rid)["access_checked_at"] == clock.now + 2


def test_a_recorded_link_keeps_the_persisted_access_check_and_never_overwrites_it_with_null(
    ledger, clock, seq
):
    rid, key = _pending_link(ledger, clock, seq)
    assert ledger.note_access_check(rid, 1, key, clock.now + 1)
    # A late record (a resolver found the event) passes no time; the persisted one stays.
    ledger.record_outcome(rid, 1, key, "easy", True, clock.now + 5, late=True)
    row = link(ledger, rid)
    assert (row["late"], row["access_checked_at"]) == (1, clock.now + 1)

    other, other_key = _pending_link(ledger, clock, seq)
    # Not late and nothing persisted or given: the write was never access-checked.
    with pytest.raises(ValueError):
        ledger.record_outcome(other, 1, other_key, "good", True, None)
    assert ledger.note_access_check(other, 1, other_key, clock.now + 4)
    ledger.record_outcome(other, 1, other_key, "good", True, None)  # persisted value suffices
    row = link(ledger, other)
    assert (row["state"], row["late"], row["access_checked_at"]) == ("recorded", 0, clock.now + 4)
    # An explicit time (the loop's older path) still replaces a persisted one.
    third, third_key = _pending_link(ledger, clock, seq)
    ledger.note_access_check(third, 1, third_key, clock.now + 1)
    ledger.record_outcome(third, 1, third_key, "good", True, None, access_checked_at=clock.now + 9)
    assert link(ledger, third)["access_checked_at"] == clock.now + 9


def test_outcome_link_reads_state_payload_and_check_time_for_one_exact_key(ledger, clock, seq):
    rid, key = _pending_link(ledger, clock, seq)
    row = ledger.outcome_link(rid, 1, key)
    assert (row["state"], row["access_checked_at"], row["late"]) == ("pending", None, False)
    assert row["payload"]["answer"] == "B" and row["payload"]["rating"] == "good"
    assert (row["owner_id"], row["workspace_id"]) == OWNER
    assert ledger.outcome_link(rid, 1, "f" * 32) is None  # another key
    assert ledger.outcome_link("0" * 32, 1, key) is None
    ledger.note_access_check(rid, 1, key, clock.now + 1)
    ledger.record_outcome(rid, 1, key, "good", True, None)
    done = ledger.outcome_link(rid, 1, key)
    assert (done["state"], done["access_checked_at"], done["payload"]["answer"]) == (
        "recorded",
        clock.now + 1,
        None,
    )


def test_pending_outcomes_lists_old_unresolved_links_with_their_frozen_payload(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    frozen = ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    assert ledger.pending_outcomes(10, 8) == []
    clock.now += 11
    (pending,) = ledger.pending_outcomes(10, 8)
    assert pending["native_request_id"] == frozen["native_request_id"]
    assert pending["payload"] == frozen["payload"] and pending["review_live"] is True
    assert (pending["owner_id"], pending["workspace_id"], pending["entry_id"]) == (*OWNER, 7)
    ledger.record_outcome(
        rid, 1, frozen["native_request_id"], "good", True, None, access_checked_at=clock.now
    )
    assert ledger.pending_outcomes(0, 8) == []
    with pytest.raises(ValueError):
        ledger.pending_outcomes(-1, 8)


def test_pending_outcomes_pages_after_a_cursor_in_a_total_order(ledger, clock, seq):
    """B4 N1: the reconciler pages the queue by `(created_at, id, revision)` without gaps."""
    links = []
    for entry in range(1, 6):
        rid = due_check(ledger, clock, entry=entry)
        version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
        ledger.submit_check(
            *OWNER,
            rid,
            1,
            version,
            command_id=seq(),
            answer="B",
            entry_id=entry,
            entry_version=0,
            correct=True,
        )
        links.append(rid)
    clock.now += 11
    everything = ledger.pending_outcomes(10, 100)
    assert [row["review_id"] for row in everything] == links  # the unpaged order is unchanged
    seen, cursor = [], None
    while True:
        page = ledger.pending_outcomes(10, 2, after=cursor)
        seen += [row["review_id"] for row in page]
        if len(page) < 2:
            break
        cursor = (page[-1]["created_at"], page[-1]["review_id"], page[-1]["revision"])
    assert seen == links
    last = everything[-1]
    tail = (last["created_at"], last["review_id"], last["revision"])
    assert ledger.pending_outcomes(10, 2, after=tail) == []
    for bad in ((1.0, "x"), ("1", "x", 1), (1.0, 5, 1), (1.0, "x", True), "cursor"):
        with pytest.raises(ValueError):
            ledger.pending_outcomes(10, 2, after=bad)


def test_pending_outcomes_without_a_cursor_includes_links_created_before_time_zero(
    ledger, clock, seq
):
    """BC m3: a link stamped below the old -1.0 sentinel must stay in the uncursored queue."""
    rid = due_check(ledger, clock, entry=1)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=1,
        entry_version=0,
        correct=True,
    )
    with closing(sqlite3.connect(ledger.path)) as raw, raw:
        raw.execute("UPDATE study_review_check_outcomes SET created_at=-5000.0 WHERE id=?", (rid,))
    clock.now += 11
    assert [row["review_id"] for row in ledger.pending_outcomes(10, 100)] == [rid]


def test_outcome_reads_are_scoped_to_the_member(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    assert ledger.outcome(*OWNER, rid, 1)["state"] == "pending"
    assert ledger.outcome(*OTHER_OWNER, rid, 1) is None
    (verifiable,) = ledger.outcome_links()
    assert verifiable["id"] == rid and "pending_answer" not in verifiable


# -- AC-15 / AC-71: expiry deletes content and settles no link --
#
# The settlement of a pending link of an expired review is the product loop's: the reconciler
# goes through `PracticeCheckPort`'s keyed resolver (`test_study_review_native_check.py`, AC-15
# and AC-71). The ledger tests here call `record_outcome` / `refuse_outcome` as that resolver
# would, so they cover only what the ledger itself does.


def test_expiry_deletes_review_content_settles_no_link_and_retention_deletes_settled_ones(
    ledger, clock, seq
):
    recorded_review = due_check(ledger, clock, entry=1)
    pending_review = due_check(ledger, clock, entry=2)
    for rid, entry in ((recorded_review, 1), (pending_review, 2)):
        version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
        frozen = ledger.submit_check(
            *OWNER,
            rid,
            1,
            version,
            command_id=seq(),
            answer="secret",
            entry_id=entry,
            entry_version=0,
            correct=True,
        )
        if rid == recorded_review:
            ledger.record_outcome(
                rid, 1, frozen["native_request_id"], "good", True, None, access_checked_at=clock.now
            )
    scheduled_only = publish(ledger, entry=3)
    schedule(ledger, scheduled_only, remind=False)  # notice-free: a shadow row
    schedule_with_notice = publish(ledger, entry=4)
    schedule(ledger, schedule_with_notice)
    assert table(ledger, "SELECT count(*) AS n FROM study_review_shadow_notices")[0]["n"] >= 1
    clock.now += 6 * 86400
    assert ledger.retire_expired() >= 1
    assert table(ledger, "SELECT * FROM study_review_guidance") == []
    assert table(ledger, "SELECT * FROM study_review_notices") == []
    assert table(ledger, "SELECT * FROM study_review_shadow_notices") == []
    kept = link(ledger, recorded_review)
    assert kept["state"] == "recorded" and kept["entry_id"] == 1 and kept["pending_answer"] is None
    waiting = link(ledger, pending_review)
    assert (waiting["state"], waiting["refusal"]) == ("pending", None)  # expiry settled nothing
    (queued,) = ledger.pending_outcomes(0, 8)
    assert queued["review_live"] is False  # the reconciler's keyed resolver settles it
    # The resolver found no event under the key and refuses it, as the port does.
    ledger.refuse_outcome(
        pending_review, 1, waiting["native_request_id"], "native_source_unavailable"
    )
    gone = link(ledger, pending_review)
    assert (gone["state"], gone["refusal"], gone["pending_answer"]) == (
        "refused",
        "native_source_unavailable",
        None,
    )
    assert ledger.guided_status(*OWNER, recorded_review, 1) is None
    clock.now = kept["retain_until"] + 1
    while ledger.retire_expired():
        pass
    assert table(ledger, "SELECT * FROM study_review_check_outcomes") == []


def test_an_expired_pending_link_can_be_recorded_late_by_the_resolver(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    frozen = ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    clock.now += 6 * 86400
    ledger.retire_expired()
    assert link(ledger, rid)["state"] == "pending"
    # The resolver found the event under the key: tx2 records it late from the event.
    ledger.record_outcome(
        rid, 1, frozen["native_request_id"], "good", True, clock.now + 86400, late=True
    )
    row = link(ledger, rid)
    assert (row["state"], row["late"], row["correct"], row["pending_answer"]) == (
        "recorded",
        1,
        1,
        None,
    )


# -- notice reads and sweeps --


def test_list_notices_shows_released_unacknowledged_notices_oldest_first_without_content(
    ledger, clock
):
    early, late = publish(ledger, entry=1), publish(ledger, entry=2)
    schedule(ledger, early)
    clock.now += 600
    schedule(ledger, late)
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    ledger.release_due_notices()
    (shown,) = ledger.list_notices(*OWNER)
    assert shown["review_id"] == early and shown["revision"] == 1
    assert shown["window"] == WINDOW and shown["scheduled_at"] == MONDAY_1920
    assert set(shown) == {
        "notice_id",
        "review_id",
        "revision",
        "due_at",
        "available_at",
        "scheduled_at",
        "window",
    }
    clock.now += 6 * 86400
    ledger.retire_expired()
    assert ledger.list_notices(*OWNER) == []
    with pytest.raises(ValueError):
        ledger.list_notices(*OWNER, limit=21)


def test_suppression_by_reason_and_for_ineligible_members(ledger, clock):
    mine, theirs = publish(ledger, OWNER, entry=1), publish(ledger, OTHER_OWNER, entry=2)
    schedule(ledger, mine, scope=OWNER)
    schedule(ledger, theirs, scope=OTHER_OWNER)
    assert ledger.suppress_ineligible_notices({OWNER}) == 1
    assert (
        notice(ledger, theirs)["reason"] == "access_lost"
        and notice(ledger, mine)["state"] == "deferred"
    )
    assert ledger.suppress_notices(*OWNER, "superseded_by_native", review_id=mine, revision=1) == 1
    assert notice(ledger, mine)["reason"] == "superseded_by_native"
    assert ledger.suppress_notices(*OWNER, "superseded_by_native", review_id=mine, revision=1) == 0
    with pytest.raises(ValueError):
        ledger.suppress_notices(*OWNER, "cap")
    # The check itself stays available (the notice, not the check, is suppressed).
    assert ledger.guided(*OWNER, mine, 1, "practice")["phase"] == "scheduled"


def test_open_native_targets_lists_unsubmitted_practice_checks_with_their_entry(ledger, clock, seq):
    reminded, plain, private = (publish(ledger, entry=n) for n in (1, 2, 3))
    schedule(ledger, reminded)
    schedule(ledger, plain, remind=False, window=None)
    started = act(ledger, private, 0, "reveal", binding="private")
    act(ledger, private, started["version"], "advance", binding="private")
    targets = ledger.open_native_targets(16)
    assert {(t["review_id"], t["entry_id"], t["notice_state"]) for t in targets} == {
        (reminded, 1, "deferred"),
        (plain, 2, None),
    }
    assert all(t["scheduled_at"] == MONDAY_1920 for t in targets)
    first = ledger.open_native_targets(1)
    rest = ledger.open_native_targets(16, after=(first[0]["review_id"], first[0]["revision"]))
    assert len(first) + len(rest) == 2
    clock.now += DELAY
    version = ledger.guided(*OWNER, plain, 1, "practice")["version"]
    ledger.submit_check(
        *OWNER,
        plain,
        1,
        version,
        command_id=seq(),
        answer="a",
        entry_id=2,
        entry_version=0,
        correct=True,
    )
    assert [t["review_id"] for t in ledger.open_native_targets(16)] == [reminded]


# -- AC-34 and AC-58: erasure --


def test_an_account_absent_on_two_observations_a_day_apart_is_confirmed_then_erased(
    ledger, clock, seq
):
    erased = due_check(ledger, clock, entry=1)
    kept = due_check(ledger, clock, entry=2, scope=OTHER_OWNER)
    shadowed = publish(ledger, OWNER, entry=3)
    schedule(ledger, shadowed, remind=False)
    version = ledger.guided(*OWNER, erased, 1, "practice")["version"]
    ledger.submit_check(
        *OWNER,
        erased,
        1,
        version,
        command_id=seq(),
        answer="mine",
        entry_id=1,
        entry_version=0,
        correct=True,
    )
    assert ledger.known_owners() == ["adult", "neighbor"]
    assert ledger.known_owners(limit=1) == ["adult"]
    assert ledger.known_owners(limit=1, after="adult") == ["neighbor"]
    assert ledger.observe_absence({"adult"}, {"neighbor"}) == []  # one observation is not enough
    clock.now += 86400 - 1
    assert ledger.observe_absence({"adult"}, {"neighbor"}) == []
    clock.now += 1
    assert ledger.observe_absence({"adult"}, {"neighbor"}) == ["adult"]
    counts = ledger.erase_account("adult")
    assert counts["outcomes"] == 1 and counts["reviews"] == 2 and counts["rows"] > 5
    for name in (
        "study_review_check_outcomes",
        "study_review_notices",
        "study_review_shadow_notices",
        "study_review_receipts",
        "study_review_items",
    ):
        assert table(ledger, f"SELECT * FROM {name} WHERE owner_id=?", "adult") == [], name
    assert table(ledger, "SELECT * FROM study_review_erasure_candidates") == []
    assert (
        table(ledger, "SELECT count(*) AS n FROM study_review_guidance WHERE id=?", erased)[0]["n"]
        == 0
    )
    assert ledger.get(*OTHER_OWNER, kept, 1) is not None
    assert ledger.known_owners() == ["neighbor"]
    assert sqlite3.connect(ledger.path).execute("PRAGMA foreign_key_check").fetchall() == []


def test_a_returning_account_clears_its_erasure_candidacy(ledger, clock):
    due_check(ledger, clock)
    assert ledger.observe_absence({"adult"}, set()) == []
    assert len(table(ledger, "SELECT * FROM study_review_erasure_candidates")) == 1
    assert ledger.observe_absence(set(), {"adult"}) == []
    assert table(ledger, "SELECT * FROM study_review_erasure_candidates") == []
    clock.now += 2 * 86400
    assert ledger.observe_absence({"adult"}, set()) == []  # the first absence starts again


# -- operator counts --


def test_operator_counts_report_identifiers_and_counts_only(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    frozen = ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        confidence=4,
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    ledger.record_outcome(
        rid, 1, frozen["native_request_id"], "good", True, None, access_checked_at=clock.now
    )
    counts = ledger.operator_counts(MONDAY_1920 - 1, clock.now + 1)
    assert counts["guidance"]["by_binding"] == {"practice": 1}
    assert counts["guidance"]["checks_scheduled"] == 1
    assert counts["guidance"]["scheduled_with_reminder"] == 1
    assert counts["outcomes"]["by_state"] == {"recorded": 1}
    assert counts["outcomes"]["by_rating"] == {"good": 1}
    assert counts["outcomes"]["correct"] == 1 and counts["outcomes"]["preceded_by_native"] == 0
    assert counts["outcomes"]["confidence_by_correct"] == {"4:1": 1}
    assert counts["executor"]["attempts_by_close_basis"] == {"finished": 1}
    assert counts["notices"]["by_state"] == {"suppressed/stale": 1}
    assert "B" not in json.dumps(counts) and "Title" not in json.dumps(counts)
    with pytest.raises(ValueError):
        ledger.operator_counts(5, 1)


def test_operator_counts_define_the_notice_open_numerator(ledger, clock, seq):
    """FINAL F7: released notices are the denominator; acknowledged ones (opened, not now, or
    settled by the submitted check) the numerator, so a check opened outside Due checks counts."""
    scopes = [OWNER, OTHER_SPACE, OTHER_OWNER]
    rids = [publish(ledger, scope, entry=n) for n, scope in enumerate(scopes, start=1)]
    for rid, scope in zip(rids, scopes, strict=True):
        schedule(ledger, rid, scope=scope)
    opened_id = released_notice(ledger, clock, rids[0])
    ledger.acknowledge_notice(*OWNER, opened_id, seq(), "opened")
    skipped_id = notice(ledger, rids[1])["notice_id"]
    ledger.acknowledge_notice(*OTHER_SPACE, skipped_id, seq(), "not_now")
    version = ledger.guided(*OTHER_OWNER, rids[2], 1, "practice")["version"]
    ledger.submit_check(
        *OTHER_OWNER,
        rids[2],
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=3,
        entry_version=0,
        correct=True,
    )  # acknowledged by the check itself, with no reason
    counts = ledger.operator_counts(0, clock.now + 1)["notices"]
    assert (counts["released"], counts["acknowledged"]) == (3, 3)
    assert counts["by_state"] == {"acknowledged/": 3}


def test_an_event_without_a_grade_cannot_make_an_objective_link_recorded(ledger, clock, seq):
    rid = due_check(ledger, clock)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    clock.now += 6 * 86400
    ledger.retire_expired()
    key = link(ledger, rid)["native_request_id"]
    with pytest.raises(ValueError):
        ledger.record_outcome(rid, 1, key, "good", None, None, late=True)
    assert link(ledger, rid)["state"] == "pending"  # left for the reconciler, never inflated


# -- B3 review round 1 --


def submitted_link(ledger, clock, seq, *, entry=7, correct=True):
    rid = due_check(ledger, clock, entry=entry)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    frozen = ledger.submit_check(
        *OWNER,
        rid,
        1,
        version,
        command_id=seq(),
        answer="B",
        entry_id=entry,
        entry_version=0,
        correct=correct,
    )
    return rid, frozen


def test_expiry_never_settles_a_pending_link(ledger, clock, seq):
    rid, _ = submitted_link(ledger, clock, seq)
    clock.now += 6 * 86400
    assert ledger.retire_expired() >= 1  # content still expires
    assert table(ledger, "SELECT * FROM study_review_guidance") == []
    row = link(ledger, rid)
    assert (row["state"], row["refusal"]) == ("pending", None)  # Practice was never asked
    (still,) = ledger.pending_outcomes(0, 8)
    assert still["review_live"] is False  # the reconciler reads Practice, then settles it


def test_retire_expired_takes_no_native_event_callback():
    """AC-71 (a): the test-only settlement callback is gone; expiry has no way to settle a link."""
    import inspect

    assert list(inspect.signature(StudyReviewLedger.retire_expired).parameters) == ["self"]
    assert not hasattr(StudyReviewLedger, "_expired_pending_links")


def test_a_second_device_with_a_new_command_id_at_a_stale_version_conflicts(ledger, clock, seq):
    rid = due_check(ledger, clock, entry=9)
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    first, second = seq(), seq()
    act(ledger, rid, version, "check", answer="Same words", command_id=first)
    with pytest.raises(StudyReviewConflict):
        act(ledger, rid, version, "check", answer="Same words", command_id=second)
    assert ledger.command(*OWNER, second) is None
    assert ledger.command(*OWNER, first)["action"] == "guided:check"
    # Without a command id the legacy one-version replay still applies.
    again = act(ledger, rid, version, "check", answer="Same words")
    assert again["phase"] == "submitted"


def test_a_private_later_revision_does_not_supersede_a_practice_revisions_notice(ledger, clock):
    rid = publish(ledger, result=ONE_QUESTION)
    schedule(ledger, rid)
    ledger.action(*OWNER, rid, 1, "request_changes")
    run = ledger.claim({OWNER})
    ledger.checkpoint(run["id"], 2, run["lease_id"], phase="verifying", draft={"recap": "d"})
    assert ledger.finish(run["id"], 2, run["lease_id"], state="ready", result=ONE_QUESTION)
    schedule(ledger, rid, revision=2, binding="private")
    assert notice(ledger, rid, 1)["state"] == "deferred"
    assert notice(ledger, rid, 2)["state"] == "deferred"
    assert ledger.guided(*OWNER, rid, 1, "practice")["notice"]["state"] == "deferred"


def test_stop_on_a_terminal_notice_conflicts_and_leaves_guidance_alone(ledger, clock, seq):
    rid = due_check(ledger, clock, entry=9)
    notice_id = notice(ledger, rid)["notice_id"]
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    ledger.release_due_notices()
    version = ledger.guided(*OWNER, rid, 1, "practice")["version"]
    submitted = act(ledger, rid, version, "check", answer="My own words")
    assert notice(ledger, rid)["state"] == "acknowledged"
    with pytest.raises(StudyReviewConflict):
        ledger.stop_notice(*OWNER, notice_id, seq())
    after = ledger.guided(*OWNER, rid, 1, "practice")
    assert after["version"] == submitted["version"] and after["remind"] is True
    assert notice(ledger, rid)["state"] == "acknowledged"


def test_stop_on_a_notice_suppressed_for_another_reason_conflicts(ledger, clock, seq):
    rid = publish(ledger)
    view = schedule(ledger, rid)
    notice_id = notice(ledger, rid)["notice_id"]
    ledger.suppress_notices(*OWNER, "access_lost", review_id=rid, revision=1)
    with pytest.raises(StudyReviewConflict):
        ledger.stop_notice(*OWNER, notice_id, seq())
    assert ledger.guided(*OWNER, rid, 1, "practice")["version"] == view["version"]


def test_overdue_notices_outside_their_windows_do_not_crowd_out_in_window_ones(ledger, clock):
    night = {"tz": "Pacific/Auckland", "start": 480, "end": 1260}  # 22:00 local at 09:00 UTC
    for entry in range(1, 6):
        schedule(ledger, publish(ledger, entry=entry), window=night)
    clock.now += 60
    inside = publish(ledger, OTHER_SPACE, entry=9)
    schedule(ledger, inside, scope=OTHER_SPACE)
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    events = ledger.release_due_notices(batch=1)  # four candidates per page, five blocked first
    assert [event["to"] for event in events] == ["available"]
    assert notice(ledger, inside)["state"] == "available"


def test_suppressing_ineligible_members_also_closes_their_waiting_shadow_rows(ledger, clock):
    mine, theirs = publish(ledger, OWNER, entry=1), publish(ledger, OTHER_OWNER, entry=2)
    schedule(ledger, mine, remind=False, scope=OWNER)
    schedule(ledger, theirs, remind=False, scope=OTHER_OWNER)
    ledger.suppress_ineligible_notices({OWNER})
    states = {
        row["owner_id"]: row["state"]
        for row in table(ledger, "SELECT owner_id, state FROM study_review_shadow_notices")
    }
    assert states == {"adult": "waiting", "neighbor": "closed"}
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    ledger.release_due_notices()
    states = {
        row["owner_id"]: row["state"]
        for row in table(ledger, "SELECT owner_id, state FROM study_review_shadow_notices")
    }
    assert states == {"adult": "would_release", "neighbor": "closed"}


def test_a_recorded_rating_must_agree_with_the_objective_grade(ledger, clock, seq):
    rid, frozen = submitted_link(ledger, clock, seq, correct=True)
    key = frozen["native_request_id"]
    with pytest.raises(StudyReviewConflict):
        ledger.record_outcome(rid, 1, key, "good", False, None, access_checked_at=clock.now)
    assert link(ledger, rid)["state"] == "pending"
    outcome = ledger.record_outcome(rid, 1, key, "good", True, None, access_checked_at=clock.now)
    assert outcome["state"] == "recorded" and outcome["correct"] is True


def test_one_failing_notice_is_logged_and_skipped_while_the_others_release(
    ledger, clock, monkeypatch, caplog
):
    bad, good = publish(ledger, OWNER, entry=1), publish(ledger, OTHER_SPACE, entry=2)
    schedule(ledger, bad, scope=OWNER)
    schedule(ledger, good, scope=OTHER_SPACE)
    bad_id = notice(ledger, bad)["notice_id"]
    original = ledger._release_one

    def flaky(notice_id_):
        if notice_id_ == bad_id:
            raise sqlite3.OperationalError("database is locked")
        return original(notice_id_)

    monkeypatch.setattr(ledger, "_release_one", flaky)
    clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
    with caplog.at_level(logging.ERROR):
        events = ledger.release_due_notices()
    assert [event["to"] for event in events] == ["available"]
    assert (
        notice(ledger, good)["state"] == "available" and notice(ledger, bad)["state"] == "deferred"
    )
    assert any("notice release failed" in record.getMessage() for record in caplog.records)
    monkeypatch.undo()
    clock.now += 60
    assert [event["to"] for event in ledger.release_due_notices()] == ["available"]


def test_notice_and_schedule_logs_carry_identifiers_and_states_only(ledger, clock, caplog):
    with caplog.at_level(logging.INFO):
        rid = publish(ledger)
        schedule(ledger, rid)
        clock.now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc).timestamp()
        ledger.release_due_notices()
        ledger.suppress_notices(*OWNER, "access_lost")
    records = [r for r in caplog.records if getattr(r, "event", "").startswith("study_review.")]
    by_event = {}
    for record in records:
        by_event.setdefault(record.event, []).append(record)
    base = set(vars(logging.LogRecord("n", 20, "p", 1, "m", None, None)))
    allowed = {
        "study_review.check_scheduled": {
            "event",
            "review_id",
            "revision",
            "binding",
            "remind",
            "due_notices",
        },
        "study_review.notice_transition": {
            "event",
            "notice_id",
            "from",
            "to",
            "reason",
            "lag_s",
        },
    }
    assert set(allowed) <= set(by_event)
    for name, fields in allowed.items():
        for record in by_event[name]:
            # `log_context` is added by a ContextFilter that another test module may have installed
            ignored = {"message", "asctime", "log_context"}
            extra = {k for k in vars(record) if k not in base and k not in ignored}
            assert extra <= fields, (name, extra - fields)
    text = json.dumps([vars(r).get("event") for r in records]) + " ".join(
        str({k: v for k, v in vars(r).items() if k in allowed[r.event]})
        for r in records
        if r.event in allowed
    )
    for content in ("Title", "Explain it", "Reference", "Question", "Source"):
        assert content not in text


def test_a_receipt_outlives_its_retired_review_and_stays_in_scope(ledger, clock, seq):
    rid = publish(ledger, OWNER, entry=7, result=ONE_QUESTION, retention=86400)
    command = seq()
    ledger.guided_action(
        *OWNER, rid, 1, 0, "reveal", pilot_ends_at=FAR, binding="practice", command_id=command
    )
    seen = ledger.receipt(*OWNER, command)
    assert (seen["id"], seen["revision"], seen["action"]) == (rid, 1, "guided:reveal")
    assert ledger.command(*OWNER, command)["id"] == rid
    assert (
        ledger.receipt(*OTHER_OWNER, command) is None and ledger.receipt(*OWNER, "unknown") is None
    )
    clock.now += 2 * 86400
    assert ledger.retire_expired() > 0
    assert ledger.command(*OWNER, command) is None  # a retired review hides its receipt ...
    retired = ledger.receipt(*OWNER, command)  # ... but the lookup can still say it committed
    assert retired["id"] == rid


@pytest.mark.parametrize("entry", ["due_checks", "continue", "direct"])
def test_first_check_open_after_availability_counts_by_entry(ledger, clock, seq, entry):
    rid = publish(ledger)
    schedule(ledger, rid)
    created_at = clock.now
    notice_id = released_notice(ledger, clock, rid)
    available_at = clock.now
    ledger.acknowledge_notice(*OWNER, notice_id, seq(), "not_now")
    dismissed = notice(ledger, rid)
    assert ledger.notice_open_counts(created_at, available_at)["available"] == 0

    command = seq()
    with pytest.raises(StudyReviewNotFound):
        ledger.record_check_open(*OTHER_SPACE, rid, 1, command, entry)
    assert ledger.receipt(*OTHER_SPACE, command) is None
    assert ledger.record_check_open(*OWNER, rid, 1, command, entry) is True
    assert ledger.record_check_open(*OWNER, rid, 1, seq(), "direct") is False
    assert ledger.record_check_open(*OWNER, rid, 1, command, entry) is True
    with pytest.raises(StudyReviewConflict):
        ledger.record_check_open(
            *OWNER, rid, 1, command, "continue" if entry == "direct" else "direct"
        )
    assert notice(ledger, rid) == dismissed
    assert ledger.notice_open_counts(available_at, available_at + 1) == {
        "available": 1,
        "opened": 1,
        "missing_receipt": 0,
        "retired_in_window": 0,
        "by_entry": dict.fromkeys(["due_checks", "continue", "direct"], 0) | {entry: 1},
    }


def test_pre_release_open_replays_uncounted_and_supplies_submission_evidence(ledger, clock, seq):
    rid = publish(ledger)
    without_receipt = publish(ledger, scope=OTHER_SPACE, entry=8)
    view = schedule(ledger, rid)
    other_view = schedule(ledger, without_receipt, scope=OTHER_SPACE)
    clock.now += DELAY
    command = seq()
    assert ledger.record_check_open(*OWNER, rid, 1, command, "continue") is False
    released_notice(ledger, clock, rid)
    available_at = clock.now
    assert ledger.record_check_open(*OWNER, rid, 1, command, "continue") is False
    assert ledger.receipt(*OWNER, command)["action"] == "check_open_uncounted:continue"
    for scope, current, version, entry in (
        (OWNER, rid, view["version"], 7),
        (OTHER_SPACE, without_receipt, other_view["version"], 8),
    ):
        ledger.submit_check(
            *scope,
            current,
            1,
            version,
            command_id=seq(),
            answer="B",
            entry_id=entry,
            entry_version=0,
            correct=True,
        )
    counts = ledger.notice_open_counts(available_at, available_at + 1)
    assert (counts["available"], counts["opened"], counts["missing_receipt"]) == (2, 0, 1)


def test_notice_counts_expired_revisions_even_if_retired_after_window_end(ledger, clock):
    rid = publish(ledger, retention=86400)
    start = clock.now
    schedule(ledger, rid)
    released_notice(ledger, clock, rid)
    clock.now = start + 86401
    assert ledger.retire_expired() > 0
    counts = ledger.notice_open_counts(start, start + 86400)
    assert (counts["available"], counts["retired_in_window"]) == (0, 1)


@pytest.mark.parametrize("missing", [0, 2])
def test_notice_open_totals_cover_both_release_days(ledger, clock, seq, missing):
    start = clock.now
    first_release = start + DELAY + 6000
    for day in range(2):
        clock.now = start + day * 86400
        plans = []
        for number in range(11):
            scope = (f"adult-{day}-{number}", "biology")
            rid = publish(ledger, scope)
            plans.append((scope, rid, schedule(ledger, rid, scope=scope)["version"]))
        clock.now = first_release + day * 86400
        assert len(ledger.release_due_notices()) == 11
        entries = ("due_checks", "continue") if day == 0 else ("direct",)
        for (scope, rid, _), entry in zip(plans, entries):
            assert ledger.record_check_open(*scope, rid, 1, seq(), entry) is True
        if day == 1:
            for scope, rid, version in plans[1 : 1 + missing]:
                ledger.submit_check(
                    *scope,
                    rid,
                    1,
                    version,
                    command_id=seq(),
                    answer="B",
                    entry_id=7,
                    entry_version=0,
                    correct=True,
                )

    assert ledger.notice_open_counts(first_release, clock.now + 1) == {
        "available": 22,
        "opened": 3,
        "missing_receipt": missing,
        "retired_in_window": 0,
        "by_entry": {"due_checks": 1, "continue": 1, "direct": 1},
    }


def test_opted_in_shadow_opportunity_is_persistent_and_never_backfilled(ledger, clock, seq):
    rids = [publish(ledger, entry=entry) for entry in (7, 8)]
    for rid in rids:
        schedule(ledger, rid)
    clock.now += DELAY
    assert ledger.release_due_notices(notices=False) == []
    assert table(ledger, "SELECT state FROM study_review_shadow_notices") == []
    clock.now += 3600
    assert ledger.release_due_notices(notices=False) == []
    shadow_query = "SELECT state, would_release_at FROM study_review_shadow_notices ORDER BY id"
    shadows = table(ledger, shadow_query)
    assert sorted(row["state"] for row in shadows) == ["would_cap", "would_release"]
    assert all(row["would_release_at"] == clock.now for row in shadows)

    restarted = StudyReviewLedger(ledger.path, clock=lambda: clock.now)
    assert restarted.release_due_notices() == []
    for rid in rids:
        assert notice(ledger, rid)["state"] == "deferred"
        assert notice(ledger, rid)["available_day"] is None
        assert restarted.guided(*OWNER, rid, 1, "practice")["phase"] == "due"
    assert restarted.notice_open_counts(clock.now, clock.now + 1)["available"] == 0
    # Checked shadow evidence remains available after submission.
    view = restarted.guided(*OWNER, rids[0], 1, "practice")
    restarted.submit_check(
        *OWNER,
        rids[0],
        1,
        view["version"],
        command_id=seq(),
        answer="B",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    assert table(ledger, shadow_query) == shadows


def test_revision_scheduled_in_reverse_order_keeps_only_the_newest_notice(ledger, clock, seq):
    rid = publish(ledger)
    ledger.action(*OWNER, rid, 1, "request_changes")
    run = ledger.claim({OWNER})
    ledger.checkpoint(rid, 2, run["lease_id"], phase="verifying", draft={"recap": "d"})
    assert ledger.finish(rid, 2, run["lease_id"], state="ready", result=ONE_QUESTION)
    attempts = []
    for revision in (2, 1):
        start = act(ledger, rid, 0, "reveal", revision=revision)
        command = {"revision": revision, "remind": True, "window": WINDOW, "command_id": seq()}
        view = act(ledger, rid, start["version"], "advance", **command)
        attempts.append((start["version"], command, view))
    older = notice(ledger, rid, 1)
    assert (older["state"], older["reason"], older["available_day"]) == (
        "suppressed",
        "superseded_by_revision",
        None,
    )
    assert table(ledger, "SELECT revision, state FROM study_review_shadow_notices") == [
        {"revision": 1, "state": "closed"}
    ]
    with pytest.raises(StudyReviewConflict):
        act(ledger, rid, attempts[1][2]["version"], "remind", remind=True, window=WINDOW)
    for version, command, view in attempts:
        assert act(ledger, rid, version, "advance", **command) == view
    clock.now += DELAY + 3600
    assert len(ledger.release_due_notices()) == 1
    assert [item["revision"] for item in ledger.list_notices(*OWNER)] == [2]
    ledger.submit_check(
        *OWNER,
        rid,
        1,
        attempts[1][2]["version"],
        command_id=seq(),
        answer="B",
        entry_id=7,
        entry_version=0,
        correct=True,
    )
    assert link(ledger, rid, 1)["state"] == "pending"


def test_eligible_check_links_rank_recorded_objective_checks_in_the_window(ledger, clock, seq):
    first = publish(ledger)
    first_view = schedule(ledger, first, remind=False)
    clock.now += 60
    repeat = publish(ledger)
    repeat_view = schedule(ledger, repeat, remind=False)
    other_scope = publish(ledger, scope=OTHER_SPACE)
    other_view = schedule(ledger, other_scope, scope=OTHER_SPACE, remind=False)
    clock.now += DELAY
    start = clock.now
    for scope, rid, view in (
        (OWNER, first, first_view),
        (OWNER, repeat, repeat_view),
        (OTHER_SPACE, other_scope, other_view),
    ):
        ledger.submit_check(
            *scope,
            rid,
            1,
            view["version"],
            command_id=seq(),
            answer="B",
            entry_id=7,
            entry_version=0,
            correct=True,
            preceded_by_native=True,
        )
        ledger.record_outcome(
            rid,
            1,
            link(ledger, rid)["native_request_id"],
            "good",
            True,
            clock.now + 86400,
            access_checked_at=clock.now,
        )
        clock.now += 1

    earlier, separate_workspace = ledger.eligible_check_links(start, clock.now)
    assert earlier["id"] == first and separate_workspace["id"] == other_scope
    assert earlier["later_checks"] == 1
    assert separate_workspace["later_checks"] == 0
    assert earlier["intervening_review"] is True
    assert separate_workspace["intervening_review"] is False
    assert earlier["preceded_by_native"] is True
    assert earlier["origin"]["kind"] == "guided_check"
    assert earlier["native_due_at"] == start + 86400
    (later_window,) = ledger.eligible_check_links(start + 1, start + 2)
    assert later_window["id"] == repeat
    assert later_window["later_checks"] == 0
    assert later_window["intervening_check"] is True
