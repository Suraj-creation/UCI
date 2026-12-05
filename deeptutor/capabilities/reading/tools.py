"""Tools the immersive-reading capability mounts on the chat loop.

Two families, and the split matters:

**Reading** — ``material_outline`` / ``search_material`` / ``read_material``.
These are how the model gets grounded. Because the material is stored per unit,
every one of them returns a *locator*, so a claim is traceable to "page 12" as a
by-product of how the evidence was fetched rather than as an afterthought the
model has to remember to add.

**Driving the reader** — ``reader_goto`` / ``reader_annotate``. These reach out
of the conversation and act on what the user is looking at. ``reader_goto`` is
the one that makes the mode feel alive: ask "what does chapter three argue?" and
the page turns itself.

The two are guarded differently, on purpose. A **highlight** must be real, so it
is drawn only where the quoted text actually occurs; an unverifiable quote still
moves the view, without lighting anything up. A **saved annotation** is stronger
still — it persists and is written into the exported PDF — so it is refused
outright unless the quote checks out. The asymmetry matters in practice: a user
reading an English paper in Chinese gets translated "quotes" that can never match
verbatim, and refusing to move for those made the reader look broken.

The material id is never a parameter: the capability injects ``_material_id``
server-side via ``augment_kwargs``, so the model cannot read a document the user
has not opened, and cannot get the id wrong. Each call builds its own store,
matching the REST router, so concurrent turns never share mutable state.

UI side-effects travel on ``ToolResult.metadata`` under ``reader_action``, which
the pipeline already forwards to the client as part of the ``tool_result``
event — no new stream channel, no change to the chat engine.
"""

from __future__ import annotations

import asyncio
from itertools import zip_longest
from typing import Any

from deeptutor.capabilities.reading._tool_base import (
    AS_ASKED_NOTE,
    BINDING_KWARG,
    CHAT_ATTACHED_KWARG,
    KIND_GUIDANCE,
    MATERIAL_KWARG,
    PASSAGE_INTENT_KWARG,
    WORKSPACE_KWARG,
    _candidate_line,
    _document_binding,
    _grounding,
    _guard,
    _hit_line,
    _identity_metadata,
    _identity_phrase,
    _intent_emphasis,
    _label_metadata,
    _material_summary,
    _partial_note,
    _passage_identity,
    _printed_metadata,
    _printed_note,
    _printed_page,
    _ReadingToolBase,
    _remember_candidates,
    _sections_line,
    _target_id,
)
from deeptutor.capabilities.reading.compare import ReaderCompareTool
from deeptutor.capabilities.reading.figure_view import ViewFigureTool
from deeptutor.capabilities.reading.heading_redirect import remember_heading
from deeptutor.capabilities.reading.media_notes import render_media_note as _media_note
from deeptutor.capabilities.reading.sources import (
    DOCUMENT_PARAMETER,
    SEARCH_DOCUMENT_PARAMETER,
    SOURCE_KWARG,
    SOURCES_KWARG,
    ReadingSource,
    SourceRoster,
)
from deeptutor.core.tool_protocol import BaseTool, ToolDefinition, ToolParameter, ToolResult

# Mounted together whenever a reading material is open on the turn. Kept here so
# the mount policy and the registration list cannot drift apart.
READING_TOOL_NAMES: tuple[str, ...] = (
    "reading_list_tabs",
    "reading_switch_tab",
    "material_outline",
    "search_material",
    "read_material",
    "view_figure",
    "reader_goto",
    "reader_annotate",
    "reader_compare",
    "reader_present",
)

# Shared UI-intent vocabulary (living-document design, TP2). Unknown values are
# rejected by the tools rather than passed through to the client.
EMPHASIS_VALUES: tuple[str, ...] = ("highlight", "underline", "outline")
ZOOM_VALUES: tuple[str, ...] = ("fit_width", "fit_page", "passage")
# Durable marks are stored annotation kinds; outline is a transient goto effect only.
ANNOTATE_EMPHASIS_VALUES: tuple[str, ...] = ("highlight", "underline")
PRESENTATION_VALUES: tuple[str, ...] = ("peek", "focused", "workspace", "minimized", "closed")

SEARCH_DEFAULT_LIMIT = 8
_SEARCH_MAX_LIMIT = 20

_CHAT_EVIDENCE = (
    "Call reader_goto with a verbatim passage when showing it will clarify "
    "the current teaching point or when the user asks to see it. Use the "
    "definition, example or step itself, and cite the source as [p.N]."
)
# What a verified mark is in chat: the server sends a card with the answer; it
# cannot know whether the user looked at it.
_CHAT_CARD = " A card with the marked passage is attached to your answer."
# What a verified mark is in the reader: the server located and marked it; only
# the browser knows whether the user has the document open to see it.
_READER_MARK = " The reader shows it when the user has the document open."
# An image-only material (a scan stored as marker-only pages before scans
# were refused at ingest): said plainly, never as an empty search.
_NO_TEXT = (
    "This document has no extractable text: it is an image-only scan. OCR is "
    "not supported here, so nothing in it can be searched, read or quoted. "
    "Tell the user so, and do not guess what it says."
)

