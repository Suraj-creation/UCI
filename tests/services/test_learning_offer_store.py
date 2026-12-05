from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
import sqlite3
from types import SimpleNamespace

import pytest

from deeptutor.services.learning_offer_store import (
    LearningOfferConflict,
    LearningOfferPreferences,
    LearningOfferStore,
)

NOW = datetime(2026, 11, 23, 10, tzinfo=UTC).timestamp()


def signal(item, *, kind="mastery", revision="slot", evidence="attempt", evidence_at=NOW - 600):
    return SimpleNamespace(
        kind=kind,
        resource_id="path" if kind == "mastery" else "",
        item_id=item,
        revision=revision,
        due_at=NOW - 60,
        evidence_id=evidence,
        evidence_at=evidence_at,
        objective=("path", item) if kind == "mastery" else None,
    )


def configure(store, **changes):
    return store.save_preferences(LearningOfferPreferences(enabled=True, **changes))


def scan(store, prefs, signals, *, now=NOW, phase="visible"):
    return store.evaluate(prefs, phase, signals, {kind: "checked" for kind in prefs.sources}, now)


def test_first_scan_is_scoped_deduplicated_and_survives_restart(tmp_path):
    path = tmp_path / "offers.sqlite3"
    store = LearningOfferStore(path, "alice", "biological sciences")
    assert store.preferences().revision == 0
    assert not path.exists()
    prefs = configure(store)
    scan(store, prefs, [signal("photosynthesis")], phase="shadow")
    assert store.entries()[0]["status"] == "proposed"
    scan(store, prefs, [signal("photosynthesis")], phase="shadow", now=NOW + 2)
    assert len(store.history()) == 1
    assert store.entries()[0]["checked_at"] == NOW + 2
    restarted = LearningOfferStore(path, "alice", "biological sciences")
    assert restarted.preferences() == prefs
    scan(restarted, prefs, [signal("photosynthesis")])
    assert len(restarted.entries()) == 1
    assert restarted.entries()[0]["status"] == "available"
    with pytest.raises(LearningOfferConflict):
        LearningOfferStore(path, "bob", "biological sciences").entries()
    with pytest.raises(LearningOfferConflict):
        LearningOfferStore(path, "alice", "physics").entries()


def test_quiet_window_and_daily_reservations_apply_across_devices(tmp_path):
    store = LearningOfferStore(tmp_path / "offers.sqlite3", "alice", "biology")
    # 10:00 UTC is 15:30 in the checked workspace's configured zone.
    prefs = configure(
        store,
        timezone="Asia/Kolkata",
        start_minute=16 * 60,
        end_minute=20 * 60,
        days=[0, 1],
        daily_cap=1,
    )
    signals = [signal("a"), signal("b")]
    scan(store, prefs, signals)
    assert {row["reason"] for row in store.entries()} == {"quiet_hours"}
    afternoon = NOW + 3600
    scan(store, prefs, signals, now=afternoon)
    rows = {row["item_id"]: row for row in store.entries()}
    assert rows["a"]["status"] == "available"
    assert rows["b"]["reason"] == "daily_cap"
    store.act(rows["a"]["id"], rows["a"]["version"], "dismiss", afternoon, prefs, signals[0])
    scan(store, prefs, signals, now=afternoon + 2)
    assert {row["reason"] for row in store.entries()} == {"dismissed", "daily_cap"}
    scan(store, prefs, signals, now=afternoon + 86400)
    assert {row["status"] for row in store.entries()} == {"dismissed", "available"}


def test_future_correction_undo_and_stale_writes(tmp_path):
    store = LearningOfferStore(tmp_path / "offers.sqlite3", "alice", "")
    prefs = configure(store)
    original = signal("photosynthesis")
    scan(store, prefs, [original])
    row = store.entries()[0]
    store.act(row["id"], row["version"], "already_know", NOW, prefs, original)
    with pytest.raises(LearningOfferConflict):
        store.act(row["id"], row["version"], "open", NOW, prefs, original)
    new_due = signal("photosynthesis", revision="next-slot", evidence="another-attempt")
    scan(store, prefs, [new_due], now=NOW + 86400)
    assert {row["reason"] for row in store.entries()} == {"already_know"}
    active_correction = store.entry(row["id"])
    store.act(row["id"], active_correction["version"], "undo", NOW + 86400, prefs)
    scan(store, prefs, [new_due], now=NOW + 86400)
    assert {
        row["item_id"]: row["status"] for row in store.entries() if row["revision"] == "next-slot"
    } == {"photosynthesis": "available"}
    assert any(event["status"] == "corrected" for event in store.history())


