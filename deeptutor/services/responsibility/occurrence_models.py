"""Closed command and view values for the synthetic N6 occurrence fixture."""

from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AfterValidator, Field, StrictBool, StrictStr, field_validator, model_validator

from .effects_models import TargetID
from .models import (
    Fingerprint,
    NonnegativeInteger,
    PositiveInteger,
    StrictModel,
    UtcTimestamp,
    UUID4String,
)
from .u2_models import U2Artifact

GrantKind = Literal["named", "reusable"]
SignalTrigger = Literal["event", "context"]
Trigger = Literal["schedule", "event", "context"]
PolicyState = Literal["active", "paused", "revoked", "superseded", "expired", "attention_required"]
Disposition = Literal["admitted", "suppressed"]
WorkState = Literal["queued", "running", "blocked", "complete", "cancelled", "paused"]
NoticeState = Literal["deferred", "available", "acknowledged", "suppressed"]
OccurrenceOperation = Literal[
    "configure", "pause", "resume", "revoke", "signal", "acknowledge", "prepare_fake"
]

MinuteOfDay = Annotated[int, Field(strict=True, ge=0, le=1439)]
GraceMinutes = Annotated[int, Field(strict=True, ge=1, le=120)]
FixtureLimit = Annotated[int, Field(strict=True, ge=1, le=3)]


def _iana_zone(value: str) -> str:
    if value in {"localtime", "posixrules"} or value.startswith(("posix/", "right/")):
        raise ValueError("zone must be an IANA time zone name")
    try:
        ZoneInfo(value)
    except (ValueError, ZoneInfoNotFoundError):
        raise ValueError("zone must be an IANA time zone name") from None
    return value


class Schedule(StrictModel):
    zone: Annotated[StrictStr, AfterValidator(_iana_zone)]
    minute_of_day: MinuteOfDay
    grace_minutes: GraceMinutes
    triggers: Annotated[
        tuple[Trigger, ...],
        Field(min_length=1, max_length=3, json_schema_extra={"uniqueItems": True}),
    ]
    quiet_start_minute: MinuteOfDay | None
    quiet_end_minute: MinuteOfDay | None
    max_notices_per_day: FixtureLimit

    @field_validator("triggers")
    @classmethod
    def _unique_triggers(cls, value: tuple[Trigger, ...]) -> tuple[Trigger, ...]:
        if len(value) != len(set(value)):
            raise ValueError("triggers must be unique")
        return value

    @model_validator(mode="after")
    def _validate_quiet_window(self):
        start, end = self.quiet_start_minute, self.quiet_end_minute
        if (start is None) != (end is None) or (start is not None and start == end):
            raise ValueError("quiet hours require two distinct endpoints or neither")
        return self


class _OccurrenceCut(StrictModel):
    expected_scope_version: PositiveInteger
    expected_control_version: PositiveInteger
    expected_policy_revision: NonnegativeInteger


class Configure(_OccurrenceCut):
    operation: Literal["configure"]
    grant_kind: GrantKind
    reuse_grant_id: UUID4String | None
    max_occurrences: FixtureLimit
    expires_at: UtcTimestamp
    schedule: Schedule


class PauseOccurrences(_OccurrenceCut):
    operation: Literal["pause"]


class ResumeOccurrences(_OccurrenceCut):
    operation: Literal["resume"]


class Revoke(_OccurrenceCut):
    operation: Literal["revoke"]


class Signal(_OccurrenceCut):
    operation: Literal["signal"]
    trigger: SignalTrigger
    event_id: UUID4String
    slot_at: UtcTimestamp


class Acknowledge(_OccurrenceCut):
    operation: Literal["acknowledge"]
    notice_id: UUID4String


class FakeTarget(StrictModel):
    target: TargetID
    audience: TargetID


class PrepareFake(_OccurrenceCut, FakeTarget):
    operation: Literal["prepare_fake"]
    notice_id: UUID4String


OccurrenceCommand = Annotated[
    Configure | PauseOccurrences | ResumeOccurrences | Revoke | Signal | Acknowledge | PrepareFake,
    Field(discriminator="operation"),
]


class OccurrenceEnvelope(StrictModel):
    command_id: UUID4String
    command: OccurrenceCommand


class OccurrenceReceipt(StrictModel):
    command_id: UUID4String
    operation: OccurrenceOperation
    duplicate: StrictBool
    policy_id: UUID4String | None
    occurrence_id: UUID4String | None
    notice_id: UUID4String | None
    intent_id: UUID4String | None


class PolicyView(StrictModel):
    policy_id: UUID4String
    revision: PositiveInteger
    state: PolicyState
    grant_id: UUID4String
    grant_kind: GrantKind
    admissions_used: NonnegativeInteger
    max_occurrences: FixtureLimit
    expires_at: UtcTimestamp
    schedule: Schedule


class FakeNoticeView(StrictModel):
    intent_id: UUID4String
    status: StrictStr
    operation_id: UUID4String | None
    effect_certainty: StrictStr | None


class NoticeView(StrictModel):
    notice_id: UUID4String
    state: NoticeState
    reason: StrictStr | None
    digest: Fingerprint
    available_at: UtcTimestamp | None
    acknowledged_at: UtcTimestamp | None
    fake: FakeNoticeView | None


class OccurrenceReport(U2Artifact):
    name: Literal["decision_report.md"]


class OccurrenceEntry(StrictModel):
    occurrence_id: UUID4String
    policy_revision: PositiveInteger
    scope_version: PositiveInteger
    slot_at: UtcTimestamp
    trigger: Trigger
    disposition: Disposition
    reason: StrictStr | None
    run_id: UUID4String | None
    work_state: WorkState | None
    report: OccurrenceReport | None
    notice: NoticeView | None


class OccurrenceView(StrictModel):
    responsibility_id: UUID4String
    scope_version: PositiveInteger
    control_version: PositiveInteger
    read_only: StrictBool
    observed_at: UtcTimestamp
    due_slot: UtcTimestamp | None
    policy: PolicyView | None
    occurrences: tuple[OccurrenceEntry, ...]
    fake_targets: tuple[FakeTarget, ...]
