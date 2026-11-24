"""Voice endpoints — text-to-speech and speech-to-text.

These are thin HTTP surfaces over :mod:`deeptutor.services.voice`. Config comes
from the admin-managed model catalog (``services.tts`` / ``services.stt``), so
Ordinary voice uses shared infrastructure. Companion requests can additionally
validate the current chat selection. Derived narration checks current Quiet
policy, source access and model grants before and after synthesis.
"""

from __future__ import annotations

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, Header, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field

from deeptutor.services.config import get_model_catalog_service
from deeptutor.services.voice import (
    SpeechInputLimitError,
    VoiceProviderError,
    synthesize_narration,
    synthesize_speech,
    transcribe_audio,
)
from deeptutor.services.voice.audio import _parse_pcm_content_type, _pcm16_to_wav
from deeptutor.services.voice.base import VoiceProviderTimeout
from deeptutor.services.voice.preparation import NarrationAudioEnvelope, NarrationPreparationError
from deeptutor.services.voice.selection import companion_chat_access
from deeptutor.services.workspace.context import get_workspace_scope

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


_VoiceSelection = Annotated[str | None, Header(alias="X-DeepTutor-Voice-Selection")]
_GUARDED_RESPONSES = {409: {"description": "The selected speech target is unavailable or changed."}}


def _checked_catalog(kind: Literal["tts", "stt"], selection: str | None) -> dict:
    """Supply the checked object to the facade only for an explicitly guarded call."""
    if selection is None:
        return {}
    from deeptutor.api.routers import auth

    scope = get_workspace_scope()
    if selection and scope is not None and not scope.archived:
        snapshot = get_model_catalog_service().read_selection_snapshot()
        access = companion_chat_access(snapshot, auth_enabled=auth.AUTH_ENABLED)
        if access.learning_restricted is None:
            # The account policy could not be read (for example its lock is
            # momentarily held). That is not a changed selection; say so,
            # as the companion projection does.
            raise HTTPException(status_code=503, detail="voice_access_unavailable")
        if selection == access.selection(snapshot, scope, kind):
            return {"catalog": snapshot}
    raise HTTPException(status_code=409, detail="voice_selection_changed")


@router.post("/tts", responses=_GUARDED_RESPONSES)
async def text_to_speech(payload: TTSRequest, selection: _VoiceSelection = None) -> Response:
    """Synthesize ``text`` to audio using the active TTS provider."""
    catalog = _checked_catalog("tts", selection)
    try:
        audio, content_type = await synthesize_speech(
            payload.text,
            voice=payload.voice,
            response_format=payload.format,
            **({"allow_truncation": False} if selection is not None else {}),
            **catalog,
        )
    except SpeechInputLimitError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="voice_input_too_long"
        ) from exc
    except ValueError as exc:  # missing/invalid configuration
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="voice_configuration" if catalog else str(exc),
        ) from exc
    except VoiceProviderTimeout as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="voice_timeout" if catalog else str(exc),
        ) from exc
    except VoiceProviderError as exc:
        logger.warning("TTS provider error: %s", type(exc).__name__ if catalog else exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="voice_provider_error" if catalog else str(exc),
        ) from exc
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


@router.post("/stt", responses=_GUARDED_RESPONSES)
async def speech_to_text(
    file: UploadFile = File(...),
    language: str | None = Form(default=None),
    selection: _VoiceSelection = None,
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
    catalog = _checked_catalog("stt", selection)
    try:
        text = await transcribe_audio(
            audio,
            filename=file.filename or "audio.webm",
            content_type=file.content_type or "application/octet-stream",
            language=language,
            **catalog,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="voice_configuration" if catalog else str(exc),
        ) from exc
    except VoiceProviderError as exc:
        logger.warning("STT provider error: %s", type(exc).__name__ if catalog else exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="voice_provider_error" if catalog else str(exc),
        ) from exc
    return {"text": text}
