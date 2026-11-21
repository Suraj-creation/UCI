"""Pure accounting decisions and file rules: no ledger, SQLite, files, sockets or clocks."""

from copy import deepcopy
from dataclasses import replace
from importlib import import_module

import pytest

STORE = "10000000-0000-4000-8000-000000000001"
INSTANCE = "40000000-0000-4000-8000-000000000004"
LIMITS = {"checkpoints_per_attempt": 16, "checkpoint_bytes": 16384, "proposal_bytes": 32768}
ALLOWED = frozenset({"alice", "bob", "carol"})
DROP = object()


def acc():
    return import_module("deeptutor.services.responsibility.accounting")


def acc_models():
    return import_module("deeptutor.services.responsibility.accounting_models")


def accounting_file(*edits):
    """The accepted S3-D3 numbers; edits are (dotted path, value) pairs, DROP deletes."""
    value = {
        "profile": "evaluation-v1-accounting",
        "store_id": STORE,
        "instance_id": INSTANCE,
        "registration_digest": "a" * 64,
        "parent": {
            "attempts": 4,
            "checkpoint_bytes": 1048576,
            "fixture_units": 40,
            "fixture_units_recovery_reserve": 8,
        },
        "attempt": {"attempts": 1, "checkpoint_bytes": 278528, "fixture_units": 16},
        "payers": [
            {
                "payer_id": "p_shared",
                "member_account_ids": ["alice", "bob"],
                "ceilings": {"open_attempts": 1, "fixture_units": 48},
            },
            {
                "payer_id": "p_solo",
                "member_account_ids": ["carol"],
                "ceilings": {"open_attempts": 1, "fixture_units": 48},
            },
        ],
    }
    for path, new in edits:
        *parents, last = [int(part) if part.isdigit() else part for part in path.split(".")]
        target = value
        for part in parents:
            target = target[part]
        if new is DROP:
            del target[last]
        else:
            target[last] = new
    return value


