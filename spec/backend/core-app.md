# Application service and Python SDK

## Staged Interactive request schema (2026-11-02)

`core/turn_request.py` recognizes the distinct `interactive` literal alongside
`quiet`. Existing explanation-intent/new-submission validation is unchanged.
The inherited app/wire contracts do not duplicate field definitions. Effective
application policy checks current mode flags and store support. Local Interactive
availability follows the owner amendment; physical qualification remains
unmeasured. A schema parse is neither microphone consent nor admission authorization.

## Overview

The application package is the durable adapter boundary shared by WebSocket, CLI and Python SDK. `DeepTutorApp` uses an `ApplicationContainer`; `TurnApplicationService` validates requests, admits and resumes durable turns, replays event cursors and submits cancellation or user-input commands. The container owns scoped stores, runtime instances, coordinator lifecycle, recovery and startup migrations.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/app/__init__.py](../../deeptutor/app/__init__.py) | Public application facades for CLI, Web, and SDK adapters. |
| [deeptutor/app/container.py](../../deeptutor/app/container.py) | Process-level dependency container and scoped runtime registry. |
| [deeptutor/app/contracts.py](../../deeptutor/app/contracts.py) | Public re-exports for backend-owned, adapter-neutral turn contracts. |
| [deeptutor/app/engine.py](../../deeptutor/app/engine.py) | Compatibility re-export for the runtime-owned turn engine. |
| [deeptutor/app/facade.py](../../deeptutor/app/facade.py) | Stable application-layer facade for AVEN entry points. |
| [deeptutor/app/service.py](../../deeptutor/app/service.py) | One application service used by WebSocket, CLI, and Python SDK adapters. |

## Interface

### I4 derived narration (default off)

`start_turn` recognizes the typed `explanation_request` before ordinary
reservation/preferences/dependency writers. It requires an existing scoped
session and stable submission ID with `persist_user_message=false`; it never
creates a conversation. Replay revalidates the originally admitted model grant.

`subscribe_turn(turn_id, after_seq=0, *, execution_kind="conversation")` reads
the stored immutable capability once, excludes mismatched purpose and normalizes
every live/replayed/synthesized event's `metadata.execution_kind`. Derived clients
explicitly subscribe to their known job with `explanation_narration`. Session
subscriptions and active-turn observations remain ordinary. Filtering is not
controlled by feature flags, including worker-loss ERROR/DONE without SESSION.

`get_narration_result(narration_turn_id, *, expected_target_revision,
expected_script_revision)` returns a typed frozen `NarrationResult` only for a
completed derived turn with exactly one admitted SESSION and RESULT. It checks
hashes, role/language/prompt/model binding, fresh source/branch/anchor validity,
current model grants and the current Quiet policy/CAS root before returning.
Strict speech invokes it before and after synthesis.

- `class StoreProvider()` [deeptutor/app/container.py:StoreProvider].
- `get(self) -> SessionStoreProtocol` [deeptutor/app/container.py:StoreProvider.get].
- `class RuntimeRegistry()` [deeptutor/app/container.py:RuntimeRegistry].
- `get(self, store: SessionStoreProtocol) -> TurnRuntimeManager` [deeptutor/app/container.py:RuntimeRegistry.get].
- `class ApplicationContainer()` [deeptutor/app/container.py:ApplicationContainer].
- `async start(self) -> None` [deeptutor/app/container.py:ApplicationContainer.start].
- `get_application_container() -> ApplicationContainer` [deeptutor/app/container.py:get_application_container].
- `set_application_container(container: ApplicationContainer | None) -> None` [deeptutor/app/container.py:set_application_container].
- `class CapabilityAvailability()` [deeptutor/app/facade.py:CapabilityAvailability] — Availability result for optional capabilities.
- `class DeepTutorApp()` [deeptutor/app/facade.py:DeepTutorApp] — Facade around runtime, session, notebook, and capability contracts.
- `async start_turn(self, request: TurnRequest | dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]` [deeptutor/app/facade.py:DeepTutorApp.start_turn].
- `async cancel_turn(self, turn_id: str) -> bool` [deeptutor/app/facade.py:DeepTutorApp.cancel_turn].
- `async submit_user_reply(self, turn_id: str, text: str | None=None, *, answers: list[dict[str, Any]] | None=None) -> bool` [deeptutor/app/facade.py:DeepTutorApp.submit_user_reply] — Deliver the user's reply to a turn paused on ``ask_user``.
- `dumps_json(value: Any) -> str` [deeptutor/app/facade.py:dumps_json].
- `class TurnApplicationService()` [deeptutor/app/service.py:TurnApplicationService].
- `async start_turn(self, payload: TurnRequest | dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]` [deeptutor/app/service.py:TurnApplicationService.start_turn].
- `async subscribe_turn(self, turn_id: str, after_seq: int=0) -> AsyncIterator[dict[str, Any]]` [deeptutor/app/service.py:TurnApplicationService.subscribe_turn].
- `async cancel_turn(self, turn_id: str, *, command_id: str | None=None) -> bool` [deeptutor/app/service.py:TurnApplicationService.cancel_turn].
- `async submit_user_reply(self, turn_id: str, text: str | None=None, *, answers: list[dict[str, Any]] | None=None, command_id: str | None=None) -> bool` [deeptutor/app/service.py:TurnApplicationService.submit_user_reply].

