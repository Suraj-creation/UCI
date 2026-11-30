"""Authenticated v1 HTTP commands, authorized original dispositions and detached SSE."""

import asyncio
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.routing import APIRoute
from pydantic import BeforeValidator, Field, ValidationError
from starlette.requests import ClientDisconnect

from deeptutor.api.contracts.responsibility_protocol import (
    AccessLost,
    ResponsibilityErrorDetail,
    ResponsibilityTransportError,
)
from deeptutor.api.routers.auth import AUTH_COOKIE_NAME, _extract_token, require_auth
from deeptutor.services.responsibility.access import AccessError
from deeptutor.services.responsibility.accounting_models import ResponsibilityAccountingView
from deeptutor.services.responsibility.effects_models import CombinedAccountingView
from deeptutor.services.responsibility.handoff_models import PlanningHandoffView
from deeptutor.services.responsibility.inbox_models import InboxFilter, InboxPage, InboxView
from deeptutor.services.responsibility.models import (
    MAX_INTEGER,
    Availability,
    CommandEnvelope,
    CommandResult,
    ResponsibilityDetail,
    Snapshot,
    UUID4String,
)
from deeptutor.services.responsibility.owner import OwnerError
from deeptutor.services.responsibility.stream import ARTIFACT_ACCESS_CHANGED, COMPUTER_CHANGED
from deeptutor.services.workspace.models import WorkspaceError

_STATUS = {
    "authentication_required": 401,
    "access_denied": 403,
    "scope_denied": 403,
    "not_found": 404,
    "handoff_unsupported": 404,
    "accounting_unsupported": 404,
    "effects_unsupported": 404,
    "u2_unsupported": 404,
    "occurrences_unsupported": 404,
    "memory_unsupported": 404,
    "computer_unsupported": 404,
    "computer_conflict": 409,
    "computer_scope_changed": 409,
    "computer_busy": 409,
    "computer_budget_unavailable": 409,
    "computer_capability_unqualified": 409,
    "computer_runtime_changed": 409,
    "memory_conflict": 409,
    "memory_scope_changed": 409,
    "memory_source_changed": 409,
    "occurrence_not_current": 409,
    "occurrence_signal_conflict": 409,
    "occurrence_notice_not_current": 409,
    "occurrence_grant_unavailable": 409,
    "occurrence_target_not_supported": 409,
    "occurrence_fake_preparation_unavailable": 409,
    "command_conflict": 409,
    "u2_scope_changed": 409,
    "u2_already_started": 409,
    "u2_work_in_progress": 409,
    "u2_budget_unavailable": 409,
    "request_conflict": 409,
    "inbox_cursor_stale": 409,
    "snapshot_required": 409,
    "invalid_request": 422,
    "outbound_attachment_unsupported": 422,
    "invalid_history_bounds": 422,
}
_UNAVAILABLE = frozenset(
    """
    disabled owner_unavailable owner_busy owner_closed owner_stop_unconfirmed
    control_busy queue_full queue_expired operation_unfinished operation_unavailable
    read_only stream_capacity capacity_exhausted evaluation_expired inspection_expired
    profile_out_of_window profile_binding_mismatch invalid_configuration invalid_evaluation_marker
    unsupported_storage_path unsupported_platform unsupported_topology unsupported_sqlite_runtime
    unsupported_storage_settings native_auth_required native_source_unavailable workspace_unavailable
    fresh_store_required store_missing store_initialization_incomplete incompatible_schema
    incompatible_or_unavailable_store incompatible_store_identity_or_schema incompatible_stored_context
    transaction_deadline storage_outcome_unknown storage_unavailable storage_integrity_unavailable
    snapshot_capacity_exhausted cursor_capacity_exhausted change_capacity_exhausted checkpoint_unavailable
    unfinished_operation original_unresolved
    handoff_registration_mismatch handoff_capacity_exhausted handoff_listener_port_unavailable
    accounting_binding_mismatch invalid_accounting_file accounting_requires_handoff
    effects_binding_mismatch invalid_effects_file effects_requires_accounting
    u2_binding_mismatch invalid_u2_file u2_requires_effects
    occurrence_binding_mismatch invalid_occurrence_file occurrences_require_u2
    occurrence_clock_unavailable occurrence_capacity_exhausted
    memory_binding_mismatch invalid_memory_file memory_requires_occurrences memory_capacity_exhausted
    computer_binding_mismatch invalid_computer_file computer_requires_memory computer_platform_unavailable
    computer_capacity_exhausted computer_runtime_unavailable
    receiver_unavailable receiver_capacity receiver_anchor_mismatch
    approval_session_unavailable approval_capacity lookup_busy
""".split()
)

