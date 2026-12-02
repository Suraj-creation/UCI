"""Real SQLite acceptance of the private owner-thread ledger (not auth/G qualification)."""

import base64
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from importlib import import_module
import json
import threading
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.models import CheckedActor, CommandEnvelope, ScopeAuthority


def module():
    return import_module("deeptutor.services.responsibility.ledger")


def uid():
    return str(uuid4())


def scope(title=" Track 学习 "):
    return dict(
        title=title,
        outcome="Understand atomicity",
        completion_criteria=["One", "Two"],
        execution_policy="tracking_only",
    )


def admit(request_id=None, command_id=None, title=" Track 学习 "):
    return CommandEnvelope(
        protocol_version="1.0",
        command_id=command_id or uid(),
        command=dict(
            operation="admit",
            request_id=request_id or uid(),
            scope=scope(title),
            accept_tracking=True,
        ),
    )


def control(result, operation="pause", **overrides):
    record = result.record
    payload = dict(
        operation=operation,
        responsibility_id=record.responsibility_id,
        expected_record_version=record.record_version,
        expected_scope_version=record.scope_version,
        expected_control_version=record.control_version,
    )
    if operation == "revise":
        payload["scope"] = scope("Revised")
    payload.update(overrides)
    return CommandEnvelope(protocol_version="1.0", command_id=uid(), command=payload)


