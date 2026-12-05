"""Evidence anchors: one match decides both "is it there" and "where"."""

from __future__ import annotations

import asyncio
from pathlib import Path
import re

import pytest

from deeptutor.capabilities.reading import MATERIAL_KWARG
from deeptutor.capabilities.reading.tools import ReaderAnnotateTool, ReaderGotoTool
from deeptutor.reading import ReadingStore, verify_quote
from deeptutor.reading.evidence import (
    anchor_across_units,
    anchor_in_unit,
    clean_quote,
    find_spans,
    fold,
    near_miss,
    page_chars,
    readable,
)
from deeptutor.reading.models import TextPositionSelector, TextQuoteSelector
from deeptutor.services.path_service import PathService

pymupdf = pytest.importorskip("pymupdf")

REAL_PDFS = Path("/usr/share/doc/bash")


def _spans(text: str, quote: str) -> list[str]:
    return [text[start:end] for start, end in find_spans(text, quote)[0]]


# --- the comparison form ----------------------------------------------------


@pytest.mark.parametrize(
    "text,quote",
    [
        ("Accuracy reached 91% on the test set.", "9.1% on the test"),
        ("Accuracy reached 9.1% on the test set.", "91% on the test"),
        ("The result was significant, p<0.05 overall.", "p<005 overall"),
        ("We sampled 1,000 documents.", "sampled 1000 documents"),
        ("We sampled 1000 documents.", "sampled 1,000 documents"),
        ("The ratio was 3:1 in favour.", "ratio was 31 in favour"),
        ("It cooled to -5 degrees overnight.", "cooled to 5 degrees"),
        ("Published 1990-1995 in three volumes.", "Published 19901995 in three"),
        ("Version 2.10 replaced version 2.1 entirely.", "Version 21.0 replaced"),
        # Tight spacing never merges or splits numbers.
        ("The pair (1, 2) is a solution.", "The pair (1,2) is a solution"),
        ("We get f (2) = 15 and f (21) = 5.", "f(2) = 1"),
        ("We get f (2) = 15 and f (21) = 5.", "f(2) = 155"),
    ],
)
def test_a_different_number_never_verifies(text: str, quote: str) -> None:
    assert find_spans(text, quote) == ([], None)


@pytest.mark.parametrize(
    "text,quote",
    [
        # A word the line broke, in both places a model might rejoin it.
        ("Models trained with self-sup-\nervised learning generalise.", "self-supervised learning"),
        ("Models trained with self-\nsupervised learning generalise.", "self-supervised learning"),
        ("Models trained with self-supervised learning.", "self-sup-\nervised learning"),
        # Ligatures, soft hyphens and width variants are the same letters.
        ("An eﬃcient and ﬂexible method.", "efficient and flexible method"),
        ("They co­operate closely.", "cooperate closely"),
        # Fonts that map the hyphen glyph to U+00AD: inside a word and at a line end.
        (
            "The held\u00adout set under identi\u00ad\ncal conditions.",
            "held-out set under identical",
        ),
        ("Under identi\u00ad \ncal conditions.", "identical conditions"),
        ("Ｆｕｌｌ width text here.", "Full width text"),
        # Typographic variants of the same punctuation.
        ("She said “it doesn’t converge” today.", '"it doesn\'t converge"'),
        ("The method — as shown — works.", "The method - as shown - works"),
        ("Pages 12–14 cover it.", "Pages 12-14 cover it"),
        # Spacing beside brackets and operators is typesetting, not wording.
        (
            "Let A (x) be the area function. Then A\u2032(x) = f (x) for all x.",
            "let A(x) be the area function",
        ),
        (
            "Let A (x) be the area function. Then A\u2032(x) = f (x) for all x.",
            "A'(x)=f(x) for all x",
        ),
        ("for all x \u2208 [a, b] the function is continuous", "x\u2208[a, b] the function"),
        # Wrapped lines and case.
        ("The quick brown\n   fox jumps.", "quick BROWN fox"),
    ],
)
def test_the_same_words_verify_exactly(text: str, quote: str) -> None:
    spans, level = find_spans(text, quote)
    assert len(spans) == 1 and level == "exact"


