"""Pure handoff values and decisions: no owner, ledger, SQLite, sockets or clocks."""

import hashlib
from importlib import import_module
import inspect
import json
from pathlib import Path

from pydantic import ValidationError
import pytest

PARENT = "10000000-0000-4000-8000-000000000001"
COMMAND = "20000000-0000-4000-8000-000000000002"
ASSIGNMENT = "50000000-0000-4000-8000-000000000005"
OTHER_ASSIGNMENT = "50000000-0000-4000-8000-000000000006"
INSTANCE = "40000000-0000-4000-8000-000000000004"
INCARNATION = "60000000-0000-4000-8000-000000000006"
STAMP = "2026-11-15T00:00:00Z"
DIGEST = "d" * 64


def hm():
    return import_module("deeptutor.services.responsibility.handoff_models")


def handoff():
    return import_module("deeptutor.services.responsibility.handoff")


def leases():
    return import_module("deeptutor.services.responsibility.leases")


def accepted_scope(**overrides):
    return import_module("deeptutor.services.responsibility.models").AcceptedScope(
        **{
            "title": "Aven 学习",
            "outcome": "Understand invariants",
            "completion_criteria": ["First criterion", "Second criterion"],
            "execution_policy": "tracking_only",
            "instance_id": INSTANCE,
            "evaluation_profile_id": "evaluation-v1",
            "evaluation_profile_fingerprint": "a" * 64,
            "evaluation_expires_at": STAMP,
            "scope_version": 1,
            **overrides,
        }
    )


def track_limits(research):
    return {
        "author_proposed_not_policy": True,
        "replacements_max": 1,
        "delegation_depth_max": 1,
        "invocations_per_attempt": 10 if research else None,
    }


def plan_payload(scope_digest_value=None, **overrides):
    tracks = [
        ("research-1", "research"),
        ("research-2", "research"),
        ("synthesis", "synthesis"),
        ("challenge", "challenge"),
    ]
    return {
        "plan_version": 1,
        "planner": "synthetic-deterministic-v1",
        "scope_version": 1,
        "scope_digest": scope_digest_value or handoff().scope_digest(accepted_scope()),
        "not_adopted": True,
        "fixture_limits": {
            "author_proposed_not_policy": True,
            "total_invocations": 60,
            "tokens": 60000,
            "active_execution_minutes": 30,
            "retained_artifact_bytes": 20971520,
            "completion_notifications_per_audience_and_version": 1,
        },
        "tracks": [
            {
                "track_id": track_id,
                "role": role,
                "objective": f"Objective for {track_id}",
                "expected_evidence": ["First criterion"],
                "fixture_limits": track_limits(role == "research"),
            }
            for track_id, role in tracks
        ],
        **overrides,
    }


def envelope(operation="checkpoint", command_id=COMMAND, **overrides):
    command = {"operation": operation, "assignment_id": ASSIGNMENT}
    if operation in {"checkpoint", "propose_plan", "release"}:
        command.update({"attempt_no": 1, "fence": 1})
    if operation == "checkpoint":
        command.update(
            {"seq": 1, "payload": {"step": 1}, "digest": handoff().payload_digest({"step": 1})}
        )
    if operation == "propose_plan":
        plan = plan_payload()
        command.update({"seq": 4, "plan": plan, "digest": handoff().payload_digest(plan)})
    command.update(overrides)
    return hm().WorkerCommandEnvelope(
        protocol_version="1.0", command_id=command_id, command=command
    )


# Models


