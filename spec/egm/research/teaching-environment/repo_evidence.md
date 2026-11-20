# Repo evidence: teaching-environment brainstorm

Branch `teaching-environment` (= `explainer` HEAD `d29ff1789`). Read-only pass, 2026-11-04. Nothing was run, built or installed. `.env` and `data/` were not read.
Labels: **VERIFIED** (read in code at the cited line), **PARTIAL** (read, but only part of the claim is established), **NOT FOUND** (searched, does not exist).
Doc claims are labelled as doc claims; where a doc and the code disagree, both are cited.

---

## 1. Explainer / coordinator

### 1.1 What is implemented vs only described

| Concept in the brief | Status | Evidence |
|---|---|---|
| One shared explanation coordinator (pure state machine, no I/O) | VERIFIED implemented | `web/features/chat/model/explanation.ts:175` `createExplanationCoordinator`; header "Page-local ownership only... performs no I/O" `:21`; interface `:127-133` |
| Intent / job / target / attempt fencing (supersession) | VERIFIED | token = `{experienceId, epoch, intentId, targetKey, targetRevision, jobId, attemptId}` `:34-40`; `isCurrentExplanationJob` `:163-170`; every completion event is dropped unless its token is current `:319`; `interrupted()` bumps `epoch` and clears `current/pending` `:211-215` |
| Cancellation as effects (STOP_PLAYBACK / PAUSE_PLAYBACK / ABORT_PENDING) published synchronously before listeners | VERIFIED | `:60-63`, `publish` `:190-201`, `controls` `:202-205` |
| Concept identity = server-owned lesson units (`lu1`) | VERIFIED | backend `deeptutor/capabilities/lesson/units.py:24` (`CONTRACT = "lu1"`), `unit_hash :69`, `unit_id :74` (`"{ordinal}-{sha256[:8]}"`), `lesson_units_metadata :233`; web line-for-line port `web/lib/lesson-units.ts` (units.py docstring `:9`); coordinator target type `web/features/chat/model/explanation-types.ts:6-13` (`home_unit` or `exploration_answer`), batch `:14-22` |
| Explanation target (what is being explained) | VERIFIED | `ExplanationTarget` = `{key, revision, source{sessionId,messageId,unitId,revision}, kind}`; `exploration_answer` adds `answer{sessionId,messageId,turnId}` (`explanation-types.ts:6-13`). Text units only; there is no target kind for a non-text artifact |
| Progress per concept (`not_started / started / completed / uncertain`) | VERIFIED | `explanation-types.ts:43-44`; transitions `explanation.ts:206-210`, `:463-484`. "Completed" only if whole-audio evidence matches the speech receipt `:466-467` |
| Return-to-batch after clarification (recap vs full vs clarification delivery roles) | VERIFIED | `beginTarget :227-236` picks role; `returnHome :274-293`; `PLAYBACK_ENDED` branches `:474-483` |
| Retained input / supersession ledger (B-then-C) | VERIFIED | `INPUT_RETAINED` `explanation.ts:416-426`; ledger statuses incl. `superseded` `web/features/chat/model/retained-input.ts:23-25`, supersede logic `:185-195`, `:224`, `:256`, `:266`; settlement endpoint `web/features/chat/transport/SubmissionSettlementClient.ts:53` -> `POST /api/sessions/submission-settlement` (`deeptutor/api/routers/sessions.py:~116-130`) |
| Server cancellation barrier | VERIFIED | `deeptutor/app/service.py:541-571` `cancel_turn_and_wait` polls turn status + lease; `_ACTIVE_TURN_STATUSES = {queued, running, waiting_input}` `:318` |
| Narration (derived LLM script, no tools) | VERIFIED | `deeptutor/capabilities/lesson/explainer.py:7-55` "one bounded teaching completion, outside the tool/memory orchestrator" (`:1`), `max_tokens=1800` `:39`; it receives only `language, delivery_role, maximum_characters, question, target` (text) `:21-26`. Runs as a derived turn through the same journal: `deeptutor/services/session/turns/narration.py:15` `KIND = "explanation_narration"`, `start_narration :154` |
| Narration request is references only | VERIFIED | `deeptutor/core/turn_request.py:148-166` `ExplanationRequest` (`extra="forbid"`, frozen): message ids, unit_id/hash, branch ids, language, `delivery_role`, `target_kind in {home_unit, exploration_answer}` |
| TTS | VERIFIED | `POST /api/voice/narration` `deeptutor/api/routers/voice.py:58`; whole-script synthesis `deeptutor/services/voice/__init__.py:75`; budget `min(3000, configured max_input_chars)` `deeptutor/services/voice/preparation.py:98-103`; provider default cap 4096 `deeptutor/services/voice/config.py:23`; adapters: azure_realtime, dashscope, gemini, mimo, minimax, openai_compat, volcengine (`deeptutor/services/voice/adapters/`) |
| Browser playback owner | VERIFIED | `web/lib/speech-playback.ts:12-94` (single `current` lease, `holdTeaching`, `claim`); coordinator-facing wrapper `web/hooks/useExplainerPlayback.ts:6-42` |
| Playback progress granularity | VERIFIED coarse | callbacks are only `onStarted / onEnded(whole|partial) / onError / onStopped` `speech-playback.ts:6-9`; no time-position or word/sentence callbacks reach the coordinator |
| Word/sentence timing from TTS | NOT FOUND | grep of `deeptutor/services/voice` finds timing only for STT (`transcribe_audio_cues`, `services/voice/__init__.py:128`), none for TTS |
| Quiet mode | VERIFIED implemented (release held) | player UI `web/features/chat/components/QuietLessonPlayer.tsx:17-60`; host hook `web/hooks/useQuietFoundation.ts:70-231`; checkpoint CAS `PATCH /{session_id}/learning-experience` `deeptutor/api/routers/sessions.py:~136-155`, client `web/features/chat/transport/ExplanationCheckpointClient.ts` |
| Interactive mode (voice interrupt) | PARTIAL | Code enables it: `deeptutor/services/session/learning_mode.py:12-39` accepts `mode in ("quiet","interactive")`; web `web/features/chat/components/InteractiveLessonControls.tsx`, `web/hooks/useInteractiveVoiceInput.ts`, `web/features/chat/model/interactive-voice.ts`; dynamic chunk `ChatWorkspace.tsx:267-270`. But it is manual clip capture, not hands-free: `spec/egm/quiet_audio_verification_20261102.md:34-37` ("recorder is manual clip capture, not an integrated hands-free listening/barge-in/turn-taking state machine") and `spec/egm/interactive_20261102_implementation.md:21` (explicit "Enable listening"). Physical S-VOICE/acoustic qualification not done (`interactive_20261102_implementation.md:5`, `:69-71`) |
| Release gates passed | NOT FOUND | `spec/egm/conversational_explainer_i8_results.md:3-6`: "I8 is incomplete and release remains held" |
| Feature defaults | VERIFIED | all 7 lesson flags default `True` `deeptutor/services/config/runtime_settings.py:44-52` (comment `:40-43`). The docstring at `:1548` ("all off by default") is stale |

