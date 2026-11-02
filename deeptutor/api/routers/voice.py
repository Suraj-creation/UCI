"""Voice endpoints — text-to-speech and speech-to-text.

These are thin HTTP surfaces over :mod:`deeptutor.services.voice`. Config comes
from the admin-managed model catalog (``services.tts`` / ``services.stt``), so
ordinary voice is shared infrastructure like embedding/search. Derived narration
additionally checks current Quiet policy, source access and per-user model grants
through the application service before and after synthesis.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field

from deeptutor.services.voice import (
    VoiceProviderError,
    synthesize_narration,
    synthesize_speech,
    transcribe_audio,
)
from deeptutor.services.voice.audio import _parse_pcm_content_type, _pcm16_to_wav
from deeptutor.services.voice.base import VoiceProviderTimeout
from deeptutor.services.voice.preparation import NarrationAudioEnvelope, NarrationPreparationError

logger = logging.getLogger(__name__)

router = APIRouter()

# Guard against pathological uploads (the providers cap well below this anyway).
_MAX_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB, matching OpenAI's limit.


class TTSRequest(BaseModel):
    """Text-to-speech request body."""

    text: str = Field(..., min_length=1)
    voice: str | None = None
    format: str | None = None


class NarrationSpeechRequest(BaseModel):
    """Only an admitted result reference is accepted, never browser-authored prose."""

    model_config = ConfigDict(extra="forbid")
    narration_turn_id: str = Field(min_length=1, max_length=100)
    expected_target_revision: str = Field(min_length=1, max_length=256)
    expected_script_revision: str = Field(pattern=r"^[0-9a-f]{64}$")


def _turn_application_service():
    from deeptutor.app.container import get_application_container

    return get_application_container().turns


@router.post("/narration", response_model=NarrationAudioEnvelope)
async def narration_to_speech(
    payload: NarrationSpeechRequest, response: Response
) -> NarrationAudioEnvelope:
    """Fresh source/model authorization brackets synthesis and media validation."""
    try:
        service = _turn_application_service()
        expected = {
            "expected_target_revision": payload.expected_target_revision,
            "expected_script_revision": payload.expected_script_revision,
        }
        result = await service.get_narration_result(payload.narration_turn_id, **expected)
        if result.finish_reason != "stop":
            raise ValueError("The narration has no known complete finish.")
        envelope = await synthesize_narration(
            result.script,
            narration_revision=result.narration_revision,
            target_revision=result.target_revision,
        )
        await service.get_narration_result(payload.narration_turn_id, **expected)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Narration result not found.") from exc
    except NarrationPreparationError as exc:
        raise HTTPException(
            status_code=400 if exc.code == "invalid_budget" else 422,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except VoiceProviderTimeout as exc:
        from deeptutor.services.voice.preview import narration_failure_detail

        raise HTTPException(status_code=504, detail=narration_failure_detail(exc)) from exc
    except VoiceProviderError as exc:
        from deeptutor.services.voice.preview import narration_failure_detail

        raise HTTPException(status_code=502, detail=narration_failure_detail(exc)) from exc
    response.headers["Cache-Control"] = "no-store"
    return envelope


@router.post("/tts")
async def text_to_speech(payload: TTSRequest) -> Response:
    """Synthesize ``text`` to audio using the active TTS provider."""
    try:
        audio, content_type = await synthesize_speech(
            payload.text,
            voice=payload.voice,
            response_format=payload.format,
        )
    except ValueError as exc:  # missing/invalid configuration
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except VoiceProviderTimeout as exc:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc)) from exc
    except VoiceProviderError as exc:
        logger.warning("TTS provider error: %s", exc)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    pcm_info = _parse_pcm_content_type(content_type)
    if pcm_info:
        sample_rate, channels = pcm_info
        audio = _pcm16_to_wav(audio, sample_rate=sample_rate, channels=channels)
        content_type = "audio/wav"
    return Response(
        content=audio,
        media_type=content_type,
        headers={"Cache-Control": "no-store"},
    )


@router.post("/stt")
async def speech_to_text(
    file: UploadFile = File(...),
    language: str | None = Form(default=None),
) -> dict[str, str]:
    """Transcribe an uploaded audio clip using the active STT provider."""
    audio = await file.read()
    if not audio:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty audio upload.")
    if len(audio) > _MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Audio exceeds the 25 MB limit.",
        )
    try:
        text = await transcribe_audio(
            audio,
            filename=file.filename or "audio.webm",
            content_type=file.content_type or "application/octet-stream",
            language=language,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except VoiceProviderError as exc:
        logger.warning("STT provider error: %s", exc)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return {"text": text}
