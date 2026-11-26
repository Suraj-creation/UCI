# B1 review: Practice provenance, read helpers and pure check rules (T1, T2)

Reviewer: independent goldfish review, fresh context. Range reviewed: `1e6881c4..69311f41` (one commit, `69311f4`).

## Verdict

**approve-with-changes.** No blocker or major findings. T1 and T2 match FIRST_SLICE.md §5.4, §6.1.4, §6.5, §6.8 and §13 (T1, T2), and OD-3. Every listed acceptance case has a test that checks the result rather than only running the code. Tests, `check_architecture.py` and `lint-imports` all pass. There are four minor findings, all cheap to fix. None of them blocks the next batch.

## Method

1. Read FIRST_SLICE.md §5.1 notes, §5.4, §6.1.1 (window model), §6.1.4, §6.5, §6.8, §13 T1/T2 (and T5/T6/T7/T8 where they consume B1), AC-6, AC-29, AC-30, AC-44 and AC-52; OWNER_DECISIONS_2026-11-26.md (OD-3, OD-5, OD-20); S1_IMPLEMENTATION_NOTES.md.
2. Read the full diff and the code around it: `PracticeStore.review` replay branch, `read_due_mistakes`, `read_study_review_question`, the `withdrawn` expression, the `practice_review_events` schema and `idx_practice_history`, `SQLiteSessionStore._load_practice_for` (notebook projection), and the practice router's `state` pass-through and `ReviewRequest`.
3. Ran ad-hoc probes on `Window.parse` (zone names `Europe`, `localtime`, `posixrules`, `Factory`, NUL, a lone surrogate, an absolute path, a trailing space) and on a JSON round-trip of `origin_record`.
4. Commands and results:
   - `export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest tests/api/test_practice.py tests/responsibility/test_study_review_checks.py -q -p no:cacheprovider`: **91 passed**.
   - The other Practice consumers, run as a regression check: `tests/services/workspace/test_learning_sources_review.py tests/app/test_learning_offer_signals.py tests/responsibility/test_study_review_learning_source.py`: **24 passed**.
   - `python scripts/check_architecture.py`: **Architecture boundaries: OK**.
   - `timeout 300 lint-imports`: **Contracts: 5 kept, 0 broken**.
   - `git diff --stat`: 5 files, all within the task scope (storage.py, study_review_checks.py, the two test files, the notes file). No `.env`, `data/` or secrets. The working tree is clean.

## Conformance summary

- `review(origin=...)`: stored only when not `None`. The replay compares `origin` in both directions (present vs absent). The HTTP route cannot set it (`ReviewRequest` has no field, and pydantic drops it). AC-29 and AC-30 are covered by tests, including the reverse direction (a native key replayed with an origin).
- Read helpers use `mode=ro` URIs and never create a file. `read_check_item` returns exactly the §6.5 field list. Its `withdrawn` expression copies `read_study_review_question`, and its `version` defaults to 0 as `review()` does. `read_native_reviews_since` implements "origin NULL or a different (review_id, revision)" with a strict `> since`. `read_first_native_review_after` skips origin events. `read_event` returns the parsed outcome.
- `state()["last_review"]` reduces origin to `kind, aid, reference_access, delay_s`. `review_id` and `revision` never reach the learner-facing response.
- T2 uses the standard library only (a test asserts this). `NS`, `native_request_id` and `notice_id` are pinned to the §6.8 derivations. `Window.parse` enforces the §6.1.1 limits. `notice_initial_state` and `notice_release` follow §6.1.4: a capped notice gets no day, `day_taken` is not consulted until the notice is releasable, a DST gap opens at the first existing minute, and the day is the local ISO date. `objective_rating` never returns above `good`. `origin_record` equals the §5.4 object exactly (`aid=none_offered`, `reference_access=retrievable`, `exposure=reviewed_reference`, never independent; OD-3).
- Deviations 1–7 are conservative and recorded in the notes. Each one narrows or tightens behaviour, and none contradicts the design. Finding 1 covers deviation 2, which should be tightened further.

## Findings

### F1 (minor): `exclude_origin` is optional, so an omitted argument counts the check's own event as supersession
- File: `deeptutor/services/practice/storage.py` (`read_native_reviews_since`).
- Problem: §6.5 gives the signature as `*, exclude_origin=(review_id, revision)`, and the caller is meant to supply it. With the default `None`, the SQL clause `:review_id IS NULL` counts every event, including the check's own guided event. A caller that forgets the argument (T6 `native_since`, the T5/T7 supersession sweep) would mark a notice `superseded_by_native`, or set `preceded_by_native`, because of the learner's own check. The behaviour for `None` also has no test.
- Fix: make `exclude_origin: tuple[str, int]` a required keyword argument. If a "count everything" mode is really needed, add a test that covers it.

### F2 (minor): `Window.parse` accepts host-dependent pseudo-zones
- File: `deeptutor/services/responsibility/study_review_checks.py` (`Window.parse`).
- Problem: the probe accepted `localtime`, `posixrules` and `Factory`. `localtime` resolves to the server's own zone file, which can differ between hosts or after a restore. A stored `window_json` could then release at different wall-clock times, or fail to parse later on another host. `Factory` is a placeholder zone. Since T8 is told to keep the same limits, the router would inherit this.
- Fix: reject names outside `zoneinfo.available_timezones()`, or at least deny-list `localtime`, `posixrules` and `Factory`, and add them to the rejection table.

### F3 (minor): the read-only test does not show that the helpers themselves leave an existing database untouched
- File: `tests/api/test_practice.py::test_read_helpers_open_the_notebook_read_only`.
- Problem: the second half of the test opens its own `mode=ro` connection and shows that SQLite refuses a DELETE. That tests SQLite, not the helpers. Only the missing-file case actually exercises the helpers.
- Fix: call each helper against the seeded database with its file and directory made read-only (`chmod`), or assert that the file bytes and mtime are unchanged and that no new `-journal`/`-wal` file appears after the calls.

### F4 (minor): `state()` reads the state row and `last_review` in two separate snapshots
- File: `deeptutor/services/practice/storage.py` (`state`).
- Problem: the two SELECTs run without an enclosing transaction. A concurrent `review()` can commit between them, so `version` and `review_count` can come from before the review and `last_review` from after it. This is harmless for the caption, but the projection is inconsistent.
- Fix: wrap both reads in one `BEGIN` (deferred) on the same connection, or fold `last_review` into the first query as a subquery.

## Notes for later batches (not findings against B1)
- T5 must compute `delay_s = tx1_time - scheduled_at` and clamp or refuse a negative value before calling `origin_record`, which raises on a negative value. Otherwise tx1 fails with a 500.
- T6 must map a `sqlite3.Error` from `read_check_item` (including a missing DB file) to `NativeUnavailable`/transient, and `None` to `native_conflict` after tx1.
- Code must build `Window` from stored data through `Window.parse`. Direct construction does no validation (`Window("Bad/Zone", ...)` raises `ZoneInfoNotFoundError` only later, in `local()`).
- T16 still owes the `spec/backend/api-practice.md` update.
