"""Practice must preserve source evidence while imports/reviews are retry safe."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import io
import json
import sqlite3
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient
from openpyxl import Workbook
import pytest

from deeptutor.api.routers import practice, question_notebook
from deeptutor.core.assessment import ASSESSMENT_SOURCES
from deeptutor.services.practice.importing import normalize_question, preview
from deeptutor.services.practice.scheduler import DAY, day_bounds, schedule
from deeptutor.services.practice.storage import PracticeStore, ReviewConflict
from deeptutor.services.session.sqlite_store import SQLiteSessionStore


@pytest.fixture
def bank(tmp_path, monkeypatch):
    store = SQLiteSessionStore(tmp_path / "practice.db")
    for module in (practice, question_notebook):
        monkeypatch.setattr(module, "get_sqlite_session_store", lambda: store)
    app = FastAPI()
    app.include_router(question_notebook.router, prefix="/bank")
    app.include_router(practice.router, prefix="/practice")
    with TestClient(app) as client:
        yield store, PracticeStore(store.db_path), client


def seed(store, **changes):
    async def run():
        await store.ensure_notebook_session("lesson", "Lesson")
        item = {
            "question_id": "q1",
            "question": "2 + 2?",
            "question_type": "single_choice",
            "options": {"A": "3", "B": "4"},
            "correct_answer": "B",
            "user_answer": "A",
            "is_correct": False,
            **changes,
        }
        await store.upsert_notebook_entries("lesson", [item])
        return await store.find_notebook_entry("lesson", item["question_id"])

    return asyncio.run(run())


@pytest.mark.parametrize("source", sorted(ASSESSMENT_SOURCES))
def test_every_producer_enrolls_mistakes_once(bank, source):
    store, repo, _ = bank
    entry = seed(store, source=source)
    first = repo.state(entry["id"])
    assert first["due_at"] == entry["created_at"] + DAY
    repo.review(entry["id"], "first_review", first["version"], "good", "B")
    reviewed = repo.state(entry["id"])
    seed(store, source=source)  # idempotent source re-save cannot reset the schedule
    assert repo.state(entry["id"]) == reviewed


def test_ungraded_imports_are_not_mistakes_and_review_preserves_original(bank):
    store, repo, client = bank
    entry = seed(store, result="ungraded")
    assert repo.overview("UTC")["mistakes"] == 0
    payload = {"request_id": "submission_00000001", "version": 0, "rating": "again", "answer": "A"}
    assert client.post(f"/practice/questions/{entry['id']}/review", json=payload).status_code == 200
    assert repo.overview("UTC")["mistakes"] == 1
    original = asyncio.run(store.get_notebook_entry(entry["id"]))
    for field in ("user_answer", "result", "is_correct", "correct_answer", "created_at"):
        assert original[field] == entry[field]
    assert client.get("/bank/entries?mistakes_only=true").json()["total"] == 1


def test_duplicate_review_and_two_tabs_cannot_advance_twice(bank):
    store, repo, _ = bank
    entry = seed(store)
    args = (entry["id"], "same_request", 0, "good", "B")
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: repo.review(*args), range(2)))
    assert results[0] == results[1]
    assert repo.state(entry["id"])["review_count"] == 1
    with pytest.raises(ReviewConflict):
        repo.review(entry["id"], "other_request", 0, "easy", "B")
    with pytest.raises(ReviewConflict):
        repo.review(entry["id"], "same_request", 0, "again", "A")


def test_server_rejects_incorrect_answer_with_success_rating(bank):
    store, repo, client = bank
    entry = seed(store)
    response = client.post(
        f"/practice/questions/{entry['id']}/review",
        json={"request_id": "submission_00000001", "version": 0, "rating": "good", "answer": "A"},
    )
    assert response.status_code == 422
    assert repo.state(entry["id"])["review_count"] == 0


def test_source_key_change_invalidates_open_question(bank):
    store, repo, _ = bank
    entry = seed(store)
    seed(store, correct_answer="A")
    with pytest.raises(ReviewConflict):
        repo.review(entry["id"], "stale", 0, "good", "A")


def test_timezone_due_order_resolved_and_empty_course_scope(bank):
    store, repo, client = bank
    old = seed(store)
    new = seed(store, question_id="q2")
    with repo.connect() as conn:
        conn.execute("UPDATE practice_review_state SET due_at=100 WHERE entry_id=?", (old["id"],))
        conn.execute("UPDATE practice_review_state SET due_at=200 WHERE entry_id=?", (new["id"],))
    assert repo.queue("Asia/Shanghai", now=DAY) == [old["id"], new["id"]]
    assert repo.queue("UTC", session_ids=[], now=DAY) == []
    asyncio.run(store.update_notebook_entry(old["id"], {"resolved": True}))
    assert repo.queue("UTC", now=DAY) == [new["id"]]
    assert repo.overview("UTC", now=DAY)["mistakes"] == 2
    with repo.connect() as conn:
        conn.execute("UPDATE sessions SET deleted_at=1 WHERE id='lesson'")
    assert repo.overview("UTC", now=DAY)["total"] == 0
    assert repo.queue("UTC", now=DAY) == []
    assert client.get(f"/practice/questions/{old['id']}").status_code == 404
    assert (
        client.post(f"/practice/questions/{old['id']}/check", json={"answer": "B"}).status_code
        == 404
    )


def test_first_mistake_timestamp_follows_first_failed_practice(bank):
    store, repo, _ = bank
    entry = seed(store, result="ungraded")
    repo.review(entry["id"], "correct_first", 0, "good", "B", now=100)
    repo.review(entry["id"], "wrong_later", 1, "again", "A", now=200)
    assert repo.state(entry["id"])["first_wrong_at"] == 200


def test_source_mistake_after_success_uses_the_actual_wrong_date(bank):
    store, repo, _ = bank
    entry = seed(store, result="ungraded")
    repo.review(entry["id"], "initial-success", 0, "good", "B", now=100)
    with repo.connect() as conn:
        conn.execute(
            "UPDATE notebook_entries SET result='incorrect', is_correct=0, updated_at=200 WHERE id=?",
            (entry["id"],),
        )
    assert repo.state(entry["id"])["first_wrong_at"] == 200


def test_oversized_spreadsheet_dimensions_and_csv_cells_are_rejected(bank):
    _, _, client = bank
    book = Workbook()
    book.active.cell(row=1, column=1000, value="question")
    output = io.BytesIO()
    book.save(output)
    book.close()
    for name, data in [
        ("wide.xlsx", output.getvalue()),
        ("large.csv", b"question,answer\n" + b"a" * 200000 + b",yes\n"),
    ]:
        response = client.post("/practice/import/preview", files={"file": (name, data)})
        assert response.status_code == 422


def test_import_preview_commit_retries_dedup_tags_and_no_source_overwrite(bank):
    store, repo, client = bank
    data = "题目,题型,A,B,答案,标签\n2+2=?,单选题,3,4,B,数学\n".encode()
    result = client.post(
        "/practice/import/preview", files={"file": ("questions.csv", data)}, data={"target": "bank"}
    ).json()
    assert result["valid"] == 1 and result["token"]
    assert repo.overview("UTC")["total"] == 0  # preview does not alter the bank
    commit = client.post("/practice/import/commit", json={"token": result["token"]})
    assert commit.json() == {"created": 1, "duplicates": 0, "total": 1}
    assert (
        client.post("/practice/import/commit", json={"token": result["token"]}).json()
        == commit.json()
    )
    questions = [
        normalize_question({"question": "2+2=?", "A": "3", "B": "4", "answer": "B", "tags": "复习"})
    ]
    again = repo.commit_import(repo.stage_import("again.json", "mistakes", questions))
    assert again["duplicates"] == 1
    listing = asyncio.run(store.list_notebook_entries())
    assert listing["total"] == 1
    entry = listing["items"][0]
    assert entry["result"] == "ungraded"
    assert {category["name"] for category in entry["categories"]} == {"数学", "复习"}
    assert repo.overview("UTC")["mistakes"] == 1


def test_invalid_row_blocks_entire_import_and_reports_line(bank):
    _, repo, client = bank
    result = client.post(
        "/practice/import/preview",
        files={"file": ("file.csv", b"question,answer\ngood,yes\nbad,\n")},
    ).json()
    assert result["token"] is None
    assert result["errors"][0]["row"] == 3
    assert result["valid"] == 1
    assert repo.overview("UTC")["total"] == 0


def test_template_round_trips_and_formulas_are_rejected(bank):
    _, _, client = bank
    for format in ("csv", "xlsx"):
        data = client.get(f"/practice/import/template?format={format}").content
        assert len(preview(data, f"template.{format}")["questions"]) == 4
    book = Workbook()
    book.active.append(["question", "answer"])
    book.active.append(["=1+1", "2"])
    file = io.BytesIO()
    book.save(file)
    with pytest.raises(ValueError, match="formulas"):
        preview(file.getvalue(), "formulas.xlsx")


def test_multi_select_text_and_json_validation():
    row = normalize_question(
        {"题干": "Primes?", "题型": "多选题", "options": ["2", "3", "4"], "答案": "AB"}
    )
    assert row["correct_answer"] == "A,B"
    assert preview(json.dumps([row]).encode(), "q.json")["questions"][0]["question"] == "Primes?"
    with pytest.raises(ValueError, match="500"):
        preview(json.dumps([row] * 501).encode(), "many.json")


def test_additive_migration_is_idempotent(bank):
    store, repo, _ = bank
    entry = seed(store)
    with repo.connect() as conn:
        for trigger in (
            "practice_capture_insert",
            "practice_capture_update",
            "practice_invalidate_question",
        ):
            conn.execute(f"DROP TRIGGER {trigger}")
        conn.execute("DROP TABLE practice_review_state")
    upgraded = SQLiteSessionStore(store.db_path)
    state = repo.state(entry["id"])
    assert state["first_wrong_at"] == entry["created_at"]
    restored = asyncio.run(upgraded.get_notebook_entry(entry["id"]))
    assert {k: v for k, v in restored.items() if k not in {"practice", "categories"}} == entry
    SQLiteSessionStore(store.db_path)
    assert repo.state(entry["id"]) == state
    asyncio.run(upgraded.delete_notebook_entry(entry["id"]))
    with repo.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM practice_review_state").fetchone()[0] == 0


def test_import_transaction_rolls_back(bank):
    _, repo, _ = bank
    token = repo.stage_import(
        "q.json", "bank", [normalize_question({"question": "Q", "answer": "A"})]
    )
    with repo.connect() as conn:
        conn.execute(
            "CREATE TRIGGER reject_import BEFORE INSERT ON notebook_entries BEGIN SELECT RAISE(ABORT, 'unavailable'); END"
        )
    with pytest.raises(sqlite3.IntegrityError):
        repo.commit_import(token)
    assert repo.overview("UTC")["total"] == 0
    with repo.connect() as conn:
        conn.execute("DROP TRIGGER reject_import")
    assert repo.commit_import(token)["created"] == 1


def test_daily_scheduler_and_dst():
    now = datetime(2026, 3, 8, 12, tzinfo=timezone.utc).timestamp()
    start, end = day_bounds("America/New_York", now)
    assert end - start == 23 * 3600
    with pytest.raises(ValueError):
        day_bounds("not/a-zone", now)
    good = schedule({}, "good", now)
    better = schedule(good, "good", good["due_at"])
    again = schedule(better, "again", better["due_at"])
    assert good["interval_days"] < better["interval_days"]
    assert 0 < again["interval_days"] < 1
    assert again["lapses"] == 1 and again["review_count"] == 3
    assert schedule({}, "easy", now)["due_at"] > good["due_at"]
    hard = schedule(better, "hard", now)
    assert (
        schedule(hard, "good", now)["interval_days"] >= schedule(hard, "hard", now)["interval_days"]
    )


def test_malformed_files_are_validation_errors(bank):
    _, _, client = bank
    for filename, data in [
        ("broken.xlsx", b"not a workbook"),
        ("broken.json", b"{"),
        ("old.xls", b"old format"),
    ]:
        response = client.post("/practice/import/preview", files={"file": (filename, data)})
        assert response.status_code == 422


def test_import_receipts_and_questions_are_isolated_between_stores(bank, tmp_path):
    _, repo, _ = bank
    token = repo.stage_import(
        "q.json", "bank", [normalize_question({"question": "Q", "answer": "A"})]
    )
    other = SQLiteSessionStore(tmp_path / "other-user.db")
    other_repo = PracticeStore(other.db_path)
    with pytest.raises(LookupError):
        other_repo.commit_import(token)
    repo.commit_import(token)
    assert other_repo.overview("UTC")["total"] == 0
    with pytest.raises(LookupError):
        other_repo.review(1, "other-user-attempt", 0, "again", "")


def test_course_imports_keep_their_course_and_file_provenance(bank, monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(
        "deeptutor.services.courses.get_course_service", lambda: SimpleNamespace(get=lambda _: {})
    )
    store, repo, client = bank
    question = normalize_question({"question": "Q", "answer": "A"})
    repo.commit_import(repo.stage_import("lesson.csv", "mistakes", [question], "course-a"))
    listing = asyncio.run(store.list_notebook_entries())
    assert listing["total"] == 1
    item = listing["items"][0]
    assert item["session_id"] == ""
    assert item["origin_type"] == "external_import"
    assert item["origin_ref"] == "practice-import"
    assert item["material_id"].startswith("import:")
    assert repo.overview("UTC")["mistakes"] == 1
    # Import provenance must not manufacture a conversation or leak into a
    # conversation-derived course scope.
    assert asyncio.run(store.list_sessions()) == []
    assert client.get("/bank/entries?course_id=course-a").json()["total"] == 0
    assert client.get("/practice/summary?course_id=course-a").json()["mistakes"] == 0
    assert client.get("/bank/entries?course_id=course-b").json()["total"] == 0


def test_analytics_separates_creation_first_mistake_and_repeat_reviews(bank):
    store, repo, client = bank
    now = datetime(2026, 9, 19, 12, tzinfo=timezone.utc).timestamp()
    entry = seed(store, source="mastery_path", result="ungraded")
    with repo.connect() as conn:
        conn.execute(
            "UPDATE notebook_entries SET created_at=? WHERE id=?", (now - 3 * DAY, entry["id"])
        )
    repo.review(entry["id"], "first-wrong", 0, "again", "A", now=now - DAY)
    repo.review(entry["id"], "second-wrong", 1, "again", "A", now=now)
    repo.review(entry["id"], "second-wrong", 1, "again", "A", now=now)
    report = repo.analytics("Asia/Shanghai", 7, now=now)
    assert report["totals"] == {"questions": 1, "mistakes": 1, "reviews": 2}
    assert len(report["daily"]) == 7
    assert report["daily"][-4] == {
        "date": "2026-09-16",
        "questions": 1,
        "mistakes": 0,
        "reviews": 0,
    }
    assert report["daily"][-2]["mistakes"] == 1
    assert report["daily"][-1]["mistakes"] == 0
    assert report["sources"] == [{"source": "mastery_path", **report["totals"]}]
    asyncio.run(store.update_notebook_entry(entry["id"], {"resolved": True}))
    assert repo.analytics("Asia/Shanghai", 7, now=now)["totals"] == report["totals"]
    assert repo.analytics("Asia/Shanghai", 7, session_ids=[], now=now)["totals"]["questions"] == 0
    assert client.get("/practice/analytics?days=8").status_code == 422
    assert client.get("/practice/analytics?timezone=not-a-zone").status_code == 422


def test_analytics_local_midnight_dst_zero_days_and_deleted_sources(bank):
    store, repo, _ = bank
    now = datetime(2026, 3, 10, 12, tzinfo=timezone.utc).timestamp()
    # These straddle local midnight during the daylight-saving transition.
    entries = [seed(store, question_id=f"dst-{i}", source="book") for i in range(2)]
    timestamps = [
        datetime(2026, 3, 8, 4, 59, tzinfo=timezone.utc).timestamp(),
        datetime(2026, 3, 8, 5, 1, tzinfo=timezone.utc).timestamp(),
    ]
    with repo.connect() as conn:
        for entry, ts in zip(entries, timestamps, strict=True):
            conn.execute("UPDATE notebook_entries SET created_at=? WHERE id=?", (ts, entry["id"]))
            conn.execute(
                "UPDATE practice_review_state SET first_wrong_at=? WHERE entry_id=?",
                (ts, entry["id"]),
            )
    data = repo.analytics("America/New_York", 7, now=now)
    by_day = {row["date"]: row for row in data["daily"]}
    assert by_day["2026-03-07"]["questions"] == by_day["2026-03-08"]["questions"] == 1
    assert by_day["2026-03-09"]["questions"] == 0
    with repo.connect() as conn:
        conn.execute("UPDATE sessions SET deleted_at=? WHERE id='lesson'", (now,))
    assert repo.analytics("America/New_York", 7, now=now)["sources"] == []


def _origin(review_id="r" * 32, revision=1, **changes):
    return {
        "schema": "aven.guided_check.v1",
        "kind": "guided_check",
        "review_id": review_id,
        "revision": revision,
        "aid": "none_offered",
        "reference_access": "retrievable",
        "exposure": "reviewed_reference",
        "delay_s": 43512.4,
        "preceded_by_native": False,
        **changes,
    }


def _outcome(repo, request_id):
    with repo.connect() as conn:
        row = conn.execute(
            "SELECT outcome_json FROM practice_review_events WHERE request_id=?", (request_id,)
        ).fetchone()
    return json.loads(row["outcome_json"])


def test_http_review_ignores_a_client_supplied_origin(bank):
    """AC-29: only the server-side port may label an event."""
    store, repo, client = bank
    entry = seed(store)
    payload = {
        "request_id": "submission_00000001",
        "version": 0,
        "rating": "again",
        "answer": "A",
        "origin": _origin(),
    }
    assert client.post(f"/practice/questions/{entry['id']}/review", json=payload).status_code == 200
    outcome = _outcome(repo, "submission_00000001")
    assert "origin" not in outcome
    assert (
        "origin"
        not in client.post(f"/practice/questions/{entry['id']}/review", json=payload).json()
    )
    assert repo.state(entry["id"])["last_review"]["origin"] is None


def test_review_stores_origin_only_when_given_and_replays_it(bank):
    store, repo, _ = bank
    entry = seed(store)
    plain = repo.review(entry["id"], "plain-request", 0, "again", "A")
    assert "origin" not in plain
    origin = _origin()
    stored = repo.review(entry["id"], "check-request", 1, "good", "B", origin=origin)
    assert stored["origin"] == origin
    assert _outcome(repo, "check-request")["origin"] == origin
    assert repo.review(entry["id"], "check-request", 2, "good", "B", origin=dict(origin)) == stored
    assert repo.state(entry["id"])["review_count"] == 2


def test_replay_with_a_different_or_missing_origin_conflicts(bank):
    """AC-30: a payload mismatch under an existing key is an integrity defect."""
    store, repo, _ = bank
    entry = seed(store)
    origin = _origin()
    repo.review(entry["id"], "check-request", 0, "good", "B", origin=origin)
    for other in (
        _origin(delay_s=1.0),
        _origin(revision=2),
        _origin(preceded_by_native=True),
        None,
    ):
        with pytest.raises(ReviewConflict):
            repo.review(entry["id"], "check-request", 1, "good", "B", origin=other)
    repo.review(entry["id"], "native-request", 1, "good", "B")
    with pytest.raises(ReviewConflict):
        repo.review(entry["id"], "native-request", 2, "good", "B", origin=origin)
    assert repo.state(entry["id"])["review_count"] == 2


def test_check_events_count_in_analytics_and_notebook_queue(bank):
    """AC-52 (analytics and notebook part): check events are the learner's own reviews."""
    store, repo, _ = bank
    entry = seed(store)
    now = time.time()
    repo.review(entry["id"], "native-first", 0, "again", "A", now=now - 60)
    repo.review(entry["id"], "check-event", 1, "good", "B", now=now - 30, origin=_origin())
    assert repo.analytics("UTC", 7, now=now)["totals"]["reviews"] == 2
    practice_view = asyncio.run(store.get_notebook_entry(entry["id"]))["practice"]
    assert (practice_view["last_answer"], practice_view["last_rating"]) == ("B", "good")


