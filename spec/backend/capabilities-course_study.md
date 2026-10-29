# Course Study

## Overview

A registered responding turn mode reuses chat; its loop extension senses a bounded aggregate course state and contributes four course tools for overview, material, editing and handoff.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/course_study/__init__.py](../../deeptutor/capabilities/course_study/__init__.py) | Course Study loop capability and constants. |
| [deeptutor/capabilities/course_study/capability.py](../../deeptutor/capabilities/course_study/capability.py) | Course Study loop capability. |
| [deeptutor/capabilities/course_study/mode.py](../../deeptutor/capabilities/course_study/mode.py) | Course Study mode — the standard chat loop acting as a course orchestrator. |
| [deeptutor/capabilities/course_study/prompts/en/course_study.yaml](../../deeptutor/capabilities/course_study/prompts/en/course_study.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/course_study/prompts/zh/course_study.yaml](../../deeptutor/capabilities/course_study/prompts/zh/course_study.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/course_study/tools.py](../../deeptutor/capabilities/course_study/tools.py) | Course-orchestration tools for the Course Study mode. |

## Interface

- `resolve_course_id(context: UnifiedContext) -> str` [deeptutor/capabilities/course_study/capability.py:resolve_course_id] — Resolve the server-validated course binding for this turn.
- `summarize_course_state(state: dict[str, Any], *, reading_position: str='') -> str` [deeptutor/capabilities/course_study/capability.py:summarize_course_state] — Return deterministic grounding kept below roughly 500 tokens.
- `class CourseStudyLoopCapability()` [deeptutor/capabilities/course_study/capability.py:CourseStudyLoopCapability] — Turn-scoped course sensing and hand-off integration.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/course_study/capability.py:CourseStudyLoopCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/course_study/capability.py:CourseStudyLoopCapability.augment_kwargs].
- `class CourseStudyCapability(TurnCapability)` [deeptutor/capabilities/course_study/mode.py:CourseStudyCapability].
- `async run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None` [deeptutor/capabilities/course_study/mode.py:CourseStudyCapability.run].
- `async course_overview(*, _course_id: str) -> ToolResult` [deeptutor/capabilities/course_study/tools.py:course_overview] — Return a compact rendering of the bound course's aggregate state.
- `async course_material(resource_id: str, *, _course_id: str) -> ToolResult` [deeptutor/capabilities/course_study/tools.py:course_material] — Return the resolved state of one course resource.
- `async course_edit(action: CourseEditAction, *, _course_id: str, kind: str='', ref_id: str='', label: str='', resource_id: str='', instructions: str='', note: str='', units: list[dict[str, object]] | None=None, unit_id: str='', covered: bool=False) -> ToolResult` [deeptutor/capabilities/course_study/tools.py:course_edit] — Apply one closed-set edit to the bound course through CourseService.
- `async course_handoff(target: CourseHandoffTarget, prompt: str, reason: str, ref_id: str='', *, _course_id: str) -> ToolResult` [deeptutor/capabilities/course_study/tools.py:course_handoff] — Create the frontend's closed-set course hand-off signal.
- `class CourseOverviewTool(BaseTool)` [deeptutor/capabilities/course_study/tools.py:CourseOverviewTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/course_study/tools.py:CourseOverviewTool.execute].
- `class CourseMaterialTool(BaseTool)` [deeptutor/capabilities/course_study/tools.py:CourseMaterialTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/course_study/tools.py:CourseMaterialTool.execute].
- `class CourseEditTool(BaseTool)` [deeptutor/capabilities/course_study/tools.py:CourseEditTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/course_study/tools.py:CourseEditTool.execute].
- `class CourseHandoffTool(BaseTool)` [deeptutor/capabilities/course_study/tools.py:CourseHandoffTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/course_study/tools.py:CourseHandoffTool.execute].

### Registered turn contract

Name `course_study`; aliases `course`; declared stages `responding`. Concrete implementation [deeptutor/capabilities/course_study/mode.py:CourseStudyCapability].

Declared tools: `course_overview`, `course_material`, `course_edit`, `course_handoff`, `rag`, `web_search`, `exec`, `reason`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

### Loop-extension binding

Registry name `course_study`; [deeptutor/capabilities/course_study/capability.py:CourseStudyLoopCapability]. Activation is implemented by [deeptutor/capabilities/course_study/capability.py:CourseStudyLoopCapability.is_active]. Return expressions in that implementation: `context.active_capability == COURSE_STUDY_NAME and bool(resolve_course_id(context))`.

Owned tool surface: `course_overview`, `course_material`, `course_edit`, `course_handoff`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.chat`: `deeptutor.agents.chat.agentic_pipeline`. Import evidence: [deeptutor/capabilities/course_study/mode.py](../../deeptutor/capabilities/course_study/mode.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/course_study/capability.py](../../deeptutor/capabilities/course_study/capability.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/capabilities/course_study/mode.py](../../deeptutor/capabilities/course_study/mode.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/course_study/capability.py](../../deeptutor/capabilities/course_study/capability.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/course_study/tools.py](../../deeptutor/capabilities/course_study/tools.py).
- `deeptutor.reading`: `deeptutor.reading`. Import evidence: [deeptutor/capabilities/course_study/capability.py](../../deeptutor/capabilities/course_study/capability.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.tool_registry`. Import evidence: [deeptutor/capabilities/course_study/mode.py](../../deeptutor/capabilities/course_study/mode.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/capabilities/course_study/capability.py](../../deeptutor/capabilities/course_study/capability.py).
- `deeptutor.services.courses`: `deeptutor.services.courses`. Import evidence: [deeptutor/capabilities/course_study/tools.py](../../deeptutor/capabilities/course_study/tools.py).
- `deeptutor.services.courses_state`: `deeptutor.services.courses_state`. Import evidence: [deeptutor/capabilities/course_study/capability.py](../../deeptutor/capabilities/course_study/capability.py).
- `deeptutor.services.notebook`: `deeptutor.services.notebook.service`. Import evidence: [deeptutor/capabilities/course_study/tools.py](../../deeptutor/capabilities/course_study/tools.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Activation requires active_capability==course_study AND a bound course_id. No course leaves course tools inactive and contributes a no-course prompt. A recommendation accompanying course_handoff is retained as the final answer rather than forcing repeated handoffs.

## Side Effects

- Reads course/mastery/question/reading state; course tools can edit the course and emit handoff cards. The pre-pass fails soft and bounds its summary to 3200 characters.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/course_study`. These commands are documented, not executed here.
