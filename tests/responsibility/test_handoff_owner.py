"""Owner integration of the planner handoff on the qualified driver.

A fake native access stands in for the container (test_handoff_access.py runs
the real one). Lease, sweep and discovery time come from an injected monotonic
clock; queue deadlines and transaction budgets stay on real time.
"""

import asyncio
from contextlib import contextmanager
import json
import threading
import time
from uuid import uuid4

import pytest

from tests.responsibility.conftest import handoff_registration
from tests.responsibility.test_handoff_ledger import checkpoint_env, control, envelope
from tests.responsibility.test_owner import ScopedAccess, actor, admit
from tests.responsibility.test_runtime_profile import owner_for


class Clock:
    """Real monotonic time plus a test-controlled offset."""

    def __init__(self):
        self.offset = 0.0

    def __call__(self):
        return time.monotonic() + self.offset


class FakeAccess(ScopedAccess):
    """Slice 1 `current` plus a token-free `current_account` with injectable faults."""

    def __init__(self):
        self.denial = None
        self.block = None
        self.calls = []

    @contextmanager
    def current(self, proof, *, write):
        if self.block is not None:
            entered, release = self.block
            self.block = None
            entered.set()
            assert release.wait(10)
        yield proof.trusted_scope

    @contextmanager
    def current_account(self, account_id, workspace_id, *, write):
        from deeptutor.services.responsibility.access import AccessError

        self.calls.append((account_id, workspace_id, write))
        if self.denial:
            raise AccessError(self.denial)
        yield


@pytest.fixture
def v2(tmp_path, write_marker, write_registration, require_qualified_storage):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))

    def make(uids=("u_one",)):
        marker = write_marker(uids)
        data = handoff_registration(json.loads(marker.read_text()), workers=("w_alpha", "w_beta"))
        write_registration(marker, data)
        return marker, data

    return make


def owner_v(tmp_path, *, mode="evaluation", access=None, clock=None):
    owner = owner_for(tmp_path, mode=mode, access=access or FakeAccess())
    owner._monotonic = clock or Clock()
    return owner


async def hello(owner, worker_id="w_alpha"):
    from deeptutor.services.responsibility.handoff_models import WorkerProof

    result = await owner.worker_hello(worker_id)
    return WorkerProof(
        worker_id=worker_id,
        instance_id=result.instance_id,
        owner_incarnation=result.owner_incarnation,
        sequence=1,
    )


async def admitted(owner, uid="u_one"):
    record = (await owner.command(actor(uid), admit())).record
    view = await owner.planning_handoff(actor(uid), record.responsibility_id)
    return record, view.assignments[0].assignment_id


def claim(assignment_id, command_id=None):
    return envelope("claim", assignment_id, command_id)


async def view_of(owner, record, uid="u_one"):
    return (await owner.planning_handoff(actor(uid), record.responsibility_id)).assignments[0]


def fingerprint(marker):
    from deeptutor.services.responsibility.config import read_profile

    return read_profile(marker.parent)[0].authority.evaluation_profile_fingerprint


# Start, lock binding and the per-operation re-read


@pytest.mark.asyncio
async def test_v1_owner_lock_is_unchanged_and_refuses_trailing_bytes(tmp_path, write_marker):
    from deeptutor.services.responsibility.owner import OwnerError

    marker = write_marker()
    owner = owner_for(tmp_path, access=ScopedAccess())
    await owner.start()
    try:
        assert (await owner.availability(actor())).available
        assert not owner.handoff_enabled and owner.handoff_binding() is None
        with pytest.raises(OwnerError, match="handoff_unsupported"):
            await owner.worker_hello("w_alpha")
        with pytest.raises(Exception, match="handoff_unsupported"):
            await owner.planning_handoff(actor(), str(uuid4()))
    finally:
        await owner.close()
    lock = marker.with_name("owner.lock")
    assert lock.read_bytes() == b"\0" + fingerprint(marker).encode()
    with lock.open("ab") as stream:
        stream.write(b"x")
    later = owner_for(tmp_path, access=ScopedAccess())
    await later.start()
    assert (await later.availability(actor())).reason == "profile_binding_mismatch"
    await later.close()


