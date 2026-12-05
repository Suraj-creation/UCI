# Shared agent policies

## Overview

Shared helpers own ordered tool composition, server-owned workspace argument binding, prompt/result JSON handling and capability result emission. This is the policy seam reused by chat and specialized loops.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/_shared/__init__.py](../../deeptutor/agents/_shared/__init__.py) | Helpers shared by capability pipelines (chat, solve, quiz, ...). |
| [deeptutor/agents/_shared/capability_result.py](../../deeptutor/agents/_shared/capability_result.py) | Shared plumbing for capability ``run()`` endpoints. |
| [deeptutor/agents/_shared/json_output.py](../../deeptutor/agents/_shared/json_output.py) | Parsing helpers shared by agents that consume structured model output. |
| [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py) | Per-turn tool composition policy shared by chat / quiz pipelines. |
| [deeptutor/agents/_shared/tool_runtime.py](../../deeptutor/agents/_shared/tool_runtime.py) | Server-owned runtime binding shared by every agentic pipeline. |
| [deeptutor/agents/_shared/workspace_prompt.py](../../deeptutor/agents/_shared/workspace_prompt.py) | Model-facing description of the user Content Workspace. |

## Interface

- `async emit_capability_result(stream: StreamBus, payload: dict[str, Any], *, source: str, usage: UsageTracker | None=None) -> None` [deeptutor/agents/_shared/capability_result.py:emit_capability_result] — Emit the final capability result, attaching cost_summary if available. ``payload`` is mutated in place: when ``usage`` has at least one recorded call, its ``summary()`` is merged into ``payload["metadata"]["cost_summary"]``. Any pre-existing ``payload["metadata"]`` dict is preserved.
- `extract_json_object(text: str) -> dict[str, Any]` [deeptutor/agents/_shared/json_output.py:extract_json_object] — Extract the first usable JSON object from raw model output.
- `default_optional_tools(excluded: Iterable[str]=()) -> list[str]` [deeptutor/agents/_shared/tool_composition.py:default_optional_tools] — Return the user-toggleable tool list (chat's default set). Sourced from :mod:`deeptutor.tools.builtin` so the /settings/tools UI and the pipelines can never disagree about which tools the user actually controls.
- `admin_enabled_optional_tools() -> list[str]` [deeptutor/agents/_shared/tool_composition.py:admin_enabled_optional_tools] — The admin's globally-enabled user-toggleable tools. Partners are admin-scoped artifacts (their config and workspace live under the admin workspace root), so a partner's tool surface mirrors the admin's Settings → Chat → Tools toggles — the very file that page writes. The partner runtime executes ...
- `class ToolMountFlags()` [deeptutor/agents/_shared/tool_composition.py:ToolMountFlags] — Per-turn flags that drive the auto-mount policy. Each capability resolves these from its own context (chat inspects ``UnifiedContext.knowledge_bases``, the source index, the memory service, the notebook manager; quiz reuses the same checks).
- `compose_enabled_tools(*, registry: Any, requested_tools: list[str] | None, optional_whitelist: list[str], mount_flags: ToolMountFlags, capability_owned: Iterable[str]=(), exclusive: bool=False, builtin_whitelist: set[str] | None=None, forced: Iterable[str]=(), suppressed: Iterable[str]=()) -> list[str]` [deeptutor/agents/_shared/tool_composition.py:compose_enabled_tools] — Compose the per-turn enabled-tool list. Order: 1. User-toggled tools (filtered through ``get_enabled`` so unknown tools never sneak in, intersected with ``optional_whitelist`` so only legitimate composer toggles are respected). 2. Conditional auto-mounts (:data:`_CONDITIONAL_MOUNT_FLAGS`: ``rag``...
- `user_has_memory() -> bool` [deeptutor/agents/_shared/tool_composition.py:user_has_memory] — Whether the active user has any L3 memory content. Drives the auto-mount of ``read_memory``. Per-user paths resolve via the multi-user ContextVars the runtime sets up. Fails closed (returns ``False``) on any error so a broken memory directory doesn't surface a tool with no payload to read.
- `user_has_notebooks() -> bool` [deeptutor/agents/_shared/tool_composition.py:user_has_notebooks] — Whether the active user has at least one notebook. Auto-mount gate for ``list_notebook`` + ``write_note``. Same fail-closed posture as :func:`user_has_memory`.
- `user_has_mastery_topics() -> bool` [deeptutor/agents/_shared/tool_composition.py:user_has_mastery_topics] — Whether the learner has any mastery topic worth navigating to. Auto-mount gate for the four ``mastery_*`` navigation tools. Same fail-closed posture as :func:`user_has_memory`; the probe itself avoids creating a store for a learner who has never opened one (see ``LearningStore.default_db_path``).
- `user_has_question_bank() -> bool` [deeptutor/agents/_shared/tool_composition.py:user_has_question_bank] — Whether the learner has any saved quiz questions. Auto-mount gate for ``question_bank``. Separate from :func:`user_has_notebooks` on purpose — the bank and the notebooks are different stores, and a learner routinely has one without the other. Same fail-closed posture as its siblings.
- `partner_can_record_questions() -> bool` [deeptutor/agents/_shared/tool_composition.py:partner_can_record_questions] — Whether this turn runs inside a partner conversation. Partner turns mount ``question_bank`` even when the bank is still empty: recording the first wrong question is exactly the point (#1244) — the tool's ``record`` action files the mistake the learner just owned up to into the bank their family r...
- `drop_unconfigured_generation_tools(tools: list[str]) -> list[str]` [deeptutor/agents/_shared/tool_runtime.py:drop_unconfigured_generation_tools] — Hide generation tools that cannot succeed with current settings.
- `bind_workspace_tool_runtime(tool_name: str, args: dict[str, Any], context: UnifiedContext, *, fallback_task_dir: Path | None=None, sandbox_user_id: str='') -> dict[str, Any]` [deeptutor/agents/_shared/tool_runtime.py:bind_workspace_tool_runtime] — Inject workspace paths and sandbox mounts from trusted turn context.
- `fallback_task_dir_from_metadata(context: UnifiedContext, *, feature: str) -> Path | None` [deeptutor/agents/_shared/tool_runtime.py:fallback_task_dir_from_metadata] — Resolve the legacy direct-call turn directory when no runtime exists.
- `workspace_system_note(context: UnifiedContext, *, language: str, allow_export: bool=False) -> str` [deeptutor/agents/_shared/workspace_prompt.py:workspace_system_note] — Describe only logical workspace paths; never expose host paths.

### Exact mount policy

The pure function `[deeptutor/agents/_shared/tool_composition.py:compose_enabled_tools]` yields an ordered deduplicated list. First it intersects registry-enabled requested tools with the optional whitelist; then it adds permitted context-gated builtins, active capability-owned tools and permitted always-on tools. `AUTO_MOUNTED_TOOLS` is derived from `CONFIGURABLE_BUILTIN_TOOL_NAMES`.

| Conditional tool | ToolMountFlags gate |
| --- | --- |
| `preprint` | `has_scientific_research` |
| `research_audit` | `has_scientific_research` |
| `research_lit` | `has_scientific_research` |
| `rag` | `has_kb` |
| `kb_files` | `has_kb` |
| `knowledge_frontier` | `has_kb` |
| `read_source` | `has_sources` |
| `read_memory` | `has_memory` |
| `list_notebook` | `has_notebooks` |
| `write_note` | `has_notebooks` |
| `question_bank` | `has_question_bank` |
| `read_skill` | `has_skills` |
| `load_tools` | `has_deferred_tools` |
| `exec` | `has_exec` |
| `mastery_topics` | `has_mastery_topics` |
| `mastery_sessions` | `has_mastery_nav` |
| `mastery_open_session` | `has_mastery_nav` |
| `mastery_new_session` | `has_mastery_nav` |

Ordinary always-on builtins (still subject to `builtin_whitelist`): `write_memory`, `learning_status`, `learning_update`, `web_fetch`, `github`, `ask_user`, `cron`. The four workspace baseline tools are `workspace_list`, `workspace_read`, `workspace_search`, `workspace_present`; they precede composition and survive exclusive surfaces and builtin filtering.

With `exclusive=True`, the surface is workspace baseline + capability-owned tools + `ask_user`; when `has_kb`, permitted `rag`, `kb_files`, `knowledge_frontier` coexist for KBs the capability does not own. Optional toggles and other automatic builtins are omitted. Capability-owned tools are not filtered by builtin_whitelist. `forced` names bypass whitelist/context gates in both branches; `suppressed` removes names last, including forced/baseline names.

The actual chat host `[deeptutor/agents/loop/pipeline.py:AgenticLoopPipeline._compose_enabled_tools]` supplies the flags: scientific context probe; non-PageIndex/non-owned selected KBs; **has_sources=False** (explore_context owns attached-source reads); scoped L3 memory; existing notebooks; question-bank entries **or partner context even for an empty bank**; visible skills; deferred loader presence; enabled sandbox; mastery navigation availability. Atlas listing is withheld in mastery mode, while handoff navigation remains. The host subsequently removes unconfigured generation tools and appends `workspace_export` whenever its registry lookup resolves.

Partner turns force all three partner memory tools and suppress chat `read_memory`/`write_memory`. Admin optional tool settings are intersected by the partner service; the helper reads admin settings rather than synthetic partner settings and falls back to the full toggle tuple on absent/unreadable data.

### Result helper

`[deeptutor/agents/_shared/capability_result.py:emit_capability_result]` mutates the supplied payload: nonempty UsageTracker summary becomes `payload.metadata.cost_summary`; task-local metrics summary becomes `payload.metadata.usage_summary`. Existing metadata is preserved. `[deeptutor/runtime/stream_bus.py:StreamBus.result]` then places the payload fields into the RESULT event’s **metadata**. The response is therefore `event.metadata.response`; a nested payload metadata remains nested. The helper does not emit DONE; orchestrator/runtime own termination.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/agents/_shared/tool_runtime.py](../../deeptutor/agents/_shared/tool_runtime.py).
- `deeptutor.learning.navigation`: `deeptutor.learning.navigation`. Import evidence: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py).
- `deeptutor.multi_user.paths`: `deeptutor.multi_user.paths`. Import evidence: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py).
- `deeptutor.runtime.agentic`: `deeptutor.runtime.agentic.usage`. Import evidence: [deeptutor/agents/_shared/capability_result.py](../../deeptutor/agents/_shared/capability_result.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/agents/_shared/capability_result.py](../../deeptutor/agents/_shared/capability_result.py).
- `deeptutor.services.cli_apps`: `deeptutor.services.cli_apps.models`. Import evidence: [deeptutor/agents/_shared/tool_runtime.py](../../deeptutor/agents/_shared/tool_runtime.py).
- `deeptutor.services.config`: `deeptutor.services.config.model_catalog`. Import evidence: [deeptutor/agents/_shared/tool_runtime.py](../../deeptutor/agents/_shared/tool_runtime.py).
- `deeptutor.services.llm`: `deeptutor.services.llm.metrics`. Import evidence: [deeptutor/agents/_shared/capability_result.py](../../deeptutor/agents/_shared/capability_result.py).
- `deeptutor.services.memory`: `deeptutor.services.memory`. Import evidence: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py).
- `deeptutor.services.notebook`: `deeptutor.services.notebook`. Import evidence: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py).
- `deeptutor.services.partners`: `deeptutor.services.partners.interaction`. Import evidence: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/agents/_shared/tool_runtime.py](../../deeptutor/agents/_shared/tool_runtime.py).
- `deeptutor.services.sandbox`: `deeptutor.services.sandbox`. Import evidence: [deeptutor/agents/_shared/tool_runtime.py](../../deeptutor/agents/_shared/tool_runtime.py).
- `deeptutor.services.session`: `deeptutor.services.session`. Import evidence: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.execution`. Import evidence: [deeptutor/agents/_shared/tool_runtime.py](../../deeptutor/agents/_shared/tool_runtime.py).
- `deeptutor.tools.builtin`: `deeptutor.tools.builtin`. Import evidence: [deeptutor/agents/_shared/tool_composition.py](../../deeptutor/agents/_shared/tool_composition.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py), [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py), [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py), [deeptutor/agents/math_animator/utils.py](../../deeptutor/agents/math_animator/utils.py), [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py), [deeptutor/agents/question/pipeline.py](../../deeptutor/agents/question/pipeline.py), [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py), [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py), [deeptutor/agents/visualize/utils.py](../../deeptutor/agents/visualize/utils.py), [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py).

## Invariants

`bind_workspace_tool_runtime` supplies the PDF source scope from the turn runtime to built-in workspace tools. The scope comes from server binding and cannot be overridden by model arguments.

- Tool composition and result metadata rules are detailed below; they are shared policy, not merely UI defaults.

## Side Effects

- Result emission mutates the supplied payload metadata in place and emits a RESULT event. Memory/notebook/mastery probes read current scoped stores; administrative partner toggle lookup reads the admin interface settings through its path service.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/_shared`. These commands are documented, not executed here.

## S1 `cron` mount policy: `OwnerToolPolicy` (OD-7, 2026-11-26)

`compose_enabled_tools(..., owner_policy: OwnerToolPolicy)` takes a **required** `owner_policy` and removes `cron` from the result however it got there (selected, `forced`, capability-owned) when the owner has a learning policy, the surface is `coworker`, or the policy is `unknown()` (`deeptutor/agents/_shared/tool_composition.py:150-175`, `:221-286`). `OwnerToolPolicy.from_metadata` fails closed: a missing or non-boolean `learning_policy` is `unknown()`, because `get_current_user()` falls back to the local admin when nothing is bound. The loop and question pipelines build it from the turn metadata the executor recorded at admission; a partner turn composes as an ordinary owner (it acts as its admin owner's extension); the research block loop passes `unknown()` (its allow-list never held `cron`). `standard(origin_surface)` is an adult owner without a learning policy and keeps only `"coworker"` as an origin surface. Characterisation tests record that `write_memory` and `learning_update` still mount for a learning-policy account (input to OD-11, not a decision).
