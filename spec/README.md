# DeepTutor package architecture blueprint

Source snapshot: `a31d82624c27d75f4e771d4fcb78dce16470b383`. Analysis date: 2026-10-29 (Asia/Calcutta). This is a documentation-only, package-level description of the checked-out implementation. [All files and change status](FILE_MANIFEST.md), [verification evidence and limits](VERIFICATION_REPORT.md), and [document/source discrepancies](DRIFT_REPORT.md) accompany the contracts.

## System Overview

DeepTutor combines a Python application/runtime, a Next.js browser frontend, a Typer CLI and provider/content/channel integrations. Interactive CLI, WebSocket and SDK submissions converge on `[deeptutor/app/service.py:TurnApplicationService]`, which resolves scoped stores and runtime ownership before executing a turn. The SDK is the `deeptutor/app/` package, not a single app.py module. `[deeptutor/runtime/turn_engine.py:TurnEngine.execute]` constructs `[deeptutor/runtime/orchestrator.py:ChatOrchestrator]`, selects a turn capability and streams its execution.

The two plugin levels have different lifetimes. `[deeptutor/runtime/registry/tool_registry.py:ToolRegistry]` exposes single-call tools; `[deeptutor/runtime/registry/capability_registry.py:CapabilityRegistry]` resolves turn-owning capabilities and loop extensions. Built-in descriptors are lazy-loaded; context/account/capability rules determine which tools are actually mounted. There are 101 built-in tool descriptors, eight user toggles, 25 configurable built-ins, 11 built-in turn capabilities and 14 loop extensions in this snapshot. The exhaustive source-backed lists are in the [tools](backend/tools-builtin.md), [composition](backend/agents-_shared.md) and [registry](backend/runtime-registry.md) contracts.

IM and scheduled work have separate admission/history paths. `[deeptutor/services/partners/runtime.py:PartnerRunner._execute_turn]` invokes the shared TurnEngine directly and uses Partner JSONL sessions; `[deeptutor/services/cron/executor.py:_execute_chat_job]` invokes the engine directly and explicitly uses SQLite. Neither path inherits every interactive application-service admission/idempotency/replay property. The diagram preserves this distinction.

```mermaid
flowchart TD
  Browser[Next.js browser UI] --> Proxy[Next proxy and upload handlers]
  Proxy --> WS[FastAPI WebSocket /ws]
  CLI[Typer interactive run/chat] --> SDK[DeepTutorApp facade]
  Python[Python SDK caller] --> SDK
  WS --> App[TurnApplicationService]
  SDK --> App
  App --> Runtime[Scoped TurnRuntimeManager services]
  Runtime --> Engine[TurnEngine]
  Engine --> Orchestrator[ChatOrchestrator and per-turn StreamBus]
  Orchestrator --> Capabilities[CapabilityRegistry]
  Capabilities --> Pipelines[Capability / agent pipelines]
  Pipelines --> Tools[ToolRegistry and context / account mount gates]
  Tools --> Services[LLM / RAG / MCP / sandbox / content services]
  Services --> Providers[External model, search, content and execution providers]
  App <--> Coordinator[Memory or Redis coordinator: leases, commands, live streams]
  Runtime <--> Journal[TurnEventJournal / event batching]
  Journal <--> Coordinator
  Journal --> Store[Scoped SQLite or PocketBase session store]
  Store --> App
  App --> WS
  WS --> Browser
  IM[16 IM channel adapters] <--> Partner[PartnerRunner and message bus]
  Partner --> Engine
  Partner --> PartnerHistory[PartnerSessionStore JSONL history]
  Cron[Cron scheduler / owner restoration] --> Engine
  Cron --> CronHistory[Explicit SQLite chat history]
  Cron --> Partner
```

This is a dependency/data-flow sketch, not a claim that all edges are synchronous. Capability execution and subscriber forwarding run in tasks; live publication and durable batching are separate operations. HTTP API content/settings endpoints also call services without entering a chat turn. Source owners: `[deeptutor/app/container.py:ApplicationContainer]`, `[deeptutor/services/session/turn_runtime.py:TurnRuntimeManager]`, `[deeptutor/runtime/coordination/journal.py:TurnEventJournal]`, `[deeptutor/api/routers/unified_ws.py:unified_websocket]`.

## Subdirectories & System Boundaries