@pytest.mark.parametrize(
    "text,quote",
    [
        ("Accuracy reached 91% on the test set.", "Accuracy reached 9"),
        ("Accuracy reached 91% on the test set.", "1% on the test"),
        ("Accuracy reached 9.1% on the test set.", "Accuracy reached 9"),
        ("Accuracy reached 9.1% on the test set.", "1% on the test"),
        ("We sampled 1,000 documents.", "We sampled 1"),
        ("We sampled 1,000 documents.", "000 documents"),
        ("In 1995 the count was 12.", "In 199"),
        ("It cooled to -5 degrees overnight.", "5 degrees overnight"),
        ("See pages 12-14 for the proof.", "See pages 12"),
        ("See pages 12-14 for the proof.", "14 for the proof"),
        # ... nor on the separator inside one.
        ("Beginning with version 2.0 of the shell.", "Beginning with version 2."),
        ("Beginning with version 2.0 of the shell.", ".0 of the shell"),
        ("It runs from 4.3 BSD to SVR4.2 systems.", "from 4.3 BSD to SVR4."),
    ],
)
def test_a_quote_may_not_stop_part_way_through_a_number(text: str, quote: str) -> None:
    assert find_spans(text, quote) == ([], None)


@pytest.mark.parametrize("number, truncated", [("1.25", "1."), ("2,500", "2,")])
def test_service_does_not_recover_a_truncated_number_as_a_formula_head(
    store: ReadingStore,
    number: str,
    truncated: str,
) -> None:
    head = "The worksheet gives the result after rearranging the original system of equations as"
    source = f"{head} {number} while the alternate test uses x = 1 and y = 2."
    manifest = store.ingest_units("a" * 16, filename="worksheet.txt", units=[source])

    assert verify_quote(store, manifest.material_id, 1, f"{head} {number}").verified
    cut = verify_quote(store, manifest.material_id, 1, f"{head} {truncated}")
    assert not cut.verified and cut.anchor is None


@pytest.mark.parametrize(
    "text,quote",
    [
        # Sentence punctuation after a number is not part of the number.
        ("It scored 9. Then it fell.", "It scored 9"),
        ("It scored 9.1, then 8.", "It scored 9.1"),
        ("See section 2.1 for details.", "section 2.1 for"),
        ("Accuracy reached 91% on the test set.", "Accuracy reached 91"),
        ("Figure 3: results follow.", "Figure 3"),
        # A term or a range the line broke after its hyphen.
        ("The trial used the COVID-\n19 vaccine widely.", "COVID-19 vaccine"),
        ("Published 1990-\n1995 in three volumes.", "Published 1990-1995 in three"),
    ],
)
def test_whole_numbers_at_the_edge_of_a_quote_verify(text: str, quote: str) -> None:
    assert len(find_spans(text, quote)[0]) == 1


def test_punctuation_only_differences_verify_at_the_looser_level() -> None:
    text = "However, the model (a transformer) converges; see Fig. 2."
    spans, level = find_spans(text, "However the model a transformer converges")
    assert len(spans) == 1 and level == "normalised"
    # ... and the looser level still keeps separators between digits.
    assert find_spans("It scored 9.1, then 8.", "scored 91 then 8") == ([], None)


def test_a_span_is_the_documents_own_text() -> None:
    text = "Intro.\nModels use self-sup-\nervised learning\nto generalise. End."
    assert _spans(text, "self-supervised learning to generalise") == [
        "self-sup-\nervised learning\nto generalise"
    ]
    assert readable("self-sup-\nervised learning\nto generalise") == (
        "self-supervised learning to generalise"
    )


def test_readable_preserves_a_number_range_across_a_line_break() -> None:
    source = "The archive covers 1872-\n1970 in four volumes."
    assert readable(source) == "The archive covers 1872-1970 in four volumes."


