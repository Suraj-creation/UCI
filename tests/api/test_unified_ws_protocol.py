from __future__ import annotations

from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import auth, unified_ws


class _Turns:
    def __init__(self) -> None:
        self.cancelled: list[tuple[str, str]] = []

    async def cancel_turn(self, turn_id: str, *, command_id: str) -> bool:
        self.cancelled.append((turn_id, command_id))
        return True

    async def check_active_turn(self, _session_id: str) -> dict[str, str]:
        return {"turn_id": "turn-1", "status": "recovering", "owner_id": "worker-b"}


def test_invalid_derived_start_preserves_its_submission_and_purpose(protocol_client):
    client, _turns = protocol_client
    with client.websocket_connect("/ws") as socket:
        socket.send_json(
            {
                "type": "start_turn",
                "protocol_version": "2.0",
                "content": "",
                "session_id": "source",
                "client_submission_id": "derived-invalid",
                "persist_user_message": False,
                "explanation_request": {"invalid": True},
            }
        )
        event = socket.receive_json()
    assert event["type"] == "protocol_error"
    assert event["execution_kind"] == "explanation_narration"
    assert event["client_submission_id"] == "derived-invalid"


def test_derived_source_rejection_is_a_scoped_protocol_error(protocol_client):
    client, turns = protocol_client

    async def rejected(_payload):
        raise ValueError("Narration source revision changed")

    turns.start_turn = rejected
    with client.websocket_connect("/ws") as socket:
        socket.send_json(
            {
                "type": "start_turn",
                "protocol_version": "2.0",
                "content": "",
                "session_id": "source",
                "client_submission_id": "derived-rejected",
                "persist_user_message": False,
                "explanation_request": {
                    "source_message_id": 2,
                    "source_revision": "a" * 64,
                    "unit_id": "0-abcd1234",
                    "unit_hash": "b" * 64,
                    "branch_leaf_message_id": 2,
                    "question_message_id": 1,
                    "language": "en",
                },
            }
        )
        event = socket.receive_json()
    assert event["type"] == "protocol_error"
    assert event["execution_kind"] == "explanation_narration"
    assert event["client_submission_id"] == "derived-rejected"
    assert event["turn_id"] == ""


@pytest.fixture
def protocol_client(monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, _Turns]:
    turns = _Turns()

    async def allow(_ws):
        return None

    monkeypatch.setattr(auth, "ws_require_auth", allow)
    app = FastAPI()
    app.state.application_container = SimpleNamespace(turns=turns)
    app.include_router(unified_ws.router)
    return TestClient(app), turns


def test_ws_rejects_missing_and_future_protocol_versions(protocol_client) -> None:
    client, _turns = protocol_client
    with client.websocket_connect("/ws") as socket:
        socket.send_json({"type": "ping"})
        missing = socket.receive_json()
        socket.send_json({"type": "ping", "protocol_version": "3.0"})
        future = socket.receive_json()

    for frame in (missing, future):
        assert frame == {
            "type": "protocol_error",
            "error_code": "unsupported_protocol_version",
            "message": "Unsupported or missing protocol_version; expected 2.0.",
            "retryable": False,
            "session_id": "",
            "turn_id": "",
            "protocol_version": "2.0",
        }


def test_ws_versions_heartbeats_active_state_and_command_ack(protocol_client) -> None:
    client, turns = protocol_client
    with client.websocket_connect("/ws") as socket:
        socket.send_json({"type": "ping", "protocol_version": "2.0"})
        assert socket.receive_json() == {"type": "pong", "protocol_version": "2.0"}

        socket.send_json(
            {
                "type": "check_active_turn",
                "session_id": "session-1",
                "protocol_version": "2.0",
            }
        )
        assert socket.receive_json() == {
            "type": "active_turn_info",
            "turn_id": "turn-1",
            "status": "recovering",
            "owner_id": "worker-b",
            "protocol_version": "2.0",
        }

        socket.send_json(
            {
                "type": "cancel_turn",
                "turn_id": "turn-1",
                "command_id": "cancel-1",
                "protocol_version": "2.0",
            }
        )
        assert socket.receive_json() == {
            "type": "command_ack",
            "command_id": "cancel-1",
            "command_type": "cancel_turn",
            "accepted": True,
            "turn_id": "turn-1",
            "error_code": "",
            "message": "",
            "protocol_version": "2.0",
        }

    assert turns.cancelled == [("turn-1", "cancel-1")]


