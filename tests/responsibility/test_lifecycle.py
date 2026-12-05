"""Pure lifecycle behavior: no owner, app, SQLite or provider imports."""

from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

from pydantic import ValidationError
import pytest

PARENT = "10000000-0000-4000-8000-000000000001"
COMMAND = "20000000-0000-4000-8000-000000000002"
REQUEST = "30000000-0000-4000-8000-000000000003"
INSTANCE = "40000000-0000-4000-8000-000000000004"
STAMP = "2026-11-07T00:00:00Z"
EXPIRY = "2026-11-07T02:00:00Z"


def models():
    return import_module("deeptutor.services.responsibility.models")


def lifecycle():
    return import_module("deeptutor.services.responsibility.lifecycle")


def scope(**overrides):
    return models().ScopeInput(
        **{
            "title": "  Aven 学习  ",
            "outcome": " Understand invariants ",
            "completion_criteria": [" First criterion ", "Second criterion"],
            "execution_policy": "tracking_only",
            **overrides,
        }
    )


def authority():
    return models().ScopeAuthority(
        instance_id=INSTANCE,
        evaluation_profile_id="evaluation-v1",
        evaluation_profile_fingerprint="a" * 64,
        evaluation_expires_at=EXPIRY,
    )


def accepted():
    return models().AcceptedScope(
        **scope().model_dump(), scope_version=1, **authority().model_dump()
    )


def record(state="waiting", **overrides):
    return models().ResponsibilitySummary(
        **{
            "responsibility_id": PARENT,
            "title": "Aven 学习",
            "state": state,
            "blocker": "execution_unavailable" if state == "waiting" else None,
            "record_version": 2,
            "scope_version": 1,
            "control_version": 1,
            "created_at": STAMP,
            "updated_at": STAMP,
            "last_seq": 1,
            "allowed_commands": [],
            **overrides,
        }
    )


def envelope(operation="pause", **overrides):
    command = {
        "operation": operation,
        "responsibility_id": PARENT,
        "expected_record_version": 2,
        "expected_scope_version": 1,
        "expected_control_version": 1,
        **overrides,
    }
    if operation == "revise":
        command.setdefault("scope", scope(title="Revised").model_dump())
    return models().CommandEnvelope(protocol_version="1.0", command_id=COMMAND, command=command)


def admit():
    return models().CommandEnvelope(
        protocol_version="1.0",
        command_id=COMMAND,
        command={
            "operation": "admit",
            "request_id": REQUEST,
            "scope": scope().model_dump(),
            "accept_tracking": True,
        },
    )


def test_admit_contract_is_tracking_only():
    plan = lifecycle().decide_transition(None, None, admit(), authority=authority())
    assert plan.outcome == "applied"
    assert plan.reason == "tracking_accepted_execution_unavailable"
    assert (plan.state, plan.record_version, plan.scope_version, plan.control_version) == (
        "waiting",
        2,
        1,
        1,
    )
    assert [(edge.from_state, edge.to_state) for edge in plan.edges] == [
        ("proposed", "accepted"),
        ("accepted", "waiting"),
    ]
    assert plan.new_scope.execution_policy == "tracking_only"
    assert plan.new_scope.instance_id == INSTANCE
    assert plan.planning_intent == "blocked"
    assert plan.projection_intent == "pending"
    assert plan.blocker == "execution_unavailable"


@pytest.mark.parametrize(
    "extra",
    [
        {"tools": ["shell"]},
        {"scope_version": 2},
        {"instance_id": INSTANCE},
        {"execution_policy": "automatic"},
        {"outcome": float("nan")},
        {"outcome": float("inf")},
        {"budget": 2},
    ],
)
def test_nonfinite_extra_fields_and_forged_scope_are_refused(extra):
    with pytest.raises(ValidationError):
        scope(**extra)


@pytest.mark.parametrize(
    "changes",
    [
        {"title": " "},
        {"outcome": " "},
        {"completion_criteria": []},
        {"completion_criteria": [" "]},
        {"completion_criteria": ["a"] * 21},
        {"title": "x" * 161},
        {"outcome": "x" * 4001},
        {"completion_criteria": ["x" * 1001]},
    ],
)
def test_scope_text_limits_and_empty_values(changes):
    with pytest.raises(ValidationError):
        scope(**changes)


