"""Approved-route Azure calls use isolated providers, never personal settings."""

from __future__ import annotations

import asyncio
from collections import Counter
import json

import httpx
import pytest

from deeptutor.institution import tutor
from deeptutor.institution.errors import InstitutionError
from deeptutor.institution.llm_routes import LlmRoute
from deeptutor.services.llm.provider_core.base import LLMResponse

from .conftest import stub_route


def route(**overrides):
    return LlmRoute.model_validate(
        {
            **stub_route("approved-chat", "chat"),
            "provider": "azure_openai",
            "model": "gpt-4.1-mini",
            "base_url": "https://route-resource.openai.azure.com",
            **overrides,
        }
    )


class Provider:
    def __init__(self):
        self.closed = False
        self.completed = False
        self.response = LLMResponse(
            "Hello, learner.",
            usage={"prompt_tokens": 17, "completion_tokens": 4},
            reported_finish_reason="stop",
        )
        self.failure = None
        self.delay = 0
        self.pause_after_first = False

    async def chat_stream(self, *, on_content_delta, **kwargs):
        if self.failure:
            raise self.failure
        await asyncio.sleep(self.delay)
        if self.response.finish_reason != "error":
            await on_content_delta("Hello, ")
            if self.pause_after_first:
                await asyncio.Event().wait()
            await on_content_delta("learner.")
        self.completed = True
        return self.response

    async def chat(self, **kwargs):
        if self.failure:
            raise self.failure
        await asyncio.sleep(self.delay)
        return self.response

    async def aclose(self):
        self.closed = True


@pytest.fixture
def isolated_provider(monkeypatch):
    import openai

    from deeptutor.multi_user import context, missing_user
    from deeptutor.services.llm import provider_factory

    provider, configs = Provider(), []

    def build(config):
        configs.append(config)
        return provider

    def raw_sdk_forbidden(*args, **kwargs):
        raise AssertionError("approved routes must use the isolated application provider")

    monkeypatch.setattr(provider_factory, "build_isolated_provider", build)
    monkeypatch.setattr(openai, "OpenAI", raw_sdk_forbidden)
    monkeypatch.setattr(missing_user, "_fail_closed", True)
    monkeypatch.setattr(missing_user, "_counts", Counter())
    monkeypatch.setattr(
        context, "_current_user", context.ContextVar("no-personal-user", default=None)
    )
    return provider, configs


def test_azure_route_keeps_version_and_bounded_timeout_metadata():
    configured = route(api_version="2025-04-01-preview", request_timeout_seconds=30)
    assert configured.api_version == "2025-04-01-preview"
    assert configured.request_timeout_seconds == 30
    assert configured.max_output_tokens == 2048


@pytest.mark.parametrize(
    "metadata",
    [
        {"max_output_tokens": 0},
        {"max_output_tokens": 8193},
        {"request_timeout_seconds": 0},
        {"request_timeout_seconds": 601},
    ],
)
def test_route_rejects_unbounded_request_metadata(metadata):
    with pytest.raises(ValueError):
        route(**metadata)


@pytest.mark.parametrize("provider_name", ["azure_openai", "openai", "custom"])
def test_stream_is_pinned_to_route_and_records_provider_usage(isolated_provider, provider_name):
    from deeptutor.multi_user.context import get_current_user_or_none
    from deeptutor.multi_user.missing_user import context_fallback_total

    provider, configs = isolated_provider
    configured = route(provider=provider_name)
    parts = list(tutor.ChatClient(configured).stream([{"role": "user", "content": "Hello"}]))
    assert parts[:-1] == ["Hello, ", "learner."]
    assert parts[-1] == tutor.StreamResult("Hello, learner.", 17, 4)
    assert configs[0].provider_name == provider_name
    assert configs[0].model == "gpt-4.1-mini"
    assert configs[0].api_key == "test-only-route-key"
    assert configs[0].base_url == "https://route-resource.openai.azure.com"
    assert provider.closed
    assert get_current_user_or_none() is None
    assert context_fallback_total() == 0


def test_evaluation_json_uses_same_pinned_provider_and_usage(isolated_provider):
    provider, configs = isolated_provider
    provider.response = LLMResponse(
        '{"feedback":"Try another example."}',
        usage={"prompt_tokens": 23, "completion_tokens": 8},
        reported_finish_reason="stop",
    )
    result = tutor.ChatClient(route(api_version="2025-04-01-preview")).complete_json(
        [
            {"role": "user", "content": "Return feedback as JSON."},
        ]
    )
    assert result == ({"feedback": "Try another example."}, 23, 8)
    assert configs[0].api_version == "2025-04-01-preview"
    assert provider.closed