# Native auth wraps both scope denials and workspace service failures as 404.
# WorkspaceError has no typed reason. Only known scope denials establish 403;
# an unknown resolution failure discloses neither existence nor its diagnostic.
_SCOPE_DENIALS = {
    "Restore this workspace before changing its data.",
    "The workspace is no longer registered for this user.",
    "Workspace not found or archived.",
    "This workspace cannot contain learning data.",
    "This folder is outside the workspace roots allowed by the administrator.",
    "The workspace outputs folder leaves the workspace.",
    "The workspace belongs to a different account context.",
}


def _error(code, outcome, *, command_id=None):
    if code not in _STATUS and code not in _UNAVAILABLE:
        code = "operation_unavailable"
    status = _STATUS.get(code, 503)
    value = ResponsibilityTransportError(
        error=ResponsibilityErrorDetail(
            code=code,
            message=code.replace("_", " ").capitalize() + ".",
            outcome=outcome,
            command_id=command_id,
        )
    )
    headers = {"Cache-Control": "no-store"}
    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse(value.model_dump(exclude_none=True), status_code=status, headers=headers)


class ResponsibilityRoute(APIRoute):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Native auth resolves these selectors directly from Request, including
        # the query selector used by browser EventSource. Publish both inputs.
        self.openapi_extra = {
            **(self.openapi_extra or {}),
            "parameters": [
                {"in": "header", "name": "x-deeptutor-workspace", "schema": {"type": "string"}},
                {"in": "query", "name": "dt_workspace", "schema": {"type": "string"}},
            ],
        }

        context_required = (self.operation_id or "").startswith(
            (
                "responsibility_v1_u2_",
                "responsibility_v1_occurrence_",
                "responsibility_v1_memory_",
                "responsibility_v1_computer_",
                "responsibility_v1_inbox_",
            )
        )
        if context_required or self.operation_id in {
            "responsibility_v1_commands_post",
            "responsibility_v1_command_get",
            "responsibility_v1_snapshot_get",
            "responsibility_v1_detail_get",
            "responsibility_v1_planning_handoff_get",
            "responsibility_v1_accounting_get",
            "responsibility_v1_effects_get",
            "responsibility_v1_effect_detail_get",
            "responsibility_v1_effect_commands_post",
            "responsibility_v1_effect_command_get",
        }:
            self.openapi_extra["parameters"].append(
                {
                    "in": "header",
                    "name": "X-Responsibility-Context",
                    **({"required": True} if context_required else {}),
                    "description": ("Required" if context_required else "Optional")
                    + " deny-only equality check against the reviewed native account, workspace, instance and store epoch.",
                    "schema": {"type": "string", "minLength": 1, "maxLength": 2048},
                }
            )

    def get_route_handler(self):
        handle = super().get_route_handler()
        lookup = self.operation_id in {
            "responsibility_v1_command_get",
            "responsibility_v1_effect_command_get",
            "responsibility_v1_u2_receipt_get",
            "responsibility_v1_occurrence_receipt_get",
            "responsibility_v1_memory_receipt_get",
            "responsibility_v1_computer_receipt_get",
        }

        async def dispatch(request):
            try:
                result = await handle(request)
                result.headers.setdefault("Cache-Control", "no-store")
                return result
            except HTTPException as exc:
                code = {
                    400: "invalid_request",
                    401: "authentication_required",
                    403: "access_denied",
                }.get(exc.status_code, "operation_unavailable")
                if exc.status_code == 404 and isinstance(exc.__cause__, WorkspaceError):
                    code = (
                        "access_denied"
                        if str(exc.__cause__) in _SCOPE_DENIALS
                        else "workspace_unavailable"
                    )
            except RequestValidationError:
                code = "invalid_request"
            except ClientDisconnect:
                raise
            except Exception as exc:
                code = getattr(exc, "code", None)
                outcome = getattr(exc, "outcome", None)
                if (
                    isinstance(exc, RuntimeError)
                    and isinstance(code, str)
                    and (code in _STATUS or code in _UNAVAILABLE)
                    and outcome in ("unknown", "not_applied")
                ):
                    return _error(
                        code,
                        "unknown" if lookup else outcome,
                        command_id=getattr(request.state, "responsibility_command_id", None),
                    )
                code = "operation_unavailable"
            # Native source I/O, unexpected owner failures and response assembly
            # can all fail. The POST sets its validated ID immediately before
            # owner dispatch; subsequent unexpected errors cannot prove absence.
            command_id = getattr(request.state, "responsibility_command_id", None)
            return _error(
                code, "unknown" if lookup or command_id else "not_applied", command_id=command_id
            )

        return dispatch


