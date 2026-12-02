"""Real canonical thread, live session witness, G and detached fake completion."""

import asyncio
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
import threading
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.access import AccessError, ApprovalSession
from deeptutor.services.responsibility.effects_config import REQUIRED_EFFECT_LIMITS
from deeptutor.services.responsibility.effects_models import (
    EffectCommandEnvelope,
    EffectPreparationEnvelope,
)
from tests.responsibility.conftest import accounting_file, handoff_registration
from tests.responsibility.test_effects_ledger import cut, envelope
from tests.responsibility.test_handoff_ledger import control
from tests.responsibility.test_handoff_owner import Clock, FakeAccess, hello, owner_v
from tests.responsibility.test_owner import actor, admit


class SessionAccess(FakeAccess):
    def __init__(self):
        super().__init__()
        self.session_denied = False
        self.approval_scope_override = None
        self.expires = datetime.now(UTC) + timedelta(hours=1)
        self.checks = 0

    @contextmanager
    def current_approval(self, proof, *, write):
        self.checks += 1
        if self.session_denied or datetime.now(UTC) >= self.expires:
            raise AccessError("authentication_required")
        with self.current(proof, write=write) as scope:
            yield ApprovalSession(
                self.approval_scope_override if self.approval_scope_override is not None else scope,
                hashlib.sha256(proof.token.get_secret_value().encode()).hexdigest(),
                self.expires.isoformat(),
            )


