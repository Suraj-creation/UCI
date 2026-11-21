"""Offline checks for the E1 lesson-routing dataset and metrics (no model calls)."""

from tests.evals.lesson_routing.metrics import (
    activation_report,
    has_stretch_marker,
    latency_summary,
    load_dataset,
    validate_dataset,
)


def test_dataset_meets_tp7_minimums() -> None:
    assert validate_dataset(load_dataset()) == []


def test_owner_routing_probes_are_present_verbatim() -> None:
    prompts = {item["prompt"]: item["expected"] for item in load_dataset()["items"]}
    assert prompts["What is recursion?"] == "ambiguous_ordinary"
    assert prompts["Explain recursion with a simple example."] == "ambiguous_ordinary"
    assert prompts["Teach me recursion from first principles, one step at a time."] == "lesson"
    assert (
        prompts["Teach me recursion, and let me explore any part of the explanation."] == "lesson"
    )


def test_stretch_marker_uses_only_the_final_line() -> None:
    assert has_stretch_marker("Intro.\n\nNext: gradients")
    assert has_stretch_marker("引言。\n\n下一步：梯度")
    assert not has_stretch_marker("Next: early line\n\nThen the answer.")
    assert not has_stretch_marker("")


def test_small_cells_are_insufficient_evidence_not_pass() -> None:
    rows = [
        {"expected": "ordinary", "lang": "en", "context": "fresh", "activated": False},
        {"expected": "ordinary", "lang": "en", "context": "fresh", "activated": True},
        {"expected": "lesson", "lang": "en", "context": "fresh", "activated": True, "error": "x"},
    ]
    report = activation_report(rows, min_sample=3)
    assert report == [
        {
            "expected": "ordinary",
            "lang": "en",
            "context": "fresh",
            "n": 2,
            "activated": 1,
            "rate": 0.5,
            "evidence": "insufficient_evidence",
        }
    ]
    assert latency_summary([None], min_sample=1)["evidence"] == "insufficient_evidence"
