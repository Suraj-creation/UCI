"""Native account API for the private, single-source review pilot."""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
import logging
import math
import re
from typing import Annotated, Literal
from urllib.parse import urlencode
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
from starlette.concurrency import run_in_threadpool

from deeptutor.api.routers.auth import require_admin, require_auth
from deeptutor.api.routers.responsibilities import _capture, _container
from deeptutor.app import managed_brief, workspace_specialist
from deeptutor.app import research_connection as research
from deeptutor.app.learning_offer_signals import OfferSourceUnavailable
from deeptutor.app.learning_offers import LearningOffersUnavailable, learning_source_href
from deeptutor.app.study_review import (
    DEFAULT_CRITERIA,
    LEARNING_SOURCE_CRITERIA,
    STUDY_BRIEF_CRITERIA,
    STUDY_BRIEF_TITLE,
    InvalidVerifyCursor,
    PilotUnavailable,
    routine_practice_pin,
)
from deeptutor.app.study_review_checks import CheckItem, CheckOp, NativeUnavailable
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.learning_offer_store import LearningOfferConflict
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.config import ProfileError
from deeptutor.services.responsibility.owner import OwnerError
from deeptutor.services.responsibility.study_review_checks import Window
from deeptutor.services.responsibility.study_review_errors import (
    StudyReviewCapacity,
    StudyReviewConflict,
    StudyReviewNotFound,
    StudyReviewUnavailable,
)
from deeptutor.services.responsibility.study_review_guidance import (
    ANSWER_LIMIT,
    GuidanceAction,
    GuidancePhase,
)

logger = logging.getLogger(__name__)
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


class _ResearchOrigin(_Request):
    """A settled reply and the public request the learner reviewed.

    Only the reply is named. The question, branch and learning mode come from storage.
    """

    session_id: _SessionId
    answer_message_id: _MessageId
    public_query: Annotated[str, StringConstraints(max_length=1000)]
    goal: Annotated[str, StringConstraints(max_length=2000)] = ""
    depth: Literal["overview", "methods"]

    @field_validator("public_query")
    @classmethod
    def normalized_query(cls, value):
        return research.normalize_query(value)

    @field_validator("goal")
    @classmethod
    def normalized_goal(cls, value):
        return research.normalize_goal(value)

    def request(self) -> dict:
        return {"public_query": self.public_query, "goal": self.goal, "depth": self.depth}


class _ResearchAdmission(_ResearchOrigin):
    command_id: UUID
    proposal_digest: _SourceDigest


class _ResearchStop(_Request):
    revision: Annotated[int, Field(strict=True, ge=1, le=_MAX_SQLITE_INTEGER)]
    command_id: UUID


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


class _RoutineSource(_Request):
    practice_entry_id: Annotated[int, Field(gt=0, le=_MAX_SQLITE_INTEGER, strict=True)]


class _RoutineConfigure(_RoutineSource):
    command_id: UUID
    expected_revision: Annotated[int, Field(ge=0, le=_MAX_SQLITE_INTEGER, strict=True)]
    source_revision: _SourceDigest
    zone: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    minute_of_day: Annotated[int, Field(ge=0, le=1439, strict=True)]
    grace_minutes: Annotated[int, Field(ge=0, le=180, strict=True)]
    quiet_start_minute: Annotated[int, Field(ge=0, le=1439, strict=True)] | None = None
    quiet_end_minute: Annotated[int, Field(ge=0, le=1439, strict=True)] | None = None
    expires_at: Annotated[float, Field(gt=0, allow_inf_nan=False, strict=True)]
    max_occurrences: Annotated[int, Field(ge=1, le=30, strict=True)]


class _RoutineAction(_Request):
    command_id: UUID
    expected_revision: Annotated[int, Field(ge=1, le=_MAX_SQLITE_INTEGER, strict=True)]
    action: Literal["pause", "resume", "revoke"]


class _BriefPlacement(_Request):
    host: Literal["managed", "local"]
    worker_id: Annotated[str, StringConstraints(pattern=r"^w_[a-z0-9-]{1,32}$")]
    generation: Annotated[int, Field(ge=1, strict=True)]


class _BriefAdmission(_RoutineSource):
    command_id: UUID
    source_revision: _SourceDigest
    placement: _BriefPlacement | None = None


class _CourseFile(_Request):
    filename: Annotated[str, Field(min_length=1, max_length=120)]

    @field_validator("filename")
    @classmethod
    def course_filename(cls, value):
        if not workspace_specialist.allowed_filename(value):
            raise ValueError("Choose one top-level Markdown or text file")
        return value


class _ProposalAdmission(_CourseFile):
    command_id: UUID
    source_revision: _SourceDigest


class _BriefAnswer(_Request):
    command_id: UUID
    revision: Annotated[int, Field(ge=1, le=_MAX_SQLITE_INTEGER, strict=True)]
    blocker_id: UUID
    focus: Literal["explain", "apply", "compare"]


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


class GuidedWindow(_Request):
    tz: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    start: Annotated[int, Field(ge=0, le=1439, strict=True)]
    end: Annotated[int, Field(ge=1, le=1440, strict=True)]

    @model_validator(mode="after")
    def loads_and_lasts_an_hour(self):
        try:
            Window.parse({"tz": self.tz, "start": self.start, "end": self.end})
        except ValueError as exc:
            raise ValueError("Choose a known time zone and hours at least an hour apart.") from exc
        return self


_Confidence = Annotated[int, Field(ge=1, le=4, strict=True)]
_Rating = Literal["again", "hard", "good", "easy"]
_SelfAssessment = Literal["got_it", "partly", "not_yet"]
# The fields each action takes (FIRST_SLICE.md 6.1.1); any other field is a 422.
_ACTION_FIELDS = {
    "help": frozenset(),
    "reveal": frozenset(),
    "answer": frozenset({"answer"}),
    "advance": frozenset({"remind", "window"}),
    "check": frozenset({"answer", "confidence"}),
    "rate": frozenset({"rating"}),
    "self_assess": frozenset({"self_assessment"}),
    "remind": frozenset({"remind", "window"}),
}
_ACTION_REQUIRES = {
    "answer": "answer",
    "check": "answer",
    "rate": "rating",
    "self_assess": "self_assessment",
    "remind": "remind",
}
_OPTIONAL_FIELDS = ("answer", "confidence", "rating", "self_assessment", "remind", "window")


