"""Shared plumbing for the reading tools.

Split out of :mod:`deeptutor.capabilities.reading.tools` so that module (and the
figure tool beside it) stay under the repository's file-size limit. The names
here are re-exported by ``tools`` unchanged, so existing importers keep working.
"""

from __future__ import annotations

import asyncio
import importlib
import logging
import re
from typing import Any, NamedTuple

from deeptutor.capabilities.reading.sources import (
    DOCUMENT_TOOLS,
    SOURCE_KWARG,
    SOURCES_KWARG,
    ReadingSource,
    SourceRoster,
    SourceUnavailable,
    source_manifest,
)
from deeptutor.core.tool_protocol import BaseTool, ToolResult
from deeptutor.tools.prompting import load_prompt_hints

logger = logging.getLogger(__name__)

# Private, server-injected kwarg carrying the open material.
MATERIAL_KWARG = "_material_id"
WORKSPACE_KWARG = "_reading_workspace_id"
BINDING_KWARG = "_reading_binding"
# True when the material is a PDF the user attached in plain chat (no reader open).
CHAT_ATTACHED_KWARG = "_reading_chat_attached"
# Set by ``augment_kwargs`` when this turn's finished intent call asked to
# underline: the emphasis a goto or annotate gets when the model passes none.
DEFAULT_EMPHASIS_KWARG = "_reading_default_emphasis"
PASSAGE_INTENT_KWARG = "_reading_passage_intent"
# Said when that default was used, so the answer can say it.
AS_ASKED_NOTE = " Underlined, as the user asked."
# Set by the post-loop follow-through; the result metadata then says so.
ORIGIN_KWARG = "_reading_origin"
# Keys the tools write into the per-turn binding dict, read by the follow-through.
READ_LOCATORS_KEY = "read_locators"
SHOWN_KEY = "shown_verified"
COMPARED_KEY = "compared_verified"
# One compact record per reader action this turn, for the turn's ledger line.
ACTIONS_KEY = "reader_actions"
# The numbers in the user's own message this turn (digit runs, any script's
# digits), put on the binding by ``augment_kwargs``: a printed page counts as
# shown only when the user named it.
USER_NUMBERS_KEY = "user_numbers"
# Statement and definition hits the model has seen this turn (search results
# and the workspace-search note), first seen first: what a later mark on body
# text, a heading or an example is compared against.
CANDIDATES_KEY = "seen_candidates"
MAX_CANDIDATES = 6
CANDIDATE_SNIPPET_CHARS = 120
# A candidate this close to the mark (same page) is the mark's own passage.
CANDIDATE_NEAR_CHARS = 200
# Marks that may not be the passage asked for, when a statement was in sight.
_POINTED_KINDS = ("body", "heading", "example")
# Reader tools whose calls the ledger records, failed ones included.
READER_TOOL_ACTIONS = {
    "reader_goto": "goto",
    "reader_annotate": "annotate",
    "reader_compare": "compare",
    "reader_present": "present",
}
# How many sections a read names: enough to say where the pages sit and where
# the section goes on, few enough to stay one line.
SECTIONS_PER_READ = 3
# Said after a verified mark whose kind changes what the model should do next;
# other kinds need no advice.
KIND_GUIDANCE = {
    "heading": (
        " This is a heading: it marks where the section starts. If the user asked for a "
        "definition or a statement, quote that sentence instead."
    ),
    "contents": " This is a contents entry, not the passage itself.",
    "example": " This is inside a worked example.",
}


class _ReadingToolBase(BaseTool):
    """Shared plumbing: resolve the injected material and the store."""

    def get_prompt_hints(self, language: str = "en"):
        return load_prompt_hints(self.name, language=language)

    @staticmethod
    def _material_id(kwargs: dict[str, Any]) -> str:
        source = kwargs.get(SOURCE_KWARG)
        if isinstance(source, ReadingSource):
            return source.material_id
        roster = kwargs.get(SOURCES_KWARG)
        if isinstance(roster, SourceRoster) and roster.default is None:
            raise _NoMaterial()
        binding = kwargs.get(BINDING_KWARG)
        bound_id = binding.get("material_id") if isinstance(binding, dict) else ""
        material_id = str(bound_id or kwargs.get(MATERIAL_KWARG) or "").strip()
        if not material_id:
            raise _NoMaterial()
        from deeptutor.multi_user.learning_access import assert_learning_material

        assert_learning_material(material_id)
        return material_id

    @staticmethod
    def _store():
        # Imported inside the call: ``reading.store`` reaches the path service,
        # which reaches the runtime and the tool registry — importing it at
        # module scope would close that cycle through the builtin registry.
        from deeptutor.reading import ReadingStore

        return ReadingStore()

    @staticmethod
    def _catalog():
        from deeptutor.reading import ReadingCatalogStore

        return ReadingCatalogStore()

    @staticmethod
    def _failure(message: str) -> ToolResult:
        return ToolResult(content=message, success=False)


