"""S-NARRATE uses real admission, ownership and journal with a fake completion."""

import asyncio
import hashlib
import sqlite3
from types import SimpleNamespace

import pytest

from deeptutor.app.service import TurnApplicationService
from deeptutor.capabilities.lesson.units import lesson_units_metadata, unit_hash
from deeptutor.runtime.coordination.memory import MemoryCoordinator
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.services.session.turn_runtime import TurnRuntimeManager


async def fixture(tmp_path, monkeypatch, outcome="stop"):
    from deeptutor.services.config import provider_runtime, runtime_settings
    from deeptutor.services.llm.factory import CompletionReceipt
    from deeptutor.services.session.turns import narration

    monkeypatch.setattr(
        runtime_settings,
        "lesson_flags",
        lambda: dict.fromkeys(
            ("explorations", "reader", "generation", "selection_actions", "explainer", "quiet"),
            True,
        ),
    )
    monkeypatch.setattr(
        provider_runtime,
        "resolve_tts_runtime_config",
        lambda: SimpleNamespace(max_input_chars=3000),
    )

    store = SQLiteSessionStore(tmp_path / "narration.db")
    session = await store.ensure_session()
    question = await store.add_message(session["id"], "user", "Why does this work?")
    content = "## Conservation\n\nEnergy moves between forms while the total remains constant."
    units = lesson_units_metadata(content)
    source = await store.add_message(
        session["id"],
        "assistant",
        content,
        parent_message_id=question,
        metadata={"lesson_units": units, "turn_status": "completed"},
    )
    unit = units["units"][0]
    await store.compare_and_swap_learning_experience(
        session["id"],
        0,
        {
            "v": 1,
            "mode": "quiet",
            "experience_id": "proof",
            "batch": None,
            "return_unit": None,
            "units": [],
        },
    )
    ready = asyncio.Event()

    async def complete(**kwargs):
        from deeptutor.services.llm.metrics import CallMeasurement

        measurement = CallMeasurement(model="fake", provider="fake")
        ready.set()
        try:
            if outcome == "cancel":
                await asyncio.Event().wait()
            if outcome == "error":
                raise RuntimeError("fake provider failure")
            receipt = CompletionReceipt(
                content="Energy changes form, but the total stays the same.",
                finish_reason=outcome,
                usage={"prompt_tokens": 10, "completion_tokens": 12, "total_tokens": 22},
            )
            measurement.finish(receipt)
            return receipt
        except BaseException:
            measurement.finish(status="cancelled" if outcome == "cancel" else "failed")
            raise

    monkeypatch.setattr(
        narration,
        "resolve_narration_model",
        lambda *_: ({"profile_id": "fake", "model_id": "fake"}, None),
    )
    coordinator = MemoryCoordinator()
    runtime = TurnRuntimeManager(
        store,
        coordinator=coordinator,
        owner_id="proof",
        turn_engine=object(),
        narration_completion=complete,
    )
    app = TurnApplicationService(
        SimpleNamespace(get=lambda: store), SimpleNamespace(get=lambda _: runtime), coordinator
    )
    payload = {
        "content": "",
        "session_id": session["id"],
        "client_submission_id": "narration-1",
        "persist_user_message": False,
        "explanation_request": {
            "v": 1,
            "source_message_id": source,
            "source_revision": hashlib.sha256(content.encode()).hexdigest(),
            "unit_id": unit["id"],
            "unit_hash": unit_hash(content[unit["start"] : unit["end"]]),
            "branch_leaf_message_id": source,
            "question_message_id": question,
            "language": "en",
            "prompt_version": "narration-v1",
            "delivery_role": "full",
        },
    }
    return store, runtime, app, payload, ready


