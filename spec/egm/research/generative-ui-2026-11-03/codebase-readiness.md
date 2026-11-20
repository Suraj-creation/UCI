# Current architecture and readiness

Baseline: `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`. Findings below are static source evidence. Proposed behavior is identified explicitly.

## Purpose and current learning model

The repository describes an agent-native learning companion with tools for individual operations and capabilities that own a turn. That is implemented through the turn application service, runtime, orchestrator, tool composition, and capability registry. UI generation belongs inside this structure: it is a way of presenting and interacting with a learning result, not a new teacher or a replacement execution engine.

The existing lesson extension already supplies useful teaching constraints. [LessonLoopCapability](../../../../deeptutor/capabilities/lesson/loop.py) contributes prompts to the normal loop, uses no additional classifier, and excludes several other learning contexts. [The stretch prompt](../../../../deeptutor/capabilities/lesson/prompts/en/stretch.md) limits a stretch to three new concepts and requires a final next-step marker. [The concise prompt](../../../../deeptutor/capabilities/lesson/prompts/en/concise.md) preserves inspectable formulas and reasoning, rejects claims of understanding, and retains explicit Continue. These are prompt instructions; they do not constitute a deterministic guarantee of educational quality.

The [explanation coordinator](../../../../web/features/chat/model/explanation.ts) tracks scope, experience, epoch, intent, source targets, admitted turn, and rendered answer receipts. Its checkpoint restoration, answer admission, and Continue cases already separate current authority from historical content. The new UI must respect this owner rather than introduce another progression state machine.

The product opportunity is controlled variation in teaching representation. The meaningful control boundary includes what the learner is studying, which action changes the conversation, and what counts as evidence of learning. A component allowlist alone does not establish that boundary.

## End-to-end path

```mermaid
flowchart TD
  H[Home composer] --> A[ChatStateAdapter]
  L[Little Aven controller] --> T[UnifiedTurnClient / TurnRuntimeClient]
  A --> T
  T --> W[Authenticated v2 WebSocket]
  W --> S[TurnApplicationService]
  S --> R[Scoped turn runtime and TurnEngine]
  R --> O[ChatOrchestrator / capability / tools]
  O --> J[Sequenced event journal]
  J --> DB[Existing session store]
  J --> T
  T --> P[Ordered message projection]
  P --> UI[Text / questions / lesson units / rich result viewers]
  DB --> RE[Session detail and trace replay]
  RE --> P
```

This diagram describes the ordinary interactive chat route. Task Board synchronization, external subagent sessions, Partners, and scheduled work have distinct existing paths. It does not assert a single socket or identical admission semantics for every product surface.

## Readiness inventory

