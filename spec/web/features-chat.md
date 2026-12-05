# Web features-chat

## Cross-device Continue on Chat home

Chat home uses the active account and URL workspace to render the server's three most recent Continue targets. The list refetches while visible and on return to the tab. A chat link can carry a stable message ID and saved branch tip. After the scoped transcript loads, Chat reapplies the branch locally, then moves focus and scroll to the message. Coworker can reopen over the same transcript and show the saved reply with its own device-local editor. **Keep my place** saves the current reading position in Chat or the shown reply in Coworker. The save confirmation can open the existing device sign-in form with the same destination.

An idle activity check cannot navigate away from an open editor on `401`. The normal login route preserves the saved destination. Coworker's unsent editor stays in memory on that device and is available while that editor remains open.

When **Keep my place** loses its save acknowledgment, it reads the current account’s Continue list in the original workspace. It confirms a save only for an explicitly kept entry whose destination matches the original message, branch and view, or the original review revision and section. An absent or changed entry leaves the result unconfirmed. **Check saved result** repeats only the read. A workspace or account change retires the pending result and its device link.

## Live reader action delivery

The chat workspace acknowledges the live reader actions it accepts. While the receiver is mounting or reading its feature flags, the chat provider keeps unacknowledged live actions for the current session and turn. The first navigation from the draft to its assigned session keeps those actions available. A different route visit or account clears them. The workspace claims matching actions once and applies the current reader’s Follow and presentation rules.

## Isolated Interactive candidate (2026-11-02)

The coordinator accepts VOICE_ONSET only for the matching Interactive experience,
epoch and exact target revision. It stops/aborts old teaching synchronously,
preserves explicit run permission, and creates no placeholder request. The new
capture model freezes original scope/experience/source/target/language/settings;
late recognized text cannot become a newer runnable I2 question.

`InteractiveQuestionRouting` uses strict prepare/hydrate ports and checks capture
authority after awaits. `LittleAvenExplanation.retainCaptured` verifies the
original source and hands the final DTO to the existing ledger with a new UUID.
Its local receipt names the final submission and current request authority;
server admission, settlement and playback completion remain separate. Existing
ledger-owned turns retain one retirement owner. The one shared foundation supports
both mode values, source maps, CAS, narration, player and within-batch return.
Continue passes the actual experience mode and remains the only next-batch action.

Home mounts `InteractiveLessonControls` inside the existing follow-up provider.
Its dynamic chunk loads only after an explicit Interactive start or a matching
silent restoration, keeping capture code out of Home's initial route budget.
It owns the explicit voice hook, strict thread router, listening UI and deliberate
original-source text recovery. The composer exposes all learning choices and
passes the chosen mode into `prepareStart(mode)` without an asynchronous selector
race. Pending labels use the selected mode; both checkpoint modes restore silently.
The owner's local availability amendment enables this surface; synthetic
onset → question → answer → richer audio → unfinished-B tests do not establish
physical voice accuracy, echo rejection or cutoff qualification.

## I8 first Quiet session binding

Naming a newly admitted Quiet conversation updates the address bar with native
`history.replaceState`, preserving the live page's coordinator, pending intent,
retirement client and player. A route navigation at that boundary would remount
the page before its first persisted displayed batch can activate teaching.
Ordinary first-session navigation retains its existing router path.
`useChatRouteSession` reads and decodes the bounded `/chat/<id>` pathname, so
native history, reload, sidebar navigation and return to `/chat` agree on the
current session even while framework route parameters still describe the draft.
This preserves only an already explicit live activation. Remount/reload and
persisted Quiet request metadata remain unable to authorize speech.

The adapter consumes DONE as a control event rather than appending it to message
history. `STREAM_END` therefore projects the explicit terminal `turnId` and
`turnStatus` onto the matched current assistant, preserving exact existing turn
links. The displayed-batch gate uses that proof; idle state or a disconnected
socket never implies completion. Unsent submissions and mismatched old terminals
cannot manufacture completion, and failed/cancelled answers cannot start teaching.
Raw DONE metadata must explicitly name a known terminal status for this proof.
The ordinary runtime's legacy `completed` fallback remains separate; missing,
empty or unknown status never authorizes Quiet delivery.

## Conversational explainer progress and return (I3, 2026-10-31)

The existing explanation coordinator owns current-batch progress. Shared data
types live in `web/features/chat/model/explanation-types.ts`; existing imports
from `explanation.ts` remain supported. Renderer receipts can provide an exact,
ordered `targets` mapping for the displayed batch. The model never invents a
missing unit identity or revision. A changed source invalidates its incompatible
progress and narration identity.

During an authorized run, `RETURN_HOME` and a whole clarification completion
select the first unfinished verified Home unit. Completed live A remains complete
when interrupted B is selected. Unknown B delivery requests a grounded recap and
then full teaching; the recap cannot complete B. Finishing known full teaching
continues only inside the verified current batch. Only explicit Continue requests
another batch. Pause, stop, audio failure, checkpoint conflict and restoration
remove automatic run authority. A missing return source exposes
`source_unverified` and remains paused. Closing a panel preserves retained input.

`explanation-checkpoint.ts` defines the bounded checkpoint draft/parser and
ownership helpers. Drafts contain mode, experience, batch, return unit and the
four progress states with source/narration identities. They exclude audio,
playback flags, microphone state and cursors; limits are 128 ordered units and
64 KiB UTF-8. A null batch represents explicit pre-batch mode or default-mode exit.
Checkpoint success/failure/conflict events require the original experience,
epoch and intent. A failed write exposes `unavailable` without claiming a saved
revision. A conflict pauses without merging another writer's completed marks;
Resume or starting another experience in that root session cannot bypass it.

`RESTORE_CHECKPOINT` requires independently verified current source/batch targets
before any later explicit Resume can prepare work. Restoration itself emits no
preparation or playback work. I3 has no durable whole-speech delivery receipt:
saved started/completed states become uncertain even when narration metadata
matches. Delivery verification on reload remains an I4 dependency. A changed
`restorationSequence` identifies both successful and invalid restoration so
adapters can suppress writes triggered by restoration. Readable live content
survives unknown versions while automatic teaching remains disabled.

The workspace host remains default-disabled and supplies no live ports. These
contracts do not enable Quiet/Interactive, add narration/TTS, or prove real audio
delivery or learner understanding.

Explicit `EXIT_MODE` preserves readable context while setting `modeExited` and
revoking local teaching. Its ordinary checkpoint draft contains default mode;
Resume, coordinator input admission and Continue remain inactive until a new
explicit activation. A restored default-mode checkpoint preserves that exit.

## Overview

The workspace layout mounts one `[web/features/chat/ChatRuntimeProvider.tsx:ChatRuntimeProvider]` above route pages, so `/chat` → `/chat/[sessionId]` does not destroy the running client. Nested runtimes throw in development. `[web/components/workspaces/WorkspaceRuntimeBoundary.tsx:WorkspaceRuntimeBoundary]` keys this lifetime by URL workspace identity; account-principal changes also disconnect clients, abort trace requests, clear caches/pending state and reset the active session in `[web/features/chat/ChatStateAdapter.tsx:ChatStateAdapterProvider]`.

The request path is UI → `[web/features/chat/controllers/buildStartTurnInput.ts:buildStartTurnInput]` → state adapter runner → `[web/features/chat/transport/UnifiedTurnClient.ts:UnifiedTurnClient]` → `[web/features/chat/transport/TurnRuntimeClient.ts:TurnRuntimeClient]` → scoped `/ws`. The backend counterpart is `[deeptutor/api/routers/unified_ws.py:unified_websocket]`, which authenticates before accepting and dispatches the canonical v2 command models. Disconnect removes subscriptions, while backend turn execution has its own durable lifetime. The browser does not execute the turn locally.

### Open conversation on another browser

The published, visible saved Chat route checks scoped session activity every
three seconds and on focus, visibility restoration, or reconnect. A changed
server marker causes a background snapshot read when the local runtime is idle.
This discovers both a fast turn that already finished and a parked question in
an active turn. The existing turn subscription replays from its own turn ID
and continues receiving events. An active local submission keeps its runtime,
and the normal send path keeps the original submission ID for recovery.

The browser aborts a probe when its route leaves or becomes hidden and checks
the current route, account, workspace, and runtime generation before it applies
the response. Authorization loss clears the cached transcript and closes its
transport. Reopen the route or retry its load to check restored access. Drafts
remain browser-local. A saved message anchor can restore an
ancestral branch in the current browser. The current branch stays visible
during background refresh, and only an explicit branch switch persists a new
branch choice.

### Strict research return

A research connection result links back with `/chat/<session>?research_question=<Q>&research_branch=<B>&dt_workspace=<ws>`, built by `researchReturnHref` from the item's approved origin only (positive integer ids, the same workspace, a non-empty conversation id; otherwise there is no link). The parameters are deliberately not `message`, `study_message` or `branch`, so the Continue anchor effect above never sees them and stays unchanged. `researchReturnAnchor` ignores a link whose ids are missing, zero, negative or fractional, and the page then behaves as it did before.

Once the route is ready and the transcript has rendered, `ChatWorkspace` asks `planResearchReturn` for one of three outcomes. **Focus:** the approved answer `B` is on the visible path, the question `Q` is a real learner question on `B`'s chain (never a lesson Continue turn), so focus and scroll go to `[data-chat-message-id="Q"]`, which carries `data-research-return="question"` for a visible focus ring, and a screen-reader line reads "Returned to your original question." **Restore:** `B` is not visible but is a saved assistant reply whose chain contains `Q`, so the browser applies that one branch locally with `restoreBranchView` (at most once per visit, never persisted) and judges the result on the next render. **Unavailable:** the question or the answer is missing, `B` is not a reply, or `Q` is not on `B`'s chain. The page then shows "Original question or branch unavailable" and, only when the conversation is the one being viewed, **Open the conversation**; it never falls back to the question's own path, never picks another branch and never keeps a half-restored view.

Following the link sends no request of its own: the ask-hint read is skipped for that page visit, and no model call, playback, speech, microphone or Quiet or Interactive start or stop occurs. The scoped authorization that governs the conversation is unchanged.

**Entry points.** The reply action **Find a research connection** (`data-research-action="reply"`) is passed to `ChatMessageList` as `onFindResearch` only when the pilot flag, write access and a saved route are present, nothing is streaming and Quiet or Interactive is not active; it is shown on a settled saved reply in Chat and in the first Step by step stretch, and hidden on a lesson Continue stretch, a failed, cancelled or unsaved reply, and for a learner without write access. While Quiet or Interactive is active the transcript has no action; one button with the same label (`data-research-action="audio"`) sits beside the player and opens the same inline review for the latest settled reply. Opening that review starts no playback and changes no listening state. The review and its recovery region are mounted under their own React key, next to the study-review region.

### Command boundary

All commands carry `protocol_version: "2.0"`. Builders live in `[web/contracts/parse/turn-command.ts:buildStartTurn]`; exact generated shapes live in `[web/contracts/generated/turn-protocol.ts:ClientCommand]`.

| Command | Target and data | Delivery/response |
| --- | --- | --- |
| `start_turn` (`message` remains a schema alias) | Required content; optional session/workspace, capability/config/tools, model selection, attachments, resource references, reading/mastery/media context, parent/submission id, regeneration and consultation fields | Starts durable backend work, then subscribes; stream supplies session/turn binding. No `command_ack` policy in this transport. |
| `subscribe_turn` | turn id, `after_seq` default 0 | Read/replay subscription; does not start work. |
| `subscribe_session` | session id, `after_seq` default 0 | Observe session turn stream. |
| `resume_from` | turn id, **`seq`** default 0 | Resume durable suffix; the builder intentionally uses `seq`. |
| `unsubscribe` | turn and/or session id | Builder requires a target. |
| `cancel_turn` | turn id, stable command id | Server `command_ack` accepted/rejected verdict. |
| `regenerate` | session id, overrides object | Starts replacement work and subscribes; admission errors may have no turn stream. |
| `submit_user_reply` | turn id, text and/or `{questionId,text?}` answers, stable command id | Builder requires text or nonempty answers; server ACK distinguishes refusal from delivery uncertainty. |
| `user_input` | turn id, content, stable command id | Same acknowledged delivery policy. |
| `check_active_turn` | session id | `active_turn_info`, not a stream event. |
| `ping` | No target | Non-durable; `pong` is ignored by the UI adapter. |

