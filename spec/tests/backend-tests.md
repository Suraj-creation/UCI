# Backend test structure and configuration

## Study Suggestions pilot report

The offline evaluator at `tests/evals/study_suggestions/report.py` validates an
explicit JSON aggregate and computes one report per source. The fixture and CLI
tests exercise separated shadow and visible measures, distinct holdout
denominators, invalid counts, unavailable evidence and exact comparisons against
existing pilot benchmarks. See the [evidence design](../egm/persistent-personal-agent/coworker-programme/STUDY_SUGGESTIONS_EVIDENCE.md).

## Overview

Test layout, runner configuration and shared test infrastructure. Individual test bodies/fixture data are excluded from architectural behavior inference; the root conftest infrastructure was reviewed statically, and no test suite was executed in this docs-only analysis.

## Key files

- `pyproject.toml` — pytest configuration, markers and dev dependencies.
- `tests/conftest.py` — shared test infrastructure (owned here, not imported/executed).
- `tests/` — domain/service/runtime/API/CLI test groups.
- `deeptutor/learning/tests/` — second configured test root.
- `.github/workflows/tests.yml` — CI setup, matrix, Redis/optional dependencies and exact test command.

## Interface

- `[pyproject.toml:testpaths]`: `["tests", "deeptutor/learning/tests"]`; pythonpath `["."]`.
- `[pyproject.toml:addopts]`: `["--strict-markers", "--strict-config", "--disable-warnings", "--tb=short", "--import-mode=importlib"]`.
- `[pyproject.toml:markers]`: `asyncio: mark async tests that require pytest-asyncio`; `integration: requires explicitly configured external services`; `redis_integration: requires DEEPTUTOR_TEST_REDIS_URL`; `real_llm_resolver: exercises LLM config resolution itself, so it keeps the real resolver`.

### Test groups and counts (metadata only)

| Group | Python file count |
| --- | ---: |
| `(root)` | 5 |
| `agents` | 55 |
| `api` | 87 |
| `app` | 9 |
| `architecture` | 1 |
| `book` | 30 |
| `capabilities` | 43 |
| `cli` | 19 |
| `config` | 1 |
| `core` | 32 |
| `fixtures` | 3 |
| `i18n` | 4 |
| `integration` | 1 |
| `knowledge` | 23 |
| `logging` | 7 |
| `multi_user` | 38 |
| `partners` | 4 |
| `plugins` | 12 |
| `reading` | 28 |
| `runtime` | 33 |
| `scripts` | 11 |
| `services` | 369 |
| `textbook_struct` | 1 |
| `tools` | 26 |
| `utils` | 10 |
| `video_learning` | 7 |
| `visualizers` | 2 |

### Shared infrastructure and reusable fixtures

- `[tests/conftest.py:_guard_real_owner_secrets]` snapshots real owner-state file names before each test. On teardown it removes newly created files and fails the test if production owner state was touched; it does not establish a generic read-only sandbox or restore changes to pre-existing files.
- `[tests/conftest.py:_guard_legacy_multi_user_migration]` redirects the legacy root to a nonexistent path and resets the migration flag; migration-specific tests can explicitly opt back in through monkeypatching.
- `[tests/conftest.py:_isolate_codebuddy_login]` points OAuth/local-storage discovery at nonexistent fixture paths and removes relevant CodeBuddy process variables so real operator sign-in does not influence tests.
- `[tests/conftest.py:_isolate_llm_config]` installs a deterministic fake resolver and clears the LLM config cache. The real_llm_resolver marker bypasses the fake while preserving before/after cache clearing.
- `[tests/conftest.py:_isolate_application_container]` clears the process-wide container before and after a test. `[tests/conftest.py:_restore_process_env]` snapshots/restores the entire process environment even for assignments made outside monkeypatch.
- `[tests/conftest.py:_isolate_usage_ledger]` redirects usage persistence to a temporary SQLite path.
- `[tests/conftest.py:stream_bus]`, `[tests/conftest.py:minimal_context]` and `[tests/conftest.py:rich_context]` provide reusable stream/context values. `[tests/conftest.py:tmp_db_path]` and `[tests/conftest.py:sqlite_store]` provide temporary session storage. `[tests/conftest.py:_StubCapability]`, `[tests/conftest.py:stub_capability]` and `[tests/conftest.py:fake_llm_config]` provide reusable capability/model stubs; their presence does not establish production-provider correctness.

