"""Derived execution: existing admission/lease/journal, no conversation writes."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import uuid

from deeptutor.core.stream import StreamEvent, StreamEventType
from deeptutor.core.turn_request import ExplanationRequest, NarrationResult
from deeptutor.services.session._turn_runtime_shared import _TurnExecution
from deeptutor.services.session.protocol import SUBMISSION_REPLAY_FIELD, ActiveTurnConflict

KIND = "explanation_narration"


def resolve_narration_model(selection, preferences):
    from deeptutor.services.model_selection.runtime import resolve_llm_config_for_selection

    from .model_selection import resolve_turn_model_selection

    selected = resolve_turn_model_selection(selection or preferences.get("llm_selection"))
    if not selected:
        from deeptutor.services.config import get_model_catalog_service

        configured = get_model_catalog_service().load().get("services", {}).get("llm", {})
        selected = resolve_turn_model_selection(
            {
                "profile_id": configured.get("active_profile_id"),
                "model_id": configured.get("active_model_id"),
            }
        )
        if not selected:
            raise PermissionError("Narration model is no longer available.")
    return selected, resolve_llm_config_for_selection(selected)


async def resolve_source(store, session_id: str, request: ExplanationRequest):
    from deeptutor.capabilities.lesson.units import CONTRACT, unit_hash
    from deeptutor.services.workspace.context import get_workspace_scope

    session = await store.get_session(session_id)
    if session is None or session.get("deleted_at"):
        raise ValueError("Narration source conversation is unavailable.")
    preferences = session.get("preferences") or {}
    scope = get_workspace_scope()
    if scope and (
        scope.archived or str(preferences.get("workspace_id") or "") != scope.workspace_id
    ):
        raise PermissionError("Narration source workspace is unavailable.")
    path_reader = getattr(store, "get_message_path", None)
    if not callable(path_reader):
        raise NotImplementedError("Narration requires authoritative source branches.")
    source_session_id = request.source_session_id or session_id
    if request.target_kind == "home_unit" and source_session_id != session_id:
        raise ValueError("Home narration must use its own source session.")
    source_session = await store.get_session(source_session_id)
    if source_session is None or source_session.get("deleted_at"):
        raise ValueError("Narration source session is unavailable.")
    if str((source_session.get("preferences") or {}).get("workspace_id") or "") != str(
        preferences.get("workspace_id") or ""
    ):
        raise PermissionError("Narration source workspace differs from the target.")
    path = await path_reader(source_session_id, request.branch_leaf_message_id)
    source = next((m for m in path if m["id"] == request.source_message_id), None)
    if request.target_kind == "exploration_answer":
        target_path = await path_reader(session_id, request.answer_branch_leaf_message_id)
    else:
        target_path = path
    question = next((m for m in target_path if m["id"] == request.question_message_id), None)
    target_message = next(
        (
            m
            for m in target_path
            if m["id"] == (request.answer_message_id or request.source_message_id)
        ),
        None,
    )
    if (
        not source
        or source["role"] != "assistant"
        or not question
        or question["role"] != "user"
        or not target_message
        or target_message["role"] != "assistant"
    ):
        raise ValueError("Narration source or question is outside the requested branch.")
    if target_path.index(question) >= target_path.index(target_message):
        raise ValueError("Narration question must precede its source.")
    if (
        next((m["id"] for m in reversed(target_path) if m["role"] == "user"), None)
        != question["id"]
    ):
        raise ValueError("Narration question is not current on this branch.")
    metadata = source.get("metadata") or {}
    if metadata.get("turn_status") != "completed":
        raise ValueError("Narration source is incomplete.")
    content = source["content"]
    if hashlib.sha256(content.encode()).hexdigest() != request.source_revision:
        raise ValueError("Narration source revision changed.")
    stored = metadata.get("lesson_units") or {}
    if stored.get("v") != CONTRACT or stored.get("status") != "ok":
        raise ValueError("Narration requires authoritative completed instructional units.")
    units = stored.get("units") or []
    unit = next((u for u in units if u["id"] == request.unit_id), None)
    if not unit:
        raise ValueError("Narration unit is unavailable.")
    target = content[unit["start"] : unit["end"]]
    if unit_hash(target) != request.unit_hash:
        raise ValueError("Narration target revision changed.")
    anchor = preferences.get("exploration_anchor")
    target_revision = request.unit_hash
    if request.target_kind == "exploration_answer":
        from deeptutor.services.session.explorations import anchor_state

        if (
            not anchor
            or preferences.get("parent_session_id") != source_session_id
            or anchor.get("source_message_id") != request.source_message_id
            or anchor.get("unit_contract") != CONTRACT
            or anchor.get("unit_id") != request.unit_id
            or anchor.get("unit_hash") != request.unit_hash
            or anchor_state(anchor, path) != "source_present"
        ):
            raise ValueError("Narration exploration anchor is unavailable.")
        turn = await store.get_turn(request.answer_turn_id)
        if (
            not turn
            or turn["session_id"] != session_id
            or turn["status"] != "completed"
            or turn.get("assistant_message_id") != request.answer_message_id
            or turn.get("capability") == KIND
        ):
            raise ValueError("Narration answer is not a completed canonical answer.")
        target = target_message["content"]
        if hashlib.sha256(target.encode()).hexdigest() != request.answer_revision:
            raise ValueError("Narration answer revision changed.")
        target_revision = request.answer_revision
    elif anchor:
        raise ValueError("Exploration narration requires an exact anchor and answer target.")
    if len(target) > 8000 or len(question["content"]) > 8000:
        raise ValueError("Narration context exceeds the bounded source budget.")
    from deeptutor.services.session.learning_mode import require_narration_policy

    await require_narration_policy(store, session)
    return session, {
        "target": target,
        "question": question["content"],
        "target_revision": target_revision,
    }


async def start_narration(runtime, payload):
    request = ExplanationRequest.model_validate(payload["explanation_request"])
    session, _ = await resolve_source(runtime.store, payload["session_id"], request)
    selection, _ = resolve_narration_model(
        payload.get("llm_selection"), session.get("preferences") or {}
    )
    if runtime.coordinator is None:
        raise NotImplementedError("Narration requires coordinated execution ownership.")
    turn_id = "turn_" + uuid.uuid4().hex
    lease = await runtime.coordinator.acquire_turn(
        turn_id, f"{runtime._coordination_scope}:{session['id']}", runtime.owner_id
    )
    if lease is None:
        raise ActiveTurnConflict("Session already has an active or recovering turn")
    execution = None
    transferred = False
    ownership_lost = False
    startup_status = "failed"
    starting_task = asyncio.current_task()

    async def check_ownership():
        nonlocal lease, ownership_lost
        renewed = await runtime.coordinator.renew_turn(lease)
        if renewed is None:
            ownership_lost = True
            raise RuntimeError("Narration startup ownership was lost.")
        lease = renewed
        if execution is not None:
            execution.lease = lease

    async def heartbeat():
        while True:
            await asyncio.sleep(max(0.01, min(10.0, runtime.coordinator.lease_ttl_seconds / 3)))
            try:
                await check_ownership()
            except Exception:
                if starting_task is not None:
                    starting_task.cancel()
                return

    async def drain_startup(awaitable):
        # SQLite thread work cannot be cancelled. Drain its real commit before
        # ownership release so another writer cannot overtake a dangling insert.
        task = asyncio.create_task(awaitable)
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            while not task.done():
                with contextlib.suppress(Exception, asyncio.CancelledError):
                    await asyncio.shield(task)
            with contextlib.suppress(Exception, asyncio.CancelledError):
                task.result()
            raise

    renewal = asyncio.create_task(heartbeat())
    try:
        turn = await drain_startup(
            runtime.store.begin_explainer_turn(
                session["id"],
                capability=KIND,
                turn_id=turn_id,
                owner_id=lease.owner_id,
                fencing_token=lease.fencing_token,
                submission_id=payload["client_submission_id"],
                preference_patch=None,
            )
        )
        await check_ownership()
        if turn.pop(SUBMISSION_REPLAY_FIELD, False):
            return session, turn
        execution = _TurnExecution(
            turn_id=turn["id"],
            session_id=session["id"],
            capability=KIND,
            payload={**payload, "llm_selection": selection},
            lease=lease,
        )
        async with runtime._lock:
            if runtime._turns_blocked_for_update_locked():
                raise RuntimeError("Runtime stopped accepting turns.")
            runtime._executions[turn["id"]] = execution
        await runtime._publish_live_event(
            execution,
            StreamEvent(
                type=StreamEventType.SESSION,
                source=KIND,
                metadata={
                    "execution_kind": KIND,
                    "client_submission_id": payload["client_submission_id"],
                    "explanation_request": request.model_dump(),
                    "model_binding": selection,
                },
            ),
        )
        await drain_startup(runtime._flush_buffered_events(execution))
        await check_ownership()
        execution.task = asyncio.create_task(runtime._run_turn(execution))
        execution.coordination_task = asyncio.create_task(runtime._coordinate_execution(execution))
        transferred = True
        return session, turn
    except asyncio.CancelledError:
        startup_status = "cancelled"
        raise
    finally:

        async def finish_startup():
            nonlocal execution
            try:
                if not transferred:
                    # A cancelled shielded insert may have committed before its
                    # return value was assigned. Only this newly generated ID
                    # and fencing token may be finalized; never a replay row.
                    row = await runtime.store.get_turn(turn_id)
                    owned = None if ownership_lost else await runtime.coordinator.renew_turn(lease)
                    if (
                        owned is not None
                        and row is not None
                        and row.get("owner_id") == lease.owner_id
                        and row.get("fencing_token") == lease.fencing_token
                        and row.get("status") in {"running", "waiting_input"}
                    ):
                        execution = execution or _TurnExecution(
                            turn_id=turn_id,
                            session_id=session["id"],
                            capability=KIND,
                            payload=dict(payload),
                            lease=owned,
                        )
                        await runtime._publish_live_event(
                            execution,
                            StreamEvent(
                                type=StreamEventType.ERROR,
                                source=KIND,
                                content="Narration startup interrupted",
                                metadata={
                                    "execution_kind": KIND,
                                    "status": startup_status,
                                    "turn_terminal": True,
                                },
                            ),
                        )
                        await runtime._flush_buffered_events(execution)
                        if await runtime._transition_execution(
                            execution, startup_status, "Narration startup interrupted"
                        ):
                            await runtime._publish_live_event(
                                execution,
                                StreamEvent(
                                    type=StreamEventType.DONE,
                                    source=KIND,
                                    metadata={"execution_kind": KIND, "status": startup_status},
                                ),
                            )
                            await runtime._flush_buffered_events(execution)
            finally:
                if not transferred:
                    if execution is not None:
                        if execution.flush_task is not None:
                            execution.flush_task.cancel()
                            with contextlib.suppress(asyncio.CancelledError):
                                await execution.flush_task
                        runtime._executions.pop(execution.turn_id, None)
                    await runtime.coordinator.release_turn(lease)
                renewal.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await renewal

        cleanup = asyncio.create_task(finish_startup())
        while not cleanup.done():
            with contextlib.suppress(asyncio.CancelledError):
                await asyncio.shield(cleanup)
        cleanup.result()


async def run_narration(runtime, execution):
    from deeptutor.capabilities.lesson.explainer import generate_narration
    from deeptutor.services.llm.metrics import TurnUsage, current_usage

    collector = TurnUsage(session_id=execution.session_id, turn_id=execution.turn_id, source=KIND)
    token = current_usage.set(collector)
    status, error = "completed", ""

    async def check_ownership():
        renewed = await runtime.coordinator.renew_turn(execution.lease)
        if renewed is None:
            execution.lease_lost = True
            raise asyncio.CancelledError
        execution.lease = renewed

    try:
        await check_ownership()
        request = ExplanationRequest.model_validate(execution.payload["explanation_request"])
        session, context = await resolve_source(runtime.store, execution.session_id, request)
        binding, config = resolve_narration_model(
            execution.payload["llm_selection"], session.get("preferences") or {}
        )
        await check_ownership()

        async def before_completion():
            await check_ownership()
            await resolve_source(runtime.store, execution.session_id, request)
            resolve_narration_model(binding, session.get("preferences") or {})

        receipt = await generate_narration(
            request,
            context,
            config=config,
            completion=runtime.narration_completion,
            before_completion=before_completion,
        )
        await check_ownership()
        await resolve_source(runtime.store, execution.session_id, request)
        resolve_narration_model(binding, session.get("preferences") or {})
        digest = hashlib.sha256(receipt.content.encode()).hexdigest()
        result = NarrationResult(
            narration_turn_id=execution.turn_id,
            target_revision=context["target_revision"],
            narration_revision=digest,
            script=receipt.content,
            script_hash=digest,
            delivery_role=request.delivery_role,
            language=request.language,
            prompt_version=request.prompt_version,
            model_binding=binding,
            finish_reason="stop",
            usage=receipt.usage,
        )
        await runtime._publish_live_event(
            execution,
            StreamEvent(
                type=StreamEventType.RESULT,
                source=KIND,
                metadata={"execution_kind": KIND, "result": result.model_dump()},
            ),
        )
    except asyncio.CancelledError:
        if execution.lease_lost:
            raise
        status = "failed" if execution.shutdown_requested else "cancelled"
        error = "Narration interrupted"
    except Exception as exc:
        status, error = "failed", str(exc)
    finally:
        try:
            if not execution.lease_lost:
                if error:
                    await runtime._publish_live_event(
                        execution,
                        StreamEvent(
                            type=StreamEventType.ERROR,
                            source=KIND,
                            content=error,
                            metadata={
                                "execution_kind": KIND,
                                "status": status,
                                "turn_terminal": True,
                            },
                        ),
                    )
                await runtime._flush_buffered_events(execution)
                if await runtime._transition_execution(execution, status, error):
                    await runtime._publish_live_event(
                        execution,
                        StreamEvent(
                            type=StreamEventType.DONE,
                            source=KIND,
                            metadata={"execution_kind": KIND, "status": status},
                        ),
                    )
                    await runtime._flush_buffered_events(execution)
        finally:
            current_usage.reset(token)
            for task in (execution.flush_task, execution.coordination_task):
                if task and task is not asyncio.current_task():
                    task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await task
            async with runtime._lock:
                runtime._executions.pop(execution.turn_id, None)
                for subscriber in execution.subscribers:
                    with contextlib.suppress(asyncio.QueueFull):
                        subscriber.queue.put_nowait(None)
            await runtime.coordinator.release_turn(execution.lease)
