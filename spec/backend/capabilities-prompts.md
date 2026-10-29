# Shared capability prompt assets

## Overview

Localized audio_overview and turn_status YAML packs supply status/model copy to capability consumers. Colocated per-capability prompt assets remain owned by their package contracts.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/prompts/en/audio_overview.yaml](../../deeptutor/capabilities/prompts/en/audio_overview.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/prompts/en/turn_status.yaml](../../deeptutor/capabilities/prompts/en/turn_status.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/prompts/zh/audio_overview.yaml](../../deeptutor/capabilities/prompts/zh/audio_overview.yaml) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/prompts/zh/turn_status.yaml](../../deeptutor/capabilities/prompts/zh/turn_status.yaml) | Localized prompt or instruction resource. |

## Interface

No callable Python interface is declared in this asset-only boundary. Consumers read the real resources linked above.

### Exact consuming interfaces

- [deeptutor/capabilities/audio_overview/capability.py:AudioOverviewCapability.run] loads the audio_overview system/instructions pack and uses StatusI18n for missing-KB/workspace messages.
- [deeptutor/i18n/status_i18n.py:StatusI18n] reads the pack’s `status` mapping and supplies fallback strings/formatting.
- [deeptutor/runtime/orchestrator.py:ChatOrchestrator.handle] reads turn_status.notices.capability_incomplete when a capability reports incomplete result.
- [deeptutor/services/prompt/manager.py:PromptManager.load_prompts] owns localized pack resolution.
- [deeptutor/services/prompt/lookup.py:prompt_text] resolves nested text paths for notices.

audio_overview requires source-grounded JSON `{title,segments:[{speaker,text,source_ids}]}`, alternating host/expert, 8–24 segments and under 90 spoken words per segment. These are prompt instructions; pipeline validation is separately owned by the audio-overview contract. turn_status supplies the capability-incomplete notice in English/Chinese.

## Depends on / used by

No absolute `deeptutor.*` import outside this boundary is declared by the owned Python files; resource consumers are described in the overview.

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Prompt filenames are not capability registrations. Turn registry descriptors and actual implementations determine names/stages.

## Side Effects

- Resource reads via PromptManager; no executable Python module is owned by this asset-only boundary.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/prompts`. These commands are documented, not executed here.