# A book's own contents, and its reader, speak in the numbers printed on the
# pages; this lets the model pass one through without guessing the PDF page.
_PRINTED_PAGE_PARAMETER = ToolParameter(
    name="printed_page",
    type="integer",
    description=("The page number printed on the page, when the user names a page of their copy."),
    required=False,
)


class ReadingListTabsTool(_ReadingToolBase):
    """Expose source identities without placing every source body in context."""

    name = "reading_list_tabs"

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=(
                "List the material tabs on the current reading table. Returns only "
                "identity, source type and processing status—never document bodies. "
                "Use this before comparing sources or switching to another material."
            ),
            parameters=[],
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        workspace_id = str(kwargs.get(WORKSPACE_KWARG) or "").strip()
        if not workspace_id:
            return self._failure("No reading workspace is open.")
        workspace = await asyncio.to_thread(self._catalog().get_workspace, workspace_id)
        if workspace is None:
            return self._failure("The reading workspace is unavailable.")
        from deeptutor.multi_user.learning_access import learning_material_allowed

        visible_tabs = [
            tab for tab in workspace.tabs if learning_material_allowed(tab.material.material_id)
        ]
        lines = [f"Reading table “{workspace.title}” has {len(visible_tabs)} material(s):"]
        tabs: list[dict[str, Any]] = []
        for tab in visible_tabs:
            material = tab.material
            active = material.material_id == workspace.active_material_id
            lines.append(
                f"- {'ACTIVE — ' if active else ''}{material.title} "
                f"[{material.source_kind.value}; {material.status.value}; id={material.material_id}]"
            )
            tabs.append(
                {
                    "material_id": material.material_id,
                    "title": material.title,
                    "source_kind": material.source_kind.value,
                    "status": material.status.value,
                    "active": active,
                }
            )
        return ToolResult(
            content="\n".join(lines),
            metadata={"workspace_id": workspace_id, "tabs": tabs},
        )


class ReadingSwitchTabTool(_ReadingToolBase):
    """Rebind this turn and the visible reader to one workspace material."""

    name = "reading_switch_tab"

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=(
                "Switch the active reading tab before using outline/search/read tools on "
                "another workspace material. The material must come from reading_list_tabs."
            ),
            parameters=[
                ToolParameter(
                    name="material_id",
                    type="string",
                    description="The exact material id returned by reading_list_tabs.",
                )
            ],
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        workspace_id = str(kwargs.get(WORKSPACE_KWARG) or "").strip()
        material_id = str(kwargs.get("material_id") or "").strip()
        if not workspace_id:
            return self._failure("No reading workspace is open.")
        if not material_id:
            return self._failure("reading_switch_tab needs a material id.")
        from deeptutor.multi_user.learning_access import assert_learning_material

        assert_learning_material(material_id)
        workspace = await asyncio.to_thread(
            self._catalog().set_active_material, workspace_id, material_id
        )
        binding = kwargs.get(BINDING_KWARG)
        if isinstance(binding, dict):
            binding["material_id"] = material_id
        material = next(
            tab.material for tab in workspace.tabs if tab.material.material_id == material_id
        )
        return ToolResult(
            content=f"Switched the reading tools to “{material.title}”.",
            metadata={
                "workspace_id": workspace_id,
                "material_id": material_id,
                "reader_action": "switch_tab",
            },
        )


class MaterialOutlineTool(_ReadingToolBase):
    """The map of the open document — always cheaper than reading to find out."""

    name = "material_outline"

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="material_outline",
            description=(
                "Show the structure of the document the user is reading: its "
                "size and an outline with the locator (page / chapter / slide / "
                "section number) of each heading. Call this FIRST when you need "
                "to find where something is discussed — it is far cheaper than "
                "reading units one by one to look for it."
            ),
            parameters=[DOCUMENT_PARAMETER],
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        from deeptutor.reading import render_outline

        material_id = self._material_id(kwargs)
        store = self._store()
        text = await asyncio.to_thread(render_outline, store, material_id)
        return ToolResult(content=text, metadata={"material_id": material_id})


