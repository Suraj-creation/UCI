"""Printed page numbers, read from a PDF's running heads.

A book's own table of contents, its index and its reader all speak in the
numbers printed on the pages, which rarely equal the PDF page (the locator):
front matter shifts them, and a file merged from several parts restarts or
repeats them. The locator stays the canonical key everywhere; a printed number
is only a display and input alias, so this module is pure and lazy — it reads
unit text that is already stored and never changes what was ingested.

Precision matters more than coverage. A wrong printed number sends the user to
the wrong page with full confidence, while a missing one only falls back to the
PDF page. So a page's head counts only inside a run of at least three
consecutive pages whose printed number minus locator is the same: a table of
contents, an equation or an exercise number at the top of a page does not form
such a run.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Sequence

# A run must hold this many pages that show their own matching number.
MIN_RUN = 3
# Heads and feet sit in the first or last few lines of a page's text.
EDGE_LINES = 2

_NUMBER = r"(\d{1,4})"
# An ALL-CAPS running title: letters, spaces and light punctuation, no lowercase.
_CAPS = r"[A-Z][A-Z0-9 ,.:;'’&()\-–]*[A-Z)]"
_HEAD_PATTERNS = (
    re.compile(rf"^{_NUMBER}$"),
    re.compile(rf"^{_NUMBER}\s+{_CAPS}$"),
    re.compile(rf"^{_CAPS}\s+{_NUMBER}$"),
)
# Image markers the ingest appends at a page's tail are not part of its foot.
_IMAGE_MARKER = re.compile(r"^\[图片 \d+: [^\]\s]+\]$")


@dataclass(frozen=True, slots=True)
class LabelRun:
    """Locators ``first``..``last`` are printed ``locator + offset``."""

    first: int
    last: int
    offset: int


@dataclass(frozen=True, slots=True)
class PageLabels:
    """The printed number of each page, where it is known for certain."""

    runs: tuple[LabelRun, ...] = ()
    _by_locator: dict[int, int] = field(default_factory=dict, repr=False, compare=False)

    def __post_init__(self) -> None:
        for run in self.runs:
            for locator in range(run.first, run.last + 1):
                self._by_locator[locator] = locator + run.offset

    def label(self, locator: int) -> str:
        """The printed number on *locator*, or "" when it is not known."""
        printed = self._by_locator.get(locator)
        return str(printed) if printed is not None else ""

    def locators(self, printed: int) -> tuple[int, ...]:
        """Every locator printed with *printed*, ascending (a merged file repeats)."""
        return tuple(
            sorted(
                printed - run.offset
                for run in self.runs
                if run.first <= printed - run.offset <= run.last
            )
        )

    def ranges(self) -> str:
        """The printed ranges, for messages: "287–587, 359–462"."""
        return ", ".join(f"{run.first + run.offset}–{run.last + run.offset}" for run in self.runs)


def head_numbers(text: str) -> set[int]:
    """Numbers that look like a running head or foot on one page."""
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not _IMAGE_MARKER.match(line.strip())
    ]
    edges = lines[:EDGE_LINES] + lines[EDGE_LINES:][-EDGE_LINES:]
    found: set[int] = set()
    for line in edges:
        line = " ".join(line.split())
        for pattern in _HEAD_PATTERNS:
            match = pattern.match(line)
            if match and int(match.group(1)) > 0:
                found.add(int(match.group(1)))
    return found


def detect(units: Sequence[str]) -> PageLabels:
    """Find the runs of consecutive pages that number themselves consistently."""
    offsets = [
        {number - locator for number in head_numbers(text)}
        for locator, text in enumerate(units, start=1)
    ]
    count = len(offsets)
    # Offset → the locators whose own head shows it.
    seen: dict[int, list[int]] = {}
    for locator, found in enumerate(offsets, start=1):
        for offset in found:
            seen.setdefault(offset, []).append(locator)

    claimed: dict[int, set[int]] = {}
    for offset, locators in seen.items():
        run = [locators[0]]
        for locator in [*locators[1:], None]:
            # One page with no head at all (a chapter opener, a full-page
            # figure) may sit inside a run; a page that shows some other
            # number, or two missing pages in a row, ends it.
            if locator is not None and (
                locator == run[-1] + 1 or (locator == run[-1] + 2 and not offsets[run[-1]])
            ):
                run.append(locator)
                continue
            if len(run) >= MIN_RUN:
                for at in range(run[0], run[-1] + 1):
                    claimed.setdefault(at, set()).add(offset)
            if locator is not None:
                run = [locator]

    # A page claimed by two different runs is ambiguous; it gets no label.
    runs: list[LabelRun] = []
    for locator in range(1, count + 1):
        found = claimed.get(locator)
        if not found or len(found) != 1:
            continue
        (offset,) = found
        if runs and runs[-1].offset == offset and runs[-1].last == locator - 1:
            runs[-1] = LabelRun(runs[-1].first, locator, offset)
        else:
            runs.append(LabelRun(locator, locator, offset))
    return PageLabels(runs=tuple(runs))


__all__ = ["LabelRun", "PageLabels", "detect", "head_numbers"]
