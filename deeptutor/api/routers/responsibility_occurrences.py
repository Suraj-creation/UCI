"""Native reviewed commands and receipts for the closed N6 evaluation."""

from fastapi import APIRouter, Depends, Request, Response

from deeptutor.api.contracts.responsibility_protocol import ResponsibilityTransportError
from deeptutor.api.routers.responsibilities import (
    ResponsibilityRoute,
    _actor,
    _command_body,
    _container,
    _error,
    _reviewed_context,
)
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.models import UUID4String
from deeptutor.services.responsibility.occurrence_models import (
    OccurrenceEnvelope,
    OccurrenceReceipt,
    OccurrenceView,
)

router = APIRouter(
    prefix="/api/responsibilities/v1/responsibilities/{responsibility_id}/occurrences",
    tags=["responsibilities"],
    route_class=ResponsibilityRoute,
    responses={
        status: {"model": ResponsibilityTransportError} for status in (401, 403, 404, 409, 422, 503)
    },
)


def _context(request):
    context = _reviewed_context(request)
    if context is None:
        raise AccessError("scope_denied")
    return context


@router.get("", operation_id="responsibility_v1_occurrence_get", response_model=OccurrenceView)
async def view(request: Request, responsibility_id: UUID4String, actor=Depends(_actor)):
    return await _container(request).responsibility_owner.occurrence_view(
        actor, responsibility_id, _context(request)
    )


@router.post(
    "/commands",
    operation_id="responsibility_v1_occurrence_command_post",
    response_model=OccurrenceReceipt,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/OccurrenceEnvelope"}}
            },
        }
    },
)
async def command(
    request: Request, response: Response, responsibility_id: UUID4String, actor=Depends(_actor)
):
    envelope = await _command_body(request, 4096, model=OccurrenceEnvelope)
    request.state.responsibility_command_id = envelope.command_id
    result = await _container(request).responsibility_owner.occurrence_command(
        actor,
        responsibility_id,
        envelope,
        _context(request),
    )
    if result.duplicate:
        response.headers["X-Responsibility-Duplicate"] = "true"
    return result


@router.get(
    "/commands/{command_id}",
    operation_id="responsibility_v1_occurrence_receipt_get",
    response_model=OccurrenceReceipt,
)
async def receipt(
    request: Request, responsibility_id: UUID4String, command_id: UUID4String, actor=Depends(_actor)
):
    request.state.responsibility_command_id = command_id
    result = await _container(request).responsibility_owner.occurrence_receipt(
        actor,
        responsibility_id,
        command_id,
        _context(request),
    )
    return (
        result
        if result is not None
        else _error("original_unresolved", "unknown", command_id=command_id)
    )
