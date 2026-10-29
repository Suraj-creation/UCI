# DeepTutor existing EGM contract audit

Preparation snapshot: 2026-10-29 (Asia/Calcutta). See the [preparation plan](EGM_PREPARATION.md), [package scope](EGM_PACKAGE_SCOPE.md), and [original handoff](CODEX_HANDOFF.md).

## Scope and method

A fresh-context, instruction-restricted read-only Goldfish fully read all 17 existing architecture contracts, the repository instructions, EGM templates, Codex integration guide, and Codebase Details persona. It checked headings and final sections and spot-checked source definitions. A second fresh scout read key boundary implementations for later planning. The parent independently checked heading/tail metadata, all explicit backend test paths, package scripts, the book typo, and memory citation path.

This is a structural audit plus source-symbol spot-check, not a full behavioral drift report. Source presence does not validate every surrounding invariant or claim. The original 17 contracts were preserved unchanged during preparation. The handoff is a task document and is excluded from the contract count.

## Completeness and repair queue

**17/17 contracts have all five base EGM headings and end with a complete, nonempty Verification section. No truncation was observed.** All eight backend contracts also have the two handoff-specific headings. All nine web contracts lack Key files; six also lack the Depends on / used by heading. Missing headings do not mean the corresponding prose is absent.

| Contract | Final Verification | Missing handoff headings | Finding / later repair |
| --- | --- | --- | --- |
| [backend/domain-book.md](backend/domain-book.md) | Complete | None | Correct the invariant's `BookGenerator.generate` to `BlockGenerator.generate`; no `BookGenerator` class was found in that package. |
| [backend/domain-co_writer.md](backend/domain-co_writer.md) | Complete | None | No missing sampled symbol. |
| [backend/services/cli_apps.md](backend/services/cli_apps.md) | Complete | None | Clarify Overview wording: “four leaves (`models`, `catalog`)” names only two modules. Verification's conditional fallback is unnecessary: the named test directory exists. |
| [backend/services/memory.md](backend/services/memory.md) | Complete | None | Expand support-file paths to include `consolidator/`. In particular `[references.py:validate_fact_refs]` resolves to `deeptutor/services/memory/consolidator/references.py:validate_fact_refs`; the symbol exists. |
| [backend/services/model_selection.md](backend/services/model_selection.md) | Complete | None | No missing sampled symbol. |
| [backend/services/research.md](backend/services/research.md) | Complete | None | No missing sampled symbol. |
| [backend/services/sandbox.md](backend/services/sandbox.md) | Complete | None | No missing sampled symbol. |
| [backend/services/search.md](backend/services/search.md) | Complete | None | No missing sampled symbol. |
| [web/components-access.md](web/components-access.md) | Complete | `Key files`, `Depends on / used by` | Group existing dependency/consumer prose under the required heading; add file ownership. |
| [web/components-activity.md](web/components-activity.md) | Complete | `Key files`, `Depends on / used by` | Add required headings using the existing substantial prose and source imports. |
| [web/components-agents.md](web/components-agents.md) | Complete | `Key files`, `Depends on / used by` | Add required headings; normalize annotated default-export and grouped glyph citations. |
| [web/components-auth.md](web/components-auth.md) | Complete | `Key files`, `Depends on / used by` | Three local components plus two dependencies checked. Add required headings. |
| [web/components-cli-apps.md](web/components-cli-apps.md) | Complete | `Key files`, `Depends on / used by` | Add required headings; default CliAppsSection is an annotated selector for an existing default export. |
| [web/components-layout.md](web/components-layout.md) | Complete | `Key files`, `Depends on / used by` | Add required headings; split grouped constants and normalize default-export selectors. |
| [web/components-math-animator.md](web/components-math-animator.md) | Complete | `Key files` | Three named local symbols plus two dependencies checked. Add file inventory. |
| [web/components-mcp.md](web/components-mcp.md) | Complete | `Key files` | Add file inventory; split grouped styles selectors before machine verification. |
| [web/components-memory.md](web/components-memory.md) | Complete | `Key files` | Add file inventory. No missing sampled symbol. |

