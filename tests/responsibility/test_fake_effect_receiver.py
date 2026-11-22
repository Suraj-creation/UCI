"""The fake provider's durable records are independent of canonical admission."""

from dataclasses import replace
import hashlib
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from pydantic import SecretStr
import pytest

from deeptutor.services.responsibility.effects import canonical_action, verify_fact
from deeptutor.services.responsibility.effects_models import ActionContext, EffectAdmission


def uid():
    return str(uuid4())


@pytest.fixture
def receiver_env(tmp_path):
    binding = SimpleNamespace(
        receiver_id=uid(),
        receiver_key=SecretStr("ab" * 32),
        receiver_key_fingerprint=hashlib.sha256(bytes.fromhex("ab" * 32)).hexdigest(),
        digest="c" * 64,
        store_id=uid(),
        targets=(
            SimpleNamespace(
                account_id="u_alice",
                operation="message.send",
                target="test-recipient",
                audience="test-audience",
            ),
            SimpleNamespace(
                account_id="u_alice",
                operation="document.update",
                target="test-document",
                audience=None,
            ),
        ),
    )
    epoch = uid()

    def admission(operation="message.send", **updates):
        draft = (
            dict(
                operation=operation,
                target="test-recipient",
                audience="test-audience",
                subject="subject",
                body="inert <img src='https://invalid.example'>",
            )
            if operation == "message.send"
            else dict(
                operation=operation,
                target="test-document",
                expected_version=1,
                content="exact update",
            )
        )
        draft.update(updates)
        raw, digest = canonical_action(
            ActionContext(
                account_id="u_alice",
                workspace_id="",
                responsibility_id=uid(),
                store_epoch=epoch,
                scope_version=1,
                permission_id=uid(),
                permission_version=1,
            ),
            draft,
        )
        return EffectAdmission(
            uid(),
            uid(),
            uid(),
            uid(),
            uid(),
            uid(),
            digest,
            raw,
            binding.receiver_id,
            epoch,
            uid(),
            1,
            "2099-01-01T00:00:00Z",
            uid(),
        )

    return tmp_path, binding, epoch, admission


def open_receiver(env, *, initialized=False):
    from deeptutor.services.responsibility.fake_effect_receiver import FakeEffectReceiver

    home, binding, epoch, _ = env
    return FakeEffectReceiver.open(home, binding, epoch, initialized=initialized, admitted=False)


def accept(receiver, admission):
    reservation = receiver.reserve()
    assert reservation is not None
    try:
        return reservation.accept(admission, validate=lambda _: True)
    finally:
        reservation.close()


def test_receiver_refuses_protected_text_and_noncanonical_bytes_before_invocation(receiver_env):
    from deeptutor.services.responsibility.fake_effect_receiver import ReceiverError

    receiver = open_receiver(receiver_env)
    protected = receiver_env[3](body="[[aven-private]] fixture")
    assert accept(receiver, protected) is None
    assert receiver.counts(protected.operation_id) == (0, 0)

    ordinary = receiver_env[3]()
    raw = ordinary.canonical_bytes + b" "
    counterfeit = replace(ordinary, canonical_bytes=raw, digest=hashlib.sha256(raw).hexdigest())
    with pytest.raises(ReceiverError, match="receiver_identity_mismatch"):
        accept(receiver, counterfeit)
    assert receiver.counts(ordinary.operation_id) == (0, 0)


def test_atomic_mutation_idempotency_cas_and_independent_counts(receiver_env):
    receiver = open_receiver(receiver_env)
    first = receiver_env[3]()
    result = accept(receiver, first).result()
    assert result.outcome == "succeeded"
    assert verify_fact(result, bytes.fromhex("ab" * 32))
    from deeptutor.services.responsibility.effects import canonical_json

    frames = receiver.path.read_bytes().splitlines(keepends=True)
    assert result.byte_count == len(first.canonical_bytes) + sum(map(len, frames[1:])) + 2 * len(
        canonical_json(result.model_dump(mode="json"))
    )
    assert receiver.counts(first.operation_id) == (1, 1)
    assert accept(receiver, first).result() is None
    assert receiver.counts(first.operation_id) == (1, 1)
    doc = receiver_env[3]("document.update")
    assert accept(receiver, doc).result().outcome == "succeeded"
    stale = receiver_env[3]("document.update")
    assert accept(receiver, stale).result().outcome == "failed"
    assert receiver.document("u_alice", "test-document") == (2, "exact update")
    reopened = open_receiver(receiver_env, initialized=True)
    assert reopened.document("u_alice", "test-document") == (2, "exact update")
    assert reopened.lookup(first).outcome == "succeeded"


