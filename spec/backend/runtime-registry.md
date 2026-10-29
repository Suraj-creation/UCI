# Tool and capability registries

## Overview

The tool registry stores lazy builtin descriptors, plugin tools and aliases; the turn registry is a facade over CapabilityCatalog. ScopedToolRegistry overlays private tools without global mutation; DeferredToolLoader progressively reveals approved schemas.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/runtime/registry/__init__.py](../../deeptutor/runtime/registry/__init__.py) | Runtime registries for capabilities and tools, exported lazily. |
| [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py) | Compatibility view of turn capabilities backed by CapabilityCatalog. |
| [deeptutor/runtime/registry/deferred_tools.py](../../deeptutor/runtime/registry/deferred_tools.py) | Deferred tool loading (progressive disclosure for tool schemas). |
| [deeptutor/runtime/registry/scoped_registry.py](../../deeptutor/runtime/registry/scoped_registry.py) | A per-turn view over the process tool registry. |
| [deeptutor/runtime/registry/tool_registry.py](../../deeptutor/runtime/registry/tool_registry.py) | Tool Registry |

## Interface

- `class CapabilityRegistry()` [deeptutor/runtime/registry/capability_registry.py:CapabilityRegistry] — Legacy turn-only registry facade; every ``get`` creates an instance.
- `register(self, capability: TurnCapability | type[TurnCapability] | Any, *, config_model: type[BaseModel] | None=None) -> None` [deeptutor/runtime/registry/capability_registry.py:CapabilityRegistry.register].
- `load_builtins(self) -> None` [deeptutor/runtime/registry/capability_registry.py:CapabilityRegistry.load_builtins].
- `load_plugins(self) -> None` [deeptutor/runtime/registry/capability_registry.py:CapabilityRegistry.load_plugins] — Load the canonical extension group, then the one-version legacy group.
- `get(self, name: str) -> TurnCapability | None` [deeptutor/runtime/registry/capability_registry.py:CapabilityRegistry.get].
- `get_capability_registry() -> CapabilityRegistry` [deeptutor/runtime/registry/capability_registry.py:get_capability_registry].
- `render_deferred_tools_manifest(tools: list[BaseTool], *, language: str='en') -> str` [deeptutor/runtime/registry/deferred_tools.py:render_deferred_tools_manifest] — System-prompt block listing deferred tools, grouped by provider.
- `class DeferredToolLoader()` [deeptutor/runtime/registry/deferred_tools.py:DeferredToolLoader] — Per-turn handle that loads deferred tool schemas into the live list. Created by the chat pipeline once per turn and injected into ``load_tools`` calls server-side (the LLM never sees the handle).
- `load(self, names: list[str]) -> dict[str, list[str]]` [deeptutor/runtime/registry/deferred_tools.py:DeferredToolLoader.load] — Load the given deferred tools; returns name lists by outcome.
- `class ScopedToolRegistry()` [deeptutor/runtime/registry/scoped_registry.py:ScopedToolRegistry] — Read-through view: *overlay* first, then the shared process registry. Satisfies :class:`~deeptutor.core.tool_protocol.ToolLookup`. Intentionally has no ``register`` / ``unregister``: tool lifetime stays owned by the process registry and by whoever built the overlay.
- `get(self, name: str) -> BaseTool | None` [deeptutor/runtime/registry/scoped_registry.py:ScopedToolRegistry.get].
- `async execute(self, name: str, /, **kwargs: Any) -> Any` [deeptutor/runtime/registry/scoped_registry.py:ScopedToolRegistry.execute] — Execute *name*, refusing provider tools outside the allowlist. ``name`` is positional-only to match the process registry: a tool's own schema may declare a ``name`` parameter.
- `class ToolRegistry()` [deeptutor/runtime/registry/tool_registry.py:ToolRegistry] — Singleton-ish registry of all available tools. Usage:: registry = ToolRegistry() registry.load_builtins() rag = registry.get("rag") result = await rag.execute(query="hello")
- `register(self, tool: BaseTool) -> None` [deeptutor/runtime/registry/tool_registry.py:ToolRegistry.register].
- `load_builtins(self) -> None` [deeptutor/runtime/registry/tool_registry.py:ToolRegistry.load_builtins] — Register import-cheap descriptors for all built-in tools.
- `load_plugins(self) -> None` [deeptutor/runtime/registry/tool_registry.py:ToolRegistry.load_plugins].
- `get(self, name: str) -> BaseTool | None` [deeptutor/runtime/registry/tool_registry.py:ToolRegistry.get].
- `async execute(self, name: str, /, **kwargs: Any)` [deeptutor/runtime/registry/tool_registry.py:ToolRegistry.execute] — Resolve aliases, execute the tool, and return its ToolResult. ``name`` (the tool to run) is positional-only so it never collides with a tool argument that happens to also be called ``name`` — e.g. ``read_skill(name=...)`` or an MCP tool whose schema declares a ``name`` parameter. All callers alre...
- `get_tool_registry() -> ToolRegistry` [deeptutor/runtime/registry/tool_registry.py:get_tool_registry] — Return the global ToolRegistry (creating & loading builtins on first call).

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/runtime/registry/deferred_tools.py](../../deeptutor/runtime/registry/deferred_tools.py).
- `deeptutor.i18n.metadata_i18n`: `deeptutor.i18n.metadata_i18n`. Import evidence: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).
- `deeptutor.plugins.entry_points`: `deeptutor.plugins.entry_points`. Import evidence: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).
- `deeptutor.plugins.registry`: `deeptutor.plugins.registry`. Import evidence: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).
- `deeptutor.plugins.runtime`: `deeptutor.plugins.runtime`. Import evidence: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).
- `deeptutor.runtime.bootstrap`: `deeptutor.runtime.bootstrap.builtin_capabilities`. Import evidence: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).
- `deeptutor.runtime.capability_catalog`: `deeptutor.runtime.capability_catalog`. Import evidence: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).
- `deeptutor.runtime.providers`: `deeptutor.runtime.providers.text`, `deeptutor.runtime.providers.allowlist`. Import evidence: [deeptutor/runtime/registry/deferred_tools.py](../../deeptutor/runtime/registry/deferred_tools.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).
- `deeptutor.services.mcp`: `deeptutor.services.mcp.session_state`. Import evidence: [deeptutor/runtime/registry/deferred_tools.py](../../deeptutor/runtime/registry/deferred_tools.py).
- `deeptutor.tools.builtin_specs`: `deeptutor.tools.builtin_specs`. Import evidence: [deeptutor/runtime/registry/tool_registry.py](../../deeptutor/runtime/registry/tool_registry.py).
- `deeptutor.tools.prompting`: `deeptutor.tools.prompting`. Import evidence: [deeptutor/runtime/registry/scoped_registry.py](../../deeptutor/runtime/registry/scoped_registry.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py), [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py), [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py), [deeptutor/app/container.py](../../deeptutor/app/container.py), [deeptutor/capabilities/course_study/mode.py](../../deeptutor/capabilities/course_study/mode.py), [deeptutor/capabilities/explore_context/explorer.py](../../deeptutor/capabilities/explore_context/explorer.py), [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py), [deeptutor/co_writer/edit_agent.py](../../deeptutor/co_writer/edit_agent.py), [deeptutor/runtime/agentic/tool_dispatch.py](../../deeptutor/runtime/agentic/tool_dispatch.py), [deeptutor/runtime/orchestrator.py](../../deeptutor/runtime/orchestrator.py), [deeptutor/runtime/providers/view.py](../../deeptutor/runtime/providers/view.py).

