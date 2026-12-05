import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import sessions
from deeptutor.runtime.coordination.memory import MemoryCoordinator
from deeptutor.runtime.coordination.redis import CoordinationUnavailableError, RedisCoordinator
from deeptutor.services.session import SQLiteSessionStore


def event(seq, **fields):
    return {
        "seq": seq,
        "turn_id": "turn",
        "type": "content",
        "timestamp": 1.0,
        "content": str(seq),
        **fields,
    }


@pytest.fixture
def endpoint(monkeypatch):
    turn = {"id": "turn", "session_id": "session", "status": "running", "capability": "chat"}
    store = SimpleNamespace(
        get_session_with_messages=AsyncMock(
            return_value={"id": "session", "messages": [], "active_turns": [turn]}
        ),
        list_orphaned_failed_turns=AsyncMock(return_value=[]),
        get_turn=AsyncMock(return_value=turn),
    )
    coordinator = SimpleNamespace(
        read_event_prefix=AsyncMock(return_value=[event(1), event(2, type="done")])
    )
    monkeypatch.setattr(sessions, "get_session_store", lambda: store)
    app = FastAPI()
    app.state.application_container = SimpleNamespace(
        turns=SimpleNamespace(coordinator=coordinator)
    )
    app.include_router(sessions.router, prefix="/api/sessions")
    with TestClient(app) as client:
        yield client, store, coordinator


def test_opt_in_exposes_only_the_contiguous_nonterminal_wire_prefix(endpoint):
    client, store, coordinator = endpoint
    assert "checkpoint_events" not in client.get("/api/sessions/session").json()["active_turns"][0]
    coordinator.read_event_prefix.assert_not_awaited()
    response = client.get("/api/sessions/session?include_active_checkpoint=true")
    frames = response.json()["active_turns"][0]["checkpoint_events"]
    assert [(f["turn_id"], f["session_id"], f["seq"], f["protocol_version"]) for f in frames] == [
        ("turn", "session", 1, "2.0")
    ]
    assert frames[0]["metadata"]["execution_kind"] == "conversation"
    store.get_turn.assert_awaited_once_with("turn")


@pytest.mark.parametrize(
    "rows",
    [
        [event(2)],
        [event(1), event(3)],
        [event(1, turn_id="other")],
        [event(1, session_id="other")],
        [event(1, metadata={"session_id": "other"})],
        [event(1, metadata={"turn_id": "other"})],
        [event(1, protocol_version="1.0")],
        [event(1, metadata={"execution_kind": "explanation_narration"})],
        [event(1, content="x" * 200_000)],
    ],
)
def test_invalid_or_oversize_checkpoint_falls_back(endpoint, rows):
    client, _, coordinator = endpoint
    coordinator.read_event_prefix.return_value = rows
    reply = client.get("/api/sessions/session?include_active_checkpoint=true")
    assert reply.status_code == 200 and reply.json()["active_turns"][0]["checkpoint_events"] == []


def test_store_must_authorize_the_exact_live_turn_before_coordinator_read(endpoint):
    client, store, coordinator = endpoint
    store.get_turn.return_value = {
        "id": "turn",
        "session_id": "other",
        "capability": "chat",
        "status": "running",
    }
    assert (
        client.get("/api/sessions/session?include_active_checkpoint=true").json()["active_turns"][
            0
        ]["checkpoint_events"]
        == []
    )
    coordinator.read_event_prefix.assert_not_awaited()
    store.get_session_with_messages.return_value = None
    assert client.get("/api/sessions/missing?include_active_checkpoint=true").status_code == 404
    coordinator.read_event_prefix.assert_not_awaited()


def test_unavailable_coordinator_leaves_history_available(endpoint):
    client, _, coordinator = endpoint
    coordinator.read_event_prefix.side_effect = CoordinationUnavailableError("offline")
    assert (
        client.get("/api/sessions/session?include_active_checkpoint=true").json()["active_turns"][
            0
        ]["checkpoint_events"]
        == []
    )


@pytest.mark.asyncio
async def test_coordinators_read_only_the_requested_prefix():
    memory = MemoryCoordinator()
    for seq in range(1, 4):
        await memory.publish_event("turn", event(seq))
    assert [row["seq"] for row in await memory.read_event_prefix("turn", 2)] == [1, 2]
    client = AsyncMock()
    client.xrange.return_value = [(b"1-0", {b"seq": b"1", b"payload": b'{"seq":1}'})]
    redis = RedisCoordinator("", client=client)
    assert await redis.read_event_prefix("turn", 2) == [{"seq": 1}]
    assert client.xrange.await_args.kwargs["count"] == 2


def test_session_detail_reads_real_live_events_and_leaves_the_journal_untouched(
    tmp_path, monkeypatch
):
    store = SQLiteSessionStore(tmp_path / "chat.db")
    runtime = MemoryCoordinator()
    session = asyncio.run(store.ensure_session(None))
    turn = asyncio.run(store.begin_turn(session["id"], capability="chat"))
    for seq in range(1, 68):
        asyncio.run(
            runtime.publish_event(
                turn["id"],
                event(
                    seq,
                    turn_id=turn["id"],
                    metadata={"model_turn": "private-counter", "session_id": session["id"]},
                ),
            )
        )
    monkeypatch.setattr(sessions, "get_session_store", lambda: store)
    app = FastAPI()
    app.state.application_container = SimpleNamespace(turns=SimpleNamespace(coordinator=runtime))
    app.include_router(sessions.router, prefix="/api/sessions")
    route = f"/api/sessions/{session['id']}"
    with TestClient(app) as client:
        assert "checkpoint_events" not in client.get(route).json()["active_turns"][0]
        frames = client.get(route, params={"include_active_checkpoint": True}).json()[
            "active_turns"
        ][0]["checkpoint_events"]
        assert [f["seq"] for f in frames] == list(range(1, 65))
        assert all(
            f["session_id"] == session["id"] and "model_turn" not in f["metadata"] for f in frames
        )
        assert "checkpoint_events" not in client.get(route).json()["active_turns"][0]
    assert (asyncio.run(runtime.read_events(turn["id"])))[-1]["metadata"][
        "model_turn"
    ] == "private-counter"


def test_checkpoint_stops_before_a_terminal_error_or_budget_cut(endpoint):
    client, _, coordinator = endpoint
    route = "/api/sessions/session?include_active_checkpoint=true"
    for stop in (
        event(2, type="error", metadata={"turn_terminal": True}),
        event(2, metadata={"label": "文" * 65_536}),
    ):
        coordinator.read_event_prefix.return_value = [event(1), stop, event(3)]
        assert [
            f["seq"] for f in client.get(route).json()["active_turns"][0]["checkpoint_events"]
        ] == [1]
