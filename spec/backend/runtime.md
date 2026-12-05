# Runtime host and turn execution

## Overview

Runtime owns the shared TurnEngine, ChatOrchestrator, StreamBus, request schemas and capability catalog; the loose modules also own launcher/process/update/isolated-worker and memory lifecycle facilities. The orchestrator receives an assembled UnifiedContext after durable application admission.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/runtime/__init__.py](../../deeptutor/runtime/__init__.py) | Runtime orchestration and registry helpers. |
| [deeptutor/runtime/background_leader.py](../../deeptutor/runtime/background_leader.py) | Lease-controlled singleton ownership of process-level background services. |
| [deeptutor/runtime/banner.py](../../deeptutor/runtime/banner.py) | Branded banner + localized labels for ``deeptutor start`` / ``deeptutor init``. |
| [deeptutor/runtime/cache_reset.py](../../deeptutor/runtime/cache_reset.py) | Shared cache reset after selecting a runtime home. |
| [deeptutor/runtime/capability_catalog.py](../../deeptutor/runtime/capability_catalog.py) | Canonical catalog for turn capabilities and chat-loop extensions. |
| [deeptutor/runtime/capability_routing.py](../../deeptutor/runtime/capability_routing.py) | Pre-execution capability routing for explicit turn requests. |
| [deeptutor/runtime/home.py](../../deeptutor/runtime/home.py) | Runtime home resolution for installed and source AVEN runs. |
| [deeptutor/runtime/isolated_worker.py](../../deeptutor/runtime/isolated_worker.py) | Run memory-heavy, importable functions in short-lived subprocesses. |
| [deeptutor/runtime/launcher.py](../../deeptutor/runtime/launcher.py) | Local Web launcher for the installed AVEN app. |
| [deeptutor/runtime/memory_probe.py](../../deeptutor/runtime/memory_probe.py) | Resident-memory snapshot of the running AVEN process tree. |
| [deeptutor/runtime/memory_reclaim.py](../../deeptutor/runtime/memory_reclaim.py) | Best-effort memory reclamation after infrequent, allocation-heavy jobs. |
| [deeptutor/runtime/mode.py](../../deeptutor/runtime/mode.py) | Run Mode |
| [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py) | Chat Orchestrator |
| [deeptutor/runtime/process.py](../../deeptutor/runtime/process.py) | Cross-platform process liveness checks with no process-side effects. |
| [deeptutor/runtime/request_contracts.py](../../deeptutor/runtime/request_contracts.py) | Public request contracts and config validators for built-in capabilities. |
| [deeptutor/runtime/stream_bus.py](../../deeptutor/runtime/stream_bus.py) | Stream Bus |
| [deeptutor/runtime/turn_engine.py](../../deeptutor/runtime/turn_engine.py) | Shared lower-level execution engine used by every application adapter. |
| [deeptutor/runtime/update_worker.py](../../deeptutor/runtime/update_worker.py) | Detached executor for a launcher-managed AVEN update. |
| [deeptutor/runtime/worker_process.py](../../deeptutor/runtime/worker_process.py) | Private ``python -m`` entry point for isolated worker calls. |
| [deeptutor/runtime/worker_tasks.py](../../deeptutor/runtime/worker_tasks.py) | Fixed, importable tasks executed through :mod:`isolated_worker`. |

## Interface