`[web/features/chat/controllers/buildStartTurnInput.ts:buildStartTurnInput]` rejects empty content without attachments, negative consultation budget, invalid reading revision and nonfinite/negative media position. Runtime-owned configuration keys must use typed properties; an optional schema-key allowlist rejects unsupported capability configuration. It maps camel-case UI inputs to the canonical snake-case wire envelope and defaults capability to chat, tools to null and references to empty arrays.

### Inbound events and replay

`[web/contracts/parse/turn-event.ts:parseTurnEvent]` treats blank/heartbeat/ping frames as heartbeats, rejects malformed JSON/nonobjects/version mismatches and unknown event types, and validates each special envelope. The stream kinds are `stage_start`, `stage_end`, `thinking`, `observation`, `content`, `tool_call`, `tool_result`, `progress`, `sources`, `result`, `error`, `session`, `session_meta`, `wait_for_input`, `done`. Stream frames require a nonempty turn id, integer nonnegative sequence and finite timestamp; absent content/source/stage/session/metadata are normalized. Diagnostics expose safe keys/type/length rather than content or credentials.

The runtime retains `{turnId,afterSeq}`. Switching turn clears sequence/buffer/terminal state; same-turn React snapshots cannot rewind a live cursor. Frames at/below the cursor are discarded. Contiguous frames emit immediately and drain a sequence-indexed buffer. Gaps up to 32 are buffered and trigger replay after at most 250 ms; larger gaps request replay immediately. A nonterminal event schedules a 5-second suffix probe; `done` marks terminal and cancels probes. `active_turn_info` can establish a turn id without entering ordered stream delivery.

Connection states are idle/connecting/connected/recovering/stopped. Each socket has an identity/generation guard, so stale sockets cannot mutate the current runtime. On open the runtime first resumes the known cursor, then re-sends queued commands once for the new generation. Reconnection uses 250 ms exponential delay capped at 8 seconds with 0.8–1.2 jitter. Idle retries stop after five attempts, and hidden idle pages do not retry; an active turn remains eligible. Visibility/manual retry can reopen the connection. Browser socket events and scheduler/random dependencies are injectable.

For cancel/reply/user-input, a missing command id is generated once and retained across reconnect generations. ACK matches `command_id`, settles a waiter with `accepted`, clears its timeout and removes it from the queue; rejected ACK also reports a diagnostic. `sendAwaitingAck` has a default 30-second timeout: it removes the unsatisfied pending command and throws `[web/features/chat/transport/command-delivery.ts:CommandDeliveryError]`, allowing an answer card to reopen without silently sending that answer later. Stopping rejects pending waiters, clears queues/buffers/timers, closes the socket and marks stopped. This in-memory delivery queue is distinct from durable backend turn/event storage.

### Session reconciliation and terminal behavior

The adapter maintains per-session runners rather than one global socket. A `session` event binds the optimistic draft to the server session and moves its runner/recovery records. `session_meta` updates title/mastery identity/mode after server changes. `done` marks the local stream terminal, clears only a submission whose persisted user id is supplied, and swaps optimistic negative message ids/branch references in place through `[web/lib/turn-reconcile.ts:reconcileTurnIds]`. Completed old-server events without ids fall back to reloading the session. The socket remains open 15 seconds for post-turn metadata; sidebar refresh follows after 5 seconds.

`[web/features/chat/transport/UnifiedTurnClient.ts:UnifiedTurnClient]` supplies protocol version to legacy UI commands and projects validated server events into the UI model. Admission protocol errors (`start_turn_rejected`, `regenerate_rejected`, invalid command/JSON/version/type) become terminal UI errors because no `done` is guaranteed. A failed subscription remains recoverable. The adapter can restore a stashed assistant after rejected regeneration/resend, instead of treating admission failure as a new assistant answer.

Quiet transport alone is not proof of a failed turn: `[web/lib/chat-idle-recovery.ts:decideIdleTurnRecovery]` resubscribes a known active turn from its cursor, reconciles when its id is unknown, and leaves pending-user-input turns alone. Opening a parked waiting-input turn replays the live stream to recover its question card. `[web/lib/stream.ts:shouldAppendEventContent]` includes eligible agent-loop/final-response content, while explicit retraction markers cause `[web/lib/stream.ts:recomputeAnswerContent]` to omit rejected rounds. Trace preview compaction and lazy persisted trace loading have separate ownership in `trace/memory.ts` and the adapter.

Chat feature owns the state adapter, workspace/message/trace presentation and validated durable v2 turn transport. The feature coordinates persisted sessions with live event reduction.

Within the transcript, answer text, submission controls and speech ownership stay eager. Trace presentation, usage details, source-reference trees and credential/Partner draft cards load through explicit dynamic boundaries when their matching message metadata renders them. The transcript imports the small fold primitives directly. Chat and Mastery load the transcript in a separate client chunk, with session reads and the first Chat send warming the download. The scroll containers and chat runtime stay mounted while it loads. Turn navigation and the initial bottom alignment for a saved Chat session wait for the transcript’s layout commit. Later layout changes follow the reader’s existing scroll preference. The Reading companion imports the transcript eagerly.

### Explanation ownership foundation (I1, 2026-10-31)

`ChatWorkspace` lazily creates one page-local explanation coordinator and mounts
`ExplanationProvider` immediately inside `QuizFollowupProvider`, covering Home,
Little Aven and floating answers. `ExplanationBridge` is mounted beside the
existing follow-up bridge. Its production mount has **no ports** and the
coordinator defaults to disabled. No capability flag, mode control, narration,
voice, network call or change to existing chat/autoplay behavior is enabled by I1.

`model/explanation.ts` imports no React, UI, transport or storage. Its public
boundary is `dispatch`, stable immutable `getSnapshot`, `subscribe`, and a
synchronous `subscribeEffects` channel. Dispatch installs new ownership before
publishing stop/abort/preparation descriptors. Every work result must match the
experience, intent epoch/ID, exact target revision, job and playback attempt;
stale results do not publish a new snapshot. Home narration additionally needs
a persisted, successful, displayed receipt for a unit in the current batch.

The bridge injects typed work/cancellation ports; it stamps completion tokens,
aborts superseded work and fences callbacks after each asynchronous boundary.
It does not replay effects on mounting or rerendering. Control-port errors fail
closed, and provider errors become a safe error code. Disposal revokes only its
own current job, so explicit Resume can recover after port replacement. Old
cleanup errors cannot be attributed to a newer intent. Handoff of the same answer
changes only its view. Pause/stop/revocation/restoration remove run authority;
unknown delivery progress uses a recap after explicit resume. Only matching
whole delivery of full Home narration may mark a unit completed. Audio
completion never emits `REQUEST_BATCH`; only explicit `CONTINUE_REQUESTED` can.
Explicit Continue stops pending narration/playback for the displayed batch;
another Continue is ignored while that batch request is pending.

Input envelopes are immutable in-memory DTOs with sequence and submission
identity. I1 does not implement the durable retention ledger, admission protocol,
checkpoint CAS, verified narration/TTS, automatic return policy or real media
adapters. Those remain I2–I7 in the
[approved implementation design](../egm/conversational_explainer_implementation_design_v1.md).

### Input retention and admission (I2, 2026-10-31)

`model/retained-input.ts` owns immutable complete captures, one latest runnable
slot and recoverable superseded inputs. It exposes local/session fidelity using
the existing failed-submission store; incomplete recovered data is paused for
review. Uncertain retries keep the same ID and exact dispatched DTO. Intentionally
restored superseded input receives a new ID and intent. A matching failed/cancelled
prior-turn proof can authorize another attempt; this is not exactly-once generation.

`transport/SubmissionSettlementClient.ts` pins principal/workspace in settlement
requests. Its injected admission pump fences older dispatched/uncertain work
before current input starts, rechecks identity after every await, validates
receipts against known bindings and uses bounded named-busy backoff. `waiting`
keeps current input retained; `fenced_unadmitted` permits normal admission without
asserting an old pre-begin lease was released. Unknown outcomes remain recoverable.

Optional strict `TurnRuntimeClient` expectations bind the initial SESSION to its
submission and pin the admitted session/turn before cursor adoption. Foreign
CONTENT/ERROR/DONE and correlated admission errors cannot take a newer runner.
`UnifiedTurnClient` preserves the named busy error and its submission identity.
Existing ordinary clients keep their prior transport options. Controller and
composer acceptance/draft semantics are described in [context](context.md) and
[Home components](components-chat-home.md). No real explanation ports or mode
flags are activated by this slice.

## Key files

