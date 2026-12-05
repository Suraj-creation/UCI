"""Retrieval benchmark for the living document: no model, no server.

Measures where the answer-bearing page lands in ``search_units`` results, so a
ranking change can be compared with today's numbers. Three kinds of run:

    python scripts/living_document_retrieval_bench.py --pdf BOOK.pdf --cases cases.json [--json out.json] [--mode units|service]
    python scripts/living_document_retrieval_bench.py --pdf BOOK.pdf --navigation
    python scripts/living_document_retrieval_bench.py --pdf bashref.pdf --ligature-words

A case file is ``{"document": hint, "contents_pages": [..], "cases": [{"query", "gold": [pages],
"kind": "statement"|"navigation", "note"?}]}``. Case files carry queries and page numbers only,
never document text. Exit code is 0 (a measurement, not a gate) unless arguments are wrong.

``--mode units`` runs ``search_units`` on the raw PDF page text. ``--mode service`` ingests the
PDF into a temporary ``ReadingStore`` and calls ``service.search_material``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import statistics
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from deeptutor.reading.search import search_units  # noqa: E402

LIMIT = 20
_LEADING_NUMBER = re.compile(
    r"^(?:chapter\s+\d+\s*[:.\-]?\s*|\d{1,2}(?:\.\d{1,2}){0,3}\.?\s+)", re.I
)
_LIGATURE_CANDIDATES = (
    "first file find define definition field flag flow figure final specified modified "
    "configuration conflict profile effect different filename flags inflate fixed "
    "identifier justify notified suffix refine fifth confine reflect inflight fill"
).split()


def page_texts(pdf: Path) -> list[str]:
    import pymupdf

    with pymupdf.open(pdf) as doc:
        return [page.get_text() for page in doc]


def _unligature(text: str) -> str:
    for ligature, letters in {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"}.items():
        text = text.replace(ligature, letters)
    return text


def listed_entries(text: str) -> int:
    """Contents-style entries on a page, counted the way the outline deriver skips them."""
    from deeptutor.reading import extract as ex

    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    listed = 0
    for index, line in enumerate(lines):
        after = lines[index + 1] if index + 1 < len(lines) else ""
        heading = ex._NUMBERED_HEADING.match(line)
        chapter = ex._CHAPTER_LINE.match(line)
        if heading:
            title = heading.group(2).strip()
        elif chapter:
            title = (chapter.group(2) or after).strip()
            if chapter.group(2) is None:
                after = lines[index + 2] if index + 2 < len(lines) else ""
            if not title[:1].isalpha():
                continue
        else:
            continue
        if ex._PAGE_REF.match(after) or ex._TRAILING_PAGE_REF.search(title):
            listed += 1
    return listed


def navigation_cases(pdf: Path, units: list[str]) -> tuple[list[dict], list[int]]:
    from deeptutor.reading.extract import derive_pdf_outline

    cases = []
    for entry in derive_pdf_outline(pdf, units):
        if entry.level < 2:
            continue
        query = _LEADING_NUMBER.sub("", entry.title).strip()
        if query:
            cases.append(
                {
                    "query": query,
                    "gold": [entry.locator],
                    "kind": "navigation",
                    "note": entry.title.split(" ")[0],
                }
            )
    contents = [i for i, text in enumerate(units, 1) if listed_entries(text) >= 2]
    return cases, contents


class Searcher:
    def __init__(self, mode: str, pdf: Path, units: list[str]) -> None:
        self.mode = mode
        self._units = list(enumerate(units, 1))
        self._tmp = None
        if mode == "service":
            from deeptutor.reading.service import search_material
            from deeptutor.reading.store import ReadingStore

            self._tmp = tempfile.TemporaryDirectory(prefix="ld_bench_")
            self._store = ReadingStore(root=Path(self._tmp.name) / "materials")
            self._mid = self._store.ingest(pdf).material_id
            self._search = search_material

    def __call__(self, query: str, limit: int = LIMIT):
        if self.mode == "service":
            return self._search(self._store, self._mid, query, limit=limit)
        return search_units(self._units, query, limit=limit)

    def close(self) -> None:
        if self._tmp:
            self._tmp.cleanup()


def run_cases(searcher: Searcher, cases: list[dict], contents: set[int]) -> dict:
    rows, cold, warm = [], [], []
    for case in cases:
        t0 = time.perf_counter()
        result = searcher(case["query"])
        cold.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        searcher(case["query"])
        warm.append((time.perf_counter() - t0) * 1000)
        locators = [hit.locator for hit in result.hits]
        gold = set(case["gold"])
        rank = next((i for i, loc in enumerate(locators, 1) if loc in gold), None)
        rows.append(
            {
                "query": case["query"],
                "kind": case.get("kind"),
                "gold": sorted(gold),
                "rank": rank,
                "top4": locators[:4],
                "mode": result.mode,
                "contents_first": bool(locators and locators[0] in contents),
            }
        )
    ranks = [r["rank"] for r in rows]
    summary = {
        "cases": len(rows),
        "rank1": sum(1 for r in ranks if r == 1),
        "top3": sum(1 for r in ranks if r is not None and r <= 3),
        "top8": sum(1 for r in ranks if r is not None and r <= 8),
        "missing_top20": sum(1 for r in ranks if r is None),
        "contents_first": sum(1 for r in rows if r["contents_first"]),
        "cold_ms_median": round(statistics.median(cold), 2) if cold else None,
        "warm_ms_median": round(statistics.median(warm), 2) if warm else None,
    }
    return {"summary": summary, "rows": rows}


def ligature_report(units: list[str], words: list[str]) -> dict:
    from deeptutor.reading.evidence import find_spans

    enumerated = list(enumerate(units, 1))
    out, total_s, total_m = [], 0, 0
    for word in words:
        found = search_units(enumerated, word, limit=10**6)
        search_pages = len(found.hits)
        matcher_pages = sum(1 for text in units if find_spans(text, word)[0])
        out.append(
            {
                "word": word,
                "search_pages": search_pages,
                "matcher_pages": matcher_pages,
                "search_mode": found.mode,
            }
        )
        total_s += search_pages
        total_m += matcher_pages
    return {"words": out, "search_total": total_s, "matcher_total": total_m}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pdf", required=True, type=Path)
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--mode", choices=("units", "service"), default="units")
    parser.add_argument("--navigation", action="store_true")
    parser.add_argument("--ligature-words", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    if not args.pdf.is_file():
        parser.error(f"no such file: {args.pdf}")
    if not (args.cases or args.navigation or args.ligature_words):
        parser.error("give --cases FILE, --navigation or --ligature-words")

    units = page_texts(args.pdf)
    report: dict = {"pdf": args.pdf.name, "pages": len(units), "mode": args.mode}

    if args.ligature_words:
        plain = [_unligature(t).lower() for t in units]
        words = [w for w in _LIGATURE_CANDIDATES if any(w in t for t in plain)][:20]
        report["ligature"] = ligature_report(units, words)
        for row in report["ligature"]["words"]:
            print(
                f"{row['word']:15} search={row['search_pages']:4} matcher={row['matcher_pages']:4}"
            )
        print(
            f"TOTAL search={report['ligature']['search_total']} matcher={report['ligature']['matcher_total']}"
        )
    else:
        if args.navigation:
            cases, contents = navigation_cases(args.pdf, units)
        else:
            spec = json.loads(args.cases.read_text())
            cases, contents = spec["cases"], spec.get("contents_pages", [])
        searcher = Searcher(args.mode, args.pdf, units)
        try:
            report.update(run_cases(searcher, cases, set(contents)))
        finally:
            searcher.close()
        report["contents_pages"] = sorted(contents)
        if not args.quiet:
            for r in report["rows"]:
                flag = " C" if r["contents_first"] else ""
                print(
                    f"rank={str(r['rank']):4} gold={r['gold']} top4={r['top4']}{flag}  {r['query']}"
                )
        print(json.dumps(report["summary"]))
    if args.json:
        args.json.write_text(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