Doc conflict to note: `spec/egm/quiet_audio_verification_20261102.md:34` says "Interactive remains unavailable in both API and frontend"; `spec/egm/interactive_20261102_implementation.md:7-10` and `learning_mode.py:12-39` say it is enabled. Later doc + code win (code read).

### 1.2 Where each thing lives

| Concern | Backend | Web |
|---|---|---|
| Concept identity (lesson units) | `deeptutor/capabilities/lesson/units.py` (`lu1`), stored in message metadata via `lesson_units_for_insert` `deeptutor/services/session/explorations.py:44` | `web/lib/lesson-units.ts` (port; `validateLessonUnits :336`), `LessonUnit` `:28` |
| Lesson generation | loop extension `LessonLoopCapability` (prompt block only, no tools) `deeptutor/capabilities/lesson/loop.py:35-96`; registered `deeptutor/capabilities/registry.py:87`; `concise` prompt only when explainer+mode+generation+reader flags on `loop.py:57-63` | composer start path `ChatWorkspace.tsx:3075` |
| Explanation target / owner / phase | none (client state is authoritative; durable slice is a bounded checkpoint) | `explanation.ts` snapshot `:108-125` |
| Durable explanation checkpoint | `deeptutor/services/session/learning_experience.py` (`MAX_CHECKPOINT_BYTES = 64*1024` `:24`, `extra="forbid"` models `:36-60`); stored in root session `preferences.learning_experience` (`learning_mode.py:70-75`) | `explanation-checkpoint.ts`, `ExplanationBridge.tsx:37-56` (writer effect) |
| Supersession / cancellation | `cancel_turn_and_wait` (`app/service.py:541`), submission settlement route (`sessions.py`), `retire_submission` store op | `explanation.ts:163-170, :211-215, :416-426`; `ExplanationBridge.tsx:65-103` (abort controllers, token-stamped `emit`); `retained-input.ts` |
| Narration | `turns/narration.py`, `capabilities/lesson/explainer.py`, route `voice.py:58` | `web/features/chat/transport/ExplanationNarrationClient.ts:160` (`/api/voice/narration`); port wiring `useQuietFoundation.ts:197-231` |
| TTS / playback | `services/voice/*` | `lib/speech-playback.ts`, `hooks/useExplainerPlayback.ts` |
| Little Aven panel | selection-tutor turns (chat capability with `selection_tutor_context`) | `web/components/chat/home/SessionViewerPanel.tsx` (1894 lines); adapter `web/features/chat/controllers/LittleAvenExplanation.ts` (456 lines; `execute :408`), mount `web/features/chat/components/LittleAvenExplanationBridge.tsx:10-35` |
| Provider tree | n/a | `ChatWorkspace.tsx:273` (coordinator created once), `:323` (`useQuietFoundation`), `:2616-2619` (`ExplanationProvider` + `LittleAvenExplanationBridge`), `:2748-2758` (`QuietLessonPlayer`, `InteractiveLessonControls`) |

Port contract the coordinator drives (`ExplanationBridge.tsx:20-29`): `authorize`, `execute(work, {signal, emit})`, `stopPlayback`, `pausePlayback`. Work types (`explanation.ts:52-59`): `PREPARE_TARGET, ADMIT_INPUT, REQUEST_NARRATION, SYNTHESIZE, PLAY, REQUEST_BATCH`. The pipeline is strictly text -> narration script -> one TTS blob -> play (`useQuietFoundation.ts:200-217`).

### 1.3 What a canvas "surface" would have to hook into

All VERIFIED as present seams; none exists yet for canvas.

1. **Target model** (`explanation-types.ts:6-13`): only `home_unit` / `exploration_answer`. A canvas step needs either a new target kind or must ride on an existing unit's `revision`. `validRender` (`explanation.ts:262-273`), `sameTarget` (`:145-149`), checkpoint schema (`learning_experience.py:36-60`, `extra="forbid"`) and `ExplanationRequest.target_kind` (`turn_request.py:162`) all enumerate the two kinds, so a new kind touches all four.
2. **Port `execute` switch** (`useQuietFoundation.ts:197-231`) and the effect type union (`explanation.ts:52-63`): a new work type (e.g. apply operations) would be added here and fenced by the same token so stale canvas ops are dropped (`ExplanationBridge.tsx:79-82`).
3. **Narration input** (`explainer.py:21-26`): the Explainer sees only the visible text target. It is blind to canvas state; to talk about "this arrow" it needs canvas content added to `context["target"]` or a new field, and `ExplanationRequest` is `extra="forbid"` with references-only design (`turn_request.py:149`).
4. **Progress / pacing**: whole-clip start/end only (`speech-playback.ts:6-9`). Any sync of canvas steps to speech must be at concept granularity or use a different mechanism (no word timing exists).
5. **Panel host**: `ViewerTab` union in `SessionViewerPanel.tsx:174-203` already has `geogebra` and `subagent` tabs; `openGeogebraTab` (`:969-996`) shows the add-a-tab pattern (id-deduped, refreshes payload, auto-opens panel).
6. **Revision / supersession of canvas content**: the coordinator's `targetRevision` fencing (`explanation.ts:163-170`) is the existing mechanism; there is no canvas revision concept.

---

## 2. Agent harness

### 2.1 Turn pipeline (VERIFIED)

`ChatOrchestrator.handle` selects exactly one turn capability: `cap_name = context.active_capability or "chat"` (`deeptutor/runtime/orchestrator.py:98`), runs `capability.run(context, bus)` (`:153`) on a fresh per-turn `StreamBus` (`:132`), emits `ERROR`/`DONE` in `finally` (`:196-212`). README flow: `spec/README.md:7`.

