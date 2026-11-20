"""The explainer fence and preference commit share SQLite admission ordering."""

from __future__ import annotations

import asyncio
import sqlite3
from types import SimpleNamespace

import pytest

from deeptutor.runtime.coordination.memory import MemoryCoordinator
from deeptutor.services.session.protocol import ActiveTurnConflict
from deeptutor.services.session.sqlite_store import SQLiteSessionStore


@pytest.mark.asyncio
async def test_unknown_first_submission_retirement_reserves_only_one_empty_session(tmp_path):
    path = tmp_path / "retirement.db"
    stores = [SQLiteSessionStore(path) for _ in range(2)]

    receipts = await asyncio.gather(
        *(store.retire_submission("delayed-first", "retire-first") for store in stores)
    )

    session_id = receipts[0]["session_id"]
    assert receipts == [
        {"session_id": session_id, "turn_id": None},
        {"session_id": session_id, "turn_id": None},
    ]
    assert len(await stores[0].list_sessions()) == 1
    assert await stores[0].get_messages(session_id) == []
    with sqlite3.connect(path) as conn:
        assert conn.execute(
            "SELECT request_digest, turn_id, superseded_by FROM turn_submissions"
        ).fetchall() == [("", None, "retired:retire-first")]
    with pytest.raises(RuntimeError, match="superseded"):
        await stores[1].reserve_submission("delayed-first", "old-digest")
    with pytest.raises(RuntimeError, match="superseded"):
        await stores[1].begin_turn(session_id, submission_id="delayed-first")


@pytest.mark.asyncio
async def test_retirement_keeps_admitted_turn_and_branch_history(tmp_path):
    store = SQLiteSessionStore(tmp_path / "retirement.db")
    session_id = await store.reserve_submission("old", "old-digest")
    turn = await store.begin_turn(session_id, submission_id="old")
    user_id = await store.add_message(session_id, "user", "Old question")
    await store.add_message(session_id, "assistant", "Old answer", parent_message_id=user_id)
    await store.transition_turn(turn["id"], "completed")
    messages = await store.get_messages(session_id)

    receipt = await store.retire_submission("old", "retire-old", session_id)

    assert receipt == {"session_id": session_id, "turn_id": turn["id"]}
    assert await store.retire_submission("old", "retire-old") == receipt
    assert await store.get_messages(session_id) == messages
    assert (await store.get_turn(turn["id"]))["status"] == "completed"


@pytest.mark.asyncio
async def test_different_retirement_id_cannot_replace_an_existing_fence(tmp_path):
    store = SQLiteSessionStore(tmp_path / "retirement.db")
    receipt = await store.retire_submission("old", "stable-retirement")

    with pytest.raises(RuntimeError, match="already superseded"):
        await store.retire_submission("old", "another-retirement")

    assert await store.retire_submission("old", "stable-retirement") == receipt
    assert len(await store.list_sessions()) == 1


@pytest.mark.asyncio
async def test_retirement_conflict_never_follows_an_edit_replacement(tmp_path):
    store = SQLiteSessionStore(tmp_path / "retirement.db")
    replacement = await store.replace_submission("old", "replacement", "new-digest")
    session_id = replacement["session_id"]
    turn = await store.begin_turn(session_id, submission_id="replacement")

    with pytest.raises(RuntimeError, match="already superseded"):
        await store.retire_submission("old", "retire-old")

    assert await store.reserve_submission("replacement", "new-digest") == session_id
    assert (await store.get_turn(turn["id"]))["status"] == "running"


@pytest.mark.asyncio
async def test_retirement_marker_that_names_a_replacement_fails_closed(tmp_path):
    store = SQLiteSessionStore(tmp_path / "retirement.db")
    replacement = await store.replace_submission("old", "retired:retire-old", "new-digest")

    with pytest.raises(RuntimeError, match="already superseded"):
        await store.retire_submission("old", "retire-old")

    assert (
        await store.reserve_submission("retired:retire-old", "new-digest")
        == replacement["session_id"]
    )
    assert await store.submission_turn("retired:retire-old") is None


