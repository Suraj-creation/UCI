# services/rag-retrieval

## Overview

Retrieval support composes query rewriting, hybrid retrieval/reranking, engine clients and grounded source projection. It also owns read-only structural exercise lookup, bounded page/visual access and retrieval-quality evaluation/report comparison.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/rag/query_rewrite.py` | Single-query rewrite for retrieval. |
| `deeptutor/services/rag/smart_retriever.py` | Higher-level multi-query retrieval helpers built on top of RAGService. |
| `deeptutor/services/rag/source_visuals.py` | Exact source evidence and bounded local PDF page access (#1610). |
| `deeptutor/services/rag/visual_coverage.py` | Inspect extraction limits without equating emitted assets with whole-book coverage. |
| `deeptutor/services/rag/eval/dataset.py` | QA-set schema for knowledge-base retrieval evaluation. |
| `deeptutor/services/rag/eval/diff.py` | Compare two retrieval-evaluation reports to quantify a settings change. |
| `deeptutor/services/rag/eval/matching.py` | Gold-passage matching for retrieval evaluation. |
| `deeptutor/services/rag/eval/metrics.py` | Rank-aware retrieval metrics for knowledge-base evaluation. |
| `deeptutor/services/rag/eval/report.py` | Report shape for a retrieval-evaluation run. |
| `deeptutor/services/rag/eval/runner.py` | Run an evaluation set against a knowledge base and score its retrieval. |
| `deeptutor/services/rag/pipelines/graphrag/engine.py` | Thin adapter over the GraphRAG (microsoft/graphrag) Python API. |
| `deeptutor/services/rag/pipelines/graphrag/errors.py` | Typed, secret-free GraphRAG pipeline errors for API and task reporting. |
| `deeptutor/services/rag/pipelines/ima/client.py` | Client for Tencent IMA's knowledge-base OpenAPI (``/openapi/wiki/v1``). |
| `deeptutor/services/rag/pipelines/ima/envelope.py` | The response envelope every Tencent IMA OpenAPI call answers with. |
| `deeptutor/services/rag/pipelines/ima/inventory.py` | What a connected IMA library actually contains — its document inventory. |
| `deeptutor/services/rag/pipelines/ima/media.py` | Fetching and reading one IMA item's actual content. |
| `deeptutor/services/rag/pipelines/ima/models.py` | Typed views over IMA's wire payloads, and the parsers that produce them. |
| `deeptutor/services/rag/pipelines/ima/notes.py` | Client for Tencent IMA's notes OpenAPI (``/openapi/note/v1``). |
| `deeptutor/services/rag/pipelines/ima/probe.py` | Probe a Tencent IMA knowledge base before connecting a KB to it. |
| `deeptutor/services/rag/pipelines/ima/sources.py` | Shaping IMA search results into the grounded context the ``rag`` tool expects. |
| `deeptutor/services/rag/pipelines/ima/transport.py` | HTTP transport shared by every Tencent IMA OpenAPI call. |
| `deeptutor/services/rag/pipelines/kiwix/client.py` | Bounded client for kiwix-serve's public search and raw-content APIs. |
| `deeptutor/services/rag/pipelines/lightrag/engine.py` | Exact-version adapter over the LightRAG 1.5 native Python SDK. |
| `deeptutor/services/rag/pipelines/lightrag_server/client.py` | Thin async HTTP client for an external LightRAG server's REST API. |
| `deeptutor/services/rag/pipelines/lightrag_server/probe.py` | Probe an external LightRAG server before connecting a KB to it. |
| `deeptutor/services/rag/pipelines/llamaindex/errors.py` | Error normalization for LlamaIndex-backed RAG retrieval. |
| `deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py` | Read-only, structural exercise lookup ahead of semantic retrieval. |
| `deeptutor/services/rag/pipelines/llamaindex/rerank.py` | Optional cross-encoder reranking for the LlamaIndex pipeline. |
| `deeptutor/services/rag/pipelines/llamaindex/retrievers.py` | Retriever composition for the LlamaIndex RAG pipeline. |
| `deeptutor/services/rag/pipelines/pageindex/client.py` | Async adapter around the synchronous PageIndex SDK clients. |
| `deeptutor/services/rag/pipelines/pageindex/reasoning.py` | A small DeepTutor agent loop for workflow-owned PageIndex reading. |
| `deeptutor/services/rag/pipelines/pageindex/tools.py` | Turn-scoped DeepTutor wrappers for PageIndex Cloud and OSS SDK tools. |
| `deeptutor/services/rag/pipelines/weknora/client.py` | Thin HTTP client for Tencent WeKnora's documented REST API. |
| `deeptutor/services/rag/pipelines/weknora/probe.py` | Validate a WeKnora endpoint, API key, and knowledge-base binding. |

## Interface

maybe_rewrite returns effective query plus optional provenance and fails open to the original query. SmartRetriever runs bounded multiple query hints. LlamaIndex retrievers compose vector/BM25 with optional cross-encoder rerank and corpus-scoped selection. GraphRAG/LightRAG engines own native query conversion/lifecycle; external clients/probes normalize HTTP responses. PageIndex tool bundles expose read-only provider tools for the caller's reasoning loop and convert actual page reads to sources. IMA transport/envelope/models distinguish auth/rate/network/schema failures; inventory/media/notes APIs support separate browse/read/authoring tools.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `RewriteOutcome` — [deeptutor/services/rag/query_rewrite.py:RewriteOutcome]. What the rewrite layer did to one query.
- `async rewrite_query(query: str, *, settings: dict[str, Any] | None=None, complete_fn: Callable[..., Awaitable[str]] | None=None) -> RewriteOutcome` — [deeptutor/services/rag/query_rewrite.py:rewrite_query]. Rewrite ``query`` per ``settings``; always fail open to the original.
- `async maybe_rewrite(query: str, *, rewrite: bool | None=None, settings: dict[str, Any] | None=None, complete_fn: Callable[..., Awaitable[str]] | None=None) -> tuple[str, Optional[RewriteOutcome]]` — [deeptutor/services/rag/query_rewrite.py:maybe_rewrite]. Return ``(effective_query, outcome)`` for :meth:`RAGService.search`.
- `SmartRetriever` — [deeptutor/services/rag/smart_retriever.py:SmartRetriever]. Generate query variants, retrieve passages, and aggregate them.
- `SmartRetriever.__init__(self, search: SearchFunc)` — [deeptutor/services/rag/smart_retriever.py:SmartRetriever.__init__].
- `figure_labels(text: str) -> list[str]` — [deeptutor/services/rag/source_visuals.py:figure_labels].
- `figure_references(text: str) -> list[str]` — [deeptutor/services/rag/source_visuals.py:figure_references].
- `source_file(kb_dir: Path, source_path: str) -> Path` — [deeptutor/services/rag/source_visuals.py:source_file].
- `source_state(kb_dir: Path, record: dict[str, Any]) -> str` — [deeptutor/services/rag/source_visuals.py:source_state].
- `page_image(kb_dir: Path, source_path: str, page: int, *, expected_hash: str='', region: list[float] | None=None) -> tuple[dict[str, Any], bytes]` — [deeptutor/services/rag/source_visuals.py:page_image]. Render actual vector/text/table layout, optionally a normalized crop.
- `source_url(kb_name: str, record: dict[str, Any], *, image: bool=False) -> str` — [deeptutor/services/rag/source_visuals.py:source_url].
- `VisualEvidence` — [deeptutor/services/rag/source_visuals.py:VisualEvidence].
- `retrieve_visual(kb_dir: Path, kb_name: str, *, query: str='', source_path: str='', asset_id: str='', figure: str='', page: int | None=None, region: list[float] | None=None, source_hash: str='') -> VisualEvidence` — [deeptutor/services/rag/source_visuals.py:retrieve_visual]. Exact references are resolved strictly; ambiguity never becomes similarity.
- `record_coverage(parsed: ParsedDocument, source: Path, kb_dir: Path, candidates: list[VisualAssetCandidate]) -> None` — [deeptutor/services/rag/visual_coverage.py:record_coverage].
- `coverage_overview(kb_dir: Path, *, source_path: str='', offset: int=0, limit: int=100) -> dict[str, Any]` — [deeptutor/services/rag/visual_coverage.py:coverage_overview].
- `EvalDatasetError` (ValueError) — [deeptutor/services/rag/eval/dataset.py:EvalDatasetError]. Raised when an evaluation set cannot be read or is structurally invalid.
- `EvalCase` (BaseModel) — [deeptutor/services/rag/eval/dataset.py:EvalCase]. One query with the gold passages that should be retrieved for it.
- `EvalDataset` (BaseModel) — [deeptutor/services/rag/eval/dataset.py:EvalDataset]. A named collection of evaluation cases.
- `load_dataset(path: str | Path, *, name: str='') -> EvalDataset` — [deeptutor/services/rag/eval/dataset.py:load_dataset]. Read an evaluation set from ``path``.
- `MetricDelta` — [deeptutor/services/rag/eval/diff.py:MetricDelta]. One metric's baseline value, candidate value, and signed change.
- `CaseDelta` — [deeptutor/services/rag/eval/diff.py:CaseDelta]. One query's metric deltas, comparing only where both runs scored it.
- `EvalDiff` — [deeptutor/services/rag/eval/diff.py:EvalDiff]. The per-metric and per-case movement between a baseline and a candidate run.
- `diff_reports(baseline: Any, candidate: Any, *, baseline_label: str='baseline', candidate_label: str='candidate') -> EvalDiff` — [deeptutor/services/rag/eval/diff.py:diff_reports]. Diff two evaluation reports (objects or ``to_dict`` mappings).
- `normalize_text(value: str) -> str` — [deeptutor/services/rag/eval/matching.py:normalize_text]. Lower-case ``value`` and collapse whitespace for containment checks.
- `tokenize(value: str) -> list[str]` — [deeptutor/services/rag/eval/matching.py:tokenize]. Split ``value`` into comparison tokens (ASCII words + CJK characters).
- `source_text(source: Any) -> str` — [deeptutor/services/rag/eval/matching.py:source_text]. Return the text of one citation record, across the engines' shapes.
- `MatchPolicy` — [deeptutor/services/rag/eval/matching.py:MatchPolicy]. Thresholds for treating a retrieved chunk as covering a gold passage.
- `MatchResult` — [deeptutor/services/rag/eval/matching.py:MatchResult]. Which gold passages a chunk covers, plus the strongest coverage ratio.
- `GoldPassage` — [deeptutor/services/rag/eval/matching.py:GoldPassage]. A gold passage prepared once, then matched against every retrieved chunk.
- `RelevanceMatcher` — [deeptutor/services/rag/eval/matching.py:RelevanceMatcher]. Decide whether retrieved chunks cover one case's gold passages.
- `RelevanceMatcher.__init__(self, gold: Sequence[str], policy: MatchPolicy | None=None) -> None` — [deeptutor/services/rag/eval/matching.py:RelevanceMatcher.__init__].
- `metric_keys(k: int) -> tuple[str, ...]` — [deeptutor/services/rag/eval/metrics.py:metric_keys]. Report keys for a cutoff ``k``, in display order.
- `hit_flags(hits: Hits, k: int | None=None) -> list[bool]` — [deeptutor/services/rag/eval/metrics.py:hit_flags]. Whether each rank (up to ``k``) covered at least one gold passage.
- `recall_at_k(hits: Hits, gold_count: int, k: int) -> float` — [deeptutor/services/rag/eval/metrics.py:recall_at_k]. Share of the case's gold passages retrieved within the top ``k``.
- `precision_at_k(hits: Hits, k: int) -> float` — [deeptutor/services/rag/eval/metrics.py:precision_at_k]. Share of the retrieved chunks within ``k`` that covered a gold passage.
- `hit_at_k(hits: Hits, k: int) -> float` — [deeptutor/services/rag/eval/metrics.py:hit_at_k]. ``1.0`` when any gold passage reached the top ``k`` — the citation hit rate.
- `reciprocal_rank(hits: Hits, k: int | None=None) -> float` — [deeptutor/services/rag/eval/metrics.py:reciprocal_rank]. Reciprocal rank of the first chunk that covered a gold passage (MRR@k).
- `average_precision(hits: Hits, gold_count: int, k: int | None=None) -> float` — [deeptutor/services/rag/eval/metrics.py:average_precision]. Mean of the precision measured each time a *new* gold passage appears.
- `ndcg_at_k(hits: Hits, gold_count: int, k: int) -> float` — [deeptutor/services/rag/eval/metrics.py:ndcg_at_k]. Binary nDCG@k — whether the gold passages are ranked near the top.
- `QueryMetrics` — [deeptutor/services/rag/eval/metrics.py:QueryMetrics]. One case's retrieval scores, plus the counts a report should show.
- `evaluate_hits(query_id: str, hits: Hits, gold_count: int, k: int) -> QueryMetrics` — [deeptutor/services/rag/eval/metrics.py:evaluate_hits]. Score one case's ranking at cutoff ``k``.
- `aggregate_query_metrics(items: Sequence[QueryMetrics], k: int) -> dict[str, float | int]` — [deeptutor/services/rag/eval/metrics.py:aggregate_query_metrics]. Macro-average the metrics of ``items`` at cutoff ``k``.
- `format_metric(value: float | int) -> str` — [deeptutor/services/rag/eval/report.py:format_metric]. Format one metric for a table cell or a summary line.
- `EvalReport` — [deeptutor/services/rag/eval/report.py:EvalReport]. Everything one evaluation run produced.
- `QueryEvaluation` — [deeptutor/services/rag/eval/runner.py:QueryEvaluation]. One case's retrieval result, its ranked hits, and its metrics.
- `RetrievalEvaluator` — [deeptutor/services/rag/eval/runner.py:RetrievalEvaluator]. Score a knowledge base against an evaluation set.
- `RetrievalEvaluator.__init__(self, *, kb_name: str, kb_base_dir: str | None=None, k: int=5, mode: str | None=None, query_limit: int | None=None, policy: MatchPolicy | None=None, search_fn: SearchFn | None=None, provider: str='', rewrite: bool | None=None) -> None` — [deeptutor/services/rag/eval/runner.py:RetrievalEvaluator.__init__].
- `async evaluate_dataset(dataset: EvalDataset, *, kb_name: str, kb_base_dir: str | None=None, k: int=5, mode: str | None=None, query_limit: int | None=None, policy: MatchPolicy | None=None, search_fn: SearchFn | None=None, provider: str='', rewrite: bool | None=None, progress: ProgressFn | None=None) -> EvalReport` — [deeptutor/services/rag/eval/runner.py:evaluate_dataset]. Score one dataset against one knowledge base (see :class:`RetrievalEvaluator`).
- `async probe_completion_model(llm_cfg: Any) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/graphrag/engine.py:probe_completion_model]. Test one completion config against GraphRAG's structured-output contract.
- `async preflight_embedding(root_dir: Path) -> None` — [deeptutor/services/rag/pipelines/graphrag/engine.py:preflight_embedding]. Validate one settings snapshot through GraphRAG's real embedding client.
- `async preflight_completion(root_dir: Path) -> None` — [deeptutor/services/rag/pipelines/graphrag/engine.py:preflight_completion]. Validate the completion model from the exact persisted settings snapshot.
- `async build(root_dir: Path, *, is_update: bool=False, preflight_embedding_model: bool=True) -> None` — [deeptutor/services/rag/pipelines/graphrag/engine.py:build]. Run the GraphRAG indexing pipeline rooted at ``root_dir``.
- `async search(root_dir: Path, query: str, mode: str | None=None) -> tuple[str, dict]` — [deeptutor/services/rag/pipelines/graphrag/engine.py:search]. Run a GraphRAG query and return ``(response_text, context_data)``.
- `GraphRagPipelineError` (RuntimeError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagPipelineError]. Base error carrying stable metadata for GraphRAG pipeline failures.
- `GraphRagModelError` (GraphRagPipelineError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagModelError]. Base error carrying stable metadata for GraphRAG model failures.
- `GraphRagModelIncompatibleError` (GraphRagModelError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagModelIncompatibleError]. Raised when a model cannot satisfy GraphRAG's structured-output contract.
- `GraphRagStructuredOutputError` (GraphRagModelIncompatibleError, ValueError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagStructuredOutputError]. Raised when both native and fallback output fail strict schema validation.
- `GraphRagStructuredOutputTruncatedError` (GraphRagModelError, ValueError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagStructuredOutputTruncatedError]. Raised when strict validation fails because the provider truncated its response.
- `GraphRagStructuredOutputTruncatedError.__init__(self, _provider_detail: str | None=None) -> None` — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagStructuredOutputTruncatedError.__init__]. Discard provider response details and retain only the safe public message.
- `GraphRagUnsupportedProviderError` (GraphRagModelIncompatibleError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagUnsupportedProviderError]. Raised when GraphRAG cannot use a provider's authentication transport.
- `GraphRagModelAuthenticationError` (GraphRagModelError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagModelAuthenticationError]. Raised when the provider rejects the configured credentials.
- `GraphRagModelRateLimitError` (GraphRagModelError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagModelRateLimitError]. Raised when compatibility cannot be checked because of provider throttling.
- `GraphRagModelConnectionError` (GraphRagModelError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagModelConnectionError]. Raised when a transient provider or network failure prevents a model call.
- `GraphRagModelEndpointError` (GraphRagModelError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagModelEndpointError]. Raised when the configured endpoint or model cannot be found.
- `GraphRagEmbeddingError` (GraphRagPipelineError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingError]. Base error for GraphRAG embedding transport and response failures.
- `GraphRagEmbeddingProviderUnsupportedError` (GraphRagEmbeddingError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingProviderUnsupportedError]. Raised before indexing when the active embedding transport is not supported.
- `GraphRagEmbeddingProviderUnsupportedError.__init__(self) -> None` — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingProviderUnsupportedError.__init__].
- `GraphRagEmbeddingAuthenticationError` (GraphRagEmbeddingError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingAuthenticationError]. Raised when GraphRAG embedding credentials are rejected.
- `GraphRagEmbeddingRateLimitError` (GraphRagEmbeddingError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingRateLimitError]. Raised when the embedding provider throttles the preflight or indexing call.
- `GraphRagEmbeddingConnectionError` (GraphRagEmbeddingError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingConnectionError]. Raised when the GraphRAG embedding provider cannot be reached.
- `GraphRagEmbeddingEndpointError` (GraphRagEmbeddingError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingEndpointError]. Raised when the GraphRAG embedding model or endpoint returns not found.
- `GraphRagEmbeddingResponseError` (GraphRagEmbeddingError, ValueError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingResponseError]. Raised when the embedding provider returns an unusable vector response.
- `GraphRagEmbeddingProbeError` (GraphRagEmbeddingError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingProbeError]. Raised when an unexpected internal failure prevents embedding validation.
- `GraphRagEmbeddingProbeError.__init__(self) -> None` — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingProbeError.__init__].
- `GraphRagEmbeddingDimensionError` (GraphRagEmbeddingError, ValueError) — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingDimensionError]. Raised when the configured dimension differs from the provider response.
- `GraphRagEmbeddingDimensionError.__init__(self, *, configured: int, actual: int) -> None` — [deeptutor/services/rag/pipelines/graphrag/errors.py:GraphRagEmbeddingDimensionError.__init__].
- `is_unsupported_schema_error(error: BaseException) -> bool` — [deeptutor/services/rag/pipelines/graphrag/errors.py:is_unsupported_schema_error]. Return whether a provider explicitly rejected structured-output format support.
- `classify_embedding_error(error: BaseException) -> GraphRagPipelineError | None` — [deeptutor/services/rag/pipelines/graphrag/errors.py:classify_embedding_error]. Map embedding failures to stable, secret-free GraphRAG error metadata.
- `classify_model_error(error: BaseException) -> GraphRagPipelineError | None` — [deeptutor/services/rag/pipelines/graphrag/errors.py:classify_model_error]. Map known provider failures to stable GraphRAG errors without exposing details.
- `ImaClient` — [deeptutor/services/rag/pipelines/ima/client.py:ImaClient]. Stateless wrapper over the IMA knowledge-base OpenAPI.
- `ImaClient.__init__(self, config: ImaConfig, *, timeout: float=DEFAULT_TIMEOUT, transport: Optional[httpx.AsyncBaseTransport]=None) -> None` — [deeptutor/services/rag/pipelines/ima/client.py:ImaClient.__init__].
- `page_limit(limit: Any, *, maximum: int=MAX_PAGE_LIMIT) -> int` — [deeptutor/services/rag/pipelines/ima/client.py:page_limit]. Clamp a caller's page size into IMA's documented ``1..maximum`` range.
- `ImaAPIError` (RuntimeError) — [deeptutor/services/rag/pipelines/ima/envelope.py:ImaAPIError]. Raised when IMA returns an error envelope or an unexpected payload.
- `ImaAuthError` (ImaAPIError) — [deeptutor/services/rag/pipelines/ima/envelope.py:ImaAuthError]. Raised when IMA rejects the client id / API key pair.
- `ImaRateLimitError` (ImaAPIError) — [deeptutor/services/rag/pipelines/ima/envelope.py:ImaRateLimitError]. Raised when IMA rate-limits the request.
- `unwrap(payload: Any, *, status_code: int) -> dict[str, Any]` — [deeptutor/services/rag/pipelines/ima/envelope.py:unwrap]. Return the envelope's ``data`` object, or raise the mapped error.
- `ImaInventory` — [deeptutor/services/rag/pipelines/ima/inventory.py:ImaInventory]. A connected IMA library's documents, as folder-relative paths.
- `read_inventory(entry: Mapping[str, Any], *, client_factory=None, use_cache: bool=True) -> Optional[ImaInventory]` — [deeptutor/services/rag/pipelines/ima/inventory.py:read_inventory]. Return the inventory of the IMA library *entry* points at.
- `clear_cache() -> None` — [deeptutor/services/rag/pipelines/ima/inventory.py:clear_cache]. Drop every cached inventory (used by tests and after a KB is re-bound).
- `ImaMediaContent` — [deeptutor/services/rag/pipelines/ima/media.py:ImaMediaContent]. One IMA item's content, as either note text or downloaded file bytes.
- `async download_media(url: str, *, headers: dict[str, str], timeout: float, transport: Optional[httpx.AsyncBaseTransport]=None) -> ImaMediaContent` — [deeptutor/services/rag/pipelines/ima/media.py:download_media]. Stream a COS media URL into memory, bounded by :data:`MAX_MEDIA_BYTES`.
- `async extract_text(media: ImaMediaContent | None, *title_candidates: str, max_chars: int) -> str` — [deeptutor/services/rag/pipelines/ima/media.py:extract_text]. Plain text for *media*, truncated to *max_chars* (``""`` when unreadable).
- `validate_media_url(url: str) -> None` — [deeptutor/services/rag/pipelines/ima/media.py:validate_media_url].
- `media_headers(raw: object) -> dict[str, str]` — [deeptutor/services/rag/pipelines/ima/media.py:media_headers]. The subset of a response's suggested download headers we will forward.
- `media_filename(url: str, content_type: str | None) -> str` — [deeptutor/services/rag/pipelines/ima/media.py:media_filename]. A filename for the download, inferring an extension when the path lacks one.
- `ImaDocument` — [deeptutor/services/rag/pipelines/ima/models.py:ImaDocument]. One document in a knowledge base (a file, a web page, or a linked note).
- `ImaFolder` — [deeptutor/services/rag/pipelines/ima/models.py:ImaFolder]. One folder in a knowledge base's tree.
- `ImaKnowledgePage` — [deeptutor/services/rag/pipelines/ima/models.py:ImaKnowledgePage]. One cursor page of a knowledge base's contents.
- `ImaKnowledgeBase` — [deeptutor/services/rag/pipelines/ima/models.py:ImaKnowledgeBase]. One knowledge base available to a credential pair.
- `ImaNote` — [deeptutor/services/rag/pipelines/ima/models.py:ImaNote]. One note, flattened from the notes API's nested payload.
- `ImaNotebook` — [deeptutor/services/rag/pipelines/ima/models.py:ImaNotebook]. One notebook (a notes folder).
- `ImaImportedUrl` — [deeptutor/services/rag/pipelines/ima/models.py:ImaImportedUrl]. The per-URL verdict ``import_urls`` reports.
- `ImaPageCursor` — [deeptutor/services/rag/pipelines/ima/models.py:ImaPageCursor]. Cursor state shared by every paginated notes/knowledge response.
- `parse_knowledge_page(data: Mapping[str, Any]) -> ImaKnowledgePage` — [deeptutor/services/rag/pipelines/ima/models.py:parse_knowledge_page]. Decode one page of ``get_knowledge_list`` / ``search_knowledge``.
- `parse_knowledge_bases(data: Mapping[str, Any]) -> tuple[list[ImaKnowledgeBase], ImaPageCursor]` — [deeptutor/services/rag/pipelines/ima/models.py:parse_knowledge_bases]. Decode one page of ``search_knowledge_base``.
- `parse_imported_urls(data: Mapping[str, Any]) -> list[ImaImportedUrl]` — [deeptutor/services/rag/pipelines/ima/models.py:parse_imported_urls]. Decode ``import_urls``' per-URL results.
- `parse_note(raw: Any) -> ImaNote | None` — [deeptutor/services/rag/pipelines/ima/models.py:parse_note]. Flatten one note entry from any of the notes list/search payloads.
- `parse_notebook(raw: Any) -> ImaNotebook | None` — [deeptutor/services/rag/pipelines/ima/models.py:parse_notebook]. Flatten one notebook entry from ``list_note_folder_by_cursor``.
- `ImaNotesClient` — [deeptutor/services/rag/pipelines/ima/notes.py:ImaNotesClient]. Stateless wrapper over the IMA notes OpenAPI.
- `ImaNotesClient.__init__(self, config: ImaConfig, *, timeout: float=DEFAULT_TIMEOUT, transport: Optional[httpx.AsyncBaseTransport]=None) -> None` — [deeptutor/services/rag/pipelines/ima/notes.py:ImaNotesClient.__init__].
- `ImaProbe` — [deeptutor/services/rag/pipelines/ima/probe.py:ImaProbe].
- `async probe_knowledge_base(client_id: str, api_key: str, knowledge_base_id: str, *, client_factory=None) -> ImaProbe` — [deeptutor/services/rag/pipelines/ima/probe.py:probe_knowledge_base]. Check that *knowledge_base_id* is reachable with the given credentials.
- `documents_to_sources(documents: Iterable[ImaDocument]) -> list[dict[str, Any]]` — [deeptutor/services/rag/pipelines/ima/sources.py:documents_to_sources]. Map matched IMA documents into DeepTutor's ``sources`` shape.
- `hydration_targets(sources: Sequence[dict[str, Any]], *, budget: int=DEFAULT_HYDRATION_BUDGET, min_chars: int=MIN_USEFUL_SNIPPET_CHARS) -> list[int]` — [deeptutor/services/rag/pipelines/ima/sources.py:hydration_targets]. Indices of the sources worth fetching in full, in priority order.
- `render_context(sources: Sequence[dict[str, Any]]) -> str` — [deeptutor/services/rag/pipelines/ima/sources.py:render_context]. Flatten retrieved snippets into the grounded context block.
- `build_headers(config: ImaConfig) -> dict[str, str]` — [deeptutor/services/rag/pipelines/ima/transport.py:build_headers]. The credential headers every IMA request carries.
- `ImaTransport` — [deeptutor/services/rag/pipelines/ima/transport.py:ImaTransport]. POST one IMA method and return its unwrapped ``data`` object.
- `ImaTransport.__init__(self, config: ImaConfig, *, timeout: float=DEFAULT_TIMEOUT, transport: Optional[httpx.AsyncBaseTransport]=None) -> None` — [deeptutor/services/rag/pipelines/ima/transport.py:ImaTransport.__init__].
- `KiwixError` (ValueError) — [deeptutor/services/rag/pipelines/kiwix/client.py:KiwixError]. The configured server or selected archive cannot satisfy a request.
- `normalize_base_url(value: str) -> str` — [deeptutor/services/rag/pipelines/kiwix/client.py:normalize_base_url].
- `validate_zim_name(value: str) -> str` — [deeptutor/services/rag/pipelines/kiwix/client.py:validate_zim_name].
- `validate_article_path(value: str) -> str` — [deeptutor/services/rag/pipelines/kiwix/client.py:validate_article_path].
- `_PlainText.__init__(self) -> None` — [deeptutor/services/rag/pipelines/kiwix/client.py:_PlainText.__init__].
- `html_to_text(raw: str, *, max_chars: int=MAX_ARTICLE_CHARS) -> str` — [deeptutor/services/rag/pipelines/kiwix/client.py:html_to_text].
- `KiwixHit` — [deeptutor/services/rag/pipelines/kiwix/client.py:KiwixHit].
- `KiwixArchive` — [deeptutor/services/rag/pipelines/kiwix/client.py:KiwixArchive].
- `parse_catalog_xml(data: bytes, *, base_url: str) -> list[KiwixArchive]` — [deeptutor/services/rag/pipelines/kiwix/client.py:parse_catalog_xml]. Read exact ZIM identifiers from a bounded legacy OPDS acquisition feed.
- `parse_search_xml(data: bytes, *, base_url: str, zim_name: str) -> list[KiwixHit]` — [deeptutor/services/rag/pipelines/kiwix/client.py:parse_search_xml]. Accept only RSS items linked to the selected archive on this server.
- `KiwixClient` — [deeptutor/services/rag/pipelines/kiwix/client.py:KiwixClient].
- `KiwixClient.__init__(self, base_url: str, zim_name: str, *, transport: httpx.AsyncBaseTransport | None=None) -> None` — [deeptutor/services/rag/pipelines/kiwix/client.py:KiwixClient.__init__].
- `async KiwixClient.search(self, query: str, *, top_k: int=5) -> list[tuple[KiwixHit, str]]` — [deeptutor/services/rag/pipelines/kiwix/client.py:KiwixClient.search].
- `LightRagContractError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag/engine.py:LightRagContractError]. Raised when the pinned SDK returns a shape DeepTutor cannot trust.
- `installed_version() -> str` — [deeptutor/services/rag/pipelines/lightrag/engine.py:installed_version].
- `workspace_for(working_dir: Path) -> str` — [deeptutor/services/rag/pipelines/lightrag/engine.py:workspace_for].
- `build_rag(working_dir: Path, *, io_bridge: OwnerLoopBridge | None=None, enable_vlm: bool=False, indexing_snapshot: Any | None=None, query_roles: dict[str, Any] | None=None, embedding_config: EmbeddingConfig | None=None) -> Any` — [deeptutor/services/rag/pipelines/lightrag/engine.py:build_rag]. Construct one exact-version, version-isolated LightRAG instance.
- `async initialize(rag: Any) -> None` — [deeptutor/services/rag/pipelines/lightrag/engine.py:initialize].
- `async enqueue(rag: Any, staged: list[StagedDocument]) -> str` — [deeptutor/services/rag/pipelines/lightrag/engine.py:enqueue].
- `async confirmed_unaccepted(rag: Any, staged: list[StagedDocument]) -> list[StagedDocument]` — [deeptutor/services/rag/pipelines/lightrag/engine.py:confirmed_unaccepted]. Return documents whose missing doc_status row was strictly confirmed.
- `async finalize(rag: Any, *, cancel_pending: bool) -> None` — [deeptutor/services/rag/pipelines/lightrag/engine.py:finalize].
- `async query_with_sources(rag: Any, question: str, mode: str | None=None) -> tuple[str, list[dict[str, Any]]]` — [deeptutor/services/rag/pipelines/lightrag/engine.py:query_with_sources].
- `LightRagServerAPIError` (RuntimeError) — [deeptutor/services/rag/pipelines/lightrag_server/client.py:LightRagServerAPIError]. Raised when the LightRAG server returns an error or unexpected payload.
- `LightRagServerClient` — [deeptutor/services/rag/pipelines/lightrag_server/client.py:LightRagServerClient]. Stateless wrapper over an external LightRAG server's REST API.
- `LightRagServerClient.__init__(self, config: LightRagServerConfig, *, timeout: float=60.0, transport: Optional[httpx.AsyncBaseTransport]=None) -> None` — [deeptutor/services/rag/pipelines/lightrag_server/client.py:LightRagServerClient.__init__].
- `ServerProbe` — [deeptutor/services/rag/pipelines/lightrag_server/probe.py:ServerProbe].
- `async probe_server(server_url: str, api_key: str='', *, client_factory=None) -> ServerProbe` — [deeptutor/services/rag/pipelines/lightrag_server/probe.py:probe_server]. Inspect ``server_url`` for a reachable, authorised LightRAG server.
- `search_error_result(query: str, exc: Exception) -> Dict[str, Any]` — [deeptutor/services/rag/pipelines/llamaindex/errors.py:search_error_result]. Convert retrieval failures into actionable tool output.
- `requested_exercises(query: str) -> tuple[list[tuple[int, int]], str | None]` — [deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py:requested_exercises]. Do not interpret formula/figure/section queries or arithmetic as exercises.
- `Exercise` — [deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py:Exercise]. One numbered exercise and its contiguous parsed source blocks.
- `collect_exercises(blocks: list[dict[str, Any]]) -> list[Exercise]` — [deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py:collect_exercises]. Join problem text, equations and tables within exercise sections.
- `lookup_exercises(query: str, kb_dir: Path, cache_root: Path) -> dict[str, Any] | None` — [deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py:lookup_exercises]. Return exact candidates from ready PDF parses, or allow normal retrieval.
- `clear_reranker_cache() -> None` — [deeptutor/services/rag/pipelines/llamaindex/rerank.py:clear_reranker_cache]. Drop cached reranker models (used by tests and settings changes).
- `rerank_nodes(query: str, nodes: list[Any], *, top_k: int, model_name: str, loader: Callable[[str], Any] | None=None) -> list[Any]` — [deeptutor/services/rag/pipelines/llamaindex/rerank.py:rerank_nodes]. Rerank LlamaIndex results and return at most ``top_k`` nodes.
- `bm25_available() -> bool` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:bm25_available]. Whether LlamaIndex's BM25 retriever package is importable.
- `effective_retrieval_profile(profile: str | None) -> str` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:effective_retrieval_profile]. The retrieval profile that would actually run, given BM25 availability.
- `build_bm25_retriever(index: Any, storage_dir: Path, *, top_k: int) -> Any | None` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:build_bm25_retriever]. Build or load LlamaIndex's official BM25 retriever if available.
- `persist_bm25_retriever(index: Any, storage_dir: Path, *, top_k: int) -> bool` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:persist_bm25_retriever]. Persist BM25 sidecar index for faster hybrid retrieval.
- `build_retriever(index: Any, storage_dir: Path, *, top_k: int=5, config: RetrievalConfig | None=None) -> Any` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:build_retriever]. Compose the retrieval stack from official LlamaIndex retrievers.
- `retrieve_nodes(index: Any, storage_dir: Path, query: str, *, top_k: int=5) -> list[Any]` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:retrieve_nodes]. Run first-stage retrieval and the optional cross-encoder reranker.
- `retrieve_scoped_nodes(index: Any, query: str, document_keys: list[str], *, top_k: int=8) -> list[Any]` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:retrieve_scoped_nodes]. Restrict the corpus before retrieval, including the BM25 component.
- `_UnstemmedPageRetriever.__init__(self, nodes: list[Any]) -> None` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:_UnstemmedPageRetriever.__init__].
- `retrieve_legacy_pages(directory: Path, query: str, *, top_k: int=8) -> list[Any]` — [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:retrieve_legacy_pages].
- `resolve_oss_sdk_config() -> tuple[str, dict[str, Any]]` — [deeptutor/services/rag/pipelines/pageindex/client.py:resolve_oss_sdk_config]. Translate DeepTutor's active LLM into PageIndex's indexing lane.
- `PageIndexClient` — [deeptutor/services/rag/pipelines/pageindex/client.py:PageIndexClient]. Small async facade used by the DeepTutor RAG lifecycle.
- `PageIndexClient.__init__(self, sdk_client: Any) -> None` — [deeptutor/services/rag/pipelines/pageindex/client.py:PageIndexClient.__init__].
- `PageIndexReadingResult` — [deeptutor/services/rag/pipelines/pageindex/reasoning.py:PageIndexReadingResult].
- `_ReadingHost.__init__(self, *, tool_context: PageIndexToolContext, context: UnifiedContext, stream: StreamBus, client: Any, model: str | None, binding: str, reasoning_effort: str | None, source: str, stage: str) -> None` — [deeptutor/services/rag/pipelines/pageindex/reasoning.py:_ReadingHost.__init__].
- `async read_pageindex_with_agent(*, kb_name: str, system_prompt: str, user_prompt: str, context: UnifiedContext | None=None, stream: StreamBus | None=None, source: str, stage: str, max_iterations: int=8) -> PageIndexReadingResult` — [deeptutor/services/rag/pipelines/pageindex/reasoning.py:read_pageindex_with_agent]. Run the caller's reasoning stage with the selected PageIndex tools.
- `pageindex_sources_from_text(text: str, *, provider: str, kb_name: str='', doc_ids: dict[str, str] | None=None) -> list[dict[str, Any]]` — [deeptutor/services/rag/pipelines/pageindex/tools.py:pageindex_sources_from_text]. Normalize real PageIndex page reads into DeepTutor source rows.
- `PageIndexSDKTool` (BaseTool) — [deeptutor/services/rag/pipelines/pageindex/tools.py:PageIndexSDKTool].
- `PageIndexSDKTool.__init__(self, sdk_tool: Any, *, provider: str, kb_name: str, doc_ids: dict[str, str]) -> None` — [deeptutor/services/rag/pipelines/pageindex/tools.py:PageIndexSDKTool.__init__].
- `async PageIndexSDKTool.execute(self, **kwargs: Any) -> ToolResult` — [deeptutor/services/rag/pipelines/pageindex/tools.py:PageIndexSDKTool.execute].
- `PageIndexSDKToolBundle` — [deeptutor/services/rag/pipelines/pageindex/tools.py:PageIndexSDKToolBundle].
- `PageIndexToolContext` — [deeptutor/services/rag/pipelines/pageindex/tools.py:PageIndexToolContext].
- `async build_sdk_tool_bundle(kb_name: str, kb_base_dir: str, *, provider: str) -> PageIndexSDKToolBundle` — [deeptutor/services/rag/pipelines/pageindex/tools.py:build_sdk_tool_bundle]. Build one KB's read-only SDK tools without exposing their transport.
- `async build_pageindex_tool_context(kb_name: str | None, *, base_registry: ToolLookup) -> PageIndexToolContext | None` — [deeptutor/services/rag/pipelines/pageindex/tools.py:build_pageindex_tool_context]. Resolve one PageIndex KB into tools for an existing workflow loop.
- `WeKnoraAPIError` (RuntimeError) — [deeptutor/services/rag/pipelines/weknora/client.py:WeKnoraAPIError]. Raised when WeKnora returns an error or unexpected payload.
- `WeKnoraClient` — [deeptutor/services/rag/pipelines/weknora/client.py:WeKnoraClient].
- `WeKnoraClient.__init__(self, config: WeKnoraConfig, *, timeout: float=60.0, transport: Optional[httpx.AsyncBaseTransport]=None) -> None` — [deeptutor/services/rag/pipelines/weknora/client.py:WeKnoraClient.__init__].
- `async WeKnoraClient.search(self, query: str) -> list[dict[str, Any]]` — [deeptutor/services/rag/pipelines/weknora/client.py:WeKnoraClient.search].
- `WeKnoraProbe` — [deeptutor/services/rag/pipelines/weknora/probe.py:WeKnoraProbe].
- `async probe_weknora(server_url: str, api_key: str, knowledge_base_id: str, *, client_factory=None) -> WeKnoraProbe` — [deeptutor/services/rag/pipelines/weknora/probe.py:probe_weknora].


### Data shapes

- [deeptutor/services/rag/query_rewrite.py:RewriteOutcome]: `original: str`; `rewritten: str`; `strategy: str`; `latency_ms: float = 0.0`; `error: str = ''`.
- [deeptutor/services/rag/source_visuals.py:VisualEvidence]: `content: str`; `sources: list[dict[str, Any]] = field(default_factory=list)`; `images: list[tuple[dict[str, Any], bytes]] = field(default_factory=list)`; `error: str = ''`; `private_content: str = ''`.
- [deeptutor/services/rag/eval/diff.py:_Normalized]: `k: int`; `keys: tuple[str, ...]`; `metrics: dict[str, float]`; `cases: dict[str, dict[str, Any]]`.
- [deeptutor/services/rag/eval/diff.py:MetricDelta]: `key: str`; `baseline: float`; `candidate: float`.
- [deeptutor/services/rag/eval/diff.py:CaseDelta]: `query: str`; `baseline_failed: bool`; `candidate_failed: bool`; `metrics: dict[str, MetricDelta] = field(default_factory=dict)`.
- [deeptutor/services/rag/eval/diff.py:EvalDiff]: `baseline_label: str`; `candidate_label: str`; `k: int`; `metrics: dict[str, MetricDelta] = field(default_factory=dict)`; `cases: dict[str, CaseDelta] = field(default_factory=dict)`; `added_cases: tuple[str, ...] = ()`; `removed_cases: tuple[str, ...] = ()`.
- [deeptutor/services/rag/eval/matching.py:MatchPolicy]: `min_ratio: float = DEFAULT_MIN_RATIO`; `min_tokens: int = DEFAULT_MIN_TOKENS`.
- [deeptutor/services/rag/eval/matching.py:MatchResult]: `indices: tuple[int, ...] = ()`; `ratio: float = 0.0`.
- [deeptutor/services/rag/eval/matching.py:GoldPassage]: `index: int`; `text: str`; `normalized: str`; `tokens: Counter[str]`; `token_count: int`.
- [deeptutor/services/rag/eval/metrics.py:QueryMetrics]: `query_id: str`; `k: int`; `retrieved: int`; `relevant_retrieved: int`; `gold_count: int`; `recall: float`; `precision: float`; `ndcg: float`; `mrr: float`; `hit: float`; `average_precision: float`.
- [deeptutor/services/rag/eval/report.py:EvalReport]: `dataset_name: str`; `kb_name: str`; `provider: str`; `k: int`; `mode: str | None`; `policy: MatchPolicy`; `evaluations: tuple[QueryEvaluation, ...]`; `duration_seconds: float = 0.0`.
- [deeptutor/services/rag/eval/runner.py:QueryEvaluation]: `case_id: str`; `query: str`; `k: int`; `gold_count: int`; `hits: tuple[frozenset[int], ...]`; `metrics: QueryMetrics`; `source_mode: str = SOURCE_MODE_CITATIONS`; `provider: str = ''`; `error: str = ''`; `sources: tuple[dict[str, Any], ...] = ()`; `query_rewrite: dict[str, Any] | None = None`.
- [deeptutor/services/rag/pipelines/ima/inventory.py:ImaInventory]: `documents: tuple[str, ...] = ()`; `complete: bool = True`.
- [deeptutor/services/rag/pipelines/ima/media.py:ImaMediaContent]: `text: str = ''`; `data: bytes = b''`; `filename: str = ''`.
- [deeptutor/services/rag/pipelines/ima/models.py:ImaDocument]: `media_id: str`; `title: str`; `parent_folder_id: str = ''`; `highlight: str = ''`.
- [deeptutor/services/rag/pipelines/ima/models.py:ImaFolder]: `folder_id: str`; `name: str`; `file_number: int = 0`; `folder_number: int = 0`; `parent_folder_id: str = ''`.
- [deeptutor/services/rag/pipelines/ima/models.py:ImaKnowledgePage]: `documents: tuple[ImaDocument, ...] = ()`; `folders: tuple[ImaFolder, ...] = ()`; `path: tuple[str, ...] = ()`; `next_cursor: str = ''`; `is_end: bool = False`; `unverified_documents: int = 0`.
- [deeptutor/services/rag/pipelines/ima/models.py:ImaKnowledgeBase]: `id: str`; `name: str`; `description: str | None = None`.
- [deeptutor/services/rag/pipelines/ima/models.py:ImaNote]: `note_id: str`; `title: str`; `summary: str = ''`; `folder_name: str = ''`; `created_at: int = 0`; `updated_at: int = 0`.
- [deeptutor/services/rag/pipelines/ima/models.py:ImaNotebook]: `folder_id: str`; `name: str`; `note_number: int = 0`.
- [deeptutor/services/rag/pipelines/ima/models.py:ImaImportedUrl]: `url: str`; `ok: bool`; `media_id: str = ''`; `code: int = 0`.
- [deeptutor/services/rag/pipelines/ima/models.py:ImaPageCursor]: `next_cursor: str = ''`; `is_end: bool = False`.
- [deeptutor/services/rag/pipelines/ima/probe.py:ImaProbe]: `knowledge_base_id: str`; `ok: bool = False`; `credentials_ok: bool = False`; `knowledge_base_name: Optional[str] = None`; `description: Optional[str] = None`; `error: Optional[str] = None`.
- [deeptutor/services/rag/pipelines/kiwix/client.py:KiwixHit]: `title: str`; `article_path: str`; `snippet: str`.
- [deeptutor/services/rag/pipelines/kiwix/client.py:KiwixArchive]: `zim_name: str`; `title: str`.
- [deeptutor/services/rag/pipelines/lightrag_server/probe.py:ServerProbe]: `base_url: str`; `ok: bool = False`; `reachable: bool = False`; `auth_required: bool = False`; `auth_ok: bool = False`; `core_version: Optional[str] = None`; `api_version: Optional[str] = None`; `error: Optional[str] = None`.
- [deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py:Exercise]: `chapter: int`; `number: int`; `kind: str`; `ordinal: int`; `parts: list[str] = field(default_factory=list)`; `pages: set[int] = field(default_factory=set)`; `images: bool = False`.
- [deeptutor/services/rag/pipelines/pageindex/reasoning.py:PageIndexReadingResult]: `text: str`; `sources: list[dict[str, Any]]`; `tool_context: PageIndexToolContext`.
- [deeptutor/services/rag/pipelines/pageindex/tools.py:PageIndexSDKToolBundle]: `provider: str`; `tools: tuple[PageIndexSDKTool, ...]`; `instructions: str`; `documents: dict[str, str]`.
- [deeptutor/services/rag/pipelines/pageindex/tools.py:PageIndexToolContext]: `provider: str`; `registry: ToolLookup`; `tools: tuple[BaseTool, ...]`; `instructions: str`; `documents: dict[str, str]`.
- [deeptutor/services/rag/pipelines/weknora/probe.py:WeKnoraProbe]: `base_url: str`; `knowledge_base_id: str`; `ok: bool = False`; `reachable: bool = False`; `credentials_ok: bool = False`; `knowledge_base_found: bool = False`; `knowledge_base_name: Optional[str] = None`; `error: Optional[str] = None`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.core.context`, `deeptutor.core.tool_protocol`, `deeptutor.core.trace`, `deeptutor.multi_user.knowledge_access`, `deeptutor.runtime.agentic`, `deeptutor.runtime.agentic.labeled_step`, `deeptutor.runtime.registry.scoped_registry`, `deeptutor.runtime.registry.tool_registry`, `deeptutor.runtime.stream_bus`, `deeptutor.services.config`, `deeptutor.services.embedding.config`, `deeptutor.services.file_io`, `deeptutor.services.llm`, `deeptutor.services.mcp.network`, `deeptutor.services.parsing.cache`, `deeptutor.services.parsing.types`, `deeptutor.services.provider_registry`, `deeptutor.services.workspace.context`, `deeptutor.tools.rag_tool`, `deeptutor.utils.document_extractor`.
- Observed consumers (static absolute imports): `deeptutor_cli/kb.py`, `deeptutor/co_writer/edit_agent.py`, `deeptutor/knowledge/add_documents.py`, `deeptutor/knowledge/indexing_run.py`, `deeptutor/knowledge/initializer.py`, `deeptutor/knowledge/manager.py`, `deeptutor/knowledge/manifest.py`, `deeptutor/knowledge/progress_tracker.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/service.py`, `deeptutor/learning/visual_practice.py`, `deeptutor/reading/captions.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/doctor.py`, `deeptutor/tools/rag_tool.py`, `deeptutor/utils/document_extractor.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/knowledge.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/subagents.py`, `deeptutor/book/agents/source_explorer.py`, `deeptutor/book/blocks/_rag_helpers.py`, `deeptutor/capabilities/ima/binding.py`, `deeptutor/capabilities/ima/tools.py`, `deeptutor/capabilities/reading/figure_view.py`, `deeptutor/services/config/knowledge_base_config.py`, `deeptutor/services/config/readiness.py`, `deeptutor/services/github_source/sync.py`, `deeptutor/services/rag/embedding_signature.py`, `deeptutor/services/rag/index_probe.py`, `deeptutor/services/rag/linked_kb.py`, `deeptutor/services/rag/provider_binding.py`, `deeptutor/services/rag/service.py`, `deeptutor/services/rag/source_pages.py`, `deeptutor/services/rag/visual_assets.py`, `deeptutor/services/web_source/sync.py`, `deeptutor/services/workspace/kb_move.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/services/rag/pipelines/graphrag/ingestion.py`, `deeptutor/services/rag/pipelines/graphrag/pipeline.py`, `deeptutor/services/rag/pipelines/graphrag/storage.py`, `deeptutor/services/rag/pipelines/ima/pipeline.py`, `deeptutor/services/rag/pipelines/kiwix/pipeline.py`, `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py`, `deeptutor/services/rag/pipelines/lightrag/pipeline.py`, `deeptutor/services/rag/pipelines/lightrag/storage.py`, `deeptutor/services/rag/pipelines/lightrag_server/pipeline.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/llamaindex/pipeline.py`, `deeptutor/services/rag/pipelines/llamaindex/storage.py`, `deeptutor/services/rag/pipelines/pageindex/__init__.py`, `deeptutor/services/rag/pipelines/pageindex/pipeline.py`, `deeptutor/services/rag/pipelines/weknora/pipeline.py`.