- 11 built-in turn capabilities (`deeptutor/runtime/bootstrap/builtin_capabilities.py:35-46`): chat, ask_questions, deep_solve, deep_question, deep_research, math_animator, visualize, mastery_path, immersive_reading, course_study, audio_overview. Lazy-loaded, `CapabilityRegistry.load_builtins` (`runtime/registry/capability_registry.py:79-98`).
- Chat = `AgenticLoopPipeline` (`deeptutor/agents/chat/capability.py:25-27`, `agentic_pipeline.py:46`), `DEFAULT_MAX_ROUNDS = 8` (`deeptutor/agents/loop/pipeline.py:106`), loop in `deeptutor/agents/loop/agent_loop.py:300` (`AgentLoop`, `run :335`).
- Loop extensions (prompt block + owned tools + server-injected kwargs): `LoopExtension` protocol `deeptutor/capabilities/protocol.py:~40-96` (`is_active`, `system_block`, `augment_kwargs`, `pre_loop_seed`, `owned_tools`); registry `deeptutor/capabilities/registry.py:52-90` (ask_questions, mastery, solve, obsidian, marginnote4, subagent, ima, reading, course_study, explore_context, setup, partner_authoring, partner_group, lesson, visualization_generation). This is the supported way to add a tool set + prompt to the chat loop without a new capability.
- Tool registry: `deeptutor/runtime/registry/tool_registry.py:25-70` (lazy built-in specs from `deeptutor/tools/builtin_specs.py:40-204`; `deferred_tools :54`). Relevant built-ins: `rag, web_search, web_fetch, paper_search, reason, brainstorm, geogebra_analysis, ask_user, exec, workspace_{list,read,search,present,export}, submit_visualization, imagegen, videogen, invoke_other` (`builtin_specs.py:50-204`).

### 2.2 "Subagent" is NOT what the brainstorm means (VERIFIED)

`deeptutor/capabilities/subagent/capability.py:1-11`: the "subagent" capability consults the user's live **local Claude Code / Codex** via a single `consult_subagent` tool; it is a loop extension, active only when the selected KB is a connected external agent (`:36-37`). `deeptutor/services/subagent/` holds the CLI backends (claude_code, codex, kimi, hermes, ...). It is not an internal specialist-agent mechanism. A precedent worth noting: its streamed events render in a side-panel tab (`SessionViewerPanel.tsx:198-203` `kind: "subagent"` with `events: StreamEvent[]`).

NOT FOUND: any internal API that spawns a child specialist agent from the Explainer or from a turn (greps for spawn/delegate/sub_agent in `agents, capabilities, runtime, tools` hit only docstrings and the external-CLI subagent code).

### 2.3 Concurrency today

| Question | Answer | Evidence |
|---|---|---|
| Several tools in one round concurrently? | VERIFIED yes | `deeptutor/runtime/agentic/tool_dispatch.py:15` ("executes all tool calls in parallel"), `:331` `asyncio.gather` over ordinary calls; stage order: rebinding tools serial `:300-316`, ordinary concurrent, pausing tools (`ask_user`) last `:333-337`; duplicate identical parallel calls collapsed `:169`, `:409-428` |
| Several capabilities in one turn? | NOT FOUND | one capability per turn (`orchestrator.py:98,153`). Auto-routing is narrow chat -> deep_question only (`runtime/capability_routing.py:1-40`, `capability_routing_enabled: False` default `runtime_settings.py:38-39`) |
| Background/long-lived tasks concurrent with a turn? | PARTIAL | `asyncio.create_task` is used for the orchestrator body (`orchestrator.py:217`) and reasoning progress (`agent_loop.py:1339`); no general "spawn specialist and keep teaching" facility |
| A tool that internally runs an agent | VERIFIED exists | `geogebra_analysis` -> `VisionSolverAgent` (`deeptutor/tools/builtin/__init__.py:958-981`; agent: `deeptutor/agents/vision_solver/vision_solver_agent.py:1-6`, single vision call + one repair) |

Practical reading: "specialist prepares a representation while the Explainer keeps speaking" has two honest existing homes: (a) parallel tool calls inside one chat-loop round, or (b) a separate derived turn like narration (`turns/narration.py` already runs a second journaled execution with its own lease beside a conversation turn).

### 2.4 Event streaming (VERIFIED)

- Event types (15): `stage_start, stage_end, thinking, observation, content, tool_call, tool_result, progress, sources, result, error, session, session_meta, done, wait_for_input` — `deeptutor/core/stream.py:17-34`, wire copy `deeptutor/api/contracts/turn_protocol.py:47-62`. Event = `{type, source, stage, content, metadata: dict[str, Any], session_id, turn_id, seq, timestamp}` (`core/stream.py:37-72`; wire `turn_protocol.py:179-184`, `extra="forbid"` on the model but `metadata` is free-form).
- `StreamBus` fan-out per turn, optional `seq` assignment, history replay: `deeptutor/runtime/stream_bus.py:30-60`; helpers `content :207`, `tool_result :276`, `result :332`.
- Tool results: tools return `ToolResult{content, sources, metadata, success, terminate_turn, pause_for_user, model_message}` (`deeptutor/core/tool_protocol.py:167-192`). Dispatcher publishes `tool_result` events with `metadata.tool_metadata = tool's public metadata` (`tool_dispatch.py:889-901`). Web reads it as `tool_metadata?: Record<string, unknown>` (`web/features/chat/trace/model.ts:47`).
- Final capability payload: `emit_capability_result` -> `stream.result(payload)` (`deeptutor/agents/_shared/capability_result.py:21-47`).
- Server -> browser: WebSocket `/ws` -> `TurnApplicationService` -> journal (`spec/README.md:78-87`); web transport `web/features/chat/transport/UnifiedTurnClient.ts`, `TurnRuntimeClient.ts`; reducer `STREAM_EVENT` appends every event to the assistant message's `events` and only `content` events change text (`web/features/chat/ChatStateAdapter.tsx:1016-1075`; text filter `web/lib/stream.ts:17-30`); `DONE`/`session` consumed as control events (`ChatStateAdapter.tsx:2157, :2247`).

### 2.5 Persistence and replay (VERIFIED)