def test_undo_and_snooze_do_not_rewrite_history(tmp_path):
    store = LearningOfferStore(tmp_path / "offers.sqlite3", "alice", "")
    prefs = configure(store)
    due = signal("a", kind="practice")
    scan(store, prefs, [due])
    first = store.entries()[0]
    store.act(first["id"], first["version"], "snooze_hour", NOW, prefs, due)
    scan(store, prefs, [due], now=NOW + 15)
    snoozed = store.entry(first["id"])
    assert snoozed["status"] == "snoozed" and snoozed["wake_at"] == NOW + 3600
    scan(store, prefs, [due], now=NOW + 3601)
    assert store.entry(first["id"])["status"] == "available"
    store.act(first["id"], store.entry(first["id"])["version"], "stop_kind", NOW + 3601, prefs, due)
    assert store.preferences().sources == ["mastery"]
    assert any(event["status"] == "snoozed" for event in store.history())


def test_holdout_and_consent_revision_fence(tmp_path):
    store = LearningOfferStore(tmp_path / "offers.sqlite3", "alice", "biology")
    prefs = configure(store)
    scan(store, prefs, [signal("a")], phase="holdout")
    assert store.entries()[0]["reason"] == "holdout"
    store.save_preferences(prefs.model_copy(update={"enabled": False}))
    scan(store, prefs, [signal("b")], phase="visible")
    assert {row["item_id"] for row in store.entries()} == {"a"}
    with pytest.raises(LearningOfferConflict):
        store.save_preferences(prefs)


def test_two_workers_reserve_one_offer_and_schema_changes_fail_closed(tmp_path):
    path = tmp_path / "offers.sqlite3"
    store = LearningOfferStore(path, "alice", "biology")
    prefs = configure(store)
    due = signal("respiration")

    def run_scan(_):
        scan(LearningOfferStore(path, "alice", "biology"), prefs, [due])

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run_scan, range(12)))
    (row,) = store.entries()
    assert len(store.history()) == 1
    assert store.reserved(prefs.local_time(NOW).date().isoformat()) == {row["id"]}
    with pytest.raises(LearningOfferConflict, match="Suggestion changed"):
        store.act(row["id"], row["version"], "open", NOW + 86400, prefs, due)
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE other(id INTEGER)")
    with pytest.raises(LearningOfferConflict, match="schema"):
        store.entries()


def test_wrong_topic_stays_muted_until_new_native_evidence(tmp_path):
    store = LearningOfferStore(tmp_path / "offers.sqlite3", "alice", "biology")
    prefs = configure(store)
    due = signal("cell-division")
    scan(store, prefs, [due])
    (original,) = store.entries()
    store.act(original["id"], original["version"], "wrong_topic", NOW, prefs, due)
    scan(store, prefs, [signal("cell-division", revision="next")])
    assert {row["status"] for row in store.entries()} == {"corrected", "suppressed"}
    scan(
        store,
        prefs,
        [
            signal(
                "cell-division",
                revision="next",
                evidence="older-void-fallback",
                evidence_at=NOW - 1200,
            )
        ],
    )
    assert {row["status"] for row in store.entries()} == {"corrected", "suppressed"}
    scan(
        store,
        prefs,
        [
            signal(
                "cell-division",
                revision="next",
                evidence="fresh-evidence",
                evidence_at=NOW - 1,
            )
        ],
    )
    assert {row["status"] for row in store.entries()} == {"corrected", "available"}


def test_shadow_uses_an_independent_daily_cap(tmp_path):
    store = LearningOfferStore(tmp_path / "offers.sqlite3", "alice", "")
    prefs = store.save_preferences(LearningOfferPreferences(enabled=True, daily_cap=1), "shadow")
    scan(store, prefs, [signal("a"), signal("b")], phase="shadow")
    assert {row["reason"] for row in store.entries()} == {"shadow", "daily_cap"}
    assert store.history(visible_only=True) == []
    local_day = prefs.local_time(NOW).date().isoformat()
    assert len(store.reserved(local_day, "shadow")) == 1
    assert store.reserved(local_day) == set()


def test_stopping_the_last_source_turns_off_suggestions(tmp_path):
    store = LearningOfferStore(tmp_path / "offers.sqlite3", "alice", "")
    prefs = configure(store, sources=["practice"])
    due = signal("a", kind="practice")
    scan(store, prefs, [due])
    (row,) = store.entries()
    store.act(row["id"], row["version"], "stop_kind", NOW, prefs, due)
    current = store.preferences()
    assert current.sources == [] and not current.enabled
    assert current.revision == prefs.revision + 1
