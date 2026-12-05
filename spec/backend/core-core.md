# Adapter-neutral core contracts

## Overview

The bottom layer defines context, typed turn requests, tool/capability protocols, stream events, assessment values, response language validation, trace metadata and shared exceptions. Runtime-only context is separated from serializable request and event data.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/core/__init__.py](../../deeptutor/core/__init__.py) | Core contracts shared across runtime, tools, and capabilities. |
| [deeptutor/core/assessment.py](../../deeptutor/core/assessment.py) | Assessment values shared by producers, persistence, and the HTTP API. |
| [deeptutor/core/capability_protocol.py](../../deeptutor/core/capability_protocol.py) | Capability Protocol |
| [deeptutor/core/context.py](../../deeptutor/core/context.py) | Unified Context |
| [deeptutor/core/errors.py](../../deeptutor/core/errors.py) | Base exception classes for consistent error handling across the application. |
| [deeptutor/core/response_languages.py](../../deeptutor/core/response_languages.py) | Supported reply languages used by core turn-request validation. |
| [deeptutor/core/stream.py](../../deeptutor/core/stream.py) | Stream Event Protocol |
| [deeptutor/core/tool_protocol.py](../../deeptutor/core/tool_protocol.py) | Tool Protocol |
| [deeptutor/core/trace.py](../../deeptutor/core/trace.py) | Trace helpers for rendering structured execution timelines in the UI. |
| [deeptutor/core/turn_request.py](../../deeptutor/core/turn_request.py) | Typed turn request value object shared by application and runtime layers. |

## Interface

