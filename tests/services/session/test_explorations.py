"""Selection Tutor exploration anchors and states (spec/egm/design_draft.md TP3, PR1)."""

from __future__ import annotations

import asyncio

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import sessions as sessions_router
from deeptutor.services.config import runtime_settings
from deeptutor.services.session import explorations
from deeptutor.services.session._turn_runtime_shared import _extract_selection_tutor_context
from deeptutor.services.session.sqlite_store import SQLiteSessionStore

UNIT_HASH = "a" * 64


def _flags(monkeypatch: pytest.MonkeyPatch, explorations_on: bool) -> None:
    monkeypatch.setattr(
        runtime_settings,
        "lesson_flags",
        lambda: {"explorations": explorations_on, "reader": False, "generation": False},
    )


def test_lesson_flags_defaults_and_env_override(tmp_path, monkeypatch) -> None:
    # Supported lesson features default on; typed figures are the opt-in exception.
    service = runtime_settings.RuntimeSettingsService(tmp_path, process_env={})
    assert service.load_system()["lesson_experience"] == {
        "explorations": True,
        "reader": True,
        "generation": True,
        "selection_actions": True,
        "explainer": True,
        "quiet": True,
        "interactive": True,
        "figures": False,
        "living_document": True,
    }
    overridden = runtime_settings.RuntimeSettingsService(
        tmp_path,
        process_env={"DEEPTUTOR_LESSON_EXPLORATIONS": "0", "DEEPTUTOR_LESSON_FIGURES": "1"},
    )
    flags = overridden.load_system()["lesson_experience"]
    assert flags["explorations"] is False and flags["figures"] is True


def test_extract_keeps_valid_unit_fields_and_drops_invalid() -> None:
    base = {"selected_text": "base case", "parent_session_id": "p", "source_message_id": 7}
    good = _extract_selection_tutor_context(
        {
            "selection_tutor_context": {
                **base,
                "unit_contract": "lu1",
                "unit_id": "3-a1b2c3d4",
                "unit_hash": UNIT_HASH,
            }
        }
    )
    assert (good["unit_contract"], good["unit_id"], good["unit_hash"]) == (
        "lu1",
        "3-a1b2c3d4",
        UNIT_HASH,
    )
    bad = _extract_selection_tutor_context(
        {
            "selection_tutor_context": {
                **base,
                "unit_contract": "lu1",
                "unit_id": "x",
                "unit_hash": UNIT_HASH,
            }
        }
    )
    assert "unit_id" not in bad and bad["source_message_id"] == 7
    assert (
        _extract_selection_tutor_context({"selection_tutor_context": {"unit_id": "1-aaaaaaaa"}})
        is None
    )


LESSON_TEXT = "## Base case\n\nEvery base case stops the calls.\n\nNext: the call stack."


def _unit_ctx(content: str = LESSON_TEXT, index: int = 0) -> tuple[dict, dict]:
    from deeptutor.capabilities.lesson.units import split_units, unit_hash

    unit = split_units(content)[index]
    ctx = {
        "selected_text": "base case",
        "source_message_id": 7,
        "unit_contract": "lu1",
        "unit_id": unit["id"],
        "unit_hash": unit_hash(content[unit["start"] : unit["end"]]),
    }
    return ctx, {"id": 7, "content": content, "metadata": {}}


def test_anchor_written_once_with_depth_root_and_limit(monkeypatch) -> None:
    _flags(monkeypatch, True)
    ctx, source = _unit_ctx()
    first = explorations.build_exploration_anchor(
        ctx,
        parent_session_id="lesson",
        parent_preferences={},
        existing_preferences={},
        source_message=source,
    )
    assert (
        first["depth"] == 1
        and first["root_session_id"] == "lesson"
        and first["unit_id"] == ctx["unit_id"]
    )
    nested = explorations.build_exploration_anchor(
        ctx,
        parent_session_id="tutor1",
        parent_preferences={"exploration_anchor": first},
        existing_preferences={},
    )
    assert nested["depth"] == 2 and nested["root_session_id"] == "lesson"
    assert (
        explorations.build_exploration_anchor(
            ctx,
            parent_session_id="t",
            parent_preferences={},
            existing_preferences={"exploration_anchor": first},
        )
        is None
    )
    with pytest.raises(RuntimeError, match="depth limit"):
        explorations.build_exploration_anchor(
            ctx,
            parent_session_id="t3",
            parent_preferences={"exploration_anchor": {**first, "depth": 3}},
            existing_preferences={},
        )


def test_anchor_not_written_when_flag_off(monkeypatch) -> None:
    _flags(monkeypatch, False)
    assert (
        explorations.build_exploration_anchor(
            {"selected_text": "x", "source_message_id": 1},
            parent_session_id="p",
            parent_preferences={},
            existing_preferences={},
        )
        is None
    )


