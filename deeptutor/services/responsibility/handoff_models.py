"""Versioned planner-handoff values. This module owns no storage or authority.

The private worker listener accepts only the worker request bodies below.
WorkerProof and CheckedWorker are server-only values built after signature and
owner checks and are never accepted from a body. Handoff records are
subordinate to the unchanged parent; nothing here adopts or executes a plan.
"""

from __future__ import annotations

import json
from types import MappingProxyType
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    StringConstraints,
    model_serializer,
    model_validator,
)

from .models import (
    PROTOCOL_VERSION,
    Criterion,
    Fingerprint,
    NonnegativeInteger,
    OutcomeText,
    PositiveInteger,
    Reason,
    ResponsibilityState,
    StrictModel,
    Title,
    UtcTimestamp,
    UUID4String,
)


def _exactly(expected: object) -> BeforeValidator:
    # Lax literals would accept 1 for True or 1.0 for 1; fixed flags are exact.
    def check(value: object) -> object:
        if type(value) is not type(expected) or value != expected:
            raise ValueError(f"must be exactly {expected!r}")
        return value

    return BeforeValidator(check)


def _json_object(value: dict[str, Any]) -> dict[str, Any]:
    # Nested values are not covered by allow_inf_nan; the payload must survive
    # canonical JSON exactly as handoff.payload_digest encodes it.
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as error:
        raise ValueError("payload must be a finite JSON object") from error
    return value


# Reported amounts stay exact in the browser (S3 accounting; models.MAX_INTEGER is for sums).
MAX_EXACT_AMOUNT = (1 << 53) - 1
ExactTrue = Annotated[Literal[True], _exactly(True)]
ExactFalse = Annotated[Literal[False], _exactly(False)]
WorkerID = Annotated[str, StringConstraints(strict=True, pattern=r"^w_[a-z0-9-]{1,32}$")]
JsonObject = Annotated[dict[str, Any], AfterValidator(_json_object)]
FixtureUnits = Annotated[int, Field(strict=True, ge=0, le=MAX_EXACT_AMOUNT)]

AssignmentKindName = Literal["synthetic_plan"]
AssignmentStatus = Literal["queued", "active", "awaiting_result_validation", "blocked", "cancelled"]
BlockedReason = Literal["parent_not_eligible", "attempt_limit_reached"]
AttemptStatus = Literal["open", "succeeded", "failed", "interrupted", "cancelled"]
CloseBasis = Literal[
    "worker_released",
    "lease_expired_fenced",
    "owner_restart",
    "owner_control",
    "proposal_rejected",
    "account_access_lost",
]
Ownership = Literal["active", "expired", "absent", "unknown"]
ReceiptOperation = Literal["claim", "checkpoint", "propose_plan", "release"]
TrackID = Literal["research-1", "research-2", "synthesis", "challenge"]
TrackRole = Literal["research", "synthesis", "challenge"]

# The closed attempt status / close basis pairing (plan §3.3). A closure
# without a basis is a success; `open` is never a closure.
ATTEMPT_STATUS_BY_BASIS = MappingProxyType(
    {
        None: "succeeded",
        "proposal_rejected": "failed",
        "worker_released": "interrupted",
        "lease_expired_fenced": "interrupted",
        "owner_restart": "interrupted",
        "account_access_lost": "interrupted",
        "owner_control": "cancelled",
    }
)
ATTEMPT_PAIRS = frozenset(
    {("open", None), *((status, basis) for basis, status in ATTEMPT_STATUS_BY_BASIS.items())}
)


# Synthetic plan shape (validated against the U2 values in handoff.validate_plan)


class PlanFixtureLimits(StrictModel):
    author_proposed_not_policy: ExactTrue
    total_invocations: PositiveInteger
    tokens: PositiveInteger
    active_execution_minutes: PositiveInteger
    retained_artifact_bytes: PositiveInteger
    completion_notifications_per_audience_and_version: PositiveInteger


class TrackFixtureLimits(StrictModel):
    author_proposed_not_policy: ExactTrue
    replacements_max: NonnegativeInteger
    delegation_depth_max: NonnegativeInteger
    invocations_per_attempt: PositiveInteger | None


class SyntheticTrack(StrictModel):
    track_id: TrackID
    role: TrackRole
    objective: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=500)]
    expected_evidence: Annotated[
        tuple[Annotated[str, StringConstraints(strict=True, min_length=1, max_length=300)], ...],
        Field(min_length=1, max_length=4),
    ]
    fixture_limits: TrackFixtureLimits


