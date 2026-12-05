"""Private, workspace-scoped return paths over existing content owners."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import quote, urlencode
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from deeptutor.api.routers.auth import require_auth, require_learning_surface
from deeptutor.api.routers.responsibilities import _capture, _container
from deeptutor.api.routers.study_reviews import _actor as _review_actor
from deeptutor.api.routers.study_reviews import _ledger
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.path_service import get_path_service
from deeptutor.services.session import get_session_store
from deeptutor.services.session.resume_places import ResumePlace, ResumePlaces
from deeptutor.services.workspace.context import current_workspace_id, get_workspace_scope

router = APIRouter(
    prefix="/api/continue", tags=["continue"], dependencies=[Depends(require_learning_surface)]
)
_PRIVATE = {"Cache-Control": "private, no-store"}
_SAFE_ID = Annotated[str, StringConstraints(min_length=1, max_length=128, pattern=r"^[\w-]+$")]
_POSITIVE = Annotated[int, Field(gt=0, le=9_007_199_254_740_991, strict=True)]
_REVIEW_SECTIONS = Literal["overview", "recap", "example", "practice", "checks"]
_RESULT_STATES = {"ready", "partial", "completed", "accepted_partial"}
_CHECK_PHASES = {"due", "submitted"}


class _Place(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ContinueConversationPlace(_Place):
    kind: Literal["conversation"]
    id: _SAFE_ID
    message_id: _POSITIVE
    branch_id: _POSITIVE | None = None
    view: Literal["companion"] | None = None


class ContinueReviewPlace(_Place):
    kind: Literal["review"]
    id: UUID
    revision: _POSITIVE
    section: _REVIEW_SECTIONS


class ContinueTarget(BaseModel):
    kind: Literal["conversation", "question", "review", "work", "decision"]
    id: str
    title: str | None
    status: str
    href: str
    updated_at: float
    revision: int | None = None
    source_title: str | None = None
    section: _REVIEW_SECTIONS | None = None
    kept: bool = False
    place_changed: bool = False
    older_source: bool = False
    guided: Literal["in_progress", "due", "submitted"] | None = None
    check_notice: (
        Literal["pending", "deferred", "available", "acknowledged", "suppressed"] | None
    ) = None
    check_notice_reason: str | None = None
    check_outcome: Literal["pending", "recorded", "refused"] | None = None
    practised_at: float | None = None


class ContinueList(BaseModel):
    items: list[ContinueTarget]


def _unavailable():
    return HTTPException(404, "This item is unavailable.", headers=_PRIVATE)


def _privacy(payload):
    scope = get_workspace_scope()
    if payload is None or payload.device_credential_id or (scope and scope.archived):
        raise _unavailable()


def _places() -> ResumePlaces:
    return ResumePlaces(get_path_service().get_chat_workspace_root() / "continue.sqlite3")


def _href(path: str, **params):
    return path + "?" + urlencode(params)


def _seconds(raw):
    if isinstance(raw, (int, float)):
        return raw
    if isinstance(raw, str):
        try:
            return datetime.fromisoformat(raw).timestamp()
        except ValueError:
            pass
    return 0


def _is_conversation(session, workspace):
    if not session or session.get("deleted_at"):
        return False
    preferences = session.get("preferences") or {}
    return (
        str(preferences.get("workspace_id") or "") == workspace
        and not preferences.get("archived")
        and preferences.get("session_kind") in (None, "", "chat")
        and not session["id"].startswith("imported_")
    )


async def _message_exists(store, session_id, message_id, branch_id):
    exists = getattr(store, "has_conversation_anchor", None)
    if callable(exists):
        return await exists(session_id, message_id, branch_id or message_id)
    read = getattr(store, "get_message_path", None)
    if not callable(read):
        return False
    path = await read(session_id, branch_id or message_id)
    return any(row["id"] == message_id and row["role"] in ("user", "assistant") for row in path)


async def _conversations(workspace, kept: list[ResumePlace]):
    store = get_session_store()
    recent = await store.list_sessions(limit=16, workspace_id=workspace)
    rows = {
        row["id"]: row
        for row in recent
        if "message_count" not in row or row.get("message_count") or row.get("active_turn_id")
    }
    bookmarks = {row.object_id: row for row in kept if row.kind == "conversation"}
    for session_id in bookmarks:
        if session_id not in rows:
            rows[session_id] = await store.get_session(session_id)
    items = []
    for session_id, row in rows.items():
        if not _is_conversation(row, workspace):
            continue
        item = bookmarks.get(session_id)
        changed = False
        params = {"dt_workspace": workspace}
        waiting = row.get("status") == "waiting_input" and bool(row.get("active_turn_id"))
        if item and not waiting:
            if await _message_exists(store, session_id, item.message_id, item.branch_id):
                params["message"] = item.message_id
                if item.branch_id is not None:
                    params["branch"] = item.branch_id
                if item.view == "companion":
                    params["companion"] = "open"
            else:
                changed = True
                if await _message_exists(store, session_id, item.message_id, None):
                    params["message"] = item.message_id
        items.append(
            {
                "kind": "question" if waiting else "conversation",
                "id": session_id,
                "title": row.get("title") or "",
                "status": "waiting_input" if waiting else "conversation",
                "href": _href("/chat/" + quote(session_id, safe=""), **params),
                "updated_at": max(_seconds(row.get("updated_at")), item.kept_at if item else 0),
                "kept": bool(item and not waiting and "message" in params),
                "place_changed": changed,
            }
        )
    return items


async def _check_state(service, ledger, scope, record: dict) -> dict:
    """The check's notice and Practice outcome as they are now (FIRST_SLICE.md 6.4, AC-67).

    The link's true state, never a guess: a pending link stays "pending" until tx2.
    """
    guide = ledger.guided(*scope, record["id"], record["revision"])
    fields: dict = {}
    notice, outcome = guide.get("notice"), guide.get("outcome")
    if notice:
        fields["check_notice"] = notice["state"]
        fields["check_notice_reason"] = notice["reason"]
    if outcome:
        fields["check_outcome"] = outcome["state"]
    if guide.get("binding") == "practice" and guide["phase"] == "due":
        practised = await service.port.practised_at(
            record["workspace_id"],
            record["source"],
            guide["scheduled_at"],
            exclude=(record["id"], record["revision"]),
        )
        if practised is not None:
            fields["practised_at"] = practised
    return fields


async def _reviews(request, payload, workspace, kept: list[ResumePlace]):
    service = _container(request).study_reviews
    if service.profile() is None:
        return []
    items = []
    try:
        with _review_actor(request, payload) as (service, proof, profile, _):
            ledger = _ledger(service)
            scope = proof.principal_id, workspace
            records = {(r["id"], r["revision"]): r for r in ledger.list(*scope)[:12]}
            bookmarks = {(r.object_id, r.revision): r for r in kept if r.kind == "review"}
            normal_keys = records.keys() | bookmarks.keys()
            can_guide = profile is not None and profile.active()
            guided_keys = ledger.guided_targets(*scope) if can_guide else []
            for key in (*bookmarks, *guided_keys):
                if key not in records:
                    records[key] = ledger.get(*scope, *key)
            for key, record in records.items():
                if not record or record["status"] == "cancelled":
                    continue
                try:
                    row = await service.project(record)
                except StudySourceUnavailable:
                    continue
                item = bookmarks.get(key)
                status = row["status"]
                section = item.section if item and status in _RESULT_STATES else None
                title = row["title"]
                source_title = row["source_title"]
                updated = max(_seconds(row["updated_at"]), item.kept_at if item else 0)
                params = {"study_review": key[0], "revision": key[1], "dt_workspace": workspace}
                guidance = {}
                if status in _RESULT_STATES and can_guide:
                    progress = ledger.guided_status(*scope, *key)
                    if progress and (
                        progress["phase"] in _CHECK_PHASES
                        or (
                            progress["phase"] == "in_progress"
                            and (item is None or progress["updated_at"] > item.kept_at)
                        )
                    ):
                        params["guided"] = 1
                        guidance["guided"] = progress["phase"]
                        updated = max(updated, progress["updated_at"])
                        section = None
                        if progress["phase"] == "due":
                            # The learner's editable title can itself give away an answer.
                            title = source_title = None
                        if progress["phase"] in _CHECK_PHASES:
                            guidance.update(await _check_state(service, ledger, scope, record))
                if key not in normal_keys and not guidance:
                    continue
                if section and section != "overview":
                    params["section"] = section
                items.append(
                    {
                        "kind": "review",
                        "id": key[0],
                        "revision": key[1],
                        "title": title,
                        "source_title": source_title,
                        "status": status,
                        "older_source": row["older_source"],
                        "section": section,
                        "href": _href("/responsibilities", **params),
                        "updated_at": updated,
                        "kept": bool(section),
                        **guidance,
                    }
                )
    except HTTPException:
        return []
    checks = {item["id"] for item in items if item.get("guided") in _CHECK_PHASES}
    return [
        item for item in items if item["id"] not in checks or item.get("guided") in _CHECK_PHASES
    ]


async def _work(request, payload, workspace):
    owner = _container(request).responsibility_owner
    if owner.profile is None:
        return []
    try:
        actor = _capture(request, payload)
        snapshot = await owner.snapshot(actor)
        inbox = await owner.inbox(actor, None, "decisions")
    except RuntimeError:
        return []
    records = {item.responsibility_id: item for item in snapshot.records}
    result = []
    decisions = set()
    for item in inbox.items:
        if item.kind != "decision" or (record := records.get(item.responsibility_id)) is None:
            continue
        decisions.add(record.responsibility_id)
        result.append(
            {
                "kind": "decision",
                "id": item.approval_id,
                "title": record.title,
                "status": "decision",
                "updated_at": _seconds(item.available_at),
                "href": _href(
                    "/responsibilities",
                    responsibility=record.responsibility_id,
                    view="review",
                    intent=item.intent_id,
                    action=item.action_id,
                    approval=item.approval_id,
                    revision=item.review_revision,
                    dt_workspace=workspace,
                ),
            }
        )
    for record in snapshot.records:
        if record.responsibility_id in decisions or record.state in {"completed", "cancelled"}:
            continue
        result.append(
            {
                "kind": "work",
                "id": record.responsibility_id,
                "title": record.title,
                "status": record.state,
                "updated_at": _seconds(record.updated_at),
                "href": _href(
                    "/responsibilities",
                    responsibility=record.responsibility_id,
                    view="overview",
                    dt_workspace=workspace,
                ),
            }
        )
    return result


@router.get("", response_model=ContinueList, response_model_exclude_unset=True)
async def list_targets(request: Request, response: Response, payload=Depends(require_auth)):
    _privacy(payload)
    response.headers.update(_PRIVATE)
    workspace = current_workspace_id()
    kept = await asyncio.to_thread(_places().recent)
    items = await _conversations(workspace, kept)
    reviews = await _reviews(request, payload, workspace, kept)
    work = await _work(request, payload, workspace)
    if reviews:
        try:
            with _review_actor(request, payload) as (service, proof, _, _):
                live = _ledger(service).live_revisions(
                    proof.principal_id,
                    proof.workspace_id,
                    ((review["id"], review["revision"]) for review in reviews),
                )
        except HTTPException:
            live = set()
        items.extend(review for review in reviews if (review["id"], review["revision"]) in live)
    items.extend(work)
    items.sort(
        key=lambda item: (item.get("guided") in _CHECK_PHASES, item["updated_at"]), reverse=True
    )
    return {"items": items[:3]}


@router.put("/place", status_code=204)
async def keep_place(
    request: Request,
    body: Annotated[ContinueConversationPlace | ContinueReviewPlace, Field(discriminator="kind")],
    payload=Depends(require_auth),
):
    _privacy(payload)
    places = _places()
    if isinstance(body, ContinueConversationPlace):
        store = get_session_store()
        row = await store.get_session(body.id)
        if not _is_conversation(row, current_workspace_id()) or not await _message_exists(
            store,
            body.id,
            body.message_id,
            body.branch_id,
        ):
            raise _unavailable()
        await asyncio.to_thread(
            places.keep,
            body.kind,
            body.id,
            message_id=body.message_id,
            branch_id=body.branch_id,
            view=body.view,
        )
    else:
        with _review_actor(request, payload) as (service, proof, _, _):
            record = _ledger(service).get(
                proof.principal_id,
                proof.workspace_id,
                str(body.id),
                body.revision,
            )
            if not record or not (await service.project(record, detail=True))["result"]:
                raise _unavailable()
            await asyncio.to_thread(
                places.keep,
                body.kind,
                str(body.id),
                revision=body.revision,
                section=body.section,
            )
    return Response(status_code=204, headers=_PRIVATE)