_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    401: {"model": ResponsibilityTransportError},
    403: {"model": ResponsibilityTransportError},
    404: {"model": ResponsibilityTransportError},
    409: {"model": ResponsibilityTransportError},
    # FastAPI's default 422 phrase depends on the Python version.
    422: {"model": ResponsibilityTransportError, "description": "Unprocessable Content"},
    503: {"model": ResponsibilityTransportError},
}


router = APIRouter(
    prefix="/api/responsibilities/v1",
    tags=["responsibilities"],
    route_class=ResponsibilityRoute,
    responses=_ERROR_RESPONSES,
)


def _reviewed_context(request):
    values = request.headers.getlist("x-responsibility-context")
    if not values:
        return None
    if len(values) != 1 or not 1 <= len(values[0]) <= 2048:
        raise AccessError("scope_denied")
    return values[0]


def _container(request):
    return request.app.state.application_container


def _capture(request, payload):
    token = _extract_token(
        request.headers.get("authorization"), request.cookies.get(AUTH_COOKIE_NAME)
    )
    return _container(request).responsibility_access.capture_actor(payload, token)


async def _actor(request: Request, payload=Depends(require_auth)):
    owner = _container(request).responsibility_owner
    if owner.profile is None:
        status = await owner.availability(None)
        raise OwnerError(status.reason or "owner_unavailable")
    return _capture(request, payload)


@router.get(
    "/availability", operation_id="responsibility_v1_availability", response_model=Availability
)
async def availability(request: Request, payload=Depends(require_auth)):
    owner = _container(request).responsibility_owner
    try:
        actor = _capture(request, payload)
    except AccessError:
        actor = None
    return await owner.availability(actor)


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _invalid_constant(_):
    raise ValueError("nonfinite number")


async def _command_body(request, limit, *, model=CommandEnvelope, validation_code=None):
    data = bytearray()
    async for chunk in request.stream():
        # Do not retain an arbitrarily large ASGI chunk or trust Content-Length.
        remaining = limit + 1 - len(data)
        data.extend(memoryview(chunk)[:remaining])
        if len(data) > limit:
            raise OwnerError("invalid_request")
    try:
        value = json.loads(
            data.decode("utf-8"), object_pairs_hook=_unique_keys, parse_constant=_invalid_constant
        )
        return model.model_validate(value)
    except ValidationError as exc:
        raise OwnerError(validation_code(exc) if validation_code else "invalid_request") from None
    except (ValueError, RecursionError):
        raise OwnerError("invalid_request") from None


