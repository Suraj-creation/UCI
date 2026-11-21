"""Authenticated native access to the retained U2 workload and output bytes."""

from typing import Literal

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
from deeptutor.services.responsibility.u2_models import (
    ArtifactName,
    U2Command,
    U2Receipt,
    U2RunHistory,
    U2View,
)

router = APIRouter(
    prefix="/api/responsibilities/v1/responsibilities/{responsibility_id}/u2",
    tags=["responsibilities"],
    route_class=ResponsibilityRoute,
    responses={
        status: {"model": ResponsibilityTransportError} for status in (401, 403, 404, 409, 422, 503)
    },
)
MEDIA_TYPES = {"md": "text/markdown", "csv": "text/csv", "jsonl": "application/x-ndjson"}


def _context(request):
    context = _reviewed_context(request)
    if context is None:
        raise AccessError("scope_denied")
    return context


@router.get("", operation_id="responsibility_v1_u2_get", response_model=U2View)
async def view(
    request: Request,
    responsibility_id: UUID4String,
    delivery: Literal["current"] | None = None,
    actor=Depends(_actor),
):
    return await _container(request).responsibility_owner.u2_view(
        actor,
        responsibility_id,
        _context(request),
        current_delivery=delivery == "current",
    )


@router.post(
    "/commands",
    operation_id="responsibility_v1_u2_start_post",
    response_model=U2Receipt,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": U2Command.model_json_schema()}},
        }
    },
)
async def start(request: Request, responsibility_id: UUID4String, actor=Depends(_actor)):
    command = await _command_body(request, 1024, model=U2Command)
    request.state.responsibility_command_id = command.command_id
    return await _container(request).responsibility_owner.u2_start(
        actor, responsibility_id, command, _context(request)
    )


@router.get(
    "/commands/{command_id}",
    operation_id="responsibility_v1_u2_receipt_get",
    response_model=U2Receipt,
)
async def receipt(
    request: Request, responsibility_id: UUID4String, command_id: UUID4String, actor=Depends(_actor)
):
    request.state.responsibility_command_id = command_id
    result = await _container(request).responsibility_owner.u2_receipt(
        actor, responsibility_id, command_id, _context(request)
    )
    return (
        result
        if result is not None
        else _error("original_unresolved", "unknown", command_id=command_id)
    )


@router.get(
    "/{run_id}", operation_id="responsibility_v1_u2_history_get", response_model=U2RunHistory
)
async def history(
    request: Request,
    responsibility_id: UUID4String,
    run_id: UUID4String,
    delivery: Literal["current"] | None = None,
    actor=Depends(_actor),
):
    return await _container(request).responsibility_owner.u2_history(
        actor,
        responsibility_id,
        run_id,
        _context(request),
        current_delivery=delivery == "current",
    )


@router.get(
    "/{run_id}/artifacts/{filename}",
    operation_id="responsibility_v1_u2_artifact_get",
    response_class=Response,
    responses={
        200: {
            "description": "Immutable owner-scoped artifact",
            "content": {
                media: {"schema": {"type": "string", "format": "binary"}}
                for media in MEDIA_TYPES.values()
            },
        }
    },
)
async def artifact(
    request: Request,
    responsibility_id: UUID4String,
    run_id: UUID4String,
    filename: ArtifactName,
    actor=Depends(_actor),
):
    checksum, content = await _container(request).responsibility_owner.u2_artifact(
        actor,
        responsibility_id,
        run_id,
        filename,
        _context(request),
    )
    return Response(
        content,
        media_type=MEDIA_TYPES[filename.rsplit(".", 1)[1]],
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
            "ETag": f'"{checksum}"',
        },
    )