## Depends on / used by

pytest/pytest-asyncio plus source module dependencies; CI adds server/Partner requirements, optional guard, selected LightRAG/GraphRAG SDKs and Redis. Frontend Node/Vitest/Playwright layout is [documented separately](../web/tests.md). The workflow gates are in [workflow contracts](../cli-infra/workflows.md).

## Invariants

Strict markers/config and importlib import mode are configured. Integration/Redis/real-LLM-resolver markers describe explicit external/runtime requirements; directory names or presence of a test do not establish successful coverage. Python CI includes3.11–3.14, and import-check adds macOS/Windows3.14 cases. The local environment's dependencies/readiness are not inferred from those matrices.

## Side Effects

None from this metadata/config/source inspection. Running tests can create temporary/runtime settings, start Redis/browser/processes, import effectful application modules or invoke explicitly configured integrations. Root conftest installs/restores monkeypatches, context/cache/global-container isolation and process-environment snapshots; its real-owner-state guard deletes newly created files and fails if a test wrote into the protected operator-state trees. No fixture or test execution occurred here.

## Verification

Configured roots/markers/options and on-disk test-group names/counts were checked without importing tests. The complete root conftest source was read to verify its shared fixtures, autouse guards and teardown effects; individual test bodies and real owner state were not read. Suggested future suite: `python -m pytest tests deeptutor/learning/tests` from repository root with the source-defined dependency/marker setup. This is a documented command, not a passing result.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

The dedicated `tests/responsibility/` fixtures set synthetic scope/native sources and qualified storage; `--require-qualified-storage` turns unsupported metadata into failure rather than an accepted skip. Pure model/import-boundary phases use dedicated --confcutdir before root legacy autouse fixtures; all app/test imports require a fresh pre-existing DEEPTUTOR_HOME. [Public evaluation guide](../../docs-for-user/responsibility-lifecycle-evaluation.md) defines exact phases and full compatibility paths. `scripts/verify_responsibility_slice.py` is standalone public tooling; `evaluation_app.py` builds real native auth/manual Task Board/lifecycle routers and controls real Uvicorn generations with no provider executor. Final 33 HTTP/SSE/integration tests (0 skips) include six harness cut regressions: linked input rejection, concurrent edit preservation, independent exit waits, exited root/failed OpenProcess, surviving child/forced cleanup and actual lifespan failure. Model125+architecture27 and qualified storage171 are prior unchanged-source evidence, not newly rerun counts. Windows/NTFS process and browser evidence qualifies the named configuration only; Linux branch is source-reviewed, unexecuted.

`.importlinter`, `scripts/check_architecture.py` and `tests/architecture/test_import_boundaries.py` enforce no responsibility dependency on API/app/effect executors, sqlite3 only in private ledger.py, and no raw ledger access from adapters (including relative imports/aliases and package initializers). These are architecture checks, not execution proof. The existing config/launcher/canonical-route tests own their default-off/topology/compatibility extensions.


## November 12, 2026 correction regressions

The qualified HTTP/SSE/integration phase now includes 38 tests. The partial-body fixture pauses after one chunk and resolves the same original after receipt lookup. A separate late original survives actual owner shutdown/reopen with the retained store. Two enrolled synthetic native accounts share the empty workspace. The fixture verifies a valid review condition, genuine omission, malformed/repeated or mismatched conditions, private-read and mutation denials, a foreign cursor under the changed cookie and an unchanged second-user cut. The evaluation app forwards the condition through the original post-commit fault wrapper. [Current evidence](../egm/persistent-personal-agent/implementation/slice_01_results.md).


