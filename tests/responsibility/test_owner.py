"""Real lock ownership, startup cuts and cancellation on the qualified driver."""

import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from types import SimpleNamespace

import pytest

from tests.responsibility.test_runtime_profile import owner_for


def test_worker_maintenance_reports_failure_once_and_recovery(tmp_path, monkeypatch, caplog):
    from contextlib import nullcontext

    from deeptutor.services.responsibility import owner as module

    parent = owner_for(tmp_path)
    authority = SimpleNamespace(evaluation_expires_at="2099-01-01T00:00:00Z")
    parent.profile = SimpleNamespace(
        authority=authority, limits={"queue_wait_ms": 1000}, read_only=lambda _: False
    )
    parent._registration = SimpleNamespace(
        limits=SimpleNamespace(worker_commands_in_flight=1, sweep_interval_ms=5000)
    )
    parent._leases = SimpleNamespace(expired=lambda _: frozenset(), snapshot=lambda _: {})
    parent._memory_binding = object()
    faults = iter([True, True, False])

    def expire_memory():
        if next(faults):
            raise OSError("sensitive raw error")
        return False

    parent._ledger = SimpleNamespace(
        expire_memory=expire_memory, open_attempt_keys=lambda: (), is_terminal=lambda: False
    )
    monkeypatch.setattr(module, "qualify_storage", lambda _: tmp_path)
    monkeypatch.setattr(module, "read_profile", lambda _: (parent.profile, {}))
    monkeypatch.setattr(parent, "_check_registration", lambda _: None)
    monkeypatch.setattr(parent, "_ledger_context", nullcontext)
    monkeypatch.setattr(module.CONTROL, "operation", lambda *args, **kwargs: nullcontext())
    with caplog.at_level("INFO", logger=module.__name__):
        for _ in range(3):
            parent._next_sweep = 0
            parent._maybe_sweep()
    assert caplog.messages == [
        "AVEN maintenance blocked phase=memory_expiry reason=internal_failure",
        "AVEN maintenance sweep completed after failures phases=memory_expiry",
    ]
    assert all(record.exc_info is None for record in caplog.records)
    assert parent._worker_pending == 0


@pytest.mark.asyncio
async def test_consumed_marker_cut_cannot_recreate_missing_store(
    tmp_path, write_marker, monkeypatch
):
    from deeptutor.services.responsibility import ledger

    path = write_marker()

    def cut(*args, **kwargs):
        assert json.loads(path.read_text())["initialization"] == "pending"
        raise OSError("simulated interrupted opening")

    with monkeypatch.context() as m:
        m.setattr(ledger.SQLiteLedger, "open", cut)
        first = owner_for(tmp_path)
        await first.start()
        await first.close()
    assert json.loads(path.read_text())["initialization"] == "pending"
    second = owner_for(tmp_path)
    await second.start()
    await second.close()
    assert not path.with_name("responsibilities.sqlite3").exists()


@pytest.mark.asyncio
async def test_completed_marker_never_recreates_deleted_store(
    tmp_path, write_marker, require_qualified_storage
):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))
    marker = write_marker()
    owner = owner_for(tmp_path)
    await owner.start()
    try:
        assert json.loads(marker.read_text())["initialization"] == "ready"
    finally:
        await owner.close()
    db = marker.with_name("responsibilities.sqlite3")
    db.unlink()
    second = owner_for(tmp_path)
    await second.start()
    assert not db.exists()
    await second.close()


