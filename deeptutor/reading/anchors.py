"""Evidence ids: their grammar, and resolving one back to the passage it names.

An evidence id names a passage of one revision of a material:

* ``material_id@revision#locator:start-end``: anchored, a character range in
  the unit's stored text (the reading tools' ``anchor.id`` and ``target_id``);
* ``material_id@revision#locator``: a bare jump, the unit itself.

The reading tools build ids (``_anchor_id``/``_target_id`` in
``capabilities/reading/tools.py``), draw receipts key on them, and
:func:`resolve_anchor` turns one back into the material, the unit, the exact
text of the range, its rectangles and its section. Everything is derived from
the stored material on request; nothing is stored here.

**Revisions are never mixed.** An id names one revision. When the material
has moved on, the id is ``stale``: both revisions are reported, the current
revision's text and geometry are never passed off as the id's, and only when
the old revision's units are still stored (web snapshots keep them; a PDF
re-extraction does not) does it say whether the same text is still at that
range. If it is, ``current_id`` names the same range in the current revision,
for the caller to resolve explicitly.

**The id names only the first unit's range.** A quote that runs on to the next
page has its rest in the tool result (``anchor.continuation``), not in the id,
so ``continuation`` is always ``None`` here until the grammar carries a second
range (audit §C3, item 4).

Module scope stays import-light: :mod:`receipts` imports the grammar, and the
store reaches the path service, so the heavy imports live in the function.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:  # pragma: no cover
    from deeptutor.reading.store import ReadingStore

# material_id@revision#locator, optionally :start-end.
_TARGET = re.compile(
    r"^(?P<material>[^@#\s]+)@(?P<revision>\d+)#(?P<locator>\d+)"
    r"(?::(?P<start>\d+)-(?P<end>\d+))?$"
)

AnchorStatus = Literal["current", "stale", "not_found"]
ID_GRAMMAR = "material_id@revision#locator[:start-end]"


@dataclass(frozen=True)
class Target:
    """An evidence id taken apart; ``anchored`` is false for a bare jump (no range)."""

    material_id: str
    revision: int
    locator: int
    anchored: bool
    start: int | None = None
    end: int | None = None


def parse_target(target_id: str) -> Target | None:
    """``material_id@revision#locator[:start-end]`` -> :class:`Target`, or None."""
    match = _TARGET.match(str(target_id or "").strip())
    if match is None:
        return None
    anchored = match["start"] is not None
    return Target(
        material_id=match["material"],
        revision=int(match["revision"]),
        locator=int(match["locator"]),
        anchored=anchored,
        start=int(match["start"]) if anchored else None,
        end=int(match["end"]) if anchored else None,
    )


def format_target(
    material_id: str, revision: int, locator: int, start: int | None = None, end: int | None = None
) -> str:
    """The id for a range (or, without one, a unit): the inverse of :func:`parse_target`."""
    tail = f":{start}-{end}" if start is not None and end is not None else ""
    return f"{material_id}@{revision}#{locator}{tail}"


@dataclass(frozen=True)
class AnchorResolution:
    """What an evidence id names, as of the material's current revision.

    ``revision`` is the material's current revision, ``id_revision`` the one
    the id names. For ``current`` every field describes the id's own range.
    For ``stale``, ``text`` is the id revision's text when that revision is
    retained (else empty), and the current revision's geometry, page label and
    section are left out: they would describe a different text.
    """

    evidence_id: str
    status: AnchorStatus
    reason: str = ""
    material_id: str = ""
    title: str = ""
    revision: int = 0
    id_revision: int = 0
    unit: str = ""
    locator: int = 0
    page_label: str = ""
    anchored: bool = False
    start: int | None = None
    end: int | None = None
    text: str = ""
    rects: tuple[Any, ...] = ()
    continuation: dict[str, Any] | None = None
    section: Any = None
    revision_retained: bool | None = None
    same_text_in_current: bool | None = None
    current_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        section = self.section
        return {
            "evidence_id": self.evidence_id,
            "status": self.status,
            "reason": self.reason,
            "material_id": self.material_id,
            "title": self.title,
            "revision": self.revision,
            "id_revision": self.id_revision,
            "unit": self.unit,
            "locator": self.locator,
            "page_label": self.page_label,
            "anchored": self.anchored,
            "start": self.start,
            "end": self.end,
            "text": self.text,
            "rects": [rect.to_list() for rect in self.rects],
            "continuation": self.continuation,
            "section": None
            if section is None
            else {
                "title": section.title,
                "level": section.level,
                "locator": section.locator,
                "offset": section.offset,
                "end_locator": section.end_locator,
            },
            "revision_retained": self.revision_retained,
            "same_text_in_current": self.same_text_in_current,
            "current_id": self.current_id,
        }


def _missing(evidence_id: str, reason: str) -> AnchorResolution:
    return AnchorResolution(evidence_id=evidence_id, status="not_found", reason=reason)


def _range_in(text: str, target: Target) -> bool:
    """Whether the id's range (if any) lies inside *text*; a bare jump always does."""
    if not target.anchored:
        return True
    assert target.start is not None and target.end is not None
    return target.start < target.end <= len(text)