def canonical(path):
    with sqlite3.connect(path) as conn:
        return {
            table: conn.execute(f"SELECT * FROM {table}").fetchall()
            for table in ("messages", "sessions")
        }


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["stop", "length", "", "error", "cancel"])
async def test_derived_lifecycle_never_mutates_canonical_state(tmp_path, monkeypatch, outcome):
    store, runtime, app, payload, ready = await fixture(tmp_path, monkeypatch, outcome)
    before = canonical(tmp_path / "narration.db")
    _, turn = await app.start_turn(payload)
    await ready.wait()
    if outcome == "cancel":
        await runtime.cancel_turn(turn["id"])
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    assert canonical(tmp_path / "narration.db") == before
    assert all(e["metadata"]["execution_kind"] == "explanation_narration" for e in events)
    assert events[-1]["type"] == "done"
    assert events[-1]["metadata"]["usage_summary"]["total_calls"] == 1
    assert await app.check_active_turn(payload["session_id"]) is None
    assert [e async for e in app.subscribe_turn(turn["id"])] == []
    assert await store.list_orphaned_failed_turns(payload["session_id"]) == []
    assert await app.coordinator.get_lease(turn["id"]) is None
    results = [e for e in events if e["type"] == "result"]
    assert len(results) == (1 if outcome == "stop" else 0)
    if results:
        result = results[0]["metadata"]["result"]
        authorized = await app.get_narration_result(
            turn["id"],
            expected_target_revision=result["target_revision"],
            expected_script_revision=result["script_hash"],
        )
        assert authorized.script == result["script"]
    assert await store.get_events(turn["id"], 0) == events
    await runtime.close()


@pytest.mark.asyncio
async def test_running_derived_is_absent_from_session_projections(tmp_path, monkeypatch):
    store, runtime, app, payload, ready = await fixture(tmp_path, monkeypatch, "cancel")
    _, turn = await app.start_turn(payload)
    await ready.wait()
    assert await app.check_active_turn(payload["session_id"]) is None
    assert [e async for e in app.subscribe_session(payload["session_id"])] == []
    session = await store.get_session_with_messages(payload["session_id"])
    assert session["active_turn_id"] == ""
    assert session["capability"] != "explanation_narration"
    assert session["active_turns"] == []
    assert (await store.list_sessions())[0]["active_turn_id"] == ""
    await runtime.cancel_turn(turn["id"])
    await runtime.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("recovery", [True, False])
async def test_worker_loss_reconnect_without_session_uses_stored_purpose(
    tmp_path, monkeypatch, recovery
):
    from deeptutor.runtime.coordination.recovery import TurnRecoveryService

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    before = canonical(tmp_path / "narration.db")
    lease = await app.coordinator.acquire_turn(
        "lost-narration", payload["session_id"], "dead-worker"
    )
    turn = await store.begin_turn(
        payload["session_id"],
        capability="explanation_narration",
        turn_id=lease.turn_id,
        owner_id=lease.owner_id,
        fencing_token=lease.fencing_token,
    )
    await app.coordinator.release_turn(lease)
    if recovery:
        assert await TurnRecoveryService(app.coordinator, store).recover_once() == 1
    else:
        await store.transition_turn(
            turn["id"], "failed", error="worker lost", failure_code="worker_lost"
        )
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    assert events and events[-1]["type"] == "done"
    assert not any(e["type"] == "session" for e in events)
    assert all(e["metadata"]["execution_kind"] == "explanation_narration" for e in events)
    assert [e async for e in app.subscribe_turn(turn["id"])] == []
    assert canonical(tmp_path / "narration.db") == before
    assert await store.list_orphaned_failed_turns(payload["session_id"]) == []
    await runtime.close()


@pytest.mark.asyncio
async def test_retry_identity_never_inserts_user_row_and_result_revalidates_source(
    tmp_path, monkeypatch
):
    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    _, first = await app.start_turn(payload)
    events = [
        e async for e in app.subscribe_turn(first["id"], execution_kind="explanation_narration")
    ]
    _, second = await app.start_turn(payload)
    assert first["id"] == second["id"]
    result = next(e["metadata"]["result"] for e in events if e["type"] == "result")
    with sqlite3.connect(tmp_path / "narration.db") as conn:
        conn.execute(
            "UPDATE messages SET content='changed' WHERE id=?",
            (payload["explanation_request"]["source_message_id"],),
        )
    with pytest.raises(ValueError, match="revision"):
        await app.get_narration_result(
            first["id"],
            expected_target_revision=result["target_revision"],
            expected_script_revision=result["script_hash"],
        )
    await runtime.close()