- Live: `TurnEventJournal.publish` publishes to the coordinator stream first, then buffers; flush at 25 events or 0.25 s (`deeptutor/runtime/coordination/journal.py:15-60`) into `turn_events (turn_id, seq, type, source, stage, content, metadata_json, ...)` (`deeptutor/services/session/sqlite_store.py:364-379`).
- Durable message: `TurnExecutor` collects every non-DONE event into `assistant_events` (`services/session/turns/executor.py:1085-1110`) and saves with the assistant message in `messages.events_json` (`sqlite_store.py:312`, insert `:2349`, event list passed `executor.py:1260`).
- Reload/resume: `TurnApplicationService.subscribe_turn` merges durable history with the live tail (`deeptutor/app/service.py:326-351`; `spec/README.md:86`).
- **Session-detail responses are bounded previews**: `deeptutor/services/session/event_preview.py:13-15` (200 events, 128 KB, legacy-payload cap 16 KB on `content`/`tool_metadata.content|answer`). `tool_result` and `result` events are "semantic" and kept (`:20-25`); an interactive card must be named in `_CARD_METADATA_KEYS = ("ask_user", "mastery_question")` (`:36`) to be treated as critical. Full trace is fetched on demand (`:1-6`). **Any typed canvas-operation payload needs either to ride in `result`/`tool_result` metadata below these budgets, or its key must be added to `_CARD_METADATA_KEYS`.**
- NOT FOUND: a per-event size cap in `TurnEventJournal` or `turn_events` writes (grep "max_event|MAX_EVENT_BYTES|metadata.*bytes" in `services/session, runtime/coordination, api/contracts, core` hits only the preview module).

### 2.6 Cheapest existing paths for a typed "artifact/operation" payload agent -> UI

Ranked by existing machinery (all VERIFIED present, none for canvas):

| Path | How it works today | Persisted/replayed | Limit |
|---|---|---|---|
| **A. Tool with validated envelope, `submit_visualization` pattern** | `SubmitVisualizationTool.execute` validates payload against a registered plugin schema (`deeptutor/visualizers/tool.py:61-120`), builds `VisualizationEnvelope`, stores it in `context.metadata[VISUALIZATION_RESULT_KEY]` (`:134`); `VisualizeCapability` emits it as the `result` event (`deeptutor/agents/visualize/capability.py:196-262`); web `extractVisualizeResult(resultEvent.metadata)` -> `VisualizationViewer` (`web/features/chat/messages/ChatMessageList.tsx:831-834, :1188`; `web/lib/visualize-types.ts:143-165`). Retry-on-validation-error loop is built in (tool returns failure text to model, `tool.py:~95-105`) | yes (result event is critical in preview) | Render is keyed on `msg.capability === "visualize"` (`ChatMessageList.tsx:832`), i.e. whole-message renderer, not an inline per-event artifact; the owning loop extension is active only in visualize mode (`visualizers/loop_capability.py:~25-27`); payload cap `MAX_PAYLOAD_CHARS = 200_000` (`visualizers/protocol.py:~25`) |
| **B. `ToolResult.metadata` -> `tool_result.metadata.tool_metadata`** | Any tool can return structured metadata; dispatcher forwards it (`tool_dispatch.py:889-901`); web consumers exist (`AskUserOptions.tsx`, `InlineFileCard.tsx`, trace `model.ts:47`). Works in ordinary chat/lesson turns with no capability change | yes (tool_result is semantic; ask_user/mastery_question have a preserved-card key, others only within the 128 KB preview budget) | Not rendered by default; each consumer is bespoke; model sees `content` only |
| **C. Workspace item via `workspace_present`** | `exec`/`imagegen` write files, `workspace_present` publishes immutable content-addressed items (`deeptutor/services/workspace/service.py:616-690`), becomes an assistant-message attachment through `artifact_attachments` (`deeptutor/services/session/artifact_attachments.py:52-100`; collected `executor.py:1115-1119`) | yes (attachments_json + files on disk) | immutable/sha256-addressed; no revision chain; 1-20 items per call (`tools/workspace.py:196`); previews only for known mime types |
| **D. Markdown fence -> panel tab** | `geogebra` fence -> `GeogebraOpenCTA` (`web/components/common/GeogebraOpenCTA.tsx:34-50`) -> `openTab` -> `ViewerTab` (`SessionViewerPanel.tsx:969-996`); `mermaid` fence -> `LazyMermaid` (`RichMarkdownRenderer.tsx:432-435`) | yes (it is message text) | Unvalidated model text; no server-side check |
| **E. Derived execution turn (narration model)** | second journaled execution with own lease/KIND, no conversation writes (`turns/narration.py:15,154`), replay via `subscribe_turn(..., execution_kind)` (`app/service.py:337-343`) | yes (turn_events) | heavy bespoke plumbing; `ExplanationRequest` is closed (`turn_request.py:151`) |

Cheapest for "agent -> UI typed operations" inside a lesson turn is B (tool + `tool_metadata`) plus a new web consumer; A is cheapest if the payload is a self-contained validated figure.

---

## 3. Existing representation components and agents