@pytest.mark.asyncio
async def test_cancelled_waiter_holds_slot_and_native_lock_through_actual_drain(
    tmp_path, write_marker
):
    from pydantic import SecretStr

    from deeptutor.services.responsibility.models import ActorProof
    from deeptutor.services.responsibility.owner import OwnerError

    started, release = threading.Event(), threading.Event()

    class PausedAccess:
        @contextmanager
        def current(self, proof, *, write):
            started.set()
            assert release.wait(10)
            yield proof.trusted_scope

    write_marker()
    owner = owner_for(tmp_path, access=PausedAccess())
    actor = ActorProof(
        principal_id="u_one", workspace_id="", token=SecretStr("synthetic"), trusted_scope=object()
    )
    await owner.start()
    try:
        tasks = [asyncio.create_task(owner.snapshot(actor)) for _ in range(4)]
        assert await asyncio.to_thread(started.wait, 3)
        tasks[0].cancel()
        with pytest.raises(asyncio.CancelledError):
            await tasks[0]
        with pytest.raises(OwnerError, match="queue_full"):
            await owner.snapshot(actor)
        closing = asyncio.create_task(owner.close())
        await asyncio.sleep(0)
        assert not closing.done()
        closing.cancel()
        with pytest.raises(asyncio.CancelledError):
            await closing
        contender = owner_for(tmp_path)
        await contender.start()
        assert (await contender.availability(None)).reason == "owner_busy"
        await contender.close()
    finally:
        release.set()
        await asyncio.gather(*tasks, return_exceptions=True)
        await owner.close()


def test_distinct_processes_exclude_and_restart_same_store(tmp_path, write_marker):
    marker = write_marker()
    script = """
import asyncio, json, sys
from pathlib import Path
from pydantic import SecretStr
from contextlib import contextmanager
from deeptutor.services.responsibility.models import ActorProof, CommandEnvelope
from deeptutor.services.responsibility.owner import ResponsibilityOwner
from uuid import uuid4
class Access:
    @contextmanager
    def current(self, proof, *, write):
        yield proof.trusted_scope
async def run():
    o = ResponsibilityOwner(Path(sys.argv[1]), {"mode":"evaluation","profile":"evaluation-v1"},
                            native_enabled=lambda:True, workers=1, reload=False, access=Access())
    await o.start()
    p = ActorProof(principal_id="u_one", workspace_id="", token=SecretStr("fixture"), trusted_scope=object())
    try:
        a = await o.availability(p)
        if sys.argv[2] == "hold":
            c = CommandEnvelope(command_id=str(uuid4()), protocol_version="1.0", command={
                "operation":"admit","accept_tracking":True,"request_id":str(uuid4()),"scope":{
                "title":"before restart","outcome":"track","execution_policy":"tracking_only","completion_criteria":["one"]}})
            await o.command(p,c)
        s = await o.snapshot(p) if a.available else None
        print(json.dumps([a.reason, a.store_epoch, s.records[0].responsibility_id if s else None]), flush=True)
        if sys.argv[2] == "hold":
            input()
    finally:
        await o.close()
asyncio.run(run())
"""

    def child(label):
        # Each interpreter begins with its own empty home. Its owner explicitly
        # targets only the single deployment fixture whose native lock is tested.
        home = tmp_path / label
        home.mkdir()
        env = {
            k: os.environ[k]
            for k in (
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
            )
            if k in os.environ
        }
        env.update(
            DEEPTUTOR_HOME=str(home),
            PYTHONPATH=str(Path.cwd()),
            PYTHONUNBUFFERED="1",
            PYTHONDONTWRITEBYTECODE="1",
            NEXT_TELEMETRY_DISABLED="1",
        )
        return subprocess.Popen(
            [sys.executable, "-c", script, str(tmp_path), label],
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    first = child("hold")
    try:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=1) as reader:
            line = reader.submit(first.stdout.readline)
            try:
                original = json.loads(line.result(timeout=15))
            except BaseException:
                first.kill()
                raise
        rival = child("rival")
        stdout, stderr = rival.communicate(timeout=15)
        assert rival.returncode == 0, stderr
        assert json.loads(stdout) == ["owner_busy", None, None]
        first.kill()
        first.communicate(timeout=15)
        assert first.returncode != 0
        restarted = child("restart")
        stdout, stderr = restarted.communicate(timeout=15)
        assert restarted.returncode == 0, stderr
        assert json.loads(stdout) == original
        assert original[1] and original[2]
    finally:
        if first.poll() is None:
            first.kill()
            first.communicate(timeout=5)


class ScopedAccess:
    @contextmanager
    def current(self, proof, *, write):
        yield proof.trusted_scope


