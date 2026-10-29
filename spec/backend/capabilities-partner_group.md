# Partner Group extension

## Overview

An additive extension contributes invoke_other for a partner discussion participant, with system and invocation prompt assets.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/partner_group/__init__.py](../../deeptutor/capabilities/partner_group/__init__.py) | Group-only collaboration protocol for Partner turns. |
| [deeptutor/capabilities/partner_group/capability.py](../../deeptutor/capabilities/partner_group/capability.py) | Additive chat capability for user-approved Partner-to-Partner questions. |
| [deeptutor/capabilities/partner_group/prompts/en/invoke_other.md](../../deeptutor/capabilities/partner_group/prompts/en/invoke_other.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/partner_group/prompts/en/system.md](../../deeptutor/capabilities/partner_group/prompts/en/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/partner_group/prompts/zh/invoke_other.md](../../deeptutor/capabilities/partner_group/prompts/zh/invoke_other.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/partner_group/prompts/zh/system.md](../../deeptutor/capabilities/partner_group/prompts/zh/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/partner_group/tools.py](../../deeptutor/capabilities/partner_group/tools.py) | Tool that records, but never executes, a Partner-to-Partner proposal. |

## Interface

- `class PartnerGroupCapability()` [deeptutor/capabilities/partner_group/capability.py:PartnerGroupCapability] — Enforce the public-answer protocol for every Partner Group turn. First-hop turns may additionally register one invocation proposal. Invoked replies keep the same answer cleanup and identity constraints, while the tool itself remains the final guard against creating a second hop.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/partner_group/capability.py:PartnerGroupCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/partner_group/capability.py:PartnerGroupCapability.augment_kwargs].
- `class InvokeOtherTool(BaseTool)` [deeptutor/capabilities/partner_group/tools.py:InvokeOtherTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/partner_group/tools.py:InvokeOtherTool.execute].

### Loop-extension binding

Registry name `partner_group`; [deeptutor/capabilities/partner_group/capability.py:PartnerGroupCapability]. Activation is implemented by [deeptutor/capabilities/partner_group/capability.py:PartnerGroupCapability.is_active]. Return expressions in that implementation: `isinstance(group, dict)`.

Owned tool surface: `invoke_other`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/partner_group/capability.py](../../deeptutor/capabilities/partner_group/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/partner_group/capability.py](../../deeptutor/capabilities/partner_group/capability.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/partner_group/tools.py](../../deeptutor/capabilities/partner_group/tools.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Discussion/group participant identity and turn budget come from the server-owned context. Invocation output is treated as a discussion contribution and the extension controls final answer publication through its hooks.

## Side Effects

- Invokes another permitted participant through partner-group services, streams discussion events and updates turn-scoped contribution state.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/partner_group`. These commands are documented, not executed here.
