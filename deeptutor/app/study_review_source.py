"""Resolve one private review source from a scoped SQLite conversation."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal, Never

from deeptutor.services.session.sqlite_store import TERMINAL_TURN_STATUSES, SQLiteSessionStore
from deeptutor.services.workspace.context import get_workspace_scope

_MAX_CANDIDATES = 60
MAX_STUDY_REVIEW_MESSAGES = 20
MAX_STUDY_REVIEW_SOURCE_CHARS = 64_000
_MAX_SQLITE_ID = (1 << 63) - 1


class StudySourceUnavailable(LookupError):
    """Source access was lost or its evidence can no longer be established."""

    def __init__(self, code: Literal["unavailable", "withdrawn"] = "unavailable") -> None:
        self.code = code
        super().__init__("Study review source unavailable.")


def _positive_id(value: object) -> bool:
    return type(value) is int and 0 < value <= _MAX_SQLITE_ID


async def _authorized_session(
    store: SQLiteSessionStore, workspace_id: str, session_id: str
) -> dict[str, Any]:
    scope = get_workspace_scope()
    if scope is not None and scope.workspace_id != workspace_id:
        raise StudySourceUnavailable()
    session = await store.get_session(session_id)
    if session is None or session.get("id") != session_id:
        raise StudySourceUnavailable()
    preferences = session.get("preferences")
    if not isinstance(preferences, dict) or preferences.get("workspace_id") != workspace_id:
        raise StudySourceUnavailable()
    if session.get("deleted_at") is not None:
        raise StudySourceUnavailable("withdrawn")
    return session


async def _branch(
    store: SQLiteSessionStore, session_id: str, leaf_id: int | None
) -> list[dict[str, Any]]:
    if leaf_id is None:
        return []
    path = await store.get_message_path(session_id, leaf_id)
    if not path:
        return []
    parent_id = None
    seen = set()
    for row in path:
        message_id = row["id"]
        if (
            not _positive_id(message_id)
            or message_id in seen
            or row["session_id"] != session_id
            or row["parent_message_id"] != parent_id
        ):
            raise StudySourceUnavailable()
        seen.add(message_id)
        parent_id = message_id
    if parent_id != leaf_id:
        raise StudySourceUnavailable()
    return path


async def _reject_selection(
    store: SQLiteSessionStore, workspace_id: str, session_id: str, message_ids: set[int]
) -> Never:
    # An ID on another live branch is still present. A known selection is
    # withdrawn only if a scoped read establishes that an ID has gone.
    withdrawn = False
    for message_id in message_ids:
        if not await _branch(store, session_id, message_id):
            withdrawn = True
            break
    await _authorized_session(store, workspace_id, session_id)
    raise StudySourceUnavailable("withdrawn" if withdrawn else "unavailable")


async def _settled_text(
    store: SQLiteSessionStore, row: dict[str, Any], turns: dict[str, dict[str, Any] | None]
) -> bool:
    role = row["role"]
    text = row["content"]
    if role not in {"user", "assistant"} or not isinstance(text, str) or not text.strip():
        return False
    session_id = row["session_id"]
    if role == "assistant":
        # Message metadata can be stamped before the turn transaction commits.
        # Use the durable assistant link and terminal turn status instead.
        trace = await store.get_message_trace(session_id, row["id"], limit=1)
        turn_id = trace.get("turn_id") if trace else None
    else:
        metadata = row["metadata"]
        if not isinstance(metadata, dict):
            return False
        turn_id = metadata.get("turn_id")
        if turn_id is None:
            return True  # A persisted user prompt can predate turn linkage.
    if not isinstance(turn_id, str) or not turn_id:
        return False
    if turn_id not in turns:
        turns[turn_id] = await store.get_turn(turn_id)
    turn = turns[turn_id]
    if turn is None or turn.get("session_id") != session_id:
        return False
    if role == "assistant":
        return turn.get("status") == "completed" and turn.get("assistant_message_id") == row["id"]
    return turn.get("status") in TERMINAL_TURN_STATUSES


async def resolve_study_review_source(
    store: SQLiteSessionStore,
    workspace_id: str,
    session_id: str,
    *,
    branch_id: int | None = None,
    message_ids: list[int] | None = None,
) -> dict[str, Any]:
    """Return a bounded picker or the selected messages with their digest.

    The caller supplies an authenticated, scoped store and workspace ID.
    Pass the returned branch ID back when rechecking a pinned selection.
    """
    if (
        not isinstance(workspace_id, str)
        or not isinstance(session_id, str)
        or not session_id
        or (branch_id is not None and not _positive_id(branch_id))
    ):
        raise StudySourceUnavailable()
    if message_ids is not None and (
        not isinstance(message_ids, list)
        or not 1 <= len(message_ids) <= MAX_STUDY_REVIEW_MESSAGES
        or not all(_positive_id(message_id) for message_id in message_ids)
        or len(set(message_ids)) != len(message_ids)
    ):
        raise StudySourceUnavailable()
    selected = None if message_ids is None else set(message_ids)

    try:
        await _authorized_session(store, workspace_id, session_id)
        latest = await store.get_last_message(session_id)
        latest_id = latest["id"] if latest is not None else None
        if latest_id is not None and not _positive_id(latest_id):
            raise StudySourceUnavailable()
        leaf_id = latest_id if branch_id is None else branch_id
        path = await _branch(store, session_id, leaf_id)
        if selected is not None:
            missing = selected.difference(row["id"] for row in path)
            if missing:
                await _reject_selection(store, workspace_id, session_id, missing)
            candidates = [row for row in path if row["id"] in selected]
        else:
            if leaf_id is not None and not path:
                raise StudySourceUnavailable()
            candidates = path[-_MAX_CANDIDATES:]

        turns: dict[str, dict[str, Any] | None] = {}
        messages = []
        for row in candidates:
            if await _settled_text(store, row, turns):
                messages.append(
                    {
                        "id": row["id"],
                        "role": row["role"],
                        "text": row["content"],
                        "created_at": row["created_at"],
                    }
                )
            elif selected is not None:
                await _reject_selection(store, workspace_id, session_id, {row["id"]})

        selection = {}
        if selected is not None:
            if sum(len(row["text"]) for row in messages) > MAX_STUDY_REVIEW_SOURCE_CHARS:
                raise StudySourceUnavailable()
            latest_path = path
            if leaf_id != latest_id:
                latest_path = await _branch(store, session_id, latest_id)
                if latest_id is not None and not latest_path:
                    raise StudySourceUnavailable()
            exact_text = [(row["id"], row["role"], row["text"]) for row in messages]
            encoded = json.dumps(exact_text, ensure_ascii=False, separators=(",", ":")).encode()
            selection = {
                "message_ids": [row["id"] for row in messages],
                "digest": hashlib.sha256(encoded).hexdigest(),
                "older_source": not selected.issubset(row["id"] for row in latest_path),
            }

        session = await _authorized_session(store, workspace_id, session_id)
        return {
            "session_id": session_id,
            "source_title": session["title"],
            "branch_id": leaf_id,
            "messages": messages,
            **selection,
        }
    except StudySourceUnavailable:
        raise
    except Exception:
        raise StudySourceUnavailable() from None


async def resolve_research_origin(
    store: SQLiteSessionStore, workspace_id: str, session_id: str, answer_message_id: int
) -> dict[str, Any]:
    """Resolve the settled home Chat reply that a research connection starts from.

    The session must be a home conversation: not imported, not a child of another session and
    not a Selection Tutor, exploration or reading session. An archived home conversation keeps
    the access of `resolve_study_review_source`; archiving adds no refusal. Only the reply's ID
    comes from the caller. The question, the branch and the learning mode
    come from storage: the reply must be the completed, linked answer of a native Chat turn
    whose immediately preceding row is the learner's question. The result carries IDs and the
    digest of exactly those two messages, never their text.
    """
    if (
        not isinstance(workspace_id, str)
        or not isinstance(session_id, str)
        or not session_id
        or not _positive_id(answer_message_id)
    ):
        raise StudySourceUnavailable()
    try:
        session = await _authorized_session(store, workspace_id, session_id)
        # Imported conversations, exploration threads and every child or non-Chat session
        # (Selection Tutor, reading) are not the home conversation. Home Chat carries no
        # parent and a session kind that is absent, empty or "chat".
        preferences = session["preferences"]
        if (
            preferences.get("import")
            or preferences.get("exploration_anchor")
            or str(preferences.get("parent_session_id") or "").strip()
            or preferences.get("session_kind") not in (None, "", "chat")
        ):
            raise StudySourceUnavailable()
        path = await _branch(store, session_id, answer_message_id)
        if not path or path[-1]["id"] != answer_message_id:
            await _reject_selection(store, workspace_id, session_id, {answer_message_id})
        if len(path) < 2:
            raise StudySourceUnavailable()
        question, answer = path[-2], path[-1]
        if question["role"] != "user" or answer["role"] != "assistant":
            raise StudySourceUnavailable()

        metadata = question["metadata"]
        snapshot = metadata.get("request_snapshot") if isinstance(metadata, dict) else None
        if (
            not isinstance(snapshot, dict)
            or not isinstance(metadata.get("turn_id"), str)
            or not metadata["turn_id"]
            or snapshot.get("capability") != "chat"
            or snapshot.get("workspaceMode")
            or snapshot.get("lessonContinue")  # a continued stretch has another anchor
        ):
            raise StudySourceUnavailable()

        trace = await store.get_message_trace(session_id, answer_message_id, limit=1)
        turn_id = trace.get("turn_id") if trace else None
        turn = await store.get_turn(turn_id) if isinstance(turn_id, str) and turn_id else None
        if (
            turn is None
            or turn.get("session_id") != session_id
            or turn.get("capability") != "chat"
            or turn.get("status") != "completed"
            or turn.get("assistant_message_id") != answer_message_id
        ):
            raise StudySourceUnavailable()

        if snapshot.get("learningMode") in {"quiet", "interactive"}:
            mode = snapshot["learningMode"]
        else:
            mode = "lesson" if snapshot.get("lessonStart") else "chat"

        question_id = question["id"]
        selection = await resolve_study_review_source(
            store,
            workspace_id,
            session_id,
            branch_id=answer_message_id,
            message_ids=[question_id, answer_message_id],
        )
        if selection["message_ids"] != [question_id, answer_message_id]:
            raise StudySourceUnavailable()
        return {
            "session_id": session_id,
            "source_title": selection["source_title"],
            "question_message_id": question_id,
            "answer_message_id": answer_message_id,
            "branch_id": answer_message_id,
            "message_ids": [question_id, answer_message_id],
            "mode": mode,
            "digest": selection["digest"],
            "older_source": selection["older_source"],
        }
    except StudySourceUnavailable:
        raise
    except Exception:
        raise StudySourceUnavailable() from None
