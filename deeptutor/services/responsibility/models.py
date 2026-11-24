"""Versioned responsibility values. This module owns no storage or authority.

HTTP accepts only CommandEnvelope. ScopeAuthority, ActorProof, CheckedActor,
HistoryEdge and MutationPlan are server-only values and must not be exported as
request bodies. Frozen models and tuple collections preserve scope history.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    SecretStr,
    StrictBool,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

PROTOCOL_VERSION = "1.0"
PROTOCOL_NAME = "responsibility-v1"
# Leave headroom below SQLite's signed 64-bit boundary; never wrap or reset.
MAX_INTEGER = (1 << 63) - 2
PositiveInteger = Annotated[int, Field(strict=True, ge=1, le=MAX_INTEGER)]
NonnegativeInteger = Annotated[int, Field(strict=True, ge=0, le=MAX_INTEGER)]
UUID4String = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    ),
]
Fingerprint = Annotated[str, StringConstraints(strict=True, pattern=r"^[0-9a-f]{64}$")]


def _utc_timestamp(value: str) -> str:
    if not (value.endswith("Z") or value.endswith("+00:00")):
        raise ValueError("timestamp must be RFC3339 UTC")
    datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value


UtcTimestamp = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)$",
    ),
    AfterValidator(_utc_timestamp),
]


def _native_identity(value: str) -> str:
    # Opaque native identities (including ws_* and local-admin), never UUID
    # coercion. Source membership is separately rechecked under the owner gate.
    if value in {".", ".."} or any(ord(char) < 32 or char in "/\\" for char in value):
        raise ValueError("invalid native identity")
    return value


NativeUID = Annotated[
    str,
    StringConstraints(strict=True, min_length=1, max_length=255),
    AfterValidator(_native_identity),
]
WorkspaceID = Annotated[
    str, StringConstraints(strict=True, max_length=255), AfterValidator(_native_identity)
]
Title = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=160)
]
OutcomeText = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=4000)
]
Criterion = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=1000)
]
Reason = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=256)]
Cursor = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=2048)]
Operation = Literal["admit", "pause", "resume", "cancel", "revise"]
ControlOperation = Literal["pause", "resume", "cancel", "revise"]
Mode = Literal["off", "inspection", "evaluation"]


class StrictModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", frozen=True, allow_inf_nan=False, validate_default=True
    )


class ResponsibilityState(str, Enum):
    proposed = "proposed"
    accepted = "accepted"
    planning = "planning"
    running = "running"
    waiting = "waiting"
    paused = "paused"
    completed = "completed"
    partially_completed = "partially_completed"
    failed = "failed"
    cancelled = "cancelled"


class ScopeInput(StrictModel):
    title: Title
    outcome: OutcomeText
    completion_criteria: Annotated[tuple[Criterion, ...], Field(min_length=1, max_length=20)]
    execution_policy: Literal["tracking_only"]


class ScopeAuthority(StrictModel):
    """Binding captured by the server from the qualified evaluation profile."""

    instance_id: UUID4String
    evaluation_profile_id: Literal["evaluation-v1"]
    evaluation_profile_fingerprint: Fingerprint
    evaluation_expires_at: UtcTimestamp


class AcceptedScope(ScopeInput, ScopeAuthority):
    scope_version: PositiveInteger


class Admit(StrictModel):
    operation: Literal["admit"]
    request_id: UUID4String
    scope: ScopeInput
    accept_tracking: Literal[True]

    @field_validator("accept_tracking", mode="before")
    @classmethod
    def explicit_tracking_consent(cls, value):
        if value is not True:
            raise ValueError("explicit tracking consent is required")
        return value


class VersionedControl(StrictModel):
    responsibility_id: UUID4String
    expected_record_version: PositiveInteger
    expected_scope_version: PositiveInteger
    expected_control_version: PositiveInteger


class Pause(VersionedControl):
    operation: Literal["pause"]


class Resume(VersionedControl):
    operation: Literal["resume"]


class Cancel(VersionedControl):
    operation: Literal["cancel"]


class Revise(VersionedControl):
    operation: Literal["revise"]
    scope: ScopeInput
    resume_after_revision: StrictBool = False
    reopen_cancelled: StrictBool = False


Command = Annotated[Admit | Pause | Resume | Cancel | Revise, Field(discriminator="operation")]


class CommandEnvelope(StrictModel):
    protocol_version: Literal["1.0"]
    command_id: UUID4String
    command: Command


class Availability(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    mode: Mode | None
    enabled: StrictBool
    available: StrictBool
    read_only: StrictBool
    reason: Reason | None
    principal_id: NativeUID | None = None
    workspace_id: WorkspaceID | None = None
    instance_id: UUID4String | None = None
    store_epoch: UUID4String | None = None
    evaluation_expires_at: UtcTimestamp | None = None
    inspection_until: UtcTimestamp | None = None
    tracking_supported: StrictBool
    execution_supported: Literal[False] = False

    @field_validator("execution_supported", mode="before")
    @classmethod
    def execution_is_unavailable(cls, value):
        if value is not False:
            raise ValueError("execution is unavailable")
        return value


class ResponsibilitySummary(StrictModel):
    responsibility_id: UUID4String
    title: Title
    state: ResponsibilityState
    blocker: Reason | None
    record_version: PositiveInteger
    scope_version: PositiveInteger
    control_version: PositiveInteger
    created_at: UtcTimestamp
    updated_at: UtcTimestamp
    last_seq: NonnegativeInteger
    allowed_commands: tuple[ControlOperation, ...]


class HistoryEntry(StrictModel):
    transition_seq: PositiveInteger
    from_state: ResponsibilityState
    to_state: ResponsibilityState
    scope_version: PositiveInteger
    record_version: PositiveInteger
    control_version: PositiveInteger
    actor_id: NativeUID
    command_id: UUID4String
    reason: Reason
    committed_at: UtcTimestamp


class ResponsibilityDetail(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    record: ResponsibilitySummary
    scope: AcceptedScope
    history: tuple[HistoryEntry, ...]
    history_next_before: PositiveInteger | None


class Snapshot(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    instance_id: UUID4String
    store_epoch: UUID4String
    cursor: Cursor
    last_seq: NonnegativeInteger
    records: tuple[ResponsibilitySummary, ...]


class CommandResult(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    command_id: UUID4String
    operation: Operation
    outcome: Literal["applied", "rejected"]
    reason: Reason
    record: ResponsibilitySummary | None
    scope_version: PositiveInteger | None
    transition_ids: tuple[PositiveInteger, ...]
    cursor: Cursor | None = None
    last_seq: NonnegativeInteger | None = None


class ChangeEnvelope(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    event: Literal["responsibility_changed"] = "responsibility_changed"
    cursor: Cursor
    seq: PositiveInteger
    command_id: UUID4String
    record: ResponsibilitySummary


class ChangeBatch(StrictModel):
    _computer_revision: int | None = PrivateAttr(default=None)
    _artifact_access_revision: int | None = PrivateAttr(default=None)
    events: tuple[ChangeEnvelope, ...]
    head_seq: NonnegativeInteger
    has_more: StrictBool
    next_cursor: Cursor


class ActorProof(StrictModel):
    """Private trusted capture, never a request DTO or a lasting auth decision.

    Owner revalidates the original token and native captured scope under G.
    Successful values exclude secrets. Failed capture deliberately reports one
    generic error with no input or field context, including structured errors.
    No generic logging of a native scope/token is permitted by this contract.
    """

    model_config = ConfigDict(hide_input_in_errors=True)

    principal_id: NativeUID
    workspace_id: WorkspaceID
    token: SecretStr = Field(repr=False, exclude=True)
    trusted_scope: Any = Field(repr=False, exclude=True)

    @classmethod
    def _private_validation_error(cls):
        return ValidationError.from_exception_data(
            cls.__name__,
            [
                {
                    "type": "value_error",
                    "loc": (),
                    "input": None,
                    "ctx": {"error": ValueError("invalid private actor proof")},
                }
            ],
            hide_input=True,
        )

    @model_validator(mode="wrap")
    @classmethod
    def private_validation_errors(cls, value, handler):
        try:
            return handler(value)
        except ValidationError:
            # Text-only hiding leaves raw mappings in errors()/json(). Never
            # retain the original error's inputs, locations or context here.
            raise cls._private_validation_error() from None

    @classmethod
    def model_validate_json(cls, json_data, **kwargs):
        try:
            return super().model_validate_json(json_data, **kwargs)
        except ValidationError:
            # Malformed JSON fails before model-level wrap validators run.
            raise cls._private_validation_error() from None


class CheckedActor(StrictModel):
    """Result of current source/profile/workspace checks under the owner gate."""

    principal_id: NativeUID
    workspace_id: WorkspaceID
    instance_id: UUID4String
    evaluation_profile_fingerprint: Fingerprint
    owner_incarnation: UUID4String
    trusted_scope: Any = Field(repr=False, exclude=True)


class HistoryEdge(StrictModel):
    """Ordered logical edge; ledger supplies actor/command/time/transition_seq."""

    from_state: ResponsibilityState
    to_state: ResponsibilityState
    scope_version: PositiveInteger
    record_version: PositiveInteger
    control_version: PositiveInteger
    reason: Reason


class MutationPlan(StrictModel):
    outcome: Literal["applied", "rejected"]
    reason: Reason
    state: ResponsibilityState | None
    blocker: Reason | None
    record_version: NonnegativeInteger
    scope_version: NonnegativeInteger
    control_version: NonnegativeInteger
    new_scope: AcceptedScope | None = None
    edges: tuple[HistoryEdge, ...] = ()
    planning_intent: Literal["unchanged", "blocked", "withdrawn"] = "unchanged"
    projection_intent: Literal["unchanged", "pending", "withdrawn"] = "unchanged"
    delivery_intent: Literal["unchanged", "withdrawn"] = "unchanged"
    invalidate_authority: StrictBool = False
    resume_authorized: StrictBool = False
