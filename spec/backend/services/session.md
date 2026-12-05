# services/session

## Overview

Session services build bounded conversation/model context and expose a backend-neutral public facade. [Durable execution](session-turns.md) owns admission/stream lifecycle; [stores](session-stores.md) owns persistence. Context assembly distinguishes UI message rows, full provider model turns, summaries, user clarifications and source inventories.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/session/__init__.py` | Unified repository-backed session management. |
| `deeptutor/services/session/artifact_attachments.py` | Generated-file attachments carried by a turn's stream events. |
| `deeptutor/services/session/ask_user_trace.py` | Recover resolved ``ask_user`` exchanges from persisted assistant rows. |
| `deeptutor/services/session/attachment_parsing.py` | Configured parser integration for chat PDF attachments. |
| `deeptutor/services/session/context_builder.py` | Build budgeted conversation history for unified chat sessions. |
| `deeptutor/services/session/event_preview.py` | Bounded event previews used by session-detail responses. |
| `deeptutor/services/session/model_history.py` | Private, versioned model messages retained independently of display text. |
| `deeptutor/services/session/organization.py` | Integrity helpers for session organization metadata. |
| `deeptutor/services/session/explorations.py` | Selection Tutor exploration anchors (`build_exploration_anchor`), anchor states (`anchor_state`, `list_explorations`), `supports_grounded_anchors`, and the never-raising `turn_status_stamping_enabled` (PR1, spec/egm/design_draft.md TP3). |
| `deeptutor/services/session/provider_response_state.py` | Validation and redaction for provider-private response replay state. |
| `deeptutor/services/session/source_inventory.py` | Branch-isolated, cumulative source inventory for the chat capability. |
| `deeptutor/services/session/usage_recovery.py` | Recover historical model attribution from recorded evidence, never current defaults. |
| `deeptutor/services/session/usage_statistics.py` | Account usage rollups combining durable LLM calls and recovered conversation history. |

## Interface

get_session_store chooses PocketBase when integrations enable it, otherwise SQLite. ContextBuilder.build selects a branch via leaf_message_id, keeps recent messages and optionally summarizes older content. model_history validates complete internal tool protocol before replay, falling back to displayed exchanges when invalid. Summary snapshots are delivered as trailing runtime context rather than prepended mutable history, preserving request prefixes. Source inventory aggregates fresh/historical attachments, notebook/book/reading/group/history/question references into a bounded manifest and deferred read_source index. Provider response state is normalized and private replay metadata is redacted from UI-facing records.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `get_session_store() -> SessionStoreProtocol` — [deeptutor/services/session/__init__.py:get_session_store]. Return the active session store backend.
- `artifact_attachments(event: StreamEvent) -> list[dict[str, Any]]` — [deeptutor/services/session/artifact_attachments.py:artifact_attachments]. Return the attachment records for the artifacts *event* carries.
- `async fill_preview_text(attachments: list[dict[str, Any]]) -> None` — [deeptutor/services/session/artifact_attachments.py:fill_preview_text]. Populate ``extracted_text`` on artifacts the browser cannot render.
- `filter_ask_user_events(events: Any) -> list[dict[str, Any]]` — [deeptutor/services/session/ask_user_trace.py:filter_ask_user_events]. Keep only the ask_user exchanges of an already-parsed event trace.
- `select_ask_user_events(raw_events: str | None) -> list[dict[str, Any]]` — [deeptutor/services/session/ask_user_trace.py:select_ask_user_events]. Filter a stored ``events_json`` blob down to its ask_user exchanges.
- `extract_ask_user_clarification_blocks(message: dict[str, Any]) -> list[tuple[int, str]]` — [deeptutor/services/session/ask_user_trace.py:extract_ask_user_clarification_blocks]. Return resolved clarifications with their assistant-content boundary.
- `extract_ask_user_clarifications(message: dict[str, Any]) -> str` — [deeptutor/services/session/ask_user_trace.py:extract_ask_user_clarifications]. Render all of a message's resolved ask_user exchanges as context text.
- `async parse_chat_pdf_attachments(records: Iterable[dict[str, Any]], *, attachment_store: AttachmentStore, session_id: str, document_texts: Iterable[str], on_progress: Callable[[str, str, str], None] | None=None) -> tuple[list[dict[str, Any]], list[str]]` — [deeptutor/services/session/attachment_parsing.py:parse_chat_pdf_attachments]. Parse every chat PDF with the active engine and update model context.
- `sanitize_summary(text: str) -> str` — [deeptutor/services/session/context_builder.py:sanitize_summary]. Drop a leaked reasoning scratchpad without ever losing the summary.
- `count_tokens(text: str) -> int` — [deeptutor/services/session/context_builder.py:count_tokens]. Estimate token count with tiktoken when available.
- `trim_incomplete_tail(text: str) -> str` — [deeptutor/services/session/context_builder.py:trim_incomplete_tail]. Drop the trailing partial line from output that hit a hard token cap.
- `expand_message_context(message: dict[str, Any]) -> list[dict[str, Any]]` — [deeptutor/services/session/context_builder.py:expand_message_context]. Expand one stored row into its true assistant/user chronology.
- `format_messages_as_transcript(messages: list[dict[str, Any]]) -> str` — [deeptutor/services/session/context_builder.py:format_messages_as_transcript].
- `build_history_text(history: list[dict[str, Any]]) -> str` — [deeptutor/services/session/context_builder.py:build_history_text].
- `ContextBuildResult` — [deeptutor/services/session/context_builder.py:ContextBuildResult].
- `_ContextSummaryAgent.__init__(self, language: str='en') -> None` — [deeptutor/services/session/context_builder.py:_ContextSummaryAgent.__init__].
- `ContextBuilder` — [deeptutor/services/session/context_builder.py:ContextBuilder]. Construct history against a bounded plan plus optional summary trace.
- `ContextBuilder.__init__(self, store: SessionStoreProtocol, history_budget_ratio: float=0.35, summary_target_ratio: float=0.4) -> None` — [deeptutor/services/session/context_builder.py:ContextBuilder.__init__].
- `async ContextBuilder.build(self, *, session_id: str, llm_config: LLMConfig, language: str='en', on_event: Callable[[StreamEvent], Awaitable[None]] | None=None, leaf_message_id: int | None=None) -> ContextBuildResult` — [deeptutor/services/session/context_builder.py:ContextBuilder.build].
- `compact_trace_preview(events: list[dict[str, Any]], *, max_events: int=MAX_TRACE_PREVIEW_EVENTS, max_bytes: int=MAX_TRACE_PREVIEW_BYTES) -> tuple[list[dict[str, Any]], bool]` — [deeptutor/services/session/event_preview.py:compact_trace_preview]. Return a bounded semantic preview and whether any event was omitted.
- `normalize_model_turn(value: Any) -> dict[str, Any] | None` — [deeptutor/services/session/model_history.py:normalize_model_turn]. Read an internal turn record only when its tool protocol is complete.
- `model_turn(row: dict[str, Any]) -> dict[str, Any] | None` — [deeptutor/services/session/model_history.py:model_turn].
- `history_groups(rows: list[dict[str, Any]]) -> list[list[dict[str, Any]]]` — [deeptutor/services/session/model_history.py:history_groups]. Keep an admitted user and its assistant together across budget cuts.
- `replay_group(rows: list[dict[str, Any]], route: dict[str, str] | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/model_history.py:replay_group]. Prefer the model's complete exchange over the corresponding UI rows.
- `summary_snapshot(summary: str) -> dict[str, Any] | None` — [deeptutor/services/session/model_history.py:summary_snapshot]. Render the rolling summary as a replayable trailing context snapshot.
- `replay_history(rows: list[dict[str, Any]], summary: str='', route: dict[str, str] | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/model_history.py:replay_history]. Replay the retained model turns. ``summary`` is *not* injected here.
- `complete_tool_results(messages: list[dict[str, Any]]) -> list[dict[str, Any]]` — [deeptutor/services/session/model_history.py:complete_tool_results]. Close calls interrupted before their results could be admitted.
- `async list_all_sessions_snapshot(store: Any, *, page_size: int=200) -> list[dict[str, Any]]` — [deeptutor/services/session/organization.py:list_all_sessions_snapshot]. Read a stable session list before any preference mutation begins.
- `async validate_parent_assignment(store: Any, *, session_id: str, parent_session_id: str) -> dict[str, Any]` — [deeptutor/services/session/organization.py:validate_parent_assignment]. Return the parent row, rejecting missing parents and ancestry cycles.
- `normalize_provider_response_state(value: Any) -> dict[str, Any] | None` — [deeptutor/services/session/provider_response_state.py:normalize_provider_response_state]. Return bounded, JSON-safe provider state suitable for persistence/replay.
- `redact_private_message_metadata(messages: list[dict[str, Any]]) -> None` — [deeptutor/services/session/provider_response_state.py:redact_private_message_metadata]. Remove provider-only replay state before messages cross a public boundary.
- `SourceEntry` — [deeptutor/services/session/source_inventory.py:SourceEntry]. One row in the per-turn Attached Sources manifest.
- `SourceInventory` — [deeptutor/services/session/source_inventory.py:SourceInventory]. An ordered set of `SourceEntry` rows keyed by `sid`. The turn executor discards chat PDF attachment entries owned by the document roster so the explore-context pre-pass does not brief those files.
- SQLite preselects verified reader evidence for bounded session message previews. The shared preview reducer prioritizes those `goto`, `annotate`, and `compare` results alongside durable cards and terminal state. The full turn event stream remains authoritative for evidence and receipts.
- `async build_inventory(store: SessionStoreProtocol, *, session_id: str, leaf_message_id: int | str | None, current_turn_ordinal: int, fresh_attachment_records: Sequence[dict[str, Any]], fresh_notebook_records: Sequence[dict[str, Any]], fresh_book_context_text: str, fresh_book_references: Sequence[dict[str, Any]], fresh_history_session_ids: Sequence[Any], fresh_question_entry_ids: Sequence[Any], fresh_partner_group_references: Sequence[Any]=(), fresh_reading_references: Sequence[dict[str, Any]]=(), language: str='en') -> SourceInventory` — [deeptutor/services/session/source_inventory.py:build_inventory]. Compose the session-cumulative inventory for one chat turn.
- `render_manifest(inv: SourceInventory) -> tuple[str, dict[str, str]]` — [deeptutor/services/session/source_inventory.py:render_manifest]. Render the inventory into (manifest_text, source_index).
- `collect_prior_image_attachments` returns earlier branch images, most recent first. It applies the current turn's reader-owned attachment IDs before the image cap and URL deduplication. The executor can pass an already loaded message snapshot for the branch walk. [deeptutor/services/session/source_inventory.py:collect_prior_image_attachments]
- `serialize_referenced_transcript(meta: dict[str, Any], messages: Sequence[dict[str, Any]], *, language: str='en') -> str` — [deeptutor/services/session/source_inventory.py:serialize_referenced_transcript]. Serialize a *referenced* conversation into a clearly-framed transcript.
- `model_evidence(events: list[dict[str, Any]], metadata: dict[str, Any] | None=None) -> set[tuple[str, str]]` — [deeptutor/services/session/usage_recovery.py:model_evidence].
- `recover_summary(summary: dict[str, Any], events: list[dict[str, Any]], metadata: dict[str, Any] | None=None) -> dict[str, Any]` — [deeptutor/services/session/usage_recovery.py:recover_summary].
- `UsageTotals` (BaseModel) — [deeptutor/services/session/usage_statistics.py:UsageTotals].
- `ModelUsage` (UsageTotals) — [deeptutor/services/session/usage_statistics.py:ModelUsage].
- `DailyUsage` (BaseModel) — [deeptutor/services/session/usage_statistics.py:DailyUsage].
- `UsageStatistics` (BaseModel) — [deeptutor/services/session/usage_statistics.py:UsageStatistics].
- `summaries_from_events(events: Any, metadata: dict[str, Any] | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/usage_statistics.py:summaries_from_events]. RESULT is a snapshot; DONE replaces it, never adds to the same turn.
- `_Totals.__init__(self) -> None` — [deeptutor/services/session/usage_statistics.py:_Totals.__init__].
- `aggregate_usage(records: list[dict[str, Any]], *, year: int, timezone: str) -> UsageStatistics` — [deeptutor/services/session/usage_statistics.py:aggregate_usage].


