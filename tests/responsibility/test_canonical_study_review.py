"""S2.1 storage contract using stopped synthetic review homes."""

from contextlib import closing
import sqlite3

import pytest

from deeptutor.services.responsibility import ledger
from deeptutor.services.responsibility.owner import ResponsibilityOwner, _Lifetime
from deeptutor.services.responsibility.study_review_ledger import (
    StudyReviewConflict,
    StudyReviewLedger,
    StudyReviewUnavailable,
)
from deeptutor_cli import study_review_cmd as operator

SCOPE = ("adult-account", "learning-workspace")
PIN = {"kind": "chat", "session_id": "synthetic-session", "digest": "a" * 64}
MODEL = {"profile_id": "assigned-provider", "model_id": "assigned-model"}


def admit(store, *, title="Review a lesson", pin=PIN):
    return store.admit(
        *SCOPE,
        "original-command",
        pin,
        title,
        ["Use the pinned question"],
        MODEL,
        retention_seconds=7200,
    )


def test_activation_preserves_receipt_checkpoint_and_held_usage(tmp_path):
    legacy_path = tmp_path / "study-reviews-v1.sqlite3"
    legacy = StudyReviewLedger(legacy_path)
    original = admit(legacy)
    original_receipt = legacy.receipt(*SCOPE, "original-command")
    incarnation = legacy.start_incarnation()
    attempt = legacy.claim({SCOPE}, incarnation=incarnation)
    lease = (attempt["id"], attempt["revision"], attempt["lease_id"])
    assert legacy.checkpoint(*lease, phase="verifying", draft={"recap": "Saved draft"})
    assert legacy.reserve_usage_result(*lease, "verification") == "reserved"
    held = legacy.reserved_tokens_24h(SCOPE[0])

    receipt = ledger.CanonicalStudyReviewLedger.activate(tmp_path)
    canonical = ledger.CanonicalStudyReviewLedger.open_active(tmp_path)
    assert canonical.path.name == "responsibilities.sqlite3"
    assert canonical.receipt(*SCOPE, "original-command") == original_receipt
    assert admit(canonical)["id"] == original["id"]
    assert canonical.receipt("other-account", SCOPE[1], "original-command") is None
    with pytest.raises(StudyReviewConflict):
        admit(canonical, title="Changed payload")
    assert canonical.reserved_tokens_24h(SCOPE[0]) == held
    assert not canonical.finish(*lease, state="ready", result={"recap": "Fenced"})
    attempt = canonical.claim({SCOPE}, incarnation=canonical.start_incarnation())
    assert attempt["draft"] == {"recap": "Saved draft"}
    assert attempt["lease_id"] != lease[2]
    assert ledger.CanonicalStudyReviewLedger.activate(tmp_path) == receipt
    with pytest.raises(StudyReviewConflict):
        StudyReviewLedger(legacy_path)
    with pytest.raises(StudyReviewConflict):
        admit(legacy)


def test_interrupted_fold_keeps_legacy_as_only_writer_until_retry(tmp_path):
    legacy = StudyReviewLedger(tmp_path / "study-reviews-v1.sqlite3")
    original = admit(legacy)

    def interrupt():
        raise InterruptedError("cut before activation commit")

    with pytest.raises(InterruptedError):
        ledger.CanonicalStudyReviewLedger.activate(tmp_path, before_commit=interrupt)
    assert ledger.CanonicalStudyReviewLedger.open_active(tmp_path) is None
    assert admit(StudyReviewLedger(legacy.path))["id"] == original["id"]

    receipt = ledger.CanonicalStudyReviewLedger.activate(tmp_path)
    assert ledger.CanonicalStudyReviewLedger.activate(tmp_path) == receipt
    with closing(sqlite3.connect(tmp_path / "responsibilities.sqlite3")) as connection:
        assert connection.execute("SELECT count(*) FROM study_review_items").fetchone() == (1,)


def test_responsibilities_owner_opens_activated_review_store(tmp_path):
    directory = tmp_path / "data" / "system" / "aven"
    directory.mkdir(parents=True)
    legacy = StudyReviewLedger(directory / "study-reviews-v1.sqlite3")
    original = admit(legacy)
    ledger.CanonicalStudyReviewLedger.activate(directory)
    owner = ResponsibilityOwner(
        tmp_path,
        {"mode": "off", "profile": None},
        native_enabled=lambda: True,
        workers=1,
        reload=False,
        access=None,
    )
    canonical = owner.study_review_ledger()
    assert canonical.get(*SCOPE, original["id"], original["revision"]) == original
    with pytest.raises(StudyReviewUnavailable):
        admit(canonical)


@pytest.mark.parametrize("owner", ["responsibilities", "study-review"])
def test_activation_refuses_while_an_owner_is_running(tmp_path, owner):
    directory = tmp_path / "data" / "system" / "aven"
    directory.mkdir(parents=True)
    legacy = StudyReviewLedger(directory / "study-reviews-v1.sqlite3")
    original = admit(legacy)

    if owner == "responsibilities":
        lifetime = _Lifetime(directory)
        lifetime.acquire()
        try:
            with pytest.raises(StudyReviewConflict, match="owner_busy"):
                ledger.CanonicalStudyReviewLedger.activate(directory)
        finally:
            lifetime.release()
    else:
        with operator._store_lock(operator._home_paths(tmp_path)):
            with pytest.raises(StudyReviewConflict, match="owner_busy"):
                ledger.CanonicalStudyReviewLedger.activate(directory)

    assert ledger.CanonicalStudyReviewLedger.open_active(directory) is None
    assert admit(legacy)["id"] == original["id"]


def test_activation_requires_a_stopped_practice_member_for_a_retained_pin(tmp_path):
    legacy = StudyReviewLedger(tmp_path / "study-reviews-v1.sqlite3")
    pin = {"kind": "practice", "entry_id": 7, "digest": "a" * 64}
    original = admit(legacy, pin=pin)

    with pytest.raises(StudyReviewConflict, match="participant_unavailable"):
        ledger.CanonicalStudyReviewLedger.activate(tmp_path)

    assert not (tmp_path / "responsibilities.sqlite3").exists()
    assert admit(legacy, pin=pin)["id"] == original["id"]
