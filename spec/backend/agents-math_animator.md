# Manim animation pipeline

## Overview

MathAnimatorCapability validates render configuration and runs analysis, design, code generation/retry, summary and rendering. Models, duration helpers, renderer and visual-review/retry agents support optional Manim-backed video/storyboard artifacts.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/math_animator/__init__.py](../../deeptutor/agents/math_animator/__init__.py) | Math animator agents and pipeline. |
| [deeptutor/agents/math_animator/agents/__init__.py](../../deeptutor/agents/math_animator/agents/__init__.py) | Agent building blocks for the math animator capability. |
| [deeptutor/agents/math_animator/agents/code_generator_agent.py](../../deeptutor/agents/math_animator/agents/code_generator_agent.py) | Code generation and repair stages for math animator. |
| [deeptutor/agents/math_animator/agents/concept_analysis_agent.py](../../deeptutor/agents/math_animator/agents/concept_analysis_agent.py) | Concept analysis stage for math animator. |
| [deeptutor/agents/math_animator/agents/concept_design_agent.py](../../deeptutor/agents/math_animator/agents/concept_design_agent.py) | Concept design stage for math animator. |
| [deeptutor/agents/math_animator/agents/summary_agent.py](../../deeptutor/agents/math_animator/agents/summary_agent.py) | Summary stage for math animator. |
| [deeptutor/agents/math_animator/agents/visual_review_agent.py](../../deeptutor/agents/math_animator/agents/visual_review_agent.py) | Visual quality review stage for math animator outputs. |
| [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py) | Math animator capability. |
| [deeptutor/agents/math_animator/duration_utils.py](../../deeptutor/agents/math_animator/duration_utils.py) | Duration helpers for math animator prompts. |
| [deeptutor/agents/math_animator/models.py](../../deeptutor/agents/math_animator/models.py) | Shared data models for the math animator pipeline. |
| [deeptutor/agents/math_animator/pipeline.py](../../deeptutor/agents/math_animator/pipeline.py) | Orchestrates the math animator generation flow. |
| [deeptutor/agents/math_animator/prompts/en/code_generator_agent.yaml](../../deeptutor/agents/math_animator/prompts/en/code_generator_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/en/concept_analysis_agent.yaml](../../deeptutor/agents/math_animator/prompts/en/concept_analysis_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/en/concept_design_agent.yaml](../../deeptutor/agents/math_animator/prompts/en/concept_design_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/en/math_animator.yaml](../../deeptutor/agents/math_animator/prompts/en/math_animator.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/en/summary_agent.yaml](../../deeptutor/agents/math_animator/prompts/en/summary_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/en/visual_review_agent.yaml](../../deeptutor/agents/math_animator/prompts/en/visual_review_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/zh/code_generator_agent.yaml](../../deeptutor/agents/math_animator/prompts/zh/code_generator_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/zh/concept_analysis_agent.yaml](../../deeptutor/agents/math_animator/prompts/zh/concept_analysis_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/zh/concept_design_agent.yaml](../../deeptutor/agents/math_animator/prompts/zh/concept_design_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/zh/math_animator.yaml](../../deeptutor/agents/math_animator/prompts/zh/math_animator.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/zh/summary_agent.yaml](../../deeptutor/agents/math_animator/prompts/zh/summary_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/prompts/zh/visual_review_agent.yaml](../../deeptutor/agents/math_animator/prompts/zh/visual_review_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/math_animator/renderer.py](../../deeptutor/agents/math_animator/renderer.py) | Manim rendering service for the math animator capability. |
| [deeptutor/agents/math_animator/request_config.py](../../deeptutor/agents/math_animator/request_config.py) | Validated request config for the math animator capability. |
| [deeptutor/agents/math_animator/retry_manager.py](../../deeptutor/agents/math_animator/retry_manager.py) | Retry loop for render-fix-regenerate workflow. |
| [deeptutor/agents/math_animator/utils.py](../../deeptutor/agents/math_animator/utils.py) | Utility helpers for the math animator pipeline. |
| [deeptutor/agents/math_animator/visual_review.py](../../deeptutor/agents/math_animator/visual_review.py) | Frame extraction utilities for visual quality review. |

## Interface

