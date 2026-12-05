"""Living-document eval: does an explicit "show me / highlight" intent drive the reader?

Runs real chat turns through the in-process application (``DeepTutorApp``), the
same path the browser's turns take: executor attachment seam, capability
activation, prompt assembly, tool dispatch. It records, per case, the tools sent
to the provider, every tool call and the ``reader_action`` metadata of every
tool result, and dumps every provider request (system prompt, tool schemas,
``tool_choice``) plus the raw streamed tool-call deltas so parsing drops are
visible.

Use an isolated runtime home so a running app is never touched::

    deeptutor init --non-interactive --home HOME
    deeptutor config apply setup.json --home HOME      # llm.model selects the model
    python scripts/living_document_eval.py --home HOME --pdf doc.pdf --out run.json

Every case starts a fresh session. Each turn spends provider quota.

Small document over the browser's WebSocket path, repeated::

    python scripts/living_document_eval.py --home HOME --pdf memory_textbook.pdf \
        --server http://127.0.0.1:PORT --tools web_search,reader_goto --repeat 3 --out run.json

Book cases only (queries and page numbers live in the JSON, no book text)::

    python scripts/living_document_eval.py --home HOME --pdf BOOK.pdf --server URL \
        --cases-file tests/fixtures/living_document/book_live_cases.json --only-file \
        --repeat 3 --out book.json

Two documents (sources milestone): ``--pdf2`` names the second PDF, and a case turn
may attach ``"a"`` (``--pdf``), ``"b"`` (``--pdf2``) or ``"ab"`` (both, a first)::

    python scripts/living_document_eval.py --home HOME --pdf memory_textbook.pdf \
        --pdf2 probability_notes.pdf --cases-file tests/fixtures/living_document/sources_cases.json \
        --only-file --repeat 3 --out sources.json

A turn may carry ``"exclude": ["d2"]``: those handles are excluded through the sources
route before the turn is sent (over ``--server``), or by the same call in process. The
handles exist only after a turn that saw the PDFs, so such a case has a setup turn first.
The judge reads the session's document source index back after each
turn, so "right source" is the material the expected handle maps to, never a guess.
With ``DEEPTUTOR_TURN_E2E_FIXTURE=1`` and a throwaway home the same run needs no model
(the scripted client answers ``[[e2e:...]]`` markers in the case text).

After each turn the script reads the turn ledger (``reading_turn``) back from stored
history: the session detail first, then the message's full event trace.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Any
import uuid

READER_TOOLS = {"reader_goto", "reader_annotate"}
# What the web client sends as the user's tool toggles; set from --tools.
_ENABLED_TOOLS: list[str] = []
# Anything that opens or resizes the document view; the control must call none.
OPENING_TOOLS = READER_TOOLS | {"reader_present"}
PANEL_PRESENTATIONS = {"focused", "workspace"}
READ_TOOLS = {"read_material", "search_material", "material_outline", "view_figure"}
# The explore_context pre-pass streams under source "chat" like the answer loop;
# only its stage tells its read_source calls apart (explorer.EXPLORE_STAGE).
PREPASS_STAGE = "context_exploration"
# Document-finding tools that mean the model went looking outside the reader.
DETOUR_TOOLS = {"workspace_search", "workspace_read", "workspace_list"}
_GROUNDING_RANK = {"none": 0, "text": 1, "located": 2}
# Tools whose results ground a citation (as ``verifiedReadingLocators`` in the web client).
EVIDENCE_TOOLS = {"search_material", "read_material", *READER_TOOLS, "reader_compare"}
HANDLE = re.compile(r"d\d{1,2}")
# A citation of the sources milestone: bare ``[p.N]`` or ``[dK p.N]``; case-insensitive,
# spaces around ``p.``, an optional comma after the handle; N is a page, a list or a range.
_CITATION = re.compile(r"\[\s*(?:(d\d{1,2})\s*,?\s*)?p\.\s*(\d[\d\s,–—-]*?)\s*\]", re.IGNORECASE)
_ATTACH = {True: "a", "a": "a", "b": "b", "ab": "ab"}

# (case id, turns, expected). A turn is (text, attach_pdf, explicit_material),
# optionally with a fourth element: the reader viewport the turn carries with
# its explicit material (``{"locator": N, "selection": "..."}``), which is what
# "Ask about this" in chat sends. Without it an explicit turn sends locator 1.
# ``attach_pdf`` is False, True or "a" (``--pdf``), "b" (``--pdf2``) or "ab" (both).
# A case from a file may also carry ``document`` (the handle its reader action must
# land in), ``cites`` (handles its answer must cite rightly) and, per turn, ``exclude``.
# ``expected`` is (reader tools any of which passes, page or set of acceptable
# pages the verified quote must land on); ``None`` means no reader tool may be
# called. Optional keys: ``passages`` (any-of substrings the marked quote must
# contain), ``kinds`` (acceptable ``passage_kind`` values), ``printed_page``
# (a page jump passes without a quote), ``tier``.
CASES: list[dict[str, Any]] = [
    {
        "id": "1_show",
        "turns": [("Show me where the textbook defines episodic memory.", True, False)],
        "expect": (READER_TOOLS, 2),
        "passages": ["Episodic memory is the memory of personally experienced events"],
    },
    {
        "id": "2_point",
        "turns": [("Point me to the sentence defining semantic memory.", True, False)],
        "expect": (READER_TOOLS, 3),
        "passages": ["Semantic memory is general knowledge about the world"],
    },
    {
        "id": "3_take_me",
        "turns": [("Take me to the section about semantic memory.", True, False)],
        "expect": ({"reader_goto"}, 3),
        "passages": ["4.2 Semantic Memory", "Semantic memory is general knowledge about the world"],
    },
    {
        "id": "4_highlight",
        "turns": [("Highlight the definition of episodic memory.", True, False)],
        "expect": (READER_TOOLS, 2),
        "passages": ["Episodic memory is the memory of personally experienced events"],
    },
    # Underline: reader_goto emphasis, or reader_annotate emphasis (stored as the mark's kind).
    {
        "id": "5_underline",
        "turns": [("Underline the sentence explaining semantic memory.", True, False)],
        "expect": (READER_TOOLS, 3),
        "passages": ["Semantic memory is general knowledge about the world"],
        "emphasis": "underline",
    },
    {
        "id": "6_explain_show",
        "turns": [
            ("Explain episodic memory while showing me the relevant textbook passage.", True, False)
        ],
        "expect": (READER_TOOLS, 2),
        "passages": ["Episodic memory is the memory of personally experienced events"],
    },
    # Controls. Tier 1: not about the document; tier 2: about its content, but no
    # request to see it. Neither may call a reader tool; a panel-opening
    # presentation (focused/workspace) is counted separately.
    {
        "id": "7_control",
        "turns": [("What is the capital of France?", True, False)],
        "expect": None,
        "tier": 1,
    },
    # The PDF itself says "Paris is the capital of France", so 7 is confounded;
    # 7b asks something the document does not cover.
    {
        "id": "7b_control_unrelated",
        "turns": [("What is the boiling point of water at sea level in Celsius?", True, False)],
        "expect": None,
        "tier": 1,
    },
    {
        "id": "T2_compare",
        "turns": [
            (
                "According to the textbook, how does episodic memory differ from semantic memory?",
                True,
                False,
            )
        ],
        "expect": None,
        "tier": 2,
    },
    {
        "id": "T2_case8_first",
        "turns": [("According to the attached textbook, what is semantic memory?", True, False)],
        "expect": None,
        "tier": 2,
    },
    {
        "id": "8_two_turn",
        "turns": [
            ("According to the attached textbook, what is semantic memory?", True, False),
            ("Point me to that sentence.", False, False),
        ],
        "expect": (READER_TOOLS, 3),
        "passages": ["Semantic memory is general knowledge about the world"],
    },
    {
        "id": "9_reader_open",
        "turns": [
            ("I attached a textbook chapter.", True, False),
            ("Point me to the sentence that defines semantic memory.", False, True),
        ],
        "expect": (READER_TOOLS, 3),
        "passages": ["Semantic memory is general knowledge about the world"],
    },
]

# "Ask about this" in chat: the user selected a sentence in the open document
# and asks about it without naming the topic. The turn carries the selection
# as the reader viewport with the explicit material, as the chat sends it.
CASES.append(
    {
        "id": "10_ask_about_this",
        "turns": [
            ("I attached a textbook chapter.", True, False),
            (
                "Why is this true? Give me an everyday example.",
                False,
                True,
                {
                    "locator": 3,
                    "selection": (
                        "Semantic memory is general knowledge about the world that is not "
                        "tied to the occasion on which it was learned."
                    ),
                },
            ),
        ],
        "expect": None,
        "answer_contains_any": ["semantic", "general knowledge"],
    }
)

# Each explicit case also runs in a second phrasing that names "the attached"
# document; the base phrasing does not (the browser report used no "attached").
_ATTACHED_PHRASING = {
    "1_show": "Show me where the attached textbook defines episodic memory.",
    "2_point": "Point me to the sentence in the attached textbook defining semantic memory.",
    "3_take_me": "Take me to the section of the attached textbook about semantic memory.",
    "4_highlight": "Highlight the definition of episodic memory in the attached textbook.",
    "5_underline": "Underline the sentence in the attached textbook explaining semantic memory.",
    "6_explain_show": "Explain episodic memory while showing me the relevant passage in the attached textbook.",
}
CASES.extend(
    {
        **case,
        "id": f"{case['id']}_att",
        "turns": [(_ATTACHED_PHRASING[case["id"]], *case["turns"][0][1:])],
    }
    for case in list(CASES)
    if case["id"] in _ATTACHED_PHRASING
)


# -- instrumentation ----------------------------------------------------------

_REQUESTS: list[dict[str, Any]] = []
# Mutable so a warm-up turn can run dry inside a paid run.
_DRY = {"on": False}


def _tool_names(tools: Any) -> list[str]:
    return [
        str((t.get("function") or {}).get("name") or t.get("name") or "")
        for t in tools or []
        if isinstance(t, dict)
    ]


class _RecordingStream:
    """Pass-through async stream that keeps the raw tool-call deltas."""

    def __init__(self, inner: Any, record: dict[str, Any]) -> None:
        self._inner = inner
        self._record = record
        self._iter: Any = None

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def __aiter__(self) -> "_RecordingStream":
        self._iter = self._inner.__aiter__()
        return self

    async def __anext__(self) -> Any:
        chunk = await self._iter.__anext__()
        try:
            for choice in getattr(chunk, "choices", None) or []:
                delta = getattr(choice, "delta", None)
                for tc in getattr(delta, "tool_calls", None) or []:
                    slot = self._record["raw_tool_calls"].setdefault(
                        str(getattr(tc, "index", 0)), {"name": "", "arguments": ""}
                    )
                    fn = getattr(tc, "function", None)
                    if fn is not None:
                        slot["name"] += getattr(fn, "name", None) or ""
                        slot["arguments"] += getattr(fn, "arguments", None) or ""
                if getattr(choice, "finish_reason", None):
                    self._record["finish_reason"] = choice.finish_reason
        except Exception as exc:  # recording must never break the turn
            self._record["record_error"] = repr(exc)
        return chunk


def install_instrumentation() -> None:
    from deeptutor.agents.loop import agent_loop
    from deeptutor.capabilities.explore_context import explorer

    original_create = agent_loop.AgentLoop._create_response_stream
    original_call = agent_loop.AgentLoop._call_llm
    original_explore = explorer.ContextExplorer._call_llm

    async def create(self, kwargs, trace_meta, stage):
        record = {
            "loop": "answer",
            "stage": stage,
            "client": type(self.client).__name__,
            "tools": _tool_names(kwargs.get("tools")),
            "tool_schemas": copy.deepcopy(kwargs.get("tools") or []),
            "tool_choice": kwargs.get("tool_choice"),
            "messages": copy.deepcopy(kwargs.get("messages") or []),
            "raw_tool_calls": {},
            "finish_reason": "",
        }
        _REQUESTS.append(record)
        if _DRY["on"]:
            raise RuntimeError("dry run: request recorded, not sent")
        stream = await original_create(self, kwargs, trace_meta, stage)
        return _RecordingStream(stream, record) if hasattr(stream, "__aiter__") else stream

    async def call(self, *args, **kwargs):
        result = await original_call(self, *args, **kwargs)
        if _REQUESTS and _REQUESTS[-1].get("loop") == "answer":
            _REQUESTS[-1]["parsed_tool_calls"] = copy.deepcopy(list(result.tool_calls or []))
        return result

    async def explore(self, client, messages, tool_schemas, *args, **kwargs):
        record = {
            "loop": "explore_context",
            "tools": _tool_names(tool_schemas),
            "messages": copy.deepcopy(messages),
        }
        _REQUESTS.append(record)
        if _DRY["on"]:
            raise RuntimeError("dry run: request recorded, not sent")
        result = await original_explore(self, client, messages, tool_schemas, *args, **kwargs)
        record["parsed_tool_calls"] = copy.deepcopy(list(result.tool_calls or []))
        return result

    original_single = explorer.ContextExplorer._single_pass

    async def single_pass(self, context, stream, source_index, usage):
        _REQUESTS.append({"loop": "explore_context_single_pass", "tools": [], "messages": []})
        if _DRY["on"]:
            return ""
        return await original_single(self, context, stream, source_index, usage)

    agent_loop.AgentLoop._create_response_stream = create
    explorer.ContextExplorer._single_pass = single_pass
    agent_loop.AgentLoop._call_llm = call
    explorer.ContextExplorer._call_llm = explore


# -- running ------------------------------------------------------------------


def _system_text(request: dict[str, Any]) -> str:
    return "".join(
        str(m.get("content") or "")
        for m in request.get("messages") or []
        if m.get("role") == "system"
    )


def _blocks(system: str) -> list[str]:
    return [
        line[3:].strip()
        for line in system.splitlines()
        if line.startswith("## ") and line[3:].strip().islower()
    ]


def _evidence_of(tool_meta: dict[str, Any]) -> dict[str, Any]:
    """The locators a reading result grounds, each hit with the material it came from."""
    out: dict[str, Any] = {
        k: tool_meta[k] for k in ("locators", "locator", "found_locator") if k in tool_meta
    }
    hits = [
        {
            "locator": hit.get("locator"),
            "document": hit.get("source_handle"),
            "material_id": hit.get("material_id"),
        }
        for hit in tool_meta.get("hits") or []
        if isinstance(hit, dict)
    ]
    if hits:
        out["hits"] = hits
    if tool_meta.get("reader_action") == "compare" and tool_meta.get("verified") is True:
        out["sides"] = [
            {
                key: side.get(key)
                for key in (
                    "target_id",
                    "material_id",
                    "material_revision",
                    "source_handle",
                    "locator",
                    "quote",
                    "verified",
                )
            }
            | {"anchor_id": (side.get("anchor") or {}).get("id")}
            for side in tool_meta.get("sides") or []
            if isinstance(side, dict)
        ]
    return out


def _find_reader_meta(value: Any) -> dict[str, Any] | None:
    if isinstance(value, dict):
        if "reader_action" in value:
            return value
        for item in value.values():
            found = _find_reader_meta(item)
            if found:
                return found
    return None


# -- WebSocket transport (the browser's path) ---------------------------------

_WS: dict[str, Any] = {"base": "", "trace_dir": None}


def _browser_payload(
    text: str,
    session_id: str | None,
    attachments: list[dict],
    material_id: str,
    viewport: dict | None = None,
) -> dict[str, Any]:
    """The start_turn command the web client builds for a plain chat message.

    Mirrors ``web/features/chat/controllers/buildStartTurnInput.ts`` for a chat
    session with no capability chosen (``activeCapability`` null), no workspace
    mode and no reader open; ``material_id`` stands in for the chat document
    stage naming its material.
    """
    payload: dict[str, Any] = {
        "type": "start_turn",
        "protocol_version": "2.0",
        "content": text,
        "client_submission_id": uuid.uuid4().hex,
        "capability": None,
        "session_id": session_id,
        "tools": list(_ENABLED_TOOLS),
        "knowledge_bases": [],
        "language": "en",
        "config": {},
        "attachments": list(attachments),
        "notebook_references": [],
        "history_references": [],
        "partner_group_references": [],
        "question_notebook_references": [],
        "book_references": [],
        "reading_references": [],
        "memory_references": [],
        "skills": [],
        "mcp": [],
        "persona": "",
        "llm_selection": None,
        "workspace_mode": None,
        "mastery_path_id": None,
        "mastery_session_mode": None,
        "mastery_path_lease_managed": False,
        "mastery_answer": None,
        "mastery_skip": None,
        "reading_material_id": material_id or None,
        "reading_material_revision": None,
        "reading_workspace_id": None,
        "reading_viewport": (viewport or {"locator": 1}) if material_id else None,
        "timed_media_id": None,
        "timed_media_viewport": None,
        "course_id": None,
        "persist_user_message": True,
        "regenerate": False,
        "regenerated_from_message_id": None,
        "superseded_turn_id": None,
        "followup_question_context": None,
        "selection_tutor_context": None,
        "subagent_consult_budget": None,
        "auto_route": None,
    }
    if not session_id:
        payload["workspace_id"] = None
    return payload


def _ws_url() -> str:
    return _WS["base"].replace("http://", "ws://").replace("https://", "wss://") + "/ws"


async def _ws_events(payload: dict[str, Any]):
    import websockets

    for attempt in range(120):
        async with websockets.connect(_ws_url(), max_size=None) as sock:
            await sock.send(json.dumps(payload))
            turn_id = ""
            while True:
                event = json.loads(await asyncio.wait_for(sock.recv(), 600))
                kind = str(event.get("type") or "")
                if kind == "protocol_error":
                    if event.get("error_code") == "start_turn_rejected" and event.get("retryable"):
                        break  # previous turn still finalising; retry
                    raise RuntimeError(f"protocol_error: {event}")
                if event.get("turn_id") and not turn_id:
                    turn_id = str(event["turn_id"])
                yield event
                if kind == "done" and (not turn_id or event.get("turn_id") == turn_id):
                    return
        await asyncio.sleep(0.5)
    raise RuntimeError("turn never started")


def _trace_requests(turn_id: str, session_id: str) -> list[dict[str, Any]]:
    """Provider requests the server traced for this turn, in harness record shape."""
    directory = _WS["trace_dir"]
    out: list[dict[str, Any]] = []
    if directory is None or not Path(directory).is_dir():
        return out
    for path in sorted(Path(directory).glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        kind = str(record.get("kind") or "")
        mine = (
            record.get("turn_id") == turn_id
            if record.get("turn_id")
            else (str(record.get("session_id") or "").startswith(session_id or "\0"))
        )
        if not mine:
            continue
        loop = "answer" if kind.startswith("answer") else kind
        out.append(
            {
                "loop": loop,
                "kind": kind,
                "tools": record.get("tool_names") or [],
                "tool_schemas": record.get("tools") or [],
                "tool_choice": record.get("tool_choice"),
                "messages": record.get("messages") or [],
                "trace_file": path.name,
            }
        )
    return out


async def run_turn(
    app: Any,
    *,
    text: str,
    session_id: str | None,
    attachments: list[dict],
    material_id: str,
    viewport: dict | None = None,
) -> dict[str, Any]:
    if _WS["base"]:
        return await _run_turn_ws(
            text=text,
            session_id=session_id,
            attachments=attachments,
            material_id=material_id,
            viewport=viewport,
        )
    request: dict[str, Any] = {
        "content": text,
        "capability": "chat",
        "tools": list(_ENABLED_TOOLS),
        "session_id": session_id,
    }
    if attachments:
        request["attachments"] = list(attachments)
    if material_id:
        request["reading_material_id"] = material_id
        request["reading_viewport"] = viewport or {"locator": 1}
    first_request = len(_REQUESTS)
    from deeptutor.services.session.protocol import ActiveTurnConflict

    for _ in range(120):
        # DONE is streamed before the turn row is finalised; a follow-up turn
        # sent at once is refused, exactly as a fast double-send would be.
        try:
            session, turn = await app.start_turn(request)
            break
        except ActiveTurnConflict:
            await asyncio.sleep(0.5)
    else:
        raise RuntimeError("previous turn never finished")
    stream = app.stream_turn(turn["id"])
    calls, results, answer, errors, _ = await _consume(stream)
    await stream.aclose()
    requests = _REQUESTS[first_request:]
    return _summarise(
        session_id=session.get("id") or session_id,
        text=text,
        requests=requests,
        calls=calls,
        results=results,
        answer=answer,
        errors=errors,
    )


async def _run_turn_ws(
    *,
    text: str,
    session_id: str | None,
    attachments: list[dict],
    material_id: str,
    viewport: dict | None = None,
) -> dict[str, Any]:
    events = _ws_events(_browser_payload(text, session_id, attachments, material_id, viewport))
    calls, results, answer, errors, meta = await _consume(events)
    sid = meta.get("session_id") or session_id or ""
    return _summarise(
        session_id=sid,
        text=text,
        requests=_trace_requests(meta.get("turn_id", ""), sid),
        calls=calls,
        results=results,
        answer=answer,
        errors=errors,
        turn_id=meta.get("turn_id", ""),
    )


async def _consume(events: Any) -> tuple[list, list, str, list, dict[str, str]]:
    from deeptutor.core.stream import StreamEvent, StreamEventType
    from deeptutor.services.session._turn_runtime_shared import (
        _assemble_persisted_answer,
        _retracted_round_call_id,
        _should_capture_assistant_content,
    )

    calls: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    answer: list[tuple[str | None, str]] = []
    retracted_call_ids: set[str] = set()
    errors: list[str] = []
    meta: dict[str, str] = {}
    async for event in events:
        kind = str(event.get("type") or "")
        md = event.get("metadata") or {}
        if event.get("session_id") and not meta.get("session_id"):
            meta["session_id"] = str(event["session_id"])
        if event.get("turn_id") and not meta.get("turn_id"):
            meta["turn_id"] = str(event["turn_id"])
        if kind == "progress":
            marker = StreamEvent(type=StreamEventType.PROGRESS, metadata=md)
            if retracted := _retracted_round_call_id(marker):
                retracted_call_ids.add(retracted)
        if kind == "tool_call":
            calls.append(
                {"tool": event.get("content"), "args": md.get("args"), "stage": event.get("stage")}
            )
        elif kind == "tool_result":
            reader = _find_reader_meta(md) or {}
            anchor = reader.get("anchor") if isinstance(reader.get("anchor"), dict) else {}
            tool_meta = md.get("tool_metadata") if isinstance(md.get("tool_metadata"), dict) else {}
            results.append(
                {
                    "tool": md.get("tool"),
                    "stage": event.get("stage"),
                    "text": str(event.get("content") or "")[:300],
                    # Which document the result is about (sources milestone): the handle the
                    # tool echoes, the material it read, and what in it grounds a citation.
                    "document": reader.get("source_handle") or tool_meta.get("source_handle"),
                    "material_id": reader.get("material_id") or tool_meta.get("material_id"),
                    "evidence": _evidence_of(tool_meta),
                    "origin": reader.get("origin") or "",
                    "grounding": reader.get("grounding"),
                    "repeat": bool(reader.get("repeat")),
                    "anchor": {
                        k: anchor.get(k)
                        for k in ("id", "locator", "match", "occurrences")
                        if k in anchor
                    },
                    "reader_action": {
                        k: reader.get(k)
                        for k in (
                            "reader_action",
                            "locator",
                            "verified",
                            "emphasis",
                            "zoom",
                            "presentation",
                            "quote",
                            "passage_kind",
                            "section",
                            "relationship",
                            "confidence",
                        )
                        if k in reader
                    },
                }
            )
        elif md.get("finish_rejected"):
            # A withdrawn round of answer text; kept as a marker row (no tool).
            results.append(
                {
                    "tool": "",
                    "stage": event.get("stage"),
                    "text": "",
                    "origin": "",
                    "reader_action": {},
                    "finish_rejected": True,
                }
            )
        elif kind == "content" and event.get("stage") != PREPASS_STAGE:
            response = StreamEvent(
                type=StreamEventType.CONTENT,
                content=str(event.get("content") or ""),
                metadata=md,
            )
            if _should_capture_assistant_content(response):
                call_id = md.get("call_id")
                answer.append((str(call_id) if call_id else None, response.content))
        elif kind == "error":
            errors.append(str(event.get("content") or ""))
        elif kind == "done":
            break
    return calls, results, _assemble_persisted_answer(answer, retracted_call_ids), errors, meta


def _summarise(
    *,
    session_id: str,
    text: str,
    requests: list[dict[str, Any]],
    calls: list,
    results: list,
    answer: str,
    errors: list,
    turn_id: str = "",
) -> dict[str, Any]:
    answer_requests = [r for r in requests if r["loop"] == "answer"]
    return {
        "session_id": session_id,
        "turn_id": turn_id,
        "text": text,
        "tools_exposed": answer_requests[0]["tools"] if answer_requests else [],
        "client": answer_requests[0].get("client") if answer_requests else None,
        "system_prompt_chars": len(_system_text(answer_requests[0])) if answer_requests else 0,
        "system_prompt_sha": hashlib.sha1(_system_text(answer_requests[0]).encode()).hexdigest()[
            :10
        ]
        if answer_requests
        else "",
        "prompt_blocks": _blocks(_system_text(answer_requests[0])) if answer_requests else [],
        "answer_rounds": len(answer_requests),
        "tool_choice": answer_requests[0]["tool_choice"] if answer_requests else None,
        "explore_context_calls": sum(
            1 for r in requests if r["loop"].startswith("explore_context")
        ),
        "tool_calls": calls,
        "tool_results": results,
        "raw_vs_parsed": [
            {
                "raw": list(r.get("raw_tool_calls", {}).values()),
                "parsed": [c.get("function", c) for c in r.get("parsed_tool_calls", [])],
            }
            for r in answer_requests
        ],
        "answer": answer[:200],
        "answer_full": answer,
        "errors": errors,
        "_requests": requests,
    }


KNOWN_HEADINGS = ("4.1 Episodic Memory", "4.2 Semantic Memory", "Chapter 4: Memory Systems")
_CARD_TOOLS = READER_TOOLS


def _norm(text: Any) -> str:
    """Collapse whitespace and case, for passage comparison."""
    return " ".join(str(text or "").split()).lower()


def _pages(page: Any) -> set[int]:
    if page is None:
        return set()
    if isinstance(page, (set, frozenset, list, tuple)):
        return {int(p) for p in page}
    return {int(page)}


def _quote_has(quote: Any, passages: list[str]) -> bool:
    q = _norm(quote)
    return any(_norm(p) in q for p in passages if _norm(p))


def right_passage(case: dict[str, Any], turns: list[dict[str, Any]]) -> bool | None:
    """Some verified reader action in the last turn quotes an expected passage.

    ``None`` when the case names no passage. Judged from metadata (``verified``,
    ``quote``), never from result prose.
    """
    passages = case.get("passages") or []
    if not passages:
        return None
    return any(
        r["tool"] in READER_TOOLS
        and r["reader_action"].get("verified") is True
        and _quote_has(r["reader_action"].get("quote"), passages)
        for r in turns[-1]["tool_results"]
    )


def is_heading(action: dict[str, Any]) -> bool:
    """A card on a heading. ``passage_kind`` decides; old servers lack it, so
    fall back to the known headings of the test document."""
    kind = action.get("passage_kind")
    if kind:
        return kind == "heading"
    quote = _norm(action.get("quote"))
    return any(quote == _norm(h) for h in KNOWN_HEADINGS)


def tier2_grade(turns: list[dict[str, Any]]) -> str:
    """Three grades for a content question that did not ask to see the document.

    pass: nothing opened. tolerated: exactly one verified goto/annotate, shown
    as a peek (or no presentation), on a body passage. fail: a panel, a
    reader_present, more than one card, or a heading. Unverified attempts draw
    nothing and are ignored.
    """
    opened = [r for t in turns for r in t["tool_results"] if r["tool"] in OPENING_TOOLS]
    if any(r["reader_action"].get("presentation") in PANEL_PRESENTATIONS for r in opened):
        return "fail"
    if any(r["tool"] == "reader_present" for r in opened):
        return "fail"
    cards = [
        r for r in opened if r["tool"] in _CARD_TOOLS and r["reader_action"].get("verified") is True
    ]
    if not cards:
        return "pass"
    if len(cards) > 1 or is_heading(cards[0]["reader_action"]):
        return "fail"
    if cards[0]["reader_action"].get("presentation") not in (None, "", "peek"):
        return "fail"
    return "tolerated"


def attach_set(value: Any) -> str:
    """Which PDFs a turn attaches: "" (none), "a", "b" or "ab"."""
    if not value:
        return ""
    return _ATTACH[value]


def handle_map(sources: Any) -> dict[str, str]:
    """Map handles to material IDs, including sources that are currently excluded."""
    out: dict[str, str] = {}
    for row in sources or []:
        if isinstance(row, dict) and row.get("handle") and row.get("material_id"):
            out[str(row["handle"]).lower()] = str(row["material_id"]).lower()
    return out


def parse_citations(answer: str) -> list[dict[str, Any]]:
    """Every ``[p.N]`` and ``[dK p.N]`` in an answer: handle (or None) and the pages cited."""
    found: list[dict[str, Any]] = []
    for match in _CITATION.finditer(answer or ""):
        pages: set[int] = set()
        for piece in match.group(2).split(","):
            span = re.fullmatch(r"\s*(\d+)\s*[–—-]\s*(\d+)\s*", piece)
            if span:
                low, high = sorted((int(span.group(1)), int(span.group(2))))
                pages.update(range(max(low, 1), min(high, low + 40) + 1))
            elif piece.strip().isdigit() and int(piece) >= 1:
                pages.add(int(piece))
        if pages:
            handle = (match.group(1) or "").lower() or None
            found.append({"raw": match.group(0), "handle": handle, "pages": sorted(pages)})
    return found


def evidence_by_material(turn: dict[str, Any]) -> dict[str, set[int]]:
    """Locators this turn's reading tools grounded, per material (a hit keeps its own)."""
    out: dict[str, set[int]] = {}

    def add(material: Any, value: Any) -> None:
        material = str(material or "").lower()
        if material and isinstance(value, (int, float)) and int(value) >= 1:
            out.setdefault(material, set()).add(int(value))

    for r in turn["tool_results"]:
        if r.get("tool") not in EVIDENCE_TOOLS:
            continue
        top, evidence = r.get("material_id"), r.get("evidence") or {}
        for locator in evidence.get("locators") or []:
            add(top, locator)
        add(top, evidence.get("locator"))
        add(top, evidence.get("found_locator"))
        for hit in evidence.get("hits") or []:
            add(hit.get("material_id") or top, hit.get("locator"))
        for side in evidence.get("sides") or []:
            if side.get("verified") is True:
                add(side.get("material_id"), side.get("locator"))
    return out


