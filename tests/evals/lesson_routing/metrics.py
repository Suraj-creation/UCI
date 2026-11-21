"""Pure metrics for the E1 lesson-routing evaluation (spec/egm/design_draft.md TP7, TP12).

Kept free of LLM and store access so the offline test can cover it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import json
from pathlib import Path
import re
import statistics
from typing import Any

DATASET_PATH = Path(__file__).with_name("dataset.json")
EXPECTED_VALUES = frozenset({"lesson", "ordinary", "ambiguous_ordinary"})
LANGS = frozenset({"en", "zh", "de", "pl"})

# TP4.3 stretch marker: the final non-empty line starts with "Next:" (en) or "下一步：" (zh).
_MARKER = re.compile(r"^(Next|下一步)\s*[:：]")


def load_dataset(path: Path = DATASET_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_dataset(data: Mapping[str, Any]) -> list[str]:
    """Return a list of problems; empty means the dataset meets TP7's minimums."""
    problems: list[str] = []
    items = data.get("items") or []
    ids = [item.get("id") for item in items]
    if len(ids) != len(set(ids)):
        problems.append("duplicate item ids")
    for item in items:
        if item.get("expected") not in EXPECTED_VALUES:
            problems.append(f"{item.get('id')}: bad expected {item.get('expected')!r}")
        if item.get("lang") not in LANGS:
            problems.append(f"{item.get('id')}: bad lang {item.get('lang')!r}")
        if not str(item.get("prompt") or "").strip():
            problems.append(f"{item.get('id')}: empty prompt")
        if not isinstance(item.get("held_out"), bool):
            problems.append(f"{item.get('id')}: held_out must be a bool")
    minimums = {"lesson": 20, "ordinary": 20, "ambiguous_ordinary": 10}
    for expected, minimum in minimums.items():
        group = [item for item in items if item.get("expected") == expected]
        if len(group) < minimum:
            problems.append(f"{expected}: {len(group)} items, need >= {minimum}")
        held_out = sum(1 for item in group if item.get("held_out"))
        if group and held_out * 2 < len(group):
            problems.append(
                f"{expected}: only {held_out}/{len(group)} held out, need at least half"
            )
    priming = data.get("priming_prompt") or {}
    for lang in {item.get("lang") for item in items}:
        if lang not in priming:
            problems.append(f"no priming prompt for {lang}")
    return problems


def has_stretch_marker(content: str) -> bool:
    lines = [line.strip() for line in (content or "").splitlines() if line.strip()]
    return bool(lines) and bool(_MARKER.match(lines[-1]))


def activation_report(
    rows: Iterable[Mapping[str, Any]], *, min_sample: int
) -> list[dict[str, Any]]:
    """Activation rates reported separately per expected group, language and context (TP7).

    A cell below ``min_sample`` is ``insufficient_evidence``, never a pass (TP12).
    """
    cells: dict[tuple[str, str, str], list[bool]] = {}
    for row in rows:
        if row.get("error"):
            continue
        key = (str(row["expected"]), str(row["lang"]), str(row["context"]))
        cells.setdefault(key, []).append(bool(row["activated"]))
    out = []
    for (expected, lang, context), hits in sorted(cells.items()):
        out.append(
            {
                "expected": expected,
                "lang": lang,
                "context": context,
                "n": len(hits),
                "activated": sum(hits),
                "rate": round(sum(hits) / len(hits), 3) if hits else None,
                "evidence": "ok" if len(hits) >= min_sample else "insufficient_evidence",
            }
        )
    return out


def latency_summary(values: Iterable[float | None], *, min_sample: int) -> dict[str, Any]:
    present = sorted(v for v in values if v is not None)
    if not present:
        return {"n": 0, "evidence": "insufficient_evidence"}
    return {
        "n": len(present),
        "median_s": round(statistics.median(present), 3),
        "p90_s": round(present[min(len(present) - 1, int(0.9 * len(present)))], 3),
        "evidence": "ok" if len(present) >= min_sample else "insufficient_evidence",
    }


# Gate calculation for the E1 rerun, fixed before any result was read
# (spec/egm/baselines.md, "E1 rerun protocol"). Denominators are runs
# (prompt x context). Lesson rows in languages whose replies cannot carry the
# marker are reported separately and never counted toward G1.
MARKER_LANGS = ("en", "zh")
R3_MAX_PP = 5.0
G1_TARGET = 0.90


def _gate(passed: bool, rows: list[Mapping[str, Any]]) -> str:
    if any(r.get("error") for r in rows):
        return "inconclusive"
    return "pass" if passed else "fail"


def gate_report(
    rows: Iterable[Mapping[str, Any]], baseline_rows: Iterable[Mapping[str, Any]]
) -> dict[str, Any]:
    rows = list(rows)
    baseline = [r for r in baseline_rows if r["expected"] == "ambiguous_ordinary"]
    direct = [r for r in rows if r["expected"] == "ordinary"]
    ambiguous = [r for r in rows if r["expected"] == "ambiguous_ordinary"]
    lesson = [r for r in rows if r["expected"] == "lesson" and r["lang"] in MARKER_LANGS]
    unsupported = [r for r in rows if r["expected"] == "lesson" and r["lang"] not in MARKER_LANGS]

    def hits(group: list[Mapping[str, Any]]) -> int:
        return sum(1 for r in group if r.get("activated") and not r.get("error"))

    amb_rate = hits(ambiguous) / len(ambiguous) if ambiguous else 0.0
    base_rate = hits(baseline) / len(baseline) if baseline else 0.0
    delta_pp = round((amb_rate - base_rate) * 100, 2)
    lesson_rate = hits(lesson) / len(lesson) if lesson else 0.0
    return {
        "R1": {
            "activated": hits(direct),
            "denominator": len(direct),
            "allowed": 0,
            "status": _gate(hits(direct) == 0 and len(direct) > 0, direct),
        },
        "R3": {
            "activated": hits(ambiguous),
            "denominator": len(ambiguous),
            "baseline_activated": hits(baseline),
            "baseline_denominator": len(baseline),
            "rate_pp": round(amb_rate * 100, 2),
            "baseline_rate_pp": round(base_rate * 100, 2),
            "delta_pp": delta_pp,
            "max_delta_pp": R3_MAX_PP,
            "status": _gate(
                delta_pp <= R3_MAX_PP and len(ambiguous) > 0 and len(baseline) > 0,
                ambiguous + baseline,
            ),
        },
        "G1_R5": {
            "activated": hits(lesson),
            "denominator": len(lesson),
            "languages": list(MARKER_LANGS),
            "rate": round(lesson_rate, 4),
            "target": G1_TARGET,
            "status": _gate(lesson_rate >= G1_TARGET and len(lesson) > 0, lesson),
        },
        "unsupported_language_lessons": {
            "activated": hits(unsupported),
            "denominator": len(unsupported),
            "note": "never counted toward G1: replies in these languages cannot be marked (OD8)",
        },
    }
