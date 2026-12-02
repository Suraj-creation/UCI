"""A restore inspection exercises the native event in its paired database."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import shutil
import sqlite3
from threading import Event

import pytest
import pytest_asyncio

from deeptutor.app.study_review_learning_source import activate_practice_review
from deeptutor.services.responsibility.arbitration import CONTROL
from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.owner import _Lifetime
from deeptutor.services.responsibility.review_maintenance import lock_owner_file
from deeptutor.services.responsibility.study_review_errors import StudyReviewConflict
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
from deeptutor_cli import study_review_cmd as operator
from tests.responsibility.test_study_review_native_check import (
    _due_check,
    _record,
    _store,
    account,  # noqa: F401
    port_env,  # noqa: F401
)


def fingerprint(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def recovery(port_env, tmp_path, request):  # noqa: F811
    env = port_env
    live = tmp_path / "live"
    live.mkdir()

    def clock():
        return env.clock.now

    env.ledger = StudyReviewLedger(live / "study-reviews-v1.sqlite3", clock=clock)
    check = await _due_check(env)
    variant = getattr(request, "param", None)
    if variant == "pending":
        _store(env).review(
            check.entry_id,
            check.key,
            0,
            check.op.rating,
            check.op.answer,
            self_report=check.op.self_report,
            origin=check.op.origin,
        )
    else:
        assert (await _record(env, check)).kind == "recorded"
    queued = env.ledger.admit(
        *env.scope,
        "queue-for-cut",
        check.pin,
        "Queued for restore",
        ["Recall the source"],
        {"model_id": "fixture"},
        retention_seconds=7200,
    )
    if variant == "partial":
        incarnation = env.ledger.start_incarnation()
        attempt = env.ledger.claim({env.scope}, incarnation=incarnation)
        assert attempt["id"] == queued["id"]
        assert env.ledger.finish(
            attempt["id"],
            attempt["revision"],
            attempt["lease_id"],
            state="partial",
            result={"recap": "A protected partial result"},
        )
    practice = _store(env).db_path
    generation = activate_practice_review(live, {env.scope: practice}, clock=clock).generation
    cut = tmp_path / "cut"
    cut.mkdir()
    for name in ("study-reviews-v1.sqlite3", "responsibilities.sqlite3"):
        shutil.copyfile(live / name, cut / name)
    shutil.copyfile(practice, cut / "practice.db")
    members = {member.name: fingerprint(member) for member in cut.iterdir()}
    authority = operator.RestoreAuthority(
        generation=generation,
        allowed=frozenset({env.scope}),
        erased=frozenset(),
        practice={env.scope: practice},
    )
    manifest = operator.RestoreManifest(
        files=members,
        practice={env.scope: "practice.db"},
    )
    return cut, live, manifest, authority, tmp_path / "staging", queued


async def test_stage_restore_verifies_original_event_without_mutating_cut(recovery):
    cut, live, manifest, authority, staging, _ = recovery
    receipt = operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
    assert (receipt.covered, receipt.matched, receipt.pending) == (1, 1, 0)
    assert receipt.generation != authority.generation
    assert receipt.eligible
    assert {name: fingerprint(cut / name) for name in manifest.files} == manifest.files
    active = CanonicalStudyReviewLedger.open_active(live)
    assert active.generation == authority.generation


async def test_stage_restore_carries_newer_cancellation_and_epoch(recovery):
    cut, live, manifest, authority, staging, queued = recovery
    active = CanonicalStudyReviewLedger.open_active(live, clock=lambda: queued["created_at"] + 1)
    (scope,) = authority.allowed
    active.action(*scope, queued["id"], 1, "cancel", command_id="stop-during-cut")
    epoch = active.start_incarnation()
    receipt = operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
    staged = CanonicalStudyReviewLedger.open_active(staging, clock=lambda: queued["created_at"] + 1)
    assert receipt.owner_epoch > epoch
    assert staged.get(*scope, queued["id"], 1)["status"] == "cancelled"
    assert staged.receipt(*scope, "stop-during-cut") == active.receipt(*scope, "stop-during-cut")


@pytest.mark.parametrize("recovery", ["partial"], indirect=True)
async def test_stage_restore_clears_a_partial_result_cancelled_after_the_cut(recovery):
    cut, live, manifest, authority, staging, partial = recovery

    def clock():
        return partial["created_at"] + 1

    active = CanonicalStudyReviewLedger.open_active(live, clock=clock)
    (scope,) = authority.allowed
    assert active.get(*scope, partial["id"], 1)["result"] == {"recap": "A protected partial result"}
    active.action(*scope, partial["id"], 1, "cancel", command_id="cancel-partial")

    operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)

    staged = CanonicalStudyReviewLedger.open_active(staging, clock=clock)
    restored = staged.get(*scope, partial["id"], 1)
    assert restored["status"] == "cancelled"
    assert restored["result"] is None
    assert staged.receipt(*scope, "cancel-partial") == active.receipt(*scope, "cancel-partial")


@pytest.mark.parametrize("change", ["revised", "withdrawn"])
async def test_stage_restore_refuses_a_practice_source_changed_after_the_cut(recovery, change):
    cut, live, manifest, authority, staging, _ = recovery
    (source,) = authority.practice.values()
    with sqlite3.connect(source) as connection:
        if change == "revised":
            connection.execute("UPDATE notebook_entries SET question='Changed after the backup'")
        else:
            connection.execute("DELETE FROM notebook_entries")
    connection.close()

    with pytest.raises(operator.Refused, match="^source_custody_unavailable$"):
        operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)

    (scope,) = authority.allowed
    alternate = staging.parent / "alternate-practice.db"
    shutil.copyfile(cut / manifest.practice[scope], alternate)
    unproven = replace(authority, practice={scope: alternate})
    with pytest.raises(operator.Refused, match="^participant_unavailable$"):
        operator.stage_canonical_restore(cut, live, manifest, lambda: unproven, staging)

    assert not staging.exists()
    assert fingerprint(cut / "practice.db") == manifest.files["practice.db"]


async def test_stage_restore_refuses_while_responsibilities_owner_is_running(recovery):
    cut, live, manifest, authority, staging, _ = recovery
    lifetime = _Lifetime(live)
    lifetime.acquire()
    try:
        with pytest.raises(operator.Refused, match="^owner_busy$"):
            operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
    finally:
        lifetime.release()
    assert not staging.exists()


async def test_stage_restore_refuses_while_a_current_practice_writer_is_active(recovery):
    cut, live, manifest, authority, staging, _ = recovery
    (practice,) = authority.practice.values()
    writer = sqlite3.connect(practice, isolation_level=None)
    try:
        writer.execute("BEGIN IMMEDIATE")
        with pytest.raises(operator.Refused, match="^participant_busy$"):
            operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
    finally:
        writer.close()
    assert not staging.exists()


async def test_stage_restore_refuses_authority_changed_during_staging(recovery):
    cut, live, manifest, authority, staging, _ = recovery
    observations = iter([authority, authority, replace(authority, allowed=frozenset())])
    with pytest.raises(operator.Refused, match="^authority_unavailable$"):
        operator.stage_canonical_restore(cut, live, manifest, observations.__next__, staging)
    assert not staging.exists()


async def test_stage_restore_refuses_when_native_control_writer_is_running(recovery):
    cut, live, manifest, authority, staging, _ = recovery
    entered, leave = Event(), Event()

    def hold_control():
        with CONTROL.source_update():
            entered.set()
            leave.wait()

    with ThreadPoolExecutor(max_workers=1) as worker:
        future = worker.submit(hold_control)
        try:
            assert entered.wait(5)
            with pytest.raises(operator.Refused, match="^owner_busy$"):
                operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
        finally:
            leave.set()
        future.result()
    assert not staging.exists()


async def test_stage_restore_requires_current_authority_and_a_distinct_practice_file(recovery):
    cut, live, manifest, authority, staging, _ = recovery
    with pytest.raises(operator.Refused, match="^authority_unavailable$"):
        operator.stage_canonical_restore(cut, live, manifest, authority, staging)
    (scope,) = authority.allowed
    historical = replace(authority, practice={scope: cut / manifest.practice[scope]})
    with pytest.raises(operator.Refused, match="^authority_unavailable$"):
        operator.stage_canonical_restore(cut, live, manifest, lambda: historical, staging)
    assert not staging.exists()


async def test_stage_restore_refuses_retained_results_without_a_current_grant(recovery):
    cut, live, manifest, authority, staging, _ = recovery
    denied = replace(authority, allowed=frozenset())
    with pytest.raises(operator.Refused, match="^authority_unavailable$"):
        operator.stage_canonical_restore(cut, live, manifest, lambda: denied, staging)
    assert not staging.exists()


async def test_activation_fences_the_current_practice_file_through_commit(port_env, tmp_path):  # noqa: F811
    env = port_env
    directory = tmp_path / "live"
    directory.mkdir()
    env.ledger = StudyReviewLedger(
        directory / "study-reviews-v1.sqlite3", clock=lambda: env.clock.now
    )
    await _due_check(env)
    practice = _store(env).db_path
    alternate = tmp_path / "alternate-practice.db"
    shutil.copyfile(practice, alternate)
    with pytest.raises(StudyReviewConflict, match="^participant_unavailable$"):
        activate_practice_review(directory, {env.scope: alternate})
    with pytest.raises(StudyReviewConflict, match="^participant_unavailable$"):
        CanonicalStudyReviewLedger.activate(directory, practice={env.scope: practice})
    assert not (directory / "responsibilities.sqlite3").exists()

    def check_fences():
        for name in ("owner.lock", "study-reviews.lock"):
            with pytest.raises(OSError):
                with lock_owner_file(directory / name):
                    pass
        with closing(sqlite3.connect(practice, timeout=0)) as competing:
            with pytest.raises(sqlite3.OperationalError, match="locked"):
                competing.execute("BEGIN IMMEDIATE")

    activate_practice_review(directory, {env.scope: practice}, before_commit=check_fences)
    with closing(sqlite3.connect(practice, timeout=0)) as after:
        after.execute("BEGIN IMMEDIATE")


@pytest.mark.parametrize("recovery", ["pending"], indirect=True)
async def test_stage_restore_reconciles_a_committed_event_at_the_original_key(recovery):
    cut, live, manifest, authority, staging, _ = recovery
    (original,) = CanonicalStudyReviewLedger.open_active(live).restore_snapshot()["links"]
    assert original["state"] == "pending"
    receipt = operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
    assert (receipt.covered, receipt.matched, receipt.pending) == (1, 1, 0)
    (staged,) = CanonicalStudyReviewLedger.open_active(staging).restore_snapshot()["links"]
    assert staged["native_request_id"] == original["native_request_id"]
    assert (staged["state"], staged["pending_answer"]) == ("recorded", None)
    assert fingerprint(staging / "practice.db") == manifest.files["practice.db"]


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        ("missing", "inventory_mismatch"),
        ("digest", "inventory_mismatch"),
        ("warm", "copy_not_cold"),
        ("erased", "practice_backup_of_erased_owner"),
        ("wrong_generation", "authority_unavailable"),
        ("missing_scope", "inventory_mismatch"),
        ("native_event_missing", "native_audit_incomplete"),
        ("source_changed", "source_custody_unavailable"),
    ],
)
async def test_stage_restore_refuses_before_copying_unverified_sets(recovery, fault, reason):
    cut, live, manifest, authority, staging, _ = recovery
    practice = cut / "practice.db"
    if fault == "missing":
        practice.unlink()
    elif fault == "digest":
        practice.write_bytes(practice.read_bytes() + b"X")
    elif fault == "warm":
        practice.with_name("practice.db-wal").write_bytes(b"active")
    elif fault == "erased":
        authority = replace(
            authority,
            allowed=frozenset(),
            erased=frozenset(owner for owner, _ in authority.allowed),
        )
    elif fault == "wrong_generation":
        authority = replace(authority, generation="0" * 32)
    elif fault == "missing_scope":
        manifest = replace(manifest, practice={})
    elif fault in {"native_event_missing", "source_changed"}:
        with sqlite3.connect(practice) as connection:
            if fault == "native_event_missing":
                connection.execute("DELETE FROM practice_review_events")
            else:
                connection.execute("UPDATE notebook_entries SET question='Different question'")
        connection.close()
        manifest = replace(manifest, files={**manifest.files, practice.name: fingerprint(practice)})
    with pytest.raises(operator.Refused, match=f"^{reason}$"):
        operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
    assert not staging.exists()


@pytest.mark.parametrize("revoked", [False, True])
async def test_stage_preserves_current_routine_or_refuses_a_newer_revocation(recovery, revoked):
    cut, live, manifest, authority, staging, queued = recovery
    (scope,) = authority.allowed
    now = queued["created_at"] + 1
    canonical = CanonicalStudyReviewLedger.open_active(live, clock=lambda: now)
    grant = canonical.configure_routine(
        *scope,
        "routine-before-cut",
        0,
        {
            "pin": queued["source"],
            "zone": "UTC",
            "minute_of_day": 1080,
            "grace_minutes": 15,
            "expires_at": now + 7200,
            "max_occurrences": 3,
        },
    )
    name = "responsibilities.sqlite3"
    shutil.copyfile(live / name, cut / name)
    manifest = replace(manifest, files={**manifest.files, name: fingerprint(cut / name)})
    if revoked:
        canonical.control_routine(*scope, "revoke-after-cut", grant["revision"], "revoke")
        with pytest.raises(operator.Refused, match="routine_custody_unavailable"):
            operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
        assert not staging.exists()
    else:
        result = operator.stage_canonical_restore(cut, live, manifest, lambda: authority, staging)
        assert result.eligible
        restored = CanonicalStudyReviewLedger.open_active(staging, clock=lambda: now)
        assert restored.get_routine(*scope) == grant
        assert restored.routine_snapshot() == canonical.routine_snapshot()
