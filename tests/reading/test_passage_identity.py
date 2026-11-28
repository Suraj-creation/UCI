"""Reading tools name what a passage is and where it sits (kind and section).

The document-structure module is faked here (``_tool_base._structure``), so
these tests pin the tools' wording, not the classifier behind it.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from deeptutor.capabilities.reading import (
    MATERIAL_ID_KEY,
    MATERIAL_KWARG,
    ReadingCapability,
    _tool_base,
)
from deeptutor.capabilities.reading._tool_base import KIND_GUIDANCE, _sections_line
from deeptutor.capabilities.reading.tools import (
    CHAT_ATTACHED_KWARG,
    ReaderAnnotateTool,
    ReaderGotoTool,
    ReadMaterialTool,
    SearchMaterialTool,
)
from deeptutor.core.context import UnifiedContext
from deeptutor.reading import ReadingStore
from deeptutor.reading.search import SearchResult
from deeptutor.services.config import runtime_settings
from deeptutor.services.path_service import PathService

pymupdf = pytest.importorskip("pymupdf")

PAGES = [
    "Chapter one. Sequence models process tokens one at a time.",
    "Chapter two. Transformers use scaled dot-product attention over all tokens.",
    "Chapter three. Positional encoding injects order into the representation.",
]
QUOTE = "Transformers use scaled dot-product attention over all tokens."
# The frozen interface's labels.
KIND_LABELS = {
    "statement": "statement",
    "definition": "definition",
    "heading": "heading",
    "example": "worked example",
    "contents": "contents entry",
    "body": "text",
}


@dataclass(frozen=True)
class _Span:
    title: str
    level: int
    locator: int
    offset: int
    end_locator: int


@dataclass(frozen=True)
class _Hit:
    locator: int
    snippet: str
    kind: str = ""
    section: str = ""
    offset: int = 0
    match: str = ""
    title: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"locator": self.locator, "snippet": self.snippet}


def _structure(
    kind: str = "statement",
    section: str = "2.1 Attention",
    spans=(),
    fail=False,
    span=None,
    head: str = "",
):
    calls: list[tuple] = []

    def passage_kind(store, material_id, locator, start, end=None, *, query=""):
        calls.append(("kind", locator, start, end, query))
        if fail:
            raise RuntimeError("classifier down")
        return kind

    def section_of(store, material_id, locator, offset=0):
        calls.append(("section", locator, offset))
        if fail:
            raise RuntimeError("outline down")
        if span is not None:
            return span
        return _Span(section, 2, locator, 0, locator) if section else None

    def sections_between(store, material_id, first, last):
        calls.append(("between", first, last))
        if fail:
            raise RuntimeError("outline down")
        return list(spans)

    def statement_head(store, material_id, locator, offset):
        calls.append(("head", locator, offset))
        return head

    return SimpleNamespace(
        KIND_LABELS=KIND_LABELS,
        passage_kind=passage_kind,
        section_of=section_of,
        sections_between=sections_between,
        statement_head=statement_head,
        calls=calls,
    )


@pytest.fixture
def mid(monkeypatch, tmp_path: Path) -> str:
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    source = tmp_path / "attention.pdf"
    doc = pymupdf.open()
    for body in PAGES:
        doc.new_page().insert_textbox(pymupdf.Rect(50, 50, 545, 780), body, fontsize=11)
    doc.save(source)
    doc.close()
    yield ReadingStore().ingest(source).material_id
    PathService.reset_instance()


def _use(monkeypatch, structure) -> None:
    monkeypatch.setattr(_tool_base, "_structure", lambda: structure)


def _hits(monkeypatch, *hits: _Hit, calls: list | None = None) -> None:
    import deeptutor.reading as reading

    def fake(_store, _mid, _query, *, limit=12):
        if calls is not None:
            calls.append(limit)
        return SearchResult(hits=tuple(hits)[:limit], mode="exact")

    monkeypatch.setattr(reading, "search_material", fake)


# -- 1. typed search lines -----------------------------------------------------


def test_hit_lines_name_section_and_kind(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure())
    _hits(
        monkeypatch,
        _Hit(2, "the statement", kind="statement", section="2.1 Attention"),
        _Hit(1, "the intro", section="1 Sequence models"),
        _Hit(3, "Chapter three.", kind="heading"),
        _Hit(3, "a worked one", kind="example", section="3.2 Encoding"),
        _Hit(1, "plain prose", kind="body", section="1 Sequence models"),
    )
    found = asyncio.run(SearchMaterialTool().execute(**{MATERIAL_KWARG: mid, "query": "q"}))
    lines = found.content.splitlines()
    assert lines[1:6] == [
        "- page 2 · 2.1 Attention · statement: the statement",
        "- page 1 · 1 Sequence models: the intro",
        "- page 3 · heading: Chapter three.",
        "- page 3 · 3.2 Encoding · worked example: a worked one",
        # Ordinary text is what an unlabelled hit is.
        "- page 1 · 1 Sequence models: plain prose",
    ]


def test_untyped_hits_read_byte_for_byte_as_before(mid, monkeypatch) -> None:
    # No kind, or body (every hit of a document without structure): as before.
    _use(monkeypatch, _structure())
    _hits(monkeypatch, _Hit(2, "snippet a"), _Hit(1, "snippet b", kind="body"))
    found = asyncio.run(SearchMaterialTool().execute(**{MATERIAL_KWARG: mid, "query": "q"}))
    assert found.content == (
        '2 match(es) for "q":\n'
        "- page 2: snippet a\n"
        "- page 1: snippet b\n"
        "→ These are windowed snippets, not the source. Read the page(s) with "
        "read_material before quoting, then call reader_goto to mark the passage for the user."
    )


def test_hit_lines_survive_a_missing_structure_module(mid, monkeypatch) -> None:
    _use(monkeypatch, None)
    _hits(monkeypatch, _Hit(2, "s", kind="statement"))
    found = asyncio.run(SearchMaterialTool().execute(**{MATERIAL_KWARG: mid, "query": "q"}))
    assert "- page 2: s" in found.content.splitlines()


# -- 2. sections in reads ------------------------------------------------------

BOOK = [
    _Span("13 Probability", 1, 259, 0, 300),
    _Span("13.4 Independent events", 2, 270, 0, 276),
    _Span("13.5 Bayes' Theorem", 2, 276, 400, 283),
    _Span("13.5.1 Partition of a sample space", 3, 276, 900, 276),
    _Span("13.5.2 Theorem of total probability", 3, 277, 0, 277),
    _Span("13.5.3 Bayes' theorem", 3, 278, 0, 278),
]


def _line(locators) -> str:
    return _sections_line(object(), "m", "page", locators)


def test_sections_line_puts_the_continuing_section_first(monkeypatch) -> None:
    _use(monkeypatch, _structure(spans=BOOK))
    # Page 276 alone: the chapter is dropped, 13.5 says where it ends, and the
    # section only on this page follows. 13.4 ends here, so it is on it too.
    assert _line([276]) == (
        "Sections on this page: 13.5 Bayes' Theorem (pages 276–283); "
        "13.4 Independent events (pages 270–276); 13.5.1 Partition of a sample space (page 276)"
    )


def test_sections_line_caps_at_three_in_document_order(monkeypatch) -> None:
    spans = [s for s in BOOK if s.locator >= 276]
    _use(monkeypatch, _structure(spans=spans))
    assert _line([276, 277, 278]) == (
        "Sections on these pages: 13.5 Bayes' Theorem (pages 276–283); "
        "13.5.1 Partition of a sample space (page 276); "
        "13.5.2 Theorem of total probability (page 277)"
    )


def test_sections_line_skips_sections_between_scattered_reads(monkeypatch) -> None:
    _use(monkeypatch, _structure(spans=BOOK))
    # 277 was not read: 13.5.2 is not on these pages; the chapter is the
    # container of 13.5 and is left out.
    assert _line([276, 278]) == (
        "Sections on these pages: 13.5 Bayes' Theorem (pages 276–283); "
        "13.4 Independent events (pages 270–276); 13.5.1 Partition of a sample space (page 276)"
    )
    spans = [s for s in BOOK if s.locator >= 276]
    _use(monkeypatch, _structure(spans=spans))
    assert "13.5.3 Bayes' theorem (page 278)" in _line([276, 278])
    assert "13.5.2" not in _line([276, 278])


def test_sections_line_keeps_a_parent_whose_heading_is_on_the_page(monkeypatch) -> None:
    # The last section of a document: 13.5 and 13.5.1 both run to its end.
    spans = [
        _Span("13 Probability", 1, 2, 0, 4),
        _Span("13.5 Bayes' Theorem", 2, 3, 0, 4),
        _Span("13.5.1 Partition of a sample space", 3, 3, 120, 4),
    ]
    _use(monkeypatch, _structure(spans=spans))
    assert _line([3]) == (
        "Sections on this page: 13.5.1 Partition of a sample space (pages 3–4); "
        "13.5 Bayes' Theorem (pages 3–4)"
    )


def test_sections_line_is_empty_without_structure(monkeypatch) -> None:
    _use(monkeypatch, _structure(fail=True))
    assert _line([276]) == ""
    _use(monkeypatch, None)
    assert _line([276]) == ""
    _use(monkeypatch, _structure(spans=[]))
    assert _line([276]) == ""


def test_read_material_appends_the_sections_line_after_the_text(mid, monkeypatch) -> None:
    plain = asyncio.run(ReadMaterialTool().execute(**{MATERIAL_KWARG: mid, "locators": "2"}))
    _use(monkeypatch, _structure(spans=[_Span("2 Transformers", 1, 2, 0, 3)]))
    read = asyncio.run(ReadMaterialTool().execute(**{MATERIAL_KWARG: mid, "locators": "2"}))
    text, rest = read.content.split("\n\nSections on this page: ", 1)
    assert text == plain.content.split("\n\n→", 1)[0]
    assert rest.startswith("2 Transformers (pages 2–3)\n\n→ Now call reader_goto")


# -- 3 and 4. kind and section in reader results; truthful wording --------------


def test_goto_in_the_reader_names_the_kind_and_section(mid, monkeypatch) -> None:
    fake = _structure()
    _use(monkeypatch, fake)
    res = asyncio.run(
        ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": QUOTE})
    )
    assert res.content == (
        "Marked page 2 with highlight. The quote was verified: a statement in 2.1 Attention. "
        "The reader shows it when the user has the document open."
    )
    md = res.metadata
    assert md["passage_kind"] == "statement" and md["section"] == "2.1 Attention"
    anchor = md["anchor"]
    assert ("kind", 2, anchor["start"], anchor["end"], QUOTE) in fake.calls
    assert ("section", 2, anchor["start"]) in fake.calls


def test_goto_in_chat_says_a_card_is_attached_not_that_it_is_seen(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure())
    chat = {MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True}
    res = asyncio.run(ReaderGotoTool().execute(**chat, locator=2, quote=QUOTE))
    assert res.content == (
        "Marked page 2 with highlight. The quote was verified: a statement in 2.1 Attention. "
        "A card with the marked passage is attached to your answer."
    )
    assert "shown" not in res.content and "Reader moved" not in res.content
    missed = asyncio.run(ReaderGotoTool().execute(**chat, locator=2, quote="made up words"))
    assert missed.content.startswith("Pointed to page 2 — but nothing was highlighted")
    assert "NOT verified" in missed.content and "card" not in missed.content
    assert "passage_kind" not in missed.metadata and "section" not in missed.metadata


@pytest.mark.parametrize(
    "kind,advice",
    [
        ("heading", "This is a heading: it marks where the section starts."),
        ("contents", "This is a contents entry, not the passage itself."),
        ("example", "This is inside a worked example."),
    ],
)
def test_goto_advises_only_where_the_kind_changes_the_next_step(
    mid, monkeypatch, kind, advice
) -> None:
    _use(monkeypatch, _structure(kind=kind))
    chat = {MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True}
    res = asyncio.run(ReaderGotoTool().execute(**chat, locator=2, quote=QUOTE))
    assert advice in res.content
    assert res.content.endswith(
        f"{KIND_GUIDANCE[kind]} A card with the marked passage is attached to your answer."
    )
    assert res.metadata["passage_kind"] == kind


def test_goto_reads_as_before_when_structure_is_unknown(mid, monkeypatch) -> None:
    for structure in (None, _structure(fail=True), _structure(kind="", section="")):
        _use(monkeypatch, structure)
        res = asyncio.run(
            ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": QUOTE})
        )
        assert res.content == (
            "Marked page 2 with highlight. The quote was verified. "
            "The reader shows it when the user has the document open."
        )
        assert "passage_kind" not in res.metadata and "section" not in res.metadata


def test_body_text_and_section_only_phrases(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure(kind="body"))
    body = asyncio.run(
        ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": QUOTE})
    )
    assert ": body text in 2.1 Attention. The reader shows it" in body.content
    _use(monkeypatch, _structure(kind=""))
    unknown = asyncio.run(
        ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": QUOTE})
    )
    assert ": a passage in 2.1 Attention. The reader shows it" in unknown.content
    assert unknown.metadata["section"] == "2.1 Attention" and "passage_kind" not in unknown.metadata


def test_annotate_names_the_kind_and_in_chat_the_card(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure(kind="heading"))
    reader = asyncio.run(
        ReaderAnnotateTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": QUOTE})
    )
    assert reader.content.startswith(f"Marked page 2: “{QUOTE}”. It is a heading in 2.1 Attention.")
    assert " It is a heading in 2.1 Attention. This is a heading:" in reader.content
    assert "card" not in reader.content
    assert reader.metadata["passage_kind"] == "heading"
    assert reader.metadata["section"] == "2.1 Attention"
    chat = asyncio.run(
        ReaderAnnotateTool().execute(
            **{MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True, "locator": 2, "quote": QUOTE}
        )
    )
    assert chat.content.startswith("Already marked page 2")
    assert chat.content.endswith("A card with the marked passage is attached to your answer.")


# -- 6. one ranking for the workspace-search note ------------------------------


def test_note_lines_are_the_first_lines_of_search_material(mid, monkeypatch) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})
    _use(monkeypatch, _structure())
    limits: list[int] = []
    _hits(
        monkeypatch,
        _Hit(2, "the statement", kind="statement", section="2.1 Attention"),
        _Hit(3, "a heading", kind="heading", section="3 Encoding"),
        _Hit(1, "body words", kind="body"),
        _Hit(2, "fourth", kind="body"),
        calls=limits,
    )
    ctx = UnifiedContext(session_id="s1", user_message="q", metadata={MATERIAL_ID_KEY: mid})
    note = asyncio.run(
        ReadingCapability().tool_result_note("workspace_search", {"query": "q"}, {}, ctx)
    )
    found = asyncio.run(SearchMaterialTool().execute(**{MATERIAL_KWARG: mid, "query": "q"}))
    assert note.splitlines()[1:] == found.content.splitlines()[1:4]
    assert note.splitlines()[1] == "- page 2 · 2.1 Attention · statement: the statement"
    # The same call search_material makes by default, so the same order.
    assert limits == [8, 8]


# -- 9. one tier-2 policy ------------------------------------------------------


def test_playbooks_and_reader_goto_say_the_same_tier_two_rule() -> None:
    import yaml

    from deeptutor.capabilities.reading.tools import ReaderGotoTool as Goto

    en = yaml.safe_load(
        Path("deeptutor/capabilities/reading/prompts/en/reading.yaml").read_text("utf-8")
    )
    chat = en["attachment_playbook"]
    assert "At most one card" in chat and "never on a heading" in chat
    assert "only when the user asks to open or study" in chat
    assert "materially helps" not in chat and "Default to" not in chat
    assert "not that the user can see it" in chat
    # No second rule that makes pointing the default while explaining.
    assert "while you explain" not in chat
    for book in (chat, en["playbook"]):
        assert "A heading only marks where a section starts" in " ".join(book.split())
    zh = yaml.safe_load(
        Path("deeptutor/capabilities/reading/prompts/zh/reading.yaml").read_text("utf-8")
    )
    assert "最多一张卡片" in zh["attachment_playbook"] and "标题只标出" in zh["playbook"]
    assert "讲解时用" not in zh["attachment_playbook"]
    description = Goto().get_definition().description
    assert "at most one card" in description and "never a heading" in description
    annotate = ReaderAnnotateTool().get_definition().description
    assert (
        "while explaining" not in annotate and "to point at a passage, use reader_goto" in annotate
    )


# -- B3. a heading points to its section's statement ---------------------------

HEADING = "Chapter two."  # the words reader_goto marks on page 2


def _searched(monkeypatch, *hits: _Hit) -> list[tuple[str, int]]:
    import deeptutor.reading as reading

    queries: list[tuple[str, int]] = []

    def fake(_store, _mid, query, *, limit=12):
        queries.append((query, limit))
        return SearchResult(hits=tuple(hits)[:limit], mode="exact")

    monkeypatch.setattr(reading, "search_material", fake)
    return queries


def test_a_marked_heading_names_where_its_section_states_it(mid, monkeypatch) -> None:
    import deeptutor.reading as reading

    span = _Span("2.1 Attention", 2, 2, 0, 3)
    _use(monkeypatch, _structure(kind="heading", span=span))
    long = "Attention If a query meets the keys, " + "the weights sum to one " * 8
    queries = _searched(
        monkeypatch,
        _Hit(1, "Attention, before the section", kind="statement"),  # outside the span
        _Hit(2, "Attention is introduced", kind="body"),  # not a statement
        _Hit(3, long, kind="statement"),
        _Hit(3, "Attention means", kind="definition"),
    )
    labels = SimpleNamespace(label=lambda at: "550" if at == 3 else "")
    monkeypatch.setattr(reading, "page_labels", lambda _store, _mid: labels)
    chat = {MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True}
    res = asyncio.run(ReaderGotoTool().execute(**chat, locator=2, quote=HEADING))
    head, pointer = res.content.split("\n")
    assert head.endswith("A card with the marked passage is attached to your answer.")
    words = " ".join(long.split())
    assert pointer == f"The section's statement: page 3 (printed page 550): “{words[:119]}…”"
    # The title without its number, searched once.
    assert queries == [("Attention", 20)]


def test_no_pointer_without_a_statement_in_the_section(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure(kind="heading", span=_Span("2.1 Attention", 2, 2, 0, 2)))
    _searched(monkeypatch, _Hit(3, "outside", kind="statement"), _Hit(2, "x", kind="heading"))
    res = asyncio.run(
        ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": HEADING})
    )
    assert "\n" not in res.content and "The section's" not in res.content


def test_no_pointer_for_other_kinds_and_no_search(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure(kind="statement", span=_Span("2.1 Attention", 2, 2, 0, 3)))
    queries = _searched(monkeypatch, _Hit(3, "Attention means", kind="definition"))
    asyncio.run(ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": QUOTE}))
    assert queries == []


def test_no_pointer_when_only_part_of_the_title_matched(mid, monkeypatch) -> None:
    import deeptutor.reading as reading

    _use(monkeypatch, _structure(kind="heading", span=_Span("2.1 Attention", 2, 2, 0, 3)))

    def fake(_store, _mid, _query, *, limit=12):
        return SimpleNamespace(
            hits=(_Hit(3, "Attention means", kind="definition"),),
            mode="exact",
            truncated=False,
            is_empty=False,
            phrase="Attention",
        )

    monkeypatch.setattr(reading, "search_material", fake)
    res = asyncio.run(
        ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": HEADING})
    )
    assert "The section's" not in res.content


def test_annotating_a_heading_points_to_the_definition(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure(kind="heading", span=_Span("3 Encoding", 1, 2, 0, 3)))
    _searched(monkeypatch, _Hit(3, "Encoding is defined as", kind="definition"))
    res = asyncio.run(
        ReaderAnnotateTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": HEADING})
    )
    assert res.content.endswith("\nThe section's definition: page 3: “Encoding is defined as”")


def test_a_failing_search_drops_only_the_pointer(mid, monkeypatch) -> None:
    import deeptutor.reading as reading

    def broken(*_a, **_k):
        raise RuntimeError("search down")

    _use(monkeypatch, _structure(kind="heading", span=_Span("2.1 Attention", 2, 2, 0, 3)))
    monkeypatch.setattr(reading, "search_material", broken)
    res = asyncio.run(
        ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": HEADING})
    )
    assert res.success and res.metadata["passage_kind"] == "heading"
    assert "The section's" not in res.content


# -- B4. a partial mark says what it covers ---------------------------------------


class _Partial:
    """A verified check whose anchor covers only the prose head of the quote."""

    def __init__(self, check: Any) -> None:
        self._check = check
        self.partial = True
        self.unchecked_tail = "= P(E∩F)/P(F)"

    def __getattr__(self, name: str) -> Any:
        return getattr(self._check, name)


def _partial(monkeypatch) -> None:
    import deeptutor.reading as reading

    real = reading.verify_quote
    monkeypatch.setattr(reading, "verify_quote", lambda *a, **k: _Partial(real(*a, **k)))


PARTIAL = (
    " Marked the statement's words up to “… dot-product attention over all tokens.” "
    "(the document's wording); the formula after it is laid out differently in this PDF "
    "and was not checked."
)


def test_a_partial_goto_says_what_was_and_was_not_checked(mid, monkeypatch) -> None:
    from deeptutor.capabilities.reading._tool_base import BINDING_KWARG, SHOWN_KEY

    _use(monkeypatch, _structure())
    _partial(monkeypatch)
    binding: dict[str, Any] = {"material_id": mid}
    chat = {MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True, BINDING_KWARG: binding}
    res = asyncio.run(ReaderGotoTool().execute(**chat, locator=2, quote=QUOTE))
    assert res.content == (
        "Marked page 2 with highlight. The quote was verified: a statement in 2.1 Attention."
        + PARTIAL
        + " A card with the marked passage is attached to your answer."
    )
    assert res.metadata["partial"] is True and res.metadata["verified"] is True
    assert binding[SHOWN_KEY] is True and binding["reader_actions"][0]["partial"] is True


def test_a_partial_annotation_says_it_too(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure())
    _partial(monkeypatch)
    res = asyncio.run(
        ReaderAnnotateTool().execute(**{MATERIAL_KWARG: mid, "locator": 2, "quote": QUOTE})
    )
    assert PARTIAL in res.content and res.metadata["partial"] is True


def test_a_whole_mark_carries_no_partial_flag(mid, monkeypatch) -> None:
    from deeptutor.capabilities.reading._tool_base import BINDING_KWARG

    _use(monkeypatch, _structure())
    binding: dict[str, Any] = {"material_id": mid}
    res = asyncio.run(
        ReaderGotoTool().execute(
            **{MATERIAL_KWARG: mid, BINDING_KWARG: binding}, locator=2, quote=QUOTE
        )
    )
    assert "partial" not in res.metadata and "was not checked" not in res.content
    assert binding["reader_actions"][0]["partial"] is False


# -- B5. a matched sub-phrase is verbatim ---------------------------------------


def _phrase_result(monkeypatch, mode: str) -> None:
    import deeptutor.reading as reading

    def fake(_store, _mid, _query, *, limit=12):
        return SimpleNamespace(
            hits=(_Hit(2, "scaled dot-product attention", kind="definition"),),
            mode=mode,
            truncated=False,
            is_empty=False,
            phrase="dot-product attention",
        )

    monkeypatch.setattr(reading, "search_material", fake)


@pytest.mark.parametrize("mode", ["exact", "terms"])
def test_a_phrase_search_names_the_words_it_matched(mid, monkeypatch, mode) -> None:
    _use(monkeypatch, _structure())
    _phrase_result(monkeypatch, mode)
    query = "definition of dot-product attention"
    found = asyncio.run(SearchMaterialTool().execute(**{MATERIAL_KWARG: mid, "query": query}))
    assert found.content.splitlines()[0] == (
        '1 match(es) for "definition of dot-product attention" (matched “dot-product attention”):'
    )
    assert "loose" not in found.content and found.metadata["phrase"] == "dot-product attention"


def test_the_note_and_locate_treat_a_phrase_as_verbatim(mid, monkeypatch) -> None:
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})
    _use(monkeypatch, _structure())
    _phrase_result(monkeypatch, "terms")
    ctx = UnifiedContext(session_id="s1", user_message="q", metadata={MATERIAL_ID_KEY: mid})
    note = asyncio.run(
        ReadingCapability().tool_result_note("workspace_search", {"query": "q"}, {}, ctx)
    )
    assert "loose" not in note
    located = ReadingCapability._locate(mid, "definition of dot-product attention")
    assert located and "(verbatim)" in located[0]


# -- round 3: a statement is named by its head; statements seen are pointed to --

BAYES = "Bayes’ Theorem If E1, E2, ..., En are events which constitute a partition of S"


def test_a_statement_hit_is_named_by_its_head_with_the_section_after_it(mid, monkeypatch) -> None:
    import deeptutor.reading as reading

    _use(monkeypatch, _structure())
    _hits(
        monkeypatch,
        _Hit(
            3,
            BAYES,
            kind="statement",
            section="13.5.2 Theorem of total probability",
            title="Bayes’ Theorem",
        ),
        _Hit(2, "Definition 1 If E and F", kind="statement", title="Definition 1"),
        _Hit(
            1,
            "the conditional probability of E given F is",
            kind="definition",
            section="13.2 Conditional probability",
        ),
    )
    labels = SimpleNamespace(label=lambda at: "550" if at == 3 else "")
    monkeypatch.setattr(reading, "page_labels", lambda _store, _mid: labels)
    lines = asyncio.run(
        SearchMaterialTool().execute(**{MATERIAL_KWARG: mid, "query": "q"})
    ).content.splitlines()
    assert lines[1:4] == [
        "- page 3 (printed page 550) · statement “Bayes’ Theorem” "
        f"(in 13.5.2 Theorem of total probability): {BAYES}",
        "- page 2 · statement “Definition 1”: Definition 1 If E and F",
        "- page 1 · 13.2 Conditional probability · definition: "
        "the conditional probability of E given F is",
    ]


def test_a_marked_statement_names_its_head(mid, monkeypatch) -> None:
    fake = _structure(section="13.5.2 Theorem of total probability", head="Bayes’ Theorem")
    _use(monkeypatch, fake)
    chat = {MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True}
    res = asyncio.run(ReaderGotoTool().execute(**chat, locator=2, quote=QUOTE))
    assert res.content.startswith(
        "Marked page 2 with highlight. The quote was verified: a statement (“Bayes’ Theorem”) "
        "in 13.5.2 Theorem of total probability."
    )
    assert ("head", 2, res.metadata["anchor"]["start"]) in fake.calls
    mark = asyncio.run(ReaderAnnotateTool().execute(**chat, locator=2, quote=QUOTE))
    assert " It is a statement (“Bayes’ Theorem”) in 13.5.2 Theorem of total probability." in (
        mark.content
    )


def _seen(mid, monkeypatch, *hits: _Hit) -> dict[str, Any]:
    """Search once with these hits on a fresh turn binding; return the binding."""
    from deeptutor.capabilities.reading._tool_base import BINDING_KWARG

    _hits(monkeypatch, *hits)
    binding: dict[str, Any] = {"material_id": mid}
    asyncio.run(
        SearchMaterialTool().execute(
            **{MATERIAL_KWARG: mid, BINDING_KWARG: binding, "query": "Bayes"}
        )
    )
    return binding


def _mark(mid, binding, tool=ReaderGotoTool, **extra) -> Any:
    from deeptutor.capabilities.reading._tool_base import BINDING_KWARG

    args = {MATERIAL_KWARG: mid, BINDING_KWARG: binding, CHAT_ATTACHED_KWARG: True, **extra}
    return asyncio.run(tool().execute(**args, locator=2, quote=QUOTE))


SEEN_LINE = (
    "Your search this turn found a statement on page 3 (printed page 550): "
    f"“{BAYES}”. If the user asked for the statement itself, mark that."
)


def _labelled(monkeypatch) -> None:
    import deeptutor.reading as reading

    printed = {3: "550", 2: "548"}
    labels = SimpleNamespace(
        label=lambda at: printed.get(at, ""),
        locators=lambda number: tuple(at for at, p in printed.items() if p == str(number)),
    )
    monkeypatch.setattr(reading, "page_labels", lambda _store, _mid: labels)


def test_marking_body_text_names_the_statement_the_search_showed(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure(kind="body"))
    _labelled(monkeypatch)
    binding = _seen(
        mid,
        monkeypatch,
        _Hit(1, "the conditional probability is defined as", kind="definition"),
        _Hit(3, BAYES, kind="statement", title="Bayes’ Theorem", offset=40),
        _Hit(2, "introduction", kind="body"),
    )
    res = _mark(mid, binding)
    first, line = res.content.split("\n")
    assert first.endswith("A card with the marked passage is attached to your answer.")
    # A statement before a definition, though the definition was seen first.
    assert line == SEEN_LINE
    mark = _mark(mid, binding, ReaderAnnotateTool)
    assert mark.content.endswith("\n" + SEEN_LINE)


@pytest.mark.parametrize(
    "offset,expected", [(0, False), (600, True)], ids=["same-passage", "same-page-far"]
)
def test_a_candidate_on_the_marked_page_counts_only_when_far(
    mid, monkeypatch, offset, expected
) -> None:
    _use(monkeypatch, _structure(kind="body"))
    binding = _seen(mid, monkeypatch, _Hit(2, "Theorem 1 If", kind="statement", offset=offset))
    res = _mark(mid, binding)
    assert ("Your search this turn found a statement on page 2" in res.content) is expected


def test_a_definition_is_named_when_no_statement_was_seen(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure(kind="example"))
    binding = _seen(mid, monkeypatch, _Hit(3, "P(E|F) is defined as", kind="definition"))
    assert _mark(mid, binding).content.endswith(
        "Your search this turn found a definition on page 3: “P(E|F) is defined as”. "
        "If the user asked for the definition itself, mark that."
    )


@pytest.mark.parametrize("kind", ["statement", "definition", "contents", ""])
def test_no_candidate_line_when_the_mark_is_not_body_heading_or_example(
    mid, monkeypatch, kind
) -> None:
    _use(monkeypatch, _structure(kind=kind))
    binding = _seen(mid, monkeypatch, _Hit(3, BAYES, kind="statement"))
    assert "Your search this turn" not in _mark(mid, binding).content


def test_no_candidate_line_when_the_user_named_the_printed_page(mid, monkeypatch) -> None:
    from deeptutor.capabilities.reading._tool_base import USER_NUMBERS_KEY

    _use(monkeypatch, _structure(kind="body"))
    _labelled(monkeypatch)
    binding = _seen(mid, monkeypatch, _Hit(3, BAYES, kind="statement"))
    binding[USER_NUMBERS_KEY] = ["548"]  # the marked page 2 is printed 548
    assert "Your search this turn" not in _mark(mid, binding).content


def test_no_candidate_line_without_a_candidate(mid, monkeypatch) -> None:
    _use(monkeypatch, _structure(kind="body"))
    binding = _seen(mid, monkeypatch, _Hit(3, "plain", kind="body"))
    res = _mark(mid, binding)
    assert "\n" not in res.content and "seen_candidates" in binding


def test_a_heading_keeps_one_line_and_prefers_its_section_statement(mid, monkeypatch) -> None:
    span = _Span("2.1 Attention", 2, 2, 0, 3)
    _use(monkeypatch, _structure(kind="heading", span=span))
    binding = _seen(mid, monkeypatch, _Hit(3, "Attention If", kind="statement", offset=40))
    res = asyncio.run(
        ReaderGotoTool().execute(
            **{MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True, "_reading_binding": binding},
            locator=2,
            quote=HEADING,
        )
    )
    lines = res.content.split("\n")
    assert len(lines) == 2 and lines[1].startswith("The section's statement: page 3")
    # Without a section statement, the candidate line is the one line.
    _use(monkeypatch, _structure(kind="heading", span=_Span("9 Elsewhere", 1, 9, 0, 9)))
    res = asyncio.run(
        ReaderGotoTool().execute(
            **{MATERIAL_KWARG: mid, CHAT_ATTACHED_KWARG: True, "_reading_binding": binding},
            locator=2,
            quote=HEADING,
        )
    )
    lines = res.content.split("\n")
    assert len(lines) == 2 and lines[1].startswith("Your search this turn found a statement")


def test_candidates_are_capped_deduplicated_and_clipped() -> None:
    from deeptutor.capabilities.reading._tool_base import (
        CANDIDATES_KEY,
        MAX_CANDIDATES,
        _remember_candidates,
    )

    binding: dict[str, Any] = {}
    hits = [_Hit(n, "x" * 300, kind="statement", offset=n) for n in range(1, 10)]
    _remember_candidates(binding, hits[:2])
    _remember_candidates(binding, hits)  # the first two again: kept once
    rows = binding[CANDIDATES_KEY]
    assert [row["locator"] for row in rows] == list(range(1, MAX_CANDIDATES + 1))
    assert all(len(row["snippet"]) == 120 and row["snippet"].endswith("…") for row in rows)


def test_the_workspace_note_records_what_it_showed(mid, monkeypatch) -> None:
    from deeptutor.capabilities.reading._tool_base import CANDIDATES_KEY

    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {"living_document": True})
    _use(monkeypatch, _structure(kind="body"))
    _hits(
        monkeypatch,
        _Hit(2, "intro", kind="body"),
        _Hit(1, "seen", kind="definition"),
        _Hit(3, "shown", kind="statement"),
        _Hit(3, "not shown: fourth", kind="statement", offset=9),
    )
    ctx = UnifiedContext(session_id="s1", user_message="q", metadata={MATERIAL_ID_KEY: mid})
    cap = ReadingCapability()
    asyncio.run(cap.tool_result_note("workspace_search", {"query": "q"}, {}, ctx))
    rows = ctx.extension("reading")["tool_binding"][CANDIDATES_KEY]
    assert [(row["locator"], row["kind"]) for row in rows] == [(1, "definition"), (3, "statement")]
    # The goto that follows on the same turn binding names it.
    kwargs = cap.augment_kwargs("reader_goto", {"locator": 2, "quote": QUOTE}, ctx)
    res = asyncio.run(ReaderGotoTool().execute(**kwargs))
    assert "Your search this turn found a statement on page 3: “shown”." in res.content
