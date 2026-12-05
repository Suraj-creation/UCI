"""Evidence anchors: is this quote in the unit, and exactly where?

One matcher answers both questions. Before this module the server decided
"verified" with a punctuation-blind comparison, and the browser then searched
its own text layer for the quote, three times over, taking the first hit. The
verdict and the highlight were computed separately and could disagree: a wrong
number verified ("9.1%" against "91%"), a hyphenated passage was refused though
it was on the page, and a repeated phrase lit up whichever copy came first.

The anchor produced here is the one description of a piece of evidence that
the rest of the system passes around:

* canonical: the unit (``locator``) and a character range in that unit's text,
  plus the source's own words with a little context on either side;
* derived: rectangles on the page, computed from the PDF's character boxes.

The range is what makes the rest derivable. For a PDF, a unit's stored text is
``page.get_text()`` and the character stream read here is the same text in the
same order, so a range in one indexes the other and geometry needs no second
search. When that does not hold, the anchor simply has no rectangles and says
so; nothing is guessed.

Matching has two levels, both of which leave numbers intact:

``exact``       the quote as the document writes it, tolerant only of what is
                not a difference in wording: case, whitespace and line breaks,
                ligatures and other compatibility forms, typographic quote and
                dash variants, soft hyphens, and a word hyphenated across a
                line end.
``normalised``  additionally ignores punctuation, except where it sits between
                two digits. "9.1" never matches "91"; "1,000" never matches
                "1000".

Pure functions over text, plus one lazily cached PyMuPDF read per page.
"""

from __future__ import annotations

from array import array
from dataclasses import dataclass
from functools import lru_cache
import logging
from pathlib import Path
import re
from typing import Any, Literal, Sequence
import unicodedata

from deeptutor.reading.models import Rect, TextPositionSelector, TextQuoteSelector, TextSelector

logger = logging.getLogger(__name__)

MatchLevel = Literal["exact", "normalised"]

# How much of the source to keep on either side of a match (W3C prefix/suffix).
CONTEXT_CHARS = 48
# A quote shorter than this identifies nothing.
MIN_QUOTE_CHARS = 3
# A near miss must share at least this much of the quote's head to be reported.
MIN_NEAR_CHARS = 12
MIN_NEAR_SHARE = 0.25
# A quote may run on to the next unit only across page furniture: what sits
# between its two halves must look like a page number, a running head or a
# footer, never like prose. That is a few short lines and nothing more.
FURNITURE_LINES = 4
FURNITURE_LINE_CHARS = 80

# Written as escapes throughout: several of these are invisible in an editor.
_ZERO_WIDTH = frozenset("\u200b\u200c\u200d\u2060\ufeff")
_SINGLE_QUOTES = frozenset("\u2018\u2019\u201a\u201b\u2032`\u00b4")
_DOUBLE_QUOTES = frozenset("\u201c\u201d\u201e\u201f\u2033\u00ab\u00bb")
# The soft hyphen (U+00AD) belongs with the hyphens, not with the invisible
# characters: many fonts map their hyphen glyph to it, so extracted text
# carries it inside words ("held\u00adout") and at a line end
# ("identi\u00ad\ncal"), where it must rejoin the word as a typed hyphen does.
_HYPHENS = frozenset("-\u00ad\u2010\u2011\u2012\u2212\ufe63\uff0d")
_DASHES = frozenset("\u2013\u2014\u2015")
_DASH = "\u2014"
_LINE_BREAKS = frozenset("\n\r\x0b\x0c\u2028\u2029")
_SOFT = frozenset(",;:.!?()[]{}'\"\u3001\u3002\u300c\u300d\u300e\u300f\u00b7")
_CJK = re.compile("[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3040-\u30ff]")
_EOL_HYPHEN = re.compile("(\\w)[-\u00ad\u2010\u2011]\\s*\\n\\s*(\\w)")
_EOL_NUMBER_HYPHEN = re.compile(r"(?<=\d)[-\u00ad\u2010\u2011]\s*\n\s*(?=\d)")
# Brackets and operators, beside which a space carries no wording. Sentence
# punctuation is deliberately absent: "1, 2" is a list and "1,2" may be a number.
_TIGHT = frozenset("()[]{}=+<>/|^\u2264\u2265\u2208\u00d7\u00f7")
_QUOTE_EDGES = " \t\r\n\u2026\"'\u201c\u201d\u2018\u2019\u00ab\u00bb"


