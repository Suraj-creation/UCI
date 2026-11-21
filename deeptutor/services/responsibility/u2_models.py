"""Closed native API values for the offline U2 fixture."""

from typing import Literal

from .models import (
    Fingerprint,
    NonnegativeInteger,
    PositiveInteger,
    StrictModel,
    UtcTimestamp,
    UUID4String,
)

ArtifactName = Literal["decision_report.md", "comparison.csv", "sources.jsonl", "verification.md"]
Stage = Literal["learning", "access", "synthesis", "challenge"]
Substantive = Literal["fixture_supported", "inconclusive"]


class U2Assumptions(StrictModel):
    background: str
    goal: str
    language: str
    accessibility: str
    time_minutes: PositiveInteger


class U2Command(StrictModel):
    command_id: UUID4String
    expected_scope_version: PositiveInteger
    expected_control_version: PositiveInteger


class U2WorkerClaim(StrictModel):
    pass


class U2WorkerCheckpoint(StrictModel):
    run_id: UUID4String
    attempt_no: PositiveInteger
    fence: UUID4String
    output: dict | list


class U2Receipt(StrictModel):
    command_id: UUID4String
    responsibility_id: UUID4String
    scope_version: PositiveInteger
    run_id: UUID4String


class U2Attempt(StrictModel):
    stage: Stage
    attempt_no: PositiveInteger
    status: Literal["running", "done", "interrupted", "blocked"]
    started_at: UtcTimestamp
    finished_at: UtcTimestamp | None
    reason: str | None
    checkpoint_sha256: Fingerprint | None
    worker_id: str
    worker_instance_id: UUID4String


class U2Artifact(StrictModel):
    name: ArtifactName
    sha256: Fingerprint
    bytes: NonnegativeInteger


class U2Verification(StrictModel):
    mechanical: Literal["passed"] = "passed"
    substantive: Substantive
    human_acceptance: Literal["not_recorded"] = "not_recorded"
    delivery: Literal[
        "owner_download_available", "owner_download_partial", "owner_download_withdrawn"
    ] = "owner_download_available"


class U2RunState(StrictModel):
    reason: str | None = None
    attempts: tuple[U2Attempt, ...] = ()
    artifacts: tuple[U2Artifact, ...] = ()
    verification: U2Verification | None = None
    # Read-time authority is separate from slots still held by durable attempts.
    execution_authority: Literal["frozen", "expired"] | None = None
    retained_execution_slots: NonnegativeInteger = 0


class U2View(U2RunState):
    responsibility_id: UUID4String
    scope_version: PositiveInteger
    control_version: PositiveInteger
    read_only: bool
    status: Literal[
        "not_started", "queued", "running", "paused", "blocked", "complete", "cancelled"
    ]
    run_id: UUID4String | None = None
    started_at: UtcTimestamp | None = None
    deadline_at: UtcTimestamp | None = None
    assumptions: U2Assumptions


class U2RunHistory(U2RunState):
    responsibility_id: UUID4String
    scope_version: PositiveInteger
    starting_control_version: PositiveInteger
    run_id: UUID4String
    started_at: UtcTimestamp
    deadline_at: UtcTimestamp
    status: Literal["queued", "running", "paused", "blocked", "complete", "cancelled"]
