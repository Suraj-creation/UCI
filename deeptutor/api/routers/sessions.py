"""
Unified session history API.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.concurrency import run_in_threadpool

from deeptutor.api.contracts.turn_protocol import PROTOCOL_VERSION, StreamEvent
from deeptutor.core.turn_request import TurnRequest
from deeptutor.learning.storage import LearningStore
from deeptutor.reading.catalog_store import ReadingCatalogStore
from deeptutor.response_languages import validate_reply_language_override
from deeptutor.services.session import (
    SessionStoreProtocol,
    SQLiteSessionStore,
    get_session_store,
    get_sqlite_session_store,
)
from deeptutor.services.session.learning_experience import (
    CheckpointConflict,
    LearningExperienceCheckpoint,
    LearningExperienceWrite,
)
from deeptutor.services.session.organization import (
    list_all_sessions_snapshot,
    validate_parent_assignment,
)
from deeptutor.services.session.provider_response_state import (
    redact_private_message_metadata as _redact_provider_state_metadata,
)
from deeptutor.services.session.search import MAX_SEARCH_QUERY_CHARS
from deeptutor.services.storage.attachment_store import get_attachment_store

logger = logging.getLogger(__name__)

router = APIRouter()
_LEGACY_TIMED_MEDIA_ID = re.compile(r"^[0-9a-f]{16,64}$")


def _turn_application_service():
    from deeptutor.app.container import get_application_container

    return get_application_container().turns


class LessonExperienceFlags(BaseModel):
    explorations: bool = False
    reader: bool = False
    generation: bool = False
    selection_actions: bool = False
    explainer: bool = False
    quiet: bool = False
    interactive: bool = False
    # Typed lesson figures: opt-in, and only reported while the reader is on.
    figures: bool = False
    # Chat PDF attachments open as reading materials (living document).
    living_document: bool = True


class SessionStoreCapabilities(BaseModel):
    submission_replacement: bool
    atomic_submission_retirement: bool = False
    learning_experience_cas: bool = False
    explanation_narration: bool = False
    strict_narration: bool = False
    lesson_experience: LessonExperienceFlags = Field(default_factory=LessonExperienceFlags)
    # False on stores without integer message ids and branch paths (PocketBase):
    # unit-anchored exploration writes are refused there (design TP3.6 / OD7).
    grounded_exploration_anchors: bool = False
    # Learning-action ids the server accepts now. Empty unless the flag and
    # explorations are on and the store can verify a selection's source.
    selection_actions: list[str] = Field(default_factory=list)


@router.get("/capabilities", response_model=SessionStoreCapabilities)
async def session_store_capabilities(response: Response = None):
    """Expose operations the configured store can perform atomically."""
    return await run_in_threadpool(_read_store_capabilities, response)


def _read_store_capabilities(response: Response | None):
    from deeptutor.services.config.runtime_settings import lesson_flags
    from deeptutor.services.session.explorations import supports_grounded_anchors
    from deeptutor.services.session.learning_mode import audio_policy_enabled
    from deeptutor.services.session.selection_actions import available_selection_actions

    store = get_session_store()
    grounded = supports_grounded_anchors(store)
    if response is not None:
        response.headers["Cache-Control"] = "no-store"
    narration_supported = grounded and all(
        callable(getattr(store, name, None))
        for name in (
            "reserve_submission",
            "submission_turn",
            "get_message_path",
            "get_events",
            "get_turn",
            "begin_turn",
            "retire_submission",
            "compare_and_swap_learning_experience",
        )
    )
    base = lesson_flags()
    flags = {
        **base,
        "quiet": narration_supported and audio_policy_enabled(store, "quiet", flags=base),
        "interactive": narration_supported
        and audio_policy_enabled(store, "interactive", flags=base),
        # Figures hang off lesson units, which exist only with the reader.
        "figures": bool(base.get("figures")) and bool(base.get("reader")),
    }
    return SessionStoreCapabilities(
        submission_replacement=callable(getattr(store, "replace_submission", None)),
        atomic_submission_retirement=(
            callable(getattr(store, "retire_submission", None))
            and callable(getattr(store, "begin_explainer_turn", None))
            and callable(getattr(store, "run_explainer_admission_effect", None))
        ),
        learning_experience_cas=callable(
            getattr(store, "compare_and_swap_learning_experience", None)
        ),
        explanation_narration=narration_supported,
        strict_narration=narration_supported,
        lesson_experience=LessonExperienceFlags(**flags),
        grounded_exploration_anchors=grounded,
        selection_actions=available_selection_actions(flags=base) if grounded else [],
    )


class SubmissionSettlementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    submission_id: str = Field(min_length=1, max_length=100)
    retirement_id: str = Field(min_length=1, max_length=100)
    session_id: str | None = Field(default=None, min_length=1, max_length=100)


class SubmissionSettlementResponse(BaseModel):
    disposition: Literal["waiting", "settled", "fenced_unadmitted"]
    session_id: str
    turn_id: str | None = None


@router.post("/submission-settlement", response_model=SubmissionSettlementResponse)
async def settle_submission(body: SubmissionSettlementRequest):
    """Fence obsolete admission before observing its terminal/lease evidence."""
    try:
        return await _turn_application_service().settle_submission(
            body.submission_id, body.retirement_id, body.session_id
        )
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.patch("/{session_id}/learning-experience", response_model=LearningExperienceCheckpoint)
async def update_learning_experience(session_id: str, body: LearningExperienceWrite):
    """Replace only the bounded checkpoint namespace under the store's CAS."""
    operation = getattr(get_session_store(), "compare_and_swap_learning_experience", None)
    if not callable(operation):
        raise HTTPException(status_code=501, detail="Checkpoint CAS is unsupported")
    try:
        return await operation(session_id, body.expected_revision, body.checkpoint.model_dump())
    except CheckpointConflict as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "code": exc.code,
                "current_revision": exc.current_revision,
            },
        ) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Session not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class SubmissionReplacementRequest(BaseModel):
    original_submission_id: str = Field(min_length=1, max_length=100)
    request: TurnRequest


