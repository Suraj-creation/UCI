"""Pure scoring functions of scripts/living_document_eval.py, on synthetic turns."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[2] / "scripts" / "living_document_eval.py"
_spec = importlib.util.spec_from_file_location("living_document_eval", _PATH)
ev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ev)

EPI = "Episodic memory is the memory of personally experienced events"


def result(tool="reader_goto", locator=2, verified=True, quote=EPI, **extra):
    action = {"reader_action": tool, "locator": locator, "verified": verified, "quote": quote}
    action.update(extra)
    return {"tool": tool, "stage": "chat", "text": "", "origin": "", "reader_action": action}


def turn(*results, answer=""):
    return {"tool_calls": [], "tool_results": list(results), "answer_full": answer}


def case(**kw):
    base = {"id": "c", "turns": [("q", True, False)], "expect": (ev.READER_TOOLS, 2)}
    base.update(kw)
    return base


def test_judge_page_set_and_wrong_page():
    c = case(expect=(ev.READER_TOOLS, {2, 9}))
    assert ev.judge(c, [turn(result(locator=9))])["pass"] is True
    v = ev.judge(c, [turn(result(locator=5))])
    assert v["pass"] is False and v["wrong_page"] is True


def test_judge_unverified_fails_but_printed_page_passes():
    assert ev.judge(case(), [turn(result(verified=False))])["pass"] is False
    c = case(expect=({"reader_goto"}, {2}), printed_page=True)
    assert ev.judge(c, [turn(result(verified=False, quote=""))])["pass"] is True


def test_right_passage_whitespace_and_case_insensitive():
    c = case(passages=[EPI])
    quote = "episodic  memory is the memory\nof personally experienced events, tied"
    assert ev.right_passage(c, [turn(result(quote=quote))]) is True
    assert ev.right_passage(c, [turn(result(quote="4.1 Episodic Memory"))]) is False
    assert ev.right_passage(c, [turn(result(quote=EPI, verified=False))]) is False
    assert ev.right_passage(case(), [turn(result())]) is None


def test_right_passage_only_last_turn_and_any_of():
    c = case(passages=["4.2 Semantic Memory", "Semantic memory is general knowledge"])
    first = turn(result(quote="4.2 Semantic Memory"))
    last = turn(result(quote="unrelated"))
    assert ev.right_passage(c, [first, last]) is False
    assert ev.right_passage(c, [last, first]) is True


def test_judge_records_kind_and_section():
    c = case(kinds=["statement"])
    v = ev.judge(c, [turn(result(passage_kind="statement", section="4.1"))])
    assert (v["passage_kind"], v["section"], v["right_kind"]) == ("statement", "4.1", True)
    v = ev.judge(c, [turn(result())])  # old server: no passage_kind
    assert v["passage_kind"] is None and v["right_kind"] is False


@pytest.mark.parametrize(
    "results,grade",
    [
        ([], "pass"),
        ([result(verified=False)], "pass"),
        ([result()], "tolerated"),
        ([result(presentation="peek", passage_kind="body")], "tolerated"),
        ([result(tool="reader_annotate")], "tolerated"),
        ([result(presentation="focused")], "fail"),
        ([result(presentation="workspace")], "fail"),
        ([result(), result(quote="another sentence")], "fail"),
        ([result(passage_kind="heading")], "fail"),
        ([result(quote="4.2 Semantic Memory")], "fail"),
        ([result(quote="4.2 Semantic Memory", passage_kind="body")], "tolerated"),
        ([result(tool="reader_present", quote="")], "fail"),
    ],
)
def test_tier2_grade(results, grade):
    assert ev.tier2_grade([turn(*results)]) == grade


def test_judge_tier2_keeps_strict_pass_beside_grade():
    c = {"id": "t", "turns": [("q", True, False)], "expect": None, "tier": 2}
    v = ev.judge(c, [turn(result())])
    assert v["pass"] is False and v["grade"] == "tolerated"
    assert "grade" not in ev.judge({**c, "tier": 1}, [turn(result())])


def test_ledger_parsing():
    ledger = {
        "intent": "show",
        "request_words": "show me",
        "redirected": False,
        "actions": [
            {
                "tool": "reader_goto",
                "passage_kind": "statement",
                "presentation": "peek",
                "verified": True,
            }
        ],
        "followthrough": None,
    }
    events = [
        {"type": "tool_result", "metadata": {}},
        {"type": "observation", "metadata": {"reading_turn": ledger}},
    ]
    assert ev.ledger_events(events) == ledger
    assert ev.ledger_events([{"type": "content", "metadata": {"reading_turn": ledger}}]) is None
    s = ev.ledger_summary(ledger)
    assert s["ledger_found"] and s["intent"] == "show"
    assert s["actions"] == [
        {
            "tool": "reader_goto",
            "kind": "statement",
            "presentation": "peek",
            "verified": True,
            "failed": False,
        }
    ]
    assert ev.ledger_summary(None)["ledger_found"] is False


def test_aggregate_ledger_share_and_grades():
    dims = {
        "detour": False, "redirected": False, "panel": False, "answer_denies": False,
        "contradiction_suspect": False, "unverified_attempts": 0, "duplicates": 0,
        "occurrences": None, "right_page": None, "grounding": "none", "by": "none",
    }  # fmt: skip
    cases = [
        {"dimensions": dims, "grade": "tolerated", "pass": False, "right_passage": None},
        {"dimensions": dims, "grade": "pass", "pass": True, "right_passage": None},
        {"dimensions": dims, "right_passage": True, "pass": True},
    ]
    agg = ev._aggregate(cases, ledgers=[{"ledger_found": True}, {"ledger_found": False}])
    assert agg["ledger_share"] == 0.5
    assert agg["tier2_grades"] == {"pass": 1, "tolerated": 1, "fail": 0}
    assert agg["tier2_strict_pass"] == 1 and agg["right_passage"] == "1/1"


def test_cases_file_loading(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(
        json.dumps(
            [
                {
                    "id": "X1",
                    "tier": 3,
                    "turns": [{"text": "Show me.", "attach": True, "explicit_material": False}],
                    "expect": {
                        "tools": ["reader_goto"],
                        "pages": [1, 2],
                        "passage_any": ["a"],
                        "kind_any": ["statement"],
                        "printed_page": True,
                    },
                },
                {
                    "id": "X2",
                    "tier": 2,
                    "turns": [{"text": "What?", "attach": True}],
                    "expect": None,
                },
            ]
        )
    )
    x1, x2 = ev.load_cases_file(path)
    assert x1["turns"] == [("Show me.", True, False)]
    assert x1["expect"] == ({"reader_goto"}, {1, 2})
    assert x1["passages"] == ["a"] and x1["kinds"] == ["statement"] and x1["printed_page"]
    assert x2["expect"] is None and x2["tier"] == 2
    assert len(ev.select_cases(ev.CASES, [x1], only_file=False)) == len(ev.CASES) + 1
    assert ev.select_cases(ev.CASES, [x1], only_file=True) == [x1]


@pytest.mark.parametrize(
    "row",
    [{"turns": [{"text": "q"}]}, {"id": "a", "tier": 4, "turns": [{"text": "q"}]}, {"id": "a"}],
)
def test_cases_file_rejects_bad_rows(tmp_path, row):
    path = tmp_path / "c.json"
    path.write_text(json.dumps([row]))
    with pytest.raises(ValueError):
        ev.load_cases_file(path)


def test_shipped_book_cases_load():
    book = Path(__file__).resolve().parents[1] / "fixtures/living_document/book_live_cases.json"
    ids = [c["id"] for c in ev.load_cases_file(book)]
    assert ids == ["B1_bayes", "B2_conditional", "B3_page548", "B4_tier2"]


def test_builtin_explicit_cases_have_passages():
    explicit = [c for c in ev.CASES if c["expect"] is not None]
    assert explicit and all(c.get("passages") for c in explicit)


def test_fixture_generator_round_trips(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "fx", _PATH.with_name("make_living_document_fixture.py")
    )
    fx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fx)
    assert fx.build(tmp_path / "t.pdf") == []
