from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from deeptutor import reading
from deeptutor.capabilities.reading import MATERIAL_ID_KEY, ReadingCapability
from deeptutor.capabilities.reading.compare import ReaderCompareTool
from deeptutor.capabilities.reading.tools import (
    MaterialOutlineTool,
    ReaderGotoTool,
    ReadMaterialTool,
    SearchMaterialTool,
)
from deeptutor.core.context import UnifiedContext
from deeptutor.multi_user import learning_access
from deeptutor.runtime.stream_bus import StreamBus

pymupdf = pytest.importorskip("pymupdf")

ALPHA = "Gravity accelerates a falling object."
BETA = "Gravity is the attraction between masses."


@pytest.fixture
def books(monkeypatch, tmp_path: Path):
    store = reading.ReadingStore(tmp_path / "reading")
    monkeypatch.setattr(reading, "ReadingStore", lambda: store)
    monkeypatch.setattr(learning_access, "current_learning_policy", lambda: None)
    manifests = []
    for source_id, name, quote in (
        ("a" * 16, "First Book", ALPHA),
        ("b" * 16, "Second Book", BETA),
    ):
        with pymupdf.open() as document:
            page = document.new_page()
            page.insert_text((70, 90), quote)
            raw_pdf = document.tobytes()
        manifests.append(
            store.ingest_units(
                source_id,
                filename=f"{name}.pdf",
                units=[quote],
                unit="page",
                title=name,
                mime="application/pdf",
                render_mode="pdf",
                raw_data=raw_pdf,
                outline=[reading.OutlineEntry(title=name, level=1, locator=1)],
            )
        )
    return tuple(manifests)


def _context(books, *, roster: bool = True, stale: bool = False):
    first, second = books
    metadata = {MATERIAL_ID_KEY: second.material_id}
    if roster:
        metadata["reading_sources"] = {
            "default": "d2",
            "sources": [
                {
                    "handle": "d1",
                    "material_id": first.material_id,
                    "revision": first.revision + int(stale),
                },
                {"handle": "d2", "material_id": second.material_id, "revision": second.revision},
            ],
        }
    return UnifiedContext(
        session_id="test-sources", user_message="Teach me about gravity", metadata=metadata
    )


def _run(tool, context, **kwargs):
    return asyncio.run(
        tool.execute(**ReadingCapability().augment_kwargs(tool.name, kwargs, context))
    )


def test_search_all_reports_both_books_at_the_same_locator(books):
    first, second = books
    result = _run(SearchMaterialTool(), _context(books), query="gravity", document="all", limit=2)

    assert result.success
    assert not {"material_id", "material_revision"} & result.metadata.keys()
    for hit in result.metadata["hits"]:
        assert hit["locator"] == 1
    assert [
        (hit["source_handle"], hit["material_id"], hit["material_revision"])
        for hit in result.metadata["hits"]
    ] == [
        ("d1", first.material_id, first.revision),
        ("d2", second.material_id, second.revision),
    ]
    assert [row["source_handle"] for row in result.sources] == ["d1", "d2"]
    assert "d1" in result.content and ALPHA in result.content
    assert "d2" in result.content and BETA in result.content


def test_selected_book_drives_read_highlight_and_outline(books):
    first, second = books
    context = _context(books)

    read = _run(ReadMaterialTool(), context, document="d1", locators="1")
    assert read.success and ALPHA in read.content and BETA not in read.content
    assert read.metadata["material_id"] == first.material_id
    assert read.metadata["source_handle"] == "d1"
    assert read.sources[0]["source_handle"] == "d1"
    default = _run(ReadMaterialTool(), context, locators="1")
    assert default.metadata["material_id"] == second.material_id
    assert default.metadata["source_handle"] == "d2"

    mark = _run(ReaderGotoTool(), context, document="d1", locator=1, quote=ALPHA)
    assert mark.success and mark.metadata["verified"] and mark.metadata["quote"] == ALPHA
    assert mark.metadata["source_handle"] == "d1"
    assert mark.metadata["material_revision"] == first.revision
    assert mark.metadata["material_id"] == first.material_id
    assert mark.metadata["anchor"]["rects"]
    assert mark.metadata["target_id"].startswith(f"{first.material_id}@{first.revision}#1:")
    wrong_book = _run(ReaderGotoTool(), context, document="d1", locator=1, quote=BETA)
    assert wrong_book.success and wrong_book.metadata["verified"] is False
    assert "anchor" not in wrong_book.metadata
    outline = _run(MaterialOutlineTool(), context, document="d1")
    assert "First Book" in outline.content and "Second Book" not in outline.content
    assert outline.metadata["source_handle"] == "d1"


