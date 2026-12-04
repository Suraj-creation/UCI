# Backend-owned browser wire contracts

## Staged Interactive contracts (2026-11-02)

Canonical `TurnRequest.learning_mode` and inherited HTTP/WebSocket command models
recognize `quiet|interactive|null`. Recognition does not grant activation:
server mode policy requires current feature flags and compatible store contracts.
The owner-approved local availability amendment is independent of physical
S-VOICE qualification. Final questions carry their own immutable submission and
intent; a transient speech-onset identity is never a request or server receipt.
The v2 protocol version and strict extra-field rules are unchanged. Both schemas
and browser types are regenerated using the existing exporter and generator.

## Overview

I4 adds core-owned `ExplanationRequest` and `NarrationResult` to canonical turn
schemas, plus `learning_mode="quiet"|null` on ordinary requests. Request source
and answer fields carry identities and revisions, never client-supplied scripts.
Direct subscribe/resume explicitly negotiates `execution_kind` (default
`conversation`, derived `explanation_narration`). Active information and protocol
errors expose purpose; failed starts preserve submission identity. RESULT's typed
payload is `metadata.result`, also exported as `TurnProtocolDocument.narration_result`.

Canonical v2 command/event/status models and deterministic frontend-schema export. The wire version is `2.0`; the schema exporter imports the effectful API application and was not executed. The frontend consumes saved schema/generated files through its own build tooling.

### I2 additive admission fields (2026-10-31)

Canonical `TurnRequest` accepts optional `ExplanationIntent` with bounded
`experience_id`, `intent_id` and positive `epoch`; it requires a persisted new
question's `client_submission_id` and forbids regeneration. Absence preserves
ordinary omitted-field semantics and does not activate audio/lesson behavior.

Protocol errors for a submitted start can carry `client_submission_id`, allowing
strict clients to ignore an older admission result. Active admission contention
uses named `active_turn_conflict` with `retryable=true`, rather than message-text
parsing. Ordinary error frames omit an absent submission ID. The wire version
stays `2.0`; generated HTTP/turn contracts must be regenerated from these models.

### I3 additive checkpoint HTTP contract (2026-10-31)

`LearningExperienceDraft`, `LearningExperienceCheckpoint` and `LearningExperienceWrite` in `services/session/learning_experience.py` are the canonical bounded REST models mounted by `sessions.py`. The optional `learning_experience_cas` capability and `PATCH /api/sessions/{session_id}/learning-experience` are additive; the turn wire protocol remains `2.0`. Expected revision is required, server-generated revision is returned, and the checkpoint reserves a strict version-one namespace with no audio/cursor/playing fields. See [session API](api-sessions.md) and [store transaction contract](services/session-stores.md) for conflict and source/restore limits. Regenerate OpenAPI and browser types with the established exporter/generator; never hand-edit generated schemas. I3 adds no derived narration or receipt contract.

## Key files

- `deeptutor/api/contracts/__init__.py` — public re-exports.
- `deeptutor/api/contracts/turn_protocol.py` — enums, commands, events and document root.
- `deeptutor/api/contracts/export.py` — rendering, duplicate-operation validation, write/check CLI.

## Interface

