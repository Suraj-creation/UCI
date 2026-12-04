"""Recreate the living-document eval's 3-page test PDFs (``memory_textbook.pdf``).

The text is synthetic test text kept here as constants. ``--probability-notes``
writes the second PDF of the sources milestone instead (``probability_notes.pdf``,
a second source with its own text)::

    python scripts/make_living_document_fixture.py --out memory_textbook.pdf
    python scripts/make_living_document_fixture.py --out probability_notes.pdf --probability-notes
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PAGES: list[tuple[str, str]] = [
    (
        "Chapter 4: Memory Systems",
        "Human memory is not a single faculty. Psychologists distinguish several systems\n"
        "that store different kinds of information over different time scales. This chapter\n"
        "introduces the distinction between episodic and semantic memory, first proposed by\n"
        "Endel Tulving in 1972.\n",
    ),
    (
        "4.1 Episodic Memory",
        "Episodic memory is the memory of personally experienced events, tied to a\n"
        "particular time and place. When you remember your last birthday dinner, including\n"
        "where you sat and what was said, you are drawing on episodic memory. Episodic\n"
        "memories are encoded together with their context, which is why returning to a place\n"
        "can bring an event back to mind.\n",
    ),
    (
        "4.2 Semantic Memory",
        "Semantic memory is general knowledge about the world that is not tied to the\n"
        "occasion on which it was learned. Knowing that Paris is the capital of France is\n"
        "semantic memory. You rarely remember when or where you learned such a fact.\n"
        "Over time, repeated episodes can be distilled into semantic knowledge, a process\n"
        "sometimes called semanticization.\n",
    ),
]


# The second source of the sources milestone: three pages that share no wording
# with ``PAGES``, and a page 2 about a different subject, so a quote meant for
# one document does not verify in the other.
PROBABILITY_PAGES: list[tuple[str, str]] = [
    (
        "Chapter 1: Probability Basics",
        "Probability measures how likely an event is, on a scale from zero to one. This\n"
        "chapter introduces sample spaces, events and the rules for combining them,\n"
        "following the classical treatment that Kolmogorov gave in 1933.\n",
    ),
    (
        "1.2 Conditional Probability",
        "Conditional probability is the probability of an event given that another event has\n"
        "already occurred. It equals the probability of both events divided by the\n"
        "probability of the event that is given. Drawing a second red card from a deck, once\n"
        "a first red card is gone, is a conditional probability. Conditioning shrinks the\n"
        "sample space to the outcomes in which the given event holds.\n",
    ),
    (
        "1.3 Bayes Theorem",
        "Bayes theorem reverses a conditional probability: it expresses the probability of a\n"
        "cause given an observed effect in terms of the probability of the effect given the\n"
        "cause. A rare disease with an accurate test still produces mostly false alarms,\n"
        "because the prior probability of the disease is so small. Updating a prior belief\n"
        "with new evidence in this way is called Bayesian inference.\n",
    ),
]


def _sentences(text: str) -> list[str]:
    flat = " ".join(text.split())
    return [s.strip() + "." for s in flat.split(". ") if s.strip()] if flat else []


def build(out: Path, pages: list[tuple[str, str]] | None = None) -> list[str]:
    """Write the PDF; return the source sentences missing from its extracted text."""
    import pymupdf

    pages = PAGES if pages is None else pages
    doc = pymupdf.open()
    for heading, body in pages:
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 90), heading, fontname="hebo", fontsize=20)
        # One call per source line keeps the original line breaks.
        y = 130.0
        for line in body.splitlines():
            page.insert_text((72, y), line, fontname="helv", fontsize=11)
            y += 16
    doc.save(str(out))
    doc.close()
    extracted = pymupdf.open(str(out))
    pdf_text = " ".join(" ".join(p.get_text().split()) for p in extracted)
    extracted.close()
    missing = []
    for heading, body in pages:
        for sentence in [heading, *_sentences(body)]:
            flat = " ".join(sentence.rstrip(".").split())
            if flat not in pdf_text:
                missing.append(sentence)
    return missing


def build_probability_notes(out: Path) -> list[str]:
    """Write the sources milestone's second PDF (``probability_notes.pdf``); returns what is missing."""
    return build(out, PROBABILITY_PAGES)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="path of the PDF to write")
    parser.add_argument(
        "--probability-notes",
        action="store_true",
        help="write the second source (probability_notes.pdf) instead of the memory textbook",
    )
    args = parser.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pages = PROBABILITY_PAGES if args.probability_notes else PAGES
    missing = build(out, pages)
    total = sum(1 + len(_sentences(body)) for _, body in pages)
    print(f"check: {total - len(missing)}/{total} source sentences found in {out}")
    for sentence in missing:
        print(f"  missing: {sentence}", file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
