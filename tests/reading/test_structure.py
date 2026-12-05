"""Passage kinds, sections and ranked search over synthetic documents.

Every PDF here is generated with PyMuPDF in a temporary directory: the books
these rules were built for are not in the repository, so the fixtures
reproduce only their typography (a bold run-in head followed by roman text,
headings set in bold, a contents page with dot leaders, a man page's bold
terms) with invented words.
"""

from __future__ import annotations

from pathlib import Path
import threading

import pytest

from deeptutor.reading import (
    ReadingStore,
    SearchHit,
    extract,
    outline_for,
    page_labels,
    search_material,
    search_units,
    structure,
)
from deeptutor.reading.structure import (
    PageText,
    SectionSpan,
    build_sections,
    classify,
    contents_pages,
    heading_offset,
    is_contents_page,
    passage_kind,
    section_in,
    section_of,
    sections_between,
    warm,
)

pymupdf = pytest.importorskip("pymupdf")

BODY = 11


@pytest.fixture
def store(tmp_path: Path) -> ReadingStore:
    structure.clear_cache()
    yield ReadingStore(root=tmp_path / "materials")
    structure.clear_cache()


class _Page:
    """Writes lines down a new PDF page, plain, bold, or a bold run-in head."""

    def __init__(self, doc) -> None:
        self.page = doc.new_page()
        self.y = 60.0

    def text(self, value: str, *, bold: bool = False, size: float = BODY) -> "_Page":
        self.page.insert_text(
            (72, self.y), value, fontname="hebo" if bold else "helv", fontsize=size
        )
        self.y += size + 7
        return self

    def runin(self, head: str, rest: str) -> "_Page":
        self.page.insert_text((72, self.y), head, fontname="hebo", fontsize=BODY)
        width = pymupdf.get_text_length(head, fontname="hebo", fontsize=BODY)
        self.page.insert_text((72 + width, self.y), rest, fontname="helv", fontsize=BODY)
        self.y += BODY + 7
        return self

    def gap(self) -> "_Page":
        self.y += 14
        return self


def _save(doc, tmp_path: Path, name: str) -> Path:
    path = tmp_path / name
    doc.save(path)
    doc.close()
    return path


def _book(tmp_path: Path, *, heading: str = "1.5 A Rule for Reversing Chances") -> Path:
    """A contents page, an introduction, a section heading, a worked example, a statement."""
    doc = pymupdf.open()
    contents = _Page(doc).text("Contents", bold=True, size=16)
    contents.text("1.4 Partitions . . . . . . . . . . . . . 3")
    contents.text("1.5 Bayes Theorem . . . . . . . . . . . 4")
    contents.text("1.6 Random Draws . . . . . . . . . . . . 6")
    _Page(doc).text("Chapter 1", bold=True, size=20).text("Chances", bold=True, size=20).text(
        "This chapter ends with Bayes theorem and how it is used."
    ).text("Further explanation continues in ordinary type.")
    _Page(doc).text(heading, bold=True, size=13).text(
        "A rule reverses a conditional chance: Bayes theorem is its name."
    ).text("Further explanation continues in ordinary type.")
    _Page(doc).runin("Example 3 ", "A bag holds two coins, one of them biased.").runin(
        "Solution ", "By Bayes theorem the chance is one half."
    ).text("Further explanation continues in ordinary type.")
    _Page(doc).text("We now state the result.").runin(
        "Bayes Theorem ", "If E1 and E2 partition the space and A has"
    ).text("nonzero chance, then the rule above holds.").gap().runin(
        "Proof ", "Apply Bayes theorem to each part in turn."
    )
    return _save(doc, tmp_path, "chances.pdf")


# --- kinds and ranking ------------------------------------------------------------


