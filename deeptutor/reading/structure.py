"""Document structure: what kind of passage a match is, and which section holds it.

Search finds where words are; this module says what the place is. A concept
named in a chapter's introduction, stated in a bold run-in head two pages
later and used again in a worked solution is three matches that a reader tells
apart at a glance, and so must the model. Two things are derived here:

* **Kind** of a passage: ``statement`` (a run-in head such as "Bayes' Theorem
  If E1, E2, …" or "Definition 1 If E and F …", or a man page's bold term),
  ``definition`` (a sentence with a definitional cue), ``heading``,
  ``example`` (worked examples, solutions, proofs, remarks, exercises),
  ``contents`` (a contents or index page, a dot-leader line) or ``body``.
  The text proposes (cue words, line shapes); the page's typography confirms
  (a leading bold span, a line set in display type), read with PyMuPDF for
  the pages a search actually returns, never for the whole book.
* **Section** of a passage: the outline entry that contains it, with the
  character offset of its heading on its page, so two sections sharing a page
  are told apart.

It also records whether the material has any text at all once image markers
are set aside (:func:`text_extractable`): a scan ingested before image-only
PDFs were refused is stored as pages of ``[图片 N: …]`` markers, which nothing
can search or quote.

Everything is derived from what ingest stored and is cheap to recompute, so it
is persisted beside the content (``derived/structure-r<revision>-v<schema>.json``)
only to spare the next process the cost, and kept in memory in a small LRU
keyed by that file. Typography is computed lazily per page and added to the
file as it is learnt. All public functions are safe from a worker thread and
degrade to "" / None / empty for materials that are not PDFs.
"""

from __future__ import annotations

from bisect import bisect_right
from collections import OrderedDict
from dataclasses import dataclass
import json
import logging
from pathlib import Path
import re
import threading
from typing import TYPE_CHECKING, Any, Callable, Mapping, Sequence

from deeptutor.reading.evidence import clean_quote, find_spans, fold
from deeptutor.reading.models import OutlineEntry
from deeptutor.reading.page_labels import LabelRun, PageLabels, detect
from deeptutor.utils.document_images import strip_markers

if TYPE_CHECKING:  # pragma: no cover
    from deeptutor.reading.store import ReadingStore

logger = logging.getLogger(__name__)

# Bumped whenever the persisted shape or a rule that produced it changes, so a
# file written by older code is ignored rather than trusted.
SCHEMA = 2

KIND_LABELS: dict[str, str] = {
    "statement": "statement",
    "definition": "definition",
    "heading": "heading",
    "example": "worked example",
    "contents": "contents entry",
    "body": "text",
}
# Ranking order, most answer-bearing first. A worked solution that says "by
# Bayes' theorem" uses the theorem and so ranks below ordinary prose about it;
# a contents line only points elsewhere.
KINDS: tuple[str, ...] = ("statement", "definition", "heading", "body", "example", "contents")

# A run-in statement continues for at most this many lines of prose below its
# head. PyMuPDF's text blocks are not paragraphs (a statement's formula or a
# change of type starts a new block mid-sentence), so the bound is a count.
STATEMENT_LINES = 6
# A bold run with fewer letters than this is a list number or a symbol in a
# formula ("1.", "(E", a bold vector), not a head.
HEAD_LETTERS = 3
# Without typography a statement cue is trusted for this many lines below it.
TEXT_STATEMENT_LINES = 3
# A line longer than this is a paragraph set in bold, not a heading.
HEADING_CHARS = 120
# Pages looked back on for a worked example or exercise set that runs on.
CARRY_PAGES = 2

