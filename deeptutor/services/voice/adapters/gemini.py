"""Native Gemini speech synthesis and completed-clip transcription.

Gemini TTS models are not reachable through the OpenAI-compatible
``/audio/speech`` endpoint; they only speak the native ``generateContent``
API with ``responseModalities: ["AUDIO"]`` and a prebuilt voice name.
Protocol: https://ai.google.dev/gemini-api/docs/speech-generation
"""

from __future__ import annotations

import base64
import binascii
from typing import Any
from urllib.parse import urlsplit

import httpx

from deeptutor.services.voice.adapters.openai_compat import _raise_for_provider
from deeptutor.services.voice.audio import pcm_to_wav
from deeptutor.services.voice.base import (
    BaseSTTAdapter,
    BaseTTSAdapter,
    VoiceProviderError,
    VoiceProviderHTTPError,
    normalize_stt_content_type,
)
from deeptutor.services.voice.config import STTConfig, TTSConfig

# Gemini always answers with mono PCM16 at this rate, whatever format was asked.
GEMINI_TTS_SAMPLE_RATE = 24000
_GEMINI_API_HOST = "generativelanguage.googleapis.com"


def _model_id(model: str) -> str:
    """Normalize discovery (``models/gemini-...``) and gateway (``google/...``) ids."""
    stripped = (model or "").strip().strip("/")
    for prefix in ("models/", "google/"):
        if stripped.startswith(prefix):
            stripped = stripped[len(prefix) :]
    if not stripped:
        raise VoiceProviderError("Enter a Gemini TTS model such as gemini-2.5-flash-preview-tts.")
    return stripped


def _auth_headers(config: TTSConfig | STTConfig) -> dict[str, str]:
    """Prefer Google's native key header on the Google host, Bearer elsewhere."""
    headers = {"Content-Type": "application/json"}
    if config.api_key and config.api_key != "***":
        if urlsplit(config.base_url).hostname == _GEMINI_API_HOST:
            headers["x-goog-api-key"] = config.api_key
        else:
            headers["Authorization"] = f"Bearer {config.api_key}"
    return headers


def _generate_content_url(base_url: str, model_id: str) -> str:
    base = (base_url or "").strip().rstrip("/")
    if not base:
        raise VoiceProviderError("No endpoint URL configured for this provider.")
    # Reuse a connection saved with Gemini's compatibility API root.
    if base.endswith("/openai"):
        base = base[: -len("/openai")]
    return f"{base}/models/{model_id}:generateContent"


class GeminiSTTAdapter(BaseSTTAdapter):
    """Transcribe a whole clip with Gemini's dedicated transcription model.

    Protocol: https://ai.google.dev/gemini-api/docs/generate-content/transcribe
    No text instruction is sent: spoken questions remain transcript text.
    """

    async def transcribe(
        self,
        audio: bytes,
        config: STTConfig,
        *,
        filename: str = "audio.webm",
        content_type: str = "application/octet-stream",
    ) -> str:
        if not (config.model or "").strip():
            raise VoiceProviderError("Enter a Gemini STT model such as gemini-3.5-transcribe.")
        url = _generate_content_url(config.base_url, _model_id(config.model))
        transcription_config: dict[str, Any] = {"mode": "VERBATIM"}
        language = (config.language or "").strip()
        if language:
            transcription_config["languageCodes"] = [language]
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "inlineData": {
                                "mimeType": normalize_stt_content_type(content_type),
                                "data": base64.b64encode(audio).decode("ascii"),
                            }
                        }
                    ]
                }
            ],
            "generationConfig": {"audioTranscriptionConfig": transcription_config},
        }
        headers = {**_auth_headers(config), **(config.extra_headers or {})}
        try:
            async with httpx.AsyncClient(timeout=config.request_timeout) as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise VoiceProviderError("Gemini STT connection failed or timed out.") from exc
        if response.status_code >= 400:
            # The STT route logs and returns str(error). Upstream bodies can
            # echo credentials or audio, so retain only application-owned text.
            raise VoiceProviderHTTPError(
                f"Gemini STT transcription failed with HTTP {response.status_code}.",
                status_code=response.status_code,
            )
        try:
            candidates = response.json()["candidates"]
            if not isinstance(candidates, list) or not candidates:
                raise ValueError("Missing candidate")
            candidate = candidates[0]
            if not isinstance(candidate, dict) or candidate.get("finishReason") != "STOP":
                raise ValueError("Incomplete transcription")
            parts = candidate["content"]["parts"]
            if not isinstance(parts, list) or not parts:
                raise ValueError("Missing transcription parts")
            chunks = []
            for part in parts:
                if not isinstance(part, dict) or part.get("thought") is True:
                    raise ValueError("Invalid transcription part")
                # The documented response.text accessor exposes ordinary text
                # as well as native transcription text; keep wire part order.
                if "audioTranscription" in part:
                    transcription = part["audioTranscription"]
                    text = transcription.get("text") if isinstance(transcription, dict) else None
                else:
                    text = part.get("text")
                if not isinstance(text, str):
                    raise ValueError("Invalid transcription text")
                chunks.append(text)
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise VoiceProviderError(
                "Gemini STT returned no complete transcript; check the transcription model and audio."
            ) from exc
        # An explicit empty transcription is valid for a silent clip.
        return "".join(chunks).strip()