@dataclass(frozen=True, slots=True)
class EvidenceAnchor:
    """Where a quote is: a character range in one unit, and its geometry."""

    locator: int
    start: int
    end: int
    # The document's own words for the range, as it writes them.
    text: str
    match: MatchLevel
    # Which match on this unit this is (1-based), out of how many.
    occurrence: int = 1
    occurrences: int = 1
    # Normalised 0..1, top-left origin, rotation applied. Empty when the unit
    # has no page geometry (a text material, a scan, an unreadable file).
    rects: tuple[Rect, ...] = ()
    prefix: str = ""
    suffix: str = ""
    # The rest of a quote that runs on to the next unit.
    continuation: "EvidenceAnchor | None" = None

    @property
    def located(self) -> bool:
        return bool(self.rects)

    @property
    def display_text(self) -> str:
        """The matched words as running text: line breaks and line-end hyphens undone."""
        parts = [readable(self.text)]
        if self.continuation is not None:
            parts.append(readable(self.continuation.text))
        return " ".join(part for part in parts if part)

    def selectors(self) -> tuple[TextSelector, ...]:
        """Portable selectors for a saved mark: the words, then the range."""
        return (
            TextQuoteSelector(exact=self.text[:2000], prefix=self.prefix, suffix=self.suffix),
            TextPositionSelector(start=self.start, end=self.end),
        )

    def to_metadata(self) -> dict[str, Any]:
        row: dict[str, Any] = {
            "locator": self.locator,
            "start": self.start,
            "end": self.end,
            "text": self.display_text,
            "match": self.match,
            "occurrence": self.occurrence,
            "occurrences": self.occurrences,
            "rects": [rect.to_list() for rect in self.rects],
        }
        if self.continuation is not None:
            row["continuation"] = {
                "locator": self.continuation.locator,
                "rects": [rect.to_list() for rect in self.continuation.rects],
            }
        return row


@dataclass(frozen=True, slots=True)
class NearMiss:
    """The head of a quote that is in the unit, and how the unit really continues."""

    matched: str
    continues: str


# --- comparison form --------------------------------------------------------


def _atoms(text: str) -> list[tuple[str, int]]:
    """Per-character canonical forms, each tagged with its source index."""
    atoms: list[tuple[str, int]] = []
    for index, char in enumerate(text):
        if char in _ZERO_WIDTH:
            continue
        if char in _LINE_BREAKS:
            atoms.append(("\n", index))
        elif char.isspace():
            atoms.append((" ", index))
        elif char in _SINGLE_QUOTES:
            atoms.append(("'", index))
        elif char in _DOUBLE_QUOTES:
            atoms.append(('"', index))
        elif char in _HYPHENS:
            atoms.append(("-", index))
        elif char in _DASHES:
            atoms.append((_DASH, index))
        else:
            # NFKC undoes ligatures and width variants; it can yield several
            # characters ("ﬃ" -> "ffi"), all of which map back to this one.
            for folded in unicodedata.normalize("NFKC", char).casefold():
                atoms.append((" " if folded.isspace() else folded, index))
    return atoms


def fold(text: str, *, loose: bool = False) -> tuple[str, Sequence[int]]:
    """The comparison form of *text*, with the source index of every character.

    ``loose`` also drops punctuation. Digits keep theirs in both forms: a
    separator between two digits, a range hyphen between two digits and a
    leading minus sign are never removed.
    """
    return _fold(text or "", loose)