_DUPLICATE = {
    "X-Responsibility-Duplicate": {"schema": {"type": "string", "enum": ["true", "false"]}}
}


@router.post(
    "/commands",
    operation_id="responsibility_v1_commands_post",
    response_model=CommandResult,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/CommandEnvelope"}}
            },
        }
    },
    responses={
        200: {"headers": _DUPLICATE},
        409: {"model": CommandResult | ResponsibilityTransportError, "headers": _DUPLICATE},
    },
)
async def post_command(request: Request, response: Response, actor=Depends(_actor)):
    owner = _container(request).responsibility_owner
    envelope = await _command_body(request, owner.profile.limits["body_bytes"])
    request.state.responsibility_command_id = envelope.command_id
    disposition = await owner.command_with_metadata(actor, envelope, _reviewed_context(request))
    response.headers["X-Responsibility-Duplicate"] = "true" if disposition.duplicate else "false"
    if disposition.result.outcome == "rejected":
        response.status_code = 409
    return disposition.result


@router.get(
    "/commands/{command_id}",
    operation_id="responsibility_v1_command_get",
    response_model=CommandResult,
)
async def get_command(request: Request, command_id: UUID4String, actor=Depends(_actor)):
    result = await _container(request).responsibility_owner.get_command(
        actor, command_id, _reviewed_context(request)
    )
    if result is None:
        return _error("original_unresolved", "unknown", command_id=command_id)
    return result


@router.get("/snapshot", operation_id="responsibility_v1_snapshot_get", response_model=Snapshot)
async def snapshot(request: Request, actor=Depends(_actor)):
    return await _container(request).responsibility_owner.snapshot(
        actor, _reviewed_context(request)
    )


@router.get(
    "/inbox", operation_id="responsibility_v1_inbox_get", response_model=InboxPage | InboxView
)
async def inbox(
    request: Request,
    filter_: Annotated[InboxFilter | None, Query(alias="filter")] = None,
    after: Annotated[str | None, Query(max_length=256)] = None,
    actor=Depends(_actor),
):
    if after is not None and filter_ is None:
        return _error("invalid_request", "not_applied")
    return await _container(request).responsibility_owner.inbox(
        actor, _reviewed_context(request), filter_, after
    )


def _query_integer(value):
    if isinstance(value, str) and not (value.isascii() and value.isdecimal()):
        raise ValueError("integer required")
    return value


HistoryLimit = Annotated[int, Field(ge=1, le=100), BeforeValidator(_query_integer)]
HistoryBefore = Annotated[int, Field(ge=1, le=MAX_INTEGER), BeforeValidator(_query_integer)]


@router.get(
    "/responsibilities/{id}",
    operation_id="responsibility_v1_detail_get",
    response_model=ResponsibilityDetail,
)
async def detail(
    request: Request,
    id: UUID4String,
    actor=Depends(_actor),
    history_before: HistoryBefore | None = None,
    history_limit: HistoryLimit = 50,
):
    result = await _container(request).responsibility_owner.detail(
        actor, id, history_before, history_limit, _reviewed_context(request)
    )
    if result is None:
        return _error("not_found", "not_applied")
    return result


@router.get(
    "/responsibilities/{id}/planning-handoff",
    operation_id="responsibility_v1_planning_handoff_get",
    response_model=PlanningHandoffView,
)
async def planning_handoff(request: Request, id: UUID4String, actor=Depends(_actor)):
    result = await _container(request).responsibility_owner.planning_handoff(
        actor, id, _reviewed_context(request)
    )
    if result is None:
        return _error("not_found", "not_applied")
    return result


@router.get(
    "/responsibilities/{id}/accounting",
    operation_id="responsibility_v1_accounting_get",
    response_model=ResponsibilityAccountingView | CombinedAccountingView,
)
async def accounting(request: Request, id: UUID4String, actor=Depends(_actor)):
    result = await _container(request).responsibility_owner.accounting(
        actor, id, _reviewed_context(request)
    )
    if result is None:
        return _error("not_found", "not_applied")
    return result


