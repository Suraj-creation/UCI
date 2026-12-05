"""U2 occurrence lineage and worker transitions against real SQLite DDL."""

from contextlib import closing
from hashlib import sha256
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.models import ResponsibilityState
from deeptutor.services.responsibility.u2_config import ATTEMPT_OVERHEAD, RUN_OVERHEAD
from deeptutor.services.responsibility.u2_models import U2Command, U2WorkerCheckpoint
from deeptutor.services.responsibility.u2_schema import u2_statements
from deeptutor.services.responsibility.u2_store import U2Store
from deeptutor.u2_fixture.identity import WORKER_STAGES
from deeptutor.u2_fixture.workload import digest, encode, evaluate_assignment, fixture_snapshot

_NOW = "2026-11-19T00:00:00Z"
_KEY = ("account", "workspace", "4c59c740-e1a0-4fd2-baa3-bbac56ef902a")
_OTHER = (*_KEY[:2], "23ee8e9f-c54c-44b5-9c3b-0cf99fa96d75")


def test_level_five_ddl_bytes_are_preserved():
    expected = "3cbf1f59c22ea4f0b8128e35c9af15feaa4c011c90b0764f5886c2568ac2cda1"
    for ddl in (u2_statements(), u2_statements(occurrences=False)):
        assert len(ddl) == 22
        assert sha256(b"\0".join(statement.encode() for statement in ddl)).hexdigest() == expected