def test_every_occurrence_is_reported_and_whole_words_are_preferred() -> None:
    text = "The art of the start. Modern art matters. Art."
    assert _spans(text, "art") == ["art", "art", "Art"]
    # No whole-word match exists, so the embedded one is accepted.
    assert _spans("restart the service", "start") == ["start"]


def test_a_quote_too_short_to_identify_anything_is_refused() -> None:
    assert find_spans("a b c a b c", "a") == ([], None)
    assert find_spans("注意力机制很重要", "注意")[1] == "exact"


def test_cjk_matches_across_a_wrapped_line() -> None:
    assert _spans("自注意力\n机制是核心。", "自注意力机制") == ["自注意力\n机制"]


def test_clean_quote_drops_what_a_model_wraps_a_quote_in() -> None:
    assert clean_quote("  “the model converges…” ") == "the model converges"
    assert clean_quote("...the model converges...") == "the model converges"
    assert clean_quote("…") == ""


def test_fold_maps_every_character_back_to_its_source() -> None:
    text = "An eﬃcient\n  method"
    folded, origin = fold(text)
    assert folded == "an efficient method"
    assert len(origin) == len(folded)
    assert text[origin[folded.index("ffi")]] == "ﬃ"


def test_near_miss_reports_how_the_document_continues() -> None:
    text = "Episodic memory stores personal events tied to a time and a place."
    miss = near_miss(text, "Episodic memory stores personal events that happened long ago")
    assert miss is not None
    assert miss.matched == "Episodic memory stores personal events"
    assert miss.continues.startswith("tied to a time")
    assert near_miss(text, "Something entirely unrelated to this page") is None


def test_a_quote_running_on_to_the_next_unit() -> None:
    head = "The hippocampus consolidates new memories during"
    quote = head + " slow-wave sleep, which is why rest matters"
    first = f"Body text.\n{head}\n12\nRunning head"
    second = "Chapter 3\nslow-wave sleep, which is why rest matters. More text."
    anchor = anchor_across_units(first, second, quote, locator=4)
    assert anchor is not None and anchor.locator == 4
    assert anchor.continuation is not None and anchor.continuation.locator == 5
    assert anchor.display_text == quote


def test_two_halves_that_merely_both_exist_are_not_one_passage() -> None:
    """Joined, they would read as a sentence the document never wrote."""
    head = "The hippocampus consolidates new memories during"
    rest = "slow-wave sleep, which is why rest matters"
    quote = f"{head} {rest}"
    prose = " ".join(["Unrelated sentences fill the rest of this page with ordinary prose."] * 4)
    # Prose after the head on this page.
    assert (
        anchor_across_units(f"Intro.\n{head}\n{prose}", f"{rest}. More.", quote, locator=4) is None
    )
    # Prose before the rest on the next page.
    assert anchor_across_units(f"Intro.\n{head}", f"{prose} Then {rest}.", quote, locator=4) is None
    # Many short lines are a list or a table, not a running head.
    rows = "\n".join(f"row {n}" for n in range(8))
    assert anchor_across_units(f"Intro.\n{head}\n{rows}", f"{rest}.", quote, locator=4) is None
    # The same halves with only a page number and a running head between them.
    assert anchor_across_units(f"Intro.\n{head}\n12", f"Chapter 3\n{rest}.", quote, locator=4)


# --- geometry ---------------------------------------------------------------


def _page(tmp_path: Path, build, *, name: str = "page.pdf") -> tuple[Path, str]:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    build(page)
    path = tmp_path / name
    doc.save(path)
    text = doc[0].get_text()
    doc.close()
    return path, text


def _anchor(path: Path, text: str, quote: str, **kwargs):
    return anchor_in_unit(text, quote, locator=1, page=page_chars(path, 1), **kwargs)


def test_page_characters_are_the_text_the_model_reads(tmp_path: Path) -> None:
    path, text = _page(
        tmp_path,
        lambda page: page.insert_textbox(
            pymupdf.Rect(60, 60, 300, 400), "Sequence models read tokens. " * 12, fontsize=11
        ),
    )
    assert page_chars(path, 1).text == text


