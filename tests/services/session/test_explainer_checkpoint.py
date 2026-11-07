"""I3 checkpoint proofs use real SQLite connections and controlled writer ordering."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import sqlite3
from threading import Barrier, Event
from types import SimpleNamespace

from pydantic import ValidationError
import pytest

from deeptutor.services.session.learning_experience import (
    CheckpointConflict,
    LearningExperienceDraft,
)
from deeptutor.services.session.sqlite_store import SQLiteSessionStore


def draft(session_id, state="not_started"):
    target = {
        "kind": "home_unit",
        "key": "unit-a",
        "revision": "source-v1",
        "source": {
            "sessionId": session_id,
            "messageId": "1",
            "unitId": "a",
            "revision": "source-v1",
        },
    }
    return {
        "v": 1,
        "mode": "quiet",
        "experience_id": "experience-a",
        "batch": {
            "sessionId": session_id,
            "messageId": "1",
            "turnId": "turn-a",
            "contentRevision": "batch-v1",
            "unitContract": "lu1",
            "displayedUnitIds": ["a"],
        },
        "return_unit": "unit-a",
        "units": [{"target": target, "state": state, "narration": None}],
    }


@pytest.mark.asyncio
async def test_cas_creates_increments_preserves_preferences_and_rejects_stale(tmp_path):
    store = SQLiteSessionStore(tmp_path / "checkpoint.db")
    sid = (await store.create_session())["id"]
    await store.update_session_preferences(sid, {"language": "de"})
    first = await store.compare_and_swap_learning_experience(sid, 0, draft(sid))
    second = await store.compare_and_swap_learning_experience(sid, 1, draft(sid, "uncertain"))
    assert first["revision"] == 1 and second["revision"] == 2
    with pytest.raises(CheckpointConflict) as error:
        await store.compare_and_swap_learning_experience(sid, 1, draft(sid, "completed"))
    assert error.value.current_revision == 2
    prefs = (await store.get_session(sid))["preferences"]
    assert prefs["language"] == "de" and prefs["learning_experience"] == second


def test_two_instances_concurrent_cas_has_exactly_one_winner(tmp_path):
    path = tmp_path / "checkpoint.db"
    stores = [SQLiteSessionStore(path), SQLiteSessionStore(path)]
    sid = stores[0]._create_session_sync()["id"]
    gate = Barrier(2)

    def write(store):
        gate.wait(timeout=10)
        try:
            return store._compare_and_swap_learning_experience_sync(sid, 0, draft(sid))
        except CheckpointConflict as error:
            return error

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, stores))
    assert sum(isinstance(result, dict) for result in results) == 1
    assert [
        result.current_revision for result in results if isinstance(result, CheckpointConflict)
    ] == [1]


@pytest.mark.asyncio
async def test_stale_whole_preference_snapshot_cannot_restore_checkpoint_or_lose_other_updates(
    tmp_path,
):
    path = tmp_path / "checkpoint.db"
    a, b = SQLiteSessionStore(path), SQLiteSessionStore(path)
    sid = (await a.create_session())["id"]
    await a.compare_and_swap_learning_experience(sid, 0, draft(sid))
    stale = deepcopy((await a.get_session(sid))["preferences"])
    await b.update_session_preferences(sid, {"reply_language": "de"})
    current = await b.compare_and_swap_learning_experience(sid, 1, draft(sid, "uncertain"))
    await a.update_session_preferences(sid, {**stale, "voice_autoplay": False})
    prefs = (await a.get_session(sid))["preferences"]
    assert prefs["learning_experience"] == current
    assert prefs["reply_language"] == "de" and prefs["voice_autoplay"] is False
    await a.update_session_preferences(sid, {"learning_experience": None})
    assert (await a.get_session(sid))["preferences"]["learning_experience"] == current


@pytest.mark.asyncio
async def test_generic_and_import_writers_cannot_create_checkpoint(tmp_path):
    store = SQLiteSessionStore(tmp_path / "checkpoint.db")
    sid = (await store.create_session())["id"]
    await store.update_session_preferences(
        sid, {"learning_experience": {"v": 99}, "ordinary": True}
    )
    assert "learning_experience" not in (await store.get_session(sid))["preferences"]
    await store.import_session(
        "imported_example",
        "Imported",
        1,
        1,
        {"learning_experience": {"v": 99}, "import": {"source": "test"}},
        [],
    )
    assert "learning_experience" not in (await store.get_session("imported_example"))["preferences"]


@pytest.mark.parametrize("family", ["generic", "migration", "import"])
def test_whole_preference_writers_acquire_sqlite_writer_before_read(tmp_path, monkeypatch, family):
    """Hold CAS's write transaction, start another writer, then release it.

    The traced SELECT must run only after our revision-two commit; a deferred
    read/modify/write would read revision one and later overwrite revision two.
    """
    path = tmp_path / "checkpoint.db"
    a, b = SQLiteSessionStore(path), SQLiteSessionStore(path)
    sid = a._create_session_sync()["id"]
    first = a._compare_and_swap_learning_experience_sync(sid, 0, draft(sid))
    stale = {"learning_experience": first, "import": {"agent_id": "new-agent"}}
    connected, allow_begin = Event(), Event()
    original_connect = b._connect
    from contextlib import contextmanager

    @contextmanager
    def instrumented_connect():
        with original_connect() as conn:

            def trace(statement):
                if statement.upper().startswith("BEGIN IMMEDIATE"):
                    connected.set()
                    assert allow_begin.wait(10)

            conn.set_trace_callback(trace)
            yield conn

    monkeypatch.setattr(b, "_connect", instrumented_connect)
    with a._connect() as conn, ThreadPoolExecutor(max_workers=1) as pool:
        conn.execute("BEGIN IMMEDIATE")
        if family == "generic":
            future = pool.submit(
                b._update_session_preferences_sync, sid, {**stale, "ordinary": "new"}
            )
        elif family == "migration":
            conn.execute(
                "UPDATE sessions SET preferences_json=? WHERE id=?",
                (
                    json.dumps(
                        {
                            "learning_experience": first,
                            "capability": "mastery_path",
                            "mastery_path_id": "path",
                        }
                    ),
                    sid,
                ),
            )
            future = pool.submit(b._migrate_workspace_preferences_sync)
        else:
            future = pool.submit(b._import_session_sync, sid, "ignored", 1, 1, stale, [])
        try:
            assert connected.wait(10), "writer did not acquire BEGIN IMMEDIATE before its read"
            current = {**draft(sid, "uncertain"), "revision": 2}
            prefs = json.loads(
                conn.execute("SELECT preferences_json FROM sessions WHERE id=?", (sid,)).fetchone()[
                    0
                ]
            )
            conn.execute(
                "UPDATE sessions SET preferences_json=? WHERE id=?",
                (
                    json.dumps({**prefs, "learning_experience": current, "unrelated": "survives"}),
                    sid,
                ),
            )
            conn.commit()
        finally:
            allow_begin.set()
        future.result(timeout=15)
    prefs = a._get_session_sync(sid)["preferences"]
    assert prefs["learning_experience"] == current and prefs["unrelated"] == "survives"
    if family == "generic":
        assert prefs["ordinary"] == "new"
    elif family == "migration":
        assert prefs["workspace_mode"] == "mastery_path"
    else:
        assert prefs["import"]["agent_id"] == "new-agent"


@pytest.mark.asyncio
async def test_write_failure_rolls_back_and_same_revision_can_recover(tmp_path):
    path = tmp_path / "checkpoint.db"
    store = SQLiteSessionStore(path)
    sid = (await store.create_session())["id"]
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TRIGGER fail_checkpoint BEFORE UPDATE ON sessions BEGIN SELECT RAISE(ABORT, 'write failed'); END"
        )
    with pytest.raises(sqlite3.IntegrityError, match="write failed"):
        await store.compare_and_swap_learning_experience(sid, 0, draft(sid))
    assert "learning_experience" not in (await store.get_session(sid))["preferences"]
    with sqlite3.connect(path) as conn:
        conn.execute("DROP TRIGGER fail_checkpoint")
    assert (await store.compare_and_swap_learning_experience(sid, 0, draft(sid)))["revision"] == 1


@pytest.mark.asyncio
async def test_unknown_existing_version_never_resets_to_zero_and_generic_writer_preserves_it(
    tmp_path,
):
    path = tmp_path / "checkpoint.db"
    store = SQLiteSessionStore(path)
    sid = (await store.create_session())["id"]
    unknown = {"v": 99, "revision": 12}
    with sqlite3.connect(path) as conn:
        conn.execute(
            "UPDATE sessions SET preferences_json=? WHERE id=?",
            (json.dumps({"learning_experience": unknown}), sid),
        )
    with pytest.raises(CheckpointConflict) as error:
        await store.compare_and_swap_learning_experience(sid, 0, draft(sid))
    assert error.value.current_revision is None
    await store.update_session_preferences(sid, {"learning_experience": None, "ordinary": True})
    assert (await store.get_session(sid))["preferences"]["learning_experience"] == unknown


@pytest.mark.asyncio
async def test_explicit_exit_uses_cas_and_cannot_be_undone_by_stale_write(tmp_path):
    store = SQLiteSessionStore(tmp_path / "checkpoint.db")
    sid = (await store.create_session())["id"]
    await store.compare_and_swap_learning_experience(sid, 0, draft(sid))
    exit_state = {
        "v": 1,
        "mode": "default",
        "experience_id": "experience-a",
        "batch": None,
        "return_unit": None,
        "units": [],
    }
    assert (await store.compare_and_swap_learning_experience(sid, 1, exit_state))[
        "mode"
    ] == "default"
    with pytest.raises(CheckpointConflict):
        await store.compare_and_swap_learning_experience(sid, 1, draft(sid))


@pytest.mark.asyncio
async def test_checkpoint_scope_and_batch_root_are_enforced_inside_transaction(
    tmp_path, monkeypatch
):
    from deeptutor.services.workspace import context

    scope = {"workspace_id": "a"}
    monkeypatch.setattr(context, "get_workspace_scope", lambda: SimpleNamespace(**scope))
    store = SQLiteSessionStore(tmp_path / "checkpoint.db")
    sid = (await store.create_session())["id"]
    with pytest.raises(ValueError, match="session"):
        await store.compare_and_swap_learning_experience(sid, 0, draft("another-session"))
    scope["workspace_id"] = "b"
    with pytest.raises(KeyError):
        await store.compare_and_swap_learning_experience(sid, 0, draft(sid))
    assert "learning_experience" not in (await store.get_session(sid))["preferences"]


@pytest.mark.parametrize(
    "change",
    [
        {"v": 2},
        {"v": True},
        {"v": 1.0},
        {"playing": True},
        {"units": [{}] * 129},
        {"mode": "unknown"},
        {"return_unit": "missing"},
        {"experience_id": ""},
    ],
)
def test_checkpoint_schema_rejects_unknown_or_unbounded_state(change):
    with pytest.raises(ValidationError):
        LearningExperienceDraft.model_validate({**draft("session"), **change})


def test_checkpoint_serialized_size_is_bounded_in_utf8_not_characters():
    value = draft("session")
    value["return_unit"] = "0"
    value["units"] = []
    value["batch"]["displayedUnitIds"] = []
    for index in range(50):
        unit = deepcopy(draft("session")["units"][0])
        unit["target"]["key"] = str(index)
        unit["target"]["source"]["unitId"] = str(index)
        unit["target"]["revision"] = "界" * 512
        unit["target"]["source"]["revision"] = "界" * 512
        value["units"].append(unit)
        value["batch"]["displayedUnitIds"].append(str(index))
    with pytest.raises(ValidationError, match="64 KiB"):
        LearningExperienceDraft.model_validate(value)
