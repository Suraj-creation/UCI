# Book Engine (`deeptutor/book`)

## Overview

The Book Engine compiles a learner's inputs (free-text intent, chat history, notebook records, question notebook, knowledge bases) into a structured, block-based "living book". It is deliberately **not** a `TurnCapability` and does not run inside `ChatOrchestrator` [deeptutor/book/engine.py:BookEngine]; it is a process-wide orchestrator that sits *parallel* to the chat turn pipeline and is driven directly by the REST/WebSocket router (`deeptutor/api/routers/book.py`), the CLI (`deeptutor_cli/book.py`) and the SDK. It reuses `StreamBus`, `BaseAgent`, the RAG factory, and the visualize / math_animator / question pipelines.

Pipeline (each arrow is a user-confirmation gate except the last):

```
create_book  --IdeationAgent-->  BookProposal           (BookStatus.DRAFT)
confirm_proposal --SourceExplorer + SpineSynthesizer--> Spine (+ExplorationReport, ConceptGraph)
confirm_spine  --> page shells (+ engine-injected deterministic "Overview" chapter), queue worker
compile_page   --SectionArchitect plans Blocks--> BookCompiler runs one BlockGenerator per Block
```

Key data flow: inputs are snapshotted to `BookInputs` (`inputs.json`); `SourceExplorer` does a parallel multi-query sweep over KBs/notebook/chat and persists an `ExplorationReport` (`exploration.json`) so later stages (spine synthesis, section architect, `BlockContext.relevant_chunks`) reuse retrievals instead of re-querying RAG. `SpineSynthesizer` runs a Draft -> Critique -> Revise loop producing chapters + a `ConceptGraph`. `SectionArchitect` picks block sequences (LLM layer with static `_TEMPLATES_V2` fallback keyed on `ContentType`). `BookCompiler` runs each block through the `BlockGeneratorRegistry`, saves the page after every block, retries retryable failures, and streams progress via `BookStream` to a long-lived per-book `StreamBus` (`event_hub`) that outlives the requests that started the work.

Each book owns a `_BookRuntime` (in-memory `asyncio.Queue`, one background worker, an in-flight `page_id -> Task` table, lock, consecutive-failure counter). A circuit breaker (`CONSECUTIVE_PAGE_FAILURE_LIMIT = 2`) pauses the book when pages fail for provider-level reasons (`SYSTEMIC_FAILURE_KINDS = {rate_limit, provider_error, timeout}`) so ungenerated pages are preserved rather than half-generated debris.

Shared/canonical books: `BookLearningOverlay` stores per-reader progress/captures/page-chat outside `workspace/book` so a shared admin book does not leak reader state; `Book.revision` is an optimistic-collaboration token claimed by API mutations.

## Key files

