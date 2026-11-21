"""Real SQLite acceptance of schema version 2 and the ledger handoff transactions.

Owner-thread ledger only: no listener, signature, lease clock or native access
check runs here. The owner supplies expiry sets and definite denials as facts.
"""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
import hashlib
from importlib import import_module
import json
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.handoff import payload_digest, scope_digest
from deeptutor.services.responsibility.handoff_models import (
    CheckedWorker,
    RenewRequest,
    WorkerCommandEnvelope,
)
from deeptutor.services.responsibility.leases import LeaseFact
from deeptutor.services.responsibility.models import CheckedActor, CommandEnvelope, ScopeAuthority

# Captured from the unmodified Slice 1 ledger before any Slice 2 edit:
# sha256("\n".join([_META_SQL, *_schema_statements()])).
V1_DDL_SHA256 = "630cfaa693d0fec5ec9e6a694d1b1259d2088acb46fdbda2dbafb0f3f90d4544"

LIMITS = dict(
    attempts_per_assignment=3,
    checkpoints_per_attempt=16,
    checkpoint_bytes=16384,
    proposal_bytes=32768,
    lease_ms=30000,
    registered_workers_max=2,
    worker_commands_in_flight=1,
    worker_transaction_ms=250,
    discovery_rows=8,
    discovery_interval_ms=500,
    handoff_bytes=8388608,
    sweep_interval_ms=5000,
    handoff_read_interval_ms=2000,
)
HANDOFF_TABLES = (
    "handoff_registration",
    "handoff_usage",
    "worker_instances",
    "planning_assignments",
    "planning_attempts",
    "planning_checkpoints",
    "worker_receipts",
)
PARENT_TABLES = (
    "responsibilities",
    "scope_versions",
    "transition_history",
    "planning_intents",
    "projection_intents",
    "command_dispositions",
    "changes",
    "scope_heads",
    "store_meta",
)


def module():
    return import_module("deeptutor.services.responsibility.ledger")


def uid():
    return str(uuid4())


@dataclass(frozen=True)
class Registration:
    """Stand-in for config.HandoffRegistration (T3); secrets never reach the ledger."""

    digest: str
    store_id: str
    instance_id: str
    listener_port: int
    worker_ids: tuple
    limits: object


def sql(ledger, query, args=()):
    cursor = ledger._connection.execute(query, args)
    try:
        return cursor.fetchall()
    finally:
        cursor.close()


def rows(ledger, tables):
    return {name: sql(ledger, f"SELECT * FROM {name} ORDER BY 1,2,3") for name in tables}


def admit(title="Plan 学习"):
    return CommandEnvelope(
        protocol_version="1.0",
        command_id=uid(),
        command=dict(
            operation="admit",
            request_id=uid(),
            accept_tracking=True,
            scope=dict(
                title=title,
                outcome="Understand handoff",
                completion_criteria=["One"],
                execution_policy="tracking_only",
            ),
        ),
    )


def control(record, operation="pause", **extra):
    payload = dict(
        operation=operation,
        responsibility_id=record.responsibility_id,
        expected_record_version=record.record_version,
        expected_scope_version=record.scope_version,
        expected_control_version=record.control_version,
    )
    if operation == "revise":
        payload["scope"] = dict(
            title="Revised",
            outcome="Other",
            completion_criteria=["Two"],
            execution_policy="tracking_only",
        )
    payload.update(extra)
    return CommandEnvelope(protocol_version="1.0", command_id=uid(), command=payload)


def envelope(operation, assignment_id, command_id=None, **fields):
    return WorkerCommandEnvelope(
        protocol_version="1.0",
        command_id=command_id or uid(),
        command=dict(operation=operation, assignment_id=assignment_id, **fields),
    )


def checkpoint_env(
    assignment_id, attempt_no, fence, seq, payload=None, digest=None, command_id=None
):
    payload = {"step": seq} if payload is None else payload
    return envelope(
        "checkpoint",
        assignment_id,
        command_id,
        attempt_no=attempt_no,
        fence=fence,
        seq=seq,
        payload=payload,
        digest=digest or payload_digest(payload),
    )


def plan_for(accepted, **overrides):
    tracks = [
        ("research-1", "research"),
        ("research-2", "research"),
        ("synthesis", "synthesis"),
        ("challenge", "challenge"),
    ]
    return {
        "plan_version": 1,
        "planner": "synthetic-deterministic-v1",
        "scope_version": accepted.scope_version,
        "scope_digest": scope_digest(accepted),
        "not_adopted": True,
        "fixture_limits": {
            "author_proposed_not_policy": True,
            "total_invocations": 60,
            "tokens": 60000,
            "active_execution_minutes": 30,
            "retained_artifact_bytes": 20971520,
            "completion_notifications_per_audience_and_version": 1,
        },
        "tracks": [
            {
                "track_id": track,
                "role": role,
                "objective": f"Objective {track}",
                "expected_evidence": ["Evidence"],
                "fixture_limits": {
                    "author_proposed_not_policy": True,
                    "replacements_max": 1,
                    "delegation_depth_max": 1,
                    "invocations_per_attempt": 10 if role == "research" else None,
                },
            }
            for track, role in tracks
        ],
        **overrides,
    }


def propose_env(assignment_id, attempt_no, fence, seq, plan, digest=None, command_id=None):
    return envelope(
        "propose_plan",
        assignment_id,
        command_id,
        attempt_no=attempt_no,
        fence=fence,
        seq=seq,
        plan=plan,
        digest=digest or payload_digest(plan),
    )


