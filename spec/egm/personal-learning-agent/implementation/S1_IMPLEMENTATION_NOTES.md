# S1 "Verified later check": implementation notes

Running record of what each implementation batch did against [FIRST_SLICE.md](../FIRST_SLICE.md) (approved 2026-11-26, [OWNER_DECISIONS_2026-11-26.md](../OWNER_DECISIONS_2026-11-26.md)). Each batch appends one section: tasks, files, acceptance cases with test names, deviations, open issues. Later batches must stay consistent with the deviations recorded here.

## B1 — Practice provenance, read helpers and pure check rules

Tasks: T1, T2.

### Files changed

- `deeptutor/services/practice/storage.py` (T1)
- `tests/api/test_practice.py` (T1, extended)
- `deeptutor/services/responsibility/study_review_checks.py` (T2, new, standard library only)
- `tests/responsibility/test_study_review_checks.py` (T2, new)

### T1 behaviour

- `PracticeStore.review(..., origin: dict | None = None)`: stored as `outcome["origin"]` only when not `None`. On replay of a request id, an `origin` different from the stored one (including present versus absent, in either direction) raises `ReviewConflict`.
- Read-only helpers, all through a shared `_connect_readonly` (`mode=ro`, never creates a file): `read_check_item`, `read_native_reviews_since`, `read_first_native_review_after`, `read_event`.
- `state()` always carries `last_review` (`null` or `{reviewed_at, rating, self_report, origin}`), where `origin` is `null` or reduced to `kind`, `aid`, `reference_access`, `delay_s`. It is present for never-enrolled entries too.
- The HTTP route is unchanged: `ReviewRequest` does not declare `origin`, so a client-supplied one is dropped.

### T2 behaviour

`NS`, `native_request_id`, `notice_id` (pinned to the derivations of FIRST_SLICE.md §6.8), `Window` (frozen, `parse`, `as_dict`, `local`, `contains`), `Release` (named tuple `state, reason, available_at, available_day`), `notice_initial_state`, `notice_release`, `objective_rating`, `origin_record`.

### Acceptance cases covered

| AC | Test |
| --- | --- |
| AC-29 | `tests/api/test_practice.py::test_http_review_ignores_a_client_supplied_origin` |
| AC-30 | `test_replay_with_a_different_or_missing_origin_conflicts`; `test_review_stores_origin_only_when_given_and_replays_it` |
| AC-52 (analytics and notebook part) | `test_check_events_count_in_analytics_and_notebook_queue` (operator summary part belongs to T7/T8) |
| T1 helpers | `test_read_check_item_is_read_only_and_reports_version_and_withdrawal`, `test_read_helpers_open_the_notebook_read_only`, `test_read_native_reviews_since_ignores_the_same_revision_and_counts_another`, `test_read_first_native_review_after_skips_check_events`, `test_read_event_returns_the_stored_event_or_none`, `test_state_exposes_a_reduced_last_review` |
| AC-6 (unit part) | `tests/responsibility/test_study_review_checks.py::test_initial_state_defers_a_due_time_outside_the_window`, `test_release_waits_for_due_and_for_the_window_then_releases_once_open`, `test_release_overnight_waits_for_the_next_morning_and_names_the_local_day`, `test_a_taken_day_caps_without_taking_the_day` |
| AC-44 | `test_release_at_the_first_existing_in_window_minute_across_a_dst_gap`, `test_release_in_a_45_minute_offset_zone_uses_the_local_date`, `test_a_repeated_hour_can_match_twice_but_never_leaves_the_window` |
| Window bounds 0/1440 | `test_window_parse_accepts_valid_bounds`, `test_window_parse_rejects_invalid_zone_or_bounds`, `test_window_membership_at_the_zero_and_1440_bounds` |
| Other | `test_identities_are_deterministic_32_hex_and_separated`, `test_objective_rating_*`, `test_origin_record_*`, `test_module_uses_only_the_standard_library` |

### Deviations and conservative choices

1. `read_check_item` returns `None` for a missing notebook entry and raises `sqlite3.OperationalError` when the Practice database cannot be opened (a missing file included, since `mode=ro` never creates one). §6.5 does not say which; the port (T6) maps `sqlite3.Error` to `NativeUnavailable` and `None` to the conversion it chooses (FIRST_SLICE.md §8.1: a deleted entry after tx1 is `native_conflict`). `withdrawn` uses the same expression as `read_study_review_question` (voided, deleted session, or conversation entry without its session).
2. `read_native_reviews_since(..., exclude_origin=None)` counts every event after `since`, because nothing is excluded. `exclude_origin` is keyword-only and optional; the T6 port must always pass `(review_id, revision)`. An event whose origin lacks `review_id` or `revision` counts as another revision's (never silently ignored).
3. `read_event` returns `{request_id, entry_id, rating, answer, reviewed_at, outcome}` with the parsed outcome (so `self_report` and `origin` are read from `outcome`). §6.5 names no shape.
4. `Window.parse` is stricter than the router model of §6.1.1: it rejects unknown keys, non-`int` (including `bool` and float) bounds, and a window shorter than 60 minutes (the §6.1.1 rule `end - start >= 60`), and a zone name over 64 characters or one that cannot load. The router model (T8) should keep the same limits.
5. `objective_rating` raises `TypeError` for anything but a `bool`, so an ungradable (`None`) answer can never be rated `good` by default. `origin_record` raises `ValueError` for a non-finite or negative `delay_s`, a revision below 1, an empty review id and a non-bool `preceded`, rather than storing a label that misdescribes the event. A caller at tx1 therefore must not pass a delay computed against a clock that stepped backwards without clamping it first; the router normally guarantees `now >= due_at`.
6. `Release` is a named tuple `(state, reason, available_at, available_day)`; §6.1.4 left the return type's name open.
7. `Window` also exposes `local(at)` and `contains(at)` helpers (used by `notice_initial_state` and `notice_release`); the loop (T7) can reuse them for the shadow rows of §9.4.

### Open issues for later batches

- The ledger (T5) must compute `delay_s` as `tx1_time - scheduled_at` and call `origin_record` exactly once; it should clamp or refuse a negative value before calling.
- `last_review` is an extra query inside `state()`, which `GET /questions/{id}` calls once per view and `queue` once per row. It reads the `idx_practice_history(entry_id, reviewed_at)` index, so cost is one indexed lookup per call; no change needed unless the queue shows measurable load.
- `read_first_native_review_after` and `read_event` are unused until T7/T8 (operator summary, reconciliation and verification).
- Practice analytics and the notebook queue read check events unchanged, as decided in F17; T8 must add the operator-summary half of AC-52.
- `spec/backend/api-practice.md` still needs the T16 contract update (`origin`, `last_review`, read helpers). B1 did not touch spec contracts because T16 owns them.

### B1 review round 1

Review: `implementation/reviews/B1-review.md` (4 minor findings, all verified against the code; none rebutted).

- **F1: fixed.** `read_native_reviews_since` now takes `exclude_origin: tuple[str, int]` as a required keyword (the `OR :review_id IS NULL` clause is gone), as §6.5 gives it. Passing nothing or `None` raises `TypeError`; new test `test_read_native_reviews_since_requires_the_excluded_origin`. This supersedes deviation 2 above: there is no count-everything mode.
- **F2: fixed.** `Window.parse` accepts only names in `zoneinfo.available_timezones()` minus the pseudo-zones `localtime`, `posixrules` and `Factory` (probe on this host confirmed `localtime` and `Factory` were accepted before). The set is computed once at import. `localtime`, `posixrules` and `Factory` were added to `test_window_parse_rejects_invalid_zone_or_bounds`. T8 should keep the same rule.
- **F3: fixed.** `test_read_helpers_open_the_notebook_read_only` now runs each helper against the seeded database (with a native review) and asserts the database bytes and mtime are unchanged and no `-journal` exists. Deviation from the reviewer's wording: a `mode=ro` reader of a WAL database creates empty `-wal`/`-shm` sidecars, so the test accepts those only if the WAL is empty (size 0). The SQLite-refuses-DELETE half was dropped.
- **F4: fixed.** `state()` opens one deferred `BEGIN` on its connection before the two SELECTs, so the state row and the newest event come from one snapshot (the connection context manager commits on exit).

Verification: `tests/api` (1284 passed, 30 skipped), `tests/responsibility/test_study_review_checks.py`, `check_architecture.py` (OK), `lint-imports` (5 kept, 0 broken), ruff check clean.

## B2 — study-review ledger schema v3, migration, lease renewal, incarnation, attempt closure, restore fencing

Tasks: T3, T4. Ledger only: no loop, router or CLI change (T7, T8, T18 consume this API).

### Files changed

- `deeptutor/services/responsibility/study_review_ledger.py` (T3, T4)
- `deeptutor/services/responsibility/study_review_errors.py` (new `StudyReviewUnavailable`)
- `tests/responsibility/test_study_review_ledger.py` (extended; one test rewritten, see deviation 8)
- `tests/responsibility/test_study_review_guidance.py` (the v1 migration test now expects `user_version == 3`)

### T3 behaviour

- `_SCHEMA_VERSION = 3`. `_SCHEMA` and the v2 `_GUIDANCE_SCHEMA` stay as frozen recognition constants; `_GUIDANCE_SCHEMA_V3`, `_GUIDANCE_REBUILD` and `_V3_STATEMENTS` carry FIRST_SLICE.md §5.1 verbatim (guidance rebuild, outcome links, notices, shadow notices, erasure candidates, incarnations, `owner_incarnation` and `close_basis` on attempts).
- `__init__` runs §5.2: fast-path classify on a plain connection (v3 returns to the WAL step); `v1`/`v2` need the exact frozen schema set, `(0, 0)` needs an empty file, anything else raises `StudyReviewConflict("Incompatible study review store")` before any write or copy; `sqlite3.Connection.backup()` to `<file>.pre-v3-<UTC yyyymmddTHHMMSSZ>` (`O_CREAT|O_EXCL|O_NOFOLLOW`, mode 0600, symlink or reparse refused, partial copy removed on failure) only when the store holds at least one review; a migration connection with `foreign_keys=OFF` (not `_transaction`) and `BEGIN IMMEDIATE`, which re-classifies inside the lock (v3 means rollback and continue to WAL; any other change means rollback and restart); `foreign_key_check` empty or rollback; `user_version = 3`; then `PRAGMA journal_mode=WAL` outside any transaction, 5 tries with backoff, else `StudyReviewUnavailable("store_busy")`. `study_review.upgrade` is logged with the §9.1 fields.
- Every existing `StudyReviewLedger(path)` open now ends in WAL. `_transaction` is unchanged and never sets the journal mode.
- Guidance rows written by the existing `guided_action` now set `submitted_at` when the phase is `checked`, because the v3 CHECK ties `submitted_at` to the `submitted` and `checked` phases. This is the only change to the existing guided write path; T5 owns the rest.