- `[deeptutor/api/contracts/turn_protocol.py:PROTOCOL_VERSION]` and `[deeptutor/api/contracts/turn_protocol.py:MINIMUM_WEB_PROTOCOL_VERSION]`: both literal `2.0`.
- `[deeptutor/api/contracts/turn_protocol.py:ClientCommand]`: discriminated by `type`; `[deeptutor/api/contracts/turn_protocol.py:ServerEvent]` combines stream, active-info, pong, command-ack and protocol-error shapes.
- `[deeptutor/api/contracts/turn_protocol.py:TurnStatus]`: `QUEUED = 'queued'`; `RUNNING = 'running'`; `WAITING_INPUT = 'waiting_input'`; `COMPLETED = 'completed'`; `FAILED = 'failed'`; `CANCELLED = 'cancelled'`.
- `[deeptutor/api/contracts/turn_protocol.py:TurnQueryState]`: `QUEUED = 'queued'`; `RUNNING = 'running'`; `WAITING_INPUT = 'waiting_input'`; `RECOVERING = 'recovering'`; `COMPLETED = 'completed'`; `FAILED = 'failed'`; `CANCELLED = 'cancelled'`.
- `[deeptutor/api/contracts/turn_protocol.py:TurnFailureCode]`: `WORKER_LOST = 'worker_lost'`; `LEASE_LOST = 'lease_lost'`; `COORDINATION_UNAVAILABLE = 'coordination_unavailable'`; `PROVIDER_ERROR = 'provider_error'`; `INTERNAL_ERROR = 'internal_error'`; `REJECTED = 'rejected'`; `SERVER_SHUTDOWN = 'server_shutdown'`.
- `[deeptutor/api/contracts/turn_protocol.py:StreamEventType]`: `STAGE_START = 'stage_start'`; `STAGE_END = 'stage_end'`; `THINKING = 'thinking'`; `OBSERVATION = 'observation'`; `CONTENT = 'content'`; `TOOL_CALL = 'tool_call'`; `TOOL_RESULT = 'tool_result'`; `PROGRESS = 'progress'`; `SOURCES = 'sources'`; `RESULT = 'result'`; `ERROR = 'error'`; `SESSION = 'session'`; `SESSION_META = 'session_meta'`; `WAIT_FOR_INPUT = 'wait_for_input'`; `DONE = 'done'`.
- `[deeptutor/api/contracts/turn_protocol.py:WireModel]`: `model_config = ConfigDict(extra='forbid')`.
- `[deeptutor/api/contracts/turn_protocol.py:StartTurnCommand]`: `type: Literal['message', 'start_turn'] = 'start_turn'`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:SubscribeTurnCommand]`: `type: Literal['subscribe_turn'] = 'subscribe_turn'`; `turn_id: str = Field(min_length=1)`; `after_seq: int = Field(default=0, ge=0)`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:SubscribeSessionCommand]`: `type: Literal['subscribe_session'] = 'subscribe_session'`; `session_id: str = Field(min_length=1)`; `after_seq: int = Field(default=0, ge=0)`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:ResumeTurnCommand]`: `type: Literal['resume_from'] = 'resume_from'`; `turn_id: str = Field(min_length=1)`; `seq: int = Field(default=0, ge=0)`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:UnsubscribeCommand]`: `type: Literal['unsubscribe'] = 'unsubscribe'`; `turn_id: str \| None = None`; `session_id: str \| None = None`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:CancelTurnCommand]`: `type: Literal['cancel_turn'] = 'cancel_turn'`; `turn_id: str = Field(min_length=1)`; `command_id: str = Field(min_length=1)`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:RegenerateCommand]`: `type: Literal['regenerate'] = 'regenerate'`; `session_id: str = Field(min_length=1)`; `overrides: dict[str, Any] = Field(default_factory=dict)`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:UserAnswer]`: `questionId: str = Field(min_length=1)`; `text: str = ''`.
- `[deeptutor/api/contracts/turn_protocol.py:SubmitUserReplyCommand]`: `type: Literal['submit_user_reply'] = 'submit_user_reply'`; `turn_id: str = Field(min_length=1)`; `text: str \| None = None`; `answers: list[UserAnswer] \| None = None`; `command_id: str = Field(min_length=1)`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:UserInputCommand]`: `type: Literal['user_input'] = 'user_input'`; `turn_id: str = Field(min_length=1)`; `content: str`; `command_id: str = Field(min_length=1)`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:CheckActiveTurnCommand]`: `type: Literal['check_active_turn'] = 'check_active_turn'`; `session_id: str = Field(min_length=1)`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:PingCommand]`: `type: Literal['ping'] = 'ping'`; `protocol_version: Literal['2.0']`.
- `[deeptutor/api/contracts/turn_protocol.py:StreamEvent]`: `type: StreamEventType`; `source: str = ''`; `stage: str = ''`; `content: str = ''`; `metadata: dict[str, Any] = Field(default_factory=dict)`; `session_id: str = ''`; `turn_id: str = ''`; `seq: int = Field(default=0, ge=0)`; `timestamp: float`; `protocol_version: Literal['2.0'] = PROTOCOL_VERSION`.
- `[deeptutor/api/contracts/turn_protocol.py:ActiveTurnInfo]`: `type: Literal['active_turn_info'] = 'active_turn_info'`; `turn_id: str = ''`; `status: TurnQueryState \| Literal['none'] = 'none'`; `owner_id: str = ''`; `protocol_version: Literal['2.0'] = PROTOCOL_VERSION`.
- `[deeptutor/api/contracts/turn_protocol.py:PongEvent]`: `type: Literal['pong'] = 'pong'`; `protocol_version: Literal['2.0'] = PROTOCOL_VERSION`.
- `[deeptutor/api/contracts/turn_protocol.py:CommandAckEvent]`: `type: Literal['command_ack'] = 'command_ack'`; `command_id: str = Field(min_length=1)`; `command_type: Literal['cancel_turn', 'submit_user_reply', 'user_input']`; `accepted: bool`; `turn_id: str = ''`; `error_code: str = ''`; `message: str = ''`; `protocol_version: Literal['2.0'] = PROTOCOL_VERSION`.
- `[deeptutor/api/contracts/turn_protocol.py:ProtocolErrorEvent]`: `type: Literal['protocol_error'] = 'protocol_error'`; `error_code: str = Field(min_length=1)`; `message: str`; `retryable: bool = False`; `session_id: str = ''`; `turn_id: str = ''`; `protocol_version: Literal['2.0'] = PROTOCOL_VERSION`.
- `[deeptutor/api/contracts/turn_protocol.py:TurnSummary]`: `id: str`; `session_id: str`; `status: TurnStatus`; `query_state: TurnQueryState \| None = None`; `capability: str = ''`; `owner_id: str = ''`; `last_seq: int = Field(default=0, ge=0)`; `error: str = ''`; `error_code: TurnFailureCode \| None = None`; `retryable: bool = False`; `created_at: float \| None = None`; `updated_at: float \| None = None`.
- `[deeptutor/api/contracts/turn_protocol.py:SessionSummary]`: `id: str`; `title: str`; `created_at: float \| None = None`; `updated_at: float \| None = None`; `active_turn: TurnSummary \| None = None`.
- `[deeptutor/api/contracts/turn_protocol.py:SessionDetail]`: `messages: list[dict[str, Any]] = Field(default_factory=list)`; `preferences: dict[str, Any] = Field(default_factory=dict)`.
- `[deeptutor/api/contracts/turn_protocol.py:RuntimeStatus]`: `worker_id: str`; `worker_count: int = Field(ge=1)`; `coordination_mode: Literal['memory', 'redis']`; `redis_configured: bool`; `redis_status: Literal['ok', 'unavailable', 'not_configured']`; `leader_id: str \| None = None`; `leader_healthy: bool \| None = None`; `owner_turn_count: int = Field(default=0, ge=0)`; `recovery_backlog: int = Field(default=0, ge=0)`; `lease_ttl_seconds: int = Field(ge=1)`; `renew_interval_seconds: int = Field(ge=1)`; `recovery_interval_seconds: int = Field(ge=1)`; `protocol_version: Literal['2.0'] = PROTOCOL_VERSION`; `minimum_web_protocol_version: Literal['2.0'] = MINIMUM_WEB_PROTOCOL_VERSION`.
- `[deeptutor/api/contracts/turn_protocol.py:ErrorEnvelope]`: `error_code: str`; `message: str`; `retryable: bool = False`; `correlation_id: str \| None = None`.
- `[deeptutor/api/contracts/turn_protocol.py:TurnProtocolDocument]`: `protocol_version: Literal['2.0'] = PROTOCOL_VERSION`; `minimum_web_protocol_version: Literal['2.0'] = MINIMUM_WEB_PROTOCOL_VERSION`; `client_command: ClientCommand`; `server_event: ServerEvent`; `runtime_status: RuntimeStatus`; `session_summary: SessionSummary`; `session_detail: SessionDetail`; `error: ErrorEnvelope`.

