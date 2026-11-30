"""Standing Practice work uses the canonical writer and one record per local slot."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.study_review_errors import StudyReviewConflict
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger

PIN = {"kind": "practice", "resource_id": "", "item_id": "7", "evidence_id": "", "digest": "a" * 64}


@pytest.fixture
def routine(tmp_path):
    now = [datetime(2026, 11, 30, 17, 59, tzinfo=UTC).timestamp()]
    StudyReviewLedger(tmp_path / "study-reviews-v1.sqlite3")
    CanonicalStudyReviewLedger.activate(tmp_path, clock=lambda: now[0])
    ledger = CanonicalStudyReviewLedger.open_active(tmp_path, clock=lambda: now[0])
    config = dict(
        pin=PIN,
        zone="UTC",
        minute_of_day=1080,
        grace_minutes=60,
        expires_at=now[0] + 86400 * 14,
        max_occurrences=3,
    )
    return ledger, now, config


def configure(ledger, config, command_id=None, expected=0):
    return ledger.configure_routine(
        "adult", "workspace", command_id or str(uuid4()), expected, config
    )


def tick(ledger, grant, *, pin=PIN, shadow=False):
    return ledger.admit_routine(
        "adult",
        "workspace",
        grant["revision"],
        pin=pin,
        title="Review question 7",
        criteria=["Use the pinned source"],
        model={"provider": "fixture"},
        retention_seconds=7200,
        shadow=shadow,
    )


def test_idempotent_grant_and_local_slot(routine):
    ledger, now, config = routine
    assert ledger.get_routine("adult", "workspace") is None
    command = str(uuid4())
    grant = configure(ledger, config, command)
    assert configure(ledger, config, command) == grant
    with pytest.raises(StudyReviewConflict):
        configure(ledger, {**config, "minute_of_day": 600}, command)
    assert ledger.get_routine("other", "workspace") is None
    assert tick(ledger, grant) is None
    now[0] += 60
    review = tick(ledger, grant)
    assert review["source"]["item_id"] == PIN["item_id"]
    assert ledger.routine_authorizes("adult", "workspace", review["source"])
    assert not ledger.routine_authorizes("other", "workspace", review["source"])
    assert tick(ledger, grant) is None
    reopened = CanonicalStudyReviewLedger.open_active(ledger.path.parent, clock=lambda: now[0])
    assert tick(reopened, grant) is None


def test_shadow_or_wrong_pin_cannot_publish_a_review(routine):
    ledger, now, config = routine
    grant = configure(ledger, config)
    now[0] += 60
    assert tick(ledger, grant, pin={**PIN, "digest": "b" * 64}) is None
    assert tick(ledger, grant, shadow=True) is None
    assert tick(ledger, grant) is None
    assert ledger.list("adult", "workspace") == []


def test_pause_keeps_original_authority_and_revoke_fences_it(routine):
    ledger, now, config = routine
    grant = configure(ledger, config)
    now[0] += 60
    review = tick(ledger, grant)
    paused = ledger.control_routine("adult", "workspace", str(uuid4()), grant["revision"], "pause")
    assert paused["state"] == "paused"
    assert ledger.routine_authorizes("adult", "workspace", review["source"])
    now[0] += 86400
    assert tick(ledger, paused) is None
    revoked = ledger.control_routine(
        "adult", "workspace", str(uuid4()), paused["revision"], "revoke"
    )
    assert revoked["state"] == "revoked"
    assert not ledger.routine_authorizes("adult", "workspace", review["source"])


def test_grant_only_owner_is_erased_with_historical_commands(routine):
    ledger, _, config = routine
    configure(ledger, config)
    assert ledger.known_owners() == ["adult"]
    assert ledger.routine_state_retained()
    counts = ledger.erase_account("adult")
    assert counts["routines"] == 1
    assert ledger.known_owners() == []
    assert ledger.get_routine("adult", "workspace") is None
    assert not ledger.routine_state_retained()