class Env:
    def __init__(self, tmp_path):
        self.m = module()
        self.path = tmp_path / "canonical.sqlite"
        self.store_id = uid()
        self.incarnation = uid()
        self.authority = ScopeAuthority(
            instance_id=uid(),
            evaluation_profile_id="evaluation-v1",
            evaluation_profile_fingerprint="a" * 64,
            evaluation_expires_at=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
        )
        self.limits = self.m.LedgerLimits(
            transaction_ms=1000,
            snapshot_parents=100,
            snapshot_bytes=262144,
            history_page=50,
            history_max=100,
            change_batch=50,
            change_bytes=262144,
            ledger_bytes=67108864,
            wal_bytes=16777216,
            min_free_bytes=134217728,
            change_rows=10000,
            receipt_rows=20000,
        )
        self.registration = Registration(
            digest="b" * 64,
            store_id=self.store_id,
            instance_id=self.authority.instance_id,
            listener_port=48123,
            worker_ids=("w_one", "w_two"),
            limits=self.m.HandoffLimits(**LIMITS),
        )
        self.active = [True]
        self.handles = []

    def guard(self):
        if not self.active[0]:
            raise RuntimeError("owner context missing")

    def make(self, handoff="default", **kwargs):
        options = dict(
            store_id=self.store_id,
            authority=self.authority,
            owner_incarnation=self.incarnation,
            limits=self.limits,
            assert_owner_context=self.guard,
            initialize=not self.path.exists(),
            handoff=self.registration if handoff == "default" else handoff,
        )
        options.update(kwargs)
        if options["handoff"] is None:
            del options["handoff"]
        ledger = self.m.SQLiteLedger.open(self.path, **options)
        self.handles.append(ledger)
        return ledger

    def restart(self, ledger, **kwargs):
        ledger.close()
        self.incarnation = uid()
        return self.make(initialize=False, **kwargs)

    def actor(self, ledger, principal="u_test", workspace=""):
        return CheckedActor(
            principal_id=principal,
            workspace_id=workspace,
            instance_id=self.authority.instance_id,
            evaluation_profile_fingerprint="a" * 64,
            owner_incarnation=ledger.owner_incarnation,
            trusted_scope=None,
        )

    def checked(self, ledger, worker_id="w_one", instance_id=None, digest=None):
        return CheckedWorker(
            worker_id=worker_id,
            instance_id=instance_id or uid(),
            owner_incarnation=ledger.owner_incarnation,
            store_instance_id=self.authority.instance_id,
            evaluation_profile_fingerprint="a" * 64,
            registration_digest=digest or self.registration.digest,
        )

    def hello(self, ledger, worker_id="w_one"):
        worker = self.checked(ledger, worker_id)
        ledger.register_instance(worker, worker_id)
        return worker

    def admitted(self, ledger, actor=None):
        actor = actor or self.actor(ledger)
        result = ledger.execute(actor, admit()).result
        (assignment_id,) = [
            row[0]
            for row in sql(
                ledger,
                "SELECT assignment_id FROM planning_assignments WHERE responsibility_id=? AND scope_version=?",
                (result.record.responsibility_id, result.record.scope_version),
            )
        ]
        return result, assignment_id


@pytest.fixture
def env(tmp_path, require_qualified_storage):
    m = module()
    runtime = m.inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, runtime.reason or "unqualified SQLite")
    environment = Env(tmp_path)
    yield environment
    environment.active[0] = True
    for handle in environment.handles:
        handle.close()


def assignment(ledger, assignment_id):
    return sql(
        ledger,
        "SELECT status,blocked_reason,fence,attempt_count,handoff_version FROM planning_assignments WHERE assignment_id=?",
        (assignment_id,),
    )[0]


def attempts(ledger, assignment_id):
    return sql(
        ledger,
        "SELECT attempt_no,status,close_basis,fence FROM planning_attempts WHERE assignment_id=? ORDER BY attempt_no",
        (assignment_id,),
    )


def claim(env, ledger, worker, assignment_id, **kwargs):
    return ledger.worker_execute(worker, envelope("claim", assignment_id), **kwargs)


# Version 1 preservation


def test_v1_expected_ddl_is_byte_identical():
    m = module()
    assert m._schema_statements() == m._schema_statements(1)
    joined = "\n".join([m._META_SQL, *m._schema_statements(1)])
    assert hashlib.sha256(joined.encode()).hexdigest() == V1_DDL_SHA256
    two = m._schema_statements(2)
    assert two[: len(m._schema_statements(1))] == m._schema_statements(1)
    assert two[len(m._schema_statements(1)) :] == m._handoff_statements()


def test_store_created_without_registration_stays_version_1_and_has_no_handoff_tables(env):
    ledger = env.make(handoff=None)
    assert ledger.schema_version == 1
    assert sql(ledger, "PRAGMA user_version") == [(1,)]
    assert sql(ledger, "SELECT schema_version FROM store_meta") == [(1,)]
    names = {row[0] for row in sql(ledger, "SELECT name FROM sqlite_master")}
    assert not names & set(HANDOFF_TABLES)
    result = ledger.execute(env.actor(ledger), admit())
    assert result.closed_attempts == frozenset()
    ledger.close()
    reopened = env.make(handoff=None, initialize=False)
    assert reopened.schema_version == 1


def test_v1_store_refuses_handoff_methods(env):
    ledger = env.make(handoff=None)
    actor = env.actor(ledger)
    record = ledger.execute(actor, admit()).result.record
    worker = env.checked(ledger)
    aid = uid()
    calls = [
        lambda: ledger.register_instance(worker, "w_one"),
        lambda: ledger.close_restart_attempts(ledger.owner_incarnation),
        lambda: ledger.sweep_expired(frozenset({(aid, 1)})),
        lambda: ledger.discover_candidates(8),
        lambda: ledger.assignment_identity(aid),
        lambda: ledger.worker_execute(worker, envelope("claim", aid)),
        lambda: ledger.worker_renew_check(
            worker, RenewRequest(protocol_version="1.0", assignment_id=aid, attempt_no=1, fence=1)
        ),
        lambda: ledger.worker_result("w_one", uid()),
        lambda: ledger.planning_handoff(actor, record.responsibility_id, {}, False),
    ]
    for call in calls:
        with pytest.raises(env.m.LedgerError) as caught:
            call()
        assert (caught.value.code, caught.value.outcome) == ("handoff_unsupported", "not_applied")


# Version 2 identity and schema


def test_v2_store_records_version_digest_and_exact_handoff_ddl(env):
    ledger = env.make()
    assert ledger.schema_version == 2
    assert sql(ledger, "PRAGMA user_version") == [(2,)]
    assert sql(ledger, "SELECT schema_version,initialized FROM store_meta") == [(2, 1)]
    stored = sql(
        ledger,
        "SELECT registration_digest,worker_ids_json,limits_json,listener_port FROM handoff_registration",
    )
    assert stored == [
        (
            "b" * 64,
            '["w_one","w_two"]',
            json.dumps(LIMITS, sort_keys=True, separators=(",", ":")),
            48123,
        )
    ]
    assert sql(ledger, "SELECT * FROM handoff_usage") == [(1, 0, 0)]
    expected = sorted(" ".join(s.split()) for s in [env.m._META_SQL, *env.m._schema_statements(2)])
    actual = sorted(
        " ".join(s.split())
        for (s,) in sql(ledger, "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL")
    )
    assert actual == expected
    secrets = json.dumps(sql(ledger, "SELECT * FROM handoff_registration"))
    assert "secret" not in secrets


def test_v1_store_opened_with_registration_is_refused(env):
    env.make(handoff=None).close()
    with pytest.raises(env.m.LedgerError) as caught:
        env.make(initialize=False)
    assert caught.value.code == "incompatible_store_identity_or_schema"
    assert env.make(handoff=None, initialize=False).schema_version == 1


@pytest.mark.parametrize("change", ["missing", "digest", "port", "workers", "limits"])
def test_v2_store_opened_without_or_with_changed_registration_is_refused(env, change):
    env.make().close()
    registration = {
        "missing": None,
        "digest": replace(env.registration, digest="c" * 64),
        "port": replace(env.registration, listener_port=48124),
        "workers": replace(env.registration, worker_ids=("w_one",)),
        "limits": replace(env.registration, limits=replace(env.registration.limits, lease_ms=1)),
    }[change]
    with pytest.raises(env.m.LedgerError) as caught:
        env.make(handoff=registration, initialize=False)
    expected = (
        "incompatible_store_identity_or_schema"
        if change == "missing"
        else "handoff_registration_mismatch"
    )
    assert caught.value.code == expected
    assert env.make(initialize=False).schema_version == 2


