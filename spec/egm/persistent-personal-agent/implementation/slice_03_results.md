# Slice 3 results: whole-parent accounting (N3)

Date: 2026-11-16. Branch `work`. **Implementation, independent fix review and results recording are complete. Linux qualification is deferred by the owner; the failed/deferred gates below remain unqualified.** This record closes no Linux qualification, owner acceptance, merge, deployment or subsequent slice by implication. The parent remains `waiting / execution_unavailable`; `execution_supported` is `false`.

## Recovery and provenance

The intended linked checkout is `C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`, remote `origin` = `https://github.com/Suraj-creation/UCI.git`, upstream `origin/work`. It was clean at `9e441321ec0d0222668a0a5d9ed3672665500eb9`. After verifying branch, remotes, upstream, staged/unstaged/untracked state and fetching, it was 0 ahead / 53 behind. A safe fast-forward recovered `c6d126c07a2ac7a3ee3a49cec0f24385a978aa05`. No local work was discarded, no branch was created, and no history was rewritten.

The existing N3 implementation is `fc486388307660698283495f78a96fb94eea8d97..d02a6d30763b6f62f6d8c4b4c671b050a6c9d648`; later recovered commits add handoff/evidence. The fix delta is `c6d126c07a2ac7a3ee3a49cec0f24385a978aa05..5838613a08f4e0d8171a581b1ce6f6a9e8f6d2c2`. Final source/run identities and Git delivery are recorded below. Earlier results are attributed to their original source revisions rather than promoted to final-tree results.

All five expected ZIPs exist **and are tracked**, despite the historical handoff saying private evidence was not tracked: `continuation_evidence_2026-11-13.zip`, the November 14 and 15 continuation deltas, `slice_02_evidence_2026-11-15.zip` and `slice_03_evidence_2026-11-16.zip`. CRC checks passed and they were restored in that order. Three differing pre-existing extracted files were backed up before overlay; extracted `.superpowers/` evidence remains ignored through `.git/info/exclude` and is not staged. Existing ignored caches/build outputs/dependencies were inspected by path and preserved. No partial tracked review-agent work existed at recovery. No runnable prior-provider session was recovered or resumed; this continuation used its committed handoff and archived evidence.

## Delivered scope and accounting boundary

One canonical owner reserves, records and settles synthetic planning usage in its existing SQLite transaction domain. Workers use the authenticated private listener and never open storage or choose a payer. The operator's pinned accounting file defines payer membership; a responsibility's account must resolve to exactly one payer before claim. Membership spans workspaces but grants no visibility. Parent allowances survive scope revisions; a revision never refills them.

| Meter | Attempt reservation | Parent limit, across scope versions | Shared payer |
| --- | --- | --- | --- |
| Attempts (owner-observed) | 1 | 4 | Not charged |
| Saved-progress bytes (owner-observed) | 278,528 | 1,048,576 | Not charged |
| Fixture units (worker-reported test measure) | 16 | 40 total, including 8 protected recovery units; forward capacity 32 | 48 cumulative |
| Open attempts (owner-observed concurrency) | 1 | Not a cumulative parent unit | 1 open slot |

These are accepted evaluation fixtures (S3-D3), not token/money forecasts or production defaults. Claim checks the attempt, whole parent and resolved payer atomically, or writes a durable rejected receipt without creating an attempt. The grant leg is explicitly `not_applicable`. Actual settled use, open reserved exposure, held-unknown amounts and recorded excess remain distinct. Worker/owner closure, replay and original-instance late evidence settle the original attempt once. Lease expiry alone never proves zero consumption. A killed worker's missing report remains uncertain.

Operational handoff caps remain separate from accounting. The review correction preserves newly inserted one-time overrun/out-of-range and late-evidence records, their bounded settlement/report/receipt, even at exhausted global/worker handoff caps. Those writes remain charged. Ordinary writes and repeated new commands cannot reuse the exception; physical storage, transaction and evaluation limits still apply.

## Schema, worker and API

Level 1 is tracking; level 2 adds synthetic handoff; level 3 adds ten accounting tables and pinned payer rows. Levels are fixed at fresh creation, with no in-place upgrade or downgrade (S3-D2). The corrected level 3 schema refuses an existing pre-correction level 3 store rather than migrating it. Initialization, immutable binding, owner-lock tail and per-operation file checks retain their fences.

