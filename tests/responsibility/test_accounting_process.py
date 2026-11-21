"""Real-process whole-parent accounting (Slice 3 T6, design §5, §7 and §12).

Every case runs a real owner process (`evaluation_app.py serve --handoff` on a
level 3 store: `bootstrap --handoff --accounting` wrote the registration and the
accounting file before the first start), the real public routes with native
auth, the real private listener, and real worker processes (`python -m
deeptutor.workers.synthetic_planner`, or `handoff_worker_fixture.py`, which runs
the same guard and loop with hold hooks and `--claim-first`). Faults come only
from outside: SIGKILL of a worker's process group, SIGKILL of the owner, a user's
pause. The owner's clock is never faked.

Fixture (owner-accepted S3-D3 numbers): payer `p_shared` {alice, bob} and
`p_solo` {carol}, each one open attempt and 48 fixture units; the bootstrap admin
is allowlisted and in no payer. Per responsibility 4 attempts, 1 MiB, 40 fixture
units of which 8 are set aside; per attempt 1, 278,528 bytes, 16 units.

Everything is read through the public accounting endpoint, which carries no
payer balance; the payer's own row is read from the stopped store only.

Linux only (process groups, /proc); the harness reports other hosts NOT RUN.
"""

import signal
import sys
import time

import pytest

from tests.responsibility.test_handoff_process import (
    LEASE_S,
    QUEUE_WAIT_S,
    SWEEP_S,
    Deployment,
    qualified,
    store_rows,
    wait_until,
)

ACCOUNTING_BOOTSTRAP = ("--handoff", "--accounting")
UNITS = ("attempts", "checkpoint_bytes", "fixture_units")
PAYER_FIXTURE_UNITS = 48
ATTEMPT_UNITS = 16
FORWARD_UNITS = 32  # 40 allowed, 8 set aside for recovery
STALE_CODES = {"stale_instance", "stale_incarnation"}
# Several discovery intervals (500 ms each) with no new claim: no receipt loop.
QUIET_DISCOVERIES = 6

pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux"),
    reason="real-process kill evidence is Linux-only; the harness reports NOT RUN",
)


@pytest.fixture
def deployment(request):
    qualified(request.config)
    instance = Deployment(bootstrap_args=ACCOUNTING_BOOTSTRAP)
    try:
        yield instance
    finally:
        instance.close()
    assert not instance.root.exists()


# ------------------------------------------------------------------ helpers


def admit(d, title, who):
    record = d.admit(title, who)
    return record["responsibility_id"]


def detail(d, rid, who):
    response = d.api("GET", "responsibilities/" + rid, who)
    assert response.status_code == 200, response.text
    return response.json()["record"]


def assignment(d, rid, who, scope_version=None):
    response = d.api("GET", f"responsibilities/{rid}/planning-handoff", who)
    assert response.status_code == 200, response.text
    assignments = response.json()["assignments"]
    if scope_version is None:
        return assignments[0]
    return next(a for a in assignments if a["scope_version"] == scope_version)


def control(d, rid, who, operation):
    record = detail(d, rid, who)
    command = dict(
        operation=operation,
        responsibility_id=rid,
        expected_record_version=record["record_version"],
        expected_scope_version=record["scope_version"],
        expected_control_version=record["control_version"],
    )
    if operation == "revise":
        command["scope"] = dict(
            title="Revised scope",
            outcome="Other outcome",
            completion_criteria=["Three"],
            execution_policy="tracking_only",
        )
    response = d.post_command(command, who)
    assert response.status_code == 200, response.text
    return response.json()["record"]


def units(view):
    return {unit["unit"]: unit for unit in view["units"]}


def legs(attempt):
    return {unit["unit"]: unit for unit in attempt["units"]}


def attempt_of(view, attempt_no, scope_version=1):
    return next(
        a
        for a in view["attempts"]
        if (a["scope_version"], a["attempt_no"]) == (scope_version, attempt_no)
    )