class SearchMaterialTool(_ReadingToolBase):
    """Locator-addressed search — the retrieval substitute for this mode."""

    name = "search_material"

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="search_material",
            description=(
                "Search the full text of the document the user is reading. "
                "Returns matching locators (page / chapter / slide / section "
                "numbers) with a snippet from each. Use this to find where a "
                "term, name, formula or phrase appears, then read those "
                "locators with read_material."
            ),
            parameters=[
                ToolParameter(
                    name="query",
                    type="string",
                    description=(
                        "Words or a phrase to look for. A verbatim phrase from "
                        "the document matches most precisely."
                    ),
                ),
                ToolParameter(
                    name="limit",
                    type="integer",
                    description=f"Maximum matches to return (default {SEARCH_DEFAULT_LIMIT}).",
                    required=False,
                ),
                SEARCH_DOCUMENT_PARAMETER,
            ],
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        from deeptutor.reading import (
            locator_phrase,
            page_labels,
            search_material,
            text_extractable,
        )

        search_all = kwargs.get("document") == "all"
        material_id = "" if search_all else self._material_id(kwargs)
        query = str(kwargs.get("query") or "").strip()
        if not query:
            return self._failure("search_material needs a non-empty query.")
        limit = _clamp_int(kwargs.get("limit"), SEARCH_DEFAULT_LIMIT, 1, _SEARCH_MAX_LIMIT)
        if search_all:
            return await self._search_all(query, limit, kwargs)

        store = self._store()
        manifest = await asyncio.to_thread(store.manifest, material_id)
        if not await asyncio.to_thread(text_extractable, store, material_id):
            return _no_text_result(material_id, manifest)
        result = await asyncio.to_thread(search_material, store, material_id, query, limit=limit)
        # The statements shown here are what a later mark is compared against.
        _remember_candidates(_document_binding(kwargs), result.hits)

        unit = manifest.unit
        if result.is_empty:
            return ToolResult(
                content=(
                    f'No match for "{query}". Try fewer or different words, or '
                    f"call material_outline to see what the document covers."
                ),
                metadata={
                    "material_id": material_id,
                    "material_revision": manifest.revision,
                    "hits": [],
                },
            )

        # A query with no literal match whose longest literal sub-phrase did
        # match ("definition of conditional probability" -> "conditional
        # probability"): verbatim hits, so say which words, and no warning.
        phrase = str(getattr(result, "phrase", "") or "")
        if phrase:
            matched = f" (matched “{phrase}”)"
        elif result.mode == "terms":
            matched = " (loose term match — verify before citing)"
        else:
            matched = ""
        lines = [f'{len(result.hits)} match(es) for "{query}"{matched}:']
        refs = {
            row.locator: row
            for row in (
                await asyncio.to_thread(store.unit_references, material_id)
                if manifest.render_mode in {"video", "audio"}
                else []
            )
        }
        printed = await asyncio.to_thread(page_labels, store, material_id)
        for hit in result.hits:
            timestamp = refs.get(hit.locator)
            timed_label = f" [{timestamp.title}]" if timestamp and timestamp.title else ""
            where = locator_phrase(unit, hit.locator, printed.label(hit.locator))
            lines.append(_hit_line(hit, f"{where}{timed_label}", hit.snippet))
        if result.truncated:
            lines.append("… more matches exist; narrow the query or raise the limit.")
        # Next-step guidance sits in the tool output, not only in the system
        # prompt: it reaches the model at the moment it is holding the result,
        # which is when it decides whether to quote a snippet directly. These
        # snippets are windowed and may cut mid-sentence, so quoting one
        # verbatim produces a citation that does not match the document.
        lines.append(
            f"→ These are windowed snippets, not the source. Read the {unit}(s) "
            "with read_material before quoting"
            + (
                f". {_evidence_guidance(kwargs)}"
                if kwargs.get(CHAT_ATTACHED_KWARG)
                else ", then call reader_goto to mark the passage for the user."
            )
        )

        return ToolResult(
            content="\n".join(lines),
            sources=[
                {
                    "type": "reading",
                    "material_id": material_id,
                    "material_revision": manifest.revision,
                    "title": manifest.filename,
                    "page": hit.locator,
                    "content": hit.snippet,
                }
                for hit in result.hits
            ],
            metadata={
                "material_id": material_id,
                "material_revision": manifest.revision,
                "mode": result.mode,
                **({"phrase": phrase} if phrase else {}),
                "hits": [hit.to_dict() for hit in result.hits],
            },
        )

    async def _search_all(self, query: str, limit: int, kwargs: dict[str, Any]) -> ToolResult:
        available = []
        unavailable = []
        roster = kwargs[SOURCES_KWARG]
        for source in roster.sources:
            result = await self.execute(**{**kwargs, "document": source.handle, "limit": limit})
            if result.success:
                available.append(
                    list(zip(result.metadata.get("hits") or [], result.sources, strict=True))
                )
            else:
                unavailable.append(source.handle)

        if not available:
            return ToolResult(
                content="None of this turn's document sources could be searched.",
                metadata={"unavailable_documents": unavailable},
                success=False,
            )
        # Keep each book's search ranking, taking one match per book at a time.
        ranked = [row for group in zip_longest(*available) for row in group if row is not None]
        selected = ranked[:limit]
        hits = [hit for hit, _ in selected]
        lines = [f'{len(hits)} match(es) for "{query}" across the available documents:']
        for hit in hits:
            lines.append(f"- {hit['source_handle']}, PDF page {hit['locator']}: {hit['snippet']}")
        if unavailable:
            lines.append(f"Unavailable sources: {', '.join(unavailable)}.")
        if len(ranked) > limit:
            lines.append("… more matches exist; narrow the query or raise the limit.")
        lines.append("Read a hit with its document handle before quoting or marking it.")
        return ToolResult(
            content="\n".join(lines),
            sources=[row for _, row in selected],
            metadata={
                "hits": hits,
                "source_count": len(roster.sources),
                **({"unavailable_documents": unavailable} if unavailable else {}),
            },
        )


def _evidence_guidance(kwargs: dict[str, Any]) -> str:
    if kwargs.get(PASSAGE_INTENT_KWARG) == "compare":
        return (
            "Read the passages for both sides and call reader_compare with the two exact "
            "quotes or anchors. Those passages will support the citations in your answer."
        )
    source = kwargs.get(SOURCE_KWARG)
    roster = kwargs.get(SOURCES_KWARG)
    if not isinstance(source, ReadingSource) or not isinstance(roster, SourceRoster):
        return _CHAT_EVIDENCE
    if not roster.needs_scoped_retrieval:
        return _CHAT_EVIDENCE
    return (
        f'Call reader_goto with document="{source.handle}" and the verbatim passage when it '
        f"helps the learner see the evidence. Cite it as [{source.handle} p.N] with its physical locator."
    )


