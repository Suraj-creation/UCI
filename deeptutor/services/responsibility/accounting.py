"""Pure whole-parent accounting decisions. No auth, clocks, IDs, storage or sockets.

The ledger supplies current aggregates inside its one write transaction and
applies these decisions; the owner supplies the payer resolution. Every amount
is an exact integer and nothing here refunds, clips or invents consumption.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from types import MappingProxyType
from typing import Any, Collection, Mapping, Sequence

from pydantic import TypeAdapter, ValidationError

from .accounting_models import PAYER_ID_PATTERN, PayerResolution
from .handoff_models import ATTEMPT_STATUS_BY_BASIS, MAX_EXACT_AMOUNT
from .models import Fingerprint, UUID4String

__all__ = [
    "CLAIM_REFUSALS",
    "EVIDENCE",
    "UNITS",
    "AccountingFileInvalid",
    "AccountingTerms",
    "Admit",
    "AttemptTerms",
    "ParentTerms",
    "ParentUsage",
    "PayerTerms",
    "PayerUsage",
    "Refuse",
    "Unit",
    "decide_claim",
    "evidence_for",
    "forward_capacity",
    "payer_refusal",
    "report_kind",
    "settle_leg",
    "validate_terms",
    "waiting_constraint",
    "waiting_reasons",
    "within_range",
]

PROFILE = "evaluation-v1-accounting"


@dataclass(frozen=True, slots=True)
class Unit:
    name: str
    observation: str  # owner_observed (exact at every closure) or worker_reported
    charges_parent: bool
    charges_payer: bool


UNITS = MappingProxyType(
    {
        unit.name: unit
        for unit in (
            Unit("attempts", "owner_observed", True, False),
            Unit("checkpoint_bytes", "owner_observed", True, False),
            Unit("fixture_units", "worker_reported", True, True),
            Unit("open_attempts", "owner_observed", False, True),
        )
    }
)
EVIDENCE = ("worker_closed", "owner_closed")
_OWNER_CLOSED = frozenset(
    {"lease_expired_fenced", "account_access_lost", "owner_control", "owner_restart"}
)


# Accounting file: validated operator inputs (design 4.2)


@dataclass(frozen=True, slots=True)
class ParentTerms:
    attempts: int
    checkpoint_bytes: int
    fixture_units: int
    fixture_units_recovery_reserve: int


@dataclass(frozen=True, slots=True)
class AttemptTerms:
    attempts: int
    checkpoint_bytes: int
    fixture_units: int


@dataclass(frozen=True, slots=True)
class PayerTerms:
    payer_id: str
    member_account_ids: tuple[str, ...]
    open_attempts_ceiling: int
    fixture_units_ceiling: int


@dataclass(frozen=True, slots=True)
class AccountingTerms:
    profile: str
    store_id: str
    instance_id: str
    registration_digest: str
    parent: ParentTerms
    attempt: AttemptTerms
    payers: tuple[PayerTerms, ...]

    def payer(self, payer_id: str) -> PayerTerms:
        for payer in self.payers:
            if payer.payer_id == payer_id:
                return payer
        raise ValueError("unknown payer")


class AccountingFileInvalid(ValueError):
    """The file is refused; `reason` names the rule (the start refusal is invalid_accounting_file)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _closed(value: Any, keys: set[str]) -> dict:
    if not isinstance(value, dict) or set(value) != keys:
        raise AccountingFileInvalid("shape")
    return value


def _well_formed(adapter: TypeAdapter, value: Any) -> str:
    try:
        return adapter.validate_python(value)
    except ValidationError:
        raise AccountingFileInvalid("shape") from None


