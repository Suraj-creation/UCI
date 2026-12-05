from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from deeptutor import reading
from deeptutor.capabilities.reading import MATERIAL_ID_KEY, ReadingCapability
from deeptutor.capabilities.reading.tools import (
    ReaderCompareTool,
    ReaderGotoTool,
    ReaderPresentTool,
    ReadMaterialTool,
    ViewFigureTool,
)
from deeptutor.core.context import UnifiedContext
from deeptutor.multi_user import learning_access
from deeptutor.reading.anchors import resolve_anchor

pymupdf = pytest.importorskip("pymupdf")

FIRST = "The procedure requires an independent review."
SECOND = "The procedure does not require an independent review."
SCOPE = "For draft reports, an editor may revise the summary."
REPORTS = "A final report keeps a signed summary."


@pytest.fixture
def books(monkeypatch, tmp_path: Path):
    store = reading.ReadingStore(tmp_path / "reading")
    monkeypatch.setattr(reading, "ReadingStore", lambda: store)
    monkeypatch.setattr(learning_access, "current_learning_policy", lambda: None)
    sources = []
    for source_id, title, pages in (
        ("a" * 16, "First Handbook", [FIRST, SCOPE]),
        ("b" * 16, "Second Handbook", [SECOND, REPORTS]),
    ):
        with pymupdf.open() as document:
            for number, body in enumerate(pages, start=101):
                page = document.new_page()
                page.insert_text((72, 92), body)
                page.insert_text((72, 720), str(number))
            pdf = document.tobytes()
        sources.append(
            store.ingest_units(
                source_id,
                filename=f"{title}.pdf",
                units=pages,
                unit="page",
                title=title,
                mime="application/pdf",
                render_mode="pdf",
                raw_data=pdf,
                outline=[reading.OutlineEntry(title=title, level=1, locator=1)],
            )
        )
    return store, sources


def _context(books, message="Do these handbooks require independent review?"):
    _, sources = books
    return UnifiedContext(
        session_id="comparison",
        user_message=message,
        metadata={
            MATERIAL_ID_KEY: sources[1].material_id,
            "reading_sources": {
                "default": "d2",
                "sources": [
                    {
                        "handle": handle,
                        "material_id": material.material_id,
                        "revision": material.revision,
                    }
                    for handle, material in zip(("d1", "d2"), sources, strict=True)
                ],
            },
        },
    )


def _run(tool, context, **kwargs):
    args = ReadingCapability().augment_kwargs(tool.name, kwargs, context)
    return asyncio.run(tool.execute(**args))


def _quote(document, quote, locator=1):
    return {"document": document, "quote": quote, "locator": locator}


def test_exact_quotes_on_equal_page_numbers_keep_both_source_revisions(books):
    store, sources = books
    context = _context(books)
    result = _run(
        ReaderCompareTool(),
        context,
        a=_quote("d1", FIRST),
        b=_quote("d2", SECOND),
        relationship="contradiction",
        rationale="Both describe the procedure and take opposite positions on independent review.",
        confidence="medium",
        limitations="The two pages do not identify the edition in force.",
    )

    assert result.success and result.metadata["reader_action"] == "compare"
    assert result.metadata["relationship"] == "contradiction"
    assert result.metadata["confidence"] == "medium"
    assert "edition in force" in result.metadata["limitations"]
    assert "independent review" in result.metadata["rationale"]
    assert "[d1 p.1]" in result.content and "[d2 p.1]" in result.content
    assert "presentation" not in result.metadata

    expected = zip(result.metadata["sides"], sources, ("d1", "d2"), (FIRST, SECOND), strict=True)
    for side, source, handle, body in expected:
        assert side["source_handle"] == handle and side["material_id"] == source.material_id
        assert side["verified"] and side["material_revision"] == 1 and side["locator"] == 1
        assert side["quote"] == body and side["target_id"] == side["anchor"]["id"]
        assert side["anchor"]["rects"] and "presentation" not in side
        resolved = resolve_anchor(store, side["target_id"])
        assert resolved.status == "current" and resolved.text == body
    assert result.metadata["sides"][0]["target_id"] != result.metadata["sides"][1]["target_id"]
    ledger = context.extension("reading")["tool_binding"]["reader_actions"]
    assert [side["evidence"] for side in ledger[-1]["sides"]] == [
        side["target_id"] for side in result.metadata["sides"]
    ]


def test_compare_accepts_existing_anchors_in_the_same_material(books):
    context = _context(books)
    goto = ReaderGotoTool()
    first = _run(goto, context, **_quote("d1", FIRST))
    second = _run(goto, context, **_quote("d1", SCOPE, locator=2))

    result = _run(
        ReaderCompareTool(),
        context,
        a=first.metadata["target_id"],
        b={"anchor": second.metadata["target_id"], "document": "d1"},
    )

    assert result.success and result.metadata["relationship"] == "no_relationship_established"
    assert [side["target_id"] for side in result.metadata["sides"]] == [
        first.metadata["target_id"],
        second.metadata["target_id"],
    ]


