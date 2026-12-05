"""Draw receipts: what the browser reported drawing for each reader action.

A single-passage reader action carries a ``target_id``
(``material_id@revision#locator:start-end``, or ``material_id@revision#locator``
for a bare jump). The server knows it located and marked the passage; only the
browser knows whether it was drawn, and whether the user could see it. The
browser reports that per surface (``peek``: the card in the answer; ``panel``:
the chat document stage) as a receipt. A comparison emits one target for each
of its two verified passages. No receipt means "unconfirmed", never
"failed" and never "shown" (spec/egm/living_document_visible_control_milestone.md).

Storage is one append-only JSON-lines file per session under the reading
store's user directory (``<reading root>/_receipts/<session>.jsonl``). A
canonical path mutex and an OS lock on a stable sidecar serialize appends and
compaction across threads and processes. Receipts are not turn events
(appending after DONE breaks "DONE is last" for replay clients) and not a
session-store method (two store implementations would need it).

**Validation happens on read.** Turn events are buffered and persisted after
the stream, so a receipt may arrive before the ``tool_result`` that emitted its
target is stored. A write therefore checks only the enums and bounds. A read
assigns each stored row to a turn (its own ``turn_id``, or, for a row posted
without one, the latest turn that emitted the target and started before the
row was written), drops rows whose target that turn did not emit, and folds
per (turn, target, surface): last write wins, and ``ever_visible`` is true when
any write said ``visible``.

Rows are assigned to turns before they are folded, not after: the same passage
has the same ``target_id`` in every turn that marks it, and the panel posts
without a ``turn_id``, so folding first would merge an earlier turn's
``visible`` into a later turn's ``hidden``.

Compaction (when the file is folded, and when it grows) never decides a turn:
rows with a ``turn_id`` fold per key, keeping ``ever_visible``; rows without one
keep their own stamps, because which turn they belong to is decided on read.
Those are the one place rows are dropped: per target and surface, the last
:data:`BLANK_ROWS_PER_KEY` are kept, plus the latest older ``visible`` row, so
a burst of later state changes cannot hide that the mark was once seen. Rows
older than that belong to earlier turns, whose receipts only history reads. No
row is dropped for failing validation: its turn's events may not be stored yet.

The session store is passed in by the caller and used only through
:class:`~deeptutor.services.session.protocol.SessionStoreProtocol` methods
(``get_messages``, ``get_turn``, ``get_events``), so the SQLite and PocketBase
stores both work.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import sys
import threading
import time
from typing import Any, AsyncIterator, Iterable

# The id grammar lives with the resolver; re-exported here for receipt callers.
from deeptutor.reading.anchors import Target, parse_target
from deeptutor.reading.service import display_pdf_metadata_title
from deeptutor.services.file_io import exclusive_file_lock

logger = logging.getLogger(__name__)

SURFACES: tuple[str, ...] = ("peek", "panel")
STATES: tuple[str, ...] = ("drawn", "visible", "held", "hidden", "failed", "off_page")
# A target never seen whose latest receipt on some surface is one of these
# was not drawn where the user could see it; the next turn is told so.
UNSEEN_STATES: tuple[str, ...] = ("held", "hidden", "failed")
MAX_TARGET_CHARS = 300
MAX_TURN_ID_CHARS = 200
MAX_SESSION_ID_CHARS = 200
# Distinct (turn-or-blank, target, surface) keys one session may hold.
MAX_KEYS = 500
# Rows posted without a turn are kept per (target, surface), newest last.
BLANK_ROWS_PER_KEY = 16
# The read scans at most this many of the session's latest turns.
SCAN_TURNS = 20
# A file is rewritten compacted once it holds this many rows and at least
# twice as many as its compacted form.
COMPACT_MIN_ROWS = 64
RECEIPTS_DIR = "_receipts"
READER_ACTIONS = ("goto", "annotate")

_SAFE_SESSION_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")

_locks_guard = threading.Lock()
_locks: dict[str, threading.Lock] = {}


class ReceiptError(ValueError):
    """A receipt the store refuses: an unknown enum value or a bound exceeded."""


@dataclass(frozen=True)
class TurnTargets:
    """One turn of the session: when it started and the targets its tool results carry."""

    turn_id: str
    started_at: float
    targets: frozenset[str]


def validate_receipt(*, target_id: Any, surface: Any, state: Any, turn_id: Any = "") -> dict:
    """The row a write stores (without its stamp); :class:`ReceiptError` when refused."""
    target = str(target_id or "").strip()
    if not target or len(target) > MAX_TARGET_CHARS:
        raise ReceiptError(f"target_id must be 1 to {MAX_TARGET_CHARS} characters.")
    if surface not in SURFACES:
        raise ReceiptError(f"surface must be one of {', '.join(SURFACES)}.")
    if state not in STATES:
        raise ReceiptError(f"state must be one of {', '.join(STATES)}.")
    turn = str(turn_id or "").strip()
    if len(turn) > MAX_TURN_ID_CHARS:
        raise ReceiptError(f"turn_id must be at most {MAX_TURN_ID_CHARS} characters.")
    return {"turn_id": turn, "target_id": target, "surface": surface, "state": state}


def _key(row: dict[str, Any]) -> tuple[str, str, str]:
    return (str(row.get("turn_id") or ""), str(row["target_id"]), str(row["surface"]))


def compact(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge rows without deciding any turn; order is the order of last writes.

    A row with a ``turn_id`` folds into one per key (last state and stamp,
    ``ever_visible`` kept). A row without one is kept with its own stamp: the
    last :data:`BLANK_ROWS_PER_KEY` per (target, surface), and the latest older
    row that said ``visible``. Earlier blank rows are dropped.
    """
    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    last_index: dict[tuple[str, str, str], int] = {}
    blank_seen: dict[tuple[str, str], int] = {}
    visible_kept: set[tuple[str, str]] = set()
    keep_blank: set[int] = set()
    for index in range(len(rows) - 1, -1, -1):
        row = rows[index]
        if row.get("turn_id"):
            continue
        pair = (str(row["target_id"]), str(row["surface"]))
        seen = bool(row.get("ever_visible")) or row.get("state") == "visible"
        if blank_seen.get(pair, 0) < BLANK_ROWS_PER_KEY:
            blank_seen[pair] = blank_seen.get(pair, 0) + 1
            keep_blank.add(index)
        elif seen and pair not in visible_kept:
            keep_blank.add(index)
        else:
            continue
        if seen:
            visible_kept.add(pair)
    for index, row in enumerate(rows):
        if not row.get("turn_id"):
            continue
        key = _key(row)
        seen = bool(row.get("ever_visible")) or row.get("state") == "visible"
        before = merged.get(key)
        merged[key] = {
            **row,
            "ever_visible": seen or bool(before and before.get("ever_visible")),
        }
        last_index[key] = index
    kept: list[tuple[int, dict[str, Any]]] = [(i, rows[i]) for i in keep_blank]
    kept.extend((last_index[key], row) for key, row in merged.items())
    return [row for _index, row in sorted(kept, key=lambda pair: pair[0])]


