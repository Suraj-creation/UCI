"""Document follow-through: make an explicit "show me" end in a verified reader action.

Free tool selection among ~30 tools is where small models break: they read the
passage, quote it in prose and never call ``reader_goto``. This stage runs once
after the answer loop of a plain-chat turn with a bound material, and only when
no verified ``reader_goto``/``reader_annotate`` happened in the turn.

It makes provider calls whose ``tool_choice`` is pinned to a single function, so
each reply is structured by the API rather than parsed from prose:

1. ``document_request`` sees only the user's latest message and answers one
   question: did it ask to be shown, pointed to, taken to, or to have something
   highlighted, underlined, marked or opened in the document? The model must
   copy the words that ask; an action whose words are not in the message is
   dropped. Measured: given the answer and the page text as well, gpt-4.1-mini
   chose to show a passage for 9/9 questions that did not ask to see anything.
2. Only then, ``document_passage`` picks the page and a verbatim sentence from
   the answer, the contents map and the text of the pages the turn read. The
   quote is checked here before anything is shown, with one retry that feeds
   back the verifier's message.

Because the intent call reads only the user's message, the capability starts
it when the loop starts (``ReadingCapability.loop_starting``). Its reply lets
``finish_instruction`` send the loop back once to show the passage before it
answers, and is passed here as ``intent`` so it is not asked twice. This stage
remains the safety net for a loop that still answered without showing.

The real ``reader_goto`` or ``reader_annotate`` then runs through the loop's own
dispatch, so verification, metadata, persistence and the web peek are
unchanged; its tool metadata carries ``origin: "followthrough"``. There is no
keyword list: whether the user asked is the model's call, in a context with
nothing else in it.
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any, Awaitable, Callable

from deeptutor.capabilities.reading._tool_base import ORIGIN_KWARG, READ_LOCATORS_KEY
from deeptutor.core.context import UnifiedContext

logger = logging.getLogger(__name__)

ORIGIN = "followthrough"
MAX_PAGES = 3
PAGE_CHARS = 2500
ANSWER_CHARS = 2000
REQUEST_CHARS = 1000
ACTIONS = ("highlight", "underline", "annotate")
# Passed as ``intent`` when the intent call has not run yet this turn.
NOT_COMPUTED: Any = object()
# Where the intent reply this stage acted on is kept (on the ``reading``
# extension), so the turn's ledger can name it even when it was asked in-line.
INTENT_REPLY_KEY = "intent_reply"

CallFunction = Callable[[list[dict[str, Any]], dict[str, Any]], Awaitable[dict[str, Any] | None]]
DispatchTool = Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]

REQUEST_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "document_request",
        "description": "Classify whether the user's message asks to see a place in their document.",
        "parameters": {
            "type": "object",
            "properties": {
                "request_words": {
                    "type": "string",
                    "description": (
                        "The exact words of the message that ask to be shown, pointed to or "
                        "taken to something in the document, or to highlight, underline, mark "
                        "or open it. Empty if the message asks no such thing."
                    ),
                },
                "action": {
                    "type": "string",
                    "enum": ["none", *ACTIONS],
                    "description": (
                        "none if request_words is empty. highlight shows the passage with "
                        "the usual highlight: use it for show, point to, take me to, open and "
                        "highlight. underline only if the message says underline; annotate only "
                        "if it asks for a lasting mark or note."
                    ),
                },
            },
            "required": ["request_words", "action"],
            "additionalProperties": False,
        },
    },
}

PASSAGE_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "document_passage",
        "description": "Pick the passage of the document the user asked to see.",
        "parameters": {
            "type": "object",
            "properties": {
                "locator": {"type": "integer", "description": "Page of the passage."},
                "quote": {
                    "type": "string",
                    "description": "One sentence copied character for character from that page's text.",
                },
                "presentation": {
                    "type": "string",
                    "enum": ["peek", "focused", "workspace"],
                    "description": "peek unless the user asked to open or study the document.",
                },
            },
            "required": ["locator", "quote"],
            "additionalProperties": False,
        },
    },
}

REQUEST_SYSTEM = (
    "You read one chat message from a user who has a document attached. Say whether the "
    "message asks to be shown, pointed to or taken to something in the document, or to "
    "highlight, underline, mark or open it. A question about a topic or about what the "
    "document says, without asking to see it, asks no such thing."
)
PASSAGE_SYSTEM = (
    "The user asked to see a passage of their document. From the page text below, pick the "
    "page and one sentence that best answers their request, copied exactly (no ellipsis, no "
    "paraphrase)."
)


def _clip(text: str, limit: int) -> str:
    text = str(text or "").strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", str(text or "").lower())).strip()


def _pages(context: UnifiedContext, material_id: str, request: str) -> list[tuple[int, str]]:
    """The pages the turn read, else the best search hits for the request."""
    from deeptutor.reading import ReadingStore, search_material

    store = ReadingStore()
    binding = context.extension("reading").get("tool_binding")
    read = list((binding or {}).get(READ_LOCATORS_KEY) or []) if isinstance(binding, dict) else []
    locators = read[:MAX_PAGES]
    if not locators:
        result = search_material(store, material_id, request, limit=MAX_PAGES)
        locators = list(dict.fromkeys(hit.locator for hit in result.hits))[:MAX_PAGES]
    pages = []
    for locator in locators:
        try:
            pages.append((locator, _clip(store.unit_text(material_id, locator), PAGE_CHARS)))
        except Exception:
            continue
    return pages


def request_messages(request: str) -> list[dict[str, Any]]:
    """The intent call's whole context: the user's latest message, nothing else."""
    return [
        {"role": "system", "content": REQUEST_SYSTEM},
        {"role": "user", "content": f"Message:\n{_clip(request, REQUEST_CHARS)}"},
    ]


def _passage_messages(
    *, request: str, answer: str, contents: str, pages: list[tuple[int, str]], unit: str
) -> list[dict[str, Any]]:
    page_text = "\n\n".join(f"--- {unit} {n} ---\n{text}" for n, text in pages) or "(none)"
    user = (
        f"User's request:\n{_clip(request, REQUEST_CHARS)}\n\n"
        f"Assistant's answer:\n{_clip(answer, ANSWER_CHARS)}\n\n"
        f"Document contents:\n{contents or '(not available)'}\n\n"
        f"Page text:\n{page_text}"
    )
    return [{"role": "system", "content": PASSAGE_SYSTEM}, {"role": "user", "content": user}]


def requested_action(request: str, args: dict[str, Any] | None) -> str:
    """The action the intent call chose, or "none" when its evidence is not in the message."""
    action = str((args or {}).get("action") or "none")
    words = _norm((args or {}).get("request_words") or "")
    if action not in ACTIONS or not words or words not in _norm(request):
        return "none"
    return action


def _verify(material_id: str, locator: int, quote: str) -> tuple[bool, str]:
    from deeptutor.reading import ReadingStore, verify_quote

    if not quote.strip() or locator < 1:
        return False, "A page and a verbatim quote are required."
    check = verify_quote(ReadingStore(), material_id, locator, quote)
    if check.verified:
        return True, ""
    return False, (
        f"That quote does not appear verbatim on page {locator}. Copy one sentence exactly "
        "as it is written in the page text above."
    )


async def follow_through(
    context: UnifiedContext,
    *,
    material_id: str,
    answer: str,
    contents: str,
    call_function: CallFunction,
    dispatch_tool: DispatchTool,
    intent: Any = NOT_COMPUTED,
) -> dict[str, Any]:
    """Run the intent call and, when warranted, the passage call and the real tool.

    ``intent`` is the intent call's reply when it already ran while the loop
    was answering; ``None`` is a real reply there (no function call came back),
    so only ``NOT_COMPUTED`` makes the call here.
    """
    from deeptutor.reading import ReadingStore

    request = str(context.user_message or "")
    if intent is NOT_COMPUTED:
        intent = await call_function(request_messages(request), REQUEST_SCHEMA)
    context.extension("reading")[INTENT_REPLY_KEY] = intent
    action = requested_action(request, intent)
    if action == "none":
        return {"action": "none", "attempts": 0}

    unit = (await asyncio.to_thread(ReadingStore().manifest, material_id)).unit
    pages = await asyncio.to_thread(_pages, context, material_id, request)
    messages = _passage_messages(
        request=request, answer=answer, contents=contents, pages=pages, unit=unit
    )
    for attempt in range(2):
        args = await call_function(messages, PASSAGE_SCHEMA) or {}
        locator = int(args.get("locator") or 0)
        quote = str(args.get("quote") or "").strip()
        ok, problem = await asyncio.to_thread(_verify, material_id, locator, quote)
        if ok:
            tool_args: dict[str, Any] = {"locator": locator, "quote": quote, ORIGIN_KWARG: ORIGIN}
            if action == "underline":
                tool_args["emphasis"] = "underline"
            presentation = str(args.get("presentation") or "")
            if presentation:
                tool_args["presentation"] = presentation
            tool = "reader_annotate" if action == "annotate" else "reader_goto"
            metadata = await dispatch_tool(tool, tool_args)
            return {
                "action": action,
                "attempts": attempt + 1,
                "verified": bool(metadata.get("verified")),
                "locator": metadata.get("locator"),
            }
        messages = [
            *messages,
            {"role": "assistant", "content": f"page {locator}: {quote!r}"},
            {"role": "user", "content": problem},
        ]
    return {"action": "unverified", "requested": action, "attempts": 2}


__all__ = [
    "INTENT_REPLY_KEY",
    "NOT_COMPUTED",
    "ORIGIN",
    "PASSAGE_SCHEMA",
    "REQUEST_SCHEMA",
    "follow_through",
    "request_messages",
    "requested_action",
]
