# API: reading

## Overview

Immersive reading API — materials, unit text, annotations, export.

Transport boundary: 51 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

## Key files

- `deeptutor/api/routers/reading.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/reading/library/materials` | `[deeptutor/api/routers/reading.py:list_library_materials]` | mount: `require_learning_surface` |
| POST | `/api/reading/library/duplicate-check` | `[deeptutor/api/routers/reading.py:duplicate_check]` | mount: `require_learning_surface` |
| POST | `/api/reading/library/import-urls` | `[deeptutor/api/routers/reading.py:import_urls]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/library/import-zim-article` | `[deeptutor/api/routers/reading.py:import_zim_article]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material`, `resolve_kb` |
| POST | `/api/reading/materials/{material_id}/retry` | `[deeptutor/api/routers/reading.py:retry_import]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/workspaces` | `[deeptutor/api/routers/reading.py:list_workspaces]` | mount: `require_learning_surface` |
| GET | `/api/reading/workspaces/index` | `[deeptutor/api/routers/reading.py:list_workspace_index]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces` | `[deeptutor/api/routers/reading.py:create_workspace]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/workspaces/{workspace_id}` | `[deeptutor/api/routers/reading.py:get_workspace]` | mount: `require_learning_surface` |
| GET | `/api/reading/workspaces/{workspace_id}/ask-hint` | `[deeptutor/api/routers/reading.py:get_workspace_ask_hint]` | mount: `require_learning_surface` |
| PATCH | `/api/reading/workspaces/{workspace_id}` | `[deeptutor/api/routers/reading.py:update_workspace]` | mount: `require_learning_surface` |
| DELETE | `/api/reading/workspaces/{workspace_id}` | `[deeptutor/api/routers/reading.py:delete_workspace]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces/{workspace_id}/materials` | `[deeptutor/api/routers/reading.py:add_workspace_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PUT | `/api/reading/workspaces/{workspace_id}/materials/order` | `[deeptutor/api/routers/reading.py:reorder_workspace_materials]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PUT | `/api/reading/workspaces/{workspace_id}/materials/{material_id}/active` | `[deeptutor/api/routers/reading.py:activate_workspace_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/workspaces/{workspace_id}/materials/{material_id}` | `[deeptutor/api/routers/reading.py:remove_workspace_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/workspaces/{workspace_id}/sessions` | `[deeptutor/api/routers/reading.py:list_reading_sessions]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces/{workspace_id}/sessions` | `[deeptutor/api/routers/reading.py:create_reading_session]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PATCH | `/api/reading/workspaces/{workspace_id}/sessions/{session_id}` | `[deeptutor/api/routers/reading.py:rename_reading_session]` | mount: `require_learning_surface` |
| DELETE | `/api/reading/workspaces/{workspace_id}/sessions/{session_id}` | `[deeptutor/api/routers/reading.py:delete_reading_session]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces/{workspace_id}/sessions/{session_id}/links` | `[deeptutor/api/routers/reading.py:link_reading_session]` | mount: `require_learning_surface` |
| DELETE | `/api/reading/workspaces/{workspace_id}/sessions/{session_id}/links/{target_session_id}` | `[deeptutor/api/routers/reading.py:unlink_reading_session]` | mount: `require_learning_surface` |
| POST | `/api/reading/workspaces/{workspace_id}/notes/organize` | `[deeptutor/api/routers/reading.py:organize_reading_notes]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/workspaces/{workspace_id}/notebook` | `[deeptutor/api/routers/reading.py:capture_reading_to_notebook]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/supported-formats` | `[deeptutor/api/routers/reading.py:supported_formats]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials` | `[deeptutor/api/routers/reading.py:list_materials]` | mount: `require_learning_surface` |
| POST | `/api/reading/materials` | `[deeptutor/api/routers/reading.py:upload_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/from-attachment` | `[deeptutor/api/routers/reading.py:material_from_attachment]` | mount: `require_learning_surface`; body `{session_id, attachment_id}` (PDF chat attachments only); returns `MaterialDetail`; idempotent by content hash; 404 unknown attachment, 400 non-PDF, 403 learner without upload right (`assert_learning_material(upload=True)`); logic in `[deeptutor/reading/attachments.py:ingest_chat_attachment]` |
| POST | `/api/reading/receipts` | `[deeptutor/api/routers/reading.py:record_receipt]` | mount: `require_learning_surface`; body `ReceiptRequest`; 404 unless `get_session_store().get_session(session_id)` (per-user store) finds the session; 422 on an enum or bound failure (pydantic, or `ReceiptError` past 500 keys); 204 |
| GET | `/api/reading/receipts?session_id=` | `[deeptutor/api/routers/reading.py:list_receipts]` | mount: `require_learning_surface`; same 404; returns `list[ReceiptRow]` from `deeptutor.reading.receipts.session_receipts` |
| GET | `/api/reading/materials/{material_id}` | `[deeptutor/api/routers/reading.py:get_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/epub-pairing-candidates` | `[deeptutor/api/routers/reading.py:epub_pairing_candidates]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/epub-pairings` | `[deeptutor/api/routers/reading.py:epub_pairings]` | mount: `require_learning_surface` |
| POST | `/api/reading/epub-pairings` | `[deeptutor/api/routers/reading.py:create_epub_pairing]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/epub-pairings/{pairing_id}` | `[deeptutor/api/routers/reading.py:remove_epub_pairing]` | mount: `require_learning_surface` |
| DELETE | `/api/reading/materials/{material_id}` | `[deeptutor/api/routers/reading.py:delete_material]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material_mutation` |
| GET | `/api/reading/materials/{material_id}/transcript` | `[deeptutor/api/routers/reading.py:get_transcript]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/units/{locator}` | `[deeptutor/api/routers/reading.py:get_unit]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/revisions` | `[deeptutor/api/routers/reading.py:list_material_revisions]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials/{material_id}/revisions/{revision}/units/{locator}` | `[deeptutor/api/routers/reading.py:get_revision_unit]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials/{material_id}/raw` | `[deeptutor/api/routers/reading.py:get_raw]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/render` | `[deeptutor/api/routers/reading.py:get_render]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/assets/{asset_name}` | `[deeptutor/api/routers/reading.py:get_snapshot_asset]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/media` | `[deeptutor/api/routers/reading.py:list_material_media]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials/{material_id}/media/{name}` | `[deeptutor/api/routers/reading.py:get_material_media]` | mount: `require_learning_surface` |
| GET | `/api/reading/materials/{material_id}/annotations` | `[deeptutor/api/routers/reading.py:list_annotations]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/position` | `[deeptutor/api/routers/reading.py:get_position]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PUT | `/api/reading/materials/{material_id}/position` | `[deeptutor/api/routers/reading.py:save_position]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/bookmarks` | `[deeptutor/api/routers/reading.py:list_bookmarks]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| POST | `/api/reading/materials/{material_id}/bookmarks` | `[deeptutor/api/routers/reading.py:add_bookmark]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/materials/{material_id}/bookmarks/{bookmark_id}` | `[deeptutor/api/routers/reading.py:delete_bookmark]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| PUT | `/api/reading/materials/{material_id}/annotations` | `[deeptutor/api/routers/reading.py:save_annotation]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| DELETE | `/api/reading/materials/{material_id}/annotations/{annotation_id}` | `[deeptutor/api/routers/reading.py:delete_annotation]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |
| GET | `/api/reading/materials/{material_id}/export` | `[deeptutor/api/routers/reading.py:export]` | mount: `require_learning_surface`; local policy/scope calls: `assert_learning_material` |

### Handler contracts

- `[deeptutor/api/routers/reading.py:list_library_materials]`: `async list_library_materials(search: str=Query(default='', max_length=200), status: Literal['queued', 'processing', 'ready', 'failed'] \| None=None, library_filter: Literal['all', 'unassigned', 'processing', 'failed']=Query(default='all', alias='filter')) -> dict[str, Any]`. Every material the owner has, with the collections holding each one.
- `[deeptutor/api/routers/reading.py:duplicate_check]`: `async duplicate_check(payload: DuplicateCheckRequest) -> dict[str, Any]`. Say what the library already holds, before anything is uploaded. Imported AVEN calls: `url_material_id`.
- `[deeptutor/api/routers/reading.py:import_urls]`: `async import_urls(payload: UrlImportRequest, background_tasks: BackgroundTasks) -> dict[str, Any]`. Queue safe webpage, YouTube, or Bilibili imports into a workspace. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:import_zim_article]`: `async import_zim_article(payload: ZimArticleImportRequest) -> dict[str, Any]`. Open one selected Kiwix article in Immersive Reading. Imported AVEN calls: `ReadingError`, `ReadingStore`, `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:retry_import]`: `async retry_import(material_id: str, background_tasks: BackgroundTasks) -> dict[str, Any]`. Imported AVEN calls: `MaterialNotFound`, `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:list_workspaces]`: `async list_workspaces(search: str=Query(default='', max_length=200)) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:list_workspace_index]`: `async list_workspace_index() -> dict[str, Any]`. Just enough to *name* a collection: id and title.
- `[deeptutor/api/routers/reading.py:create_workspace]`: `async create_workspace(payload: WorkspaceCreateRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:get_workspace]`: `async get_workspace(workspace_id: str) -> dict[str, Any]`. Imported AVEN calls: `MaterialNotFound`.
- `[deeptutor/api/routers/reading.py:get_workspace_ask_hint]`: `async get_workspace_ask_hint(workspace_id: str, session_id: str='', locator: int \| None=None, selection: str='') -> dict[str, Any]`. One question the learner could ask about their current reading context.
- `[deeptutor/api/routers/reading.py:update_workspace]`: `async update_workspace(workspace_id: str, payload: WorkspaceUpdateRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:delete_workspace]`: `async delete_workspace(workspace_id: str) -> dict[str, Any]`. Imported AVEN calls: `MaterialNotFound`.
- `[deeptutor/api/routers/reading.py:add_workspace_material]`: `async add_workspace_material(workspace_id: str, payload: WorkspaceMaterialRequest) -> dict[str, Any]`. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:reorder_workspace_materials]`: `async reorder_workspace_materials(workspace_id: str, payload: WorkspaceReorderRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:activate_workspace_material]`: `async activate_workspace_material(workspace_id: str, material_id: str) -> dict[str, Any]`. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:remove_workspace_material]`: `async remove_workspace_material(workspace_id: str, material_id: str) -> dict[str, Any]`. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:list_reading_sessions]`: `async list_reading_sessions(workspace_id: str) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:create_reading_session]`: `async create_reading_session(workspace_id: str, payload: ReadingSessionCreateRequest) -> dict[str, Any]`. Imported AVEN calls: `MaterialNotFound`, `ReadingError`, `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:rename_reading_session]`: `async rename_reading_session(workspace_id: str, session_id: str, payload: ReadingSessionRenameRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:delete_reading_session]`: `async delete_reading_session(workspace_id: str, session_id: str) -> dict[str, Any]`. Imported AVEN calls: `MaterialNotFound`.
- `[deeptutor/api/routers/reading.py:link_reading_session]`: `async link_reading_session(workspace_id: str, session_id: str, payload: ReadingSessionLinkRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:unlink_reading_session]`: `async unlink_reading_session(workspace_id: str, session_id: str, target_session_id: str) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:organize_reading_notes]`: `async organize_reading_notes(workspace_id: str, payload: OrganizeNotesRequest) -> dict[str, Any]`. Imported AVEN calls: `ReadingStore`.
- `[deeptutor/api/routers/reading.py:capture_reading_to_notebook]`: `async capture_reading_to_notebook(workspace_id: str, payload: NotebookCaptureRequest) -> dict[str, Any]`. Imported AVEN calls: `ReadingStore`.
- `[deeptutor/api/routers/reading.py:supported_formats]`: `async supported_formats() -> SupportedFormats`. What the reader accepts — the single source of truth for the file picker.
- `[deeptutor/api/routers/reading.py:list_materials]`: `async list_materials() -> list[MaterialInfo]`.
- `[deeptutor/api/routers/reading.py:upload_material]`: `async upload_material(background_tasks: BackgroundTasks, file: UploadFile=File(...), reuse: bool=Query(default=True)) -> MaterialDetail`. Ingest an uploaded document and return it ready to read. Imported AVEN calls: `ReadingIngestionService`, `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:get_material]`: `async get_material(material_id: str) -> MaterialDetail`. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:epub_pairing_candidates]`: `async epub_pairing_candidates(material_id: str) -> list[dict[str, Any]]`. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:epub_pairings]`: `async epub_pairings() -> list[dict[str, Any]]`.
- `[deeptutor/api/routers/reading.py:create_epub_pairing]`: `async create_epub_pairing(payload: EpubPairingRequest) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:remove_epub_pairing]`: `async remove_epub_pairing(pairing_id: str) -> dict[str, Any]`.
- `[deeptutor/api/routers/reading.py:delete_material]`: `async delete_material(material_id: str) -> dict[str, Any]`. Imported AVEN calls: `assert_learning_material_mutation`.
- `[deeptutor/api/routers/reading.py:get_transcript]`: `async get_transcript(material_id: str) -> dict[str, Any]`. Every transcript segment of a timed material, in one response. Imported AVEN calls: `ReadingError`, `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:get_unit]`: `async get_unit(material_id: str, locator: int) -> UnitText`. One unit's text — the reader's text view, and the only view for non-PDFs. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:list_material_revisions]`: `async list_material_revisions(material_id: str) -> list[dict[str, Any]]`. Prior immutable snapshots retained when a URL is cleaned/refetched.
- `[deeptutor/api/routers/reading.py:get_revision_unit]`: `async get_revision_unit(material_id: str, revision: int, locator: int) -> UnitText`. Imported AVEN calls: `MaterialNotFound`.
- `[deeptutor/api/routers/reading.py:get_raw]`: `async get_raw(material_id: str) -> FileResponse`. The original bytes, for the faithful viewer. Serves Range requests.
- `[deeptutor/api/routers/reading.py:get_render]`: `async get_render(material_id: str) -> FileResponse`. Serve a browser-ready EPUB archive, or the original for other formats.
- `[deeptutor/api/routers/reading.py:get_snapshot_asset]`: `async get_snapshot_asset(material_id: str, asset_name: str) -> FileResponse`. Serve one authenticated, MIME-sniffed image captured with a web page. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:list_material_media]`: `async list_material_media(material_id: str) -> list[dict[str, Any]]`. The embedded-image index (name / locator / mime / size), empty if none.
- `[deeptutor/api/routers/reading.py:get_material_media]`: `async get_material_media(material_id: str, name: str) -> FileResponse`. One embedded image's bytes, for the reader pane's media strip.
- `[deeptutor/api/routers/reading.py:list_annotations]`: `async list_annotations(material_id: str) -> list[AnnotationInfo]`. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:get_position]`: `async get_position(material_id: str) -> PositionInfo`. Return the user's last durable viewport for this material. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:save_position]`: `async save_position(material_id: str, payload: PositionPayload) -> PositionInfo`. Persist a validated numeric locator plus an optional renderer anchor. Imported AVEN calls: `ReadingPosition`, `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:list_bookmarks]`: `async list_bookmarks(material_id: str) -> BookmarkList`. Every place the reader has kept in this material, in reading order. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:add_bookmark]`: `async add_bookmark(material_id: str, payload: BookmarkPayload) -> BookmarkInfo`. Keep one place. Bookmarking an already-kept locator returns that one. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:delete_bookmark]`: `async delete_bookmark(material_id: str, bookmark_id: str) -> dict[str, bool]`. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:save_annotation]`: `async save_annotation(material_id: str, payload: AnnotationPayload) -> AnnotationInfo`. Create or update one annotation (id absent = create). Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:delete_annotation]`: `async delete_annotation(material_id: str, annotation_id: str) -> dict[str, Any]`. Imported AVEN calls: `assert_learning_material`.
- `[deeptutor/api/routers/reading.py:export]`: `async export(material_id: str, fmt: Literal['auto', 'pdf', 'markdown']=Query('auto')) -> Response`. Download the material with its annotations applied. Imported AVEN calls: `assert_learning_material`, `export_material`.

