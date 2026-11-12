"""Public invite flow (A7): preview and claim.

The token travels in the request body, never in the URL path or query, so it
cannot reach access logs. Creating and revoking invites needs ``people.invite``
and arrives with authorization (S3).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from deeptutor.api.institution_deps import client_ip, optional_person
from deeptutor.institution import get_runtime
from deeptutor.institution.identity import AuthenticatedPerson

router = APIRouter()


class PreviewBody(BaseModel):
    token: str = Field(max_length=256)


class ClaimBody(BaseModel):
    token: str = Field(max_length=256)
    password: str | None = Field(default=None, max_length=256)


@router.post("/invites/preview")
def preview(body: PreviewBody, request: Request) -> dict:
    return get_runtime().invites.preview(body.token, ip=client_ip(request))


@router.post("/invites/claim", status_code=204)
def claim(
    body: ClaimBody,
    request: Request,
    person: AuthenticatedPerson | None = Depends(optional_person),
) -> Response:
    get_runtime().invites.claim(
        body.token, ip=client_ip(request), password=body.password, authenticated=person
    )
    return Response(status_code=204)
