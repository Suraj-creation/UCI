"""Deterministic model fixture for browser end-to-end tests (spec/egm/design_draft.md TP14).

Enabled only when ``DEEPTUTOR_TURN_E2E_FIXTURE`` is exactly ``"1"`` — the same
switch ``web/tests/e2e`` checks. When enabled, ``build_openai_client`` returns
:class:`ScriptedClient` instead of a provider client, so every chat turn
(main chat and Selection Tutor threads alike) streams a fixed script with fixed
chunking and delays. Everything else — WebSocket, turn service, executor,
store — runs for real.

Safety: the fixture refuses to run unless ``DEEPTUTOR_HOME`` points inside the
system temp directory, and the server entry points refuse a non-loopback bind
while it is enabled (:func:`refuse_unsafe_bind`).

A script is chosen by a ``[[e2e:<name>]]`` marker in the latest user message;
a learning-action turn gets its action's script (found from the instruction
in the system context); other messages without a marker (for example typed
Selection Tutor questions) get the ``default`` script.

Reader scripts (``[[e2e:reader-<name>]]``, :data:`READER_SCRIPTS`) drive the
living-document harness: the first main-loop completion of the turn (streamed,
``tool_choice="auto"``, the reader tool offered) streams one fixed reader tool
call, and the round after its tool result streams the final text. Side calls
(a ``tool_choice`` pinned to one function, or no tools) keep the plain text
reply, so they never return a verdict.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace
from typing import Any

ENV_VAR = "DEEPTUTOR_TURN_E2E_FIXTURE"
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_MARKER = re.compile(r"\[\[e2e:([a-z0-9-]+)\]\]")

_LESSON = (
    "**1. What recursion is**\n\n"
    "Recursion is when a function solves a problem by calling itself on a smaller "
    "version of the same problem.\n\n"
    "**2. The base case**\n\n"
    "Every recursive function needs a base case: an input small enough to answer "
    "directly, so the calls stop.\n\n"
    "**3. The recursive step**\n\n"
    "The recursive step reduces the input and combines the result. For factorial:\n\n"
    "$$\nn! = n \\cdot (n-1)!\n$$\n\n"
    "Next: how the call stack keeps track of each pending call."
)

_CONTINUE = (
    "**4. The call stack**\n\n"
    "Each pending call waits on the call stack until the call it made returns.\n\n"
    "Next: tail recursion."
)
# The fixture's Continue reply says whether the model saw the exploration
# summary, so an e2e journey can check that wiring without a real model.
_SUMMARY_SEEN = "The fixture saw the exploration summary."
CONTINUE_TEXT = "Continue the lesson."
# The ``receipt-line`` reply says whether the system context carries a
# next-turn receipt line, so the harness can check criteria 6 and 7 (no line
# without a DOM; one line after a hidden, never-seen mark) without a model.
# The phrase is the one ``capabilities/reading/receipt_lines.py`` writes
# (``SEEN_PHRASE``); a test keeps the two equal.
RECEIPT_LINE_PHRASE = "from your last answer was not seen"
_RECEIPT_SEEN = "The fixture saw a receipt line."
_RECEIPT_UNSEEN = "The fixture saw no receipt line."
# The ``ask-echo`` reply says whether the turn carried the reader's selection
# as untrusted source text (``pre_loop_seed`` wraps it in this tag), and echoes
# its first words, so "Ask about this" can be checked end to end without a model.
SELECTION_TAG = re.compile(r'<selection trust="untrusted">(.*?)</selection>', re.S)
_SELECTION_UNSEEN = "The fixture saw no selection."
# The ``sources-echo`` reply reads only what the model is given (system messages and
# the latest user message), never the turn's metadata. A source card is
# ``dK · «title» · …``; the excluded line is any system line that says "excluded"
# and names ``dK «title»`` tokens. The open document is the one the "Open document"
# facts name, and it counts as open only when this turn's seed reports a viewport.
_SOURCE_TOKEN = re.compile(r'^(d[1-9]\d*)(?::\s*("(?:[^"\\]|\\.)*"))?$')
_SOURCE_CARD = re.compile(r'^(d[1-9]\d*):\s*("(?:[^"\\]|\\.)*") — ')
_SOURCE_DEFAULT = re.compile(r"\b(d[1-9]\d*) is the default document\.")
_OPEN_DOCUMENT = re.compile(r"### Open document\s+(.+?) \(\d+ [^,()]+, \d+ chars")
_VIEWPORT_LINE = re.compile(r"The reader is currently showing locator (\d+)\.")

# name -> (text, delay between chunks in seconds)
SCRIPTS: dict[str, tuple[str, float]] = {
    "lesson-recursion": (_LESSON, 0.05),
    "direct": ("2 + 2 = 4.", 0.02),
    # Long enough (~20 s) for cancel and select-while-streaming journeys.
    "slow": (" ".join(f"Sentence {i} of a long fixture answer." for i in range(1, 81)), 0.25),
    "default": ("This is the fixture reply about the selected passage.", 0.02),
    "lesson-continue": (_CONTINUE, 0.02),
    "receipt-line": (_RECEIPT_UNSEEN, 0.02),
    "ask-echo": (_SELECTION_UNSEEN, 0.02),
    "sources-echo": ("sources: none; excluded: none; default: none; open: none", 0.02),
    # Learning actions (Slice 2): chosen by the instruction the server adds to
    # the tutor's system context, so a journey proves that instruction reached
    # the model rather than only the label the learner sees.
    "action-analogy": (
        "Analogy: recursion is like two mirrors facing each other, each showing a smaller "
        "copy of the same picture. Where it stops matching: a recursive function stops at "
        "its base case, and the mirrors never do.",
        0.03,
    ),
    "action-example": (
        "Example: factorial(3) calls factorial(2), which calls factorial(1), the base case "
        "that answers directly. Each call solves a smaller version of the same problem.",
        0.03,
    ),
}
_ACTION_INSTRUCTION = re.compile(r"Begin with '(Analogy|Example):'")

_CHUNK_CHARS = 40

# The fixture PDF's sentences (scripts/make_living_document_fixture.py).
_EPISODIC = (
    "Episodic memory is the memory of personally experienced events, tied to a "
    "particular time and place."
)
_SEMANTIC = (
    "Semantic memory is general knowledge about the world that is not tied to the "
    "occasion on which it was learned."
)
# The whole page-2 paragraph (five lines): a tall passage on the peek card.
_EPISODIC_PARAGRAPH = (
    "Episodic memory is the memory of personally experienced events, tied to a "
    "particular time and place. When you remember your last birthday dinner, including "
    "where you sat and what was said, you are drawing on episodic memory. Episodic "
    "memories are encoded together with their context, which is why returning to a place "
    "can bring an event back to mind."
)

# The second source, ``probability_notes.pdf`` (``PROBABILITY_PAGES`` in the same
# generator): a statement on its page 3, which the memory textbook does not have.
_BAYES = (
    "Bayes theorem reverses a conditional probability: it expresses the probability of a "
    "cause given an observed effect in terms of the probability of the effect given the "
    "cause."
)

# The long synthetic document (web/tests/e2e/fixtures/living-document-pdfs.py
# writes ``memory_textbook_long.pdf`` from these): a target deep in it, one
# sentence that runs from the last line of one page onto the first line of the
# next, and a paragraph taller than the peek card's window.
LONG_PAGES = 32
LONG_DEEP_PAGE = 25
LONG_DEEP = (
    "The deep target sentence on page twenty-five says that sleep consolidates a memory trace."
)
LONG_CROSS_PAGE = 27
LONG_CROSS_HEAD = (
    "A sentence that crosses the page break starts on the last line of page twenty-seven"
)
LONG_CROSS_TAIL = "and ends on the first line of page twenty-eight with a full stop."
LONG_TALL_PAGE = 30
LONG_TALL_LINES = tuple(
    f"Tall paragraph line {i} of page thirty keeps going so the passage outgrows the card."
    for i in range(1, 25)
)

# name -> (tool, arguments, final text after the tool result). Reader tool
# calls are only made in the main loop; see ``reader_reply``.
READER_SCRIPTS: dict[str, tuple[str, dict[str, Any], str]] = {
    "reader-peek": (
        "reader_goto",
        {"locator": 2, "quote": _EPISODIC, "presentation": "peek"},
        "I marked it on page 2.",
    ),
    "reader-panel": (
        "reader_goto",
        {"locator": 2, "quote": _EPISODIC, "presentation": "focused"},
        "I marked it on page 2.",
    ),
    "reader-wide": (
        "reader_goto",
        {"locator": 2, "quote": _EPISODIC, "presentation": "workspace"},
        "I marked it on page 2.",
    ),
    "reader-page3": (
        "reader_goto",
        {"locator": 3, "quote": _SEMANTIC, "presentation": "focused"},
        "I marked it on page 3.",
    ),
    "reader-wide3": (
        "reader_goto",
        {"locator": 3, "quote": _SEMANTIC, "presentation": "workspace"},
        "I marked it on page 3.",
    ),
    "reader-page3-peek": (
        "reader_goto",
        {"locator": 3, "quote": _SEMANTIC, "presentation": "peek"},
        "I marked it on page 3.",
    ),
    "reader-heading": (
        "reader_goto",
        {"locator": 2, "quote": "4.1 Episodic Memory", "presentation": "peek"},
        "I marked the heading on page 2.",
    ),
    "reader-bare": ("reader_goto", {"locator": 2}, "Page 2 is about episodic memory."),
    "reader-open-page3": (
        "reader_goto",
        {"locator": 3, "presentation": "focused"},
        "I requested page 3.",
    ),
    "reader-present-focused": (
        "reader_present",
        {"state": "focused"},
        "I opened the document beside the chat.",
    ),
    "reader-paragraph": (
        "reader_goto",
        {"locator": 2, "quote": _EPISODIC_PARAGRAPH, "presentation": "peek"},
        "I marked the paragraph on page 2.",
    ),
    "reader-deep": (
        "reader_goto",
        {"locator": LONG_DEEP_PAGE, "quote": LONG_DEEP, "presentation": "focused"},
        "I marked it on page 25.",
    ),
    "reader-cross-page": (
        "reader_goto",
        {
            "locator": LONG_CROSS_PAGE,
            "quote": f"{LONG_CROSS_HEAD} {LONG_CROSS_TAIL}",
            "presentation": "peek",
        },
        "I marked the sentence across pages 27 and 28.",
    ),
    "reader-tall": (
        "reader_goto",
        {"locator": LONG_TALL_PAGE, "quote": " ".join(LONG_TALL_LINES), "presentation": "peek"},
        "I marked the tall paragraph on page 30.",
    ),
}
# Source scripts (sources milestone). The call names its document, as the agent does
# in a multi-source turn: d1 is the memory textbook (attached first), d2 the
# probability notes (attached second). Each final text cites its source as ``[dK p.N]``.
_D1_FINAL = "I marked the definition of episodic memory in the first document [d1 p.2]."
_D2_FINAL = "I marked the statement of Bayes theorem in the second document [d2 p.3]."
# The same sentence with the single-source citation: what today's chat links (the
# harness clicks it on unchanged code, where ``[d2 p.3]`` is plain text).
_D2_BARE = "I marked the statement of Bayes theorem in the second document [p.3]."
for _name, _document, _locator, _quote, _presentation, _final in (
    ("reader-d1-panel", "d1", 2, _EPISODIC, "focused", _D1_FINAL),
    ("reader-d1-peek", "d1", 2, _EPISODIC, "peek", _D1_FINAL),
    ("reader-d2-panel", "d2", 3, _BAYES, "focused", _D2_FINAL),
    ("reader-d2-peek", "d2", 3, _BAYES, "peek", _D2_FINAL),
    ("reader-d2-bare", "d2", 3, _BAYES, "peek", _D2_BARE),
):
    READER_SCRIPTS[_name] = (
        "reader_goto",
        {
            "document": _document,
            "locator": _locator,
            "quote": _quote,
            "presentation": _presentation,
        },
        _final,
    )
READER_SCRIPTS["reader-compare"] = (
    "reader_compare",
    {
        "a": {"document": "d1", "locator": 2, "quote": _EPISODIC},
        "b": {"document": "d2", "locator": 3, "quote": _BAYES},
        "relationship": "different_scope",
        "rationale": "The first passage defines a type of memory. The second describes a rule of probability.",
        "limitations": "These passages do not establish a connection between the two concepts.",
        "confidence": "high",
    },
    "Episodic memory describes experienced events [d1 p.2]. Bayes theorem reverses a conditional probability [d2 p.3].",
)
# The same call as ``reader-panel``, streamed after a pause: tells a race with
# the page settling (a new chat's first turn) from a deterministic drop.
READER_SCRIPTS["reader-panel-slow"] = READER_SCRIPTS["reader-panel"]
# The same call as ``reader-peek``, after a pause: the harness scrolls the chat
# up meanwhile, so the card paints below the fold (a ``drawn`` peek receipt).
READER_SCRIPTS["reader-peek-slow"] = READER_SCRIPTS["reader-peek"]
READER_DELAYS: dict[str, float] = {"reader-panel-slow": 4.0, "reader-peek-slow": 4.0}


def is_enabled() -> bool:
    return os.getenv(ENV_VAR) == "1"


def require_safe_environment() -> None:
    """Refuse to run outside a throwaway data home."""
    home = os.getenv("DEEPTUTOR_HOME")
    if not home:
        raise RuntimeError(
            f"{ENV_VAR}=1 requires DEEPTUTOR_HOME to point at a temporary directory."
        )
    resolved = Path(home).resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    if temp_root not in (resolved, *resolved.parents):
        raise RuntimeError(f"{ENV_VAR}=1 refused: DEEPTUTOR_HOME must be inside {temp_root}.")


def refuse_unsafe_bind(host: str) -> None:
    """Called by server entry points: the fixture never serves beyond loopback."""
    if is_enabled() and str(host).strip().lower() not in _LOOPBACK_HOSTS:
        raise SystemExit(f"{ENV_VAR}=1 refuses to bind {host!r}; use --host 127.0.0.1.")


def _latest_user_text(messages: list[dict[str, Any]]) -> str:
    for message in reversed(messages or []):
        if message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return " ".join(
                str(part.get("text") or "") for part in content if isinstance(part, dict)
            )
    return ""


def select_script(messages: list[dict[str, Any]]) -> str:
    latest = _latest_user_text(messages)
    if latest.strip() == CONTINUE_TEXT:
        return "lesson-continue"
    for message in messages or []:
        if message.get("role") == "system":
            action = _ACTION_INSTRUCTION.search(str(message.get("content") or ""))
            if action:
                return f"action-{action.group(1).lower()}"
    match = _MARKER.search(latest)
    name = match.group(1) if match else "default"
    return name if name in SCRIPTS else "default"


def _tool_result_since_last_user(messages: list[dict[str, Any]]) -> bool:
    """Whether this turn's tool already ran: a tool message after the latest user message."""
    for message in reversed(messages or []):
        role = message.get("role")
        if role == "tool":
            return True
        if role == "user":
            return False
    return False