def actor(uid="u_one"):
    from pydantic import SecretStr

    from deeptutor.services.responsibility.models import ActorProof

    return ActorProof(
        principal_id=uid, workspace_id="", token=SecretStr("fixture"), trusted_scope=object()
    )


def admit():
    from uuid import uuid4

    from deeptutor.services.responsibility.models import CommandEnvelope

    return CommandEnvelope(
        command_id=str(uuid4()),
        protocol_version="1.0",
        command={
            "operation": "admit",
            "accept_tracking": True,
            "request_id": str(uuid4()),
            "scope": {
                "title": "Track",
                "outcome": "Outcome",
                "completion_criteria": ["done"],
                "execution_policy": "tracking_only",
            },
        },
    )


@pytest.mark.asyncio
async def test_inspection_preserves_receipt_and_rejects_all_new_commands(tmp_path, write_marker):
    from deeptutor.services.responsibility.owner import OwnerError

    path = write_marker()
    owner = owner_for(tmp_path, access=ScopedAccess())
    await owner.start()
    origin = admit()
    try:
        original = await owner.command(actor(), origin)
        original_availability = await owner.availability(actor())
    finally:
        await owner.close()
    inspection = owner_for(tmp_path, mode="inspection", access=ScopedAccess())
    await inspection.start()
    try:
        status = await inspection.availability(actor())
        assert status.available and status.read_only
        assert status.store_epoch == original_availability.store_epoch
        assert status.evaluation_expires_at == original_availability.evaluation_expires_at
        assert await inspection.get_command(actor(), origin.command_id) == original
        with pytest.raises(OwnerError, match="read_only"):
            await inspection.command(actor(), admit())
    finally:
        await inspection.close()
    marker = json.loads(path.read_text())
    from datetime import datetime, timedelta

    for key in ("issued_at", "evaluation_expires_at", "inspection_until"):
        marker[key] = (datetime.fromisoformat(marker[key]) + timedelta(milliseconds=10)).isoformat()
    path.write_text(json.dumps(marker))
    later = owner_for(tmp_path, access=ScopedAccess())
    await later.start()
    assert (await later.availability(actor())).reason == "profile_binding_mismatch"
    await later.close()


@pytest.mark.asyncio
async def test_running_driver_timeout_and_queue_expiry_recover_original_only(
    tmp_path, write_marker, monkeypatch
):
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import OwnerError

    write_marker()
    owner = owner_for(tmp_path, access=ScopedAccess())
    await owner.start()
    entered, release = threading.Event(), threading.Event()
    execute = SQLiteLedger.execute

    def slow(self, actor, envelope):
        entered.set()
        assert release.wait(10)
        return execute(self, actor, envelope)

    monkeypatch.setattr(SQLiteLedger, "execute", slow)
    running, queued = admit(), admit()
    try:
        task = asyncio.create_task(owner.command(actor(), running))
        assert await asyncio.to_thread(entered.wait, 3)
        second = asyncio.create_task(owner.command(actor(), queued))
        first_error, second_error = await asyncio.gather(task, second, return_exceptions=True)
        assert (first_error.code, first_error.outcome) == ("operation_unfinished", "unknown")
        assert (second_error.code, second_error.outcome) == ("queue_expired", "not_applied")
        release.set()
        assert (await owner.get_command(actor(), running.command_id)).outcome == "applied"
        assert await owner.get_command(actor(), queued.command_id) is None
    finally:
        release.set()
        await owner.close()


