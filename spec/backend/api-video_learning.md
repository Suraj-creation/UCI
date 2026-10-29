# API: video_learning

## Overview

Authenticated video providers and administrator provider settings.

Transport boundary: 26 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/video_learning.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/settings/video-learning` | `[deeptutor/api/routers/video_learning.py:get_video_learning_settings]` | mount: `require_admin` |
| PUT | `/api/settings/video-learning` | `[deeptutor/api/routers/video_learning.py:update_video_learning_settings]` | mount: `require_admin` |
| POST | `/api/settings/video-learning/test-invidious` | `[deeptutor/api/routers/video_learning.py:test_invidious]` | mount: `require_admin` |
| POST | `/api/video-learning/invidious/account/authorize` | `[deeptutor/api/routers/video_learning.py:authorize_invidious_account]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `invidious_account.begin_invidious_account_authorization` |
| GET | `/api/video-learning/invidious/account/callback` | `[deeptutor/api/routers/video_learning.py:invidious_account_callback]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id`, `invidious_account.authorization_failure_code`, `invidious_account.complete_invidious_account_authorization` |
| GET | `/api/video-learning/invidious/browse/{kind}` | `[deeptutor/api/routers/video_learning.py:browse_invidious]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| GET | `/api/video-learning/invidious/account/status` | `[deeptutor/api/routers/video_learning.py:get_invidious_account_status]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| POST | `/api/video-learning/invidious/account/disconnect` | `[deeptutor/api/routers/video_learning.py:disconnect_invidious_account]` | mount: `require_learning_surface`; local policy/scope calls: `current_owner_id` |
| POST | `/api/video-learning/materials/resolve` | `[deeptutor/api/routers/video_learning.py:resolve_video]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}` | `[deeptutor/api/routers/video_learning.py:get_video_material]` | mount: `require_learning_surface` |
| POST | `/api/video-learning/materials/{material_id}/transcript/refresh` | `[deeptutor/api/routers/video_learning.py:refresh_video_transcript]` | mount: `require_learning_surface` |
| PUT | `/api/video-learning/materials/{material_id}/progress` | `[deeptutor/api/routers/video_learning.py:save_video_progress]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/notes` | `[deeptutor/api/routers/video_learning.py:list_video_notes]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/notes.md` | `[deeptutor/api/routers/video_learning.py:export_video_notes]` | mount: `require_learning_surface` |
| POST | `/api/video-learning/materials/{material_id}/notes` | `[deeptutor/api/routers/video_learning.py:create_video_note]` | mount: `require_learning_surface` |
| PUT | `/api/video-learning/materials/{material_id}/notes/{note_id}` | `[deeptutor/api/routers/video_learning.py:update_video_note]` | mount: `require_learning_surface` |
| DELETE | `/api/video-learning/materials/{material_id}/notes/{note_id}` | `[deeptutor/api/routers/video_learning.py:delete_video_note]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/marks` | `[deeptutor/api/routers/video_learning.py:list_video_marks]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/marks/{mark_id}` | `[deeptutor/api/routers/video_learning.py:get_video_mark]` | mount: `require_learning_surface` |
| POST | `/api/video-learning/materials/{material_id}/marks` | `[deeptutor/api/routers/video_learning.py:create_video_mark]` | mount: `require_learning_surface` |
| PATCH | `/api/video-learning/materials/{material_id}/marks/{mark_id}` | `[deeptutor/api/routers/video_learning.py:update_video_mark]` | mount: `require_learning_surface` |
| DELETE | `/api/video-learning/materials/{material_id}/marks/{mark_id}` | `[deeptutor/api/routers/video_learning.py:delete_video_mark]` | mount: `require_learning_surface` |
| POST | `/api/video-learning/materials/{material_id}/mark-suggestions` | `[deeptutor/api/routers/video_learning.py:suggest_video_marks]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/subtitles.vtt` | `[deeptutor/api/routers/video_learning.py:get_video_subtitles]` | mount: `require_learning_surface` |
| GET | `/api/video-learning/materials/{material_id}/stream/{format_id}` | `[deeptutor/api/routers/video_learning.py:stream_video]` | mount: `require_learning_surface` |
| HEAD | `/api/video-learning/materials/{material_id}/stream/{format_id}` | `[deeptutor/api/routers/video_learning.py:stream_video]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/video_learning.py:get_video_learning_settings]`: `async get_video_learning_settings() -> dict[str, Any]`. Imported DeepTutor calls: `load_video_learning_settings`.
- `[deeptutor/api/routers/video_learning.py:update_video_learning_settings]`: `async update_video_learning_settings(payload: VideoLearningSettingsRequest) -> dict[str, Any]`. Imported DeepTutor calls: `save_video_learning_settings`.
- `[deeptutor/api/routers/video_learning.py:test_invidious]`: `async test_invidious(payload: VideoLearningSettingsRequest) -> dict[str, Any]`. Imported DeepTutor calls: `test_invidious_connection`.
- `[deeptutor/api/routers/video_learning.py:authorize_invidious_account]`: `async authorize_invidious_account() -> dict[str, str]`. Imported DeepTutor calls: `current_owner_id`, `invidious_account.begin_invidious_account_authorization`, `invidious_account.invidious_redirect_uri`.
- `[deeptutor/api/routers/video_learning.py:invidious_account_callback]`: `async invidious_account_callback(token: str='', state: str='') -> RedirectResponse`. Imported DeepTutor calls: `current_owner_id`, `invidious_account.authorization_failure_code`, `invidious_account.complete_invidious_account_authorization`.
- `[deeptutor/api/routers/video_learning.py:browse_invidious]`: `async browse_invidious(kind: str, q: str=Query(default='', max_length=500), page: int=Query(default=1, ge=1, le=1000), playlist_id: str=Query(default='', max_length=100)) -> JSONResponse`. Imported DeepTutor calls: `current_owner_id`, `invidious_account.browse_invidious`.
- `[deeptutor/api/routers/video_learning.py:get_invidious_account_status]`: `async get_invidious_account_status() -> dict[str, Any]`. Imported DeepTutor calls: `current_owner_id`, `invidious_account.invidious_account_status`.
- `[deeptutor/api/routers/video_learning.py:disconnect_invidious_account]`: `async disconnect_invidious_account() -> dict[str, Any]`. Imported DeepTutor calls: `current_owner_id`, `invidious_account.disconnect_invidious_account`.
- `[deeptutor/api/routers/video_learning.py:resolve_video]`: `async resolve_video(payload: ResolveRequest) -> dict[str, Any]`. Imported DeepTutor calls: `TimedMediaError`, `resolve_material`.
- `[deeptutor/api/routers/video_learning.py:get_video_material]`: `async get_video_material(material_id: str) -> dict[str, Any]`. Imported DeepTutor calls: `material_with_playback`.
- `[deeptutor/api/routers/video_learning.py:refresh_video_transcript]`: `async refresh_video_transcript(material_id: str) -> dict[str, Any]`. Imported DeepTutor calls: `refresh_invidious_transcript`.
- `[deeptutor/api/routers/video_learning.py:save_video_progress]`: `async save_video_progress(material_id: str, payload: ProgressRequest) -> dict[str, float]`. Imported DeepTutor calls: `get_timed_media_store`.
- `[deeptutor/api/routers/video_learning.py:list_video_notes]`: `async list_video_notes(material_id: str) -> list[dict[str, Any]]`. Imported DeepTutor calls: `video_notes.get_notebook_manager`, `video_notes.list_notes`.
- `[deeptutor/api/routers/video_learning.py:export_video_notes]`: `async export_video_notes(material_id: str) -> Response`. Imported DeepTutor calls: `video_notes.export_notes`, `video_notes.get_notebook_manager`.
- `[deeptutor/api/routers/video_learning.py:create_video_note]`: `async create_video_note(material_id: str, payload: CreateVideoNoteRequest) -> dict[str, Any]`. Imported DeepTutor calls: `video_notes.create_note`, `video_notes.get_notebook_manager`.
- `[deeptutor/api/routers/video_learning.py:update_video_note]`: `async update_video_note(material_id: str, note_id: str, payload: UpdateVideoNoteRequest) -> dict[str, Any]`. Imported DeepTutor calls: `video_notes.get_notebook_manager`, `video_notes.update_note`.
- `[deeptutor/api/routers/video_learning.py:delete_video_note]`: `async delete_video_note(material_id: str, note_id: str) -> dict[str, str]`. Imported DeepTutor calls: `video_notes.delete_note`, `video_notes.get_notebook_manager`.
- `[deeptutor/api/routers/video_learning.py:list_video_marks]`: `async list_video_marks(material_id: str) -> list[dict[str, Any]]`. Imported DeepTutor calls: `get_timed_media_store`, `marks_list`.
- `[deeptutor/api/routers/video_learning.py:get_video_mark]`: `async get_video_mark(material_id: str, mark_id: str) -> dict[str, Any]`. Imported DeepTutor calls: `get_mark`, `get_timed_media_store`.
- `[deeptutor/api/routers/video_learning.py:create_video_mark]`: `async create_video_mark(material_id: str, payload: MarkCreateRequest) -> dict[str, Any]`. Imported DeepTutor calls: `create_mark`, `get_timed_media_store`.
- `[deeptutor/api/routers/video_learning.py:update_video_mark]`: `async update_video_mark(material_id: str, mark_id: str, payload: MarkPatchRequest) -> dict[str, Any]`. Imported DeepTutor calls: `get_timed_media_store`, `update_mark`.
- `[deeptutor/api/routers/video_learning.py:delete_video_mark]`: `async delete_video_mark(material_id: str, mark_id: str) -> dict[str, bool]`. Imported DeepTutor calls: `delete_mark`, `get_timed_media_store`.
- `[deeptutor/api/routers/video_learning.py:suggest_video_marks]`: `async suggest_video_marks(material_id: str, payload: MarkSuggestionRequest) -> dict[str, Any]`. Imported DeepTutor calls: `get_timed_media_store`, `suggest_marks`.
- `[deeptutor/api/routers/video_learning.py:get_video_subtitles]`: `async get_video_subtitles(material_id: str) -> Response`. Imported DeepTutor calls: `get_timed_media_store`.
- `[deeptutor/api/routers/video_learning.py:stream_video]`: `async stream_video(material_id: str, format_id: str, request: Request)`.

