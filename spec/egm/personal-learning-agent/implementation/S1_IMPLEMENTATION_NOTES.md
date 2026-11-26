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
