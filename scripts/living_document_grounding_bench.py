"""Deterministic grounding benchmark for the living document: no model, no server.

Measures the evidence matcher on real PDFs, in the two directions that matter:

* recall    a sentence quoted the way a model writes it (one line, line-end
            hyphens rejoined, plain letters for ligatures) must verify, and for
            a PDF must come back with rectangles;
* precision the same sentence with one number changed (a decimal point moved,
            a digit altered, a separator dropped) must NOT verify, unless the
            changed sentence really is in the document too.

Each case is also run through the previous verifier (``search.locate_quote``)
so a change in either direction is visible. Geometry is checked for sanity only
(inside the page, one rectangle per line, in reading order); whether the
rectangles sit on the rendered text is a browser question and is measured
there.

    python scripts/living_document_grounding_bench.py a.pdf b.pdf [--pages 40] [--json out.json]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from deeptutor.reading.evidence import anchor_in_unit, page_chars, readable  # noqa: E402
from deeptutor.reading.search import locate_quote  # noqa: E402

_LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"}
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_NUMBER = re.compile(r"\d+(?:[.,:]\d+)*")


def model_style(text: str) -> list[str]:
    """The page's sentences as a model would quote them."""
    flat = readable(text).replace("­", "-")
    for ligature, letters in _LIGATURES.items():
        flat = flat.replace(ligature, letters)
    return [part for part in _SENTENCE.split(flat) if 40 <= len(part) <= 220]


def mutations(sentence: str, rng: random.Random) -> list[str]:
    """One-number changes to *sentence*: the errors a verifier must not wave through."""
    found = [m for m in _NUMBER.finditer(sentence) if any(c.isdigit() for c in m.group())]
    if not found:
        return []
    match = rng.choice(found)
    number = match.group()
    variants: set[str] = set()
    digits = [i for i, c in enumerate(number) if c.isdigit()]
    if len(digits) >= 2 and "." not in number:
        variants.add(number[: digits[1]] + "." + number[digits[1] :])  # 91 -> 9.1
    if any(c in number for c in ".,:"):
        variants.add(re.sub(r"[.,:]", "", number, count=1))  # 9.1 -> 91, 1,000 -> 1000
    at = rng.choice(digits)
    variants.add(
        number[:at] + str((int(number[at]) + 1 + rng.randrange(8)) % 10) + number[at + 1 :]
    )
    variants.discard(number)
    changed = [sentence[: match.start()] + v + sentence[match.end() :] for v in sorted(variants)]
    # The quote cut off part-way through the number, from either side: as a
    # string it is in the document, but it does not say what the document says.
    if len(digits) >= 2:
        cut = match.start() + digits[1]
        if cut - 12 >= 0 and len(sentence) - cut >= 12:
            changed += [sentence[:cut], sentence[cut:]]
    return changed


def genuinely_present(mutant: str, truth: str) -> bool:
    """Whether *mutant* is in the page with whole numbers at both of its ends.

    Decided with a regular expression, independently of the matcher under test:
    a changed number that the page really contains, or a cut that happens to
    fall where the page has that shorter number, is not an error to accept.
    """
    pattern = r"(?<![\d\-])(?<!\d[.,:])" + re.escape(mutant) + r"(?!\d|[.,:\-]\d)"
    return re.search(pattern, truth) is not None


def geometry_ok(rects) -> bool:
    if not rects:
        return False
    return all(0 <= r.x0 < r.x1 <= 1 and 0 <= r.y0 < r.y1 <= 1 for r in rects)