## Invariants

- Query rewrite is optional/fail-open and provenance is attached only when it ran [deeptutor/services/rag/query_rewrite.py:maybe_rewrite].
- Corpus filters apply before retrieval, including BM25; late filtering alone would lose scoped recall [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:retrieve_scoped_nodes].
- Missing BM25 support changes the effective profile; reranking is optional and bounded [deeptutor/services/rag/pipelines/llamaindex/retrievers.py:effective_retrieval_profile], [deeptutor/services/rag/pipelines/llamaindex/rerank.py:rerank_nodes].
- Numbered-exercise lookup avoids mistaking formulas/figures/sections/arithmetic for exercises and uses ready parsed evidence [deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py:requested_exercises], [deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py:lookup_exercises].
- IMA title-only/unverified matches are not citable source passages; hydration preserves other successful matches and logs error types rather than signed URLs [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline.search], [deeptutor/services/rag/pipelines/ima/pipeline.py:ImaPipeline._hydrate].
- Evaluation scores retrieval against declared gold passages, with rank-aware metrics; it is not proof of answer correctness [deeptutor/services/rag/eval/runner.py:evaluate_dataset].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not source_path or relative.is_absolute() or '..' in relative.parts` | `ValueError` — Select an exact relative source path from kb_files. | [deeptutor/services/rag/source_visuals.py:source_file] |
| `if any((p.is_symlink() for p in chain))` | `ValueError` — Source path uses a symbolic link. | [deeptutor/services/rag/source_visuals.py:source_file] |
| `if root.is_symlink()` | `OSError` — Visual coverage directory is unsafe | [deeptutor/services/rag/visual_coverage.py:record_coverage] |
| `if report_dir.is_symlink()` | `OSError` — Visual coverage directory is unsafe | [deeptutor/services/rag/visual_coverage.py:record_coverage] |
| `if not text` | `ValueError` — query must be a non-empty string | [deeptutor/services/rag/eval/dataset.py:EvalCase._require_query] |
| `if not passages or any((not passage for passage in passages))` | `ValueError` — gold must hold at least one non-empty passage | [deeptutor/services/rag/eval/dataset.py:EvalCase._require_gold] |
| `if base.k != cand.k` | `ValueError` | [deeptutor/services/rag/eval/diff.py:diff_reports] |
| `if not 0.0 < float(self.min_ratio) <= 1.0` | `ValueError` — min_ratio must be in (0, 1] | [deeptutor/services/rag/eval/matching.py:MatchPolicy.__post_init__] |
| `if int(self.min_tokens) < 1` | `ValueError` — min_tokens must be >= 1 | [deeptutor/services/rag/eval/matching.py:MatchPolicy.__post_init__] |
| `if value < 1` | `ValueError` — k must be >= 1 | [deeptutor/services/rag/eval/metrics.py:_require_k] |
| `if not self.kb_name` | `ValueError` — kb_name must be a non-empty string | [deeptutor/services/rag/eval/runner.py:RetrievalEvaluator.__init__] |
| `if self.k < 1` | `ValueError` — k must be >= 1 | [deeptutor/services/rag/eval/runner.py:RetrievalEvaluator.__init__] |
| `if not isinstance(getattr(response, 'formatted_response', None), response_model)` | `GraphRagStructuredOutputError` — GraphRAG structured response validation failed. | [deeptutor/services/rag/pipelines/graphrag/engine.py:_validate_probe_completion] |
| `except Exception; if classified is not None` | `classified` | [deeptutor/services/rag/pipelines/graphrag/engine.py:_probe_embedding_model_impl] |
| `if not cleaned` | `ValueError` — At least one URL is required. | [deeptutor/services/rag/pipelines/ima/client.py:ImaClient.import_urls] |
| `if len(cleaned) > MAX_IMPORT_URLS` | `ValueError` | [deeptutor/services/rag/pipelines/ima/client.py:ImaClient.import_urls] |
| `if not isinstance(payload, dict)` | `ImaAPIError` | [deeptutor/services/rag/pipelines/ima/envelope.py:unwrap] |
| `if code in _CREDENTIAL_CODES` | `ImaAuthError` | [deeptutor/services/rag/pipelines/ima/envelope.py:unwrap] |

## Side Effects

Network requests to external source/query endpoints and optional LLM rewrite/engine reasoning; scoped embedding requests, model/reranker caches and worker/native client lifecycle. Reads parsed/index/source evidence and writes evaluation reports when requested. IMA notes/collection APIs can mutate the external library only through their explicit authoring methods; ordinary pipeline search remains retrieval.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/rag`. This command was not run for this documentation task.
