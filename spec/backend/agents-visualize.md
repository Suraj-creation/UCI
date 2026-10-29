# Visualization turn capability

## Overview

VisualizeCapability routes normal visualizations through the shared chat loop and validated visualizer submission, or delegates Manim modes to the animation pipeline. Legacy analysis/code/review pipeline components remain available to Book generators and other direct callers.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/visualize/__init__.py](../../deeptutor/agents/visualize/__init__.py) | Visualize agents and pipeline. |
| [deeptutor/agents/visualize/agents/__init__.py](../../deeptutor/agents/visualize/agents/__init__.py) | Agent building blocks for the visualize capability. |
| [deeptutor/agents/visualize/agents/analysis_agent.py](../../deeptutor/agents/visualize/agents/analysis_agent.py) | Analysis stage: decide SVG vs Chart.js and produce a structured brief. |
| [deeptutor/agents/visualize/agents/code_generator_agent.py](../../deeptutor/agents/visualize/agents/code_generator_agent.py) | Code generation stage: produce SVG or Chart.js code from the analysis. |
| [deeptutor/agents/visualize/agents/review_agent.py](../../deeptutor/agents/visualize/agents/review_agent.py) | Repair stage: targeted fix after deterministic local validation fails. |
| [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py) | Plugin-driven visualization capability built on the shared chat loop. |
| [deeptutor/agents/visualize/models.py](../../deeptutor/agents/visualize/models.py) | Data models for the visualize pipeline. |
| [deeptutor/agents/visualize/pipeline.py](../../deeptutor/agents/visualize/pipeline.py) | Orchestrates the three-stage visualization generation flow. |
| [deeptutor/agents/visualize/prompts/en/analysis_agent.yaml](../../deeptutor/agents/visualize/prompts/en/analysis_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/visualize/prompts/en/code_generator_agent.yaml](../../deeptutor/agents/visualize/prompts/en/code_generator_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/visualize/prompts/en/review_agent.yaml](../../deeptutor/agents/visualize/prompts/en/review_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/visualize/prompts/en/visualize.yaml](../../deeptutor/agents/visualize/prompts/en/visualize.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/visualize/prompts/zh/analysis_agent.yaml](../../deeptutor/agents/visualize/prompts/zh/analysis_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/visualize/prompts/zh/code_generator_agent.yaml](../../deeptutor/agents/visualize/prompts/zh/code_generator_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/visualize/prompts/zh/review_agent.yaml](../../deeptutor/agents/visualize/prompts/zh/review_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/visualize/prompts/zh/visualize.yaml](../../deeptutor/agents/visualize/prompts/zh/visualize.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/visualize/utils.py](../../deeptutor/agents/visualize/utils.py) | Utility helpers for the visualize pipeline. |

## Interface

