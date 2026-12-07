"""Learning actions on a selected passage.

The server owns the action list, the learner-facing label and the instruction
text. The browser sends only an action id, so a request cannot change what an
action asks of the model. An action runs as one ordinary turn in the passage's
existing Selection Tutor thread.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
import re

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SelectionAction:
    #: Stored as the learner's message in the thread, so history reads on its own.
    label: dict[str, str]
    #: Appended to the tutor's system context after the fenced passage.
    instruction: dict[str, str]
    #: Only for a selection that is a whole formula (``$...$`` / ``$$...$$``).
    formula_only: bool = False


SELECTION_ACTIONS: dict[str, SelectionAction] = {
    "explain": SelectionAction(
        label={"en": "Explain this", "zh": "解释这段"},
        instruction={
            "en": (
                "Explain the selected passage: what it says and what it means in this "
                "context. Stay on the selection; do not summarize the whole message."
            ),
            "zh": "解释选中的内容：它说了什么，在此处是什么意思。只围绕选中内容，不要总结整条消息。",
        },
    ),
    "simplify": SelectionAction(
        label={"en": "Simplify this", "zh": "简单地说"},
        instruction={
            "en": (
                "Re-explain the selected passage in simpler words: short sentences, "
                "everyday vocabulary, no new technical terms. Keep the meaning exact; "
                "do not drop or change any claim."
            ),
            "zh": "用更简单的话重新解释选中的内容：短句、日常用语、不引入新术语。意思保持准确，不要删改任何论断。",
        },
    ),
    "example": SelectionAction(
        label={"en": "Give an example", "zh": "举个例子"},
        instruction={
            "en": (
                "Give one concrete example that illustrates the selected passage. Begin "
                "with 'Example:', then add one sentence linking the example back to the passage."
            ),
            "zh": "给出一个具体例子说明选中的内容。以“例子：”开头，再用一句话说明例子与原文的对应关系。",
        },
    ),
    "analogy": SelectionAction(
        label={"en": "Give an analogy", "zh": "打个比方"},
        instruction={
            "en": (
                "Give one analogy from everyday life for the selected passage. Begin with "
                "'Analogy:', then say in one sentence where the analogy stops matching the idea."
            ),
            "zh": "用一个日常生活中的类比说明选中的内容。以“类比：”开头，再用一句话说明这个类比在哪里与原意不再相符。",
        },
    ),
    "derive": SelectionAction(
        label={"en": "Derive step by step", "zh": "逐步推导"},
        instruction={
            "en": (
                "Derive the selected formula step by step from the definitions or the "
                "surrounding context. Number the steps, make one transformation per step, "
                "and give the reason for each. If the formula cannot be derived from what "
                "is given, say so instead of inventing steps."
            ),
            "zh": "依据定义或上下文逐步推导选中的公式。为步骤编号，每步只做一次变换并说明理由。若无法从已知内容推导，请直说，不要编造步骤。",
        },
        formula_only=True,
    ),
}


_MARKDOWN_MATH = re.compile(
    r"(?<!\\)\$\$((?:\\.|[^\\$])+?)\$\$"
    r"|(?<![\\$])\$((?:\\.|[^\\$\n])+?)\$(?!\$)"
    r"|\\\[(.+?)\\\]|\\\((.+?)\\\)",
    re.DOTALL,
)


def _formula_body(match: re.Match) -> str:
    return " ".join(next(value for value in match.groups() if value is not None).split())


def selected_latex_body(selection: str) -> str | None:
    """Read a selection that consists of one mathematical expression."""
    match = _MARKDOWN_MATH.fullmatch(selection.strip())
    if match:
        body = _formula_body(match)
        if re.search(r"\\[A-Za-z]+|[_^=+*/<>-]", body):
            return body
    return None


def is_whole_formula_selection(source: str, selection: str) -> bool:
    body = selected_latex_body(selection)
    return body is not None and any(
        body == _formula_body(match) for match in _MARKDOWN_MATH.finditer(source)
    )


def matches_displayed_formula_fragment(source: str, fragment: str) -> bool:
    fragment = "".join(fragment.split())
    if not re.fullmatch(r"[A-Za-z0-9.+=*/()<>-]{1,120}", fragment):
        return False
    for match in _MARKDOWN_MATH.finditer(source):
        body = re.sub(
            r"\\(times|cdot|div)\b", lambda m: "/" if m[1] == "div" else "*", _formula_body(match)
        )
        if fragment in re.sub(r"[\s{}^_]", "", body):
            return True
    return False


def _lang(language: str | None) -> str:
    return "zh" if str(language or "en").lower().startswith("zh") else "en"


def available_selection_actions(*, flags: dict[str, bool] | None = None) -> list[str]:
    """Action ids the server accepts now: the flag needs explorations too.

    Without explorations there is no anchor, no depth limit and no thread
    reuse, so every action would open a new, unbounded thread.
    """
    if flags is None:
        from deeptutor.services.config.runtime_settings import lesson_flags

        flags = lesson_flags()
    if not (flags.get("selection_actions") and flags.get("explorations")):
        return []
    return list(SELECTION_ACTIONS)


def selection_action_label(action: str, language: str | None) -> str:
    return SELECTION_ACTIONS[action].label[_lang(language)]


def selection_action_instruction(action: str, language: str | None) -> str:
    return SELECTION_ACTIONS[action].instruction[_lang(language)]


def validate_selection_action(action: str, context: dict, *, is_formula: bool) -> str:
    """Return ``action`` if this resolved selection may run it, else raise ValueError.

    ``context`` is the resolved Selection Tutor context. Messages are shown to
    the learner, so they say what to do instead and name no internals. One log
    record per request, with no learner text (design TP10 style).
    """
    source_id = context.get("source_message_id")
    grounded = isinstance(source_id, int) and not isinstance(source_id, bool) and source_id > 0
    reason, message = "", ""
    if action not in SELECTION_ACTIONS:
        reason, message = "unknown", "Unknown learning action."
    elif action not in available_selection_actions():
        reason, message = (
            "disabled",
            "Learning actions are turned off. You can still ask Little Aven.",
        )
    elif not grounded or context.get("source_message_role") != "assistant":
        reason, message = (
            "ungrounded",
            (
                "Learning actions work on a finished, saved reply, and this passage could not "
                "be checked against one. You can still ask Little Aven about it."
            ),
        )
    elif SELECTION_ACTIONS[action].formula_only and not is_formula:
        reason, message = "not_formula", "Derive step by step needs a whole formula to be selected."
    logger.info(
        "lesson.selection_action action=%s outcome=%s grounded=%s selection_chars=%d",
        action if action in SELECTION_ACTIONS else "other",
        f"rejected:{reason}" if reason else "accepted",
        grounded,
        len(str(context.get("selected_text") or "")),
    )
    if reason:
        raise ValueError(message)
    return action