### Data shapes

- [deeptutor/services/session/context_builder.py:ContextBuildResult]: `conversation_history: list[dict[str, Any]]`; `conversation_summary: str`; `context_text: str`; `events: list[StreamEvent]`; `token_count: int`; `budget: int`; `model_history: list[dict[str, Any]] | None = None`; `previous_model_turn: dict[str, Any] | None = None`; `history_sources: dict[str, str] = field(default_factory=dict)`.
- [deeptutor/services/session/source_inventory.py:SourceEntry]: `sid: str`; `kind: str`; `name: str`; `full_text: str`; `fresh: bool`; `first_seen_turn: int`; `availability_note: str = ''`.
- [deeptutor/services/session/source_inventory.py:SourceInventory]: `entries: list[SourceEntry] = field(default_factory=list)`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.agents.base_agent`, `deeptutor.book.context`, `deeptutor.core.stream`, `deeptutor.core.trace`, `deeptutor.multi_user.context`, `deeptutor.multi_user.paths`, `deeptutor.reading.references`, `deeptutor.services.config`, `deeptutor.services.config.runtime_settings`, `deeptutor.services.llm.config`, `deeptutor.services.llm.context_window`, `deeptutor.services.llm.image_replay`, `deeptutor.services.llm.types`, `deeptutor.services.notebook`, `deeptutor.services.parsing`, `deeptutor.services.partner_groups`, `deeptutor.services.partners`, `deeptutor.services.path_service`, `deeptutor.services.pocketbase_client`, `deeptutor.services.prompt.language`, `deeptutor.services.storage`, `deeptutor.services.workspace`, `deeptutor.services.workspace.context`, `deeptutor.utils.document_extractor`, `deeptutor.utils.document_images`.
- Observed consumers (static absolute imports): `deeptutor/app/container.py`, `deeptutor/app/service.py`, `deeptutor/book/inputs.py`, `deeptutor/learning/assessment.py`, `deeptutor/learning/navigation.py`, `deeptutor/learning/topic_materials.py`, `deeptutor/services/chat_hints.py`, `deeptutor/services/courses_state.py`, `deeptutor/services/doctor.py`, `deeptutor/services/mastery_hints.py`, `deeptutor/services/reading_hints.py`, `deeptutor/tools/question_bank.py`, `deeptutor/agents/_shared/tool_composition.py`, `deeptutor/agents/loop/agent_loop.py`, `deeptutor/agents/loop/context_budget.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/history.py`, `deeptutor/api/routers/book.py`, `deeptutor/api/routers/courses.py`, `deeptutor/api/routers/dashboard.py`, `deeptutor/api/routers/imports.py`, `deeptutor/api/routers/mastery_path.py`, `deeptutor/api/routers/practice.py`, `deeptutor/api/routers/question_notebook.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/reading_extensions.py`, `deeptutor/api/routers/sessions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/task_board.py`, `deeptutor/api/routers/workspace.py`, `deeptutor/capabilities/explore_context/explorer.py`, `deeptutor/capabilities/mastery/binding.py`, `deeptutor/capabilities/mastery/history.py`, `deeptutor/capabilities/mastery/memory.py`, `deeptutor/capabilities/mastery/tools.py`, `deeptutor/runtime/coordination/journal.py`, `deeptutor/runtime/coordination/recovery.py`, `deeptutor/services/cron/executor.py`, `deeptutor/services/llm/request_cache.py`, `deeptutor/services/partners/runtime.py`, `deeptutor/services/partners/sessions.py`, `deeptutor/services/session/_turn_runtime_shared.py`, `deeptutor/services/session/legacy_migration.py`, `deeptutor/services/session/pocketbase_store.py`, `deeptutor/services/session/sqlite_store.py`, `deeptutor/services/session/turn_runtime.py`, `deeptutor/services/workspace/data_migration.py`, `deeptutor/services/workspace/navigation.py`, `deeptutor/services/workspace/session_move.py`, `deeptutor/services/workspace/session_transfer.py`, `deeptutor/services/llm/provider_core/anthropic_provider.py`, `deeptutor/services/llm/provider_core/openai_compat_provider.py`, `deeptutor/services/session/turns/context_assembler.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/services/session/turns/learning_adapter.py`, `deeptutor/services/session/turns/lifecycle.py`, `deeptutor/services/session/turns/request_preparer.py`, `deeptutor/services/session/turns/title_service.py`, `deeptutor/services/llm/provider_core/openai_responses/converters.py`.

## Invariants

- Context budgets are planning targets, not destructive truncation: retain the newest nonempty message even if it alone exceeds budget [deeptutor/services/session/context_builder.py:ContextBuilder].
- Internal model-turn replay requires a supported, complete tool protocol; interrupted tool calls receive matching completion results [deeptutor/services/session/model_history.py:normalize_model_turn], [deeptutor/services/session/model_history.py:complete_tool_results].
- Resolved ask_user exchanges retain assistant-content offsets so future context replays assistant/user chronology [deeptutor/services/session/ask_user_trace.py:extract_ask_user_clarification_blocks].
- Trace preview is bounded semantic evidence, not the full canonical stream [deeptutor/services/session/event_preview.py:compact_trace_preview].
- Parent-session assignment rejects missing parents and cycles; bulk organization snapshots before preference mutation to avoid pagination reorder skips [deeptutor/services/session/organization.py:validate_parent_assignment], [deeptutor/services/session/organization.py:list_all_sessions_snapshot].
- Usage RESULT is a snapshot and DONE replaces it, rather than adding both to one turn [deeptutor/services/session/usage_statistics.py:summaries_from_events].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if parent is None` | `LookupError` | [deeptutor/services/session/organization.py:validate_parent_assignment] |
| `if not current_id or current_id in visited` | `ValueError` — Session organization cannot contain a parent cycle | [deeptutor/services/session/organization.py:validate_parent_assignment] |

## Side Effects

Reads scoped history/source stores; may call LLM summarization and persist summary cursors; parses chat PDFs and hosts/extracts generated artifact previews through downstream services. Source inventory reads referenced content but defers bulk text to read_source. Context/history projections avoid mutating authoritative provider replay payloads. Usage aggregation/recovery reads durable events/metadata.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/session`. This command was not run for this documentation task.