_CUE = r"(?:Definition|Theorem|Lemma|Corollary|Proposition|Axiom|Law|Principle|Rule)s?"
_EXAMPLE = r"(?:Example|Solution|Proof|Remark|Exercise)s?"
_NUMBER = r"(?:\d+(?:\.\d+)*|[IVXLC]+)"
# A bold head that is only the cue: "Definition 1", "Theorem 3 (Bayes)". Not
# "Theorem of total probability", which names a concept and is matched by the
# query itself, not by a cue.
_STATEMENT_HEAD = re.compile(
    rf"^(?:{_CUE}|{_CUE.upper()})(?:\s*{_NUMBER})?\s*(?:\([^)]*\))?\s*[.:]?$"
)
_EXAMPLE_HEAD = re.compile(
    rf"^(?:{_EXAMPLE}|{_EXAMPLE.upper()})(?:\s*{_NUMBER})?\s*(?:\([^)]*\))?\s*[.:]?$"
)
_ASIDE_HEAD = re.compile(r"^(?:Notes?|NOTES?|N\.\s?B\.)\s*(?:\d+)?\s*[.:]?$")
# Without typography a cue counts only where it plainly opens a block: numbered
# or followed by a colon or full stop ("Definition 2 Two events …").
_STATEMENT_LINE = re.compile(rf"^(?:{_CUE}|{_CUE.upper()})(?:\s+{_NUMBER}\s*[.:]?|\s*[.:])(?:\s|$)")
_EXAMPLE_LINE = re.compile(rf"^(?:{_EXAMPLE}|{_EXAMPLE.upper()})(?:\s+{_NUMBER})?\s*[.:]?(?:\s|$)")
# The outline deriver's heading shapes (``extract``): "13.5 Bayes' Theorem", "Chapter 7".
_NUMBERED_HEADING = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){1,3})\.?\s*([A-Z][^\n]{1,100})$")
_CHAPTER_LINE = re.compile(r"^chapter\s+(\d{1,3})(?:\s*[:.\-–—]?\s+([A-Za-z][^\n]{1,100}))?$", re.I)
_PAGE_REF = re.compile(r"^(\d{1,4}(?:\s*[-–]\s*\d{1,4})?|[ivxlc]{1,6})$", re.I)
_TRAILING_PAGE_REF = re.compile(r"(?:\.\s*){2,}\d{1,4}$|\s\d{1,4}$")
# A contents or index entry's dot leaders and page number: "Here Strings. . . . 27".
_LEADERS = re.compile(r"(?:\.\s*){3,}\d{1,4}\s*$")
_LEADERS_ONLY = re.compile(r"^(?:\.\s*){3,}\d{1,4}\s*$")
# An outline entry for a chapter, as the deriver labels it ("Chapter 7: Integrals").
_CHAPTER_TITLE = re.compile(r"^chapter\s+\d+\b", re.I)
# What a heading's title is once its number is set aside.
_LEADING_NUMBER = re.compile(
    r"^(?:chapter\s+\d+\s*[:.\-–—]?\s*|\d{1,2}(?:\.\d{1,2}){0,3}\.?\s*)", re.I
)
# Definitional cues. Before the term: "… is called a random variable". After
# it: "Variance is defined as …". The match must sit on the defined side.
_CUE_BEFORE_TERM = re.compile(
    r"\b(?:called|termed|known as|said to be|referred to as|we define|we call|we say|"
    r"is defined as|are defined as)\b"
)
_CUE_AFTER_TERM = re.compile(r"\b(?:is|are)\s+defined\b|^\W{0,3}(?:means|refers to)\b")
# The commonest definition has no cue word: the term opens its sentence and a
# copula follows ("Episodic memory is the memory of personally experienced
# events", "Semantic memory is general knowledge about the world"). Not when
# the copula takes a participle or an adverb, which describe rather than
# define ("Episodic memories are encoded together with …", "X is not …").
# English only, like the cues above. Seen live: with no definition recognised,
# "explain X while showing me the passage" marked the section heading 3 of 3.
_EVALUATIVE = frozenset(
    "common rare important useful easy difficult hard true false possible impossible "
    "necessary clear different similar equal same independent dependent valid invalid "
    "simple complex large small good bad better best worse known unknown likely unlikely".split()
)
_COPULAR_DEFINITION = re.compile(
    r"^\W{0,3}(?:is|are)\s+(?!(?:not|also|often|usually|then|now|thus|therefore|"
    r"always|never|only|very|so|more|most|less|still|just)\b)[a-z]+\b(?<!ed)(?<!ing)"
)
_SENTENCE_END = re.compile(r"[.?!](?=\s|$)")
# How far a sentence is followed in either direction from the match.
_SENTENCE_REACH = 300
# A heading this close to its page's top has only furniture above it.
_FURNITURE_LINES = 3
_FURNITURE_CHARS = 80


@dataclass(frozen=True, slots=True)
class SectionSpan:
    """One outline entry with where its heading is and how far it runs."""

    title: str
    level: int
    locator: int
    # Character offset of the heading in that page's unit text (0 if not found).
    offset: int
    # The last page of the section (inclusive): before the next entry of the
    # same or a shallower level, or that entry's page when its heading starts
    # below other text on the page.
    end_locator: int


@dataclass(frozen=True, slots=True)
class PageLayout:
    """The typography of one PDF page, by line of its stored text.

    Line ``i`` is line ``i`` of the unit text: the page's character stream has
    one line per layout line, and ingest only appends image markers after it.
    """

    lines: int
    # Lines set in display type (mostly bold, or larger than the body).
    strong: frozenset[int]
    # Lines that open with a bold run followed by roman text: line -> run length.
    leads: Mapping[int, int]

    def to_json(self) -> dict[str, Any]:
        return {
            "n": self.lines,
            "strong": sorted(self.strong),
            "leads": sorted([line, length] for line, length in self.leads.items()),
        }

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> "PageLayout":
        return cls(
            lines=int(data["n"]),
            strong=frozenset(int(at) for at in data["strong"]),
            leads={int(line): int(length) for line, length in data["leads"]},
        )


class PageText:
    """One unit's text cut into lines, with each line's offset."""

    __slots__ = ("text", "lines", "starts", "_shapes")

    def __init__(self, text: str) -> None:
        self.text = text or ""
        self.lines = self.text.split("\n")
        starts: list[int] = []
        at = 0
        for line in self.lines:
            starts.append(at)
            at += len(line) + 1
        self.starts = starts
        self._shapes: dict[int, str] = {}

    def line_at(self, offset: int) -> int:
        return max(0, bisect_right(self.starts, offset) - 1)

    def plain(self, index: int) -> str:
        return " ".join(self.lines[index].split()) if 0 <= index < len(self.lines) else ""

    def shape(self, index: int) -> str:
        """What a line looks like from its text alone (cached per line).

        ``contents`` (an entry with its page number), ``heading`` (numbered or a
        chapter opener), ``statement`` / ``example`` (a cue opens it), or "".
        """
        cached = self._shapes.get(index)
        if cached is not None:
            return cached
        line = self.plain(index)
        after = self.plain(index + 1)
        shape = ""
        if _LEADERS.search(line) or (line and _LEADERS_ONLY.match(after)):
            shape = "contents"
        elif _NUMBERED_HEADING.match(line) or _CHAPTER_LINE.match(line):
            shape = "contents" if _PAGE_REF.match(after) else "heading"
        elif _EXAMPLE_LINE.match(line):
            shape = "example"
        elif _STATEMENT_LINE.match(line):
            shape = "statement"
        self._shapes[index] = shape
        return shape


# --- kinds (pure) -------------------------------------------------------------


def query_key(query: str) -> str:
    """The comparison form a heading's title is held against."""
    return fold(clean_quote(query), loose=True)[0].strip()


