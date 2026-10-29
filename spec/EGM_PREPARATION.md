# DeepTutor EGM preparation plan

Prepared: 2026-10-29 (Asia/Calcutta). Repository: `C:\Users\Govin\Desktop\deeptutor\DeepTutor`. Source HEAD: `a31d82624c27d75f4e771d4fcb78dce16470b383`.

## Status and approved depth

**Historical preparation baseline; execution completed on 2026-10-29 at the user's subsequent request. Package-level analysis depth selected by the user.** The user's selection answers the EGM large-scope approval gate for this bounded package scope; do not ask the same scope question again. The preparation itself did not finish the specification. The completed execution is now recorded in [the blueprint](README.md), [file manifest](FILE_MANIFEST.md) and [verification report](VERIFICATION_REPORT.md); application tests were not run.

The [original handoff](CODEX_HANDOFF.md) supplies the eventual documentation requirements. This plan records setup, scope, evidence anchors, and execution gates. The [package inventory](EGM_PACKAGE_SCOPE.md) names planned outputs. The [existing-contract audit](EGM_EXISTING_AUDIT.md) records the current 17-contract baseline and repair queue.

## EGM setup used

The local EGM 0.1.0 bundle is present at `C:\Users\Govin\.claude\plugins\cache\egm\egm\0.1.0`. Read during preparation:

- `skills/egm-bootstrap/SKILL.md`.
- `skills/egm-bootstrap/references/templates.md`.
- `docs/codex.md`.
- `agents/bootstrap_orchestrator.md` and `agents/codebase_details.md`.

No clone or plugin installation was needed. The bundle was invoked by reading its local instructions; this does not establish native Codex plugin registration. Native fresh-context scouts are available and were used with `fork_turns: "none"`. Both received read-only instructions, the repository path, standards/persona paths, and a bounded reading assignment. They did not receive conversation history. This is instruction-based write restriction, not an enforced read-only filesystem sandbox.

## Package-level contract depth

Document each package's architectural role, exported/caller-facing interfaces, input/output and protocol shapes, explicit invariants, failure behavior, side effects, lifecycle ownership, and dependencies/consumers. Include exact code evidence for every interface claim. Trace all boundary-critical paths even when they cross packages.

Use one contract per package, with the explicit splits in the inventory for runtime, RAG, LLM, session, chat components, and web/lib. Internal function-by-function narration is outside this depth. Completeness requirements for routes, CLI commands, registries/toggles, channel adapters, and storage/protocol boundaries still apply in full.

Every component contract must contain these headings:

1. `## Overview`.
2. `## Key files` (each covered source file has an owner).
3. `## Interface`.
4. `## Depends on / used by`.
5. `## Invariants`.
6. `## Side Effects`.
7. `## Verification`, as the final nonempty section.

Use exact repository-relative selectors such as `[deeptutor/app/service.py:TurnApplicationService]`. Split grouped selectors into separate citations. Put “default export” in prose rather than inside the selector. Real symbol identity matters; an import, alias, or re-export must identify its owning implementation. Write `None` when the code has no explicit invariant or side effect. If source could not be read, report an evidence gap; do not substitute `None` for unknown behavior.

Area indexes use the EGM intermediate blueprint structure. The final root uses the Hay template: System Overview, Subdirectories & System Boundaries, Global Invariants, Global Side Effects, and System Verification. Preserve existing notes and source-grounded content when repairing contracts.

## Global constraints

- Write final documentation only under `spec/`; do not modify functional source or project configuration.
- Do not run `git add` or `git commit`.
- Do not read local `.env`, secret/credential contents, or `data/user/**`.
- Public `.env.example` may be processed for variable NAMES only; never echo or copy values.
- Treat runtime data as directory structure only. Do not enter `data/user/`.
- Ignore test implementations during package analysis. Test-layout/configuration work may list test files and read runner/config infrastructure; test presence does not establish behavioral coverage.
- Exclude symlinks, dependencies, caches, build output, and ignored/generated assets. Preserve manifests and explicitly requested prompt/skill/docs assets.
- Put temporary worker status/logs outside the repository in unique worker directories; do not mix temporary state into `spec/`.
- Use bounded workers matching available concurrency. The large-scope choice is not authorization for an unlimited swarm or work outside the package inventory.

Baseline Git status had untracked `spec/` and an unrelated untracked `azure-openai-setup.json`. The latter was not opened or changed. Existing contracts are untracked, so a clean tracked diff alone does not verify their preservation.

## Preparation completed

- [x] Read the handoff, AGENTS instructions, EGM bootstrap/template/Codex integration, and relevant manifests.
- [x] Discover packages with breadth-first metadata scanning and Git-ignore filtering.
- [x] Inspect Python/frontend verification configuration and test-target existence without executing application checks.
- [x] Fully read all 17 existing contracts through a fresh scout; inspect required headings and final Verification sections.
- [x] Spot-check source symbols for every existing contract, at least five where available; include dependency symbols for the two smaller packages.
- [x] Obtain a second fresh scout's source-grounded boundary guidance.
- [x] Save the bounded inventory, audit, and execution plan.