| Component | What it does | Mounted how | Covers |
|---|---|---|---|
| `web/components/Mermaid.tsx` (181 lines) | Lazy `import("mermaid")` (`:12,:43`), `securityLevel: "strict"` (`:55`), theme re-applied per render (`:51`) | `LazyMermaid = dynamic(() => import("@/components/Mermaid"))` in `RichMarkdownRenderer.tsx:47-49`, used for ```mermaid fences `:432-435` (also flow/sequence fences converted `:445-449`); also by `VisualizationViewer.tsx:8` | diagrams (static, text-generated) |
| `web/components/Geogebra.tsx` (257 lines) | Loads `https://www.geogebra.org/apps/deployggb.js` at runtime (`:37,:67-75`), runs one command per `evalCommand` (`:82`) | `dynamic` in `VisualizationViewer.tsx:22`; panel tab `kind: "geogebra"` (`SessionViewerPanel.tsx:191`) | math construction, geometry, function plots (interactive) — depends on external CDN |
| `web/components/visualize/VisualizationViewer.tsx` (677 lines) | Renders `VisualizationEnvelope`: native svg / mermaid / mindmap(mermaid) / chartjs (`import("chart.js/auto")` `:62`) / html (sandboxed iframe `sandbox="allow-scripts"` `:160,:187,:246`) / geogebra / manim | `dynamic` in `ChatMessageList.tsx:171-173`; dispatch by `native_renderer` `:448-461` | diagrams, charts, simple HTML interactives, math figures |
| `web/components/math-animator/MathAnimatorViewer.tsx` (205 lines) | Plays/pictures Manim artifacts (`<video>` `:91`, `<img>` `:114`) | `dynamic` in `ChatMessageList.tsx:144-147`, `VisualizationViewer.tsx:17` | math animation (video/storyboard), server-rendered |
| chart.js | Only via `VisualizationViewer.tsx:62` (and `lib/latex.ts` has an unrelated match); `react-chartjs-2` in `package.json:39` but no component import found | lazy import | charts |
| cytoscape | **Not a UI feature**: declared in `web/package.json` dependencies, but only aliased in `web/next.config.js:142-165` as a mermaid transitive fix; no `.ts/.tsx` imports (grep) | n/a | none |
| KaTeX | `remark-math` + `rehype-katex` imported dynamically (`RichMarkdownRenderer.tsx:147-152`) | per-renderer opt-in `enableMath` | formulas in text |
| Syntax highlight | `react-syntax-highlighter` Prism (`web/components/common/RichCodeBlock.tsx:3,:69`) | static import in the code block | code display |
| Backend `deeptutor/visualizers/` | plugin registry + validators; built-ins `svg, mermaid, mindmap, chartjs, html, manim_video, manim_image, geogebra` (`builtin.py:160-322`); user zip packages run as sandboxed iframes with a `postMessage` protocol (`README.md`, host->frame `deeptutor:visualization:render`, frame->host `resize`/`prompt`) | `/api/visualizers/...` router sets CSP `connect-src 'none'; frame-src 'none'; frame-ancestors 'self'` (`api/routers/visualizers.py:20-26`) | typed payload registry; the closest thing to a canvas protocol |
| `deeptutor/agents/visualize` | `VisualizeCapability` runs the chat loop restricted to `submit_visualization`; manim sub-path (`capability.py:282-470`) | capability `visualize` (`builtin_capabilities.py:42`) | generation of figures, with schema-validated retry |
| `deeptutor/agents/math_animator` | Manim pipeline capability (`math_animator/capability.py:16-`) | capability `math_animator` | rendered animation; needs Manim (free-tier doc defers it, `FREE_TIER_DEPLOYMENT.md:53`) |
| `deeptutor/agents/vision_solver` | single vision call image -> GeoGebra commands + one repair (`vision_solver_agent.py:1-6`) | only via tool `geogebra_analysis` (`tools/builtin/__init__.py:958-981`) | image -> math figure |
| `deeptutor/tools/media_gen_tool.py` | `imagegen` / `videogen` tools: generate media into turn workspace, return artifacts; model must call `workspace_present` to show (`:1-18`) | tools toggleable in settings; mounted only if a model is configured | images/video |
| `web_search`, `web_fetch`, `paper_search` (arXiv: `tools/paper_search_tool.py:1-15`), `rag` (`tools/rag_tool.py:1-12`) | model-callable retrieval tools | built-in specs `builtin_specs.py:50-63` | research / grounding; text results in trace + sources |
| `exec` + sandbox | `deeptutor/tools/exec_tool.py` (deny-list regexes `:15-24`), backends in `deeptutor/services/sandbox/backends.py` (HTTP runner with `timeout_s`, `memory_mb`, `max_output_chars` `:102-105`; artifacts max 50 files `artifacts.py:105`); `sandbox_allow_subprocess` default True (`runtime_settings.py:37`) | tool `exec` | code execution, file generation |

Coverage vs the six representation classes:

| Class | Existing coverage | Gap |
|---|---|---|
| Diagrams | Mermaid fences + visualize `mermaid/mindmap/svg` | no freeform / editable / incremental drawing; all-at-once from a text payload |
| Math | KaTeX in markdown; GeoGebra (CDN) + vision_solver | no step-by-step derivation reveal tied to speech |
| Charts | visualize `chartjs` | one-shot config, no incremental edit |
| Images | `imagegen`, attachments, workspace items | no annotation layer |
| Code execution | `exec` sandbox + artifacts | not surfaced as a teaching-surface step |
| Research | `rag`, `web_search`, `paper_search`, deep_research capability | results are text/sources, not canvas-ready |

`@excalidraw` / `tldraw`: NOT FOUND in `web/package.json` or `web/node_modules/@excalidraw`; the only repo mention outside the new research folder is an unrelated catalog entry (`deeptutor/services/cli_apps/vendor/catalog.json`).

---

## 4. Persistence

| Item | Where | Evidence |
|---|---|---|
| Sessions, messages, turns, events, submissions | SQLite `chat_history.db` under the user's data dir (`PathService.get_chat_history_db` = `_user_data_dir / "chat_history.db"`, `deeptutor/services/path_service.py:134-135`); tables `sessions`, `messages`(events_json, attachments_json, metadata_json, parent_message_id), `turns`, `turn_submissions`, `turn_events` (`deeptutor/services/session/sqlite_store.py:296-379`) | VERIFIED |
| Alternative backend | PocketBase if configured (`services/session/__init__.py:15-38`); it lacks narration/CAS ops, so Quiet/Explainer require SQLite (`api/routers/sessions.py:87-92`; `FREE_TIER_DEPLOYMENT.md:17`; `grounded_exploration_anchors` false on PocketBase `sessions.py:~76`, `explorations.py:115-122`) | VERIFIED |
| Per-user scoping | multi-user path service instantiates `data/users/<uid>/` (`path_service.py:66-69`); store identity `StoreScope{backend, resource, owner_id}` (`services/session/scope.py:12-23,:30-55`); content workspace id from user + root (`services/workspace/service.py:45-47`); browser retention scope = principal + workspaceId (`web/features/chat/model/retained-input.ts:10-16`) | VERIFIED |
| Attachments (uploads) | `LocalDiskAttachmentStore`, URL `/files/attachments/{session}/{attachment}/{filename}` (`spec/backend/api-attachments.md:15-20`; `spec/backend/services/storage.md` interface) | VERIFIED via spec + `attachments.py` route contract |
| Generated artifacts | content-addressed workspace items `blobs/` + `items/` manifests under a private presentation root (`services/workspace/service.py:635-690`); served with sandboxing CSP (`api/routers/workspace.py:362-366`); attached to the assistant message via `artifact_attachments.py:52-100` | VERIFIED |
| Per-session artifact/revision store | **NOT FOUND**. The only revisioned mutable per-session object is the bounded `learning_experience` checkpoint (CAS, `revision` int, 64 KB cap) `learning_experience.py:24`; workspace items are immutable (sha256 id). `ls deeptutor/services/session` has no artifact/revision module | VERIFIED absence |
| Message edit branching | `parent_message_id` forms branches (`sqlite_store.py:316-320`); narration/explanation requests carry branch leaf ids (`turn_request.py:157,:167`) | VERIFIED |

