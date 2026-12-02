"""Durable study-review owner decisions, leases, and receipts."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import logging
import os
from pathlib import Path
import sqlite3
from threading import Barrier
from types import SimpleNamespace

import pytest

from deeptutor.services.responsibility import study_review_ledger
from deeptutor.services.responsibility.study_review_ledger import (
    StudyReviewConflict,
    StudyReviewLedger,
    StudyReviewNotFound,
    StudyReviewUnavailable,
)
from tests.utils.filesystem import assert_private_file, create_test_link, restrict_fixture_directory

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


def attempts(path):
    """lease_id -> (owner_incarnation, close_basis, ended_at)."""
    with closing(sqlite3.connect(path)) as raw:
        return {
            row[0]: row[1:]
            for row in raw.execute(
                "SELECT lease_id, owner_incarnation, close_basis, ended_at FROM study_review_attempts"
            )
        }


def reopen_attempt(ledger, lease_id):
    with closing(sqlite3.connect(ledger.path)) as raw:
        raw.execute(
            "UPDATE study_review_attempts SET ended_at=NULL, close_basis=NULL WHERE lease_id=?",
            (lease_id,),
        )
        raw.commit()


def usage(path):
    with closing(sqlite3.connect(path)) as raw:
        return raw.execute(
            "SELECT lease_id, stage, reserved_output_tokens, output_tokens, settled_at "
            "FROM study_review_usage ORDER BY rowid"
        ).fetchall()


def journal_mode(path):
    with closing(sqlite3.connect(path)) as raw:
        return raw.execute("PRAGMA journal_mode").fetchone()[0]


def pragma(path, name):
    with closing(sqlite3.connect(path)) as raw:
        return raw.execute(f"PRAGMA {name}").fetchone()[0]


def copies(path):
    return sorted(path.parent.glob(path.name + ".pre-v3-*"))


RESULT_JSON = '{"questions":[]}'


def legacy_store(path, version=2, *, items=("alpha",), guidance=False):
    """A published v1 or v2 file, built from the frozen schema constants."""
    with closing(sqlite3.connect(path)) as raw:
        for sql in study_review_ledger._SCHEMA:
            raw.execute(sql)
        if version == 2:
            raw.execute(study_review_ledger._GUIDANCE_SCHEMA)
        raw.execute(f"PRAGMA application_id={study_review_ledger._APPLICATION_ID}")
        raw.execute(f"PRAGMA user_version={version}")
        for name in items:
            status, phase, result = (
                ("ready", "verified", RESULT_JSON)
                if guidance
                else (
                    "queued",
                    "queued",
                    None,
                )
            )
            raw.execute(
                "INSERT INTO study_review_items VALUES (?,?,?,?,?,?,?,?,?,?,?,1)",
                (
                    name,
                    OWNER,
                    WORKSPACE,
                    "chat",
                    "Old title",
                    "{}",
                    '["c"]',
                    "{}",
                    90,
                    10**10,
                    None,
                ),
            )
            raw.execute(
                """INSERT INTO study_review_revisions
                   (id,revision,created_at,updated_at,status,phase,result)
                   VALUES (?,1,90,95,?,?,?)""",
                (name, status, phase, result),
            )
        if guidance:
            raw.execute(
                "INSERT INTO study_review_guidance VALUES "
                "('alpha',1,4,'checked',3,'[]',500.0,'my answer','c',600.0)"
            )
            if "beta" in items:
                raw.execute(
                    "INSERT INTO study_review_guidance VALUES "
                    "('beta',1,2,'scheduled',3,'[]',900.0,NULL,'c',700.0)"
                )
        raw.commit()
    return path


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


def test_cancel_cannot_confirm_stop_while_an_unclosed_attempt_might_be_running(store):
    ledger, _, clock = store
    original = admit(ledger)
    first = ledger.claim(ELIGIBLE, lease_seconds=3)
    clock.now += 3
    # A v2-era store can hold an expired attempt that no claim ever closed.
    second = ledger.claim(ELIGIBLE)
    reopen_attempt(ledger, first["lease_id"])
    assert ledger.action(*SCOPE, original["id"], 1, "cancel")["status"] == "stopping"
    assert ledger.finish(original["id"], 1, second["lease_id"], state="failed", retry=True)
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "stop_not_confirmed"
    assert ledger.finish(original["id"], 1, first["lease_id"], state="failed", retry=True)
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "cancelled"
    assert ledger.claim(ELIGIBLE) is None


def test_reclaim_closes_the_replaced_attempt_so_a_later_stop_is_confirmed(store):
    ledger, path, clock = store
    original = admit(ledger)
    first = ledger.claim(ELIGIBLE, lease_seconds=3)
    clock.now += 3
    second = ledger.claim(ELIGIBLE)
    assert attempts(path) == {
        first["lease_id"]: (None, "lease_expired", clock.now),
        second["lease_id"]: (None, None, None),
    }
    assert ledger.action(*SCOPE, original["id"], 1, "cancel")["status"] == "stopping"
    assert ledger.finish(original["id"], 1, second["lease_id"], state="failed", retry=True)
    assert ledger.get(*SCOPE, original["id"], 1)["status"] == "cancelled"
    assert not ledger.finish(original["id"], 1, first["lease_id"], state="failed", retry=True)
    assert attempts(path)[second["lease_id"]] == (None, "stopped", clock.now)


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


# ---- T3: schema v3 and migration (AC-21, AC-22, AC-59) -----------------------------------


V3_TABLES = {
    "study_review_check_outcomes",
    "study_review_notices",
    "study_review_shadow_notices",
    "study_review_erasure_candidates",
    "study_review_incarnations",
}


def test_fresh_store_is_v3_in_wal_without_a_pre_upgrade_copy(tmp_path):
    path = tmp_path / "fresh.sqlite3"
    StudyReviewLedger(path)
    assert pragma(path, "user_version") == 3
    assert pragma(path, "application_id") == study_review_ledger._APPLICATION_ID
    assert journal_mode(path) == "wal"
    assert copies(path) == []
    with closing(sqlite3.connect(path)) as raw:
        names = {row[0] for row in raw.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
        assert V3_TABLES <= names
        assert raw.execute("PRAGMA foreign_key_check").fetchall() == []
        guidance = {row[1] for row in raw.execute("PRAGMA table_info(study_review_guidance)")}
        attempt_columns = {
            row[1] for row in raw.execute("PRAGMA table_info(study_review_attempts)")
        }
    assert {"binding", "submitted_at", "self_assessment", "remind", "window_json"} <= guidance
    assert {"owner_incarnation", "close_basis"} <= attempt_columns


def test_v2_store_upgrades_in_place_with_a_private_pre_upgrade_copy(tmp_path):
    restrict_fixture_directory(tmp_path)
    path = legacy_store(tmp_path / "old.sqlite3", items=("alpha", "beta"), guidance=True)
    with closing(sqlite3.connect(path)) as raw:
        before_rows = raw.execute("SELECT * FROM study_review_guidance ORDER BY id").fetchall()
    clock = Clock()
    clock.now = 1_767_225_600  # 2026-01-01T00:00:00Z
    ledger = StudyReviewLedger(path, clock=clock)

    [copy] = copies(path)
    assert copy.name == path.name + ".pre-v3-20260101T000000Z"
    assert_private_file(copy)
    assert pragma(copy, "user_version") == 2
    with closing(sqlite3.connect(copy)) as raw:
        assert (
            raw.execute("SELECT * FROM study_review_guidance ORDER BY id").fetchall() == before_rows
        )
        assert raw.execute("SELECT count(*) FROM study_review_items").fetchone() == (2,)

    assert pragma(path, "user_version") == 3
    assert journal_mode(path) == "wal"
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute("PRAGMA foreign_key_check").fetchall() == []
        rows = raw.execute(
            """SELECT id, version, binding, phase, position, due_at, check_answer, submitted_at,
                      self_assessment, remind, window_json, last_command, updated_at
               FROM study_review_guidance ORDER BY id"""
        ).fetchall()
    assert rows == [
        ("alpha", 4, "private", "checked", 3, 500.0, "my answer", 600.0, None, 0, None, "c", 600.0),
        ("beta", 2, "private", "scheduled", 3, 900.0, None, None, None, 0, None, "c", 700.0),
    ]
    assert ledger.get(OWNER, WORKSPACE, "alpha", 1)["title"] == "Old title"

    # Reopening is a no-op: no second copy, and the file is left alone.
    clock.now += 60
    StudyReviewLedger(path, clock=clock)
    assert copies(path) == [copy]
    assert pragma(path, "user_version") == 3


def test_v1_store_with_reviews_upgrades_with_a_copy_and_gains_the_v3_guidance_table(tmp_path):
    path = legacy_store(tmp_path / "v1.sqlite3", version=1)
    StudyReviewLedger(path)
    [copy] = copies(path)
    assert pragma(copy, "user_version") == 1
    assert pragma(path, "user_version") == 3
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute("SELECT count(*) FROM study_review_guidance").fetchone() == (0,)
        assert V3_TABLES <= {
            row[0] for row in raw.execute("SELECT name FROM sqlite_schema WHERE type='table'")
        }


@pytest.mark.parametrize("version", [1, 2])
def test_a_legacy_store_without_reviews_upgrades_without_a_copy(tmp_path, version):
    path = legacy_store(tmp_path / "empty.sqlite3", version=version, items=())
    StudyReviewLedger(path)
    assert copies(path) == []
    assert pragma(path, "user_version") == 3
    assert journal_mode(path) == "wal"


def test_the_upgrade_is_refused_when_the_copy_cannot_be_written(tmp_path, monkeypatch):
    path = legacy_store(tmp_path / "old.sqlite3")
    before = path.read_bytes()
    clock = Clock()

    def fail(source, target):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr(study_review_ledger, "_backup_copy", fail)
    with pytest.raises(StudyReviewUnavailable):
        StudyReviewLedger(path, clock=clock)
    assert path.read_bytes() == before
    assert copies(path) == []  # the partial copy is not left behind


def test_the_upgrade_refuses_a_copy_path_that_is_a_symlink(tmp_path, monkeypatch):
    path = legacy_store(tmp_path / "old.sqlite3")
    before = path.read_bytes()
    clock = Clock()
    clock.now = 1_767_225_600
    target = tmp_path / "elsewhere"
    target.write_bytes(b"")
    create_test_link(tmp_path / "old.sqlite3.pre-v3-20260101T000000Z", target)
    monkeypatch.setattr(study_review_ledger, "_COPY_RETRY_SECONDS", 0)
    with pytest.raises(StudyReviewUnavailable):
        StudyReviewLedger(path, clock=clock)
    assert path.read_bytes() == before
    assert target.read_bytes() == b""


def altered_v2(path):
    legacy_store(path)
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("ALTER TABLE study_review_receipts ADD COLUMN extra TEXT")
        raw.commit()


def future_version(path):
    legacy_store(path)
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("PRAGMA user_version=4")


def foreign_application(path):
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("CREATE TABLE unrelated (x TEXT)")
        raw.execute("PRAGMA application_id=7")
        raw.commit()


def foreign_tables_in_a_blank_file(path):
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("CREATE TABLE unrelated (x TEXT)")
        raw.commit()


def not_a_database(path):
    path.write_bytes(b"this is plain text, not a database file " * 8)


@pytest.mark.parametrize(
    "build",
    [
        altered_v2,
        future_version,
        foreign_application,
        foreign_tables_in_a_blank_file,
        not_a_database,
    ],
)
def test_an_incompatible_store_is_refused_and_left_byte_identical(tmp_path, build):
    path = tmp_path / "incompatible.sqlite3"
    build(path)
    before = path.read_bytes()
    with pytest.raises(StudyReviewConflict, match="Incompatible study review store"):
        StudyReviewLedger(path)
    assert path.read_bytes() == before
    assert copies(path) == []
    assert not path.with_name(path.name + "-wal").exists()


def test_concurrent_openers_migrate_once_and_neither_fails(tmp_path):
    path = legacy_store(tmp_path / "old.sqlite3", items=("alpha", "beta"), guidance=True)
    barrier = Barrier(2)

    def open_store(_):
        barrier.wait(timeout=3)
        return StudyReviewLedger(path)

    with ThreadPoolExecutor(max_workers=2) as pool:
        ledgers = list(pool.map(open_store, range(2)))
    assert all(ledger.get(OWNER, WORKSPACE, "alpha", 1) for ledger in ledgers)
    assert len(copies(path)) == 1
    assert pragma(path, "user_version") == 3
    assert journal_mode(path) == "wal"
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute("SELECT count(*) FROM study_review_guidance").fetchone() == (2,)


def test_the_version_is_reread_inside_the_write_lock(tmp_path, monkeypatch):
    """Another opener commits v3 between the fast-path read and BEGIN IMMEDIATE."""
    path = legacy_store(tmp_path / "old.sqlite3", guidance=True)
    other = Clock()
    other.now = 5_000_000_000
    real_copy = study_review_ledger._backup_copy
    calls = []

    def copy_then_lose_the_race(source, target):
        real_copy(source, target)
        if not calls:
            calls.append(target)
            StudyReviewLedger(path, clock=other)  # migrates and commits v3 first

    monkeypatch.setattr(study_review_ledger, "_backup_copy", copy_then_lose_the_race)
    ledger = StudyReviewLedger(path, clock=Clock())
    assert len(calls) == 1
    assert pragma(path, "user_version") == 3
    assert journal_mode(path) == "wal"
    # The loser's copy was taken after the winner committed and holds v3, so it is deleted.
    [kept] = copies(path)
    with closing(sqlite3.connect(kept)) as raw:
        assert raw.execute("PRAGMA user_version").fetchone() == (2,)
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute("SELECT count(*) FROM study_review_guidance").fetchone() == (1,)
        assert raw.execute("PRAGMA foreign_key_check").fetchall() == []
    assert ledger.get(OWNER, WORKSPACE, "alpha", 1)["title"] == "Old title"


def test_a_busy_wal_switch_retries_then_reports_a_transient_store_busy(tmp_path, monkeypatch):
    path = tmp_path / "busy.sqlite3"
    StudyReviewLedger(path)
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete"
    monkeypatch.setattr(study_review_ledger, "_WAL_BACKOFF_SECONDS", 0.01)
    sleeps = []
    monkeypatch.setattr(study_review_ledger.time, "sleep", sleeps.append)
    reader = sqlite3.connect(path, isolation_level=None)
    try:
        reader.execute("BEGIN")
        reader.execute("SELECT count(*) FROM study_review_items").fetchone()
        with pytest.raises(StudyReviewUnavailable) as busy:
            StudyReviewLedger(path)
        assert busy.value.reason == "store_busy"
        # Every try but the last waits: the switch was retried, not abandoned.
        assert sleeps == [0.01] * (study_review_ledger._WAL_TRIES - 1)
        assert not isinstance(busy.value, StudyReviewConflict)
    finally:
        reader.close()
    assert journal_mode(path) == "delete"
    StudyReviewLedger(path)
    assert journal_mode(path) == "wal"


# ---- T4: lease renewal, incarnation, attempt closure --------------------------------------


def begin(ledger, name="command-a", *, lease_seconds=180, incarnation=None):
    review = admit(ledger, name)
    run = ledger.claim(ELIGIBLE, lease_seconds=lease_seconds, incarnation=incarnation)
    assert run is not None
    return review, run, (run["id"], run["revision"], run["lease_id"])


def lease_row(path, review_id):
    with closing(sqlite3.connect(path)) as raw:
        return raw.execute(
            "SELECT status, lease_expires_at FROM study_review_revisions WHERE id=?", (review_id,)
        ).fetchone()


def test_renew_extends_the_revision_and_the_attempt_together(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger)
    assert run["lease_expires_at"] == clock.now + 180
    clock.now += 60
    assert ledger.renew(*lease) == "renewed"
    assert lease_row(path, review["id"]) == ("working", clock.now + 180)
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute(
            "SELECT expires_at FROM study_review_attempts WHERE lease_id=?", (lease[2],)
        ).fetchone() == (clock.now + 180,)
    clock.now += 100  # past the original lease, inside the renewed one
    assert ledger.claim(ELIGIBLE) is None
    assert ledger.checkpoint(*lease, phase="drafting")
    assert ledger.renew(*lease, lease_seconds=30) == "renewed"
    assert lease_row(path, review["id"])[1] == clock.now + 80  # never shortened


def test_renew_is_capped_by_the_review_expiry(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger, lease_seconds=1100)
    clock.now = review["expires_at"] - 150
    assert ledger.renew(*lease) == "renewed"
    assert lease_row(path, review["id"])[1] == review["expires_at"]
    clock.now = review["expires_at"]
    assert ledger.renew(*lease) == "lost"


def test_renew_reports_stopping_without_extending(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger)
    assert ledger.action(*SCOPE, review["id"], 1, "cancel")["status"] == "stopping"
    expires = lease_row(path, review["id"])[1]
    clock.now += 60
    assert ledger.renew(*lease) == "stopping"
    assert lease_row(path, review["id"]) == ("stopping", expires)
    clock.now = expires + 1  # rendered stop_not_confirmed, but the stop is still ours to confirm
    assert ledger.renew(*lease) == "stopping"


def test_renew_is_lost_for_every_writer_that_no_longer_holds_the_lease(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger, lease_seconds=10)
    assert ledger.renew(review["id"], 1, "another-lease") == "lost"
    assert ledger.renew(review["id"], 2, lease[2]) == "lost"
    assert ledger.renew("another-review", 1, lease[2]) == "lost"
    assert ledger.renew(review["id"], True, lease[2]) == "lost"
    assert ledger.renew(review["id"], 1, "") == "lost"
    clock.now += 10  # lapsed
    assert ledger.renew(*lease) == "lost"
    replacement = ledger.claim(ELIGIBLE)
    assert ledger.renew(*lease) == "lost"
    assert ledger.renew(review["id"], 1, replacement["lease_id"]) == "renewed"
    assert ledger.finish(review["id"], 1, replacement["lease_id"], state="failed")
    assert ledger.renew(review["id"], 1, replacement["lease_id"]) == "lost"


def test_renew_raises_on_a_busy_store_and_changes_nothing(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger)
    before = lease_row(path, review["id"])
    clock.now += 60
    holder = sqlite3.connect(path, isolation_level=None)
    try:
        holder.execute("BEGIN IMMEDIATE")
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            ledger.renew(*lease)
    finally:
        holder.rollback()
        holder.close()
    assert lease_row(path, review["id"]) == before
    assert ledger.renew(*lease) == "renewed"  # the lease was never treated as lost


def test_start_incarnation_numbers_each_owner_start(store):
    ledger, path, clock = store
    assert ledger.start_incarnation() == 1
    clock.now += 5
    assert ledger.start_incarnation() == 2
    with closing(sqlite3.connect(path)) as raw:
        assert raw.execute(
            "SELECT incarnation, started_at FROM study_review_incarnations"
        ).fetchall() == [
            (1, 1000),
            (2, 1005),
        ]


def test_start_incarnation_logs_counts_only(store, caplog):
    ledger, path, clock = store
    review, run, lease = begin(ledger)
    assert ledger.checkpoint(*lease, phase="drafting", draft={"recap": "Secret draft"})
    with caplog.at_level(logging.INFO, logger=study_review_ledger.logger.name):
        assert ledger.start_incarnation() == 1
    [event] = [r for r in caplog.records if getattr(r, "event", None) == "study_review.incarnation"]
    assert (event.incarnation, event.closed_attempts, event.requeued, event.stop_not_confirmed) == (
        1,
        1,
        1,
        0,
    )
    assert "Secret draft" not in caplog.text and "Private recap" not in caplog.text


def test_a_lapsed_lease_still_closes_its_attempt_with_the_stop_basis(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger, lease_seconds=10)
    assert ledger.checkpoint(*lease, phase="drafting")
    clock.now += 11  # the lease lapsed before the provider call timed out
    assert not ledger.finish(
        *lease,
        state="failed",
        reason="provider_unavailable",
        retry=True,
        stop_basis="fenced_no_effect",
    )
    assert attempts(path)[lease[2]] == (None, "fenced_no_effect", clock.now)
    record = ledger.get(*SCOPE, review["id"], 1)
    # The late write was fenced: the review shows the lapse, not the provider outcome.
    assert (record["status"], record["reason"]) == ("queued", "worker_lease_expired")
    replacement = ledger.claim(ELIGIBLE)
    assert replacement["attempts"] == 2


def test_restart_requeues_a_working_revision_and_holds_its_reservation(store):
    """AC-12 (ledger part)."""
    ledger, path, clock = store
    assert ledger.start_incarnation() == 1
    review, run, lease = begin(ledger, incarnation=1)
    assert attempts(path)[lease[2]] == (1, None, None)
    assert ledger.checkpoint(*lease, phase="drafting")
    assert ledger.reserve_usage(*lease, "draft")
    assert ledger.checkpoint(*lease, phase="verifying", draft={"recap": "Saved draft"})
    clock.now += 7

    restarted = StudyReviewLedger(path, clock=clock)  # a new process
    assert restarted.start_incarnation() == 2
    assert attempts(path)[lease[2]] == (1, "owner_restart", clock.now)
    revived = restarted.get(*SCOPE, review["id"], 1)
    assert (revived["status"], revived["phase"], revived["reason"]) == (
        "queued",
        "verifying",
        "owner_restart",
    )
    assert revived["lease_id"] is None and revived["draft"] == {"recap": "Saved draft"}
    assert usage(path) == [(lease[2], "draft", 3072, None, None)]  # held, never settled
    # The restarted owner's lease is dead for writes.
    assert not ledger.checkpoint(*lease, phase="verified")

    again = restarted.claim(ELIGIBLE, incarnation=2)
    assert again["attempts"] == 2 and again["phase"] == "verifying"
    assert attempts(path)[again["lease_id"]] == (2, None, None)
    assert restarted.finish(
        review["id"], 1, again["lease_id"], state="ready", result={"recap": "Checked"}
    )
    assert attempts(path)[again["lease_id"]] == (2, "finished", clock.now)
    assert restarted.get(*SCOPE, review["id"], 1)["status"] == "ready"


def test_restart_without_a_draft_requeues_at_the_start(store):
    ledger, path, _ = store
    review, run, lease = begin(ledger)
    assert ledger.checkpoint(*lease, phase="drafting")
    assert ledger.start_incarnation() == 1
    record = ledger.get(*SCOPE, review["id"], 1)
    assert (record["status"], record["phase"], record["reason"]) == (
        "queued",
        "queued",
        "owner_restart",
    )
    assert attempts(path)[lease[2]][1] == "owner_restart"


def test_restart_fails_a_revision_that_has_used_every_attempt(store):
    ledger, path, clock = store
    review = admit(ledger)
    for _ in range(3):
        run = ledger.claim(ELIGIBLE, lease_seconds=5)
        if _ < 2:
            clock.now += 5
    ledger.start_incarnation()
    record = ledger.get(*SCOPE, review["id"], 1)
    assert (record["status"], record["reason"]) == ("failed", "attempts_exhausted")
    assert ledger.action(*SCOPE, review["id"], 1, "retry")["status"] == "queued"


def test_restart_confirms_a_stopping_revision_as_fenced_no_effect(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger)
    assert ledger.reserve_usage(*lease, "draft") is False  # phase is still reading
    assert ledger.checkpoint(*lease, phase="drafting")
    assert ledger.reserve_usage(*lease, "draft")
    assert ledger.action(*SCOPE, review["id"], 1, "cancel")["status"] == "stopping"
    clock.now += 3
    ledger.start_incarnation()
    record = ledger.get(*SCOPE, review["id"], 1)
    assert (record["status"], record["reason"]) == ("cancelled", "owner_cancelled")
    assert attempts(path)[lease[2]] == (None, "fenced_no_effect", clock.now)
    assert usage(path) == [(lease[2], "draft", 3072, None, None)]
    assert ledger.claim(ELIGIBLE) is None


def test_restart_keeps_the_blocked_target_of_a_revoked_stopping_revision(store):
    ledger, path, _ = store
    review, run, lease = begin(ledger)
    assert ledger.fence_ineligible({("someone-else", "")}) == 1
    assert ledger.get(*SCOPE, review["id"], 1)["status"] == "stopping"
    ledger.start_incarnation()
    record = ledger.get(*SCOPE, review["id"], 1)
    assert (record["status"], record["reason"]) == ("blocked", "pilot_access_changed")
    assert attempts(path)[lease[2]][1] == "fenced_no_effect"


def test_restart_closes_unstamped_attempts_but_not_the_current_incarnation(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger)  # a v2-era attempt: no incarnation
    assert ledger.start_incarnation() == 1
    assert attempts(path)[lease[2]][:2] == (None, "owner_restart")
    second = ledger.claim(ELIGIBLE, incarnation=1)
    assert attempts(path)[second["lease_id"]] == (1, None, None)
    assert ledger.start_incarnation() == 2
    assert attempts(path)[second["lease_id"]][1] == "owner_restart"


def test_claim_stamps_the_incarnation_and_closes_older_open_attempts(store):
    ledger, path, clock = store
    review = admit(ledger)
    first = ledger.claim(ELIGIBLE, lease_seconds=4, incarnation=1)
    other_review = admit(ledger, "other")
    clock.now += 4
    second = ledger.claim(ELIGIBLE, incarnation=1)
    assert second["id"] == review["id"]  # oldest first; the other review is untouched
    assert attempts(path) == {
        first["lease_id"]: (1, "lease_expired", clock.now),
        second["lease_id"]: (1, None, None),
    }
    assert ledger.get(*SCOPE, other_review["id"], 1)["status"] == "queued"


def test_finish_records_why_each_attempt_closed(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger)
    assert ledger.finish(*lease, state="failed", reason="verification_failed")
    assert attempts(path)[lease[2]][1] == "finished"

    stopped = admit(ledger, "stopped")
    run = ledger.claim(ELIGIBLE)
    ledger.action(*SCOPE, stopped["id"], 1, "cancel")
    assert ledger.finish(stopped["id"], 1, run["lease_id"], state="failed", retry=True)
    assert attempts(path)[run["lease_id"]][1] == "stopped"
    assert ledger.get(*SCOPE, stopped["id"], 1)["status"] == "cancelled"


def test_a_provider_timeout_closes_fenced_no_effect_and_retries(store):
    """AC-48 (ledger part), timeout path."""
    ledger, path, clock = store
    review, run, lease = begin(ledger)
    assert ledger.checkpoint(*lease, phase="drafting")
    assert ledger.reserve_usage(*lease, "draft")
    assert ledger.finish(
        *lease,
        state="failed",
        reason="provider_unavailable",
        retry=True,
        stop_basis="fenced_no_effect",
    )
    record = ledger.get(*SCOPE, review["id"], 1)
    assert (record["status"], record["reason"], record["phase"]) == (
        "queued",
        "provider_unavailable",
        "queued",
    )
    assert attempts(path)[lease[2]][1] == "fenced_no_effect"
    assert usage(path) == [(lease[2], "draft", 3072, None, None)]  # held
    assert ledger.claim(ELIGIBLE)["attempts"] == 2


def test_a_provider_timeout_on_the_last_attempt_fails_retryably(store):
    ledger, path, clock = store
    review = admit(ledger)
    for _ in range(3):
        run = ledger.claim(ELIGIBLE)
        lease = (review["id"], 1, run["lease_id"])
        assert ledger.finish(
            *lease,
            state="failed",
            reason="provider_unavailable",
            retry=True,
            stop_basis="fenced_no_effect",
        )
    record = ledger.get(*SCOPE, review["id"], 1)
    assert (record["status"], record["reason"]) == ("failed", "provider_unavailable")
    assert ledger.action(*SCOPE, review["id"], 1, "retry")["status"] == "queued"


def test_a_timeout_after_cancel_closes_cancelled_fenced_no_effect(store):
    """AC-41 (ledger part): cancel requested, then the call times out."""
    ledger, path, clock = store
    review, run, lease = begin(ledger)
    assert ledger.checkpoint(*lease, phase="drafting")
    assert ledger.reserve_usage(*lease, "draft")
    ledger.action(*SCOPE, review["id"], 1, "cancel")
    clock.now += 65
    assert ledger.finish(
        *lease,
        state="failed",
        reason="provider_unavailable",
        retry=True,
        stop_basis="fenced_no_effect",
    )
    assert ledger.get(*SCOPE, review["id"], 1)["status"] == "cancelled"
    assert attempts(path)[lease[2]][1] == "fenced_no_effect"
    assert usage(path)[0][3:] == (None, None)


def test_a_stop_basis_needs_a_confirmed_stop_and_a_known_value(store):
    ledger, _, _ = store
    _, _, lease = begin(ledger)
    with pytest.raises(ValueError):
        ledger.finish(*lease, state="failed", stop_basis="stopped")
    with pytest.raises(ValueError):
        ledger.finish(*lease, state="failed", stop_basis="fenced_no_effect", stop_confirmed=False)


def stuck(ledger, clock):
    """A v2-era revision left in stop_not_confirmed with every attempt expired."""
    review, run, lease = begin(ledger, f"stuck-{clock.now}", lease_seconds=5)
    ledger.action(*SCOPE, review["id"], 1, "cancel")
    assert ledger.finish(*lease, state="failed", stop_confirmed=False)
    assert ledger.get(*SCOPE, review["id"], 1)["status"] == "stop_not_confirmed"
    return review, lease


def test_retry_and_request_changes_leave_an_expired_stop_not_confirmed(store):
    """AC-48 (ledger part), legacy row."""
    ledger, path, clock = store
    review, lease = stuck(ledger, clock)
    for action in ("retry", "request_changes"):
        with pytest.raises(StudyReviewConflict):  # the attempt may still be running
            ledger.action(*SCOPE, review["id"], 1, action, note="again")
    clock.now += 5
    retried = ledger.action(*SCOPE, review["id"], 1, "retry")
    assert retried["status"] == "queued" and retried["attempts"] == 0
    assert ledger.claim(ELIGIBLE)["id"] == review["id"]

    second, _ = stuck(ledger, clock)
    clock.now += 5
    changed = ledger.action(*SCOPE, second["id"], 1, "request_changes", note="again")
    assert changed["revision"] == 2 and changed["status"] == "queued"
    assert ledger.get(*SCOPE, second["id"], 1)["status"] == "stop_not_confirmed"


def test_a_lapsed_stopping_revision_can_be_retried_once_every_attempt_expired(store):
    ledger, path, clock = store
    review, run, lease = begin(ledger, lease_seconds=5)
    ledger.action(*SCOPE, review["id"], 1, "cancel")
    clock.now += 5
    assert ledger.get(*SCOPE, review["id"], 1)["status"] == "stop_not_confirmed"
    assert ledger.action(*SCOPE, review["id"], 1, "retry")["status"] == "queued"
    assert ledger.claim(ELIGIBLE)["attempts"] == 1


def test_other_states_still_refuse_retry(store):
    ledger, _, _ = store
    review, _, _ = begin(ledger)
    with pytest.raises(StudyReviewConflict):
        ledger.action(*SCOPE, review["id"], 1, "retry")  # working, lease live


def fill_ceiling(ledger, clock, *, scope=SCOPE):
    """Reserve full stages on fresh attempts until one is refused; return the granted tokens."""
    granted = 0
    review = ledger.admit(
        *scope,
        f"fill-{clock.now}-{scope}",
        SOURCE,
        "Fill",
        CRITERIA,
        MODEL,
        retention_seconds=10**6,
    )
    for _ in range(40):
        run = ledger.claim({scope}, lease_seconds=5)
        if run is None:
            ledger.action(*scope, review["id"], 1, "retry")
            run = ledger.claim({scope}, lease_seconds=5)
        lease = (review["id"], 1, run["lease_id"])
        assert ledger.checkpoint(*lease, phase="drafting")
        if not ledger.reserve_usage(*lease, "draft"):
            return granted, lease, review
        granted += 3072
        assert ledger.finish(
            *lease,
            state="failed",
            reason="provider_unavailable",
            retry=True,
            stop_basis="fenced_no_effect",
        )
    raise AssertionError("the ceiling was never reached")


def test_account_reserved_tokens_stop_at_the_ceiling_for_24_hours(store):
    """AC-54 (ledger part)."""
    ledger, path, clock = store
    granted, lease, review = fill_ceiling(ledger, clock)
    assert granted == 61_440
    assert ledger.reserved_tokens_24h(OWNER) == 61_440
    assert usage(path)[-1][3:] == (None, None)
    assert ledger.finish(
        *lease,
        state="failed",
        reason="budget_exhausted",
        retry=False,
    )
    assert ledger.get(*SCOPE, review["id"], 1)["reason"] == "budget_exhausted"

    clock.now += 86_399
    assert ledger.reserved_tokens_24h(OWNER) == 61_440
    ledger.action(*SCOPE, review["id"], 1, "retry")
    run = ledger.claim(ELIGIBLE)
    lease = (review["id"], 1, run["lease_id"])
    assert ledger.checkpoint(*lease, phase="drafting")
    assert not ledger.reserve_usage(*lease, "draft")  # still inside the rolling day

    clock.now += 2  # the first reservations age out together
    assert ledger.reserved_tokens_24h(OWNER) < 61_440
    assert ledger.reserve_usage(*lease, "draft")


WORKSPACE_B = "another-workspace"
SCOPE_B = (OWNER, WORKSPACE_B)


def lease_in(ledger, scope, name, *, phase="drafting", lease_seconds=10**6):
    review = ledger.admit(*scope, name, SOURCE, "Other", CRITERIA, MODEL, retention_seconds=10**6)
    run = ledger.claim({scope}, lease_seconds=lease_seconds)
    lease = (review["id"], 1, run["lease_id"])
    assert ledger.checkpoint(*lease, phase=phase)
    return review, lease


def test_two_workspaces_of_one_account_draw_from_one_allowance(store):
    """AC-65 (ledger part): the ceiling is per account, summed across its workspaces."""
    ledger, path, clock = store
    _, lease_b = lease_in(ledger, SCOPE_B, "ws-b")
    assert ledger.reserve_usage_result(*lease_b, "draft") == "reserved"
    assert ledger.reserved_tokens_24h(OWNER) == 3072

    granted, refused_lease, _ = fill_ceiling(ledger, clock)  # workspace A, same account
    assert granted == 61_440 - 3072
    assert ledger.reserved_tokens_24h(OWNER) == 61_440

    # Both workspaces are now refused for the same reason, and only for that reason.
    assert ledger.reserve_usage_result(*refused_lease, "draft") == "budget_exhausted"
    _, another_b = lease_in(ledger, SCOPE_B, "ws-b-2")
    assert ledger.reserve_usage_result(*another_b, "draft") == "budget_exhausted"
    assert not ledger.reserve_usage(*another_b, "draft")
    assert len(usage(path)) == 20  # 20 stages of 3,072; the refusals wrote nothing


def test_another_account_has_its_own_allowance(store):
    ledger, path, clock = store
    granted, _, _ = fill_ceiling(ledger, clock)
    assert granted == 61_440
    for scope in (("other-owner", ""), ("other-owner", WORKSPACE_B)):
        assert ledger.reserved_tokens_24h(scope[0]) == 0
    _, other = lease_in(ledger, ("other-owner", ""), "other")
    assert ledger.reserve_usage_result(*other, "draft") == "reserved"
    assert ledger.reserved_tokens_24h("other-owner") == 3072
    assert ledger.reserved_tokens_24h(OWNER) == 61_440
    # The same account stays refused in every workspace.
    _, same_account = lease_in(ledger, SCOPE_B, "same-account")
    assert ledger.reserve_usage_result(*same_account, "draft") == "budget_exhausted"


def test_the_rolling_cutoff_frees_the_account_allowance_in_every_workspace(store):
    ledger, _, clock = store
    granted, _, _ = fill_ceiling(ledger, clock)
    assert granted == 61_440
    _, lease_b = lease_in(ledger, SCOPE_B, "ws-b")
    clock.now += 86_399
    assert ledger.reserved_tokens_24h(OWNER) == 61_440
    assert ledger.reserve_usage_result(*lease_b, "draft") == "budget_exhausted"
    clock.now += 2  # the oldest reservations leave the rolling window together
    assert ledger.reserved_tokens_24h(OWNER) < 61_440
    assert ledger.reserve_usage_result(*lease_b, "draft") == "reserved"


def test_held_and_settled_reservations_both_count_until_they_leave_the_window(store):
    ledger, path, clock = store
    # fill_ceiling closes each attempt `fenced_no_effect`: its reservation stays held.
    granted, _, _ = fill_ceiling(ledger, clock)
    assert granted == 61_440
    assert all(row[3] is None and row[4] is None for row in usage(path))  # held, unsettled
    _, lease_b = lease_in(ledger, SCOPE_B, "ws-b")
    assert ledger.reserve_usage_result(*lease_b, "draft") == "budget_exhausted"

    # Settling a held reservation records evidence but does not return the allowance.
    first = usage(path)[0][0]
    with closing(sqlite3.connect(path)) as raw:
        review_id, revision = raw.execute(
            "SELECT id, revision FROM study_review_attempts WHERE lease_id=?", (first,)
        ).fetchone()
    assert ledger.settle_usage(review_id, revision, first, "draft", {"output_tokens": 5})
    assert ledger.reserved_tokens_24h(OWNER) == 61_440
    assert ledger.reserve_usage_result(*lease_b, "draft") == "budget_exhausted"


def test_budget_exhaustion_is_distinguishable_from_a_stale_lease(store):
    """AC-65 (ledger part): the reason is decided in the reservation transaction, in order."""
    ledger, path, clock = store
    _, lease_b = lease_in(ledger, SCOPE_B, "ws-b")
    assert ledger.reserve_usage_result(*lease_b, "draft") == "reserved"
    # A lease that a later attempt of the same revision replaced after its expiry.
    review_c, old = lease_in(ledger, SCOPE_B, "ws-c", lease_seconds=3)
    clock.now += 3
    replacement = ledger.claim({SCOPE_B})
    assert replacement["id"] == review_c["id"]
    new = (review_c["id"], 1, replacement["lease_id"])
    assert ledger.checkpoint(*new, phase="drafting")

    granted, refused_lease, _ = fill_ceiling(ledger, clock)
    assert granted == 61_440 - 3072  # B's held reservation is part of the account's total
    before = usage(path)

    assert ledger.reserve_usage_result(*refused_lease, "draft") == "budget_exhausted"
    assert ledger.reserve_usage_result(*new, "draft") == "budget_exhausted"
    assert ledger.reserve_usage_result(*old, "draft") == "lost"  # stale, though over the ceiling
    assert usage(path) == before
    assert not ledger.reserve_usage(*old, "draft") and not ledger.reserve_usage(*new, "draft")


def test_a_stop_fenced_lease_is_lost_not_a_budget_refusal_at_the_ceiling(store):
    """A lease the stop fenced reads `lost` (section 8.2), even when the account is at the ceiling."""
    ledger, path, clock = store
    granted, _, _ = fill_ceiling(ledger, clock)
    assert granted == 61_440
    review_b, lease_b = lease_in(ledger, SCOPE_B, "ws-b")
    assert ledger.action(*SCOPE_B, review_b["id"], 1, "cancel")["status"] == "stopping"
    before = usage(path)
    assert ledger.reserve_usage_result(*lease_b, "draft") == "lost"
    assert not ledger.reserve_usage(*lease_b, "draft")
    assert usage(path) == before
    # The same account's live lease in another workspace still reads as the budget refusal.
    _, live_b = lease_in(ledger, SCOPE_B, "ws-b-live")
    assert ledger.reserve_usage_result(*live_b, "draft") == "budget_exhausted"


def test_two_ledger_connections_cannot_both_take_the_last_stage_of_allowance(tmp_path):
    """The sum-check-insert is atomic: of two racing reservations only one reaches the ceiling."""
    clock = Clock()
    path = tmp_path / "review.sqlite3"
    first, second = StudyReviewLedger(path, clock=clock), StudyReviewLedger(path, clock=clock)
    for index in range(19):  # 58,368 of 61,440 reserved across both workspaces
        scope = SCOPE if index % 2 else SCOPE_B
        _, lease = lease_in(first, scope, f"fill-{index}")
        assert first.reserve_usage_result(*lease, "draft") == "reserved"
        assert first.finish(  # the reservation stays held; the scope's capacity is freed
            *lease,
            state="failed",
            reason="provider_unavailable",
            stop_basis="fenced_no_effect",
        )
    _, lease_a = lease_in(first, SCOPE, "last-a")
    _, lease_b = lease_in(first, SCOPE_B, "last-b")
    assert first.reserved_tokens_24h(OWNER) == 19 * 3072
    barrier = Barrier(2)

    def reserve(args):
        ledger, lease = args
        barrier.wait(timeout=3)
        return ledger.reserve_usage_result(*lease, "draft")

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(reserve, [(first, lease_a), (second, lease_b)]))
    assert sorted(results) == ["budget_exhausted", "reserved"]
    assert first.reserved_tokens_24h(OWNER) == 61_440
    assert len(usage(path)) == 20


def test_a_duplicate_at_the_ceiling_is_a_duplicate_not_a_budget_refusal(store):
    ledger, path, clock = store
    _, lease_b = lease_in(ledger, SCOPE_B, "ws-b")
    assert ledger.reserve_usage_result(*lease_b, "draft") == "reserved"
    granted, _, _ = fill_ceiling(ledger, clock)
    assert granted == 61_440 - 3072
    assert ledger.reserved_tokens_24h(OWNER) == 61_440
    assert ledger.reserve_usage_result(*lease_b, "draft") == "duplicate"
    assert ledger.reserve_usage_result(*lease_b, "verification") == "lost"  # wrong phase
    assert ledger.reserved_tokens_24h(OWNER) == 61_440


def test_a_stale_or_malformed_lease_is_lost_even_with_allowance_left(store):
    ledger, _, _ = store
    _, run, lease = begin(ledger)
    assert ledger.reserve_usage_result(*lease, "draft") == "lost"  # phase is still reading
    assert ledger.reserve_usage_result(lease[0], 1, "other-lease", "draft") == "lost"
    assert ledger.reserve_usage_result(lease[0], 0, lease[2], "draft") == "lost"
    assert ledger.reserve_usage_result(lease[0], 1, "", "draft") == "lost"
    with pytest.raises(ValueError):
        ledger.reserve_usage_result(*lease, "draft", max_output_tokens=3073)


def test_reserve_usage_keeps_its_boolean_contract(store):
    ledger, _, _ = store
    _, run, lease = begin(ledger)
    assert ledger.checkpoint(*lease, phase="drafting")
    assert ledger.reserve_usage(*lease, "draft") is True
    assert ledger.reserve_usage(*lease, "draft") is False


def test_account_reserved_tokens_ignore_the_workspace_argument_of_the_old_helper(store):
    ledger, _, _ = store
    _, lease_b = lease_in(ledger, SCOPE_B, "ws-b")
    assert ledger.reserve_usage(*lease_b, "draft")
    assert ledger.reserved_tokens_24h(OWNER) == 3072
    assert ledger.reserved_tokens_24h(OWNER, "") == 3072  # legacy two-argument call
    assert ledger.reserved_tokens_24h(OWNER, WORKSPACE_B) == 3072


def test_operator_spend_counts_accounts_not_workspace_pairs(store):
    ledger, _, clock = store
    _, lease_b = lease_in(ledger, SCOPE_B, "ws-b")
    assert ledger.reserve_usage(*lease_b, "draft")
    assert ledger.operator_counts(0, clock.now + 1)["spend"] == {"accounts_at_ceiling": 0}
    fill_ceiling(ledger, clock)  # the same account, across two workspaces, reaches the ceiling
    fill_ceiling(ledger, clock, scope=("other-owner", ""))
    # Neither workspace alone is at the ceiling; only account totals are counted.
    assert ledger.operator_counts(0, clock.now + 1)["spend"] == {"accounts_at_ceiling": 2}


def test_one_token_over_the_ceiling_is_refused_in_the_same_transaction(store):
    ledger, path, clock = store
    # Pre-load 61,440 - 100 reserved tokens through a retired history, then probe the edge.
    granted, lease, review = fill_ceiling(ledger, clock)
    assert granted == 61_440
    with closing(sqlite3.connect(path)) as raw:
        raw.execute(
            "UPDATE study_review_usage SET reserved_output_tokens=reserved_output_tokens-? "
            "WHERE rowid=(SELECT min(rowid) FROM study_review_usage)",
            (100,),
        )
        raw.commit()
    assert ledger.reserved_tokens_24h(OWNER) == 61_340
    assert not ledger.reserve_usage(*lease, "draft", max_output_tokens=101)
    assert ledger.reserve_usage(*lease, "draft", max_output_tokens=100)
    assert ledger.reserved_tokens_24h(OWNER) == 61_440
    assert ledger.checkpoint(*lease, phase="verifying", draft={"recap": "x"})
    assert not ledger.reserve_usage(*lease, "verification", max_output_tokens=1)


# ---- T4: restore fencing (AC-49) ----------------------------------------------------------


def sealed(path, name):
    with closing(sqlite3.connect(path)) as raw:
        return raw.execute(
            "SELECT title, session_id, source, criteria, model, retired_at FROM study_review_items WHERE id=?",
            (name,),
        ).fetchone()


def upgrade_events(caplog):
    return [r for r in caplog.records if getattr(r, "event", None) == "study_review.upgrade"]


def test_the_upgrade_logs_the_copy_with_its_outcome_and_no_learner_text(tmp_path, caplog):
    path = legacy_store(tmp_path / "old.sqlite3", guidance=True)
    with caplog.at_level(logging.INFO, logger=study_review_ledger.logger.name):
        StudyReviewLedger(path)
    [event] = upgrade_events(caplog)
    [copy] = copies(path)
    assert (event.outcome, event.copy_path, event.bytes) == (
        "migrated",
        str(copy),
        copy.stat().st_size,
    )
    assert (event.from_version, event.to_version) == (2, 3)
    assert (event.guidance_rows, event.journal_mode) == (1, "wal")
    assert "Old title" not in caplog.text and "Private" not in caplog.text


def test_a_copy_left_by_a_failed_migration_is_still_logged(tmp_path, monkeypatch, caplog):
    path = legacy_store(tmp_path / "old.sqlite3")

    def refuse(self, kind):
        raise StudyReviewConflict("Incompatible study review store")

    monkeypatch.setattr(StudyReviewLedger, "_migrate", refuse)
    with caplog.at_level(logging.INFO, logger=study_review_ledger.logger.name):
        with pytest.raises(StudyReviewConflict):
            StudyReviewLedger(path)
    [copy] = copies(path)  # learner data the operator must be able to find and purge
    [event] = upgrade_events(caplog)
    assert (event.outcome, event.copy_path) == ("aborted", str(copy))
    assert pragma(path, "user_version") == 2


def test_a_stale_copy_under_a_frozen_clock_is_a_permanent_copy_failure(tmp_path, monkeypatch):
    path = legacy_store(tmp_path / "old.sqlite3")
    monkeypatch.setattr(study_review_ledger.time, "sleep", lambda _: None)
    clock = Clock()
    stamp = study_review_ledger.datetime.fromtimestamp(
        clock.now, study_review_ledger.timezone.utc
    ).strftime("%Y%m%dT%H%M%SZ")
    path.with_name(f"{path.name}.pre-v3-{stamp}").write_bytes(b"stale")
    with pytest.raises(StudyReviewUnavailable) as failed:
        StudyReviewLedger(path, clock=clock)
    assert failed.value.reason == "upgrade_copy_failed"  # not the transient store_busy
    assert pragma(path, "user_version") == 2


def counts(path, table, **where):
    clause = " AND ".join(f"{key}=?" for key in where) or "1"
    with closing(sqlite3.connect(path)) as raw:
        return raw.execute(
            f"SELECT count(*) FROM {table} WHERE {clause}", tuple(where.values())
        ).fetchone()[0]


V2_CLAIM = """SELECT i.id FROM study_review_items AS i
   JOIN study_review_revisions AS r ON r.id=i.id AND r.revision=i.latest_revision
   WHERE i.expires_at>? AND i.retired_at IS NULL AND r.retired_at IS NULL AND r.attempts<3
   AND (r.status='queued' OR (r.status='working' AND r.lease_expires_at<=?))"""


def test_fence_restored_copy_cancels_open_work_scrubs_retired_and_erases_absent_owners(tmp_path):
    """AC-49."""
    path = legacy_store(
        tmp_path / "live.sqlite3", items=("kept", "queued-then-cancelled", "erased"), guidance=False
    )
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("UPDATE study_review_items SET owner_id='erased-owner' WHERE id='erased'")
        raw.execute(
            "UPDATE study_review_revisions SET status='ready', phase='verified', result=? WHERE id='kept'",
            (RESULT_JSON,),
        )
        raw.execute(
            "INSERT INTO study_review_receipts VALUES ('erased-owner','','cmd','f','erased',1,'admit',90)"
        )
        raw.commit()
    clock = Clock()
    ledger = StudyReviewLedger(path, clock=clock)  # upgrade; writes the pre-upgrade copy
    [copy] = copies(path)

    # After the upgrade: the learner cancels one review, an account is erased, a new review arrives.
    cancelled = ledger.action(*SCOPE, "queued-then-cancelled", 1, "cancel")
    assert cancelled["status"] == "cancelled"
    with closing(sqlite3.connect(path)) as raw:
        for table in ("study_review_receipts", "study_review_revisions", "study_review_items"):
            key = "id" if table != "study_review_receipts" else "id"
            raw.execute(f"DELETE FROM {table} WHERE {key}='erased'")
        raw.commit()
    fresh = admit(ledger, "after-upgrade", title="Created after the upgrade")

    summary = ledger.fence_restored_copy(copy)
    assert summary == {"cancelled": 1, "retired": 0, "erased_owners": 1, "erased_reviews": 1}

    with closing(sqlite3.connect(copy)) as raw:
        assert raw.execute(
            "SELECT id, status, reason, lease_id FROM study_review_revisions ORDER BY id"
        ).fetchall() == [
            ("kept", "ready", "", None),
            ("queued-then-cancelled", "cancelled", "rollback_fenced", None),
        ]
        assert (
            raw.execute("SELECT id FROM study_review_items WHERE id=?", (fresh["id"],)).fetchone()
            is None
        )
        assert raw.execute("SELECT count(*) FROM study_review_receipts").fetchone() == (0,)
        assert raw.execute("PRAGMA foreign_key_check").fetchall() == []
        assert raw.execute("PRAGMA user_version").fetchone() == (2,)
        assert raw.execute(V2_CLAIM, (clock.now, clock.now)).fetchall() == []
    assert counts(copy, "study_review_items", owner_id="erased-owner") == 0


def test_fence_restored_copy_ends_open_attempts_and_scrubs_reviews_retired_in_v3(tmp_path):
    path = legacy_store(tmp_path / "live.sqlite3", items=("old", "live"))
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("UPDATE study_review_items SET expires_at=2000 WHERE id='old'")
        raw.execute("INSERT INTO study_review_attempts VALUES ('lease-a','live',1,95,99999,NULL)")
        raw.execute(
            """UPDATE study_review_revisions SET status='working', lease_id='lease-a',
               lease_expires_at=99999, draft='{"d":1}', note='private note' WHERE id='live'"""
        )
        raw.commit()
    clock = Clock()
    ledger = StudyReviewLedger(path, clock=clock)
    [copy] = copies(path)
    clock.now = 2500
    assert ledger.retire_expired() >= 1  # 'old' is retired in the live store

    summary = ledger.fence_restored_copy(copy)
    assert summary == {"cancelled": 2, "retired": 1, "erased_owners": 0, "erased_reviews": 0}
    assert sealed(copy, "old") == ("", "", "{}", "[]", "{}", 2500)
    assert sealed(copy, "live")[0] == "Old title"  # live review content is untouched
    with closing(sqlite3.connect(copy)) as raw:
        assert raw.execute(
            "SELECT status, reason, draft, result, note, retired_at FROM study_review_revisions WHERE id='old'"
        ).fetchone() == ("cancelled", "", None, None, "", 2500)
        assert raw.execute(
            "SELECT status, reason, lease_id, lease_expires_at, draft FROM study_review_revisions WHERE id='live'"
        ).fetchone() == ("cancelled", "rollback_fenced", None, None, '{"d":1}')
        assert raw.execute("SELECT ended_at FROM study_review_attempts").fetchall() == [(2500,)]
        assert raw.execute("PRAGMA foreign_key_check").fetchall() == []


def test_fence_restored_copy_scrubs_a_review_that_is_absent_from_the_live_store(tmp_path):
    path = legacy_store(tmp_path / "live.sqlite3", items=("alpha", "gone"), guidance=True)
    ledger = StudyReviewLedger(path)
    [copy] = copies(path)
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("DELETE FROM study_review_revisions WHERE id='gone'")
        raw.execute("DELETE FROM study_review_items WHERE id='gone'")
        raw.commit()
    # The owner still has another review in the live store, so only the review is scrubbed.
    summary = ledger.fence_restored_copy(copy)
    assert summary["retired"] == 1 and summary["erased_owners"] == 0
    assert sealed(copy, "gone")[0] == "" and sealed(copy, "gone")[5] is not None
    assert sealed(copy, "alpha")[0] == "Old title"


def test_fence_restored_copy_also_erases_owners_named_by_the_caller(tmp_path):
    path = legacy_store(tmp_path / "live.sqlite3", items=("kept",))
    ledger = StudyReviewLedger(path)
    [copy] = copies(path)
    summary = ledger.fence_restored_copy(copy, erased_owners={OWNER})
    assert summary["erased_owners"] == 1 and summary["erased_reviews"] == 1
    assert counts(copy, "study_review_items") == 0
    assert counts(copy, "study_review_revisions") == 0


def test_fence_restored_copy_refuses_a_live_store_that_holds_no_reviews(tmp_path):
    """A misdirected or empty home must not erase the only pre-upgrade copy."""
    path = legacy_store(tmp_path / "live.sqlite3", items=("a", "b"))
    StudyReviewLedger(path)
    [copy] = copies(path)
    elsewhere = StudyReviewLedger(tmp_path / "elsewhere.sqlite3")
    before = copy.read_bytes()
    with pytest.raises(StudyReviewConflict, match="holds no reviews"):
        elsewhere.fence_restored_copy(copy)
    with pytest.raises(StudyReviewConflict, match="holds no reviews"):
        elsewhere.fence_restored_copy(copy, erased_owners={OWNER})
    assert copy.read_bytes() == before
    assert counts(copy, "study_review_items") == 2


def test_fence_restored_copy_refuses_when_too_many_owners_are_only_absent(tmp_path):
    owners = [f"owner-{n}" for n in range(5)]
    path = legacy_store(tmp_path / "live.sqlite3", items=tuple(owners))
    with closing(sqlite3.connect(path)) as raw:
        for name in owners:
            raw.execute("UPDATE study_review_items SET owner_id=? WHERE id=?", (name, name))
        raw.commit()
    ledger = StudyReviewLedger(path)
    [copy] = copies(path)
    with closing(sqlite3.connect(path)) as raw:  # three accounts vanish from the live store
        for name in owners[:3]:
            raw.execute(f"DELETE FROM study_review_revisions WHERE id='{name}'")
            raw.execute(f"DELETE FROM study_review_items WHERE id='{name}'")
        raw.commit()
    before = copy.read_bytes()
    with pytest.raises(StudyReviewConflict, match="absent from the live store"):
        ledger.fence_restored_copy(copy)
    assert copy.read_bytes() == before
    # Owners the caller names are exempt; two absent owners are within the allowance.
    summary = ledger.fence_restored_copy(copy, erased_owners=set(owners[:2]))
    assert summary["erased_owners"] == 3 and summary["erased_reviews"] == 3
    assert counts(copy, "study_review_items") == 2


def test_fence_restored_copy_refuses_anything_but_a_stopped_study_review_copy(tmp_path):
    path = legacy_store(tmp_path / "live.sqlite3")
    ledger = StudyReviewLedger(path)
    with pytest.raises(StudyReviewConflict):
        ledger.fence_restored_copy(path)  # the live file itself
    with pytest.raises(StudyReviewConflict):
        ledger.fence_restored_copy(tmp_path / "missing.sqlite3")
    v3_copy = tmp_path / "v3-copy.sqlite3"
    StudyReviewLedger(v3_copy)
    assert ledger.fence_restored_copy(v3_copy)["cancelled"] == 0  # a v3 cold backup (T18)
    odd = tmp_path / "odd.sqlite3"
    altered_v2(odd)
    with pytest.raises(StudyReviewConflict):
        ledger.fence_restored_copy(odd)
    [copy] = copies(path)
    wal = Path(str(copy) + "-wal")
    wal.write_bytes(b"x")
    with pytest.raises(StudyReviewConflict):
        ledger.fence_restored_copy(copy)
    wal.unlink()
    assert ledger.fence_restored_copy(copy)["cancelled"] == 1
    link = tmp_path / "link.sqlite3"
    create_test_link(link, copy)
    with pytest.raises(StudyReviewConflict):
        ledger.fence_restored_copy(link)


def test_fence_restored_copy_is_idempotent(tmp_path):
    path = legacy_store(tmp_path / "live.sqlite3", items=("alpha", "beta"))
    ledger = StudyReviewLedger(path)
    [copy] = copies(path)
    assert ledger.fence_restored_copy(copy)["cancelled"] == 2
    assert ledger.fence_restored_copy(copy) == {
        "cancelled": 0,
        "retired": 0,
        "erased_owners": 0,
        "erased_reviews": 0,
    }


# -- T18: purge_copy and the v3 fence (OD-5, AC-66, ledger part) -------------------------------


OWNED_V3_TABLES = (
    "study_review_items",
    "study_review_revisions",
    "study_review_attempts",
    "study_review_usage",
    "study_review_receipts",
    "study_review_guidance",
    "study_review_check_outcomes",
    "study_review_notices",
    "study_review_shadow_notices",
    "study_review_erasure_candidates",
)


def seed_v3_rows(path, owner, review):
    """One row of every owner-bearing v3 table for `owner`, tied to its review `review`."""
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("PRAGMA foreign_keys=ON")
        raw.execute(
            "INSERT INTO study_review_check_outcomes (id, revision, owner_id, workspace_id, "
            "native_owner, native_request_id, entry_id, entry_version, state, pending_answer, "
            "self_report, rating, origin_json, delay_seconds, created_at, retain_until) "
            "VALUES (?,1,?,'','practice',?,1,0,'pending',?,0,'good','{}',43200,100,200)",
            (review, owner, (review * 32)[:32], f"secret answer of {owner}"),
        )
        raw.execute(
            "INSERT INTO study_review_notices (notice_id, id, revision, kind, owner_id, "
            "workspace_id, due_at, window_json, state, created_at) "
            "VALUES (?,?,1,'check_due',?,'',500,'{}','pending',100)",
            ((review * 32)[:32], review, owner),
        )
        raw.execute(
            "INSERT INTO study_review_shadow_notices (id, revision, owner_id, workspace_id, "
            "due_at, window_json, state) VALUES (?,1,?,'',500,'{}','waiting')",
            (review, owner),
        )
        raw.execute(
            "INSERT OR REPLACE INTO study_review_erasure_candidates VALUES (?,10)", (owner,)
        )
        raw.commit()


def two_owner_v3(tmp_path, name="live.sqlite3"):
    """A v3 store with two owners, each holding a review, a receipt and every v3 table."""
    clock = Clock()
    ledger = StudyReviewLedger(tmp_path / name, clock=clock)
    first, second = "owner-a", "owner-b"
    ids = {}
    for owner in (first, second):
        record = admit(ledger, f"cmd-{owner}", scope=(owner, ""), title=f"Title of {owner}")
        ids[owner] = record["id"]
        seed_v3_rows(ledger.path, owner, record["id"])
    return ledger, ids, first, second, clock


def owner_rows(path):
    with closing(sqlite3.connect(path)) as raw:
        return {
            table: raw.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            for table in OWNED_V3_TABLES
        }


def shape_of(path):
    with closing(sqlite3.connect(path)) as raw:
        return (
            raw.execute("PRAGMA application_id").fetchone()[0],
            raw.execute("PRAGMA user_version").fetchone()[0],
            raw.execute("PRAGMA journal_mode").fetchone()[0],
            sorted(
                row[0] for row in raw.execute("SELECT sql FROM sqlite_schema WHERE sql IS NOT NULL")
            ),
        )


def cold_cut(ledger, target):
    """A cold backup of a v3 store (sqlite backup, as the runbook takes it)."""
    with closing(sqlite3.connect(ledger.path)) as origin, closing(sqlite3.connect(target)) as cold:
        origin.backup(cold)
    return target


def test_purge_copy_removes_every_row_of_the_named_account_from_a_v3_cold_backup(tmp_path):
    ledger, ids, first, second, _ = two_owner_v3(tmp_path)
    cold = cold_cut(ledger, tmp_path / "cold.sqlite3")
    before = shape_of(cold)
    rows = owner_rows(cold)
    owned = {
        t: c
        for t, c in rows.items()
        if t not in {"study_review_usage", "study_review_attempts", "study_review_guidance"}
    }
    assert set(owned.values()) == {2}

    result = StudyReviewLedger.purge_copy(cold, [first])

    assert result["schema"] == "v3" and result["accounts"] == 1
    assert shape_of(cold) == before  # application_id, user_version, schema text, journal mode
    after = owner_rows(cold)
    assert {after[table] for table in owned} == {1}
    with closing(sqlite3.connect(cold)) as raw:
        for table, column in (
            ("study_review_items", "owner_id"),
            ("study_review_receipts", "owner_id"),
            ("study_review_check_outcomes", "owner_id"),
            ("study_review_notices", "owner_id"),
            ("study_review_shadow_notices", "owner_id"),
            ("study_review_erasure_candidates", "owner_id"),
        ):
            assert raw.execute(
                f"SELECT count(*) FROM {table} WHERE {column}=?", (first,)
            ).fetchone() == (0,)
        assert raw.execute("SELECT count(*) FROM study_review_guidance").fetchone()[0] <= 1
        assert raw.execute("PRAGMA foreign_key_check").fetchall() == []
        assert raw.execute("SELECT owner_id FROM study_review_items").fetchall() == [(second,)]
    raw_bytes = cold.read_bytes()
    for secret in (b"Title of owner-a", b"secret answer of owner-a", first.encode()):
        assert secret not in raw_bytes  # secure_delete and the checkpoint leave no frame behind
    assert not Path(str(cold) + "-wal").exists()  # the WAL was folded in
    assert StudyReviewLedger.purge_copy(cold, [first])["rows"] == 0  # idempotent


@pytest.mark.parametrize("version", [1, 2])
def test_purge_copy_never_opens_a_legacy_copy_through_the_migrating_ledger(
    tmp_path, monkeypatch, version
):
    """A v1/v2 copy keeps its version and schema, and no `.pre-v3-*` copy appears."""
    path = legacy_store(tmp_path / "copy.sqlite3", version=version, items=("a", "b"))
    with closing(sqlite3.connect(path)) as raw:
        raw.execute("UPDATE study_review_items SET owner_id='other' WHERE id='b'")
        raw.execute(
            "INSERT INTO study_review_receipts VALUES ('owner-adult','','c','f','a',1,'admit',90)"
        )
        raw.commit()
    before = shape_of(path)
    listing = sorted(os.listdir(tmp_path))

    def forbidden(*args, **kwargs):
        raise AssertionError("purge must not construct or open a StudyReviewLedger")

    monkeypatch.setattr(StudyReviewLedger, "__init__", forbidden)
    monkeypatch.setattr(StudyReviewLedger, "_open_store", forbidden)
    result = StudyReviewLedger.purge_copy(path, [OWNER])

    assert result["schema"] == f"v{version}" and result["accounts"] == 1
    assert shape_of(path) == before
    assert pragma(path, "user_version") == version
    assert sorted(os.listdir(tmp_path)) == listing  # no other copy, no sidecar
    assert counts(path, "study_review_items") == 1
    assert counts(path, "study_review_items", owner_id=OWNER) == 0
    assert counts(path, "study_review_receipts") == 0
    assert counts(path, "study_review_revisions") == 1


def test_purge_copy_refuses_what_is_not_a_stopped_recognised_copy_and_changes_nothing(tmp_path):
    path = legacy_store(tmp_path / "copy.sqlite3")
    before = path.read_bytes()
    for refused in (
        tmp_path / "missing.sqlite3",
        tmp_path / "blank.sqlite3",
    ):
        if refused.name == "blank.sqlite3":
            refused.write_bytes(b"")
        with pytest.raises(StudyReviewConflict):
            StudyReviewLedger.purge_copy(refused, [OWNER])
    odd = tmp_path / "odd.sqlite3"
    altered_v2(odd)
    odd_bytes = odd.read_bytes()
    with pytest.raises(StudyReviewConflict):
        StudyReviewLedger.purge_copy(odd, [OWNER])
    assert odd.read_bytes() == odd_bytes
    for suffix in ("-wal", "-journal"):
        hot = Path(str(path) + suffix)
        hot.write_bytes(b"x")
        with pytest.raises(StudyReviewConflict, match="not stopped"):
            StudyReviewLedger.purge_copy(path, [OWNER])
        hot.unlink()
    for bad in ([], [""], [None]):
        with pytest.raises((ValueError, TypeError)):
            StudyReviewLedger.purge_copy(path, bad)
    assert path.read_bytes() == before
    assert counts(path, "study_review_items", owner_id=OWNER) == 1
    link = tmp_path / "link.sqlite3"
    create_test_link(link, path)
    with pytest.raises(StudyReviewConflict):
        StudyReviewLedger.purge_copy(link, [OWNER])


def test_purge_copy_is_all_or_nothing_when_the_copy_breaks_foreign_keys(tmp_path):
    ledger, ids, first, second, _ = two_owner_v3(tmp_path)
    cold = cold_cut(ledger, tmp_path / "cold.sqlite3")
    with closing(sqlite3.connect(cold)) as raw:
        raw.execute("PRAGMA foreign_keys=OFF")
        # An attempt of the other owner's review that points at a missing revision.
        raw.execute(
            "INSERT INTO study_review_attempts (lease_id, id, revision, started_at, expires_at) "
            "VALUES ('orphan', ?, 9, 1, 2)",
            (ids[second],),
        )
        raw.commit()
    before = owner_rows(cold)
    with pytest.raises(StudyReviewConflict):
        StudyReviewLedger.purge_copy(cold, [first])
    assert owner_rows(cold) == before  # rolled back as a whole


def test_the_readonly_inspectors_neither_migrate_nor_create_a_sidecar_or_a_copy(tmp_path):
    path = legacy_store(tmp_path / "live.sqlite3", items=("a",))
    before = path.read_bytes()
    listing = sorted(os.listdir(tmp_path))
    assert StudyReviewLedger.inspect_copy(path) == ("v2", {OWNER})
    assert StudyReviewLedger.live_owners(path) == {OWNER}
    assert StudyReviewLedger.read_live_holdings(path, 2000) == {"a": (OWNER, False)}
    assert path.read_bytes() == before and sorted(os.listdir(tmp_path)) == listing
    # Missing, blank and review-less stores prove nothing about an erasure.
    empty = StudyReviewLedger(tmp_path / "empty.sqlite3").path
    for unusable in (tmp_path / "missing.sqlite3", empty):
        assert StudyReviewLedger.live_owners(unusable) is None
        assert StudyReviewLedger.read_live_holdings(unusable, 2000) is None
    with pytest.raises(StudyReviewConflict):
        StudyReviewLedger.inspect_copy(empty.with_name("elsewhere"))  # a missing file is refused


def test_fence_copy_v3_cancels_scrubs_and_erases_across_every_v3_table(tmp_path):
    ledger, ids, first, second, clock = two_owner_v3(tmp_path)
    run = ledger.claim({(second, "")})
    assert run is not None  # owner-b has a working revision and an open attempt
    cold = cold_cut(ledger, tmp_path / "cold.sqlite3")
    live = StudyReviewLedger.read_live_holdings(ledger.path, clock.now)
    assert live is not None and set(live) == set(ids.values())
    # The live store retires owner-b's review after the cut; owner-a is erased there entirely.
    with closing(sqlite3.connect(ledger.path)) as raw:
        raw.execute("PRAGMA foreign_keys=OFF")
        raw.execute("UPDATE study_review_items SET expires_at=1001 WHERE owner_id=?", (second,))
        raw.commit()
    clock.now = 5000
    ledger.erase_account(first)
    live = StudyReviewLedger.read_live_holdings(ledger.path, clock.now)
    assert live == {ids[second]: (second, True)}

    summary = StudyReviewLedger.fence_copy(cold, live=live, now=clock.now, live_path=ledger.path)

    assert summary == {"cancelled": 1, "retired": 1, "erased_owners": 1, "erased_reviews": 1}
    with closing(sqlite3.connect(cold)) as raw:
        for table in (
            "study_review_check_outcomes",
            "study_review_notices",
            "study_review_shadow_notices",
            "study_review_erasure_candidates",
        ):
            assert raw.execute(
                f"SELECT count(*) FROM {table} WHERE owner_id=?", (first,)
            ).fetchone() == (0,)
        # owner-b's retired review keeps no content, guidance or notices, and its work is fenced.
        assert raw.execute(
            "SELECT title, session_id, source, retired_at FROM study_review_items WHERE owner_id=?",
            (second,),
        ).fetchone() == ("", "", "{}", 5000)
        assert raw.execute(
            "SELECT status, reason FROM study_review_revisions WHERE id=?", (ids[second],)
        ).fetchone() == ("cancelled", "")  # retired in the live store: scrubbed, reason included
        assert raw.execute(
            "SELECT ended_at, close_basis FROM study_review_attempts"
        ).fetchall() == [(5000, "fenced")]
        assert raw.execute("SELECT count(*) FROM study_review_notices").fetchone() == (0,)
        assert raw.execute("SELECT count(*) FROM study_review_shadow_notices").fetchone() == (0,)
        assert raw.execute("PRAGMA foreign_key_check").fetchall() == []
    assert StudyReviewLedger.fence_copy(cold, live=live, now=clock.now)["cancelled"] == 0


def test_fence_copy_without_a_live_store_erases_only_the_named_owners(tmp_path):
    """A cold restore after loss: no live reviews are known, so only the operator's named
    owners are erased, the absent-owner guard does not apply and live absence erases nothing."""
    ledger, ids, first, second, clock = two_owner_v3(tmp_path)
    cold = cold_cut(ledger, tmp_path / "cold.sqlite3")
    summary = StudyReviewLedger.fence_copy(cold, live=None, erased_owners={first}, now=clock.now)
    assert summary["erased_owners"] == 1 and summary["erased_reviews"] == 1
    assert counts(cold, "study_review_items", owner_id=first) == 0
    assert counts(cold, "study_review_items", owner_id=second) == 1
    assert sealed(cold, ids[second])[0] == "Title of owner-b"  # not scrubbed for being absent
    # `require_live` is the guard the in-process method uses for an empty or misdirected store.
    other = cold_cut(ledger, tmp_path / "cold-2.sqlite3")
    before = other.read_bytes()
    with pytest.raises(StudyReviewConflict, match="holds no reviews"):
        StudyReviewLedger.fence_copy(other, live=None, now=clock.now, require_live=True)
    assert other.read_bytes() == before


def test_a_fence_of_a_purged_copy_keeps_the_erasure_and_the_other_accounts_data(tmp_path):
    ledger, ids, first, second, clock = two_owner_v3(tmp_path)
    cold = cold_cut(ledger, tmp_path / "cold.sqlite3")
    StudyReviewLedger.purge_copy(cold, [first])
    # Restoring the purged copy on the same code: the loop sees nobody of the erased account.
    live = StudyReviewLedger.read_live_holdings(ledger.path, clock.now)
    StudyReviewLedger.fence_copy(cold, live=live, erased_owners=(), now=clock.now)
    restored = StudyReviewLedger(cold, clock=clock)
    assert first not in restored.known_owners()
    assert restored.claim({(first, "")}) is None
    assert restored.claim({(second, "")}) is None  # its queued work was fenced, never re-run
