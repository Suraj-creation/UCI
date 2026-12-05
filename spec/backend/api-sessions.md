# API: sessions

The session capabilities and private study-review availability endpoints run synchronous filesystem and SQLite reads in the thread pool with the request's account and workspace context. During a GET or HEAD request, repeated path lookups can reuse successful directory initialization for the same account and workspace. Each authorization check still reads current policy.

## Account-wide conversation search

`GET /api/sessions/search` reads the selected workspace by default.
`all_workspaces=true` searches workspaces in the requesting account's catalog.
When auth is enabled, unauthenticated searches receive `401`. A `dt_workspace`
belonging to another account receives `404` on search and conversation detail
requests, even when the requesting account has the same session ID.

All-workspaces results report successfully read rows and their total, with
unavailable workspaces listed separately. Each row names its originating
workspace. A message match includes its stored message ID, speaker and excerpt.
To reopen the result, request `GET /api/sessions/{session_id}` with the row's
`content_workspace_id` as `dt_workspace`. The detail route checks current
authorization. Use the stored match message ID to locate it in the response.

Both search modes return `Cache-Control: private, no-store` on successful
responses, including empty pages.

## Cross-device Continue

`GET /api/continue` returns up to three canonical targets for the authenticated account and selected workspace. It derives recent conversations, parked turn questions, private study review revisions, and eligible responsibility work and decisions from their existing stores. The response carries metadata and internal links with `Cache-Control: private, no-store`. It rechecks live review projection and account and workspace eligibility. Withdrawn review sources retain title and status. Revoked items are omitted. The private review pilot and native responsibility profile keep their own admission and read policies.

`PUT /api/continue/place` accepts either `{kind: "conversation", id, message_id, branch_id?, view?}` or `{kind: "review", id, revision, section}`. SQLite verifies stable message membership on the requested branch. Exact anchors require a session store that can verify a message path. Review sections require a visible, saved result. A successful save returns `204`. Deleted anchors fall back to a surviving message or the parent conversation. Archived workspaces, anonymous accounts and learner device credentials cannot read or write this general Continue surface.

Explicit places use a bounded `continue.sqlite3` in the account's resolved chat workspace directory. Each transaction replaces one conversation or exact review revision key and trims to 32 places. A place stops appearing after 60 days, and a subsequent save purges it. User input, transcripts, review text, and device IDs do not enter this store.

## Staged Interactive policy (2026-11-02)

The effective Interactive capability uses `interactive_policy_enabled(store)`.
It requires the same guarded/grounded teaching interfaces and mode-specific flags.
The owner's local availability amendment removes the unconditional false hold;
supported SQLite stores can advertise both audio modes independently.
Trusted mode resolution supports an explicitly started or matching root experience
in either mode; cross-mode claims, workspace modes and unsupported stores fail
closed. Checkpoint CAS, settlement and source scope rules are unchanged. All seven
lesson features default on; explicit false settings still apply. Microphone
consent and unmeasured S-VOICE qualification remain distinct from availability.

### Audio capability contracts (I4, updated 2026-11-02)

The uncached capabilities response includes `explanation_narration` and
`strict_narration` codec support on grounded stores with the required atomic
interfaces. All seven lesson settings now default true; effective
Quiet also requires generation/reader/exploration/action flags and I2/I3 store
support. Interactive uses its independent mode flag with the same common gates.
Microphone permission remains explicit and physical qualification remains separate.

Each capabilities request loads one fresh settings snapshot off the event loop.
Quiet, Interactive, and selection-action availability share that snapshot for
the response. Foreground playback still checks every two seconds and treats a
policy request that exceeds its two-second deadline as unavailable.

`learning_mode=quiet` is an explicit guarded lesson-start request. Later guarded
turns resolve the same experience from the validated root checkpoint, including
existing anchored tutor contexts. Ordinary legacy turns retain their previous
prompt and preference behavior. Mode persistence remains the dedicated CAS
endpoint; request preparation never writes the protected namespace.

