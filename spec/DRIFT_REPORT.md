# EGM source/document drift report

Snapshot: 2026-10-29, HEAD `a31d82624c27d75f4e771d4fcb78dce16470b383`. Method: EGM bootstrap contract consistency against local source, with complete declaration/link/ownership scans and independent targeted boundary review. This report lists differences and their disposition; it does not imply exhaustive raw-body or runtime equivalence. [Verification scope/limits](VERIFICATION_REPORT.md) and [all contracts](FILE_MANIFEST.md).

## Historical handoff and repository prose

- AGENTS.md names deeptutor/app.py; the actual SDK is the app package/facade. New contracts use the implementation path. Source prose is unchanged.
- AGENTS.md and root SKILL.md list seven toggles and omit zotero_search; the literal source tuple has eight. New tables preserve the actual tuple.
- AGENTS.md points at capabilities/_shared.py for the result helper; the actual shared implementation is agents/_shared/capability_result.py.
- The question manifest describes ideation/generation, while its pipeline emits exploring/planning/quizzing. Both are recorded in the question contract rather than silently treating metadata as the execution trace.
- MarginNote router prose says main mounts its session _auth; actual main mount is ungated and session dependencies are on management handlers, while sync/heartbeat use device-token validation. New route tables follow actual declarations.
- Attachment-router prose anticipates future multi-user auth even though its current application mount already applies the learning-surface guard. New contract distinguishes mount policy from the older module commentary.
- compose.yaml header says two services/read-only services; actual source includes Redis, PocketBase and deeptutor, with read_only absent on Redis. New container table follows YAML declarations.
- Parsing fallback helper docstring says installed engines, but selection actually checks constructibility/suffix support before later readiness. New contract records the concrete behavior.
- Subagent registry docstring includes Partner backends in list_backend_kinds, while its actual registry list has11 CLI/remote entries and Partner adapters are separate. New contract follows the literal list.

## Corrected contract discrepancies found during execution

- Existing book invariant used BookGenerator.generate; corrected to BlockGenerator.generate while preserving valid notes.
- Nine existing web contracts lacked Key files; six lacked the dependency/consumer heading. Added source-owned inventories, preserved valid prose and normalized abbreviated/default/grouped citations.
- Scoped registry schema filtering was overstated: default enumeration is filtered, explicit-name schema helpers are not, while execution separately gates providers. Corrected both surfaces explicitly.
- Factory lookup was described as guaranteeing new object identity; corrected to factory invocation with built-in class construction and no identity enforcement for arbitrary factories.
- API validators, import ceilings/SQLite behavior and SDK stream/metadata/scoping surfaces were missing detail. Added exact source-level interfaces and normalization/acceptance rules.
- CLI install locks were described too broadly; corrected to per-process exclusion and documented cross-worker races.
- Memory fallback was described as never appearing empty on read failure; corrected the remaining full-reader failure ambiguity and diff/deletion consequence.
- Local runtime subscription was described as terminal-only synthesis; corrected its initial no-local-execution status!=running branch, including queued/waiting_input.
- Timed speech cues were generalized across providers; recorded the untimed timed=False fallback. Partner service now explicitly records direct-engine/JSONL history, separate from interactive durable admission.
- Frontend watching/co-writer route purposes, runtime listener cleanup, conditional token expiry, explicit provider deletion and answer-content eligibility were corrected against implementation.
- Missing browser effects were added for microphone recording, parallel knowledge WS/SSE, OAuth request/poll/cache/draft lifecycle, clipboard timer and provider/browser read-aloud disposal.
- Shared conftest isolation/teardown behavior was added; layout counts alone did not describe its fixtures.

## Scope differences that are not documentation defects

- SQLite-only optional submission reserve/replace seams do not imply PocketBase parity. Interactive CLI/WebSocket/SDK and direct IM/cron paths intentionally have separate admission/history contracts.
- Live-first journal publication is distinct from buffered durable flush and terminal persistence. No synchronous-per-frame durability guarantee is asserted.
- Runtime RAG dispatch includes Kiwix while the separate UI provider list omits it. PageIndex requires agent-loop SDK retrieval, not ordinary ranked-chunk search.
- TrafficController exists as an optional primitive/config field; no production construction/acquisition was found in the searched backend/CLI call sites. No globally enforced concurrency/RPM guarantee is asserted.
- JSON runtime settings coexist with legacy main.yaml behavior/memory settings; account/workspace content scope and the legacy singleton's scope are distinct.
- Saved OpenAPI omits the explicitly schema-hidden GET/api/knowledge-bases/list. After path-converter normalization, all other saved HTTP identities reconcile; WebSockets come from source.

## Remaining verification limits

No uncorrected route/command/selector/ownership/Markdown discrepancy remains in the final checked inventories. Semantic review is package-boundary focused and runtime/provider execution was not performed. This is a scoped consistency report, not a claim that every implementation branch is equivalent or that live integrations/tests passed.