class StudyReviewCheckOpen(_Request):
    command_id: UUID
    revision: Annotated[int, Field(ge=1, le=_MAX_SQLITE_INTEGER, strict=True)]
    entry: Literal["due_checks", "continue", "direct"]


class StudyReviewCheckOpenResult(BaseModel):
    counted: bool


class StudyReviewGuidedCommand(_Request):
    command_id: UUID | None = None
    revision: Annotated[int, Field(ge=1, le=_MAX_SQLITE_INTEGER, strict=True)]
    version: Annotated[int, Field(ge=0, le=_MAX_SQLITE_INTEGER, strict=True)]
    action: GuidanceAction
    answer: Annotated[str, StringConstraints(max_length=ANSWER_LIMIT, strict=True)] | None = None
    confidence: _Confidence | None = None
    rating: _Rating | None = None
    self_assessment: _SelfAssessment | None = None
    remind: bool | None = None
    window: GuidedWindow | None = None

    @model_validator(mode="after")
    def fields_belong_to_the_action(self):
        taken = _ACTION_FIELDS[self.action]
        for name in _OPTIONAL_FIELDS:
            if name in self.model_fields_set and name not in taken:
                raise ValueError(f"The {self.action} action does not take {name}.")
        needed = _ACTION_REQUIRES.get(self.action)
        if needed is not None and getattr(self, needed) is None:
            raise ValueError(f"The {self.action} action needs {needed}.")
        if self.action in {"answer", "check"}:
            if not self.answer or not self.answer.strip() or "\0" in self.answer:
                raise ValueError("Enter an answer for this submission.")
        if self.action == "remind":
            if self.remind is True and self.window is None:
                raise ValueError("A reminder needs its hours.")
            if self.remind is not True and self.window is not None:
                raise ValueError("Hours belong to a reminder that is turned on.")
        elif self.action == "advance" and self.remind is True and self.window is None:
            raise ValueError("A reminder needs its hours.")
        return self


class GuidedCheckItem(BaseModel):
    kind: Literal["objective", "prose"]
    options: dict[str, str] | None
    multi: bool


class GuidedOutcome(BaseModel):
    state: Literal["pending", "recorded", "refused"]
    refusal: Literal["native_conflict", "native_source_unavailable", "access_lost"] | None
    rating: _Rating
    correct: bool | None
    self_report: bool
    recorded_at: float | None
    native_due_at: float | None
    preceded_by_native: bool


class GuidedNotice(BaseModel):
    state: Literal["pending", "deferred", "available", "acknowledged", "suppressed"]
    reason: str | None
    available_at: float | None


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
    binding: Literal["private", "practice"] = "private"
    check: GuidedCheckItem | None = None
    outcome: GuidedOutcome | None = None
    needs_rating: bool = False
    notice: GuidedNotice | None = None
    remind: bool = False
    can_remind: bool = False
    window: GuidedWindow | None = None
    scheduled_at: float | None = None
    submitted_at: float | None = None
    self_assessment: _SelfAssessment | None = None
    practised_at: float | None = None


class _NoticeAcknowledge(_Request):
    command_id: UUID
    reason: Literal["opened", "not_now"]


class _NoticeStop(_Request):
    command_id: UUID


class DueNotice(BaseModel):
    notice_id: str
    review_id: str
    revision: int
    due_at: float
    available_at: float
    href: str
    why: dict[str, object]


class DueNoticeList(BaseModel):
    items: list[DueNotice]
    count: int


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
    except (ProfileError, OwnerError, StudyReviewUnavailable) as exc:
        raise _store_unavailable() from exc


def _store_unavailable() -> HTTPException:
    return HTTPException(503, "Study review is temporarily unavailable.", headers=_CACHE_HEADERS)


def _ledger(service):
    """Open the store; an incompatible one is unavailable (503), never a version conflict."""
    try:
        return service.ledger()
    except StudyReviewConflict as exc:
        raise ProfileError("store_incompatible") from exc


@contextmanager
def _research(request: Request, payload, *, write=False):
    """`_actor` plus the research gate: the flag, an injected client and a capable store."""
    with _actor(request, payload, write=write) as (service, proof, profile, member):
        yield service, proof, profile, member, service.research_ledger(profile)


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


def _proposal_changed() -> HTTPException:
    return HTTPException(
        409,
        {
            "code": "proposal_changed",
            "message": "This research request changed. Review it again.",
        },
        headers=_CACHE_HEADERS,
    )


def _research_capacity_reached() -> HTTPException:
    return HTTPException(
        409,
        {
            "code": "capacity_reached",
            "message": (
                "You already have 3 research connections in progress. "
                "Stop one or wait for one to finish, then try again."
            ),
        },
        headers=_CACHE_HEADERS,
    )


