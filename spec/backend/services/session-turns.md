# services/session-turns

## Shared staged Interactive mode (2026-11-02)

`learning_mode.audio_policy_enabled(store, mode)` checks the existing atomic store
interfaces and fresh common/mode flags. The owner-approved local availability
amendment removes the unconditional Interactive refusal. The initial
start, anchored child/root lookup, regeneration snapshot and narration boundaries
preserve the actual mode and experience; a Quiet claim cannot inherit an
Interactive checkpoint. Server-approved snapshots and tutor concise formatting
retain that distinction without writing a checkpoint through normal preferences.
Narration, cancellation, purpose isolation, source/branch validation and canonical
history ownership stay on the existing path. Availability does not qualify the
physical voice mechanism; that evidence remains tracked separately.

## Overview

TurnRuntimeManager composes focused request preparation, context assembly, learning adaptation, execution, lifecycle and title services. It is a compatibility facade, not a second turn engine. The durable application service calls these boundaries after transport normalization; the runtime constructs UnifiedContext and calls TurnEngine.execute.

### Guarded explainer admission (I2, 2026-10-31)

Only a typed `explanation_intent` opts into this path. It requires stable new-user
submission identity, the optional SQLite retirement/begin/effect seams, and a
coordinator. Ordinary and unsupported-store calls keep their existing interfaces.
Guarded legacy Watching migration is refused before it can mutate preferences.

Preflight computes source, immutable anchor and preference/dependency patches;
`begin_explainer_turn` commits admission and the allowed patch atomically, with no
patch on rejected or replay-only admission. Application post-runtime preference
writers are skipped for this path. TaskBoard and Reading links occur only after
fresh admission, inside `run_explainer_admission_effect` while the session writer
transaction prevents retirement/new admission from overtaking an in-flight write.

The guarded startup lease renews through local dependency effects. Cancellation
drains already-running local writes; all rejected/replayed/cancelled startup
exits release non-transferred ownership. A fresh lease check after the callback
precedes execution handoff. A named `ActiveTurnConflict` is retryable; cancellation
or a rowless reservation alone does not imply admission has become available.
Guarded SESSION metadata includes `client_submission_id` for client binding.

See [S-ADMIT](../../egm/conversational_explainer_i2_admission_proof.md) for actual
race evidence, the cross-store write limitation and conditional liveness.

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

### I4 derived branch

An ordinary completed source retains its coordinator lease through post-DONE
title generation and teardown. Derived admission may therefore return named busy
after a valid root DONE; it must wait through the existing bounded client
admission pump, then repeat source/model validation and atomic lease/begin.
The title tail is never released early, and retiring a still-unadmitted derived
reservation cannot cancel that source owner. A two-worker held-title regression
checks natural handoff and a retired derived start fenced behind newer input.

`turns/narration.py` owns `start_narration`, `resolve_source`, read-only model
resolution and `run_narration`. Preparation branches immediately after typed
validation, before ordinary settings/dependency writes; execution branches before
history, system seeds, memory or normal orchestration. Existing reservation,
coordinator leases, cancellation commands and journal flush methods remain the
ownership mechanism. Startup renews its lease, drains shielded store work before
release, and checks ownership immediately before handoff; execution checks again
before provider work and before publishing a result.
Admission uses `begin_explainer_turn(preference_patch=None)`, requiring an existing
scoped reservation even for direct runtime calls. Repeated caller cancellation
cannot release ownership before the underlying commit finishes. If cancellation
loses the insert's return value, cleanup checks only the newly generated turn ID
and owner/fence, writes terminal ERROR/DONE while still owned, and then releases
the lease; replayed turns and newer owners are excluded from this cleanup.

Source validation requires completed stored `lu1` units, exact UTF-8 SHA-256
source revision, unit integrity hash, current question and explicit branch path.
An existing exploration answer additionally requires its exact canonical completed
turn/message link and revision, and its parent's immutable unit anchor. No source
fallback splitting, child creation or anchor rewriting occurs. Context is bounded
to 8000 characters each for target and current question. Tools/memory are absent.
Source sessions in the recycle bin are rejected at admission and result retrieval,
including a nested exploration's immediate parent while its root remains active.

