"""The next-turn line built from draw receipts (milestone 2, criteria 6 and 7).

A chat turn's system block names a mark from the session's immediately
previous turn that was never seen and whose latest receipt says ``hidden``,
``held`` or ``failed``. Seen targets, unconfirmed ones (no receipt) and older
turns produce nothing.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from deeptutor.capabilities.reading import MATERIAL_ID_KEY, ReadingCapability
from deeptutor.capabilities.reading.receipt_lines import line_for
from deeptutor.core.context import TurnRuntimeContext, UnifiedContext
from deeptutor.core.stream import StreamEvent, StreamEventType
from deeptutor.reading import ReadingStore
from deeptutor.reading.receipts import ReceiptStore
from deeptutor.runtime.stream_bus import StreamBus
from deeptutor.services.path_service import PathService
from deeptutor.services.session import get_sqlite_session_store

pymupdf = pytest.importorskip("pymupdf")

PAGES = [
    "Chapter one. Memory has several kinds.",
    "Episodic memory is the memory of personally experienced events.",
    "Semantic memory is general knowledge about the world.",
]
MARK = "from your last answer was not seen"


@pytest.fixture
def mid(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    PathService.reset_instance()
    source = tmp_path / "memory.pdf"
    doc = pymupdf.open()
    for body in PAGES:
        doc.new_page().insert_textbox(pymupdf.Rect(50, 50, 545, 780), body, fontsize=11)
    doc.save(source)
    doc.close()
    yield ReadingStore().ingest(source).material_id
    PathService.reset_instance()


def _target(mid: str, locator: int, anchored: bool = True) -> str:
    revision = ReadingStore().manifest(mid).revision
    return f"{mid}@{revision}#{locator}" + (":0-20" if anchored else "")


def _event(target: str) -> dict[str, Any]:
    tool = {"reader_action": "goto", "verified": True, "target_id": target}
    return StreamEvent(
        type=StreamEventType.TOOL_RESULT,
        source="chat",
        content="Marked.",
        metadata={"tool": "reader_goto", "trace_kind": "tool_result", "tool_metadata": tool},
    ).to_dict()


async def _turn(store, session_id: str, *targets: str) -> str:
    turn_id = str((await store.create_turn(session_id, "chat"))["id"])
    for target in targets:
        await store.append_turn_event(turn_id, _event(target))
    message_id = await store.add_message(session_id, "assistant", "answer", capability="chat")
    await store.link_turn_message(turn_id, message_id)
    await store.update_turn_status(turn_id, "completed")
    return turn_id


def _block(session_id: str, turn_id: str, mid: str) -> str:
    capability = ReadingCapability()
    context = UnifiedContext(
        session_id=session_id,
        user_message="And what about the next part?",
        metadata={MATERIAL_ID_KEY: mid},
        runtime=TurnRuntimeContext(turn_id=turn_id),
    )

    async def run() -> str:
        await capability.pre_loop(context, StreamBus())
        block = capability.system_block(context, language="en", prompts={})
        return block.content if block is not None else ""

    return asyncio.run(run())


def _lines(block: str) -> list[str]:
    return [line for line in block.splitlines() if MARK in line]


def test_a_hidden_mark_never_seen_gives_exactly_one_line(mid) -> None:
    store = get_sqlite_session_store()
    sid = asyncio.run(store.create_session())["id"]
    hidden, unconfirmed = _target(mid, 2), _target(mid, 3)
    previous = asyncio.run(_turn(store, sid, hidden, unconfirmed))
    receipts = ReceiptStore()
    receipts.record(sid, target_id=hidden, surface="peek", state="drawn", turn_id=previous)
    receipts.record(sid, target_id=hidden, surface="panel", state="hidden")
    lines = _lines(_block(sid, "turn_current", mid))
    assert lines == [
        "Your mark on page 2 from your last answer was not seen: the document view was "
        "hidden (minimised, closed or behind another tab)."
    ]


def test_a_seen_target_gives_no_line(mid) -> None:
    store = get_sqlite_session_store()
    sid = asyncio.run(store.create_session())["id"]
    target = _target(mid, 2)
    previous = asyncio.run(_turn(store, sid, target))
    receipts = ReceiptStore()
    receipts.record(sid, target_id=target, surface="peek", state="visible", turn_id=previous)
    # The user minimised the panel later: seen once is seen.
    receipts.record(sid, target_id=target, surface="panel", state="hidden")
    assert _lines(_block(sid, "turn_current", mid)) == []


def test_no_receipts_give_no_line_and_never_touch_the_session_store(mid, monkeypatch) -> None:
    store = get_sqlite_session_store()
    sid = asyncio.run(store.create_session())["id"]
    asyncio.run(_turn(store, sid, _target(mid, 2)))
    import deeptutor.services.session as session_services

    def refuse():
        raise AssertionError("the session store was read for a session without receipts")

    monkeypatch.setattr(session_services, "get_session_store", refuse)
    from deeptutor.capabilities.reading import receipt_lines

    context = UnifiedContext(session_id=sid, metadata={MATERIAL_ID_KEY: mid})
    assert asyncio.run(receipt_lines.previous_turn_lines(context)) == []
    assert _lines(_block(sid, "turn_current", mid)) == []


def test_a_receipt_from_two_turns_back_gives_no_line(mid) -> None:
    store = get_sqlite_session_store()
    sid = asyncio.run(store.create_session())["id"]
    old = _target(mid, 2)
    two_back = asyncio.run(_turn(store, sid, old))
    ReceiptStore().record(sid, target_id=old, surface="peek", state="failed", turn_id=two_back)
    ReceiptStore().record(sid, target_id=old, surface="panel", state="hidden")
    asyncio.run(_turn(store, sid))  # the previous turn marked nothing
    assert _lines(_block(sid, "turn_current", mid)) == []


def test_the_same_passage_marked_again_is_judged_by_its_latest_turn(mid) -> None:
    store = get_sqlite_session_store()
    sid = asyncio.run(store.create_session())["id"]
    target = _target(mid, 2)
    asyncio.run(_turn(store, sid, target))
    ReceiptStore().record(sid, target_id=target, surface="panel", state="visible")
    asyncio.run(_turn(store, sid, target))
    ReceiptStore().record(sid, target_id=target, surface="panel", state="held")
    assert len(_lines(_block(sid, "turn_current", mid))) == 1


def test_lines_come_from_the_enum_and_the_server_page(mid) -> None:
    both = line_for(_target(mid, 3, anchored=False), ("held", "failed"))
    assert both == (
        "Your jump to page 3 from your last answer was not seen: the page could not be drawn; "
        "and the user was reading elsewhere in the document, so the reader did not move to it."
    )
    assert line_for(_target(mid, 99), ("hidden",)) == ""
    assert line_for("not a target", ("hidden",)) == ""