def _title_key(line: str) -> str:
    return fold(_LEADING_NUMBER.sub("", line), loose=True)[0].strip()


def classify(
    page: PageText,
    start: int,
    end: int,
    *,
    layout: PageLayout | None = None,
    contents_page: bool = False,
    key: str = "",
    carried: Callable[[], bool] | None = None,
) -> tuple[str, int]:
    """The kind of the passage ``page.text[start:end]`` and its strength.

    Strength orders passages of one kind, 0 first: a statement whose bold head
    is the query (``key``), then one whose head contains it or is a cue
    ("Definition 1"), then (2) the rest of a paragraph under any other run-in
    head; a heading whose title is the query before one that merely contains it. ``carried`` says whether
    the previous page ends inside a worked example (asked only when nothing
    on this page above the passage says otherwise).
    """
    index = page.line_at(start)
    if contents_page or page.shape(index) == "contents":
        return "contents", 0
    typed = layout is not None and index < layout.lines
    found = _typed(page, layout, index, start, key) if typed else _untyped(page, index, key)
    if found is not None:
        return found
    if _in_example(page, index, layout if typed else None, carried):
        return "example", 0
    # A heading line ends a sentence even without a full stop: the definition
    # under "4.1 Episodic Memory" opens its own sentence.
    index_of = page.line_at(start)
    floor = (
        page.starts[index_of]
        if index_of > 0
        and (
            page.shape(index_of - 1) == "heading"
            or (typed and layout is not None and (index_of - 1) in layout.strong)
        )
        else 0
    )
    if _definitional(page.text, start, max(end, start + 1), floor=floor):
        return "definition", 0
    return "body", 0


def _heading(page: PageText, index: int, key: str) -> tuple[str, int]:
    return "heading", 0 if key and _title_key(page.plain(index)) == key else 1


def _letters(text: str) -> int:
    return sum(1 for char in text if char.isalpha())


def _head(page: PageText, layout: PageLayout, at: int) -> str | None:
    """The bold words opening line *at* when it is a head, else None.

    A head is a whole line in display type or a run-in head's bold run. Bold
    list numbers and formula symbols ("1.", "(E", a bold vector) are not.
    """
    if at >= layout.lines:
        return None
    if layout.leads.get(at):
        words = " ".join(page.lines[at][: layout.leads[at]].split())
    elif at in layout.strong:
        words = page.plain(at)
    else:
        return None
    return words if _letters(words) >= HEAD_LETTERS else None


def _typed(
    page: PageText, layout: PageLayout, index: int, start: int, key: str
) -> tuple[str, int] | None:
    own = _head(page, layout, index)
    # A line in display type is a heading, unless roman text follows its bold
    # run: then it is a run-in head however short the rest ("shift [n]" is
    # mostly bold, and is a man page's entry for shift, not a heading).
    if own is not None and index in layout.strong and not layout.leads.get(index):
        if _EXAMPLE_HEAD.match(own):
            return "example", 0
        if _STATEMENT_HEAD.match(own):
            return "statement", 1
        return _heading(page, index, key) if len(own) <= HEADING_CHARS else None
    found = _run_in_head(page, layout, index)
    if found is None:
        return None
    head, bold = found
    if _EXAMPLE_HEAD.match(bold):
        return "example", 0
    if head in layout.strong and not layout.leads.get(head):
        return ("statement", 1) if _STATEMENT_HEAD.match(bold) else None
    if head == index and start < page.starts[index] + layout.leads[head]:
        # A head that is the query names the concept ("Bayes' Theorem If …");
        # one that only contains it ("Zero Vector A vector whose …" for
        # "vector") names something narrower.
        return "statement", 0 if key and _title_key(bold) == key else 1
    if _STATEMENT_HEAD.match(bold):
        return "statement", 1
    # The rest of a run-in paragraph whose head names something ("Bayes'
    # Theorem", "Property 1", a man page's term): a passage quoted from it
    # without its head is still that statement. It says nothing about what
    # the query names, so search ranks it with prose (strength 2). A note is
    # an aside, not a statement.
    return None if _ASIDE_HEAD.match(bold) else ("statement", 2)


def _run_in_head(page: PageText, layout: PageLayout, index: int) -> tuple[int, str] | None:
    """(line, bold words) of the head line *index* belongs to, or None.

    The nearest head at or above it, within ``STATEMENT_LINES`` lines of
    prose. The Bayes statement is the sixth line of its block, and Definition
    7's formula starts a new block mid-definition, so neither the block's
    first line nor its end bounds the statement.
    """
    prose = 0
    for at in range(index, -1, -1):
        bold = _head(page, layout, at)
        if bold is not None:
            return at, bold
        if at != index and _letters(page.lines[at]) >= HEAD_LETTERS:
            prose += 1
            if prose >= STATEMENT_LINES:
                return None
    return None


def statement_head_at(
    page: PageText, layout: PageLayout | None, start: int
) -> tuple[int, str] | None:
    """(offset of its line, bold words) of the statement head the passage at *start* is under.

    The same scan as the kind: the run-in head above ("Bayes’ Theorem",
    "Definition 1", a man page's term) or a whole line that is only a cue
    ("Theorem 1"). None for an example or a note, for a line in display type
    that is a heading, and without typography.
    """
    if layout is None:
        return None
    index = page.line_at(start)
    if index >= layout.lines:
        return None
    found = _run_in_head(page, layout, index)
    if found is None:
        return None
    line, bold = found
    if _EXAMPLE_HEAD.match(bold) or _ASIDE_HEAD.match(bold):
        return None
    if line in layout.strong and not layout.leads.get(line) and not _STATEMENT_HEAD.match(bold):
        return None
    return page.starts[line], bold