def conserved(view):
    """Every unit: used + in use + uncertain + set aside + remaining = allowance, and the parent's
    figures are exactly the sum of its attempts' legs (no amount without the attempt it belongs to)."""
    for unit in view["units"]:
        assert unit["overrun"] == 0, unit
        assert (
            unit["used"]
            + unit["in_use_now"]
            + unit["uncertain"]
            + unit["set_aside_for_recovery"]
            + unit["remaining"]
        ) == unit["allowance"], unit
    for name, unit in units(view).items():
        found = [legs(a)[name] for a in view["attempts"]]
        assert unit["used"] == sum(leg["settled"] for leg in found), (name, view)
        assert unit["uncertain"] == sum(leg["uncertain"] for leg in found), (name, view)
        assert unit["in_use_now"] == sum(
            max(leg["reserved"], leg["consumed"])
            for a in view["attempts"]
            if a["state"] == "open"
            for leg in (legs(a)[name],)
        ), (name, view)
    for attempt in view["attempts"]:
        for leg in attempt["units"]:
            if attempt["state"] == "settled":
                assert leg["settled"] == leg["consumed"], attempt
                assert leg["settled"] + leg["uncertain"] + leg["released"] == max(
                    leg["reserved"], leg["consumed"]
                ), attempt
            else:
                assert (leg["settled"], leg["uncertain"], leg["released"]) == (0, 0, 0), attempt


def read(d, rid, who):
    """The public accounting read, strictly validated and checked for conservation."""
    from deeptutor.services.responsibility.accounting_models import ResponsibilityAccountingView

    response = d.api("GET", f"responsibilities/{rid}/accounting", who)
    assert response.status_code == 200, response.text
    view = response.json()
    ResponsibilityAccountingView.model_validate(view)
    assert view["responsibility_id"] == rid
    conserved(view)
    return view


def stable(view):
    return {key: value for key, value in view.items() if key != "observed_at"}


def shared_payer_reads(d, members):
    """Read every parent of one payer, then the first again; check the payer's figures.

    The view has no payer balance, so the payer is checked from its members' parents:
    their fixture units in use, used and uncertain never exceed its 48, and its single
    open-attempt slot is never held twice. Reads are not one transaction, so two
    parents shown in use count as a violation only when the first parent is in use
    both before and after the others were read.
    """
    views = [read(d, rid, who) for rid, who in members]
    again = read(d, *members[0])
    fixture = sum(
        units(v)["fixture_units"][k] for v in views for k in ("used", "in_use_now", "uncertain")
    )
    assert fixture <= PAYER_FIXTURE_UNITS, views
    busy = [units(v)["attempts"]["in_use_now"] for v in views]
    assert all(value in (0, 1) for value in busy), views
    if busy[0] and units(again)["attempts"]["in_use_now"]:
        assert not any(busy[1:]), ("payer slot held twice", views, again)
    elif sum(busy[1:]) > 1:
        raise AssertionError(("payer slot held twice", views))
    return views


def watch(d, members, predicate, timeout, message):
    """Poll the payer's parents (checking conservation each time) until `predicate()` holds."""

    def step():
        shared_payer_reads(d, members)
        return predicate()

    return wait_until(step, timeout, 0.2, message)


def quiet_after_claim_first(worker, handle):
    """The worker's one forced claim, then several real discoveries without the handle or any claim."""
    forced = worker.wait_event("discover")
    assert (forced["forced"], forced["handles"]) == (True, [handle]), forced
    claim = worker.wait_event("claim")
    worker.wait_event(
        "discover", count=QUIET_DISCOVERIES, where=lambda e: not e["forced"], timeout=60
    )
    discovered = [e for e in worker.events("discover") if not e["forced"]]
    assert all(handle not in e["handles"] for e in discovered), discovered
    assert len(worker.events("claim")) == 1, worker.tail()
    assert [e["op"] for e in worker.events("write")] == ["claim"], worker.tail()
    return claim


def stop_loop(worker):
    worker.process.send_signal(signal.SIGTERM)
    assert worker.wait() == 0, worker.tail()