def test_read_check_item_is_read_only_and_reports_version_and_withdrawal(bank):
    store, repo, _ = bank
    entry = seed(store, explanation="Because 2 + 2 = 4")
    item = repo.read_check_item(entry["id"])
    assert item["question"] == "2 + 2?"
    assert item["question_type"] == "single_choice"
    assert json.loads(item["options_json"]) == {"A": "3", "B": "4"}
    assert (item["correct_answer"], item["explanation"]) == ("B", "Because 2 + 2 = 4")
    assert (item["withdrawn"], item["version"], item["last_review_at"]) == (False, 0, None)
    assert "session_workspace" in item
    repo.review(entry["id"], "native-first", 0, "again", "A", now=1000.0)
    item = repo.read_check_item(entry["id"])
    assert (item["version"], item["last_review_at"]) == (1, 1000.0)
    assert repo.read_check_item(entry["id"] + 99) is None
    with repo.connect() as conn:
        conn.execute("UPDATE sessions SET deleted_at=? WHERE id='lesson'", (2000.0,))
    assert repo.read_check_item(entry["id"])["withdrawn"] is True


def test_read_helpers_open_the_notebook_read_only(bank, tmp_path):
    store, repo, _ = bank
    entry = seed(store)
    readonly = PracticeStore(tmp_path / "missing.db")
    for call in (
        lambda: readonly.read_check_item(entry["id"]),
        lambda: readonly.read_native_reviews_since(entry["id"], 0.0, exclude_origin=("r" * 32, 1)),
        lambda: readonly.read_first_native_review_after(entry["id"], 0.0),
        lambda: readonly.read_event("anything"),
    ):
        with pytest.raises(sqlite3.OperationalError):
            call()
    assert not (tmp_path / "missing.db").exists()
    repo.review(entry["id"], "native-seed", 0, "good", "B", now=100.0)
    db = store.db_path
    before = (db.read_bytes(), db.stat().st_mtime_ns)
    mine = ("r" * 32, 1)
    assert repo.read_check_item(entry["id"])["question"] == "2 + 2?"
    assert repo.read_native_reviews_since(entry["id"], 0.0, exclude_origin=mine) == 100.0
    assert repo.read_first_native_review_after(entry["id"], 0.0)["reviewed_at"] == 100.0
    assert repo.read_event("native-seed")["entry_id"] == entry["id"]
    assert (db.read_bytes(), db.stat().st_mtime_ns) == before
    # A WAL reader may create empty -wal/-shm sidecars; nothing may be written to them.
    names = {p.name for p in db.parent.iterdir()}
    assert f"{db.name}-journal" not in names
    wal = db.parent / f"{db.name}-wal"
    assert not wal.exists() or wal.stat().st_size == 0


