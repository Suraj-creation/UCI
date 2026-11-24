# Core platform and runtime

## Overview

Package contracts describe source boundaries, exact interfaces, invariants and effects. File inventories include nested source/prompt assets. The shared runtime executes admitted turns; standalone Book/Co-Writer and domain engines are consumed by API/CLI/services.

## Subdirectories & Boundaries

- [Application service and Python SDK](core-app.md) — 6 owned source/resource files.
- [Configuration compatibility surface](core-config.md) — 2 owned source/resource files.
- [Adapter-neutral core contracts](core-core.md) — 10 owned source/resource files.
- [Package entry points](core-entrypoints.md) — 4 owned source/resource files.
- [Completion event bus](core-events.md) — 2 owned source/resource files.
- [Status and metadata localization](core-i18n.md) — 3 owned source/resource files.
- [Logging adapters and usage statistics](core-logging.md) — 11 owned source/resource files.
- [Plugin manifests, lifecycle and worker boundary](core-plugins.md) — 12 owned source/resource files.
- [Bundled skills](core-skills.md) — 5 owned source/resource files.
- [Textbook structure generation](core-textbook_struct.md) — 4 owned source/resource files.
- [Shared document, JSON and network helpers](core-utils.md) — 11 owned source/resource files.
- [Runtime host and turn execution](runtime.md) — 20 owned source/resource files.
- [Agentic execution primitives](runtime-agentic.md) — 11 owned source/resource files.
- [Import-free capability bootstrap](runtime-bootstrap.md) — 2 owned source/resource files.
- [Distributed runtime coordination](runtime-coordination.md) — 8 owned source/resource files.
- [Scoped external tool providers](runtime-providers.md) — 6 owned source/resource files.
- [Tool and capability registries](runtime-registry.md) — 5 owned source/resource files.
- [Separately run workers](core-workers.md) — 8 owned source files (Slice 2, added 2026-11-15; the historical counts above are unchanged).

Cross-area boundaries: [core/runtime](core-platform-index.md), [agents/tools](agents-tools-index.md), [capabilities](capabilities-index.md), [domain](domain-index.md).

## Verification

All linked child files exist. Registry completeness and mount policy are consolidated in [builtin tools](tools-builtin.md), [shared agent policies](agents-_shared.md) and [capability registration/envelopes](capabilities-shared.md). Source inventories exclude ignored/generated/test trees and symlinks; static validation does not establish runtime test results.
