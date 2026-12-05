"""Verify the passages on both sides of a reader comparison."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import re
from typing import Any

from deeptutor.capabilities.reading._tool_base import (
    _grounding,
    _guard,
    _identity_metadata,
    _label_metadata,
    _material_summary,
    _passage_identity,
    _printed_page,
    _ReadingToolBase,
    _resolve_document,
    _target_id,
)
from deeptutor.capabilities.reading.sources import (
    DOCUMENT_PARAMETER,
    SOURCE_KWARG,
    SOURCES_KWARG,
    ReadingSource,
    SourceRoster,
    SourceUnavailable,
    source_manifest,
)
from deeptutor.core.tool_protocol import ToolDefinition, ToolParameter, ToolResult

UNRESOLVED = "no_relationship_established"
RELATIONSHIPS = (
    "agreement",
    "contradiction",
    "qualification",
    "extension",
    "different_scope",
    "different_terminology",
    "different_assumptions",
    UNRESOLVED,
)
CONFIDENCE = ("high", "medium", "low", "unassessed")
MAX_PASSAGE_CHARS = 1200
MAX_NOTE_CHARS = 600


@dataclass(frozen=True, slots=True)
class CompareSide:
    manifest: Any
    source: ReadingSource | None
    anchor: Any
    from_query: bool

    def check_current(self, store: Any) -> None:
        if self.source is not None:
            source_manifest(store, self.source)
        elif store.manifest(self.manifest.material_id).revision != self.manifest.revision:
            raise SourceUnavailable("The document changed while verifying the comparison.")


class CompareError(ValueError):
    """The request did not identify two current passage ranges."""


def passages_are_disjoint(left: CompareSide, right: CompareSide) -> bool:
    """Ranges can overlap only within the same document and unit."""
    if left.manifest.material_id != right.manifest.material_id:
        return True
    a, b = left.anchor, right.anchor
    return a.locator != b.locator or a.end <= b.start or b.end <= a.start


async def resolve_side(store: Any, value: Any, binding: dict[str, Any]) -> CompareSide:
    """Resolve a full evidence ID or a quote/query under the turn's source binding."""
    from deeptutor.reading.anchors import parse_target

    args = {"anchor": value} if isinstance(value, str) else value
    if not isinstance(args, dict):
        raise CompareError("Give an anchor ID, an exact quote, or a document and query.")
    selectors = [key for key in ("anchor", "quote", "query") if _text(args.get(key))]
    if len(selectors) != 1:
        raise CompareError("Give exactly one of anchor, quote, or query.")
    selector = selectors[0]
    text = _text(args[selector])
    if len(text) > MAX_PASSAGE_CHARS:
        raise CompareError("Use a shorter passage or query.")

    target = parse_target(text) if selector == "anchor" else None
    if selector == "anchor" and (target is None or not target.anchored):
        raise CompareError("Give a full passage anchor, including its character range.")
    roster = binding.get(SOURCES_KWARG)
    document = args.get("document")
    if target is not None and isinstance(roster, SourceRoster) and document is None:
        source = next(
            (row for row in roster.sources if row.material_id == target.material_id), None
        )
        if source is None:
            raise CompareError("The anchor belongs to a source outside this turn.")
        source = roster.resolve(source.handle)
    else:
        if isinstance(roster, SourceRoster) and roster.needs_scoped_retrieval and document is None:
            raise CompareError("Specify the document handle of this passage.")
        source = _resolve_document("reader_goto", {**binding, "document": document})
    scoped = {**binding, SOURCE_KWARG: source}
    material_id = _ReadingToolBase._material_id(scoped)
    if target is not None and target.material_id != material_id:
        raise CompareError("The anchor belongs to a different source.")

    manifest = (
        await asyncio.to_thread(source_manifest, store, source)
        if source is not None
        else await asyncio.to_thread(store.manifest, material_id)
    )
    if target is not None:
        if target.revision != manifest.revision:
            raise CompareError(
                "The anchor names a stale or unavailable revision. Read the current source again."
            )
        anchor = await asyncio.to_thread(_resolved_anchor, store, text)
    else:
        locator = args.get("locator")
        if args.get("printed_page") not in (None, ""):
            # A comparison may need to inspect two documents with repeated labels.
            # Require a physical locator if a printed label alone is ambiguous.
            printed = await _printed_page(
                store,
                material_id,
                {**scoped, "printed_page": args["printed_page"]},
            )
            if isinstance(printed, ToolResult):
                raise CompareError(printed.content)
            candidates = {printed.locator, *printed.also}
            if locator is None and len(candidates) == 1:
                locator = printed.locator
            elif locator not in candidates:
                raise CompareError("Choose the physical locator of the requested printed page.")
        if locator is not None and (
            type(locator) is not int or not 1 <= locator <= manifest.unit_count
        ):
            raise CompareError(f"Choose a locator between 1 and {manifest.unit_count}.")
        anchor = await asyncio.to_thread(_quote_anchor, store, material_id, locator, text, selector)
    return CompareSide(manifest, source, anchor, selector == "query")