def test_scope_normalization_preserves_unicode_case_and_order():
    value = lifecycle().validate_scope(scope())
    assert value.title == "Aven 学习"
    assert value.completion_criteria == ("First criterion", "Second criterion")
    with pytest.raises(ValidationError):
        value.title = "Changed"


@pytest.mark.parametrize(
    "changes", [{"title": "\ud800"}, {"outcome": "\udfff"}, {"completion_criteria": ["\ud800"]}]
)
def test_non_unicode_scalar_text_is_refused_before_fingerprinting(changes):
    with pytest.raises(ValidationError):
        scope(**changes)


def test_same_canonical_payload_has_stable_digest():
    first = admit()
    payload = first.model_dump(mode="json")
    payload["command_id"] = "20000000-0000-4000-8000-000000000009"
    second = models().CommandEnvelope.model_validate(
        json.loads(json.dumps(payload, sort_keys=True))
    )
    assert lifecycle().command_fingerprint(first) == lifecycle().command_fingerprint(second)
    assert len(lifecycle().command_fingerprint(first)) == 64
    assert lifecycle().admission_fingerprint(scope()) == lifecycle().admission_fingerprint(
        scope(title="Aven 学习")
    )
    assert lifecycle().admission_fingerprint(scope()) != lifecycle().admission_fingerprint(
        scope(completion_criteria=["Second criterion", "First criterion"])
    )


@pytest.mark.parametrize(
    "field", ["expected_record_version", "expected_scope_version", "expected_control_version"]
)
def test_changed_expected_versions_change_command_digest(field):
    assert lifecycle().command_fingerprint(envelope()) != lifecycle().command_fingerprint(
        envelope(**{field: 3})
    )


@pytest.mark.parametrize("value", [True, 1.0, "1", 0, -1, 9223372036854775807, float("nan")])
def test_versions_are_bounded_strict_integers(value):
    with pytest.raises(ValidationError):
        envelope(expected_record_version=value)


@pytest.mark.parametrize(
    "value",
    [
        "not-a-uuid",
        PARENT.upper().replace("10000000", "A0000000"),
        "10000000-0000-1000-8000-000000000001",
        "10000000000040008000000000000001",
    ],
)
def test_public_identifiers_require_canonical_v4(value):
    with pytest.raises(ValidationError):
        envelope(responsibility_id=value)


@pytest.mark.parametrize(
    "operation", ["execute", "complete", "set_running", "failed", "planning", "partially_completed"]
)
def test_execution_and_completion_commands_are_unrepresentable(operation):
    with pytest.raises(ValidationError):
        envelope(operation)


def test_forged_identity_protocol_and_tracking_consent_are_refused():
    with pytest.raises(ValidationError):
        envelope(account_id="somebody-else")
    with pytest.raises(ValidationError):
        models().CommandEnvelope.model_validate({**admit().model_dump(), "protocol_version": "2.0"})
    for value in (False, 1, "true"):
        body = admit().model_dump()
        body["command"]["accept_tracking"] = value
        with pytest.raises(ValidationError):
            models().CommandEnvelope.model_validate(body)


def test_paused_revision_preserves_pause():
    old_scope = accepted()
    plan = lifecycle().decide_transition(record("paused"), old_scope, envelope("revise"))
    assert (plan.state, plan.record_version, plan.scope_version, plan.control_version) == (
        "paused",
        3,
        2,
        2,
    )
    assert [(e.from_state, e.to_state, e.reason) for e in plan.edges] == [
        ("paused", "paused", "scope_revised")
    ]
    assert plan.resume_authorized is False
    assert plan.planning_intent == "withdrawn"
    assert old_scope.scope_version == 1
    assert old_scope.title == "Aven 学习"


def test_revision_plus_resume_records_distinct_edges():
    plan = lifecycle().decide_transition(
        record("paused"), accepted(), envelope("revise", resume_after_revision=True)
    )
    assert [
        (e.from_state, e.to_state, e.reason, e.record_version, e.control_version)
        for e in plan.edges
    ] == [("paused", "paused", "scope_revised", 3, 2), ("paused", "waiting", "resumed", 4, 3)]
    assert (plan.state, plan.scope_version, plan.blocker) == ("waiting", 2, "execution_unavailable")
    assert plan.resume_authorized is True