Size limits found:

| Limit | Value | Evidence |
|---|---|---|
| Explanation checkpoint | 64 KB, <=128 units | `learning_experience.py:24`, `:58` (`max_length=128`) |
| Session-detail event preview | 200 events / 128 KB / 16 KB legacy payloads | `event_preview.py:13-15` |
| Chat attachment | 20 MB/file, 25 MB/message, 200k chars/doc, 150k chars total | `runtime_settings.py:72-75` |
| WebSocket frame ceiling | >= 16 MB (derived from attachment total) | `runtime_settings.py:1579-1584` |
| Visualization payload | 200,000 chars; manifest schema 32,000 chars | `visualizers/protocol.py` (`MAX_PAYLOAD_CHARS`, `MAX_MANIFEST_SCHEMA_CHARS`) |
| Artifacts per exec call | 50 files | `services/sandbox/artifacts.py:105` |
| Presented workspace items | 1-20 per call | `tools/workspace.py:196` |
| Narration script | <= 3000 chars prepared; 1800 max tokens | `services/voice/preparation.py:103`, `explainer.py:39` |
| Journal batching | 25 events / 0.25 s | `journal.py:21-23` |
| Per-event size | NOT FOUND | see 2.5 |

---

## 5. Frontend constraints

| Topic | Finding | Evidence |
|---|---|---|
| Versions | Next `^16.2.3` (installed 16.2.3), React `^19` (installed 19.2.3), TypeScript 5, Tailwind 3.4, vitest 4 | `web/package.json:27-55`; `web/node_modules/next/package.json`, `react/package.json` (read via node) |
| Lazy-loading idiom | `next/dynamic(() => import(...), { ssr: false })` for heavy/client-only pieces: trace, usage footer, math animator, mastery cards, etc. (`ChatMessageList.tsx:119-158`), `VisualizationViewer` (`:171`), `Geogebra`/`MathAnimatorViewer` (`VisualizationViewer.tsx:17-22`), `InteractiveLessonControls` (`ChatWorkspace.tsx:267-270`); library-level lazy `import("mermaid")` (`Mermaid.tsx:43`), `import("chart.js/auto")` (`VisualizationViewer.tsx:62`), katex plugins (`RichMarkdownRenderer.tsx:147-156`) | VERIFIED |
| Route budget | `web/scripts/route_budgets.mjs:12-34`: `/chat` and `/chat/[sessionId]` **1,020 KB**; `/settings` 840; `/knowledge-bases` 550; co-writer 320/515; reading 1,160; mastery 980; root shell 390 KB. Measures raw size of `<script src=*.js>` chunks present in the route's server HTML minus framework and shared shell (`:96-103`, `:107-118`, `:151-167`); dynamically-imported chunks not listed in that HTML are therefore not counted (PARTIAL: mechanism read, not measured) |
| Current headroom | Last recorded: chat routes **1020 KB / 1020 KB**, shell 292/390 KB, budgets unchanged (`spec/egm/interactive_20261102_implementation.md:81`); earlier 1,003/1,020 (`conversational_explainer_i8_results.md:~33`). The team keeps new code under budget by deferring chunks (`spec/web/features-chat.md`: "dynamic chunk loads only after an explicit Interactive start... keeping capture code out of Home's initial route budget") | VERIFIED (doc evidence); effectively zero headroom for static imports in `/chat` |
| dependency-cruiser rules | (`web/.dependency-cruiser.cjs:1-52`) no cycles; `contracts/` imports nothing outside itself; `shared/` cannot import app/components/context/features; `features/*/(model|store|transport)/` cannot import `app|components|context` (exception only `features/settings/store/SettingsStore.tsx`); `lib/` cannot import `app|components|context`; no importing `page.tsx`. Scope scanned: `app components context contracts features hooks lib shared` (`package.json` script `architecture:check`). Consequence: canvas **model/ops/validation** must live in `features/chat/model` or `lib` with no component import; the Excalidraw component lives in `components/` |
| import-linter (backend) | `.importlinter:1-37`: `core` may not import `app/api/runtime/services`; `runtime, services, knowledge, learning, multi_user, capabilities, agents` may not import `api`; `app` may not import `api`. `python scripts/check_architecture.py` also runs (`AGENT.md:11`). Canvas op schema in `deeptutor/core` (values only); executor/validator in `services` or `capabilities`; wire model in `api/contracts` |
| i18n | `i18n:parity` enforces **en <-> zh** file and key parity only (`web/scripts/i18n_parity.mjs:34-76`), `i18n:audit` flags untranslated JSX text/`title|placeholder|alt|aria-label` (`i18n_audit.mjs:25-45`); locales on disk: de, en, fr, pl, uk, zh (`web/locales/`). Larger blob: `locales/zh/app.json` 395 KB. Recent work updated all six (`interactive_20261102_implementation.md:82`) but only en/zh is gated |
| Contracts | `npm run contracts:check` regenerates TS from saved schemas (`package.json`); `StreamEventType` wire enum (`turn_protocol.py:47`) and generated `contracts/generated/turn-protocol` — adding an event type means regenerating; adding keys inside `metadata` does not |
| CSP / headers | `web/next.config.js` has **no `headers()`**; `web/proxy.ts` sets none (only rewrites and auth redirects, `proxy.ts:50-101`). No global CSP on the app origin. CSP exists only on specific backend responses: visualizer iframe assets `script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'none'; frame-src 'none'; frame-ancestors 'self'` (`api/routers/visualizers.py:20-26,:140`), plugin frontends `... sandbox allow-scripts` (`plugins.py:44-52,:407`), presented workspace files `sandbox; default-src 'none'; img-src data: blob:` (`workspace.py:362-366`). Implication: an Excalidraw component mounted in the host page (not iframe) is not blocked by any CSP in this repo; if it were placed in the visualizer-iframe path it would hit `connect-src 'none'`, no workers (`worker-src` unset -> falls to `script-src 'self'`; blob workers would need `blob:`), and fonts only `'self' data:`. HTML visualizations in chat run in `sandbox="allow-scripts"` null-origin iframes (`VisualizationViewer.tsx:160,187,246`; `web/lib/iframe-html.ts:68-87`) |
| External runtime fetches already tolerated | GeoGebra script from geogebra.org (`Geogebra.tsx:37`); Google Fonts via `next/font/google` (`web/app/layout.tsx:2`) |
| Architecture-check scope | `hooks/` and `features/` are scanned, so `useQuietFoundation` (hooks) importing features is allowed | `package.json` architecture:check |

