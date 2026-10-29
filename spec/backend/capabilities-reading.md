# Immersive Reading capability

## Overview

A registered responding mode uses chat plus ReadingCapability to ground document or timed-media conversations in selected material, locator/viewport and annotation context.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/reading/__init__.py](../../deeptutor/capabilities/reading/__init__.py) | Immersive reading loop capability. |
| [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py) | Shared plumbing for the reading tools. |
| [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py) | Immersive-reading loop capability. |
| [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py) | The ``view_figure`` tool: read one stored figure through a vision model. |
| [deeptutor/capabilities/reading/media_notes.py](../../deeptutor/capabilities/reading/media_notes.py) | Render the embedded-image note that ``read_material`` appends to its result. |
| [deeptutor/capabilities/reading/mode.py](../../deeptutor/capabilities/reading/mode.py) | Immersive Reading capability — the chat agent loop, reading a document. |
| [deeptutor/capabilities/reading/prompts/en/reading.yaml](../../deeptutor/capabilities/reading/prompts/en/reading.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/reading/prompts/zh/reading.yaml](../../deeptutor/capabilities/reading/prompts/zh/reading.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/reading/tools.py](../../deeptutor/capabilities/reading/tools.py) | Tools the immersive-reading capability mounts on the chat loop. |

## Interface

- `resolve_material_id(context: UnifiedContext) -> str` [deeptutor/capabilities/reading/capability.py:resolve_material_id] — The material the turn is reading, or "" when none is open.
- `resolve_workspace_id(context: UnifiedContext) -> str` [deeptutor/capabilities/reading/capability.py:resolve_workspace_id] — The independent reading table this turn belongs to, if any.
- `resolve_viewport(context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/reading/capability.py:resolve_viewport] — What the user is looking at right now, as reported by the reader.
- `class ReadingCapability()` [deeptutor/capabilities/reading/capability.py:ReadingCapability] — Turn-scoped integration for immersive reading.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/reading/capability.py:ReadingCapability.is_active] — Active with a document open, and also with the mode merely selected. The second half is not cosmetic. Without it, a turn taken in reading mode before any document is open was an ordinary chat turn — so a question like "what does the section on positional encoding say?" was answered from the model...
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/reading/capability.py:ReadingCapability.augment_kwargs] — Bind the open material to this capability's tools, server-side. The model never names a material, so it can neither read a document the user has not opened nor mistype an id.
- `class ViewFigureTool(_ReadingToolBase)` [deeptutor/capabilities/reading/figure_view.py:ViewFigureTool] — Look at one stored figure through a vision model, as text. The chat turn only carries the images on the page the user has open, so any other figure is invisible to a text model. This tool closes that gap by resolving the named image on disk, asking a vision model about it, and returning the *text...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/figure_view.py:ViewFigureTool.execute].
- `render_media_note(store: Any, material_id: str, unit: str, locators: Sequence[int]) -> str` [deeptutor/capabilities/reading/media_notes.py:render_media_note] — List the embedded images that live in the units just read. The reader pane displays these images next to their unit, and the turn already carries the ones on the user's current page — so when the user asks about a figure, the model knows it exists, where it sits, and that the image parts attached...
- `class ImmersiveReadingCapability(TurnCapability)` [deeptutor/capabilities/reading/mode.py:ImmersiveReadingCapability].
- `async run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None` [deeptutor/capabilities/reading/mode.py:ImmersiveReadingCapability.run].
- `class ReadingListTabsTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReadingListTabsTool] — Expose source identities without placing every source body in context.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReadingListTabsTool.execute].
- `class ReadingSwitchTabTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReadingSwitchTabTool] — Rebind this turn and the visible reader to one workspace material.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReadingSwitchTabTool.execute].
- `class MaterialOutlineTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:MaterialOutlineTool] — The map of the open document — always cheaper than reading to find out.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:MaterialOutlineTool.execute].
- `class SearchMaterialTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:SearchMaterialTool] — Locator-addressed search — the retrieval substitute for this mode.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:SearchMaterialTool.execute].
- `class ReadMaterialTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReadMaterialTool] — Verbatim text of specific units — the grounding primitive.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReadMaterialTool.execute].
- `class ReaderGotoTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReaderGotoTool] — Move the user's viewport — refused unless the quote checks out.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReaderGotoTool.execute].
- `class ReaderAnnotateTool(_ReadingToolBase)` [deeptutor/capabilities/reading/tools.py:ReaderAnnotateTool] — Leave a durable mark on the document, exportable with the user's own.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/reading/tools.py:ReaderAnnotateTool.execute].

### Registered turn contract

Name `immersive_reading`; aliases `reading`, `read`; declared stages `responding`. Concrete implementation [deeptutor/capabilities/reading/mode.py:ImmersiveReadingCapability].

Declared tools: `reading_list_tabs`, `reading_switch_tab`, `material_outline`, `search_material`, `read_material`, `view_figure`, `reader_goto`, `reader_annotate`, `web_search`, `exec`, `reason`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

### Loop-extension binding

Registry name `immersive_reading`; [deeptutor/capabilities/reading/capability.py:ReadingCapability]. Activation is implemented by [deeptutor/capabilities/reading/capability.py:ReadingCapability.is_active]. Return expressions in that implementation: `bool((context.metadata or {}).get(MODE_KEY))`; `True`.

Owned tool surface: `()`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.chat`: `deeptutor.agents.chat.agentic_pipeline`. Import evidence: [deeptutor/capabilities/reading/mode.py](../../deeptutor/capabilities/reading/mode.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/capabilities/reading/mode.py](../../deeptutor/capabilities/reading/mode.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py).
- `deeptutor.multi_user.learning_access`: `deeptutor.multi_user.learning_access`. Import evidence: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py).
- `deeptutor.reading`: `deeptutor.reading`. Import evidence: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py).
- `deeptutor.reading.page_render`: `deeptutor.reading.page_render`. Import evidence: [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/capabilities/reading/capability.py](../../deeptutor/capabilities/reading/capability.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.client`. Import evidence: [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.pipelines.llamaindex.config`. Import evidence: [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py).
- `deeptutor.tools.prompting`: `deeptutor.tools.prompting`. Import evidence: [deeptutor/capabilities/reading/_tool_base.py](../../deeptutor/capabilities/reading/_tool_base.py).
- `deeptutor.utils.document_images`: `deeptutor.utils.document_images`. Import evidence: [deeptutor/capabilities/reading/figure_view.py](../../deeptutor/capabilities/reading/figure_view.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Reading tools are bound server-side to authorized reading state. read/search/outline and reader navigation reuse the reading engine; claimed quotes are checked before locator navigation.

## Side Effects

- Reads catalog/material units and figures, mutates annotations/positions via explicit tools, emits navigation/UI metadata and uses the shared chat model loop.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/reading`. These commands are documented, not executed here.
