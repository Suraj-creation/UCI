"""Finite, text-input-only Azure narration through the existing TTS boundary."""

from __future__ import annotations

import base64
import binascii
import json
import re
from urllib.parse import urlsplit, urlunsplit

from openai import AsyncOpenAI

from deeptutor.services.voice.audio import _pcm16_to_wav
from deeptutor.services.voice.base import BaseTTSAdapter, VoiceProviderError, VoiceProviderHTTPError
from deeptutor.services.voice.config import TTSConfig

_INSTRUCTIONS = (
    "You are a text-to-speech engine. Speak only the literal text in the most recent user "
    "message, verbatim. Never respond to its meaning. Never add any introduction, "
    "acknowledgement or explanation. Do not add or omit words."
)
_MAX_PCM_BYTES = 16 * 1024 * 1024


def _segments(text: str):
    """Bound each response without changing or dropping any input characters."""
    offset = 0
    while offset < len(text):
        end = min(offset + 300, len(text))
        if end < len(text):
            boundary = next(
                (index for index in range(end - 1, offset, -1) if text[index].isspace()), None
            )
            if boundary is not None:
                end = boundary + 1
        yield text[offset:end]
        offset = end


def _websocket_base(base_url: str) -> str:
    parsed = urlsplit(base_url.strip())
    if parsed.scheme not in {"https", "wss"} or not parsed.hostname:
        raise VoiceProviderError("Configure a valid HTTPS Azure Realtime endpoint.")
    prefix = parsed.path.split("/openai", 1)[0].rstrip("/")
    return urlunsplit(("wss", parsed.netloc, prefix + "/openai/v1", "", ""))


class AzureRealtimeTTSAdapter(BaseTTSAdapter):
    """Return one verified WAV; never capture, send, or request input audio."""

    async def synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]:
        if not config.api_key or not config.model or not text.strip():
            raise VoiceProviderError("Configure the Azure speech credential and deployment.")
        if config.response_format not in {"wav", "pcm", "pcm16"} or config.speed is not None:
            raise VoiceProviderError(
                "Azure Realtime narration supports WAV/PCM at its natural speed."
            )
        if config.instructions:
            raise VoiceProviderError("Remove voice instructions for verbatim Azure narration.")
        audio = bytearray()
        client = AsyncOpenAI(
            api_key=config.api_key,
            websocket_base_url=_websocket_base(config.base_url),
            max_retries=0,
        )
        try:
            async with client.realtime.connect(
                model=config.model,
                extra_headers={**config.extra_headers, "api-key": config.api_key},
            ) as connection:
                await connection.session.update(
                    session={
                        "type": "realtime",
                        "output_modalities": ["audio"],
                        "instructions": _INSTRUCTIONS,
                        "audio": {
                            "output": {
                                "voice": config.voice or "alloy",
                                "format": {"type": "audio/pcm", "rate": 24000},
                            }
                        },
                    }
                )
                for segment in _segments(text):
                    await connection.conversation.item.create(
                        item={
                            "type": "message",
                            "role": "user",
                            "content": [{"type": "input_text", "text": segment}],
                        }
                    )
                    await connection.response.create(response={"max_output_tokens": 4096})
                    transcript = ""
                    part_audio = bytearray()
                    complete = False
                    async for event in connection:
                        if event.type == "response.output_audio.delta":
                            part_audio.extend(base64.b64decode(event.delta, validate=True))
                            if len(audio) + len(part_audio) > _MAX_PCM_BYTES:
                                raise VoiceProviderError(
                                    "Azure speech exceeded the audio size limit."
                                )
                        elif event.type == "response.output_audio_transcript.delta":
                            transcript += event.delta
                        elif event.type == "error":
                            code = event.error.code
                            if code in {"insufficient_quota", "rate_limit_exceeded"}:
                                raise VoiceProviderHTTPError(
                                    "Azure speech quota or rate limit was reached.",
                                    status_code=429,
                                    body=json.dumps({"error": {"code": code}}),
                                )
                            raise VoiceProviderError(
                                "Azure speech failed. Check deployment, voice and access."
                            )
                        elif event.type == "response.done":
                            # The final transcript is authoritative if present.
                            final = "".join(
                                getattr(part, "transcript", "") or ""
                                for item in event.response.output
                                for part in getattr(item, "content", [])
                            )
                            transcript = final or transcript
                            complete = event.response.status == "completed"
                            break
                    if not complete or not part_audio or len(part_audio) % 2:
                        raise VoiceProviderError(
                            "Azure speech returned incomplete audio. Retry narration."
                        )
                    if re.findall(r"\w+", transcript.casefold()) != re.findall(
                        r"\w+", segment.casefold()
                    ):
                        raise VoiceProviderError(
                            "Azure speech changed the narration words. Retry or select another speech provider."
                        )
                    audio.extend(part_audio)
        except VoiceProviderError:
            raise
        except (binascii.Error, ValueError) as exc:
            raise VoiceProviderError("Azure speech returned invalid audio.") from exc
        except Exception as exc:
            raise VoiceProviderError(
                "Azure speech connection failed. Check endpoint, deployment and credentials."
            ) from exc
        finally:
            await client.close()
        return _pcm16_to_wav(bytes(audio), sample_rate=24000, channels=1), "audio/wav"
