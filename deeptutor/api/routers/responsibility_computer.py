"""Native owner control for the closed N8 computer fixture."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel

from deeptutor.api.routers.responsibilities import (
    _ERROR_RESPONSES,
    ResponsibilityRoute,
    _actor,
    _command_body,
    _container,
    _error,
    _reviewed_context,
)
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.computer_models import (
    ComputerCapability,
    ComputerEnvelope,
    ComputerHeartbeat,
    ComputerReceipt,
    ComputerRuntimeView,
    ComputerView,
)
from deeptutor.services.responsibility.models import UUID4String

router = APIRouter(
    prefix="/api/responsibilities/v1/responsibilities/{responsibility_id}/computer",
    tags=["responsibilities"],
    route_class=ResponsibilityRoute,
    responses=_ERROR_RESPONSES,
)


def _context(request):
    context = _reviewed_context(request)
    if context is None:
        raise AccessError("scope_denied")
    return context


class DesktopPlacement(BaseModel):
    available: Literal[False] = False
    reason: Literal["no_qualified_isolated_desktop"] = "no_qualified_isolated_desktop"


@router.get(
    "/desktop-host",
    operation_id="responsibility_v1_computer_desktop_host",
    response_model=DesktopPlacement,
)
async def desktop_host(request: Request, responsibility_id: UUID4String, actor=Depends(_actor)):
    detail = await _container(request).responsibility_owner.detail(
        actor, responsibility_id, None, 1, _context(request)
    )
    if detail is None:
        return _error("not_found", "not_applied")
    return DesktopPlacement()


@router.get("", operation_id="responsibility_v1_computer_get", response_model=ComputerView)
async def view(request: Request, responsibility_id: UUID4String, actor=Depends(_actor)):
    return await _container(request).responsibility_owner.computer_view(
        actor, responsibility_id, _context(request)
    )


@router.get(
    "/runtime",
    operation_id="responsibility_v1_computer_runtime_get",
    response_model=ComputerRuntimeView,
)
async def runtime(
    request: Request,
    responsibility_id: UUID4String,
    requires: Annotated[list[ComputerCapability] | None, Query(max_length=16)] = None,
    actor=Depends(_actor),
):
    return await _container(request).responsibility_owner.computer_view(
        actor,
        responsibility_id,
        _context(request),
        requires=requires or (),
    )


@router.post(
    "/commands",
    operation_id="responsibility_v1_computer_command_post",
    response_model=ComputerReceipt,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/ComputerEnvelope"}}
            },
        }
    },
)
async def command(
    request: Request, response: Response, responsibility_id: UUID4String, actor=Depends(_actor)
):
    envelope = await _command_body(request, 2048, model=ComputerEnvelope)
    request.state.responsibility_command_id = envelope.command_id
    result = await _container(request).responsibility_owner.computer_command(
        actor,
        responsibility_id,
        envelope,
        _context(request),
    )
    if result.duplicate:
        response.headers["X-Responsibility-Duplicate"] = "true"
    return result


@router.post(
    "/control-heartbeat", operation_id="responsibility_v1_computer_heartbeat", status_code=204
)
async def heartbeat(
    request: Request, responsibility_id: UUID4String, body: ComputerHeartbeat, actor=Depends(_actor)
):
    await _container(request).responsibility_owner.computer_heartbeat(
        actor, responsibility_id, body, _context(request)
    )
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


@router.get(
    "/commands/{command_id}",
    operation_id="responsibility_v1_computer_receipt_get",
    response_model=ComputerReceipt,
)
async def receipt(
    request: Request, responsibility_id: UUID4String, command_id: UUID4String, actor=Depends(_actor)
):
    request.state.responsibility_command_id = command_id
    result = await _container(request).responsibility_owner.computer_receipt(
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


@router.get(
    "/runs/{run_id}/artifact",
    operation_id="responsibility_v1_computer_artifact_get",
    response_class=Response,
    responses={
        200: {
            "description": "Owner-scoped synthetic report",
            "content": {"text/plain": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
async def artifact(
    request: Request, responsibility_id: UUID4String, run_id: UUID4String, actor=Depends(_actor)
):
    content, checksum = await _container(request).responsibility_owner.computer_artifact(
        actor,
        responsibility_id,
        run_id,
        _context(request),
    )
    return Response(
        content,
        media_type="text/plain",
        headers={
            "Content-Disposition": 'attachment; filename="reading-report.txt"',
            "X-Content-Type-Options": "nosniff",
            "ETag": f'"{checksum}"',
        },
    )