- `[deeptutor/api/routers/reading.py:record_receipt]`: `async record_receipt(body: ReceiptRequest) -> Response`. Stores one draw receipt for a reader action (`ReceiptStore().record` in a worker thread; the server stamps the time). Checks only that the session belongs to the caller, the enums and the bounds; it never checks at write time that the target was emitted, because the turn's events are persisted after the stream. Works after the turn has ended. Returns 204 with no body.
- `[deeptutor/api/routers/reading.py:list_receipts]`: `async list_receipts(session_id: str=Query(min_length=1, max_length=200)) -> list[ReceiptRow]`. The session's receipts validated against its latest 20 turns and folded per (turn, target, surface) (see domain-reading, draw receipts). The router only adapts; folding and validation live in `deeptutor/reading/receipts.py`.

### Local schema / class surface

- `[deeptutor/api/routers/reading.py:MaterialInfo]` extends `BaseModel`. Declared fields/default expressions: `material_id: str`; `filename: str`; `unit: str`; `unit_count: int`; `mime: str = ''`; `title: str = ''`; `byte_size: int = 0`; `char_count: int = 0`; `created_at: float = 0.0`; `has_raw_view: bool = False`; `render_mode: Literal['text', 'pdf', 'epub', 'video', 'audio'] = 'text'`; `extractor: str = ''`; `content_format: Literal['plain_text', 'web_markdown'] = 'plain_text'`; `source_type: str = 'upload'`; `source_url: str = ''`; `revision: int = 1`; `annotation_count: int = 0`.
- `[deeptutor/api/routers/reading.py:MaterialDetail]` extends `MaterialInfo`. Declared fields/default expressions: `outline: list[dict[str, Any]] = Field(default_factory=list)`; `outline_text: str = ''`; `unit_refs: list[dict[str, Any]] = Field(default_factory=list)`; `page_label_runs: list[list[int]] = Field(default_factory=list)`; `text_extractable: bool = True`. `_detail` fills `outline` from `outline_for` (a PDF without bookmarks gets the derived outline), `title` from `display_title` (empty stays empty), and `page_label_runs` as `[[first, last, offset], ...]` from `page_labels` (locators `first..last` are printed `locator + offset`), and `text_extractable` from `text_extractable` (false for an image-only material, a scan stored as marker-only pages before scans were refused at ingest; persisted with the derived structure, so it costs nothing after the first call per revision). Every async route that returns a `MaterialDetail` (`get_material`, `upload_material`, `material_from_attachment`) builds it with `asyncio.to_thread(_detail, …)` or `asyncio.to_thread(_detail_for, store, material_id)` (manifest read in the same worker call), because the first call after a restart derives a book's outline and printed page numbers; `upload_material` also runs `store.ingest` in a worker thread.
- `[deeptutor/api/routers/reading.py:UnitText]` extends `BaseModel`. Declared fields/default expressions: `locator: int`; `unit: str`; `text: str`.
- `[deeptutor/api/routers/reading.py:TextQuoteSelectorPayload]` extends `BaseModel`. Declared fields/default expressions: `type: Literal['TextQuoteSelector']`; `exact: str = Field(min_length=1, max_length=2000)`; `prefix: str = Field(default='', max_length=128)`; `suffix: str = Field(default='', max_length=128)`.
- `[deeptutor/api/routers/reading.py:TextPositionSelectorPayload]` extends `BaseModel`. Declared fields/default expressions: `type: Literal['TextPositionSelector']`; `start: int = Field(ge=0)`; `end: int = Field(gt=0)`. Methods: `ordered(self) -> 'TextPositionSelectorPayload'`.
- `[deeptutor/api/routers/reading.py:AnnotationPayload]` extends `BaseModel`. An annotation as the reader sends it. Declared fields/default expressions: `annotation_id: str = ''`; `locator: int = Field(ge=1)`; `kind: Literal['highlight', 'underline', 'note', 'citation'] = 'highlight'`; `color: str = 'yellow'`; `quote: str = Field(default='', max_length=2000)`; `note: str = ''`; `rects: list[list[float]] = Field(default_factory=list)`; `source_anchor: str = Field(default='', max_length=4096)`; `selectors: list[TextQuoteSelectorPayload \| TextPositionSelectorPayload] = Field(default_factory=list, max_length=2)`. Methods: `to_annotation(self) -> Annotation`.
- `[deeptutor/api/routers/reading.py:AnnotationInfo]` extends `BaseModel`. Declared fields/default expressions: `annotation_id: str`; `locator: int`; `material_revision: int = 1`; `kind: str`; `color: str`; `quote: str`; `note: str`; `rects: list[list[float]]`; `source_anchor: str = ''`; `selectors: list[dict[str, Any]] = Field(default_factory=list)`; `author: str`; `created_at: float`; `updated_at: float`.
- `[deeptutor/api/routers/reading.py:PositionPayload]` extends `BaseModel`. Declared fields/default expressions: `locator: int = Field(ge=1)`; `source_anchor: str = Field(default='', max_length=4096)`; `percentage: float \| None = Field(default=None, ge=0.0, le=1.0)`.
- `[deeptutor/api/routers/reading.py:PositionInfo]` extends `PositionPayload`. Declared fields/default expressions: `percentage: float = 0.0`; `updated_at: float = 0.0`.
- `[deeptutor/api/routers/reading.py:BookmarkPayload]` extends `BaseModel`. Declared fields/default expressions: `locator: int = Field(ge=1)`; `label: str = Field(default='', max_length=200)`; `source_anchor: str = Field(default='', max_length=4096)`.
- `[deeptutor/api/routers/reading.py:BookmarkInfo]` extends `BookmarkPayload`. Declared fields/default expressions: `bookmark_id: str`; `created_at: float = 0.0`.
- `[deeptutor/api/routers/reading.py:BookmarkList]` extends `BaseModel`. Declared fields/default expressions: `bookmarks: list[BookmarkInfo]`.
- `[deeptutor/api/routers/reading.py:SupportedFormats]` extends `BaseModel`. Declared fields/default expressions: `extensions: list[str]`; `max_bytes: int`; `raw_view_extensions: list[str]`.
- `[deeptutor/api/routers/reading.py:EpubPairingRequest]` extends `BaseModel`. Declared fields/default expressions: `english_material_id: str`; `chinese_material_id: str`.
- `[deeptutor/api/routers/reading.py:UrlImportRequest]` extends `BaseModel`. Declared fields/default expressions: `urls: list[str] = Field(min_length=1, max_length=50)`; `workspace_id: str = ''`; `workspace_title: str = ''`.
- `[deeptutor/api/routers/reading.py:ZimArticleImportRequest]` extends `BaseModel`. Declared fields/default expressions: `kb_ref: str = Field(min_length=1, max_length=300)`; `article_path: str = Field(min_length=1, max_length=2048)`; `title: str = Field(default='', max_length=300)`; `workspace_id: str = ''`.
- `[deeptutor/api/routers/reading.py:WorkspaceCreateRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str = Field(default='Untitled collection', max_length=300)`; `description: str = Field(default='', max_length=2000)`; `color: str = Field(default='', max_length=32)`; `material_ids: list[str] = Field(default_factory=list, max_length=100)`.
- `[deeptutor/api/routers/reading.py:WorkspaceUpdateRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str \| None = Field(default=None, max_length=300)`; `description: str \| None = Field(default=None, max_length=2000)`; `color: str \| None = Field(default=None, max_length=32)`.
- `[deeptutor/api/routers/reading.py:WorkspaceMaterialRequest]` extends `BaseModel`. Declared fields/default expressions: `material_id: str`; `make_active: bool = False`.
- `[deeptutor/api/routers/reading.py:WorkspaceReorderRequest]` extends `BaseModel`. Declared fields/default expressions: `material_ids: list[str] = Field(min_length=1, max_length=100)`.
- `[deeptutor/api/routers/reading.py:ReadingSessionCreateRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str = Field(default='New reading conversation', max_length=100)`; `active_material_id: str = ''`.
- `[deeptutor/api/routers/reading.py:ReadingSessionRenameRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str = Field(min_length=1, max_length=100)`.
- `[deeptutor/api/routers/reading.py:ReadingSessionLinkRequest]` extends `BaseModel`. Declared fields/default expressions: `target_session_id: str`.
- `[deeptutor/api/routers/reading.py:DuplicateFileQuery]` extends `BaseModel`. Declared fields/default expressions: `filename: str = Field(default='', max_length=512)`; `content_id: str = Field(default='', max_length=64)`; `size_bytes: int = 0`; `mime: str = Field(default='', max_length=128)`.
- `[deeptutor/api/routers/reading.py:DuplicateCheckRequest]` extends `BaseModel`. Declared fields/default expressions: `files: list[DuplicateFileQuery] = Field(default_factory=list, max_length=50)`; `urls: list[str] = Field(default_factory=list, max_length=50)`.
- `[deeptutor/api/routers/reading.py:OrganizeNotesRequest]` extends `BaseModel`. Declared fields/default expressions: `material_ids: list[str] = Field(default_factory=list, max_length=100)`.
- `[deeptutor/api/routers/reading.py:NotebookCaptureRequest]` extends `OrganizeNotesRequest`. Declared fields/default expressions: `notebook_ids: list[str] = Field(min_length=1, max_length=20)`; `title: str = Field(default='', max_length=300)`; `summary: str = Field(default='', max_length=1000)`.