@pytest.mark.asyncio
async def test_v2_owner_lock_binds_registration_digest_after_fingerprint(tmp_path, v2):
    from deeptutor.services.responsibility.config import read_profile, read_registration

    marker, data = v2()
    owner = owner_v(tmp_path)
    await owner.start()
    try:
        assert (await owner.availability(actor())).available and owner.handoff_enabled
        binding = owner.handoff_binding()
        expected = read_registration(tmp_path, read_profile(marker.parent)[0])
        assert binding == expected and binding.listener_port == data["listener_port"]
        assert binding.secrets == expected.secrets
    finally:
        await owner.close()
    lock = marker.with_name("owner.lock")
    content = lock.read_bytes()
    assert content == b"\0" + fingerprint(marker).encode() + expected.digest.encode()
    again = owner_v(tmp_path)
    await again.start()
    try:
        assert (await again.availability(actor())).available and again.handoff_enabled
    finally:
        await again.close()
    assert lock.read_bytes() == content


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["changed", "missing"])
async def test_changed_or_missing_registration_refuses_start(
    tmp_path, v2, write_registration, change
):
    marker, data = v2()
    owner = owner_v(tmp_path)
    await owner.start()
    await owner.close()
    path = tmp_path / "data/system/aven-handoff/registration.json"
    if change == "missing":
        path.unlink()
    else:
        write_registration(marker, {**data, "listener_port": data["listener_port"] + 1})
    later = owner_v(tmp_path)
    await later.start()
    try:
        status = await later.availability(actor())
        assert not status.available and status.reason == "handoff_registration_mismatch"
        assert not later.handoff_enabled
    finally:
        await later.close()


@pytest.mark.asyncio
async def test_registration_present_for_v1_store_refuses_start(
    tmp_path, write_marker, write_registration, require_qualified_storage
):
    marker = write_marker()
    owner = owner_for(tmp_path, access=ScopedAccess())
    await owner.start()
    await owner.close()
    write_registration(marker)
    later = owner_for(tmp_path, access=ScopedAccess())
    await later.start()
    try:
        status = await later.availability(actor())
        assert not status.available and status.reason == "handoff_registration_mismatch"
    finally:
        await later.close()


@pytest.mark.asyncio
async def test_per_operation_reread_refuses_after_registration_change(
    tmp_path, v2, write_registration
):
    from deeptutor.services.responsibility.config import ProfileError

    marker, data = v2()
    path = tmp_path / "data/system/aven-handoff/registration.json"
    original = path.read_bytes()
    owner = owner_v(tmp_path)
    await owner.start()
    try:
        proof = await hello(owner)
        write_registration(marker, {**data, "workers": data["workers"][:1]})
        for call in (
            owner.worker_hello("w_alpha"),
            owner.worker_discover(proof),
            owner.snapshot(actor()),
        ):
            with pytest.raises((ProfileError, Exception)) as refused:
                await call
            assert (refused.value.code, refused.value.outcome) == (
                "handoff_registration_mismatch",
                "not_applied",
            )
        path.unlink()
        with pytest.raises(Exception, match="handoff_registration_mismatch"):
            await owner.snapshot(actor())
        path.write_bytes(original)
        path.chmod(0o600)
        assert await owner.snapshot(actor())
        assert (await owner.worker_discover(proof)).handles == ()
    finally:
        await owner.close()
    # A version 1 owner requires the file to stay absent on every operation.
    second = tmp_path / "v1"
    second.mkdir()
    from tests.responsibility.conftest import evaluation_marker

    (second / "data/system/aven").mkdir(parents=True)
    (second / "data/system/aven/evaluation.json").write_text(
        json.dumps(evaluation_marker(["u_one"]))
    )
    v1 = owner_for(second, access=ScopedAccess())
    await v1.start()
    try:
        assert await v1.snapshot(actor())
        target = second / "data/system/aven-handoff"
        target.mkdir(mode=0o700)
        (target / "registration.json").write_bytes(original)
        with pytest.raises(Exception, match="handoff_registration_mismatch"):
            await v1.snapshot(actor())
        (target / "registration.json").unlink()
        assert await v1.snapshot(actor())
    finally:
        await v1.close()