- `class CapabilityPrerequisiteError(ValueError)` [deeptutor/core/capability_protocol.py:CapabilityPrerequisiteError] — A required capability precondition failed; never bypass it by forced finish.
- `class StreamBusProtocol(Protocol)` [deeptutor/core/capability_protocol.py:StreamBusProtocol] — Minimal output port required by a turn capability.
- `stage(self, name: str, *, source: str='') -> AbstractAsyncContextManager[None]` [deeptutor/core/capability_protocol.py:StreamBusProtocol.stage].
- `class CapabilityManifest()` [deeptutor/core/capability_protocol.py:CapabilityManifest] — Static metadata for a capability.
- `class TurnCapability(ABC)` [deeptutor/core/capability_protocol.py:TurnCapability] — Abstract base for all capabilities (deep modes). Subclasses must provide ``manifest`` and implement ``run``. Example:: class MySolverCapability(TurnCapability): manifest = CapabilityManifest( name="deep_solve", description="Multi-agent problem solving.", stages=["planning", "reasoning", "writing"...
- `async run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None` [deeptutor/core/capability_protocol.py:TurnCapability.run] — Execute the full capability pipeline, emitting events to *stream*.
- `class Attachment()` [deeptutor/core/context.py:Attachment] — A file or image attached to the user message.
- `class WorkspaceRuntimeContext()` [deeptutor/core/context.py:WorkspaceRuntimeContext] — Resolved content workspace frozen for one turn. Physical paths are runtime-only. They must never be copied into model messages, persisted message metadata, or public URLs.
- `class TurnRuntimeContext()` [deeptutor/core/context.py:TurnRuntimeContext] — Non-serializable execution state owned by the runtime adapter.
- `class InteractionState()` [deeptutor/core/context.py:InteractionState] — Mutable state exchanged between the loop and interactive tools.
- `class CapabilityOutput()` [deeptutor/core/context.py:CapabilityOutput] — Structured terminal output published by a turn capability.
- `class UnifiedContext()` [deeptutor/core/context.py:UnifiedContext] — Everything a capability or tool needs to process a single user turn. Attributes: session_id: Persistent conversation identifier. user_message: The current user input. conversation_history: Previous messages in OpenAI format. enabled_tools: Tool names the user has toggled on (Level 1). ``None`` me...
- `class DeepTutorError(Exception)` [deeptutor/core/errors.py:DeepTutorError] — Base class for all application errors in AVEN.
- `class ConfigurationError(DeepTutorError)` [deeptutor/core/errors.py:ConfigurationError] — Raised when there's a configuration-related error.
- `class ValidationError(DeepTutorError)` [deeptutor/core/errors.py:ValidationError] — Raised when input validation fails.
- `class ServiceError(DeepTutorError)` [deeptutor/core/errors.py:ServiceError] — Base class for service layer errors.
- `class LLMServiceError(ServiceError)` [deeptutor/core/errors.py:LLMServiceError] — Base class for LLM service-related errors.
- `class LLMContextError(LLMServiceError)` [deeptutor/core/errors.py:LLMContextError] — Raised when prompt exceeds model context window.
- `class EnvironmentConfigError(ConfigurationError)` [deeptutor/core/errors.py:EnvironmentConfigError] — Raised when there's an environment-related configuration error.
- `validate_reply_language_override(value: str | None) -> str | None` [deeptutor/core/response_languages.py:validate_reply_language_override] — Validate an explicit session choice; ``None`` follows the account default.
- `class StreamEventType(str, Enum)` [deeptutor/core/stream.py:StreamEventType] — All possible event types in a streaming session.
- `class StreamEvent()` [deeptutor/core/stream.py:StreamEvent] — A single streaming event emitted during a chat turn. Attributes: type: The semantic kind of this event. source: Which tool / capability / plugin produced it (e.g. "deep_solve"). stage: Current stage within the source (e.g. "planning"). content: Human-readable text payload. metadata: Arbitrary str...
- `class ToolParameter()` [deeptutor/core/tool_protocol.py:ToolParameter] — One parameter in a tool's function-calling schema. Attributes: sensitive: Withhold the value from the trace event (see the field). items: Inner JSON Schema for ``type="array"`` parameters. **Required by strict providers (Gemini, Anthropic)** even though OpenAI silently tolerates its absence — lea...
- `class ToolDefinition()` [deeptutor/core/tool_protocol.py:ToolDefinition] — Metadata that describes a tool to the LLM (OpenAI function-calling format). ``raw_parameters`` carries a complete JSON-Schema object verbatim and takes precedence over ``parameters`` — used by adapter tools (e.g. MCP) whose upstream schemas are arbitrary JSON Schema that would be lossy to re-enco...
- `class ToolAlias()` [deeptutor/core/tool_protocol.py:ToolAlias] — Alternative tool name or sub-mode exposed in prompts.
- `class ToolPromptHints()` [deeptutor/core/tool_protocol.py:ToolPromptHints] — Prompt-level guidance describing when and how to use a tool.
- `class ToolEventProjection()` [deeptutor/core/tool_protocol.py:ToolEventProjection] — Server-owned public invocation details, separate from execution arguments. The runtime accepts this typed value only; a model-supplied JSON object cannot change trace visibility. Capabilities inject it beside private kwargs.
- `class ToolResult()` [deeptutor/core/tool_protocol.py:ToolResult] — Standardised return value from a tool execution. Attributes: content: Text returned to the LLM as the ``role=tool`` message body. sources: Citation rows surfaced through ``stream.sources``. metadata: Free-form payload — also used by the chat pipeline as a channel for structured UI hints (e.g. ``a...
- `class ToolEventSink(Protocol)` [deeptutor/core/tool_protocol.py:ToolEventSink] — Async callback used by tools to stream internal progress.
- `class ToolLookup(Protocol)` [deeptutor/core/tool_protocol.py:ToolLookup] — Read-only surface of a tool registry, as its consumers actually use it. Extracted so a *view* over the process registry — e.g. one that overlays a single user's external-provider tools on top of the shared ones — is a legal argument everywhere a registry is accepted, instead of something that onl...
- `get(self, name: str) -> 'BaseTool | None'` [deeptutor/core/tool_protocol.py:ToolLookup.get].
- `async execute(self, name: str, /, **kwargs: Any) -> Any` [deeptutor/core/tool_protocol.py:ToolLookup.execute].
- `class BaseTool(ABC)` [deeptutor/core/tool_protocol.py:BaseTool] — Abstract base for all tools. Subclasses must implement ``get_definition`` and ``execute``. ``deferred`` marks a tool for progressive disclosure: its schema is NOT included in the initial per-turn tool list. Instead, the system prompt carries a one-line entry per deferred tool and the model loads ...
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/core/tool_protocol.py:BaseTool.execute] — Run the tool with the given keyword arguments.
- `provider_identity(tool: Any) -> tuple[str, str]` [deeptutor/core/tool_protocol.py:provider_identity] — ``(kind, provider_id)`` for a tool from an external provider. Returns ``("", "")`` for a built-in. ``kind`` is ``"mcp"`` or ``"cli"``; ``provider_id`` names the specific server or app. Lives in this bottom layer because two very different consumers need the same answer: the deferred-tool manifest...
- `new_call_id(prefix: str='call') -> str` [deeptutor/core/trace.py:new_call_id] — Generate a short stable-enough id for one visible trace card.
- `build_trace_metadata(*, call_id: str, phase: str, label: str, call_kind: str, trace_id: str | None=None, trace_role: str | None=None, trace_group: str | None=None, trace_kind: str | None=None, **extra: Any) -> dict[str, Any]` [deeptutor/core/trace.py:build_trace_metadata].
- `derive_trace_metadata(base: dict[str, Any] | None=None, *, call_id: str | None=None, phase: str | None=None, label: str | None=None, call_kind: str | None=None, trace_id: str | None=None, trace_role: str | None=None, trace_group: str | None=None, trace_kind: str | None=None, **extra: Any) -> dict[str, Any]` [deeptutor/core/trace.py:derive_trace_metadata].
- `merge_trace_metadata(base: dict[str, Any] | None=None, extra: dict[str, Any] | None=None) -> dict[str, Any]` [deeptutor/core/trace.py:merge_trace_metadata].
- `class LLMSelection(BaseModel)` [deeptutor/core/turn_request.py:LLMSelection].
- `class OutgoingAttachment(BaseModel)` [deeptutor/core/turn_request.py:OutgoingAttachment].
- `class NotebookReference(BaseModel)` [deeptutor/core/turn_request.py:NotebookReference].
- `class BookReference(BaseModel)` [deeptutor/core/turn_request.py:BookReference].
- `class ReadingReference(BaseModel)` [deeptutor/core/turn_request.py:ReadingReference].
- `class ReadingViewport(BaseModel)` [deeptutor/core/turn_request.py:ReadingViewport].
- `class TimedMediaViewport(BaseModel)` [deeptutor/core/turn_request.py:TimedMediaViewport].
- `class MasteryCardAnswer(BaseModel)` [deeptutor/core/turn_request.py:MasteryCardAnswer] — An answer submitted from a mastery question card. The card outlives the turn that posed it — posing a question ends that turn — so the answer arrives as the next turn's message. This says which question the message is answering, letting the runtime commit it to the engine before the tutor's first...
- `class MasteryCardSkip(BaseModel)` [deeptutor/core/turn_request.py:MasteryCardSkip] — A question the learner dropped instead of answering. The same shape of problem as :class:`MasteryCardAnswer`: the card outlives the turn that posed it, so "not this one" also arrives as the next turn's message. Naming the question is what keeps the runtime from abandoning whatever happens to be o...
- `class TurnRequest(BaseModel)` [deeptutor/core/turn_request.py:TurnRequest] — Validated turn input; ``config`` contains capability options only. The model keeps the historical keyword construction style. Runtime-only keys nested in ``config`` are translated for one major version so older clients continue to work while receiving a deprecation warning.

### Request and stream value shapes

`[deeptutor/core/stream.py:StreamEvent]` serializes type/source/stage/content/metadata/session_id/turn_id/seq/timestamp. StreamEventType values are stage_start, stage_end, thinking, observation, content, tool_call, tool_result, progress, sources, result, error, session, session_meta, done and wait_for_input.

`[deeptutor/core/turn_request.py:TurnRequest]` rejects unknown fields. Typed attachments/references, selected tool/skill/MCP lists, source/workspace/mastery/reading identities and explicit runtime options accompany content/capability/session/config. `to_payload` uses exclude_unset=True to preserve omitted-vs-explicit-null semantics. Legacy runtime keys are removed from config, copied only when the new top-level key is absent, and trigger a deprecation warning. Empty per-conversation skills/MCP means inherit; nonempty selections narrow workspace grants. Reply override null follows account default.

`[deeptutor/core/context.py:UnifiedContext.extension]` rejects an empty namespace and returns a separate mutable extension dict. Typed runtime callbacks/provider history, interaction state and capability output stay separate from serializable compatibility metadata. ToolResult.model_message is request-local model context and must not be copied into events/durable metadata.

## Depends on / used by

No absolute `deeptutor.*` import outside this boundary is declared by the owned Python files; resource consumers are described in the overview.

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/_shared/tool_runtime.py](../../deeptutor/agents/_shared/tool_runtime.py), [deeptutor/agents/_shared/workspace_prompt.py](../../deeptutor/agents/_shared/workspace_prompt.py), [deeptutor/agents/chat/capability.py](../../deeptutor/agents/chat/capability.py), [deeptutor/agents/loop/agent_loop.py](../../deeptutor/agents/loop/agent_loop.py), [deeptutor/agents/loop/ask_user_drafts.py](../../deeptutor/agents/loop/ask_user_drafts.py), [deeptutor/agents/loop/pipeline.py](../../deeptutor/agents/loop/pipeline.py), [deeptutor/agents/loop/prompt_blocks.py](../../deeptutor/agents/loop/prompt_blocks.py), [deeptutor/agents/math_animator/agents/code_generator_agent.py](../../deeptutor/agents/math_animator/agents/code_generator_agent.py), [deeptutor/agents/math_animator/agents/concept_analysis_agent.py](../../deeptutor/agents/math_animator/agents/concept_analysis_agent.py), [deeptutor/agents/math_animator/agents/concept_design_agent.py](../../deeptutor/agents/math_animator/agents/concept_design_agent.py), [deeptutor/agents/math_animator/agents/summary_agent.py](../../deeptutor/agents/math_animator/agents/summary_agent.py), [deeptutor/agents/math_animator/agents/visual_review_agent.py](../../deeptutor/agents/math_animator/agents/visual_review_agent.py). 91 additional direct importers exist in this analyzed scope; this list is representative, not an ownership list.

## Invariants

`WorkspaceDocumentScope` is private turn runtime state. It carries the conversation ID, protected attachment IDs and size-and-content identities from PDF binding to the generic workspace tools.

- `enabled_tools=None` means unspecified; an empty list explicitly disables optional tools. `allowed_builtin_tools` independently filters automatic built-ins. [deeptutor/core/context.py:UnifiedContext]
- `WorkspaceRuntimeContext` physical paths are runtime-only and must not enter persisted/model/public data. Tool event projections are typed server-owned values rather than a model-supplied JSON policy. [deeptutor/core/context.py:WorkspaceRuntimeContext] [deeptutor/core/tool_protocol.py:ToolEventProjection]
- `ToolDefinition.raw_parameters` takes precedence over row parameters; array parameters get an items schema. A failed `ToolResult` still carries readable content, while pause/terminator metadata supplies separate control signals.
- Turn capabilities implement async `run(context, stream)` and publish through a minimal stream protocol; legacy `BaseCapability` lookup is deprecated. Reply language overrides are validated against the explicit supported list.

## Side Effects

- Core value construction creates timestamps/identifiers and request validation can issue compatibility warnings. The protocols themselves do not execute provider calls or persist turns.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/core/__init__.py deeptutor/core/assessment.py deeptutor/core/capability_protocol.py deeptutor/core/context.py deeptutor/core/errors.py deeptutor/core/response_languages.py deeptutor/core/stream.py deeptutor/core/tool_protocol.py deeptutor/core/trace.py deeptutor/core/turn_request.py`. These commands are documented, not executed here.
