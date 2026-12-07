"""Ground Institute conversations in one saved lesson and selection."""

from __future__ import annotations

from dataclasses import dataclass
from html import unescape
import re
import unicodedata

from deeptutor.services.institute_sources import InstituteError
from deeptutor.services.session import selection_actions


def block_questions(session, block_id):
    if not block_id:
        return []
    return [q for q in session["questions"] if q.get("block_id") == block_id]


def model_dialogue(questions):
    return [
        {
            "question": question["text"],
            "answer": question["answer"],
            **{k: question[k] for k in ("learning_action", "selection") if k in question},
        }
        for question in questions[-8:]
    ]


def _normalized_selection(value):
    return " ".join(unescape(value).split())


def _visible_markdown(value):
    value = re.sub(r"(?m)^[ \t]{0,3}(?:#{1,6}|>|[-+*]|\d+[.)])[ \t]+", "", value)
    value = re.sub(r"\[([^\]\n]+)\]\([^\n)]*\)", r"\1", value)
    return _normalized_selection(re.sub(r"[*\x60~]+|(?<!\w)_|_(?!\w)", "", value))


_MATH_SYMBOLS = str.maketrans({"\u2212": "-", "\u00d7": "*", "\u00b7": "*", "\u00f7": "/"})


def _contains_selection(source, selection, learning_action):
    if selection_actions.is_whole_formula_selection(source, selection):
        return True
    if learning_action == "derive":
        return False
    normalized = _normalized_selection(selection)
    if normalized in _normalized_selection(source) or normalized in _visible_markdown(source):
        return True
    displayed = unicodedata.normalize("NFKC", normalized).translate(_MATH_SYMBOLS)
    if displayed == normalized:
        return False
    return selection_actions.matches_displayed_formula_fragment(source, displayed)


def require_selection_action(learning_action):
    if learning_action and learning_action != "ask":
        if learning_action not in selection_actions.available_selection_actions():
            raise InstituteError(
                "Learning actions are turned off. You can still ask Little AVEN.", 403
            )


@dataclass(frozen=True)
class QuestionContext:
    text: str
    history: list
    source_answer: dict | None = None


def question_context(session, block, data, citations_current):
    learning_action = data.get("learning_action")
    selection = data.get("selection", "")
    source_question_id = data.get("source_question_id")
    text = data.get("text", "")
    questions = block_questions(session, block.get("id"))
    ordinary = [q for q in questions if not q.get("learning_action")]
    if not learning_action:
        if selection or source_question_id:
            raise InstituteError("Choose an action for the selected passage.", 422)
        if not text.strip():
            raise InstituteError("Enter text for this action.")
        return QuestionContext(text, ordinary[-8:])
    if not data.get("block_id") or not block:
        raise InstituteError("Select text in a saved teaching block first.", 409)
    if not selection.strip() and (learning_action != "ask" or source_question_id):
        raise InstituteError("Select text before using Little AVEN.", 422)
    require_selection_action(learning_action)
    source_answer = None
    if source_question_id or (
        selection and not _contains_selection(block["text"], selection, learning_action)
    ):
        source_answer = next(
            (
                q
                for q in reversed(ordinary)
                if (not source_question_id or q["id"] == source_question_id)
                and _contains_selection(q["answer"], selection, learning_action)
                and citations_current(q.get("citations", []))
            ),
            None,
        )
        if source_answer is None:
            message = (
                "Derive step by step needs a whole formula from this teaching block."
                if learning_action == "derive"
                else "Select text that appears in this saved teaching block."
            )
            raise InstituteError(message, 422)
    if learning_action == "ask":
        if not text.strip():
            raise InstituteError("Enter a question about this selection.", 422)
    else:
        source_text = source_answer["answer"] if source_answer else block["text"]
        language = "zh" if re.search(r"[\u4e00-\u9fff]", source_text) else "en"
        text = selection_actions.selection_action_label(learning_action, language)
    origin = source_answer["id"] if source_answer else None
    normalized = _normalized_selection(selection)
    history = [
        q
        for q in questions
        if q.get("learning_action")
        and q.get("source_question_id") == origin
        and _normalized_selection(q.get("selection", "")) == normalized
    ]
    return QuestionContext(text, history[-8:], source_answer)