def _document_binding(kwargs: dict[str, Any]) -> Any:
    binding = kwargs.get(BINDING_KWARG)
    source = kwargs.get(SOURCE_KWARG)
    if not isinstance(binding, dict) or not isinstance(source, ReadingSource):
        return binding
    if binding.get("material_id") == source.material_id:
        return binding
    return binding.setdefault("source_bindings", {}).setdefault(
        source.handle, {"material_id": source.material_id}
    )


async def _printed_page(store: Any, material_id: str, kwargs: dict[str, Any]) -> Any:
    """Resolve ``printed_page``: a PrintedPage, a failure ToolResult, or None if absent.

    When the number is printed on several pages of a merged file, the one
    nearest to where this turn last looked is meant most often.
    """
    from deeptutor.reading import resolve_printed_page

    raw = kwargs.get("printed_page")
    if raw in (None, ""):
        return None
    try:
        printed = int(raw)
    except (TypeError, ValueError):
        return ToolResult(content="printed_page must be a page number.", success=False)
    binding = kwargs.get(BINDING_KWARG)
    near = None
    if isinstance(binding, dict):
        scoped = isinstance(kwargs.get(SOURCE_KWARG), ReadingSource)
        shown = [
            row["locator"]
            for row in binding.get(ACTIONS_KEY) or []
            if row.get("locator") and (not scoped or row.get("material_id") == material_id)
        ]
        read = _document_binding(kwargs).get(READ_LOCATORS_KEY) or []
        try:
            near = int((shown or read)[-1]) if shown or read else None
        except (TypeError, ValueError):
            near = None
    resolved = await asyncio.to_thread(resolve_printed_page, store, material_id, printed, near=near)
    if resolved.locator is None:
        return ToolResult(content=resolved.failure(), success=False)
    return resolved


def _printed_note(printed: Any, given: Any, verb: str) -> str:
    """What the result says when a printed page was ambiguous or overrode a locator."""
    note = printed.note(verb)
    if given not in (None, "") and str(given).strip() != str(printed.locator):
        note += (" " if note else "") + (
            f"Printed page {printed.printed} is PDF page {printed.locator}; "
            f"the locator {str(given).strip()} was not used."
        )
    return note


def _printed_metadata(printed: Any) -> dict[str, Any]:
    row: dict[str, Any] = {"page_label": str(printed.printed)}
    if printed.also:
        row["page_label_also"] = list(printed.also)
    return row


def _label_metadata(labels: Any, locator: int) -> dict[str, Any]:
    """``page_label`` (and ``page_label_also``) for a result's final locator; {} if unknown."""
    label = labels.label(locator)
    if not label:
        return {}
    also = [at for at in labels.locators(int(label)) if at != locator]
    return {"page_label": label, **({"page_label_also": also} if also else {})}


def _grounding(material_id: str, manifest: Any, anchor: Any) -> dict[str, Any]:
    """How firmly a shown passage is tied to the source, and where exactly.

    ``located``  the server found the words and the rectangles to draw;
    ``text``     the words are in the unit, but it has no page geometry;
    ``none``     nothing was verified, so nothing may be marked.

    The ``id`` names the evidence itself (material, revision, range), so two
    actions on the same passage can be told from two passages. It carries the
    whole material id: a prefix could name two documents, and the id is what
    a later turn or another surface uses to find the evidence again.
    """
    if anchor is None:
        return {"grounding": "none"}
    row = anchor.to_metadata()
    row["id"] = _anchor_id(material_id, manifest, anchor)
    return {"grounding": "located" if anchor.located else "text", "anchor": row}