@pytest.mark.parametrize(
    "payload",
    [
        {
            "protocol_version": "1.0",
            "command_id": COMMAND,
            "command": {"operation": "claim", "assignment_id": ASSIGNMENT},
            "extra": 1,
        },
        {
            "protocol_version": "1.0",
            "command_id": COMMAND,
            "command": {"operation": "claim", "assignment_id": ASSIGNMENT, "fence": 1},
        },
        {
            "protocol_version": "1.0",
            "command_id": "abcdef00-0000-4000-8000-000000000002".upper(),
            "command": {"operation": "claim", "assignment_id": ASSIGNMENT},
        },
        {
            "protocol_version": "1.0",
            "command_id": "20000000-0000-1000-8000-000000000002",
            "command": {"operation": "claim", "assignment_id": ASSIGNMENT},
        },
        {
            "protocol_version": "1.0",
            "command_id": COMMAND,
            "command": {"operation": "claim", "assignment_id": "a"},
        },
        {
            "protocol_version": "2.0",
            "command_id": COMMAND,
            "command": {"operation": "claim", "assignment_id": ASSIGNMENT},
        },
        {
            "protocol_version": "1.0",
            "command_id": COMMAND,
            "command": {"operation": "renew", "assignment_id": ASSIGNMENT},
        },
        {
            "protocol_version": "1.0",
            "command_id": COMMAND,
            "command": {
                "operation": "checkpoint",
                "assignment_id": ASSIGNMENT,
                "attempt_no": 1,
                "fence": 1,
                "seq": 1,
                "payload": {"x": float("nan")},
                "digest": DIGEST,
            },
        },
        {
            "protocol_version": "1.0",
            "command_id": COMMAND,
            "command": {
                "operation": "checkpoint",
                "assignment_id": ASSIGNMENT,
                "attempt_no": 1.0,
                "fence": 1,
                "seq": 1,
                "payload": {},
                "digest": DIGEST,
            },
        },
        {
            "protocol_version": "1.0",
            "command_id": COMMAND,
            "command": {
                "operation": "release",
                "assignment_id": ASSIGNMENT,
                "attempt_no": True,
                "fence": 1,
            },
        },
    ],
)
def test_handoff_models_reject_extra_fields_nonfinite_and_non_uuid4_command_ids(payload):
    with pytest.raises(ValidationError):
        hm().WorkerCommandEnvelope.model_validate(payload)


def test_handoff_models_accept_each_receipt_operation_and_are_frozen():
    for operation in ("claim", "checkpoint", "propose_plan", "release"):
        value = envelope(operation)
        assert value.command.operation == operation
    with pytest.raises(ValidationError):
        value.command_id = OTHER_ASSIGNMENT
    with pytest.raises(ValidationError):
        hm().RenewRequest(
            protocol_version="1.0", assignment_id=ASSIGNMENT, attempt_no=1, fence=1, extra=1
        )
    with pytest.raises(ValidationError):
        hm().DiscoverResult(protocol_version="1.0", handles=["not-a-uuid"])
    with pytest.raises(ValidationError):
        hm().ChallengeResult(protocol_version="1.0", challenge="A" * 64)
    with pytest.raises(ValidationError):
        hm().WorkerTransportError(
            protocol_version="1.0", error={"code": "x", "message": "m", "outcome": "applied"}
        )


def test_worker_identity_values_are_server_only_and_bounded():
    proof = hm().WorkerProof(
        worker_id="w_one", instance_id=INSTANCE, owner_incarnation=INCARNATION, sequence=0
    )
    assert proof.sequence == 0
    for bad in ("one", "w_", "w_UPPER", "w_" + "a" * 33):
        with pytest.raises(ValidationError):
            hm().WorkerProof(
                worker_id=bad, instance_id=INSTANCE, owner_incarnation=INCARNATION, sequence=0
            )
    checked = hm().CheckedWorker(
        worker_id="w_one",
        instance_id=INSTANCE,
        owner_incarnation=INCARNATION,
        store_instance_id=PARENT,
        evaluation_profile_fingerprint="a" * 64,
        registration_digest="b" * 64,
    )
    assert checked.registration_digest == "b" * 64