@lru_cache(maxsize=2048)
def _fold(text: str, loose: bool) -> tuple[str, Sequence[int]]:
    # Cached: a page is folded once however many quotes are checked against
    # it, which is what keeps a whole-document search for a misplaced quote
    # cheap. The indices are packed (4 bytes each), so a cached page costs
    # about five times its text, and the cache covers a book of a thousand
    # pages at both levels. Callers treat the result as read-only.
    atoms = _atoms(text)
    count = len(atoms)
    out: list[str] = []
    origin: list[int] = []
    pending_space = False

    def emit(char: str, source: int) -> None:
        nonlocal pending_space
        if (
            pending_space
            and out
            and not (_CJK.match(out[-1]) and _CJK.match(char))
            # Space beside a bracket or an operator is typesetting: a book
            # prints "A (x) = f (x)" where a reader writes "A(x) = f(x)".
            and out[-1] not in _TIGHT
            and char not in _TIGHT
        ):
            out.append(" ")
            origin.append(source)
        pending_space = False
        out.append(char)
        origin.append(source)

    index = 0
    while index < count:
        char, source = atoms[index]
        before = atoms[index - 1][0] if index else ""
        after = atoms[index + 1][0] if index + 1 < count else ""
        if char in " \n":
            pending_space = True
        elif char == "-":
            ahead = index + 1
            while ahead < count and atoms[ahead][0] in " \n":
                ahead += 1
            resumes = atoms[ahead][0] if ahead < count else ""
            hanging = ahead > index + 1
            if not hanging and after.isdigit() and (before.isdigit() or not before.isalnum()):
                emit("-", source)  # a range, or a minus sign: part of the number
            elif hanging and before.isdigit() and resumes.isdigit():
                emit("-", source)  # a range the line broke after its hyphen
                index = ahead
                continue
            elif hanging and before.isalnum() and resumes.isalnum():
                # A hyphen is not a difference in wording. Hanging off a word it
                # goes together with the space or line break after it
                # ("self-sup-\nervised", "COVID-\n19"), so a quote that keeps
                # the break as a space compares the same.
                index = ahead
                continue
            # Otherwise only the hyphen goes: both spellings of a compound
            # compare as one run of letters.
        elif char == _DASH:
            if before.isdigit() and after.isdigit():
                emit("-", source)
            else:
                pending_space = True
        elif loose and char in _SOFT and not (before.isdigit() and after.isdigit()):
            pass
        else:
            emit(char, source)
        index += 1
    return "".join(out), array("I", origin)


def clean_quote(quote: str) -> str:
    """A model's quote without the wrapping it tends to add (quote marks, ellipses)."""
    text = str(quote or "").strip()
    previous = None
    while previous != text:
        previous = text
        text = text.strip(_QUOTE_EDGES)
        if text.startswith("..."):
            text = text[3:]
        if text.endswith("...") and not text.endswith("...."):
            text = text[:-3]
    return text.strip()


def readable(text: str) -> str:
    """Rejoin wrapped prose and keep the separator in a wrapped numeric range."""
    text = _EOL_NUMBER_HYPHEN.sub("-", text or "")
    return " ".join(_EOL_HYPHEN.sub(r"\1\2", text).split())


def _too_short(needle: str) -> bool:
    letters = sum(1 for char in needle if char.isalnum())
    floor = 2 if _CJK.search(needle) else MIN_QUOTE_CHARS
    return letters < floor


def _splits_number(haystack: str, at: int, end: int) -> bool:
    """Whether ``haystack[at:end]`` starts or stops part-way through a number.

    "reached 9" is in "reached 91%" as a string, and so are "1% on the test"
    and "version 2." (from "version 2.0"), but none of them says what the
    document says. In the comparison form a hyphen or separator next to a
    digit survives only as part of a number, so a match must not leave more
    of a number on the far side of its first or last character.
    """
    first, last = haystack[at], haystack[end - 1]
    before = haystack[at - 1] if at > 0 else ""
    after = haystack[end] if end < len(haystack) else ""
    if first.isdigit():
        if before.isdigit() or before == "-":
            return True
        if before in (".", ",", ":") and at > 1 and haystack[at - 2].isdigit():
            return True
    elif first in ".,:-" and before.isdigit() and haystack[at + 1 : at + 2].isdigit():
        return True
    if last.isdigit():
        if after.isdigit():
            return True
        if after in (".", ",", ":", "-") and haystack[end + 1 : end + 2].isdigit():
            return True
    elif last in ".,:-" and after.isdigit() and end > 1 and haystack[end - 2].isdigit():
        return True
    return False