- `class BackgroundLeaderSupervisor()` [deeptutor/runtime/background_leader.py:BackgroundLeaderSupervisor].
- `async start(self) -> None` [deeptutor/runtime/background_leader.py:BackgroundLeaderSupervisor.start].
- `resolve_language(default: str='en') -> str` [deeptutor/runtime/banner.py:resolve_language] — Read the saved UI language, falling back to ``default``. Safe to call before the runtime is fully initialized; any failure silently falls back to the default.
- `labels_for(language: str | None) -> dict[str, str]` [deeptutor/runtime/banner.py:labels_for].
- `render_banner(language: str | None, *, mode_key: str | None=None) -> Panel` [deeptutor/runtime/banner.py:render_banner] — Build the branded banner panel. Parameters ---------- language: Language code (``"en"``/``"zh"``). Unknown values fall back to English. mode_key: Optional key into ``LABELS[lang]`` to display under the tagline (e.g. ``"start.mode"``, ``"init.mode"``).
- `print_banner(console: Console | None=None, *, language: str | None=None, mode_key: str | None=None) -> None` [deeptutor/runtime/banner.py:print_banner] — Print the branded banner to ``console`` (creates one if omitted).
- `reset_runtime_singletons() -> None` [deeptutor/runtime/cache_reset.py:reset_runtime_singletons] — Refresh home-dependent caches, reporting failures without skipping peers.
- `class EmptyConfig(BaseModel)` [deeptutor/runtime/capability_catalog.py:EmptyConfig] — Explicit no-options schema; unknown fields are rejected.
- `class CapabilityCatalogEntry()` [deeptutor/runtime/capability_catalog.py:CapabilityCatalogEntry].
- `create(self) -> object` [deeptutor/runtime/capability_catalog.py:CapabilityCatalogEntry.create].
- `class CapabilityCatalog()` [deeptutor/runtime/capability_catalog.py:CapabilityCatalog] — Factory-only registry shared by both capability execution levels.
- `register(self, *, name: str, kind: CapabilityKind, manifest: Any, factory: CapabilityFactory, config_model: type[BaseModel]=EmptyConfig, replace: bool=False) -> CapabilityCatalogEntry` [deeptutor/runtime/capability_catalog.py:CapabilityCatalog.register].
- `get(self, kind: CapabilityKind, name: str) -> CapabilityCatalogEntry | None` [deeptutor/runtime/capability_catalog.py:CapabilityCatalog.get].
- `create(self, kind: CapabilityKind, name: str) -> object | None` [deeptutor/runtime/capability_catalog.py:CapabilityCatalog.create].
- `get_capability_catalog() -> CapabilityCatalog` [deeptutor/runtime/capability_catalog.py:get_capability_catalog].
- `set_capability_catalog(catalog: CapabilityCatalog | None) -> None` [deeptutor/runtime/capability_catalog.py:set_capability_catalog].
- `class CapabilityRoute()` [deeptutor/runtime/capability_routing.py:CapabilityRoute].
- `route_explicit_quiz_request(content: Any, requested_capability: Any, *, enabled: bool, workspace_mode: Any='') -> CapabilityRoute | None` [deeptutor/runtime/capability_routing.py:route_explicit_quiz_request] — Return a rule-based route before turn creation, or None to keep chat. The requested capability is retained even when routing does not occur so observability can distinguish an explicit chat selection from a missing one. A conversation held inside a workspace is never routed. A workspace is a stan...
- `validate_runtime_home(home: str | Path) -> None` [deeptutor/runtime/home.py:validate_runtime_home] — Reject runtime homes that point inside this checkout's data tree.
- `get_runtime_home(home: str | Path | None=None) -> Path` [deeptutor/runtime/home.py:get_runtime_home] — Return the directory that owns runtime data for this process. Priority: 1. Explicit *home* argument. 2. ``DEEPTUTOR_HOME`` environment variable. 3. Current working directory. The returned path is the workspace root; runtime data lives below ``<home>/data``.
- `get_runtime_data_root(home: str | Path | None=None) -> Path` [deeptutor/runtime/home.py:get_runtime_data_root] — Return ``<runtime-home>/data``.
- `class IsolatedWorkerError(RuntimeError)` [deeptutor/runtime/isolated_worker.py:IsolatedWorkerError] — A callable failed inside an isolated worker process.
- `class IsolatedWorkerTimeout(TimeoutError)` [deeptutor/runtime/isolated_worker.py:IsolatedWorkerTimeout] — An isolated call exceeded its wall-clock deadline.
- `class IsolatedWorkerCrashed(IsolatedWorkerError)` [deeptutor/runtime/isolated_worker.py:IsolatedWorkerCrashed] — The child exited without returning a protocol envelope.
- `run_in_isolated_process_sync(callable_path: str, *args: Any, timeout: float=DEFAULT_ISOLATED_TIMEOUT_SECONDS, kwargs: dict[str, Any] | None=None) -> Any` [deeptutor/runtime/isolated_worker.py:run_in_isolated_process_sync] — Run an importable synchronous callable and block until it exits.
- `async run_in_isolated_process(callable_path: str, *args: Any, timeout: float=DEFAULT_ISOLATED_TIMEOUT_SECONDS, kwargs: dict[str, Any] | None=None) -> Any` [deeptutor/runtime/isolated_worker.py:run_in_isolated_process] — Run a synchronous callable without blocking the caller's event loop. Cancelling the coroutine terminates and joins the child before cancellation is re-raised, so a disconnected request cannot leave an orphan parser.
- `class ManagedProcess()` [deeptutor/runtime/launcher.py:ManagedProcess]. `KILL_SIGNAL` is `signal.SIGKILL`, or on Windows (no SIGKILL) a stand-in enum member named `SIGKILL` (value 9), so the force-kill round stays distinct from SIGTERM and is named in logs.
- `class FrontendRuntime()` [deeptutor/runtime/launcher.py:FrontendRuntime].
- `class ExistingFrontendRuntime()` [deeptutor/runtime/launcher.py:ExistingFrontendRuntime].
- `class DetachedLauncherPaths()` [deeptutor/runtime/launcher.py:DetachedLauncherPaths].
- `stop(home: str | Path | None=None, *, timeout: float=15) -> bool` [deeptutor/runtime/launcher.py:stop] — Request a graceful stop from a detached AVEN launcher.
- `start(home: str | Path | None=None, *, dev: bool=False, detach: bool=False, open_browser: bool=True) -> None` [deeptutor/runtime/launcher.py:start]. With `DEEPTUTOR_TURN_E2E_FIXTURE=1` it refuses to spawn the backend, because it binds `0.0.0.0` ([testing](testing.md)).
- `class ProcessMemory()` [deeptutor/runtime/memory_probe.py:ProcessMemory] — One process in the AVEN tree.
- `class MemorySnapshot()` [deeptutor/runtime/memory_probe.py:MemorySnapshot] — What the app costs right now, and what it is allowed to cost.
- `capture() -> MemorySnapshot` [deeptutor/runtime/memory_probe.py:capture] — Snapshot the tree's resident memory and the ceiling it runs against.
- `release_unused_memory() -> tuple[int, bool]` [deeptutor/runtime/memory_reclaim.py:release_unused_memory] — Collect cycles and ask glibc to return free heap pages on Linux. Python normally keeps freed arenas for reuse, which is fast but makes RSS look permanently pinned after document parsing or index construction. ``malloc_trim`` is glibc-specific, so every other platform simply gets the portable cycl...
- `schedule_memory_reclaim() -> asyncio.Task[tuple[int, bool]] | None` [deeptutor/runtime/memory_reclaim.py:schedule_memory_reclaim] — Coalesce reclamation after the current coroutine releases its locals.
- `class RunMode(str, Enum)` [deeptutor/runtime/mode.py:RunMode].
- `get_mode() -> RunMode` [deeptutor/runtime/mode.py:get_mode].
- `set_mode(mode: RunMode) -> None` [deeptutor/runtime/mode.py:set_mode] — Explicitly set the run mode (call early in entry points).
- `is_cli() -> bool` [deeptutor/runtime/mode.py:is_cli].
- `is_server() -> bool` [deeptutor/runtime/mode.py:is_server].
- `completion_event_fields(context: UnifiedContext, cap_name: str) -> tuple[str, dict[str, Any]]` [deeptutor/runtime/orchestrator.py:completion_event_fields] — Build CAPABILITY_COMPLETE ``agent_output`` + metadata. Capabilities publish through ``context.capability_output``. The two legacy metadata keys remain readable for one major version. ``capability``, ``session_id`` and ``turn_id`` always win so consumers can rely on those keys. Only that explicit ...
- `class ChatOrchestrator()` [deeptutor/runtime/orchestrator.py:ChatOrchestrator] — Routes a ``UnifiedContext`` to the correct capability, manages the ``StreamBus`` lifecycle, and publishes completion events.
- `is_process_alive(pid: int | None) -> bool` [deeptutor/runtime/process.py:is_process_alive] — Return whether ``pid`` is alive without signalling or terminating it.
- `class ChatRequestConfig(EmptyConfig)` [deeptutor/runtime/request_contracts.py:ChatRequestConfig].
- `class AskQuestionsRequestConfig(EmptyConfig)` [deeptutor/runtime/request_contracts.py:AskQuestionsRequestConfig].
- `class DeepSolveRequestConfig(EmptyConfig)` [deeptutor/runtime/request_contracts.py:DeepSolveRequestConfig].
- `class MasteryPathRequestConfig(EmptyConfig)` [deeptutor/runtime/request_contracts.py:MasteryPathRequestConfig].
- `class ImmersiveReadingRequestConfig(EmptyConfig)` [deeptutor/runtime/request_contracts.py:ImmersiveReadingRequestConfig].
- `class CourseStudyRequestConfig(EmptyConfig)` [deeptutor/runtime/request_contracts.py:CourseStudyRequestConfig].
- `class DeepQuestionRequestConfig(BaseModel)` [deeptutor/runtime/request_contracts.py:DeepQuestionRequestConfig].
- `class VisualizeRequestConfig(BaseModel)` [deeptutor/runtime/request_contracts.py:VisualizeRequestConfig].
- `validate_chat_request_config(raw_config: dict[str, Any] | None) -> ChatRequestConfig` [deeptutor/runtime/request_contracts.py:validate_chat_request_config].
- `validate_deep_solve_request_config(raw_config: dict[str, Any] | None) -> DeepSolveRequestConfig` [deeptutor/runtime/request_contracts.py:validate_deep_solve_request_config].
- `validate_deep_question_request_config(raw_config: dict[str, Any] | None) -> DeepQuestionRequestConfig` [deeptutor/runtime/request_contracts.py:validate_deep_question_request_config].
- `validate_visualize_request_config(raw_config: dict[str, Any] | None) -> VisualizeRequestConfig` [deeptutor/runtime/request_contracts.py:validate_visualize_request_config].
- `build_request_schema(model_type: type[BaseModel]) -> dict[str, Any]` [deeptutor/runtime/request_contracts.py:build_request_schema].
- `validate_capability_config(capability: str, raw_config: dict[str, Any] | None) -> dict[str, Any]` [deeptutor/runtime/request_contracts.py:validate_capability_config].
- `get_capability_request_schema(capability: str) -> dict[str, Any]` [deeptutor/runtime/request_contracts.py:get_capability_request_schema].
- `class StreamBus()` [deeptutor/runtime/stream_bus.py:StreamBus] — Fan-out async event bus for a single chat turn.
- `async subscribe(self, *, after_seq: int=0) -> AsyncIterator[StreamEvent]` [deeptutor/runtime/stream_bus.py:StreamBus.subscribe] — Yield events until the bus is closed.
- `async stage(self, name: str, source: str='', metadata: dict[str, Any] | None=None)` [deeptutor/runtime/stream_bus.py:StreamBus.stage] — Context manager that emits STAGE_START / STAGE_END around a block.
- `async result(self, data: dict[str, Any], source: str='', metadata: dict[str, Any] | None=None) -> None` [deeptutor/runtime/stream_bus.py:StreamBus.result].
- `register_bus(turn_id: str, bus: StreamBus) -> None` [deeptutor/runtime/stream_bus.py:register_bus] — Register a bus so ``user_input`` WS messages can find it.
- `unregister_bus(turn_id: str) -> None` [deeptutor/runtime/stream_bus.py:unregister_bus] — Remove a bus from the registry.
- `get_bus(turn_id: str) -> StreamBus | None` [deeptutor/runtime/stream_bus.py:get_bus] — Look up the active bus for *turn_id*.
- `class TurnEngine()` [deeptutor/runtime/turn_engine.py:TurnEngine] — Execute an assembled context through the canonical orchestrator.
- `async execute(self, context: UnifiedContext) -> AsyncIterator[StreamEvent]` [deeptutor/runtime/turn_engine.py:TurnEngine.execute].
- `get_turn_engine() -> TurnEngine` [deeptutor/runtime/turn_engine.py:get_turn_engine].
- `build_update_command(target_version: str) -> list[str]` [deeptutor/runtime/update_worker.py:build_update_command] — Return the only package mutation the worker is allowed to execute.
- `build_restart_command(job: UpdateJob) -> tuple[list[str], Path]` [deeptutor/runtime/update_worker.py:build_restart_command].
- `wait_for_process_exit(pid: int, *, timeout: float=60.0) -> None` [deeptutor/runtime/update_worker.py:wait_for_process_exit].
- `run_update_worker(*, store_root: Path, parent_pid: int, wait_for_parent: Callable[[int], None]=wait_for_process_exit, command_runner: Callable[[list[str], Path, Path], int] | None=None, restart_launcher: Callable[[UpdateJob, Path], None] | None=None) -> int` [deeptutor/runtime/update_worker.py:run_update_worker] — Install the target, then restore the application on either outcome.
- `main() -> None` [deeptutor/runtime/update_worker.py:main].
- `main(argv: list[str] | None=None) -> int` [deeptutor/runtime/worker_process.py:main].
- `extract_document_text(source_path: str, *, filename_hint: str | None=None, max_bytes: int | None, max_chars: int | None) -> str` [deeptutor/runtime/worker_tasks.py:extract_document_text].
- `extract_document_to_markdown(source_path: str, output_path: str, *, max_bytes: int | None, max_chars: int | None) -> None` [deeptutor/runtime/worker_tasks.py:extract_document_to_markdown].
- `test_allocate_bytes(size: int) -> int` [deeptutor/runtime/worker_tasks.py:test_allocate_bytes] — Small deterministic task used by the parent-memory regression test.