def test_string_message_id_refuses_unit_anchor(monkeypatch) -> None:
    """PocketBase ids are strings and are not grounded server-side (OD7)."""
    _flags(monkeypatch, True)
    anchor = explorations.build_exploration_anchor(
        {
            "selected_text": "base case",
            "source_message_id": "rec_abc",
            "unit_id": "3-a1b2c3d4",
            "unit_hash": UNIT_HASH,
        },
        parent_session_id="p",
        parent_preferences={},
        existing_preferences={},
    )
    assert anchor["source_message_id"] is None and anchor["unit_id"] is None
    assert (
        explorations.anchor_state(anchor, [{"id": "rec_abc", "content": "base case"}])
        == "source_unverified"
    )


def test_unit_fields_kept_only_when_the_source_has_that_unit(monkeypatch) -> None:
    """Only the Python splitter decides (TP2.3); a mismatch keeps a quote-only anchor."""
    _flags(monkeypatch, True)
    build = explorations.build_exploration_anchor
    ctx, source = _unit_ctx()
    kw = {"parent_session_id": "lesson", "parent_preferences": {}, "existing_preferences": {}}
    assert build(ctx, source_message=source, **kw)["unit_id"] == ctx["unit_id"]
    # Wrong hash, unknown id, other contract, no source, different (regenerated) text.
    for bad_ctx, bad_source in (
        ({**ctx, "unit_hash": UNIT_HASH}, source),
        ({**ctx, "unit_id": "9-deadbeef"}, source),
        ({**ctx, "unit_contract": "lu0"}, source),
        (ctx, None),
        (ctx, {**source, "content": LESSON_TEXT.replace("stops", "ends")}),
    ):
        anchor = build(bad_ctx, source_message=bad_source, **kw)
        assert (
            anchor["unit_id"] is None
            and anchor["source_message_id"] == 7
            and anchor["quote"] == "base case"
        )
    # Stored lesson_units are authoritative over a fresh split.
    from deeptutor.capabilities.lesson.units import lesson_units_metadata

    stored = {**source, "metadata": {"lesson_units": lesson_units_metadata(LESSON_TEXT)}}
    assert build(ctx, source_message=stored, **kw)["unit_id"] == ctx["unit_id"]
    shifted = {**source, "metadata": {"lesson_units": {"v": "lu1", "status": "ok", "units": []}}}
    assert build(ctx, source_message=shifted, **kw)["unit_id"] is None


def test_insert_units_never_raise_when_the_splitter_fails(monkeypatch) -> None:
    from deeptutor.capabilities.lesson import units

    monkeypatch.setattr(
        runtime_settings,
        "lesson_flags",
        lambda: {"explorations": True, "reader": True, "generation": True},
    )

    def boom(_content: str):
        raise ValueError("splitter bug")

    monkeypatch.setattr(units, "lesson_units_metadata", boom)
    assert explorations.lesson_units_for_insert("x", lesson_mode=True, tutor=False) == {}


def test_anchor_states() -> None:
    anchor = {"source_message_id": 5, "quote": "base   case"}
    assert (
        explorations.anchor_state(anchor, [{"id": 5, "content": "Every base case stops."}])
        == "source_present"
    )
    assert (
        explorations.anchor_state(anchor, [{"id": 6, "content": "base case"}]) == "source_deleted"
    )
    assert (
        explorations.anchor_state(anchor, [{"id": 5, "content": "something else"}]) == "ungrounded"
    )


def test_supports_grounded_anchors_only_with_branch_paths(tmp_path) -> None:
    assert explorations.supports_grounded_anchors(SQLiteSessionStore(tmp_path / "c.db"))
    assert not explorations.supports_grounded_anchors(object())


def _seed(store: SQLiteSessionStore) -> tuple[str, int, str]:
    lesson = asyncio.run(store.ensure_session(None))["id"]
    asyncio.run(store.add_message(lesson, "user", "teach me recursion"))
    source = asyncio.run(store.add_message(lesson, "assistant", "Every base case stops the calls."))
    child = asyncio.run(store.ensure_session(None))["id"]
    asyncio.run(
        store.update_session_preferences(
            child,
            {
                "parent_session_id": lesson,
                "session_kind": "selection_tutor",
                "exploration_anchor": {
                    "source_message_id": source,
                    "quote": "base case",
                    "root_session_id": lesson,
                    "depth": 1,
                },
            },
        )
    )
    unrelated = asyncio.run(store.ensure_session(None))["id"]
    asyncio.run(store.update_session_preferences(unrelated, {"parent_session_id": "elsewhere"}))
    return lesson, source, child


def test_list_child_sessions_and_explorations_track_source_lifecycle(tmp_path) -> None:
    store = SQLiteSessionStore(tmp_path / "chat.db")
    lesson, source, child = _seed(store)
    children = asyncio.run(store.list_child_sessions(lesson))
    assert [c["session_id"] for c in children] == [child]

    rows = asyncio.run(explorations.list_explorations(store, lesson))
    assert [(r["session_id"], r["anchor_state"]) for r in rows] == [(child, "source_present")]

    asyncio.run(store.delete_message(source))  # what regenerate does to the old reply
    rows = asyncio.run(explorations.list_explorations(store, lesson))
    assert rows[0]["anchor_state"] == "source_deleted"


