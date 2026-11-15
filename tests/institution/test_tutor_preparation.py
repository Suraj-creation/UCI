"""Preparation failures release durable conversation ownership before SSE starts."""

from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from deeptutor.institution import tutor
from deeptutor.institution.content import assembly
from deeptutor.institution.conversations import service as conversations
from deeptutor.institution.errors import InstitutionError
from deeptutor.services.session.protocol import ActiveTurnConflict

from .test_tutor_stream_lifecycle import stream_env  # noqa: F401


@pytest.fixture
def preparation(monkeypatch, stream_env):  # noqa: F811
    flags = SimpleNamespace(active=False, role_failure=False)
    store = stream_env.store

    def begin(*_):
        if flags.active:
            raise ActiveTurnConflict("private existing turn and conversation", turn_id="private-turn")
        store.status = "running"
        return {"id": "turn"}

    monkeypatch.setattr(store, "_get_session_sync", lambda _: {"id": "session", "deleted_at": None}, raising=False)
    monkeypatch.setattr(store, "_context_sync", lambda *_: [], raising=False)
    monkeypatch.setattr(store, "_begin_turn_sync", begin, raising=False)
    monkeypatch.setattr(tutor, "gate", lambda *_: (stream_env.prepared.route, stream_env.prepared.policy))
    monkeypatch.setattr(assembly, "assemble_turn", lambda *_args, **_kwargs: SimpleNamespace(
        node={"key": "session-node", "title": "Test session", "node_label": "session"},
        knowledge_bases=(), references=(),
    ))
    monkeypatch.setattr(conversations, "personal_memory_enabled", lambda *_: False)

    class Connection:
        def execute(self, _):
            if flags.role_failure:
                raise OSError("private database and submitted text")
            return SimpleNamespace(scalar_one=lambda: "learner")

    class Engine:
        @contextmanager
        def connect(self):
            yield Connection()

    def prepare():
        return tutor.prepare(Engine(), object(), stream_env.prepared.ctx, stream_env.prepared.ref,
                             content="private submitted text", session_id="session", node_key="session-node",
                             org_name="Test institution", email="learner@example.org")

    return stream_env, flags, prepare


def test_user_message_write_failure_terminalizes_without_leaking_database_detail(preparation):
    env, _, prepare = preparation
    env.store.fail_message = True

    with pytest.raises(InstitutionError) as failed:
        prepare()

    assert failed.value.status == 503
    assert failed.value.code == "store.unavailable"
    assert "private" not in failed.value.message
    assert env.store.status == "failed"
    assert env.store.messages == []


def test_failure_after_message_write_still_terminalizes_the_prepared_turn(preparation):
    env, flags, prepare = preparation
    flags.role_failure = True

    with pytest.raises(InstitutionError) as failed:
        prepare()

    assert failed.value.status == 503
    assert "private" not in failed.value.message
    assert env.store.status == "failed"
    assert env.store.messages == [("user", "private submitted text")]


def test_existing_active_turn_returns_safe_conflict_without_cancelling_it(preparation):
    env, flags, prepare = preparation
    flags.active = True

    with pytest.raises(InstitutionError) as conflict:
        prepare()

    assert conflict.value.status == 409
    assert conflict.value.code == "turn.active"
    assert "private" not in conflict.value.message
    assert env.store.status == "running"
    assert env.store.messages == []
