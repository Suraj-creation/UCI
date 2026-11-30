# B2 review: ledger schema v3, migration, lease renewal, incarnation, attempt closure, restore fencing (T3, T4)

| Field | Value |
| --- | --- |
| Reviewer | Independent fresh-context reviewer (goldfish) |
| Date | 2026-11-26 |
| Commits | `12eaded6..0975cc17` (one commit, `0975cc1`) |
| Plan | FIRST_SLICE.md §13 T3, T4; §5.1, §5.2, §5.3, §5.7, §8.2, §9.1; AC-12, AC-21, AC-22, AC-48, AC-49, AC-54, AC-59, AC-60; OWNER_DECISIONS_2026-11-26.md (OD-2, OD-5, OD-17, OD-21) |
| Verdict | **approve-with-changes** (1 major, 6 minor; no blockers) |

## Method

1. Read FIRST_SLICE.md §5.1–5.3, §5.7, §8.1–8.8, §9.1, §13 (T3, T4, T5, T7, T18), §14 (Q2, Q9, Q17), the listed acceptance cases, OWNER_DECISIONS_2026-11-26.md, and the B2 section of S1_IMPLEMENTATION_NOTES.md.
2. Read the full diff (`git diff 12eaded6 0975cc17`) and the surrounding ledger code (`_transaction`, `_lookup`, `_active`, `_fence`, `_stop_state`, `claim`, `finish`, `action`, `retire_expired`), plus the consumers (`owner.study_review_ledger`, `app/study_review.py`, `api/routers/study_reviews.py`).
3. Compared the DDL constants with §5.1 statement by statement. They match, including the widened notice CHECK, the per-workspace daily index and the `close_basis` CHECK.
4. Ran the commands below. I also ran probe scripts (scratchpad only, no repository change) for a non-SQLite file, `fence_restored_copy` against an empty live store, `stop_not_confirmed` across a restart, and 300 runs of the concurrent-open test.

| Command | Result |
| --- | --- |
| `export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_guidance.py -q -p no:cacheprovider` | 76 passed |
| same, `tests/responsibility/test_study_review_execution.py tests/responsibility/test_study_review_learning_source.py tests/responsibility/test_study_review_source.py tests/responsibility/test_handoff_listener.py tests/api/test_continue.py tests/api/test_learning_offers.py tests/api/test_session_handoff.py` (other ledger consumers) | 87 passed |
| `python scripts/check_architecture.py` | Architecture boundaries: OK |
| `timeout 300 lint-imports` | Contracts: 5 kept, 0 broken |
| `ruff check` / `ruff format --check` on the changed files | clean / already formatted |
| `git diff --name-only 12eaded6 0975cc17` | 5 files, all in scope; no `.env`, `data/` or key files |
| probe: 300 runs of `test_concurrent_openers_migrate_once_and_neither_fails` | 0 failures |

## What is correct

