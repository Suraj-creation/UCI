"""The finish guard's heading redirect (milestone 2, owner decision 1, option a).

Asked to explain something while showing the relevant passage, the model marked
the section heading in 6 of 7 runs, though the result named the section's
definition and where it is. The browser harness showed heading cards are drawn
and seen, so by the owner's rule the evidence guard now sends such a turn back
once, with the section's own pointer, so the model marks the passage that
answers.

It fires only when all of these hold:

* the turn's intent call asked to be shown something (``requested_action`` is
  highlight, underline or annotate), the same reading as the existing guard;
* every verified mark of the turn is a heading, and the latest attempt holds
  (``shown_verified``): a failed later attempt is the existing redirect's case;
* the marked heading's section holds a statement or definition: the pointer
  ``_passage_identity`` found for it (``structure.section_answer``, else the
  section-confined search), kept on the binding at mark time;
* the request does not name the section: neither its number in the user's
  message (digits, any language) nor its title in the intent call's
  ``request_words``.

The last check is the one language cue, and it is narrow: no English word list,
only the document's own section number and title matched against what the
user typed and what the intent call said the request was. "Take me to the
section on episodic memory" carries the title in its request words; "explain
episodic memory while showing me the relevant passage" usually does not ("showing
me the relevant passage"). When the intent call copies the whole message, the
title is in it and the guard stands down, which is the behaviour before this
change.

A bare jump never qualifies (it has no verified kind), and the existing
``redirected`` flag keeps it to one redirect per turn whichever rule fires.
"""

from __future__ import annotations

import re
from typing import Any

from deeptutor.capabilities.reading._tool_base import ACTIONS_KEY

# On the turn binding: evidence id -> {"pointer", "section"} of a verified
# heading mark whose section holds a statement or definition.
HEADING_POINTERS_KEY = "heading_pointers"
REASON = "heading"
# "13.5 Bayes' Theorem", "4.1. Episodic Memory": the number, then the title.
_SECTION_NUMBER = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+")

TEMPLATE = (
    "Your reply above was withdrawn and the user has not seen it as the answer. "
    "The passage you identified is the section's heading, which only says where the section "
    "starts; the user asked to be shown the passage itself. {pointer}. Read that page with "
    "read_material if the words above are cut, then {step}. Answer only after that result, "
    "from what the document says."
)


def remember_heading(
    binding: Any, metadata: dict[str, Any], kind: str, section: str, pointer: str
) -> None:
    """Keep a verified heading mark's section pointer on the binding; no-op otherwise."""
    anchor = metadata.get("anchor") if isinstance(metadata, dict) else None
    evidence = str(anchor.get("id") or "") if isinstance(anchor, dict) else ""
    if not isinstance(binding, dict) or kind != "heading" or not pointer or not evidence:
        return
    binding.setdefault(HEADING_POINTERS_KEY, {})[evidence] = {
        "pointer": pointer,
        "section": section,
    }


def heading_only(binding: Any) -> dict[str, str] | None:
    """The pointer of the turn's latest verified heading mark, when every verified mark is a heading.

    None when there is no verified mark, when one is not a heading, or when the
    heading's section has no statement or definition (no pointer was kept).
    """
    if not isinstance(binding, dict):
        return None
    verified = [
        row
        for row in binding.get(ACTIONS_KEY) or ()
        if isinstance(row, dict) and row.get("verified") and not row.get("failed")
    ]
    if not verified or any(row.get("passage_kind") != "heading" for row in verified):
        return None
    for row in reversed(verified):
        handle = row.get("source_handle")
        source = (binding.get("source_bindings") or {}).get(handle) or binding
        pointers = source.get(HEADING_POINTERS_KEY) or {}
        found = pointers.get(str(row.get("evidence") or ""))
        if isinstance(found, dict) and found.get("pointer"):
            return {
                "pointer": str(found["pointer"]),
                "section": str(found.get("section") or ""),
                **({"source_handle": handle} if isinstance(handle, str) and handle else {}),
            }
    return None


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", str(text or "").lower())).strip()


def names_section(message: str, reply: Any, section: str) -> bool:
    """Whether the request names the marked section: its number, or its title in the request words."""
    match = _SECTION_NUMBER.match(section or "")
    number = match.group(1) if match else ""
    title = _norm(_SECTION_NUMBER.sub("", section or ""))
    if number and "." in number:
        # A dotted section number typed by the user ("go to 4.1", "看 4.1 节").
        if re.search(rf"(?<![\d.]){re.escape(number)}(?![\d])", str(message or "")):
            return True
    words = str((reply or {}).get("request_words") or "") if isinstance(reply, dict) else ""
    if number and re.search(rf"(?<![\d.]){re.escape(number)}(?![\d])", words):
        return True
    return bool(title) and title in _norm(words)


__all__ = [
    "HEADING_POINTERS_KEY",
    "REASON",
    "TEMPLATE",
    "heading_only",
    "names_section",
    "remember_heading",
]
