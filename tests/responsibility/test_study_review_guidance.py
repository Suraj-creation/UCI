"""Exercise guided practice through the actual study review owner and API."""

import asyncio
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import sqlite3
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import study_reviews
from deeptutor.app.study_review import StudyReviewService
from deeptutor.app.study_review_source import resolve_study_review_source
from deeptutor.services.responsibility import study_review_ledger
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.workspace.context import WorkspaceScope, workspace_context

SCOPED_OWNER = ("adult", "biology")
GUARD_SECONDS = 12 * 60 * 60
CHOICES = {"profile_id": "authorized-pilot", "model_id": "authorized-model"}
RESULT = {
    "recap": [{"text": "Existing review content", "citations": []}],
    "worked_example": {"text": "Saved worked example", "citations": []},
    "checks": [],
    "questions": [
        {"question": f"Recall question {i}", "answer": f"Protected reference {i}", "citations": []}
        for i in range(1, 6)
    ],
}


def publish(ledger, result=RESULT):
    run = ledger.claim({SCOPED_OWNER})
    assert run is not None
    assert ledger.checkpoint(
        run["id"], run["revision"], run["lease_id"], phase="verifying", draft={"recap": "A draft"}
    )
    assert ledger.finish(run["id"], run["revision"], run["lease_id"], state="ready", result=result)
    return run


@pytest.fixture
def native(tmp_path, monkeypatch):
    now = datetime.now(timezone.utc)
    clock = SimpleNamespace(now=now.timestamp())
    ledger = StudyReviewLedger(tmp_path / "review.sqlite3", clock=lambda: clock.now)
    sessions = SQLiteSessionStore(tmp_path / "chat.sqlite3")

    class Access:
        @contextmanager
        def current(self, proof, *, write):
            with workspace_context(WorkspaceScope(proof.workspace_id, tmp_path, tmp_path)) as scope:
                yield scope

    service = StudyReviewService(
        tmp_path,
        SimpleNamespace(study_review_ledger=lambda: ledger),
        Access(),
        SimpleNamespace(get=lambda: sessions),
        None,
    )
    profile_path = tmp_path / "data/system/aven/study-review-pilot.json"
    profile_path.parent.mkdir(parents=True)

    def profile(*, hours=48, enabled=True):
        profile_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "enabled": enabled,
                    "starts_at": (now - timedelta(hours=1)).isoformat(),
                    "ends_at": (now + timedelta(hours=hours)).isoformat(),
                    "retention_days": 2,
                    "members": [
                        {
                            "account_id": owner,
                            "workspace_id": space,
                            "adult_confirmed": True,
                            **CHOICES,
                        }
                        for owner, space in (
                            SCOPED_OWNER,
                            ("neighbor", "biology"),
                            ("adult", "algebra"),
                        )
                    ],
                }
            ),
            encoding="utf-8",
        )

    profile()

    async def pin():
        with workspace_context(WorkspaceScope("biology", tmp_path, tmp_path)):
            session = await sessions.create_session(title="Source title with reference answer")
            sid = session["id"]
            message_id = await sessions.add_message(sid, "user", "The authorized source passage.")
            source = await resolve_study_review_source(
                sessions, "biology", sid, message_ids=[message_id]
            )
            return {
                key: source[key]
                for key in ("session_id", "source_title", "message_ids", "branch_id", "digest")
            }

    source = asyncio.run(pin())
    web = FastAPI()
    web.state.application_container = SimpleNamespace(study_reviews=service)
    web.include_router(study_reviews.router)
    web.dependency_overrides[study_reviews.require_auth] = lambda: None
    monkeypatch.setattr(
        study_reviews,
        "_capture",
        lambda request, _: SimpleNamespace(
            principal_id=request.headers.get("x-fixture-user", "adult"),
            workspace_id=request.headers.get("x-fixture-space", "biology"),
        ),
    )

    def admit(*, duration=2 * GUARD_SECONDS, result=RESULT):
        row = ledger.admit(
            *SCOPED_OWNER,
            "original",
            source,
            "Title holds Protected reference 5",
            ["Explain retrieval"],
            CHOICES,
            retention_seconds=duration,
        )
        publish(ledger, result)
        return row["id"]

    with TestClient(web) as client:
        yield SimpleNamespace(
            client=client,
            ledger=ledger,
            clock=clock,
            admit=admit,
            sessions=sessions,
            source=source,
            profile=profile,
        )