- `class GeneratedCodeOutputError(ValueError)` [deeptutor/agents/math_animator/agents/code_generator_agent.py:GeneratedCodeOutputError] — The model exhausted its retries without returning runnable code.
- `class CodeGeneratorAgent(BaseAgent)` [deeptutor/agents/math_animator/agents/code_generator_agent.py:CodeGeneratorAgent].
- `async process(self, *, user_input: str, output_mode: str, analysis: ConceptAnalysis, design: SceneDesign, duration_target_seconds: float | None=None) -> GeneratedCode` [deeptutor/agents/math_animator/agents/code_generator_agent.py:CodeGeneratorAgent.process] — BaseAgent-compatible entrypoint for the default generation path.
- `async generate(self, *, user_input: str, output_mode: str, analysis: ConceptAnalysis, design: SceneDesign, duration_target_seconds: float | None=None) -> GeneratedCode` [deeptutor/agents/math_animator/agents/code_generator_agent.py:CodeGeneratorAgent.generate].
- `class ConceptAnalysisAgent(BaseAgent)` [deeptutor/agents/math_animator/agents/concept_analysis_agent.py:ConceptAnalysisAgent].
- `async process(self, *, user_input: str, history_context: str, output_mode: str, style_hint: str, attachments: list[Attachment]) -> ConceptAnalysis` [deeptutor/agents/math_animator/agents/concept_analysis_agent.py:ConceptAnalysisAgent.process].
- `class ConceptDesignAgent(BaseAgent)` [deeptutor/agents/math_animator/agents/concept_design_agent.py:ConceptDesignAgent].
- `async process(self, *, user_input: str, output_mode: str, analysis: ConceptAnalysis, style_hint: str) -> SceneDesign` [deeptutor/agents/math_animator/agents/concept_design_agent.py:ConceptDesignAgent.process].
- `class SummaryAgent(BaseAgent)` [deeptutor/agents/math_animator/agents/summary_agent.py:SummaryAgent].
- `async process(self, *, user_input: str, output_mode: str, analysis: ConceptAnalysis, design: SceneDesign, render_result: RenderResult) -> SummaryPayload` [deeptutor/agents/math_animator/agents/summary_agent.py:SummaryAgent.process].
- `class VisualReviewAgent(BaseAgent)` [deeptutor/agents/math_animator/agents/visual_review_agent.py:VisualReviewAgent].
- `async process(self, *, user_input: str, output_mode: str, current_code: str, render_result: RenderResult, attachments: list[Attachment]) -> VisualReviewResult` [deeptutor/agents/math_animator/agents/visual_review_agent.py:VisualReviewAgent.process].
- `class MathAnimatorCapability(TurnCapability)` [deeptutor/agents/math_animator/capability.py:MathAnimatorCapability].
- `async run(self, context: UnifiedContext, stream: StreamBus) -> None` [deeptutor/agents/math_animator/capability.py:MathAnimatorCapability.run].
- `parse_target_duration_seconds(text: str) -> float | None` [deeptutor/agents/math_animator/duration_utils.py:parse_target_duration_seconds] — Parse explicit duration target from user text.
- `class ConceptAnalysis(BaseModel)` [deeptutor/agents/math_animator/models.py:ConceptAnalysis].
- `class SceneDesign(BaseModel)` [deeptutor/agents/math_animator/models.py:SceneDesign].
- `class GeneratedCode(BaseModel)` [deeptutor/agents/math_animator/models.py:GeneratedCode].
- `class SummaryPayload(BaseModel)` [deeptutor/agents/math_animator/models.py:SummaryPayload].
- `class RenderedArtifact(BaseModel)` [deeptutor/agents/math_animator/models.py:RenderedArtifact].
- `class RetryAttempt(BaseModel)` [deeptutor/agents/math_animator/models.py:RetryAttempt].
- `class VisualReviewResult(BaseModel)` [deeptutor/agents/math_animator/models.py:VisualReviewResult].
- `class RenderResult(BaseModel)` [deeptutor/agents/math_animator/models.py:RenderResult].
- `class MathAnimatorPipeline()` [deeptutor/agents/math_animator/pipeline.py:MathAnimatorPipeline].
- `async run(self, *, turn_id: str, user_input: str, history_context: str, request_config: MathAnimatorRequestConfig, attachments: list[Attachment]) -> dict[str, Any]` [deeptutor/agents/math_animator/pipeline.py:MathAnimatorPipeline.run].
- `class ManimRenderError(RuntimeError)` [deeptutor/agents/math_animator/renderer.py:ManimRenderError] — Raised when Manim rendering fails.
- `class ManimRenderService()` [deeptutor/agents/math_animator/renderer.py:ManimRenderService].
- `class MathAnimatorRequestConfig(BaseModel)` [deeptutor/agents/math_animator/request_config.py:MathAnimatorRequestConfig].
- `validate_math_animator_request_config(raw_config: dict[str, Any] | None) -> MathAnimatorRequestConfig` [deeptutor/agents/math_animator/request_config.py:validate_math_animator_request_config].
- `class CodeRetryManager()` [deeptutor/agents/math_animator/retry_manager.py:CodeRetryManager].
- `slugify_filename(value: str, fallback: str) -> str` [deeptutor/agents/math_animator/utils.py:slugify_filename].
- `trim_error_message(stderr: str, limit: int=1200) -> str` [deeptutor/agents/math_animator/utils.py:trim_error_message].
- `build_repair_error_message(error_message: str, *, code: str='') -> str` [deeptutor/agents/math_animator/utils.py:build_repair_error_message].
- `describe_unusable_output(*, error: Exception | None, raw_response: str, outcome: StreamOutcome, max_tokens: int) -> str` [deeptutor/agents/math_animator/utils.py:describe_unusable_output] — Name which of the three code-generation failures actually happened. Truncated output, an empty response and malformed JSON all used to surface as the same "no usable code" message with the parse error only in the traceback, so nobody could tell them apart without patching the file (#1545). The th...
- `escalated_max_tokens(base: int, truncations: int) -> int` [deeptutor/agents/math_animator/utils.py:escalated_max_tokens] — Grow the output budget after a truncation instead of repeating it. Retrying a truncated generation on the same budget is deterministic waste — 9 attempts, 21 minutes, same ending (#1547). The growth is capped at twice the configured budget because a ``max_tokens`` above the model's own output lim...
- `class VisualReviewService()` [deeptutor/agents/math_animator/visual_review.py:VisualReviewService].

### Registered turn contract

Name `math_animator`; aliases `animate`; declared stages `concept_analysis` → `concept_design` → `code_generation` → `code_retry` → `summary` → `render_output`. Concrete implementation [deeptutor/agents/math_animator/capability.py:MathAnimatorCapability].

Declared tools: empty list. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents._shared`: `deeptutor.agents._shared.capability_result`, `deeptutor.agents._shared.json_output`. Import evidence: [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py).
- `deeptutor.agents.base_agent`: `deeptutor.agents.base_agent`. Import evidence: [deeptutor/agents/math_animator/agents/code_generator_agent.py](../../deeptutor/agents/math_animator/agents/code_generator_agent.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/agents/math_animator/agents/concept_analysis_agent.py](../../deeptutor/agents/math_animator/agents/concept_analysis_agent.py).
- `deeptutor.core.trace`: `deeptutor.core.trace`. Import evidence: [deeptutor/agents/math_animator/agents/code_generator_agent.py](../../deeptutor/agents/math_animator/agents/code_generator_agent.py).
- `deeptutor.i18n`: `deeptutor.i18n`. Import evidence: [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py).
- `deeptutor.runtime.agentic`: `deeptutor.runtime.agentic.usage`. Import evidence: [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py).
- `deeptutor.services.llm`: `deeptutor.services.llm`, `deeptutor.services.llm.reasoning_params`, `deeptutor.services.llm.structured_retry`, `deeptutor.services.llm.config`, `deeptutor.services.llm.utils`. Import evidence: [deeptutor/agents/math_animator/agents/code_generator_agent.py](../../deeptutor/agents/math_animator/agents/code_generator_agent.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/agents/math_animator/renderer.py](../../deeptutor/agents/math_animator/renderer.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt`. Import evidence: [deeptutor/agents/math_animator/agents/concept_analysis_agent.py](../../deeptutor/agents/math_animator/agents/concept_analysis_agent.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace`. Import evidence: [deeptutor/agents/math_animator/pipeline.py](../../deeptutor/agents/math_animator/pipeline.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py), [deeptutor/book/blocks/animation.py](../../deeptutor/book/blocks/animation.py), [deeptutor/runtime/request_contracts.py](../../deeptutor/runtime/request_contracts.py).

## Invariants

- Agent instances receive the turn language/context; prompt files are explicit package assets and are resolved by the prompt service or package resource loader.

## Side Effects

- Calls configured LLM services and any explicitly selected retrieval/tools; emits stream updates and may publish output artifacts through its pipeline.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/math_animator`. These commands are documented, not executed here.
