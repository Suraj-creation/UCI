"""The same scoped brief resumes only after an exact learner answer."""

from uuid import uuid4

import pytest

from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.study_review_errors import (
    StudyReviewConflict,
    StudyReviewNotFound,
)
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger


@pytest.fixture
def brief(tmp_path):
    StudyReviewLedger(tmp_path / "study-reviews-v1.sqlite3")
    CanonicalStudyReviewLedger.activate(tmp_path)
    ledger = CanonicalStudyReviewLedger.open_active(tmp_path)
    scope = ("adult", "workspace")
    saved = ledger.admit(
        *scope,
        str(uuid4()),
        {
            "kind": "practice",
            "item_id": "7",
            "resource_id": "",
            "evidence_id": "",
            "digest": "a" * 64,
            "work_kind": "study_brief",
        },
        "A source-linked brief",
        ["Ground every claim in the selected source"],
        {"provider": "fixture"},
        retention_seconds=7200,
    )
    active = ledger.claim({scope})
    assert active["id"] == saved["id"]
    assert ledger.finish(
        active["id"],
        active["revision"],
        active["lease_id"],
        state="blocked",
        reason="brief_needs_focus",
    )
    return ledger, scope, saved, active


def test_waiting_and_exact_answer_replay(brief):
    ledger, scope, saved, original_attempt = brief
    reopened = CanonicalStudyReviewLedger.open_active(ledger.path.parent)
    ident, revision = saved["id"], saved["revision"]
    assert reopened.claim({scope}) is None
    with pytest.raises(StudyReviewConflict):
        reopened.action(*scope, ident, revision, "retry")
    assert reopened.list(*scope, ready_only=True)[0]["id"] == ident

    blocker = reopened.brief_blocker_key(ident, revision)
    command = str(uuid4())
    with pytest.raises(StudyReviewConflict):
        reopened.answer_brief(*scope, ident, revision, str(uuid4()), command, "apply")
    receipt = reopened.answer_brief(*scope, ident, revision, blocker, command, "apply")
    assert receipt == {"id": ident, "revision": revision, "blocker_id": blocker, "focus": "apply"}
    assert reopened.answer_brief(*scope, ident, revision, blocker, command, "apply") == receipt
    assert (
        reopened.brief_answer_receipt(*scope, ident, revision, blocker, command, "apply") == receipt
    )
    with pytest.raises(StudyReviewConflict):
        reopened.answer_brief(*scope, ident, revision, blocker, command, "explain")
    resumed = reopened.claim({scope})
    assert (resumed["id"], resumed["revision"], resumed["note"]) == (ident, revision, "apply")
    assert resumed["lease_id"] != original_attempt["lease_id"]
    assert not reopened.finish(
        ident,
        revision,
        original_attempt["lease_id"],
        state="failed",
        reason="old worker",
    )


def test_wrong_workspace_and_cancelled_brief_cannot_resume(brief):
    ledger, scope, saved, _ = brief
    ident, revision = saved["id"], saved["revision"]
    blocker = ledger.brief_blocker_key(ident, revision)
    with pytest.raises(StudyReviewNotFound):
        ledger.answer_brief("adult", "other", ident, revision, blocker, str(uuid4()), "apply")
    ledger.action(*scope, ident, revision, "cancel")
    with pytest.raises(StudyReviewConflict):
        ledger.answer_brief(*scope, ident, revision, blocker, str(uuid4()), "apply")
    assert ledger.claim({scope}) is None