def _positions(haystack: str, needle: str) -> list[int]:
    """Non-overlapping matches, preferring those that start and end on a word edge."""
    found: list[int] = []
    at = haystack.find(needle)
    while at >= 0:
        if not _splits_number(haystack, at, at + len(needle)):
            found.append(at)
        at = haystack.find(needle, at + len(needle))
    if not found:
        return found

    def whole(at: int) -> bool:
        end = at + len(needle)
        left = at == 0 or not (haystack[at - 1].isalnum() and needle[0].isalnum())
        right = end >= len(haystack) or not (haystack[end].isalnum() and needle[-1].isalnum())
        return left and right

    return [at for at in found if whole(at)] or found


def find_spans(text: str, quote: str) -> tuple[list[tuple[int, int]], MatchLevel | None]:
    """Every place *quote* appears in *text*, as source ranges, and at which level."""
    cleaned = clean_quote(quote)
    if not text or not cleaned:
        return [], None
    for level, loose in (("exact", False), ("normalised", True)):
        needle, _ = fold(cleaned, loose=loose)
        if not needle or _too_short(needle):
            continue
        haystack, origin = fold(text, loose=loose)
        spans = [
            (origin[at], origin[at + len(needle) - 1] + 1) for at in _positions(haystack, needle)
        ]
        if spans:
            return spans, level  # type: ignore[return-value]
    return [], None


def _longest_head(haystack: str, needle: str, floor: int) -> tuple[int, int, int] | None:
    """``(at, length, parted)``: the longest head of *needle* (longer than *floor*) in *haystack*.

    Shorter than the whole needle; ``length`` is snapped back to a space when
    the two part ways inside a word or a number, ``parted`` is where they part.
    """
    if len(needle) <= floor or not haystack:
        return None
    low, high, best = floor, len(needle) - 1, None
    while low <= high:  # prefix containment is monotonic
        middle = (low + high) // 2
        at = haystack.find(needle[:middle])
        if at >= 0:
            best = (at, middle)
            low = middle + 1
        else:
            high = middle - 1
    if best is None:
        return None
    at, length = best
    parted = length
    after = haystack[at + length : at + length + 1]
    if needle[length - 1].isalnum() and (needle[length].isalnum() or after.isalnum()):
        # The quote and the document part ways inside a word or a number
        # ("that" against "tied", "9.1" against "91"): the shared characters
        # are a coincidence, not shared wording.
        length = needle.rfind(" ", 0, length)
        if length < floor:
            return None
    return at, length, parted


def near_miss(text: str, quote: str) -> NearMiss | None:
    """The longest head of *quote* that is in *text*, and what the text says next.

    Reported to the model in place of a highlight: it can then quote the
    document as written. Never a reason to mark anything.
    """
    needle, _ = fold(clean_quote(quote), loose=True)
    haystack, origin = fold(text or "", loose=True)
    floor = max(MIN_NEAR_CHARS, int(len(needle) * MIN_NEAR_SHARE + 0.999))
    found = _longest_head(haystack, needle, floor)
    if found is None:
        return None
    at, length, _ = found
    start, end = origin[at], origin[at + length - 1] + 1
    return NearMiss(matched=readable(text[start:end]), continues=readable(text[end : end + 90]))


# --- a head that runs into a formula ------------------------------------------
#
# The one exception to "nothing is marked from a partial match". A statement
# that ends in a formula cannot be quoted so that it verifies: the text layer
# sets a fraction's numerator, bar and denominator on separate lines and out
# of order ("P(E|F) = P(E\nF)\nP(F)\n∩"), while a model writes the formula
# as it reads. So the words before the formula are marked, and only when all
# of this holds: the head is long and unique, the DOCUMENT turns into a
# formula right after it, and the quote's unchecked tail states no number and
# no word that the document does not print there.

# A head shorter than this identifies too little to be marked alone.
HEAD_MIN_CHARS = 60
HEAD_MIN_WORDS = 8
# How far after the head the document must read as a formula.
FORMULA_WINDOW = 120
# Relations, operators and the signs of set algebra and calculus.
_MATH_SIGNS = frozenset(
    "=\u2260\u2264\u2265<>\u2208\u2209\u2229\u222a\u00d7\u00f7|^\u03a3\u2211\u220f"
    "\u222b\u221a\u00b1\u221e\u2282\u2286\u2283\u2287\u2192\u21d2\u2202"
)
# A one-letter function or event applied to an argument: "P(E|F)", "f (x)".
_APPLIED = re.compile(r"(?<![A-Za-z])[A-Z]\s?\([^()\n]{1,24}\)")
# What a laid-out formula leaves behind: lines of a symbol or two ("i", "n", "j=").
_FRAGMENT_CHARS = 3
_NUMBER_TOKEN = re.compile(r"\d+(?:[.,:]\d+)*")