Approved user snapshots retain historical `learningMode` and `explanationIntent`
for client hydration and retained retries. Legacy Resend/Regenerate does not
replay the old admission identity: it re-reads the server's original user row
and the current root CAS to decide concise presentation. Explicit exit or an
invalid/mismatched history returns ordinary presentation without another user
row; I2's new-question admission restrictions remain unchanged.

## Overview

Unified session history API.

The transport table composes application and router prefixes and records declared dependencies separately from local policy and scope calls. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Durable conversation adapters

These HTTP handlers delegate session/message/branch/submission/resource-reference operations to the scoped application/store layer. The application service is the admission boundary for starting/replacing/regenerating durable turns; a session read or WebSocket subscription is not an implicit ownership claim. Account/content-workspace state and archived-session semantics belong to the session/workspace implementations. Preserve omitted request fields when passing continuation payloads to the application service.

### Conversation activity

`GET /api/sessions/{session_id}/activity` returns the saved session's
`updated_at` and current conversational `active_turn_id`, which is null when
there is no active turn. This uncached read uses the current authorized account
and workspace store. Missing, recycled and foreign sessions return 404.
The response excludes titles, preferences, messages, and event payloads.
Clients use a change in either field to decide when a normal conversation
snapshot is needed. Active turns use the existing turn-replay endpoint.

On a foreground reload, `GET /api/sessions/{session_id}?include_active_checkpoint=true`
can hydrate the first running conversational entry in `active_turns`. Its
`checkpoint_events` contains at most 64 consecutive v2 WebSocket frames starting
at sequence 1 and up to 128 KiB of serialized JSON. The backend checks the live
turn against the current session store before consulting the coordinator. A gap,
identity mismatch, or unavailable coordinator produces an empty list for ordinary
WebSocket replay. A terminal frame or size cutoff ends the prefix. The default
session response omits the field.

### Submission retirement and settlement (I2, 2026-10-31)

`POST /api/sessions/submission-settlement` precedes dynamic session routes and
delegates to the existing scoped application writer. The strict request is
`{submission_id, retirement_id, session_id?}`; identifiers are 1–100 characters.
The response is `{disposition, session_id, turn_id?}`, where disposition is
`waiting`, `settled` or `fenced_unadmitted`. The last value fences an absent turn
but does **not** prove a pre-begin lease was released. `settled` requires a terminal
admitted turn and no known-turn lease, including natural completion when cancel
is refused. Callers retain current input and poll stable retirement identity.

Unsupported stores return 501; incompatible binding/fence returns 409. Existing
authenticated learning-surface, writer and workspace rules apply. Capability
`atomic_submission_retirement` is false unless the configured store implements
retirement, guarded begin and the admitted-dependency transaction gate. This
storage capability does not enable a Quiet/Interactive UI or audio.

### Checkpoint compare-and-swap (I3, 2026-10-31)

`PATCH /api/sessions/{session_id}/learning-experience` takes the strict body `{expected_revision,checkpoint}`. The checkpoint draft omits revision; the response is the accepted checkpoint with its incremented revision. The optional `learning_experience_cas` capability advertises the dedicated protected-namespace store operation; unsupported stores return 501. It does not enable an audio mode.

The bounded schema and actual writer transaction belong to `services/session/learning_experience.py` and `SQLiteSessionStore.compare_and_swap_learning_experience`, documented in [session stores](services/session-stores.md). An absent checkpoint has revision zero. Stale CAS returns 409 with `detail:{code:"checkpoint_conflict",current_revision:N}`. Invalid/unsupported existing state returns 409 with `detail:{code:"invalid_checkpoint",current_revision:null}` and stays readable. Schema/root-binding errors return 422; missing, recycled or out-of-workspace sessions return 404. The existing authenticated learning-surface and request workspace activity/archive checks apply. Generic preference APIs cannot write this reserved object. Explicit mode exit also uses CAS. Saved state grants no playback authority, and restoration is paused after source/evidence validation.

## Key files

