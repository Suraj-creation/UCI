"""Guarded submissions fence stale context writes as well as model execution."""

from __future__ import annotations

import asyncio
import threading
from types import SimpleNamespace

import pytest
import pytest_asyncio

from deeptutor.app.service import TurnApplicationService
from deeptutor.core.stream import StreamEvent, StreamEventType
from deeptutor.runtime.coordination import MemoryCoordinator
from deeptutor.services.session.protocol import ActiveTurnConflict
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.session.turn_runtime import TurnRuntimeManager
from deeptutor.services.task_board import CreateCard, TaskBoardStore


class _ContextBuilder:
    def __init__(self, *_args, **_kwargs):
        pass

    async def build(self, **_kwargs):
        return SimpleNamespace(
            conversation_history=[],
            conversation_summary="",
            context_text="",
            token_count=0,
            budget=0,
        )


class _Engine:
    def __init__(self):
        self.inputs = []

    async def execute(self, context):
        self.inputs.append(context.user_message)
        yield StreamEvent(type=StreamEventType.CONTENT, source="chat", content="Current answer.")
        yield StreamEvent(type=StreamEventType.DONE, source="chat")


class _TrackingCoordinator(MemoryCoordinator):
    def __init__(self):
        super().__init__(lease_ttl_seconds=30)
        self.acquired = []

    async def acquire_turn(self, turn_id, session_id, owner_id):
        lease = await super().acquire_turn(turn_id, session_id, owner_id)
        if lease is not None:
            self.acquired.append(lease)
        return lease


@pytest_asyncio.fixture
async def applications(tmp_path, monkeypatch):
    """Use production stores/coordinator/runtime with only provider work stubbed."""
    from deeptutor.multi_user import paths
    from deeptutor.services.path_service import PathService
    from deeptutor.services.session.turns.title_service import SessionTitleService

    monkeypatch.setenv("DEEPTUTOR_HOME", str(tmp_path))
    monkeypatch.setenv("DEEPTUTOR_WORKSPACE_ROOT", str(tmp_path / "workspace"))
    monkeypatch.delenv("DEEPTUTOR_WORKSPACE_ALLOWED_ROOTS", raising=False)
    (tmp_path / "workspace").mkdir()
    monkeypatch.setattr(PathService, "_instance", PathService(workspace_root=tmp_path / "data"))
    monkeypatch.setattr(paths, "ADMIN_WORKSPACE_ROOT", tmp_path / "data")
    monkeypatch.setattr(paths, "SYSTEM_ROOT", tmp_path / "data" / "system")
    monkeypatch.setattr(paths, "USERS_ROOT", tmp_path / "data" / "users")
    monkeypatch.setattr("deeptutor.services.llm.config.get_llm_config", lambda: SimpleNamespace())
    monkeypatch.setattr(
        "deeptutor.services.session.context_builder.ContextBuilder", _ContextBuilder
    )
    monkeypatch.setattr(
        "deeptutor.services.config.runtime_settings.load_system_settings", lambda: {}
    )
    monkeypatch.setattr(
        "deeptutor.services.config.runtime_settings.lesson_flags",
        lambda: {
            "explorations": True,
            "reader": False,
            "generation": False,
            "selection_actions": False,
        },
    )

    async def noop(*_args, **_kwargs):
        pass

    monkeypatch.setattr(SessionTitleService, "_maybe_generate_session_title", noop)
    monkeypatch.setattr(
        "deeptutor.services.memory.get_memory_store", lambda: SimpleNamespace(emit=noop)
    )
    tasks = TaskBoardStore(tmp_path / "tasks.sqlite3")
    monkeypatch.setattr(
        "deeptutor.services.task_board.get_task_board_store", lambda **_kwargs: tasks
    )
    coordinator = _TrackingCoordinator()
    engine = _Engine()
    store_a = SQLiteSessionStore(tmp_path / "turns.sqlite3")
    store_c = SQLiteSessionStore(tmp_path / "turns.sqlite3")
    runtimes = [
        TurnRuntimeManager(store, coordinator=coordinator, owner_id=worker, turn_engine=engine)
        for store, worker in ((store_a, "worker-a"), (store_c, "worker-c"))
    ]
    services = [
        TurnApplicationService(
            SimpleNamespace(get=lambda selected=store: selected),
            SimpleNamespace(get=lambda _store, selected=runtime: selected),
            coordinator,
        )
        for store, runtime in zip((store_a, store_c), runtimes, strict=True)
    ]
    try:
        yield SimpleNamespace(
            a=services[0],
            c=services[1],
            store=store_c,
            coordinator=coordinator,
            runtimes=runtimes,
            engine=engine,
            tasks=tasks,
        )
    finally:
        for runtime in runtimes:
            await runtime.close()
        await coordinator.close()