class SubmissionReplacementResponse(BaseModel):
    status: Literal["started"]
    session_id: str
    submission_id: str
    turn: dict[str, Any]


@router.post("/submission-replacement", response_model=SubmissionReplacementResponse)
async def replace_submission(body: SubmissionReplacementRequest):
    """Resolve admission atomically before an edited retry is sent."""
    try:
        return await _turn_application_service().replace_submission(
            body.original_submission_id, body.request, start=True
        )
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


class SessionRenameRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)


class BranchSelectionRequest(BaseModel):
    """Edit-branch picker state: `{parent_message_id: chosen_child_id}`.

    Stored inside the session preferences blob so it survives reloads
    without a dedicated column.
    """

    selected_branches: dict[str, int] = Field(default_factory=dict)


class DocumentSessionState(BaseModel):
    """Where the user left the chat's document (living document, continuity).

    Only user-owned state: the page the user read to and the size they chose,
    never an agent jump. The web restores it as a chip on reopening the
    conversation and never opens the document by itself.
    """

    model_config = ConfigDict(extra="forbid")

    material_id: str = Field(..., min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    revision: int = Field(..., ge=1)
    locator: int = Field(..., ge=1, le=1_000_000)
    presentation: Literal["focused", "workspace", "minimized"] = "focused"


class DocumentSessionRequest(BaseModel):
    """``document`` null clears what was stored (the user closed the document)."""

    model_config = ConfigDict(extra="forbid")

    document: DocumentSessionState | None = None
    bookmarks: list[DocumentSessionState] = Field(default_factory=list, max_length=128)


class DocumentSource(BaseModel):
    handle: str
    title: str
    material_id: str
    revision: int | None
    attachment_id: str | None
    included: bool
    pinned: bool
    active: bool


class DocumentSourceIndex(BaseModel):
    sources: list[DocumentSource]


class DocumentSourcePatch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    included: bool | None = None
    pinned: bool | None = None


class SessionOrganizationRequest(BaseModel):
    """User-controlled organization metadata stored with the conversation."""

    course_id: str | None = None
    workspace_id: str | None = None
    parent_session_id: str | None = None
    session_kind: Literal["chat", "selection_tutor", "immersive_reading"] | None = None
    pinned: bool | None = None
    archived: bool | None = None


class SessionReplyLanguageRequest(BaseModel):
    language: str | None

    @field_validator("language")
    @classmethod
    def _supported_language(cls, value: str | None) -> str | None:
        return validate_reply_language_override(value)


class QuizResultItem(BaseModel):
    question_id: str = ""
    question: str = Field(..., min_length=1)
    question_type: str = ""
    options: dict[str, str] | None = None
    user_answer: str = ""
    correct_answer: str = ""
    explanation: str | None = ""
    difficulty: str | None = ""
    is_correct: bool

    @field_validator("options", mode="before")
    @classmethod
    def _coerce_options(cls, v):
        return v if isinstance(v, dict) else {}

    @field_validator("explanation", "difficulty", mode="before")
    @classmethod
    def _coerce_str(cls, v):
        return v if isinstance(v, str) else ""


class QuizResultsRequest(BaseModel):
    answers: list[QuizResultItem] = Field(default_factory=list)
    turn_id: str = ""


def _format_quiz_results_message(answers: list[QuizResultItem]) -> str:
    total = len(answers)
    correct = sum(1 for item in answers if item.is_correct)
    score_pct = round((correct / total) * 100) if total else 0
    lines = ["[Quiz Performance]"]
    for idx, item in enumerate(answers, 1):
        question = item.question.strip().replace("\n", " ")
        user_answer = (item.user_answer or "").strip() or "(blank)"
        status = "Correct" if item.is_correct else "Incorrect"
        suffix = f" ({status})"
        if not item.is_correct and (item.correct_answer or "").strip():
            suffix = f" ({status}, correct: {(item.correct_answer or '').strip()})"
        qid = f"[{item.question_id}] " if item.question_id else ""
        lines.append(f"{idx}. {qid}Q: {question} -> Answered: {user_answer}{suffix}")
    lines.append(f"Score: {correct}/{total} ({score_pct}%)")
    return "\n".join(lines)


def _legacy_watching_media_id(preferences: dict[str, Any]) -> str:
    watching = (
        preferences.get("workspace_mode") == "immersive_watching"
        or preferences.get("capability") == "immersive_watching"
        or preferences.get("session_kind") == "immersive_watching"
    )
    if not watching:
        return ""
    candidate = str(preferences.get("timed_media_id") or "").strip().lower()
    return candidate if _LEGACY_TIMED_MEDIA_ID.fullmatch(candidate) else ""


async def _normalize_legacy_watching_session(
    store: Any,
    session: dict[str, Any],
    *,
    persist: bool,
) -> bool:
    preferences = session.get("preferences") if isinstance(session.get("preferences"), dict) else {}
    from deeptutor.video_learning.service import TimedMediaNotFound

    timed_media_id = _legacy_watching_media_id(preferences)
    if not timed_media_id:
        for message in reversed(session.get("messages") or []):
            metadata = message.get("metadata") or {}
            snapshot = metadata.get("request_snapshot") or metadata.get("requestSnapshot") or {}
            recovered = snapshot.get("timedMediaId") or snapshot.get("timed_media_id")
            candidate = _legacy_watching_media_id({**preferences, "timed_media_id": recovered})
            if candidate:
                timed_media_id = candidate
                break
    if not timed_media_id:
        normalized = {
            **preferences,
            "capability": "chat",
            "workspace_mode": "",
            "session_kind": "chat",
            "legacy_watching_unavailable": True,
        }
        session["preferences"] = normalized
        if persist:
            await store.update_session_preferences(str(session.get("id")), normalized)
        return True
    try:
        from deeptutor.video_learning.reading_migration import WatchingToReadingMigration

        migrated = await WatchingToReadingMigration().migrate(
            timed_media_id,
            session_id=str(session.get("id") or ""),
            session_title=str(session.get("title") or "Imported video conversation"),
        )
    except TimedMediaNotFound:
        normalized = {
            **preferences,
            "capability": "chat",
            "workspace_mode": "",
            "session_kind": "chat",
            "legacy_watching_unavailable": True,
        }
        normalized.pop("timed_media_viewport", None)
        session["preferences"] = normalized
        if persist:
            await store.update_session_preferences(str(session.get("id")), normalized)
        return True
    except Exception:
        logger.warning(
            "Could not migrate legacy Watching session %s to Reading",
            session.get("id"),
            exc_info=True,
        )
        return False
    normalized = {
        **preferences,
        "capability": "chat",
        "workspace_mode": "immersive_reading",
        "session_kind": "immersive_reading",
        "reading_workspace_id": migrated.reading_workspace_id,
        "reading_material_id": migrated.reading_material_id,
        # Kept as provenance and a provider-cache pointer; it is no longer routing state.
        "timed_media_id": timed_media_id,
    }
    normalized.pop("timed_media_viewport", None)
    session["preferences"] = normalized
    if persist:
        await store.update_session_preferences(str(session.get("id")), normalized)
    return True


@router.get("")
async def list_sessions(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    workspace_id: str | None = Query(default=None),
    all_workspaces: bool = False,
):
    if all_workspaces:
        from deeptutor.services.workspace.navigation import session_index

        return await session_index(limit, offset)
    store = get_session_store()
    sessions = await store.list_sessions(
        limit=limit,
        offset=offset,
        **({"workspace_id": workspace_id} if workspace_id is not None else {}),
    )
    return {"sessions": sessions}


@router.get("/search")
async def search_sessions(
    response: Response,
    q: str = Query(..., min_length=1, max_length=MAX_SEARCH_QUERY_CHARS),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    all_workspaces: bool = False,
):
    """Search titles and persisted user/assistant messages for a literal term."""
    if not q.strip():
        raise HTTPException(status_code=400, detail="Search query cannot be empty")
    response.headers["Cache-Control"] = "private, no-store"
    if all_workspaces:
        from deeptutor.services.workspace.navigation import session_index

        return await session_index(limit, offset, q)
    result = await get_session_store().search_sessions(q, limit=limit, offset=offset)
    return {
        "sessions": result["sessions"],
        "total": result["total"],
        "limit": limit,
        "offset": offset,
    }


# Cap (in characters) for a single event payload returned to the UI. RAG
# tools can attach whole KB documents to ``tool_result``/``observation``
# events; the frontend TraceSurface only needs a preview, and the LLM context
# is built from a separate content-only store, so capping here never affects
# model input.
MAX_EVENT_PAYLOAD = 1024 * 1024
_TRUNCATION_NOTICE = "\n\n[... content truncated]"
_TRUNCATABLE_EVENT_TYPES = ("tool_result", "observation")


def _redact_private_message_metadata(messages: list[dict[str, Any]]) -> None:
    """Remove provider-only state before session details cross the API."""
    _redact_provider_state_metadata(messages)


def _attach_orphaned_failed_turns(
    messages: list[dict[str, Any]], turns: list[dict[str, Any]]
) -> None:
    """Expose a failed turn beside its saved user row when no reply exists.

    Older rows have no turn id, so the first user row written during the
    turn is the safe fallback. A failed preflight with no saved user row is
    deliberately omitted rather than attached to an unrelated question.
    """
    users = [
        (index, message) for index, message in enumerate(messages) if message.get("role") == "user"
    ]
    for turn in turns:
        turn_id = str(turn.get("turn_id") or turn.get("id") or "")
        started = float(turn.get("created_at") or 0)
        finished = float(turn.get("finished_at") or turn.get("updated_at") or 0)
        match = next(
            (
                (index, message)
                for index, message in users
                if str((message.get("metadata") or {}).get("turn_id") or "") == turn_id
            ),
            None,
        )
        if match is None:
            match = next(
                (
                    (index, message)
                    for index, message in users
                    if started <= float(message.get("created_at") or 0) <= finished
                ),
                None,
            )
        if match is None:
            continue
        user_index, user = match
        next_user_index = next((index for index, _ in users if index > user_index), len(messages))
        # A subsequent retry may have answered this same user row. Its real
        # assistant bubble wins; showing an earlier failure beside it would
        # tell the learner that the answered question is still broken. Legacy
        # PocketBase rows have no parent link, so use their linear position
        # only when the parent field is absent, and only after the failure.
        if any(
            message.get("role") == "assistant"
            and (
                (
                    str(message.get("parent_message_id") or "") == str(user.get("id") or "")
                    and float(message.get("created_at") or 0) >= started
                )
                or (
                    "parent_message_id" not in message
                    and user_index < index < next_user_index
                    and float(message.get("created_at") or 0) >= finished
                )
            )
            for index, message in enumerate(messages)
        ):
            continue
        metadata = user.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
            user["metadata"] = metadata
        previous = metadata.get("orphaned_failed_turn")
        if isinstance(previous, dict) and float(previous.get("finished_at") or 0) > finished:
            continue
        metadata["orphaned_failed_turn"] = {
            "turn_id": turn_id,
            "error": str(turn.get("error") or ""),
            "failure_code": str(turn.get("failure_code") or ""),
            "retryable": bool(turn.get("retryable")),
            "finished_at": finished,
        }


def _truncate_oversized_events(
    messages: list[dict[str, Any]], limit: int = MAX_EVENT_PAYLOAD
) -> None:
    """Cap oversized ``tool_result``/``observation`` payloads in place.

    The session store already returns each message's events as a parsed
    ``events`` list (see ``SqliteSessionStore._serialize_message``), so we
    mutate that list directly. Only the UI rendering path is affected.
    """

    def _cap(container: dict[str, Any], field: str) -> bool:
        value = container.get(field)
        if isinstance(value, str) and len(value) > limit:
            container[field] = value[:limit] + _TRUNCATION_NOTICE
            return True
        return False

    for msg in messages:
        events = msg.get("events")
        if not isinstance(events, list):
            continue
        for event in events:
            if not isinstance(event, dict) or event.get("type") not in _TRUNCATABLE_EVENT_TYPES:
                continue
            truncated = _cap(event, "content")
            tool_metadata = (event.get("metadata") or {}).get("tool_metadata")
            if isinstance(tool_metadata, dict):
                for field in ("content", "answer"):
                    truncated = _cap(tool_metadata, field) or truncated
            if truncated:
                event["_truncated"] = True


@router.get("/recycle-bin")
async def list_recycle_bin(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    store = get_session_store()
    sessions = await store.list_deleted_sessions(limit=limit, offset=offset)
    return {"sessions": sessions}


@router.post("/{session_id}/migrate-watching")
async def migrate_watching_session(session_id: str):
    from deeptutor.services.workspace.activity import workspace_writer

    @workspace_writer
    async def migrate():
        store = get_session_store()
        session = await store.get_session_with_messages(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        preferences = session.get("preferences") or {}
        if any(
            preferences.get(key) == "immersive_watching"
            for key in ("capability", "workspace_mode", "session_kind")
        ):
            if not await _normalize_legacy_watching_session(store, session, persist=True):
                raise HTTPException(
                    status_code=409,
                    detail="The legacy video could not be opened in Reading. The original conversation is preserved.",
                )
        return await get_session(session_id)

    return await migrate()


_CHECKPOINT_EVENT_LIMIT = 64
_CHECKPOINT_BYTE_LIMIT = 128 * 1024


def _checkpoint_frames(rows: list[dict], session_id: str, turn_id: str) -> list[dict]:
    frames = []
    size = 2  # JSON array brackets
    for seq, row in enumerate(rows, 1):
        metadata = row.get("metadata", {})
        if (
            type(row.get("seq")) is not int
            or row["seq"] != seq
            or row.get("turn_id") != turn_id
            or row.get("session_id") not in (None, "", session_id)
            or row.get("protocol_version", PROTOCOL_VERSION) != PROTOCOL_VERSION
            or not isinstance(metadata, dict)
            or metadata.get("session_id") not in (None, "", session_id)
            or metadata.get("turn_id") not in (None, "", turn_id)
            or metadata.get("execution_kind", "conversation") != "conversation"
        ):
            return []
        if row["type"] == "done" or (row["type"] == "error" and metadata.get("turn_terminal")):
            break
        if len(row.get("content") or "") > _CHECKPOINT_BYTE_LIMIT - size:
            break
        frame = StreamEvent.model_validate(
            {
                **row,
                "session_id": session_id,
                "protocol_version": PROTOCOL_VERSION,
                "metadata": {**metadata, "execution_kind": "conversation"},
            }
        ).model_dump(mode="json")
        _redact_provider_state_metadata([frame])
        encoded = json.dumps(frame, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        size += len(encoded.encode("utf-8")) + bool(frames)
        if size > _CHECKPOINT_BYTE_LIMIT:
            break
        frames.append(frame)
    return frames


async def _active_checkpoint(
    store: SessionStoreProtocol, request: Request | None, session_id: str, turn_id: str
) -> list[dict]:
    try:
        async with asyncio.timeout(1):
            current = await store.get_turn(turn_id)
            if (
                not current
                or current.get("session_id") != session_id
                or (current.get("id") or current.get("turn_id")) != turn_id
                or current.get("turn_id", turn_id) != turn_id
                or current.get("status") != "running"
                or current.get("capability") == "explanation_narration"
            ):
                return []
            container = (
                getattr(request.app.state, "application_container", None) if request else None
            )
            turns = container.turns if container is not None else _turn_application_service()
            rows = await turns.coordinator.read_event_prefix(turn_id, _CHECKPOINT_EVENT_LIMIT)
        return _checkpoint_frames(rows, session_id, turn_id)
    except Exception as exc:
        # History remains usable when the coordinator or a live frame is unavailable.
        logger.debug("Active checkpoint unavailable (%s)", type(exc).__name__)
        return []


@router.get("/{session_id}")
async def get_session(
    session_id: str, request: Request = None, include_active_checkpoint: bool = False
):
    store = get_session_store()
    session = await store.get_session_with_messages(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    _attach_orphaned_failed_turns(
        session.get("messages", []), await store.list_orphaned_failed_turns(session_id)
    )
    _redact_private_message_metadata(session.get("messages", []))
    _truncate_oversized_events(session.get("messages", []))
    if include_active_checkpoint and session.get("id") == session_id:
        active = list(session.get("active_turns") or [])
        for index, turn in enumerate(active):
            if turn.get("status") != "running" or turn.get("capability") == "explanation_narration":
                continue
            turn_id = turn.get("id") or turn.get("turn_id")
            frames = []
            if (
                turn_id
                and turn.get("turn_id", turn_id) == turn_id
                and turn.get("session_id") in (None, "", session_id)
            ):
                frames = await _active_checkpoint(store, request, session_id, turn_id)
            active[index] = {**turn, "checkpoint_events": frames}
            session = {**session, "active_turns": active}
            break
    return session


class SessionActivity(BaseModel):
    updated_at: float
    active_turn_id: str | None


@router.get("/{session_id}/activity", response_model=SessionActivity)
async def get_session_activity(session_id: str, response: Response) -> SessionActivity:
    """Check for changes without reading messages or starting turn recovery."""
    store = get_session_store()
    session = await store.get_session(session_id)
    if session is None or session.get("deleted_at") is not None:
        raise HTTPException(
            status_code=404, detail="Session not found", headers={"Cache-Control": "no-store"}
        )
    active_turn_id = session.get("active_turn_id")
    if not active_turn_id and not isinstance(store, SQLiteSessionStore):
        # Remote session summaries can contain an empty placeholder for this field.
        active = await store.get_active_turn(session_id)
        if active and active.get("capability") != "explanation_narration":
            active_turn_id = active.get("id") or active.get("turn_id")
    response.headers["Cache-Control"] = "no-store"
    return SessionActivity(updated_at=session["updated_at"], active_turn_id=active_turn_id or None)


@router.get("/{session_id}/messages/{message_id}/events")
async def get_message_events(
    session_id: str,
    message_id: str,
    after_seq: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=1000),
):
    store = get_session_store()
    trace = await store.get_message_trace(session_id, message_id, after_seq, limit)
    if trace is None:
        raise HTTPException(status_code=404, detail="Message not found")
    return trace


class ExplorationAnchor(BaseModel):
    source_message_id: int | None = None
    quote: str = ""
    unit_contract: str | None = None
    unit_id: str | None = None
    unit_hash: str | None = None
    root_session_id: str = ""
    depth: int = 1


class ExplorationThread(BaseModel):
    session_id: str
    title: str = ""
    message_count: int = 0
    updated_at: float | None = None
    anchor: ExplorationAnchor
    # source_present | source_deleted | ungrounded | source_unverified
    anchor_state: str


@router.get("/{session_id}/explorations", response_model=list[ExplorationThread])
async def list_session_explorations(session_id: str):
    """Selection Tutor threads anchored to this session (spec/egm/design_draft.md TP3.2)."""
    from deeptutor.services.config.runtime_settings import lesson_flags
    from deeptutor.services.session.explorations import list_explorations

    store = get_session_store()
    if await store.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if not lesson_flags()["explorations"]:
        return []
    return await list_explorations(store, session_id)


@router.get("/{session_id}/ask-hint")
async def get_session_ask_hint(session_id: str) -> dict[str, Any]:
    """One line the user is likely to type next, for the home composer placeholder."""
    from deeptutor.services.chat_hints import get_ask_hint

    return await get_ask_hint(session_id)


@router.patch("/{session_id}")
async def rename_session(session_id: str, payload: SessionRenameRequest):
    store = get_session_store()
    updated = await store.update_session_title(session_id, payload.title)
    if not updated:
        raise HTTPException(status_code=404, detail="Session not found")
    # The reader keeps its own list of a collection's conversations; the
    # sidebar is where they are renamed, so the list has to hear about it.
    try:
        await asyncio.to_thread(ReadingCatalogStore().retitle_session, session_id, payload.title)
    except Exception:
        logger.exception("failed to retitle reading conversation %s", session_id)
    session = await store.get_session(session_id)
    return {"session": session}


@router.patch("/{session_id}/reply-language")
async def update_session_reply_language(session_id: str, payload: SessionReplyLanguageRequest):
    """Fix this conversation's reply language, or return to the account default."""
    store = get_session_store()
    if await store.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail="Session not found")
    updated = await store.update_session_preferences(
        session_id, {"reply_language_override": payload.language}
    )
    session = await store.get_session(session_id)
    if not updated or session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session": session}


class SessionLessonModeRequest(BaseModel):
    enabled: bool


@router.patch("/{session_id}/lesson-mode")
async def update_session_lesson_mode(session_id: str, payload: SessionLessonModeRequest):
    """Per-conversation lesson opt-in (owner decision OD1). Ignored unless the reader flag is on."""
    store = get_session_store()
    if await store.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail="Session not found")
    await store.update_session_preferences(session_id, {"lesson_mode": payload.enabled})
    session = await store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session": session}


@router.patch("/{session_id}/organization")
async def update_session_organization(
    session_id: str, payload: SessionOrganizationRequest, request: Request = None
):
    store = get_session_store()
    session = await store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    updates: dict[str, Any] = {}
    fields = payload.model_fields_set
    if "workspace_id" in fields:
        from deeptutor.services.workspace import WorkspaceError, get_content_workspace_service

        workspace_id = str(payload.workspace_id or "").strip()
        if workspace_id:
            try:
                service = get_content_workspace_service()
                service.validate_chat_binding(workspace_id)
                if workspace_id == service.general_binding().workspace_id:
                    workspace_id = ""
            except WorkspaceError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        if await store.get_active_turn(session_id) is not None:
            raise HTTPException(
                status_code=409, detail="Wait for the active turn before moving this conversation."
            )
        if (session.get("preferences") or {}).get("parent_session_id"):
            raise HTTPException(status_code=400, detail="Move the parent conversation instead.")
        from deeptutor.services.workspace.context import get_workspace_scope

        current_scope = get_workspace_scope()
        if current_scope is not None and current_scope.workspace_id != workspace_id:
            # A move changes the store. Do not silently drop other fields or
            # validate their foreign keys against the source and apply them in
            # the destination. Reject the whole request before copying data.
            if fields - {"workspace_id"}:
                raise HTTPException(
                    status_code=400,
                    detail="Move the conversation separately from other organization changes.",
                )
            from deeptutor.api.routers.workspace import _data_operation
            from deeptutor.services.workspace.session_move import move_chat

            # Upgrade this request's shared activity lease. The exclusive
            # nonblocking lease rejects any concurrent writer before copying.
            if request is not None:
                handle = getattr(request.state, "workspace_activity", None)
                if handle is not None:
                    handle.close()
                    request.state.workspace_activity = None
            try:
                moved = await _data_operation(move_chat, session_id, workspace_id)
            except WorkspaceError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
            return {"session": moved}
        updates["workspace_id"] = workspace_id or None
    if "course_id" in fields:
        course_id = str(payload.course_id or "").strip()
        if course_id:
            from deeptutor.services.courses import CourseNotFoundError, get_course_service

            try:
                get_course_service().get(course_id)
            except CourseNotFoundError as exc:
                raise HTTPException(status_code=404, detail="Course not found") from exc
        updates["course_id"] = course_id
    if "parent_session_id" in fields:
        parent_id = str(payload.parent_session_id or "").strip()
        if parent_id == session_id:
            raise HTTPException(status_code=400, detail="A session cannot be its own parent")
        if parent_id:
            try:
                await validate_parent_assignment(
                    store,
                    session_id=session_id,
                    parent_session_id=parent_id,
                )
            except LookupError as exc:
                raise HTTPException(status_code=404, detail="Parent session not found") from exc
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        updates["parent_session_id"] = parent_id
    if "session_kind" in fields:
        updates["session_kind"] = payload.session_kind or "chat"
    if "pinned" in fields:
        updates["pinned"] = bool(payload.pinned)
    if "archived" in fields:
        updates["archived"] = bool(payload.archived)

    if updates:
        await store.update_session_preferences(session_id, updates)
        cascade_updates = {
            key: updates[key] for key in ("course_id", "archived", "workspace_id") if key in updates
        }
        if cascade_updates:
            # Selected-text tutor threads stay with their source conversation.
            candidates = await list_all_sessions_snapshot(store)
            for candidate in candidates:
                prefs = candidate.get("preferences") or {}
                if str(prefs.get("parent_session_id") or "") == session_id:
                    await store.update_session_preferences(candidate["session_id"], cascade_updates)
    refreshed = await store.get_session(session_id)
    return {"session": refreshed}


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    store = get_session_store()
    if await store.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail="Session not found")

    # Tutor threads belong to their parent conversation. Snapshot before any
    # deletion changes pagination, and walk descendants without revisiting cycles.
    candidates = await list_all_sessions_snapshot(store)
    children: dict[str, list[str]] = {}
    for row in candidates:
        parent = str((row.get("preferences") or {}).get("parent_session_id") or "")
        children.setdefault(parent, []).append(row["session_id"])
    ordered = [session_id]
    seen = {session_id}
    for parent in ordered:
        for child in children.get(parent, []):
            if child not in seen:
                seen.add(child)
                ordered.append(child)

    list_active_turns = getattr(store, "list_active_turns", None)
    if callable(list_active_turns):
        turns = _turn_application_service()
        for target in ordered:
            for turn in await list_active_turns(target):
                if not await turns.cancel_turn_and_wait(turn["id"]):
                    raise HTTPException(
                        status_code=409,
                        detail="Active conversation turn could not be stopped before deletion",
                    )
    for target in reversed(ordered):
        if not await store.delete_session(target):
            raise HTTPException(status_code=409, detail="Unable to delete conversation")
        await _cleanup_deleted_session(target)
    return {"deleted": True, "session_id": session_id}


async def _cleanup_deleted_session(session_id: str) -> None:
    try:
        await asyncio.to_thread(LearningStore().detach_session, session_id)
    except Exception:
        logger.exception("failed to detach mastery paths for session %s", session_id)
    try:
        await get_attachment_store().delete_session(session_id)
    except Exception:
        logger.exception("failed to clean up attachments for session %s", session_id)
    try:
        await asyncio.to_thread(ReadingCatalogStore().forget_session, session_id)
    except Exception:
        logger.exception("failed to detach reading collections for session %s", session_id)


@router.post("/{session_id}/restore")
async def restore_session(session_id: str):
    store = get_session_store()
    restored = await store.restore_session(session_id)
    if not restored:
        raise HTTPException(status_code=404, detail="Session not found in recycle bin")
    refreshed = await store.get_session(session_id)
    return {"restored": True, "session": refreshed}


@router.delete("/{session_id}/purge")
async def purge_session(session_id: str):
    store = get_session_store()
    purged = await store.hard_delete_session(session_id)
    if not purged:
        raise HTTPException(status_code=404, detail="Session not found in recycle bin")
    await _cleanup_deleted_session(session_id)
    from deeptutor.services.task_board import get_task_board_store
    from deeptutor.services.workspace.context import current_workspace_id

    await asyncio.to_thread(
        get_task_board_store(migrate_legacy=False).remove_session,
        current_workspace_id(),
        session_id,
    )
    return {"purged": True, "session_id": session_id}


@router.put("/{session_id}/branch-selection")
async def update_branch_selection(session_id: str, payload: BranchSelectionRequest):
    store = get_sqlite_session_store()
    session = await store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    updated = await store.update_session_preferences(
        session_id, {"selected_branches": dict(payload.selected_branches)}
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"selected_branches": payload.selected_branches}


@router.put("/{session_id}/document-session")
async def update_document_session(session_id: str, payload: DocumentSessionRequest):
    """Store, or clear, where the user left the conversation's document.

    Kept in the session preferences blob under ``document_session``, like the
    branch selection, so it comes back with the session on any device.
    """
    store = get_session_store()
    if await store.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail="Session not found")
    value = payload.document.model_dump() if payload.document is not None else None
    patch: dict[str, Any] = {"document_session": value}
    bookmarks = {document.material_id: document.model_dump() for document in payload.bookmarks}
    if value is not None:
        bookmarks[value["material_id"]] = value
    if bookmarks:
        patch["document_sessions"] = bookmarks
    updated = await store.update_session_preferences(session_id, patch)
    if not updated:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"document_session": value}