@pytest.mark.parametrize(
    ("left", "right", "allowed"),
    [
        (FIRST, "an independent review.", False),
        ("The procedure requires an independent", "requires an independent review.", False),
        ("The procedure", "an independent review.", True),
    ],
    ids=("nested", "overlapping", "disjoint"),
)
def test_comparison_passages_on_one_page_need_disjoint_ranges(books, left, right, allowed):
    result = _run(
        ReaderCompareTool(),
        _context(books),
        a=_quote("d1", left),
        b=_quote("d1", right),
    )

    assert result.success is allowed
    assert ("sides" in result.metadata) is allowed


def test_query_pairs_verify_real_passages_but_do_not_infer_the_relationship(books):
    result = _run(
        ReaderCompareTool(),
        _context(books),
        a={"document": "d1", "query": FIRST},
        b={"document": "d2", "query": SECOND},
        relationship="agreement",
        rationale="They agree.",
        confidence="high",
    )

    assert result.success
    assert [side["quote"] for side in result.metadata["sides"]] == [FIRST, SECOND]
    assert result.metadata["relationship"] == "no_relationship_established"
    assert result.metadata["confidence"] == "unassessed"


def test_different_claims_do_not_publish_an_unsupported_contradiction(books):
    result = _run(
        ReaderCompareTool(),
        _context(books),
        a=_quote("d1", SCOPE, 2),
        b=_quote("d2", REPORTS, 2),
        relationship="contradiction",
        rationale="The authors contradict each other.",
        confidence="high",
    )

    assert result.success and result.metadata["relationship"] == "no_relationship_established"
    assert result.metadata["confidence"] == "unassessed"
    assert "contradict each other" not in result.metadata["rationale"]
    assert "contradiction" in result.metadata["limitations"]


@pytest.mark.parametrize(
    "problem", ["excluded", "denied", "stale", "wrong_page", "wrong_book", "same_anchor"]
)
def test_a_side_that_does_not_verify_cannot_publish_a_pair(books, monkeypatch, problem):
    _, (first, second) = books
    context = _context(books)
    a = _quote("d2", SECOND)
    b = _quote("d1", FIRST)
    scope = context.metadata["reading_sources"]
    if problem == "excluded":
        scope["excluded"] = [{"handle": "d1", "title": "First Handbook"}]
        scope["sources"] = scope["sources"][1:]
    elif problem == "denied":
        monkeypatch.setattr(
            learning_access,
            "current_learning_policy",
            lambda: {
                "reading": {"material_ids": [second.material_id]},
            },
        )
    elif problem == "stale":
        b = {"anchor": f"{first.material_id}@2#1:0-{len(FIRST)}", "document": "d1"}
    elif problem == "wrong_page":
        b["locator"] = 2
    elif problem == "wrong_book":
        b["document"] = "d2"
    else:
        b = a.copy()

    result = _run(ReaderCompareTool(), context, a=a, b=b)

    assert not result.success
    assert {"reader_action", "sides"}.isdisjoint(result.metadata)
    assert FIRST not in result.content and SECOND not in result.content
    if problem == "excluded":
        assert "excluded" in result.content.lower()


def test_an_excluded_name_does_not_fall_back_to_the_default_book(books):
    capability = ReadingCapability()
    context = _context(books, "Show me the review rule in the First Handbook.")
    scope = context.metadata["reading_sources"]
    scope["sources"] = scope["sources"][1:]
    scope["excluded"] = [{"handle": "d1", "title": "First Handbook"}]

    prompt = capability.system_block(context, language="en", prompts={}).content
    assert "excluded" in prompt.lower() and 'd1: "First Handbook"' in prompt
    fallback_calls = []

    async def call_function(*args):
        fallback_calls.append(args)

    asyncio.run(
        capability._follow_through(
            context,
            {"completed": True},
            call_function=call_function,
            dispatch_tool=call_function,
        )
    )
    assert fallback_calls == []


def test_no_sources_can_still_explain_an_excluded_book(books):
    capability = ReadingCapability()
    context = _context(books)
    context.metadata["reading_sources"] = {
        "default": None,
        "sources": [],
        "excluded": [{"handle": "d1", "title": "First Handbook"}],
    }
    assert capability.is_active(context)
    assert (
        'd1: "First Handbook"'
        in capability.system_block(context, language="en", prompts={}).content
    )
    result = _run(ReadMaterialTool(), context, document="d1", locators="1")
    assert (
        not result.success and "excluded" in result.content.lower() and FIRST not in result.content
    )


def test_comparison_requires_a_handle_for_each_quote_in_a_scoped_turn(books):
    result = _run(
        ReaderCompareTool(),
        _context(books),
        a={"quote": SECOND},
        b=_quote("d2", REPORTS, 2),
    )
    assert not result.success and "document handle" in result.content
    assert "sides" not in result.metadata


