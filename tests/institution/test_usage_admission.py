"""Institution quota admission is atomic within the supported single worker."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import threading

import pytest

from deeptutor.institution import usage
from deeptutor.institution.errors import StoreUnavailable
from deeptutor.institution.llm_routes import ActiveRoute, LlmRoute

POLICY = {
    "quotas": {
        "learner_daily_tokens": 1000,
        "org_monthly_cost": 10,
        "concurrent_turns": 1,
    }
}


class AdmissionHandoffLock:
    """Schedule another admission exactly after the first lock release."""

    def __init__(self):
        self.lock = threading.Lock()
        self.second_checked = threading.Event()
        self.entries = 0

    def __enter__(self):
        self.lock.acquire()
        self.entries += 1
        return self

    def __exit__(self, *_):
        entry = self.entries
        self.lock.release()
        if entry == 1:
            assert self.second_checked.wait(5), "the competing admission never checked its limit"
        elif entry == 2:
            self.second_checked.set()


@pytest.fixture(autouse=True)
def isolated_ledgers(monkeypatch):
    monkeypatch.setattr(usage, "_LEDGERS", {})


@pytest.fixture
def receipt_sink(monkeypatch):
    class Sink:
        failing = False

        def __init__(self):
            self.rows = []

        def execute(self, statement):
            if self.failing:
                raise OSError("test receipt sink unavailable")
            self.rows.append(statement.compile().params)

    sink = Sink()

    @contextmanager
    def transaction(_):
        yield sink

    monkeypatch.setattr(usage, "unit_of_work", transaction)
    return sink


@pytest.fixture
def active_route():
    return ActiveRoute(LlmRoute.model_validate({
        "route_id": "test-chat", "purpose": "chat", "provider": "openai",
        "model": "test-model", "region": "test-region",
        "data_classes": ["institutional_conversation"], "zero_data_retention": False,
        "credential_ref": "env:TEST_INSTITUTION_KEY",
        "price": {"currency": "USD", "input_per_mtok": 1, "output_per_mtok": 2,
                  "price_version": "test-price"},
    }), "chat", "session", "turn")


def write_receipt(active, prompt=10, completion=5, total=None):
    usage.record(object(), "tenant", active, person_id="learner", context_ref_id="context",
                 run_id="run", prompt_tokens=prompt, completion_tokens=completion, total_tokens=total)


def test_simultaneous_admission_cannot_exceed_one_available_slot():
    state = usage.ledger("tenant")
    state.lock = AdmissionHandoffLock()
    attempted = threading.Barrier(2)

    def enter():
        try:
            with usage.turn_slot("tenant", POLICY, "learner"):
                attempted.wait(timeout=5)
                return "admitted"
        except usage.QuotaExceeded:
            attempted.wait(timeout=5)
            return "refused"

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(enter) for _ in range(2)]
        outcomes = [future.result(timeout=10) for future in futures]

    assert sorted(outcomes) == ["admitted", "refused"]
    assert state.running == 0


def test_unrelated_receipt_cannot_clear_an_unrecorded_usage_pause(receipt_sink, active_route):
    receipt_sink.failing = True
    with pytest.raises(OSError):
        write_receipt(active_route)
    receipt_sink.failing = False
    write_receipt(active_route)

    assert len(receipt_sink.rows) == 1
    with pytest.raises(StoreUnavailable):
        usage.check("tenant", POLICY, "learner")


def test_zero_token_receipt_preserves_zero_usage(receipt_sink, active_route):
    write_receipt(active_route, prompt=0, completion=0, total=0)

    assert receipt_sink.rows[0]["total_tokens"] == 0
    assert sum(usage.ledger("tenant").learner_day.values()) == 0
    assert sum(usage.ledger("tenant").org_month.values()) == 0
    usage.check("tenant", POLICY, "learner")


@pytest.mark.parametrize("counts", [(-1, 5, None), (10, -1, None), (10, 5, -1)])
def test_negative_usage_cannot_reduce_counters(receipt_sink, active_route, counts):
    write_receipt(active_route)
    state = usage.ledger("tenant")
    before = dict(state.learner_day), dict(state.org_month)

    with pytest.raises(ValueError):
        write_receipt(active_route, *counts)

    assert (state.learner_day, state.org_month) == before
    assert len(receipt_sink.rows) == 1
    with pytest.raises(StoreUnavailable):
        usage.check("tenant", POLICY, "learner")
