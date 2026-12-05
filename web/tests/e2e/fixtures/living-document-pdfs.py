"""Write the living-document harness PDFs into a throwaway directory.

    python web/tests/e2e/fixtures/living-document-pdfs.py <out_dir>

``memory_textbook.pdf`` is the 3-page fixture from
``scripts/make_living_document_fixture.py``. ``memory_textbook_revised.pdf`` is
a second, different material for control scenario 3: a different first page
(so its content hash differs), the same pages 2 and 3 (so the scripted quotes
verify in it too). ``memory_textbook_long.pdf`` is a 32-page synthetic document
built from the constants in ``deeptutor/testing/turn_fixture.py``: a target on
page 25, a sentence running from the last line of page 27 onto the first line
of page 28 (page 28 has no heading, so nothing but the page break separates the
two halves), and a 24-line paragraph on page 30.
``probability_notes.pdf`` is the second source of the sources milestone: 3 pages
with their own text (the memory textbook's quotes do not verify in it, nor its
page 3 statement in the memory textbook), from
``build_probability_notes`` in the same generator.
``memory_textbook_navigable.pdf`` is a 6-page document for the reader's contents
and page box (slice C): the fixture's three pages (same text, so the scripted
quotes verify), then three more; bookmarks for every chapter and section; and a
printed page number in the foot of each page, which the backend reads as printed
labels. Pages 1-3 are printed 11-13 and pages 4-6 are printed 12-14, so 11 and
14 name one PDF page each and 12 and 13 are printed twice (a merged file).
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import sys
import tempfile

REPO = Path(__file__).resolve().parents[4]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fixture_module():
    return _load(
        "make_living_document_fixture", REPO / "scripts" / "make_living_document_fixture.py"
    )


def _write_long(out: Path) -> list[str]:
    """The long document; returns the scripted quotes missing from its extracted text."""
    import pymupdf

    fx = _load("turn_fixture", REPO / "deeptutor" / "testing" / "turn_fixture.py")
    doc = pymupdf.open()
    for k in range(1, fx.LONG_PAGES + 1):
        page = doc.new_page(width=595, height=842)
        filler = [
            f"Page {k} line {i}: ordinary filler text that belongs to page {k} only."
            for i in range(1, 31)
        ]
        if k == fx.LONG_DEEP_PAGE:
            filler[9] = fx.LONG_DEEP
        if k == fx.LONG_CROSS_PAGE:
            # 38 lines then the head: it ends the page near its bottom edge.
            filler = [
                f"Page {k} line {i}: ordinary filler text that belongs to page {k} only."
                for i in range(1, 39)
            ]
            filler.append(fx.LONG_CROSS_HEAD)
        if k == fx.LONG_CROSS_PAGE + 1:
            filler = [fx.LONG_CROSS_TAIL, *filler[1:]]
        if k == fx.LONG_TALL_PAGE:
            filler = [*filler[:4], *fx.LONG_TALL_LINES]
        y = 130.0
        if k == fx.LONG_CROSS_PAGE + 1:
            y = 72.0  # no heading: the sentence resumes as the page's first prose
        else:
            title = "Long Synthetic Reader Document" if k == 1 else f"Part {k}"
            page.insert_text((72, 90), title, fontname="hebo", fontsize=20)
        for line in filler:
            page.insert_text((72, y), line, fontname="helv", fontsize=11)
            y += 16
    doc.save(str(out))
    doc.close()
    extracted = pymupdf.open(str(out))
    pages = [" ".join(p.get_text().split()) for p in extracted]
    extracted.close()
    missing = []
    for page_no, quote in (
        (fx.LONG_DEEP_PAGE, fx.LONG_DEEP),
        (fx.LONG_CROSS_PAGE, fx.LONG_CROSS_HEAD),
        (fx.LONG_CROSS_PAGE + 1, fx.LONG_CROSS_TAIL),
        (fx.LONG_TALL_PAGE, " ".join(fx.LONG_TALL_LINES)),
    ):
        if quote not in pages[page_no - 1]:
            missing.append(f"p{page_no}: {quote[:60]}")
    if not pages[fx.LONG_CROSS_PAGE - 1].endswith(fx.LONG_CROSS_HEAD):
        missing.append("the cross-page head is not the last text of its page")
    if not pages[fx.LONG_CROSS_PAGE].startswith(fx.LONG_CROSS_TAIL):
        missing.append("the cross-page tail is not the first text of its page")
    return missing


# The navigable fixture: (heading, body) of pages 4-6, and the printed number of each page.
NAVIGABLE_EXTRA: list[tuple[str, str]] = [
    (
        "Chapter 5: Retrieval",
        "Remembering is not only storing: a memory has to be found again. This chapter\n"
        "looks at how stored information is brought back to mind, and how the cues\n"
        "that were present at encoding help or hinder that search.\n",
    ),
    (
        "5.1 Recall",
        "Recall asks a person to produce information with few cues, such as writing\n"
        "down every item of a list that was studied an hour ago. It is usually harder\n"
        "than recognition because the person has to generate the answer unaided.\n",
    ),
    (
        "5.2 Recognition",
        "Recognition asks a person to pick out what was studied from among new items,\n"
        "as in a multiple-choice question. The studied item itself acts as the cue,\n"
        "which is why recognition is usually more accurate than free recall.\n",
    ),
]
NAVIGABLE_PRINTED = [11, 12, 13, 12, 13, 14]
NAVIGABLE_TOC = [
    [1, "Chapter 4: Memory Systems", 1],
    [2, "4.1 Episodic Memory", 2],
    [2, "4.2 Semantic Memory", 3],
    [1, "Chapter 5: Retrieval", 4],
    [2, "5.1 Recall", 5],
    [2, "5.2 Recognition", 6],
]


def _write_navigable(out: Path, module) -> None:
    """Six pages with bookmarks and a printed number in each foot (see the module docstring)."""
    import pymupdf

    doc = pymupdf.open()
    for (heading, body), printed in zip([*module.PAGES, *NAVIGABLE_EXTRA], NAVIGABLE_PRINTED):
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 90), heading, fontname="hebo", fontsize=20)
        y = 130.0
        for line in body.splitlines():
            page.insert_text((72, y), line, fontname="helv", fontsize=11)
            y += 16
        page.insert_text((290, 800), str(printed), fontname="helv", fontsize=11)
    doc.set_toc(NAVIGABLE_TOC)
    doc.save(str(out))
    doc.close()


def _write(out: Path, pages: list[tuple[str, str]]) -> None:
    import pymupdf

    doc = pymupdf.open()
    for heading, body in pages:
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 90), heading, fontname="hebo", fontsize=20)
        y = 130.0
        for line in body.splitlines():
            page.insert_text((72, y), line, fontname="helv", fontsize=11)
            y += 16
    doc.save(str(out))
    doc.close()


def main() -> int:
    out_dir = Path(sys.argv[1]).resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    if temp_root not in out_dir.parents:
        raise SystemExit(f"refusing to write outside {temp_root}: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    module = _fixture_module()
    missing = module.build(out_dir / "memory_textbook.pdf")
    if missing:
        raise SystemExit(f"fixture text not extractable: {missing}")
    # Keep the baseline document unlabelled. The navigation case needs a book
    # whose physical page 2 and printed page 42 are visibly different.
    import pymupdf

    with pymupdf.open(out_dir / "memory_textbook.pdf") as labelled:
        for index, page in enumerate(labelled):
            page.insert_text((270, 802), str(index + 41), fontsize=10)
        labelled.set_toc([[1, title, index] for index, (title, _) in enumerate(module.PAGES, 1)])
        labelled.save(out_dir / "memory_textbook_labelled.pdf")
    if book_path := os.environ.get("LD_REAL_BOOK"):
        with pymupdf.open(book_path) as book:
            if len(book) < 2:
                raise SystemExit("LD_REAL_BOOK must contain at least two pages")
            book[1].get_pixmap().save(out_dir / "real-book-page-2.png")
    revised = [
        (
            "Chapter 5: Memory Systems Revisited",
            "This revised chapter returns to the systems of memory with new examples.\n"
            "It keeps the definitions of episodic and semantic memory unchanged.\n",
        ),
        *module.PAGES[1:],
    ]
    _write(out_dir / "memory_textbook_revised.pdf", revised)
    missing = module.build_probability_notes(out_dir / "probability_notes.pdf")
    if missing:
        raise SystemExit(f"probability notes text not extractable: {missing}")
    _write_navigable(out_dir / "memory_textbook_navigable.pdf", module)
    missing = _write_long(out_dir / "memory_textbook_long.pdf")
    if missing:
        raise SystemExit(f"long fixture text not extractable: {missing}")
    print(out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
