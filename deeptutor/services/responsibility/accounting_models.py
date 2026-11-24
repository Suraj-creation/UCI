"""Versioned whole-parent accounting values. This module owns no storage or authority.

The accounting view is read-only and scoped like the handoff view: it names no
payer, no other responsibility and no other account. PayerResolution is a
server-only value the owner builds from the pinned accounting file; it is never
accepted from a body.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import StringConstraints, model_validator

from .handoff_models import ExactTrue, HandoffParentCut
from .models import (
    PROTOCOL_VERSION,
    NonnegativeInteger,
    PositiveInteger,
    StrictModel,
    UtcTimestamp,
    UUID4String,
)

PAYER_ID_PATTERN = r"^p_[a-z0-9-]{1,32}$"
PayerID = Annotated[str, StringConstraints(strict=True, pattern=PAYER_ID_PATTERN)]

# The three units charged to a parent, in display order.
VIEW_UNITS = ("attempts", "checkpoint_bytes", "fixture_units")
ViewUnit = Literal["attempts", "checkpoint_bytes", "fixture_units"]
WaitingReason = Literal[
    "attempts_used_up",
    "saved_progress_space_used_up",
    "test_units_used_up",
    "test_units_uncertain",
    "overrun_recorded",
    "shared_capacity_in_use",
    "no_payer",
    "more_than_one_payer",
]
WaitingConstraint = Literal["own_allowance", "shared", "setup"]
AttemptState = Literal["open", "settled"]
AttemptOutcome = Literal[
    "in_progress",
    "reported",
    "stopped_without_full_report",
    "reported_later",
    "reported_more_than_set_aside",
]


class PayerResolution(StrictModel):
    """Server-only: who pays for a parent's account (one payer, none, or more than one)."""

    status: Literal["payer", "none", "ambiguous"]
    payer_id: PayerID | None

    @model_validator(mode="after")
    def id_only_for_one_payer(self):
        if (self.status == "payer") != (self.payer_id is not None):
            raise ValueError("only a resolved payer has an id")
        return self


class AccountingUnitView(StrictModel):
    unit: ViewUnit
    measured_by: Literal["owner", "work_report"]
    allowance: PositiveInteger
    used: NonnegativeInteger
    in_use_now: NonnegativeInteger
    uncertain: NonnegativeInteger
    set_aside_for_recovery: NonnegativeInteger
    remaining: NonnegativeInteger
    overrun: NonnegativeInteger  # amount recorded above what was set aside, summed over attempts

    @model_validator(mode="after")
    def unit_facts(self):
        if (self.unit == "fixture_units") != (self.measured_by == "work_report"):
            raise ValueError("only fixture units are measured by the work's own report")
        if self.unit != "fixture_units" and (self.set_aside_for_recovery or self.uncertain):
            raise ValueError("only fixture units are set aside or uncertain")
        return self


class AccountingAttemptUnit(StrictModel):
    unit: ViewUnit
    reserved: NonnegativeInteger
    consumed: NonnegativeInteger
    settled: NonnegativeInteger
    uncertain: NonnegativeInteger
    released: NonnegativeInteger
    overrun: NonnegativeInteger  # max(0, consumed - reserved)


class AccountingAttempt(StrictModel):
    scope_version: PositiveInteger
    attempt_no: PositiveInteger
    state: AttemptState
    outcome: AttemptOutcome
    units: tuple[AccountingAttemptUnit, ...]

    @model_validator(mode="after")
    def units_in_order(self):
        if tuple(item.unit for item in self.units) != VIEW_UNITS:
            raise ValueError("an attempt reports exactly the three parent units, in order")
        if (self.state == "open") != (self.outcome == "in_progress"):
            raise ValueError("only an open attempt is in progress")
        return self


class ResponsibilityAccountingView(StrictModel):
    protocol_version: Literal["1.0"] = PROTOCOL_VERSION
    responsibility_id: UUID4String
    observed_at: UtcTimestamp
    synthetic_exercise: ExactTrue
    parent: HandoffParentCut
    accounting_revision: PositiveInteger
    units: tuple[AccountingUnitView, ...]
    attempts: tuple[AccountingAttempt, ...]
    waiting: tuple[WaitingReason, ...]
    constraint: WaitingConstraint | None
    uncertain_resolution: Literal["original_work_report_only"] = "original_work_report_only"

    @model_validator(mode="after")
    def view_shape(self):
        if tuple(item.unit for item in self.units) != VIEW_UNITS:
            raise ValueError("the view reports exactly the three parent units, in order")
        if (self.constraint is None) != (not self.waiting):
            raise ValueError("a constraint is named exactly when something is waiting")
        return self
