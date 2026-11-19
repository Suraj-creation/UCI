"""Closed native wire contracts for the N8 reading-room fixture."""

import re
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StrictBool, StringConstraints

from .models import Fingerprint, PositiveInteger, StrictModel, UtcTimestamp, UUID4String


def _draft(value: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9 .-]{1,80}", value) is None or value != value.strip():
        raise ValueError("invalid reading-room draft")
    return value


Draft = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=80), AfterValidator(_draft)
]
Window = Literal["morning", "afternoon"]
Action = Literal["open", "fill", "generate"]
Stage = Literal["blank", "opened", "filled", "generated"]
Mode = Literal["agent", "owner"]
Status = Literal[
    "queued",
    "executing",
    "stopping",
    "owner_control",
    "completed",
    "cancelled",
    "failed",
    "interrupted",
    "cleanup_required",
]
Operation = Literal["start", "takeover", "cancel", "withdraw", "fill", "generate"]


class _Scoped(StrictModel):
    expected_scope_version: PositiveInteger
    expected_control_version: PositiveInteger


class ComputerStart(_Scoped):
    operation: Literal["start"]


class _ForRun(_Scoped):
    run_id: UUID4String


class ComputerRunControl(_ForRun):
    operation: Literal["takeover", "cancel", "withdraw"]


class _AtRevision(_ForRun):
    expected_revision: PositiveInteger


class ComputerFill(_AtRevision):
    operation: Literal["fill"]
    draft: Draft
    window: Window


class ComputerGenerate(_AtRevision):
    operation: Literal["generate"]


class ComputerEnvelope(StrictModel):
    command_id: UUID4String
    command: Annotated[
        ComputerStart | ComputerRunControl | ComputerFill | ComputerGenerate, Field(discriminator="operation")
    ]


class ComputerReceipt(StrictModel):
    command_id: UUID4String
    operation: Operation
    run_id: UUID4String
    duplicate: StrictBool
    committed_at: UtcTimestamp


class ComputerArtifact(StrictModel):
    name: Literal["reading-report.txt"]
    sha256: Fingerprint
    bytes: PositiveInteger


class ComputerReport(StrictModel):
    run_id: UUID4String
    readable: StrictBool
    artifact: ComputerArtifact


class ComputerEvent(StrictModel):
    sequence: PositiveInteger
    status: Status
    stage: Stage
    action: Action | None
    at: UtcTimestamp


class ComputerRun(StrictModel):
    run_id: UUID4String
    revision: PositiveInteger
    status: Status
    mode: Mode
    stage: Stage
    in_flight: Action | None
    draft: Draft | None
    window: Window | None
    reason: str | None
    created_at: UtcTimestamp
    updated_at: UtcTimestamp
    expires_at: UtcTimestamp
    artifact: ComputerArtifact | None
    events: tuple[ComputerEvent, ...]


class ComputerView(StrictModel):
    responsibility_id: UUID4String
    scope_version: PositiveInteger
    control_version: PositiveInteger
    read_only: StrictBool
    can_start: StrictBool
    run: ComputerRun | None
    previous_reports: tuple[ComputerReport, ...]