def _payload(submission_id, *, session_id=None, epoch=1, **overrides):
    return {
        "content": f"Question {submission_id}",
        "client_submission_id": submission_id,
        "explanation_intent": {
            "experience_id": "experience",
            "intent_id": submission_id,
            "epoch": epoch,
        },
        "capability": "chat",
        "session_id": session_id,
        "tools": [],
        "knowledge_bases": [],
        "attachments": [],
        "language": "en",
        "config": {},
        **overrides,
    }


async def _finish(app, turn):
    async def collect():
        return [event async for event in app.subscribe_turn(turn["id"])]

    events = await asyncio.wait_for(collect(), timeout=5)
    assert any(event["type"] == "done" for event in events)


@pytest.mark.asyncio
async def test_retired_preflight_cannot_overwrite_current_anchor_preferences_or_tasks(
    applications, monkeypatch
):
    """S-ADMIT: A resumes with a stale patch only after C has finished."""
    env = applications
    parent = await env.store.create_session()
    source_id = await env.store.add_message(
        parent["id"], "assistant", "An obsolete passage. A current passage.", capability="chat"
    )
    old_task = env.tasks.create(CreateCard(title="Obsolete task")).cards[-1].id
    current_task = next(
        card.id
        for card in env.tasks.create(CreateCard(title="Current task")).cards
        if card.title == "Current task"
    )
    paused, release = asyncio.Event(), asyncio.Event()
    acquire = env.coordinator.acquire_turn

    async def pause_old_preflight(turn_id, session_id, owner_id):
        if owner_id == "worker-a":
            paused.set()
            await release.wait()
        return await acquire(turn_id, session_id, owner_id)

    monkeypatch.setattr(env.coordinator, "acquire_turn", pause_old_preflight)
    old = asyncio.create_task(
        env.a.start_turn(
            _payload(
                "A",
                language="en",
                config={"linked_task_ids": [old_task]},
                selection_tutor_context={
                    "parent_session_id": parent["id"],
                    "source_message_id": source_id,
                    "selected_text": "An obsolete passage.",
                },
            )
        )
    )
    try:
        await asyncio.wait_for(paused.wait(), timeout=5)
        assert env.tasks.read().session_links == [], "preflight must not link obsolete tasks"
        retired = await env.c.settle_submission("A", "retire-A")
        assert retired["disposition"] == "fenced_unadmitted"
        sid = retired["session_id"]
        _, current = await env.c.start_turn(
            _payload(
                "C",
                session_id=sid,
                epoch=3,
                language="de",
                history_references=[parent["id"]],
                config={"linked_task_ids": [current_task]},
                selection_tutor_context={
                    "parent_session_id": parent["id"],
                    "source_message_id": source_id,
                    "selected_text": "A current passage.",
                },
            )
        )

        async def collect_current():
            return [event async for event in env.c.subscribe_turn(current["id"])]

        events = await asyncio.wait_for(collect_current(), timeout=5)
        assert any(
            event["type"] == "session" and event["metadata"].get("client_submission_id") == "C"
            for event in events
        )
        before = (await env.store.get_session(sid))["preferences"]
        assert before["language"] == "de"
        assert before["history_references"] == [parent["id"]]
        assert before["exploration_anchor"]["quote"] == "A current passage."
        assert before["workspace_dependencies"]["history_references"] == [parent["id"]]
        links = [link for link in env.tasks.read().session_links if link.session_id == sid]
        assert len(links) == 1 and links[0].task_ids == [current_task]
        assert (await env.store.get_turn(current["id"]))["status"] == "completed"
        release.set()
        with pytest.raises(RuntimeError):
            await old
        assert (await env.store.get_session(sid))["preferences"] == before
        links = [link for link in env.tasks.read().session_links if link.session_id == sid]
        assert len(links) == 1 and links[0].task_ids == [current_task]
        assert len(env.engine.inputs) == 1
        assert all(
            [
                await env.coordinator.get_lease(lease.turn_id) is None
                for lease in env.coordinator.acquired
            ]
        )
    finally:
        release.set()
        await asyncio.gather(old, return_exceptions=True)