The confirmed book typo is a factual correction. Citation normalization and missing headings are separate structural issues; neither is evidence that an existing symbol is absent. No sampled symbol was missing after resolving the abbreviated source root. Future reviews must still test behavior claims against implementation.

## Source-symbol evidence

Each item below was checked against source. Selectors use full repository-relative paths. A class-method selector identifies both the containing class and method. At least five definitions were checked per contract; auth and math-animator include all three named local symbols plus two real dependencies because their named local surfaces are smaller.

### backend/domain-book.md

- `[deeptutor/book/engine.py:BookEngine]`.
- `[deeptutor/book/engine.py:get_book_engine]`.
- `[deeptutor/book/storage.py:BookStorage]`.
- `[deeptutor/book/compiler.py:BookCompiler]`.
- `[deeptutor/book/blocks/base.py:BlockGenerator.generate]`.

### backend/domain-co_writer.md

- `[deeptutor/co_writer/edit_agent.py:EditAgent]`.
- `[deeptutor/co_writer/storage.py:CoWriterDocument]`.
- `[deeptutor/co_writer/storage.py:CoWriterStorage]`.
- `[deeptutor/co_writer/storage.py:get_co_writer_storage]`.
- `[deeptutor/co_writer/docx_converter.py:docx_to_markdown]`.

### backend/services/cli_apps.md

- `[deeptutor/services/cli_apps/models.py:InstallPlan]`.
- `[deeptutor/services/cli_apps/models.py:CliAppEntry]`.
- `[deeptutor/services/cli_apps/models.py:plan_install]`.
- `[deeptutor/services/cli_apps/catalog.py:load_catalog]`.
- `[deeptutor/services/cli_apps/provider.py:authorized_apps]`.

### backend/services/memory.md

- `[deeptutor/services/memory/store.py:MemoryStore]`.
- `[deeptutor/services/memory/store.py:get_memory_store]`.
- `[deeptutor/services/memory/document.py:Entry]`.
- `[deeptutor/services/memory/document.py:Document]`.
- `[deeptutor/services/memory/trace.py:TraceEvent]`.

### backend/services/model_selection.md

- `[deeptutor/services/model_selection/llm.py:LLMSelection]`.
- `[deeptutor/services/model_selection/llm.py:list_llm_options]`.
- `[deeptutor/services/model_selection/runtime.py:activate_llm_selection]`.
- `[deeptutor/services/model_selection/runtime.py:reset_llm_selection]`.
- `[deeptutor/services/model_selection/tasks.py:TaskKind]`.

### backend/services/research.md

- `[deeptutor/services/research/primitives.py:ResearchError]`.
- `[deeptutor/services/research/primitives.py:arxiv_id]`.
- `[deeptutor/services/research/primitives.py:repository]`.
- `[deeptutor/services/research/primitives.py:source_path]`.
- `[deeptutor/services/research/primitives.py:ResearchClient]`.

### backend/services/sandbox.md

- `[deeptutor/services/sandbox/config.py:SandboxSettings]`.
- `[deeptutor/services/sandbox/config.py:build_backend]`.
- `[deeptutor/services/sandbox/spec.py:ExecRequest]`.
- `[deeptutor/services/sandbox/spec.py:ExecResult]`.
- `[deeptutor/services/sandbox/service.py:SandboxService]`.

### backend/services/search.md

- `[deeptutor/services/search/__init__.py:web_search]`.
- `[deeptutor/services/search/__init__.py:get_current_config]`.
- `[deeptutor/services/search/base.py:BaseSearchProvider]`.
- `[deeptutor/services/search/types.py:Citation]`.
- `[deeptutor/services/search/types.py:WebSearchResponse]`.

### web/components-access.md

