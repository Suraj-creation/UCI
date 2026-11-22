from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from types import SimpleNamespace

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import learning_offers as router
from deeptutor.app import learning_offers
from deeptutor.app.learning_offer_signals import OfferSignal, OfferSourceUnavailable
from deeptutor.services.learning_offer_store import LearningOfferStore
from deeptutor.services.responsibility.access import AccessError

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
        return [native["signal"]] if kind == "mastery" and native["signal"] else []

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
    from dataclasses import replace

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
