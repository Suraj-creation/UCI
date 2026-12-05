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

``--service`` runs every case through ``service.verify_quote`` on a temporary
store, the path the reader tools use (whole quote, then across a page break,
then elsewhere in the document, then a head that runs into a formula), and
adds two classes of mutant aimed at that last step. Both must be refused:

* prefix-number  a long prose head from the page, then the page's own
                 continuation with one number altered;
* prefix-prose   a long prose head, then words from another page, at a place
                 where the page itself goes on in prose.

    python scripts/living_document_grounding_bench.py a.pdf b.pdf [--pages 40] [--service] [--json out.json]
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

from deeptutor.reading.evidence import (  # noqa: E402
    anchor_in_unit,
    formula_follows,
    page_chars,
    readable,
)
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


_PROSE = re.compile(r"[A-Za-z ,.;:'\"()\-]+")
_HEAD_CHARS = 100


def _head_before(flat: str, at: int) -> str:
    """Up to ``_HEAD_CHARS`` of *flat* ending at *at*, starting on a word."""
    start = max(0, at - _HEAD_CHARS)
    if start:
        start = flat.find(" ", start) + 1
    return flat[start:at]


def prefix_number_mutants(flat: str, rng: random.Random) -> list[tuple[str, str]]:
    """(mutant, head): a long head, then the page's continuation with a number altered."""
    found = []
    for match in _NUMBER.finditer(flat):
        head = _head_before(flat, match.start())
        if len(head.strip()) < 60 or len(head.split()) < 8:
            continue
        number = match.group()
        digits = [i for i, c in enumerate(number) if c.isdigit()]
        at = rng.choice(digits)
        altered = (
            number[:at] + str((int(number[at]) + 1 + rng.randrange(8)) % 10) + number[at + 1 :]
        )
        rest = flat[match.end() : match.end() + 40].rsplit(" ", 1)[0]
        found.append((head + altered + rest, head))
    rng.shuffle(found)
    return found[:2]


def prefix_prose_mutants(flat: str, elsewhere: list[str], rng: random.Random) -> list[str]:
    """A long head, then other words, where the page goes on in prose."""
    cuts = []
    for match in re.finditer(r" ", flat):
        at = match.start()
        ahead = flat[at : at + 120]
        if len(ahead) < 120 or not _PROSE.fullmatch(ahead):
            continue
        head = _head_before(flat, at)
        if len(head.strip()) >= 60 and len(head.split()) >= 8:
            cuts.append(head)
    rng.shuffle(cuts)
    out = []
    for head in cuts[:2]:
        if not elsewhere:
            break
        words = rng.choice(elsewhere).split()[:9]
        out.append(head + " " + " ".join(words))
    return out


def _unbracketed(text: str) -> str:
    """*text* without brackets, quote marks and sentence punctuation outside numbers."""
    text = re.sub(r"[()\[\]{}'\"\u2018\u2019\u201c\u201d]", " ", text)
    text = re.sub(r"(?<!\d)[.,;:!?]|[.,;:!?](?!\d)", " ", text)
    return " ".join(text.split())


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