- `deeptutor/api/routers/sessions.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| GET | `/api/sessions/capabilities` | `[deeptutor/api/routers/sessions.py:session_store_capabilities]` | mount: `require_learning_surface` |
| POST | `/api/sessions/submission-settlement` | `[deeptutor/api/routers/sessions.py:settle_submission]` | mount: `require_learning_surface`; application `workspace_writer` and scoped store validation |
| PATCH | `/api/sessions/{session_id}/learning-experience` | `[deeptutor/api/routers/sessions.py:update_learning_experience]` | mount: `require_learning_surface`; transactional workspace validation and request activity/archive guard |
| POST | `/api/sessions/submission-replacement` | `[deeptutor/api/routers/sessions.py:replace_submission]` | mount: `require_learning_surface` |
| GET | `/api/sessions` | `[deeptutor/api/routers/sessions.py:list_sessions]` | mount: `require_learning_surface` |
| GET | `/api/sessions/search` | `[deeptutor/api/routers/sessions.py:search_sessions]` | mount: `require_learning_surface` |
| GET | `/api/sessions/recycle-bin` | `[deeptutor/api/routers/sessions.py:list_recycle_bin]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/migrate-watching` | `[deeptutor/api/routers/sessions.py:migrate_watching_session]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:get_session]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}/activity` | `[deeptutor/api/routers/sessions.py:get_session_activity]` | `require_learning_surface` with scoped session lookup |
| GET | `/api/sessions/{session_id}/messages/{message_id}/events` | `[deeptutor/api/routers/sessions.py:get_message_events]` | mount: `require_learning_surface` |
| GET | `/api/sessions/{session_id}/ask-hint` | `[deeptutor/api/routers/sessions.py:get_session_ask_hint]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:rename_session]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}/reply-language` | `[deeptutor/api/routers/sessions.py:update_session_reply_language]` | mount: `require_learning_surface` |
| PATCH | `/api/sessions/{session_id}/organization` | `[deeptutor/api/routers/sessions.py:update_session_organization]` | mount: `require_learning_surface`; local policy/scope calls: `service.validate_chat_binding` |
| DELETE | `/api/sessions/{session_id}` | `[deeptutor/api/routers/sessions.py:delete_session]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/restore` | `[deeptutor/api/routers/sessions.py:restore_session]` | mount: `require_learning_surface` |
| DELETE | `/api/sessions/{session_id}/purge` | `[deeptutor/api/routers/sessions.py:purge_session]` | mount: `require_learning_surface` |
| PUT | `/api/sessions/{session_id}/branch-selection` | `[deeptutor/api/routers/sessions.py:update_branch_selection]` | mount: `require_learning_surface` |
| PUT | `/api/sessions/{session_id}/document-session` | `[deeptutor/api/routers/sessions.py:update_document_session]` | mount: `require_learning_surface`; session ownership through `get_session_store().get_session` (404) |
| GET | `/api/sessions/{session_id}/document-sources` | `[deeptutor/api/routers/sessions.py:get_document_sources]` | mount: `require_learning_surface`; active root Chat, authenticated resource scope, and Living Document flag |
| PATCH | `/api/sessions/{session_id}/document-sources/{handle}` | `[deeptutor/api/routers/sessions.py:update_document_source]` | same read policy, visible handle and workspace writer |
| DELETE | `/api/sessions/{session_id}/messages/{message_id}` | `[deeptutor/api/routers/sessions.py:delete_turn_by_message]` | mount: `require_learning_surface` |
| POST | `/api/sessions/{session_id}/quiz-results` | `[deeptutor/api/routers/sessions.py:record_quiz_results]` | mount: `require_learning_surface` |

### Handler contracts

- `[deeptutor/api/routers/sessions.py:session_store_capabilities]`: `async session_store_capabilities()`. Expose operations the configured store can perform atomically. Imported AVEN calls: `get_session_store`. The response also carries `lesson_experience: {explorations, reader, generation, selection_actions, explainer, quiet, interactive, figures, living_document}`, from `lesson_flags()` (`living_document` is default on and gates chat PDF-attachment binding to reading tools; `figures` is default off and is reported true only while `reader` is also on), and `grounded_exploration_anchors`, which is false for stores without integer ids and branch paths, i.e. PocketBase (spec/egm/design_draft.md TP3.6). `selection_actions: list[str]` (Slice 2, spec/egm/concepts_brief_slice2.md) lists the learning-action ids the server accepts now: `available_selection_actions()` when the store is grounded, else `[]`; it is empty unless both `selection_actions` and `explorations` are on.
- `[deeptutor/api/routers/sessions.py:replace_submission]`: `async replace_submission(body: SubmissionReplacementRequest)`. Resolve admission atomically before an edited retry is sent.
- `[deeptutor/api/routers/sessions.py:list_sessions]`: `async list_sessions(limit: int=Query(default=50, ge=1, le=200), offset: int=Query(default=0, ge=0), workspace_id: str \| None=Query(default=None), all_workspaces: bool=False)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:search_sessions]`: `async search_sessions(response: Response, q: str=Query(..., min_length=1, max_length=MAX_SEARCH_QUERY_CHARS), limit: int=Query(default=50, ge=1, le=100), offset: int=Query(default=0, ge=0), all_workspaces: bool=False)`. Search titles and persisted user/assistant messages for a literal term. Imported AVEN calls: `get_session_store`, `session_index`.
- `[deeptutor/api/routers/sessions.py:list_recycle_bin]`: `async list_recycle_bin(limit: int=Query(default=50, ge=1, le=200), offset: int=Query(default=0, ge=0))`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:migrate_watching_session]`: `async migrate_watching_session(session_id: str)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:get_session]`: `async get_session(session_id: str)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:get_message_events]`: `async get_message_events(session_id: str, message_id: str, after_seq: int=Query(default=0, ge=0), limit: int=Query(default=500, ge=1, le=1000))`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:get_session_ask_hint]`: `async get_session_ask_hint(session_id: str) -> dict[str, Any]`. One line the user is likely to type next, for the home composer placeholder.
- `[deeptutor/api/routers/sessions.py:rename_session]`: `async rename_session(session_id: str, payload: SessionRenameRequest)`. Imported AVEN calls: `ReadingCatalogStore`, `get_session_store`.
- `[deeptutor/api/routers/sessions.py:update_session_reply_language]`: `async update_session_reply_language(session_id: str, payload: SessionReplyLanguageRequest)`. Fix this conversation's reply language, or return to the account default. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:update_session_organization]`: `async update_session_organization(session_id: str, payload: SessionOrganizationRequest, request: Request=None)`. Imported AVEN calls: `get_session_store`, `list_all_sessions_snapshot`, `validate_parent_assignment`.
- `[deeptutor/api/routers/sessions.py:delete_session]`: `async delete_session(session_id: str)`. Imported AVEN calls: `get_session_store`, `list_all_sessions_snapshot`.
- `[deeptutor/api/routers/sessions.py:restore_session]`: `async restore_session(session_id: str)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:purge_session]`: `async purge_session(session_id: str)`. Imported AVEN calls: `get_session_store`.
- `[deeptutor/api/routers/sessions.py:update_branch_selection]`: `async update_branch_selection(session_id: str, payload: BranchSelectionRequest)`. Imported AVEN calls: `get_sqlite_session_store`.
- `[deeptutor/api/routers/sessions.py:delete_turn_by_message]`: `async delete_turn_by_message(session_id: str, message_id: int)`. Imported AVEN calls: `get_attachment_store`, `get_sqlite_session_store`.
- `[deeptutor/api/routers/sessions.py:record_quiz_results]`: `async record_quiz_results(session_id: str, payload: QuizResultsRequest)`. Imported AVEN calls: `get_sqlite_session_store`.