@pytest.mark.asyncio
async def test_rowless_old_lease_is_fenced_but_new_input_gets_named_busy_until_released(
    applications, monkeypatch
):
    env = applications
    paused, release = asyncio.Event(), asyncio.Event()
    acquire = env.coordinator.acquire_turn

    async def pause_with_lease(turn_id, session_id, owner_id):
        lease = await acquire(turn_id, session_id, owner_id)
        if owner_id == "worker-a" and lease is not None:
            paused.set()
            await release.wait()
        return lease

    monkeypatch.setattr(env.coordinator, "acquire_turn", pause_with_lease)
    old = asyncio.create_task(env.a.start_turn(_payload("A")))
    try:
        await asyncio.wait_for(paused.wait(), timeout=5)
        retired = await env.c.settle_submission("A", "retire-A")
        assert retired["disposition"] == "fenced_unadmitted"
        assert retired.get("turn_id") is None
        assert await env.coordinator.get_lease(env.coordinator.acquired[0].turn_id) is not None
        latest = _payload("C", session_id=retired["session_id"], epoch=3)
        with pytest.raises(ActiveTurnConflict):
            await env.c.start_turn(latest)
        release.set()
        with pytest.raises(RuntimeError):
            await old
        _, current = await env.c.start_turn(latest)
        await _finish(env.c, current)
        assert len(env.engine.inputs) == 1
        assert all(
            [
                await env.coordinator.get_lease(lease.turn_id) is None
                for lease in env.coordinator.acquired
            ]
        )
    finally:
        release.set()
        await asyncio.gather(old, return_exceptions=True)


@pytest.mark.asyncio
async def test_unknown_start_is_fenced_and_current_input_materializes_same_session(applications):
    env = applications
    retired = await env.c.settle_submission("never-arrived", "retire-unknown")
    assert retired["disposition"] == "fenced_unadmitted"
    assert await env.c.settle_submission("never-arrived", "retire-unknown") == retired
    with pytest.raises(RuntimeError):
        await env.a.start_turn(_payload("never-arrived"))
    session, turn = await env.c.start_turn(_payload("C", session_id=retired["session_id"]))
    await _finish(env.c, turn)
    assert session["id"] == retired["session_id"]
    assert len(await env.store.list_sessions()) == 1
    assert len(env.engine.inputs) == 1


@pytest.mark.asyncio
async def test_natural_completion_settles_even_when_cancel_is_rejected(applications):
    env = applications
    session, turn = await env.a.start_turn(_payload("completed"))
    await _finish(env.a, turn)
    assert await env.a.cancel_turn(turn["id"]) is False
    retired = await env.c.settle_submission("completed", "retire-completed", session["id"])
    assert retired == {"disposition": "settled", "session_id": session["id"], "turn_id": turn["id"]}


@pytest.mark.asyncio
async def test_terminal_row_with_live_lease_is_waiting_until_teardown(applications):
    env = applications
    sid = await env.store.reserve_submission("title-tail", "digest")
    lease = await env.coordinator.acquire_turn("title-tail-turn", sid, "worker-a")
    turn = await env.store.begin_turn(
        sid,
        turn_id=lease.turn_id,
        owner_id=lease.owner_id,
        fencing_token=lease.fencing_token,
        submission_id="title-tail",
    )
    await env.store.transition_turn(
        turn["id"], "completed", expected_status="running", fencing_token=lease.fencing_token
    )
    receipt = await env.c.settle_submission("title-tail", "retire-tail", sid)
    assert receipt["disposition"] == "waiting"
    await env.coordinator.release_turn(lease)
    receipt = await env.c.settle_submission("title-tail", "retire-tail", sid)
    assert receipt["disposition"] == "settled"


