# services/parsing

## Overview

The parsing bridge converts engine-specific document output into shared parsed records, blocks/assets and page/image evidence. It owns registry/configuration, parse/cache coordination and quality information. Engines include text-only, PyMuPDF4LLM, MinerU local/cloud, Docling, MarkItDown, liteparse and remote Tika.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/parsing/__init__.py` | Shared, engine-pluggable document-parsing layer (the "bridge"). |
| `deeptutor/services/parsing/base.py` | Structural contract every document-parsing engine implements. |
| `deeptutor/services/parsing/cache.py` | Content-addressed parse cache + canonical IR loader. |
| `deeptutor/services/parsing/service.py` | ParseService — the public entry to the document-parse bridge. |
| `deeptutor/services/parsing/signature.py` | Stable identity of a parse configuration. |
| `deeptutor/services/parsing/types.py` | Canonical, engine-agnostic document-parse result (the bridge IR). |
| `deeptutor/services/parsing/engines/__init__.py` | Pluggable document-parsing engines. |
| `deeptutor/services/parsing/engines/_install.py` | One-click background jobs for optional parser engines. |
| `deeptutor/services/parsing/engines/_versions.py` | Cheap, cached package-version lookup for parser signatures. |
| `deeptutor/services/parsing/engines/factory.py` | Parser engine registry. |
| `deeptutor/services/parsing/engines/formats.py` | Lightweight aggregate of parser formats used by KB upload routing. |
| `deeptutor/services/parsing/engines/docling/__init__.py` | Docling engine — structured document conversion (downloads local models). |
| `deeptutor/services/parsing/engines/docling/config.py` | Docling engine config (read-side adapter over the v2 settings slice). |
| `deeptutor/services/parsing/engines/docling/engine.py` | Docling engine adapter implementing the ``Parser`` protocol. |
| `deeptutor/services/parsing/engines/docling/formats.py` | Docling version and input-format compatibility helpers. |
| `deeptutor/services/parsing/engines/docling/local_worker.py` | Run local Docling conversion outside the FAISS backend process. |
| `deeptutor/services/parsing/engines/docling/remote.py` | Docling Serve REST API backend. |
| `deeptutor/services/parsing/engines/liteparse/__init__.py` | liteparse document-parsing engine adapter. |
| `deeptutor/services/parsing/engines/liteparse/config.py` | liteparse engine config (read-side adapter over the v2 settings slice). |
| `deeptutor/services/parsing/engines/liteparse/engine.py` | LiteParse engine adapter implementing the ``Parser`` protocol. |
| `deeptutor/services/parsing/engines/liteparse/formats.py` | LiteParse version floor and official multi-format input list. |
| `deeptutor/services/parsing/engines/markitdown/__init__.py` | Microsoft markitdown engine — lightweight, no model downloads. |
| `deeptutor/services/parsing/engines/markitdown/config.py` | markitdown engine config (read-side adapter over the v2 settings slice). |
| `deeptutor/services/parsing/engines/markitdown/engine.py` | markitdown engine adapter implementing the ``Parser`` protocol. |
| `deeptutor/services/parsing/engines/markitdown/formats.py` | MarkItDown version and built-in input-format compatibility helpers. |
| `deeptutor/services/parsing/engines/mineru/__init__.py` | MinerU parsing engine (local CLI or hosted cloud API). |
| `deeptutor/services/parsing/engines/mineru/_process.py` | Own a MinerU CLI tree; settle it before publishing parser output. |
| `deeptutor/services/parsing/engines/mineru/backend.py` | Unified MinerU parsing entrypoint. |
| `deeptutor/services/parsing/engines/mineru/checkpoints.py` | Workspace-scoped, integrity-checked archives for completed PDF slices. |
| `deeptutor/services/parsing/engines/mineru/cloud.py` | MinerU cloud (mineru.net) v4 API backend. |
| `deeptutor/services/parsing/engines/mineru/config.py` | Resolved MinerU backend configuration. |
| `deeptutor/services/parsing/engines/mineru/engine.py` | MinerU engine adapter implementing the ``Parser`` protocol. |
| `deeptutor/services/parsing/engines/mineru/formats.py` | Input formats supported by the current MinerU CLI and hosted API. |
| `deeptutor/services/parsing/engines/mineru/local.py` | Run MinerU's local CLI for supported documents and images. |
| `deeptutor/services/parsing/engines/mineru/models.py` | One-click MinerU model download. |
| `deeptutor/services/parsing/engines/mineru/normalization.py` | Opt-in working copies for abnormally small, high-density scanned pages. |
| `deeptutor/services/parsing/engines/mineru/readiness.py` | MinerU model-readiness probe — the "no silent download" gate. |
| `deeptutor/services/parsing/engines/pymupdf4llm/__init__.py` | PyMuPDF4LLM engine — lightweight, pure-Python, image-capable. |
| `deeptutor/services/parsing/engines/pymupdf4llm/config.py` | PyMuPDF4LLM engine config (read-side adapter over the v2 settings slice). |
| `deeptutor/services/parsing/engines/pymupdf4llm/engine.py` | PyMuPDF4LLM engine adapter implementing the ``Parser`` protocol. |
| `deeptutor/services/parsing/engines/pymupdf4llm/formats.py` | PyMuPDF4LLM version floor and PyMuPDF-backed input formats. |
| `deeptutor/services/parsing/engines/text_only/__init__.py` | Built-in text-only parsing engine. |
| `deeptutor/services/parsing/engines/text_only/engine.py` | Text-only parser adapter implementing the ``Parser`` protocol. |
| `deeptutor/services/parsing/engines/tika/__init__.py` | Tika engine — remote Apache Tika server (no local install). |
| `deeptutor/services/parsing/engines/tika/config.py` | Tika engine config (read-side adapter over the v2 settings slice). |
| `deeptutor/services/parsing/engines/tika/engine.py` | Tika engine adapter implementing the ``Parser`` protocol. |
| `deeptutor/services/parsing/engines/tika/formats.py` | Apache Tika 4 input-format routing hints. |
| `deeptutor/services/parsing/engines/tika/remote.py` | Apache Tika REST API backend. |

## Interface

`get_parse_service` is the shared facade. Engines implement common parsing types rather than returning arbitrary provider payloads. Availability is separate from successful parsing and parsed output is separate from publishing a ready KB version.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `get_parse_service()` — [deeptutor/services/parsing/__init__.py:get_parse_service]. Return the process-wide :class:`ParseService` singleton.
- `ReadinessReport` — [deeptutor/services/parsing/base.py:ReadinessReport]. Whether an engine can run a parse right now.
- `Parser` (Protocol) — [deeptutor/services/parsing/base.py:Parser]. A document-parsing engine: ``source_path`` in → ``ParsedDocument`` out.
- `Parser.parse(self, source_path: Path, workdir: Path, *, config: Any, on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/base.py:Parser.parse]. Write canonical artifacts for ``source_path`` into ``workdir``.
- `source_hash_from_path(path: Path) -> str` — [deeptutor/services/parsing/cache.py:source_hash_from_path]. Hash the *bytes* of ``path`` (not its name) so re-uploads of the same document under a random temp name still hit cache.
- `signature_dir(cache_root: Path, source_hash: str, sig_hash: str) -> Path` — [deeptutor/services/parsing/cache.py:signature_dir].
- `is_ready(workdir: Optional[Path]) -> bool` — [deeptutor/services/parsing/cache.py:is_ready].
- `lookup(cache_root: Path, source_hash: str, sig_hash: str) -> Optional[Path]` — [deeptutor/services/parsing/cache.py:lookup]. Return a ready cache dir for the key, or ``None`` on miss.
- `reserve(cache_root: Path, source_hash: str, sig_hash: str) -> Path` — [deeptutor/services/parsing/cache.py:reserve]. Create (or reuse) the signature dir the engine writes its artifacts into.
- `write_manifest(workdir: Path, meta: dict[str, Any]) -> None` — [deeptutor/services/parsing/cache.py:write_manifest]. Stamp the cache dir ready. Written last so a half-written dir never reads as a cache hit.
- `cleanup_failed(workdir: Path) -> None` — [deeptutor/services/parsing/cache.py:cleanup_failed]. Retain unfinished work outside the active signature directory.
- `find_content_dir(workdir: Path) -> Path` — [deeptutor/services/parsing/cache.py:find_content_dir]. Locate the dir holding parsed markdown artifacts.
- `load_ir(workdir: Path) -> tuple[str, Optional[list[dict]], Optional[Path]]` — [deeptutor/services/parsing/cache.py:load_ir]. Load ``(markdown, blocks, asset_dir)`` from a parsed/cached dir.
- `ParseService` — [deeptutor/services/parsing/service.py:ParseService]. Cache-aware, engine-pluggable document parsing.
- `ParseService.__init__(self, cache_root: Optional[Path]=None) -> None` — [deeptutor/services/parsing/service.py:ParseService.__init__].
- `ParseService.parse(self, source_path: str | Path, *, engine=None, on_output=None) -> ParsedDocument` — [deeptutor/services/parsing/service.py:ParseService.parse].
- `get_parse_service() -> ParseService` — [deeptutor/services/parsing/service.py:get_parse_service]. Return the process-wide :class:`ParseService` singleton.
- `ParserSignature` — [deeptutor/services/parsing/signature.py:ParserSignature]. ``(engine, engine_version, output-affecting params)`` identity.
- `ParserSignature.build(cls, engine: str, engine_version: str, params: Mapping[str, object]) -> 'ParserSignature'` — [deeptutor/services/parsing/signature.py:ParserSignature.build].
- `ParserError` (RuntimeError) — [deeptutor/services/parsing/types.py:ParserError]. Raised when a parse fails or is gated (engine missing, models not ready, misconfiguration). Carries a user-facing message; the capability/stream layers surface it as a stream error. Engine-specific errors (e.g. ``MinerUError``) subclass this so callers can catch a single type.
- `ParsedDocument` — [deeptutor/services/parsing/types.py:ParsedDocument]. The bridge IR.
- `installable_engines() -> frozenset[str]` — [deeptutor/services/parsing/engines/_install.py:installable_engines]. Engine ids that support one-click pip install.
- `model_downloadable_engines() -> frozenset[str]` — [deeptutor/services/parsing/engines/_install.py:model_downloadable_engines]. Engine ids that support one-click model-weight download.
- `resolve_model_downloader(engine: str) -> Optional[list[str]]` — [deeptutor/services/parsing/engines/_install.py:resolve_model_downloader]. Resolve the model-download argv for ``engine``.
- `BackgroundJobManager` — [deeptutor/services/parsing/engines/_install.py:BackgroundJobManager]. At most one background subprocess (install or model download), with a cursor-based line log.
- `BackgroundJobManager.__init__(self) -> None` — [deeptutor/services/parsing/engines/_install.py:BackgroundJobManager.__init__].
- `get_background_job_manager() -> BackgroundJobManager` — [deeptutor/services/parsing/engines/_install.py:get_background_job_manager].
- `package_version(name: str) -> str` — [deeptutor/services/parsing/engines/_versions.py:package_version].
- `version_at_least(version: str | None, minimum: str) -> bool` — [deeptutor/services/parsing/engines/_versions.py:version_at_least]. Compare numeric release components without importing packaging tooling.
- `get_parser(name: str) -> Parser` — [deeptutor/services/parsing/engines/factory.py:get_parser]. Return an engine instance for ``name`` (raises if unknown).
- `is_engine_available(name: str) -> bool` — [deeptutor/services/parsing/engines/factory.py:is_engine_available].
- `list_engines() -> List[Dict[str, Any]]` — [deeptutor/services/parsing/engines/factory.py:list_engines]. Describe engines for the settings UI picker (no engine deps imported).
- `known_parser_formats() -> frozenset[str]` — [deeptutor/services/parsing/engines/formats.py:known_parser_formats]. Known suffixes from every bundled parser adapter.
- `DoclingConfig` — [deeptutor/services/parsing/engines/docling/config.py:DoclingConfig]. Validated Docling configuration.
- `resolve_docling_config() -> DoclingConfig` — [deeptutor/services/parsing/engines/docling/config.py:resolve_docling_config].
- `docling_models_dir() -> Path` — [deeptutor/services/parsing/engines/docling/engine.py:docling_models_dir]. Docling's default model cache, where ``docling-tools models download`` writes (honors the ``DOCLING_CACHE_DIR`` override; default ~/.cache/docling).
- `DoclingParser` — [deeptutor/services/parsing/engines/docling/engine.py:DoclingParser].
- `DoclingParser.parse(self, source_path: Path, workdir: Path, *, config: DoclingConfig, on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/engines/docling/engine.py:DoclingParser.parse].
- `docling_supported_formats() -> frozenset[str]` — [deeptutor/services/parsing/engines/docling/formats.py:docling_supported_formats]. Return the formats supported by DeepTutor's Docling compatibility floor.
- `installed_docling_version() -> str` — [deeptutor/services/parsing/engines/docling/formats.py:installed_docling_version].
- `docling_version_is_current(version: str | None=None) -> bool` — [deeptutor/services/parsing/engines/docling/formats.py:docling_version_is_current]. Whether ``version`` satisfies DeepTutor's Docling compatibility floor.
- `parse_local(source_path: Path, workdir: Path, *, config: DoclingConfig, on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/engines/docling/local_worker.py:parse_local]. Convert one document in a fresh interpreter and stream worker output.
- `main(argv: Optional[Sequence[str]]=None) -> int` — [deeptutor/services/parsing/engines/docling/local_worker.py:main].
- `parse_remote(source_path: Path, workdir: Path, config: DoclingConfig, *, on_output: Callable[[str], None] | None=None) -> None` — [deeptutor/services/parsing/engines/docling/remote.py:parse_remote]. Send ``source_path`` to the Docling Serve server; write ``<stem>.md``.
- `verify_remote(config: DoclingConfig, timeout: float=_HEALTH_TIMEOUT_SECONDS) -> tuple[bool, str]` — [deeptutor/services/parsing/engines/docling/remote.py:verify_remote]. Best-effort connectivity check for the Settings "Test connection" button.
- `LiteParseConfig` — [deeptutor/services/parsing/engines/liteparse/config.py:LiteParseConfig]. User-facing knobs for the liteparse engine.
- `resolve_liteparse_config() -> LiteParseConfig` — [deeptutor/services/parsing/engines/liteparse/config.py:resolve_liteparse_config].
- `LiteParseParser` — [deeptutor/services/parsing/engines/liteparse/engine.py:LiteParseParser]. PDF/Office/image → Markdown via liteparse (no models, optional images).
- `LiteParseParser.parse(self, source_path: Path, workdir: Path, *, config: LiteParseConfig, on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/engines/liteparse/engine.py:LiteParseParser.parse].
- `installed_liteparse_version() -> str` — [deeptutor/services/parsing/engines/liteparse/formats.py:installed_liteparse_version].
- `liteparse_version_is_current(version: str | None=None) -> bool` — [deeptutor/services/parsing/engines/liteparse/formats.py:liteparse_version_is_current].
- `MarkItDownConfig` — [deeptutor/services/parsing/engines/markitdown/config.py:MarkItDownConfig].
- `resolve_markitdown_config() -> MarkItDownConfig` — [deeptutor/services/parsing/engines/markitdown/config.py:resolve_markitdown_config].
- `MarkItDownParser` — [deeptutor/services/parsing/engines/markitdown/engine.py:MarkItDownParser]. Any-format → Markdown via Microsoft markitdown (no model downloads).
- `MarkItDownParser.parse(self, source_path: Path, workdir: Path, *, config: MarkItDownConfig, on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/engines/markitdown/engine.py:MarkItDownParser.parse].
- `markitdown_supported_formats() -> frozenset[str]` — [deeptutor/services/parsing/engines/markitdown/formats.py:markitdown_supported_formats]. Return the current installed converter extensions plus the 0.1.7 floor.
- `installed_markitdown_version() -> str` — [deeptutor/services/parsing/engines/markitdown/formats.py:installed_markitdown_version].
- `markitdown_version_is_current(version: str | None=None) -> bool` — [deeptutor/services/parsing/engines/markitdown/formats.py:markitdown_version_is_current].
- `cli_process(cmd: list[str], log_path: Path, env: dict[str, str])` — [deeptutor/services/parsing/engines/mineru/_process.py:cli_process]. Run a CLI with attempt-owned descendants and settle them on every exit.
- `parse_document_to_workdir(source_path: str | Path, output_base: str | Path, *, config: MinerUConfig | None=None, on_output: Callable[[str], None] | None=None) -> Path` — [deeptutor/services/parsing/engines/mineru/backend.py:parse_document_to_workdir]. Parse a MinerU-supported document or image into ``output_base``.
- `parse_pdf_to_workdir(pdf_path: str | Path, output_base: str | Path, *, config: MinerUConfig | None=None, on_output: Callable[[str], None] | None=None) -> Path` — [deeptutor/services/parsing/engines/mineru/backend.py:parse_pdf_to_workdir]. Parse ``pdf_path`` and return the directory holding MinerU artifacts.
- `local_cli_probe(configured_path: str='') -> dict[str, Any]` — [deeptutor/services/parsing/engines/mineru/backend.py:local_cli_probe]. Fast (no-subprocess) check for a local MinerU CLI.
- `local_cli_version(command: str, timeout: float=60.0) -> str` — [deeptutor/services/parsing/engines/mineru/backend.py:local_cli_version]. Run ``<command> --version`` and return the first output line ("" on any failure). ``command`` must be a whitelisted name or an existing executable path (the validated ``local_cli_path``) — anything else is refused. Heavy CLIs import slowly on first run, hence kept out of the settings GET path.
- `checkpoint_root() -> Path` — [deeptutor/services/parsing/engines/mineru/checkpoints.py:checkpoint_root].
- `job_directory(source: Path, config: MinerUConfig) -> Path` — [deeptutor/services/parsing/engines/mineru/checkpoints.py:job_directory].
- `SliceCheckpoint` — [deeptutor/services/parsing/engines/mineru/checkpoints.py:SliceCheckpoint].
- `SliceCheckpoint.__init__(self, job: Path, start: int, end: int)` — [deeptutor/services/parsing/engines/mineru/checkpoints.py:SliceCheckpoint.__init__].
- `SliceCheckpoint.load(self) -> bytes | None` — [deeptutor/services/parsing/engines/mineru/checkpoints.py:SliceCheckpoint.load].
- `SliceCheckpoint.save(self, archive: bytes) -> None` — [deeptutor/services/parsing/engines/mineru/checkpoints.py:SliceCheckpoint.save].
- `parse_cloud(source_path: Path, output_base: Path, config: MinerUConfig, *, poll_interval: float=DEFAULT_POLL_INTERVAL_SECONDS, timeout: float=DEFAULT_TIMEOUT_SECONDS, on_progress: Callable[[str], None] | None=None) -> Path` — [deeptutor/services/parsing/engines/mineru/cloud.py:parse_cloud]. Parse ``source_path`` via the MinerU cloud API; return the working dir.
- `verify_credentials(config: MinerUConfig) -> None` — [deeptutor/services/parsing/engines/mineru/cloud.py:verify_credentials]. Best-effort connectivity / token check for the Settings → MinerU "Test" button. Requests an upload slot (which does not consume parsing quota and is never followed by an upload, so it simply expires) and validates the business code. Raises :class:`MinerUError` with a user-facing message on any failure.
- `MinerUError` (ParserError) — [deeptutor/services/parsing/engines/mineru/config.py:MinerUError]. Raised when a MinerU parse fails (local CLI missing, cloud API error, misconfiguration). Carries a user-facing message; the capability layer surfaces it as a stream error. The shared ParserError boundary lets batch consumers isolate this document instead of aborting the whole KB (#1982).
- `MinerUError.__init__(self, message: str, *, code: str | None=None, detail: str='') -> None` — [deeptutor/services/parsing/engines/mineru/config.py:MinerUError.__init__].
- `MinerUConfig` — [deeptutor/services/parsing/engines/mineru/config.py:MinerUConfig]. Validated MinerU parsing configuration.
- `resolve_mineru_config() -> MinerUConfig` — [deeptutor/services/parsing/engines/mineru/config.py:resolve_mineru_config]. Load the effective MinerU config from ``document_parsing.json`` (+ env overrides).
- `MinerUParser` — [deeptutor/services/parsing/engines/mineru/engine.py:MinerUParser]. Documents/images → multimodal IR via the MinerU CLI or cloud API.
- `MinerUParser.parse(self, source_path: Path, workdir: Path, *, config: MinerUConfig, on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/engines/mineru/engine.py:MinerUParser.parse].
- `mineru_version_is_current(version_text: str) -> bool` — [deeptutor/services/parsing/engines/mineru/formats.py:mineru_version_is_current]. Whether a MinerU CLI ``--version`` result meets the supported floor.
- `LocalParseReason` (StrEnum) — [deeptutor/services/parsing/engines/mineru/local.py:LocalParseReason]. Why a local MinerU parse failed.
- `LocalParseResult` — [deeptutor/services/parsing/engines/mineru/local.py:LocalParseResult]. Outcome of one local MinerU parse.
- `check_mineru_installed()` — [deeptutor/services/parsing/engines/mineru/local.py:check_mineru_installed]. Check if MinerU is installed
- `parse_document_with_mineru_result(source_path: str, output_base_dir: str | None=None, on_output: Callable[[str], None] | None=None, cli_command: str | None=None, extra_env: dict[str, str] | None=None) -> LocalParseResult` — [deeptutor/services/parsing/engines/mineru/local.py:parse_document_with_mineru_result]. Parse with MinerU and report *why* a failure happened.
- `parse_document_with_mineru(source_path: str, output_base_dir: str | None=None, on_output: Callable[[str], None] | None=None, cli_command: str | None=None, extra_env: dict[str, str] | None=None) -> bool` — [deeptutor/services/parsing/engines/mineru/local.py:parse_document_with_mineru]. Parse a supported document or image using MinerU.
- `parse_pdf_with_mineru(pdf_path: str, output_base_dir: str | None=None, on_output: Callable[[str], None] | None=None, cli_command: str | None=None, extra_env: dict[str, str] | None=None)` — [deeptutor/services/parsing/engines/mineru/local.py:parse_pdf_with_mineru]. Backward-compatible PDF-only wrapper around the generic CLI adapter.
- `main()` — [deeptutor/services/parsing/engines/mineru/local.py:main]. Main function
- `resolve_models_downloader(local_cli_path: str='') -> dict[str, Any]` — [deeptutor/services/parsing/engines/mineru/models.py:resolve_models_downloader]. Locate the ``mineru-models-download`` executable.
- `model_env_overrides(source: str, endpoint: str='') -> dict[str, str]` — [deeptutor/services/parsing/engines/mineru/models.py:model_env_overrides]. Env vars that steer where MinerU fetches model weights from.
- `render_env_overrides() -> dict[str, str]` — [deeptutor/services/parsing/engines/mineru/models.py:render_env_overrides]. Env vars that steer how MinerU renders PDF pages to images.
- `ModelDownloadManager` — [deeptutor/services/parsing/engines/mineru/models.py:ModelDownloadManager]. At most one model-download subprocess, with a cursor-based line log.
- `ModelDownloadManager.__init__(self) -> None` — [deeptutor/services/parsing/engines/mineru/models.py:ModelDownloadManager.__init__].
- `ModelDownloadManager.start(self, *, downloader: str, model_type: str, source: str, endpoint: str='') -> dict[str, Any]` — [deeptutor/services/parsing/engines/mineru/models.py:ModelDownloadManager.start].
- `get_model_download_manager() -> ModelDownloadManager` — [deeptutor/services/parsing/engines/mineru/models.py:get_model_download_manager].
- `working_copy(source: Path, output: Path, config: MinerUConfig, on_progress: Callable[[str], None] | None=None) -> Iterator[Path]` — [deeptutor/services/parsing/engines/mineru/normalization.py:working_copy].
- `mineru_models_ready(_source: str='huggingface') -> bool` — [deeptutor/services/parsing/engines/mineru/readiness.py:mineru_models_ready]. Best-effort check for already-downloaded MinerU weights (fail-closed).
- `mineru_readiness(config) -> ReadinessReport` — [deeptutor/services/parsing/engines/mineru/readiness.py:mineru_readiness]. Whether a MinerU parse can run now under ``config``.
- `PyMuPDF4LLMConfig` — [deeptutor/services/parsing/engines/pymupdf4llm/config.py:PyMuPDF4LLMConfig].
- `resolve_pymupdf4llm_config() -> PyMuPDF4LLMConfig` — [deeptutor/services/parsing/engines/pymupdf4llm/config.py:resolve_pymupdf4llm_config].
- `PyMuPDF4LLMParser` — [deeptutor/services/parsing/engines/pymupdf4llm/engine.py:PyMuPDF4LLMParser]. PDF/e-book → Markdown via pymupdf4llm (no models, optional image extraction).
- `PyMuPDF4LLMParser.parse(self, source_path: Path, workdir: Path, *, config: PyMuPDF4LLMConfig, on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/engines/pymupdf4llm/engine.py:PyMuPDF4LLMParser.parse].
- `installed_pymupdf4llm_version() -> str` — [deeptutor/services/parsing/engines/pymupdf4llm/formats.py:installed_pymupdf4llm_version].
- `pymupdf4llm_version_is_current(version: str | None=None) -> bool` — [deeptutor/services/parsing/engines/pymupdf4llm/formats.py:pymupdf4llm_version_is_current].
- `TextOnlyParser` — [deeptutor/services/parsing/engines/text_only/engine.py:TextOnlyParser]. Built-in PDF/Office/EPUB/text-file extraction with no external engine.
- `TextOnlyParser.parse(self, source_path: Path, workdir: Path, *, config: dict[str, Any], on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/engines/text_only/engine.py:TextOnlyParser.parse].
- `TikaConfig` — [deeptutor/services/parsing/engines/tika/config.py:TikaConfig]. Validated Tika configuration.
- `resolve_tika_config() -> TikaConfig` — [deeptutor/services/parsing/engines/tika/config.py:resolve_tika_config].
- `TikaParser` — [deeptutor/services/parsing/engines/tika/engine.py:TikaParser].
- `TikaParser.parse(self, source_path: Path, workdir: Path, *, config: TikaConfig, on_output: Optional[Callable[[str], None]]=None) -> None` — [deeptutor/services/parsing/engines/tika/engine.py:TikaParser.parse].
- `tika_version_is_current(version_text: str) -> bool` — [deeptutor/services/parsing/engines/tika/formats.py:tika_version_is_current]. Whether a Tika ``/version`` response is on the current stable line.
- `parse_remote(source_path: Path, workdir: Path, config: TikaConfig, *, on_output: Callable[[str], None] | None=None) -> None` — [deeptutor/services/parsing/engines/tika/remote.py:parse_remote]. Send ``source_path`` to the Tika server; write ``<stem>.md``.
- `verify_remote(config: TikaConfig, timeout: float=_HEALTH_TIMEOUT_SECONDS) -> tuple[bool, str]` — [deeptutor/services/parsing/engines/tika/remote.py:verify_remote]. Best-effort connectivity check for the Settings "Test connection" button.


### Data shapes

- [deeptutor/services/parsing/base.py:ReadinessReport]: `ready: bool`; `reason: str = 'ready'`; `message: str = ''`.
- [deeptutor/services/parsing/signature.py:ParserSignature]: `engine: str`; `engine_version: str`; `params: tuple[tuple[str, str], ...]`.
- [deeptutor/services/parsing/types.py:ParsedDocument]: `markdown: str`; `blocks: Optional[list[dict[str, Any]]] = None`; `asset_dir: Optional[Path] = None`; `source_hash: str = ''`; `parser_signature: str = ''`; `engine: str = ''`; `workdir: Optional[Path] = None`.
- [deeptutor/services/parsing/engines/docling/config.py:DoclingConfig]: `mode: str = DOCLING_MODE_LOCAL`; `api_base_url: str = DEFAULT_DOCLING_SERVER_URL`; `api_token: str = ''`; `do_ocr: bool = False`; `do_table_structure: bool = True`; `allow_local_model_download: bool = False`.
- [deeptutor/services/parsing/engines/liteparse/config.py:LiteParseConfig]: `image_mode: str = 'placeholder'`; `extract_links: bool = True`; `extract_images: bool = False`; `max_pages: int = 0`.
- [deeptutor/services/parsing/engines/markitdown/config.py:MarkItDownConfig]: `enable_llm_image_description: bool = False`.
- [deeptutor/services/parsing/engines/mineru/cloud.py:_PdfPart]: `path: Path`; `start: int`; `end: int`.
- [deeptutor/services/parsing/engines/mineru/config.py:MinerUConfig]: `mode: str = MINERU_MODE_LOCAL`; `api_base_url: str = 'https://mineru.net'`; `api_token: str | list[str] = ''`; `local_cli_path: str = ''`; `model_download_source: str = 'huggingface'`; `model_download_endpoint: str = ''`; `model_version: str = 'pipeline'`; `language: str = 'auto'`; `enable_formula: bool = True`; `enable_table: bool = True`; `is_ocr: bool = False`; `normalize_tiny_scans: bool = False`; `allow_local_model_download: bool = False`; `max_pages_per_part: int = DEFAULT_MAX_PAGES_PER_PART`.
- [deeptutor/services/parsing/engines/mineru/local.py:LocalParseResult]: `ok: bool`; `reason: LocalParseReason | None = None`; `detail: str = ''`.
- [deeptutor/services/parsing/engines/pymupdf4llm/config.py:PyMuPDF4LLMConfig]: `write_images: bool = True`; `image_format: str = 'png'`; `image_dpi: int = 150`.
- [deeptutor/services/parsing/engines/tika/config.py:TikaConfig]: `server_url: str = DEFAULT_TIKA_SERVER_URL`.


### Cache, routing, and recovery

The cache key combines source bytes and engine signature, with the cache root resolved lazily from active PathService. A hit is accepted only if its IR contains Markdown or blocks; an empty/missing cached output loses its ready manifest and is reparsed. On a miss, readiness gates model downloads before reserving work. A manifest is written only after usable output; parse failure invokes cleanup_failed. For an implicitly selected unsupported engine, fallback tries text_only, markitdown, then tika and chooses the first parser that can be constructed and advertises suffix support. Selection does not call availability/readiness: MarkItDown can construct without its optional dependency, then fail its later readiness check rather than continuing to Tika. An explicitly requested unsupported engine fails instead of falling back. supports() only checks advertised suffix support and does not establish existence/readiness. Active IndexingRun receives parse progress, reuse and redacted failure status [deeptutor/services/parsing/service.py:ParseService._parse], [deeptutor/services/parsing/service.py:ParseService.supports], [deeptutor/services/parsing/service.py:_find_fallback_engine], [deeptutor/services/parsing/engines/markitdown/engine.py:MarkItDownParser.is_ready].

### Additional caller-facing methods

- `Parser.resolve_config(self) -> Any` — [deeptutor/services/parsing/base.py:Parser.resolve_config].
- `Parser.supported_formats(self) -> frozenset[str]` — [deeptutor/services/parsing/base.py:Parser.supported_formats].
- `Parser.signature(self, config: Any) -> ParserSignature` — [deeptutor/services/parsing/base.py:Parser.signature].
- `Parser.is_ready(self, config: Any) -> ReadinessReport` — [deeptutor/services/parsing/base.py:Parser.is_ready].
- `ParseService.active_engine(self) -> str` — [deeptutor/services/parsing/service.py:ParseService.active_engine].
- `BackgroundJobManager.status(self, cursor: int=0) -> dict[str, Any]` — [deeptutor/services/parsing/engines/_install.py:BackgroundJobManager.status].
- `DoclingParser.resolve_config(self) -> DoclingConfig` — [deeptutor/services/parsing/engines/docling/engine.py:DoclingParser.resolve_config].
- `DoclingParser.supported_formats(self) -> frozenset[str]` — [deeptutor/services/parsing/engines/docling/engine.py:DoclingParser.supported_formats].
- `DoclingParser.signature(self, config: DoclingConfig) -> ParserSignature` — [deeptutor/services/parsing/engines/docling/engine.py:DoclingParser.signature].
- `DoclingParser.is_ready(self, config: DoclingConfig) -> ReadinessReport` — [deeptutor/services/parsing/engines/docling/engine.py:DoclingParser.is_ready].
- `LiteParseParser.resolve_config(self) -> LiteParseConfig` — [deeptutor/services/parsing/engines/liteparse/engine.py:LiteParseParser.resolve_config].
- `LiteParseParser.supported_formats(self) -> frozenset[str]` — [deeptutor/services/parsing/engines/liteparse/engine.py:LiteParseParser.supported_formats].
- `LiteParseParser.signature(self, config: LiteParseConfig) -> ParserSignature` — [deeptutor/services/parsing/engines/liteparse/engine.py:LiteParseParser.signature].
- `LiteParseParser.is_ready(self, config: LiteParseConfig) -> ReadinessReport` — [deeptutor/services/parsing/engines/liteparse/engine.py:LiteParseParser.is_ready].
- `MarkItDownParser.resolve_config(self) -> MarkItDownConfig` — [deeptutor/services/parsing/engines/markitdown/engine.py:MarkItDownParser.resolve_config].
- `MarkItDownParser.supported_formats(self) -> frozenset[str]` — [deeptutor/services/parsing/engines/markitdown/engine.py:MarkItDownParser.supported_formats].
- `MarkItDownParser.signature(self, config: MarkItDownConfig) -> ParserSignature` — [deeptutor/services/parsing/engines/markitdown/engine.py:MarkItDownParser.signature].
- `MarkItDownParser.is_ready(self, config: MarkItDownConfig) -> ReadinessReport` — [deeptutor/services/parsing/engines/markitdown/engine.py:MarkItDownParser.is_ready].
- `MinerUParser.resolve_config(self) -> MinerUConfig` — [deeptutor/services/parsing/engines/mineru/engine.py:MinerUParser.resolve_config].
- `MinerUParser.supported_formats(self) -> frozenset[str]` — [deeptutor/services/parsing/engines/mineru/engine.py:MinerUParser.supported_formats].
- `MinerUParser.signature(self, config: MinerUConfig) -> ParserSignature` — [deeptutor/services/parsing/engines/mineru/engine.py:MinerUParser.signature].
- `MinerUParser.is_ready(self, config: MinerUConfig) -> ReadinessReport` — [deeptutor/services/parsing/engines/mineru/engine.py:MinerUParser.is_ready].
- `ModelDownloadManager.status(self, cursor: int=0) -> dict[str, Any]` — [deeptutor/services/parsing/engines/mineru/models.py:ModelDownloadManager.status].
- `PyMuPDF4LLMParser.resolve_config(self) -> PyMuPDF4LLMConfig` — [deeptutor/services/parsing/engines/pymupdf4llm/engine.py:PyMuPDF4LLMParser.resolve_config].
- `PyMuPDF4LLMParser.supported_formats(self) -> frozenset[str]` — [deeptutor/services/parsing/engines/pymupdf4llm/engine.py:PyMuPDF4LLMParser.supported_formats].
- `PyMuPDF4LLMParser.signature(self, config: PyMuPDF4LLMConfig) -> ParserSignature` — [deeptutor/services/parsing/engines/pymupdf4llm/engine.py:PyMuPDF4LLMParser.signature].
- `PyMuPDF4LLMParser.is_ready(self, config: PyMuPDF4LLMConfig) -> ReadinessReport` — [deeptutor/services/parsing/engines/pymupdf4llm/engine.py:PyMuPDF4LLMParser.is_ready].
- `TextOnlyParser.resolve_config(self) -> dict[str, Any]` — [deeptutor/services/parsing/engines/text_only/engine.py:TextOnlyParser.resolve_config].
- `TextOnlyParser.supported_formats(self) -> frozenset[str]` — [deeptutor/services/parsing/engines/text_only/engine.py:TextOnlyParser.supported_formats].
- `TextOnlyParser.signature(self, _config: dict[str, Any]) -> ParserSignature` — [deeptutor/services/parsing/engines/text_only/engine.py:TextOnlyParser.signature].
- `TextOnlyParser.is_ready(self, _config: dict[str, Any]) -> ReadinessReport` — [deeptutor/services/parsing/engines/text_only/engine.py:TextOnlyParser.is_ready].
- `TikaParser.resolve_config(self) -> TikaConfig` — [deeptutor/services/parsing/engines/tika/engine.py:TikaParser.resolve_config].
- `TikaParser.supported_formats(self) -> frozenset[str]` — [deeptutor/services/parsing/engines/tika/engine.py:TikaParser.supported_formats].
- `TikaParser.signature(self, config: TikaConfig) -> ParserSignature` — [deeptutor/services/parsing/engines/tika/engine.py:TikaParser.signature].
- `TikaParser.is_ready(self, config: TikaConfig) -> ReadinessReport` — [deeptutor/services/parsing/engines/tika/engine.py:TikaParser.is_ready].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.knowledge.indexing_run`, `deeptutor.runtime.isolated_worker`, `deeptutor.services.config.runtime_settings`, `deeptutor.services.file_io`, `deeptutor.services.keypool`, `deeptutor.services.path_service`, `deeptutor.utils.document_extractor`, `deeptutor.utils.document_validator`.
- Observed consumers (static absolute imports): `deeptutor/agents/question/capability.py`, `deeptutor/agents/question/mimic_source.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/settings.py`, `deeptutor/capabilities/setup/jobs.py`, `deeptutor/services/config/readiness.py`, `deeptutor/services/config/settings_spec.py`, `deeptutor/services/rag/file_routing.py`, `deeptutor/services/rag/source_pages.py`, `deeptutor/services/rag/visual_assets.py`, `deeptutor/services/rag/visual_coverage.py`, `deeptutor/services/session/attachment_parsing.py`, `deeptutor/tools/question/__init__.py`, `deeptutor/services/rag/pipelines/graphrag/ingestion.py`, `deeptutor/services/rag/pipelines/lightrag/ingress.py`, `deeptutor/services/rag/pipelines/lightrag/pipeline.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py`.

## Invariants

- Engine installation/network requirements remain explicit; text-only parsing is not evidence that a scanned document was OCRed.
- Normalized parsed evidence/cache identity is owned here; KB readiness/publication belongs to RAG/knowledge.
- MinerU cloud validates provider success before returning parsed output [deeptutor/services/parsing/engines/mineru/cloud.py:parse_cloud].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if target.exists() and (not is_ready(target)); if target.exists()` | `OSError` | [deeptutor/services/parsing/cache.py:reserve] |
| `if not source_path.is_file()` | `ParserError` | [deeptutor/services/parsing/service.py:ParseService._parse] |
| `if supported and (not _matches_supported_format(source_path, supported)); if engine is not None` | `ParserError` | [deeptutor/services/parsing/service.py:ParseService._parse] |
| `if loader is None` | `ParserError` | [deeptutor/services/parsing/engines/factory.py:get_parser] |
| `except Exception` | `ParserError` | [deeptutor/services/parsing/engines/docling/engine.py:DoclingParser.parse] |
| `except OSError` | `ParserError` | [deeptutor/services/parsing/engines/docling/local_worker.py:parse_local] |
| `if return_code != 0` | `ParserError` | [deeptutor/services/parsing/engines/docling/local_worker.py:parse_local] |
| `if not source_path.is_file()` | `ParserError` | [deeptutor/services/parsing/engines/docling/remote.py:parse_remote] |
| `if not (config.api_base_url or '').strip()` | `ParserError` — Docling remote mode has no server URL configured. Set one under Settings → Document Parsing. | [deeptutor/services/parsing/engines/docling/remote.py:parse_remote] |
| `except Exception` | `ParserError` | [deeptutor/services/parsing/engines/liteparse/engine.py:LiteParseParser.parse] |
| `except Exception` | `ParserError` | [deeptutor/services/parsing/engines/markitdown/engine.py:MarkItDownParser.parse] |
| `if sys.platform == 'win32'; if len(threads) != 1` | `RuntimeError` — Cannot identify the suspended MinerU main thread | [deeptutor/services/parsing/engines/mineru/_process.py:cli_process] |
| `if sys.platform == 'win32' and job is not None; if time.monotonic() >= deadline` | `RuntimeError` — MinerU process-tree cleanup did not settle | [deeptutor/services/parsing/engines/mineru/_process.py:cli_process] |
| `if suffix not in MINERU_SUPPORTED_FORMATS` | `MinerUError` | [deeptutor/services/parsing/engines/mineru/backend.py:parse_document_to_workdir] |
| `if pdf_path.suffix.lower() not in MINERU_PDF_FORMATS` | `MinerUError` | [deeptutor/services/parsing/engines/mineru/backend.py:parse_pdf_to_workdir] |
| `if not config.api_keys` | `MinerUError` — MinerU cloud mode is selected but no API token is configured. Add a token in Settings → MinerU, or switch to local mode. | [deeptutor/services/parsing/engines/mineru/cloud.py:parse_cloud] |
| `if not source_path.is_file()` | `MinerUError` | [deeptutor/services/parsing/engines/mineru/cloud.py:parse_cloud] |
| `except ImportError` | `MinerUError` — Tiny-scan normalization requires PyMuPDF. Install the deeptutor[parse-pymupdf4llm] extra or disable normalize_tiny_scans. | [deeptutor/services/parsing/engines/mineru/normalization.py:_plan] |

## Side Effects

Reads source bytes, writes parsed cache/assets, may spawn local parsers/download models or send documents to cloud/Tika. Progress callbacks, cache/process locks and optional imports affect lifecycle.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/parsing`. This command was not run for this documentation task.
