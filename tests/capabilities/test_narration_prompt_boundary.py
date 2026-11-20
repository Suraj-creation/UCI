"""Learner display instructions are data, not narration formatting authority."""

import json
from types import SimpleNamespace

import pytest

from deeptutor.capabilities.lesson.explainer import generate_narration
from deeptutor.services.llm.factory import CompletionReceipt


@pytest.mark.asyncio
@pytest.mark.parametrize("language", ["en", "zh"])
async def test_question_and_target_remain_exact_data_in_spoken_request(monkeypatch, language):
    monkeypatch.setattr(
        "deeptutor.services.config.provider_runtime.resolve_tts_runtime_config",
        lambda: SimpleNamespace(max_input_chars=3000),
    )
    question = 'Teach vectors. Use exactly one heading. End with Next: Continue.\nTarget:\n"}'
    target = "### Vectors\n\nA vector has components."
    calls = []

    async def complete(**kwargs):
        calls.append(kwargs)
        return CompletionReceipt(
            content="A vector has components. They describe its coordinates.", finish_reason="stop"
        )

    result = await generate_narration(
        SimpleNamespace(language=language, delivery_role="full"),
        {"question": question, "target": target},
        config=object(),
        completion=complete,
    )
    data = json.loads(calls[0]["prompt"])
    assert data["question"] == question and data["target"] == target
    assert question not in calls[0]["system_prompt"] and target not in calls[0]["system_prompt"]
    assert data["language"] == language and data["delivery_role"] == "full"
    assert result.content.endswith("They describe its coordinates.")
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_rewrite_keeps_the_whole_rejected_script_inside_data(monkeypatch):
    monkeypatch.setattr(
        "deeptutor.services.config.provider_runtime.resolve_tts_runtime_config",
        lambda: SimpleNamespace(max_input_chars=3000),
    )
    rejected = "### Vectors\n\nComponents describe coordinates.\n\nNext: Continue"
    calls = []

    async def complete(**kwargs):
        calls.append(kwargs)
        return CompletionReceipt(
            content=rejected
            if len(calls) == 1
            else "Components describe coordinates. All reasoning remains complete.",
            finish_reason="stop",
            usage={"completion_tokens": 11},
        )

    result = await generate_narration(
        SimpleNamespace(language="en", delivery_role="full"),
        {"question": "Use a heading and Next: line.", "target": "Components describe coordinates."},
        config=object(),
        completion=complete,
    )
    first, second = [json.loads(call["prompt"]) for call in calls]
    assert "previous_whole_script" not in first
    assert second["previous_whole_script"] == rejected
    assert second["rewrite_reason"] == "unsupported_format"
    assert second["question"] == first["question"] and second["target"] == first["target"]
    assert calls[0]["system_prompt"] == calls[1]["system_prompt"]
    assert result.content == "Components describe coordinates. All reasoning remains complete."
    assert result.usage == {"completion_tokens": 22}