@pytest.mark.asyncio
@pytest.mark.parametrize("retired", [False, True])
async def test_real_done_title_tail_holds_lease_until_cross_worker_narration_handoff(
    applications,
    monkeypatch,
    retired,
):
    """DONE is durable before title teardown; only fresh fenced admission may follow."""
    import hashlib

    from deeptutor.capabilities.lesson.units import unit_hash
    from deeptutor.services.config import provider_runtime, runtime_settings
    from deeptutor.services.llm.factory import CompletionReceipt
    from deeptutor.services.session.turns import narration
    from deeptutor.services.session.turns.title_service import SessionTitleService

    env = applications
    flags = dict.fromkeys(
        ("explorations", "reader", "generation", "selection_actions", "explainer", "quiet"),
        True,
    )
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: flags)
    monkeypatch.setattr(
        provider_runtime,
        "resolve_tts_runtime_config",
        lambda: SimpleNamespace(max_input_chars=3000),
    )
    monkeypatch.setattr(
        narration,
        "resolve_narration_model",
        lambda *_: ({"profile_id": "fake", "model_id": "fake"}, None),
    )
    title_entered, release_title = asyncio.Event(), asyncio.Event()
    calls = []

    async def title_tail(*_args, **_kwargs):
        title_entered.set()
        await release_title.wait()

    async def complete(**kwargs):
        calls.append(kwargs)
        return CompletionReceipt(
            content="The current answer is explained completely.", finish_reason="stop", usage={}
        )

    monkeypatch.setattr(SessionTitleService, "_maybe_generate_session_title", title_tail)
    for runtime in env.runtimes:
        runtime.narration_completion = complete
    try:
        session, root = await env.a.start_turn(
            _payload("title-root", lesson_start=True, learning_mode="quiet")
        )
        await asyncio.wait_for(title_entered.wait(), 5)
        root_task = env.runtimes[0]._executions[root["id"]].task
        events = env.c.subscribe_turn(root["id"])
        try:
            async for event in events:
                if event["type"] == "done":
                    assert event["metadata"]["status"] == "completed"
                    break
        finally:
            await events.aclose()
        assert (await env.store.get_turn(root["id"]))["status"] == "completed"
        assert await env.coordinator.get_lease(root["id"]) is not None
        assert not root_task.done()
        rows = await env.store.get_messages(session["id"])
        question, source = rows
        units = source["metadata"]["lesson_units"]
        assert units["status"] == "ok"
        unit = units["units"][0]
        await env.store.compare_and_swap_learning_experience(
            session["id"],
            0,
            {
                "v": 1,
                "mode": "quiet",
                "experience_id": "experience",
                "batch": None,
                "return_unit": None,
                "units": [],
            },
        )
        payload = {
            "content": "",
            "session_id": session["id"],
            "client_submission_id": "title-derived",
            "persist_user_message": False,
            "explanation_request": {
                "v": 1,
                "source_message_id": source["id"],
                "source_revision": hashlib.sha256(source["content"].encode()).hexdigest(),
                "unit_id": unit["id"],
                "unit_hash": unit_hash(source["content"][unit["start"] : unit["end"]]),
                "branch_leaf_message_id": source["id"],
                "question_message_id": question["id"],
                "language": "en",
                "prompt_version": "narration-v1",
                "delivery_role": "full",
            },
        }
        with pytest.raises(ActiveTurnConflict):
            await env.c.start_turn(payload)
        assert calls == []
        assert await env.store.submission_turn("title-derived") is None
        assert await env.coordinator.get_lease(root["id"]) is not None
        if retired:
            receipt = await env.c.settle_submission(
                "title-derived", "retire-title-derived", session["id"]
            )
            assert receipt["disposition"] == "fenced_unadmitted"
            assert await env.coordinator.get_lease(root["id"]) is not None
        release_title.set()
        await asyncio.wait_for(root_task, 5)
        assert await env.coordinator.get_lease(root["id"]) is None
        if retired:
            _, newer = await env.c.start_turn(
                _payload("newer-input", session_id=session["id"], epoch=3)
            )
            await _finish(env.c, newer)
            with pytest.raises(RuntimeError):
                await env.a.start_turn(payload)
            assert calls == []
            assert len(env.engine.inputs) == 2
        else:
            _, derived = await env.c.start_turn(payload)
            derived_events = [
                event
                async for event in env.c.subscribe_turn(
                    derived["id"],
                    execution_kind="explanation_narration",
                )
            ]
            assert derived_events[-1]["metadata"]["status"] == "completed"
            assert len(calls) == 1
            assert await env.store.get_messages(session["id"]) == rows
    finally:
        release_title.set()