def _anchor_id(material_id: str, manifest: Any, anchor: Any) -> str:
    """``material_id@revision#locator:start-end``: the evidence itself."""
    return f"{material_id}@{manifest.revision}#{anchor.locator}:{anchor.start}-{anchor.end}"


def _target_id(material_id: str, manifest: Any, locator: int, anchor: Any) -> str:
    """The reader action's ``target_id``: the anchor id, or ``material_id@revision#locator``.

    One key for one reader action, so the browser's receipts and the next turn
    name the same target. A verified passage is its anchor (the same string as
    ``anchor.id``); a bare jump, or a mark without an anchor, is its page.
    """
    if anchor is not None:
        return _anchor_id(material_id, manifest, anchor)
    return f"{material_id}@{manifest.revision}#{locator}"


def _material_summary(manifest: Any) -> dict[str, Any]:
    from deeptutor.reading import display_title

    return {
        "title": display_title(manifest),
        "filename": manifest.filename,
        "kind": manifest.render_mode,
        "unit_count": manifest.unit_count,
    }


# -- document structure (passage kinds, sections) ------------------------------


def _structure() -> Any:
    """The document-structure module, or None when it cannot be imported.

    Looked up at call time, and every caller degrades to the output it gave
    before kinds and sections existed: a label must never fail a reading call.
    """
    try:
        return importlib.import_module("deeptutor.reading.structure")
    except Exception:
        logger.debug("document structure unavailable", exc_info=True)
        return None


def _kind_label(kind: str) -> str:
    """The reader-facing name of a passage kind ("worked example"), or ""."""
    if not kind:
        return ""
    labels = getattr(_structure(), "KIND_LABELS", None)
    return str(labels.get(kind) or "") if isinstance(labels, dict) else ""


def _hit_line(hit: Any, where: str, snippet: str) -> str:
    """One search hit: ``- page 278 (printed page 550) · 13.5 Bayes' Theorem · statement: …``.

    Shared by ``search_material`` and the workspace-search note, so the two
    never word a hit differently. Section and kind are left out when unknown,
    and so is ``body``: ordinary text is what an unlabelled hit is, and every
    hit of a document without structure is body, which then reads exactly as
    it did before kinds existed. The labelled ones stand out against it.

    A statement with a run-in head is named by it, and its section follows in
    parentheses: ``- page 278 · statement “Bayes’ Theorem” (in 13.5.2 …): …``.
    Live, the section alone (the outline's last entry before the page) named a
    neighbouring subsection, and the model passed the statement by for the
    introduction two pages earlier.
    """
    section = str(getattr(hit, "section", "") or "").strip()
    kind = str(getattr(hit, "kind", "") or "")
    title = str(getattr(hit, "title", "") or "").strip()
    label = _kind_label(kind) if kind != "body" else ""
    if kind == "statement" and title and label:
        return f"- {where} · {label} “{title}”{f' (in {section})' if section else ''}: {snippet}"
    head = where
    if section:
        head += f" · {section}"
    if label:
        head += f" · {label}"
    return f"- {head}: {snippet}"


def _remember_candidates(binding: Any, hits: Any) -> None:
    """Keep the statement and definition hits the model was just shown, on the turn's binding.

    Language-free: what qualifies is the hit's kind, from the document's
    typography, not any wording of the question.
    """
    if not isinstance(binding, dict):
        return
    seen = binding.setdefault(CANDIDATES_KEY, [])
    for hit in hits or ():
        kind = str(getattr(hit, "kind", "") or "")
        if kind not in ("statement", "definition"):
            continue
        locator, offset = int(hit.locator), int(getattr(hit, "offset", 0) or 0)
        if any((row["locator"], row["offset"]) == (locator, offset) for row in seen):
            continue
        if len(seen) >= MAX_CANDIDATES:
            return
        words = " ".join(str(getattr(hit, "snippet", "") or "").split())
        if len(words) > CANDIDATE_SNIPPET_CHARS:
            words = words[: CANDIDATE_SNIPPET_CHARS - 1] + "…"
        seen.append(
            {
                "locator": locator,
                "offset": offset,
                "kind": kind,
                "title": str(getattr(hit, "title", "") or ""),
                "snippet": words,
            }
        )