- `[deeptutor/api/contracts/export.py:render_contracts]`: deep-copy `app.openapi()`, reject repeated operation IDs, merge the application request/runtime/session/error schemas, stamp the web protocol version, and return JSON texts for `openapi.json` and `turn-protocol.json`.
- `[deeptutor/api/contracts/export.py:write_contracts]`: return differing filenames; write only when not in check mode.
- `[deeptutor/api/contracts/export.py:main]`: `--check` and `--output-dir`; drift in check mode returns exit status 1.

## Depends on / used by

`TurnRequest.lesson_continue` (`LessonContinue {stretch_message_id: int | str}`, extra keys forbidden, PR3) marks a Continue turn; the server ignores it unless `lesson_experience.generation` is on and the session is in lesson mode. `TurnRequest.lesson_start: bool` (default false) marks the explicit "Teach me this step by step" action; the server honours it only with generation on, for an ordinary chat turn (not a Selection Tutor turn, mastery or immersive-reading mode, or a partner user), and then turns on the conversation's `lesson_mode`. Pydantic models depend on the application TurnRequest re-export. Used by `[deeptutor/api/routers/unified_ws.py:unified_websocket]`, HTTP session/runtime endpoints and the frontend schema/generated/parser/transport layer. See [API transport](api-unified_ws.md) and [frontend wire contracts](../web/contracts.md).

