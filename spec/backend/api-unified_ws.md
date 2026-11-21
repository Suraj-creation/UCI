# API: unified_ws

## Staged Interactive mode identity (2026-11-02)

The inherited canonical start schema recognizes Interactive distinctly from Quiet.
Existing guarded admission and scoped purpose/error receipts are unchanged; no
microphone transport or new conversational agent is added. Application policy
checks the common guarded store contracts and each mode's current flags. Local
availability follows the owner amendment; it grants no microphone consent or
physical qualification. Ordinary omitted-field behavior and wire version 2.0 are preserved.

## Overview

Unified WebSocket adapter for turn execution and replayable streaming.

Transport boundary: 1 explicit mounted method/path registrations. The table below composes application and router prefixes and records declared dependencies separately from local policy/scope calls. Those helper names identify code to follow; they are not additional blanket permissions. See the [API index](api-index.md) for shared auth semantics and [startup/lifecycle](api-main.md).

### Durable v2 command execution and streaming

`[deeptutor/api/routers/unified_ws.py:unified_websocket]` authenticates before accept and resolves one scoped container/service for the connection. Each incoming text frame must decode to an object, contain exact protocol version2.0 and satisfy the discriminated ClientCommand model. Bad JSON, object/version/schema errors produce protocol_error; they do not start a turn. StartTurnCommand uses to_payload so omitted workspace/parent fields remain omitted.

| Command type | Application operation / response |
| --- | --- |
| message / start_turn | start_turn, then subscribe to returned turn |
| ping | pong |
| subscribe_turn / resume_from | subscribe_turn using after_seq / seq respectively |
| subscribe_session | session event subscription after supplied sequence |
| check_active_turn | read-only active_turn_info, including recovering/none observation |
| unsubscribe | cancel matching turn/session subscription task |
| cancel_turn | cancel_turn with command_id; command_ack accepted or turn_not_active |
| submit_user_reply | cleaned answers/text plus command_id; ACK or turn_not_waiting_input |
| regenerate | regenerate_last_turn, then subscribe to returned turn |
| user_input | submit_user_input with command_id; ACK or turn_not_active |

Mutating commands go through TurnApplicationService. Subscription/active checks do not recover or claim an owner. Safe-send stamps every outgoing envelope with the protocol version. Replacing a subscription cancels the prior forwarding task; disconnect/finally cancels all subscription tasks and resets user context, while the durable turn remains independently owned. Start/regenerate admission rejection is distinguished from subscription failure. Backend event ordering/persistence is owned by the journal/session contracts; the browser reconnect/ACK uncertainty behavior is documented in features-chat.

`ActiveTurnConflict` for typed derived narration, as for guarded ordinary starts,
is the existing retryable `active_turn_conflict` protocol error. It carries the
exact submission, session and `explanation_narration` purpose with no admitted
turn ID. A completed source may still own its lease during post-DONE title
teardown; the error does not release that owner or admit the derived request.
Every later attempt re-enters source/grant validation and fenced admission.
Ordinary unguarded starts retain their existing error code. Other source,
permission and startup failures remain `start_turn_rejected`.

## Key files

- `deeptutor/api/routers/unified_ws.py` — route declarations, handlers, request/response models and local helpers.

## Interface

| Method / protocol | Mounted path | Handler | Auth / authorization evidence |
| --- | --- | --- | --- |
| WEBSOCKET | `/ws` | `[deeptutor/api/routers/unified_ws.py:unified_websocket]` | local policy/scope calls: `ws_require_auth` |

### Handler contracts

- `[deeptutor/api/routers/unified_ws.py:unified_websocket]`: `async unified_websocket(ws: WebSocket) -> None`.

## Depends on / used by

- Direct AVEN imports: `deeptutor.api.contracts.turn_protocol`, `deeptutor.api.routers.auth`, `deeptutor.app.container`, `deeptutor.multi_user.context`, `deeptutor.services.workspace.models`.
- Used by `[deeptutor/api/main.py:app]` through `router` at `/`.
- Referenced by the [complete route inventory](api-index.md); domain/service contracts own delegated business/storage behavior.

## Invariants

None: no local raise/assert contract was found; inherited dependencies and called services still apply.

## Side Effects

- `[deeptutor/api/routers/unified_ws.py:unified_websocket]` contains these I/O/task/response-producing calls on its execution branches: `asyncio.create_task(_forward())`; `ws.send_text(json.dumps(payload, ensure_ascii=False, default=str))`.

## Verification

- Static verification: route decorators, router constructors, application mounts, dependency expressions, full function ASTs, models, raises/assertions and I/O call sites were inspected without importing or executing the application. Compare every table row with its cited handler and the mount in `deeptutor/api/main.py`.
- Suggested runtime verification (not executed in this documentation pass): `python -m pytest tests/api` from repository root. Test presence is not proof of route behavior.


### Optional reviewed destination on a native upgrade

The paired web/backend implementation accepts a guarded connection only when the decoded query contains exactly one each of `expected_principal`, `expected_workspace` and `dt_workspace`, each at most 256 characters. Both expectation fields absent selects the ordinary path. Native authentication and workspace resolution run first. In local mode the expected identity is `single-user`. In authenticated mode it is `user:<installed id>`. A successful comparison requires an installed user, a present nonarchived workspace and exact canonical equality before accept or container access. A raw builtin General ID in the workspace selector resolves to the empty canonical scope. Native authentication errors retain their existing close handling. An equality failure denies the upgrade generically.

Both start aliases inherit the installed scope when their workspace field is omitted. On a guarded connection an explicit null or empty field denotes General. A different explicit scope returns the existing terminal `start_turn_rejected` error before the turn service can reserve a submission. The authenticated user token is restored once across denial, accept/setup exceptions and normal teardown. Deployments qualifying this behavior must use the coordinated amended web and backend versions.