@pytest.mark.asyncio
async def test_worker_and_user_principals_cannot_cross_ports(tmp_path, v2):
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.responsibility.owner import OwnerError

    v2()
    owner = owner_v(tmp_path)
    await owner.start()
    try:
        record, aid = await admitted(owner)
        proof = await hello(owner)
        with pytest.raises(AccessError, match="authentication_required"):
            await owner.command(proof, control(record, "pause"))
        with pytest.raises(AccessError, match="authentication_required"):
            await owner.planning_handoff(proof, record.responsibility_id)
        for call in (
            owner.worker_command(actor(), claim(aid)),
            owner.worker_discover(actor()),
            owner.worker_renew(actor(), None),
        ):
            with pytest.raises(OwnerError, match="worker_credential_required"):
                await call
        with pytest.raises(OwnerError, match="worker_credential_required"):
            await owner.worker_hello("w_unregistered")
        assert (await view_of(owner, record)).status == "queued"
    finally:
        await owner.close()


# Startup closure and readiness


@pytest.mark.asyncio
async def test_startup_closure_commits_before_handoff_ready(tmp_path, v2, monkeypatch):
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import OwnerError

    v2()
    first = owner_v(tmp_path)
    await first.start()
    try:
        record, aid = await admitted(first)
        proof = await hello(first)
        assert (await first.worker_command(proof, claim(aid))).outcome == "applied"
    finally:
        await first.close()
    entered, release = threading.Event(), threading.Event()
    original = SQLiteLedger.close_restart_attempts

    def gated(self, incarnation):
        entered.set()
        assert release.wait(10)
        return original(self, incarnation)

    monkeypatch.setattr(SQLiteLedger, "close_restart_attempts", gated)
    second = owner_v(tmp_path)
    starting = asyncio.create_task(second.start())
    try:
        assert await asyncio.to_thread(entered.wait, 5)
        assert not second.handoff_enabled and second.handoff_binding() is None
        with pytest.raises(OwnerError, match="handoff_starting") as refused:
            await second.worker_hello("w_alpha")
        assert refused.value.outcome == "not_applied"
        release.set()
        await starting
        assert second.handoff_enabled
        current = await view_of(second, record)
        assert current.status == "queued" and current.ownership == "absent"
        assert [(a.status, a.close_basis) for a in current.attempts] == [
            ("interrupted", "owner_restart")
        ]
        stale = proof.model_copy(update={"sequence": 2})
        with pytest.raises(OwnerError, match="stale_incarnation"):
            await second.worker_command(stale, claim(aid))
        fresh = await hello(second)
        result = await second.worker_command(fresh, claim(aid))
        assert (result.outcome, result.attempt_no, result.fence) == ("applied", 2, 3)
    finally:
        release.set()
        await asyncio.gather(starting, return_exceptions=True)
        await second.close()


@pytest.mark.asyncio
async def test_read_only_start_skips_closure_and_reports_unknown(tmp_path, v2, monkeypatch):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    v2()
    first = owner_v(tmp_path)
    await first.start()
    try:
        record, aid = await admitted(first)
        proof = await hello(first)
        await first.worker_command(proof, claim(aid))
    finally:
        await first.close()
    calls = []
    for name in ("close_restart_attempts", "sweep_expired"):
        original = getattr(SQLiteLedger, name)
        monkeypatch.setattr(
            SQLiteLedger,
            name,
            lambda self, *a, _o=original, _n=name, **k: calls.append(_n) or _o(self, *a, **k),
        )
    clock = Clock()
    inspection = owner_v(tmp_path, mode="inspection", clock=clock)
    await inspection.start()
    try:
        assert inspection.handoff_enabled
        current = await view_of(inspection, record)
        assert current.status == "active" and current.ownership == "unknown"
        assert current.attempts[0].status == "open"
        clock.offset += 120
        await inspection.availability(actor())
        assert (await view_of(inspection, record)).ownership == "unknown"
        for call in (inspection.worker_hello("w_alpha"),):
            with pytest.raises(Exception, match="read_only"):
                await call
    finally:
        await inspection.close()
    assert calls == []


@pytest.mark.asyncio
async def test_restart_never_resumes_paused_or_cancelled_assignment(tmp_path, v2):
    v2()
    first = owner_v(tmp_path)
    await first.start()
    try:
        paused, _ = await admitted(first)
        cancelled, aid = await admitted(first)
        proof = await hello(first)
        await first.worker_command(proof, claim(aid))
        await first.command(actor(), control(paused, "pause"))
        await first.command(actor(), control(cancelled, "cancel"))
    finally:
        await first.close()
    second = owner_v(tmp_path)
    await second.start()
    try:
        one, two = await view_of(second, paused), await view_of(second, cancelled)
        assert (one.status, one.blocked_reason) == ("blocked", "parent_not_eligible")
        assert (two.status, two.attempts[0].close_basis) == ("cancelled", "owner_control")
        proof = await hello(second)
        assert (await second.worker_discover(proof)).handles == ()
    finally:
        await second.close()