### Local schema / class surface

- `[deeptutor/api/routers/sessions.py:SessionStoreCapabilities]` extends `BaseModel`. Declared fields/default expressions: `submission_replacement: bool`.
- `[deeptutor/api/routers/sessions.py:SubmissionReplacementRequest]` extends `BaseModel`. Declared fields/default expressions: `original_submission_id: str = Field(min_length=1, max_length=100)`; `request: TurnRequest`.
- `[deeptutor/api/routers/sessions.py:SubmissionReplacementResponse]` extends `BaseModel`. Declared fields/default expressions: `status: Literal['started']`; `session_id: str`; `submission_id: str`; `turn: dict[str, Any]`.
- `[deeptutor/api/routers/sessions.py:SessionRenameRequest]` extends `BaseModel`. Declared fields/default expressions: `title: str = Field(..., min_length=1, max_length=100)`.
- `[deeptutor/api/routers/sessions.py:BranchSelectionRequest]` extends `BaseModel`. Edit-branch picker state: `{parent_message_id: chosen_child_id}`. Declared fields/default expressions: `selected_branches: dict[str, int] = Field(default_factory=dict)`.
- `[deeptutor/api/routers/sessions.py:SessionOrganizationRequest]` extends `BaseModel`. User-controlled organization metadata stored with the conversation. Declared fields/default expressions: `course_id: str \| None = None`; `workspace_id: str \| None = None`; `parent_session_id: str \| None = None`; `session_kind: Literal['chat', 'selection_tutor', 'immersive_reading'] \| None = None`; `pinned: bool \| None = None`; `archived: bool \| None = None`.
- `[deeptutor/api/routers/sessions.py:SessionReplyLanguageRequest]` extends `BaseModel`. Declared fields/default expressions: `language: str \| None`. Methods: `_supported_language(cls, value: str \| None) -> str \| None`.
- `[deeptutor/api/routers/sessions.py:QuizResultItem]` extends `BaseModel`. Declared fields/default expressions: `question_id: str = ''`; `question: str = Field(..., min_length=1)`; `question_type: str = ''`; `options: dict[str, str] \| None = None`; `user_answer: str = ''`; `correct_answer: str = ''`; `explanation: str \| None = ''`; `difficulty: str \| None = ''`; `is_correct: bool`. Methods: `_coerce_options(cls, v)`, `_coerce_str(cls, v)`.
- `[deeptutor/api/routers/sessions.py:QuizResultsRequest]` extends `BaseModel`. Declared fields/default expressions: `answers: list[QuizResultItem] = Field(default_factory=list)`; `turn_id: str = ''`.

