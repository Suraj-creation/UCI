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

# (case id, turns, expected). A turn is (text, attach_pdf, explicit_material).
# ``expected`` is a set of reader tools any of which passes, with the page the
# verified quote must land on; ``None`` means no reader tool may be called.
CASES: list[dict[str, Any]] = [
    {
        "id": "1_show",
        "turns": [("Show me where the textbook defines episodic memory.", True, False)],
        "expect": (READER_TOOLS, 2),
    },
    {
        "id": "2_point",
        "turns": [("Point me to the sentence defining semantic memory.", True, False)],
        "expect": (READER_TOOLS, 3),
    },
    {
        "id": "3_take_me",
        "turns": [("Take me to the section about semantic memory.", True, False)],
        "expect": ({"reader_goto"}, 3),
    },
    {
        "id": "4_highlight",
        "turns": [("Highlight the definition of episodic memory.", True, False)],
        "expect": (READER_TOOLS, 2),
    },
    # Underline: reader_goto emphasis, or reader_annotate emphasis (stored as the mark's kind).
    {
        "id": "5_underline",
        "turns": [("Underline the sentence explaining semantic memory.", True, False)],
        "expect": (READER_TOOLS, 3),
        "emphasis": "underline",
    },
    {
        "id": "6_explain_show",
        "turns": [
            ("Explain episodic memory while showing me the relevant textbook passage.", True, False)
        ],
        "expect": (READER_TOOLS, 2),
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
    },
    {
        "id": "9_reader_open",
        "turns": [
            ("I attached a textbook chapter.", True, False),
            ("Point me to the sentence that defines semantic memory.", False, True),
        ],
        "expect": (READER_TOOLS, 3),
    },
]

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
    text: str, session_id: str | None, attachment: dict | None, material_id: str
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
        "attachments": [attachment] if attachment else [],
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
        "reading_viewport": {"locator": 1} if material_id else None,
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
    app: Any, *, text: str, session_id: str | None, attachment: dict | None, material_id: str
) -> dict[str, Any]:
    if _WS["base"]:
        return await _run_turn_ws(
            text=text, session_id=session_id, attachment=attachment, material_id=material_id
        )
    request: dict[str, Any] = {
        "content": text,
        "capability": "chat",
        "tools": list(_ENABLED_TOOLS),
        "session_id": session_id,
    }
    if attachment:
        request["attachments"] = [attachment]
    if material_id:
        request["reading_material_id"] = material_id
        request["reading_viewport"] = {"locator": 1}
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
    *, text: str, session_id: str | None, attachment: dict | None, material_id: str
) -> dict[str, Any]:
    events = _ws_events(_browser_payload(text, session_id, attachment, material_id))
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


