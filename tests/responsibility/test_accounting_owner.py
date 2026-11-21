"""Owner integration of whole-parent accounting (schema level 3) on the qualified driver.

The operator's accounting file is read, validated and pinned at start and
re-read on every operation; the owner resolves the payer before each claim.
Lease, sweep and discovery time come from an injected monotonic clock.
"""

import json
import os

import pytest

from tests.responsibility.conftest import accounting_file, accounting_payer, handoff_registration
from tests.responsibility.test_accounting_ledger import w_checkpoint, w_env, w_release
from tests.responsibility.test_handoff_ledger import checkpoint_env, control, envelope
from tests.responsibility.test_handoff_owner import Clock, fingerprint, hello, owner_v
from tests.responsibility.test_owner import actor, admit

ACCOUNTING = "data/system/aven-accounting/accounting.json"


@pytest.fixture
def v3(write_marker, write_registration, write_accounting, require_qualified_storage):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))

    def make(uids=("u_alice",), payers=None):
        marker = write_marker(uids)
        values = json.loads(marker.read_text())
        registration = handoff_registration(values, workers=("w_alpha", "w_beta"))
        write_registration(marker, registration)
        accounting = accounting_file(values, registration, payers)
        write_accounting(marker, accounting)
        return marker, registration, accounting

    return make


async def availability_reason(home, *, enabled=False):
    owner = owner_v(home)
    await owner.start()
    try:
        status = await owner.availability(actor("u_alice"))
        assert owner.accounting_enabled is enabled
        return status.reason
    finally:
        await owner.close()


async def parent(owner, uid):
    record = (await owner.command(actor(uid), admit())).record
    view = await owner.planning_handoff(actor(uid), record.responsibility_id)
    return record, view.assignments[0].assignment_id


async def sweep_done(owner):
    """A due sweep (a worker-budget job) runs after a job and before the next one."""
    for _ in range(2):
        await owner.availability(actor("u_alice"))


def outcome(result):
    return result.outcome, result.reason


@pytest.mark.asyncio
async def test_missing_or_invalid_accounting_file_refuses_start(
    tmp_path, v3, write_marker, write_accounting
):
    from deeptutor.services.responsibility.config import (
        read_accounting,
        read_profile,
        read_registration,
    )
    from deeptutor.services.responsibility.ledger import LedgerError

    lock, store = (
        tmp_path / "data/system/aven" / name for name in ("owner.lock", "responsibilities.sqlite3")
    )
    # Without a registration the file refuses start: there is no level 2 file to extend.
    marker = write_marker(("u_alice",))
    values = json.loads(marker.read_text())
    write_accounting(marker, accounting_file(values, handoff_registration(values)))
    assert await availability_reason(tmp_path) == "accounting_requires_handoff"
    assert not store.exists() and lock.read_bytes() == b""

    marker, registration, data = v3()
    valid = json.dumps(data)
    other = handoff_registration(json.loads(marker.read_text()))
    refusals = (
        (
            '{"profile": "evaluation-v1-accounting", ' + valid[1:],
            "invalid_accounting_file",
        ),  # duplicate key
        (valid.replace('"fixture_units": 48', '"fixture_units": NaN'), "invalid_accounting_file"),
        (
            json.dumps(
                {**data, "parent": {**data["parent"], "fixture_units_recovery_reserve": 40}}
            ),
            "invalid_accounting_file",
        ),
        (
            json.dumps(accounting_file(json.loads(marker.read_text()), other)),
            "accounting_binding_mismatch",
        ),
    )
    for raw, reason in refusals:
        write_accounting(marker, raw)
        assert await availability_reason(tmp_path) == reason
        assert not store.exists() and lock.read_bytes() == b""
    write_accounting(marker, valid)
    if os.name != "nt":
        path = tmp_path / ACCOUNTING
        path.chmod(0o644)
        assert await availability_reason(tmp_path) == "unsupported_storage_path"
        path.chmod(0o600)

    owner = owner_v(tmp_path)
    await owner.start()
    try:
        assert owner.accounting_enabled and owner.worker_protocol == "1.1"
        assert (await owner.worker_hello("w_alpha")).protocol_version == "1.1"
        # Re-read on every operation: a changed file refuses, the same bytes serve again.
        write_accounting(
            marker, {**data, "payers": [accounting_payer("p_shared", "u_alice", fixture_units=49)]}
        )
        with pytest.raises(Exception) as refused:
            await owner.snapshot(actor("u_alice"))
        assert (refused.value.code, refused.value.outcome) == (
            "accounting_binding_mismatch",
            "not_applied",
        )
        write_accounting(marker, valid)
        assert await owner.snapshot(actor("u_alice"))
        _, aid = await parent(owner, "u_alice")
        proof = await hello(owner, "w_beta")
        with pytest.raises(LedgerError, match="worker_protocol_mismatch") as mismatch:
            await owner.worker_command(proof, envelope("claim", aid))
        assert mismatch.value.outcome == "not_applied"
    finally:
        await owner.close()
    profile = read_profile(marker.parent)[0]
    pinned = read_accounting(tmp_path, profile, read_registration(tmp_path, profile))
    assert lock.read_bytes() == (
        b"\0"
        + fingerprint(marker).encode()
        + read_registration(tmp_path, profile).digest.encode()
        + pinned.digest.encode()
    )
    content = lock.read_bytes()
    # A missing, changed or invalid file refuses a later start; the lock tail is untouched.
    for change, reason in (
        (lambda: path.unlink(), "accounting_binding_mismatch"),
        (
            lambda: write_accounting(
                marker, {**data, "attempt": {**data["attempt"], "fixture_units": 17}}
            ),
            "accounting_binding_mismatch",
        ),
        (
            lambda: write_accounting(
                marker, valid.replace('"fixture_units": 16', '"fixture_units": Infinity')
            ),
            "invalid_accounting_file",
        ),
    ):
        change()
        assert await availability_reason(tmp_path) == reason
        assert lock.read_bytes() == content
    write_accounting(marker, valid)
    assert await availability_reason(tmp_path, enabled=True) is None