def test_a_bold_run_in_statement_outranks_the_introduction_and_the_worked_example(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = store.ingest(_book(tmp_path)).material_id

    result = search_material(store, mid, "Bayes theorem")

    order = [hit.locator for hit in result.hits]
    kinds = {hit.locator: hit.kind for hit in result.hits}
    assert order[0] == 5 and kinds[5] == "statement"
    # The statement's hit presents itself by its head: its bold words, and a
    # snippet from the head's line rather than from the prose before it.
    assert result.hits[0].title == "Bayes Theorem"
    assert result.hits[0].snippet.startswith("Bayes Theorem If E1 and E2 partition the space")
    assert result.hits[0].to_dict()["title"] == "Bayes Theorem"
    # Other kinds keep the usual window around the match, and no title.
    body = next(hit for hit in result.hits if hit.locator == 2)
    assert body.title == "" and "title" not in body.to_dict()
    assert "Bayes theorem and how it is used" in body.snippet
    assert kinds[4] == "example" and order.index(4) > order.index(2)
    assert kinds[1] == "contents" and order[-1] == 1
    assert kinds[2] == "body" and kinds[3] == "body"


def test_a_run_in_head_naming_the_query_leads_a_heading_of_the_same_title(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = store.ingest(_book(tmp_path, heading="1.5 Bayes Theorem")).material_id

    hits = search_material(store, mid, "Bayes' theorem").hits

    # The statement is the thing itself; the section's opening page follows.
    assert [(hit.locator, hit.kind) for hit in hits[:2]] == [(5, "statement"), (3, "heading")]


def test_a_heading_titled_as_the_query_leads_a_cue_headed_statement(
    store: ReadingStore, tmp_path: Path
) -> None:
    doc = pymupdf.open()
    _Page(doc).text("1.2 Conditional Chance", bold=True, size=13).text(
        "We now ask how one event bears on another."
    )
    _Page(doc).text("Thus we can define it as follows.").runin(
        "Definition 1 ", "If E and F are two events, the conditional chance of"
    ).text("E given F is the ratio of their joint chance to the chance of F.")
    mid = store.ingest(_save(doc, tmp_path, "cue.pdf")).material_id

    hits = search_material(store, mid, "Conditional Chance").hits

    assert [(hit.locator, hit.kind) for hit in hits[:2]] == [(1, "heading"), (2, "statement")]
    # Asked for the definition, the statement leads the heading of that title.
    asked = search_material(store, mid, "definition of conditional chance")
    assert asked.phrase == "conditional chance"
    assert [(hit.locator, hit.kind) for hit in asked.hits[:2]] == [
        (2, "statement"),
        (1, "heading"),
    ]


def test_a_request_with_framing_words_is_searched_by_its_phrase(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = store.ingest(_book(tmp_path)).material_id

    for query in (
        "definition of Bayes theorem",
        "Bayes theorem statement",
        "what is Bayes theorem",
    ):
        result = search_material(store, mid, query)
        assert result.phrase == "Bayes theorem", query
        assert result.mode == "exact"
        assert (result.hits[0].locator, result.hits[0].kind) == (5, "statement")
        assert result.hits[0].match == "Bayes theorem"
        assert result.to_dict()["phrase"] == "Bayes theorem"
    whole = search_material(store, mid, "Bayes theorem")
    assert whole.phrase == "" and "phrase" not in whole.to_dict()
    # Nothing literal in any part of it: terms, as before.
    assert search_material(store, mid, "zebra coin").mode == "terms"


def test_sub_phrases_drop_framing_words_and_short_single_words() -> None:
    from deeptutor.reading.search import _sub_phrases

    assert _sub_phrases("definition of conditional probability")[0] == "conditional probability"
    assert _sub_phrases("conditional probability definition")[0] == "conditional probability"
    assert _sub_phrases("what is the variance of a random variable")[0] == (
        "variance of a random variable"
    )
    assert "Bayes" not in _sub_phrases("Bayes formula")  # one word under six letters


def test_a_definition_cue_head_makes_its_paragraph_a_statement() -> None:
    page = PageText(
        "Thus we can define it as follows.\n"
        "Definition 1 If E and F are two events, the conditional\n"
        "probability of E given F is the ratio below.\n"
    )
    layout = structure.PageLayout(lines=3, strong=frozenset(), leads={1: 12})
    start = page.text.index("conditional")

    assert classify(page, start, start + 23, layout=layout) == ("statement", 1)
    # Without typography the numbered cue opening the line says the same.
    assert classify(page, start, start + 23)[0] == "statement"


def test_definitional_sentences_need_the_match_on_the_defined_side() -> None:
    text = "Such events are called independent events. Independent events are common."
    page = PageText(text)
    first = text.index("independent events")
    later = text.index("Independent events are")
    assert classify(page, first, first + 18)[0] == "definition"
    assert classify(page, later, later + 18)[0] == "body"
    defined = PageText("The variance of X, denoted by Var(X), is defined as the mean square.")
    assert classify(defined, 4, 12)[0] == "definition"


def test_a_man_page_bold_term_entry_is_the_statement(store: ReadingStore, tmp_path: Path) -> None:
    doc = pymupdf.open()
    _Page(doc).text("Builtins are listed below; see zipwork for archives.").text(
        "Each one is described in its own entry."
    )
    _Page(doc).runin("zipwork ", "archive [members]").runin(
        "zipwork ", "packs the named members into an archive."
    ).text("When no member is named, zipwork reads names from input.")
    mid = store.ingest(_save(doc, tmp_path, "manual.pdf")).material_id

    hits = search_material(store, mid, "zipwork").hits

    assert (hits[0].locator, hits[0].kind) == (2, "statement")
    assert hits[0].offset == 0  # the entry line itself
    assert hits[1].kind == "body"


def test_a_short_bold_synopsis_is_an_entry_not_a_heading(
    store: ReadingStore, tmp_path: Path
) -> None:
    doc = pymupdf.open()
    _Page(doc).text("Use skipper to drop arguments; it is a builtin.")
    # Mostly bold, so the line is in display type; roman text follows the
    # bold run, so it is a run-in head all the same.
    _Page(doc).runin("skipper ", "[n]").text("The arguments are shifted left by n places.")
    mid = store.ingest(_save(doc, tmp_path, "synopsis.pdf")).material_id

    hits = search_material(store, mid, "skipper").hits

    assert [(hit.locator, hit.kind) for hit in hits] == [(2, "statement"), (1, "body")]


def test_a_quote_without_its_run_in_head_keeps_the_head_s_kind(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = store.ingest(_book(tmp_path)).material_id
    statement = store.unit_text(mid, 5)
    solution = store.unit_text(mid, 4)
    rest = statement.index("If E1")
    below = statement.index("nonzero chance")
    worked = solution.index("the chance is one half")

    # Models quote the words after a bold head, not the head itself.
    assert passage_kind(store, mid, 5, rest, rest + 30, query="If E1 and E2 partition") == (
        "statement"
    )
    assert passage_kind(store, mid, 5, below, below + 14) == "statement"
    assert passage_kind(store, mid, 4, worked, worked + 22) == "example"
    # Search labels the same lines the same way.
    hit = search_material(store, mid, "partition the space").hits[0]
    assert (hit.locator, hit.kind) == (5, "statement")
    assert search_material(store, mid, "one half").hits[0].kind == "example"


def test_a_contents_page_with_dot_leaders_is_contents_and_ranks_last(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = store.ingest(_book(tmp_path)).material_id

    assert contents_pages(store, mid) == frozenset({1})
    hits = search_material(store, mid, "Random Draws").hits
    assert [(hit.locator, hit.kind) for hit in hits] == [(1, "contents")]
    # A dot-leader line is a contents entry on any page.
    assert is_contents_page("Index\nfirst . . . . . . 23\nfile . . . . . . 9\nflag . . . . . 4")
    assert not is_contents_page("A body page.\nIt ends with a number like 12")


def test_a_page_matching_only_at_the_normalised_level_stays_in_the_pool() -> None:
    units = [
        (1, "Bayes' theorem is quoted here with an apostrophe."),
        (2, "Bayes theorem is written here plainly."),
        (3, "the method of variables\nseparable solves it."),
    ]

    result = search_units(units, "Bayes theorem")
    broken = search_units(units, "variables separable")

    assert result.mode == "exact"
    # Exact before normalised within the same kind; both pages are found.
    assert [hit.locator for hit in result.hits] == [2, 1]
    assert [hit.locator for hit in broken.hits] == [3] and broken.mode == "exact"


def test_search_folds_ligatures_like_the_matcher() -> None:
    units = [(1, "the ﬁrst step"), (2, "the first step"), (3, "the ﬂag is set")]

    assert [hit.locator for hit in search_units(units, "first step").hits] == [1, 2]
    hit = search_units(units, "flag").hits[0]
    assert hit.locator == 3 and "ﬂag" in hit.snippet


def test_a_match_inside_a_longer_word_ranks_after_the_word_itself() -> None:
    units = [
        (1, "the indefinite integral is called an antiderivative"),
        (2, "here we meet the definite integral of a function"),
    ]

    assert [hit.locator for hit in search_units(units, "definite integral").hits] == [2, 1]


def test_occurrences_beyond_the_first_on_a_page_are_ranked() -> None:
    units = [
        (1, "A mention of the term variance in passing."),
        (
            2,
            "In passing, variance again.\nThe variance of X, denoted by V, is defined as the mean.",
        ),
    ]

    hits = search_units(units, "variance").hits

    assert hits[0].locator == 2
    assert units[1][1][hits[0].offset :].startswith("variance of X")


def test_a_worked_example_runs_on_to_the_next_page() -> None:
    before = ["Some prose.\nExample 2 A die is thrown twice.", "Solution The sum is seven."]
    page = PageText("so the variance doubles.\n1.6 Random Draws\nThe variance of a draw.")
    first, later = page.text.index("variance"), page.text.rindex("variance")

    assert structure.ends_in_example(before)
    assert not structure.ends_in_example(["Example 2 A die.\n1.5 Partitions\nProse."])
    carried = lambda: structure.ends_in_example(before)  # noqa: E731
    assert classify(page, first, first + 8, carried=carried)[0] == "example"
    # A heading on the page ends the example it continued.
    assert classify(page, later, later + 8, carried=carried)[0] == "body"


def test_search_hit_serialises_kind_and_section_only_when_known() -> None:
    plain = SearchHit(locator=2, snippet="s", offset=0, match="m")
    typed = SearchHit(locator=2, snippet="s", offset=0, match="m", kind="statement", section="1.5")
    assert "kind" not in plain.to_dict() and "section" not in plain.to_dict()
    assert typed.to_dict()["kind"] == "statement" and typed.to_dict()["section"] == "1.5"


def test_passage_kind_answers_for_any_range(store: ReadingStore, tmp_path: Path) -> None:
    mid = store.ingest(_book(tmp_path)).material_id
    text = store.unit_text(mid, 5)
    head = text.index("Bayes Theorem")
    proof = text.index("Apply Bayes")

    assert passage_kind(store, mid, 5, head, head + 13, query="Bayes theorem") == "statement"
    assert passage_kind(store, mid, 5, proof) == "example"
    assert passage_kind(store, mid, 1, 0) == "contents"


# --- sections ---------------------------------------------------------------------


def test_heading_offsets_prefer_the_heading_line_to_a_mention_in_prose() -> None:
    text = "We shall prove a theorem known as Theorem of total chance.\n1.5.2 Theorem of total chance\n"
    assert heading_offset(text, "1.5.2 Theorem of total chance") == text.index("1.5.2")
    glued = "Intro text here.\n11.3.1Equation of a line\n"
    assert heading_offset(glued, "11.3.1 Equation of a line") == glued.index("11.3.1")
    assert heading_offset("nothing here", "2.1 Absent") == 0


def test_sections_carry_offsets_and_end_locators() -> None:
    units = [
        "1.1 Alpha\nAlpha text.",
        "Alpha continues.\nMore alpha.\nAnd more alpha on this page.\nStill alpha.\n1.2 Beta\nBeta text.",
        "HEAD 3\n1.3 Gamma\nGamma text.",
        "Gamma continues.",
    ]
    entries = [
        extract.OutlineEntry(locator=1, title="1.1 Alpha", level=1),
        extract.OutlineEntry(locator=2, title="1.2 Beta", level=1),
        extract.OutlineEntry(locator=3, title="1.3 Gamma", level=1),
    ]

    spans = build_sections(entries, units)

    beta = units[1].index("1.2 Beta")
    assert spans == (
        SectionSpan("1.1 Alpha", 1, 1, 0, 2),  # Beta starts below prose on page 2
        SectionSpan("1.2 Beta", 1, 2, beta, 2),  # Gamma starts at the top of page 3
        SectionSpan("1.3 Gamma", 1, 3, units[2].index("1.3"), 4),
    )
    assert section_in(spans, 2, 0).title == "1.1 Alpha"
    assert section_in(spans, 2, beta + 3).title == "1.2 Beta"
    assert section_in(spans, 4, 0).title == "1.3 Gamma"


def test_a_shallower_heading_closes_a_deeper_section_on_the_same_page() -> None:
    units = ["1.1 Old part\nold text\nChapter 2\nNew Things\n2.1 First\nnew text"]
    spans = (
        SectionSpan("1.1 Old part", 2, 1, 0, 1),
        SectionSpan("Chapter 2: New Things", 1, 1, units[0].index("Chapter 2"), 1),
        SectionSpan("2.1 First", 2, 1, units[0].index("2.1"), 1),
    )
    assert section_in(spans, 1, units[0].index("New Things")).title == "Chapter 2: New Things"
    assert section_in(spans, 1, units[0].index("new text")).title == "2.1 First"
    assert section_in(spans, 1, 3).title == "1.1 Old part"


def test_a_chapter_opener_laid_out_last_still_heads_its_page() -> None:
    # The opener's title comes last in the page's text stream, after the
    # first sections it opens.
    units = [
        "Old chapter text.\n9.2 Last Part\nold",
        "11.1 Introduction\nintro\n11.2 Ratios\nratio text\nChapter 11\nGEOMETRY",
        "more ratio text",
    ]
    entries = [
        extract.OutlineEntry(locator=1, title="9.2 Last Part", level=2),
        extract.OutlineEntry(locator=2, title="Chapter 11: GEOMETRY", level=1),
        extract.OutlineEntry(locator=2, title="11.1 Introduction", level=2),
        extract.OutlineEntry(locator=2, title="11.2 Ratios", level=2),
    ]

    spans = build_sections(entries, units)

    assert [(span.title, span.offset) for span in spans][1] == ("Chapter 11: GEOMETRY", 0)
    assert section_in(spans, 3, 0).title == "11.2 Ratios"
    assert section_in(spans, 2, units[1].index("intro")).title == "11.1 Introduction"
    assert section_in(spans, 1, 20).title == "9.2 Last Part"


def test_a_merged_file_places_the_second_copy_in_its_own_sections(
    store: ReadingStore, tmp_path: Path
) -> None:
    doc = pymupdf.open()
    for _copy in range(2):
        _Page(doc).text("1.1 Vectors and Scalars", bold=True, size=13).text("A vector has size.")
        _Page(doc).text("Vectors add by the triangle law.")
        _Page(doc).text("1.2 Products", bold=True, size=13).text("A product of two vectors.")
    mid = store.ingest(_save(doc, tmp_path, "merged.pdf")).material_id

    # The outline shown lists each heading once ...
    assert [entry.title for entry in outline_for(store, mid)] == [
        "1.1 Vectors and Scalars",
        "1.2 Products",
    ]
    # ... but the second copy's pages are in the second copy's sections.
    assert section_of(store, mid, 2).title == "1.1 Vectors and Scalars"
    assert section_of(store, mid, 3).title == "1.2 Products"
    assert section_of(store, mid, 5).title == "1.1 Vectors and Scalars"
    assert section_of(store, mid, 5).locator == 4
    assert [span.locator for span in sections_between(store, mid, 2, 4)] == [1, 3, 4]
    hits = search_material(store, mid, "triangle law").hits
    assert [(hit.locator, hit.section) for hit in hits] == [
        (2, "1.1 Vectors and Scalars"),
        (5, "1.1 Vectors and Scalars"),
    ]


def test_one_derivation_serves_the_outline_and_the_spans(tmp_path: Path) -> None:
    doc = pymupdf.open()
    for _copy in range(2):
        _Page(doc).text("Chapter 1", bold=True, size=20).text("Chances", bold=True, size=20)
        _Page(doc).text("1.1 Events", bold=True, size=13).text("An event is a set.")
    path = _save(doc, tmp_path, "twice.pdf")
    units = [page.get_text() for page in pymupdf.open(path)]

    full = extract.derive_pdf_outline(path, units, keep_repeats=True)

    assert len(full) == 4
    assert extract.drop_repeats(full) == extract.derive_pdf_outline(path, units)


# --- persistence, threads, other materials -----------------------------------------


def test_derived_structure_is_read_back_without_recomputing(
    store: ReadingStore, tmp_path: Path, monkeypatch
) -> None:
    mid = store.ingest(_book(tmp_path, heading="1.5 Bayes Theorem")).material_id
    warm(store, mid)
    before = search_material(store, mid, "Bayes theorem")
    files = list(store.derived_dir(mid).iterdir())
    assert [path.name for path in files] == [f"structure-r1-v{structure.SCHEMA}.json"]

    calls: list[str] = []

    def counted(name: str, real):
        def wrapper(*args, **kwargs):
            calls.append(name)
            return real(*args, **kwargs)

        return wrapper

    monkeypatch.setattr(structure, "detect", counted("labels", structure.detect))
    monkeypatch.setattr(
        extract, "derive_pdf_outline", counted("outline", extract.derive_pdf_outline)
    )
    monkeypatch.setattr(
        structure, "_layouts_from_pdf", counted("layout", structure._layouts_from_pdf)
    )
    monkeypatch.setattr(structure, "is_contents_page", counted("contents", is_contents_page))
    # A new process: nothing in memory, a new store over the same directory.
    structure.clear_cache()
    again = ReadingStore(root=store.root)

    assert outline_for(again, mid)[0].title == "Chapter 1: Chances"
    assert page_labels(again, mid).runs == ()
    after = search_material(again, mid, "Bayes theorem")
    assert contents_pages(again, mid) == frozenset({1})
    assert section_of(again, mid, 5).title == "1.5 Bayes Theorem"
    assert calls == []
    assert after == before


def test_a_stale_or_foreign_file_is_ignored(store: ReadingStore, tmp_path: Path) -> None:
    mid = store.ingest(_book(tmp_path)).material_id
    target = store.derived_dir(mid) / f"structure-r1-v{structure.SCHEMA}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('{"schema": %d, "fingerprint": [1, 2], "contents": [4]}' % structure.SCHEMA)

    assert contents_pages(store, mid) == frozenset({1})
    structure.clear_cache()
    target.write_text("not json")
    assert contents_pages(store, mid) == frozenset({1})


def test_structure_is_safe_from_several_threads(store: ReadingStore, tmp_path: Path) -> None:
    mid = store.ingest(_book(tmp_path)).material_id
    errors: list[BaseException] = []
    results: list[tuple[int, ...]] = []

    def work() -> None:
        try:
            warm(store, mid)
            results.append(
                tuple(hit.locator for hit in search_material(store, mid, "Bayes theorem").hits)
            )
        except BaseException as exc:  # pragma: no cover - reported below
            errors.append(exc)

    threads = [threading.Thread(target=work) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert len(set(results)) == 1


def test_materials_that_are_not_pdfs_get_no_kinds(store: ReadingStore, tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    path.write_text(
        "# Notes\n\nIntro text.\n\n## Bayes Theorem\n\nDefinition 1. Bayes theorem reverses chances.\n",
        encoding="utf-8",
    )
    mid = store.ingest(path).material_id

    hits = search_material(store, mid, "Bayes theorem").hits

    assert hits and all(hit.kind == "" for hit in hits)
    assert passage_kind(store, mid, 1, 0) == ""
    assert contents_pages(store, mid) == frozenset()
    assert page_labels(store, mid).runs == ()
    warm(store, mid)  # never raises


# --- a quote that runs into a formula ------------------------------------------------

_HEAD = "If E and F are two events of one random trial, the chance of E given that F has happened"


def _formula_pdf(tmp_path: Path) -> Path:
    doc = pymupdf.open()
    page = _Page(doc)
    page.text("If E and F are two events of one random trial, the chance of E")
    page.text("given that F has happened is written as follows")
    # A fraction as the text layer gives it: numerator, bar, denominator apart.
    page.text("P(E|F) = P(E").text("F)").text("P(F)").text("provided P(F) > 0")
    page.text("Further explanation continues in ordinary type for a while here.")
    prose = _Page(doc)
    prose.text("Every event of one random trial has a chance between nothing and one, and")
    prose.text("the chances of all the outcomes of the trial add up to one in every case.")
    return _save(doc, tmp_path, "formula.pdf")


def test_a_quote_running_into_a_formula_is_marked_on_its_head(
    store: ReadingStore, tmp_path: Path
) -> None:
    from deeptutor.reading import verify_quote

    mid = store.ingest(_formula_pdf(tmp_path)).material_id
    quote = _HEAD + " is written as follows P(E|F) = P(E ∩ F)/P(F), provided P(F) > 0"

    check = verify_quote(store, mid, 1, quote)

    assert check.verified and check.partial and check.found_locator == 1
    assert check.anchor is not None and check.anchor.located
    assert check.anchor.display_text.startswith("If E and F are two events")
    assert check.unchecked_tail and "P(F)" in check.unchecked_tail
    # The whole quote as the page prints it is verified whole, as before.
    full = verify_quote(store, mid, 1, _HEAD + " is written as follows")
    assert full.verified and not full.partial and full.unchecked_tail == ""


def test_a_formula_tail_with_a_number_the_page_does_not_print_is_refused(
    store: ReadingStore, tmp_path: Path
) -> None:
    from deeptutor.reading import verify_quote

    mid = store.ingest(_formula_pdf(tmp_path)).material_id
    quote = _HEAD + " is written as follows P(E|F) = P(E ∩ F)/P(F), provided P(F) > 7"

    check = verify_quote(store, mid, 1, quote)

    assert not check.verified and not check.partial and check.near is not None


def test_a_head_followed_by_prose_or_too_short_is_refused(
    store: ReadingStore, tmp_path: Path
) -> None:
    from deeptutor.reading import verify_quote

    mid = store.ingest(_formula_pdf(tmp_path)).material_id
    prose = (
        "Every event of one random trial has a chance between nothing and one, and "
        "the chances of every outcome multiply to give the joint chance"
    )
    short = "the chance of E given that F has happened P(E|F) = P(E and F)/P(F)"

    assert not verify_quote(store, mid, 2, prose).verified
    assert not verify_quote(store, mid, 1, short).verified


def test_the_formula_gate_reads_the_document_not_the_quote() -> None:
    from deeptutor.reading.evidence import anchor_head, formula_follows

    text = _HEAD + " is given by\nP(E|F) =\n1\ni\nn\nfor any i = 1, 2\n"
    end = text.index(" is given by")
    assert formula_follows(text, end)
    assert not formula_follows("plain words go on and on in prose " * 5, 10)
    assert formula_follows("head words\nx\ny\nz\nmore words\n", 0)  # fragment lines

    found = anchor_head(text, _HEAD + " is given by P(Ei|A) = 1/n for any i = 1, 2", locator=3)
    assert found is not None
    anchor, tail = found
    assert anchor.text.startswith("If E and F") and anchor.match in ("exact", "normalised")
    assert "1/n" in tail
    # The same head twice on the unit: no single place to mark.
    assert anchor_head(text + text, _HEAD + " is given by P(Ei|A) = 1/n", locator=3) is None
    # A number in the tail that the continuation does not print.
    assert anchor_head(text, _HEAD + " is given by P(Ei|A) = 1/9", locator=3) is None


def test_the_tail_must_say_only_what_the_continuation_prints() -> None:
    from deeptutor.reading.evidence import anchor_head

    text = _HEAD + " is\nP(E|F) =\n1\nn\nj\nfor any event of the trial\n"
    head = _HEAD + " is "
    assert anchor_head(text, head + "P(E|F) = 1/n for any event", locator=1) is not None
    # Where the two part ways, a different number is a different formula.
    assert anchor_head(text, _HEAD + " is 2 P(E|F) = 1/n", locator=1) is None
    # Words the page does not print after the head are not a scrambled formula.
    assert anchor_head(text, head + "P(E|F) = 1/n for every outcome", locator=1) is None


def test_a_changed_number_after_tight_spacing_is_still_caught() -> None:
    from deeptutor.reading.evidence import anchor_head

    # Spaces beside "+" fold away, so the head snaps back past "A1x +"; the
    # token where quote and page part ways ("B2y" against "B1y") decides.
    text = _HEAD + " for the planes\nA1x + B1y + C1z = 0 and\nA2 x + B2 y + C2 z = 0 is\n"
    quote = _HEAD + " for the planes A1x + B2y + C1z = 0 and A2 x + B2 y + C2 z = 0 is"
    assert anchor_head(text, quote, locator=1) is None


def test_a_latex_tail_is_notation_not_wording() -> None:
    """Models write the formula in LaTeX about as often as in Unicode (two of
    four failed quotes in the first live book run). Control words are markup:
    they are not looked for in the page, and a quote that parts from the page
    on one is not "a different number". Numbers in the tail are still checked."""
    from deeptutor.reading.evidence import anchor_head

    text = _HEAD + " is given by\nP(Ei|A) =\n1\nP(E)P(A|E)\nfor any i = 1, 2\n"
    latex = (
        _HEAD
        + r" is given by P(Ei|A) = \frac{P(E_i)P(A|E_i)}{\sum_{j=1}^n P(E_j)} \text{for any } i = 1, 2"
    )
    found = anchor_head(text, latex, locator=3)
    assert found is not None
    anchor, tail = found
    assert anchor.text.startswith("If E and F") and r"\frac" in tail
    # The same quote with a number the page does not print is still refused.
    assert anchor_head(text, latex.replace("i = 1, 2", "i = 1, 7"), locator=3) is None
    # A word in \text{…} is wording and must be the page's.
    assert (
        anchor_head(text, latex.replace(r"\text{for any }", r"\text{for some }"), locator=3) is None
    )


def test_statement_head_names_the_head_a_passage_sits_under(
    store: ReadingStore, tmp_path: Path
) -> None:
    from deeptutor.reading.structure import statement_head

    mid = store.ingest(_book(tmp_path)).material_id
    statement = store.unit_text(mid, 5)
    solution = store.unit_text(mid, 4)
    heading = store.unit_text(mid, 3)

    # A quote from the paragraph under the head, without the head itself.
    assert statement_head(store, mid, 5, statement.index("nonzero chance")) == "Bayes Theorem"
    assert statement_head(store, mid, 5, statement.index("If E1")) == "Bayes Theorem"
    # Worked examples and headings have no statement head.
    assert statement_head(store, mid, 4, solution.index("the chance is one half")) == ""
    assert statement_head(store, mid, 3, heading.index("1.5")) == ""
    assert statement_head(store, mid, 99, 0) == ""


def test_a_copular_sentence_opening_with_the_term_is_a_definition() -> None:
    """The commonest definition has no cue word ("Episodic memory is the memory
    of …"). Seen live: none was recognised, and "explain X while showing me the
    passage" marked the section heading in every run."""
    from deeptutor.reading.structure import _definitional

    def defines(sentence: str, term: str, floor: int = 0) -> bool:
        at = sentence.index(term)
        return _definitional(sentence, at, at + len(term), floor=floor)

    assert defines("Episodic memory is the memory of experienced events.", "Episodic memory")
    assert defines("Semantic memory is general knowledge about the world.", "Semantic memory")
    assert defines("A pipeline is a sequence of simple commands.", "pipeline")
    assert not defines("Episodic memories are encoded together with context.", "Episodic memories")
    assert not defines("Semantic memory is not tied to an occasion.", "Semantic memory")
    assert not defines("We recall that semantic memory is general knowledge.", "semantic memory")
    assert not defines("The pipeline is used often.", "pipeline")
    # A heading line ends a sentence even without a full stop: without the
    # floor, "4.1 Episodic Memory" reads as the start of the definition's sentence.
    text = "4.1 Episodic Memory\nEpisodic memory is the memory of experienced events."
    at = text.index("Episodic memory is")
    term_end = at + len("Episodic memory")
    assert not _definitional(text, at, term_end)
    assert _definitional(text, at, term_end, floor=text.index("\n") + 1)


def test_a_heading_mark_points_to_the_definition_under_it(
    store: ReadingStore, tmp_path: Path
) -> None:
    """``section_answer`` classifies every occurrence in the section, so a
    definition on the heading's own page is found (search lists one hit per
    page, and that page's hit is the heading)."""
    doc = pymupdf.open()
    _Page(doc).text("Chapter 4: Memory Systems", bold=True, size=16).text(
        "Human memory is not a single faculty; this chapter introduces two systems."
    )
    _Page(doc).text("4.1 Episodic Memory", bold=True, size=16).text(
        "Episodic memory is the memory of personally experienced events, tied to a time."
    ).text("Episodic memories are encoded together with their context.")
    mid = store.ingest(_save(doc, tmp_path, "memory.pdf")).material_id

    found = structure.section_answer(store, mid, 2, 2, "Episodic Memory")

    assert found is not None
    locator, _offset, kind, words = found
    assert (locator, kind) == (2, "definition")
    assert words.startswith("Episodic memory is the memory of personally experienced events")
    assert "encoded" not in words  # the definition's own sentence, no further
    assert structure.section_answer(store, mid, 1, 1, "Episodic Memory") is None


def test_a_definition_hit_reads_from_its_own_sentence(store: ReadingStore, tmp_path: Path) -> None:
    """A model quotes a snippet's first words: live, a definition hit whose
    snippet opened on the heading above it ("4.1 Episodic Memory Episodic
    memory is …") got the heading marked. The snippet starts at the sentence,
    and the whole sentence, marked, is a definition too."""
    from deeptutor.reading import search_material

    doc = pymupdf.open()
    _Page(doc).text("Chapter 4: Memory Systems", bold=True, size=16).text(
        "Human memory is not a single faculty; this chapter introduces two systems."
    )
    _Page(doc).text("4.1 Episodic Memory", bold=True, size=16).text(
        "Episodic memory is the memory of personally experienced events, tied to a time."
    )
    mid = store.ingest(_save(doc, tmp_path, "memory.pdf")).material_id

    hit = search_material(store, mid, "episodic memory").hits[0]
    assert (hit.locator, hit.kind) == (2, "definition")
    assert hit.snippet.startswith("Episodic memory is the memory of personally experienced")

    text = store.unit_text(mid, 2)
    start = text.index("Episodic memory is")
    end = text.index(".", start) + 1
    assert structure.passage_kind(store, mid, 2, start, end, query=text[start:end]) == "definition"