def _candidate_line(binding: Any, anchor: Any, kind: str, labels: Any, unit: str) -> str:
    """Name a statement the model saw this turn when it marked something else; "" if none.

    Live: search listed the Bayes statement on 278 first, the model marked the
    introduction on 276 (verified body text) and stopped. Statements come
    before definitions, then first seen first. Not said when the mark is
    itself a statement or definition, or when the user named the printed page
    marked: then that page is what was asked for.
    """
    if kind not in _POINTED_KINDS or anchor is None or not isinstance(binding, dict):
        return ""
    label = labels.label(anchor.locator) if labels is not None else ""
    if label and label in (binding.get(USER_NUMBERS_KEY) or ()):
        return ""
    near_start = int(anchor.start) - CANDIDATE_NEAR_CHARS
    near_end = int(anchor.end) + CANDIDATE_NEAR_CHARS
    others = [
        row
        for row in binding.get(CANDIDATES_KEY) or ()
        if not (row["locator"] == anchor.locator and near_start <= row["offset"] <= near_end)
    ]
    best = next((r for r in others if r["kind"] == "statement"), None) or next(
        (r for r in others if r["kind"] == "definition"), None
    )
    if best is None:
        return ""
    from deeptutor.reading import locator_phrase

    where = locator_phrase(
        unit, best["locator"], labels.label(best["locator"]) if labels is not None else ""
    )
    noun = _kind_label(best["kind"]) or best["kind"]
    return (
        f"Your search this turn found a {noun} on {where}: “{best['snippet']}”. "
        f"If the user asked for the {noun} itself, mark that."
    )


def _span_phrase(unit: str, first: int, last: int) -> str:
    return f"{unit}s {first}–{last}" if last > first else f"{unit} {first}"


def _sections_line(store: Any, material_id: str, unit: str, locators: Any) -> str:
    """Name the sections the units just read belong to, with their spans; "" if unknown.

    A page read on its own does not say that its section goes on, or that the
    statement it introduces is two pages later; the section's span does. First
    the innermost section that covers the whole read and continues beyond it
    (on PDF 276: "13.5 Bayes' Theorem (pages 276–283)"), then the sections that
    sit on these pages, in document order; at most ``SECTIONS_PER_READ``. The
    wider containers (the chapter) are left out. Spans are in locators: they
    are what the model passes back to the tools.
    """
    read = sorted({int(n) for n in locators or ()})
    structure = _structure()
    if not read or structure is None:
        return ""
    first, last = read[0], read[-1]
    try:
        spans = list(structure.sections_between(store, material_id, first, last) or ())
    except Exception:
        logger.info("sections for %s unavailable", material_id, exc_info=True)
        return ""

    def _end(span: Any) -> int:
        return max(int(span.locator), int(span.end_locator or span.locator))

    # Only sections that hold a unit actually read ("3,12,17" skips 4-11).
    on_pages = sorted(
        (s for s in spans if any(int(s.locator) <= n <= _end(s) for n in read)),
        key=lambda s: (int(s.locator), int(getattr(s, "offset", 0) or 0)),
    )

    def _covers(span: Any) -> bool:
        return int(span.locator) <= first and _end(span) >= last

    # The deepest section the read sits inside that goes on past it; on a tie
    # the later one (on 276, 13.5 starting there, not 13.4 ending there). One
    # that only spans the pages read (13.5.1 on 276) is on them, not around.
    around = [s for s in on_pages if _covers(s) and (int(s.locator) < first or _end(s) > last)]
    inner = max(
        around,
        key=lambda s: (int(s.level), int(s.locator), int(getattr(s, "offset", 0) or 0)),
        default=None,
    )
    # Left out: the wider containers that began before these pages (the
    # chapter). One whose heading is on them stays, even when it spans no more
    # than the section inside it.
    rest = [
        s
        for s in on_pages
        if s is not inner
        and not (
            inner is not None
            and _covers(s)
            and int(s.locator) < first
            and int(s.level) < int(inner.level)
        )
    ]
    chosen = ([inner] if inner is not None else []) + rest
    rows = [
        f"{str(s.title).strip()} ({_span_phrase(unit, int(s.locator), _end(s))})"
        for s in chosen[:SECTIONS_PER_READ]
        if str(s.title or "").strip()
    ]
    if not rows:
        return ""
    where = f"this {unit}" if len(read) == 1 else f"these {unit}s"
    return f"Sections on {where}: " + "; ".join(rows)


