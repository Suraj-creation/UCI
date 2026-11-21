"""Lesson mode is per conversation, and Continue is gated on the server (OD1, TP4.4)."""

from __future__ import annotations

import pytest

from deeptutor.services.config import runtime_settings
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.session.turn_runtime import TurnRuntimeManager


@pytest.mark.asyncio
async def test_lesson_mode_follows_the_conversation_and_continue_is_gated(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    store = SQLiteSessionStore(tmp_path / "lesson-mode.db")
    runtime = TurnRuntimeManager(store)
    seen: list[tuple[bool, object]] = []
    flags = {"explorations": True, "reader": True, "generation": True}
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)

    async def capture_turn(execution) -> None:
        seen.append((execution.payload["_lesson_mode"], execution.payload.get("lesson_continue")))
        await store.transition_turn(execution.turn_id, "completed")

    monkeypatch.setattr(runtime, "_run_turn", capture_turn)

    async def send(session_id: str | None, **extra) -> str:
        session, turn = await runtime.start_turn(
            {"session_id": session_id, "content": "hi", **extra}
        )
        await runtime._executions[turn["id"]].task
        return session["id"]

    cont = {"lesson_continue": {"stretch_message_id": 1}}
    lesson = await send(None)
    # Not opted in: no lesson mode, and a Continue is dropped.
    await send(lesson, **cont)
    await store.update_session_preferences(lesson, {"lesson_mode": True})
    # Opted in: every later turn of this conversation, including a Continue.
    await send(lesson, **cont)
    # A new conversation starts without lesson mode.
    other = await send(None)
    # Generation off: lesson mode is still reported, but Continue is dropped.
    flags["generation"] = False
    await send(lesson, **cont)

    assert other != lesson
    assert seen == [
        (False, None),
        (False, None),
        (True, {"stretch_message_id": 1}),
        (False, None),
        (True, None),
    ]


@pytest.mark.asyncio
async def test_explicit_lesson_start_turns_on_lesson_mode_only_when_allowed(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    store = SQLiteSessionStore(tmp_path / "lesson-start.db")
    runtime = TurnRuntimeManager(store)
    seen: list[tuple[bool, bool]] = []
    flags = {"explorations": True, "reader": True, "generation": True}
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)

    async def capture_turn(execution) -> None:
        seen.append(
            (execution.payload["_lesson_mode"], bool(execution.payload.get("lesson_start")))
        )
        await store.transition_turn(execution.turn_id, "completed")

    monkeypatch.setattr(runtime, "_run_turn", capture_turn)

    async def send(session_id: str | None, **extra) -> str:
        session, turn = await runtime.start_turn(
            {"session_id": session_id, "content": "Teach me SQL joins", **extra}
        )
        await runtime._executions[turn["id"]].task
        return session["id"]

    # Generation off: the action is ignored and the conversation stays ordinary.
    flags["generation"] = False
    off = await send(None, lesson_start=True)
    assert not (await store.get_session(off))["preferences"].get("lesson_mode")
    # Generation on: the same request starts a lesson and persists lesson mode.
    flags["generation"] = True
    on = await send(None, lesson_start=True)
    assert (await store.get_session(on))["preferences"]["lesson_mode"] is True
    # An ordinary typed turn never sets it.
    plain = await send(None)
    assert not (await store.get_session(plain))["preferences"].get("lesson_mode")
    # Not in mastery mode.
    mastery = await send(None, lesson_start=True, workspace_mode="mastery_path")
    assert not (await store.get_session(mastery))["preferences"].get("lesson_mode")
    assert seen == [(False, False), (True, True), (False, False), (False, False)]
    # The request snapshot keeps the intent, so a regenerate repeats it.
    from deeptutor.services.session._turn_runtime_shared import _request_snapshot_metadata
    from deeptutor.services.session.turns.request_preparer import _REPLAY_SNAPSHOT_FIELDS

    snapshot_kwargs = {
        "content": "Teach me SQL joins",
        "capability": "chat",
        "config": {},
        "attachments": [],
        "notebook_references": [],
        "history_references": [],
        "partner_group_references": [],
        "question_notebook_references": [],
        "book_references": [],
        "persona": "",
        "memory_references": [],
        "llm_selection": None,
    }
    started = _request_snapshot_metadata(payload={"lesson_start": True}, **snapshot_kwargs)
    plain_snapshot = _request_snapshot_metadata(payload={}, **snapshot_kwargs)
    assert '"lessonStart": True' in repr(started).replace("'", '"')
    assert "lessonStart" not in repr(plain_snapshot)
    assert _REPLAY_SNAPSHOT_FIELDS["lesson_start"] == "lessonStart"

    intent = {"experience_id": "experience", "intent_id": "question", "epoch": 1}
    quiet = _request_snapshot_metadata(
        payload={"lesson_start": True, "_learning_mode": "quiet", "explanation_intent": intent},
        **snapshot_kwargs,
    )
    assert quiet["request_snapshot"]["learningMode"] == "quiet"
    assert quiet["request_snapshot"]["explanationIntent"] == intent
    assert (
        "learningMode"
        not in _request_snapshot_metadata(payload={"learning_mode": "quiet"}, **snapshot_kwargs)[
            "request_snapshot"
        ]
    )
    assert "explanation_intent" not in _REPLAY_SNAPSHOT_FIELDS
    assert "learning_mode" not in _REPLAY_SNAPSHOT_FIELDS
