"""The next-turn line: a mark from the last answer that the browser could not show.

The browser reports, per reader action and surface, whether it drew the mark
and whether the user could see it (:mod:`deeptutor.reading.receipts`). A chat
turn's system block carries one line per target of the session's immediately
previous turn that was never seen on any surface and whose latest receipt on
some surface is ``held``, ``hidden`` or ``failed``. Earlier turns never repeat
(their receipts are stale), and a target with no receipt gets nothing:
clients without a DOM (the WebSocket eval, the SDK, the CLI) send none, and
"unconfirmed" is not "failed".

The line is built from the stored state and the server-known page (the
locator in the target id, labelled the way the tools label it), never from
anything the client wrote.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from deeptutor.core.context import UnifiedContext

logger = logging.getLogger(__name__)

# On the turn's ``reading`` extension: set by ``pre_loop``, read by ``system_block``.
RECEIPT_LINES_KEY = "receipt_lines"
# Every line carries it; the e2e model fixture looks for it (``turn_fixture``).
SEEN_PHRASE = "from your last answer was not seen"
# What each unseen state means, in the order a line names them.
REASONS = {
    "failed": "the page could not be drawn",
    "hidden": "the document view was hidden (minimised, closed or behind another tab)",
    "held": "the user was reading elsewhere in the document, so the reader did not move to it",
}


def line_for(target_id: str, states: tuple[str, ...]) -> str:
    """One line for an unseen target, or "" when its material or page is unknown."""
    from deeptutor.multi_user.learning_access import learning_material_allowed
    from deeptutor.reading import ReadingStore, locator_phrase, page_labels
    from deeptutor.reading.receipts import parse_target

    target = parse_target(target_id)
    reasons = [REASONS[state] for state in REASONS if state in states]
    if target is None or not reasons or not learning_material_allowed(target.material_id):
        return ""
    try:
        store = ReadingStore()
        manifest = store.manifest(target.material_id)
        if not 1 <= target.locator <= manifest.unit_count:
            return ""
        label = page_labels(store, target.material_id).label(target.locator)
        where = locator_phrase(manifest.unit, target.locator, label)
    except Exception:
        logger.info("receipt line: material %s unavailable", target.material_id, exc_info=True)
        return ""
    what = f"mark on {where}" if target.anchored else f"jump to {where}"
    return f"Your {what} {SEEN_PHRASE}: {'; and '.join(reasons)}."


async def previous_turn_lines(context: UnifiedContext, *, session_store: Any = None) -> list[str]:
    """Lines for the previous turn's unseen targets; [] when there is nothing to say.

    Returns before touching the session store when the session has no
    receipts at all, which is every turn from a client without a DOM.
    """
    from deeptutor.reading.receipts import ReceiptStore, fold, session_turns, unseen_targets

    session_id = str(context.session_id or "").strip()
    if not session_id:
        return []
    receipts = ReceiptStore()
    if not await asyncio.to_thread(receipts.exists, session_id):
        return []
    if session_store is None:
        from deeptutor.services.session import get_session_store

        session_store = get_session_store()
    # The latest turn other than this one. A row posted without a turn can only
    # belong to it if that turn emitted the target and started before the row
    # was written, so scanning that one turn decides every row the line needs.
    turns = await session_turns(
        session_store, session_id, limit=1, exclude_turn_id=str(context.runtime.turn_id or "")
    )
    if not turns:
        return []
    rows = await asyncio.to_thread(receipts.rows, session_id)
    unseen = unseen_targets(fold(rows, turns), turns[-1].turn_id)
    if not unseen:
        return []

    def _lines() -> list[str]:
        return [line for line in (line_for(t, states) for t, states in unseen) if line]

    return await asyncio.to_thread(_lines)


__all__ = ["REASONS", "RECEIPT_LINES_KEY", "SEEN_PHRASE", "line_for", "previous_turn_lines"]