def test_read_native_reviews_since_requires_the_excluded_origin(bank):
    store, repo, _ = bank
    entry = seed(store)
    with pytest.raises(TypeError):
        repo.read_native_reviews_since(entry["id"], 0.0)
    with pytest.raises(TypeError):
        repo.read_native_reviews_since(entry["id"], 0.0, exclude_origin=None)


def test_read_native_reviews_since_ignores_the_same_revision_and_counts_another(bank):
    store, repo, _ = bank
    entry = seed(store)
    eid = entry["id"]
    mine = ("r" * 32, 1)
    assert repo.read_native_reviews_since(eid, 0.0, exclude_origin=mine) is None
    repo.review(eid, "own-check", 0, "good", "B", now=100.0, origin=_origin(*mine))
    assert repo.read_native_reviews_since(eid, 0.0, exclude_origin=mine) is None
    repo.review(eid, "other-revision", 1, "good", "B", now=200.0, origin=_origin("r" * 32, 2))
    assert repo.read_native_reviews_since(eid, 0.0, exclude_origin=mine) == 200.0
    repo.review(eid, "other-review", 2, "good", "B", now=250.0, origin=_origin("s" * 32, 1))
    assert repo.read_native_reviews_since(eid, 0.0, exclude_origin=mine) == 250.0
    repo.review(eid, "native-late", 3, "good", "B", now=300.0)
    assert repo.read_native_reviews_since(eid, 0.0, exclude_origin=mine) == 300.0
    assert repo.read_native_reviews_since(eid, 300.0, exclude_origin=mine) is None  # strictly after
    assert repo.read_native_reviews_since(eid, 150.0, exclude_origin=mine) == 300.0
    other_entry = seed(store, question_id="q2")
    assert repo.read_native_reviews_since(other_entry["id"], 0.0, exclude_origin=mine) is None