### T4 behaviour

- `renew(review_id, revision, lease_id, *, lease_seconds=180)`: one write transaction updates the open attempt first (a 0-row update returns `lost`) and then the revision. `renewed` when the lease is live, `stopping` when the revision is stopping under that lease, `lost` otherwise. A busy or I/O error propagates.
- `start_incarnation()`: inserts incarnation `k = max + 1`, closes every open attempt with `owner_incarnation` NULL or `< k` (`owner_restart`, or `fenced_no_effect` when its revision is `stopping`), requeues the revision that holds the lease (`working` becomes `queued/owner_restart` with phase `verifying` when a draft exists, or `failed/attempts_exhausted` at 3 attempts; `stopping` resolves to its stop target), leaves usage reservations unsettled, logs `study_review.incarnation`.
- `claim(eligible, *, lease_seconds=180, incarnation=None)` stamps `owner_incarnation` and closes the revision's earlier open attempts as `lease_expired` in the same transaction.
- `_end_attempt` takes `close_basis`; `finish` records `finished`, `stopped` (a stop target was set) or `fenced_no_effect`. `finish(..., stop_basis="fenced_no_effect")` ends the attempt, leaves reservations unsettled and applies the normal retry rule (so a timeout becomes `queued` with the caller's reason, or `failed` at 3 attempts) or, when a stop was requested, the stop target.
- `reserve_usage` refuses a reservation that would take the member's reserved output tokens over 61,440 in the last 86,400 s (OD-17), in the same transaction as the insert. New read helper `reserved_tokens_24h(owner_id, workspace_id)`. **(Superseded 2026-11-26: the ceiling is per account; see "Continuation brief reconciliation" below.)**
- `_CONTROL_STATES` allows `retry` and `request_changes` from `stop_not_confirmed`, and `action()` refuses them while any attempt of the revision has `expires_at > now`.
- `fence_restored_copy(restored_path, *, erased_owners=())`: refuses a symlink, a missing path, the live file itself, a non-v1/v2 copy, a copy with a hot journal or non-empty `-wal`. In one transaction it erases the rows of every owner absent from the live store (or named in `erased_owners`), ends open attempts, cancels `queued`/`working`/`stopping` revisions with `reason='rollback_fenced'`, and scrubs every review retired, expired or absent in the live store. Returns counts only: `cancelled`, `retired`, `erased_owners`, `erased_reviews`. Idempotent.

### Acceptance cases covered

| AC | Test |
| --- | --- |
| AC-21 | `test_fresh_store_is_v3_in_wal_without_a_pre_upgrade_copy`, `test_v2_store_upgrades_in_place_with_a_private_pre_upgrade_copy`, `test_v1_store_with_reviews_upgrades_with_a_copy_and_gains_the_v3_guidance_table`, `test_a_legacy_store_without_reviews_upgrades_without_a_copy`, `test_the_upgrade_is_refused_when_the_copy_cannot_be_written`, `test_the_upgrade_refuses_a_copy_path_that_is_a_symlink`; `test_study_review_guidance.py::test_existing_v1_store_migrates_and_retires_guidance_with_the_review` (expects 3) |
| AC-22 | `test_an_incompatible_store_is_refused_and_left_byte_identical` (altered v2, `user_version = 4`, foreign application id, foreign table in a blank file) |
| AC-59 | `test_concurrent_openers_migrate_once_and_neither_fails`, `test_the_version_is_reread_inside_the_write_lock`, `test_a_busy_wal_switch_retries_then_reports_a_transient_store_busy` |
| AC-12 (ledger) | `test_restart_requeues_a_working_revision_and_holds_its_reservation` and the other `test_restart_*` tests |
| AC-48 (ledger) | `test_a_provider_timeout_closes_fenced_no_effect_and_retries`, `test_a_provider_timeout_on_the_last_attempt_fails_retryably`, `test_retry_and_request_changes_leave_an_expired_stop_not_confirmed`, `test_a_lapsed_stopping_revision_can_be_retried_once_every_attempt_expired` |
| AC-41 (ledger part, unlisted in T4) | `test_a_timeout_after_cancel_closes_cancelled_fenced_no_effect` |
| AC-49 | `test_fence_restored_copy_cancels_open_work_scrubs_retired_and_erases_absent_owners` (includes the v2 claim query against the fenced copy), plus the other `test_fence_restored_copy_*` tests |
| AC-54 (ledger) | `test_member_reserved_tokens_stop_at_the_ceiling_for_24_hours`, `test_one_token_over_the_ceiling_is_refused_in_the_same_transaction`, `test_the_ceiling_is_per_member_workspace_and_owner`, `test_another_members_spend_never_counts_against_this_member` |
| AC-60 (ledger) | `test_renew_raises_on_a_busy_store_and_changes_nothing`; return values: `test_renew_extends_the_revision_and_the_attempt_together`, `test_renew_is_capped_by_the_review_expiry`, `test_renew_reports_stopping_without_extending`, `test_renew_is_lost_for_every_writer_that_no_longer_holds_the_lease` |

### Deviations and conservative choices

1. `StudyReviewUnavailable(reason)` lives in `study_review_errors.py` (the spec names it without a home). `reason` is `store_busy`, `upgrade_copy_failed`, `upgrade_copy_unsafe`. T7's availability mapping should report `store_busy` as transient and the other two as `store_busy`-class operator errors; only `StudyReviewConflict` maps to `store_incompatible`.
2. `claim(..., incarnation=None)` is optional so the current loop (`app/study_review.py`, not in this batch) and every existing test keep working; the attempt then carries `owner_incarnation = NULL`. T7 must always pass it. The spec's "no claim before the incarnation exists" is a loop rule.
3. `start_incarnation` resolves a `stopping` revision to its `stop_target` (`cancelled`, `blocked` or `failed`), not always `cancelled`: a revision fenced `blocked` by a revoked member must not become `cancelled`. For the owner-cancel case this is exactly the spec's `cancelled`.
4. `renew` returns `stopping` for a `stopping` revision under the caller's lease even after the lease lapsed, so the stage task is not cancelled before it can confirm the stop. It never shortens an existing lease (`max` of the current and the new expiry). Only the latest revision can renew, as for `checkpoint`.
5. The ceiling is per member = `(owner_id, workspace_id)`, the unit of the pilot file and of `eligible`, not per account. An account in two workspaces has two allowances. **(Superseded 2026-11-26: the ceiling is per account; see "Continuation brief reconciliation" below.)**
6. `reserve_usage` still returns `bool`. T7 distinguishes `budget_exhausted` from a fence with `reserved_tokens_24h(...)` after a `False` (the helper is new and tiny). `study_review.budget_exhausted` can log that value.
7. `fence_restored_copy` takes the optional keyword `erased_owners`. The ledger cannot read `users.json`, so "without a current native record" (§5.3) is the caller's input (T18 passes it through the owner port); "erased from v3" is "owner has no review row in the live store". A review is scrubbed when it is retired, past `expires_at`, or absent in the live store. The copy's `retired_at` is the live clock's now. A copy of a v1 store is accepted.
8. Mandated behaviour change to an existing test: `test_cancel_cannot_confirm_stop_while_a_replaced_attempt_might_be_running` relied on a re-claimed expired attempt staying open. F6 and §8.2 close it at re-claim, so that test now reopens the attempt by hand to keep covering a v2-era unclosed attempt, and `test_reclaim_closes_the_replaced_attempt_so_a_later_stop_is_confirmed` pins the new behaviour. Practical effect: a stop is confirmed once the live attempt ends, without waiting for a replaced attempt's late call (its writes are fenced; its spend stays reserved).
9. The pre-upgrade copy collision rule: a second opener in the same UTC second finds the path taken and retries from step 1 (it then sees v3), instead of refusing. A stale copy of the same second makes the open fail with `upgrade_copy_failed`-class `StudyReviewUnavailable` after the retries (`_UPGRADE_ATTEMPTS = 8`).
10. A busy migration lock (`BEGIN IMMEDIATE` or `COMMIT`, 5 s wait) is reported as `StudyReviewUnavailable("store_busy")`, not a raw `OperationalError`.

### Open issues for later batches

- T7 must pass `incarnation=` to `claim`, call `start_incarnation()` once before the first claim, wrap renewal in the heartbeat (`renew` raises on busy), use `stop_basis="fenced_no_effect"` on provider timeouts, and map `StudyReviewUnavailable.reason` and `StudyReviewConflict` to the availability reasons.
- `study_review.attempt_closed` (§9.1) is not logged by the ledger: it needs `stage` and `failure_class`, which only the loop knows. T7 should log it after `finish`.
- `retire_expired`, `erase_account`, guidance binding, outcome links, notices and shadow rows still need T5; the v3 tables exist but nothing writes them yet. `retire_expired` already deletes guidance rows only; outcome, notice and shadow rows of a retired review are T5's extension.
- `deeptutor study-review fence-restore` and `purge-copy` (T18) call `fence_restored_copy` and must supply `erased_owners` from `identity.read_current_native_record`; the AC-49 offer-store 404 half is router level.
- `spec/backend/*` contracts are untouched (T16).
- Existing opens of a v2 pilot file by the running app now create the pre-upgrade copy on the first S1 start regardless of `native_check` (Q2). The operator runbook (E9) must delete the copy within 30 days and purge erased accounts from it (OD-5).

### B2 review round 1

- **F1: fixed.** `fence_restored_copy` now refuses with `StudyReviewConflict` before writing anything when (a) the live store has no `study_review_items` but the copy does ("holds no reviews"; this holds even when `erased_owners` is passed, since an empty live store is never a real one), or (b) the owners absent from the live store and not named in `erased_owners` exceed `max(2, 10%)` of the copy's owners (same rule as the §8.6 live sweep). Owners named in `erased_owners` are exempt from the count. Tests: `test_fence_restored_copy_refuses_a_live_store_that_holds_no_reviews`, `test_fence_restored_copy_refuses_when_too_many_owners_are_only_absent` (both assert the copy is byte-identical after the refusal). **Dependency for T5:** "erased from v3" still means "the owner has no `study_review_items` row in the live store", so `erase_account` must delete the owner's items rows (not only retire them) for the restore fence to stay correct under OD-5. Deviation 7 above now reads with these two guards.
- **F2: fixed.** `_open_store` now logs `study_review.upgrade` for every copy it writes, with a new `outcome` field (`migrated`, `restart`, `aborted`; `aborted` covers a `foreign_key_check` conflict, a busy lock and any other exit of `_migrate`). When `_migrate` reports that another opener already committed v3, the copy this opener just took holds the v3 schema, so it is deleted (it is the file this call created). Consequence: the concurrent-openers race leaves one copy, not two, and §5.3's "newest copy" rule can never pick a v3 file. `test_the_version_is_reread_inside_the_write_lock` now asserts a single copy that is still v2; new tests `test_the_upgrade_logs_the_copy_with_its_outcome_and_no_learner_text` and `test_a_copy_left_by_a_failed_migration_is_still_logged`. A copy kept after `restart` or `aborted` is a real pre-v3 copy of a v1/v2 file and stays for the operator to purge (OD-5), now logged.
- **F3: fixed.** The probe in `_open_store` maps a non-busy `sqlite3.DatabaseError` that is not an `OperationalError` (not a database, malformed) to `StudyReviewConflict("Incompatible study review store")`; busy and unable-to-open errors keep their existing handling. `not_a_database` added to the AC-22 parametrized test (file left byte-identical, no copy, no `-wal`).
- **F4: accepted, assigned to T8.** Verified: `StudyReviewUnavailable` is not referenced outside the responsibility service, and `_actor`, `availability` and `continue_targets` do not map it. Added to the open issues below. No code change in this batch (the router is not in B2's file list).
- **F5: fixed.** `_open_store` remembers whether the last failed iteration was a `_CopyExists` and then raises `StudyReviewUnavailable("upgrade_copy_failed")` instead of `store_busy` (a stale same-stamp copy is permanent under a frozen clock). Deviation 9 is now accurate: the error is `upgrade_copy_failed`. Test: `test_a_stale_copy_under_a_frozen_clock_is_a_permanent_copy_failure`.
- **F6: recorded for the owner, no code change.** **(Superseded 2026-11-26: the ceiling is per account; see "Continuation brief reconciliation" below.)** The OD-17 ceiling is summed per `(owner_id, workspace_id)` (deviation 5), because pilot members are `(account_id, workspace_id)` pairs. ARCHITECTURE.md says "per-owner ceilings"; the owner should confirm whether an account enrolled in N workspaces gets N allowances. If per account was intended, drop `workspace_id` from `_reserved_tokens` (one line) and from `test_the_ceiling_is_per_member_workspace_and_owner`. T16 must state the chosen interpretation in the backend contract.
- **F7: fixed.** New tests: `test_the_upgrade_logs_the_copy_with_its_outcome_and_no_learner_text` (every §9.1 `study_review.upgrade` field; no title text in the log), `test_start_incarnation_logs_counts_only` (`study_review.incarnation` fields; no draft or title text), `test_a_busy_wal_switch_retries_then_reports_a_transient_store_busy` now records the back-off sleeps and asserts `_WAL_TRIES - 1` retries, and `test_a_lapsed_lease_still_closes_its_attempt_with_the_stop_basis` (`finish(stop_basis="fenced_no_effect")` after the lease lapsed returns False, closes the attempt `fenced_no_effect`, leaves the review `queued/worker_lease_expired`, and the next claim is attempt 2). No code change was needed for the last one.

Open issue added for T8: map `StudyReviewUnavailable` (reason `store_busy`, `upgrade_copy_failed`, `upgrade_copy_unsafe`) to HTTP 503 and to the §6.6 availability reason in `_actor`, `availability` and `continue_targets` of `deeptutor/api/routers/study_reviews.py`; a busy WAL switch on first open must not surface as a 500.

## B3 — ledger guidance, outcome links and due notices

Tasks: T5. Ledger and guidance module only: no router, loop, port, Continue or web change (T6 to T9, T12 to T14 consume this API). Every new parameter of an existing method is optional with the old behaviour as its default, so the unchanged router and Continue keep working (the extra projection keys are ignored by `StudyReviewGuidedView`).

### Files changed

- `deeptutor/services/responsibility/study_review_guidance.py`
- `deeptutor/services/responsibility/study_review_ledger.py`
- `tests/responsibility/test_study_review_guidance.py` (extended)
- `tests/responsibility/test_study_review_notices.py` (new)

### Behaviour

Guidance module: `GuidanceAction` and `GuidancePhase` carry the new values; `GuidedQuestions.for_binding(result, binding)` (practice = `questions[:3]` and no generated check; `from_result` stays, private); `GuidedPractice` gains `binding`, `submitted_at`, `self_assessment`, `remind`, `window`; `apply` implements `check` (private to `checked`, practice prose to `submitted`), `advance` with window and reminder, `self_assess` and `remind`; the projection adds `binding`, `outcome`, `needs_rating`, `notice`, `remind`, `window`, `scheduled_at`, `submitted_at`, `self_assessment`. `check` (the Practice item) and `practised_at` are not in the ledger projection: the router adds them (they need Practice). For a practice binding the ledger returns no `question`, `reference` or Practice options in `due`, `submitted` or `checked`.

Ledger:

- `guided(…, binding="private")`, `guided_action(…, binding, command_id, confidence, self_assessment, remind, window, due_notices)`: the binding applies only when the row is created. A `command_id` writes a receipt `guided:<action>` (fingerprint of §6.1.1) and replays to the current projection. Scheduling creates the notice (`notice_initial_state`) or, with a window and no reminder, a shadow row, and supersedes earlier revisions' open notices in the same transaction. `check` acknowledges a released notice or makes an unreleased one `suppressed/stale`, and closes the shadow row. `check_scheduled` is logged after commit.
- `submit_check` (tx1 of an objective check), `rate` (tx1 of a prose rating), `record_outcome` and `refuse_outcome` (tx2, idempotent on a terminal link, guidance `checked`, `version + 1`, `last_command = native:<state>`), `pending_outcomes(older_than_seconds, limit)`, `outcome`, `outcome_links`. The link freezes answer, rating, `self_report` and the full origin at tx1 (`origin_record` called once, `delay_s = tx1 - scheduled_at`); `pending_outcomes` and the tx1 return value rebuild the payload from the row only.
- Notices: `list_notices`, `acknowledge_notice`, `stop_notice`, `release_due_notices` (one transaction per notice, per-notice exceptions logged and skipped, `study_review.notice_transition` logged after commit with `lag_s`), `suppress_notices` (by reason, optionally one check), `suppress_ineligible_notices`, `open_native_targets`, reminder re-enable from `suppressed/opt_in_off` only while `available_day IS NULL`. The daily cap is per `(owner, workspace, day)`; a capped notice is written without a day.
- `held_back`, `erase_account`, `operator_counts(since, until)`, `known_owners`, `observe_absence`; `guided_status` and `guided_targets` include `submitted`; `retire_expired(*, native_event=None)` also deletes notices and shadow rows with the guidance, resolves pending links of expired reviews, and deletes recorded or refused links past `retain_until` (16 per call).

### Acceptance cases covered (ledger level)

| AC | Test |
| --- | --- |
| AC-6 | `test_notice_is_deferred_until_the_window_opens_and_released_within_two_seconds`, `test_a_notice_due_inside_the_window_is_pending_then_released_at_due` |
| AC-7 | `test_the_second_notice_of_a_day_is_capped_without_taking_the_day`, `test_each_workspace_gets_its_own_daily_notice`, `test_a_stopped_released_notice_keeps_its_day_so_the_cap_still_holds` |
| AC-10 (ledger) | `test_study_review_guidance.py::test_held_back_hides_the_private_check_question_until_the_check_is_done`, `test_a_one_question_private_review_holds_nothing_back`, `test_a_private_self_assessment_is_stored_once`, `test_self_assessment_needs_a_finished_private_check`, `test_private_check_rejects_fields_it_does_not_take` |
| AC-15 | `test_expiry_deletes_review_state_resolves_pending_links_and_keeps_recorded_ones` (including deletion at `retain_until`) |
| AC-27 | `test_acknowledge_not_now_is_idempotent_and_leaves_the_check_in_continue`, `test_stop_suppresses_with_opt_in_off_bumps_the_version_and_blocks_a_released_reenable` |
| AC-28 | `test_reminder_off_writes_no_notice_but_a_shadow_row_that_would_release`, `test_shadow_mode_rejects_a_reminder_and_records_shadow_rows_only`, `test_a_shadow_row_counts_the_cap_against_real_notices_and_other_shadow_rows` |
| AC-34 | `test_an_account_absent_on_two_observations_a_day_apart_is_confirmed_then_erased` (the `study_review.erased` log is T7) |
| AC-57 (ledger) | `test_a_later_revision_scheduling_supersedes_the_earlier_open_notice` |
| AC-58 (ledger) | `test_an_account_absent_on_two_observations_a_day_apart_is_confirmed_then_erased`, `test_a_returning_account_clears_its_erasure_candidacy` (the `{}` suspension is T7) |
| AC-61 | `test_stop_before_release_can_be_reversed_into_pending_or_deferred`, `test_stop_suppresses_with_opt_in_off_…` (second case) |
| AC-1/2/25/26 (ledger part) | `test_objective_check_freezes_the_payload_then_records_the_outcome`, `test_a_wrong_answer_freezes_the_rating_again`, `test_the_same_command_replays_and_a_changed_payload_or_stale_version_conflicts`, `test_prose_check_is_submitted_then_rated_once_with_a_self_report` |
| AC-51 (ledger part) | `test_a_late_link_takes_the_events_rating_without_an_access_check`, `test_an_expired_pending_link_becomes_late_when_practice_holds_the_event` |
| Other | binding fixed at creation, question split, command receipts, `submit_check`/`rate` refusals, `refuse_outcome`, `pending_outcomes`, `list_notices`, suppression, `open_native_targets`, `operator_counts`, `retire_expired` callback failure and ungraded event |

### Deviations and conservative choices

1. `guided_action` refuses `action="rate"` (ValueError): a rating creates the outcome link and goes through `rate()`. A practice-bound `check` in `guided_action` is the prose path (`submitted`); the router decides objective versus prose from the Practice item and calls `submit_check` for objective items. The ledger cannot tell them apart.
2. `confidence` is accepted by `guided_action("check")` for a practice binding so the receipt fingerprint covers it, but it is not stored for the prose path: the link does not exist until `rate` and the rate command carries no confidence. `confidence` on a private check raises `StudyReviewConflict` (409), as §6.1.3 lists.
3. Field-matrix violations raise `ValueError` in the ledger, as the existing answer rule does. The router (T8) must validate them to 422 before calling; until T8 an unknown combination reaches the old router as a 500. Missing windows for `remind=true` raise `ValueError`; `remind=true` while `due_notices != "visible"` raises `StudyReviewConflict`.
4. `due_notices` is a keyword of `guided_action` (default `"shadow"`), because the ledger cannot read the pilot file. The router passes `profile.due_notices`.
5. `supersede_earlier_revisions` is an internal helper without an `entry_id` argument: every revision of a review item shares its pin, so the entry is the same by construction. It also closes the earlier revisions' waiting shadow rows.
6. `pending_outcomes(older_than, limit)`: `older_than` is an age in seconds (10 for the reconciler); rows include `review_live` and also cover links of expired reviews.
7. `retire_expired` resolves pending links of expired reviews itself (AC-15) and takes an optional `native_event(link) -> {rating, correct, native_due_at} | None` so T7 can look for the Practice event first (AC-51a: the §8.6 order runs `retire_expired` before reconciliation). Without a callback no link is resolved (review round 1, M1: Practice was never asked, so nothing may be refused, §8.1); the content still expires and the reconciler settles the link via `read_event`. A callback that raises, a malformed event (rating outside the four, a non-numeric `native_due_at`), or an event without a grade for an objective link, leaves the link pending for the reconciler. The callback runs before the ledger transaction.
8. `record_outcome` for a `late` link takes the event's rating (not the frozen one) and stores `access_checked_at` as given (NULL allowed); a non-late call with a rating other than the frozen one is a `StudyReviewConflict`. `recorded_at` is the ledger clock.
9. `known_owners` includes owners with review items, not only links, notices and shadow rows (§8.6 lists three tables), so account erasure also removes review content and the restore fence's "erased from v3" test (B2 review F1) stays true. `erase_account` deletes the owner's items, revisions, attempts, usage, receipts and guidance as well as links, notices, shadow rows and its erasure candidacy, and returns counts only. The owner hash and the `study_review.erased` log are T7's.
10. `observe_absence(absent, present)` is the ledger side of the two-observation rule (`present` clears a candidate, `absent` records or confirms after 86,400 s). The 10 % suspension and `erasure_suspended` stay with the T7 sweep, which supplies the lookup.
11. A `would_cap` shadow row stores the local day in `would_release_day` (the CHECK only needs `would_release_at`), so per-day counts work. The cap check for shadow rows counts real notice days and `would_release` days only.
12. `operator_counts` returns raw counts for one `[since, until)` window (call once per UTC day for per-day series); `members_at_ceiling` counts members with fewer than one stage's tokens left in the rolling 24 h; "reservations refused" is not persisted anywhere and is omitted; the Practice-origin breakdown, next native outcome and integrity groups belong to T7 (they read Practice). Cell suppression below 5 is the T8 route's job.
13. `list_notices` returns plain data (no `href`, `why`): the router builds those from `scheduled_at`, `due_at` and `window`.

### Open issues for later batches

- T7: call `release_due_notices` each poll, `retire_expired(native_event=…)`, `suppress_ineligible_notices(allowed ∪ unknown)` for `access_lost`, `suppress_notices(…, "expired")` when `ends_at` passes, `suppress_notices(…, "superseded_by_native", review_id, revision)` and `open_native_targets` for the 60 s sweep, `pending_outcomes(10, 8)` for the reconciler (a link with `review_live` false resolves by `read_event` then `refuse_outcome(native_source_unavailable)`), and the erasure sweep over `known_owners`/`observe_absence`/`erase_account`. Log `study_review.erased`, `native_pending_age` and `revocation_observed` there.
- T8: the router must pass `binding` (prospective, computed once), `due_notices`, `command_id` and the new fields; validate the field matrix to 422; add `check` and `practised_at` to the view; route `check` for objective items through `submit_check` and prose through `guided_action`, `rate` through `rate`; treat `replayed` as "write nothing"; build `DueNotice.href` and `why`; hide the held-back question via `held_back`.
- T9: `guided_targets` and `guided_status` now return `submitted` (Continue currently ignores it). Notice state and outcome for the Continue fields come from `guided()`; `list_notices` is scoped to one workspace.
- `study_review.attempt_closed` is still unlogged (T7).
- Contracts (T16) are untouched.

### B3 review round 1

- **M1** fixed. `retire_expired(native_event=None)` now resolves nothing: pending links of an expired review stay pending, so `read_event` always precedes any `pending -> refused` transition (§8.1, AC-51a). Review content still expires; `pending_outcomes` returns the link with `review_live = False` for the reconciler. Deviation 7 above is amended. The AC-15 test passes `native_event=lambda _: None` (Practice holds no event); a new test covers the no-callback path. T7 must still pass `native_event`.
- **m1** fixed. A native event is validated before the retirement transaction (`_valid_native_event`: dict, rating among the four, `native_due_at` finite number or `None`). A malformed event is logged at ERROR and its link stays pending; retirement of review content is not blocked. Parametrised test over five malformed shapes.
- **m2** fixed. `guided_action` applies the legacy `version + 1` fingerprint replay only when `command_id is None`; with a `command_id` a stale version is 409 unless the receipt exists (§8.3, AC-14). Test: second device, new `command_id`, 409 and no receipt; the legacy replay without `command_id` still works.
- **m3** fixed for the binding gap, reverse order recorded. Supersession runs only when the scheduling revision is practice-bound and only affects earlier practice-bound revisions' notices and shadow rows (§7: same entry). A private later revision no longer suppresses a practice notice. Choice for T16: the reverse order (an earlier revision scheduling after a later practice revision already holds an open notice) is not handled; the daily cap bounds releases to one a day, and `request_changes` creates revisions in increasing order, so the reverse case needs a learner acting on a stale earlier revision.
- **m4** fixed. `stop_notice` raises `StudyReviewConflict` unless the notice is open (`pending`, `deferred`, `available`) or already `suppressed/opt_in_off` (the idempotent repeat). Guidance `remind = 0` and `version + 1` change only together with the notice transition. Tests: terminal `acknowledged` and `suppressed/access_lost` conflict and leave guidance untouched.
- **m5** fixed. `release_due_notices` and the shadow selection page by keyset `(due_at, notice_id)` and `(due_at, id, revision)`, `batch * 4` per page, until `batch` releases (or settlements) are made or the due set is exhausted, at most `_RELEASE_PAGES = 8` read transactions per poll for each of the two selections. `_settle_shadow` now returns whether it settled a row. Test: five overdue out-of-window notices with `batch=1` do not crowd out an in-window notice.
- **m6** fixed. `suppress_ineligible_notices` closes waiting shadow rows of every ineligible `(owner, workspace)` in the same transaction. Test added.
- **m7** fixed. A non-late `record_outcome` also requires `objective_rating(correct) == frozen rating` for an objective link, else `StudyReviewConflict`. A `late` link still takes the event's rating. Test added.
- **m8** fixed. Tests: (1) the capped-by-suppressed-day test releases a third notice the same local day and asserts `cap` with no day; (2) one failing `_release_one` is logged and skipped while another notice releases and the failed one releases on the next poll; (3) a caplog test asserts `check_scheduled` and `notice_transition` records carry only the §9.1 fields and no review content; (4) AC-15 runs with an explicit `native_event`.

## Continuation brief reconciliation (2026-11-26)

Spec-only change: the owner's approved [continuation brief](../S1_CONTINUATION_PROMPT_2026-11-26.md) is reconciled into [OWNER_DECISIONS_2026-11-26.md](../OWNER_DECISIONS_2026-11-26.md#continuation-clarifications-2026-11-26-approved-brief), [FIRST_SLICE.md](../FIRST_SLICE.md), [ARCHITECTURE.md](../ARCHITECTURE.md) (§10.5, §12.3, §12.8, §16, new §17.7) and the README. No code or test changed in this step. Where the brief resolves an ambiguity, the brief wins over earlier text in this file.

### What changed in the spec

- **OD-17, account-wide.** 61,440 reserved output tokens per account across all enrolled workspaces per rolling 24 h, in the reservation transaction; held reservations count; the refusal reason (`lost`, `duplicate`, `budget_exhausted`) is decided in that transaction, in that order; only `budget_exhausted` finishes `failed/budget_exhausted` and logs it. Operator metric: accounts at the reserved-token ceiling. FIRST_SLICE §8.2, §9.1, §9.3, §9.6, T4, T7, T16; AC-54 kept (one account, one workspace); **new AC-65**.
- **OD-2, bounded retry.** AC-48 amended: requeue below three attempts per retry cycle, each claim after the poll's access recheck, the source check and a reservation within the ceiling; `failed/provider_unavailable` at exhaustion, learner-retryable within the ceiling; stop or current denial bars new attempts; held usage stays held; no record, log or copy claims the provider stopped or billed. §8.2 gains a status-copy row (new locale key `studyReview.notice.budget_exhausted`, T14).
- **AC-64, foreground write against expiry, reconciliation and refusal.** Design decision recorded in FIRST_SLICE §8.1: a single coordination path per `native_request_id` in `PracticeCheckPort` (per-key `threading.Lock` taken inside the worker thread; the writer proceeds only while the link is `pending`; a refusal reads `read_event` and commits `refuse_outcome` before releasing the key; a 5 s key wait is transient, never a refusal; only the process holding `study-reviews.lock` resolves, and a process without it answers `check`/`rate` with 503 before tx1; the loop calls `retire_expired` without `native_event`, so expired links are settled by the reconciler through the same path). The Practice-store tombstone alternative is recorded as rejected for S1 (it changes the Practice schema; revisit when a second writer process is allowed).
- **AC-67.** Authority recheck (account, workspace, pilot membership, source) immediately before every new native write; an admitted write may finish; after observed revocation, no new learner write and no protected read, while content-free bookkeeping and reconciliation of an already committed event proceed; an archived workspace makes the pilot review, notice and Continue projections unavailable (native Practice archive rules unchanged); responses report the true `pending`/`recorded`/`refused` state or unavailable under replay and stale clients. FIRST_SLICE §6.9, §6.1.3, §7, §8.4.
- **OD-5 purge (T18, AC-66).** `purge-copy` is separate from `fence-restore`; it verifies the deployment identity source (resolved home, non-empty, an admin record, every non-purged owner present; **revised in review round 1 below**: bootstrap admin included, and an operator record is required when the cross-check is vacuous or the file is empty), the stopped copy and its backup generation; purges only `--account`s with authoritative deletion evidence or a verified operator record; uses a new ledger `purge_copy` with a direct connection (no `StudyReviewLedger` open, no migration, no WAL switch, no new copy), preserving the schema; inventories sidecars and paired Practice backups with dispositions; logs counts and dispositions only (`study_review.copy_purged`). A restore that cannot reapply current erasures is blocked. FIRST_SLICE §5.3, §5.7, §9.1, T18; T18's test command now selects `fence or purge` across `tests/cli/test_study_review_cmd.py` (new) and the ledger tests.
- **D-6 and the canary.** FIRST_SLICE §3.2 (X3 now the one-adult consented canary; new X9 pilot opening record; order of qualification), §11.1 flag ownership, new §11.3 (protocol, hard integrity stops, measurement), §9.6 (stop rows for wrong-scope exposure and revived data, the notice-open rule, weekly timeout and held-spend review), E10 and §12.1 (attestation for every member).

### Superseded deviations

- **B2 deviation 5 and B2 review F6 are superseded.** The ceiling is per account, not per `(owner_id, workspace_id)`. Code change follows in batch **B3R**: drop `workspace_id` from `_reserved_tokens` (`study_review_ledger.py`, the `WHERE i.owner_id=? AND i.workspace_id=?` filter) and from `reserved_tokens_24h`; rename `_MEMBER_TOKEN_CEILING` if wanted; replace `test_the_ceiling_is_per_member_workspace_and_owner` with the AC-65 ledger tests (same account across two workspaces shares one allowance; another account is independent; rolling cutoff; held reservations count).
- **B2 deviation 6 is superseded.** `reserve_usage` must report its refusal reason from inside its transaction. Today it returns `False` for a stale or fenced lease, a wrong phase, the ceiling, and a duplicate (`ON CONFLICT (lease_id, stage) DO NOTHING` runs after the ceiling check, so a duplicate at the ceiling reads as the ceiling). B3R reorders the checks (`lost`, `duplicate`, `budget_exhausted`) and returns the reason.
- **B3 deviation 7 and B3 review M1's "T7 must still pass `native_event`" are superseded** for the production loop: T7 calls `retire_expired()` without a callback, and the reconciler settles expired links through the coordination path. The ledger-level AC-15 test may keep passing an explicit callback.
- The old T18 text (purge every owner without a current account record, through `erase_account` on the owner port) is superseded: absence alone is not evidence, and opening a v1/v2 copy through `StudyReviewLedger` would migrate it and write another `.pre-v3-*` copy.

### What the remaining batches now additionally owe

Owing follows the task; the batch names are the current plan (B3R: OD-17 ledger fix; B4: T6 and T7, in progress; B5: T8 and T9; B6: the remaining backend tasks including T18).

| Batch | Task | Additionally owes |
| --- | --- | --- |
| B3R | T4 | AC-65 (ledger part); typed reservation refusal reason; AC-54 ledger tests renamed to one account |
| B4 | T6 | AC-64 (port part: per-key lock, link-pending check, refusal committed under the key, bounded wait, test hooks); AC-67 (port part: authority recheck before every new write, `read_event` before any `access_lost` refusal under the bookkeeping scope) |
| B4 | T7 | AC-48 amended (loop part: bounded requeue with access, source and budget rechecks, stop and denial bar new attempts); AC-64 (reconciler and expiry part; `retire_expired` without callback; no resolver without the store lock); AC-65 (loop part: `budget_exhausted` only for that reason); AC-67 (loop part) |
| B5 | T8 | AC-64 (route part: 503 before tx1 without the store lock; refusal persisted by the port); AC-67 (route part: archived-workspace reads, true states on replay and receipt lookup) |
| B5 | T9 | AC-67 (Continue part: no target for an archived workspace or after observed revocation) |
| B6 | T18 | AC-66; ledger `purge_copy`; `fence-restore` blocked when the current erasure set cannot be established |
| Web | T14 | AC-48 (copy part): `studyReview.notice.budget_exhausted`; no copy claims the provider stopped or billed |
| Contracts | T16 | State account-wide OD-17, the refusal reasons, bounded retry, the coordination path and `purge-copy` in `spec/backend/api-responsibilities.md` |

### Code facts the new requirements touch

- **Where the pending link and key live.** The link is a row of `study_review_check_outcomes` in `study-reviews-v1.sqlite3` (B3: `submit_check`, `rate`, `outcome`, `pending_outcomes`, `record_outcome`, `refuse_outcome`, the last two idempotent on a terminal row); `native_request_id` is a `UNIQUE` column there, with the frozen answer, rating, `self_report` and `origin_json`. The Practice side is `practice_review_events.request_id TEXT PRIMARY KEY` in the workspace's `chat_history.db`; `PracticeStore.review` replays an existing `request_id` inside `BEGIN IMMEDIATE` (`services/practice/storage.py`, `review`). The two stores share no transaction, which is why AC-64 needs the coordination path.
- **What B3 already covers.** Absent and malformed lookups: `retire_expired()` without a callback resolves nothing (M1), and a malformed event leaves the link pending (m1). AC-64 is the different case of a valid empty read while an admitted writer can still commit.
- **In-progress B4 working tree (uncommitted when this was written; facts from the working tree, to be confirmed at B4 review).** `deeptutor/app/study_review_checks.py` `PracticeCheckPort.record_sync` returns `refused/access_lost` on a definite `AccessError` without calling `read_event`, and `_without_event` refuses after an empty `read_event` with no per-key coordination; `deeptutor/app/study_review.py` `_retire_expired` passes `native_event=self._expiry_event` (so the ledger refuses `native_source_unavailable` on an empty read outside any coordination), `_reconcile_one` refuses after `read_event` in the same uncoordinated way, and `_reserve` tells `budget_exhausted` from a fence by reading `reserved_tokens_24h` after a `False`, outside the reservation transaction. Each of these must change for AC-64, AC-65 and AC-67.
- **Bounded retry already in the ledger.** `finish(..., retry=True)` requeues a failed revision only while `attempts < 3` (`_MAX_ATTEMPTS`), else it stays `failed` with the caller's reason; `action('retry')` resets the cycle (F15), still bounded by the ceiling. B2's AC-48 ledger tests cover this; the brief adds the loop-side rechecks and the stop and denial cases.
- **Status copy.** `studyReview.notice.failed` ("AVEN couldn’t finish this review. You can retry it from this revision.") and `studyReview.notice.stop_not_confirmed` already make no provider claim; only the `budget_exhausted` copy is new.
- **Purge.** `fence_restored_copy` (B2) already opens a copy directly (v1 or v2, no migration) and refuses hot journals, non-empty `-wal`, an empty live store and too many absent owners; `purge_copy` should reuse that opening pattern and extend it to v3 cold backups.

### Paired Practice backups (FYI, no decision needed)

- Paired Practice backups of an erased account's workspace get disposition `delete` (S1 has no safe purge for a Practice backup). The brief already authorizes this: "Delete the affected copy or coordinated recovery set when a safe purge cannot be established" (OD-5). The earlier "owner confirmation requested" marker was withdrawn in review round 1 (m5).

Note (no decision needed): the AC-64 mechanism relies on a single writer process (T1a, `study-reviews.lock`); the Practice-store tombstone was rejected for S1 because it changes the Practice schema.

### Spec reconciliation review round 1

Review: [reviews/SPEC-RECONCILE-review.md](reviews/SPEC-RECONCILE-review.md) (one blocker, seven major, six minor). Each finding was checked against the brief and the code. All 14 were accepted and fixed; none were rebutted. This was a spec-only change: FIRST_SLICE.md, ARCHITECTURE.md and this file.

| Finding | Disposition | Where |
| --- | --- | --- |
| B1 writer released the key before tx2, so the oracle raised a false hard stop | **Fixed.** Under the key, after the recheck passes and before `PracticeStore.review`, the writer persists `access_checked_at` on the pending link (new ledger method `note_access_check`, content-free, `pending` only). It runs tx2 in the same thread closure before releasing the key, so a waiting resolver finds the link `recorded`, and cancelling the coroutine cannot skip tx2. `record_outcome` never overwrites a persisted `access_checked_at` with NULL. The §9.1 oracle uses the persisted value whenever it exists; only a `late` link without one (an event not written through the coordination path) falls back to `reviewed_at`. AC-64 and AC-67 now agree: in the paused-writer race the writer records with `late = 0`, and its `access_checked_at` precedes `observed_at`. `late = 1` arises only after a cut at `after_practice`, or a tx2 failure (AC-51 now uses that cut). The DDL CHECK is unchanged (B1 code already ships it); only its comment changed | FIRST_SLICE §2.4, §5.1 comments, §6.9 step 7, §8.1 items 1–3, §9.1, AC-51, AC-64, AC-67, T6 |
| M1 AC-64 step (2) contradicted the key wait | **Fixed.** No refusal path performs a lookup while the writer holds the key; each is observed in `key_waiting`. The forced wait expiry returns transient and leaves the link `pending`. The brief's "valid empty read" happens in ordering (4), with the refuser first; the brief permits "a single coordination path … or an equivalent invariant" | AC-64 |
| M2 AC-64 restart used only in-process crashes | **Fixed.** Process-kill cuts were added at `after_tx1` and at `after_practice`. With the new `contend` option of the crash-cut file, the app dies while a resolver is blocked on the key. They are wired to T15. In-process: `after_practice` and `after_tx2` fire inside the port closure. A contending resolver gives up with `key_wait_seconds = 0`, and the old loop and its resolver threads are joined before the fresh service starts | §10.1 crash points, AC-64, T15 |
| M3 the purge identity check refused a legitimate `{}` and was vacuous for one member | **Fixed.** Verified: `_with_bootstrap_admin` keeps the env admin in memory only, and `save_user` does not promote the first stored account when an env admin exists, so `{}` is legitimate. The identity source is now resolved through the identity module with the bootstrap admin. An operator record is required whenever the cross-check is vacuous or `users.json` holds no record, and an empty file is accepted only together with it. "Authoritative deletion evidence" now also requires a non-vacuous cross-check and a non-empty file | FIRST_SLICE §5.3 steps 1 and 3, AC-66 (a), §10.1 fixture, T18 |
| M4 no restore gate for v3 cold backups | **Fixed.** `fence-restore` takes a v1/v2 pre-upgrade copy (code rollback) or a v3 cold backup (same-code restore; T18 extends `fence_restored_copy` to v3). It reapplies the current erasure set (live store ∪ verified identity source ∪ operator record) before `enabled: true`. It refuses when that set cannot be established, including a cold restore after live-store loss without an operator record, and an inventory entry that still lists an existing `delete` file. Location rule: a pre-upgrade copy sits beside the live store; a cold backup may be stored anywhere but must be listed (path and SHA-256) in the home's `study-review-backups.json`. A purge rewrites that entry atomically. The command takes `study-reviews.lock`. AC-66 (c) now names c1 (purged v2 copy, claim query), c2 (purged v3 backup, operator record, live store removed, one loop step) and c3 (refusals). ARCHITECTURE §12.7 no longer relies on the 24 h erasure sweep after a restore | FIRST_SLICE §5.3, §5.7, AC-66, T17, T18; ARCHITECTURE §12.7 |
| M5 stale "deleted early" in ARCHITECTURE §12.7 | **Fixed**: purge within the erasure window, delete when a safe purge cannot be established, and a restore that cannot reapply erasures is blocked | ARCHITECTURE §12.7 |
| M6 AC-67 (c) forbade the allowed refusal bookkeeping | **Fixed**: "no learner-originated ledger write and no new Practice write". The same wording was applied to AC-8 and to ARCHITECTURE §12.4 (Revocation row) and its §17 AC-8 row | FIRST_SLICE AC-8, AC-67; ARCHITECTURE §12.4, §17 AC-8 |
| M7 the shadow phase did not set the offers mode | **Fixed.** Verified: `_OfferPilot.mode` is `shadow` or `visible`; in `shadow` no suggestion is shown; practice-bound checks start only from an accepted offer (direct admission is chat-sourced and binds `private`). Both flags are now stated per phase. Canary: offers `visible`, notices `shadow`. Shadow week: offers and notices `shadow`, so no check accrues and none counts. Accrual: both `visible`, and only these checks count toward the 30. Follow-up: both `shadow`, with the study-review `ends_at` passed. Canary checks are qualification evidence only | FIRST_SLICE §11.1 (new offers `mode` row), §11.3 steps 2–3, AC-43 |
| m1 wrong busy-timeout rationale | **Fixed**: the wait is a liveness bound only (the Practice connection waits up to 30 s, `storage.py:125`). `key_wait_seconds` is an injectable port constructor parameter (default 5 s) | §8.1 item 4, §10.1 hooks, T6 |
| m2 lock map without a guard | **Fixed**: a map mutex plus a per-entry reference count; the entry is removed only at 0 | §8.1 item 1, T6 |
| m3 inconsistent timeout wording | **Fixed**: `queued/provider_unavailable` below three attempts, `failed/provider_unavailable` (learner-retryable) at the third, in FIRST_SLICE §8.2 and in ARCHITECTURE §7.3 (state diagram), §12.4, §12.6, and the two repair tables | FIRST_SLICE §8.2; ARCHITECTURE |
| m4 "enrolled workspaces" ambiguity | **Fixed**: the sum covers every reservation of the `owner_id` in the store within the window, whatever the workspace and whatever the current enrollment | FIRST_SLICE §8.2 |
| m5 open question on `delete`; ambiguous lock | **Fixed**: the brief is cited as the authority for `delete`, and the question became an FYI above. The lock checked and held is the home's live-store `study-reviews.lock` | FIRST_SLICE §5.3 steps 2 and 5, T18 |
| m6 historical per-pair ceiling lines | **Fixed**: inline superseded markers on the T4-behaviour line, deviation 5 and B2 F6 | this file |

What the remaining batches additionally owe because of this round:

- **B4, T6:** `note_access_check` and the `record_outcome` NULL-preserving rule in the ledger; persist before the write; tx2 inside the closure; refcounted lock map; injectable `key_wait_seconds`.
- **B4, T7:** pass the `_crash` hook into the port, so `after_practice` and `after_tx2` fire under the key.
- **T15:** the `contend` crash-cut option and the AC-64 process-kill cuts.
- **B6, T18:** `fence_restored_copy` for v3 cold backups with `--operator-record`; the inventory location rule and atomic update; the identity source with the bootstrap admin; an operator record whenever the cross-check is vacuous or the file is empty.


### Spec reconciliation review round 2

Review: [reviews/SPEC-RECONCILE-review.md](reviews/SPEC-RECONCILE-review.md) (one major). Checked against the brief, which requires blocking new work after *observed* revocation but says nothing that makes a revocation permanent; ARCHITECTURE §7.3 explicitly allows `blocked --> queued` after access returns. Accepted and fixed; nothing rebutted. Spec-only change: FIRST_SLICE.md, ARCHITECTURE.md (§1.3 glossary row) and this file.

| Finding | Disposition | Where |
| --- | --- | --- |
| N1 `write_after_revocation` was bounded only by the last `revocation_observed`, so a legitimately readmitted member's new checks raised a false hard integrity stop | **Fixed.** New restoration point: the first loop recheck or `service.actor` call that finds a member with an open revoked interval passing all three revocation conditions again (listed in an active profile, OD-22 age check, `current_account`) logs `study_review.access_restored_observed`. `unknown` neither opens nor closes an interval. The service keeps per-member revoked intervals in memory under a mutex shared by the loop and request handlers (at most 16 closed per member). The §9.1 oracle and loop check flag only an `access_checked_at` inside an interval (after `revocation_observed`, not after the next restoration, or still open); the §9.6 stop row says the same. Because `actor` runs before the in-thread recheck, `restored_at` precedes the first post-readmission `access_checked_at`, including when a request arrives before the next poll. The loop compares only links recorded in its own incarnation (intervals are not persisted); cross-restart coverage stays with the test oracle and AC-3P. AC-67 gained case (f): readmission after a poll and before any poll, no `write_after_revocation`, `enabled` stays `true`, and a forced in-interval write is still flagged | FIRST_SLICE §6.9 (restoration point), §8.6, §9.1 event table, §9.6, AC-67 (f), T7 task text; ARCHITECTURE §1.3 |

What the remaining batches additionally owe because of this round:

- **T7 (loop) and `actor`:** the in-memory revoked-interval map, the `access_restored_observed` event, and the interval-bounded `write_after_revocation` check; AC-67 (f) in `test_study_review_native_check.py`.

### Spec reconciliation: N3 closed by the architect (2026-11-26)

The reconciliation review left N3 open after two rounds: revoked intervals opened only when the denied set or the profile digest changed, and `service.actor` could close an interval on a profile read that started before the revocation was observed. Fix applied to FIRST_SLICE.md: §6.9 now opens intervals from per-member state on every poll and lets `actor` close an interval only when its profile read and `current_account` check started after the interval's `observed_at`. §8.6 now matches. AC-67 adds (g), the flap case, and (h), the stale-actor case. B4 (T7) implements both sequences.

## B3R — account-wide OD-17 reserved-token ceiling in the ledger

Scope: T4 rework only (ledger and ledger tests). Supersedes B2 deviation 5, B2 review F6, B2 deviation 6 and the `members_at_ceiling` line of B2 deviation 12 (all marked superseded in "Continuation brief reconciliation").

### Tasks done

- `reserved_tokens` (`_reserved_tokens`) now sums `reserved_output_tokens` of **every reservation of the `owner_id` in the store** with `reserved_at > now - 86400`, whatever its workspace and whatever the account's current enrollment, settled or held. The `workspace_id` filter is gone.
- New `StudyReviewLedger.reserve_usage_result(...) -> Literal["reserved","lost","duplicate","budget_exhausted"]`. The reason is decided inside the one write transaction, in the §8.2 order: `lost` (invalid revision or lease id, stale or fenced lease, wrong phase, wrong draft state), then `duplicate` (a row for this lease and stage exists; checked by a `SELECT` before the ceiling, so a duplicate at the ceiling is a duplicate), then `budget_exhausted` (`sum + max_output_tokens > 61,440`). Bad `stage` or `max_output_tokens` still raises `ValueError`. The insert no longer needs `ON CONFLICT DO NOTHING` to detect a duplicate (the write lock makes the check-then-insert atomic; the table's `(lease_id, stage)` key still backs it).
- `reserve_usage(...) -> bool` is kept unchanged for existing callers (`== "reserved"`).
- `reserved_tokens_24h(owner_id, workspace_id=None)`: account-wide; `workspace_id` is accepted and ignored so the uncommitted B4 call sites (`app/study_review.py`, `test_study_review_execution.py`) keep working.
- `operator_counts(...)["spend"]` is now `{"accounts_at_ceiling": n}` (was `members_at_ceiling`): accounts whose combined reserved output tokens in the rolling day leave less than one stage (3,072) of allowance. Grouped by `owner_id` only. Nothing in committed code or web read the old key.
- `_MEMBER_TOKEN_CEILING` keeps its name (the B4 app module and its test import it); its comment now states the account-wide meaning.

### Files changed

`deeptutor/services/responsibility/study_review_ledger.py`; `tests/responsibility/test_study_review_ledger.py`; this file.

### Acceptance coverage (AC-65 ledger part; AC-54 ledger part; AC-48 ledger part unchanged)

| Case | Test |
| --- | --- |
| Two workspaces of one account share one allowance; refusal is `budget_exhausted` in both | `test_two_workspaces_of_one_account_draw_from_one_allowance` |
| Another account is independent; the same account stays refused in every workspace | `test_another_account_has_its_own_allowance` |
| Rolling cutoff, across workspaces | `test_the_rolling_cutoff_frees_the_account_allowance_in_every_workspace`; `test_account_reserved_tokens_stop_at_the_ceiling_for_24_hours` (AC-54, renamed from the member test) |
| Held (unsettled, `fenced_no_effect`) reservations count; settling evidence does not return allowance | `test_held_and_settled_reservations_both_count_until_they_leave_the_window` |
| Stale lease is `lost`, not a budget refusal, at the ceiling | `test_budget_exhaustion_is_distinguishable_from_a_stale_lease` |
| Duplicate at the ceiling is `duplicate`; wrong phase is `lost` | `test_a_duplicate_at_the_ceiling_is_a_duplicate_not_a_budget_refusal` |
| Malformed or unknown lease, wrong phase with allowance left is `lost`; bad tokens raise | `test_a_stale_or_malformed_lease_is_lost_even_with_allowance_left` |
| Exact boundary (one token over) | `test_one_token_over_the_ceiling_is_refused_in_the_same_transaction` (existing, now account-wide) |
| Boolean contract of `reserve_usage` | `test_reserve_usage_keeps_its_boolean_contract` |
| Legacy two-argument `reserved_tokens_24h` | `test_account_reserved_tokens_ignore_the_workspace_argument_of_the_old_helper` |
| Operator spend counts accounts, not workspace pairs | `test_operator_spend_counts_accounts_not_workspace_pairs` |

`test_the_ceiling_is_per_member_workspace_and_owner` and `test_another_members_spend_never_counts_against_this_member` were replaced (the latter folded into the other-account test). Loop part of AC-65 (the refused attempt finishing `failed/budget_exhausted` in the reserving workspace; attended tutoring uncounted, which holds because the table is only written by `reserve_usage` from the study-review loop) stays with T7.

### Deviations

1. The reason is returned by a **new method**, `reserve_usage_result`, not by changing `reserve_usage`'s return type. Reason: `reserve_usage` has committed callers and tests that use `is False` and truthiness, and uncommitted B4 code calls it as a boolean. Both read the same transaction, so there is no second read.
2. `reserved_tokens_24h` keeps an ignored optional `workspace_id` for B4 compatibility; T7 should drop the argument when it stops using the helper to infer the refusal reason.
3. `_MEMBER_TOKEN_CEILING` was not renamed (B4 imports it).

### Open issues for later batches

- **B4/T7, required:** `deeptutor/app/study_review.py::_reserve` still calls `reserve_usage` and then infers `budget_exhausted` from `reserved_tokens_24h(...) + _STAGE_TOKENS > ceiling` outside the transaction. It must call `reserve_usage_result` and map `"budget_exhausted"` to `failed/budget_exhausted` plus `study_review.budget_exhausted`, and `"lost"` and `"duplicate"` to `blocked/run_fenced` without that event. The app module's own `_MEMBER_TOKEN_CEILING` copy (and its assertion of equality with the ledger's) belongs to B4; it may be dropped then. `test_study_review_execution.py:1286` calls `reserved_tokens_24h("adult", "")`, still valid.
- **B4/T7, AC-65 loop part:** a multi-workspace execution test (two workspaces, one account, refused attempt finishes `failed/budget_exhausted` in the reserving workspace; notices, eligibility and data stay per workspace).
- **T16:** `spec/backend/api-responsibilities.md` must say account-wide, state the refusal order and name `accounts_at_ceiling` in the operator spend group (T8 route exposes `operator_counts`).
- Operator route (T8) and any web/operator copy that echoed `members_at_ceiling` must use `accounts_at_ceiling` (none exist in committed code).
- Account totals scan **all** of `study_review_usage` (plan: `SCAN u`, then `SEARCH a` on the attempts key and `SEARCH i` on the items `(id, owner_id)` key); the `(owner_id, workspace_id, session_id)` items index does not serve this query, and usage rows are deleted only by account erasure (and the T18 copy purge), so the scan grows with history and runs inside the `BEGIN IMMEDIATE` reservation transaction. Negligible at pilot scale; follow-up at the next schema step: an index on `study_review_usage(reserved_at)` or usage-row retention (see B3R review round 1, m1).

### B3R review round 1

- **m1 -> fixed (note corrected; index deferred).** Verified with `EXPLAIN QUERY PLAN` on a fresh v3 store: `SCAN u`, `SEARCH a USING INDEX sqlite_autoindex_study_review_attempts_1 (lease_id=?)`, `SEARCH i USING COVERING INDEX sqlite_autoindex_study_review_items_2 (id=? AND owner_id=?)`. The "Open issues" line that said the `(owner_id, workspace_id, session_id)` index serves the scan was wrong and is rewritten. No schema change in B3R (a new index is a v3 migration step outside this batch); the follow-up (index on `study_review_usage(reserved_at)` or usage retention) is recorded in that line for the next schema step. B2 had the same plan, so this is not a regression.
- **m2 -> fixed.** `test_a_stop_fenced_lease_is_lost_not_a_budget_refusal_at_the_ceiling`: fill the account ceiling, take a live lease in workspace B, `cancel` it (revision moves to `stopping`), assert `reserve_usage_result == "lost"`, `reserve_usage` falsy and the usage table unchanged; a fresh live lease of the same account still reads `budget_exhausted`. No code change (`_active` already requires `status == "working"`).
- **m3 -> fixed.** `test_two_ledger_connections_cannot_both_take_the_last_stage_of_allowance`: two `StudyReviewLedger` instances (separate connections) on one file, 19 stages reserved across two workspaces of one account, then two threads released by a `Barrier` reserve the last stage from different workspaces; exactly one gets `reserved` and the other `budget_exhausted`, and the account total is 61,440 with 20 usage rows. No code change (`BEGIN IMMEDIATE` makes sum-check-insert atomic).
- **m4 -> fixed in the plan; code change belongs to B4/T7.** The reason comes from `reserve_usage_result`, as the B3R deviation 1 already says; FIRST_SLICE.md named `reserve_usage` in the T4 file list row, the §8.2 ceiling row, T7 and T16. Those four places now name `reserve_usage_result` (`reserve_usage` stays the boolean form), T7 now says the loop must not infer the reason from `reserved_tokens_24h` after a `False`, and T16 names `reserve_usage_result`, the refusal order and `accounts_at_ceiling`. The uncommitted B4 working-tree code (`app/study_review.py::_reserve`) is not part of this batch and was not touched; T7's acceptance (AC-65 loop part) must cover a near-ceiling lost lease ending `blocked/run_fenced`, not `failed/budget_exhausted`.

## B4 — Practice check port and study-review service loop, heartbeat, pilot keys, sweeps

Tasks: T6 and T7, rebuilt on the reconciled spec (the earlier B4 working tree predated the continuation brief; its `record_sync`, `_without_event`, `_reconcile_one` and `_retire_expired` conflicted with AC-64, AC-67 and FIRST_SLICE.md §8.1 and were replaced). No router, Continue, CLI or web change (T8, T9, T14, T15, T18 consume this API).

### Files changed

- `deeptutor/app/study_review_checks.py` (new, T6): `PracticeCheckPort`, `CheckItem`, `CheckOp`, `NativeResult`, `NativeUnavailable`.
- `deeptutor/app/study_review.py` (T7): store lock, incarnation, §8.6 poll order, heartbeat, `fenced_no_effect` timeouts, `reserve_usage_result`, reconciler, native and erasure sweeps, `verify_outcome_links`, `operator_summary`, `owner_hash`, `_crash`, revoked-interval map, `revocation_check`, availability reasons.
- `deeptutor/app/learning_offers.py` (T7, OD-22 member check only: `recorded_age_refused`, used by the route actor and the scan).
- `deeptutor/app/container.py`: new `NativeResponsibilityAccess.bookkeeping_account` (see deviation 1).
- `deeptutor/services/responsibility/study_review_ledger.py`: `note_access_check`, `outcome_link`, `record_outcome` keeps a persisted `access_checked_at` (never overwritten by NULL), `outcome_links` also returns `access_checked_at` and `recorded_at`.
- Tests: `tests/responsibility/test_study_review_native_check.py` (new, port and loop), `tests/responsibility/test_study_review_execution.py` (extended), `tests/responsibility/test_study_review_notices.py` (the three ledger methods), `tests/responsibility/test_handoff_access.py` (`bookkeeping_account`), `tests/api/test_learning_offers.py` (OD-22).

### T6 behaviour: one coordination path per native request (AC-64)

- `PracticeCheckPort(access, member_check, *, clock, key_wait_seconds=5.0, crash)`. `record(workspace_id, pin, op, ledger)` makes or replays the one Practice write; `settle(workspace_id, op, ledger, refusal)` resolves a link with no new write (review expired). Both run `resolve_sync` in one `asyncio.to_thread` closure, which takes the per-key lock there (never in the coroutine), so cancelling a request cannot release the key or skip tx2. The key map is `{native_request_id: {lock, refs}}` under one mutex; the entry is removed only when `refs` reaches 0 (`key_count()` for tests).
- Under the key the resolver reads the link from the ledger it is given (`outcome_link`) and acts only while it is `pending`; a terminal link returns its true state (`replayed`). The payload is rebuilt from the row (`CheckOp.from_frozen`), whatever the caller passed.
- Writer: recheck authority (account, workspace, pilot membership, source digest) immediately before a new write; a committed event under the key is a replay (no recheck-time overwrite, no second write); otherwise `note_access_check`, then the `before_practice_commit(key)` hook, then `PracticeStore.review` (version race: re-read and retry twice), `crash("after_practice")`, tx2 `record_outcome` in the same closure, `crash("after_tx2")`. A ledger failure at tx2 is `transient/ledger` and leaves the link pending behind its event; the next resolver records it from the event.
- Refuser (every refusal cause, including review expiry): reads the Practice event first through `bookkeeping_scope`, records the link from it (`late = 1`) if it exists, else commits `refuse_outcome` before releasing the key. An unreadable store or a transient access error never refuses (transient). A key wait longer than `key_wait_seconds` is `transient/key_wait`, never a refusal; `key_waiting(key)` fires in a resolver that found the key held.
- Event validation: `event_view` rejects a malformed event (the link stays pending); a late rating, answer, origin or self-report differing from the frozen payload logs `study_review.native_integrity` (`payload_mismatch`) and records the event's values (closes the B3 open issues "validate read_event results" and "log native_integrity when a late rating differs").

### T7 behaviour

- `retire_expired()` is called without `native_event`; every pending link of an expired review is settled by the reconciler through `port.settle` (B3 deviation 7 and review M1 are superseded as the reconciliation section says). `_expiry_event`, `_settle_late`, the expiry back-off and the app's copy of the ceiling were removed.
- `reconcile_pending_outcomes` returns 0 in a service whose `start` found the store lock busy (`_locked_out`); `holds_store_lock()` is the predicate the router uses for the 503 before tx1.
- `_reserve` calls `reserve_usage_result`: only `budget_exhausted` finishes `failed/budget_exhausted` and logs; `lost` and `duplicate` finish `blocked/run_fenced` without the log. `reserved_tokens_24h(owner)` is read only to fill the log field.
- Bounded retry (AC-48): the ledger requeues `queued/provider_unavailable` below three attempts (`finish(..., retry=True, stop_basis="fenced_no_effect")`); each poll rechecks access before `claim`, the source is re-read before any reservation, and the reservation goes through the ceiling. At three attempts the revision is `failed/provider_unavailable`; the learner's `retry` starts a new cycle.
- Revoked intervals (§6.9): `_observe_members` runs every poll from per-member state (denied, age-refused, or listed once and now absent, with no open interval, opens one and logs `revocation_observed`; a member in `allowed` with an open interval closes it and logs `access_restored_observed`; `unknown` does nothing). `actor` closes an interval only if `started > observed_at`, where `started` is read before the profile read and the account check; otherwise it raises `PilotUnavailable` (deviation 3). One mutex shared by loop and `actor`; at most 16 closed intervals per member. `revocation_check` (in the 60 s sweep) logs `write_after_revocation` once per link whose persisted `access_checked_at` lies in an observed interval and is not older than this incarnation.

### Acceptance cases covered

| AC | Test |
| --- | --- |
| AC-64 port: writer paused at `before_practice_commit`, every refusal path blocked on the key with no lookup, writer records its own link (`late = 0`, `access_checked_at` persisted before the commit) | `test_port_a_refusal_path_waits_on_the_key_while_the_writer_can_still_commit[reconciler, member_removed, entry_changed, expired]` |
| AC-64 key wait expired is transient | `test_port_a_resolver_whose_key_wait_expires_is_transient_and_changes_nothing` |
| AC-64 other ordering (refuser first, valid empty read, writer then writes nothing) | `test_port_the_refuser_that_holds_the_key_first_leaves_no_event_and_no_later_write` |
| AC-64 cancellation, refcounted lock map, foreign link | `test_port_cancelling_the_request_cannot_skip_tx2_or_release_the_key`, `test_port_one_key_never_has_two_locks_and_the_entry_is_removed_at_zero_references`, `test_port_a_pending_link_of_another_account_or_workspace_is_never_resolved` |
| AC-64 in-process cuts | `test_port_a_resolver_that_gives_up_while_the_writer_crashes_changes_nothing`; loop: `test_loop_a_cut_after_tx1_recovers_the_original_request_without_recomputing`, `test_loop_a_cut_after_the_practice_commit_recovers_the_event_and_the_original_receipt[None, member_removed, entry_changed]`, `test_loop_a_cut_after_tx2_leaves_one_recorded_link_and_one_event`, `test_loop_the_crash_hook_reaches_the_port_under_the_key` |
| AC-64 loop: expiry and reconciliation through the key; no resolver without the lock | `test_loop_expiry_passes_no_callback_so_an_expired_link_stays_pending_for_the_resolver`, `test_loop_expiry_while_the_foreground_writer_can_still_commit_waits_for_its_record`, `test_loop_a_service_without_the_store_lock_resolves_no_link`, `test_expiry_calls_retire_expired_without_a_native_event_callback` |
| AC-51, AC-56 | `test_port_an_event_under_the_key_wins_over_a_content_change_and_is_recorded_late`, `test_port_a_member_removed_after_the_write_is_recorded_late_never_refused`, `test_loop_an_expired_review_records_late_from_the_event_never_refuses_it`, `test_loop_a_member_removed_after_the_write_is_recorded_late`, `test_loop_an_edited_entry_after_the_write_is_recorded_late`, `test_port_the_foreground_and_the_reconciler_race_makes_one_event` |
| AC-67 port: recheck before a new write; admitted write may finish; reconciliation of a committed event after revocation; gone owner | `test_port_an_admitted_write_may_finish_after_a_revocation_is_observed`, `test_port_a_new_write_after_observed_revocation_is_neither_checked_nor_written`, `test_port_reconciliation_of_an_already_committed_event_proceeds_after_revocation`, `test_port_a_gone_owner_with_no_readable_store_is_refused_and_a_busy_store_is_not`, `test_port_a_definite_account_denial_refuses_and_a_transient_one_waits`, `test_bookkeeping_scope_carries_no_authority_but_needs_a_real_account_and_workspace` (container adapter) |
| AC-67 loop (a), (b), (f), (g), (h) | `test_loop_a_writer_admitted_before_the_observation_finishes_and_the_oracle_is_silent`, `test_loop_a_denied_account_with_a_committed_event_is_still_reconciled`, `test_loop_readmission_closes_the_interval_once_and_later_checks_are_not_flagged[after_poll, before_poll]`, `test_loop_a_removed_member_listed_again_is_restored_by_the_next_poll`, `test_loop_a_flap_between_two_polls_reopens_the_interval_and_flags_a_forced_write`, `test_loop_a_stale_actor_cannot_close_an_interval_and_the_recheck_refuses_its_write` |
| AC-65 loop | `test_two_workspaces_of_one_account_share_one_allowance_in_the_loop`, `test_a_lost_lease_or_duplicate_reservation_is_a_fence_never_a_budget_refusal[lost, duplicate]`, `test_account_budget_stops_at_the_od17_ceiling_for_24_hours` (AC-54), `test_budget_constants_mirror_the_ledgers_od17_ceiling` |
| AC-48 amended | `test_provider_timeouts_requeue_below_three_attempts_then_fail_retryably`, `test_a_stop_after_a_timeout_bars_the_next_attempt`, `test_a_denial_after_a_timeout_fences_without_a_new_attempt_row`, `test_a_withdrawn_source_after_a_timeout_starts_no_provider_attempt`, `test_an_exhausted_allowance_after_a_timeout_fails_budget_exhausted_without_a_call`; (c) stays covered at ledger level by B2's `test_a_lapsed_stopping_revision_can_be_retried_once_every_attempt_expired` and `test_retry_and_request_changes_leave_an_expired_stop_not_confirmed` |
| AC-8 (loop part), AC-39, AC-24 (loop part), AC-5 (sweep), AC-36, AC-52 (summary) | `test_loop_a_revoked_member_refuses_a_pending_link_access_lost_without_a_write`, `test_loop_a_pending_link_follows_the_pilot_end_the_stop_switch_and_the_reenable`, `test_loop_a_transient_practice_write_leaves_the_link_pending_and_the_next_step_records`, `test_loop_native_review_supersedes_the_notice_after_one_sweep`, `test_verify_reports_a_recorded_link_without_its_event_and_a_refused_link_with_one`, `test_operator_summary_separates_check_events_by_origin_and_reports_next_native_review` |
| AC-11, AC-12, AC-40, AC-41, AC-53, AC-58, AC-60, AC-50 (loop), OD-22 | the earlier in-flight execution tests (`test_heartbeat_renews_the_lease_through_a_200_second_draft_call`, `test_restart_closes_the_old_attempt_and_the_next_claim_stamps_the_new_incarnation`, `test_a_lost_lease_cancels_the_stage_writes_nothing_and_keeps_the_loop_polling`, the cancel and timeout tests, `test_a_second_service_on_one_home_takes_no_lock_runs_no_loop_and_reports_topology`, the erasure tests, `test_a_busy_renewal_is_retried_at_the_next_tick_and_is_not_a_lost_lease`, `test_a_recorded_minor_is_refused_by_the_actor_the_work_and_the_loop`) and `tests/api/test_learning_offers.py::test_a_recorded_minor_is_neither_shown_acted_on_nor_evaluated` |
| T6 ledger methods | `test_note_access_check_persists_the_time_on_a_pending_link_and_changes_nothing_else`, `test_a_recorded_link_keeps_the_persisted_access_check_and_never_overwrites_it_with_null`, `test_outcome_link_reads_state_payload_and_check_time_for_one_exact_key` |

### Deviations and conservative choices

1. **`bookkeeping_account` in the container adapter** (not in T6's file list). A refusal must read the Practice event under its key "under the owner's content-free bookkeeping scope" (§6.9), and `current_account` refuses a disabled account, a learner preset, a learning policy and an archived workspace, which are exactly the AC-8 and AC-67 causes. The new adapter method opens the owner's own workspace read-only and applies no account or archive predicate; a missing account record or a workspace absent from the catalog is a definite `access_denied` (the store is gone with them), and `write=True` is always refused. It is optional on the access port: an adapter without it falls back to `current_account(write=False)`. Nothing returns learner content to a client.
2. **A gone owner refuses.** When the bookkeeping scope itself reports a definite denial (account record or workspace deleted), the refusal is committed without an event lookup. An unreadable Practice store or a transient access error leaves the link pending instead. A deleted account's data is erased with it, so an event cannot outlive the lookup; the erasure sweep removes its rows after two observations.
3. **`actor` refuses a request that could not close the member's open interval** (stale actor), instead of admitting it and leaving only the in-thread recheck to refuse the write. This is stricter than AC-67 (h) requires and follows the brief ("after observed revocation, block new work and protected reads"). `started > observed_at` is strict, so equal timestamps never close an interval.
4. **Replay of a committed event is not a new write.** The writer does not re-persist `access_checked_at` over the value of the original writer. A replay with a persisted value records `late = 0`; a replay where none exists (an event not written through the coordination path) or whose payload differs records `late = 1`.
5. **AC-48 (b), withdrawal.** The source is read in `_work_body` after `claim`, so a withdrawn source ends `blocked/access_changed` after an attempt row was written, with no provider call and no reservation. Reading "no new attempt" as "no new provider attempt". Stop and denial create no attempt row (both asserted).
6. **Test pauses.** Two negative-assertion waits (`asyncio.sleep(0.05)` after `stopping`, and `0.1` in the second-service test) remain from the earlier B4 attempt; every coordination test of AC-64 and AC-67 uses events only.
7. `revocation_check` compares only links whose persisted `access_checked_at` is not older than this incarnation (intervals are in memory). Cross-restart coverage stays with the test oracle and AC-3P (T15).
8. `NativeResult` gained `link` (the ledger's view after tx2) and `reason` values `key_wait`, `ledger`, `no_link`, `malformed_event`; `access_checked_at` on a new write is persisted in the ledger, not returned.

### Open issues for later batches

- **B5 (router):** `check` and `rate` must call `port.record(workspace, pin, CheckOp.from_frozen(frozen, owner_id=, review_id=, revision=), ledger)` (the port commits tx2, so the router writes no `record_outcome`/`refuse_outcome` for a native write), answer 503 before tx1 unless `service.holds_store_lock()`, call `service._crash("after_tx1")` before the port, treat `transient` as the pending projection, and report the link's true state or unavailable for an archived workspace, a replay and a stale client (AC-64 route part, AC-67 route part). `link` on the result is the view to project.
- **T9:** no Continue target for an archived workspace or after observed revocation (`service.revoked_intervals` is available).
- **T15:** the crash cut with `contend` must wire `service.port.key_waiting` and `service.port.key_wait_seconds = 0`; the process-kill cuts at `after_tx1` and `after_practice` are not covered here.
- **T16:** state the coordination path, `bookkeeping_account`, the refusal reasons and the bounded retry in the contracts; `NativeAccess` documents `current_account` only.
- The paired native Practice backup disposition of T18 is unchanged and not part of this batch.
