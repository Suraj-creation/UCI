# Partner authoring extension

## Overview

An additive authoring extension helps construct a partner proposal with a dedicated propose_partner tool and localized system/heuristic playbooks.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/partner_authoring/__init__.py](../../deeptutor/capabilities/partner_authoring/__init__.py) | Chat-native Partner authoring capability. |
| [deeptutor/capabilities/partner_authoring/binding.py](../../deeptutor/capabilities/partner_authoring/binding.py) | Objective intent gate for chat-native Partner profile authoring. |
| [deeptutor/capabilities/partner_authoring/capability.py](../../deeptutor/capabilities/partner_authoring/capability.py) | Additive chat capability that turns a request into a reviewable Partner draft. |
| [deeptutor/capabilities/partner_authoring/prompts/en/heuristic.md](../../deeptutor/capabilities/partner_authoring/prompts/en/heuristic.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/partner_authoring/prompts/en/system.md](../../deeptutor/capabilities/partner_authoring/prompts/en/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/partner_authoring/prompts/zh/heuristic.md](../../deeptutor/capabilities/partner_authoring/prompts/zh/heuristic.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/partner_authoring/prompts/zh/system.md](../../deeptutor/capabilities/partner_authoring/prompts/zh/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/partner_authoring/tools.py](../../deeptutor/capabilities/partner_authoring/tools.py) | Tool that publishes a complete, editable Partner profile draft. |

## Interface

- `partner_authoring_trigger(context: UnifiedContext) -> str | None` [deeptutor/capabilities/partner_authoring/binding.py:partner_authoring_trigger] — Why this turn is in the authoring flow, or ``None`` when it is not. ``explicit`` means the user selected the capability; ``heuristic`` means only the keyword gate matched, which is a guess about the words they typed.
- `is_partner_authoring_turn(context: UnifiedContext) -> bool` [deeptutor/capabilities/partner_authoring/binding.py:is_partner_authoring_turn].
- `class PartnerAuthoringCapability()` [deeptutor/capabilities/partner_authoring/capability.py:PartnerAuthoringCapability].
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/partner_authoring/capability.py:PartnerAuthoringCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/partner_authoring/capability.py:PartnerAuthoringCapability.augment_kwargs].
- `class ProposePartnerTool(BaseTool)` [deeptutor/capabilities/partner_authoring/tools.py:ProposePartnerTool].
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/partner_authoring/tools.py:ProposePartnerTool.execute].

### Loop-extension binding

Registry name `partner_authoring`; [deeptutor/capabilities/partner_authoring/capability.py:PartnerAuthoringCapability]. Activation is implemented by [deeptutor/capabilities/partner_authoring/capability.py:PartnerAuthoringCapability.is_active]. Return expressions in that implementation: `is_partner_authoring_turn(context)`.

Owned tool surface: `propose_partner`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/partner_authoring/capability.py](../../deeptutor/capabilities/partner_authoring/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/partner_authoring/binding.py](../../deeptutor/capabilities/partner_authoring/binding.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/partner_authoring/tools.py](../../deeptutor/capabilities/partner_authoring/tools.py).
- `deeptutor.services.partners`: `deeptutor.services.partners.drafts`. Import evidence: [deeptutor/capabilities/partner_authoring/tools.py](../../deeptutor/capabilities/partner_authoring/tools.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Server-owned binding and tool arguments constrain proposal context; proposing a partner is distinct from configuring arbitrary channel credentials.

## Side Effects

- Reads partner/persona/knowledge/skill options through services and emits a structured proposal for its consumer.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/partner_authoring`. These commands are documented, not executed here.
