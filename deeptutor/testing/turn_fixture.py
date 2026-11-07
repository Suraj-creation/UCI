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
"""

from __future__ import annotations

import asyncio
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

# name -> (text, delay between chunks in seconds)
SCRIPTS: dict[str, tuple[str, float]] = {
    "lesson-recursion": (_LESSON, 0.05),
    "direct": ("2 + 2 = 4.", 0.02),
    # Long enough (~20 s) for cancel and select-while-streaming journeys.
    "slow": (" ".join(f"Sentence {i} of a long fixture answer." for i in range(1, 81)), 0.25),
    "default": ("This is the fixture reply about the selected passage.", 0.02),
    "lesson-continue": (_CONTINUE, 0.02),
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


class _Completions:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def create(self, **kwargs: Any) -> Any:
        name = select_script(kwargs.get("messages") or [])
        self.calls.append(name)
        text, delay = SCRIPTS[name]
        if name == "lesson-continue" and any(
            "[Exploration since the last stretch]" in str(m.get("content") or "")
            for m in kwargs.get("messages") or []
            if m.get("role") == "system"
        ):
            text = text.replace("\n\nNext:", f"\n\n{_SUMMARY_SEEN}\n\nNext:")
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
