# services/llm-streaming-usage

## Overview

Streaming preserves text/reasoning boundaries while transport-level accounting measures every provider attempt before coalescing. Usage normalization, a durable call ledger, request-prefix diagnostics, image description caches and local traffic limits have distinct responsibilities.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/llm/image_caption_batch.py` | ID-checked image-description batches with bounded, selective splitting. |
| `deeptutor/services/llm/image_caption_cache.py` | Best-effort, workspace-scoped caching for image descriptions. |
| `deeptutor/services/llm/image_description.py` | Model selection shared by the existing document image-description passes. |
| `deeptutor/services/llm/image_replay.py` | Deduplicate immutable user images in a request-only projection. |
| `deeptutor/services/llm/metrics.py` | Task-local turn accounting at the LLM transport boundaries. |
| `deeptutor/services/llm/multimodal.py` | Multimodal Message Utilities ============================= |
| `deeptutor/services/llm/request_cache.py` | Content-free diagnostics for consecutive agent-loop request prefixes. |
| `deeptutor/services/llm/structured_retry.py` | One retry for a structured call a reasoning model failed to answer. |
| `deeptutor/services/llm/telemetry.py` | LLM Telemetry ============= |
| `deeptutor/services/llm/traffic_control.py` | Traffic control primitives for LLM providers. |
| `deeptutor/services/llm/types.py` | Shared LLM response data models. |
| `deeptutor/services/llm/usage_estimation.py` | Coarse fallback accounting when a provider omits usage. |
| `deeptutor/services/llm/usage_frame.py` | Coercion for provider ``usage`` payloads. |
| `deeptutor/services/llm/usage_ledger.py` | Durable per-account LLM accounting, independent of conversations and UI entry points. |

## Interface

Factory.stream wraps reasoning deltas with think markers, delivers the first text chunk immediately and coalesces later chunks (64 characters / 40 ms defaults); cancellation closes the producer task. StreamOutcome records finish_reason/usage and identifies output-cap truncation. TurnUsage is task-local; CallMeasurement records per-attempt timing/tokens and measure_provider_call prevents double measurement through measurement_active. usage_frame accepts dict/Pydantic/object shapes. TrafficController is an async concurrency/rate lease. Image-caption caches are workspace-scoped; request_cache stores content-free request fingerprints rather than model answers.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `ImageCaptionBatcher` — [deeptutor/services/llm/image_caption_batch.py:ImageCaptionBatcher]. One ingestion job's batch client; share across its concurrency gate.
- `ImageCaptionBatcher.__init__(self, client: Any, *, prompt: str, system_prompt: str)` — [deeptutor/services/llm/image_caption_batch.py:ImageCaptionBatcher.__init__].
- `async complete_image_caption(client: Any, prompt: str, *, system_prompt: str, image_data: str, image_mime_type: str, image_filename: str, force: bool=False) -> str` — [deeptutor/services/llm/image_caption_cache.py:complete_image_caption]. Reuse a matching caption, or call the client and cache successful text.
- `async complete_image_caption_batch(client: Any, images: list[dict[str, str]], *, prompt: str, system_prompt: str, generate: Callable[[], Awaitable[list[str | None]]]) -> list[str | None]` — [deeptutor/services/llm/image_caption_cache.py:complete_image_caption_batch]. Cache complete successful groups using their exact request identity.
- `resolve_image_description_config(selection: dict[str, str]) -> LLMConfig` — [deeptutor/services/llm/image_description.py:resolve_image_description_config]. Validate an explicit selection without installing a global override.
- `get_image_description_client() -> LLMClient` — [deeptutor/services/llm/image_description.py:get_image_description_client].
- `deduplicate_user_images(messages: list[dict[str, Any]]) -> list[dict[str, Any]]` — [deeptutor/services/llm/image_replay.py:deduplicate_user_images]. Project repeated inline user images to stable references in this request.
- `TurnUsage` — [deeptutor/services/llm/metrics.py:TurnUsage].
- `TurnUsage.__init__(self, *, session_id: str='', turn_id: str='', source: str='') -> None` — [deeptutor/services/llm/metrics.py:TurnUsage.__init__].
- `CallMeasurement` — [deeptutor/services/llm/metrics.py:CallMeasurement].
- `CallMeasurement.__init__(self, *, model: str='', provider: str='', messages: Any=None)` — [deeptutor/services/llm/metrics.py:CallMeasurement.__init__].
- `async measure_provider_call(call: Any, *, provider: str='', **kwargs: Any) -> Any` — [deeptutor/services/llm/metrics.py:measure_provider_call]. Measure each provider attempt, before callbacks are buffered by the factory.
- `MeasuredStream` — [deeptutor/services/llm/metrics.py:MeasuredStream].
- `MeasuredStream.__init__(self, stream: Any, meter: CallMeasurement)` — [deeptutor/services/llm/metrics.py:MeasuredStream.__init__].
- `async MeasuredStream.close(self) -> None` — [deeptutor/services/llm/metrics.py:MeasuredStream.close].
- `async MeasuredStream.aclose(self) -> None` — [deeptutor/services/llm/metrics.py:MeasuredStream.aclose].
- `instrument_client(client: Any, *, model: str='', provider: str='') -> Any` — [deeptutor/services/llm/metrics.py:instrument_client].
- `MultimodalResult` — [deeptutor/services/llm/multimodal.py:MultimodalResult]. Result of Stage-1 multimodal message preparation.
- `prepare_multimodal_messages(messages: list[dict[str, Any]], attachments: list[Any] | None, binding: str='openai', model: str | None=None) -> MultimodalResult` — [deeptutor/services/llm/multimodal.py:prepare_multimodal_messages]. Inject image attachments into the last user message (Stage 1).
- `has_image_parts(messages: list[dict[str, Any]]) -> bool` — [deeptutor/services/llm/multimodal.py:has_image_parts]. Return True when any message content contains image blocks.
- `strip_image_parts(messages: list[dict[str, Any]]) -> list[dict[str, Any]]` — [deeptutor/services/llm/multimodal.py:strip_image_parts]. Return a **new** message list with image blocks replaced by text placeholders. Use when the caller must preserve the original (e.g. to attempt a text-only retry while keeping the image payload for a possible second provider).
- `strip_image_parts_inplace(messages: list[dict[str, Any]]) -> bool` — [deeptutor/services/llm/multimodal.py:strip_image_parts_inplace]. Replace image blocks with text placeholders **in place**; return True if any were replaced.
- `should_degrade_to_text(binding: str | None, model: str | None, messages: list[dict[str, Any]]) -> bool` — [deeptutor/services/llm/multimodal.py:should_degrade_to_text]. Stage-2 fallback decision.
- `fingerprint_request(messages: list[dict[str, Any]], tools: Any, route: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/llm/request_cache.py:fingerprint_request].
- `compare_requests(previous: Any, current: dict[str, Any]) -> dict[str, Any]` — [deeptutor/services/llm/request_cache.py:compare_requests]. Report a conservative common prefix made of whole unchanged messages.
- `json_payload_is_usable(payload: Any, expected_key: str | None) -> bool` — [deeptutor/services/llm/structured_retry.py:json_payload_is_usable]. Whether a parsed payload is worth keeping without a retry.
- `async payload_with_reasoning_retry(run: Callable[[str | None], Awaitable[str]], *, is_usable: Callable[[Any], bool], logger_instance: Any=None) -> Any` — [deeptutor/services/llm/structured_retry.py:payload_with_reasoning_retry]. Run ``run`` for a parsed payload, retrying once at low reasoning effort.
- `async json_with_reasoning_retry(run: Callable[[str | None], Awaitable[str]], *, expected_key: str | None=None, logger_instance: Any=None) -> dict[str, Any]` — [deeptutor/services/llm/structured_retry.py:json_with_reasoning_retry]. The object-shaped case of :func:`payload_with_reasoning_retry`.
- `track_llm_call(provider_name: str) -> Callable[[Callable[..., Awaitable[T]]], Callable[..., Awaitable[T]]]` — [deeptutor/services/llm/telemetry.py:track_llm_call]. Decorator to track LLM calls for telemetry.
- `TrafficController` — [deeptutor/services/llm/traffic_control.py:TrafficController]. Controls concurrency and rate limits for LLM providers.
- `TrafficController.__init__(self, provider_name: str, max_concurrency: int=20, requests_per_minute: int=600, acquisition_timeout: float=30.0) -> None` — [deeptutor/services/llm/traffic_control.py:TrafficController.__init__]. Args: provider_name: Label for logging. max_concurrency: Max simultaneous in-flight requests (bulkheads). requests_per_minute: Max RPM allowed before local throttling. acquisition_timeout: Max seconds to wait for a slot before failing.
- `finish_was_truncated(reason: str | None) -> bool` — [deeptutor/services/llm/types.py:finish_was_truncated]. Return whether a provider ended generation because output hit a cap.
- `StreamOutcome` — [deeptutor/services/llm/types.py:StreamOutcome]. How a streamed call ended, for callers that only see text chunks.
- `TutorResponse` (BaseModel) — [deeptutor/services/llm/types.py:TutorResponse]. LLM completion response container.
- `TutorStreamChunk` (BaseModel) — [deeptutor/services/llm/types.py:TutorStreamChunk]. Chunk emitted during streamed LLM responses.
- `estimate_prompt_tokens(messages: Any) -> int` — [deeptutor/services/llm/usage_estimation.py:estimate_prompt_tokens]. Estimate without serializing image bytes/URLs or mutating the request.
- `usage_mapping(payload: Any, *, keys: Sequence[str]=CANONICAL_KEYS) -> dict[str, Any]` — [deeptutor/services/llm/usage_frame.py:usage_mapping]. Return *payload* as a plain mapping, or ``{}`` when it carries nothing.
- `token_counts(payload: Any, *, prompt: str='prompt_tokens', completion: str='completion_tokens', total: str='total_tokens') -> dict[str, int]` — [deeptutor/services/llm/usage_frame.py:token_counts]. Canonical ``{prompt,completion,total}_tokens`` triple from any usage shape.
- `usage_breakdown(payload: Any, *, prompt: str='prompt_tokens', completion: str='completion_tokens', total: str='total_tokens') -> dict[str, int]` — [deeptutor/services/llm/usage_frame.py:usage_breakdown]. Return canonical token counts plus an optional reasoning-token count.
- `ledger_path() -> Path` — [deeptutor/services/llm/usage_ledger.py:ledger_path].
- `record_call(path: Path, call: dict[str, Any], *, started_at: float, session_id: str='', turn_id: str='', source: str='') -> None` — [deeptutor/services/llm/usage_ledger.py:record_call].
- `usage_records(start_at: float, end_at: float, *, path: Path | None=None) -> list[dict[str, Any]]` — [deeptutor/services/llm/usage_ledger.py:usage_records].
- `merge_records(history: list[dict[str, Any]], ledger: list[dict[str, Any]], *, persisted_ids: set[str] | None=None) -> list[dict[str, Any]]` — [deeptutor/services/llm/usage_ledger.py:merge_records]. Call IDs prevent ledger/snapshot overlap; keep history-only calls on partial writes.
- `combined_usage_records(history: list[dict[str, Any]], start_at: float, end_at: float) -> list[dict[str, Any]]` — [deeptutor/services/llm/usage_ledger.py:combined_usage_records].


