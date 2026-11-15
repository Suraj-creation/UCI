"""Synchronous cohort client over isolated, explicitly configured app providers.

The route is the entire configuration authority. No personal model selection,
scope or shared provider pool is installed for these calls.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass
import json
from typing import Any

from .errors import InstitutionError
from .llm_routes import LlmRoute


@dataclass
class StreamResult:
    text: str
    prompt_tokens: int
    completion_tokens: int


class _ClientError(InstitutionError):
    """Only adapter-authored safe errors may cross the provider boundary."""


def _failure(code: str = "llm.failed") -> InstitutionError:
    message = (
        "The model request timed out. Try again."
        if code == "llm.timeout"
        else "The model could not complete this request. Try again."
    )
    return _ClientError(message, code=code, status=504 if code == "llm.timeout" else 502)


def _usage(response, messages, text: str) -> tuple[int, int]:
    usage = response.usage or {}
    prompt = usage.get("prompt_tokens")
    completion = usage.get("completion_tokens")
    return (
        prompt
        if type(prompt) is int and prompt >= 0
        else max(1, sum(len(m.get("content") or "") for m in messages) // 4),
        completion if type(completion) is int and completion >= 0 else max(1, len(text) // 4),
    )


async def _close(provider) -> None:
    if provider is not None:
        with suppress(Exception):
            await asyncio.wait_for(provider.aclose(), timeout=5)


class ChatClient:
    """One approved route, one isolated provider and event loop per call."""

    def __init__(self, route: LlmRoute) -> None:
        self.route = route

    def _provider(self):
        from deeptutor.services.llm.config import LLMConfig
        from deeptutor.services.llm.provider_factory import build_isolated_provider
        from deeptutor.services.provider_registry import find_by_name

        from .settings import resolve_ref

        spec = find_by_name(self.route.provider)
        if spec is None or spec.is_oauth or spec.backend not in {"openai_compat", "azure_openai"}:
            raise _failure("llm.configuration")
        credential = resolve_ref(self.route.credential_ref, field="credential_ref")
        if not isinstance(credential, str) or not credential.strip():
            raise _failure("llm.configuration")
        endpoint = self.route.base_url or spec.default_api_base
        if not endpoint:
            raise _failure("llm.configuration")
        config = LLMConfig(
            model=self.route.model,
            api_key=credential,
            binding=spec.name,
            provider_name=spec.name,
            base_url=endpoint,
            api_version=self.route.api_version or None,
            api_format=self.route.api_format,
            max_tokens=self.route.max_output_tokens,
        )
        return build_isolated_provider(config)

    async def _stream(self, messages, queue) -> None:
        provider = None
        chunks: list[str] = []

        async def emit(text: str) -> None:
            if text:
                chunks.append(text)
                await queue.put(text)

        try:
            provider = self._provider()
            async with asyncio.timeout(self.route.request_timeout_seconds):
                response = await provider.chat_stream(
                    messages=messages,
                    model=self.route.model,
                    max_tokens=self.route.max_output_tokens,
                    on_content_delta=emit,
                )
            if response.finish_reason != "stop":
                raise _failure(
                    "llm.incomplete" if response.finish_reason == "length" else "llm.failed"
                )
            if response.reported_finish_reason != "stop":
                raise _failure("llm.incomplete")
            if not chunks and response.content and response.content != response.reasoning_content:
                await emit(response.content)
            text = "".join(chunks)
            if not text.strip():
                raise _failure("llm.empty")
            prompt, completion = _usage(response, messages, text)
            outcome = StreamResult(text, prompt, completion)
        except TimeoutError:
            outcome = _failure("llm.timeout")
        except _ClientError as exc:
            outcome = exc
        except Exception:
            outcome = _failure()
        finally:
            await _close(provider)
        await queue.put(outcome)
        await queue.put(None)

    def stream(self, messages: list[dict[str, str]]) -> Iterator[str | StreamResult]:
        # A private loop survives successive sync-generator advances, including
        # Starlette advances in different worker threads. Bounded backpressure
        # keeps a slow/disconnected reader from accumulating an entire response.
        with asyncio.Runner() as runner:
            queue: asyncio.Queue = asyncio.Queue(maxsize=16)

            async def start():
                return asyncio.create_task(self._stream(messages, queue))

            task = runner.run(start())

            async def finish():
                await task

            while True:
                item = runner.run(queue.get())
                if item is None:
                    runner.run(finish())
                    return
                if isinstance(item, InstitutionError):
                    raise item from None
                yield item
            # Runner.close cancels any producer still running when this
            # generator is closed and waits for its provider cleanup.

    async def _complete_json(self, messages) -> tuple[dict[str, Any], int, int]:
        from deeptutor.services.provider_registry import find_by_name

        provider = None
        try:
            provider = self._provider()
            spec = find_by_name(self.route.provider)
            responses = (
                spec.backend == "azure_openai"
                or self.route.api_format == "openai_responses"
                or (spec.name == "openai" and bool(self.route.api_version))
            )
            json_format = (
                {"text": {"format": {"type": "json_object"}}}
                if responses
                else {"response_format": {"type": "json_object"}}
            )
            # Azure validates JSON mode against Responses input, excluding the
            # system instructions. Keep the directive in a copied user message
            # so JSON-only payloads work without mutating the caller's history.
            request_messages = [dict(message) for message in messages]
            for message in reversed(request_messages):
                if message.get("role") == "user":
                    message["content"] = "Return only a JSON object.\n\n" + (
                        message.get("content") or ""
                    )
                    break
            else:
                request_messages.append({"role": "user", "content": "Return only a JSON object."})
            async with asyncio.timeout(self.route.request_timeout_seconds):
                response = await provider.chat(
                    messages=request_messages,
                    model=self.route.model,
                    max_tokens=self.route.max_output_tokens,
                    **json_format,
                )
            if response.finish_reason != "stop":
                raise _failure(
                    "llm.incomplete" if response.finish_reason == "length" else "llm.failed"
                )
            if response.reported_finish_reason != "stop":
                raise _failure("llm.incomplete")
            content = response.content or ""
            parsed = json.loads(content)
            if not isinstance(parsed, dict):
                raise _failure("llm.invalid_response")
            prompt, completion = _usage(response, request_messages, content)
            return parsed, prompt, completion
        except TimeoutError:
            raise _failure("llm.timeout") from None
        except _ClientError:
            raise
        except Exception:
            raise _failure() from None
        finally:
            await _close(provider)

    def complete_json(self, messages: list[dict[str, str]]) -> tuple[dict[str, Any], int, int]:
        with asyncio.Runner() as runner:
            return runner.run(self._complete_json(messages))
