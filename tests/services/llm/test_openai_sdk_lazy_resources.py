"""Cold SDK resource imports must not stall unrelated work on the server loop."""

from __future__ import annotations

import asyncio
from copy import deepcopy
import threading
from types import SimpleNamespace
from typing import Any

import pytest

from deeptutor.services.llm.provider_core import azure_openai_provider as azure_mod
from deeptutor.services.llm.provider_core import github_copilot_provider as copilot_mod
from deeptutor.services.llm.provider_core import openai_compat_provider as compat_mod


class LazyClient:
    def __init__(self, *, responses: bool) -> None:
        self.responses_api = responses
        self.entered = threading.Event()
        self.release = threading.Event()
        self.lookup_threads: list[int] = []
        self.calls: list[tuple[int, dict[str, Any]]] = []

    def lookup(self, value: Any) -> Any:
        self.lookup_threads.append(threading.get_ident())
        self.entered.set()
        if not self.release.wait(5):
            raise RuntimeError("Test did not release the lazy SDK resource")
        return value

    @property
    def chat(self) -> Any:
        client = self

        class Chat:
            @property
            def completions(self) -> Any:
                return client.lookup(Resource())

        class Resource:
            @property
            def create(self) -> Any:
                return client.lookup(client.create)

        return self.lookup(Chat())

    @property
    def responses(self) -> Any:
        assert self.responses_api, "Chat-only requests must not open the Responses resource"
        client = self

        class Resource:
            @property
            def create(self) -> Any:
                return client.lookup(client.responses_create)

        return self.lookup(Resource())

    async def responses_create(self, **kwargs: Any) -> Any:
        return await self.create(**kwargs)

    async def create(self, **kwargs: Any) -> Any:
        self.calls.append((threading.get_ident(), kwargs))
        if kwargs.get("stream"):
            return self.stream()
        if self.responses_api:
            return {
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "status": "completed",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "answer"}],
                    }
                ],
            }
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="answer", tool_calls=None), finish_reason="stop"
                )
            ],
            usage=None,
        )

    async def stream(self):
        if self.responses_api:
            yield SimpleNamespace(type="response.output_text.delta", delta="answer")
            yield SimpleNamespace(
                type="response.completed", response=SimpleNamespace(status="completed")
            )
        else:
            yield SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        delta=SimpleNamespace(content="answer", tool_calls=None),
                        finish_reason="stop",
                    )
                ],
                usage=None,
            )