def reader_reply(kwargs: dict[str, Any]) -> tuple[str, Any] | None:
    """The reader script's reply for a main-loop completion, or None.

    Returns ``("tool", (name, arguments, delay_seconds))`` for the first round and
    ``("text", final)`` after the tool result. Side calls (not streamed, no
    tools, or a ``tool_choice`` pinned to one function) get None, as does any
    message without a reader marker.
    """
    messages = kwargs.get("messages") or []
    match = _MARKER.search(_latest_user_text(messages))
    script = READER_SCRIPTS.get(match.group(1)) if match else None
    if script is None:
        return None
    if not kwargs.get("stream") or not kwargs.get("tools"):
        return None
    if isinstance(kwargs.get("tool_choice"), dict):
        return None
    tool, arguments, final = script
    if _tool_result_since_last_user(messages):
        return ("text", final)
    delay = READER_DELAYS.get(match.group(1), 0.0)
    offered = {
        str((schema.get("function") or {}).get("name") or "")
        for schema in kwargs.get("tools") or []
        if isinstance(schema, dict)
    }
    if tool not in offered:
        # Said in the answer, so a harness run shows why no card came.
        return ("text", f"[fixture] {tool} was not offered on this turn.")
    return ("tool", (tool, arguments, delay))


def _chunk(
    content: str | None = None, finish_reason: str | None = None, usage: Any = None
) -> SimpleNamespace:
    choices = []
    if content is not None or finish_reason is not None:
        choices = [
            SimpleNamespace(
                delta=SimpleNamespace(content=content, tool_calls=None),
                finish_reason=finish_reason,
                provider_specific_fields=None,
            )
        ]
    return SimpleNamespace(choices=choices, usage=usage)