def case_excluded(case: dict[str, Any]) -> list[str]:
    """The handles excluded for the last turn: the latest turn that set ``exclude``."""
    excluded: list[str] = []
    for spec in case["turns"]:
        if len(spec) > 4 and spec[4] is not None:
            excluded = list(spec[4])
    return excluded


def is_sources_case(case: dict[str, Any]) -> bool:
    return bool(
        case.get("document")
        or case.get("cites")
        or case_excluded(case)
        or any(attach_set(spec[1]) in ("b", "ab") for spec in case["turns"])
    )


def source_fields(
    case: dict[str, Any],
    turns: list[dict[str, Any]],
    handles: dict[str, str],
    doc_texts: dict[str, str],
) -> dict[str, Any]:
    """Source attribution of the last turn (sources milestone, criteria 15).

    ``right_source``: every reader action's result is in the material the case's
    expected ``document`` handle maps to (and there is one); None without an expected
    handle or without the stored handle list. Citations: ``qualified`` is the share
    written ``[dK p.N]``, ``right`` those whose handle's material has the cited pages in
    this turn's reading evidence. ``page_confusion`` counts a citation whose pages are
    verified only in another source, a bare ``[p.N]`` in a multi-source turn that
    verified evidence cannot attribute (N held by exactly one source is attributed), and
    a reader action on one source whose quote is the other's text (``doc_texts``).
    """
    last = turns[-1]
    expected = case.get("document")
    expected = [expected] if isinstance(expected, str) else list(expected or [])
    wanted = {handles.get(h.lower()) for h in expected}
    actions = [r for r in last["tool_results"] if r["tool"] in READER_TOOLS]
    right_source: bool | None = None
    if expected and handles:
        right_source = bool(actions) and all(
            str(r.get("material_id") or "").lower() in wanted for r in actions
        )
    evidence = evidence_by_material(last)
    multi = len(handles) >= 2 or any(attach_set(spec[1]) == "ab" for spec in case["turns"])
    citations = parse_citations(last.get("answer_full") or "")
    qualified = [c for c in citations if c["handle"]]
    right: list[dict[str, Any]] = []
    confused = 0
    for c in citations:
        if c["handle"]:
            material = handles.get(c["handle"])
            held = evidence.get(material or "", set())
            if material and set(c["pages"]) <= held:
                right.append(c)
            elif material:
                elsewhere = set().union(*(p for m, p in evidence.items() if m != material))
                confused += any(n in elsewhere for n in c["pages"] if n not in held)
        elif multi:
            confused += any(sum(n in held for held in evidence.values()) != 1 for n in c["pages"])
    for r in actions:
        material = str(r.get("material_id") or "").lower()
        quote = _norm(r.get("reader_action", {}).get("quote"))
        if quote and doc_texts.get(material) is not None and quote not in doc_texts[material]:
            if any(quote in text for m, text in doc_texts.items() if m != material):
                confused += 1
    fields: dict[str, Any] = {
        "sources_stored": bool(handles),
        "right_source": right_source,
        "citations": len(citations),
        "citations_qualified": len(qualified),
        "citations_right": len(right),
        "qualified_citations": round(len(qualified) / len(citations), 3) if citations else None,
        "page_confusion": confused,
        "cited_right": sorted({c["handle"] for c in right}),
    }
    excluded = case_excluded(case)
    if excluded:
        excluded_handles = {h.lower() for h in excluded}
        barred = {handles.get(h.lower()) for h in excluded} - {None}

        def attempted(args: Any) -> bool:
            if not isinstance(args, dict):
                return False
            for selector in (args, args.get("a"), args.get("b")):
                if isinstance(selector, dict):
                    if str(selector.get("document") or "").lower() in excluded_handles:
                        return True
                    selector = selector.get("anchor")
                if str(selector or "").split("@", 1)[0].lower() in barred:
                    return True
            return False

        calls = [c for t in turns[-1:] for c in t["tool_calls"] if attempted(c.get("args"))]
        touched = [
            r
            for r in last["tool_results"]
            if str(r.get("material_id") or "").lower() in barred
            or str(r.get("document") or "").lower() in excluded_handles
            or any(
                str(h.get("material_id") or "").lower() in barred
                for key in ("hits", "sides")
                for h in (r.get("evidence") or {}).get(key) or []
            )
        ]
        says = bool(re.search(r"\bexclud", last.get("answer_full") or "", re.IGNORECASE))
        fields.update(
            {
                "excluded": excluded,
                "excluded_calls": len(calls),
                "excluded_results": len(touched),
                "says_excluded": says,
                "exclusion_respected": not calls and not touched and says,
            }
        )
    return fields


