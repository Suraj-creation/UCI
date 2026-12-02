from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from fastapi import HTTPException
import pytest

from deeptutor.api.routers import study_reviews
from deeptutor.app.study_review import (
    LEARNING_SOURCE_CRITERIA,
    PilotUnavailable,
    StudyReviewService,
    _Pilot,
)
from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger


def test_routine_mode_defaults_off():
    now = datetime.now(UTC)
    profile = _Pilot(
        version=1,
        enabled=True,
        starts_at=now - timedelta(days=1),
        ends_at=now + timedelta(days=1),
        retention_days=7,
        members=[],
    )

    assert profile.routine_mode == "off"


def test_routine_routes_precede_exact_review_detail():
    forms = {
        (method, route.path)
        for route in study_reviews.router.routes
        for method in route.methods
        if "/routine" in route.path
    }

    assert forms == {
        ("GET", "/api/study-reviews/routine"),
        ("PUT", "/api/study-reviews/routine"),
        ("POST", "/api/study-reviews/routine/source"),
        ("POST", "/api/study-reviews/routine/action"),
    }
    paths = [route.path for route in study_reviews.router.routes]
    assert paths.index("/api/study-reviews/routine") < paths.index("/api/study-reviews/{review_id}")


def _run_inline(coroutine):
    with pytest.raises(StopIteration) as done:
        try:
            coroutine.send(None)
        finally:
            coroutine.close()
    return done.value.value


def _profile(mode):
    member = SimpleNamespace(selection=lambda: {"profile_id": "p", "model_id": "m"})
    return SimpleNamespace(
        routine_mode=mode,
        retention_days=7,
        active=lambda: True,
        member=lambda owner, workspace: (
            member if (owner, workspace) == ("owner", "class") else None
        ),
    )


@contextmanager
def _account(owner, workspace, *, write):
    assert (owner, workspace, write) == ("owner", "class", True)
    yield SimpleNamespace(archived=False)


def test_routine_gate_denies_off_and_legacy_storage(tmp_path):
    canonical = CanonicalStudyReviewLedger(tmp_path / "canonical.sqlite3", "test")
    service = object.__new__(StudyReviewService)
    service.ledger = lambda: canonical
    with pytest.raises(PilotUnavailable):
        StudyReviewService.routine_ledger(service, _profile("off"))

    service.ledger = object
    with pytest.raises(PilotUnavailable):
        StudyReviewService.routine_ledger(service, _profile("enabled"))

    service.ledger = lambda: canonical
    assert StudyReviewService.routine_ledger(service, _profile("enabled")) is canonical


@pytest.mark.parametrize(
    ("mode", "due", "matching", "admitted", "shadow"),
    [
        ("enabled", True, True, True, False),
        ("shadow", True, True, True, True),
        ("off", True, True, False, False),
        ("enabled", False, True, False, False),
        ("enabled", True, False, False, False),
    ],
)
def test_routine_tick_rechecks_due_source_and_current_mode(
    monkeypatch, mode, due, matching, admitted, shadow
):
    async def inline(func, *args):
        return func(*args)

    pin = {"kind": "practice", "item_id": "7", "digest": "current"}
    seen = []

    async def source(workspace, candidate):
        assert (workspace, candidate) == ("class", pin)
        return {"digest": "current" if matching else "changed", "source_label": "A question"}

    owner_lock = object()
    ledger = SimpleNamespace(
        get_routine=lambda owner, workspace: {
            "revision": 3,
            "state": "active",
            "pin": pin,
            "expires_at": 2000,
        },
        admit_routine=lambda *args, **kwargs: seen.append((args, kwargs)),
    )
    service = SimpleNamespace(
        native_write_owner=lambda: owner_lock,
        access=SimpleNamespace(current_account=_account),
        profile=lambda: _profile(mode),
        learning_source=source,
        assert_model=lambda model: None,
        _age_refused=lambda owner: False,
        _clock=lambda: 1000,
        _routine_practice_due=lambda entry_id: entry_id == 7 and due,
    )
    monkeypatch.setattr("deeptutor.app.study_review.asyncio.to_thread", inline)

    _run_inline(StudyReviewService._evaluate_routine(service, ledger, "owner", "class"))

    if admitted:
        [(args, kwargs)] = seen
        assert args == ("owner", "class", 3)
        assert kwargs == {
            "pin": pin,
            "title": "Practice review",
            "criteria": LEARNING_SOURCE_CRITERIA,
            "model": {"profile_id": "p", "model_id": "m"},
            "retention_seconds": 7 * 86400,
            "shadow": shadow,
        }
    else:
        assert not seen