def test_interrupted_v2_initialisation_retry_requires_same_digest(env, monkeypatch):
    cls = env.m.SQLiteLedger
    commit = cls._commit

    def interrupt(self):
        commit(self)
        raise RuntimeError("interrupted after durable identity anchor")

    with monkeypatch.context() as patch:
        patch.setattr(cls, "_commit", interrupt)
        with pytest.raises(env.m.LedgerError) as caught:
            env.make()
        assert caught.value.outcome == "unknown"
    with pytest.raises(env.m.LedgerError) as caught:
        env.make(handoff=None, initialize=True)
    assert caught.value.code == "incompatible_store_identity_or_schema"
    with pytest.raises(env.m.LedgerError) as caught:
        env.make(handoff=replace(env.registration, digest="c" * 64), initialize=True)
    assert caught.value.code == "handoff_registration_mismatch"
    with pytest.raises(env.m.LedgerError, match="incompatible_store_identity_or_schema"):
        env.make(initialize=False)
    ledger = env.make(initialize=True)
    assert ledger.schema_version == 2
    assert sql(ledger, "SELECT registration_digest FROM handoff_registration") == [("b" * 64,)]


@pytest.mark.parametrize("damage", ["drop", "extra", "plain"])
def test_verify_schema_counts_unique_indexes_with_multiplicity(env, damage):
    ledger = env.make()
    if damage == "drop":
        sql(ledger, "DROP INDEX planning_attempts_one_open")
    elif damage == "extra":
        sql(
            ledger,
            "CREATE UNIQUE INDEX planning_attempts_extra ON planning_attempts(assignment_id) WHERE status='open'",
        )
    else:
        sql(ledger, "DROP INDEX planning_checkpoints_one_proposal")
        sql(
            ledger,
            "CREATE INDEX planning_checkpoints_one_proposal ON planning_checkpoints(assignment_id) WHERE kind='plan_proposal'",
        )
    ledger.close()
    with pytest.raises(env.m.LedgerError, match="incompatible_schema"):
        env.make(initialize=False)


def test_handoff_tables_are_strict_composite_and_immutable(env):
    ledger = env.make()
    actor = env.actor(ledger)
    record, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1))
    ledger.worker_execute(worker, envelope("release", aid, attempt_no=1, fence=1))
    pid = record.record.responsibility_id
    refused = [
        "UPDATE planning_attempts SET command_count=command_count+1 WHERE attempt_no=1",
        "UPDATE planning_checkpoints SET digest='" + "0" * 64 + "'",
        "UPDATE worker_receipts SET reason='x'",
        "DELETE FROM worker_receipts",
        "UPDATE planning_assignments SET fence=0",
        "UPDATE planning_assignments SET handoff_version=handoff_version",
        "UPDATE handoff_registration SET listener_port=2000",
        "UPDATE handoff_usage SET payload_bytes=0",
        "UPDATE worker_instances SET retired=0",
        "UPDATE worker_instances SET worker_id='w_two'",
        f"INSERT INTO planning_assignments VALUES ('u_test','','{pid}',1,'{uid()}','synthetic_plan',0,'queued',NULL,0,0,1,'{uid()}','t','t')",
        f"INSERT INTO planning_assignments VALUES ('u_test','','{pid}',2,'{uid()}','synthetic_plan',1,'queued',NULL,0,0,1,'{uid()}','t','t')",
        "UPDATE planning_assignments SET fence=1.5",
        "UPDATE planning_assignments SET status='blocked'",
    ]
    for statement in refused:
        with pytest.raises(Exception):
            sql(ledger, statement)
    # Cancelled assignments are final.
    ledger.execute(actor, control(record.record, "cancel"))
    with pytest.raises(Exception, match="immutable"):
        sql(ledger, "UPDATE planning_assignments SET handoff_version=handoff_version+1")
    strict = [row[0] for row in sql(ledger, "SELECT sql FROM sqlite_master WHERE type='table'")]
    assert all(s.rstrip().endswith("STRICT") for s in strict)


def test_unique_open_attempt_and_single_proposal_indexes(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    row = sql(ledger, "SELECT * FROM planning_attempts")[0]
    duplicate = (*row[:5], 2, *row[6:])
    with pytest.raises(Exception, match="UNIQUE"):
        sql(ledger, f"INSERT INTO planning_attempts VALUES ({','.join('?' * len(row))})", duplicate)
    accepted = ledger.detail(env.actor(ledger), row[2]).scope
    ledger.worker_execute(worker, propose_env(aid, 1, 1, 1, plan_for(accepted)))
    proposal = sql(ledger, "SELECT * FROM planning_checkpoints WHERE kind='plan_proposal'")[0]
    with pytest.raises(Exception, match="UNIQUE"):
        sql(
            ledger,
            f"INSERT INTO planning_checkpoints VALUES ({','.join('?' * len(proposal))})",
            (*proposal[:6], proposal[6] + 1, *proposal[7:]),
        )


# Assignment creation and parent separation


def test_admission_and_revision_create_one_assignment_per_scope_version(env):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    assert assignment(ledger, aid) == ("queued", None, 0, 0, 1)
    assert sql(
        ledger, "SELECT kind,owner_mediated,created_command_id FROM planning_assignments"
    ) == [("synthetic_plan", 1, result.command_id)]
    revised = ledger.execute(actor, control(result.record, "revise")).result
    assert assignment(ledger, aid)[0] == "cancelled"
    rows_ = sql(
        ledger,
        "SELECT scope_version,status,blocked_reason FROM planning_assignments ORDER BY scope_version",
    )
    assert rows_ == [(1, "cancelled", None), (2, "queued", None)]
    paused = ledger.execute(actor, control(revised.record, "pause")).result
    ledger.execute(actor, control(paused.record, "revise"))
    rows_ = sql(
        ledger,
        "SELECT scope_version,status,blocked_reason FROM planning_assignments ORDER BY scope_version",
    )
    assert rows_ == [
        (1, "cancelled", None),
        (2, "cancelled", None),
        (3, "blocked", "parent_not_eligible"),
    ]
    assert ledger.assignment_identity(aid) == ("u_test", "", result.record.responsibility_id, 1)
    assert ledger.assignment_identity(uid()) is None
    # A duplicate admission creates nothing.
    command = admit()
    ledger.execute(actor, command)
    before = rows(ledger, HANDOFF_TABLES)
    assert ledger.execute(actor, command).duplicate
    assert rows(ledger, HANDOFF_TABLES) == before


def test_handoff_writes_never_touch_parent_row_feed_heads_or_receipts(env):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    accepted = ledger.detail(actor, result.record.responsibility_id).scope
    worker = env.hello(ledger)
    before = rows(ledger, PARENT_TABLES)
    steps = [
        lambda: claim(env, ledger, worker, aid),
        lambda: ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1)),
        lambda: ledger.worker_execute(worker, checkpoint_env(aid, 1, 9, 2)),
        lambda: ledger.worker_execute(worker, envelope("release", aid, attempt_no=1, fence=1)),
        lambda: claim(env, ledger, worker, aid),
        lambda: ledger.sweep_expired(frozenset({(aid, 2)})),
        lambda: claim(env, ledger, worker, aid),
        lambda: ledger.worker_execute(worker, propose_env(aid, 3, 5, 1, plan_for(accepted))),
        lambda: ledger.register_instance(env.checked(ledger, "w_two"), "w_two"),
        lambda: ledger.close_restart_attempts(ledger.owner_incarnation),
    ]
    for step in steps:
        step()
        assert rows(ledger, PARENT_TABLES) == before
    assert assignment(ledger, aid)[0] == "awaiting_result_validation"