## Companion interaction C6 delta — 2026-11-14

The preceding text and the Slice 1 delta remain unchanged; the default responsibility fixture has no new routes, configuration or effects.

`tests/responsibility/evaluation_app.py` accepts `--mode {responsibility,companion}` for both `bootstrap` and `serve` (default `responsibility`). In `companion` mode only: bootstrap saves one local LLM model pair (`companion-eval` / `deterministic-v1`, loopback address, no key) through `ModelCatalogService` and an exact grant for Alice through `save_grant`; speech-to-text and text-to-speech stay unset and Bob has no assignment. Serve additionally mounts the real settings (public and guarded), workspace settings, sessions, voice and unified WebSocket routers on their native prefixes and learning-surface dependency, installs a real `TurnApplicationService(StoreProvider(), RuntimeRegistry(MemoryCoordinator(), "companion-eval", turn_engine=<leaf>), coordinator)` as the process container's turns (also through `set_application_container`), and closes the registry in the lifespan. The test-only engine implements `execute(context)` and yields one deterministic CONTENT then DONE. Scoped patches disable `SessionTitleService._maybe_generate_session_title` and the context builder for the lifespan and are restored in teardown (reported as `patches_restored`). A process-wide audit hook refuses and counts non-loopback `connect`, `sendto` and name-resolution attempts; `/api/evaluation-companion` serves counts only (outbound attempts, engine turns), never message text, and the same counts plus the patch verdict are written to `companion-fixture-summary.json` at shutdown for the runner. No canonical API, feed, identity, WebSocket turn or provider response is faked. Scoped identity, workspace registration, the canonical responsibility routers and Task Board ownership are the same real components as in the default mode.

Linux execution on this host used the virtual-environment interpreter without dereferencing its link; backend regression groups: see the dated companion results.

Observed: the default fixture's HTTP/SSE/integration group passes 38 tests and the storage group 171 with the changed fixture; a companion run recorded engine turns 8, outbound attempts 0 and the scoped patches restored. The default `serve` path still builds the app exactly as before (`make_app(home)`), because an existing integration test replaces that factory.

### C6 fix round 1 — 2026-11-14

Corrects nothing above; adds one guarantee. In `companion` mode the fixture's lifespan teardown restores the scoped patches, writes `companion-fixture-summary.json` and clears the process container in a nested `finally`, so they happen even when closing the registry or its coordinator raises; `CompanionPatches.__exit__` is safe when it was never entered. The default mode's teardown order and its `make_app(home)` call are unchanged (storage 171 and HTTP 38 passed again after the change).


## Slice 2 implementation delta — 2026-11-15

The preceding text, the Slice 1 delta and the companion paragraphs remain unchanged. This dated addition describes the handoff backend suites; the independent implementation review and results record are still being completed, and no pass count is recorded here.

New suites under `tests/responsibility/`: `test_handoff_domain.py` (pure values, fingerprints, status tables, plan validator, leases), `test_handoff_wire.py` (exact signed strings, response binding, challenge use, strict JSON), `test_handoff_ledger.py` (version 1 DDL byte-identity, version 2 schema and immutability, claim, checkpoint, proposal, release, expiry, restart and control bundles), `test_handoff_registration.py` (shape, exact limits, store binding, path and permission qualification, digest), `test_handoff_owner.py` (lock binding, startup closure, worker budget, sweep, renew, control latency), `test_handoff_access.py` (token-free predicate set and denial versus transient failure), `test_handoff_listener.py` (bind rule, order, port conflict, credential separation, replay, challenge, body limits), `test_handoff_http.py` (view contract, version 1 unsupported, cross-user denial), `test_handoff_compat.py` (older-client byte compatibility on a version 2 store), `test_planner_worker.py` (planner determinism and resume, client signing, guard subprocess termination, loop bounds) and `test_handoff_process.py` (real processes: lost reply and owner crash recovery, two claimers, SIGKILL and orphan child, stale twin, controls mid-attempt, restart closure, registration change, port conflict, latency; Linux evidence). `handoff_worker_fixture.py` is the test-owned worker launcher that installs the real guard and then runs the real loop with hold and twin hooks; `evaluation_app.py` gains the handoff bootstrap (registration, listener port, listener in the controlled lifespan, file-armed owner fault points) and `conftest.py` gains registration helpers beside the unchanged marker helper.

