"""Pure responsibility decisions. No auth, clocks, IDs, storage or execution.

The owner/ledger validates current authority and finite profile limits, supplies
the current record from inside its transaction, then atomically commits all
edges, scope, intents, original disposition and one final change. Replay lookup
is a ledger responsibility; calling this function again is not a receipt lookup.
"""

from __future__ import annotations

import hashlib
import json

from .models import (
    MAX_INTEGER,
    AcceptedScope,
    Admit,
    Cancel,
    Command,
    CommandEnvelope,
    HistoryEdge,
    MutationPlan,
    Pause,
    ResponsibilityState,
    ResponsibilitySummary,
    Resume,
    Revise,
    ScopeAuthority,
    ScopeInput,
)

# Complete parent relation from the approved concept. This is a relation, not
# an execution API. No public command can request planning/running/closure.
PARENT_RELATION = {
    "proposed": frozenset({"accepted", "cancelled"}),
    "accepted": frozenset({"planning", "waiting", "paused", "cancelled"}),
    "planning": frozenset(
        {"running", "waiting", "paused", "cancelled", "completed", "partially_completed", "failed"}
    ),
    "running": frozenset(
        {"planning", "waiting", "paused", "cancelled", "completed", "partially_completed", "failed"}
    ),
    "waiting": frozenset(
        {"planning", "running", "paused", "cancelled", "completed", "partially_completed", "failed"}
    ),
    "paused": frozenset({"planning", "running", "waiting", "cancelled"}),
    "completed": frozenset(),
    "partially_completed": frozenset(),
    "failed": frozenset(),
    "cancelled": frozenset(),
}
REVISION_STATES = frozenset(
    {
        "accepted",
        "planning",
        "running",
        "waiting",
        "paused",
        "completed",
        "partially_completed",
        "failed",
        "cancelled",
    }
)


def is_permitted_edge(
    from_state: ResponsibilityState | str,
    to_state: ResponsibilityState | str,
    *,
    revision: bool = False,
    resume_authorized: bool = False,
    reopen_cancelled: bool = False,
) -> bool:
    """Check relation plus explicit revision/resume/reopening guard flags.

    This does not establish execution, completion-evidence or current auth
    authority. Those operations remain unavailable in this slice.
    """
    if from_state not in PARENT_RELATION or to_state not in PARENT_RELATION:
        return False
    if revision:
        if from_state == "paused":
            return to_state == "paused"
        if from_state == "cancelled" and not reopen_cancelled:
            return False
        return from_state in REVISION_STATES and to_state == "accepted"
    if from_state == "paused" and to_state != "cancelled" and not resume_authorized:
        return False
    return to_state in PARENT_RELATION[from_state]


def validate_scope(scope: ScopeInput) -> ScopeInput:
    """Normalize and validate only client scope fields (authority is separate)."""
    if not isinstance(scope, ScopeInput) or isinstance(scope, AcceptedScope):
        raise ValueError("expected a client ScopeInput without authority")
    return ScopeInput.model_validate(scope.model_dump())


def _digest(payload: dict) -> str:
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def command_fingerprint(envelope: CommandEnvelope) -> str:
    validated = CommandEnvelope.model_validate(envelope.model_dump(mode="json"))
    # Original wrapper ID and trusted UID binding are stored separately.
    return _digest(validated.command.model_dump(mode="json"))


def admission_fingerprint(scope: ScopeInput) -> str:
    return _digest(validate_scope(scope).model_dump(mode="json"))


