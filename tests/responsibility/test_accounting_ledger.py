"""Real SQLite acceptance of schema level 3: whole-parent accounting in the ledger.

Owner-thread ledger only, as test_handoff_ledger.py: the owner's payer
resolution, expiry sets and definite denials are supplied as facts.
"""

from dataclasses import dataclass, replace
import hashlib
from importlib import import_module
import re
import sqlite3
from uuid import uuid4

import pytest

from deeptutor.services.responsibility.accounting_models import PayerResolution
from deeptutor.services.responsibility.handoff import payload_digest
from deeptutor.services.responsibility.handoff_models import CheckedWorker, WorkerCommandEnvelope
from tests.responsibility.test_handoff_ledger import (
    LIMITS,
    V1_DDL_SHA256,
    Env,
    admit,
    checkpoint_env,
    control,
    plan_for,
    sql,
)

# Captured from the unmodified Slice 2 ledger before any Slice 3 edit:
# sha256("\n".join([_META_SQL, *_schema_statements(2)])).
V2_DDL_SHA256 = "b31b59ed9e7b8b7b35982b1c583279b86060151fbbc7d6b142c234bcf2798440"
V3_DDL_SHA256 = "e57e24580ae3c2e317018d4a97efe14307d588f2fcecab39159073d03373688b"
ACCOUNTING_TABLES = (
    "accounting_binding",
    "accounting_payers",
    "accounting_payer_members",
    "parent_allowances",
    "accounting_reservations",
    "accounting_legs",
    "fixture_reports",
    "accounting_settlements",
    "accounting_late_evidence",
    "accounting_overruns",
)
STATE_TABLES = (*ACCOUNTING_TABLES, "planning_attempts", "handoff_usage")


def acc():
    return import_module("deeptutor.services.responsibility.accounting")


def uid():
    return str(uuid4())


@dataclass(frozen=True)
class Binding:
    """Stand-in for config.AccountingBinding (T3): the file digest and validated terms."""

    digest: str
    terms: object


def payer(payer_id, *members, open_attempts=1, fixture_units=48):
    return {
        "payer_id": payer_id,
        "member_account_ids": list(members),
        "ceilings": {"open_attempts": open_attempts, "fixture_units": fixture_units},
    }


class AccEnv(Env):
    """A level 3 store with the accepted S3-D3 numbers and the given payers."""

    def __init__(
        self, tmp_path, payers=(payer("p_shared", "u_alice", "u_bob"), payer("p_solo", "u_carol"))
    ):
        tmp_path.mkdir(parents=True, exist_ok=True)
        super().__init__(tmp_path)
        data = {
            "profile": "evaluation-v1-accounting",
            "store_id": self.store_id,
            "instance_id": self.authority.instance_id,
            "registration_digest": self.registration.digest,
            "parent": {
                "attempts": 4,
                "checkpoint_bytes": 1048576,
                "fixture_units": 40,
                "fixture_units_recovery_reserve": 8,
            },
            "attempt": {"attempts": 1, "checkpoint_bytes": 278528, "fixture_units": 16},
            "payers": list(payers),
        }
        members = {member for item in payers for member in item["member_account_ids"]}
        self.terms = acc().validate_terms(data, LIMITS, members)
        self.binding = Binding("d" * 64, self.terms)

    def make(self, handoff="default", **kwargs):
        kwargs.setdefault("accounting", self.binding)
        return super().make(handoff, **kwargs)

    def resolve(self, account):
        ids = [p.payer_id for p in self.terms.payers if account in p.member_account_ids]
        if len(ids) == 1:
            return PayerResolution(status="payer", payer_id=ids[0])
        return PayerResolution(status="ambiguous" if ids else "none", payer_id=None)

    def parent(self, ledger, account):
        """Admit one responsibility for `account`; returns (record, assignment_id)."""
        result, aid = self.admitted(ledger, self.actor(ledger, principal=account))
        return result.record, aid

    def claim(self, ledger, worker, aid, account, command_id=None, **kwargs):
        return ledger.worker_execute(
            worker, w_env("claim", aid, command_id), payer=self.resolve(account), **kwargs
        )


@pytest.fixture
def aenv(tmp_path, require_qualified_storage):
    m = import_module("deeptutor.services.responsibility.ledger")
    runtime = m.inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, runtime.reason or "unqualified SQLite")
    made = []

    def build(name="store", **kwargs):
        environment = AccEnv(tmp_path / name, **kwargs)
        made.append(environment)
        return environment

    yield build
    for environment in made:
        environment.active[0] = True
        for handle in environment.handles:
            handle.close()


def w_env(operation, assignment_id, command_id=None, **fields):
    return WorkerCommandEnvelope(
        protocol_version="1.1",
        command_id=command_id or uid(),
        command=dict(operation=operation, assignment_id=assignment_id, **fields),
    )


def w_checkpoint(aid, attempt_no, fence, seq, units, payload=None, command_id=None):
    payload = {"step": seq} if payload is None else payload
    return w_env(
        "checkpoint",
        aid,
        command_id,
        attempt_no=attempt_no,
        fence=fence,
        seq=seq,
        payload=payload,
        digest=payload_digest(payload),
        fixture_units=units,
    )


def w_release(aid, attempt_no, fence, units):
    return w_env("release", aid, attempt_no=attempt_no, fence=fence, fixture_units=units)


def w_propose(aid, attempt_no, fence, seq, plan, units):
    return w_env(
        "propose_plan",
        aid,
        attempt_no=attempt_no,
        fence=fence,
        seq=seq,
        plan=plan,
        digest=payload_digest(plan),
        fixture_units=units,
    )


def verified(ledger):
    """Slice 2 reconciliation and the accounting verifier, as at open, after every step."""
    with ledger._transaction(write=False):
        ledger._verify_handoff()
        ledger._verify_accounting()


def state(ledger):
    return {name: sorted(sql(ledger, f"SELECT * FROM {name}"), key=repr) for name in STATE_TABLES}


def parent_row(ledger, record):
    row = sql(
        ledger,
        "SELECT attempts_settled,attempts_reserved,checkpoint_bytes_settled,checkpoint_bytes_reserved,fixture_units_settled,fixture_units_reserved,fixture_units_unknown,overrun_count,settlements,worker_closed_settlements,late_evidence_count FROM parent_allowances WHERE responsibility_id=?",
        (record.responsibility_id,),
    )[0]
    return {
        "attempts": row[0:2],
        "checkpoint_bytes": row[2:4],
        "fixture_units": row[4:7],
        "counts": row[7:],
    }