@pytest.fixture
def v4(tmp_path, write_marker, write_registration, write_accounting, require_qualified_storage):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, runtime.reason)

    def make():
        marker = write_marker(("u_alice", "u_bob"))
        data = json.loads(marker.read_text())
        registration = handoff_registration(data, workers=("w_alpha", "w_beta"))
        write_registration(marker, registration)
        accounting = accounting_file(data, registration)
        write_accounting(marker, accounting)
        effects = dict(
            profile="evaluation-v1-effects",
            store_id=data["store_id"],
            instance_id=data["instance_id"],
            accounting_digest=hashlib.sha256(
                json.dumps(accounting, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
            receiver=dict(identity=str(uuid4()), key="ab" * 32),
            catalogue_version="fake-effects-v1",
            preparer_worker_ids=["w_alpha", "w_beta"],
            targets=[
                dict(account_id=account, operation=operation, target=target, audience=audience)
                for account in ("u_alice", "u_bob")
                for operation, target, audience in (
                    ("message.send", "test-recipient", "test-audience"),
                    ("document.update", "test-document", None),
                )
            ],
            limits=dict(REQUIRED_EFFECT_LIMITS),
        )
        path = tmp_path / "data/system/aven-effects/effects.json"
        path.parent.mkdir(mode=0o700)
        path.write_text(json.dumps(effects))
        os.chmod(path, 0o600)
        access, clock = SessionAccess(), Clock()
        return owner_v(tmp_path, access=access, clock=clock), access, clock

    return make


async def claimed_preparation(owner, worker=None):
    record = (await owner.command(actor("u_alice"), admit())).record
    expires = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
    request = envelope(
        "request_intent",
        request_id=str(uuid4()),
        permission_name="One exact test message",
        accept_preparation=True,
        forward_expires_at=expires,
        recovery_expires_at=expires,
        draft=dict(
            operation="message.send",
            target="test-recipient",
            audience="test-audience",
            subject="Subject",
            body="Exact content",
        ),
        **cut(record),
    )
    requested = await owner.effect_command(actor("u_alice"), record.responsibility_id, request)
    assert requested.outcome == "applied", requested
    worker = worker or await hello(owner)
    claim_command = EffectPreparationEnvelope(
        command_id=str(uuid4()),
        command=dict(operation="claim", intent_id=requested.intent_id, generation=1),
    )
    claim = await owner.worker_effect_command(worker, claim_command)
    assert claim.outcome == "applied", claim
    return record, requested, worker, claim_command, claim


async def prepared(owner, worker=None):
    record, requested, worker, claim_command, claim = await claimed_preparation(owner, worker)
    proposal = await owner.worker_effect_command(
        worker,
        EffectPreparationEnvelope(
            command_id=str(uuid4()),
            command=dict(
                operation="propose",
                intent_id=requested.intent_id,
                generation=1,
                preparation_no=claim.preparation_no,
                fence=claim.fence,
                draft=claim.draft.model_dump(mode="json"),
                fixture_units=1,
            ),
        ),
    )
    assert proposal.outcome == "applied", proposal
    detail = await owner.effect_detail(
        actor("u_alice"), record.responsibility_id, requested.intent_id
    )
    return record, detail


def approval(record, detail):
    return envelope(
        "approve",
        intent_id=detail.intent.intent_id,
        action_id=detail.action.action_id,
        digest=detail.action.digest,
        approval_id=detail.approval.approval_id,
        review_revision=detail.approval.review_revision,
        review_context=detail.approval.review_context,
        **cut(record),
    )


async def wait_attempt(owner, record, detail, *, outcome=None):
    for _ in range(100):
        result = await owner.effect_detail(
            actor("u_alice"), record.responsibility_id, detail.intent.intent_id
        )
        if result.attempt is not None and (outcome is None or result.attempt.outcome == outcome):
            return result
        await asyncio.sleep(0.025)
    pytest.fail("effect did not reach expected canonical state")


@pytest.mark.asyncio
async def test_approve_once_full_session_rechecks_and_completion_off_owner(v4):
    owner, access, clock = v4()
    await owner.start()
    try:
        assert (await owner.availability(actor("u_alice"))).available
        record, detail = await prepared(owner)
        clock.offset += 31  # Human review no longer depends on a preparer lease.
        gate = threading.Event()
        owner._effects_runtime.receiver.completion_gate = gate
        command = approval(record, detail)
        result = await owner.effect_command(actor("u_alice"), record.responsibility_id, command)
        assert result.outcome == "applied", result
        waiting = await wait_attempt(owner, record, detail)
        assert waiting.attempt.outcome == "unknown"
        assert access.checks >= 4
        paused = await asyncio.wait_for(
            owner.command(actor("u_alice"), control(record, "pause")), timeout=1
        )
        assert paused.outcome == "applied"
        replay = await owner.effect_command(actor("u_alice"), record.responsibility_id, command)
        assert replay.duplicate
        gate.set()
        final = await wait_attempt(owner, record, detail, outcome="succeeded")
        assert final.attempt.observed_invocations == final.attempt.committed_effects == 1
        assert final.parent.state.value == "paused"
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_schema_planning_does_not_consume_the_storage_transaction_deadline(v4, monkeypatch):
    from types import SimpleNamespace

    from deeptutor.services.responsibility import ledger

    owner, *_ = v4()
    elapsed = 0
    statements = ledger._schema_statements

    def plan(level):
        nonlocal elapsed
        elapsed += 2  # The configured SQLite transaction deadline is one second.
        return statements(level)

    monkeypatch.setattr(
        ledger, "time", SimpleNamespace(monotonic=lambda: elapsed, time=ledger.time.time)
    )
    monkeypatch.setattr(ledger, "_schema_statements", plan)
    await owner.start()
    try:
        assert (await owner.command(actor("u_alice"), admit())).outcome == "applied"
    finally:
        await owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "cut_kind", ["control_first", "native_denied", "expiry_after_commit", "scope_after_commit"]
)
async def test_guarded_controls_and_actual_acceptance_freshness(v4, cut_kind):
    owner, access, clock = v4()
    await owner.start()
    try:
        record, detail = await prepared(owner)
        runtime = owner._effects_runtime
        if cut_kind == "expiry_after_commit":
            runtime.after_admission = lambda admission: setattr(access, "session_denied", True)
        elif cut_kind == "scope_after_commit":
            runtime.after_admission = lambda admission: setattr(
                access, "approval_scope_override", object()
            )
        result = await owner.effect_command(
            actor("u_alice"), record.responsibility_id, approval(record, detail)
        )
        assert result.outcome == "applied"
        if cut_kind == "control_first":
            assert (
                await owner.command(actor("u_alice"), control(record, "pause"))
            ).outcome == "applied"
        elif cut_kind == "native_denied":
            access.session_denied = True
        clock.offset += 1
        await owner.snapshot(actor("u_alice"))
        await asyncio.sleep(0.05)
        current = await owner.effect_detail(
            actor("u_alice"), record.responsibility_id, detail.intent.intent_id
        )
        assert not runtime.receiver._operations
        if cut_kind in ("expiry_after_commit", "scope_after_commit"):
            assert current.attempt is not None and current.attempt.outcome == "failed"
            assert current.attempt.observed_invocations == 0
        else:
            assert current.attempt is None
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_restart_without_ram_witness_needs_fresh_review_and_missing_journal_only_blocks_provider(
    v4, tmp_path
):
    owner, access, clock = v4()
    await owner.start()
    record, detail = await prepared(owner)
    runtime = owner._effects_runtime
    # Reserve the finite provider ingress before approval so it cannot dispatch.
    held = runtime.receiver.reserve()
    assert (
        await owner.effect_command(
            actor("u_alice"), record.responsibility_id, approval(record, detail)
        )
    ).outcome == "applied"
    held.close()
    await owner.close()
    next_owner = owner_v(tmp_path, access=access)
    await next_owner.start()
    try:
        current = await next_owner.effect_detail(
            actor("u_alice"), record.responsibility_id, detail.intent.intent_id
        )
        assert current.approval.status == "needs_fresh_review" and current.attempt is None
    finally:
        await next_owner.close()
    journal = tmp_path / "data/system/aven-effects/receiver.jsonl"
    journal.unlink()
    last = owner_v(tmp_path, access=access)
    await last.start()
    try:
        assert (await last.availability(actor("u_alice"))).available
        assert (
            await last.effects(actor("u_alice"), record.responsibility_id)
        ).provider_available is False
        assert not journal.exists()
    finally:
        await last.close()


@pytest.mark.asyncio
async def test_lookup_rechecks_account_at_handoff_and_waits_without_owner_or_receiver_lock(v4):
    owner, access, clock = v4()
    await owner.start()
    try:
        record, detail = await prepared(owner)
        runtime = owner._effects_runtime
        runtime.receiver.scenario = "lost_result"
        assert (
            await owner.effect_command(
                actor("u_alice"), record.responsibility_id, approval(record, detail)
            )
        ).outcome == "applied"
        await wait_attempt(owner, record, detail)
        gate = threading.Event()
        runtime.receiver.lookup_gate = gate
        look = envelope(
            "lookup",
            intent_id=detail.intent.intent_id,
            action_id=detail.action.action_id,
            **cut(record),
        )
        assert (
            await owner.effect_command(actor("u_alice"), record.responsibility_id, look)
        ).outcome == "applied"
        # Lookup completion can be held without retaining the acceptance mutex.
        free = runtime.receiver.reserve()
        assert free is not None
        free.close()
        assert (
            await asyncio.wait_for(owner.command(actor("u_alice"), control(record, "pause")), 1)
        ).outcome == "applied"
        gate.set()
        final = await wait_attempt(owner, record, detail, outcome="succeeded")
        assert final.attempt.committed_effects == 1
        # A newly authorized original query must check current native access
        # after its reservation/commit and before calling the receiver lookup.
        runtime.before_lookup = lambda admission: setattr(access, "denial", "access_denied")
        next_look = envelope(
            "lookup",
            intent_id=detail.intent.intent_id,
            action_id=detail.action.action_id,
            expected_record_version=final.parent.record_version,
            expected_scope_version=final.parent.scope_version,
            expected_control_version=final.parent.control_version,
        )
        result = await owner.effect_command(actor("u_alice"), record.responsibility_id, next_look)
        assert result.outcome == "applied"
        access.denial = None
        for _ in range(80):
            current = await owner.effect_detail(
                actor("u_alice"), record.responsibility_id, detail.intent.intent_id
            )
            query = next(q for q in current.lookups if q.lookup_id == result.lookup_id)
            if query.state == "unknown":
                break
            await asyncio.sleep(0.025)
        assert query.state == "unknown"
        assert final.attempt.observed_invocations == 1
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_invalidated_approval_drops_original_session_witness_and_fresh_review_does_not_leak_slots(
    v4,
):
    owner, access, clock = v4()
    await owner.start()
    held = None
    try:
        record, detail = await prepared(owner)
        runtime = owner._effects_runtime
        held = runtime.receiver.reserve()
        for _ in range(5):
            result = await owner.effect_command(
                actor("u_alice"), record.responsibility_id, approval(record, detail)
            )
            assert result.outcome == "applied", result
            assert len(runtime._witnesses) == 1
            record = (await owner.command(actor("u_alice"), control(record, "pause"))).record
            assert (
                not runtime._witnesses
            )  # Explicit invalidation removes the RAM proof immediately.
            record = (await owner.command(actor("u_alice"), control(record, "resume"))).record
            renewed = await owner.effect_command(
                actor("u_alice"),
                record.responsibility_id,
                envelope(
                    "renew_review",
                    intent_id=detail.intent.intent_id,
                    action_id=detail.action.action_id,
                    **cut(record),
                ),
            )
            assert renewed.outcome == "applied"
            detail = await owner.effect_detail(
                actor("u_alice"), record.responsibility_id, detail.intent.intent_id
            )
        assert not runtime.receiver._operations
    finally:
        if held is not None:
            held.close()
        await owner.close()


@pytest.mark.asyncio
async def test_witness_capacity_counts_active_approvals_and_original_capacity_refusal_stays_refused(
    v4,
):
    owner, access, clock = v4()
    await owner.start()
    held = None
    try:
        runtime = owner._effects_runtime
        held = runtime.receiver.reserve()
        worker = await hello(owner)
        active = []
        for _ in range(4):
            record, detail = await prepared(owner, worker)
            result = await owner.effect_command(
                actor("u_alice"), record.responsibility_id, approval(record, detail)
            )
            assert result.outcome == "applied", result
            active.append((record, detail))
        record, detail = await prepared(owner, worker)
        refused_command = approval(record, detail)
        refused = await owner.effect_command(
            actor("u_alice"), record.responsibility_id, refused_command
        )
        assert refused.reason == "approval_capacity" and refused.outcome == "rejected"
        assert (
            await owner.effect_result(
                actor("u_alice"), record.responsibility_id, refused_command.command_id
            )
        ) == refused
        first, _ = active[0]
        await owner.command(actor("u_alice"), control(first, "cancel"))
        assert len(runtime._witnesses) == 3
        assert (
            await owner.effect_command(actor("u_alice"), record.responsibility_id, refused_command)
        ).reason == "approval_capacity"
        fresh = await owner.effect_command(
            actor("u_alice"), record.responsibility_id, approval(record, detail)
        )
        assert fresh.outcome == "applied" and len(runtime._witnesses) == 4
    finally:
        if held is not None:
            held.close()
        await owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ["replay", "result"])