@pytest.mark.asyncio
async def test_level2_store_lock_tail_protocol_and_receipts_unchanged(
    tmp_path, write_marker, write_registration, write_accounting, require_qualified_storage
):
    from deeptutor.services.responsibility.config import read_profile, read_registration
    from deeptutor.services.responsibility.handoff_models import WorkerProof
    from deeptutor.services.responsibility.ledger import LedgerError

    marker = write_marker(("u_alice",))
    write_registration(
        marker, handoff_registration(json.loads(marker.read_text()), workers=("w_alpha",))
    )
    owner = owner_v(tmp_path)
    await owner.start()
    try:
        assert (
            owner.handoff_enabled
            and not owner.accounting_enabled
            and owner.worker_protocol == "1.0"
        )
        record, aid = await parent(owner, "u_alice")
        result = await owner.worker_hello("w_alpha")
        assert result.protocol_version == "1.0"
        proof = WorkerProof(
            worker_id="w_alpha",
            instance_id=result.instance_id,
            owner_incarnation=result.owner_incarnation,
            sequence=1,
        )
        claimed = await owner.worker_command(proof, envelope("claim", aid))
        assert outcome(claimed) == ("applied", "claimed")
        # No payer is resolved and no report is accepted below level 3.
        with pytest.raises(LedgerError, match="worker_protocol_mismatch") as mismatch:
            await owner.worker_command(proof, w_checkpoint(aid, 1, claimed.fence, 1, 1))
        assert mismatch.value.outcome == "not_applied"
        step = await owner.worker_command(proof, checkpoint_env(aid, 1, claimed.fence, 1))
        released = await owner.worker_command(
            proof, envelope("release", aid, attempt_no=1, fence=claimed.fence)
        )
        assert outcome(step) == ("applied", "checkpoint_recorded") and outcome(released) == (
            "applied",
            "released",
        )
        assert (aid, 1) not in owner._leases.snapshot(owner._monotonic())
        again = await owner.worker_result(proof, released.command_id)
        assert again.model_dump() == {**released.model_dump(), "duplicate": True}
        with pytest.raises(LedgerError, match="accounting_unsupported") as unsupported:
            await owner.accounting(actor("u_alice"), record.responsibility_id)
        assert unsupported.value.outcome == "not_applied"
        # The re-read requires the accounting file to stay absent below level 3.
        write_accounting(marker)
        with pytest.raises(Exception, match="accounting_binding_mismatch"):
            await owner.snapshot(actor("u_alice"))
        (tmp_path / ACCOUNTING).unlink()
        assert await owner.snapshot(actor("u_alice"))
    finally:
        await owner.close()
    lock = marker.with_name("owner.lock")
    profile = read_profile(marker.parent)[0]
    content = (
        b"\0" + fingerprint(marker).encode() + read_registration(tmp_path, profile).digest.encode()
    )
    assert lock.read_bytes() == content
    # An accounting file cannot turn a level 2 home into level 3.
    write_accounting(marker)
    assert await availability_reason(tmp_path) == "accounting_binding_mismatch"
    (tmp_path / ACCOUNTING).unlink()
    owner = owner_v(tmp_path)
    await owner.start()
    try:
        assert owner.handoff_enabled and not owner.accounting_enabled
        assert (
            await owner.planning_handoff(actor("u_alice"), record.responsibility_id)
        ).assignments[0].status == "queued"
    finally:
        await owner.close()
    assert lock.read_bytes() == content


