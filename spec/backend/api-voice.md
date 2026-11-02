# API: voice

## Interactive candidate transport (2026-11-02)

The isolated browser candidate uploads one complete mono PCM16 WAV through the
existing multipart `/stt` endpoint. This adds no streaming STT, voice-owned tutor,
provider, endpoint or automatic failover. Existing configured service resolution,
route authorization and strict narration receipts remain authoritative. Candidate
PCM correctness and cancellation tests do not establish provider inference,
human transcript quality, endpoint latency, echo rejection or audible cutoff.

## Overview

Voice endpoints — text-to-speech and speech-to-text.

Transport boundary: 3 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/voice.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| POST | `/api/voice/tts` | `[deeptutor/api/routers/voice.py:text_to_speech]` | mount: `require_learning_surface` |
| POST | `/api/voice/narration` | `[deeptutor/api/routers/voice.py:narration_to_speech]` | mount: `require_learning_surface`; current Quiet policy, source, branch and model grants via application result helper before and after synthesis |
| POST | `/api/voice/stt` | `[deeptutor/api/routers/voice.py:speech_to_text]` | mount: `require_learning_surface` |

### Handler contracts

- Quiet synthesis failures return application-owned `detail.code` values
  (`tts_quota`, `tts_rate_limit`, `tts_auth`, `tts_model`, `tts_timeout`, or
  `tts_unavailable`) and safe recovery copy. Upstream response bodies and
  credentials are never returned by `/narration`. HTTP 502/504 and strict
  source/receipt validation are unchanged; failure never yields a delivery receipt.

- `[deeptutor/api/routers/voice.py:narration_to_speech]`: request `NarrationSpeechRequest` contains only `narration_turn_id`, `expected_target_revision` and SHA-256 `expected_script_revision`; extra fields, browser scripts and provider overrides are forbidden. The application service loads its completed immutable derived result, checks current policy/source/model authorization, and repeats those checks after synthesis and media validation. Unknown completion finish is rejected before synthesis. Returns `NarrationAudioEnvelope` with base64 audio, media type and a `NarrationSpeechReceipt`, with `Cache-Control: no-store`. Permission revocation returns 403, missing result 404, stale source/revision or unknown finish 409, invalid preparation 422 (invalid configured budget 400), provider error 502 and timeout 504. No failed request returns a whole receipt.

- `[deeptutor/api/routers/voice.py:text_to_speech]`: `async text_to_speech(payload: TTSRequest) -> Response`. Synthesize ``text`` to audio using the active TTS provider. Imported AVEN calls: `_parse_pcm_content_type`, `_pcm16_to_wav`, `synthesize_speech`.
- `[deeptutor/api/routers/voice.py:speech_to_text]`: `async speech_to_text(file: UploadFile=File(...), language: str \| None=Form(default=None)) -> dict[str, str]`. Transcribe an uploaded audio clip using the active STT provider. Imported AVEN calls: `transcribe_audio`.

### Local schema / class surface

- `[deeptutor/api/routers/voice.py:TTSRequest]` extends `BaseModel`. Text-to-speech request body. Declared fields/default expressions: `text: str = Field(..., min_length=1)`; `voice: str \| None = None`; `format: str \| None = None`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.services.voice`, `deeptutor.services.voice.audio`, `deeptutor.services.voice.base`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/voice`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/voice.py:text_to_speech]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))`; `HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc))`; `HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/voice.py:speech_to_text]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Empty audio upload.')`; `HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail='Audio exceeds the 25 MB limit.')`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))`; `HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- I4 deterministic strict route coverage lives in `tests/api/test_narration_voice.py`: stored script references, extra-field rejection, unknown finish, and source/grant changes during synthesis. Ordinary `/tts` and `/stt` compatibility remains covered by `tests/api/test_voice_routes.py`. Isolated test homes are required before importing the backend. No live provider or audible end-clause result is established by these fixtures.

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