@pytest.mark.parametrize("denial", ["access_denied", "native_source_unavailable"])
async def test_preparation_original_recovery_never_releases_input_without_current_native_access(
    v4, endpoint, denial
):
    owner, access, clock = v4()
    await owner.start()
    try:
        record, requested, worker, command, claim = await claimed_preparation(owner)
        assert claim.draft is not None
        access.denial = denial

        async def recover():
            return (
                await owner.worker_effect_command(worker, command)
                if endpoint == "replay"
                else await owner.worker_effect_result(worker, command.command_id)
            )

        if denial == "native_source_unavailable":
            with pytest.raises(Exception) as error:
                await recover()
            assert error.value.code == "native_source_unavailable"
        else:
            original = await recover()
            assert original.duplicate and original.draft is None and original.lease_ms is None
            access.denial = None
            assert (await recover()).draft is None
            with pytest.raises(Exception):
                from deeptutor.services.responsibility.effects_models import EffectPreparationRenew

                await owner.worker_effect_renew(
                    worker,
                    EffectPreparationRenew(
                        intent_id=claim.intent_id,
                        generation=claim.generation,
                        preparation_no=claim.preparation_no,
                        fence=claim.fence,
                    ),
                )
        assert not owner._effects_runtime.receiver._operations
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_monotonic_witness_never_exceeds_five_minutes_after_wall_rollback(v4, monkeypatch):
    import deeptutor.services.responsibility.effects_owner as runtime_module

    owner, access, clock = v4()
    await owner.start()
    held = None
    try:
        record, detail = await prepared(owner)
        held = owner._effects_runtime.receiver.reserve()

        class Backward(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime.now(tz) - timedelta(hours=1)

        monkeypatch.setattr(runtime_module, "datetime", Backward)
        assert (
            await owner.effect_command(
                actor("u_alice"), record.responsibility_id, approval(record, detail)
            )
        ).outcome == "applied"
        witness = next(iter(owner._effects_runtime._witnesses.values()))
        assert 0 < witness.deadline - clock() <= 300
        clock.offset += 301
        await owner.snapshot(actor("u_alice"))
        await asyncio.sleep(0.05)
        current = await owner.effect_detail(
            actor("u_alice"), record.responsibility_id, detail.intent.intent_id
        )
        assert current.approval.status == "needs_fresh_review" and current.attempt is None
    finally:
        if held is not None:
            held.close()
        await owner.close()


@pytest.mark.asyncio
async def test_expired_witness_retires_when_outbound_text_is_withheld(v4, monkeypatch):
    from deeptutor.services.responsibility import effects_store

    owner, _, clock = v4()
    await owner.start()
    runtime = owner._effects_runtime
    held = runtime.receiver.reserve()
    try:
        record, detail = await prepared(owner)
        proof = actor("u_alice")
        rid = record.responsibility_id
        approved = await owner.effect_command(proof, rid, approval(record, detail))
        assert approved.outcome == "applied"
        monkeypatch.setattr(
            effects_store, "outbound_content_refusal", lambda _: "outbound_content_refused"
        )
        after_review = (
            datetime.fromisoformat(detail.approval.expires_at) + timedelta(seconds=1)
        ).isoformat()
        monkeypatch.setattr(owner._ledger._effects, "_now", lambda: after_review)
        clock.offset += 301
        for _ in range(40):
            current = await owner.effect_detail(proof, rid, detail.intent.intent_id)
            if current.approval.status == "needs_fresh_review":
                break
            await asyncio.sleep(0.025)
        assert current.action is None and current.attempt is None
        assert current.approval.status == "needs_fresh_review"
        assert not runtime.receiver._operations
    finally:
        held.close()
        await owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("phase", ["after_commit", "after_invocation"])
async def test_final_permit_rechecks_withdrawn_base_profile(v4, tmp_path, phase):
    owner, access, clock = v4()
    await owner.start()
    marker = tmp_path / "data/system/aven/evaluation.json"
    original = marker.read_bytes()
    try:
        record, detail = await prepared(owner)
        runtime = owner._effects_runtime

        def withdraw(*_):
            data = json.loads(original)
            data["synthetic_uids"] = ["u_bob"]
            marker.write_text(json.dumps(data))

        if phase == "after_commit":
            runtime.after_admission = withdraw
        else:
            append = runtime.receiver._append

            def appended(value, **kwargs):
                result = append(value, **kwargs)
                if value["kind"] == "invocation":
                    withdraw()
                return result

            runtime.receiver._append = appended
        assert (
            await owner.effect_command(
                actor("u_alice"), record.responsibility_id, approval(record, detail)
            )
        ).outcome == "applied"
        await asyncio.sleep(0.7)
        assert (
            sum(
                op["fact"].committed_effects if op["fact"] else 0
                for op in runtime.receiver._operations.values()
            )
            == 0
        )
        marker.write_bytes(original)
        final = await wait_attempt(owner, record, detail, outcome="failed")
        assert final.attempt.observed_invocations == (0 if phase == "after_commit" else 1)
    finally:
        marker.write_bytes(original)
        await owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["receiver_unavailable", "profile_withdrawn"])
