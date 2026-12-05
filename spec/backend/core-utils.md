# Shared document, JSON and network helpers

## Overview

Utilities provide document extraction, JSON recovery, language and formatting helpers, plus a provider circuit breaker and private-file helpers. Extraction is a source-reading boundary used by reading, co-writer and isolated runtime workers.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/utils/archive_extractor.py](../../deeptutor/utils/archive_extractor.py) | Safe extraction of user-uploaded ZIP archives. |
| [deeptutor/utils/bibtex_converter.py](../../deeptutor/utils/bibtex_converter.py) | Convert BibTeX source into readable Markdown for retrieval. |
| [deeptutor/utils/config_manager.py](../../deeptutor/utils/config_manager.py) | Implementation module; public definitions are cited below. |
| [deeptutor/utils/document_extractor.py](../../deeptutor/utils/document_extractor.py) | Document text extraction for chat attachments. |
| [deeptutor/utils/document_images.py](../../deeptutor/utils/document_images.py) | Embedded-image extraction for Office documents and PDFs. |
| [deeptutor/utils/document_validator.py](../../deeptutor/utils/document_validator.py) | Document Validator - Validation utilities for document uploads |
| [deeptutor/utils/error_utils.py](../../deeptutor/utils/error_utils.py) | Error Utilities - Error formatting and handling utilities |
| [deeptutor/utils/json_parser.py](../../deeptutor/utils/json_parser.py) | Robust JSON parsing utilities with automatic repair and markdown extraction. |
| [deeptutor/utils/network/circuit_breaker.py](../../deeptutor/utils/network/circuit_breaker.py) | Circuit Breaker - Simple circuit breaker for providers. |
| [deeptutor/utils/secret_files.py](../../deeptutor/utils/secret_files.py) | Helpers for writing files that hold secrets. |
| [deeptutor/utils/text_display.py](../../deeptutor/utils/text_display.py) | Helpers for learner-facing text that models sometimes double-encode. |

## Interface

