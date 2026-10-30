"""Selection Tutor exploration threads: anchors and their states.

spec/egm/design_draft.md TP3.1-TP3.6. A Selection Tutor child session records,
once at creation, which message and passage it explores
(``preferences.exploration_anchor``). The explorations list finds those threads
again after a reload and reports, per thread, what the server can verify about
its source:

* ``source_present`` — the source message exists and the saved quote is still
  grounded in it. Whether it is on the branch the learner is viewing is decided
  by the browser, which owns the visible-path walk (``web/lib/message-branches.ts``);
  the server never reports a thread as confirmed ``ok``.
* ``source_deleted`` — the source message is gone (deleted, or replaced by
  regenerate). The thread is read-only.
* ``ungrounded`` — the message exists but the quote no longer occurs in it.

A thread is never moved to a different message because its text matches.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

MAX_EXPLORATION_DEPTH = 3
QUOTE_MAX_CHARS = 500


def turn_status_stamping_enabled() -> bool:
    """Whether assistant rows get ``metadata.turn_status`` at insert. Never raises:
    it is called on the cancel path, where an exception would drop the reply."""
    try:
        from deeptutor.services.config.runtime_settings import lesson_flags

        return lesson_flags()["explorations"]
    except Exception:
        logger.warning("lesson flags unreadable; turn_status not stamped", exc_info=True)
        return False


def lesson_units_for_insert(content: str, *, lesson_mode: bool, tutor: bool) -> dict[str, Any]:
    """``{"lesson_units": ...}`` to merge into a reply's metadata at insert, or ``{}``.

    Only for lesson sessions and Selection Tutor replies, with the reader flag
    on (design TP2.3). Never raises: it runs on the cancel path too.
    """
    if not (lesson_mode or tutor):
        return {}
    try:
        from deeptutor.capabilities.lesson.units import lesson_units_metadata
        from deeptutor.services.config.runtime_settings import lesson_flags

        if not lesson_flags()["reader"]:
            return {}
        meta = lesson_units_metadata(content)
    except Exception:
        logger.warning("lesson units not computed", exc_info=True)
        return {}
    logger.info(
        "lesson.units status=%s reason=%s units=%d tutor=%s",
        meta["status"],
        meta["reason"],
        len(meta["units"]),
        tutor,
    )
    return {"lesson_units": meta}


_STRETCH_MARKER = re.compile(r"^(?:Next|下一步)[ \t]*[:：][ \t]*(.*)$")


def lesson_marker_for_insert(content: str, *, lesson_mode: bool, is_continue: bool) -> dict[str, Any]:
    """``{"lesson": {"stretch": True, "next": ...}}`` for a lesson stretch, or ``{}``.

    A stretch is a lesson-mode reply whose final non-empty line is the
    ``Next:`` marker, or any Continue reply (design TP4.3). Generation flag
    only. Never raises: it runs on the cancel path too.
    """
    if not (lesson_mode or is_continue):
        return {}
    try:
        from deeptutor.services.config.runtime_settings import lesson_flags

        if not lesson_flags()["generation"]:
            return {}
        lines = [line.strip() for line in str(content or "").splitlines() if line.strip()]
        match = _STRETCH_MARKER.match(lines[-1]) if lines else None
    except Exception:
        logger.warning("lesson marker not computed", exc_info=True)
        return {}
    if not (match or is_continue):
        return {}
    logger.info("lesson.marker detected=%s continue=%s", bool(match), is_continue)
    return {"lesson": {"stretch": True, "next": match.group(1).strip() if match else None}}


def supports_grounded_anchors(store: Any) -> bool:
    """True for stores with integer message ids and branch paths (SQLite).

    On PocketBase, ids are strings and tutor turns are not grounded server-side
    (``_resolve_selection_tutor_context`` only grounds integer ids), so
    unit-anchored writes are refused there (design TP3.6 / OD7).
    """
    return callable(getattr(store, "get_message_path", None))


def build_exploration_anchor(
    selection_context: dict[str, Any],
    *,
    parent_session_id: str,
    parent_preferences: dict[str, Any],
    existing_preferences: dict[str, Any],
) -> dict[str, Any] | None:
    """Anchor for a new exploration thread, or ``None`` when nothing should be written.

    Written once: a thread that already has an anchor keeps it. Raises
    ``RuntimeError`` past the depth limit. Unit fields are kept only when the
    source message id is an integer, i.e. the server grounded the selection.
    """
    from deeptutor.services.config.runtime_settings import lesson_flags

    if not lesson_flags()["explorations"] or existing_preferences.get("exploration_anchor"):
        return None
    parent_anchor = parent_preferences.get("exploration_anchor") or {}
    depth = int(parent_anchor.get("depth") or 0) + 1
    if depth > MAX_EXPLORATION_DEPTH:
        raise RuntimeError("Exploration depth limit reached")
    source_message_id = selection_context.get("source_message_id")
    grounded = isinstance(source_message_id, int) and not isinstance(source_message_id, bool)
    anchor: dict[str, Any] = {
        "source_message_id": source_message_id if grounded else None,
        "quote": str(selection_context.get("selected_text") or "")[:QUOTE_MAX_CHARS],
        "unit_contract": None,
        "unit_id": None,
        "unit_hash": None,
        "root_session_id": str(parent_anchor.get("root_session_id") or parent_session_id),
        "depth": depth,
    }
    if grounded and selection_context.get("unit_id"):
            anchor.update(
                unit_contract=selection_context.get("unit_contract"),
                unit_id=selection_context.get("unit_id"),
                unit_hash=selection_context.get("unit_hash"),
            )
    return anchor


def anchor_state(anchor: dict[str, Any], parent_messages: list[dict[str, Any]]) -> str:
    from deeptutor.services.session._turn_runtime_shared import _selection_is_grounded

    source_id = anchor.get("source_message_id")
    if source_id is None:
        return "source_unverified"
    source = next((m for m in parent_messages if m.get("id") == source_id), None)
    if source is None:
        return "source_deleted"
    if not _selection_is_grounded(str(source.get("content") or ""), str(anchor.get("quote") or "")):
        return "ungrounded"
    return "source_present"


async def list_explorations(store: Any, session_id: str) -> list[dict[str, Any]]:
    """Direct Selection Tutor children of ``session_id`` that carry an anchor."""
    children = [
        child
        for child in await store.list_child_sessions(session_id)
        if (child.get("preferences") or {}).get("session_kind") == "selection_tutor"
        and (child.get("preferences") or {}).get("exploration_anchor")
    ]
    if not children:
        return []
    parent_messages = await store.get_messages(session_id)
    rows = []
    for child in children:
        anchor = child["preferences"]["exploration_anchor"]
        state = anchor_state(anchor, parent_messages)
        child_id = child.get("session_id") or child.get("id")
        logger.info(
            "lesson.anchor session=%s child=%s state=%s depth=%s unit=%s",
            session_id,
            child_id,
            state,
            anchor.get("depth"),
            bool(anchor.get("unit_id")),
        )
        rows.append(
            {
                "session_id": child_id,
                "title": child.get("title") or "",
                "message_count": child.get("message_count") or 0,
                "updated_at": child.get("updated_at"),
                "anchor": anchor,
                "anchor_state": state,
            }
        )
    return rows
