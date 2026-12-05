"""Composition layer over the reading engine.

Everything a caller wants to *do* with a material lives here, so the two
callers — the capability's tools and the REST router — share one implementation
and stay dumb adapters. Nothing in this module knows about tools, HTTP, the
chat loop or the LLM; it takes a :class:`~deeptutor.reading.store.ReadingStore`
and returns plain data.

The locator grammar (``"12"``, ``"12-14"``, ``"3,12,17"``) is parsed here too:
it is the syntax the model types, so it needs one tolerant parser with one set
of rules rather than a regex per call site.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
import re
from typing import Sequence

from deeptutor.reading import structure
from deeptutor.reading.evidence import (
    EvidenceAnchor,
    NearMiss,
    anchor_across_units,
    anchor_head,
    anchor_in_unit,
    clean_quote,
    find_spans,
    near_miss,
    page_chars,
)
from deeptutor.reading.models import MaterialManifest, OutlineEntry, ReadingError
from deeptutor.reading.page_labels import PageLabels
from deeptutor.reading.search import SearchResult, search_units
from deeptutor.reading.store import MAX_READ_CHARS, ReadingStore

logger = logging.getLogger(__name__)

# How many locators one read may request. Guards the context budget before any
# file is opened; the character ceiling in the store guards it afterwards.
MAX_LOCATORS_PER_READ = 24
# Outline rows rendered for the model in one go. A 900-page book's full outline
# would itself blow the prompt, so long outlines are summarised by level.
MAX_OUTLINE_ROWS = 120

_RANGE = re.compile(r"^\s*(\d+)\s*(?:[-–—:]\s*(\d+))?\s*$")

# Metadata titles that name the tool that made the file, not the document.
_JUNK_TITLE = re.compile(
    r"https?://|www\.|\b[\w-]+\.(?:com|net|org|io|co|info|biz|app|online|site)\b"
    r"|convert|microsoft (?:word|powerpoint|excel) -|untitled"
    r"|\.(?:pdf|docx?|pptx?|xlsx?|txt|rtf|odt|tex|dvi|ps|html?|md|jpe?g|png|tiff?)\s*$",
    re.IGNORECASE,
)
_PDF_TITLE_PATH = re.compile(
    r"(?:[A-Za-z]:[/\\]|\\\\|/)(?:[^/\\]+[/\\])*[^/\\]+\.[A-Za-z][A-Za-z0-9]{1,7}"
)


@dataclass(frozen=True, slots=True)
class RenderedUnits:
    """Unit text prepared for a model, with an explicit truncation signal."""

    text: str
    locators: tuple[int, ...]
    truncated: bool
    unit: str

    @property
    def is_empty(self) -> bool:
        return not self.text.strip()


@dataclass(frozen=True, slots=True)
class QuoteCheck:
    """Whether a claimed quote really appears where it was claimed."""

    verified: bool
    locator: int
    quote: str
    found_locator: int | None = None
    # Where it is, when verified: the range, the source's words, the geometry.
    anchor: EvidenceAnchor | None = None
    # Other locators carrying the same words, when the claimed one did not.
    also_on: tuple[int, ...] = ()
    # Unverified only: the part of the quote that is on the claimed locator,
    # and how the document continues from there.
    near: NearMiss | None = None
    # Verified on its head only: the quote ran on into a formula the text
    # layer scrambles, and the anchor covers the words before it. The rest of
    # the quote, as the caller wrote it, was not checked against anything.
    partial: bool = False
    unchecked_tail: str = ""

    @property
    def moved(self) -> bool:
        """True when the quote exists, but on a different locator."""
        return self.found_locator is not None and self.found_locator != self.locator


def parse_locators(spec: str | int | Sequence[int], unit_count: int) -> list[int]:
    """Parse a locator spec into an ascending, de-duplicated, in-range list.

    Accepts an int, a sequence of ints, or a string of comma-separated numbers
    and ranges. Out-of-range values are dropped rather than clamped — silently
    turning "page 900" into "page 12" would make the model cite text the user
    never asked about. Raises when the spec parses to nothing at all, so the
    tool can tell the model what it did wrong.
    """
    if unit_count <= 0:
        raise ReadingError("this material has no readable units")

    raw: list[int] = []
    if isinstance(spec, int):
        raw = [spec]
    elif isinstance(spec, str):
        for chunk in spec.replace("，", ",").split(","):
            if not chunk.strip():
                continue
            match = _RANGE.match(chunk)
            if not match:
                continue
            start = int(match.group(1))
            end = int(match.group(2)) if match.group(2) else start
            if end < start:
                start, end = end, start
            # Bound the expansion before allocating: "1-100000" must not
            # materialise a hundred thousand integers to then discard them.
            raw.extend(range(start, min(end, start + MAX_LOCATORS_PER_READ) + 1))
    else:
        for value in spec or []:
            try:
                raw.append(int(value))
            except (TypeError, ValueError):
                continue

    in_range = sorted({value for value in raw if 1 <= value <= unit_count})
    if not in_range:
        raise ReadingError(f"no valid locator in {spec!r} — this material has 1..{unit_count}.")
    return in_range[:MAX_LOCATORS_PER_READ]


def render_units(
    store: ReadingStore,
    material_id: str,
    spec: str | int | Sequence[int],
    *,
    max_chars: int = MAX_READ_CHARS,
) -> RenderedUnits:
    """Read the requested units and render them with locator headers.

    The header format matches what the shared text extractor already emits
    (``--- Page 12 ---``), so a model that has seen a AVEN attachment
    recognises the shape without being taught twice.
    """
    manifest = store.manifest(material_id)
    locators = parse_locators(spec, manifest.unit_count)
    rows, truncated = store.read_units(material_id, locators, max_chars=max_chars)

    label = manifest.unit.capitalize()
    printed = page_labels(store, material_id)
    blocks: list[str] = []
    for locator, text in rows:
        body = text.strip()
        where = locator_phrase(label, locator, printed.label(locator))
        blocks.append(f"--- {where} ---\n{body}" if body else f"--- {where} ---\n(empty)")
    rendered = "\n\n".join(blocks)
    if truncated:
        rendered += (
            f"\n\n[truncated — the requested range exceeds the {max_chars}-character "
            f"read limit. Read fewer {manifest.unit}s at a time.]"
        )
    return RenderedUnits(
        text=rendered,
        locators=tuple(locator for locator, _ in rows),
        truncated=truncated,
        unit=manifest.unit,
    )


def search_material(
    store: ReadingStore,
    material_id: str,
    query: str,
    *,
    limit: int = 12,
) -> SearchResult:
    """Search one material: every matching page, ranked by kind, each hit typed and placed.

    For a PDF, hits carry their passage kind (from the page's typography, read
    for the likeliest pages only and kept) and the section they are in;
    contents and index pages rank last. Other materials get sections when
    their outline has real headings, and no kinds.
    """
    manifest = store.manifest(material_id)
    is_pdf = manifest.render_mode == "pdf"
    contents: frozenset[int] = frozenset()
    spans: tuple[structure.SectionSpan, ...] = ()
    try:
        if is_pdf:
            contents = structure.contents_pages(store, material_id)
        spans = structure.sections(store, material_id)
    except Exception:
        # Structure only orders and labels hits; search works without it.
        logger.warning("search: structure unavailable for %s", material_id, exc_info=True)

    def section_title(locator: int, offset: int) -> str:
        span = structure.section_in(spans, locator, offset)
        return span.title if span is not None else ""

    def layouts(texts):
        return structure.page_layouts(store, material_id, texts)

    return search_units(
        enumerate(structure.unit_texts(store, material_id), start=1),
        query,
        limit=limit,
        contents=contents,
        layouts=layouts if is_pdf else None,
        section_of=section_title if spans else None,
    )


def verify_quote(store: ReadingStore, material_id: str, locator: int, quote: str) -> QuoteCheck:
    """Check that *quote* appears on *locator*, and find it if it does not.

    This is the guard in front of ``reader_goto``: a hallucinated quote would
    otherwise yank the user's viewport to an arbitrary page. When the quote
    turns out to live elsewhere, the real locator is reported so the caller can
    correct the jump instead of cancelling it.

    A verified result carries an :class:`EvidenceAnchor`: the character range,
    the document's own words and, for a PDF, the rectangles to draw. The
    verdict and the geometry come from the same match (see ``evidence``).

    Last of all, when nothing matched whole: a quote whose long head is on
    the claimed locator and whose rest runs into a formula is verified on its
    head alone (``partial``, with the ``unchecked_tail``), under the gates of
    :func:`~deeptutor.reading.evidence.anchor_head`.
    """
    manifest = store.manifest(material_id)
    text = clean_quote(quote)
    if not text:
        return QuoteCheck(verified=False, locator=locator, quote="")
    raw = store.raw_path(material_id)
    in_range = 1 <= locator <= manifest.unit_count

    def anchored(at: int) -> EvidenceAnchor | None:
        return anchor_in_unit(
            store.unit_text(material_id, at), text, locator=at, page=page_chars(raw, at)
        )

    if in_range:
        anchor = anchored(locator)
        if anchor is None and locator < manifest.unit_count:
            anchor = anchor_across_units(
                store.unit_text(material_id, locator),
                store.unit_text(material_id, locator + 1),
                text,
                locator=locator,
                page=page_chars(raw, locator),
                next_page=page_chars(raw, locator + 1),
            )
        if anchor is not None:
            return QuoteCheck(
                verified=True, locator=locator, quote=text, found_locator=locator, anchor=anchor
            )

    # Not where it was claimed. Every unit that carries the words is a
    # candidate; the nearest to the claim is the likeliest one meant, and the
    # others are reported rather than silently passed over.
    elsewhere = [
        at
        for at, unit in store.iter_units(material_id)
        if at != locator and find_spans(unit, text)[0]
    ]
    if elsewhere:
        target = min(elsewhere, key=lambda at: (abs(at - locator), at))
        anchor = anchored(target)
        if anchor is not None:
            return QuoteCheck(
                verified=True,
                locator=locator,
                quote=text,
                found_locator=target,
                anchor=anchor,
                also_on=tuple(at for at in elsewhere if at != target),
            )
    if in_range:
        head = anchor_head(
            store.unit_text(material_id, locator),
            text,
            locator=locator,
            page=page_chars(raw, locator),
        )
        if head is not None:
            anchor, tail = head
            return QuoteCheck(
                verified=True,
                locator=locator,
                quote=text,
                found_locator=locator,
                anchor=anchor,
                partial=True,
                unchecked_tail=tail,
            )
    near = near_miss(store.unit_text(material_id, locator), text) if in_range else None
    return QuoteCheck(verified=False, locator=locator, quote=text, near=near)


def locator_phrase(unit: str, locator: int, printed: str = "") -> str:
    """ "page 276", or "page 276 (printed page 548)" when the printed number is known.

    The one wording for a printed number next to a locator, so headers, hits
    and reader results never disagree about how it is said.
    """
    return f"{unit} {locator} (printed page {printed})" if printed else f"{unit} {locator}"


def page_labels(store: ReadingStore, material_id: str) -> PageLabels:
    """The printed page numbers of a PDF, kept per revision; empty for other kinds.

    Computed from the stored text on first use (materials are content-hashed
    and never re-ingested, so this is how an existing book gains them) and
    persisted beside the content, so a restart reads them back.
    """
    return structure.labels(store, material_id)


def text_extractable(store: ReadingStore, material_id: str) -> bool:
    """False when the material has no text once image markers are set aside (an image-only scan).

    New scans are refused at ingest; one ingested before that is content-hashed
    and still loads. Callers use this to refuse it as honestly as a new one:
    nothing in it can be searched, read or quoted. Computed once per revision
    with the printed page labels and persisted beside them.
    """
    return structure.text_extractable(store, material_id)


@dataclass(frozen=True, slots=True)
class PrintedPage:
    """Where a printed page number points in this file."""

    printed: int
    locator: int | None
    # The other locators printed with the same number (a merged file repeats).
    also: tuple[int, ...] = ()
    # The printed ranges this file has, for the failure message.
    ranges: str = ""

    def note(self, verb: str) -> str:
        """The disclosure when the number is on several pages, else ""."""
        if not self.also or self.locator is None:
            return ""
        every = sorted((self.locator, *self.also))
        listed = ", ".join(str(at) for at in every[:-1]) + f" and {every[-1]}"
        return (
            f"This file has printed page {self.printed} on PDF pages {listed}; "
            f"{verb} {self.locator}."
        )

    def failure(self) -> str:
        if self.ranges:
            return (
                f"No page of this document is printed {self.printed}. "
                f"Its printed page numbers are {self.ranges}."
            )
        return (
            "This document has no printed page numbers that could be read; "
            "use the PDF page number (locator) instead."
        )


def resolve_printed_page(
    store: ReadingStore, material_id: str, printed: int, *, near: int | None = None
) -> PrintedPage:
    """Map a printed page number to a locator, nearest to *near* when it repeats."""
    labels = page_labels(store, material_id)
    found = labels.locators(printed)
    if not found:
        return PrintedPage(printed=printed, locator=None, ranges=labels.ranges())
    target = min(found, key=lambda at: (abs(at - near), at)) if near else found[0]
    return PrintedPage(
        printed=printed,
        locator=target,
        also=tuple(at for at in found if at != target),
        ranges=labels.ranges(),
    )


def outline_for(store: ReadingStore, material_id: str) -> list[OutlineEntry]:
    """The outline every caller shows: the stored one, else one derived from the PDF.

    A PDF without bookmarks stores no outline (first lines of pages are not
    contents). Its numbered headings and chapter openers are found once per
    revision, from the stored text and the raw file, and persisted
    (:mod:`deeptutor.reading.structure`).
    """
    entries = store.outline(material_id)
    manifest = store.manifest(material_id)
    if entries or manifest.render_mode != "pdf":
        return entries
    return list(structure.derived_outline(store, material_id))


def _filename_title(filename: str) -> str:
    return " ".join(re.sub(r"[_\-]+", " ", Path(filename).stem).split())


def display_pdf_metadata_title(title: str, filename: str) -> str:
    """Use the uploaded filename when a PDF title is an absolute authoring path."""
    if _PDF_TITLE_PATH.fullmatch(title.strip()):
        return _filename_title(filename)
    return title


def display_title(manifest: MaterialManifest) -> str:
    """Show the document title or use its filename for converter metadata."""
    title = " ".join((manifest.title or "").split())
    filename = manifest.filename or ""
    if manifest.render_mode == "pdf":
        title = display_pdf_metadata_title(title, filename)
    if title and not _JUNK_TITLE.search(title):
        return title
    return _filename_title(filename) or title


def unit_timestamps(store: ReadingStore, manifest: MaterialManifest) -> dict[int, str]:
    """Locator → clock time, for timed media only. Empty for documents."""
    if manifest.render_mode not in {"video", "audio"}:
        return {}
    return {
        ref.locator: ref.title
        for ref in store.unit_references(manifest.material_id)
        if ref.title and ref.source_href.startswith("#t=")
    }


def render_outline(store: ReadingStore, material_id: str, *, max_chars: int | None = None) -> str:
    """A compact outline for the model: one line per row, locator first.

    ``max_chars`` bounds the whole text (the chat contents block); rows are
    then dropped deepest level first, as in :func:`_trim_outline`.
    """
    manifest = store.manifest(material_id)
    entries = outline_for(store, material_id)
    label = manifest.unit
    title = display_title(manifest) if manifest.title else ""
    header = f"{manifest.filename} — {manifest.unit_count} {label}s" + (
        f", titled “{title}”" if title else ""
    )
    if not entries:
        return f"{header}\n(no outline available; read {label}s directly)"

    printed = page_labels(store, material_id)
    trimmed, omitted = _trim_outline(entries)
    rows = []
    for entry in trimmed:
        indent = "  " * max(0, entry.level - 1)
        page = printed.label(entry.locator)
        rows.append(
            f"{indent}{label} {entry.locator}{f' (printed {page})' if page else ''}: "
            f"{entry.title or '(untitled)'}"
        )
    if max_chars is not None:
        # Room for the header, the blank line and the omission note.
        kept = _fit_rows(trimmed, rows, max_chars - len(header) - 70)
        omitted += len(rows) - len(kept)
        rows = [rows[index] for index in kept]
    lines = [header, "", *rows]
    if omitted:
        lines.append(f"… {omitted} more rows omitted; ask for a range to see them.")
    return "\n".join(lines)


def _fit_rows(entries: Sequence[OutlineEntry], rows: Sequence[str], budget: int) -> list[int]:
    """Indexes of the rows to keep within *budget* characters, in order.

    Every row of the deepest level that fits whole is kept; the next level is
    then shared out evenly, the first few under each parent, so a long book
    still shows its every chapter and some of each chapter's sections rather
    than all of chapter one.
    """

    def size(indexes: Sequence[int]) -> int:
        return sum(len(rows[index]) + 1 for index in indexes)

    if size(range(len(rows))) <= budget:
        return list(range(len(rows)))
    kept: list[int] = []
    depth = 0
    for level in sorted({entry.level for entry in entries}):
        candidate = [index for index, entry in enumerate(entries) if entry.level <= level]
        if size(candidate) > budget:
            break
        kept, depth = candidate, level
    if not kept:
        # Not even the top level fits: as many of its rows as do, in order.
        top = min(entry.level for entry in entries)
        for index, entry in enumerate(entries):
            if entry.level == top and size([*kept, index]) <= budget:
                kept.append(index)
        return kept
    # The rank of each next-level row among its parent's children.
    rank: dict[int, int] = {}
    count = 0
    for index, entry in enumerate(entries):
        if entry.level <= depth:
            count = 0
        elif entry.level == depth + 1:
            rank[index] = count
            count += 1
    best = kept
    for share in range(1, max(rank.values(), default=-1) + 2):
        candidate = sorted([*kept, *(index for index, at in rank.items() if at < share)])
        if size(candidate) > budget:
            break
        best = candidate
    return best


def _trim_outline(entries: Sequence[OutlineEntry]) -> tuple[list[OutlineEntry], int]:
    """Bound an outline, preferring shallow rows when it must be cut.

    Dropping the deepest levels first keeps the document's shape legible; the
    alternative (a hard head-slice) would strand the model in chapter one.
    """
    if len(entries) <= MAX_OUTLINE_ROWS:
        return list(entries), 0
    for max_level in range(1, 7):
        kept = [entry for entry in entries if entry.level <= max_level]
        if len(kept) > MAX_OUTLINE_ROWS:
            shallower = [entry for entry in entries if entry.level < max_level]
            if shallower:
                return shallower[:MAX_OUTLINE_ROWS], len(entries) - len(
                    shallower[:MAX_OUTLINE_ROWS]
                )
            break
    return list(entries[:MAX_OUTLINE_ROWS]), len(entries) - MAX_OUTLINE_ROWS


def material_summary(manifest: MaterialManifest) -> str:
    """One line describing a material, for prompts and pickers."""
    size_kb = max(1, manifest.byte_size // 1024)
    return (
        f"{manifest.filename} ({manifest.unit_count} {manifest.unit}s, "
        f"{manifest.char_count} chars, {size_kb} KB)"
    )


__all__ = [
    "EvidenceAnchor",
    "MAX_LOCATORS_PER_READ",
    "MAX_OUTLINE_ROWS",
    "PrintedPage",
    "QuoteCheck",
    "RenderedUnits",
    "display_title",
    "locator_phrase",
    "material_summary",
    "outline_for",
    "page_labels",
    "parse_locators",
    "render_outline",
    "resolve_printed_page",
    "render_units",
    "search_material",
    "text_extractable",
    "unit_timestamps",
    "verify_quote",
]