## Invariants

- `[deeptutor/api/contracts/turn_protocol.py:WireModel]` forbids extra fields; version, discriminator, nonempty identifiers and nonnegative sequence fields are explicit schema constraints.
- `[deeptutor/api/contracts/turn_protocol.py:UnsubscribeCommand._has_target]` requires a turn or session target. `[deeptutor/api/contracts/turn_protocol.py:SubmitUserReplyCommand._has_reply]` requires text or answers.
- `[deeptutor/api/contracts/turn_protocol.py:StartTurnCommand]` inherits request payload behavior that preserves omitted fields; omission is different from explicit null when selecting continuation workspace/parent bindings.
- `[deeptutor/api/contracts/export.py:_assert_unique_operation_ids]` refuses duplicate HTTP operation IDs rather than hiding them in generated artifacts. JSON serialization is deterministic (sorted keys, indentation, newline).
- Stored TurnStatus and client TurnQueryState are separate enums: query state includes recovering, and active-turn-info additionally permits none.

## Side Effects

Wire-model construction itself has no explicit I/O. The exporter imports the API module (settings/logging/directory initialization), reads saved target files and can create/write frontend schema files when not checking. Check mode prevents those output writes but does not prevent API-import side effects.

## Verification

Install the canonical schema generators with `python -m pip install -c requirements/contract-constraints.txt -r requirements/server.txt` in the development environment. From the repository root, run `python scripts/export_frontend_contracts.py --check`. This compares both complete backend-generated schemas with the committed files. For an intentional wire change, run the exporter without `--check`, run `npm run contracts:generate` in `web`, and review the schema and TypeScript diffs. The frontend lockfile fixes the JavaScript generator versions. Update the Python generator constraints explicitly alongside any new baseline.

All enums, model fields, validators and unions above were compared to the complete source AST and read implementation. The saved OpenAPI route identities were statically reconciled with API registrations after normalizing path converters. Neither Python exporter nor application tests were executed. Suggested test configuration: `python -m pytest tests/api` from repository root and `npm run contracts:check` from web (the latter checks local frontend schema outputs).


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

`deeptutor/api/contracts/responsibility_protocol.py` owns safe transport-error/access_lost wire values and publishes the domain v1 DTOs through the exporter. `deeptutor/api/contracts/export.py`, invoked by `scripts/export_frontend_contracts.py`, adds responsibility schemas without leaking ActorProof/CheckedActor/internal plans. Only `web/contracts/schema/openapi.json` and `web/contracts/generated/api.ts` change for this protocol; six paths/21 schemas are added, existing560 paths/356 schemas remain equal. Both turn schema/TS raw hashes are preserved. [HTTP/SSE owner](api-responsibilities.md), [web DTO owner](../web/contracts.md).


## November 12, 2026 correction to the initial Slice 1 evidence

The four command/original/snapshot/detail HTTP operations declare the optional bounded reviewed-context precondition. Availability and SSE retain their existing parameters. Scope fields, error envelope shapes and canonical v1/turn-v2 models are unchanged. [Responsibility API](api-responsibilities.md).


