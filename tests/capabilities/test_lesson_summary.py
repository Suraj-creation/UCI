"""Exploration summary for Continue (spec/egm/design_draft.md TP4.5, AT6, AT23)."""

from __future__ import annotations

import asyncio
import itertools
import time as real_time

import pytest

from deeptutor.capabilities.lesson.summary import build_exploration_summary
from deeptutor.services.session import sqlite_store as sqlite_module
from deeptutor.services.session.sqlite_store import SQLiteSessionStore

STRETCH = {"lesson": {"stretch": True, "next": "the call stack"}}


class _Clock:
    """Strictly increasing timestamps (Windows clocks can repeat within a test)."""

    def __init__(self) -> None:
        self._ticks = itertools.count(1_000_000)

    def time(self) -> float:
        return float(next(self._ticks))

    def __getattr__(self, name: str):
        return getattr(real_time, name)


@pytest.fixture
def store(tmp_path, monkeypatch: pytest.MonkeyPatch) -> SQLiteSessionStore:
    monkeypatch.setattr(sqlite_module, "time", _Clock())
    return SQLiteSessionStore(tmp_path / "chat.db")


def _run(coro):
    return asyncio.run(coro)


def _thread(
    store, parent: str, root: str, source: int, quote: str, depth: int, exchange: list
) -> str:
    child = _run(store.ensure_session(None))["id"]
    _run(
        store.update_session_preferences(
            child,
            {
                "parent_session_id": parent,
                "session_kind": "selection_tutor",
                "exploration_anchor": {
                    "source_message_id": source,
                    "quote": quote,
                    "root_session_id": root,
                    "depth": depth,
                },
            },
        )
    )
    for role, content, status in exchange:
        meta = {"turn_status": status} if status else None
        _run(store.add_message(child, role, content, metadata=meta))
    return child


def _lesson(store) -> tuple[str, int]:
    lesson = _run(store.ensure_session(None))["id"]
    _run(store.add_message(lesson, "user", "teach me recursion"))
    stretch = _run(
        store.add_message(
            lesson, "assistant", "**1. Base case** ...\n\nNext: the call stack", metadata=STRETCH
        )
    )
    return lesson, stretch


def test_golden_summary_orders_unresolved_then_recent_and_reports_facts_only(store) -> None:
    lesson, stretch = _lesson(store)
    a = _thread(
        store,
        lesson,
        lesson,
        stretch,
        "base case",
        1,
        [
            ("user", "Why does it stop?", None),
            ("assistant", "It stops because the input is small. More.", "completed"),
        ],
    )
    _thread(
        store,
        lesson,
        lesson,
        stretch,
        "recursive step",
        1,
        [("user", "How is it smaller?", None), ("assistant", "Partial", "cancelled")],
    )
    _thread(  # nested under A; its reply was written before turn_status existed
        store,
        a,
        lesson,
        0,
        "input is small",
        2,
        [
            ("user", "What counts as small?", None),
            ("assistant", "Anything you can answer directly. Yes.", None),
        ],
    )
    _thread(store, lesson, lesson, 99999, "elsewhere", 1, [("user", "Not on this path", None)])

    result = _run(build_exploration_summary(store, lesson, stretch))
    assert result["text"] == (
        "[Lesson goal]\n"
        "teach me recursion\n"
        "\n"
        "[Exploration since the last stretch] (facts about what the learner did; not measures of understanding)\n"
        "Unresolved:\n"
        '- On "recursive step" the learner asked: "How is it smaller?" — no answer was completed.\n'
        "Explored:\n"
        '- "input is small" (depth 2): learner asked "What counts as small?". '
        'Tutor\'s last reply began: "Anything you can answer directly.".\n'
        '- "base case" (depth 1): learner asked "Why does it stop?". '
        'Tutor\'s last reply began: "It stops because the input is small.".'
    )
    assert (result["unresolved"], result["explored"], result["omitted"]) == (1, 2, 0)
    assert result["branch_scope"] == "active_path"


def test_unresolved_rules_and_cutoff(store) -> None:
    lesson, stretch = _lesson(store)
    cases = {
        "no reply": [("user", "q1", None)],
        "failed": [("user", "q2", None), ("assistant", "x", "failed")],
        "empty completed": [("user", "q3", None), ("assistant", " ", "completed")],
        "missing status": [("user", "q4", None), ("assistant", "ok", None)],
        "answered": [("user", "q5", None), ("assistant", "ok", "completed")],
    }
    for quote, exchange in cases.items():
        _thread(store, lesson, lesson, stretch, quote, 1, exchange)
    text = _run(build_exploration_summary(store, lesson, stretch))["text"]
    unresolved, explored = text.split("Explored:")
    for quote in ("no reply", "failed", "empty completed"):
        assert f'"{quote}"' in unresolved
    for quote in ("missing status", "answered"):
        assert f'"{quote}"' in explored

    # Continue from a later stretch: the earlier activity is before its cutoff.
    _run(store.add_message(lesson, "user", "Continue the lesson."))
    later = _run(store.add_message(lesson, "assistant", "more\n\nNext: x", metadata=STRETCH))
    assert "No exploration." in _run(build_exploration_summary(store, lesson, later))["text"]


def test_running_tutor_turn_is_unresolved_but_marked_in_progress(store) -> None:
    lesson, stretch = _lesson(store)
    child = _thread(
        store, lesson, lesson, stretch, "call stack", 1, [("user", "Where is it stored?", None)]
    )
    _thread(store, lesson, lesson, stretch, "base case", 1, [("user", "Why stop?", None)])
    _run(store.create_turn(child, capability="chat"))
    text = _run(build_exploration_summary(store, lesson, stretch))["text"]
    assert (
        '"call stack" the learner asked: "Where is it stored?" — an answer was still in progress.'
        in text
    )
    assert '"base case" the learner asked: "Why stop?" — no answer was completed.' in text


def test_budget_and_invalid_stretch(store) -> None:
    lesson, stretch = _lesson(store)
    for i in range(40):
        _thread(
            store,
            lesson,
            lesson,
            stretch,
            f"term {i}",
            1,
            [
                ("user", f"A fairly long question number {i} about this term " * 3, None),
                ("assistant", "Answer.", "completed"),
            ],
        )
    result = _run(build_exploration_summary(store, lesson, stretch))
    assert result["omitted"] > 0
    assert result["text"].endswith(f"(+{result['omitted']} more explorations not shown)")
    assert len(result["text"]) < 300 * 4 + 200
    plain = _run(store.add_message(lesson, "assistant", "not a stretch"))
    assert _run(build_exploration_summary(store, lesson, plain)) is None