### Data shapes

- [deeptutor/services/llm/multimodal.py:MultimodalResult]: `messages: list[dict[str, Any]]`; `url_images_dropped: int = 0`.
- [deeptutor/services/llm/types.py:StreamOutcome]: `finish_reason: str = ''`; `usage: dict[str, int] = field(default_factory=dict)`.


### Durable ledger ownership

The account ledger is owner PathService user-root/usage.sqlite3 and survives conversation deletion. It stores an allowlist of identifiers/timestamps/numeric measurements, excluding prompt/response/credential/endpoint text. SQLite WAL plus call_id primary key/INSERT OR IGNORE makes duplicate recording idempotent. merge_records removes call-id overlaps between history snapshots and the ledger while retaining history-only calls after partial writes. combined_usage_records checks persisted ids beyond the requested time slice so a request crossing a calendar boundary is not counted from both sources [deeptutor/services/llm/usage_ledger.py:ledger_path], [deeptutor/services/llm/usage_ledger.py:record_call], [deeptutor/services/llm/usage_ledger.py:merge_records], [deeptutor/services/llm/usage_ledger.py:combined_usage_records].

## Depends on / used by

- Direct internal import boundaries: `deeptutor.multi_user.paths`, `deeptutor.services.config.runtime_settings`, `deeptutor.services.file_io`, `deeptutor.services.model_selection.llm`, `deeptutor.services.model_selection.runtime`, `deeptutor.services.path_service`, `deeptutor.services.session.context_builder`, `deeptutor.services.storage`, `deeptutor.utils.json_parser`, `deeptutor.utils.secret_files`.
- Observed consumers (static absolute imports): `deeptutor_cli/init_cmd.py`, `deeptutor_cli/init_wizard.py`, `deeptutor_cli/provider_cmd.py`, `deeptutor/agents/base_agent.py`, `deeptutor/api/main.py`, `deeptutor/book/engine.py`, `deeptutor/co_writer/edit_agent.py`, `deeptutor/learning/lesson_evidence.py`, `deeptutor/learning/semantic_assessment.py`, `deeptutor/learning/topic_generation.py`, `deeptutor/learning/topic_naming.py`, `deeptutor/reading/captions.py`, `deeptutor/reading/quiz.py`, `deeptutor/reading/study_guidance.py`, `deeptutor/reading/translation.py`, `deeptutor/reading/vocabulary.py`, `deeptutor/runtime/orchestrator.py`, `deeptutor/services/chat_hints.py`, `deeptutor/services/doctor.py`, `deeptutor/services/mastery_hints.py`, `deeptutor/services/reading_hints.py`, `deeptutor/services/suggestions.py`, `deeptutor/tools/brainstorm.py`, `deeptutor/tools/reason.py`, `deeptutor/video_learning/marks.py`, `deeptutor/agents/_shared/capability_result.py`, `deeptutor/agents/loop/agent_loop.py`, `deeptutor/agents/loop/context_budget.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/math_animator/capability.py`, `deeptutor/agents/math_animator/utils.py`, `deeptutor/agents/notebook/analysis_agent.py`, `deeptutor/agents/notebook/summarize_agent.py`, `deeptutor/agents/question/capability.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/agents/research/pipeline.py`, `deeptutor/agents/visualize/capability.py`, `deeptutor/api/routers/co_writer.py`, `deeptutor/api/routers/mastery_path.py`, `deeptutor/api/routers/notebook.py`, `deeptutor/api/routers/question.py`, `deeptutor/api/routers/quiz_judge.py`, `deeptutor/api/routers/reading_extensions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/system.py`, `deeptutor/book/agents/ideation_agent.py`, `deeptutor/book/agents/source_explorer.py`, `deeptutor/book/agents/spine_synthesizer.py`, `deeptutor/book/blocks/_llm_writer.py`, `deeptutor/book/blocks/animation.py`, `deeptutor/book/blocks/figure.py`, `deeptutor/book/blocks/interactive.py`, `deeptutor/capabilities/audio_overview/pipeline.py`, `deeptutor/capabilities/explore_context/explorer.py`, `deeptutor/capabilities/mastery/memory.py`, `deeptutor/capabilities/mastery/tools.py`, `deeptutor/capabilities/reading/figure_view.py`, `deeptutor/runtime/agentic/client.py`, `deeptutor/runtime/agentic/labeled_step.py`, `deeptutor/runtime/agentic/usage.py`, `deeptutor/services/config/context_window_detection.py`, `deeptutor/services/config/provider_runtime.py`, `deeptutor/services/config/settings_spec.py`, `deeptutor/services/config/test_runner.py`, `deeptutor/services/llm/openai_http_client.py`, `deeptutor/services/llm/provider_factory.py`, `deeptutor/services/model_selection/reasoning.py`, `deeptutor/services/model_selection/runtime.py`, `deeptutor/services/model_selection/tasks.py`, `deeptutor/services/notebook/service.py`, `deeptutor/services/partners/model_runtime.py`, `deeptutor/services/rag/preflight.py`, `deeptutor/services/rag/query_rewrite.py`, `deeptutor/services/rag/smart_retriever.py`, `deeptutor/services/search/consolidation.py`, `deeptutor/services/session/_turn_runtime_shared.py`, `deeptutor/services/session/context_builder.py`, `deeptutor/services/settings/provider_probe.py`, `deeptutor/tools/builtin/__init__.py`, `deeptutor/tools/question/exam_mimic.py`, `deeptutor/tools/question/question_extractor.py`, `deeptutor/agents/math_animator/agents/code_generator_agent.py`, `deeptutor/agents/math_animator/agents/concept_analysis_agent.py`, `deeptutor/agents/math_animator/agents/concept_design_agent.py`, `deeptutor/agents/math_animator/agents/summary_agent.py`, `deeptutor/agents/math_animator/agents/visual_review_agent.py`, `deeptutor/services/embedding/adapters/cohere.py`, `deeptutor/services/embedding/adapters/gemini.py`, `deeptutor/services/embedding/adapters/jina.py`, `deeptutor/services/embedding/adapters/ollama.py`, `deeptutor/services/embedding/adapters/openai_compatible.py`, `deeptutor/services/embedding/adapters/openai_sdk.py`, `deeptutor/services/llm/provider_core/anthropic_provider.py`, `deeptutor/services/llm/provider_core/azure_openai_provider.py`, `deeptutor/services/llm/provider_core/base.py`, `deeptutor/services/llm/provider_core/codebuddy_http_provider.py`, `deeptutor/services/llm/provider_core/codebuddy_models.py`, `deeptutor/services/llm/provider_core/codebuddy_provider.py`, `deeptutor/services/llm/provider_core/github_copilot_provider.py`, `deeptutor/services/llm/provider_core/openai_codex_provider.py`, `deeptutor/services/llm/provider_core/openai_compat_provider.py`, `deeptutor/services/search/providers/doubao.py`, `deeptutor/services/search/providers/perplexity.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/services/session/turns/lifecycle.py`, `deeptutor/services/session/turns/title_service.py`, `deeptutor/services/llm/provider_core/openai_responses/parsing.py`, `deeptutor/services/memory/consolidator/modes/_runtime.py`, `deeptutor/services/rag/pipelines/graphrag/provider.py`, `deeptutor/services/rag/pipelines/lightrag/config.py`, `deeptutor/services/rag/pipelines/lightrag/indexing_policy.py`, `deeptutor/services/rag/pipelines/lightrag/roles.py`, `deeptutor/services/rag/pipelines/llamaindex/document_loader.py`, `deeptutor/services/rag/pipelines/pageindex/reasoning.py`.