@pytest.mark.asyncio
async def test_uncertain_retry_replays_without_reapplying_preferences_or_task_links(applications):
    env = applications
    payload = _payload("lost-ack")
    session, turn = await env.a.start_turn(payload)
    await _finish(env.a, turn)
    await env.store.update_session_preferences(session["id"], {"language": "de"})
    replay_session, replay_turn = await env.c.start_turn(payload)
    assert replay_session["id"] == session["id"] and replay_turn["id"] == turn["id"]
    assert (await env.store.get_session(session["id"]))["preferences"]["language"] == "de"
    assert len(env.engine.inputs) == 1
    rows = await env.store.get_messages(session["id"])
    assert [row["role"] for row in rows] == ["user", "assistant"]


@pytest.mark.asyncio
async def test_atomic_admission_replay_keeps_newer_context_and_releases_startup_lease(
    applications, monkeypatch
):
    """A stale preliminary receipt lookup still reaches a side-effect-free replay."""
    from deeptutor.services.task_board import LinkTasks

    env = applications
    task_id = env.tasks.create(CreateCard(title="Original task")).cards[0].id
    payload = _payload("replay-race", config={"linked_task_ids": [task_id]})
    session, turn = await env.a.start_turn(payload)
    await _finish(env.a, turn)
    await env.store.update_session_preferences(session["id"], {"language": "de"})
    env.tasks.link_tasks(session["id"], LinkTasks(task_ids=[]))
    before = (await env.store.get_session(session["id"]))["preferences"]

    async def stale_receipt(_submission_id):
        return None

    monkeypatch.setattr(env.runtimes[0].store, "submission_turn", stale_receipt)
    _, replay = await env.a.start_turn(payload)
    assert replay["id"] == turn["id"]
    assert (await env.store.get_session(session["id"]))["preferences"] == before
    assert all(not link.task_ids for link in env.tasks.read().session_links)
    assert len(env.engine.inputs) == 1
    assert len(env.coordinator.acquired) == 2
    assert all(
        [
            await env.coordinator.get_lease(lease.turn_id) is None
            for lease in env.coordinator.acquired
        ]
    )


@pytest.mark.asyncio
async def test_guarded_store_support_is_required_before_reserving_or_mutating(
    applications, monkeypatch
):
    env = applications
    monkeypatch.setattr(env.runtimes[0].store, "begin_explainer_turn", None, raising=False)
    with pytest.raises(NotImplementedError):
        await env.a.start_turn(_payload("unsupported"))
    assert await env.store.list_sessions() == []
    assert env.engine.inputs == []


@pytest.mark.asyncio
@pytest.mark.parametrize("entry", ["application", "runtime"])
async def test_guarded_input_requires_coordinator_ownership(applications, entry):
    env = applications
    env.runtimes[0].coordinator = None
    session = await env.store.create_session() if entry == "runtime" else None
    before = await env.store.list_sessions()
    start = env.a.start_turn if entry == "application" else env.runtimes[0].start_turn
    with pytest.raises(NotImplementedError, match="ownership"):
        await start(_payload("uncoordinated", session_id=session["id"] if session else None))
    assert await env.store.list_sessions() == before
    assert env.coordinator.acquired == []
    assert env.tasks.read().session_links == []
    assert env.engine.inputs == []


