from concurrent.futures import ThreadPoolExecutor
import json

import pytest

from deeptutor.services.course_feed import CourseFeed, FeedConflict

SCOPE = ("u_test", "ws-physics", "course-mechanics")


def write(path, value):
    replacement = path.with_suffix(".new")
    replacement.write_text(json.dumps(value), encoding="utf-8")
    replacement.replace(path)


@pytest.fixture
def feed(tmp_path):
    provider = tmp_path / "course-feed"
    provider.mkdir()
    binding = dict(
        owner_id=SCOPE[0],
        workspace_id=SCOPE[1],
        course_id=SCOPE[2],
        grant_id="grant-v1",
        source_id="mechanics",
        origin="Physics course office",
        state="active",
    )
    write(provider / "grant.json", binding)
    write(provider / "events.json", {"source_id": "mechanics", "changes": []})
    return provider, binding, CourseFeed(provider)


def event(item, revision, title=None):
    return {"item_id": item, "revision": revision, "title": title}


def publish(path, changes):
    write(path / "events.json", {"source_id": "mechanics", "changes": changes})


def connect(service):
    ready = service.view(SCOPE)
    assert ready["status"] == "available" and ready["alerts"] == []
    return service.connect(SCOPE, ready["binding"], ready["generation"])


@pytest.mark.parametrize("field", ["title", "origin"])
def test_malformed_provider_text_preserves_the_verified_cursor(feed, field):
    path, grant, service = feed
    publish(path, [event("lab", 1, "Study notes")])
    before = connect(service)
    if field == "origin":
        write(path / "grant.json", {**grant, "origin": chr(0xD800)})
    else:
        publish(path, [event("lab", 1, "Study notes"), event("lab", 2, chr(0xD800))])
    service.check(SCOPE)
    after = service.view(SCOPE)
    assert after["status"] == "unavailable"
    assert (after["cursor"], after["last_success"]) == (before["cursor"], before["last_success"])


def test_poll_catches_up_across_restart_and_deduplicates(feed):
    path, _, service = feed
    first = event("lab", 1, "Lab moved to Friday")
    second = event("reading", 3, "Read chapter 5")
    publish(path, [first, first])
    connected = connect(service)
    assert connected["status"] == "current" and connected["cursor"] == 2
    assert len(connected["alerts"]) == 1
    original_id = connected["alerts"][0]["id"]
    assert connected["alerts"][0]["origin"] == "Physics course office"
    publish(path, [first, first, second])
    reopened = CourseFeed(path)
    assert reopened.view(SCOPE)["status"] == "behind"
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: reopened.check(SCOPE), range(2)))
    assert results[0]["cursor"] == results[1]["cursor"] == 3
    assert {a["title"] for a in results[0]["alerts"]} == {first["title"], second["title"]}
    assert reopened.view(SCOPE)["alerts"][1]["id"] == original_id
    assert reopened.view(SCOPE)["last_success"] is not None


def test_failure_deletion_and_revocation_hide_previous_content(feed):
    path, binding, service = feed
    first = event("exam", 1, "Test room 3")
    publish(path, [first])
    snapshot = connect(service)
    (path / "events.json").rename(path / "unavailable")
    failed = service.check(SCOPE)
    assert failed["status"] == "unavailable" and failed["alerts"] == []
    assert failed["last_success"] == snapshot["last_success"]
    publish(path, [first, event("exam", 2)])
    assert service.view(SCOPE)["alerts"] == []
    checked = service.check(SCOPE)
    assert checked["alerts"][0]["kind"] == "deleted" and checked["alerts"][0]["title"] is None
    write(path / "grant.json", dict(binding, state="revoked"))
    revoked = CourseFeed(path).view(SCOPE)
    assert revoked["status"] == "revoked" and revoked["alerts"] == []
    assert not service.check(SCOPE)["alerts"]
    write(path / "grant.json", dict(binding, state="deleted"))
    assert service.view(SCOPE)["status"] == "deleted"


def test_unrelated_scope_stale_control_and_source_replacement(feed):
    path, binding, service = feed
    assert service.view(("u_other", *SCOPE[1:]))["status"] == "unconfigured"
    snapshot = connect(service)
    stopped = service.disconnect(SCOPE, snapshot["generation"])
    assert stopped["status"] == "available" and not stopped["connected"]
    with pytest.raises(FeedConflict):
        service.connect(SCOPE, snapshot["binding"], 0)
    changed = dict(binding, source_id="another-source")
    write(path / "grant.json", changed)
    with pytest.raises(FeedConflict):
        service.connect(SCOPE, snapshot["binding"], stopped["generation"])


def test_immutable_history_and_source_identity(feed):
    path, _, service = feed
    first = event("lab", 4, "Lab 2")
    publish(path, [first])
    original = connect(service)
    publish(path, [event("lab", 4, "Replacement")])
    assert service.view(SCOPE)["status"] == "unavailable"
    assert service.check(SCOPE)["last_success"] == original["last_success"]
    publish(path, [first, event("lab", 4, "Conflicting delivery")])
    assert service.check(SCOPE)["status"] == "unavailable"
    write(path / "events.json", {"source_id": "another-source", "changes": [first]})
    assert not service.check(SCOPE)["alerts"]


def test_off_requires_no_storage_and_reads_require_exact_scope(tmp_path):
    service = CourseFeed(tmp_path / "unprovisioned")
    assert service.view(SCOPE)["status"] == "unconfigured"
    assert service.subscriptions() == []
    assert not (tmp_path / "unprovisioned").exists()