Every contract is reachable through the area indexes below. [The file manifest](FILE_MANIFEST.md) provides a direct link to every spec document, including the preserved preparation baseline.

| Boundary | Area index | Responsibility |
| --- | --- | --- |
| Core/application/runtime | [Core platform](backend/core-platform-index.md) | SDK, values/protocols, orchestration, coordination, plugins, logging, localization, shipped skills |
| Agents and tools | [Agents/tools](backend/agents-tools-index.md) | Agent loops/pipelines, built-in/deferred tools, registry and composition gates |
| Capabilities | [Capabilities](backend/capabilities-index.md) | Turn capabilities, loop extensions, configuration/prompts/results |
| HTTP/WebSocket API and identity | [API](backend/api-index.md) | 677 explicit HTTP registrations and nine WebSocket endpoints; mount/handler auth, lifecycle and multi-user scope |
| Domain content/channels | [Domain](backend/domain-index.md) | Books, co-writing, knowledge/learning, reading/video, visualizers and every IM adapter |
| Services A | [cli_apps through llm](backend/services/index-a.md) | Configuration/auth/setup primitives, indexing sources, models and LLM |
| Services B | [mcp through rag](backend/services/index-b.md) | MCP/memory/notebooks/parsing/Partners/practice/prompts and RAG splits |
| Services C | [research through workspace](backend/services/index-c.md) | Search/sandbox/session/settings/storage/subagent/media/workspace plus loose service modules |
| Browser components A | [access through memory](web/components-index-a.md) | Shared UI surfaces, chat/composer/preview, content shells |
| Browser components B | [notebook through workspaces](web/components-index-b.md) | Content/settings/navigation/task/media/workspace UI |
| Browser app/features | [App and features](web/app-features-index.md) | Complete URL map, transports/controllers/stores, generated contracts, contexts/hooks/localization |
| Browser libraries/tooling | [Lib and tooling](web/lib-tooling-index.md) | All 205 lib files, build/test/proxy config, responsive/mobile evidence |
| CLI and infrastructure | [CLI/infra](cli-infra/index.md) | Complete command tree, packages, Docker/Compose, workflow jobs/triggers, scripts and public variable names |
| Backend tests | [Test layout](tests/backend-tests.md) | Runner/markers/layout only; test presence does not establish passing coverage |

### Product and delivery surfaces

- **Backend:** Python >=3.11,<3.15, with the public entry points and optional integrations declared in `[pyproject.toml:requires-python]`, `[pyproject.toml:deeptutor]` and the optional-dependency groups. The API application/startup belongs to [api-main](backend/api-main.md).
- **Frontend:** `web/` contains the Next.js App Router application. Its [complete route map](web/app.md) covers 62 page files plus the two upload route-handler files; its transport uses canonical v2 wire contracts. [Build/scripts/public assets](web/tooling.md) are separate from feature state.
- **Website:** this checkout's application manifests identify the web application and packaged standalone assets. Public website/docs links in README prose are external references; no separate tracked marketing-site application is established by the selected source inventory. [Content layout](cli-infra/content-layout.md) records the local documentation/assets boundary.
- **Mobile:** this snapshot provides responsive browser UI, including mobile drawer/viewport behavior and iPhone browser test projects; the bounded native-framework/source search found no native mobile application. [Mobile evidence](web/mobile.md) documents the search scope and positive implementation evidence rather than assuming mobile from a pathname.
- **CLI/SDK:** the [command contract](cli-infra/cli.md) lists 76 command paths and one chat callback across 13 named group mounts over 12 Typer objects. `skill`/`skills` alias one implementation. `[deeptutor/app/facade.py:DeepTutorApp]` is the stable Python facade.
- **Infrastructure:** two Dockerfiles, five Compose variants and four workflows/11 jobs are documented in [containers](cli-infra/containers.md) and [workflows](cli-infra/workflows.md). The source CLI-only package and packaged web payload have distinct [distribution contracts](cli-infra/packaging.md).

## End-to-end flows

### Interactive browser chat and durable replay

