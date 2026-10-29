# Connected subagent extension

## Overview

A KnowledgeCapability consults a selected local backend, partner or Partner Group with consult_subagent and then synthesizes its response through chat.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/subagent/__init__.py](../../deeptutor/capabilities/subagent/__init__.py) | Subagent capability — consult a user's live local agent (Claude Code / Codex). |
| [deeptutor/capabilities/subagent/binding.py](../../deeptutor/capabilities/subagent/binding.py) | Resolve which connected subagent (if any) the current turn targets. |
| [deeptutor/capabilities/subagent/capability.py](../../deeptutor/capabilities/subagent/capability.py) | Subagent loop capability — consult the user's live local agent as a delegate. |
| [deeptutor/capabilities/subagent/tools.py](../../deeptutor/capabilities/subagent/tools.py) | The ``consult_subagent`` tool — the seam between the chat loop and a live agent. |

## Interface

- `connection_for_turn(context: UnifiedContext) -> dict[str, str] | None` [deeptutor/capabilities/subagent/binding.py:connection_for_turn] — Return ``{"name", "kind", "cwd", "partner_id"}`` of the selected subagent, or ``None``.
- `subagent_refs(context: UnifiedContext) -> set[str]` [deeptutor/capabilities/subagent/binding.py:subagent_refs] — Return every selected KB ref that resolves to a connected subagent. A subagent "KB" is a delegate consulted via ``consult_subagent``, not a rag index — exclude these refs from the rag surface so a co-selected real KB stays reachable (issue #650) and the agent ref never appears as a rag choice.
- `class SubagentCapability(KnowledgeCapability)` [deeptutor/capabilities/subagent/capability.py:SubagentCapability] — Turn-scoped integration for a connected local subagent.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/subagent/capability.py:SubagentCapability.is_active].
- `owned_kbs(self, context: UnifiedContext) -> set[str]` [deeptutor/capabilities/subagent/capability.py:SubagentCapability.owned_kbs].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/subagent/capability.py:SubagentCapability.augment_kwargs].
- `class ConsultSubagentTool(BaseTool)` [deeptutor/capabilities/subagent/tools.py:ConsultSubagentTool] — Put one question to the connected subagent and stream its native run.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/subagent/tools.py:ConsultSubagentTool.execute].

### Loop-extension binding

Registry name `subagent`; [deeptutor/capabilities/subagent/capability.py:SubagentCapability]. Activation is implemented by [deeptutor/capabilities/subagent/capability.py:SubagentCapability.is_active]. Return expressions in that implementation: `connection_for_turn(context) is not None`.

Owned tool surface: `consult_subagent`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/subagent/capability.py](../../deeptutor/capabilities/subagent/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/subagent/binding.py](../../deeptutor/capabilities/subagent/binding.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/subagent/tools.py](../../deeptutor/capabilities/subagent/tools.py).
- `deeptutor.knowledge.kb_types`: `deeptutor.knowledge.kb_types`. Import evidence: [deeptutor/capabilities/subagent/binding.py](../../deeptutor/capabilities/subagent/binding.py).
- `deeptutor.multi_user.knowledge_access`: `deeptutor.multi_user.knowledge_access`. Import evidence: [deeptutor/capabilities/subagent/binding.py](../../deeptutor/capabilities/subagent/binding.py).
- `deeptutor.multi_user.partner_access`: `deeptutor.multi_user.partner_access`. Import evidence: [deeptutor/capabilities/subagent/binding.py](../../deeptutor/capabilities/subagent/binding.py).
- `deeptutor.services.partner_groups`: `deeptutor.services.partner_groups.manager`. Import evidence: [deeptutor/capabilities/subagent/binding.py](../../deeptutor/capabilities/subagent/binding.py).
- `deeptutor.services.subagent`: `deeptutor.services.subagent`, `deeptutor.services.subagent.config`, `deeptutor.services.subagent.sessions`, `deeptutor.services.subagent.base`, `deeptutor.services.subagent.images`, `deeptutor.services.subagent.partner_group`, `deeptutor.services.subagent.partner`. Import evidence: [deeptutor/capabilities/subagent/capability.py](../../deeptutor/capabilities/subagent/capability.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Connection/cwd/backend settings/budget/session continuity are injected server-side. The loop reserves budget+2 rounds; Partner Groups get one consult. Partner/Partner Group finish guard requires a consultation before answering. Images are forwarded only when the backend opts in.

## Side Effects

- Runs the selected backend or partner/group service, streams delegated events, persists backend session continuity and can materialize opted-in image attachments.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/subagent`. These commands are documented, not executed here.
