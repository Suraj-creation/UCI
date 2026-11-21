"""Typed lesson figures (contract ``fig1``): a closed, bounded, lesson-scoped vocabulary.

A figure is one record in ``metadata.lesson_figures`` bound to one instructional
unit of the same message. The model may *propose* a plan; this module decides
whether the plan is acceptable. Nothing here draws: layout and rendering are
deterministic code in ``web/lib/lesson-figures.ts`` and ``FigureView.tsx``.

Two templates exist, each with its own plan and its own checks: ``process_flow_v1``
(labelled boxes in columns joined by arrows, no numbers) and ``sequence_lanes_v1``
(2-3 actors, each a lane, and 1-8 ordered messages between them). There is no
registry, no envelope and no general protocol.

``web/lib/lesson-figures.ts`` is a port of this file; both run the cases in
``tests/fixtures/lesson_figure_cases.json``. A change to a rule or a reason code
here must be mirrored there and in that file.

Check order (the first failure wins, so a reason code is deterministic):
list-level ``not_a_list``, ``too_large``, ``too_many``; then per figure
``bad_shape``, ``unknown_contract``, ``unknown_template``, ``units_unavailable``,
``unit_not_found``, ``unit_not_allowed``, ``unit_hash_mismatch``,
``duplicate_unit``, ``title_invalid``, the plan codes, and last
``label_not_in_unit`` (every node label must occur in the unit's own text, compared
with ``fold`` after removing ``*`` and backtick from both, so Markdown emphasis
inside the text does not break a multi-word label).

Roles (optional, per node): ``input``, ``process`` or ``output``; absent is the plain box.
``role_invalid`` (another value, checked after ``label_unfit``) and ``role_layout``
(an input outside column 0 or an output outside the last column, checked after
``column_layout``).

``sequence_lanes_v1`` plan codes, in order: ``plan_shape``; ``lane_count``;
``lane_invalid`` (a bad or duplicate lane id, an invalid, unfit or duplicate lane label);
``message_count``; per message ``plan_shape``, ``message_invalid`` (a bad id, or one
already used by a lane or a message), ``message_unknown_lane``, ``message_self``,
``label_invalid``, ``label_unfit``; then ``lane_invalid`` again for a lane that sends
and receives nothing. Lane labels are grounded in the figure's own unit, always (a
lane is drawn from the first step on). Message labels are grounded like node labels.
Message order is the list order and is never changed; with ``steps``, the steps must
reveal the messages in that order (``steps_reveal`` otherwise).

Progressive reveal: a plan may carry ``steps`` (2-4), one per consecutive concept
unit starting at the figure's unit. Then grounding is per step (a node's label must
occur in the text of the unit whose step reveals it). Step codes, in order:
``steps_shape``, ``steps_count``, ``steps_units``, ``steps_reveal``,
``steps_highlight``, ``steps_label_not_in_unit``. A steps code drops only the
steps: the record is still accepted as a static figure, without ``steps``, when its
labels occur in its own unit; otherwise it is rejected with that steps code.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any
import unicodedata

from .units import _WS_CHARS, lesson_units_metadata, unit_hash

CONTRACT = "fig1"
TEMPLATE = "process_flow_v1"
LANES_TEMPLATE = "sequence_lanes_v1"

MAX_FIGURES = 4
MAX_BYTES = 16 * 1024  # UTF-8 bytes of the compact JSON of the whole list
NODES = (2, 8)
EDGES = (1, 12)
STEPS = (2, 4)  # optional progressive reveal: one step per narrated unit
MAX_HIGHLIGHT = 3
MAX_COLUMN = 3  # columns 0..3
MAX_PER_COLUMN = 3
LABEL_MAX = 36
LINE_MAX = 18
LINES_MAX = 2
TITLE_MAX = 60

_UNIT_ID = re.compile(r"^[0-9]{1,4}-[0-9a-f]{8}$")
_HASH = re.compile(r"^[0-9a-f]{64}$")
_NODE_ID = re.compile(r"^[a-z][a-z0-9_]{0,15}$")
_WS_RUN = re.compile("[" + re.escape(_WS_CHARS) + "]+")

# Markup and placeholder syntax is refused outright even though the renderer
# only ever draws text nodes (defence in depth, and a clear reason code).
_MARKUP = "<>&{}"

# Hangul Jamo, CJK (radicals to Yi), Hangul syllables, compatibility ideographs,
# CJK compatibility forms, fullwidth forms, supplementary ideographic planes.
_WIDE = (
    (0x1100, 0x115F),
    (0x2E80, 0xA4CF),
    (0xAC00, 0xD7A3),
    (0xF900, 0xFAFF),
    (0xFE30, 0xFE6F),
    (0xFF00, 0xFF60),
    (0xFFE0, 0xFFE6),
    (0x20000, 0x3FFFD),
)

_FIGURE_KEYS = {"v", "unit_id", "unit_hash", "template", "title", "plan"}
_PLAN_KEYS = {"nodes", "edges"}
_NODE_KEYS = {"id", "label", "column"}  # plus an optional "role"
ROLES = ("input", "process", "output")
_EDGE_KEYS = {"from", "to"}
_STEP_KEYS = {"unit_id", "reveal", "highlight"}
LANES = (2, 3)
MESSAGES = (1, 8)
_LANES_PLAN_KEYS = {"lanes", "messages"}
_LANE_KEYS = {"id", "label"}
_MESSAGE_KEYS = {"id", "from", "to", "label"}


@dataclass(frozen=True)
class Rejection:
    """Why a figure (``index`` >= 0) or the whole list (``index`` = -1) was refused."""

    index: int
    reason: str


def fold(text: str) -> str:
    """NFC, lower case, whitespace runs collapsed: the grounding comparison."""
    return _WS_RUN.sub(" ", unicodedata.normalize("NFC", text).lower()).strip(" ")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _text_ok(text: Any, max_len: int) -> bool:
    """A single line of NFC text: no control, format, private, unassigned or
    non-space separator code points, no ``<>&{}``, single ASCII spaces only, no edge space."""
    if not isinstance(text, str) or not 1 <= len(text) <= max_len:
        return False
    if unicodedata.normalize("NFC", text) != text:
        return False
    if "  " in text or text.startswith(" ") or text.endswith(" "):
        return False
    for ch in text:
        category = unicodedata.category(ch)
        if category[0] == "C" or (category[0] == "Z" and ch != " ") or ch in _MARKUP:
            return False
    return True


def width_units(text: str) -> int:
    """Display width in units: East Asian wide and fullwidth code points count 2, the rest 1.

    The ranges are listed here and in the TypeScript port rather than taken from
    ``unicodedata``, so both languages agree exactly. They approximate the
    Unicode W and F classes; the renderer also compresses any line that is still too wide.
    """
    return sum(2 if any(low <= ord(ch) <= high for low, high in _WIDE) else 1 for ch in text)


def wrap_label(label: str) -> list[str] | None:
    """Greedy word wrap into at most two lines of at most 18 width units; ``None`` if it does not fit."""
    lines: list[str] = []
    for word in label.split(" "):
        if width_units(word) > LINE_MAX:
            return None
        if lines and width_units(lines[-1]) + 1 + width_units(word) <= LINE_MAX:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines if len(lines) <= LINES_MAX else None


_EMPHASIS = str.maketrans("", "", "*`")


def label_in_text(label: str, text: str) -> bool:
    """The grounding rule for one label. Inline Markdown emphasis and code marks do
    not count: "**SYN** packet" grounds "SYN packet"."""
    return fold(label.translate(_EMPHASIS)) in fold(text.translate(_EMPHASIS))


def _grounded(labels: list[str], text: str) -> bool:
    return all(label_in_text(label, text) for label in labels)


def _check_steps(
    plan: dict[str, Any],
    ordered: list[dict[str, Any]],
    first: int,
    content: str,
    items: str = "nodes",
    in_order: bool = False,
) -> str | None:
    """Rules for the optional ``steps`` list. One step per consecutive concept unit,
    starting at the figure's own unit; every item (``nodes`` or ``messages``) revealed
    exactly once, by the step whose unit text names it, and with ``in_order`` in list order."""
    steps = plan["steps"]
    if not isinstance(steps, list):
        return "steps_shape"
    if not STEPS[0] <= len(steps) <= STEPS[1]:
        return "steps_count"
    for step in steps:
        if (
            not isinstance(step, dict)
            or set(step) != _STEP_KEYS
            or not isinstance(step["unit_id"], str)
        ):
            return "steps_shape"
        if not all(
            isinstance(ids, list) and all(isinstance(i, str) for i in ids)
            for ids in (step["reveal"], step["highlight"])
        ):
            return "steps_shape"
    for offset, step in enumerate(steps):
        at = first + offset
        if (
            at >= len(ordered)
            or ordered[at]["id"] != step["unit_id"]
            or ordered[at]["kind"] == "next"
        ):
            return "steps_units"
    labels = {item["id"]: item["label"] for item in plan[items]}
    revealed: list[str] = [i for step in steps for i in step["reveal"]]
    if (
        any(not step["reveal"] for step in steps)
        or len(revealed) != len(set(revealed))
        or set(revealed) != set(labels)
        or (in_order and revealed != list(labels))
    ):
        return "steps_reveal"
    for step in steps:
        if len(step["highlight"]) > MAX_HIGHLIGHT or not set(step["highlight"]) <= set(
            step["reveal"]
        ):
            return "steps_highlight"
    for offset, step in enumerate(steps):
        unit = ordered[first + offset]
        if not _grounded([labels[i] for i in step["reveal"]], content[unit["start"] : unit["end"]]):
            return "steps_label_not_in_unit"
    return None


def _check_plan(plan: Any) -> str | None:
    """Structure, limits and layout of a plan; grounding is checked by the caller."""
    if not isinstance(plan, dict) or set(plan) not in (_PLAN_KEYS, _PLAN_KEYS | {"steps"}):
        return "plan_shape"
    nodes, edges = plan["nodes"], plan["edges"]
    if not isinstance(nodes, list) or not isinstance(edges, list):
        return "plan_shape"
    if not NODES[0] <= len(nodes) <= NODES[1]:
        return "node_count"
    columns: dict[str, int] = {}
    labels: list[str] = []
    for node in nodes:
        if not isinstance(node, dict) or set(node) not in (_NODE_KEYS, _NODE_KEYS | {"role"}):
            return "plan_shape"
        node_id, label, column = node["id"], node["label"], node["column"]
        if not isinstance(node_id, str) or not _NODE_ID.match(node_id):
            return "node_id"
        if not _is_int(column) or not 0 <= column <= MAX_COLUMN:
            return "column_range"
        if not _text_ok(label, LABEL_MAX):
            return "label_invalid"
        if wrap_label(label) is None:
            return "label_unfit"
        if "role" in node and node["role"] not in ROLES:
            return "role_invalid"
        if node_id in columns:
            return "duplicate_id"
        if fold(label) in labels:
            return "duplicate_label"
        columns[node_id] = column
        labels.append(fold(label))
    used = sorted(set(columns.values()))
    per_column = [list(columns.values()).count(c) for c in used]
    if used != list(range(len(used))) or max(per_column) > MAX_PER_COLUMN:
        return "column_layout"
    # A role is the text's claim, never inferred from the column; it must agree with it.
    # (A one-column plan never gets this far as a valid figure: edges join adjacent columns.)
    for node in nodes:
        role = node.get("role")
        if (role == "input" and node["column"] != 0) or (
            role == "output" and node["column"] != used[-1]
        ):
            return "role_layout"
    if not EDGES[0] <= len(edges) <= EDGES[1]:
        return "edge_count"
    seen: set[tuple[str, str]] = set()
    for edge in edges:
        if not isinstance(edge, dict) or set(edge) != _EDGE_KEYS:
            return "plan_shape"
        source, target = edge["from"], edge["to"]
        if (
            not (isinstance(source, str) and isinstance(target, str))
            or source not in columns
            or target not in columns
        ):
            return "edge_unknown_node"
        if columns[target] != columns[source] + 1:
            return "edge_not_adjacent"
        if (source, target) in seen:
            return "edge_duplicate"
        seen.add((source, target))
    if {end for pair in seen for end in pair} != set(columns):
        return "node_unconnected"
    return None


def _check_lanes(plan: Any) -> str | None:
    """Structure and limits of a ``sequence_lanes_v1`` plan; grounding is checked by the caller."""
    if not isinstance(plan, dict) or set(plan) not in (
        _LANES_PLAN_KEYS,
        _LANES_PLAN_KEYS | {"steps"},
    ):
        return "plan_shape"
    lanes, messages = plan["lanes"], plan["messages"]
    if not isinstance(lanes, list) or not isinstance(messages, list):
        return "plan_shape"
    if not LANES[0] <= len(lanes) <= LANES[1]:
        return "lane_count"
    lane_ids: list[str] = []
    lane_labels: list[str] = []
    for lane in lanes:
        if not isinstance(lane, dict) or set(lane) != _LANE_KEYS:
            return "plan_shape"
        lane_id, label = lane["id"], lane["label"]
        if (
            not isinstance(lane_id, str)
            or not _NODE_ID.match(lane_id)
            or lane_id in lane_ids
            or not _text_ok(label, LABEL_MAX)
            or wrap_label(label) is None
            or fold(label) in lane_labels
        ):
            return "lane_invalid"
        lane_ids.append(lane_id)
        lane_labels.append(fold(label))
    if not MESSAGES[0] <= len(messages) <= MESSAGES[1]:
        return "message_count"
    message_ids: list[str] = []
    used: set[str] = set()
    for message in messages:
        if not isinstance(message, dict) or set(message) != _MESSAGE_KEYS:
            return "plan_shape"
        message_id, source, target = message["id"], message["from"], message["to"]
        if (
            not isinstance(message_id, str)
            or not _NODE_ID.match(message_id)
            or message_id in message_ids
            or message_id in lane_ids
        ):
            return "message_invalid"
        if (
            not (isinstance(source, str) and isinstance(target, str))
            or source not in lane_ids
            or target not in lane_ids
        ):
            return "message_unknown_lane"
        if source == target:
            return "message_self"
        if not _text_ok(message["label"], LABEL_MAX):
            return "label_invalid"
        if wrap_label(message["label"]) is None:
            return "label_unfit"
        message_ids.append(message_id)
        used.update((source, target))
    if used != set(lane_ids):
        return "lane_invalid"
    return None


def _check_figure(
    figure: Any, ordered: list[dict[str, Any]], status: str, content: str, taken: set[str]
) -> tuple[dict[str, Any] | None, str | None]:
    """``(record, None)`` accepted; ``(None, reason)`` rejected; ``(record_without_steps,
    steps_reason)`` when only the steps are invalid and the figure still stands as static."""
    if not isinstance(figure, dict) or set(figure) != _FIGURE_KEYS:
        return None, "bad_shape"
    if not all(
        isinstance(figure[key], str) for key in ("v", "unit_id", "unit_hash", "template", "title")
    ):
        return None, "bad_shape"
    if figure["v"] != CONTRACT:
        return None, "unknown_contract"
    if figure["template"] not in (TEMPLATE, LANES_TEMPLATE):
        return None, "unknown_template"
    if status != "ok":
        return None, "units_unavailable"
    index = next((i for i, u in enumerate(ordered) if u["id"] == figure["unit_id"]), None)
    if not _UNIT_ID.match(figure["unit_id"]) or index is None:
        return None, "unit_not_found"
    unit = ordered[index]
    if unit["kind"] == "next":
        return None, "unit_not_allowed"
    unit_text = content[unit["start"] : unit["end"]]
    if not _HASH.match(figure["unit_hash"]) or figure["unit_hash"] != unit_hash(unit_text):
        return None, "unit_hash_mismatch"
    if figure["unit_id"] in taken:
        return None, "duplicate_unit"
    if not _text_ok(figure["title"], TITLE_MAX):
        return None, "title_invalid"
    plan = figure["plan"]
    lanes = figure["template"] == LANES_TEMPLATE
    reason = _check_lanes(plan) if lanes else _check_plan(plan)
    if reason is not None:
        return None, reason
    items = "messages" if lanes else "nodes"
    # Lanes are drawn from the first step on, so their labels always come from the figure's unit.
    fixed = [lane["label"] for lane in plan["lanes"]] if lanes else []
    labels = fixed + [item["label"] for item in plan[items]]
    if "steps" in plan:
        steps_reason = _check_steps(plan, ordered, index, content, items, in_order=lanes)
        if steps_reason is None:
            if not _grounded(fixed, unit_text):
                return None, "label_not_in_unit"
            taken.add(figure["unit_id"])
            return figure, None
        # Bad steps drop only the steps: the figure stands as a static figure if it can.
        if not _grounded(labels, unit_text):
            return None, steps_reason
        taken.add(figure["unit_id"])
        return {
            **figure,
            "plan": {key: value for key, value in plan.items() if key != "steps"},
        }, steps_reason
    if not _grounded(labels, unit_text):
        return None, "label_not_in_unit"
    taken.add(figure["unit_id"])
    return figure, None


def validate_lesson_figures(
    figures: object, content: str
) -> tuple[list[dict[str, Any]], list[Rejection]]:
    """Split ``figures`` into the accepted records and the rejections. Never raises.

    ``content`` is the stored assistant text the figures belong to. Units are
    recomputed from it, so a figure can only bind to a unit that really exists.
    """
    if not isinstance(figures, list):
        return [], [Rejection(-1, "not_a_list")]
    try:
        size = len(json.dumps(figures, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    except (TypeError, ValueError):
        return [], [Rejection(-1, "bad_shape")]
    if size > MAX_BYTES:
        return [], [Rejection(-1, "too_large")]
    if len(figures) > MAX_FIGURES:
        return [], [Rejection(-1, "too_many")]
    meta = lesson_units_metadata(content or "")
    accepted: list[dict[str, Any]] = []
    rejected: list[Rejection] = []
    taken: set[str] = set()
    for index, figure in enumerate(figures):
        record, reason = _check_figure(figure, meta["units"], meta["status"], content or "", taken)
        if record is not None:
            accepted.append(record)
        if reason is not None:
            rejected.append(Rejection(index, reason))
    return accepted, rejected