All storage, owner, listener, HTTP and process suites run under `--require-qualified-storage`; a skip fails the runner. Outside the responsibility directory: `tests/architecture/test_import_boundaries.py` adds fixtures for every worker boundary rule ([workers](../backend/core-workers.md)), and `tests/api/test_canonical_route_surface.py` requires the new public path and forbids any `/aven-handoff` path on the public app. `tests/responsibility/test_integration.py` is outside the plan's inventory: its expected operation-id set gained `responsibility_v1_planning_handoff_get` (inventory Amendment 01), with no other change. [Runner phases](../web/tooling.md), [guide](../../docs-for-user/responsibility-lifecycle-evaluation.md).


## Slice 3 implementation delta — 2026-11-16

The preceding text, the Slice 1 delta, the companion paragraphs and the Slice 2 delta remain unchanged. This dated addition describes the accounting backend suites and runner phases; the independent implementation review and the results record (`slice_03_results.md`) are still being completed, and no pass count is recorded here.

New suites under `tests/responsibility/`, one focused test per property:

| File | Level | Tests |
| --- | --- | --- |
| `test_accounting_domain.py` | pure | `test_claim_decision_names_the_first_failing_leg_and_unit`, `test_accounting_file_rules_refuse_non_qualifying_bounds` (the seven file rules, including the `2^53-1` bound and the worst-case bytes formula) |
| `test_accounting_ledger.py` | storage | `test_level_ddl_hashes_pinned_and_each_level_extends_the_previous` (level 1 and 2 DDL hashes, prefix extension, unknown levels refused), `test_three_leg_reservation_commits_all_or_nothing`, `test_simultaneous_reservations_under_a_three_slot_payer_conserve_every_ceiling` (the only test with several outstanding reservations, also replay and fault injection), `test_worker_closed_attempt_releases_only_beyond_its_highest_report`, `test_report_above_reservation_closes_the_attempt_and_parent_without_clipping` (also the out-of-range receipt), `test_every_closure_path_settles_once_in_the_closing_transaction` (parametrised over the eight closure paths), `test_original_instance_report_after_owner_closure_settles_uncertain_once`, `test_forward_claim_cannot_use_protected_recovery_reserve`, `test_account_without_single_payer_cannot_claim`, `test_open_refuses_store_with_tampered_aggregate`, `test_worker_can_only_report_on_its_own_attempt_at_its_store_protocol` |
| `test_accounting_owner.py` | owner | `test_missing_or_invalid_accounting_file_refuses_start`, `test_level2_store_lock_tail_protocol_and_receipts_unchanged`, `test_scope_revision_does_not_refill_parent_attempt_allowance`, `test_discovery_skips_parents_without_forward_capacity_without_receipt_loop` |
| `test_accounting_wire.py` | pure / listener | `test_planner_reports_one_unit_per_step_written_in_the_attempt`, `test_level3_listener_requires_reports_and_level2_refuses_them` (1.0 fingerprints byte-identical), `test_real_worker_counts_reach_the_ledger_and_survive_a_pause` |
| `test_accounting_http.py` | http | `test_second_user_cannot_read_another_users_accounting`, `test_shared_contention_exposes_only_the_permitted_contention_fact`, `test_accounting_read_on_level2_store_is_unsupported` |
| `test_accounting_process.py` | process (Linux) | `test_two_workers_two_parents_conserve_shared_payer`, `test_second_parent_waits_for_shared_capacity_then_proceeds`, `test_sigkilled_worker_units_stay_uncertain_and_block_a_later_claim`, `test_owner_restart_settles_open_reservations_before_worker_commands`, `test_controls_meet_deadline_under_worker_load_on_accounting_store` |