@pytest.fixture
def factory(tmp_path, require_qualified_storage):
    m = module()
    runtime = m.inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, runtime.reason or "unqualified SQLite")
    authority = ScopeAuthority(
        instance_id=uid(),
        evaluation_profile_id="evaluation-v1",
        evaluation_profile_fingerprint="a" * 64,
        evaluation_expires_at=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
    )
    limits = m.LedgerLimits(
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
    incarnation = uid()
    active = [True]

    def guard():
        if not active[0]:
            raise RuntimeError("owner context missing")

    actor = CheckedActor(
        principal_id="u_test",
        workspace_id="",
        instance_id=authority.instance_id,
        evaluation_profile_fingerprint="a" * 64,
        owner_incarnation=incarnation,
        trusted_scope=None,
    )
    handles = []
    path = tmp_path / "canonical.sqlite"
    store_id = uid()

    def make(**kwargs):
        options = dict(
            store_id=store_id,
            authority=authority,
            owner_incarnation=incarnation,
            limits=limits,
            assert_owner_context=guard,
            initialize=not path.exists(),
        )
        options.update(kwargs)
        obj = m.SQLiteLedger.open(path, **options)
        handles.append(obj)
        return obj

    yield make, actor, limits, active
    active[0] = True
    for handle in handles:
        handle.close()


def sql(ledger, query, args=()):
    cursor = ledger._connection.execute(query, args)
    try:
        return cursor.fetchall()
    finally:
        cursor.close()


def counts(ledger):
    return {
        name: sql(ledger, f"SELECT count(*) FROM {name}")[0][0]
        for name in (
            "responsibilities",
            "scope_versions",
            "transition_history",
            "planning_intents",
            "projection_intents",
            "command_dispositions",
            "changes",
            "scope_heads",
        )
    }


def bootstrap_facts(ledger):
    """Detached real DB facts; no second connector or schema writes."""
    objects = sql(ledger, "SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name")
    return (
        sql(ledger, "SELECT * FROM store_meta"),
        sql(ledger, "PRAGMA user_version"),
        objects,
        [
            row
            for name in ("unexpected", "sqliteXunexpected")
            if any(item[:2] == ("table", name) for item in objects)
            for row in sql(ledger, f"SELECT * FROM {name}")
        ],
    )


def probe_bootstrap(make, monkeypatch):
    captured = []

    def probe(self, *, allow_uninitialized):
        captured.append(bootstrap_facts(self))
        raise module().LedgerError("test_probe_refusal")

    with monkeypatch.context() as patch:
        patch.setattr(module().SQLiteLedger, "_read_meta", probe)
        with pytest.raises(module().LedgerError, match="test_probe_refusal"):
            make(initialize=True)
    assert len(captured) == 1
    return captured[0]


def interrupt_after_anchor(make, monkeypatch, *, extra=False, extra_name="unexpected"):
    cls = module().SQLiteLedger
    commit = cls._commit

    def interrupt(self):
        commit(self)
        if extra:
            self._run(f"CREATE TABLE {extra_name} (value TEXT NOT NULL)")
            self._run(f"INSERT INTO {extra_name} VALUES ('preserve this prior data')")
        raise RuntimeError("interrupted after durable identity anchor")

    with monkeypatch.context() as patch:
        patch.setattr(cls, "_commit", interrupt)
        with pytest.raises(module().LedgerError) as caught:
            make()
        assert caught.value.outcome == "unknown"


@pytest.mark.parametrize("extra_name", ["unexpected", "sqliteXunexpected"])
def test_incompatible_anchor_retry_preserves_all_prior_metadata_objects_and_data(
    factory, monkeypatch, extra_name
):
    make, _, _, _ = factory
    interrupt_after_anchor(make, monkeypatch, extra=True, extra_name=extra_name)
    before = probe_bootstrap(make, monkeypatch)
    assert before[0][0][6] == 0 and before[1] == [(0,)]
    assert before[3] == [("preserve this prior data",)]
    with pytest.raises(module().LedgerError, match="incompatible_schema"):
        make(initialize=True)
    assert probe_bootstrap(make, monkeypatch) == before


@pytest.mark.parametrize("extra_name", ["unexpected", "sqliteXunexpected"])
def test_complete_bootstrap_schema_is_verified_before_promotion_commit(
    factory, monkeypatch, extra_name
):
    make, _, _, _ = factory
    interrupt_after_anchor(make, monkeypatch)
    before = probe_bootstrap(make, monkeypatch)
    cls = module().SQLiteLedger
    run = cls._run
    cuts = []

    def incompatible(self, query, parameters=()):
        result = run(self, query, parameters)
        if query.startswith("CREATE TRIGGER parent_identity_immutable"):
            cuts.append(1)
            run(self, f"CREATE TABLE {extra_name} (value TEXT NOT NULL)")
            run(self, f"INSERT INTO {extra_name} VALUES ('uncommitted fault')")
        return result

    with monkeypatch.context() as patch:
        patch.setattr(cls, "_run", incompatible)
        with pytest.raises(module().LedgerError, match="incompatible_schema"):
            make(initialize=True)
    assert cuts == [1]
    assert probe_bootstrap(make, monkeypatch) == before


@pytest.mark.parametrize(
    "collision", ["trigger_before_table", "index_before_trigger", "view_before_trigger"]
)
def test_same_name_different_schema_types_cannot_hide_during_promotion(
    factory, monkeypatch, collision
):
    make, _, _, _ = factory
    interrupt_after_anchor(make, monkeypatch)
    before = probe_bootstrap(make, monkeypatch)
    cls = module().SQLiteLedger
    run = cls._run
    cuts = []

    def collide(self, query, parameters=()):
        if collision == "trigger_before_table" and query.startswith(
            "CREATE TABLE responsibilities "
        ):
            run(
                self,
                "CREATE TRIGGER responsibilities BEFORE UPDATE ON store_meta BEGIN SELECT 1; END",
            )
            cuts.append(1)
        elif collision in {"index_before_trigger", "view_before_trigger"} and query.startswith(
            "CREATE TRIGGER parent_identity_immutable "
        ):
            if collision == "index_before_trigger":
                run(self, "CREATE INDEX parent_identity_immutable ON store_meta(created_at)")
            else:
                run(
                    self,
                    "CREATE VIEW parent_identity_immutable AS SELECT created_at FROM store_meta",
                )
            cuts.append(1)
        return run(self, query, parameters)

    with monkeypatch.context() as patch:
        patch.setattr(cls, "_run", collide)
        with pytest.raises(module().LedgerError, match="incompatible_schema"):
            make(initialize=True)
    assert cuts == [1]
    assert probe_bootstrap(make, monkeypatch) == before


def test_effective_wal_full_fk_and_schema_gate(factory):
    make, actor, _, _ = factory
    ledger = make()
    assert sql(ledger, "PRAGMA journal_mode")[0][0] == "wal"
    assert sql(ledger, "PRAGMA synchronous")[0][0] == 2
    assert sql(ledger, "PRAGMA foreign_keys")[0][0] == 1
    assert sql(ledger, "PRAGMA wal_autocheckpoint")[0][0] == 0
    assert sql(ledger, "PRAGMA busy_timeout")[0][0] == 0
    assert sql(ledger, "PRAGMA user_version")[0][0] == 1
    ledger.execute(actor, admit())
    sql(ledger, "PRAGMA user_version=2")
    ledger.close()
    with pytest.raises(module().LedgerError, match="incompatible"):
        make(initialize=False)


def test_runtime_metadata_inspection_never_connects(monkeypatch):
    m = module()

    def forbidden(*args, **kwargs):
        pytest.fail("metadata must not open canonical storage")

    monkeypatch.setattr(m.sqlite3, "connect", forbidden)
    runtime = m.inspect_sqlite_runtime()
    assert len(runtime.version) == 3
    assert runtime.implementation and runtime.pointer_bits in {32, 64}


@pytest.mark.parametrize(
    "version,want",
    [
        ((3, 44, 6), False),
        ((3, 44, 99), False),
        ((3, 50, 7), False),
        ((3, 50, 99), False),
        ((3, 51, 2), False),
        ((3, 51, 3), True),
        ((3, 53, 1), True),
    ],
)
def test_approved_sqlite_metadata_floor_has_no_backport_exception(version, want):
    # Pure supplied values; this never substitutes the linked engine metadata.
    assert module()._version_is_admissible(version, "CPython", 64) is want


@pytest.mark.parametrize("implementation,bits", [("PyPy", 64), ("CPython", 32)])
def test_sqlite_metadata_floor_retains_runtime_and_width_checks(implementation, bits):
    assert not module()._version_is_admissible((3, 53, 1), implementation, bits)


@pytest.mark.parametrize(
    "table,column",
    [
        ("responsibilities", "record_version"),
        ("responsibilities", "scope_version"),
        ("responsibilities", "control_version"),
        ("scope_heads", "head_seq"),
    ],
)
def test_schema_cannot_persist_fractional_versions_or_sequences(factory, table, column):
    make, actor, _, _ = factory
    ledger = make()
    ledger.execute(actor, admit())
    with pytest.raises(Exception, match="INTEGER|integer|CHECK"):
        sql(ledger, f"UPDATE {table} SET {column}=1.5")
    assert ledger.snapshot(actor).last_seq == 1
    assert not ledger._connection.in_transaction


def test_composite_refs_cannot_cross_scope(factory):
    make, actor, _, _ = factory
    ledger = make()
    result = ledger.execute(actor, admit()).result
    with pytest.raises(Exception, match="FOREIGN KEY"):
        sql(
            ledger,
            "INSERT INTO planning_intents SELECT account_id, 'other', responsibility_id, scope_version, status, command_id, reason FROM planning_intents",
        )
    other = actor.model_copy(update={"workspace_id": "ws_other"})
    assert ledger.command_result(other, result.command_id) is None
    assert ledger.snapshot(other).records == ()
    assert ledger.detail(other, result.record.responsibility_id) is None
    assert not ledger._connection.in_transaction


@pytest.mark.parametrize(
    "table",
    [
        "scope_versions",
        "transition_history",
        "planning_intents",
        "projection_intents",
        "command_dispositions",
        "changes",
    ],
)
def test_every_child_reference_uses_its_own_scope(factory, table):
    make, actor, _, _ = factory
    ledger = make()
    ledger.execute(actor, admit())
    columns = [row[1] for row in sql(ledger, f"PRAGMA table_info({table})")]
    select = ",".join("'other_scope'" if name == "workspace_id" else name for name in columns)
    with pytest.raises(Exception, match="FOREIGN KEY"):
        sql(ledger, f"INSERT INTO {table} SELECT {select} FROM {table}")
    assert not ledger._connection.in_transaction


def test_deferred_current_scope_pointer_cannot_borrow_other_parent_scope(factory):
    make, actor, _, _ = factory
    ledger = make()
    first = ledger.execute(actor, admit()).result
    other = ledger.execute(actor, admit()).result
    ledger.execute(actor, control(other, "revise"))
    with pytest.raises(module().LedgerError):
        with ledger._transaction(write=True):
            ledger._run(
                "UPDATE responsibilities SET scope_version=2 WHERE responsibility_id=?",
                (first.record.responsibility_id,),
            )
    assert ledger.detail(actor, first.record.responsibility_id).record.scope_version == 1
    assert not ledger._connection.in_transaction


def test_admission_bundle_and_history_are_all_or_nothing(factory):
    make, actor, _, _ = factory
    ledger = make()
    result = ledger.execute(actor, admit()).result
    assert result.outcome == "applied"
    assert result.record.state == "waiting"
    assert (
        result.record.record_version,
        result.record.scope_version,
        result.record.control_version,
        result.last_seq,
    ) == (2, 1, 1, 1)
    detail = ledger.detail(actor, result.record.responsibility_id)
    assert [(h.from_state.value, h.to_state.value) for h in reversed(detail.history)] == [
        ("proposed", "accepted"),
        ("accepted", "waiting"),
    ]
    assert counts(ledger) == dict(
        responsibilities=1,
        scope_versions=1,
        transition_history=2,
        planning_intents=1,
        projection_intents=1,
        command_dispositions=1,
        changes=1,
        scope_heads=1,
    )
    assert sql(ledger, "SELECT status,reason FROM planning_intents") == [
        ("blocked", "execution_unavailable")
    ]
    assert not ledger._connection.in_transaction


@pytest.mark.parametrize("phase", ["before", "after"])
@pytest.mark.parametrize(
    "table",
    [
        "responsibilities",
        "scope_versions",
        "transition_history",
        "planning_intents",
        "projection_intents",
        "scope_heads",
        "changes",
        "command_dispositions",
    ],
)
def test_fault_each_bundle_component_rolls_everything_back(factory, monkeypatch, table, phase):
    make, actor, _, _ = factory
    ledger = make()
    original = ledger._run
    cuts = []

    def fail(query, parameters=()):
        selected = query.lstrip().upper().startswith("INSERT INTO " + table.upper())
        if selected and phase == "before":
            cuts.append(table)
            raise RuntimeError("injected bundle failure")
        result = original(query, parameters)
        if selected and phase == "after":
            cuts.append(table)
            raise RuntimeError("injected bundle failure")
        return result

    command = admit()
    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_run", fail)
        with pytest.raises(module().LedgerError) as caught:
            ledger.execute(actor, command)
        assert caught.value.outcome == "not_applied"
    assert cuts == [table]
    assert set(counts(ledger).values()) == {0}
    assert ledger.command_result(actor, command.command_id) is None
    assert not ledger._connection.in_transaction


def test_duplicate_admit_across_new_command_wrapper_returns_one_parent(factory):
    make, actor, _, _ = factory
    ledger = make()
    command = admit()
    original = ledger.execute(actor, command)
    replay = ledger.execute(actor, command)
    alias = ledger.execute(actor, command.model_copy(update={"command_id": uid()}))
    assert replay.duplicate and replay.result == original.result
    assert not alias.duplicate
    assert alias.result.record == original.result.record
    assert counts(ledger)["responsibilities"] == 1
    assert counts(ledger)["command_dispositions"] == 2
    assert counts(ledger)["changes"] == 1
    ledger.execute(actor, control(original.result))
    later_alias = ledger.execute(actor, command.model_copy(update={"command_id": uid()})).result
    assert later_alias.record == original.result.record
    assert later_alias.last_seq == 1
    assert ledger.snapshot(actor).records[0].state == "paused"


def test_reused_request_or_command_with_changed_binding_conflicts(factory):
    make, actor, _, _ = factory
    ledger = make()
    command = admit()
    result = ledger.execute(actor, command).result
    for changed in (
        admit(command_id=command.command_id, title="Changed"),
        admit(request_id=command.command.request_id, title="Changed"),
    ):
        with pytest.raises(module().LedgerError) as caught:
            ledger.execute(actor, changed)
        assert caught.value.code in {"command_conflict", "request_conflict"}
        assert caught.value.outcome == "not_applied"
    assert ledger.command_result(actor, command.command_id) == result
    assert counts(ledger)["command_dispositions"] == 1


def test_original_receipt_survives_lost_reply_and_later_version_changes(factory, monkeypatch):
    make, actor, _, _ = factory
    ledger = make()
    command = admit()
    original = ledger._commit

    def lost_reply():
        original()
        raise RuntimeError("reply lost after commit")

    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_commit", lost_reply)
        with pytest.raises(module().LedgerError) as caught:
            ledger.execute(actor, command)
        assert caught.value.outcome == "unknown"
    receipt = ledger.command_result(actor, command.command_id)
    paused = ledger.execute(actor, control(receipt)).result
    assert paused.record.record_version == 3
    assert ledger.execute(actor, command).result == receipt
    assert receipt.record.record_version == 2
    assert not ledger._connection.in_transaction


@pytest.mark.parametrize("denial", ["receipt_read", "BEGIN", "COMMIT"])
def test_committed_receipt_lookup_failure_is_unknown_not_absence(factory, denial):
    make, actor, _, _ = factory
    ledger = make()
    command = admit()
    original = ledger.execute(actor, command).result
    m = module()
    denied = []

    def authorize(action, first, second, database, source):
        if (
            denial == "receipt_read"
            and action == m.sqlite3.SQLITE_READ
            and first == "command_dispositions"
        ) or (action == m.sqlite3.SQLITE_TRANSACTION and first == denial):
            denied.append(denial)
            return m.sqlite3.SQLITE_DENY
        return m.sqlite3.SQLITE_OK

    ledger._connection.set_authorizer(authorize)
    try:
        with pytest.raises(m.LedgerError) as caught:
            ledger.command_result(actor, command.command_id)
        assert caught.value.outcome == "unknown"
        assert denied
        assert not ledger._connection.in_transaction
    finally:
        ledger._connection.set_authorizer(None)
    assert ledger.command_result(actor, command.command_id) == original
    assert ledger.command_result(actor, uid()) is None


def test_corrupt_receipt_lookup_is_unknown_and_replay_never_claims_not_applied(factory):
    make, actor, _, _ = factory
    ledger = make()
    command = admit()
    ledger.execute(actor, command)
    sql(ledger, "DROP TRIGGER command_dispositions_no_update")
    sql(ledger, "UPDATE command_dispositions SET result_json='{}'")
    for resolve in (
        lambda: ledger.command_result(actor, command.command_id),
        lambda: ledger.execute(actor, command),
    ):
        with pytest.raises(module().LedgerError) as caught:
            resolve()
        assert caught.value.outcome == "unknown"
        assert not ledger._connection.in_transaction


def test_conflicting_control_cannot_clear_newer_pause(factory):
    make, actor, _, _ = factory
    ledger = make()
    original = ledger.execute(actor, admit()).result
    ledger.execute(actor, control(original))
    stale = ledger.execute(actor, control(original, "resume")).result
    assert stale.outcome == "rejected" and stale.reason == "version_conflict"
    assert ledger.snapshot(actor).records[0].state == "paused"
    assert counts(ledger)["changes"] == 2


def test_snapshot_and_head_share_one_read_cut(factory, monkeypatch):
    make, actor, _, _ = factory
    ledger = make()
    result = ledger.execute(actor, admit()).result
    original = ledger._run
    cuts = []

    def observe(query, parameters=()):
        if query.lstrip().upper().startswith("SELECT"):
            cuts.append(ledger._connection.in_transaction)
        return original(query, parameters)

    monkeypatch.setattr(ledger, "_run", observe)
    snap = ledger.snapshot(actor)
    assert snap.last_seq == 1 and snap.records == (result.record,)
    assert cuts and all(cuts)
    assert not ledger._connection.in_transaction


def test_change_insert_and_parent_mutation_commit_together(factory):
    make, actor, _, _ = factory
    ledger = make()
    original = ledger.execute(actor, admit()).result
    sql(
        ledger,
        "CREATE TEMP TRIGGER fail_change BEFORE INSERT ON changes BEGIN SELECT RAISE(ABORT, 'change fault'); END",
    )
    command = control(original)
    with pytest.raises(module().LedgerError):
        ledger.execute(actor, command)
    assert ledger.snapshot(actor).records == (original.record,)
    assert ledger.command_result(actor, command.command_id) is None
    assert counts(ledger)["transition_history"] == 2


def test_rejected_or_duplicate_command_does_not_mint_change(factory):
    make, actor, _, _ = factory
    ledger = make()
    initial = ledger.execute(actor, admit()).result
    pause = ledger.execute(actor, control(initial)).result
    command = control(pause)
    rejected = ledger.execute(actor, command).result
    assert rejected.reason == "invalid_transition"
    assert ledger.execute(actor, command).duplicate
    assert ledger.command_result(actor, command.command_id) == rejected
    assert counts(ledger)["changes"] == 2
    assert counts(ledger)["command_dispositions"] == 3


def test_cursor_scoped_replay_is_historical_and_detects_holes(factory):
    make, actor, _, _ = factory
    ledger = make()
    empty = ledger.snapshot(actor)
    first = ledger.execute(actor, admit()).result
    second = ledger.execute(actor, control(first)).result
    batch = ledger.changes_after(actor, empty.cursor, limit=1)
    assert batch.head_seq == 2 and batch.has_more
    assert batch.events[0].record.state == "waiting"
    assert ledger.changes_after(actor, batch.next_cursor).events[0].record.state == "paused"
    with pytest.raises(module().LedgerError) as caught:
        ledger.changes_after(actor.model_copy(update={"workspace_id": "other"}), empty.cursor)
    assert caught.value.code == "scope_denied"
    for cursor in (
        "broken",
        empty.cursor + "=",
        ledger._cursor(actor, 3),
        ledger._cursor(actor, 0, epoch=uid()),
    ):
        with pytest.raises(module().LedgerError) as caught:
            ledger.changes_after(actor, cursor)
        assert caught.value.code == "snapshot_required"
    # Simulated out-of-band damage is not a supported writer; must fail closed.
    sql(ledger, "DROP TRIGGER changes_no_delete")
    sql(ledger, "DELETE FROM changes WHERE seq=1")
    with pytest.raises(module().LedgerError, match="integrity"):
        ledger.changes_after(actor, empty.cursor)


def test_wrong_scope_cursor_denies_before_comparing_its_head(factory):
    make, actor, _, _ = factory
    ledger = make()
    ledger.execute(actor, admit())
    foreign = ledger.snapshot(actor).cursor
    with pytest.raises(module().LedgerError) as caught:
        ledger.changes_after(actor.model_copy(update={"workspace_id": "empty_scope"}), foreign)
    assert caught.value.code == "scope_denied"


def encode_test_cursor(payload, *, canonical=True):
    raw = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=canonical,
        separators=(",", ":") if canonical else (", ", ": "),
    ).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