def test_claim_decision_names_the_first_failing_leg_and_unit():
    a = acc()
    terms = a.validate_terms(accounting_file(), LIMITS, ALLOWED)
    fresh = a.ParentUsage()
    slot = a.PayerUsage("p_shared")

    def hold(parent, payer, admit):
        reserved = admit.reserved
        return (
            replace(
                parent,
                attempts_reserved=parent.attempts_reserved + reserved["attempts"],
                checkpoint_bytes_reserved=parent.checkpoint_bytes_reserved
                + reserved["checkpoint_bytes"],
                fixture_units_reserved=parent.fixture_units_reserved + reserved["fixture_units"],
            ),
            replace(
                payer,
                open_attempts_in_use=payer.open_attempts_in_use + reserved["open_attempts"],
                fixture_units_reserved=payer.fixture_units_reserved + reserved["fixture_units"],
            ),
        )

    def close(parent, payer, basis, bytes_used, reported):
        # Settlement of one attempt as the ledger will apply it, leg by leg.
        evidence = a.evidence_for(basis)
        assert a.settle_leg("attempts", 1, 1, evidence) == (1, 0, 0)
        _, _, freed = a.settle_leg("open_attempts", 1, 0, evidence)
        used, _, spare = a.settle_leg("checkpoint_bytes", 278528, bytes_used, evidence)
        assert used + spare == 278528
        settled, unknown, released = a.settle_leg("fixture_units", 16, reported, evidence)
        assert settled + unknown + released == max(16, reported)
        return (
            replace(
                parent,
                attempts_settled=parent.attempts_settled + 1,
                attempts_reserved=parent.attempts_reserved - 1,
                checkpoint_bytes_settled=parent.checkpoint_bytes_settled + used,
                checkpoint_bytes_reserved=parent.checkpoint_bytes_reserved - 278528,
                fixture_units_settled=parent.fixture_units_settled + settled,
                fixture_units_reserved=parent.fixture_units_reserved - 16,
                fixture_units_unknown=parent.fixture_units_unknown + unknown,
            ),
            replace(
                payer,
                open_attempts_in_use=payer.open_attempts_in_use - freed,
                fixture_units_settled=payer.fixture_units_settled + settled,
                fixture_units_reserved=payer.fixture_units_reserved - 16,
                fixture_units_unknown=payer.fixture_units_unknown + unknown,
            ),
        )

    # Worked example 5.6: the parent's forward fixture capacity is 32 (40 less the protected 8).
    admit = a.decide_claim(terms, fresh, slot)
    assert admit.reserved == {
        "attempts": 1,
        "checkpoint_bytes": 278528,
        "fixture_units": 16,
        "open_attempts": 1,
    }
    assert (
        list(admit.reserved)
        == list(a.UNITS)
        == ["attempts", "checkpoint_bytes", "fixture_units", "open_attempts"]
    )
    assert a.forward_capacity(terms, fresh) == {
        "attempts": 4,
        "checkpoint_bytes": 1048576,
        "fixture_units": 32,
    }
    payer_ok = acc_models().PayerResolution(status="payer", payer_id="p_shared")
    assert a.waiting_reasons(terms, fresh, payer_ok, slot) == ()
    parent, payer = hold(fresh, slot, admit)
    assert a.forward_capacity(terms, parent)["fixture_units"] == 16
    assert a.decide_claim(terms, parent, payer) == a.Refuse("payer_open_attempts_in_use")
    waiting = a.waiting_reasons(terms, parent, payer_ok, payer)
    assert (waiting, a.waiting_constraint(waiting)) == (("shared_capacity_in_use",), "shared")
    # Killed after reporting 1: the owner closes it, so 15 stay uncertain and the slot frees.
    parent, payer = close(parent, payer, "lease_expired_fenced", bytes_used=4096, reported=1)
    assert (
        parent.fixture_units_settled,
        parent.fixture_units_unknown,
        payer.open_attempts_in_use,
    ) == (1, 15, 0)
    assert a.forward_capacity(terms, parent)["fixture_units"] == 16
    second = a.decide_claim(terms, parent, payer)  # 1 + 15 + 16 == 32 fits exactly
    assert isinstance(second, a.Admit)
    parent, payer = hold(parent, payer, second)
    assert a.forward_capacity(terms, parent)["fixture_units"] == 0
    parent, payer = close(parent, payer, None, bytes_used=9000, reported=3)  # the worker closed it
    assert (parent.fixture_units_settled, parent.fixture_units_unknown) == (4, 15)
    assert a.forward_capacity(terms, parent) == {
        "attempts": 2,
        "checkpoint_bytes": 1048576 - 4096 - 9000,
        "fixture_units": 13,
    }
    assert payer.fixture_units_settled + payer.fixture_units_unknown == 19
    # Another responsibility on the same payer is killed after 1: 35 are held at the payer.
    other, payer = hold(fresh, payer, a.decide_claim(terms, fresh, payer))
    other, payer = close(other, payer, "lease_expired_fenced", bytes_used=100, reported=1)
    assert payer.fixture_units_settled + payer.fixture_units_unknown == 35
    assert a.decide_claim(terms, parent, payer) == a.Refuse("parent_fixture_units_held_unknown")
    assert a.decide_claim(terms, fresh, payer) == a.Refuse("payer_fixture_units_held_unknown")
    waiting = a.waiting_reasons(terms, parent, payer_ok, payer)
    assert (waiting, a.waiting_constraint(waiting)) == (
        ("test_units_uncertain", "shared_capacity_in_use"),
        "own_allowance",
    )

    # The first failing leg wins, in the fixed order, and clearing it reveals the next.
    broken_parent = replace(
        fresh,
        overrun_count=1,
        attempts_settled=4,
        checkpoint_bytes_settled=1048576,
        fixture_units_settled=32,
    )
    broken_payer = replace(slot, open_attempts_in_use=1, fixture_units_settled=48)
    for fix, reason in (
        ({}, "parent_overrun_recorded"),
        ({"overrun_count": 0}, "parent_attempts_exhausted"),
        ({"attempts_settled": 0}, "parent_checkpoint_bytes_exhausted"),
        ({"checkpoint_bytes_settled": 0}, "parent_fixture_units_exhausted"),
    ):
        broken_parent = replace(broken_parent, **fix)
        assert a.decide_claim(terms, broken_parent, broken_payer) == a.Refuse(reason)
    broken_parent = replace(broken_parent, fixture_units_settled=0)
    for fix, reason in (
        ({}, "payer_open_attempts_in_use"),
        ({"open_attempts_in_use": 0}, "payer_fixture_units_exhausted"),
    ):
        broken_payer = replace(broken_payer, **fix)
        assert a.decide_claim(terms, broken_parent, broken_payer) == a.Refuse(reason)
    assert isinstance(
        a.decide_claim(terms, broken_parent, replace(broken_payer, fixture_units_settled=32)),
        a.Admit,
    )
    assert a.CLAIM_REFUSALS == (
        "parent_overrun_recorded",
        "parent_attempts_exhausted",
        "parent_checkpoint_bytes_exhausted",
        "parent_fixture_units_exhausted",
        "parent_fixture_units_held_unknown",
        "payer_open_attempts_in_use",
        "payer_fixture_units_exhausted",
        "payer_fixture_units_held_unknown",
    )

    # Held-unknown is named only when the claim would fit without it; the protected 8 are never claimable.
    for settled, unknown, reason in (
        (0, 20, "parent_fixture_units_held_unknown"),
        (10, 7, "parent_fixture_units_held_unknown"),
        (17, 0, "parent_fixture_units_exhausted"),
        (24, 0, "parent_fixture_units_exhausted"),
        (16, 0, None),
        (0, 16, None),
    ):
        usage = replace(fresh, fixture_units_settled=settled, fixture_units_unknown=unknown)
        decision = a.decide_claim(terms, usage, slot)
        assert (decision.reason if isinstance(decision, a.Refuse) else None) == reason
    assert (
        replace(fresh, fixture_units_settled=24).fixture_units_settled + 16
        <= terms.parent.fixture_units
    )

    # Settlement splits by who closed the attempt; nothing is refunded without evidence.
    assert a.settle_leg("fixture_units", 16, 1, "owner_closed") == (1, 15, 0)
    assert a.settle_leg("fixture_units", 16, 1, "worker_closed") == (1, 0, 15)
    assert a.settle_leg("fixture_units", 16, 17, "worker_closed") == (17, 0, 0)
    assert a.settle_leg("fixture_units", 16, 17, "owner_closed") == (17, 0, 0)
    assert a.settle_leg("checkpoint_bytes", 278528, 4096, "owner_closed") == (4096, 0, 274432)
    assert a.settle_leg("open_attempts", 1, 0, "owner_closed") == (0, 0, 1)
    assert {
        basis: a.evidence_for(basis)
        for basis in (
            None,
            "worker_released",
            "proposal_rejected",
            "lease_expired_fenced",
            "owner_restart",
            "owner_control",
            "account_access_lost",
        )
    } == {
        None: "worker_closed",
        "worker_released": "worker_closed",
        "proposal_rejected": "worker_closed",
        "lease_expired_fenced": "owner_closed",
        "owner_restart": "owner_closed",
        "owner_control": "owner_closed",
        "account_access_lost": "owner_closed",
    }
    for bad in (
        lambda: a.evidence_for("expired"),
        lambda: a.settle_leg("tokens", 1, 0, "owner_closed"),
        lambda: a.settle_leg("fixture_units", 16, 1, "nobody"),
        lambda: a.settle_leg("fixture_units", 16, -1, "owner_closed"),
    ):
        with pytest.raises(ValueError):
            bad()

    # A report is never clipped: below the highest report is a regression, above the reservation an overrun.
    assert [a.report_kind(16, 1, reported) for reported in (0, 1, 16, 17)] == [
        "regressed",
        "within",
        "within",
        "overrun",
    ]
    # Amounts are checked against the range before any write: each aggregate plus its delta.
    assert a.within_range([10, 20], [5, 5], 25) and not a.within_range([10, 21], [5, 5], 25)
    assert a.within_range([2**63 - 2 - 7], [7], 2**63 - 2) and not a.within_range(
        [2**63 - 2 - 7], [8], 2**63 - 2
    )

    # An account with no payer, or two, waits for a reason of its own and never reaches a payer leg.
    none = acc_models().PayerResolution(status="none", payer_id=None)
    ambiguous = acc_models().PayerResolution(status="ambiguous", payer_id=None)
    assert a.waiting_reasons(terms, fresh, none, None) == ("no_payer",)
    assert a.waiting_reasons(terms, fresh, ambiguous, None) == ("more_than_one_payer",)
    assert a.waiting_constraint(a.waiting_reasons(terms, fresh, none, None)) == "setup"
    assert a.waiting_constraint(a.waiting_reasons(terms, fresh, ambiguous, None)) == "setup"
    # A parent limit still takes precedence when both its allowance and setup block work.
    assert a.waiting_constraint(("attempts_used_up", "no_payer")) == "own_allowance"
    assert (a.payer_refusal(none), a.payer_refusal(ambiguous), a.payer_refusal(payer_ok)) == (
        "payer_unresolved",
        "payer_ambiguous",
        None,
    )
    for bad in (
        {"status": "payer", "payer_id": None},
        {"status": "none", "payer_id": "p_shared"},
        {"status": "payer", "payer_id": "Shared"},
    ):
        with pytest.raises(ValueError):
            acc_models().PayerResolution(**bad)