class ReceiptStore:
    """Append-only receipt rows per session, under the reading store's user directory."""

    def __init__(self, root: Path | str | None = None) -> None:
        self._root = Path(root) if root is not None else None

    @property
    def root(self) -> Path:
        if self._root is not None:
            return self._root
        # Resolved per call, like ReadingStore: the user scope is ambient.
        from deeptutor.reading.store import ReadingStore

        return ReadingStore().root / RECEIPTS_DIR

    def path(self, session_id: str) -> Path:
        sid = str(session_id or "")
        name = (
            sid
            if _SAFE_SESSION_ID.match(sid)
            else "h_" + hashlib.sha256(sid.encode("utf-8")).hexdigest()[:40]
        )
        return self.root / f"{name}.jsonl"

    def exists(self, session_id: str) -> bool:
        path = self.path(session_id)
        return path.is_file() and path.stat().st_size > 0

    def record(
        self,
        session_id: str,
        *,
        target_id: Any,
        surface: Any,
        state: Any,
        turn_id: Any = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Append one receipt, stamped now; :class:`ReceiptError` when refused."""
        row = validate_receipt(target_id=target_id, surface=surface, state=state, turn_id=turn_id)
        row["at"] = float(now if now is not None else time.time())
        path = self.path(session_id)
        with _lock_for(path), exclusive_file_lock(path.with_name(f"{path.name}.lock")):
            rows = _read_rows(path)
            keys = {_key(existing) for existing in rows}
            if _key(row) not in keys and len(keys) >= MAX_KEYS:
                raise ReceiptError(f"a session holds at most {MAX_KEYS} receipt keys.")
            rows.append(row)
            compacted = compact(rows)
            if len(rows) >= COMPACT_MIN_ROWS and len(rows) >= 2 * len(compacted):
                _write_rows(path, compacted)
            else:
                with path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(row, separators=(",", ":")) + "\n")
        return row

    def rows(self, session_id: str) -> list[dict[str, Any]]:
        """The session's rows, compacted (and rewritten so when that shortens them)."""
        path = self.path(session_id)
        if not path.is_file():
            return []
        with _lock_for(path), exclusive_file_lock(path.with_name(f"{path.name}.lock")):
            rows = _read_rows(path)
            compacted = compact(rows)
            if len(compacted) < len(rows):
                _write_rows(path, compacted)
        return compacted


def _lock_for(path: Path) -> threading.Lock:
    key = os.path.normcase(str(path.parent.resolve() / path.name))
    if sys.platform == "win32":
        # A cold path lookup can expose either spelling of the same file.
        unc = "\\\\?\\unc\\"
        key = "\\\\" + key[len(unc) :] if key.startswith(unc) else key.removeprefix("\\\\?\\")
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


def _read_rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue  # a torn last line from a crash: the rest still holds
        if (
            isinstance(row, dict)
            and isinstance(row.get("target_id"), str)
            and row.get("surface") in SURFACES
            and row.get("state") in STATES
            and isinstance(row.get("at"), (int, float))
        ):
            rows.append(row)
    return rows


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    from deeptutor.services.file_io import atomic_write_text

    atomic_write_text(path, "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows))


# -- validation on read --------------------------------------------------------


def _event_targets(event: dict[str, Any]) -> tuple[tuple[str, dict[str, Any]], ...]:
    """The targets and passage metadata carried by a stored reader action."""
    if not isinstance(event, dict) or event.get("type") != "tool_result":
        return ()
    metadata = event.get("metadata")
    tool = metadata.get("tool_metadata") if isinstance(metadata, dict) else None
    if not isinstance(tool, dict):
        return ()
    if tool.get("reader_action") == "compare":
        sides = tool.get("sides")
        if tool.get("verified") is not True or not isinstance(sides, list) or len(sides) != 2:
            return ()
        targets = []
        for side in sides:
            if not isinstance(side, dict) or side.get("verified") is not True:
                return ()
            target = side.get("target_id")
            anchor = side.get("anchor")
            if (
                not isinstance(target, str)
                or len(target) > MAX_TARGET_CHARS
                or not isinstance(anchor, dict)
                or anchor.get("id") != target
            ):
                return ()
            parsed = parse_target(target)
            if (
                not parsed
                or not parsed.anchored
                or parsed.revision < 1
                or parsed.locator < 1
                or parsed.start is None
                or parsed.end is None
                or parsed.start >= parsed.end
                or side.get("material_id") != parsed.material_id
                or side.get("material_revision") != parsed.revision
                or side.get("locator") != parsed.locator
            ):
                return ()
            targets.append((target, {**side, "origin": tool.get("origin")}))
        return tuple(targets) if targets[0][0] != targets[1][0] else ()
    if tool.get("reader_action") not in READER_ACTIONS:
        return ()
    anchor = tool.get("anchor")
    target = tool.get("target_id") or (anchor.get("id") if isinstance(anchor, dict) else "")
    return ((str(target), tool),) if target else ()


def event_target(event: dict[str, Any]) -> str:
    """The target of a stored single-passage reader action, or an empty string."""
    targets = _event_targets(event)
    return targets[0][0] if len(targets) == 1 else ""


def _as_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


async def _turn_events(
    session_store: Any,
    session_id: str,
    *,
    limit: int | None,
    exclude_turn_id: str = "",
) -> AsyncIterator[tuple[str, float, list[dict[str, Any]]]]:
    """The session's stored turns and their full events, oldest first.

    Turns come from the stored messages: an assistant message's ``trace``
    names its turn. Targets come from the turn's full event list, never from
    the message's bounded preview, which can drop a reader ``tool_result``.
    """
    messages = await session_store.get_messages(session_id)
    turn_ids: list[str] = []
    started: dict[str, float] = {}
    for message in messages or ():
        if not isinstance(message, dict) or message.get("role") != "assistant":
            continue
        trace = message.get("trace")
        turn_id = str(trace.get("turn_id") or "") if isinstance(trace, dict) else ""
        if not turn_id or turn_id == exclude_turn_id or turn_id in started:
            continue
        turn_ids.append(turn_id)
        started[turn_id] = _as_float(trace.get("started_at"))
    if limit is not None:
        turn_ids = turn_ids[-limit:] if limit > 0 else []
    for turn_id in turn_ids:
        turn = await session_store.get_turn(turn_id)
        if isinstance(turn, dict) and turn.get("session_id") not in (None, "", session_id):
            continue
        start = _as_float((turn or {}).get("created_at")) or started[turn_id]
        yield turn_id, start, await session_store.get_events(turn_id) or []


async def session_turns(
    session_store: Any, session_id: str, *, limit: int = SCAN_TURNS, exclude_turn_id: str = ""
) -> list[TurnTargets]:
    """Recent turn targets, used by receipt validation and next-turn guidance."""
    return [
        TurnTargets(
            turn_id,
            start,
            frozenset(target for event in events for target, _ in _event_targets(event)),
        )
        async for turn_id, start, events in _turn_events(
            session_store, session_id, limit=limit, exclude_turn_id=exclude_turn_id
        )
    ]


async def activity_evidence(session_store: Any, session_id: str) -> dict[str, Any]:
    """Project reader targets and validate receipts over the whole conversation in one pass."""
    import asyncio

    turns = []
    projected = []
    async for turn_id, start, events in _turn_events(session_store, session_id, limit=None):
        targets = set()
        for event in events:
            for target, passage in _event_targets(event):
                targets.add(target)
                # Old events may have an anchor for receipts but no explicit Activity target.
                parsed = parse_target(target) if passage.get("target_id") else None
                if not parsed:
                    continue
                material = passage.get("material")
                material = material if isinstance(material, dict) else {}
                title = str(material.get("title") or "")
                filename = str(material.get("filename") or "")
                kind = str(material.get("kind") or "")
                if kind == "pdf":
                    title = display_pdf_metadata_title(title, filename)
                projected.append(
                    {
                        "target_id": target,
                        "title": title or filename or parsed.material_id,
                        "locator": parsed.locator,
                        "excerpt": str(passage.get("quote") or "")[:180]
                        if passage.get("verified") is True
                        else "",
                        "document_kind": kind,
                        "page_label": str(passage.get("page_label") or ""),
                        "passage_kind": str(passage.get("passage_kind") or ""),
                        "section": str(passage.get("section") or ""),
                        "follow_through": passage.get("origin") == "followthrough",
                        "timestamp": _as_float(event.get("timestamp")) or start,
                    }
                )
        turns.append(TurnTargets(turn_id, start, frozenset(targets)))
    rows = await asyncio.to_thread(ReceiptStore().rows, session_id)
    projected.sort(key=lambda item: item["timestamp"])
    return {"events": projected, "receipts": fold(rows, turns)}


def fold(rows: Iterable[dict[str, Any]], turns: list[TurnTargets]) -> list[dict[str, Any]]:
    """Validated receipts per (turn, target, surface), last write wins.

    A row naming a turn is kept only when that turn (among ``turns``) emitted
    its target. A row naming none goes to the latest turn that emitted the
    target and started before the row was written; when no such turn is known
    it keeps ``turn_id: None``. A target no turn emitted is dropped.
    """
    by_id = {turn.turn_id: turn for turn in turns}
    emitters: dict[str, list[TurnTargets]] = {}
    for turn in turns:
        for target in turn.targets:
            emitters.setdefault(target, []).append(turn)
    folded: dict[tuple[Any, str, str], dict[str, Any]] = {}
    for row in rows:
        target = str(row.get("target_id") or "")
        if target not in emitters:
            continue
        at = _as_float(row.get("at"))
        turn_id: str | None = str(row.get("turn_id") or "")
        if turn_id:
            named = by_id.get(turn_id)
            if named is None or target not in named.targets:
                continue
        else:
            earlier = [turn for turn in emitters[target] if turn.started_at <= at]
            turn_id = max(earlier, key=lambda t: t.started_at).turn_id if earlier else None
        key = (turn_id, target, str(row["surface"]))
        seen = bool(row.get("ever_visible")) or row.get("state") == "visible"
        before = folded.get(key)
        folded[key] = {
            "turn_id": turn_id,
            "target_id": target,
            "surface": row["surface"],
            "state": row["state"],
            "ever_visible": seen or bool(before and before["ever_visible"]),
            "updated_at": at,
        }
    return sorted(folded.values(), key=lambda r: r["updated_at"])


async def session_receipts(
    session_store: Any, session_id: str, *, store: ReceiptStore | None = None
) -> list[dict[str, Any]]:
    """``GET /api/reading/receipts``: the session's validated, folded receipts."""
    import asyncio

    receipts = store or ReceiptStore()
    if not await asyncio.to_thread(receipts.exists, session_id):
        return []
    turns = await session_turns(session_store, session_id)
    rows = await asyncio.to_thread(receipts.rows, session_id)
    return fold(rows, turns)


def unseen_targets(folded: list[dict[str, Any]], turn_id: str) -> list[tuple[str, tuple[str, ...]]]:
    """Targets of ``turn_id`` never seen on any surface, with their unseen states.

    ``ever_visible`` on any surface makes a target seen (a later minimise does
    not unsee it). Of the rest, a target counts only when its latest receipt
    on some surface is ``held``, ``hidden`` or ``failed``. A target with no
    receipt never appears: unconfirmed is not failure.
    """
    by_target: dict[str, list[dict[str, Any]]] = {}
    for row in folded:
        if row.get("turn_id") == turn_id:
            by_target.setdefault(str(row["target_id"]), []).append(row)
    found: list[tuple[str, tuple[str, ...]]] = []
    for target, rows in by_target.items():
        if any(row["ever_visible"] for row in rows):
            continue
        states = tuple(s for s in UNSEEN_STATES if any(row["state"] == s for row in rows))
        if states:
            found.append((target, states))
    return found


__all__ = [
    "MAX_KEYS",
    "MAX_TARGET_CHARS",
    "RECEIPTS_DIR",
    "STATES",
    "SURFACES",
    "UNSEEN_STATES",
    "ReceiptError",
    "ReceiptStore",
    "Target",
    "TurnTargets",
    "compact",
    "event_target",
    "fold",
    "parse_target",
    "session_receipts",
    "session_turns",
    "unseen_targets",
    "validate_receipt",
]