- `class ArchiveTooLargeError(ValueError)` [deeptutor/utils/archive_extractor.py:ArchiveTooLargeError] — Raised when an archive exceeds the configured extraction limits.
- `class ZipExtractionLimits()` [deeptutor/utils/archive_extractor.py:ZipExtractionLimits] — Bounds applied while extracting an archive. Defaults are intentionally conservative and reuse the upload size cap so a zip cannot smuggle in more data than a direct upload would allow.
- `class ZipExtractionResult()` [deeptutor/utils/archive_extractor.py:ZipExtractionResult] — Outcome of an extraction: written paths and skipped members + reasons.
- `safe_extract_zip(zip_path: str | Path, target_dir: str | Path, *, allowed_extensions: set[str], limits: ZipExtractionLimits | None=None) -> ZipExtractionResult` [deeptutor/utils/archive_extractor.py:safe_extract_zip] — Extract ``zip_path`` into ``target_dir``, flattening to safe basenames. Args: zip_path: Path to the ``.zip`` archive on disk. target_dir: Directory that extracted files are written into (created if missing). Files are written flat — subdirectories in the archive are dropped, so two members with t...
- `bibtex_to_markdown(text: str, source_name: str='bibliography') -> str` [deeptutor/utils/bibtex_converter.py:bibtex_to_markdown] — Return structured Markdown, or the input when no BibTeX entry exists.
- `class ConfigManager()` [deeptutor/utils/config_manager.py:ConfigManager] — Minimal runtime YAML manager for `data/user/settings/main.yaml`. The long-lived configuration model is now: - `data/user/settings/model_catalog.json` for providers and credentials - `data/user/settings/*.json` / `*.yaml` for runtime behavior
- `class DocumentExtractionError(Exception)` [deeptutor/utils/document_extractor.py:DocumentExtractionError] — Base class for extraction failures. ``str(exc)`` is user-friendly.
- `class UnsupportedDocumentError(DocumentExtractionError)` [deeptutor/utils/document_extractor.py:UnsupportedDocumentError].
- `class CorruptDocumentError(DocumentExtractionError)` [deeptutor/utils/document_extractor.py:CorruptDocumentError].
- `class EmptyDocumentError(DocumentExtractionError)` [deeptutor/utils/document_extractor.py:EmptyDocumentError].
- `class DocumentTooLargeError(DocumentExtractionError)` [deeptutor/utils/document_extractor.py:DocumentTooLargeError].
- `class EpubSpineUnit()` [deeptutor/utils/document_extractor.py:EpubSpineUnit] — One EPUB spine document in package reading order. ``href`` is the normalised archive-member path. Keeping the source address next to its extracted text lets a faithful browser rendition and the server's numeric locator space refer to the same chapter.
- `class EpubOutlineItem()` [deeptutor/utils/document_extractor.py:EpubOutlineItem] — One EPUB navigation entry resolved to a spine locator.
- `is_document_extension(filename: str) -> bool` [deeptutor/utils/document_extractor.py:is_document_extension].
- `extract_text_from_bytes(filename: str, data: bytes, *, max_bytes: int | None=MAX_DOC_BYTES, max_chars: int | None=MAX_EXTRACTED_CHARS_PER_DOC) -> str` [deeptutor/utils/document_extractor.py:extract_text_from_bytes] — Extract text from a single document's raw bytes. Raises a ``DocumentExtractionError`` subclass on failure. Successful output is truncated to ``max_chars`` with a notice when ``max_chars`` is not ``None``. ``max_bytes`` is configurable so the KB indexer can reuse the same parsers with its larger u...
- `extract_text_from_path(file_path: str | Path, *, filename_hint: str | None=None, max_bytes: int | None=MAX_DOC_BYTES, max_chars: int | None=MAX_EXTRACTED_CHARS_PER_DOC) -> str` [deeptutor/utils/document_extractor.py:extract_text_from_path] — Extract text from a path, optionally using a logical filename. Immutable workspace snapshots use content hashes as their physical names. ``filename_hint`` preserves the original extension so format routing never depends on that private storage detail.
- `async extract_text_from_path_isolated(file_path: str | Path, *, filename_hint: str | None=None, max_bytes: int | None=MAX_DOC_BYTES, max_chars: int | None=MAX_EXTRACTED_CHARS_PER_DOC, timeout: float=120.0) -> str` [deeptutor/utils/document_extractor.py:extract_text_from_path_isolated] — Extract in a short-lived spawn process and preserve public errors.
- `extract_epub_spine(data: bytes, filename: str) -> tuple[tuple[EpubSpineUnit, ...], tuple[EpubOutlineItem, ...]]` [deeptutor/utils/document_extractor.py:extract_epub_spine] — Return safe, source-addressed EPUB spine units and its nested outline.
- `normalize_epub_archive(data: bytes, filename: str) -> bytes` [deeptutor/utils/document_extractor.py:normalize_epub_archive] — Return an EPUB archive that browser OCF readers can open directly. The text extractor understands Finder-style packages with a top-level directory and ``__MACOSX`` residue. Browser EPUB readers are stricter: they expect ``META-INF/container.xml`` at the archive root. Repack only those non-conform...
- `extract_documents_from_records(records: Iterable[dict]) -> tuple[list[str], list[dict]]` [deeptutor/utils/document_extractor.py:extract_documents_from_records] — Process a list of attachment records from the WS payload. Parameters ---------- records: Raw attachment records as parsed by the turn runtime (``{"type", "url", "base64", "filename", "mime_type"}``). Returns ------- (doc_texts, updated_records) ``doc_texts`` is a list of strings formatted as ``"[...
- `reading_image_budget() -> ImageBudget` [deeptutor/utils/document_images.py:reading_image_budget] — Looser per-document caps for the reading-area ingest path. The reading store keeps the image bytes on disk, and a single chat turn inflates only the *current page's* images into the request, so the caps split in two directions: the document-wide caps can be far looser than the chat-attachment def...
- `class EmbeddedImage()` [deeptutor/utils/document_images.py:EmbeddedImage] — One extracted raster image. ``name`` is unique within a document.
- `class ImageBudget()` [deeptutor/utils/document_images.py:ImageBudget] — Running caps and skip counters while collecting one document's images. Mutable by design: the walk functions thread one instance through the whole document and read the counters afterwards.
- `class ImageCollection()` [deeptutor/utils/document_images.py:ImageCollection] — Images from one document plus how many were left behind.
- `class DocxRich()` [deeptutor/utils/document_images.py:DocxRich] — Marker-annotated body paragraphs plus the images they reference.
- `class PptxRich()` [deeptutor/utils/document_images.py:PptxRich] — Per-slide text with image markers, plus the slide images.
- `class PdfImages()` [deeptutor/utils/document_images.py:PdfImages] — PDF page images with the page each first appeared on.
- `image_index_from_name(name: str) -> int` [deeptutor/utils/document_images.py:image_index_from_name] — ``image-03.png`` → 3. Marker text and numbering stay in lockstep.
- `build_marker(image: EmbeddedImage) -> str` [deeptutor/utils/document_images.py:build_marker] — The canonical in-text marker for one image.
- `find_markers(text: str) -> list[tuple[int, str]]` [deeptutor/utils/document_images.py:find_markers] — All ``(image_index, image_name)`` markers in *text*, in order.
- `strip_markers(text: str) -> str` [deeptutor/utils/document_images.py:strip_markers] — *text* with every image marker removed: the words a reader can search. Used by the reading domain to tell an image-only material (a scan ingested before scans were refused) from one with text.
- `fit_inline_image(ext: str, data: bytes, *, max_edge: int) -> tuple[str, bytes]` [deeptutor/utils/document_images.py:fit_inline_image] — Fit a raster within ``max_edge`` so one inline request stays affordable. Returns the (possibly re-encoded) image and its extension. An image already within the bound is returned untouched, byte for byte, so small figures and screenshots keep their original format and quality — re-encoding is rese...
- `extract_docx_rich(data: bytes, *, budget: ImageBudget | None=None) -> DocxRich` [deeptutor/utils/document_images.py:extract_docx_rich] — Walk ``word/document.xml`` once, collecting ordered paragraphs and images. Only the main body is mined (header/footer images are decoration). A relationship target referenced by several paragraphs is extracted once but marked at every position, so repeated/floating figures stay anchored to the te...
- `extract_pptx_rich(data: bytes, *, budget: ImageBudget | None=None) -> PptxRich` [deeptutor/utils/document_images.py:extract_pptx_rich] — Slide texts with markers plus pictures, via python-pptx when available. python-pptx resolves picture placeholders and grouped shapes cleanly and only reports images actually placed on a slide (layout/master decoration stays out). The raw-OOXML fallback additionally catches background fills when p...
- `extract_pdf_images(data: bytes, *, budget: ImageBudget | None=None) -> PdfImages` [deeptutor/utils/document_images.py:extract_pdf_images] — Raster images per page via PyMuPDF, deduplicated across the document. Running headers/footers embed the same logo xref on every page. Store its bytes once, but map that image to every page where it appears. ``budget`` defaults to the chat-attachment caps (unchanged behaviour). When it carries a n...
- `class DocumentValidator()` [deeptutor/utils/document_validator.py:DocumentValidator] — Document validation utilities
- `format_exception_message(exc: Exception) -> str` [deeptutor/utils/error_utils.py:format_exception_message] — Format exception message for better readability Args: exc: The exception to format Returns: Formatted error message
- `parse_json_response(response: str, logger_instance: Any=None, fallback: Any=_UNSET) -> Any` [deeptutor/utils/json_parser.py:parse_json_response] — Safely parse JSON from LLM responses with automatic repair. Implements a parsing strategy that preserves valid JSON first, then tries markdown extraction, embedded values, and automated repair. Args: response: Raw string response from LLM logger_instance: Logger instance for debugging (optional) ...
- `safe_json_loads(data: str, fallback: Any=_UNSET) -> Any` [deeptutor/utils/json_parser.py:safe_json_loads] — Simple wrapper for safe JSON loading. Args: data: JSON string fallback: Value to return on failure (default: {}) Returns: Parsed JSON or fallback value
- `class CircuitBreaker()` [deeptutor/utils/network/circuit_breaker.py:CircuitBreaker] — Simple circuit breaker that opens when error rate is high.
- `alert_callback(provider: str, _rate: float) -> None` [deeptutor/utils/network/circuit_breaker.py:alert_callback] — Alert callback to trigger circuit breaker.
- `is_call_allowed(provider: str) -> bool` [deeptutor/utils/network/circuit_breaker.py:is_call_allowed] — Check if call is allowed by circuit breaker.
- `record_call_success(provider: str) -> None` [deeptutor/utils/network/circuit_breaker.py:record_call_success] — Record successful call.
- `record_call_failure(provider: str) -> None` [deeptutor/utils/network/circuit_breaker.py:record_call_failure] — Record failed call.
- `ensure_private_directory(path: Path) -> Path` [deeptutor/utils/secret_files.py:ensure_private_directory] — Create *path* and keep it accessible only to its owner when possible.
- `ensure_private_file(path: Path) -> Path` [deeptutor/utils/secret_files.py:ensure_private_file] — Tighten an existing file to owner-only access when the OS supports it.
- `write_secret_text(path: Path, text: str) -> None` [deeptutor/utils/secret_files.py:write_secret_text] — Write *text* to *path*, readable only by the owner. The mode is applied at creation rather than by a later ``chmod``, which would leave the contents world-readable in between.
- `decode_escaped_unicode_for_display(text: str) -> str` [deeptutor/utils/text_display.py:decode_escaped_unicode_for_display] — Decode dense ``\uXXXX`` runs when they clearly represent non-ASCII text.