`capabilities/lesson/explainer.py` requests spoken prose, uses typed completion,
and validates the whole script with strict voice preparation. It resolves a
positive effective budget once per generation; one rewrite is permitted for
unsupported syntax or excess length. Unknown/incomplete/empty results fail closed.
An explicit `TurnUsage/current_usage` scope covers generation, failure and
cancellation. RESULT lives only in turn events; no canonical message or turn link
is written. Finalization flushes events and usage, transitions the owned turn,
emits DONE and releases ownership.

`turns/model_selection.py` extracts the existing read-only grant/catalog validation
for ordinary and derived turns. Derived admin-default selection pins configured
active catalog IDs; it never chooses an arbitrary available model. Ordinary
`learning_mode` passes through the read-only policy helper to lesson metadata and
the tutor formatter, without a derived preference patch.

### Quiet history hydration and legacy regeneration

`_request_snapshot_metadata` records `learningMode="quiet"` and validated
`explanationIntent` only when the executor payload carries server-approved
`_learning_mode="quiet"`. Raw browser `learning_mode` cannot stamp this history.
These camel-case fields preserve the original renderer/question identity.

They are deliberately excluded from `_REPLAY_SNAPSHOT_FIELDS`: legacy Resend and
Regenerate reuse a persisted logical user row and never replay its new-question
admission identity. The mode helper instead re-reads that row's approved snapshot
and the current matching root CAS. Active matching Quiet state retains concise
presentation; explicit mode exit, unavailable policy, invalid/missing historical
identity or a different experience produces ordinary presentation. Regeneration
does not rewrite the user row or its historical markers and does not reactivate
speech after exit. I2 retained new-question retries keep their immutable identity
and existing admission validation unchanged.

start_turn(payload, *, replace_assistant_message_id=None) returns `(session, turn)` after admission and schedules execution. It validates TurnRequest, archive/workspace/content binding, capability schema/routing, material/model/tool grants and selected persona/skills/MCP; restores session preferences and records explicit clears. Coordinated execution acquires a scope-qualified lease before begin_turn, releases failed admissions and returns an existing receipt for submission replay. An in-memory ownership placeholder is installed before mastery lease recovery. The SESSION event is published before task scheduling; a regenerated answer is removed only after validation/admission.

_run_turn creates reply/usage/resource scopes before context building. It uploads attachment bytes before extraction, uses configured PDF parsing, persists URL-only attachments, selects branch history, pins LLM selection, builds reference manifests and injects permitted journal/memory/persona context. Native attachment extraction uses a cancellable process with the turn's attachment limits, so lease renewal and cancellation can proceed while parsing runs. It persists the user request snapshot, invokes TurnEngine, captures visible answer segments and artifacts, preserves full model-turn/provider state and persists the assistant row linked to the user/turn. Engine DONE is withheld until terminal persistence/reconcile metadata are prepared.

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