### Runtime home and subprocess boundary

`[deeptutor/runtime/home.py:get_runtime_home]` resolves explicit argument, then DEEPTUTOR_HOME, then current working directory. `[deeptutor/runtime/home.py:get_runtime_data_root]` appends `data`; it does not read project-root .env. `validate_runtime_home` rejects the checkout’s data and data/user directories as home values to prevent nested data roots. Callers own invoking that validator.

`[deeptutor/runtime/isolated_worker.py:run_in_isolated_process]` wraps fixed importable worker tasks using a `python -m` subprocess and private temporary envelopes, with timeout/cancellation cleanup. It waits for the subprocess off the event loop and supports the Windows selector loop used for Uvicorn reload and multiple workers. `[deeptutor/runtime/worker_process.py:main]` is the private process entry point. The launcher’s start/stop/update process behavior is separate from durable turn ownership.

### Adapter admission scope

The interactive product CLI/WebSocket/SDK paths use the application service before this engine. Sharing TurnEngine does not imply that every caller uses that durable admission: [deeptutor/services/partners/runtime.py:PartnerRunner._execute_turn] calls it directly and persists separate partner JSONL history. IM/background flows must retain their own lifecycle contracts; do not apply product-turn leases/journal guarantees merely because both reach ChatOrchestrator.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.__version__`: `deeptutor.__version__`. Import evidence: [deeptutor/runtime/banner.py](../../deeptutor/runtime/banner.py).
- `deeptutor.agents.math_animator`: `deeptutor.agents.math_animator.request_config`. Import evidence: [deeptutor/runtime/request_contracts.py](../../deeptutor/runtime/request_contracts.py).
- `deeptutor.agents.research`: `deeptutor.agents.research.request_config`. Import evidence: [deeptutor/runtime/request_contracts.py](../../deeptutor/runtime/request_contracts.py).
- `deeptutor.capabilities.audio_overview`: `deeptutor.capabilities.audio_overview.request_config`. Import evidence: [deeptutor/runtime/request_contracts.py](../../deeptutor/runtime/request_contracts.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).
- `deeptutor.core.stream`: `deeptutor.core.stream`. Import evidence: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).
- `deeptutor.core.trace`: `deeptutor.core.trace`. Import evidence: [deeptutor/runtime/stream_bus.py](../../deeptutor/runtime/stream_bus.py).
- `deeptutor.events.event_bus`: `deeptutor.events.event_bus`. Import evidence: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).
- `deeptutor.multi_user`: `deeptutor.multi_user`. Import evidence: [deeptutor/runtime/cache_reset.py](../../deeptutor/runtime/cache_reset.py).
- `deeptutor.runtime.coordination`: `deeptutor.runtime.coordination`. Import evidence: [deeptutor/runtime/background_leader.py](../../deeptutor/runtime/background_leader.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.capability_registry`, `deeptutor.runtime.registry.tool_registry`. Import evidence: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).
- `deeptutor.services.app_update`: `deeptutor.services.app_update`. Import evidence: [deeptutor/runtime/launcher.py](../../deeptutor/runtime/launcher.py).
- `deeptutor.services.config`: `deeptutor.services.config.runtime_settings`, `deeptutor.services.config.model_catalog`, `deeptutor.services.config`. Import evidence: [deeptutor/runtime/cache_reset.py](../../deeptutor/runtime/cache_reset.py).
- `deeptutor.services.file_io`: `deeptutor.services.file_io`. Import evidence: [deeptutor/runtime/launcher.py](../../deeptutor/runtime/launcher.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.metrics`. Import evidence: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/runtime/cache_reset.py](../../deeptutor/runtime/cache_reset.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.lookup`, `deeptutor.services.prompt.manager`. Import evidence: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.pipelines.pageindex`. Import evidence: [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py).
- `deeptutor.services.settings`: `deeptutor.services.settings.interface_settings`. Import evidence: [deeptutor/runtime/banner.py](../../deeptutor/runtime/banner.py).
- `deeptutor.services.setup`: `deeptutor.services.setup`. Import evidence: [deeptutor/runtime/launcher.py](../../deeptutor/runtime/launcher.py).
- `deeptutor.utils.bibtex_converter`: `deeptutor.utils.bibtex_converter`. Import evidence: [deeptutor/runtime/worker_tasks.py](../../deeptutor/runtime/worker_tasks.py).
- `deeptutor.utils.document_extractor`: `deeptutor.utils.document_extractor`. Import evidence: [deeptutor/runtime/worker_tasks.py](../../deeptutor/runtime/worker_tasks.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/_shared/capability_result.py](../../deeptutor/agents/_shared/capability_result.py), [deeptutor/agents/chat/capability.py](../../deeptutor/agents/chat/capability.py), [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py), [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py), [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py), [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py), [deeptutor/agents/question/coordinator.py](../../deeptutor/agents/question/coordinator.py), [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py), [deeptutor/agents/research/capability.py](../../deeptutor/agents/research/capability.py), [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py), [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py), [deeptutor/app/container.py](../../deeptutor/app/container.py). 23 additional direct importers exist in this analyzed scope; this list is representative, not an ownership list.

## Invariants

- The default capability is `chat`. Invalid PageIndex selection and unknown capability yield terminal error plus failed DONE, rather than silently changing mode. [deeptutor/runtime/orchestrator.py:ChatOrchestrator.handle]
- Each handled turn gets its own StreamBus and task-local LLM usage. DONE includes status and usage when recorded; `bus.result_completion=False` maps to retryable `capability_incomplete`. Cancelling the consumer cancels and awaits the capability task.
- Completion publishing forwards only `capability_output` (or the explicit legacy completion subdict), with capability/session/turn identities overriding extras. It never forwards all context metadata. [deeptutor/runtime/orchestrator.py:completion_event_fields]
- CapabilityCatalog keys are `(kind, name)`, accepts factories and rejects empty/duplicate names unless replacement is explicit. Each create/get boundary invokes its registered factory; built-in class factories construct instances, but arbitrary extension factories are not checked for identity freshness. [deeptutor/runtime/capability_catalog.py:CapabilityCatalog], [deeptutor/runtime/capability_catalog.py:CapabilityCatalogEntry.create]
- Explicit quiz autorouting applies only to enabled ordinary chat requests without a workspace mode; interactive “quiz me” does not satisfy the narrow reusable-question-set patterns.

## Side Effects

- Creates/cancels per-turn tasks and buses; emits stream/completion events; launcher starts/stops backend/frontend processes and maintains launcher state. Isolated workers exchange private temporary pickle envelopes and terminate children on timeout/cancellation; callable paths are fixed in code. Update workers install a selected package version and restart the launcher. Memory helpers inspect process memory and perform best-effort reclamation.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/runtime/__init__.py deeptutor/runtime/background_leader.py deeptutor/runtime/banner.py deeptutor/runtime/cache_reset.py deeptutor/runtime/capability_catalog.py deeptutor/runtime/capability_routing.py deeptutor/runtime/home.py deeptutor/runtime/isolated_worker.py deeptutor/runtime/launcher.py deeptutor/runtime/memory_probe.py deeptutor/runtime/memory_reclaim.py deeptutor/runtime/mode.py deeptutor/runtime/orchestrator.py deeptutor/runtime/process.py deeptutor/runtime/request_contracts.py deeptutor/runtime/stream_bus.py deeptutor/runtime/turn_engine.py deeptutor/runtime/update_worker.py deeptutor/runtime/worker_process.py deeptutor/runtime/worker_tasks.py`. These commands are documented, not executed here.