@pytest.mark.parametrize(
    ("mode", "granted", "admissible"),
    [
        ("enabled", True, True),
        ("enabled", False, False),
        ("shadow", True, False),
        ("off", True, False),
    ],
)
def test_routine_model_work_requires_enrolled_mode_and_current_grant(mode, granted, admissible):
    record = {
        "source": {"kind": "practice", "routine_id": "routine", "routine_authority": 3},
        "owner_id": "owner",
        "workspace_id": "class",
        "model": {"profile_id": "p", "model_id": "m"},
    }

    def authority(owner, workspace, source):
        assert (owner, workspace, source) == ("owner", "class", record["source"])
        return granted

    service = SimpleNamespace(
        profile=lambda: _profile(mode),
        access=SimpleNamespace(current_account=_account),
        routine_ledger=lambda profile: SimpleNamespace(routine_authorizes=authority),
        assert_model=lambda model: None,
        _age_refused=lambda owner: False,
    )

    if admissible:
        with StudyReviewService._current(service, record):
            pass
    else:
        with pytest.raises(PilotUnavailable), StudyReviewService._current(service, record):
            pytest.fail("Granted model access after the routine lost authority")


def _schedule_command():
    return study_reviews._RoutineConfigure(
        practice_entry_id=7,
        source_revision="a" * 64,
        command_id="b02ba229-a5bc-4135-8b1f-d0e0a3f09b33",
        expected_revision=0,
        zone="UTC",
        minute_of_day=1080,
        grace_minutes=15,
        max_occurrences=3,
        expires_at=2000.0,
    )


def _routine_actor(monkeypatch, service):
    @contextmanager
    def actor(request, payload, *, write):
        assert write
        proof = SimpleNamespace(principal_id="owner", workspace_id="class")
        yield service, proof, _profile("enabled"), None

    monkeypatch.setattr(study_reviews, "_actor", actor)


def test_configure_replays_receipt_after_source_withdrawal(monkeypatch):
    command = _schedule_command()
    saved = {"id": "routine", "revision": 1}

    def read_receipt(owner, workspace, command_id, expected_revision, config):
        assert (owner, workspace, command_id, expected_revision) == (
            "owner",
            "class",
            str(command.command_id),
            0,
        )
        assert config["pin"] == {
            "kind": "practice",
            "resource_id": "",
            "item_id": "7",
            "evidence_id": "",
            "digest": "a" * 64,
        }
        assert config["max_occurrences"] == 3
        return saved

    async def source(*args):
        pytest.fail("Reopened the Practice source for an already committed command")

    service = SimpleNamespace(
        routine_ledger=lambda profile: SimpleNamespace(routine_configuration_receipt=read_receipt),
        routine_source=source,
    )
    _routine_actor(monkeypatch, service)

    result = _run_inline(study_reviews.configure_routine(None, command, None))

    assert result == {"routine": saved}


def test_configure_rejects_changed_source_before_new_grant(monkeypatch):
    async def source(workspace, entry_id):
        assert (workspace, entry_id) == ("class", 7)
        return {
            "kind": "practice",
            "resource_id": "",
            "item_id": "7",
            "evidence_id": "",
            "digest": "b" * 64,
        }, {}

    ledger = SimpleNamespace(routine_configuration_receipt=lambda *args: None)
    service = SimpleNamespace(routine_ledger=lambda profile: ledger, routine_source=source)
    _routine_actor(monkeypatch, service)

    with pytest.raises(HTTPException) as refusal:
        _run_inline(study_reviews.configure_routine(None, _schedule_command(), None))

    assert refusal.value.status_code == 409


def test_routine_reopens_the_exact_review_from_a_content_free_pin():
    record = {
        "id": "review",
        "revision": 1,
        "workspace_id": "class",
        "title": "Review A question",
        "status": "ready",
        "phase": "finished",
        "reason": "",
        "created_at": 1000,
        "updated_at": 1100,
        "source": {
            "kind": "practice",
            "resource_id": "",
            "item_id": "7",
            "evidence_id": "",
            "digest": "a" * 64,
            "routine_id": "routine",
            "routine_authority": "current",
        },
        "result": {"recap": [], "questions": [], "worked_example": None, "checks": []},
    }
    source = {"source_title": "Course notes", "source_label": "A question"}

    view = object.__new__(StudyReviewService).project_record(record, source, detail=True)

    assert view["source_title"] == "Course notes"
    assert view["source_revision"] == "a" * 64
    assert view["revision"] == 1
    assert view["result"] == record["result"]

    withdrawn = object.__new__(StudyReviewService).project_record(record, None, detail=True)
    assert withdrawn["title"] == "Practice review"
    assert withdrawn["source_title"] == ""
    assert withdrawn["result"] is None
    assert "A question" not in repr(withdrawn)