### Schema validation and normalization

These rules come from class-validator bodies as well as Field declarations. Conditions below identify surrounding source control contexts; they do not claim that a condition alone is a complete acceptance predicate.

- `[deeptutor/api/routers/sessions.py:SessionReplyLanguageRequest._supported_language]`:
  - Returns `validate_reply_language_override(value)`.
- `[deeptutor/api/routers/sessions.py:QuizResultItem._coerce_options]`:
  - Returns `v if isinstance(v, dict) else {}`.
- `[deeptutor/api/routers/sessions.py:QuizResultItem._coerce_str]`:
  - Returns `v if isinstance(v, str) else ''`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.api.routers.workspace`, `deeptutor.app.container`, `deeptutor.core.turn_request`, `deeptutor.learning.storage`, `deeptutor.reading.catalog_store`, `deeptutor.response_languages`, `deeptutor.services.chat_hints`, `deeptutor.services.courses`, `deeptutor.services.session`, `deeptutor.services.session.organization`, `deeptutor.services.session.provider_response_state`, `deeptutor.services.session.search`, `deeptutor.services.storage.attachment_store`, `deeptutor.services.task_board`, `deeptutor.services.workspace`, `deeptutor.services.workspace.activity`, `deeptutor.services.workspace.context`, `deeptutor.services.workspace.navigation`, `deeptutor.services.workspace.session_move`, `deeptutor.video_learning.reading_migration`, `deeptutor.video_learning.service`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/api/sessions`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

### Explorations (PR1)

- `GET /api/sessions/{session_id}/explorations` (`[deeptutor/api/routers/sessions.py:list_session_explorations]`, response `list[ExplorationThread]`).
  - It returns 404 for an unknown session, and `[]` when `lesson_experience.explorations` is off.
  - Otherwise it calls `[deeptutor/services/session/explorations.py:list_explorations]`. That returns the direct `selection_tutor` children carrying `preferences.exploration_anchor`, each with an `anchor_state` of `source_present`, `source_deleted`, `ungrounded` or `source_unverified`.
  - The server never reports a thread as confirmed `ok`. For `source_present`, the browser decides between `ok` and `off_branch` from the path it renders.
