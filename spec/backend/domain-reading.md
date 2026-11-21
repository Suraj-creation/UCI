# Locator-based reading domain

## Overview

Reading separates format extraction, locator-addressed pure search, durable content storage, private catalog/workspaces, service composition, export and source-grounded extensions. Content hashes share extracted bytes/units while catalog material ids retain independent titles, annotations and positions.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/reading/__init__.py](../../deeptutor/reading/__init__.py) | Immersive reading engine — materials, locators, annotations, export. |
| [deeptutor/reading/_grounding.py](../../deeptutor/reading/_grounding.py) | Shared text-window helpers for source-grounded reading extensions. |
| [deeptutor/reading/captions.py](../../deeptutor/reading/captions.py) | Vision-derived captions for a material's embedded images. |
| [deeptutor/reading/catalog_models.py](../../deeptutor/reading/catalog_models.py) | Typed records for the private Immersive Reading library. |
| [deeptutor/reading/catalog_store.py](../../deeptutor/reading/catalog_store.py) | SQLite catalog for private Immersive Reading workspaces. |
| [deeptutor/reading/epub_bilingual.py](../../deeptutor/reading/epub_bilingual.py) | Explicit EPUB pairing metadata. |
| [deeptutor/reading/evidence.py](../../deeptutor/reading/evidence.py) | Evidence anchors: one matcher for whether a quote is in a unit and where, plus PDF page geometry. |
| [deeptutor/reading/page_labels.py](../../deeptutor/reading/page_labels.py) | Printed page numbers read from running heads, trusted only inside runs of consistently numbered pages. |
| [deeptutor/reading/export.py](../../deeptutor/reading/export.py) | Export a material together with the marks the reader made on it. |
| [deeptutor/reading/extensions.py](../../deeptutor/reading/extensions.py) | Schema-driven extension protocol for Immersive Reading. |
| [deeptutor/reading/extract.py](../../deeptutor/reading/extract.py) | Cut a source file into addressable units (the locator space). |
| [deeptutor/reading/ingestion.py](../../deeptutor/reading/ingestion.py) | Unified URL and media ingestion for Immersive Reading. |
| [deeptutor/reading/knowledge_capture.py](../../deeptutor/reading/knowledge_capture.py) | Turn reading annotations into durable Notebook and Mastery sources. |
| [deeptutor/reading/models.py](../../deeptutor/reading/models.py) | Data model for immersive reading — materials, locators, annotations. |
| [deeptutor/reading/page_render.py](../../deeptutor/reading/page_render.py) | Whole-page raster fallback for the reading viewport. |
| [deeptutor/reading/quiz.py](../../deeptutor/reading/quiz.py) | Source-grounded quiz generation for Immersive Reading. |
| [deeptutor/reading/read_aloud.py](../../deeptutor/reading/read_aloud.py) | Built-in browser speech extension for Immersive Reading. |
| [deeptutor/reading/references.py](../../deeptutor/reading/references.py) | Stable, revision-bound reading-unit references for ordinary chat turns. |
| [deeptutor/reading/refresh.py](../../deeptutor/reading/refresh.py) | Batch re-extraction for already-ingested reading materials. |
| [deeptutor/reading/search.py](../../deeptutor/reading/search.py) | Locator-addressed full-text search over one material. |
| [deeptutor/reading/service.py](../../deeptutor/reading/service.py) | Composition layer over the reading engine. |
| [deeptutor/reading/store.py](../../deeptutor/reading/store.py) | On-disk store for reading materials and their annotations. |
| [deeptutor/reading/study_guidance.py](../../deeptutor/reading/study_guidance.py) | Source-grounded study guidance for Immersive Reading. |
| [deeptutor/reading/translation.py](../../deeptutor/reading/translation.py) | Source-grounded translation help for Immersive Reading. |
| [deeptutor/reading/vocabulary.py](../../deeptutor/reading/vocabulary.py) | Source-grounded vocabulary help for Immersive Reading. |

## Interface