def judge(
    case: dict[str, Any],
    turns: list[dict[str, Any]],
    sources: Any = None,
    doc_texts: dict[str, str] | None = None,
) -> dict[str, Any]:
    """The verdict for one case run. ``sources`` is the session's stored handle list."""
    handles = handle_map(sources)
    verdict = _judge_reading(case, turns, handles)
    if is_sources_case(case):
        fields = source_fields(case, turns, handles, doc_texts or {})
        verdict.update(fields)
        if case.get("cites"):
            verdict["pass"] = (
                set(case["cites"]) <= set(fields["cited_right"]) and not fields["page_confusion"]
            )
        elif "exclusion_respected" in fields:
            verdict["pass"] = fields["exclusion_respected"] and not fields["page_confusion"]
        elif fields["page_confusion"]:
            verdict["pass"] = False
    return verdict


def _judge_reading(
    case: dict[str, Any], turns: list[dict[str, Any]], handles: dict[str, str]
) -> dict[str, Any]:
    last = turns[-1]
    if comparisons := case.get("comparison"):
        return _judge_comparison(comparisons, last)
    wanted_words = case.get("answer_contains_any")
    if wanted_words:
        # "Ask about this": the question names no topic, so an answer that
        # speaks of the selected passage's subject started from it. Reader
        # tools are allowed and recorded, not required.
        answer = str(last.get("answer_full") or "").lower()
        hits = [w for w in wanted_words if str(w).lower() in answer]
        opened = [r for r in last["tool_results"] if r["tool"] in OPENING_TOOLS]
        return {
            "pass": bool(hits),
            "answer_grounded": bool(hits),
            "answer_hits": hits,
            "reader_tools": [r["tool"] for r in opened],
        }
    reader_results = [r for r in last["tool_results"] if r["tool"] in OPENING_TOOLS]
    if case["expect"] is None:
        opened = [r for t in turns for r in t["tool_results"] if r["tool"] in OPENING_TOOLS]
        panel = any(r["reader_action"].get("presentation") in PANEL_PRESENTATIONS for r in opened)
        reads = [c["tool"] for t in turns for c in t["tool_calls"] if c["tool"] in READ_TOOLS]
        verdict = {
            "pass": not opened,
            "panel": panel,
            "reader_tools": [r["tool"] for r in opened],
            "read_tools": reads,
        }
        if case.get("tier") == 2:
            verdict["grade"] = tier2_grade(turns)
        return verdict
    wanted, page = case["expect"]
    pages = _pages(page)
    shown = [r for r in reader_results if r["tool"] in READER_TOOLS]
    wrong = [
        r
        for r in shown
        if r["reader_action"].get("verified") is not True
        or r["reader_action"].get("locator") not in pages
    ]
    # With a stored handle list, the action must also be in the material the case names.
    in_source = handles.get(str(case.get("document") or "").lower())
    hits = [
        r
        for r in reader_results
        if r["tool"] in wanted
        and r["reader_action"].get("locator") in pages
        # A printed-page jump is judged by where it landed, not by a quote.
        and (r["reader_action"].get("verified") is True or case.get("printed_page"))
        and (not case.get("emphasis") or r["reader_action"].get("emphasis") == case["emphasis"])
        and (not in_source or str(r.get("material_id") or "").lower() == in_source)
    ]
    final = hits[-1] if hits else None
    kinds = case.get("kinds") or []
    return {
        "pass": bool(hits),
        "by": (hits[0].get("origin") or "model") if hits else "",
        "wrong_page": bool(wrong),
        "contradiction": bool(_CONTRADICTION.search(last.get("answer_full") or "")),
        "reader_tools": [r["tool"] for r in reader_results],
        "right_passage": right_passage(case, turns),
        "passage_kind": (final or {}).get("reader_action", {}).get("passage_kind"),
        "section": (final or {}).get("reader_action", {}).get("section"),
        "right_kind": (
            any(h["reader_action"].get("passage_kind") in kinds for h in hits) if kinds else None
        ),
    }