# Worker budget, deadline, sweep, discovery and leases


@pytest.mark.asyncio
async def test_worker_jobs_capped_at_one_and_never_consume_user_slots(tmp_path, v2, monkeypatch):
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import OwnerError

    uids = ["u_" + str(i) for i in range(9)]
    v2(uids)
    owner = owner_v(tmp_path)
    await owner.start()
    entered, release = threading.Event(), threading.Event()
    original = SQLiteLedger.discover_candidates

    def held(self, limit):
        entered.set()
        assert release.wait(10)
        return original(self, limit)

    tasks = []
    try:
        proof = await hello(owner)
        monkeypatch.setattr(SQLiteLedger, "discover_candidates", held)
        running = asyncio.create_task(owner.worker_discover(proof))
        assert await asyncio.to_thread(entered.wait, 3)
        for call in (owner.worker_hello("w_beta"), owner.worker_discover(proof)):
            with pytest.raises(OwnerError, match="worker_busy") as busy:
                await call
            assert busy.value.outcome == "not_applied"
        assert owner._pending == 0
        # Slice 1 user capacity is exactly as without a worker job.
        for uid in uids[:6]:
            tasks.extend(asyncio.create_task(owner.snapshot(actor(uid))) for _ in range(4))
        await asyncio.sleep(0)
        with pytest.raises(OwnerError, match="queue_full"):
            await owner.snapshot(actor(uids[6]))
        cid = admit().command_id
        for uid in uids[6:8]:
            tasks.extend(asyncio.create_task(owner.get_command(actor(uid), cid)) for _ in range(4))
        await asyncio.sleep(0)
        with pytest.raises(OwnerError, match="queue_full"):
            await owner.get_command(actor(uids[8]), cid)
        release.set()
        assert (await running).handles == ()
        await asyncio.gather(*tasks)
        assert owner._worker_pending == 0
    finally:
        release.set()
        await asyncio.gather(*tasks, return_exceptions=True)
        await owner.close()