---

## 6. Free-tier deployment (`docs-for-user/FREE_TIER_DEPLOYMENT.md`, untracked, 57 lines, dated 3 Nov 2026)

VERIFIED by reading the file (line numbers from the file):
- Recommended target: one Oracle Cloud Always Free ARM64 Ubuntu VM, **2 OCPU, 12 GB RAM, 100 GB disk** (`:21`), Caddy HTTPS (`:32`), Next.js :3782 -> FastAPI :8001 -> SQLite + data tree + external model/speech providers + isolated runner (`:23-28`). Account entitlement cited as 1,500 OCPU-hours, 9,000 GB-hours, 200 GB total block storage (`:21`).
- Single backend worker with memory coordination; Redis only for multi-worker (`:30`). Keep SQLite; PocketBase lacks needed ops; "Supabase/Neon are not implemented session backends" (`:17`).
- "The latest Generative UI research is design work, not an additional shipped runtime." (`:17`) (reported only).
- Execution: use isolated runner or disable; "defer heavy OCR, local model inference, Manim, and media generation until dependencies and memory are measured" (`:53`).
- Providers must be funded/quota'd; AI calls are not free (`:52`); interactive microphone needs HTTPS (`:53`).
- Persist and back up all of `/app/data` and `/workspace`; SQLite-aware backups (`:50`).
- Frontend-only free hosts (Vercel/Netlify) still need the backend; Render free loses local files (`:40-42`).
- No per-feature memory/CPU measurement exists in this doc; it states "No deployment or application test run is established" (`:55`).

Relevance to canvas: client-side canvas costs nothing on the VM; costs land on (a) model calls (gpt-4.1-mini only), (b) any server-side render (Manim) which the doc defers, (c) SQLite size from stored operation logs, (d) the browser bundle (see route budget).

---

## 7. Prior mentions of canvas / whiteboard / diagram-operation concepts in `spec/egm`

(Reported without judgement.)

- `canvas`, `whiteboard`, `excalidraw`, `tldraw` as drawing-surface terms: NOT FOUND in any `spec/egm/*.md` outside the new `research/teaching-environment/` folder (grep of `spec/egm` excluding that folder returned no hits for those four terms).
- "diagram" appears only as a **structural unit kind** or rendered-content class, not as an operation target:
  - `spec/egm/concepts_brief_slice2.md:77` ("Layer A (structure): ... code, formula, table, quote, diagram, and the lesson `Next:` line"), `:160` (a Mermaid container means diagram), `:171` (table or diagram actions), `:179` (closed `kind` set incl. diagram), `:195`.
  - `spec/egm/conversational_explainer_implementation_design_v1.md:432` (tables, diagrams and mathematics explained in words by the generator; reject ...).
  - `spec/egm/research/contextual_learning_review_context.md:14, :53` (structural type vs semantic role; markdown/renderers file list).
  - `spec/egm/conversational_explainer_i2_admission_proof.md:47` is a Mermaid `stateDiagram-v2`, unrelated.
- The current brief (`spec/egm/concepts_brief.md`) does not mention visual surfaces beyond "concept blocks" and Little Aven (full read, 193 lines). Its non-goals exclude "a separate course generator, tutor, ... playback engine, orchestration framework" (`:101-103`).
- `docs-for-user/FREE_TIER_DEPLOYMENT.md:17` mentions "latest Generative UI research" as design work.
- Sibling research files (`pedagogy_and_patterns.md`, `excalidraw_and_alternatives.md`) exist in `spec/egm/research/teaching-environment/` but were written by other passes; not used as evidence here.

---

## Seams and gaps

### (a) Existing seams a canvas teaching surface could reuse

1. **Coordinator token fencing** (`explanation.ts:34-40,:163-170,:319`) and bridge `emit` stamping (`ExplanationBridge.tsx:79-82`): the established way to drop stale async results. A new `APPLY_CANVAS_OPS` work type fits the existing `ExplanationWork` union and port `execute` (`useQuietFoundation.ts:197`).
2. **Concept-level sequencing + Continue boundary** (`explanation.ts:507-516`, `returnHome :274`): canvas steps can be attached per `home_unit` revision, keeping "concepts in order, only Continue requests next batch".
3. **Loop-extension mechanism** (`capabilities/protocol.py`, registry `capabilities/registry.py:52-90`): add prompt block + owned tools (`owned_tools`, `augment_kwargs` for server-injected private context) without a new capability. The `lesson` extension (`lesson/loop.py`) is the template: prompt-only, gated by flags.
4. **Validated typed-payload tool** (`visualizers/tool.py:61-140`): schema validate -> structured failure text -> model retries -> committed envelope. Directly reusable shape for "specialist proposes operations, execution layer validates". Manifest model with local-only JSON schema, 200k char cap (`visualizers/protocol.py`).
5. **Tool-result metadata channel** (`tool_dispatch.py:889-901`, web `trace/model.ts:47`) plus preview preservation list (`event_preview.py:36`): cheapest agent -> UI transport, persisted and replayable.
6. **Parallel tool execution in one round** (`tool_dispatch.py:331`): several preparation tools can run concurrently without new infrastructure.
7. **Derived-execution turn precedent** (`turns/narration.py:15,154`, `subscribe_turn(execution_kind)` `app/service.py:337-343`): a second journaled execution with its own lease already exists beside conversation turns, if specialist work must outlive a chat round.
8. **Panel tab host** (`SessionViewerPanel.tsx:174-203, :969-996`): `geogebra`/`subagent` tabs show how to add a tab kind, dedupe by id, and auto-open the panel.
9. **Lazy-load recipe** (`ChatWorkspace.tsx:267-270`, `ChatMessageList.tsx:119-158`): the proven way to keep a heavy client component out of the 1,020 KB `/chat` budget.
10. **Bounded revisioned CAS checkpoint** (`learning_experience.py`, `sessions.py` PATCH): pattern for small, per-root-session, optimistic-concurrency state. It is 64 KB and `extra="forbid"`, so it can hold at most a pointer/revision, not a drawing.
11. **Workspace item store** (`workspace/service.py:616-690`): immutable content-addressed files with sandboxed serving CSP; usable for snapshots/exports (PNG/SVG/`.excalidraw` JSON) but not for live revisions.
12. **Sandboxed iframe protocol** (`visualizers/README.md`; `VisualizationViewer.tsx:246-250` postMessage `render`; frame -> host `prompt`/`resize`): an existing isolation boundary and a way for an embedded surface to send a learner question back to the host.
13. **Retained-input ledger and settlement** (`retained-input.ts`, `SubmissionSettlementClient.ts:53`): reuse for learner edits/questions made on the canvas that must supersede current teaching.

