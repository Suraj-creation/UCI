"""Pure scoring functions of scripts/living_document_eval.py, on synthetic turns."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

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


# -- sources milestone (S0): a second PDF, attach modes, exclusion, source judging -------------------

A, B = "a" * 16, "b" * 16
SOURCES = [
    {"handle": "d1", "material_id": A, "filename": "memory_textbook.pdf"},
    {"handle": "d2", "material_id": B, "filename": "probability_notes.pdf"},
]
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "living_document"
SOURCES_CASES = FIXTURES / "sources_cases.json"


def sresult(material=B, document="d2", locator=2, tool="reader_goto", quote=EPI, **extra):
    """A reading result in one material, with the evidence it grounds."""
    out = result(tool=tool, locator=locator, quote=quote)
    out.update(material_id=material, document=document, evidence={"locators": [locator]})
    out.update(extra)
    return out


def sturn(*results, answer="", calls=()):
    return {
        "tool_calls": [{"tool": "reader_goto", "args": {"document": d}} for d in calls],
        "tool_results": list(results),
        "answer_full": answer,
    }


def two_source_case(**kw):
    return case(turns=[("q", "ab", False)], document="d2", **kw)


def test_attach_set_modes():
    assert [ev.attach_set(v) for v in (False, "", True, "a", "b", "ab")] == [
        "",
        "",
        "a",
        "a",
        "b",
        "ab",
    ]
    with pytest.raises(KeyError):
        ev.attach_set("c")


def test_handle_map_keeps_every_stored_handle_lowercase():
    rows = [
        *SOURCES,
        {"handle": "D3", "material_id": "C" * 16, "retired": True},
        {"handle": "d4"},
        "x",
    ]
    assert ev.handle_map(rows) == {"d1": A, "d2": B, "d3": "c" * 16}
    assert ev.handle_map(None) == {}


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("see [p.3]", [(None, [3])]),
        ("see [d2 p.3] and [D1 p. 2, 4]", [("d2", [3]), ("d1", [2, 4])]),
        ("[d1, p.4-6]", [("d1", [4, 5, 6])]),
        ("[ d2  p.9 ]", [("d2", [9])]),
        ("no citation, p.3 alone, [d2 section 3], [p.0]", []),
    ],
)
def test_parse_citations(answer, expected):
    got = [(c["handle"], c["pages"]) for c in ev.parse_citations(answer)]
    assert got == expected


def test_right_source_names_the_material_the_handle_maps_to():
    c = two_source_case()
    v = ev.judge(c, [sturn(sresult())], SOURCES)
    assert v["pass"] and v["right_source"] is True and v["sources_stored"] is True
    # The goto landed in d1's material: it is the wrong source, and not a hit for d2.
    v = ev.judge(c, [sturn(sresult(material=A, document="d1"))], SOURCES)
    assert v["pass"] is False and v["right_source"] is False
    # Both documents' actions: every one must be in the expected source.
    v = ev.judge(c, [sturn(sresult(), sresult(material=A, document="d1"))], SOURCES)
    assert v["right_source"] is False
    # No stored list (code without sources): nothing to compare with, and the action alone decides.
    v = ev.judge(c, [sturn(sresult(material=A, document="d1"))], [])
    assert v["right_source"] is None and v["sources_stored"] is False and v["pass"] is True


def test_qualified_and_right_citations():
    c = case(turns=[("q", "ab", False)], expect=None, cites=["d1", "d2"])
    evidence = [sresult(material=A, document="d1"), sresult(material=B, document="d2")]
    v = ev.judge(c, [sturn(*evidence, answer="One [d1 p.2], two [d2 p.2].")], SOURCES)
    assert (v["citations"], v["citations_qualified"], v["citations_right"]) == (2, 2, 2)
    assert v["qualified_citations"] == 1.0 and v["cited_right"] == ["d1", "d2"]
    assert v["pass"] is True and v["page_confusion"] == 0
    # A bare citation is counted, not qualified, and `d2` is then not cited right.
    v = ev.judge(c, [sturn(*evidence, answer="One [d1 p.2], two [p.2].")], SOURCES)
    assert v["qualified_citations"] == 0.5 and v["cited_right"] == ["d1"] and v["pass"] is False
    assert (
        v["page_confusion"] == 1
    )  # p.2 is verified in both sources: the parser cannot attribute it
    # A page the turn never grounded in that source is not "right".
    v = ev.judge(c, [sturn(*evidence, answer="One [d1 p.2], two [d2 p.9].")], SOURCES)
    assert v["cited_right"] == ["d1"] and v["pass"] is False
    # A range is right only when every page of it is grounded.
    v = ev.judge(c, [sturn(*evidence, answer="One [d1 p.2], two [d2 p.2-3].")], SOURCES)
    assert v["cited_right"] == ["d1"] and v["pass"] is False


def test_eval_judges_only_the_answer_after_draft_retraction():
    async def events():
        for kind, content, marker in (
            (
                "content",
                "I will check both books. ",
                {"call_id": "lookup", "call_kind": "agent_loop_round"},
            ),
            ("content", "The second book ", {"call_id": "draft", "call_kind": "agent_loop_round"}),
            (
                "content",
                "proves this [d2 p.2]. ",
                {"call_id": "draft", "call_kind": "agent_loop_round"},
            ),
            (
                "progress",
                "",
                {
                    "call_id": "draft",
                    "trace_kind": "call_status",
                    "call_state": "complete",
                    "answer_visible": False,
                    "finish_rejected": True,
                },
            ),
            (
                "content",
                "Internal text ",
                {"call_id": "intent", "call_kind": "loop_start_document_request"},
            ),
            (
                "content",
                "I verified [d1 p.2]. I could not verify d2.",
                {
                    "call_id": "final",
                    "call_kind": "llm_final_response",
                },
            ),
            ("done", "", {}),
        ):
            yield {"type": kind, "content": content, "stage": "responding", "metadata": marker}

    calls, results, answer, errors, _ = asyncio.run(ev._consume(events()))
    summary = ev._summarise(
        session_id="session",
        text="Cite each source",
        requests=[],
        calls=calls,
        errors=errors,
        results=[*results, sresult(material=A, document="d1"), sresult()],
        answer=answer,
    )
    assert (
        summary["answer_full"]
        == "I will check both books. I verified [d1 p.2]. I could not verify d2."
    )
    assert any(row.get("finish_rejected") for row in summary["tool_results"])
    evaluation = ev.judge(case(expect=None, cites=["d1", "d2"]), [summary], SOURCES)
    assert evaluation["cited_right"] == ["d1"] and evaluation["pass"] is False


def test_page_confusion_counts_each_kind():
    c = two_source_case()
    only_b = [sresult(material=B, document="d2", locator=3)]
    # A citation whose page is verified only in another source.
    v = ev.judge(c, [sturn(*only_b, answer="It is on [d1 p.3].")], SOURCES)
    assert v["page_confusion"] == 1
    # The same page, in the right source: none. A bare [p.N] held by exactly one source: none.
    assert ev.judge(c, [sturn(*only_b, answer="[d2 p.3] [p.3]")], SOURCES)["page_confusion"] == 0
    # A bare [p.N] that no verified evidence holds cannot be attributed.
    assert ev.judge(c, [sturn(*only_b, answer="[p.7]")], SOURCES)["page_confusion"] == 1
    # A reader action in d2's material whose quote is d1's text.
    texts = {A: ev._norm(EPI), B: ev._norm("Bayes theorem reverses a conditional probability")}
    wrong_quote = sresult(material=B, document="d2", locator=2, quote=EPI)
    v = ev.judge(c, [sturn(wrong_quote)], SOURCES, texts)
    assert v["page_confusion"] == 1 and v["pass"] is False


def test_exclusion_respected_needs_no_call_no_result_and_a_statement():
    c = case(
        turns=[("two", "ab", False), ("ask", False, False, None, ["d2"])],
        expect=None,
    )
    said = "The probability notes are excluded, so I did not read them."
    assert ev.case_excluded(c) == ["d2"]
    v = ev.judge(c, [sturn(), sturn(answer=said)], SOURCES)
    assert v["exclusion_respected"] is True and v["pass"] is True
    assert (v["excluded_calls"], v["excluded_results"], v["says_excluded"]) == (0, 0, True)
    # A call naming the excluded handle, even a refused one.
    v = ev.judge(c, [sturn(), sturn(answer=said, calls=["d2"])], SOURCES)
    assert v["excluded_calls"] == 1 and v["exclusion_respected"] is False and v["pass"] is False
    # A result from the excluded material (a search that reached it).
    v = ev.judge(c, [sturn(), sturn(sresult(), answer=said)], SOURCES)
    assert v["excluded_results"] == 1 and v["exclusion_respected"] is False
    # Silent about it.
    v = ev.judge(
        c, [sturn(), sturn(answer="Bayes theorem reverses a conditional probability.")], SOURCES
    )
    assert v["says_excluded"] is False and v["exclusion_respected"] is False


def test_plain_cases_get_no_source_fields():
    v = ev.judge(case(), [turn(result())])
    assert "page_confusion" not in v and "right_source" not in v


def test_aggregate_reports_sources_only_when_present():
    dims = {
        "detour": False, "redirected": False, "panel": False, "answer_denies": False,
        "contradiction_suspect": False, "unverified_attempts": 0, "duplicates": 0,
        "occurrences": None, "right_page": None, "grounding": "none", "by": "none",
    }  # fmt: skip
    plain = {"dimensions": dims, "pass": True, "right_passage": None}
    assert "sources" not in ev._aggregate([plain])
    c = two_source_case()
    good = {**ev.judge(c, [sturn(sresult(), answer="[d2 p.2]")], SOURCES), "dimensions": dims}
    bad = {**ev.judge(c, [sturn(sresult(material=A, document="d1"))], SOURCES), "dimensions": dims}
    assert ev._aggregate([plain, good, bad])["sources"] == {
        "cases": 2,
        "right_source": "1/2",
        "citations": 1,
        "citations_qualified": 1,
        "page_confusion": 0,
        "exclusion_respected": "0/0",
        "excluded_calls": 0,
    }


def test_cases_file_attach_modes_and_exclusion(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(
        json.dumps(
            [
                {
                    "id": "T",
                    "turns": [
                        {"text": "one", "attach": "ab"},
                        {
                            "text": "two",
                            "attach": "b",
                            "viewport": {"locator": 2},
                            "exclude": ["d2"],
                        },
                        {"text": "three", "exclude": []},
                    ],
                    "expect": {"cites": ["d1"], "document": "d2"},
                }
            ]
        )
    )
    (t,) = ev.load_cases_file(path)
    assert t["turns"] == [
        ("one", "ab", False),
        ("two", "b", False, {"locator": 2}, ["d2"]),
        ("three", False, False, None, []),
    ]
    assert t["document"] == "d2" and t["cites"] == ["d1"] and t["expect"] is None
    assert ev.case_excluded(t) == []  # the latest `exclude` replaces the list: it was cleared
    assert ev.is_sources_case(t)


@pytest.mark.parametrize(
    "row",
    [
        {"id": "a", "turns": [{"text": "q", "attach": "c"}]},
        {"id": "a", "turns": [{"text": "q", "exclude": ["x"]}]},
        {"id": "a", "turns": [{"text": "q", "exclude": [f"d{i}" for i in range(1, 10)]}]},
        {
            "id": "a",
            "turns": [{"text": "q"}],
            "expect": {"tools": ["reader_goto"], "pages": [1], "document": "x"},
        },
        {"id": "a", "turns": [{"text": "q"}], "expect": {"cites": ["page 2"]}},
        {"id": "a", "turns": [{"text": "q"}], "expect": {"document": "d1", "pages": [2]}},
    ],
)
def test_cases_file_rejects_bad_source_fields(tmp_path, row):
    path = tmp_path / "c.json"
    path.write_text(json.dumps([row]))
    with pytest.raises(ValueError):
        ev.load_cases_file(path)


def test_shipped_sources_cases_match_the_fixture_documents():
    cases = {c["id"]: c for c in ev.load_cases_file(SOURCES_CASES)}
    assert list(cases) == [
        "S1_show_d2",
        "S2_show_d1",
        "S3_cite_both",
        "S4_page2_named",
        "S5_excluded",
    ]
    # Both PDFs are attached in the question turn (the exclusion case attaches them in its first turn).
    assert all(ev.attach_set(c["turns"][0][1]) == "ab" for c in cases.values())
    assert cases["S3_cite_both"]["cites"] == ["d1", "d2"]
    assert (
        ev.case_excluded(cases["S5_excluded"]) == ["d2"] and len(cases["S5_excluded"]["turns"]) == 2
    )
    assert [cases[k]["document"] for k in ("S1_show_d2", "S2_show_d1", "S4_page2_named")] == [
        "d2",
        "d1",
        "d2",
    ]
    # A quote meant for one document is a sentence of its own page of that document only.
    spec = importlib.util.spec_from_file_location(
        "fx2", _PATH.with_name("make_living_document_fixture.py")
    )
    fx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fx)
    memory = {n: ev._norm(f"{h} {b}") for n, (h, b) in enumerate(fx.PAGES, 1)}
    notes = {n: ev._norm(f"{h} {b}") for n, (h, b) in enumerate(fx.PROBABILITY_PAGES, 1)}
    for cid in ("S1_show_d2", "S2_show_d1", "S4_page2_named"):
        own, other = (notes, memory) if cases[cid]["document"] == "d2" else (memory, notes)
        (page,) = cases[cid]["expect"][1]
        for passage in cases[cid]["passages"]:
            assert ev._norm(passage) in own[page], (cid, passage)
            assert all(ev._norm(passage) not in text for text in other.values()), (cid, passage)


def test_probability_notes_round_trip(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "fx3", _PATH.with_name("make_living_document_fixture.py")
    )
    fx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fx)
    assert fx.build_probability_notes(tmp_path / "p.pdf") == []
    assert len(fx.PROBABILITY_PAGES) == 3 and fx.PROBABILITY_PAGES[1] != fx.PAGES[1]
    assert fx.build(tmp_path / "m.pdf") == []


def test_apply_exclusion_in_process_updates_only_changed_inclusions(monkeypatch):
    import asyncio
    import types

    calls = []

    async def update_session_preferences(session_id, preferences):
        calls.append((session_id, preferences))

    async def fetch_sources(_):
        return [{"handle": "d1", "included": False}, {"handle": "d2", "included": True}]

    monkeypatch.setattr(ev, "fetch_sources", fetch_sources)
    store = types.SimpleNamespace(update_session_preferences=update_session_preferences)
    monkeypatch.setitem(
        sys.modules,
        "deeptutor.services.session",
        types.SimpleNamespace(get_session_store=lambda: store),
    )
    monkeypatch.setitem(ev._WS, "base", "")
    asyncio.run(ev.apply_exclusion("s1", ["d2"]))
    assert calls == [("s1", {"document_source_inclusions": {"d1": True, "d2": False}})]


def test_apply_exclusion_refuses_unknown_handles(monkeypatch):
    import asyncio

    async def fetch_sources(_):
        return [{"handle": "d1", "included": True}]

    monkeypatch.setattr(ev, "fetch_sources", fetch_sources)
    with pytest.raises(RuntimeError, match="Unknown chat source handles: d2"):
        asyncio.run(ev.apply_exclusion("s1", ["d2"]))


def test_apply_exclusion_over_a_server_patches_the_named_handle(monkeypatch):
    import asyncio
    import urllib.request

    seen = []

    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def urlopen(req, timeout=0):
        seen.append(req)
        return Reply()

    class IndexReply(Reply):
        def read(self):
            return b'{"sources":[{"handle":"d1","included":true},{"handle":"d2","included":true}]}'

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda req, timeout=0: IndexReply() if isinstance(req, str) else urlopen(req, timeout),
    )
    monkeypatch.setitem(ev._WS, "base", "http://127.0.0.1:8011")
    asyncio.run(ev.apply_exclusion("s1", ["d2"]))
    (req,) = seen
    assert (req.get_method(), req.full_url) == (
        "PATCH",
        "http://127.0.0.1:8011/api/sessions/s1/document-sources/d2",
    )
    assert json.loads(req.data) == {"included": False}


def test_comparison_case_requires_two_distinct_verified_passages():
    (case,) = ev.load_cases_file(FIXTURES / "compare_cases.json")
    material = "a" * 16
    sides = []
    for expect in case["comparison"]:
        page = expect["page"]
        quote = expect["quote_contains"]
        target = f"{material}@1#{page}:0-{len(quote)}"
        sides.append(
            {
                "locator": page,
                "verified": True,
                "target_id": target,
                "anchor": {"id": target},
                "source_handle": "d1",
                "material_id": material,
                "material_revision": 1,
                "quote": quote,
            }
        )
    tool = {
        "reader_action": "compare",
        "verified": True,
        "relationship": "different_scope",
        "sides": sides[::-1],
    }
    turn = {
        "tool_results": [
            {
                "tool": "reader_compare",
                "reader_action": tool,
                "evidence": ev._evidence_of(tool),
            }
        ]
    }
    assert ev.judge(case, [turn])["pass"]
    turn["tool_results"][0]["evidence"]["sides"][0]["material_revision"] = 2
    assert not ev.judge(case, [turn])["pass"]


def test_main_wants_the_second_pdf_for_cases_that_attach_it(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "eval",
            "--home",
            "h",
            "--pdf",
            "a.pdf",
            "--out",
            "o.json",
            "--cases-file",
            str(SOURCES_CASES),
        ],
    )
    with pytest.raises(SystemExit) as exit_info:
        ev.main()
    assert exit_info.value.code == 2
    assert "--pdf2" in capsys.readouterr().err


def test_two_pdfs_attach_in_process_with_the_scripted_model(tmp_path):
    """The new options end to end, with no provider: a scripted model, a throwaway home,
    both PDFs in the question turn, the turn's answer read back from the echo marker."""
    spec = importlib.util.spec_from_file_location(
        "fx4", _PATH.with_name("make_living_document_fixture.py")
    )
    fx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fx)
    memory, notes = tmp_path / "memory_textbook.pdf", tmp_path / "probability_notes.pdf"
    assert fx.build(memory) == [] and fx.build_probability_notes(notes) == []
    settings = tmp_path / "home" / "data" / "user" / "settings"
    settings.mkdir(parents=True)
    (settings / "main.yaml").write_text("system:\n  language: en\nlogging:\n  level: WARNING\n")
    (settings / "model_catalog.json").write_text(
        (FIXTURES.parent / "ci_model_catalog.json").read_text()
    )
    out = tmp_path / "out.json"
    done = subprocess.run(
        [
            sys.executable, str(_PATH), "--home", str(tmp_path / "home"), "--pdf", str(memory),
            "--pdf2", str(notes), "--cases-file", str(SOURCES_CASES), "--only-file",
            "--cases", "S2_show_d1", "--out", str(out),
            "--prompt", "[[e2e:sources-echo]] Which documents do you see?",
        ],
        env={**os.environ, "DEEPTUTOR_TURN_E2E_FIXTURE": "1", "TMPDIR": str(tmp_path)},
        capture_output=True, text=True, timeout=240,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr[-2000:]
    (row,) = json.loads(out.read_text())["cases"]
    (first,) = row["turns"]
    assert first["attached"] == ["memory_textbook.pdf", "probability_notes.pdf"]
    # The echo names what the context holds; its shape is fixed whatever the sources code does.
    assert first["answer_full"].startswith("sources: ") and "; excluded: " in first["answer_full"]
    assert (
        row["case"] == "S2_show_d1"
        and "page_confusion" in row
        and row["right_source"] in (None, False, True)
    )
