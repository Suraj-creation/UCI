# Content, documentation, examples and runtime layout

## Overview

Structure-only runtime-data inventory and repository documentation/example assets. This contract distinguishes local data/ignored documents from source-owned persistence interfaces; no runtime content is used as architecture evidence.

## Key files

- `README.md`, `AGENTS.md`, root `SKILL.md` and `docs-for-user/` public guides.
- `docs/` local ignored documentation tree (listed, not treated as tracked product code).
- `examples/` runnable examples and their assets.
- `assets/` supporting images/readme translations/roster artifacts.
- `data/` immediate structure only; `data/user/` was not entered.

### Shipped example files

- `examples/plugins/learning_echo/pyproject.toml`.
- `examples/plugins/learning_echo/README.md`.
- `examples/plugins/learning_echo/learning_echo/__init__.py`.
- `examples/plugins/learning_echo/learning_echo/deeptutor.plugin.json`.
- `examples/plugins/learning_echo/learning_echo/worker.py`.
- `examples/plugins/learning_echo/learning_echo/frontend/app.js`.
- `examples/plugins/learning_echo/learning_echo/frontend/index.html`.
- `examples/plugins/learning_echo/learning_echo/frontend/page.json`.

## Interface

### data

- `data/cron/`.
- `data/knowledge_bases/`.
- `data/memory/`.
- `data/partners/`.
- `data/system/`.
- `data/user/`.
### docs

- `docs/guides/`.
- `docs/INDEXING_RECOVERY.md`.
- `docs/plugin-platform-rfc.md`.
- `docs/SCIENTIFIC_RESEARCH.md`.
- `docs/verification/`.
### docs-for-user

- `docs-for-user/AGENT_SETUP.md`.
- `docs-for-user/CONTAINERIZATION.md`.
- `docs-for-user/KNOWLEDGE_MIGRATION.md`.
- `docs-for-user/PRACTICE.md`.
- `docs-for-user/READING_EXTENSIONS.md`.
- `docs-for-user/REASONING_SAFETY_CHECKLIST.md`.
- `docs-for-user/remote-hermes-backend.md`.
- `docs-for-user/SECURITY_GUARD.md`.
- `docs-for-user/SOURCE_VISUALS.md`.
- `docs-for-user/VOICE_CONFIGURATION.md`.
- `docs-for-user/watching-workspace.md`.
- `docs-for-user/workspace-isolation-implementation.md`.
- `docs-for-user/workspace-resources-verification.md`.
- `docs-for-user/workspaces.md`.
### examples

- `examples/plugins/`.
- `[examples/plugins/learning_echo/learning_echo/worker.py:main]`: `main()`. 
- `[examples/plugins/learning_echo/learning_echo/worker.py:describe_tool]`: `describe_tool()`. 
- `[examples/plugins/learning_echo/learning_echo/worker.py:execute_tool]`: `execute_tool(arguments: dict[str, Any])`. 
- `[examples/plugins/learning_echo/learning_echo/worker.py:describe_capability]`: `describe_capability()`. 
- `[examples/plugins/learning_echo/learning_echo/worker.py:run_capability]`: `run_capability(context: dict[str, Any])`. 
- `[examples/plugins/learning_echo/learning_echo/worker.py:handle_http]`: `handle_http(http: dict[str, Any])`. 

The Learning Echo worker `[examples/plugins/learning_echo/learning_echo/worker.py:main]` reads one JSON stdin request and writes one JSON stdout response without importing host DeepTutor modules. It supports describe_tool/execute_tool/describe_capability/run_capability/handle_http. Tool execution rejects blank messages; capability execution emits a responding content event; HTTP handling returns a no-store echo envelope. Its frontend app.js writes the status DOM element in the restricted asset context. The example package initializer is a docstring-only marker.

## Depends on / used by

Examples import source application/domain/service interfaces; public guides describe install/setup/features. Runtime data locations are implemented by `[deeptutor/runtime/home.py:get_runtime_home]`, `[deeptutor/multi_user/paths.py:scope_for_user]`, `[deeptutor/services/path_service.py:PathService]` and workspace/session stores, not inferred from directory contents.

## Invariants

Directory entries establish structure, not live configuration or resource counts. `.gitignore` excludes data and local docs; explicit handoff scope permits their structure/documentation inventory while still forbidding private user content. Runtime user/credential/secret content is excluded. There is no separate tracked website application in the selected root/package manifests; web/ owns the frontend and public website links in repository prose are external references rather than local service evidence.

## Side Effects

None from listing metadata. Executing examples can call providers, create content and write output, according to their source implementations; none was run.

## Verification

Immediate data/docs entries and public documentation/example names were checked on disk. Example Python definitions were parsed without execution. The data/user subtree and local .env were not read. Source-based storage ownership is linked through its actual implementations.