# Claim


def test_claim_creates_attempt_increments_fence_pins_versions_and_releases_scope_only(env):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    assert ledger.discover_candidates(8) == ((aid, "u_test", ""),)
    outcome = claim(env, ledger, worker, aid, discovery_calls=2)
    reply = outcome.result
    assert (reply.outcome, reply.reason, reply.attempt_no, reply.fence, reply.lease_ms) == (
        "applied",
        "claimed",
        1,
        1,
        30000,
    )
    assert not outcome.duplicate and outcome.granted == ((aid, 1), 1, "w_one")
    assert reply.prior_checkpoints == ()
    accepted = ledger.detail(actor, result.record.responsibility_id).scope
    released = reply.released_scope.model_dump()
    assert released == {
        "scope_version": 1,
        "title": accepted.title,
        "outcome": accepted.outcome,
        "completion_criteria": tuple(accepted.completion_criteria),
        "scope_digest": scope_digest(accepted),
    }
    text = reply.model_dump_json()
    assert result.record.responsibility_id not in text and "u_test" not in text
    assert assignment(ledger, aid) == ("active", None, 1, 1, 2)
    stored = sql(
        ledger,
        "SELECT worker_id,instance_id,owner_incarnation,parent_record_version,parent_control_version,fence,status,effect_certainty,command_count,discovery_calls FROM planning_attempts",
    )
    assert stored == [
        (
            "w_one",
            worker.instance_id,
            ledger.owner_incarnation,
            result.record.record_version,
            result.record.control_version,
            1,
            "open",
            "not_dispatched",
            1,
            2,
        )
    ]
    receipt = sql(ledger, "SELECT result_json FROM worker_receipts")[0][0]
    assert (
        json.loads(receipt)["released_scope"] is None and json.loads(receipt)["duplicate"] is False
    )
    assert ledger.discover_candidates(8) == ()


def test_duplicate_claim_returns_original_attempt_and_fence(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    command = envelope("claim", aid)
    original = ledger.worker_execute(worker, command)
    before = rows(ledger, HANDOFF_TABLES)
    again = ledger.worker_execute(worker, command)
    assert again.duplicate and again.result.duplicate and again.granted is None
    assert again.result.model_copy(update={"duplicate": False}) == original.result
    assert rows(ledger, HANDOFF_TABLES) == before
    # A new instance (e.g. after a lost reply) still finds the original.
    other = env.hello(ledger)
    assert ledger.worker_execute(other, command).result.fence == 1
    assert ledger.worker_result("w_one", command.command_id).attempt_no == 1
    # After the attempt closes, the replay holds the disposition only.
    ledger.worker_execute(other, envelope("release", aid, attempt_no=1, fence=1))
    ledger.sweep_expired(frozenset({(aid, 1)}))
    closed = ledger.worker_execute(other, command).result
    assert (closed.fence, closed.released_scope, closed.prior_checkpoints) == (1, None, ())


def test_changed_fields_under_same_command_id_conflict(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    command = envelope("claim", aid)
    ledger.worker_execute(worker, command)
    step = checkpoint_env(aid, 1, 1, 1)
    ledger.worker_execute(worker, step)
    before = rows(ledger, HANDOFF_TABLES)
    conflicts = [
        envelope("claim", uid(), command_id=command.command_id),
        envelope("release", aid, command_id=command.command_id, attempt_no=1, fence=1),
        checkpoint_env(aid, 1, 1, 1, payload={"step": 99}, command_id=step.command_id),
        checkpoint_env(aid, 1, 1, 2, command_id=step.command_id),
    ]
    for conflict in conflicts:
        with pytest.raises(env.m.LedgerError) as caught:
            ledger.worker_execute(worker, conflict)
        assert (caught.value.code, caught.value.outcome) == ("command_conflict", "not_applied")
    # The same command id belongs to another worker's key space.
    assert rows(ledger, HANDOFF_TABLES) == before
    other = env.hello(ledger, "w_two")
    assert (
        ledger.worker_execute(
            other, envelope("claim", aid, command_id=command.command_id)
        ).result.reason
        == "assignment_not_claimable"
    )


def test_second_claim_on_active_assignment_is_refused_by_ledger(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    first, second = env.hello(ledger), env.hello(ledger, "w_two")
    assert claim(env, ledger, first, aid).result.outcome == "applied"
    refused = claim(env, ledger, second, aid)
    assert (refused.result.outcome, refused.result.reason, refused.granted) == (
        "rejected",
        "assignment_not_claimable",
        None,
    )
    assert len(attempts(ledger, aid)) == 1
    unknown = claim(env, ledger, second, uid()).result
    assert (unknown.outcome, unknown.reason) == ("rejected", "unknown_assignment")
    assert sql(ledger, "SELECT count(*) FROM worker_receipts WHERE disposition='rejected'") == [
        (2,)
    ]


# Stale, expiry, sweep, limits and release


def test_stale_fence_attempt_scope_control_instance_or_incarnation_refused_and_recorded(env):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    cases = [
        (checkpoint_env(aid, 1, 7, 1), "stale_fence"),
        (checkpoint_env(aid, 2, 1, 1), "stale_fence"),
    ]
    for command, reason in cases:
        reply = ledger.worker_execute(worker, command).result
        assert (reply.outcome, reply.reason) == ("rejected", reason)
    # Control version changed under the attempt (no v2 coupling simulated).
    sql(ledger, "UPDATE responsibilities SET control_version=control_version+1")
    assert (
        ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1)).result.reason
        == "control_changed"
    )
    sql(ledger, "UPDATE responsibilities SET control_version=control_version-1")
    registration, ledger.handoff = ledger.handoff, None
    ledger.execute(actor, control(result.record, "revise"))
    ledger.handoff = registration
    assert (
        ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1)).result.reason == "scope_changed"
    )
    recorded = sql(
        ledger,
        "SELECT reason FROM worker_receipts WHERE disposition='rejected' ORDER BY committed_at",
    )
    assert sorted(r for (r,) in recorded) == [
        "control_changed",
        "scope_changed",
        "stale_fence",
        "stale_fence",
    ]
    before = rows(ledger, HANDOFF_TABLES)
    # Instance and incarnation refusals write nothing.
    retired = env.checked(ledger, instance_id=worker.instance_id)
    env.hello(ledger)  # a new hello retires the earlier instance
    for stale, code in [
        (retired, "stale_instance"),
        (env.checked(ledger), "stale_instance"),
        (retired.model_copy(update={"owner_incarnation": uid()}), "stale_incarnation"),
    ]:
        with pytest.raises(env.m.LedgerError) as caught:
            ledger.worker_execute(stale, checkpoint_env(aid, 1, 1, 1))
        assert (caught.value.code, caught.value.outcome) == (code, "not_applied")
    after = rows(ledger, HANDOFF_TABLES)
    hello_rows = {"worker_instances", "handoff_usage"}
    assert {k: v for k, v in after.items() if k not in hello_rows} == {
        k: v for k, v in before.items() if k not in hello_rows
    }
    with pytest.raises(env.m.LedgerError, match="checked_owner_context_mismatch"):
        ledger.worker_execute(env.checked(ledger, digest="c" * 64), checkpoint_env(aid, 1, 1, 1))