async def test_postcommit_lookup_failure_finishes_unknown_without_restart(v4, tmp_path, failure):
    owner, access, clock = v4()
    await owner.start()
    marker = tmp_path / "data/system/aven/evaluation.json"
    original = marker.read_bytes()
    try:
        record, detail = await prepared(owner)
        runtime = owner._effects_runtime
        runtime.receiver.scenario = "lost_result"
        assert (
            await owner.effect_command(
                actor("u_alice"), record.responsibility_id, approval(record, detail)
            )
        ).outcome == "applied"
        await wait_attempt(owner, record, detail)
        if failure == "receiver_unavailable":
            runtime.before_lookup = lambda _: setattr(runtime.receiver, "_available", False)
        else:

            def withdraw(_):
                data = json.loads(original)
                data["initialization"] = "pending"
                marker.write_text(json.dumps(data))

            runtime.before_lookup = withdraw
        requested = await owner.effect_command(
            actor("u_alice"),
            record.responsibility_id,
            envelope(
                "lookup",
                intent_id=detail.intent.intent_id,
                action_id=detail.action.action_id,
                **cut(record),
            ),
        )
        assert requested.outcome == "applied"
        marker.write_bytes(original)
        for _ in range(80):
            current = await owner.effect_detail(
                actor("u_alice"), record.responsibility_id, detail.intent.intent_id
            )
            if current.lookups and current.lookups[-1].state == "unknown":
                break
            await asyncio.sleep(0.025)
        assert current.lookups[-1].state == "unknown" and current.attempt.outcome == "unknown"
        if failure == "receiver_unavailable":
            assert not (
                await owner.effects(actor("u_alice"), record.responsibility_id)
            ).provider_available
        assert sum(op["invocations"] for op in runtime.receiver._operations.values()) == 1
    finally:
        marker.write_bytes(original)
        await owner.close()