### Complete public application surface

- `[deeptutor/app/facade.py:DeepTutorApp.__init__]`: `DeepTutorApp(*, workspace_id: str | None = None)` stores the optional workspace selection and per-turn workspace map. `_workspace_context` uses an explicit non-None constructor workspace, otherwise the active workspace context; start/stream operations preserve the relevant turn binding rather than assuming the deployment-default workspace.

`[deeptutor/app/facade.py:CapabilityAvailability]` contains `name: str`, `available: bool` and `install_hint: str = ""`. Capability metadata/availability methods return these values; only math_animator probes the optional manim module. `stream_turn` is the SDK durable replay/stream entry with after_seq cursor. Session/notebook/regeneration methods delegate to the same scoped application/store services.

- `[deeptutor/app/facade.py:DeepTutorApp.notebooks]`: `notebooks(self)`.
- `[deeptutor/app/facade.py:DeepTutorApp.resolve_capability]`: `resolve_capability(self, value: str \| None) -> str`.
- `[deeptutor/app/facade.py:DeepTutorApp.get_capability_contracts]`: `get_capability_contracts(self) -> list[dict[str, Any]]`.
- `[deeptutor/app/facade.py:DeepTutorApp.get_capability_contract]`: `get_capability_contract(self, value: str) -> dict[str, Any]`.
- `[deeptutor/app/facade.py:DeepTutorApp.get_capability_availability]`: `get_capability_availability(self, capability: str) -> CapabilityAvailability`.
- `[deeptutor/app/facade.py:DeepTutorApp.stream_turn]`: `async stream_turn(self, turn_id: str, after_seq: int=0) -> AsyncIterator[dict[str, Any]]`.
- `[deeptutor/app/facade.py:DeepTutorApp.regenerate_last_turn]`: `async regenerate_last_turn(self, session_id: str, overrides: dict[str, Any] \| None=None) -> tuple[dict[str, Any], dict[str, Any]]`.
- `[deeptutor/app/facade.py:DeepTutorApp.list_sessions]`: `async list_sessions(self, limit: int=50, offset: int=0) -> list[dict[str, Any]]`.
- `[deeptutor/app/facade.py:DeepTutorApp.get_session]`: `async get_session(self, session_id: str) -> dict[str, Any] \| None`.
- `[deeptutor/app/facade.py:DeepTutorApp.rename_session]`: `async rename_session(self, session_id: str, title: str) -> bool`.
- `[deeptutor/app/facade.py:DeepTutorApp.delete_session]`: `async delete_session(self, session_id: str) -> bool`.
- `[deeptutor/app/facade.py:DeepTutorApp.get_active_turn]`: `async get_active_turn(self, session_id: str) -> dict[str, Any] \| None`.
- `[deeptutor/app/facade.py:DeepTutorApp.list_notebooks]`: `list_notebooks(self) -> list[dict[str, Any]]`.
- `[deeptutor/app/facade.py:DeepTutorApp.create_notebook]`: `create_notebook(self, name: str, description: str='', *, color: str='#3B82F6', icon: str='book') -> dict[str, Any]`.
- `[deeptutor/app/facade.py:DeepTutorApp.get_notebook]`: `get_notebook(self, notebook_id: str) -> dict[str, Any] \| None`.
- `[deeptutor/app/facade.py:DeepTutorApp.add_record]`: `add_record(self, **kwargs: Any) -> dict[str, Any]`.
- `[deeptutor/app/facade.py:DeepTutorApp.update_record]`: `update_record(self, notebook_id: str, record_id: str, **kwargs: Any) -> dict[str, Any] \| None`.
- `[deeptutor/app/facade.py:DeepTutorApp.remove_record]`: `remove_record(self, notebook_id: str, record_id: str) -> bool`.
- `[deeptutor/app/facade.py:DeepTutorApp.get_records_by_references]`: `get_records_by_references(self, notebook_references: list[dict[str, Any]]) -> list[dict[str, Any]]`.
- `[deeptutor/app/container.py:RuntimeRegistry.close]`: `async close(self, *, drain_timeout_seconds: float=60.0) -> None`.
- `[deeptutor/app/container.py:RuntimeRegistry.owner_turn_count]`: `owner_turn_count(self) -> int`.
- `[deeptutor/app/container.py:ApplicationContainer.build]`: `build(cls) -> 'ApplicationContainer'`.
- `[deeptutor/app/container.py:ApplicationContainer.close]`: `async close(self) -> None`.
- `[deeptutor/app/container.py:ApplicationContainer.recover_once]`: `async recover_once(self) -> None`.
- `[deeptutor/app/container.py:ApplicationContainer.migrate_legacy_chat]`: `async migrate_legacy_chat(self, *, dry_run: bool=False) -> dict[str, Any]`.
- `[deeptutor/app/container.py:ApplicationContainer.migrate_all_legacy_chats]`: `async migrate_all_legacy_chats(self, *, dry_run: bool=False) -> list[dict[str, Any]]`.
- `[deeptutor/app/container.py:ApplicationContainer.migrate_all_workspace_preferences]`: `async migrate_all_workspace_preferences(self) -> list[dict[str, Any]]`.
- `[deeptutor/app/container.py:ApplicationContainer.run_startup_data_migrations]`: `async run_startup_data_migrations(self) -> dict[str, list[dict[str, Any]]]`.
- `[deeptutor/app/container.py:ApplicationContainer.runtime_report]`: `async runtime_report(self) -> dict[str, Any]`.
- `[deeptutor/app/service.py:TurnApplicationService.regenerate_last_turn]`: `async regenerate_last_turn(self, session_id: str, overrides: dict[str, Any] \| None=None) -> tuple[dict[str, Any], dict[str, Any]]`.
- `[deeptutor/app/service.py:TurnApplicationService.subscribe_session]`: `async subscribe_session(self, session_id: str, after_seq: int=0) -> AsyncIterator[dict[str, Any]]`.
- `[deeptutor/app/service.py:TurnApplicationService.check_active_turn]`: `async check_active_turn(self, session_id: str) -> dict[str, Any] \| None`.
- `[deeptutor/app/service.py:TurnApplicationService.cancel_turn_and_wait]`: `async cancel_turn_and_wait(self, turn_id: str, *, command_id: str \| None=None, timeout_seconds: float=15.0) -> bool`.
- `[deeptutor/app/service.py:TurnApplicationService.submit_user_input]`: `async submit_user_input(self, turn_id: str, content: str, *, command_id: str \| None=None) -> bool`.
- `[deeptutor/app/service.py:TurnApplicationService.list_sessions]`: `async list_sessions(self, limit: int=50, offset: int=0) -> list[dict[str, Any]]`.
- `[deeptutor/app/service.py:TurnApplicationService.get_session]`: `async get_session(self, session_id: str) -> dict[str, Any] \| None`.
- `[deeptutor/app/service.py:TurnApplicationService.rename_session]`: `async rename_session(self, session_id: str, title: str) -> bool`.
- `[deeptutor/app/service.py:TurnApplicationService.delete_session]`: `async delete_session(self, session_id: str) -> bool`.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.turn_request`: `deeptutor.core.turn_request`. Import evidence: [deeptutor/app/contracts.py](../../deeptutor/app/contracts.py).
- `deeptutor.multi_user.identity`: `deeptutor.multi_user.identity`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.multi_user.models`: `deeptutor.multi_user.models`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.multi_user.paths`: `deeptutor.multi_user.paths`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.runtime.capability_catalog`: `deeptutor.runtime.capability_catalog`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.runtime.coordination`: `deeptutor.runtime.coordination`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.capability_registry`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.runtime.turn_engine`: `deeptutor.runtime.turn_engine`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.services.config`: `deeptutor.services.config`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.services.notebook`: `deeptutor.services.notebook`. Import evidence: [deeptutor/app/facade.py](../../deeptutor/app/facade.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.services.session`: `deeptutor.services.session`, `deeptutor.services.session.protocol`, `deeptutor.services.session.scope`, `deeptutor.services.session.turn_runtime`, `deeptutor.services.session.legacy_migration`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.models`, `deeptutor.services.workspace`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.session_move`. Import evidence: [deeptutor/app/container.py](../../deeptutor/app/container.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- `TurnRequest` owns adapter-neutral request validation; `app/contracts.py` re-exports those models and `app/engine.py` re-exports the runtime engine.
- Submission digests exclude `session_id` and `workspace_id`. When the selected store exposes callable `reserve_submission` and `submission_turn` seams (the SQLite implementation), a repeated admitted submission returns the existing nonfailed/noncancelled turn. This reservation behavior is conditional, not a guarantee of every SessionStoreProtocol backend; PocketBase lacks these optional seams. Submission replacement similarly requires callable `replace_submission` or raises NotImplementedError. A genuine active-turn conflict remains a conflict unless an unowned turn was reclaimed. [deeptutor/app/service.py:TurnApplicationService.start_turn] [deeptutor/app/service.py:TurnApplicationService.replace_submission]
- Subscription replays durable events before the coordinator tail, skips sequence numbers at or below its cursor and does not treat a completed DONE as the end of the stream while an owned title tail remains. The leaked-lease tail cap is 30 seconds. [deeptutor/app/service.py:TurnApplicationService.subscribe_turn]
- Request workspace context is established before resolving the store/runtime. Cancellation commands target the owning worker; an active row without a lease can be reaped instead.

## Side Effects

- Creates/updates sessions, submission reservations, preferences, workspace dependency history and turns through session stores. Publishes coordinator commands and reads leases/event streams.
- ApplicationContainer.start checks coordinator health and refuses startup when unavailable; it does not itself invoke migrations/recovery. Explicit recover_once and run_startup_data_migrations methods are called by their lifecycle consumers. close drains runtimes for 60 seconds and best-effort closes coordination. SDK streaming consumes the same durable service.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/app/__init__.py deeptutor/app/container.py deeptutor/app/contracts.py deeptutor/app/engine.py deeptutor/app/facade.py deeptutor/app/service.py`. These commands are documented, not executed here.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

`deeptutor/app/container.py` owns NativeResponsibilityAccess and one ResponsibilityOwner using runtime lifecycle mode/profile, worker/reload/native-auth inputs. This facade is separate from TurnApplicationService/TurnEngine; it does not turn accepted tracking into a chat/SDK/execution job. Container start awaits owner start and closes on failure; close awaits actual owner termination. Native current token/workspace/policy reads occur under G, then existing source locks/activity; no user-supplied authority/admin fallback. [Service owner](services/responsibility.md), [API](api-responsibilities.md).

Native request and worker access checks translate workspace setup failures to `workspace_unavailable`. After admission, the operation retains its own failure reason, including a model provider timeout, while the workspace scope remains held.

Private study review supplies its draft or verification schema to the llama.cpp binding. Other providers use JSON object mode when supported. The application still checks the returned content, question count, citations and verification result before publication.


## Slice 2 implementation delta — 2026-11-15

The preceding text and the Slice 1 delta remain unchanged. This dated addition describes the token-free access method; the independent implementation review and results record are still being completed.

`NativeResponsibilityAccess` in `deeptutor/app/container.py` gains `current_account(account_id, workspace_id, *, write)`, the planner handoff's recheck. It applies every Slice 1 native predicate except the browser token: native auth enabled, the current native record exists and is neither disabled, a learner preset, nor under a learning policy, the workspace and data-activity gates and pending-recovery check, all under G. No JWT is read, so an expired browser session does not stop planning while a disabled or removed account does. A definite denial raises `AccessError("access_denied")`; unavailable sources raise `native_source_unavailable` or `workspace_unavailable`, which the owner treats as a transient refusal. It adds no execution path and does not change `current()`. [Service owner](services/responsibility.md).

## Slice 4 native approval-session port — 2026-11-16

`NativeResponsibilityAccess.current_approval(proof, *, write)` is an additive opt-in private context manager. It enters the complete existing `current` validation, verifies the original native JWT again with required expiry, and yields detached `ApprovalSession(scope, session_hash, expires_at)`. The scope is excluded from representation; no raw token becomes a contract, error body, database row or receiver/worker input. Changed username/role/current grant/workspace/native policy and invalid/expired original sessions fail through the same native predicates under G. `current_account` retains its token-free planning semantics and cannot substitute for this new handoff port. Ordinary app/turn/SDK behavior and old levels never call it. See [service](services/responsibility.md) and [N4 results](../egm/persistent-personal-agent/implementation/slice_04_results.md).

The original ActorProof stays in the canonical owner's bounded RAM witness set (32/four per UID), with an independent monotonic lifetime cap of 300 seconds and immediate purge after committed invalidation. Final permits repeat the qualified current profile/ready/UID/binding checks and this full native session check after COMMIT and again at the actual accepted-record write entry, after invocation/framing/file barriers. A refusal after one recorded invocation produces honest one-call/zero-effect receiver evidence; it is not a local zero-call proof. The application adapter supplies no worker, receiver or detached waiter with native credentials. Historical effect detail uses current read authorization and never manufactures a new session witness or review context. Source behavior is distinct from the still-open final implementation review and gates.

## Research connection slice

`deeptutor/app/research_connection.py` holds the research policy, limits, destinations, normalization, proposal digest and learner projection. `StudyReviewService` takes an optional `research_client` keyword and reads the pilot's `research_enabled` flag. `deeptutor/app/container.py` passes no client, so production performs no research search or model call; the pilot flag defaults to false.

The worker's research branch (`_research_body`) runs these steps under one 300 second deadline counted from admission: recheck access, the pinned source and the model identity; refuse with `dispatch_outcome_unknown` when a draft was ever reserved for the revision; one arXiv search through `research.search_once` (three papers, serialized on the event loop, bounded by the deadline); capture the evidence (versioned IDs only, deduplicated, abstracts of at most 6000 characters, 24576 bytes of model evidence, server-built links, digests, fetch time); recheck; reserve and send the draft through the pinned tool-free completion port; keep only claims whose quote is exact text of the named abstract and compute their locators; checkpoint the candidate with the evidence; recheck; reserve and send the verification; require exactly one verdict per candidate claim; publish the supported claims as ready or partial and write the validated result. The source is read again before the search, before each dispatch and before the result is written. The deadline is checked once more immediately after that last source read and before the result is written, so a clock that passes the deadline during the read ends the item as failed with deadline_expired and publishes nothing. The model identity pinned and compared is the provider, model and normalized endpoint (scheme, host, port and path; no credentials, query or fragment), not the host alone. A withdrawal, a changed flag, member, model or endpoint, or a stop ends the attempt without a further dispatch or any publication. The model payloads hold only the approved query, goal and depth and the public evidence; the conversation text and title are never read into them. A resumed attempt with a draft checkpoint sends only the verification and never searches or drafts again. arXiv requests are serialized within one process only; other processes and other arXiv tools on the host are not coordinated, which is why no production client is wired. [API](api-responsibilities.md), [storage](services/responsibility.md).