@pytest.mark.parametrize("kind", ["unknown", "forbidden", "stale"])
def test_invalid_handle_cannot_fall_back_to_the_other_book(books, monkeypatch, kind):
    first, second = books
    if kind == "forbidden":
        monkeypatch.setattr(
            learning_access,
            "current_learning_policy",
            lambda: {
                "reading": {"material_ids": [second.material_id]},
            },
        )
    context = _context(books, stale=kind == "stale")
    handle = first.material_id if kind == "unknown" else "d1"

    result = _run(ReaderGotoTool(), context, document=handle, locator=1, quote=BETA)
    assert not result.success
    assert not result.metadata.get("reader_action")
    assert ALPHA not in result.content and BETA not in result.content
    assert first.material_id not in result.content
    if kind != "unknown":
        search = _run(SearchMaterialTool(), context, document="all", query="gravity")
        assert search.success
        assert {hit["source_handle"] for hit in search.metadata["hits"]} == {"d2"}
        assert "d1" in search.metadata["unavailable_documents"]


def test_system_prompt_lists_only_verified_source_titles(books, monkeypatch):
    first, second = books
    capability = ReadingCapability()
    context = _context(books)
    prompt = capability.system_block(context, language="en", prompts={}).content
    assert 'd1: "First Book"' in prompt
    assert 'd2: "Second Book"' in prompt
    assert 'document="all"' in prompt

    monkeypatch.setattr(
        learning_access,
        "current_learning_policy",
        lambda: {
            "reading": {"material_ids": [second.material_id]},
        },
    )
    limited = capability.system_block(context, language="en", prompts={}).content
    assert "First Book" not in limited and first.material_id not in limited
    assert 'd2: "Second Book"' in limited


def test_workspace_detour_returns_qualified_source_hits(books):
    context = _context(books)
    capability = ReadingCapability()
    note = asyncio.run(
        capability.tool_result_note(
            "workspace_search",
            {"query": "gravity"},
            {},
            context,
        )
    )
    assert "search_material" in note and "d1" in note and "d2" in note
    assert ALPHA in note and BETA in note


def test_named_source_intent_recovers_the_scoped_passage(books):
    capability = ReadingCapability()
    context = _context(books)
    context.user_message = "Show me how the First Book defines gravity."

    async def scenario():
        async def classify(messages, schema):
            if schema["function"]["name"] == "document_request":
                assert "d1" in messages[-1]["content"]
                return {
                    "action": "highlight",
                    "request_words": context.user_message,
                    "document": "d1",
                    "search_query": "gravity",
                }
            assert ALPHA in messages[-1]["content"] and BETA not in messages[-1]["content"]
            return {"locator": 1, "quote": ALPHA}

        async def dispatch(name, args):
            assert args["document"] == "d1"
            result = await ReaderGotoTool().execute(
                **capability.augment_kwargs(name, args, context)
            )
            assert result.metadata["source_handle"] == "d1"
            assert result.metadata["target_id"] == result.metadata["anchor"]["id"]
            return result.metadata

        await capability.pre_loop(context, None)
        capability.loop_starting(context, call_function=classify)
        task = context.extension("reading").get("intent_task")
        if task is not None:
            await task
        return await capability._follow_through(
            context,
            {"completed": True},
            call_function=classify,
            dispatch_tool=dispatch,
        )

    outcome = asyncio.run(scenario())
    assert outcome and outcome["verified"] is True


def test_finish_explains_an_excluded_source_named_by_the_semantic_plan(books):
    capability = ReadingCapability()
    context = _context(books)
    context.user_message = "What does the First Book say about gravity?"
    roster = context.metadata["reading_sources"]
    roster["sources"] = roster["sources"][1:]
    roster["excluded"] = [{"handle": "d1", "title": "First Book"}]

    async def scenario():
        async def classify(messages, schema):
            assert 'Excluded d1: "First Book"' in messages[-1]["content"]
            return {"action": "none", "document": "d1", "request_words": "the First Book"}

        await capability.pre_loop(context, None)
        capability.loop_starting(context, call_function=classify)
        await context.extension("reading")["intent_task"]
        return capability.finish_instruction(
            context, "The other book says gravity attracts masses."
        )

    instruction = asyncio.run(scenario())
    assert "d1 is excluded by the learner" in instruction
    assert "Tell the learner its status" in instruction