| File | Role |
| --- | --- |
| [deeptutor/book/__init__.py](../../deeptutor/book/__init__.py) | Book Engine |
| [deeptutor/book/agents/__init__.py](../../deeptutor/book/agents/__init__.py) | BookEngine agents: Ideation, SourceExplorer, Spine, PagePlanner. |
| [deeptutor/book/agents/ideation_agent.py](../../deeptutor/book/agents/ideation_agent.py) | IdeationAgent |
| [deeptutor/book/agents/page_planner.py](../../deeptutor/book/agents/page_planner.py) | Section Architect (formerly PagePlanner) |
| [deeptutor/book/agents/source_explorer.py](../../deeptutor/book/agents/source_explorer.py) | SourceExplorer |
| [deeptutor/book/agents/spine_agent.py](../../deeptutor/book/agents/spine_agent.py) | SpineAgent |
| [deeptutor/book/agents/spine_synthesizer.py](../../deeptutor/book/agents/spine_synthesizer.py) | SpineSynthesizer |
| [deeptutor/book/blocks/__init__.py](../../deeptutor/book/blocks/__init__.py) | Block generators – one per ``BlockType``. |
| [deeptutor/book/blocks/_language.py](../../deeptutor/book/blocks/_language.py) | Backward-compatible re-export of shared prompt language helpers. |
| [deeptutor/book/blocks/_llm_writer.py](../../deeptutor/book/blocks/_llm_writer.py) | Shared LLM helper for text-flavoured block generators. |
| [deeptutor/book/blocks/_prompts.py](../../deeptutor/book/blocks/_prompts.py) | Shared prompt loader for non-BaseAgent call sites in ``deeptutor/book``. |
| [deeptutor/book/blocks/_rag_helpers.py](../../deeptutor/book/blocks/_rag_helpers.py) | Optional RAG lookup helper for block generators. |
| [deeptutor/book/blocks/animation.py](../../deeptutor/book/blocks/animation.py) | Animation block – Manim-rendered math animation. |
| [deeptutor/book/blocks/base.py](../../deeptutor/book/blocks/base.py) | BlockGenerator base class |
| [deeptutor/book/blocks/callout.py](../../deeptutor/book/blocks/callout.py) | Callout block – key idea / common pitfall / summary highlight. |
| [deeptutor/book/blocks/code.py](../../deeptutor/book/blocks/code.py) | Code block – generates a runnable code snippet plus brief explanation. |
| [deeptutor/book/blocks/concept_graph.py](../../deeptutor/book/blocks/concept_graph.py) | Concept-graph block — deterministically rendered from the spine's graph. |
| [deeptutor/book/blocks/deep_dive.py](../../deeptutor/book/blocks/deep_dive.py) | Deep-dive block – Phase 3 implementation. |
| [deeptutor/book/blocks/figure.py](../../deeptutor/book/blocks/figure.py) | Figure block – static visual figure (svg / chartjs / mermaid). |
| [deeptutor/book/blocks/flash_cards.py](../../deeptutor/book/blocks/flash_cards.py) | Flash-cards block – LLM-generated study cards. |
| [deeptutor/book/blocks/interactive.py](../../deeptutor/book/blocks/interactive.py) | Interactive block – self-contained interactive HTML widget. |
| [deeptutor/book/blocks/quiz.py](../../deeptutor/book/blocks/quiz.py) | Quiz block – delegates to the existing question generation coordinator. |
| [deeptutor/book/blocks/section.py](../../deeptutor/book/blocks/section.py) | Section block generator |
| [deeptutor/book/blocks/text.py](../../deeptutor/book/blocks/text.py) | Text block generator – Markdown body. |
| [deeptutor/book/blocks/timeline.py](../../deeptutor/book/blocks/timeline.py) | Timeline block – LLM-generated chronological events list. |
| [deeptutor/book/blocks/user_note.py](../../deeptutor/book/blocks/user_note.py) | User note block – passthrough; user-authored content has no LLM step. |
| [deeptutor/book/compiler.py](../../deeptutor/book/compiler.py) | BookCompiler |
| [deeptutor/book/context.py](../../deeptutor/book/context.py) | Utilities for turning selected book pages into chat context. |
| [deeptutor/book/engine.py](../../deeptutor/book/engine.py) | BookEngine |
| [deeptutor/book/errors.py](../../deeptutor/book/errors.py) | Lightweight public exceptions for the Book runtime. |
| [deeptutor/book/estimate.py](../../deeptutor/book/estimate.py) | Generation estimates |
| [deeptutor/book/event_hub.py](../../deeptutor/book/event_hub.py) | Book event hub |
| [deeptutor/book/export.py](../../deeptutor/book/export.py) | Markdown export |
| [deeptutor/book/inputs.py](../../deeptutor/book/inputs.py) | BookInputs Fusion |
| [deeptutor/book/kb_health.py](../../deeptutor/book/kb_health.py) | KB drift detection & log.md health checks for the Book Engine. |
| [deeptutor/book/language.py](../../deeptutor/book/language.py) | Deterministic language selection for book creation. |
| [deeptutor/book/learning_overlay.py](../../deeptutor/book/learning_overlay.py) | Per-reader state for a shared canonical book. |
| [deeptutor/book/models.py](../../deeptutor/book/models.py) | Book Engine data models |
| [deeptutor/book/overview_copy.py](../../deeptutor/book/overview_copy.py) | Reader-facing copy for the engine-injected Overview chapter. |
| [deeptutor/book/progress.py](../../deeptutor/book/progress.py) | Reading progress |
| [deeptutor/book/prompts/en/animation.yaml](../../deeptutor/book/prompts/en/animation.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/callout.yaml](../../deeptutor/book/prompts/en/callout.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/code.yaml](../../deeptutor/book/prompts/en/code.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/deep_dive.yaml](../../deeptutor/book/prompts/en/deep_dive.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/figure.yaml](../../deeptutor/book/prompts/en/figure.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/flash_cards.yaml](../../deeptutor/book/prompts/en/flash_cards.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/ideation_agent.yaml](../../deeptutor/book/prompts/en/ideation_agent.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/interactive.yaml](../../deeptutor/book/prompts/en/interactive.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/page_planner.yaml](../../deeptutor/book/prompts/en/page_planner.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/section.yaml](../../deeptutor/book/prompts/en/section.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/source_explorer.yaml](../../deeptutor/book/prompts/en/source_explorer.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/spine_agent.yaml](../../deeptutor/book/prompts/en/spine_agent.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/spine_synthesizer.yaml](../../deeptutor/book/prompts/en/spine_synthesizer.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/text.yaml](../../deeptutor/book/prompts/en/text.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/en/timeline.yaml](../../deeptutor/book/prompts/en/timeline.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/animation.yaml](../../deeptutor/book/prompts/zh/animation.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/callout.yaml](../../deeptutor/book/prompts/zh/callout.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/code.yaml](../../deeptutor/book/prompts/zh/code.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/deep_dive.yaml](../../deeptutor/book/prompts/zh/deep_dive.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/figure.yaml](../../deeptutor/book/prompts/zh/figure.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/flash_cards.yaml](../../deeptutor/book/prompts/zh/flash_cards.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/ideation_agent.yaml](../../deeptutor/book/prompts/zh/ideation_agent.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/interactive.yaml](../../deeptutor/book/prompts/zh/interactive.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/page_planner.yaml](../../deeptutor/book/prompts/zh/page_planner.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/section.yaml](../../deeptutor/book/prompts/zh/section.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/source_explorer.yaml](../../deeptutor/book/prompts/zh/source_explorer.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/spine_agent.yaml](../../deeptutor/book/prompts/zh/spine_agent.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/spine_synthesizer.yaml](../../deeptutor/book/prompts/zh/spine_synthesizer.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/text.yaml](../../deeptutor/book/prompts/zh/text.yaml) | Localized prompt resource. |
| [deeptutor/book/prompts/zh/timeline.yaml](../../deeptutor/book/prompts/zh/timeline.yaml) | Localized prompt resource. |
| [deeptutor/book/storage.py](../../deeptutor/book/storage.py) | Book Storage |
| [deeptutor/book/streaming.py](../../deeptutor/book/streaming.py) | Book Engine streaming helpers |

