"""Printed page numbers, derived outlines and display titles for a real-book-shaped PDF.

Synthetic fixtures only: the books these features were built for are not in
the repository. The fixtures reproduce what mattered in them: running heads
that do not equal the PDF page, a merged file whose printed numbers repeat,
contents pages listing page numbers, and no bookmarks.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from deeptutor.capabilities.reading import MATERIAL_KWARG
from deeptutor.capabilities.reading.capability import ReadingCapability
from deeptutor.capabilities.reading.tools import (
    MaterialOutlineTool,
    ReaderAnnotateTool,
    ReaderGotoTool,
    ReadMaterialTool,
    SearchMaterialTool,
)
from deeptutor.reading import (
    ReadingStore,
    display_title,
    locator_phrase,
    outline_for,
    page_labels,
    render_outline,
    resolve_printed_page,
)
from deeptutor.reading.page_labels import LabelRun, PageLabels, detect, head_numbers
from deeptutor.services.path_service import PathService

pymupdf = pytest.importorskip("pymupdf")


# --- label runs (pure) ------------------------------------------------------


def _page(
    head: str = "", body: str = "Some ordinary body text on this page.", foot: str = ""
) -> str:
    return "\n".join(part for part in (head, body, "More text follows here.", foot) if part)


def test_running_heads_in_both_shapes_are_read() -> None:
    assert head_numbers(_page(head="INTEGRALS 293")) == {293}
    assert head_numbers(_page(head="294 MATHEMATICS")) == {294}
    assert head_numbers(_page(foot="17")) == {17}
    # Numbers in the body, or a head in lower case, are not page numbers.
    assert head_numbers("Text\nExample 12 asks for 3 values\nmore\nand more") == set()
    assert head_numbers(_page(head="Section 4 of the notes")) == set()


def test_a_run_needs_three_pages_numbered_alike() -> None:
    units = [_page(head="CONTENTS 429"), _page(head="432")]  # a contents page's numbers
    units += [_page(head=f"INTEGRALS {n}") for n in range(287, 292)]
    labels = detect(units)
    assert labels.runs == (LabelRun(3, 7, 284),)
    assert labels.label(1) == "" and labels.label(2) == ""
    assert labels.label(3) == "287" and labels.label(7) == "291"


def test_offsets_change_where_the_file_was_merged_and_numbers_repeat() -> None:
    units = [_page(head=f"VECTORS {n}") for n in range(545, 550)]  # pages 1-5
    units += [_page(head=f"PROBABILITY {n}") for n in range(546, 551)]  # pages 6-10
    labels = detect(units)
    assert labels.runs == (LabelRun(1, 5, 544), LabelRun(6, 10, 540))
    # Printed 548 is on two PDF pages.
    assert labels.locators(548) == (4, 8)
    assert labels.locators(545) == (1,)
    assert labels.locators(999) == ()
    assert labels.ranges() == "545–549, 546–550"


def test_one_page_without_a_head_inside_a_run_inherits_it() -> None:
    units = [_page(head=f"ALGEBRA {n}") for n in range(10, 13)]
    units.append(_page())  # a chapter opener: no head
    units += [_page(head=f"ALGEBRA {n}") for n in range(14, 17)]
    labels = detect(units)
    assert labels.label(4) == "13"
    # Two missing pages in a row end the run instead of being guessed at.
    units = [_page(head=f"ALGEBRA {n}") for n in range(10, 13)] + [_page(), _page()]
    units += [_page(head=f"ALGEBRA {n}") for n in range(15, 18)]
    gapped = detect(units)
    assert gapped.label(4) == "" and gapped.label(5) == ""
    assert gapped.label(6) == "15"


def test_a_document_without_heads_has_no_labels() -> None:
    labels = detect([_page() for _ in range(6)])
    assert labels.runs == () and labels.label(3) == "" and labels.ranges() == ""
    assert PageLabels().locators(5) == ()


def test_locator_phrase_is_one_wording() -> None:
    assert locator_phrase("page", 276, "548") == "page 276 (printed page 548)"
    assert locator_phrase("page", 276) == "page 276"


# --- through the store and the tools ----------------------------------------


@pytest.fixture
def store(monkeypatch, tmp_path: Path) -> ReadingStore:
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    yield ReadingStore()
    PathService.reset_instance()


def _book(tmp_path: Path) -> Path:
    """Ten pages: a contents page, then two merged parts whose printed numbers overlap."""
    doc = pymupdf.open()
    contents = doc.new_page()
    contents.insert_text((72, 60), "Contents", fontsize=16)
    for row, (number, title, page) in enumerate(
        [("1.1", "Vectors and Scalars", 545), ("1.2", "Addition of Vectors", 546)]
    ):
        contents.insert_text((72, 100 + 20 * row), f"{number} {title}", fontsize=11)
        contents.insert_text((420, 100 + 20 * row), str(page), fontsize=11)
    pages = [
        (
            "VECTORS 545",
            "Chapter 1",
            "Vectors",
            "1.1 Vectors and Scalars",
            "A vector has magnitude and direction.",
        ),
        ("VECTORS 546", None, None, "1.2 Addition of Vectors", "Vectors add by the triangle law."),
        ("547 MATHEMATICS", None, None, None, "The parallelogram law gives the same sum."),
        ("VECTORS 548", None, None, None, "A unit vector has magnitude one."),
        ("VECTORS 549", None, None, None, "Components are taken along the axes."),
        (
            "PROBABILITY 546",
            "Chapter 2",
            "Probability",
            "2.1 Conditional Probability",
            "The chance of A given B.",
        ),
        (
            "PROBABILITY 547",
            None,
            None,
            "1.1 Vectors and Scalars",
            "A vector has magnitude and direction.",
        ),
        ("548 MATHEMATICS", None, None, None, "Bayes theorem reverses a conditional probability."),
        ("PROBABILITY 549", None, None, None, "Random variables take numerical values."),
    ]
    for head, chapter, chapter_title, heading, body in pages:
        page = doc.new_page()
        page.insert_text((72, 40), head, fontsize=9)
        y = 90
        if chapter:
            page.insert_text((72, y), chapter, fontsize=22, fontname="hebo")
            page.insert_text((72, y + 30), chapter_title, fontsize=22, fontname="hebo")
            y += 70
        if heading:
            page.insert_text((72, y), heading, fontsize=12, fontname="hebo")
            y += 24
        page.insert_text((72, y), body, fontsize=11)
        page.insert_text(
            (72, y + 16), "Further explanation continues in ordinary type.", fontsize=11
        )
    path = tmp_path / "Physics-Notes_Part-1.pdf"
    doc.set_metadata({"title": "Convert JPG to PDF online - converter.example.net"})
    doc.save(path)
    doc.close()
    return path


@pytest.fixture
def book(store: ReadingStore, tmp_path: Path) -> str:
    return store.ingest(_book(tmp_path), filename="Physics-Notes_Part-1.pdf").material_id


def _plain(store: ReadingStore, tmp_path: Path) -> str:
    doc = pymupdf.open()
    for body in ("Chapter one. Sequence models.", "Chapter two. Transformers use attention."):
        doc.new_page().insert_textbox(pymupdf.Rect(50, 50, 545, 780), body, fontsize=11)
    path = tmp_path / "plain.pdf"
    doc.save(path)
    doc.close()
    return store.ingest(path, filename="plain.pdf").material_id


def test_the_book_has_printed_labels_and_its_contents_page_has_none(
    store: ReadingStore, book: str
) -> None:
    labels = page_labels(store, book)
    assert labels.label(1) == ""  # the contents page
    assert [labels.label(at) for at in range(2, 11)] == [
        "545",
        "546",
        "547",
        "548",
        "549",
        "546",
        "547",
        "548",
        "549",
    ]
    assert labels.locators(548) == (5, 9)


def test_resolving_a_printed_page(store: ReadingStore, book: str) -> None:
    one = resolve_printed_page(store, book, 545)
    assert (one.locator, one.also, one.note("showing")) == (2, (), "")
    several = resolve_printed_page(store, book, 548)
    assert several.locator == 5 and several.also == (9,)
    assert "printed page 548 on PDF pages 5 and 9; showing 5" in several.note("showing")
    near = resolve_printed_page(store, book, 548, near=10)
    assert near.locator == 9 and near.also == (5,)
    missing = resolve_printed_page(store, book, 999)
    assert missing.locator is None and "545–549, 546–549" in missing.failure()


@pytest.mark.asyncio
async def test_goto_by_printed_page_discloses_the_repeat(store: ReadingStore, book: str) -> None:
    result = await ReaderGotoTool().execute(**{MATERIAL_KWARG: book, "printed_page": 548})
    assert result.success
    md = result.metadata
    assert md["locator"] == 5 and md["page_label"] == "548" and md["page_label_also"] == [9]
    assert "PDF pages 5 and 9" in result.content
    assert "page 5 (printed page 548)" in result.content

    missing = await ReaderGotoTool().execute(**{MATERIAL_KWARG: book, "printed_page": 999})
    assert missing.success is False and "545–549" in missing.content

    # A printed page wins over a locator that disagrees, and the result says so.
    both = await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: book, "printed_page": 545, "locator": 7}
    )
    assert both.metadata["locator"] == 2
    assert "the locator 7 was not used" in both.content


@pytest.mark.asyncio
async def test_goto_by_locator_carries_the_label(store: ReadingStore, book: str) -> None:
    result = await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: book, "locator": 3, "quote": "Vectors add by the triangle law"}
    )
    md = result.metadata
    assert md["verified"] is True and md["locator"] == 3
    assert md["page_label"] == "546" and md["page_label_also"] == [7]
    assert result.content.startswith("Marked page 3 (printed page 546) with highlight.")


@pytest.mark.asyncio
async def test_read_search_and_annotate_name_the_printed_page(
    store: ReadingStore, book: str
) -> None:
    read = await ReadMaterialTool().execute(**{MATERIAL_KWARG: book, "locators": "9"})
    assert "--- Page 9 (printed page 548) ---" in read.content
    by_printed = await ReadMaterialTool().execute(**{MATERIAL_KWARG: book, "printed_page": 545})
    assert "--- Page 2 (printed page 545) ---" in by_printed.content
    hits = await SearchMaterialTool().execute(**{MATERIAL_KWARG: book, "query": "Bayes theorem"})
    assert "page 9 (printed page 548)" in hits.content
    mark = await ReaderAnnotateTool().execute(
        **{MATERIAL_KWARG: book, "locator": 9, "quote": "Bayes theorem reverses"}
    )
    assert "page 9 (printed page 548)" in mark.content
    assert mark.metadata["page_label"] == "548" and mark.metadata["page_label_also"] == [5]


@pytest.mark.asyncio
async def test_a_document_without_printed_numbers_reads_exactly_as_before(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = _plain(store, tmp_path)
    assert page_labels(store, mid).runs == ()
    read = await ReadMaterialTool().execute(**{MATERIAL_KWARG: mid, "locators": "2"})
    assert read.content.startswith("--- Page 2 ---\nChapter two. Transformers use attention.")
    goto = await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 2, "quote": "Transformers use attention"}
    )
    assert goto.content.startswith("Marked page 2 with highlight. The quote was verified")
    assert "page_label" not in goto.metadata and "page_label_also" not in goto.metadata
    assert goto.metadata["quote_given"] is True
    bare = await ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "locator": 1})
    assert bare.metadata["quote_given"] is False and bare.metadata["verified"] is False
    wrong = await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: mid, "locator": 1, "quote": "nothing like this is in the file"}
    )
    assert wrong.metadata["quote_given"] is True and wrong.metadata["verified"] is False
    failed = await ReaderGotoTool().execute(**{MATERIAL_KWARG: mid, "printed_page": 5})
    assert failed.success is False and "no printed page numbers" in failed.content


# --- derived outline ---------------------------------------------------------


def test_an_outline_is_derived_from_headings_not_from_the_contents_page(
    store: ReadingStore, book: str
) -> None:
    entries = outline_for(store, book)
    rows = [(entry.level, entry.locator, entry.title) for entry in entries]
    assert rows == [
        (1, 2, "Chapter 1: Vectors"),
        (2, 2, "1.1 Vectors and Scalars"),
        (2, 3, "1.2 Addition of Vectors"),
        (1, 7, "Chapter 2: Probability"),
        (2, 7, "2.1 Conditional Probability"),
        # The repeated "1.1 Vectors and Scalars" of the merged part is not listed again.
    ]
    # Body lines in ordinary type are never headings.
    assert not any("ordinary type" in entry.title for entry in entries)


def test_outline_text_and_contents_map_show_printed_pages(store: ReadingStore, book: str) -> None:
    text = render_outline(store, book)
    assert "Chapter 1: Vectors" in text and "no outline available" not in text
    contents = ReadingCapability._contents_map(book)
    assert "page 7 (printed 546): Chapter 2: Probability" in contents
    assert len(contents) <= 1500


@pytest.mark.asyncio
async def test_the_outline_tool_sees_the_derived_outline(store: ReadingStore, book: str) -> None:
    result = await MaterialOutlineTool().execute(**{MATERIAL_KWARG: book})
    assert "Chapter 2: Probability" in result.content


def test_a_pdf_without_headings_keeps_the_first_line_fallback(
    store: ReadingStore, tmp_path: Path
) -> None:
    mid = _plain(store, tmp_path)
    assert outline_for(store, mid) == []
    assert "page 1:" in ReadingCapability._contents_map(mid)


# --- title ---------------------------------------------------------------------


def test_a_converter_title_gives_way_to_the_file_name(store: ReadingStore, book: str) -> None:
    manifest = store.manifest(book)
    assert manifest.title.startswith("Convert JPG")  # stored as it was
    assert display_title(manifest) == "Physics Notes Part 1"
    assert "Physics Notes Part 1" in render_outline(store, book)


@pytest.mark.parametrize(
    "title,expected",
    [
        ("Attention Is All You Need", "Attention Is All You Need"),
        ("Algorithms / Data Structures", "Algorithms / Data Structures"),
        (r"D:\Textbooks\Source Files\FINAL Chapter 1.pmd", "Physics Notes Part 1"),
        ("D:/Textbooks/Source Files/FINAL Chapter 1.pmd", "Physics Notes Part 1"),
        ("/Users/editor/Source Files/Chapter 1.indd", "Physics Notes Part 1"),
        (r"\\press\share\Source Files\Chapter 1.pmd", "Physics Notes Part 1"),
        ("Microsoft Word - draft2.docx", "Physics Notes Part 1"),
        ("untitled", "Physics Notes Part 1"),
        ("report.pdf", "Physics Notes Part 1"),
    ],
)
def test_display_title_rules(store: ReadingStore, book: str, title: str, expected: str) -> None:
    from dataclasses import replace

    assert display_title(replace(store.manifest(book), title=title)) == expected


def test_authoring_paths_in_other_formats_keep_their_title(store: ReadingStore, book: str) -> None:
    from dataclasses import replace

    title = "D:/Projects/Paths as Types.pmd"
    assert display_title(replace(store.manifest(book), title=title, render_mode="text")) == title


def test_material_detail_api_carries_runs_title_and_outline(store: ReadingStore, book: str) -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from deeptutor.api.routers import reading as reading_router

    app = FastAPI()
    app.include_router(reading_router.router, prefix="/api/reading")
    body = TestClient(app).get(f"/api/reading/materials/{book}").json()
    assert body["page_label_runs"] == [[2, 6, 543], [7, 10, 539]]
    assert body["title"] == "Physics Notes Part 1"
    assert [row["title"] for row in body["outline"]][0] == "Chapter 1: Vectors"


def test_pdf_authoring_path_is_projected_in_material_and_anchor_apis(
    store: ReadingStore, tmp_path: Path
) -> None:
    from urllib.parse import quote

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from deeptutor.api.routers import reading as reading_router

    filename = "kemh101.pdf"
    title = r"D:\Textbooks\Source Files\FINAL Ch_1 02.01.06.pmd"
    with pymupdf.open() as document:
        document.new_page().insert_text((72, 72), "Vectors have magnitude and direction.")
        document.set_metadata({"title": title})
        document.save(tmp_path / filename)
    material = store.ingest(tmp_path / filename)
    assert material.title == title

    app = FastAPI()
    app.include_router(reading_router.router, prefix="/api/reading")
    evidence_id = quote(f"{material.material_id}@{material.revision}#1", safe="")
    with TestClient(app) as client:
        for route in (f"materials/{material.material_id}", f"anchors/{evidence_id}"):
            response = client.get(f"/api/reading/{route}")
            assert response.status_code == 200
            body = response.json()
            assert (body["material_id"], body["revision"], body["title"]) == (
                material.material_id,
                material.revision,
                "kemh101",
            )
    assert store.manifest(material.material_id).title == title


@pytest.mark.asyncio
async def test_a_cold_structure_is_never_derived_on_the_event_loop(
    store: ReadingStore, book: str, monkeypatch
) -> None:
    """Deriving a 540-page book's structure took 0.6 to 1.3 s; on the loop it
    stalls every request on the server. Cold: after a restart for a book not
    opened since, a schema change or a re-extraction. Both entry points: a
    chat turn (its system block is built synchronously after ``pre_loop``,
    whatever the message) and the material route."""
    import shutil
    import threading

    from fastapi import FastAPI
    import httpx

    from deeptutor.api.routers import reading as reading_router
    from deeptutor.capabilities.reading import MATERIAL_ID_KEY
    from deeptutor.core.context import UnifiedContext
    from deeptutor.reading import structure
    from deeptutor.runtime.stream_bus import StreamBus

    loop_thread = threading.get_ident()
    derived_on: list[int] = []
    real_units = structure._units

    def recording(store_: ReadingStore, material_id: str) -> tuple[str, ...]:
        # Called only when labels or the outline are computed, not when read.
        derived_on.append(threading.get_ident())
        return real_units(store_, material_id)

    monkeypatch.setattr(structure, "_units", recording)

    def cold() -> int:
        structure.clear_cache()
        shutil.rmtree(store.derived_dir(book), ignore_errors=True)
        return len(derived_on)

    for message in ("What does the chapter on probability say?", "ok"):
        before = cold()
        context = UnifiedContext(
            session_id="s1", user_message=message, metadata={MATERIAL_ID_KEY: book}
        )
        capability = ReadingCapability()
        await capability.pre_loop(context, StreamBus())
        block = capability.system_block(context, language="en", prompts={})
        assert block is not None and "Contents:" in block.content
        assert len(derived_on) > before, message

    before = cold()
    app = FastAPI()
    app.include_router(reading_router.router, prefix="/api/reading")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get(f"/api/reading/materials/{book}")).status_code == 200
    assert len(derived_on) > before

    assert loop_thread not in derived_on


@pytest.mark.asyncio
async def test_landing_on_a_named_printed_page_counts_as_shown(
    store: ReadingStore, book: str
) -> None:
    """A navigation request is fulfilled by reaching the page, not by a quote."""
    from deeptutor.capabilities.reading._tool_base import (
        BINDING_KWARG,
        SHOWN_KEY,
        USER_NUMBERS_KEY,
    )

    # Only when the user named the page ("take me to page 548"): the binding
    # carries the numbers of their message (see test_turn_guard).
    binding: dict = {"material_id": book, USER_NUMBERS_KEY: ["548"]}
    await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: book, BINDING_KWARG: binding, "printed_page": 548}
    )
    assert binding.get(SHOWN_KEY) is True
    # A bare goto by locator is not: "show me where it says X" still needs the passage.
    plain: dict = {"material_id": book}
    await ReaderGotoTool().execute(**{MATERIAL_KWARG: book, BINDING_KWARG: plain, "locator": 5})
    assert not plain.get(SHOWN_KEY)
    # Nor is a printed page that does not exist.
    missing: dict = {"material_id": book}
    await ReaderGotoTool().execute(
        **{MATERIAL_KWARG: book, BINDING_KWARG: missing, "printed_page": 999}
    )
    assert not missing.get(SHOWN_KEY)