- `[web/components/access/CapabilityAccessContext.tsx:CapabilityAccessProvider]`.
- `[web/components/access/CapabilityAccessContext.tsx:useCapabilityAccess]`.
- `[web/components/access/RequireCapability.tsx:LockedFeatureNotice]`.
- `[web/components/access/RequireCapability.tsx:RequireCapability]`.
- `[web/components/access/CapabilityGate.tsx:CapabilityGate]`.

### web/components-activity.md

- `[web/components/activity/ActivityHeader.tsx:ActivityHeader]`.
- `[web/components/activity/ActivityOrb.tsx:ActivityOrb]`.
- `[web/components/activity/ActivityRow.tsx:ActivityRow]`.
- `[web/components/activity/ActivityStack.tsx:ActivityStack]`.
- `[web/components/activity/ActivityFold.tsx:ActivityFold]`.

### web/components-agents.md

- `[web/components/agents/AgentsHub.tsx:AgentsHub]`.
- `[web/components/agents/ConnectedAgents.tsx:ConnectedAgents]`.
- `[web/components/agents/ConnectedAgents.tsx:ConnectModal]`.
- `[web/components/agents/ConnectedAgents.tsx:backendLabel]`.
- `[web/components/agents/agent-icons.tsx:agentGlyph]`.

### web/components-auth.md

- `[web/components/auth/ProfileLink.tsx:ProfileLink]`.
- `[web/components/auth/AdminLink.tsx:AdminLink]`.
- `[web/components/auth/LogoutButton.tsx:LogoutButton]`.
- `[web/lib/auth.ts:fetchAuthStatus]`.
- `[web/hooks/useAuthStatus.ts:useAuthStatus]`.

### web/components-cli-apps.md

- `[web/components/cli-apps/CliAppsSection.tsx:CliAppsSection]`.
- `[web/components/cli-apps/CliAppsSection.tsx:Installed]`.
- `[web/components/cli-apps/CliAppsSection.tsx:Store]`.
- `[web/components/cli-apps/CliAppsSection.tsx:EntryCard]`.
- `[web/components/cli-apps/CliAppsSection.tsx:EntryDetail]`.

### web/components-layout.md

- `[web/components/layout/AppShell.tsx:AppShell]`.
- `[web/components/layout/AppShell.tsx:useSidebarDrawer]`.
- `[web/components/layout/FeaturePage.tsx:PageContainer]`.
- `[web/components/layout/FeaturePage.tsx:FeaturePage]`.
- `[web/components/layout/FeaturePage.tsx:PageHeader]`.

### web/components-math-animator.md

- `[web/components/math-animator/MathAnimatorViewer.tsx:MathAnimatorViewer]`.
- `[web/components/math-animator/MathAnimatorViewer.tsx:resolveAssetUrl]`.
- `[web/components/math-animator/MathAnimatorViewer.tsx:Header]`.
- `[web/lib/math-animator-types.ts:MathAnimatorResult]`.
- `[web/lib/math-animator-types.ts:extractMathAnimatorResult]`.

### web/components-mcp.md

- `[web/components/mcp/surface.ts:ADMIN_MCP_SURFACE]`.
- `[web/components/mcp/surface.ts:SPACE_MCP_SURFACE]`.
- `[web/components/mcp/surface.ts:surfaceAllows]`.
- `[web/components/mcp/surface.ts:deleteMcpSurfaceServer]`.
- `[web/components/mcp/surface.ts:loadMcpSurface]`.

### web/components-memory.md

- `[web/components/memory/MemoryHub.tsx:MemoryHub]`.
- `[web/components/memory/MemoryArchivedBanner.tsx:MemoryArchivedBanner]`.
- `[web/components/memory/MemoryL1Workbench.tsx:MemoryL1Workbench]`.
- `[web/components/memory/MemorySection.tsx:L1View]`.
- `[web/components/memory/MemoryWorkbench.tsx:MemoryWorkbench]`.

## Boundary findings for later contracts