def test_qualified_citations_require_verified_marks_from_the_named_source(books):
    capability = ReadingCapability()
    context = _context(books)
    _run(ReaderGotoTool(), context, document="d1", locator=1, quote=ALPHA)
    _run(ReadMaterialTool(), context, document="d2", locators="1")
    reply = "Both describe gravity [d1 p.1] and [d2 p.1]."
    instruction = capability.finish_instruction(context, reply)
    assert "verified" in instruction and "[d2 p.1]" in instruction

    checked = _context(books)
    _run(ReaderGotoTool(), checked, document="d1", locator=1, quote=ALPHA)
    _run(ReaderGotoTool(), checked, document="d2", locator=1, quote=BETA)
    assert capability.finish_instruction(checked, reply) == ""


@pytest.mark.parametrize(
    "existing, intent, verified, expected",
    [
        ("", "compare", True, ("[d1 p.1]", "[d2 p.1]")),
        (" [d1 p.1]", "compare", True, ("[d2 p.1]",)),
        (" [d1 p.1] [d2 p.1]", "compare", True, ()),
        ("", "none", True, ()),
        ("", "compare", False, ()),
    ],
)
def test_comparison_finishes_with_verified_links_without_source_coverage(
    books,
    existing,
    intent,
    verified,
    expected,
):
    capability = ReadingCapability()
    context = _context(books)
    context.user_message = (
        "Compare the explanations in these texts."
        if intent == "compare"
        else "Compare the explanations without page citations."
    )
    answer = "The first gives an effect and the second defines gravity."

    async def classify(_messages, schema):
        assert schema["function"]["name"] == "document_request"
        return {"action": intent, "request_words": context.user_message, "document": "all"}

    async def dispatch(*_args):
        raise AssertionError("A completed comparison should need no follow-through model call.")

    async def run():
        await capability.pre_loop(context, None)
        capability.loop_starting(context, call_function=classify)
        await context.extension("reading")["intent_task"]
        if intent == "compare":
            assert "reader_compare" in capability.finish_instruction(context, answer)
        args = {
            "a": {"document": "d1", "locator": 1, "quote": ALPHA},
            "b": {"document": "d2", "locator": 1, "quote": BETA if verified else ALPHA},
        }
        if intent == "compare" and verified:
            for side in args.values():
                inspection = await ReaderGotoTool().execute(
                    **capability.augment_kwargs("reader_goto", side, context)
                )
                assert inspection.metadata.get("passage_inspection") is True
                side["anchor"] = inspection.metadata["target_id"]
                del side["quote"]
        compared = await ReaderCompareTool().execute(
            **capability.augment_kwargs("reader_compare", args, context)
        )
        assert compared.success is verified
        result = {"completed": True, "response": answer}
        stream = StreamBus()
        if existing:
            await stream.content(existing + "\n\n", source="chat", stage="responding")
        await stream.content(answer, source="chat", stage="responding")
        await capability.post_loop(
            context, stream, result=result, call_function=classify, dispatch_tool=dispatch
        )
        return result, stream.public_content_snapshot(source="chat", stage="responding")

    result, events = asyncio.run(run())
    streamed = "".join(chunk for _, _, chunk in events)
    assert result["response"].startswith(answer)
    suffix = result["response"][len(answer) :]
    assert streamed == (existing + "\n\n" if existing else "") + result["response"]
    assert tuple(cite for cite in ("[d1 p.1]", "[d2 p.1]") if cite in suffix) == expected


def _plan_source_coverage(capability, context, documents, *, request_words=None):
    async def classify(messages, schema):
        assert "Document sources:" in messages[-1]["content"]
        assert "source_coverage" in schema["function"]["parameters"]["properties"]
        return {
            "action": "teach",
            "document": "all",
            "request_words": context.user_message,
            "search_query": "gravity",
            "source_coverage": {
                "request_words": request_words or context.user_message,
                "documents": documents,
            },
        }

    async def start():
        await capability.pre_loop(context, None)
        capability.loop_starting(context, call_function=classify)
        await context.extension("reading")["intent_task"]

    asyncio.run(start())