def test_write_after_expiry_commits_closure_then_refuses(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    outcome = ledger.worker_execute(
        worker, checkpoint_env(aid, 1, 1, 1), expired=frozenset({(aid, 1)})
    )
    reply = outcome.result
    assert (reply.outcome, reply.reason) == ("rejected", "lease_expired")
    assert reply.closure.model_dump() == {
        "attempt_no": 1,
        "close_basis": "lease_expired_fenced",
        "fence": 2,
    }
    assert outcome.closed == frozenset({(aid, 1)})
    assert attempts(ledger, aid) == [(1, "interrupted", "lease_expired_fenced", 1)]
    assert assignment(ledger, aid)[:3] == ("queued", None, 2)
    assert sql(ledger, "SELECT count(*) FROM planning_checkpoints") == [(0,)]
    # An absent or expired lease fact from the owner is also expiry.
    again = claim(env, ledger, worker, aid)
    lapsed = ledger.worker_execute(
        worker, checkpoint_env(aid, 2, 3, 1), lease_view={(aid, 2): LeaseFact(True, 0.0, None)}
    )
    assert lapsed.result.reason == "lease_expired" and again.result.fence == 3
    # Renew is a read-only check and refuses closed attempts.
    with pytest.raises(env.m.LedgerError) as caught:
        ledger.worker_renew_check(
            worker, RenewRequest(protocol_version="1.0", assignment_id=aid, attempt_no=2, fence=3)
        )
    assert (caught.value.code, caught.value.outcome) == ("attempt_closed", "not_applied")


def test_sweep_closes_expired_attempts_with_basis_and_fence(env):
    ledger = env.make()
    _, first = env.admitted(ledger)
    _, second = env.admitted(ledger)
    worker = env.hello(ledger)
    claim(env, ledger, worker, first)
    claim(env, ledger, worker, second)
    key = ledger.worker_renew_check(
        worker, RenewRequest(protocol_version="1.0", assignment_id=first, attempt_no=1, fence=1)
    )
    assert key == (first, 1)
    closed = ledger.sweep_expired(frozenset({(first, 1), (uid(), 1)}), renewals={(first, 1): 4})
    assert (first, 1) in closed
    assert attempts(ledger, first) == [(1, "interrupted", "lease_expired_fenced", 1)]
    assert sql(
        ledger, "SELECT renew_count FROM planning_attempts WHERE assignment_id=?", (first,)
    ) == [(4,)]
    assert assignment(ledger, first)[:3] == ("queued", None, 2)
    assert attempts(ledger, second) == [(1, "open", None, 1)]
    assert ledger.sweep_expired(frozenset({(first, 1)})) == frozenset({(first, 1)})
    assert assignment(ledger, first)[2] == 2
    assert ledger.sweep_expired(frozenset()) == frozenset()


def test_attempt_limit_counts_every_closure_and_blocks(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    accepted = ledger.detail(
        env.actor(ledger), sql(ledger, "SELECT responsibility_id FROM responsibilities")[0][0]
    ).scope
    claim(env, ledger, worker, aid)
    ledger.worker_execute(worker, envelope("release", aid, attempt_no=1, fence=1))
    claim(env, ledger, worker, aid)
    ledger.sweep_expired(frozenset({(aid, 2)}))
    claim(env, ledger, worker, aid)
    bad = plan_for(accepted, scope_digest="0" * 64)
    reply = ledger.worker_execute(worker, propose_env(aid, 3, 5, 1, bad)).result
    assert (
        reply.reason == "proposal_shape_invalid"
        and reply.closure.close_basis == "proposal_rejected"
    )
    assert assignment(ledger, aid)[:4] == ("blocked", "attempt_limit_reached", 6, 3)
    assert [row[2] for row in attempts(ledger, aid)] == [
        "worker_released",
        "lease_expired_fenced",
        "proposal_rejected",
    ]
    refused = claim(env, ledger, worker, aid).result
    assert (refused.outcome, refused.reason) == ("rejected", "attempt_limit_reached")
    assert ledger.discover_candidates(8) == ()


def test_release_closes_only_callers_current_attempt(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker, other = env.hello(ledger), env.hello(ledger, "w_two")
    claim(env, ledger, worker, aid)
    assert (
        ledger.worker_execute(other, envelope("release", aid, attempt_no=1, fence=1)).result.reason
        == "stale_fence"
    )
    assert (
        ledger.worker_execute(worker, envelope("release", aid, attempt_no=1, fence=2)).result.reason
        == "stale_fence"
    )
    assert attempts(ledger, aid) == [(1, "open", None, 1)]
    outcome = ledger.worker_execute(worker, envelope("release", aid, attempt_no=1, fence=1))
    assert outcome.result.outcome == "applied" and outcome.closed == frozenset({(aid, 1)})
    assert outcome.result.closure.model_dump() == {
        "attempt_no": 1,
        "close_basis": "worker_released",
        "fence": 2,
    }
    assert assignment(ledger, aid)[:3] == ("queued", None, 2)
    again = ledger.worker_execute(worker, envelope("release", aid, attempt_no=1, fence=1)).result
    assert (again.outcome, again.reason) == ("rejected", "attempt_closed")


# Checkpoints and proposals


def test_checkpoint_sequence_count_and_byte_limits(env):
    env.registration = replace(
        env.registration,
        limits=replace(env.registration.limits, checkpoints_per_attempt=3, checkpoint_bytes=64),
    )
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    cases = [
        (checkpoint_env(aid, 1, 1, 2), "rejected", "checkpoint_sequence_invalid"),
        (checkpoint_env(aid, 1, 1, 1, payload={"x": "y" * 64}), "rejected", "checkpoint_too_large"),
        (checkpoint_env(aid, 1, 1, 1, digest="0" * 64), "rejected", "digest_mismatch"),
        (checkpoint_env(aid, 1, 1, 1), "applied", "checkpoint_recorded"),
        (checkpoint_env(aid, 1, 1, 1), "rejected", "checkpoint_sequence_invalid"),
        (checkpoint_env(aid, 1, 1, 2), "applied", "checkpoint_recorded"),
        (checkpoint_env(aid, 1, 1, 3), "applied", "checkpoint_recorded"),
        (checkpoint_env(aid, 1, 1, 4), "rejected", "checkpoint_limit_reached"),
    ]
    for command, outcome, reason in cases:
        reply = ledger.worker_execute(worker, command).result
        assert (reply.outcome, reply.reason) == (outcome, reason)
    stored = sql(
        ledger, "SELECT seq,kind,payload_json,payload_bytes FROM planning_checkpoints ORDER BY seq"
    )
    assert stored == [(n, "progress", f'{{"step":{n}}}', len(f'{{"step":{n}}}')) for n in (1, 2, 3)]
    assert sql(
        ledger, "SELECT checkpoint_count,checkpoint_bytes,command_count FROM planning_attempts"
    ) == [(3, sum(row[3] for row in stored), 4)]
    assert attempts(ledger, aid) == [(1, "open", None, 1)]


def test_proposal_pass_sets_awaiting_result_validation_and_parent_unchanged(env):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1))
    accepted = ledger.detail(actor, result.record.responsibility_id).scope
    parent = rows(ledger, PARENT_TABLES)
    plan = plan_for(accepted)
    outcome = ledger.worker_execute(worker, propose_env(aid, 1, 1, 2, plan))
    reply = outcome.result
    assert (reply.outcome, reply.reason, reply.checkpoint_seq, reply.digest, reply.closure) == (
        "applied",
        "proposal_recorded",
        2,
        payload_digest(plan),
        None,
    )
    assert outcome.closed == frozenset({(aid, 1)})
    assert attempts(ledger, aid) == [(1, "succeeded", None, 1)]
    assert assignment(ledger, aid)[:3] == ("awaiting_result_validation", None, 1)
    assert rows(ledger, PARENT_TABLES) == parent
    assert ledger.detail(actor, result.record.responsibility_id).record.state == "waiting"
    assert ledger.discover_candidates(8) == ()


@pytest.mark.parametrize("fault", ["shape", "digest", "size"])
def test_failed_proposal_stores_no_payload_and_fails_attempt(env, fault):
    if fault == "size":
        env.registration = replace(
            env.registration, limits=replace(env.registration.limits, proposal_bytes=128)
        )
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    accepted = ledger.detail(actor, result.record.responsibility_id).scope
    plan = plan_for(accepted, scope_version=2) if fault == "shape" else plan_for(accepted)
    digest = "0" * 64 if fault == "digest" else None
    reply = ledger.worker_execute(worker, propose_env(aid, 1, 1, 1, plan, digest=digest)).result
    reason = {
        "shape": "proposal_shape_invalid",
        "digest": "proposal_digest_mismatch",
        "size": "proposal_too_large",
    }[fault]
    assert (reply.outcome, reply.reason) == ("rejected", reason)
    assert reply.closure.model_dump() == {
        "attempt_no": 1,
        "close_basis": "proposal_rejected",
        "fence": 2,
    }
    assert sql(ledger, "SELECT count(*) FROM planning_checkpoints") == [(0,)]
    assert attempts(ledger, aid) == [(1, "failed", "proposal_rejected", 1)]
    assert assignment(ledger, aid)[:3] == ("queued", None, 2)


def test_claim_returns_prior_verified_checkpoints_with_rechecked_digests(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1, payload={"note": "资料", "n": 1}))
    ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 2))
    ledger.sweep_expired(frozenset({(aid, 1)}))
    command = envelope("claim", aid)
    reply = ledger.worker_execute(env.hello(ledger, "w_two"), command).result
    assert reply.attempt_no == 2 and reply.fence == 3
    assert [
        (c.attempt_no, c.seq, c.kind, c.payload, c.digest) for c in reply.prior_checkpoints
    ] == [
        (1, 1, "progress", {"note": "资料", "n": 1}, payload_digest({"note": "资料", "n": 1})),
        (1, 2, "progress", {"step": 2}, payload_digest({"step": 2})),
    ]
    assert (
        ledger.worker_result("w_two", command.command_id).prior_checkpoints
        == reply.prior_checkpoints
    )


