# services/session-turns

## Overview

TurnRuntimeManager composes focused request preparation, context assembly, learning adaptation, execution, lifecycle and title services. It is a compatibility facade, not a second turn engine. The durable application service calls these boundaries after transport normalization; the runtime constructs UnifiedContext and calls TurnEngine.execute.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/session/_turn_runtime_shared.py` | Turn-level runtime manager for unified chat streaming. |
| `deeptutor/services/session/turn_runtime.py` | Compatibility facade for the decomposed v2 turn services. |
| `deeptutor/services/session/turns/__init__.py` | Composable services behind :class:`TurnRuntimeManager`. |
| `deeptutor/services/session/turns/context_assembler.py` | Context-builder boundary used by the turn executor. |
| `deeptutor/services/session/turns/executor.py` | Generated behavior slice of the unified turn runtime. |
| `deeptutor/services/session/turns/learning_adapter.py` | Generated behavior slice of the unified turn runtime. |
| `deeptutor/services/session/turns/lifecycle.py` | Generated behavior slice of the unified turn runtime. |
| `deeptutor/services/session/turns/request_preparer.py` | Generated behavior slice of the unified turn runtime. |
| `deeptutor/services/session/turns/resource_reuse.py` | Durable resource preferences are a subset of the current turn's choices. |
| `deeptutor/services/session/turns/title_service.py` | Generated behavior slice of the unified turn runtime. |

## Interface

start_turn(payload, *, replace_assistant_message_id=None) returns `(session, turn)` after admission and schedules execution. It validates TurnRequest, archive/workspace/content binding, capability schema/routing, material/model/tool grants and selected persona/skills/MCP; restores session preferences and records explicit clears. Coordinated execution acquires a scope-qualified lease before begin_turn, releases failed admissions and returns an existing receipt for submission replay. An in-memory ownership placeholder is installed before mastery lease recovery. The SESSION event is published before task scheduling; a regenerated answer is removed only after validation/admission.

_run_turn creates reply/usage/resource scopes before context building. It uploads attachment bytes before extraction, uses configured PDF parsing, persists URL-only attachments, selects branch history, pins LLM selection, builds reference manifests and injects permitted journal/memory/persona context. It persists the user request snapshot, invokes TurnEngine, captures visible answer segments and artifacts, preserves full model-turn/provider state and persists the assistant row linked to the user/turn. Engine DONE is withheld until terminal persistence/reconcile metadata are prepared.

subscribe_turn replays stored seq>cursor, attaches a live subscriber under lock, includes any in-memory backlog and deduplicates by seq. In the initial no-local-execution branch, it synthesizes DONE when the stored turn is missing or its status is anything other than running, including queued/waiting_input; an error is also synthesized for failed turns where needed. Later idle polling/sentinel paths use explicit terminal-state checks. This exported local runtime behavior is distinct from the application's coordinated subscriber and must not be described as universally terminal-only. [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle.subscribe_turn]. submit_user_reply queues structured answers/text; waiting transitions running→waiting_input→running with fencing. cancel_turn waits for local task cleanup. close stops admission, ends subscriptions/reply waits, optionally drains then cancels tasks and closes the owned store.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `TurnRuntimeManager` (TurnRequestPreparer, TurnContextAssembler, LearningTurnAdapter, TurnExecutor, TurnLifecycle, SessionTitleService) — [deeptutor/services/session/turn_runtime.py:TurnRuntimeManager]. Backward-compatible composition of the focused v2 turn services.
- `get_turn_runtime_manager() -> TurnRuntimeManager` — [deeptutor/services/session/turn_runtime.py:get_turn_runtime_manager].
- `TurnContextAssembler` — [deeptutor/services/session/turns/context_assembler.py:TurnContextAssembler]. Create the history/context assembler behind an injectable seam.
- `TurnExecutor` — [deeptutor/services/session/turns/executor.py:TurnExecutor].
- `LearningTurnAdapter` — [deeptutor/services/session/turns/learning_adapter.py:LearningTurnAdapter].
- `TurnLifecycle` — [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle].
- `TurnLifecycle.__init__(self, store: SessionStoreProtocol | None=None, *, coordinator: RuntimeCoordinator | None=None, owner_id: str='', turn_engine: Any | None=None) -> None` — [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle.__init__].
- `async TurnLifecycle.close(self, *, drain_timeout_seconds: float=0.0) -> None` — [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle.close]. Stop accepting work and deterministically release runtime resources.
- `async TurnLifecycle.cancel_turn(self, turn_id: str) -> bool` — [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle.cancel_turn].
- `async TurnLifecycle.submit_user_reply(self, turn_id: str, text: str | None=None, *, answers: list[dict[str, Any]] | None=None) -> bool` — [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle.submit_user_reply]. Deliver a user reply to a turn that's paused on ``ask_user``.
- `async TurnLifecycle.subscribe_turn(self, turn_id: str, after_seq: int=0) -> AsyncIterator[dict[str, Any]]` — [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle.subscribe_turn].
- `TurnRequestPreparer` — [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer].
- `async TurnRequestPreparer.start_turn(self, payload: dict[str, Any], *, replace_assistant_message_id: int | str | None=None) -> tuple[dict[str, Any], dict[str, Any]]` — [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn].
- `async TurnRequestPreparer.regenerate_last_turn(self, session_id: str, overrides: dict[str, Any] | None=None) -> tuple[dict[str, Any], dict[str, Any]]` — [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.regenerate_last_turn]. Re-run the prior user message in ``session_id``.
- `apply_resource_reuse(preferences: dict[str, Any], reuse: object, persistent_kbs: object) -> None` — [deeptutor/services/session/turns/resource_reuse.py:apply_resource_reuse].
- `SessionTitleService` — [deeptutor/services/session/turns/title_service.py:SessionTitleService]. Under the e2e fixture (`DEEPTUTOR_TURN_E2E_FIXTURE=1`) it skips the title model and uses the truncation fallback ([testing](../testing.md)).


### Data shapes

- [deeptutor/services/session/_turn_runtime_shared.py:_LiveSubscriber]: `queue: asyncio.Queue[dict[str, Any]]`.
- [deeptutor/services/session/_turn_runtime_shared.py:_TurnExecution]: `turn_id: str`; `session_id: str`; `capability: str`; `payload: dict[str, Any]`; `task: asyncio.Task[None] | None = None`; `awaiting_user_reply: bool = False`; `subscribers: list[_LiveSubscriber] = field(default_factory=list)`; `events: list[dict[str, Any]] = field(default_factory=list)`; `next_seq: int = 1`; `flush_lock: asyncio.Lock = field(default_factory=asyncio.Lock)`; `flush_task: asyncio.Task[None] | None = None`; `events_persisted: bool = False`; `persisted_events: list[dict[str, Any]] = field(default_factory=list)`; `events_flushed: bool = False`; `lease: TurnLease | None = None`; `coordination_task: asyncio.Task[None] | None = None`; `lease_lost: bool = False`; `shutdown_requested: bool = False`.

### Exploration anchors and turn status (PR1, spec/egm/design_draft.md TP3.1, TP4.5)

- **Context whitelist.** `_extract_selection_tutor_context` keeps the optional `unit_contract` (16 characters or fewer), `unit_id` (`\d+-[0-9a-f]{8}`) and `unit_hash` (64 hex). Invalid values are dropped.
- **Anchor write.** The selection-tutor block in `TurnRequestPreparer.start_turn` writes `preferences.exploration_anchor` through `[deeptutor/services/session/explorations.py:build_exploration_anchor]`. The anchor holds `{source_message_id, quote ≤ 500, unit_contract, unit_id, unit_hash, root_session_id, depth}`.
  - It is written only when `lesson_experience.explorations` is on.
  - It is written only once, while the child has no anchor.
  - Depth above 3 raises "Exploration depth limit reached".
  - Unit fields are kept only when `source_message_id` is an integer, i.e. grounded. String ids, as on PocketBase, never get unit anchors.
- **Turn status.** While the explorations flag is on, the executor stamps `metadata.turn_status` on every assistant row at insert.
  - Normal path: the result of `_resolve_turn_outcome`, computed before the insert. It is a pure function of its inputs.
  - Cancel path: `terminal_status`.
  - Values: `completed`, `failed` or `cancelled`.
  - The flag check (`turn_status_stamping_enabled`) never raises, so it cannot drop a cancelled reply.
- **Instructional units (PR2, design TP2.3).** `request_preparer` copies the session's `preferences.lesson_mode` into `payload["_lesson_mode"]` on every turn, regenerate included.
  - With `lesson_experience.reader` on, the executor merges `lesson_units_for_insert(...)` into the assistant row's metadata for lesson sessions and for Selection Tutor replies: `metadata.lesson_units = {v, status, reason, units}` ([capabilities-lesson](../capabilities-lesson.md)).
  - Normal path: computed on the final stored content (after the zh emphasis repair) and also added to the DONE event metadata next to `assistant_message_id`.
  - Cancel path: computed on `partial_content` before the suppressed insert. `lesson_units_for_insert` never raises.
  - `selection_tutor_context` is initialised to `None` before the turn's `try`, so a cancel before it is resolved cannot raise a `NameError`.
  - One `lesson.units status=… reason=… units=N tutor=…` log line per insert.
- **Lesson generation (PR3, design TP4.3–TP4.4).**
  - `request_preparer` drops `lesson_continue` unless `lesson_experience.generation` is on and the session is in lesson mode. `lesson_continue` is part of the request snapshot, so regenerate repeats a Continue.
  - On a Continue, the executor builds `build_exploration_summary(...)` before the user row is inserted, stores it on that row as `metadata.lesson_summary` (dict or `null`), and passes its text as `context.metadata["lesson"] = {mode, continue, summary}`. The summary never enters the stored user text or history.
  - Both insert paths merge `lesson_marker_for_insert(...)`: `metadata.lesson = {stretch: true, next}` when a lesson-mode reply's final non-empty line is `Next:` / `下一步：`, or for any Continue reply (`next` may be `null`). Generation flag only; never raises. It is also sent on DONE.
  - `lesson_continue` is initialised before the turn's `try`, like `selection_tutor_context`.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.agents.notebook`, `deeptutor.book.context`, `deeptutor.capabilities.mastery.memory`, `deeptutor.capabilities.mastery.mode`, `deeptutor.capabilities.mastery.tools`, `deeptutor.core.context`, `deeptutor.core.stream`, `deeptutor.core.trace`, `deeptutor.core.turn_request`, `deeptutor.learning.identity`, `deeptutor.learning.service`, `deeptutor.learning.storage`, `deeptutor.learning.topic_materials`, `deeptutor.multi_user.context`, `deeptutor.multi_user.identity`, `deeptutor.multi_user.learner_profile`, `deeptutor.multi_user.learning_access`, `deeptutor.multi_user.model_access`, `deeptutor.multi_user.personal_models`, `deeptutor.multi_user.tool_access`, `deeptutor.reading`, `deeptutor.reading.page_render`, `deeptutor.reading.references`, `deeptutor.runtime.capability_routing`, `deeptutor.runtime.coordination`, `deeptutor.runtime.memory_reclaim`, `deeptutor.runtime.registry.capability_registry`, `deeptutor.runtime.request_contracts`, `deeptutor.runtime.stream_bus`, `deeptutor.runtime.turn_engine`, `deeptutor.services.app_update`, `deeptutor.services.config`, `deeptutor.services.config.runtime_settings`, `deeptutor.services.courses`, `deeptutor.services.learning_journal`, `deeptutor.services.llm`, `deeptutor.services.llm.config`, `deeptutor.services.llm.metrics`, `deeptutor.services.llm.utils`, `deeptutor.services.memory`, `deeptutor.services.model_selection`, `deeptutor.services.model_selection.runtime`, `deeptutor.services.model_selection.tasks`, `deeptutor.services.notebook`, `deeptutor.services.partners.scope`, `deeptutor.services.persona`, `deeptutor.services.settings.interface_settings`, `deeptutor.services.skill.runtime`, `deeptutor.services.storage`, `deeptutor.services.task_board`, `deeptutor.services.workspace`, `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.resources`, `deeptutor.utils.document_extractor`, `deeptutor.video_learning.reading_migration`.