@pytest.mark.asyncio
async def test_crash_after_result_flush_preserves_usage_and_cannot_authorize_result(
    tmp_path, monkeypatch
):
    from deeptutor.runtime.coordination.recovery import TurnRecoveryService

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    before = canonical(tmp_path / "narration.db")

    async def lost_transition(*args, **kwargs):
        return False

    monkeypatch.setattr(runtime, "_transition_execution", lost_transition)
    _, turn = await app.start_turn(payload)
    execution = runtime._executions[turn["id"]]
    await execution.task
    events = await store.get_events(turn["id"], 0)
    result = next(e["metadata"]["result"] for e in events if e["type"] == "result")
    assert result["usage"]["total_tokens"] == 22
    assert not any(e["type"] == "done" for e in events)
    assert await TurnRecoveryService(app.coordinator, store).recover_once() == 1
    replay = [
        e
        async for e in app.subscribe_turn(
            turn["id"], after_seq=events[-1]["seq"], execution_kind="explanation_narration"
        )
    ]
    assert [e["type"] for e in replay] == ["error", "done"]
    assert all(e["metadata"]["execution_kind"] == "explanation_narration" for e in replay)
    with pytest.raises(ValueError, match="unavailable"):
        await app.get_narration_result(
            turn["id"],
            expected_target_revision=result["target_revision"],
            expected_script_revision=result["script_hash"],
        )
    assert canonical(tmp_path / "narration.db") == before
    await runtime.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason,hidden", [("stop", False), ("length", False), ("", False), ("stop", True)]
)
async def test_typed_completion_preserves_provider_evidence_and_old_text_api(
    monkeypatch, reason, hidden
):
    from deeptutor.services.llm import factory
    from deeptutor.services.llm.config import LLMConfig
    from deeptutor.services.llm.provider_core.base import LLMResponse

    async def chat(**kwargs):
        return LLMResponse(
            content="visible",
            finish_reason=reason,
            usage={"total_tokens": 22},
            reported_finish_reason=reason,
            reasoning_content="visible" if hidden else None,
        )

    async def close():
        pass

    provider = SimpleNamespace(chat_with_retry=chat, aclose=close)
    monkeypatch.setattr(factory, "build_isolated_provider", lambda _: provider)
    config = LLMConfig(model="fake", binding="openai", provider_name="openai", api_key="fake")
    receipt = await factory.complete_with_config_receipt(config, "question")
    assert receipt.finish_reason == reason
    assert receipt.usage == {"total_tokens": 22}
    assert receipt.content == ("" if hidden else "visible")
    assert await factory.complete_with_config(config, "question") == receipt.content


@pytest.mark.asyncio
async def test_legacy_invented_stop_is_unknown_to_typed_completion(monkeypatch):
    from deeptutor.services.llm import factory
    from deeptutor.services.llm.config import LLMConfig
    from deeptutor.services.llm.provider_core.base import LLMResponse

    async def chat(**kwargs):
        return LLMResponse(content="Legacy adapter supplied no finish evidence.")

    async def close():
        pass

    monkeypatch.setattr(
        factory,
        "build_isolated_provider",
        lambda _: SimpleNamespace(chat_with_retry=chat, aclose=close),
    )
    config = LLMConfig(model="fake", binding="openai", provider_name="openai", api_key="fake")
    assert (await factory.complete_with_config_receipt(config, "question")).finish_reason == ""
    assert (
        await factory.complete_with_config(config, "question")
        == "Legacy adapter supplied no finish evidence."
    )