## Slice 2 implementation delta — 2026-11-15

The preceding text and corrections remain unchanged. This dated addition describes the handoff schema export; the independent implementation review and results record are still being completed.

The new planning-handoff route adds one OpenAPI path and 11 component schemas (`AttemptUsage`, `CheckpointSummary`, `HandoffAssignment`, `HandoffAttempt`, `HandoffParentCut`, `HandoffProposal`, `PlanFixtureLimits`, `PlanningHandoffView`, `SyntheticPlan`, `SyntheticTrack`, `TrackFixtureLimits`), taking the generated totals from 566 paths/377 schemas to 567/388. Only `web/contracts/schema/openapi.json` and `web/contracts/generated/api.ts` change, by generation. `responsibility_protocol.py`, `export.py`, `scripts/export_frontend_contracts.py`, the protocol document, every existing path and schema, and both turn-v2 artefacts are unchanged. Worker wire models are not exported. [HTTP owner](api-responsibilities.md), [web DTO owner](../web/contracts.md).


## Slice 3 implementation delta — 2026-11-16

The preceding text, corrections and Slice 2 delta remain unchanged. This dated addition describes the accounting schema export; the independent implementation review and the results record (`slice_03_results.md`) are still being completed.

The new accounting route adds one OpenAPI path (`/api/responsibilities/v1/responsibilities/{id}/accounting`, operation `responsibility_v1_accounting_get`) and four component schemas (`AccountingAttempt`, `AccountingAttemptUnit`, `AccountingUnitView`, `ResponsibilityAccountingView`), taking the generated totals from 567 paths/388 schemas to 568/392; `HandoffParentCut` is reused, not copied. Only `web/contracts/schema/openapi.json` and `web/contracts/generated/api.ts` change, by generation. `responsibility_protocol.py`, `export.py`, `scripts/export_frontend_contracts.py`, every existing path and schema and both turn-v2 artefacts are unchanged. Worker wire models, including the protocol 1.1 envelope, are not exported. [HTTP owner](api-responsibilities.md), [web DTO owner](../web/contracts.md).


## Slice 3 review correction and inventory amendment — 2026-11-16

`ResponsibilityAccountingView.constraint` now includes `setup` for missing/ambiguous payer configuration. The exporter and TypeScript generator were rerun; only that enum changes, with turn-v2 bytes preserved. This document and `api-index.md` were edited in T8 but omitted from its inventory: amendment H061/H062 records them explicitly. [Slice 3 results](../egm/persistent-personal-agent/implementation/slice_03_results.md) records final checks.

## Slice 4 additive model export — 2026-11-16

`effects_protocol.py:EffectsProtocolDocument` publishes only the strict effect command/result/summary/detail and combined accounting models through the established `DeepTutorAPI.openapi` merge. The bounded manual POST body refers to `EffectCommandEnvelope`. Existing responsibility protocol and turn-v2 schemas retain their identities; accounting GET deliberately becomes the versioned v1.0/v1.1 response union. `ProviderFact`, preparer DTOs, `CheckedEffectAuthority`, `EffectAdmission`, original ActorProof/JWT and receiver configuration secrets are private and absent from generated browser schemas. Regeneration uses `scripts/export_frontend_contracts.py` in a fresh external runtime home, then `web/scripts/generate-contracts.mjs`. [HTTP owner](api-responsibilities.md).

The same detail operation now exports optional action/review UUID selectors and `historical`, `action_history`, `approval_history`, human `decision`, `decided_at` and `consumed_at`. History lists are bounded to 100; complete selected historical content stays typed and inspectable with no review context or write authority. The attempt belongs only to its selected consumed approval. Accounting quantities remain exact signed-range decimal strings; qualification of raw provider reports is a private storage/evidence rule and is not a widened public amount/grant authority. Neither internal global audit ordinals, payer balances nor private range-violation facts become browser schemas. Generated changes are source artifacts; [in-progress results](../egm/persistent-personal-agent/implementation/slice_04_results.md) do not yet claim a final contracts/export gate.
