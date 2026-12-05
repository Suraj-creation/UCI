from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import sqlite3
from types import SimpleNamespace
from typing import get_args
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import learning_offers as router
from deeptutor.api.routers import practice, study_reviews
from deeptutor.app import learning_offers
from deeptutor.app.learning_offer_signals import OfferSignal, OfferSourceUnavailable
from deeptutor.app.study_review import StudyReviewService
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.learning_offer_store import LearningOfferStore, OfferAction
from deeptutor.services.practice.scheduler import schedule
from deeptutor.services.practice.storage import PracticeStore
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from tests.api.test_practice import seed

NOW = datetime(2026, 11, 23, 10, tzinfo=UTC)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    class NativeAccess:
        allowed = {("alice", "biology")}

        @contextmanager
        def current_account(self, account, workspace, *, write):
            if (account, workspace) not in self.allowed:
                raise AccessError("access_denied")
            yield SimpleNamespace(archived=False)

        def current(self, proof, *, write):
            return self.current_account(proof.principal_id, proof.workspace_id, write=write)

    def seed_for_bucket(is_holdout):
        for index in range(1000):
            seed = f"offer-{index}"
            key = "\0".join((seed, "alice", "biology")).encode()
            if (int.from_bytes(sha256(key).digest()[:8], "big") % 100 < 20) == is_holdout:
                return seed
        raise AssertionError("A valid seed was not found")

    profile_path = tmp_path / "data/system/aven/learning-offers-pilot.json"
    profile_path.parent.mkdir(parents=True)

    def write_profile(mode, *, holdout=False):
        profile_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "mode": mode,
                    "starts_at": (NOW - timedelta(days=2)).isoformat(),
                    "ends_at": (NOW + timedelta(days=3)).isoformat(),
                    "seed": seed_for_bucket(holdout),
                    "holdout_percent": 20,
                    "members": [
                        {"account_id": "alice", "workspace_id": "biology", "adult_confirmed": True}
                    ],
                }
            ),
            encoding="utf-8",
        )

    write_profile("visible")
    access = NativeAccess()
    owner = learning_offers.LearningOfferService(tmp_path, access, clock=NOW.timestamp)
    monkeypatch.setattr(
        owner,
        "_store",
        lambda uid, ws: LearningOfferStore(
            tmp_path / "offers.sqlite3",
            uid,
            ws,
        ),
    )
    signal = OfferSignal(
        kind="mastery",
        resource_id="learning-path",
        item_id="objective-1",
        revision="due-1",
        title="Photosynthesis",
        source_title="Cell biology",
        due_at=NOW.timestamp() - 100,
        evidence_id="attempt-1",
        evidence_at=NOW.timestamp() - 86400,
    )
    native = {"signal": signal, "unavailable": False, "scans": []}

    def find(kind, resource_id, item_id, *, now):
        if native["unavailable"]:
            raise OfferSourceUnavailable
        result = native["signal"]
        return (
            result
            if result
            and (kind, resource_id, item_id) == (result.kind, result.resource_id, result.item_id)
            else None
        )

    def scan(kind, *, now):
        native["scans"].append(kind)
        if native["unavailable"]:
            raise OfferSourceUnavailable
        signal = native["signal"]
        return [signal] if signal and signal.kind == kind else []

    monkeypatch.setattr(learning_offers, "scan_signals", scan)
    monkeypatch.setattr(learning_offers, "find_signal", find)
    app = FastAPI()
    app.state.application_container = SimpleNamespace(learning_offers=owner)
    app.include_router(router.router)
    app.dependency_overrides[router.require_auth] = lambda: None
    monkeypatch.setattr(
        router,
        "_capture",
        lambda request, _: SimpleNamespace(
            principal_id=request.headers.get("x-fixture-user", "alice"),
            workspace_id=request.query_params.get("dt_workspace", "biology"),
        ),
    )
    return TestClient(app), owner, native, write_profile, access