def test_multisource_finish_reuses_verified_citation_and_checks_the_other_book(books):
    capability = ReadingCapability()
    context = _context(books)
    context.user_message = (
        "Which book explains falling objects and which defines gravity? Cite each."
    )
    _plan_source_coverage(capability, context, ["d1", "d2"])
    _run(ReaderGotoTool(), context, document="d1", locator=1, quote=ALPHA)
    _run(SearchMaterialTool(), context, document="d2", query="gravity")
    _run(ReadMaterialTool(), context, document="d2", locators="1")
    partial_answer = "The first book explains falling objects [d1 p.1]."

    instruction = capability.finish_instruction(context, partial_answer)
    assert "d2" in instruction and "reader_goto" in instruction
    assert "[d1 p.1]" in instruction
    assert context.extension("reading")["redirect_reason"] == "source_coverage"
    assert capability.finish_instruction(context, partial_answer) == ""

    _run(ReaderGotoTool(), context, document="d2", locator=1, quote=BETA)
    final_answer = capability.final_text_override(context, partial_answer)
    assert final_answer is not None and partial_answer in final_answer
    assert "[d2 p.1]" in final_answer
    assert (
        capability.final_text_override(context, f"{partial_answer} The second defines it [d2 p.1].")
        is None
    )


@pytest.mark.parametrize("state", ["excluded", "inactive", "unverified"])
def test_multisource_finish_reports_books_with_no_support(books, state):
    capability = ReadingCapability()
    context = _context(books)
    context.user_message = "What does each book say about gravity? Give a page for each."
    if state != "unverified":
        roster = context.metadata["reading_sources"]
        roster["sources"] = roster["sources"][1:]
        roster[state] = [{"handle": "d1", "title": "First Book"}]
    _plan_source_coverage(capability, context, ["d1", "d2", "d99"])
    _run(ReaderGotoTool(), context, document="d2", locator=1, quote=BETA)
    answer = "Both books agree [d1 p.1] [d2 p.1]."

    instruction = capability.finish_instruction(context, answer)
    if state == "excluded":
        assert "d1 is excluded" in instruction
    elif state == "inactive":
        assert "d1 is unavailable" in instruction
    else:
        assert "d1" in instruction and "verify" in instruction
    assert "d99" not in instruction

    safe_answer = capability.final_text_override(context, answer)
    assert safe_answer is not None and "[d2 p.1]" in safe_answer
    assert (
        "d1" in safe_answer
        and "[d1 p.1]" not in safe_answer
        and "Both books agree" not in safe_answer
    )
    assert {"excluded": "excluded", "inactive": "unavailable", "unverified": "verify"}[
        state
    ] in safe_answer


@pytest.mark.parametrize("documents, request_words", [(["d1"], None), (["d1", "d2"], "both books")])
def test_source_coverage_requires_multiple_books_and_words_from_the_request(
    books, documents, request_words
):
    capability = ReadingCapability()
    context = _context(books)
    context.user_message = "Can you explain falling objects from the first book?"
    _plan_source_coverage(capability, context, documents, request_words=request_words)
    _run(ReaderGotoTool(), context, document="d1", locator=1, quote=ALPHA)
    answer = "Gravity accelerates falling objects [d1 p.1]."
    assert capability.finish_instruction(context, answer) == ""
    assert capability.final_text_override(context, answer) is None


def test_legacy_implicit_single_book_remains_unchanged(books):
    result = _run(ReadMaterialTool(), _context(books, roster=False), locators="1")
    assert result.success and BETA in result.content
    assert "source_handle" not in result.metadata


@pytest.mark.parametrize("legacy_default", [False, True])
def test_a_bound_roster_without_a_default_still_accepts_explicit_handles(books, legacy_default):
    first, _ = books
    context = _context(books)
    if not legacy_default:
        context.metadata.pop(MATERIAL_ID_KEY)
    context.metadata["reading_sources"]["default"] = None
    context.metadata["reading_sources"]["sources"] = context.metadata["reading_sources"]["sources"][
        :1
    ]

    capability = ReadingCapability()
    assert capability.is_active(context)
    prompt = capability.system_block(context, language="en", prompts={}).content
    assert 'd1: "First Book"' in prompt and "Second Book" not in prompt
    assert "no default" in prompt.lower()

    no_handle = _run(ReadMaterialTool(), context, locators="1")
    assert not no_handle.success and "no default" in no_handle.content.lower()
    explicit = _run(ReaderGotoTool(), context, document="d1", locator=1, quote=ALPHA)
    assert explicit.success and explicit.metadata["verified"]
    assert explicit.metadata["material_id"] == first.material_id
    hits = _run(SearchMaterialTool(), context, document="all", query="gravity")
    assert [hit["source_handle"] for hit in hits.metadata["hits"]] == ["d1"]
