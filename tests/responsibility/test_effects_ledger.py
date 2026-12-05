"""Real level-4 SQLite storage; owner/receiver/session verification are separate gates."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import hashlib
from importlib import import_module
import secrets
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.leases import LeaseFact
from tests.responsibility.test_accounting_ledger import (
    AccEnv,
    payer,
    verified,
    w_checkpoint,
    w_release,
)
from tests.responsibility.test_handoff_ledger import control, sql


def uid():
    return str(uuid4())


def modules():
    return tuple(
        import_module("deeptutor.services.responsibility." + name)
        for name in ("effects_models", "effects", "effects_config", "effects_schema")
    )


V4_DDL_SHA256 = "e0756535611548381eb1789dcead588a0eaceef59dab57d5a1ff879163eb4f17"


def binding_for(env, *, receiver_key=None, registration=None):
    _, _, cfg, _ = modules()
    accounts = {m for p in env.terms.payers for m in p.member_account_ids}
    data = dict(
        profile="evaluation-v1-effects",
        store_id=env.store_id,
        instance_id=env.authority.instance_id,
        accounting_digest=env.binding.digest,
        receiver=dict(identity=uid(), key=receiver_key or secrets.token_hex(32)),
        catalogue_version="fake-effects-v1",
        preparer_worker_ids=list(env.registration.worker_ids),
        targets=[
            dict(account_id=a, operation=op, target=target, audience=audience)
            for a in sorted(accounts)
            for op, target, audience in (
                ("message.send", "test-recipient", "test-audience"),
                ("document.update", "test-document", None),
            )
        ],
        limits=dict(cfg.REQUIRED_EFFECT_LIMITS),
    )
    return cfg.validate_effects(
        data, accounting=env.binding, registration=registration or env.registration
    )


@pytest.fixture
def eenv(tmp_path, require_qualified_storage):
    runtime = import_module("deeptutor.services.responsibility.ledger").inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, runtime.reason or "unqualified SQLite")
    env = AccEnv(
        tmp_path / "effects",
        payers=[payer("p_shared", "u_alice", "u_bob"), payer("p_other", "u_carol")],
    )
    env.effects = binding_for(env)
    env.ledger = env.make(effects=env.effects)
    env.ledger.effect_initialize_receiver("c" * 64)
    yield env
    env.active[0] = True
    for handle in env.handles:
        handle.close()


def envelope(operation, command_id=None, **fields):
    m, _, _, _ = modules()
    return m.EffectCommandEnvelope(
        protocol_version="1.0",
        command_id=command_id or uid(),
        command=dict(operation=operation, **fields),
    )


def cut(record):
    return dict(
        expected_record_version=record.record_version,
        expected_scope_version=record.scope_version,
        expected_control_version=record.control_version,
    )


def request(env, record, actor, request_id=None):
    later = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
    return envelope(
        "request_intent",
        request_id=request_id or uid(),
        permission_name="Send one test message",
        accept_preparation=True,
        forward_expires_at=later,
        recovery_expires_at=later,
        draft=dict(
            operation="message.send",
            target="test-recipient",
            audience="test-audience",
            subject="Test subject",
            body="Exact body",
        ),
        **cut(record),
    )


def started(env, account="u_alice"):
    ledger = env.ledger
    actor = env.actor(ledger, account)
    record, aid = env.parent(ledger, account)
    command = request(env, record, actor)
    result = ledger.effect_command(actor, record.responsibility_id, command)
    assert result.outcome == "applied", result
    return SimpleNamespace(actor=actor, record=record, aid=aid, command=command, result=result)


def adopted(env, account="u_alice"):
    item = started(env, account)
    ledger = env.ledger
    m, _, _, _ = modules()
    worker = env.hello(ledger)
    claim = m.EffectPreparationEnvelope(
        command_id=uid(),
        command=dict(operation="claim", intent_id=item.result.intent_id, generation=1),
    )
    try:
        reply = ledger.effect_prepare_execute(worker, claim, lease_view={})
    except env.m.LedgerError as error:
        if (error.code, error.outcome) != ("transaction_deadline", "not_applied"):
            raise
        # This is setup: a rolled-back preparer claim has no provider handoff or receipt.
        reply = ledger.effect_prepare_execute(worker, claim, lease_view={})
    assert reply.result.outcome == "applied", reply.result
    lease = {(item.result.intent_id, 1, reply.result.preparation_no): LeaseFact(False, 1.0, None)}
    propose = m.EffectPreparationEnvelope(
        command_id=uid(),
        command=dict(
            operation="propose",
            intent_id=item.result.intent_id,
            generation=1,
            preparation_no=reply.result.preparation_no,
            fence=reply.result.fence,
            draft=item.command.command.draft.model_dump(mode="json"),
            fixture_units=1,
        ),
    )
    reply = ledger.effect_prepare_execute(worker, propose, lease_view=lease)
    assert reply.result.outcome == "applied", reply.result
    item.worker, item.propose, item.prepared = worker, propose, reply
    item.detail = ledger.effect_detail(
        item.actor, item.record.responsibility_id, item.result.intent_id
    )
    return item


def authority(env, item):
    m, _, _, _ = modules()
    action, approval = item.detail.action, item.detail.approval
    return m.CheckedEffectAuthority(
        principal_id=item.actor.principal_id,
        workspace_id=item.actor.workspace_id,
        owner_incarnation=env.ledger.owner_incarnation,
        session_hash="d" * 64,
        expires_at=approval.expires_at,
        review_context_hash=hashlib.sha256(b"review").hexdigest(),
        approval_id=approval.approval_id,
        action_id=action.action_id,
        digest=action.digest,
        review_revision=approval.review_revision,
        parent_record_version=item.record.record_version,
        parent_scope_version=item.record.scope_version,
        parent_control_version=item.record.control_version,
    )


def admitted(env, account="u_alice"):
    item = adopted(env, account)
    item.authority = authority(env, item)
    command = envelope(
        "approve",
        intent_id=item.result.intent_id,
        action_id=item.detail.action.action_id,
        digest=item.detail.action.digest,
        approval_id=item.detail.approval.approval_id,
        review_revision=item.detail.approval.review_revision,
        review_context="review",
        **cut(item.record),
    )
    result = env.ledger.effect_command(
        item.actor, item.record.responsibility_id, command, authority=item.authority
    )
    assert result.outcome == "applied", result
    item.detail = env.ledger.effect_detail(
        item.actor, item.record.responsibility_id, item.result.intent_id
    )
    item.authority = authority(env, item)
    item.admission = env.ledger.effect_admit(
        item.actor,
        item.record.responsibility_id,
        item.detail.action.action_id,
        authority=item.authority,
        owner_fence=1,
    )
    assert item.admission is not None
    return item


def fact(env, item, **updates):
    m, e, _, _ = modules()
    a = item.admission
    body = dict(
        receipt_id=uid(),
        receiver_id=env.effects.receiver_id,
        store_epoch=env.ledger.store_epoch,
        operation_id=a.operation_id,
        action_id=a.action_id,
        attempt_id=a.attempt_id,
        digest=a.digest,
        target="test-recipient",
        outcome="succeeded",
        fixture_units=1,
        byte_count=100,
        usage_final=True,
        stopped=True,
        observed_invocations=1,
        committed_effects=1 if updates.get("outcome", "succeeded") == "succeeded" else 0,
        signature="0" * 64,
    )
    body.update(updates)
    return e.sign_fact(
        m.ProviderFact(**body), bytes.fromhex(env.effects.receiver_key.get_secret_value())
    )


def verify_all(ledger):
    verified(ledger)
    with ledger._transaction(write=False):
        ledger._effects.verify()


def test_recovery_only_withdrawal_preserves_exact_forward_review(eenv):
    item = adopted(eenv)
    stopped = eenv.ledger.effect_command(
        item.actor,
        item.record.responsibility_id,
        envelope(
            "stop_outcome_checks",
            intent_id=item.result.intent_id,
            permission_id=item.detail.permission.permission_id,
            **cut(item.record),
        ),
    )
    assert stopped.outcome == "applied"
    item.detail = eenv.ledger.effect_detail(
        item.actor, item.record.responsibility_id, item.result.intent_id
    )
    assert item.detail.permission.forward_active and not item.detail.permission.recovery_active
    assert item.detail.permission.version == item.detail.action.payload.permission_version == 1
    checked = authority(eenv, item)
    approved = eenv.ledger.effect_command(
        item.actor,
        item.record.responsibility_id,
        envelope(
            "approve",
            intent_id=item.result.intent_id,
            action_id=item.detail.action.action_id,
            digest=item.detail.action.digest,
            approval_id=item.detail.approval.approval_id,
            review_revision=item.detail.approval.review_revision,
            review_context="review",
            **cut(item.record),
        ),
        authority=checked,
    )
    assert approved.outcome == "applied", approved
    verify_all(eenv.ledger)


def test_combined_slots_include_old_planning_and_shared_contention_without_other_identity(eenv):
    env, ledger = eenv, eenv.ledger
    record, aid = env.parent(ledger, "u_alice")
    worker = env.hello(ledger)
    assert env.claim(ledger, worker, aid, "u_alice").result.outcome == "applied"
    view = ledger.responsibility_accounting(
        env.actor(ledger, "u_alice"), record.responsibility_id, False
    )
    slots = next(u for u in view.units if u.unit == "execution_slots")
    assert (slots.allowance, slots.reserved, slots.remaining) == ("1", "1", "0")
    planning = next(a for a in view.attribution if a.source == "planning")
    assert next(u for u in planning.units if u.unit == "execution_slots").reserved == "1"
    other, _ = env.parent(ledger, "u_bob")
    their_view = ledger.responsibility_accounting(
        env.actor(ledger, "u_bob"), other.responsibility_id, False
    )
    assert "shared_capacity_in_use" in their_view.waiting
    assert "u_alice" not in their_view.model_dump_json() and aid not in their_view.model_dump_json()
    verify_all(ledger)


def test_authenticated_out_of_range_claim_is_retained_without_overflow_or_release(eenv):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    assert ledger.effect_record_evidence(fact(env, item))
    oversized = fact(env, item, fixture_units=2**63 - 2)
    assert ledger.effect_record_evidence(oversized)
    view = ledger.responsibility_accounting(item.actor, item.record.responsibility_id)
    fixture = next(u for u in view.units if u.unit == "fixture_units")
    assert (fixture.consumed, fixture.uncertain) == ("2", "15")  # Prep1 + prior qualified use1.
    assert view.payer_quarantined and view.provider_quarantined
    assert (
        str(2**63 - 2)
        in sql(ledger, "SELECT fact_json FROM effect_evidence ORDER BY evidence_no DESC LIMIT 1")[
            0
        ][0]
    )
    assert sql(ledger, "SELECT reason FROM effect_budget_incidents") == [("amount_out_of_range",)]
    verify_all(ledger)
    ledger = env.restart(ledger, effects=env.effects)
    env.ledger = ledger
    verify_all(ledger)
    assert ledger.responsibility_accounting(
        env.actor(ledger, "u_alice"), item.record.responsibility_id
    ).payer_quarantined


def test_changed_body_under_same_receipt_cannot_turn_unknown_into_settlement(eenv):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    original = fact(
        env,
        item,
        outcome="unknown",
        fixture_units=None,
        byte_count=None,
        usage_final=False,
        stopped=None,
    )
    assert ledger.effect_record_evidence(original)
    changed = fact(env, item, receipt_id=original.receipt_id)
    assert ledger.effect_record_evidence(changed)
    detail = ledger.effect_detail(item.actor, item.record.responsibility_id, item.result.intent_id)
    assert detail.attempt.outcome == "conflicted" and detail.attempt.usage_state == "unknown"
    assert detail.attempt.stop_state == "unknown"
    assert sql(
        ledger,
        "SELECT fixture_consumed+fixture_unknown,slots_held FROM effect_charges WHERE kind='effect'",
    ) == [(16, 1)]
    assert sql(ledger, "SELECT count(*) FROM effect_evidence") == [(2,)]
    assert ledger.responsibility_accounting(
        item.actor, item.record.responsibility_id
    ).provider_quarantined
    verify_all(ledger)


def test_recovery_view_and_audit_do_not_reveal_other_account_activity(eenv):
    env, ledger = eenv, eenv.ledger
    other = admitted(env, "u_bob")
    assert ledger.effect_record_evidence(fact(env, other))
    for _ in range(3):
        requested = ledger.effect_command(
            other.actor,
            other.record.responsibility_id,
            envelope(
                "lookup",
                intent_id=other.result.intent_id,
                action_id=other.admission.action_id,
                **cut(other.record),
            ),
        )
        assert requested.outcome == "applied"
        ledger.effect_lookup_complete(requested.lookup_id)
    own = started(env, "u_alice")
    view = ledger.responsibility_accounting(own.actor, own.record.responsibility_id)
    assert next(u for u in view.units if u.unit == "fixture_units").recovery_remaining == "8"
    assert "shared_capacity_in_use" in view.waiting
    detail = ledger.effect_detail(own.actor, own.record.responsibility_id, own.result.intent_id)
    assert detail.revision == 2 and [entry.sequence for entry in detail.audit] == [1]
    assert (
        "u_bob" not in view.model_dump_json()
        and other.record.responsibility_id not in view.model_dump_json()
    )


def test_receiver_key_cannot_be_a_registered_worker_key(eenv):
    env = eenv
    _, _, cfg, _ = modules()
    key = "ab" * 32
    registered = SimpleNamespace(
        digest=env.registration.digest,
        worker_ids=env.registration.worker_ids,
        secrets={env.registration.worker_ids[0]: bytes.fromhex(key)},
    )
    with pytest.raises(cfg.EffectsFileInvalid, match="^invalid_effects_file$"):
        binding_for(env, receiver_key=key, registration=registered)


def test_level4_hard_page_bound_and_old_planning_raw_max_are_conservative(eenv):
    env, ledger = eenv, eenv.ledger
    assert (
        sql(ledger, "PRAGMA max_page_count")[0][0] * sql(ledger, "PRAGMA page_size")[0][0]
        == 67108864
    )
    assert ledger.effect_report_limit == 2147483647
    record, aid = env.parent(ledger, "u_alice")
    worker = env.hello(ledger)
    claim = env.claim(ledger, worker, aid, "u_alice")
    answer = ledger.worker_execute(worker, w_checkpoint(aid, 1, claim.result.fence, 1, 2**53 - 1))
    assert answer.result.reason == "fixture_report_out_of_range"
    assert sql(ledger, "SELECT reported,in_arithmetic FROM accounting_overruns") == [(2**53 - 1, 0)]
    view = ledger.responsibility_accounting(env.actor(ledger, "u_alice"), record.responsibility_id)
    f = next(u for u in view.units if u.unit == "fixture_units")
    assert (f.consumed, f.uncertain) == ("0", "16") and view.payer_quarantined
    assert sql(
        ledger,
        "SELECT typeof(fixture_forward),typeof(fixture_consumed),typeof(slots_held) FROM effect_combined_payers WHERE payer_id='p_shared'",
    ) == [("integer", "integer", "integer")]
    verify_all(ledger)
    ledger = env.restart(ledger, effects=env.effects)
    env.ledger = ledger
    verify_all(ledger)


def test_malformed_authenticated_fact_changes_no_canonical_state(eenv):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    before = (
        sql(ledger, "SELECT * FROM effect_charges"),
        sql(ledger, "SELECT * FROM effect_attempts"),
        sql(ledger, "SELECT * FROM handoff_usage"),
    )
    for changes in (
        dict(observed_invocations=0, committed_effects=0),
        dict(committed_effects=0),
        dict(outcome="failed", committed_effects=1),
        dict(fixture_units=0),
        dict(byte_count=0),
    ):
        assert not ledger.effect_record_evidence(fact(env, item, **changes))
        assert (
            sql(ledger, "SELECT * FROM effect_charges"),
            sql(ledger, "SELECT * FROM effect_attempts"),
            sql(ledger, "SELECT * FROM handoff_usage"),
        ) == before
    assert sql(ledger, "SELECT count(*) FROM effect_evidence") == [(0,)]


def test_lookup_bytes_cover_query_response_and_canonical_copy(eenv):
    from deeptutor.services.responsibility.effects import canonical_json

    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    original = fact(env, item)
    query = ledger.effect_command(
        item.actor,
        item.record.responsibility_id,
        envelope(
            "lookup",
            intent_id=item.result.intent_id,
            action_id=item.admission.action_id,
            **cut(item.record),
        ),
    )
    ledger.effect_lookup_complete(query.lookup_id, original)
    request = canonical_json(
        dict(
            protocol_version="1.0",
            lookup_id=query.lookup_id,
            receiver_id=original.receiver_id,
            store_epoch=original.store_epoch,
            operation_id=original.operation_id,
            action_id=original.action_id,
            attempt_id=original.attempt_id,
            digest=original.digest,
            target=original.target,
        )
    )
    response = canonical_json(
        dict(
            protocol_version="1.0",
            lookup_id=query.lookup_id,
            request_digest=hashlib.sha256(request).hexdigest(),
            fact=original.model_dump(mode="json"),
        )
    )
    expected = len(request) + len(response) + len(canonical_json(original.model_dump(mode="json")))
    assert expected > len(canonical_json(original.model_dump(mode="json")))
    assert sql(
        ledger, "SELECT bytes_consumed,bytes_unknown FROM effect_charges WHERE kind='recovery'"
    ) == [(expected, 0)]
    verify_all(ledger)


def test_level4_additive_pins_binding_and_fresh_only(eenv):
    env, ledger = eenv, eenv.ledger
    m, _, _, schema = modules()
    module = import_module("deeptutor.services.responsibility.ledger")
    three, four = module._schema_statements(3), module._schema_statements(4)
    assert four[: len(three)] == three
    assert four[len(three) :] == schema._effect_statements()
    assert (
        hashlib.sha256("\n".join([module._META_SQL, *four]).encode()).hexdigest() == V4_DDL_SHA256
    )
    tables = {r[0] for r in sql(ledger, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(schema.EFFECT_TABLES) <= tables and len(schema.EFFECT_TABLES) == 17
    assert ledger.schema_version == 4
    assert env.effects.receiver_key.get_secret_value() not in repr(env.effects)
    assert ledger.effect_receiver_state().initialized
    verify_all(ledger)
    ledger.close()
    with pytest.raises(module.LedgerError, match="incompatible_store_identity_or_schema"):
        env.make(initialize=False)


def test_permission_request_replay_scoping_and_native_content_charged_once(eenv):
    env = eenv
    item = started(env)
    before = sql(env.ledger, "SELECT * FROM handoff_usage")
    replay = env.ledger.effect_command(item.actor, item.record.responsibility_id, item.command)
    assert replay.duplicate and replay.intent_id == item.result.intent_id
    assert sql(env.ledger, "SELECT * FROM handoff_usage") == before
    alias = item.command.model_copy(update={"command_id": uid()})
    result = env.ledger.effect_command(item.actor, item.record.responsibility_id, alias)
    assert result.intent_id == item.result.intent_id
    stranger = env.actor(env.ledger, "u_bob")
    with pytest.raises(env.m.LedgerError, match="not_found"):
        env.ledger.effect_detail(stranger, item.record.responsibility_id, item.result.intent_id)
    assert sql(env.ledger, "SELECT count(*) FROM effect_intents")[0][0] == 1
    assert sql(env.ledger, "SELECT count(*) FROM effect_permissions")[0][0] == 1
    verify_all(env.ledger)


def test_adoption_closes_preparer_and_replacement_cannot_create_another_action(eenv):
    env = eenv
    item = adopted(env)
    assert item.prepared.closed
    assert not env.ledger.effect_prepare_candidates(8)
    original = env.ledger.effect_prepare_execute(item.worker, item.propose, lease_view={})
    assert original.duplicate and original.result.action_id == item.detail.action.action_id
    changed = item.propose.model_copy(update={"command_id": uid()})
    refused = env.ledger.effect_prepare_execute(item.worker, changed, lease_view={})
    assert refused.result.outcome == "rejected"
    assert sql(env.ledger, "SELECT count(*) FROM effect_actions")[0][0] == 1
    verify_all(env.ledger)


def test_one_time_admission_unknown_slot_survives_control_and_restart(eenv):
    env = eenv
    item = admitted(env)
    assert (
        env.ledger.effect_admit(
            item.actor,
            item.record.responsibility_id,
            item.detail.action.action_id,
            authority=item.authority,
            owner_fence=2,
        )
        is None
    )
    result = env.ledger.execute(item.actor, control(item.record, "cancel"))
    assert result.result.outcome == "applied"
    assert sql(env.ledger, "SELECT slots_held FROM effect_charges WHERE kind='effect'") == [(1,)]
    ledger = env.restart(env.ledger, effects=env.effects)
    env.ledger = ledger
    assert not ledger.effect_ready()
    assert sql(ledger, "SELECT slots_held FROM effect_charges WHERE kind='effect'") == [(1,)]
    verify_all(ledger)


def test_conflicting_stop_restores_slot_after_another_parent_uses_it_and_quarantines_planning(eenv):
    env = eenv
    first = admitted(env)
    one = fact(env, first)
    assert env.ledger.effect_record_evidence(one)
    assert not env.ledger.effect_record_evidence(one)
    second = admitted(env, "u_bob")
    assert env.ledger.effect_record_evidence(fact(env, first, stopped=False))
    inbox = env.ledger.inbox_view(first.actor, "reconciliation", None, False)
    assert [(row.attempt_id, row.outcome, row.stop_state) for row in inbox.items] == [
        (first.admission.attempt_id, "succeeded", "conflicted")
    ]
    payer = sql(
        env.ledger,
        "SELECT slots_held,quarantined FROM effect_combined_payers WHERE payer_id='p_shared'",
    )
    assert payer == [(2, 1)]
    assert sql(env.ledger, "SELECT count(*) FROM effect_budget_incidents")[0][0] == 1
    record, aid = env.parent(env.ledger, "u_alice")
    worker = env.hello(env.ledger, "w_two")
    refused = env.claim(env.ledger, worker, aid, "u_alice")
    assert refused.result.reason == "payer_evidence_conflict"
    assert aid not in {r[0] for r in env.ledger.discover_candidates(100)}
    # An unaffected payer is still eligible before LIMIT.
    other, other_aid = env.parent(env.ledger, "u_carol")
    assert other_aid in {r[0] for r in env.ledger.discover_candidates(1)}
    verify_all(env.ledger)


def test_forged_unbound_and_outcome_only_conflicts_do_not_release_usage(eenv):
    env = eenv
    item = admitted(env)
    signed = fact(env, item)
    assert not env.ledger.effect_record_evidence(signed.model_copy(update={"signature": "0" * 64}))
    assert not env.ledger.effect_record_evidence(fact(env, item, operation_id=uid()))
    assert sql(env.ledger, "SELECT slots_held FROM effect_charges WHERE kind='effect'") == [(1,)]
    assert env.ledger.effect_record_evidence(signed)
    assert env.ledger.effect_record_evidence(fact(env, item, outcome="failed"))
    assert sql(env.ledger, "SELECT outcome,usage_state,stop_state FROM effect_attempts") == [
        ("conflicted", "final", "stopped")
    ]
    assert sql(
        env.ledger,
        "SELECT slots_held,quarantined FROM effect_combined_payers WHERE payer_id='p_shared'",
    ) == [(0, 0)]
    assert sql(env.ledger, "SELECT count(*) FROM effect_budget_incidents") == [(0,)]
    verify_all(env.ledger)


def test_atomic_adoption_and_admission_failures_leave_original_receipt_and_approval(
    eenv, monkeypatch
):
    env = eenv
    item = adopted(env)
    auth = authority(env, item)
    command = envelope(
        "approve",
        intent_id=item.result.intent_id,
        action_id=item.detail.action.action_id,
        digest=item.detail.action.digest,
        approval_id=item.detail.approval.approval_id,
        review_revision=item.detail.approval.review_revision,
        review_context="review",
        **cut(item.record),
    )
    approved = env.ledger.effect_command(
        item.actor, item.record.responsibility_id, command, authority=auth
    )
    assert approved.outcome == "applied"
    item.detail = env.ledger.effect_detail(
        item.actor, item.record.responsibility_id, item.result.intent_id
    )
    auth = authority(env, item)
    original = env.ledger._run

    def fail(query, params=()):
        result = original(query, params)
        if query.startswith("INSERT INTO effect_attempts"):
            raise RuntimeError("test fault")
        return result

    monkeypatch.setattr(env.ledger, "_run", fail)
    with pytest.raises(env.m.LedgerError, match="storage_unavailable"):
        env.ledger.effect_admit(
            item.actor,
            item.record.responsibility_id,
            item.detail.action.action_id,
            authority=auth,
            owner_fence=1,
        )
    monkeypatch.setattr(env.ledger, "_run", original)
    assert sql(env.ledger, "SELECT count(*) FROM effect_attempts") == [(0,)]
    assert sql(env.ledger, "SELECT status FROM effect_approvals") == [("approved",)]
    assert (
        env.ledger.effect_result(item.actor, item.record.responsibility_id, command.command_id)
        == approved
    )
    verify_all(env.ledger)


def test_combined_payer_40_forward_partition_applies_to_every_old_planning_claim_before_limit(eenv):
    env, ledger = eenv, eenv.ledger
    for account in ("u_alice", "u_bob"):
        actor = env.actor(ledger, account)
        record, aid = env.parent(ledger, account)
        worker = env.hello(ledger)
        assert env.claim(ledger, worker, aid, account).result.outcome == "applied"
        assert ledger.execute(actor, control(record, "pause")).result.outcome == "applied"
    # Literal independent oracle: two owner-fenced 16-unit liabilities = 32;
    # the next 16 cannot use the payer's protected eight units.
    assert sql(
        ledger,
        "SELECT fixture_forward,fixture_recovery,slots_held FROM effect_combined_payers WHERE payer_id='p_shared'",
    ) == [(32, 0, 0)]
    _, aid = env.parent(ledger, "u_alice")
    worker = env.hello(ledger)
    refused = env.claim(ledger, worker, aid, "u_alice")
    assert (refused.result.outcome, refused.result.reason) == (
        "rejected",
        "payer_fixture_units_exhausted",
    )
    _, other_aid = env.parent(ledger, "u_carol")
    assert ledger.discover_candidates(1)[0][0] == other_aid
    verify_all(ledger)


def test_recovery_uses_only_original_identity_eight_units_once_and_has_no_forward_attempt_or_slot(
    eenv,
):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    permission_id = item.detail.permission.permission_id
    revoked = envelope(
        "revoke_permission",
        intent_id=item.result.intent_id,
        permission_id=permission_id,
        **cut(item.record),
    )
    assert (
        ledger.effect_command(item.actor, item.record.responsibility_id, revoked).outcome
        == "applied"
    )
    first_id = None
    for number in range(8):
        command = envelope(
            "lookup",
            intent_id=item.result.intent_id,
            action_id=item.admission.action_id,
            **cut(item.record),
        )
        reply = ledger.effect_command(item.actor, item.record.responsibility_id, command)
        assert reply.outcome == "applied", reply
        first_id = first_id or reply.lookup_id
        if number == 0:
            replay = ledger.effect_command(item.actor, item.record.responsibility_id, command)
            assert replay.duplicate and replay.lookup_id == first_id
            assert (
                ledger.effect_lookup_handle(reply.lookup_id).operation_id
                == item.admission.operation_id
            )
        assert ledger.effect_lookup_complete(reply.lookup_id)
    exhausted = ledger.effect_command(
        item.actor,
        item.record.responsibility_id,
        envelope(
            "lookup",
            intent_id=item.result.intent_id,
            action_id=item.admission.action_id,
            **cut(item.record),
        ),
    )
    assert (exhausted.outcome, exhausted.reason) == ("rejected", "parent_recovery_exhausted")
    assert sql(
        ledger,
        "SELECT sum(reserved_attempts),sum(fixture_consumed),sum(slots_held) FROM effect_charges WHERE kind='recovery'",
    ) == [(0, 8, 0)]
    assert sql(ledger, "SELECT slots_held FROM effect_charges WHERE kind='effect'") == [(1,)]
    view = ledger.responsibility_accounting(item.actor, item.record.responsibility_id)
    assert view.protocol_version == "1.1"
    assert next(u for u in view.units if u.unit == "fixture_units").recovery_remaining == "0"
    verify_all(ledger)


def test_request_and_adoption_charge_two_exact_content_copies_and_no_third(eenv):
    env, ledger = eenv, eenv.ledger
    item = adopted(env)
    size = len(sql(ledger, "SELECT canonical_json FROM effect_actions")[0][0].encode())
    view = ledger.responsibility_accounting(item.actor, item.record.responsibility_id)
    assert next(u for u in view.units if u.unit == "bytes").consumed == str(2 * size)
    assert sql(
        ledger,
        "SELECT sum(bytes_consumed),sum(bytes_reserved),sum(bytes_unknown) FROM effect_charges",
    ) == [(2 * size, 0, 0)]
    ledger.effect_prepare_execute(item.worker, item.propose, lease_view={})
    assert sql(ledger, "SELECT sum(bytes_consumed) FROM effect_charges") == [(2 * size,)]
    verify_all(ledger)


def test_stale_current_instance_fence_is_refused_durably_and_cannot_adopt(eenv):
    env, ledger = eenv, eenv.ledger
    item = started(env)
    m, _, _, _ = modules()
    first, second = env.hello(ledger), env.hello(ledger, "w_two")

    def claim():
        return m.EffectPreparationEnvelope(
            command_id=uid(),
            command=dict(operation="claim", intent_id=item.result.intent_id, generation=1),
        )

    old = ledger.effect_prepare_execute(first, claim(), lease_view={})
    old_key = (item.result.intent_id, 1, old.result.preparation_no)
    ledger.effect_close_preparations([old_key], "lease_expired_fenced")
    current = ledger.effect_prepare_execute(second, claim(), lease_view={})
    assert current.result.fence > old.result.fence
    command = m.EffectPreparationEnvelope(
        command_id=uid(),
        command=dict(
            operation="propose",
            intent_id=item.result.intent_id,
            generation=1,
            preparation_no=old.result.preparation_no,
            fence=old.result.fence,
            draft=item.command.command.draft.model_dump(mode="json"),
            fixture_units=1,
        ),
    )
    result = ledger.effect_prepare_execute(first, command, lease_view={})
    assert result.result.outcome == "rejected"
    assert sql(ledger, "SELECT count(*) FROM effect_actions") == [(0,)]
    recovered = ledger.effect_prepare_result(first, command.command_id, lease_view={})
    assert recovered.outcome == "rejected"
    verify_all(ledger)


def test_oversized_preparer_proposal_gets_durable_refusal_not_storage_rollback(eenv):
    env, ledger = eenv, eenv.ledger
    item = started(env)
    m, _, _, _ = modules()
    worker = env.hello(ledger)
    claim = m.EffectPreparationEnvelope(
        command_id=uid(),
        command=dict(operation="claim", intent_id=item.result.intent_id, generation=1),
    )
    claimed = ledger.effect_prepare_execute(worker, claim, lease_view={}).result
    key = (item.result.intent_id, 1, claimed.preparation_no)
    command = m.EffectPreparationEnvelope(
        command_id=uid(),
        command=dict(
            operation="propose",
            intent_id=item.result.intent_id,
            generation=1,
            preparation_no=claimed.preparation_no,
            fence=claimed.fence,
            draft={**item.command.command.draft.model_dump(mode="json"), "body": "x" * 16384},
            fixture_units=1,
        ),
    )
    reply = ledger.effect_prepare_execute(
        worker, command, lease_view={key: LeaseFact(False, 1, None)}
    )
    assert (reply.result.outcome, reply.result.reason) == ("rejected", "invalid_effect_action")
    assert (
        ledger.effect_prepare_result(worker, command.command_id, lease_view={}).reason
        == "invalid_effect_action"
    )
    verify_all(ledger)


def test_fixture_claim_reuses_its_id_after_a_confirmed_deadline_rollback(eenv, monkeypatch):
    ledger = eenv.ledger
    execute = ledger.effect_prepare_execute
    insert = ledger._effects._insert
    claims = []

    def record_claim(worker, envelope, **kwargs):
        if envelope.command.operation == "claim":
            claims.append(envelope.command_id)
        return execute(worker, envelope, **kwargs)

    def interrupt_first_claim(table, values, *args):
        result = insert(table, values, *args)
        if table == "effect_preparations" and len(claims) == 1:
            ledger._run(
                "WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM n "
                "WHERE x<100000000) SELECT sum(x) FROM n"
            )
        return result

    monkeypatch.setattr(ledger, "effect_prepare_execute", record_claim)
    monkeypatch.setattr(ledger._effects, "_insert", interrupt_first_claim)
    adopted(eenv)
    assert len(claims) == 2 and claims[0] == claims[1]
    assert sql(ledger, "SELECT count(*) FROM effect_preparations") == [(1,)]
    assert sql(ledger, "SELECT count(*) FROM effect_charges WHERE kind='preparation'") == [(1,)]
    verify_all(ledger)


@pytest.mark.parametrize(
    ("code", "outcome", "expected_calls"),
    [
        ("transaction_deadline", "not_applied", 2),
        ("transaction_deadline", "unknown", 1),
        ("storage_outcome_unknown", "unknown", 1),
        ("storage_unavailable", "not_applied", 1),
    ],
)
def test_fixture_claim_propagates_other_or_repeated_storage_failures(
    eenv, monkeypatch, code, outcome, expected_calls
):
    calls = []

    def reject(worker, envelope, **kwargs):
        calls.append(envelope.command_id)
        raise eenv.m.LedgerError(code, outcome=outcome)

    monkeypatch.setattr(eenv.ledger, "effect_prepare_execute", reject)
    with pytest.raises(eenv.m.LedgerError, match=code):
        adopted(eenv)
    assert len(calls) == expected_calls and len(set(calls)) == 1


def test_stop_outcome_checks_blocks_new_queries_without_releasing_original_exposure(eenv):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    command = envelope(
        "stop_outcome_checks",
        intent_id=item.result.intent_id,
        permission_id=item.detail.permission.permission_id,
        **cut(item.record),
    )
    assert (
        ledger.effect_command(item.actor, item.record.responsibility_id, command).outcome
        == "applied"
    )
    result = ledger.effect_command(
        item.actor,
        item.record.responsibility_id,
        envelope(
            "lookup",
            intent_id=item.result.intent_id,
            action_id=item.admission.action_id,
            **cut(item.record),
        ),
    )
    assert result.reason == "recovery_permission_not_current"
    assert sql(
        ledger,
        "SELECT fixture_unknown,bytes_unknown,slots_held FROM effect_charges WHERE kind='effect'",
    ) == [(16, 278528, 1)]
    verify_all(ledger)


def test_lookup_existing_qualified_receipt_settles_query_without_duplicate_original_charge(eenv):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    original = fact(env, item)
    assert ledger.effect_record_evidence(original)
    reply = ledger.effect_command(
        item.actor,
        item.record.responsibility_id,
        envelope(
            "lookup",
            intent_id=item.result.intent_id,
            action_id=item.admission.action_id,
            **cut(item.record),
        ),
    )
    assert reply.outcome == "applied"
    assert ledger.effect_lookup_complete(reply.lookup_id, original)
    assert sql(ledger, "SELECT state FROM effect_lookups") == [("completed",)]
    assert sql(ledger, "SELECT count(*) FROM effect_evidence") == [(1,)]
    assert sql(
        ledger, "SELECT fixture_consumed,fixture_unknown FROM effect_charges WHERE kind='effect'"
    ) == [(1, 0)]
    assert sql(
        ledger, "SELECT fixture_consumed,bytes_unknown FROM effect_charges WHERE kind='recovery'"
    ) == [(1, 0)]
    verify_all(ledger)


def test_released_usage_loss_persists_literal_over_limit_truth_and_exact_incident_credit(eenv):
    env, ledger = eenv, eenv.ledger
    first = admitted(env)
    assert ledger.effect_record_evidence(fact(env, first))
    second = admitted(env, "u_bob")
    assert ledger.effect_record_evidence(fact(env, first, fixture_units=30))
    # First: prep1 + known30 + restored15. Second: prep1 + held16.
    assert sql(
        ledger,
        "SELECT fixture_forward,quarantined FROM effect_combined_payers WHERE payer_id='p_shared'",
    ) == [(63, 1)]
    assert sql(ledger, "SELECT fixture_credit FROM effect_budget_incidents") == [(44,)]
    view = ledger.responsibility_accounting(first.actor, first.record.responsibility_id)
    assert next(u for u in view.units if u.unit == "fixture_units").over_limit == "6"
    detail, _, cost = ledger.effect_detail(
        first.actor,
        first.record.responsibility_id,
        first.result.intent_id,
        include_availability=True,
        include_cost=True,
    )
    assert detail.attempt.usage_state == "conflicted"
    assert cost.test_units.model_dump() == {
        "limit": "16",
        "counted": "30",
        "reserved": "0",
        "held": "15",
    }
    verify_all(ledger)


def test_charge_release_requires_matching_immutable_event_and_consumed_approval_is_final(eenv):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    with pytest.raises(sqlite3.IntegrityError):
        ledger._run(
            "UPDATE effect_charges SET fixture_unknown=0,fixture_released=16,revision=revision+1 WHERE kind='effect'"
        )
    with pytest.raises(sqlite3.IntegrityError):
        ledger._run(
            "UPDATE effect_approvals SET session_hash=?,review_revision=review_revision+1 WHERE status='consumed'",
            ("e" * 64,),
        )
    verify_all(ledger)


def test_receiver_fact_count_breach_is_bounded_incident_and_cannot_release(eenv):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    for _ in range(16):
        assert ledger.effect_record_evidence(
            fact(
                env,
                item,
                outcome="unknown",
                fixture_units=None,
                byte_count=None,
                usage_final=False,
                stopped=None,
            )
        )
    assert ledger.effect_record_evidence(fact(env, item))
    assert sql(
        ledger,
        "SELECT fixture_unknown,bytes_unknown,slots_held FROM effect_charges WHERE kind='effect'",
    ) == [(16, 278528, 1)]
    assert sql(ledger, "SELECT reason FROM effect_budget_incidents") == [("fact_bound_exceeded",)]
    assert not ledger.effect_record_evidence(fact(env, item))
    assert sql(ledger, "SELECT count(*) FROM effect_evidence") == [(17,)]
    verify_all(ledger)


def test_lost_witness_invalidates_only_one_approved_unconsumed_review(eenv):
    env, ledger = eenv, eenv.ledger
    first, second = adopted(env), adopted(env, "u_bob")
    for item in (first, second):
        command = envelope(
            "approve",
            intent_id=item.result.intent_id,
            action_id=item.detail.action.action_id,
            digest=item.detail.action.digest,
            approval_id=item.detail.approval.approval_id,
            review_revision=item.detail.approval.review_revision,
            review_context="review",
            **cut(item.record),
        )
        assert (
            ledger.effect_command(
                item.actor, item.record.responsibility_id, command, authority=authority(env, item)
            ).outcome
            == "applied"
        )
    assert ledger.effect_needs_fresh_review(first.detail.action.action_id)
    assert not ledger.effect_needs_fresh_review(first.detail.action.action_id)
    one = ledger.effect_detail(first.actor, first.record.responsibility_id, first.result.intent_id)
    two = ledger.effect_detail(
        second.actor, second.record.responsibility_id, second.result.intent_id
    )
    assert (one.intent.status, one.approval.status, one.approval.review_revision) == (
        "prepared",
        "needs_fresh_review",
        3,
    )
    assert (two.intent.status, two.approval.status, two.approval.review_revision) == (
        "approved",
        "approved",
        2,
    )
    assert [row[0] for row in ledger.effect_ready()] == [second.detail.action.action_id]
    verify_all(ledger)


def test_restart_closes_pending_query_as_unknown_without_refund_or_permanent_pending(eenv):
    env, ledger = eenv, eenv.ledger
    item = admitted(env)
    command = envelope(
        "lookup",
        intent_id=item.result.intent_id,
        action_id=item.admission.action_id,
        **cut(item.record),
    )
    before = ledger.effect_command(item.actor, item.record.responsibility_id, command)
    assert before.outcome == "applied"
    ledger = env.restart(ledger, effects=env.effects)
    env.ledger = ledger
    ledger.effect_restart()
    assert sql(ledger, "SELECT state FROM effect_lookups") == [("unknown",)]
    assert sql(
        ledger, "SELECT fixture_consumed,bytes_unknown FROM effect_charges WHERE kind='recovery'"
    ) == [(1, 16384)]
    assert sql(
        ledger,
        "SELECT fixture_unknown,bytes_unknown,slots_held FROM effect_charges WHERE kind='effect'",
    ) == [(16, 278528, 1)]
    current_actor = env.actor(ledger, "u_alice")
    again = ledger.effect_command(
        current_actor,
        item.record.responsibility_id,
        envelope(
            "lookup",
            intent_id=item.result.intent_id,
            action_id=item.admission.action_id,
            **cut(item.record),
        ),
    )
    assert again.outcome == "applied"
    verify_all(ledger)


def test_preparation_candidate_scan_accepts_history_bound_before_owner_native_filter(eenv):
    env = eenv
    item = started(env)
    assert env.ledger.effect_prepare_candidates(env.limits.history_max) == (
        (item.result.intent_id, "u_alice", "", item.record.responsibility_id, 1),
    )
    with pytest.raises(env.m.LedgerError, match="invalid_discovery_bounds"):
        env.ledger.effect_prepare_candidates(env.limits.history_max + 1)


def test_message_final_handoff_rejects_changed_charge_meter(eenv, monkeypatch):
    ledger = eenv.ledger
    item = admitted(eenv)
    original = (item.actor, item.record.responsibility_id, item.admission, item.authority)
    assert ledger.effect_message_handoff_current(*original)
    accounting = ledger._effects.accounting
    limits = {**accounting.binding.limits, "dispatch_fixture_units": 17}
    monkeypatch.setattr(accounting, "binding", replace(accounting.binding, limits=limits))
    assert not ledger.effect_message_handoff_current(*original)
    assert sql(
        ledger,
        "SELECT source_id, fixture_unknown, revision FROM effect_charges WHERE kind='effect'",
    ) == [(item.admission.attempt_id, 16, 1)]