def _document_source_preferences(session: dict[str, Any] | None) -> dict[str, Any]:
    from deeptutor.services.config.runtime_settings import lesson_flags

    preferences = (session or {}).get("preferences") or {}
    if (
        session is None
        or session.get("deleted_at")
        or not lesson_flags().get("living_document")
        or preferences.get("workspace_mode")
        or preferences.get("parent_session_id")
    ):
        raise HTTPException(status_code=404, detail="Chat sources not found")
    return preferences


@router.get("/{session_id}/document-sources", response_model=DocumentSourceIndex)
async def get_document_sources(session_id: str, response: Response):
    from deeptutor.reading.attachments import list_session_pdf_sources

    preferences = _document_source_preferences(await get_session_store().get_session(session_id))
    response.headers["Cache-Control"] = "no-store"
    return {"sources": await list_session_pdf_sources(session_id, preferences)}


@router.patch("/{session_id}/document-sources/{handle}", response_model=DocumentSourceIndex)
async def update_document_source(session_id: str, handle: str, payload: DocumentSourcePatch):
    from deeptutor.reading.attachments import list_session_pdf_sources
    from deeptutor.services.workspace.activity import workspace_writer

    @workspace_writer
    async def update():
        if payload.included is None and payload.pinned is None:
            raise HTTPException(status_code=422, detail="Include or pin a chat source.")
        store = get_session_store()
        preferences = _document_source_preferences(await store.get_session(session_id))
        sources = await list_session_pdf_sources(session_id, preferences)
        if not any(source["handle"] == handle for source in sources):
            raise HTTPException(status_code=404, detail="Chat source not found")
        patch: dict[str, Any] = {}
        if payload.included is not None:
            patch["document_source_inclusions"] = {handle: payload.included}
        if payload.pinned is not None:
            patch["document_source_pin" if payload.pinned else "_unpin_document_source"] = handle
        if not await store.update_session_preferences(session_id, patch):
            raise HTTPException(status_code=404, detail="Session not found")
        preferences = _document_source_preferences(await store.get_session(session_id))
        return {"sources": await list_session_pdf_sources(session_id, preferences)}

    return await update()