@pytest.mark.asyncio
async def test_reserved_queue_capacity_is_fifo_and_bounded(tmp_path, write_marker):
    from deeptutor.services.responsibility.owner import OwnerError

    uids = ["u_" + str(i) for i in range(9)]
    write_marker(uids)
    entered, release = threading.Event(), threading.Event()
    order = []

    class SlowFirst:
        @contextmanager
        def current(self, proof, *, write):
            if not order:
                entered.set()
                assert release.wait(10)
            order.append(proof.principal_id)
            yield proof.trusted_scope

    owner = owner_for(tmp_path, access=SlowFirst())
    await owner.start()
    tasks = []
    try:
        for uid in uids[:6]:
            tasks.extend(asyncio.create_task(owner.snapshot(actor(uid))) for _ in range(4))
        assert await asyncio.to_thread(entered.wait, 3)
        with pytest.raises(OwnerError, match="queue_full"):
            await owner.snapshot(actor(uids[6]))
        cid = admit().command_id
        for uid in uids[6:8]:
            tasks.extend(asyncio.create_task(owner.get_command(actor(uid), cid)) for _ in range(4))
        await asyncio.sleep(0)
        with pytest.raises(OwnerError, match="queue_full"):
            await owner.get_command(actor(uids[8]), cid)
        release.set()
        await asyncio.gather(*tasks)
        assert order == [uid for uid in uids[:8] for _ in range(4)]
    finally:
        release.set()
        await owner.close()


@pytest.mark.asyncio
async def test_post_commit_checkpoint_failure_never_claims_not_applied(
    tmp_path, write_marker, monkeypatch
):
    from deeptutor.services.responsibility.ledger import LedgerError, SQLiteLedger

    write_marker()
    owner = owner_for(tmp_path, access=ScopedAccess())
    await owner.start()
    cmd = admit()

    def fail(self):
        raise LedgerError("checkpoint_unavailable")

    monkeypatch.setattr(SQLiteLedger, "checkpoint", fail)
    try:
        try:
            result = await owner.command(actor(), cmd)
        except Exception as exc:
            assert exc.outcome == "unknown"
        else:
            assert result.outcome == "applied"
        assert (await owner.get_command(actor(), cmd.command_id)).outcome == "applied"
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_failure_releasing_activity_after_commit_can_only_report_unknown(
    tmp_path, write_marker
):
    from deeptutor.services.responsibility.access import AccessError

    class BrokenRelease:
        @contextmanager
        def current(self, proof, *, write):
            yield proof.trusted_scope
            if write:
                raise AccessError("workspace_unavailable")

    write_marker()
    owner = owner_for(tmp_path, access=BrokenRelease())
    await owner.start()
    cmd = admit()
    try:
        with pytest.raises(Exception) as failure:
            await owner.command(actor(), cmd)
        assert failure.value.outcome == "unknown"
        assert (await owner.get_command(actor(), cmd.command_id)).outcome == "applied"
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_unavailable_current_workspace_during_lookup_is_unknown(tmp_path, write_marker):
    from deeptutor.services.responsibility.access import AccessError

    class BrokenLease:
        @contextmanager
        def current(self, proof, *, write):
            raise AccessError("workspace_unavailable")
            yield

    write_marker()
    owner = owner_for(tmp_path, access=BrokenLease())
    await owner.start()
    try:
        with pytest.raises(Exception) as failure:
            await owner.get_command(actor(), admit().command_id)
        assert failure.value.outcome == "unknown"
    finally:
        await owner.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("release_error", ["workspace_unavailable", "control_busy"])
async def test_lost_commit_ack_and_failed_activity_release_remains_unknown(
    tmp_path, write_marker, monkeypatch, release_error
):
    from deeptutor.services.responsibility.access import AccessError
    from deeptutor.services.responsibility.arbitration import ControlBusy
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    class BrokenRelease:
        @contextmanager
        def current(self, proof, *, write):
            try:
                yield proof.trusted_scope
            finally:
                if write:
                    if release_error == "control_busy":
                        raise ControlBusy("control_busy")
                    raise AccessError("workspace_unavailable")

    write_marker()
    owner = owner_for(tmp_path, access=BrokenRelease())
    await owner.start()
    original = SQLiteLedger._commit

    def lose_ack(self):
        original(self)
        raise OSError("lost acknowledgement")

    cmd = admit()
    try:
        with monkeypatch.context() as m:
            m.setattr(SQLiteLedger, "_commit", lose_ack)
            with pytest.raises(Exception) as failure:
                await owner.command(actor(), cmd)
            assert failure.value.outcome == "unknown"
        assert (await owner.get_command(actor(), cmd.command_id)).outcome == "applied"
    finally:
        await owner.close()