def test_ws_requires_command_ids_for_retryable_mutations(protocol_client) -> None:
    client, turns = protocol_client
    with client.websocket_connect("/ws") as socket:
        socket.send_json(
            {
                "type": "cancel_turn",
                "turn_id": "turn-1",
                "protocol_version": "2.0",
            }
        )
        frame = socket.receive_json()

    assert frame["type"] == "protocol_error"
    assert frame["error_code"] == "invalid_command"
    assert frame["protocol_version"] == "2.0"
    assert turns.cancelled == []


def test_ws_reports_named_retryable_admission_conflict(protocol_client) -> None:
    from deeptutor.services.session.protocol import ActiveTurnConflict

    client, turns = protocol_client

    async def busy(_payload):
        raise ActiveTurnConflict("Conversation is busy", turn_id="older-turn")

    turns.start_turn = busy
    with client.websocket_connect("/ws") as socket:
        socket.send_json(
            {
                "type": "start_turn",
                "content": "Newest question",
                "session_id": "session-1",
                "client_submission_id": "newest",
                "explanation_intent": {
                    "experience_id": "experience",
                    "intent_id": "newest",
                    "epoch": 2,
                },
                "protocol_version": "2.0",
            }
        )
        frame = socket.receive_json()
    assert frame["error_code"] == "active_turn_conflict"
    assert frame["retryable"] is True
    assert frame["session_id"] == "session-1"
    assert frame["client_submission_id"] == "newest"


def test_ws_keeps_legacy_busy_error_code_without_guarded_opt_in(protocol_client) -> None:
    from deeptutor.services.session.protocol import ActiveTurnConflict

    client, turns = protocol_client

    async def busy(_payload):
        raise ActiveTurnConflict("Conversation is busy", turn_id="older-turn")

    turns.start_turn = busy
    with client.websocket_connect("/ws") as socket:
        socket.send_json(
            {
                "type": "start_turn",
                "content": "Ordinary question",
                "client_submission_id": "legacy",
                "protocol_version": "2.0",
            }
        )
        frame = socket.receive_json()
    assert frame["error_code"] == "start_turn_rejected"
    assert frame["retryable"] is True


def test_ws_reports_scoped_derived_busy_without_claiming_admission(protocol_client) -> None:
    from deeptutor.services.session.protocol import ActiveTurnConflict

    client, turns = protocol_client

    async def busy(_payload):
        raise ActiveTurnConflict("Completed source owner is still tearing down")

    turns.start_turn = busy
    with client.websocket_connect("/ws") as socket:
        socket.send_json(
            {
                "type": "start_turn",
                "protocol_version": "2.0",
                "content": "",
                "session_id": "source",
                "client_submission_id": "derived-busy",
                "persist_user_message": False,
                "explanation_request": {
                    "source_message_id": 2,
                    "source_revision": "a" * 64,
                    "unit_id": "0-abcd1234",
                    "unit_hash": "b" * 64,
                    "branch_leaf_message_id": 2,
                    "question_message_id": 1,
                    "language": "en",
                },
            }
        )
        frame = socket.receive_json()
    assert frame["error_code"] == "active_turn_conflict"
    assert frame["retryable"] is True
    assert frame["client_submission_id"] == "derived-busy"
    assert frame["session_id"] == "source"
    assert frame["execution_kind"] == "explanation_narration"
    assert frame["turn_id"] == ""
