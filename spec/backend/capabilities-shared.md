# Capability protocols and registration

## Overview

The loose capability modules define LoopExtension/KnowledgeCapability and factory discovery. Turn capabilities and loop extensions share CapabilityCatalog but use separate kinds. The complete static tables below reconcile both registration surfaces.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/__init__.py](../../deeptutor/capabilities/__init__.py) | Turn-scoped chat-loop capabilities. |
| [deeptutor/capabilities/protocol.py](../../deeptutor/capabilities/protocol.py) | Protocol shared by the chat loop and its loop capabilities. |
| [deeptutor/capabilities/registry.py](../../deeptutor/capabilities/registry.py) | Factory registry for built-in and external chat-loop extensions. |

## Interface

- `class PromptBlock()` [deeptutor/capabilities/protocol.py:PromptBlock] — One named prompt fragment contributed to the loop system prompt.
- `class LoopExtension(Protocol)` [deeptutor/capabilities/protocol.py:LoopExtension] — Optional per-turn extension point for the chat agent loop. A loop capability reuses the *full* chat tool surface — every built-in, with the user's composer toggles respected exactly as in plain chat — and adds its own :attr:`owned_tools` on top when active. It does not curate or suppress the reus...
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/protocol.py:LoopExtension.is_active] — Whether this capability participates in the current turn.
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/protocol.py:LoopExtension.augment_kwargs] — Inject server-owned private kwargs for this capability's tools.
- `class KnowledgeCapability()` [deeptutor/capabilities/protocol.py:KnowledgeCapability] — Base for capabilities bound to an agentic knowledge base. Unlike a plain :class:`LoopExtension` (which augments chat's full tool surface), a knowledge capability *owns the turn*: when active it replaces the surface with its own :attr:`owned_tools` plus the ``ask_user`` floor — no chat built-ins, ...
- `owned_kbs(self, context: UnifiedContext) -> set[str]` [deeptutor/capabilities/protocol.py:KnowledgeCapability.owned_kbs] — Selected KB refs this capability consumes through its own tools. Returned refs are excluded from the ``rag`` surface so that co-selected KBs the capability does NOT own (e.g. plain LlamaIndex KBs alongside an Obsidian vault) stay reachable via ``rag`` instead of being silently dropped when the ca...
- `class LoopCapabilitySpec()` [deeptutor/capabilities/registry.py:LoopCapabilitySpec] — Import-free descriptor for a built-in chat-loop extension.
- `create(self) -> LoopExtension` [deeptutor/capabilities/registry.py:LoopCapabilitySpec.create].
- `discover_external_loop_capabilities()` [deeptutor/capabilities/registry.py:discover_external_loop_capabilities].
- `all_loop_capabilities() -> tuple[LoopExtension, ...]` [deeptutor/capabilities/registry.py:all_loop_capabilities] — Create an isolated extension set for the caller's turn.
- `active_loop_capabilities(context: UnifiedContext) -> tuple[LoopExtension, ...]` [deeptutor/capabilities/registry.py:active_loop_capabilities].
- `any_exclusive_capability_active(context: UnifiedContext) -> bool` [deeptutor/capabilities/registry.py:any_exclusive_capability_active].
- `capability_tool_owners() -> dict[str, str]` [deeptutor/capabilities/registry.py:capability_tool_owners].

### Builtin turn registration

`[deeptutor/runtime/bootstrap/builtin_capabilities.py:BUILTIN_CAPABILITY_SPECS]` contains **11** lazy turn descriptors. The registry registers each under kind `turn`, config models come from `[deeptutor/runtime/request_contracts.py:CAPABILITY_CONFIG_MODELS]`, and every factory lookup creates a fresh instance.

| Name | Implementation | Declared manifest stages | CLI aliases |
| --- | --- | --- | --- |
| `chat` | [deeptutor/agents/chat/capability.py:ChatCapability] | `exploring` → `responding` | `chat` |
| `ask_questions` | [deeptutor/capabilities/ask_questions/capability.py:AskQuestionsCapability] | `responding` | `ask` |
| `deep_solve` | [deeptutor/capabilities/solve/capability.py:DeepSolveCapability] | `responding` | `solve` |
| `deep_question` | [deeptutor/agents/question/capability.py:DeepQuestionCapability] | `ideation` → `generation` | `quiz` |
| `deep_research` | [deeptutor/agents/research/capability.py:DeepResearchCapability] | `rephrasing` → `decomposing` → `researching` → `reporting` | `research` |
| `math_animator` | [deeptutor/agents/math_animator/capability.py:MathAnimatorCapability] | `concept_analysis` → `concept_design` → `code_generation` → `code_retry` → `summary` → `render_output` | `animate` |
| `visualize` | [deeptutor/agents/visualize/capability.py:VisualizeCapability] | `analyzing` → `generating` → `reviewing` → `concept_analysis` → `concept_design` → `code_generation` → `code_retry` → `summary` → `render_output` | `visualize`, `viz` |
| `mastery_path` | [deeptutor/capabilities/mastery/capability.py:MasteryPathCapability] | `responding` | `mastery` |
| `immersive_reading` | [deeptutor/capabilities/reading/mode.py:ImmersiveReadingCapability] | `responding` | `reading`, `read` |
| `course_study` | [deeptutor/capabilities/course_study/mode.py:CourseStudyCapability] | `responding` | `course` |
| `audio_overview` | [deeptutor/capabilities/audio_overview/capability.py:AudioOverviewCapability] | `retrieving` → `script_writing` → `voice_generation` → `publishing` | `audio-overview`, `overview` |

### Builtin loop registration

`[deeptutor/capabilities/registry.py:BUILTIN_LOOP_CAPABILITY_SPECS]` contains **14** descriptors under kind `loop_extension`. These participate inside a turn and have no separate turn-stage manifest. Their `owned_tools` are additions unless the class subclasses KnowledgeCapability.

| Name | Implementation |
| --- | --- |
| `ask_questions` | [deeptutor/capabilities/ask_questions/loop.py:AskQuestionsLoopCapability] |
| `mastery` | [deeptutor/capabilities/mastery/loop.py:MasteryLoopCapability] |
| `solve` | [deeptutor/capabilities/solve/loop.py:SolveLoopCapability] |
| `obsidian` | [deeptutor/capabilities/obsidian/capability.py:ObsidianCapability] |
| `marginnote4` | [deeptutor/capabilities/marginnote4/capability.py:MarginNoteCapability] |
| `subagent` | [deeptutor/capabilities/subagent/capability.py:SubagentCapability] |
| `ima` | [deeptutor/capabilities/ima/capability.py:ImaCapability] |
| `immersive_reading` | [deeptutor/capabilities/reading/capability.py:ReadingCapability] |
| `course_study` | [deeptutor/capabilities/course_study/capability.py:CourseStudyLoopCapability] |
| `explore_context` | [deeptutor/capabilities/explore_context/capability.py:ExploreContextCapability] |
| `setup` | [deeptutor/capabilities/setup/capability.py:SetupCapability] |
| `partner_authoring` | [deeptutor/capabilities/partner_authoring/capability.py:PartnerAuthoringCapability] |
| `partner_group` | [deeptutor/capabilities/partner_group/capability.py:PartnerGroupCapability] |
| `lesson` | [deeptutor/capabilities/lesson/loop.py:LessonLoopCapability] |
| `visualization_generation` | [deeptutor/visualizers/loop_capability.py:VisualizationLoopCapability] |

`visualization_generation` is owned by [visualizers](domain-visualizers.md), while chat/question/research/animation/visualize turn implementations are owned by the [agents index](agents-tools-index.md). Catalog keys are `(kind,name)`, so a similarly named turn and loop extension remain separate entries. External canonical entries and the one-version legacy paths are validated as classes/factories/instances before catalog insertion; builtin/earlier names win in external loop discovery.

### Result and terminal envelope

All normal chat-loop results carry `response`, `completed`, `engine="agent_loop"`, `rounds`, `settlement_rounds`, `tool_steps`, optionally `metadata.context_budget`, then the shared cost/usage additions. `completed=False` is meaningful: orchestrator recognizes incomplete results and emits failed DONE with `error_code=capability_incomplete`, `retryable=True`. `[deeptutor/agents/loop/agent_loop.py:AgentLoop.run]` [deeptutor/runtime/orchestrator.py:ChatOrchestrator.handle]

The result payload is not the StreamEvent object: StreamBus.result merges it into event.metadata; event source is the capability namespace. DONE is emitted separately and carries terminal status/error/usage. Completion notifications publish only the explicit typed capability output or legacy completion subdict, with immutable identity fields overlaid.

| Turn capability | Concrete result variations |
| --- | --- |
| `chat`, `ask_questions`, `deep_solve`, `mastery_path`, `immersive_reading`, `course_study` | Shared loop result fields above; mode-specific cards/handoffs occur as tool metadata. |
| `deep_question` | Pipeline result `{response, summary, mode}`; summary contains success/source/requested/template_count/completed/failed/templates/results/analysis. Followup emits `{response, mode:"followup", question_id}`. |
| `deep_research` | Preview emits `{response:"", output_dir:"", outline_preview:true, topic, sub_topics, research_config}` directly through stream.result; confirmed run emits `{response, output_dir:"", metadata:{mode:"agentic_research",topic,block_count,citation_count,partial,failed_block_count,failed_block_titles}}` through the shared helper. |
| `math_animator` | `{response, summary, code:{language:"python",content}, output_mode, artifacts, workspace_items, timings, render:{quality,retry_attempts,retry_history,source_code_path,visual_review}, analysis, design}`. |
| `visualize` | Generic versioned visualization envelope plus response/code/analysis/review/engine/loop; Manim branch uses the animation result plus render_type. |
| `audio_overview` | `{response, title, kb_name, selected_kbs, citations, segments, audio_path, transcript_path, workspace_items}`. |

These are implementation payloads, not a promise that every branch calls the helper: research outline-preview explicitly calls stream.result once to preserve research_config. Sources: [deeptutor/agents/question/pipeline.py:QuestionPipeline._build_result_payload], [deeptutor/agents/question/capability.py:DeepQuestionCapability.run], [deeptutor/agents/research/pipeline.py:ResearchPipeline._run_inner], [deeptutor/agents/research/capability.py:DeepResearchCapability.run], [deeptutor/agents/math_animator/capability.py:MathAnimatorCapability.run], [deeptutor/agents/visualize/capability.py:VisualizeCapability.run], [deeptutor/capabilities/audio_overview/capability.py:AudioOverviewCapability.run].

The question manifest advertises `ideation → generation`, but the current QuestionPipeline actually emits **exploring → planning → quizzing** (mimic templates skip explore/plan; followup uses generation). This source discrepancy is retained explicitly rather than silently equating manifest metadata with emitted stage names. Chat’s manifest similarly lists exploring/responding while the generic host defaults its active event stage to responding.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/protocol.py](../../deeptutor/capabilities/protocol.py).
- `deeptutor.plugins.entry_points`: `deeptutor.plugins.entry_points`. Import evidence: [deeptutor/capabilities/registry.py](../../deeptutor/capabilities/registry.py).
- `deeptutor.runtime.capability_catalog`: `deeptutor.runtime.capability_catalog`. Import evidence: [deeptutor/capabilities/registry.py](../../deeptutor/capabilities/registry.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/loop/context_budget.py](../../deeptutor/agents/loop/context_budget.py), [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py), [deeptutor/agents/loop/prompt_blocks.py](../../deeptutor/agents/loop/prompt_blocks.py), [deeptutor/capabilities/ask_questions/loop.py](../../deeptutor/capabilities/ask_questions/loop.py), [deeptutor/capabilities/course_study/capability.py](../../deeptutor/capabilities/course_study/capability.py), [deeptutor/capabilities/explore_context/capability.py](../../deeptutor/capabilities/explore_context/capability.py), [deeptutor/capabilities/ima/capability.py](../../deeptutor/capabilities/ima/capability.py), [deeptutor/capabilities/marginnote4/capability.py](../../deeptutor/capabilities/marginnote4/capability.py), [deeptutor/capabilities/mastery/loop.py](../../deeptutor/capabilities/mastery/loop.py), [deeptutor/capabilities/obsidian/capability.py](../../deeptutor/capabilities/obsidian/capability.py), [deeptutor/capabilities/partner_authoring/capability.py](../../deeptutor/capabilities/partner_authoring/capability.py), [deeptutor/capabilities/partner_group/capability.py](../../deeptutor/capabilities/partner_group/capability.py). 6 additional direct importers exist in this analyzed scope; this list is representative, not an ownership list.