def test_prior_checkpoint_digest_mismatch_is_integrity_failure(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1))
    ledger.sweep_expired(frozenset({(aid, 1)}))
    sql(ledger, "DROP TRIGGER planning_checkpoints_no_update")
    sql(ledger, "UPDATE planning_checkpoints SET payload_json='{\"step\":9}'")
    before = rows(ledger, HANDOFF_TABLES)
    with pytest.raises(env.m.LedgerError) as caught:
        claim(env, ledger, worker, aid)
    assert caught.value.code == "storage_integrity_unavailable"
    assert rows(ledger, HANDOFF_TABLES) == before
    assert not ledger._connection.in_transaction


# User controls (version 2, same transaction)


@pytest.mark.parametrize(
    "operation,status,reason",
    [
        ("pause", "blocked", "parent_not_eligible"),
        ("cancel", "cancelled", None),
        ("revise", "cancelled", None),
    ],
)
def test_pause_cancel_and_revision_close_open_attempt_in_control_transaction(
    env, monkeypatch, operation, status, reason
):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1))
    # The closure belongs to the control's transaction: a failing control rolls it back.
    original = ledger._run

    def fail(query, parameters=()):
        if query.lstrip().upper().startswith("INSERT INTO CHANGES"):
            raise RuntimeError("injected control failure")
        return original(query, parameters)

    before = rows(ledger, HANDOFF_TABLES)
    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_run", fail)
        with pytest.raises(env.m.LedgerError):
            ledger.execute(actor, control(result.record, operation))
    assert rows(ledger, HANDOFF_TABLES) == before
    outcome = ledger.execute(actor, control(result.record, operation))
    assert outcome.result.outcome == "applied"
    assert outcome.closed_attempts == frozenset({(aid, 1)})
    assert attempts(ledger, aid) == [(1, "cancelled", "owner_control", 1)]
    assert assignment(ledger, aid)[:3] == (status, reason, 2)
    assert sql(ledger, "SELECT count(*) FROM planning_checkpoints") == [(1,)]
    reply = ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 2)).result
    assert (reply.outcome, reply.reason) == ("rejected", "attempt_closed")
    assert ledger.execute(actor, control(result.record, operation)).closed_attempts == frozenset()