Harness: `conftest.py` gains `ACCOUNTING_PARENT`, `ACCOUNTING_ATTEMPT`, `accounting_payer`, `accounting_file` and the `write_accounting` fixture (the accepted numbers as defaults; `0600` in a `0700` directory). `evaluation_app.py bootstrap --handoff --accounting` creates native account `carol` with `alice` and `bob` before the marker is written (so she is allowlisted and the fingerprint is fixed at creation), adds her to `browser-fixture.json` with the bootstrap admin as the allowlisted account that belongs to no payer, and writes the accounting file with payers `p_shared` {alice, bob} and `p_solo` {carol}, each with 1 open attempt and 48 fixture units. `handoff_worker_fixture.py` gains `--claim-first HANDLE`: the loop's first discovery returns only that handle, so the real loop claims it once on the instance its own `hello` created and logs the receipt, even where discovery would skip it; it is used only with a worker id whose earlier process has exited or been killed. Its flood link reports a count of 0. `test_handoff_process.py`'s `Deployment` gains a `bootstrap_args` keyword (default the Slice 2 arguments; Slice 3 passes `("--handoff", "--accounting")`), and `test_accounting_process.py` imports it. Modified outside the new suites: `test_integration.py` (the operation-id set gains `responsibility_v1_accounting_get`), `tests/api/test_canonical_route_surface.py` (requires the accounting path on the public app) and `test_handoff_compat.py` (removes the accounting path and components too before comparing with the unchanged pre-Slice-2 baseline digest). No Slice 1 or Slice 2 test changes otherwise.

Runner phase `history-search-browser` bootstraps `evaluation_app.py --mode companion --history-search`. `tests/responsibility/history_search_fixture.py` uses the native session store in Alice's two workspaces to seed same-ID, archived and per-project deletable conversations, plus one archived same-ID pair per project (one row in each workspace, found by its own term) for the restore check. The phase then starts the real backend and packaged Next app and runs the `history-search-desktop` and `history-search-mobile` Playwright projects ([Chat History search](../web/components-space.md#chat-history-search)). It requires two passing journeys, and each project's `HISTORY_SEARCH` summary must report `restored: exact-same-id-row`. `DEEPTUTOR_EVAL_HISTORY_SEARCH_BROWSER_TIMEOUT_SECONDS` sets the per-test deadline.

Runner phases in `scripts/verify_responsibility_slice.py`: `accounting` (the pure, ledger, owner, wire and http files with `--require-qualified-storage`; a skip fails the runner) and `accounting-process` (the process file, Linux only: elsewhere it prints NOT RUN and exits 2, never a pass; then, in its own fresh home, the unchanged Slice 2 `handoff-process` group on a level 2 store, so the default deployment is shown to be unchanged). `approved_creates()` also reads the Slice 3 inventory. `accounting-browser` (plan T7) bootstraps a level 3 store (`bootstrap --handoff --accounting`), runs the `accounting-desktop` and `accounting-mobile` Playwright projects ([web tests](../web/tests.md)) with the same real worker processes and signals as the handoff browser phase, and requires the backend log to show the level 3 store bound; it is Linux only and elsewhere prints NOT RUN and exits 2. No pass of it is recorded or claimed here. Process evidence is single-host Linux, and any other host is not run unless the results record says so.


## Slice 3 review-fix coverage — 2026-11-16

Existing N3 files add focused checks for bounded evidence at both exhausted handoff caps (overrun, late and out-of-range; charged once; ordinary writes still refused), the payer CHECK after an overrun, report/receipt metadata and out-of-range closure tampering, closed-attempt re-hello isolation, setup reasons, level 1 pin refusal, and worker final-report identity/unavailability. Level 3 DDL is pinned beside unchanged levels 1/2. The original review's independent fuzz and tamper probes remain private evidence; their reruns and all suite/phase counts are recorded in [results](../egm/persistent-personal-agent/implementation/slice_03_results.md). Test presence is not a pass or Windows qualification.