| DDL SHA-256, `"\n".join([_META_SQL, *_schema_statements(level)])` | Value |
| --- | --- |
| Level 1, unchanged | `630cfaa693d0fec5ec9e6a694d1b1259d2088acb46fdbda2dbafb0f3f90d4544` |
| Level 2, unchanged | `b31b59ed9e7b8b7b35982b1c583279b86060151fbbc7d6b142c234bcf2798440` |
| Corrected level 3 | `e57e24580ae3c2e317018d4a97efe14307d588f2fcecab39159073d03373688b` |

The payer CHECK now discounts only the immutable rows' in-arithmetic excess (`fixture_units_overrun`); it stays active after an overrun. Admission still compares full actual use. The open-time verifier recomputes aggregate columns from legs/rows and correlates reports, metadata, late evidence and overrun closures with the original holder's receipts. This is integrity reconciliation, not a cryptographic defense against privileged replacement of the entire store.

Level 3 requires protocol 1.1 cumulative fixture reports on checkpoint, proposal and release. Protocol 1.0 fields/fingerprints/traffic remain unchanged. A live original holder sends one final count when abandoning refused work; a re-hello cannot turn a recovered old claim into current ownership or resend its final release. A fresh, nonduplicate claim applied under a new instance can proceed. Bounded unavailability of the best-effort final report is ignored; unreported use remains uncertain.

The scoped read `GET /api/responsibilities/v1/responsibilities/{id}/accounting` is read-only; levels 1/2 return 404 `accounting_unsupported`. Cross-account/workspace IDs remain undisclosed. The view exposes only this parent's usage; payer balance, payer ID and other work are absent. Missing/ambiguous setup maps to the new `setup` constraint; real shared-capacity refusals still collapse to one permitted contention fact. Parent-limit reasons retain precedence. The established exporter regenerated only that enum in the accounting component; 568 OpenAPI paths/392 schemas and both turn-v2 hashes are unchanged.

## User-visible behavior

The lazy accounting section shows Used, In use now, Uncertain, Set aside for recovery, Remaining for new work and each try's reported/uncertain outcome. The setup explanation is distinct from own allowance and shared capacity. All six lazy accounting bundles contain 39 matching keys; shared-capacity text promises no continuation in any language. Polling, stale/parent-ahead notices, principal/selection guards and no-control behavior are preserved. No accounting reader/strings were moved into the root/sidebar bundle.

## Review findings and focused regressions

| Finding | Final disposition |
| --- | --- |
| A, important: setup confused with capacity; continuation promise | Corrected in pure model, DTO, generated contract, parser, rendered section, six locales and browser assertions. Domain and rendered regressions failed first, then passed. |
| B, important: evidence rolled back by handoff caps | Corrected with an insert-triggered, one-time bounded exception. Six regressions failed under both caps, then passed, including exact row/receipt-byte charging, replay and continued ordinary-command refusal. |
| C, minor: final releases/identity/unavailability | Corrected for every rejected write and definite refusal, same original holder only; release retries never resend after re-hello. The fresh review found a lost-claim-reply edge, reproduced it and verified its correction. Fresh and recovered claims are tested separately. Protocol 1.0 checks remain. |
| D, minor: payer CHECK disabled forever after overrun | Corrected with reconciled monotonic arithmetic excess and a new level 3 DDL pin; the direct SQL regression failed before the change, then passed. Levels 1/2 pins pass unchanged. |
| E, minor: level 1 re-read refusal | Corrected to `accounting_requires_handoff`, consistent with startup. Its focused regression failed first and then passed; level 2/3 binding rules stay unchanged. |
| F, minor: verifier and coverage gaps | Corrected receipt/operation/applied and non-arithmetic closure checks; four corruption regressions failed first, then passed. Closed-attempt re-hello isolation is covered. The independent fuzz oracle is retained separately rather than copied into a redundant broad suite. |

The original design review was approve-with-changes (1 critical, 5 important, 8 minor); revision 2 applied its findings but was not re-reviewed. The original implementation review of `fc48638..63a9214` found 0 critical, 2 important and 6 minor. A **fresh Codex reviewer** reviewed this fix delta without inherited chat history, changed no tracked files and independently re-reviewed its additional claim-identity correction. Final outcome: **0 critical, 0 important, 0 minor production findings open**, ready for final gates, without qualification waiver. No Fable session or unavailable integration is claimed resumed.

