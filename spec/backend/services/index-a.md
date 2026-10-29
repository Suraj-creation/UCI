# Services: Catalog, configuration, and model execution

## Overview

Catalog, configuration, and model execution. These are package contracts; each source file has one Key files owner. Durable application/transport orchestration sits outside this service area, while the contracts record its service dependencies.

## Subdirectories & Boundaries

- [cli_apps](cli_apps.md) — Lets an administrator install third-party command-line tools (a vendored snapshot of the CLI-Anything registries) and lets the chat agent call them as *deferred tools* (`cli_<app id>`).
- [codex_auth](codex_auth.md) — Independent Codex OAuth coordinates owner-private login/callback/storage, token refresh, account/model discovery and managed catalog reconciliation.
- [config](config.md) — Configuration separates canonical JSON runtime settings/model catalog from agent/pipeline YAML budgets.
- [cron](cron.md) — The scheduler separates shared durable jobs from a leader-owned in-process timer.
- [embedding](embedding.md) — Normalized embedding configuration and adapter dispatch serve text and multimodal retrieval.
- [github_source](github_source.md) — GitHub KB synchronization downloads repository Markdown into KB raw trees through REST.
- [imagegen](imagegen.md) — Text-to-image generation resolves an active model-catalog profile and dispatches a stateless adapter.
- [learning_journal](learning_journal.md) — The learning journal stores soft teaching continuity: a mission, latest session handoff and durable learning records.
- [llm](llm.md) — The public LLM service resolves catalog/scoped configuration, builds a unified client and dispatches complete/stream calls to a selected provider runtime.
- [llm-providers](llm-providers.md) — Provider runtimes convert the common messages/tools/reasoning/usage model to concrete APIs.
- [llm-streaming-usage](llm-streaming-usage.md) — Streaming preserves text/reasoning boundaries while transport-level accounting measures every provider attempt before coalescing.

## Related service indexes

- [Services B](index-b.md).
- [Services C](index-c.md).

## Verification

All linked contracts exist. Owned Python file inventory and selectors are validated statically; application imports, providers and test suites were not executed. Test commands in individual contracts are proposed checks, not passing results.
