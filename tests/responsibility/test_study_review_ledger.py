"""Durable study-review owner decisions, leases, and receipts."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import sqlite3
from threading import Barrier
from types import SimpleNamespace

import pytest

from deeptutor.services.responsibility import study_review_ledger
from deeptutor.services.responsibility.study_review_ledger import (
    StudyReviewConflict,
    StudyReviewLedger,
    StudyReviewNotFound,
)

OWNER = "owner-adult"
WORKSPACE = ""
SCOPE = (OWNER, WORKSPACE)
ELIGIBLE = {SCOPE}
SOURCE = {
    "session_id": "conversation-a",
    "source_title": "Private source title",
    "message_ids": ["12", "17"],
    "branch_id": "17",
    "digest": "a" * 64,
}
CRITERIA = ["Use only the selected descriptions"]
MODEL = {"profile_id": "assigned-provider", "model_id": "assigned-model"}


class Clock:
    now = 1000

    def __call__(self):
        return self.now


@pytest.fixture
def store(tmp_path):
    clock = Clock()
    path = tmp_path / "review.sqlite3"
    return StudyReviewLedger(path, clock=clock), path, clock


def admit(ledger, command_id="command-a", *, scope=SCOPE, source=SOURCE, title="Private recap"):
    return ledger.admit(*scope, command_id, source, title, CRITERIA, MODEL, retention_seconds=1200)


def publish(ledger, status="ready"):
    run = ledger.claim(ELIGIBLE)
    assert run is not None
    assert ledger.checkpoint(
        run["id"], run["revision"], run["lease_id"], phase="verifying", draft={"recap": "Draft"}
    )
    assert ledger.finish(
        run["id"], run["revision"], run["lease_id"], state=status, result={"recap": "Checked"}
    )
    return run


def test_admission_and_action_commands_replay_their_exact_revision(store):
    ledger, path, clock = store
    original = admit(ledger)
    assert original["status"] == "queued"
    assert original["revision"] == 1
    assert original["expires_at"] == clock.now + 1200
    assert admit(ledger, source=dict(reversed(tuple(SOURCE.items())))) == original
    with pytest.raises(StudyReviewConflict):
        admit(ledger, title="Edited without a new command")
    publish(ledger)

    changed = ledger.action(
        *SCOPE, original["id"], 1, "request_changes", note="Explain one step", command_id="change"
    )
    assert changed["revision"] == 2
    assert changed["source"] == original["source"]
    assert changed["note"] == "Explain one step"
    assert changed["expires_at"] == original["expires_at"]
    assert changed["draft"] is None and changed["result"] is None
    assert admit(ledger)["revision"] == 1
    assert (
        ledger.action(
            *SCOPE,
            original["id"],
            1,
            "request_changes",
            note="Explain one step",
            command_id="change",
        )
        == changed
    )
    with pytest.raises(StudyReviewConflict):
        ledger.action(*SCOPE, original["id"], 1, "complete")
    with pytest.raises(StudyReviewConflict):
        ledger.action(
            *SCOPE,
            original["id"],
            1,
            "request_changes",
            note="Conflicting reuse",
            command_id="change",
        )

    assert [row["id"] for row in ledger.list(*SCOPE)] == [original["id"]]
    assert ledger.list(*SCOPE, ready_only=True) == []
    assert ledger.get(*SCOPE, original["id"], 1)["result"] == {"recap": "Checked"}
    receipt = ledger.command(*SCOPE, "command-a")
    assert receipt == {
        "command_id": "command-a",
        "id": original["id"],
        "revision": 1,
        "action": "admit",
        "created_at": clock.now,
    }
    assert {row["command_id"] for row in ledger.list_commands(*SCOPE)} == {"command-a", "change"}
    with closing(sqlite3.connect(path)) as raw:
        receipt_rows = str(raw.execute("SELECT * FROM study_review_receipts").fetchall())
    for protected in ("Private source title", "Private recap", CRITERIA[0], "Explain one step"):
        assert protected not in receipt_rows


def test_workspace_and_owner_scope_apply_to_every_read_and_write(store):
    ledger, _, _ = store
    original = admit(ledger)
    for scope in ((OWNER, "another-workspace"), ("another-owner", WORKSPACE)):
        assert ledger.get(*scope, original["id"], 1) is None
        assert ledger.command(*scope, "command-a") is None
        assert ledger.list_commands(*scope) == []
        assert ledger.list(*scope, session_id=SOURCE["session_id"]) == []
        assert ledger.claim({scope}) is None
        with pytest.raises(StudyReviewNotFound):
            ledger.action(*scope, original["id"], 1, "cancel")
    another = admit(ledger, scope=("another-owner", WORKSPACE))
    assert another["id"] != original["id"]


def test_selected_conversation_and_ready_list_are_reference_projections(store):
    ledger, _, _ = store
    original = admit(ledger)
    ledger.admit(
        *SCOPE,
        "elsewhere",
        {**SOURCE, "session_id": "conversation-b"},
        "Elsewhere",
        CRITERIA,
        MODEL,
        retention_seconds=1200,
    )
    publish(ledger, "partial")
    [card] = ledger.list(*SCOPE, session_id=SOURCE["session_id"])
    [ready] = ledger.list(*SCOPE, ready_only=True)
    assert card["id"] == ready["id"] == original["id"]
    assert card["revision"] == ready["revision"] == 1
    assert ready["status"] == "partial"
    assert card["draft"] is None and ready["result"] is None
    with pytest.raises(StudyReviewConflict):
        ledger.action(*SCOPE, original["id"], 1, "complete")
    closed = ledger.action(*SCOPE, original["id"], 1, "accept_partial")
    assert closed["status"] == "accepted_partial"
    assert ledger.list(*SCOPE, ready_only=True) == []


def test_recovery_keeps_committed_checkpoint_and_rejects_old_writers(store):
    ledger, path, clock = store
    original = admit(ledger)
    first = ledger.claim(ELIGIBLE, lease_seconds=10)
    assert first["phase"] == "reading"
    assert first["attempts"] == 1
    assert ledger.checkpoint(original["id"], 1, first["lease_id"], phase="drafting")
    assert ledger.checkpoint(
        original["id"], 1, first["lease_id"], phase="verifying", draft={"recap": "Pinned draft"}
    )
    assert not ledger.checkpoint(original["id"], 1, first["lease_id"], phase="reading")

    replacement = StudyReviewLedger(path, clock=clock)
    assert replacement.claim(ELIGIBLE) is None
    clock.now += 10
    second = replacement.claim(ELIGIBLE)
    assert second["lease_id"] != first["lease_id"]
    assert second["attempts"] == 2
    assert second["phase"] == "verifying" and second["draft"] == {"recap": "Pinned draft"}
    assert not ledger.checkpoint(original["id"], 1, first["lease_id"], phase="verified")
    assert not ledger.finish(
        original["id"], 1, first["lease_id"], state="ready", result={"recap": "Stale"}
    )
    assert replacement.finish(
        original["id"], 1, second["lease_id"], state="ready", result={"recap": "Verified"}
    )
    assert ledger.get(*SCOPE, original["id"], 1)["result"] == {"recap": "Verified"}


def test_exhausted_interrupted_attempts_can_retry_without_erasing_checkpoint(store):
    ledger, _, clock = store
    original = admit(ledger)
    for expected in range(1, 4):
        run = ledger.claim(ELIGIBLE, lease_seconds=2)
        assert run["attempts"] == expected
        assert ledger.checkpoint(
            original["id"], 1, run["lease_id"], phase="verifying", draft={"recap": "Known"}
        )
        clock.now += 2
    assert ledger.claim(ELIGIBLE) is None
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "failed"
    retried = ledger.action(*SCOPE, original["id"], 1, "retry")
    assert retried["status"] == "queued"
    assert retried["attempts"] == 0
    assert ledger.claim(ELIGIBLE)["draft"] == {"recap": "Known"}


def test_retry_resets_uncommitted_phase_and_preserves_committed_draft(store):
    ledger, _, _ = store
    original = admit(ledger)
    first = ledger.claim(ELIGIBLE)
    assert ledger.checkpoint(original["id"], 1, first["lease_id"], phase="drafting")
    assert ledger.finish(original["id"], 1, first["lease_id"], state="failed", retry=True)
    second = ledger.claim(ELIGIBLE)
    assert second["phase"] == "reading"
    assert ledger.checkpoint(
        original["id"], 1, second["lease_id"], phase="verifying", draft={"recap": "Known"}
    )
    assert ledger.finish(original["id"], 1, second["lease_id"], state="failed", retry=True)
    third = ledger.claim(ELIGIBLE)
    assert third["phase"] == "verifying"
    assert third["draft"] == {"recap": "Known"}
    assert ledger.finish(original["id"], 1, third["lease_id"], state="failed", retry=True)
    assert ledger.claim(ELIGIBLE) is None
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "failed"


def test_cancel_queued_is_immediate_and_running_waits_for_stop_evidence(store):
    ledger, _, clock = store
    queued = admit(ledger, "queued")
    assert ledger.action(*SCOPE, queued["id"], 1, "cancel")["status"] == "cancelled"
    assert ledger.claim(ELIGIBLE) is None

    working = admit(ledger, "working")
    run = ledger.claim(ELIGIBLE, lease_seconds=5)
    stopped = ledger.action(*SCOPE, working["id"], 1, "cancel")
    assert stopped["status"] == "stopping"
    assert not ledger.checkpoint(working["id"], 1, run["lease_id"], phase="verified")
    assert ledger.claim(ELIGIBLE) is None
    clock.now += 5
    assert ledger.get(*SCOPE, working["id"], 1)["status"] == "stop_not_confirmed"
    assert ledger.finish(
        working["id"], 1, run["lease_id"], state="ready", result={"recap": "Discard"}
    )
    confirmed = ledger.get(*SCOPE, working["id"], 1)
    assert confirmed["status"] == "cancelled"
    assert confirmed["result"] is None


def test_cancel_cannot_confirm_stop_while_a_replaced_attempt_might_be_running(store):
    ledger, _, clock = store
    original = admit(ledger)
    first = ledger.claim(ELIGIBLE, lease_seconds=3)
    clock.now += 3
    second = ledger.claim(ELIGIBLE)
    assert ledger.action(*SCOPE, original["id"], 1, "cancel")["status"] == "stopping"
    assert ledger.finish(original["id"], 1, second["lease_id"], state="failed", retry=True)
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "stop_not_confirmed"
    assert ledger.finish(original["id"], 1, first["lease_id"], state="failed", retry=True)
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "cancelled"
    assert ledger.claim(ELIGIBLE) is None


def test_uncertain_finish_preserves_owner_fence_until_late_stop_evidence(store):
    ledger, _, _ = store
    original = admit(ledger)
    run = ledger.claim(ELIGIBLE)
    ledger.action(*SCOPE, original["id"], 1, "cancel")
    assert ledger.finish(
        original["id"], 1, run["lease_id"], state="failed", retry=True, stop_confirmed=False
    )
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "stop_not_confirmed"
    assert ledger.claim(ELIGIBLE) is None
    assert ledger.finish(
        original["id"], 1, run["lease_id"], state="ready", result={"recap": "Finished too late"}
    )
    current = ledger.get(*SCOPE, original["id"], 1)
    assert current["status"] == "cancelled"
    assert current["result"] is None


def test_entitlement_removal_stops_ineligible_work_without_publishing(store):
    ledger, _, _ = store
    working = admit(ledger, "working")
    queued = admit(ledger, "queued")
    elsewhere = ("another-owner", "")
    allowed = admit(ledger, scope=elsewhere)
    running = ledger.claim(ELIGIBLE)
    assert ledger.fence_ineligible({elsewhere}) == 2
    assert ledger.get(*SCOPE, queued["id"], 1)["status"] == "blocked"
    assert ledger.get(*SCOPE, working["id"], 1)["status"] == "stopping"
    assert ledger.claim(ELIGIBLE) is None
    assert ledger.claim({elsewhere})["id"] == allowed["id"]
    assert ledger.finish(
        working["id"], 1, running["lease_id"], state="ready", result={"recap": "Revoked"}
    )
    current = ledger.get(*SCOPE, working["id"], 1)
    assert current["status"] == "blocked"
    assert current["result"] is None
    assert ledger.fence_ineligible({elsewhere}) == 0


def test_expiry_fences_work_and_keeps_the_command_id_reserved(store):
    ledger, _, clock = store
    original = admit(ledger)
    lease = ledger.claim(ELIGIBLE, lease_seconds=1200)
    clock.now = original["expires_at"]
    assert ledger.get(*SCOPE, original["id"], 1) is None
    assert ledger.command(*SCOPE, "command-a") is None
    assert ledger.list(*SCOPE) == []
    assert not ledger.checkpoint(original["id"], 1, lease["lease_id"], phase="verified")
    assert not ledger.finish(
        original["id"], 1, lease["lease_id"], state="ready", result={"recap": "Expired"}
    )
    with pytest.raises(StudyReviewNotFound):
        admit(ledger)
    with pytest.raises(StudyReviewConflict):
        admit(ledger, title="Reuse after expiry")


def test_retirement_removes_protected_content_and_preserves_stop_evidence(store):
    ledger, path, clock = store
    old = admit(ledger, "expired")
    publish(ledger)
    work = admit(ledger, "running")
    lease = ledger.claim(ELIGIBLE, lease_seconds=1200)
    clock.now = old["expires_at"]
    assert ledger.retire_expired() > 0
    assert ledger.retire_expired() == 0

    with closing(sqlite3.connect(path)) as raw:
        items = raw.execute(
            "SELECT title, source, criteria, model FROM study_review_items ORDER BY rowid"
        ).fetchall()
        revisions = raw.execute(
            "SELECT status, note, draft, result FROM study_review_revisions ORDER BY rowid"
        ).fetchall()
        receipts = raw.execute("SELECT command_id FROM study_review_receipts").fetchall()
    assert items == [("", "{}", "[]", "{}")] * 2
    assert revisions == [("ready", "", None, None), ("working", "", None, None)]
    assert set(receipts) == {("expired",), ("running",)}
    assert not ledger.finish(work["id"], 1, lease["lease_id"], state="failed")
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute(
            "SELECT ended_at FROM study_review_attempts WHERE lease_id=?", (lease["lease_id"],)
        ).fetchone() == (clock.now,)

    clock.now -= 1
    assert ledger.get(*SCOPE, old["id"], 1) is None
    assert ledger.list(*SCOPE, ready_only=True) == []
    assert ledger.command(*SCOPE, "expired") is None
    assert ledger.claim(ELIGIBLE) is None
    with pytest.raises(StudyReviewNotFound):
        admit(ledger, "expired")


def test_transaction_deadline_starts_after_connection_setup(store, monkeypatch):
    ledger, _, _ = store
    original = admit(ledger)
    connect = sqlite3.connect
    ticks = [0.0]

    def open_connection(*args, **kwargs):
        ticks[0] += 2
        return connect(*args, **kwargs)

    monkeypatch.setattr(study_review_ledger, "time", SimpleNamespace(monotonic=lambda: ticks[0]))
    monkeypatch.setattr(sqlite3, "connect", open_connection)
    assert ledger.get(*SCOPE, original["id"], 1) == original


def test_usage_reservations_are_stage_scoped_and_single_dispatch(store):
    ledger, path, _ = store
    original = admit(ledger)
    work = ledger.claim(ELIGIBLE)
    lease = (original["id"], 1, work["lease_id"])
    assert ledger.checkpoint(*lease, phase="drafting")
    assert not ledger.reserve_usage(*lease, "verification")
    with pytest.raises(ValueError):
        ledger.reserve_usage(*lease, "draft", max_output_tokens=3073)
    assert ledger.reserve_usage(*lease, "draft")
    assert not ledger.reserve_usage(*lease, "draft")
    assert ledger.settle_usage(*lease, "draft", {"input_tokens": 80, "output_tokens": 13})
    assert ledger.settle_usage(*lease, "draft", {"output_tokens": 13, "input_tokens": 80})
    assert not ledger.settle_usage(*lease, "draft", {"output_tokens": 40})

    assert ledger.checkpoint(*lease, phase="verifying", draft={"recap": "Known"})
    assert ledger.reserve_usage(*lease, "verification", max_output_tokens=128)
    assert not ledger.reserve_usage(*lease, "verification")
    assert ledger.settle_usage(*lease, "verification", {"completion_tokens": 129})
    with closing(sqlite3.connect(path)) as raw:
        rows = raw.execute(
            """SELECT stage, reserved_output_tokens, output_tokens, settled_at
               FROM study_review_usage ORDER BY stage"""
        ).fetchall()
    assert [(stage, reserved, actual) for stage, reserved, actual, _ in rows] == [
        ("draft", 3072, 13),
        ("verification", 128, 129),
    ]
    assert all(settled is not None for _, _, _, settled in rows)


def test_usage_stays_held_after_unknown_stop_and_accepts_late_evidence(store):
    ledger, path, clock = store
    original = admit(ledger)
    work = ledger.claim(ELIGIBLE)
    lease = (original["id"], 1, work["lease_id"])
    assert ledger.checkpoint(*lease, phase="drafting")
    assert ledger.reserve_usage(*lease, "draft")
    assert not ledger.settle_usage(*lease, "draft", {})
    assert not ledger.settle_usage(*lease, "draft", {"total_tokens": 100})
    ledger.action(*SCOPE, original["id"], 1, "cancel")
    assert ledger.finish(*lease, state="failed", stop_confirmed=False)
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "stop_not_confirmed"
    assert not ledger.reserve_usage(*lease, "verification")
    assert not ledger.settle_usage(
        original["id"], 1, "another-lease", "draft", {"output_tokens": 5}
    )
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute(
            "SELECT reserved_output_tokens, output_tokens, settled_at FROM study_review_usage"
        ).fetchone() == (3072, None, None)

    # Retirement preserves only the proof and numeric usage metadata.
    clock.now = original["expires_at"]
    assert ledger.retire_expired() > 0
    reopened = StudyReviewLedger(path, clock=clock)
    assert reopened.settle_usage(*lease, "draft", {"output_tokens": 5})
    assert reopened.get(*SCOPE, original["id"], 1) is None
    assert not reopened.finish(*lease, state="ready", result={"recap": "Too late"})
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute(
            "SELECT reserved_output_tokens, output_tokens, settled_at FROM study_review_usage"
        ).fetchone() == (3072, 5, clock.now)


def test_expired_lease_cannot_reserve_or_repeat_a_committed_draft(store):
    ledger, _, clock = store
    original = admit(ledger)
    first = ledger.claim(ELIGIBLE, lease_seconds=3)
    old_lease = (original["id"], 1, first["lease_id"])
    assert not ledger.settle_usage(*old_lease, "draft", {"output_tokens": 6})
    assert ledger.checkpoint(*old_lease, phase="drafting")
    assert ledger.reserve_usage(*old_lease, "draft")
    assert ledger.checkpoint(*old_lease, phase="verifying", draft={"recap": "Known"})
    clock.now += 3
    replacement = ledger.claim(ELIGIBLE)
    new_lease = (original["id"], 1, replacement["lease_id"])
    assert not ledger.reserve_usage(*old_lease, "verification")
    assert not ledger.reserve_usage(*new_lease, "draft")
    assert ledger.reserve_usage(*new_lease, "verification")
    assert ledger.settle_usage(*old_lease, "draft", {"completion_tokens": 6})
    assert ledger.get(*SCOPE, original["id"], 1)["lease_id"] == replacement["lease_id"]


def test_atomic_open_cap_keeps_other_scopes_usable(store):
    ledger, _, _ = store
    barrier = Barrier(4)

    def create(index):
        barrier.wait(timeout=3)
        try:
            return admit(ledger, f"parallel-{index}")
        except StudyReviewConflict:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = [row for row in pool.map(create, range(4)) if row is not None]
    assert len(rows) == 3
    assert len(ledger.list(*SCOPE)) == 3
    assert admit(ledger, scope=(OWNER, "another-workspace"))["status"] == "queued"
    ledger.action(*SCOPE, rows[0]["id"], 1, "cancel")
    assert admit(ledger, "replacement")["status"] == "queued"