def replies(worker, op):
    return [e for e in worker.events("reply") if e["op"] == op]


def receipts(d, where="", args=()):
    return store_rows(
        d,
        "SELECT worker_id, operation, disposition, reason, responsibility_id FROM worker_receipts"
        + (" WHERE " + where if where else ""),
        args,
    )


# --------------------------------------------- two workers, one shared payer


def test_two_workers_two_parents_conserve_shared_payer(deployment):
    """FX-BUD-01 (serialised), DOM-Q05, DOM-Q06, REL-07, REL-08 (late evidence once).

    Alice's and Bob's parents share `p_shared` (one open attempt). A fixture worker holds
    Alice's attempt; the real worker loops and is offered nothing. Alice pauses while her
    worker is alive: the owner closes the attempt (1 used, 15 uncertain) and the slot frees,
    so the real worker runs Bob's parent. Alice's worker then continues: its checkpoint
    (count 2) is refused `attempt_closed` yet settles the uncertain amount once (2 used, 14
    released); its final release repeats the count and changes nothing. After resume the
    real worker finishes Alice's parent. Conservation holds on every read.
    """
    d = deployment
    d.start_owner()
    a = admit(d, "Shared payer alpha", "alice")
    holder = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1")
    held = holder.wait_event("held")
    b = admit(d, "Shared payer beta", "bob")
    members = [(a, "alice"), (b, "bob")]
    va, vb = shared_payer_reads(d, members)
    open_a = attempt_of(va, 1)
    assert (open_a["state"], open_a["outcome"]) == ("open", "in_progress")
    assert legs(open_a)["fixture_units"]["consumed"] == 1  # checkpoint 1 carried count 1
    assert [units(va)[u]["in_use_now"] for u in UNITS] == [1, 278528, ATTEMPT_UNITS]
    assert units(va)["fixture_units"]["remaining"] == FORWARD_UNITS - ATTEMPT_UNITS
    # Bob's parent waits for the payer's only slot; the reason names nothing of Alice's.
    assert (vb["waiting"], vb["constraint"], vb["attempts"]) == (
        ["shared_capacity_in_use"],
        "shared",
        [],
    )

    runner = d.worker("w_beta", real=True)  # the unmodified worker, looping
    quiet = time.monotonic() + 2.5  # five discovery intervals of the looping runner
    watch(d, members, lambda: time.monotonic() > quiet, 30, "reads while the runner waits")
    assert assignment(d, b, "bob")["attempts"] == [], "B was offered while the payer slot was taken"

    control(d, a, "alice", "pause")
    paused = read(d, a, "alice")
    first = attempt_of(paused, 1)
    assert (first["state"], first["outcome"]) == ("settled", "stopped_without_full_report")
    assert {
        k: legs(first)["fixture_units"][k] for k in ("settled", "uncertain", "released")
    } == dict(settled=1, uncertain=15, released=0)
    assert [
        units(paused)["fixture_units"][k] for k in ("used", "in_use_now", "uncertain", "remaining")
    ] == [1, 0, 15, FORWARD_UNITS - ATTEMPT_UNITS]
    # The owner's closure freed the slot: the waiting parent proceeds.
    watch(
        d,
        members,
        lambda: assignment(d, b, "bob")["status"] == "awaiting_result_validation",
        60,
        "Bob's parent to finish once the slot is free",
    )

    # Alice's worker is still alive: its next step carries its count (late evidence).
    holder.send()
    assert holder.wait() == 0, holder.tail()
    (written,) = replies(holder, "checkpoint")[1:]
    assert (written["outcome"], written["code"]) == ("rejected", "attempt_closed"), holder.events(
        "reply"
    )
    (last,) = replies(holder, "release")
    assert last["outcome"] == "rejected", last  # the final count rides on one more command
    evidenced = read(d, a, "alice")
    first = attempt_of(evidenced, 1)
    assert (first["state"], first["outcome"]) == ("settled", "reported_later")
    assert {
        k: legs(first)["fixture_units"][k] for k in ("consumed", "settled", "uncertain", "released")
    } == dict(consumed=2, settled=2, uncertain=0, released=14)
    fixture = units(evidenced)["fixture_units"]
    assert (fixture["used"], fixture["uncertain"], fixture["remaining"]) == (
        2,
        0,
        FORWARD_UNITS - 2,
    )
    assert evidenced["accounting_revision"] > paused["accounting_revision"]
    # A second report (the release, after the checkpoint's) changed nothing.
    time.sleep(1)
    assert stable(read(d, a, "alice")) == stable(evidenced)

    control(d, a, "alice", "resume")
    watch(
        d,
        members,
        lambda: assignment(d, a, "alice")["status"] == "awaiting_result_validation",
        60,
        "Alice's parent to finish after resume",
    )
    stop_loop(runner)
    va, vb = shared_payer_reads(d, members)
    resumed = attempt_of(va, 2)
    assert (resumed["outcome"], legs(resumed)["fixture_units"]["settled"]) == (
        "reported",
        3,
    )  # 1, 2, 3 after cp 1
    assert [units(va)["fixture_units"][k] for k in ("used", "in_use_now", "uncertain")] == [5, 0, 0]
    assert [units(va)["attempts"]["used"], units(vb)["attempts"]["used"]] == [2, 1]
    assert [units(vb)["fixture_units"][k] for k in ("used", "in_use_now", "uncertain")] == [4, 0, 0]
    assert attempt_of(vb, 1)["outcome"] == "reported" and held["attempt_no"] == 1
    d.stop_owner()
    # The payer's own row (not readable by any user) agrees with its members' parents.
    assert store_rows(
        d,
        "SELECT payer_id, open_attempts_in_use, fixture_units_settled, fixture_units_reserved, "
        "fixture_units_unknown, late_evidence_count FROM accounting_payers ORDER BY payer_id",
    ) == [("p_shared", 0, 9, 0, 0, 1), ("p_solo", 0, 0, 0, 0, 0)]
    assert store_rows(
        d, "SELECT worker_id, reported, kind, released FROM accounting_late_evidence"
    ) == [("w_alpha", 2, "evidence", 14)]
    # Never two open attempts under the payer at once.
    spans = sorted(store_rows(d, "SELECT opened_at, closed_at FROM planning_attempts"))
    assert len(spans) == 3 and all(closed for _, closed in spans)
    assert all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1)), spans