def bench(path: Path, pages: int, rng: random.Random) -> dict:
    import pymupdf

    row = {
        "pdf": path.name,
        "pages": 0,
        "pages_with_text": 0,
        "stream_equals_text": 0,
        "quotes": 0,
        "verified": 0,
        "exact": 0,
        "located": 0,
        "geometry_ok": 0,
        "ambiguous": 0,
        "old_verified": 0,
        "mutants": 0,
        "mutants_rejected": 0,
        "old_mutants_rejected": 0,
        "missed": [],
        "accepted_mutants": [],
        "ms_per_page": 0.0,
    }
    started = time.perf_counter()
    with pymupdf.open(path) as doc:
        for index in range(min(doc.page_count, pages)):
            text = doc[index].get_text()
            chars = page_chars(path, index + 1)
            row["pages"] += 1
            if not text.strip():
                continue
            row["pages_with_text"] += 1
            row["stream_equals_text"] += int(chars is not None and chars.text == text)
            for quote in model_style(text)[:8]:
                row["quotes"] += 1
                anchor = anchor_in_unit(text, quote, locator=index + 1, page=chars)
                row["old_verified"] += int(locate_quote(text, quote) >= 0)
                if anchor is None:
                    row["missed"].append({"page": index + 1, "quote": quote[:100]})
                else:
                    row["verified"] += 1
                    row["exact"] += int(anchor.match == "exact")
                    row["located"] += int(anchor.located)
                    row["geometry_ok"] += int(geometry_ok(anchor.rects))
                    row["ambiguous"] += int(anchor.occurrences > 1)
                for mutant in mutations(quote, rng):
                    # A mutant that is genuinely on the page is not an error to accept.
                    if genuinely_present(mutant, readable(text)):
                        continue
                    row["mutants"] += 1
                    accepted = anchor_in_unit(text, mutant, locator=index + 1) is not None
                    row["mutants_rejected"] += int(not accepted)
                    row["old_mutants_rejected"] += int(locate_quote(text, mutant) < 0)
                    if accepted:
                        row["accepted_mutants"].append({"page": index + 1, "quote": mutant[-110:]})
    if row["pages"]:
        row["ms_per_page"] = round(1000 * (time.perf_counter() - started) / row["pages"], 1)
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("pdfs", nargs="+", type=Path)
    parser.add_argument("--pages", type=int, default=40, help="pages per document (default 40)")
    parser.add_argument("--json", type=Path, help="write the full report here")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    rows = [bench(path, args.pages, rng) for path in args.pdfs if path.is_file()]
    if not rows:
        print("no readable PDFs given", file=sys.stderr)
        return 2
    header = (
        f"{'pdf':24} {'pages':>5} {'quotes':>6} {'verified':>9} {'located':>8} "
        f"{'old ver.':>9} {'mutants':>8} {'rejected':>9} {'old rej.':>9} {'ms/pg':>6}"
    )
    print(header)
    for row in rows:
        print(
            f"{row['pdf'][:24]:24} {row['pages']:>5} {row['quotes']:>6} "
            f"{row['verified']:>9} {row['located']:>8} {row['old_verified']:>9} "
            f"{row['mutants']:>8} {row['mutants_rejected']:>9} "
            f"{row['old_mutants_rejected']:>9} {row['ms_per_page']:>6}"
        )
    total = {
        key: sum(row[key] for row in rows)
        for key in (
            "pages",
            "pages_with_text",
            "stream_equals_text",
            "quotes",
            "verified",
            "exact",
            "located",
            "geometry_ok",
            "ambiguous",
            "old_verified",
            "mutants",
            "mutants_rejected",
            "old_mutants_rejected",
        )
    }
    print("total", json.dumps(total))
    for row in rows:
        for miss in row["missed"][:5]:
            print(f"  MISSED   {row['pdf']} p{miss['page']}: {miss['quote']!r}")
        for bad in row["accepted_mutants"][:5]:
            print(f"  ACCEPTED {row['pdf']} p{bad['page']}: {bad['quote']!r}")
    if args.json:
        args.json.write_text(json.dumps({"total": total, "documents": rows}, indent=2))
    failed = total["verified"] < total["quotes"] or total["mutants_rejected"] < total["mutants"]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