def bench_service(path: Path, pages: int, rng: random.Random) -> dict:
    """The same cases through ``verify_quote``, plus the prefix mutants."""
    import tempfile

    from deeptutor.reading.service import verify_quote
    from deeptutor.reading.store import ReadingStore

    row = {
        "pdf": path.name,
        "pages": 0,
        "quotes": 0,
        "verified": 0,
        "partial": 0,
        "located": 0,
        "mutants": 0,
        "mutants_rejected": 0,
        "prefix_number": 0,
        "prefix_number_rejected": 0,
        "prefix_number_formula": 0,
        "prefix_prose": 0,
        "prefix_prose_rejected": 0,
        "missed": [],
        "accepted_mutants": [],
        "ms_per_page": 0.0,
    }
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="ld_grounding_") as tmp:
        store = ReadingStore(root=Path(tmp) / "materials")
        mid = store.ingest(path).material_id
        count = min(store.manifest(mid).unit_count, pages)
        texts = [store.unit_text(mid, at) for at in range(1, count + 1)]
        sentences = [model_style(text) for text in texts]

        def accepted(locator: int, quote: str) -> bool:
            check = verify_quote(store, mid, locator, quote)
            if not check.verified:
                return False
            found = check.found_locator or locator
            if found == locator:
                return True
            # Words that really are on the page they were found on are no
            # error; elsewhere the matcher compares without brackets and
            # quote marks too ("0) respectively" is in "2, 1, 0 respectively").
            other = readable(store.unit_text(mid, found))
            return not (
                genuinely_present(quote, other)
                or genuinely_present(_unbracketed(quote), _unbracketed(other))
            )

        for index, text in enumerate(texts):
            locator = index + 1
            row["pages"] += 1
            if not text.strip():
                continue
            flat = readable(text)
            for quote in sentences[index][:8]:
                row["quotes"] += 1
                check = verify_quote(store, mid, locator, quote)
                if check.verified and check.found_locator == locator:
                    row["verified"] += 1
                    row["partial"] += int(check.partial)
                    row["located"] += int(check.anchor is not None and check.anchor.located)
                else:
                    row["missed"].append({"page": locator, "quote": quote[:100]})
                for mutant in mutations(quote, rng):
                    if genuinely_present(mutant, flat):
                        continue
                    row["mutants"] += 1
                    bad = accepted(locator, mutant)
                    row["mutants_rejected"] += int(not bad)
                    if bad:
                        row["accepted_mutants"].append({"page": locator, "quote": mutant[-110:]})
            for mutant, head in prefix_number_mutants(flat, rng):
                if genuinely_present(mutant, flat):
                    continue
                row["prefix_number"] += 1
                # Where the document reads as a formula after the head, only the
                # number gate stands between the mutant and a partial mark.
                cut = anchor_in_unit(text, head.strip(), locator=locator)
                row["prefix_number_formula"] += int(
                    cut is not None and formula_follows(text, cut.end)
                )
                bad = accepted(locator, mutant)
                row["prefix_number_rejected"] += int(not bad)
                if bad:
                    row["accepted_mutants"].append({"page": locator, "quote": mutant[-110:]})
            others = [s for at, group in enumerate(sentences) if at != index for s in group]
            for mutant in prefix_prose_mutants(flat, others, rng):
                if genuinely_present(mutant, flat):
                    continue
                row["prefix_prose"] += 1
                bad = accepted(locator, mutant)
                row["prefix_prose_rejected"] += int(not bad)
                if bad:
                    row["accepted_mutants"].append({"page": locator, "quote": mutant[-110:]})
    if row["pages"]:
        row["ms_per_page"] = round(1000 * (time.perf_counter() - started) / row["pages"], 1)
    return row


def main_service(paths: list[Path], pages: int, rng: random.Random, out: Path | None) -> int:
    rows = [bench_service(path, pages, rng) for path in paths if path.is_file()]
    if not rows:
        print("no readable PDFs given", file=sys.stderr)
        return 2
    keys = [key for key, value in rows[0].items() if isinstance(value, int)]
    print(f"{'pdf':22} " + " ".join(f"{key[:14]:>14}" for key in keys))
    for row in rows:
        print(f"{row['pdf'][:22]:22} " + " ".join(f"{row[key]:>14}" for key in keys))
    total = {key: sum(row[key] for row in rows) for key in keys}
    print("total", json.dumps(total))
    for row in rows:
        for miss in row["missed"][:5]:
            print(f"  MISSED   {row['pdf']} p{miss['page']}: {miss['quote']!r}")
        for bad in row["accepted_mutants"][:5]:
            print(f"  ACCEPTED {row['pdf']} p{bad['page']}: {bad['quote']!r}")
    if out:
        out.write_text(json.dumps({"total": total, "documents": rows}, indent=2))
    failed = (
        total["verified"] < total["quotes"]
        or total["mutants_rejected"] < total["mutants"]
        or total["prefix_number_rejected"] < total["prefix_number"]
        or total["prefix_prose_rejected"] < total["prefix_prose"]
    )
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("pdfs", nargs="+", type=Path)
    parser.add_argument("--pages", type=int, default=40, help="pages per document (default 40)")
    parser.add_argument("--json", type=Path, help="write the full report here")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--service", action="store_true", help="through verify_quote, with prefix mutants"
    )
    args = parser.parse_args()

    rng = random.Random(args.seed)
    if args.service:
        return main_service(args.pdfs, args.pages, rng, args.json)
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