@pytest.mark.asyncio
async def test_typed_completion_rejects_tool_request_even_with_reported_stop(monkeypatch):
    from deeptutor.services.llm import factory
    from deeptutor.services.llm.config import LLMConfig
    from deeptutor.services.llm.provider_core.base import LLMResponse, ToolCallRequest

    async def chat(**kwargs):
        return LLMResponse(
            content="Partial explanation",
            finish_reason="stop",
            reported_finish_reason="stop",
            tool_calls=[ToolCallRequest(id="tool", name="read", arguments={})],
        )

    async def close():
        pass

    monkeypatch.setattr(
        factory,
        "build_isolated_provider",
        lambda _: SimpleNamespace(chat_with_retry=chat, aclose=close),
    )
    config = LLMConfig(model="fake", binding="openai", provider_name="openai", api_key="fake")
    assert (
        await factory.complete_with_config_receipt(config, "question")
    ).finish_reason == "tool_calls"
    assert await factory.complete_with_config(config, "question") == "Partial explanation"


@pytest.mark.asyncio
async def test_existing_exploration_answer_requires_exact_immutable_anchor(tmp_path, monkeypatch):
    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    source_request = payload["explanation_request"]
    parent_id = payload["session_id"]
    child = await store.ensure_session()
    source = (await store.get_messages(parent_id))[-1]
    await store.update_session_preferences(
        child["id"],
        {
            "parent_session_id": parent_id,
            "exploration_anchor": {
                "source_message_id": source["id"],
                "unit_contract": "lu1",
                "root_session_id": parent_id,
                "unit_id": source_request["unit_id"],
                "unit_hash": source_request["unit_hash"],
                "quote": source["content"],
            },
        },
    )
    question = await store.add_message(child["id"], "user", "What changes form?")
    answer = "Motion can change into heat, keeping the total energy constant."
    answer_turn = await store.begin_turn(child["id"], capability="chat")
    answer_id = await store.add_message(
        child["id"],
        "assistant",
        answer,
        parent_message_id=question,
        metadata={"turn_status": "completed"},
    )
    await store.link_turn_message(answer_turn["id"], answer_id)
    await store.transition_turn(answer_turn["id"], "completed")
    payload["session_id"] = child["id"]
    source_request.update(
        target_kind="exploration_answer",
        source_session_id=parent_id,
        question_message_id=question,
        answer_message_id=answer_id,
        answer_turn_id=answer_turn["id"],
        answer_revision=hashlib.sha256(answer.encode()).hexdigest(),
        answer_branch_leaf_message_id=answer_id,
    )
    before = canonical(tmp_path / "narration.db")
    _, turn = await app.start_turn(payload)
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    result = next(e["metadata"]["result"] for e in events if e["type"] == "result")
    assert result["target_revision"] == source_request["answer_revision"]
    assert canonical(tmp_path / "narration.db") == before
    await store.update_session_preferences(
        child["id"], {"exploration_anchor": {"source_message_id": -1}}
    )
    with pytest.raises(ValueError, match="anchor"):
        await app.get_narration_result(
            turn["id"],
            expected_target_revision=result["target_revision"],
            expected_script_revision=result["script_hash"],
        )
    await runtime.close()