- Observed consumers (static absolute imports): `deeptutor/app/container.py`, `deeptutor/app/service.py`, `deeptutor/book/inputs.py`, `deeptutor/learning/assessment.py`, `deeptutor/learning/navigation.py`, `deeptutor/learning/topic_materials.py`, `deeptutor/services/chat_hints.py`, `deeptutor/services/courses_state.py`, `deeptutor/services/doctor.py`, `deeptutor/services/mastery_hints.py`, `deeptutor/services/reading_hints.py`, `deeptutor/tools/question_bank.py`, `deeptutor/agents/_shared/tool_composition.py`, `deeptutor/agents/loop/agent_loop.py`, `deeptutor/agents/loop/context_budget.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/history.py`, `deeptutor/api/routers/book.py`, `deeptutor/api/routers/courses.py`, `deeptutor/api/routers/dashboard.py`, `deeptutor/api/routers/imports.py`, `deeptutor/api/routers/mastery_path.py`, `deeptutor/api/routers/practice.py`, `deeptutor/api/routers/question_notebook.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/reading_extensions.py`, `deeptutor/api/routers/sessions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/task_board.py`, `deeptutor/api/routers/workspace.py`, `deeptutor/capabilities/explore_context/explorer.py`, `deeptutor/capabilities/mastery/binding.py`, `deeptutor/capabilities/mastery/history.py`, `deeptutor/capabilities/mastery/memory.py`, `deeptutor/capabilities/mastery/tools.py`, `deeptutor/runtime/coordination/journal.py`, `deeptutor/runtime/coordination/recovery.py`, `deeptutor/services/cron/executor.py`, `deeptutor/services/llm/request_cache.py`, `deeptutor/services/partners/runtime.py`, `deeptutor/services/partners/sessions.py`, `deeptutor/services/session/legacy_migration.py`, `deeptutor/services/session/pocketbase_store.py`, `deeptutor/services/session/source_inventory.py`, `deeptutor/services/session/sqlite_store.py`, `deeptutor/services/workspace/data_migration.py`, `deeptutor/services/workspace/navigation.py`, `deeptutor/services/workspace/session_move.py`, `deeptutor/services/workspace/session_transfer.py`, `deeptutor/services/llm/provider_core/anthropic_provider.py`, `deeptutor/services/llm/provider_core/openai_compat_provider.py`, `deeptutor/services/llm/provider_core/openai_responses/converters.py`.

