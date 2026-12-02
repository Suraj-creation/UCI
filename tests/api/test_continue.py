from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from fastapi import FastAPI, HTTPException, Response
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import continue_targets as targets
from deeptutor.api.routers.auth import require_auth
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.session.resume_places import ResumePlaces


def test_resume_places_keep_exact_revisions_and_latest_conversation_anchor(tmp_path):
    path = tmp_path / "places.sqlite3"
    places = ResumePlaces(path)
    places.keep("conversation", "chat-a", message_id=10, branch_id=15, now=100)
    places.keep("conversation", "chat-a", message_id=12, branch_id=15, now=101)
    places.keep("review", "review-a", revision=1, section="practice", now=102)
    places.keep("review", "review-a", revision=2, section="example", now=103)

    rows = ResumePlaces(path).recent(now=104)
    assert [(r.kind, r.revision, r.message_id, r.section) for r in rows] == [
        ("review", 2, None, "example"),
        ("review", 1, None, "practice"),
        ("conversation", 0, 12, None),
    ]
    assert ResumePlaces(tmp_path / "other" / "places.sqlite3").recent(now=104) == []
    assert places.recent(now=104 + 61 * 86400) == []


def test_first_use_and_live_saves_are_atomic(tmp_path):
    places = ResumePlaces(tmp_path / "places.sqlite3")

    def keep(index):
        places.recent()
        places.keep("conversation", f"conversation-{index}", message_id=index + 1)

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(keep, range(40)))
    assert len({row.object_id for row in places.recent()}) == 32


def test_signed_in_list_and_exact_branch_with_recovery(tmp_path, monkeypatch):
    places = ResumePlaces(tmp_path / "places.sqlite3")
    messages = {10, 12, 15}
    row = {
        "id": "chat-a",
        "title": "Cell biology",
        "updated_at": 1730000000,
        "message_count": 3,
        "last_message": "Never copy this into Continue",
        "status": "completed",
        "preferences": {"workspace_id": "biology"},
    }

    class Sessions:
        async def list_sessions(self, *, limit, workspace_id):
            assert limit > 3 and workspace_id == "biology"
            return [row]

        async def get_session(self, session_id):
            return row if session_id == "chat-a" else None

        async def get_message_path(self, session_id, leaf):
            assert session_id == "chat-a"
            if leaf not in messages:
                return []
            return [{"id": i, "role": "assistant"} for i in sorted(messages) if i <= leaf]

    async def signed_in():
        return SimpleNamespace(device_credential_id=None)

    app = FastAPI()
    app.include_router(targets.router)
    app.dependency_overrides[require_auth] = signed_in
    monkeypatch.setattr(targets, "current_workspace_id", lambda: "biology")
    monkeypatch.setattr(targets, "get_session_store", Sessions)
    monkeypatch.setattr(targets, "_places", lambda: places)
    app.state.application_container = SimpleNamespace(
        responsibility_owner=SimpleNamespace(profile=None),
        study_reviews=SimpleNamespace(profile=lambda: None),
    )
    client = TestClient(app)

    initial = client.get("/api/continue")
    assert initial.status_code == 200
    assert initial.headers["cache-control"] == "private, no-store"
    assert initial.json()["items"][0]["href"] == "/chat/chat-a?dt_workspace=biology"
    assert "Never copy" not in initial.text
    save = {"kind": "conversation", "id": "chat-a", "message_id": 12, "branch_id": 15}
    assert client.put("/api/continue/place", json={**save, "message_id": 999}).status_code == 404
    assert (
        client.put("/api/continue/place", json={**save, "draft_text": "secret"}).status_code == 422
    )
    assert client.put("/api/continue/place", json=save).status_code == 204
    pinned = client.get("/api/continue").json()["items"][0]
    assert pinned["href"] == "/chat/chat-a?dt_workspace=biology&message=12&branch=15"
    messages.remove(15)
    recovered = client.get("/api/continue").json()["items"][0]
    assert recovered["href"] == "/chat/chat-a?dt_workspace=biology&message=12"
    assert recovered["place_changed"] is True
    row["deleted_at"] = 1730000001
    assert client.get("/api/continue").json() == {"items": []}
    assert client.put("/api/continue/place", json={**save, "branch_id": 12}).status_code == 404
    del row["deleted_at"]
    row["preferences"]["workspace_id"] = "different-workspace"
    assert client.get("/api/continue").json() == {"items": []}

    monkeypatch.setattr(
        "deeptutor.multi_user.learning_access.current_learning_policy",
        lambda: {"allowed_surfaces": ["reading"]},
    )
    assert client.get("/api/continue").status_code == 403
    assert client.put("/api/continue/place", json=save).status_code == 403
    monkeypatch.setattr(
        "deeptutor.multi_user.learning_access.current_learning_policy", lambda: None
    )

    app.dependency_overrides[require_auth] = lambda: None
    assert client.get("/api/continue").status_code == 404