def test_view_literals_are_exact_not_coerced():
    attempt = {
        "attempt_no": 1,
        "worker_id": "w_one",
        "status": "open",
        "close_basis": None,
        "effect_certainty": "not_dispatched",
        "fence": 1,
        "opened_at": STAMP,
        "closed_at": None,
        "usage": {
            "commands": 1,
            "renewals": 0,
            "discovery_calls": 1,
            "checkpoints": 0,
            "checkpoint_bytes": 0,
        },
        "checkpoints": [],
    }
    assert hm().HandoffAttempt(**attempt).status == "open"
    for changes in (
        {"status": "open", "close_basis": "owner_control"},
        {"status": "succeeded", "close_basis": "owner_control", "closed_at": STAMP},
        {"status": "interrupted", "close_basis": None, "closed_at": STAMP},
        {"status": "open", "closed_at": STAMP},
        {"effect_certainty": "dispatched"},
    ):
        with pytest.raises(ValidationError):
            hm().HandoffAttempt(**{**attempt, **changes})
    plan = plan_payload()
    proposal = {
        "attempt_no": 1,
        "seq": 4,
        "digest": DIGEST,
        "recorded_at": STAMP,
        "adopted": False,
        "plan": plan,
    }
    assert hm().HandoffProposal(**proposal).adopted is False
    with pytest.raises(ValidationError):
        hm().HandoffProposal(**{**proposal, "adopted": 0})
    with pytest.raises(ValidationError):
        hm().SyntheticPlan(**{**plan, "not_adopted": 1})
    with pytest.raises(ValidationError):
        hm().SyntheticPlan(**{**plan, "plan_version": True})


def test_assignment_status_and_blocked_reason_are_paired():
    base = {
        "assignment_id": ASSIGNMENT,
        "scope_version": 1,
        "kind": "synthetic_plan",
        "status": "queued",
        "blocked_reason": None,
        "attempt_count": 0,
        "attempt_limit": 3,
        "fence_version": 0,
        "handoff_version": 1,
        "ownership": "absent",
        "holder_worker_id": None,
        "last_contact_at": None,
        "last_checkpoint_at": None,
        "last_checkpoint_seq": None,
        "last_checkpoint_attempt": None,
        "attempts": [],
        "proposal": None,
    }
    assert hm().HandoffAssignment(**base).status == "queued"
    hm().HandoffAssignment(
        **{**base, "status": "blocked", "blocked_reason": "attempt_limit_reached"}
    )
    for changes in (
        {"status": "blocked"},
        {"blocked_reason": "parent_not_eligible"},
        {"kind": "other"},
        {"ownership": "held"},
        {"status": "planning"},
    ):
        with pytest.raises(ValidationError):
            hm().HandoffAssignment(**{**base, **changes})


# Fingerprints and digests


