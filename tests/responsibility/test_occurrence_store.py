"""N6's SQL boundary, with the real owner-facing store and a fixture U2 adapter."""

from datetime import UTC, datetime, timedelta
import json
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

import pytest


def test_occurrence_schema_charges_records_and_pins_binding(database):
    from deeptutor.services.responsibility.occurrence_schema import N6_PAYLOADS, N6_RECORDS

    assert database.execute("SELECT digest FROM n6_binding").fetchone() == ("a" * 64,)
    assert database.execute("SELECT row_count,payload_bytes FROM handoff_usage").fetchone() == (
        0,
        0,
    )
    with pytest.raises(sqlite3.IntegrityError):
        database.execute("UPDATE n6_binding SET digest=?", ("b" * 64,))
    assert {table for table, _ in N6_PAYLOADS} <= set(N6_RECORDS)


@pytest.fixture
def database():
    from deeptutor.services.responsibility.occurrence_schema import occurrence_statements

    with sqlite3.connect(":memory:") as connection:
        connection.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE handoff_usage(singleton INTEGER PRIMARY KEY,row_count INT,payload_bytes INT);
            INSERT INTO handoff_usage VALUES(1,0,0);
            CREATE TABLE scope_versions(account_id TEXT,workspace_id TEXT,responsibility_id TEXT,
                scope_version INTEGER,scope_json TEXT,
                PRIMARY KEY(account_id,workspace_id,responsibility_id,scope_version));
            CREATE TABLE u2_runs(run_id TEXT PRIMARY KEY,account_id TEXT,workspace_id TEXT,responsibility_id TEXT,
                scope_version INTEGER,status TEXT, occurrence_id TEXT UNIQUE REFERENCES n6_occurrences,
                deadline_at TEXT,reason TEXT);
            CREATE TABLE u2_attempts(run_id TEXT REFERENCES u2_runs);
            CREATE TABLE u2_artifacts(run_id TEXT REFERENCES u2_runs,name TEXT,sha256 TEXT,body BLOB,
                PRIMARY KEY(run_id,name));
            CREATE TABLE effect_intents(intent_id TEXT PRIMARY KEY,account_id TEXT,workspace_id TEXT,
                responsibility_id TEXT,status TEXT,generation INTEGER NOT NULL DEFAULT 1);
            CREATE TABLE effect_intent_versions(intent_id TEXT REFERENCES effect_intents,
                generation INTEGER NOT NULL,canonical_json TEXT NOT NULL,digest TEXT NOT NULL,
                PRIMARY KEY(intent_id,generation));
            CREATE TABLE effect_attempts(intent_id TEXT PRIMARY KEY,operation_id TEXT,outcome TEXT);
        """)
        for statement in occurrence_statements():
            connection.execute(statement)
        connection.execute("INSERT INTO n6_binding VALUES(1,?)", ("a" * 64,))
        yield connection


class Refusal(RuntimeError):
    @property
    def code(self):
        return self.args[0]


class Fixture:
    def __init__(self, database):
        from deeptutor.services.responsibility.occurrence_store import OccurrenceStore

        self.database = database
        self.clock = datetime(2026, 1, 1, 12, tzinfo=UTC)
        self.real_time = "2026-01-01T00:00:00Z"
        self.records = {}
        self.room = True
        self.clock_error = None
        self.start_error = None
        self.store = OccurrenceStore(
            run=lambda sql, args=(): self.database.execute(sql, args).fetchall(),
            current=self.records.get,
            error=Refusal,
            clock=self.observe_time,
            now=lambda: self.real_time,
            has_space=lambda **_: self.room,
            u2=self,
            binding=SimpleNamespace(digest="a" * 64),
            evaluation_expires_at="2026-01-03T00:00:00Z",
            fake_targets=lambda _: ({"target": "test-fixture", "audience": "test-owner"},),
        )

    def observe_time(self):
        if self.clock_error:
            raise self.clock_error
        return self.clock

    def parent(self, title="Course reading", account="account", workspace="workspace"):
        key = (account, workspace, str(uuid4()))
        self.records[key] = SimpleNamespace(
            state="waiting", blocker="execution_unavailable", scope_version=1, control_version=1
        )
        scope = json.dumps({"title": title, "scope_version": 1})
        self.database.execute("INSERT INTO scope_versions VALUES(?,?,?,?,?)", (*key, 1, scope))
        return key

    def start_occurrence(self, key, record, occurrence_id):
        run_id = str(uuid4())
        self.database.execute(
            "INSERT INTO u2_runs VALUES(?,?,?,?,?,'queued',?,?,NULL)",
            (run_id, *key, record.scope_version, occurrence_id, "2026-01-02T00:00:00Z"),
        )
        if self.start_error:
            raise self.start_error
        return run_id

    def halt_occurrence(self, occurrence_id, reason, *, resumable=False):
        if not resumable:
            self.database.execute(
                "UPDATE u2_runs SET status='cancelled',reason=? WHERE occurrence_id=?",
                (reason, occurrence_id),
            )

    def expire(self, run_ids):
        self.database.executemany(
            "UPDATE u2_runs SET status='blocked' WHERE run_id=?", [(run_id,) for run_id in run_ids]
        )

    def complete(self, run_id):
        from deeptutor.u2_fixture.workload import ARTIFACT_NAMES, digest

        self.database.execute("UPDATE u2_runs SET status='complete' WHERE run_id=?", (run_id,))
        self.database.executemany(
            "INSERT INTO u2_artifacts VALUES(?,?,?,?)",
            [(run_id, name, digest(name.encode()), name.encode()) for name in ARTIFACT_NAMES],
        )

    def prepare_fake(self, *, key, record, notice_id, digest, target, audience):
        from deeptutor.services.responsibility.effects import canonical_action
        from deeptutor.services.responsibility.effects_models import ActionContext
        from deeptutor.services.responsibility.occurrence_policy import notice_draft

        intent_id = str(uuid4())
        context = ActionContext(
            account_id=key[0],
            workspace_id=key[1],
            responsibility_id=key[2],
            store_epoch=str(uuid4()),
            scope_version=record.scope_version,
            permission_id=str(uuid4()),
            permission_version=1,
        )
        raw, payload_digest = canonical_action(
            context, notice_draft(notice_id, digest, target, audience)
        )
        self.database.execute(
            """INSERT INTO effect_intents
                                 (intent_id,account_id,workspace_id,responsibility_id,status)
                                 VALUES (?,?,?,?,'queued')""",
            (intent_id, *key),
        )
        self.database.execute(
            "INSERT INTO effect_intent_versions VALUES (?,1,?,?)",
            (intent_id, raw.decode(), payload_digest),
        )
        return intent_id

    def envelope(self, key, operation, **fields):
        from deeptutor.services.responsibility.occurrence_models import OccurrenceEnvelope

        view = self.store.view(key, read_only=False)
        return OccurrenceEnvelope.model_validate(
            {
                "command_id": str(uuid4()),
                "command": {
                    "operation": operation,
                    "expected_scope_version": view.scope_version,
                    "expected_control_version": view.control_version,
                    "expected_policy_revision": view.policy.revision if view.policy else 0,
                    **fields,
                },
            }
        )

    def configure(
        self,
        key,
        *,
        grant_kind="named",
        reuse_grant_id=None,
        maximum=1,
        quiet=(None, None),
        triggers=("schedule", "event", "context"),
    ):
        return self.envelope(
            key,
            "configure",
            grant_kind=grant_kind,
            reuse_grant_id=reuse_grant_id,
            max_occurrences=maximum,
            expires_at="2026-01-03T00:00:00Z",
            schedule={
                "zone": "UTC",
                "minute_of_day": 720,
                "grace_minutes": 90,
                "triggers": triggers,
                "quiet_start_minute": quiet[0],
                "quiet_end_minute": quiet[1],
                "max_notices_per_day": 1,
            },
        )

    def command(self, key, envelope, *, prepare_fake=None):
        self.database.commit()
        with self.database:
            self.database.execute("BEGIN IMMEDIATE")
            return self.store.command(key, envelope, prepare_fake=prepare_fake)

    def tick(self, key, *, denied=False):
        self.database.commit()
        with self.database:
            self.database.execute("BEGIN IMMEDIATE")
            return self.store.tick(key, denied=denied)

    def view(self, key):
        return self.store.view(key, read_only=False)


@pytest.fixture
def fixture(database):
    return Fixture(database)


def test_replay_precedes_version_checks_and_uuid_conflicts_are_scoped(fixture):
    key, other = fixture.parent(), fixture.parent()
    envelope = fixture.configure(key)
    first = fixture.command(key, envelope)
    assert not first.duplicate
    assert fixture.command(key, envelope).duplicate
    assert fixture.store.result(key, envelope.command_id) == first
    assert fixture.store.result(other, envelope.command_id) is None
    with pytest.raises(Refusal, match="command_conflict"):
        fixture.command(other, envelope)
    fixture.store.verify()


def test_reusable_grant_is_explicit_scope_bound_and_shared_for_lifetime(fixture):
    origin, matching, unrelated = (
        fixture.parent(),
        fixture.parent(),
        fixture.parent("Different scope"),
    )
    fixture.command(origin, fixture.configure(origin, grant_kind="reusable"))
    grant = fixture.view(origin).policy.grant_id
    assert fixture.view(matching).policy is None
    with pytest.raises(Refusal):
        fixture.command(
            unrelated, fixture.configure(unrelated, grant_kind="reusable", reuse_grant_id=grant)
        )
    fixture.command(
        matching, fixture.configure(matching, grant_kind="reusable", reuse_grant_id=grant)
    )
    assert fixture.tick(origin)
    fixture.tick(matching)
    assert fixture.view(matching).policy.admissions_used == 1
    assert all(row.disposition != "admitted" for row in fixture.view(matching).occurrences)
    fixture.command(matching, fixture.envelope(matching, "revoke"))
    assert fixture.view(origin).policy.state == "revoked"
    assert fixture.view(origin).occurrences[0].work_state == "cancelled"
    fixture.store.verify()


def test_reusable_slot_coalesces_across_parents_and_trigger_forms(fixture):
    origin, matching, independent = fixture.parent(), fixture.parent(), fixture.parent()
    fixture.command(origin, fixture.configure(origin, grant_kind="reusable", maximum=3))
    grant = fixture.view(origin).policy.grant_id
    fixture.command(
        matching,
        fixture.configure(matching, grant_kind="reusable", reuse_grant_id=grant, maximum=3),
    )
    fixture.command(independent, fixture.configure(independent, maximum=3))
    event = dict(trigger="event", event_id=str(uuid4()), slot_at="2026-01-01T12:00:00Z")
    first = fixture.command(origin, fixture.envelope(origin, "signal", **event))
    with pytest.raises(Refusal, match="occurrence_signal_conflict"):
        fixture.command(
            matching, fixture.envelope(matching, "signal", **{**event, "trigger": "context"})
        )
    assert fixture.tick(matching)
    duplicate = fixture.command(matching, fixture.envelope(matching, "signal", **event))
    [entry] = fixture.view(matching).occurrences
    assert (entry.disposition, entry.reason, entry.run_id) == (
        "suppressed",
        "equivalent_occurrence",
        None,
    )
    assert duplicate.occurrence_id == entry.occurrence_id != first.occurrence_id
    assert fixture.view(matching).policy.admissions_used == 1
    fixture.command(
        independent, fixture.envelope(independent, "signal", **{**event, "trigger": "context"})
    )
    assert fixture.view(independent).policy.admissions_used == 1
    fixture.store.verify()


def test_verify_rejects_duplicate_grant_admission(fixture):
    origin, matching = fixture.parent(), fixture.parent()
    fixture.command(origin, fixture.configure(origin, grant_kind="reusable", maximum=3))
    grant = fixture.view(origin).policy.grant_id
    fixture.command(
        matching,
        fixture.configure(matching, grant_kind="reusable", reuse_grant_id=grant, maximum=3),
    )
    fixture.tick(origin)
    policy = fixture.view(matching).policy
    occurrence_id = str(uuid4())
    stamp = "2026-01-01T12:00:00Z"
    fixture.database.execute(
        "INSERT INTO n6_occurrences VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            occurrence_id,
            *matching,
            1,
            policy.policy_id,
            policy.revision,
            stamp,
            stamp,
            "event",
            "admitted",
            None,
        ),
    )
    fixture.start_occurrence(matching, fixture.records[matching], occurrence_id)
    with pytest.raises(Refusal, match="storage_integrity_unavailable"):
        fixture.store.verify()


def test_slot_deduplicates_across_triggers_and_revisions(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, maximum=3))
    event = dict(event_id=str(uuid4()), slot_at="2026-01-01T12:00:00Z")
    first = fixture.command(key, fixture.envelope(key, "signal", trigger="event", **event))
    fixture.command(key, fixture.configure(key, maximum=3))
    fixture.tick(key)
    with pytest.raises(Refusal, match="occurrence_signal_conflict"):
        fixture.command(key, fixture.envelope(key, "signal", trigger="context", **event))
    repeated = fixture.command(
        key,
        fixture.envelope(
            key, "signal", trigger="context", event_id=str(uuid4()), slot_at=event["slot_at"]
        ),
    )
    assert repeated.occurrence_id == first.occurrence_id
    assert len(fixture.view(key).occurrences) == 1
    assert fixture.view(key).policy.admissions_used == 1
    fixture.store.verify()


def test_pause_and_resume_preserve_capacity_but_live_run_is_rechecked(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key))
    fixture.tick(key)
    run_id = fixture.view(key).occurrences[0].run_id
    fixture.command(key, fixture.envelope(key, "pause"))
    assert fixture.store.work_refusal(run_id) == "policy_paused"
    assert fixture.view(key).occurrences[0].work_state == "paused"
    fixture.database.execute("INSERT INTO u2_attempts VALUES (?)", (run_id,))
    fixture.clock += timedelta(days=1)
    assert fixture.tick(key)
    assert fixture.view(key).occurrences[-1].reason == "policy_paused"
    fixture.command(key, fixture.envelope(key, "resume"))
    assert not fixture.tick(key)
    assert fixture.store.work_refusal(run_id) is None
    assert fixture.view(key).policy.admissions_used == 1
    fixture.command(key, fixture.envelope(key, "revoke"))
    assert fixture.store.work_refusal(run_id)
    assert fixture.view(key).occurrences[0].work_state == "cancelled"


def test_missed_days_never_replay_and_denied_slot_stays_suppressed(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key))
    fixture.clock += timedelta(days=2)
    assert fixture.tick(key, denied=True)
    fixture.tick(key)
    (row,) = fixture.view(key).occurrences
    assert (row.slot_at, row.disposition, row.run_id) == (
        "2026-01-03T12:00:00Z",
        "suppressed",
        None,
    )
    assert fixture.view(key).policy.admissions_used == 0
    fixture.store.verify()


def test_observed_missed_slot_cannot_replay_after_fixture_clock_moves_back(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key))
    fixture.clock += timedelta(days=2, hours=2)
    assert fixture.tick(key)
    [missed] = fixture.view(key).occurrences
    assert (missed.slot_at, missed.reason) == ("2026-01-03T12:00:00Z", "grace_elapsed")
    fixture.clock -= timedelta(hours=2)
    assert not fixture.tick(key)
    assert fixture.view(key).occurrences == (missed,)


def test_grant_expiry_uses_real_authority_clock_and_is_durable(fixture):
    key = fixture.parent()
    fixture.clock = datetime(2034, 1, 1, 12, tzinfo=UTC)
    fixture.command(key, fixture.configure(key))
    assert fixture.tick(key)
    run_id = fixture.view(key).occurrences[0].run_id
    assert fixture.store.work_refusal(run_id) is None
    fixture.real_time = "2026-01-03T00:00:00Z"
    assert fixture.store.work_refusal(run_id) == "policy_expired"
    assert fixture.tick(key)
    fixture.real_time = "2026-01-01T00:00:00Z"
    assert fixture.view(key).policy.state == "expired"
    assert fixture.store.work_refusal(run_id) == "policy_expired"


def test_notice_is_deferred_then_published_once_and_acknowledged_explicitly(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, quiet=(690, 750)))
    fixture.tick(key)
    run_id = fixture.view(key).occurrences[0].run_id
    fixture.complete(run_id)
    assert fixture.tick(key)
    deferred = fixture.view(key).occurrences[0].notice
    assert deferred.state == "deferred"
    assert deferred.acknowledged_at is None
    fixture.clock += timedelta(minutes=30)
    assert fixture.tick(key)
    assert not fixture.tick(key)
    available = fixture.view(key).occurrences[0].notice
    assert (available.notice_id, available.digest, available.state) == (
        deferred.notice_id,
        deferred.digest,
        "available",
    )
    fixture.command(key, fixture.envelope(key, "acknowledge", notice_id=available.notice_id))
    assert fixture.view(key).occurrences[0].notice.state == "acknowledged"
    fixture.store.verify()


def test_notice_waits_for_persisted_observation_after_clock_rollback(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, maximum=2))
    fixture.tick(key)
    fixture.complete(fixture.view(key).occurrences[0].run_id)
    fixture.clock -= timedelta(days=1)
    assert fixture.tick(key)
    notice = fixture.view(key).occurrences[0].notice
    assert (notice.state, notice.available_at) == ("deferred", None)
    fixture.clock += timedelta(days=1)
    assert fixture.tick(key)
    notice = fixture.view(key).occurrences[0].notice
    assert (notice.state, notice.available_at) == ("available", "2026-01-01T12:00:00Z")
    fixture.store.verify()


def test_acknowledged_notice_still_counts_toward_account_cap_across_workspaces(fixture):
    first = fixture.parent(workspace="first")
    second = fixture.parent(workspace="second")
    for key in (first, second):
        fixture.command(key, fixture.configure(key))
        fixture.tick(key)
        fixture.complete(fixture.view(key).occurrences[0].run_id)
    fixture.tick(first)
    notice_id = fixture.view(first).occurrences[0].notice.notice_id
    fixture.command(first, fixture.envelope(first, "acknowledge", notice_id=notice_id))
    fixture.tick(second)
    suppressed = fixture.view(second).occurrences[0].notice
    assert (suppressed.state, suppressed.reason, suppressed.available_at) == (
        "suppressed",
        "attention_limit",
        None,
    )
    fixture.store.verify()


def test_fake_links_are_atomic_and_forward_only_guard_rechecks_controls(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key))
    fixture.tick(key)
    fixture.complete(fixture.view(key).occurrences[0].run_id)
    fixture.tick(key)
    notice_id = fixture.view(key).occurrences[0].notice.notice_id
    envelope = fixture.envelope(
        key, "prepare_fake", notice_id=notice_id, target="test-fixture", audience="test-owner"
    )

    def fail_after_intent(**fields):
        fixture.prepare_fake(**fields)
        raise Refusal("effect_preparation_failed")

    with pytest.raises(Refusal, match="effect_preparation_failed"):
        fixture.command(key, envelope, prepare_fake=fail_after_intent)
    assert fixture.database.execute("SELECT count(*) FROM effect_intents").fetchone() == (0,)
    assert fixture.store.result(key, envelope.command_id) is None

    receipt = fixture.command(key, envelope, prepare_fake=fixture.prepare_fake)
    assert fixture.store.effect_linked(receipt.intent_id)
    assert fixture.store.effect_refusal(receipt.intent_id) is None
    fixture.command(key, fixture.envelope(key, "pause"))
    assert fixture.store.effect_refusal(receipt.intent_id) == "policy_paused"
    assert fixture.store.effect_refusal(str(uuid4())) is None
    assert fixture.command(key, envelope).intent_id == receipt.intent_id
    fixture.command(key, fixture.envelope(key, "resume"))
    assert fixture.store.effect_refusal(receipt.intent_id) == "policy_not_current"
    assert fixture.command(key, envelope).intent_id == receipt.intent_id
    fresh = fixture.envelope(
        key, "prepare_fake", notice_id=notice_id, target="test-fixture", audience="test-owner"
    )
    with pytest.raises(Refusal, match="occurrence_notice_not_current"):
        fixture.command(key, fresh)
    fixture.store.verify()


@pytest.mark.parametrize("changed", ("body", "target", "generation"))
def test_notice_guard_and_verify_reject_altered_linked_effect(fixture, changed):
    from deeptutor.services.responsibility.effects import canonical_json
    from deeptutor.u2_fixture.workload import digest

    key = fixture.parent()
    fixture.command(key, fixture.configure(key))
    fixture.tick(key)
    fixture.complete(fixture.view(key).occurrences[0].run_id)
    fixture.tick(key)
    notice = fixture.view(key).occurrences[0].notice
    envelope = fixture.envelope(
        key,
        "prepare_fake",
        notice_id=notice.notice_id,
        target="test-fixture",
        audience="test-owner",
    )
    receipt = fixture.command(key, envelope, prepare_fake=fixture.prepare_fake)
    assert fixture.store.effect_refusal(receipt.intent_id) is None
    if changed == "generation":
        fixture.database.execute(
            "UPDATE effect_intents SET generation=2 WHERE intent_id=?", (receipt.intent_id,)
        )
    else:
        (canonical,) = fixture.database.execute(
            "SELECT canonical_json FROM effect_intent_versions"
        ).fetchone()
        payload = json.loads(canonical)
        payload[changed] = "test-altered"
        raw = canonical_json(payload)
        fixture.database.execute(
            "UPDATE effect_intent_versions SET canonical_json=?,digest=?",
            (raw.decode(), digest(raw)),
        )
    with pytest.raises(Refusal, match="storage_integrity_unavailable"):
        fixture.store.effect_refusal(receipt.intent_id)
    with pytest.raises(Refusal, match="storage_integrity_unavailable"):
        fixture.store.verify()


def test_command_cap_keeps_stop_controls_available_without_fixture_clock(fixture, monkeypatch):
    path = "deeptutor.services.responsibility.occurrence_store.MAX_COMMANDS_PER_PARENT"
    monkeypatch.setattr(path, 4)
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, maximum=2))
    signal = fixture.envelope(
        key, "signal", trigger="event", event_id=str(uuid4()), slot_at="2026-01-01T12:00:00Z"
    )
    fixture.command(key, signal)
    with pytest.raises(Refusal, match="occurrence_capacity_exhausted"):
        fixture.command(key, signal.model_copy(update={"command_id": str(uuid4())}))
    pause = fixture.envelope(key, "pause")
    revoke = fixture.envelope(key, "revoke")
    revoke = revoke.model_copy(
        update={
            "command": revoke.command.model_copy(
                update={"expected_policy_revision": pause.command.expected_policy_revision + 1},
            )
        }
    )
    fixture.clock_error = OSError()
    fixture.command(key, pause)
    fixture.room = False
    with pytest.raises(Refusal, match="occurrence_capacity_exhausted"):
        fixture.command(key, revoke)
    fixture.room = True
    fixture.command(key, revoke)
    assert fixture.command(key, revoke).duplicate
    fixture.clock_error = None
    assert fixture.view(key).policy.state == "revoked"
    fixture.store.verify()


def test_fresh_revoke_of_revoked_grant_does_not_consume_control_slot(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key))
    fixture.command(key, fixture.envelope(key, "revoke"))
    fresh = fixture.envelope(key, "revoke")
    with pytest.raises(Refusal, match="occurrence_not_current"):
        fixture.command(key, fresh)
    assert fixture.store.result(key, fresh.command_id) is None


def test_storage_refusal_creates_neither_grant_nor_receipt(fixture):
    key = fixture.parent()
    envelope = fixture.configure(key)
    fixture.room = False
    with pytest.raises(Refusal):
        fixture.command(key, envelope)
    assert fixture.store.result(key, envelope.command_id) is None
    assert fixture.view(key).policy is None


def test_two_consecutive_blocked_occurrences_require_explicit_resume_without_refund(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, maximum=3))
    for _ in range(2):
        assert fixture.tick(key)
        run_id = fixture.view(key).occurrences[-1].run_id
        assert run_id
        fixture.database.execute(
            "UPDATE u2_runs SET status='blocked',reason='deadline_expired' WHERE run_id=?",
            (run_id,),
        )
        fixture.clock += timedelta(days=1)
    assert fixture.tick(key)
    stopped = fixture.view(key)
    assert stopped.policy.state == "attention_required"
    assert stopped.policy.admissions_used == len(stopped.occurrences) == 2
    fixture.command(key, fixture.envelope(key, "resume"))
    fixture.clock += timedelta(days=1)
    assert fixture.tick(key)
    resumed = fixture.view(key)
    assert resumed.policy.admissions_used == len(resumed.occurrences) == 3


def test_u2_budget_failure_rolls_back_admission_and_records_one_suppression(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, maximum=2))
    fixture.start_error = Refusal("u2_budget_unavailable")
    assert fixture.tick(key)
    fixture.start_error = None
    assert not fixture.tick(key)
    [occurrence] = fixture.view(key).occurrences
    assert (occurrence.disposition, occurrence.reason, occurrence.run_id) == (
        "suppressed",
        "u2_budget_unavailable",
        None,
    )
    assert fixture.view(key).policy.admissions_used == 0
    assert fixture.database.execute("SELECT count(*) FROM u2_runs").fetchone() == (0,)


def test_distinct_due_slot_cannot_start_while_parent_has_active_work(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, maximum=2))
    fixture.tick(key)
    fixture.database.execute(
        "INSERT INTO u2_attempts VALUES (?)", (fixture.view(key).occurrences[0].run_id,)
    )
    fixture.clock += timedelta(days=1)
    fixture.tick(key)
    first, second = fixture.view(key).occurrences
    assert first.work_state == "queued"
    assert (second.disposition, second.reason, second.run_id) == (
        "suppressed",
        "work_in_progress",
        None,
    )
    assert fixture.view(key).policy.admissions_used == 1


def test_before_manual_start_distinguishes_live_work_from_grace_elapsed(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key))
    fixture.tick(key)
    with fixture.database:
        fixture.database.execute("BEGIN IMMEDIATE")
        assert fixture.store.before_manual_start(key)
    fixture.clock += timedelta(minutes=91)
    with fixture.database:
        fixture.database.execute("BEGIN IMMEDIATE")
        assert not fixture.store.before_manual_start(key)
    [occurrence] = fixture.view(key).occurrences
    assert (occurrence.work_state, occurrence.reason) == ("cancelled", "occurrence_window_closed")


@pytest.mark.parametrize("blocker", ("manual_deadline", "occurrence_grace"))
def test_native_signal_reaps_stale_work_before_admission(fixture, blocker):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, maximum=3))
    if blocker == "manual_deadline":
        run_id = str(uuid4())
        fixture.database.execute(
            "INSERT INTO u2_runs VALUES(?,?,?,?,1,'queued',NULL,?,NULL)",
            (run_id, *key, "2026-01-01T00:01:00Z"),
        )
        fixture.real_time = "2026-01-01T00:02:00Z"
        slot = "2026-01-01T12:00:00Z"
        closed = "blocked"
    else:
        fixture.tick(key)
        run_id = fixture.view(key).occurrences[0].run_id
        fixture.clock += timedelta(days=1)
        slot = "2026-01-02T12:00:00Z"
        closed = "cancelled"
    fixture.command(
        key, fixture.envelope(key, "signal", trigger="event", event_id=str(uuid4()), slot_at=slot)
    )
    assert fixture.database.execute(
        "SELECT status FROM u2_runs WHERE run_id=?", (run_id,)
    ).fetchone() == (closed,)
    assert fixture.view(key).occurrences[-1].disposition == "admitted"


def test_unstarted_occurrence_cannot_first_claim_after_synthetic_grace(fixture):
    key = fixture.parent()
    fixture.command(key, fixture.configure(key, triggers=("event",)))
    fixture.command(
        key,
        fixture.envelope(
            key, "signal", trigger="event", event_id=str(uuid4()), slot_at="2026-01-01T12:00:00Z"
        ),
    )
    run_id = fixture.view(key).occurrences[0].run_id
    fixture.clock += timedelta(minutes=90)
    assert fixture.store.work_refusal(run_id) is None
    fixture.clock += timedelta(microseconds=1)
    assert fixture.store.work_refusal(run_id) == "occurrence_window_closed"
    assert fixture.tick(key)
    [occurrence] = fixture.view(key).occurrences
    assert (occurrence.disposition, occurrence.work_state, occurrence.reason) == (
        "admitted",
        "cancelled",
        "occurrence_window_closed",
    )
    assert fixture.view(key).policy.admissions_used == 1


def test_verify_fails_closed_on_cross_parent_run_linkage(fixture):
    key, unrelated = fixture.parent(), fixture.parent()
    fixture.command(key, fixture.configure(key))
    fixture.tick(key)
    run_id = fixture.view(key).occurrences[0].run_id
    fixture.database.execute(
        "UPDATE u2_runs SET responsibility_id=? WHERE run_id=?", (unrelated[2], run_id)
    )
    with pytest.raises(Refusal, match="storage_integrity_unavailable"):
        fixture.store.work_refusal(run_id)
    with pytest.raises(Refusal, match="storage_integrity_unavailable"):
        fixture.store.verify()


def test_candidate_batch_wraps_by_parent_without_resetting_on_clock_failure(fixture):
    keys = sorted(fixture.parent() for _ in range(20))
    for key in keys:
        fixture.command(key, fixture.configure(key))
    cursor = keys[16]
    fixture.clock_error = OSError("temporarily unavailable")
    with pytest.raises(Refusal, match="occurrence_clock_unavailable"):
        fixture.tick(keys[17])
    assert fixture.store.tick_candidates(cursor) == keys[17:] + keys[:13]


def test_owner_schema_exposes_occurrence_lineage_starting_at_level_six():
    from deeptutor.services.responsibility.ledger import _schema_statements

    six = _schema_statements(6)
    seven = _schema_statements(7)
    assert seven[: len(six)] == six
    for level in (5, 6, 7):
        with sqlite3.connect(":memory:") as connection:
            connection.execute("PRAGMA foreign_keys=ON")
            for statement in _schema_statements(level):
                connection.execute(statement)
            names = {
                row[0]
                for row in connection.execute("SELECT name FROM sqlite_schema WHERE type='table'")
            }
            assert ("n6_occurrences" in names) == (level >= 6)
            assert ("n7_versions" in names) == (level >= 7)
            lineage = {row[2:4] for row in connection.execute("PRAGMA foreign_key_list(u2_runs)")}
            assert (("n6_occurrences", "occurrence_id") in lineage) == (level >= 6)