- `normalized_with_map(value: str) -> tuple[str, list[int]]` [deeptutor/reading/_grounding.py:normalized_with_map] — Collapse whitespace while retaining an index for every output character.
- `selection_range(text: str, selection: str) -> tuple[int, int] | None` [deeptutor/reading/_grounding.py:selection_range].
- `evidence_key(value: str) -> str` [deeptutor/reading/_grounding.py:evidence_key] — A comparison form for "is this quote from the text?". Review copies and legal texts number their lines in the margin, and the extractor puts each number on a line of its own ("fall short in 3 delivering"). A model quoting the passage leaves them out, and it rejoins a word the line broke with a hy...
- `grounding_context(text: str, selection: str, *, max_chars: int=MAX_GROUNDING_CONTEXT_CHARS) -> str` [deeptutor/reading/_grounding.py:grounding_context] — Return a bounded source window centered on the verified selection.
- `grounded_prompt(context: ReadingContext) -> str` [deeptutor/reading/_grounding.py:grounded_prompt] — The user-turn payload every source-grounded reading extension sends. All four of them ask the same question of the same two fields — the selection, and a bounded window of the page around it — so they ask it in one place.
- `captions_enabled() -> bool` [deeptutor/reading/captions.py:captions_enabled] — Whether the document-parsing settings opt into image captioning.
- `async caption_material_media(material_id: str, *, store: ReadingStore | None=None, force: bool=False, limit: int | None=None) -> int` [deeptutor/reading/captions.py:caption_material_media] — Caption this material's embedded images and write them back. Returns the number of captions actually written. Rows that already carry a caption are skipped unless *force* is set; *limit* caps how many images are processed in this pass. A missing or text-only LLM produces zero calls and a warning.
- `class SourceKind(str, Enum)` [deeptutor/reading/catalog_models.py:SourceKind].
- `class IngestionStatus(str, Enum)` [deeptutor/reading/catalog_models.py:IngestionStatus].
- `class MaterialRecord()` [deeptutor/reading/catalog_models.py:MaterialRecord].
- `class WorkspaceTab()` [deeptutor/reading/catalog_models.py:WorkspaceTab].
- `class WorkspaceRecord()` [deeptutor/reading/catalog_models.py:WorkspaceRecord].
- `class ReadingSessionRecord()` [deeptutor/reading/catalog_models.py:ReadingSessionRecord].
- `class ReadingCatalogStore()` [deeptutor/reading/catalog_store.py:ReadingCatalogStore] — Durable workspace metadata for one already-scoped owner.
- `recommend_epub_candidates(store: ReadingStore, material_id: str) -> list[dict[str, Any]]` [deeptutor/reading/epub_bilingual.py:recommend_epub_candidates] — Return likely alternate-language editions for explicit confirmation.
- `list_epub_pairings(store: ReadingStore) -> list[dict[str, Any]]` [deeptutor/reading/epub_bilingual.py:list_epub_pairings].
- `create_epub_pairing(store: ReadingStore, english_material_id: str, chinese_material_id: str) -> dict[str, Any]` [deeptutor/reading/epub_bilingual.py:create_epub_pairing] — Record an explicit reader-confirmed pair without deriving a material.
- `delete_epub_pairing(store: ReadingStore, pairing_id: str) -> bool` [deeptutor/reading/epub_bilingual.py:delete_epub_pairing] — Remove the pairing record while preserving both source materials.
- `delete_epub_pairings_for_material(store: ReadingStore, material_id: str) -> int` [deeptutor/reading/epub_bilingual.py:delete_epub_pairings_for_material] — Remove every pairing that would dangle after a material is deleted.
- `class ExportResult()` [deeptutor/reading/export.py:ExportResult] — A ready-to-download artefact.
- `export_material(store: ReadingStore, material_id: str, *, fmt: ExportFormat='auto') -> ExportResult` [deeptutor/reading/export.py:export_material] — Export *material_id*, choosing the richest available shape for ``auto``.
- `class EvidenceAnchor()` [deeptutor/reading/evidence.py:EvidenceAnchor] — Frozen description of one piece of evidence: `locator`, `start`/`end` (a character range in that unit's stored text), `text` (the source's own words for the range), `match` (`exact`|`normalised`), `occurrence`/`occurrences` (1-based index among the matches on the unit), `rects` (normalised 0..1, top-left origin, rotation applied), `prefix`/`suffix` (48 characters of context) and `continuation` (the rest of a quote that runs on to the next unit, itself an anchor). `located` is true when `rects` is non-empty. `display_text` is the words as running text (line breaks and line-end hyphens undone, continuation appended). `selectors()` returns a W3C `TextQuoteSelector` then a `TextPositionSelector`; `to_metadata()` returns `{locator, start, end, text (display_text), match, occurrence, occurrences, rects, continuation?: {locator, rects}}`.
- `class NearMiss()` [deeptutor/reading/evidence.py:NearMiss] — `matched` (the head of a quote that is in the unit) and `continues` (how the unit reads from there).
- `find_spans(text: str, quote: str) -> tuple[list[tuple[int, int]], MatchLevel | None]` [deeptutor/reading/evidence.py:find_spans] — The one matcher: every non-overlapping source range of *quote* in *text* and the level (`exact`, else `normalised`). `clean_quote` strips wrapping quote marks and ellipses first; a quote with fewer than 3 alphanumeric characters (2 when it contains CJK) matches nothing; whole-word matches are preferred over embedded ones.
- `fold(text: str, *, loose: bool=False) -> tuple[str, list[int]]` [deeptutor/reading/evidence.py:fold] — The comparison form with a source index per character (cached by `_fold`; callers treat it as read-only). `exact` tolerates only case, whitespace and line breaks, NFKC forms (ligatures, width variants), typographic quote and dash variants, zero-width characters and hyphens (including the soft hyphen U+00AD): a hyphen hanging off a word is dropped with the space or line break after it, a hyphen inside a word is dropped. `normalised` (`loose=True`) additionally drops punctuation. In both, numbers keep their separators: a `.`, `,`, `:` or hyphen between two digits and a leading minus sign are kept, and `_splits_number` rejects a match that starts or stops part-way through a number (or on a separator inside one), so "9.1" never matches "91".
- `clean_quote(quote: str) -> str` [deeptutor/reading/evidence.py:clean_quote] — A model's quote without wrapping quote marks and ellipses. `readable(text)` renders source text as one line with line-end hyphens rejoined.
- `anchor_in_unit(text: str, quote: str, *, locator: int, page: PageChars | None=None, occurrence: int=1) -> EvidenceAnchor | None` [deeptutor/reading/evidence.py:anchor_in_unit] — Anchor *quote* in one unit, choosing the 1-based `occurrence` (clamped), with rectangles from `page` when they can be derived.
- `anchor_across_units(text: str, next_text: str, quote: str, *, locator: int, page=None, next_page=None) -> EvidenceAnchor | None` [deeptutor/reading/evidence.py:anchor_across_units] — Anchor a quote that ends one unit and starts the next (always `normalised`): the head must be the last prose of the unit and the rest the first prose of the next, with at most `FURNITURE_LINES` (4) lines of at most 80 characters between them (page numbers, running heads, footnotes); neither half may split a number. The result's `continuation` is the anchor on `locator + 1`.
- `near_miss(text: str, quote: str) -> NearMiss | None` [deeptutor/reading/evidence.py:near_miss] — The longest head of the quote present in the unit (snapped back to a word or number boundary when the two part ways inside one), and how the unit continues. Never a reason to mark anything.
- `class PageChars()` [deeptutor/reading/evidence.py:PageChars] — One PDF page as the reader extracts it: `text`, a normalised box per character (`None` for line breaks) and a line index per character.
- `page_chars(raw: Path | None, locator: int) -> PageChars | None` [deeptutor/reading/evidence.py:page_chars] — Reads one PDF page with PyMuPDF `rawdict` (flags `TEXTFLAGS_TEXT`), LRU-cached per (path, mtime, locator). Boxes are normalised 0..1, top-left, rotation matrix applied, relative to the page rectangle. `None` for non-PDF, out-of-range or unreadable pages.
- `span_rects(page: PageChars, start: int, end: int) -> tuple[Rect, ...]` [deeptutor/reading/evidence.py:span_rects] — One rectangle per line for a range, merging a visual line the extractor split in two. `_rects_for` uses the range directly when the stored unit text starts with the page's character-stream text (unit text is `page.get_text()` plus optional trailing image markers). When the two extractions differ (seen on real pages: one glyph in a figure label), the quote is matched on the page's own characters and used only if it occurs there the same number of times, so the n-th match is the n-th in both; otherwise the anchor has no rects and `located` is false. In both levels a space next to a bracket or operator (`_TIGHT`: `()[]{}=+<>/|^≤≥∈×÷`) is not a difference, so "A (x)" matches "A(x)"; sentence punctuation is not in that set.
- `class LabelRun()`, `class PageLabels()`, `detect(units) -> PageLabels`, `head_numbers(text) -> set[int]` [deeptutor/reading/page_labels.py] — A page's printed number is read from its running head or foot (first or last two non-empty lines: a number alone, or with an ALL-CAPS running title on either side). It is trusted only inside a run of at least three consecutive pages with the same printed-minus-locator offset; one page with no head may sit inside a run, two in a row end it, and a page claimed by two runs gets no label. `PageLabels.label(locator)` ("" when unknown), `.locators(printed)` (every locator with that number, ascending: a merged file repeats numbers), `.ranges()` ("287–587, 359–462").
- `page_labels(store, material_id) -> PageLabels` [deeptutor/reading/service.py:page_labels] — Labels of a PDF from its stored unit text, cached per (material_id, revision); empty for other kinds. Nothing is computed at ingest, so already-ingested materials get labels too.
- `resolve_printed_page(store, material_id, printed, *, near=None) -> PrintedPage` [deeptutor/reading/service.py:resolve_printed_page] — Maps a printed number to a locator: the one nearest to `near` when it repeats, the others in `also`; `note(verb)` is the disclosure, `failure()` names the printed ranges (or says there are none).
- `locator_phrase(unit, locator, printed="") -> str` [deeptutor/reading/service.py:locator_phrase] — The one wording: "page 276" or "page 276 (printed page 548)".
- `outline_for(store, material_id) -> list[OutlineEntry]` [deeptutor/reading/service.py:outline_for] — The outline every caller shows (tools, contents block, API): the stored one, else for a PDF one derived lazily by `derive_pdf_outline` [deeptutor/reading/extract.py:derive_pdf_outline] and cached per revision. Candidates are numbered-heading lines (`7.2.1 Title`) and chapter openers (`Chapter 7` + title) in the stored text, confirmed by typography (bold or larger than the page body) with `get_text("dict")` on candidate pages only; contents pages (entries followed by page numbers, or more than 8 candidates) are skipped; a repeated (number, title) is listed once. Returns () when nothing qualifies, and callers keep the first-line fallback.
- `display_title(manifest) -> str` [deeptutor/reading/service.py:display_title] — The title to show: the manifest title, unless it is empty or a tool or web-site string (a domain, "convert", "Microsoft Word -", "untitled", a file extension), in which case the file name's stem with separators turned into spaces. Display only; stored manifests are unchanged.
- `class ReadingAction(BaseModel)` [deeptutor/reading/extensions.py:ReadingAction].
- `class ReadingExtensionManifest(BaseModel)` [deeptutor/reading/extensions.py:ReadingExtensionManifest].
- `class ReadingContext(BaseModel)` [deeptutor/reading/extensions.py:ReadingContext].
- `class ReadingExtensionResult(BaseModel)` [deeptutor/reading/extensions.py:ReadingExtensionResult].
- `class ReadingExtension(Protocol)` [deeptutor/reading/extensions.py:ReadingExtension].
- `class ReadingExtensionRegistry()` [deeptutor/reading/extensions.py:ReadingExtensionRegistry].
- `get(self, extension_id: str) -> ReadingExtension | None` [deeptutor/reading/extensions.py:ReadingExtensionRegistry.get].
- `get_reading_extension_registry(*, refresh: bool=False) -> ReadingExtensionRegistry` [deeptutor/reading/extensions.py:get_reading_extension_registry].
- `class MediaItem()` [deeptutor/reading/extract.py:MediaItem] — One embedded image pinned to the locator whose text references it.
- `class Extraction()` [deeptutor/reading/extract.py:Extraction] — The result of cutting one source file into units.
- `extract_material(path: str | Path, *, data: bytes | None=None) -> Extraction` [deeptutor/reading/extract.py:extract_material] — Cut *path* into units, dispatching on its extension. Raises :class:`ReadingError` when the file cannot be read at all, or when it yields no text — an image-only scan, for instance, which the reader would otherwise present as an empty document with no explanation. For an EPUB, ``data`` may contain...
- `split_into_sections(text: str) -> tuple[str, ...]` [deeptutor/reading/extract.py:split_into_sections] — Cut flat text into sections, preferring paragraph boundaries. Greedy accumulation up to :data:`SECTION_TARGET_CHARS`, flushing at the paragraph that crosses it. A single paragraph longer than :data:`SECTION_HARD_CHARS` is hard-split so that pathological input (one enormous line) stays addressable.
- `split_markdown_by_headings(text: str) -> tuple[tuple[str, ...], tuple[OutlineEntry, ...]]` [deeptutor/reading/extract.py:split_markdown_by_headings] — Cut article markdown at headings and map every unit to its heading. A fetched page normally starts with the synthetic title heading added by the HTML extractor. That heading alone is not meaningful article structure, so fewer than two usable headings deliberately falls back to :func:`split_into_s...
- `synthesise_outline(units: tuple[str, ...] | list[str]) -> tuple[OutlineEntry, ...]` [deeptutor/reading/extract.py:synthesise_outline] — Build a fallback outline: one row per unit, labelled by its first line. Used for every material whose format carries no structure of its own. The label matters more than it looks: without it ``material_outline`` would return a bare count and the model would have to read units blindly to find anyt...
- `first_line_label(unit: str, *, limit: int=90) -> str` [deeptutor/reading/extract.py:first_line_label] — A short human label for a unit: its heading, else its first real line.
- `class TranscriptSegment()` [deeptutor/reading/ingestion.py:TranscriptSegment].
- `class YouTubeRequest()` [deeptutor/reading/ingestion.py:YouTubeRequest].
- `class BilibiliRequest()` [deeptutor/reading/ingestion.py:BilibiliRequest].
- `class BilibiliMedia()` [deeptutor/reading/ingestion.py:BilibiliMedia].
- `url_material_id(url: str) -> str` [deeptutor/reading/ingestion.py:url_material_id] — The content id a URL import lands on. Duplicate detection has to answer "do I already have this link?" before the fetch, so the derivation lives here rather than inside the queueing path that used it.
- `class ReadingIngestionService()` [deeptutor/reading/ingestion.py:ReadingIngestionService].
- `normalize_url(url: str) -> str` [deeptutor/reading/ingestion.py:normalize_url].
- `youtube_video_id(url: str) -> str | None` [deeptutor/reading/ingestion.py:youtube_video_id].
- `bilibili_video_id(url: str) -> str | None` [deeptutor/reading/ingestion.py:bilibili_video_id].
- `parse_timestamp(value: Any) -> int` [deeptutor/reading/ingestion.py:parse_timestamp].
- `parse_youtube_url(value: str) -> YouTubeRequest` [deeptutor/reading/ingestion.py:parse_youtube_url] — Parse every native YouTube URL shape accepted by the player. Tracking parameters are deliberately dropped. A stable canonical URL deduplicates watch/Shorts/Live/embed links for the same video while keeping an explicit entry timestamp.
- `parse_bilibili_url(value: str) -> BilibiliRequest` [deeptutor/reading/ingestion.py:parse_bilibili_url] — Parse official Bilibili video and player URLs without tracking data.
- `normalize_transcript_segments(rows: Sequence[Any]) -> list[TranscriptSegment]` [deeptutor/reading/ingestion.py:normalize_transcript_segments] — Normalize caption providers under a bounded storage budget.
- `build_transcript_segments(cues: Sequence[TranscriptSegment]) -> list[TranscriptSegment]` [deeptutor/reading/ingestion.py:build_transcript_segments] — Merge subtitle flashes into stable 20–90 second learning units.
- `media_cover_url(material_id: str) -> str` [deeptutor/reading/ingestion.py:media_cover_url] — Where the poster frame captured at import time is served from.
- `class OrganizedReadingNotes()` [deeptutor/reading/knowledge_capture.py:OrganizedReadingNotes].
- `organize_workspace_notes(workspace_id: str, *, material_ids: Sequence[str]=(), catalog: ReadingCatalogStore | None=None, reading_store: ReadingStore | None=None) -> OrganizedReadingNotes` [deeptutor/reading/knowledge_capture.py:organize_workspace_notes].
- `send_workspace_to_notebook(workspace_id: str, notebook_ids: Sequence[str], *, material_ids: Sequence[str]=(), title: str='', summary: str='', catalog: ReadingCatalogStore | None=None, reading_store: ReadingStore | None=None, notebook_manager=None) -> dict[str, Any]` [deeptutor/reading/knowledge_capture.py:send_workspace_to_notebook].
- `mastery_source_records(workspace_id: str, *, material_ids: Sequence[str]=(), catalog: ReadingCatalogStore | None=None, reading_store: ReadingStore | None=None, max_chars_per_material: int=12000) -> list[dict[str, str]]` [deeptutor/reading/knowledge_capture.py:mastery_source_records] — Build bounded, source-labelled inputs for Mastery Path generation.
- `class ReadingError(RuntimeError)` [deeptutor/reading/models.py:ReadingError] — A reading operation failed in a way the user should see. Carries a user-facing message; the API layer maps it to a 4xx and the tool layer returns it as a failed :class:`~deeptutor.core.tool_protocol.ToolResult` so the model can recover instead of the turn dying.
- `class MaterialNotFound(ReadingError)` [deeptutor/reading/models.py:MaterialNotFound] — The requested material id does not exist in this user's store.
- `class ReadingUpgradeConflict(ReadingError)` [deeptutor/reading/models.py:ReadingUpgradeConflict] — A source-faithful upgrade would invalidate existing annotations.
- `class Rect()` [deeptutor/reading/models.py:Rect] — A normalised rectangle within one unit: 0..1, origin top-left.
- `class OutlineEntry()` [deeptutor/reading/models.py:OutlineEntry] — One row of a material's outline. ``level`` is 1-based nesting depth. ``title`` is the document's own heading when the format carries one (PDF bookmarks, EPUB spine titles), otherwise a synthesised first-line label so the model can still navigate by meaning rather than by guessing locators.
- `class UnitReference()` [deeptutor/reading/models.py:UnitReference] — Source address for one numeric locator in a faithful renderer.
- `class SearchHit()` [deeptutor/reading/models.py:SearchHit] — One search match, addressed by locator with surrounding context.
- `class MaterialManifest()` [deeptutor/reading/models.py:MaterialManifest] — Everything about a material except its text and its annotations.
- `class TextQuoteSelector()` [deeptutor/reading/models.py:TextQuoteSelector] — W3C TextQuoteSelector used to re-anchor text after content reflows.
- `class TextPositionSelector()` [deeptutor/reading/models.py:TextPositionSelector] — W3C TextPositionSelector in a rendered unit's text-content space.
- `parse_text_selectors(value: Any) -> tuple[TextSelector, ...]` [deeptutor/reading/models.py:parse_text_selectors] — Parse only the two bounded selector shapes supported by the reader.
- `class Annotation()` [deeptutor/reading/models.py:Annotation] — One user (or model) mark on a material. ``quote`` is the text the mark covers — it is what makes an annotation portable: the Markdown export, the chat context and the "jump back to this mark" affordance all read the quote, not the geometry. ``rects`` is optional for exactly that reason; a note at...
- `class ReadingBookmark()` [deeptutor/reading/models.py:ReadingBookmark] — A place in a material the reader chose to keep. Distinct from the reading position, which the reader never asks for: that is one automatically-updated "where I got to", overwritten every time they move. A bookmark is deliberate and plural — the three passages worth coming back to in a 400-page bo...
- `class ReadingPosition()` [deeptutor/reading/models.py:ReadingPosition] — Last durable viewport for a material.
- `page_render_record(material_id: str, locator: int) -> dict | None` [deeptutor/reading/page_render.py:page_render_record] — Render the locator's page to a JPEG when it is mainly drawn. Returns one attachment record shaped like the session's embedded-image records, or ``None`` when the material has no raw PDF, the locator is out of range, or the page has too few vector primitives (prose-only pages are already covered b...
- `page_has_render(material_id: str, locator: int) -> bool` [deeptutor/reading/page_render.py:page_has_render] — Whether the locator's page qualifies for a full-page render (probe only). Same gate as :func:`page_render_record` — raw PDF and enough vector primitives — without paying the rasterisation, so capability narration can mention the page image cheaply. Failures return ``False``.
- `class ReadingQuizExtension()` [deeptutor/reading/quiz.py:ReadingQuizExtension] — Return bounded comprehension questions grounded in the current unit.
- `class ReadAloudExtension()` [deeptutor/reading/read_aloud.py:ReadAloudExtension] — Return server-verified unit text for the browser's speech API.
- `class ResolvedReadingSource()` [deeptutor/reading/references.py:ResolvedReadingSource] — One source-index row resolved from a stored reading unit.
- `normalize_reading_references(value: Any) -> list[dict[str, Any]]` [deeptutor/reading/references.py:normalize_reading_references] — Return a bounded, deduplicated wire representation. Malformed rows are ignored rather than partially trusted. Repeated rows for the same material are merged in first-seen order.
- `resolve_reading_sources(value: Any, *, store: ReadingStore | None=None) -> list[ResolvedReadingSource]` [deeptutor/reading/references.py:resolve_reading_sources] — Resolve canonical references against the active user's reading store.
- `pdf_materials(store: ReadingStore, *, material_ids: Sequence[str] | None=None) -> list[tuple[str, str, int]]` [deeptutor/reading/refresh.py:pdf_materials] — PDF materials worth re-extracting: ``(material_id, filename, old_media)``. Only ``pymupdf``-extracted materials whose original bytes are still on disk qualify; anything else (DOCX/PPTX/EPUB/OCR text) is skipped and counted internally. Pass *material_ids* to restrict the set to specific ids.
- `async refresh_materials(store: ReadingStore, material_ids: Sequence[str] | None, *, dry_run: bool, caption: bool, caption_force: bool, limit: int | None) -> dict[str, Any]` [deeptutor/reading/refresh.py:refresh_materials] — Re-extract eligible PDFs in place and optionally caption their media. One material's failure is recorded and the loop continues. Returns a summary dict: ``processed`` / ``skipped`` / ``media_added`` / ``captions`` / ``failures`` plus per-material ``rows`` for the caller's table. *dry_run* only re...
- `class SearchResult()` [deeptutor/reading/search.py:SearchResult] — Hits for one query, plus which matching layer produced them.
- `normalise(text: str) -> str` [deeptutor/reading/search.py:normalise] — Collapse whitespace and soften punctuation for tolerant comparison.
- `terms_of(query: str) -> tuple[str, ...]` [deeptutor/reading/search.py:terms_of] — Split *query* into ranking terms, dropping noise-length fragments. CJK runs have no word separators, so ``\W+`` alone would yield one giant term and the ranking layer would degenerate into exact matching. Runs of three or more CJK characters are therefore expanded into overlapping bigrams, which ...
- `search_units(units: Iterable[tuple[int, str]], query: str, *, limit: int=DEFAULT_LIMIT) -> SearchResult` [deeptutor/reading/search.py:search_units] — Search *units* for *query*, escalating through the matching layers. ``units`` is consumed once, so a generator straight off the store is fine.
- `locate_quote(text: str, quote: str) -> int` [deeptutor/reading/search.py:locate_quote] — Character offset of *quote* in *text*, or -1. No longer used to verify quotes (`verify_quote` uses `evidence.find_spans`); `search.py` is unchanged and still serves `search_material`. Falls back to the normalised comparison so a quote that lost a line-break still verifies — the offset then points at the normalised ...
- `class RenderedUnits()` [deeptutor/reading/service.py:RenderedUnits] — Unit text prepared for a model, with an explicit truncation signal.
- `class QuoteCheck()` [deeptutor/reading/service.py:QuoteCheck] — Whether a claimed quote really appears where it was claimed. Also carries `anchor` (an `EvidenceAnchor` when verified), `also_on` (other locators with the same words, when the claimed one did not carry them) and `near` (a `NearMiss`, unverified only).
- `parse_locators(spec: str | int | Sequence[int], unit_count: int) -> list[int]` [deeptutor/reading/service.py:parse_locators] — Parse a locator spec into an ascending, de-duplicated, in-range list. Accepts an int, a sequence of ints, or a string of comma-separated numbers and ranges. Out-of-range values are dropped rather than clamped — silently turning "page 900" into "page 12" would make the model cite text the user nev...
- `render_units(store: ReadingStore, material_id: str, spec: str | int | Sequence[int], *, max_chars: int=MAX_READ_CHARS) -> RenderedUnits` [deeptutor/reading/service.py:render_units] — Read the requested units and render them with locator headers. The header format matches what the shared text extractor already emits (``--- Page 12 ---``), so a model that has seen a AVEN attachment recognises the shape without being taught twice.
- `search_material(store: ReadingStore, material_id: str, query: str, *, limit: int=12) -> SearchResult` [deeptutor/reading/service.py:search_material] — Search one material, streaming its units through the matcher.
- `verify_quote(store: ReadingStore, material_id: str, locator: int, quote: str) -> QuoteCheck` [deeptutor/reading/service.py:verify_quote] — Check that *quote* appears on *locator*, and find it if it does not. This is the guard in front of ``reader_goto``: a hallucinated quote would otherwise yank the user's viewport to an arbitrary page. When the quote turns out to live elsewhere, the real locator is reported so the caller can correc...
- `unit_timestamps(store: ReadingStore, manifest: MaterialManifest) -> dict[int, str]` [deeptutor/reading/service.py:unit_timestamps] — Locator → clock time, for timed media only. Empty for documents.
- `render_outline(store: ReadingStore, material_id: str) -> str` [deeptutor/reading/service.py:render_outline] — A compact outline for the model: one line per row, locator first.
- `material_summary(manifest: MaterialManifest) -> str` [deeptutor/reading/service.py:material_summary] — One line describing a material, for prompts and pickers.
- `content_hash(data: bytes) -> str` [deeptutor/reading/store.py:content_hash].
- `class ReadingStore()` [deeptutor/reading/store.py:ReadingStore] — Materials and annotations for one user's workspace.
- `class StudyGuidanceExtension()` [deeptutor/reading/study_guidance.py:StudyGuidanceExtension] — Return bounded guidance grounded in the learner's selected text.
- `class TranslationExtension()` [deeptutor/reading/translation.py:TranslationExtension] — Return bounded translation grounded in the learner's selected text.
- `class VocabularyExtension()` [deeptutor/reading/vocabulary.py:VocabularyExtension] — Return bounded vocabulary explanations grounded in selected text.

### Extension execution and output protocol

`[deeptutor/reading/extensions.py:ENTRY_POINT_GROUP]` is deeptutor.reading_extensions with protocol version "1". Manifests declare 1–12 toolbar actions and result types card/quiz/feedback/browser_speech; ReadingContext bounds selection to 10,000 and visible_text to 60,000 characters. Result payload JSON is limited to 64,000 characters; quiz requires 1–20 questions with 2–8 string choices. browser_speech requires nonempty text of at most 60,000 characters.

`[deeptutor/reading/extensions.py:ReadingExtensionRegistry]` validates/coerces entry points, uses one private thread worker per synchronous extension and guards active actions. A timed-out stuck synchronous handler opens a circuit because Python cannot kill it safely; async request cancellation uses the separate non-circuit path. close discards queued calls without waiting for an uncooperative handler. Enabled/revoked plugin checks apply on every all/get.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.multi_user.learning_access`: `deeptutor.multi_user.learning_access`. Import evidence: [deeptutor/reading/references.py](../../deeptutor/reading/references.py).
- `deeptutor.plugins.entry_points`: `deeptutor.plugins.entry_points`. Import evidence: [deeptutor/reading/extensions.py](../../deeptutor/reading/extensions.py).
- `deeptutor.services.config`: `deeptutor.services.config.runtime_settings`, `deeptutor.services.config.provider_runtime`. Import evidence: [deeptutor/reading/captions.py](../../deeptutor/reading/captions.py).
- `deeptutor.services.file_io`: `deeptutor.services.file_io`. Import evidence: [deeptutor/reading/epub_bilingual.py](../../deeptutor/reading/epub_bilingual.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.image_caption_cache`, `deeptutor.services.llm.image_description`, `deeptutor.services.llm`, `deeptutor.services.llm.structured_retry`. Import evidence: [deeptutor/reading/captions.py](../../deeptutor/reading/captions.py).
- `deeptutor.services.model_selection`: `deeptutor.services.model_selection.tasks`. Import evidence: [deeptutor/reading/quiz.py](../../deeptutor/reading/quiz.py).
- `deeptutor.services.notebook`: `deeptutor.services.notebook`. Import evidence: [deeptutor/reading/knowledge_capture.py](../../deeptutor/reading/knowledge_capture.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/reading/catalog_store.py](../../deeptutor/reading/catalog_store.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.language`. Import evidence: [deeptutor/reading/quiz.py](../../deeptutor/reading/quiz.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.pipelines.llamaindex.config`. Import evidence: [deeptutor/reading/captions.py](../../deeptutor/reading/captions.py).
- `deeptutor.services.voice`: `deeptutor.services.voice`. Import evidence: [deeptutor/reading/ingestion.py](../../deeptutor/reading/ingestion.py).
- `deeptutor.services.web_source`: `deeptutor.services.web_source.markdown`, `deeptutor.services.web_source.snapshot_assets`. Import evidence: [deeptutor/reading/ingestion.py](../../deeptutor/reading/ingestion.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`. Import evidence: [deeptutor/reading/ingestion.py](../../deeptutor/reading/ingestion.py).
- `deeptutor.tools.web_fetch`: `deeptutor.tools.web_fetch`. Import evidence: [deeptutor/reading/ingestion.py](../../deeptutor/reading/ingestion.py).
- `deeptutor.utils.document_extractor`: `deeptutor.utils.document_extractor`. Import evidence: [deeptutor/reading/extract.py](../../deeptutor/reading/extract.py).
- `deeptutor.utils.document_images`: `deeptutor.utils.document_images`. Import evidence: [deeptutor/reading/extract.py](../../deeptutor/reading/extract.py).
- `deeptutor.utils.document_validator`: `deeptutor.utils.document_validator`. Import evidence: [deeptutor/reading/extract.py](../../deeptutor/reading/extract.py).
- `deeptutor.utils.json_parser`: `deeptutor.utils.json_parser`. Import evidence: [deeptutor/reading/translation.py](../../deeptutor/reading/translation.py).
- `deeptutor.video_learning.service`: `deeptutor.video_learning.service`. Import evidence: [deeptutor/reading/ingestion.py](../../deeptutor/reading/ingestion.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/capabilities/course_study/capability.py](../../deeptutor/capabilities/course_study/capability.py), [deeptutor/capabilities/course_study/tools.py](../../deeptutor/capabilities/course_study/tools.py), [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py), [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py), [deeptutor/capabilities/reading/tools.py](../../deeptutor/capabilities/reading/tools.py), [deeptutor/video_learning/reading_migration.py](../../deeptutor/video_learning/reading_migration.py).

## Invariants

- `verify_quote` decides with `evidence` only (not `search.locate_quote`/`search_units`). Order: the claimed locator, then across to the next locator, then every other unit; the nearest to the claimed locator is chosen and the rest are listed in `also_on`. Verdict and geometry come from the same match, and a quote with no match returns `near` for the claimed unit. A range that cannot be tied to page geometry yields an anchor with no rects, never a guessed one.
- Locators are one-indexed format units; parse_locators returns sorted unique in-range selections and raises when nothing remains, rather than clamping a nonexistent page. Quote verification can report a real alternate locator before a reader jump. EPUB pair recommendations do not enable bilingual behavior until explicit confirmation.

## Side Effects

- Reads/decodes source files, stores per-unit text/raw/media and atomic JSON under locks, mutates SQLite catalog/UI state, exports annotated PDF/Markdown, and performs explicitly model-gated image captions or grounded reading extension calls.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/reading/__init__.py deeptutor/reading/_grounding.py deeptutor/reading/captions.py deeptutor/reading/catalog_models.py deeptutor/reading/catalog_store.py deeptutor/reading/epub_bilingual.py deeptutor/reading/export.py deeptutor/reading/extensions.py deeptutor/reading/extract.py deeptutor/reading/ingestion.py deeptutor/reading/knowledge_capture.py deeptutor/reading/models.py deeptutor/reading/page_render.py deeptutor/reading/quiz.py deeptutor/reading/read_aloud.py deeptutor/reading/references.py deeptutor/reading/refresh.py deeptutor/reading/search.py deeptutor/reading/service.py deeptutor/reading/store.py deeptutor/reading/study_guidance.py deeptutor/reading/translation.py deeptutor/reading/vocabulary.py`. These commands are documented, not executed here.