def test_worker_command_fingerprint_excludes_instance_incarnation_sequence_and_signature():
    fingerprint = handoff().worker_command_fingerprint
    assert list(inspect.signature(fingerprint).parameters) == ["worker_id", "envelope"]
    first = fingerprint("w_one", envelope())
    assert len(first) == 64
    # A retry after an owner restart has a new command wrapper id only in the
    # receipt key, and a new instance, incarnation, sequence and signature.
    assert fingerprint("w_one", envelope(command_id=OTHER_ASSIGNMENT)) == first
    assert fingerprint("w_two", envelope()) != first
    expected = hashlib.sha256(
        json.dumps(
            {
                "v": 1,
                "worker_id": "w_one",
                "operation": "claim",
                "assignment_id": ASSIGNMENT,
                "attempt_no": None,
                "fence": None,
                "seq": None,
                "digest": None,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
    ).hexdigest()
    assert fingerprint("w_one", envelope("claim")) == expected


@pytest.mark.parametrize(
    "operation,changes",
    [
        ("checkpoint", {"assignment_id": OTHER_ASSIGNMENT}),
        ("checkpoint", {"attempt_no": 2}),
        ("checkpoint", {"fence": 2}),
        ("checkpoint", {"seq": 2}),
        ("checkpoint", {"payload": {"step": 2}, "digest": "e" * 64}),
        ("release", {"fence": 3}),
        ("claim", {"assignment_id": OTHER_ASSIGNMENT}),
    ],
)
def test_worker_command_fingerprint_changes_with_assignment_attempt_fence_seq_or_digest(
    operation, changes
):
    fingerprint = handoff().worker_command_fingerprint
    assert fingerprint("w_one", envelope(operation)) != fingerprint(
        "w_one", envelope(operation, **changes)
    )
    assert fingerprint("w_one", envelope("checkpoint")) != fingerprint("w_one", envelope("release"))


def test_payload_digest_is_sha256_of_canonical_json():
    value = {"b": [1, "é"], "a": {"z": None, "y": True}}
    canonical = '{"a":{"y":true,"z":null},"b":[1,"é"]}'.encode("utf-8")
    assert handoff().canonical_json(value) == canonical
    assert handoff().payload_digest(value) == hashlib.sha256(canonical).hexdigest()
    assert handoff().payload_digest(
        {"a": {"y": True, "z": None}, "b": [1, "é"]}
    ) == handoff().payload_digest(value)
    with pytest.raises(ValueError):
        handoff().payload_digest({"x": float("inf")})
    scope = accepted_scope()
    assert (
        handoff().scope_digest(scope)
        == hashlib.sha256(
            json.dumps(
                {
                    "scope_version": 1,
                    "title": "Aven 学习",
                    "outcome": "Understand invariants",
                    "completion_criteria": ["First criterion", "Second criterion"],
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()
    )
    assert handoff().scope_digest(accepted_scope(scope_version=2)) != handoff().scope_digest(scope)
    assert handoff().scope_digest(
        accepted_scope(evaluation_expires_at="2026-11-16T00:00:00Z")
    ) == handoff().scope_digest(scope)


# Status tables and kinds


def test_attempt_status_close_basis_pairs_are_the_closed_set():
    assert handoff().ATTEMPT_PAIRS == frozenset(
        {
            ("open", None),
            ("succeeded", None),
            ("failed", "proposal_rejected"),
            ("interrupted", "worker_released"),
            ("interrupted", "lease_expired_fenced"),
            ("interrupted", "owner_restart"),
            ("interrupted", "account_access_lost"),
            ("cancelled", "owner_control"),
        }
    )
    close = handoff().close
    assert close(None) == "succeeded"
    assert close("proposal_rejected") == "failed"
    assert close("owner_control") == "cancelled"
    for basis in (
        "worker_released",
        "lease_expired_fenced",
        "owner_restart",
        "account_access_lost",
    ):
        assert close(basis) == "interrupted"
    for unknown in ("expired", "", "succeeded"):
        with pytest.raises(ValueError):
            close(unknown)


@pytest.mark.parametrize(
    "status,reason,has_proposal,control,final,want",
    [
        (None, None, False, "admit", "waiting", ("queued", None)),
        (None, None, False, "revise", "waiting", ("queued", None)),
        (None, None, False, "revise", "paused", ("blocked", "parent_not_eligible")),
        ("queued", None, False, "pause", "paused", ("blocked", "parent_not_eligible")),
        ("active", None, False, "pause", "paused", ("blocked", "parent_not_eligible")),
        (
            "awaiting_result_validation",
            None,
            True,
            "pause",
            "paused",
            ("awaiting_result_validation", None),
        ),
        (
            "blocked",
            "attempt_limit_reached",
            False,
            "pause",
            "paused",
            ("blocked", "attempt_limit_reached"),
        ),
        ("blocked", "parent_not_eligible", False, "resume", "waiting", ("queued", None)),
        (
            "awaiting_result_validation",
            None,
            True,
            "resume",
            "waiting",
            ("awaiting_result_validation", None),
        ),
        (
            "blocked",
            "attempt_limit_reached",
            False,
            "resume",
            "waiting",
            ("blocked", "attempt_limit_reached"),
        ),
        ("queued", None, False, "cancel", "cancelled", ("cancelled", None)),
        ("active", None, False, "cancel", "cancelled", ("cancelled", None)),
        ("awaiting_result_validation", None, True, "cancel", "cancelled", ("cancelled", None)),
        ("blocked", "parent_not_eligible", False, "cancel", "cancelled", ("cancelled", None)),
        ("active", None, False, "revise", "waiting", ("cancelled", None)),
        ("awaiting_result_validation", None, True, "revise", "paused", ("cancelled", None)),
        ("blocked", "parent_not_eligible", False, "revise", "paused", ("cancelled", None)),
        ("cancelled", None, True, "revise", "waiting", ("cancelled", None)),
    ],
)
def test_assignment_after_control_matches_design_table(
    status, reason, has_proposal, control, final, want
):
    assert handoff().assignment_after_control(status, reason, has_proposal, control, final) == want


@pytest.mark.parametrize(
    "status,reason,has_proposal,control,final",
    [
        ("queued", None, False, "admit", "waiting"),
        (None, None, False, "pause", "paused"),
        (None, None, False, "admit", "cancelled"),
        ("blocked", None, False, "pause", "paused"),
        ("queued", "parent_not_eligible", False, "pause", "paused"),
        ("awaiting_result_validation", None, False, "pause", "paused"),
        ("queued", None, True, "pause", "paused"),
        ("queued", None, False, "resume", "paused"),
        ("queued", None, False, "approve", "waiting"),
    ],
)
def test_assignment_after_control_refuses_inconsistent_inputs(
    status, reason, has_proposal, control, final
):
    with pytest.raises(ValueError):
        handoff().assignment_after_control(status, reason, has_proposal, control, final)


def test_unmediated_assignment_kind_cannot_be_constructed():
    kinds = handoff().KINDS
    assert set(kinds) == {"synthetic_plan"}
    assert kinds["synthetic_plan"].owner_mediated is True
    with pytest.raises(ValueError):
        handoff().AssignmentKind("synthetic_plan", owner_mediated=False)
    with pytest.raises(ValueError):
        handoff().AssignmentKind("synthetic_plan", owner_mediated=1)
    with pytest.raises(TypeError):
        kinds["unmediated"] = handoff().AssignmentKind("unmediated", owner_mediated=True)


# Plan validation


def test_validate_plan_accepts_only_fixed_four_track_shape_and_u2_values():
    digest = handoff().scope_digest(accepted_scope())
    plan = handoff().validate_plan(plan_payload(), 1, digest)
    assert [track.track_id for track in plan.tracks] == [
        "research-1",
        "research-2",
        "synthesis",
        "challenge",
    ]
    assert handoff().validate_plan(plan, 1, digest) == plan
    good = plan_payload()
    bad = []
    bad.append({**good, "tracks": good["tracks"][:3]})
    bad.append({**good, "tracks": [good["tracks"][1], good["tracks"][0], *good["tracks"][2:]]})
    bad.append({**good, "tracks": [*good["tracks"], good["tracks"][3]]})
    bad.append({**good, "fixture_limits": {**good["fixture_limits"], "tokens": 60001}})
    bad.append(
        {**good, "fixture_limits": {**good["fixture_limits"], "author_proposed_not_policy": False}}
    )
    tracks = json.loads(json.dumps(good["tracks"]))
    tracks[2]["fixture_limits"]["invocations_per_attempt"] = 10
    bad.append({**good, "tracks": tracks})
    tracks = json.loads(json.dumps(good["tracks"]))
    tracks[0]["fixture_limits"]["replacements_max"] = 2
    bad.append({**good, "tracks": tracks})
    tracks = json.loads(json.dumps(good["tracks"]))
    tracks[0]["role"] = "synthesis"
    bad.append({**good, "tracks": tracks})
    tracks = json.loads(json.dumps(good["tracks"]))
    tracks[1]["expected_evidence"] = []
    bad.append({**good, "tracks": tracks})
    tracks = json.loads(json.dumps(good["tracks"]))
    tracks[1]["objective"] = "x" * 501
    bad.append({**good, "tracks": tracks})
    bad.append({**good, "planner": "llm"})
    bad.append({**good, "extra": 1})
    for payload in bad:
        with pytest.raises(handoff().ProposalRejected) as caught:
            handoff().validate_plan(payload, 1, digest)
        assert caught.value.reason == "proposal_shape_invalid"


def test_validate_plan_rejects_wrong_scope_digest_or_adopted_flag():
    digest = handoff().scope_digest(accepted_scope())
    for payload, version, expected_digest in (
        (plan_payload(), 1, "f" * 64),
        (plan_payload(), 2, digest),
        (plan_payload(scope_version=2), 1, digest),
        (plan_payload(not_adopted=False), 1, digest),
        (plan_payload(not_adopted="true"), 1, digest),
        ("not a plan", 1, digest),
    ):
        with pytest.raises(handoff().ProposalRejected) as caught:
            handoff().validate_plan(payload, version, expected_digest)
        assert caught.value.reason == "proposal_shape_invalid"


# Leases


def test_lease_table_uses_injected_monotonic_clock():
    table = leases().LeaseTable(lease_ms=30000)
    key = (ASSIGNMENT, 1)
    table.grant(key, 1, "w_one", 10.0)
    assert table.expired(39.999) == frozenset()
    assert table.expired(40.0) == frozenset({key})
    assert table.renew(key, 1, 20.0) == 30000
    assert table.expired(49.999) == frozenset()
    assert table.expired(50.0) == frozenset({key})
    fact = table.snapshot(30.0)[key]
    assert (fact.expired, fact.last_contact_mono, fact.last_contact_wall) == (False, 20.0, None)
    assert table.snapshot(50.0)[key].expired is True
    with pytest.raises(leases().LeaseRefused) as caught:
        table.renew(key, 2, 21.0)
    assert caught.value.reason == "stale_fence"
    with pytest.raises(leases().LeaseRefused) as caught:
        table.renew((ASSIGNMENT, 2), 1, 21.0)
    assert caught.value.reason == "attempt_closed"
    with pytest.raises(ValueError):
        table.grant(key, 1, "w_one", 21.0)
    table.drop([key, (ASSIGNMENT, 9)])
    assert table.snapshot(21.0) == {}
    for bad in (0, -1, 1.5, True):
        with pytest.raises(ValueError):
            leases().LeaseTable(lease_ms=bad)


def test_expired_lease_is_never_extended():
    table = leases().LeaseTable(lease_ms=1000)
    key = (ASSIGNMENT, 1)
    table.grant(key, 1, "w_one", 5.0)
    for now in (6.0, 6.5, 100.0):
        with pytest.raises(leases().LeaseRefused) as caught:
            table.renew(key, 1, now)
        assert caught.value.reason == "lease_expired"
        assert key in table.expired(now)
    assert table.snapshot(5.5)[key].expired is False  # the refused renewals changed nothing
    with pytest.raises(ValueError):
        table.grant(key, 2, "w_two", 100.0)  # re-granting is not a way to revive it


def test_lease_table_has_no_wall_clock_input():
    source = Path(leases().__file__).read_text(encoding="utf-8")
    for forbidden in ("datetime", "time.time", "import time", "from time"):
        assert forbidden not in source
    for method in ("grant", "renew", "expired", "snapshot"):
        assert "now" in inspect.signature(getattr(leases().LeaseTable, method)).parameters
    table = leases().LeaseTable(lease_ms=1000)
    key = (ASSIGNMENT, 1)
    # Display stamps are carried verbatim and never decide validity, even
    # when they run backwards.
    table.grant(key, 1, "w_one", 1.0, contact_at="2030-01-01T00:00:00Z")
    table.renew(key, 1, 1.5, contact_at="2000-01-01T00:00:00Z")
    fact = table.snapshot(2.0)[key]
    assert (fact.expired, fact.last_contact_mono, fact.last_contact_wall) == (
        False,
        1.5,
        "2000-01-01T00:00:00Z",
    )
    assert table.expired(2.499) == frozenset()
    assert table.expired(2.5) == frozenset({key})