def test_cancelled_revision_requires_reopen():
    denied = lifecycle().decide_transition(record("cancelled"), accepted(), envelope("revise"))
    assert (denied.outcome, denied.reason, denied.state) == (
        "rejected",
        "reopening_required",
        "cancelled",
    )
    assert denied.new_scope is None and not denied.edges
    assert denied.record_version == 2
    allowed = lifecycle().decide_transition(
        record("cancelled"), accepted(), envelope("revise", reopen_cancelled=True)
    )
    assert [(e.from_state, e.to_state) for e in allowed.edges] == [
        ("cancelled", "accepted"),
        ("accepted", "waiting"),
    ]
    assert (allowed.state, allowed.scope_version, allowed.record_version) == ("waiting", 2, 4)


@pytest.mark.parametrize(
    "state", ["accepted", "waiting", "completed", "partially_completed", "failed"]
)
def test_revision_admission_preserves_history_and_advances_each_edge(state):
    before = record(state)
    plan = lifecycle().decide_transition(before, accepted(), envelope("revise"))
    assert [(e.from_state, e.to_state) for e in plan.edges] == [
        (state, "accepted"),
        ("accepted", "waiting"),
    ]
    assert (plan.record_version, plan.control_version, plan.scope_version) == (4, 3, 2)
    assert before.record_version == 2


@pytest.mark.parametrize(
    "operation,state,want",
    [
        ("pause", "waiting", "paused"),
        ("pause", "accepted", "paused"),
        ("pause", "planning", "paused"),
        ("pause", "running", "paused"),
        ("resume", "paused", "waiting"),
        ("cancel", "paused", "cancelled"),
        ("cancel", "proposed", "cancelled"),
        ("cancel", "waiting", "cancelled"),
    ],
)
def test_controls_advance_record_and_control_versions(operation, state, want):
    plan = lifecycle().decide_transition(record(state), accepted(), envelope(operation))
    assert (plan.state, plan.record_version, plan.control_version, plan.scope_version) == (
        want,
        3,
        2,
        1,
    )
    assert len(plan.edges) == 1
    assert plan.new_scope is None
    if want == "cancelled":
        assert (plan.planning_intent, plan.projection_intent, plan.delivery_intent) == (
            "withdrawn",
        ) * 3


@pytest.mark.parametrize(
    "operation,state",
    [
        ("pause", "paused"),
        ("pause", "completed"),
        ("resume", "waiting"),
        ("cancel", "cancelled"),
        ("cancel", "failed"),
        ("revise", "running"),
    ],
)
def test_invalid_transitions_are_immutable_rejections(operation, state):
    plan = lifecycle().decide_transition(record(state), accepted(), envelope(operation))
    assert (plan.outcome, plan.reason, plan.state, plan.record_version) == (
        "rejected",
        "invalid_transition",
        state,
        2,
    )
    assert not plan.edges and plan.new_scope is None


@pytest.mark.parametrize(
    "field", ["expected_record_version", "expected_scope_version", "expected_control_version"]
)
def test_stale_preconditions_cannot_change_tracking(field):
    for operation in ("pause", "resume", "cancel", "revise"):
        plan = lifecycle().decide_transition(
            record("paused"), accepted(), envelope(operation, **{field: 9})
        )
        assert plan.reason == "version_conflict" and not plan.edges
        assert plan.state == "paused" and plan.new_scope is None


def test_decisions_are_repeatable_without_becoming_replay_authority():
    current, old_scope, command = record(), accepted(), envelope()
    assert lifecycle().decide_transition(
        current, old_scope, command
    ) == lifecycle().decide_transition(current, old_scope, command)
    after = record("paused", record_version=3, control_version=2)
    assert lifecycle().decide_transition(after, old_scope, command).reason == "version_conflict"


def test_version_exhaustion_refuses_without_wrapping():
    maximum = models().MAX_INTEGER
    plan = lifecycle().decide_transition(
        record(record_version=maximum), accepted(), envelope(expected_record_version=maximum)
    )
    assert plan.reason == "version_exhausted" and not plan.edges