class ReadMaterialTool(_ReadingToolBase):
    """Verbatim text of specific units — the grounding primitive."""

    name = "read_material"

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="read_material",
            description=(
                "Read the exact text of specific parts of the document the user "
                "is reading, addressed by locator (page / chapter / slide / "
                "section number). Accepts a single number ('12'), a range "
                "('12-14') or a list ('3,12,17'). Every claim you make about "
                "the document should come from text you read here, and should "
                "cite the locator it came from."
            ),
            parameters=[
                ToolParameter(
                    name="locators",
                    type="string",
                    description=(
                        "Which parts to read: '12', '12-14', or '3,12,17'. "
                        "Locators are 1-indexed and match what the reader shows."
                    ),
                    # Not required only so that printed_page can stand alone.
                    required=False,
                ),
                _PRINTED_PAGE_PARAMETER,
                DOCUMENT_PARAMETER,
            ],
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        from deeptutor.reading import render_units, text_extractable, unit_timestamps

        material_id = self._material_id(kwargs)
        spec = kwargs.get("locators")
        store = self._store()
        if not await asyncio.to_thread(text_extractable, store, material_id):
            manifest = await asyncio.to_thread(store.manifest, material_id)
            # No locators in the metadata: nothing was read.
            return _no_text_result(material_id, manifest)
        printed = await _printed_page(store, material_id, kwargs)
        if isinstance(printed, ToolResult):
            return printed
        printed_note = ""
        if printed is not None:
            printed_note = _printed_note(printed, spec, "reading")
            spec = str(printed.locator)
        if spec is None or (isinstance(spec, str) and not spec.strip()):
            return self._failure("read_material needs a locator, e.g. '12' or '12-14'.")

        manifest = await asyncio.to_thread(store.manifest, material_id)
        rendered = await asyncio.to_thread(render_units, store, material_id, spec)

        if rendered.is_empty:
            return ToolResult(
                content=(
                    f"Those {manifest.unit}s contain no extractable text "
                    "(they may be images or scans)."
                ),
                metadata={
                    "material_id": material_id,
                    "material_revision": manifest.revision,
                    "locators": list(rendered.locators),
                },
            )
        stamps = await asyncio.to_thread(unit_timestamps, store, manifest)
        timing = ""
        if stamps:
            timing = "\n\nTimestamp map:\n" + "\n".join(
                f"- {manifest.unit} {locator}: [{stamps[locator]}]"
                for locator in rendered.locators
                if locator in stamps
            )
        media_note = await asyncio.to_thread(
            _media_note, store, material_id, manifest.unit, rendered.locators
        )
        sections = await asyncio.to_thread(
            _sections_line, store, material_id, manifest.unit, rendered.locators
        )
        followup = (
            f"\n\n→ {_evidence_guidance(kwargs)}"
            if kwargs.get(CHAT_ATTACHED_KWARG)
            else "\n\n→ Now call reader_goto with the verbatim sentence you are "
            "about to cite, so the reader marks it, and cite it in "
            + (
                "prose with the exact [MM:SS] or [H:MM:SS] timestamp above."
                if stamps
                else "prose as [p.N]."
            )
        )
        return ToolResult(
            content=(f"{printed_note}\n\n" if printed_note else "")
            + rendered.text
            + (f"\n\n{sections}" if sections else "")
            + timing
            + media_note
            + followup,
            sources=[
                {
                    "type": "reading",
                    "material_id": material_id,
                    "material_revision": manifest.revision,
                    "title": manifest.filename,
                    "page": locator,
                }
                for locator in rendered.locators
            ],
            metadata={
                "material_id": material_id,
                "material_revision": manifest.revision,
                "locators": list(rendered.locators),
                "truncated": rendered.truncated,
                **(_printed_metadata(printed) if printed is not None else {}),
            },
        )