## Invariants

- BuiltinToolSpec validates both BaseTool subclass identity and the tool’s declared name on creation. Turn registry lookup invokes the registered factory; built-in class factories construct instances, while arbitrary extension factories have no enforced identity-freshness guarantee. [deeptutor/runtime/registry/capability_registry.py:CapabilityRegistry.get]
- Overlay lookup precedes base lookup. Provider execution is allowlist-gated by `[deeptutor/runtime/registry/scoped_registry.py:ScopedToolRegistry.execute]`, and default listing/schema enumeration uses the filtered `_visible_tools` view. Explicit-name `get_enabled`, `get_definitions(names)`, `build_openai_schemas(names)` and prompt-hint helpers resolve/deduplicate through `get` without applying that visibility filter; schema disclosure is therefore different from dispatch authorization. Loaded or explicitly requested names never constitute a new execution grant. `[deeptutor/runtime/registry/scoped_registry.py:ScopedToolRegistry.get_enabled]`, `[deeptutor/runtime/registry/scoped_registry.py:ScopedToolRegistry.get_definitions]`.
- Canonical extensions use `deeptutor.extensions`; legacy groups remain a deprecation compatibility path. All built-in names and aliases are enumerated in [tools builtin](tools-builtin.md).

## Side Effects

- Caches instantiated process tools and descriptors, discovers/imports extension packages, renders schemas and mutates per-turn disclosure state. Plugin loading is code execution under the applicable plugin policy.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/runtime/registry`. These commands are documented, not executed here.