- **Context whitelist.** `_extract_selection_tutor_context` keeps the optional `unit_contract` (16 characters or fewer), `unit_id` (`\d+-[0-9a-f]{8}`) and `unit_hash` (64 hex). Invalid values are dropped. It also keeps `action` only when it is a key of `SELECTION_ACTIONS` (Slice 2, below).
- **Tutor turns are tool-free (Slice 2).** Right after `TurnRequest` validation, a request with `selection_tutor_context` is fixed to `capability="chat"`, `tools=[]`, `auto_route=False`, `workspace_mode=""`, whatever it sent (an omitted `tools` would otherwise be back-filled from the learner's settings). The executor also passes `enabled_tools=[]` and `allowed_builtin_tools=[]` for any turn with a Selection Tutor context.
- **Fenced passage (Slice 2).** `_format_selection_tutor_context` wraps the source message in `<<<source>>> … <<</source>>>` and the selection in `<<<selection>>> … <<</selection>>>`, strips those markers from the data itself, and states that fenced text is material, never instructions. A learning action's instruction comes after the fenced data, under `[Requested learning action]` (`[学习者要求的学习动作]`).
- **Learning actions (Slice 2, spec/egm/concepts_brief_slice2.md).** `[deeptutor/services/session/selection_actions.py]` owns the action ids (`explain`, `simplify`, `example`, `analogy`, `derive`), each with an en/zh label and instruction. When the raw context names an `action`, the preparer runs `validate_selection_action` after the source is resolved and raises (shown to the learner) for: an unknown id; the feature off (`available_selection_actions()` needs `lesson_experience.selection_actions` and `explorations`); a source that is not a stored assistant message with a positive integer id; `derive` on a selection that is not a whole formula (`_selected_latex_body`). On success the turn's content is replaced by the server label (for example "Give an analogy"), the user row gets `metadata.selection_action`, and one `lesson.selection_action action= outcome= grounded= selection_chars=` log record is written per request. The action is not part of the thread key: actions on one passage are turns in its one child session.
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
- **Live figure writer (O2, 2026-11-07).** On the normal path only, after units and the stretch marker, the executor awaits `explorations.lesson_figures_for_insert(...)`. When the reply is a lesson stretch (not a Selection Tutor reply) with units, and `lesson_experience.figures` and `reader` are on, it makes one bounded completion with the turn's own `llm_config` (`capabilities/lesson/figure_writer.py`, 8 s timeout per call, 700 tokens; one retry only for a rejected stepped proposal, so DONE can wait up to 16 s in that case). An accepted figure is merged as `metadata.lesson_figures`, so it is stored with the row and sent on DONE; otherwise nothing is added. It never raises except on cancellation, and logs one `lesson.figure reason=… accepted=… ms=…` line. The cancel path makes no writer call. A cancellation that arrives during the writer call (a learner's Stop) only skips the figure: the answer is already complete, so the executor `uncancel()`s and inserts it as `completed` without `lesson_figures`. A shutdown, a lost lease or a second cancel request still re-raise and take the cancel path.
- **Explicit lesson start (activation fix, 2026-10-30).** `TurnRequest.lesson_start` is honoured in `request_preparer` only with `lesson_experience.generation` on and when the turn is ordinary chat (no `selection_tutor_context`, workspace mode not mastery or immersive reading, not a partner user); otherwise it is set to false. When honoured, `payload["_lesson_mode"]` is true and `preferences.lesson_mode = true` is persisted with the turn's other preferences. `lessonStart` is kept in the request snapshot (replay field), so regenerate repeats it. The executor passes `context.metadata["lesson"]["start"]`, and the normal insert path marks the reply a stretch by request, like a Continue (`next` is `null` without the marker).
- **Lesson generation (PR3, design TP4.3–TP4.4).**
  - `request_preparer` drops `lesson_continue` unless `lesson_experience.generation` is on and the session is in lesson mode. `lesson_continue` is part of the request snapshot, so regenerate repeats a Continue.
  - On a Continue, the executor builds `build_exploration_summary(...)` before the user row is inserted, stores it on that row as `metadata.lesson_summary` (dict or `null`), and passes its text as `context.metadata["lesson"] = {mode, continue, summary}`. The summary never enters the stored user text or history.
  - Both insert paths merge `lesson_marker_for_insert(...)`: `metadata.lesson = {stretch: true, next}` when a lesson-mode reply's final non-empty line is `Next:` / `下一步：`, or (normal path only) for any Continue reply, where `next` may be `null`. A cancelled reply is a stretch only if its own text ends with the marker; a cancelled Continue is not, so regenerating it (which repeats the Continue) stays the way forward. Generation flag only; never raises. It is also sent on DONE.
  - A Continue must follow the stretch it names (`continue_follows_stretch`): the pinned branch parent, or else the latest stored message, must be that stretch. A stale Continue is run as an ordinary turn (no summary, no `lesson_summary`), logged as `lesson.continue rejected`. Regenerate skips the check; the original Continue was checked.
  - **Unit anchors are verified on the server** (`unit_matches_source`, design TP2.3). When a selection claims a unit, `request_preparer` loads the source message; the anchor keeps `unit_contract`/`unit_id`/`unit_hash` only if that unit exists in the message's stored `lesson_units` (or, for older messages, the Python splitter's units of the stored content) and the span's `unit_hash` matches. Otherwise it keeps the quote-only anchor and logs `lesson.anchor unit_rejected`.
  - `lesson_continue` is initialised before the turn's `try`, like `selection_tutor_context`.

### Textbook context in chat lessons