def fixture(ledger, record):
    return parent_row(ledger, record)["fixture_units"]


def payer_row(ledger, payer_id):
    return sql(
        ledger,
        "SELECT open_attempts_in_use,fixture_units_settled,fixture_units_reserved,fixture_units_unknown,overrun_count,settlements,worker_closed_settlements,late_evidence_count FROM accounting_payers WHERE payer_id=?",
        (payer_id,),
    )[0]


def legs(ledger, aid, attempt_no):
    return {
        row[0]: row[1:]
        for row in sql(
            ledger,
            "SELECT unit,reserved,consumed,settled,held_unknown,released,state FROM accounting_legs WHERE assignment_id=? AND attempt_no=?",
            (aid, attempt_no),
        )
    }


def outcome(reply):
    return reply.result.outcome, reply.result.reason


def fail_after(ledger, monkeypatch, statement, count=1):
    """Raise right after the `count`th execution of a statement (a fault inside the transaction)."""
    original, seen = ledger._run, []

    def run(query, parameters=()):
        result = original(query, parameters)
        if query.lstrip().upper().startswith(statement):
            seen.append(query)
            if len(seen) == count:
                raise RuntimeError("injected accounting fault")
        return result

    monkeypatch.setattr(ledger, "_run", run)
    return seen


def scale(n):
    # Canonical JSON of {"pad": "x" * n} is n + 10 bytes.
    return {"pad": "x" * (n - 10)}


# Schema levels


def test_level_ddl_hashes_pinned_and_each_level_extends_the_previous():
    m = import_module("deeptutor.services.responsibility.ledger")
    one, two, three = (m._schema_statements(level) for level in (1, 2, 3))
    assert m._schema_statements() == one
    for level, pinned in ((1, V1_DDL_SHA256), (2, V2_DDL_SHA256), (3, V3_DDL_SHA256)):
        joined = "\n".join([m._META_SQL, *m._schema_statements(level)])
        assert hashlib.sha256(joined.encode()).hexdigest() == pinned
    assert two[: len(one)] == one and three[: len(two)] == two
    assert three[len(two) :] == m._accounting_statements()
    assert m._anchor_statements(1) == []
    assert m._anchor_statements(2) == m._registration_statements()
    assert m._anchor_statements(3) == [
        *m._registration_statements(),
        *m._accounting_anchor_statements(),
    ]
    assert set(m._accounting_anchor_statements()) <= set(m._accounting_statements())
    # Additive only: tables, triggers and unique indexes, all STRICT tables.
    for statement in three[len(two) :]:
        assert re.match(
            r"CREATE (TABLE \w+ \(.*\) STRICT$|TRIGGER \w+ |UNIQUE INDEX \w+ )",
            " ".join(statement.split()),
        )
    # An unknown level refuses; it never yields another level's schema.
    for level in (0, 10, "3", 2.0, True, None):
        with pytest.raises(ValueError):
            m._schema_statements(level)
        with pytest.raises(ValueError):
            m._anchor_statements(level)


def test_computer_ddl_is_pinned_and_updates_only_the_shared_accounting_views():
    m = import_module("deeptutor.services.responsibility.ledger")
    seven, eight = (m._schema_statements(level) for level in (7, 8))
    for ddl, pinned in (
        (seven, "537f22acf51972fb146abfffbf9c4290581b5d709b5be8cd58f0984eaf58c1cb"),
        (eight, "d185d5b14dff20dc1a82f8efd925bf55f65bffc4d05ee91c47899f957569a646"),
    ):
        assert hashlib.sha256("\n".join([m._META_SQL, *ddl]).encode()).hexdigest() == pinned
    changed = [sql.split()[2] for sql in seven if sql not in eight]
    assert changed == ["effect_combined_parents", "effect_combined_payers"]
    assert eight[len(seven) :] == m.computer_statements()


# Reservation at claim


