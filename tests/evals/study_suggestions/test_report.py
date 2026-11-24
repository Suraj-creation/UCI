from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from tests.evals.study_suggestions.report import build_report

MODULE = "tests.evals.study_suggestions.report"
FIXTURE = Path(__file__).with_name("visible_fixture.json")
REPO = Path(__file__).resolve().parents[3]


def _run(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", MODULE, str(path)],
        capture_output=True,
        text=True,
        cwd=REPO,
        timeout=60,
    )


def _document(phase: str, values: dict) -> dict:
    return {
        "version": 1,
        "origin": "fixture",
        "phase": phase,
        "window_start": "2026-11-01T00:00:00Z",
        "window_end": "2026-11-08T00:00:00Z",
        "sources": {"mastery": values},
    }


def _write(tmp_path: Path, document: dict) -> Path:
    path = tmp_path / "aggregate.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def test_visible_report_uses_explicit_exposure_and_holdout_denominators():
    result = _run(FIXTURE)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["origin"] == "fixture"
    assert report["phase"] == "visible"
    mastery = report["sources"]["mastery"]
    assert mastery["acceptance"] == {"count": 8, "sample": 20, "percent": 40.0}
    assert mastery["meaningful_completion"]["meets_benchmark"] is True
    assert mastery["dismissal"]["meets_benchmark"] is True
    assert mastery["false_interruption"]["meets_benchmark"] is True
    assert mastery["interruption"]["percent"] == 30.0
    assert mastery["recall"] == {
        "visible": {"count": 11, "sample": 20, "percent": 55.0},
        "holdout": {"count": 6, "sample": 16, "percent": 37.5},
        "difference_pp": 17.5,
    }
    assert mastery["study_completion"]["difference_pp"] == 25.0
    assert mastery["time_to_return"] == {"median_seconds": 75, "sample": 8}
    practice = report["sources"]["practice"]
    assert practice["acceptance"] == {"count": 0, "sample": 0, "percent": None}
    assert practice["dismissal"] is None
    assert practice["meaningful_completion"]["meets_benchmark"] is None


def test_shadow_report_exposes_reviewed_timing_without_learner_outcomes():
    document = _document(
        "shadow",
        {
            "timing": {"count": 8, "sample": 10},
            "relevance": {"count": 0, "sample": 4},
            "suppression": {"quiet": 3},
        },
    )
    source = build_report(json.dumps(document))["sources"]["mastery"]
    assert source == {
        "eligibility": None,
        "relevance": {"count": 0, "sample": 4, "percent": 0.0},
        "timing": {"count": 8, "sample": 10, "percent": 80.0},
        "suppression": {"quiet": 3},
    }


def test_benchmark_checks_the_exact_fraction():
    document = _document("visible", {"shown": 100_000, "accepted": 100_000, "completed": 49_999})
    completion = build_report(json.dumps(document))["sources"]["mastery"]["meaningful_completion"]
    assert completion["percent"] == 50.0
    assert completion["meets_benchmark"] is False


@pytest.mark.parametrize(
    ("phase", "values"),
    [
        ("shadow", {"shown": 1}),
        ("shadow", {"timing": {"count": 4, "sample": 3}}),
        ("shadow", {"relevance": {"count": True, "sample": 3}}),
        ("visible", {"shown": 1, "accepted": 2}),
        ("visible", {"completed": 1}),
        ("visible", {"shown": 5, "returned": 2}),
        ("visible", {"shown": "5"}),
        ("visible", {"private_note": "private-marker"}),
    ],
)
def test_invalid_aggregate_is_rejected(phase, values):
    with pytest.raises(ValueError):
        build_report(json.dumps(_document(phase, values)))


def test_cli_reports_invalid_input_without_echoing_it(tmp_path):
    result = _run(_write(tmp_path, _document("visible", {"private_note": "private-marker"})))
    assert result.returncode != 0
    assert not result.stdout
    assert "Invalid Study Suggestions aggregate" in result.stderr
    assert "private-marker" not in result.stderr


def test_duplicate_keys_are_rejected_before_interpretation():
    text = json.dumps(_document("visible", {"shown": 1}))
    with pytest.raises(ValueError, match="Duplicate keys"):
        build_report(text.replace('"shown": 1', '"shown": 1, "shown": 2'))


@pytest.mark.parametrize("start", ["2026-11-02", "2026-11-09T00:00:00Z"])
def test_report_requires_a_timezone_aware_ordered_observation_window(start):
    document = _document("shadow", {})
    document["window_start"] = start
    with pytest.raises(ValueError):
        build_report(json.dumps(document))