## Invariants

- Every all_loop_capabilities call constructs isolated extension instances. Canonical external entry points use deeptutor.extensions; deeptutor.loop_capabilities is retained with a deprecation warning.
- KnowledgeCapability owns an exclusive tool surface; plain loop extensions augment chat. Optional hooks include pre_loop, `loop_starting(context, *, call_function)` (sync, just before the loop; see agents-loop), `post_loop(context, stream, *, result, call_function, dispatch_tool)` (after the loop; see agents-loop), `owned_tools_for(context)` (narrows the static `owned_tools` for one turn; read by `AgentPipeline._capability_owned_tools`), `tool_result_note(tool_name, kwargs, result, context)` (async, returns text appended to one executed tool's result for the model, or `None`; never touches metadata; a raising hook is logged and skipped; see agents-loop), user pause/resume, rebinding tools, finish instruction (a capability may set `finish_instruction_advisory = True`; see agents-loop), settlement recovery and final-output policy.
- Final results converge on emit_capability_result in agents/_shared, not a nonexistent capabilities/_shared.py. It mutates payload metadata to include cost_summary when a UsageTracker has calls, and usage_summary from task-local metrics when available.

## Side Effects

- Discovers/imports extensions, caches external factories, registers catalog descriptors and constructs per-turn objects. Hooks and owned tools perform effects only when active.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/__init__.py deeptutor/capabilities/protocol.py deeptutor/capabilities/registry.py`. These commands are documented, not executed here.