Independent evidence is distinct from controller runs: initial domain/ledger/wire 35 passed before the later claim correction; level 1 regression 1 passed; final wire suite 5 passed including both claim subcases. Its corrected oracle ran 5,250 nominal iterations across 35 seeds with no violations; three altered stores were refused and the unchanged control opened. Full suites/frontend/Linux/browser gates were not run by that reviewer.

The original archived fuzzer's discovery assertion compared a full assignment ID with first characters of strings and never fired. Its earlier conservation results remain evidence; its discovery-agreement claim is not relied on. The reviewed adaptation corrects `aid in disc` and independently recomputes payer excess/non-overrun conservation, in addition to local path changes. Controller reruns below identify this correction explicitly.

## Controller verification

### Final source identity and actual commands

| Identity | Exact value |
| --- | --- |
| Recovered base during controller runs | `c6d126c07a2ac7a3ee3a49cec0f24385a978aa05` |
| Committed code/contract/test fix | `5838613a08f4e0d8171a581b1ce6f6a9e8f6d2c2` |
| Whole N3 code range | `fc486388307660698283495f78a96fb94eea8d97..5838613a08f4e0d8171a581b1ce6f6a9e8f6d2c2` |
| Reviewed/tested source patch SHA-256 over recovered base | `55a3561631f624479a3f6d91390c654372a6670d88aec463faa541a3314d256b` |
| Windows source-content manifest SHA-256 | `f37af4c8408a0e50b3ed3939998dec3b4a88bfb74c29fa95c32c37e23df0c079` |

The full gates below ran on the final **source candidate before the code commit**, while HEAD was the recovered base. Each run logged that base, its working diff and the same source manifest; the tracked-source patch was rechecked unchanged before committing `5838613a08f4e0d8171a581b1ce6f6a9e8f6d2c2`. The subsequent results/ledger/workflow/handoff commit changes documentation only. These are not falsely labelled as commands invoked after that commit. New inventory H069 is a documentation-only service-index amendment added after the gates. The final records themselves are controller-authored, not a second independent review.

`P = C:/tmp/aven-n3/venv/Scripts/python.exe`. Commands use the repository root unless marked `web/`; each gate had its own external runtime home.

| Controller check | Exact command / scope | Actual outcome |
| --- | --- | --- |
| Responsibility + architecture | `P -m pytest tests/responsibility tests/architecture -q -p no:cacheprovider --require-qualified-storage` | **688 passed, 23 skipped, 9 failed**, 164.71 s. All nine failure selectors reproduce at the recovered base. No Linux kill qualification follows from skipped cases. |
| Architecture | `P scripts/check_architecture.py` | Exit 0, `Architecture boundaries: OK`. |
| Import contracts | `C:/tmp/aven-n3/venv/Scripts/lint-imports.exe` | Exit 0; **5 kept, 0 broken**, 1,066 files / 4,053 dependencies. |
| API | `P -m pytest tests/api -q -p no:cacheprovider` | **1,133 passed, 23 skipped, 11 failed**, 5 warnings, 156.50 s. Seven known optional-channel failures plus four additional Windows/plugin cases; all 11 selectors reproduce at base. |
| Generated contracts | `P scripts/verify_responsibility_slice.py --phase contracts --check --qualified-python P` | Exit 0; exporter/generator and turn-v2 preservation checks pass. The earlier generation phase also exited 0. |
| Full frontend | In `web/`: `npm run check` | **Exit 0**, 1,338 Node tests and 1,274 Vitest tests / 179 files pass, lint 0 errors / 51 warnings, i18n parity/audit pass, production build and every unchanged route budget pass. `VITEST_MAX_WORKERS=2`, `NODE_OPTIONS=--max-old-space-size=3072`. |

A post-commit controller check actually invoked at `5838613a08f4e0d8171a581b1ce6f6a9e8f6d2c2` also passed: **40 passed, 0 failed/skipped, 20.79 s**. Command: `P -m pytest tests/responsibility/test_accounting_domain.py tests/responsibility/test_accounting_ledger.py tests/responsibility/test_accounting_wire.py tests/responsibility/test_accounting_http.py tests/responsibility/test_accounting_owner.py::test_level1_accounting_file_appearance_uses_the_startup_refusal -q -p no:cacheprovider --confcutdir=tests/responsibility --require-qualified-storage`, with external home `C:/tmp/aven-n3/post-commit-home`. This adds committed-source evidence without relabelling the pre-commit full gates. Log SHA-256: `968e0af6566fc9cfc0ce3e640975f507dd3218ae065c3ec6ad22f1e9cbd8c73f`.