@pytest.mark.asyncio
async def test_worker_transaction_deadline_is_250_ms(tmp_path, v2, monkeypatch):
    from deeptutor.services.responsibility.ledger import LedgerError, SQLiteLedger

    v2()
    owner = owner_v(tmp_path)
    await owner.start()
    budgets = []
    transaction = SQLiteLedger._transaction
    capacity = SQLiteLedger._handoff_capacity
    delay = {"s": 0.0}

    def recording(self, *, write, budget_ms=None):
        budgets.append((write, budget_ms))
        return transaction(self, write=write, budget_ms=budget_ms)

    def slow(self):
        capacity(self)
        time.sleep(delay["s"])

    try:
        record, aid = await admitted(owner)
        monkeypatch.setattr(SQLiteLedger, "_transaction", recording)
        monkeypatch.setattr(SQLiteLedger, "_handoff_capacity", slow)
        proof = await hello(owner)
        assert (True, 250) in budgets
        budgets.clear()
        delay["s"] = 0.3
        late = claim(aid)
        with pytest.raises(LedgerError) as refused:
            await owner.worker_command(proof, late)
        assert (refused.value.code, refused.value.outcome) == (
            "transaction_deadline",
            "not_applied",
        )
        assert (True, 250) in budgets
        with pytest.raises(Exception) as missing:
            await owner.worker_result(proof, late.command_id)
        assert (missing.value.code, missing.value.outcome) == ("original_unresolved", "unknown")
        assert (await view_of(owner, record)).status == "queued"
        delay["s"] = 0.15
        assert (await owner.worker_command(proof, late)).outcome == "applied"
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_sweep_runs_only_when_writable_and_slot_free(tmp_path, v2, monkeypatch):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    v2()
    clock = Clock()
    access = FakeAccess()
    owner = owner_v(tmp_path, access=access, clock=clock)
    events = []
    sweep, discover = SQLiteLedger.sweep_expired, SQLiteLedger.discover_candidates
    monkeypatch.setattr(
        SQLiteLedger,
        "sweep_expired",
        lambda self, expired, renewals=None: (
            events.append("sweep") or sweep(self, expired, renewals)
        ),
    )
    monkeypatch.setattr(
        SQLiteLedger,
        "discover_candidates",
        lambda self, limit: events.append("discover") or discover(self, limit),
    )
    await owner.start()
    try:
        record, aid = await admitted(owner)
        proof = await hello(owner)
        assert (await owner.worker_command(proof, claim(aid))).outcome == "applied"
        # Hold the owner thread in a user job, queue one worker job, then let
        # the lease lapse and the sweep fall due while that slot is taken.
        entered, release = threading.Event(), threading.Event()
        access.block = (entered, release)
        user = asyncio.create_task(owner.snapshot(actor()))
        assert await asyncio.to_thread(entered.wait, 3)
        worker = asyncio.create_task(owner.worker_discover(proof))
        await asyncio.sleep(0.05)
        clock.offset += 30 + 5 + 1
        release.set()
        await user
        assert (await worker).handles == ()
        current = await view_of(owner, record)
        assert events == ["discover", "sweep"]
        assert current.status == "queued" and current.ownership == "absent"
        assert [(a.status, a.close_basis) for a in current.attempts] == [
            ("interrupted", "lease_expired_fenced")
        ]
        assert (aid, 1) not in owner._leases.snapshot(clock())
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_discovery_rate_limited_per_instance(tmp_path, v2):
    from deeptutor.services.responsibility.owner import OwnerError

    v2()
    clock = Clock()
    owner = owner_v(tmp_path, clock=clock)
    await owner.start()
    try:
        _, aid = await admitted(owner)
        alpha, beta = await hello(owner), await hello(owner, "w_beta")
        assert (await owner.worker_discover(alpha)).handles == (aid,)
        with pytest.raises(OwnerError, match="discovery_rate_limited") as limited:
            await owner.worker_discover(alpha)
        assert limited.value.outcome == "not_applied"
        assert (await owner.worker_discover(beta)).handles == (aid,)
        clock.offset += 0.5
        assert (await owner.worker_discover(alpha)).handles == (aid,)
        result = await owner.worker_command(alpha, claim(aid))
        assert result.outcome == "applied"
        assert (await owner.worker_discover(beta)).handles == ()
    finally:
        await owner.close()
    # Discovery calls since the instance's hello are recorded on the attempt.
    second = owner_v(tmp_path)
    await second.start()
    try:
        current = (await second.snapshot(actor())).records[0]
        attempt = (await view_of(second, current)).attempts[0]
        assert attempt.usage.discovery_calls == 2
    finally:
        await second.close()


