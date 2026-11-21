"""Explicit native owner workflows for governed memory and retained artifacts."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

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
from deeptutor.services.responsibility.memory_models import (
    MemoryEnvelope,
    MemoryReceipt,
    MemoryView,
    RecallQuery,
    RecallResult,
)
from deeptutor.services.responsibility.models import UUID4String

router = APIRouter(
    prefix="/api/responsibilities/v1/responsibilities/{responsibility_id}/memory",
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


def _body(name):
    return {
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/" + name}},
            },
        }
    }


@router.get("", operation_id="responsibility_v1_memory_get", response_model=MemoryView)
async def view(
    request: Request,
    responsibility_id: UUID4String,
    actor=Depends(_actor),
    artifact_offset: Annotated[int, Query(ge=0, le=10000)] = 0,
):
    return await _container(request).responsibility_owner.memory_view(
        actor,
        responsibility_id,
        artifact_offset,
        _context(request),
    )


@router.post(
    "/recall",
    operation_id="responsibility_v1_memory_recall_post",
    response_model=RecallResult,
    openapi_extra=_body("RecallQuery"),
)
async def recall(request: Request, responsibility_id: UUID4String, actor=Depends(_actor)):
    query = await _command_body(request, 2048, model=RecallQuery)
    return await _container(request).responsibility_owner.memory_recall(
        actor, responsibility_id, query, _context(request)
    )


@router.post(
    "/commands",
    operation_id="responsibility_v1_memory_command_post",
    response_model=MemoryReceipt,
    openapi_extra=_body("MemoryEnvelope"),
)
async def command(
    request: Request, response: Response, responsibility_id: UUID4String, actor=Depends(_actor)
):
    envelope = await _command_body(request, 32768, model=MemoryEnvelope)
    request.state.responsibility_command_id = envelope.command_id
    result = await _container(request).responsibility_owner.memory_command(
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
    operation_id="responsibility_v1_memory_receipt_get",
    response_model=MemoryReceipt,
)
async def receipt(
    request: Request, responsibility_id: UUID4String, command_id: UUID4String, actor=Depends(_actor)
):
    request.state.responsibility_command_id = command_id
    result = await _container(request).responsibility_owner.memory_receipt(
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
