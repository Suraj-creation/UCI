"""Voice services — text-to-speech and speech-to-text.

Public facade used by the API router and the config test runner. Config is
resolved from the model catalog (``services.tts`` / ``services.stt``) exactly
like embedding/LLM, so voice providers are configured through the same
Settings catalog UI.
"""

from __future__ import annotations

import base64
import hashlib
from typing import Any

from deeptutor.services.voice.base import (
    BaseSTTAdapter,
    BaseTTSAdapter,
    TranscriptCue,
    VoiceProviderError,
    strip_markdown_for_speech,
    synthesize_with_timeout,
)
from deeptutor.services.voice.config import STTConfig, TTSConfig
from deeptutor.services.voice.preparation import (
    NarrationAudioEnvelope,
    NarrationSpeechReceipt,
    prepare_narration,
    validate_narration_audio,
)


def get_tts_adapter(name: str) -> BaseTTSAdapter:
    # Pure catalog/config imports must not load concrete HTTP executors. Keep
    # selection at the actual speech call and preserve the registry singletons.
    from deeptutor.services.voice.adapters import get_tts_adapter as select

    return select(name)


def get_stt_adapter(name: str) -> BaseSTTAdapter:
    from deeptutor.services.voice.adapters import get_stt_adapter as select

    return select(name)


class SpeechInputLimitError(ValueError):
    """The complete prepared speech exceeds this model's known input cap."""


def _math_speak_from_settings() -> bool:
    """Read the Math Speak UI preference; default on if settings are unavailable."""
    try:
        from deeptutor.services.settings.interface_settings import get_ui_settings

        return bool(get_ui_settings().get("voice_math_speak", True))
    except Exception:
        return True


async def synthesize_speech(
    text: str,
    *,
    catalog: dict[str, Any] | None = None,
    voice: str | None = None,
    response_format: str | None = None,
    strip_markdown: bool = True,
    math_speak: bool | None = None,
    allow_truncation: bool = True,
) -> tuple[bytes, str]:
    """Synthesize ``text`` using the active TTS catalog selection.

    Returns ``(audio_bytes, content_type)``. ``voice`` / ``response_format``
    override the catalog defaults for this call. ``math_speak`` defaults to
    the Settings › Text-to-Speech preference (on).
    """
    from deeptutor.services.config.provider_runtime import resolve_tts_runtime_config

    config = resolve_tts_runtime_config(catalog=catalog)
    if voice:
        config.voice = voice
    if response_format:
        config.response_format = response_format
    speak_math = _math_speak_from_settings() if math_speak is None else math_speak
    prepared = (
        strip_markdown_for_speech(
            text,
            max_chars=config.max_input_chars if allow_truncation else 0,
            math_speak=speak_math,
        )
        if strip_markdown
        else text.strip()
    )
    if not prepared:
        raise VoiceProviderError("Nothing to speak after cleaning the text.")
    if (
        not allow_truncation
        and config.max_input_chars > 0
        and len(prepared) > config.max_input_chars
    ):
        raise SpeechInputLimitError("voice_input_too_long")
    adapter = get_tts_adapter(config.adapter)
    return await synthesize_with_timeout(adapter, prepared, config)


async def synthesize_narration(
    script: str, *, narration_revision: str, target_revision: str
) -> NarrationAudioEnvelope:
    """Synthesize the exact whole spoken script under one resolved TTS config."""
    from deeptutor.services.config.provider_runtime import resolve_tts_runtime_config

    config = resolve_tts_runtime_config()
    prepared = prepare_narration(script, configured_max_input_chars=config.max_input_chars)
    if prepared.raw_script_sha256 != narration_revision:
        raise ValueError("The narration script revision changed.")
    if config.adapter == "gemini" and config.instructions:
        raise VoiceProviderError(
            "Remove Gemini voice instructions for strict narration; this adapter prepends them to the spoken script."
        )
    adapter = get_tts_adapter(config.adapter)
    audio, media_type = await synthesize_with_timeout(adapter, prepared.text, config)
    audio, media_type = await validate_narration_audio(
        audio, media_type, prepared_script_chars=prepared.prepared_script_chars
    )
    receipt = NarrationSpeechReceipt(
        narration_revision=narration_revision,
        target_revision=target_revision,
        raw_script_sha256=prepared.raw_script_sha256,
        raw_script_chars=prepared.raw_script_chars,
        prepared_script_sha256=prepared.prepared_script_sha256,
        prepared_script_chars=prepared.prepared_script_chars,
        effective_budget=prepared.effective_budget,
        audio_sha256=hashlib.sha256(audio).hexdigest(),
        media_type=media_type,
    )
    return NarrationAudioEnvelope(
        audio_base64=base64.b64encode(audio).decode("ascii"), media_type=media_type, receipt=receipt
    )


async def transcribe_audio(
    audio: bytes,
    *,
    catalog: dict[str, Any] | None = None,
    filename: str = "audio.webm",
    content_type: str = "application/octet-stream",
    language: str | None = None,
) -> str:
    """Transcribe ``audio`` using the active STT catalog selection."""
    from deeptutor.services.config.provider_runtime import resolve_stt_runtime_config

    config = resolve_stt_runtime_config(catalog=catalog)
    if language:
        config.language = language
    adapter = get_stt_adapter(config.adapter)
    return await adapter.transcribe(audio, config, filename=filename, content_type=content_type)


async def transcribe_audio_cues(
    audio: bytes,
    *,
    catalog: dict[str, Any] | None = None,
    filename: str = "audio.webm",
    content_type: str = "application/octet-stream",
    language: str | None = None,
) -> list[TranscriptCue]:
    """Transcribe ``audio`` into timed cues using the active STT selection.

    Providers that cannot report timings answer with a single untimed cue, so
    the caller decides how to place it rather than losing the transcript.
    """
    from deeptutor.services.config.provider_runtime import resolve_stt_runtime_config

    config = resolve_stt_runtime_config(catalog=catalog)
    if language:
        config.language = language
    adapter = get_stt_adapter(config.adapter)
    return await adapter.transcribe_cues(
        audio, config, filename=filename, content_type=content_type
    )


__all__ = [
    "SpeechInputLimitError",
    "TranscriptCue",
    "VoiceProviderError",
    "TTSConfig",
    "STTConfig",
    "synthesize_speech",
    "synthesize_narration",
    "transcribe_audio",
    "transcribe_audio_cues",
    "strip_markdown_for_speech",
]
