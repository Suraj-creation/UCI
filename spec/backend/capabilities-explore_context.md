# Attached-source exploration

## Overview

An additive pre_loop extension briefs attached sources before the answer loop. A dedicated explorer handles bounded source investigation; localized prompts live beside the implementation.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/explore_context/__init__.py](../../deeptutor/capabilities/explore_context/__init__.py) | Explore-context loop capability — an objective read-only pre-pass that |
| [deeptutor/capabilities/explore_context/capability.py](../../deeptutor/capabilities/explore_context/capability.py) | Explore-context loop capability. |
| [deeptutor/capabilities/explore_context/explorer.py](../../deeptutor/capabilities/explore_context/explorer.py) | Agentic context investigator. |
| [deeptutor/capabilities/explore_context/prompts/en/explore_context.yaml](../../deeptutor/capabilities/explore_context/prompts/en/explore_context.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/explore_context/prompts/zh/explore_context.yaml](../../deeptutor/capabilities/explore_context/prompts/zh/explore_context.yaml) | Localized prompt or instruction resource. |

## Interface

- `class ExploreContextCapability()` [deeptutor/capabilities/explore_context/capability.py:ExploreContextCapability] — Pre-pass capability that investigates the turn's attached context.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/explore_context/capability.py:ExploreContextCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/explore_context/capability.py:ExploreContextCapability.augment_kwargs].
- `class ContextExplorer()` [deeptutor/capabilities/explore_context/explorer.py:ContextExplorer] — Investigate the turn's attached sources and return an objective briefing.

### Loop-extension binding

Registry name `explore_context`; [deeptutor/capabilities/explore_context/capability.py:ExploreContextCapability]. Activation is implemented by [deeptutor/capabilities/explore_context/capability.py:ExploreContextCapability.is_active]. Return expressions in that implementation: `_has_readable_sources(context)`.

Owned tool surface: `()`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

### Supporting local interfaces

- Additional local boundary: [deeptutor/capabilities/explore_context/capability.py:ExploreContextCapability.system_block] — `system_block(self, context: UnifiedContext, *, language: str, prompts: dict[str, Any]) -> PromptBlock | None`.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/explore_context/capability.py](../../deeptutor/capabilities/explore_context/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/explore_context/capability.py](../../deeptutor/capabilities/explore_context/capability.py).
- `deeptutor.core.trace`: `deeptutor.core.trace`. Import evidence: [deeptutor/capabilities/explore_context/explorer.py](../../deeptutor/capabilities/explore_context/explorer.py).
- `deeptutor.runtime.agentic`: `deeptutor.runtime.agentic`, `deeptutor.runtime.agentic.messages`, `deeptutor.runtime.agentic.tool_call_stream`. Import evidence: [deeptutor/capabilities/explore_context/explorer.py](../../deeptutor/capabilities/explore_context/explorer.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.tool_registry`. Import evidence: [deeptutor/capabilities/explore_context/explorer.py](../../deeptutor/capabilities/explore_context/explorer.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/capabilities/explore_context/capability.py](../../deeptutor/capabilities/explore_context/capability.py).
- `deeptutor.services.config`: `deeptutor.services.config.loader`. Import evidence: [deeptutor/capabilities/explore_context/explorer.py](../../deeptutor/capabilities/explore_context/explorer.py).
- `deeptutor.services.llm`: `deeptutor.services.llm`, `deeptutor.services.llm.capabilities`. Import evidence: [deeptutor/capabilities/explore_context/explorer.py](../../deeptutor/capabilities/explore_context/explorer.py).
- `deeptutor.services.session`: `deeptutor.services.session.provider_response_state`. Import evidence: [deeptutor/capabilities/explore_context/explorer.py](../../deeptutor/capabilities/explore_context/explorer.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Source exploration is a pre-pass and does not imply the answer loop mounts read_source; the generic host intentionally disables that flag.

## Side Effects

- Reads selected source context and uses its model/tool exploration budget, contributing a PromptBlock and usage to the parent turn.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/explore_context`. These commands are documented, not executed here.
