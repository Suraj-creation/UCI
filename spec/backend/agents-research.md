# Deep research pipeline

## Overview

DeepResearchCapability coordinates rephrasing, decomposition, iterative research and reporting through its pipeline. Mode strategy, request config, structured state, citation and token utilities support bounded report production.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/research/capability.py](../../deeptutor/agents/research/capability.py) | Deep Research capability — agentic-engine-based deep research. |
| [deeptutor/agents/research/data_structures.py](../../deeptutor/agents/research/data_structures.py) | DR-in-KG 2.0 Core Data Structures |
| [deeptutor/agents/research/mode_strategy.py](../../deeptutor/agents/research/mode_strategy.py) | Mode strategy abstraction for deep research. |
| [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py) | ResearchPipeline — agentic-engine-based replacement for the legacy |
| [deeptutor/agents/research/prompts/en/pipeline.yaml](../../deeptutor/agents/research/prompts/en/pipeline.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/research/prompts/zh/pipeline.yaml](../../deeptutor/agents/research/prompts/zh/pipeline.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/research/request_config.py](../../deeptutor/agents/research/request_config.py) | Validated request config and intent-to-policy mapping for deep research. |
| [deeptutor/agents/research/utils/__init__.py](../../deeptutor/agents/research/utils/__init__.py) | Research utility exports. |
| [deeptutor/agents/research/utils/citation_manager.py](../../deeptutor/agents/research/utils/citation_manager.py) | CitationManager - Citation management system |
| [deeptutor/agents/research/utils/json_utils.py](../../deeptutor/agents/research/utils/json_utils.py) | JSON Utils - JSON parsing and validation utilities |
| [deeptutor/agents/research/utils/token_tracker.py](../../deeptutor/agents/research/utils/token_tracker.py) | Token Tracker - LLM Token usage and cost tracking system (DR-in-KG version) |

## Interface

- `class DeepResearchCapability(TurnCapability)` [deeptutor/agents/research/capability.py:DeepResearchCapability].
- `async run(self, context: UnifiedContext, stream: StreamBus) -> None` [deeptutor/agents/research/capability.py:DeepResearchCapability.run].
- `class TopicStatus(Enum)` [deeptutor/agents/research/data_structures.py:TopicStatus] — Topic block status enumeration
- `class ToolType(Enum)` [deeptutor/agents/research/data_structures.py:ToolType] — Tool type enumeration
- `class ToolTrace()` [deeptutor/agents/research/data_structures.py:ToolTrace] — Tool trace - Records complete loop of a single tool call
- `class TopicBlock()` [deeptutor/agents/research/data_structures.py:TopicBlock] — Topic block - Minimum scheduling unit in queue
- `class DynamicTopicQueue()` [deeptutor/agents/research/data_structures.py:DynamicTopicQueue] — Dynamic topic queue - Core memory and scheduling center of the system
- `class ModeStrategy()` [deeptutor/agents/research/mode_strategy.py:ModeStrategy].
- `get_strategy(mode: str) -> ModeStrategy` [deeptutor/agents/research/mode_strategy.py:get_strategy].
- `class SubTopicItem()` [deeptutor/agents/research/pipeline.py:SubTopicItem] — One entry in the decompose / outline preview output.
- `class ResearchedBlock()` [deeptutor/agents/research/pipeline.py:ResearchedBlock] — A finished topic block ready for reporting.
- `class ReportSectionPlan()` [deeptutor/agents/research/pipeline.py:ReportSectionPlan] — Per-section instruction in the report outline.
- `class ReportOutline()` [deeptutor/agents/research/pipeline.py:ReportOutline].
- `class IncompleteReportError(RuntimeError)` [deeptutor/agents/research/pipeline.py:IncompleteReportError] — A report stopped after some parts may already have reached the reader.
- `class ResearchPipeline()` [deeptutor/agents/research/pipeline.py:ResearchPipeline] — One-shot orchestrator: instantiate per turn, call :meth:`run` once. The pipeline owns control flow and per-phase prompt assembly; every LLM call goes through :mod:`deeptutor.runtime.agentic` primitives. The legacy ``DynamicTopicQueue`` + :class:`CitationManager` are reused verbatim as the in-flig...
- `async run(self, *, context: UnifiedContext, topic: str, confirmed_outline: list[SubTopicItem] | None=None, attachments: list[Attachment] | None=None, stream: StreamBus) -> dict[str, Any]` [deeptutor/agents/research/pipeline.py:ResearchPipeline.run] — Drive the four phases. When ``confirmed_outline`` is ``None`` and rephrase + decompose complete, the pipeline emits an ``outline_preview`` result and returns so the capability can surface the outline for the user to edit / confirm. A subsequent call with ``confirmed_outline`` skips Phase 1+2 (the...
- `class OutlineItem(BaseModel)` [deeptutor/agents/research/request_config.py:OutlineItem].
- `class DeepResearchRequestConfig(BaseModel)` [deeptutor/agents/research/request_config.py:DeepResearchRequestConfig].
- `validate_research_request_config(raw_config: dict[str, Any] | None) -> DeepResearchRequestConfig` [deeptutor/agents/research/request_config.py:validate_research_request_config].
- `build_research_execution_policy(*, request_config: DeepResearchRequestConfig) -> dict[str, Any]` [deeptutor/agents/research/request_config.py:build_research_execution_policy].
- `build_research_runtime_config(*, base_config: dict[str, Any], request_config: DeepResearchRequestConfig, kb_name: str | None) -> dict[str, Any]` [deeptutor/agents/research/request_config.py:build_research_runtime_config].
- `class CitationManager()` [deeptutor/agents/research/utils/citation_manager.py:CitationManager] — Citation manager with global ID management
- `extract_json_from_text(text: str) -> Union[Dict[str, Any], List[Any], None]` [deeptutor/agents/research/utils/json_utils.py:extract_json_from_text] — Extract JSON object or array from text. Allows the following formats: 1) Pure JSON text 2) Code blocks wrapped in ```json ...``` or ``` ...``` 3) First JSON fragment {...} or [...] contained in text
- `ensure_json_dict(data: Any, err: str='Expected JSON object') -> Dict[str, Any]` [deeptutor/agents/research/utils/json_utils.py:ensure_json_dict].
- `ensure_json_list(data: Any, err: str='Expected JSON array') -> List[Any]` [deeptutor/agents/research/utils/json_utils.py:ensure_json_list].
- `ensure_keys(data: Dict[str, Any], keys: Iterable[str]) -> Dict[str, Any]` [deeptutor/agents/research/utils/json_utils.py:ensure_keys].
- `safe_json_loads(text: str, default: Any=None) -> Any` [deeptutor/agents/research/utils/json_utils.py:safe_json_loads].
- `json_to_text(data: Any, indent: int=2) -> str` [deeptutor/agents/research/utils/json_utils.py:json_to_text].
- `get_tiktoken_encoding(model_name: str)` [deeptutor/agents/research/utils/token_tracker.py:get_tiktoken_encoding].
- `count_tokens_with_tiktoken(text: str, model_name: str) -> int` [deeptutor/agents/research/utils/token_tracker.py:count_tokens_with_tiktoken].
- `count_tokens_with_litellm(messages: list[dict], model_name: str) -> dict[str, int]` [deeptutor/agents/research/utils/token_tracker.py:count_tokens_with_litellm] — Count tokens from messages using tiktoken (litellm removed).
- `get_model_pricing(model_name: str) -> dict[str, float]` [deeptutor/agents/research/utils/token_tracker.py:get_model_pricing].
- `calculate_cost(model_name: str, prompt_tokens: int, completion_tokens: int) -> float` [deeptutor/agents/research/utils/token_tracker.py:calculate_cost].
- `class TokenUsage()` [deeptutor/agents/research/utils/token_tracker.py:TokenUsage].
- `class TokenTracker()` [deeptutor/agents/research/utils/token_tracker.py:TokenTracker].
- `save(self, filepath: str)` [deeptutor/agents/research/utils/token_tracker.py:TokenTracker.save].
- `get_token_tracker() -> TokenTracker` [deeptutor/agents/research/utils/token_tracker.py:get_token_tracker].