# -------------------------------------------- payer wait, isolation, no payer


def test_second_parent_waits_for_shared_capacity_then_proceeds(deployment):
    """FX-BUD-01 (serialised), DOM-Q01, DD:642, DD:702.

    Bob's claim, forced while Alice's attempt holds the shared slot, is refused
    `payer_open_attempts_in_use` with a durable receipt; discovery then stops offering it.
    Bob sees only that shared capacity is in use, and neither user can read the other's
    accounting. When Alice's worker finishes, Bob's next discovery offers his parent and
    it finishes. An allowlisted account in no payer cannot start work: the refusal is
    recorded and its read says so.
    """
    d = deployment
    d.start_owner()
    a = admit(d, "Alice holds the slot", "alice")
    holder = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1")
    held = holder.wait_event("held")
    b = admit(d, "Bob waits", "bob")
    b_handle = assignment(d, b, "bob")["assignment_id"]
    waiter = d.worker("w_beta", "--claim-first", b_handle)  # w_beta has no earlier process
    refused = quiet_after_claim_first(waiter, b_handle)
    assert (refused["outcome"], refused["reason"], refused["attempt_no"], refused["scope"]) == (
        "rejected",
        "payer_open_attempts_in_use",
        None,
        None,
    )

    blocked = d.api("GET", f"responsibilities/{b}/accounting", "bob")
    view = read(d, b, "bob")
    assert (view["waiting"], view["constraint"], view["attempts"]) == (
        ["shared_capacity_in_use"],
        "shared",
        [],
    )
    assert all((u["used"], u["in_use_now"], u["uncertain"]) == (0, 0, 0) for u in view["units"])
    alice = d.fixture["alice"]
    for forbidden in (
        "p_shared",
        "p_solo",
        "payer",
        a,
        held["assignment_id"],
        "w_alpha",
        "w_beta",
        alice["uid"],
        alice["username"],
        "member",
        "account_id",
    ):
        assert forbidden not in blocked.text, forbidden
    # A second ordinary user cannot read another user's accounting (as for detail).
    for rid, who in ((a, "bob"), (b, "alice"), (a, "carol")):
        denied = d.api("GET", f"responsibilities/{rid}/accounting", who)
        reference = d.api("GET", "responsibilities/" + rid, who)
        assert denied.status_code == 404 and denied.json()["error"]["code"] == "not_found"
        assert denied.json() == reference.json() and rid not in denied.text

    holder.send()  # Alice's worker finishes: worker closed, slot freed
    assert holder.wait() == 0, holder.tail()
    proceeded = waiter.wait_event("claim", count=2, timeout=60)
    assert (proceeded["outcome"], proceeded["assignment_id"], proceeded["attempt_no"]) == (
        "applied",
        b_handle,
        1,
    )
    wait_until(
        lambda: assignment(d, b, "bob")["status"] == "awaiting_result_validation",
        60,
        0.2,
        "Bob's parent to finish",
    )
    stop_loop(waiter)
    va, vb = read(d, a, "alice"), read(d, b, "bob")
    for done in (va, vb):
        assert [units(done)["fixture_units"][k] for k in ("used", "in_use_now", "uncertain")] == [
            4,
            0,
            0,
        ]
        assert (done["waiting"], [x["outcome"] for x in done["attempts"]]) == ([], ["reported"])

    # An allowlisted account in no payer: its parent is never offered and a claim is refused.
    n = admit(d, "No payer", "no_payer")
    n_handle = assignment(d, n, "no_payer")["assignment_id"]
    before = read(d, n, "no_payer")
    assert (before["waiting"], before["constraint"]) == (["no_payer"], "shared")
    stranger = d.worker(
        "w_alpha", "--claim-first", n_handle
    )  # w_alpha's earlier process has exited
    unresolved = quiet_after_claim_first(stranger, n_handle)
    assert (unresolved["outcome"], unresolved["reason"], unresolved["attempt_no"]) == (
        "rejected",
        "payer_unresolved",
        None,
    )
    stop_loop(stranger)
    after = read(d, n, "no_payer")
    assert stable(after) == stable(before) and after["attempts"] == []
    assert assignment(d, n, "no_payer")["attempts"] == []
    d.stop_owner()
    rejected = receipts(d, "disposition='rejected'")
    assert sorted(rejected) == sorted(
        [
            ("w_beta", "claim", "rejected", "payer_open_attempts_in_use", b),
            ("w_alpha", "claim", "rejected", "payer_unresolved", n),
        ]
    ), rejected