## Interface

Package exports (lazy via `__getattr__`) [deeptutor/book/__init__.py:__all__]: `BookEngine`, `get_book_engine`, `BookPausedError`, `Book`, `BookInputs`, `BookProposal`, `BookStatus`, `Spine`, `Chapter`, `Page`, `PageStatus`, `Block`, `BlockType`, `BlockStatus`, `Progress`.

### BookEngine [deeptutor/book/engine.py:BookEngine]
- Discovery/read: `list_books`, `load_book`, `reading_summary(book)`, `load_spine`, `list_pages`, `load_page`, `load_progress`, `delete_book`, `set_page_chat_session`, `generation_overview(book)`, `generation_summary`, `is_worker_live(book_id)`.
- Stage 1: `create_book(user_intent, source_refs, chat_session_id, chat_selections, notebook_refs, knowledge_bases, question_categories, question_entries, language, fallback_language, depth, stream) -> (Book, BookProposal)`.
- Stage 2: `confirm_proposal(book_id, edited_proposal, stream) -> (Book, Spine)`.
- Stage 3: `confirm_spine(book_id, edited_spine, stream, auto_compile=True) -> list[Page]` (injects Overview chapter at order 0; `auto_compile=False` sets `metadata["lazy_compile"]`).
- Compilation control: `compile_page(book_id, page_id, stream, force)` (coalesces concurrent requests), `pause_book(book_id, reason)`, `resume_book(book_id, stream)`, `maybe_resume_on_open(book_id)`, `rebuild_book(book_id, stream, auto_compile)`, `regenerate_block(...)`.
- Editing: `insert_block`, `update_block` (only `_EDITABLE_BLOCK_TYPES = {TEXT, USER_NOTE, CALLOUT}`), `delete_block`, `move_block`, `change_block_type`, `create_deep_dive_subpage`, `supplement_for_weakness(book_id, page_id, topic)` (idempotent per topic via `params.role == "remediation"`).
- Progress: `record_quiz_attempt`, `mark_page_visited`, `toggle_page_bookmark`.
- Health: `kb_drift_report`, `refresh_kb_fingerprints`, `log_health`.
- Singleton: `get_book_engine()` keyed by resolved `path_service.workspace_root` [deeptutor/book/engine.py:get_book_engine].
- Decorator `_with_book_sources` wraps methods in `learning_source_access(book.knowledge_bases)`; `@workspace_writer` marks write entry points.