class PassageIdentity(NamedTuple):
    """What a verified passage is, where it sits, and for a heading, where its section says it."""

    kind: str = ""
    section: str = ""
    # One line naming the section's statement or definition, when the marked
    # passage is the heading over it; "" otherwise.
    pointer: str = ""
    # A statement's run-in head ("Bayes’ Theorem"), when it has one.
    head: str = ""


# A section number in front of a title ("13.5 ", "2.1.3. "): the words after it
# are what the section's own statement repeats.
_SECTION_NUMBER = re.compile(r"^\s*\d+(?:\.\d+)*\.?\s+")
# Search hits scanned for the section's statement: one per page, ranked, so a
# section of a few dozen pages is covered.
_POINTER_SEARCH_LIMIT = 20
POINTER_SNIPPET_CHARS = 120


def _passage_identity(
    store: Any, material_id: str, anchor: Any, quote: str, unit: str = "page"
) -> PassageIdentity:
    """Kind, section title and (for a heading) the section's statement; empty when unknown.

    One worker-thread call for every structure lookup a mark needs.
    """
    structure = _structure()
    if structure is None or anchor is None:
        return PassageIdentity()
    kind = section = pointer = ""
    span = None
    try:
        kind = str(
            structure.passage_kind(
                store, material_id, anchor.locator, anchor.start, anchor.end, query=quote
            )
            or ""
        )
    except Exception:
        logger.info("passage kind for %s unavailable", material_id, exc_info=True)
    try:
        span = structure.section_of(store, material_id, anchor.locator, anchor.start)
        section = str(getattr(span, "title", "") or "").strip()
    except Exception:
        logger.info("section for %s unavailable", material_id, exc_info=True)
    if kind == "heading" and span is not None:
        pointer = _section_pointer(store, material_id, unit, span)
    head = ""
    if kind == "statement":
        try:
            head = str(
                structure.statement_head(store, material_id, anchor.locator, anchor.start) or ""
            ).strip()
        except Exception:
            logger.info("statement head for %s unavailable", material_id, exc_info=True)
    return PassageIdentity(kind, section, pointer, head)


def _section_pointer(store: Any, material_id: str, unit: str, span: Any) -> str:
    """Where a section states what its heading names: one line, or "".

    Live, the model marked the heading of 13.5 three times and never reached
    the statement two pages on. The section's own span bounds the search, and
    only a statement or a definition qualifies; the words are the document's,
    from the hit. Best-effort: any failure leaves the result without it.
    """
    title = _SECTION_NUMBER.sub("", str(getattr(span, "title", "") or "")).strip()
    if not title:
        return ""
    try:
        from deeptutor.reading import locator_phrase, page_labels, search_material

        first = int(span.locator)
        last = max(first, int(getattr(span, "end_locator", 0) or first))
        # Every occurrence in the section, classified: search lists one hit per
        # page, so a definition just below the heading on the heading's own
        # page ("4.1 Episodic Memory / Episodic memory is the memory of …")
        # was invisible to it.
        structure = _structure()
        answer = (
            structure.section_answer(store, material_id, first, last, title)
            if structure is not None and hasattr(structure, "section_answer")
            else None
        )
        if answer is not None:
            locator, _offset, kind, text = answer
            where = locator_phrase(unit, locator, page_labels(store, material_id).label(locator))
            words = " ".join(str(text).split())
            if len(words) > POINTER_SNIPPET_CHARS:
                words = words[: POINTER_SNIPPET_CHARS - 1] + "…"
            return f"The section's {_kind_label(kind) or kind}: {where}: “{words}”"
        found = search_material(store, material_id, title, limit=_POINTER_SEARCH_LIMIT)
        if getattr(found, "phrase", ""):
            # Only part of the title matched: what it finds is about those
            # words, not necessarily what this section states.
            return ""
        hit = next(
            (
                hit
                for hit in found.hits
                if getattr(hit, "kind", "") in ("statement", "definition")
                and first <= int(hit.locator) <= last
            ),
            None,
        )
        if hit is None:
            return ""
        where = locator_phrase(
            unit, hit.locator, page_labels(store, material_id).label(hit.locator)
        )
    except Exception:
        logger.info("section statement for %s unavailable", material_id, exc_info=True)
        return ""
    label = _kind_label(hit.kind) or hit.kind
    words = " ".join(str(hit.snippet or "").split())
    if len(words) > POINTER_SNIPPET_CHARS:
        words = words[: POINTER_SNIPPET_CHARS - 1] + "…"
    return f"The section's {label}: {where}: “{words}”"