@pytest.mark.parametrize("is_comparison", [True, False])
@pytest.mark.parametrize("cross_source", [True, False])
def test_follow_through_uses_a_semantic_choice_over_verified_anchors(
    books,
    is_comparison,
    cross_source,
):
    capability = ReadingCapability()
    request = (
        "Do the two handbooks apply the same rule for independent review?"
        if is_comparison
        else "What does each handbook discuss this week?"
    )
    context = _context(books, request)
    second_passage = SECOND if cross_source else SCOPE
    if not cross_source:
        context.metadata.pop("reading_sources")
        context.metadata[MATERIAL_ID_KEY] = books[1][0].material_id
    first_args = _quote("d1", FIRST) if cross_source else {"locator": 1, "quote": FIRST}
    second_args = _quote("d2", SECOND) if cross_source else {"locator": 2, "quote": SCOPE}
    first = _run(ReaderGotoTool(), context, **first_args)
    second = _run(ReaderGotoTool(), context, **second_args)
    relationship = "contradiction" if cross_source else "different_scope"
    calls, dispatched = [], []

    async def scenario():
        async def early_intent():
            return {"action": "teach", "request_words": request}

        intent = asyncio.create_task(early_intent())
        context.extension("reading")["intent_task"] = intent
        await intent

        async def interpret(messages, schema):
            name = schema["function"]["name"]
            calls.append(name)
            assert name == "document_comparison"
            assert FIRST in messages[-1]["content"] and second_passage in messages[-1]["content"]
            if not is_comparison:
                return {"a": 0, "b": 0, "request_words": ""}
            return {
                "a": 1,
                "b": 2,
                "request_words": request,
                "relationship": relationship,
                "rationale": "The first defines the review requirement and the other passage supplies its comparison context.",
            }

        async def dispatch(name, args):
            assert name == "reader_compare"
            result = await ReaderCompareTool().execute(
                **capability.augment_kwargs(name, args, context)
            )
            dispatched.append(result.metadata)
            return result.metadata

        await capability.post_loop(
            context,
            None,
            result={"completed": True, "response": "Here is what each handbook says."},
            call_function=interpret,
            dispatch_tool=dispatch,
        )

    asyncio.run(scenario())
    assert calls == ["document_comparison"]
    if is_comparison:
        (paired,) = dispatched
        assert paired["reader_action"] == "compare"
        assert [side["target_id"] for side in paired["sides"]] == [
            first.metadata["target_id"],
            second.metadata["target_id"],
        ]
        assert paired["relationship"] == relationship
    else:
        assert dispatched == []


def test_comparison_intent_can_verify_a_passage_before_publishing_the_pair(books):
    capability = ReadingCapability()
    context = _context(books, "Would the independent review requirement also apply to drafts?")
    context.metadata[MATERIAL_ID_KEY] = books[1][0].material_id
    context.metadata.pop("reading_sources")

    async def scenario():
        async def classify(*args):
            return {"action": "compare", "request_words": context.user_message}

        capability.loop_starting(context, call_function=classify)
        await context.extension("reading")["intent_task"]
        args = capability.augment_kwargs("reader_goto", {"locator": 1, "quote": FIRST}, context)
        result = await ReaderGotoTool().execute(**args)
        assert result.metadata["verified"] is True
        assert "reader_action" not in result.metadata
        assert "reader_compare" in result.content and result.metadata["target_id"] in result.content
        assert not context.extension("reading")["tool_binding"].get("shown_verified")

    asyncio.run(scenario())


def test_single_document_intent_can_request_a_paired_comparison(books):
    capability = ReadingCapability()
    context = _context(books, "Does the independent review rule hold for a draft?")
    context.metadata.pop("reading_sources")

    async def follow_intent():
        async def classify(*args):
            return {
                "action": "compare",
                "request_words": context.user_message,
                "search_query": "independent review",
            }

        capability.loop_starting(context, call_function=classify)
        await context.extension("reading")["intent_task"]
        first = capability.finish_instruction(context, "The review rules differ.")
        assert "reader_compare" in first and "both source passages" in first
        assert capability.finish_instruction(context, "I compared these.") == ""

    asyncio.run(follow_intent())


def test_figure_and_presentation_tools_respect_document_handles(books):
    _, (first, second) = books
    context = _context(books)
    result = _run(ReaderPresentTool(), context, document="d1", state="minimized")
    assert result.success and result.metadata["material_id"] == first.material_id
    assert result.metadata["source_handle"] == "d1"
    assert result.metadata["material_id"] != second.material_id

    roster = context.metadata["reading_sources"]
    roster["sources"] = roster["sources"][1:]
    roster["excluded"] = [{"handle": "d1", "title": "First Handbook"}]
    refused = _run(ViewFigureTool(), context, document="d1", name="image-01.png")
    assert not refused.success and "excluded" in refused.content.lower()
