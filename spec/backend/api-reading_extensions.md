# API: reading_extensions

## Overview

Authenticated transport for schema-driven Immersive Reading extensions.

Transport boundary: 5 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/reading_extensions.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/reading/extensions` | `[deeptutor/api/routers/reading_extensions.py:list_extensions]` | mount: `require_learning_surface` |
| POST | `/api/reading/materials/{material_id}/read-aloud` | `[deeptutor/api/routers/reading_extensions.py:read_material_aloud]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/{material_id}/extensions/{extension_id}/actions/{action}` | `[deeptutor/api/routers/reading_extensions.py:run_extension_action]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/{material_id}/extensions/quiz/answers` | `[deeptutor/api/routers/reading_extensions.py:submit_quiz_answers]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_quiz_extension_allowed`, `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/quiz/rewards` | `[deeptutor/api/routers/reading_extensions.py:list_quiz_rewards]` | mount: `require_learning_surface`; local policy/scope calls: `_assert_quiz_extension_allowed`, `assert_learning_material` |

### Handler contracts

- `[deeptutor/api/routers/reading_extensions.py:list_extensions]`: `async list_extensions() -> list[dict[str, Any]]`. Imported DeepTutor calls: `allowed_reading_extensions`, `get_reading_extension_registry`.
- `[deeptutor/api/routers/reading_extensions.py:read_material_aloud]`: `async read_material_aloud(material_id: str, payload: ReadAloudAudioPayload) -> Response`. Synthesize one assigned material unit with the active server voice. Imported DeepTutor calls: `ReadingStore`, `_parse_pcm_content_type`, `_pcm16_to_wav`, `allowed_reading_extensions`, `assert_learning_material`, `get_reading_extension_registry`, `synthesize_speech`.
- `[deeptutor/api/routers/reading_extensions.py:run_extension_action]`: `async run_extension_action(material_id: str, extension_id: str, action: str, payload: ActionPayload) -> dict[str, Any]`. Imported DeepTutor calls: `ReadingContext`, `ReadingExtensionResult.model_validate`, `ReadingStore`, `allowed_reading_extensions`, `assert_learning_material`, `get_reading_extension_registry`.
- `[deeptutor/api/routers/reading_extensions.py:submit_quiz_answers]`: `async submit_quiz_answers(material_id: str, payload: QuizAnswersPayload) -> dict[str, Any]`. Imported DeepTutor calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading_extensions.py:list_quiz_rewards]`: `async list_quiz_rewards(material_id: str) -> dict[str, Any]`. Imported DeepTutor calls: `assert_learning_material`.

### Local schema / class surface

- `[deeptutor/api/routers/reading_extensions.py:ActionPayload]` extends `BaseModel`. Declared fields/default expressions: `locator: int = Field(ge=1)`; `selection: str = Field(default='', max_length=10000)`; `locale: str = Field(default='en', max_length=32)`.
- `[deeptutor/api/routers/reading_extensions.py:ReadAloudAudioPayload]` extends `BaseModel`. Declared fields/default expressions: `locator: int = Field(ge=1)`.
- `[deeptutor/api/routers/reading_extensions.py:QuizAnswerItem]` extends `BaseModel`. Declared fields/default expressions: `model_config = ConfigDict(extra='ignore')`; `question_id: str = Field(min_length=1)`; `selected_index: int = Field(ge=0)`.
- `[deeptutor/api/routers/reading_extensions.py:QuizAnswersPayload]` extends `BaseModel`. Declared fields/default expressions: `model_config = ConfigDict(extra='ignore')`; `locator: int = Field(ge=1)`; `source_anchor: str = Field(default='', max_length=2000)`; `section_title: str = Field(default='', max_length=500)`; `session_id: str = ''`; `turn_id: str = ''`; `submission_id: str = Field(default='', max_length=200)`; `answers: list[QuizAnswerItem] = Field(min_length=1)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.learning.assessment`, `deeptutor.learning.storage`, `deeptutor.multi_user.learning_access`, `deeptutor.reading`, `deeptutor.reading.extensions`, `deeptutor.services.llm.exceptions`, `deeptutor.services.session`, `deeptutor.services.voice`, `deeptutor.services.voice.audio`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/reading`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/reading_extensions.py:read_material_aloud]` contains explicit failure outcomes: `HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='This reading extension is not allowed.')`; `HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Reading extension not found.')`; `HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))`; `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))`; `HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail='The speech provider is unavailable. Browser speech will be used instead.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading_extensions.py:run_extension_action]` contains explicit failure outcomes: `HTTPException(status_code=403, detail='This reading extension is not allowed.')`; `HTTPException(status_code=404, detail='Reading extension not found.')`; `HTTPException(status_code=404, detail='Reading extension action not found.')`; `HTTPException(status_code=400, detail='Select text from the visible unit first.')`; `HTTPException(status_code=503, detail=_unavailable_detail(reason='busy_or_circuit_open'))`; `HTTPException(status_code=403, detail=str(exc))`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=422, detail='This reading unit is too large for the extension protocol.')`; `ValueError(f'Extension returned undeclared result type {result.type!r}.')`; `HTTPException(status_code=503, detail=_unavailable_detail(reason='timed_out'))`; `HTTPException(status_code=503, detail=_unavailable_detail(reason=str(exc), message='This reading action needs a working language model.'))`; `HTTPException(status_code=503, detail=_unavailable_detail(reason=str(exc)))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading_extensions.py:_assert_quiz_extension_allowed]` contains explicit failure outcomes: `HTTPException(status_code=403, detail='This reading extension is not allowed.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading_extensions.py:submit_quiz_answers]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='This reading quiz has expired.')`; `HTTPException(status_code=403, detail=str(exc))`; `HTTPException(status_code=409, detail='This reading quiz has an invalid answer key.')`; `HTTPException(status_code=422, detail='Selected answer is outside the choices.')`; `HTTPException(status_code=404, detail='Reading session not found.')`; `HTTPException(status_code=500, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading_extensions.py:list_quiz_rewards]` contains explicit failure outcomes: `HTTPException(status_code=403, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/reading_extensions.py:run_extension_action]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_record_reading_activity, material_id, extension_id=extension_id, action=action, locator=payload.locator, result_type=result.type)`; `asyncio.get_running_loop().run_in_executor(registry.executor_for(extension_id), handler, action, context)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