def formula_follows(text: str, end: int) -> bool:
    """Whether *text* reads as a formula within ``FORMULA_WINDOW`` characters after *end*.

    Judged on the document only, never on the quote: a sign of relation or
    set algebra, an applied function ("P(A|B)"), or two or more fragment
    lines of at most three characters (subscripts and limits set apart).
    """
    window = text[end : end + FORMULA_WINDOW]
    if any(char in _MATH_SIGNS for char in window) or _APPLIED.search(window):
        return True
    # Whole layout lines only: the first runs on from the head, the last may be cut.
    lines = [line.strip() for line in window.split("\n")[1:-1]]
    return sum(1 for line in lines if 0 < len(line) <= _FRAGMENT_CHARS) >= 2


_WORD = re.compile(r"[^\W\d_]{3,}")
# A LaTeX control word: a backslash and its letters ("\frac", "\sum").
_LATEX_COMMAND = re.compile(r"\\[A-Za-z]+")


def _run_at(value: str, at: int) -> str:
    """The run of letters and digits at *at*, or the one ending just before it."""
    if not 0 <= at < len(value) or not value[at].isalnum():
        at -= 1
    if not 0 <= at < len(value) or not value[at].isalnum():
        return ""
    start = end = at
    while start > 0 and value[start - 1].isalnum():
        start -= 1
    while end + 1 < len(value) and value[end + 1].isalnum():
        end += 1
    return value[start : end + 1]


def _parts_on_a_number(needle: str, haystack: str, at: int, parted: int) -> bool:
    """Whether quote and document part ways on a token holding a digit.

    "2x" against "3x", "B2y" against "B1y", "1/2" against "12" are different
    formulas; "1/2" against "1 2" (a fraction set on two lines) and "E2"
    against "E2" after a spacing difference are not.
    """
    if needle[parted : parted + 1] == "\\":
        # The quote starts a LaTeX command where they part ("= \frac{…}"
        # against the page's "= 1 P(E)…", a fraction in layout order): that is
        # notation, not a number the quote asserts. Its numbers are still
        # checked in the tail.
        return False
    mine, theirs = _run_at(needle, parted), _run_at(haystack, at + parted)
    return mine != theirs and any(char.isdigit() for char in mine + theirs)


def _tail_is_the_documents(tail: str, text: str, end: int) -> bool:
    """Whether *tail* can be the document's continuation after *end*, scrambled.

    A formula comes out of the text layer in layout order, so the tail is
    not compared in order. What it says must still be what the page prints:

    * every number of the tail is printed in the continuation (counted);
    * every word of three letters or more in the tail is a word of the
      continuation, so prose from elsewhere is not passed off as a formula.

    The continuation grows with the tail, which may run past the formula
    into the prose after it.

    LaTeX control words (``\\frac``, ``\\cap``, ``\\quad``, ``\\text``) are markup,
    not wording, and are dropped from the tail first: models write formulas in
    LaTeX about as often as in Unicode (two of four failed quotes in the first
    live book run), and a PDF never prints those words. Numbers are unaffected,
    and a word inside ``\\text{…}`` is still checked.
    """
    span = max(FORMULA_WINDOW, 2 * len(tail))
    window = unicodedata.normalize("NFKC", text[end : end + span]).casefold()
    said = _LATEX_COMMAND.sub(" ", unicodedata.normalize("NFKC", tail)).casefold()
    have: dict[str, int] = {}
    for number in _NUMBER_TOKEN.findall(window):
        have[number] = have.get(number, 0) + 1
    for number in _NUMBER_TOKEN.findall(said):
        if have.get(number, 0) <= 0:
            return False
        have[number] -= 1
    printed = set(_WORD.findall(window))
    return all(word in printed for word in _WORD.findall(said))


