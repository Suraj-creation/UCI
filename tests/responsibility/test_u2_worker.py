"""Transient listener failures cannot give a specialist new checkpoint authority."""

from uuid import uuid4

import pytest

from deeptutor.u2_fixture.workload import fixture_snapshot
from deeptutor.workers.synthetic_u2.client import (
    Assignment,
    Client,
    StaleHolder,
    TerminalRefusal,
    Unavailable,
)
from deeptutor.workers.synthetic_u2.run import Stop, run


def test_specialist_survives_congestion_and_outage_without_resending_under_new_holder(monkeypatch):
    client = Client("w_u2-learning", b"s" * 32, 9001, sleep=lambda seconds: None)
    stop = Stop()
    old, new = tuple((str(uuid4()), str(uuid4())) for _ in range(2))
    assignment = Assignment(
        str(uuid4()),
        "learning",
        1,
        str(uuid4()),
        {"snapshot": fixture_snapshot(), "checkpoints": {}},
        old,
    )
    sessions, checkpoints = [], []
    observations = iter(
        (Unavailable("claim_unavailable"), assignment, StaleHolder("stale_incarnation"), None)
    )

    def hello():
        holder = old if not sessions else new
        client._holder = holder
        sessions.append(holder)

    def claim():
        observed = next(observations)
        if isinstance(observed, Exception):
            raise observed
        if observed is None:
            stop.set()
        return observed

    def checkpoint(item, output):
        checkpoints.append((client.holder, item.holder, item.fence))
        raise Unavailable("checkpoint_unavailable")

    monkeypatch.setattr(client, "challenge_hello", hello)
    monkeypatch.setattr(client, "claim", claim)
    monkeypatch.setattr(client, "checkpoint", checkpoint)
    assert run(client, stop=stop) == 0
    assert sessions == [old, new]
    assert checkpoints == [(old, old, assignment.fence)]


def test_worker_recovery_budget_ends_without_remote_progress(monkeypatch):
    client = Client("w_u2-access", b"s" * 32, 9001, sleep=lambda seconds: None)
    attempts = []

    def refuse():
        attempts.append(True)
        raise Unavailable("hello_unavailable")

    monkeypatch.setattr(client, "challenge_hello", refuse)
    times = iter((0, 15, 45, 61))
    assert run(client, monotonic=lambda: next(times)) == 73
    assert len(attempts) == 3


def test_replacement_at_the_end_of_an_outage_has_time_to_register(monkeypatch):
    client = Client("w_u2-access", b"s" * 32, 9001)
    stop = Stop()
    old, replacement = tuple((str(uuid4()), str(uuid4())) for _ in range(2))
    holders = iter((old, replacement))
    registrations = []
    now = 0
    claims = 0

    def register():
        client._holder = next(holders)
        registrations.append(client.holder)

    def claim():
        nonlocal claims, now
        claims += 1
        if claims == 1:
            raise Unavailable("claim_unavailable")
        if claims == 2:
            now = 59
            raise StaleHolder("stale_incarnation")
        stop.set()
        return None

    def wait():
        nonlocal now
        now += 2

    monkeypatch.setattr(client, "challenge_hello", register)
    monkeypatch.setattr(client, "claim", claim)
    monkeypatch.setattr(client, "wait", wait)
    assert run(client, stop=stop, monotonic=lambda: now) == 0
    assert registrations == [old, replacement]


def test_same_owner_retirement_is_terminal_but_new_owner_allows_hello(monkeypatch):
    client = Client("w_u2-learning", b"s" * 32, 9001)
    client._holder = (str(uuid4()), str(uuid4()))
    refusals = iter(("stale_instance", "stale_incarnation"))
    monkeypatch.setattr(
        client, "_exchange", lambda *args: (409, {"error": {"code": next(refusals)}})
    )
    with pytest.raises(TerminalRefusal, match="^stale_instance$"):
        client.claim()
    with pytest.raises(StaleHolder, match="^stale_incarnation$"):
        client.claim()
