"""Exercise review source authority against the real conversation store."""

from __future__ import annotations

import pytest

from deeptutor.app.study_review_source import (
    StudySourceUnavailable,
    resolve_study_review_source,
)
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.workspace.context import WorkspaceScope, workspace_context


@pytest.fixture
def store(tmp_path):
    return SQLiteSessionStore(tmp_path / "conversations.sqlite")


async def _session(store, workspace_id="science"):
    with workspace_context(
        WorkspaceScope(workspace_id, store.db_path.parent, store.db_path.parent)
    ):
        return (await store.create_session(title="Private chapter"))["id"]


async def _turn(store, session_id, question, answer, *, status="completed"):
    turn_id = (await store.begin_turn(session_id, "chat"))["id"]
    user_id = await store.add_message(session_id, "user", question, metadata={"turn_id": turn_id})
    assistant_id = await store.add_message(
        session_id, "assistant", answer, parent_message_id=user_id
    )
    assert await store.link_turn_message(turn_id, assistant_id)
    if status != "running":
        assert await store.transition_turn(turn_id, status, expected_status="running")
    return user_id, assistant_id


@pytest.mark.asyncio
async def test_picker_exposes_only_settled_text_and_no_private_row_metadata(store):
    sid = await _session(store)
    question, answer = await _turn(store, sid, "  What is ATP?  ", "A cell's energy carrier.")
    failed_question, failed_answer = await _turn(
        store, sid, "What is ADP?", "failed answer", status="failed"
    )
    active_question, active_answer = await _turn(
        store, sid, "Waiting question", "uncommitted answer", status="running"
    )
    await store.add_message(sid, "user", " \n ")
    await store.add_message(sid, "tool", "private tool result")
    leaf = await store.add_message(
        sid, "assistant", "unfinished answer", metadata={"turn_status": "completed"}
    )

    source = await resolve_study_review_source(store, "science", sid)

    assert source["branch_id"] == leaf
    assert source["source_title"] == "Private chapter"
    assert source["session_id"] == sid
    assert [(row["id"], row["text"]) for row in source["messages"]] == [
        (question, "  What is ATP?  "),
        (answer, "A cell's energy carrier."),
        (failed_question, "What is ADP?"),
    ]
    assert all(set(row) == {"id", "role", "text", "created_at"} for row in source["messages"])
    for ineligible_id in (failed_answer, active_question, active_answer, leaf):
        with pytest.raises(StudySourceUnavailable) as error:
            await resolve_study_review_source(store, "science", sid, message_ids=[ineligible_id])
        assert error.value.code == "unavailable"


@pytest.mark.asyncio
async def test_foreign_scope_and_invalid_branch_reveal_no_source(store):
    sid = await _session(store)
    first = await store.add_message(sid, "user", "original")
    sibling = await store.add_message(sid, "user", "a sibling", parent_message_id=None)
    foreign = await _session(store, "other")
    foreign_message = await store.add_message(foreign, "user", "private foreign content")

    for workspace_id, branch_id, ids in (
        ("other", first, [first]),
        ("science", foreign_message, [first]),
        ("science", -3, [first]),
        ("science", sibling, [first]),
    ):
        with pytest.raises(StudySourceUnavailable) as error:
            await resolve_study_review_source(
                store, workspace_id, sid, branch_id=branch_id, message_ids=ids
            )
        assert error.value.code == "unavailable"
        assert "Private chapter" not in str(error.value)
        assert "original" not in str(error.value)