The first full-web attempt was **aborted**, not a completed gate: the 8 GB host had about 50 MB free, a math-rendering wait timed out, and only the owned npm tree was terminated. The bounded rerun above completed. Its private Python log-tail display hit Windows cp1252 after writing the subprocess result; the actual npm exit is **0** in `frontend.json` and the complete UTF-8 log, including budgets. The display failure is not relabelled as a test result.

All route budgets are unchanged, measured as raw production JS excluding framework/root-shell bytes as the checker defines:

| Route | Actual / budget |
| --- | --- |
| `/chat` | 1,000 / 1,020 KB |
| `/chat/[sessionId]` | 1,000 / 1,020 KB |
| `/settings` | 127 / 840 KB |
| `/knowledge-bases` | 374 / 550 KB |
| `/co-writer` | **317 / 320 KB** |
| `/co-writer/[docId]` | 420 / 515 KB |
| `/learning/reading/[workspaceId]/sessions/[sessionId]` | 1,086 / 1,160 KB |
| `/learning/mastery/[pathId]/sessions/[sessionId]` | 971 / 980 KB |
| `root-app-shell` | **295 / 390 KB** |

### Every required harness phase, separately

Every command was `P scripts/verify_responsibility_slice.py --phase <phase> --qualified-python P`, with no overlap, retries or cross-phase pass inference.

| Phase | Actual outcome |
| --- | --- |
| `handoff` | **Exit 1** in `handoff-model`: 107 passed, 1 skipped, 6 failed (the existing Windows worker cases). The phase's subsequent architecture call, storage, HTTP and process groups were **not reached**; the separate architecture checks above did run. |
| `accounting` | **Exit 1**: 43 passed, 1 failed, 0 skipped. The existing POSIX-mode expectation fails on Windows; the baseline reproduction matches it. |
| `accounting-process` | **Exit 2, NOT RUN**, Linux required. Neither the N3 process file nor its follow-on level 2 process group ran. |
| `browser` | **Exit 0**, desktop + phone emulation: 2 expected, 0 unexpected, 0 skipped, 0 flaky; real backend restarts. Chromium **143.0.7499.4**, Playwright 1.57.0 on Windows. Owned process cleanup and unchanged private frontend inputs verified. |
| `companion-browser` | **Exit 1**, 0 expected, 2 unexpected, 0 skipped/flaky. Desktop stayed at login for 120 s; mobile lacked the coworker launcher after 25 s. This is a failed gate, not qualified by the prior Linux pass. |
| `handoff-browser` | **Exit 2, NOT RUN**, Linux-only kill evidence. |
| `accounting-browser` | **Exit 2, NOT RUN**, Linux-only kill evidence. No final-tree N3 desktop/Pixel 7 kill scenario is claimed. |

Companion investigation: its backend log shows successful login POSTs (200), but desktop did not navigate out of the sign-in page; mobile later did not see `Open coworker`. A profile cold compile took 38 s, but causation was **not established**. The login/companion source was unchanged by N3; no baseline browser reproduction was run, and the failure remains unresolved. Raw report: `C:/tmp/aven-n3/t/aven-browser-evidence-s9wtyv5a/playwright.json`; original responsibility-browser evidence: `C:/tmp/aven-n3/t/aven-browser-evidence-bvc28xl3/`. All owned backend/Next/Playwright processes were confirmed reaped; temporary evaluation homes were removed.

### Baseline comparison and exact Python failures

A read-only source archive of `c6d126c07a2ac7a3ee3a49cec0f24385a978aa05` was extracted to `C:/tmp/aven-n3/baseline` without moving this checkout. The same interpreter and fresh runtime homes reran the failing selections: responsibility selection **9 failed, 36 passed, 1 skipped**; API selection **11 failed, 11 passed**. Failure-selector sets exactly equal the corresponding final-run sets. This was a subset comparison, not a full baseline-suite pass.

Responsibility failures: one unguarded POSIX chmod expectation, two unavailable symlink-privilege cases (`WinError 1314`), and six old worker cases using missing POSIX APIs or stripped subprocess environments (`WinError 10106`, `hello_unavailable`). Windows qualification is outside N3; these were not hidden with new skips or weakened assertions.

