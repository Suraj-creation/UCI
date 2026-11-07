"""Opt-in, loopback-only Quiet browser fixture. Never imported by the application.

Only the existing ordinary-model, typed narration-completion and TTS adapter
ports are scripted. Admission, source validation, retirement, preparation,
receipts and persistence remain the application implementations. Silent PCM
exercises native media transport; it is not acoustic or teaching evidence.
Background starter chips and ask hints are explicitly excluded. The marked root
title tail is held for 1.8 seconds after DONE, then delegated to the existing
fixture fallback. All other title/teaching scopes retain their declared ports.
"""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time
import wave
import weakref

BACKGROUND_TASK_EXCLUSIONS = ("chat_starters", "chat_ask_hint")


def install_background_completion_fixture(state):
    """Tag the existing task scope; exclude only the two named UI tasks.

    Matches the isolated I8 collector seam. Context-local tokens preserve
    nested/concurrent ordinary, narration and title work. Installed only after
    this module's temporary-home and explicit opt-in guards.
    """
    import deeptutor.services.llm as llm
    from deeptutor.services.model_selection import tasks

    original_scope = tasks.task_llm_scope
    original_complete = llm.complete
    task_kind = ContextVar("e2e_explainer_task_kind", default=None)
    state["excluded_background_tasks"] = list(BACKGROUND_TASK_EXCLUSIONS)
    state["background_fixture_calls"] = dict.fromkeys(BACKGROUND_TASK_EXCLUSIONS, 0)

    @contextmanager
    @wraps(original_scope)
    def scoped(kind):
        token = task_kind.set(str(kind))
        try:
            with original_scope(kind) as config:
                yield config
        finally:
            task_kind.reset(token)

    @wraps(original_complete)
    async def complete(*args, **kwargs):
        kind = task_kind.get()
        if kind in BACKGROUND_TASK_EXCLUSIONS:
            state["background_fixture_calls"][kind] += 1
            return "[]" if kind == "chat_starters" else ""
        return await original_complete(*args, **kwargs)

    tasks.task_llm_scope = scoped
    llm.complete = complete


def require_environment():
    home_text = os.environ.get("DEEPTUTOR_HOME")
    home = Path(home_text or ".").resolve()
    temp = Path(tempfile.gettempdir()).resolve()
    workspace_text = os.environ.get("DEEPTUTOR_WORKSPACE_ROOT")
    token = os.environ.get("E2E_EXPLAINER_NONCE", "")
    if (
        os.environ.get("DEEPTUTOR_EXPLAINER_E2E") != "1"
        or os.environ.get("DEEPTUTOR_TURN_E2E_FIXTURE") != "1"
        or not home_text
        or home == temp
        or not home.is_relative_to(temp)
        or not token
        or not workspace_text
        or not Path(workspace_text).resolve().is_relative_to(home)
    ):
        raise RuntimeError(
            "Explainer fixture requires explicit switches, nonce and a temporary home"
        )
    if os.environ.get("DEEPTUTOR_LESSON_INTERACTIVE") != "0":
        raise RuntimeError("Interactive must remain disabled")
    return token


