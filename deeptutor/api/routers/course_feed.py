"""Connect a course to its one explicitly provisioned feed."""

from __future__ import annotations

import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from deeptutor.api.routers.auth import require_auth
from deeptutor.api.routers.responsibilities import _capture
from deeptutor.services.course_feed import FeedConflict, FeedUnavailable
from deeptutor.services.courses import CourseNotFoundError, get_course_service
from deeptutor.services.responsibility.access import AccessError

router = APIRouter()


class CourseFeedControl(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["connect", "disconnect", "check"]
    generation: Annotated[int, Field(ge=0, strict=True)]
    binding: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None


def _operate(request, payload, course_id, command=None):
    app = request.app.state.application_container
    try:
        proof = _capture(request, payload)
        with app.responsibility_access.current(proof, write=command is not None):
            course = get_course_service().get(course_id)
            if course.status != "active":
                raise HTTPException(404, "Course feed unavailable")
            scope = (proof.principal_id, proof.workspace_id, course.id)
            feed = app.course_feed
            if command is None:
                return feed.view(scope)
            if command.action == "connect":
                return feed.connect(scope, command.binding, command.generation)
            if command.binding is not None:
                raise HTTPException(422, "This control does not accept a source")
            if command.action == "disconnect":
                return feed.disconnect(scope, command.generation)
            return feed.check(scope, command.generation)
    except AccessError as exc:
        status = (
            403 if exc.code in {"authentication_required", "access_denied", "scope_denied"} else 503
        )
        raise HTTPException(status, "Course feed unavailable") from None
    except CourseNotFoundError:
        raise HTTPException(404, "Course feed unavailable") from None
    except FeedConflict:
        raise HTTPException(
            409, "The feed permission changed. Refresh this course to review it."
        ) from None
    except (FeedUnavailable, sqlite3.Error, OSError):
        raise HTTPException(503, "The feed could not be checked.") from None


@router.get("/{course_id}/feed")
def read_course_feed(
    course_id: str, request: Request, response: Response, payload=Depends(require_auth)
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    return _operate(request, payload, course_id)


@router.post("/{course_id}/feed")
def change_course_feed(
    course_id: str,
    command: CourseFeedControl,
    request: Request,
    response: Response,
    payload=Depends(require_auth),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    return _operate(request, payload, course_id, command)