def _untyped(page: PageText, index: int, key: str) -> tuple[str, int] | None:
    shape = page.shape(index)
    if shape == "heading":
        return _heading(page, index, key)
    for at in range(index, max(-1, index - TEXT_STATEMENT_LINES - 1), -1):
        shape = page.shape(at)
        if shape == "statement":
            return "statement", 1
        if shape in ("example", "heading"):
            return None
    return None


def _in_example(
    page: PageText,
    index: int,
    layout: PageLayout | None,
    carried: Callable[[], bool] | None = None,
) -> bool:
    """Whether the line lies in a worked example: below an example cue, before
    the next heading or statement, or at the top of a page that continues one.
    Generous on purpose: a solution or an exercise set runs on for paragraphs,
    and across pages, with nothing to mark them."""
    for at in range(index, -1, -1):
        shape = page.shape(at)
        if shape == "example":
            return True
        if shape in ("heading", "statement"):
            return False
        if layout is not None:
            head = _head(page, layout, at)
            if head is not None:
                return bool(_EXAMPLE_HEAD.match(head))
    return bool(carried and carried())


def ends_in_example(previous: Sequence[str]) -> bool:
    """Whether the page before a page ends inside a worked example.

    *previous* holds the preceding pages' texts, nearest last; each may in
    turn continue an example from the one before it. Text cues only: the
    pages before a hit are not laid out.
    """
    carried = False
    for text in previous:
        page = PageText(text)
        carried = _in_example(page, len(page.lines) - 1, None, lambda state=carried: state)
    return carried


def _definitional(text: str, start: int, end: int, *, floor: int = 0) -> bool:
    """A definitional cue in the match's sentence, with the match on the defined side.

    ``floor`` is where the sentence cannot start before (the line after a heading).
    """
    reach = text[max(0, floor, start - _SENTENCE_REACH) : start]
    ends = list(_SENTENCE_END.finditer(reach))
    if ends:
        reach = reach[ends[-1].end() :]
    before = " ".join(reach.split()).lower()
    ahead = text[end : end + _SENTENCE_REACH]
    stop = _SENTENCE_END.search(ahead)
    after = " ".join((ahead[: stop.start()] if stop else ahead).split()).lower()
    if _CUE_BEFORE_TERM.search(before) or _CUE_AFTER_TERM.search(after):
        return True
    # The term opens its sentence: nothing before it but a bullet, a number or
    # an article ("A pipeline is a sequence of simple commands").
    opens = not re.sub(r"[\W\d]+", "", re.sub(r"^\W*(?:a|an|the)(?:\s+|$)", "", before))
    if not opens:
        return False
    if _copular(after):
        return True
    # A marked sentence that is itself the definition ("Episodic memory is the
    # memory of …" quoted whole): the copula falls inside the passage.
    own = " ".join(text[start:end].split()).lower()
    split = re.search(r"\s(?:is|are)\s", own)
    return (
        bool(split)
        and len(own[: split.start()].split()) <= 6
        and _copular(own[split.start() :].strip())
    )


def _copular(after: str) -> bool:
    """Whether *after* ("is …"/"are …") predicates a definition of what precedes it."""
    if not _COPULAR_DEFINITION.match(after):
        return False
    # The predicate must name something: an article ("is the memory of …"),
    # or at least four words not opening with a judgement ("is general
    # knowledge about the world", not "are common" or "is important here").
    predicate = after.split()[1:]
    if predicate and predicate[0] in ("a", "an", "the"):
        return True
    return len(predicate) >= 4 and predicate[0] not in _EVALUATIVE


def sentence_start(page: PageText, layout: PageLayout | None, start: int) -> int:
    """Where the sentence holding *start* begins; a heading line ends a sentence.

    Snippets of definitions start here: a model quotes a snippet's first words,
    and live it quoted "4.1 Episodic Memory" from a snippet that opened on the
    heading above the definition.
    """
    index = page.line_at(start)
    floor = 0
    if index > 0 and (
        page.shape(index - 1) == "heading"
        or (layout is not None and index - 1 < layout.lines and (index - 1) in layout.strong)
    ):
        floor = page.starts[index]
    lower = max(floor, start - _SENTENCE_REACH)
    ends = list(_SENTENCE_END.finditer(page.text, lower, start))
    if ends:
        begin = ends[-1].end()
    elif floor:
        begin = floor
    else:
        begin = page.starts[index]
    while begin < start and page.text[begin].isspace():
        begin += 1
    return begin


def is_contents_page(text: str) -> bool:
    """A contents or index page: entries followed by page numbers.

    The outline deriver's rule (two or more numbered entries with a page
    number after them) plus dot leaders, which set each entry's number on the
    entry's own line or the next: "3.6.5 / Here Documents. . . . 26".
    """
    lines = [" ".join(line.split()) for line in (text or "").splitlines() if line.strip()]
    listed = leaders = 0
    for index, line in enumerate(lines):
        if _LEADERS.search(line):
            leaders += 1
        after = lines[index + 1] if index + 1 < len(lines) else ""
        heading = _NUMBERED_HEADING.match(line)
        chapter = _CHAPTER_LINE.match(line)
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
        if _PAGE_REF.match(after) or _TRAILING_PAGE_REF.search(title):
            listed += 1
    return listed >= 2 or leaders >= 3


# --- typography ---------------------------------------------------------------

# PyMuPDF is not safe to drive from several threads at once.
_PDF_LOCK = threading.Lock()