### Data model [deeptutor/book/models.py](../../deeptutor/book/models.py)
- Enums: `BookStatus {draft, spine_ready, compiling, paused, ready, error, archived}`, `PageStatus {pending, planning, generating, ready, partial, error}`, `BlockStatus {pending, generating, ready, error, hidden}`, `BlockType` (text, callout, quiz, user_note, figure, interactive, animation, code, timeline, flash_cards, deep_dive, section, concept_graph, plus Guided-Learning types diagnostic/pretest/retrieval_practice/error_diagnosis/module_test/progress_dashboard), `BookDepth {brief, standard, deep}` with `DEPTH_WORD_SCALE {0.5,1.0,1.6}` and `depth_scale()`, `ContentType {theory, derivation, history, practice, concept, overview}`, `LearningCaptureStatus`.
- Models: `NotebookRef`, `ChatSelection`, `ChatMessageSnapshot`, `BookInputs`, `BookProposal`, `SourceAnchor`, `Chapter`, `ConceptNode/Edge/Graph`, `Spine`, `SourceChunk`, `ExplorationReport`, `Block`, `PageLink`, `Page` (`block_by_id`), `QuizAttempt` (`is_correct: bool|None`), `Progress`, `Book` (`revision`, `kb_fingerprints`, `kb_document_fingerprints`, `stale_page_ids`), `LearningCapture`.

### Storage [deeptutor/book/storage.py:BookStorage]
`book_root`, `ensure_book_root`, `list_book_ids`, `book_exists`, `save/load_book`, `save/load_inputs`, `save/load_spine`, `save/load_exploration`, `save/load_progress`, `get_learning_captures_path`, `load/save_learning_captures`, `load_learning_capture`, `upsert_learning_capture`, `save/load/list/delete_page`, `append_log(book_id, message, op)`; `get_book_storage()`.

### Compiler [deeptutor/book/compiler.py](../../deeptutor/book/compiler.py)
`BookCompiler(storage, options).compile_page(book_id, chapter, page, stream, knowledge_bases, language, depth, exploration) -> Page`, `attach_bridge_text(block, ...)`; `CompilerOptions(phase, rag_enabled, block_concurrency=1, persist_after_each_block=True, architect_llm_enabled=True, block_retry_attempts=1, block_retry_backoff_seconds=2.0)`. `BookEngine` constructs it with `CompilerOptions(phase=2)`.

### Agents
- `IdeationAgent.process(ideation_context) -> BookProposal` [deeptutor/book/agents/ideation_agent.py](../../deeptutor/book/agents/ideation_agent.py).
- `SourceExplorer.explore(book_id, proposal, inputs, stream) -> ExplorationReport`; `partition_knowledge_bases(kb_list) -> (retrievable, unreachable)` [deeptutor/book/agents/source_explorer.py](../../deeptutor/book/agents/source_explorer.py).
- `SpineSynthesizer.synthesize(book_id, proposal, exploration, on_round, ...) -> Spine`; helpers `_build_chapter_map`, `_remove_cycles`, `_topological_sort`, `_ensure_full_coverage` [deeptutor/book/agents/spine_synthesizer.py](../../deeptutor/book/agents/spine_synthesizer.py).
- `SpineAgent.process(book_id, proposal, source_material)` (legacy).
- `SectionArchitect.plan_blocks` (static) / `plan_blocks_async` (LLM-first with fallback); `PagePlanner` alias [deeptutor/book/agents/page_planner.py](../../deeptutor/book/agents/page_planner.py).

### Block generators `deeptutor/book/blocks/`
`BlockGenerator.generate(ctx)` wraps abstract `_generate(ctx) -> (payload, anchors, metadata)` and sets `READY`/`ERROR`. Registered by `_build_default_registry`: `TextGenerator`, `CalloutGenerator`, `QuizGenerator` (delegates to `deeptutor.agents.question.pipeline`), `UserNoteGenerator` (passthrough), `FigureGenerator` (VisualizePipeline `render_mode="figure"`), `InteractiveGenerator` (`render_mode="html"`), `AnimationGenerator` (math_animator pipeline; requires optional `manim`), `CodeGenerator` (python/json syntax check), `TimelineGenerator`, `FlashCardsGenerator`, `DeepDiveGenerator` (suggestions only), `ConceptGraphGenerator` (no LLM; `render_mermaid(graph)`), `SectionGenerator` (two-pass outline then subsections, 1500-2500 words). Shared helpers: `llm_text`, `llm_json` [deeptutor/book/blocks/_llm_writer.py](../../deeptutor/book/blocks/_llm_writer.py), `load_book_prompts` / `get_book_prompt` [deeptutor/book/blocks/_prompts.py](../../deeptutor/book/blocks/_prompts.py), `optional_rag_lookup` -> `RagLookup` [deeptutor/book/blocks/_rag_helpers.py](../../deeptutor/book/blocks/_rag_helpers.py), `generate_bridge_text` [deeptutor/book/blocks/text.py](../../deeptutor/book/blocks/text.py).