async def _event_frames(owner, subscription, first):
    try:
        if not first.events:
            # Flush the admitted idle response through proxies that wait for
            # a body chunk. This comment carries neither a cursor nor a pulse.
            yield ": connected\n\n"
        async for batch in subscription.batches(owner, first):
            if batch is COMPUTER_CHANGED:
                yield "event: computer_changed\ndata: {}\n\n"
            elif batch is ARTIFACT_ACCESS_CHANGED:
                yield "event: artifact_access_changed\ndata: {}\n\n"
            elif batch is None:
                # Keep the legacy comment and provide an observable pulse with
                # no event ID or payload that can advance the cursor.
                yield ": heartbeat\n\nevent: stream_heartbeat\ndata: {}\n\n"
            else:
                for event in batch.events:
                    yield f"event: responsibility_changed\nid: {event.cursor}\ndata: {event.model_dump_json()}\n\n"
    except RuntimeError as exc:
        if getattr(exc, "code", None) in {
            "authentication_required",
            "access_denied",
            "scope_denied",
            "inspection_expired",
            "profile_out_of_window",
        }:
            yield f"event: access_lost\ndata: {AccessLost().model_dump_json()}\n\n"
        elif not hasattr(exc, "outcome"):
            raise
        # A storage/owner failure closes the feed without inventing progress.


class EventResponse(StreamingResponse):
    media_type = "text/event-stream"

    def __init__(self, content, registry, subscription):
        super().__init__(
            content,
            headers={
                "Cache-Control": "no-store, no-transform",
                "Content-Encoding": "identity",
                "X-Accel-Buffering": "no",
            },
        )
        self.registry = registry
        self.subscription = subscription

    async def __call__(self, scope, receive, send):
        started = False

        async def deliver(message):
            nonlocal started
            await send(message)
            if message["type"] == "http.response.start":
                started = True

        # Watch receive even before the first body. StreamingResponse.__call__
        # only observes send failure on ASGI 2.4. Its lower-level methods let
        # both versions use exactly one receiver and one network sender.
        response = asyncio.create_task(self.stream_response(deliver))
        disconnect = asyncio.create_task(self.listen_for_disconnect(receive))
        closing = asyncio.create_task(self.subscription.closed.wait())
        try:
            remaining = max(0, self.subscription.deadline - asyncio.get_running_loop().time())
            done, _ = await asyncio.wait(
                (response, disconnect, closing),
                timeout=remaining,
                return_when=asyncio.FIRST_COMPLETED,
            )
            if response in done:
                try:
                    await response
                except OSError:
                    raise ClientDisconnect() from None
                return
            if disconnect in done:
                await disconnect
                return
        finally:
            response.cancel()
            disconnect.cancel()
            closing.cancel()
            self.registry.release(self.subscription)
            await asyncio.gather(response, disconnect, closing, return_exceptions=True)
        if started:
            # Best-effort EOF on a still-writable transport. If the peer is
            # backpressured too, leave its ASGI server to close that connection.
            flush_deadline = min(
                self.subscription.deadline,
                asyncio.get_running_loop().time() + self.subscription.poll_interval,
            )
            async with asyncio.timeout_at(flush_deadline):
                await send({"type": "http.response.body", "body": b"", "more_body": False})


@router.get(
    "/events",
    operation_id="responsibility_v1_events_get",
    status_code=200,
    response_class=Response,
    responses={
        200: {
            "description": "Detached change events or access_lost, with idle heartbeat comments.",
            "content": {"text/event-stream": {"schema": {"type": "string"}}},
        }
    },
)
async def events(
    request: Request,
    cursor: str,
    actor=Depends(_actor),
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
):
    owner = _container(request).responsibility_owner
    registry = request.app.state.responsibility_streams
    subscription, batch = await registry.subscribe(owner, actor, cursor, last_event_id)
    return EventResponse(_event_frames(owner, subscription, batch), registry, subscription)