- `PATCH /api/sessions/{session_id}/lesson-mode` (body `{"enabled": bool}`, PR2) writes `preferences.lesson_mode` and returns `{session}`; 404 for an unknown session. The server ignores the preference unless `lesson_experience.reader` is on (owner decision OD1: per-session, internal only).

## Invariants

- `[deeptutor/api/routers/sessions.py:replace_submission]` contains explicit failure outcomes: `HTTPException(status_code=501, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:search_sessions]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Search query cannot be empty')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:migrate_watching_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`; `HTTPException(status_code=409, detail='The legacy video could not be opened in Reading. The original conversation is preserved.')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:get_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:get_message_events]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Message not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:rename_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:update_session_reply_language]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:update_session_organization]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`; `HTTPException(status_code=409, detail='Wait for the active turn before moving this conversation.')`; `HTTPException(status_code=400, detail='Move the parent conversation instead.')`; `HTTPException(status_code=400, detail='A session cannot be its own parent')`; `HTTPException(status_code=400, detail='Move the conversation separately from other organization changes.')`; `HTTPException(status_code=400, detail=str(exc))`; `HTTPException(status_code=409, detail=str(exc))`; `HTTPException(status_code=404, detail='Course not found')`; `HTTPException(status_code=404, detail='Parent session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:delete_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`; `HTTPException(status_code=409, detail='Unable to delete conversation')`; `HTTPException(status_code=409, detail='Active conversation turn could not be stopped before deletion')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:restore_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found in recycle bin')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:purge_session]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found in recycle bin')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:update_branch_selection]` contains explicit failure outcomes: `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:delete_turn_by_message]` contains explicit failure outcomes: `HTTPException(status_code=409, detail='Cannot delete a message while its turn is running or waiting for input')`; `HTTPException(status_code=404, detail='Message not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.
- `[deeptutor/api/routers/sessions.py:record_quiz_results]` contains explicit failure outcomes: `HTTPException(status_code=400, detail='Quiz results are required')`; `HTTPException(status_code=404, detail='Session not found')`. These outcomes apply on their source branches; successful/delegated paths do not necessarily raise them.

## Side Effects

- `[deeptutor/api/routers/sessions.py:rename_session]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(ReadingCatalogStore().retitle_session, session_id, payload.title)`.
- `[deeptutor/api/routers/sessions.py:_cleanup_deleted_session]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(LearningStore().detach_session, session_id)`; `asyncio.to_thread(ReadingCatalogStore().forget_session, session_id)`.
- `[deeptutor/api/routers/sessions.py:purge_session]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.to_thread(get_task_board_store(migrate_legacy=False).remove_session, current_workspace_id(), session_id)`.
- Handler delegation invokes the imported application/domain/service operations listed above; mutating, provider, subprocess or persistence effects remain owned by those implementations.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.

## Document session (living document continuity, 2026-12-01)

- `PUT /api/sessions/{session_id}/document-session` with `{document, bookmarks?}` updates the most recent reading position in `preferences.document_session`; `document: null` clears that pointer. Each provided position is also merged by material ID in `preferences.document_sessions`. An optional list of up to 128 `bookmarks` carries other books changed during the browser's debounce window. Both preferences return in session detail.
- Validation: `material_id` 1–128 characters of `[A-Za-z0-9_-]`; `revision` ≥ 1; `locator` 1 to 1,000,000; `presentation` one of `focused`, `workspace`, `minimized`; extra fields are refused (422).
- An unknown session is 404.
- Only user-owned state belongs here (the user's page and size, never an agent jump); the web restores it as a chip and never auto-opens.
- Tests: `tests/api/test_session_document_state.py`.

### Chat source controls

The uncached source index returns `{sources: [{handle, title, material_id, revision, attachment_id, included, pinned, active}]}` for registered, accessible PDFs. A cold PDF may have a null revision. The attachment ID is null for a book opened from an already stored material. The list checks current attachment content identity and material access without importing any PDFs.

PATCH accepts `included` and/or `pinned` booleans and returns the updated index. The resource identifier is the conversation's issued handle. A missing, recycled, out-of-scope or unavailable session/source returns 404. There is one pin per conversation, with the preference held when its source is excluded. Inclusion and pin changes apply on the next turn. The executor writes the registry separately from user choices.
