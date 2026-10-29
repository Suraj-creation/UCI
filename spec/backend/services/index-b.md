# Services: Resources, integration, and retrieval

## Overview

Resources, integration, and retrieval. These are package contracts; each source file has one Key files owner. Durable application/transport orchestration sits outside this service area, while the contracts record its service dependencies.

## Subdirectories & Boundaries

- [mcp](mcp.md) — MCP integrates deployment server configuration, connection lifecycle and deferred tools.
- [memory](memory.md) — `deeptutor/services/memory` is the three-layer, per-user long-term memory subsystem ([deeptutor/services/memory/__init__.py] docstring).
- [model_selection](model_selection.md) — `deeptutor/services/model_selection` provides **request-scoped LLM model switching without mutating settings** ([deeptutor/services/model_selection/__init__.py] docstring).
- [notebook](notebook.md) — The notebook manager is shared by CLI, API and turn runtime.
- [parsing](parsing.md) — The parsing bridge converts engine-specific document output into shared parsed records, blocks/assets and page/image evidence.
- [partner_groups](partner_groups.md) — Partner Groups persist shared discussions and coordinate participant turns through group membership/mention routing.
- [partners](partners.md) — Partner services own companion configuration/lifecycle, workspace/soul/session state and execution from IM/group messages.
- [persona](persona.md) — Personas are behavior/voice presets stored in PERSONA.md and injected before the first model request.
- [practice](practice.md) — Practice layers durable imports, optimistic reviews and spaced repetition over the existing question notebook DB.
- [prompt](prompt.md) — Prompt management centralizes YAML lookup, language fallback and caching.
- [rag-pipeline](rag-pipeline.md) — RAGService routes index/query/delete operations through a KB's bound provider.
- [rag-indexing](rag-indexing.md) — Indexing support converts source documents into engine-native inputs, preserves source evidence and controls publication/recovery.
- [rag-retrieval](rag-retrieval.md) — Retrieval support composes query rewriting, hybrid retrieval/reranking, engine clients and grounded source projection.
- [rag-storage](rag-storage.md) — RAG storage binds a KB to provider/embedding identity and selects compatible published index versions.

## Related service indexes

- [Services A](index-a.md).
- [Services C](index-c.md).

## Verification

All linked contracts exist. Owned Python file inventory and selectors are validated statically; application imports, providers and test suites were not executed. Test commands in individual contracts are proposed checks, not passing results.