def _layouts_from_pdf(raw: Path, texts: Mapping[int, str]) -> dict[int, PageLayout | None]:
    """Lay out the given pages; ``None`` where the page's stream is not its stored text."""
    from deeptutor.reading.extract import line_typography

    found: dict[int, PageLayout | None] = {}
    try:
        import pymupdf

        with _PDF_LOCK, pymupdf.open(raw) as doc:
            for locator, text in texts.items():
                if not 1 <= locator <= doc.page_count:
                    found[locator] = None
                    continue
                try:
                    typed = line_typography(doc[locator - 1])
                except Exception:
                    logger.info("structure: page %s of %s unreadable", locator, raw.name)
                    continue
                stream = "".join(line.text + "\n" for line in typed)
                # The stored unit is the page's text plus image markers at its
                # tail. When the two extractions differ (one odd glyph in a
                # figure label is enough), line numbers cannot be trusted.
                if not text.startswith(stream.rstrip()):
                    found[locator] = None
                    continue
                found[locator] = PageLayout(
                    lines=len(typed),
                    strong=frozenset(at for at, line in enumerate(typed) if line.strong),
                    leads={at: line.lead for at, line in enumerate(typed) if line.lead},
                )
    except Exception:
        logger.info("structure: page typography unavailable for %s", raw.name, exc_info=True)
    return found


# --- sections (pure) ----------------------------------------------------------


def _at_line_start(text: str, at: int) -> bool:
    return not text[text.rfind("\n", 0, at) + 1 : at].strip()


def heading_offset(text: str, title: str) -> int:
    """Where *title*'s heading is in a page's text, 0 when it cannot be found.

    Tried in order: the title as written, then without the space between its
    number and its words (some books set them as separate runs), then its words
    alone, preferring each time a match that opens a line, since the same words
    also occur in sentences and running heads.
    """
    if not text or not title:
        return 0
    words = _LEADING_NUMBER.sub("", title).strip()
    number = title[: len(title) - len(words)].strip()
    chapter = re.match(r"chapter\s+(\d+)", number, re.I)
    tries = [title]
    if number and words and not chapter:
        tries.append(number.rstrip(".") + words)
    if chapter:
        tries.append(f"Chapter {chapter.group(1)}")
    if words:
        tries.append(words)
    fallback = None
    for attempt in tries:
        spans, _ = find_spans(text, attempt)
        for start, _end in spans:
            if _at_line_start(text, start):
                return start
        if spans and fallback is None:
            fallback = spans[0][0]
    return fallback or 0


def _above_is_furniture(text: str, offset: int) -> bool:
    lines = [line for line in text[:offset].splitlines() if line.strip()]
    return len(lines) <= _FURNITURE_LINES and all(
        len(line.strip()) <= _FURNITURE_CHARS for line in lines
    )


def build_sections(
    entries: Sequence[OutlineEntry], units: Sequence[str]
) -> tuple[SectionSpan, ...]:
    """Section spans for outline *entries* over the unit texts (locator = index + 1)."""
    count = len(units)
    placed: list[tuple[int, int, int, OutlineEntry]] = []
    for order, entry in enumerate(entries):
        if entry.synthesised or not 1 <= entry.locator <= count:
            continue
        # A chapter opener heads its page even when its type is laid out last
        # in the text stream (as the outline deriver also assumes): otherwise
        # it would close the sections that its own page opens.
        if _CHAPTER_TITLE.match(entry.title):
            offset = 0
        else:
            offset = heading_offset(units[entry.locator - 1], entry.title)
        placed.append((entry.locator, offset, order, entry))
    placed.sort(key=lambda row: (row[0], row[1], row[2]))
    spans: list[SectionSpan] = []
    for index, (locator, offset, _order, entry) in enumerate(placed):
        end = count
        for later_locator, later_offset, _, later in placed[index + 1 :]:
            if later.level <= entry.level:
                top = _above_is_furniture(units[later_locator - 1], later_offset)
                end = later_locator - 1 if top else later_locator
                break
        spans.append(
            SectionSpan(
                title=entry.title,
                level=entry.level,
                locator=locator,
                offset=offset,
                end_locator=max(locator, end),
            )
        )
    return tuple(spans)


def section_in(spans: Sequence[SectionSpan], locator: int, offset: int) -> SectionSpan | None:
    """The deepest of *spans* (in document order) open at (locator, offset).

    A section opens at its heading and is closed by the next heading of the
    same or a shallower level, including one earlier on the same page: on a
    page where 9.5.3 ends and Chapter 10 begins, a passage below the chapter
    heading is in Chapter 10, not in 9.5.3 though both touch the page.
    """
    open_: list[SectionSpan] = []
    for span in spans:
        if (span.locator, span.offset) > (locator, offset):
            break
        while open_ and open_[-1].level >= span.level:
            open_.pop()
        open_.append(span)
    while open_ and open_[-1].end_locator < locator:
        open_.pop()
    return open_[-1] if open_ else None


# --- derived data: memory and disk ------------------------------------------------