@pytest.mark.parametrize(
    "change",
    [
        {"account_id": []},
        {"account_id": None},
        {"account_id": 1},
        {"account_id": ""},
        {"account_id": ".."},
        {"account_id": "u/foreign"},
        {"account_id": "u\nforeign"},
        {"workspace_id": []},
        {"workspace_id": False},
        {"workspace_id": ".."},
        {"workspace_id": "ws/other"},
        {"store_epoch": []},
        {"store_epoch": "not-a-uuid"},
        {"store_epoch": "AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA"},
    ],
)
def test_malformed_cursor_identity_requires_snapshot_before_scope_authorization(factory, change):
    make, actor, _, _ = factory
    ledger = make()
    payload = dict(
        v=1,
        store_epoch=ledger.store_epoch,
        account_id=actor.principal_id,
        workspace_id=actor.workspace_id,
        seq=0,
    )
    payload.update(change)
    with pytest.raises(module().LedgerError) as caught:
        ledger.changes_after(actor, encode_test_cursor(payload))
    assert caught.value.code == "snapshot_required"
    assert not ledger._connection.in_transaction


def test_noncanonical_foreign_cursor_requires_snapshot_before_scope_authorization(factory):
    make, actor, _, _ = factory
    ledger = make()
    payload = dict(
        v=1, store_epoch=ledger.store_epoch, account_id="u_foreign", workspace_id="", seq=0
    )
    with pytest.raises(module().LedgerError) as caught:
        ledger.changes_after(actor, encode_test_cursor(payload, canonical=False))
    assert caught.value.code == "snapshot_required"


