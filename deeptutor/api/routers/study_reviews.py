"""Native account API for the private, single-source review pilot."""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
import re
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from deeptutor.api.routers.auth import require_auth
from deeptutor.api.routers.responsibilities import _capture, _container
from deeptutor.app.learning_offer_signals import OfferSourceUnavailable
from deeptutor.app.learning_offers import LearningOffersUnavailable, learning_source_href
from deeptutor.app.study_review import DEFAULT_CRITERIA, LEARNING_SOURCE_CRITERIA, PilotUnavailable
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.learning_offer_store import LearningOfferConflict
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.config import ProfileError
from deeptutor.services.responsibility.owner import OwnerError
from deeptutor.services.responsibility.study_review_errors import (
    StudyReviewConflict,
    StudyReviewNotFound,
)
from deeptutor.services.responsibility.study_review_guidance import (
    ANSWER_LIMIT,
    GuidanceAction,
    GuidancePhase,
)

router = APIRouter(prefix="/api/study-reviews", tags=["study-reviews"])
_SessionId = Annotated[str, StringConstraints(min_length=1, max_length=128)]
_Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
_Criterion = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
_MessageId = Annotated[int, Field(gt=0, strict=True)]
_OfferId = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]
_SourceDigest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
_CACHE_HEADERS = {"Cache-Control": "private, no-store"}
_UNAVAILABLE = "This review is unavailable."
_SOURCE_CHANGED = "The selected messages changed. Review the selection again."
_MAX_SQLITE_INTEGER = (1 << 63) - 1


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
    source_revision: _SourceDigest
    title: _Title
    criteria: Annotated[list[_Criterion], Field(min_length=1, max_length=20)]


class LearningOfferReviewAdmission(_Request):
    command_id: UUID
    offer_version: Annotated[int, Field(ge=1, strict=True)]
    source_revision: _SourceDigest
    title: _Title
    criteria: Annotated[list[_Criterion], Field(min_length=1, max_length=20)]


class LearningOfferReviewBrief(BaseModel):
    offer_id: _OfferId
    offer_version: int
    source_kind: Literal["mastery", "practice"]
    source_title: str
    source_label: str
    source_revision: _SourceDigest
    title: str
    criteria: list[str]
    source_href: str


class _OwnerAction(_Request):
    revision: Annotated[int, Field(ge=1, strict=True)]
    action: Literal["complete", "accept_partial", "request_changes", "cancel", "retry"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=600)] = ""
    command_id: UUID | None = None


class StudyReviewCustody(BaseModel):
    state: Literal["available", "source_withdrawn", "expired_cleanup_pending", "expired_removed"]
    expires_at: Annotated[
        float, Field(allow_inf_nan=False, description="Stored Unix time in seconds.")
    ]


class StudyReviewCustodyDetail(BaseModel):
    id: UUID
    revision: int
    custody: StudyReviewCustody
    review: dict[str, object] | None


class StudyReviewGuidedCommand(_Request):
    revision: Annotated[int, Field(ge=1, le=_MAX_SQLITE_INTEGER, strict=True)]
    version: Annotated[int, Field(ge=0, le=_MAX_SQLITE_INTEGER, strict=True)]
    action: GuidanceAction
    answer: Annotated[str, StringConstraints(max_length=ANSWER_LIMIT, strict=True)] | None = None

    @model_validator(mode="after")
    def answer_for_submission(self):
        if self.action in {"answer", "check"}:
            if not self.answer or not self.answer.strip() or "\0" in self.answer:
                raise ValueError("Enter an answer for this submission.")
        elif "answer" in self.model_fields_set:
            raise ValueError("Only a submission can include an answer.")
        return self


class StudyReviewGuidedView(BaseModel):
    id: str
    revision: int
    version: int
    phase: GuidancePhase
    source_kind: Literal["chat", "mastery", "practice"]
    position: int
    total: int
    used_help: bool
    title: str | None
    source_title: str | None
    source_label: str | None
    source_href: str | None
    question: str | None
    hint: str | None
    answer: str | None
    reference: str | None
    due_at: float | None
    answered: int
    assisted: int
    can_write: bool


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


def _offer_changed() -> HTTPException:
    return HTTPException(
        409,
        {
            "code": "offer_changed",
            "message": "This suggestion changed. Open the current suggestion.",
        },
        headers=_CACHE_HEADERS,
    )