### Registered turn contract

Name `deep_research`; aliases `research`; declared stages `rephrasing` → `decomposing` → `researching` → `reporting`. Concrete implementation [deeptutor/agents/research/capability.py:DeepResearchCapability].

Declared tools: `rag`, `web_search`, `paper_search`, `preprint`, `research_audit`, `research_lit`, `exec`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents._shared`: `deeptutor.agents._shared.capability_result`, `deeptutor.agents._shared.tool_composition`, `deeptutor.agents._shared.tool_runtime`, `deeptutor.agents._shared.workspace_prompt`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.agents.loop`: `deeptutor.agents.loop.pipeline`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/agents/research/capability.py](../../deeptutor/agents/research/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/agents/research/capability.py](../../deeptutor/agents/research/capability.py).
- `deeptutor.core.trace`: `deeptutor.core.trace`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.knowledge.kb_types`: `deeptutor.knowledge.kb_types`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.multi_user.paths`: `deeptutor.multi_user.paths`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.runtime.agentic`: `deeptutor.runtime.agentic`, `deeptutor.runtime.agentic.messages`, `deeptutor.runtime.agentic.tool_dispatch`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.runtime.providers`: `deeptutor.runtime.providers.scope`, `deeptutor.runtime.providers.view`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.tool_registry`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/agents/research/capability.py](../../deeptutor/agents/research/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/agents/research/capability.py](../../deeptutor/agents/research/capability.py).
- `deeptutor.services.config`: `deeptutor.services.config`, `deeptutor.services.config.loader`. Import evidence: [deeptutor/agents/research/capability.py](../../deeptutor/agents/research/capability.py).
- `deeptutor.services.llm`: `deeptutor.services.llm`, `deeptutor.services.llm.structured_retry`, `deeptutor.services.llm.capabilities`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/agents/research/utils/citation_manager.py](../../deeptutor/agents/research/utils/citation_manager.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt`, `deeptutor.services.prompt.language`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.pipelines.pageindex.tools`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.services.sandbox`: `deeptutor.services.sandbox`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.resources`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.tools.research_tools`: `deeptutor.tools.research_tools`. Import evidence: [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py).
- `deeptutor.utils.json_parser`: `deeptutor.utils.json_parser`. Import evidence: [deeptutor/agents/research/data_structures.py](../../deeptutor/agents/research/data_structures.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/runtime/request_contracts.py](../../deeptutor/runtime/request_contracts.py).

## Invariants

- Agent instances receive the turn language/context; prompt files are explicit package assets and are resolved by the prompt service or package resource loader.

## Side Effects

- Calls configured LLM services and any explicitly selected retrieval/tools; emits stream updates and may publish output artifacts through its pipeline.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/research`. These commands are documented, not executed here.
