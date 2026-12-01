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
Operation = Literal["start", "takeover", "cancel", "withdraw", "fill", "generate", "handback"]
ComputerCapability = Literal[
    "browser_semantic",
    "scoped_files",
    "owner_takeover",
    "stop_witness",
    "same_host_recovery",
    "artifact_export",
    "browser_visual",
    "desktop_observation",
    "desktop_input",
    "terminal",
    "live_read_only_web",
    "persistent_profile",
    "profile_handoff",
    "agent_resume",
    "hostile_workload_isolation",
    "workspace_disk_quota",
]
CLEANUP_WITNESS_FAILURES = frozenset(
    {
        "process_stop_unconfirmed",
        "scratch_cleanup_unconfirmed",
        "profile_cleanup_unconfirmed",
    }
)


class _Scoped(StrictModel):
    expected_scope_version: PositiveInteger
    expected_control_version: PositiveInteger


class ComputerStart(_Scoped):
    operation: Literal["start"]
    expected_runtime: Fingerprint | None = None
    requires: Annotated[tuple[ComputerCapability, ...], Field(max_length=16)] | None = None


class _ForRun(_Scoped):
    run_id: UUID4String


class ComputerTakeover(_ForRun):
    operation: Literal["takeover"]
    expected_revision: PositiveInteger | None = None


class ComputerRunControl(_ForRun):
    operation: Literal["cancel", "withdraw"]


class _AtRevision(_ForRun):
    expected_revision: PositiveInteger


class ComputerFill(_AtRevision):
    operation: Literal["fill"]
    draft: Draft
    window: Window


class ComputerGenerate(_AtRevision):
    operation: Literal["generate"]


class ComputerHandback(_AtRevision):
    operation: Literal["handback"]


class ComputerHeartbeat(StrictModel):
    run_id: UUID4String
    interval_id: UUID4String


class ComputerEnvelope(StrictModel):
    command_id: UUID4String
    command: Annotated[
        ComputerStart
        | ComputerTakeover
        | ComputerRunControl
        | ComputerFill
        | ComputerGenerate
        | ComputerHandback,
        Field(discriminator="operation"),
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


class ComputerRuntimeIdentity(StrictModel):
    runtime_id: Literal["windows_appcontainer_worksheet"]
    browser_version: str
    windows_build: PositiveInteger
    image_sha256: Fingerprint
    policy_version: Literal["closed_worksheet_v1"]
    network_policy: Literal["sealed_fixture"]
    qualified_capabilities: tuple[ComputerCapability, ...]


class ComputerRuntimeStatus(ComputerRuntimeIdentity):
    qualification: Fingerprint
    available: StrictBool


class ComputerControllerView(StrictModel):
    role: Literal["watch", "controller", "sign_in"]
    interval_id: UUID4String | None = None


class ComputerRuntimeView(ComputerView):
    session_control: ComputerControllerView | None = None
    runtime: ComputerRuntimeStatus
    missing_capabilities: tuple[ComputerCapability, ...]
    start_blocked: str | None
