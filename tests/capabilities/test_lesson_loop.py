"""Lesson loop extension (spec/egm/design_draft.md TP4, AT7)."""

from __future__ import annotations

import pytest

from deeptutor.capabilities.lesson.loop import LessonLoopCapability
from deeptutor.capabilities.registry import BUILTIN_LOOP_CAPABILITY_SPECS
from deeptutor.core.context import UnifiedContext
from deeptutor.services.config import runtime_settings


@pytest.fixture
def flags(monkeypatch: pytest.MonkeyPatch) -> dict[str, bool]:
    values = {"explorations": True, "reader": True, "generation": True}
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: values)
    return values


def _ctx(**metadata) -> UnifiedContext:
    return UnifiedContext(user_message="Teach me recursion", metadata=metadata)


def test_registered() -> None:
    assert "lesson" in [spec.name for spec in BUILTIN_LOOP_CAPABILITY_SPECS]


def test_active_only_in_lesson_mode_with_generation_and_no_other_mode(flags) -> None:
    cap = LessonLoopCapability()
    lesson = {"mode": True, "continue": False, "summary": None}
    assert cap.is_active(_ctx(lesson=lesson))
    assert not cap.is_active(_ctx(lesson={**lesson, "mode": False}))
    assert not cap.is_active(_ctx())
    for blocker in (
        {"mastery_mode": True},
        {"immersive_reading_mode": True},
        {"selection_tutor_context": {"selected_text": "x"}},
        {"partner_group": {}},
    ):
        assert not cap.is_active(_ctx(lesson=lesson, **blocker)), blocker
    flags["generation"] = False
    assert not cap.is_active(_ctx(lesson=lesson))


def test_activation_block_vs_continue_block_with_summary(flags) -> None:
    cap = LessonLoopCapability()
    block = cap.system_block(_ctx(lesson={"mode": True}), language="en", prompts={})
    assert block.name == "lesson"
    assert "only when the learner explicitly asks to be taught" in block.content
    assert "{stretch}" not in block.content and "Next:" in block.content

    summary = "[Lesson goal]\nteach me recursion"
    block = cap.system_block(
        _ctx(lesson={"mode": True, "continue": True, "summary": summary}), language="en", prompts={}
    )
    assert "pressed Continue" in block.content and block.content.endswith(summary)
    assert "Never state or imply" in block.content

    zh = cap.system_block(_ctx(lesson={"mode": True}), language="zh", prompts={})
    assert "下一步：" in zh.content and "{stretch}" not in zh.content


def test_explicit_start_block_delivers_the_first_stretch(flags) -> None:
    cap = LessonLoopCapability()
    block = cap.system_block(_ctx(lesson={"mode": True, "start": True}), language="en", prompts={})
    assert "Teach me this step by step" in block.content
    assert "Deliver only the first stretch" in block.content
    assert "only when the learner explicitly asks" not in block.content  # no "decide" rule
    assert "{stretch}" not in block.content and "Next:" in block.content
    zh = cap.system_block(_ctx(lesson={"mode": True, "start": True}), language="zh", prompts={})
    assert "一步一步教我" in zh.content and "下一步：" in zh.content
