"""Test support: insert a lesson exchange whose reply carries stored figures.

In production only the live figure writer (``figure_writer.py``, at insert) writes
``metadata.lesson_figures``, and metadata is never updated after insert, so a
fixed figure can only reach a message by inserting the whole assistant message.
This helper does that, through the real session store, so the browser reads it
back over the real API without a model call.

It is for throwaway data homes only (``require_safe_environment``), and it is
not exposed over HTTP. It computes the units with ``lesson_units_metadata``
directly: unlike the production insert path it does not consult the reader flag,
so a seeded message always has units. A seeded message therefore proves the
read and render path, not the live writer.
"""

from __future__ import annotations

from typing import Any

from deeptutor.capabilities.lesson.figures import validate_lesson_figures
from deeptutor.capabilities.lesson.units import lesson_units_metadata
from deeptutor.testing.turn_fixture import require_safe_environment


async def seed_figure_lesson(
    store: Any,
    *,
    user_text: str,
    assistant_text: str,
    figures: list[dict[str, Any]],
    title: str = "Figure lesson",
    validate: bool = True,
) -> dict[str, Any]:
    """Create a lesson-mode session with one user turn and one completed assistant reply.

    ``validate=False`` stores ``figures`` untouched, to seed an invalid record
    for failure-path tests; by default an invalid plan raises ``ValueError``.
    Returns ``{"session_id", "user_message_id", "assistant_message_id"}``.
    """
    require_safe_environment()
    if validate:
        _, rejected = validate_lesson_figures(figures, assistant_text)
        if rejected:
            raise ValueError(
                "figures rejected: " + ", ".join(f"{r.index}:{r.reason}" for r in rejected)
            )
    session = await store.create_session(title)
    session_id = session["id"]
    await store.update_session_preferences(session_id, {"lesson_mode": True})
    user_id = await store.add_message(session_id, "user", user_text)
    assistant_id = await store.add_message(
        session_id,
        "assistant",
        assistant_text,
        capability="chat",
        metadata={
            "turn_status": "completed",
            "lesson_units": lesson_units_metadata(assistant_text),
            "lesson_figures": figures,
        },
    )
    return {
        "session_id": session_id,
        "user_message_id": user_id,
        "assistant_message_id": assistant_id,
    }