def opt_in(client):
    initial = client.get("/api/learning-offers")
    assert initial.status_code == 200
    assert initial.headers["cache-control"] == "private, no-store"
    preferences = initial.json()["preferences"]
    response = client.put("/api/learning-offers/preferences", json={**preferences, "enabled": True})
    assert response.status_code == 200, response.text
    return response.json()["preferences"]


def test_opt_in_then_one_live_scoped_offer_and_a_versioned_handoff(setup):
    client, owner, native, _, access = setup
    owner.evaluate_once()
    assert native["scans"] == []
    opt_in(client)
    assert client.get("/api/learning-offers").json()["items"] == []
    owner.evaluate_once()
    assert native["scans"] == ["mastery", "practice"]
    view = client.get("/api/learning-offers").json()
    (item,) = view["items"]
    assert item["title"] == "Photosynthesis"
    assert item["checked_at"] == NOW.timestamp()
    assert item["evidence_at"] == native["signal"].evidence_at
    assert client.get("/api/learning-offers?dt_workspace=physics").status_code == 404
    assert client.get("/api/learning-offers", headers={"x-fixture-user": "bob"}).status_code == 404
    path = f"/api/learning-offers/{item['id']}/action"
    action = {"action": "open", "version": item["version"]}
    expected = {
        "href": "/learning/mastery/learning-path?dt_workspace=biology&objective=objective-1"
    }
    assert client.post(path, json=action).json() == expected
    assert client.post(path, json=action).json() == expected
    assert client.post(path, json={**action, "action": "dismiss"}).status_code == 409
    assert client.get("/api/learning-offers").json()["items"] == []
    assert (
        sum(
            row["status"] == "opened"
            for row in client.get("/api/learning-offers").json()["history"]
        )
        == 1
    )
    assert client.get("/api/learning-offers?summary=true").json()["history"] == []
    access.allowed.clear()
    assert client.get("/api/learning-offers").status_code == 404


@pytest.mark.parametrize(
    ("mode", "holdout", "reason"),
    [
        ("shadow", False, "shadow"),
        ("visible", True, "holdout"),
    ],
)
def test_non_visible_cohort_checks_signals_without_exposing_records(setup, mode, holdout, reason):
    client, owner, _, write_profile, _ = setup
    write_profile(mode, holdout=holdout)
    opt_in(client)
    owner.evaluate_once()
    (internal,) = owner._store("alice", "biology").entries()
    assert internal["reason"] == reason
    result = client.get("/api/learning-offers").json()
    assert result["phase"] == reason and result["items"] == result["history"] == []
    assert (
        client.post(
            f"/api/learning-offers/{internal['id']}/action",
            json={"action": "open", "version": internal["version"]},
        ).status_code
        == 404
    )


def test_unavailable_sources_hide_titles_and_reject_actions(setup):
    client, owner, native, _, _ = setup
    opt_in(client)
    owner.evaluate_once()
    (offer,) = client.get("/api/learning-offers").json()["items"]
    native["unavailable"] = True
    reply = client.get("/api/learning-offers")
    assert reply.json()["items"] == []
    assert "Photosynthesis" not in reply.text
    assert reply.json()["sources"][0]["status"] == "unavailable"
    assert (
        client.post(
            f"/api/learning-offers/{offer['id']}/action",
            json={
                "action": "open",
                "version": offer["version"],
            },
        ).status_code
        == 503
    )
    native["unavailable"] = False
    native["signal"] = None
    owner.evaluate_once()
    state = client.get("/api/learning-offers").json()
    assert state["history"][0]["reason"] == "stale"
    assert state["history"][0]["title"] is None