1. Feature/controller/composer state builds a request using `[web/features/chat/transport/UnifiedTurnClient.ts:UnifiedTurnClient]` and `[web/features/chat/transport/TurnRuntimeClient.ts:TurnRuntimeClient]`. The [chat feature contract](web/features-chat.md) owns request admission, sequence/reconnect/ACK handling and state reconciliation. The [proxy](web/tooling.md) resolves runtime backend URLs and forwards the appropriate paths.
2. `[deeptutor/api/routers/auth.py:ws_require_auth]` authenticates before `/ws` accept, installs user/workspace context and returns its reset token. `[deeptutor/api/routers/unified_ws.py:unified_websocket]` resolves one scoped application service for the socket, validates JSON objects, exact protocol version2.0 and the discriminated command model. `[deeptutor/api/contracts/turn_protocol.py:ClientCommand]` is the wire authority.
3. Start/message dispatch invokes `[deeptutor/app/service.py:TurnApplicationService.start_turn]`. TurnRequest payload conversion preserves omitted workspace/parent fields, which differ from explicit null. The application resolves workspace before store/runtime. Submission reservation/replacement is an optional store seam implemented by SQLite; the shared protocol and PocketBase implementation do not provide the same optional seams, so this is not a universal exactly-once admission promise.
4. `[deeptutor/services/session/turns/request_preparer.py:TurnRequestPreparer.start_turn]` validates scope/archive/resource/capability/model/tool choices, restores or explicitly clears preferences, acquires coordinated ownership when configured, persists admission and schedules execution. `[deeptutor/services/session/turns/executor.py:TurnExecutor]` builds history/attachments/references and execution context, pins selected resources/models and invokes TurnEngine.
5. `[deeptutor/runtime/orchestrator.py:ChatOrchestrator.handle]` selects the requested/default chat capability, emits session identity, runs the capability against a per-turn StreamBus and finalizes terminal status/usage. Registry lookup and tool mounting remain separate decisions. Unknown capability and failed/incomplete execution produce explicit failure events; a result helper is not a substitute for runtime terminal ownership.
6. The runtime captures visible answer segments, branch/provider state and artifact attachments. `[deeptutor/runtime/coordination/journal.py:TurnEventJournal.publish]` publishes to the shared live stream before buffering durable events; batch thresholds/flush intervals are distinct from publication. Terminal flushing and store fencing/status transitions establish terminal persistence. Local engine DONE is withheld until the persisted/reconciled outcome is prepared. See [turn runtime](backend/services/session-turns.md), [stores](backend/services/session-stores.md) and [coordination](backend/runtime-coordination.md).
7. `[deeptutor/app/service.py:TurnApplicationService.subscribe_turn]` merges durable history and live coordinator tail, suppresses repeated sequence positions and permits post-DONE title metadata while ownership remains. Subscribing/resuming/checking active state does not claim/recover an owner. The browser validates frames, maintains monotonic cursors, buffers bounded gaps then requests replay, and separates rejected commands from uncertain delivery. Cancel/reply/user_input use command IDs and explicit ACKs.
8. On WebSocket disconnect, forwarding subscriptions stop and user context resets; the independently owned durable turn is not cancelled merely because the socket closed. An explicit cancellation command targets the owner. UI completion reconciles persisted message identities; title metadata can arrive later. Orchestrator iterator closure and IM/background cancellation have their own lifecycles and must not be confused with transport disconnect.

### Knowledge indexing and retrieval

1. [Knowledge API](backend/api-knowledge.md) resolves account/resource policy and the selected KB/provider. Creation/upload/rebuild/retry are mutating commands; progress and `[deeptutor/api/routers/knowledge.py:get_indexing_run]` are observers and do not silently restart work. [Knowledge domain](backend/domain-knowledge.md) owns catalog/indexing receipts and progress ports.
2. `[deeptutor/services/rag/service.py:RAGService]` chooses an explicit creation override before the KB's persisted provider binding/legacy fallback/default. Provider and embedding signatures/version metadata preserve the indexing/query contract; the cache includes the relevant provider/base-directory scope. [Pipeline](backend/services/rag-pipeline.md) and [binding/storage](backend/services/rag-storage.md) document these rules.
3. Local LlamaIndex/GraphRAG/LightRAG pipelines parse/process documents and publish provider-specific ready outputs. LightRAG uses native queued ingress, pinned role/embedding policy and explicit publication/reconciliation; indexing receipts/progress are separate from an already-published usable index. [Indexing/recovery](backend/services/rag-indexing.md) owns the source-specific differences and failure/partial states.
4. Retrieval resolves the bound engine/mode, optional query rewriting, supported structural/vector/graph retrieval and normalizes source-bearing output. [Retrieval](backend/services/rag-retrieval.md) documents source pages/visuals and evaluation. A metadata claim of readiness is insufficient without the provider's required ready output.
5. Remote LightRAG server/IMA/WeKnora/Kiwix are retrieval/connection boundaries rather than local index owners. PageIndex Cloud/OSS supply SDK tools inside an agent reasoning loop; ordinary ranked-chunk search/evaluation is deliberately unsupported there. Runtime factory dispatch has nine providers; its separate UI list omits Kiwix in this snapshot. This difference is recorded rather than merging the two surfaces into one invented list.