@router.delete("/{session_id}/messages/{message_id}")
async def delete_turn_by_message(session_id: str, message_id: int):
    store = get_sqlite_session_store()
    result = await store.delete_turn_by_message(session_id, message_id)
    if result["was_active"]:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete a message while its turn is running or waiting for input",
        )
    if not result["deleted"]:
        raise HTTPException(status_code=404, detail="Message not found")
    attachment_store = get_attachment_store()
    for aid in result["attachment_ids"]:
        try:
            await attachment_store.delete_attachment(session_id, aid)
        except Exception:
            logger.exception("failed to delete attachment %s for session %s", aid, session_id)
    return result


@router.post("/{session_id}/quiz-results")
async def record_quiz_results(session_id: str, payload: QuizResultsRequest):
    if not payload.answers:
        raise HTTPException(status_code=400, detail="Quiz results are required")
    store = get_sqlite_session_store()
    session = await store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    content = _format_quiz_results_message(payload.answers)
    await store.add_message(
        session_id=session_id,
        role="user",
        content=content,
        capability="deep_question",
    )
    notebook_count = 0
    try:
        notebook_count = await store.upsert_notebook_entries(
            session_id,
            [{**item.model_dump(), "turn_id": payload.turn_id} for item in payload.answers],
        )
    except Exception:
        logger.warning(
            "Failed to upsert notebook entries for session %s", session_id, exc_info=True
        )
    return {
        "recorded": True,
        "session_id": session_id,
        "answer_count": len(payload.answers),
        "notebook_count": notebook_count,
        "content": content,
    }