def test_three_leg_reservation_commits_all_or_nothing(aenv, monkeypatch):
    names = ("over", "tries", "bytes", "units", "unknown", "spent", "held")
    env = aenv(
        payers=[
            *(payer(f"p_{name}", f"u_{name}") for name in names),
            payer("p_slot", "u_slot1", "u_slot2"),
            payer("p_fault", "u_fault"),
        ]
    )
    ledger = env.make()
    worker = env.hello(ledger)

    def run_attempt(account, aid, number, fence, units, checkpoints=(), close="release"):
        claimed = env.claim(ledger, worker, aid, account).result
        assert (claimed.outcome, claimed.attempt_no, claimed.fence) == ("applied", number, fence)
        for seq, payload in enumerate(checkpoints, 1):
            reply = ledger.worker_execute(worker, w_checkpoint(aid, number, fence, seq, 0, payload))
            assert outcome(reply) == ("applied", "checkpoint_recorded")
        if close == "release":
            assert outcome(ledger.worker_execute(worker, w_release(aid, number, fence, units))) == (
                "applied",
                "released",
            )
        else:
            assert outcome(
                ledger.worker_execute(worker, w_checkpoint(aid, number, fence, 1, units))
            ) == ("applied", "checkpoint_recorded")
            ledger.sweep_expired(frozenset({(aid, number)}))
        verified(ledger)

    def revise(record, account):
        result = ledger.execute(
            env.actor(ledger, principal=account), control(record, "revise")
        ).result
        return result.record, sql(
            ledger,
            "SELECT assignment_id FROM planning_assignments WHERE responsibility_id=? AND scope_version=2",
            (record.responsibility_id,),
        )[0][0]

    refusals = []
    # Overrun recorded.
    record, aid = env.parent(ledger, "u_over")
    env.claim(ledger, worker, aid, "u_over")
    assert (
        outcome(ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 1, 17)))[1]
        == "overrun_recorded"
    )
    refusals.append(("u_over", aid, "parent_overrun_recorded"))
    # Four tries on one parent across a revision (three is the per-assignment cap).
    record, aid = env.parent(ledger, "u_tries")
    for number in (1, 2, 3):
        run_attempt("u_tries", aid, number, 2 * number - 1, 0)
    record, aid = revise(record, "u_tries")
    run_attempt("u_tries", aid, 1, 1, 0)
    refusals.append(("u_tries", aid, "parent_attempts_exhausted"))
    # Saved progress: three full attempts of 16 KiB checkpoints leave less than one worst case.
    record, aid = env.parent(ledger, "u_bytes")
    for number in (1, 2, 3):
        run_attempt("u_bytes", aid, number, 2 * number - 1, 0, [scale(16384)] * 16)
    record, aid = revise(record, "u_bytes")
    assert parent_row(ledger, record)["checkpoint_bytes"] == (3 * 16 * 16384, 0)
    refusals.append(("u_bytes", aid, "parent_checkpoint_bytes_exhausted"))
    # Test units reported in full: 9 + 9 + 16 > 32.
    record, aid = env.parent(ledger, "u_units")
    run_attempt("u_units", aid, 1, 1, 9)
    run_attempt("u_units", aid, 2, 3, 9)
    refusals.append(("u_units", aid, "parent_fixture_units_exhausted"))
    # Test units held as unknown: two attempts stop after reporting 1 (2 + 30 + 16 > 32 >= 2 + 16).
    record, aid = env.parent(ledger, "u_unknown")
    run_attempt("u_unknown", aid, 1, 1, 1, close="sweep")
    run_attempt("u_unknown", aid, 2, 3, 1, close="sweep")
    assert fixture(ledger, record) == (2, 0, 30)
    refusals.append(("u_unknown", aid, "parent_fixture_units_held_unknown"))
    # The shared slot is in use by another member's open attempt.
    _, held_open = env.parent(ledger, "u_slot1")
    env.claim(ledger, worker, held_open, "u_slot1")
    _, aid = env.parent(ledger, "u_slot2")
    refusals.append(("u_slot2", aid, "payer_open_attempts_in_use"))
    # The payer's units spent across parents: 16 + 16 + 1 + 16 > 48.
    for units in (16, 16, 1):
        _, aid = env.parent(ledger, "u_spent")
        run_attempt("u_spent", aid, 1, 1, units)
    _, aid = env.parent(ledger, "u_spent")
    refusals.append(("u_spent", aid, "payer_fixture_units_exhausted"))
    # The payer's units held as unknown across parents: 3 + 45 + 16 > 48 >= 3 + 16.
    for _ in range(3):
        _, aid = env.parent(ledger, "u_held")
        run_attempt("u_held", aid, 1, 1, 1, close="sweep")
    _, aid = env.parent(ledger, "u_held")
    refusals.append(("u_held", aid, "payer_fixture_units_held_unknown"))

    assert [reason for *_, reason in refusals] == list(acc().CLAIM_REFUSALS)
    for account, aid, reason in refusals:
        before = state(ledger)
        assignment_before = sql(
            ledger,
            "SELECT status,fence,attempt_count FROM planning_assignments WHERE assignment_id=?",
            (aid,),
        )
        reply = env.claim(ledger, worker, aid, account)
        assert outcome(reply) == ("rejected", reason) and reply.result.attempt_no is None
        after = state(ledger)
        # A durable receipt and nothing else: no attempt, no leg, no aggregate change.
        assert {k: v for k, v in after.items() if k != "handoff_usage"} == {
            k: v for k, v in before.items() if k != "handoff_usage"
        }
        assert (
            sql(
                ledger,
                "SELECT status,fence,attempt_count FROM planning_assignments WHERE assignment_id=?",
                (aid,),
            )
            == assignment_before
        )
        assert assignment_before[0][0] == "queued"
        assert ledger.worker_result("w_one", reply.result.command_id).reason == reason
        # Discovery never offers a parent the claim would refuse.
        assert aid not in {row[0] for row in ledger.discover_candidates(100)}
        verified(ledger)

    # A fault after the third leg insert rolls back the attempt, reservation, legs and aggregates.
    _, aid = env.parent(ledger, "u_fault")
    before, command_id = state(ledger), uid()
    with monkeypatch.context() as patch:
        seen = fail_after(ledger, patch, "INSERT INTO ACCOUNTING_LEGS", 3)
        with pytest.raises(env.m.LedgerError) as caught:
            env.claim(ledger, worker, aid, "u_fault", command_id)
    assert len(seen) == 3 and caught.value.outcome == "not_applied"
    assert state(ledger) == before
    with pytest.raises(env.m.LedgerError, match="original_unresolved"):
        ledger.worker_result("w_one", command_id)
    assert outcome(env.claim(ledger, worker, aid, "u_fault", command_id)) == ("applied", "claimed")
    verified(ledger)


def test_simultaneous_reservations_under_a_three_slot_payer_conserve_every_ceiling(
    aenv, monkeypatch
):
    env = aenv(payers=[payer("p_wide", "u_alice", "u_bob", open_attempts=3)])
    ledger = env.make()
    worker = env.hello(ledger)
    parents = [
        env.parent(ledger, account)
        for account in ("u_alice", "u_alice", "u_alice", "u_bob", "u_bob")
    ]
    accounts = ("u_alice", "u_alice", "u_alice", "u_bob", "u_bob")
    first_command = uid()
    first = env.claim(ledger, worker, parents[0][1], "u_alice", first_command)
    env.claim(ledger, worker, parents[1][1], "u_alice")
    verified(ledger)
    before = state(ledger)
    with monkeypatch.context() as patch:
        fail_after(ledger, patch, "INSERT INTO ACCOUNTING_LEGS", 3)
        with pytest.raises(env.m.LedgerError):
            env.claim(ledger, worker, parents[2][1], "u_alice")
    assert state(ledger) == before
    assert payer_row(ledger, "p_wide")[:3] == (2, 0, 32)
    assert outcome(env.claim(ledger, worker, parents[2][1], "u_alice")) == ("applied", "claimed")
    # Three reservations outstanding at once: 48 held, every ceiling exactly met.
    assert payer_row(ledger, "p_wide")[:4] == (3, 0, 48, 0)
    verified(ledger)
    for (_, aid), account in zip(parents[3:], accounts[3:]):
        assert outcome(env.claim(ledger, worker, aid, account)) == (
            "rejected",
            "payer_open_attempts_in_use",
        )
    # Replaying claim 1's command id returns the original receipt and reserves nothing.
    reserved = state(ledger)
    replay = env.claim(ledger, worker, parents[0][1], "u_alice", first_command)
    assert replay.duplicate and replay.result.model_copy(
        update={"duplicate": False, "released_scope": None, "prior_checkpoints": ()}
    ) == first.result.model_copy(update={"released_scope": None, "prior_checkpoints": ()})
    assert state(ledger) == reserved
    # Attempt 1 lapses without a report: its 16 stay counted as unknown, the slot frees.
    ledger.sweep_expired(frozenset({(parents[0][1], 1)}))
    assert payer_row(ledger, "p_wide")[:4] == (2, 0, 32, 16)
    assert fixture(ledger, parents[0][0]) == (0, 0, 16)
    assert outcome(env.claim(ledger, worker, parents[3][1], "u_bob")) == (
        "rejected",
        "payer_fixture_units_held_unknown",
    )
    for record, _ in parents:
        totals = parent_row(ledger, record)
        assert sum(totals["fixture_units"]) <= 32 and sum(totals["attempts"]) <= 4
    verified(ledger)