This contract owns 33 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/features/chat/model/retained-input.ts` | Complete immutable ledger, fidelity, recovery and submission-generation receipts |
| `web/features/chat/transport/SubmissionSettlementClient.ts` | Scope-pinned retirement client and injected latest-input admission pump |
| `web/features/chat/model/explanation.ts` | Pure explanation state/events/effects, identity checks and `createExplanationCoordinator` |
| `web/features/chat/components/ExplanationBridge.tsx` | `ExplanationBridge`, injected `ExplanationPorts`; no production ports in I1 |
| `web/features/chat/ChatRuntimeProvider.tsx` | `ChatRuntimeProvider` |
| `web/features/chat/ChatStateAdapter.tsx` | `SendMessageOptions`, `ResourceSelection`, `emptyResourceSelection`, `ChatState`, `SessionConfiguration`, `MessageAttachment`, `MessageRequestSnapshot`, `ReadingSelectionSnapshot`, `MessageItem`, `hydrateMessageAttachments`, `ChatStateAdapterProvider`, `useChatStateAdapter` |
| `web/features/chat/components/ChatWorkspace.tsx` | `ChatWorkspace` |
| `web/features/chat/components/turn/ProtocolMismatchNotice.tsx` | `ProtocolMismatchNoticeProps`, `ProtocolMismatchNotice` |
| `web/features/chat/components/turn/index.ts` | Re-export facade |
| `web/features/chat/controllers/buildStartTurnInput.ts` | `buildStartTurnInput`, `legacySendMessageInput` |
| `web/features/chat/controllers/pending-attachments.ts` | `PendingAttachment`, `AttachmentRejectionReason`, `AttachmentRejection`, `selectAttachmentFiles`, `fileToPendingAttachment` |
| `web/features/chat/controllers/reply-language-save.ts` | `waitForReplyLanguageSave` |
| `web/features/chat/controllers/useChatRouteSession.ts` | `routeSessionId`, `shouldRevalidateCachedSession`, `useChatRouteSession` |
| `web/features/chat/index.ts` | Re-export facade |
| `web/features/chat/messages/LazyChatMessageList.tsx` | `LazyChatMessageList`, `preloadChatMessageList` |
| `web/features/chat/messages/ChatMessageList.tsx` | `getModeBadgeLabel`, `GeneratedFileCards`, `AssistantMessage`, `RoughActionButton`, `CopyActionButton`, `PlayAudioButton`, `UserMessage`, `ChatMessageList` |
| `web/features/chat/messages/UsageFooter.tsx` | `UsageFooter` |
| `web/features/chat/messages/index.ts` | Re-export facade |
| `web/features/chat/messages/usage-summary.ts` | `UsageSummary`, `CallUsage`, `combineUsage`, `messageUsage`, `cumulativeMessageUsage` |
| `web/features/chat/model/protocol.ts` | `ClientCommand`, `ServerEvent`, `StreamEventType`, `LLMSelection`, `StreamEvent`, `StartTurnMessage`, `SubscribeTurnMessage`, `SubscribeSessionMessage`, `ResumeTurnMessage`, `UnsubscribeMessage`, `CancelTurnMessage`, `RegenerateMessage`, `SubmitUserReplyMessage`, `ChatMessage` |
| `web/features/chat/model/document-session.ts` | `DocumentPresentation`, `DocumentTarget`, `DocumentSessionState`, `DocumentSessionAction`, `INITIAL_DOCUMENT_SESSION`, `isPanelPresentation`, `hasDocumentTab`, `documentSessionReducer` |
| `web/features/chat/model/start-turn.ts` | `StartTurnInput`, `LegacySendMessageArguments` |
| `web/features/chat/selectors/attachment-processing.ts` | `AttachmentProcessingPhase`, `AttachmentProcessingItem`, `selectAttachmentProcessing` |
| `web/features/chat/trace/ActivityOrb.tsx` | `ChatActivityOrb` |
| `web/features/chat/trace/TracePresentation.tsx` | `CallTracePanel`, `StreamingStatus`, `TraceFlow`, `NestedTraceFlow`, `AssistantActivity`, `ResearchStagePanel` |
| `web/features/chat/trace/index.ts` | Re-export facade |
| `web/features/chat/trace/memory.ts` | `MAX_PREVIEW_EVENTS`, `MAX_PREVIEW_BYTES`, `MAX_LEGACY_PAYLOAD_CHARS`, `compactTracePreview`, `settleMessageTrace`, `TraceSettleAction`, `traceSettleAction`, `TraceSnapshot`, `MessageTraceMetadata`, `TraceCache` |
| `web/features/chat/trace/model.ts` | `TraceMetadata`, `ResearchStageId`, `ResearchStageCard`, `TraceItem`, `TraceDisplayItem`, `StreamingMode` |
| `web/features/chat/trace/selectors.ts` | `getTraceMeta`, `getTraceCallKind`, `getTraceRole`, `getTraceGroup`, `getCallProvider`, `getToolProvider`, `getLatestToolProgress`, `isTracePending`, `groupTraceEvents`, `isChatLoopAnswerContent`, `isRetractedRound`, `groupHasTraceSubstance`, `hasSettledFinalRound`, `selectTraceDisplayItems`, `hasRenderableCallTrace`, `detectStreamingMode` |
| `web/features/chat/transport/TurnRuntimeClient.ts` | `RuntimeConnectionState`, `RuntimeScheduler`, `TurnRuntimeClientOptions`, `TurnRuntimeClient` |
| `web/features/chat/transport/UnifiedTurnClient.ts` | `UnifiedTurnClient` |
| `web/features/chat/transport/command-delivery.ts` | `COMMAND_CONFIRMATION_FAILED`, `CommandDeliveryError` |
| `web/features/chat/transport/reconnect-policy.ts` | `reconnectDelay`, `shouldReconnect` |
| `web/features/chat/transport/socket.ts` | `SocketMessageEvent`, `TurnSocket`, `TurnSocketFactory`, `SOCKET_CONNECTING`, `SOCKET_OPEN`, `browserSocketFactory` |

## Interface

- web/features/chat/ChatRuntimeProvider.tsx: `[web/features/chat/ChatRuntimeProvider.tsx:ChatRuntimeProvider]` — `ChatRuntimeProvider({ children }: { children: ReactNode })`.
- web/features/chat/ChatStateAdapter.tsx: `[web/features/chat/ChatStateAdapter.tsx:SendMessageOptions]`; `[web/features/chat/ChatStateAdapter.tsx:ResourceSelection]`; `[web/features/chat/ChatStateAdapter.tsx:emptyResourceSelection]` — `emptyResourceSelection(): ResourceSelection`; `[web/features/chat/ChatStateAdapter.tsx:ChatState]`; `[web/features/chat/ChatStateAdapter.tsx:SessionConfiguration]`; `[web/features/chat/ChatStateAdapter.tsx:MessageAttachment]`; `[web/features/chat/ChatStateAdapter.tsx:MessageRequestSnapshot]`; `[web/features/chat/ChatStateAdapter.tsx:ReadingSelectionSnapshot]`; `[web/features/chat/ChatStateAdapter.tsx:MessageItem]`; `[web/features/chat/ChatStateAdapter.tsx:hydrateMessageAttachments]` — `hydrateMessageAttachments(attachments: SessionMessage["attachments"]): MessageAttachment[]`; `[web/features/chat/ChatStateAdapter.tsx:ChatStateAdapterProvider]` — `ChatStateAdapterProvider({ children, }: { children: React.ReactNode; })`; `[web/features/chat/ChatStateAdapter.tsx:useChatStateAdapter]` — `useChatStateAdapter()`.
- web/features/chat/components/ChatWorkspace.tsx: `[web/features/chat/components/ChatWorkspace.tsx:ChatWorkspace]` (default export) — `ChatWorkspace()`.
- web/features/chat/components/turn/ProtocolMismatchNotice.tsx: `[web/features/chat/components/turn/ProtocolMismatchNotice.tsx:ProtocolMismatchNoticeProps]`; `[web/features/chat/components/turn/ProtocolMismatchNotice.tsx:ProtocolMismatchNotice]` — `ProtocolMismatchNotice({ clientVersion, serverVersion, onReload, }: ProtocolMismatchNoticeProps)`.
- `web/features/chat/components/turn/index.ts` forwards `export { ProtocolMismatchNotice } from "./ProtocolMismatchNotice";`; `export type { ProtocolMismatchNoticeProps } from "./ProtocolMismatchNotice";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/chat/components/turn/ProtocolMismatchNotice.tsx:ProtocolMismatchNotice]`, `[web/features/chat/components/turn/ProtocolMismatchNotice.tsx:ProtocolMismatchNoticeProps]`.
- web/features/chat/controllers/buildStartTurnInput.ts: `[web/features/chat/controllers/buildStartTurnInput.ts:buildStartTurnInput]` — `buildStartTurnInput(input: StartTurnInput): StartTurnCommand`; `[web/features/chat/controllers/buildStartTurnInput.ts:legacySendMessageInput]` — `legacySendMessageInput(legacy: LegacySendMessageArguments, defaults: Omit< StartTurnInput, keyof LegacySendMessageArguments | "capabilityConfig" >): StartTurnInput`.
- web/features/chat/controllers/pending-attachments.ts: `[web/features/chat/controllers/pending-attachments.ts:PendingAttachment]`; `[web/features/chat/controllers/pending-attachments.ts:AttachmentRejectionReason]`; `[web/features/chat/controllers/pending-attachments.ts:AttachmentRejection]`; `[web/features/chat/controllers/pending-attachments.ts:selectAttachmentFiles]` — `selectAttachmentFiles(files: File[], existingBytes: number, limits: AttachmentLimits): { accepted: File[]; rejected: AttachmentRejection[] }`; `[web/features/chat/controllers/pending-attachments.ts:fileToPendingAttachment]` — `fileToPendingAttachment(file: File): Promise<PendingAttachment>`.
- web/features/chat/controllers/reply-language-save.ts: `[web/features/chat/controllers/reply-language-save.ts:waitForReplyLanguageSave]` — `waitForReplyLanguageSave(pending: Promise<void> | null, content: string, restoreDraft: (content: string) => void): Promise<boolean>`.
- web/features/chat/controllers/useChatRouteSession.ts: `[web/features/chat/controllers/useChatRouteSession.ts:routeSessionId]` — `routeSessionId(value: string | undefined): string | null`; `[web/features/chat/controllers/useChatRouteSession.ts:shouldRevalidateCachedSession]` — `shouldRevalidateCachedSession(input: { routeSessionId: string | null; selectedSessionId: string | null; hasCachedMessages: boolean; isStreaming: boolean; }): boolean`; `[web/features/chat/controllers/useChatRouteSession.ts:useChatRouteSession]` — `useChatRouteSession()`.
- `web/features/chat/index.ts` forwards `export { ChatRuntimeProvider } from "./ChatRuntimeProvider";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/chat/ChatRuntimeProvider.tsx:ChatRuntimeProvider]`.
- web/features/chat/messages/ChatMessageList.tsx: `[web/features/chat/messages/ChatMessageList.tsx:getModeBadgeLabel]` — `getModeBadgeLabel(capability?: string | null): string`; `[web/features/chat/messages/ChatMessageList.tsx:GeneratedFileCards]` — `GeneratedFileCards({ attachments, events, onOpen, }: { attachments: MessageAttachment[]; events?: StreamEvent[]; onOpen?: (attachment: MessageAttachment) => void; })`; `[web/features/chat/messages/ChatMessageList.tsx:AssistantMessage]`; `[web/features/chat/messages/ChatMessageList.tsx:RoughActionButton]` — `RoughActionButton({ icon: Icon, label, onClick, disabled, }: { icon: LucideIcon; label: string; onClick: () => void; disabled?: boolean; })`; `[web/features/chat/messages/ChatMessageList.tsx:CopyActionButton]` — `CopyActionButton({ content, onCopy, }: { content: string; onCopy: CopyHandler; })`; `[web/features/chat/messages/ChatMessageList.tsx:PlayAudioButton]` — `PlayAudioButton({ content, conversationKey, autoPlayFresh, }: { content: string; conversationKey?: string; autoPlayFresh: boolean; })`; `[web/features/chat/messages/ChatMessageList.tsx:UserMessage]`; `[web/features/chat/messages/ChatMessageList.tsx:ChatMessageList]`.
- web/features/chat/messages/UsageFooter.tsx: `[web/features/chat/messages/UsageFooter.tsx:UsageFooter]` — `UsageFooter({ turn, session }: { turn: UsageSummary; session: UsageSummary })`.
- `web/features/chat/messages/index.ts` forwards `export {
   AssistantMessage,
   ChatMessageList,
   CopyActionButton,
   GeneratedFileCards,
   PlayAudioButton,
   RoughActionButton,
   UserMessage,
   getModeBadgeLabel,
 } from "./ChatMessageList";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/chat/messages/ChatMessageList.tsx:AssistantMessage]`, `[web/features/chat/messages/ChatMessageList.tsx:ChatMessageList]`, `[web/features/chat/messages/ChatMessageList.tsx:CopyActionButton]`, `[web/features/chat/messages/ChatMessageList.tsx:GeneratedFileCards]`, `[web/features/chat/messages/ChatMessageList.tsx:PlayAudioButton]`, `[web/features/chat/messages/ChatMessageList.tsx:RoughActionButton]`, `[web/features/chat/messages/ChatMessageList.tsx:UserMessage]`, `[web/features/chat/messages/ChatMessageList.tsx:getModeBadgeLabel]`.
- web/features/chat/messages/usage-summary.ts: `[web/features/chat/messages/usage-summary.ts:UsageSummary]`; `[web/features/chat/messages/usage-summary.ts:CallUsage]`; `[web/features/chat/messages/usage-summary.ts:combineUsage]` — `combineUsage(summaries: UsageSummary[]): UsageSummary`; `[web/features/chat/messages/usage-summary.ts:messageUsage]` — `messageUsage(events?: StreamEvent[]): UsageSummary | null`; `[web/features/chat/messages/usage-summary.ts:cumulativeMessageUsage]` — `cumulativeMessageUsage(messages: { role: string; events?: StreamEvent[] }[]): UsageSummary[]`.
- web/features/chat/model/protocol.ts: `[web/features/chat/model/protocol.ts:ClientCommand]`; `[web/features/chat/model/protocol.ts:ServerEvent]`; `[web/features/chat/model/protocol.ts:StreamEventType]`; `[web/features/chat/model/protocol.ts:LLMSelection]`; `[web/features/chat/model/protocol.ts:StreamEvent]`; `[web/features/chat/model/protocol.ts:StartTurnMessage]`; `[web/features/chat/model/protocol.ts:SubscribeTurnMessage]`; `[web/features/chat/model/protocol.ts:SubscribeSessionMessage]`; `[web/features/chat/model/protocol.ts:ResumeTurnMessage]`; `[web/features/chat/model/protocol.ts:UnsubscribeMessage]`; `[web/features/chat/model/protocol.ts:CancelTurnMessage]`; `[web/features/chat/model/protocol.ts:RegenerateMessage]`; `[web/features/chat/model/protocol.ts:SubmitUserReplyMessage]`; `[web/features/chat/model/protocol.ts:ChatMessage]`.
- web/features/chat/model/start-turn.ts: `[web/features/chat/model/start-turn.ts:StartTurnInput]`; `[web/features/chat/model/start-turn.ts:LegacySendMessageArguments]`.
- web/features/chat/selectors/attachment-processing.ts: `[web/features/chat/selectors/attachment-processing.ts:AttachmentProcessingPhase]`; `[web/features/chat/selectors/attachment-processing.ts:AttachmentProcessingItem]`; `[web/features/chat/selectors/attachment-processing.ts:selectAttachmentProcessing]` — `selectAttachmentProcessing(messages: MessageWithEvents[], isStreaming: boolean): AttachmentProcessingItem[]`.
- web/features/chat/trace/ActivityOrb.tsx: `[web/features/chat/trace/ActivityOrb.tsx:ChatActivityOrb]` (default export) — `ChatActivityOrb({ mode }: { mode: StreamingMode })`.
- `web/features/chat/trace/ActivityOrb.tsx` forwards `export { MODE_TO_ORB, MODE_SPEED };`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state.
- web/features/chat/trace/TracePresentation.tsx: `[web/features/chat/trace/TracePresentation.tsx:CallTracePanel]` — `CallTracePanel({ events, isStreaming, nested = false, }: { events: StreamEvent[]; isStreaming?: boolean; // Kept for callers that render the rows inside their own framed shell; // rows are inline either way, ''nested'' only affects sub-row layout. nested?: boolean; })`; `[web/features/chat/trace/TracePresentation.tsx:StreamingStatus]`; `[web/features/chat/trace/TracePresentation.tsx:TraceFlow]` — `TraceFlow({ events, isStreaming, }: { events: StreamEvent[]; isStreaming?: boolean; })`; `[web/features/chat/trace/TracePresentation.tsx:NestedTraceFlow]` — `NestedTraceFlow({ events, isStreaming, }: { events: StreamEvent[]; isStreaming?: boolean; })`; `[web/features/chat/trace/TracePresentation.tsx:AssistantActivity]`; `[web/features/chat/trace/TracePresentation.tsx:ResearchStagePanel]` — `ResearchStagePanel({ events, isStreaming, }: { events: StreamEvent[]; isStreaming?: boolean; })`.
- `web/features/chat/trace/TracePresentation.tsx` forwards `export { getLatestToolProgress, getToolProvider } from "./selectors";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/chat/trace/selectors.ts:getLatestToolProgress]`, `[web/features/chat/trace/selectors.ts:getToolProvider]`.
- `web/features/chat/trace/index.ts` forwards `export type {
   ResearchStageCard,
   ResearchStageId,
   StreamingMode,
   TraceDisplayItem,
   TraceItem,
   TraceMetadata,
 } from "./model";`; `export {
   detectStreamingMode,
   getLatestToolProgress,
   getToolProvider,
   getTraceCallKind,
   getTraceGroup,
   getTraceMeta,
   getTraceRole,
   groupTraceEvents,
   hasRenderableCallTrace,
   isRetractedRound,
   isTracePending,
   selectTraceDisplayItems,
 } from "./selectors";`; `export {
   AssistantActivity,
   CallTracePanel,
   NestedTraceFlow,
   ResearchStagePanel,
   StreamingStatus,
   TraceFlow,
 } from "./TracePresentation";`. Owning implementations are identified by these module specifiers; the facade does not create separate runtime state. Owning declarations: `[web/features/chat/trace/model.ts:ResearchStageCard]`, `[web/features/chat/trace/model.ts:ResearchStageId]`, `[web/features/chat/trace/model.ts:StreamingMode]`, `[web/features/chat/trace/model.ts:TraceDisplayItem]`, `[web/features/chat/trace/model.ts:TraceItem]`, `[web/features/chat/trace/model.ts:TraceMetadata]`, `[web/features/chat/trace/selectors.ts:detectStreamingMode]`, `[web/features/chat/trace/selectors.ts:getLatestToolProgress]`, `[web/features/chat/trace/selectors.ts:getToolProvider]`, `[web/features/chat/trace/selectors.ts:getTraceCallKind]`, `[web/features/chat/trace/selectors.ts:getTraceGroup]`, `[web/features/chat/trace/selectors.ts:getTraceMeta]`, `[web/features/chat/trace/selectors.ts:getTraceRole]`, `[web/features/chat/trace/selectors.ts:groupTraceEvents]`, `[web/features/chat/trace/selectors.ts:hasRenderableCallTrace]`, `[web/features/chat/trace/selectors.ts:isRetractedRound]`, `[web/features/chat/trace/selectors.ts:isTracePending]`, `[web/features/chat/trace/selectors.ts:selectTraceDisplayItems]`, `[web/features/chat/trace/TracePresentation.tsx:AssistantActivity]`, `[web/features/chat/trace/TracePresentation.tsx:CallTracePanel]`, `[web/features/chat/trace/TracePresentation.tsx:NestedTraceFlow]`, `[web/features/chat/trace/TracePresentation.tsx:ResearchStagePanel]`, `[web/features/chat/trace/TracePresentation.tsx:StreamingStatus]`, `[web/features/chat/trace/TracePresentation.tsx:TraceFlow]`.
- web/features/chat/trace/memory.ts: `[web/features/chat/trace/memory.ts:MAX_PREVIEW_EVENTS]`; `[web/features/chat/trace/memory.ts:MAX_PREVIEW_BYTES]`; `[web/features/chat/trace/memory.ts:MAX_LEGACY_PAYLOAD_CHARS]`; `[web/features/chat/trace/memory.ts:compactTracePreview]` — `compactTracePreview(events: StreamEvent[], maxEvents = MAX_PREVIEW_EVENTS, maxBytes = MAX_PREVIEW_BYTES): { events: StreamEvent[]; truncated: boolean }`; `[web/features/chat/trace/memory.ts:settleMessageTrace]` — `settleMessageTrace(events: StreamEvent[], turnId: string | null, bounds?: MessageTraceMetadata): { events: StreamEvent[]; trace: MessageTraceMetadata }`; `[web/features/chat/trace/memory.ts:TraceSettleAction]`; `[web/features/chat/trace/memory.ts:traceSettleAction]` — `traceSettleAction(message: { id?: number; role: string; events?: StreamEvent[]; trace?: MessageTraceMetadata; }, settledMessageId: number): TraceSettleAction`; `[web/features/chat/trace/memory.ts:TraceSnapshot]`; `[web/features/chat/trace/memory.ts:MessageTraceMetadata]`; `[web/features/chat/trace/memory.ts:TraceCache]` — `TraceCache { retain(key: string, snapshot: TraceSnapshot): Array<[string, TraceSnapshot]>; release(key: string): TraceSnapshot | undefined; has(key: string): boolean; clear(): void; releaseExcept(keyPrefix: string): Array<[string, TraceSnapshot]>; size(): number }`.
- web/features/chat/trace/model.ts: `[web/features/chat/trace/model.ts:TraceMetadata]`; `[web/features/chat/trace/model.ts:ResearchStageId]`; `[web/features/chat/trace/model.ts:ResearchStageCard]`; `[web/features/chat/trace/model.ts:TraceItem]`; `[web/features/chat/trace/model.ts:TraceDisplayItem]`; `[web/features/chat/trace/model.ts:StreamingMode]`.
- web/features/chat/trace/selectors.ts: `[web/features/chat/trace/selectors.ts:getTraceMeta]` — `getTraceMeta(event: StreamEvent): TraceMetadata`; `[web/features/chat/trace/selectors.ts:getTraceCallKind]` — `getTraceCallKind(events: StreamEvent[]): string`; `[web/features/chat/trace/selectors.ts:getTraceRole]` — `getTraceRole(events: StreamEvent[]): string`; `[web/features/chat/trace/selectors.ts:getTraceGroup]` — `getTraceGroup(events: StreamEvent[]): string`; `[web/features/chat/trace/selectors.ts:getCallProvider]` — `getCallProvider(events: StreamEvent[]): string`; `[web/features/chat/trace/selectors.ts:getToolProvider]` — `getToolProvider(events: StreamEvent[]): ToolProvider | null`; `[web/features/chat/trace/selectors.ts:getLatestToolProgress]` — `getLatestToolProgress(events: StreamEvent[]): string`; `[web/features/chat/trace/selectors.ts:isTracePending]` — `isTracePending(events: StreamEvent[]): boolean`; `[web/features/chat/trace/selectors.ts:groupTraceEvents]` — `groupTraceEvents(events: StreamEvent[]): TraceItem[]`; `[web/features/chat/trace/selectors.ts:isChatLoopAnswerContent]` — `isChatLoopAnswerContent(event: StreamEvent): boolean`; `[web/features/chat/trace/selectors.ts:isRetractedRound]` — `isRetractedRound(events: StreamEvent[]): boolean`; `[web/features/chat/trace/selectors.ts:groupHasTraceSubstance]` — `groupHasTraceSubstance(events: StreamEvent[]): boolean`; `[web/features/chat/trace/selectors.ts:hasSettledFinalRound]` — `hasSettledFinalRound(events: StreamEvent[]): boolean`; `[web/features/chat/trace/selectors.ts:selectTraceDisplayItems]` — `selectTraceDisplayItems(traceGroups: TraceItem[]): TraceDisplayItem[]`; `[web/features/chat/trace/selectors.ts:hasRenderableCallTrace]` — `hasRenderableCallTrace(events: StreamEvent[]): boolean`; `[web/features/chat/trace/selectors.ts:detectStreamingMode]` — `detectStreamingMode(events: StreamEvent[], hasFinalContent: boolean, isStreaming: boolean): StreamingMode`.
- web/features/chat/transport/TurnRuntimeClient.ts: `[web/features/chat/transport/TurnRuntimeClient.ts:RuntimeConnectionState]`; `[web/features/chat/transport/TurnRuntimeClient.ts:RuntimeScheduler]`; `[web/features/chat/transport/TurnRuntimeClient.ts:TurnRuntimeClientOptions]`; `[web/features/chat/transport/TurnRuntimeClient.ts:TurnRuntimeClient]` — `TurnRuntimeClient { state(): RuntimeConnectionState; cursor(): { turnId: string | null; afterSeq: number }; connect(): void; setResumeCursor(turnId: string | null, afterSeq: number): void; setPageVisible(visible: boolean): void; send(command: ClientCommand, options: { durable?: boolean } = {}): void; sendAwaitingAck(command: ClientCommand): Promise<boolean>; cancel(command: ClientCommand): void; ping(): void; manualRetry(): void; stop(): void }`.
- web/features/chat/transport/UnifiedTurnClient.ts: `[web/features/chat/transport/UnifiedTurnClient.ts:UnifiedTurnClient]` — `UnifiedTurnClient { connected(): boolean; setResumeState(turnId: string | null, seq: number): void; connect(): void; send(message: OutboundTurnCommand): void; sendAwaitingAck(message: OutboundTurnCommand): Promise<boolean>; disconnect(): void }`.
- web/features/chat/transport/command-delivery.ts: `[web/features/chat/transport/command-delivery.ts:COMMAND_CONFIRMATION_FAILED]`; `[web/features/chat/transport/command-delivery.ts:CommandDeliveryError]` — `CommandDeliveryError { }`.
- web/features/chat/transport/reconnect-policy.ts: `[web/features/chat/transport/reconnect-policy.ts:reconnectDelay]` — `reconnectDelay(attempt: number, random: () => number = Math.random): number`; `[web/features/chat/transport/reconnect-policy.ts:shouldReconnect]` — `shouldReconnect(input: { attempt: number; activeTurnId: string | null; pageVisible: boolean; }): boolean`.
- web/features/chat/transport/socket.ts: `[web/features/chat/transport/socket.ts:SocketMessageEvent]`; `[web/features/chat/transport/socket.ts:TurnSocket]`; `[web/features/chat/transport/socket.ts:TurnSocketFactory]`; `[web/features/chat/transport/socket.ts:SOCKET_CONNECTING]`; `[web/features/chat/transport/socket.ts:SOCKET_OPEN]`; `[web/features/chat/transport/socket.ts:browserSocketFactory]` — `browserSocketFactory(url: string): TurnSocket`.

### Selection triggers and visible path (PR1)

- `ChatWorkspace.handleMessagesSelection` is also triggered by `onPointerUp` and by a 150 ms debounced document `selectionchange` scoped to the messages container. The min-length and same-message rules are unchanged, and there is still a single affordance.
- `visibleMessageIds` (`buildVisiblePath(state.messages, state.selectedBranches)`) is passed to `SessionViewerPanel` for the `ok` / `off_branch` derivation.

### Lesson reader (PR2, spec/egm/design_draft.md TP2.3-TP2.6)

- **State (`ChatStateAdapter.tsx`).**
  - `MessageItem.lessonUnits?: LessonUnitsMeta`; the session entry and `ChatState` carry `lessonMode` (`preferences.lesson_mode`), set on load and by `SET_LESSON_MODE`.
  - Hydration keeps `rawContent` (the raw stored text) for assistant rows and copies `metadata.lesson_units`. Spans index `rawContent`, never the display `content`.
  - `RECONCILE_TURN` carries `lessonUnits` (and `lessonFigures`, set only next to units, from the figure writer) from the DONE metadata and trims the live `rawContent` so its outer whitespace matches the server's stripped text.
  - `cancelStreamingTurn` refetches after `STREAM_END(cancelled)` so the stored units and the message id arrive. The server stores the partial before it closes the turn, so the client polls `getSession` with delays `CANCEL_REFETCH_DELAYS_MS` (0, 0.3, 0.7, 1.5, 3 s) until the session lists no active turn, then calls `loadSessionRef.current(sessionId, { revalidate: true })`. Refetching earlier would replace the partial on screen with a transcript that does not have it yet. If the server never settles, nothing is refetched: the partial stays as shown, readable, with provisional units that cannot be explored.
  - `setLessonMode(enabled)` calls `updateSessionLessonMode` and stores the saved value.
- **`ChatWorkspace`.**
  - It reads `getLessonCapabilities().reader`. While the flag is on, the header shows a "Lesson mode" toggle (disabled for a draft with no session id).
  - `lessonReader = reader flag && state.lessonMode` is passed to `ChatMessageList`.
  - `exploreLessonUnit(messageId, unit, text)` calls `openSelectionTutorTab` with `selectedText` = the unit text (normalised, cut to 500 code points), `sourceMessageId`, `unitContract: "lu1"`, `unitId` and `unitHash: unitHash(text)` (full SHA-256).
  - **Learning actions (Slice 2).** It also reads `getLessonCapabilities().selection_actions`. When that list is non-empty, the selection prompt (which now also records the selection's bounding box, `rect`) is rendered by `SelectionLearningLayer` ([components-chat-home](components-chat-home.md)) instead of the single "Ask Little Aven" button. Actions are offered only on assistant messages; they are disabled with "Available when this reply finishes" while the source has a non-positive (optimistic) id or is the reply still streaming.
- **`ChatMessageList` / `AssistantMessage`.**
  - With `lessonReader`, the plain body, and a segment-layout answer block that equals the whole `msg.content`, render `LessonUnits` instead of `AssistantResponse`. Both renderers receive the same message-local evidence events and citation open handler. Completed lesson output remains available to the explanation player when either a single passage or a paired comparison accompanies it.
  - The message segment extractor treats successful `reader_compare` results as lazy evidence cards. A comparison around answer prose keeps that prose visible. The open handler for citations stays the existing document panel path. The separate `onQuestionEvidence` callback prefills the current composer with the interpretation question and the learner's selected excerpts.
  - Process fold, research, quiz and visualise branches are untouched.
  - Only a positive integer message id can explore; otherwise `exploreDisabledReason` is "Available when this part finishes".
- **Known limits.** There is no custom scroll restoration on a rebuild. A streamed message whose live text differs from the stored text beyond outer whitespace (think tags, zh emphasis repair) fails span validation and renders whole. A segment layout whose answer block is only part of the message renders as today.

### Lesson Continue (PR3, spec/egm/design_draft.md TP4.3-TP4.4)

- **Request.** `StartTurnInput.lessonContinue?: {stretchMessageId: number | string}`; `buildStartTurnInput` maps it to `lesson_continue: {stretch_message_id}` and omits it otherwise. `SendMessageOptions` and `MessageRequestSnapshot` carry it too, so a resend or regenerate of a Continue turn replays the same stretch id. The tutor thread's own `start_turn` never sends it, and the client never sends a summary.
- **State.**
  - `MessageItem.lesson?: {stretch, next}` comes from `metadata.lesson` on hydration and from the DONE metadata in `RECONCILE_TURN`.
  - `MessageItem.lessonContinue` is true on a user row whose metadata has the key `lesson_summary` (even when null), and on the optimistic row of a Continue send.
- **`ChatWorkspace`.**
  - It reads `getLessonCapabilities().generation` and passes `lessonGeneration`, `lessonMode` and `onContinueLesson` to `ChatMessageList`.
  - `continueLesson(id)` calls `sendMessage(t("Continue the lesson."), ..., {lessonContinue: {stretchMessageId: id}})`, the same call path as the mastery card replies, and does nothing while a turn is streaming.
- **`ChatMessageList`.**
  - Continue renders under the last assistant row on the visible path only when:
    - the generation flag and `lessonMode` are on;
    - no turn is streaming;
    - `lesson.stretch === true` and `lesson.next` is non-empty;
    - the id is a positive integer.
  - A `lessonContinue` user row (not a failed submission) renders as a divider. The wrapper keeps `data-chat-message-id` and `data-chat-message-role`, and adds `data-lesson-continue-divider`.
- **Known limit.** Continue is hidden in a reply language the server does not detect the marker for (anything but en and zh), because `lesson.next` is absent.

### Teach me this step by step (PR3, spec/egm/design_draft.md TP4.2 fallback)

- **Request.**
  - `StartTurnInput.lessonStart?: boolean` maps to `lesson_start: true`, and the key is omitted otherwise, so ordinary sends are unchanged.
  - `SendMessageOptions` and `MessageRequestSnapshot` carry `lessonStart`, which is also read back from a stored snapshot. A failed-submission retry, a resend and a regenerate therefore repeat the intent.
- **Local state.** `sendMessage` dispatches `SET_LESSON_MODE` for the session key it sends on. The draft entry is re-keyed to the server session id by `BIND_SERVER_SESSION` with its fields, so `lessonMode` survives the `/chat` to `/chat/<id>` hop. The PATCH endpoint is not called; the server persists the mode with the turn. If the submission never reaches the server, the local flag is wrong until the next session load.
- **`ChatWorkspace`.**
  - `handleSend(content, lessonStart = false)` adds `lessonStart: true` to the `sendMessage` options only when set.
  - `onSendLessonStart` is passed to the composer only when the generation flag is on, `workspaceMode` is empty and the active capability is plain chat.
- **User row.** A user row whose `requestSnapshot.lessonStart` is true shows a small "Step-by-step lesson" label (`[data-lesson-start-label]`).

## Depends on / used by

External imports: `i18next`, `lucide-react`, `next/dynamic`, `next/link`, `next/navigation`, `react`, `react-dom`, `react-i18next`.
Cross-contract implementation dependencies: `web/components/activity/index.ts`, `web/components/agents/agent-icons.tsx`, `web/components/chat/HistorySessionPicker.tsx`, `web/components/chat/QuestionBankPicker.tsx`, `web/components/chat/home/AskUserOptions.tsx`, `web/components/chat/home/ChatComposer.tsx`, `web/components/chat/home/ContextReferenceTree.tsx`, `web/components/chat/home/LazySessionViewerPanel.tsx`, `web/components/chat/home/PartnerDraftCard.tsx`, `web/components/chat/home/ResourceReuse.tsx`, `web/components/chat/home/SessionActivityPanel.tsx`, `web/components/chat/home/SessionLoadingView.tsx`, `web/components/chat/home/SetupCredentialCard.tsx`, `web/components/chat/home/StarterSuggestions.tsx`, `web/components/chat/home/TurnNavigator.tsx`, `web/components/chat/preview/FilePreviewDrawer.tsx`, `web/components/chat/preview/previewerFor.ts`, `web/components/common/AssistantResponse.tsx`, `web/components/common/InlineFileCard.tsx`, `web/components/common/MarkdownRenderer.tsx`, `web/context/AppShellContext.tsx`, `web/context/GeogebraTabContext.tsx`, `web/context/QuizFollowupContext.tsx`, `web/context/app-shell-storage.ts`, `web/contracts/generated/turn-protocol.ts`, `web/contracts/parse/turn-command.ts`, `web/contracts/parse/turn-event.ts`, `web/features/capabilities/presentation.tsx`, `web/features/capabilities/useCapabilityCatalog.ts`, `web/features/knowledge/api/catalog.ts`, `web/features/settings/store/index.ts`, `web/hooks/useChatAutoScroll.ts`, `web/hooks/useChatWorkspaces.ts`, `web/hooks/useComposerResources.ts`, `web/hooks/useConnectedAgentKinds.ts`, `web/hooks/useConsultationReference.ts`, `web/hooks/useContextBudget.ts`, `web/hooks/useLLMOptions.ts`, `web/hooks/useMeasuredHeight.ts`, `web/hooks/useSetupSync.ts`, `web/hooks/useVoiceAutoplay.ts`, `web/hooks/useWorkspaceBinding.ts`, `web/lib/api.ts`, `web/lib/ask-user-state.ts`, `web/lib/attachment-limits.ts`, `web/lib/book-references.ts`, `web/lib/chat-export.ts`, `web/lib/chat-idle-recovery.ts`, `web/lib/chat-launch-intent.ts`, `web/lib/chat-outline.ts`, `web/lib/chat-resend.ts`, `web/lib/clipboard.ts`, `web/lib/composer-keyboard.ts`, `web/lib/conversation-notebook-save.ts`, `web/lib/course-handoff.ts`, `web/lib/courses-api.ts`, `web/lib/deep-research-report.ts`, `web/lib/doc-attachments.ts`, `web/lib/failed-submissions.ts`, `web/lib/file-attachments.ts`, `web/lib/knowledge-helpers.ts`, `web/lib/learning-routes.ts`, `web/lib/markdown-display.ts`, `web/lib/mastery-handoff.ts`, `web/lib/mastery-question.ts`, `web/lib/math-animator-types.ts`, `web/lib/message-branches.ts`, `web/lib/message-content.ts`, `web/lib/notebook-selection-types.ts`, `web/lib/notifications.ts`, `web/lib/optimistic-id.ts`, `web/lib/partner-draft.ts`, `web/lib/pending-prompt.ts`, `web/lib/quiz-types.ts`, `web/lib/random-uuid.ts`, `web/lib/reading-citations.ts`, `web/lib/reading-reader-action.ts`, `web/lib/reading-references.ts`, `web/lib/reading-turn-state.ts`, `web/lib/recovery-principal.ts`, `web/lib/research-types.ts`, `web/lib/resource-reuse.ts`, `web/lib/selection-tutor.ts`, `web/lib/send-retry.ts`, `web/lib/session-api.ts`, `web/lib/session-load.ts`, `web/lib/session-title.ts`, `web/lib/setup-signals.ts`, `web/lib/space-items.ts`, `web/lib/stream.ts`, `web/lib/subagents-api.ts`, `web/lib/tools-settings.ts`, `web/lib/trace-timing.ts`, `web/lib/trace-tools.ts`, `web/lib/turn-reconcile.ts`, `web/lib/use-ime-composing.ts`, `web/lib/visualize-types.ts`, `web/lib/voice-settings.ts`, `web/lib/workspace-mode.ts`, `web/lib/workspace-scope.ts`, `web/shared/api/errors.ts`, `web/shared/storage/index.ts`, `web/shared/ui/Tooltip.tsx`, `web/shared/ui/index.ts`.
Observed direct importers: `web/app/(workspace)/chat/[sessionId]/page.tsx`, `web/app/(workspace)/chat/page.tsx`, `web/app/(workspace)/layout.tsx`, `web/app/(workspace)/learning/books/components/BookChatPanel.tsx`, `web/app/(workspace)/partners/new/page.tsx`, `web/app/(workspace)/whisper/page.tsx`, `web/components/chat/home/AskUserOptions.tsx`, `web/components/chat/home/AttachmentProcessingStatus.tsx`, `web/components/chat/home/ChatComposer.tsx`, `web/components/chat/home/ConsultationTabBody.tsx`, `web/components/chat/home/MasterySourcePresentation.tsx`, `web/components/chat/home/ModelSelector.tsx`, `web/components/chat/home/SessionActivityPanel.tsx`, `web/components/chat/home/SessionViewerPanel.tsx`, `web/components/chat/home/StandaloneComposer.tsx`, `web/components/chat/home/SubagentRunTranscript.tsx`, `web/components/chat/home/SubagentTabBody.tsx`, `web/components/chat/home/TurnNavigator.tsx`, `web/components/common/AssistantResponse.tsx`, `web/components/common/InlineFileCard.tsx`, `web/components/memory/MemoryRunPanel.tsx`, `web/components/memory/useMemoryRun.ts`, `web/components/partners/PartnerChat.tsx`, `web/components/partners/PartnerConfigure.tsx`, `web/components/partners/PartnerModelPicker.tsx`, `web/components/partners/PartnerModelSelect.tsx`, `web/components/partners/group/GroupSidePanel.tsx`, `web/components/partners/group/useGroupSession.ts`, `web/components/quiz/QuizFollowupTabBody.tsx`, `web/components/reading/workspace/ReadingCompanion.tsx`, `web/components/reading/workspace/ReadingComposer.tsx`, `web/components/reading/workspace/ReadingWorkspace.tsx`, `web/components/reading/workspace/useReadingWorkspace.ts`, `web/components/sidebar/WorkspaceSidebar.tsx`, `web/components/space/learning/MasteryComposer.tsx`, `web/components/space/learning/MasteryStudy.tsx`, `web/context/QuizFollowupContext.tsx`, `web/features/co-writer/components/CoWriterWorkspace.tsx`, `web/hooks/use-card-submission.ts`, `web/hooks/useContextBudget.ts`, `web/hooks/useMasteryStudySession.ts`, `web/hooks/useResearchOutlineContinuation.ts`, `web/hooks/useSetupSync.ts`, `web/hooks/useWorkspaceChatActions.ts`, `web/lib/ask-user-state.ts`, `web/lib/chat-outline.ts`, `web/lib/conversation-notebook-save.ts`, `web/lib/course-handoff.ts`, `web/lib/deep-research-report.ts`, `web/lib/llm-options-state.ts`, `web/lib/llm-options.ts`, `web/lib/mastery-handoff.ts`, `web/lib/mastery-question.ts`, `web/lib/partner-chat-draft.ts`, `web/lib/partner-draft.ts`, `web/lib/partner-groups-api.ts`, `web/lib/partners-api.ts`, `web/lib/session-activity.ts`, `web/lib/session-api.ts`, `web/lib/setup-signals.ts`, `web/lib/stream.ts`, `web/lib/trace-timing.ts`.

## Invariants

- `[web/features/chat/transport/TurnRuntimeClient.ts:TurnRuntimeClient]` admits stream events only in increasing contiguous sequence order; duplicate/replayed frames never advance twice. Sequence state is per turn.
- Replay/ACK/control envelopes are separate: ACK/protocol-error/active-turn-info are not inserted into the ordered stream buffer, and pong is ignored.
- Acknowledgement refusal (`false`) is distinct from local delivery uncertainty (`CommandDeliveryError`). Commands with ACK policy retain their ids across resends; timed-out replies are removed.
- Durable persistence/recovery is backend-owned. Browser buffering and parsing do not establish that every live frame was synchronously persisted: backend journal publication precedes buffered writes and terminal publication requires a flush.

- `[web/features/chat/ChatRuntimeProvider.tsx:ChatRuntimeProvider]` has an explicit failure branch: `throw new Error( "ChatRuntimeProvider cannot be nested; scope one runtime per route subtree", );`.
- `[web/features/chat/ChatStateAdapter.tsx:ChatStateAdapterProvider]` has an explicit failure branch: `throw new Error("Unsupported reply language");`.
- `[web/features/chat/ChatStateAdapter.tsx:useChatStateAdapter]` has an explicit failure branch: `throw new Error( "useChatStateAdapter must be inside ChatStateAdapterProvider", );`.
- `[web/features/chat/controllers/buildStartTurnInput.ts:invalid]` has an explicit failure branch: `throw new ApiError({ code: "invalid_turn_input", message, retryable: false, scope: "turn", });`.
- `[web/features/chat/transport/TurnRuntimeClient.ts:TurnRuntimeClient]` has an explicit failure branch: `throw new TypeError("afterSeq is invalid");`.

## Side Effects

- `web/features/chat/ChatStateAdapter.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`, `setTimeout`, `runner.client.send`, `ensureRunner(key).client.send`, `setInterval`.
- `web/features/chat/components/ChatWorkspace.tsx`: explicit calls to `browserStorage.readRaw`, `browserStorage.writeRaw`, `setTimeout`, `window.addEventListener`, `window.removeEventListener`, `router.replace`, `requestAnimationFrame`, `cancelAnimationFrame`, `document.addEventListener`, `document.removeEventListener`.
- `web/features/chat/messages/ChatMessageList.tsx`: explicit calls to `setTimeout`, `URL.revokeObjectURL`, `apiFetch`, `URL.createObjectURL`.
- `web/features/chat/messages/UsageFooter.tsx`: explicit calls to `window.addEventListener`, `window.removeEventListener`, `document.addEventListener`, `document.removeEventListener`.
- `web/features/chat/transport/TurnRuntimeClient.ts`: explicit calls to `socket.addEventListener`, `this.send`, `this.socket?.close`, `socket?.close`, `this.socket.send`.
- `web/features/chat/transport/UnifiedTurnClient.ts`: explicit calls to `this.runtime.send`.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.


### Companion ordinary turn binding

The existing adapter accepts a companion start only for the reviewed principal, raw and canonical workspace, selected native conversation, ordinary capability and current operation. An exact granted profile/model and fresh client submission ID enter the ordinary snapshot and native v2 start builder. The same-key start slot is taken synchronously across composer and companion calls. On an occupied conversation the losing submission is blocked. A guarded start can replace an idle ordinary runner. Its URL pins the raw workspace selector and canonical workspace/account expectations for every generation. Canonical General is encoded in the existing payload field.

The socket makes one physical start attempt after a bounded wait. A stale or closed pre-write attempt is known unsent. A successful write is locally queued. A throwing write is uncertain. Reconnect resumes the native cursor and never replays a companion start or guarded cancel. The transient selected binding follows the matching native session promotion and terminal turn/message IDs. It carries no provider settlement receipt. The optimistic companion assistant row suppresses fresh-reply autoplay, including when terminal IDs are absent. ID reconciliation and matched history revalidation preserve that suppression. Manual read-aloud and ordinary-origin fresh replies retain their normal controls.

Companion cancel requires a current selected binding, assigned turn ID, the original runner and its qualified physical generation. Only the matching accepted command acknowledgement yields acknowledged. A refusal yields refused and loss or timeout yields unknown. Acknowledgement does not terminate the conversation projection. The native matching terminal stream owns that state.


The main Workspace opts the ordinary composer into a local admission callback. The callback checks the original editor and resource selection while the session slot is held, then consumes that draft before native optimistic persistence. Preparation, card replies and file reads can outlive an edit. An edit or owner change invalidates the original claim, and a reply with uncertain delivery keeps its editor. The callback stays out of request snapshots and wire frames. The selected adapter state exposes the original key and submission of an actual draft-to-server promotion so the editor can retain its lifetime on that transition. The workspace-draft store owns conditional persistence separately.

A generation loss before the first BIND leaves a written start uncertain. For an already known session, recovery can read its existing transcript and correlate a unique native submission and its persisted assistant child and turn. A missing native session address or ambiguous history leaves the binding uncertain. A retired runner can never advance its successor’s cursor. During the 15-second post-DONE grace period a follow-up takes its own socket and cursor immediately. From DONE onward, even before replacement, that socket consumes only its original account, workspace, session and turn’s ordered suffix. It applies only the generated title to session state. Account replacement or provider teardown closes both sockets, and the original deadline closes only the completed socket.


A locally uncertain start retains the submission slot without adding a terminal error to the conversation. A matching late BIND restores its running projection. Guarded active-turn and protocol-error envelopes are checked before replay cursor or presentation changes. A delayed native history read can affect only its captured runner and binding. Each missing-ID reply remains visible until the transcript identifies that particular submission, assistant child and turn. A distinct persisted turn beneath that reply on the selected branch retires its active binding while the earlier row keeps its autoplay suppression.


When a foreground native session load identifies a different active turn, the adapter retires the original companion runner before applying the snapshot. Its replacement ordinary runner starts with the active ID from the response and resumes that turn directly on open. A background read cannot displace a still-running guarded owner.


Every newly created recovery runner, including one opened after a completed turn's title grace expired, queues its initial subscribe_turn for the active turn returned by native history before connecting. A parked card can retain the prior turn address in local state. That address cannot seed the next connection. The read owner admits only its selected session/turn frames, and a fresh ordinary start uses its own runner.


### Recovered assistant rows, November 13, 2026

A native session read can identify a running turn before its message rows appear. ChatStateAdapter projects that turn's replay into the assistant identified by its native trace, events or the active summary's assistant ID. When history lacks that evidence, the adapter creates a separate local assistant. ChatMessageList displays it after the selected transcript and keeps its native parent unknown until matching DONE or history supplies the relationship. An actual user row enters through native history. An older companion answer retains its text and autoplay suppression. A fresh ordinary recovery answer follows ordinary playback behavior.

Matching DONE supplies the recovered assistant and user IDs independently. A legacy completion keeps its local reply visible through a lagging read. Its temporary ID cannot address a native message. Exact later history takes its place, and a stale active summary for the just-finished owner cannot reopen that subscription. A subsequent ordinary send continues from the visible reply and uses its persisted ID when available.

An in-flight recovery keeps its socket-bound turn identity across a foreground read that already reports the session completed. Its remaining frames still update the same assistant.

### Foreground history during native turn recovery, November 13, 2026

The recovering assistant has a per-turn cursor for the prefix represented in the chat. A foreground history response can supply its native assistant ID and parent even when its text is older than the stream. The adapter keeps accepted text and events when the matching row is absent or its saved cursor falls behind. A current or ahead native row supplies its saved prefix. Replay fills omitted trace events in sequence order and appends answer text only beyond that prefix. The idle resume command uses the represented cursor for this turn.

A cold foreground load requests a bounded checkpoint of the active conversation.
The client applies consecutive protocol events for the authorized session and turn before
connecting its recovery socket. The new worker resumes after the last event applied.
Without a usable prefix the ordinary subscription starts at zero. The socket handles
waiting-input and terminal transitions. Chat content stays out of browser storage during recovery.

A saved answer without a positive cursor remains available for a textless replay. When a replay from zero supplies answer text, it establishes the prefix for subsequent deltas. A recovered row whose native parent has yet to appear retains its display position until the transcript supplies that parent.

### Shared playback owner, November 13, 2026 (C4)

`PlayAudioButton` retains its `content`, `conversationKey` and `autoPlayFresh`
props, ordinary autoplay preference and presentation controls in
`ChatMessageList.tsx`. It delegates speech request, stop, Audio lifecycle and
object-URL cleanup to `useSpeechPlayback` in the [hooks contract](hooks.md).
This supersedes only the historical Side Effects row's attribution of direct
playback `apiFetch`, `URL.createObjectURL` and `URL.revokeObjectURL` calls to
ChatMessageList. Other chat side effects remain with their existing owners.
The companion suppression predicate and all native/recovered-row identity,
display and cursor semantics above remain unchanged. This ownership correction
does not qualify physical hardware, remote speech quality or provider stop.


### Companion selected-route readiness, November 13, 2026 (C5, A10)

The adapter context adds `selectedSessionKey` (the reducer's real selected key, `null` while only the synthesized unselected draft exists), `companionRouteReady` and `registerCompanionRouteReady(route: { pathname; rawWorkspace; sessionKey }): () => void`. A registration replaces the previous tuple. Its returned disposer withdraws only that registration's own tuple, so an older page can never clear a newer publication.

`ChatWorkspace` is the only publisher. It records which session it selected for its current route: the exact local key returned by `newSession(configuration)` on `/chat`, or the route ID after a cached selection or a successfully settled current load on `/chat/<id>`. A cold load publishes nothing until its own fetch settles as the current load. It registers in a layout effect only while that recorded key equals `selectedSessionKey`, the route parameter equals the decoded live pathname ID, the selected server ID matches the route (none on `/chat`), and no load failure is shown. After the first message binds on `/chat`, the publication is withdrawn until the `/chat/<id>` page publishes its own. A draft selected by another owner while the page stays on `/chat` (for example the sidebar's new-chat action) is not the page's own selection: the panel fails closed to its Open conversation fallback until the route changes.

The companion panel compares the tuple with the live pathname, raw workspace and selected key before showing current `/chat` content. Shell placement, hint consumption, draft lifetime and the own-BIND handoff are owned by the [app contract](app.md). All submission, binding, recovery, cursor and playback semantics above are unchanged.

## Capability form persistence is per account — 2026-11-15

`ChatWorkspace` keeps the per-session capability form (Quiz, Visualize and Research configuration and the confirmed flag, which can include free text such as a quiz topic or a paper path) under `dt:chat:capability-config:<encoded recovery principal>:<session id>`. Without a resolved principal nothing is persisted. A confirmed account change or sign-out remounts the Chat workspace, clearing the prior editor, attachments and reference selections before restoring the next account’s draft. Initial account resolution and a temporary outage followed by the same identity preserve the editor. The key follows the live principal, so another account on the same browser neither reads nor overwrites it. An entry written before this change (`dt:chat:capability-config:<session id>`, no owner) is removed when that session is next shown and is never adopted.

## Quiet player placement (2026-11-02)

The narration client now preserves an allowlisted speech-failure code through
the existing bridge and owning coordinator snapshot. The player distinguishes
quota, credentials, model/deployment, rate limit, timeout, malformed media,
browser autoplay denial and playback failure, with specific recovery copy.
Unknown provider text is discarded. Temporary policy confirmation failure has
Retry/text recovery copy and retains the last confirmed capability; definite
denial disables audio. Authorization deadlines are unchanged. Startup discovery
uses uncached reads, retries temporary failures and refreshes on focus/online,
so a cold request cannot permanently hide the lesson controls.

`lib/explanation-errors.ts` contains only those codes and their safe exception
boundary. Native `NotAllowedError` is classified by the shared playback owner
and passed through the existing playback callback. It does not acquire a
microphone, inspect input/headset devices, grant run authority, or complete a
concept. All existing intent/attempt/source fences still apply.

`components/QuietLessonPlayer.tsx` (loaded on demand by `ChatWorkspace` through `next/dynamic`, outside the static `/chat` bundle, and preloaded once Quiet or Interactive is allowed) presents the existing coordinator snapshot in
one labelled control group below the chat header, outside both the transcript
scrollport and the composer. It occupies normal flex flow, reserves its own
height, and wraps within the lesson pane when the tutor or sidebar is open.
There are no fixed overlays or additional playback owners.

The status distinguishes preparation, audio preparation, actual playing, paused,
stopped, failed/unavailable and completion. The current Home concept ordinal or
Little Aven explanation identifies the source context. Only an actual `playing`
snapshot claims playback. A single primary Pause, Resume or Retry action is
shown as appropriate; Stop and explicit Exit remain separate. Resume/Retry obey
the existing enabled, source, job and checkpoint-conflict guards. Failures keep
the text lesson and offer Continue reading through the existing mode-exit
handler. The player never advances a batch or completes a concept itself.
The player uses a slim, wrapping toolbar with a mode icon, concept context,
inline status, and a compact labelled Pause/Resume/Retry button. Stop and Exit
use icon buttons with localized accessible names and tooltips; recovery guidance
and Continue reading occupy a secondary row only when needed. Controls retain
keyboard focus rings and 44px minimum touch targets on coarse pointers, with
a polite atomic status announcement. Existing I4-I6 ownership and playback
delivery requirements remain unchanged.

## I4 Quiet foundation (default off)

The Home host keeps its existing single `ExplanationCoordinator` and mounts the
injected bridge with `useQuietFoundation` ports. A separate composer action is
available only after the server advertises the complete Quiet capability set,
reader support and grounded sources. Ordinary lesson-start requests still omit
`learning_mode`; explicit Quiet starts add `learning_mode: quiet` and the existing
typed `explanation_intent`. `ChatStateAdapter` retains these fields in its ordinary
request snapshot and exact replay. No feature flag is enabled by this code.

The pending experience binds only to its matching completed, positively persisted
root result after `LessonUnits` commits authoritative settled units. A renderer
receipt excludes `next` and provisional/fallback units. The source content SHA-256,
lu1 unit hashes, question id and exact source turn identify ordered targets. Only
the matching explicit start, an outstanding Continue intent, or the saved restore
batch may install a batch; historical render callbacks cannot restart teaching.
The shared checkpoint writer includes experience/epoch/intent in its change
fingerprint and serializes CAS writes even when the new owner has the same draft.
Narration waits for that writer's successful current-owner mode checkpoint.

`ExplanationNarrationClient` uses the I2 retained-input ledger and admission pump,
with a stable derived submission and existing session reservation/lease/journal.
An exact correlated retryable `active_turn_conflict`, before any turn identity
or SESSION admission, enters the pump's existing bounded 15-second busy backoff.
This covers the completed source's still-owned post-DONE title tail. Each busy
attempt closes its socket and abort listener before reuse; closed-attempt
callbacks cannot settle the outer narration result or a later attempt. Retries
keep the immutable submission and payload. Abort, retirement, newer input and
scope fences still stop stale dispatch; unknown, mismatched or post-admission
errors never authorize resend. The server retains the predecessor lease until
normal teardown and fully revalidates each derived admission attempt.
It negotiates `explanation_narration`, reads only matching completed RESULT/DONE,
checks the script digest, then references that result in `/api/voice/narration`.
Ordinary runtime consumers filter derived purpose before buffering, including
recovered ERROR/DONE without SESSION. Derived reconnect requests explicitly carry
the purpose marker. Purpose isolation continues when flags are disabled.

The accepted script remains transient. Strict speech validation checks raw and
permitted-prepared script hashes/counts, target/narration revisions, the whole
nontruncated receipt, matching media types, base64 bounds and decoded audio SHA-256
before audio creation. The browser checks the Base64 alphabet and terminal padding
without a growing regex stack, computes the decoded size before decoding, and
enforces the server's 20 MiB limit. Only the current attempt's zero-start, unskipped continuous
played ranges through natural end can complete a full Home narration. Missing
receipt/attempt evidence, errors, seeking, gaps, implausibly short audio, recap or
clarification cannot complete the source unit. Numeric range comparisons use a
one-microsecond epsilon, rather than a perceptual allowance for missing audio.

The Home input path stops local teaching synchronously, waits for the existing
derived submission's retirement, and checks its activation/scope fence again just
before dispatch. Unconfirmed retirement keeps the draft and old ledger. Continue
also requires positive retirement and rechecks its owning token after waiting.
Explicit narration retirement uses the retained ledger's own retirement ID and
records its validated receipt there. Later derived admission reuses that proof
instead of retiring the same Home submission under another ID. Retirement-ID conflicts
remain failures; an independent retirement map cannot bypass the shared fence.
Source-changing transcript controls are unavailable while Quiet owns teaching.
Later cap/floating answer routing remains outside this foundation.

Explicit exit still works after revocation and can persist default mode with CAS.
Known checkpoints restore paused, preserving the CAS revision even for saved
`default` mode. Source-verified old completed units remain uncertain unless
independently retrieved authorized current narration identities and whole-delivery
receipts match. Mount/restore never starts generation, synthesis, audio or capture.

## I5 Little Aven integration

`components/LittleAvenExplanationBridge.tsx` adapts
`controllers/LittleAvenExplanation.ts` to the existing coordinator, checkpoint
writer and Quiet narration/playback ports. There is no second conversation,
history or audio owner. Translation changes preserve the adapter and ledger;
subscriptions are acquired on mount and disposed safely across effect replay.

An explicit cap stops old local teaching before lookup. Typed questions retain
their complete request before clearing; superseded inputs remain visible and in
the scoped I2 ledger. Unknown admission is never blindly resent. Target changes,
pause/exit/revocation and disposal initiate bounded retirement. Home input, mode
reselection, Home narration return and Continue await confirmed child retirement.
An idle pump alone is insufficient: every dispatched record must have a validated
non-waiting retirement receipt. Failure preserves input and cannot authorize a
new start. Settlement remains permitted after activation policy is disabled.
New child intents also invalidate pending Home sends.

Persisted running expansions use captured scope/session/turn retirement
references and an authoritatively bound submission ID. A newer optimistic user
bubble cannot supply that ID. Journal replay may establish a missing binding;
legacy jobs without one must reach matching terminal evidence before replacement.
Drains snapshot their observations before awaiting, so an old drain cannot retire
a newer cap's pending answer.

Only a committed completed persisted answer can register exploration narration.
The request uses the stored immutable anchor, immediate source parent, current
question and exact answer/turn/content revisions. No anchor is migrated. Early
renderer receipts may be reconsidered after explicit activation readiness.
Stored answer identity uses the explicit canonical `trace.turn_id` emitted by
the session API. Legacy metadata-only turn stamps remain readable; missing,
malformed or conflicting explicit identities cannot authorize narration. The
committed answer must still match its exact message ID, text and completed
status, and backend narration rechecks the turn's canonical assistant-message
link. No session-wide latest-turn inference or metadata stamp is introduced.
The shared I4 client sends derived narration to the answer's child session and
retains strict synthesis/playback receipts. Clarification cannot complete Home
progress. Explicit navigation returns within the current batch; only Continue
requests another batch. Floating handoff remains I6. Unsupported sends show a
recoverable message. Interactive and production activation remain disabled.

## I6 floating selection and view handoff

The existing optional tutor observer now returns a scoped activation with separate
lookup ownership and view ownership. `begin` accepts panel/floating presentation;
retained requests carry that view locally, never as an extra server DTO field.
A matching live passage/action can transfer presentation through VIEW_HANDOFF.
Stopped/failed jobs require a fresh explicit activation. Ordinary activations are
fenced against later audio experiences as well as account/workspace replacement.

Promotion changes only the view: target, job, answer, narration, player attempt,
progress and checkpoint remain identical. It does not retire, regenerate,
resynthesize, replay or return Home. An old close callback cannot control the
promoted view, a newer input, or a new Quiet run. Panel dismissal declares its
origin view; closing a background panel cannot dismiss a floating owner.

A different action/target remains a replacement input through I2 admission and
retirement. Floating committed-render notifications enter the same I5 answer
verification and I4 narration pipeline. Required child/derived retirement before
Home narration or another input is unchanged. Ordinary/default-off action behavior
and all release gates remain intact.

## Living document session (Phase 1)

### Continue reading in a reopened chat

The session detail carries `preferences.document_session`. On hydration the chat validates its material ID, revision, locator and presentation. For accessible reading materials it offers a dismissible **Continue reading** button above the composer. The button checks the material's revision, locator range and extractable text. Activating it checks access again and opens the saved location using the existing document panel. The panel loads the material at the expected revision before applying the location or recording the open. A paged material can display its printed page number. The stored locator remains the reader's underlying unit index.

The guided reader reports user-owned positions through its existing navigation ownership check. A user choosing a passage or resizing the panel can update the checkpoint. Agent navigation, agent presentation requests and evidence receipts have their own state. User navigation writes are debounced and serialized per conversation, workspace and account. Positions merge by material in `preferences.document_sessions`; a turn may change the active tab without writing either book's bookmark. Closing the final tab or dismissing Continue reading clears the most recent position pointer. Saved positions and sizes remain available on a later explicit reopen of either book.

`useDocumentSources` fetches the source index for root Chat conversations with registered PDFs. When the composer has two or more sources, its lazy controls display each handle, title and inclusion state. Pending choices are keyed by account, workspace and session and survive navigation back to that conversation. Composer sends and lesson continuations wait for their own pending change before reading the active tab's context. A delayed continuation is dropped when its original visit or lesson job is superseded. Interactive follow-ups also check the captured document after the pending source choice settles, before handing the question off.

- `model/document-session.ts` is pure (no React/DOM): material id and compact material info, `presentation` (`peek|focused|workspace|minimized|closed`), `follow`, the viewer `target` (locator, quote, verified, emphasis, zoom, `rects`, `continuation`, `evidenceId`, nonce), the held-back `pending` target with its `pendingSource` (`{materialId, material}` when it belongs to another document, else null), a `reveal` counter, `userHidden` (the user minimised or closed the document and has not shown it again), `heldCount` (targets held in `pending` since it was last empty) and `followBeforeHide`. Actions: `agent` (live payload), `open` (user), `present` (user), `user_navigated`, `resume_follow`, `resume_carried`, `reset`.
- Rules: a goto with `peek` or no presentation only peeks unless a document tab is already open, which it then updates; `focused`/`workspace`/`minimized` apply and focused/workspace bump `reveal`. A goto never closes; `present` minimises, closes or expands the current document. An unverified goto carries no quote. Actions with `visible: false` are ignored.
- User control of the view (F2 rule 5; changed 2026-12-01, slice B1): a user `present` `minimized` or `closed` is the user taking control. It sets `follow` false and `userHidden` true; `closed` resets to `INITIAL_DOCUMENT_SESSION` but keeps `seq`, `reveal`, `follow: false` and `userHidden: true`, so the reset is not an untouched session and `resume_carried` never overwrites it. With a document tab (minimised), every agent goto is held by the not-following rules below, its size request in `pendingPresentation`, so the reader under a minimised panel does not move. Agent `present` `minimized`/`closed` still apply. With no document tab (after a close) and `userHidden`, an agent goto or annotate only sets the material and target with `presentation: "peek"` (the inline card), keeps `follow` false, holds nothing and bumps nothing; an agent `present` is ignored, so no tab comes back, not even a minimised one. No agent action bumps `reveal` while `userHidden`. `userHidden` is cleared only by user acts that show the document: a user `present` `focused`/`workspace` (the wide/narrow button, reopening the panel, selecting the minimised document's tab), `open` and `resume_follow`. The user `present` leaves `pending` as it was (what was held while hidden is offered, not applied). **Changed 2026-12-01 (owner decision):** the minimise records `followBeforeHide` (a second minimise keeps the first one's value). A user `present` `focused`/`workspace` while `userHidden` and with nothing held restores `follow` to it, so a reopen with nothing held resumes following and never overrides a scroll made before the minimise. With something held, `follow` stays false and the chip offers it. `heldCount` goes up by one on every held goto and returns to 0 wherever `pending` is cleared (`resume_follow`, `open`, an applied goto, close, `reset`). A user size choice does not reset it, because the reopen is a user `present focused`.
- Manual control also holds size: while `follow` is false, a goto's `focused`/`workspace`/`minimized` request and a `present` `focused`/`workspace` are kept as `pendingPresentation` and applied on `resume_follow`; `present` `minimized`/`closed` apply at once; the user's own `present` clears any held request.
- Manual control: `user_navigated` sets `follow` false; later agent gotos on the same document only update `pending`, leaving `target` (and its nonce) untouched so the viewport does not move. `resume_follow` applies the latest pending (or re-issues the current) target with a new nonce, switching to `pendingSource`'s document when it has one. Switching sources never forces follow on: while `follow` is false and a document tab exists (focused, workspace or minimised), an agent goto to a different document is held like one on the same document (`pending` + `pendingSource`, its size request in `pendingPresentation`; the open document, its viewport, size and `reveal` stay), and the Follow pill applies it. A later held goto on the open document supersedes it; `open`, `present closed` and `reset` drop it. When following, or when no document tab exists (nothing opened yet, or the agent closed it, where no Follow pill could release a held target), a goto to another document switches to it with `follow` true, as before.
- Evidence geometry on the target: `rects` (normalised line rectangles), `continuation` (`{locator, rects}` on the next page) and `evidenceId` (the anchor id; equal ids are one passage; carried to the reader as `JumpRequest.targetId` and used as the panel's draw-receipt `target_id`, see `components-chat-home.md`) come from `anchorFrom(payload.anchor)` and are never set for an unverified goto (`verified === false`). The `open` action also accepts the peek's raw `anchor` and resolves it in the reducer, again only when the target is not `verified: false`.
- An `annotate` action is handled like a `goto` (verified by construction when the key is absent); its saved mark reaches the open reader through `mergeMark`.
- `sendMessage` mints a 12-hex `id` for each outgoing attachment that has none and keeps it on the optimistic message; the server stores the file as `{id}_{filename}`, so a just-sent PDF can be opened by id before any reload.
- `buildMessageBlocks` (`messages/ChatMessageList.tsx`) treats a `document_peek` segment like a `mastery_question`: the text leading into it stays visible as answer text (the follow-through shows the passage after the answer, so the preceding text may be the answer) instead of folding into the process region.
- "Ask about this" in chat (added 2026-12-01, milestone 2 slice B2, criterion 10). The chat document panel's selection toolbar fills a one-shot asked passage in `lib/reading-turn-state.ts` (`setReadingAsk`; see `lib-learning-content.md`) with the session id, the open material id and revision, the passage's locator and its words, and the page label for display. `ChatWorkspace` subscribes to it (`useSyncExternalStore(subscribeReadingAsk, getReadingAsk, () => null)`) and, when the passage belongs to the current `state.sessionId` and no workspace mode is set, passes the lazy `ReadingAskChip` (`next/dynamic`, `ssr: false`) as the composer's `inputHeader`. The chip shows whenever a passage is waiting, so a minimised panel never sends one silently; the composer's text is never prefilled or replaced. `sendMessage` calls `readingTurnFields(effectiveWorkspaceMode, askSessionId)`, where `askSessionId` is `session.sessionId` only for a plain chat send (capability null, `""` or `"chat"`, and no `lessonStart`, `lessonContinue` or `learningMode`), else `null`; replays never call it. A matching send consumes the passage and carries `reading_material_id`, `reading_material_revision` and `reading_viewport {locator, selection}`, so the bubble shows the quote and its passage link (`readingSelection`) and retry/regenerate replay it. A Quiz, Research or Visualize turn or a lesson leaves the passage for the next chat turn and its bubble shows no quote (`tests/chat-reading-ask.spec.tsx`). The backend wraps the selection as untrusted text in the reading capability's `pre_loop_seed`; an explicit `reading_material_id` skips `bind_session_pdf` and keeps the PDF out of the explore_context inventory.
- `ChatWorkspace` reads `living_document`, forwards live `goto`/`annotate`/`present` reader actions to the panel, and passes `onOpenDocument` / `onOpenDocumentAttachment` to `ChatMessageList` only when the flag is on. Replayed history never dispatches actions, so loading a conversation opens and moves nothing.

### Teaching from the open book

In ordinary Chat, Step by step, Quiet, and Interactive, a send captures the visible document tab's material ID, revision and page. An active selection carries the page it came from and its text. The browser binds this context to the current conversation, account and workspace. Viewing another tab or putting away the reader drops the automatic context for the next send. A new PDF attached in the composer can bind as the source for that turn. An explicit **Ask about this** passage still takes precedence in a plain Chat turn.

The same fields travel with lesson continuations. Failed submissions preserve the original fields. Interactive captures the visible source with the microphone onset, before preparing or revealing the follow-up tab. The follow-up renders its reader evidence in Little Aven, using its own turn for draw receipts. A learner can open that passage in the full reader from the card.

Live root turns use the guided reader's follow and hold rules. Evidence cards can split output as it streams. On lesson completion the renderer uses the full authoritative units for reading and narration, with the evidence still available above the lesson.
- `forwardReaderAction` is called with `visible` false for a conversation that is not on screen (selected key, or the draft key it was just re-keyed from, differs from the runner key) and for events older than a reload's re-subscribe to a live or parked turn (event `timestamp` earlier than the re-subscribe time minus 1 s). The chat document session drops such actions; the Reading workspace ignores the flag. The first-session URL hop (`/chat` to `/chat/<id>`) remounts `ChatWorkspace` and its panel, about when the first turn's live goto lands; three module-level carries keep that goto (changed 2026-11-28; the harness's forced case `1c` holds each window): `ChatWorkspace` starts `livingDocument` from the last flag it read, so the listener is up while the remounted page re-reads its capabilities; `LazySessionViewerPanel` hands calls still queued at unmount (not those with a `cancel`, which are answered) to a same-scope mount within 2 s; `SessionViewerPanel` carries its document session (`carryDocumentSession`) to a same-scope panel mounted within 2 s, which resumes it before anything acts on it (a layout effect declared ahead of its imperative handle, since the wrapper replays queued calls as the handle attaches; the passive effect retries once) via `resume_carried` (only into an untouched session, with `reveal` zeroed so it is not brought forward twice), so follow and a held target are kept as they were and a goto replayed after it is held or applied by the usual rules. Any later mount starts empty. Other panel tabs are still lost at the hop; peeks survive because they are derived from messages.