## Invariants

- Stream control tokens flush independently and buffered text flushes before terminal/error delivery [deeptutor/services/llm/factory.py:stream].
- Truncated reasons are length/max_tokens/max_output_tokens; complete text alone does not prove a structured response finished [deeptutor/services/llm/types.py:finish_was_truncated].
- Measurements count each provider attempt; reported usage wins over estimates. Estimates omit image bytes/URLs and do not report exact token throughput [deeptutor/services/llm/metrics.py:CallMeasurement], [deeptutor/services/llm/usage_estimation.py:estimate_prompt_tokens].
- Native Anthropic input counts add cache reads/writes to canonical prompt tokens; cache counts are clamped to prompt tokens [deeptutor/services/llm/usage_frame.py:usage_breakdown].
- TrafficController requires positive RPM, acquires a semaphore before a token, and releases after use [deeptutor/services/llm/traffic_control.py:TrafficController].
- Caption cache identity includes exact request/model/image identity; force bypasses reuse and only successful text/groups are reused [deeptutor/services/llm/image_caption_cache.py:complete_image_caption], [deeptutor/services/llm/image_caption_cache.py:complete_image_caption_batch].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not isinstance(rows, list)` | `ValueError` — missing captions array | [deeptutor/services/llm/image_caption_batch.py:_decode] |
| `if not isinstance(row, dict)` | `ValueError` — invalid entry | [deeptutor/services/llm/image_caption_batch.py:_decode] |
| `if not supports_vision(config.binding, config.model)` | `ValueError` — The image description model must support image input. | [deeptutor/services/llm/image_description.py:resolve_image_description_config] |
| `if requests_per_minute <= 0` | `ValueError` — requests_per_minute must be > 0 | [deeptutor/services/llm/traffic_control.py:TrafficController.__init__] |

Traffic-controller availability is not a universal rate-limit guarantee: static call-site search found its class and optional LLMConfig field, but no construction/acquisition in the inspected backend/CLI sources. Factory/provider calls above do not automatically enter this primitive [deeptutor/services/llm/config.py:LLMConfig], [deeptutor/services/llm/traffic_control.py:TrafficController].

## Side Effects

Writes per-call usage records and workspace caption caches, manages task-local collectors, SDK instrumentation wrappers and local locks/token buckets. Cache misses/batch splits make LLM requests. Request-prefix diagnostics hash metadata/content projections; they do not persist raw conversation text. Coalescing changes delivery timing, not authoritative token accounting.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/llm`. This command was not run for this documentation task.
