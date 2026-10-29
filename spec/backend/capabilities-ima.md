# Tencent IMA library extension

## Overview

An additive loop extension exposes live IMA inventory, whole-source reading, note search and authoring alongside ordinary rag retrieval.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/ima/__init__.py](../../deeptutor/capabilities/ima/__init__.py) | IMA loop capability — inventory, source reading and authoring over a live library. |
| [deeptutor/capabilities/ima/binding.py](../../deeptutor/capabilities/ima/binding.py) | Resolve which connected Tencent IMA libraries the current turn can reach. |
| [deeptutor/capabilities/ima/capability.py](../../deeptutor/capabilities/ima/capability.py) | IMA loop capability — inventory, source reading and authoring over a live library. |
| [deeptutor/capabilities/ima/prompts/en/system.md](../../deeptutor/capabilities/ima/prompts/en/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/ima/prompts/zh/system.md](../../deeptutor/capabilities/ima/prompts/zh/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/ima/tools.py](../../deeptutor/capabilities/ima/tools.py) | IMA tools — the agentic surface over a connected Tencent IMA library. |

## Interface

- `class ImaBinding()` [deeptutor/capabilities/ima/binding.py:ImaBinding] — One selected knowledge base that points at a Tencent IMA library.
- `ima_bindings(context: UnifiedContext) -> tuple[ImaBinding, ...]` [deeptutor/capabilities/ima/binding.py:ima_bindings] — Every connected IMA library among this turn's selected knowledge bases.
- `select_binding(bindings: tuple[ImaBinding, ...], kb_name: str | None=None) -> ImaBinding | None` [deeptutor/capabilities/ima/binding.py:select_binding] — The binding a tool call targets, chosen from what the turn made available. With one selected library the argument is optional (and ignored when it does not match, since there is no ambiguity to resolve). With several, an unmatched name resolves to ``None`` so the tool can ask for a valid one inst...
- `resolve_client(kb_ref: str, *, for_write: bool=False)` [deeptutor/capabilities/ima/binding.py:resolve_client] — An :class:`ImaClient` for *kb_ref*, after re-checking the user's access. Raises ``ImaNotConfiguredError`` when the KB (or the account settings) lacks a complete credential pair, and ``fastapi.HTTPException`` when the reference is not accessible to the current user — writes require write access, s...
- `class ImaCapability()` [deeptutor/capabilities/ima/capability.py:ImaCapability] — Turn-scoped integration for connected Tencent IMA knowledge bases.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/ima/capability.py:ImaCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/ima/capability.py:ImaCapability.augment_kwargs].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/ima/tools.py:_ImaTool.execute].
- `class ImaListTool(_ImaTool)` [deeptutor/capabilities/ima/tools.py:ImaListTool] — Browse a connected IMA library's contents.
- `class ImaReadTool(_ImaTool)` [deeptutor/capabilities/ima/tools.py:ImaReadTool] — Read one IMA item's full source text.
- `class ImaNoteSearchTool(_ImaTool)` [deeptutor/capabilities/ima/tools.py:ImaNoteSearchTool] — Search or list the user's IMA notes.
- `class ImaAddUrlTool(_ImaTool)` [deeptutor/capabilities/ima/tools.py:ImaAddUrlTool] — Collect web pages into a connected IMA library.
- `class ImaWriteNoteTool(_ImaTool)` [deeptutor/capabilities/ima/tools.py:ImaWriteNoteTool] — Create an IMA note, or append to an existing one.

### Loop-extension binding

Registry name `ima`; [deeptutor/capabilities/ima/capability.py:ImaCapability]. Activation is implemented by [deeptutor/capabilities/ima/capability.py:ImaCapability.is_active]. Return expressions in that implementation: `bool(ima_bindings(context))`.

Owned tool surface: `ima_list`, `ima_read`, `ima_note_search`, `ima_add_url`, `ima_write_note`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/ima/capability.py](../../deeptutor/capabilities/ima/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/ima/binding.py](../../deeptutor/capabilities/ima/binding.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/ima/tools.py](../../deeptutor/capabilities/ima/tools.py).
- `deeptutor.knowledge.kb_types`: `deeptutor.knowledge.kb_types`. Import evidence: [deeptutor/capabilities/ima/binding.py](../../deeptutor/capabilities/ima/binding.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/capabilities/ima/binding.py](../../deeptutor/capabilities/ima/binding.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.language`, `deeptutor.services.prompt.lookup`. Import evidence: [deeptutor/capabilities/ima/capability.py](../../deeptutor/capabilities/ima/capability.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.pipelines.ima.client`, `deeptutor.services.rag.pipelines.ima.config`, `deeptutor.services.rag.provider_binding`, `deeptutor.services.rag.pipelines.ima.notes`, `deeptutor.services.rag.pipelines.ima.envelope`, `deeptutor.services.rag.pipelines.ima`. Import evidence: [deeptutor/capabilities/ima/binding.py](../../deeptutor/capabilities/ima/binding.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- IMA stays additive because its provider supports rag search. Bindings are derived from selected KBs and injected server-side; credentials are loaded per tool call, not included in the binding payload.

## Side Effects

- Calls the IMA HTTP service; add_url/write_note mutate the selected remote library.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/ima`. These commands are documented, not executed here.