- `class AnalysisAgent(BaseAgent)` [deeptutor/agents/visualize/agents/analysis_agent.py:AnalysisAgent].
- `async process(self, *, user_input: str, history_context: str, render_mode: str='auto', attachments: list[Attachment] | None=None) -> VisualizationAnalysis` [deeptutor/agents/visualize/agents/analysis_agent.py:AnalysisAgent.process].
- `class CodeGeneratorAgent(BaseAgent)` [deeptutor/agents/visualize/agents/code_generator_agent.py:CodeGeneratorAgent].
- `async process(self, *, user_input: str, history_context: str, analysis: VisualizationAnalysis) -> str` [deeptutor/agents/visualize/agents/code_generator_agent.py:CodeGeneratorAgent.process].
- `class ReviewAgent(BaseAgent)` [deeptutor/agents/visualize/agents/review_agent.py:ReviewAgent].
- `async process(self, *, user_input: str, analysis: VisualizationAnalysis, code: str, error: str) -> ReviewResult` [deeptutor/agents/visualize/agents/review_agent.py:ReviewAgent.process] — Targeted repair pass — this agent's single job. Only invoked *after* the deterministic local validation has failed, and handed the concrete error so the model fixes one specific defect instead of re-judging everything (chat and Book share this path).
- `class VisualizeCapability(TurnCapability)` [deeptutor/agents/visualize/capability.py:VisualizeCapability].
- `async run(self, context: UnifiedContext, stream: StreamBus) -> None` [deeptutor/agents/visualize/capability.py:VisualizeCapability.run].
- `class VisualizationAnalysis(BaseModel)` [deeptutor/agents/visualize/models.py:VisualizationAnalysis] — Output of the analysis stage.
- `class ReviewResult(BaseModel)` [deeptutor/agents/visualize/models.py:ReviewResult] — Output of the review / optimization stage.
- `class VisualizePipeline()` [deeptutor/agents/visualize/pipeline.py:VisualizePipeline].
- `extract_code_block(text: str, language: str='') -> str` [deeptutor/agents/visualize/utils.py:extract_code_block] — Extract a fenced code block from LLM output. If *language* is given the block must start with that tag; otherwise any triple-backtick fence is accepted.
- `is_valid_html_document(html: str) -> bool` [deeptutor/agents/visualize/utils.py:is_valid_html_document] — Heuristic check that *html* looks like a renderable HTML fragment.
- `build_fallback_html(*, title: str, summary: str='', note: str='') -> str` [deeptutor/agents/visualize/utils.py:build_fallback_html] — Build a minimal, self-contained fallback HTML page. Used when the model fails to produce a renderable HTML document, so the user still gets *something* shown in the iframe instead of a blank panel.
- `validate_visualization(code: str, render_type: str) -> tuple[bool, str]` [deeptutor/agents/visualize/utils.py:validate_visualization] — Cheap, deterministic, local render-ability check. Returns ``(ok, error)``. When ``ok`` is False, ``error`` is a short, LLM-actionable message used to drive a single repair pass — none of these failures need an LLM call to *discover*. This replaces the generic LLM review for the text render types:...

### Registered turn contract

Name `visualize`; aliases `visualize`, `viz`; declared stages `analyzing` → `generating` → `reviewing` → `concept_analysis` → `concept_design` → `code_generation` → `code_retry` → `summary` → `render_output`. Concrete implementation [deeptutor/agents/visualize/capability.py:VisualizeCapability].

Declared tools: `submit_visualization`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents._shared`: `deeptutor.agents._shared.capability_result`, `deeptutor.agents._shared.json_output`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.agents.base_agent`: `deeptutor.agents.base_agent`. Import evidence: [deeptutor/agents/visualize/agents/analysis_agent.py](../../deeptutor/agents/visualize/agents/analysis_agent.py).
- `deeptutor.agents.chat`: `deeptutor.agents.chat.agentic_pipeline`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.agents.math_animator`: `deeptutor.agents.math_animator.pipeline`, `deeptutor.agents.math_animator.request_config`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/agents/visualize/agents/analysis_agent.py](../../deeptutor/agents/visualize/agents/analysis_agent.py).
- `deeptutor.core.trace`: `deeptutor.core.trace`. Import evidence: [deeptutor/agents/visualize/agents/analysis_agent.py](../../deeptutor/agents/visualize/agents/analysis_agent.py).
- `deeptutor.i18n`: `deeptutor.i18n`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.runtime.agentic`: `deeptutor.runtime.agentic.usage`, `deeptutor.runtime.agentic.client`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.services.config`: `deeptutor.services.config.capabilities_settings`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.config`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.visualizers.protocol`: `deeptutor.visualizers.protocol`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.visualizers.registry`: `deeptutor.visualizers.registry`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).
- `deeptutor.visualizers.store`: `deeptutor.visualizers.store`. Import evidence: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/book/blocks/figure.py](../../deeptutor/book/blocks/figure.py), [deeptutor/book/blocks/interactive.py](../../deeptutor/book/blocks/interactive.py), [deeptutor/visualizers/builtin.py](../../deeptutor/visualizers/builtin.py).

## Invariants

- Agent instances receive the turn language/context; prompt files are explicit package assets and are resolved by the prompt service or package resource loader.

## Side Effects

- Calls configured LLM services and any explicitly selected retrieval/tools; emits stream updates and may publish output artifacts through its pipeline.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/visualize`. These commands are documented, not executed here.