def test_read_first_native_review_after_skips_check_events(bank):
    store, repo, _ = bank
    entry = seed(store)
    eid = entry["id"]
    assert repo.read_first_native_review_after(eid, 0.0) is None
    repo.review(eid, "check", 0, "good", "B", now=100.0, origin=_origin())
    assert repo.read_first_native_review_after(eid, 0.0) is None
    repo.review(eid, "native-1", 1, "again", "A", now=200.0)
    repo.review(eid, "native-2", 2, "good", "B", now=300.0)
    assert repo.read_first_native_review_after(eid, 50.0) == {
        "reviewed_at": 200.0,
        "rating": "again",
        "correct": False,
    }
    assert repo.read_first_native_review_after(eid, 200.0) == {
        "reviewed_at": 300.0,
        "rating": "good",
        "correct": True,
    }
    assert repo.read_first_native_review_after(eid, 300.0) is None


def test_read_event_returns_the_stored_event_or_none(bank):
    store, repo, _ = bank
    entry = seed(store)
    assert repo.read_event("missing") is None
    origin = _origin()
    outcome = repo.review(entry["id"], "check-event", 0, "good", "B", now=123.0, origin=origin)
    event = repo.read_event("check-event")
    assert event == {
        "request_id": "check-event",
        "entry_id": entry["id"],
        "rating": "good",
        "answer": "B",
        "reviewed_at": 123.0,
        "outcome": outcome,
    }
    assert event["outcome"]["origin"] == origin


def test_state_exposes_a_reduced_last_review(bank):
    store, repo, _ = bank
    entry = seed(store)
    eid = entry["id"]
    assert repo.state(eid)["last_review"] is None
    repo.review(eid, "native-1", 0, "again", "A", now=100.0)
    assert repo.state(eid)["last_review"] == {
        "reviewed_at": 100.0,
        "rating": "again",
        "self_report": False,
        "origin": None,
    }
    repo.review(eid, "check", 1, "good", "B", now=200.0, origin=_origin())
    assert repo.state(eid)["last_review"] == {
        "reviewed_at": 200.0,
        "rating": "good",
        "self_report": False,
        "origin": {
            "kind": "guided_check",
            "aid": "none_offered",
            "reference_access": "retrievable",
            "delay_s": 43512.4,
        },
    }
    repo.review(eid, "self-rated", 2, "easy", "prose", now=300.0, self_report=True)
    assert repo.state(eid)["last_review"]["self_report"] is True
    # A question that was never enrolled still reports the key.
    assert repo.state(eid + 99)["last_review"] is None