def test_each_occurrence_has_its_own_rectangles(tmp_path: Path) -> None:
    def build(page) -> None:
        for row in range(3):
            page.insert_text((72, 100 + 60 * row), f"Section {row}: the model converges quickly.")

    path, text = _page(tmp_path, build)
    tops = []
    for occurrence in (1, 2, 3):
        anchor = _anchor(path, text, "the model converges quickly", occurrence=occurrence)
        assert (anchor.occurrence, anchor.occurrences) == (occurrence, 3)
        assert len(anchor.rects) == 1
        tops.append(anchor.rects[0].y0)
    assert tops == sorted(tops) and len(set(tops)) == 3
    # 842pt page, baselines 60pt apart.
    assert tops[1] - tops[0] == pytest.approx(60 / 842, abs=0.002)


def test_a_hyphenated_passage_gets_one_rectangle_per_line(tmp_path: Path) -> None:
    def build(page) -> None:
        page.insert_text((72, 100), "Models trained with self-sup-")
        page.insert_text((72, 116), "ervised learning generalise well.")

    path, text = _page(tmp_path, build)
    anchor = _anchor(path, text, "self-supervised learning generalise")
    assert anchor is not None and anchor.match == "exact"
    assert len(anchor.rects) == 2
    first, second = anchor.rects
    assert first.y1 <= second.y0 + 0.002 and second.x0 == pytest.approx(72 / 595, abs=0.003)
    # The first line's part starts mid-line, at "self".
    assert first.x0 > 72 / 595 + 0.1


def test_rectangles_follow_a_rotated_page(tmp_path: Path) -> None:
    def build(page) -> None:
        page.insert_text((72, 100), "Rotated evidence sentence here.")
        page.set_rotation(90)

    path, text = _page(tmp_path, build)
    anchor = _anchor(path, text, "Rotated evidence sentence")
    (rect,) = anchor.rects
    # Rotated a quarter turn clockwise: the line now runs down the right edge.
    assert rect.y1 - rect.y0 > 3 * (rect.x1 - rect.x0)
    assert rect.x0 > 0.8 and 0.05 < rect.y0 < 0.2


def test_rectangles_are_relative_to_the_crop_box(tmp_path: Path) -> None:
    def build(page) -> None:
        page.insert_text((172, 200), "Cropped evidence sentence here.")
        page.set_cropbox(pymupdf.Rect(100, 100, 495, 742))

    path, text = _page(tmp_path, build)
    (rect,) = _anchor(path, text, "Cropped evidence sentence").rects
    assert rect.x0 == pytest.approx((172 - 100) / 395, abs=0.004)
    assert rect.y1 == pytest.approx((200 - 100) / 642, abs=0.01)


def test_a_passage_spanning_two_columns_keeps_two_groups(tmp_path: Path) -> None:
    def build(page) -> None:
        page.insert_text((60, 700), "the left column ends with a sentence that")
        page.insert_text((320, 100), "continues at the top of the right column.")

    path, text = _page(tmp_path, build)
    anchor = _anchor(path, text, "a sentence that continues at the top")
    assert len(anchor.rects) == 2
    left, right = anchor.rects
    assert left.x1 < 0.5 < right.x0 and right.y0 < left.y0


def test_a_page_without_text_verifies_nothing(tmp_path: Path) -> None:
    path, text = _page(tmp_path, lambda page: page.draw_rect(pymupdf.Rect(50, 50, 300, 300)))
    assert text.strip() == ""
    assert _anchor(path, text, "anything at all") is None
    assert page_chars(path, 1).text == ""


def test_an_anchor_without_geometry_says_so(tmp_path: Path) -> None:
    anchor = anchor_in_unit("Plain section text for an EPUB.", "section text", locator=3)
    assert anchor is not None and anchor.located is False and anchor.rects == ()
    assert page_chars(tmp_path / "missing.pdf", 1) is None
    assert page_chars(tmp_path / "notes.txt", 1) is None