### Partners, IM channels and scheduled work

1. [Channel adapters](backend/domain-partners.md) register 16 concrete BaseChannel implementations. Their credentials, network transports, allowlists, thread/session keys, incoming/media handling, streaming and outbound limitations differ; the per-adapter table records them. Helper modules are not counted as adapters.
2. The [Partners service](backend/services/partners.md) owns manager start/stop/reload, message bus/runner and per-account use/manage scope. `[deeptutor/services/partners/runtime.py:PartnerRunner.process_message]` serializes a session/actor lane, dispatches commands and constructs the execution request/context. Account assignment does not imply configuration ownership; `[deeptutor/multi_user/partner_access.py:can_manage_partner]` and can_use_partner remain distinct.
3. `[deeptutor/services/partners/runtime.py:PartnerRunner._execute_turn]` calls TurnEngine directly. Optional persistence appends user and nonempty assistant results to `[deeptutor/services/partners/sessions.py:PartnerSessionStore]`, with separate JSONL/index, captured events and model/artifact metadata. This is not the interactive session store's durable application admission/journal protocol.
4. Stream/final responses return through the message bus and selected adapter. Partner-scoped paths and actor-specific history separate channel/account state; source-backed path ownership is documented without reading credentials, stored messages or downloaded media.
5. `[deeptutor/services/cron/service.py:CronService]` persists jobs separately from the live leader timer and restores the recorded owner when executing. Chat jobs use the lower-level engine and explicit SQLite history; Partner jobs invoke the runner/delivery path. [Cron](backend/services/cron.md) documents schedule validation, cancellation and leader/store lifetime differences.

## Global Invariants

- **Dependency direction is enforced by named rules.** `[.importlinter:core-purity]` forbids core→app/api/runtime/services. `[.importlinter:no-api-backimports]` forbids runtime/services/knowledge/learning/multi_user/capabilities/agents→API, with its explicit learning-test exception. `[.importlinter:app-adapter-direction]` forbids app→API. These are specific forbidden imports, not an assumed total ordering.
- **Frontend boundaries are explicit.** `[web/.dependency-cruiser.cjs:forbidden]` rejects cycles, upward imports from contracts/shared/lib and rendering imports from feature model/store/transport (with its named SettingsStore exception); route page modules cannot be imported as dependencies. [Root tooling](cli-infra/tooling.md) and [frontend tooling](web/tooling.md) preserve the exact rules.
- **Identity and content scope are different.** `[deeptutor/multi_user/models.py:UserScope.cache_key]` and `[deeptutor/services/session/scope.py:StoreScope.cache_key]` include scoped identity/resource information. Requests must install scope before resolving stores/runtime; owner-keyed OAuth assets differ from workspace-keyed content. Compatibility local-admin fallbacks are not appropriate substitutes for request authentication.
- **Policy is layered.** `[deeptutor/api/main.py:_auth]` means require_learning_surface, not just a valid token; handler/admin/device/resource checks add restrictions. User toggle selection does not bypass context/capability/account mount rules. Actual toggle and mount tables are linked above.
- **Coordinator ownership is not persistence.** Leases/commands/live streams and durable event/store fencing have separate responsibilities. `[deeptutor/runtime/coordination/settings.py:CoordinationSettings.validate]` requires Redis for multi-worker mode; a memory coordinator is process-local. Recovery/status observation does not silently assume execution ownership.
- **Retries do not imply exactly-once output.** Submission reservation is store-capability conditional. LLM stream retry callbacks have no universal rollback/delta suppression; provider-specific request compatibility and usage accounting are in [LLM](backend/services/llm.md), [provider adapters](backend/services/llm-providers.md) and [streaming/usage](backend/services/llm-streaming-usage.md).
- **Shared result/status descriptions must follow implementation.** The question capability's manifest stages and actual pipeline stages differ; the contracts preserve both. The actual shared capability-result implementation is under agents/_shared, not a nonexistent capabilities/_shared.py path.

