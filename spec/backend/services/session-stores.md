# services/session-stores

SQLite reads the session header, messages and active turns for one session detail response in a single read transaction. A concurrent turn completion therefore appears consistently across the whole response, including when the browser reloads after receiving the final event.

## Interactive continuation persistence boundary (2026-11-02)

The existing checkpoint model already accepts Interactive; this continuation adds
no database schema, microphone permission, raw audio or separate conversation
store. Transient onset/source identity precedes the final immutable I2 question.
SQLite retirement fences remain authoritative: one submission has one stable
retirement identity. Client observations defer to I2 for ledger-owned submissions,
including uncertain admission, instead of issuing a competing retirement UUID.

### I4 optional checkpoint delivery evidence

Legacy six-field narration identities retain the same serialized form. Optional
`speechReceipt` and `wholeDelivery` carry bounded exact narration/target/script
identities and current-attempt zero-start, natural-end, unskipped coverage.
Receiptless or mismatched whole-delivery claims are rejected. Null optional
fields are omitted so old checkpoint round trips do not acquire new fields.
Storage remains restoration information: source/result/receipt verification is
required before skipping completed material, with no mastery or authorization
claim and no raw media or word cursor persisted.

## Overview

I4 derived turns use the existing immutable capability `explanation_narration`.
Session/list/search projections exclude this capability when selecting status,
active turn and visible capability. Session detail filters derived active rows,
and orphaned failed-turn projection excludes derived failures. Internal ownership
enumeration still sees every turn for cancellation/recovery/deletion. These
filters remain active with feature flags disabled; no new conversation store or
schema table was introduced.
SQLite session details include nullable `deleted_at`, allowing source-validation
callers to reject recycled sessions even though detail lookup still returns them.

SessionRepository, TurnRepository and MessageRepository define backend-neutral async storage shapes. SQLite and PocketBase implement durable sessions, turn state/events and branchable messages; SQLite also owns question-bank/assessment/practice-adjacent persistence. StoreScope identifies backend/resource/owner and prevents cache reuse across identities.

## Key files

Every source file owned by this contract is listed below; nested packages are included. Paths are repository-relative.

| File | Source role |
| --- | --- |
| `deeptutor/services/session/legacy_migration.py` | Idempotent migration of the removed v1 JSON chat session store. |
| `deeptutor/services/session/learning_experience.py` | Bounded checkpoint DTOs and typed CAS conflict. |
| `deeptutor/services/session/pocketbase_store.py` | PocketBase-backed session store. |
| `deeptutor/services/session/protocol.py` | Structural protocol for session stores. |
| `deeptutor/services/session/scope.py` | Stable process-local identity for session stores and turn runtimes. |
| `deeptutor/services/session/search.py` | Shared result shaping for literal conversation-history search. |
| `deeptutor/services/session/sqlite_store.py` | SQLite-backed unified chat session store. |
| `deeptutor/services/session/workspace_preferences.py` | Canonical workspace ownership stored on chat sessions. |

## Interface

### Protected learning-experience checkpoint (I3, 2026-10-31)

SQLite implements the optional `LearningExperienceStore.compare_and_swap_learning_experience(session_id, expected_revision, checkpoint)` protocol. In one `BEGIN IMMEDIATE`, it reads the live session preferences, checks current workspace and recycle-bin state, validates the existing checkpoint and expected revision, replaces only `learning_experience`, and commits. Absence means revision zero; accepted writes begin at one and increment. A stale write raises `CheckpointConflict(current_revision)` without mutation. An unknown, malformed or exhausted existing checkpoint fails closed with `current_revision=None`; it is never reinterpreted as an absent object. Missing/out-of-scope/recycled sessions raise `KeyError`. This is restoration information, not an ownership lease, delivery receipt or mastery record.