# Consumption and settlement


@pytest.mark.parametrize("full", ["global", "worker"])
@pytest.mark.parametrize(
    "report,expected_reason,added_rows",
    [
        ("overrun", "overrun_recorded", 4),
        ("late", "attempt_closed", 2),
        ("out_of_range", "fixture_report_out_of_range", 3),
    ],
)
def test_bounded_accounting_evidence_survives_full_handoff_storage(
    aenv, full, report, expected_reason, added_rows
):
    env = aenv()
    env.registration = replace(
        env.registration, limits=replace(env.registration.limits, handoff_bytes=16384)
    )
    ledger = env.make(range_limit=40)
    worker = env.hello(ledger)
    record, aid = env.parent(ledger, "u_alice")
    env.claim(ledger, worker, aid, "u_alice")
    if report == "late":
        ledger.sweep_expired(frozenset({(aid, 1)}))
        assert fixture(ledger, record) == (0, 0, 16)
    if full == "global":
        # Owner-created rows are charged but never refused; fill the operational budget.
        for _ in range(32):
            env.parent(ledger, "u_bob")
    else:
        # Fill this worker's share with real, receipted rejected commands.
        for _ in range(64):
            try:
                env.claim(ledger, worker, uid(), "u_alice")
            except env.m.LedgerError as error:
                assert error.code == "handoff_capacity_exhausted"
                break
        else:
            pytest.fail("worker share was not filled")
    before = sql(ledger, "SELECT payload_bytes,row_count FROM handoff_usage")[0]
    with pytest.raises(env.m.LedgerError, match="handoff_capacity_exhausted"):
        env.claim(ledger, worker, uid(), "u_alice")
    command = (
        w_release(aid, 1, 1, 2)
        if report == "late"
        else w_checkpoint(aid, 1, 1, 1, 20 if report == "overrun" else 41)
    )
    result = ledger.worker_execute(worker, command)
    assert outcome(result) == ("rejected", expected_reason)
    assert (
        fixture(ledger, record)
        == {"overrun": (20, 0, 0), "late": (2, 0, 0), "out_of_range": (0, 0, 0)}[report]
    )
    assert sql(
        ledger, "SELECT status,close_basis FROM planning_attempts WHERE assignment_id=?", (aid,)
    ) == [
        ("interrupted", "lease_expired_fenced")
        if report == "late"
        else ("failed", "proposal_rejected")
    ]
    after = sql(ledger, "SELECT payload_bytes,row_count FROM handoff_usage")[0]
    receipt_bytes = sql(
        ledger,
        "SELECT length(CAST(result_json AS BLOB)) FROM worker_receipts WHERE command_id=?",
        (command.command_id,),
    )[0][0]
    assert after == (before[0] + receipt_bytes, before[1] + added_rows)
    if report != "late":
        assert sql(ledger, "SELECT reserved,reported,in_arithmetic FROM accounting_overruns") == [
            (16, 20 if report == "overrun" else 41, int(report == "overrun"))
        ]
    verified(ledger)
    snapshot = state(ledger)
    assert ledger.worker_execute(worker, command).duplicate
    assert state(ledger) == snapshot
    # The exception is one-time evidence only: another ordinary command still refuses.
    with pytest.raises(env.m.LedgerError, match="handoff_capacity_exhausted"):
        env.claim(ledger, worker, uid(), "u_alice")
    if report == "late":
        with pytest.raises(env.m.LedgerError, match="handoff_capacity_exhausted"):
            ledger.worker_execute(worker, w_release(aid, 1, 1, 2))
    assert state(ledger) == snapshot


def test_worker_closed_attempt_releases_only_beyond_its_highest_report(aenv):
    env = aenv()
    ledger = env.make()
    worker = env.hello(ledger)
    record, aid = env.parent(ledger, "u_alice")
    env.claim(ledger, worker, aid, "u_alice")
    assert outcome(ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 1, 1))) == (
        "applied",
        "checkpoint_recorded",
    )
    assert outcome(ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 2, 2))) == (
        "applied",
        "checkpoint_recorded",
    )
    refused = ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 3, 3, scale(16385)))
    assert outcome(refused) == ("rejected", "checkpoint_too_large")
    assert legs(ledger, aid, 1)["fixture_units"][:2] == (16, 3)
    released = ledger.worker_execute(worker, w_release(aid, 1, 1, 3))
    assert outcome(released) == ("applied", "released")
    reports = sql(
        ledger,
        "SELECT report_no,reported,operation,applied FROM fixture_reports ORDER BY report_no",
    )
    assert reports == [
        (1, 1, "checkpoint", 1),
        (2, 2, "checkpoint", 1),
        (3, 3, "checkpoint", 0),
        (4, 3, "release", 1),
    ]
    nbytes = sql(ledger, "SELECT checkpoint_bytes FROM planning_attempts")[0][0]
    assert legs(ledger, aid, 1) == {
        "attempts": (1, 1, 1, 0, 0, "settled"),
        "checkpoint_bytes": (278528, nbytes, nbytes, 0, 278528 - nbytes, "settled"),
        "fixture_units": (16, 3, 3, 0, 13, "settled"),
        "open_attempts": (1, 0, 0, 0, 1, "settled"),
    }
    assert sql(ledger, "SELECT close_basis,evidence FROM accounting_settlements") == [
        ("worker_released", "worker_closed")
    ]
    assert parent_row(ledger, record) == {
        "attempts": (1, 0),
        "checkpoint_bytes": (nbytes, 0),
        "fixture_units": (3, 0, 0),
        "counts": (0, 1, 1, 0),
    }
    assert payer_row(ledger, "p_shared") == (0, 3, 0, 0, 0, 1, 1, 0)
    verified(ledger)
    # Nothing is released or settled twice, and no aggregate falls without its evidence.
    refused = [
        "UPDATE parent_allowances SET fixture_units_settled=fixture_units_settled-1,revision=revision+1",
        "UPDATE accounting_payers SET fixture_units_unknown=fixture_units_unknown-0,revision=revision",
        "UPDATE accounting_legs SET released=released WHERE unit='fixture_units'",
        "DELETE FROM accounting_settlements",
        "UPDATE accounting_reservations SET state='open',settled_at=NULL",
        "INSERT INTO accounting_settlements SELECT * FROM accounting_settlements",
    ]
    for statement in refused:
        with pytest.raises(sqlite3.DatabaseError):
            sql(ledger, statement)
    _, open_aid = env.parent(ledger, "u_bob")
    env.claim(ledger, worker, open_aid, "u_bob")
    ledger.worker_execute(worker, w_checkpoint(open_aid, 1, 1, 1, 2))
    for statement in (
        "UPDATE accounting_payers SET open_attempts_in_use=open_attempts_in_use-1,revision=revision+1",
        "UPDATE accounting_payers SET fixture_units_reserved=fixture_units_reserved-1,revision=revision+1",
        "UPDATE parent_allowances SET attempts_reserved=attempts_reserved-1,attempts_settled=attempts_settled+1,revision=revision+1",
        "UPDATE accounting_legs SET consumed=consumed-1 WHERE unit='fixture_units' AND state='reserved'",
        "UPDATE accounting_legs SET reserved=reserved+1 WHERE state='reserved'",
    ):
        with pytest.raises(sqlite3.DatabaseError):
            sql(ledger, statement)
    verified(ledger)


