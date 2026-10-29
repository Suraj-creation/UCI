# Ask Questions

## Overview

A registered turn mode sets ask_questions_mode and starts chat with initial_tool_choice=ask_user. Its additive loop hook contributes the interview prompt and no additional owned tool names.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/ask_questions/__init__.py](../../deeptutor/capabilities/ask_questions/__init__.py) | Ask Questions capability exports. |
| [deeptutor/capabilities/ask_questions/capability.py](../../deeptutor/capabilities/ask_questions/capability.py) | Ask Questions capability — an explicit user-selected interview mode. |
| [deeptutor/capabilities/ask_questions/loop.py](../../deeptutor/capabilities/ask_questions/loop.py) | Chat-loop hooks for the Ask Questions capability. |
| [deeptutor/capabilities/ask_questions/prompts/en/system.md](../../deeptutor/capabilities/ask_questions/prompts/en/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/ask_questions/prompts/zh/system.md](../../deeptutor/capabilities/ask_questions/prompts/zh/system.md) | Localized prompt or instruction resource. |

## Interface

- `class AskQuestionsCapability(TurnCapability)` [deeptutor/capabilities/ask_questions/capability.py:AskQuestionsCapability] — Start the selected turn with a context-aware question card.
- `async run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None` [deeptutor/capabilities/ask_questions/capability.py:AskQuestionsCapability.run].
- `class AskQuestionsLoopCapability()` [deeptutor/capabilities/ask_questions/loop.py:AskQuestionsLoopCapability] — Contribute an adaptive questioning policy to the normal chat loop.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/ask_questions/loop.py:AskQuestionsLoopCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/ask_questions/loop.py:AskQuestionsLoopCapability.augment_kwargs].

### Registered turn contract

Name `ask_questions`; aliases `ask`; declared stages `responding`. Concrete implementation [deeptutor/capabilities/ask_questions/capability.py:AskQuestionsCapability].

Declared tools: `ask_user`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

### Loop-extension binding

Registry name `ask_questions`; [deeptutor/capabilities/ask_questions/loop.py:AskQuestionsLoopCapability]. Activation is implemented by [deeptutor/capabilities/ask_questions/loop.py:AskQuestionsLoopCapability.is_active]. Return expressions in that implementation: `bool(context.metadata.get('ask_questions_mode'))`.

Owned tool surface: `()`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.chat`: `deeptutor.agents.chat.agentic_pipeline`. Import evidence: [deeptutor/capabilities/ask_questions/capability.py](../../deeptutor/capabilities/ask_questions/capability.py).
- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/ask_questions/loop.py](../../deeptutor/capabilities/ask_questions/loop.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/capabilities/ask_questions/capability.py](../../deeptutor/capabilities/ask_questions/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/ask_questions/capability.py](../../deeptutor/capabilities/ask_questions/capability.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/capabilities/ask_questions/capability.py](../../deeptutor/capabilities/ask_questions/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/capabilities/ask_questions/capability.py](../../deeptutor/capabilities/ask_questions/capability.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- The initial forced tool selection applies to the first internal round of the selected turn, not the first turn in a session; later rounds use model-directed selection.

## Side Effects

- Pauses through the normal ask_user flow and resumes the same turn with the user’s answer.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/ask_questions`. These commands are documented, not executed here.