def _origin_changed() -> HTTPException:
    return HTTPException(
        409, {"code": "source_changed", "message": _SOURCE_CHANGED}, headers=_CACHE_HEADERS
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
    return await run_in_threadpool(_read_availability, request, payload)


def _read_availability(request: Request, payload):
    service = _container(request).study_reviews
    if service.profile() is None:  # no pilot here: nothing to open and nothing to explain
        return {"enabled": False, "can_prepare": False, "reason": "not_member"}
    # Topology, storage and auth reasons are operator detail: a learner sees `unavailable`, or
    # `not_member` when only this account is outside the pilot.
    try:
        detail = service.availability_reason()
    except OwnerError:  # the owner is closing: busy, never a 500
        detail = "store_busy"
    if detail:
        admin = getattr(payload, "role", None) == "admin"
        return {
            "enabled": False,
            "can_prepare": False,
            "reason": detail if admin else "unavailable",
        }
    try:
        with _actor(request, payload) as (service, proof, profile, _):
            ledger = _ledger(service)
            status = {"enabled": True, "can_prepare": profile.active(), "reason": ""}
            if (
                proof.workspace_id
                and getattr(profile, "specialist_enabled", False)
                and profile.active()
                and getattr(ledger, "supports_workspace_proposals", False) is True
            ):
                status["specialist_enabled"] = True
            if proof.workspace_id is not None:
                try:
                    service.research_ledger(profile)
                    status["research_enabled"] = True
                except (PilotUnavailable, ProfileError, OwnerError, StudyReviewUnavailable):
                    pass  # absent means unavailable; the rest of the status is unaffected
            return status
    except HTTPException:
        return {"enabled": False, "can_prepare": False, "reason": "not_member"}


@router.get("/routine", dependencies=[Depends(_private)])
async def get_routine(request: Request, payload=Depends(require_auth)):
    with _actor(request, payload) as (service, proof, profile, _):
        ledger = service.routine_ledger(profile)
        return {
            "mode": profile.routine_mode,
            "routine": ledger.get_routine(proof.principal_id, proof.workspace_id),
        }


@router.post("/routine/source", dependencies=[Depends(_private)])
async def preview_routine_source(
    request: Request, selection: _RoutineSource, payload=Depends(require_auth)
):
    with _actor(request, payload, write=True) as (service, proof, profile, _):
        service.routine_ledger(profile)
        pin, source = await service.routine_source(proof.workspace_id, selection.practice_entry_id)
        with service.actor(proof, write=True) as (current, _):
            service.routine_ledger(current)
            return {
                "practice_entry_id": selection.practice_entry_id,
                "source_revision": pin["digest"],
                "source_label": source["source_label"],
            }


@router.put("/routine", dependencies=[Depends(_private)])
async def configure_routine(
    request: Request, command: _RoutineConfigure, payload=Depends(require_auth)
):
    with _actor(request, payload, write=True) as (service, proof, profile, _):
        ledger = service.routine_ledger(profile)
        config = command.model_dump(
            exclude={"command_id", "expected_revision", "source_revision", "practice_entry_id"}
        )
        config["pin"] = {
            **routine_practice_pin(command.practice_entry_id),
            "digest": command.source_revision,
        }
        args = (
            proof.principal_id,
            proof.workspace_id,
            str(command.command_id),
            command.expected_revision,
            config,
        )
        try:
            prior = ledger.routine_configuration_receipt(*args)
            if prior is not None:
                return {"routine": prior}
            pin, _ = await service.routine_source(proof.workspace_id, command.practice_entry_id)
            if config["pin"] != pin:
                raise _learning_source_changed()
            with service.actor(proof, write=True) as (current, _):
                routine = service.routine_ledger(current).configure_routine(*args)
        except ValueError as exc:
            raise HTTPException(
                422, "The routine schedule or limits are invalid.", headers=_CACHE_HEADERS
            ) from exc
        service.notify()
        return {"routine": routine}


@router.post("/routine/action", dependencies=[Depends(_private)])
async def control_routine(request: Request, command: _RoutineAction, payload=Depends(require_auth)):
    with _actor(request, payload, write=True) as (service, proof, profile, _):
        ledger = service.routine_ledger(profile)
        routine = ledger.control_routine(
            proof.principal_id,
            proof.workspace_id,
            str(command.command_id),
            command.expected_revision,
            command.action,
        )
        service.notify()
        return {"routine": routine}


@router.post("/proposals/source", dependencies=[Depends(_private)])
async def preview_proposal(request: Request, selection: _CourseFile, payload=Depends(require_auth)):
    with _actor(request, payload, write=True) as (service, proof, profile, _):
        service.specialist_ledger(profile)
        try:
            source = await service.specialist_source(proof.workspace_id, selection.filename)
        except StudySourceUnavailable as exc:
            raise StudyReviewConflict() from exc
        with service.actor(proof, write=True) as (current, _):
            service.specialist_ledger(current)
            return {
                "workspace_id": proof.workspace_id,
                "workspace_name": source["source_title"],
                "filename": selection.filename,
                "source_revision": source["digest"],
            }


@router.post("/proposals", status_code=201, dependencies=[Depends(_private)])
async def admit_proposal(
    request: Request, command: _ProposalAdmission, payload=Depends(require_auth)
):
    with _actor(request, payload, write=True) as (service, proof, profile, _):
        ledger = service.specialist_ledger(profile)
        owner, workspace = proof.principal_id, proof.workspace_id
        command_id = str(command.command_id)
        pin = {
            "kind": "workspace_file",
            "work_kind": workspace_specialist.WORK_KIND,
            "filename": command.filename,
            "digest": command.source_revision,
        }
        receipt = ledger.command(owner, workspace, command_id)
        if receipt:
            record = ledger.get(owner, workspace, receipt["id"], receipt["revision"])
            if record is None:
                raise StudyReviewNotFound()
            if receipt["action"] != "admit" or record["source"] != pin:
                raise StudyReviewConflict()
            return await _exact_detail(
                service, proof, record["id"], record["revision"], detail=False
            )
        try:
            source = await service.specialist_source(workspace, command.filename)
        except StudySourceUnavailable as exc:
            if exc.code == "withdrawn":
                raise StudyReviewConflict() from exc
            raise
        if source["digest"] != command.source_revision:
            raise StudyReviewConflict()
        with service.actor(proof, write=True) as (current, _):
            record = service.specialist_ledger(current).admit(
                owner,
                workspace,
                command_id,
                pin,
                workspace_specialist.TITLE,
                [workspace_specialist.CRITERION],
                workspace_specialist.SPECIALIST,
                retention_seconds=current.retention_days * 86400,
            )
        service.notify()
        return await _exact_detail(service, proof, record["id"], record["revision"], detail=False)


@router.get("/briefs/availability", dependencies=[Depends(_private)])
async def brief_availability(request: Request, payload=Depends(require_auth)):
    try:
        with _actor(request, payload) as (service, _, profile, _):
            service.brief_ledger(profile)
    except HTTPException:
        return {"enabled": False}
    return {"enabled": True}


@router.post("/briefs/source", dependencies=[Depends(_private)])
async def preview_brief_source(
    request: Request, selection: _RoutineSource, payload=Depends(require_auth)
):
    with _actor(request, payload, write=True) as (service, proof, profile, _):
        service.brief_ledger(profile)
        pin, source = await service.routine_source(proof.workspace_id, selection.practice_entry_id)
        with service.actor(proof, write=True) as (current, _):
            service.brief_ledger(current)
            worker = getattr(current, "brief_worker", None)
            available = worker and worker.expires_at > service._clock()
            return {
                **(
                    {"worker": {"worker_id": worker.worker_id, "generation": worker.generation}}
                    if available
                    else {}
                ),
                "practice_entry_id": selection.practice_entry_id,
                "source_revision": pin["digest"],
                "source_label": source["source_label"],
            }


@router.post("/briefs", status_code=201, dependencies=[Depends(_private)])
async def admit_brief(request: Request, command: _BriefAdmission, payload=Depends(require_auth)):
    with _actor(request, payload, write=True) as (service, proof, profile, member):
        ledger = service.brief_ledger(profile)
        owner, workspace = proof.principal_id, proof.workspace_id
        command_id = str(command.command_id)
        placement = command.placement.model_dump() if command.placement is not None else None
        receipt = ledger.command(owner, workspace, command_id)
        if receipt:
            record = ledger.get(owner, workspace, receipt["id"], receipt["revision"])
            if not record:
                raise StudyReviewNotFound()
            source = record["source"]
            if (
                receipt["action"] != "admit"
                or source.get("work_kind") != "study_brief"
                or source.get("item_id") != str(command.practice_entry_id)
                or source["digest"] != command.source_revision
                or source.get("brief_placement") != placement
            ):
                raise StudyReviewConflict()
            return await _exact_detail(
                service, proof, record["id"], record["revision"], detail=False
            )

        pin, _ = await service.routine_source(workspace, command.practice_entry_id)
        if pin["digest"] != command.source_revision:
            raise _learning_source_changed()
        with service.actor(proof, write=True) as (current, current_member):
            if current_member.selection() != member.selection():
                raise StudyReviewConflict()
            model = current_member.selection()
            if placement:
                try:
                    managed_brief.selected(current, placement)
                except managed_brief.WorkerRevoked as exc:
                    raise StudyReviewConflict() from exc
                model = managed_brief.wire.MODEL
                pin = {**pin, "brief_placement": placement}
            else:
                service.assert_model(model)
            ledger = service.brief_ledger(current)
            record = ledger.admit(
                owner,
                workspace,
                command_id,
                {**pin, "work_kind": "study_brief"},
                STUDY_BRIEF_TITLE,
                STUDY_BRIEF_CRITERIA,
                model,
                retention_seconds=current.retention_days * 86400,
            )
        service.notify()
        return await _exact_detail(service, proof, record["id"], record["revision"], detail=False)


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
        ledger = _ledger(service)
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
        service._crash("after_offer_admission")
        return await service.project(record)


@router.post("", status_code=201, dependencies=[Depends(_private)])
async def admit(request: Request, admission: _Admission, payload=Depends(require_auth)):
    with _actor(request, payload, write=True) as (service, proof, _, member):
        ledger = _ledger(service)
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
        ledger = _ledger(service)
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
        ledger = _ledger(service)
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


def _review_unavailable() -> HTTPException:
    return HTTPException(
        404,
        {"code": "review_unavailable", "message": "This check is no longer available."},
        headers=_CACHE_HEADERS,
    )


def _require_research_retention(ledger, proof, work_id, revision, *, receipt=False):
    retention = ledger.retention(
        proof.principal_id, proof.workspace_id, work_id, revision, kind="research"
    )
    if retention is None:
        if receipt:
            raise _receipt_missing()
        raise StudyReviewNotFound()
    if retention.state != "live":
        if receipt:
            raise HTTPException(
                410,
                {
                    "code": "receipt_expired",
                    "message": "The request was saved, but its research connection has expired.",
                },
                headers=_CACHE_HEADERS,
            )
        raise StudyReviewNotFound()


async def _research_projection(
    service, ledger, proof, record, *, detail=False, receipt=False, stopped=False
):
    try:
        current = await service.projection_source(record)
    except StudySourceUnavailable:
        if not stopped:
            raise
        current = None  # A committed stop remains readable when its source is unavailable.
    with service.actor(proof) as (profile, _):
        service.research_ledger(profile)
        _require_research_retention(
            ledger, proof, record["id"], record["revision"], receipt=receipt
        )
        return research.project(record, current, detail=detail)


_CHECK_RECEIPTS = ("guided:", "notice:", "check_open:", "check_open_uncounted:")


@router.get("/commands/{command_id}", dependencies=[Depends(_private)])
async def recover_command(request: Request, command_id: UUID, payload=Depends(require_auth)):
    with _actor(request, payload) as (service, proof, _, _):
        ledger = _ledger(service)
        owner, workspace = proof.principal_id, proof.workspace_id
        receipt = ledger.command(owner, workspace, str(command_id))
        if not receipt:
            seen = ledger.receipt(owner, workspace, str(command_id))
            if seen and seen["action"].startswith(_CHECK_RECEIPTS):
                raise _review_unavailable()  # the review is retired; its receipt is no proof
            raise _receipt_missing()
        target = receipt["id"], receipt["revision"]
        record = ledger.get(owner, workspace, *target)
        if not record:
            raise _receipt_missing()
        if receipt["action"].startswith(_CHECK_RECEIPTS):
            return await _check_receipt(service, ledger, proof, receipt, record)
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


@router.post(
    "/research-connections/preview",
    response_model=research.ResearchConnectionPreview,
    dependencies=[Depends(_private)],
)
async def preview_research(
    request: Request, selection: _ResearchOrigin, payload=Depends(require_auth)
):
    """The exact proposal a learner would approve. Nothing is written, searched or inferred."""
    with _research(request, payload) as (service, proof, _, _, _):
        origin = await service.research_origin(
            proof.workspace_id, selection.session_id, selection.answer_message_id
        )
        with service.actor(proof) as (profile, member):
            service.research_ledger(profile)
            return research.proposal(
                proof.workspace_id,
                origin,
                selection.request(),
                selection=member.selection(),
                model_identity=service.research_model_identity(member.selection()),
                profile_days=profile.retention_days,
            )


@router.post(
    "/research-connections",
    status_code=201,
    response_model=research.ResearchConnectionDetail,
    dependencies=[Depends(_private)],
)
async def admit_research(
    request: Request, admission: _ResearchAdmission, payload=Depends(require_auth)
):
    with _research(request, payload, write=True) as (service, proof, profile, member, ledger):
        owner, workspace = proof.principal_id, proof.workspace_id
        command_id = str(admission.command_id)
        requested = admission.request()
        receipt = ledger.receipt(owner, workspace, command_id, kind="research")
        if receipt:
            # Recover the original admission before reading any source: a later edit of the
            # conversation cannot break a retry of the command that already committed.
            record = ledger.get(
                owner, workspace, receipt["id"], receipt["revision"], kind="research"
            )
            if not record:
                _require_research_retention(
                    ledger, proof, receipt["id"], receipt["revision"], receipt=True
                )
                raise _receipt_missing()
            pinned = record["source"]
            if (
                receipt["action"] != "research:admit"
                or admission.session_id != pinned["session_id"]
                or admission.answer_message_id != pinned["message_ids"][1]
                or requested != pinned["request"]
                or admission.proposal_digest != pinned["proposal_digest"]
            ):
                raise StudyReviewConflict()
            return await _research_projection(
                service, ledger, proof, record, detail=True, receipt=True
            )
        try:
            origin = await service.research_origin(
                workspace, admission.session_id, admission.answer_message_id
            )
        except StudySourceUnavailable as exc:
            raise _origin_changed() from exc
        identity = service.research_model_identity(member.selection())
        proposal = research.proposal(
            workspace,
            origin,
            requested,
            selection=member.selection(),
            model_identity=identity,
            profile_days=profile.retention_days,
        )
        if proposal["proposal_digest"] != admission.proposal_digest:
            raise _proposal_changed()
        with service.actor(proof, write=True) as (current, current_member):
            if current_member.selection() != member.selection():
                raise StudyReviewConflict()
            if research.retention_days(current.retention_days) != research.retention_days(
                profile.retention_days
            ):
                raise _proposal_changed()
            service.research_ledger(current)
            service.assert_model(current_member.selection())
            try:
                record = ledger.admit_research(
                    owner,
                    workspace,
                    command_id,
                    research.research_pin(origin, requested, identity, proposal["proposal_digest"]),
                    current_member.selection(),
                    retention_seconds=research.retention_days(current.retention_days) * 86400,
                )
            except StudyReviewCapacity as exc:
                raise _research_capacity_reached() from exc
        service.notify()
        return research.project(record, origin, detail=True)


@router.get(
    "/research-connections",
    response_model=research.ResearchConnectionList,
    dependencies=[Depends(_private)],
)
async def list_research(
    request: Request, session_id: _SessionId | None = None, payload=Depends(require_auth)
):
    with _research(request, payload) as (service, proof, _, _, ledger):
        items = []
        for record in ledger.list(
            proof.principal_id, proof.workspace_id, session_id=session_id, kind="research"
        ):
            try:
                current = await service.projection_source(record)
            except StudySourceUnavailable:
                continue
            items.append(research.project(record, current))
        with service.actor(proof) as (profile, _):
            service.research_ledger(profile)
            live = ledger.live_revisions(
                proof.principal_id,
                proof.workspace_id,
                ((item["id"], item["revision"]) for item in items),
            )
            return {"items": [item for item in items if (item["id"], item["revision"]) in live]}


@router.get(
    "/research-connections/commands/{command_id}",
    response_model=research.ResearchConnectionItem,
    dependencies=[Depends(_private)],
)
async def recover_research_command(
    request: Request, command_id: UUID, payload=Depends(require_auth)
):
    with _research(request, payload) as (service, proof, _, _, ledger):
        owner, workspace = proof.principal_id, proof.workspace_id
        receipt = ledger.receipt(owner, workspace, str(command_id), kind="research")
        if not receipt:
            raise _receipt_missing()
        target = receipt["id"], receipt["revision"]
        record = ledger.get(owner, workspace, *target, kind="research")
        if not record:
            _require_research_retention(ledger, proof, *target, receipt=True)
            raise _receipt_missing()
        return await _research_projection(service, ledger, proof, record, receipt=True)


@router.get(
    "/research-connections/{work_id}",
    response_model=research.ResearchConnectionDetail,
    dependencies=[Depends(_private)],
)
async def research_detail(
    request: Request,
    work_id: UUID,
    revision: Annotated[int, Query(ge=1, le=_MAX_SQLITE_INTEGER)],
    payload=Depends(require_auth),
):
    with _research(request, payload) as (service, proof, _, _, ledger):
        target = (proof.principal_id, proof.workspace_id, str(work_id), revision)
        record = ledger.get(*target, kind="research")
        if record is None:
            raise StudyReviewNotFound()
        return await _research_projection(service, ledger, proof, record, detail=True)


@router.post(
    "/research-connections/{work_id}/stop",
    response_model=research.ResearchConnectionItem,
    dependencies=[Depends(_private)],
)
async def stop_research(
    request: Request, work_id: UUID, body: _ResearchStop, payload=Depends(require_auth)
):
    with _research(request, payload, write=True) as (service, proof, _, _, ledger):
        record = ledger.stop_research(
            proof.principal_id,
            proof.workspace_id,
            str(work_id),
            body.revision,
            str(body.command_id),
        )
        return await _research_projection(
            service, ledger, proof, record, receipt=True, stopped=True
        )


def _source_busy(service, proof) -> HTTPException:
    """A source that cannot be read right now is a 503, unless access is gone (then a 404)."""
    with service.actor(proof):
        pass
    return _store_unavailable()


async def _check_receipt(service, ledger, proof, receipt: dict, record: dict) -> dict:
    """A check receipt and whether its exact revision is still available."""
    target = receipt["id"], receipt["revision"]
    try:
        available = await service.projection_source(record) is not None
    except StudySourceUnavailable as exc:
        raise _source_busy(service, proof) from exc
    with service.actor(proof):
        if not ledger.live_revisions(proof.principal_id, proof.workspace_id, [target]):
            raise _review_unavailable()
    return {
        "command_id": receipt["command_id"],
        "action": receipt["action"],
        "review_id": receipt["id"],
        "revision": receipt["revision"],
        "accepted_at": receipt["created_at"],
        "available": available,
    }


def _notice_href(review_id: str, revision: int, workspace: str) -> str:
    query = urlencode(
        {"study_review": review_id, "revision": revision, "guided": 1, "dt_workspace": workspace}
    )
    return "/responsibilities?" + query


@router.get("/notices", dependencies=[Depends(_private)], response_model=DueNoticeList)
async def list_notices(request: Request, payload=Depends(require_auth)):
    with _actor(request, payload) as (service, proof, profile, _):
        ledger = _ledger(service)
        owner, workspace = proof.principal_id, proof.workspace_id
        items = []
        for row in ledger.list_notices(owner, workspace, 20):
            record = ledger.get(owner, workspace, row["review_id"], row["revision"])
            if record is None:
                continue
            try:
                current = await service.projection_source(record)
            except StudySourceUnavailable:
                continue  # an unreadable source is not a withdrawal: omit it, change nothing
            if current is None:
                if profile.enabled:  # `enabled: false` suppresses nothing (8.4)
                    ledger.suppress_notices(
                        owner,
                        workspace,
                        "stale",
                        review_id=row["review_id"],
                        revision=row["revision"],
                    )
                continue
            items.append(
                DueNotice(
                    notice_id=row["notice_id"],
                    review_id=row["review_id"],
                    revision=row["revision"],
                    due_at=row["due_at"],
                    available_at=row["available_at"],
                    href=_notice_href(row["review_id"], row["revision"], workspace),
                    why={
                        "trigger": "check_due",
                        "rule_id": "s1.check_due.v1",
                        "scheduled_at": row["scheduled_at"],
                        "due_at": row["due_at"],
                        "window": row["window"],
                    },
                )
            )
        return DueNoticeList(items=items, count=len(items))


@router.post(
    "/notices/{notice_id}/acknowledge",
    dependencies=[Depends(_private)],
    response_model=GuidedNotice,
)
async def acknowledge_notice(
    request: Request, notice_id: _OfferId, body: _NoticeAcknowledge, payload=Depends(require_auth)
):
    with _actor(request, payload, write=True) as (service, proof, _, _):
        with service.actor(proof, write=True):
            return _ledger(service).acknowledge_notice(
                proof.principal_id,
                proof.workspace_id,
                notice_id,
                str(body.command_id),
                body.reason,
            )


@router.post(
    "/notices/{notice_id}/stop", dependencies=[Depends(_private)], response_model=GuidedNotice
)
async def stop_notice(
    request: Request, notice_id: _OfferId, body: _NoticeStop, payload=Depends(require_auth)
):
    with _actor(request, payload, write=True) as (service, proof, _, _):
        with service.actor(proof, write=True):
            return _ledger(service).stop_notice(
                proof.principal_id, proof.workspace_id, notice_id, str(body.command_id)
            )


def _suppress_small_cells(value, *, minimum: int = 5):
    """Replace every count below `minimum` with `None`. Returns the value and what was hidden."""
    if isinstance(value, dict):
        hidden = False
        result = {}
        for key, item in value.items():
            result[key], flag = _suppress_small_cells(item, minimum=minimum)
            hidden |= flag
        return result, hidden
    if isinstance(value, list):
        pairs = [_suppress_small_cells(item, minimum=minimum) for item in value]
        return [item for item, _ in pairs], any(flag for _, flag in pairs)
    if type(value) is int and value < minimum:
        return None, True
    return value, False


def _operator(request: Request, payload):
    """Admin routes need a native session of their own and never return learner content."""
    try:
        _capture(request, payload)
    except AccessError as exc:
        raise HTTPException(404, _UNAVAILABLE, headers=_CACHE_HEADERS) from exc
    return _container(request).study_reviews


@router.get("/operator/summary", dependencies=[Depends(_private)])
async def operator_summary(
    request: Request,
    days: Annotated[int, Query()] = 7,
    since: Annotated[float | None, Query()] = None,
    until: Annotated[float | None, Query()] = None,
    payload=Depends(require_admin),
):
    if days not in (7, 30, 90):
        raise HTTPException(422, "Choose 7, 30 or 90 days.", headers=_CACHE_HEADERS)
    if since is not None or until is not None:
        if (
            since is None
            or until is None
            or not math.isfinite(since)
            or not math.isfinite(until)
            or since < 0
            or since >= until
        ):
            raise HTTPException(422, "Choose a valid reporting window.", headers=_CACHE_HEADERS)
    service = _operator(request, payload)
    try:
        _ledger(service)
        summary = await service.operator_summary(days, since=since, until=until)
    except (ProfileError, OwnerError, StudyReviewUnavailable) as exc:
        raise _store_unavailable() from exc
    counts = {key: value for key, value in summary.items() if key != "days"}
    cells, suppressed = _suppress_small_cells(counts)
    return {**cells, "days": days, "suppressed": suppressed}


@router.get("/operator/outcome-links/verify", dependencies=[Depends(_private)])
async def verify_outcome_links(
    request: Request,
    limit: Annotated[int, Query(ge=1, le=1000)] = 200,
    after: Annotated[str | None, Query(max_length=1024)] = None,
    payload=Depends(require_admin),
):
    service = _operator(request, payload)
    try:
        _ledger(service)
        return await service.verify_outcome_links(limit, after)
    except InvalidVerifyCursor as exc:
        raise HTTPException(422, "Invalid cursor.", headers=_CACHE_HEADERS) from exc
    except (ProfileError, OwnerError, StudyReviewUnavailable) as exc:
        raise _store_unavailable() from exc


def _get(service, proof, review_id, revision):
    record = _ledger(service).get(proof.principal_id, proof.workspace_id, str(review_id), revision)
    if not record:
        raise StudyReviewNotFound()
    return record


async def _exact_detail(service, proof, review_id, revision, *, include_custody=False, detail=True):
    ledger = _ledger(service)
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
            return service.project_record(record, current, detail=detail)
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
    with _actor(request, payload) as (service, proof, profile, _):
        found = await _exact_detail(
            service, proof, review_id, revision, include_custody=include_custody
        )
        review = found["review"] if include_custody else found
        if (
            review is not None
            and review.get("result")
            and not (review.get("brief") or review.get("specialist"))
        ):
            held = await _held_back(service, proof, profile, review_id, revision)
            review["held_back"] = int(held)
            if held:
                review["result"] = _without_held_question(review["result"])
        return found


async def _held_back(service, proof, profile, review_id, revision) -> bool:
    """Whether the generated check question stays out of the result (FIRST_SLICE.md 6.3)."""
    ledger = _ledger(service)
    args = (proof.principal_id, proof.workspace_id, str(review_id), revision)
    prospective = "private"
    if ledger.guided_status(*args) is None:
        record = ledger.get(*args)
        if record is not None:
            prospective, _ = await _prospective_binding(service, profile, record)
    return ledger.held_back(*args, prospective)


def _without_held_question(result: dict) -> dict:
    return {**result, "questions": result["questions"][:-1]}


async def _prospective_binding(service, profile, record: dict) -> tuple[str, str]:
    """The binding a new guidance row would take, and why (FIRST_SLICE.md 6.1.1).

    A withdrawn Practice entry is no review at all (404); an unreadable one only keeps this
    review private. The ledger uses the answer only when it creates the row.
    """
    pin = record["source"]
    if not profile.native_check:
        return "private", "native_check_off"
    if pin.get("kind") != "practice":
        return "private", "not_practice"
    reason = await service.port.bind_reason(record["workspace_id"], pin)
    if reason == "withdrawn":
        raise StudyReviewNotFound()
    return ("practice", "bound") if reason == "bound" else ("private", reason)


async def _guide_projection(service, proof, review_id, revision):
    reviewed = await _exact_detail(service, proof, review_id, revision)
    if (
        not reviewed["result"]
        or reviewed["status"] == "withdrawn"
        or reviewed.get("brief")
        or reviewed.get("specialist")
    ):
        raise StudyReviewNotFound()
    return reviewed


def _native_unavailable() -> HTTPException:
    return HTTPException(
        503,
        {
            "code": "native_source_unavailable",
            "message": "Practice is temporarily unavailable. Your check is still due.",
        },
        headers=_CACHE_HEADERS,
    )


def _invalid_command() -> HTTPException:
    return HTTPException(422, "This command is not valid for this review.", headers=_CACHE_HEADERS)


_CHOICE_SEPARATORS = re.compile(r"[,;，；\s]+")


def _reference(item: CheckItem) -> str:
    """The Practice answer key, with the option text for a choice item (FIRST_SLICE.md 6.1.2)."""
    answer = item.correct_answer.strip()
    if not item.options:
        return answer
    parts = {part.upper() for part in _CHOICE_SEPARATORS.split(answer) if part}
    chosen = [
        key
        for key, text in item.options.items()
        if key.upper() in parts or text.strip().casefold() == answer.casefold()
    ]
    return "; ".join(f"{key}. {item.options[key]}" for key in chosen) or answer


def _write(service, proof):
    """Authority re-validated with no await before the learner-originated ledger write.

    The router awaits Practice between its first actor check and the write; a poll that observed
    a revocation in that gap must stop tx1 (FIRST_SLICE.md 6.9, AC-8, AC-67 c).
    """
    return service.actor(proof, write=True)


async def _apply(service, ledger, proof, profile, record: dict, args, command, binding: str):
    """Run one guided command and return the guidance projection (one ledger write path each).

    A practice-bound `check` or `rate` is the native path of FIRST_SLICE.md 2.4: tx1, then the
    one Practice write through the port (which commits tx2 before it releases the key). A
    command whose receipt exists is a replay: it writes nothing and projects the link's true
    state.
    """
    owner, workspace, review_id, revision = args
    action = command.action
    command_id = None if command.command_id is None else str(command.command_id)
    window = None if command.window is None else command.window.model_dump()
    answer = command.answer.strip() if action == "check" else command.answer
    current = ledger.guided(*args, binding)
    practice = current["binding"] == "practice"
    options = {
        "pilot_ends_at": profile.ends_at.timestamp(),
        "binding": binding,
        "due_notices": profile.due_notices,
    }
    shared = {
        "answer": answer,
        "command_id": command_id,
        "confidence": command.confidence,
        "self_assessment": command.self_assessment,
        "remind": command.remind,
        "window": window,
    }
    if action == "rate" and not practice:
        raise StudyReviewConflict("Guided review action is unavailable")
    if not (practice and action in {"check", "rate"}):
        with _write(service, proof):
            return ledger.guided_action(*args, command.version, action, **shared, **options)
    if command_id is None:
        raise _invalid_command()
    pin = record["source"]
    if ledger.command(owner, workspace, command_id) is not None:
        # Replay: the receipt exists, so nothing is written and Practice is not read.
        with _write(service, proof):
            if action == "check":
                return ledger.guided_action(*args, command.version, action, **shared, **options)
            ledger.rate(
                *args,
                command.version,
                command_id=command_id,
                rating=command.rating,
                entry_id=int(pin["item_id"]),
                entry_version=0,
            )
            return ledger.guided(*args, binding)
    wanted = "due" if action == "check" else "submitted"
    if current["version"] != command.version or current["phase"] != wanted:
        raise StudyReviewConflict("Guided review version changed")
    native_owner = service.native_write_owner()
    if native_owner is None:
        raise _store_unavailable()  # only the process holding the store lock writes Practice
    try:
        item = await service.port.check_item(workspace, pin)
        preceded = (
            await service.port.native_since(
                workspace, item.entry_id, current["scheduled_at"], exclude=(review_id, revision)
            )
            is not None
        )
    except NativeUnavailable as exc:
        raise _native_unavailable() from exc
    if service.native_write_owner() is not native_owner:
        raise _store_unavailable()
    if action == "check" and item.kind == "prose":
        if command.confidence is not None:  # the rating step, not this one, makes the link
            raise StudyReviewConflict("Guided review action is unavailable")
        with _write(service, proof):
            return ledger.guided_action(*args, command.version, action, **shared, **options)
    if (action == "check") != (item.kind == "objective"):
        raise StudyReviewConflict("Guided review action is unavailable")
    with _write(service, proof):  # no await from here to the end of tx1
        if action == "check":
            frozen = ledger.submit_check(
                *args,
                command.version,
                command_id=command_id,
                answer=answer,
                confidence=command.confidence,
                entry_id=item.entry_id,
                entry_version=item.version,
                correct=bool(item.grade(answer)),
                preceded_by_native=preceded,
            )
        else:
            frozen = ledger.rate(
                *args,
                command.version,
                command_id=command_id,
                rating=command.rating,
                entry_id=item.entry_id,
                entry_version=item.version,
                preceded_by_native=preceded,
            )
    service._crash("after_tx1")
    if not frozen["replayed"]:
        op = CheckOp.from_frozen(frozen, owner_id=owner, review_id=review_id, revision=revision)
        await service.port.record(workspace, pin, op, ledger)  # recorded, refused or pending
    return ledger.guided(*args, binding)


async def _native_view(service, record: dict, guide: dict) -> dict:
    """What only Practice can supply for a practice-bound review: the item, key and practice."""
    phase, pin, workspace = guide["phase"], record["source"], record["workspace_id"]
    extra: dict = {"practised_at": None}
    if phase in {"scheduled", "due"}:
        extra["practised_at"] = await service.port.practised_at(
            workspace,
            pin,
            guide["scheduled_at"],
            exclude=(record["id"], record["revision"]),
        )
    if phase not in {"due", "submitted", "checked"}:
        return extra
    try:
        item = await service.port.check_item(workspace, pin)
    except NativeUnavailable as exc:
        if phase == "due":
            raise _native_unavailable() from exc
        return extra  # the outcome stays readable while Practice is busy
    extra["question"] = item.question
    extra["check"] = GuidedCheckItem(kind=item.kind, options=item.options, multi=item.multi)
    if phase in {"submitted", "checked"}:
        extra["reference"] = _reference(item)
    return extra


async def _guide_source(service, ledger, proof, args):
    """The exact-revision projection; an unreadable Practice source is 503 once a check exists.

    A withdrawn source, a lost scope or an unknown review is the generic 404. When the review's
    own Practice entry cannot be read at all, a due check is told it is still due (nothing is
    written, AC-23), and a check already submitted is told the state cannot be confirmed right
    now. Neither claims a result.
    """
    try:
        await _guide_projection(service, proof, args[2], args[3])
    except StudySourceUnavailable as exc:
        status = ledger.guided_status(*args)
        record = ledger.get(*args)
        if exc.code == "unavailable" and status is not None and record is not None:
            if record["source"].get("kind") == "practice":
                if status["phase"] == "due":
                    raise _native_unavailable() from exc
                if status["phase"] in {"submitted", "checked"}:
                    raise _store_unavailable() from exc
        raise


async def _guide(request, payload, review_id, revision, command=None):
    writing = command is not None
    with _actor(request, payload, write=writing) as (service, proof, _, _):
        ledger = _ledger(service)
        args = (proof.principal_id, proof.workspace_id, str(review_id), revision)
        await _guide_source(service, ledger, proof, args)
        record = ledger.get(*args)
        if record is None:
            raise StudyReviewNotFound()
        with service.actor(proof, write=writing) as (profile, _):
            fresh = ledger.guided_status(*args) is None
            binding, reason = ("private", "")
            if fresh:
                binding, reason = await _prospective_binding(service, profile, record)
            try:
                if command is None:
                    guide = ledger.guided(*args, binding)
                else:
                    guide = await _apply(
                        service, ledger, proof, profile, record, args, command, binding
                    )
            except ValueError as exc:
                raise _invalid_command() from exc
            if fresh and command is not None:
                logger.info(
                    "study_review.guidance_bound",
                    extra={
                        "event": "study_review.guidance_bound",
                        "review_id": args[2],
                        "revision": revision,
                        "binding": guide["binding"],
                        # another first command may have bound the row before this one
                        "reason": reason
                        if guide["binding"] == binding
                        else "bound_by_other_request",
                    },
                )
            native = (
                await _native_view(service, record, guide) if guide["binding"] == "practice" else {}
            )
        # The pin may be revoked while the owner's state is read or written.
        try:
            reviewed = await _guide_projection(service, proof, review_id, revision)
        except StudySourceUnavailable as exc:
            raise _source_busy(service, proof) from exc  # saved, but the reply cannot be built
        question_only = guide["phase"] == "due"
        return StudyReviewGuidedView(
            id=str(review_id),
            revision=revision,
            source_kind=reviewed.get("source_kind", "chat"),
            can_write=profile.active(),
            can_remind=profile.due_notices == "visible",  # V6: `shadow` shows no remind control
            **{
                key: None if question_only else reviewed.get(key)
                for key in ("title", "source_title", "source_label", "source_href")
            },
            **{**guide, **native},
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


@router.post(
    "/{review_id}/guided/open",
    dependencies=[Depends(_private)],
    response_model=StudyReviewCheckOpenResult,
)
async def guided_open(
    request: Request,
    review_id: UUID,
    command: StudyReviewCheckOpen,
    payload=Depends(require_auth),
):
    with _actor(request, payload, write=True) as (service, proof, _, _):
        await _guide_projection(service, proof, review_id, command.revision)
        with _write(service, proof):
            counted = _ledger(service).record_check_open(
                proof.principal_id,
                proof.workspace_id,
                str(review_id),
                command.revision,
                str(command.command_id),
                command.entry,
            )
    return StudyReviewCheckOpenResult(counted=counted)


@router.post("/{review_id}/brief-answer", dependencies=[Depends(_private)])
async def answer_brief(
    request: Request, review_id: UUID, command: _BriefAnswer, payload=Depends(require_auth)
):
    with _actor(request, payload, write=True) as (service, proof, profile, _):
        ledger = service.brief_ledger(profile)
        args = (
            proof.principal_id,
            proof.workspace_id,
            str(review_id),
            command.revision,
            str(command.blocker_id),
            str(command.command_id),
            command.focus,
        )
        receipt = ledger.brief_answer_receipt(*args)
        if receipt is not None:
            return receipt
        record = _get(service, proof, review_id, command.revision)
        if (
            record["source"].get("work_kind") != "study_brief"
            or await service.projection_source(record) is None
        ):
            raise StudyReviewNotFound()
        with service.actor(proof, write=True) as (current, _):
            receipt = service.brief_ledger(current).answer_brief(*args)
        service.notify()
        return receipt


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
            row = _ledger(service).action(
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


def _review_markdown(
    title: str,
    revision: int,
    result: dict,
    *,
    learning: bool,
    held_back: bool = False,
    brief: bool = False,
    specialist: bool = False,
) -> str:
    heading = (
        "# Course file proposal" if specialist else "# Study brief" if brief else "# Study review"
    )
    parts = [heading, _literal_review_block(title), f"Revision {revision}", "## Recap"]
    sections = list(result["recap"])
    parts.extend(_literal_review_block(row["text"]) for row in sections)
    if not (brief or specialist):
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
        if held_back:
            parts.append("One question is held back for your later check.")
        sections.extend([result["worked_example"], *result["questions"]])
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
    with _actor(request, payload) as (service, proof, profile, _):
        reviewed = await _exact_detail(service, proof, review_id, revision)
        result = reviewed["result"]
        if not result:
            raise StudyReviewNotFound()
        brief = reviewed.get("brief") is not None
        specialist = reviewed.get("specialist") is True
        held = not (brief or specialist) and await _held_back(
            service, proof, profile, review_id, revision
        )
        if held:
            result = _without_held_question(result)
        return Response(
            _review_markdown(
                reviewed["title"],
                revision,
                result,
                learning=bool(reviewed.get("source_kind")),
                held_back=held,
                brief=brief,
                specialist=specialist,
            )
            + (f"\nSource revision: {reviewed['source_revision']}\n" if specialist else ""),
            media_type="text/markdown",
            headers={
                **_CACHE_HEADERS,
                "Content-Disposition": (
                    f'attachment; filename="study-review-{review_id}-r{revision}.md"'
                ),
            },
        )