def test_accounting_file_rules_refuse_non_qualifying_bounds():
    a = acc()
    good = a.validate_terms(accounting_file(), LIMITS, ALLOWED)
    assert (
        good.parent.attempts,
        good.parent.fixture_units,
        good.parent.fixture_units_recovery_reserve,
    ) == (4, 40, 8)
    assert (good.attempt.attempts, good.attempt.checkpoint_bytes, good.attempt.fixture_units) == (
        1,
        278528,
        16,
    )
    assert [
        (p.payer_id, p.member_account_ids, p.open_attempts_ceiling, p.fixture_units_ceiling)
        for p in good.payers
    ] == [("p_shared", ("alice", "bob"), 1, 48), ("p_solo", ("carol",), 1, 48)]
    assert (good.store_id, good.instance_id, good.registration_digest) == (
        STORE,
        INSTANCE,
        "a" * 64,
    )
    assert a.validate_terms(accounting_file(), LIMITS, ALLOWED) == good

    small = {"checkpoints_per_attempt": 4, "checkpoint_bytes": 10, "proposal_bytes": 5}
    cases = [
        # Rule 1: every number is an integer in 1..2^53-1; the ceiling keeps amounts exact in the browser.
        ("number_out_of_range", [("parent.attempts", 0)], LIMITS),
        ("number_out_of_range", [("parent.attempts", -4)], LIMITS),
        ("number_out_of_range", [("parent.attempts", 4.0)], LIMITS),
        ("number_out_of_range", [("parent.attempts", True)], LIMITS),
        ("number_out_of_range", [("parent.attempts", "4")], LIMITS),
        ("number_out_of_range", [("parent.attempts", None)], LIMITS),
        ("number_out_of_range", [("parent.attempts", float("nan"))], LIMITS),
        ("number_out_of_range", [("parent.checkpoint_bytes", 2**53)], LIMITS),
        ("number_out_of_range", [("attempt.fixture_units", 0)], LIMITS),
        ("number_out_of_range", [("payers.0.ceilings.open_attempts", 0)], LIMITS),
        ("number_out_of_range", [("payers.1.ceilings.fixture_units", 2**53)], LIMITS),
        # Rule 2, rule 3 (the worst case max(n*c, (n-1)*c+p) of the bound registration), rule 4, rule 5, rule 6.
        ("attempt_attempts_not_one", [("attempt.attempts", 2)], LIMITS),
        ("attempt_bytes_below_worst_case", [("attempt.checkpoint_bytes", 278527)], LIMITS),
        ("attempt_bytes_below_worst_case", [("attempt.checkpoint_bytes", 39)], small),
        (
            "recovery_reserve_not_below_allowance",
            [("parent.fixture_units_recovery_reserve", 40)],
            LIMITS,
        ),
        ("attempt_exceeds_parent", [("attempt.fixture_units", 33)], LIMITS),
        ("attempt_exceeds_parent", [("parent.checkpoint_bytes", 278527)], LIMITS),
        (
            "payer_ceiling_below_parent_forward_capacity",
            [("payers.1.ceilings.fixture_units", 31)],
            LIMITS,
        ),
        # Rule 7: members come from the marker's allowlist, each payer has at least one, none twice.
        ("payer_members_invalid", [("payers.0.member_account_ids", ["alice", "mallory"])], LIMITS),
        ("payer_members_invalid", [("payers.0.member_account_ids", [])], LIMITS),
        ("payer_members_invalid", [("payers.0.member_account_ids", ["alice", "alice"])], LIMITS),
        # Closed shape: no unknown or missing keys, exact profile and ids, unique well-formed payer ids.
        ("shape", [("parent.attempts", DROP)], LIMITS),
        ("shape", [("extra", 1)], LIMITS),
        ("shape", [("parent.extra", 1)], LIMITS),
        ("shape", [("payers.0.ceilings.extra", 1)], LIMITS),
        ("shape", [("profile", "evaluation-v1")], LIMITS),
        ("shape", [("store_id", "not-a-uuid")], LIMITS),
        ("shape", [("registration_digest", "A" * 64)], LIMITS),
        ("shape", [("payers.1.payer_id", "p_shared")], LIMITS),
        ("shape", [("payers.1.payer_id", "P_Solo")], LIMITS),
        ("shape", [("payers", {})], LIMITS),
    ]
    for reason, edits, limits in cases:
        with pytest.raises(a.AccountingFileInvalid) as caught:
            a.validate_terms(accounting_file(*edits), limits, ALLOWED)
        assert (caught.value.reason, isinstance(caught.value, ValueError)) == (reason, True), edits
    for not_an_object in ([], None, "{}"):
        with pytest.raises(a.AccountingFileInvalid) as caught:
            a.validate_terms(not_an_object, LIMITS, ALLOWED)
        assert caught.value.reason == "shape"

    # The same files at their exact bounds qualify.
    for edits, limits in (
        (
            [
                ("parent.checkpoint_bytes", 2**53 - 1),
                ("payers.0.ceilings.fixture_units", 2**53 - 1),
            ],
            LIMITS,
        ),
        ([("attempt.checkpoint_bytes", 40)], small),
        ([("attempt.fixture_units", 32)], LIMITS),
        ([("payers.1.ceilings.fixture_units", 32)], LIMITS),
        ([("parent.fixture_units_recovery_reserve", 1)], LIMITS),
        ([("payers", [])], LIMITS),
        # An account in two payers is not a start refusal; the claim refuses it as ambiguous (DESIGN DECISION 3).
        ([("payers.1.member_account_ids", ["carol", "alice"])], LIMITS),
    ):
        a.validate_terms(accounting_file(*edits), limits, ALLOWED)