def test_well_formed_foreign_cursor_denies_before_its_sequence_is_compared(factory):
    make, actor, _, _ = factory
    ledger = make()
    payload = dict(
        v=1, store_epoch=ledger.store_epoch, account_id="u_foreign", workspace_id="", seq=999
    )
    with pytest.raises(module().LedgerError) as caught:
        ledger.changes_after(actor, encode_test_cursor(payload))
    assert caught.value.code == "scope_denied"


def test_outgoing_cursor_is_also_bounded_to_1024_bytes(factory):
    make, actor, _, _ = factory
    ledger = make()
    long_actor = actor.model_copy(update={"principal_id": "𓀀" * 255, "workspace_id": "𓀁" * 255})
    with pytest.raises(module().LedgerError) as caught:
        ledger.snapshot(long_actor)
    assert caught.value.code == "cursor_capacity_exhausted"
    assert not ledger._connection.in_transaction


def test_owner_context_same_thread_and_checked_actor_binding(factory):
    make, actor, _, active = factory
    ledger = make()
    active[0] = False
    with pytest.raises(RuntimeError, match="owner context"):
        ledger.snapshot(actor)
    active[0] = True
    failures = []

    def wrong_thread():
        try:
            ledger.snapshot(actor)
        except Exception as error:
            failures.append(error)

    thread = threading.Thread(target=wrong_thread)
    thread.start()
    thread.join()
    assert len(failures) == 1 and isinstance(failures[0], module().LedgerError)
    for update in (
        {"owner_incarnation": uid()},
        {"instance_id": uid()},
        {"evaluation_profile_fingerprint": "b" * 64},
    ):
        with pytest.raises(module().LedgerError, match="context"):
            ledger.execute(actor.model_copy(update=update), admit())
    assert counts(ledger)["responsibilities"] == 0