### Other modules
- Events: `get_book_bus`, `get_book_stream`, `close_book_bus`, `BOOK_EVENT_HISTORY_LIMIT = 400` [deeptutor/book/event_hub.py](../../deeptutor/book/event_hub.py); `BookStream.{stage, content, thinking, progress, result, error, emit, book_event}` with `SOURCE = "book_engine"` and `STAGE_{IDEATION,EXPLORATION,SYNTHESIS,CRITIQUE,OVERVIEW,SPINE,PAGE_PLAN,COMPILATION,BLOCK,INTERACTION}` [deeptutor/book/streaming.py](../../deeptutor/book/streaming.py).
- Inputs: `build_book_inputs(...) -> (BookInputs, IdeationContext)`, `IdeationContext.render()` [deeptutor/book/inputs.py](../../deeptutor/book/inputs.py).
- Context: `normalize_book_references`, `build_book_context(book_references, storage, max_chars=32000, page_char_limit=12000, block_char_limit=4000) -> BookContextResult(text, references, warnings)` [deeptutor/book/context.py](../../deeptutor/book/context.py).
- KB health: `FINGERPRINT_SCHEME = "sha256-paths-v1"`, `fingerprint_kb(s)`, `fingerprint_kb_documents(_batch)`, `digest_documents`, `detect_kb_drift -> KBDriftReport`, `refresh_book_fingerprints`, `mark_drift_on_book`, `scan_log_health -> LogHealthReport` [deeptutor/book/kb_health.py](../../deeptutor/book/kb_health.py).
- Progress: `latest_attempts`, `recompute_score`, `recompute_weak_chapters`, `record_attempt`, `mark_visited`, `toggle_bookmark`, `completion_ratio` [deeptutor/book/progress.py](../../deeptutor/book/progress.py).
- Export: `render_block`, `render_book_markdown(book, spine, pages)`, `export_filename(book)` [deeptutor/book/export.py](../../deeptutor/book/export.py).
- Misc: `chapter_basis(depth)` [deeptutor/book/estimate.py](../../deeptutor/book/estimate.py) (45 s per prose block, 15 s per support block, Overview = free); `resolve_book_language(user_intent, requested_language, fallback_language)` [deeptutor/book/language.py](../../deeptutor/book/language.py); `overview_copy(language)`, `missing_languages(supported)`, `REQUIRED_KEYS` [deeptutor/book/overview_copy.py](../../deeptutor/book/overview_copy.py); `BookLearningOverlay` [deeptutor/book/learning_overlay.py](../../deeptutor/book/learning_overlay.py); `BookPausedError` [deeptutor/book/errors.py](../../deeptutor/book/errors.py).

### Exact source anchors

- [deeptutor/book/engine.py:BookEngine] and [deeptutor/book/engine.py:get_book_engine] own scoped lifecycle.
- [deeptutor/book/storage.py:BookStorage] owns durable manifests/pages; [deeptutor/book/compiler.py:BookCompiler] compiles planned blocks.
- [deeptutor/book/blocks/base.py:BlockGenerator.generate] is the error-normalizing generator entry point (the previous BookGenerator spelling was incorrect).
- [deeptutor/book/learning_overlay.py:BookLearningOverlay] separates per-reader progress from canonical book content.

## Depends on / used by

**Depends on** (from imports): `deeptutor.agents.base_agent`, `agents.math_animator.{pipeline,request_config}`, `agents.visualize.{models,pipeline,utils}`, `agents.question.pipeline`, `agents.notebook`, `core.context`, `core.stream`, `knowledge.{kb_types,manager}`, `learning.{models,topic_generation,topic_materials}`, `multi_user.knowledge_access`, `runtime.stream_bus`, `runtime.memory_reclaim`, `services.{file_io,keypool,llm,notebook,path_service,prompt,rag,session,workspace.activity,workspace.knowledge}`, `tools.rag_tool`, `utils.json_parser`; third-party: `pydantic`.

