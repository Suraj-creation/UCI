"""Strict N4 test-effect values. Private witnesses are never an API schema root.

The DTOs describe a synthetic exercise; they never confer native authority. The
owner verifies native sessions and the receiver authenticates original facts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StrictBool, StringConstraints, TypeAdapter

from .handoff_models import ExactTrue, HandoffParentCut
from .models import (
    MAX_INTEGER,
    Fingerprint,
    NativeUID,
    NonnegativeInteger,
    PositiveInteger,
    StrictModel,
    UtcTimestamp,
    UUID4String,
    WorkspaceID,
)

__all__ = [
    "MessageSend",
    "DocumentUpdate",
    "ActionContext",
    "CanonicalMessageSend",
    "CanonicalDocumentUpdate",
    "RequestIntent",
    "ReviseIntent",
    "RenewReview",
    "ApproveEffect",
    "RejectEffect",
    "RevokePermission",
    "StopOutcomeChecks",
    "LookupEffect",
    "EffectCommandEnvelope",
    "EffectCommandResult",
    "EffectsView",
    "EffectsSummary",
    "EffectDetail",
    "IntentSummary",
    "PermissionView",
    "ActionView",
    "ApprovalView",
    "AttemptView",
    "LookupView",
    "EffectAuditEntry",
    "EffectTargetView",
    "CombinedUnit",
    "CombinedAttribution",
    "CombinedAccountingView",
    "EffectActionHistory",
]


def _utf8(value: str) -> str:
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ValueError("invalid text") from None
    return value


Text = Annotated[str, StringConstraints(strict=True, max_length=16384), AfterValidator(_utf8)]
ShortText = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=160), AfterValidator(_utf8)
]
TargetID = Annotated[str, StringConstraints(strict=True, pattern=r"^test-[a-z0-9][a-z0-9-]{0,62}$")]


def _amount(value: str) -> str:
    if int(value) > MAX_INTEGER:
        raise ValueError("amount out of range")
    return value


DecimalAmount = Annotated[
    str, StringConstraints(strict=True, pattern=r"^(0|[1-9][0-9]{0,18})$"), AfterValidator(_amount)
]


class MessageSend(StrictModel):
    operation: Literal["message.send"]
    target: TargetID
    audience: TargetID
    subject: Text
    body: Text


class DocumentUpdate(StrictModel):
    operation: Literal["document.update"]
    target: TargetID
    expected_version: PositiveInteger
    content: Text


EffectDraft = Annotated[MessageSend | DocumentUpdate, Field(discriminator="operation")]
DRAFT_ADAPTER = TypeAdapter(EffectDraft)


class ActionContext(StrictModel):
    account_id: NativeUID
    workspace_id: WorkspaceID
    responsibility_id: UUID4String
    store_epoch: UUID4String
    scope_version: PositiveInteger
    permission_id: UUID4String
    permission_version: PositiveInteger


class _CanonicalBase(ActionContext):
    schema_version: Literal["1.0"] = "1.0"
    provider: Literal["fake-effects-v1"] = "fake-effects-v1"
    catalogue_version: Literal["fake-effects-v1"] = "fake-effects-v1"


class CanonicalMessageSend(MessageSend, _CanonicalBase):
    pass


class CanonicalDocumentUpdate(DocumentUpdate, _CanonicalBase):
    provider: Literal["fake-effects-v1", "sandbox-calendar-v1", "paired-notes-v1", "synthetic-classroom-v1"] = "fake-effects-v1"


CanonicalAction = Annotated[
    CanonicalMessageSend | CanonicalDocumentUpdate, Field(discriminator="operation")
]
ACTION_ADAPTER = TypeAdapter(CanonicalAction)


class _ParentCut(StrictModel):
    expected_record_version: PositiveInteger
    expected_scope_version: PositiveInteger
    expected_control_version: PositiveInteger


class RequestIntent(_ParentCut):
    operation: Literal["request_intent"]
    request_id: UUID4String
    permission_name: ShortText
    accept_preparation: ExactTrue
    forward_expires_at: UtcTimestamp
    recovery_expires_at: UtcTimestamp
    draft: EffectDraft


class ReviseIntent(_ParentCut):
    operation: Literal["revise_intent"]
    intent_id: UUID4String
    expected_generation: PositiveInteger
    permission_name: ShortText
    accept_preparation: ExactTrue
    forward_expires_at: UtcTimestamp
    recovery_expires_at: UtcTimestamp
    draft: EffectDraft


class RenewReview(_ParentCut):
    operation: Literal["renew_review"]
    intent_id: UUID4String
    action_id: UUID4String


class _Decision(_ParentCut):
    intent_id: UUID4String
    action_id: UUID4String
    digest: Fingerprint
    approval_id: UUID4String
    review_revision: PositiveInteger
    review_context: Annotated[
        str,
        StringConstraints(strict=True, min_length=1, max_length=4096, pattern=r"^[A-Za-z0-9_-]+$"),
    ]


class ApproveEffect(_Decision):
    operation: Literal["approve"]


class RejectEffect(_Decision):
    operation: Literal["reject"]


class RevokePermission(_ParentCut):
    operation: Literal["revoke_permission"]
    intent_id: UUID4String
    permission_id: UUID4String
    stop_recovery: StrictBool = False


class StopOutcomeChecks(_ParentCut):
    operation: Literal["stop_outcome_checks"]
    intent_id: UUID4String
    permission_id: UUID4String


class LookupEffect(_ParentCut):
    operation: Literal["lookup"]
    intent_id: UUID4String
    action_id: UUID4String


EffectCommand = Annotated[
    RequestIntent
    | ReviseIntent
    | RenewReview
    | ApproveEffect
    | RejectEffect
    | RevokePermission
    | StopOutcomeChecks
    | LookupEffect,
    Field(discriminator="operation"),
]


class EffectCommandEnvelope(StrictModel):
    protocol_version: Literal["1.0"] = "1.0"
    command_id: UUID4String
    command: EffectCommand


class EffectCommandResult(StrictModel):
    protocol_version: Literal["1.0"] = "1.0"
    command_id: UUID4String
    operation: Literal[
        "request_intent",
        "revise_intent",
        "renew_review",
        "approve",
        "reject",
        "revoke_permission",
        "stop_outcome_checks",
        "lookup",
    ]
    outcome: Literal["applied", "rejected"]
    reason: ShortText
    intent_id: UUID4String | None = None
    generation: PositiveInteger | None = None
    action_id: UUID4String | None = None
    approval_id: UUID4String | None = None
    attempt_id: UUID4String | None = None
    lookup_id: UUID4String | None = None
    duplicate: StrictBool = False


class EffectTargetView(StrictModel):
    operation: Literal["message.send", "document.update"]
    target: TargetID
    audience: TargetID | None


class IntentSummary(StrictModel):
    intent_id: UUID4String
    generation: PositiveInteger
    status: Literal[
        "queued",
        "preparing",
        "prepared",
        "approved",
        "admitted",
        "invalidated",
        "rejected",
        "cancelled",
    ]
    operation: Literal["message.send", "document.update"]
    target: TargetID
    created_at: UtcTimestamp


class PermissionView(StrictModel):
    permission_id: UUID4String
    name: ShortText
    version: PositiveInteger
    operation: Literal["message.send", "document.update"]
    target: TargetID
    audience: TargetID | None
    forward_active: StrictBool
    recovery_active: StrictBool
    forward_expires_at: UtcTimestamp
    recovery_expires_at: UtcTimestamp


class ActionView(StrictModel):
    action_id: UUID4String
    intent_id: UUID4String
    generation: PositiveInteger
    digest: Fingerprint
    payload: CanonicalAction
    adopted_at: UtcTimestamp


class EffectActionHistory(StrictModel):
    action_id: UUID4String
    intent_id: UUID4String
    generation: PositiveInteger
    digest: Fingerprint
    adopted_at: UtcTimestamp


class ApprovalView(StrictModel):
    approval_id: UUID4String
    action_id: UUID4String
    review_revision: PositiveInteger
    status: Literal[
        "pending", "approved", "rejected", "consumed", "invalidated", "needs_fresh_review"
    ]
    created_at: UtcTimestamp
    expires_at: UtcTimestamp
    intended_approver: NativeUID
    record_version: PositiveInteger
    scope_version: PositiveInteger
    control_version: PositiveInteger
    review_context: str | None = None  # Computed by the owner; GET never stores/extends it.
    decision: Literal["approved", "rejected"] | None = None
    decided_at: UtcTimestamp | None = None
    consumed_at: UtcTimestamp | None = None


class AttemptView(StrictModel):
    attempt_id: UUID4String
    action_id: UUID4String
    admitted_at: UtcTimestamp
    outcome: Literal["unknown", "succeeded", "failed", "conflicted"]
    usage_state: Literal["unknown", "final", "conflicted"]
    stop_state: Literal["unknown", "stopped", "conflicted"]
    possible_invocations: Literal[1] = 1
    observed_invocations: NonnegativeInteger
    committed_effects: NonnegativeInteger


class CalendarAttemptView(AttemptView):
    calendar_receipt_id: UUID4String


class PairedNotesAttemptView(AttemptView):
    paired_notes_receipt_id: UUID4String


class LookupView(StrictModel):
    lookup_id: UUID4String
    attempt_id: UUID4String
    number: PositiveInteger
    state: Literal["pending", "completed", "unknown"]
    requested_at: UtcTimestamp


class EffectAuditEntry(StrictModel):
    sequence: PositiveInteger
    event: ShortText
    actor_role: Literal["human", "preparer", "owner", "receiver"]
    actor_id: ShortText
    recorded_at: UtcTimestamp


class EffectsView(StrictModel):
    protocol_version: Literal["1.0"] = "1.0"
    responsibility_id: UUID4String
    parent: HandoffParentCut
    revision: PositiveInteger
    synthetic_exercise: ExactTrue = True
    capability: Literal["test_exercise"] = "test_exercise"
    catalogue: tuple[EffectTargetView, ...]
    intents: tuple[IntentSummary, ...]
    provider_quarantined: StrictBool
    provider_available: StrictBool = True
    provider_reason: ShortText | None = None
    read_only: StrictBool


class EffectsViewWithCalendar(EffectsView):
    calendar_target: Literal["test-aven-study-calendar"]


EffectsSummary = EffectsView


class EffectDetail(StrictModel):
    protocol_version: Literal["1.0"] = "1.0"
    responsibility_id: UUID4String
    parent: HandoffParentCut
    revision: PositiveInteger
    synthetic_exercise: ExactTrue = True
    intent: IntentSummary
    permission: PermissionView
    action: ActionView | None
    approval: ApprovalView | None
    attempt: CalendarAttemptView | PairedNotesAttemptView | AttemptView | None
    lookups: tuple[LookupView, ...]
    audit: tuple[EffectAuditEntry, ...]
    historical: StrictBool = False
    action_history: tuple[EffectActionHistory, ...] = ()
    approval_history: tuple[ApprovalView, ...] = ()


class EffectDetailWithDecision(EffectDetail):
    decision_availability: Literal[
        "review_required",
        "waiting_for_window",
        "permission_refused",
        "occurrence_policy_refused",
        "outbound_content_refused",
        "outbound_notice_content_refused",
        "blocked_before_invocation",
        "unavailable",
    ]


class EffectDetailWithReviewExpiry(EffectDetail):
    decision_availability: Literal["review_expired"]


MessageCostRefusal = Literal[
    "payer_unresolved",
    "payer_ambiguous",
    "payer_evidence_conflict",
    "provider_evidence_conflict",
    "parent_overrun_recorded",
    "parent_attempts_exhausted",
    "parent_checkpoint_bytes_exhausted",
    "parent_fixture_units_exhausted",
    "payer_open_attempts_in_use",
    "payer_fixture_units_exhausted",
    "handoff_capacity_exhausted",
    "receiver_unavailable",
]


class EffectMeterAmount(StrictModel):
    limit: DecimalAmount
    counted: DecimalAmount
    reserved: DecimalAmount
    held: DecimalAmount


class TestMessageCost(StrictModel):
    meter: Literal["test_message_v1"]
    pricing: Literal["unavailable"]
    deadline: UtcTimestamp
    attempt_id: UUID4String | None
    attempt_limit: DecimalAmount
    slot_limit: DecimalAmount
    accounted_bytes: EffectMeterAmount
    test_units: EffectMeterAmount
    protected_recovery: DecimalAmount
    refusal: MessageCostRefusal | None


class EffectDetailWithCost(EffectDetailWithDecision):
    work_cost: TestMessageCost


class EffectDetailWithReviewExpiryAndCost(EffectDetailWithReviewExpiry):
    work_cost: TestMessageCost


class CombinedUnit(StrictModel):
    unit: Literal["attempts", "bytes", "fixture_units", "execution_slots"]
    allowance: DecimalAmount
    consumed: DecimalAmount
    reserved: DecimalAmount
    uncertain: DecimalAmount
    recovery_remaining: DecimalAmount
    remaining: DecimalAmount
    over_limit: DecimalAmount


class CombinedAttribution(StrictModel):
    source: Literal["planning", "content", "preparation", "effect", "recovery", "u2", "computer"]
    units: tuple[CombinedUnit, ...]


class CombinedAccountingView(StrictModel):
    protocol_version: Literal["1.1"] = "1.1"
    responsibility_id: UUID4String
    observed_at: UtcTimestamp
    synthetic_exercise: ExactTrue = True
    parent: HandoffParentCut
    accounting_revision: PositiveInteger
    coverage: Literal[
        "planning_preparation_effect_recovery",
        "planning_preparation_effect_recovery_u2",
        "planning_preparation_effect_recovery_u2_computer",
    ] = "planning_preparation_effect_recovery"
    units: tuple[CombinedUnit, ...]
    attribution: tuple[CombinedAttribution, ...]
    payer_quarantined: StrictBool
    provider_quarantined: StrictBool
    waiting: tuple[ShortText, ...]


# Private values: never listed in __all__ or API contract bundles.
@dataclass(frozen=True, slots=True)
class CheckedEffectAuthority:
    principal_id: str
    workspace_id: str
    owner_incarnation: str
    session_hash: str
    expires_at: str
    review_context_hash: str
    approval_id: str
    action_id: str
    digest: str
    review_revision: int
    parent_record_version: int
    parent_scope_version: int
    parent_control_version: int


@dataclass(frozen=True, slots=True)
class EffectAdmission:
    intent_id: str
    action_id: str
    approval_id: str
    attempt_id: str
    operation_id: str
    idempotency_key: str
    digest: str
    canonical_bytes: bytes = field(repr=False)
    receiver_id: str
    store_epoch: str
    owner_incarnation: str
    owner_fence: int
    expires_at: str
    charge_id: str


class ProviderFact(StrictModel):
    receipt_id: UUID4String
    receiver_id: UUID4String
    store_epoch: UUID4String
    operation_id: UUID4String
    action_id: UUID4String
    attempt_id: UUID4String
    digest: Fingerprint
    target: TargetID
    outcome: Literal["unknown", "succeeded", "failed"] = "unknown"
    fixture_units: NonnegativeInteger | None = None
    byte_count: NonnegativeInteger | None = None
    usage_final: StrictBool = False
    stopped: StrictBool | None = None
    observed_invocations: NonnegativeInteger = 0
    committed_effects: NonnegativeInteger = 0
    signature: Fingerprint


class _PrepIdentity(StrictModel):
    intent_id: UUID4String
    generation: PositiveInteger


class ClaimPreparation(_PrepIdentity):
    operation: Literal["claim"]


class _PrepHolder(_PrepIdentity):
    preparation_no: PositiveInteger
    fence: PositiveInteger


class ProposeEffect(_PrepHolder):
    operation: Literal["propose"]
    draft: EffectDraft
    fixture_units: NonnegativeInteger


class ReleasePreparation(_PrepHolder):
    operation: Literal["release"]
    fixture_units: NonnegativeInteger


class EffectPreparationEnvelope(StrictModel):
    protocol_version: Literal["1.0"] = "1.0"
    command_id: UUID4String
    command: Annotated[
        ClaimPreparation | ProposeEffect | ReleasePreparation, Field(discriminator="operation")
    ]


class EffectPreparationRenew(_PrepHolder):
    protocol_version: Literal["1.0"] = "1.0"


class EffectPreparationResult(StrictModel):
    protocol_version: Literal["1.0"] = "1.0"
    command_id: UUID4String
    operation: Literal["claim", "propose", "release"]
    outcome: Literal["applied", "rejected"]
    reason: ShortText
    intent_id: UUID4String | None = None
    generation: PositiveInteger | None = None
    preparation_no: PositiveInteger | None = None
    fence: NonnegativeInteger | None = None
    action_id: UUID4String | None = None
    approval_id: UUID4String | None = None
    lease_ms: PositiveInteger | None = None
    draft: EffectDraft | None = None
    duplicate: StrictBool = False


@dataclass(frozen=True, slots=True)
class EffectPreparationOutcome:
    result: EffectPreparationResult
    duplicate: bool
    closed: frozenset = frozenset()
    granted: tuple | None = None


@dataclass(frozen=True, slots=True)
class ReceiverState:
    initialized: bool
    header_fingerprint: str | None
    admitted: bool


@dataclass(frozen=True, slots=True)
class CheckedNoHandoff:
    """Minted only by the dispatcher before it calls acceptance for this attempt."""

    attempt_id: str
    owner_incarnation: str
    owner_fence: int
    reason: str
