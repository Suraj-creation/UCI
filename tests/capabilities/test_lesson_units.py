"""Lesson unit splitter (spec/egm/design_draft.md TP2, AT1/AT2/AT15).

The fixture file is shared with ``web/tests/lesson-units.test.ts``; both
implementations must reproduce every expected value exactly.
"""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

from deeptutor.capabilities.lesson import units
from deeptutor.capabilities.lesson.units import lesson_units_metadata, split_units, unit_id

FIXTURES = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures" / "lesson_units_cases.json").read_text(
        encoding="utf-8"
    )
)


@pytest.mark.parametrize("case", FIXTURES["cases"], ids=lambda c: c["name"])
def test_fixture_parity(case: dict) -> None:
    assert lesson_units_metadata(case["content"]) == case["expected"]


@pytest.mark.parametrize("case", FIXTURES["cases"], ids=lambda c: c["name"])
def test_spans_are_trimmed_ordered_and_cover_all_text(case: dict) -> None:
    content = case["content"]
    spans = case["expected"]["units"]
    covered = set()
    previous_end = 0
    for unit in spans:
        assert previous_end <= unit["start"] < unit["end"] <= len(content)
        text = content[unit["start"] : unit["end"]]
        assert text == text.strip(units._WS_CHARS)
        assert re.fullmatch(r"\d+-[0-9a-f]{8}", unit["id"])
        covered.update(range(unit["start"], unit["end"]))
        previous_end = unit["end"]
    if case["expected"]["status"] == "ok":
        stray = [
            i for i, ch in enumerate(content) if ch not in units._WS_CHARS and i not in covered
        ]
        assert stray == []


def test_zh_follow_on_joins_formula() -> None:
    content = next(c for c in FIXTURES["cases"] if c["name"] == "r2_zh_lead_in")["content"]
    assert [u["kind"] for u in split_units(content)] == ["paragraph"]


def test_ids_survive_strip_think_tags_and_zh_emphasis_spacing() -> None:
    assert unit_id(1, "  **重点**是递归。\n") == unit_id(1, "**重点** 是递归。")
    assert unit_id(2, "<think>plan</think>Answer.") == unit_id(2, "Answer.")
    assert unit_id(1, "Same.") != unit_id(2, "Same.")


def test_metadata_never_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_content: str) -> list:
        raise ValueError("bad")

    monkeypatch.setattr(units, "split_units", boom)
    assert lesson_units_metadata("Text.") == {
        "v": "lu1",
        "status": "fallback",
        "reason": "splitter_error",
        "units": [],
    }
