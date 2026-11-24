# Slice 2 results: synthetic planner handoff and recovery

Date: 2026-11-15. Branch `work`, implementation range `6b73759..c14d7ce`. This record closes the implementation of [the Slice 2 plan](slice_02_planner_handoff_plan_2026-11-15.md) under [the design, revision 3](slice_02_planner_handoff_design_2026-11-15.md) and [owner selections S2-D1 to S2-D4](slice_02_owner_decisions_2026-11-15.md). It authorises no merge, deployment, production activation or next slice.

## What was delivered

A separately run worker process can now take one bounded unit of planning work for an admitted responsibility and return a synthetic plan proposal, entirely through the ledger owner:

- **Ledger.** A store created with a handoff registration file is schema version 2: the version 1 tables plus worker instances, planning assignments, attempts, checkpoints and worker receipts. A store created without the file is version 1 with byte-identical schema (its hash is pinned by a test).
- **Owner.** Worker commands run on the owner thread under `G`, one at a time, with their own budget. Leases are held in memory on a monotonic clock. An owner restart closes earlier attempts before any worker command is accepted. A sweep closes lapsed attempts; reads never write.
- **Private listener.** A second listener on `127.0.0.1`, started only for a version 2 store and closed before the owner. Requests and responses are HMAC-signed with a strictly increasing sequence per worker instance.
- **Worker.** `python -m deeptutor.workers.synthetic_planner`: a signing loopback client, a deterministic U2-shaped planner, and a guard that exits on storage or non-listener network access. It continues from verified checkpoints of earlier attempts.
- **User view.** One additive read, `GET /api/responsibilities/v1/responsibilities/{id}/planning-handoff`, and a section on the detail page labelled as a synthetic exercise whose plan is not adopted. It shows ownership, fence, last contact, last checkpoint and observation time separately from the parent state.
- **Unchanged.** The parent stays `waiting / execution_unavailable`; `execution_supported` stays `false`; every Slice 1 response, state, control and feed event is as reviewed. Nothing executes the plan. No model, provider, tool, computer or external effect exists.

## Verification

All runs are on a Linux cloud container (CPython 3.13.18, SQLite 3.53.1, Node 24, Chrome for Testing 153 under Playwright 1.57.0). This is **not** the pinned Windows or Chromium 143 qualification.

| Check | Tree | Outcome |
| --- | --- | --- |
| `pytest tests/responsibility tests/architecture --require-qualified-storage` | `e14c386` | 674 passed (320 before the slice) |
| `scripts/check_architecture.py`, `lint-imports` | `e14c386` | OK; 5 contracts kept |
| `verify_responsibility_slice.py --phase handoff` (model, storage, HTTP, real-process groups) | `92e6f69` | exit 0; 17 real-process tests |
| Unprivileged-user probe inside that phase | `92e6f69` | run, passed: as `nobody`, opening the store failed (`PermissionError`, SQLite `OperationalError`); the worker still completed through the listener |
| `--phase handoff-browser` (desktop and Pixel 7, one scenario each through a kill and replacement) | `c14d7ce` working tree (by the bundle-fix agent), `92e6f69` (by the controller) | exit 0; 0 outbound requests |
| `--phase browser` (Slice 1) and `--phase companion-browser` | `92e6f69` | exit 0, exit 0 |
| `pytest tests/api` | `92e6f69` | 1137 passed, 23 skipped, 7 failed: the known `test_partners_channel_schema.py` cases (optional packages absent) |
| `npm run check` (full) | `92e6f69` | **exit 1**: `/co-writer` 321 KB against 320 KB |
| `npm run check` (full) | `c14d7ce` working tree before commit | exit 0; `/co-writer` 317 KB, root shell 295 KB |

Final-tree gates, run by the controller at `ae42ff2` with nothing else running (the two later commits change only this record and one code comment): full `npm run check` exit 0 with every route budget passing; `--phase browser` exit 0; `--phase companion-browser` exit 0; `--phase handoff-browser` exit 0.

Real-process observations, measured in the first T7 run before the fix round (the load fixture was changed afterwards and the figures were not re-measured): two worker processes yielded one owner; a worker killed with `SIGKILL` after a checkpoint left it in place, reads showed `expired` without changing any version, the owner closed the attempt about 34 s after the kill, and the second worker continued from the checkpoint; 89 user controls under maximum worker load completed in at most 0.231 s.

## Evidence items of design section 5

| # | Evidence | Where |
| --- | --- | --- |
| 1 | Lost and duplicate claim replies, owner crash after commit | `test_handoff_process.py` |
| 2 | Two claimers, one owner | `test_handoff_process.py`, `test_handoff_ledger.py` |
| 3 | Stale fence, attempt, instance, incarnation; write after expiry | `test_handoff_ledger.py`, `test_handoff_listener.py`, `test_handoff_process.py` |
| 4 | Pause, cancel, revision, account removal close the attempt | `test_handoff_process.py`, `test_handoff_owner.py`, `test_handoff_access.py` |
| 5 | Killed worker; replacement continues from the checkpoint | `test_handoff_process.py`, browser scenario |
| 6 | `expired` shown by reads that never write; fence committed by sweep | `test_handoff_process.py` |
| 7 | Owner restart closure; committed work rediscovered | `test_handoff_process.py` |
| 8 | Worker does not, and as an unprivileged user cannot, open storage | guard tests, unprivileged probe |
| 9 | Credential separation both ways; unsigned and replayed requests | `test_handoff_listener.py`, `test_handoff_process.py` |
| 10 | Second user denied the view; discovery reveals no scope | `test_handoff_http.py`, `test_handoff_process.py` |
| 11 | Controls keep their deadline under worker load | `test_handoff_process.py` |
| 12 | Listener only for version 2, loopback, port conflict, closes first | `test_handoff_listener.py`, `test_handoff_process.py` |
| 13 | No re-offer after a recorded proposal; checkpoint reuse after pause | `test_handoff_process.py` |
| 14 | View names the parent version; transient account failure closes nothing | `test_handoff_http.py`, `test_handoff_process.py` |