def provider(monkeypatch: pytest.MonkeyPatch, transport: str, client: LazyClient):
    if transport == "azure":
        monkeypatch.setattr(azure_mod, "AsyncOpenAI", lambda **_kwargs: client)
        return azure_mod.AzureOpenAIProvider(
            api_key="test-key",
            api_base="https://azure.example",
            default_model="test-model",
        )
    monkeypatch.setattr(compat_mod, "AsyncOpenAI", lambda **_kwargs: client)
    if transport == "copilot_chat":
        # Exercise the real inherited dispatch and override, without constructing
        # credential storage or invoking the device-login/token exchange path.
        runtime = copilot_mod.GitHubCopilotProvider.__new__(copilot_mod.GitHubCopilotProvider)
        compat_mod.OpenAICompatProvider.__init__(
            runtime,
            api_key="test-key",
            api_base="https://gateway.example/v1",
            default_model="test-model",
            configure_env=False,
            wire_api="chat_completions",
        )
        runtime._models = {"test-model": SimpleNamespace(supported_endpoints=["/chat/completions"])}

        async def no_auth() -> None:
            pass

        monkeypatch.setattr(runtime, "_ensure_api_key", no_auth)
        return runtime
    return compat_mod.OpenAICompatProvider(
        api_key="test-key",
        api_base="https://gateway.example/v1",
        default_model="test-model",
        configure_env=False,
        wire_api=transport,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", ["chat_completions", "responses", "azure", "copilot_chat"])
@pytest.mark.parametrize("streaming", [False, True])
async def test_cold_resource_lookup_keeps_loop_responsive_and_request_on_loop(
    monkeypatch: pytest.MonkeyPatch,
    transport: str,
    streaming: bool,
) -> None:
    client = LazyClient(responses=transport in {"responses", "azure"})
    runtime = provider(monkeypatch, transport, client)
    loop_thread = threading.get_ident()
    heartbeat = threading.Event()
    observed: list[bool] = []

    def watchdog() -> None:
        if client.entered.wait(5):
            observed.append(heartbeat.wait(1))
        client.release.set()

    watcher = threading.Thread(target=watchdog, daemon=True)
    watcher.start()

    async def health_heartbeat() -> None:
        while not client.entered.is_set():
            await asyncio.sleep(0)
        heartbeat.set()

    health = asyncio.create_task(health_heartbeat())
    deltas: list[str] = []

    async def on_delta(text: str) -> None:
        deltas.append(text)

    try:
        invoke = runtime.chat_stream if streaming else runtime.chat
        kwargs = {"on_content_delta": on_delta} if streaming else {}
        result = await invoke(
            [{"role": "user", "content": "question"}],
            max_tokens=41,
            temperature=0.2,
            metadata={"fixture": "preserved"},
            **kwargs,
        )
        await asyncio.wait_for(health, 5)
    finally:
        client.release.set()
        health.cancel()
        watcher.join(2)

    assert observed == [True], "Lazy SDK lookup blocked the concurrent loop heartbeat"
    assert client.lookup_threads and all(thread != loop_thread for thread in client.lookup_threads)
    assert result.content == "answer"
    assert result.finish_reason == "stop"
    assert len(client.calls) == 1
    request_thread, request = client.calls[0]
    assert request_thread == loop_thread
    assert request["model"] == "test-model"
    assert request["metadata"] == {"fixture": "preserved"}
    assert request.get("max_tokens", request.get("max_output_tokens")) == 41
    assert bool(request.get("stream")) is streaming
    if streaming:
        assert deltas == ["answer"]


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", ["chat_completions", "responses", "azure", "copilot_chat"])
async def test_cancellation_during_resource_lookup_never_starts_request(
    monkeypatch: pytest.MonkeyPatch,
    transport: str,
) -> None:
    client = LazyClient(responses=transport in {"responses", "azure"})
    runtime = provider(monkeypatch, transport, client)
    watchdog = threading.Timer(1, client.release.set)
    watchdog.start()
    request = asyncio.create_task(runtime.chat([{"role": "user", "content": "question"}]))
    try:
        while not client.entered.is_set():
            await asyncio.sleep(0)
        assert not client.release.is_set()
        request.cancel()
        with pytest.raises(asyncio.CancelledError):
            await request
        assert not client.release.is_set()
        assert client.calls == []
    finally:
        client.release.set()
        watchdog.cancel()
        await asyncio.gather(request, return_exceptions=True)


@pytest.mark.asyncio
@pytest.mark.parametrize("streaming", [False, True])
async def test_concurrent_copilot_cold_wrappers_preserve_responses_normalization(
    monkeypatch: pytest.MonkeyPatch,
    streaming: bool,
) -> None:
    class RacingClient(LazyClient):
        def __init__(self) -> None:
            super().__init__(responses=True)
            self.barrier = threading.Barrier(2)
            self.first_cached = threading.Event()
            self.second_cached = threading.Event()
            self.guard = threading.Lock()
            self.wrappers: list[Any] = []
            self.cached: Any = None
            self.request_wrappers: list[Any] = []

        @property
        def responses(self) -> Any:
            if self.cached is not None:
                return self.cached
            client = self

            class Resource:
                async def create(self, **kwargs: Any) -> Any:
                    client.request_wrappers.append(self)
                    return await client.create(**kwargs)

            resource = Resource()
            with self.guard:
                index = len(self.wrappers)
                self.wrappers.append(resource)
                self.lookup_threads.append(threading.get_ident())
            # Model Python 3.12's unlocked cached_property: both calls enter
            # cold, return different wrappers, and the second wrapper is cached.
            self.barrier.wait(5)
            if index == 0:
                self.cached = resource
                self.first_cached.set()
                if not self.second_cached.wait(5):
                    raise RuntimeError("Second cold resource did not initialize")
            else:
                if not self.first_cached.wait(5):
                    raise RuntimeError("First cold resource did not initialize")
                self.cached = resource
                self.second_cached.set()
            return resource

    client = RacingClient()
    runtime = provider(monkeypatch, "copilot_chat", client)
    runtime._models = {"test-model": SimpleNamespace(supported_endpoints=["/responses"])}
    items = [
        {
            "type": "message",
            "role": "assistant",
            "id": "message-id",
            "status": "completed",
            "content": [{"type": "output_text", "text": "prior answer"}],
        },
        {"type": "reasoning", "id": "reasoning-id", "status": None, "summary": []},
        {
            "type": "function_call",
            "id": "function-id",
            "call_id": "call-id",
            "name": "lookup",
            "status": "completed",
            "arguments": '{"status":"keep nested argument"}',
        },
    ]
    original = deepcopy(items)
    method = runtime.chat_stream if streaming else runtime.chat
    results = await asyncio.wait_for(
        asyncio.gather(
            *(
                method(
                    [{"role": "user", "content": "question"}],
                    input=items,
                    extra_body={"input": items},
                )
                for _ in range(2)
            )
        ),
        10,
    )

    assert all(result.content == "answer" for result in results)
    assert len(client.wrappers) == 2
    assert {id(wrapper) for wrapper in client.request_wrappers} == {
        id(wrapper) for wrapper in client.wrappers
    }
    assert all(thread != threading.get_ident() for thread in client.lookup_threads)
    assert len(client.calls) == 2
    for thread, request in client.calls:
        assert thread == threading.get_ident()
        for normalized in (request["input"], request["extra_body"]["input"]):
            assert "id" not in normalized[0] and "status" not in normalized[0]
            assert "status" not in normalized[1]
            assert normalized[1]["id"] == "reasoning-id"
            assert normalized[2] == original[2]
    assert items == original