### Local schema / class surface

- `[deeptutor/api/routers/video_learning.py:ResolveRequest]` extends `BaseModel`. Declared fields/default expressions: `url: str = Field(min_length=1, max_length=2048)`; `language: str = Field(default='', max_length=32)`; `provider_override: str \| None = Field(default=None, max_length=32)`.
- `[deeptutor/api/routers/video_learning.py:ProgressRequest]` extends `BaseModel`. Declared fields/default expressions: `time_seconds: float = Field(ge=0, le=24 * 60 * 60)`; `duration_seconds: float = Field(default=0, ge=0, le=24 * 60 * 60)`.
- `[deeptutor/api/routers/video_learning.py:CreateVideoNoteRequest]` extends `BaseModel`. Declared fields/default expressions: `body: str = Field(min_length=1, max_length=20000)`; `time_seconds: float = Field(ge=0, le=24 * 60 * 60)`.
- `[deeptutor/api/routers/video_learning.py:UpdateVideoNoteRequest]` extends `BaseModel`. Declared fields/default expressions: `body: str = Field(min_length=1, max_length=20000)`.
- `[deeptutor/api/routers/video_learning.py:MarkCreateRequest]` extends `BaseModel`. Declared fields/default expressions: `kind: str = Field(min_length=1, max_length=32)`; `start_seconds: float = Field(ge=0, le=24 * 60 * 60)`; `end_seconds: float = Field(ge=0, le=24 * 60 * 60)`; `start_locator: int = Field(default=0, ge=0)`; `end_locator: int = Field(default=0, ge=0)`; `quote: str = Field(default='', max_length=4000)`; `note: str = Field(default='', max_length=2000)`; `metadata: dict[str, Any] = Field(default_factory=dict)`.
- `[deeptutor/api/routers/video_learning.py:MarkPatchRequest]` extends `BaseModel`. Declared fields/default expressions: `kind: str \| None = Field(default=None, max_length=32)`; `start_seconds: float \| None = Field(default=None, ge=0, le=24 * 60 * 60)`; `end_seconds: float \| None = Field(default=None, ge=0, le=24 * 60 * 60)`; `start_locator: int \| None = Field(default=None, ge=0)`; `end_locator: int \| None = Field(default=None, ge=0)`; `quote: str \| None = Field(default=None, max_length=4000)`; `note: str \| None = Field(default=None, max_length=2000)`; `reviewed: bool \| None = None`; `metadata: dict[str, Any] \| None = None`.
- `[deeptutor/api/routers/video_learning.py:MarkSuggestionRequest]` extends `BaseModel`. Declared fields/default expressions: `time_seconds: float = Field(default=0.0, ge=0, le=24 * 60 * 60)`.
- `[deeptutor/api/routers/video_learning.py:YouTubeSettings]` extends `BaseModel`. Declared fields/default expressions: `transcript_provider: str = Field(default='youtube_transcript_api', max_length=64)`.
- `[deeptutor/api/routers/video_learning.py:InvidiousSettings]` extends `BaseModel`. Declared fields/default expressions: `api_base_url: str = Field(default='', max_length=2048)`; `public_base_url: str = Field(default='', max_length=2048)`.
- `[deeptutor/api/routers/video_learning.py:VideoLearningSettingsRequest]` extends `BaseModel`. Declared fields/default expressions: `version: int = 1`; `default_provider: str = Field(default='youtube', max_length=32)`; `youtube: YouTubeSettings = Field(default_factory=YouTubeSettings)`; `invidious: InvidiousSettings = Field(default_factory=InvidiousSettings)`.