@pytest.mark.asyncio
async def test_cancelled_admitted_link_finishes_before_owner_release(applications, monkeypatch):
    """A cancelled request cannot leave a task-link thread writing after C."""
    env = applications
    old_task = env.tasks.create(CreateCard(title="Old task")).cards[0].id
    current_task = next(
        card.id
        for card in env.tasks.create(CreateCard(title="New task")).cards
        if card.title == "New task"
    )
    started, release = asyncio.Event(), threading.Event()
    loop = asyncio.get_running_loop()
    link_tasks = env.tasks.link_tasks

    def pause_old_link(session_id, links):
        if links.task_ids == [old_task]:
            loop.call_soon_threadsafe(started.set)
            if not release.wait(timeout=5):
                raise TimeoutError("test did not release old link")
        return link_tasks(session_id, links)

    monkeypatch.setattr(env.tasks, "link_tasks", pause_old_link)
    old = asyncio.create_task(
        env.a.start_turn(_payload("A", config={"linked_task_ids": [old_task]}))
    )
    retiring = None
    try:
        await asyncio.wait_for(started.wait(), timeout=5)
        lease = env.coordinator.acquired[0]
        old.cancel()
        await asyncio.sleep(0)
        assert not old.done(), "ownership must wait for the already-started durable effect"
        assert await env.coordinator.get_lease(lease.turn_id) is not None
        retiring = asyncio.create_task(env.c.settle_submission("A", "retire-A"))
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(asyncio.shield(retiring), timeout=0.1)
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await old
        retired = await asyncio.wait_for(retiring, timeout=5)
        assert retired["disposition"] in {"waiting", "settled"}
        assert await env.coordinator.get_lease(lease.turn_id) is None
        assert (await env.store.get_turn(lease.turn_id))["status"] == "failed"
        latest = _payload(
            "C", session_id=retired["session_id"], config={"linked_task_ids": [current_task]}
        )
        _, current = await env.c.start_turn(latest)
        await _finish(env.c, current)
        links = [
            link
            for link in env.tasks.read().session_links
            if link.session_id == retired["session_id"]
        ]
        assert len(links) == 1 and links[0].task_ids == [current_task]
        assert len(env.engine.inputs) == 1
    finally:
        release.set()
        await asyncio.gather(old, return_exceptions=True)
        if retiring is not None:
            await asyncio.gather(retiring, return_exceptions=True)


@pytest.mark.asyncio
async def test_guarded_update_rejection_after_begin_releases_lease(applications, monkeypatch):
    env = applications
    checks = 0

    def reject_after_initial_check():
        nonlocal checks
        checks += 1
        return checks > 1

    monkeypatch.setattr(
        env.runtimes[0], "_turns_blocked_for_update_locked", reject_after_initial_check
    )
    with pytest.raises(RuntimeError, match="preparing an update"):
        await env.a.start_turn(_payload("update-race"))
    assert len(env.coordinator.acquired) == 1
    lease = env.coordinator.acquired[0]
    assert await env.coordinator.get_lease(lease.turn_id) is None
    assert (await env.store.get_turn(lease.turn_id))["status"] == "failed"
    assert env.engine.inputs == []


@pytest.mark.asyncio
async def test_retirement_cancels_live_owner_and_waits_for_terminal_teardown(applications):
    env = applications
    started = asyncio.Event()

    class WaitingEngine:
        async def execute(self, _context):
            yield StreamEvent(type=StreamEventType.CONTENT, source="chat", content="Partial answer")
            started.set()
            await asyncio.Event().wait()

    env.runtimes[0].turn_engine = WaitingEngine()
    session, turn = await env.a.start_turn(_payload("active"))
    await asyncio.wait_for(started.wait(), timeout=5)
    receipt = await env.c.settle_submission("active", "retire-active", session["id"])
    deadline = asyncio.get_running_loop().time() + 3
    while receipt["disposition"] == "waiting" and asyncio.get_running_loop().time() < deadline:
        await asyncio.sleep(0.02)
        receipt = await env.c.settle_submission("active", "retire-active", session["id"])
    assert receipt["disposition"] == "settled"
    assert (await env.store.get_turn(turn["id"]))["status"] == "cancelled"
    assert await env.coordinator.get_lease(turn["id"]) is None