# ----------------------------------------------------- SIGKILL holds uncertain


def test_sigkilled_worker_units_stay_uncertain_and_block_a_later_claim(deployment):
    """FX-BUD-04, FX-KIL-01, D10 (lease expiry is not evidence).

    Two workers are SIGKILLed in turn on one parent, each after its first checkpoint.
    After each lease lapses the sweep closes the attempt: 1 used and 15 uncertain, held
    on that attempt, never moved to the replacement. With 2 used and 30 uncertain the
    parent has no forward room: discovery stops offering it, and a forced claim is refused
    `parent_fixture_units_held_unknown`, visibly in the read. Nothing reports for the killed
    attempts: that is the honest unknown case. About two lease periods (~70 s).
    """
    d = deployment
    d.start_owner()
    r = admit(d, "Killed twice", "alice")
    handle = assignment(d, r, "alice")["assignment_id"]
    lapse = LEASE_S + 2 * SWEEP_S + 30

    def settled(number):
        def probe():
            view = read(d, r, "alice")
            return (
                view
                if any(
                    x["attempt_no"] == number and x["state"] == "settled" for x in view["attempts"]
                )
                else None
            )

        return probe

    first = d.worker("w_alpha", "--once", "--hold-after-checkpoint", "1")
    first.wait_event("held")
    assert units(read(d, r, "alice"))["fixture_units"]["in_use_now"] == ATTEMPT_UNITS
    assert first.kill() == -signal.SIGKILL
    killed = time.monotonic()
    one = wait_until(settled(1), lapse, 0.5, "sweep closure of attempt 1")
    assert time.monotonic() - killed >= LEASE_S - 5  # the lease lapsed by itself
    gone = attempt_of(one, 1)
    assert gone["outcome"] == "stopped_without_full_report"
    assert {
        k: legs(gone)["fixture_units"][k] for k in ("consumed", "settled", "uncertain", "released")
    } == dict(consumed=1, settled=1, uncertain=15, released=0)
    assert [
        units(one)["fixture_units"][k] for k in ("used", "in_use_now", "uncertain", "remaining")
    ] == [1, 0, 15, FORWARD_UNITS - 16]
    assert one["waiting"] == []  # 16 still fit: a replacement may run

    second = d.worker("w_beta", "--once", "--hold-after-checkpoint", "1")
    claim = second.wait_event("claim")
    assert (claim["outcome"], claim["attempt_no"]) == ("applied", 2) and [
        p["seq"] for p in claim["prior"]
    ] == [1]
    second.wait_event("held")
    replacing = read(d, r, "alice")
    assert attempt_of(replacing, 1) == gone  # the uncertain amount stays on attempt 1
    assert legs(attempt_of(replacing, 2))["fixture_units"]["uncertain"] == 0
    assert units(replacing)["fixture_units"]["remaining"] == 0
    assert second.kill() == -signal.SIGKILL
    two = wait_until(settled(2), lapse, 0.5, "sweep closure of attempt 2")
    assert [x["outcome"] for x in two["attempts"]] == ["stopped_without_full_report"] * 2
    assert [legs(x)["fixture_units"]["uncertain"] for x in two["attempts"]] == [15, 15]
    assert [
        units(two)["fixture_units"][k] for k in ("used", "in_use_now", "uncertain", "remaining")
    ] == [2, 0, 30, 0]
    assert (two["waiting"], two["constraint"]) == (["test_units_uncertain"], "own_allowance")

    # w_alpha's earlier process was killed: its new hello retires a dead instance only.
    third = d.worker("w_alpha", "--claim-first", handle)
    refused = quiet_after_claim_first(third, handle)
    assert (refused["outcome"], refused["reason"], refused["attempt_no"]) == (
        "rejected",
        "parent_fixture_units_held_unknown",
        None,
    )
    stop_loop(third)
    assert stable(read(d, r, "alice")) == stable(two)
    assert assignment(d, r, "alice")["status"] == "queued"
    d.stop_owner()
    assert sorted(receipts(d, "operation='claim'")) == sorted(
        [
            ("w_alpha", "claim", "applied", "claimed", r),
            ("w_beta", "claim", "applied", "claimed", r),
            ("w_alpha", "claim", "rejected", "parent_fixture_units_held_unknown", r),
        ]
    )
    assert store_rows(
        d,
        "SELECT attempt_no, close_basis, evidence FROM accounting_settlements ORDER BY attempt_no",
    ) == [(1, "lease_expired_fenced", "owner_closed"), (2, "lease_expired_fenced", "owner_closed")]
    assert store_rows(d, "SELECT count(*) FROM accounting_late_evidence") == [(0,)]
    assert store_rows(
        d,
        "SELECT fixture_units_settled, fixture_units_unknown, open_attempts_in_use "
        "FROM accounting_payers WHERE payer_id='p_shared'",
    ) == [(2, 30, 0)]


