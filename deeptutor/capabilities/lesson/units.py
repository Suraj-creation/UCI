"""Instructional units over stored assistant Markdown (contract ``lu1``).

spec/egm/design_draft.md TP2.1-TP2.5. A pure function of the text: blocks are
split line by line, then grouped (R0 next line, R1 headings, R2 formulas, R3
list runs, R4 standalone code/table/quote, R6 sections). Spans are half-open
Unicode code-point offsets into the content exactly as stored, trimmed to the
first and last non-whitespace code point.

``web/lib/lesson-units.ts`` is a line-for-line port; both are checked against
``tests/fixtures/lesson_units_cases.json``. Any change here bumps ``CONTRACT``
and must be mirrored there.
"""

from __future__ import annotations

import hashlib
import logging
import re
from typing import Any
import unicodedata

logger = logging.getLogger(__name__)

CONTRACT = "lu1"
SECTION_MAX = 1200
LIST_RUN_MAX = 6
BOLD_HEADING_MAX = 80
CONNECTIVE_MAX = 60

# One explicit whitespace set, identical in the TS port (Python's isspace and
# JS \s disagree on the BOM and on U+001C-U+001F). The regexes below avoid \s,
# \b and MULTILINE for the same reason: their Python and JS meanings differ.
_WS_CHARS = " \t\n\r\f\v  " + "".join(chr(c) for c in range(0x2000, 0x200B)) + "    　﻿"
_WS_RUN = re.compile("[" + re.escape(_WS_CHARS) + "]+")
_THINK = re.compile(r"<think>[\s\S]*?</think>")
_NEXT = re.compile(r"^(?:Next|下一步)[ \t]*[:：]")
_HEADING = re.compile(r"^#{1,6}(?:[ \t]|$)")
_BREAK = re.compile(r"^(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$")
_LIST_ITEM = re.compile(r"^ ?(?:[-*+]|[0-9]{1,9}[.)])(?:[ \t]|$)")
_BOLD_LINE = re.compile(r"^\*\*[^*]+\*\*[:：]?$")
_CROSS_REF = re.compile(
    r"^ {0,3}(?:\[[^\]]+\]:[ \t]*[^ \t]"
    r"|<(?:div|details|summary|table|section|pre|ul|ol|blockquote|figure)(?![a-z]))",
    re.IGNORECASE,
)
_LEAD_END = re.compile(
    r"(?:[:：]|(?<![a-z])where|(?<![a-z])gives|其中|得到|可得)[,，]?$", re.IGNORECASE
)
_CONNECTIVE = re.compile(
    r"^(?:(?:then|so|thus|hence|therefore|this is|rearranging|substituting|we get)(?![a-z])"
    r"|于是|所以|因此|因而|整理得|代入|我们得到|即)",
    re.IGNORECASE,
)
_FOLLOW_ON = re.compile(
    r"^(?:where(?![a-z])|here,|in words|this means|其中|这里|换句话说|这意味着)", re.IGNORECASE
)


def _strip_ws(text: str) -> str:
    return text.strip(_WS_CHARS)


def _normalise(text: str) -> str:
    return _WS_RUN.sub("", unicodedata.normalize("NFC", _THINK.sub("", text)))


def unit_hash(text: str) -> str:
    """Integrity hash of a unit's text (TP2.2): NFC, think tags and all whitespace removed."""
    return hashlib.sha256(_normalise(text).encode("utf-8")).hexdigest()


def unit_id(ordinal: int, text: str) -> str:
    return f"{ordinal}-{unit_hash(text)[:8]}"