def _learning_source_changed() -> HTTPException:
    return HTTPException(
        409,
        {"code": "source_changed", "message": "The learning source changed. Open a fresh brief."},
        headers=_CACHE_HEADERS,
    )


async def _offer_pin(request, service, proof, offer_id: str, version: int) -> tuple[dict, dict]:
    offers = _container(request).learning_offers
    try:
        signal = await asyncio.to_thread(offers.review_source, proof, offer_id, version)
        pin = {
            "kind": signal.kind,
            "resource_id": signal.resource_id,
            "item_id": signal.item_id,
            "evidence_id": signal.evidence_id,
            "offer_id": offer_id,
            "offer_version": version,
        }
        source = await service.learning_source(proof.workspace_id, pin)
        if await asyncio.to_thread(offers.review_source, proof, offer_id, version) != signal:
            raise _offer_changed()
        return {**pin, "digest": source["digest"], "source_title": source["source_title"]}, source
    except LearningOfferConflict as exc:
        raise _offer_changed() from exc
    except LearningOffersUnavailable as exc:
        raise HTTPException(404, _UNAVAILABLE, headers=_CACHE_HEADERS) from exc
    except OfferSourceUnavailable as exc:
        raise HTTPException(
            503, "The learning source is temporarily unavailable.", headers=_CACHE_HEADERS
        ) from exc
    except StudySourceUnavailable as exc:
        if exc.code == "withdrawn":
            raise _learning_source_changed() from exc
        raise


def _queue(service, ledger, proof, member, admission, pin):
    with service.actor(proof, write=True) as (profile, current_member):
        if current_member.selection() != member.selection():
            raise StudyReviewConflict()
        service.assert_model(current_member.selection())
        record = ledger.admit(
            proof.principal_id,
            proof.workspace_id,
            str(admission.command_id),
            pin,
            admission.title,
            admission.criteria,
            current_member.selection(),
            retention_seconds=profile.retention_days * 86400,
        )
    service.notify()
    return record


async def _items(service, ledger, proof, records: list[dict]) -> list[dict]:
    items = []
    for record in records:
        try:
            items.append(await service.project(record))
        except StudySourceUnavailable:
            continue
    live = ledger.live_revisions(
        proof.principal_id, proof.workspace_id, ((item["id"], item["revision"]) for item in items)
    )
    return [item for item in items if (item["id"], item["revision"]) in live]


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
                for key in (
                    "id",
                    "revision",
                    "status",
                    "phase",
                    "reason",
                    "created_at",
                    "updated_at",
                )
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


@router.get("/offers/{offer_id}", dependencies=[Depends(_private)])
async def preview_offer(
    request: Request,
    offer_id: _OfferId,
    version: Annotated[int, Query(ge=1)],
    payload=Depends(require_auth),
) -> LearningOfferReviewBrief:
    with _actor(request, payload, write=True) as (service, proof, _, member):
        service.assert_model(member.selection())
        pin, source = await _offer_pin(request, service, proof, offer_id, version)
        return LearningOfferReviewBrief(
            offer_id=offer_id,
            offer_version=version,
            source_kind=pin["kind"],
            source_title=source["source_title"],
            source_label=source["source_label"],
            source_revision=pin["digest"],
            title=("Review " + source["source_label"])[:120].rstrip(),
            criteria=list(LEARNING_SOURCE_CRITERIA),
            source_href=learning_source_href(
                pin["kind"], pin["resource_id"], pin["item_id"], proof.workspace_id
            ),
        )


@router.post("/offers/{offer_id}", status_code=201, dependencies=[Depends(_private)])
async def admit_offer(
    request: Request,
    offer_id: _OfferId,
    admission: LearningOfferReviewAdmission,
    payload=Depends(require_auth),
):
    with _actor(request, payload, write=True) as (service, proof, _, member):
        ledger = service.ledger()
        owner, workspace = proof.principal_id, proof.workspace_id
        command_id = str(admission.command_id)
        receipt = ledger.command(owner, workspace, command_id)
        if receipt:
            record = ledger.get(owner, workspace, receipt["id"], receipt["revision"])
            if not record:
                raise StudyReviewNotFound()
            pin = record["source"]
            if (
                receipt["action"] != "admit"
                or pin.get("offer_id") != offer_id
                or pin.get("offer_version") != admission.offer_version
                or pin["digest"] != admission.source_revision
                or record["title"] != admission.title
                or record["criteria"] != admission.criteria
            ):
                raise StudyReviewConflict()
            return await service.project(record)

        pin, _ = await _offer_pin(request, service, proof, offer_id, admission.offer_version)
        if pin["digest"] != admission.source_revision:
            raise _learning_source_changed()
        record = _queue(service, ledger, proof, member, admission, pin)
        return await service.project(record)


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
                or admission.session_id != pinned.get("session_id")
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
            key: source[key] for key in ("session_id", "source_title", "message_ids", "digest")
        }
        # A later, unselected branch tail can disappear without changing the brief.
        pinned["branch_id"] = source["message_ids"][-1]
        pinned["requested_branch_id"] = admission.branch_id
        record = _queue(service, ledger, proof, member, admission, pinned)
        return await service.project(record)