def test_a_recorded_minor_is_neither_shown_acted_on_nor_evaluated(setup):
    """OD-22 (AC-50, offer scan part): a recorded age below 18 is refused in route and scan."""
    client, owner, native, _, _ = setup
    opt_in(client)
    owner.evaluate_once()
    (offer,) = client.get("/api/learning-offers").json()["items"]
    owner._age_refused = lambda account: account == "alice"
    assert client.get("/api/learning-offers").status_code == 404
    assert (
        client.post(
            f"/api/learning-offers/{offer['id']}/action",
            json={"action": "dismiss", "version": offer["version"]},
        ).status_code
        == 404
    )
    native["scans"].clear()
    owner.evaluate_once()
    assert native["scans"] == []  # a recorded minor is never evaluated
    # With the recorded age removed the member is admitted again (attestation is operator-side).
    owner._age_refused = lambda account: False
    owner.evaluate_once()
    assert native["scans"] == ["mastery", "practice"]
    assert len(client.get("/api/learning-offers").json()["items"]) == 1


def test_shadow_permission_does_not_enable_the_visible_pilot(setup):
    client, owner, _, write_profile, _ = setup
    write_profile("shadow")
    shadow = opt_in(client)
    owner.evaluate_once()
    assert len(owner._store("alice", "biology").history()) == 1
    write_profile("visible")
    owner.evaluate_once()
    new_view = client.get("/api/learning-offers").json()
    assert new_view["phase"] == "visible"
    assert new_view["preferences"]["enabled"] is False
    assert new_view["preferences"]["revision"] == shadow["revision"]
    assert new_view["items"] == new_view["history"] == []
    opt_in(client)
    owner.evaluate_once()
    assert len(client.get("/api/learning-offers").json()["items"]) == 1
    assert all(
        row["reason"] != "shadow" for row in client.get("/api/learning-offers").json()["history"]
    )


def test_one_failed_recheck_hides_all_that_sources_titles(setup, monkeypatch):
    client, owner, native, _, _ = setup
    first = native["signal"]
    other = replace(first, item_id="objective-2", title="Glycolysis", due_at=first.due_at + 1)
    monkeypatch.setattr(
        learning_offers,
        "scan_signals",
        lambda kind, *, now: [first, other] if kind == "mastery" else [],
    )
    opt_in(client)
    owner.evaluate_once()

    def recheck(kind, resource, item_id, *, now):
        if item_id == other.item_id:
            raise OfferSourceUnavailable
        return first

    monkeypatch.setattr(learning_offers, "find_signal", recheck)
    response = client.get("/api/learning-offers")
    assert response.json()["items"] == []
    assert response.json()["sources"][0]["status"] == "unavailable"
    assert "Photosynthesis" not in response.text and "Glycolysis" not in response.text


@pytest.fixture
def offer_reviews(setup, tmp_path, monkeypatch):
    client, _, native, _, access = setup
    profile_path = tmp_path / "data/system/aven/study-review-pilot.json"
    now = datetime.now(UTC)
    selection = {"profile_id": "private-review", "model_id": "qualified"}
    profile = {
        "version": 1,
        "enabled": True,
        "starts_at": (now - timedelta(hours=1)).isoformat(),
        "ends_at": (now + timedelta(hours=1)).isoformat(),
        "retention_days": 7,
        "members": [
            {"account_id": "alice", "workspace_id": "biology", "adult_confirmed": True, **selection}
        ],
    }
    profile_path.write_text(json.dumps(profile), encoding="utf-8")
    ledger = StudyReviewLedger(tmp_path / "reviews.sqlite3")
    service = StudyReviewService(
        tmp_path, SimpleNamespace(study_review_ledger=lambda: ledger), access, None, None
    )
    revision = {"digest": "a" * 64, "withdrawn": False}

    async def read_source(workspace, pin):
        signal = native["signal"]
        assert workspace == "biology"
        assert (pin["kind"], pin["resource_id"], pin["item_id"], pin["evidence_id"]) == (
            signal.kind,
            signal.resource_id,
            signal.item_id,
            signal.evidence_id,
        )
        if revision["withdrawn"]:
            raise StudySourceUnavailable("withdrawn")
        return {
            "source_title": signal.source_title,
            "source_label": signal.title,
            "digest": revision["digest"],
            "messages": [{"id": 1, "role": "source", "text": "Exact reference answer."}],
        }

    monkeypatch.setattr(service, "learning_source", read_source, raising=False)
    monkeypatch.setattr(service, "assert_model", lambda model: None)
    client.app.state.application_container.study_reviews = service
    client.app.include_router(study_reviews.router)
    monkeypatch.setattr(study_reviews, "_capture", router._capture)
    return ledger, profile_path, profile, revision