@pytest.mark.parametrize(
    "column,value", [("state", "running"), ("state", "completed"), ("blocker", "approval_revoked")]
)
def test_execution_era_or_unknown_authority_cannot_be_cleared(factory, column, value):
    make, actor, _, _ = factory
    ledger = make()
    initial = ledger.execute(actor, admit()).result
    sql(ledger, f"UPDATE responsibilities SET {column}=?", (value,))
    with pytest.raises(module().LedgerError, match="incompatible"):
        ledger.execute(actor, control(initial))
    assert counts(ledger)["command_dispositions"] == 1
    assert sql(ledger, f"SELECT {column} FROM responsibilities")[0][0] == value


def test_revision_scope_history_and_intent_withdrawal(factory):
    make, actor, _, _ = factory
    ledger = make()
    initial = ledger.execute(actor, admit()).result
    pause = ledger.execute(actor, control(initial)).result
    revise = ledger.execute(actor, control(pause, "revise")).result
    assert revise.record.state == "paused" and revise.record.scope_version == 2
    resume = ledger.execute(actor, control(revise, "revise", resume_after_revision=True)).result
    assert resume.record.state == "waiting" and len(resume.transition_ids) == 2
    cancelled = ledger.execute(actor, control(resume, "cancel")).result
    assert {row[0] for row in sql(ledger, "SELECT status FROM planning_intents")} == {"withdrawn"}
    assert {row[0] for row in sql(ledger, "SELECT status FROM projection_intents")} == {"withdrawn"}
    refused = ledger.execute(actor, control(cancelled, "revise")).result
    assert refused.reason == "reopening_required"
    reopened = ledger.execute(actor, control(cancelled, "revise", reopen_cancelled=True)).result
    assert reopened.record.scope_version == 4
    page = ledger.detail(actor, initial.record.responsibility_id, limit=2)
    older = ledger.detail(
        actor, initial.record.responsibility_id, before=page.history_next_before, limit=100
    )
    assert page.history[-1].transition_seq > older.history[0].transition_seq
    assert sql(ledger, "SELECT count(*) FROM scope_versions")[0][0] == 4
    with pytest.raises(Exception, match="immutable"):
        sql(ledger, "UPDATE scope_versions SET scope_json='{}'")