@pytest.mark.asyncio
async def test_renew_extends_memory_lease_without_ledger_write(tmp_path, v2, monkeypatch):
    from deeptutor.services.responsibility.handoff_models import RenewRequest
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    v2()
    clock = Clock()
    owner = owner_v(tmp_path, clock=clock)
    await owner.start()
    statements = []
    run = SQLiteLedger._run
    try:
        record, aid = await admitted(owner)
        proof = await hello(owner)
        claimed = await owner.worker_command(proof, claim(aid))
        clock.offset += 20
        changes = owner._ledger._connection.total_changes
        monkeypatch.setattr(
            SQLiteLedger,
            "_run",
            lambda self, q, p=(): statements.append(q) or run(self, q, p),
        )
        request = RenewRequest(
            protocol_version="1.0", assignment_id=aid, attempt_no=1, fence=claimed.fence
        )
        renewed = await owner.worker_renew(proof, request)
        assert (renewed.lease_remaining_ms, renewed.fence) == (30000, claimed.fence)
        assert owner._ledger._connection.total_changes == changes
        assert "BEGIN" in statements
        assert not any(
            q.startswith(("BEGIN IMMEDIATE", "INSERT", "UPDATE", "DELETE", "PRAGMA wal"))
            for q in statements
        )
        monkeypatch.setattr(SQLiteLedger, "_run", run)
        clock.offset += 20
        current = await view_of(owner, record)
        assert current.ownership == "active" and current.attempts[0].status == "open"
        step = await owner.worker_command(proof, checkpoint_env(aid, 1, claimed.fence, 1))
        assert step.outcome == "applied"
        assert (await view_of(owner, record)).attempts[0].usage.renewals == 1
        # Suspend the sweep's write so the read shows the lapse before any closure.
        monkeypatch.setattr(SQLiteLedger, "sweep_expired", lambda self, *a, **k: frozenset())
        clock.offset += 31
        current = await view_of(owner, record)
        assert current.ownership == "expired" and current.attempts[0].status == "open"
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_renew_refused_after_expiry_or_definite_denial(tmp_path, v2, monkeypatch):
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.responsibility.handoff_models import RenewRequest
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import OwnerError

    v2()
    clock = Clock()
    access = FakeAccess()
    owner = owner_v(tmp_path, access=access, clock=clock)
    await owner.start()

    def renew(aid, fence):
        return RenewRequest(protocol_version="1.0", assignment_id=aid, attempt_no=1, fence=fence)

    try:
        first, a1 = await admitted(owner)
        second, a2 = await admitted(owner)
        proof = await hello(owner)
        f1 = (await owner.worker_command(proof, claim(a1))).fence
        # Suspend the sweep's write: an expired lease is refused, never extended.
        sweep = SQLiteLedger.sweep_expired
        monkeypatch.setattr(SQLiteLedger, "sweep_expired", lambda self, *a, **k: frozenset())
        clock.offset += 30
        with pytest.raises(OwnerError, match="lease_expired") as expired:
            await owner.worker_renew(proof, renew(a1, f1))
        assert expired.value.outcome == "not_applied"
        lapsed = await view_of(owner, first)
        assert (lapsed.ownership, lapsed.attempts[0].status) == ("expired", "open")
        monkeypatch.setattr(SQLiteLedger, "sweep_expired", sweep)
        f2 = (await owner.worker_command(proof, claim(a2))).fence
        with pytest.raises(Exception, match="stale_fence") as stale:
            await owner.worker_renew(proof, renew(a2, f2 + 1))
        assert stale.value.outcome == "not_applied"
        access.denial = "access_denied"
        with pytest.raises(OwnerError, match="account_access_lost") as lost:
            await owner.worker_renew(proof, renew(a2, f2))
        assert lost.value.outcome == "not_applied"
        access.denial = "native_source_unavailable"
        with pytest.raises(AccessError, match="native_source_unavailable"):
            await owner.worker_renew(proof, renew(a2, f2))
        access.denial = None
        current = await view_of(owner, second)
        assert current.ownership == "active" and current.attempts[0].status == "open"
        assert (await owner.worker_renew(proof, renew(a2, f2))).lease_remaining_ms == 30000
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_control_closure_drops_memory_leases(tmp_path, v2):
    v2()
    clock = Clock()
    owner = owner_v(tmp_path, clock=clock)
    await owner.start()
    try:
        record, aid = await admitted(owner)
        proof = await hello(owner)
        fence = (await owner.worker_command(proof, claim(aid))).fence
        assert (aid, 1) in owner._leases.snapshot(clock())
        outcome = await owner.command_with_metadata(actor(), control(record, "pause"))
        assert outcome.closed_attempts == frozenset({(aid, 1)})
        assert (aid, 1) not in owner._leases.snapshot(clock())
        current = await view_of(owner, record)
        assert (current.status, current.ownership) == ("blocked", "absent")
        assert current.attempts[0].close_basis == "owner_control"
        late = await owner.worker_command(proof, checkpoint_env(aid, 1, fence, 1))
        assert (late.outcome, late.reason) == ("rejected", "attempt_closed")
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_controls_meet_queue_deadline_under_max_rate_worker_load(tmp_path, v2, monkeypatch):
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import OwnerError

    v2()
    owner = owner_v(tmp_path)
    await owner.start()
    execute = SQLiteLedger.worker_execute

    def full_budget(self, *args, **kwargs):
        time.sleep(0.25)  # each worker command occupies its whole 250 ms budget
        return execute(self, *args, **kwargs)

    stop = asyncio.Event()
    issued = []

    async def worker_load(proof):
        while not stop.is_set():
            try:
                issued.append(await owner.worker_command(proof, claim(str(uuid4()))))
            except OwnerError as exc:
                assert exc.code == "worker_busy"
                await asyncio.sleep(0.001)

    try:
        record, _ = await admitted(owner)
        proofs = [await hello(owner), await hello(owner, "w_beta")]
        monkeypatch.setattr(SQLiteLedger, "worker_execute", full_budget)
        loads = [asyncio.create_task(worker_load(p)) for p in proofs]
        await asyncio.sleep(0.3)
        latencies = []
        for operation in ("pause", "resume", "pause", "resume", "cancel"):
            started = time.monotonic()
            result = await owner.command(actor(), control(record, operation))
            latencies.append(time.monotonic() - started)
            assert result.outcome == "applied"
            record = result.record
        stop.set()
        await asyncio.gather(*loads)
        assert len(issued) >= 3 and all(r.reason == "unknown_assignment" for r in issued)
        limit = owner.profile.limits["queue_wait_ms"] / 1000
        print(f"maximum control latency under worker load: {max(latencies) * 1000:.0f} ms")
        assert max(latencies) < limit
    finally:
        stop.set()
        await owner.close()