- **§5.2 migration.** Step 1 is a fast path on a plain connection. Step 2 recognizes v1 and v2 by their exact frozen schemas and anything else raises `StudyReviewConflict`, leaving the bytes unchanged. Step 3 writes the pre-upgrade copy with `O_CREAT|O_EXCL|O_NOFOLLOW` and mode 0600, refuses a symlink, and removes a partial copy. Step 4 opens the migration connection with `foreign_keys=OFF` before `BEGIN IMMEDIATE` (not through `_transaction`) and re-classifies inside the lock. Step 6 runs `foreign_key_check`, then sets `user_version`. The WAL switch runs outside any transaction with 5 tries, then raises `StudyReviewUnavailable("store_busy")`. The v2 guidance rebuild maps `submitted_at` from `updated_at` for `checked` rows, as specified.
- **`renew`.** Updates the attempt and the revision in one transaction. It returns `lost` when 0 rows change, `stopping` for a stopping revision under the caller's lease, and lets busy errors propagate (AC-60, ledger part). Never shortening a lease and allowing only the latest revision to renew are conservative choices.
- **`start_incarnation`.** Closes attempts whose incarnation is NULL or older as `owner_restart`. A working revision that holds the lease is requeued with `owner_restart` and `verifying` when a draft exists, or failed as `attempts_exhausted` at 3 attempts. A stopping revision is confirmed with `fenced_no_effect`. Reservations are left unsettled. Resolving a stopping revision to its `stop_target` instead of always `cancelled` (deviation 3) is the right call: a revoked member's revision must stay `blocked`.
- **`claim`.** Closes earlier open attempts as `lease_expired` in the claiming transaction and stamps `owner_incarnation`. Rewriting the existing stop test (deviation 8) follows from §8.2/F6, and a new test pins the new behaviour.
- **`finish(stop_basis="fenced_no_effect")`.** Closes the attempt, leaves reservations held, and applies the normal retry rule or the stop target (AC-48 ledger part, plus AC-41 ledger part). It refuses to combine with an unconfirmed stop.
- **Member ceiling.** Enforced inside `reserve_usage`'s write transaction. Exactly 61,440 tokens is allowed and one more is refused. The 24 h roll-off is tested at 86,399 s and 86,401 s (AC-54 ledger part).
- **`retry` and `request_changes` from `stop_not_confirmed`.** Allowed only when no attempt of the revision has `expires_at > now`.
- **`fence_restored_copy`.** Refuses symlinks, missing paths, the live file, non-v1/v2 copies and copies with a hot journal or a non-empty `-wal`. One transaction erases, cancels with `rollback_fenced` and scrubs. It is idempotent and returns counts only. The AC-49 test runs the v2 claim query against the fenced copy.
- **Evidence integrity.** No path in this batch writes outcome links or Practice events, and the v3 CHECKs pin `aid = none_offered`, `reference_access = retrievable` and `exposure = reviewed_reference` as §5.1 requires.

## Findings

### F1 (major): `fence_restored_copy` wipes the only pre-upgrade copy when the live store is empty or misdirected

- **Where:** `deeptutor/services/responsibility/study_review_ledger.py`, `fence_restored_copy`. The lines `erase = owners | {owner ... if owner not in live_owners}` and `scrub = [... if ... (id_ not in held or held[id_][1])]`.
- **Problem:** The method treats "erased from v3" as "the owner has no review row in this live store" (deviation 7), and it scrubs every review absent from the live store. Nothing checks that the live store is the real one. `StudyReviewLedger.__init__` silently creates a fresh empty v3 store at any path. T18 will obtain the ledger through the owner port, so a misdirected or empty home (the same failure §8.6 guards against for the live erasure sweep with the `max(2, 10 %)` suspension) erases every owner and every review from the copy, **in place**. The copy is the only rollback artifact: §5.3 step 3 takes a cold copy of the v3 file, not of the pre-v3 copy. Rollback then restores an empty store.
- **Evidence:** Probe: a v2 store with reviews `a` and `b` was upgraded, and `StudyReviewLedger(<other dir>/x.sqlite3).fence_restored_copy(copy)` returned `{'cancelled': 0, 'retired': 0, 'erased_owners': 1, 'erased_reviews': 2}`. The copy was left with 0 items.
- **Fix:** Before writing, refuse with `StudyReviewConflict` when the live store holds no `study_review_items` while the copy does. Also refuse when the owners erased only because they are absent exceed `max(2, 10 %)` of the copy's owners; owners named in `erased_owners` are exempt. Add a test for each refusal. Record in the notes, for T5, that this heuristic relies on `erase_account` deleting the owner's `study_review_items` rows. If T5 scrubs instead of deleting, erased owners would silently survive in the copy, which would break OD-5.

### F2 (minor): stray pre-upgrade copies are not logged, and a losing opener can leave a `.pre-v3-*` copy that is actually v3