@pytest.mark.asyncio
async def test_review_projection_keeps_an_exact_revision_and_hides_a_revocation(
    tmp_path, monkeypatch
):
    places = ResumePlaces(tmp_path / "places.sqlite3")
    places.keep("review", "review-a", revision=1, section="practice")
    places.keep("review", "review-b", revision=1, section="practice")
    current_rows = [
        {"id": "review-a", "revision": 2, "title": "Review", "status": "working"},
        {"id": "review-b", "revision": 1, "title": "Withheld", "status": "ready"},
    ]

    async def project(record):
        if record["id"] == "review-b" and record["status"] == "ready":
            raise StudySourceUnavailable("denied")
        return {
            **record,
            "source_title": "" if record["status"] == "withdrawn" else "Chat title",
            "older_source": False,
            "updated_at": 1000,
        }

    proof = SimpleNamespace(principal_id="alice")
    service = SimpleNamespace(
        profile=lambda: object(),
        project=project,
        ledger=lambda: SimpleNamespace(
            list=lambda *scope: current_rows,
            get=lambda *args: {
                "id": "review-a",
                "revision": 1,
                "title": "Review",
                "status": "ready",
            },
        ),
    )

    @contextmanager
    def actor(request, payload):
        yield service, proof, None, None

    monkeypatch.setattr(
        targets, "_container", lambda request: SimpleNamespace(study_reviews=service)
    )
    monkeypatch.setattr(targets, "_review_actor", actor)
    items = await targets._reviews(None, None, "scope", places.recent())
    assert [(item["revision"], item["section"]) for item in items] == [(2, None), (1, "practice")]
    current_rows[1] = {"id": "review-b", "revision": 1, "title": "Withheld", "status": "withdrawn"}
    items = await targets._reviews(None, None, "scope", places.recent())
    withdrawn = next(item for item in items if item["id"] == "review-b")
    assert (withdrawn["title"], withdrawn["source_title"], withdrawn["section"]) == (
        "Withheld",
        "",
        None,
    )
    assert "section=" not in withdrawn["href"]