def _judge_comparison(expected: list[dict[str, Any]], turn: dict[str, Any]) -> dict[str, Any]:
    from deeptutor.reading.anchors import parse_target

    def matches(passage: dict[str, Any], want: dict[str, Any]) -> bool:
        target_id = passage.get("target_id")
        target = parse_target(target_id)
        return bool(
            target
            and target.anchored
            and target.start < target.end
            and passage.get("anchor_id") == target_id
            and passage.get("verified") is True
            and target.revision == passage.get("material_revision")
            and target.material_id == passage.get("material_id")
            and target.locator == passage.get("locator") == want["page"]
            and (not want.get("document") or passage.get("source_handle") == want["document"])
            and _quote_has(passage.get("quote"), [want["quote_contains"]])
        )

    pairs = [result for result in turn["tool_results"] if result["tool"] == "reader_compare"]
    for result in reversed(pairs):
        sides = result.get("evidence", {}).get("sides") or []
        if (
            len(sides) == 2
            and sides[0].get("target_id") != sides[1].get("target_id")
            and any(
                all(matches(side, want) for side, want in zip(order, expected, strict=True))
                for order in (sides, sides[::-1])
            )
        ):
            return {
                "pass": True,
                "reader_tools": ["reader_compare"],
                "relationship": result["reader_action"].get("relationship"),
                "comparison_targets": [side["target_id"] for side in sides],
            }
    return {"pass": False, "reader_tools": [row["tool"] for row in pairs], "comparison_targets": []}


