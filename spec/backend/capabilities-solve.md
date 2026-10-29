# Deep Solve capability

## Overview

A registered responding mode reuses chat and adds solve_plan, solve_finish_step and solve_replan. Session helpers keep the current solve plan and bounded replanning state.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/solve/__init__.py](../../deeptutor/capabilities/solve/__init__.py) | Deep Solve loop capability. |
| [deeptutor/capabilities/solve/capability.py](../../deeptutor/capabilities/solve/capability.py) | Deep Solve capability — problem solving driven by the chat agent loop. |
| [deeptutor/capabilities/solve/loop.py](../../deeptutor/capabilities/solve/loop.py) | Deep Solve loop-capability hooks. |
| [deeptutor/capabilities/solve/prompts/en/system.md](../../deeptutor/capabilities/solve/prompts/en/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/solve/prompts/zh/system.md](../../deeptutor/capabilities/solve/prompts/zh/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/solve/session.py](../../deeptutor/capabilities/solve/session.py) | SolveSession — single-turn, in-memory state for the solve loop capability. |
| [deeptutor/capabilities/solve/tools.py](../../deeptutor/capabilities/solve/tools.py) | Solve tools — the seam between the chat-loop solver and the SolveSession. |

## Interface

- `resolve_solve_session_id(context: UnifiedContext) -> str` [deeptutor/capabilities/solve/capability.py:resolve_solve_session_id] — Resolve the in-memory session key for this solve turn. A solve turn is one-shot, so the turn id (falling back to the session / message id) is enough to scope the plan + replan budget; concurrent turns get distinct keys and never race.
- `class DeepSolveCapability(TurnCapability)` [deeptutor/capabilities/solve/capability.py:DeepSolveCapability].
- `async run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None` [deeptutor/capabilities/solve/capability.py:DeepSolveCapability.run].
- `class SolveLoopCapability()` [deeptutor/capabilities/solve/loop.py:SolveLoopCapability] — Turn-scoped integration for deep problem solving. Reuses the full chat tool surface — every built-in, with the user's composer toggles respected (web_search / reason / geogebra_analysis mount iff the user enabled them, exactly as in chat) — and adds the solve spine (plan / finish-step / replan) o...
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/solve/loop.py:SolveLoopCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/solve/loop.py:SolveLoopCapability.augment_kwargs].
- `class SolveStep()` [deeptutor/capabilities/solve/session.py:SolveStep] — One plan step. ``done`` flips when the model calls ``solve_finish_step``.
- `class SolveSession()` [deeptutor/capabilities/solve/session.py:SolveSession] — The plan + progress + replan budget for one solve turn.
- `get_session(session_id: str) -> SolveSession` [deeptutor/capabilities/solve/session.py:get_session] — Fetch (or lazily create) the turn's session, evicting oldest past cap.
- `class SolvePlanTool(BaseTool)` [deeptutor/capabilities/solve/tools.py:SolvePlanTool] — Commit to a step plan for the problem. Call FIRST on a solve turn.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/solve/tools.py:SolvePlanTool.execute].
- `class SolveFinishStepTool(BaseTool)` [deeptutor/capabilities/solve/tools.py:SolveFinishStepTool] — Record a step as done and advance; folds the step's chatter to a summary.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/solve/tools.py:SolveFinishStepTool.execute].
- `class SolveReplanTool(BaseTool)` [deeptutor/capabilities/solve/tools.py:SolveReplanTool] — Discard the current plan for a new one when the approach is stuck.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/solve/tools.py:SolveReplanTool.execute].

### Registered turn contract

Name `deep_solve`; aliases `solve`; declared stages `responding`. Concrete implementation [deeptutor/capabilities/solve/capability.py:DeepSolveCapability].

Declared tools: `solve_plan`, `solve_finish_step`, `solve_replan`, `rag`, `exec`, `geogebra_analysis`, `reason`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

### Loop-extension binding

Registry name `solve`; [deeptutor/capabilities/solve/loop.py:SolveLoopCapability]. Activation is implemented by [deeptutor/capabilities/solve/loop.py:SolveLoopCapability.is_active]. Return expressions in that implementation: `bool(context.metadata.get('solve_mode'))`.

Owned tool surface: `solve_plan`, `solve_finish_step`, `solve_replan`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.chat`: `deeptutor.agents.chat.agentic_pipeline`. Import evidence: [deeptutor/capabilities/solve/capability.py](../../deeptutor/capabilities/solve/capability.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/solve/loop.py](../../deeptutor/capabilities/solve/loop.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/capabilities/solve/capability.py](../../deeptutor/capabilities/solve/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/solve/capability.py](../../deeptutor/capabilities/solve/capability.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/solve/tools.py](../../deeptutor/capabilities/solve/tools.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/capabilities/solve/capability.py](../../deeptutor/capabilities/solve/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/capabilities/solve/capability.py](../../deeptutor/capabilities/solve/capability.py).
- `deeptutor.services.config`: `deeptutor.services.config.capabilities_settings`. Import evidence: [deeptutor/capabilities/solve/capability.py](../../deeptutor/capabilities/solve/capability.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.lookup`. Import evidence: [deeptutor/capabilities/solve/loop.py](../../deeptutor/capabilities/solve/loop.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/tools/solve_tool.py](../../deeptutor/tools/solve_tool.py).

## Invariants

- Planning tools augment chat’s ordinary surface; switching to solve does not silently discard composer toggles. The server supplies solve state and replanning budget.

## Side Effects

- Updates per-turn solve planning state, invokes ordinary chat tools/models and emits plan/progress/result metadata.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/solve`. These commands are documented, not executed here.