def validate_terms(
    data: Any,
    registration_limits: Mapping[str, int],
    allowed_accounts: Collection[str],
) -> AccountingTerms:
    """Return the terms of a parsed accounting file or raise AccountingFileInvalid.

    `registration_limits` supplies `checkpoints_per_attempt`, `checkpoint_bytes` and
    `proposal_bytes` of the bound handoff registration (rule 3); `allowed_accounts` is
    the marker's allowlist (rule 7). Equality of the store, instance and registration
    digest with the pinned ones is the caller's check.
    """
    data = _closed(
        data,
        {
            "profile",
            "store_id",
            "instance_id",
            "registration_digest",
            "parent",
            "attempt",
            "payers",
        },
    )
    parent = _closed(
        data["parent"],
        {"attempts", "checkpoint_bytes", "fixture_units", "fixture_units_recovery_reserve"},
    )
    attempt = _closed(data["attempt"], {"attempts", "checkpoint_bytes", "fixture_units"})
    if data["profile"] != PROFILE or not isinstance(data["payers"], list):
        raise AccountingFileInvalid("shape")
    store_id = _well_formed(TypeAdapter(UUID4String), data["store_id"])
    instance_id = _well_formed(TypeAdapter(UUID4String), data["instance_id"])
    digest = _well_formed(TypeAdapter(Fingerprint), data["registration_digest"])
    payers = []
    for item in data["payers"]:
        item = _closed(item, {"payer_id", "member_account_ids", "ceilings"})
        ceilings = _closed(item["ceilings"], {"open_attempts", "fixture_units"})
        members = item["member_account_ids"]
        if (
            not isinstance(item["payer_id"], str)
            or not re.fullmatch(PAYER_ID_PATTERN, item["payer_id"])
            or not isinstance(members, list)
            or not all(isinstance(member, str) for member in members)
        ):
            raise AccountingFileInvalid("shape")
        payers.append(
            PayerTerms(
                item["payer_id"],
                tuple(members),
                ceilings["open_attempts"],
                ceilings["fixture_units"],
            )
        )
    if len({payer.payer_id for payer in payers}) != len(payers):
        raise AccountingFileInvalid("shape")

    # Rule 1: integers in 1..2^53-1 (so True, 4.0 and "4" are refused), keeping every amount exact in the browser.
    numbers = [
        *parent.values(),
        *attempt.values(),
        *(n for p in payers for n in (p.open_attempts_ceiling, p.fixture_units_ceiling)),
    ]
    if any(type(number) is not int or not 1 <= number <= MAX_EXACT_AMOUNT for number in numbers):
        raise AccountingFileInvalid("number_out_of_range")
    parent_terms, attempt_terms = ParentTerms(**parent), AttemptTerms(**attempt)
    forward = parent_terms.fixture_units - parent_terms.fixture_units_recovery_reserve
    count = registration_limits["checkpoints_per_attempt"]
    each, proposal = registration_limits["checkpoint_bytes"], registration_limits["proposal_bytes"]
    if attempt_terms.attempts != 1:  # rule 2
        raise AccountingFileInvalid("attempt_attempts_not_one")
    # Rule 3: a reservation below what the operational limits permit is not a worst case.
    if attempt_terms.checkpoint_bytes < max(count * each, (count - 1) * each + proposal):
        raise AccountingFileInvalid("attempt_bytes_below_worst_case")
    if parent_terms.fixture_units_recovery_reserve >= parent_terms.fixture_units:  # rule 4
        raise AccountingFileInvalid("recovery_reserve_not_below_allowance")
    if (  # rule 5: one worst-case attempt must fit the parent's forward capacity
        attempt_terms.attempts > parent_terms.attempts
        or attempt_terms.checkpoint_bytes > parent_terms.checkpoint_bytes
        or attempt_terms.fixture_units > forward
    ):
        raise AccountingFileInvalid("attempt_exceeds_parent")
    if any(
        forward > payer.fixture_units_ceiling for payer in payers
    ):  # rule 6 (open_attempts >= 1 is rule 1)
        raise AccountingFileInvalid("payer_ceiling_below_parent_forward_capacity")
    for (
        payer
    ) in payers:  # rule 7; an account in two payers is allowed and claims refuse it as ambiguous
        members = payer.member_account_ids
        if (
            not members
            or len(set(members)) != len(members)
            or any(member not in allowed_accounts for member in members)
        ):
            raise AccountingFileInvalid("payer_members_invalid")
    return AccountingTerms(
        PROFILE, store_id, instance_id, digest, parent_terms, attempt_terms, tuple(payers)
    )


# Claim decision (design 5.1)


@dataclass(frozen=True, slots=True)
class ParentUsage:
    """Aggregates of one parent_allowances row; `reserved` is the exposure of open attempts."""

    attempts_settled: int = 0
    attempts_reserved: int = 0
    checkpoint_bytes_settled: int = 0
    checkpoint_bytes_reserved: int = 0
    fixture_units_settled: int = 0
    fixture_units_reserved: int = 0
    fixture_units_unknown: int = 0
    overrun_count: int = 0


