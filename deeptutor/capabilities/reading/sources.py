"""Resolve the server-bound document handles for one reading turn."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
import re
from typing import Any

from deeptutor.core.tool_protocol import ToolParameter

SOURCES_KEY = "reading_sources"
SOURCES_KWARG = "_reading_sources"
SOURCE_KWARG = "_reading_source"
MAX_REQUESTED_SOURCES = 8

DOCUMENT_TOOLS = frozenset(
    {
        "material_outline",
        "search_material",
        "read_material",
        "view_figure",
        "reader_goto",
        "reader_annotate",
        "reader_present",
    }
)
DOCUMENT_PARAMETER = ToolParameter(
    name="document",
    type="string",
    description="A source handle listed for this turn, such as d1. Omit to use the default document.",
    required=False,
)
SEARCH_DOCUMENT_PARAMETER = ToolParameter(
    name="document",
    type="string",
    description='A source handle listed for this turn, or "all" to search the listed documents. Omit for the default.',
    required=False,
)

_HANDLE = re.compile(r"d[1-9][0-9]*")
_PAGE_REFERENCE = re.compile(r"\[\s*(?:(d[1-9]\d*)\s+)?p\.\s*(\d{1,7})\s*\]", re.IGNORECASE)
_CANONICAL_REFERENCE = re.compile(r"(?<![\\`])\[d[1-9]\d* p\.[1-9]\d{0,6}\](?![`(])")


@dataclass(frozen=True, slots=True)
class ReadingSource:
    handle: str
    material_id: str
    revision: int

    def identity(self) -> dict[str, Any]:
        return {
            "source_handle": self.handle,
            "material_id": self.material_id,
            "material_revision": self.revision,
        }


@dataclass(frozen=True, slots=True)
class SourceRoster:
    default: str | None
    sources: tuple[ReadingSource, ...]
    excluded: tuple[tuple[str, str], ...] = ()
    inactive: tuple[tuple[str, str], ...] = ()

    @property
    def needs_scoped_retrieval(self) -> bool:
        return (
            self.default is None or len(self.sources) != 1 or bool(self.excluded or self.inactive)
        )

    def resolve(self, handle: object) -> ReadingSource:
        if any(handle == key for key, _ in self.excluded):
            raise SourceUnavailable(f"Source {handle} was excluded from this turn by the learner.")
        if any(handle == key for key, _ in self.inactive):
            raise SourceUnavailable(f"Source {handle} is unavailable for this turn.")
        for source in self.sources:
            if source.handle == handle:
                return source
        raise SourceUnavailable(
            "That document handle is not in this turn. Use a listed source handle."
        )


class SourceUnavailable(RuntimeError):
    """A handle is outside the bound roster or lost access to its material."""


def source_roster(value: Any, default_material_id: str) -> SourceRoster | None:
    if (
        not isinstance(value, dict)
        or "default" not in value
        or not isinstance(value.get("sources"), list)
    ):
        return None
    default = value["default"]
    if default is not None and not isinstance(default, str):
        return None
    sources: dict[str, ReadingSource] = {}
    for row in value["sources"]:
        if not isinstance(row, dict):
            continue
        handle, material_id, revision = (
            row.get("handle"),
            row.get("material_id"),
            row.get("revision"),
        )
        if (
            isinstance(handle, str)
            and _HANDLE.fullmatch(handle)
            and isinstance(material_id, str)
            and material_id
            and type(revision) is int
            and revision >= 1
        ):
            if handle in sources:
                return None
            sources[handle] = ReadingSource(handle, material_id, revision)
    excluded = _source_notices(value.get("excluded"))
    inactive = _source_notices(value.get("inactive"))
    if not sources and not excluded and not inactive:
        return None
    if default is not None and (
        default not in sources or sources[default].material_id != default_material_id
    ):
        return None
    return SourceRoster(default, tuple(sources.values()), excluded, inactive)


def _source_notices(value: Any) -> tuple[tuple[str, str], ...]:
    if not isinstance(value, list):
        return ()
    notices: dict[str, str] = {}
    for row in value:
        if not isinstance(row, dict):
            continue
        handle, title = row.get("handle"), row.get("title")
        if isinstance(handle, str) and _HANDLE.fullmatch(handle) and isinstance(title, str):
            notices[handle] = " ".join(title.split())[:120]
    return tuple(notices.items())


def source_manifest(store: Any, source: ReadingSource) -> Any:
    from deeptutor.multi_user.learning_access import assert_learning_material
    from deeptutor.reading import ReadingError

    try:
        assert_learning_material(source.material_id)
        manifest = store.manifest(source.material_id)
    except (ReadingError, OSError):
        raise SourceUnavailable(f"Source {source.handle} is unavailable in this turn.") from None
    if manifest.revision != source.revision:
        raise SourceUnavailable(f"Source {source.handle} is no longer at its bound revision.")
    return manifest


def _published_source_passages(actions: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    for action in actions:
        if action.get("verified") is not True:
            continue
        if action.get("action") == "compare":
            yield from (side for side in action.get("sides") or () if side.get("evidence"))
        elif action.get("action") in ("goto", "annotate"):
            if action.get("evidence"):
                yield action


def unverified_source_citations(
    answer: str,
    actions: list[dict[str, Any]],
    *,
    require_handle: bool,
) -> list[str]:
    """Qualified page references must point at this turn's verified, published evidence."""
    verified = {
        (side.get("source_handle"), side.get("locator"))
        for side in _published_source_passages(actions)
    }
    invalid = []
    for match in _PAGE_REFERENCE.finditer(answer):
        handle, page = match.groups()
        if handle is None and not require_handle:
            continue
        if (handle.lower() if handle else None, int(page)) not in verified:
            invalid.append(match.group())
    return list(dict.fromkeys(invalid))