@pytest.mark.asyncio
async def test_nested_exploration_rejects_deleted_source_parent(tmp_path, monkeypatch):
    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    root_id = payload["session_id"]
    request = payload["explanation_request"]
    root_source = (await store.get_messages(root_id))[-1]
    parent = await store.ensure_session()
    anchor = {
        "source_message_id": root_source["id"],
        "unit_contract": "lu1",
        "unit_id": request["unit_id"],
        "unit_hash": request["unit_hash"],
        "quote": root_source["content"],
        "root_session_id": root_id,
        "depth": 1,
    }
    await store.update_session_preferences(
        parent["id"], {"parent_session_id": root_id, "exploration_anchor": anchor}
    )
    parent_question = await store.add_message(parent["id"], "user", "Explain conservation.")
    source_id = await store.add_message(
        parent["id"],
        "assistant",
        root_source["content"],
        parent_message_id=parent_question,
        metadata=root_source["metadata"],
    )
    child = await store.ensure_session()
    await store.update_session_preferences(
        child["id"],
        {
            "parent_session_id": parent["id"],
            "exploration_anchor": {**anchor, "source_message_id": source_id, "depth": 2},
        },
    )
    question = await store.add_message(child["id"], "user", "What changes form?")
    answer = "Motion can change into heat, keeping the total energy constant."
    answer_turn = await store.begin_turn(child["id"], capability="chat")
    answer_id = await store.add_message(
        child["id"],
        "assistant",
        answer,
        parent_message_id=question,
        metadata={"turn_status": "completed"},
    )
    await store.link_turn_message(answer_turn["id"], answer_id)
    await store.transition_turn(answer_turn["id"], "completed")
    payload["session_id"] = child["id"]
    request.update(
        target_kind="exploration_answer",
        source_session_id=parent["id"],
        source_message_id=source_id,
        branch_leaf_message_id=source_id,
        question_message_id=question,
        answer_message_id=answer_id,
        answer_turn_id=answer_turn["id"],
        answer_revision=hashlib.sha256(answer.encode()).hexdigest(),
        answer_branch_leaf_message_id=answer_id,
    )
    try:
        _, turn = await app.start_turn(payload)
        events = [
            e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
        ]
        result = next(e["metadata"]["result"] for e in events if e["type"] == "result")
        await store.soft_delete_session(parent["id"])
        before = canonical(tmp_path / "narration.db")
        with pytest.raises(ValueError, match="source session is unavailable"):
            await app.get_narration_result(
                turn["id"],
                expected_target_revision=result["target_revision"],
                expected_script_revision=result["script_hash"],
            )
        with pytest.raises(ValueError, match="source session is unavailable"):
            await app.start_turn({**payload, "client_submission_id": "narration-after-delete"})
        assert canonical(tmp_path / "narration.db") == before
        with sqlite3.connect(tmp_path / "narration.db") as conn:
            assert conn.execute("SELECT COUNT(*) FROM turn_submissions").fetchone()[0] == 1
    finally:
        await runtime.close()


@pytest.mark.asyncio
async def test_revocation_blocks_new_generation_and_completed_result(tmp_path, monkeypatch):
    from deeptutor.services.config import runtime_settings

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    _, turn = await app.start_turn(payload)
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    result = next(e["metadata"]["result"] for e in events if e["type"] == "result")
    monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {})
    with pytest.raises(PermissionError):
        await app.get_narration_result(
            turn["id"],
            expected_target_revision=result["target_revision"],
            expected_script_revision=result["script_hash"],
        )
    with pytest.raises(PermissionError):
        await app.start_turn({**payload, "client_submission_id": "revoked"})
    assert [e async for e in app.subscribe_turn(turn["id"])] == []
    await runtime.close()


@pytest.mark.asyncio
async def test_unsupported_script_gets_only_one_whole_rewrite(tmp_path, monkeypatch):
    from deeptutor.services.llm.factory import CompletionReceipt

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    calls = []

    async def unsupported(**kwargs):
        calls.append(kwargs["prompt"])
        return CompletionReceipt(
            content="Reasoning is in `code` and cannot be deleted.", finish_reason="stop"
        )

    runtime.narration_completion = unsupported
    _, turn = await app.start_turn(payload)
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    assert len(calls) == 2
    assert not any(e["type"] == "result" for e in events)
    assert events[-1]["metadata"]["status"] == "failed"
    await runtime.close()


@pytest.mark.asyncio
async def test_successful_whole_rewrite_retains_reported_usage_from_both_calls(
    tmp_path, monkeypatch
):
    from deeptutor.services.llm.factory import CompletionReceipt

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    responses = iter(
        ["The reasoning uses `code`.", "The reasoning remains complete in spoken words."]
    )

    async def rewritten(**kwargs):
        return CompletionReceipt(
            content=next(responses), finish_reason="stop", usage={"total_tokens": 22}
        )

    runtime.narration_completion = rewritten
    _, turn = await app.start_turn(payload)
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    result = next(e["metadata"]["result"] for e in events if e["type"] == "result")
    assert result["usage"]["total_tokens"] == 44
    assert result["script"] == "The reasoning remains complete in spoken words."
    await runtime.close()