def test_actor_proof_hides_tokens_and_allows_native_identity():
    payload = {
        "principal_id": "local-admin",
        "workspace_id": "",
        "token": "synthetic-private-token",
        "trusted_scope": {"kind": "user"},
    }
    proof_type = models().ActorProof
    for proof in (
        proof_type(**payload),
        proof_type.model_validate(payload),
        proof_type.model_validate_json(json.dumps(payload)),
    ):
        assert "synthetic-private-token" not in repr(proof)
        assert "synthetic-private-token" not in proof.model_dump_json()
        assert proof.token.get_secret_value() == "synthetic-private-token"
        assert proof.workspace_id == ""


@pytest.mark.parametrize("construction", ["constructor", "model_validate", "model_validate_json"])
@pytest.mark.parametrize(
    "failure",
    [
        "missing_principal",
        "missing_workspace",
        "missing_scope",
        "invalid_principal",
        "invalid_workspace",
        "invalid_token",
        "extra_field",
    ],
)
def test_actor_proof_validation_errors_never_retain_raw_token(construction, failure):
    secret = "synthetic-actor-proof-validation-token"
    payload = {
        "principal_id": "u_synthetic",
        "workspace_id": "",
        "token": secret,
        "trusted_scope": {"kind": "user"},
    }
    if failure.startswith("missing_"):
        key = {
            "missing_principal": "principal_id",
            "missing_workspace": "workspace_id",
            "missing_scope": "trusted_scope",
        }[failure]
        del payload[key]
    elif failure == "invalid_principal":
        payload["principal_id"] = {"private": secret}
    elif failure == "invalid_workspace":
        payload["workspace_id"] = [secret]
    elif failure == "invalid_token":
        payload["token"] = [secret]
    else:
        payload["unexpected"] = secret
    proof_type = models().ActorProof
    with pytest.raises(ValidationError) as captured:
        if construction == "constructor":
            proof_type(**payload)
        elif construction == "model_validate":
            proof_type.model_validate(payload)
        else:
            proof_type.model_validate_json(json.dumps(payload))
    error = captured.value
    rendered = (
        str(error),
        repr(error),
        repr(error.errors(include_input=True, include_context=True)),
        error.json(include_input=True, include_context=True),
        "".join(traceback.format_exception(error)),
    )
    leaked = any(secret in value for value in rendered)
    assert not leaked, "private proof validation error retained sensitive input"


def test_actor_proof_malformed_json_errors_do_not_retain_raw_token():
    secret = "synthetic-actor-proof-validation-token"
    with pytest.raises(ValidationError) as captured:
        models().ActorProof.model_validate_json('{"token":"' + secret + '"')
    error = captured.value
    rendered = (
        str(error),
        repr(error),
        repr(error.errors(include_input=True, include_context=True)),
        error.json(include_input=True, include_context=True),
        "".join(traceback.format_exception(error)),
    )
    leaked = any(secret in value for value in rendered)
    assert not leaked, "private proof JSON error retained sensitive input"