class GeminiTTSAdapter(BaseTTSAdapter):
    """Synthesize Google prebuilt voices through native ``generateContent``."""

    async def synthesize(self, text: str, config: TTSConfig) -> tuple[bytes, str]:
        """Return WAV-wrapped (or raw) PCM16 24 kHz audio from the audio modality."""
        model_id = _model_id(config.model)
        voice = (config.voice or "").strip()
        if not voice:
            raise VoiceProviderError(
                "Choose a Google prebuilt voice name such as Kore or Puck for Gemini TTS."
            )
        audio_format = (config.response_format or "wav").strip().lower()
        if audio_format == "pcm16":
            audio_format = "pcm"
        if audio_format not in {"wav", "pcm"}:
            raise VoiceProviderError("Gemini TTS supports WAV or PCM in this adapter.")
        if config.speed is not None:
            raise VoiceProviderError("Gemini TTS has no speed parameter; use voice instructions.")
        # Style control is prompt-level: the documented way to steer delivery is
        # to lead the input text with a natural-language direction.
        spoken = f"{config.instructions}: {text}" if config.instructions else text
        payload: dict[str, Any] = {
            "contents": [{"parts": [{"text": spoken}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
            },
        }
        url = _generate_content_url(config.base_url, model_id)
        headers = {**_auth_headers(config), **(config.extra_headers or {})}
        try:
            async with httpx.AsyncClient(timeout=config.request_timeout) as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise VoiceProviderError("Gemini TTS connection failed or timed out.") from exc
        _raise_for_provider(response, "Gemini TTS synthesis")
        try:
            candidate = response.json()["candidates"][0]
            encoded_parts = [
                part["inlineData"]["data"]
                for part in candidate["content"]["parts"]
                if isinstance(part.get("inlineData"), dict)
                and isinstance(part["inlineData"].get("data"), str)
            ]
            # Each inlineData value is independently padded base64; decode parts
            # separately instead of concatenating the padded strings.
            audio = b"".join(base64.b64decode(part, validate=True) for part in encoded_parts)
        except (ValueError, KeyError, IndexError, TypeError, binascii.Error) as exc:
            # Provider bodies can echo the prompt; never surface them raw.
            raise VoiceProviderError(
                "Gemini TTS returned no audio; check the model, voice and API key."
            ) from exc
        if not audio:
            raise VoiceProviderError("Gemini TTS returned empty audio.")
        if audio_format == "pcm":
            return audio, f"audio/pcm;rate={GEMINI_TTS_SAMPLE_RATE};channels=1"
        return pcm_to_wav(audio, GEMINI_TTS_SAMPLE_RATE), "audio/wav"