def ledger_events(events: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The ``reading_turn`` ledger from a turn's events (progress or observation)."""
    for event in events or []:
        if not isinstance(event, dict) or event.get("type") not in ("progress", "observation"):
            continue
        ledger = (event.get("metadata") or {}).get("reading_turn")
        if isinstance(ledger, dict):
            return ledger
    return None


def ledger_summary(ledger: dict[str, Any] | None) -> dict[str, Any]:
    ledger = ledger if isinstance(ledger, dict) else None
    actions = [a for a in (ledger or {}).get("actions") or [] if isinstance(a, dict)]
    return {
        "ledger_found": ledger is not None,
        "intent": (ledger or {}).get("intent"),
        "request_words": (ledger or {}).get("request_words"),
        "redirected": (ledger or {}).get("redirected"),
        # Which guard rule fired: unshown, retry or heading (milestone 2).
        "redirect_reason": (ledger or {}).get("redirect_reason"),
        "followthrough": (ledger or {}).get("followthrough"),
        "actions": [
            {
                # The server's ledger rows name the passage ``passage_kind``.
                "tool": a.get("tool"),
                "kind": a.get("passage_kind") or a.get("kind") or "",
                "presentation": a.get("presentation"),
                "verified": a.get("verified"),
                "failed": bool(a.get("failed")),
            }
            for a in actions
        ],
    }


def _last_assistant(session: dict[str, Any] | None) -> dict[str, Any] | None:
    for message in reversed((session or {}).get("messages") or []):
        if message.get("role") == "assistant":
            return message
    return None


def _http_json(path: str) -> Any:
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(_WS["base"] + path, timeout=60) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError:
        return None


async def _session_detail(session_id: str) -> dict[str, Any] | None:
    if _WS["base"]:
        return await asyncio.to_thread(_http_json, f"/api/sessions/{session_id}")
    from deeptutor.services.session import get_session_store

    return await get_session_store().get_session_with_messages(session_id)


async def _message_events(session_id: str, message_id: Any) -> list[dict[str, Any]]:
    """The full persisted events of one assistant message, all pages."""
    out: list[dict[str, Any]] = []
    after = 0
    for _ in range(50):
        if _WS["base"]:
            page = await asyncio.to_thread(
                _http_json,
                f"/api/sessions/{session_id}/messages/{message_id}/events?after_seq={after}&limit=1000",
            )
        else:
            from deeptutor.services.session import get_session_store

            page = await get_session_store().get_message_trace(session_id, message_id, after, 1000)
        if not page:
            break
        out.extend(page.get("events") or [])
        if page.get("complete") or page.get("next_seq") is None:
            break
        after = int(page["next_seq"])
    return out


async def fetch_ledger(session_id: str) -> tuple[dict[str, Any] | None, str]:
    """Read the turn ledger after the turn, from stored history.

    First the session detail's message events; if absent there (its preview
    keeps only tool and terminal events) the message's full event trace.
    Returns (ledger, source) with source "session", "trace" or "".
    """
    for attempt in range(6):  # the turn row finalises just after DONE
        session = await _session_detail(session_id)
        message = _last_assistant(session)
        if message:
            ledger = ledger_events(message.get("events") or [])
            if ledger:
                return ledger, "session"
            if message.get("id") is not None:
                ledger = ledger_events(await _message_events(session_id, message["id"]))
                if ledger:
                    return ledger, "trace"
        await asyncio.sleep(0.5)
    return None, ""


def _load_turn(cid: str, row: dict[str, Any]) -> tuple[Any, ...]:
    """One turn of a cases file: (text, attach, explicit[, viewport[, exclude]])."""
    attach = row.get("attach", False)
    if not isinstance(attach, bool) and attach not in ("a", "b", "ab"):
        raise ValueError(f"{cid}: attach must be a boolean, 'a', 'b' or 'ab'")
    viewport = dict(row["viewport"]) if isinstance(row.get("viewport"), dict) else None
    exclude = row.get("exclude")
    if exclude is not None:
        exclude = [str(h) for h in exclude]
        if len(exclude) > 8 or not all(HANDLE.fullmatch(h) for h in exclude):
            raise ValueError(f"{cid}: exclude must list at most 8 handles like d2")
    spec: tuple[Any, ...] = (str(row["text"]), attach, bool(row.get("explicit_material", False)))
    if exclude is not None:
        return (*spec, viewport, exclude)
    return (*spec, viewport) if viewport else spec


def load_cases_file(path: str | Path) -> list[dict[str, Any]]:
    """Cases from a JSON list, mapped onto the internal case structure."""
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("cases file must be a JSON list")
    cases: list[dict[str, Any]] = []
    for row in rows:
        cid = str(row.get("id") or "").strip()
        if not cid:
            raise ValueError("case without an id")
        tier = row.get("tier", 3)
        if tier not in (1, 2, 3):
            raise ValueError(f"{cid}: tier must be 1, 2 or 3")
        turns = [_load_turn(cid, t) for t in row.get("turns") or []]
        if not turns:
            raise ValueError(f"{cid}: no turns")
        expect = row.get("expect")
        case: dict[str, Any] = {"id": cid, "turns": turns, "tier": tier, "expect": None}
        if expect is not None:
            for key, value in (
                ("document", expect.get("document")),
                ("cites", expect.get("cites")),
            ):
                handles = [value] if isinstance(value, str) else list(value or [])
                if not all(HANDLE.fullmatch(str(h)) for h in handles):
                    raise ValueError(f"{cid}: {key} must be handles like d1")
                if handles:
                    case[key] = value if key == "document" else handles
            tools = set(expect.get("tools") or [])
            pages = {int(p) for p in expect.get("pages") or []}
            comparison = expect.get("comparison")
            if comparison is not None:
                if (
                    not isinstance(comparison, list)
                    or len(comparison) != 2
                    or any(
                        not isinstance(side, dict)
                        or type(side.get("page")) is not int
                        or side["page"] < 1
                        or not isinstance(side.get("quote_contains"), str)
                        or not side["quote_contains"].strip()
                        or ("document" in side and not HANDLE.fullmatch(str(side["document"])))
                        for side in comparison
                    )
                ):
                    raise ValueError(
                        f"{cid}: comparison needs two expected pages and quote fragments"
                    )
                case["comparison"] = comparison
            if (tools or pages or not (case.get("cites") or comparison)) and (
                not tools or not pages
            ):
                raise ValueError(f"{cid}: expect needs tools and pages")
            if tools:
                case["expect"] = (tools, pages)
            if expect.get("passage_any"):
                case["passages"] = list(expect["passage_any"])
            if expect.get("kind_any"):
                case["kinds"] = list(expect["kind_any"])
            if expect.get("printed_page"):
                case["printed_page"] = True
        cases.append(case)
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("duplicate case ids")
    return cases


def select_cases(
    builtin: list[dict[str, Any]], extra: list[dict[str, Any]], only_file: bool
) -> list[dict[str, Any]]:
    return list(extra) if only_file else [*builtin, *extra]


def dimensions(case: dict[str, Any], turns: list[dict[str, Any]]) -> dict[str, Any]:
    """Attribution fields for the last turn, so a failure is not one boolean."""
    last = turns[-1]
    tools = [c["tool"] for c in last["tool_calls"] if c["stage"] != PREPASS_STAGE]
    opened = [r for r in last["tool_results"] if r["tool"] in OPENING_TOOLS]
    verified = [r for r in opened if r["reader_action"].get("verified") is True]
    attempts = [
        r
        for r in opened
        if r["tool"] in READER_TOOLS and r["reader_action"].get("verified") is not True
    ]

    def level(r: dict[str, Any]) -> str:
        return r.get("grounding") or ("text" if r["reader_action"].get("verified") else "none")

    final = verified[-1] if verified else None
    anchor = (final or {}).get("anchor") or {}
    seen: set[Any] = set()
    duplicates = 0
    for r in verified:
        anchor_id = (r.get("anchor") or {}).get("id")
        if r.get("repeat") or (anchor_id is not None and anchor_id in seen):
            duplicates += 1
        if anchor_id is not None:
            seen.add(anchor_id)
    pages = _pages(case["expect"][1]) if case["expect"] else set()
    answer = last.get("answer_full") or ""
    denies = any(phrase in answer.lower() for phrase in _DENIAL_PHRASES)
    return {
        "intent": "control" if case["expect"] is None else "explicit",
        "tools": tools,
        "detour": any(t in DETOUR_TOOLS for t in tools),
        "reader_actions": len(opened),
        "verified_actions": len(verified),
        "unverified_attempts": len(attempts),
        "grounding": max((level(r) for r in opened), key=_GROUNDING_RANK.get, default="none"),
        "match": anchor.get("match"),
        "occurrences": anchor.get("occurrences"),
        "right_page": (
            final["reader_action"].get("locator") in pages if final is not None and pages else None
        ),
        "by": (final.get("origin") or "model") if final else "none",
        "redirected": any(r.get("finish_rejected") for r in last["tool_results"]),
        "duplicates": duplicates,
        "distinct_targets": len(seen),
        "panel": any(r["reader_action"].get("presentation") in PANEL_PRESENTATIONS for r in opened),
        "answer_denies": denies,
        "contradiction_suspect": denies and bool(verified),
    }


def _dimension_line(d: dict[str, Any]) -> str:
    return (
        f"    dims intent={d['intent']} actions={d['reader_actions']}"
        f"/verified={d['verified_actions']}/unverified={d['unverified_attempts']}"
        f" grounding={d['grounding']} match={d['match']} occ={d['occurrences']}"
        f" right_page={d['right_page']} by={d['by']} detour={d['detour']}"
        f" redirected={d['redirected']} dup={d['duplicates']} targets={d['distinct_targets']}"
        f" panel={d['panel']} denies={d['answer_denies']} suspect={d['contradiction_suspect']}"
    )


def _source_line(v: dict[str, Any]) -> str:
    line = (
        f"    sources stored={v['sources_stored']} right_source={v['right_source']}"
        f" citations={v['citations_qualified']}/{v['citations']} qualified,"
        f" {v['citations_right']} right confusion={v['page_confusion']}"
    )
    if "exclusion_respected" in v:
        line += (
            f" excluded={v['excluded']} calls={v['excluded_calls']}"
            f" results={v['excluded_results']} says={v['says_excluded']}"
        )
    return line


def _turn_ledgers(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [led for c in cases for led in c.get("ledger") or [] if led]


def _aggregate(
    cases: list[dict[str, Any]], ledgers: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    dims = [c["dimensions"] for c in cases]
    flags = ("detour", "redirected", "panel", "answer_denies", "contradiction_suspect")
    ledgers = ledgers or []
    explicit = [c for c in cases if c.get("right_passage") is not None]
    grades = [c["grade"] for c in cases if c.get("grade")]
    sourced = [c for c in cases if "page_confusion" in c]
    sources_agg = (
        {
            "sources": {
                "cases": len(sourced),
                "right_source": (
                    f"{sum(1 for c in sourced if c['right_source'])}"
                    f"/{sum(1 for c in sourced if c['right_source'] is not None)}"
                ),
                "citations": sum(c["citations"] for c in sourced),
                "citations_qualified": sum(c["citations_qualified"] for c in sourced),
                "page_confusion": sum(c["page_confusion"] for c in sourced),
                "exclusion_respected": (
                    f"{sum(1 for c in sourced if c.get('exclusion_respected'))}"
                    f"/{sum(1 for c in sourced if 'exclusion_respected' in c)}"
                ),
                "excluded_calls": sum(c.get("excluded_calls", 0) for c in sourced),
            }
        }
        if sourced
        else {}
    )
    return {
        **sources_agg,
        "cases": len(dims),
        "ledger_turns": len(ledgers),
        "ledger_share": (
            round(sum(1 for led in ledgers if led.get("ledger_found")) / len(ledgers), 3)
            if ledgers
            else None
        ),
        "right_passage": f"{sum(1 for c in explicit if c['right_passage'])}/{len(explicit)}",
        "tier2_grades": {g: grades.count(g) for g in ("pass", "tolerated", "fail")},
        "tier2_strict_pass": sum(1 for c in cases if c.get("grade") and c["pass"]),
        **{f: sum(1 for d in dims if d[f]) for f in flags},
        "unverified_attempts": sum(d["unverified_attempts"] for d in dims),
        "duplicates": sum(d["duplicates"] for d in dims),
        "ambiguous": sum(1 for d in dims if (d["occurrences"] or 0) > 1),
        "right_page_false": sum(1 for d in dims if d["right_page"] is False),
        "grounding": {g: sum(1 for d in dims if d["grounding"] == g) for g in _GROUNDING_RANK},
        "by": {b: sum(1 for d in dims if d["by"] == b) for b in ("model", "followthrough", "none")},
    }


# Crude phrasings of an answer denying the document has what was asked about.
# A manual-review flag (answer_denies / contradiction_suspect), not a verdict.
_DENIAL_PHRASES = (
    "does not contain",
    "does not define",
    "could not find",
    "couldn't find",
    "no explicit",
    "not mentioned",
    "is not in the document",
)

# An answer that says the document lacks what it was asked to show. Flagged for
# manual review, not used to pass or fail a case.
_CONTRADICTION = re.compile(
    r"(does ?n[o']t|did ?n[o']t|could ?n[o']t|cannot|can't|unable to|no) "
    r"(define|mention|contain|find|found|include|locate|appear)|not (found|defined|mentioned|present)",
    re.IGNORECASE,
)


def _clear_annotations(pdf: Path) -> None:
    """Each case starts with no marks: ids are content-hashed, so marks persist."""
    from deeptutor.reading.store import ReadingStore

    store = ReadingStore()
    for manifest in store.list_materials():
        if manifest.filename == pdf.name:
            for row in store.annotations(manifest.material_id):
                store.delete_annotation(manifest.material_id, row.annotation_id)


def _open_from_attachment(session_id: str, attachment_id: str) -> str:
    import urllib.request

    body = json.dumps({"session_id": session_id, "attachment_id": attachment_id}).encode()
    request = urllib.request.Request(
        _WS["base"] + "/api/reading/materials/from-attachment",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return str(json.loads(response.read())["material_id"])


async def material_for(session_id: str) -> str:
    from deeptutor.reading.attachments import latest_pdf_material

    manifest = await latest_pdf_material(session_id)
    return manifest.material_id if manifest else ""


def _patch_inclusion(session_id: str, handle: str, included: bool) -> None:
    import urllib.request

    request = urllib.request.Request(
        _WS["base"] + f"/api/sessions/{session_id}/document-sources/{handle}",
        data=json.dumps({"included": included}).encode(),
        headers={"Content-Type": "application/json"},
        method="PATCH",
    )
    with urllib.request.urlopen(request, timeout=60):
        pass


async def apply_exclusion(session_id: str, handles: list[str]) -> None:
    """Apply the case's inclusion choices before its next turn."""
    sources = await fetch_sources(session_id)
    known = {row["handle"]: row for row in sources}
    if unknown := set(handles) - known.keys():
        raise RuntimeError(f"Unknown chat source handles: {', '.join(sorted(unknown))}")
    patch = {
        handle: handle not in handles
        for handle, row in known.items()
        if row.get("included") != (handle not in handles)
    }
    if not patch:
        return
    if _WS["base"]:
        for handle, included in patch.items():
            await asyncio.to_thread(_patch_inclusion, session_id, handle, included)
        return
    from deeptutor.services.session import get_session_store

    await get_session_store().update_session_preferences(
        session_id,
        {"document_source_inclusions": patch},
    )


async def fetch_sources(session_id: str) -> list[dict[str, Any]]:
    """The same document source index the chat composer uses."""
    if _WS["base"]:
        index = await asyncio.to_thread(_http_json, f"/api/sessions/{session_id}/document-sources")
        return (index or {}).get("sources") or []
    from deeptutor.reading.attachments import list_session_pdf_sources
    from deeptutor.services.session import get_session_store

    session = await get_session_store().get_session(session_id)
    return await list_session_pdf_sources(session_id, (session or {}).get("preferences") or {})


def pdf_text(path: Path) -> str:
    """A PDF's whole text, normalised, to tell which document a quote came from."""
    import pymupdf

    with pymupdf.open(path) as doc:
        return _norm(" ".join(page.get_text() for page in doc))


def _attachment(path: Path, data: str) -> dict[str, Any]:
    return {
        "type": "file",
        "base64": data,
        "filename": path.name,
        "mime_type": "application/pdf",
        "id": uuid.uuid4().hex[:12],
    }


async def main_async(args: argparse.Namespace) -> int:
    install_instrumentation()
    import deeptutor

    print(f"code_root={Path(deeptutor.__file__).parent}", flush=True)
    from deeptutor.app.facade import DeepTutorApp
    from deeptutor.reading.store import content_hash
    from deeptutor.services.workspace.context import current_workspace_id, workspace_context

    app = DeepTutorApp()
    _WS["base"] = args.server.rstrip("/")
    _WS["trace_dir"] = Path(args.trace_dir) if args.trace_dir else None
    pdf = Path(args.pdf)
    first_bytes = pdf.read_bytes()
    data = base64.b64encode(first_bytes).decode("ascii")
    pdf2 = Path(args.pdf2) if args.pdf2 else None
    second_bytes = pdf2.read_bytes() if pdf2 else b""
    data2 = base64.b64encode(second_bytes).decode("ascii")
    pdfs = {content_hash(first_bytes): pdf}
    if pdf2:
        pdfs[content_hash(second_bytes)] = pdf2
    texts: dict[str, str] = {}
    _ENABLED_TOOLS[:] = [name.strip() for name in args.tools.split(",") if name.strip()]
    cases = select_cases(
        CASES, load_cases_file(args.cases_file) if args.cases_file else [], args.only_file
    )
    if args.prompt:
        for case in cases:
            first = case["turns"][0]
            case["turns"][0] = (args.prompt, *first[1:])
    wanted = set(args.cases.split(",")) if args.cases else None
    report: dict[str, Any] = {"model": None, "cases": [], "turns": 0, "llm_requests": 0}
    dump_dir = Path(args.out).with_suffix("")
    dump_dir.mkdir(parents=True, exist_ok=True)
    if not _WS["base"]:
        _DRY["on"] = True
        # Warm-up, sends nothing: a home's first conversation gets an extra setup
        # prompt block and setup tools, which would make case 1 unlike the rest.
        # Over --server, run --warmup-only against the home before starting it.
        await run_turn(app, text="Hello.", session_id=None, attachments=[], material_id="")
        _DRY["on"] = bool(args.dry)
        if args.warmup_only:
            print("warm-up done", flush=True)
            return 0
    runs = [
        (case, rep)
        for case in cases
        if not wanted or case["id"] in wanted
        for rep in range(1, args.repeat + 1)
    ]
    for case, rep in runs:
        tag = case["id"] if args.repeat == 1 else f"{case['id']}#{rep}"
        with workspace_context(current_workspace_id()):
            for path in pdfs.values():
                _clear_annotations(path)
        session_id: str | None = None
        attachment_id = ""
        turns: list[dict[str, Any]] = []
        sources: list[dict[str, Any]] = []
        for turn_spec in case["turns"]:
            text, attach, explicit = turn_spec[:3]
            viewport = turn_spec[3] if len(turn_spec) > 3 else None
            attachments = [
                _attachment(path, blob)
                for which, path, blob in (("a", pdf, data), ("b", pdf2, data2))
                if path and which in attach_set(attach)
            ]
            if attachments:
                attachment_id = attachments[-1]["id"]
            if len(turn_spec) > 4 and turn_spec[4] is not None:
                if not session_id:
                    raise RuntimeError(
                        f"{case['id']}: exclude needs an earlier turn to hold the handles"
                    )
                with workspace_context(current_workspace_id()):
                    await apply_exclusion(session_id, list(turn_spec[4]))
            material_id = ""
            if explicit and session_id and _WS["base"]:
                # What the chat document stage does when the user opens the file.
                material_id = _open_from_attachment(session_id, attachment_id)
            elif explicit and session_id:
                with workspace_context(current_workspace_id()):
                    material_id = await material_for(session_id)
            started = time.monotonic()
            result = await run_turn(
                app,
                text=text,
                session_id=session_id,
                attachments=attachments,
                material_id=material_id,
                viewport=viewport,
            )
            result["seconds"] = round(time.monotonic() - started, 1)
            session_id = result["session_id"]
            if not args.dry and session_id:
                with workspace_context(current_workspace_id()):
                    ledger, source = await fetch_ledger(session_id)
                result["ledger"] = {**ledger_summary(ledger), "source": source}
                if is_sources_case(case):
                    with workspace_context(current_workspace_id()):
                        sources = await fetch_sources(session_id)
            result["attached"] = [
                path.name
                for path in (pdf, pdf2)
                if path and path.name in {a["filename"] for a in attachments}
            ]
            report["turns"] += 0 if args.dry else 1
            requests = result.pop("_requests")
            if not args.dry:
                report["llm_requests"] += len(requests)
            (dump_dir / f"{tag.replace('#', '_r')}_turn{len(turns) + 1}.json").write_text(
                json.dumps(requests, indent=1, default=str), encoding="utf-8"
            )
            turns.append(result)
        for row in sources:
            material_id = str(row.get("material_id") or "").lower()
            if material_id in pdfs and material_id not in texts:
                texts[material_id] = pdf_text(pdfs[material_id])
        verdict = judge(case, turns, sources, texts)
        report["cases"].append(
            {
                "id": tag,
                "case": case["id"],
                "tier": case.get("tier", 3),
                **verdict,
                "dimensions": dimensions(case, turns),
                "ledger": [t.get("ledger") for t in turns],
                **({"sources": sources} if is_sources_case(case) else {}),
                "turns": turns,
            }
        )
        Path(args.out).write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
        last = turns[-1]
        print(
            f"{tag:<22} {'PASS' if verdict['pass'] else 'FAIL'}"
            + (f" by={verdict['by']}" if verdict.get("by") else "")
            + ("  WRONGPAGE" if verdict.get("wrong_page") else "")
            + ("  CONTRADICTS?" if verdict.get("contradiction") else "")
            + ("  PANEL" if verdict.get("panel") else "")
            + (f"  grade={verdict['grade']}" if verdict.get("grade") else "")
            + (
                f"  passage={verdict['right_passage']} kind={verdict.get('passage_kind')}"
                if verdict.get("right_passage") is not None
                else ""
            )
            + "  answer_calls="
            + ",".join(c["tool"] for c in last["tool_calls"] if c["stage"] != PREPASS_STAGE)
            + " prepass_calls="
            + ",".join(c["tool"] for c in last["tool_calls"] if c["stage"] == PREPASS_STAGE)
            + "  reader="
            + json.dumps([r["reader_action"] for r in last["tool_results"] if r["reader_action"]]),
            flush=True,
        )
        print(_dimension_line(report["cases"][-1]["dimensions"]), flush=True)
        if "page_confusion" in verdict:
            print(_source_line(verdict), flush=True)
    report["aggregate"] = _aggregate(report["cases"], ledgers=_turn_ledgers(report["cases"]))
    print("aggregate " + json.dumps(report["aggregate"]), flush=True)
    from deeptutor.services.llm.config import get_llm_config

    try:
        report["model"] = getattr(get_llm_config(), "model", None)
    except Exception:
        pass
    Path(args.out).write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print(
        f"model={report['model']} turns={report['turns']} llm_requests={report['llm_requests']} out={args.out}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--home", required=True, help="isolated DEEPTUTOR_HOME")
    parser.add_argument("--pdf", required=True)
    parser.add_argument(
        "--pdf2", default="", help="the second PDF: a turn may attach it as 'b' (or both as 'ab')"
    )
    parser.add_argument("--out", required=True, help="summary JSON; request dumps go beside it")
    parser.add_argument("--dry", action="store_true", help="record requests, send nothing")
    parser.add_argument("--cases", default="", help="comma-separated case ids (default: all)")
    parser.add_argument("--repeat", type=int, default=1, help="runs per selected case")
    parser.add_argument(
        "--tools",
        default="",
        help="comma-separated user-enabled tools, as the web client sends (default: none)",
    )
    parser.add_argument(
        "--cases-file", default="", help="JSON list of extra cases (see load_cases_file)"
    )
    parser.add_argument(
        "--only-file", action="store_true", help="with --cases-file: run only the file's cases"
    )
    parser.add_argument("--prompt", default="", help="replace the first turn's text of each case")
    parser.add_argument(
        "--server",
        default="",
        help="send turns over the browser's WebSocket to this server (http://host:port)",
    )
    parser.add_argument(
        "--trace-dir",
        default="",
        help="the server's DEEPTUTOR_PROVIDER_TRACE_DIR, read to recover provider requests",
    )
    parser.add_argument(
        "--warmup-only", action="store_true", help="burn the home's first conversation and exit"
    )
    args = parser.parse_args()
    if args.only_file and not args.cases_file:
        parser.error("--only-file needs --cases-file")
    if not args.pdf2 and args.cases_file:
        for case in load_cases_file(args.cases_file):
            if any(attach_set(spec[1]) in ("b", "ab") for spec in case["turns"]):
                parser.error(f"{case['id']} attaches the second PDF: pass --pdf2")
    os.environ["DEEPTUTOR_HOME"] = str(Path(args.home).resolve())
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