def test_caps_expiry_and_read_only_refuse_without_receipt(factory):
    make, actor, limits, _ = factory
    ledger = make(limits=replace(limits, change_rows=1, receipt_rows=2))
    first = ledger.execute(actor, admit()).result
    with pytest.raises(module().LedgerError) as caught:
        ledger.execute(actor, control(first))
    assert caught.value.code == "capacity_exhausted"
    assert counts(ledger)["command_dispositions"] == 1
    ledger.close()
    inspection = make(initialize=False, read_only=True)
    assert inspection.command_result(actor, first.command_id) == first
    with pytest.raises(module().LedgerError) as caught:
        inspection.execute(actor, admit())
    assert caught.value.code == "read_only"


@pytest.mark.parametrize(
    "bound,value",
    [
        ("ledger_bytes", 1),
        ("wal_bytes", 1),
        ("min_free_bytes", 2**62),
        ("receipt_rows", 1),
        ("snapshot_parents", 1),
        ("snapshot_bytes", 1),
    ],
)
def test_finite_storage_floors_and_caps_are_not_committed_rejections(factory, bound, value):
    make, actor, limits, _ = factory
    ledger = make()
    original = ledger.execute(actor, admit()).result
    ledger.limits = replace(limits, **{bound: value})
    new = admit()
    with pytest.raises(module().LedgerError) as caught:
        ledger.execute(actor, new)
    assert caught.value.outcome == "not_applied"
    assert ledger.command_result(actor, new.command_id) is None
    assert counts(ledger)["responsibilities"] == 1
    assert counts(ledger)["changes"] == 1
    assert ledger.command_result(actor, original.command_id) == original
    assert not ledger._connection.in_transaction