@pytest.fixture
def surface(request):
    occurrences = getattr(request, "param", True)
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE scope_versions (
                account_id TEXT, workspace_id TEXT, responsibility_id TEXT, scope_version INTEGER,
                PRIMARY KEY(account_id,workspace_id,responsibility_id,scope_version)
            ) STRICT;
            CREATE TABLE responsibilities (
                account_id TEXT, workspace_id TEXT, responsibility_id TEXT, scope_version INTEGER,
                state TEXT, PRIMARY KEY(account_id,workspace_id,responsibility_id)
            ) STRICT;
            CREATE TABLE n6_occurrences (occurrence_id TEXT PRIMARY KEY) STRICT;
            CREATE TABLE worker_instances (instance_id TEXT PRIMARY KEY, worker_id TEXT, owner_incarnation TEXT) STRICT;
            CREATE TABLE accounting_payers (payer_id TEXT PRIMARY KEY) STRICT;
            CREATE TABLE handoff_usage (singleton INTEGER PRIMARY KEY, payload_bytes INTEGER, row_count INTEGER) STRICT;
            INSERT INTO accounting_payers VALUES ('payer');
            INSERT INTO handoff_usage VALUES (1,0,0);
        """)
        for statement in u2_statements(occurrences=occurrences):
            db.execute(statement)
        for key in (_KEY, _OTHER):
            db.execute("INSERT INTO responsibilities VALUES (?,?,?,1,'waiting')", key)
            db.execute("INSERT INTO scope_versions VALUES (?,?,?,1)", key)
        record = SimpleNamespace(
            scope_version=1,
            control_version=1,
            state=ResponsibilityState.waiting,
            blocker="execution_unavailable",
        )
        incarnation = str(uuid4())
        workers = {
            stage: SimpleNamespace(
                worker_id=worker, instance_id=str(uuid4()), owner_incarnation=incarnation
            )
            for worker, stage in WORKER_STAGES.items()
        }
        db.executemany(
            "INSERT INTO worker_instances VALUES (?,?,?)",
            [(w.instance_id, w.worker_id, incarnation) for w in workers.values()],
        )
        policies = {}

        def run(sql, args=()):
            return db.execute(sql, args).fetchall()

        store = U2Store(
            run=run,
            error=ValueError,
            now=lambda: _NOW,
            current=lambda *key: (record if key in (_KEY, _OTHER) else None, None),
            payer=lambda _: "payer",
            accounting=SimpleNamespace(refusal=lambda *args, **kwargs: None),
            binding=SimpleNamespace(corpus_digest=digest(encode(fixture_snapshot()))),
            incarnation=incarnation,
            has_space=lambda **kwargs: True,
            evaluation_expires_at="2026-11-19T01:00:00Z",
            runtime="test",
            occurrence_authority=policies.get if occurrences else None,
        )
        yield SimpleNamespace(db=db, store=store, record=record, workers=workers, policies=policies)


def _occurrence(surface, key=_KEY):
    occurrence = str(uuid4())
    surface.db.execute("INSERT INTO n6_occurrences VALUES (?)", (occurrence,))
    return occurrence, surface.store.start_occurrence(key, surface.record, occurrence)


def _manual(surface):
    command = U2Command(
        command_id=str(uuid4()), expected_scope_version=1, expected_control_version=1
    )
    return surface.store.start(_KEY, command)


def _claim(surface, run_id, stage, *, key=_KEY):
    return surface.store.claim(
        (*key, 1, run_id),
        surface.workers[stage],
        denied=False,
        capacity=True,
        leased=lambda _: True,
    )


def _checkpoint(surface, assignment, *, output=None):
    worker = surface.workers[assignment["stage"]]
    if output is None:
        output = evaluate_assignment(assignment["stage"], assignment["payload"])
    submission = U2WorkerCheckpoint(
        run_id=assignment["run_id"],
        attempt_no=assignment["attempt_no"],
        fence=assignment["fence"],
        output=output,
    )
    candidate = surface.store.checkpoint_identity(worker, submission)
    return surface.store.checkpoint(
        candidate, worker, submission, denied=False, leased=lambda: True
    )


@pytest.mark.parametrize("surface", [False], indirect=True, ids=["level-5"])
def test_legacy_store_can_start_claim_and_verify_manual_run(surface):
    manual = _manual(surface)
    assignment, granted = _claim(surface, manual.run_id, "learning")
    assert granted and _checkpoint(surface, assignment)
    assert surface.store.receipt(_KEY, manual.command_id) == manual
    surface.store.verify()


def test_occurrence_and_manual_lineage_are_distinct_and_immutable(surface):
    store, db = surface.store, surface.db
    first, first_run = _occurrence(surface)
    second, second_run = _occurrence(surface)
    assert store.view(_KEY, read_only=False).status == "not_started"
    manual = _manual(surface)
    assert len({first_run, second_run, manual.run_id}) == 3
    assert store.view(_KEY, read_only=False).run_id == manual.run_id
    with pytest.raises(ValueError, match="u2_already_started"):
        _manual(surface)
    assert store.start_occurrence(_KEY, surface.record, first) == first_run
    with pytest.raises(ValueError, match="command_conflict"):
        store.start_occurrence(_OTHER, surface.record, first)
    assert set(db.execute("SELECT run_id,occurrence_id FROM u2_runs")) == {
        (first_run, first),
        (second_run, second),
        (manual.run_id, None),
    }
    for run_id, replacement in ((first_run, None), (manual.run_id, first)):
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            db.execute("UPDATE u2_runs SET occurrence_id=? WHERE run_id=?", (replacement, run_id))
        original = db.execute("SELECT * FROM u2_runs WHERE run_id=?", (run_id,))
        columns = [column[0] for column in original.description]
        duplicate = dict(zip(columns, original.fetchone(), strict=True))
        duplicate.update(run_id=str(uuid4()), command_id=str(uuid4()))
        placeholders = ",".join("?" for _ in columns)
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint failed"):
            db.execute(
                f"INSERT INTO u2_runs ({','.join(columns)}) VALUES ({placeholders})",
                tuple(duplicate.values()),
            )
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        store.start_occurrence(_KEY, surface.record, str(uuid4()))
    occurrence_command = db.execute(
        "SELECT command_id FROM u2_runs WHERE run_id=?", (first_run,)
    ).fetchone()[0]
    assert store.receipt(_KEY, occurrence_command) is None
    assert (
        store.original(
            _KEY,
            U2Command(
                command_id=occurrence_command, expected_scope_version=1, expected_control_version=1
            ),
        )
        is None
    )
    assert db.execute("SELECT bytes_consumed,attempts FROM u2_parent_usage").fetchone() == (
        3 * (len(encode(fixture_snapshot())) + RUN_OVERHEAD),
        0,
    )
    store.verify()


def test_selected_occurrence_can_finish_and_replay_with_owner_scoped_artifacts(surface):
    _, other_run = _occurrence(surface)
    _, chosen = _occurrence(surface)
    manual = _manual(surface)
    assert _claim(surface, chosen, "learning", key=_OTHER) is None
    for stage in WORKER_STAGES.values():
        assignment, granted = _claim(surface, chosen, stage)
        assert granted and assignment["run_id"] == chosen
        assert _checkpoint(surface, assignment)
    surface.policies[chosen] = "policy_revoked"
    assert _checkpoint(surface, assignment)
    assert not _checkpoint(surface, assignment, output={})
    store = surface.store
    assert store.history(_KEY, chosen, read_only=False).status == "complete"
    assert store.history(_KEY, other_run, read_only=False).attempts == ()
    assert store.history(_KEY, manual.run_id, read_only=False).attempts == ()
    sha, body = store.artifact(_KEY, chosen, "decision_report.md")
    assert digest(body) == sha
    with pytest.raises(ValueError, match="not_found"):
        store.history(_OTHER, chosen, read_only=False)
    with pytest.raises(ValueError, match="not_found"):
        store.artifact(_OTHER, chosen, "decision_report.md")
    store.verify()


@pytest.mark.parametrize("gate", ("claim", "checkpoint"))
def test_policy_pause_interrupts_only_target_and_keeps_accepted_evidence(surface, gate):
    _, sibling = _occurrence(surface)
    _, target = _occurrence(surface)
    first, _ = _claim(surface, target, "learning")
    assert _checkpoint(surface, first)
    active, _ = _claim(surface, target, "access")
    sibling_active, _ = _claim(surface, sibling, "learning")
    surface.policies[target] = "policy_paused"
    if gate == "claim":
        assert _claim(surface, target, "access") is None
    else:
        assert not _checkpoint(surface, active)
    assert _checkpoint(surface, first)
    store = surface.store
    target_history = store.history(_KEY, target, read_only=False)
    assert target_history.status == "queued"
    assert [(a.stage, a.status, a.reason) for a in target_history.attempts] == [
        ("learning", "done", None),
        ("access", "interrupted", "policy_paused"),
    ]
    assert store.active_fences() == {sibling_active["fence"]}
    assert surface.db.execute("SELECT slots,bytes_reserved FROM u2_parent_usage").fetchone() == (
        1,
        4096,
    )
    changes = surface.db.total_changes
    assert _claim(surface, target, "access") is None
    assert surface.db.total_changes == changes
    del surface.policies[target]
    assert _claim(surface, target, "learning") is None
    replacement, _ = _claim(surface, target, "access")
    assert replacement["attempt_no"] == 2
    assert _checkpoint(surface, replacement)
    assert surface.db.execute("SELECT attempts,bytes_consumed FROM u2_parent_usage").fetchone() == (
        4,
        2 * (len(encode(fixture_snapshot())) + RUN_OVERHEAD)
        + 4 * ATTEMPT_OVERHEAD
        + sum(
            len(encode(item))
            for item in (
                evaluate_assignment("learning", first["payload"]),
                evaluate_assignment("access", replacement["payload"]),
            )
        ),
    )
    store.verify()


def test_policy_refusal_and_explicit_halt_only_close_linked_active_run(surface):
    occurrence, target = _occurrence(surface)
    sibling_occurrence, sibling = _occurrence(surface)
    active, _ = _claim(surface, target, "learning")
    _claim(surface, sibling, "access")
    assert surface.store.halt_occurrence(sibling_occurrence, "policy_paused", resumable=True)
    assert (
        surface.store.history(_KEY, sibling, read_only=False).attempts[0].reason == "policy_paused"
    )
    surface.policies[target] = "policy_revoked"
    assert not _checkpoint(surface, active)
    history = surface.store.history(_KEY, target, read_only=False)
    assert (history.status, history.reason, history.attempts[0].reason) == (
        "cancelled",
        "policy_revoked",
        "policy_revoked",
    )
    assert not surface.store.halt_occurrence(occurrence, "policy_revoked")
    assert surface.store.halt_occurrence(sibling_occurrence, "policy_revoked")
    assert not surface.store.halt_occurrence(str(uuid4()), "policy_revoked")


@pytest.mark.parametrize(
    ("operation", "reason", "status"),
    (
        ("pause", "owner_paused", "queued"),
        ("cancel", "owner_cancelled", "cancelled"),
        ("revise", "scope_revised", "cancelled"),
    ),
)
def test_parent_controls_close_all_active_runs_in_current_scope(surface, operation, reason, status):
    _, first = _occurrence(surface)
    _, second = _occurrence(surface)
    _, unrelated = _occurrence(surface, _OTHER)
    manual = _manual(surface)
    _claim(surface, first, "learning")
    _claim(surface, second, "access")
    store = surface.store
    store.control(_KEY, surface.record, operation)
    for run_id in (first, second, manual.run_id):
        assert store.history(_KEY, run_id, read_only=False).status == status
    for run_id in (first, second):
        assert store.history(_KEY, run_id, read_only=False).attempts[0].reason == reason
    assert store.history(_OTHER, unrelated, read_only=False).status == "queued"
    assert not store.active_fences()
    store.verify()


def test_restart_preserves_completed_occurrence_attempts(surface):
    _, run_id = _occurrence(surface)
    accepted, _ = _claim(surface, run_id, "learning")
    assert _checkpoint(surface, accepted)
    _claim(surface, run_id, "access")
    surface.store.restart()
    state = surface.store.history(_KEY, run_id, read_only=False)
    assert state.status == "queued"
    assert [(row.stage, row.status, row.reason) for row in state.attempts] == [
        ("learning", "done", None),
        ("access", "interrupted", "owner_restart"),
    ]
    assert _claim(surface, run_id, "learning") is None
    replacement, _ = _claim(surface, run_id, "access")
    assert replacement["attempt_no"] == 2
    surface.store.verify()
