"""Strict receipts distinguish provider terminal evidence from legacy defaults."""

from types import SimpleNamespace as NS

import pytest


@pytest.mark.parametrize("reason", ["stop", "length", None, "unknown"])
def test_chat_and_assembled_chunks_preserve_actual_finish(reason):
    from deeptutor.services.llm.provider_core.openai_compat_provider import OpenAICompatProvider

    provider = OpenAICompatProvider.__new__(OpenAICompatProvider)
    message = NS(content="spoken", tool_calls=[], reasoning_content=None)
    parsed = provider._parse(NS(choices=[NS(message=message, finish_reason=reason)]))
    assert parsed.reported_finish_reason == reason
    chunk = NS(choices=[NS(delta=message, finish_reason=reason)])
    assert provider._parse_chunks([chunk]).reported_finish_reason == reason


@pytest.mark.parametrize(
    "reason,expected",
    [("end_turn", "stop"), ("max_tokens", "length"), (None, None), ("unknown", "unknown")],
)
def test_anthropic_preserves_only_reported_stop_reason(reason, expected):
    from deeptutor.services.llm.provider_core.anthropic_provider import AnthropicProvider

    response = NS(content=[NS(type="text", text="spoken")], stop_reason=reason, usage=None)
    assert AnthropicProvider._parse_response(response).reported_finish_reason == expected


@pytest.mark.parametrize(
    "status,expected",
    [("completed", "stop"), ("incomplete", "length"), (None, ""), ("unknown", "unknown")],
)
def test_native_responses_and_azure_shared_parser_preserve_status(status, expected):
    from deeptutor.services.llm.provider_core.openai_responses.parsing import parse_response_output

    response = {
        "status": status,
        "output": [{"type": "message", "content": [{"type": "output_text", "text": "spoken"}]}],
    }
    assert parse_response_output(response).reported_finish_reason == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "terminal,expected",
    [("response.completed", "stop"), ("response.incomplete", "length"), (None, None)],
)
async def test_responses_sdk_stream_does_not_invent_terminal_evidence(terminal, expected):
    from deeptutor.services.llm.provider_core.openai_responses.parsing import consume_sdk_stream

    async def events():
        yield NS(type="response.output_text.delta", delta="spoken")
        if terminal:
            yield NS(type=terminal, response=NS(status=None))

    evidence = {}
    content, _, _, _, _ = await consume_sdk_stream(events(), terminal_evidence=evidence)
    assert content == "spoken"
    assert evidence.get("finish_reason") == expected