class ReaderGotoTool(_ReadingToolBase):
    """Move the user's viewport — refused unless the quote checks out."""

    name = "reader_goto"

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="reader_goto",
            description=(
                "Point the user's reader at a passage of their document: it moves "
                "to the locator and marks the quote. When to point at a passage is "
                "set by the reading guidance in the system prompt. Pass the exact "
                "quote — if it does not appear in the document nothing is "
                "marked, so quote verbatim rather than paraphrasing. Reading "
                "text with read_material marks nothing for the user; only "
                "this tool does. Use it on the source sentence or worked step "
                "when a learner would benefit from seeing the evidence as you teach."
            ),
            parameters=[
                ToolParameter(
                    name="locator",
                    type="integer",
                    description="The page / chapter / slide / section number to show.",
                    # Not required only so that printed_page can stand alone.
                    required=False,
                ),
                _PRINTED_PAGE_PARAMETER,
                DOCUMENT_PARAMETER,
                ToolParameter(
                    name="quote",
                    type="string",
                    description=(
                        "Verbatim text from that locator to highlight. Keep it "
                        "short (one sentence or phrase) and copy it exactly."
                    ),
                    required=False,
                ),
                ToolParameter(
                    name="emphasis",
                    type="string",
                    description="How the quote is marked. Default highlight.",
                    required=False,
                    enum=list(EMPHASIS_VALUES),
                ),
                ToolParameter(
                    name="zoom",
                    type="string",
                    description="Optional zoom for the shown page.",
                    required=False,
                    enum=list(ZOOM_VALUES),
                ),
                ToolParameter(
                    name="presentation",
                    type="string",
                    description=(
                        "Optional size of the document view: peek (small inline "
                        "preview) for a short excerpt, focused (side panel) when "
                        "teaching from the surrounding page would help, or workspace "
                        "(wide) when the learner wants a wide view."
                    ),
                    required=False,
                    enum=list(PRESENTATION_VALUES),
                ),
            ],
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        from deeptutor.reading import page_labels, unit_timestamps, verify_quote

        options: Any = _goto_options(kwargs)
        if isinstance(options, ToolResult):
            return options
        options["chat"] = bool(kwargs.get(CHAT_ATTACHED_KWARG))
        asked = _intent_emphasis(kwargs)
        if asked:
            options["emphasis"], options["as_asked"] = asked, True
        if not options["presentation"] and options["chat"]:
            # In chat the document is not open: an unsized show is the inline
            # peek, never a panel the model did not ask for.
            options["presentation"] = "peek"

        material_id = self._material_id(kwargs)
        store = self._store()
        manifest = await asyncio.to_thread(store.manifest, material_id)
        # Timed media is cited by clock time, so say where the reader landed in
        # the same units the answer has to use.
        stamps = await asyncio.to_thread(unit_timestamps, store, manifest)

        printed = await _printed_page(store, material_id, kwargs)
        if isinstance(printed, ToolResult):
            return printed
        if printed is not None:
            options["printed_note"] = _printed_note(printed, kwargs.get("locator"), "showing")
        locator = printed.locator if printed is not None else _as_locator(kwargs.get("locator"))
        if not 1 <= (locator or 0) <= manifest.unit_count:
            return self._failure(
                f"reader_goto needs a locator between 1 and {manifest.unit_count}."
            )
        options["labels"] = await asyncio.to_thread(page_labels, store, material_id)
        quote = str(kwargs.get("quote") or "").strip()
        intent = kwargs.get(PASSAGE_INTENT_KWARG)

        if not quote:
            if intent == "compare":
                return self._failure(
                    "Read both passages and give their exact quotes to reader_compare."
                )
            # No claim to verify: a bare navigation request is honoured.
            return _goto_result(
                material_id, locator, quote="", manifest=manifest, stamps=stamps, **options
            )

        check = await asyncio.to_thread(verify_quote, store, material_id, locator, quote)
        if intent == "compare" and (not check.verified or check.partial):
            return self._failure(
                "Comparison requires a fully verified excerpt. Copy the source wording."
            )
        if not check.verified:
            # Move anyway, without a highlight.
            #
            # The locator came from text the model just read; the quote is only
            # what the highlight needs. Refusing the whole jump made the reader
            # sit still for the most ordinary case there is — answering in one
            # language about a document written in another, where the "quote" is
            # the model's own translation and can never match verbatim. Landing
            # on the right page with no highlight is far more useful than not
            # moving at all, and it never paints a highlight over the wrong words.
            return _goto_result(
                material_id,
                locator,
                quote="",
                manifest=manifest,
                stamps=stamps,
                unverified_quote=quote,
                near=check.near,
                **options,
            )
        target = check.found_locator or locator
        # What the marked words are (a statement, a heading…) and where: the
        # model chose them from snippets, and a heading or an introduction
        # looks like an answer until the result says otherwise.
        identity = await asyncio.to_thread(
            _passage_identity, store, material_id, check.anchor, quote, manifest.unit
        )
        result = _goto_result(
            material_id,
            target,
            quote=quote,
            manifest=manifest,
            stamps=stamps,
            corrected_from=locator if target != locator else None,
            anchor=check.anchor,
            also_on=check.also_on,
            kind=identity.kind,
            section=identity.section,
            head=identity.head,
            # One line at most: the heading's own section statement first,
            # else a statement the model saw this turn and passed by.
            pointer=identity.pointer
            or _candidate_line(
                _document_binding(kwargs),
                check.anchor,
                identity.kind,
                options["labels"],
                manifest.unit,
            ),
            partial=bool(getattr(check, "partial", False)),
            **options,
        )
        # A heading whose section states the answer: what the finish guard's
        # heading redirect names, if the turn asked to be shown the passage.
        remember_heading(
            _document_binding(kwargs),
            result.metadata,
            identity.kind,
            identity.section,
            identity.pointer,
        )
        if intent == "compare" or (
            intent == "teach" and identity.kind == "heading" and identity.pointer
        ):
            result.metadata["passage_inspection"] = True
            for field in ("reader_action", "presentation", "zoom"):
                result.metadata.pop(field, None)
            if identity.kind in ("heading", "contents"):
                result.content = (
                    f"The words locate a {identity.kind} entry. Read the substantive passage it points to."
                    + (f" {identity.pointer}" if identity.pointer else "")
                )
            else:
                result.content = (
                    f"Verified passage {result.metadata['target_id']}. "
                    "Use it with the other verified passage in reader_compare."
                )
        return result