@pytest.mark.asyncio
async def test_continue_reopens_guided_progress_and_a_due_check_without_clues(
    tmp_path, monkeypatch
):
    review = {
        "id": "review-a",
        "revision": 2,
        "title": "Answer in the title",
        "status": "ready",
        "workspace_id": "biology",
        "source": {"kind": "practice", "item_id": "42"},
    }
    latest = [review]
    progress = {"phase": "in_progress", "updated_at": 1234}
    profile = SimpleNamespace(active=lambda: True)
    proof = SimpleNamespace(principal_id="alice")

    def guided_status(owner, workspace, review_id, revision):
        assert (owner, workspace, review_id) == ("alice", "biology", "review-a")
        return progress if revision == review["revision"] else None

    def get(owner, workspace, review_id, revision):
        assert (owner, workspace, review_id, revision) == ("alice", "biology", "review-a", 2)
        return review

    async def project(record):
        return {
            **record,
            "source_title": "Another answer cue",
            "older_source": False,
            "updated_at": 123,
        }

    state = {
        "binding": "practice",
        "phase": "due",
        "scheduled_at": 100.0,
        "notice": {"state": "available", "reason": None, "available_at": 43300.0},
        "outcome": None,
    }
    practised = {"at": None}

    async def practised_at(workspace, pin, since, *, exclude):
        assert (workspace, pin["item_id"], since, exclude) == (
            "biology",
            "42",
            100.0,
            ("review-a", 2),
        )
        return practised["at"]

    def guided(owner, workspace, review_id, revision, binding="private"):
        assert (owner, workspace, review_id, revision) == ("alice", "biology", "review-a", 2)
        return {**state, "phase": progress["phase"]}

    service = SimpleNamespace(
        profile=lambda: profile,
        project=project,
        port=SimpleNamespace(practised_at=practised_at),
        ledger=lambda: SimpleNamespace(
            list=lambda *_: latest,
            get=get,
            guided_status=guided_status,
            guided=guided,
            guided_targets=lambda *_: (
                [("review-a", 2)] if progress["phase"] in {"due", "submitted"} else []
            ),
        ),
    )

    @contextmanager
    def actor(request, payload):
        yield service, proof, profile, None

    monkeypatch.setattr(
        targets, "_container", lambda request: SimpleNamespace(study_reviews=service)
    )
    monkeypatch.setattr(targets, "_review_actor", actor)
    (in_progress,) = await targets._reviews(None, None, "biology", [])
    assert in_progress["guided"] == "in_progress"
    assert in_progress["title"] == review["title"]
    assert in_progress["updated_at"] == 1234
    assert parse_qs(urlsplit(in_progress["href"]).query) == {
        "study_review": ["review-a"],
        "revision": ["2"],
        "dt_workspace": ["biology"],
        "guided": ["1"],
    }

    places = ResumePlaces(tmp_path / "places.sqlite3")
    places.keep("review", "review-a", revision=2, section="recap", now=1300)
    kept = places.recent(now=1300)
    (kept_review,) = await targets._reviews(None, None, "biology", kept)
    assert "guided=" not in kept_review["href"]
    assert kept_review["section"] == "recap"

    progress["updated_at"] = 1400
    (resumed,) = await targets._reviews(None, None, "biology", kept)
    assert resumed["guided"] == "in_progress" and resumed["section"] is None

    progress.update(phase="due", updated_at=43200)
    (due,) = await targets._reviews(None, None, "biology", kept)
    assert due["guided"] == "due"
    assert due["title"] is None and due["source_title"] is None
    assert due["section"] is None and due["updated_at"] == 43200
    assert parse_qs(urlsplit(due["href"]).query)["guided"] == ["1"]
    # The notice's true state and no outcome yet; nothing about Practice until it happened.
    assert (due["check_notice"], due["check_notice_reason"]) == ("available", None)
    assert "check_outcome" not in due and "practised_at" not in due

    # The learner practised the item natively: the notice yields and Continue says so (AC-5).
    state["notice"] = {
        "state": "suppressed",
        "reason": "superseded_by_native",
        "available_at": None,
    }
    practised["at"] = 50000.0
    (superseded,) = await targets._reviews(None, None, "biology", kept)
    assert superseded["guided"] == "due"
    assert (superseded["check_notice"], superseded["check_notice_reason"]) == (
        "suppressed",
        "superseded_by_native",
    )
    assert superseded["practised_at"] == 50000.0
    practised["at"] = None
    state["notice"] = {"state": "available", "reason": None, "available_at": 43300.0}

    # A submitted check still saving to Practice stays first, with the link's true state.
    progress.update(phase="submitted", updated_at=43300)
    state.update(
        notice={"state": "acknowledged", "reason": None, "available_at": 43300.0},
        outcome={"state": "pending"},
    )
    (saving,) = await targets._reviews(None, None, "biology", kept)
    assert saving["guided"] == "submitted" and saving["check_outcome"] == "pending"
    assert saving["check_notice"] == "acknowledged" and "practised_at" not in saving
    assert saving["title"] == review["title"]  # only a due check hides what could cue the answer
    assert parse_qs(urlsplit(saving["href"]).query)["guided"] == ["1"]
    state["outcome"] = {"state": "refused"}
    (refused,) = await targets._reviews(None, None, "biology", kept)
    assert refused["check_outcome"] == "refused"
    progress.update(phase="due", updated_at=43200)
    state.update(
        notice={"state": "available", "reason": None, "available_at": 43300.0}, outcome=None
    )

    review["status"] = "withdrawn"
    (withdrawn,) = await targets._reviews(None, None, "biology", kept)
    assert "guided" not in withdrawn and "guided=" not in withdrawn["href"]

    review["status"] = "ready"
    progress["phase"] = "checked"
    (checked,) = await targets._reviews(None, None, "biology", kept)
    assert checked["section"] == "recap" and "guided=" not in checked["href"]

    latest[0] = {**review, "revision": 3, "title": "A newer review"}
    progress["phase"] = "due"
    items = await targets._reviews(None, None, "biology", [])
    assert [(item["revision"], item.get("guided")) for item in items] == [(2, "due")]
    assert parse_qs(urlsplit(items[0]["href"]).query)["revision"] == ["2"]


@pytest.mark.asyncio
async def test_due_check_stays_in_continue_when_other_items_have_newer_activity(monkeypatch):
    async def conversations(workspace, kept):
        return [
            {"id": str(index), "kind": "conversation", "updated_at": 100 + index}
            for index in range(4)
        ]

    async def reviews(request, payload, workspace, kept):
        return [{"id": "due", "revision": 1, "kind": "review", "guided": "due", "updated_at": 20}]

    async def work(request, payload, workspace):
        return []

    @contextmanager
    def review_actor(request, payload):
        def live_revisions(owner, workspace, keys):
            assert (owner, workspace) == ("adult", "biology")
            assert set(keys) == {("due", 1)}
            return {("due", 1)}

        yield (
            SimpleNamespace(ledger=lambda: SimpleNamespace(live_revisions=live_revisions)),
            SimpleNamespace(principal_id="adult", workspace_id="biology"),
            None,
            None,
        )

    monkeypatch.setattr(targets, "_review_actor", review_actor)
    monkeypatch.setattr(targets, "get_workspace_scope", lambda: None)
    monkeypatch.setattr(targets, "current_workspace_id", lambda: "biology")
    monkeypatch.setattr(targets, "_places", lambda: SimpleNamespace(recent=lambda: []))
    monkeypatch.setattr(targets, "_conversations", conversations)
    monkeypatch.setattr(targets, "_reviews", reviews)
    monkeypatch.setattr(targets, "_work", work)
    response = Response()
    result = await targets.list_targets(None, response, SimpleNamespace(device_credential_id=None))
    assert [item["id"] for item in result["items"]] == ["due", "3", "2"]


