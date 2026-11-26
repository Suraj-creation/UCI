"""OD-7 (AC-18 server part, AC-19): the turn records its own owner policy for tool composition.

The preparer accepts `config.origin_surface` only as "coworker" and overwrites any client-supplied
top-level `_origin_surface`; the executor writes `origin_surface` and the owner's learning-policy
flag into the context metadata, and a failed policy lookup counts as "has a policy".
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from deeptutor.core.stream import StreamEvent, StreamEventType
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.session.turn_runtime import TurnRuntimeManager


class _ContextBuilder:
    def __init__(self, *_args, **_kwargs) -> None:
        pass

    async def build(self, **_kwargs):
        return SimpleNamespace(
            conversation_history=[],
            conversation_summary="",
            context_text="",
            token_count=0,
            budget=0,
        )


class _CapturingEngine:
    def __init__(self) -> None:
        self.metadata: list[dict] = []

    async def execute(self, context):
        self.metadata.append(dict(context.metadata))
        yield StreamEvent(type=StreamEventType.CONTENT, source="chat", content="ok")
        yield StreamEvent(type=StreamEventType.DONE, source="chat")


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    from deeptutor.services.path_service import PathService

    monkeypatch.setattr(PathService, "_instance", PathService(workspace_root=tmp_path / "data"))
    root = tmp_path / "workspace"
    root.mkdir()
    monkeypatch.setenv("DEEPTUTOR_WORKSPACE_ROOT", str(root))
    monkeypatch.delenv("DEEPTUTOR_WORKSPACE_ALLOWED_ROOTS", raising=False)
    monkeypatch.setattr("deeptutor.services.llm.config.get_llm_config", lambda: SimpleNamespace())
    monkeypatch.setattr(
        "deeptutor.services.session.context_builder.ContextBuilder", _ContextBuilder
    )


_COUNTER = iter(range(10_000))


async def _turn(tmp_path, *, config=None, bound=True, **extra) -> dict:
    from deeptutor.multi_user.context import (
        local_admin_user,
        reset_current_user,
        set_current_user,
    )

    token = set_current_user(local_admin_user()) if bound else None
    try:
        return await _run_turn(tmp_path, config, extra)
    finally:
        if token is not None:
            reset_current_user(token)


async def _run_turn(tmp_path, config, extra) -> dict:
    store = SQLiteSessionStore(tmp_path / f"turns-{next(_COUNTER)}.db")
    engine = _CapturingEngine()
    runtime = TurnRuntimeManager(store, turn_engine=engine)
    payload = {
        "content": "remind me daily at 8",
        "capability": "chat",
        "tools": [],
        "knowledge_bases": [],
        "attachments": [],
        "language": "en",
        "config": config if config is not None else {},
        **extra,
    }
    _session, turn = await runtime.start_turn(payload)
    await asyncio.wait_for(runtime._executions[turn["id"]].task, timeout=10)
    assert len(engine.metadata) == 1
    return engine.metadata[0]


@pytest.mark.asyncio
async def test_a_coworker_send_records_its_surface_and_an_adult_owner(tmp_path) -> None:
    metadata = await _turn(tmp_path, config={"origin_surface": "coworker"})
    assert metadata["origin_surface"] == "coworker"
    assert metadata["learning_policy"] is False

    from deeptutor.agents._shared.tool_composition import OwnerToolPolicy

    policy = OwnerToolPolicy.from_metadata(metadata)
    assert policy.cron_allowed is False  # AC-18: no `cron` after a Coworker send


@pytest.mark.asyncio
@pytest.mark.parametrize("claimed", ["web", "Coworker", "", None, 1, ["coworker"]])
async def test_any_other_origin_surface_is_ignored(tmp_path, claimed) -> None:
    metadata = await _turn(tmp_path, config={"origin_surface": claimed})
    assert metadata["origin_surface"] == ""
    from deeptutor.agents._shared.tool_composition import OwnerToolPolicy

    assert OwnerToolPolicy.from_metadata(metadata).cron_allowed is True  # an ordinary adult turn


@pytest.mark.asyncio
async def test_a_client_cannot_set_the_recorded_surface_through_the_payload(tmp_path) -> None:
    # The recorded field only narrows (it can only remove `cron`), but it is still the server's
    # record: the request contract rejects a top-level key from the client.
    with pytest.raises(Exception, match="_origin_surface"):
        await _turn(tmp_path, _origin_surface="coworker")


@pytest.mark.asyncio
async def test_a_learning_policy_owner_is_recorded(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "deeptutor.multi_user.learning_access.current_learning_policy",
        lambda: {"age_band": "9-12", "allowed_capabilities": ["chat"]},
    )
    metadata = await _turn(tmp_path, config={"origin_surface": "coworker"})
    assert metadata["learning_policy"] is True
    from deeptutor.agents._shared.tool_composition import OwnerToolPolicy

    assert OwnerToolPolicy.from_metadata(metadata).cron_allowed is False


@pytest.mark.asyncio
async def test_a_turn_with_no_bound_user_is_recorded_as_having_a_policy(tmp_path) -> None:
    """FIRST_SLICE F20: an unbound turn must not read as the local admin (fail open)."""
    metadata = await _turn(tmp_path, config={}, bound=False)
    assert metadata["learning_policy"] is True
    from deeptutor.agents._shared.tool_composition import OwnerToolPolicy

    assert OwnerToolPolicy.from_metadata(metadata).cron_allowed is False


def test_a_failed_policy_lookup_counts_as_having_a_policy(monkeypatch: pytest.MonkeyPatch) -> None:
    from deeptutor.multi_user.context import (
        local_admin_user,
        reset_current_user,
        set_current_user,
    )
    from deeptutor.services.session.turns.executor import _owner_has_learning_policy

    assert _owner_has_learning_policy() is True  # no user bound
    token = set_current_user(local_admin_user())
    try:
        assert _owner_has_learning_policy() is False
    finally:
        reset_current_user(token)

    def broken():
        raise OSError("grant store unreadable")

    monkeypatch.setattr("deeptutor.multi_user.learning_access.current_learning_policy", broken)
    token = set_current_user(local_admin_user())
    try:
        assert _owner_has_learning_policy() is True
    finally:
        reset_current_user(token)
