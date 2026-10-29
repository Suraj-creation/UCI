# Import-free capability bootstrap

## Overview

BuiltinCapabilitySpec pairs a class path with static manifest metadata. Bootstrap describes built-in turn capabilities without importing their pipelines; the turn registry constructs the concrete class lazily.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/runtime/bootstrap/__init__.py](../../deeptutor/runtime/bootstrap/__init__.py) | Runtime bootstrap metadata for built-in capabilities. |
| [deeptutor/runtime/bootstrap/builtin_capabilities.py](../../deeptutor/runtime/bootstrap/builtin_capabilities.py) | Import-free descriptors for built-in turn capabilities. |

## Interface

- `class BuiltinCapabilitySpec()` [deeptutor/runtime/bootstrap/builtin_capabilities.py:BuiltinCapabilitySpec].

### Catalog boundary anchors

- [deeptutor/runtime/bootstrap/builtin_capabilities.py:BUILTIN_CAPABILITY_CLASSES] maps names to implementation paths.
- [deeptutor/runtime/bootstrap/builtin_capabilities.py:BUILTIN_CAPABILITY_SPECS] supplies import-free manifest descriptors.
- [deeptutor/runtime/bootstrap/builtin_capabilities.py:_manifest] constructs manifest values.
- [deeptutor/runtime/registry/capability_registry.py:CapabilityRegistry.load_builtins] registers lazy factory closures with matching request config models.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/runtime/bootstrap/builtin_capabilities.py](../../deeptutor/runtime/bootstrap/builtin_capabilities.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/runtime/registry/capability_registry.py](../../deeptutor/runtime/registry/capability_registry.py).

## Invariants

- The descriptor name, class path and manifest must stay synchronized with concrete capability classes and request config models. The full registration table is in [capabilities shared](capabilities-shared.md).

## Side Effects

- Constructs descriptor/manifest values; concrete imports occur when a registry factory is invoked.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/runtime/bootstrap`. These commands are documented, not executed here.
