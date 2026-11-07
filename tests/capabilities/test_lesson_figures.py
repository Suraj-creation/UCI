"""Lesson figure validator (contract ``fig1``), shared with ``web/tests/lesson-figures.test.ts``."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from deeptutor.capabilities.lesson import figures
from deeptutor.capabilities.lesson.units import lesson_units_metadata, unit_hash

DATA = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures" / "lesson_figure_cases.json").read_text(
        encoding="utf-8"
    )
)
CASES = DATA["cases"]


def test_fixture_unit_ids_and_hashes_match_the_splitter() -> None:
    """Drift guard: the literal ids and hashes in the fixture are what the units code yields now."""
    for key, kinds in DATA["units"].items():
        content = DATA["contents"][key]
        units = lesson_units_metadata(content)["units"]
        for unit, (kind, (uid, uhash)) in zip(units, kinds.items(), strict=True):
            assert (unit["id"], unit["kind"] == "next") == (uid, kind == "next")
            assert unit_hash(content[unit["start"] : unit["end"]]) == uhash


def test_every_reason_code_has_a_case() -> None:
    expected = {reason for case in CASES for _, reason in case["expect"]["rejected"]}
    # Reasons the module can return; a new code without a fixture case fails here.
    source = Path(figures.__file__).read_text(encoding="utf-8")
    import re

    emitted = set(re.findall(r'return (?:None, )?"([a-z_]+)"', source)) | set(
        re.findall(r'Rejection\(-1, "([a-z_]+)"\)', source)
    )
    assert emitted <= expected, f"no fixture case for: {sorted(emitted - expected)}"


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_shared_cases(case) -> None:
    accepted, rejected = figures.validate_lesson_figures(
        case["figures"], DATA["contents"][case["content"]]
    )
    assert [[r.index, r.reason] for r in rejected] == case["expect"]["rejected"]
    figs = case["figures"]
    # Accepted = the expected positions, in order; a figure whose only problem was its
    # steps comes back as a static figure, without the steps key.
    dropped = {r.index for r in rejected if r.reason.startswith("steps_")}

    def static(figure: dict) -> dict:
        return {**figure, "plan": {k: v for k, v in figure["plan"].items() if k != "steps"}}

    want = [static(figs[i]) if i in dropped else figs[i] for i in case["expect"]["accepted"]]
    assert accepted == want
    assert len(accepted) == len(case["expect"]["accepted"])


def test_validator_never_raises_on_hostile_input() -> None:
    content = DATA["contents"]["c1"]
    for hostile in (
        None,
        1,
        "x",
        [None],
        [[]],
        [{"v": []}],
        [object()],
        [float("nan")],
        {"a": {"b": []}},
    ):
        accepted, rejected = figures.validate_lesson_figures(hostile, content)
        assert accepted == [] and rejected


def test_wrap_label_is_greedy_two_lines() -> None:
    assert figures.wrap_label("Light energy") == ["Light energy"]
    assert figures.wrap_label("Carbon dioxide and water") == ["Carbon dioxide and", "water"]
    assert figures.wrap_label("a" * 19) is None
    assert figures.wrap_label("aaaaaaaaaaa bbbbbbbbbbb ccccccccccc") is None
    # Wide (CJK) characters count 2 units: nine fit a line, ten do not.
    assert figures.wrap_label("植物通过叶绿体把光") == ["植物通过叶绿体把光"]
    assert figures.wrap_label("植物通过叶绿体把光能") is None
    assert figures.width_units("光能 ab") == 7