def decide_transition(
    current: ResponsibilitySummary | None,
    current_scope: AcceptedScope | None,
    command: CommandEnvelope | Command,
    *,
    authority: ScopeAuthority | None = None,
) -> MutationPlan:
    """Return an immutable complete decision; do not perform any I/O.

    Admission alone consumes server-supplied authority. Revisions always retain
    the original profile identity/fingerprint/expiry. Version guards precede
    all semantic decisions. Same-ID replay belongs to original stored results.
    """
    operation = command.command if isinstance(command, CommandEnvelope) else command

    def reject(reason: str) -> MutationPlan:
        return MutationPlan(
            outcome="rejected",
            reason=reason,
            state=current.state if current else None,
            blocker=current.blocker if current else None,
            record_version=current.record_version if current else 0,
            scope_version=current.scope_version if current else 0,
            control_version=current.control_version if current else 0,
        )

    if isinstance(operation, Admit):
        if current is not None or current_scope is not None:
            return reject("admission_already_exists")
        if authority is None:
            raise ValueError("server scope authority is required for admission")
        new_scope = AcceptedScope(
            **validate_scope(operation.scope).model_dump(),
            **authority.model_dump(),
            scope_version=1,
        )
        return MutationPlan(
            outcome="applied",
            reason="tracking_accepted_execution_unavailable",
            state="waiting",
            blocker="execution_unavailable",
            record_version=2,
            scope_version=1,
            control_version=1,
            new_scope=new_scope,
            edges=(
                HistoryEdge(
                    from_state="proposed",
                    to_state="accepted",
                    scope_version=1,
                    record_version=1,
                    control_version=1,
                    reason="tracking_accepted",
                ),
                HistoryEdge(
                    from_state="accepted",
                    to_state="waiting",
                    scope_version=1,
                    record_version=2,
                    control_version=1,
                    reason="execution_unavailable",
                ),
            ),
            planning_intent="blocked",
            projection_intent="pending",
        )
    if current is None:
        return reject("unknown_responsibility")
    if current_scope is None or current_scope.scope_version != current.scope_version:
        raise ValueError("current accepted scope does not match the record")
    if not isinstance(operation, (Pause, Resume, Cancel, Revise)):
        raise ValueError("unsupported command type")
    if operation.responsibility_id != current.responsibility_id:
        return reject("unknown_responsibility")
    if (
        operation.expected_record_version,
        operation.expected_scope_version,
        operation.expected_control_version,
    ) != (
        current.record_version,
        current.scope_version,
        current.control_version,
    ):
        return reject("version_conflict")

    state = current.state
    new_scope = None
    resume = False
    revision = isinstance(operation, Revise)
    if isinstance(operation, Pause):
        if state not in {"accepted", "planning", "running", "waiting"}:
            return reject("invalid_transition")
        changes = [(state, "paused", "paused")]
    elif isinstance(operation, Resume):
        if state != "paused":
            return reject("invalid_transition")
        changes = [(state, "waiting", "resumed")]
        resume = True
    elif isinstance(operation, Cancel):
        if not is_permitted_edge(state, "cancelled"):
            return reject("invalid_transition")
        changes = [(state, "cancelled", "cancelled")]
    else:
        # Running/planning records require later execution-aware revision
        # handling; this tracking slice refuses them rather than reviving work.
        if state not in {
            "accepted",
            "waiting",
            "paused",
            "cancelled",
            "completed",
            "partially_completed",
            "failed",
        }:
            return reject("invalid_transition")
        if state == "cancelled" and not operation.reopen_cancelled:
            return reject("reopening_required")
        if state == "paused":
            changes = [(state, "paused", "scope_revised")]
            if operation.resume_after_revision:
                changes.append(("paused", "waiting", "resumed"))
                resume = True
        else:
            changes = [
                (state, "accepted", "scope_reopened" if state == "cancelled" else "scope_revised"),
                ("accepted", "waiting", "execution_unavailable"),
            ]

    count = len(changes)
    if (
        current.record_version > MAX_INTEGER - count
        or current.control_version > MAX_INTEGER - count
        or (revision and current.scope_version == MAX_INTEGER)
    ):
        return reject("version_exhausted")
    scope_version = current.scope_version + int(revision)
    if revision:
        binding = {key: getattr(current_scope, key) for key in ScopeAuthority.model_fields}
        new_scope = AcceptedScope(
            **validate_scope(operation.scope).model_dump(), **binding, scope_version=scope_version
        )
    edges = tuple(
        HistoryEdge(
            from_state=source,
            to_state=target,
            reason=reason,
            scope_version=scope_version,
            record_version=current.record_version + index,
            control_version=current.control_version + index,
        )
        for index, (source, target, reason) in enumerate(changes, start=1)
    )
    final_state = edges[-1].to_state
    if final_state == "waiting":
        blocker = "execution_unavailable"
        planning, projection, delivery = "blocked", "pending", "unchanged"
    elif final_state == "cancelled":
        blocker = None
        planning, projection, delivery = "withdrawn", "withdrawn", "withdrawn"
    else:
        blocker = None
        planning, projection, delivery = "withdrawn", "pending", "unchanged"
    return MutationPlan(
        outcome="applied",
        reason=edges[-1].reason,
        state=final_state,
        blocker=blocker,
        record_version=edges[-1].record_version,
        scope_version=scope_version,
        control_version=edges[-1].control_version,
        new_scope=new_scope,
        edges=edges,
        planning_intent=planning,
        projection_intent=projection,
        delivery_intent=delivery,
        invalidate_authority=True,
        resume_authorized=resume,
    )