class SyntheticPlan(StrictModel):
    plan_version: Annotated[Literal[1], _exactly(1)]
    planner: Literal["synthetic-deterministic-v1"]
    scope_version: PositiveInteger
    scope_digest: Fingerprint
    not_adopted: ExactTrue
    fixture_limits: PlanFixtureLimits
    tracks: Annotated[tuple[SyntheticTrack, ...], Field(min_length=4, max_length=4)]


# Worker requests (private listener bodies)


class Claim(StrictModel):
    operation: Literal["claim"]
    assignment_id: UUID4String


class _ReportsFixtureUnits(StrictModel):
    """Protocol 1.1 commands carry the worker's cumulative fixture units.

    The envelope requires the value at 1.1 and refuses the key at 1.0. An unset
    value is left out of dumps, so a 1.0 command still round-trips unchanged.
    """

    fixture_units: FixtureUnits | None = None

    @model_serializer(mode="wrap")
    def omit_unreported(self, handler):
        data = handler(self)
        if data.get("fixture_units") is None:
            data.pop("fixture_units", None)
        return data


class Checkpoint(_ReportsFixtureUnits):
    operation: Literal["checkpoint"]
    assignment_id: UUID4String
    attempt_no: PositiveInteger
    fence: PositiveInteger
    seq: PositiveInteger
    payload: JsonObject
    digest: Fingerprint


class ProposePlan(_ReportsFixtureUnits):
    operation: Literal["propose_plan"]
    assignment_id: UUID4String
    attempt_no: PositiveInteger
    fence: PositiveInteger
    seq: PositiveInteger
    plan: SyntheticPlan
    digest: Fingerprint


class Release(_ReportsFixtureUnits):
    operation: Literal["release"]
    assignment_id: UUID4String
    attempt_no: PositiveInteger
    fence: PositiveInteger


WorkerCommand = Annotated[
    Claim | Checkpoint | ProposePlan | Release, Field(discriminator="operation")
]


class WorkerCommandEnvelope(StrictModel):
    protocol_version: Literal["1.0", "1.1"]
    command_id: UUID4String
    command: WorkerCommand

    @model_validator(mode="after")
    def report_matches_protocol(self):
        # Judged on the keys actually supplied, so an explicit null is refused at 1.0.
        if self.protocol_version == "1.0":
            if "fixture_units" in self.command.model_fields_set:
                raise ValueError("protocol 1.0 carries no fixture units")
        elif isinstance(self.command, _ReportsFixtureUnits) and self.command.fixture_units is None:
            raise ValueError("protocol 1.1 requires the cumulative fixture units")
        return self


class ChallengeRequest(StrictModel):
    protocol_version: Literal["1.0"]
    worker_id: WorkerID