@pytest.mark.asyncio
async def test_revocation_before_rewrite_prevents_second_provider_call(tmp_path, monkeypatch):
    from deeptutor.services.config import runtime_settings
    from deeptutor.services.llm.factory import CompletionReceipt

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    calls = []

    async def revoked(**kwargs):
        calls.append(1)
        monkeypatch.setattr(runtime_settings, "lesson_flags", lambda: {})
        return CompletionReceipt(content="The reasoning uses `code`.", finish_reason="stop")

    runtime.narration_completion = revoked
    _, turn = await app.start_turn(payload)
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    assert calls == [1]
    assert not any(e["type"] == "result" for e in events)
    await runtime.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change",
    [
        "source_revision",
        "unit_hash",
        "unit_id",
        "question",
        "branch",
        "provisional",
        "missing_units",
    ],
)
async def test_invalid_source_never_reserves_or_mutates_conversation(tmp_path, monkeypatch, change):
    import json

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    request = payload["explanation_request"]
    if change in {"source_revision", "unit_hash"}:
        request[change] = "0" * 64
    elif change == "unit_id":
        request[change] = "missing-unit"
    elif change == "question":
        request["question_message_id"] = request["source_message_id"]
    elif change == "branch":
        request["branch_leaf_message_id"] = request["question_message_id"]
    else:
        with sqlite3.connect(tmp_path / "narration.db") as conn:
            row = conn.execute(
                "SELECT metadata_json FROM messages WHERE id=?", (request["source_message_id"],)
            ).fetchone()
            metadata = json.loads(row[0])
            if change == "provisional":
                metadata["turn_status"] = "running"
            else:
                metadata.pop("lesson_units")
            conn.execute(
                "UPDATE messages SET metadata_json=? WHERE id=?",
                (json.dumps(metadata), request["source_message_id"]),
            )
    before = canonical(tmp_path / "narration.db")
    with pytest.raises(ValueError):
        await app.start_turn(payload)
    assert canonical(tmp_path / "narration.db") == before
    with sqlite3.connect(tmp_path / "narration.db") as conn:
        assert conn.execute("SELECT COUNT(*) FROM turn_submissions").fetchone()[0] == 0
    await runtime.close()


@pytest.mark.asyncio
async def test_lease_lost_during_startup_never_calls_provider(tmp_path, monkeypatch):
    store, runtime, app, payload, ready = await fixture(tmp_path, monkeypatch)
    before = canonical(tmp_path / "narration.db")
    original = store.begin_explainer_turn

    async def lose_lease(*args, **kwargs):
        turn = await original(*args, **kwargs)
        await app.coordinator.release_turn(await app.coordinator.get_lease(turn["id"]))
        return turn

    monkeypatch.setattr(store, "begin_explainer_turn", lose_lease)
    with pytest.raises(RuntimeError, match="ownership"):
        await app.start_turn(payload)
    assert not ready.is_set()
    assert canonical(tmp_path / "narration.db") == before
    assert not runtime._executions
    await runtime.close()


def test_admin_default_model_is_pinned_to_configured_catalog_selection(monkeypatch):
    from deeptutor.services import config
    from deeptutor.services.model_selection import runtime
    from deeptutor.services.session.turns import model_selection
    from deeptutor.services.session.turns.narration import resolve_narration_model

    selected = {"profile_id": "configured", "model_id": "configured-model"}
    monkeypatch.setattr(model_selection, "resolve_turn_model_selection", lambda value: value)
    monkeypatch.setattr(
        config,
        "get_model_catalog_service",
        lambda: SimpleNamespace(
            load=lambda: {
                "services": {
                    "llm": {
                        "active_profile_id": selected["profile_id"],
                        "active_model_id": selected["model_id"],
                    }
                }
            }
        ),
    )
    monkeypatch.setattr(runtime, "resolve_llm_config_for_selection", lambda value: value)
    assert resolve_narration_model(None, {}) == (selected, selected)