def install(app):
    token = require_environment()

    from fastapi import HTTPException, Request

    from deeptutor.app.container import RuntimeRegistry
    from deeptutor.services.llm.factory import CompletionReceipt
    from deeptutor.services.llm.metrics import CallMeasurement, current_usage
    from deeptutor.services.voice.adapters import TTS_ADAPTERS
    from deeptutor.services.voice.base import BaseTTSAdapter
    from deeptutor.testing.turn_fixture import SCRIPTS, require_safe_environment

    require_safe_environment()
    SCRIPTS["explainer-two-concepts"] = (
        "A recursive call solves a smaller version of the same problem.\n\n"
        "A base case answers directly and stops the recursive calls.\n\n"
        "Next: how the call stack remembers pending calls.",
        0.05,
    )
    state = {
        "narration_calls": 0,
        "narration_generations": [],
        "pending_narration": 0,
        "tts_calls": 0,
        "next_narration_delay_ms": 0,
        "title_tail_hold_ms": 1800,
        "pending_title_tails": 0,
        "title_tail_holds": [],
    }
    install_background_completion_fixture(state)
    original_get = RuntimeRegistry.get
    title_wrapped_runtimes = weakref.WeakSet()

    async def completion(**kwargs):
        usage = current_usage.get()
        state["narration_calls"] += 1
        # Read the existing per-turn context; never invent admission identity.
        state["narration_generations"].append(
            {
                "session_id": usage.session_id if usage else None,
                "turn_id": usage.turn_id if usage else None,
            }
        )
        state["pending_narration"] += 1
        delay = state["next_narration_delay_ms"]
        state["next_narration_delay_ms"] = 0
        try:
            await asyncio.sleep(delay / 1000)
            receipt = CompletionReceipt(
                content="A recursive call reduces the problem. The base case stops it. "
                "This scripted narration tests transport, not teaching quality.",
                finish_reason="stop",
                usage={"prompt_tokens": 100, "completion_tokens": 30, "total_tokens": 130},
            )
            CallMeasurement(model="e2e-narration", provider="fixture").finish(receipt)
            return receipt
        finally:
            state["pending_narration"] -= 1

    def runtime_with_completion(registry, store):
        runtime = original_get(registry, store)
        runtime.narration_completion = completion
        if runtime not in title_wrapped_runtimes:
            original_title = runtime._maybe_generate_session_title

            async def title_tail(*, execution, session_id, ui_language):
                # This existing hook is called after persisted root DONE, while
                # the ordinary owner's lease is still held. Never release the
                # lease, fabricate busy, or bypass the normal title fallback.
                if "[[e2e:explainer-two-concepts]]" in str(execution.payload.get("content", "")):
                    held = {
                        "session_id": session_id,
                        "turn_id": execution.turn_id,
                        "started_at_ms": round(time.time() * 1000),
                        "released_at_ms": None,
                    }
                    state["title_tail_holds"].append(held)
                    state["pending_title_tails"] += 1
                    try:
                        await asyncio.sleep(state["title_tail_hold_ms"] / 1000)
                    finally:
                        state["pending_title_tails"] -= 1
                        held["released_at_ms"] = round(time.time() * 1000)
                await original_title(
                    execution=execution, session_id=session_id, ui_language=ui_language
                )

            runtime._maybe_generate_session_title = title_tail
            title_wrapped_runtimes.add(runtime)
        return runtime

    RuntimeRegistry.get = runtime_with_completion

    class SilentPCMAdapter(BaseTTSAdapter):
        async def synthesize(self, text, config):
            state["tts_calls"] += 1
            # At native 4x this leaves five seconds for real UI interaction.
            # Full WAV bytes still pass strict duration/hash preparation.
            seconds = max(20, len(text) / 100 + 0.1)
            target = io.BytesIO()
            with wave.open(target, "wb") as audio:
                audio.setnchannels(1)
                audio.setsampwidth(2)
                audio.setframerate(24000)
                audio.writeframes(b"\0\0" * math.ceil(seconds * 24000))
            return target.getvalue(), "audio/wav"

    TTS_ADAPTERS["openai_compat"] = SilentPCMAdapter()

    def authorize(request):
        if (
            request.client is None
            or request.client.host not in {"127.0.0.1", "::1", "testclient"}
            or request.headers.get("X-Explainer-Fixture") != token
        ):
            raise HTTPException(403, "Loopback fixture nonce required")

    async def status(request: Request):
        authorize(request)
        return {
            "v": 1,
            "isolated": True,
            "scripted": True,
            "interactive": False,
            "transport": "silent-pcm-native-audio",
            **state,
        }

    async def timing(request: Request):
        authorize(request)
        body = await request.json()
        if (
            not isinstance(body, dict)
            or set(body) != {"next_narration_delay_ms"}
            or type(body["next_narration_delay_ms"]) is not int
            or not 0 <= body["next_narration_delay_ms"] <= 10000
        ):
            raise HTTPException(422, "Only a bounded next-completion delay is supported")
        state["next_narration_delay_ms"] = body["next_narration_delay_ms"]
        return await status(request)

    status.__annotations__["request"] = Request
    timing.__annotations__["request"] = Request
    app.add_api_route("/__e2e_explainer__/status", status, methods=["GET"], include_in_schema=False)
    app.add_api_route(
        "/__e2e_explainer__/timing", timing, methods=["POST"], include_in_schema=False
    )


def seed_home():
    """Standalone backend setup: refuse to replace any existing settings."""
    require_environment()
    settings = Path(os.environ["DEEPTUTOR_HOME"]) / "data" / "user" / "settings"
    settings.mkdir(parents=True, exist_ok=False)
    catalog = json.loads(
        (
            Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "ci_model_catalog.json"
        ).read_text(encoding="utf-8")
    )
    catalog["services"]["tts"] = {
        "active_profile_id": "e2e-media",
        "active_model_id": "e2e-media-model",
        "profiles": [
            {
                "id": "e2e-media",
                "name": "Scripted native-media fixture",
                "binding": "custom",
                "base_url": "http://127.0.0.1:"
                + os.environ["E2E_BACKEND_PORT"]
                + "/__fixture_audio",
                "api_key": "",
                "models": [
                    {
                        "id": "e2e-media-model",
                        "model": "e2e-silent-pcm",
                        "voice": "fixture",
                        "response_format": "wav",
                    }
                ],
            }
        ],
    }
    (settings / "main.yaml").write_text(
        "system:\n  language: en\nlogging:\n  level: WARNING\n", encoding="utf-8"
    )
    (settings / "model_catalog.json").write_text(json.dumps(catalog), encoding="utf-8")


if __name__ == "__main__":
    # The launcher is the only entry point; imports do not install the fixture.
    require_environment()
    if sys.argv[1:] not in ([], ["--seed"]):
        raise SystemExit("Only --seed (fresh standalone home) is supported")
    if sys.argv[1:] == ["--seed"]:
        seed_home()
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    import uvicorn

    from deeptutor.api.main import app
    from deeptutor.services.config import runtime_settings

    install(app)
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=int(os.environ["E2E_BACKEND_PORT"]),
        timeout_keep_alive=runtime_settings.HTTP_KEEP_ALIVE_TIMEOUT,
    )
