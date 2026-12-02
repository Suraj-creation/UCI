from contextlib import contextmanager, nullcontext
import json
from types import SimpleNamespace

import pytest

from deeptutor.api.routers import study_reviews
from deeptutor.app.study_review import (
    STUDY_BRIEF_CRITERIA,
    STUDY_BRIEF_TITLE,
    StudyReviewService,
    _Pilot,
    routine_practice_pin,
)
from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger


def _resolve(coroutine):
    with pytest.raises(StopIteration) as done:
        try:
            coroutine.send(None)
        finally:
            coroutine.close()
    return done.value.value


def test_brief_mode_defaults_off_independently_of_routines():
    field = _Pilot.model_fields.get("brief_enabled")
    assert field is not None and field.default is False


def test_brief_routes_are_private_explicit_entry_points():
    paths = [
        (method, route.path)
        for route in study_reviews.router.routes
        for method in route.methods
        if "brief" in route.path
    ]

    assert paths == [
        ("GET", "/api/study-reviews/briefs/availability"),
        ("POST", "/api/study-reviews/briefs/source"),
        ("POST", "/api/study-reviews/briefs"),
        ("POST", "/api/study-reviews/{review_id}/brief-answer"),
    ]


def test_first_brief_claim_releases_lease_to_wait_for_an_exact_focus():
    outcomes = []
    sources = []
    authorization = []

    async def pinned(record):
        sources.append(record["id"])
        return [{"id": 1, "text": "Pinned passage"}]

    async def provider(*args):
        pytest.fail("A brief without its saved answer must use no provider")

    def current(record):
        authorization.append(record["id"])
        return nullcontext()

    service = SimpleNamespace(
        _current=current,
        _pinned_source=pinned,
        _finish=lambda ledger, lease, trace, **result: outcomes.append((lease, result)),
        _complete=provider,
    )
    record = {
        "id": "brief",
        "revision": 2,
        "lease_id": "attempt",
        "draft": None,
        "note": "",
        "criteria": [],
        "source": {"kind": "practice", "work_kind": "study_brief"},
    }

    _resolve(StudyReviewService._work_body(service, record, object()))

    assert sources == ["brief"]
    assert authorization == ["brief", "brief"]
    assert outcomes == [
        (("brief", 2, "attempt"), {"state": "blocked", "reason": "brief_needs_focus"})
    ]


@pytest.mark.parametrize(
    ("check_status", "result_status"), [("met", "ready"), ("not_met", "partial")]
)
def test_canonical_brief_waits_recovers_and_returns_verified_citations(
    tmp_path, check_status, result_status
):
    StudyReviewLedger(tmp_path / "study-reviews-v1.sqlite3")
    CanonicalStudyReviewLedger.activate(tmp_path, clock=lambda: 1000)
    ledger = CanonicalStudyReviewLedger.open_active(tmp_path, clock=lambda: 1000)
    model = {"profile_id": "p", "model_id": "m"}
    scope = ("owner", "class")
    member = SimpleNamespace(selection=lambda: model)
    profile = SimpleNamespace(
        active=lambda: True,
        member=lambda owner, workspace: member if (owner, workspace) == scope else None,
        brief_enabled=True,
        routine_mode="off",
    )

    @contextmanager
    def account(owner, workspace, *, write):
        assert (owner, workspace) == scope and write
        yield SimpleNamespace(archived=False)

    service = StudyReviewService(
        tmp_path,
        SimpleNamespace(study_review_ledger=lambda: ledger),
        SimpleNamespace(current_account=account),
        None,
        None,
        clock=lambda: 1000,
        age_refused=lambda owner: False,
    )
    service.profile = lambda: profile
    service.assert_model = lambda selection: None
    pin = {**routine_practice_pin(7), "digest": "a" * 64, "work_kind": "study_brief"}
    paragraph = "A source-grounded claim."
    uses = []

    async def source(workspace, selected):
        assert workspace == "class" and selected == pin
        return {
            "digest": pin["digest"],
            "source_label": "A selected question",
            "source_title": "Course notes",
            "messages": [{"id": 1, "text": paragraph}],
        }

    async def complete(record, payload, instructions, output_type):
        assert payload["focus"] == "Explain the key idea and why it matters."
        uses.append(instructions)
        if "draft" in payload:
            assert payload["draft"]["questions"] == []
            assert payload["draft"]["worked_example"] is None
            result = {
                "source_supported": True,
                "checks": [
                    {"index": 0, "status": "met", "detail": "Grounded."},
                    {"index": 1, "status": check_status, "detail": "Checked."},
                ],
            }
        else:
            result = {
                "recap": [{"text": paragraph, "citations": [{"message_id": 1, "quote": paragraph}]}]
            }
        return SimpleNamespace(
            content=json.dumps(result), usage={"output_tokens": 20}, finish_reason="stop"
        )

    service.learning_source = source
    service._complete = complete
    service._incarnation = ledger.start_incarnation()
    admitted = ledger.admit(
        *scope,
        "brief-command",
        pin,
        STUDY_BRIEF_TITLE,
        STUDY_BRIEF_CRITERIA,
        model,
        retention_seconds=7200,
    )
    key = (*scope, admitted["id"], admitted["revision"])
    first = ledger.claim({scope}, incarnation=service._incarnation)
    _resolve(service._work_body(first, ledger))

    waiting = ledger.get(*key)
    assert (waiting["status"], waiting["reason"], waiting["lease_id"]) == (
        "blocked",
        "brief_needs_focus",
        None,
    )
    assert not uses
    question = _resolve(service.project(waiting, detail=True))["brief"]
    assert question["focus"] is None
    receipt = ledger.answer_brief(*key, question["blocker_id"], "reply", "explain")
    assert receipt == ledger.brief_answer_receipt(*key, question["blocker_id"], "reply", "explain")
    assert receipt["revision"] == admitted["revision"]

    resumed = ledger.claim({scope}, incarnation=service._incarnation)
    _resolve(service._work_body(resumed, ledger))
    finished = ledger.get(*key)
    view = _resolve(service.project(finished, detail=True))

    assert len(uses) == 2
    assert view["status"] == result_status
    assert view["id"] == admitted["id"] and view["revision"] == admitted["revision"]
    assert view["brief"] == {**question, "focus": "explain"}
    assert view["result"]["recap"][0]["citations"] == [{"message_id": 1, "quote": paragraph}]
    exported = study_reviews._review_markdown(
        view["title"], view["revision"], view["result"], learning=True, brief=True
    )
    assert exported.startswith("# Study brief\n") and paragraph in exported
    assert "## Practice" not in exported

    withdrawn = service.project_record(
        {**finished, "title": "Former confidential question"},
        None,
        detail=True,
    )
    assert withdrawn["title"] == STUDY_BRIEF_TITLE
    assert "Former confidential question" not in repr(withdrawn)
    assert "brief" not in withdrawn and withdrawn["result"] is None
