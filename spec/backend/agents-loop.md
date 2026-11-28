# Generic agent-loop host

## Overview

AgenticLoopPipeline assembles a runtime workspace, provider view, enabled tools, capability hooks, messages, budgets and client; AgentLoop owns round execution, pause/resume and settlement. Prompt assembly, context accounting, draft handling and DSML fallback parsing are separate helpers.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/loop/__init__.py](../../deeptutor/agents/loop/__init__.py) | The agent loop and its host. |
| [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py) | Single-loop chat agent. |
| [deeptutor/agents/loop/ask_user_drafts.py](../../deeptutor/agents/loop/ask_user_drafts.py) | Publish an ``ask_user`` card while the model is still writing it. |
| [deeptutor/agents/loop/context_budget.py](../../deeptutor/agents/loop/context_budget.py) | Per-turn accounting of what the chat loop put in the model's context window. |
| [deeptutor/agents/loop/dsml_tool_calls.py](../../deeptutor/agents/loop/dsml_tool_calls.py) | Fallback parser for DeepSeek's text-format ("DSML") tool calls. |
| [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py) | Turn assembly for the exploring-loop agent. |
| [deeptutor/agents/loop/prompt_blocks.py](../../deeptutor/agents/loop/prompt_blocks.py) | Structured prompt assembly for the agent loop. |

## Interface

