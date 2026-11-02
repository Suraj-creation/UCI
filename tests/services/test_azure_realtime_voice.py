"""Text-only Azure speech must finish verbatim before returning any audio."""

import asyncio
import base64
import io
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock
import wave

import pytest

from deeptutor.services.config.provider_runtime import resolve_tts_runtime_config
from deeptutor.services.voice.adapters import azure_realtime, get_tts_adapter
from deeptutor.services.voice.base import VoiceProviderError
from deeptutor.services.voice.config import TTSConfig


def test_explicit_azure_realtime_profile_resolves_to_output_only_adapter():
    catalog = {
        "services": {
            "tts": {
                "active_profile_id": "azure",
                "active_model_id": "voice",
                "profiles": [
                    {
                        "id": "azure",
                        "binding": "azure_realtime",
                        "api_key": "test-key",
                        "base_url": "https://example.openai.azure.com/",
                        "models": [
                            {
                                "id": "voice",
                                "model": "gpt-realtime",
                                "voice": "alloy",
                                "response_format": "wav",
                            }
                        ],
                    }
                ],
            }
        }
    }
    config = resolve_tts_runtime_config(catalog)
    assert config.adapter == "azure_realtime"
    assert type(get_tts_adapter(config.adapter)).__name__ == "AzureRealtimeTTSAdapter"


def fake_provider(monkeypatch, failure=None):
    texts = []

    async def item_create(*, item):
        texts.append(item["content"][0]["text"])

    class Connection:
        session = NS(update=AsyncMock())
        conversation = NS(item=NS(create=AsyncMock(side_effect=item_create)))
        response = NS(create=AsyncMock())

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        def __aiter__(self):
            async def events():
                if failure == "cancelled":
                    raise asyncio.CancelledError()
                if failure == "provider":
                    raise RuntimeError("private-provider-body-with-test-key")
                if failure != "empty":
                    yield NS(
                        type="response.output_audio.delta",
                        delta="!!!!"
                        if failure == "base64"
                        else base64.b64encode(b"\x00\x01" * 2400).decode(),
                    )
                words = "Different words." if failure == "transcript" else texts[-1]
                yield NS(type="response.output_audio_transcript.delta", delta=words)
                if failure != "disconnect":
                    yield NS(
                        type="response.done",
                        response=NS(
                            status="incomplete" if failure == "incomplete" else "completed",
                            output=[NS(content=[NS(transcript=words)])],
                        ),
                    )

            return events()

    connection = Connection()
    client = NS(realtime=NS(connect=Mock(return_value=connection)), close=AsyncMock())
    monkeypatch.setattr(azure_realtime, "AsyncOpenAI", Mock(return_value=client))
    return client, connection, texts


def speech_config():
    return TTSConfig(
        model="gpt-realtime",
        provider_name="azure_realtime",
        adapter="azure_realtime",
        base_url="https://example.openai.azure.com/",
        api_key="test-key",
        voice="alloy",
        response_format="wav",
    )


@pytest.mark.asyncio
async def test_text_only_synthesis_preserves_all_chunks_and_returns_one_wave(monkeypatch):
    client, connection, texts = fake_provider(monkeypatch)
    text = "One half is equal to two quarters. " * 30
    audio, media = await get_tts_adapter("azure_realtime").synthesize(text, speech_config())
    assert media == "audio/wav"
    assert "".join(texts) == text
    assert len(texts) > 1 and all(len(part) <= 300 for part in texts)
    session = connection.session.update.await_args.kwargs["session"]
    assert session["output_modalities"] == ["audio"]
    assert "input" not in session["audio"]
    for call in connection.conversation.item.create.await_args_list:
        assert [part["type"] for part in call.kwargs["item"]["content"]] == ["input_text"]
    with wave.open(io.BytesIO(audio)) as clip:
        assert clip.getframerate() == 24000
        assert clip.getnchannels() == 1
        assert clip.getnframes() == 2400 * len(texts)
    client.close.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure", ["transcript", "incomplete", "empty", "base64", "disconnect", "provider"]
)
async def test_unverified_or_failed_speech_never_returns_partial_audio(monkeypatch, failure):
    client, _, _ = fake_provider(monkeypatch, failure)
    with pytest.raises(VoiceProviderError) as error:
        await get_tts_adapter("azure_realtime").synthesize(
            "One half is equal to two quarters.", speech_config()
        )
    assert "private-provider-body" not in str(error.value)
    assert "test-key" not in str(error.value)
    client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_cancellation_closes_the_provider_connection_without_audio(monkeypatch):
    client, _, _ = fake_provider(monkeypatch, "cancelled")
    with pytest.raises(asyncio.CancelledError):
        await get_tts_adapter("azure_realtime").synthesize(
            "One half is equal to two quarters.", speech_config()
        )
    client.close.assert_awaited_once()