None of the 17 contracts is truncated. Nine web contracts need `Key files`; six also need a `Depends on / used by` heading. The book contract has a confirmed class-name typo. These are recorded repairs, not changes applied during preparation.

## Execution tasks

### 1. Repair and normalize the baseline

**Modify:** the 17 existing contracts listed in the audit, only where an identified issue or source review requires it.

- [x] Reread each contract and its source package; preserve valid developer notes.
- [x] Correct `BookGenerator.generate` to source-backed `BlockGenerator.generate` and check the surrounding statement.
- [x] Add missing Key files and dependency/consumer headings in web contracts, using current definitions/imports.
- [x] Expand abbreviated source paths and split grouped/default-export citations.
- [x] Remove the speculative fallback wording in cli_apps verification after confirming the actual test path.
- [x] Read each repaired file in full and validate source selectors and relative links.

Acceptance: no truncated file; all seven headings; all cited source paths/symbols real; proposed commands reference existing configuration/targets. No application test-pass claim.

### 2. Extract platform, agents, registries, and capabilities

**Create:** the core/runtime, agents/tools, and capabilities contracts/indexes named in the inventory.

- [x] Inventory exports and definitions, then read implementations/imports, not names alone.
- [x] Document `deeptutor/app/` as the current SDK/application package; identify compatibility re-exports.
- [x] Extract every built-in registration and both configurable and user-toggleable tool surfaces from code.
- [x] Trace `ToolMountFlags` and actual tool-composition branches; explain how user flags interact with context/capability gates.
- [x] Extract built-in capability class paths, registration/loading, aliases, stages, result envelopes, and prompt localization from implementations.
- [x] Read source chunks of about 1,500 lines at definition boundaries using fresh scouts; include imports/definition lists in each chunk assignment. Keep scouts read-only and let the parent write contracts.
- [x] Verify each package, then write its area index after its children exist.

Acceptance: registry and toggle tables reconcile with their literal definitions and loader/mount logic. No route, stage, or tool is inferred from a directory name.

### 3. Extract durable turns, LLM, services, and domain

**Create/review:** all service and domain outputs in the inventory; write the three service indexes and domain index last.

- [x] Trace durable turn admission, idempotency, event ordering/cursors, completion/failure/cancellation, reconnect/replay, per-user/workspace identity, and coordinator/store ownership across application/runtime/session packages.
- [x] Trace LLM resolution, provider-specific request/stream conversion, error mapping/retry, usage accounting, traffic control, and cache effects.
- [x] Assign every RAG pipeline and support module to pipeline/indexing/retrieval/storage ownership. Read actual provider binding, embedding compatibility, persistence, fallback, and recovery branches.
- [x] Trace remaining service interfaces and domain data ownership from actual callers.
- [x] Enumerate every Partner/IM adapter and its authentication, lifecycle, delivery, and storage boundaries without reading stored messages or credentials.
- [x] Fully verify package contracts before indexing them.

Acceptance: every selected service/domain file has an owner; cross-package flow claims agree on signatures, events, storage, and asynchronous boundaries.

### 4. Extract API routes, auth, and lifespan

**Create:** API and multi-user outputs in the inventory.

- [x] Read every router declaration, `include_router` call/prefix/dependency, direct `app` registration, and static mount.
- [x] Include dynamic `add_api_route` loops, especially plugin catch-all dispatch, and distinguish declared dispatch paths from plugin-specific routes.
- [x] Build the complete table with method/protocol, final mounted path, handler selector, and effective auth/authorization. Trace router dependencies, handler dependencies, middleware, in-handler checks, and token mechanisms separately.
- [x] Distinguish public/auth/admin/device-token/resource-owner rules, auth-disabled modes, and learning-surface guards. Never label an entire router public because its mount has no dependency.
- [x] Read lifespan startup, readiness transitions, background tasks/leadership, and reverse shutdown/error cleanup in execution order.
- [x] Compare extracted route identities against registrations and frontend schema artifacts without importing/running the server.

Acceptance: every explicit HTTP/WebSocket endpoint is accounted for; full path composition and security decisions cite their actual definitions. Automatic framework documentation routes and static mounts are classified separately.

### 5. Extract web contracts and mobile evidence

**Create/review:** components, application/features, lib/tooling, test-layout, and mobile outputs in the inventory.

- [x] Read every Next route page, layout, redirect, API handler, and proxy branch. Create the complete URL/page/purpose map, handling route groups and dynamic/catch-all segments correctly.
- [x] Document frontend domain/store/transport boundaries and the durable WebSocket client/server protocol together with Task 3/4 evidence.
- [x] Allocate all 205 lib files to explicit subjects using exports/imports, keeping every file owned exactly once.
- [x] Document providers/contexts/hooks, schema/generated contract roles, localization, vendor code, public assets, and real package scripts.
- [x] Search tracked source/manifests for native mobile implementations/dependencies before making an absence claim; scope that claim to this repository snapshot. Cite responsive/viewport implementation and named Playwright mobile projects.
- [x] Verify component interfaces against code; distinguish presentation conventions from enforced invariants.