def test_image_markers_at_the_tail_do_not_shift_the_range(tmp_path: Path) -> None:
    path, text = _page(tmp_path, lambda page: page.insert_text((72, 100), "A figure follows."))
    unit = text + "\n[image 1: figure.png]"
    anchor = anchor_in_unit(unit, "A figure follows", locator=1, page=page_chars(path, 1))
    assert anchor.located
    # A unit that differs from the page's own characters does not share its
    # offsets. The quote is then matched on the page itself, and its rectangles
    # are the same as the aligned ones.
    other = anchor_in_unit(
        "Preface. A figure follows.", "A figure follows", locator=1, page=page_chars(path, 1)
    )
    assert other is not None and other.rects == anchor.rects
    # ... but only when it is there the same number of times: otherwise which
    # occurrence is which is unknown, and nothing is drawn.
    twice = anchor_in_unit(
        "Preface. A figure follows. Later, a figure follows.",
        "a figure follows",
        locator=1,
        page=page_chars(path, 1),
    )
    assert twice is not None and twice.occurrences == 2 and twice.rects == ()


# --- through the store and the tools ----------------------------------------


@pytest.fixture
def store(monkeypatch, tmp_path: Path) -> ReadingStore:
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    yield ReadingStore()
    PathService.reset_instance()


def _ingest(store: ReadingStore, tmp_path: Path, pages: list[str]) -> str:
    doc = pymupdf.open()
    for body in pages:
        page = doc.new_page()
        page.insert_textbox(pymupdf.Rect(50, 50, 545, 780), body, fontsize=11)
    path = tmp_path / "source.pdf"
    doc.save(path)
    doc.close()
    return store.ingest(path, filename="source.pdf").material_id


def test_verify_quote_returns_the_anchor(store: ReadingStore, tmp_path: Path) -> None:
    mid = _ingest(store, tmp_path, ["Intro page.", "Accuracy reached 91% on the test set."])
    check = verify_quote(store, mid, 2, "Accuracy reached 91% on the test")
    assert check.verified and check.anchor.located and check.anchor.match == "exact"
    assert check.anchor.text == "Accuracy reached 91% on the test"
    wrong = verify_quote(store, mid, 2, "Accuracy reached 9.1% on the test")
    assert wrong.verified is False and wrong.anchor is None
    assert wrong.near is not None and wrong.near.matched == "Accuracy reached"


def test_a_misplaced_quote_goes_to_the_nearest_page_and_names_the_others(
    store: ReadingStore, tmp_path: Path
) -> None:
    repeated = "The model converges quickly."
    mid = _ingest(
        store, tmp_path, [repeated, "Nothing here.", "Still nothing.", repeated, repeated]
    )
    check = verify_quote(store, mid, 3, "the model converges quickly")
    assert check.verified and check.found_locator == 4 and check.moved
    assert check.also_on == (1, 5)
    assert check.anchor.locator == 4 and check.anchor.located


@pytest.mark.asyncio
async def test_goto_metadata_carries_the_grounding(store: ReadingStore, tmp_path: Path) -> None:
    line = "the model converges quickly"
    mid = _ingest(store, tmp_path, [f"First, {line}. Later, {line}. Finally, {line}."])
    result = await ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 1, "quote": line})
    metadata = result.metadata
    assert metadata["verified"] is True and metadata["grounding"] == "located"
    anchor = metadata["anchor"]
    assert (anchor["occurrence"], anchor["occurrences"], anchor["match"]) == (1, 3, "exact")
    assert anchor["rects"] and all(len(rect) == 4 for rect in anchor["rects"])
    # The whole material id: a prefix could name two documents.
    assert anchor["id"] == f"{mid}@1#1:{anchor['start']}-{anchor['end']}"
    assert metadata["quote"] == line
    assert "appears 3 times" in result.content

    missing = await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 1, "quote": "the model diverges slowly forever"}
    )
    assert missing.metadata["grounding"] == "none" and "anchor" not in missing.metadata
    assert missing.metadata["quote"] == "" and "NOT verified" in missing.content
    bare = await ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 1})
    assert bare.metadata["grounding"] == "none"