def test_explorations_endpoint_flag_off_404_and_rows(tmp_path, monkeypatch) -> None:
    store = SQLiteSessionStore(tmp_path / "chat.db")
    lesson, _, child = _seed(store)
    monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)
    app = FastAPI()
    app.include_router(sessions_router.router, prefix="/api/sessions")
    with TestClient(app) as client:
        _flags(monkeypatch, False)
        assert client.get(f"/api/sessions/{lesson}/explorations").json() == []
        assert client.get("/api/sessions/missing/explorations").status_code == 404
        _flags(monkeypatch, True)
        body = client.get(f"/api/sessions/{lesson}/explorations").json()
        assert body[0]["session_id"] == child and body[0]["anchor_state"] == "source_present"
        caps = client.get("/api/sessions/capabilities").json()
        assert caps["lesson_experience"]["explorations"] is True
        assert "grounded_exploration_anchors" in caps
        # Learning actions stay unlisted unless their own flag is on too.
        assert caps["selection_actions"] == []


def test_turn_status_stamping_never_raises(monkeypatch) -> None:
    def boom():
        raise OSError("settings unreadable")

    monkeypatch.setattr(runtime_settings, "lesson_flags", boom)
    assert explorations.turn_status_stamping_enabled() is False


def test_lesson_units_written_only_for_lesson_or_tutor_with_reader_flag(monkeypatch) -> None:
    text = "## Base case\n\nStop here.\n\nNext: the call stack."
    flags = {"explorations": False, "reader": False, "generation": False}
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)
    assert explorations.lesson_units_for_insert(text, lesson_mode=True, tutor=False) == {}
    flags["reader"] = True
    assert explorations.lesson_units_for_insert(text, lesson_mode=False, tutor=False) == {}
    for lesson_mode, tutor in ((True, False), (False, True)):
        meta = explorations.lesson_units_for_insert(text, lesson_mode=lesson_mode, tutor=tutor)
        assert meta["lesson_units"]["status"] == "ok"
        assert [u["kind"] for u in meta["lesson_units"]["units"]] == ["section", "next"]


def test_lesson_units_for_insert_never_raises(monkeypatch) -> None:
    def boom():
        raise OSError("settings unreadable")

    monkeypatch.setattr(runtime_settings, "lesson_flags", boom)
    assert explorations.lesson_units_for_insert("x", lesson_mode=True, tutor=False) == {}


def test_lesson_mode_endpoint_writes_preference(tmp_path, monkeypatch) -> None:
    store = SQLiteSessionStore(tmp_path / "chat.db")
    lesson, _, _ = _seed(store)
    monkeypatch.setattr(sessions_router, "get_session_store", lambda: store)
    app = FastAPI()
    app.include_router(sessions_router.router, prefix="/api/sessions")
    with TestClient(app) as client:
        res = client.patch(f"/api/sessions/{lesson}/lesson-mode", json={"enabled": True})
        assert res.json()["session"]["preferences"]["lesson_mode"] is True
        assert (
            client.patch("/api/sessions/missing/lesson-mode", json={"enabled": True}).status_code
            == 404
        )


def test_stretch_marker_written_for_lesson_replies_and_continue(monkeypatch) -> None:
    flags = {"explorations": False, "reader": False, "generation": True}
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)
    mark = explorations.lesson_marker_for_insert
    lesson = "Base case.\n\nNext: the call stack.\n"
    assert mark(lesson, lesson_mode=True, is_continue=False) == {
        "lesson": {"stretch": True, "next": "the call stack."}
    }
    assert (
        mark("基本情形。\n下一步：调用栈", lesson_mode=True, is_continue=False)["lesson"]["next"]
        == "调用栈"
    )
    assert mark("2 + 2 = 4.", lesson_mode=True, is_continue=False) == {}
    assert mark(lesson, lesson_mode=False, is_continue=False) == {}
    assert mark("No marker.", lesson_mode=True, is_continue=True) == {
        "lesson": {"stretch": True, "next": None}
    }
    flags["generation"] = False
    assert mark(lesson, lesson_mode=True, is_continue=True) == {}


def test_turn_request_accepts_lesson_continue_and_rejects_extra_keys() -> None:
    from pydantic import ValidationError

    from deeptutor.core.turn_request import TurnRequest

    req = TurnRequest(content="Continue the lesson.", lesson_continue={"stretch_message_id": 7})
    assert req.to_payload()["lesson_continue"] == {"stretch_message_id": 7}
    with pytest.raises(ValidationError):
        TurnRequest(content="x", lesson_continue={"stretch_message_id": 7, "summary": "forged"})


def test_continue_must_follow_the_stretch_it_names() -> None:
    follows = explorations.continue_follows_stretch
    stored = [{"id": 1}, {"id": 2}, {"id": 3}]
    assert follows(3, pinned_parent=None, pinned=False, stored_messages=stored)
    assert not follows(2, pinned_parent=None, pinned=False, stored_messages=stored)  # stale
    assert not follows(3, pinned_parent=None, pinned=False, stored_messages=[])
    assert follows(2, pinned_parent=2, pinned=True, stored_messages=[])  # an older branch, pinned
    assert not follows(2, pinned_parent=3, pinned=True, stored_messages=[])
    assert not follows(None, pinned_parent=None, pinned=False, stored_messages=stored)