def _identity_phrase(kind: str, section: str, head: str = "") -> str:
    """ "a statement (“Bayes’ Theorem”) in 13.5 …", "a passage in 2.1 Memory", or ""."""
    label = _kind_label(kind)
    if kind == "body" and label:
        what = f"body {label}"  # "body text": "a text" reads as a separate document
    elif label:
        what = f"{'an' if label[0] in 'aeiou' else 'a'} {label}"
        if kind == "statement" and head:
            what += f" (“{head}”)"
    elif section:
        what = "a passage"
    else:
        return ""
    return f"{what} in {section}" if section else what


# How much of a partial mark's end the result quotes back.
PARTIAL_TAIL_CHARS = 40


def _partial_note(anchor: Any, kind: str) -> str:
    """Say what a partial mark covers and what it does not.

    The verifier marks a quote's prose head when the rest is a formula this
    PDF extracts in another order (live: both definitions of conditional
    probability failed on "P(E|F) = P(E∩F)/P(F)" against "P(E|F) = P(E F) P(F) ∩").
    The model must not claim the formula was checked.
    """
    words = " ".join(str(getattr(anchor, "display_text", "") or "").split())
    if len(words) > PARTIAL_TAIL_CHARS:
        tail = words[-PARTIAL_TAIL_CHARS:]
        if words[-PARTIAL_TAIL_CHARS - 1] != " " and " " in tail:
            tail = tail.split(" ", 1)[1]  # start on a whole word
        words = "… " + tail.lstrip()
    noun = _kind_label(kind) if kind in ("statement", "definition") else ""
    return (
        f" Marked the {noun or 'quote'}'s words up to “{words}” (the document's wording); "
        "the formula after it is laid out differently in this PDF and was not checked."
    )


def _identity_metadata(kind: str, section: str) -> dict[str, str]:
    """Optional ``passage_kind`` (the raw kind, as the eval and web compare it) and ``section``."""
    return {
        **({"passage_kind": kind} if kind else {}),
        **({"section": section} if section else {}),
    }


def _intent_emphasis(kwargs: dict[str, Any]) -> str:
    """The emphasis the turn's intent asked for when the model passed none; "" otherwise.

    Live: "Underline the sentence …", intent ``underline``, and the model's
    verified goto left ``emphasis`` out, so the server highlighted instead. An
    explicit emphasis from the model always wins.
    """
    if kwargs.get("emphasis") not in (None, ""):
        return ""
    value = str(kwargs.get(DEFAULT_EMPHASIS_KWARG) or "")
    return value if value == "underline" else ""


class _NoMaterial(RuntimeError):
    """Raised when the turn has no open material (should be unreachable)."""


def _note_turn(tool_name: str, kwargs: dict[str, Any], result: ToolResult) -> None:
    """Record, on the turn's binding, what was read and whether a passage was shown.

    A failed reader call is recorded too: "asked to show page 900 and was
    refused" is part of what the turn did, and the eval reads it from the ledger.
    """
    metadata = result.metadata if isinstance(result.metadata, dict) else None
    origin = str(kwargs.get(ORIGIN_KWARG) or "")
    binding = kwargs.get(BINDING_KWARG)
    if not result.success:
        if isinstance(binding, dict) and tool_name in READER_TOOL_ACTIONS:
            _record_failure(binding, tool_name, origin, kwargs)
            if tool_name == "reader_compare":
                binding.pop(COMPARED_KEY, None)
            elif tool_name != "reader_present" and str(kwargs.get("quote") or "").strip():
                # A refused attempt at a passage, like an unverified one.
                binding.pop(SHOWN_KEY, None)
        return
    if metadata is None:
        return
    if origin and metadata.get("reader_action"):
        metadata["origin"] = origin
    if not isinstance(binding, dict):
        return
    if tool_name == "read_material":
        seen = _document_binding(kwargs).setdefault(READ_LOCATORS_KEY, [])
        seen.extend(int(n) for n in metadata.get("locators") or [] if int(n) not in seen)
    elif metadata.get("reader_action") in {"goto", "annotate"}:
        _note_shown(binding, tool_name, kwargs, metadata)
    elif metadata.get("reader_action") == "compare" and metadata.get("verified"):
        binding[COMPARED_KEY] = True
        binding.setdefault(ACTIONS_KEY, []).append(
            {
                "tool": tool_name,
                "action": "compare",
                "origin": origin or "model",
                "verified": True,
                "relationship": metadata.get("relationship"),
                "sides": [
                    {
                        "material_id": side["material_id"],
                        "material_revision": side["material_revision"],
                        "source_handle": side.get("source_handle"),
                        "locator": side["locator"],
                        "evidence": side["target_id"],
                    }
                    for side in metadata["sides"]
                ],
            }
        )
    if metadata.get("reader_action") in {"goto", "annotate", "present"} or metadata.get(
        "passage_inspection"
    ):
        _record_action(binding, tool_name, origin, metadata)