@dataclass(frozen=True, slots=True)
class SourceCitationCoverage:
    requested: tuple[str, ...]
    unavailable: dict[str, str]
    verified: dict[str, str]
    cited: frozenset[str]
    unsupported: list[str]

    @property
    def incomplete(self) -> bool:
        return len(self.cited) < len(self.requested) or bool(self.unsupported)


def source_citation_coverage(
    answer: str,
    actions: list[dict[str, Any]],
    roster: SourceRoster,
    requested: tuple[str, ...],
    *,
    available: set[str],
) -> SourceCitationCoverage:
    from deeptutor.reading.anchors import parse_target

    sources = {source.handle: source for source in roster.sources if source.handle in available}
    excluded = dict(roster.excluded)
    unavailable = {
        handle: "excluded" if handle in excluded else "unavailable"
        for handle in requested
        if handle not in sources or handle in excluded
    }
    anchors: dict[tuple[str, int], set[str]] = {}
    supporting = set()
    for passage in _published_source_passages(actions):
        handle = passage.get("source_handle")
        source = sources.get(handle)
        if source is None or handle in unavailable or handle not in requested:
            continue
        evidence = passage["evidence"]
        target = parse_target(evidence)
        if (
            target is None
            or not target.anchored
            or target.material_id != source.material_id
            or target.revision != source.revision
            or target.locator != passage.get("locator")
            or target.start is None
            or target.end is None
            or target.start >= target.end
        ):
            continue
        key = (source.handle, target.locator)
        anchors.setdefault(key, set()).add(evidence)
        if not passage.get("partial") and passage.get("passage_kind") not in {
            "heading",
            "contents",
        }:
            supporting.add(key)

    written = set(_CANONICAL_REFERENCE.findall(answer))
    verified: dict[str, str] = {}
    cited = set()
    for (handle, locator), targets in anchors.items():
        if len(targets) != 1 or (handle, locator) not in supporting:
            continue
        citation = f"[{handle} p.{locator}]"
        verified.setdefault(handle, citation)
        if citation in written:
            cited.add(handle)
            verified[handle] = citation

    return SourceCitationCoverage(
        requested,
        unavailable,
        verified,
        frozenset(cited),
        unverified_source_citations(answer, actions, require_handle=True),
    )


def missing_comparison_citations(
    answer: str,
    actions: list[dict[str, Any]],
    roster: SourceRoster,
    *,
    available: set[str],
) -> tuple[str, ...]:
    """Find clickable page references for the latest verified cross-source pair."""
    comparison = next(
        (
            row
            for row in reversed(actions)
            if row.get("action") == "compare" and row.get("verified") is True
        ),
        None,
    )
    if comparison is None:
        return ()
    sides = comparison.get("sides") or ()
    handles = tuple(side.get("source_handle") for side in sides)
    if len(handles) != 2 or handles[0] == handles[1] or not all(handles):
        return ()
    coverage = source_citation_coverage(answer, [comparison], roster, handles, available=available)
    if len(coverage.verified) != 2:
        return ()

    pair_ids = {
        (side.get("source_handle"), side.get("locator")): side.get("evidence") for side in sides
    }
    competing = set()
    inspections = (
        row for row in actions if row.get("action") == "inspect" and row.get("verified") is True
    )
    for passage in (*_published_source_passages(actions), *inspections):
        page = (passage.get("source_handle"), passage.get("locator"))
        if page in pair_ids and passage.get("evidence") and passage["evidence"] != pair_ids[page]:
            # The web reader refuses a bare page alias for two different ranges.
            competing.add(page[0])
    return tuple(
        citation
        for handle, citation in coverage.verified.items()
        if handle not in coverage.cited and handle not in competing
    )
