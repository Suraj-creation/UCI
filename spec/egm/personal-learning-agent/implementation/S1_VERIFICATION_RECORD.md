# S1 "Verified later check": verification record (T17)

Task T17 of [FIRST_SLICE.md](../FIRST_SLICE.md) section 13: final verification and rollback rehearsal for the exact candidate named below. Written by the S1 release engineer for the independent implementation review and for the owner's pilot opening record (X9). It changes no product code. Where it found a defect it records it in "Defects and gaps found" and does not fix it.

**How to read this record.** Four kinds of evidence are kept apart on purpose, and only the first two exist today:

| Kind | What it is | Status in this record |
| --- | --- | --- |
| Implementation status | Code and contracts on the candidate commit, with the owner's decisions applied | Built for the S1 scope in the notes. Eight open findings D1 to D7 and D9 (section 8) remain: the X6 web failures, two partly unasserted cases, three spec-text disagreements, and a pre-existing companion layout failure (D8, the stale browser audit, was closed by FINAL round 1) |
| Fixture evidence | Tests, packaged browser audits and rehearsals on fresh temporary homes and seeded copies, with synthetic clocks and fake models | Sections 3 to 7 |
| Live canary | One consenting, operator-attested adult, one workspace, the approved Linux host, a live provider (X3, AC-43) | **Not run.** Not runnable here: no live provider, no approved host, no real data |
| Measured pilot | The D-6 cohort (7 days of consented shadow, 14 days of visible accrual, up to 21 days of read-only follow-up) | **Not started.** Nothing in this record measures learning |

Nothing here is a claim that G2 is met. G2 is not met before X3 and X9 (FIRST_SLICE.md 3.2, "Order of qualification").

## 1. Candidate and environment

| Item | Value |
| --- | --- |
| Repository, branch | `/home/user/UCI`, `claude/affectionate-maxwell-27vh8y` |
| Candidate revision under test | `a80342c69e6802e6268d490784a25e577a12f4ee` ("docs(s1): B9 verification"), working tree clean at the start, equal to `origin/claude/affectionate-maxwell-27vh8y` |
| This record | Added by the commit that follows the candidate. It is the only file that commit changes, so the candidate's product code and tests are exactly those tested here |
| S1 base (pre-S1 code used for the v2 rollback probe) | `1e6881c4434dd29e0f82d0f8fe81801d6734ecfc`, the parent of the first S1 commit `69311f4` |
| Host | Linux 6.18.44 x86_64, 4 CPUs, 15 GiB, sandbox build host (not the pilot host) |
| Python 3.13.18, pytest 9.1.1, import-linter 2.17 | Node v22.23.5, npm 10.9.9, Playwright 1.57.0, Chromium at `/opt/pw-browsers/chromium` (pre-installed, no `playwright install`) |
| Isolation | Every backend run used `DEEPTUTOR_HOME=$(mktemp -d)` and `-p no:cacheprovider` with `timeout`. Rehearsals used their own temporary homes. `.env`, `data/` and keys were never read. No network or live-provider test ran |

## 2. Gate summary against FIRST_SLICE.md 3.2

| Gate | Result on this candidate | Where |
| --- | --- | --- |
| X1 every section 10.3 case at L2 on Linux | **Not fully closed.** 65 of 68 cases pass with the cited tests. AC-16 and AC-57 pass with one clause each not asserted (partial). AC-43 is the live canary (X3) | 5 and 8 |
| X2 packaged audits (`offer-review` with `native_check = false`, `native-check` with `native_check = true`) | `native-check-browser`: exit 0; expected 1, unexpected 0, skipped 0, flaky 0; 23.3 s. `offer-review-browser`: exit 0; expected 1, unexpected 0, skipped 0, flaky 0; 47.9 s. The older `study-review-browser` audit, not one of the two X2 audits, **fails on a stale assertion (D8)** | 4.3 and 8 |
| X3 one-adult canary | **Not run** (operator and live gate) | 9 |
| X4 rollback rehearsed on a copy | **Done on seeded temporary copies** (flags, code rollback with `fence-restore` and the v2 claim query, restored v3 cold cut, purge-copy). **Not done on the real host** | 6 and 9 |
| X5 contracts updated | The five named contract files each carry a dated S1 section (`api-responsibilities.md` "S1 verified later check", `api-practice.md` "S1 provenance and read helpers", `api-learning-offers.md` "S1 note: offers and due notices are separate consents", `features-responsibilities.md` "S1 verified later check", `multi-user.md` "S1 student-entitlement seam, off"); `python scripts/export_frontend_contracts.py --check` exits 0 and the contract export tests pass (23). This record checked that the sections exist, not their line citations, which drift | 4.1 |
| X6 layering and `npm run check:fast` | `check_architecture.py` OK and `lint-imports` 5 kept, 0 broken. **`npm run check:fast` FAILS** on 9 tests that fail identically before S1 (D1) | 4.2, 4.4, 8 |
| X7 turn recovery regression set | 13 passed | 4.1 |
| X8 journal-mode probe on the upgraded file | `wal` on every upgraded rehearsal file (rehearsal A1 and A5). The pilot file itself is the operator's to probe | 6 |
| X9 pilot opening record | Owner's record, not produced here | 9 |

## 3. Method