class _Derived:
    """Everything derived for one (content, revision), loaded and saved as one file."""

    def __init__(self, path: Path, fingerprint: tuple[int, int], is_pdf: bool) -> None:
        self.key = f"{path}|{fingerprint[0]}|{fingerprint[1]}"
        self.path = path
        self.fingerprint = fingerprint
        self.is_pdf = is_pdf
        self.labels: PageLabels | None = None
        self.outline: tuple[OutlineEntry, ...] | None = None
        self.sections: tuple[SectionSpan, ...] | None = None
        self.contents: frozenset[int] | None = None
        self.text_extractable: bool | None = None
        self.pages: dict[int, PageLayout | None] = {}
        self.lock = threading.Lock()  # state; held only to read or publish
        # One computation of each part at a time; separate, so labels never
        # wait behind an outline derivation (PyMuPDF work shares _PDF_LOCK).
        self.computing_pages = threading.Lock()
        self.computing_outline = threading.Lock()
        self.computing_layouts = threading.Lock()
        self.write = threading.Lock()

    def load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        except (OSError, ValueError):
            logger.info("structure: ignoring unreadable %s", self.path, exc_info=True)
            return
        try:
            if data.get("schema") != SCHEMA or tuple(data.get("fingerprint") or ()) != (
                self.fingerprint
            ):
                return
            if data.get("labels") is not None:
                self.labels = PageLabels(
                    runs=tuple(LabelRun(*map(int, run)) for run in data["labels"])
                )
            if data.get("outline") is not None:
                self.outline = tuple(
                    OutlineEntry(locator=int(at), level=int(level), title=str(title))
                    for at, level, title in data["outline"]
                )
            if data.get("sections") is not None:
                self.sections = tuple(
                    SectionSpan(str(title), int(level), int(at), int(offset), int(end))
                    for title, level, at, offset, end in data["sections"]
                )
            if data.get("contents") is not None:
                self.contents = frozenset(int(at) for at in data["contents"])
            # Absent from files written before it was recorded: computed then.
            if data.get("text_extractable") is not None:
                self.text_extractable = bool(data["text_extractable"])
            for key, value in (data.get("pages") or {}).items():
                self.pages[int(key)] = PageLayout.from_json(value) if value else None
        except (TypeError, ValueError, KeyError):
            logger.info("structure: ignoring malformed %s", self.path, exc_info=True)
            self.labels = self.outline = self.sections = self.contents = None
            self.text_extractable = None
            self.pages = {}

    def save(self) -> None:
        from deeptutor.services.file_io import atomic_write_text

        with self.lock:
            data = {
                "schema": SCHEMA,
                "fingerprint": list(self.fingerprint),
                "labels": None
                if self.labels is None
                else [[run.first, run.last, run.offset] for run in self.labels.runs],
                "outline": None
                if self.outline is None
                else [[entry.locator, entry.level, entry.title] for entry in self.outline],
                "sections": None
                if self.sections is None
                else [
                    [span.title, span.level, span.locator, span.offset, span.end_locator]
                    for span in self.sections
                ],
                "contents": None if self.contents is None else sorted(self.contents),
                "text_extractable": self.text_extractable,
                "pages": {
                    str(at): (layout.to_json() if layout else None)
                    for at, layout in sorted(self.pages.items())
                },
            }
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        try:
            with self.write:
                atomic_write_text(self.path, text)
        except OSError:
            # Derived data is a cache: a read-only store still searches.
            logger.info("structure: could not persist %s", self.path, exc_info=True)


# Keyed by the derived file's path (store root, content id, revision, schema)
# and the content's size, so aliases of one content share an entry and two
# stores never do.
_CACHE_SIZE = 32
_CACHE: "OrderedDict[str, _Derived]" = OrderedDict()
_CACHE_LOCK = threading.Lock()
# Unit texts of the materials searched last. Reading a 540-page book through
# the store costs a manifest and a catalog lookup per page (tens of
# milliseconds a search); held here, a search touches no disk. A few books
# at most, since each is a megabyte or two.
_TEXTS_SIZE = 4
_TEXTS: "OrderedDict[str, tuple[str, ...]]" = OrderedDict()


def _derived(store: "ReadingStore", material_id: str) -> _Derived:
    manifest = store.manifest(material_id)
    path = store.derived_dir(material_id) / f"structure-r{manifest.revision}-v{SCHEMA}.json"
    entry = _Derived(
        path, (manifest.unit_count, manifest.char_count), manifest.render_mode == "pdf"
    )
    key = entry.key
    with _CACHE_LOCK:
        cached = _CACHE.get(key)
        if cached is not None:
            _CACHE.move_to_end(key)
            return cached
    entry.load()
    with _CACHE_LOCK:
        # Another thread may have loaded it meanwhile; keep the first.
        existing = _CACHE.get(key)
        if existing is not None:
            _CACHE.move_to_end(key)
            return existing
        _CACHE[key] = entry
        while len(_CACHE) > _CACHE_SIZE:
            _CACHE.popitem(last=False)
    return entry


def clear_cache() -> None:
    """Forget what is held in memory (the files stay)."""
    with _CACHE_LOCK:
        _CACHE.clear()
        _TEXTS.clear()


def unit_texts(store: "ReadingStore", material_id: str) -> tuple[str, ...]:
    """Every unit's text in locator order (index = locator - 1), held for recent materials."""
    key = _derived(store, material_id).key
    with _CACHE_LOCK:
        texts = _TEXTS.get(key)
        if texts is not None:
            _TEXTS.move_to_end(key)
            return texts
    texts = tuple(text for _, text in store.iter_units(material_id))
    with _CACHE_LOCK:
        _TEXTS[key] = texts
        while len(_TEXTS) > _TEXTS_SIZE:
            _TEXTS.popitem(last=False)
    return texts


def _units(store: "ReadingStore", material_id: str) -> tuple[str, ...]:
    return unit_texts(store, material_id)


def _pages_known(entry: _Derived, need_text: bool) -> bool:
    if entry.labels is None or entry.contents is None:
        return False
    return entry.text_extractable is not None or not need_text


def has_text(units: Sequence[str]) -> bool:
    """Whether any unit has words once its image markers are removed."""
    return any(strip_markers(unit).strip() for unit in units)


