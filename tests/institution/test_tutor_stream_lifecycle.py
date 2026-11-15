"""Cancellation and provider failures cannot strand turns or erase billable usage."""

from contextlib import contextmanager
from dataclasses import replace
from types import SimpleNamespace

import pytest

from deeptutor.institution import tutor, usage
from deeptutor.institution.context import ContextRef, PersonPrincipal, TenantContext
from deeptutor.institution.conversations import store as conversation_store
from deeptutor.institution.errors import InstitutionError, StoreUnavailable
from deeptutor.institution.llm_routes import LlmRoute


@pytest.fixture
def stream_env(monkeypatch):
    monkeypatch.setattr(usage, "_LEDGERS", {})

    class Store:
        _AUTO = object()
        status = "running"
        fail_message = False

        def __init__(self):
            self.messages = []

        def _transition_sync(self, _, status, *args):
            self.status = status
            return True

        def _add_message_sync(self, _, role, content, *args):
            if self.fail_message:
                raise OSError("private storage detail")
            self.messages.append((role, content))
            return 42

        def _append_sync(self, *args):
            return []

        def _link_sync(self, *args):
            return True

    class Sink:
        failing = False

        def __init__(self):
            self.rows = []

        def execute(self, statement):
            if self.failing:
                raise OSError("private sink detail")
            self.rows.append(statement.compile().params)

    sink, store = Sink(), Store()

    @contextmanager
    def transaction(_):
        yield sink

    monkeypatch.setattr(usage, "unit_of_work", transaction)
    monkeypatch.setattr(conversation_store, "store_for", lambda *_: store)
    route = LlmRoute.model_validate({
        "route_id": "test-chat", "purpose": "chat", "provider": "openai",
        "model": "test-model", "region": "test-region", "max_output_tokens": 8,
        "data_classes": ["institutional_conversation"], "zero_data_retention": False,
        "credential_ref": "env:TEST_INSTITUTION_KEY",
        "price": {"currency": "USD", "input_per_mtok": 1, "output_per_mtok": 2,
                  "price_version": "test-price"},
    })
    policy = {"quotas": {"learner_daily_tokens": 1000, "org_monthly_cost": 10,
                          "concurrent_turns": 1}}
    prepared = tutor.PreparedTurn(
        TenantContext("tenant", PersonPrincipal("learner", "auth-session")),
        ContextRef("context", "tenant", "learner", "institutional", "membership", "run"),
        route, policy, "session", "turn",
        [{"role": "system", "content": "Study."}, {"role": "user", "content": "Explain."}], True,
    )
    env = SimpleNamespace(prepared=prepared, sink=sink, store=store, calls=0, closed=False)

    def install(*, failure=None):
        def provider_stream(_):
            try:
                yield "Partial answer"
                if failure:
                    raise failure
                yield tutor.StreamResult("Partial answer", 12, 3)
            finally:
                env.closed = True

        def factory(_):
            env.calls += 1
            return SimpleNamespace(stream=provider_stream)

        monkeypatch.setattr(tutor, "CLIENT_FACTORY", [factory])

    env.install = install
    install()
    return env


def test_close_after_session_terminalizes_without_starting_or_charging_provider(stream_env):
    stream = tutor.stream(object(), stream_env.prepared)
    assert next(stream).startswith("event: session")
    stream.close()

    assert stream_env.store.status == "cancelled"
    assert stream_env.calls == 0
    assert stream_env.sink.rows == []
    assert usage.ledger("tenant").running == 0


def test_close_after_delta_closes_provider_and_conservatively_records_usage(stream_env):
    stream = tutor.stream(object(), stream_env.prepared)
    next(stream)
    assert next(stream).startswith("event: delta")
    stream.close()

    assert stream_env.closed
    assert stream_env.store.status == "cancelled"
    assert usage.ledger("tenant").running == 0
    assert len(stream_env.sink.rows) == 1
    receipt = stream_env.sink.rows[0]
    assert receipt["prompt_tokens"] >= 14
    assert receipt["completion_tokens"] == 8
    assert receipt["route_id"] == "test-chat"
    assert receipt["price_version"] == "test-price"
    assert stream_env.store.messages == []


def test_partial_provider_error_is_sanitized_and_cannot_bypass_daily_quota(stream_env):
    stream_env.install(failure=InstitutionError("private provider credential", code="llm.failed"))
    stream_env.prepared.policy["quotas"]["learner_daily_tokens"] = 20
    response = "".join(tutor.stream(object(), stream_env.prepared))

    assert "event: error" in response
    assert "private provider credential" not in response
    assert stream_env.store.status == "failed"
    assert stream_env.closed
    assert len(stream_env.sink.rows) == 1
    retry = "".join(tutor.stream(object(), replace(stream_env.prepared, turn_id="retry-turn")))
    assert "quota.exceeded" in retry
    assert stream_env.calls == 1
    assert usage.ledger("tenant").running == 0


def test_success_records_exact_receipt_once_even_when_stream_is_closed(stream_env):
    stream = tutor.stream(object(), stream_env.prepared)
    response = "".join(stream)
    stream.close()

    assert "event: done" in response
    assert stream_env.store.status == "completed"
    assert stream_env.store.messages == [("assistant", "Partial answer")]
    assert len(stream_env.sink.rows) == 1
    assert stream_env.sink.rows[0]["prompt_tokens"] == 12
    assert stream_env.sink.rows[0]["completion_tokens"] == 3
    assert sum(usage.ledger("tenant").learner_day.values()) == 15


def test_message_failure_after_usage_receipt_does_not_charge_another_estimate(stream_env):
    stream_env.store.fail_message = True
    response = "".join(tutor.stream(object(), stream_env.prepared))

    assert "event: error" in response and "private storage detail" not in response
    assert stream_env.store.status == "failed"
    assert len(stream_env.sink.rows) == 1
    assert sum(usage.ledger("tenant").learner_day.values()) == 15


def test_failed_usage_write_pauses_calls_without_a_second_charge(stream_env):
    stream_env.sink.failing = True
    response = "".join(tutor.stream(object(), stream_env.prepared))

    assert "event: error" in response and "private sink detail" not in response
    assert stream_env.store.status == "failed"
    assert sum(usage.ledger("tenant").learner_day.values()) == 15
    with pytest.raises(StoreUnavailable):
        usage.check("tenant", stream_env.prepared.policy, "learner")