def anchor_head(
    text: str, quote: str, *, locator: int, page: PageChars | None = None
) -> tuple[EvidenceAnchor, str] | None:
    """The head of *quote* that is on the unit, when the rest runs into a formula.

    Returns the anchor of the head (the document's words, located like any
    anchor) and the quote's unchecked tail, or ``None`` unless every gate
    holds: the head is at least ``HEAD_MIN_CHARS`` characters and
    ``HEAD_MIN_WORDS`` words, ends on a word boundary, occurs once on the unit
    and does not cut a number; quote and document do not part ways on a
    token holding a digit (``_parts_on_a_number``); the document reads as a
    formula right after the head (``formula_follows``); and the tail says
    nothing the continuation does not print (``_tail_is_the_documents``:
    every number and every word of three letters or more is there).
    Both levels are tried, since spacing beside brackets folds away only in
    the exact one and punctuation only in the normalised one; the longer
    head wins.
    """
    cleaned = clean_quote(quote)
    if not text or not cleaned:
        return None
    best: tuple[int, int, int, MatchLevel] | None = None
    for level, loose in (("exact", False), ("normalised", True)):
        needle, needle_origin = fold(cleaned, loose=loose)
        haystack, origin = fold(text, loose=loose)
        if needle and needle in haystack and not _positions(haystack, needle):
            return None  # The full quote cuts a number at its boundary.
        found = _longest_head(haystack, needle, MIN_NEAR_CHARS)
        if found is None:
            continue
        first, length, parted = found
        if _parts_on_a_number(needle, haystack, first, parted):
            return None  # a different number where they part, at either level
        head = needle[:length].rstrip()
        at = haystack.find(head)
        if not head or at < 0 or haystack.find(head, at + 1) >= 0:
            continue  # absent or ambiguous: one place or none
        if _splits_number(haystack, at, at + len(head)):
            continue
        quote_end = needle_origin[len(head) - 1] + 1
        if best is None or quote_end > best[0]:
            best = (quote_end, origin[at], origin[at + len(head) - 1] + 1, level)  # type: ignore[assignment]
    if best is None:
        return None
    quote_end, start, end, level = best
    words = readable(text[start:end])
    tail = cleaned[quote_end:].strip()
    if len(words) < HEAD_MIN_CHARS or len(words.split()) < HEAD_MIN_WORDS:
        return None
    if not any(char.isalnum() for char in tail):
        return None
    if not formula_follows(text, end) or not _tail_is_the_documents(tail, text, end):
        return None
    head_words = text[start:end]
    anchor = EvidenceAnchor(
        locator=locator,
        start=start,
        end=end,
        text=head_words,
        match=level,
        rects=_rects_for(page, text, start, end, quote=head_words, occurrence=1, occurrences=1),
        prefix=text[max(0, start - CONTEXT_CHARS) : start],
        suffix=text[end : end + CONTEXT_CHARS],
    )
    return anchor, tail


# --- page geometry ----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PageChars:
    """One PDF page as the reader extracts it: text, and a box per character."""

    text: str
    # Normalised box per character of ``text``; None for line breaks.
    boxes: tuple[tuple[float, float, float, float] | None, ...]
    # Line index per character, so a range becomes one rectangle per line.
    lines: tuple[int, ...]


def page_chars(raw: Path | None, locator: int) -> PageChars | None:
    """Character geometry of one PDF page, or ``None`` when there is none to have."""
    if raw is None or locator < 1 or raw.suffix.lower() != ".pdf":
        return None
    try:
        stamp = raw.stat().st_mtime_ns
    except OSError:
        return None
    return _page_chars(str(raw), stamp, locator)


