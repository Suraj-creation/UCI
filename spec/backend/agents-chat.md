# Chat capability

## Overview

ChatCapability is the default registered turn capability. AgenticChatPipeline is a thin subclass/re-export of the generic AgenticLoopPipeline; it chooses chat’s prompt profile rather than duplicating the loop.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/chat/__init__.py](../../deeptutor/agents/chat/__init__.py) | Chat's binding of the agent loop. |
| [deeptutor/agents/chat/agentic_pipeline.py](../../deeptutor/agents/chat/agentic_pipeline.py) | Chat's binding of the agent loop. |
| [deeptutor/agents/chat/capability.py](../../deeptutor/agents/chat/capability.py) | Agentic chat capability. |
| [deeptutor/agents/chat/prompts/en/agentic_chat.yaml](../../deeptutor/agents/chat/prompts/en/agentic_chat.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/chat/prompts/en/chat_agent.yaml](../../deeptutor/agents/chat/prompts/en/chat_agent.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/chat/prompts/zh/agentic_chat.yaml](../../deeptutor/agents/chat/prompts/zh/agentic_chat.yaml) | Localized prompt or instruction resource. |
| [deeptutor/agents/chat/prompts/zh/chat_agent.yaml](../../deeptutor/agents/chat/prompts/zh/chat_agent.yaml) | Localized prompt or instruction resource. |

## Interface

- `class AgenticChatPipeline(AgenticLoopPipeline)` [deeptutor/agents/chat/agentic_pipeline.py:AgenticChatPipeline] — Run a chat turn as one exploring agent loop.
- `class ChatCapability(TurnCapability)` [deeptutor/agents/chat/capability.py:ChatCapability].
- `async run(self, context: UnifiedContext, stream: StreamBus) -> None` [deeptutor/agents/chat/capability.py:ChatCapability.run].

### Registered turn contract

Name `chat`; aliases `chat`; declared stages `exploring` → `responding`. Concrete implementation [deeptutor/agents/chat/capability.py:ChatCapability].

Declared tools: `brainstorm`, `web_search`, `paper_search`, `zotero_search`, `reason`, `geogebra_analysis`, `imagegen`, `videogen`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

### Shared implementation anchors

- [deeptutor/agents/chat/agentic_pipeline.py:CHAT_OPTIONAL_TOOLS] aliases the generic host’s optional whitelist.
- [deeptutor/agents/loop/pipeline.py:AgenticLoopPipeline.run] assembles and invokes the concrete loop; [deeptutor/agents/loop/agent_loop.py:AgentLoop.run] owns the result envelope.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.loop`: `deeptutor.agents.loop.pipeline`. Import evidence: [deeptutor/agents/chat/agentic_pipeline.py](../../deeptutor/agents/chat/agentic_pipeline.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/agents/chat/capability.py](../../deeptutor/agents/chat/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/agents/chat/capability.py](../../deeptutor/agents/chat/capability.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/agents/chat/capability.py](../../deeptutor/agents/chat/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/agents/chat/capability.py](../../deeptutor/agents/chat/capability.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py), [deeptutor/capabilities/ask_questions/capability.py](../../deeptutor/capabilities/ask_questions/capability.py), [deeptutor/capabilities/course_study/mode.py](../../deeptutor/capabilities/course_study/mode.py), [deeptutor/capabilities/reading/mode.py](../../deeptutor/capabilities/reading/mode.py), [deeptutor/capabilities/solve/capability.py](../../deeptutor/capabilities/solve/capability.py).

## Invariants

- The manifest advertises `exploring`, `responding`; concrete generic loop defaults use the `responding` event stage. Its optional tools are the authoritative user-toggleable set.

## Side Effects

- Delegates to AgenticLoopPipeline and therefore performs its model/tool/stream effects.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/chat`. These commands are documented, not executed here.