@dataclass(frozen=True, slots=True)
class PayerUsage:
    """Aggregates of one accounting_payers row; ceilings come from the validated terms."""

    payer_id: str
    open_attempts_in_use: int = 0
    fixture_units_settled: int = 0
    fixture_units_reserved: int = 0
    fixture_units_unknown: int = 0
    overrun_count: int = 0


@dataclass(frozen=True, slots=True)
class Admit:
    reserved: Mapping[str, int]  # the worst case held per unit, in UNITS order


@dataclass(frozen=True, slots=True)
class Refuse:
    reason: str


# Fixed order of the legs (DESIGN DECISION 5); a held-unknown reason is used when the claim would fit without it.
CLAIM_REFUSALS = (
    "parent_overrun_recorded",
    "parent_attempts_exhausted",
    "parent_checkpoint_bytes_exhausted",
    "parent_fixture_units_exhausted",
    "parent_fixture_units_held_unknown",
    "payer_open_attempts_in_use",
    "payer_fixture_units_exhausted",
    "payer_fixture_units_held_unknown",
)
_WAITING_BY_REFUSAL = {
    "parent_overrun_recorded": "overrun_recorded",
    "parent_attempts_exhausted": "attempts_used_up",
    "parent_checkpoint_bytes_exhausted": "saved_progress_space_used_up",
    "parent_fixture_units_exhausted": "test_units_used_up",
    "parent_fixture_units_held_unknown": "test_units_uncertain",
    "payer_open_attempts_in_use": "shared_capacity_in_use",
    "payer_fixture_units_exhausted": "shared_capacity_in_use",
    "payer_fixture_units_held_unknown": "shared_capacity_in_use",
    "payer_unresolved": "no_payer",
    "payer_ambiguous": "more_than_one_payer",
}
_PAYER_REFUSAL = {"none": "payer_unresolved", "ambiguous": "payer_ambiguous"}


def payer_refusal(resolution: PayerResolution) -> str | None:
    """Receipt reason of a claim whose account has no payer or two (None: one payer)."""
    return _PAYER_REFUSAL.get(resolution.status)


def _fixture_refusal(
    settled: int,
    reserved: int,
    unknown: int,
    wanted: int,
    capacity: int,
    exhausted: str,
    held_unknown: str,
):
    if settled + reserved + unknown + wanted <= capacity:
        return None
    return held_unknown if settled + reserved + wanted <= capacity else exhausted


def _refusals(terms: AccountingTerms, parent: ParentUsage, payer: PayerUsage | None):
    """Every leg that refuses one more worst-case attempt, in the fixed order."""
    allowance, attempt = terms.parent, terms.attempt
    if parent.overrun_count > 0:
        yield "parent_overrun_recorded"
    if parent.attempts_settled + parent.attempts_reserved + attempt.attempts > allowance.attempts:
        yield "parent_attempts_exhausted"
    if (
        parent.checkpoint_bytes_settled
        + parent.checkpoint_bytes_reserved
        + attempt.checkpoint_bytes
        > allowance.checkpoint_bytes
    ):
        yield "parent_checkpoint_bytes_exhausted"
    # The protected recovery reserve is outside the forward capacity: no claim can reserve it.
    reason = _fixture_refusal(
        parent.fixture_units_settled,
        parent.fixture_units_reserved,
        parent.fixture_units_unknown,
        attempt.fixture_units,
        allowance.fixture_units - allowance.fixture_units_recovery_reserve,
        "parent_fixture_units_exhausted",
        "parent_fixture_units_held_unknown",
    )
    if reason:
        yield reason
    if payer is None:
        return
    ceilings = terms.payer(payer.payer_id)
    if payer.open_attempts_in_use + 1 > ceilings.open_attempts_ceiling:
        yield "payer_open_attempts_in_use"
    reason = _fixture_refusal(
        payer.fixture_units_settled,
        payer.fixture_units_reserved,
        payer.fixture_units_unknown,
        attempt.fixture_units,
        ceilings.fixture_units_ceiling,
        "payer_fixture_units_exhausted",
        "payer_fixture_units_held_unknown",
    )
    if reason:
        yield reason