@pytest.mark.asyncio
async def test_level1_accounting_file_appearance_uses_the_startup_refusal(
    tmp_path, write_marker, write_accounting, require_qualified_storage
):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))
    marker = write_marker(("u_alice",))
    values = json.loads(marker.read_text())
    owner = owner_v(tmp_path)
    await owner.start()
    try:
        assert not owner.handoff_enabled and not owner.accounting_enabled
        await owner.snapshot(actor("u_alice"))
        write_accounting(marker, accounting_file(values, handoff_registration(values)))
        with pytest.raises(Exception, match="accounting_requires_handoff"):
            await owner.snapshot(actor("u_alice"))
        (tmp_path / ACCOUNTING).unlink()
        assert await owner.snapshot(actor("u_alice"))
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_scope_revision_does_not_refill_parent_attempt_allowance(tmp_path, v3):
    v3(("u_alice", "u_bob"))
    clock = Clock()
    owner = owner_v(tmp_path, clock=clock)
    await owner.start()
    try:
        record, aid = await parent(owner, "u_alice")
        proof = await hello(owner)
        # Forward test units fit two worst-case attempts, so every attempt is worker closed.
        for number in (1, 2, 3):
            claimed = await owner.worker_command(proof, w_env("claim", aid))
            assert (claimed.outcome, claimed.attempt_no) == ("applied", number)
            await owner.worker_command(proof, w_checkpoint(aid, number, claimed.fence, 1, 1))
            assert outcome(
                await owner.worker_command(proof, w_release(aid, number, claimed.fence, 1))
            ) == (
                "applied",
                "released",
            )
            assert (aid, number) not in owner._leases.snapshot(clock())
        current = (
            await owner.planning_handoff(actor("u_alice"), record.responsibility_id)
        ).assignments[0]
        assert (current.status, current.blocked_reason) == ("blocked", "attempt_limit_reached")
        await owner.command(actor("u_alice"), control(record, "revise"))
        revised = await owner.planning_handoff(actor("u_alice"), record.responsibility_id)
        new = revised.assignments[0].assignment_id
        assert new != aid and revised.assignments[0].status == "queued"
        clock.offset += 0.5
        assert (await owner.worker_discover(proof)).handles == (new,)
        claimed = await owner.worker_command(proof, w_env("claim", new))
        assert (claimed.outcome, claimed.attempt_no) == ("applied", 1)
        await owner.worker_command(proof, w_release(new, 1, claimed.fence, 1))
        # The new scope version's assignment has two tries left, but the parent has none.
        clock.offset += 0.5
        assert (await owner.worker_discover(proof)).handles == ()
        assert outcome(await owner.worker_command(proof, w_env("claim", new))) == (
            "rejected",
            "parent_attempts_exhausted",
        )
        view = await owner.accounting(actor("u_alice"), record.responsibility_id)
        assert [
            (u.unit, u.allowance, u.used, u.in_use_now, u.uncertain, u.remaining)
            for u in view.units
        ][::2] == [
            ("attempts", 4, 4, 0, 0, 0),
            ("fixture_units", 40, 4, 0, 0, 28),
        ]
        assert view.waiting == ("attempts_used_up",) and view.constraint == "own_allowance"
        assert [(a.scope_version, a.attempt_no, a.outcome) for a in view.attempts] == [
            (2, 1, "reported"),
            (1, 3, "reported"),
            (1, 2, "reported"),
            (1, 1, "reported"),
        ]
        assert await owner.accounting(actor("u_bob"), record.responsibility_id) is None
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_discovery_skips_parents_without_forward_capacity_without_receipt_loop(tmp_path, v3):
    v3(
        ("u_alice", "u_bob", "u_none", "u_both"),
        [
            accounting_payer("p_shared", "u_alice", "u_bob", "u_both"),
            accounting_payer("p_solo", "u_both"),
        ],
    )
    clock = Clock()
    owner = owner_v(tmp_path, clock=clock)
    await owner.start()
    try:
        alice, a = await parent(owner, "u_alice")
        bob, b = await parent(owner, "u_bob")
        _, none = await parent(owner, "u_none")
        _, both = await parent(owner, "u_both")
        proof = await hello(owner)
        # The owner resolves each account's payer from the pinned file; no or two payers refuse with a receipt.
        assert (await owner.worker_discover(proof)).handles == (a, b)
        assert outcome(await owner.worker_command(proof, w_env("claim", none))) == (
            "rejected",
            "payer_unresolved",
        )
        assert outcome(await owner.worker_command(proof, w_env("claim", both))) == (
            "rejected",
            "payer_ambiguous",
        )
        # Two silent attempts leave 30 uncertain test units: alice's forward capacity is gone.
        for number in (1, 2):
            claimed = await owner.worker_command(proof, w_env("claim", a))
            assert (claimed.outcome, claimed.attempt_no) == ("applied", number)
            await owner.worker_command(proof, w_checkpoint(a, number, claimed.fence, 1, 1))
            clock.offset += 0.5
            assert (await owner.worker_discover(proof)).handles == ()  # the shared slot is taken
            clock.offset += 31
            await sweep_done(owner)
            assert (a, number) not in owner._leases.snapshot(clock())
            if number == 1:
                clock.offset += 0.5
                assert (await owner.worker_discover(proof)).handles == (
                    a,
                    b,
                )  # the slot is free again
        changes = owner._ledger._connection.total_changes
        for _ in range(20):
            clock.offset += 0.5
            await sweep_done(owner)
            assert (await owner.worker_discover(proof)).handles == (b,)
        assert owner._ledger._connection.total_changes == changes
        assert outcome(await owner.worker_command(proof, w_env("claim", a))) == (
            "rejected",
            "parent_fixture_units_held_unknown",
        )
        view = await owner.accounting(actor("u_alice"), alice.responsibility_id)
        assert [(u.used, u.uncertain, u.remaining) for u in view.units][2] == (2, 30, 0)
        assert view.waiting == ("test_units_uncertain",) and view.constraint == "own_allowance"
        assert [x.outcome for x in view.attempts] == ["stopped_without_full_report"] * 2
        other = await owner.accounting(actor("u_bob"), bob.responsibility_id)
        assert other.waiting == () and [(u.used, u.uncertain) for u in other.units][2] == (0, 0)
        claimed = await owner.worker_command(proof, w_env("claim", b))
        assert outcome(claimed) == ("applied", "claimed") and (b, 1) in owner._leases.snapshot(
            clock()
        )
        # An overrun closes the attempt in the ledger; the owner drops its lease too.
        over = await owner.worker_command(proof, w_checkpoint(b, 1, claimed.fence, 1, 17))
        assert outcome(over) == ("rejected", "overrun_recorded") and (
            b,
            1,
        ) not in owner._leases.snapshot(clock())
    finally:
        await owner.close()