| Area | Verified source and behavior | Reuse / gap |
| --- | --- | --- |
| Home runtime lifetime | [ChatRuntimeProvider](../../../../web/features/chat/ChatRuntimeProvider.tsx) scopes the adapter; nested providers are rejected in development. [ChatStateAdapter](../../../../web/features/chat/ChatStateAdapter.tsx), `hydrateMessages` and event handling, maintain live and reopened messages. | Reuse this runtime. A new provider for generated UI is unnecessary. |
| Main transport | [TurnRuntimeClient](../../../../web/features/chat/transport/TurnRuntimeClient.ts) handles reconnect, event sequence buffering, replay cursors, command IDs/ACKs, and optional immutable expected identities. [UnifiedTurnClient](../../../../web/features/chat/transport/UnifiedTurnClient.ts) adapts application events. | Carry UI in existing events. Strong immutable identity options are opt-in; a generic UI action must not assume every caller uses them. |
| Backend ingress | [unified_websocket](../../../../deeptutor/api/routers/unified_ws.py) authenticates before accept, parses commands with Pydantic, resolves a stable scope, and delegates commands to the application service. | Reuse authentication and workspace scoping. No new unauthenticated callback channel. Deployment-specific authentication configuration was not opened. |
| Execution and publication | [TurnApplicationService](../../../../deeptutor/app/service.py), [TurnExecutor](../../../../deeptutor/services/session/turns/executor.py), and [TurnEventJournal](../../../../deeptutor/runtime/coordination/journal.py) execute, publish, flush, persist, and replay turns. | Reuse turn ownership and journal. Verify terminal durability and cancelled partial content for UI as well as text. |
| Wire contract | [Core stream](../../../../deeptutor/core/stream.py), [canonical v2 models](../../../../deeptutor/api/contracts/turn_protocol.py), and [frontend parser](../../../../web/contracts/parse/turn-event.ts) enumerate known event types. Metadata can contain structured data. Unknown event kinds are rejected by the frontend parser. | `progress` and `tool_result` can carry proposed versioned UI metadata without a second protocol. Arbitrarily inventing a `ui_delta` event would require coordinated changes. |
| Tool/model contract | [ToolDefinition](../../../../deeptutor/core/tool_protocol.py) supports full `raw_parameters` JSON Schema; ToolParameter includes bounds and sensitive trace redaction. [Tool composition](../../../../deeptutor/agents/_shared/tool_composition.py) controls mounting by context. | Generate descriptions/schema from the approved catalog and mount a display tool only in supported contexts. Schema advertisement is separate from validating execution. |
| Ordered text and cards | [AskUserOptions](../../../../web/components/chat/home/AskUserOptions.tsx), `extractMessageSegments`, produces text, question, mastery, and trace segments. [ChatMessageList](../../../../web/features/chat/messages/ChatMessageList.tsx), `buildMessageBlocks` and `AssistantMessage`, decides which segments remain visible or fold into process. | Extend a shared segment model. A display component is answer content; it must not disappear into the completed tool trace. Current parsing/rendering is specialized, not a generic registry. |
| Streaming partial UI | `readAskUserDraft` in AskUserOptions recognizes progress metadata for an incomplete question, reconciles it by tool-call identity, and leaves it read-only until the real result. | A proven source pattern for draft/final reconciliation. No equivalent generic component protocol exists yet. |
| Little Aven | [QuizFollowupContext](../../../../web/context/QuizFollowupContext.tsx) owns threads and transport; [AssistantThreadMessage](../../../../web/components/quiz/QuizFollowupTabBody.tsx) shares segment extraction but has its own rendering branches. [LittleAvenExplanation](../../../../web/features/chat/controllers/LittleAvenExplanation.ts) handles explanation ownership. | A shared extractor is not automatic renderer parity. Add the same approved UI renderer to both surfaces. Preserve immutable source anchors, retained questions, and nested exploration limits. |
| Existing question interaction | [ask_user](../../../../deeptutor/tools/ask_user.py), [useCardSubmission](../../../../web/hooks/use-card-submission.ts), and `TurnApplicationService.submit_user_reply` preserve answers and delivery failures. Runtime lifecycle uses per-turn reply queues. | Reuse for questions addressed to a waiting turn. This command is not a general post-completion UI action endpoint and has no generic component revision contract. |
| Lesson grounding | [lesson-units.ts](../../../../web/lib/lesson-units.ts) and [server units](../../../../deeptutor/capabilities/lesson/units.py) define `lu1` with Unicode code-point spans over raw answer text. [LessonUnits](../../../../web/components/chat/home/LessonUnits.tsx) emits settled, validated displayed-unit receipts. | Do not insert generated-language text into the raw learning answer or create invented unit IDs. Charts do not acquire a meaningful lesson-unit identity merely by being mounted. |
| Rich results | AssistantMessage extracts quiz, research, math animation, and visualization results. [VisualizationViewer](../../../../web/components/visualize/VisualizationViewer.tsx) renders Chart.js, Mermaid, SVG, HTML iframe, and specialized outputs. [Visualizer validators](../../../../deeptutor/visualizers/builtin.py) include structured Chart.js checks. | Reuse native capabilities and libraries; no need to add another chart library for the first chart. Existing validators need stricter new catalog-specific constraints, provenance, and size limits. |
| History/replay | [SQLiteSessionStore](../../../../deeptutor/services/session/sqlite_store.py) persists `turn_events` and links assistant rows to turns. [PocketBaseSessionStore](../../../../deeptutor/services/session/pocketbase_store.py) exposes corresponding preview logic. `subscribe_turn` replays durable events before the live tail. | Full events are durable, but rendered-message reconstruction still needs an explicit UI projection. Store parity is required for any advertised backend. |
| Preview compaction | [event_preview.py](../../../../deeptutor/services/session/event_preview.py) limits previews to 200 events and 128 KiB, ranks known cards/results/terminals, and can truncate oversized payloads. SQLite also filters which rows enter compaction. | Updating only the frontend, or only `_CARD_METADATA_KEYS`, is insufficient. A final UI part needs reliable read projection through both selection and byte budgets. |
| Model memory of interactions | [ask_user_trace.py](../../../../deeptutor/services/session/ask_user_trace.py) explicitly reconstructs resolved clarifications for later model context. | Saving a generic UI click does not automatically make later turns understand it. Persist meaningful interaction outcomes and add a bounded semantic context adapter. Do not inject every hover into history. |
| Research | [deep-research-report.ts](../../../../web/lib/deep-research-report.ts) selects authoritative final reports and tracks outline/research lifecycle. AssistantMessage has a research-specific display branch. | Evidence matrices and comparisons can augment this flow; source IDs must resolve to authorized sources. Do not replace the existing outline approval or make every report a dashboard. |
| Task Board | [task-board-store.ts](../../../../web/lib/task-board-store.ts) owns an account-level SSE connection, revision checks, fallback refresh, and owner cleanup. [task-board-api.ts](../../../../web/lib/task-board-api.ts) owns typed board state. | Render task references and summaries through the existing domain model. A generated card must not become a competing mutable board snapshot or create a second board subscription. |
| Agent activity/delegation | [ActivityRow](../../../../web/components/activity/ActivityRow.tsx) presents one-line status with explicit disclosure. [SubagentTabBody](../../../../web/components/chat/home/SubagentTabBody.tsx) combines parent events with locally streamed external-agent transcripts. | Reuse disclosure/status components. External agent content needs normalization and parent authorization before it becomes an actionable UI. This path is not automatically canonical Home history. |
| Library and workspace | [learning-library.ts](../../../../web/lib/learning-library.ts) tracks content workspace origins. [LibraryWorkspace](../../../../web/components/learning/LibraryWorkspace.tsx) separates display filtering from scoped creation. [InlineFileCard](../../../../web/components/common/InlineFileCard.tsx) supplies native artifact links/previews. | Put document-grounded UI in the existing viewer or reading companion; keep original workspace/resource permission checks. No second document repository. |
| MCP | [MCPManager._call_once](../../../../deeptutor/services/mcp/manager.py) flattens returned content into text, omits image data, and stringifies other blocks. Existing MCP tools and catalogs are present. | A generic MCP tool connection is not an MCP Apps host. Structured app resource descriptors, CSP metadata, resource fetch, host bridge, and lifecycle are not established by this path. |

