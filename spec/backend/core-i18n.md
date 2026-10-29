# Status and metadata localization

## Overview

StatusI18n resolves localized status copy through PromptManager; metadata helpers expose localized capability/tool descriptions for UI surfaces.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/i18n/__init__.py](../../deeptutor/i18n/__init__.py) | Localization helpers. |
| [deeptutor/i18n/metadata_i18n.py](../../deeptutor/i18n/metadata_i18n.py) | Localized display metadata for built-in tools and capabilities. |
| [deeptutor/i18n/status_i18n.py](../../deeptutor/i18n/status_i18n.py) | Shared i18n helper for capability status / UI strings. |

## Interface

- `capability_description_i18n(name: str, fallback: str='') -> dict[str, str]` [deeptutor/i18n/metadata_i18n.py:capability_description_i18n].
- `tool_description_i18n(name: str, fallback: str='') -> dict[str, str]` [deeptutor/i18n/metadata_i18n.py:tool_description_i18n].
- `localized_description(values: dict[str, str], language: str) -> str` [deeptutor/i18n/metadata_i18n.py:localized_description].
- `class StatusI18n()` [deeptutor/i18n/status_i18n.py:StatusI18n] — Per-capability localized status-string lookup. Construct once at the top of ``run()`` with the prompt ``module`` (the owning agent package, e.g. ``"question"``), the status file ``name``, and ``context.language``; then call ``t(key, default, **kwargs)`` wherever a hardcoded English string was pre...

### Supporting local interfaces

- Additional local boundary: [deeptutor/i18n/status_i18n.py:StatusI18n.__init__] — `__init__(self, name: str, language: str, *, module: str) -> None`.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.services.prompt`: `deeptutor.services.prompt`. Import evidence: [deeptutor/i18n/status_i18n.py](../../deeptutor/i18n/status_i18n.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/agents/math_animator/capability.py](../../deeptutor/agents/math_animator/capability.py), [deeptutor/agents/question/capability.py](../../deeptutor/agents/question/capability.py), [deeptutor/agents/visualize/capability.py](../../deeptutor/agents/visualize/capability.py), [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py), [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).

## Invariants

- Status lookups fall back to the provided default when no nonempty string is found; formatting errors preserve the unformatted text. PromptManager is imported lazily to avoid a bootstrap cycle. [deeptutor/i18n/status_i18n.py:StatusI18n]

## Side Effects

- Reads prompt resources through the prompt service and constructs in-memory mappings.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/i18n/__init__.py deeptutor/i18n/metadata_i18n.py deeptutor/i18n/status_i18n.py`. These commands are documented, not executed here.