def test_report_above_reservation_closes_the_attempt_and_parent_without_clipping(aenv):
    env = aenv()
    ledger = env.make(range_limit=40)
    worker = env.hello(ledger)
    record, aid = env.parent(ledger, "u_alice")
    env.claim(ledger, worker, aid, "u_alice")
    over = ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 1, 17))
    assert outcome(over) == ("rejected", "overrun_recorded")
    assert over.result.closure.model_dump() == {
        "attempt_no": 1,
        "close_basis": "proposal_rejected",
        "fence": 2,
    }
    assert over.closed == frozenset({(aid, 1)})
    assert sql(ledger, "SELECT status,close_basis,checkpoint_count FROM planning_attempts") == [
        ("failed", "proposal_rejected", 0)
    ]
    assert sql(ledger, "SELECT reserved,reported,in_arithmetic FROM accounting_overruns") == [
        (16, 17, 1)
    ]
    assert legs(ledger, aid, 1)["fixture_units"] == (16, 17, 17, 0, 0, "settled")
    assert fixture(ledger, record) == (17, 0, 0) and parent_row(ledger, record)["counts"][0] == 1
    assert payer_row(ledger, "p_shared")[:5] == (0, 17, 0, 0, 1)
    verified(ledger)
    # The parent is closed to new work; the assignment itself is still queued.
    assert sql(ledger, "SELECT status FROM planning_assignments WHERE assignment_id=?", (aid,)) == [
        ("queued",)
    ]
    assert outcome(env.claim(ledger, worker, aid, "u_alice")) == (
        "rejected",
        "parent_overrun_recorded",
    )
    assert aid not in {row[0] for row in ledger.discover_candidates(100)}
    # The payer carries the actual amount; another member's parent still fits (17 + 16 <= 48).
    _, other = env.parent(ledger, "u_bob")
    assert outcome(env.claim(ledger, worker, other, "u_bob")) == ("applied", "claimed")
    ledger.worker_execute(worker, w_release(other, 1, 1, 0))
    # A report whose arithmetic would leave the range is receipted, never an UPDATE failure.
    second, aid2 = env.parent(ledger, "u_carol")
    env.claim(ledger, worker, aid2, "u_carol")
    out = ledger.worker_execute(worker, w_checkpoint(aid2, 1, 1, 1, 2**53 - 1))
    assert outcome(out) == ("rejected", "fixture_report_out_of_range")
    assert (
        ledger.worker_result("w_one", out.result.command_id).reason == "fixture_report_out_of_range"
    )
    assert sql(
        ledger,
        "SELECT reported,in_arithmetic FROM accounting_overruns WHERE assignment_id=?",
        (aid2,),
    ) == [(2**53 - 1, 0)]
    assert legs(ledger, aid2, 1)["fixture_units"] == (16, 0, 0, 0, 16, "settled")
    assert fixture(ledger, second) == (0, 0, 0) and parent_row(ledger, second)["counts"][0] == 1
    assert sql(ledger, "SELECT count(*) FROM fixture_reports WHERE assignment_id=?", (aid2,)) == [
        (0,)
    ]
    assert outcome(env.claim(ledger, worker, aid2, "u_carol")) == (
        "rejected",
        "parent_overrun_recorded",
    )
    verified(ledger)


def test_payer_check_still_protects_unspent_units_after_an_overrun(aenv):
    env = aenv()
    ledger = env.make()
    worker = env.hello(ledger)
    _, aid = env.parent(ledger, "u_alice")
    env.claim(ledger, worker, aid, "u_alice")
    ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 1, 20))
    # Four recorded excess units cannot disable the CHECK on all subsequent units.
    with pytest.raises(sqlite3.IntegrityError):
        sql(
            ledger,
            "UPDATE accounting_payers SET fixture_units_reserved=33,revision=revision+1 WHERE payer_id='p_shared'",
        )
    _, other = env.parent(ledger, "u_bob")
    assert outcome(env.claim(ledger, worker, other, "u_bob")) == ("applied", "claimed")
    assert payer_row(ledger, "p_shared")[:4] == (1, 20, 16, 0)
    assert sql(
        ledger, "SELECT fixture_units_overrun FROM accounting_payers WHERE payer_id='p_shared'"
    ) == [(4,)]
    verified(ledger)


CLOSURES = {
    # path: (basis, evidence, fixture held after a report of 2)
    "proposal_passes": (None, "worker_closed", 0),
    "release": ("worker_released", "worker_closed", 0),
    "proposal_rejected": ("proposal_rejected", "worker_closed", 0),
    "sweep": ("lease_expired_fenced", "owner_closed", 14),
    "lapse_found_by_command": ("lease_expired_fenced", "owner_closed", 14),
    "account_denied": ("account_access_lost", "owner_closed", 14),
    "owner_control": ("owner_control", "owner_closed", 14),
    "owner_restart": ("owner_restart", "owner_closed", 14),
}