@pytest.mark.asyncio
async def test_hello_rate_limited_per_worker_at_discovery_interval(tmp_path, v2):
    """Review I1: a registered worker cannot register instances back to back."""
    from deeptutor.services.responsibility.owner import OwnerError

    v2()
    clock = Clock()
    owner = owner_v(tmp_path, clock=clock)
    await owner.start()
    try:
        first = await owner.worker_hello("w_alpha")
        with pytest.raises(OwnerError, match="discovery_rate_limited") as limited:
            await owner.worker_hello("w_alpha")
        assert limited.value.outcome == "not_applied"
        assert owner._instances == {first.instance_id: "w_alpha"}
        await owner.worker_hello("w_beta")  # per worker
        clock.offset += 0.5
        assert (await owner.worker_hello("w_alpha")).instance_id != first.instance_id
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_sweep_closes_open_attempt_left_without_lease(tmp_path, v2, monkeypatch):
    """Review M4: commit succeeded, the reply was unknown and no lease was granted."""
    from deeptutor.services.responsibility.ledger import LedgerError, SQLiteLedger

    v2()
    clock = Clock()
    owner = owner_v(tmp_path, clock=clock)
    original = SQLiteLedger.worker_execute

    def committed_then_unknown(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise LedgerError("storage_outcome_unknown", outcome="unknown")

    await owner.start()
    try:
        record, aid = await admitted(owner)
        proof = await hello(owner)
        monkeypatch.setattr(SQLiteLedger, "worker_execute", committed_then_unknown)
        with pytest.raises(Exception, match="storage_outcome_unknown"):
            await owner.worker_command(proof, claim(aid))
        monkeypatch.setattr(SQLiteLedger, "worker_execute", original)
        assert (aid, 1) not in owner._leases.snapshot(clock())
        assert (await view_of(owner, record)).attempts[0].status == "open"
        clock.offset += 6  # one sweep interval; the lease would not even have lapsed
        deadline = time.monotonic() + 10
        while (current := await view_of(owner, record)).attempts[0].status == "open":
            assert time.monotonic() < deadline, "stranded attempt never swept"
            await asyncio.sleep(0.05)
        assert (current.status, current.ownership) == ("queued", "absent")
        assert [(a.status, a.close_basis) for a in current.attempts] == [
            ("interrupted", "lease_expired_fenced")
        ]
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_discovery_checks_and_worker_reads_use_the_worker_budget(tmp_path, v2, monkeypatch):
    """Review M5: account checks stop when the 250 ms worker budget is spent,
    and every worker-path read runs under the worker transaction budget."""
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    v2(uids=("u_one", "u_two", "u_three"))
    clock = Clock()
    access = FakeAccess()
    owner = owner_v(tmp_path, access=access, clock=clock)
    handles = [str(uuid4()) for _ in range(3)]
    monkeypatch.setattr(
        SQLiteLedger,
        "discover_candidates",
        lambda self, limit: tuple(
            (h, uid, "") for h, uid in zip(handles, ("u_one", "u_two", "u_three"))
        ),
    )
    slow = access.current_account

    @contextmanager
    def current_account(account_id, workspace_id, *, write):
        clock.offset += 0.3  # each native check spends more than the whole budget
        with slow(account_id, workspace_id, write=write):
            yield

    access.current_account = current_account
    budgets = []
    transaction = SQLiteLedger._transaction

    def recorded(self, *, write, budget_ms=None):
        budgets.append((write, budget_ms))
        return transaction(self, write=write, budget_ms=budget_ms)

    await owner.start()
    try:
        proof = await hello(owner)
        monkeypatch.setattr(SQLiteLedger, "_transaction", recorded)
        assert (await owner.worker_discover(proof)).handles == (handles[0],)
        assert [call[0] for call in access.calls] == ["u_one"]
        await owner.worker_command(proof, claim(str(uuid4())))
        with pytest.raises(Exception, match="original_unresolved"):
            await owner.worker_result(proof, str(uuid4()))
    finally:
        await owner.close()
    assert budgets and all(budget == 250 for _, budget in budgets), budgets