def decide_claim(terms: AccountingTerms, parent: ParentUsage, payer: PayerUsage) -> Admit | Refuse:
    """Admit one worst-case attempt or name the first failing leg (payer already resolved to one)."""
    for reason in _refusals(terms, parent, payer):
        return Refuse(reason)
    attempt = terms.attempt
    return Admit(
        MappingProxyType(
            {
                "attempts": attempt.attempts,
                "checkpoint_bytes": attempt.checkpoint_bytes,
                "fixture_units": attempt.fixture_units,
                "open_attempts": 1,
            }
        )
    )


def forward_capacity(terms: AccountingTerms, parent: ParentUsage) -> dict[str, int]:
    """What the parent can still reserve for new work per unit (floor 0, recovery reserve excluded)."""
    allowance = terms.parent
    return {
        "attempts": max(0, allowance.attempts - parent.attempts_settled - parent.attempts_reserved),
        "checkpoint_bytes": max(
            0,
            allowance.checkpoint_bytes
            - parent.checkpoint_bytes_settled
            - parent.checkpoint_bytes_reserved,
        ),
        "fixture_units": max(
            0,
            allowance.fixture_units
            - allowance.fixture_units_recovery_reserve
            - parent.fixture_units_settled
            - parent.fixture_units_reserved
            - parent.fixture_units_unknown,
        ),
    }


def waiting_reasons(
    terms: AccountingTerms,
    parent: ParentUsage,
    resolution: PayerResolution,
    payer: PayerUsage | None,
) -> tuple[str, ...]:
    """Every accounting reason new work waits, from the same leg checks as decide_claim.

    Payer legs collapse to `shared_capacity_in_use`. The caller decides whether the
    parent is eligible for work at all; this only explains accounting.
    """
    refusal = payer_refusal(resolution)
    if refusal is None and (payer is None or payer.payer_id != resolution.payer_id):
        raise ValueError("the payer usage is not the resolved payer's")
    reasons = [
        *_refusals(terms, parent, None if refusal else payer),
        *([refusal] if refusal else []),
    ]
    return tuple(dict.fromkeys(_WAITING_BY_REFUSAL[reason] for reason in reasons))


def waiting_constraint(reasons: Sequence[str]) -> str | None:
    """Name the parent's allowance, accounting setup, or the shared capacity boundary."""
    if not reasons:
        return None
    parent_reasons = {
        _WAITING_BY_REFUSAL[reason] for reason in CLAIM_REFUSALS if reason.startswith("parent_")
    }
    if parent_reasons.intersection(reasons):
        return "own_allowance"
    return "setup" if set(reasons) <= {"no_payer", "more_than_one_payer"} else "shared"


# Settlement and reports (design 5.2 to 5.4)


def evidence_for(basis: str | None) -> str:
    """Who ended an attempt: `worker_closed` (the worker's last report is final) or `owner_closed`."""
    if basis not in ATTEMPT_STATUS_BY_BASIS:
        raise ValueError("unknown close basis")
    return "owner_closed" if basis in _OWNER_CLOSED else "worker_closed"


def settle_leg(unit: str, reserved: int, consumed: int, evidence: str) -> tuple[int, int, int]:
    """Return (settled, held_unknown, released) for one leg at closure.

    The settled amount is what was consumed. The remainder of the larger of the
    reservation and the consumption is released, except a worker-reported unit that
    the owner closed without the worker: that remainder is held as unknown, never
    refunded without evidence.
    """
    if unit not in UNITS or evidence not in EVIDENCE:
        raise ValueError("unknown unit or evidence")
    if any(type(amount) is not int or amount < 0 for amount in (reserved, consumed)):
        raise ValueError("amounts are non-negative integers")
    remainder = max(reserved, consumed) - consumed
    if UNITS[unit].observation == "worker_reported" and evidence == "owner_closed":
        return consumed, remainder, 0
    return consumed, 0, remainder


def report_kind(reserved: int, consumed: int, reported: int) -> str:
    """Classify a cumulative report on an open attempt; an overrun is recorded, never clipped."""
    if reported < consumed:
        return "regressed"
    return "overrun" if reported > reserved else "within"


def within_range(aggregates: Sequence[int], deltas: Sequence[int], limit: int) -> bool:
    """True when every aggregate stays at or below `limit` after its delta (checked before any write)."""
    return all(
        aggregate + delta <= limit for aggregate, delta in zip(aggregates, deltas, strict=True)
    )