@pytest.mark.asyncio
async def test_retirement_rejects_scope_and_session_mismatches_without_tombstones(
    tmp_path, monkeypatch
):
    from deeptutor.services.workspace import context

    scope = {"workspace_id": "workspace-a"}
    monkeypatch.setattr(context, "get_workspace_scope", lambda: SimpleNamespace(**scope))
    path = tmp_path / "retirement.db"
    store = SQLiteSessionStore(path)
    session_id = await store.reserve_submission("original", "digest")
    other = await store.create_session()
    with pytest.raises(RuntimeError, match="another conversation"):
        await store.retire_submission("original", "retire-original", other["id"])
    scope["workspace_id"] = "workspace-b"

    with pytest.raises(RuntimeError, match="workspace"):
        await store.retire_submission("original", "retire-original")
    with pytest.raises(RuntimeError, match="workspace"):
        await store.retire_submission("unknown", "retire-unknown", session_id)
    with pytest.raises(RuntimeError, match="workspace"):
        await store.begin_explainer_turn(
            session_id, submission_id="original", preference_patch={"language": "de"}
        )

    with sqlite3.connect(path) as conn:
        assert conn.execute(
            "SELECT client_submission_id, superseded_by, turn_id FROM turn_submissions"
        ).fetchall() == [("original", None, None)]
        assert conn.execute("SELECT COUNT(*) FROM turns").fetchone()[0] == 0
    assert len(await store.list_sessions()) == 2


@pytest.mark.asyncio
async def test_guarded_admission_requires_a_reservation(tmp_path):
    store = SQLiteSessionStore(tmp_path / "retirement.db")
    session = await store.create_session()

    with pytest.raises(RuntimeError, match="reserved"):
        await store.begin_explainer_turn(
            session["id"], submission_id="unknown", preference_patch={"language": "de"}
        )

    assert await store.get_active_turn(session["id"]) is None
    assert (await store.get_session(session["id"]))["preferences"] == session["preferences"]


@pytest.mark.asyncio
async def test_prebegin_lease_does_not_allow_retired_a_to_write_after_c(tmp_path):
    path = tmp_path / "retirement.db"
    old_store, current_store = (SQLiteSessionStore(path) for _ in range(2))
    coordinator = MemoryCoordinator()
    session_id = await old_store.reserve_submission("a", "a-digest")
    old_lease = await coordinator.acquire_turn("turn-a", session_id, "old-worker")
    assert old_lease is not None
    try:
        assert await current_store.retire_submission("a", "retire-a") == {
            "session_id": session_id,
            "turn_id": None,
        }
        # No turn-id receipt asserts nothing about this already acquired lease.
        assert await coordinator.acquire_turn("turn-c", session_id, "current-worker") is None
        assert await coordinator.release_turn(old_lease)
        await current_store.reserve_submission("c", "c-digest", session_id)
        current_lease = await coordinator.acquire_turn("turn-c", session_id, "current-worker")
        assert current_lease is not None
        try:
            turn = await current_store.begin_explainer_turn(
                session_id,
                submission_id="c",
                turn_id=current_lease.turn_id,
                owner_id=current_lease.owner_id,
                fencing_token=current_lease.fencing_token,
                preference_patch={"language": "fr", "exploration_anchor": {"source": "c"}},
            )
            await current_store.transition_turn(turn["id"], "completed")
        finally:
            assert await coordinator.release_turn(current_lease)
        late_lease = await coordinator.acquire_turn("late-a", session_id, "old-worker")
        assert late_lease is not None
        try:
            with pytest.raises(RuntimeError, match="superseded"):
                await old_store.begin_explainer_turn(
                    session_id,
                    submission_id="a",
                    turn_id=late_lease.turn_id,
                    owner_id=late_lease.owner_id,
                    fencing_token=late_lease.fencing_token,
                    preference_patch={"language": "de", "exploration_anchor": {"source": "a"}},
                )
        finally:
            assert await coordinator.release_turn(late_lease)
        preferences = (await current_store.get_session(session_id))["preferences"]
        assert preferences["language"] == "fr"
        assert preferences["exploration_anchor"] == {"source": "c"}
        assert await current_store.submission_turn("a") is None
        assert await coordinator.get_lease("turn-a") is None
        assert await coordinator.get_lease("late-a") is None
        assert await coordinator.get_lease("turn-c") is None
    finally:
        await coordinator.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["running", "completed"])
async def test_guarded_replay_does_not_apply_a_new_preference_patch(tmp_path, status):
    path = tmp_path / "retirement.db"
    first, second = (SQLiteSessionStore(path) for _ in range(2))
    session_id = await first.reserve_submission("same", "same-digest")
    turn = await first.begin_explainer_turn(
        session_id, submission_id="same", preference_patch={"language": "fr"}
    )
    if status == "completed":
        await first.transition_turn(turn["id"], status)

    replay = await second.begin_explainer_turn(
        session_id, submission_id="same", preference_patch={"language": "de"}
    )

    assert replay["id"] == turn["id"]
    assert replay["_submission_replay"] is True
    assert (await first.get_session(session_id))["preferences"]["language"] == "fr"