- `class AgentLoopState()` [deeptutor/agents/loop/agent_loop.py:AgentLoopState] — Turn-level counters shared across the loop's rounds.
- `class LLMCallResult()` [deeptutor/agents/loop/agent_loop.py:LLMCallResult].
- `class LoopOutcome()` [deeptutor/agents/loop/agent_loop.py:LoopOutcome] — Result of running the turn's loop. ``final_text`` is the user-facing answer (the finish round's text, or a terminator tool's content). ``completed`` is False only when the turn halted on an unresolved ``ask_user`` pause — the pending question is then the turn's final artefact.
- `class AgentLoop()` [deeptutor/agents/loop/agent_loop.py:AgentLoop] — Run one chat turn as a single agent loop over one conversation.
- `async run(self) -> dict[str, Any]` [deeptutor/agents/loop/agent_loop.py:AgentLoop.run].
- `class AskUserDraftEmitter()` [deeptutor/agents/loop/ask_user_drafts.py:AskUserDraftEmitter] — Turn streamed ``ask_user`` arguments into card-preview events.
- `class LLMRequestSnapshot()` [deeptutor/agents/loop/context_budget.py:LLMRequestSnapshot] — What one real provider call carried, captured at call time. ``messages`` must be a shallow copy: the loop appends to its own list every round, and the budget describes one request, not the list's end state.
- `class ContextWindowInfo()` [deeptutor/agents/loop/context_budget.py:ContextWindowInfo] — Effective window, plus whether it was guessed from the model name.
- `resolve_window_info(*, context_window: Any=None, model: str='', max_tokens: Any=None) -> ContextWindowInfo` [deeptutor/agents/loop/context_budget.py:resolve_window_info] — Resolve the turn's window and report how it was obtained. A configured window is used verbatim, deliberately NOT routed through :func:`resolve_effective_context_window`: that helper clamps to ``MAX_EFFECTIVE_CONTEXT_WINDOW`` because it sizes the *history planning* budget, where an over-large wind...
- `detect_counter_name() -> str` [deeptutor/agents/loop/context_budget.py:detect_counter_name] — Name of the tokenizer ``count_tokens`` will actually use in this process. ``count_tokens`` swallows a missing or broken tiktoken and silently drops to a chars/4 estimate; probing the same import keeps the reported counter from claiming an accuracy the numbers do not have.
- `count_conversation_tokens(messages: Sequence[dict[str, Any]], counter: TokenCounter) -> int` [deeptutor/agents/loop/context_budget.py:count_conversation_tokens] — Tokens of a request's messages, minus the leading system prompt. The system prompt is itemized block by block, so counting it here as well would put it in the total twice.
- `build_context_budget(*, blocks: Sequence[PromptBlock], request: LLMRequestSnapshot, model: str='', context_window: Any=None, max_tokens: Any=None, loaded_deferred_names: Iterable[str]=(), deferred_tool_count: int=0, counter: TokenCounter | None=None) -> dict[str, Any] | None` [deeptutor/agents/loop/context_budget.py:build_context_budget] — Break the turn's last real request down into context-window segments. Returns ``None`` — never raises — when anything about the measurement goes wrong, so the caller simply omits the field.
- `class DSMLStreamFilter()` [deeptutor/agents/loop/dsml_tool_calls.py:DSMLStreamFilter] — Incrementally remove complete DSML calls from streamed text. Only the DSML envelope and ``invoke`` blocks are suppressed. Text before, between, and after calls is returned immediately, so one tool call cannot redirect the rest of the round into a different output channel. Incomplete invokes are r...
- `has_dsml_tool_calls(text: str | None) -> bool` [deeptutor/agents/loop/dsml_tool_calls.py:has_dsml_tool_calls] — Cheap check for whether ``text`` carries DSML tool-call markup.
- `extract_dsml_tool_calls(text: str | None, tool_schemas: Iterable[dict[str, Any]] | None=None) -> tuple[list[dict[str, Any]], str]` [deeptutor/agents/loop/dsml_tool_calls.py:extract_dsml_tool_calls] — Parse DSML tool-call markup out of ``text``. ``tool_schemas`` supplies JSON-Schema types for parameters. Container schemas deliberately override DeepSeek's blanket ``string=true`` hint. Returns ``(tool_calls, cleaned_text)``. ``tool_calls`` is empty and ``cleaned_text is text`` when no well-forme...
- `class AgenticLoopPipeline()` [deeptutor/agents/loop/pipeline.py:AgenticLoopPipeline] — Run one turn as a single exploring agent loop. Subclass to build a loop that is not chat: point the three profile attributes below at your own prompt pack and assembler. Everything else — the tool surface, dispatch, budgets, capability hooks — is inherited as-is.
- `async run(self, context: UnifiedContext, stream: StreamBus) -> dict[str, Any]` [deeptutor/agents/loop/pipeline.py:AgenticLoopPipeline.run].
- `class LoopPromptAssembler()` [deeptutor/agents/loop/prompt_blocks.py:LoopPromptAssembler] — Build system prompts from explicit, category-named blocks.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents._shared`: `deeptutor.agents._shared.capability_result`, `deeptutor.agents._shared.tool_composition`, `deeptutor.agents._shared.tool_runtime`, `deeptutor.agents._shared.workspace_prompt`. Import evidence: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py).
- `deeptutor.capabilities`: `deeptutor.capabilities`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/agents/loop/context_budget.py](../../deeptutor/agents/loop/context_budget.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.core.trace`: `deeptutor.core.trace`. Import evidence: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py).
- `deeptutor.knowledge.manifest`: `deeptutor.knowledge.manifest`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.multi_user.context`: `deeptutor.multi_user.context`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.multi_user.paths`: `deeptutor.multi_user.paths`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.multi_user.tool_access`: `deeptutor.multi_user.tool_access`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.runtime.agentic`: `deeptutor.runtime.agentic.messages`, `deeptutor.runtime.agentic.think_stream`, `deeptutor.runtime.agentic.tool_call_stream`, `deeptutor.runtime.agentic.tool_dispatch`, `deeptutor.runtime.agentic.usage`, `deeptutor.runtime.agentic`. Import evidence: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py).
- `deeptutor.runtime.providers`: `deeptutor.runtime.providers`, `deeptutor.runtime.providers.view`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.runtime.registry`: `deeptutor.runtime.registry.deferred_tools`, `deeptutor.runtime.registry.tool_registry`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py).
- `deeptutor.services.config`: `deeptutor.services.config`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.services.llm`: `deeptutor.services.llm`, `deeptutor.services.llm.capabilities`, `deeptutor.services.llm.image_replay`, `deeptutor.services.llm.multimodal`, `deeptutor.services.llm.request_compat`, `deeptutor.services.llm.usage_frame`, `deeptutor.services.llm.utils`, `deeptutor.services.llm.request_cache`, `deeptutor.services.llm.context_window`. Import evidence: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py).
- `deeptutor.services.notebook`: `deeptutor.services.notebook`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.services.path_service`: `deeptutor.services.path_service`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt`, `deeptutor.services.prompt.lookup`, `deeptutor.services.prompt.language`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.services.rag`: `deeptutor.services.rag.factory`, `deeptutor.services.rag.pipelines.pageindex.tools`, `deeptutor.services.rag.provider_binding`, `deeptutor.services.rag.pipelines.pageindex`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.services.sandbox`: `deeptutor.services.sandbox`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.services.session`: `deeptutor.services.session.provider_response_state`, `deeptutor.services.session.model_history`, `deeptutor.services.session.context_builder`. Import evidence: [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace.resources`, `deeptutor.services.workspace`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.tools.ask_user`: `deeptutor.tools.ask_user`. Import evidence: [deeptutor/agents/loop/ask_user_drafts.py](../../deeptutor/agents/loop/ask_user_drafts.py).
- `deeptutor.tools.builtin`: `deeptutor.tools.builtin`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).
- `deeptutor.tools.research_tools`: `deeptutor.tools.research_tools`. Import evidence: [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/chat/agentic_pipeline.py](../../deeptutor/agents/chat/agentic_pipeline.py), [deeptutor/agents/research/pipeline.py](../../deeptutor/agents/research/pipeline.py), [deeptutor/capabilities/mastery/pipeline.py](../../deeptutor/capabilities/mastery/pipeline.py).

## Invariants

- All modes reuse composition policy; additive loop extensions contribute tools on top, while KnowledgeCapability sets exclusive ownership.
- The host creates a runtime workspace before tool binding. Private kwargs are injected server-side, then active extension augmenters run. PageIndex KBs and capability-owned KBs are excluded from ordinary rag selection.
- The host deliberately sets `has_sources=False`: source reading belongs to the explore_context pre-pass. Partner turns force partner_read/partner_memorize/partner_search and suppress read_memory/write_memory.
- Generation tools without usable configuration are removed after composition. workspace_export is appended when lookup finds it, in addition to the four baseline workspace tools.

### Post-loop hooks

- Finish guards. `_capability_finish_instruction(context, final_text)` asks the active capabilities' optional `finish_instruction` and returns the first non-empty instruction. The loop allows one redirect per turn and fails the turn on a second, or on any instruction for the forced finish (`final_text == ""`). A capability with `finish_instruction_advisory = True` has its own safety net and must never cost a turn, so:
  - non-advisory (hard) guards are asked first; advisory guards are asked only when none of them returned text
  - advisory guards are never asked for an empty `final_text`
  - advisory guards are skipped once any instruction was returned this turn (`finish_guard.returned` on the context's extension state)
  - an advisory guard can therefore cause the one redirect, never the rejection, and never takes the redirect a hard guard needed
- Just before `AgentLoop.run`, `AgentPipeline.run` calls `_capability_loop_starting`. Each active loop capability with an optional sync `loop_starting(context, *, call_function)` is called with the same `call_function` as `post_loop`; it may start a background task but never awaits one. Its `call_function` traces as `loop_start_<function>`. One that raises is logged and skipped.
- After `AgentLoop.run` returns, `AgentPipeline.run` calls `_capability_post_loop`. Each active loop capability with an optional `post_loop(context, stream, *, result, call_function, dispatch_tool)` is awaited; one that raises is logged and skipped. A hook may also emit on `stream` directly; those events land before DONE and are persisted in `turn_events` like any other (the reading capability emits its turn ledger this way, as one `progress` event with empty content, no `call_id` and metadata `reading_turn`). If `AgentLoop.run` raises, no `post_loop` runs.
- `call_function(messages, schema)` is `_forced_function_call`:
  - one non-streamed request with `tools=[schema]` and `tool_choice` pinned to that function
  - returns the parsed arguments, or `None` when the binding has no native tool calling
  - the request is traced as `<kind>_<function>`; `kind` defaults to `post_loop`
- `dispatch_tool(name, args)` is `_dispatch_post_loop_tool`. It goes through `_dispatch_tool_calls`, so kwargs are augmented and `tool_call`/`tool_result` events are emitted on the turn bus before DONE, the same as a loop round. It returns the tool's result metadata.
- `_dispatch_tool_calls` passes `result_note` to `dispatch_tool_calls`, bound to `_capability_tool_result_note`. For each executed call, every active loop capability with an optional async `tool_result_note(tool_name, kwargs, result, context) -> str | None` is awaited (canonical tool name, bound kwargs, the structured result); non-empty notes are joined with a blank line and appended to the call's result text. One that raises is logged and skipped. The note reaches the model and the `tool_result` event; result metadata is unchanged.

## Side Effects

- Creates turn output directories/provider clients, reads KB manifests and scoped stores, calls models/tools, waits on durable user interaction and emits result/trace/budget events.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/loop`. These commands are documented, not executed here.