## Reviews

| Review | Outcome |
| --- | --- |
| Design revision 1, fresh independent reviewer | Reject: 4 critical, 10 important |
| Design revision 2, same reviewer | Approve with changes: 0 critical, 7 important. Revision 3 applied them; revision 3 was **not** re-reviewed |
| File-level plan | **Not independently reviewed**, by owner instruction of 2026-11-15 to stop planning and implement |
| Backend implementation (`6b73759..3db1018`), fresh independent reviewer | Approve with changes: 0 critical, 3 important, 6 minor |
| Fix round re-review, same reviewer | Approve with changes: **0 critical, 0 important**; 2 new minor |
| Web section, browser scenario, harness, contracts | Not independently reviewed; verified by tests and controller inspection |

## Amendments and deviations from the plan

1. **Amendment 01.** `tests/responsibility/test_integration.py` pinned exactly six public operation ids; the additive read required adding `responsibility_v1_planning_handoff_get`. Outside the inventory.
2. **Amendment 02.** Inventory rows G080 to G087 added for `web/locales/<6>/handoff.json`, `handoffStrings.ts` and `handoffApi.ts`. The handoff reader had been pulled into the sidebar chunk of every workspace route and broke the `/co-writer` budget; the code and its 50 strings now load only with the section. Budgets unchanged.
3. Locale keys are `responsibilitiesHandoff.*`, not `responsibilities.*`, so the existing key-set assertion stays unmodified.
4. Fix-round changes beyond the plan text: every handoff row is charged 256 bytes plus payload against the handoff budget, with per-worker caps on instances and receipts; `hello` is rate-limited at the discovery interval; listener challenges expire; sequence entries exist only for helloed instances; the sweep also closes open attempts that have no lease; the guard denies delete, rename, truncate and mode changes. The plan and design text were not edited to match; the owning contracts were.
5. The browser scenario logs the `expired` label but does not require it (seen in 4 of 6 project-runs; the window before the sweep is a few seconds). The state is asserted by the real-process test.
6. S2-D5 fixture limits were implemented exactly as proposed in the design, under the owner's coding go-ahead; they were not separately confirmed.

## Residuals

- One worker's checkpoint payloads can exhaust the handoff budget the other worker needs. User controls are unaffected. The `_worker_share` docstring overstates what is enforced.
- If the first account's check took 250 ms or more, discovery could keep returning nothing. Measured checks take about 2.4 ms.
- No rate limit on listener challenges; a local unauthenticated caller can replace the outstanding challenge. The 100-candidate scan cap is unchanged. A capacity refusal rolls back a closure in the same transaction; the sweep then completes it.
- The shared secret is stored in plain text in an owner-only file. Evaluation-grade only.
- **Windows is unqualified for the handoff.** Nothing in this slice was run on Windows. The registration file's owner-only permission check is enforced on POSIX only and is skipped on Windows, and the kill tests use `SIGKILL`. Without a registration file the Slice 1 code paths are unchanged on every platform.
- No in-place upgrade of a version 1 store.
- `npm run check` showed unrelated timing failures (Mermaid, partner chat) under parallel load in two runs; they pass alone and on rerun.

## Requirement coverage

Partial, for subordinate records only: D03 access, D05, D07; CAP-01, CAP-04; LOCAL-W06, W07, W08, W09 (checkpoint reuse) and the canonical-write half of W11; B-LR01 and the display rule of B-LR03; GF-07, GF-11; scenario F for the two new surfaces.

Not covered: LOCAL-W04, W05, W10, W12; CAP-02; GF-04; the new-effect half of B-LR02; B-LR04; every A, C, D, E scenario. Fixtures FX-AGE-01, 02 and 04 are not satisfied by this slice (S2-D3). No acceptance scenario is passed by this slice.

## Private evidence

`slice_02_evidence_2026-11-15.zip` in this directory holds the research digests, the four review reports and the final phase logs. It extracts to `.superpowers/sdd/slice_02_planner_handoff/`. Browser screenshots from the runs were in the container's temporary directory and are not retained.

## Still for the owner

1. Inspect the delivery; nothing is merged or deployed.
2. Decide whether Linux and Chrome 153 evidence suffices or a Windows run is required.
3. Decide whether the plan and the web and harness code need the independent review they did not get.
4. Confirm the S2-D5 limits as implemented.
5. The programme continues with N3, whole-parent accounting, under the owner's instruction of 2026-11-15 to complete the remaining work; its ceiling scope and fixture numbers will be put to the owner as one question round.