## Depends on / used by

- Direct DeepTutor imports: `deeptutor.multi_user.paths`, `deeptutor.services.notebook.service`, `deeptutor.video_learning`.
- Used by `[deeptutor/api/main.py:app]` through `settings_router` at `/api/settings/video-learning`, `router` at `/api/video-learning`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/video_learning.py:update_video_learning_settings]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:test_invidious]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:authorize_invidious_account]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:browse_invidious]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:disconnect_invidious_account]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:resolve_video]` contains explicit failure outcomes: `TimedMediaError('Unsupported provider override.')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:get_video_material]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:refresh_video_transcript]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:save_video_progress]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:list_video_notes]` contains explicit failure outcomes: `_note_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:export_video_notes]` contains explicit failure outcomes: `_note_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:create_video_note]` contains explicit failure outcomes: `_note_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:update_video_note]` contains explicit failure outcomes: `_note_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:delete_video_note]` contains explicit failure outcomes: `_note_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:list_video_marks]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:get_video_mark]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:create_video_mark]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:update_video_mark]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:delete_video_mark]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:suggest_video_marks]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:get_video_subtitles]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:_allowed_stream_url]` contains explicit failure outcomes: `TimedMediaError('Invidious returned an invalid stream URL.')`; `TimedMediaError('Invidious returned a stream outside its allowed media hosts.')`; `TimedMediaError('Invidious returned a stream URL with an invalid port.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:_live_stream_url]` contains explicit failure outcomes: `TimedMediaNotFound('Video format was not found.')`; `TimedMediaError('Stream proxy is available only for an Invidious descriptor.')`; `TimedMediaError(f'Invidious request failed with HTTP {response.status_code}.')`; `TimedMediaError('Invidious returned invalid video metadata.')`; `TimedMediaError('Invidious changed the selected stream format.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:_open_upstream]` contains explicit failure outcomes: `TimedMediaError('Video stream returned too many redirects.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/video_learning.py:stream_video]` contains explicit failure outcomes: `HTTPException(status_code=416, detail='Only a single byte range is supported.')`; `HTTPException(status_code=502, detail='Upstream video stream returned an invalid status.')`; `_http_error(exc)`; `HTTPException(status_code=status_code, detail='Upstream video stream failed.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/video_learning.py:stream_video]` contains these I/O/task/response-producing calls on its execution branches: `StreamingResponse(response.aiter_bytes(), status_code=response.status_code, headers=headers, background=BackgroundTask(close))`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