### Concrete safety and state boundaries

`[deeptutor/utils/archive_extractor.py:safe_extract_zip]` flattens archive members to validated basenames, enforces extension/size/count/compression limits and returns written/skipped accounting. `[deeptutor/utils/document_extractor.py:extract_text_from_bytes]` is bytes-in/text-out with document errors and truncation; the isolated path delegates fixed worker tasks and preserves public errors.

`[deeptutor/utils/config_manager.py:ConfigManager]` is a locked singleton with mtime caching, deep merge, fsync + same-directory temporary replace. Its legacy environment-named helper reads ModelCatalogService/RuntimeSettingsService instead of a project dotenv. `[deeptutor/utils/secret_files.py:write_secret_text]` removes an existing target before O_EXCL creation with mode 0600, cleans partial files on exceptions, and creates parent directories with mode 0700 where supported. This is not an atomic-replace writer.

`[deeptutor/utils/network/circuit_breaker.py:CircuitBreaker]` defaults to failure_threshold=5 and recovery_timeout=60 seconds; open transitions to half-open after the timeout, success closes/resets half-open state, and unexpected states fail closed. It does not itself call a network provider.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.runtime.isolated_worker`: `deeptutor.runtime.isolated_worker`. Import evidence: [deeptutor/utils/document_extractor.py](../../deeptutor/utils/document_extractor.py).
- `deeptutor.services.config`: `deeptutor.services.config.model_catalog`, `deeptutor.services.config.runtime_settings`. Import evidence: [deeptutor/utils/config_manager.py](../../deeptutor/utils/config_manager.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.file_routing`. Import evidence: [deeptutor/utils/document_extractor.py](../../deeptutor/utils/document_extractor.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/notebook/analysis_agent.py](../../deeptutor/agents/notebook/analysis_agent.py), [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py), [deeptutor/agents/research/data_structures.py](../../deeptutor/agents/research/data_structures.py), [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py), [deeptutor/agents/research/utils/citation_manager.py](../../deeptutor/agents/research/utils/citation_manager.py), [deeptutor/book/agents/spine_agent.py](../../deeptutor/book/agents/spine_agent.py), [deeptutor/book/blocks/_llm_writer.py](../../deeptutor/book/blocks/_llm_writer.py), [deeptutor/capabilities/audio_overview/pipeline.py](../../deeptutor/capabilities/audio_overview/pipeline.py), [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py), [deeptutor/co_writer/docx_converter.py](../../deeptutor/co_writer/docx_converter.py), [deeptutor/learning/pending.py](../../deeptutor/learning/pending.py), [deeptutor/learning/topic_generation.py](../../deeptutor/learning/topic_generation.py). 8 additional direct importers exist in this analyzed scope; this list is representative, not an ownership list.

## Invariants

- Document extraction enforces its explicit input/size/format checks before invoking a format-specific reader. JSON helpers return/raise according to their parsed-result contract; callers must not assume malformed model prose is valid JSON.

## Side Effects

- Reads document/archive bytes and optional parser modules. safe_extract_zip creates sanitized files; ConfigManager atomically replaces runtime main.yaml after deep-merging; secret_files creates private directories/files; circuit-breaker functions mutate locked in-process provider state and log changes. No HTTP request is implemented by the network/circuit_breaker module.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/utils/archive_extractor.py deeptutor/utils/bibtex_converter.py deeptutor/utils/config_manager.py deeptutor/utils/document_extractor.py deeptutor/utils/document_images.py deeptutor/utils/document_validator.py deeptutor/utils/error_utils.py deeptutor/utils/json_parser.py deeptutor/utils/network deeptutor/utils/secret_files.py deeptutor/utils/text_display.py`. These commands are documented, not executed here.