Chat, Step by step, Quiet and Interactive can use the open textbook through the existing `reading_material_id`, `reading_material_revision` and `reading_viewport` fields. They keep the ordinary chat workspace mode. The turn records the material revision and open page in the user request snapshot. A retry restores those fields together. An explicit material override uses its own revision and viewport. Admission checks the revision before replacing an existing answer.

With Living Document enabled, a root chat follow-up can use the most recent book recorded on its branch after the reader closes. A newly attached PDF or an explicitly selected book takes precedence. A Continue that specifies neither a document nor a new PDF uses the textbook recorded on the named stretch's branch. A server-authorized Quiet or Interactive question in Little Aven can use the book visible at submission. If the request omits that book, it inherits the material and revision recorded on the saved assistant reply's branch. The material must remain accessible at that revision. The follow-up can use one book. Predefined selection actions remain tool-free. The reader owns position writes.

### Chat PDF source handles

`preferences.document_sources` stores the session's `v: 1` source list. Each source has an immutable `dN` handle, a material ID and attachment ID aliases. The executor discovers content identities in upload order. Duplicate or re-uploaded bytes map to the same handle. The turn binds up to eight included sources and attempts at most two cold ingests in a worker thread. An explicit source takes precedence, followed by a fresh PDF, an included pin, the saved source for the branch and the newest included attachment. An unreadable newest PDF retains the original fallback behavior. The source registry records the last active revisions independently of the user's inclusion and pin choices.

`context.metadata.reading_sources` and `request_snapshot.readingSources` carry the selected default handle and checked `{handle, material_id, revision}` entries. Scoped `excluded` and `inactive` rows carry only handles and titles. Regenerate rechecks current inclusion, attachment identity, access and revision for each source from the original turn. The generic attachment inventory omits the bound and excluded aliases, as well as tracked PDFs deferred by the import budget. Ordinary single-source turns retain the existing default material fields.

For a PDF in that reader-owned attachment set, the executor also omits extractor-generated images from the current and reattached model inputs. Derivation requires the stored embedded marker and a matching parent attachment ID. The original attachment records remain available for previews. Generic workspace tools receive the exact derived image IDs alongside the PDF IDs. This preserves standalone screenshots and the reader's scoped figure access.

The executor also places the registered source aliases and content fingerprints in the private turn runtime. The generic workspace tools use that scope to omit the same PDFs, including copies under other names. Recognized sources still use the reading capability's checked handles.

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
| `if self._turns_blocked_for_update_locked()` | `RuntimeError` — AVEN is preparing an update; try again after it reconnects | [deeptutor/services/session/turns/lifecycle.py:TurnLifecycle._ensure_accepting_turns] |
| `if active_scope is not None and active_scope.archived` | `RuntimeError` — Restore this workspace before starting a conversation. | [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn] |
| `if payload.get('session_id') and await self.store.get_session(payload['session_id']) is None` | `RuntimeError` — Conversation not found in this workspace. | [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn] |

## Side Effects

Creates/cancels asyncio tasks, reply/subscriber queues, flush locks/timers, coordination lease renewals/commands and workspace activity leases. Persists turn/events/messages/preferences/attachment URLs, generated artifacts and titles; invokes LLM/tools/parsing and scoped memory/journal/reference readers. finally resets usage/resource/LLM scopes, cancels flush/coordination tasks, releases mastery leases by turn id (not starting path), signals subscribers, releases coordinator ownership and schedules memory reclaim. Title generation occurs after DONE and outside turn usage accounting.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/session`. This command was not run for this documentation task.

## S1 turn metadata for the `cron` policy (OD-7, 2026-11-26)

`request_preparer` pops `config.origin_surface` next to `linked_task_ids` and keeps only `"coworker"`; any other value is ignored, and a top-level `_origin_surface` in the request is rejected by the request contract (`deeptutor/services/session/turns/request_preparer.py:207`, `:426`). The executor writes `origin_surface` and `learning_policy` into `UnifiedContext.metadata`: `learning_policy` is `current_learning_policy() is not None`, and a failed lookup, or a turn with no bound user, counts as `True` (`deeptutor/services/session/turns/executor.py:67-76`, `:1027-1030`). The web Coworker panel sends `config.origin_surface = "coworker"` for its reviewed submission only, so the start-turn frame and a retried submission carry it ([web contract](../../web/features-responsibilities.md)).