@pytest.mark.asyncio
async def test_digest_uses_ordered_pinned_text_and_ignores_unrelated_appends(store):
    sid = await _session(store)
    question, answer = await _turn(store, sid, "Question", "Answer")
    initial = await resolve_study_review_source(
        store, "science", sid, message_ids=[answer, question]
    )
    assert initial["message_ids"] == [question, answer]
    assert initial["branch_id"] == answer
    assert not initial["older_source"]

    await store.add_message(sid, "user", "Unselected follow-up.")
    assert await store.update_session_title(sid, "Renamed chapter")
    after_append = await resolve_study_review_source(
        store, "science", sid, branch_id=answer, message_ids=[question, answer]
    )
    assert after_append["source_title"] == "Renamed chapter"
    assert after_append["digest"] == initial["digest"]
    assert not after_append["older_source"]

    await store.add_message(sid, "user", "New branch.", parent_message_id=question)
    old_branch = await resolve_study_review_source(
        store, "science", sid, branch_id=answer, message_ids=[question, answer]
    )
    assert old_branch["digest"] == initial["digest"]
    assert old_branch["older_source"]

    with store._connect() as conn:
        conn.execute("UPDATE messages SET content = ? WHERE id = ?", ("Revised answer", answer))
    after_edit = await resolve_study_review_source(
        store, "science", sid, branch_id=answer, message_ids=[question, answer]
    )
    assert after_edit["digest"] != initial["digest"]
    assert after_edit["messages"][-1]["text"] == "Revised answer"


@pytest.mark.asyncio
async def test_deleted_selection_and_confirmed_soft_delete_are_withdrawn(store):
    sid = await _session(store)
    _, answer = await _turn(store, sid, "Source question", "Source response")
    retained = await store.add_message(sid, "user", "Unrelated retained message.")
    assert (await store.delete_turn_by_message(sid, answer))["deleted"]
    with pytest.raises(StudySourceUnavailable) as deleted:
        await resolve_study_review_source(
            store, "science", sid, branch_id=retained, message_ids=[answer]
        )
    assert deleted.value.code == "withdrawn"

    assert await store.soft_delete_session(sid)
    with pytest.raises(StudySourceUnavailable) as withdrawn:
        await resolve_study_review_source(store, "science", sid)
    assert withdrawn.value.code == "withdrawn"

    with pytest.raises(StudySourceUnavailable) as foreign:
        await resolve_study_review_source(store, "other", sid)
    assert foreign.value.code == "unavailable"

    assert await store.delete_session(sid)
    with pytest.raises(StudySourceUnavailable) as no_authorized_tombstone:
        await resolve_study_review_source(store, "science", sid)
    assert no_authorized_tombstone.value.code == "unavailable"


@pytest.mark.asyncio
async def test_scope_revocation_during_read_hides_authorized_snapshot(store, monkeypatch):
    sid = await _session(store)
    _, answer = await _turn(store, sid, "Question", "Private answer")
    original_path = store.get_message_path

    async def move_session(session_id, leaf_id):
        path = await original_path(session_id, leaf_id)
        assert await store.update_session_preferences(session_id, {"workspace_id": "other"})
        return path

    monkeypatch.setattr(store, "get_message_path", move_session)
    with pytest.raises(StudySourceUnavailable) as error:
        await resolve_study_review_source(store, "science", sid, message_ids=[answer])
    assert error.value.code == "unavailable"


@pytest.mark.asyncio
async def test_store_error_is_unknown_and_hides_private_detail(store, monkeypatch):
    sid = await _session(store)
    _, answer = await _turn(store, sid, "Question", "Private answer")

    async def denied(*args):
        raise OSError("Private answer in an unavailable store")

    monkeypatch.setattr(store, "get_message_path", denied)
    for session_id in (sid, "not found"):
        with pytest.raises(StudySourceUnavailable) as error:
            await resolve_study_review_source(store, "science", session_id, message_ids=[answer])
        assert error.value.code == "unavailable"
        assert "Private answer" not in str(error.value)


@pytest.mark.asyncio
async def test_picker_window_and_selection_limits_are_enforced_without_truncation(store):
    sid = await _session(store)
    messages = [await store.add_message(sid, "user", f"Example {number}") for number in range(65)]
    picker = await resolve_study_review_source(store, "science", sid)
    assert [row["id"] for row in picker["messages"]] == messages[-60:]

    exact_text = "晚" * 64_000
    exact_size = await store.add_message(sid, "user", exact_text)
    accepted = await resolve_study_review_source(store, "science", sid, message_ids=[exact_size])
    assert accepted["messages"][0]["text"] == exact_text

    for ids in (
        [],
        messages[-21:],
        [True],
        [0],
        [exact_size, exact_size],
        [exact_size, messages[-1]],
    ):
        with pytest.raises(StudySourceUnavailable) as error:
            await resolve_study_review_source(store, "science", sid, message_ids=ids)
        assert error.value.code == "unavailable"