class ReaderPresentTool(_ReadingToolBase):
    """Change how the document is shown (minimise, close, expand) without navigating."""

    name = "reader_present"

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=(
                "Change how the user's document view is presented without moving "
                "it: peek (small inline), focused (side panel), workspace (wide), "
                "minimized or closed. Minimise or close it when the topic moves "
                "on; expand it when the user wants to study the document."
            ),
            parameters=[
                ToolParameter(
                    name="state",
                    type="string",
                    description="The presentation state to switch to.",
                    enum=list(PRESENTATION_VALUES),
                ),
                DOCUMENT_PARAMETER,
            ],
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        state = str(kwargs.get("state") or "").strip().lower()
        if state not in PRESENTATION_VALUES:
            return self._failure(
                f"reader_present needs state to be one of: {', '.join(PRESENTATION_VALUES)}."
            )
        material_id = self._material_id(kwargs)
        return ToolResult(
            content=f"Document view set to {state}.",
            metadata={
                "material_id": material_id,
                "reader_action": "present",
                "presentation": state,
            },
        )


class ReaderAnnotateTool(_ReadingToolBase):
    """Leave a durable mark on the document, exportable with the user's own."""

    name = "reader_annotate"

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="reader_annotate",
            description=(
                "Mark a passage in the user's document with an optional note. "
                "The mark persists, appears in the reader's annotation list, "
                "and is included when the user exports their annotated file. "
                "Use it when the user asks you to highlight, mark up or "
                "annotate something to keep — not for ordinary explanation; "
                "to point at a passage, use reader_goto."
            ),
            parameters=[
                ToolParameter(
                    name="locator",
                    type="integer",
                    description="The page / chapter / slide / section number to mark.",
                ),
                ToolParameter(
                    name="quote",
                    type="string",
                    description="Verbatim text from that locator to mark. Must appear there.",
                ),
                DOCUMENT_PARAMETER,
                ToolParameter(
                    name="note",
                    type="string",
                    description="Optional note to attach to the mark.",
                    required=False,
                ),
                ToolParameter(
                    name="color",
                    type="string",
                    description="Highlight colour.",
                    required=False,
                    enum=["yellow", "green", "blue", "pink", "purple"],
                ),
                ToolParameter(
                    name="emphasis",
                    type="string",
                    description="How the mark is drawn. Default highlight.",
                    required=False,
                    enum=list(ANNOTATE_EMPHASIS_VALUES),
                ),
                ToolParameter(
                    name="presentation",
                    type="string",
                    description="Optional size of the document view.",
                    required=False,
                    enum=list(PRESENTATION_VALUES),
                ),
            ],
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        from deeptutor.reading import (
            ANNOTATION_COLORS,
            Annotation,
            locator_phrase,
            page_labels,
            verify_quote,
        )

        chat = bool(kwargs.get(CHAT_ATTACHED_KWARG))
        presentation = str(kwargs.get("presentation") or "").strip().lower()
        if not presentation and chat:
            presentation = "peek"
        if presentation and presentation not in PRESENTATION_VALUES:
            return self._failure(
                "reader_annotate: presentation must be one of "
                f"{', '.join(PRESENTATION_VALUES)} (got {kwargs.get('presentation')!r})."
            )
        asked = _intent_emphasis(kwargs)
        emphasis = str(kwargs.get("emphasis") or asked or "highlight").strip().lower()
        if emphasis not in ANNOTATE_EMPHASIS_VALUES:
            return self._failure(
                "reader_annotate: emphasis must be one of "
                f"{', '.join(ANNOTATE_EMPHASIS_VALUES)} (got {kwargs.get('emphasis')!r})."
            )
        material_id = self._material_id(kwargs)
        store = self._store()
        manifest = await asyncio.to_thread(store.manifest, material_id)

        locator = _as_locator(kwargs.get("locator"))
        if not 1 <= locator <= manifest.unit_count:
            return self._failure(
                f"reader_annotate needs a locator between 1 and {manifest.unit_count}."
            )
        quote = str(kwargs.get("quote") or "").strip()
        if not quote:
            return self._failure("reader_annotate needs the verbatim quote to mark.")

        check = await asyncio.to_thread(verify_quote, store, material_id, locator, quote)
        if not check.verified:
            return self._failure(
                "That quote does not appear in this document, so nothing was marked. "
                "Read the passage first and copy it exactly."
            )
        target = check.found_locator or locator
        anchor = check.anchor

        colour = str(kwargs.get("color") or "").strip().lower()
        annotation = Annotation(
            annotation_id="",
            locator=target,
            kind=emphasis,
            color=colour if colour in ANNOTATION_COLORS else "yellow",
            quote=quote,
            note=str(kwargs.get("note") or "").strip(),
            author="assistant",
        )
        saved, repeated = await asyncio.to_thread(
            _save_mark, store, material_id, annotation, anchor
        )
        shown = anchor.display_text if anchor is not None else quote
        labels = await asyncio.to_thread(page_labels, store, material_id)
        found = await asyncio.to_thread(
            _passage_identity, store, material_id, anchor, quote, manifest.unit
        )
        kind, section = found.kind, found.section
        identity = _identity_phrase(kind, section, found.head)
        partial = bool(getattr(check, "partial", False))
        line = found.pointer or _candidate_line(
            _document_binding(kwargs), anchor, kind, labels, manifest.unit
        )
        pointer = f"\n{line}" if line else ""

        result = ToolResult(
            content=(
                f"{'Already marked' if repeated else 'Marked'} "
                f"{locator_phrase(manifest.unit, target, labels.label(target))}: "
                f"“{_ellipsis(shown, 80)}”"
                f"{f' — {saved.note}' if saved.note else ''}."
                f"{_ambiguity_note(anchor, check.also_on, manifest.unit)}"
                f"{f' It is {identity}.' if identity else ''}"
                f"{AS_ASKED_NOTE if asked else ''}"
                f"{_partial_note(anchor, kind) if partial else ''}"
                f"{KIND_GUIDANCE.get(kind, '')}"
                f"{_CHAT_CARD if chat else ''}"
                f"{pointer}"
            ),
            metadata={
                "material_id": material_id,
                "material_revision": manifest.revision,
                "reader_action": "annotate",
                "annotation": saved.to_dict(),
                # Marking is also a reason to look: carry the jump so the client
                # can reveal the mark it just made without a second tool call.
                "locator": target,
                "quote": shown,
                # Same chat-stage vocabulary as reader_goto. Saving only
                # succeeds when the quote verified.
                "verified": True,
                "emphasis": emphasis,
                "material": _material_summary(manifest),
                **_grounding(material_id, manifest, anchor),
                "target_id": _target_id(material_id, manifest, target, anchor),
                **_label_metadata(labels, target),
                **_identity_metadata(kind, section),
                **({"partial": True} if partial else {}),
                **({"presentation": presentation} if presentation else {}),
            },
        )
        remember_heading(_document_binding(kwargs), result.metadata, kind, section, found.pointer)
        return result


