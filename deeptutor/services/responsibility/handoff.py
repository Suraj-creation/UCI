"""Pure planner-handoff decisions. No auth, clocks, IDs, storage or sockets.

The ledger supplies current facts inside its one write transaction and applies
these decisions; receipt lookup stays a ledger responsibility. Nothing here
moves the parent, adopts a plan or describes an unmediated assignment kind.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from types import MappingProxyType
from typing import Any

from pydantic import ValidationError

from .handoff_models import (
    ATTEMPT_PAIRS,
    ATTEMPT_STATUS_BY_BASIS,
    SyntheticPlan,
    WorkerCommandEnvelope,
)

__all__ = [
    "ATTEMPT_PAIRS",
    "KINDS",
    "AssignmentKind",
    "ProposalRejected",
    "U2_PLAN_LIMITS",
    "U2_TRACKS",
    "assignment_after_control",
    "canonical_json",
    "close",
    "payload_digest",
    "scope_digest",
    "validate_plan",
    "worker_command_fingerprint",
]


@dataclass(frozen=True, slots=True)
class AssignmentKind:
    name: str
    owner_mediated: bool

    def __post_init__(self):
        # S2-D3 C: lease age alone may replace an attempt only because the owner
        # mediates every effect of the kind. An unmediated kind is unrepresentable.
        if self.owner_mediated is not True:
            raise ValueError("only owner-mediated assignment kinds exist in this slice")


KINDS = MappingProxyType({"synthetic_plan": AssignmentKind("synthetic_plan", owner_mediated=True)})

# U2 author-proposed fixture values carried as data, not policy.
U2_PLAN_LIMITS = MappingProxyType(
    {
        "author_proposed_not_policy": True,
        "total_invocations": 60,
        "tokens": 60000,
        "active_execution_minutes": 30,
        "retained_artifact_bytes": 20971520,
        "completion_notifications_per_audience_and_version": 1,
    }
)
U2_TRACKS = (
    ("research-1", "research", 10),
    ("research-2", "research", 10),
    ("synthesis", "synthesis", None),
    ("challenge", "challenge", None),
)


class ProposalRejected(ValueError):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def payload_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def scope_digest(scope) -> str:
    """Digest of an accepted (or released) scope's content and version only."""
    return payload_digest(
        {
            "scope_version": scope.scope_version,
            "title": scope.title,
            "outcome": scope.outcome,
            "completion_criteria": list(scope.completion_criteria),
        }
    )


def worker_command_fingerprint(worker_id: str, envelope: WorkerCommandEnvelope) -> str:
    """Fingerprint for receipt conflict checks keyed by (worker_id, command_id).

    Excludes the command id (the key), the worker instance, owner incarnation,
    wire sequence and signature, so a retry under a new instance after an owner
    restart still finds its original. Payloads enter through their digest as
    computed here, beside the claimed one: a changed payload under the original
    claimed digest is a conflict, never a duplicate. A protocol 1.1 envelope also
    covers the reported fixture units (`v: 2`); 1.0 fingerprints are unchanged.
    """
    checked = WorkerCommandEnvelope.model_validate(envelope.model_dump(mode="json"))
    command = checked.command
    value = {
        "v": 1,
        "worker_id": worker_id,
        "operation": command.operation,
        "assignment_id": command.assignment_id,
        "attempt_no": getattr(command, "attempt_no", None),
        "fence": getattr(command, "fence", None),
        "seq": getattr(command, "seq", None),
        "digest": getattr(command, "digest", None),
    }
    if checked.protocol_version == "1.1":
        value["v"] = 2
        value["fixture_units"] = getattr(command, "fixture_units", None)
    if command.operation == "checkpoint":
        value["payload_digest"] = payload_digest(command.payload)
    elif command.operation == "propose_plan":
        value["payload_digest"] = payload_digest(command.plan.model_dump(mode="json"))
    return payload_digest(value)


def close(basis: str | None) -> str:
    """Attempt status for a closure with this basis (None: a passing proposal)."""
    if basis not in ATTEMPT_STATUS_BY_BASIS:
        raise ValueError("unknown close basis")
    return ATTEMPT_STATUS_BY_BASIS[basis]


def validate_plan(plan, scope_version: int, expected_scope_digest: str) -> SyntheticPlan:
    """Return the validated synthetic plan or raise ProposalRejected.

    Size and digest checks belong to the ledger, which knows the bytes received.
    """
    try:
        payload = plan.model_dump(mode="json") if isinstance(plan, SyntheticPlan) else plan
        value = SyntheticPlan.model_validate(payload)
    except ValidationError:
        raise ProposalRejected("proposal_shape_invalid") from None
    tracks = tuple(
        (track.track_id, track.role, track.fixture_limits.model_dump()) for track in value.tracks
    )
    expected_tracks = tuple(
        (
            track_id,
            role,
            {
                "author_proposed_not_policy": True,
                "replacements_max": 1,
                "delegation_depth_max": 1,
                "invocations_per_attempt": invocations,
            },
        )
        for track_id, role, invocations in U2_TRACKS
    )
    if (
        value.scope_version != scope_version
        or value.scope_digest != expected_scope_digest
        or value.fixture_limits.model_dump() != dict(U2_PLAN_LIMITS)
        or tracks != expected_tracks
    ):
        raise ProposalRejected("proposal_shape_invalid")
    return value


_FINAL_PARENT = {"pause": "paused", "resume": "waiting", "cancel": "cancelled"}


def assignment_after_control(
    status: str | None,
    blocked_reason: str | None,
    has_proposal: bool,
    control: str,
    final_parent_state: str,
) -> tuple[str, str | None]:
    """Assignment (status, blocked_reason) after an applied user control.

    `status=None` asks for the assignment created for the scope that an
    admission or revision accepts. The control's transaction has already closed
    any open attempt (`cancelled / owner_control`), so `active` behaves as
    `queued`. A recorded proposal is never planned again.
    """
    final = getattr(final_parent_state, "value", final_parent_state)
    if control not in {"admit", "pause", "resume", "cancel", "revise"}:
        raise ValueError("unknown control")
    if control in _FINAL_PARENT and final != _FINAL_PARENT[control]:
        raise ValueError("control and final parent state disagree")
    if status is None:
        if has_proposal or blocked_reason is not None or control not in {"admit", "revise"}:
            raise ValueError("only admission or revision creates an assignment")
        if final == "waiting":
            return ("queued", None)
        if final == "paused" and control == "revise":
            return ("blocked", "parent_not_eligible")
        raise ValueError("a new assignment needs a waiting or paused parent")
    if control == "admit":
        raise ValueError("admission never meets an existing assignment")
    if (status == "blocked") != (blocked_reason is not None):
        raise ValueError("only a blocked assignment has a blocked reason")
    if status == "awaiting_result_validation" and not has_proposal:
        raise ValueError("awaiting validation requires a recorded proposal")
    if has_proposal and status not in {"awaiting_result_validation", "cancelled"}:
        raise ValueError("a recorded proposal leaves the assignment awaiting validation")
    if status == "cancelled" or control in {"cancel", "revise"}:
        return ("cancelled", None)
    if status == "awaiting_result_validation" or blocked_reason == "attempt_limit_reached":
        return (status, blocked_reason)
    if control == "pause":
        return ("blocked", "parent_not_eligible")
    return ("queued", None)