def _blocks(content: str) -> list[dict[str, Any]]:
    """Markdown blocks as ``{kind, start, end, brk, led}`` (code-point spans)."""
    lines = content.split("\n")
    offs = [0]
    for line in lines:
        offs.append(offs[-1] + len(line) + 1)
    stripped = [_strip_ws(line) for line in lines]
    last = max((i for i, s in enumerate(stripped) if s), default=-1)
    next_line = last if last >= 0 and _NEXT.match(stripped[last]) else -1
    n = len(lines)

    def starts_block(i: int) -> bool:
        s = stripped[i]
        return bool(
            i == next_line
            or s.startswith(("```", "~~~", "$$", "\\[", "|", ">"))
            or _HEADING.match(s)
            or _BREAK.match(s)
            or _LIST_ITEM.match(lines[i])
        )

    blocks: list[dict[str, Any]] = []
    # A thematic break separates units: it is never merged across, and its line
    # opens the span of the block after it so every visible character is covered.
    brk: int | None = None

    def add(kind: str, a: int, b: int, led: bool = False) -> None:
        nonlocal brk
        raw = content[offs[a] : offs[b] - 1] if b < n else content[offs[a] :]
        body = _strip_ws(raw)
        if body:
            start = offs[a] + len(raw) - len(raw.lstrip(_WS_CHARS))
            blocks.append(
                {
                    "kind": kind,
                    "start": start if brk is None else brk,
                    "end": start + len(body),
                    "brk": brk is not None,
                    "led": led,
                }
            )
            brk = None

    i = 0
    while i < n:
        s = stripped[i]
        if not s:
            i += 1
        elif i == next_line:
            add("next", i, i + 1)
            i += 1
        elif _BREAK.match(s):
            if brk is None:
                brk = offs[i] + len(lines[i]) - len(lines[i].lstrip(_WS_CHARS))
            i += 1
        elif s.startswith(("```", "~~~")):
            fence, j = s[:3], i + 1
            while j < n and not stripped[j].startswith(fence):
                j += 1
            add("code", i, min(j + 1, n))
            i = j + 1
        elif s.startswith(("$$", "\\[")):
            close = "$$" if s.startswith("$$") else "\\]"
            j = i
            if not (len(s) > 2 and s.endswith(close)):
                j = i + 1
                while j < n and close not in stripped[j]:
                    j += 1
            add("formula", i, min(j + 1, n))
            i = j + 1
        elif _HEADING.match(s):
            add("heading", i, i + 1)
            i += 1
        elif s.startswith(("|", ">")):
            mark, j = s[0], i + 1
            while j < n and stripped[j].startswith(mark):
                j += 1
            add("table" if mark == "|" else "quote", i, j)
            i = j
        elif _LIST_ITEM.match(lines[i]):
            j = i + 1
            while j < n:
                if stripped[j] and not starts_block(j):
                    j += 1
                    continue
                # An indented line (nested item or continuation) stays with the
                # item, also after blank lines.
                k = j
                while k < n and not stripped[k]:
                    k += 1
                if k < n and k != next_line and lines[k].startswith(("  ", "\t")):
                    j = k + 1
                    continue
                break
            add("list", i, j)
            i = j
        else:
            j = i + 1
            while j < n and stripped[j] and not starts_block(j):
                j += 1
            bold = bool(_BOLD_LINE.match(s)) and len(s) <= BOLD_HEADING_MAX
            if bold and j == i + 1:
                add("heading", i, j)
            else:
                add("paragraph", i, j, led=bold)
            i = j
    return blocks


def _lead_in(text: str) -> bool:
    text = _strip_ws(text)
    return bool(_LEAD_END.search(text)) or (
        len(text) <= CONNECTIVE_MAX and bool(_CONNECTIVE.match(text))
    )


def _joins(cur: dict[str, Any], block: dict[str, Any], content: str) -> bool:
    last = cur["blocks"][-1]
    kind = block["kind"]
    if block["brk"] or kind in ("next", "heading") or block["led"]:
        return False
    if last["kind"] == "heading" and len(cur["blocks"]) == 1:  # R1
        return True
    if kind == "formula" and last["kind"] == "paragraph":  # R2 lead-in
        if _lead_in(content[last["start"] : last["end"]]):
            return True
    if last["kind"] == "formula" and kind == "paragraph":  # R2 follow-on
        if _FOLLOW_ON.match(content[block["start"] : block["end"]]):
            return True
    if cur["kind"] == "list" and kind == "list":  # R3
        return sum(b["kind"] == "list" for b in cur["blocks"]) < LIST_RUN_MAX
    if cur["kind"] == "section" and kind in ("paragraph", "list", "formula"):  # R6
        return block["end"] - cur["blocks"][0]["start"] <= SECTION_MAX
    return False


def split_units(content: str) -> list[dict[str, Any]]:
    """Units as ``[{id, start, end, kind}]``. Kinds: section, paragraph, list,
    formula, code, table, quote, next (R0, never explorable)."""
    groups: list[dict[str, Any]] = []
    for block in _blocks(content):
        if groups and _joins(groups[-1], block, content):
            groups[-1]["blocks"].append(block)
            continue
        kind = "section" if block["kind"] == "heading" or block["led"] else block["kind"]
        groups.append({"kind": kind, "blocks": [block]})
    units = []
    for ordinal, group in enumerate(groups, start=1):
        start, end = group["blocks"][0]["start"], group["blocks"][-1]["end"]
        units.append(
            {
                "id": unit_id(ordinal, content[start:end]),
                "start": start,
                "end": end,
                "kind": group["kind"],
            }
        )
    return units


def lesson_units_metadata(content: str) -> dict[str, Any]:
    """``metadata.lesson_units`` for a stored reply. Never raises."""
    try:
        content = content or ""
        if any(_CROSS_REF.match(line) for line in content.split("\n")):
            return {"v": CONTRACT, "status": "fallback", "reason": "cross_unit_refs", "units": []}
        units = split_units(content)
        if not units:
            return {"v": CONTRACT, "status": "fallback", "reason": "empty", "units": []}
        return {"v": CONTRACT, "status": "ok", "reason": None, "units": units}
    except Exception:
        logger.warning("lesson units splitter failed", exc_info=True)
        return {"v": CONTRACT, "status": "fallback", "reason": "splitter_error", "units": []}
