"""N4 provider-neutral contracts and independent conservative evidence arithmetic."""

from dataclasses import replace
import hashlib
from importlib import import_module
import json
import secrets
from uuid import uuid4

from pydantic import ValidationError
import pytest


def modules():
    return (
        import_module("deeptutor.services.responsibility.effects_models"),
        import_module("deeptutor.services.responsibility.effects"),
    )


def context():
    m, _ = modules()
    return m.ActionContext(
        account_id="u_alice",
        workspace_id="ws_one",
        responsibility_id=str(uuid4()),
        store_epoch=str(uuid4()),
        scope_version=1,
        permission_id=str(uuid4()),
        permission_version=1,
    )


def message(**changes):
    return {
        "operation": "message.send",
        "target": "test-recipient",
        "audience": "test-audience",
        "subject": " Exact subject ",
        "body": "Hello 世界",
        **changes,
    }


def test_canonical_identity_exact_sorted_utf8_and_consequence_fields():
    m, e = modules()
    ctx = context()
    raw, digest = e.canonical_action(ctx, message())
    expected = {
        **ctx.model_dump(mode="json"),
        **message(),
        "schema_version": "1.0",
        "provider": "fake-effects-v1",
        "catalogue_version": "fake-effects-v1",
    }
    literal = json.dumps(
        expected, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    assert raw == literal
    assert digest == hashlib.sha256(literal).hexdigest()
    assert e.canonical_action(ctx, dict(reversed(list(message().items())))) == (raw, digest)
    for key, value in {
        "account_id": "u_other",
        "workspace_id": "ws_other",
        "responsibility_id": str(uuid4()),
        "store_epoch": str(uuid4()),
        "scope_version": 2,
        "permission_id": str(uuid4()),
        "permission_version": 2,
    }.items():
        assert e.canonical_action(ctx.model_copy(update={key: value}), message())[1] != digest
    for key, value in {
        "target": "test-recipient-2",
        "audience": "test-audience-2",
        "subject": "Exact subject",
        "body": "Hello",
    }.items():
        assert e.canonical_action(ctx, message(**{key: value}))[1] != digest
    document = {
        "operation": "document.update",
        "target": "test-document",
        "expected_version": 1,
        "content": " Complete replacement ",
    }
    one = e.canonical_action(ctx, document)[1]
    for changed in (
        {**document, "expected_version": 2},
        {**document, "content": "Complete replacement"},
    ):
        assert e.canonical_action(ctx, changed)[1] != one
    assert one != digest


@pytest.mark.parametrize(
    "draft",
    [
        message(extra=True),
        message(body="\ud800"),
        message(body="界" * 16384),
        message(target="https://outside.test"),
        {"operation": "unknown"},
        {
            "operation": "document.update",
            "target": "test-document",
            "expected_version": True,
            "content": "x",
        },
    ],
)
def test_unsafe_or_unsupported_draft_refused_without_content(draft):
    _, e = modules()
    with pytest.raises(e.EffectValidationError, match="^invalid_effect_action$"):
        e.canonical_action(context(), draft)


def test_private_authority_and_evidence_models_not_public_exports():
    m, _ = modules()
    assert {"ActorProof", "CheckedEffectAuthority", "ProviderFact", "EffectAdmission"}.isdisjoint(
        m.__all__
    )
    assert {
        "MessageSend",
        "DocumentUpdate",
        "EffectCommandEnvelope",
        "EffectsView",
        "EffectDetail",
        "EffectCommandResult",
        "CombinedAccountingView",
    } <= set(m.__all__)


def test_evidence_independent_dimensions_and_high_water_consumption():
    _, e = modules()
    original = e.EvidenceState(reserved_fixture_units=16, reserved_bytes=278528, reserved_slots=1)
    final = e.EvidenceObservation(
        outcome="succeeded", fixture_units=1, byte_count=100, usage_final=True, stopped=True
    )
    settled = e.reduce_evidence(original, final)
    assert (
        settled.fixture_consumed,
        settled.fixture_unknown,
        settled.bytes_consumed,
        settled.bytes_unknown,
        settled.slots_held,
    ) == (1, 0, 100, 0, 0)
    assert e.reduce_evidence(settled, final) == settled
    outcome_conflict = e.reduce_evidence(settled, replace(final, outcome="failed"))
    assert outcome_conflict.outcome == "conflicted"
    assert not outcome_conflict.payer_quarantined and outcome_conflict.provider_quarantined
    assert (
        outcome_conflict.fixture_unknown,
        outcome_conflict.bytes_unknown,
        outcome_conflict.slots_held,
    ) == (0, 0, 0)
    usage_conflict = e.reduce_evidence(settled, replace(final, fixture_units=2))
    assert (usage_conflict.fixture_consumed, usage_conflict.fixture_unknown) == (2, 15)
    assert usage_conflict.payer_quarantined
    stop_conflict = e.reduce_evidence(settled, replace(final, stopped=False))
    assert stop_conflict.slots_held == 1 and stop_conflict.payer_quarantined
    # Once contradicted, a later matching receipt cannot erase the incident.
    assert e.reduce_evidence(usage_conflict, final).fixture_unknown >= 15
    overrun = e.reduce_evidence(original, replace(final, fixture_units=19, byte_count=300000))
    assert overrun.fixture_consumed == 19 and overrun.bytes_consumed == 300000
    assert overrun.payer_quarantined


def test_signed_evidence_binds_all_original_identity_fields_and_never_echoes_key():
    m, e = modules()
    key = secrets.token_bytes(32)
    fact = m.ProviderFact(
        receipt_id=str(uuid4()),
        receiver_id=str(uuid4()),
        store_epoch=str(uuid4()),
        operation_id=str(uuid4()),
        action_id=str(uuid4()),
        attempt_id=str(uuid4()),
        digest="a" * 64,
        target="test-recipient",
        outcome="succeeded",
        fixture_units=1,
        byte_count=100,
        usage_final=True,
        stopped=True,
        observed_invocations=1,
        committed_effects=1,
        signature="0" * 64,
    )
    signed = e.sign_fact(fact, key)
    assert e.verify_fact(signed, key)
    for name, value in {
        "target": "test-other",
        "digest": "b" * 64,
        "operation_id": str(uuid4()),
        "byte_count": 101,
    }.items():
        assert not e.verify_fact(signed.model_copy(update={name: value}), key)
    assert not e.verify_fact(signed, secrets.token_bytes(32))
    assert key.hex() not in repr(signed)


@pytest.mark.parametrize(
    "changes",
    [
        {"observed_invocations": 0, "committed_effects": 0},
        {"observed_invocations": 1, "committed_effects": 0},
        {"outcome": "failed", "observed_invocations": 1, "committed_effects": 1},
        {"fixture_units": 0},
        {"byte_count": 0},
    ],
)
def test_authenticated_impossible_receiver_facts_have_no_release_authority(changes):
    m, e = modules()
    key = secrets.token_bytes(32)
    values = dict(
        receipt_id=str(uuid4()),
        receiver_id=str(uuid4()),
        store_epoch=str(uuid4()),
        operation_id=str(uuid4()),
        action_id=str(uuid4()),
        attempt_id=str(uuid4()),
        digest="a" * 64,
        target="test-recipient",
        outcome="succeeded",
        observed_invocations=1,
        committed_effects=1,
        fixture_units=1,
        byte_count=100,
        usage_final=True,
        stopped=True,
        signature="0" * 64,
    )
    values.update(changes)
    signed = e.sign_fact(m.ProviderFact(**values), key)
    assert not e.verify_fact(signed, key)


def test_public_numbers_are_exact_decimal_strings_and_closed_commands():
    m, _ = modules()
    with pytest.raises(ValidationError):
        m.CombinedUnit(
            unit="bytes",
            allowance=1048576,
            consumed="0",
            reserved="0",
            uncertain="0",
            recovery_remaining="0",
            remaining="1048576",
            over_limit="0",
        )
    amount = str(2**63 - 2)
    unit = m.CombinedUnit(
        unit="bytes",
        allowance=amount,
        consumed="0",
        reserved="0",
        uncertain="0",
        recovery_remaining="0",
        remaining=amount,
        over_limit="0",
    )
    assert json.loads(unit.model_dump_json())["allowance"] == amount
    with pytest.raises(ValidationError):
        m.EffectCommandEnvelope(
            protocol_version="1.0",
            command_id=str(uuid4()),
            command={"operation": "approve", "jwt": "not-authority"},
        )


def test_running_stop_observation_can_progress_to_qualified_stop():
    _, e = modules()
    state = e.EvidenceState(16, 278528, 1)
    running = e.reduce_evidence(
        state, e.EvidenceObservation(stopped=False, fixture_units=1, byte_count=100)
    )
    final = e.reduce_evidence(
        running,
        e.EvidenceObservation(
            outcome="succeeded", fixture_units=1, byte_count=100, usage_final=True, stopped=True
        ),
    )
    assert (final.outcome, final.usage_state, final.stop_state) == ("succeeded", "final", "stopped")
    assert not final.payer_quarantined and final.slots_held == 0


def test_final_claim_below_previously_known_usage_never_qualifies_a_release():
    _, e = modules()
    state = e.reduce_evidence(
        e.EvidenceState(16, 278528, 1), e.EvidenceObservation(fixture_units=2, byte_count=200)
    )
    contradicted = e.reduce_evidence(
        state,
        e.EvidenceObservation(fixture_units=1, byte_count=100, usage_final=True, stopped=True),
    )
    assert contradicted.usage_state == "conflicted" and contradicted.payer_quarantined
    assert (contradicted.fixture_consumed, contradicted.fixture_unknown) == (2, 15)


def test_decimal_amount_cannot_exceed_the_signed_ledger_range():
    m, _ = modules()
    with pytest.raises(ValidationError):
        m.CombinedUnit(
            unit="bytes",
            allowance=str(2**63),
            consumed="0",
            reserved="0",
            uncertain="0",
            recovery_remaining="0",
            remaining="0",
            over_limit="0",
        )
