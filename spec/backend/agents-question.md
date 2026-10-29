# Question generation pipeline

## Overview

DeepQuestionCapability adapts the question coordinator/pipeline to turn streaming. Request validation, mimic-source handling, history and followup generation support batched question-set creation; this is distinct from interactive mastery question delivery.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/question/__init__.py](../../deeptutor/agents/question/__init__.py) | Question generation package. |
| [deeptutor/agents/question/agents/__init__.py](../../deeptutor/agents/question/agents/__init__.py) | Question generation sub-agents. |
| [deeptutor/agents/question/agents/followup_agent.py](../../deeptutor/agents/question/agents/followup_agent.py) | Single-call follow-up agent for quiz question threads. |
| [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py) | Deep Question Capability. |
| [deeptutor/agents/question/coordinator.py](../../deeptutor/agents/question/coordinator.py) | Compatibility adapter for legacy question-generation entry points. |
| [deeptutor/agents/question/history.py](../../deeptutor/agents/question/history.py) | Quiz history loader — surfaces prior quiz items in the same session. |
| [deeptutor/agents/question/mimic_source.py](../../deeptutor/agents/question/mimic_source.py) | Exam-paper → QuizTemplate adapter for mimic mode. |
| [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py) | QuestionPipeline — agentic-engine-based replacement for ``AgentCoordinator``. |
| [deeptutor/agents/question/prompts/en/deep_question.yaml](../../deeptutor/agents/question/prompts/en/deep_question.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/question/prompts/en/followup_agent.yaml](../../deeptutor/agents/question/prompts/en/followup_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/question/prompts/en/idea_agent.yaml](../../deeptutor/agents/question/prompts/en/idea_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/question/prompts/en/pipeline.yaml](../../deeptutor/agents/question/prompts/en/pipeline.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/question/prompts/zh/deep_question.yaml](../../deeptutor/agents/question/prompts/zh/deep_question.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/question/prompts/zh/followup_agent.yaml](../../deeptutor/agents/question/prompts/zh/followup_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/question/prompts/zh/idea_agent.yaml](../../deeptutor/agents/question/prompts/zh/idea_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/question/prompts/zh/pipeline.yaml](../../deeptutor/agents/question/prompts/zh/pipeline.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/question/request_config.py](../../deeptutor/agents/question/request_config.py) | Runtime config builder for ``QuestionPipeline``. |

## Interface

