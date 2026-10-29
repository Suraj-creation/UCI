# Declarative visualization domain

## Overview

Visualizers defines a versioned envelope, core/bundled type registry, per-user installation state and safe declarative ZIP imports. submit_visualization is the commit point from chat into a validated canvas payload.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/visualizers/README.md](../../deeptutor/visualizers/README.md) | Localized prompt or instruction resource. |
| [deeptutor/visualizers/__init__.py](../../deeptutor/visualizers/__init__.py) | Pluggable visualization types used by chat and the visualize capability. |
| [deeptutor/visualizers/builtin.py](../../deeptutor/visualizers/builtin.py) | Built-in and bundled visualizer type declarations. |
| [deeptutor/visualizers/loop_capability.py](../../deeptutor/visualizers/loop_capability.py) | Chat-loop capability that turns the shared chat engine into a visualizer. |
| [deeptutor/visualizers/protocol.py](../../deeptutor/visualizers/protocol.py) | Stable contracts shared by visualizer generators, validators and canvases. |
| [deeptutor/visualizers/registry.py](../../deeptutor/visualizers/registry.py) | Registry composition for core, bundled and per-user visualizer types. |
| [deeptutor/visualizers/store.py](../../deeptutor/visualizers/store.py) | Per-user installation state and safe declarative visualizer imports. |
| [deeptutor/visualizers/tool.py](../../deeptutor/visualizers/tool.py) | Agent-loop submission tool for validated visualization envelopes. |

## Interface

- `core_visualizers() -> tuple[VisualizerPlugin, ...]` [deeptutor/visualizers/builtin.py:core_visualizers].
- `bundled_visualizers() -> tuple[VisualizerPlugin, ...]` [deeptutor/visualizers/builtin.py:bundled_visualizers].
- `class VisualizationLoopCapability()` [deeptutor/visualizers/loop_capability.py:VisualizationLoopCapability].
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/visualizers/loop_capability.py:VisualizationLoopCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/visualizers/loop_capability.py:VisualizationLoopCapability.augment_kwargs].
- `class VisualizerManifest(BaseModel)` [deeptutor/visualizers/protocol.py:VisualizerManifest] — Static, serializable description of one visualization type.
- `class RendererRef(BaseModel)` [deeptutor/visualizers/protocol.py:RendererRef].
- `class VisualizationPayload(BaseModel)` [deeptutor/visualizers/protocol.py:VisualizationPayload].
- `class VisualizationPresentation(BaseModel)` [deeptutor/visualizers/protocol.py:VisualizationPresentation].
- `class VisualizationInteraction(BaseModel)` [deeptutor/visualizers/protocol.py:VisualizationInteraction].
- `class VisualizationEnvelope(BaseModel)` [deeptutor/visualizers/protocol.py:VisualizationEnvelope] — Versioned result understood by the generic frontend canvas.
- `class VisualizerPlugin()` [deeptutor/visualizers/protocol.py:VisualizerPlugin] — Runtime wrapper around a manifest and its trusted validator.
- `manifest_public_dict(plugin: VisualizerPlugin, *, installed: bool, enabled: bool) -> dict[str, Any]` [deeptutor/visualizers/protocol.py:manifest_public_dict].
- `class VisualizerRegistry()` [deeptutor/visualizers/registry.py:VisualizerRegistry].
- `get(self, visualizer_id: str, *, require_enabled: bool=True) -> VisualizerPlugin | None` [deeptutor/visualizers/registry.py:VisualizerRegistry.get].
- `get_visualizer_registry() -> VisualizerRegistry` [deeptutor/visualizers/registry.py:get_visualizer_registry].
- `class VisualizerStoreError(ValueError)` [deeptutor/visualizers/store.py:VisualizerStoreError].
- `class VisualizerStore()` [deeptutor/visualizers/store.py:VisualizerStore] — Owns the mutable layer; registry composition remains read-only.
- `class SubmitVisualizationTool(BaseTool)` [deeptutor/visualizers/tool.py:SubmitVisualizationTool] — The only commit point from the chat loop into the canvas protocol.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/visualizers/tool.py:SubmitVisualizationTool.execute].

### Loop-extension binding

Registry name `visualization_generation`; [deeptutor/visualizers/loop_capability.py:VisualizationLoopCapability]. Activation is implemented by [deeptutor/visualizers/loop_capability.py:VisualizationLoopCapability.is_active]. Return expressions in that implementation: `bool(context.metadata.get(VISUALIZE_MODE_KEY))`.

Owned tool surface: `submit_visualization`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.visualize`: `deeptutor.agents.visualize.utils`. Import evidence: [deeptutor/visualizers/builtin.py](../../deeptutor/visualizers/builtin.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/visualizers/loop_capability.py](../../deeptutor/visualizers/loop_capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/visualizers/loop_capability.py](../../deeptutor/visualizers/loop_capability.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/visualizers/tool.py](../../deeptutor/visualizers/tool.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/visualizers/store.py](../../deeptutor/visualizers/store.py).
- `deeptutor.tools.vision`: `deeptutor.tools.vision.ggb_validator`. Import evidence: [deeptutor/visualizers/builtin.py](../../deeptutor/visualizers/builtin.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).

## Invariants

- Imported types are declarative assets rather than Python backend plugins. Payload/schema sizes and archive member/type/ratio limits are validated; remote schema references are rejected. Registry composition preserves core/bundled/user installation and enabled-state distinctions.

## Side Effects

- Reads/installs/removes per-user renderer packages and settings, validates payloads and publishes the accepted envelope through tool/turn metadata. Browser iframe execution belongs to the frontend canvas consumer.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/visualizers/README.md deeptutor/visualizers/__init__.py deeptutor/visualizers/builtin.py deeptutor/visualizers/loop_capability.py deeptutor/visualizers/protocol.py deeptutor/visualizers/registry.py deeptutor/visualizers/store.py deeptutor/visualizers/tool.py`. These commands are documented, not executed here.