# ----------------------------- owner restart; revision does not refill (carol)


def test_owner_restart_settles_open_reservations_before_worker_commands(deployment):
    """FX-BUD-04, FX-SKL-04, FX-REV-04 (whole parent across a revision).

    Revision (Carol, payer `p_solo`): three attempts on scope 1, each closed by its worker
    after one checkpoint, block the assignment at its own cap; the revision creates a new
    assignment but does not refill the parent: one more attempt runs, then a forced claim
    is refused `parent_attempts_exhausted` and discovery stops offering it.

    Restart (Alice): a worker holds after checkpoint 1 and the owner is SIGKILLed. The new
    owner's startup closure settles the attempt (1 used, 15 uncertain) before any worker
    command; the held worker's next command uses its retired instance, is refused stale,
    and nothing it sends after its new hello settles anything: the 15 stay uncertain.
    """
    d = deployment
    d.start_owner()
    c = admit(d, "Revised but not refilled", "carol")

    def worker_closed_attempt(worker_id):
        worker = d.worker(worker_id, "--once", "--hold-after-checkpoint", "1")
        held = worker.wait_event("held")
        worker.process.send_signal(
            signal.SIGTERM
        )  # the loop releases with its count at the next step
        worker.send()
        assert worker.wait() == 0, worker.tail()
        (released,) = replies(worker, "release")
        assert (released["outcome"], released["code"]) == ("applied", "released"), released
        return held

    for worker_id in ("w_alpha", "w_beta", "w_alpha"):
        worker_closed_attempt(worker_id)
    capped = assignment(d, c, "carol")
    assert (capped["status"], capped["attempt_count"]) == ("blocked", 3)
    before = read(d, c, "carol")
    assert [units(before)["attempts"][k] for k in ("used", "remaining")] == [3, 1]
    assert [units(before)["fixture_units"][k] for k in ("used", "uncertain")] == [3, 0]
    assert [x["outcome"] for x in before["attempts"]] == ["reported"] * 3
    revised = control(d, c, "carol", "revise")
    assert revised["scope_version"] == 2
    after = read(d, c, "carol")
    assert units(after) == units(before)  # nothing refilled
    assert after["accounting_revision"] >= before["accounting_revision"] and after["waiting"] == []
    worker_closed_attempt("w_beta")
    exhausted = read(d, c, "carol")
    assert [units(exhausted)["attempts"][k] for k in ("used", "in_use_now", "remaining")] == [
        4,
        0,
        0,
    ]
    assert (exhausted["waiting"], exhausted["constraint"]) == (
        ["attempts_used_up"],
        "own_allowance",
    )
    v2 = assignment(d, c, "carol", 2)
    assert (v2["status"], v2["attempt_count"]) == ("queued", 1)  # its own cap (3) would still admit
    forced = d.worker("w_alpha", "--claim-first", v2["assignment_id"])
    refused = quiet_after_claim_first(forced, v2["assignment_id"])
    assert (refused["outcome"], refused["reason"], refused["attempt_no"]) == (
        "rejected",
        "parent_attempts_exhausted",
        None,
    )
    stop_loop(forced)
    assert stable(read(d, c, "carol")) == stable(exhausted)

    # Owner restart with an open reservation.
    r = admit(d, "Running at restart", "alice")
    holder = d.worker("w_beta", "--once", "--hold-after-checkpoint", "1")
    held = holder.wait_event("held")
    assert attempt_of(read(d, r, "alice"), 1)["state"] == "open"
    d.kill_owner()
    d.start_owner()
    restarted = read(d, r, "alice")  # before the held worker sends anything
    first = attempt_of(restarted, 1)
    assert (first["state"], first["outcome"]) == ("settled", "stopped_without_full_report")
    assert [units(restarted)["fixture_units"][k] for k in ("used", "in_use_now", "uncertain")] == [
        1,
        0,
        15,
    ]
    holder.send()
    assert holder.wait() == 0, holder.tail()
    codes = [e["code"] for e in holder.events("reply") if e["status"] != 200]
    assert STALE_CODES.intersection(codes), holder.events("reply")
    assert len({h["instance_id"] for h in holder.events("hello")}) == 2
    late = read(d, r, "alice")
    assert attempt_of(late, 1) == first and units(late) == units(restarted)
    assert stable(read(d, c, "carol")) == stable(exhausted)
    d.stop_owner()
    assert store_rows(
        d,
        "SELECT close_basis, evidence FROM accounting_settlements WHERE responsibility_id=?",
        (r,),
    ) == [("owner_restart", "owner_closed")]
    assert store_rows(d, "SELECT count(*) FROM accounting_late_evidence") == [(0,)]
    assert receipts(d, "operation='claim' AND disposition='rejected'") == [
        ("w_alpha", "claim", "rejected", "parent_attempts_exhausted", c)
    ]
    assert store_rows(
        d,
        "SELECT attempts_settled, attempts_reserved FROM parent_allowances "
        "WHERE responsibility_id=?",
        (c,),
    ) == [(4, 0)]
    assert held["attempt_no"] == 1