The strict version-one object is `{v,revision,mode,experience_id,batch,return_unit,units}`. Audio modes are `quiet` and `interactive`; an explicit exit writes mode `default` with null batch/return and empty units through the same CAS. A prebatch audio selection can also have no batch/units. Nested batch/target/narration identities match the coordinator's camel-case values. Units contain Home targets only, one of `not_started|started|completed|uncertain`, and nullable narration identity; unit order must match the unique displayed batch IDs. The return key must be in that batch. Limits: 128 units, 64 KiB canonical UTF-8 JSON, 100-character experience/session/turn IDs, 512-character remaining identities, and safe integer revisions. Extra fields, raw audio, playing state and word cursors are rejected. Persisted completed claims remain untrusted until current source and delivery evidence are independently verified; I3 creates no I4 receipts.

`learning_experience` is reserved: generic preference patches cannot create, clear or restore it. The ordinary update and guarded-admission merge use current preferences inside the writer transaction. Workspace migration and import-attribution backfill acquire the same SQLite writer lock before reading; backfill re-reads the row even when its caller supplied an old snapshot. Fresh imports strip incoming checkpoints. These cross-instance guarantees rely on SQLite locking rather than one store's asyncio lock. All unrelated current preference fields survive these namespace updates, including unknown future checkpoint versions during generic writes. No parallel conversation database is introduced; PocketBase does not advertise checkpoint CAS.

Real-DB proofs are in `tests/services/session/test_explainer_checkpoint.py`: concurrent CAS, stale snapshot/generic/migration/import writers, failed-write rollback/recovery, unknown version, explicit exit and workspace binding. Source/return behavior and stale intent callbacks are covered in the web coordinator/client tests; real narration receipt and media proof remain I4 work.

SessionStoreProtocol retains legacy create_turn/update_turn_status/append_turn_event/get_turn_events aliases alongside begin_turn/transition_turn/append_events/get_events. SQLite runs blocking work through its execution helper and serializes admission with BEGIN IMMEDIATE plus active-turn uniqueness. reserve_submission binds client_submission_id, request digest, workspace and session atomically; replace_submission fences a delayed unadmitted request and reserves its replacement. PocketBase uses an admin-authenticated shared HTTP client and applies owner/workspace filters to every session lookup. Provider-created stores capture workspace identity and reject a different current account. Message ids remain opaque int|string at shared boundaries.

The following selectors identify implementation owners. Signatures retain source defaults and annotations; class entries identify construction/value boundaries.

