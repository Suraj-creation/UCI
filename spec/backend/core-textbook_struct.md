# Textbook structure generation

## Overview

Deterministic functions rebuild chapter/page ranges and section frames from an already-parsed MinerU layout dictionary. Feature-column blacklist, chapter regex, top-band filtering, adjacent-title merge and running-header paths avoid mistaking layout furniture for chapters. This package has no LLM agent.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/textbook_struct/__init__.py](../../deeptutor/textbook_struct/__init__.py) | textbook_struct — rebuild a textbook chapter tree from MinerU layout.json. |
| [deeptutor/textbook_struct/chapter_rebuild.py](../../deeptutor/textbook_struct/chapter_rebuild.py) | Layered chapter rebuild from MinerU ``layout.json``. |
| [deeptutor/textbook_struct/column_blacklist.py](../../deeptutor/textbook_struct/column_blacklist.py) | Closed vocabulary of textbook feature-column names (layer 0). |
| [deeptutor/textbook_struct/page_headers.py](../../deeptutor/textbook_struct/page_headers.py) | Header-driven chapter rebuild (v0.2) — running headers never lie. |

## Interface

- `class Chapter()` [deeptutor/textbook_struct/chapter_rebuild.py:Chapter] — One rebuilt chapter: title + start page (0-based) + bbox on that page.
- `block_text(block: dict) -> str` [deeptutor/textbook_struct/chapter_rebuild.py:block_text].
- `merge_adjacent(blocks: list[dict], gap: float=40.0) -> list[dict]` [deeptutor/textbook_struct/chapter_rebuild.py:merge_adjacent] — Rejoin same-page title blocks split by line-wrap. Sort by y0; vertical gap < ``gap`` with x-overlap merges into the first block (bbox union, text concat). Mutates nothing — returns new dicts.
- `layout_page_count(layout: dict) -> int` [deeptutor/textbook_struct/chapter_rebuild.py:layout_page_count] — Exclusive upper page bound, including sparse physical page indices.
- `rebuild(layout: dict, *, top_band: float=120.0, merge_gap: float=40.0) -> list[Chapter]` [deeptutor/textbook_struct/chapter_rebuild.py:rebuild] — Run the layered pipeline over ``layout`` and return chapter starts.
- `assign_page_ranges(chapters: list[Chapter], *, page_count: int) -> list[Chapter]` [deeptutor/textbook_struct/chapter_rebuild.py:assign_page_ranges] — Return half-open page ranges, including the final physical page.
- `detect_frames(layout: dict, *, height_range: tuple[float, float]=(20.0, 25.0), extras_range: tuple[float, float]=(26.0, 29.0), first_lesson_page_idx: int | None=None, lesson_titles: Sequence[str]=()) -> tuple[list[dict], list[dict]]` [deeptutor/textbook_struct/chapter_rebuild.py:detect_frames] — Detect section-frame headings (and chapter-level extras like 综合探究). Returns ``(frames, extras)`` — each item ``{title, page_idx, bbox, height}``. Frames are mid-page title blocks in the frame height band; extras (exploration sections / afterword) sit in the slightly taller band. Blacklist + publi...
- `rebuild_from_headers_level(layout: dict, unit: str='课') -> list[Chapter]` [deeptutor/textbook_struct/chapter_rebuild.py:rebuild_from_headers_level] — Level-aware rebuild: only ``unit``-level running-header changes mark boundaries. In textbooks with two-level running headers (e.g. rotating "第X章/第Y节" pairs), a change at the other level must not start a chapter — otherwise pseudo-chapters get split out.
- `verify_offset(chapters: list[Chapter]) -> dict` [deeptutor/textbook_struct/chapter_rebuild.py:verify_offset] — Printed-offset consistency: physical (1-based) − printed page number. An offset that varies across chapters means a chapter boundary was mis-detected.
- `normalize_header_chapter(text: str) -> str | None` [deeptutor/textbook_struct/page_headers.py:normalize_header_chapter] — Normalize a mid-text chapter header to “第N单元 章名” (None = no match).
- `page_facts(page: dict) -> tuple[list[str], str]` [deeptutor/textbook_struct/page_headers.py:page_facts] — Return ``(chapter_shaped_footers, printed_page_number)`` for one page. Chapter-shaped furniture is read from *both* running-header positions: footer blocks matching ``CHAPTER_RE`` verbatim (publishers that print the chapter name in the footer) and header blocks whose chapter token sits mid-text (...
- `rebuild_from_headers(layout: dict) -> list[Chapter]` [deeptutor/textbook_struct/page_headers.py:rebuild_from_headers] — Chapter starts = first page where each new running header appears. Titles are taken verbatim from the running header; ``meta`` carries the printed page number of the start page (the display layer decides which base to show — the fix is data, not guesswork).

## Depends on / used by

No absolute `deeptutor.*` import outside this boundary is declared by the owned Python files; resource consumers are described in the overview.

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Chapter.page_idx is zero-based; assigned end_page_idx is an exclusive upper bound and includes the final physical page. Header-level rebuild validates the requested unit and tracks parent context. Blacklist matching is closed-vocabulary exact matching, not fuzzy matching. [deeptutor/textbook_struct/chapter_rebuild.py:assign_page_ranges] [deeptutor/textbook_struct/chapter_rebuild.py:rebuild_from_headers_level]

## Side Effects

- None for filesystem/network/process I/O. Functions inspect supplied dictionaries and return lists/dataclasses. assign_page_ranges sorts the supplied chapter list and sets each object’s end_page_idx in place; merge_adjacent instead creates new dictionaries.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/textbook_struct/__init__.py deeptutor/textbook_struct/chapter_rebuild.py deeptutor/textbook_struct/column_blacklist.py deeptutor/textbook_struct/page_headers.py`. These commands are documented, not executed here.