Acceptance: all routes and 205 lib files reconcile to source inventories; protocol names match backend contracts; mobile claims include positive responsive evidence and the bounded absence search.

### 6. Extract CLI, packaging, infrastructure, and test layout

**Create:** cli-infra and test-layout outputs in the inventory.

- [x] Read CLI mount declarations, nested `add_typer`, decorators, callbacks, inferred names, aliases, flags, and exit/error handling. Enumerate every exposed command path, not just root groups.
- [x] Read packaging manifests, entry points, optional extras, shipped web assets, and root SKILL instructions.
- [x] Read both Dockerfiles, five compose variants, and all four workflows; extract exact triggers/jobs and runtime dependencies.
- [x] Read root tooling/scripts, Python import contracts, frontend dependency rules, requirements, and pre-commit behavior.
- [x] Extract only public environment-template variable names; inspect data structure and docs/examples without private content.
- [x] Record backend/frontend test layout, markers, runners, external-service requirements, and meaningful verification targets without executing test implementations.

Acceptance: complete CLI command and workflow tables; every entry point/extra and documented command is present in its actual manifest.

### 7. Compile the root blueprint and verify all documentation

**Create:** `spec/README.md` only after child contracts/indexes exist. **Optional create:** `spec/DRIFT_REPORT.md` if a full drift review is performed.

- [x] Link every area index; indexes link every contract, using relative links only to existing targets.
- [x] Build the source-grounded architecture diagram and the chat-turn, indexing/RAG, and Partners/IM end-to-end flows from verified children.
- [x] Include backend/frontend/website/mobile/CLI/infra coverage, import-layer rules, global invariants, and actual shared side effects. Verify runtime-settings path/environment behavior from source.
- [x] Explicitly read every created/modified document in full. Check headings, table column consistency, closed fences, and relative targets.
- [x] Resolve every Interface selector against its source file; use at least five symbol spot-checks per contract (all local symbols for smaller packages), and separately verify every enumerated route, command, registry value, enum/table, and boundary invariant.
- [x] Report unresolved evidence, coverage omissions, failed reads, and any discrepancies. A symbol-presence check is not behavioral drift verification.
- [x] Compare tracked/untracked status and content hashes with the execution baseline; ensure only authorized spec files changed and no staging/commits occurred.

Acceptance: no broken links or invented selectors; no unowned source files within selected packages; every exhaustive table reconciled; gaps explicitly reported. A full drift report is outside the preparation result and must not be implied by this audit.

## Verification commands discovered

These commands are documented from manifests/configuration, **not run during preparation**. Prefer package-specific existing targets during a later application verification run. Application execution can create runtime/cache data; keep it separate from a source-reading-only documentation pass.

| Working directory | Command | Evidence |
| --- | --- | --- |
| Repository root | `python -m pytest` | `pyproject.toml` → `tool.pytest.ini_options`; test roots `tests` and `deeptutor/learning/tests` |
| Repository root | `lint-imports` | `.importlinter` forbidden-import contracts; confirm installed command availability before execution |
| `web/` | `npm run contracts:check` | `web/package.json:scripts.contracts:check` |
| `web/` | `npm run architecture:check` | `web/package.json:scripts.architecture:check`, `web/.dependency-cruiser.cjs` |
| `web/` | `npm run typecheck` | `web/package.json:scripts.typecheck`, `web/scripts/typecheck.mjs` |
| `web/` | `npm run test:node`, `npm run test:unit` | `web/package.json:scripts` |
| `web/` | `npm run lint`, `npm run i18n:check` | `web/package.json:scripts` |
| `web/` | `npm run audit` | `web/playwright.config.ts` → `ui-audit`; requires reachable app |
| `web/` | `npm run test:e2e:critical`, `npm run test:e2e:multi-worker` | `web/package.json:scripts`, Playwright named projects; requires configured running services |

The two package manifests were parsed/read. No dependencies were installed, no application processes were started, no tests/builds were run, and no runtime settings were opened or changed. Do not import the backend API or run its Python contract exporter during this read-only preparation: `render_contracts` imports the API module, whose initialization can write runtime state. The frontend `contracts:check` command shown above instead checks local frontend schema/generated files through its Node script.

## Execution outcome

The subsequent user-authorized execution produced the package contracts, exhaustive route/command/registry/model tables, area indexes, root blueprint, source-backed static behavior verification and scoped drift report. The original17 contracts were repaired while preserving valid notes; source and Git index/HEAD were unchanged. The checkboxes above refer to static source/documentation work, not execution of the suggested application tests. Verification combines complete source AST/declaration and ownership analysis with targeted implementation/independent behavioral review; it is not exhaustive manual line-by-line proof of every implementation branch. Current counts and remaining runtime-verification limits are in [VERIFICATION_REPORT](VERIFICATION_REPORT.md).

