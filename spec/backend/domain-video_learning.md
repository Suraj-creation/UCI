# Timed-media compatibility and provider boundary

## Overview

Video learning resolves YouTube/Invidious metadata, captions and playback, stores provider-neutral timed materials, private marks/notebook notes and owner-private Invidious account authorization. WatchingToReadingMigration projects legacy records into reading without rewriting originals.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/video_learning/__init__.py](../../deeptutor/video_learning/__init__.py) | Video-learning domain API. |
| [deeptutor/video_learning/invidious_account.py](../../deeptutor/video_learning/invidious_account.py) | Secure per-owner Invidious account connections. |
| [deeptutor/video_learning/invidious_account_client.py](../../deeptutor/video_learning/invidious_account_client.py) | HTTP boundary for the Invidious account API. |
| [deeptutor/video_learning/invidious_account_storage.py](../../deeptutor/video_learning/invidious_account_storage.py) | Owner-private persistence for Invidious account authorization. |
| [deeptutor/video_learning/marks.py](../../deeptutor/video_learning/marks.py) | Private learning marks attached to a timed-media material. |
| [deeptutor/video_learning/notes.py](../../deeptutor/video_learning/notes.py) | Persistent notes for timed-media learning materials. |
| [deeptutor/video_learning/reading_migration.py](../../deeptutor/video_learning/reading_migration.py) | Compatibility migration from Immersive Watching to Immersive Reading. |
| [deeptutor/video_learning/service.py](../../deeptutor/video_learning/service.py) | Provider-neutral timed video learning for YouTube and Invidious. |

## Interface