Responsibility / architecture failure selectors:

- `tests/responsibility/test_accounting_owner.py::test_missing_or_invalid_accounting_file_refuses_start`
- `tests/responsibility/test_handoff_registration.py::test_registration_path_rejects_symlink_wrong_mode_or_owner[file_symlink]`
- `tests/responsibility/test_handoff_registration.py::test_registration_path_rejects_symlink_wrong_mode_or_owner[dir_symlink]`
- `tests/responsibility/test_planner_worker.py::test_worker_environment_needs_no_storage_path_and_runs_in_empty_cwd`
- `tests/responsibility/test_planner_worker.py::test_guard_terminates_on_socket_to_other_address`
- `tests/responsibility/test_planner_worker.py::test_guard_terminates_on_storage_effects_other_than_open`
- `tests/responsibility/test_planner_worker.py::test_guard_terminates_on_subprocess_exec_or_fork[import os\nos.fork()]`
- `tests/responsibility/test_planner_worker.py::test_guard_terminates_on_subprocess_exec_or_fork[import os\nos.posix_spawn('/bin/true', ['true'], {})]`
- `tests/responsibility/test_planner_worker.py::test_guard_allows_stdlib_imports_and_listener_connection`

API failure selectors:

- `tests/api/test_output_files.py::test_symlink_outside_user_root_is_rejected`
- `tests/api/test_output_files.py::test_absolute_parent_and_symlink_escapes_are_rejected`
- `tests/api/test_partners_channel_schema.py::TestChannelPayloadValidation::test_rejects_a_malformed_discovered_channel_section`
- `tests/api/test_partners_channel_schema.py::TestResolveConfigModel::test_telegram_pairs_with_telegram_config`
- `tests/api/test_partners_channel_schema.py::TestResolveConfigModel::test_slack_pairs_with_slack_config`
- `tests/api/test_partners_channel_schema.py::TestChannelSchemaPayload::test_telegram_payload_shape`
- `tests/api/test_partners_channel_schema.py::TestChannelSchemaPayload::test_slack_dm_subtree_inlined`
- `tests/api/test_partners_channel_schema.py::TestEndpoint::test_telegram_entry_has_secret_fields`
- `tests/api/test_partners_channel_schema.py::TestEndpoint::test_delivery_flags_are_per_channel`
- `tests/api/test_plugins_router.py::test_real_wheel_http_flow_uses_managed_worker_subprocess`
- `tests/api/test_subagents_router.py::test_connect_list_and_disconnect_roundtrip`

The seven `test_partners_channel_schema.py` cases still fail because optional `telegram`/`slack_sdk` dependencies are absent. The additional API cases reproduce on base: two symlink privileges, one `/tmp` versus Windows `\tmp` expectation, and one isolated plugin install exiting 2. The plugin installer uses a stripped environment; its detailed failure was not repaired in this N3 change. These additional cases were investigated and compared rather than automatically classified as the seven known failures.

### Controller fuzz and tamper reruns

The controller reran the archived `review3/fuzz.py` through the reviewed adaptation: local paths, corrected discovery-ID assertion and independent payer-excess reconciliation. Original archive bytes were retained. Each mode ran seeds **0–94**, 100 nominal iterations each, on the final source: **285 runs / 28,500 nominal iterations** total. No violation, unexpected exception/bad code, conflict acceptance or discovery/refusal disagreement was logged; success was checked from full logs, not merely the probe's exit code.

| Corrected probe command | Result |
| --- | --- |
| `P .../completion/corrected_fuzz.py 95 100 one` | Exit 0; 434 admitted claims, 177 late rows (6 late overruns), 22 `overrun_recorded` outcomes. |
| `P .../completion/corrected_fuzz.py 95 100 wide` | Exit 0; 452 admitted claims, 175 late rows (4 late overruns), 29 `overrun_recorded` outcomes. |
| `P .../completion/corrected_fuzz.py 95 100 wide-range` | Exit 0; 472 admitted claims, 182 late rows, 23 `overrun_recorded` outcomes, 7 out-of-range refusals; `range_limit=60`. |
| `P .../completion/original_adapted_tamper.py` | Exit 0; held-to-released with matching aggregates, forged late evidence and aggregate-only corruption each refused `incompatible_stored_context`; trigger-recreated unchanged control opened. Only local paths differ from the original tamper probe. |