@pytest.mark.asyncio
async def test_terminal_rollback_closes_new_and_already_queued_admissions(
    tmp_path, write_marker, monkeypatch
):
    from deeptutor.services.responsibility.ledger import SQLiteLedger

    write_marker()
    owner = owner_for(tmp_path, access=ScopedAccess())
    await owner.start()
    entered, release = threading.Event(), threading.Event()
    orig_run = SQLiteLedger._run

    def cannot_finish(self, query, parameters=()):
        if query == "COMMIT":
            entered.set()
            assert release.wait(5)
            raise OSError("commit failed")
        if query == "ROLLBACK":
            raise OSError("rollback failed")
        return orig_run(self, query, parameters)

    try:
        monkeypatch.setattr(SQLiteLedger, "_run", cannot_finish)
        command = asyncio.create_task(owner.command(actor(), admit()))
        assert await asyncio.to_thread(entered.wait, 3)
        queued = asyncio.create_task(owner.availability(actor()))
        await asyncio.sleep(0)
        release.set()
        with pytest.raises(Exception) as failure:
            await command
        assert failure.value.outcome == "unknown"
        for status in (await queued, await owner.availability(actor())):
            assert not status.available and status.reason == "owner_closed"
        with pytest.raises(Exception, match="owner_closed"):
            await owner.snapshot(actor())
        with pytest.raises(Exception, match="owner_closed") as lookup:
            await owner.get_command(actor(), admit().command_id)
        assert lookup.value.outcome == "unknown"
    finally:
        release.set()
        await owner.close()


@pytest.mark.asyncio
async def test_failed_open_unconfirmed_close_retains_lock_until_process_exit(
    tmp_path, write_marker, monkeypatch
):
    from deeptutor.services.responsibility import ledger
    from deeptutor.services.responsibility.owner import OwnerError

    write_marker()
    first = owner_for(tmp_path, access=ScopedAccess())
    await first.start()
    await first.close()
    connect = ledger.sqlite3.connect
    closes = []

    class CannotClose(ledger.sqlite3.Connection):
        def close(self):
            closes.append(threading.get_ident())
            raise OSError("unconfirmed close")

    def wrapped(*args, **kwargs):
        return connect(*args, **kwargs, factory=CannotClose)

    def bad_settings(self):
        raise ledger.LedgerError("unsupported_storage_settings")

    with monkeypatch.context() as m:
        m.setattr(ledger.sqlite3, "connect", wrapped)
        m.setattr(ledger.SQLiteLedger, "_settings", bad_settings)
        failed = owner_for(tmp_path, access=ScopedAccess())
        await failed.start()
        with pytest.raises(OwnerError, match="owner_stop_unconfirmed") as stopped:
            await failed.close()
        assert stopped.value.outcome == "unknown"
    assert closes and len(set(closes)) == 1
    successor = owner_for(tmp_path, access=ScopedAccess())
    await successor.start()
    try:
        assert (await successor.availability(actor())).reason == "owner_busy"
    finally:
        await successor.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "code",
    [
        "authentication_required",
        "access_denied",
        "native_source_unavailable",
        "workspace_unavailable",
    ],
)
async def test_unverifiable_original_receipt_has_no_disposition(tmp_path, write_marker, code):
    from deeptutor.services.responsibility.access import AccessError

    class Revoked:
        denial = None

        @contextmanager
        def current(self, proof, *, write):
            if self.denial:
                raise AccessError(self.denial)
            yield proof.trusted_scope

    write_marker()
    bridge = Revoked()
    owner = owner_for(tmp_path, access=bridge)
    await owner.start()
    cmd = admit()
    try:
        assert (await owner.command(actor(), cmd)).outcome == "applied"
        bridge.denial = code
        with pytest.raises(Exception) as denied:
            await owner.get_command(actor(), cmd.command_id)
        assert (denied.value.code, denied.value.outcome) == (code, "unknown")
        bridge.denial = None
        assert (await owner.get_command(actor(), cmd.command_id)).outcome == "applied"
    finally:
        await owner.close()