## Visual language and dependency fit

The [web manifest](../../../../web/package.json) declares React `^19.0.0`, Next `^16.2.3`, TypeScript `^5`, Chart.js, Mermaid, Framer Motion, and markdown/math tools. The [lockfile](../../../../web/package-lock.json) resolves React/DOM `19.2.3`, Next `16.2.3`, TypeScript `5.9.3`, Chart.js `4.5.1`, Mermaid `11.14.0`, and transitive Zod `4.3.5`; Zustand is not present at the normal lockfile path. A transitive package is not yet an intentional application dependency. The [compiler configuration](../../../../web/tsconfig.json) enables strict types and bundler module resolution.

[globals.css](../../../../web/app/globals.css) defines multiple theme token sets, including warm cream/brown with a terracotta accent, corresponding dark colors, other theme variants, and reduced-motion rules. Rich message typography uses native serif prose; compact UI and activity controls use sans-serif. Existing components use semantic foreground, muted, border, card, and primary tokens. A new registry should wrap these conventions rather than import another chat stylesheet or let the model specify colors and fonts.

Source shows adaptive layouts and accessibility attributes in individual components; it does not establish that a new generated UI is responsive or accessible. ActivityRow, for example, contains a clickable div with button semantics; source reuse still requires checking keyboard behavior. No browser accessibility, contrast, zoom, or viewport results are claimed here.

## Existing HTML boundary

[MarkdownRenderer](../../../../web/components/common/MarkdownRenderer.tsx) can auto-detect HTML; [RichMarkdownRenderer](../../../../web/components/common/RichMarkdownRenderer.tsx) conditionally loads `rehype-raw`, applies the markdown URL transform, and supplies custom element renderers. This is not evidence of a hardened arbitrary-HTML sandbox, and this investigation did not establish an exploit. New UI must not use this route to execute model-supplied HTML or scripts.

The visualization HTML path already uses an iframe with `sandbox="allow-scripts"` and no same-origin grant. [iframe-html.ts](../../../../web/lib/iframe-html.ts) keeps scripts, strips certain navigation escapes, injects KaTeX from a CDN, and adds a postMessage bridge. The parent checks the message source and caps reported height. A null-origin iframe still needs network and bridge policies; these helpers are not a complete MCP Apps host or an adequate default for all generated chat UI.

## Readiness assessment

**Architecture fit: supported by source. Production readiness: not established.** The necessary execution, streaming, display, and durability primitives largely exist. The missing work is a bounded cross-surface component contract, full validation, guaranteed history projection, lesson-compatible presentation, and exact action authority. These should be resolved before selecting a broad UI framework.