@router.get("", dependencies=[Depends(_private)])
async def list_reviews(
    request: Request,
    session_id: _SessionId | None = None,
    ready_only: bool = False,
    payload=Depends(require_auth),
):
    with _actor(request, payload) as (service, proof, _, _):
        ledger = service.ledger()
        rows = ledger.list(
            proof.principal_id,
            proof.workspace_id,
            session_id=session_id,
            ready_only=ready_only,
        )
        return {"items": await _items(service, ledger, proof, rows)}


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
        return {"items": await _items(service, ledger, proof, records)}


def _receipt_missing() -> HTTPException:
    return HTTPException(
        404,
        {
            "code": "receipt_missing",
            "message": "No saved review was found for this request.",
        },
        headers=_CACHE_HEADERS,
    )


@router.get("/commands/{command_id}", dependencies=[Depends(_private)])
async def recover_command(request: Request, command_id: UUID, payload=Depends(require_auth)):
    with _actor(request, payload) as (service, proof, _, _):
        ledger = service.ledger()
        owner, workspace = proof.principal_id, proof.workspace_id
        receipt = ledger.command(owner, workspace, str(command_id))
        if not receipt:
            raise _receipt_missing()
        target = receipt["id"], receipt["revision"]
        record = ledger.get(owner, workspace, *target)
        if not record:
            raise _receipt_missing()
        try:
            item = await _disposition(service, record, receipt["action"])
        except StudySourceUnavailable as exc:
            item, source_failure = None, exc
        else:
            source_failure = None
        with service.actor(proof):
            if not ledger.live_revisions(owner, workspace, [target]):
                raise _receipt_missing()
        if source_failure is not None:
            raise source_failure
        return item


def _get(service, proof, review_id, revision):
    record = service.ledger().get(proof.principal_id, proof.workspace_id, str(review_id), revision)
    if not record:
        raise StudyReviewNotFound()
    return record


async def _exact_detail(service, proof, review_id, revision, *, include_custody=False):
    ledger = service.ledger()
    target = (proof.principal_id, proof.workspace_id, str(review_id), revision)
    record = ledger.get(*target)
    current = None
    if record is not None:
        current = await service.projection_source(record)
        with service.actor(proof):
            pass
    elif not include_custody:
        raise StudyReviewNotFound()

    # Source resolution can outlast the stored deadline and even the cleanup sweep.
    retention = ledger.retention(*target)
    if retention is None:
        raise StudyReviewNotFound()
    review = None
    if retention.state == "live":
        if record is None:
            raise StudyReviewNotFound()
        if not include_custody:
            return service.project_record(record, current, detail=True)
        state = "available" if current is not None else "source_withdrawn"
        if current is not None:
            review = service.project_record(record, current, detail=True)
    else:
        if not include_custody:
            raise StudyReviewNotFound()
        state = retention.state

    return {
        "id": target[2],
        "revision": revision,
        "custody": {"state": state, "expires_at": retention.expires_at},
        "review": review,
    }


@router.get(
    "/{review_id}",
    dependencies=[Depends(_private)],
    responses={200: {"model": StudyReviewCustodyDetail | dict[str, object]}},
)
async def detail(
    request: Request,
    review_id: UUID,
    revision: Annotated[int, Query(ge=1)],
    include_custody: Annotated[
        bool, Query(description="Return the exact review and its private custody status.")
    ] = False,
    payload=Depends(require_auth),
):
    with _actor(request, payload) as (service, proof, _, _):
        return await _exact_detail(
            service, proof, review_id, revision, include_custody=include_custody
        )