def test_message_with_only_an_invocation_record_is_not_sent_again_after_reopen(receiver_env):
    receiver = open_receiver(receiver_env)
    original = receiver_env[3]()
    receiver.scenario = "timeout_before_accept"
    assert accept(receiver, original).result() is None
    assert receiver.counts(original.operation_id) == (1, 0)

    reopened = open_receiver(receiver_env, initialized=True)
    assert reopened.lookup(original) is None
    assert accept(reopened, original).result() is None
    assert reopened.counts(original.operation_id) == (1, 0)


def test_missing_corrupt_foreign_and_partial_journal_never_recreated(receiver_env):
    from deeptutor.services.responsibility.fake_effect_receiver import ReceiverError

    receiver = open_receiver(receiver_env)
    path = receiver.path
    original = path.read_bytes()
    path.unlink()
    with pytest.raises(ReceiverError, match="receiver_unavailable"):
        open_receiver(receiver_env, initialized=True)
    assert not path.exists()
    for raw in (
        original + b'{"partial":',
        original.replace(b'"c' + b"c" * 63, b'"d' + b"d" * 63),
        b"{}\n",
    ):
        path.write_bytes(raw)
        with pytest.raises(ReceiverError, match="receiver_unavailable"):
            open_receiver(receiver_env, initialized=True)
        assert path.read_bytes() == raw


def test_actual_final_validator_runs_before_any_invocation(receiver_env):
    receiver = open_receiver(receiver_env)
    admission = receiver_env[3]()
    reservation = receiver.reserve()
    try:
        assert reservation.accept(admission, validate=lambda _: False) is None
    finally:
        reservation.close()
    assert receiver.counts(admission.operation_id) == (0, 0)
    assert receiver.lookup(admission) is None  # Absence is not a zero-use fact.


def test_lost_result_lookup_and_before_accept_unknown_are_original_only(receiver_env):
    receiver = open_receiver(receiver_env)
    admission = receiver_env[3]()
    receiver.scenario = "lost_result"
    assert accept(receiver, admission).result() is None
    assert receiver.lookup(admission).outcome == "succeeded"
    assert receiver.counts(admission.operation_id) == (1, 1)
    other = receiver_env[3]()
    receiver.scenario = "timeout_before_accept"
    assert accept(receiver, other).result() is None
    assert receiver.lookup(other) is None
    assert receiver.counts(other.operation_id) == (1, 0)
    with pytest.raises(Exception):
        receiver.lookup(replace(admission, digest="f" * 64))


def test_readiness_is_nonblocking_and_completion_wait_is_cancellable(receiver_env):
    import threading

    receiver = open_receiver(receiver_env)
    reservation = receiver.reserve()
    assert receiver.reserve() is None
    reservation.close()
    receiver.completion_gate = threading.Event()
    handle = accept(receiver, receiver_env[3]())
    stop = threading.Event()
    stop.set()
    assert handle.result(stop) is None
    receiver.completion_gate.set()
    assert handle.result().outcome == "succeeded"


def test_final_expiry_after_durable_invocation_prevents_atomic_mutation(receiver_env, monkeypatch):
    receiver = open_receiver(receiver_env)
    admission = receiver_env[3]()
    invoked = [False]
    append = receiver._append

    def expire_after_invocation(body, **kwargs):
        result = append(body, **kwargs)
        if body["kind"] == "invocation":
            invoked[0] = True
        return result

    monkeypatch.setattr(receiver, "_append", expire_after_invocation)
    reservation = receiver.reserve()
    try:
        handle = reservation.accept(admission, validate=lambda _: not invoked[0])
    finally:
        reservation.close()
    fact = handle.result()
    assert fact.outcome == "failed" and fact.usage_final and fact.stopped
    assert (fact.observed_invocations, fact.committed_effects, fact.fixture_units) == (1, 0, 1)
    assert receiver.counts(admission.operation_id) == (1, 0)
    assert verify_fact(fact, bytes.fromhex("ab" * 32))
    assert b"invalid.example" not in receiver.path.read_bytes()
    reopened = open_receiver(receiver_env, initialized=True)
    recovered = reopened.lookup(admission)
    assert recovered.receipt_id != fact.receipt_id
    assert recovered.digest == fact.digest and recovered.outcome == fact.outcome
    assert verify_fact(recovered, bytes.fromhex("ab" * 32))
    assert reopened.counts(admission.operation_id) == (1, 0)