def test_expiry_refuses_new_work_but_preserves_original_disposition(factory):
    make, actor, _, _ = factory
    ledger = make()
    command = admit()
    original = ledger.execute(actor, command).result
    ledger.authority = ledger.authority.model_copy(
        update={"evaluation_expires_at": "2000-01-01T00:00:00Z"}
    )
    assert ledger.execute(actor, command).duplicate
    with pytest.raises(module().LedgerError) as caught:
        ledger.execute(actor, control(original))
    assert caught.value.code == "evaluation_expired"
    assert counts(ledger)["command_dispositions"] == 1


def test_commit_failure_before_durable_application_stays_unknown_until_lookup(factory, monkeypatch):
    make, actor, _, _ = factory
    ledger = make()
    command = admit()

    def fail_commit():
        raise RuntimeError("commit I/O failed")

    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_commit", fail_commit)
        with pytest.raises(module().LedgerError) as caught:
            ledger.execute(actor, command)
        assert caught.value.outcome == "unknown"
    assert ledger.command_result(actor, command.command_id) is None
    assert set(counts(ledger).values()) == {0}
    assert not ledger._connection.in_transaction


def test_vm_deadline_interrupts_and_rolls_back_without_statement_retry(factory, monkeypatch):
    make, actor, limits, _ = factory
    ledger = make()
    ledger.limits = replace(limits, transaction_ms=100)
    original = ledger._run
    cuts = []

    def expensive(query, parameters=()):
        if query.startswith("INSERT INTO responsibilities"):
            cuts.append(1)
            original(
                "WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM n WHERE x<100000000) SELECT sum(x) FROM n"
            )
        return original(query, parameters)

    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_run", expensive)
        with pytest.raises(module().LedgerError, match="transaction_deadline") as error:
            ledger.execute(actor, admit())
        assert error.value.outcome == "not_applied"
    assert cuts == [1]
    assert set(counts(ledger).values()) == {0}
    assert not ledger._connection.in_transaction


def test_stored_authority_expiry_binding_mismatch_is_incompatible(factory):
    make, actor, _, _ = factory
    ledger = make()
    first = ledger.execute(actor, admit()).result
    # A changed in-memory profile cannot silently extend a prior acceptance.
    ledger.authority = ledger.authority.model_copy(
        update={"evaluation_expires_at": "2099-01-01T00:00:00Z"}
    )
    with pytest.raises(module().LedgerError, match="incompatible"):
        ledger.execute(actor, control(first))
    assert counts(ledger)["command_dispositions"] == 1


def test_new_paused_scope_has_its_own_withdrawn_planning_obligation(factory):
    make, actor, _, _ = factory
    ledger = make()
    first = ledger.execute(actor, admit()).result
    paused = ledger.execute(actor, control(first)).result
    revised = ledger.execute(actor, control(paused, "revise")).result
    assert sql(
        ledger, "SELECT scope_version,status FROM planning_intents ORDER BY scope_version"
    ) == [(1, "withdrawn"), (2, "withdrawn")]
    assert (
        ledger.detail(actor, first.record.responsibility_id).scope.scope_version
        == revised.scope_version
    )


@pytest.mark.parametrize("reopen", [False, True])
@pytest.mark.parametrize("damage", ["missing", "wrong_creation_command"])
def test_current_planning_obligation_damage_refuses_controls_and_reopen(
    factory, monkeypatch, reopen, damage
):
    make, actor, _, _ = factory
    ledger = make()
    first = ledger.execute(actor, admit()).result
    paused = ledger.execute(actor, control(first)).result
    revised = ledger.execute(actor, control(paused, "revise")).result
    resume = control(revised, "resume")
    if damage == "missing":
        sql(ledger, "DELETE FROM planning_intents WHERE scope_version=2")
    else:
        sql(ledger, "UPDATE planning_intents SET command_id=? WHERE scope_version=2", (uid(),))

    def facts(handle):
        return (
            counts(handle),
            sql(handle, "SELECT * FROM planning_intents ORDER BY scope_version"),
            sql(handle, "SELECT * FROM scope_versions ORDER BY scope_version"),
            sql(handle, "SELECT * FROM store_meta"),
        )

    before = facts(ledger)
    if reopen:
        ledger.close()
        cls = module().SQLiteLedger
        current = cls._current
        inspected = []

        def inspect(self, *args):
            try:
                return current(self, *args)
            finally:
                inspected.append(facts(self))

        with monkeypatch.context() as patch:
            patch.setattr(cls, "_current", inspect)
            with pytest.raises(module().LedgerError, match="incompatible"):
                make(initialize=False)
        assert inspected == [before]
    else:
        with pytest.raises(module().LedgerError, match="incompatible"):
            ledger.execute(actor, resume)
        assert ledger.command_result(actor, resume.command_id) is None
        assert facts(ledger) == before
        assert not ledger._connection.in_transaction


def test_resume_only_updates_original_current_scope_planning_obligation(factory):
    make, actor, _, _ = factory
    ledger = make()
    first = ledger.execute(actor, admit()).result
    paused = ledger.execute(actor, control(first)).result
    revise_command = control(paused, "revise")
    revised = ledger.execute(actor, revise_command).result
    sql(
        ledger,
        "CREATE TEMP TRIGGER refuse_planning_insert BEFORE INSERT ON planning_intents BEGIN SELECT RAISE(ABORT, 'resume must update'); END",
    )
    resumed = ledger.execute(actor, control(revised, "resume")).result
    assert resumed.outcome == "applied"
    assert sql(ledger, "SELECT command_id,status FROM planning_intents WHERE scope_version=2") == [
        (revise_command.command_id, "blocked")
    ]


