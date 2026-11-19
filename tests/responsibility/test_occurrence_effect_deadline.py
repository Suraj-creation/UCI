"""Exercise deadline crossings inside the guarded fake receiver handoff."""

import asyncio
from contextlib import contextmanager
from datetime import datetime

import pytest

from deeptutor.services.responsibility import effects_owner
from tests.responsibility.test_effects_ledger import cut, envelope
from tests.responsibility.test_effects_owner import approval, prepared, wait_attempt
from tests.responsibility.test_effects_owner import v4 as v4
from tests.responsibility.test_owner import actor


@pytest.fixture
def wall_clock(monkeypatch):
    class WallClock(datetime):
        fixed = None

        @classmethod
        def now(cls, tz=None):
            return cls.fixed if cls.fixed is not None else datetime.now(tz)

    monkeypatch.setattr(effects_owner, "datetime", WallClock)
    return WallClock


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("clock_kind", "check_number"), [("wall", 1), ("monotonic", 1), ("wall", 2)]
)
async def test_send_rechecks_deadlines_after_notice_validation(
    v4, wall_clock, monkeypatch, clock_kind, check_number
):
    owner, _, monotonic = v4()
    await owner.start()
    try:
        record, detail = await prepared(owner)
        runtime = owner._effects_runtime
        check_notice = owner._ledger.effect_notice_current
        cutoff = None
        checks = 0

        def capture_deadline(admission):
            nonlocal cutoff
            cutoff = datetime.fromisoformat(admission.expires_at)

        def notice_current(intent_id):
            nonlocal checks
            current = check_notice(intent_id)
            checks += 1
            if checks == check_number:
                if clock_kind == "wall":
                    wall_clock.fixed = cutoff
                else:
                    monotonic.offset += 301
            return current

        runtime.after_admission = capture_deadline
        monkeypatch.setattr(owner._ledger, "effect_notice_current", notice_current)
        result = await owner.effect_command(
            actor("u_alice"), record.responsibility_id, approval(record, detail)
        )
        assert result.outcome == "applied"
        final = await wait_attempt(owner, record, detail, outcome="failed")
        assert checks == check_number
        assert final.attempt.observed_invocations == check_number - 1
        assert final.attempt.committed_effects == 0
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_original_lookup_rechecks_recovery_deadline_after_native_access(
    v4, wall_clock, monkeypatch
):
    owner, _, _ = v4()
    proof = actor("u_alice")
    await owner.start()
    try:
        record, detail = await prepared(owner)
        runtime = owner._effects_runtime
        runtime.receiver.scenario = "lost_result"
        approved = await owner.effect_command(
            proof, record.responsibility_id, approval(record, detail)
        )
        assert approved.outcome == "applied"
        original = await wait_attempt(owner, record, detail)
        cutoff = datetime.fromisoformat(detail.permission.recovery_expires_at)
        recheck_access = owner._recheck

        @contextmanager
        def slow_recheck(*args, **kwargs):
            with recheck_access(*args, **kwargs):
                wall_clock.fixed = cutoff
                yield

        def before_lookup(_):
            monkeypatch.setattr(owner, "_recheck", slow_recheck)

        runtime.before_lookup = before_lookup
        command = envelope(
            "lookup",
            intent_id=detail.intent.intent_id,
            action_id=detail.action.action_id,
            **cut(record),
        )
        result = await owner.effect_command(proof, record.responsibility_id, command)
        assert result.outcome == "applied"
        for _ in range(100):
            current = await owner.effect_detail(
                proof, record.responsibility_id, detail.intent.intent_id
            )
            if current.lookups[0].state != "pending":
                break
            await asyncio.sleep(0.025)

        assert current.lookups[0].state == "unknown"
        assert current.attempt.outcome == "unknown"
        assert (
            current.lookups[0].attempt_id
            == current.attempt.attempt_id
            == original.attempt.attempt_id
        )
        assert len(runtime.receiver._operations) == 1
    finally:
        await owner.close()