@pytest.mark.parametrize("path", list(CLOSURES))
def test_every_closure_path_settles_once_in_the_closing_transaction(aenv, monkeypatch, path):
    env = aenv()
    ledger = env.make()
    worker, other = env.hello(ledger), env.hello(ledger, "w_two")
    record, aid = env.parent(ledger, "u_alice")
    env.claim(ledger, worker, aid, "u_alice")
    ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 1, 2))
    accepted = ledger.detail(env.actor(ledger, principal="u_alice"), record.responsibility_id).scope
    if path == "owner_restart":
        ledger = env.restart(ledger)
    actions = {
        "proposal_passes": lambda: ledger.worker_execute(
            worker, w_propose(aid, 1, 1, 2, plan_for(accepted), 2)
        ),
        "release": lambda: ledger.worker_execute(worker, w_release(aid, 1, 1, 2)),
        "proposal_rejected": lambda: ledger.worker_execute(
            worker, w_propose(aid, 1, 1, 2, plan_for(accepted, scope_version=9), 2)
        ),
        "sweep": lambda: ledger.sweep_expired(frozenset({(aid, 1)})),
        "lapse_found_by_command": lambda: ledger.worker_execute(
            other, w_release(aid, 1, 1, 0), expired=frozenset({(aid, 1)})
        ),
        "account_denied": lambda: ledger.worker_execute(
            worker, w_checkpoint(aid, 1, 1, 2, 2), account_denied=True
        ),
        "owner_control": lambda: ledger.execute(
            env.actor(ledger, principal="u_alice"), control(record, "pause")
        ),
        "owner_restart": lambda: ledger.close_restart_attempts(ledger.owner_incarnation),
    }
    # A fault after the settlement row rolls the status change back with it.
    before = state(ledger)
    with monkeypatch.context() as patch:
        fail_after(ledger, patch, "INSERT INTO ACCOUNTING_SETTLEMENTS")
        with pytest.raises(env.m.LedgerError):
            actions[path]()
    assert state(ledger) == before
    assert sql(ledger, "SELECT status FROM planning_attempts") == [("open",)]
    actions[path]()
    basis, evidence, held = CLOSURES[path]
    assert sql(ledger, "SELECT close_basis FROM planning_attempts") == [(basis,)]
    assert sql(ledger, "SELECT close_basis,evidence FROM accounting_settlements") == [
        (basis, evidence)
    ]
    assert sql(ledger, "SELECT state FROM accounting_reservations") == [("settled",)]
    report = 2
    found = legs(ledger, aid, 1)
    assert found["fixture_units"] == (16, report, report, held, 16 - report - held, "settled")
    assert found["attempts"][2:5] == (1, 0, 0) and found["open_attempts"][2:5] == (0, 0, 1)
    assert (
        found["checkpoint_bytes"][3] == 0
        and found["checkpoint_bytes"][2] == found["checkpoint_bytes"][1] > 0
    )
    assert fixture(ledger, record) == (report, 0, held)
    assert parent_row(ledger, record)["counts"] == (0, 1, int(evidence == "worker_closed"), 0)
    assert payer_row(ledger, "p_shared")[:4] == (0, report, 0, held)
    verified(ledger)
    # Settled once: closing paths run again release and settle nothing twice.
    settled = state(ledger)
    ledger.sweep_expired(frozenset({(aid, 1)}))
    if ledger.owner_incarnation != worker.owner_incarnation:
        ledger.close_restart_attempts(ledger.owner_incarnation)
    with ledger._transaction(write=True):
        ledger._settle(env.m.SQLiteLedger._attempt(ledger, aid, 1), basis, "t")
    assert state(ledger) == settled


def test_original_instance_report_after_owner_closure_settles_uncertain_once(aenv):
    env = aenv()
    ledger = env.make()
    worker = env.hello(ledger)
    other = env.hello(ledger, "w_two")
    actor = env.actor(ledger, principal="u_alice")
    record, aid = env.parent(ledger, "u_alice")
    env.claim(ledger, worker, aid, "u_alice")
    ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 1, 1))
    ledger.execute(actor, control(record, "pause"))
    assert fixture(ledger, record) == (1, 0, 15) and payer_row(ledger, "p_shared")[1:4] == (
        1,
        0,
        15,
    )
    # Another worker naming the same attempt and fence is no evidence for it.
    assert outcome(ledger.worker_execute(other, w_release(aid, 1, 1, 3))) == (
        "rejected",
        "attempt_closed",
    )
    assert fixture(ledger, record) == (1, 0, 15) and not sql(
        ledger, "SELECT * FROM accounting_late_evidence"
    )
    # The live worker's next step is refused, yet its count settles the unknown once.
    late = ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 2, 2))
    assert outcome(late) == ("rejected", "attempt_closed") and late.result.closure is None
    assert legs(ledger, aid, 1)["fixture_units"] == (16, 2, 2, 0, 14, "settled")
    assert sql(ledger, "SELECT worker_id,reported,kind,released FROM accounting_late_evidence") == [
        ("w_one", 2, "evidence", 14)
    ]
    assert fixture(ledger, record) == (2, 0, 0) and parent_row(ledger, record)["counts"][3] == 1
    assert payer_row(ledger, "p_shared")[1:4] == (2, 0, 0) and payer_row(ledger, "p_shared")[7] == 1
    assert sql(ledger, "SELECT status,close_basis,fence FROM planning_attempts") == [
        ("cancelled", "owner_control", 1)
    ]
    verified(ledger)
    settled = state(ledger)
    # A second report from it changes nothing.
    assert outcome(ledger.worker_execute(worker, w_release(aid, 1, 1, 5))) == (
        "rejected",
        "attempt_closed",
    )
    assert {k: v for k, v in state(ledger).items() if k != "handoff_usage"} == {
        k: v for k, v in settled.items() if k != "handoff_usage"
    }

    # A lapse found by the worker's own slow checkpoint settles in that same transaction.
    second, aid2 = env.parent(ledger, "u_carol")
    env.claim(ledger, worker, aid2, "u_carol")
    ledger.worker_execute(worker, w_checkpoint(aid2, 1, 1, 1, 1))
    slow = ledger.worker_execute(
        worker, w_checkpoint(aid2, 1, 1, 2, 3), expired=frozenset({(aid2, 1)})
    )
    assert outcome(slow) == ("rejected", "lease_expired")
    assert legs(ledger, aid2, 1)["fixture_units"] == (16, 3, 3, 0, 13, "settled")
    assert fixture(ledger, second) == (3, 0, 0)
    verified(ledger)

    # A late report above the reservation is an overrun: nothing released, the parent closes.
    third, aid3 = env.parent(ledger, "u_carol")
    env.claim(ledger, worker, aid3, "u_carol")
    ledger.worker_execute(worker, w_checkpoint(aid3, 1, 1, 1, 1))
    ledger.sweep_expired(frozenset({(aid3, 1)}))
    assert fixture(ledger, third) == (1, 0, 15)
    ledger.worker_execute(worker, w_checkpoint(aid3, 1, 1, 2, 20))
    assert legs(ledger, aid3, 1)["fixture_units"] == (16, 20, 20, 0, 0, "settled")
    assert sql(
        ledger, "SELECT kind,released FROM accounting_late_evidence WHERE assignment_id=?", (aid3,)
    ) == [("overrun", 0)]
    assert sql(ledger, "SELECT reported,in_arithmetic FROM accounting_overruns") == [(20, 1)]
    assert fixture(ledger, third) == (20, 0, 0) and parent_row(ledger, third)["counts"][0] == 1
    assert outcome(env.claim(ledger, worker, aid3, "u_carol")) == (
        "rejected",
        "parent_overrun_recorded",
    )
    verified(ledger)

    # After a restart the original instance is retired and can never report.
    fourth, aid4 = env.parent(ledger, "u_bob")
    ledger.execute(actor, control(ledger.detail(actor, record.responsibility_id).record, "resume"))
    env.claim(ledger, worker, aid4, "u_bob")
    ledger.worker_execute(worker, w_checkpoint(aid4, 1, 1, 1, 1))
    ledger = env.restart(ledger)
    ledger.close_restart_attempts(ledger.owner_incarnation)
    assert fixture(ledger, fourth) == (1, 0, 15)
    retired = CheckedWorker(
        **{**worker.model_dump(), "owner_incarnation": ledger.owner_incarnation}
    )
    with pytest.raises(env.m.LedgerError) as caught:
        ledger.worker_execute(retired, w_checkpoint(aid4, 1, 1, 2, 2))
    assert caught.value.code in {"stale_incarnation", "stale_instance"}
    assert fixture(ledger, fourth) == (1, 0, 15)
    verified(ledger)