## Slice 4 backend and Windows evidence — 2026-11-16

New responsibility suites own `test_effects_domain.py`, `test_effects_ledger.py`, `test_fake_effect_receiver.py`, `test_effects_owner.py`, `test_effects_worker.py`, `test_effects_http.py` and `test_effects_process.py`; `effects_worker_fixture.py` is test-only assembly. Shared `conftest.py` supplies synthetic effects bindings restricted to pinned payer members. Domain/storage tests cover exact identity, current prep holder/adoption, one-time approval/admission, original fact authentication/reconciliation, combined parent/payer partitions and conflict restoration beyond released capacity. Owner/native HTTP tests cover original sessions, guarded actual acceptance, off-owner waits, lost replies/original recovery and privacy. Worker tests preserve the old wire while proving the new signed namespace and sanitized separate process.

`evaluation_app.py --effects` creates a fresh level-4 synthetic fixture and exposes no user-selectable provider fault mode. Private file-armed crash/acknowledgement barriers are qualification fixtures only. New process cases use whole owned native process trees on Windows, count launcher/ASGI descendants and verify cleanup; they do not substitute journal absence for proof of no possible call. `scripts/verify_responsibility_slice.py` adds `effects`, `effects-process`, `effects-browser` while preserving the old Linux-only process/browser phase meanings. Every test/export starts with an external fresh runtime home before application imports. Stronger Linux OS isolation, power-loss/restore and live-provider qualification remain distinct NOT RUN boundaries. [N4 results](../egm/persistent-personal-agent/implementation/slice_04_results.md) records exact final-tree commands/counts and baseline failures.

Current regressions additionally target immediate RAM-witness purge/capacity, independent recovery withdrawal, coalesced control wakeups, ordinary queue precedence, one reserved result per pass, fresh profile/bindings and final native checks at the actual mutation write, truthful post-invocation refusal, original draft replay/result authorization, malformed versus changed-receipt qualification, exact three-frame lookup bytes, synchronous unowned-lookup closure, key separation, parent-local audit/recovery privacy, planning-held execution slots and scoped historical action/review reads. Bounded-range cases retain raw maximum claims unqualified while keeping reads/restart exact, preserve moderate overrun truth and fence level-4 old-planning outliers without changing levels 1–3.

The original 359-test storage increment and 179-test worker compatibility run precede later review corrections. A corrected core run recorded 95 passes; a later run recorded 104 passes/one failure in the new level-4 planning-range fixture/verifier path, followed by a passing narrow range regression and two passing queued-read/history cases. These are intermediate runs, not a final broad backend pass. The first full Windows native run was 10 passed/seven failed in 519.28 seconds due to the test-only append-wrapper return bug; two lost-preparer smoke cases and one later exact native success case have their own passing evidence. Final full native/browser and independent probe/review outcomes must be recorded separately, preserving that RED history.

G11 Linux run, 2026-11-23: on Ubuntu 24.04.5 LTS with CPython 3.13.18 and SQLite 3.53.1, the non-Windows branch of the `browser()` harness ran the packaged `u2-browser` and `n7-browser` phases twice each and passed. The study-review source and execution suites passed 33 tests. The U2, N7 memory and handoff compatibility suites passed 41 tests, after the historical OpenAPI count comparator was deselected. The Slice 1 phases above were not rerun here. [U2 evidence](../egm/persistent-personal-agent/coworker-programme/U2_SOURCE_EVIDENCE.md)

