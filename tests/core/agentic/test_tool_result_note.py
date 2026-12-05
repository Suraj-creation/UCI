"""The dispatcher's optional result note, and the pipeline hook that feeds it.

A capability may know something a tool cannot (a chat-attached document is a
binary file to ``workspace_search``). The note is appended to the text the model
reads and the trace shows; the tool's metadata is never touched, and a failing
note leaves the result exactly as the tool returned it.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest

from deeptutor.agents.chat.agentic_pipeline import AgenticChatPipeline
from deeptutor.core.context import UnifiedContext
from deeptutor.core.stream import StreamEventType
from deeptutor.core.tool_protocol import ToolResult
from deeptutor.runtime.agentic.tool_dispatch import dispatch_tool_calls
from deeptutor.runtime.stream_bus import StreamBus

META = {"workspace_id": "w1", "matches": [], "scanned_entries": 727}
BODY = json.dumps({"matches": [], "scanned_entries": 727})


class _Registry:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def execute(self, name: str, **kwargs: Any) -> ToolResult:
        kwargs.pop("event_sink", None)
        self.calls.append((name, kwargs))
        return ToolResult(content=BODY, metadata=dict(META))


async def _dispatch(result_note=None, calls=None):
    bus = StreamBus()
    events = []

    async def _collect():
        async for event in bus.subscribe():
            events.append(event)

    consumer = asyncio.create_task(_collect())
    await asyncio.sleep(0)
    outcome = await dispatch_tool_calls(
        tool_calls=calls
        or [{"id": "c1", "name": "workspace_search", "arguments": json.dumps({"query": "Bayes"})}],
        context=UnifiedContext(session_id="s1", user_message="hi"),
        stream=bus,
        source="chat",
        stage="exploring",
        iteration_index=0,
        registry=_Registry(),
        result_note=result_note,
    )
    await bus.close()
    await consumer
    return outcome, [e for e in events if e.type == StreamEventType.TOOL_RESULT]


@pytest.mark.asyncio
async def test_note_reaches_the_model_and_the_trace_but_not_the_metadata() -> None:
    seen: list[tuple[str, dict[str, Any], dict[str, Any]]] = []

    async def note(name, args, result):
        seen.append((name, args, result))
        return "Attached document: page 2 has it."

    outcome, results = await _dispatch(note)

    content = outcome.tool_messages[0]["content"]
    assert content == f"{BODY}\n\nAttached document: page 2 has it."
    assert results[0].content == content
    assert outcome.tool_metadata_by_id["c1"] == META
    assert results[0].metadata["tool_metadata"] == META
    assert seen[0][0] == "workspace_search" and seen[0][1]["query"] == "Bayes"


@pytest.mark.asyncio
async def test_no_note_leaves_the_result_alone() -> None:
    async def note(_name, _args, _result):
        return None

    outcome, _ = await _dispatch(note)
    assert outcome.tool_messages[0]["content"] == BODY


@pytest.mark.asyncio
async def test_a_raising_note_leaves_the_result_unchanged() -> None:
    async def note(_name, _args, _result):
        raise RuntimeError("boom")

    outcome, results = await _dispatch(note)
    assert outcome.tool_messages[0]["content"] == BODY
    assert results[0].content == BODY
    assert outcome.tool_metadata_by_id["c1"] == META


@pytest.mark.asyncio
async def test_duplicate_calls_are_not_noted_twice() -> None:
    noted: list[str] = []

    async def note(name, _args, _result):
        noted.append(name)
        return "note"

    call = {"name": "workspace_search", "arguments": json.dumps({"query": "Bayes"})}
    outcome, _ = await _dispatch(note, calls=[{"id": "c1", **call}, {"id": "c2", **call}])
    assert noted == ["workspace_search"]
    assert "duplicate" in outcome.tool_messages[1]["content"]


class _Cap:
    def __init__(self, name: str, reply: Any = None, raises: bool = False) -> None:
        self.name = name
        self.reply = reply
        self.raises = raises
        self.calls: list[str] = []

    async def tool_result_note(self, tool_name, kwargs, result, context):
        self.calls.append(tool_name)
        if self.raises:
            raise RuntimeError("boom")
        return self.reply


@pytest.mark.asyncio
async def test_pipeline_joins_capability_notes_and_skips_a_failing_hook(monkeypatch) -> None:
    pipeline = AgenticChatPipeline(language="en")
    caps = (
        _Cap("broken", raises=True),
        _Cap("silent"),
        _Cap("a", reply="first"),
        _Cap("b", reply="second"),
        object(),  # a capability without the hook
    )
    monkeypatch.setattr(pipeline, "_active_loop_capabilities", lambda _ctx: caps)
    ctx = UnifiedContext(session_id="s1", user_message="hi")

    note = await pipeline._capability_tool_result_note(ctx, "workspace_search", {}, {})
    assert note == "first\n\nsecond"
    assert caps[0].calls == ["workspace_search"]


@pytest.mark.asyncio
async def test_pipeline_note_is_none_without_capabilities(monkeypatch) -> None:
    pipeline = AgenticChatPipeline(language="en")
    monkeypatch.setattr(pipeline, "_active_loop_capabilities", lambda _ctx: ())
    ctx = UnifiedContext(session_id="s1", user_message="hi")
    assert await pipeline._capability_tool_result_note(ctx, "workspace_search", {}, {}) is None


@pytest.mark.asyncio
async def test_pipeline_dispatch_wires_the_hook(monkeypatch) -> None:
    pipeline = AgenticChatPipeline(language="en")
    registry = _Registry()
    pipeline.registry = registry
    monkeypatch.setattr(
        pipeline, "_active_loop_capabilities", lambda _ctx: (_Cap("reading", reply="NOTE"),)
    )
    monkeypatch.setattr(pipeline, "_augment_tool_kwargs", lambda _n, kwargs, _c: kwargs)
    bus = StreamBus()
    outcome = await pipeline._dispatch_tool_calls(
        tool_calls=[
            {"id": "c1", "name": "workspace_search", "arguments": json.dumps({"query": "q"})}
        ],
        context=UnifiedContext(session_id="s1", user_message="hi"),
        stream=bus,
        iteration_index=0,
    )
    await bus.close()
    assert outcome.tool_messages[0]["content"] == f"{BODY}\n\nNOTE"
    assert outcome.tool_metadata_by_id["c1"] == META