@pytest.mark.parametrize("method", ["stream", "complete_json"])
@pytest.mark.parametrize("mode", ["exception", "institution_error", "error_response", "truncated"])
def test_provider_failures_never_escape_as_secret_text_or_success(isolated_provider, method, mode):
    provider, _ = isolated_provider
    secret = "provider-sensitive-key-and-endpoint"
    if mode == "exception":
        provider.failure = RuntimeError(secret)
    elif mode == "institution_error":
        provider.failure = InstitutionError(secret)
    else:
        provider.response = LLMResponse(
            secret, finish_reason="error" if mode == "error_response" else "length"
        )
    client = tutor.ChatClient(route())
    with pytest.raises(InstitutionError) as error:
        result = getattr(client, method)([{"role": "user", "content": "Hi"}])
        if method == "stream":
            list(result)
    assert secret not in str(error.value)
    assert provider.closed


@pytest.mark.parametrize("method", ["stream", "complete_json"])
def test_provider_deadline_is_bounded_and_closes_client(isolated_provider, method):
    provider, _ = isolated_provider
    provider.delay = 5
    client = tutor.ChatClient(route(request_timeout_seconds=0.02))
    with pytest.raises(InstitutionError) as error:
        result = getattr(client, method)([{"role": "user", "content": "Hi"}])
        if method == "stream":
            list(result)
    assert error.value.code == "llm.timeout"
    assert provider.closed


def test_stream_yields_before_completion_and_cancellation_closes_provider(isolated_provider):
    provider, _ = isolated_provider
    provider.pause_after_first = True
    stream = tutor.ChatClient(route()).stream([{"role": "user", "content": "Hi"}])
    assert next(stream) == "Hello, "
    assert not provider.completed
    stream.close()
    assert provider.closed


@pytest.mark.parametrize("content", ["private-invalid-json", "[]", "null"])
def test_evaluation_rejects_malformed_or_nonobject_json_without_echo(isolated_provider, content):
    provider, _ = isolated_provider
    provider.response = LLMResponse(content, reported_finish_reason="stop")
    with pytest.raises(InstitutionError) as error:
        tutor.ChatClient(route()).complete_json([{"role": "user", "content": "JSON"}])
    assert content not in str(error.value)
    assert provider.closed


@pytest.mark.parametrize(
    "provider_name", ["openai_codex", "codebuddy", "github_copilot", "unregistered-vendor"]
)
def test_route_cannot_use_individual_login_or_unknown_provider(isolated_provider, provider_name):
    with pytest.raises(InstitutionError):
        list(
            tutor.ChatClient(route(provider=provider_name)).stream(
                [{"role": "user", "content": "Hi"}]
            )
        )


def test_route_does_not_accept_inline_credentials():
    with pytest.raises(ValueError) as error:
        route(credential_ref="inline-secret-must-be-hidden")
    assert "inline-secret-must-be-hidden" not in str(error.value)


@pytest.mark.parametrize("method", ["stream", "complete_json"])
def test_missing_terminal_evidence_is_never_success(isolated_provider, method):
    provider, _ = isolated_provider
    provider.response = LLMResponse(
        '{"ok":true}', finish_reason="stop", reported_finish_reason=None
    )
    client = tutor.ChatClient(route())
    with pytest.raises(InstitutionError) as error:
        result = getattr(client, method)([{"role": "user", "content": "JSON"}])
        if method == "stream":
            list(result)
    assert error.value.code == "llm.incomplete"
    assert provider.closed


@pytest.mark.parametrize(
    "usage,want",
    [
        ({"prompt_tokens": 0, "completion_tokens": 0}, (0, 0)),
        ({"prompt_tokens": -1, "completion_tokens": -2}, (1, 3)),
    ],
)
def test_usage_preserves_explicit_zero_and_rejects_negative_receipts(
    isolated_provider, usage, want
):
    provider, _ = isolated_provider
    provider.response.usage = usage
    receipt = list(tutor.ChatClient(route()).stream([{"role": "user", "content": "Hello"}]))[-1]
    assert (receipt.prompt_tokens, receipt.completion_tokens) == want