def test_holdout_can_review_in_practice_without_offer_derived_work(
    setup, offer_reviews, tmp_path, monkeypatch
):
    """AC-16: withholding suggestions does not change native Practice."""
    client, owner, native, write_profile, _ = setup
    ledger, _, _, _ = offer_reviews
    store = SQLiteSessionStore(tmp_path / "practice.sqlite3")
    item = seed(store)
    practice_store = PracticeStore(store.db_path)
    monkeypatch.setattr(practice, "get_sqlite_session_store", lambda: store)
    client.app.include_router(practice.router, prefix="/practice")
    native["signal"] = replace(
        native["signal"], kind="practice", resource_id="", item_id=str(item["id"])
    )
    write_profile("visible", holdout=True)
    opt_in(client)
    owner.evaluate_once()
    offer_store = owner._store("alice", "biology")
    (held,) = offer_store.entries()
    offers = client.get("/api/learning-offers").json()
    assert offers["phase"] == "holdout" and offers["items"] == []
    assert (
        client.get(
            f"/api/study-reviews/offers/{held['id']}", params={"version": held["version"]}
        ).status_code
        == 404
    )
    for action in get_args(OfferAction):
        assert (
            client.post(
                f"/api/learning-offers/{held['id']}/action",
                json={"action": action, "version": held["version"]},
            ).status_code
            == 404
        )
    assert (
        client.post(
            f"/api/study-reviews/offers/{held['id']}",
            json={
                "command_id": str(uuid4()),
                "offer_version": held["version"],
                "source_revision": "a" * 64,
                "title": "A withheld review",
                "criteria": ["Use the selected question"],
            },
        ).status_code
        == 404
    )

    before = practice_store.state(item["id"])
    response = client.post(
        f"/practice/questions/{item['id']}/review",
        json={
            "request_id": "holdout-native-review",
            "version": before["version"],
            "rating": "good",
            "answer": "B",
        },
    )
    assert response.status_code == 200, response.text
    after = practice_store.state(item["id"])
    assert after["version"] == before["version"] + 1
    assert after["review_count"] == before["review_count"] + 1
    event = practice_store.read_event("holdout-native-review")
    assert event["outcome"]["correct"] is True and "origin" not in event["outcome"]
    expected = schedule(before, "good", event["reviewed_at"])
    assert {key: after[key] for key in expected} == expected
    assert event["outcome"]["due_at"] == expected["due_at"]
    assert ledger.list("alice", "biology") == []
    with sqlite3.connect(ledger.path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM study_review_guidance").fetchone() == (0,)
        assert connection.execute("SELECT COUNT(*) FROM study_review_notices").fetchone() == (0,)
        assert connection.execute("SELECT COUNT(*) FROM study_review_usage").fetchone() == (0,)
    with sqlite3.connect(offer_store.path) as connection:
        assert connection.execute("SELECT phase FROM daily_reservations").fetchall() == [
            ("holdout",)
        ]


@pytest.mark.parametrize("kind", ["mastery", "practice"])
def test_prepare_review_pins_the_exact_offer_without_consuming_it(setup, offer_reviews, kind):
    client, owner, native, write_profile, _ = setup
    ledger, _, _, revision = offer_reviews
    if kind == "practice":
        native["signal"] = replace(
            native["signal"],
            kind=kind,
            resource_id="",
            item_id="42",
            title="Which pigment absorbs light?",
            source_title="Practice",
        )
    opt_in(client)
    owner.evaluate_once()
    offers = client.get("/api/learning-offers").json()
    (offer,) = offers["items"]
    endpoint = f"/api/study-reviews/offers/{offer['id']}"
    preview = client.get(endpoint, params={"version": offer["version"]})
    assert preview.status_code == 200, preview.text
    assert preview.headers["cache-control"] == "private, no-store"
    brief = preview.json()
    assert brief["source_kind"] == kind
    assert brief["source_label"] == native["signal"].title
    assert "Exact reference answer" not in preview.text
    assert ledger.list("alice", "biology") == []
    assert client.get("/api/learning-offers").json() == offers
    assert client.get(endpoint, params={"version": offer["version"] + 1}).status_code == 409
    assert (
        client.get(
            endpoint, params={"version": offer["version"], "dt_workspace": "other"}
        ).status_code
        == 404
    )
    payload = {
        "command_id": str(uuid4()),
        "offer_version": brief["offer_version"],
        "source_revision": brief["source_revision"],
        "title": "Review after class",
        "criteria": ["Use the exact reference"],
    }
    revision["digest"] = "b" * 64
    assert client.post(endpoint, json=payload).status_code == 409
    assert ledger.list("alice", "biology") == []
    revision["digest"] = brief["source_revision"]
    assert client.post(endpoint, json={**payload, "item_id": "wrong"}).status_code == 422
    accepted = client.post(endpoint, json=payload)
    assert accepted.status_code == 201, accepted.text
    review = accepted.json()
    assert review["status"] == "queued" and review["session_id"] is None
    assert review["source_href"] == brief["source_href"]
    (record,) = ledger.list("alice", "biology")
    assert record["source"]["item_id"] == native["signal"].item_id
    assert record["source"]["evidence_id"] == native["signal"].evidence_id
    assert "messages" not in record["source"]
    assert client.get("/api/learning-offers").json() == offers

    write_profile("shadow")
    assert client.get(endpoint, params={"version": offer["version"]}).status_code == 404
    assert client.post(endpoint, json=payload).json() == review
    assert client.post(endpoint, json={**payload, "title": "A new title"}).status_code == 409
    recovered = client.get(f"/api/study-reviews/commands/{payload['command_id']}")
    assert recovered.json() == review
    assert (
        client.get(
            f"/api/study-reviews/commands/{payload['command_id']}", params={"dt_workspace": "other"}
        ).status_code
        == 404
    )
    revision["withdrawn"] = True
    details = client.get(f"/api/study-reviews/{review['id']}", params={"revision": 1}).json()
    assert details["status"] == "withdrawn"
    assert not details.get("source_href") and details["result"] is None
    assert len(ledger.list("alice", "biology")) == 1


def test_prepare_review_rechecks_both_pilots_and_the_offer_after_preview(setup, offer_reviews):
    client, owner, native, _, _ = setup
    ledger, profile_path, profile, _ = offer_reviews
    opt_in(client)
    owner.evaluate_once()
    (offer,) = client.get("/api/learning-offers").json()["items"]
    endpoint = f"/api/study-reviews/offers/{offer['id']}"
    query = {"version": offer["version"]}
    profile_path.write_text(json.dumps({**profile, "enabled": False}), encoding="utf-8")
    assert client.get(endpoint, params=query).status_code == 404
    profile_path.write_text(json.dumps(profile), encoding="utf-8")
    brief = client.get(endpoint, params=query).json()
    post = {
        "command_id": str(uuid4()),
        "offer_version": offer["version"],
        "source_revision": brief["source_revision"],
        "title": brief["title"],
        "criteria": brief["criteria"],
    }
    native["signal"] = replace(native["signal"], evidence_id="later-attempt")
    assert client.post(endpoint, json=post).status_code == 409
    assert ledger.list("alice", "biology") == []