This is an independent numerical oracle over real SQLite legs/rows followed by the production verifier, not the production verifier used as its own sole oracle. It is not real-process Linux or live provider qualification.

### Retained evidence and log identities

New controller logs/metadata and the independent final review remain local and ignored under `.superpowers/sdd/slice_03_accounting/completion/` and `completion-review/`; they are **not** contained in the previously committed ZIPs and were not pushed as private evidence. The results below retain exact log hashes and commands/counts for transfer/reproduction. The independent report is `completion-review/final-review.md`.

| Controller log | SHA-256 |
| --- | --- |
| `responsibility-architecture.log` | `12c3745555ce7788b541bb4dd3b2ef3d62238023beae1816581907914e0b6d37` |
| `architecture.log` | `3179766030ac82e7a24af231789f04172f7d436d61bf46472c4d9992e46f9c61` |
| `imports.log` | `81977922db6ab6e902645b61c8728daa1a43d25ba7d0d91b6c9f6b7d8770c3c9` |
| `api.log` | `c6ac91f01d618fc1dc30a6144077e42d0003fe3fbfaa0d7b87983cc1f7567786` |
| `contracts.log` | `90b394aee175ad1b0068f8d50ff300c8037925acece5872dce369fdce02947df` |
| `frontend.log` | `63ee48570608f3aa0ed24d8179c8af968904207ef1553214809fce4fa0fe491a` |
| `handoff.log` | `e3c539141bc2cc37129e66d3b71565aa0d17350b0c8c3f17213a4dcb858b65b9` |
| `accounting.log` | `e66600f601b91eecfa88573dce7c1f5f01345be855c18afbc48a7d9d33764abc` |
| `accounting-process.log` | `c5b83c9c04e6a37ed380b7d80066e34b7ca7371686d51342a6c1076a96d575d9` |
| `browser.log` | `fd5c7031bf241f881440ffc57a28f5a5ad72dc31e622aac766f6ac154c90e27e` |
| `companion-browser.log` | `8f3f1789eb669ac64209c215fed406003192fec3cd7ab22a2b2f89ef9e44b2be` |
| `handoff-browser.log` | `fdbe370bc421d201c0b5756ecf4949f43a1ca71978f9bdf660e381431017e7d3` |
| `accounting-browser.log` | `8f6fcc7698b10e0358edac03ed1475b0e8fbbefd002a49a2578e4264f0ebffe6` |

Independent final-review SHA-256: `a148300083a3d15a9365774be6ed9c8fdc167ac2a788178048ceca23c3a3b01e`.
 Earlier handoff results are historical only: Linux CPython 3.13.18/SQLite 3.53.1, 687 fast tests at `d02a6d3`, five accounting process tests at `63a9214`, and agent-reported harness/browser/fast-web checks. They do not qualify this corrected tree.

The resumption host is Windows, CPython 3.13.15 linked to SQLite 3.53.1, Node 24.14.1, Next 16.2.3, Playwright 1.57.0 and Vitest 4.1.11. `requirements/dev.txt` was installed in `C:/tmp/aven-n3/venv`; the existing web dependencies were reused. All final gates and exporter runs began with fresh external `DEEPTUTOR_HOME` directories; focused regressions used an external home plus per-test temporary fixtures. No repository-local runtime data was created. No WSL or Docker/Linux runtime was available. One heavy workload ran at a time; the first full-web attempt was terminated for memory exhaustion, then the exact full command was rerun with two Vitest workers and a 3,072 MiB Node heap, without changing assertions, timeouts or budgets.

## Amendments and deviations