def test_integer_head_exhaustion_cannot_overflow_or_reset(factory):
    make, actor, _, _ = factory
    ledger = make()
    first = ledger.execute(actor, admit()).result
    sql(
        ledger,
        "UPDATE responsibilities SET record_version=?,control_version=?",
        (2**63 - 2, 2**63 - 2),
    )
    current = ledger.snapshot(actor).records[0]
    exhausted = ledger.execute(actor, control(first.model_copy(update={"record": current}))).result
    assert exhausted.outcome == "rejected" and exhausted.reason == "version_exhausted"
    assert counts(ledger)["changes"] == 1


def test_checkpoint_is_passive_detached_and_bounded(factory):
    make, actor, _, _ = factory
    ledger = make()
    ledger.execute(actor, admit())
    busy, total, completed = ledger.checkpoint()
    assert busy == 0 and total >= completed >= 0
    assert not ledger._connection.in_transaction


def test_restart_preserves_epoch_and_original_result(factory):
    make, actor, _, _ = factory
    ledger = make()
    result = ledger.execute(actor, admit()).result
    epoch = ledger.snapshot(actor).store_epoch
    ledger.close()
    reopened = make(initialize=False, owner_incarnation=uid())
    actor = actor.model_copy(update={"owner_incarnation": reopened.owner_incarnation})
    assert reopened.snapshot(actor).store_epoch == epoch
    assert reopened.command_result(actor, result.command_id) == result


@pytest.mark.parametrize("initialize", [False, True])
@pytest.mark.parametrize("fault", ["foreign", "corrupt", "empty"])
def test_existing_store_never_silently_replaced(factory, tmp_path, fault, initialize):
    make, actor, _, _ = factory
    path = tmp_path / "canonical.sqlite"
    if fault in {"corrupt", "empty"}:
        path.write_bytes(b"not a SQLite store" if fault == "corrupt" else b"")
    else:
        ledger = make()
        ledger.close()
    with pytest.raises(module().LedgerError):
        make(initialize=initialize, **({"store_id": uid()} if fault == "foreign" else {}))


def test_existing_marker_with_missing_store_refuses(factory):
    make, _, _, _ = factory
    with pytest.raises(module().LedgerError) as caught:
        make(initialize=False)
    assert caught.value.code == "store_missing"


@pytest.mark.parametrize(
    "table",
    [
        "responsibilities",
        "scope_versions",
        "command_dispositions",
        "transition_history",
        "planning_intents",
        "projection_intents",
        "scope_heads",
        "changes",
    ],
)
@pytest.mark.parametrize("phase", ["before", "after"])
def test_schema_ddl_failure_is_atomic_and_identity_retry_is_explicit(
    factory, monkeypatch, table, phase
):
    make, actor, _, _ = factory
    cls = module().SQLiteLedger
    original = cls._run
    cuts = []

    def fail(self, query, parameters=()):
        selected = query.startswith("CREATE TABLE " + table + " ")
        if selected and phase == "before":
            cuts.append(table)
            raise RuntimeError("DDL fault")
        result = original(self, query, parameters)
        if selected and phase == "after":
            cuts.append(table)
            raise RuntimeError("DDL fault")
        return result

    with monkeypatch.context() as patch:
        patch.setattr(cls, "_run", fail)
        with pytest.raises(module().LedgerError):
            make()
    assert cuts == [table]
    # No ordinary existing-store start can promote an incomplete bootstrap.
    with pytest.raises(module().LedgerError):
        make(initialize=False)
    ledger = make(initialize=True)
    assert ledger.snapshot(actor).records == ()
    assert sql(ledger, "PRAGMA user_version")[0][0] == 1


def test_open_cleanup_transfers_live_handle_for_same_thread_confirmed_retry(factory, monkeypatch):
    m = module()
    make, actor, _, _ = factory
    ready = make()
    ready.close()
    original_connect = m.sqlite3.connect
    closer_threads = []

    class FailFirstClose(m.sqlite3.Connection):
        def close(self):
            closer_threads.append(threading.get_ident())
            if len(closer_threads) == 1:
                raise OSError("close not confirmed")
            super().close()

    def connect(*args, **kwargs):
        return original_connect(*args, **kwargs, factory=FailFirstClose)

    def validation_fails(self):
        raise m.LedgerError("incompatible_schema")

    with monkeypatch.context() as patch:
        patch.setattr(m.sqlite3, "connect", connect)
        patch.setattr(m.SQLiteLedger, "_settings", validation_fails)
        with pytest.raises(m.LedgerOpenCleanupError) as interrupted:
            make(initialize=False)
        stranded = interrupted.value.ledger
        assert stranded.is_terminal()
        with pytest.raises(m.LedgerError, match="owner_closed"):
            stranded.snapshot(actor)
        stranded.close()
        stranded.close()
    assert closer_threads == [threading.get_ident()] * 2
    assert not make(initialize=False).is_terminal()