- `invidious_redirect_uri() -> str` [deeptutor/video_learning/invidious_account.py:invidious_redirect_uri].
- `begin_invidious_account_authorization(*, owner_id: str, redirect_uri: str) -> str` [deeptutor/video_learning/invidious_account.py:begin_invidious_account_authorization].
- `async complete_invidious_account_authorization(*, owner_id: str, state: str, token: str) -> dict[str, Any]` [deeptutor/video_learning/invidious_account.py:complete_invidious_account_authorization].
- `invidious_account_status(owner_id: str) -> dict[str, Any]` [deeptutor/video_learning/invidious_account.py:invidious_account_status].
- `async disconnect_invidious_account(*, owner_id: str) -> dict[str, Any]` [deeptutor/video_learning/invidious_account.py:disconnect_invidious_account].
- `async browse_invidious(*, owner_id: str, kind: str, query: str='', page: int=1, playlist_id: str='') -> Any` [deeptutor/video_learning/invidious_account.py:browse_invidious] — Read only the configured provider; credentials never leave this boundary.
- `authorization_failure_code(error: Exception, *, has_token: bool) -> str` [deeptutor/video_learning/invidious_account.py:authorization_failure_code] — Stable non-sensitive callback outcomes; never put provider errors in URLs.
- `class InvidiousTransportError(RuntimeError)` [deeptutor/video_learning/invidious_account_client.py:InvidiousTransportError] — The Invidious instance could not be reached.
- `bearer_token(token: dict[str, Any]) -> str` [deeptutor/video_learning/invidious_account_client.py:bearer_token].
- `async request_preferences(*, api_base_url: str, token: dict[str, Any]) -> dict[str, Any]` [deeptutor/video_learning/invidious_account_client.py:request_preferences].
- `async revoke_token(*, api_base_url: str, token: dict[str, Any]) -> None` [deeptutor/video_learning/invidious_account_client.py:revoke_token].
- `async request_catalog(*, api_base_url: str, path: str, params: dict, token: dict | None) -> Any` [deeptutor/video_learning/invidious_account_client.py:request_catalog].
- `class PendingFlow()` [deeptutor/video_learning/invidious_account_storage.py:PendingFlow].
- `asset_dir(owner_id: str) -> Path` [deeptutor/video_learning/invidious_account_storage.py:asset_dir].
- `account_path(owner_id: str) -> Path` [deeptutor/video_learning/invidious_account_storage.py:account_path].
- `pending_dir(owner_id: str) -> Path` [deeptutor/video_learning/invidious_account_storage.py:pending_dir].
- `flow_path(owner_id: str, state: str) -> Path` [deeptutor/video_learning/invidious_account_storage.py:flow_path].
- `read_json(path: Path) -> dict[str, Any]` [deeptutor/video_learning/invidious_account_storage.py:read_json].
- `write_private_json(path: Path, payload: dict[str, Any]) -> None` [deeptutor/video_learning/invidious_account_storage.py:write_private_json].
- `pending_flow(path: Path) -> PendingFlow | None` [deeptutor/video_learning/invidious_account_storage.py:pending_flow].
- `purge_expired(owner_id: str, now: float | None=None) -> None` [deeptutor/video_learning/invidious_account_storage.py:purge_expired].
- `replace_pending_flow(*, state: str, flow: PendingFlow) -> None` [deeptutor/video_learning/invidious_account_storage.py:replace_pending_flow] — Publish one flow after invalidating older flows for the same instance.
- `consume_pending_flow(owner_id: str, state: str) -> PendingFlow | None` [deeptutor/video_learning/invidious_account_storage.py:consume_pending_flow].
- `read_account(owner_id: str) -> dict[str, Any]` [deeptutor/video_learning/invidious_account_storage.py:read_account].
- `write_account(owner_id: str, payload: dict[str, Any]) -> None` [deeptutor/video_learning/invidious_account_storage.py:write_account].
- `forget_account(owner_id: str) -> None` [deeptutor/video_learning/invidious_account_storage.py:forget_account].
- `class MarkNotFound(TimedMediaNotFound)` [deeptutor/video_learning/marks.py:MarkNotFound] — A mark does not belong to the requested material.
- `utcnow() -> str` [deeptutor/video_learning/marks.py:utcnow] — Return the current UTC timestamp formatted as ISO-8601 string.
- `locators_for_range(material: dict[str, Any], start: float, end: float) -> tuple[int, int]` [deeptutor/video_learning/marks.py:locators_for_range] — Find start and end segment locators overlapping the specified time span.
- `quote_for_range(material: dict[str, Any], start: float, end: float) -> str` [deeptutor/video_learning/marks.py:quote_for_range] — Concatenate subtitle cue text within the specified time span.
- `nearby_cues(material: dict[str, Any], time_seconds: float, window: float=NEARBY_WINDOW_SECONDS) -> list[dict[str, Any]]` [deeptutor/video_learning/marks.py:nearby_cues] — Return subtitle cues whose start is within the window of time_seconds.
- `current_segment(material: dict[str, Any], time_seconds: float) -> dict[str, Any] | None` [deeptutor/video_learning/marks.py:current_segment] — Find the material segment containing time_seconds.
- `marks_list(material: dict[str, Any]) -> list[dict[str, Any]]` [deeptutor/video_learning/marks.py:marks_list] — Return the mutable marks list in material learning state.
- `get_mark(material: dict[str, Any], mark_id: str) -> dict[str, Any]` [deeptutor/video_learning/marks.py:get_mark] — Retrieve a mark by ID from the material or raise MarkNotFound.
- `normalize_mark(material: dict[str, Any], payload: dict[str, Any], *, existing: dict[str, Any] | None=None) -> dict[str, Any]` [deeptutor/video_learning/marks.py:normalize_mark] — Validate and normalize mark fields for creation or update.
- `create_mark(material: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]` [deeptutor/video_learning/marks.py:create_mark] — Create a new mark on the material.
- `update_mark(material: dict[str, Any], mark_id: str, payload: dict[str, Any]) -> dict[str, Any]` [deeptutor/video_learning/marks.py:update_mark] — Update fields on an existing mark.
- `delete_mark(material: dict[str, Any], mark_id: str) -> dict[str, Any]` [deeptutor/video_learning/marks.py:delete_mark] — Delete a mark from the material by mark_id.
- `heuristic_suggestions(material: dict[str, Any], time_seconds: float) -> list[dict[str, Any]]` [deeptutor/video_learning/marks.py:heuristic_suggestions] — Generate heuristic candidate marks based on the current segment or nearby cues.
- `async suggest_marks(material: dict[str, Any], time_seconds: float) -> list[dict[str, Any]]` [deeptutor/video_learning/marks.py:suggest_marks] — Generate candidate marks without writing any of them.
- `list_notes(manager: NotebookManager, material_id: str) -> list[dict[str, Any]]` [deeptutor/video_learning/notes.py:list_notes].
- `export_notes(manager: NotebookManager, material_id: str) -> str` [deeptutor/video_learning/notes.py:export_notes].
- `create_note(manager: NotebookManager, material_id: str, body: str, time_seconds: float) -> dict[str, Any]` [deeptutor/video_learning/notes.py:create_note].
- `update_note(manager: NotebookManager, material_id: str, note_id: str, body: str) -> dict[str, Any]` [deeptutor/video_learning/notes.py:update_note].
- `delete_note(manager: NotebookManager, material_id: str, note_id: str) -> bool` [deeptutor/video_learning/notes.py:delete_note].
- `class ReadingMigrationResult()` [deeptutor/video_learning/reading_migration.py:ReadingMigrationResult].
- `class WatchingToReadingMigration()` [deeptutor/video_learning/reading_migration.py:WatchingToReadingMigration].
- `class TimedMediaError(RuntimeError)` [deeptutor/video_learning/service.py:TimedMediaError] — A user-facing timed media failure.
- `class TimedMediaNotFound(TimedMediaError)` [deeptutor/video_learning/service.py:TimedMediaNotFound] — The requested material is absent from the current user's workspace.
- `class YouTubeRequest()` [deeptutor/video_learning/service.py:YouTubeRequest].
- `class ProviderResolution()` [deeptutor/video_learning/service.py:ProviderResolution].
- `parse_timestamp(value: Any) -> int` [deeptutor/video_learning/service.py:parse_timestamp].
- `parse_youtube_url(value: str) -> YouTubeRequest` [deeptutor/video_learning/service.py:parse_youtube_url].
- `normalize_video_learning_settings(payload: Any) -> dict[str, Any]` [deeptutor/video_learning/service.py:normalize_video_learning_settings].
- `video_learning_settings_path() -> Path` [deeptutor/video_learning/service.py:video_learning_settings_path].
- `load_video_learning_settings() -> dict[str, Any]` [deeptutor/video_learning/service.py:load_video_learning_settings].
- `save_video_learning_settings(payload: Any) -> dict[str, Any]` [deeptutor/video_learning/service.py:save_video_learning_settings].
- `clean_transcript_text(value: Any) -> str` [deeptutor/video_learning/service.py:clean_transcript_text] — Decode caption-source entities into the text readers should see.
- `normalize_cues(rows: Any) -> list[dict[str, Any]]` [deeptutor/video_learning/service.py:normalize_cues].
- `build_segments(cues: list[dict[str, Any]]) -> list[dict[str, Any]]` [deeptutor/video_learning/service.py:build_segments].
- `parse_webvtt(text: str) -> list[dict[str, Any]]` [deeptutor/video_learning/service.py:parse_webvtt] — Parse Invidious WebVTT while tolerating malformed leading blanks. Some caption endpoints insert a whitespace-only line between a cue timing line and its payload. Treat those as leading padding, then collect all consecutive payload lines until the next blank separator or timing line.
- `class TimedMediaStore()` [deeptutor/video_learning/service.py:TimedMediaStore] — Atomic, user-scoped store that never persists media bytes or stream URLs.
- `get(self, material_id: str, *, lock_held: bool=False) -> dict[str, Any]` [deeptutor/video_learning/service.py:TimedMediaStore.get].
- `save(self, material: dict[str, Any]) -> dict[str, Any]` [deeptutor/video_learning/service.py:TimedMediaStore.save].
- `get_timed_media_store() -> TimedMediaStore` [deeptutor/video_learning/service.py:get_timed_media_store].
- `material_id_for(video_id: str) -> str` [deeptutor/video_learning/service.py:material_id_for].
- `async resolve_youtube_captions(url: str, language: str | Sequence[str]=('zh-CN', 'zh-Hans', 'zh', 'en')) -> ProviderResolution` [deeptutor/video_learning/service.py:resolve_youtube_captions] — Resolve captions through the configured provider without requiring playback.
- `async resolve_material(url: str, language: str='', provider_override: ProviderName | None=None) -> dict[str, Any]` [deeptutor/video_learning/service.py:resolve_material].
- `async material_with_playback(material_id: str) -> dict[str, Any]` [deeptutor/video_learning/service.py:material_with_playback].
- `async refresh_invidious_transcript(material_id: str) -> dict[str, Any]` [deeptutor/video_learning/service.py:refresh_invidious_transcript] — Refresh one stored material's captions without changing its playback state.
- `public_material(material: dict[str, Any], *, provider: str) -> dict[str, Any]` [deeptutor/video_learning/service.py:public_material].
- `async test_invidious_connection(settings: dict[str, Any] | None=None) -> dict[str, Any]` [deeptutor/video_learning/service.py:test_invidious_connection].

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.multi_user.paths`: `deeptutor.multi_user.paths`. Import evidence: [deeptutor/video_learning/invidious_account_storage.py](../../deeptutor/video_learning/invidious_account_storage.py).
- `deeptutor.reading.catalog_models`: `deeptutor.reading.catalog_models`. Import evidence: [deeptutor/video_learning/reading_migration.py](../../deeptutor/video_learning/reading_migration.py).
- `deeptutor.reading.catalog_store`: `deeptutor.reading.catalog_store`. Import evidence: [deeptutor/video_learning/reading_migration.py](../../deeptutor/video_learning/reading_migration.py).
- `deeptutor.reading.ingestion`: `deeptutor.reading.ingestion`. Import evidence: [deeptutor/video_learning/reading_migration.py](../../deeptutor/video_learning/reading_migration.py).
- `deeptutor.reading.models`: `deeptutor.reading.models`. Import evidence: [deeptutor/video_learning/reading_migration.py](../../deeptutor/video_learning/reading_migration.py).
- `deeptutor.reading.store`: `deeptutor.reading.store`. Import evidence: [deeptutor/video_learning/reading_migration.py](../../deeptutor/video_learning/reading_migration.py).
- `deeptutor.services.file_io`: `deeptutor.services.file_io`. Import evidence: [deeptutor/video_learning/service.py](../../deeptutor/video_learning/service.py).
- `deeptutor.services.llm`: `deeptutor.services.llm`. Import evidence: [deeptutor/video_learning/marks.py](../../deeptutor/video_learning/marks.py).
- `deeptutor.services.notebook`: `deeptutor.services.notebook.service`. Import evidence: [deeptutor/video_learning/notes.py](../../deeptutor/video_learning/notes.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.context`. Import evidence: [deeptutor/video_learning/service.py](../../deeptutor/video_learning/service.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/reading/ingestion.py](../../deeptutor/reading/ingestion.py).

## Invariants

- TimedMediaStore never persists media bytes or playback stream URLs. Authorization flow state is owner-private and consumed once; public material projections must exclude account credentials. Suggested marks do not become saved marks until an explicit mutation.

## Side Effects

- Calls caption/video/Invidious APIs, stores normalized JSON and private account flow/token records with restrictive/atomic publication, writes notes/marks and reading migration outputs. Disconnect revokes the provider token then forgets local authorization.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/video_learning/__init__.py deeptutor/video_learning/invidious_account.py deeptutor/video_learning/invidious_account_client.py deeptutor/video_learning/invidious_account_storage.py deeptutor/video_learning/marks.py deeptutor/video_learning/notes.py deeptutor/video_learning/reading_migration.py deeptutor/video_learning/service.py`. These commands are documented, not executed here.