def _note_shown(
    binding: dict[str, Any], tool_name: str, kwargs: dict[str, Any], metadata: dict[str, Any]
) -> None:
    """Keep ``SHOWN_KEY`` true only while this turn's latest attempt at a passage holds.

    The redirect and the follow-through both stand down once it is set, so it
    must not be set by anything short of what the user asked for:

    * a verified mark sets it (a partial one too: its words are the document's);
    * a later quoted attempt that fails clears it: the model's own next try
      says the earlier mark was not the passage it wanted (live: a verified
      heading on 276, then a failed quote of the statement on 278);
    * a bare jump to a printed page sets it only when the user's own message
      has that number ("take me to page 548"). The model passes printed pages
      on its own now that hit lines show them, and with a failed quote that
      switched off the guard on every turn of one live case.
    """
    if metadata.get("verified"):
        binding[SHOWN_KEY] = True
    elif metadata.get("quote_given"):
        binding.pop(SHOWN_KEY, None)
    elif (
        tool_name == "reader_goto"
        and kwargs.get("printed_page") not in (None, "")
        and str(metadata.get("page_label") or "") in (binding.get(USER_NUMBERS_KEY) or ())
    ):
        binding[SHOWN_KEY] = True


def _record_action(
    binding: dict[str, Any], tool_name: str, origin: str, metadata: dict[str, Any]
) -> None:
    """Append the action to the turn's ledger; no document text goes in it.

    Showing the same evidence the same way twice is flagged ``repeat``, on the
    record and on the result, so the client can fold the second peek into the
    first instead of stacking two identical ones.
    """
    anchor = metadata.get("anchor")
    evidence = str(anchor.get("id") or "") if isinstance(anchor, dict) else ""
    actions = binding.setdefault(ACTIONS_KEY, [])
    action = metadata.get("reader_action") or "inspect"
    repeat = bool(evidence) and any(
        row.get("evidence") == evidence
        and row.get("action") == action
        and row.get("emphasis") == metadata.get("emphasis")
        for row in actions
    )
    actions.append(
        {
            "tool": tool_name,
            "action": action,
            "origin": origin or "model",
            "material_id": metadata.get("material_id"),
            **(
                {
                    "source_handle": metadata["source_handle"],
                    "material_revision": metadata["material_revision"],
                }
                if metadata.get("source_handle")
                else {}
            ),
            "locator": metadata.get("locator"),
            "verified": bool(metadata.get("verified")),
            # An annotation always carries its quote; a present never has one.
            "quote_given": bool(metadata.get("quote_given", action == "annotate")),
            "emphasis": metadata.get("emphasis"),
            "presentation": metadata.get("presentation"),
            "passage_kind": metadata.get("passage_kind") or None,
            "partial": bool(metadata.get("partial")),
            **(
                {"continued": True}
                if isinstance(anchor, dict) and anchor.get("continuation")
                else {}
            ),
            "grounding": metadata.get("grounding"),
            "evidence": evidence or None,
            "repeat": repeat,
        }
    )
    if repeat:
        metadata["repeat"] = True


