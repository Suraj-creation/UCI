"""Authenticated, scoped test-effect review and original command recovery."""

from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from deeptutor.api.contracts.responsibility_protocol import ResponsibilityTransportError
from deeptutor.api.routers.responsibilities import (
    _DUPLICATE,
    _ERROR_RESPONSES,
    ResponsibilityRoute,
    _actor,
    _command_body,
    _container,
    _error,
    _reviewed_context,
)
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.effects_models import (
    EffectCommandEnvelope,
    EffectCommandResult,
    EffectDetail,
    EffectDetailWithCost,
    EffectDetailWithDecision,
    EffectDetailWithReviewExpiry,
    EffectDetailWithReviewExpiryAndCost,
    EffectsView,
    EffectsViewWithCalendar,
)
from deeptutor.services.responsibility.models import UUID4String
from deeptutor.services.responsibility.paired_copy_payload import CopyProposal

router = APIRouter(
    prefix="/api/responsibilities/v1",
    tags=["responsibilities"],
    route_class=ResponsibilityRoute,
    responses=_ERROR_RESPONSES,
)


class PairingRevoked(BaseModel):
    revoked: Literal[True] = True


@router.post(
    "/responsibilities/{id}/effects/paired-notes/proposal",
    operation_id="responsibility_v1_paired_notes_proposal",
    response_model=CopyProposal,
)
async def paired_notes_proposal(request: Request, id: UUID4String, actor=Depends(_actor)):
    context = _reviewed_context(request)
    if context is None:
        raise AccessError("scope_denied")
    proposal = await _container(request).responsibility_owner.effect_pairing(
        actor, id, context, revoke=False
    )
    if proposal is None:
        return _error("receiver_unavailable", "not_applied")
    return proposal


@router.post(
    "/responsibilities/{id}/effects/paired-notes/revoke",
    operation_id="responsibility_v1_paired_notes_revoke",
    response_model=PairingRevoked,
)
async def paired_notes_revoke(request: Request, id: UUID4String, actor=Depends(_actor)):
    context = _reviewed_context(request)
    if context is None:
        raise AccessError("scope_denied")
    revoked = await _container(request).responsibility_owner.effect_pairing(
        actor, id, context, revoke=True
    )
    if revoked is not True:
        return _error("receiver_unavailable", "unknown")
    return PairingRevoked()


@router.get(
    "/responsibilities/{id}/effects",
    operation_id="responsibility_v1_effects_get",
    response_model=EffectsViewWithCalendar | EffectsView,
)
async def effects(request: Request, id: UUID4String, actor=Depends(_actor)):
    return await _container(request).responsibility_owner.effects(
        actor, id, _reviewed_context(request)
    )


@router.get(
    "/responsibilities/{id}/effects/{intent_id}",
    operation_id="responsibility_v1_effect_detail_get",
    response_model=(
        EffectDetailWithCost
        | EffectDetailWithDecision
        | EffectDetailWithReviewExpiryAndCost
        | EffectDetailWithReviewExpiry
        | EffectDetail
    ),
)
async def effect_detail(
    request: Request,
    id: UUID4String,
    intent_id: UUID4String,
    action_id: UUID4String | None = None,
    approval_id: UUID4String | None = None,
    include_decision: bool = False,
    include_cost: bool = False,
    include_review_expiry: bool = False,
    actor=Depends(_actor),
):
    detail = await _container(request).responsibility_owner.effect_detail(
        actor,
        id,
        intent_id,
        _reviewed_context(request),
        action_id=action_id,
        approval_id=approval_id,
        include_cost=include_decision and include_cost,
        include_review_expiry=include_decision and include_review_expiry,
    )
    if include_decision:
        return detail
    legacy = detail.model_dump(exclude={"decision_availability"})

    if detail.decision_availability in {
        "outbound_content_refused",
        "outbound_notice_content_refused",
    }:
        legacy.update(approval=None, approval_history=())
    return EffectDetail.model_validate(legacy)


def _validation_code(error):
    errors = error.errors(include_url=False, include_context=False, include_input=False)
    if any(
        issue["type"] == "extra_forbidden"
        and len(loc := issue["loc"]) == 5
        and loc[0] == "command"
        and loc[1] in {"request_intent", "revise_intent"}
        and loc[2:4] == ("draft", "message.send")
        and loc[4] in {"attachment", "attachments"}
        for issue in errors
    ):
        return "outbound_attachment_unsupported"
    return "invalid_request"


@router.post(
    "/responsibilities/{id}/effect-commands",
    operation_id="responsibility_v1_effect_commands_post",
    response_model=EffectCommandResult,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/EffectCommandEnvelope"}
                }
            },
        }
    },
    responses={
        200: {"headers": _DUPLICATE},
        409: {"model": EffectCommandResult | ResponsibilityTransportError, "headers": _DUPLICATE},
    },
)
async def effect_command(
    request: Request, response: Response, id: UUID4String, actor=Depends(_actor)
):
    envelope = await _command_body(
        request, 32768, model=EffectCommandEnvelope, validation_code=_validation_code
    )
    request.state.responsibility_command_id = envelope.command_id
    result = await _container(request).responsibility_owner.effect_command(
        actor, id, envelope, _reviewed_context(request)
    )
    response.headers["X-Responsibility-Duplicate"] = "true" if result.duplicate else "false"
    if result.outcome == "rejected":
        response.status_code = 409
    return result


@router.get(
    "/responsibilities/{id}/effect-commands/{command_id}",
    operation_id="responsibility_v1_effect_command_get",
    response_model=EffectCommandResult,
)
async def effect_result(
    request: Request, id: UUID4String, command_id: UUID4String, actor=Depends(_actor)
):
    result = await _container(request).responsibility_owner.effect_result(
        actor, id, command_id, _reviewed_context(request)
    )
    if result is None:
        return _error("original_unresolved", "unknown", command_id=command_id)
    return result
