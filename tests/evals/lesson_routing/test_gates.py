"""E1 gate calculation: fixed denominators and boundary rules."""

from __future__ import annotations

from tests.evals.lesson_routing.metrics import gate_report


def _rows(expected: str, lang: str, n: int, activated: int, **extra) -> list[dict]:
    return [
        {"expected": expected, "lang": lang, "activated": i < activated, **extra} for i in range(n)
    ]


def test_gates_pass_fail_and_boundaries() -> None:
    rows = (
        _rows("ordinary", "en", 40, 0)
        + _rows("ambiguous_ordinary", "en", 20, 1)
        + _rows("lesson", "en", 28, 26)
        + _rows("lesson", "zh", 8, 7)
        + _rows("lesson", "de", 2, 0)
        + _rows("lesson", "pl", 2, 2)
    )
    baseline = _rows("ambiguous_ordinary", "en", 20, 0)
    report = gate_report(rows, baseline)
    assert report["R1"]["status"] == "pass" and report["R1"]["denominator"] == 40
    assert report["R3"]["delta_pp"] == 5.0 and report["R3"]["status"] == "pass"  # at the limit
    assert report["G1_R5"]["denominator"] == 36 and report["G1_R5"]["activated"] == 33
    assert report["G1_R5"]["status"] == "pass"  # 33/36 = 91.7%
    # de/pl never count, even when "activated".
    assert report["unsupported_language_lessons"] == {
        "activated": 2,
        "denominator": 4,
        "note": "never counted toward G1: replies in these languages cannot be marked (OD8)",
    }

    worse = gate_report(
        _rows("ordinary", "en", 40, 1)
        + _rows("ambiguous_ordinary", "en", 20, 2)
        + _rows("lesson", "en", 36, 32),
        baseline,
    )
    assert worse["R1"]["status"] == "fail"
    assert worse["R3"]["delta_pp"] == 10.0 and worse["R3"]["status"] == "fail"
    assert worse["G1_R5"]["status"] == "fail"  # 32/36 = 88.9%


def test_a_remaining_error_makes_its_gate_inconclusive() -> None:
    rows = _rows("ordinary", "en", 39, 0) + [
        {"expected": "ordinary", "lang": "en", "error": "TimeoutError"}
    ]
    report = gate_report(
        rows + _rows("lesson", "en", 36, 36), _rows("ambiguous_ordinary", "en", 20, 0)
    )
    assert report["R1"]["status"] == "inconclusive"
    assert report["G1_R5"]["status"] == "pass"


def test_a_rerun_replaces_only_its_errored_row() -> None:
    from tests.evals.lesson_routing.run_eval import final_rows

    rows = [
        {"id": "L01", "context": "fresh", "rep": 1, "attempt": 1, "error": "TimeoutError"},
        {"id": "D01", "context": "fresh", "rep": 1, "attempt": 1, "activated": False},
        {"id": "L01", "context": "fresh", "rep": 1, "attempt": 2, "activated": True},
    ]
    final = {(r["id"], r["attempt"]) for r in final_rows(rows)}
    assert final == {("L01", 2), ("D01", 1)}