def test_forward_claim_cannot_use_protected_recovery_reserve(aenv):
    env = aenv()
    ledger = env.make()
    worker = env.hello(ledger)
    actor = env.actor(ledger, principal="u_alice")
    record, aid = env.parent(ledger, "u_alice")
    for number in (1, 2, 3):
        fence = 2 * number - 1
        env.claim(ledger, worker, aid, "u_alice")
        ledger.worker_execute(worker, w_checkpoint(aid, number, fence, 1, 8))
        ledger.worker_execute(worker, w_release(aid, number, fence, 8))
    assert sql(ledger, "SELECT status,blocked_reason FROM planning_assignments") == [
        ("blocked", "attempt_limit_reached")
    ]
    assert fixture(ledger, record) == (24, 0, 0)
    revised = ledger.execute(actor, control(record, "revise")).result.record
    (aid2,) = [
        row[0]
        for row in sql(
            ledger, "SELECT assignment_id FROM planning_assignments WHERE scope_version=2"
        )
    ]
    # 24 + 16 fits the 40 allowance but not the 32 forward capacity: the 8 stay protected.
    before = state(ledger)
    assert outcome(env.claim(ledger, worker, aid2, "u_alice")) == (
        "rejected",
        "parent_fixture_units_exhausted",
    )
    assert {k: v for k, v in state(ledger).items() if k != "handoff_usage"} == {
        k: v for k, v in before.items() if k != "handoff_usage"
    }
    assert sql(
        ledger,
        "SELECT fixture_units_allowance,fixture_units_recovery_reserve,revision FROM parent_allowances",
    ) == [(40, 8, 7)]
    assert revised.scope_version == 2
    view = ledger.responsibility_accounting(actor, record.responsibility_id)
    assert [
        (u.unit, u.used, u.in_use_now, u.uncertain, u.set_aside_for_recovery, u.remaining)
        for u in view.units
    ] == [
        ("attempts", 3, 0, 0, 0, 1),
        ("checkpoint_bytes", view.units[1].used, 0, 0, 0, 1048576 - view.units[1].used),
        ("fixture_units", 24, 0, 0, 8, 8),
    ]
    assert view.waiting == ("test_units_used_up",) and view.constraint == "own_allowance"
    assert [a.outcome for a in view.attempts] == ["reported"] * 3
    verified(ledger)


def test_account_without_single_payer_cannot_claim(aenv):
    env = aenv(payers=[payer("p_one", "u_alice", "u_both"), payer("p_two", "u_both")])
    ledger = env.make()
    worker = env.hello(ledger)
    _, none_aid = env.parent(ledger, "u_none")
    _, both_aid = env.parent(ledger, "u_both")
    _, alice_aid = env.parent(ledger, "u_alice")
    before = state(ledger)
    assert outcome(env.claim(ledger, worker, none_aid, "u_none")) == (
        "rejected",
        "payer_unresolved",
    )
    assert outcome(env.claim(ledger, worker, both_aid, "u_both")) == ("rejected", "payer_ambiguous")
    assert {k: v for k, v in state(ledger).items() if k != "handoff_usage"} == {
        k: v for k, v in before.items() if k != "handoff_usage"
    }
    assert [row[0] for row in ledger.discover_candidates(100)] == [alice_aid]
    # The owner's resolution must agree with the store's pin: a disagreement is integrity, not a refusal.
    command_id = uid()
    wrong = PayerResolution(status="payer", payer_id="p_one")
    with pytest.raises(env.m.LedgerError, match="incompatible_stored_context"):
        ledger.worker_execute(worker, w_env("claim", none_aid, command_id), payer=wrong)
    with pytest.raises(env.m.LedgerError, match="original_unresolved"):
        ledger.worker_result("w_one", command_id)
    with pytest.raises(ValueError):
        ledger.worker_execute(worker, w_env("claim", alice_aid))
    verified(ledger)
    view = ledger.responsibility_accounting(
        env.actor(ledger, principal="u_both"),
        sql(
            ledger,
            "SELECT responsibility_id FROM planning_assignments WHERE assignment_id=?",
            (both_aid,),
        )[0][0],
    )
    assert (view.waiting, view.constraint) == (("more_than_one_payer",), "setup")