def test_resume_requeues_parent_not_eligible_but_never_recorded_proposal(env):
    ledger = env.make()
    actor = env.actor(ledger)
    first, a1 = env.admitted(ledger, actor)
    second, a2 = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, a1)
    ledger.worker_execute(worker, checkpoint_env(a1, 1, 1, 1))
    paused = ledger.execute(actor, control(first.record, "pause")).result
    assert assignment(ledger, a1)[:2] == ("blocked", "parent_not_eligible")
    assert claim(env, ledger, worker, a1).result.reason == "parent_not_eligible"
    ledger.execute(actor, control(paused.record, "resume"))
    assert assignment(ledger, a1)[:2] == ("queued", None)
    reply = claim(env, ledger, worker, a1).result
    assert [(c.attempt_no, c.seq) for c in reply.prior_checkpoints] == [(1, 1)]
    accepted = ledger.detail(actor, second.record.responsibility_id).scope
    claim(env, ledger, worker, a2)
    ledger.worker_execute(worker, propose_env(a2, 1, 1, 1, plan_for(accepted)))
    version = assignment(ledger, a2)[4]
    paused = ledger.execute(actor, control(second.record, "pause")).result
    resumed = ledger.execute(actor, control(paused.record, "resume")).result
    assert resumed.record.state == "waiting"
    assert assignment(ledger, a2) == ("awaiting_result_validation", None, 1, 1, version)
    assert a2 not in [c[0] for c in ledger.discover_candidates(8)]


def test_rejected_control_changes_no_handoff_row(env):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    before = rows(ledger, HANDOFF_TABLES)
    stale = control(
        result.record, "pause", expected_control_version=result.record.control_version + 5
    )
    outcome = ledger.execute(actor, stale)
    assert outcome.result.outcome == "rejected" and outcome.closed_attempts == frozenset()
    resume = ledger.execute(actor, control(result.record, "resume"))
    assert resume.result.outcome == "rejected"
    assert ledger.execute(actor, stale).duplicate
    assert rows(ledger, HANDOFF_TABLES) == before


# Restart, capacity, view, result


def test_restart_closure_interrupts_prior_incarnation_attempts(env):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    paused_result, paused_aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    ledger.execute(actor, control(paused_result.record, "pause"))
    ledger = env.restart(ledger)
    with pytest.raises(env.m.LedgerError, match="checked_owner_context_mismatch"):
        ledger.close_restart_attempts(uid())
    closed = ledger.close_restart_attempts(ledger.owner_incarnation)
    assert closed == frozenset({(aid, 1)})
    assert attempts(ledger, aid) == [(1, "interrupted", "owner_restart", 1)]
    assert assignment(ledger, aid)[:3] == ("queued", None, 2)
    assert assignment(ledger, paused_aid)[:2] == ("blocked", "parent_not_eligible")
    assert sql(ledger, "SELECT retired FROM worker_instances") == [(1,)]
    assert ledger.close_restart_attempts(ledger.owner_incarnation) == frozenset()
    with pytest.raises(env.m.LedgerError, match="stale_incarnation"):
        ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1))
    fresh = env.hello(ledger)
    reply = ledger.worker_execute(fresh, checkpoint_env(aid, 1, 1, 1)).result
    assert reply.reason == "attempt_closed"
    assert ledger.discover_candidates(8) == ((aid, "u_test", ""),)
    ledger.close()
    inspection = env.make(initialize=False, read_only=True)
    with pytest.raises(env.m.LedgerError, match="read_only"):
        inspection.close_restart_attempts(inspection.owner_incarnation)


def test_handoff_counter_refuses_worker_write_but_not_owner_writes(env):
    env.registration = replace(
        env.registration, limits=replace(env.registration.limits, handoff_bytes=2048)
    )
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    before = rows(ledger, HANDOFF_TABLES)
    big = checkpoint_env(aid, 1, 1, 1, payload={"x": "y" * 1500})
    with pytest.raises(env.m.LedgerError) as caught:
        ledger.worker_execute(worker, big)
    assert (caught.value.code, caught.value.outcome) == (
        "handoff_capacity_exhausted",
        "not_applied",
    )
    assert rows(ledger, HANDOFF_TABLES) == before
    usage = sql(ledger, "SELECT payload_bytes,row_count FROM handoff_usage")[0]
    receipts = sum(
        len(r.encode()) for (r,) in sql(ledger, "SELECT result_json FROM worker_receipts")
    )
    assert usage == (receipts, 4)  # instance, assignment, attempt, receipt
    # Owner-originated writes are counted, never refused.
    paused = ledger.execute(actor, control(result.record, "pause")).result
    assert paused.outcome == "applied"
    ledger.execute(actor, control(paused.record, "revise"))
    env.admitted(ledger, actor)
    assert ledger.close_restart_attempts(ledger.owner_incarnation) == frozenset()
    assert sql(ledger, "SELECT row_count FROM handoff_usage") == [(6,)]
    ledger.close()
    assert env.make(initialize=False).schema_version == 2


def test_handoff_view_reads_parent_cut_in_same_transaction_and_never_writes(env, monkeypatch):
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    worker = env.hello(ledger)
    claim(env, ledger, worker, aid)
    ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1))
    pid = result.record.responsibility_id
    before = rows(ledger, (*HANDOFF_TABLES, *PARENT_TABLES))
    original = ledger._run
    seen = []

    def observe(query, parameters=()):
        seen.append((query.split()[0].upper(), ledger._connection.in_transaction))
        return original(query, parameters)

    monkeypatch.setattr(ledger, "_run", observe)
    view = ledger.planning_handoff(
        actor, pid, {(aid, 1): LeaseFact(False, 1.0, "2999-01-01T00:00:00Z")}, False
    )
    monkeypatch.undo()
    assert [kind for kind, _ in seen].count("BEGIN") == 1
    assert {kind for kind, _ in seen} <= {"BEGIN", "SELECT", "COMMIT"}
    assert all(inside for kind, inside in seen if kind == "SELECT")
    assert rows(ledger, (*HANDOFF_TABLES, *PARENT_TABLES)) == before
    record = ledger.detail(actor, pid).record
    assert view.parent.model_dump() == {
        "state": "waiting",
        "blocker": "execution_unavailable",
        "record_version": record.record_version,
        "scope_version": 1,
        "control_version": record.control_version,
        "last_seq": record.last_seq,
    }
    assert (view.synthetic_exercise, view.plan_adopted, view.min_read_interval_ms) == (
        True,
        False,
        2000,
    )
    (item,) = view.assignments
    assert view.handoff_version == item.handoff_version == 3
    assert (
        item.status,
        item.ownership,
        item.holder_worker_id,
        item.fence_version,
        item.attempt_limit,
    ) == ("active", "active", "w_one", 1, 3)
    assert item.last_contact_at == "2999-01-01T00:00:00Z"
    assert (item.last_checkpoint_seq, item.last_checkpoint_attempt) == (1, 1)
    assert item.attempts[0].checkpoints[0].digest == payload_digest({"step": 1})
    assert "payload" not in item.attempts[0].checkpoints[0].model_dump()
    expired = ledger.planning_handoff(actor, pid, {(aid, 1): LeaseFact(True, 1.0, None)}, False)
    assert expired.assignments[0].ownership == "expired"
    assert ledger.planning_handoff(actor, pid, {}, False).assignments[0].ownership == "unknown"
    assert (
        ledger.planning_handoff(actor, pid, {(aid, 1): LeaseFact(False, 1.0, None)}, True)
        .assignments[0]
        .ownership
        == "unknown"
    )
    accepted = ledger.detail(actor, pid).scope
    ledger.worker_execute(worker, propose_env(aid, 1, 1, 2, plan_for(accepted)))
    done = ledger.planning_handoff(actor, pid, {}, False).assignments[0]
    assert (done.ownership, done.holder_worker_id, done.proposal.adopted, done.proposal.seq) == (
        "absent",
        None,
        False,
        2,
    )
    assert done.proposal.plan.model_dump(mode="json") == plan_for(accepted)