- The SDK is a package: `[deeptutor/app/facade.py:DeepTutorApp]` and `[deeptutor/app/service.py:TurnApplicationService]`. The handoff/AGENTS reference to `deeptutor/app.py` is stale. `[deeptutor/app/engine.py:TurnEngine]` re-exports `[deeptutor/runtime/turn_engine.py:TurnEngine]`.
- Durable turn composition lives under session/turns; `[deeptutor/services/session/turn_runtime.py:TurnRuntimeManager]` is a facade over focused services, including `[deeptutor/services/session/turns/executor.py:TurnExecutor]` and `[deeptutor/services/session/turns/lifecycle.py:TurnLifecycle]`.
- Effective HTTP auth requires mount and handler analysis. `[deeptutor/api/main.py:_auth]` uses `[deeptutor/api/routers/auth.py:require_learning_surface]`; auth-router handlers such as `[deeptutor/api/routers/auth.py:get_users]` have their own admin guards. `[deeptutor/api/routers/settings.py:get_ui_settings]` belongs to a separately mounted public router.
- Plugin routes include dynamic `add_api_route` registrations for GET/POST/PUT/PATCH/DELETE, all dispatched by `[deeptutor/api/routers/plugins.py:dispatch_plugin_route]` with `[deeptutor/api/routers/plugins.py:_authenticate_plugin_route]`. Decorator-only extraction would miss them.
- WebSocket authentication and cleanup are inside `[deeptutor/api/routers/auth.py:ws_require_auth]` and `[deeptutor/api/routers/unified_ws.py:unified_websocket]`. OpenAPI alone cannot establish WebSocket coverage.
- Startup/shutdown ordering comes from `[deeptutor/api/main.py:lifespan]`; readiness also uses coordinator health in `[deeptutor/api/main.py:health_ready]`. Preserve fail-fast versus logged/continued branches during later analysis.
- Importing the API main module can initialize runtime state. `[deeptutor/api/contracts/export.py:render_contracts]` imports main, so a Python exporter check is not a preparation-only metadata operation. No exporter was invoked.
- `[deeptutor_cli/main.py:app]` mounts 13 named group paths over 12 Typer group objects; `skill` and `skills` are aliases. `[deeptutor_cli/chat.py:register]` installs callback behavior, so command-decorator-only enumeration would be incomplete.
- Canonical wire models are `[deeptutor/api/contracts/turn_protocol.py:ClientCommand]`, `[deeptutor/api/contracts/turn_protocol.py:StreamEvent]`, and `[deeptutor/api/contracts/turn_protocol.py:PROTOCOL_VERSION]`. Browser transport lives in `[web/features/chat/transport/TurnRuntimeClient.ts:TurnRuntimeClient]` and `[web/features/chat/transport/UnifiedTurnClient.ts:UnifiedTurnClient]`, not a features/turns package.
- `[deeptutor/runtime/coordination/journal.py:TurnEventJournal.publish]` publishes before buffering durable writes; `[deeptutor/runtime/coordination/journal.py:TurnEventJournal.flush_terminal]` enforces durable persistence before terminal transition. A claim that every live frame is synchronously persisted would be wrong.
- `[web/hooks/useDevice.ts:DEVICE_BREAKPOINTS]`, `[web/components/layout/AppShell.tsx:AppShell]`, and the Playwright `multi-worker-turns-mobile` / `epub-reader-webkit` projects supply positive responsive/mobile-browser evidence. A repository-wide absence claim about native mobile is not established by this bounded scout and remains a later search task.

## Verification

- All 17 original contracts were fully read by the audit scout and all five base headings and final Verification sections checked. The parent separately enumerated headings/tails for all 17.
- Five source definitions per contract are listed above, with local/dependency distinctions for smaller packages. Additional symbols were sampled by the scout. These checks establish symbol presence only.
- Every explicit backend test path named in the original contracts exists, including book/co-writer and the six service test targets. Original frontend npm script names exist in web/package.json. Target existence is not evidence of test results or asserted behavioral coverage.
- No application imports, tests, builds, CLI execution, dependency installation, drift-report execution, or Git staging/commits were performed. No runtime user/credential contents were inspected.