## Global Side Effects

| Resource / effect | Source owner and boundary |
| --- | --- |
| Primary runtime settings | `[deeptutor/services/config/runtime_settings.py:RuntimeSettingsService]`: data/user/settings JSON documents and process-environment export/override rules; project .env files are intentionally ignored by this service |
| Legacy behavior/memory settings | `[deeptutor/utils/config_manager.py:ConfigManager]`: main.yaml under the selected runtime settings root, process singleton and locked atomic YAML writes; not a claim that every setting is JSON or per-user scoped |
| Sessions, messages, turns and receipts | [Session store contracts](backend/services/session-stores.md): scoped SQLite or configured PocketBase, with store-specific optional functionality |
| Live ownership/commands/events | [Coordination](backend/runtime-coordination.md): memory/Redis leases/streams, renewal, recovery and durable event batching |
| Knowledge/indexes/media/artifacts | [Domain knowledge](backend/domain-knowledge.md), [RAG storage](backend/services/rag-storage.md), [attachment storage](backend/services/storage.md), [workspace](backend/services/workspace.md) |
| Memory | [Memory service](backend/services/memory.md): trace/snapshot/Markdown/meta/backup state and consolidation calls |
| Identity/grants/device/handoff/audit | [Multi-user](backend/multi-user.md): deployment-private state, context/permission resolution and atomic writes; actual content excluded from this analysis |
| Partners/cron | [Partners](backend/services/partners.md), [channel domain](backend/domain-partners.md), [cron](backend/services/cron.md): network sessions, separate message history, job persistence and tasks |
| External execution/providers | [LLM](backend/services/llm.md), [MCP](backend/services/mcp.md), [sandbox](backend/services/sandbox.md), [subagent](backend/services/subagent.md), search/media/source services: network/subprocess/provider usage and generated output |
| Browser state | [Chat feature](web/features-chat.md), [contexts/hooks](web/app-features-index.md), [lib subjects](web/lib-tooling-index.md): subscriptions, timers, DOM/storage/cache and optimistic/reconciled state |
| Build/deployment | [Containers](cli-infra/containers.md), [workflows](cli-infra/workflows.md), [packaging](cli-infra/packaging.md): dependency/build artifacts, listeners/processes, image/wheel publication when explicitly executed |

The paths above are derived from implementation. No local .env, runtime user data, stored secrets or credential values were inspected. The public environment template is inventoried by [variable names only](cli-infra/environment.md). No application import, dependency install, test/build, container action, staging or commit was performed for this documentation pass.

## System Verification

Actual documentation checks and remaining limits are recorded in [VERIFICATION_REPORT](VERIFICATION_REPORT.md). They include full-text document reads, heading/fence/table/link checks, source-selector resolution, complete route/command/model/registry comparisons, explicit file ownership and preservation of the non-spec source snapshot. Those checks establish the documented local interfaces and source evidence; they do not establish live provider compatibility, deployment readiness or passing application tests.

The following are source-configured commands for a separately configured application verification run; they were **not run** here:

| Working directory | Command | Source configuration |
| --- | --- | --- |
| Repository root | `python -m pytest tests deeptutor/learning/tests` | pyproject pytest roots/options and tests workflow |
| Repository root | `lint-imports` and `python scripts/check_architecture.py` | .importlinter and tests workflow |
| Repository root | `ruff check .` and `ruff format --check .` | pyproject and tests workflow |
| web | `npm run contracts:check` | package script reads local saved schemas/generated files |
| web | `npm run architecture:check`, `npm run typecheck` | dependency-cruiser and isolated typecheck wrapper |
| web | `npm run test:node`, `npm run test:unit`, `npm run lint`, `npm run i18n:check` | package scripts and runner configs |
| web | `npm run check` | deterministic frontend checks, build and performance budgets |
| web | `npm run audit`, `npm run test:e2e:critical`, `npm run test:e2e:multi-worker` | Playwright projects; reachable configured services required |