- `LegacyMigrationError` (RuntimeError) — [deeptutor/services/session/legacy_migration.py:LegacyMigrationError]. Raised when v2 cannot safely archive every legacy chat.
- `LegacyMigrationReport` — [deeptutor/services/session/legacy_migration.py:LegacyMigrationReport].
- `LegacyChatSessionMigrator` — [deeptutor/services/session/legacy_migration.py:LegacyChatSessionMigrator].
- `LegacyChatSessionMigrator.__init__(self, repository: SessionRepository, source: Path, archive_root: Path) -> None` — [deeptutor/services/session/legacy_migration.py:LegacyChatSessionMigrator.__init__].
- `async migrate_all_legacy_chat_scopes(*, dry_run: bool=False) -> list[dict[str, Any]]` — [deeptutor/services/session/legacy_migration.py:migrate_all_legacy_chat_scopes]. Migrate the removed JSON store for admin and every local user scope.
- `PocketBaseSessionStore` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore]. PocketBase-backed implementation of SessionStoreProtocol.
- `PocketBaseSessionStore.__init__(self) -> None` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.__init__].
- `async PocketBaseSessionStore.close(self) -> None` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.close]. Prevent lifecycle owners from retaining an already-closed store.
- `async PocketBaseSessionStore.get_session(self, session_id: str) -> dict[str, Any] | None` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.get_session].
- `async PocketBaseSessionStore.get_messages_for_context(self, session_id: str, leaf_message_id: int | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.get_messages_for_context].
- `async PocketBaseSessionStore.begin_turn(self, session_id: str, capability: str='', *, turn_id: str | None=None, owner_id: str='', fencing_token: int=0) -> dict[str, Any]` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.begin_turn].
- `async PocketBaseSessionStore.get_turn(self, turn_id: str) -> dict[str, Any] | None` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.get_turn].
- `async PocketBaseSessionStore.transition_turn(self, turn_id: str, status: str, *, expected_status: str | None=None, fencing_token: int | None=None, error: str='', failure_code: str='', retryable: bool=False) -> bool` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.transition_turn].
- `async PocketBaseSessionStore.get_message_trace(self, session_id: str, message_id: int | str, after_seq: int=0, limit: int | None=None) -> dict[str, Any] | None` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.get_message_trace].
- `async PocketBaseSessionStore.append_events(self, turn_id: str, events: list[dict[str, Any]], *, fencing_token: int | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.append_events]. Idempotently persist a batch before the caller can publish DONE.
- `async PocketBaseSessionStore.get_events(self, turn_id: str, after_seq: int=0) -> list[dict[str, Any]]` — [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.get_events].
- `ActiveTurnConflict` (RuntimeError) — [deeptutor/services/session/protocol.py:ActiveTurnConflict]. A session already owns a turn that has not reached a terminal state.
- `ActiveTurnConflict.__init__(self, message: str, *, turn_id: str='') -> None` — [deeptutor/services/session/protocol.py:ActiveTurnConflict.__init__].
- `ExplainerAdmissionStore` (Protocol) — [deeptutor/services/session/protocol.py:ExplainerAdmissionStore]. Optional atomic submission retirement and guarded admission; separate from SessionStoreProtocol.
- `SessionRepository` (Protocol) — [deeptutor/services/session/protocol.py:SessionRepository].
- `async SessionRepository.get_session(self, session_id: str) -> dict[str, Any] | None` — [deeptutor/services/session/protocol.py:SessionRepository.get_session].
- `TurnRepository` (Protocol) — [deeptutor/services/session/protocol.py:TurnRepository].
- `async TurnRepository.begin_turn(self, session_id: str, capability: str='', *, turn_id: str | None=None, owner_id: str='', fencing_token: int=0) -> dict[str, Any]` — [deeptutor/services/session/protocol.py:TurnRepository.begin_turn].
- `async TurnRepository.get_turn(self, turn_id: str) -> dict[str, Any] | None` — [deeptutor/services/session/protocol.py:TurnRepository.get_turn].
- `async TurnRepository.transition_turn(self, turn_id: str, status: str, *, expected_status: str | None=None, fencing_token: int | None=None, error: str='', failure_code: str='', retryable: bool=False) -> bool` — [deeptutor/services/session/protocol.py:TurnRepository.transition_turn].
- `async TurnRepository.append_events(self, turn_id: str, events: list[dict[str, Any]], *, fencing_token: int | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/protocol.py:TurnRepository.append_events].
- `async TurnRepository.get_events(self, turn_id: str, after_seq: int=0) -> list[dict[str, Any]]` — [deeptutor/services/session/protocol.py:TurnRepository.get_events].
- `MessageRepository` (Protocol) — [deeptutor/services/session/protocol.py:MessageRepository].
- `SessionStoreProtocol` (SessionRepository, TurnRepository, MessageRepository, Protocol) — [deeptutor/services/session/protocol.py:SessionStoreProtocol].
- `async SessionStoreProtocol.get_session(self, session_id: str) -> dict[str, Any] | None` — [deeptutor/services/session/protocol.py:SessionStoreProtocol.get_session].
- `async SessionStoreProtocol.get_turn(self, turn_id: str) -> dict[str, Any] | None` — [deeptutor/services/session/protocol.py:SessionStoreProtocol.get_turn].
- `async SessionStoreProtocol.get_message_trace(self, session_id: str, message_id: int | str, after_seq: int=0, limit: int | None=None) -> dict[str, Any] | None` — [deeptutor/services/session/protocol.py:SessionStoreProtocol.get_message_trace].
- `async SessionStoreProtocol.get_messages_for_context(self, session_id: str, leaf_message_id: int | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/protocol.py:SessionStoreProtocol.get_messages_for_context].
- `StoreScope` — [deeptutor/services/session/scope.py:StoreScope]. A storage backend as seen by one authenticated workspace owner.
- `current_owner_id() -> str` — [deeptutor/services/session/scope.py:current_owner_id].
- `pocketbase_scope(url: str) -> StoreScope` — [deeptutor/services/session/scope.py:pocketbase_scope].
- `store_scope(store: Any) -> StoreScope` — [deeptutor/services/session/scope.py:store_scope].
- `normalize_search_query(value: str) -> str` — [deeptutor/services/session/search.py:normalize_search_query]. Trim and bound a user-entered literal history query.
- `bounded_search_excerpt(content: str, query: str) -> str` — [deeptutor/services/session/search.py:bounded_search_excerpt]. Return a short plain-text window around the first literal match.
- `make_imported_session_id(source: str, external_id: str) -> str` — [deeptutor/services/session/sqlite_store.py:make_imported_session_id]. Build a deterministic, dedup-friendly id for an imported conversation.
- `TurnRecord` — [deeptutor/services/session/sqlite_store.py:TurnRecord].
- `QuestionBankQuery` — [deeptutor/services/session/sqlite_store.py:QuestionBankQuery]. One question-bank listing request.
- `SQLiteSessionStore` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore]. Persist unified chat sessions and messages in a SQLite database.
- `SQLiteSessionStore.__init__(self, db_path: Path | None=None) -> None` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.__init__].
- `async SQLiteSessionStore.reserve_submission(self, submission_id: str, digest: str, session_id: str | None=None) -> str` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.reserve_submission].
- `async SQLiteSessionStore.retire_submission(self, submission_id: str, retirement_id: str, session_id: str | None=None) -> dict[str, Any]` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.retire_submission]. Returns the bound `session_id` and nullable `turn_id`; no lease-release assertion.
- `async SQLiteSessionStore.replace_submission(self, original_id: str, replacement_id: str, digest: str, session_id: str | None=None) -> dict[str, Any]` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.replace_submission].
- `async SQLiteSessionStore.get_session(self, session_id: str) -> dict[str, Any] | None` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.get_session].
- `async SQLiteSessionStore.begin_turn(self, session_id: str, capability: str='', *, turn_id: str | None=None, owner_id: str='', fencing_token: int=0, submission_id: str | None=None) -> dict[str, Any]` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.begin_turn].
- `async SQLiteSessionStore.begin_explainer_turn(self, session_id: str, capability: str='', *, turn_id: str | None=None, owner_id: str='', fencing_token: int=0, submission_id: str, preference_patch: dict[str, Any] | None=None) -> dict[str, Any]` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.begin_explainer_turn]. Atomically admits a scoped reserved submission and commits its computed preference patch.
- `async SQLiteSessionStore.run_explainer_admission_effect(self, session_id: str, *, submission_id: str, turn_id: str, owner_id: str, fencing_token: int, effect: Callable[[], None]) -> None` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.run_explainer_admission_effect]. Holds the session writer transaction through bounded synchronous local dependency writes, validating the active admitted identity first.
- `async SQLiteSessionStore.get_turn(self, turn_id: str) -> dict[str, Any] | None` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.get_turn].
- `async SQLiteSessionStore.transition_turn(self, turn_id: str, status: str, *, expected_status: str | None=None, fencing_token: int | None=None, error: str='', failure_code: str='', retryable: bool=False) -> bool` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.transition_turn].
- `async SQLiteSessionStore.append_events(self, turn_id: str, events: list[dict[str, Any]], *, fencing_token: int | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.append_events].
- `async SQLiteSessionStore.get_events(self, turn_id: str, after_seq: int=0) -> list[dict[str, Any]]` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.get_events].
- `async SQLiteSessionStore.get_message_trace(self, session_id: str, message_id: int | str, after_seq: int=0, limit: int | None=None) -> dict[str, Any] | None` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.get_message_trace].
- `async SQLiteSessionStore.get_messages_for_context(self, session_id: str, leaf_message_id: int | None=None) -> list[dict[str, Any]]` — [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.get_messages_for_context].
- `get_sqlite_session_store() -> SQLiteSessionStore` — [deeptutor/services/session/sqlite_store.py:get_sqlite_session_store].
- `get_sqlite_session_store_for(path_service: Any) -> SQLiteSessionStore` — [deeptutor/services/session/sqlite_store.py:get_sqlite_session_store_for]. Store for an explicit path service (a scope other than the current one).
- `upgrade_workspace_preferences(value: Any) -> dict[str, Any]` — [deeptutor/services/session/workspace_preferences.py:upgrade_workspace_preferences]. Return preferences with an unambiguous legacy workspace made explicit.


### Data shapes

- [deeptutor/services/session/legacy_migration.py:LegacyMigrationReport]: `source: str`; `source_hash: str = ''`; `imported: int = 0`; `skipped: int = 0`; `failed: int = 0`; `messages: int = 0`; `archived_to: str = ''`; `errors: list[str] = field(default_factory=list)`.
- [deeptutor/services/session/scope.py:StoreScope]: `backend: str`; `resource: str`; `owner_id: str`.
- [deeptutor/services/session/sqlite_store.py:TurnRecord]: `id: str`; `session_id: str`; `capability: str`; `status: str`; `error: str`; `created_at: float`; `updated_at: float`; `finished_at: float | None`; `last_seq: int = 0`; `owner_id: str = ''`; `fencing_token: int = 0`; `state_version: int = 1`; `failure_code: str = ''`; `retryable: bool = False`; `assistant_message_id: int | None = None`.
- [deeptutor/services/session/sqlite_store.py:QuestionBankQuery]: `category_id: int | None = None`; `uncategorized: bool = False`; `mistakes_only: bool = False`; `bookmarked: bool | None = None`; `is_correct: bool | None = None`; `source: str = ''`; `material_id: str = ''`; `section_id: str = ''`; `assessment_type: str = ''`; `result: str = ''`; `mastery_path_id: str = ''`; `knowledge_point_id: str = ''`; `resolved: bool | None = None`; `score_trend: str = ''`; `search: str = ''`; `session_id: str | None = None`; `session_ids: Sequence[str] | None = None`; `sort: str = 'recent'`; `limit: int = 50`; `offset: int = 0`.


### Optional admission capability

`reserve_submission`, `replace_submission` and submission-aware begin/create arguments are concrete SQLite extensions, not members of SessionStoreProtocol. PocketBaseSessionStore does not implement reserve/replace and its begin_turn does not accept submission_id. Request preparation checks for a callable reserve_submission before forwarding submission kwargs, so the SQLite submission replay/replace guarantee must not be generalized to PocketBase [deeptutor/services/session/protocol.py:TurnRepository.begin_turn], [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.reserve_submission], [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.replace_submission], [deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.begin_turn], [deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn].

`ExplainerAdmissionStore` declares optional `retire_submission`, `begin_explainer_turn` and `run_explainer_admission_effect` APIs. SQLite implements these using existing storage and `BEGIN IMMEDIATE`; PocketBase does not advertise this guarantee. Retirement validates the current workspace and any supplied session binding before creating an empty reserved session or recording `superseded_by='retired:'+retirement_id`. Repeating the same retirement returns the same binding; another retirement or edit fence conflicts. Retirement preserves an admitted turn and branch history and never follows an edit replacement. Its nullable turn receipt distinguishes unadmitted fencing from execution settlement; the application checks terminal status and the existing turn-id lease API.

The admitted-effect gate holds the session writer lock across local TaskBoard and
Reading callbacks, validating session/submission/turn/owner/token and no retirement
fence before invoking them. Replacement retirement/admission cannot overtake an
already-running callback even if its coordinator lease expires. Callbacks must be
bounded synchronous local writes and must not recursively access the session DB.
Separate dependency-store commits are not transactionally rolled back with the
session DB; the guarantee is ordering before newer admission. A blocked local
writer can delay replacement, so unconditional liveness is not claimed.

Legacy replacement ids share the fence namespace. If a matching retirement marker also names another actual submission reservation, retirement rejects the ambiguous provenance without following that reservation. A colliding later id can therefore make a repeated retirement fail closed; the format alone cannot prove which operation created the fence.

Guarded begin requires an existing reservation, validates its workspace/session/fence, then inserts the turn, binds the reservation and merges the computed preference patch in the same transaction. Rejected or running/completed replay admission applies no patch. The transaction-aware merge preserves an already-bound exploration anchor and unions historical workspace dependencies with current and incoming selections using the current stored preferences. `preference_patch=None` applies no preference write. Ordinary reserve/begin/create signatures and replay/retry behavior remain intact; checkpoint CAS is a separate capability.

`tests/services/session/test_explainer_retirement.py` exercises two independent store instances, sessionless first-send retirement, compatible/conflicting fences, preservation of admitted history, a pre-begin acquired lease followed by a late fenced admission, replay and busy rejection without preference writes, scope/session rejection without tombstone leakage, current dependency merging and rollback on preference-write failure.

### Exploration children (PR1, spec/egm/design_draft.md TP3.2)

- `async list_child_sessions(parent_session_id: str) -> list[dict]` is on `SessionStoreProtocol`, `[deeptutor/services/session/sqlite_store.py:SQLiteSessionStore.list_child_sessions]` and `[deeptutor/services/session/pocketbase_store.py:PocketBaseSessionStore.list_child_sessions]`.
  - It returns the direct children, where `preferences.parent_session_id` equals the parent.
  - The rows are session summaries, newest first, capped at 500.
  - SQLite filters with `json_extract` within `_WHERE_NATIVE`. PocketBase filters on `preferences_json.parent_session_id` and returns `[]` on error.

## Depends on / used by

- Direct internal import boundaries: `deeptutor.core.assessment`, `deeptutor.multi_user.context`, `deeptutor.multi_user.identity`, `deeptutor.multi_user.models`, `deeptutor.multi_user.paths`, `deeptutor.services.file_io`, `deeptutor.services.path_service`, `deeptutor.services.pocketbase_client`, `deeptutor.services.practice.storage`, `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.models`, `deeptutor.utils.secret_files`.
- Observed consumers (static absolute imports): `deeptutor/app/container.py`, `deeptutor/app/service.py`, `deeptutor/book/inputs.py`, `deeptutor/learning/assessment.py`, `deeptutor/learning/navigation.py`, `deeptutor/learning/topic_materials.py`, `deeptutor/services/chat_hints.py`, `deeptutor/services/courses_state.py`, `deeptutor/services/doctor.py`, `deeptutor/services/mastery_hints.py`, `deeptutor/services/reading_hints.py`, `deeptutor/tools/question_bank.py`, `deeptutor/agents/_shared/tool_composition.py`, `deeptutor/agents/loop/agent_loop.py`, `deeptutor/agents/loop/context_budget.py`, `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/history.py`, `deeptutor/api/routers/book.py`, `deeptutor/api/routers/courses.py`, `deeptutor/api/routers/dashboard.py`, `deeptutor/api/routers/imports.py`, `deeptutor/api/routers/mastery_path.py`, `deeptutor/api/routers/practice.py`, `deeptutor/api/routers/question_notebook.py`, `deeptutor/api/routers/reading.py`, `deeptutor/api/routers/reading_extensions.py`, `deeptutor/api/routers/sessions.py`, `deeptutor/api/routers/settings.py`, `deeptutor/api/routers/task_board.py`, `deeptutor/api/routers/workspace.py`, `deeptutor/capabilities/explore_context/explorer.py`, `deeptutor/capabilities/mastery/binding.py`, `deeptutor/capabilities/mastery/history.py`, `deeptutor/capabilities/mastery/memory.py`, `deeptutor/capabilities/mastery/tools.py`, `deeptutor/runtime/coordination/journal.py`, `deeptutor/runtime/coordination/recovery.py`, `deeptutor/services/cron/executor.py`, `deeptutor/services/llm/request_cache.py`, `deeptutor/services/partners/runtime.py`, `deeptutor/services/partners/sessions.py`, `deeptutor/services/session/_turn_runtime_shared.py`, `deeptutor/services/session/source_inventory.py`, `deeptutor/services/session/turn_runtime.py`, `deeptutor/services/workspace/data_migration.py`, `deeptutor/services/workspace/navigation.py`, `deeptutor/services/workspace/session_move.py`, `deeptutor/services/workspace/session_transfer.py`, `deeptutor/services/llm/provider_core/anthropic_provider.py`, `deeptutor/services/llm/provider_core/openai_compat_provider.py`, `deeptutor/services/session/turns/context_assembler.py`, `deeptutor/services/session/turns/executor.py`, `deeptutor/services/session/turns/learning_adapter.py`, `deeptutor/services/session/turns/lifecycle.py`, `deeptutor/services/session/turns/request_preparer.py`, `deeptutor/services/session/turns/title_service.py`, `deeptutor/services/llm/provider_core/openai_responses/converters.py`.

## Invariants

SQLite merges the chat source inclusion map and per-book bookmarks in the existing preference update transaction. The executor's registry patch leaves both maps and the user's pin intact. Removing a pin checks that the targeted handle is still the pinned handle. PocketBase merges the latest preferences under its process lock for these updates.

- Active states are queued/running/waiting_input; terminal states completed/failed/cancelled. Admission refuses another active row and terminal state cannot change into a different state [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._begin_turn_sync], [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._transition_turn_sync].
- Transition compares expected state/fencing token when supplied and increments state_version; stale event fencing fails [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._transition_turn_sync], [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._append_turn_events_sync].
- Events are ordered per turn; supplied positive seq is retained, otherwise allocated. An identical existing seq reuses its stored timestamp; differing event payload at the same seq fails the batch [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._append_turn_events_sync].
- Submission ids cannot change digest/workspace/conversation or resurrect deleted sessions. Replaying running/completed submissions returns existing turn; failed/cancelled retries can reuse the original user row [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._reserve_submission_sync], [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._begin_turn_sync].
- An edit requires a fresh replacement id; transcript absence is not proof of non-admission [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._replace_submission_sync].
- Retirement and guarded admission serialize on the same SQLite write boundary. A retired submission cannot admit or apply a preference patch after a newer turn, including when it acquired a coordinator lease before begin; an empty turn-id receipt is not evidence of lease release [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._retire_submission_sync], [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._begin_turn_sync].
- PocketBase owner isolation is query-level, not filesystem-level; captured scope rejects cross-account use [deeptutor/services/session/pocketbase_store.py:_find_session_record], [deeptutor/services/session/pocketbase_store.py:_captured_store_context].
- SQLite isolates scoped database paths; explicit-path stores support Partner learner-facing question banks [deeptutor/services/session/sqlite_store.py:get_sqlite_session_store_for].
- Workspace preference migration distinguishes a missing workspace_mode from an explicit empty value [deeptutor/services/session/workspace_preferences.py:upgrade_workspace_preferences].
- Legacy migration archives only after safe conversion, with a ledger and typed failure rather than dropping unarchived sessions [deeptutor/services/session/legacy_migration.py:LegacyChatSessionMigrator].



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if not isinstance(raw, dict)` | `ValueError` | [deeptutor/services/session/legacy_migration.py:_normalize_session] |
| `if not session_id` | `ValueError` | [deeptutor/services/session/legacy_migration.py:_normalize_session] |
| `if get_current_user().id != self.store_scope.owner_id` | `ValueError` — Session store belongs to another account. | [deeptutor/services/session/pocketbase_store.py:_captured_store_context.call] |
| `if not _VALID_ID.match(value)` | `ValueError` | [deeptutor/services/session/pocketbase_store.py:_validate_id] |
| `if prior is not None; if prior['superseded_by']` | `RuntimeError` — This submission was superseded by an edited message. | [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._reserve_submission_sync] |
| `if prior is not None; if prior['request_digest'] != digest or prior['workspace_id'] != workspace_id` | `RuntimeError` — This submission ID belongs to a different request or workspace. | [deeptutor/services/session/sqlite_store.py:SQLiteSessionStore._reserve_submission_sync] |

## Side Effects

Creates/migrates SQLite schemas/indexes and commits sessions/turns/events/messages/summary/preferences/question-bank rows; reads/writes PocketBase collections over HTTP. Deletes can recycle/restore/hard-delete sessions and associated data. Legacy migration reads old JSON sessions and archives sources. Store factories cache instances by resolved path/scope; closing invalidates lifecycle ownership. Search normalizes/bounds excerpts; full provider replay metadata is private while public traces are compact projections.

## Verification

- Static evidence: owned Python sources were parsed with the standard-library AST; package selectors and file ownership are checked without importing application modules. Runtime behavior and optional-provider compatibility still require executable checks.
- Focused verification target exists: `pytest tests/services/session`. This command was not run for this documentation task.