- **Where:** `_open_store` / `_pre_upgrade_copy` / `_migrate`.
- **Problem:** `study_review.upgrade` is logged only when this opener committed the migration. §5.2 step 3 places the log at the copy step. Three cases leave a copy with no log entry, and each one holds learner data that OD-5 requires the operator to purge or delete within the erasure window:
  - a concurrent opener whose stamp falls in a different second,
  - a `restart` outcome,
  - a `foreign_key_check` abort.

  In the narrow window where the winner commits between the loser's probe and its backup, the loser's "pre-v3" copy contains the v3 schema. `fence_restored_copy` refuses it, but §5.3 says to use the newest copy, which would now be the wrong file.
- **Evidence:** `test_the_version_is_reread_inside_the_write_lock` asserts `len(copies(path)) == 2` with only one migration logged. The logging branch sits under `if outcome == "migrated"`.
- **Fix:** When `_migrate` returns `"v3"` (another opener migrated), delete the copy this opener just created; the winner holds its own. Otherwise log every copy written, with an outcome field.

### F3 (minor): a non-SQLite file raises a raw `sqlite3.DatabaseError`, not `StudyReviewConflict`

- **Where:** `_open_store` probe / `_classify`.
- **Problem:** §5.2 step 2 says anything except v1, v2 or an empty file raises `StudyReviewConflict` so that availability reports `store_incompatible`. A corrupt or foreign file escapes as `DatabaseError("file is not a database")`. The behaviour predates this batch, but this batch implements §5.2.
- **Evidence:** Probe: `StudyReviewLedger(<file of text bytes>)` raised `DatabaseError file is not a database`.
- **Fix:** In the probe, map a non-busy `sqlite3.DatabaseError` (excluding `OperationalError` busy) to `StudyReviewConflict("Incompatible study review store")`, and extend the AC-22 parametrized test with a garbage file.

### F4 (minor): the new `StudyReviewUnavailable` is unmapped by current callers

- **Where:** `deeptutor/api/routers/study_reviews.py` `_actor` (maps only `ProfileError` and `OwnerError` to 503) and `availability` (catches only `HTTPException`).
- **Problem:** A busy WAL switch on the first open now reaches the router as a 500, and `/availability` errors instead of answering. §8.8 calls `store_busy` transient. The loop's broad `except Exception` covers the loop. The open issues assign the mapping to T7 only, but the router side belongs to T8.
- **Fix:** Add "map `StudyReviewUnavailable` to 503 and to the §6.6 availability reason in `_actor`, `availability` and `continue_targets`" to the T8 open issues in S1_IMPLEMENTATION_NOTES.md.

### F5 (minor): the notes contradict the code on the stale-copy failure

- **Where:** S1_IMPLEMENTATION_NOTES.md, deviation 9, against `_open_store`.
- **Problem:** The notes say a stale copy with the same stamp ends in an "`upgrade_copy_failed`-class" error. The code exhausts `_UPGRADE_ATTEMPTS` after repeated `_CopyExists` and raises `StudyReviewUnavailable("store_busy")`, which availability reports as transient. Under a frozen clock, or a leftover copy in the same second, the cause is a stale file, not contention.
- **Fix:** Raise `StudyReviewUnavailable("upgrade_copy_failed")` when the last iteration failed on `_CopyExists`, or correct the notes.

### F6 (minor): the member ceiling is per `(owner, workspace)`, so an account in N workspaces gets N × 61,440

- **Where:** `_reserved_tokens`; deviation 5.
- **Problem:** OD-17 as approved says "per pilot member", and the pilot file's members are `(account_id, workspace_id)` pairs, so the choice is defensible and matches `_MAX_OPEN`. However, ARCHITECTURE.md OD-17 describes the long-term rule as "per-owner ceilings", and the spend bound is meant to stop retries from spending without limit per learner.
- **Fix:** Record the interpretation explicitly for the owner and in the T16 contract. If the owner meant per account, drop `workspace_id` from the sum; the change is one line.

### F7 (minor): test gaps