- Backend: every test file named in section 10.3, the AC-47 set and the files the notes added, each in a focused group with a fresh home and a timeout.
- Web: the S1 spec files, the whole `check:fast` chain, and each of its steps run separately so a failure in one does not hide the others.
- Browser: the packaged-runtime phases of `scripts/verify_responsibility_slice.py`, which build the packaged frontend from the working tree and drive the evaluation app. The harness calls Playwright with `--retries=0`, and the Playwright config records a trace only `on-first-retry`, so no trace is ever recorded (equivalent to `--trace off`; the harness does not pass a trace flag and none was added).
- Rehearsals: driver scripts kept in the session scratchpad (not committed, by the task's rule that only this file is committed). They seed through the same fixtures the tests use (`legacy_store`, `seed_v3_rows`, the identity module with a configured bootstrap admin) and run the **real command line** `python -m deeptutor_cli.main study-review ...` (the module behind the `deeptutor` console script, which is not on `PATH` here) in a subprocess with `DEEPTUTOR_HOME` set. Output is counts and outcomes only; account ids are labelled `<pilot-a>` and so on, and each command's output was checked for any raw account id or learner title (none appeared).

## 4. Commands and results

### 4.1 Backend (pytest)

Each command was `cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && timeout <300|600|900> python -m pytest <files> -q -p no:cacheprovider`.

| Files | Passed | Failed | Skipped | Time |
| --- | --- | --- | --- | --- |
| `tests/responsibility/test_study_review_ledger.py` | 90 | 0 | 0 | 7.6 s |
| `tests/responsibility/test_study_review_checks.py` | 58 | 0 | 0 | 0.8 s |
| `tests/responsibility/test_study_review_notices.py` | 57 | 0 | 0 | 3.3 s |
| `tests/responsibility/test_study_review_guidance.py` | 23 | 0 | 0 | 4.0 s |
| `tests/responsibility/test_study_review_execution.py` | 62 | 0 | 0 | 5.4 s |
| `tests/responsibility/test_study_review_native_check.py` | 159 | 0 | 0 | 27.9 s |
| `tests/responsibility/test_handoff_access.py` | 24 | 0 | 0 | 2.1 s |
| `tests/responsibility/test_study_review_live.py` (opt-in live provider) | 0 | 0 | 1 | 0.0 s |
| `tests/cli/test_study_review_cmd.py` | 34 | 0 | 0 | 3.7 s |
| `tests/multi_user/test_entitlements.py` | 23 | 0 | 0 | 4.8 s |
| `tests/api/test_practice.py` | 37 | 0 | 0 | 3.6 s |
| `tests/api/test_learning_offers.py` | 10 | 0 | 0 | 1.9 s |
| `tests/api/test_continue.py` | 9 | 0 | 0 | 1.3 s |
| `tests/services/cron/test_cron_service.py` | 26 | 0 | 0 | 1.3 s |
| `tests/agents/chat/test_agent_loop.py` | 125 | 0 | 0 | 58.4 s |
| `tests/agents/question` | 57 | 0 | 0 | 1.9 s |
| X7 / AC-47: `tests/app/test_waiting_turn_recovery.py tests/app/test_blocked_session_reclaims_itself.py tests/runtime/coordination/test_journal_recovery.py` | 13 | 0 | 0 | 2.0 s |
| `tests/responsibility/test_study_review_native_crash.py` (AC-3P, AC-64 process kill, real subprocess and SIGKILL) | 9 | 0 | 0 | 119.1 s |
| `tests/app/test_turn_owner_policy_metadata.py` (AC-18 server part, not in the 10.3 file column) | 11 | 0 | 0 | 3.0 s |
| `tests/api/test_frontend_contract_export.py tests/responsibility/test_handoff_compat.py tests/responsibility/test_integration.py` | 23 | 0 | 0 | 14.6 s |
| **Total, 20 invocations** | **850** | **0** | **1** | |

- T18 command from the plan: `timeout 300 python -m pytest tests/cli/test_study_review_cmd.py tests/responsibility/test_study_review_ledger.py -q -p no:cacheprovider -k "fence or purge"` gave 52 passed, 72 deselected. The selection collects 33 tests with `purge` and 24 with `fence` in their id, so it exercises both.
- `python scripts/export_frontend_contracts.py --check` exits 0, and the working tree stayed clean (no regenerated schema).
- The skipped test is the AC-43 live provider run, skipped by design. It is the only skip.

### 4.2 Layering

| Command | Result |
| --- | --- |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | `Contracts: 5 kept, 0 broken.` |
| `cd web && npm run architecture:check` (dependency-cruiser, `.dependency-cruiser.cjs`) | no dependency violations found (1053 modules, 3542 dependencies) |

### 4.3 Web and browser

`cd /home/user/UCI/web`:

| Command | Result |
| --- | --- |
| `npm run check:fast` | **exit 1.** Runs `contracts:check`, `architecture:check`, `typecheck` (all pass), then stops at `test:node` |
| `npm run contracts:check` | exit 0 |
| `npm run typecheck` | exit 0 |
| `npm run test:node` | 1623 pass, **1 fail**: `the loader vets the stored status and skips subscribing to a stale turn` (`chat-idle-recovery`) |
| `npm run test:unit` (`vitest run`, whole suite) | 243 files pass, **2 fail**; 2028 tests pass, **8 fail** (`explainer-workspace-delivery.spec.tsx` 6, `handoff-effect-replay.spec.tsx` 2) |
| `npm run lint` | exit 0, 0 errors, 52 warnings (literal UI text; the notes record the same 52 as pre-existing for B8) |
| `npm run i18n:check` | exit 0 |
| `npx vitest run tests/guided-review.spec.tsx tests/practice-workflow.spec.tsx tests/study-review-due-checks.spec.tsx tests/responsibility-inbox.spec.tsx tests/study-review.spec.tsx tests/companion-conversation.spec.tsx tests/study-review-guided-api.spec.ts` | 7 files pass, 222 tests pass, 0 fail |

The nine failures are not S1's. D1 in section 8 gives the evidence.

Packaged Playwright phases (`PW_CHROMIUM_PATH=/opt/pw-browsers/chromium python scripts/verify_responsibility_slice.py --phase <phase>`, `--workers=1 --retries=0`, trace never recorded):

| Phase (spec) | Result |
| --- | --- |
| `native-check-browser` (`web/tests/e2e/native-check.audit.ts`, X2 with `native_check = true`; per the B9 notes: journey steps 4 to 9 at 412 px, 320 px passes, reminder, Due checks, Continue chip, cue-free check, keyboard submit, one Practice event with `origin`, Practice caption) | exit 0; expected 1, unexpected 0, skipped 0, flaky 0; 23.3 s |
| `offer-review-browser` (`web/tests/e2e/offer-review.audit.ts`, X2 with `native_check = false`) | exit 0; expected 1, unexpected 0, skipped 0, flaky 0; 47.9 s |
| `study-review-browser` (`web/tests/e2e/study-review.audit.ts`, the older cross-device audit, run because B5 and B7 changed the availability payload and the guided page) | **Before FINAL round 1:** exit 1; expected 0, unexpected 1; 3.5 s; failed at line 130 (`reason: ""`, D8). **After (FINAL F4):** line 130 uses `toMatchObject`; the next run failed at line 270 on a second stale assertion (five "Show answer" buttons; the last question is held back from a private result until the later check, S1 AC-10, so four are shown), fixed; the run then passed: exit 0; expected 1, unexpected 0, skipped 0, flaky 0; 33.2 s. The Continue restore across signed-in browsers and the coworker panel journey now run on this candidate |
| `learning-offers-browser` (`web/tests/e2e/learning-offers.audit.ts`, run because the offers contract note changed) | exit 0; expected 1, unexpected 0, skipped 0, flaky 0; 46.7 s |
| FINAL round 1 re-runs on the candidate with `can_remind` (`GuidedSchedule.tsx` changed) | `native-check-browser`: exit 0; expected 1, unexpected 0, skipped 0, flaky 0; 22.5 s. `offer-review-browser`: exit 0; expected 1, unexpected 0, skipped 0, flaky 0; 47.6 s |
| `companion-browser` (`web/tests/e2e/companion.audit.ts`, run on the candidate at the whole-slice reviewer's request) | exit 1; expected 1, unexpected 1; the second test fails at `companion.audit.ts:1026` (`de 206: children outside the dialog`: three SVG elements right of the dialog box at 200 % zoom in German). **The same failure with the same offenders reproduces on the pre-S1 commit `1e6881c`** (run in a clean worktree), so it is not caused by S1; it is a known pre-existing layout failure (D9) |

FINAL round 1 re-runs (fresh `DEEPTUTOR_HOME`, `-p no:cacheprovider`): the 14 files of the reviewer's combined run plus `tests/logging` and `tests/api/test_frontend_contract_export.py` in one session: 664 passed (the combined session no longer fails `test_notice_and_schedule_logs_carry_identifiers_and_states_only`, F9); `test_study_review_native_crash.py` and `test_study_review_live.py`: 9 passed, 1 skipped; `python scripts/check_architecture.py`: OK; `lint-imports`: 5 kept, 0 broken; `export_frontend_contracts.py --check` and `npm run contracts:check`: pass; web: the 8 S1 spec files 321 passed, `typecheck`, `architecture:check`, `lint` (0 errors), `i18n:check` pass. `test:node` still fails one test (`the loader vets the stored status and skips subscribing to a stale turn`, D1), and `test:unit` fails 8 tests in `explainer-workspace-delivery.spec.tsx` and `handoff-effect-replay.spec.tsx`, which fail identically on the base commit (a clean worktree of `5fda35f` gave the same 8).

### 4.4 Known pre-existing failures

These failed before S1 and were not touched.

- **Python.** The brief lists 22 tests in `tests/agents`, `tests/services/session` and `tests/services/config` that fail on the base commit in a fresh `DEEPTUTOR_HOME` (missing `agents.yaml`). This record ran those three directories once more on the candidate: `22 failed, 1370 passed, 11 warnings, 5 subtests passed in 103.54s (0:01:43)`. Failures by directory: tests/agents/chat: 2, tests/agents/math_animator: 14, tests/agents/test_base_agent_binding.py: 1, tests/agents/visualize: 2, tests/services/config: 2, tests/services/session: 1. The files in 4.1 do not include them.
- **Web.** `test:node` `chat-idle-recovery` (1): a source-text regular expression expects `String(session.status || "") === "waiting_input"`, and `ChatStateAdapter.tsx` reads `loadedStatus === "waiting_input"`. `git log -S` puts that change in `43c5ead` ("restore Continue across devices"), an ancestor of the S1 base. `test:unit`: `explainer-workspace-delivery.spec.tsx` (6) and `handoff-effect-replay.spec.tsx` (2) fail with identical counts on the S1 base tree (`git archive 1e6881c web` with the same `node_modules`, `npx vitest run` of those two files: 8 failed, 1 passed).

## 5. Acceptance coverage, AC-1 to AC-67 and AC-3P

Result key: **pass** means every cited test passed in the runs of 4.1 and 4.3 (each cited test name was matched against the collected test ids, or against the spec file text for web, by script, and none was missing; every collected test passed). **partial** means a clause of the case is not asserted by any test. **operator/live gate** means it cannot be fixture-proven.

AC-43 is the only case that cannot be fixture-proven: it is the live canary, whose point is the live provider path on the approved host with a real adult (X3). The browser audit rows depend on 4.3.

| Case | Evidence | Result | Note |
| --- | --- | --- | --- |
| AC-1 | `test_route_a_practice_review_runs_the_journey_and_records_one_event`; `test_notice_is_deferred_until_the_window_opens_and_released_within_two_seconds`; e2e native-check.audit.ts journey 4-9 | pass | Fixture. Browser half: X2 `native-check.audit.ts` (see Playwright section). |
| AC-2 | `test_route_a_practice_review_runs_the_journey_and_records_one_event`; `test_the_same_command_replays_and_a_changed_payload_or_stale_version_conflicts` | pass | Fixture. |
| AC-3 | `test_loop_a_cut_after_tx1_recovers_the_original_request_without_recomputing`; `test_loop_a_cut_after_the_practice_commit_recovers_the_event_and_the_original_receipt`; `test_loop_a_cut_after_tx2_leaves_one_recorded_link_and_one_event`; `test_route_a_process_death_at_each_cut_recovers_one_event_and_the_original_request` | pass | Fixture (in-process cuts, route cuts). |
| AC-3P | `test_a_process_killed_after_tx1_recovers_the_original_request`; `test_a_process_killed_after_the_practice_commit_with_a_resolver_blocked_on_the_key`; `test_a_process_killed_after_tx2_leaves_one_recorded_link_and_one_event` | pass | Fixture, real process kill (`os._exit(97)` and SIGKILL), Linux. |
| AC-4 | `test_route_an_edited_entry_withdraws_the_review_or_refuses_the_link`; `test_loop_an_edited_entry_before_the_write_refuses_native_conflict` | pass | Fixture. |
| AC-5 | `test_route_a_native_review_before_the_check_is_preceded_and_counted_once`; `test_loop_native_review_supersedes_the_notice_after_one_sweep` | pass | Fixture. |
| AC-6 | `test_initial_state_defers_a_due_time_outside_the_window`; `test_notice_is_deferred_until_the_window_opens_and_released_within_two_seconds` | pass | Fixture. |
| AC-7 | `test_the_second_notice_of_a_day_is_capped_without_taking_the_day`; `test_each_workspace_gets_its_own_daily_notice` | pass | Fixture. |
| AC-8 | `test_the_poll_that_observes_a_revocation_fences_without_an_attempt_row`; `test_loop_a_revoked_member_refuses_a_pending_link_access_lost_without_a_write`; `test_route_after_a_revocation_is_observed_every_protected_read_is_a_404` | pass | Fixture. |
| AC-9 | `test_entitlement_seam_is_closed_for_students_with_the_flag_off_and_on`; `test_token_free_recheck_applies_every_slice1_predicate_except_token` | pass | PASS at the access-adapter level (learner preset and learning policy, flag off and on). The route and loop fixtures use a fake access object (B6 deviation 11), so a route/loop run with the real adapter and the flag on is not separately driven. |
| AC-10 | `test_held_back_hides_the_private_check_question_until_the_check_is_done`; `test_a_private_self_assessment_is_stored_once`; `test_route_the_result_hides_the_private_check_question_until_the_check_is_done` | pass | Fixture. |
| AC-11 | `test_heartbeat_renews_the_lease_through_a_200_second_draft_call` | pass | Fixture. |
| AC-12 | `test_restart_requeues_a_working_revision_and_holds_its_reservation`; `test_restart_closes_the_old_attempt_and_the_next_claim_stamps_the_new_incarnation` | pass | Fixture. |
| AC-13 | web `guided-review.spec.tsx` "a Practice objective check shows only the question and options"; web `guided-review.spec.tsx` "a Practice prose check is rated by the learner"; e2e native-check.audit.ts 412/320 px | pass | PASS in jsdom (structure, focus, live region, keyboard). 320/412 px layout is measured only by the X2 browser audit. |
| AC-14 | `test_route_two_clients_one_submits_and_the_other_gets_409_and_the_result`; web `guided-review.spec.tsx` "replaces a stale check control with the other device" | pass | Fixture. |
| AC-15 | `test_expiry_deletes_review_state_resolves_pending_links_and_keeps_recorded_ones` (content deletion and retention, at ledger level); product settlement path: `test_loop_an_expired_review_with_no_event_is_refused_source_unavailable_and_scrubbed`, `test_loop_expiry_passes_no_callback_so_an_expired_link_stays_pending_for_the_resolver`, `test_no_product_code_passes_a_native_event_callback_to_the_ledger` | pass | Fixture. Re-cited by FINAL round 1 (F5): the ledger test exercises the test-only `native_event` callback, not the product reconciler path. |
| AC-16 | `test_non_visible_cohort_checks_signals_without_exposing_records[visible-True-holdout]` | partial | PARTIAL. The existing holdout test proves no offer is shown and every offer action is 404 for the holdout bucket; the clause that native Practice reviews by the member are untouched is not asserted. |
| AC-17 | `test_route_a_check_in_a_review_bound_before_native_check_went_off_still_records` | pass | Fixture. |
| AC-18 | `test_cron_mounts_only_for_a_recorded_adult_owner_off_the_coworker_surface`; `test_a_coworker_send_records_its_surface_and_an_adult_owner`; web `companion-conversation.spec.tsx` "shows scheduling confirmed by the scoped chat tool" | pass | Fixture. |
| AC-19 | `test_cron_mounts_only_for_a_recorded_adult_owner_off_the_coworker_surface`; `test_question_pipeline_mounts_cron_only_for_a_recorded_adult_owner`; `test_compose_enabled_tools_requires_an_owner_policy_and_unknown_suppresses_cron`; `test_characterize_memory_tools_for_a_learning_policy_account_for_od_11` | pass | Fixture. |
| AC-20 | `test_a_job_cancelled_while_it_runs_is_not_brought_back`; `test_a_cancel_from_another_worker_during_the_run_wins` | pass | Fixture. |
| AC-21 | `test_fresh_store_is_v3_in_wal_without_a_pre_upgrade_copy`; `test_v2_store_upgrades_in_place_with_a_private_pre_upgrade_copy`; `test_v1_store_with_reviews_upgrades_with_a_copy_and_gains_the_v3_guidance_table`; `test_a_legacy_store_without_reviews_upgrades_without_a_copy`; `test_existing_v1_store_migrates_and_retires_guidance_with_the_review` | pass | Fixture. |
| AC-22 | `test_an_incompatible_store_is_refused_and_left_byte_identical` | pass | Fixture. |
| AC-23 | `test_route_an_unreadable_practice_store_is_503_and_nothing_is_written` | pass | Fixture. |
| AC-24 | `test_loop_a_transient_practice_write_leaves_the_link_pending_and_the_next_step_records`; `test_route_a_check_in_a_review_bound_before_native_check_went_off_still_records` | pass | Fixture. The route-level first response (200, outcome pending after one injected `OperationalError`) is asserted inside the AC-17 route test. |
| AC-25 | `test_route_a_prose_check_waits_for_the_learners_rating` | pass | Fixture. |
| AC-26 | `test_route_a_wrong_option_records_again_with_the_short_relearning_step` | pass | Fixture. |
| AC-27 | `test_acknowledge_not_now_is_idempotent_and_leaves_the_check_in_continue`; `test_stop_suppresses_with_opt_in_off_bumps_the_version_and_blocks_a_released_reenable`; `test_route_stopping_a_notice_bumps_the_guided_version_for_stale_tabs` | pass | Fixture. |
| AC-28 | `test_reminder_off_writes_no_notice_but_a_shadow_row_that_would_release`; `test_shadow_mode_rejects_a_reminder_and_records_shadow_rows_only`; web `guided-review.spec.tsx` "shows no remind control while reminders are in shadow, and offers none after scheduling (V6)" | pass | Fixture. The control is hidden under shadow (FINAL F3). |
| AC-29 | `test_http_review_ignores_a_client_supplied_origin` | pass | Fixture. |
| AC-30 | `test_replay_with_a_different_or_missing_origin_conflicts`; `test_review_stores_origin_only_when_given_and_replays_it` | pass | Fixture. |
| AC-31 | `test_route_notices_and_the_check_stay_inside_their_own_workspace`; `test_continue_lists_nothing_for_an_archived_workspace` | pass | Fixture. |
| AC-32 | `test_route_every_protected_route_is_a_generic_404_for_a_device_credential` | pass | Fixture. |
| AC-33 | `test_route_availability_names_the_reason_only_to_an_admin`; `test_a_second_service_on_one_home_takes_no_lock_runs_no_loop_and_reports_topology` | pass | Fixture. `backend_workers = 2` is covered as the observable topology (a second service on one home cannot take the store lock, plus `ProfileError(unsupported_topology)` mapping), not by setting the setting itself. |
| AC-34 | `test_an_account_absent_on_two_observations_a_day_apart_is_confirmed_then_erased`; `test_erasure_waits_for_two_observations_a_day_apart_and_logs_a_pseudonym` | pass | Fixture. |
| AC-35 | `test_route_the_operator_summary_suppresses_small_cells_and_is_admin_only` | pass | Fixture. |
| AC-36 | `test_verify_reports_a_recorded_link_without_its_event_and_a_refused_link_with_one`; `test_route_verify_lists_a_recorded_link_without_its_event_and_a_refused_one_with_it` | pass | Fixture. |
| AC-37 | `test_every_issue_refusal_is_raised_and_writes_nothing`; `test_the_reader_returns_none_for_expired_revoked_and_other_scope`; `test_no_product_caller_passes_a_work_kind_to_the_access_adapter`; `test_entitlement_seam_is_closed_for_students_with_the_flag_off_and_on` | pass | Fixture. |
| AC-38 | web `guided-review.spec.tsx` "looks up the receipt after the network drops, shows Check saved, and never posts a second time" | pass | Fixture. |
| AC-39 | `test_loop_a_pending_link_follows_the_pilot_end_the_stop_switch_and_the_reenable`; for notices (FINAL F1): `test_loop_the_operator_stop_releases_and_suppresses_no_notice`, `test_loop_shadow_releases_no_notice_but_still_settles_shadow_rows`, `test_loop_a_member_denied_in_the_poll_has_the_notice_suppressed_never_released`, `test_route_the_stale_notice_write_waits_for_an_enabled_pilot` | pass | Fixture. |
| AC-40 | `test_a_lost_lease_cancels_the_stage_writes_nothing_and_keeps_the_loop_polling` | pass | Fixture. |
| AC-41 | `test_cancel_stops_the_heartbeat_and_closes_stopped_when_the_call_returns`; `test_cancel_with_a_call_that_times_out_closes_fenced_no_effect_and_holds_spend`; `test_a_lease_that_lapses_under_a_live_stopping_call_is_stop_not_confirmed` | pass | Fixture. |
| AC-42 | `test_route_a_withdrawn_entry_is_a_404_with_no_row_and_an_unreadable_one_stays_private` | pass | Fixture. |
| AC-43 | `test_study_review_live.py` (skipped, opt-in) | operator/live gate | OPERATOR/LIVE GATE (X3). `tests/responsibility/test_study_review_live.py` is opt-in and was SKIPPED here (no live provider by rule). It can only be closed by the one-adult canary on the approved Linux host. |
| AC-44 | `test_release_at_the_first_existing_in_window_minute_across_a_dst_gap`; `test_release_in_a_45_minute_offset_zone_uses_the_local_date` | pass | Fixture. |
| AC-45 | `test_state_exposes_a_reduced_last_review`; web `practice-workflow.spec.tsx` "captions a check recorded from an objective item without claiming it was unaided"; web `practice-workflow.spec.tsx` "captions a prose check as self-rated" | pass | Fixture. |
| AC-46 | web `study-review-due-checks.spec.tsx` "lists an available notice with a cue-free row and three 44 px controls"; web `responsibility-inbox.spec.tsx` "shows Due checks above Ready results in the Results filter" | pass | Fixture. |
| AC-47 | X7 files | pass (13) | Fixture. `tests/app/test_waiting_turn_recovery.py`, `tests/app/test_blocked_session_reclaims_itself.py`, `tests/runtime/coordination/test_journal_recovery.py`: 13 passed. |
| AC-48 | `test_provider_timeouts_requeue_below_three_attempts_then_fail_retryably`; `test_a_stop_after_a_timeout_bars_the_next_attempt`; `test_a_denial_after_a_timeout_fences_without_a_new_attempt_row`; `test_a_withdrawn_source_after_a_timeout_starts_no_provider_attempt`; `test_an_exhausted_allowance_after_a_timeout_fails_budget_exhausted_without_a_call`; `test_a_lapsed_stopping_revision_can_be_retried_once_every_attempt_expired`; `test_retry_and_request_changes_leave_an_expired_stop_not_confirmed`; `test_route_no_status_of_a_stopped_or_failed_review_claims_what_the_provider_did`; web `study-review.spec.tsx` "shows only AVEN-side copy for" | pass | Fixture. |
| AC-49 | `test_fence_restored_copy_cancels_open_work_scrubs_retired_and_erases_absent_owners`; `test_fence_restore_from_a_purged_v2_pre_upgrade_copy_keeps_the_erasure`; `test_route_a_review_that_a_restore_dropped_is_the_generic_404` | pass | Fixture plus the A4/A4b rehearsal (CLI `fence-restore`, then the v2 claim query, then the real pre-S1 code). |
| AC-50 | `test_route_after_a_revocation_is_observed_every_protected_read_is_a_404[age_refused]`; `test_a_recorded_minor_is_refused_by_the_actor_the_work_and_the_loop`; `test_a_recorded_minor_is_neither_shown_acted_on_nor_evaluated` | pass | Fixture. |
| AC-51 | `test_loop_an_expired_review_records_late_from_the_event_never_refuses_it`; `test_loop_a_member_removed_after_the_write_is_recorded_late`; `test_loop_an_edited_entry_after_the_write_is_recorded_late`; `test_route_a_cut_after_the_write_is_recorded_late_never_refused_when_the_cause_applies` | pass | Fixture. |
| AC-52 | `test_check_events_count_in_analytics_and_notebook_queue`; `test_operator_summary_separates_check_events_by_origin_and_reports_next_native_review` | pass | Fixture. |
| AC-53 | `test_a_second_service_on_one_home_takes_no_lock_runs_no_loop_and_reports_topology` | pass | Fixture. |
| AC-54 | `test_account_budget_stops_at_the_od17_ceiling_for_24_hours`; `test_account_reserved_tokens_stop_at_the_ceiling_for_24_hours` | pass | Fixture. |
| AC-55 | `test_learner_jobs_are_skipped_with_their_records_kept_and_adult_jobs_run` | pass | Fixture. |
| AC-56 | `test_port_the_foreground_and_the_reconciler_race_makes_one_event` | pass | Fixture. |
| AC-57 | `test_a_later_revision_scheduling_supersedes_the_earlier_open_notice`; `test_operator_summary_separates_check_events_by_origin_and_reports_next_native_review` | partial | PARTIAL. Supersession of revision 1's notice is proven at ledger level, and the operator summary separates `preceded_by_native`. No test submits both checks end to end and asserts `preceded_by_native = 1`, two events and one primary in the summary (see Defects and gaps). |
| AC-58 | `test_an_account_absent_on_two_observations_a_day_apart_is_confirmed_then_erased`; `test_a_users_file_replaced_by_an_empty_one_suspends_erasure` | pass | Fixture. |
| AC-59 | `test_concurrent_openers_migrate_once_and_neither_fails`; `test_the_version_is_reread_inside_the_write_lock`; `test_a_busy_wal_switch_retries_then_reports_a_transient_store_busy` | pass | Fixture. |
| AC-60 | `test_a_busy_renewal_is_retried_at_the_next_tick_and_is_not_a_lost_lease`; `test_renew_raises_on_a_busy_store_and_changes_nothing` | pass | Fixture. |
| AC-61 | `test_stop_before_release_can_be_reversed_into_pending_or_deferred`; `test_stop_suppresses_with_opt_in_off_bumps_the_version_and_blocks_a_released_reenable`; web `guided-review.spec.tsx` "does not offer to turn a reminder back on once its notice was released" | pass | Fixture. |
| AC-62 | web `guided-review.spec.tsx` "replaces a stale check control with the other device"; web `guided-review.spec.tsx` "with verbal confidence anchors and Skip selected" | pass | Fixture. |
| AC-63 | `test_route_a_check_receipt_is_available_withdrawn_or_gone`; web `guided-review.spec.tsx` "says this check is no longer available for" | pass | Fixture. |
| AC-64 | `test_port_a_refusal_path_waits_on_the_key_while_the_writer_can_still_commit`; `test_port_a_resolver_whose_key_wait_expires_is_transient_and_changes_nothing`; `test_port_the_refuser_that_holds_the_key_first_leaves_no_event_and_no_later_write`; `test_loop_a_cut_after_the_practice_commit_recovers_the_event_and_the_original_receipt`; `test_a_process_killed_after_the_practice_commit_with_a_resolver_blocked_on_the_key`; `test_a_process_killed_after_tx1_recovers_the_original_request` | pass | Fixture. |
| AC-65 | `test_two_workspaces_of_one_account_draw_from_one_allowance`; `test_another_account_has_its_own_allowance`; `test_held_and_settled_reservations_both_count_until_they_leave_the_window`; `test_budget_exhaustion_is_distinguishable_from_a_stale_lease`; `test_a_duplicate_at_the_ceiling_is_a_duplicate_not_a_budget_refusal`; `test_two_workspaces_of_one_account_share_one_allowance_in_the_loop`; `test_a_lost_lease_or_duplicate_reservation_is_a_fence_never_a_budget_refusal` | pass | Fixture. |
| AC-66 | `test_purge_the_last_pilot_member_needs_an_operator_record_and_keeps_the_schema`; `test_purge_refuses_an_identity_source_from_another_home_or_an_empty_one`; `test_fence_restore_of_a_purged_v3_cold_backup_with_the_live_store_removed`; `test_fence_restore_of_a_v3_cold_backup_is_refused_when_the_erasure_set_is_unknown`; `test_purge_refuses_while_the_copy_is_not_stopped_or_the_store_lock_is_held`; `test_purge_a_cold_backup_lists_the_recovery_set_and_rewrites_the_inventory` | pass | Fixture plus the B1-B7 rehearsal on a temporary home. Log-event counts and dispositions are asserted by the CLI tests. |
| AC-67 | `test_loop_a_writer_admitted_before_the_observation_finishes_and_the_oracle_is_silent`; `test_loop_readmission_closes_the_interval_once_and_later_checks_are_not_flagged`; `test_loop_a_flap_between_two_polls_reopens_the_interval_and_flags_a_forced_write`; `test_loop_a_stale_actor_cannot_close_an_interval_and_the_recheck_refuses_its_write`; `test_route_a_write_admitted_before_the_revocation_finishes_but_the_reply_is_a_404`; `test_route_readmission_restores_true_states_and_new_checks_follow_the_restoration`; `test_continue_lists_nothing_for_an_archived_workspace`; web `guided-review.spec.tsx` "never says recorded for a pending link and never offers a resubmit for a saved check" | pass | Fixture. |

Tally: 65 pass, 2 partial (AC-16, AC-57), 1 operator/live gate (AC-43), 68 rows.

## 6. Rollback and restore rehearsals

Two fresh temporary homes (no `data/`), each with a configured bootstrap admin (kept out of `users.json`, as the identity module does), an `admin-root` account, and pilot accounts. `fence-restore` and `purge-copy` are the real CLI. Account ids appear as labels. The v2 stores come from the frozen v2 schema (`legacy_store`), the v3 rows from `seed_v3_rows`.

What each part proves and what it does not:

- **A1-A4** rehearse FIRST_SLICE.md 11.2 steps 1 to 4 and the AC-49 procedure of 5.3: upgrade, pre-upgrade copy, pilot-file flags, cancel, account erasure by the real erasure sweep (two observations 25 h apart), admission of a new review, then `fence-restore` on the pre-v3 copy and the v2 claim query.
- **A4b** goes one step further than AC-49: it extracts the pre-S1 `deeptutor` package with `git archive 1e6881c`, opens the fenced copy with that old `StudyReviewLedger`, and calls its `claim` for every owner in the copy. The result is no claim, and the module path is asserted to come from the old tree.
- **A5** is the restored v3 cold cut: a cold cut with a sidecar and paired Practice backups, one more account erased after the cut, the live store lost, `fence-restore` refused three ways and then accepted, the cold backup placed as the live store, and one real `StudyReviewService.poll_once` over it (fake access object, no engine). A positive control shows an unfenced copy of the same kind is claimable.
- **B1-B7** rehearse purge-copy (AC-66 a to d) and restores from purged copies.
- **Limits.** The flag steps (11.2 steps 1 to 3) are shown as the pilot file parsed by the service (`enabled`, `native_check`, `due_notices`, `active`); their runtime effects are the tests named in the coverage table (AC-17, AC-28, AC-39), not re-driven here. `verify_outcome_links` ran on a cut that holds no outcome links, so it is vacuous in the rehearsal (0 checked); its two-direction logic is AC-36's and the process-kill oracle's. Practice stores were not part of these homes, and the paired Practice backups are synthetic bytes. The service poll used a stub for member access and no model engine. The shared `seed_v3_rows` fixture writes `window_json = '{}'`, which no real notice carries; the rehearsal rewrote those rows to a valid window and deleted the remaining member's synthetic pending link before the poll, so the poll log shows the decision, not seed noise.
- One observation, not a defect: an empty `-shm` sidecar listed in the inventory reads `deleted` after a purge or fence, because SQLite removes an empty sidecar when the last connection closes (B6 deviation 7).

### 6.1 Rehearsal A: 11.2 steps 1 to 4, code rollback, restored v3 cold cut

```text
## A0. Seeded home (temporary DEEPTUTOR_HOME, never data/)
accounts stored: 4 (admin-root + 3 pilot members); bootstrap admin configured in auth settings
v2 store: {'application_id': '0x41565256', 'user_version': 2, 'journal_mode': 'delete', 'foreign_key_check_rows': 0}
v2 store rows: {'study_review_attempts': 0, 'study_review_guidance': 0, 'study_review_items': 4, 'study_review_receipts': 4, 'study_review_revisions': 4, 'study_review_usage': 0}
v2 revisions by status: {'queued': 3, 'ready': 1}

## A1. Upgrade with S1 code (StudyReviewLedger first open): pre-upgrade copy, v3, WAL, no-op reopen
live after upgrade: {'application_id': '0x41565256', 'user_version': 3, 'journal_mode': 'wal', 'foreign_key_check_rows': 0}
pre-upgrade copies beside the live store: 1 (name pattern .pre-v3-<UTC stamp>; mode 0o600)
pre-upgrade copy header: {'application_id': '0x41565256', 'user_version': 2, 'journal_mode': 'delete', 'foreign_key_check_rows': 0}
pre-upgrade copy rows: items=4, revisions=4
reopen: copies=1 user_version=3 (no-op)
X8 journal-mode probe on the upgraded file: wal

## A2. 11.2 steps 1-3: pilot-file flags (the loop reads them; effects are fixture-proven by the tests named in the record)
start of rehearsal: enabled=True native_check=True due_notices=visible active=True
step 1: due_notices shadow: enabled=True native_check=True due_notices=shadow active=True
step 2: native_check false: enabled=True native_check=False due_notices=shadow active=True
step 3: enabled false (code rollback prerequisite; native_check and due_notices removed): enabled=False native_check=False due_notices=shadow active=False

## A3. After the upgrade: cancel a review, erase an account (real erasure sweep), admit a new review
cancel rv-b (pilot-b): status=cancelled
account pilot-c deleted from users.json: accounts stored now 3
erasure sweep 1 erased 0 owner(s); sweep 2 (+25 h) erased 1 owner(s)
admit new review after upgrade: id present=True, status=queued
live rows now: {'study_review_items': 4, 'study_review_revisions': 4, 'study_review_receipts': 4}
pilot-c rows in live (items, other tables): (0, 0)
live revisions by status: {'cancelled': 1, 'queued': 2, 'ready': 1}

## A4. Code rollback rehearsal (5.3): audit copy, then fence-restore on the pre-v3 copy, then the v2 claim query
step 3 cold copy of the v3 file for audit: user_version=3
pre-v3 copy BEFORE fence: items=4; pilot-c rows=(1, 1)
pre-v3 copy BEFORE fence, v2 claim query (queued work a v2 process would claim): 3
$ deeptutor study-review fence-restore $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193629Z
  exit=0
  stdout: Fenced copy: cancelled 2, retired 0, erased 1 owner(s) with 1 review(s).
pre-v3 copy AFTER fence: {'application_id': '0x41565256', 'user_version': 2, 'journal_mode': 'delete', 'foreign_key_check_rows': 0}
AFTER fence revisions by (status, reason): [('cancelled', 'rollback_fenced', 2), ('ready', '', 1)]
AFTER fence, v2 claim query rows: 0
AFTER fence, rv-b (cancelled after the upgrade): [('cancelled', 'rollback_fenced')]
AFTER fence, review admitted after the upgrade present: False
AFTER fence, pilot-c (erased) rows in the copy: (0, 0); pilot-a items 2, pilot-b items 1
fenced copy sha256 changed from the upgrade-time copy: True
$ deeptutor study-review fence-restore $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193629Z
  exit=0
  stdout: Fenced copy: cancelled 0, retired 0, erased 0 owner(s) with 0 review(s).
fence-restore is idempotent (second run exit 0, copy sha unchanged: True)
step 5 (runbook): replace the live file with the fenced copy and delete -wal/-shm (done on a scratch path, never the live file)
candidate for v2 code: user_version=2, application_id=0x41565256

## A4b. v2 code against the fenced copy (pre-S1 code, extracted with git archive from the S1 base's parent)
  v2 code: user_version 2 owners 2 claim -> nothing

## A5. Restored v3 cold cut: fence-restore reapplies current erasures before the loop claims, then verify
cold-cut seed: live rows {'study_review_items': 5} (pilot-a 3, pilot-b 2)
cold cut: v3 backup + 1 sidecar + 2 paired Practice backups listed in study-review-backups.json (mode 0o600)
cold cut header: {'application_id': '0x41565256', 'user_version': 3, 'journal_mode': 'delete', 'foreign_key_check_rows': 0}; pilot-b rows in cut (2, 2)
after the cut: pilot-b account deleted; live store lost (removed), no pre-v3 copy present
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3
  exit=2
  stderr: Refused: erasure_set_unavailable
  cold copy byte-identical after refusal: True
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3 --operator-record $HOME/operator-record-empty.json
  exit=2
  stderr: Refused: practice_backup_of_erased_owner
  cold copy byte-identical after refusal: True
  (users.json already shows pilot-b gone, so the verified identity source adds pilot-b to the erasure set and the listed paired Practice backup of pilot-b blocks the restore)
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3 --operator-record $HOME/operator-record.json
  exit=2
  stderr: Refused: practice_backup_of_erased_owner
  cold copy byte-identical after refusal: True
runbook: delete the paired Practice backup of the erased account (pilot-b), then re-run
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3 --operator-record $HOME/operator-record.json
  exit=0
  stdout: Fenced copy: cancelled 2, retired 0, erased 1 owner(s) with 2 review(s).
cold copy after fence: {'application_id': '0x41565256', 'user_version': 3, 'journal_mode': 'delete', 'foreign_key_check_rows': 0}; pilot-b rows (0, 0); pilot-a items 3
cold copy revisions by (status, reason): [('cancelled', 'rollback_fenced', 2), ('ready', '', 1)]
inventory after fence: fenced_at set=True; dispositions=[('study_review', 'kept'), ('sidecar', 'deleted'), ('practice', 'kept'), ('practice', 'deleted')]; study_review sha256 updated=True
runbook step: cold backup replaces the live store; -wal and -shm of the live store deleted; process started
restored live store: {'application_id': '0x41565256', 'user_version': 3, 'journal_mode': 'wal', 'foreign_key_check_rows': 0}
one real service poll_once on the restored file (pilot file lists pilot-a and the erased pilot-b): work started=False; attempts 0 -> 0; usage rows 0 -> 0; revisions/items unchanged=True
known owners after the poll: 1 (only pilot-a: True); pilot-b rows (items, other): (0, 0)
positive control (an unfenced copy holding a queued review of pilot-b): claim -> a review
verify_outcome_links on the restored cut: {"checked": 0, "recorded_missing_in_practice": 0, "refused_but_present_in_practice": 0, "pending": 0, "refused": 0, "late": 0, "unreadable": 0}
```

### 6.2 Rehearsal B: purge-copy and restores from purged copies

```text
## B1. (a) The last pilot member is erased in the live deployment (one-member cohort, v2 pre-upgrade copy)
-- variant: users.json keeps other non-pilot accounts (admin-root, bystander)
copy: v2 pre-upgrade copy, pilot-a rows (1, 0); live store holds no review (erased there)
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: no_evidence
  output carries an account id or learner title: no
  refused without an operator record, copy byte-identical: True; directory listing unchanged: True
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a> --operator-record $HOME/operator-record.json
  exit=0
  stdout: Purged 1 of 1 named account(s) from the pre_upgrade copy (schema v2): 2 row(s) removed.
  stdout: Recovery set:
  stdout:   study-review copy  study-reviews-v1.sqlite3.pre-v3-20261126T193848Z  purged
  stderr: INFO    deeptutor_cli.study_review_cmd - study_review.copy_purged
  output carries an account id or learner title: no
  with the operator record: pilot-a rows now (0, 0); schema/application_id/user_version/journal unchanged: True; files added anywhere in the home by the purge itself (operator-record file aside): []
-- variant: users.json is `{}` (bootstrap admin configured, no stored record)
copy: v2 pre-upgrade copy, pilot-a rows (1, 0); live store holds no review (erased there)
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: no_evidence
  output carries an account id or learner title: no
  refused without an operator record, copy byte-identical: True; directory listing unchanged: True
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a> --operator-record $HOME/operator-record.json
  exit=0
  stdout: Purged 1 of 1 named account(s) from the pre_upgrade copy (schema v2): 2 row(s) removed.
  stdout: Recovery set:
  stdout:   study-review copy  study-reviews-v1.sqlite3.pre-v3-20261126T193848Z  purged
  stderr: INFO    deeptutor_cli.study_review_cmd - study_review.copy_purged
  output carries an account id or learner title: no
  with the operator record: pilot-a rows now (0, 0); schema/application_id/user_version/journal unchanged: True; files added anywhere in the home by the purge itself (operator-record file aside): []

## B2. (b) Wrong or unverifiable identity source, one- and two-member cohorts (copy byte-identical every time)
-- 1-member cohort: purge pilot-a
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: identity_unverified
  output carries an account id or learner title: no
  wrong-but-valid users.json (another deployment's accounts): copy byte-identical True
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: no_evidence
  output carries an account id or learner title: no
  valid-looking empty users.json `{}`: copy byte-identical True
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <bystander>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: identity_mismatch
  output carries an account id or learner title: no
  account named without evidence (still current): copy byte-identical True
-- 2-member cohort: purge pilot-a
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: identity_unverified
  output carries an account id or learner title: no
  wrong-but-valid users.json (another deployment's accounts): copy byte-identical True
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: identity_mismatch
  output carries an account id or learner title: no
  valid-looking empty users.json `{}`: copy byte-identical True
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <bystander>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: identity_mismatch
  output carries an account id or learner title: no
  account named without evidence (still current): copy byte-identical True
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: identity_mismatch
  output carries an account id or learner title: no
  pilot-b (not named) has no current record: copy byte-identical True
-- wrong home: the command resolved against a different DEEPTUTOR_HOME than the one holding the copy
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: generation_unknown
  output carries an account id or learner title: no
  copy byte-identical True

## B3. Authoritative evidence without an operator record (two members, pilot-a erased, pilot-b still current)
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=0
  stdout: Purged 1 of 1 named account(s) from the pre_upgrade copy (schema v2): 2 row(s) removed.
  stdout: Recovery set:
  stdout:   study-review copy  study-reviews-v1.sqlite3.pre-v3-20261126T193848Z  purged
  stderr: INFO    deeptutor_cli.study_review_cmd - study_review.copy_purged
  output carries an account id or learner title: no
  pilot-a rows (0, 0); pilot-b rows (1, 0); shape unchanged True

## B4. (c1) Restore from the purged v2 pre-upgrade copy: fence-restore, then the v2 claim query (code rollback)
$ deeptutor study-review fence-restore $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z
  exit=0
  stdout: Fenced copy: cancelled 1, retired 0, erased 0 owner(s) with 0 review(s).
  output carries an account id or learner title: no
  v2 claim query rows on the fenced copy: 0; revisions (status, reason): [('cancelled', 'rollback_fenced', 1)]
  pilot-a rows (0, 0)

## B5. (c2) Purged v3 cold backup, live store removed: fence-restore with an operator record, replace, one real service poll
cold backup: pilot-a rows (1, 5), pilot-b rows (1, 5); listed: backup + 1 sidecar + 2 paired Practice backups
$ deeptutor study-review purge-copy $HOME/cold/cut-1/study-reviews-v1.sqlite3 --account <pilot-a>
  exit=0
  stdout: Purged 1 of 1 named account(s) from the cold_backup copy (schema v3): 7 row(s) removed.
  stdout: Recovery set:
  stdout:   study-review copy  study-reviews-v1.sqlite3  purged
  stdout:   sidecar  study-reviews-v1.sqlite3-shm  deleted
  stdout:   practice backup  chat_history-pilot-a.db  owner 831d75f3c3497789  delete
  stdout:   practice backup  chat_history-pilot-b.db  owner eb2abde2906ab8e1  kept
  stderr: INFO    deeptutor_cli.study_review_cmd - study_review.copy_purged
  output carries an account id or learner title: no
  purge of the cold backup (authoritative evidence: pilot-a absent from the verified source, live store holds no pilot-a row): exit 0
  pilot-a rows (0, 0); pilot-b rows (1, 5); shape unchanged True
  inventory entry rewritten: purged_at set=True, purged_accounts=1, study_review sha256 updated=True, dispositions=[('study_review', 'purged'), ('sidecar', 'deleted'), ('practice', 'delete'), ('practice', 'kept')]
  runbook: delete the paired Practice backup marked delete (pilot-a's), then restore
  live store removed (loss); no operator record needed? run without one:
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3
  exit=2
  stderr: Refused: erasure_set_unavailable
  output carries an account id or learner title: no
  with an operator record that lists nobody (nobody erased since the cut):
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3 --operator-record $HOME/operator-record-empty.json
  exit=0
  stdout: Fenced copy: cancelled 1, retired 0, erased 0 owner(s) with 0 review(s).
  output carries an account id or learner title: no
  fenced cold backup: pilot-a rows (0, 0), pilot-b items 1
  fresh S1 service poll over the restored backup: work started=False; attempts 0 -> 0; usage rows 0 -> 0; known owners 1 (pilot-b only: True); pilot-a rows (0, 0)

## B6. (c3) Cold restore refused: identity source unverifiable, live store removed, inventory entry marked delete
-- identity source unverifiable (`{}`), live store present holding pilot-b, no operator record
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3
  exit=2
  stderr: Refused: erasure_set_unavailable
  output carries an account id or learner title: no
  cold backup byte-identical True
-- live store removed, no operator record
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3
  exit=2
  stderr: Refused: erasure_set_unavailable
  output carries an account id or learner title: no
  cold backup byte-identical True
-- inventory entry still lists an existing file marked delete (record lists nobody)
$ deeptutor study-review fence-restore $HOME/cold/cut-1/study-reviews-v1.sqlite3 --operator-record $HOME/operator-record-empty.json
  exit=2
  stderr: Refused: recovery_set_marked_for_deletion
  output carries an account id or learner title: no
  cold backup byte-identical True

## B7. (d) Non-empty -wal, store lock held, recovery-set inventory
-- copy with a non-empty -wal
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: copy_not_cold
  output carries an account id or learner title: no
  copy byte-identical True
-- store lock held by another process (flock on study-reviews.lock)
$ deeptutor study-review purge-copy $HOME/data/system/aven/study-reviews-v1.sqlite3.pre-v3-20261126T193848Z --account <pilot-a>
  exit=2
  stderr: WARNING deeptutor_cli.study_review_cmd - study_review.copy_purged
  stderr: Refused: store_locked
  output carries an account id or learner title: no
  copy byte-identical True
-- cold backup with a sidecar and paired Practice backups: the inventory is printed with dispositions
$ deeptutor study-review purge-copy $HOME/cold/cut-1/study-reviews-v1.sqlite3 --account <pilot-a>
  exit=0
  stdout: Purged 1 of 1 named account(s) from the cold_backup copy (schema v3): 7 row(s) removed.
  stdout: Recovery set:
  stdout:   study-review copy  study-reviews-v1.sqlite3  purged
  stdout:   sidecar  study-reviews-v1.sqlite3-shm  deleted
  stdout:   practice backup  chat_history-pilot-a.db  owner 0c91394f222b4dea  delete
  stdout:   practice backup  chat_history-pilot-b.db  owner 81734a0df5ad8192  kept
  stderr: INFO    deeptutor_cli.study_review_cmd - study_review.copy_purged
  output carries an account id or learner title: no
```

## 7. Standing observations from the implementation notes that this record re-checked

- The coordination path (AC-64) and the revocation rules (AC-67) hold in process and across a real process kill: 9 process-kill tests pass, and the notes record the mutation check that makes `sigkill-member_removed` fail when the refuser skips its `read_event` lookup.
- The reservation ceiling is account-wide: AC-54 and AC-65 pass at ledger and loop level, and the constants of the loop and the ledger are asserted equal (`test_budget_constants_mirror_the_ledgers_od17_ceiling`).
- Bounded retry (AC-48) passes with the attempt-row behaviour of BC deviation 1 pinned by assertions.

## 8. Defects and gaps found (recorded, not fixed)

| # | Finding | Evidence | Consequence |
| --- | --- | --- | --- |
| D1 | **`npm run check:fast` does not pass**, so X6 is not met. One `test:node` test and eight `test:unit` tests fail. All nine fail without any S1 change | 4.3 and 4.4; the base-tree run of the two vitest files (8 failed) and `git log -S` for the node test (`43c5ead`, an ancestor of the base) | The owner or the web owner must fix them or record a waiver before X6 can be called closed. The S1 files in these suites pass |
| D2 | **AC-57 is partly unasserted.** Supersession of the earlier revision's notice is proven at ledger level, and the operator summary separates `preceded_by_native`. No test submits both checks and asserts that the later one has `preceded_by_native = 1`, that two Practice events exist and that the summary counts one primary. The word "primary" is defined nowhere in code or contracts | `grep -rn primary` over the ledger, the service and the AC-57 tests finds nothing; the named tests (section 5) | Add the end-to-end case, or have the architect restate "one primary" as the existing `preceded_by_native` split |
| D3 | **AC-16 is partly unasserted.** The holdout test proves no offer is shown and every offer action is 404. The clause that native Practice reviews by the member are untouched is not asserted | `test_non_visible_cohort_checks_signals_without_exposing_records[visible-True-holdout]` | Low risk (no S1 code path reads the holdout bucket for Practice), but the plan lists the clause |
| D4 | **Spec text still disagrees with the code in three places.** (1) FIRST_SLICE.md 8.2 and AC-48 (b) say "no new attempt" for a withdrawn source; the code writes the claim's attempt row, closes it `finished` and starts no provider attempt (BC deviation 1, pinned by test). (2) The 9.1 `study_review.copy_purged` row lacks the added refusal codes, the `delete_required` outcome and the `named` field. (3) 8.7 says the check view calls acknowledge; the Due checks row does (B8 deviation 3) | Implementation notes BC deviation 1 and review m2, B6 open issues, B8 deviation 3, B9 open issues | The owner or architect decides (1) (accept "no new provider attempt", or schedule the lease-less transition); (2) and (3) are documentation edits. The notes say T16 and T17 must not close until (1) is recorded |
| D5 | **The 320 px path of the Inbox page `StudyReviewInboxPage` (Ready filter) is not measured in a browser.** The audit fixture reaches Due checks through `responsibilities/Inbox.tsx`; the audit asserts the Ready link is absent so a fixture change is noticed | B9 review round 1, M2 | Needs a fixture without a qualified native store. The jsdom tests cover its structure |
| D6 | **Process-kill matrix gap.** `contend` with the account-disabled, learning-policy and archived-workspace causes is not run across a process kill (they are covered in process) | B9 open issues | Accepted by the notes; listed so the owner can accept it too |
| D7 | **AC-9 and AC-33 are covered at the adapter and by the observable topology, not as stated.** AC-9's route and loop rows use a fake access object, so the real adapter with the flag on is proven at adapter level only. AC-33's `backend_workers = 2` is exercised as a second service that cannot take the store lock | Section 5 notes; B6 deviation 11 | No defect found; the operator's canary on the real host exercises the real adapter |
| D8 | **The older `study-review.audit.ts` (Playwright project `study-review-cross-device`, phase `study-review-browser`) fails.** It asserts the availability response is exactly `{ enabled: true, can_prepare: true }`. B5 added a `reason` key (`""` when available), and B5 deviation 6 moved the opt-in live test and two execution assertions with it, but not this audit, so it could not pass after B5 (the audit file was last edited before S1). It is a stale test assertion, not a product regression: the new key is additive and documented. The audit stopped at its first assertion (line 130), so everything after it (the Continue restore across browsers, the coworker panel journey) is unverified on this candidate | `pw_study-review-browser`: 1 unexpected, `expect(received).toEqual(expected)` with `+ "reason": ""`; retained Playwright JSON for the run | **Closed by FINAL round 1 (F4):** two stale assertions were updated (`toMatchObject` for availability; four "Show answer" buttons because the last question is held back, AC-10) and the audit passes on this candidate (section 4.3). Not one of the two X2 audits |
| D9 | **`companion-browser` fails on `companion.audit.ts:1026`** (`de 206: children outside the dialog`: three SVG elements, 185 to 201 px, outside the dialog box at 200 % zoom in German). It reproduces identically on the pre-S1 commit `1e6881c`, so S1 did not cause it. Found when the whole-slice reviewer asked for `companion-browser` on the candidate (no earlier S1 record ran it) | `pw_companion-browser` on both commits: 1 unexpected (the first test of the phase passes), same offenders | Owner decision: fix the companion dialog's German layout at 200 % zoom, or waive for X6. Not one of the two X2 audits |

No product defect was found in the S1 behaviour that the tests and rehearsals reach. The candidate shows no duplicate Practice event, no refused link beside a committed event, no write after observed revocation, and no restore that revived erased or cancelled data in any run recorded here.

## 9. Remaining operator and release gates

None of these is met by the evidence above. Fixture evidence cannot stand in for any of them.

### 9.1 Pilot opening record (X9) and the E-gates

1. **A named pilot operator.** The owner names the person who runs the pilot, the stop control and the restore.
2. **A qualified Linux deployment.** The approved Linux T1a host (one backend worker, the store directory qualified, `study-reviews.lock` usable), not this sandbox. The topology and store checks of availability must report no reason there.
3. **The exact candidate revision.** `a80342c69e6802e6268d490784a25e577a12f4ee` plus this record, unless later commits change product code, in which case every row of sections 4 and 5 must be re-run on the new revision.
4. **Enrollment dates.** Start and end of the canary, the 7-day consented shadow, the 14-day visible accrual and the up to 21-day read-only follow-up; the study-review pilot's `starts_at` and `ends_at` follow from them.
5. **The stop and restore runbook (E9)**, which must contain at least:
   - the stop control (`enabled: false`) and the hard integrity stops of 11.3 step 4;
   - the cold-cut procedure for `study-reviews-v1.sqlite3` and each member's `chat_history.db`, **and the manual inventory**: nothing writes `study-review-backups.json` today (B6 open issues). At each cold cut the operator writes one entry (cut time and, for each file of the coordinated recovery set, its path and SHA-256, with owner and workspace for each paired Practice backup), mode `0600`, beside the live store;
   - **`purge-copy`** for every verified account erasure, within the same erasure window as the live store, for the pre-upgrade copy (at most 30 days) and each cold backup (at most 35 days), with the operator record format of 5.3 and deleting every file the command marks `delete` (an erased account's paired Practice backup, and the whole recovery set when a safe purge cannot be established);
   - **`fence-restore` after every restore**, before `enabled: true`: for a v1 or v2 pre-upgrade copy (code rollback) and for a v3 cold backup (restore after data loss), then replacing the live store and the paired `chat_history.db` files from the same cut, deleting the live `-wal` and `-shm`, starting the process and running `verify` (with the paired Practice backups restored, so that `verify` has links to check);
   - the **manual recovery of B6 F4**: a process death between the copy's commit and the inventory rewrite leaves a stale SHA-256 and later runs refuse with `inventory_mismatch` (fail safe). The operator confirms the result, sets that copy's `sha256` in the inventory to `sha256sum` of the file, keeps mode `0600`, and re-runs (both commands are idempotent);
   - the E6 cron-job inventory (job ids and owner keys only) before the OD-7 behaviour change.
6. **E8, baseline suites on the build host.** The R5 set (847 pytest, 622 vitest) plus F12 is a named baseline from earlier programme work. This record ran the S1 and neighbouring suites (4.1, 4.3), not that set, and the full vitest run has the 8 pre-existing failures of D1. Command output for the R5 set and F12 must be attached to the results record.
7. **E10, adult attestation log for every member.** For each pilot member, including one with a recorded `learner_profile.age`: member id, method, date and attester (no documents), recorded before the member is listed with `adult_confirmed: true`. A self-editable profile age is not proof. The server refuses a recorded age below 18 (AC-50); that is not attestation.
8. **E8 to E10 evidence and the applicable G2 cases** attached for that exact candidate (X9).

### 9.2 X3, the one-adult canary (the only L3 claim S1 makes)

After the rehearsals and the Linux acceptance checks: one consenting, operator-attested adult in one workspace on the approved Linux host. `learning-offers-pilot.json` with `mode: "visible"`; `study-review-pilot.json` with `native_check: true`, `due_notices: "shadow"`, and the canary as its only member. The live provider path must reach `ready`, and the learner's check must record its original Practice event with origin and provenance (`tests/responsibility/test_study_review_live.py` pattern). The canary's checks count toward nothing in the cohort. This closes X3 and AC-43. It has not been attempted.

**Release gate G-B7-1 is closed (FINAL round 1, F3).** The guided view now carries `can_remind` (`due_notices == "visible"`) and the schedule step shows no reminder control while it is false (V6), so the canary's `shadow` setting no longer shows a control the server would refuse. The server's 409 for an unenabled reminder stays as the backstop. Web test: `guided-review.spec.tsx` "shows no remind control while reminders are in shadow, and offers none after scheduling (V6)".

### 9.3 X4 on the real host

The rehearsals of section 6 ran on temporary homes. The operator repeats them on a copy taken on the approved host before the cohort opens: flag steps, code rollback with `fence-restore` of the real pre-upgrade copy and the v2 claim query, a restored v3 cold cut with its paired `chat_history.db` backups and `verify` on links that exist, and `purge-copy` of a real cold backup with the inventory.

### 9.4 D-6 thresholds (approved by the owner, 2026-11-26)

These are approved and not yet measured by anything.

- Phases: 7 days of consented shadow (offers `shadow`, `due_notices` `shadow`, `native_check` already `true`; no check counts), then 14 days of visible accrual (both `visible`; only checks recorded here count), then up to 21 days of read-only follow-up per objective check (both back to `shadow`, the study-review pilot's `ends_at` passed; pending links still reconcile).
- One workspace per adult. Enrollment and measurement consent stay distinct from the per-check reminder opt-in.
- Target: 30 distinct learner-item native checks across at least five attested adults. If coverage is short, extend the window or report insufficient evidence before advancing (G3).
- Product targets, under the prior definitions in STUDY_SUGGESTIONS_EVIDENCE.md: at least 50 % meaningful completion, at most 20 % dismissal, at most 10 % wrong-topic or already-known feedback.
- Notice-open rule: if fewer than 20 % of at least 20 available due notices are opened, reminders return to shadow and delivery and timing are investigated. Low opens alone are inconclusive. **Measurement definition (FINAL F7):** the operator summary's `notices.released` (notices that were made available) is the denominator and `notices.acknowledged` the numerator: an `acknowledged` notice was opened from Due checks, dismissed with "not now", or settled by a submitted check opened from Continue or a link. The acknowledgement reason is not stored, so the log `study_review.notice_transition` (`to=acknowledged`, `reason` `opened`, `not_now` or none) is the cross-check for an opened-only count; `acknowledged / released` is the upper bound.
- Hard integrity stops (`enabled: false`, evidence preserved, restart decision recorded): any duplicate Practice event, refused link with a native event present, write initiated after observed revocation, wrong-scope exposure, or cancelled or erased data revived by a restore. The stuck-native-operation alert stays; timeouts and held spend are reviewed weekly.
- Report availability, actual display when observed, opens, dismissals and suppression reasons, each with its own denominator, and keep objective grades, prose self-report, adjusted Practice due dates, prior practice, exact lag, item changes and missing follow-up distinguishable. Small samples and comparison arms are descriptive. A novel-item transfer claim needs a separate common-time assessment design.

### 9.5 Owner decisions and questions still open

- **Paired Practice backup disposition.** S1 marks a paired `chat_history.db` backup of an erased account `delete` and blocks a cold restore while one is listed for an owner in the erasure set (shown in rehearsals A5 and B5). The notes record the earlier confirmation marker as withdrawn because OD-5 already authorizes deleting a recovery set that cannot be purged safely; the release brief still lists the question as open. The owner should confirm the disposition, or close the question, before the runbook is final.
- **D4 (1):** accept "no new provider attempt" for AC-48 (b), or schedule the lease-less ledger transition.
- **G-B7-1** (reminder availability in the guided view) is closed by FINAL round 1 (F3): see 9.2.
- **Carried from the notes, not blocking S1 code:** the Practice caption's "12 h" wording against the real delay; `companion.scheduleLocation`; Markdown in the guided heading; the German formal `studyReview.notice.*` strings; B3 m3 (reverse-order supersession, noted in the contract); B5 m2 (a held-back private check contaminated by a Practice read before a binding flips: accept as a known limit or schedule an exposure flag); the usage-table index at the next schema step.
- **D1** needs an owner for the three failing web suites, or a recorded waiver for X6.

### 9.6 What stays separate after these gates

Implementation status ends at the candidate and this record. Fixture evidence is sections 4 to 6. The live canary (9.2) produces its own record on the approved host. The measured pilot (9.4) produces its own report. None of them is allowed to stand in for another.