def _record_failure(
    binding: dict[str, Any], tool_name: str, origin: str, kwargs: dict[str, Any]
) -> None:
    """Append a refused reader call to the ledger, with what it asked for.

    The page asked for goes under ``requested_locator``, not ``locator``: the
    printed-page lookup takes "where this turn last looked" from ``locator``,
    and a refused "page 900" was never looked at.
    """
    try:
        requested = int(kwargs.get("locator"))
    except (TypeError, ValueError):
        requested = 0
    printed = kwargs.get("printed_page")
    source = kwargs.get(SOURCE_KWARG)
    if isinstance(source, ReadingSource):
        material_id = source.material_id
    elif isinstance(kwargs.get(SOURCES_KWARG), SourceRoster) and tool_name in DOCUMENT_TOOLS:
        material_id = None
    else:
        material_id = binding.get("material_id") or kwargs.get(MATERIAL_KWARG)
    binding.setdefault(ACTIONS_KEY, []).append(
        {
            "tool": tool_name,
            "action": READER_TOOL_ACTIONS[tool_name],
            "origin": origin or "model",
            "material_id": str(material_id or "") or None,
            **(source.identity() if isinstance(source, ReadingSource) else {}),
            "failed": True,
            "requested_locator": requested or None,
            **({"printed_page": printed} if printed not in (None, "") else {}),
            "verified": False,
            "quote_given": bool(str(kwargs.get("quote") or "").strip()),
            "presentation": _lower(kwargs.get("presentation") or kwargs.get("state")) or None,
            "evidence": None,
            "repeat": False,
        }
    )


def _lower(value: Any) -> str:
    return str(value or "").strip().lower()


def _resolve_document(tool_name: str, kwargs: dict[str, Any]) -> ReadingSource | None:
    document = kwargs.get("document")
    roster = kwargs.get(SOURCES_KWARG)
    if tool_name not in DOCUMENT_TOOLS or not isinstance(roster, SourceRoster):
        if document is not None:
            raise SourceUnavailable(
                "There is no selectable document handle for this tool in this turn."
            )
        return None
    if tool_name == "search_material" and document == "all":
        return None
    if document is None and roster.default is None:
        raise SourceUnavailable("No default document is available. Use a listed source handle.")
    return roster.resolve(roster.default if document is None else document)


def _qualify_result(result: ToolResult, source: ReadingSource, source_count: int) -> None:
    metadata = result.metadata
    if (
        metadata.get("material_id", source.material_id) != source.material_id
        or metadata.get("material_revision", source.revision) != source.revision
    ):
        raise SourceUnavailable(f"Source {source.handle} changed while the reader was working.")
    identity = source.identity()
    metadata.update(identity)
    metadata["source_count"] = source_count
    for hit in metadata.get("hits") or []:
        hit.update(identity)
    for row in result.sources:
        row.update(identity)
    result.content = f"Source {source.handle}.\n{result.content}"


def _guard(func):
    """Turn engine errors into readable tool failures instead of turn deaths.

    Every outcome, failures included, is noted on the turn's binding; noting
    never changes the result the model gets.
    """

    async def wrapper(self: _ReadingToolBase, **kwargs: Any) -> ToolResult:
        from deeptutor.reading import ReadingError

        name = getattr(self, "name", "")
        kwargs.pop(SOURCE_KWARG, None)
        try:
            source = _resolve_document(name, kwargs)
            if source is not None:
                store = self._store()
                await asyncio.to_thread(source_manifest, store, source)
                kwargs[SOURCE_KWARG] = source
            result = await func(self, **kwargs)
            if source is not None and result.success:
                await asyncio.to_thread(source_manifest, store, source)
                _qualify_result(result, source, len(kwargs[SOURCES_KWARG].sources))
        except _NoMaterial:
            result = self._failure(
                "No reading material is open. Ask the user to open a document in the reader."
            )
        except PermissionError as exc:
            result = self._failure(str(exc))
        except SourceUnavailable as exc:
            result = self._failure(str(exc))
        except ReadingError as exc:
            result = self._failure(str(exc))
        except Exception:  # pragma: no cover - defensive
            logger.warning("reading tool %s failed", getattr(self, "name", "?"), exc_info=True)
            result = self._failure("The reader could not complete that request.")
        try:
            _note_turn(name, kwargs, result)
        except Exception:  # pragma: no cover - defensive
            logger.warning("reading turn note failed", exc_info=True)
        return result

    return wrapper