@pytest.mark.asyncio
async def test_a_submitted_check_stays_in_continue_and_replaces_older_revisions_of_its_review(
    monkeypatch,
):
    async def conversations(workspace, kept):
        return [
            {"id": str(index), "kind": "conversation", "updated_at": 100 + index}
            for index in range(4)
        ]

    async def reviews(request, payload, workspace, kept):
        return [
            {
                "id": "saving",
                "revision": 2,
                "kind": "review",
                "guided": "submitted",
                "updated_at": 20,
            },
            {"id": "saving", "revision": 1, "kind": "review", "updated_at": 500},
        ]

    async def work(request, payload, workspace):
        return []

    @contextmanager
    def review_actor(request, payload):
        keys = {("saving", 1), ("saving", 2)}
        yield (
            SimpleNamespace(
                ledger=lambda: SimpleNamespace(live_revisions=lambda owner, ws, wanted: keys)
            ),
            SimpleNamespace(principal_id="adult", workspace_id="biology"),
            None,
            None,
        )

    monkeypatch.setattr(targets, "_review_actor", review_actor)
    monkeypatch.setattr(targets, "get_workspace_scope", lambda: None)
    monkeypatch.setattr(targets, "current_workspace_id", lambda: "biology")
    monkeypatch.setattr(targets, "_places", lambda: SimpleNamespace(recent=lambda: []))
    monkeypatch.setattr(targets, "_conversations", conversations)
    monkeypatch.setattr(targets, "_reviews", reviews)
    monkeypatch.setattr(targets, "_work", work)
    result = await targets.list_targets(
        None, Response(), SimpleNamespace(device_credential_id=None)
    )
    assert [(item["id"], item.get("guided")) for item in result["items"]][0] == (
        "saving",
        "submitted",
    )
    assert len(result["items"]) == 3


@pytest.mark.asyncio
async def test_the_check_projection_of_continue_filters_older_revisions_of_a_submitted_check(
    monkeypatch,
):
    review = {
        "id": "r",
        "revision": 2,
        "title": "T",
        "status": "ready",
        "workspace_id": "biology",
        "source": {"kind": "chat"},
    }
    older = {**review, "revision": 1}
    rows = {1: older, 2: review}
    profile = SimpleNamespace(active=lambda: True)

    async def project(record):
        return {**record, "source_title": "S", "older_source": False, "updated_at": 5}

    ledger = SimpleNamespace(
        list=lambda *_: [older],
        get=lambda owner, workspace, rid, revision: rows[revision],
        guided_status=lambda owner, ws, rid, revision: (
            {"phase": "submitted", "updated_at": 9}
            if revision == 2
            else {"phase": "checked", "updated_at": 4}
        ),
        guided_targets=lambda *_: [("r", 2)],
        guided=lambda *a, **k: {
            "binding": "private",
            "phase": "submitted",
            "notice": None,
            "outcome": None,
            "scheduled_at": 1.0,
        },
    )
    service = SimpleNamespace(profile=lambda: profile, project=project, ledger=lambda: ledger)

    @contextmanager
    def actor(request, payload):
        yield service, SimpleNamespace(principal_id="alice"), profile, None

    monkeypatch.setattr(
        targets, "_container", lambda request: SimpleNamespace(study_reviews=service)
    )
    monkeypatch.setattr(targets, "_review_actor", actor)
    items = await targets._reviews(None, None, "biology", [])
    assert [(item["revision"], item.get("guided")) for item in items] == [(2, "submitted")]


@pytest.mark.asyncio
async def test_continue_lists_nothing_for_an_archived_workspace(monkeypatch):
    called = []

    async def conversations(*_):
        called.append("conversations")
        return []

    monkeypatch.setattr(targets, "get_workspace_scope", lambda: SimpleNamespace(archived=True))
    monkeypatch.setattr(targets, "_conversations", conversations)
    with pytest.raises(HTTPException) as refused:
        await targets.list_targets(None, Response(), SimpleNamespace(device_credential_id=None))
    assert refused.value.status_code == 404 and called == []
