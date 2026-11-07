"""Live figure writer through a real turn: the figure is stored with the reply and sent on DONE."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from deeptutor.core.stream import StreamEvent, StreamEventType
from deeptutor.services.config import runtime_settings
from deeptutor.services.config.runtime_settings import DEFAULT_SYSTEM_SETTINGS
from deeptutor.services.llm.factory import CompletionReceipt
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.session.turn_runtime import TurnRuntimeManager

CONTENT = json.loads(
    (Path(__file__).parents[2] / "fixtures" / "lesson_figure_cases.json").read_text(
        encoding="utf-8"
    )
)["contents"]["c5"]
PROPOSAL = {
    "unit_id": "1-6705da59",
    "title": "How a plant makes food",
    "plan": {
        "nodes": [
            {"id": "le", "label": "Light energy", "column": 0},
            {"id": "c", "label": "Chloroplast", "column": 1},
        ],
        "edges": [{"from": "le", "to": "c"}],
    },
}


async def _run_turn(monkeypatch, tmp_path, *, figures_flag: bool, completion, stop_when=None):
    flags = {**DEFAULT_SYSTEM_SETTINGS["lesson_experience"], "figures": figures_flag}
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: dict(flags))
    monkeypatch.setattr("deeptutor.services.llm.factory.complete_with_config_receipt", completion)

    class FakeContextBuilder:
        def __init__(self, *_args, **_kwargs) -> None:
            pass

        async def build(self, **_kwargs):
            return SimpleNamespace(
                conversation_history=[],
                conversation_summary="",
                context_text="",
                token_count=0,
                budget=0,
            )

    class FakeOrchestrator:
        async def handle(self, _context):
            yield StreamEvent(
                type=StreamEventType.CONTENT,
                source="chat",
                stage="responding",
                content=CONTENT,
                metadata={"call_kind": "llm_final_response"},
            )
            yield StreamEvent(type=StreamEventType.DONE, source="chat")

    async def noop_emit(_event):
        return None

    monkeypatch.setattr("deeptutor.services.llm.config.get_llm_config", lambda: SimpleNamespace())
    monkeypatch.setattr(
        "deeptutor.services.session.context_builder.ContextBuilder", FakeContextBuilder
    )
    monkeypatch.setattr("deeptutor.runtime.orchestrator.ChatOrchestrator", FakeOrchestrator)
    monkeypatch.setattr(
        "deeptutor.services.memory.get_memory_store",
        lambda: SimpleNamespace(read_l3_concat=lambda: "", emit=noop_emit),
    )
    store = SQLiteSessionStore(tmp_path / "figures.db")
    runtime = TurnRuntimeManager(store)
    session = await store.create_session("lesson")
    await store.update_session_preferences(session["id"], {"lesson_mode": True})
    _, turn = await runtime.start_turn(
        {
            "type": "start_turn",
            "content": "teach me photosynthesis step by step",
            "session_id": session["id"],
            "capability": "chat",
            "tools": [],
            "knowledge_bases": [],
            "attachments": [],
            "language": "en",
            "config": {},
        }
    )
    if stop_when is not None:
        # The learner presses Stop once the figure call is under way.
        await asyncio.wait_for(stop_when.wait(), 10)
        await runtime.cancel_turn(turn["id"])
    events = [event async for event in runtime.subscribe_turn(turn["id"], after_seq=0)]
    done = next(e for e in events if e["type"] == "done")
    reply = (await store.get_messages(session["id"]))[-1]
    return done.get("metadata") or {}, reply


def _completion(content=None, exc=None, calls=None):
    async def complete(**kwargs):
        if calls is not None:
            calls.append(kwargs)
        if exc:
            raise exc
        return CompletionReceipt(content=content, finish_reason="stop")

    return complete


@pytest.mark.asyncio
async def test_figure_stored_with_reply_and_sent_on_done(monkeypatch, tmp_path) -> None:
    done, reply = await _run_turn(
        monkeypatch, tmp_path, figures_flag=True, completion=_completion(json.dumps(PROPOSAL))
    )
    assert reply["role"] == "assistant" and reply["metadata"]["turn_status"] == "completed"
    stored = reply["metadata"]["lesson_figures"]
    assert stored[0]["unit_id"] == "1-6705da59" and stored[0]["v"] == "fig1"
    assert done["lesson_figures"] == stored
    assert done["lesson_units"]["status"] == "ok"


@pytest.mark.asyncio
async def test_writer_failure_leaves_turn_complete_without_figures(monkeypatch, tmp_path) -> None:
    done, reply = await _run_turn(
        monkeypatch, tmp_path, figures_flag=True, completion=_completion(exc=RuntimeError("down"))
    )
    assert reply["metadata"]["turn_status"] == "completed" and reply["content"] == CONTENT.strip()
    assert "lesson_figures" not in reply["metadata"] and "lesson_figures" not in done


@pytest.mark.asyncio
async def test_flag_off_makes_no_writer_call(monkeypatch, tmp_path) -> None:
    calls: list = []
    done, reply = await _run_turn(
        monkeypatch, tmp_path, figures_flag=False, completion=_completion("{}", calls=calls)
    )
    assert calls == [] and "lesson_figures" not in reply["metadata"]
    assert done["lesson"]["stretch"] is True


@pytest.mark.asyncio
async def test_stop_during_figure_call_keeps_the_finished_answer(monkeypatch, tmp_path) -> None:
    """The text is complete before the figure call starts, so Stop only skips the figure."""
    entered = asyncio.Event()

    async def hanging(**_kwargs):
        entered.set()
        await asyncio.Event().wait()

    done, reply = await _run_turn(
        monkeypatch, tmp_path, figures_flag=True, completion=hanging, stop_when=entered
    )
    assert reply["role"] == "assistant" and reply["content"] == CONTENT.strip()
    assert reply["metadata"]["turn_status"] == "completed"
    assert "lesson_figures" not in reply["metadata"] and "lesson_figures" not in done
    assert done["lesson_units"]["status"] == "ok"