**Used by**: `deeptutor/api/routers/book.py`, `deeptutor_cli/book.py`, `deeptutor/agents/__init__.py`, `deeptutor/learning/topic_materials.py`, `deeptutor/multi_user/book_access.py`, `deeptutor/services/courses_state.py`, `deeptutor/services/session/source_inventory.py`, `deeptutor/services/session/turns/executor.py` (via `build_book_context`).

## Invariants

- Book/page ids become directory/file names and are validated with `_SAFE_ID = [A-Za-z0-9_-]`; invalid ids raise `ValueError` rather than being sanitized [deeptutor/book/storage.py:_safe_book_id] [deeptutor/book/storage.py:_safe_page_id].
- All persistence is synchronous with atomic replace (`atomic_write_text`); read-modify-write helpers (e.g. `upsert_learning_capture`) **must not `await` between read and write** — there is no lock; this relies on the single-process, single-event-loop deployment [deeptutor/book/storage.py:BookStorage].
- Every generation entry point calls `_require_generation_allowed`; a `PAUSED` book raises `BookPausedError` until explicitly resumed. `maybe_resume_on_open` never resumes `PAUSED` books and skips books with `metadata["lazy_compile"]`.
- `pause_book` writes the manifest (`PAUSED`, `pause_kind="user"`) **before** cancelling in-flight work so a crash cannot cause auto-resume.
- Concurrent requests for the same page coalesce through `_BookRuntime.in_flight`; a forced compile waits for the in-flight run and then starts a clean pass; callers are shielded from each other's cancellation.
- `_UNFINISHED_PAGE_STATUSES` excludes `PARTIAL` deliberately (re-queuing would re-spend model calls); force-regenerate is the way back in.
- `BookStatus.COMPILING` is a stored fact that outlives the process; liveness must be judged by `is_worker_live`, not the manifest.
- Progress functions are pure (no IO) [deeptutor/book/progress.py](../../deeptutor/book/progress.py); `QuizAttempt.is_correct=None` means revealed-but-ungraded and must not be counted as wrong.
- `BlockGenerator.generate` never raises generator errors (except `CancelledError`); failures become `BlockStatus.ERROR` with `metadata["failure"]` classified for retryability.
- Concept graph must be acyclic on `depends_on` (`_remove_cycles`), chapters topologically ordered, every concept covered (`_ensure_full_coverage`); deleted chapters are pruned from the graph at `confirm_spine` (`_prune_concept_graph`).
- The Overview chapter is built deterministically (no LLM); copy for unlisted languages falls back to English.
- Book events are published only to the long-lived bus from `get_book_bus`; producers never create/close it; it is closed once, on `delete_book`.
- `book/context.py` must stay pure (no LLM, no FastAPI).
- Prompts live in YAML under `book/prompts/{en,zh}`; blocks without a language bundle go through `PromptManager` fallbacks.

## Side Effects

- Disk (relative to `PathService.get_book_dir()` = `data/user/workspace/book/` per user): `book_{id}/manifest.json`, `spine.json`, `progress.json`, `inputs.json`, `exploration.json`, `learning_captures.json`, `log.md` (append-only), `pages/{page_id}.json`, `assets/`. Per-reader overlay: `workspace/book_learning/book_{id}/{progress,learning_captures,page_chat_sessions}.json` [deeptutor/book/learning_overlay.py](../../deeptutor/book/learning_overlay.py).
- Reads raw KB documents under each KB's `raw/` directory to compute SHA-256 fingerprints [deeptutor/book/kb_health.py:_hash_file].
- Network/LLM: all agents and block generators call `deeptutor.services.llm` (keypool, structured retry); RAG via `rag_search` / pageindex reasoning; Manim rendering writes video artifacts through math_animator; visualize pipeline for figures/HTML.
- Process state: module-level `_engines`, `_buses` dicts; per-book asyncio tasks/queues; `schedule_memory_reclaim()` after page compile.
- Workspace activity gating via `workspace_writer`, `acquire_activity`, `data_activity` [services/workspace/activity]; source-access scoping via `learning_source_access`.
- Optional dependency: `manim` (`pip install -e '.[math-animator]'`).

## Verification

Documentation review preserved the prior source-grounded notes, repaired the generator class citation, and expanded every eligible file/resource owner. Source/selector/link checks are static; no application tests were run in this pass.

- Run: `pytest tests/book` (also `pytest tests/api -k book` for the router)