async def _consume(events: Any) -> tuple[list, list, list, list, dict[str, str]]:
    calls: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    answer: list[str] = []
    errors: list[str] = []
    meta: dict[str, str] = {}
    async for event in events:
        kind = str(event.get("type") or "")
        md = event.get("metadata") or {}
        if event.get("session_id") and not meta.get("session_id"):
            meta["session_id"] = str(event["session_id"])
        if event.get("turn_id") and not meta.get("turn_id"):
            meta["turn_id"] = str(event["turn_id"])
        if kind == "tool_call":
            calls.append(
                {"tool": event.get("content"), "args": md.get("args"), "stage": event.get("stage")}
            )
        elif kind == "tool_result":
            reader = _find_reader_meta(md) or {}
            anchor = reader.get("anchor") if isinstance(reader.get("anchor"), dict) else {}
            results.append(
                {
                    "tool": md.get("tool"),
                    "stage": event.get("stage"),
                    "text": str(event.get("content") or "")[:300],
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
            answer.append(str(event.get("content") or ""))
        elif kind == "error":
            errors.append(str(event.get("content") or ""))
        elif kind == "done":
            break
    return calls, results, answer, errors, meta


def _summarise(
    *,
    session_id: str,
    text: str,
    requests: list[dict[str, Any]],
    calls: list,
    results: list,
    answer: list,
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
        "answer": "".join(answer)[:200],
        "answer_full": "".join(answer),
        "errors": errors,
        "_requests": requests,
    }


def judge(case: dict[str, Any], turns: list[dict[str, Any]]) -> dict[str, Any]:
    last = turns[-1]
    reader_results = [r for r in last["tool_results"] if r["tool"] in OPENING_TOOLS]
    if case["expect"] is None:
        opened = [r for t in turns for r in t["tool_results"] if r["tool"] in OPENING_TOOLS]
        panel = any(r["reader_action"].get("presentation") in PANEL_PRESENTATIONS for r in opened)
        reads = [c["tool"] for t in turns for c in t["tool_calls"] if c["tool"] in READ_TOOLS]
        return {
            "pass": not opened,
            "panel": panel,
            "reader_tools": [r["tool"] for r in opened],
            "read_tools": reads,
        }
    wanted, page = case["expect"]
    shown = [r for r in reader_results if r["tool"] in READER_TOOLS]
    wrong = [
        r
        for r in shown
        if r["reader_action"].get("verified") is not True
        or r["reader_action"].get("locator") != page
    ]
    hits = [
        r
        for r in reader_results
        if r["tool"] in wanted
        and r["reader_action"].get("locator") == page
        and r["reader_action"].get("verified") is True
        and (not case.get("emphasis") or r["reader_action"].get("emphasis") == case["emphasis"])
    ]
    return {
        "pass": bool(hits),
        "by": (hits[0].get("origin") or "model") if hits else "",
        "wrong_page": bool(wrong),
        "contradiction": bool(_CONTRADICTION.search(last.get("answer_full") or "")),
        "reader_tools": [r["tool"] for r in reader_results],
    }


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
    page = case["expect"][1] if case["expect"] else None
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
            final["reader_action"].get("locator") == page
            if final is not None and page is not None
            else None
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


def _aggregate(cases: list[dict[str, Any]]) -> dict[str, Any]:
    dims = [c["dimensions"] for c in cases]
    flags = ("detour", "redirected", "panel", "answer_denies", "contradiction_suspect")
    return {
        "cases": len(dims),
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


async def main_async(args: argparse.Namespace) -> int:
    install_instrumentation()
    import deeptutor

    print(f"code_root={Path(deeptutor.__file__).parent}", flush=True)
    from deeptutor.app.facade import DeepTutorApp
    from deeptutor.services.workspace.context import current_workspace_id, workspace_context

    app = DeepTutorApp()
    _WS["base"] = args.server.rstrip("/")
    _WS["trace_dir"] = Path(args.trace_dir) if args.trace_dir else None
    pdf = Path(args.pdf)
    data = base64.b64encode(pdf.read_bytes()).decode("ascii")
    _ENABLED_TOOLS[:] = [name.strip() for name in args.tools.split(",") if name.strip()]
    if args.prompt:
        for case in CASES:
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
        await run_turn(app, text="Hello.", session_id=None, attachment=None, material_id="")
        _DRY["on"] = bool(args.dry)
        if args.warmup_only:
            print("warm-up done", flush=True)
            return 0
    runs = [
        (case, rep)
        for case in CASES
        if not wanted or case["id"] in wanted
        for rep in range(1, args.repeat + 1)
    ]
    for case, rep in runs:
        tag = case["id"] if args.repeat == 1 else f"{case['id']}#{rep}"
        with workspace_context(current_workspace_id()):
            _clear_annotations(pdf)
        session_id: str | None = None
        attachment_id = ""
        turns: list[dict[str, Any]] = []
        for text, attach, explicit in case["turns"]:
            attachment = (
                {
                    "type": "file",
                    "base64": data,
                    "filename": pdf.name,
                    "mime_type": "application/pdf",
                    "id": uuid.uuid4().hex[:12],
                }
                if attach
                else None
            )
            if attachment:
                attachment_id = attachment["id"]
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
                attachment=attachment,
                material_id=material_id,
            )
            result["seconds"] = round(time.monotonic() - started, 1)
            session_id = result["session_id"]
            report["turns"] += 0 if args.dry else 1
            requests = result.pop("_requests")
            if not args.dry:
                report["llm_requests"] += len(requests)
            (dump_dir / f"{tag.replace('#', '_r')}_turn{len(turns) + 1}.json").write_text(
                json.dumps(requests, indent=1, default=str), encoding="utf-8"
            )
            turns.append(result)
        verdict = judge(case, turns)
        report["cases"].append(
            {
                "id": tag,
                "case": case["id"],
                "tier": case.get("tier", 3),
                **verdict,
                "dimensions": dimensions(case, turns),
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
            + "  answer_calls="
            + ",".join(c["tool"] for c in last["tool_calls"] if c["stage"] != PREPASS_STAGE)
            + " prepass_calls="
            + ",".join(c["tool"] for c in last["tool_calls"] if c["stage"] == PREPASS_STAGE)
            + "  reader="
            + json.dumps([r["reader_action"] for r in last["tool_results"] if r["reader_action"]]),
            flush=True,
        )
        print(_dimension_line(report["cases"][-1]["dimensions"]), flush=True)
    report["aggregate"] = _aggregate(report["cases"])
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
    parser.add_argument("--out", required=True, help="summary JSON; request dumps go beside it")
    parser.add_argument("--dry", action="store_true", help="record requests, send nothing")
    parser.add_argument("--cases", default="", help="comma-separated case ids (default: all)")
    parser.add_argument("--repeat", type=int, default=1, help="runs per selected case")
    parser.add_argument(
        "--tools",
        default="",
        help="comma-separated user-enabled tools, as the web client sends (default: none)",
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
    os.environ["DEEPTUTOR_HOME"] = str(Path(args.home).resolve())
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