def test_all_ten_states_remain_in_response_schema():
    states = models().ResponsibilitySummary.model_json_schema()["$defs"]["ResponsibilityState"][
        "enum"
    ]
    assert set(states) == {
        "proposed",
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


def test_contract_import_does_not_load_owner_storage_or_executors():
    # Third-party pytest plugins may load sqlite3 before our test module. A
    # clean interpreter isolates the actual contract import's dependencies.
    environment = {
        name: os.environ[name]
        for name in (
            "PATH",
            "SystemRoot",
            "WINDIR",
            "COMSPEC",
            "PATHEXT",
            "TEMP",
            "TMP",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
            "LANG",
            "LC_ALL",
            "DEEPTUTOR_HOME",
        )
        if name in os.environ
    }
    environment.update(
        PYTHONPATH=str(Path(__file__).resolve().parents[2]),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONUNBUFFERED="1",
    )
    code = """
import sys
import deeptutor.services.responsibility.models
import deeptutor.services.responsibility.lifecycle
forbidden = ('deeptutor.api', 'deeptutor.app', 'deeptutor.runtime.turn_engine',
             'deeptutor.tools', 'deeptutor.services.llm', 'sqlite3',
             'deeptutor.services.responsibility.owner', 'deeptutor.services.responsibility.ledger')
assert not [name for name in sys.modules if any(name == p or name.startswith(p + '.') for p in forbidden)]
"""
    result = subprocess.run(
        [sys.executable, "-c", code], env=environment, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def test_revision_cannot_renew_original_evaluation_authority():
    fresh = authority().model_copy(update={"evaluation_expires_at": "2026-11-08T02:00:00Z"})
    plan = lifecycle().decide_transition(
        record("paused"), accepted(), envelope("revise"), authority=fresh
    )
    assert plan.new_scope.evaluation_expires_at == EXPIRY
    assert plan.new_scope.evaluation_profile_fingerprint == "a" * 64


def test_admission_requires_server_binding_and_scope_record_mismatch_fails_closed():
    with pytest.raises(ValueError, match="authority"):
        lifecycle().decide_transition(None, None, admit())
    with pytest.raises(ValueError, match="scope"):
        lifecycle().decide_transition(record(scope_version=2), accepted(), envelope())


@pytest.mark.parametrize(
    "name,payload",
    [
        (
            "Snapshot",
            {
                "protocol_version": "1.0",
                "instance_id": INSTANCE,
                "store_epoch": INSTANCE,
                "cursor": "opaque",
                "last_seq": 1.0,
                "records": [],
            },
        ),
        (
            "ChangeEnvelope",
            {
                "protocol_version": "1.0",
                "event": "responsibility_changed",
                "cursor": "opaque",
                "seq": float("inf"),
                "command_id": COMMAND,
                "record": None,
            },
        ),
        (
            "Availability",
            {
                "protocol_version": "1.0",
                "mode": "off",
                "enabled": False,
                "available": False,
                "read_only": True,
                "reason": "disabled",
                "tracking_supported": False,
                "execution_supported": True,
            },
        ),
    ],
)
def test_output_contracts_reject_forged_execution_or_noninteger_sequences(name, payload):
    with pytest.raises(ValidationError):
        getattr(models(), name).model_validate(payload)


def test_unknown_model_fields_and_nonboolean_revision_choices_are_refused():
    for extra in ({"workspace_id": ""}, {"resume_after_revision": "true"}, {"reopen_cancelled": 1}):
        with pytest.raises(ValidationError):
            envelope("revise", **extra)


def test_full_relation_rejects_unlisted_edges_without_execution_authority():
    assert lifecycle().is_permitted_edge("proposed", "accepted")
    assert lifecycle().is_permitted_edge("paused", "waiting", resume_authorized=True)
    assert not lifecycle().is_permitted_edge("paused", "waiting")
    assert not lifecycle().is_permitted_edge("paused", "completed")
    assert not lifecycle().is_permitted_edge("cancelled", "accepted")
    assert lifecycle().is_permitted_edge(
        "cancelled", "accepted", revision=True, reopen_cancelled=True
    )
    assert not lifecycle().is_permitted_edge("completed", "running")


@pytest.mark.parametrize(
    "source,targets",
    [
        ("proposed", {"accepted", "cancelled"}),
        ("accepted", {"planning", "waiting", "paused", "cancelled"}),
        (
            "planning",
            {
                "running",
                "waiting",
                "paused",
                "cancelled",
                "completed",
                "partially_completed",
                "failed",
            },
        ),
        (
            "running",
            {
                "planning",
                "waiting",
                "paused",
                "cancelled",
                "completed",
                "partially_completed",
                "failed",
            },
        ),
        (
            "waiting",
            {
                "planning",
                "running",
                "paused",
                "cancelled",
                "completed",
                "partially_completed",
                "failed",
            },
        ),
        ("paused", {"planning", "running", "waiting", "cancelled"}),
        ("completed", set()),
        ("partially_completed", set()),
        ("failed", set()),
        ("cancelled", set()),
    ],
)
def test_exact_parent_relation_has_no_extra_edges(source, targets):
    actual = {
        target.value
        for target in models().ResponsibilityState
        if lifecycle().is_permitted_edge(source, target, resume_authorized=True)
    }
    assert actual == targets