def _resolved_anchor(store: Any, target_id: str) -> Any:
    from deeptutor.reading.anchors import resolve_anchor
    from deeptutor.reading.evidence import EvidenceAnchor

    found = resolve_anchor(store, target_id)
    if found.status != "current" or not found.text.strip():
        raise CompareError("That evidence range could not be resolved in the current revision.")
    if len(found.text) > MAX_PASSAGE_CHARS:
        raise CompareError("Choose a shorter evidence range.")
    return EvidenceAnchor(
        found.locator, found.start, found.end, found.text, "exact", rects=found.rects
    )


def _quote_anchor(
    store: Any, material_id: str, locator: int | None, text: str, selector: str
) -> Any:
    from deeptutor.reading import search_material
    from deeptutor.reading.evidence import anchor_in_unit, page_chars

    if locator is None:
        found = search_material(store, material_id, text, limit=2)
        if found.mode in (None, "terms") or (selector == "quote" and found.phrase):
            raise CompareError("No exact passage matched. Read the source and copy its wording.")
        if len(found.hits) != 1:
            raise CompareError(
                "The phrase matches several pages. Read the intended one and give its locator."
            )
        locator = found.hits[0].locator
        text = found.phrase or text
    unit = store.unit_text(material_id, locator)
    anchor = anchor_in_unit(
        unit, text, locator=locator, page=page_chars(store.raw_path(material_id), locator)
    )
    if anchor is None:
        raise CompareError(
            "The words did not verify at that locator. Copy the exact source wording."
        )
    if anchor.occurrences != 1:
        raise CompareError(
            "The words occur more than once on that page. Give a longer quote or a full anchor."
        )
    return anchor


_NEGATION = re.compile(r"\b(?:(is|are|was|were|must|can|will|should|may) not|does not ([a-z]+))\b")


def _direct_negation(left: str, right: str) -> bool:
    """Recognize a direct textual opposition, without inferring incompatible scopes."""

    def positive(value: str) -> str:
        return _NEGATION.sub(
            lambda match: match[1] or match[2] + "s",
            value,
            count=1,
        )

    a, b = (" ".join(text.casefold().split()) for text in (left, right))
    return bool(a != b and (positive(a) == b or positive(b) == a))


def relationship_for(sides: list[CompareSide], kwargs: dict[str, Any]) -> dict[str, str]:
    relationship = _text(kwargs.get("relationship")) or UNRESOLVED
    confidence = _text(kwargs.get("confidence")) or "unassessed"
    if relationship not in RELATIONSHIPS or confidence not in CONFIDENCE:
        raise CompareError("Choose a listed relationship and confidence.")
    rationale = _text(kwargs.get("rationale"))[:MAX_NOTE_CHARS]
    limitations = _text(kwargs.get("limitations"))[:MAX_NOTE_CHARS]
    reason = ""
    if any(side.from_query for side in sides):
        reason = "Assess the retrieved excerpts after reading both full passages."
    elif relationship == UNRESOLVED or not rationale:
        reason = "The evidence check establishes the words and locations of the excerpts."
    else:
        left, right = (side.anchor.display_text for side in sides)
        opposition = _direct_negation(left, right)
        if relationship == "contradiction" and not opposition:
            reason = "The excerpts alone do not establish a contradiction of the same claim under the same conditions."
        elif relationship == "agreement" and opposition:
            reason = "The excerpts use opposite wording, so they do not establish agreement."
    if reason:
        return {
            "relationship": UNRESOLVED,
            "rationale": "",
            "limitations": reason
            + (" " + limitations if relationship == UNRESOLVED and limitations else ""),
            "confidence": "unassessed",
        }
    caveat = "The passages were verified. The relationship is the agent's interpretation of those excerpts."
    return {
        "relationship": relationship,
        "rationale": rationale,
        "limitations": f"{limitations} {caveat}".strip(),
        "confidence": confidence,
    }


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