def _ensure_pages(
    store: "ReadingStore", material_id: str, entry: _Derived, *, need_text: bool = False
) -> None:
    """Labels, contents pages and whether there is any text: one pass over the stored text.

    Labels and contents never wait on ``text_extractable``: a file written
    before it was recorded serves them from disk, and the units are read only
    when the flag itself is asked for (``need_text``). Any pass that does read
    them fills every missing part, keeping what the file already had.
    """
    if _pages_known(entry, need_text):
        return
    with entry.computing_pages:
        if _pages_known(entry, need_text):
            return
        units = _units(store, material_id)
        labels = entry.labels
        if labels is None:
            labels = detect(units) if entry.is_pdf else PageLabels()
        contents = entry.contents
        if contents is None:
            contents = (
                frozenset(at for at, text in enumerate(units, start=1) if is_contents_page(text))
                if entry.is_pdf
                else frozenset()
            )
        extractable = entry.text_extractable
        if extractable is None:
            extractable = has_text(units)
        with entry.lock:
            entry.labels, entry.contents = labels, contents
            entry.text_extractable = extractable
        entry.save()


def _ensure_outline(store: "ReadingStore", material_id: str, entry: _Derived) -> None:
    """The derived outline (when there are no bookmarks) and the section spans."""
    if entry.sections is not None and entry.outline is not None:
        return
    with entry.computing_outline:
        if entry.sections is not None and entry.outline is not None:
            return
        stored = store.outline(material_id)
        units = _units(store, material_id)
        derived: tuple[OutlineEntry, ...] = ()
        spans_from: Sequence[OutlineEntry] = stored
        if not stored and entry.is_pdf:
            from deeptutor.reading.extract import derive_pdf_outline, drop_repeats

            raw = store.raw_path(material_id)
            if raw is not None:
                with _PDF_LOCK:
                    full = derive_pdf_outline(raw, units, keep_repeats=True)
                derived = drop_repeats(full)
                # A merged file repeats its chapters; the second copy's pages
                # belong to the second copy's headings, which the outline
                # shown lists once.
                spans_from = full
        sections = build_sections(spans_from, units)
        with entry.lock:
            entry.outline, entry.sections = derived, sections
        entry.save()


def _ensure_layouts(
    store: "ReadingStore", material_id: str, entry: _Derived, texts: Mapping[int, str]
) -> dict[int, PageLayout | None]:
    missing = {at: text for at, text in texts.items() if at not in entry.pages}
    if missing and entry.is_pdf:
        with entry.computing_layouts:
            missing = {at: text for at, text in missing.items() if at not in entry.pages}
            raw = store.raw_path(material_id) if missing else None
            if raw is not None:
                found = _layouts_from_pdf(raw, missing)
                # Only what was read is kept: a page the stream does not match
                # is a fact (None), a failure to read is not and is retried.
                if found:
                    with entry.lock:
                        entry.pages.update(found)
                    entry.save()
    with entry.lock:
        return {at: entry.pages.get(at) for at in texts}


# --- public -------------------------------------------------------------------


def labels(store: "ReadingStore", material_id: str) -> PageLabels:
    """Printed page labels of a PDF (empty for other kinds)."""
    entry = _derived(store, material_id)
    if not entry.is_pdf:
        return PageLabels()
    _ensure_pages(store, material_id, entry)
    return entry.labels or PageLabels()


def derived_outline(store: "ReadingStore", material_id: str) -> tuple[OutlineEntry, ...]:
    """The outline derived from a PDF's headings, for a PDF without bookmarks."""
    entry = _derived(store, material_id)
    if not entry.is_pdf:
        return ()
    _ensure_outline(store, material_id, entry)
    return entry.outline or ()


def contents_pages(store: "ReadingStore", material_id: str) -> frozenset[int]:
    """Locators of contents and index pages (empty for materials that are not PDFs)."""
    entry = _derived(store, material_id)
    if not entry.is_pdf:
        return frozenset()
    _ensure_pages(store, material_id, entry)
    return entry.contents or frozenset()


def text_extractable(store: "ReadingStore", material_id: str) -> bool:
    """False for an image-only material: no unit has text once image markers are removed.

    Such a material is a scan ingested before image-only PDFs were refused at
    ingest (content-hashed, so it is still on disk). Computed once per revision
    in the same pass as the printed page labels, and persisted with them.
    """
    entry = _derived(store, material_id)
    _ensure_pages(store, material_id, entry, need_text=True)
    return entry.text_extractable is not False


def sections(store: "ReadingStore", material_id: str) -> tuple[SectionSpan, ...]:
    """Every section span, in document order."""
    entry = _derived(store, material_id)
    _ensure_outline(store, material_id, entry)
    return entry.sections or ()


def section_of(
    store: "ReadingStore", material_id: str, locator: int, offset: int = 0
) -> SectionSpan | None:
    """The deepest section that starts at or before (locator, offset) and covers locator."""
    return section_in(sections(store, material_id), locator, offset)


def sections_between(
    store: "ReadingStore", material_id: str, first: int, last: int
) -> list[SectionSpan]:
    """The sections overlapping pages ``first``..``last``, in document order."""
    return [
        span
        for span in sections(store, material_id)
        if span.locator <= last and span.end_locator >= first
    ]


def page_layouts(
    store: "ReadingStore", material_id: str, texts: Mapping[int, str]
) -> dict[int, PageLayout | None]:
    """Typography of the given pages ({locator: unit text}), laid out once and kept."""
    entry = _derived(store, material_id)
    if not entry.is_pdf:
        return {at: None for at in texts}
    return _ensure_layouts(store, material_id, entry, texts)