Sealed test-action effects Linux run, 2026-11-23: on Ubuntu 24.04.5 LTS (kernel 6.18.44 x86_64) with CPython 3.13.18, SQLite 3.53.1, Node 22.23.5 and npm 10.9.9, each runner phase used a fresh synthetic home and no source or test was changed. `effects` passed 154 tests with zero skips. `effects-process` passed 17 tests through the Linux native process-group branch and printed NOT RUN for stronger Linux hostile-worker OS isolation and hardware power-loss/restore. `accounting` passed 45 tests. `accounting-process` passed 5 tests, then 17 in the unchanged `handoff-process` group. `effects-browser` passed both projects in each of two packaged and two development-mode runs, and packaged `n6-browser` passed both projects in each of two runs, all with zero skips, unexpected results, flaky cases or retries, at 1440, 820 and 360 px desktop and 412 px Pixel 7 emulation. Chrome for Testing 153.0.8010.12 at `/opt/pw-browsers/chromium` stood in for Playwright 1.57.0's pinned Chromium 143 (build 1200), so qualification on the pinned build remains pending. The browser audits supplied synthetic accounts and draft text, injected the excluded audience and attachment fields into real requests, substituted disabled-shell GET responses and used file-armed lost-result, restart and review-expiry flags. With a fresh `DEEPTUTOR_HOME`, `test_occurrences_http.py` passed 11 tests. The G1 quiet-hours browser audit, whose API responses are all route fixtures, passed 3 of 3 tests in each of two runs against Next development mode. `accounting-browser` failed both projects in each of two runs at the audit's final request allowlist check, on three `GET /api/study-reviews/availability` reads that study review added after the audit's last change. The failure happened on the base commit and is not a Linux defect. A follow-up change added that exact GET path to the audit's disabled-shell fixtures (answered `{ enabled: false, can_prepare: false }`, every other request and assertion unchanged), after which `accounting-browser` passed both projects in each of two runs against Next development mode, with 2 expected and zero skipped, unexpected or flaky results per run, confirming the level 3 store, on the same host with Chrome for Testing 153.0.8010.12 standing in for the pinned Chromium 143. The Slice 1 `model`, `storage`, `http`, `contracts` and `browser` phases named above were not run, so that Linux branch is still unexecuted. Also pending: a packaged run of the quiet-hours audit, Firefox/WebKit, physical devices, stronger Linux hostile-worker OS isolation, hardware power-loss/restore, and live providers and adapters. [G5 evidence](../egm/persistent-personal-agent/coworker-programme/OUTBOUND_DATA_REVIEW.md#linux-2026-11-23), [G3 evidence](../egm/persistent-personal-agent/coworker-programme/SINGLE_DISPATCH_OWNER.md#linux-2026-11-23), [H4 evidence](../egm/persistent-personal-agent/coworker-programme/WORK_COST.md#linux-2026-11-23)

Planning handoff browser Linux run, 2026-11-23: the `handoff-browser` phase passed both `handoff-desktop` and `handoff-mobile` (Pixel 7, 412 px) in each of two runs, with 2 expected and zero skipped, unexpected or flaky results per run. Earlier runs had failed `handoff-mobile` because the audit expected the list row beside the open detail, which the small-screen detail pane introduced in `1699e29` hides. The audit now takes the scoped list return on narrow viewports, and no product code changed ([web tests](../web/tests.md)). Chrome for Testing 153.0.8010.12 stood in for the pinned Chromium 143, so qualification on the pinned build remains pending. The Slice 1 `browser` and `accounting-browser` phases were not rerun for this change.

Slice 1 runner Linux run, 2026-11-23: this run executed the Linux branch of the Slice 1 runner phases that the delta above calls source-reviewed and unexecuted. The host ran Ubuntu 24.04.5 LTS (kernel 6.18.44 x86_64) with CPython 3.13.18, SQLite 3.53.1 and Node 22.23.5, and `TMPDIR` was on writable ext4 at `/dev/vda`. Each phase used a fresh synthetic home from base `261a657`. `model` passed 125 lifecycle and profile tests with the two real-storage cases deselected, then 101 architecture tests. `storage` passed the storage preflight and 172 tests with zero skips. `contracts` passed in both generate and `--check` mode with the turn hashes unchanged and no worktree diff. `http` initially passed 42 tests and failed 1. In `test_test_message_cost_opt_in_keeps_tracking_store_unsupported`, a tracking-only store returned 503 `operation_unavailable` instead of 404 `effects_unsupported` for every effect-detail query. The cause was a platform-independent product defect introduced in `7afb9c4`. `ResponsibilityOwner.effect_detail` submits `include_review_expiry` positionally, but `SQLiteLedger.effect_detail` accepted it only by keyword, so the owner's non-effects dispatch raised a `TypeError`. The correction makes that ledger parameter positional, after `include_cost`, while `include_availability` stays keyword-only. The test now also covers `include_review_expiry` with and without `include_cost`. After the correction, `http` passed 43 tests with zero skips, and `effects` passed 154 tests with zero skips. The Slice 1 `browser` phase passed both projects in one earlier run on this host (see [web tests](../web/tests.md)), but it was not run twice here. Still pending: a second Linux `browser` run, the pinned Chromium 143 build (Chrome for Testing 153.0.8010.12 stood in for browser phases on this host), Firefox and WebKit, physical devices, stronger Linux OS isolation and hardware power loss.

Remaining packaged browser journeys Linux run, 2026-11-23: from base `fc14458`, each runner phase ran in a fresh synthetic home on Ubuntu 24.04.5 LTS (kernel 6.18.44 x86_64) with CPython 3.13.18, SQLite 3.53.1, Node 22.23.5 and Playwright 1.57.0. Chrome for Testing 153.0.8010.12 at `/opt/pw-browsers/chromium` stood in for the pinned Chromium 143 (build 1200), so qualification on the pinned build remains Pending. `continuity-browser` (`native-continuity`, Next development mode, the runner's only mode for this phase) passed 1 expected with zero skipped, unexpected or flaky results in each of two runs at base. `study-review-browser` (`study-review-cross-device`, packaged standalone) passed 1 of 1 in each of two runs at base and once more after the companion fix below. `offer-review-browser` (packaged) passed 1 of 1 in each of two runs after that fix. `companion-browser` (packaged) failed both `companion-desktop` and `companion-mobile` at base, for three causes that each masked the next. Two were stale audit expectations after intended changes: the panel's composer status became ambiguous once `43c5ead` added **Keep my place**, with its own `role="status"`, to the shown Coworker reply ([features-chat.md](../web/features-chat.md)), and the audit's pinned unrouted-read list predated the Inbox study suggestions (`d372af2`), Chat home Continue (`43c5ead`) and sidebar study-review availability (`4ce974e`) reads, which the plain companion fixture does not mount. The third was a product defect: at 206 px (the 200% equivalent of the 412 px Pixel 7 project) the German **Verantwortlichkeit entwerfen** draft button left the Coworker dialog because its single long word could not wrap. After the audit and product corrections ([web tests](../web/tests.md)), `companion-browser` passed both projects in each of two packaged runs, with 2 expected and zero skipped, unexpected or flaky results per run. The audits blocked and counted off-origin requests, supplied synthetic accounts and deterministic model leaves, held one phone cancellation and answered the phone's availability reads with a fixture 500 during a backend restart (continuity), and advanced only the fixture account's guided-review clock through a marker file (offer review). `n8-browser` was not run: its closed worksheet runs only in the Windows AppContainer sandbox (`computer_sandbox.py`), and the runner now prints `NOT RUN` with exit 2 for the `n8-*` phases off Windows instead of raising from the fixture-browser lookup. Still pending: N8 computer takeover on Linux (the separate KVM guest qualification), the pinned Chromium 143 build, Firefox and WebKit, physical devices, and live providers and models. [Continuity evidence](../egm/persistent-personal-agent/implementation/production_gap_audit_2026-11-20.md#linux-2026-11-23), [companion results](../egm/persistent-personal-agent/implementation/companion_interaction_results.md#linux-replay-2026-11-23)