### (b) Things that do NOT exist (new work)

- Any canvas/whiteboard/Excalidraw dependency, component, or mention in code (NOT FOUND: `web/package.json`, `web/node_modules/@excalidraw`, `deeptutor/`).
- Any internal "specialist agent" spawn API; the only "subagent" is the external Claude Code/Codex consultant (`capabilities/subagent/capability.py:1-11`).
- Multiple capabilities per turn (`orchestrator.py:98,153`); any background specialist that streams into a running turn (other than a derived narration-style turn).
- A canvas target kind in the coordinator, checkpoint schema, `ExplanationRequest`, or `validRender` (all closed to `home_unit | exploration_answer`).
- Any per-session artifact store with revisions / operation log / undo; any server-side canvas state; the 64 KB checkpoint cannot hold it.
- An "execution layer" that validates and applies operations: nothing validates drawing ops; the only validator is the visualizer payload schema (`visualizers/protocol.py`, jsonschema).
- Inline per-event rendering of artifacts in a lesson/chat message: `VisualizationViewer` is gated by `msg.capability === "visualize"` (`ChatMessageList.tsx:832`), and `submit_visualization` is only active in visualize mode (`visualizers/loop_capability.py`). Lessons/Little Aven render markdown only.
- Narration awareness of non-text content (Explainer prompt gets text only, `explainer.py:21-26`).
- Word/sentence-level TTS timing and any speech-to-canvas sync clock; coordinator progress is whole-clip only (`speech-playback.ts:6-9`).
- Learner-side canvas input events (draw/select) as a coordinator event; `ExplanationEvent` union (`explanation.ts:81-105`) has none.
- Typed-payload wire event: no `canvas_op` stream event type; adding one means changing `core/stream.py:17`, `turn_protocol.py:47` and regenerating `web/contracts/generated` (alternatively ride in `metadata`).
- Hands-free Interactive qualification (release gates unpassed, `i8_results.md:3-6`).

### (c) Surprises and risks

1. **`/chat` route budget is at the ceiling**: 1020/1020 KB (`interactive_20261102_implementation.md:81`). Any static import of a canvas library into the chat bundle fails `perf:check`; it must be `dynamic(..., {ssr:false})` and referenced only after an explicit action. Excalidraw is large and brings fonts/assets; none is installed.
2. **Preview truncation can silently drop operation payloads on reload**: session-detail returns <=200 events / 128 KB, 16 KB legacy payload caps (`event_preview.py:13-15,:64-81`). Only `ask_user`/`mastery_question` cards are protected by key (`:36`). A long op log in `tool_result` metadata would lose rows on reload unless stored elsewhere or the key is added; full trace is only "fetched on demand".
3. **Whole-message visualization renderer**: `ChatMessageList.tsx:831-834,:1188` swaps the message body for the viewer when `capability==="visualize"`; this is not usable inside a lesson turn without a new inline-artifact renderer.
4. **Closed schemas everywhere on the explainer path**: `ExplanationRequest` (`extra="forbid"`, frozen, `turn_request.py:151`), checkpoint models (`extra="forbid"`, `learning_experience.py:36`), wire models (`WireModel extra="forbid"`, `turn_protocol.py:~65`). A new target kind is a coordinated change across Python, generated TS contracts and persisted data (existing checkpoints use `v:1`).
5. **gpt-4.1-mini only**: the narration path is one completion with `max_tokens=1800` and a one-retry rewrite (`explainer.py:33-54`); the visualization path already depends on native tool-calling and warns when disabled (`visualize/capability.py:33-52`). Operation-generating specialists will lean on the tool-calling + validator-retry pattern; no evidence in this pass about gpt-4.1-mini quality on drawing ops (not tested, per task rules).
6. **Spec/code/doc drift on Interactive**: "hard disabled" (`i8_results.md:3-5`), "unavailable" (`quiet_audio_verification_20261102.md:34`) vs enabled in code (`learning_mode.py:12-39`) and later doc. Stale comment `runtime_settings.py:1548` says flags are "all off by default" while defaults are all True (`:44-52`). Treat feature state as "code-enabled, ungated by release criteria, unqualified".
7. **Release held**: the existing explainer is explicitly not released (`i8_results.md:3-6`); a new surface will stack on an unreleased base, and PocketBase deployments cannot run it (`sessions.py:87-92`).
8. **External CDN dependency already present**: GeoGebra loads from geogebra.org at runtime (`Geogebra.tsx:37`); Excalidraw typically also fetches fonts/libraries from CDN unless self-hosted. There is no app-origin CSP to block this, but the visualizer-iframe CSP would (`connect-src 'none'`, `font-src 'self' data:`) if canvas were hosted there.
9. **`cytoscape` is a dead dependency in practice** (declared, aliased in `next.config.js:142-165`, never imported) — shows the repo tolerates unused heavy deps but does not need them.
10. **Coordination model is client-authoritative**: ownership/supersession truth lives in browser memory (`explanation.ts:175-185`, "Page-local ownership only" `:21`) with only a 64 KB CAS checkpoint server-side. A multi-device or reload-resume canvas would need server-side state that does not exist; reload "remains silent" and never auto-resumes speech (`i8_results.md:~18`).
11. **Single-worker, memory-coordinated free-tier target** (`FREE_TIER_DEPLOYMENT.md:30`): parallel specialist work competes for 2 OCPU / 12 GB with the backend, runner and Next server; Manim and media generation are explicitly deferred (`:53`).
12. **Everything is gated per workspace/user scope**: stores, retention, attachments and workspace items are all owner-scoped (`scope.py:12-23`, `retained-input.ts:10-16`); a canvas store would need the same `StoreScope` plumbing and `data/users/<uid>/` placement to be multi-user-safe.
13. **No test/run evidence in this pass**: all findings are from reading source and docs; nothing was executed.