@pytest.mark.parametrize("method", ["stream", "complete_json"])
def test_real_azure_provider_builds_responses_wire_request(monkeypatch, method):
    from deeptutor.services.llm.provider_core import azure_openai_provider as azure

    requests = []

    def handler(request):
        requests.append(request)
        body = json.loads(request.content)
        assert request.url.path == "/openai/v1/responses"
        assert "api-version" not in request.url.params
        assert request.headers["api-key"] == "test-only-route-key"
        assert body["model"] == "gpt-4.1-mini"
        assert body["max_output_tokens"] == 73
        assert body["store"] is False
        payload = {
            "id": "response-test",
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": '{"ok":true}'}],
                }
            ],
            "usage": {"input_tokens": 11, "output_tokens": 5, "total_tokens": 16},
        }
        if method == "stream":
            events = [
                {"type": "response.output_text.delta", "delta": '{"ok":true}'},
                {"type": "response.completed", "response": payload},
            ]
            return httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                text="".join(f"data: {json.dumps(event)}\n\n" for event in events),
            )
        assert body["text"]["format"] == {"type": "json_object"}
        if "json" not in json.dumps(body["input"]).lower():
            return httpx.Response(
                400, json={"error": {"message": "JSON mode requires JSON in input"}}
            )
        return httpx.Response(200, json=payload)

    monkeypatch.setattr(
        azure,
        "openai_client_kwargs",
        lambda: {
            "http_client": httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        },
    )
    client = tutor.ChatClient(route(api_version="2025-04-01-preview", max_output_tokens=73))
    if method == "stream":
        receipt = list(client.stream([{"role": "user", "content": "Return JSON."}]))[-1]
        assert receipt == tutor.StreamResult('{"ok":true}', 11, 5)
    else:
        assert client.complete_json(
            [
                {"role": "system", "content": "Return JSON."},
                {"role": "user", "content": '{"ok":true}'},
            ]
        ) == (
            {"ok": True},
            11,
            5,
        )
    assert len(requests) == 1


@pytest.mark.parametrize("method", ["stream", "complete_json"])
def test_legacy_openai_route_keeps_chat_completions_wire_and_isolation(monkeypatch, method):
    import os

    from deeptutor.services.llm.provider_core import openai_compat_provider as compat

    clients = []
    original_kwargs = compat.openai_sdk_client_kwargs
    monkeypatch.setenv("OPENAI_API_KEY", "test-ambient-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://ambient.example/v1")

    def handler(request):
        assert request.url.host == "approved.example"
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer test-only-route-key"
        body = json.loads(request.content)
        assert body.get("max_completion_tokens", body.get("max_tokens")) == 73
        usage = {"prompt_tokens": 11, "completion_tokens": 5, "total_tokens": 16}
        if method == "stream":
            chunks = [
                {
                    "id": "test-chat",
                    "choices": [
                        {"index": 0, "delta": {"content": '{"ok":true}'}, "finish_reason": "stop"}
                    ],
                    "usage": usage,
                }
            ]
            return httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                text="".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks),
            )
        assert body["response_format"] == {"type": "json_object"}
        return httpx.Response(
            200,
            json={
                "id": "test-chat",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": '{"ok":true}'},
                        "finish_reason": "stop",
                    }
                ],
                "usage": usage,
            },
        )

    def kwargs(**values):
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        clients.append(client)
        return {**original_kwargs(**values), "http_client": client}

    monkeypatch.setattr(compat, "openai_sdk_client_kwargs", kwargs)
    client = tutor.ChatClient(
        route(provider="openai", base_url="https://approved.example/v1", max_output_tokens=73)
    )
    if method == "stream":
        assert list(client.stream([{"role": "user", "content": "JSON"}]))[-1] == tutor.StreamResult(
            '{"ok":true}', 11, 5
        )
    else:
        assert client.complete_json([{"role": "user", "content": "JSON"}]) == ({"ok": True}, 11, 5)
    assert clients and all(client.is_closed for client in clients)
    assert os.environ["OPENAI_API_KEY"] == "test-ambient-key"
    assert os.environ["OPENAI_BASE_URL"] == "https://ambient.example/v1"


def test_sync_stream_can_advance_in_different_worker_threads(isolated_provider):
    from concurrent.futures import ThreadPoolExecutor

    stream = tutor.ChatClient(route()).stream([{"role": "user", "content": "Hi"}])
    with ThreadPoolExecutor(max_workers=1) as first, ThreadPoolExecutor(max_workers=1) as second:
        assert first.submit(next, stream).result() == "Hello, "
        assert second.submit(next, stream).result() == "learner."
        assert first.submit(next, stream).result() == tutor.StreamResult("Hello, learner.", 17, 4)
        assert second.submit(next, stream, None).result() is None
    assert isolated_provider[0].closed
