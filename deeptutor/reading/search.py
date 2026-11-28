"""Locator-addressed full-text search over one material.

This is what replaces retrieval inside immersive reading. A material lives in a
few hundred unit files at most, so a linear scan is milliseconds — and unlike a
vector search, **every hit already carries its locator**, which is the whole
point: the model can cite "page 12" because that is literally what it searched.

Matching is the evidence matcher's (:func:`deeptutor.reading.evidence.find_spans`),
so search finds a page exactly when a quote from it would verify there:
ligatures, hyphenation, line breaks and typographic quotes are not differences.
Each page reports the level it matched at:

1. ``exact`` — the words as written, up to case, spacing and those forms.
2. ``normalised`` — punctuation ignored too (numbers keep theirs). A page that
   matches only this way is still a hit when other pages match exactly.
3. ``terms`` — units ranked by how many of the query's terms they contain. The
   fallback that keeps a natural-language question from returning nothing,
   used only when no page matches literally.

A literal search collects every matching page first, then ranks, then cuts.
Document order alone favours introductions, since a concept is mentioned before
it is stated, so each page is ranked by its best occurrence's *kind*
(:mod:`deeptutor.reading.structure`): a statement or definition first, then
headings, prose, worked examples, and contents entries last.

Pure functions over ``(locator, text)`` pairs: no store, no I/O, no config. A
caller that has page typography and an outline passes them in as callables.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable, Iterable, Literal, Mapping, Sequence

from deeptutor.reading.evidence import find_spans
from deeptutor.reading.models import SearchHit
from deeptutor.reading.structure import (
    CARRY_PAGES,
    KINDS,
    PageLayout,
    PageText,
    classify,
    ends_in_example,
    query_key,
    sentence_start,
    statement_head_at,
)

MatchMode = Literal["exact", "normalised", "terms"]

DEFAULT_LIMIT = 12
SNIPPET_RADIUS = 140
# Occurrences classified on one page. A heading or a run-in head is rarely
# beyond the first few mentions of a term on its page; the cap bounds the cost
# on a page that repeats a common word fifty times.
MAX_OCCURRENCES = 16
# Pages whose typography is read for one query, chosen by what their text
# alone suggests. Reading a page's layout costs a few milliseconds the first
# time; doing it for every page of a book for a common word would cost seconds.
TYPESET_PAGES = 24
# A document this short has every matching page laid out: under a second once,
# kept afterwards, and a man page's entry sits near its end, behind pages that
# mention its term first.
SMALL_DOCUMENT_UNITS = 100

# {locator: unit text} -> {locator: layout, or None when it has none}.
LayoutSource = Callable[[Mapping[int, str]], Mapping[int, PageLayout | None]]
# (locator, offset) -> title of the section containing it, "" when unknown.
SectionSource = Callable[[int, int], str]

# Characters that differ between "the same" text in a PDF and in a chat message:
# any whitespace run, and the punctuation families that get transliterated
# (curly vs straight quotes, en/em dashes, CJK vs ASCII commas).
_WS_RUN = re.compile(r"\s+")
_SOFT_PUNCT = re.compile(r"[‘’“”–—\-_'\"`,，、;；:：.。!！?？()（）\[\]【】]")
# ``\w`` is Unicode-aware for str patterns, so this keeps CJK together too.
_TERM_SPLIT = re.compile(r"\W+", re.UNICODE)
# Terms this short carry no signal in the ranking fallback (English stop-ish
# noise and single CJK particles), so they are dropped rather than diluting it.
_MIN_TERM_LEN = 2
_CJK = re.compile(r"[㐀-䶿一-鿿豈-﫿぀-ヿ]")

_KIND_RANK = {kind: rank for rank, kind in enumerate(KINDS)}
_LEVEL_RANK = {"exact": 0, "normalised": 1}
_ANSWERS = frozenset({"statement", "definition"})


@dataclass(frozen=True, slots=True)
class SearchResult:
    """Hits for one query, plus which matching layer produced them."""

    hits: tuple[SearchHit, ...]
    mode: MatchMode | None
    truncated: bool = False
    # The part of the query that was matched literally, when the whole query
    # was not ("conditional probability" for "definition of conditional
    # probability"); "" when the whole query matched or terms were ranked.
    phrase: str = ""

    @property
    def is_empty(self) -> bool:
        return not self.hits

    def to_dict(self) -> dict[str, object]:
        row: dict[str, object] = {
            "hits": [hit.to_dict() for hit in self.hits],
            "mode": self.mode,
            "truncated": self.truncated,
        }
        if self.phrase:
            row["phrase"] = self.phrase
        return row


def normalise(text: str) -> str:
    """Collapse whitespace and soften punctuation for tolerant comparison."""
    return _WS_RUN.sub(" ", _SOFT_PUNCT.sub("", text or "")).strip().lower()


def terms_of(query: str) -> tuple[str, ...]:
    """Split *query* into ranking terms, dropping noise-length fragments.

    CJK runs have no word separators, so ``\\W+`` alone would yield one giant
    term and the ranking layer would degenerate into exact matching. Runs of
    three or more CJK characters are therefore expanded into overlapping
    bigrams, which is what lets a Chinese query match partially.
    """
    raw = [term for term in _TERM_SPLIT.split((query or "").lower()) if term]
    expanded: list[str] = []
    for term in raw:
        if len(term) >= 3 and _CJK.search(term):
            expanded.extend(term[i : i + 2] for i in range(len(term) - 1))
        elif len(term) >= _MIN_TERM_LEN:
            expanded.append(term)
    # Preserve first-seen order while de-duplicating overlapping bigrams.
    return tuple(dict.fromkeys(expanded))


def search_units(
    units: Iterable[tuple[int, str]],
    query: str,
    *,
    limit: int = DEFAULT_LIMIT,
    contents: frozenset[int] = frozenset(),
    layouts: LayoutSource | None = None,
    section_of: SectionSource | None = None,
) -> SearchResult:
    """Search *units* for *query*: every matching page, ranked, then cut to *limit*.

    ``units`` is consumed once, so a generator straight off the store is fine.
    ``contents`` names contents and index pages; ``layouts`` supplies page
    typography, and hits are then labelled with their kind; ``section_of``
    names the section a hit is in.
    """
    needle = (query or "").strip()
    if not needle:
        return SearchResult(hits=(), mode=None)

    materialised = [(locator, text or "") for locator, text in units]
    bounded = max(1, int(limit))

    phrase = ""
    pool = _literal_pool(materialised, needle)
    if not pool:
        # A model asks for "definition of conditional probability": the words
        # of the document are inside the request. The longest part of it that
        # the document has is searched as a phrase, ranked by kind as usual,
        # before falling back to counting terms.
        for candidate in _sub_phrases(needle)[:MAX_PHRASES]:
            pool = _literal_pool(materialised, candidate)
            if pool:
                phrase = candidate
                break
    if pool:
        # "definition of X", "what is X": the words around the phrase ask for
        # what X is, not for the section about it, so the statement or
        # definition leads even a heading titled X.
        wants_answer = bool(phrase) and any(_bare(word) in _ANSWER_WORDS for word in needle.split())
        needle = phrase or needle
        budget = len(pool) if len(materialised) <= SMALL_DOCUMENT_UNITS else TYPESET_PAGES
        ranked = _rank(
            pool,
            needle,
            contents=contents,
            layouts=layouts,
            budget=budget,
            wants_answer=wants_answer,
        )
        hits = [
            _hit(page, needle, typed=layouts is not None, section_of=section_of)
            for page in ranked[:bounded]
        ]
        mode = "exact" if any(page.level == "exact" for page in pool) else "normalised"
        return SearchResult(
            hits=tuple(hits), mode=mode, truncated=len(ranked) > bounded, phrase=phrase
        )

    ranked_terms = _term_hits(materialised, needle)
    if not ranked_terms:
        return SearchResult(hits=(), mode=None)
    # A contents page names every term of a chapter's title; it is never the place.
    ranked_terms.sort(key=lambda hit: hit.locator in contents)
    if section_of:
        ranked_terms = [
            SearchHit(
                locator=hit.locator,
                snippet=hit.snippet,
                offset=hit.offset,
                match=hit.match,
                section=section_of(hit.locator, hit.offset),
            )
            for hit in ranked_terms[: bounded + 1]
        ]
    return SearchResult(
        hits=tuple(ranked_terms[:bounded]),
        mode="terms",
        truncated=len(ranked_terms) > bounded,
    )


def locate_quote(text: str, quote: str) -> int:
    """Character offset of *quote* in *text*, or -1.

    Falls back to the normalised comparison so a quote that lost a line-break
    still verifies — the offset then points at the normalised position, which
    is close enough for "is this real?" but is not used for geometry.
    """
    if not text or not quote:
        return -1
    direct = text.lower().find(quote.lower())
    if direct >= 0:
        return direct
    return normalise(text).find(normalise(quote))


# --- literal matches, ranked ----------------------------------------------------


@dataclass(slots=True)
class _PageMatch:
    locator: int
    page: PageText
    spans: list[tuple[int, int]]
    level: str
    # The texts of the pages just before, nearest last, for a worked example
    # that runs on from them.
    previous: tuple[str, ...] = ()
    # Ranking key of the best occurrence (see ``_score``), and that occurrence.
    best: tuple[int, ...] = (1, 1, len(KINDS), 1, 1)
    kind: str = ""
    strength: int = 1
    glued: bool = True
    start: int = 0
    end: int = 0
    # The page's best heading occurrence, (strength, start, end), when it has
    # one that starts a word: a page can state a concept below the heading of
    # its section, and both are wanted.
    heading: tuple[int, int, int] | None = None
    # The typography the page was last scored with, kept for presenting the hit.
    layout: PageLayout | None = None
    _carried: bool | None = None

    def carried(self) -> bool:
        if self._carried is None:
            self._carried = ends_in_example(self.previous)
        return self._carried


def _literal_pool(units: Sequence[tuple[int, str]], needle: str) -> list[_PageMatch]:
    pool: list[_PageMatch] = []
    for index, (locator, text) in enumerate(units):
        spans, level = find_spans(text, needle)
        if spans and level is not None:
            previous = tuple(
                before
                for at, before in units[max(0, index - CARRY_PAGES) : index]
                if 0 < locator - at <= CARRY_PAGES
            )
            pool.append(_PageMatch(locator, PageText(text), spans, level, previous))
    return pool


def _glued(text: str, start: int) -> bool:
    """Whether a match starts inside a longer word ("definite" in "indefinite").

    The matcher accepts such a match on a page that has no better one; for
    ranking it is a different word. Scripts without spaces between words
    (CJK) have no such edge.
    """
    if start <= 0 or start >= len(text):
        return False
    before, first = text[start - 1], text[start]
    return before.isalpha() and first.isalpha() and not _CJK.match(before + first)


def _rank_of(kind: str, strength: int) -> int:
    # The rest of a paragraph under a run-in head that is neither the query
    # nor a cue ("Property 1 …") is a statement of something else: labelled a
    # statement, ranked after prose (its strength sorts it below every body
    # occurrence) and before worked examples.
    if kind == "statement" and strength >= 2:
        return _KIND_RANK["body"]
    return _KIND_RANK[kind]


def _score(match: _PageMatch, *, layout: PageLayout | None, contents_page: bool, key: str) -> None:
    """Rank *match* by its best occurrence.

    The key, smallest first: contents entries last whatever else holds; then a
    match that starts a word before one glued inside a longer word; then the
    kind, its strength, and an exact match before a normalised one.
    """
    level = _LEVEL_RANK.get(match.level, 1)
    best = None
    match.heading = None
    match.layout = layout
    for start, end in match.spans[:MAX_OCCURRENCES]:
        kind, strength = classify(
            match.page,
            start,
            end,
            layout=layout,
            contents_page=contents_page,
            key=key,
            carried=match.carried,
        )
        glued = _glued(match.page.text, start)
        if (
            kind == "heading"
            and not glued
            and (match.heading is None or strength < match.heading[0])
        ):
            match.heading = (strength, start, end)
        candidate = (int(kind == "contents"), int(glued), _rank_of(kind, strength), strength, level)
        if best is None or candidate < best:
            best = candidate
            match.kind, match.strength, match.glued = kind, strength, glued
            match.start, match.end = start, end
    if best is not None:
        match.best = best


def _hit(
    page: _PageMatch, needle: str, *, typed: bool, section_of: SectionSource | None
) -> SearchHit:
    """The hit for a page's best occurrence.

    A statement under a run-in head presents itself by its head: the head's
    bold words as ``title`` and a snippet from the head's line. Otherwise the
    snippet of a passage stated below "Bayes' Theorem" may open inside the
    worked solution before it, and the hit reads as that solution.
    """
    head = None
    if typed and page.kind == "statement":
        head = statement_head_at(page.page, page.layout, page.start)
    elif typed and page.kind == "definition":
        # From the definition's own sentence: a model quotes a snippet's first
        # words, and one opening on the heading above got the heading marked.
        head = (sentence_start(page.page, page.layout, page.start), "")
    elif typed and page.kind == "heading":
        # A heading hit reads from its own line, not from the exercise or the
        # page furniture above it (seen on the book: "…B will be independent,
        # if (A) …" before "13.5 Bayes' Theorem"). No title: the line is it.
        head = (page.page.starts[page.page.line_at(page.start)], "")
    if head is not None:
        at, title = head
        text = page.page.text
        # From the head on, far enough to show the matched words too.
        end = min(len(text), max(at + 2 * SNIPPET_RADIUS, page.end + SNIPPET_RADIUS // 2))
        window = _WS_RUN.sub(" ", text[at:end]).strip()
        snippet = window + ("…" if end < len(text) else "")
    else:
        title = ""
        snippet = _snippet(page.page.text, page.start, page.end - page.start)
    return SearchHit(
        locator=page.locator,
        snippet=snippet,
        offset=page.start,
        match=needle,
        kind=page.kind if typed else "",
        section=section_of(page.locator, page.start) if section_of else "",
        title=title,
    )


def _opens_line(page: PageText, start: int) -> bool:
    line = page.line_at(start)
    return not page.text[page.starts[line] : start].strip()


def _rank(
    pool: list[_PageMatch],
    needle: str,
    *,
    contents: frozenset[int],
    layouts: LayoutSource | None,
    budget: int,
    wants_answer: bool = False,
) -> list[_PageMatch]:
    key = query_key(needle)
    for match in pool:
        _score(match, layout=None, contents_page=match.locator in contents, key=key)

    if layouts is not None:
        # Typography is read for the pages the text makes likeliest. A bold
        # run-in head has no cue word ("Bayes' Theorem If E1, …"), but the
        # match then opens its line, so such pages are read first too.
        def promise(match: _PageMatch) -> tuple[int, int, int, int]:
            kind = match.kind
            if kind in ("statement", "definition", "heading") or any(
                _opens_line(match.page, start) for start, _ in match.spans[:MAX_OCCURRENCES]
            ):
                tier = 0
            else:
                tier = {"body": 1, "example": 2}.get(kind, 3)
            return int(match.glued), tier, _LEVEL_RANK.get(match.level, 1), match.locator

        chosen = sorted(pool, key=promise)[:budget]
        found = layouts({match.locator: match.page.text for match in chosen})
        for match in chosen:
            layout = found.get(match.locator)
            if layout is not None:
                _score(match, layout=layout, contents_page=match.locator in contents, key=key)

    ordered = sorted(pool, key=lambda match: (match.best, match.locator))
    # Diversify the head of the list by kind rather than trusting one order:
    # "where does it state X" wants the statement, "take me to the section on
    # X" the heading, and both must be in the top three. A statement whose
    # bold head is the query leads; else a heading whose title is the query
    # names the section asked for, so it leads; otherwise the best statement
    # or definition leads and the best heading follows. Pages
    # where the words are only part of longer words do not take part when
    # any page has the words themselves.
    eligible = [match for match in ordered if not match.glued] or ordered
    answer = next(
        (match for match in eligible if match.kind in _ANSWERS and match.strength < 2), None
    )
    headed = [match for match in pool if match.heading is not None]
    heading = min(headed, key=lambda match: (match.heading[0], match.locator)) if headed else None
    if heading is not None and heading is not answer and heading.heading is not None:
        # Listed for its heading, so the hit points at the heading.
        heading.kind = "heading"
        heading.strength, heading.start, heading.end = heading.heading
    if answer is not None and (
        wants_answer or (answer.kind == "statement" and answer.strength == 0)
    ):
        # A run-in head that is the query ("Bayes' Theorem If E1, …") is the
        # thing itself, so it leads even a heading of the same title: a model
        # takes the first hit, and the section's opening page only introduces
        # what the statement says. The heading stays second.
        front = [answer, heading]
    elif heading is not None and heading.strength == 0:
        front = [heading, answer]
    else:
        front = [answer, heading]
    lead: list[_PageMatch] = []
    for match in front:
        if match is not None and all(match is not other for other in lead):
            lead.append(match)
    return lead + [match for match in ordered if all(match is not other for other in lead)]


# --- phrase fallback ------------------------------------------------------------

# Words that frame a request rather than name what is in the document: "the
# definition of X", "X statement", "what is X". Removed from a phrase's ends
# only, so "law of large numbers" keeps its "of".
_FRAME_WORDS = frozenset(
    "a an the of for in on to and or is are was what which where how why does do "
    "definition definitions define defined meaning means statement statements state "
    "states formula explain explanation show me find about".split()
)
# Framing words that ask for what a thing is rather than where its section is.
_ANSWER_WORDS = frozenset(
    "definition definitions define defined meaning means statement statements state states "
    "formula what".split()
)
# Sub-phrases tried before terms are ranked: each costs one pass over the
# folded pages (a few milliseconds for a 540-page book).
MAX_PHRASES = 24
# A single word must be at least this long to stand for the request.
_PHRASE_WORD_CHARS = 6


def _sub_phrases(query: str) -> list[str]:
    """Contiguous parts of *query* worth searching, longest first, then leftmost.

    Each is stripped of framing words at both ends, and kept when it has at
    least two words, or one of at least six letters.
    """
    words = query.split()
    found: dict[str, tuple[int, int]] = {}
    for size in range(len(words), 0, -1):
        for first in range(0, len(words) - size + 1):
            part = words[first : first + size]
            while part and _bare(part[0]) in _FRAME_WORDS:
                part = part[1:]
            while part and _bare(part[-1]) in _FRAME_WORDS:
                part = part[:-1]
            if len(part) < 2 and not (part and len(_bare(part[0])) >= _PHRASE_WORD_CHARS):
                continue
            phrase = " ".join(part)
            if phrase != query and phrase not in found:
                found[phrase] = (-len(part), first)
    return sorted(found, key=found.__getitem__)


def _bare(word: str) -> str:
    return "".join(char for char in word.casefold() if char.isalnum())


# --- terms fallback -------------------------------------------------------------


def _term_hits(units: Sequence[tuple[int, str]], needle: str) -> list[SearchHit]:
    query_terms = terms_of(needle)
    if not query_terms:
        return []
    scored: list[tuple[int, int, SearchHit]] = []
    for locator, text in units:
        lowered = text.lower()
        present = [term for term in query_terms if term in lowered]
        if not present:
            continue
        anchor = min(lowered.find(term) for term in present)
        scored.append(
            (
                len(present),
                -locator,
                SearchHit(
                    locator=locator,
                    snippet=_snippet(text, anchor, len(present[0])),
                    offset=max(0, anchor),
                    match=" ".join(present),
                ),
            )
        )
    # Most terms matched wins; ties resolve to the earlier locator so results
    # read in document order rather than arbitrarily.
    scored.sort(key=lambda row: (-row[0], -row[1]))
    return [hit for _, _, hit in scored]


def _snippet(text: str, offset: int, match_len: int) -> str:
    """A one-line window around *offset*, with ellipses when clipped."""
    if not text:
        return ""
    start = max(0, offset - SNIPPET_RADIUS)
    end = min(len(text), offset + max(1, match_len) + SNIPPET_RADIUS)
    window = _WS_RUN.sub(" ", text[start:end]).strip()
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return f"{prefix}{window}{suffix}"


__all__ = [
    "DEFAULT_LIMIT",
    "LayoutSource",
    "MAX_PHRASES",
    "MatchMode",
    "SearchResult",
    "SectionSource",
    "locate_quote",
    "normalise",
    "search_units",
    "terms_of",
]