@pytest.mark.asyncio
async def test_completed_submission_replay_rechecks_its_stored_model_grant(tmp_path, monkeypatch):
    from deeptutor.services.session.turns import narration

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    _, turn = await app.start_turn(payload)
    _ = [e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")]

    def denied(*args):
        raise PermissionError("Model grant revoked")

    monkeypatch.setattr(narration, "resolve_narration_model", denied)
    with pytest.raises(PermissionError, match="revoked"):
        await app.start_turn(payload)
    await runtime.close()


@pytest.mark.asyncio
async def test_narration_preserves_existing_reasoning_override_in_model_binding(
    tmp_path, monkeypatch
):
    from deeptutor.services.session.turns import narration

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    binding = {"profile_id": "fake", "model_id": "fake", "reasoning_effort": "high"}
    monkeypatch.setattr(narration, "resolve_narration_model", lambda *_: (binding, None))
    _, turn = await app.start_turn(payload)
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    result = next(e["metadata"]["result"] for e in events if e["type"] == "result")
    value = await app.get_narration_result(
        turn["id"],
        expected_target_revision=result["target_revision"],
        expected_script_revision=result["script_hash"],
    )
    assert value.model_binding.reasoning_effort == "high"
    await runtime.close()


@pytest.mark.asyncio
async def test_startup_renews_lease_while_store_admission_is_slow(tmp_path, monkeypatch):
    import time

    store, runtime, app, payload, _ = await fixture(tmp_path, monkeypatch)
    # Exercise the short renewal cadence without making scheduler latency on
    # a busy development machine look like a real worker failure.
    app.coordinator.lease_ttl_seconds = 0.06
    monkeypatch.setattr(app.coordinator, "_expires_at", lambda: time.time() + 30)
    original = store.begin_explainer_turn

    async def slow(*args, **kwargs):
        initial = await app.coordinator.get_lease(kwargs["turn_id"])
        await asyncio.sleep(0.15)
        renewed = await app.coordinator.get_lease(kwargs["turn_id"])
        assert renewed is not None and renewed.expires_at > initial.expires_at
        app.coordinator.lease_ttl_seconds = 30
        return await original(*args, **kwargs)

    monkeypatch.setattr(store, "begin_explainer_turn", slow)
    _, turn = await app.start_turn(payload)
    events = [
        e async for e in app.subscribe_turn(turn["id"], execution_kind="explanation_narration")
    ]
    assert events[-1]["metadata"]["status"] == "completed"
    await runtime.close()


@pytest.mark.asyncio
async def test_cancelled_startup_drains_store_before_releasing_ownership(tmp_path, monkeypatch):
    store, runtime, app, payload, ready = await fixture(tmp_path, monkeypatch)
    original = store.begin_explainer_turn
    entered, allow_commit = asyncio.Event(), asyncio.Event()

    async def slow(*args, **kwargs):
        entered.set()
        await allow_commit.wait()
        assert await app.coordinator.get_lease(kwargs["turn_id"]) is not None
        return await original(*args, **kwargs)

    monkeypatch.setattr(store, "begin_explainer_turn", slow)
    task = asyncio.create_task(app.start_turn(payload))
    await entered.wait()
    task.cancel()
    await asyncio.sleep(0.02)
    assert not task.done()
    task.cancel()
    await asyncio.sleep(0.02)
    try:
        assert not task.done()
    finally:
        allow_commit.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert not ready.is_set()
    turn = await store.submission_turn(payload["client_submission_id"])
    assert turn is not None and await app.coordinator.get_lease(turn["id"]) is None
    assert turn["status"] == "cancelled"
    assert [event["type"] for event in await store.get_events(turn["id"], 0)] == ["error", "done"]
    next_turn = await store.begin_turn(payload["session_id"], capability="chat")
    assert next_turn["status"] == "running"
    await runtime.close()


@pytest.mark.asyncio
async def test_direct_runtime_narration_requires_existing_submission_reservation(
    tmp_path, monkeypatch
):
    store, runtime, _app, payload, ready = await fixture(tmp_path, monkeypatch)
    before = canonical(tmp_path / "narration.db")
    with pytest.raises(RuntimeError, match="reserved"):
        await runtime.start_turn(payload)
    assert not ready.is_set()
    assert canonical(tmp_path / "narration.db") == before
    assert not runtime._executions
    await runtime.close()