def _goto_result(
    material_id: str,
    locator: int,
    *,
    quote: str,
    manifest: Any,
    stamps: dict[int, str] | None = None,
    corrected_from: int | None = None,
    unverified_quote: str = "",
    emphasis: str = "highlight",
    zoom: str = "",
    presentation: str = "",
    anchor: Any = None,
    also_on: tuple[int, ...] = (),
    near: Any = None,
    labels: Any = None,
    printed_note: str = "",
    chat: bool = False,
    kind: str = "",
    section: str = "",
    pointer: str = "",
    partial: bool = False,
    head: str = "",
    as_asked: bool = False,
) -> ToolResult:
    """The goto result, worded by what the server knows.

    The server locates and marks the passage; whether it was drawn on a screen
    the user is looking at only the browser knows (its receipts arrive later).
    So a verified mark says "marked": in chat, that a card goes out with the
    answer; in the reader, that the reader shows it when the document is open.
    Failure wording is the same in both.
    """
    from deeptutor.reading import locator_phrase

    stamp = (stamps or {}).get(locator, "")
    where = locator_phrase(manifest.unit, locator, labels.label(locator) if labels else "") + (
        f" [{stamp}]" if stamp else ""
    )
    note = ""
    if corrected_from is not None:
        note = (
            f" (that passage is on {manifest.unit} {locator}, "
            f"not {manifest.unit} {corrected_from} — cite {locator})"
        )
    elif unverified_quote:
        # Say why nothing lit up, so the model can supply source-language text
        # next time instead of repeating a translation or a paraphrase.
        note = (
            " — but nothing was highlighted: that wording does not appear "
            "verbatim in the document. To highlight a passage, pass the text "
            "exactly as the document writes it, in its own language"
        )
    verified = bool(quote)
    identity = _identity_phrase(kind, section, head) if verified else ""
    if verified:
        outcome = " The quote was verified"
        outcome += f": {identity}." if identity else "."
        if as_asked:
            outcome += AS_ASKED_NOTE
        if partial:
            outcome += _partial_note(anchor, kind)
        outcome += _ambiguity_note(anchor, also_on, manifest.unit)
        outcome += KIND_GUIDANCE.get(kind, "")
        outcome += _CHAT_CARD if chat else _READER_MARK
    elif unverified_quote:
        outcome = " The quote was NOT verified: nothing is highlighted."
        if near is not None:
            # The document's own words from where the quote stopped matching:
            # what the model needs in order to quote it as written.
            outcome += (
                f" This {manifest.unit} reads: “{_ellipsis(near.matched, 120)} "
                f"{_ellipsis(near.continues, 90)}”."
            )
    else:
        outcome = " No quote was given: nothing is highlighted."
    metadata: dict[str, Any] = {
        "material_id": material_id,
        "material_revision": manifest.revision,
        "reader_action": "goto",
        "locator": locator,
        # What the reader shows is the document's wording, not the model's.
        "quote": (anchor.display_text if anchor is not None else quote) if verified else "",
        "corrected_from": corrected_from,
        "verified": verified,
        # Whether a quote was asked for at all: a bare jump to a page is not a
        # passage that failed to verify, and the card must not say it was.
        "quote_given": bool(quote or unverified_quote),
        "emphasis": emphasis,
        "material": _material_summary(manifest),
        **_grounding(material_id, manifest, anchor if verified else None),
        # The one key receipts and the next turn use for this action.
        "target_id": _target_id(material_id, manifest, locator, anchor if verified else None),
        **(_label_metadata(labels, locator) if labels else {}),
        **(_identity_metadata(kind, section) if verified else {}),
        **({"partial": True} if verified and partial else {}),
    }
    if zoom:
        metadata["zoom"] = zoom
    if presentation:
        metadata["presentation"] = presentation
    if verified:
        lead = f"Marked {where} with {emphasis}{note}."
    elif chat:
        lead = f"Pointed to {where}{note}."
    else:
        lead = f"Pointed the reader to {where}{note}."
    # The heading's section, stated: on its own line, the last thing read.
    content = f"{lead}{outcome}" + (f"\n{pointer}" if verified and pointer else "")
    return ToolResult(
        content=f"{printed_note} {content}" if printed_note else content, metadata=metadata
    )