def test_cross_scope_handoff_view_is_not_found(env):
    ledger = env.make()
    actor = env.actor(ledger)
    result, _ = env.admitted(ledger, actor)
    pid = result.record.responsibility_id
    assert ledger.planning_handoff(env.actor(ledger, "u_other"), pid, {}, False) is None
    assert ledger.planning_handoff(env.actor(ledger, workspace="ws_other"), pid, {}, False) is None
    assert ledger.planning_handoff(actor, uid(), {}, False) is None
    assert ledger.planning_handoff(actor, pid, {}, False).responsibility_id == pid


def test_worker_result_missing_receipt_is_unknown(env):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    with pytest.raises(env.m.LedgerError) as caught:
        ledger.worker_result("w_one", uid())
    assert (caught.value.code, caught.value.outcome) == ("original_unresolved", "unknown")
    command = envelope("claim", aid)
    original = ledger.worker_execute(worker, command).result
    assert (
        ledger.worker_result("w_one", command.command_id).model_copy(update={"duplicate": False})
        == original
    )
    with pytest.raises(env.m.LedgerError) as caught:
        ledger.worker_result("w_two", command.command_id)
    assert caught.value.outcome == "unknown"


# Fault cuts


@pytest.mark.parametrize("phase", ["before", "after"])
@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO PLANNING_ATTEMPTS",
        "UPDATE PLANNING_ASSIGNMENTS",
        "INSERT INTO WORKER_RECEIPTS",
        "UPDATE HANDOFF_USAGE",
        "INSERT INTO PLANNING_CHECKPOINTS",
        "UPDATE PLANNING_ATTEMPTS",
        "COMMIT",
    ],
)
def test_fault_before_and_after_each_handoff_bundle_component_rolls_back_or_keeps_original(
    env, monkeypatch, statement, phase
):
    ledger = env.make()
    _, aid = env.admitted(ledger)
    worker = env.hello(ledger)
    claimed = claim(env, ledger, worker, aid).result
    # Claim covers attempts/assignment/receipt/usage; checkpoint covers the rest.
    command = (
        envelope("claim", aid)
        if statement in {"INSERT INTO PLANNING_ATTEMPTS"}
        else checkpoint_env(aid, 1, 1, 1)
    )
    if statement == "INSERT INTO PLANNING_ATTEMPTS":
        ledger.worker_execute(worker, envelope("release", aid, attempt_no=1, fence=1))
    before = rows(ledger, HANDOFF_TABLES)
    original = ledger._run
    cuts = []

    def fail(query, parameters=()):
        selected = query.lstrip().upper().startswith(statement)
        if selected and phase == "before":
            cuts.append(statement)
            raise RuntimeError("injected handoff fault")
        result = original(query, parameters)
        if selected and phase == "after":
            cuts.append(statement)
            raise RuntimeError("injected handoff fault")
        return result

    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_run", fail)
        with pytest.raises(env.m.LedgerError) as caught:
            ledger.worker_execute(worker, command)
    assert cuts[:1] == [statement]
    assert not ledger._connection.in_transaction
    if statement == "COMMIT" and phase == "after":
        # Durable but unacknowledged: unknown, and the original is recoverable.
        assert caught.value.outcome == "unknown"
        found = ledger.worker_result("w_one", command.command_id)
        assert found.outcome == "applied"
        assert ledger.worker_execute(worker, command).duplicate
    else:
        assert caught.value.outcome == ("unknown" if statement == "COMMIT" else "not_applied")
        assert rows(ledger, HANDOFF_TABLES) == before
        with pytest.raises(env.m.LedgerError, match="original_unresolved"):
            ledger.worker_result("w_one", command.command_id)
        assert ledger.worker_execute(worker, command).result.outcome == "applied"
    assert claimed.fence == 1


def test_hello_and_garbage_receipts_are_charged_and_bounded_per_worker(env):
    """Review I1/M6: every handoff row is charged against the handoff budget and
    each worker's instances and receipts are bounded by its share, so neither
    repeated hello nor garbage commands can reach the whole-file limits."""
    env.registration = replace(
        env.registration, limits=replace(env.registration.limits, handoff_bytes=16384)
    )
    ledger = env.make()
    actor = env.actor(ledger)
    result, aid = env.admitted(ledger, actor)
    refused = None
    for count in range(1, 200):
        try:
            flooder = env.hello(ledger)
        except env.m.LedgerError as error:
            refused = (count, error.code, error.outcome)
            break
    assert refused is not None and refused[0] < 100, refused
    assert refused[1:] == ("handoff_capacity_exhausted", "not_applied")
    instances = sql(ledger, "SELECT count(*) FROM worker_instances")[0][0]
    with pytest.raises(env.m.LedgerError, match="handoff_capacity_exhausted"):
        ledger.worker_execute(flooder, envelope("claim", uid()))
    assert sql(ledger, "SELECT count(*) FROM worker_receipts")[0][0] == 0
    assert sql(ledger, "SELECT count(*) FROM worker_instances")[0][0] == instances
    # The other worker's share is intact, and user commands still apply.
    other = env.hello(ledger, "w_two")
    assert claim(env, ledger, other, aid).result.outcome == "applied"
    for _ in range(100):
        try:
            ledger.worker_execute(other, envelope("claim", uid()))
        except env.m.LedgerError as error:
            assert error.code == "handoff_capacity_exhausted"
            break
    else:
        raise AssertionError("garbage receipts were never bounded")
    assert ledger.execute(actor, admit()).result.outcome == "applied"
    assert ledger.execute(actor, control(result.record, "pause")).result.outcome == "applied"


def test_changed_payload_with_original_claimed_digest_is_a_conflict(env):
    """Review M1: the fingerprint uses the server-computed payload digest."""
    ledger = env.make()
    result, aid = env.admitted(ledger, env.actor(ledger))
    worker = env.hello(ledger)
    fence = claim(env, ledger, worker, aid).result.fence
    command_id = uid()
    first = checkpoint_env(aid, 1, fence, 1, payload={"step": 1}, command_id=command_id)
    assert ledger.worker_execute(worker, first).result.outcome == "applied"
    changed = checkpoint_env(
        aid,
        1,
        fence,
        1,
        payload={"step": "changed"},
        digest=payload_digest({"step": 1}),
        command_id=command_id,
    )
    with pytest.raises(env.m.LedgerError, match="command_conflict"):
        ledger.worker_execute(worker, changed)