class ChallengeResult(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    challenge: Fingerprint


class HelloRequest(StrictModel):
    protocol_version: Literal["1.0"]


class DiscoverRequest(StrictModel):
    protocol_version: Literal["1.0"]


class WorkerLimits(StrictModel):
    lease_ms: PositiveInteger
    checkpoints_per_attempt: PositiveInteger
    checkpoint_bytes: PositiveInteger
    proposal_bytes: PositiveInteger
    discovery_rows: PositiveInteger
    discovery_interval_ms: PositiveInteger


class HelloResult(StrictModel):
    protocol_version: Literal["1.0", "1.1"] = PROTOCOL_VERSION
    worker_id: WorkerID
    instance_id: UUID4String
    owner_incarnation: UUID4String
    limits: WorkerLimits


class DiscoverResult(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    handles: tuple[UUID4String, ...]


class RenewRequest(StrictModel):
    protocol_version: Literal["1.0"]
    assignment_id: UUID4String
    attempt_no: PositiveInteger
    fence: PositiveInteger


class RenewResult(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    assignment_id: UUID4String
    attempt_no: PositiveInteger
    fence: PositiveInteger
    lease_remaining_ms: NonnegativeInteger


class ResultRequest(StrictModel):
    protocol_version: Literal["1.0"]
    command_id: UUID4String


class ReleasedScope(StrictModel):
    """Scope content released at claim; never an account, workspace or parent id."""

    scope_version: PositiveInteger
    title: Title
    outcome: OutcomeText
    completion_criteria: Annotated[tuple[Criterion, ...], Field(min_length=1, max_length=20)]
    scope_digest: Fingerprint


class VerifiedCheckpoint(StrictModel):
    attempt_no: PositiveInteger
    seq: PositiveInteger
    kind: Literal["progress"]
    payload: JsonObject
    digest: Fingerprint


class AttemptClosure(StrictModel):
    attempt_no: PositiveInteger
    close_basis: CloseBasis
    fence: PositiveInteger


class WorkerCommandResult(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    command_id: UUID4String
    operation: ReceiptOperation
    outcome: Literal["applied", "rejected"]
    reason: Reason
    assignment_id: UUID4String | None
    attempt_no: PositiveInteger | None
    fence: NonnegativeInteger | None
    checkpoint_seq: PositiveInteger | None
    digest: Fingerprint | None
    closure: AttemptClosure | None
    lease_ms: PositiveInteger | None
    released_scope: ReleasedScope | None
    prior_checkpoints: tuple[VerifiedCheckpoint, ...]
    duplicate: Annotated[bool, Field(strict=True)]


class TransportErrorBody(StrictModel):
    code: Reason
    message: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=1024)]
    outcome: Literal["not_applied", "unknown"]
    command_id: UUID4String | None = None


class WorkerTransportError(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    error: TransportErrorBody


# Server-only worker identities


class WorkerProof(StrictModel):
    """Built only by the listener after signature and sequence checks."""

    worker_id: WorkerID
    instance_id: UUID4String
    owner_incarnation: UUID4String
    sequence: NonnegativeInteger


class CheckedWorker(StrictModel):
    """Built by the owner under G; the ledger compares it to its own binding."""

    worker_id: WorkerID
    instance_id: UUID4String
    owner_incarnation: UUID4String
    store_instance_id: UUID4String
    evaluation_profile_fingerprint: Fingerprint
    registration_digest: Fingerprint


# Public handoff view (read-only; the parent cut is read in the same transaction)


class HandoffParentCut(StrictModel):
    state: ResponsibilityState
    blocker: Reason | None
    record_version: PositiveInteger
    scope_version: PositiveInteger
    control_version: PositiveInteger
    last_seq: NonnegativeInteger


class AttemptUsage(StrictModel):
    commands: NonnegativeInteger
    renewals: NonnegativeInteger
    discovery_calls: NonnegativeInteger
    checkpoints: NonnegativeInteger
    checkpoint_bytes: NonnegativeInteger


class CheckpointSummary(StrictModel):
    seq: PositiveInteger
    kind: Literal["progress", "plan_proposal"]
    digest: Fingerprint
    bytes: PositiveInteger
    committed_at: UtcTimestamp


class HandoffAttempt(StrictModel):
    attempt_no: PositiveInteger
    worker_id: WorkerID
    status: AttemptStatus
    close_basis: CloseBasis | None
    effect_certainty: Literal["not_dispatched"]
    fence: PositiveInteger
    opened_at: UtcTimestamp
    closed_at: UtcTimestamp | None
    usage: AttemptUsage
    checkpoints: tuple[CheckpointSummary, ...]

    @model_validator(mode="after")
    def closed_pairing(self):
        if (self.status, self.close_basis) not in ATTEMPT_PAIRS:
            raise ValueError("attempt status and close basis are not a permitted pair")
        if (self.status == "open") != (self.closed_at is None):
            raise ValueError("only an open attempt has no closing time")
        return self


class HandoffProposal(StrictModel):
    attempt_no: PositiveInteger
    seq: PositiveInteger
    digest: Fingerprint
    recorded_at: UtcTimestamp
    adopted: ExactFalse
    plan: SyntheticPlan


class HandoffAssignment(StrictModel):
    assignment_id: UUID4String
    scope_version: PositiveInteger
    kind: AssignmentKindName
    status: AssignmentStatus
    blocked_reason: BlockedReason | None
    attempt_count: NonnegativeInteger
    attempt_limit: PositiveInteger
    fence_version: NonnegativeInteger
    handoff_version: PositiveInteger
    ownership: Ownership
    holder_worker_id: WorkerID | None
    last_contact_at: UtcTimestamp | None
    last_checkpoint_at: UtcTimestamp | None
    last_checkpoint_seq: PositiveInteger | None
    last_checkpoint_attempt: PositiveInteger | None
    attempts: tuple[HandoffAttempt, ...]
    proposal: HandoffProposal | None

    @model_validator(mode="after")
    def blocked_pairing(self):
        if (self.status == "blocked") != (self.blocked_reason is not None):
            raise ValueError("only a blocked assignment has a blocked reason")
        return self


class PlanningHandoffView(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    responsibility_id: UUID4String
    parent: HandoffParentCut
    handoff_version: NonnegativeInteger
    observed_at: UtcTimestamp
    synthetic_exercise: ExactTrue
    plan_adopted: ExactFalse
    min_read_interval_ms: PositiveInteger
    assignments: tuple[HandoffAssignment, ...]