@pytest.mark.asyncio
async def test_goto_shows_the_documents_wording_not_the_models(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = _ingest(store, tmp_path, ["However, the model (a transformer) converges; see Fig. 2."])
    result = await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 1, "quote": "however the model a transformer converges"}
    )
    assert result.metadata["anchor"]["match"] == "normalised"
    assert result.metadata["quote"] == "However, the model (a transformer) converges"


@pytest.mark.asyncio
async def test_an_agent_mark_is_saved_with_geometry_and_selectors(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = _ingest(store, tmp_path, ["Intro.", "Transformers use scaled dot-product attention."])
    args = {MATERIAL_KWARG: mid, "locator": 2, "quote": "scaled dot-product attention"}
    first = await ReaderAnnotateTool().execute(**args)
    assert first.success and first.metadata["grounding"] == "located"
    (saved,) = store.annotations(mid)
    assert saved.author == "assistant" and saved.rects
    assert [rect.to_list() for rect in saved.rects] == first.metadata["anchor"]["rects"]
    kinds = {type(selector) for selector in saved.selectors}
    assert kinds == {TextQuoteSelector, TextPositionSelector}
    position = next(s for s in saved.selectors if isinstance(s, TextPositionSelector))
    assert store.unit_text(mid, 2)[position.start : position.end] == saved.quote
    assert first.metadata["annotation"]["rects"] == first.metadata["anchor"]["rects"]

    # Marking the same passage the same way again is not a second mark.
    again = await ReaderAnnotateTool().execute(**args)
    assert again.success and "Already marked" in again.content
    assert len(store.annotations(mid)) == 1
    assert again.metadata["annotation"]["annotation_id"] == saved.annotation_id
    # A different emphasis is a different mark.
    await ReaderAnnotateTool().execute(**{**args, "emphasis": "underline"})
    assert len(store.annotations(mid)) == 2


def test_a_reloaded_mark_still_has_its_geometry(store: ReadingStore, tmp_path: Path) -> None:
    mid = _ingest(store, tmp_path, ["Transformers use scaled dot-product attention."])
    asyncio.run(
        ReaderAnnotateTool().execute(
            **{MATERIAL_KWARG: mid, "locator": 1, "quote": "scaled dot-product"}
        )
    )
    (reloaded,) = ReadingStore().annotations(mid)
    assert reloaded.rects and not reloaded.rects[0].is_degenerate


# --- real documents ---------------------------------------------------------


def _model_style_quotes(text: str) -> list[str]:
    """Sentences as a model would quote them: one line, hyphens rejoined, plain letters."""
    plain = str.maketrans({"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff"})
    flat = readable(text).replace("ﬃ", "ffi").replace("ﬄ", "ffl").translate(plain)
    return [s for s in re.split(r"(?<=[.!?])\s+", flat) if 50 <= len(s) <= 200][:6]


@pytest.mark.skipif(not REAL_PDFS.is_dir(), reason="system PDFs not present")
@pytest.mark.parametrize("name", ["rose94.pdf", "bashref.pdf"])
def test_real_pdfs_anchor_what_a_model_would_quote(name: str) -> None:
    """TeX and groff output: real ligatures and line-end hyphenation."""
    path = REAL_PDFS / name
    if not path.is_file():
        pytest.skip(f"{name} not present")
    checked = 0
    with pymupdf.open(path) as doc:
        for index in range(min(doc.page_count, 14)):
            text = doc[index].get_text()
            chars = page_chars(path, index + 1)
            assert chars is not None and chars.text == text
            for quote in _model_style_quotes(text):
                anchor = anchor_in_unit(text, quote, locator=index + 1, page=chars)
                assert anchor is not None, f"{name} p{index + 1}: {quote[:60]!r}"
                assert anchor.match == "exact" and anchor.rects
                assert all(0 <= r.x0 < r.x1 <= 1 and 0 <= r.y0 < r.y1 <= 1 for r in anchor.rects)
                checked += 1
    assert checked >= 20