- **Where:** `tests/responsibility/test_study_review_ledger.py`.
- **Problem:** No test asserts that `study_review.upgrade` and `study_review.incarnation` are emitted with the §9.1 fields, or that the upgrade log carries no answer or title text. The busy-WAL test (AC-59) checks the final `store_busy` but not that the switch was retried. No test covers `finish(stop_basis="fenced_no_effect")` after the lease has lapsed; the code returns `False` after closing the attempt, which looks right but is unpinned.
- **Fix:** Add `caplog` assertions for both events, count the `journal_mode=WAL` attempts (for example by wrapping `_enable_wal`'s connect), and add the lapsed-lease `stop_basis` case.

## Deviations assessed

| # | Deviation | Assessment |
| --- | --- | --- |
| 1 | `StudyReviewUnavailable(reason)` in `study_review_errors.py` | Justified; see F4 for the caller mapping still needed. |
| 2 | `claim(incarnation=None)` optional | Acceptable for the interim loop; T7 must always pass it. |
| 3 | stopping revision at restart → `stop_target` | Justified and safer than always `cancelled`. |
| 4 | `renew`: `stopping` after lapse, never shortens, latest revision only | Conservative; consistent with §8.2. |
| 5 | Ceiling per `(owner, workspace)` | Defensible; needs owner confirmation (F6). |
| 6 | `reserve_usage` stays `bool`, plus `reserved_tokens_24h` | Acceptable; the two-step read is single-process. |
| 7 | `fence_restored_copy(erased_owners=)`, absence-based erasure | The interface is reasonable, but the heuristic needs a guard (F1) and depends on T5. |
| 8 | Existing stop test rewritten | Required by §8.2/F6; the new behaviour is pinned. |
| 9 | Copy-name collision retries | Better than refusing for AC-59; the notes are inaccurate (F5). |
| 10 | Busy migration lock → `store_busy` | Justified. |
| 11 | `guided_action` sets `submitted_at` on `checked` | Required by the v3 CHECK; `checked` is terminal in `GuidedPractice.apply`, so it is written once. |
| 12 | `attempt_closed` log left to T7 | Acceptable; the ledger lacks `stage` and `failure_class`. |

## Not in scope here (tracked by later tasks)

T5 writes to the v3 outcome, notice and shadow tables and extends `erase_account` and `retire_expired`. T7 owns the heartbeat, the incarnation call, `budget_exhausted` (the interim loop still finishes an over-ceiling reservation as `blocked/run_fenced`) and the availability mapping. T8 owns the AC-49 offer 404. T16 owns the contracts. T18 owns the CLI.

## Verification

| Field | Value |
| --- | --- |
| Reviewer | Same independent reviewer |
| Date | 2026-11-26 |
| Fix commits | `0975cc17..f35ff7c7` (one commit, `f35ff7c`) |
| Verdict | **F1 resolved.** No blockers or majors remain. Three new minor findings (V1 to V3), none blocking. |

### Commands

| Command | Result |
| --- | --- |
| `export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_guidance.py -q -p no:cacheprovider` | 84 passed (76 before, plus 8 new) |
| same, the other ledger consumers (`test_study_review_execution.py`, `test_study_review_learning_source.py`, `test_study_review_source.py`, `test_handoff_listener.py`, `tests/api/test_continue.py`, `test_learning_offers.py`, `test_session_handoff.py`) | 87 passed |
| `python scripts/check_architecture.py` | Architecture boundaries: OK |
| `timeout 300 lint-imports` | Contracts: 5 kept, 0 broken |
| `ruff check` on the two changed Python files | clean |
| `ruff format --check` on the two changed Python files | the ledger is formatted; the test file is not (V3) |
| `git diff --name-only 0975cc17 f35ff7c7` | 4 files: the ledger, its test, the notes and this report. All are in scope, and no `.env`, `data/` or key files. |
| probe (scratchpad only): the original F1 scenario | `StudyReviewLedger(<other dir>/x.sqlite3).fence_restored_copy(copy)` now raises `StudyReviewConflict("The live study review store holds no reviews")`. The copy is byte-identical and keeps both items. |

### F1 (major): resolved

- `fence_restored_copy` reads the copy's items inside `BEGIN IMMEDIATE`. Before any data write, it refuses in two cases. The first is when the copy has items and the live store has none (`items and not held`), and this applies even when `erased_owners` is passed. The second is when the owners who are absent from the live store and not named in `erased_owners` number more than `max(2, len(copy_owners) // 10)`. Either refusal rolls back, and only `PRAGMA secure_delete` was issued before it, which is connection-level. Both new tests assert that the copy is byte-identical. The second test also checks the exemption: two absent owners plus three named owners pass, three owners are erased, and two items remain.
- The `max(2, 10 %)` rule and its "more than" comparison match §8.6. The floor in `// 10` matches `10 %` for the integer owner counts involved.
- The T5 dependency is recorded under "B2 review round 1" in S1_IMPLEMENTATION_NOTES.md: `erase_account` must delete the owner's `study_review_items` rows. `erase_account` does not exist yet, so nothing currently contradicts this. A small wording issue: the notes say "Deviation 7 above now reads with these two guards", but the text of deviation 7 itself was not edited. A reader of deviation 7 alone will not see the guards. This is acceptable because the round-1 entry is explicit.

### Other round-1 fixes, checked for regressions

- F2: correct apart from V1. The losing opener's copy is deleted only when `_migrate` reports `v3`. Because of `O_EXCL`, that file is always the one this call created. The winner's copy holds the pre-v3 state. `restart` and `aborted` copies are logged with `outcome`, and `_log_upgrade` guards `stat()` with `exists()`.
- F3: correct. `OperationalError`, which covers busy and unable-to-open, keeps its existing handling. Any other `DatabaseError` becomes `StudyReviewConflict`. The garbage-file case is in the AC-22 parametrized test.
- F4 and F6 are recorded in the notes, as the findings asked.
- F5: correct. `upgrade_copy_failed` is raised only when the last attempt failed on `_CopyExists`. It was already an existing reason in `_pre_upgrade_copy`, and the new T8 open issue maps it.
- F7: the new tests pin the §9.1 fields of both events, the WAL retry count, and the lapsed-lease `stop_basis` close.

### New findings

#### V1 (minor): the losing opener skips the WAL switch when it deletes its copy

- **Where:** `_open_store`, `if outcome == "v3" and copy is not None: copy.unlink(...); return`.
- **Problem:** This early return skips `self._enable_wal()`. Every other path runs it: the v3 fast path, the no-copy `v3` path and `migrated`. If the winner's WAL switch failed (it raises `store_busy`), the loser returns a working ledger on a store that is still in rollback-journal mode. Only the next open repairs it. §5.2 step 7 requires `wal` on open.
- **Fix:** Unlink the copy and fall through to `self._enable_wal()`. That means `return` only after the switch, and skipping the log for `outcome == "v3"`.

#### V2 (minor): a non-empty but wrong live store can still erase a small copy

- **Where:** `fence_restored_copy`, the absent-owner guard.
- **Problem:** The empty-store guard covers the case F1 named. For a copy with at most 29 owners, though, up to 2 absent owners are still erased. Probe: a misdirected live store that holds one unrelated review (a different owner) erased both reviews of a one-owner copy, `{'erased_owners': 1, 'erased_reviews': 2}`. Early pilots are likely to have one or two members, so in practice the second guard is off for them. This is a residual of the rule the review itself proposed, not a defect in the fix.
- **Fix (optional, cheap):** Also refuse when the copy has items and none of the copy's review ids appear in the live store. Every v3 store descends from its copy, so a real live store shares at least one id unless every copy review was later erased or deleted. If an operator hits that case, they can pass `erased_owners` and purge the copy instead, which OD-5 already prefers.

#### V3 (minor): the test file is not `ruff format`-clean

- **Where:** `tests/responsibility/test_study_review_ledger.py:759`. The `parametrize` list now exceeds the line length.
- **Fix:** Run `ruff format tests/responsibility/test_study_review_ledger.py`. The only change is wrapping that list.