def guided(native, review_id, revision=1):
    path = f"/api/study-reviews/{review_id}/guided"
    response = native.client.get(path, params={"revision": revision})
    assert response.status_code == 200, response.text
    assert response.headers["Cache-Control"] == "private, no-store"
    return path, response.json()


def act(native, path, state, action, **changes):
    response = native.client.post(
        path,
        json={
            "revision": state["revision"],
            "version": state["version"],
            "action": action,
            **changes,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_guided_practice_holds_the_later_question_until_due_and_replays_once(native):
    review_id = native.admit()
    path, initial = guided(native, review_id)
    assert initial["version"] == 0
    assert initial["phase"] == "question"
    assert initial["position"] == 1 and initial["total"] == 3
    assert initial["question"] == "Recall question 1"
    assert initial["hint"] is initial["answer"] is initial["reference"] is None
    assert native.ledger.guided_status(*SCOPED_OWNER, review_id, 1) is None
    assert native.ledger.guided_targets(*SCOPED_OWNER) == []

    helped = act(native, path, initial, "help")
    assert helped["version"] == 1 and helped["used_help"]
    assert helped["hint"] == "Saved worked example"
    assert act(native, path, initial, "help") == helped
    assert (
        native.client.post(path, json={"revision": 1, "version": 0, "action": "reveal"}).status_code
        == 409
    )
    response = act(native, path, helped, "answer", answer="My private teach-back")
    assert response["phase"] == "comparison" and response["answer"] == "My private teach-back"
    assert response["reference"] == "Protected reference 1"
    assert (response["answered"], response["assisted"]) == (1, 1)
    next_question = act(native, path, response, "advance")
    assert next_question["question"] == "Recall question 2"
    assert next_question["answer"] is next_question["reference"] is next_question["hint"] is None
    revealed = act(native, path, next_question, "reveal")
    assert (
        revealed["phase"] == "comparison" and revealed["used_help"] and revealed["answer"] is None
    )
    assert (revealed["answered"], revealed["assisted"]) == (1, 2)
    third = act(native, path, revealed, "advance")
    scheduled = act(
        native, path, act(native, path, third, "answer", answer="Another answer"), "advance"
    )
    due = native.clock.now + GUARD_SECONDS
    assert scheduled["phase"] == "scheduled" and scheduled["due_at"] == due
    assert scheduled["question"] is None
    assert native.ledger.guided_targets(*SCOPED_OWNER) == []
    native.clock.now = due - 1
    check = {
        "revision": 1,
        "version": scheduled["version"],
        "action": "check",
        "answer": "A recall attempt",
    }
    assert native.client.post(path, json=check).status_code == 409
    native.clock.now = due
    _, ready = guided(native, review_id)
    assert ready["phase"] == "due"
    assert ready["version"] == scheduled["version"]
    assert ready["question"] == "Recall question 5"
    assert not ready["used_help"]
    for field in (
        "title",
        "source_title",
        "source_label",
        "source_href",
        "hint",
        "answer",
        "reference",
    ):
        assert ready[field] is None
    assert native.ledger.guided_status(*SCOPED_OWNER, review_id, 1) == {
        "phase": "due",
        "updated_at": due,
    }
    assert native.ledger.guided_targets(*SCOPED_OWNER) == [(review_id, 1)]
    assert native.ledger.guided_targets("neighbor", "biology") == []
    completed = act(native, path, ready, "check", answer=check["answer"])
    assert completed["phase"] == "checked" and completed["answer"] == check["answer"]
    assert completed["reference"] == "Protected reference 5" and not completed["used_help"]
    assert native.ledger.guided_targets(*SCOPED_OWNER) == []
    assert act(native, path, ready, "check", answer=check["answer"]) == completed
    assert (
        native.client.post(path, json={**check, "answer": "A different attempt"}).status_code == 409
    )
    assert native.ledger.get(*SCOPED_OWNER, review_id, 1)["result"] == RESULT


def test_revision_and_withdrawal_recheck_hold_for_guided_reads_and_writes(native):
    review_id = native.admit()
    path, first = guided(native, review_id)
    helped = act(native, path, first, "help")
    next_revision = native.ledger.action(*SCOPED_OWNER, review_id, 1, "request_changes")
    assert next_revision["revision"] == 2
    assert native.client.get(path + "?revision=2").status_code == 404
    publish(native.ledger)
    assert guided(native, review_id, 2)[1]["version"] == 0
    assert guided(native, review_id, 1)[1] == helped
    assert native.ledger.guided_targets(*SCOPED_OWNER) == [(review_id, 1)]
    for headers in ({"x-fixture-user": "neighbor"}, {"x-fixture-space": "algebra"}):
        assert native.client.get(path + "?revision=1", headers=headers).status_code == 404
        assert (
            native.client.post(
                path,
                headers=headers,
                json={
                    "revision": 1,
                    "version": helped["version"],
                    "action": "reveal",
                },
            ).status_code
            == 404
        )
    assert asyncio.run(native.sessions.soft_delete_session(native.source["session_id"]))
    for method, options in (
        ("GET", {"params": {"revision": 1}}),
        ("POST", {"json": {"revision": 1, "version": 0, "action": "help"}}),
    ):
        denied = native.client.request(method, path, **options)
        assert denied.status_code == 404
        assert "Protected" not in denied.text


@pytest.mark.parametrize("bound", ["retention", "pilot"])
def test_later_check_needs_time_in_the_current_pilot_and_retention(native, bound):
    if bound == "pilot":
        native.profile(hours=1)
    review_id = native.admit(
        duration=GUARD_SECONDS if bound == "retention" else 2 * GUARD_SECONDS,
        result={**RESULT, "questions": RESULT["questions"][:1]},
    )
    path, first = guided(native, review_id)
    final = act(native, path, act(native, path, first, "reveal"), "advance")
    assert final["phase"] == "finished"
    assert final["due_at"] is final["question"] is None
    assert native.ledger.guided_status(*SCOPED_OWNER, review_id, 1)["phase"] == "finished"


@pytest.mark.parametrize(
    ("method", "ledger_operation"), [("GET", "guided"), ("POST", "guided_action")]
)
def test_revocation_after_ledger_operation_hides_guided_response(
    native, monkeypatch, method, ledger_operation
):
    review_id = native.admit()
    path, initial = guided(native, review_id)
    helped = act(native, path, initial, "help")
    operation = getattr(native.ledger, ledger_operation)
    produced = []

    def revoke_after_operation(*args, **kwargs):
        guide = operation(*args, **kwargs)
        assert guide["hint"] == "Saved worked example"
        if method == "POST":
            assert guide["reference"] == "Protected reference 1"
        produced.append(guide)
        assert native.sessions._soft_delete_session_sync(native.source["session_id"])
        return guide

    monkeypatch.setattr(native.ledger, ledger_operation, revoke_after_operation)
    options = (
        {"params": {"revision": 1}}
        if method == "GET"
        else {"json": {"revision": 1, "version": helped["version"], "action": "reveal"}}
    )
    withdrawn = native.client.request(method, path, **options)
    assert len(produced) == 1
    assert withdrawn.status_code == 404, withdrawn.text
    assert withdrawn.headers["Cache-Control"] == "private, no-store"
    assert "Saved worked example" not in withdrawn.text
    assert "Protected reference" not in withdrawn.text


def test_guided_review_rechecks_expiry_after_source_resolution(native, monkeypatch):
    review_id = native.admit()
    path, _ = guided(native, review_id)
    resolve = StudyReviewService.projection_source

    async def expire_after_resolution(self, record):
        source = await resolve(self, record)
        native.clock.now = record["expires_at"]
        return source

    monkeypatch.setattr(StudyReviewService, "projection_source", expire_after_resolution)
    expired = native.client.get(path, params={"revision": 1})
    assert expired.status_code == 404, expired.text
    assert expired.headers["Cache-Control"] == "private, no-store"
    assert "Protected reference" not in expired.text


def test_one_question_can_repeat_and_inactive_pilot_is_read_only(native):
    review_id = native.admit(result={**RESULT, "questions": RESULT["questions"][:1]})
    path, first = guided(native, review_id)
    final = act(native, path, act(native, path, first, "reveal"), "advance")
    native.clock.now = final["due_at"]
    assert guided(native, review_id)[1]["question"] == first["question"]
    native.profile(enabled=False)
    _, read_only = guided(native, review_id)
    assert not read_only["can_write"]
    assert (
        native.client.post(
            path,
            json={
                "revision": 1,
                "version": read_only["version"],
                "action": "check",
                "answer": "A response",
            },
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "action,value", [("help", None), ("reveal", "extra"), ("answer", "  "), ("check", "x" * 3001)]
)
def test_guided_answer_shape_is_bounded_and_action_specific(native, action, value):
    path, state = guided(native, native.admit())
    assert (
        native.client.post(
            path,
            json={
                "revision": 1,
                "version": state["version"],
                "action": action,
                "answer": value,
            },
        ).status_code
        == 422
    )


def test_existing_v1_store_migrates_and_retires_guidance_with_the_review(tmp_path):
    path = tmp_path / "published-v1.sqlite3"
    clock = SimpleNamespace(now=100.0)
    with sqlite3.connect(path) as connection:
        for sql in study_review_ledger._SCHEMA:
            connection.execute(sql)
        connection.execute(f"PRAGMA application_id={study_review_ledger._APPLICATION_ID}")
        connection.execute("PRAGMA user_version=1")
        connection.execute(
            "INSERT INTO study_review_items VALUES (?,?,?,?,?,?,?,?,?,?,?,1)",
            (
                "old-review",
                *SCOPED_OWNER,
                "chat",
                "Old title",
                "{}",
                '["Keep evidence"]',
                "{}",
                90,
                100_000,
                None,
            ),
        )
        connection.execute(
            """INSERT INTO study_review_revisions
               (id,revision,created_at,updated_at,status,phase,result)
               VALUES ('old-review',1,90,95,'ready','verified',?)""",
            (json.dumps(RESULT),),
        )
    ledger = StudyReviewLedger(path, clock=lambda: clock.now)
    assert ledger.get(*SCOPED_OWNER, "old-review", 1)["title"] == "Old title"
    assert ledger.guided_status(*SCOPED_OWNER, "old-review", 1) is None
    ledger.guided_action(
        *SCOPED_OWNER,
        "old-review",
        1,
        0,
        "answer",
        answer="Retire my response",
        pilot_ends_at=90_000,
    )
    with sqlite3.connect(path) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
        assert connection.execute("SELECT count(*) FROM study_review_guidance").fetchone()[0] == 1
    clock.now = 100_000
    assert ledger.retire_expired() >= 1
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT count(*) FROM study_review_guidance").fetchone()[0] == 0
    assert ledger.guided_status(*SCOPED_OWNER, "old-review", 1) is None


# -- T5: binding, held-back question, self-assessment and command receipts (ledger level) --


def private_check(native, review_id):
    """Walk a private review to a due check at the ledger and return its version."""
    ledger, scope = native.ledger, SCOPED_OWNER
    state = ledger.guided(*scope, review_id, 1)
    for _ in range(3):
        state = ledger.guided_action(
            *scope, review_id, 1, state["version"], "reveal", pilot_ends_at=FAR
        )
        state = ledger.guided_action(
            *scope, review_id, 1, state["version"], "advance", pilot_ends_at=FAR
        )
    assert state["phase"] == "scheduled"
    native.clock.now = state["due_at"]
    return ledger.guided(*scope, review_id, 1)["version"]


FAR = 4_000_000_000.0


def test_held_back_hides_the_private_check_question_until_the_check_is_done(native):
    ledger, scope = native.ledger, SCOPED_OWNER
    review_id = native.admit()
    assert ledger.held_back(*scope, review_id, 1, "private") is True
    assert ledger.held_back(*scope, review_id, 1, "practice") is False  # nothing is held back
    version = private_check(native, review_id)
    assert ledger.held_back(*scope, review_id, 1, "private") is True
    checked = ledger.guided_action(
        *scope, review_id, 1, version, "check", answer="My recall", pilot_ends_at=FAR
    )
    assert checked["phase"] == "checked" and checked["reference"] == "Protected reference 5"
    assert checked["binding"] == "private" and checked["submitted_at"] == native.clock.now
    assert ledger.held_back(*scope, review_id, 1, "private") is False
    assert ledger.held_back("neighbor", "biology", review_id, 1, "private") is False


def test_retirement_scrubs_every_receipt_of_the_review_so_the_answer_cannot_be_derived(native):
    """B5 M1 / section 9.5: the row stays (the lookup tells a retired check apart), its
    fingerprint no longer depends on the learner's answer, and the command is no live receipt."""
    ledger, scope = native.ledger, SCOPED_OWNER
    review_id = native.admit()
    version = private_check(native, review_id)
    ledger.guided_action(
        *scope,
        review_id,
        1,
        version,
        "check",
        answer="C",
        pilot_ends_at=FAR,
        command_id="check-1",
    )

    def fingerprints():
        with sqlite3.connect(native.ledger.path) as connection:
            return connection.execute(
                "SELECT command_id, fingerprint FROM study_review_receipts ORDER BY command_id"
            ).fetchall()

    before = dict(fingerprints())
    guess = study_review_ledger._fingerprint(
        ["guided", "check", review_id, 1, version, "C", None, None, None, None, None]
    )
    assert guess in before.values()  # the unkeyed fingerprint is guessable while the review lives
    native.clock.now += 400 * 86400
    assert ledger.retire_expired() >= 1
    after = fingerprints()
    assert {name for name, _ in after} == set(before)  # the rows stay
    assert {value for _, value in after} == {"retired"}
    assert ledger.command(*scope, "check-1") is None
    seen = ledger.receipt(*scope, "check-1")
    assert seen and seen["action"].startswith("guided:") and "fingerprint" not in seen
    with pytest.raises(study_review_ledger.StudyReviewNotFound):  # a replayed admit: expired
        ledger.admit(
            *scope,
            "original",
            native.source,
            "Title holds Protected reference 5",
            ["Explain retrieval"],
            CHOICES,
            retention_seconds=2 * GUARD_SECONDS,
        )


def test_a_one_question_private_review_holds_nothing_back(native):
    other = native.admit(result={**RESULT, "questions": RESULT["questions"][:1]})
    assert native.ledger.held_back(*SCOPED_OWNER, other, 1, "private") is False  # Q16


def test_a_private_self_assessment_is_stored_once(native):
    ledger, scope = native.ledger, SCOPED_OWNER
    review_id = native.admit()
    version = private_check(native, review_id)
    checked = ledger.guided_action(
        *scope, review_id, 1, version, "check", answer="x", pilot_ends_at=FAR
    )
    assessed = ledger.guided_action(
        *scope,
        review_id,
        1,
        checked["version"],
        "self_assess",
        self_assessment="partly",
        pilot_ends_at=FAR,
    )
    assert assessed["self_assessment"] == "partly" and assessed["version"] == checked["version"] + 1
    with pytest.raises(study_review_ledger.StudyReviewConflict):
        ledger.guided_action(
            *scope,
            review_id,
            1,
            assessed["version"],
            "self_assess",
            self_assessment="got_it",
            pilot_ends_at=FAR,
        )
    assert ledger.guided(*scope, review_id, 1)["self_assessment"] == "partly"
    with pytest.raises(ValueError):
        ledger.guided_action(
            *scope,
            review_id,
            1,
            assessed["version"],
            "self_assess",
            self_assessment="perfect",
            pilot_ends_at=FAR,
        )


def test_self_assessment_needs_a_finished_private_check(native):
    ledger, scope = native.ledger, SCOPED_OWNER
    review_id = native.admit()
    version = private_check(native, review_id)
    with pytest.raises(study_review_ledger.StudyReviewConflict):
        ledger.guided_action(
            *scope,
            review_id,
            1,
            version,
            "self_assess",
            self_assessment="got_it",
            pilot_ends_at=FAR,
        )


def test_the_binding_is_fixed_when_the_row_is_created(native):
    ledger, scope = native.ledger, SCOPED_OWNER
    review_id = native.admit()
    prospective = ledger.guided(*scope, review_id, 1, "practice")
    assert (prospective["binding"], prospective["total"], prospective["version"]) == (
        "practice",
        3,
        0,
    )
    assert ledger.guided(*scope, review_id, 1)["binding"] == "private"
    started = ledger.guided_action(
        *scope, review_id, 1, 0, "reveal", pilot_ends_at=FAR, binding="practice"
    )
    assert started["binding"] == "practice"
    # A later call cannot rebind: the row decides.
    assert ledger.guided(*scope, review_id, 1, "private")["binding"] == "practice"
    advanced = ledger.guided_action(
        *scope, review_id, 1, started["version"], "advance", pilot_ends_at=FAR, binding="private"
    )
    assert advanced["binding"] == "practice" and advanced["position"] == 2


def test_a_practice_binding_uses_up_to_three_questions_and_no_generated_check():
    from deeptutor.services.responsibility.study_review_guidance import GuidedQuestions

    private = GuidedQuestions.for_binding(RESULT, "private")
    practice = GuidedQuestions.for_binding(RESULT, "practice")
    assert [q["question"] for q in private.practice] == [f"Recall question {i}" for i in (1, 2, 3)]
    assert private.check["question"] == "Recall question 5"
    assert [q["question"] for q in practice.practice] == [f"Recall question {i}" for i in (1, 2, 3)]
    assert practice.check is None
    single = {**RESULT, "questions": RESULT["questions"][:1]}
    assert len(GuidedQuestions.for_binding(single, "practice").practice) == 1
    assert GuidedQuestions.for_binding(single, "private").check["question"] == "Recall question 1"
    with pytest.raises(ValueError):
        GuidedQuestions.for_binding(RESULT, "other")


def test_private_check_rejects_fields_it_does_not_take(native):
    ledger, scope = native.ledger, SCOPED_OWNER
    review_id = native.admit()
    version = private_check(native, review_id)
    with pytest.raises(study_review_ledger.StudyReviewConflict):  # confidence is practice-only
        ledger.guided_action(
            *scope, review_id, 1, version, "check", answer="x", confidence=3, pilot_ends_at=FAR
        )
    for fields in ({"remind": True}, {"window": {"tz": "UTC", "start": 0, "end": 1440}}):
        with pytest.raises(ValueError):
            ledger.guided_action(
                *scope, review_id, 1, version, "check", answer="x", pilot_ends_at=FAR, **fields
            )
    with pytest.raises(ValueError):
        ledger.guided_action(*scope, review_id, 1, version, "rate", pilot_ends_at=FAR)
    assert ledger.guided(*scope, review_id, 1)["phase"] == "due"


def test_a_guided_command_id_replays_and_conflicts_on_a_changed_payload(native):
    ledger, scope = native.ledger, SCOPED_OWNER
    review_id = native.admit()
    first = ledger.guided_action(
        *scope, review_id, 1, 0, "help", pilot_ends_at=FAR, command_id="guided-1"
    )
    assert ledger.command(*scope, "guided-1")["action"] == "guided:help"
    replay = ledger.guided_action(
        *scope, review_id, 1, 0, "help", pilot_ends_at=FAR, command_id="guided-1"
    )
    assert replay == first
    ledger.guided_action(
        *scope, review_id, 1, first["version"], "answer", answer="later", pilot_ends_at=FAR
    )
    # Replay is of the receipt, not of the version: the current projection comes back.
    assert (
        ledger.guided_action(
            *scope, review_id, 1, 0, "help", pilot_ends_at=FAR, command_id="guided-1"
        )["phase"]
        == "comparison"
    )
    with pytest.raises(study_review_ledger.StudyReviewConflict):
        ledger.guided_action(
            *scope, review_id, 1, 0, "reveal", pilot_ends_at=FAR, command_id="guided-1"
        )


def test_the_projection_of_a_private_review_has_the_new_fields_at_their_defaults(native):
    review_id = native.admit()
    view = native.ledger.guided(*SCOPED_OWNER, review_id, 1)
    assert view["binding"] == "private" and view["outcome"] is None and view["notice"] is None
    assert view["needs_rating"] is False and view["remind"] is False and view["window"] is None
    assert view["scheduled_at"] is None and view["submitted_at"] is None
    assert view["self_assessment"] is None