The [design amendment](slice_03_accounting_design_and_plan_2026-11-15.md#18-n3-resumption-amendments--2026-11-16) and machine inventory H061–H069 record the review corrections and omitted T8 ownership. In particular `spec/backend/api-contracts.md` and `api-index.md` were already edited but absent from T8 inventory rows; they are now explicit. Tooling, manifest, README, handoff and design/inventory amendment paths are also inventoried. The service index now states fourteen current modules; the historical Slice 2 count of twelve remains labelled historical.

| Departure from revision 2 / plan | Disposition |
| --- | --- |
| Out-of-range report closes the attempt instead of record-only | Retained and documented; failed/proposal_rejected closure is now verified against its receipt. |
| File, binding and stored-row mismatches share accounting_binding_mismatch | Retained except E: accounting without handoff consistently reports accounting_requires_handoff. |
| Empty payers accepted; duplicate members within one payer refused | Retained; no/ambiguous payer blocks claim and the UI explains setup. |
| Waiting computed only for an eligible queued current assignment | Retained; handoff explains other ineligibility. |
| --claim-first is a forced first discovery pass, not direct claim | Retained as the actual fixture behavior. |
| accounting-process also reruns level 2 Slice 2 process tests | Retained; recorded separately from accounting and browser phases. |
| accounting-browser is Linux-only | Retained; no Windows kill qualification added. |
| Ten accounting tables rather than T2's nine | Corrected in ownership and this amendment. |
| Five process-test names retained, with pause/late, revision/isolation folded in | Retained; source coverage is not a new final-tree process pass. |
| Final English differs from indicative design wording | Retained with accurate setup/capacity text in six languages; no internal worker/payer vocabulary added to the section. |
| Narrow operational-cap exception, excess column, stronger verifier and worker retry handling | Accepted engineering corrections under the explicit resumption; no owner architecture decision changed. Fresh-only level 3 compatibility limitation is explicit. |
| Real-listener test used zero-delay retries during a sweep | Corrected to production retry timing; zero-delay retries could exhaust all attempts on worker_busy before the sweep finished. No production deadline was relaxed. |
| Original discovery oracle was ineffective | Corrected and extended in review/controller private copies; original archive bytes preserved and earlier evidence not overstated. |
| Linux paths/toolchain unavailable in this Windows session | Recorded as an environment limit; no emulation, skipped process test or earlier Linux run is promoted to final qualification. |

## Requirement and acceptance coverage

All coverage remains partial and synthetic: D10 attempt/parent/payer reservation, attribution, settlement and conservative unknowns; LOCAL-W05/W08/W12 for the metered units and revisions; GF-06 for current legs/integrity; REL-06/07/08 for atomic admission, bounds and evidence; DOM-Q05/06 for pinned shared scope and original/late settlement. FX-BUD-01 is exercised at a three-slot payer in storage; production owner commands are serialized. FX-BUD-04 is partial: unknowns persist, but nothing spends or exhausts recovery maintenance. FX-BUD-02 needs children/delegation, FX-BUD-03 needs N6 standing policies; neither is satisfied. No acceptance scenario A–G, full U2 outcome, or whole AVEN requirement is claimed passed.

## Remaining limits, owner items and next step

No real user work executes. Not delivered: model tokens, money/live provider metering, real providers/tools/computer/effects, grants, spending recovery reserve or payer reserve, budget changes on revision, in-place upgrade, backup/restore, Windows qualification, or commands resolving killed/restart-closed workers' missing reports. Level 2 still runs only the cost-free synthetic kind without accounting; any real-cost kind must require level 3 or later. Several simultaneous outstanding reservations are storage-only tests; owner-thread operations remain serialized. Ordinary handoff-capacity refusal, physical storage/transaction failures and swallowed sweep exceptions remain documented operational limits. No hard live-cost guarantee follows.

Owner decisions S3-D1–D3 remain as selected. The owner explicitly instructed on 2026-11-16: "for now do over this machine later i will change". Continue and deliver from the current Windows machine; Linux qualification is deferred until that environment change, not waived or passed. Delivery inspection, the unresolved companion browser gate, final Linux qualification and prior Slice 2/companion release items remain. S3-D3 already confirms the Slice 2 fixture limits; no duplicate numeric-policy decision is requested. No new numeric policy, design approval, merge or deployment is inferred. The immediate continuation is the exact unqualified gate entry point in the updated handoff. **N4 is next in programme order**, with its own D06 dispatch ordering and D13 approval matrix, and has not been started here.


## Git delivery

Code, contracts, copy and regression tests are committed normally at `5838613a08f4e0d8171a581b1ce6f6a9e8f6d2c2`. This results file, the programme ledger, workflow update and refreshed session handoff form its documentation-only follow-up. Both belong on the existing `work` branch and are delivered to `origin/work` with a normal push after fetching; no merge, force-push, deployment, extracted private evidence or N4 code is included. The final recording commit is identified by this file's Git history rather than an impossible self-referential commit hash. The controller verifies the pushed tip/upstream and clean tracked working tree after the push.