@pytest.mark.asyncio
async def test_guarded_startup_renews_lease_while_admitted_link_is_in_flight(
    applications, monkeypatch
):
    """Advance coordinator time by hand; wait on renewal events, not sleeps."""
    from deeptutor.runtime.coordination import memory

    env = applications
    now = [100.0]
    monkeypatch.setattr(memory, "time", SimpleNamespace(time=lambda: now[0]))
    env.coordinator.lease_ttl_seconds = 0.9
    task_id = env.tasks.create(CreateCard(title="Linked task")).cards[0].id
    linking, renewing, renewed = asyncio.Event(), asyncio.Event(), asyncio.Event()
    release_link = threading.Event()
    release_renewal = asyncio.Event()
    loop = asyncio.get_running_loop()
    link_tasks, renew_turn = env.tasks.link_tasks, env.coordinator.renew_turn
    first_renewal = True

    def hold_link(session_id, links):
        loop.call_soon_threadsafe(linking.set)
        if not release_link.wait(timeout=5):
            raise TimeoutError("test did not release link")
        return link_tasks(session_id, links)

    async def observe_renewal(lease):
        nonlocal first_renewal
        # The synchronous ownership check before links is allowed through;
        # gate the later maintenance renewal while the link is held.
        if linking.is_set() and first_renewal:
            first_renewal = False
            renewing.set()
            await release_renewal.wait()
            result = await renew_turn(lease)
            renewed.set()
            return result
        return await renew_turn(lease)

    monkeypatch.setattr(env.tasks, "link_tasks", hold_link)
    monkeypatch.setattr(env.coordinator, "renew_turn", observe_renewal)
    starting = asyncio.create_task(
        env.a.start_turn(_payload("long-start", config={"linked_task_ids": [task_id]}))
    )
    try:
        await asyncio.wait_for(linking.wait(), timeout=5)
        original_lease = env.coordinator.acquired[0]
        await asyncio.wait_for(renewing.wait(), timeout=2)
        now[0] = 100.6
        release_renewal.set()
        await asyncio.wait_for(renewed.wait(), timeout=2)
        now[0] = 101.0  # The original lease expired at 100.9.
        assert await env.coordinator.get_lease(original_lease.turn_id) is not None
        release_link.set()
        _, turn = await asyncio.wait_for(starting, timeout=5)
        await _finish(env.a, turn)
        assert await env.coordinator.get_lease(turn["id"]) is None
    finally:
        release_link.set()
        release_renewal.set()
        await asyncio.gather(starting, return_exceptions=True)


@pytest.mark.asyncio
async def test_guarded_lease_loss_before_links_fails_without_writing_dependencies(
    applications, monkeypatch
):
    env = applications
    task_id = env.tasks.create(CreateCard(title="Must stay unlinked")).cards[0].id

    async def lost_lease(_lease):
        return None

    monkeypatch.setattr(env.coordinator, "renew_turn", lost_lease)
    with pytest.raises(RuntimeError, match="ownership"):
        await env.a.start_turn(_payload("lost-owner", config={"linked_task_ids": [task_id]}))
    assert env.tasks.read().session_links == []
    assert env.engine.inputs == []
    assert all(
        [
            await env.coordinator.get_lease(lease.turn_id) is None
            for lease in env.coordinator.acquired
        ]
    )


@pytest.mark.asyncio
async def test_cancelled_startup_before_execution_registration_releases_owner(
    applications, monkeypatch
):
    """Cancellation between begin and task registration closes startup ownership."""
    env = applications
    runtime = env.runtimes[0]
    admitted = asyncio.Event()
    begin = runtime.store.begin_explainer_turn

    async def hold_registration(*args, **kwargs):
        turn = await begin(*args, **kwargs)
        await runtime._lock.acquire()
        admitted.set()
        return turn

    monkeypatch.setattr(runtime.store, "begin_explainer_turn", hold_registration)
    starting = asyncio.create_task(env.a.start_turn(_payload("cancel-registration")))
    try:
        await asyncio.wait_for(admitted.wait(), timeout=5)
        starting.cancel()
        with pytest.raises(asyncio.CancelledError):
            await starting
        assert len(env.coordinator.acquired) == 1
        assert await env.coordinator.get_lease(env.coordinator.acquired[0].turn_id) is None
        assert env.engine.inputs == []
    finally:
        if runtime._lock.locked():
            runtime._lock.release()
        await asyncio.gather(starting, return_exceptions=True)