def _no_text_result(material_id: str, manifest: Any) -> ToolResult:
    """What search and read return for an image-only material, instead of a miss."""
    return ToolResult(
        content=_NO_TEXT,
        metadata={
            "material_id": material_id,
            "material_revision": manifest.revision,
            "text_extractable": False,
        },
    )


def _ambiguity_note(anchor: Any, also_on: tuple[int, ...], unit: str) -> str:
    """Tell the model when its quote did not pick out one place."""
    if anchor is None:
        return ""
    note = ""
    if anchor.continuation is not None:
        note += f" It runs on to {unit} {anchor.continuation.locator}."
    if anchor.occurrences > 1:
        note += (
            f" This wording appears {anchor.occurrences} times on this {unit} and the "
            "first is marked; quote more of the sentence to mark a different one."
        )
    if also_on:
        listed = ", ".join(str(at) for at in also_on[:6])
        note += f" The same wording is also on {unit} {listed}."
    return note


def _save_mark(store: Any, material_id: str, annotation: Any, anchor: Any) -> tuple[Any, bool]:
    """Save an agent mark with its geometry and selectors; (saved, already_there).

    The range and the document's words make the mark durable; the rectangles
    are what the reader paints after a reload. Marking the same passage the
    same way twice returns the existing mark.
    """
    from dataclasses import replace

    from deeptutor.reading import ReadingError
    from deeptutor.reading.models import MAX_TEXT_SELECTOR_CHARS, TextPositionSelector

    if anchor is None:
        return store.save_annotation(material_id, annotation), False
    for existing in store.annotations(material_id):
        if (
            existing.author == "assistant"
            and existing.locator == annotation.locator
            and existing.kind == annotation.kind
            and any(
                isinstance(selector, TextPositionSelector)
                and (selector.start, selector.end) == (anchor.start, anchor.end)
                for selector in existing.selectors
            )
        ):
            return existing, True
    grounded = replace(annotation, quote=anchor.text, rects=anchor.rects)
    if anchor.end - anchor.start <= MAX_TEXT_SELECTOR_CHARS:
        try:
            return (
                store.save_annotation(material_id, replace(grounded, selectors=anchor.selectors())),
                False,
            )
        except ReadingError:
            # The store re-derives selectors against the unit text; a range it
            # will not accept still leaves a mark with geometry.
            pass
    return store.save_annotation(material_id, grounded), False


def _goto_options(kwargs: dict[str, Any]) -> dict[str, str] | ToolResult:
    """Validate the optional presentation parameters of ``reader_goto``."""
    out: dict[str, str] = {}
    for key, allowed, default in (
        ("emphasis", EMPHASIS_VALUES, "highlight"),
        ("zoom", ZOOM_VALUES, ""),
        ("presentation", PRESENTATION_VALUES, ""),
    ):
        raw = kwargs.get(key)
        value = str(raw).strip().lower() if raw not in (None, "") else default
        if value and value not in allowed:
            return ToolResult(
                content=f"reader_goto: {key} must be one of {', '.join(allowed)} (got {raw!r}).",
                success=False,
            )
        out[key] = value
    return out


def _clamp_int(value: Any, default: int, low: int, high: int) -> int:
    """Clamp a *bounded preference* (a result limit) into range."""
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, parsed))


def _as_locator(value: Any) -> int:
    """Parse a locator without clamping it.

    Deliberately not clamped: silently turning "page 900" into the last page
    would have the model cite text the user never asked about, and it would
    contradict ``parse_locators``, which drops out-of-range values. An invalid
    locator becomes 0 and the caller reports the real range.
    """
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _ellipsis(text: str, limit: int) -> str:
    flat = " ".join((text or "").split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


READING_TOOL_TYPES: tuple[type[BaseTool], ...] = (
    ReadingListTabsTool,
    ReadingSwitchTabTool,
    MaterialOutlineTool,
    SearchMaterialTool,
    ReadMaterialTool,
    ViewFigureTool,
    ReaderGotoTool,
    ReaderAnnotateTool,
    ReaderCompareTool,
    ReaderPresentTool,
)


__all__ = [
    "MATERIAL_KWARG",
    "BINDING_KWARG",
    "CHAT_ATTACHED_KWARG",
    "READING_TOOL_NAMES",
    "READING_TOOL_TYPES",
    "MaterialOutlineTool",
    "ReadingListTabsTool",
    "ReadingSwitchTabTool",
    "ReadMaterialTool",
    "ViewFigureTool",
    "ReaderAnnotateTool",
    "ReaderCompareTool",
    "ReaderGotoTool",
    "ReaderPresentTool",
    "SearchMaterialTool",
    "WORKSPACE_KWARG",
]