def passage_kind(
    store: "ReadingStore",
    material_id: str,
    locator: int,
    start: int,
    end: int | None = None,
    *,
    query: str = "",
) -> str:
    """The kind of the passage at ``start``..``end`` on *locator* ("" when unknown)."""
    try:
        entry = _derived(store, material_id)
        if not entry.is_pdf:
            return ""
        text = store.unit_text(material_id, locator)
        layout = _ensure_layouts(store, material_id, entry, {locator: text})[locator]

        def carried() -> bool:
            previous = range(max(1, locator - CARRY_PAGES), locator)
            return ends_in_example([store.unit_text(material_id, at) for at in previous])

        kind, _ = classify(
            PageText(text),
            max(0, start),
            end if end is not None else start + 1,
            layout=layout,
            contents_page=locator in contents_pages(store, material_id),
            key=query_key(query) if query else "",
            carried=carried,
        )
        return kind
    except Exception:
        logger.info("structure: no kind for %s:%s", material_id, locator, exc_info=True)
        return ""


def statement_head(store: "ReadingStore", material_id: str, locator: int, offset: int) -> str:
    """The bold words of the statement head the passage at *offset* sits under, or "".

    "" for an example head, a heading, a page without typography, a material
    that is not a PDF, or on any error. Cheap once the page has been laid out.
    """
    try:
        entry = _derived(store, material_id)
        if not entry.is_pdf:
            return ""
        text = unit_texts(store, material_id)[locator - 1]
        layout = _ensure_layouts(store, material_id, entry, {locator: text})[locator]
        found = statement_head_at(PageText(text), layout, max(0, offset))
        return found[1] if found is not None else ""
    except Exception:
        logger.info("structure: no statement head for %s:%s", material_id, locator, exc_info=True)
        return ""


# Pages of a section scanned for what it states, and occurrences per page.
SECTION_SCAN_PAGES = 12
SECTION_SCAN_OCCURRENCES = 16


def section_answer(
    store: "ReadingStore", material_id: str, first: int, last: int, term: str
) -> tuple[int, int, str, str] | None:
    """Where pages *first*..*last* state or define *term*: (locator, offset, kind, words).

    Every occurrence is classified, not one per page as search lists them, so a
    definition two lines below its own heading is found ("4.1 Episodic Memory /
    Episodic memory is the memory of …": seen live, the model marked the
    heading and nothing pointed it to the sentence under it). A statement comes
    before a definition, then document order. ``words`` start at the
    statement's head or the definition's sentence. None when nothing qualifies,
    for a non-PDF, or on any error.
    """
    try:
        entry = _derived(store, material_id)
        if not entry.is_pdf or not term.strip():
            return None
        texts = unit_texts(store, material_id)
        last = min(last, first + SECTION_SCAN_PAGES - 1, len(texts))
        pages = {at: texts[at - 1] for at in range(max(1, first), last + 1)}
        layouts = _ensure_layouts(store, material_id, entry, pages)
        key = query_key(term)
        best: tuple[tuple[int, int, int, int], tuple[int, int, str, str]] | None = None
        for locator, text in pages.items():
            spans, _ = find_spans(text, term)
            page = PageText(text)
            for start, end in spans[:SECTION_SCAN_OCCURRENCES]:
                kind, strength = classify(page, start, end, layout=layouts.get(locator), key=key)
                if kind not in ("statement", "definition") or (
                    kind == "statement" and strength >= 2
                ):
                    continue
                head = statement_head_at(page, layouts.get(locator), start)
                if head is not None:
                    begin, stop = head[0], head[0] + 240
                else:
                    # The definition's own sentence, and no further: what
                    # follows on the page may be furniture or a watermark.
                    begin = sentence_start(page, layouts.get(locator), start)
                    after = _SENTENCE_END.search(text, end)
                    stop = after.end() if after is not None else begin + 240
                rank = (int(kind != "statement"), strength, locator, start)
                if best is None or rank < best[0]:
                    words = " ".join(text[begin:stop].split())
                    best = (rank, (locator, start, kind, words))
        return best[1] if best is not None else None
    except Exception:
        logger.info("structure: no section answer for %s", material_id, exc_info=True)
        return None


def warm(store: "ReadingStore", material_id: str) -> None:
    """Compute and persist labels, outline with offsets, contents pages and text. Never raises.

    Also folds every page into the matcher's comparison form (both levels),
    which the first search after a restart would otherwise pay for (about a
    second for a 540-page book), when the matcher's cache can hold them all.
    Meant for a worker thread.
    """
    try:
        entry = _derived(store, material_id)
        _ensure_pages(store, material_id, entry, need_text=True)
        _ensure_outline(store, material_id, entry)
        texts = unit_texts(store, material_id)
        capacity = fold_cache_size()
        if capacity is None or 2 * len(texts) <= capacity:
            for text in texts:
                fold(text)
                fold(text, loose=True)
    except Exception:
        logger.warning("structure: warming %s failed", material_id, exc_info=True)


def fold_cache_size() -> int | None:
    """How many folded texts the matcher keeps (None: unbounded or unknown)."""
    from deeptutor.reading import evidence

    info = getattr(evidence._fold, "cache_info", None)
    return info().maxsize if info is not None else None


__all__ = [
    "sentence_start",
    "KIND_LABELS",
    "KINDS",
    "PageLayout",
    "PageText",
    "SCHEMA",
    "SectionSpan",
    "CARRY_PAGES",
    "build_sections",
    "classify",
    "clear_cache",
    "contents_pages",
    "derived_outline",
    "ends_in_example",
    "has_text",
    "heading_offset",
    "is_contents_page",
    "labels",
    "page_layouts",
    "passage_kind",
    "query_key",
    "section_in",
    "statement_head",
    "statement_head_at",
    "section_of",
    "sections",
    "sections_between",
    "text_extractable",
    "unit_texts",
    "warm",
]