@pytest.mark.asyncio
async def test_queued_native_reads_precede_due_forward_handoff(v4):
    owner, access, clock = v4()
    await owner.start()
    release = threading.Event()
    tasks = []
    try:
        record, detail = await prepared(owner)
        finished = []
        original = owner._perform

        def perform(job):
            original(job)
            if getattr(job, "action", None) == "snapshot":
                finished.append("read")

        owner._perform = perform
        ordered = []
        owner._effects_runtime.after_admission = lambda _: ordered.append(len(finished))
        entered = threading.Event()
        access.block = entered, release
        decision = asyncio.create_task(
            owner.effect_command(
                actor("u_alice"), record.responsibility_id, approval(record, detail)
            )
        )
        tasks.append(decision)
        assert await asyncio.to_thread(entered.wait, 3)
        reads = [asyncio.create_task(owner.snapshot(actor("u_alice"))) for _ in range(2)]
        tasks.extend(reads)
        for _ in range(1000):
            if owner._queue.qsize() >= 2:
                break
            await asyncio.sleep(0)
        assert owner._queue.qsize() >= 2
        clock.offset += 1
        release.set()
        await asyncio.gather(*tasks)
        await wait_attempt(owner, record, detail, outcome="succeeded")
        assert ordered == [2]
    finally:
        release.set()
        await asyncio.gather(*tasks, return_exceptions=True)
        await owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "closure", ["adopt", "release", "denied_replay", "denied_result", "expired"]
)
async def test_worker_closure_drops_exact_preparation_lease_before_any_human_write(v4, closure):
    owner, access, clock = v4()
    await owner.start()
    try:
        record, requested, worker, claim_command, claim = await claimed_preparation(owner)
        runtime = owner._effects_runtime
        key = (requested.intent_id, 1, claim.preparation_no)
        assert key in runtime.preparations.snapshot(clock())
        fields = dict(
            intent_id=requested.intent_id,
            generation=1,
            preparation_no=claim.preparation_no,
            fence=claim.fence,
        )
        if closure == "adopt":
            await owner.worker_effect_command(
                worker,
                EffectPreparationEnvelope(
                    command_id=str(uuid4()),
                    command=dict(
                        operation="propose",
                        **fields,
                        draft=claim.draft.model_dump(mode="json"),
                        fixture_units=1,
                    ),
                ),
            )
        elif closure == "release":
            await owner.worker_effect_command(
                worker,
                EffectPreparationEnvelope(
                    command_id=str(uuid4()),
                    command=dict(operation="release", **fields, fixture_units=0),
                ),
            )
        elif closure.startswith("denied"):
            access.denial = "access_denied"
            if closure == "denied_replay":
                await owner.worker_effect_command(worker, claim_command)
            else:
                await owner.worker_effect_result(worker, claim_command.command_id)
        else:
            clock.offset += 31
            # A native read is permitted, but no human mutation/sync cleanup is
            # used to hide a wrong lease key returned by the expiry closure.
            await owner.snapshot(actor("u_alice"))
            await owner.snapshot(actor("u_alice"))
        assert key not in runtime.preparations.snapshot(clock())
        assert not runtime.preparations.snapshot(clock())
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_sustained_priority_controls_have_one_coalesced_wakeup_and_reads_resume(v4):
    import queue

    owner, access, clock = v4()
    await owner.start()
    completed, permission = queue.SimpleQueue(), threading.Semaphore(0)
    stopping, task = threading.Event(), None
    original = owner._perform

    def perform(job):
        original(job)
        if getattr(job, "action", None) == "execute" and not stopping.is_set():
            completed.put(True)
            assert permission.acquire(timeout=5)

    try:
        record = (await owner.command(actor("u_alice"), admit())).record
        owner._perform = perform
        task = asyncio.create_task(owner.command(actor("u_alice"), control(record, "pause")))
        for number in range(70):
            await asyncio.to_thread(completed.get, True, 5)
            await task
            assert owner._queue.qsize() <= 1  # Jobs may be recycled; wakeups cannot accumulate.
            if number < 69:
                task = asyncio.create_task(
                    owner.command(actor("u_alice"), control(record, "pause"))
                )
                for _ in range(1000):
                    if not owner._control_queue.empty():
                        break
                    await asyncio.sleep(0)
                assert not owner._control_queue.empty()
            permission.release()
        owner._perform = original
        assert await asyncio.wait_for(owner.snapshot(actor("u_alice")), 1)
    finally:
        stopping.set()
        permission.release()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)
        await owner.close()
