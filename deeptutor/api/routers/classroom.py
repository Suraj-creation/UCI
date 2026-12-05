"""Course-scoped worksheet drafting and exact internal share review."""

from dataclasses import asdict
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from deeptutor.api.routers.auth import require_auth
from deeptutor.api.routers.responsibilities import _capture
from deeptutor.services.classroom import (
    ClassroomConflict,
    ClassroomDenied,
    ClassroomUnavailable,
    Scope,
)
from deeptutor.services.courses import CourseNotFoundError, get_course_service
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.classroom_effect import CLASSROOM_TARGET
from deeptutor.services.responsibility.effects_models import EffectCommandEnvelope
from deeptutor.services.responsibility.models import CommandEnvelope, Fingerprint, UUID4String
from deeptutor.services.responsibility.owner import OwnerError

router = APIRouter()


class _Command(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SaveWorksheet(_Command):
    action: Literal["save"]
    revision: Annotated[int, Field(ge=0, strict=True)]
    title: Annotated[str, Field(min_length=1, max_length=160)]
    body: Annotated[str, Field(min_length=1, max_length=2400)]


class ReviewWorksheet(_Command):
    action: Literal["review"]
    revision: Annotated[int, Field(gt=0, strict=True)]
    digest: Fingerprint


class StageClassShare(_Command):
    action: Literal["stage"]
    review_id: UUID4String


ClassroomCommand = Annotated[
    SaveWorksheet | ReviewWorksheet | StageClassShare, Field(discriminator="action")
]


def _envelope(model, command_id, operation, **values):
    return model.model_validate(
        {
            "protocol_version": "1.0",
            "command_id": command_id,
            "command": {"operation": operation, **values},
        }
    )


async def _stage(store, owner, actor, scope, review_id):
    availability = await owner.availability(actor)
    if (
        not availability.available
        or availability.read_only
        or not availability.evaluation_expires_at
    ):
        raise HTTPException(503, "Classroom sharing is unavailable.")
    deadline = datetime.fromisoformat(availability.evaluation_expires_at)
    stage = store.stage(scope, review_id, limit=deadline)
    if stage.intent_id:
        return
    parent = stage.parent_id
    if parent is None:
        result = await owner.command(
            actor,
            _envelope(
                CommandEnvelope,
                stage.id,
                "admit",
                request_id=stage.id,
                accept_tracking=True,
                scope={
                    "title": "Share a classroom worksheet",
                    "outcome": "Publish the reviewed worksheet to its exact class roster.",
                    "completion_criteria": ["The classroom provider confirms the exact share."],
                    "execution_policy": "tracking_only",
                },
            ),
        )
        if result.outcome != "applied" or result.record is None:
            raise HTTPException(503, "Classroom sharing is unavailable.")
        parent = result.record.responsibility_id
        store.link_parent(stage.id, parent)
    prepared = await owner.effect_result(actor, parent, stage.id)
    if prepared is None:
        record = (await owner.effects(actor, parent)).parent
        prepared = await owner.effect_command(
            actor,
            parent,
            _envelope(
                EffectCommandEnvelope,
                stage.id,
                "request_intent",
                request_id=stage.id,
                expected_record_version=record.record_version,
                expected_scope_version=record.scope_version,
                expected_control_version=record.control_version,
                permission_name="Share reviewed classroom worksheet",
                accept_preparation=True,
                forward_expires_at=stage.expires_at,
                recovery_expires_at=availability.evaluation_expires_at,
                draft={
                    "operation": "document.update",
                    "target": CLASSROOM_TARGET,
                    "expected_version": stage.worksheet.revision,
                    "content": stage.payload(),
                },
            ),
        )
    if prepared.outcome != "applied" or not prepared.intent_id:
        raise ClassroomConflict()
    store.link_intent(stage.id, parent, prepared.intent_id)


async def _operate(course_id, request, payload, command=None):
    app = request.app.state.application_container
    owner = app.responsibility_owner
    binding = owner.classroom_binding
    if binding is None:
        raise HTTPException(404, "Classroom worksheet unavailable.")
    teacher, class_id = binding
    store = app.classroom
    try:
        actor = _capture(request, payload)
        role = actor.trusted_scope.user.role
        if (
            role not in {"teacher", "student"}
            or (role == "teacher" and actor.principal_id != teacher)
            or (role != "teacher" and command is not None)
        ):
            raise ClassroomDenied()
        scope = Scope(actor.principal_id, actor.workspace_id, course_id, role)
        with app.responsibility_access.current(actor, write=command is not None):
            if get_course_service().get(course_id).status != "active":
                raise ClassroomDenied()
            store.view(scope, class_id=class_id)
            if isinstance(command, SaveWorksheet):
                store.save(scope, command.revision, command.title, command.body)
            if isinstance(command, ReviewWorksheet):
                store.review(scope, command.revision, command.digest)
        if isinstance(command, StageClassShare):
            await _stage(store, owner, actor, scope, command.review_id)
        with app.responsibility_access.current(actor, write=False):
            if get_course_service().get(course_id).status != "active":
                raise ClassroomDenied()
            return asdict(store.view(scope, class_id=class_id))
    except (ClassroomDenied, CourseNotFoundError, AccessError):
        raise HTTPException(404, "Classroom worksheet unavailable.") from None
    except ClassroomConflict:
        raise HTTPException(
            409, "The worksheet, roster or share changed. Refresh the course."
        ) from None
    except ValueError:
        raise HTTPException(422, "The worksheet contains invalid text.") from None
    except (OwnerError, ClassroomUnavailable, OSError):
        raise HTTPException(503, "Classroom worksheets are unavailable.") from None


@router.get("/{course_id}/classroom")
async def classroom_view(
    course_id: str, request: Request, response: Response, payload=Depends(require_auth)
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    return await _operate(course_id, request, payload)


@router.post("/{course_id}/classroom")
async def classroom_command(
    course_id: str,
    command: ClassroomCommand,
    request: Request,
    response: Response,
    payload=Depends(require_auth),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    return await _operate(course_id, request, payload, command)
