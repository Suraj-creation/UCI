# services/web_source

## Overview

Documentation-source synchronization crawls bounded pages, extracts article Markdown/navigation/headings and reconciles KB content. SQLite scheduling/job state and bilingual pairing are durable separately from a live crawl.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/web_source/__init__.py` | Web-source sync subsystem: crawl doc sites into KBs. |
| `deeptutor/services/web_source/bilingual.py` | Bilingual source pairing and language variant alignment for web sources. |
| `deeptutor/services/web_source/crawler.py` | Async documentation-site crawler. |
| `deeptutor/services/web_source/html_extractor.py` | HTML-to-markdown extraction for documentation sites. |
| `deeptutor/services/web_source/markdown.py` | Markdown cleanup shared by web-source persistence and reading ingestion. |
| `deeptutor/services/web_source/navigation.py` | Build navigation trees for web-source KBs. |
| `deeptutor/services/web_source/repository.py` | Durable scheduling state for web-source synchronization. |
| `deeptutor/services/web_source/robots.py` | Per-crawl robots rules and host pacing for documentation sync (#1429). |
| `deeptutor/services/web_source/scheduler.py` | Durable background scheduler for account-scoped web sources. |
| `deeptutor/services/web_source/snapshot_assets.py` | Safe, local image assets for captured web Markdown. |
| `deeptutor/services/web_source/sync.py` | Sync logic: crawl a doc site and ingest pages into a KB. |

## Interface

`crawl_docs_site` returns CrawlResult; `crawl_and_diff` compares fetched state. SQLiteWebSourceSyncRepository persists jobs/pairs. Extraction functions return content/navigation/language alternates.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `normalize_language(code: str | None) -> str` — [deeptutor/services/web_source/bilingual.py:normalize_language]. Normalize a language tag to its canonical primary language code.
- `is_supported_pair(lang_a: str, lang_b: str) -> bool` — [deeptutor/services/web_source/bilingual.py:is_supported_pair]. Check if two languages form a supported bilingual pairing.
- `extract_url_language_and_stem(url: str) -> tuple[str, str]` — [deeptutor/services/web_source/bilingual.py:extract_url_language_and_stem]. Extract language code (if in URL path) and the language-agnostic stem path.
- `detect_bilingual_pairings(pages: list[Any], page_file_map: dict[str, str] | None=None) -> list[dict[str, Any]]` — [deeptutor/services/web_source/bilingual.py:detect_bilingual_pairings]. Detect bilingual page pairings among crawled pages.
- `CrawledPage` — [deeptutor/services/web_source/crawler.py:CrawledPage]. One crawled documentation page.
- `CrawlResult` — [deeptutor/services/web_source/crawler.py:CrawlResult]. Outcome of a single :func:`crawl_docs_site` invocation.
- `async crawl_docs_site(base_url: str, *, max_depth: int=DEFAULT_MAX_DEPTH, max_pages: int=DEFAULT_MAX_PAGES, timeout_s: float=DEFAULT_TIMEOUT_S, client_factory: Any=None) -> CrawlResult` — [deeptutor/services/web_source/crawler.py:crawl_docs_site]. Crawl a documentation site starting from *base_url*.
- `CrawlDiff` — [deeptutor/services/web_source/crawler.py:CrawlDiff]. Result of crawling a source, diffing against stored hashes, and writing.
- `async crawl_and_diff(source: dict, raw_dir: Path, *, max_depth: int | None=None, max_pages: int | None=None) -> CrawlDiff` — [deeptutor/services/web_source/crawler.py:crawl_and_diff]. Crawl one source, diff against stored hashes, write changed pages.
- `extract_navigation(raw_html: str, base_url: str) -> list[dict]` — [deeptutor/services/web_source/html_extractor.py:extract_navigation]. Extract navigation links from a doc-site page sidebar.
- `extract_headings(markdown: str) -> list[dict]` — [deeptutor/services/web_source/html_extractor.py:extract_headings]. Extract ATX-style headings from markdown text.
- `extract_article_markdown(raw_html: str, base_url: str='') -> tuple[str, str]` — [deeptutor/services/web_source/html_extractor.py:extract_article_markdown]. Extract ``(title, markdown)`` from a doc-site HTML page.
- `extract_page_language_and_alternates(raw_html: str, base_url: str='') -> tuple[str, dict[str, str]]` — [deeptutor/services/web_source/html_extractor.py:extract_page_language_and_alternates]. Extract page language attribute and alternate hreflang URLs.
- `strip_leading_snapshot_provenance(markdown: str) -> str` — [deeptutor/services/web_source/markdown.py:strip_leading_snapshot_provenance]. Remove only crawler provenance comments from a snapshot's preamble.
- `flat_to_tree(links: list[dict], url_to_file: dict[str, str]) -> list[dict]` — [deeptutor/services/web_source/navigation.py:flat_to_tree]. Convert a flat list of navigation links into a nested tree.
- `build_navigation_manifest(nav_links: list[dict], nav_kind: str, page_urls: dict[str, str]) -> dict` — [deeptutor/services/web_source/navigation.py:build_navigation_manifest]. Build a serializable navigation manifest from crawl output.
- `WebSourceSyncJob` — [deeptutor/services/web_source/repository.py:WebSourceSyncJob]. One durable row per account-scoped knowledge-base source.
- `WebSourceBilingualPairing` — [deeptutor/services/web_source/repository.py:WebSourceBilingualPairing]. One durable bilingual pairing between two crawled pages.
- `SQLiteWebSourceSyncRepository` — [deeptutor/services/web_source/repository.py:SQLiteWebSourceSyncRepository]. WAL-backed job state shared by API requests and the scheduler.
- `SQLiteWebSourceSyncRepository.__init__(self, path: Path) -> None` — [deeptutor/services/web_source/repository.py:SQLiteWebSourceSyncRepository.__init__].
- `SQLiteWebSourceSyncRepository.delete(self, job_key: tuple[str, str, str]) -> bool` — [deeptutor/services/web_source/repository.py:SQLiteWebSourceSyncRepository.delete]. Remove a job after its source has been deleted.
- `SQLiteWebSourceSyncRepository.get(self, job_key: tuple[str, str, str]) -> WebSourceSyncJob | None` — [deeptutor/services/web_source/repository.py:SQLiteWebSourceSyncRepository.get].
- `RobotsPolicy` — [deeptutor/services/web_source/robots.py:RobotsPolicy].
- `parse_robots_txt(raw: str) -> RobotsPolicy` — [deeptutor/services/web_source/robots.py:parse_robots_txt].
- `CrawlAccess` — [deeptutor/services/web_source/robots.py:CrawlAccess]. Cache by origin; serialize request starts per host, including redirects.
- `CrawlAccess.__init__(self, client: httpx.AsyncClient) -> None` — [deeptutor/services/web_source/robots.py:CrawlAccess.__init__].
- `default_repository() -> SQLiteWebSourceSyncRepository` — [deeptutor/services/web_source/scheduler.py:default_repository].
- `normalize_sync_interval(value: Any) -> int` — [deeptutor/services/web_source/scheduler.py:normalize_sync_interval].
- `WebSourceSyncScheduler` — [deeptutor/services/web_source/scheduler.py:WebSourceSyncScheduler]. Run due web-source jobs while preserving state across restarts.
- `WebSourceSyncScheduler.__init__(self, *, repository: SQLiteWebSourceSyncRepository | None=None, manager_factory: Callable[[], Any] | None=None, check_interval_s: float=WEB_SYNC_CHECK_SECONDS, max_concurrency: int=WEB_SYNC_MAX_CONCURRENCY) -> None` — [deeptutor/services/web_source/scheduler.py:WebSourceSyncScheduler.__init__].
- `async WebSourceSyncScheduler.start(self) -> None` — [deeptutor/services/web_source/scheduler.py:WebSourceSyncScheduler.start].
- `async WebSourceSyncScheduler.stop(self) -> None` — [deeptutor/services/web_source/scheduler.py:WebSourceSyncScheduler.stop].
- `get_web_source_sync_scheduler() -> WebSourceSyncScheduler` — [deeptutor/services/web_source/scheduler.py:get_web_source_sync_scheduler].
- `async start_web_source_sync_scheduler() -> None` — [deeptutor/services/web_source/scheduler.py:start_web_source_sync_scheduler].
- `async stop_web_source_sync_scheduler() -> None` — [deeptutor/services/web_source/scheduler.py:stop_web_source_sync_scheduler].
- `SnapshotAsset` — [deeptutor/services/web_source/snapshot_assets.py:SnapshotAsset].
- `async localize_snapshot_images(markdown: str, material_id: str, *, fetcher: ImageFetcher | None=None) -> tuple[str, dict[str, bytes]]` — [deeptutor/services/web_source/snapshot_assets.py:localize_snapshot_images]. Cache bounded raster images and replace hotlinks with local API URLs.
- `async fetch_snapshot_image(url: str, *, timeout_s: float=DEFAULT_TIMEOUT_S, client_factory: Any=None, host_validator: Any=None) -> SnapshotAsset | None` — [deeptutor/services/web_source/snapshot_assets.py:fetch_snapshot_image]. Fetch one public raster image with redirect, MIME, and size guards.
- `snapshot_asset_mime(data: bytes) -> str | None` — [deeptutor/services/web_source/snapshot_assets.py:snapshot_asset_mime].
- `WebSyncResult` — [deeptutor/services/web_source/sync.py:WebSyncResult]. Outcome of a single ``sync_source()`` invocation.
- `async sync_source(kb_name: str, source: dict[str, Any], *, base_dir: str=DEFAULT_BASE_DIR, max_depth: int | None=None, max_pages: int | None=None) -> WebSyncResult` — [deeptutor/services/web_source/sync.py:sync_source]. Crawl and sync one web source into the named KB (legacy per-file path).


### Data shapes

- [deeptutor/services/web_source/crawler.py:CrawledPage]: `url: str`; `title: str`; `markdown: str`; `content_hash: str`; `headings: list[dict] = field(default_factory=list)`; `language: str = ''`; `alternate_links: dict[str, str] = field(default_factory=dict)`.
- [deeptutor/services/web_source/crawler.py:CrawlResult]: `pages: list[CrawledPage] = field(default_factory=list)`; `errors: list[str] = field(default_factory=list)`; `navigation_links: list[dict] = field(default_factory=list)`; `navigation_kind: str = ''`.
- [deeptutor/services/web_source/crawler.py:CrawlDiff]: `ok: bool = True`; `error: str = ''`; `url: str = ''`; `page_hashes: dict[str, str] = field(default_factory=dict)`; `page_files: list[str] = field(default_factory=list)`; `page_urls: dict[str, str] = field(default_factory=dict)`; `pages_added: list[str] = field(default_factory=list)`; `pages_updated: list[str] = field(default_factory=list)`; `pages_unchanged: list[str] = field(default_factory=list)`; `pages_removed: list[str] = field(default_factory=list)`; `changed_paths: list[str] = field(default_factory=list)`; `navigation: dict = field(default_factory=dict)`; `pairings: list[dict] = field(default_factory=list)`.
- [deeptutor/services/web_source/repository.py:WebSourceSyncJob]: `owner_id: str`; `kb_name: str`; `source_id: str`; `next_run_at_ms: int`; `updated_at_ms: int`; `state: str = 'pending'`; `last_run_at_ms: int | None = None`; `attempt: int = 0`; `error: str | None = None`; `cancel_requested: bool = False`; `runner_id: str = ''`; `lease_until_ms: int | None = None`.
- [deeptutor/services/web_source/repository.py:WebSourceBilingualPairing]: `owner_id: str`; `kb_name: str`; `source_id: str`; `pairing_id: str`; `source_url: str`; `target_url: str`; `source_file: str`; `target_file: str`; `source_lang: str`; `target_lang: str`; `pairing_method: str`; `updated_at_ms: int`.
- [deeptutor/services/web_source/robots.py:RobotsPolicy]: `rules: tuple[tuple[str, bool], ...] = ()`; `crawl_delay_s: float = 0.0`; `available: bool = True`.
- [deeptutor/services/web_source/snapshot_assets.py:SnapshotAsset]: `data: bytes`; `mime: str`; `extension: str`.
- [deeptutor/services/web_source/sync.py:WebSyncResult]: `ok: bool`; `pages_added: int = 0`; `pages_updated: int = 0`; `pages_removed: int = 0`; `pages_unchanged: int = 0`; `error: str = ''`; `bilingual_pairs_count: int = 0`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.knowledge.add_documents`, `deeptutor.knowledge.manager`, `deeptutor.multi_user.context`, `deeptutor.multi_user.knowledge_access`, `deeptutor.multi_user.models`, `deeptutor.multi_user.paths`, `deeptutor.services.rag.file_routing`, `deeptutor.services.rag.service`, `deeptutor.tools.web_fetch`.
- Observed consumers (static absolute imports): `deeptutor_cli/kb.py`, `deeptutor/api/main.py`, `deeptutor/knowledge/manager.py`, `deeptutor/reading/ingestion.py`, `deeptutor/tools/web_fetch.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/reading.py`.

## Invariants

- Crawling follows explicit site/limit policy [deeptutor/services/web_source/crawler.py:crawl_docs_site].
- Durable sync job/pair ownership is distinct from process scheduling [deeptutor/services/web_source/repository.py:WebSourceBilingualPairing].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if job is None` | `RuntimeError` — Web source synchronization job could not be created | [deeptutor/services/web_source/repository.py:SQLiteWebSourceSyncRepository.ensure_source] |
| `if not files` | `RuntimeError` — No source files remain after removing deleted web pages | [deeptutor/services/web_source/sync.py:_rebuild_index_after_removal] |
| `if not success` | `RuntimeError` — The knowledge-base index rebuild produced no documents | [deeptutor/services/web_source/sync.py:_rebuild_index_after_removal] |

## Side Effects

HTTP/HTML reads, Markdown writes/removals, SQLite job/pair updates, background tasks and downstream KB indexing. External content changes can alter synchronized local files.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/web_source`. This command was not run for this documentation task.