class _ScriptStream:
    def __init__(self, text: str, delay: float) -> None:
        self._pieces = [text[i : i + _CHUNK_CHARS] for i in range(0, len(text), _CHUNK_CHARS)] or [
            ""
        ]
        self._delay = delay
        self._usage = SimpleNamespace(
            prompt_tokens=100,
            completion_tokens=max(1, len(text) // 4),
            total_tokens=100 + max(1, len(text) // 4),
        )

    def __aiter__(self):
        return self._gen()

    async def _gen(self):
        last = len(self._pieces) - 1
        for i, piece in enumerate(self._pieces):
            await asyncio.sleep(self._delay)
            yield _chunk(piece, "stop" if i == last else None)
        yield _chunk(usage=self._usage)

    async def close(self) -> None:
        return None


class _ToolCallStream:
    """One streamed tool call in the shape ``ToolCallAccumulator`` folds."""

    def __init__(
        self, call_id: str, name: str, arguments: dict[str, Any], delay: float = 0.0
    ) -> None:
        self._delay = delay
        self._call_id = call_id
        self._name = name
        self._arguments = json.dumps(arguments)
        self._usage = SimpleNamespace(prompt_tokens=100, completion_tokens=20, total_tokens=120)

    def __aiter__(self):
        return self._gen()

    async def _gen(self):
        await asyncio.sleep(0.02 + self._delay)
        call = SimpleNamespace(
            index=0,
            id=self._call_id,
            function=SimpleNamespace(name=self._name, arguments=self._arguments),
        )
        yield SimpleNamespace(
            choices=[
                SimpleNamespace(
                    delta=SimpleNamespace(content=None, tool_calls=[call]),
                    finish_reason="tool_calls",
                    provider_specific_fields=None,
                )
            ],
            usage=None,
        )
        yield _chunk(usage=self._usage)

    async def close(self) -> None:
        return None


class _Completions:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def create(self, **kwargs: Any) -> Any:
        reader = reader_reply(kwargs)
        if reader is not None:
            kind, value = reader
            self.calls.append(f"reader:{kind}")
            if kind == "text":
                return _ScriptStream(value, 0.02)
            tool, arguments, delay = value
            # Unique within a session, and the same on every run.
            call_id = f"call_e2e_{len(kwargs.get('messages') or [])}"
            return _ToolCallStream(call_id, tool, arguments, delay)
        name = select_script(kwargs.get("messages") or [])
        self.calls.append(name)
        text, delay = SCRIPTS[name]
        if name == "lesson-continue" and any(
            "[Exploration since the last stretch]" in str(m.get("content") or "")
            for m in kwargs.get("messages") or []
            if m.get("role") == "system"
        ):
            text = text.replace("\n\nNext:", f"\n\n{_SUMMARY_SEEN}\n\nNext:")
        if name == "receipt-line" and any(
            RECEIPT_LINE_PHRASE in str(m.get("content") or "")
            for m in kwargs.get("messages") or []
            if m.get("role") == "system"
        ):
            text = _RECEIPT_SEEN
        if name == "ask-echo":
            text = selection_echo(kwargs.get("messages") or [])
        if name == "sources-echo":
            text = sources_echo(kwargs.get("messages") or [])
        if kwargs.get("stream"):
            return _ScriptStream(text, delay)
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=text, tool_calls=None), finish_reason="stop"
                )
            ],
            usage=None,
        )