class ReaderCompareTool(_ReadingToolBase):
    name = "reader_compare"

    def get_definition(self) -> ToolDefinition:
        selector = {
            "description": (
                "Choose a full anchor ID or specify one of anchor, quote, or query. Use the "
                "source's document handle when given. Give a physical locator if the quote repeats."
            ),
            "anyOf": [
                {"type": "string", "description": "Full anchor ID from a verified reader result."},
                {
                    "type": "object",
                    "properties": {
                        "document": DOCUMENT_PARAMETER.to_schema(),
                        "anchor": {
                            "type": "string",
                            "description": "A verified passage's full anchor ID.",
                        },
                        "quote": {
                            "type": "string",
                            "description": "A verbatim passage from that source.",
                        },
                        "query": {
                            "type": "string",
                            "description": "A distinctive phrase to locate in that source.",
                        },
                        "locator": {
                            "type": "integer",
                            "description": "The physical locator of the passage.",
                        },
                        "printed_page": ToolParameter(
                            name="printed_page",
                            type="integer",
                            description="A page number printed in the selected document.",
                            required=False,
                        ).to_schema(),
                    },
                    "additionalProperties": False,
                },
            ],
        }
        return ToolDefinition(
            name=self.name,
            description=(
                "Offer a side-by-side comparison of two exact passages in the same document "
                "or in different documents. Independently verifies each passage and its source. "
                "Use after reading both passages when the learner asks whether two cases fit "
                "the same category, rule, or claim. This is the evidence action for their "
                "relationship. Use it before separate highlights. A query locates evidence; "
                "it does not establish a relationship. Use verified quotes or anchors to explain "
                "a relationship and identify its limits. The learner controls opening the comparison."
            ),
            raw_parameters={
                "type": "object",
                "properties": {
                    "a": selector,
                    "b": selector,
                    "relationship": {
                        "type": "string",
                        "enum": list(RELATIONSHIPS),
                        "description": "The relationship supported by both passages, if established.",
                    },
                    "rationale": {
                        "type": "string",
                        "description": "Explain which wording on each side supports the interpretation.",
                    },
                    "limitations": {
                        "type": "string",
                        "description": "Identify missing evidence, context or differences in scope.",
                    },
                    "confidence": {
                        "type": "string",
                        "enum": list(CONFIDENCE),
                        "description": "Confidence in your interpretation of the two excerpts.",
                    },
                },
                "required": ["a", "b"],
                "additionalProperties": False,
            },
        )

    @_guard
    async def execute(self, **kwargs: Any) -> ToolResult:
        store = self._store()
        resolved = []
        for key in ("a", "b"):
            try:
                resolved.append(await resolve_side(store, kwargs.get(key), kwargs))
            except (CompareError, SourceUnavailable) as exc:
                return self._failure(f"Passage {key.upper()}: {exc}")

        if not passages_are_disjoint(*resolved):
            return self._failure("Choose two non-overlapping passages to compare.")
        metadata = [
            await asyncio.to_thread(_compare_side_metadata, store, side) for side in resolved
        ]
        try:
            assessment = relationship_for(resolved, kwargs)
        except CompareError as exc:
            return self._failure(str(exc))
        for side in resolved:
            await asyncio.to_thread(side.check_current, store)

        sources = [
            {
                "type": "reading",
                "material_id": side["material_id"],
                "material_revision": side["material_revision"],
                "title": side["title"],
                "page": side["locator"],
                "content": side["quote"],
                **({"source_handle": side["source_handle"]} if "source_handle" in side else {}),
            }
            for side in metadata
        ]
        lines = []
        for label, side in zip(("A", "B"), metadata, strict=True):
            qualifier = f"{side['source_handle']} " if "source_handle" in side else ""
            lines.append(
                f"{label} [{qualifier}p.{side['locator']}] ({side['title']}) “{side['quote']}”"
            )
        relation = assessment["relationship"].replace("_", " ")
        reasoning = assessment["rationale"]
        roster = kwargs.get(SOURCES_KWARG)
        return ToolResult(
            content="\n".join(
                [
                    "Both passage ranges verified. The learner can open the paired evidence.",
                    *lines,
                    f"Relationship assessed as {relation}."
                    + (f" {reasoning}" if reasoning else ""),
                    assessment["limitations"],
                ]
            ),
            sources=sources,
            metadata={
                "reader_action": "compare",
                "verified": True,
                "sides": metadata,
                **(
                    {"source_count": len(roster.sources)}
                    if isinstance(roster, SourceRoster)
                    else {}
                ),
                **assessment,
            },
        )


def _compare_side_metadata(store: Any, side: CompareSide) -> dict[str, Any]:
    from deeptutor.reading import page_labels

    manifest, anchor = side.manifest, side.anchor
    material_id, locator = manifest.material_id, anchor.locator
    labels = page_labels(store, material_id)
    identity = _passage_identity(store, material_id, anchor, anchor.display_text, manifest.unit)
    material = _material_summary(manifest)
    return {
        "verified": True,
        "material_id": material_id,
        "material_revision": manifest.revision,
        "title": material["title"],
        "locator": locator,
        "unit": manifest.unit,
        "quote": anchor.display_text,
        "quote_given": True,
        "emphasis": "highlight",
        "material": material,
        "target_id": _target_id(material_id, manifest, locator, anchor),
        **_grounding(material_id, manifest, anchor),
        **_label_metadata(labels, locator),
        **_identity_metadata(identity.kind, identity.section),
        **(side.source.identity() if side.source is not None else {}),
    }