- `class FollowupAgent(BaseAgent)` [deeptutor/agents/question/agents/followup_agent.py:FollowupAgent] — Answer follow-up questions about a single quiz item in one LLM call.
- `async process(self, *, user_message: str, question_context: dict[str, Any], history_context: str='', attachments: list[Any] | None=None) -> str` [deeptutor/agents/question/agents/followup_agent.py:FollowupAgent.process].
- `class DeepQuestionCapability(TurnCapability)` [deeptutor/agents/question/capability.py:DeepQuestionCapability].
- `async run(self, context: UnifiedContext, stream: StreamBus) -> None` [deeptutor/agents/question/capability.py:DeepQuestionCapability.run].
- `class AgentCoordinator()` [deeptutor/agents/question/coordinator.py:AgentCoordinator] — Legacy facade backed by :class:`QuestionPipeline`. New code should prefer ``DeepQuestionCapability`` or ``QuestionPipeline`` directly. This class exists so older WebSocket routes and the ``tools.question.exam_mimic`` helper keep importing and running.
- `async load_session_quiz_history(session_id: str, *, max_entries: int=DEFAULT_MAX_ENTRIES) -> list[QuizHistoryEntry]` [deeptutor/agents/question/history.py:load_session_quiz_history] — Return prior quiz items for ``session_id`` in chronological order. "Chronological" means oldest-first in the returned list, even though the underlying table sorts DESC for pagination — the order matters for the LLM prompt (which reads top-to-bottom as "this is what we've covered so far"). The boo...
- `async parse_exam_paper_to_templates(paper_path: str | Path, *, max_questions: int, paper_mode: str, output_dir: str | Path, progress_callback: Callable[[str], None] | None=None) -> tuple[list[QuizTemplate], dict[str, str]]` [deeptutor/agents/question/mimic_source.py:parse_exam_paper_to_templates] — Resolve an exam paper into a list of mimic-mode ``QuizTemplate``\ s. ``paper_mode``: * ``"upload"`` — ``paper_path`` is a freshly-uploaded PDF; the active MinerU backend (local CLI or cloud API) parses it under ``output_dir``. * ``"parsed"`` — ``paper_path`` is a previously-parsed working dir (al...
- `class QuestionType(StrEnum)` [deeptutor/agents/question/pipeline.py:QuestionType] — Canonical question-type taxonomy. Source of truth for the planner, quiz-step prompt schema, and the normalizer / validator below.
- `class QuizTemplate()` [deeptutor/agents/question/pipeline.py:QuizTemplate].
- `class QuizPlan()` [deeptutor/agents/question/pipeline.py:QuizPlan].
- `class QuizHistoryEntry()` [deeptutor/agents/question/pipeline.py:QuizHistoryEntry] — One prior quiz item the learner attempted in this session.
- `class QuizPair()` [deeptutor/agents/question/pipeline.py:QuizPair] — Final shape one question takes when emitted to the frontend. Mirrors the legacy ``QAPair`` shape so ``QuizViewer`` keeps rendering.
- `class QuestionPipeline()` [deeptutor/agents/question/pipeline.py:QuestionPipeline] — One-shot orchestrator: instantiate per turn, call :meth:`run` once.
- `async run(self, *, context: UnifiedContext, user_message: str, num_questions: int, difficulty: str='', question_types: list[str] | None=None, per_type_counts: dict[str, int] | None=None, conversation_context: str='', attachments: list[Attachment] | None=None, quiz_history: list[QuizHistoryEntry] | None=None, templates_override: list[QuizTemplate] | None=None, stream: StreamBus) -> dict[str, Any]` [deeptutor/agents/question/pipeline.py:QuestionPipeline.run] — Drive the pipeline. ``templates_override`` is the mimic-mode hook: when caller supplies pre-built templates (e.g., extracted from an uploaded exam paper), Phase 1 (Explore) and Phase 2 (Plan) are skipped — we jump straight to per-question quizzing with the provided templates. ``question_types`` i...
- `build_question_runtime_config(*, base_config: dict[str, Any] | None) -> dict[str, Any]` [deeptutor/agents/question/request_config.py:build_question_runtime_config] — Build the runtime_config dict passed to :class:`QuestionPipeline`. The pipeline reads its knobs from ``runtime_config["exploring"]`` — everything else in ``base_config`` is currently ignored by question.

### Registered turn contract

Name `deep_question`; aliases `quiz`; declared stages `ideation` → `generation`. Concrete implementation [deeptutor/agents/question/capability.py:DeepQuestionCapability].

Declared tools: `rag`, `web_search`, `exec`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents._shared`: `deeptutor.agents._shared.capability_result`, `deeptutor.agents._shared.tool_composition`, `deeptutor.agents._shared.tool_runtime`, `deeptutor.agents._shared.workspace_prompt`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.agents.base_agent`: `deeptutor.agents.base_agent`. Import evidence: [deeptutor/agents/question/agents/followup_agent.py](../../deeptutor/agents/question/agents/followup_agent.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.core.stream`: `deeptutor.core.stream`. Import evidence: [deeptutor/agents/question/coordinator.py](../../deeptutor/agents/question/coordinator.py).
- `deeptutor.core.trace`: `deeptutor.core.trace`. Import evidence: [deeptutor/agents/question/agents/followup_agent.py](../../deeptutor/agents/question/agents/followup_agent.py).
- `deeptutor.i18n`: `deeptutor.i18n`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.runtime.agentic`: `deeptutor.runtime.agentic.usage`, `deeptutor.runtime.agentic`, `deeptutor.runtime.agentic.labels`, `deeptutor.runtime.agentic.messages`, `deeptutor.runtime.agentic.tool_dispatch`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.tool_registry`. Import evidence: [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.services.config`: `deeptutor.services.config`, `deeptutor.services.config.loader`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.config`, `deeptutor.services.llm`, `deeptutor.services.llm.reasoning_params`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.services.parsing`: `deeptutor.services.parsing.engines.mineru.config`, `deeptutor.services.parsing`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.language`, `deeptutor.services.prompt`. Import evidence: [deeptutor/agents/question/agents/followup_agent.py](../../deeptutor/agents/question/agents/followup_agent.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.pipelines.pageindex.tools`. Import evidence: [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py).
- `deeptutor.services.sandbox`: `deeptutor.services.sandbox`. Import evidence: [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py).
- `deeptutor.services.session`: `deeptutor.services.session.sqlite_store`. Import evidence: [deeptutor/agents/question/history.py](../../deeptutor/agents/question/history.py).
- `deeptutor.services.settings`: `deeptutor.services.settings.interface_settings`. Import evidence: [deeptutor/agents/question/coordinator.py](../../deeptutor/agents/question/coordinator.py).
- `deeptutor.tools.question`: `deeptutor.tools.question.question_extractor`. Import evidence: [deeptutor/agents/question/mimic_source.py](../../deeptutor/agents/question/mimic_source.py).
- `deeptutor.utils.json_parser`: `deeptutor.utils.json_parser`. Import evidence: [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/book/blocks/quiz.py](../../deeptutor/book/blocks/quiz.py), [deeptutor/tools/question/exam_mimic.py](../../deeptutor/tools/question/exam_mimic.py).

## Invariants

- Agent instances receive the turn language/context; prompt files are explicit package assets and are resolved by the prompt service or package resource loader.

## Side Effects

- Calls configured LLM services and any explicitly selected retrieval/tools; emits stream updates and may publish output artifacts through its pipeline.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/question`. These commands are documented, not executed here.