## Invariants

- Existing sessions cannot silently move workspace from stale client payloads; archived/mismatching/bad content bindings reject before model work [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn].
- Non-admin users receive an allowed concrete LLM choice; tool defaults and explicit lists pass the same admin whitelist [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn].
- Runtime instances use StoreScope.cache_key; coordination scope hashes that identity, isolating equal session ids across backend/resource/owner [deeptutor/services/session/turn_runtime.py:get_turn_runtime_manager], [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle.__init__].
- Periodic live writes batch at 25 pending events or after 250 ms; transient flush failures retry with delay capped at five seconds. Local DONE is exposed only after complete prefix flush [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle._publish_live_event], [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle._flush_live_prefix].
- Terminal compare-and-set accepts both running and waiting_input predecessors with the same fencing token [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle._transition_execution].
- Lease loss stops further publish/persistence by that worker; coordinator failure cancels execution and leaves durable recovery to the leader [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle._coordinate_execution], [deeptutor/services/session/turns/executor.py:TurnExecutor._run_turn].
- Cancellation preserves already-visible partial answer/artifacts best effort; shutdown becomes retryable failed/server_shutdown, user cancellation becomes cancelled [deeptutor/services/session/turns/executor.py:TurnExecutor._run_turn].
- Resend replay_snapshot restores saved request fields while explicit overrides win, including empties; ordinary Regenerate retains current session preference behavior. Validate before replacing the old answer [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.regenerate_last_turn].
- Retracted capability rounds are omitted from persisted answer, while ordinary pre-tool commentary remains; content offsets anchor replay cards/tool rows [deeptutor/services/session/_turn_runtime_shared.py:_assemble_persisted_answer], [deeptutor/services/session/_turn_runtime_shared.py:_stamp_content_offset].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if authoritative_source_required; except Exception` | `ValueError` — Could not resolve the selected text's source message | [deeptutor/services/session/_turn_runtime_shared.py:_resolve_selection_tutor_context] |
| `if authoritative_source_required; if source_message is None` | `ValueError` — The selected text's source message was not found | [deeptutor/services/session/_turn_runtime_shared.py:_resolve_selection_tutor_context] |
| `except AttributeError` | `AttributeError` | [deeptutor/services/session/turn_runtime.py:__getattr__] |
| `if not entered_waiting` | `asyncio.CancelledError` | [deeptutor/services/session/turns/executor.py:TurnExecutor._run_turn._wait_for_user_reply] |
| `if not transitioned` | `asyncio.CancelledError` | [deeptutor/services/session/turns/executor.py:TurnExecutor._run_turn] |
| `except PathLeaseConflictError` | `RuntimeError` | [deeptutor/services/session/turns/learning_adapter.py:LearningTurnAdapter._acquire_mastery_path_lease] |
| `if expected and requested_path_id != expected` | `RuntimeError` | [deeptutor/services/session/turns/learning_adapter.py:LearningTurnAdapter._validate_mastery_session_topic] |
| `if self._turns_blocked_for_update_locked()` | `RuntimeError` — DeepTutor is preparing an update; try again after it reconnects | [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle._ensure_accepting_turns] |
| `if active_scope is not None and active_scope.archived` | `RuntimeError` — Restore this workspace before starting a conversation. | [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn] |
| `if payload.get('session_id') and await self.store.get_session(payload['session_id']) is None` | `RuntimeError` — Conversation not found in this workspace. | [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn] |

## Side Effects

Creates/cancels asyncio tasks, reply/subscriber queues, flush locks/timers, coordination lease renewals/commands and workspace activity leases. Persists turn/events/messages/preferences/attachment URLs, generated artifacts and titles; invokes LLM/tools/parsing and scoped memory/journal/reference readers. finally resets usage/resource/LLM scopes, cancels flush/coordination tasks, releases mastery leases by turn id (not starting path), signals subscribers, releases coordinator ownership and schedules memory reclaim. Title generation occurs after DONE and outside turn usage accounting.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/session`. This command was not run for this documentation task.