def selection_echo(messages: list[dict[str, Any]]) -> str:
    """The ``ask-echo`` reply: this turn's selection's first words, or that there was none.

    Only the latest user message is read: ``pre_loop_seed`` puts this turn's
    selection there, while earlier turns' seeded selections come back as
    replayed history and must not count as sent again.
    """
    latest = next((m for m in reversed(messages or []) if m.get("role") == "user"), None)
    for message in [latest] if latest is not None else []:
        content = message.get("content")
        if isinstance(content, list):
            content = " ".join(
                str(part.get("text") or "") for part in content if isinstance(part, dict)
            )
        found = SELECTION_TAG.search(str(content or ""))
        if found:
            words = " ".join(found.group(1).split())[:60]
            return f"The fixture saw the selection: {words}"
    return _SELECTION_UNSEEN


def sources_echo(messages: list[dict[str, Any]]) -> str:
    """The ``sources-echo`` reply: what this turn's context names about its sources.

    ``sources: d1=<title>,d2=<title>; excluded: <handles>; default: <handle>;
    open: <file>@<locator>; document: <file>``, each ``none`` when absent. Only the
    messages the model is given are read (the turn's metadata is not reachable
    from here, and this module imports nothing else of the app):
    - ``sources`` and ``excluded`` come from the source cards and excluded
      notice in the system briefing. A single-source turn without a roster has
      no source cards.
    - ``document`` is the title of the default card or the "Open document" facts.
    - ``open`` is that file with the viewport locator, when the latest user message
      carries one: the reader seed (``pre_loop_seed``) writes it only when the
      client sent a document and a page with the turn. Earlier turns' seeds come
      back as replayed history and do not count.
    A user's own words never count for the system part.
    """
    system = "\n".join(
        str(m.get("content") or "") for m in messages or [] if m.get("role") == "system"
    )
    cards: dict[str, str] = {}
    excluded: set[str] = set()
    in_exclusions = False
    for line in system.splitlines():
        if line.startswith("Excluded by the learner for this turn."):
            in_exclusions = True
            continue
        token = _SOURCE_TOKEN.fullmatch(line) if in_exclusions else None
        if token:
            excluded.add(token[1])
            continue
        in_exclusions = False
        card = _SOURCE_CARD.match(line)
        if card:
            cards.setdefault(card[1], json.loads(card[2]))
    opened = _OPEN_DOCUMENT.search(system)
    preferred = _SOURCE_DEFAULT.search(system)
    default = preferred[1] if preferred else ""
    document = cards.get(default, "") or (opened[1].strip() if opened else "")
    latest = next((m for m in reversed(messages or []) if m.get("role") == "user"), None)
    content = (latest or {}).get("content")
    if isinstance(content, list):
        content = " ".join(
            str(part.get("text") or "") for part in content if isinstance(part, dict)
        )
    viewport = _VIEWPORT_LINE.search(str(content or ""))

    def number(handle: str) -> int:
        return int(handle[1:])

    return (
        "sources: "
        + (",".join(f"{h}={cards[h]}" for h in sorted(cards, key=number)) or "none")
        + "; excluded: "
        + (",".join(sorted(excluded, key=number)) or "none")
        + f"; default: {default or 'none'}; open: "
        + (f"{document}@{viewport.group(1)}" if viewport and document else "none")
        + f"; document: {document or 'none'}"
    )


class ScriptedClient:
    """Stands in for the OpenAI-compatible client the agent loop uses."""

    def __init__(self) -> None:
        # A plain mutable attribute: instrumentation may reassign ``create``.
        self.chat = SimpleNamespace(completions=_Completions())

    async def close(self) -> None:
        return None


def build_client() -> ScriptedClient:
    require_safe_environment()
    return ScriptedClient()