@pytest.mark.asyncio
async def test_busy_guarded_admission_commits_no_preference_patch(tmp_path):
    store = SQLiteSessionStore(tmp_path / "retirement.db")
    session_id = await store.reserve_submission("first", "first-digest")
    turn = await store.begin_explainer_turn(
        session_id, submission_id="first", preference_patch={"language": "fr"}
    )
    await store.reserve_submission("second", "second-digest", session_id)

    with pytest.raises(ActiveTurnConflict) as conflict:
        await store.begin_explainer_turn(
            session_id, submission_id="second", preference_patch={"language": "de"}
        )

    assert conflict.value.turn_id == turn["id"]
    assert await store.submission_turn("second") is None
    assert (await store.get_session(session_id))["preferences"]["language"] == "fr"


@pytest.mark.asyncio
async def test_guarded_patch_uses_current_dependencies_and_preserves_bound_anchor(tmp_path):
    path = tmp_path / "retirement.db"
    first, second = (SQLiteSessionStore(path) for _ in range(2))
    session_id = await first.reserve_submission("new", "new-digest")
    await second.update_session_preferences(
        session_id,
        {
            "exploration_anchor": {"source": "bound"},
            "knowledge_bases": ["old-selection"],
            "workspace_dependencies": {"knowledge_bases": ["historical"]},
            "lesson_mode": True,
        },
    )

    await first.begin_explainer_turn(
        session_id,
        submission_id="new",
        preference_patch={
            "exploration_anchor": {"source": "stale-preflight"},
            "knowledge_bases": ["new-selection"],
            "workspace_dependencies": {"knowledge_bases": ["new-selection"]},
        },
    )

    preferences = (await second.get_session(session_id))["preferences"]
    assert preferences["exploration_anchor"] == {"source": "bound"}
    assert preferences["knowledge_bases"] == ["new-selection"]
    assert preferences["workspace_dependencies"]["knowledge_bases"] == [
        "historical",
        "old-selection",
        "new-selection",
    ]
    assert preferences["lesson_mode"] is True


@pytest.mark.asyncio
async def test_preference_write_failure_rolls_back_admission_and_binding(tmp_path):
    path = tmp_path / "retirement.db"
    store = SQLiteSessionStore(path)
    session_id = await store.reserve_submission("new", "new-digest")
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TRIGGER reject_preference BEFORE UPDATE OF preferences_json ON sessions "
            "BEGIN SELECT RAISE(ABORT, 'controlled preference failure'); END"
        )

    with pytest.raises(sqlite3.IntegrityError, match="controlled preference failure"):
        await store.begin_explainer_turn(
            session_id, submission_id="new", preference_patch={"language": "de"}
        )

    assert await store.submission_turn("new") is None
    assert await store.get_active_turn(session_id) is None
    assert "language" not in (await store.get_session(session_id))["preferences"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid", ["retired", "completed", "owner", "token", "turn", "session", "workspace"]
)
async def test_guarded_local_effect_rejects_changed_admission(tmp_path, monkeypatch, invalid):
    from deeptutor.services.workspace import context

    store = SQLiteSessionStore(tmp_path / "effects.db")
    session_id = await store.reserve_submission("original", "digest")
    turn = await store.begin_explainer_turn(
        session_id, submission_id="original", owner_id="worker", fencing_token=7
    )
    arguments = {
        "submission_id": "original",
        "turn_id": turn["id"],
        "owner_id": "worker",
        "fencing_token": 7,
    }
    if invalid == "retired":
        await store.retire_submission("original", "retire-original")
    elif invalid == "completed":
        await store.transition_turn(turn["id"], "completed")
    elif invalid == "owner":
        arguments["owner_id"] = "other-worker"
    elif invalid == "token":
        arguments["fencing_token"] = 8
    elif invalid == "turn":
        arguments["turn_id"] = "another-turn"
    elif invalid == "session":
        session_id = (await store.create_session())["id"]
    elif invalid == "workspace":
        monkeypatch.setattr(
            context, "get_workspace_scope", lambda: SimpleNamespace(workspace_id="other-workspace")
        )
    effects = []
    with pytest.raises(RuntimeError):
        await store.run_explainer_admission_effect(
            session_id, **arguments, effect=lambda: effects.append("written")
        )
    assert effects == []


@pytest.mark.asyncio
async def test_guarded_local_effect_accepts_exact_active_owned_admission(tmp_path):
    store = SQLiteSessionStore(tmp_path / "effects.db")
    session_id = await store.reserve_submission("original", "digest")
    turn = await store.begin_explainer_turn(
        session_id, submission_id="original", owner_id="worker", fencing_token=7
    )
    effects = []
    await store.run_explainer_admission_effect(
        session_id,
        submission_id="original",
        turn_id=turn["id"],
        owner_id="worker",
        fencing_token=7,
        effect=lambda: effects.append("written"),
    )
    assert effects == ["written"]
