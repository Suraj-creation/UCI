"""Native account API for the private, one-conversation review pilot."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from deeptutor.api.routers.auth import require_auth
from deeptutor.api.routers.responsibilities import _capture, _container
from deeptutor.app.study_review import DEFAULT_CRITERIA, PilotUnavailable
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.config import ProfileError
from deeptutor.services.responsibility.owner import OwnerError
from deeptutor.services.responsibility.study_review_errors import (
    StudyReviewConflict,
    StudyReviewNotFound,
)

router = APIRouter(prefix="/api/study-reviews", tags=["study-reviews"])
_SessionId = Annotated[str, StringConstraints(min_length=1, max_length=128)]
_Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
_Criterion = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
_MessageId = Annotated[int, Field(gt=0, strict=True)]
_CACHE_HEADERS = {"Cache-Control": "private, no-store"}
_UNAVAILABLE = "This review is unavailable."
_SOURCE_CHANGED = "The selected messages changed. Review the selection again."


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _Selection(_Request):
    session_id: _SessionId
    branch_id: _MessageId | None = None
    message_ids: Annotated[list[_MessageId], Field(min_length=1, max_length=20)]

    @field_validator("message_ids")
    @classmethod
    def unique_messages(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Select each message once.")
        return values


class _Admission(_Selection):
    command_id: UUID
    source_revision: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    title: _Title
    criteria: Annotated[list[_Criterion], Field(min_length=1, max_length=20)]


class _OwnerAction(_Request):
    revision: Annotated[int, Field(ge=1, strict=True)]
    action: Literal["complete", "accept_partial", "request_changes", "cancel", "retry"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=600)] = ""
    command_id: UUID | None = None


def _private(response: Response) -> None:
    response.headers.update(_CACHE_HEADERS)


@contextmanager
def _actor(request: Request, payload, *, write=False):
    service = _container(request).study_reviews
    try:
        proof = _capture(request, payload)
        with service.actor(proof, write=write) as (profile, member):
            yield service, proof, profile, member
        # Queries may yield to a policy or identity change before returning.
        with service.actor(proof, write=write):
            pass
    except (AccessError, PilotUnavailable, StudyReviewNotFound, StudySourceUnavailable) as exc:
        raise HTTPException(404, _UNAVAILABLE, headers=_CACHE_HEADERS) from exc
    except StudyReviewConflict as exc:
        raise HTTPException(
            409,
            "The request or review version changed. Refresh and check the current status.",
            headers=_CACHE_HEADERS,
        ) from exc
    except (ProfileError, OwnerError) as exc:
        raise HTTPException(
            503, "Study review is temporarily unavailable.", headers=_CACHE_HEADERS
        ) from exc


async def _selected(service, workspace: str, selection: _Selection) -> dict:
    try:
        return await service.source(
            workspace,
            selection.session_id,
            branch_id=selection.branch_id,
            message_ids=selection.message_ids,
        )
    except StudySourceUnavailable as exc:
        raise HTTPException(409, _SOURCE_CHANGED, headers=_CACHE_HEADERS) from exc


async def _items(service, records: list[dict]) -> list[dict]:
    items = []
    for record in records:
        try:
            items.append(await service.project(record))
        except StudySourceUnavailable:
            continue
    return items


async def _disposition(service, record: dict, operation: str) -> dict:
    try:
        return await service.project(record)
    except StudySourceUnavailable:
        if operation != "cancel":
            raise
        # The authenticated owner can stop their run even if its source
        # disappeared. Keep enough of the receipt to confirm that fence.
        return {
            **{
                key: record[key]
                for key in ("id", "revision", "status", "phase", "reason", "created_at", "updated_at")
            },
            "title": "Study review",
            "session_id": "",
            "source_title": "",
            "older_source": False,
        }


@router.get("/availability", dependencies=[Depends(_private)])
async def availability(request: Request, payload=Depends(require_auth)):
    try:
        with _actor(request, payload) as (service, _, profile, _):
            service.ledger()
            return {"enabled": True, "can_prepare": profile.active()}
    except HTTPException:
        return {"enabled": False, "can_prepare": False}


@router.get("/source", dependencies=[Depends(_private)])
async def source_options(
    request: Request,
    session_id: _SessionId,
    branch_id: Annotated[int | None, Query(gt=0)] = None,
    payload=Depends(require_auth),
):
    with _actor(request, payload, write=True) as (service, proof, _, _):
        source = await service.source(proof.workspace_id, session_id, branch_id=branch_id)
        return {key: source[key] for key in ("session_id", "source_title", "branch_id", "messages")}


@router.post("/preview", dependencies=[Depends(_private)])
async def preview(request: Request, selection: _Selection, payload=Depends(require_auth)):
    with _actor(request, payload, write=True) as (service, proof, _, member):
        service.assert_model(member.selection())
        source = await _selected(service, proof.workspace_id, selection)
        return {
            "source_revision": source["digest"],
            "title": ("Review " + source["source_title"])[:120],
            "source_title": source["source_title"],
            "criteria": list(DEFAULT_CRITERIA),
            "message_count": len(source["message_ids"]),
        }


@router.post("", status_code=201, dependencies=[Depends(_private)])
async def admit(request: Request, admission: _Admission, payload=Depends(require_auth)):
    with _actor(request, payload, write=True) as (service, proof, _, member):
        ledger = service.ledger()
        owner, workspace = proof.principal_id, proof.workspace_id
        command_id = str(admission.command_id)
        receipt = ledger.command(owner, workspace, command_id)
        if receipt:
            record = ledger.get(owner, workspace, receipt["id"], receipt["revision"])
            if not record:
                raise StudyReviewNotFound()
            pinned = record["source"]
            if (
                receipt["action"] != "admit"
                or admission.session_id != pinned["session_id"]
                or admission.branch_id != pinned.get("requested_branch_id")
                or set(admission.message_ids) != set(pinned["message_ids"])
                or admission.source_revision != pinned["digest"]
                or admission.title != record["title"]
                or admission.criteria != record["criteria"]
            ):
                raise StudyReviewConflict()
            return await service.project(record)
        source = await _selected(service, workspace, admission)
        if source["digest"] != admission.source_revision:
            raise HTTPException(409, _SOURCE_CHANGED, headers=_CACHE_HEADERS)
        pinned = {
            key: source[key]
            for key in ("session_id", "source_title", "message_ids", "digest")
        }
        # A later, unselected branch tail can disappear without changing the brief.
        pinned["branch_id"] = source["message_ids"][-1]
        pinned["requested_branch_id"] = admission.branch_id
        with service.actor(proof, write=True) as (profile, current_member):
            if current_member.selection() != member.selection():
                raise StudyReviewConflict()
            service.assert_model(current_member.selection())
            record = ledger.admit(
                owner, workspace, command_id, pinned, admission.title, admission.criteria,
                current_member.selection(), retention_seconds=profile.retention_days * 86400,
            )
        service.notify()
        return await service.project(record)


@router.get("", dependencies=[Depends(_private)])
async def list_reviews(
    request: Request,
    session_id: _SessionId | None = None,
    ready_only: bool = False,
    payload=Depends(require_auth),
):
    with _actor(request, payload) as (service, proof, _, _):
        rows = service.ledger().list(
            proof.principal_id,
            proof.workspace_id,
            session_id=session_id,
            ready_only=ready_only,
        )
        return {"items": await _items(service, rows)}


@router.get("/commands", dependencies=[Depends(_private)])
async def recover_recent(request: Request, payload=Depends(require_auth)):
    with _actor(request, payload) as (service, proof, _, _):
        ledger = service.ledger()
        owner, workspace = proof.principal_id, proof.workspace_id
        records = [
            record
            for receipt in ledger.list_commands(owner, workspace)
            if receipt["action"] == "admit"
            if (record := ledger.get(owner, workspace, receipt["id"], receipt["revision"]))
        ]
        return {"items": await _items(service, records)}


@router.get("/commands/{command_id}", dependencies=[Depends(_private)])
async def recover_command(request: Request, command_id: UUID, payload=Depends(require_auth)):
    with _actor(request, payload) as (service, proof, _, _):
        ledger = service.ledger()
        owner, workspace = proof.principal_id, proof.workspace_id
        receipt = ledger.command(owner, workspace, str(command_id))
        if not receipt:
            raise HTTPException(
                404,
                {
                    "code": "receipt_missing",
                    "message": "No saved review was found for this request.",
                },
                headers=_CACHE_HEADERS,
            )
        record = ledger.get(owner, workspace, receipt["id"], receipt["revision"])
        if not record:
            raise StudyReviewNotFound()
        return await _disposition(service, record, receipt["action"])


def _get(service, proof, review_id, revision):
    record = service.ledger().get(proof.principal_id, proof.workspace_id, str(review_id), revision)
    if not record:
        raise StudyReviewNotFound()
    return record


@router.get("/{review_id}", dependencies=[Depends(_private)])
async def detail(
    request: Request,
    review_id: UUID,
    revision: Annotated[int, Query(ge=1)],
    payload=Depends(require_auth),
):
    with _actor(request, payload) as (service, proof, _, _):
        return await service.project(_get(service, proof, review_id, revision), detail=True)


@router.post("/{review_id}/action", dependencies=[Depends(_private)])
async def action(
    request: Request,
    review_id: UUID,
    operation: _OwnerAction,
    payload=Depends(require_auth),
):
    with _actor(request, payload, write=True) as (service, proof, _, _):
        record = _get(service, proof, review_id, operation.revision)
        if operation.action != "cancel":
            if (await service.project(record))["status"] == "withdrawn":
                raise StudyReviewNotFound()
        with service.actor(proof, write=True):
            row = service.ledger().action(
                proof.principal_id, proof.workspace_id, str(review_id),
                operation.revision, operation.action, note=operation.note,
                command_id=str(operation.command_id) if operation.command_id else None,
            )
        service.notify()
        return await _disposition(service, row, operation.action)


@router.get("/{review_id}/download", dependencies=[Depends(_private)])
async def download(
    request: Request,
    review_id: UUID,
    revision: Annotated[int, Query(ge=1)],
    payload=Depends(require_auth),
):
    with _actor(request, payload) as (service, proof, _, _):
        reviewed = await service.project(_get(service, proof, review_id, revision), detail=True)
        result = reviewed["result"]
        if not result:
            raise StudyReviewNotFound()
        text = [f"# {reviewed['title']}", "", f"Revision {revision}", "", "## Recap", ""]
        text.extend(f"{row['text']}\n" for row in result["recap"])
        text.extend(
            ["", "## Worked example", "", result["worked_example"]["text"], "", "## Practice", ""]
        )
        text.extend(f"- {row['question']}\n  {row['answer']}" for row in result["questions"])
        text.extend(["", "## Source citations", ""])
        sections = [*result["recap"], result["worked_example"], *result["questions"]]
        citations = {
            (item["message_id"], item["quote"]) for s in sections for item in s["citations"]
        }
        text.extend(f"- Message {num}: {quote}" for num, quote in sorted(citations))
        return Response(
            "\n".join(text) + "\n",
            media_type="text/markdown",
            headers={
                **_CACHE_HEADERS,
                "Content-Disposition": (
                    f'attachment; filename="study-review-{review_id}-r{revision}.md"'
                ),
            },
        )