@lru_cache(maxsize=24)
def _page_chars(path: str, stamp: int, locator: int) -> PageChars | None:
    del stamp  # part of the cache key: a replaced file is read again
    try:
        import pymupdf

        with pymupdf.open(path) as doc:
            if locator > doc.page_count:
                return None
            page = doc[locator - 1]
            width, height = page.rect.width, page.rect.height
            if width <= 0 or height <= 0:
                return None
            # Character boxes are in unrotated page space; the reader draws the
            # rotated page.
            turn = page.rotation_matrix
            raw_page = page.get_text("rawdict", flags=pymupdf.TEXTFLAGS_TEXT)
            chars: list[str] = []
            boxes: list[tuple[float, float, float, float] | None] = []
            lines: list[int] = []
            line_index = 0
            for block in raw_page.get("blocks") or []:
                if block.get("type") != 0:
                    continue
                for line in block.get("lines") or []:
                    for span in line.get("spans") or []:
                        for char in span.get("chars") or []:
                            box = pymupdf.Rect(char["bbox"]) * turn
                            box.normalize()
                            chars.append(char["c"])
                            boxes.append(
                                (box.x0 / width, box.y0 / height, box.x1 / width, box.y1 / height)
                            )
                            lines.append(line_index)
                    chars.append("\n")
                    boxes.append(None)
                    lines.append(line_index)
                    line_index += 1
            return PageChars(text="".join(chars), boxes=tuple(boxes), lines=tuple(lines))
    except Exception:
        logger.warning("evidence: page geometry unavailable", exc_info=True)
        return None


def span_rects(page: PageChars, start: int, end: int) -> tuple[Rect, ...]:
    """One rectangle per line for ``page.text[start:end]``, in reading order."""
    by_line: dict[int, list[float]] = {}
    order: list[int] = []
    for index in range(max(0, start), min(end, len(page.boxes))):
        box = page.boxes[index]
        if box is None or page.text[index].isspace():
            continue
        line = page.lines[index]
        seen = by_line.get(line)
        if seen is None:
            by_line[line] = list(box)
            order.append(line)
        else:
            seen[0] = min(seen[0], box[0])
            seen[1] = min(seen[1], box[1])
            seen[2] = max(seen[2], box[2])
            seen[3] = max(seen[3], box[3])
    merged: list[list[float]] = []
    for line in order:
        box = by_line[line]
        last = merged[-1] if merged else None
        # The extractor sometimes splits one visual line in two; a highlight
        # with a seam in it reads as two marks.
        if last is not None and _same_visual_line(last, box):
            last[0], last[1] = min(last[0], box[0]), min(last[1], box[1])
            last[2], last[3] = max(last[2], box[2]), max(last[3], box[3])
        else:
            merged.append(box)
    rects = (Rect(*box).clamped() for box in merged)
    return tuple(rect for rect in rects if not rect.is_degenerate)


def _same_visual_line(a: list[float], b: list[float]) -> bool:
    overlap = min(a[3], b[3]) - max(a[1], b[1])
    shorter = min(a[3] - a[1], b[3] - b[1])
    gap = max(a[0], b[0]) - min(a[2], b[2])
    return shorter > 0 and overlap / shorter >= 0.6 and gap <= 0.02


def _rects_for(
    page: PageChars | None,
    text: str,
    start: int,
    end: int,
    *,
    quote: str = "",
    occurrence: int = 0,
    occurrences: int = 0,
) -> tuple[Rect, ...]:
    if page is None:
        return ()
    # The stored unit is the page text, optionally followed by image markers,
    # so the two share offsets.
    if text.startswith(page.text.rstrip()):
        return span_rects(page, start, end)
    # A page whose two extractions differ (seen on real pages: one odd glyph in
    # a figure label) does not share offsets, and they are not guessed at. The
    # same quote is matched on the page's own characters instead, and used only
    # if it is there the same number of times, so the n-th match is the n-th
    # match in both.
    if quote and occurrence:
        own, _ = find_spans(page.text, quote)
        if len(own) == occurrences:
            return span_rects(page, *own[occurrence - 1])
    return ()


def range_rects(page: PageChars | None, text: str, start: int, end: int) -> tuple[Rect, ...]:
    """Rectangles for ``text[start:end]`` of a stored unit, drawn as an anchor there would be.

    For a range named by an evidence id, with no quote to hand: the range's
    own words stand in for it, at the occurrence that is this range, so a page
    whose two extractions differ takes the same fallback as :func:`anchor_in_unit`.
    """
    words = text[start:end]
    spans, _ = find_spans(text, words) if words.strip() else ([], None)
    occurrence = next((n for n, span in enumerate(spans, start=1) if span == (start, end)), 0)
    return _rects_for(
        page, text, start, end, quote=words, occurrence=occurrence, occurrences=len(spans)
    )


