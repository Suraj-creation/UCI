# S1 Verified later check verification record

The independent Windows T17/T23 fixture audit is bound to `2293b0d1e4e8e032c729747e747c162b8a5ccf53` on `claude/affectionate-maxwell-27vh8y`. The November 28 X6 follow-up below records the next exact qualification candidate. [First-slice requirements](../FIRST_SLICE.md#32-release-gates) · [Resume handoff](../CODEX_RESUME_HANDOFF_2026-11-27.md) · [Previous T17 evidence](https://github.com/Suraj-creation/UCI/blob/4d816cc234ce51356b96cf7e530700902f7d6471/spec/egm/personal-learning-agent/implementation/S1_VERIFICATION_RECORD.md)

| Evidence | State |
| --- | --- |
| Implementation | S1 hardening through H5 is pushed and independently reviewed, including custody checks and exclusive ownership through shutdown. |
| Exact-candidate fixtures | §4–§6 record the Windows audit for `2293b0d1e`. Windows and Linux portable web gates passed on `545566f96`. Full Linux T17 and E8 on that candidate are open. |
| Live canary | Pending X3 and X9. One consenting, attested adult and one workspace on the approved Linux deployment. |
| Measured pilot | Pending the live canary, owner approval and actual D-6 observation. |

## November 28 X6 and Linux qualification follow-up

Qualification candidate `545566f9659ce1f1033f8844297a6dc329eeaa22` was pushed to the same branch and verified with `git ls-remote`. The diff from the audited product changes three frontend test files. App source, runtime behavior, and generated public contracts retain the audited product code.

| Inherited failure group | Reproduced cause and correction | Focused evidence |
| --- | --- | --- |
| Parked-turn recovery, one Node test | The source assertion used the old raw session status. It now verifies the reconciled `loadedStatus` path and checks that a parked state survives the idle decision. | All eight recovery tests passed after compiling the Node suite. |
| Live teaching delivery, six Vitest cases | The auth fixture lacked the recovery-principal snapshot. It now supplies a stable confirmed snapshot across renders. The test still distinguishes the completed root from failed, cancelled, missing, empty and unknown states. | All six original cases passed. |
| Handoff sign-in, two Vitest cases | The fixture watched Next routing. The page completes the cookie exchange and uses browser document replacement. Both Strict Mode settings now exercise the actual navigation boundary and exact exchange and completion calls. | Both original cases and the deferred unmount test passed. |

Windows 11 x64 with Node 24.14.1 passed the complete `cd web && npm run check:fast` gate on this candidate. Contracts, dependency boundaries, typecheck and locale checks passed. Node passed 1,626 tests and Vitest passed 2,066 tests in 245 files. ESLint reported zero errors and 52 warnings. Targeted ESLint and `git diff --check` passed. The pre-S1 comparisons in §7 remain the evidence for inheritance.

### Linux runner access and qualification

After workspace sign-in, the saved UCI Cloud environment ran a shell for `Suraj-creation/UCI`. The first fetch in Cloud resolved the named branch to `1f4c8c7f133c385feed9c8fc2ff45011b401349a`, the common ancestor with the candidate. A direct GitHub query from the Windows worktree resolved the ref to `6b1897429731be0c7ac6d661a65780ae55c275bd`. The Cloud retry resolved that same tip and verified candidate ancestry before checking the exact detached candidate.

UCI Cloud ran Linux `6.18.57` x86_64. `inspect_sqlite_runtime()` admitted 64-bit CPython `3.12.14` with linked SQLite `3.53.1` against the `3.51.3` minimum. Node `22.23.4` and system Chromium `154.0.8037.57` were available. The `/workspace` and `/workspace/scratch` paths resolve to overlayfs and `/tmp` to tmpfs. The mount check found no supported writable filesystem. The exact-candidate `qualify_storage()` rejected the disposable overlayfs home with `unsupported_storage_path`. UCI Cloud failed runner qualification. [Cloud preflight and command results](https://chatgpt.com/local/6b0aeaf2-bdd0-83ee-84ba-a284bf786051) · [Storage preflight](../../../../deeptutor/services/responsibility/config.py) · [SQLite runtime](../../../../deeptutor/services/responsibility/ledger.py)

Portable checks that do not need a qualified fixture home ran on the clean detached candidate in UCI Cloud.

| Linux command | Exit | Result |
| --- | ---: | --- |
| `python scripts/check_architecture.py` | 0 | Architecture boundaries passed. |
| `python scripts/export_frontend_contracts.py --check` | 0 | Generated contracts current. The retry used the provisioned virtual environment after the system Python import failed. |
| `cd web && npm run check:fast` | 0 | Contracts, dependency boundaries, typechecking and locale checks passed. Node passed 1,626 tests. Vitest passed 2,066 tests in 245 files. ESLint reported zero errors and 52 warnings. |

The Cloud run used the existing web dependencies after confirming the worktree lockfiles matched. Its offline npm install lacked cached packages and the registry mirror returned HTTP 403 on the online attempt. The portable checks left the product and tests unchanged. [Cloud command results](https://chatgpt.com/local/6b0aeaf2-bdd0-83ee-84ba-a284bf786051)

The repository lists zero self-hosted Actions runners. Full T17/T23 and E8 require an approved Linux runner with a writable, supported local mount, such as ext4 or XFS. Verify storage, WAL and exclusive process locking there. Run the full matrix including Linux process-kill and browser tests, the coordinated restore audit and `python -m pytest -q -p no:cacheprovider --tb=no tests` on the exact candidate in fresh synthetic homes. Attach the complete terminal summaries to that SHA. The pilot stays off through fixture qualification and the operator gates. [Exact-revision procedure](../CODEX_RESUME_HANDOFF_2026-11-27.md#h6--first_slice-t23-full-t17-on-one-exact-candidate-then-an-independent-audit) · [Linux interpreter setup](../../../../.github/workflows/tests.yml)

## 1. Candidate and environment

The independent product fixture audit below used `2293b0d1e`. Its host was Windows 11 x64, CPython 3.13.15 with SQLite 3.53.1, Node 24.14.1 and Playwright Chromium 1200. The storage preflight accepted the local temporary path. Each backend grouping used an isolated temporary runtime home. The packaged fixture app used local synthetic accounts, completions and clocks.

The standard [GitHub Actions attempt](https://github.com/Suraj-creation/UCI/actions/runs/46026496011) stopped before any runner steps at the earlier H4 checkpoint `470360239`. Its annotation reports failed payments or an account spending limit. The local machine has no Linux runtime available for the qualified process-kill and POSIX checks. Earlier Linux runs in the programme are historical evidence.

## 2. Gate summary against FIRST_SLICE.md §3.2

| Gate | Status |
| --- | --- |
| X1 | Windows fixture evidence in §4 and §5. The exact qualified Linux matrix is open. |
| X2 | Both required packaged S1 journeys passed on the exact product candidate. Each returned one expected and zero unexpected, skipped or flaky cases. |
| X3 | Live canary pending. |
| X4 | Temporary-copy CLI and paired-restore rehearsals passed. Real-host rehearsal remains open. |
| X5 | Architecture boundaries, import contracts, generated web contracts and locale checks passed. The S1 contracts describe the actual lifecycle, labels and receipts. |
| X6 | `npm run check:fast` passed on Windows and in the portable UCI Cloud Linux run on `545566f96`. The qualified T17 matrix is pending. §7 retains the inherited failures and separate D9 result. |
| X7 | Turn-recovery and contract group returned 34 passed and two skipped. |
| X8 | WAL verified on the upgraded synthetic store and the restored v3 store in §6. Verify the deployment store on the approved host. |
| X9 | Requires the operator, exact deployment revision and dates, host evidence, and stop and restore runbook. |

## 3. Method

The exact product lineage was checked before fixture runs. The packaged build came from `799befb78`; `git diff --exit-code 799befb78 2293b0d1e -- web deeptutor/__version__.py` verified identical frontend inputs. The browser runs reused that package with an exact manifest and matching server digest. Each phase started the backend of the candidate named above in a fresh home and checked the fixture instance through the loopback frontend. No live provider or real pilot data entered these runs.

## 4. Commands and results

| Command or group | Result |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider --tb=no tests/logging tests/responsibility/test_study_review_*.py` with the file glob expanded | 557 passed, 5 failed, 22 skipped independently. Notice and schedule logging and all new lifecycle tests passed together. |
| `python -m pytest` with `tests/app/test_waiting_turn_recovery.py`, `test_blocked_session_reclaims_itself.py`, `tests/runtime/coordination/test_journal_recovery.py`, contract export, handoff compatibility and integration | 34 passed, two skipped. |
| `python -m pytest` with `tests/api/test_practice.py`, `test_learning_offers.py`, `test_continue.py`, `tests/services/cron`, `tests/agents/chat/test_agent_loop.py`, `tests/agents/question` and `tests/app/test_turn_owner_policy_metadata.py` | 293 passed. |
| `python -m pytest` with `tests/cli/test_study_review_cmd.py`, entitlements, handoff access, and the auth context and cookie suites | 129 passed, six failed. See the platform breakdown below. |
| `python -m pytest -q -p no:cacheprovider --tb=no tests` in a fresh home (E8) | Windows collected 12,847 tests and the run exited without a terminal summary at 93%. Visible progress and supplemental runs are classified below. Qualified Linux E8 remains open. |
| `python scripts/check_architecture.py`, `lint-imports`, `python scripts/export_frontend_contracts.py --check` | Architecture OK, five kept and zero broken, contracts match. |
| `npm run check:fast` | Contracts, dependency boundaries and typecheck passed. Node stopped the command at the named stale-turn test. Its full Node component reported 1,625 passed and one failed. |
| `npm run lint` and `npm run i18n:check` | ESLint exited zero with 52 warnings. Locale checks passed across all six catalogs. |
| `npm run test:unit -- --maxWorkers=1` | 2,058 passed and eight failed across 245 files on identical web inputs. All eight failure names matched the pre-S1 comparison. |
| Focused S1 web files and locale tests | All 268 focused tests across eight S1 files passed. Node locale quality passed seven tests. |

The combined suite's two POSIX-mode assertions were `test_owner_hash_is_a_keyed_stable_pseudonym_and_the_key_is_private` and `test_v2_store_upgrades_in_place_with_a_private_pre_upgrade_copy`. Its three symlink cases were `test_the_upgrade_refuses_a_copy_path_that_is_a_symlink`, `test_fence_restored_copy_refuses_anything_but_a_stopped_study_review_copy`, and `test_purge_copy_refuses_what_is_not_a_stopped_recognised_copy_and_changes_nothing`. Twenty of the 22 skips were Linux-only process cuts. A POSIX log-mode fixture and the opt-in live-provider fixture accounted for the other two. Each failure or skip stays visible for qualification.

The access and restore group hit one missing `fcntl` check, one symlink privilege failure, and two POSIX inventory-permission expectations. Its other two failures were the held reader and writer checks. On Windows, the paired-file preflight allowed the fence even though another process still held the database open. This is a gap in Windows cold-restore qualification. The Linux host checks are required before the pilot.

### E8 Windows baseline follow-up

The exact-candidate full run emitted 12,062 progress markers across the 12,847 collected tests. The visible markers were 11,788 passes, 206 skips and 68 failures. The process exited before a pytest summary. The host stopped reporting progress during several long pauses. Its temporary execution-state request ended when the process exited.

Matching the visible markers to the collected test order produced this breakdown.

| Marks | Areas and confirmed examples |
| --- | --- |
| 11 | S1 CLI, study-review execution and ledger. These match the six and five cases from the focused groups above, including the Windows paired-file lock gap. |
| 23 | AppContainer, handoff registration, MCP and MinerU. Representative reruns confirmed missing `pywintypes` or `win32api` and the Windows symlink privilege failure. |
| 30 | Plugin install, planner and subagent worker tests. Sample reruns returned isolated dependency-install exit 2 and planner listener `hello_unavailable`. The remaining worker failures require separate triage. |
| 4 | Effects and research MCP. The sampled effects capacity case passed in isolation. The broader failures remain open. |

The combined tail retry exited again near the workspace suite. A narrower workspace run paused with `KeyboardInterrupt` after 20 passes. A fresh process-group retry of the same workspace subset reached 83 markers (79 passes and four failures) before losing its terminal summary. The adjacent bound-execution case passed individually. The separate content workspace module returned 17 passed, one failed and seven skipped. Its failing assertion expected slash-separated relative paths and got a relative path with Windows separators. No product or fixture code changed in these diagnostics.

Separate runs recovered the web-source group (48 passed) and the suites after workspace (649 passed, four skipped). These runs overlap the interrupted baseline and have separate totals. A full E8 summary on the qualified Linux host remains required.

### Packaged audits

| Phase of `scripts/verify_responsibility_slice.py` | Evidence |
| --- | --- |
| `offer-review-browser` | 1 expected, zero unexpected, skipped or flaky. Both native suggestions prepare the exact private review and reproduce the cue-free private later check with native checking disabled. |
| `native-check-browser` | 1 expected, zero unexpected, skipped or flaky. The real due open, canonical Practice check, 320 px and 412 px layout, long stored question and comparison, reminder targets and Ready fallback passed. |
| `study-review-browser` | 1 expected, zero unexpected, skipped or flaky. The legacy private study review, cross-device result and Continue flow passed. |
| `companion-browser` | 2 expected, zero unexpected, skipped or flaky. Desktop and mobile passed, including the German 200% equivalent layout at 206 px. D9 did not reproduce in this Windows run. |

## 5. Acceptance coverage, AC-1 to AC-81 and AC-3P

The referenced tests trace each acceptance requirement to its fixture. These rows distinguish coverage from qualification. The exact Linux matrix remains open for the slice. The package results above support the web and cross-device rows they exercised.

| Case | Coverage | Evidence scope |
| --- | --- | --- |
| AC-1 | `test_route_a_practice_review_runs_the_journey_and_records_one_event`; `test_notice_is_deferred_until_the_window_opens_and_released_within_two_seconds`; e2e native-check.audit.ts journey 4-9 | Windows fixture |
| AC-2 | `test_route_a_practice_review_runs_the_journey_and_records_one_event`; `test_the_same_command_replays_and_a_changed_payload_or_stale_version_conflicts` | Windows fixture |
| AC-3 | `test_loop_a_cut_after_tx1_recovers_the_original_request_without_recomputing`; `test_loop_a_cut_after_the_practice_commit_recovers_the_event_and_the_original_receipt`; `test_loop_a_cut_after_tx2_leaves_one_recorded_link_and_one_event`; `test_route_a_process_death_at_each_cut_recovers_one_event_and_the_original_request` | Windows fixture |
| AC-3P | `test_a_process_killed_after_tx1_recovers_the_original_request`; `test_a_process_killed_after_the_practice_commit_with_a_resolver_blocked_on_the_key`; `test_a_process_killed_after_tx2_leaves_one_recorded_link_and_one_event` | Linux process kill open |
| AC-4 | `test_route_an_edited_entry_withdraws_the_review_or_refuses_the_link`; `test_loop_an_edited_entry_before_the_write_refuses_native_conflict` | Windows fixture |
| AC-5 | `test_route_a_native_review_before_the_check_is_preceded_and_counted_once`; `test_loop_native_review_supersedes_the_notice_after_one_sweep` | Windows fixture |
| AC-6 | `test_initial_state_defers_a_due_time_outside_the_window`; `test_notice_is_deferred_until_the_window_opens_and_released_within_two_seconds` | Windows fixture |
| AC-7 | `test_the_second_notice_of_a_day_is_capped_without_taking_the_day`; `test_each_workspace_gets_its_own_daily_notice` | Windows fixture |
| AC-8 | `test_the_poll_that_observes_a_revocation_fences_without_an_attempt_row`; `test_loop_a_revoked_member_refuses_a_pending_link_access_lost_without_a_write`; `test_route_after_a_revocation_is_observed_every_protected_read_is_a_404` | Windows fixture |
| AC-9 | `test_entitlement_seam_is_closed_for_students_with_the_flag_off_and_on`; `test_token_free_recheck_applies_every_slice1_predicate_except_token` | Adapter and route fixtures |
| AC-10 | `test_held_back_hides_the_private_check_question_until_the_check_is_done`; `test_a_private_self_assessment_is_stored_once`; `test_route_the_result_hides_the_private_check_question_until_the_check_is_done` | Windows fixture |
| AC-11 | `test_heartbeat_renews_the_lease_through_a_200_second_draft_call` | Windows fixture |
| AC-12 | `test_restart_requeues_a_working_revision_and_holds_its_reservation`; `test_restart_closes_the_old_attempt_and_the_next_claim_stamps_the_new_incarnation` | Windows fixture |
| AC-13 | web `guided-review.spec.tsx` "a Practice objective check shows only the question and options"; web `guided-review.spec.tsx` "a Practice prose check is rated by the learner"; e2e native-check.audit.ts 412/320 px | Windows fixture |
| AC-14 | `test_route_two_clients_one_submits_and_the_other_gets_409_and_the_result`; web `guided-review.spec.tsx` "replaces a stale check control with the other device" | Windows fixture |
| AC-15 | `test_expiry_deletes_review_content_settles_no_link_and_retention_deletes_settled_ones`; `test_loop_expiry_scrubs_content_and_the_reconciler_settles_every_link_ac15`; no-callback and expired-source tests | Windows fixture |
| AC-16 | `test_holdout_can_review_in_practice_without_offer_derived_work` | Windows fixture |
| AC-17 | `test_route_a_check_in_a_review_bound_before_native_check_went_off_still_records` | Windows fixture |
| AC-18 | `test_cron_mounts_only_for_a_recorded_adult_owner_off_the_coworker_surface`; `test_a_coworker_send_records_its_surface_and_an_adult_owner`; web `companion-conversation.spec.tsx` "shows scheduling confirmed by the scoped chat tool" | Windows fixture |
| AC-19 | `test_cron_mounts_only_for_a_recorded_adult_owner_off_the_coworker_surface`; `test_question_pipeline_mounts_cron_only_for_a_recorded_adult_owner`; `test_compose_enabled_tools_requires_an_owner_policy_and_unknown_suppresses_cron`; `test_characterize_memory_tools_for_a_learning_policy_account_for_od_11` | Windows fixture |
| AC-20 | `test_a_job_cancelled_while_it_runs_is_not_brought_back`; `test_a_cancel_from_another_worker_during_the_run_wins` | Windows fixture |
| AC-21 | `test_fresh_store_is_v3_in_wal_without_a_pre_upgrade_copy`; `test_v2_store_upgrades_in_place_with_a_private_pre_upgrade_copy`; `test_v1_store_with_reviews_upgrades_with_a_copy_and_gains_the_v3_guidance_table`; `test_a_legacy_store_without_reviews_upgrades_without_a_copy`; `test_existing_v1_store_migrates_and_retires_guidance_with_the_review` | Windows migration/WAL verified; POSIX mode open |
| AC-22 | `test_an_incompatible_store_is_refused_and_left_byte_identical` | Windows fixture |
| AC-23 | `test_route_an_unreadable_practice_store_is_503_and_nothing_is_written` | Windows fixture |
| AC-24 | `test_loop_a_transient_practice_write_leaves_the_link_pending_and_the_next_step_records`; `test_route_a_check_in_a_review_bound_before_native_check_went_off_still_records` | Windows fixture |
| AC-25 | `test_route_a_prose_check_waits_for_the_learners_rating` | Windows fixture |
| AC-26 | `test_route_a_wrong_option_records_again_with_the_short_relearning_step` | Windows fixture |
| AC-27 | `test_acknowledge_not_now_is_idempotent_and_leaves_the_check_in_continue`; `test_stop_suppresses_with_opt_in_off_bumps_the_version_and_blocks_a_released_reenable`; `test_route_stopping_a_notice_bumps_the_guided_version_for_stale_tabs` | Windows fixture |
| AC-28 | `test_reminder_off_writes_no_notice_but_a_shadow_row_that_would_release`; `test_shadow_mode_rejects_a_reminder_and_records_shadow_rows_only`; web `guided-review.spec.tsx` "shows no remind control while reminders are in shadow, and offers none after scheduling (V6)" | Windows fixture |
| AC-29 | `test_http_review_ignores_a_client_supplied_origin` | Windows fixture |
| AC-30 | `test_replay_with_a_different_or_missing_origin_conflicts`; `test_review_stores_origin_only_when_given_and_replays_it` | Windows fixture |
| AC-31 | `test_route_notices_and_the_check_stay_inside_their_own_workspace`; `test_continue_lists_nothing_for_an_archived_workspace` | Windows fixture |
| AC-32 | `test_route_every_protected_route_is_a_generic_404_for_a_device_credential` | Windows fixture |
| AC-33 | `test_route_availability_names_the_reason_only_to_an_admin`; `test_a_second_service_on_one_home_takes_no_lock_runs_no_loop_and_reports_topology` | Second-service topology fixture |
| AC-34 | `test_an_account_absent_on_two_observations_a_day_apart_is_confirmed_then_erased`; `test_erasure_waits_for_two_observations_a_day_apart_and_logs_a_pseudonym` | Windows fixture |
| AC-35 | `test_route_the_operator_summary_suppresses_small_cells_and_is_admin_only` | Windows fixture |
| AC-36 | `test_verify_reports_a_recorded_link_without_its_event_and_a_refused_link_with_one`; `test_route_verify_lists_a_recorded_link_without_its_event_and_a_refused_one_with_it` | Windows fixture |
| AC-37 | `test_every_issue_refusal_is_raised_and_writes_nothing`; `test_the_reader_returns_none_for_expired_revoked_and_other_scope`; `test_no_product_caller_passes_a_work_kind_to_the_access_adapter`; `test_entitlement_seam_is_closed_for_students_with_the_flag_off_and_on` | Windows fixture |
| AC-38 | web `guided-review.spec.tsx` "looks up the receipt after the network drops, shows Check saved, and never posts a second time" | Windows fixture |
| AC-39 | `test_loop_a_pending_link_follows_the_pilot_end_the_stop_switch_and_the_reenable`; for notices (FINAL F1): `test_loop_the_operator_stop_releases_and_suppresses_no_notice`, `test_loop_shadow_releases_no_notice_but_still_settles_shadow_rows`, `test_loop_a_member_denied_in_the_poll_has_the_notice_suppressed_never_released`, `test_route_the_stale_notice_write_waits_for_an_enabled_pilot` | Windows fixture |
| AC-40 | `test_a_lost_lease_cancels_the_stage_writes_nothing_and_keeps_the_loop_polling` | Windows fixture |
| AC-41 | `test_cancel_stops_the_heartbeat_and_closes_stopped_when_the_call_returns`; `test_cancel_with_a_call_that_times_out_closes_fenced_no_effect_and_holds_spend`; `test_a_lease_that_lapses_under_a_live_stopping_call_is_stop_not_confirmed` | Windows fixture |
| AC-42 | `test_route_a_withdrawn_entry_is_a_404_with_no_row_and_an_unreadable_one_stays_private` | Windows fixture |
| AC-43 | `test_study_review_live.py` (skipped, opt-in) | Live canary open |
| AC-44 | `test_release_at_the_first_existing_in_window_minute_across_a_dst_gap`; `test_release_in_a_45_minute_offset_zone_uses_the_local_date` | Windows fixture |
| AC-45 | `tests/api/test_practice.py` reduced last-review origin; `practice-workflow.spec.tsx` objective, prose, elapsed delays and neutral fallback | Focused web and native provenance |
| AC-46 | web `study-review-due-checks.spec.tsx` "lists an available notice with a cue-free row and three 44 px controls"; web `responsibility-inbox.spec.tsx` "shows Due checks above Ready results in the Results filter" | Focused web and native browser |
| AC-47 | X7 files | Windows fixture |
| AC-48 | `test_study_review_execution.py` timeout, stop, denial, source-withdrawal, budget, and accounting fixtures; `study-review.spec.tsx` status copy | Windows fixture |
| AC-49 | `test_fence_restored_copy_cancels_open_work_scrubs_retired_and_erases_absent_owners`; `test_fence_restore_from_a_purged_v2_pre_upgrade_copy_keeps_the_erasure`; `test_route_a_review_that_a_restore_dropped_is_the_generic_404` | Windows fixture |
| AC-50 | `test_route_after_a_revocation_is_observed_every_protected_read_is_a_404[age_refused]`; `test_a_recorded_minor_is_refused_by_the_actor_the_work_and_the_loop`; `test_a_recorded_minor_is_neither_shown_acted_on_nor_evaluated` | Windows fixture |
| AC-51 | `test_loop_an_expired_review_records_late_from_the_event_never_refuses_it`; `test_loop_a_member_removed_after_the_write_is_recorded_late`; `test_loop_an_edited_entry_after_the_write_is_recorded_late`; `test_route_a_cut_after_the_write_is_recorded_late_never_refused_when_the_cause_applies` | Windows fixture |
| AC-52 | `test_check_events_count_in_analytics_and_notebook_queue`; `test_operator_summary_separates_check_events_by_origin_and_reports_next_native_review` | Windows fixture |
| AC-53 | `test_a_second_service_on_one_home_takes_no_lock_runs_no_loop_and_reports_topology` | Windows fixture |
| AC-54 | `test_account_budget_stops_at_the_od17_ceiling_for_24_hours`; `test_account_reserved_tokens_stop_at_the_ceiling_for_24_hours` | Windows fixture |
| AC-55 | `test_learner_jobs_are_skipped_with_their_records_kept_and_adult_jobs_run` | Windows fixture |
| AC-56 | `test_port_the_foreground_and_the_reconciler_race_makes_one_event` | Windows fixture |
| AC-57 | `test_two_authorized_revisions_record_two_native_events_but_one_d6_observation`; notice revision tests | Windows fixture |
| AC-58 | `test_an_account_absent_on_two_observations_a_day_apart_is_confirmed_then_erased`; `test_a_users_file_replaced_by_an_empty_one_suspends_erasure` | Windows fixture |
| AC-59 | `test_concurrent_openers_migrate_once_and_neither_fails`; `test_the_version_is_reread_inside_the_write_lock`; `test_a_busy_wal_switch_retries_then_reports_a_transient_store_busy` | Windows fixture |
| AC-60 | `test_a_busy_renewal_is_retried_at_the_next_tick_and_is_not_a_lost_lease`; `test_renew_raises_on_a_busy_store_and_changes_nothing` | Windows fixture |
| AC-61 | `test_stop_before_release_can_be_reversed_into_pending_or_deferred`; `test_stop_suppresses_with_opt_in_off_bumps_the_version_and_blocks_a_released_reenable`; web `guided-review.spec.tsx` "does not offer to turn a reminder back on once its notice was released" | Windows fixture |
| AC-62 | web `guided-review.spec.tsx` "replaces a stale check control with the other device"; web `guided-review.spec.tsx` "with verbal confidence anchors and Skip selected" | Windows fixture |
| AC-63 | `test_route_a_check_receipt_is_available_withdrawn_or_gone`; web `guided-review.spec.tsx` "says this check is no longer available for" | Windows fixture |
| AC-64 | `test_port_a_refusal_path_waits_on_the_key_while_the_writer_can_still_commit`; `test_port_a_resolver_whose_key_wait_expires_is_transient_and_changes_nothing`; `test_port_the_refuser_that_holds_the_key_first_leaves_no_event_and_no_later_write`; `test_loop_a_cut_after_the_practice_commit_recovers_the_event_and_the_original_receipt`; `test_a_process_killed_after_the_practice_commit_with_a_resolver_blocked_on_the_key`; `test_a_process_killed_after_tx1_recovers_the_original_request` | Windows keyed settlement/close fixtures; Linux process kill open |
| AC-65 | `test_two_workspaces_of_one_account_draw_from_one_allowance`; `test_another_account_has_its_own_allowance`; `test_held_and_settled_reservations_both_count_until_they_leave_the_window`; `test_budget_exhaustion_is_distinguishable_from_a_stale_lease`; `test_a_duplicate_at_the_ceiling_is_a_duplicate_not_a_budget_refusal`; `test_two_workspaces_of_one_account_share_one_allowance_in_the_loop`; `test_a_lost_lease_or_duplicate_reservation_is_a_fence_never_a_budget_refusal` | Windows fixture |
| AC-66 | `test_purge_the_last_pilot_member_needs_an_operator_record_and_keeps_the_schema`; `test_purge_refuses_an_identity_source_from_another_home_or_an_empty_one`; `test_fence_restore_of_a_purged_v3_cold_backup_with_the_live_store_removed`; `test_fence_restore_of_a_v3_cold_backup_is_refused_when_the_erasure_set_is_unknown`; `test_purge_refuses_while_the_copy_is_not_stopped_or_the_store_lock_is_held`; `test_purge_a_cold_backup_lists_the_recovery_set_and_rewrites_the_inventory` | Synthetic CLI rehearsal passes; POSIX clauses open |
| AC-67 | `test_loop_a_writer_admitted_before_the_observation_finishes_and_the_oracle_is_silent`; `test_loop_readmission_closes_the_interval_once_and_later_checks_are_not_flagged`; `test_loop_a_flap_between_two_polls_reopens_the_interval_and_flags_a_forced_write`; `test_loop_a_stale_actor_cannot_close_an_interval_and_the_recheck_refuses_its_write`; `test_route_a_write_admitted_before_the_revocation_finishes_but_the_reply_is_a_404`; `test_route_readmission_restores_true_states_and_new_checks_follow_the_restoration`; `test_continue_lists_nothing_for_an_archived_workspace`; web `guided-review.spec.tsx` "never says recorded for a pending link and never offers a resubmit for a saved check" | Windows fixture |
| AC-68 | `test_route_a_revocation_observed_before_the_final_admission_starts_no_guided_write`; reconciler and transient-admission cases in `test_study_review_native_check.py` | Windows fixture |
| AC-69 | Version-conflict foreground/reconciler, fresh admission witness and content-free replay cases in `test_study_review_native_check.py` | Windows fixture |
| AC-70 | `test_study_review_native_crash.py` Linux process cuts for profile removal, disabled account, learning policy and archived workspace; age refusal in process | Linux process kill open; recorded-age fixture in process |
| AC-71 | `test_loop_expiry_scrubs_content_and_the_reconciler_settles_every_link_ac15`; expiry no-callback proof, timed close and ownership recheck | Windows fixture |
| AC-72 | `test_study_review_cmd.py` paired Practice-only owners, verified removal, current file completeness, physical-file sharing, unrelated cut preservation and inventory-position output | Windows fixture |
| AC-73 | `test_study_review_cmd.py` digest mismatch, warm file or lock, intent-marker recovery and operator record; real CLI rehearsal | Warm file/digest proof and CLI rehearsal; Windows reader/writer lock gap, Linux pending |
| AC-74 | `test_study_review_native_check.py` complete pagination, older link, unreadable/empty and cursor verification; clean and two-finding paired v3 restore rehearsals | Windows fixture and real synthetic CLI |
| AC-75 | `test_two_authorized_revisions_record_two_native_events_but_one_d6_observation`; bounded cohort window | Windows fixture |
| AC-76 | `test_route_check_open_replays_its_disposition_and_keeps_notice_state`; `test_route_d6_window_verdict_survives_privacy_suppression`; persisted thresholds, guided navigation tests and native packaged audit | Windows backend and native browser |
| AC-77 | `test_opted_in_shadow_opportunity_is_persistent_and_never_backfilled`; phase transition notice release cases | Windows fixture |
| AC-78 | Practice-bound revision supersession in both scheduling orders; private later revision fixture in `test_study_review_notices.py` | Windows fixture |
| AC-79 | `german-locale-quality.test.ts` informal notices and six-locale scheduled chat job wording | All six catalogs |
| AC-80 | `native-check.audit.ts` 320/412 px long question, comparison and control sizes, plus review-only Ready fixture | Packaged 320 px and 412 px |
| AC-81 | `guided-review.spec.tsx`, Markdown/math headings, inert media and choices, and the packaged guided journey | Focused web and packaged guided journey |

## 6. Rollback and restore rehearsals

Actual `python -m deeptutor_cli.main study-review ...` commands used seeded temporary copies; the paired-cut rehearsal also exercised the signed-in operator verification route of the restored app.

| Rehearsal | Observation |
| --- | --- |
| Rollback control steps | Shadow withheld the notice. Disabling new native bindings kept the existing Practice binding. Operator stop prevented a write. Resume recorded exactly one original Practice event. |
| v2 code rollback | `fence-restore` cancelled two eligible old reviews and erased one owner. The v2 claim query went from three rows to zero. Running pre-S1 code against the fenced v2 file produced no claim. Repeat fence changed no bytes. The upgraded v3 file used WAL. |
| Last member | With no evidence, `purge-copy` refused `no_evidence`. A different deployment refused `generation_unknown`. Both left the copy byte-identical. The confirmed purge removed two rows and kept the v2 shape with zero owners. |
| Practice-only owner | Restore refused `practice_backup_of_erased_owner`. Classification succeeded. The file still present refused `recovery_set_marked_for_deletion`. Its absence without confirmation refused `disposition_unconfirmed`. The separately undeleted current file stayed intact. Digest mismatch returned `inventory_mismatch` and the warm pair returned `copy_not_cold`, both with unchanged bytes. After confirmed disposition, the cold retained pair passed. |
| Restored v3 with a real Practice link | The CLI verified two cold matching files. Both databases were restored from the same cut. The operator route reported `checked=1`, `unreadable=0`, empty recorded-missing and refused-present findings, `complete=true`, `clean=true`, and the original Practice event count was one. The restarted store used WAL. |
| Restored v3 with expected findings | A separate paired fixture preserved the original Practice event for a refused link and held a recorded link with no Practice event. The CLI verified two cold files before both were restored. The operator route reported `checked=2`, `unreadable=0`, one recorded-missing and one refused-present finding, `complete=true`, and `clean=false`. |

## 7. Baseline comparisons

The pre-S1 worktree used `1e6881c4434dd29e0f82d0f8fe81801d6734ecfc` and the same installed frontend dependencies and lockfile. The named candidate frontend inputs match the product candidate in §1. No inherited failure was waived.

| Test | Pre-S1 | Candidate | Classification |
| --- | --- | --- | --- |
| `chat-idle-recovery.test.ts`, loader skips subscribing to a stale turn | Failed | Failed | Inherited |
| `explainer-workspace-delivery.spec.tsx`, completed root | Failed | Failed | Inherited |
| Same file, failed root | Failed | Failed | Inherited |
| Same file, cancelled root | Failed | Failed | Inherited |
| Same file, undefined root | Failed | Failed | Inherited |
| Same file, empty root | Failed | Failed | Inherited |
| Same file, unknown root | Failed | Failed | Inherited |
| `handoff-effect-replay.spec.tsx`, code sign-in with strict mode off | Failed | Failed | Inherited |
| Same file, code sign-in with strict mode on | Failed | Failed | Inherited |

D9 is the tracked companion dialog overflow at 200% zoom in German, previously reproduced on the base. The exact-candidate Windows replay passed at that layout. Keep the historical comparison for the Linux rerun. The companion run is separate from the two S1 package gates.

## 8. Defects and gaps found

| Prior finding or new correction | Disposition |
| --- | --- |
| D1 and D9 | The nine named inherited X6 failures were repaired in `545566f96` and the full Windows web gate passed. The separate D9 companion case passed in the Windows audit and retains its historical result for Linux qualification. |
| D2 and D3 | H3 adds both authorized native-revision orders and replays, the separate later-activity count, and ordinary holdout Practice. Verified in `0b12f6234`. |
| D4 | Owner resolutions incorporated in H0 and H1. H3 and H4 reconcile open/acknowledgement and logging contracts. |
| D5 | H4 adds the 320 px review-only Ready fixture with tracking availability simulated unavailable and a real study-review notice. H4 also covers the earlier question and comparison at both widths. |
| D6 | H1 added all four expressible Linux process-kill revocation causes. The exact-candidate rerun awaits Linux. Recorded age refusal remains in-process. |
| D7 | Native adapter and second-service topology fixtures are covered. Deployment checks remain under X9. |
| D8 | FINAL round 1 updated the legacy audit for the additive availability field and the held-back question. See the exact `study-review-browser` result in §4. |
| H5 backup custody | Missing kept paired files, shared physical backups, and output including sensitive basenames were addressed in `2538d256a`. |
| H5 shutdown | The last admitted resolver owns lock release. Foreground tx1 rechecks ownership after the awaited read. Reopening cannot admit a queued prior request. The elapsed drain deadline includes executor scheduling. Closed in `2e8a5b73f` and `2293b0d1e`. |

## 9. Remaining operator and release gates

### 9.1 X9 and the operator runbook

Name the pilot operator, one-worker T1a Linux deployment, exact launch revision and dates. Establish E6 affected cron inventory and E8 baseline on the deployment, then verify the store lock, WAL and allow-listed fields in managed log sinks.

For each cold cut, record the study-review file and paired Practice database backups in the private inventory with path, SHA-256, and owner and workspace for each pair. Observe the same erasure window as the live store with the 30-day pre-upgrade and 35-day cold-backup maxima. `purge-copy` identifies the inventoried files by position. Affected retired cuts and linked physical files are handled through the runbook. The interrupted command re-establishes an intent-marked generation. An unrelated digest mismatch blocks restore.

Run `fence-restore` before enabling writes after a restore. Rehearse code rollback and paired v3 restore on the approved host and obtain a nonempty operator verification result with zero unreadable links and zero findings. Keep stop and restart decisions with the evidence. [Restore contract](../FIRST_SLICE.md#53-migration-and-rollback) · [Operator requirements](../CODEX_RESUME_HANDOFF_2026-11-27.md#7-gates-still-open-before-the-live-canary-operator-and-owner)

### 9.2 X3 live canary

Collect the adult attestation for every member before listing them. The first canary uses a single consenting adult in one workspace, with that person's offers visible, native checking enabled and reminders in shadow. The provider reaches ready and the exact check records the learner's original native Practice event with provenance. Keep this as its own evidence; the canary is excluded from cohort counts.

### 9.3 X6 resolution

The X6 repair and Windows and portable Linux passes are recorded above. Repeat the full deterministic frontend gate during the qualified exact-candidate Linux T17 run. Retain the pre-S1 comparison in §7. Any future waiver needs explicit owner approval, named paths, scope, risk, expiry and an owner.

### 9.4 D-6 pilot thresholds

The approved 7 days of consented shadow, 14 days of visible accrual, and up to 21 days of read-only follow-up apply after the canary and X9. Target at least 30 distinct eligible learner–item checks across at least five attested adults with one workspace per member. Enrollment, measurement and per-check notice opt-in are separate.

The new notice measure uses first availability inside the visible window and the first authorized due-page open after it. Acknowledgements, dismissals, polls and submission alone do not count as opens. Report missing receipts or incomplete coverage before G3. If the report establishes the rate is below 20% for at least 20 available notices, return reminders to shadow. The approved offer targets are 50% or more meaningful completion, 20% or less dismissal, and 10% or less wrong-topic or already-known feedback.

Stop affected writes on duplicate native evidence, a refused link with an event, a post-revocation write, wrong-scope exposure, or a restore that revives cancelled or erased data. Keep learner–item deduplication, objective grades, self-report, intervening Practice and missing follow-up distinct. [D-6 and release procedure](../FIRST_SLICE.md#113-pilot-enablement-canary-and-measurement-d-6-approved-2026-11-26)

### 9.5 Owner decisions and open rollout choices

OD-5 erasure priority and affected-cut dispositions are settled. AC-48(b) requires zero new provider dispatches and token reservations after observed withdrawal and reports a local closed claim independently. The account-wide ceiling is 61,440 reserved output tokens per rolling 24 hours and the model-only retry is bounded. The elapsed caption, guided rendering, German copy and reverse scheduling are implemented. The private held-back exposure limit and usage indexing stay recorded in the design. Later slices and student enablement retain their own review and owner gates. [Owner decisions](../OWNER_DECISIONS_2026-11-26.md#hardening-clarifications-2026-11-27)

## Audit

An independent reviewer confirmed Windows fixture evidence for `2293b0d1e4e8e032c729747e747c162b8a5ccf53`. The diff from that product commit under `deeptutor`, `deeptutor_cli`, `web`, `tests` and `scripts` was empty before and after the replay. All 82 acceptance rows were present.

- Sampled 16 acceptance rows, including expiry, holdout, caption, withdrawal, both native revisions, keyed settlement, backup custody, readmission, write admission and retry, open receipts and the guided page. Focused reruns passed 18 backend and 22 web tests.
- The combined logging and study-review rerun confirmed 557 passed, five failed and 22 skipped. The five failure identifiers matched §4. Notice and schedule logging and the shutdown cases passed.
- An independent `native-check-browser` replay passed with one expected and zero unexpected, skipped or flaky results in 243.5 seconds. The harness used the verified packaged frontend with the exact backend on fresh loopback ports. It recorded zero outbound attempts and no remaining owned processes after shutdown.
- The audit corrected the AC-15 references and identified the second AC-74 paired restore variant now recorded in §6.

The November 28 follow-up records the X6 repair and Windows and portable Linux results after this audit. Linux runner qualification, full T17/E8, the real-host rehearsal, the live canary and the measured pilot remain open.