The Python API schema exporter is intentionally absent from the executed checks: rendering imports the effectful API module even with --check. Inspecting source/AST and saved schema files avoids that initialization. The preparation [plan](EGM_PREPARATION.md), [scope snapshot](EGM_PACKAGE_SCOPE.md) and [baseline audit](EGM_EXISTING_AUDIT.md) remain available as historical inputs; current contracts and verification reports describe the completed execution snapshot.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

Slice 1 now has owning [lifecycle service](backend/services/responsibility.md), [v1 HTTP/SSE](backend/api-responsibilities.md) and [browser feature](web/features-responsibilities.md) contracts. [Evaluation instructions](../docs-for-user/responsibility-lifecycle-evaluation.md) and [implementation evidence](egm/persistent-personal-agent/implementation/slice_01_results.md) name actual commands, runtime, failure cuts and remaining scope. T1–T7 have scoped specification/quality approval; T8 documentation is ready for independent review and final whole-slice review remains pending. This addition does not revise the October source-snapshot counts or close full AVEN/U2/A–G/GF gates.


## Slice 2 implementation delta — 2026-11-15

The preceding source snapshot and the Slice 1 delta remain unchanged. This dated addition describes the synthetic planner handoff; the independent implementation review and results record are still being completed. It does not revise the October source-snapshot counts or close any full AVEN, U2, A–G or GF gate.

A separately run synthetic planner worker now takes a planning unit of a tracking-only responsibility through the ledger owner over a private signed loopback listener and returns a synthetic plan proposal that is not adopted; the parent stays `waiting` with blocker `execution_unavailable`. Navigation: [lifecycle service](backend/services/responsibility.md) (schema version 2, registration, S2-D3 kind rule, S2-D4 clarification), [HTTP and listener](backend/api-responsibilities.md), [worker processes](backend/core-workers.md), [browser section](web/features-responsibilities.md) and [evaluation instructions](../docs-for-user/responsibility-lifecycle-evaluation.md). Registered in the [file manifest](FILE_MANIFEST.md). Fence-and-re-offer after lease expiry is valid only for owner-mediated assignment kinds; stop evidence for an unmediated kind does not exist.


## Slice 3 implementation and review correction — 2026-11-16

Whole-parent accounting now reserves and settles synthetic planning usage across scope revisions, under operator-defined shared payers. The parent remains `waiting / execution_unavailable` and `execution_supported` remains false. Owning contracts: [accounting service](backend/services/responsibility.md), [HTTP](backend/api-responsibilities.md), [worker](backend/core-workers.md), [web section](web/features-responsibilities.md), [tooling](web/tooling.md). [Slice 3 results](egm/persistent-personal-agent/implementation/slice_03_results.md), [programme ledger](egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md) and [handoff](egm/persistent-personal-agent/implementation/SESSION_HANDOFF_2026-11-16.md) distinguish implemented fixes from executed verification and remaining qualification. N4 is next in dependency order and has not started.

## Slice 4 trusted test effects — 2026-11-16

The opt-in N4 implementation is described by [selected owner decisions](egm/persistent-personal-agent/implementation/slice_04_owner_decisions_2026-11-16.md), [independently reviewed design](egm/persistent-personal-agent/implementation/slice_04_effects_design_2026-11-16.md), [file plan](egm/persistent-personal-agent/implementation/slice_04_effects_plan_2026-11-16.md) and [results/limits](egm/persistent-personal-agent/implementation/slice_04_results.md). Owning contracts: [service](backend/services/responsibility.md), [native approval session](backend/core-app.md), [HTTP](backend/api-responsibilities.md), [worker](backend/core-workers.md), [browser](web/features-responsibilities.md) and [evaluation](../docs-for-user/responsibility-lifecycle-evaluation.md). It is a fake-only exact-action approval/reconciliation exercise with unchanged tracking parent behavior. Linux-only checks are explicitly deferred on the current Windows host; N5–N9 are not activated.

## N4 implementation record — 2026-11-17

The trusted fake-effect slice is implemented on `work` in `7efcc0308`/`4b1c6f131`. [Results](egm/persistent-personal-agent/implementation/slice_04_results.md), [independent review](egm/persistent-personal-agent/implementation/slice_04_implementation_review_2026-11-16.md) and [verification manifest](egm/persistent-personal-agent/implementation/slice_04_verification_manifest_2026-11-16.json) distinguish the passing Windows fake/native path from broader frontend/legacy blockers and deferred Linux qualification. Parent execution remains unavailable; no N5–N9 or live product provider is activated.