@pytest.mark.asyncio
async def test_lost_lease_during_task_link_cannot_overwrite_newer_admitted_links(
    applications, monkeypatch
):
    """Even lease-free recovery must wait for an already-running local write."""
    from deeptutor.runtime.coordination import memory

    env = applications
    now = [100.0]
    monkeypatch.setattr(memory, "time", SimpleNamespace(time=lambda: now[0]))
    env.coordinator.lease_ttl_seconds = 0.9
    old_task = env.tasks.create(CreateCard(title="Old task")).cards[0].id
    current_task = next(
        card.id
        for card in env.tasks.create(CreateCard(title="New task")).cards
        if card.title == "New task"
    )
    linking, renewal_lost = asyncio.Event(), asyncio.Event()
    release_link = threading.Event()
    loop = asyncio.get_running_loop()
    link_tasks, renew_turn = env.tasks.link_tasks, env.coordinator.renew_turn

    def hold_old_link(session_id, links):
        if links.task_ids == [old_task]:
            loop.call_soon_threadsafe(linking.set)
            if not release_link.wait(timeout=10):
                raise TimeoutError("test did not release old link")
        return link_tasks(session_id, links)

    async def fail_expired_renewal(lease):
        result = await renew_turn(lease)
        if lease.owner_id == "worker-a" and result is None:
            renewal_lost.set()
        return result

    monkeypatch.setattr(env.tasks, "link_tasks", hold_old_link)
    monkeypatch.setattr(env.coordinator, "renew_turn", fail_expired_renewal)
    old = asyncio.create_task(
        env.a.start_turn(_payload("A", config={"linked_task_ids": [old_task]}))
    )
    current_flow = None
    try:
        await asyncio.wait_for(linking.wait(), timeout=5)
        lease = env.coordinator.acquired[0]
        # Expire actual coordinator ownership while the native write remains
        # blocked. The startup renewal observes loss and cancels its request.
        now[0] = 102.0
        assert await env.coordinator.get_lease(lease.turn_id) is None
        await asyncio.wait_for(renewal_lost.wait(), timeout=2)

        async def retire_and_admit_latest():
            retired = await env.c.settle_submission("A", "retire-A")
            assert retired["disposition"] == "settled"
            _, current = await env.c.start_turn(
                _payload(
                    "C",
                    session_id=retired["session_id"],
                    epoch=3,
                    config={"linked_task_ids": [current_task]},
                )
            )
            await _finish(env.c, current)
            return retired["session_id"], current

        current_flow = asyncio.create_task(retire_and_admit_latest())
        completed_before_old_write = False
        try:
            await asyncio.wait_for(asyncio.shield(current_flow), timeout=1)
            completed_before_old_write = True
        except TimeoutError:
            pass
        release_link.set()
        with pytest.raises(RuntimeError, match="ownership"):
            await old
        session_id, current = await asyncio.wait_for(current_flow, timeout=5)
        links = [link for link in env.tasks.read().session_links if link.session_id == session_id]
        assert len(links) == 1 and links[0].task_ids == [current_task]
        assert not completed_before_old_write, (
            "retirement must serialize with the old durable write"
        )
        assert (await env.store.get_turn(current["id"]))["status"] == "completed"
        assert len(env.engine.inputs) == 1
        assert all(
            [
                await env.coordinator.get_lease(acquired.turn_id) is None
                for acquired in env.coordinator.acquired
            ]
        )
    finally:
        release_link.set()
        await asyncio.gather(old, return_exceptions=True)
        if current_flow is not None:
            await asyncio.gather(current_flow, return_exceptions=True)


@pytest.mark.asyncio
async def test_lease_expiring_at_local_write_completion_cannot_launch_execution(
    applications, monkeypatch
):
    """Expiry before the maintenance timer fires still fails the ownership handoff."""
    from deeptutor.runtime.coordination import memory

    env = applications
    now = [100.0]
    monkeypatch.setattr(memory, "time", SimpleNamespace(time=lambda: now[0]))
    env.coordinator.lease_ttl_seconds = 0.9
    task_id = env.tasks.create(CreateCard(title="Linked task")).cards[0].id
    link_tasks = env.tasks.link_tasks

    def expire_on_return(session_id, links):
        result = link_tasks(session_id, links)
        now[0] = 102.0
        return result

    monkeypatch.setattr(env.tasks, "link_tasks", expire_on_return)
    with pytest.raises(RuntimeError, match="ownership"):
        await env.a.start_turn(_payload("expired-handoff", config={"linked_task_ids": [task_id]}))
    assert env.engine.inputs == []
    assert await env.coordinator.get_lease(env.coordinator.acquired[0].turn_id) is None