def test_open_refuses_store_with_tampered_aggregate(aenv):
    tampers = (
        "UPDATE parent_allowances SET fixture_units_settled=fixture_units_settled+1,revision=revision+1",
        "UPDATE accounting_payers SET fixture_units_reserved=fixture_units_reserved+1,revision=revision+1",
        "UPDATE accounting_legs SET consumed=consumed+1 WHERE unit='fixture_units' AND state='reserved'",
    )
    for number, tamper in enumerate(tampers):
        env = aenv(f"store{number}")
        ledger = env.make()
        worker = env.hello(ledger)
        _, aid = env.parent(ledger, "u_alice")
        env.claim(ledger, worker, aid, "u_alice")
        ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 1, 1))
        ledger.close()
        env.make(initialize=False).close()
        with sqlite3.connect(env.path) as raw:
            raw.execute(tamper)
        with pytest.raises(env.m.LedgerError) as caught:
            env.make(initialize=False)
        assert caught.value.code == "incompatible_stored_context"
    # A level 3 store opens only at level 3, and only with its own binding.
    with pytest.raises(env.m.LedgerError, match="incompatible_store_identity_or_schema"):
        env.make(initialize=False, accounting=None)
    with pytest.raises(env.m.LedgerError, match="accounting_binding_mismatch"):
        env.make(initialize=False, accounting=replace(env.binding, digest="e" * 64))
    level2 = aenv("level2")
    level2.make(accounting=None).close()
    with pytest.raises(env.m.LedgerError, match="incompatible_store_identity_or_schema"):
        level2.make(initialize=False)
    with pytest.raises(env.m.LedgerError, match="accounting_requires_handoff"):
        level2.make(handoff=None, initialize=False)


@pytest.mark.parametrize(
    "tamper", ["report_applied", "report_operation", "report_receipt", "range_closure"]
)
def test_open_reconciles_reports_and_overrun_closure_with_their_receipts(aenv, tamper):
    env = aenv()
    ledger = env.make(range_limit=40)
    worker = env.hello(ledger)
    _, aid = env.parent(ledger, "u_alice")
    env.claim(ledger, worker, aid, "u_alice")
    ledger.worker_execute(
        worker, w_checkpoint(aid, 1, 1, 1, 41 if tamper == "range_closure" else 1)
    )
    ledger.close()
    env.make(initialize=False, range_limit=40).close()  # unchanged control opens
    changes = {
        "report_applied": ["UPDATE fixture_reports SET applied=0"],
        "report_operation": ["UPDATE fixture_reports SET operation='release'"],
        "report_receipt": ["UPDATE fixture_reports SET command_id='missing'"],
        "range_closure": [
            "UPDATE planning_attempts SET close_basis='worker_released',status='interrupted'",
            "UPDATE accounting_settlements SET close_basis='worker_released'",
        ],
    }
    # Simulate on-disk corruption without weakening the schema identity check.
    with sqlite3.connect(env.path) as raw:
        triggers = raw.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger'").fetchall()
        for name, _ in triggers:
            raw.execute(f"DROP TRIGGER {name}")
        for statement in changes[tamper]:
            raw.execute(statement)
        for _, statement in triggers:
            raw.execute(statement)
    with pytest.raises(env.m.LedgerError, match="incompatible_stored_context"):
        env.make(initialize=False, range_limit=40)


def test_worker_can_only_report_on_its_own_attempt_at_its_store_protocol(aenv):
    env = aenv()
    ledger = env.make()
    worker = env.checked(ledger)
    assert ledger.register_instance(worker, "w_one").protocol_version == "1.1"
    other = env.hello(ledger, "w_two")
    record, aid = env.parent(ledger, "u_alice")
    # A 1.0 envelope is refused at level 3 before anything is read or written.
    before = state(ledger)
    with pytest.raises(env.m.LedgerError) as caught:
        ledger.worker_execute(worker, checkpoint_env(aid, 1, 1, 1), payer=env.resolve("u_alice"))
    assert (caught.value.code, caught.value.outcome) == ("worker_protocol_mismatch", "not_applied")
    assert state(ledger) == before
    env.claim(ledger, worker, aid, "u_alice")
    command = w_checkpoint(aid, 1, 1, 1, 3)
    assert outcome(ledger.worker_execute(worker, command)) == ("applied", "checkpoint_recorded")
    # A replay with a different report is a conflict, never a second report.
    with pytest.raises(env.m.LedgerError, match="command_conflict"):
        ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 1, 4, command_id=command.command_id))
    # A lower report is refused with a receipt; no accounting row; the attempt stays open.
    reports = sql(ledger, "SELECT * FROM fixture_reports")
    assert outcome(ledger.worker_execute(worker, w_checkpoint(aid, 1, 1, 2, 2))) == (
        "rejected",
        "fixture_report_regressed",
    )
    assert sql(ledger, "SELECT * FROM fixture_reports") == reports
    assert sql(ledger, "SELECT status FROM planning_attempts") == [("open",)]
    # Another worker, or a re-registered instance of the same worker, cannot report for it.
    assert outcome(ledger.worker_execute(other, w_checkpoint(aid, 1, 1, 2, 9))) == (
        "rejected",
        "stale_fence",
    )
    renewed = env.hello(ledger)
    assert outcome(ledger.worker_execute(renewed, w_release(aid, 1, 1, 9))) == (
        "rejected",
        "stale_fence",
    )
    assert legs(ledger, aid, 1)["fixture_units"][:2] == (16, 3)
    assert sql(ledger, "SELECT reported FROM fixture_reports") == [(3,)]
    verified(ledger)
    # Re-helloing the same worker id cannot resolve an owner-closed attempt either.
    ledger.sweep_expired(frozenset({(aid, 1)}))
    newest = env.hello(ledger)
    assert outcome(ledger.worker_execute(newest, w_release(aid, 1, 1, 9))) == (
        "rejected",
        "attempt_closed",
    )
    assert fixture(ledger, record) == (3, 0, 13)
    assert not sql(ledger, "SELECT * FROM accounting_late_evidence")
    verified(ledger)
    # A level 2 store answers 1.0 and refuses reports and payer facts.
    level2 = aenv("level2")
    plain = level2.make(accounting=None)
    w2 = level2.checked(plain)
    assert plain.register_instance(w2, "w_one").protocol_version == "1.0"
    _, aid2 = level2.admitted(plain)
    with pytest.raises(level2.m.LedgerError, match="worker_protocol_mismatch"):
        plain.worker_execute(w2, w_checkpoint(aid2, 1, 1, 1, 0))
    with pytest.raises(ValueError):
        plain.worker_execute(w2, checkpoint_env(aid2, 1, 1, 1), payer=env.resolve("u_alice"))
    with pytest.raises(level2.m.LedgerError, match="accounting_unsupported"):
        plain.responsibility_accounting(level2.actor(plain), record.responsibility_id)
    assert not {row[0] for row in sql(plain, "SELECT name FROM sqlite_master")} & set(
        ACCOUNTING_TABLES
    )