- `[deeptutor/api/routers/reading.py:ReceiptRequest]` extends `BaseModel`. Declared fields: `session_id: str = Field(min_length=1, max_length=200)`; `turn_id: str \| None = Field(default=None, max_length=200)`; `target_id: str = Field(min_length=1, max_length=300)`; `surface: Literal['peek', 'panel']`; `state: Literal['drawn', 'visible', 'held', 'hidden', 'failed', 'off_page']`.
- `[deeptutor/api/routers/reading.py:ReceiptRow]` extends `BaseModel`. Declared fields: `turn_id: str \| None`; `target_id: str`; `surface: str`; `state: str`; `ever_visible: bool`; `updated_at: float`.

### Schema validation and normalization

These rules come from class-validator bodies as well as Field declarations. Conditions below identify surrounding source control contexts; they do not claim that a condition alone is a complete acceptance predicate.

- `[deeptutor/api/routers/reading.py:TextPositionSelectorPayload.ordered]`:
  - Rejects via `ValueError('selector end must be greater than start')` in `if self.end <= self.start`.
  - Rejects via `ValueError(f'selector span must not exceed {MAX_TEXT_SELECTOR_CHARS} characters')` in `if self.end - self.start > MAX_TEXT_SELECTOR_CHARS`.
  - Returns `self`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.learning.storage`, `deeptutor.multi_user.knowledge_access`, `deeptutor.multi_user.learning_access`, `deeptutor.reading`, `deeptutor.reading.captions`, `deeptutor.reading.catalog_models`, `deeptutor.reading.epub_bilingual`, `deeptutor.reading.extract`, `deeptutor.reading.ingestion`, `deeptutor.reading.knowledge_capture`, `deeptutor.reading.models`, `deeptutor.services.rag.pipelines.kiwix.client`, `deeptutor.services.reading_hints`, `deeptutor.services.session`, `deeptutor.services.session.workspace_preferences`, `deeptutor.services.web_source.snapshot_assets`, `deeptutor.services.workspace.knowledge`, `deeptutor.utils.document_extractor`, `deeptutor.utils.document_validator`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/reading`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

