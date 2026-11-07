"""Lesson loop extension (spec/egm/design_draft.md TP4, PR3).

Active only for lesson-mode conversations with ``lesson_experience.generation``
on. It adds one prompt block and no tools. Activation is decided by the model
from that block (no second classifier call, owner decision OD4): an ordinary
turn gets the activation rule, a Continue turn gets the next-stretch rule plus
the server-built exploration summary (:mod:`.summary`).
"""

from __future__ import annotations

from importlib import resources
import logging
from typing import Any

from deeptutor.capabilities.partner_authoring.binding import is_partner_authoring_turn
from deeptutor.capabilities.protocol import PromptBlock
from deeptutor.core.context import UnifiedContext

logger = logging.getLogger(__name__)


def _generation_enabled() -> bool:
    try:
        from deeptutor.services.config.runtime_settings import lesson_flags

        return lesson_flags()["generation"]
    except Exception:
        logger.warning("lesson flags unreadable; lesson extension inactive", exc_info=True)
        return False


def _load(language: str, name: str) -> str:
    lang = "zh" if language.lower().startswith("zh") else "en"
    return (
        resources.files(__package__)
        .joinpath("prompts", lang, f"{name}.md")
        .read_text(encoding="utf-8")
        .strip()
    )


class LessonLoopCapability:
    name = "lesson"
    owned_tools: tuple[str, ...] = ()

    def is_active(self, context: UnifiedContext) -> bool:
        metadata = context.metadata
        lesson = metadata.get("lesson")
        if not (isinstance(lesson, dict) and lesson.get("mode")):
            return False
        if (
            metadata.get("mastery_mode")
            or metadata.get("immersive_reading_mode")
            or metadata.get("selection_tutor_context")
            or isinstance(metadata.get("partner_group"), dict)
            or is_partner_authoring_turn(context)
        ):
            return False
        return _generation_enabled()

    def system_block(
        self,
        context: UnifiedContext,
        *,
        language: str,
        prompts: dict[str, Any],
    ) -> PromptBlock | None:
        _ = prompts
        if not self.is_active(context):
            return None
        lesson = context.metadata["lesson"]
        stretch = _load(language, "stretch")
        if lesson.get("learning_mode") in ("quiet", "interactive"):
            from deeptutor.services.config.runtime_settings import lesson_flags

            flags = lesson_flags()
            if all(
                flags.get(key) is True
                for key in ("explainer", lesson["learning_mode"], "generation", "reader")
            ):
                stretch = _load(language, "concise")
        if lesson.get("start"):
            content = _load(language, "start").replace("{stretch}", stretch)
        elif lesson.get("continue"):
            content = (
                _load(language, "continue")
                .replace("{stretch}", stretch)
                .replace("{summary}", str(lesson.get("summary") or ""))
            )
        else:
            content = _load(language, "activation").replace("{stretch}", stretch)
        return PromptBlock("lesson", content)

    def augment_kwargs(
        self,
        tool_name: str,
        kwargs: dict[str, Any],
        context: UnifiedContext,
    ) -> dict[str, Any]:
        _ = tool_name, context
        return kwargs

    def pre_loop_seed(self, context: UnifiedContext) -> str:
        _ = context
        return ""


__all__ = ["LessonLoopCapability"]