async def _guide_projection(service, proof, review_id, revision):
    reviewed = await _exact_detail(service, proof, review_id, revision)
    if not reviewed["result"] or reviewed["status"] == "withdrawn":
        raise StudyReviewNotFound()
    return reviewed


async def _guide(request, payload, review_id, revision, command=None):
    writing = command is not None
    with _actor(request, payload, write=writing) as (service, proof, _, _):
        if writing:
            await _guide_projection(service, proof, review_id, revision)
        ledger = service.ledger()
        args = (proof.principal_id, proof.workspace_id, str(review_id), revision)
        with service.actor(proof, write=writing) as (profile, _):
            if command is None:
                guide = ledger.guided(*args)
            else:
                guide = ledger.guided_action(
                    *args,
                    command.version,
                    command.action,
                    answer=command.answer,
                    pilot_ends_at=profile.ends_at.timestamp(),
                )
        # The pin may be revoked while the owner's state is read or written.
        reviewed = await _guide_projection(service, proof, review_id, revision)
        question_only = guide["phase"] == "due"
        return StudyReviewGuidedView(
            id=str(review_id),
            revision=revision,
            source_kind=reviewed.get("source_kind", "chat"),
            can_write=profile.active(),
            **{
                key: None if question_only else reviewed.get(key)
                for key in ("title", "source_title", "source_label", "source_href")
            },
            **guide,
        )


@router.get(
    "/{review_id}/guided", dependencies=[Depends(_private)], response_model=StudyReviewGuidedView
)
async def guided(
    request: Request,
    review_id: UUID,
    revision: Annotated[int, Query(ge=1, le=_MAX_SQLITE_INTEGER)],
    payload=Depends(require_auth),
):
    return await _guide(request, payload, review_id, revision)


@router.post(
    "/{review_id}/guided", dependencies=[Depends(_private)], response_model=StudyReviewGuidedView
)
async def guided_action(
    request: Request,
    review_id: UUID,
    command: StudyReviewGuidedCommand,
    payload=Depends(require_auth),
):
    return await _guide(request, payload, review_id, command.revision, command)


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
                proof.principal_id,
                proof.workspace_id,
                str(review_id),
                operation.revision,
                operation.action,
                note=operation.note,
                command_id=str(operation.command_id) if operation.command_id else None,
            )
        service.notify()
        return await _disposition(service, row, operation.action)


def _literal_review_block(text: str) -> str:
    # A closing fence must have at least as many tildes as the opening fence.
    longest = max((len(run) for run in re.findall(r"~+", text)), default=0)
    fence = "~" * max(3, longest + 1)
    return f"{fence}\n{text}\n{fence}"


def _review_markdown(title: str, revision: int, result: dict, *, learning: bool) -> str:
    parts = ["# Study review", _literal_review_block(title), f"Revision {revision}", "## Recap"]
    parts.extend(_literal_review_block(row["text"]) for row in result["recap"])
    parts.extend(
        [
            "## Worked example",
            _literal_review_block(result["worked_example"]["text"]),
            "## Practice",
        ]
    )
    for index, row in enumerate(result["questions"], start=1):
        parts.extend(
            [
                f"### Question {index}",
                _literal_review_block(f"{row['question']}\n\nAnswer: {row['answer']}"),
            ]
        )
    sections = [*result["recap"], result["worked_example"], *result["questions"]]
    citations = {
        (item["message_id"], item["quote"]) for row in sections for item in row["citations"]
    }
    label = "Source passage" if learning else "Message"
    parts.extend(
        [
            "## Source citations",
            _literal_review_block(
                "\n\n".join(f"{label} {number}: {quote}" for number, quote in sorted(citations))
            ),
        ]
    )
    return "\n\n".join(parts) + "\n"


@router.get("/{review_id}/download", dependencies=[Depends(_private)])
async def download(
    request: Request,
    review_id: UUID,
    revision: Annotated[int, Query(ge=1)],
    payload=Depends(require_auth),
):
    with _actor(request, payload) as (service, proof, _, _):
        reviewed = await _exact_detail(service, proof, review_id, revision)
        result = reviewed["result"]
        if not result:
            raise StudyReviewNotFound()
        return Response(
            _review_markdown(
                reviewed["title"], revision, result, learning=bool(reviewed.get("source_kind"))
            ),
            media_type="text/markdown",
            headers={
                **_CACHE_HEADERS,
                "Content-Disposition": (
                    f'attachment; filename="study-review-{review_id}-r{revision}.md"'
                ),
            },
        )