# --- anchoring --------------------------------------------------------------


def anchor_in_unit(
    text: str,
    quote: str,
    *,
    locator: int,
    page: PageChars | None = None,
    occurrence: int = 1,
) -> EvidenceAnchor | None:
    """Anchor *quote* in one unit's *text*, or ``None`` when it is not there."""
    spans, level = find_spans(text, quote)
    if not spans or level is None:
        return None
    chosen = min(max(1, occurrence), len(spans))
    start, end = spans[chosen - 1]
    return EvidenceAnchor(
        locator=locator,
        start=start,
        end=end,
        text=text[start:end],
        match=level,
        occurrence=chosen,
        occurrences=len(spans),
        rects=_rects_for(
            page, text, start, end, quote=quote, occurrence=chosen, occurrences=len(spans)
        ),
        prefix=text[max(0, start - CONTEXT_CHARS) : start],
        suffix=text[end : end + CONTEXT_CHARS],
    )


def _is_furniture(fragment: str) -> bool:
    """Whether *fragment* could be page numbers and running heads, not prose."""
    lines = [line.strip() for line in fragment.splitlines() if line.strip()]
    if len(lines) > FURNITURE_LINES:
        return False
    return all(len(line) <= FURNITURE_LINE_CHARS for line in lines)


def anchor_across_units(
    text: str,
    next_text: str,
    quote: str,
    *,
    locator: int,
    page: PageChars | None = None,
    next_page: PageChars | None = None,
) -> EvidenceAnchor | None:
    """Anchor a quote that starts at the end of one unit and finishes on the next.

    Running heads and page numbers sit between the two halves, so the units are
    not simply joined. But two halves that merely both exist are not one
    passage: joined, they would read as a sentence the document never wrote.
    So the head must be the last prose of this unit and the rest the first
    prose of the next, with nothing but page furniture between them.
    """
    needle, _ = fold(clean_quote(quote), loose=True)
    haystack, origin = fold(text or "", loose=True)
    following, next_origin = fold(next_text or "", loose=True)
    if len(needle) < 2 * MIN_NEAR_CHARS or not haystack or not following:
        return None
    for cut in range(len(needle) - MIN_NEAR_CHARS, MIN_NEAR_CHARS - 1, -1):
        if needle[cut - 1] != " " and needle[cut : cut + 1] != " ":
            continue  # only split between words
        head, rest = needle[:cut].strip(), needle[cut:].strip()
        if len(head) < MIN_NEAR_CHARS or len(rest) < MIN_NEAR_CHARS:
            continue
        at = haystack.rfind(head)
        resumed = following.find(rest)
        if at < 0 or resumed < 0:
            continue
        if _splits_number(haystack, at, at + len(head)) or _splits_number(
            following, resumed, resumed + len(rest)
        ):
            continue
        start, end = origin[at], origin[at + len(head) - 1] + 1
        next_start, next_end = next_origin[resumed], next_origin[resumed + len(rest) - 1] + 1
        if not _is_furniture(text[end:]) or not _is_furniture(next_text[:next_start]):
            continue
        tail = EvidenceAnchor(
            locator=locator + 1,
            start=next_start,
            end=next_end,
            text=next_text[next_start:next_end],
            match="normalised",
            rects=_rects_for(next_page, next_text, next_start, next_end),
        )
        return EvidenceAnchor(
            locator=locator,
            start=start,
            end=end,
            text=text[start:end],
            match="normalised",
            rects=_rects_for(page, text, start, end),
            prefix=text[max(0, start - CONTEXT_CHARS) : start],
            suffix=next_text[next_end : next_end + CONTEXT_CHARS],
            continuation=tail,
        )
    return None


__all__ = [
    "CONTEXT_CHARS",
    "EvidenceAnchor",
    "MatchLevel",
    "NearMiss",
    "PageChars",
    "FORMULA_WINDOW",
    "HEAD_MIN_CHARS",
    "HEAD_MIN_WORDS",
    "anchor_across_units",
    "anchor_head",
    "anchor_in_unit",
    "clean_quote",
    "find_spans",
    "fold",
    "formula_follows",
    "near_miss",
    "page_chars",
    "range_rects",
    "readable",
    "span_rects",
]