# ------------------------------------------------- control latency under load


def test_controls_meet_deadline_under_worker_load_on_accounting_store(deployment):
    """DD:697 at level 3: Alice's (p_shared) and Carol's (p_solo) parents are flooded by two
    worker processes at their maximum rate; Bob's parent (p_shared, slot taken) is paused and
    resumed throughout and never claimed. Every control replies 200 within queue_wait_ms."""
    d = deployment
    d.start_owner()
    flooded = {admit(d, "Flood alpha", "alice"): "alice", admit(d, "Flood carol", "carol"): "carol"}
    handles = {assignment(d, rid, who)["assignment_id"] for rid, who in flooded.items()}
    (d.root / "slow-worker-transaction").write_text("200")
    floods = [d.worker(w, "--flood", "12") for w in ("w_alpha", "w_beta")]
    held = [flood.wait_event("claimed") for flood in floods]
    assert {h["assignment_id"] for h in held} == handles
    for flood in floods:
        flood.send()
    for flood in floods:
        flood.wait_event("flooding")
    b = admit(d, "Controlled during flood", "bob")
    record = detail(d, b, "bob")
    latencies, statuses = [], []
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        operation = "pause" if record["state"] == "waiting" else "resume"
        start = time.monotonic()
        response = d.post_command(
            dict(
                operation=operation,
                responsibility_id=b,
                expected_record_version=record["record_version"],
                expected_scope_version=record["scope_version"],
                expected_control_version=record["control_version"],
            ),
            "bob",
        )
        latencies.append(time.monotonic() - start)
        statuses.append(response.status_code)
        if response.status_code == 200:
            record = response.json()["record"]
    (d.root / "slow-worker-transaction").unlink()
    for flood in floods:
        assert flood.wait() == 0, flood.tail()
    results = [flood.events("flooded")[0] for flood in floods]
    print(
        "Control latency under worker flood (level 3): n=%d max=%.3fs renewals=%s"
        % (len(latencies), max(latencies), [f["renewals"] for f in results])
    )
    assert statuses and set(statuses) == {200}, statuses
    assert max(latencies) < QUEUE_WAIT_S, latencies
    assert all(f["renewals"] > 0 and f["released"] == "applied" for f in results), results
    busy = [e for flood in floods for e in flood.events("reply") if e["code"] == "worker_busy"]
    assert busy, "both worker processes competed for the single worker slot"
    # The floods wrote no planning step: each attempt settles 0 units, nothing uncertain.
    for rid, who in flooded.items():
        view = read(d, rid, who)
        assert [units(view)["fixture_units"][k] for k in ("used", "in_use_now", "uncertain")] == [
            0,
            0,
            0,
        ]
        assert [units(view)["attempts"][k] for k in ("used", "in_use_now")] == [1, 0]
        assert [x["outcome"] for x in view["attempts"]] == ["reported"]
    controlled = read(d, b, "bob")
    assert controlled["attempts"] == [] and all(u["used"] == 0 for u in controlled["units"])
    assert assignment(d, b, "bob")["attempts"] == []
    d.stop_owner()