def resolve_anchor(store: "ReadingStore", evidence_id: str) -> AnchorResolution:
    """Resolve an evidence id to its passage: ``current``, ``stale`` or ``not_found``.

    ``not_found``: not an id, an unknown material, a revision the material
    never had (0, or newer than its current one), a locator outside the unit
    range, or a range that is empty or runs past the unit's text. Access to
    the material is the caller's to enforce, before calling this.
    """
    from deeptutor.reading import structure
    from deeptutor.reading.evidence import page_chars, range_rects
    from deeptutor.reading.models import MaterialNotFound, ReadingError
    from deeptutor.reading.service import display_title, page_labels

    raw_id = str(evidence_id or "").strip()
    target = parse_target(raw_id)
    if target is None:
        return _missing(raw_id, f"Not an evidence id; expected {ID_GRAMMAR}.")
    try:
        manifest = store.manifest(target.material_id)
    except (MaterialNotFound, ReadingError):
        return _missing(raw_id, f"No material {target.material_id!r}.")
    material_id = manifest.material_id
    current = manifest.revision
    if not 1 <= target.revision <= current:
        return _missing(
            raw_id,
            f"This material has no revision {target.revision}; its current revision is {current}.",
        )
    if target.locator < 1:
        return _missing(raw_id, f"{manifest.unit} {target.locator} does not exist.")
    common: dict[str, Any] = {
        "evidence_id": raw_id,
        "material_id": material_id,
        "title": display_title(manifest),
        "revision": current,
        "id_revision": target.revision,
        "unit": manifest.unit,
        "locator": target.locator,
        "anchored": target.anchored,
        "start": target.start,
        "end": target.end,
    }

    if target.revision != current:
        return _stale(store, manifest, target, common)

    if target.locator > manifest.unit_count:
        return _missing(
            raw_id,
            f"{manifest.unit} {target.locator} is out of range; "
            f"this material has {manifest.unit_count}.",
        )
    text = store.unit_text(material_id, target.locator)
    if not _range_in(text, target):
        return _missing(
            raw_id,
            f"Range {target.start}-{target.end} is not inside {manifest.unit} "
            f"{target.locator} ({len(text)} characters).",
        )
    label = page_labels(store, material_id).label(target.locator)
    section = structure.section_of(store, material_id, target.locator, target.start or 0)
    if section is None and not target.anchored:
        # Nothing is open at the page's top when a heading opens the page
        # (only page furniture above it): the page is that section's.
        opening = [
            span
            for span in structure.sections(store, material_id)
            if span.locator == target.locator
        ]
        if opening:
            section = structure.section_of(store, material_id, target.locator, opening[0].offset)
    if not target.anchored:
        # A bare jump is the page itself: no range, no text, no rectangles.
        return AnchorResolution(status="current", page_label=label, section=section, **common)
    assert target.start is not None and target.end is not None
    page = page_chars(store.raw_path(material_id), target.locator)
    return AnchorResolution(
        status="current",
        page_label=label,
        section=section,
        text=text[target.start : target.end],
        rects=range_rects(page, text, target.start, target.end),
        **common,
    )


def _stale(
    store: "ReadingStore", manifest: Any, target: Target, common: dict[str, Any]
) -> AnchorResolution:
    """An id of an older revision: both revisions, and what can be known of the old text."""
    material_id = manifest.material_id
    raw_id = common["evidence_id"]
    moved = (
        f"The id names revision {target.revision}; "
        f"the material is now at revision {manifest.revision}."
    )
    where = "this range" if target.anchored else f"{manifest.unit} {target.locator}"
    retained = {row.revision: row for row in store.revisions(material_id)}
    old = retained.get(target.revision)
    if old is None:
        unknown = (
            f" Revision {target.revision}'s text was not kept, so whether {where} "
            "still holds the same text cannot be checked."
        )
        return AnchorResolution(
            status="stale",
            reason=moved + unknown,
            revision_retained=False,
            **common,
        )
    if target.locator > old.unit_count:
        return _missing(
            raw_id,
            f"{old.unit} {target.locator} is out of range for revision {target.revision}; "
            f"it had {old.unit_count}.",
        )
    old_text = store.revision_unit_text(material_id, target.revision, target.locator)
    if not _range_in(old_text, target):
        return _missing(
            raw_id,
            f"Range {target.start}-{target.end} is not inside {old.unit} {target.locator} "
            f"of revision {target.revision} ({len(old_text)} characters).",
        )
    now = (
        store.unit_text(material_id, target.locator)
        if target.locator <= manifest.unit_count
        else None
    )
    if target.anchored:
        assert target.start is not None and target.end is not None
        text = old_text[target.start : target.end]
        same = now is not None and now[target.start : target.end] == text
    else:
        text = ""
        same = now == old_text
    return AnchorResolution(
        status="stale",
        reason=moved
        + (
            f" The same text is still at {where} in revision {manifest.revision}."
            if same
            else f" The text at {where} is different in revision {manifest.revision}."
        ),
        text=text,
        revision_retained=True,
        same_text_in_current=same,
        current_id=(
            format_target(material_id, manifest.revision, target.locator, target.start, target.end)
            if same
            else None
        ),
        **common,
    )


__all__ = [
    "AnchorResolution",
    "AnchorStatus",
    "ID_GRAMMAR",
    "Target",
    "format_target",
    "parse_target",
    "resolve_anchor",
]
