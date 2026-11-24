"""Unified WebSocket adapter for turn execution and replayable streaming.

All mutating operations are commands on :class:`TurnApplicationService`.
Subscriptions and active-turn checks are deliberately read-only, including
when the owner worker has disappeared and leader recovery is still pending.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import TypeAdapter, ValidationError

from deeptutor.api.contracts.turn_protocol import (
    PROTOCOL_VERSION,
    ClientCommand,
    StartTurnCommand,
)
from deeptutor.services.session.protocol import ActiveTurnConflict
from deeptutor.services.workspace.models import WorkspaceError

router = APIRouter()
logger = logging.getLogger(__name__)
_CLIENT_COMMAND_ADAPTER = TypeAdapter(ClientCommand)


def _clean_answers(value: Any) -> list[dict[str, Any]] | None:
    if not isinstance(value, list):
        return None
    cleaned: list[dict[str, Any]] = []
    for entry in value:
        if not isinstance(entry, dict):
            continue
        question_id = str(entry.get("questionId") or entry.get("id") or "").strip()
        if question_id:
            cleaned.append({"questionId": question_id, "text": str(entry.get("text") or "")})
    return cleaned or None


@router.websocket("/ws")
async def unified_websocket(ws: WebSocket) -> None:
    from deeptutor.api.routers.auth import ws_auth_failed, ws_require_auth
    from deeptutor.multi_user.context import reset_current_user

    user_token = await ws_require_auth(ws)
    if user_token is ws_auth_failed:
        return

    try:
        query = getattr(ws, "query_params", {})
        guarded = "expected_principal" in query or "expected_workspace" in query
        expected_workspace = None
        if guarded:
            from deeptutor.api.routers import auth
            from deeptutor.multi_user.context import get_current_user_or_none
            from deeptutor.services.workspace.context import get_workspace_scope

            user = get_current_user_or_none()
            scope = get_workspace_scope()
            actual_principal = (
                ("user:" + user.id if auth.AUTH_ENABLED else "single-user") if user else None
            )
            fields = ("dt_workspace", "expected_principal", "expected_workspace")
            if (
                any(len(query.getlist(name)) != 1 or len(query[name]) > 256 for name in fields)
                or not query["expected_principal"]
                or query["expected_principal"] != actual_principal
                or query["dt_workspace"] != query["dt_workspace"].strip()
                or scope is None
                or scope.archived
                or query["expected_workspace"] != scope.workspace_id
            ):
                await ws.close(code=1008)
                return
            expected_workspace = scope.workspace_id
        await _serve_connection(ws, expected_workspace)
    finally:
        if user_token is not None:
            reset_current_user(user_token)


async def _serve_connection(ws: WebSocket, expected_workspace: str | None) -> None:
    from deeptutor.app.container import get_application_container

    await ws.accept()
    closed = False
    subscription_tasks: dict[str, asyncio.Task[None]] = {}

    # Resolve once after authentication. Context variables are copied into
    # subscription tasks, so the socket remains in one stable StoreScope.
    container = getattr(ws.app.state, "application_container", None)
    if container is None:
        container = get_application_container()
        await container.start()
    turns = container.turns

    async def safe_send(data: dict[str, Any]) -> None:
        nonlocal closed
        if closed:
            return
        try:
            payload = {**data, "protocol_version": PROTOCOL_VERSION}
            await ws.send_text(json.dumps(payload, ensure_ascii=False, default=str))
        except Exception:
            closed = True

    async def send_protocol_error(
        message: str,
        *,
        error_code: str,
        session_id: str = "",
        turn_id: str = "",
        retryable: bool = False,
        client_submission_id: str = "",
        execution_kind: str = "conversation",
    ) -> None:
        await safe_send(
            {
                "type": "protocol_error",
                "error_code": error_code,
                "message": message,
                "retryable": retryable,
                "session_id": session_id,
                "turn_id": turn_id,
                **({"client_submission_id": client_submission_id} if client_submission_id else {}),
                **({"execution_kind": execution_kind} if execution_kind != "conversation" else {}),
            }
        )

    async def send_error(
        content: str,
        *,
        error_code: str,
        session_id: str = "",
        turn_id: str = "",
        retryable: bool = False,
        terminal: bool = False,
        client_submission_id: str = "",
        execution_kind: str = "conversation",
    ) -> None:
        await send_protocol_error(
            content,
            error_code=error_code,
            session_id=session_id,
            turn_id=turn_id,
            retryable=retryable or terminal,
            client_submission_id=client_submission_id,
            execution_kind=execution_kind,
        )

    async def send_command_ack(
        msg: dict[str, Any],
        *,
        accepted: bool,
        error_code: str = "",
        message: str = "",
    ) -> None:
        await safe_send(
            {
                "type": "command_ack",
                "command_id": str(msg["command_id"]),
                "command_type": str(msg["type"]),
                "accepted": accepted,
                "turn_id": str(msg.get("turn_id") or ""),
                "error_code": error_code,
                "message": message,
            }
        )

    async def stop_subscription(key: str) -> None:
        task = subscription_tasks.pop(key, None)
        if task is None:
            return
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    async def subscribe_turn(
        turn_id: str, after_seq: int = 0, execution_kind: str = "conversation"
    ) -> None:
        async def _forward() -> None:
            try:
                async for event in turns.subscribe_turn(
                    turn_id, after_seq=after_seq, execution_kind=execution_kind
                ):
                    await safe_send(event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.exception("Turn subscription failed: %s", turn_id)
                await send_error(
                    str(exc),
                    error_code="subscription_failed",
                    turn_id=turn_id,
                    retryable=True,
                    execution_kind=execution_kind,
                )

        await stop_subscription(turn_id)
        subscription_tasks[turn_id] = asyncio.create_task(_forward())

    async def subscribe_session(session_id: str, after_seq: int = 0) -> None:
        async def _forward() -> None:
            try:
                async for event in turns.subscribe_session(session_id, after_seq=after_seq):
                    await safe_send(event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.exception("Session subscription failed: %s", session_id)
                await send_error(
                    str(exc),
                    error_code="subscription_failed",
                    session_id=session_id,
                    retryable=True,
                )

        key = f"session:{session_id}"
        await stop_subscription(key)
        subscription_tasks[key] = asyncio.create_task(_forward())

    try:
        while not closed:
            raw = await ws.receive_text()
            try:
                decoded = json.loads(raw)
            except json.JSONDecodeError:
                await send_protocol_error("Invalid JSON.", error_code="invalid_json")
                continue

            if not isinstance(decoded, dict):
                await send_protocol_error(
                    "WebSocket commands must be JSON objects.",
                    error_code="invalid_command",
                )
                continue
            if decoded.get("protocol_version") != PROTOCOL_VERSION:
                await send_protocol_error(
                    f"Unsupported or missing protocol_version; expected {PROTOCOL_VERSION}.",
                    error_code="unsupported_protocol_version",
                )
                continue
            try:
                command = _CLIENT_COMMAND_ADAPTER.validate_python(decoded)
            except ValidationError:
                await send_protocol_error(
                    "Command does not match the turn protocol.",
                    error_code="invalid_command",
                    client_submission_id=(str(decoded.get("client_submission_id") or "")[:100]),
                    execution_kind=(
                        "explanation_narration"
                        if decoded.get("explanation_request") is not None
                        else "conversation"
                    ),
                )
                continue

            # A continuing turn omits workspace_id to inherit its binding.
            # Filling defaults here would turn that omission into an explicit
            # null (and also turn an omitted parent into a root-branch edit).
            msg = (
                command.to_payload()
                if isinstance(command, StartTurnCommand)
                else command.model_dump(mode="python")
            )

            msg_type = msg.get("type")

            if msg_type in {"message", "start_turn"}:
                if (
                    expected_workspace is not None
                    and "workspace_id" in msg
                    and (msg["workspace_id"] or "") != expected_workspace
                ):
                    await send_error(
                        "Conversation workspace changed.",
                        error_code="start_turn_rejected",
                        session_id=str(msg.get("session_id") or ""),
                        terminal=True,
                    )
                    continue
                try:
                    _, turn = await turns.start_turn(
                        {
                            key: value
                            for key, value in msg.items()
                            if key not in {"type", "protocol_version"}
                        }
                    )
                except ActiveTurnConflict as exc:
                    await send_error(
                        str(exc),
                        error_code=(
                            "active_turn_conflict"
                            if msg.get("explanation_intent")
                            or msg.get("explanation_request") is not None
                            else "start_turn_rejected"
                        ),
                        session_id=str(msg.get("session_id") or ""),
                        retryable=True,
                        client_submission_id=str(msg.get("client_submission_id") or ""),
                        execution_kind=(
                            "explanation_narration"
                            if msg.get("explanation_request") is not None
                            else "conversation"
                        ),
                    )
                    continue
                except (
                    RuntimeError,
                    WorkspaceError,
                    ValueError,
                    PermissionError,
                    NotImplementedError,
                ) as exc:
                    await send_error(
                        str(exc),
                        error_code="start_turn_rejected",
                        session_id=str(msg.get("session_id") or ""),
                        terminal=True,
                        client_submission_id=str(msg.get("client_submission_id") or ""),
                        execution_kind=(
                            "explanation_narration"
                            if msg.get("explanation_request") is not None
                            else "conversation"
                        ),
                    )
                    continue
                await subscribe_turn(
                    turn["id"],
                    execution_kind=(
                        "explanation_narration"
                        if turn.get("capability") == "explanation_narration"
                        else "conversation"
                    ),
                )
                continue

            if msg_type == "ping":
                await safe_send({"type": "pong"})
                continue

            if msg_type in {"subscribe_turn", "resume_from"}:
                turn_id = str(msg.get("turn_id") or "").strip()
                if not turn_id:
                    await send_error("Missing turn_id.", error_code="missing_turn_id")
                    continue
                after_seq = int(
                    (msg.get("seq") if msg_type == "resume_from" else msg.get("after_seq")) or 0
                )
                await subscribe_turn(
                    turn_id,
                    after_seq=after_seq,
                    execution_kind=msg.get("execution_kind", "conversation"),
                )
                continue

            if msg_type == "subscribe_session":
                session_id = str(msg.get("session_id") or "").strip()
                if not session_id:
                    await send_error("Missing session_id.", error_code="missing_session_id")
                    continue
                await subscribe_session(session_id, after_seq=int(msg.get("after_seq") or 0))
                continue

            if msg_type == "check_active_turn":
                session_id = str(msg.get("session_id") or "").strip()
                if not session_id:
                    await send_error("Missing session_id.", error_code="missing_session_id")
                    continue
                active = await turns.check_active_turn(session_id)
                await safe_send(
                    {
                        "type": "active_turn_info",
                        "turn_id": str((active or {}).get("turn_id") or ""),
                        "status": str((active or {}).get("status") or "none"),
                        "owner_id": str((active or {}).get("owner_id") or ""),
                    }
                )
                continue

            if msg_type == "unsubscribe":
                turn_id = str(msg.get("turn_id") or "").strip()
                session_id = str(msg.get("session_id") or "").strip()
                if turn_id:
                    await stop_subscription(turn_id)
                if session_id:
                    await stop_subscription(f"session:{session_id}")
                continue

            if msg_type == "cancel_turn":
                turn_id = str(msg.get("turn_id") or "").strip()
                if not turn_id:
                    await send_error("Missing turn_id.", error_code="missing_turn_id")
                    continue
                accepted = await turns.cancel_turn(turn_id, command_id=str(msg["command_id"]))
                if not accepted:
                    await send_command_ack(
                        msg,
                        accepted=False,
                        error_code="turn_not_active",
                        message=f"Turn is not active or recoverable: {turn_id}",
                    )
                else:
                    await send_command_ack(msg, accepted=True)
                continue

            if msg_type == "submit_user_reply":
                turn_id = str(msg.get("turn_id") or "").strip()
                if not turn_id:
                    await send_error("Missing turn_id.", error_code="missing_turn_id")
                    continue
                text = msg.get("text")
                accepted = await turns.submit_user_reply(
                    turn_id,
                    text=str(text) if text is not None else None,
                    answers=_clean_answers(msg.get("answers")),
                    command_id=str(msg["command_id"]),
                )
                if not accepted:
                    await send_command_ack(
                        msg,
                        accepted=False,
                        error_code="turn_not_waiting_input",
                        message=f"Turn {turn_id} is not awaiting a user reply.",
                    )
                else:
                    await send_command_ack(msg, accepted=True)
                continue

            if msg_type == "regenerate":
                session_id = str(msg.get("session_id") or "").strip()
                if not session_id:
                    await send_error("Missing session_id.", error_code="missing_session_id")
                    continue
                overrides = msg.get("overrides") if isinstance(msg.get("overrides"), dict) else None
                try:
                    _, turn = await turns.regenerate_last_turn(session_id, overrides=overrides)
                except (RuntimeError, WorkspaceError) as exc:
                    await send_error(
                        str(exc),
                        error_code="regenerate_rejected",
                        session_id=session_id,
                        terminal=True,
                    )
                    continue
                await subscribe_turn(turn["id"])
                continue

            if msg_type == "user_input":
                turn_id = str(msg.get("turn_id") or "").strip()
                if not turn_id:
                    await send_error(
                        "Missing turn_id for user_input.", error_code="missing_turn_id"
                    )
                    continue
                accepted = await turns.submit_user_input(
                    turn_id,
                    str(msg.get("content") or ""),
                    command_id=str(msg["command_id"]),
                )
                if not accepted:
                    await send_command_ack(
                        msg,
                        accepted=False,
                        error_code="turn_not_active",
                        message=f"Turn is not active: {turn_id}",
                    )
                else:
                    await send_command_ack(msg, accepted=True)
                continue

            await send_protocol_error(
                f"Unknown type: {msg_type}", error_code="unknown_message_type"
            )

    except WebSocketDisconnect:
        logger.debug("Client disconnected from /ws")
    except Exception as exc:
        logger.error("Unified WS error: %s", exc, exc_info=True)
        await send_error(str(exc), error_code="internal_error", retryable=True)
    finally:
        closed = True
        for key in list(subscription_tasks):
            await stop_subscription(key)