- `[deeptutor/api/routers/reading.py:list_library_materials]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:duplicate_check]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:import_urls]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:import_zim_article]` contains explicit failure outcomes: `ReadingError('Select a connected Kiwix knowledge base.')`; `ReadingError('The selected ZIM article has no readable text.')`; `HTTPException(status_code=400, detail=str(exc))`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:retry_import]` contains explicit failure outcomes: `MaterialNotFound(f'material {material_id!r} not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:list_workspaces]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:list_workspace_index]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:create_workspace]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:get_workspace]` contains explicit failure outcomes: `MaterialNotFound(f'reading workspace {workspace_id!r} not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:update_workspace]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:delete_workspace]` contains explicit failure outcomes: `MaterialNotFound(f'reading workspace {workspace_id!r} not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:add_workspace_material]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:reorder_workspace_materials]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:activate_workspace_material]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:remove_workspace_material]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:list_reading_sessions]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:create_reading_session]` contains explicit failure outcomes: `MaterialNotFound(f'reading workspace {workspace_id!r} not found')`; `ReadingError('active material does not belong to this reading workspace')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:rename_reading_session]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:delete_reading_session]` contains explicit failure outcomes: `MaterialNotFound('reading session not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:link_reading_session]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:unlink_reading_session]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:organize_reading_notes]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:capture_reading_to_notebook]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:list_materials]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:upload_material]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='The upload has no filename.')`; `_http_error(exc)`; `HTTPException(status_code=400, detail=f'{filename} is empty.')`; `HTTPException(status_code=413, detail=f'{filename} exceeds the {MAX_MATERIAL_BYTES // (1024 * 1024)} MB limit.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:get_material]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:epub_pairing_candidates]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:create_epub_pairing]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:remove_epub_pairing]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='EPUB pairing not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:delete_material]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'material {material_id!r} not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:get_transcript]` contains explicit failure outcomes: `ReadingError('this material has no timed transcript')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:get_unit]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:list_material_revisions]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:get_revision_unit]` contains explicit failure outcomes: `MaterialNotFound(f'revision {revision} not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:_material_file_response]` contains explicit failure outcomes: `HTTPException(status_code=404, detail=f'{manifest.filename} has no stored original to render.')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:get_snapshot_asset]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Snapshot image not found.')`; `HTTPException(status_code=404, detail='Snapshot image is invalid.')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:list_material_media]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:get_material_media]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='No such image in this material.')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:list_annotations]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:get_position]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:save_position]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:list_bookmarks]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:add_bookmark]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:delete_bookmark]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Bookmark not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:save_annotation]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:delete_annotation]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='annotation not found')`; `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/reading.py:export]` contains explicit failure outcomes: `_http_error(exc)`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/reading.py:organize_reading_notes]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(organize_workspace_notes, workspace_id, material_ids=payload.material_ids, catalog=catalog, reading_store=ReadingStore(catalog.root))`.
- `[deeptutor/api/routers/reading.py:capture_reading_to_notebook]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(send_workspace_to_notebook, workspace_id, payload.notebook_ids, material_ids=payload.material_ids, title=payload.title, summary=payload.summary, catalog=catalog, reading_store=ReadingStore(catalog.root))`.
- `[deeptutor/api/routers/reading.py:upload_material]` contains these I/O/task/response-producing calls on its execution branches: `shutil.rmtree(tmp_dir, ignore_errors=True)`.
- `[deeptutor/api/routers/reading.py:epub_pairing_candidates]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(recommend_epub_candidates, _store(), material_id)`.
- `[deeptutor/api/routers/reading.py:create_epub_pairing]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(create_epub_pairing, _store(), payload.english_material_id, payload.chinese_material_id)`.
- `[deeptutor/api/routers/reading.py:remove_epub_pairing]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(delete_epub_pairing, _store(), pairing_id)`.
- `[deeptutor/api/routers/reading.py:_material_file_response]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path, media_type=manifest.mime or 'application/octet-stream', filename=manifest.filename, content_disposition_type='inline')`.
- `[deeptutor/api/routers/reading.py:get_snapshot_asset]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path, media_type=mime, filename=path.name, content_disposition_type='inline', headers={'Cache-Control': 'private, max-age=31536000, immutable', 'X-Content-Type-Options': 'nosniff'})`.
- `[deeptutor/api/routers/reading.py:get_material_media]` contains these I/O/task/response-producing calls on its execution branches: `FileResponse(path, media_type=mime or 'image/png', filename=name, content_disposition_type='inline')`.
- `[deeptutor/api/routers/reading.py:save_position]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(_record_reading_position, material_id, locator=saved.locator, percentage=saved.percentage)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.
