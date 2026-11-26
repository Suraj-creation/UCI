# B4 review: Practice check port and study-review service loop (T6, T7)

Reviewer: independent fresh-context reviewer ("goldfish").
Range: `d7df5bd3ca04fd32caa959bb34c8376dd655cc31..781ec61690b8a19cddf386969ece6d9967ce56a8`, on branch `claude/affectionate-maxwell-27vh8y`.
Date: 2026-11-26.

## Verdict

**Changes required.** There is one blocker, three major findings and seven minor findings.

The coordination design is sound. The port has a per-key lock with a reference-counted map, taken inside the thread closure. The writer persists `access_checked_at`, writes Practice and runs tx2 under the key. The refuser reads first. Expiry goes through the reconciler. The tests are deterministic and well structured.

Probes show, however, that the port can still settle a link as `refused` while its Practice event is committed. It can also record a check against a question edited after the digest recheck, and it can write inside an observed revoked interval. Each of these breaks a guarantee in §8.1, §6.8 or §6.9 that the continuation brief names as a hard integrity stop.

## Method

1. I read the following:
   - the continuation brief (`S1_CONTINUATION_PROMPT_2026-11-26.md`), which is binding;
   - FIRST_SLICE.md §6.8, §6.9, §7, §8.1–§8.8, §10.1 and §10.3 (AC-5, 8, 11, 12, 24, 39–41, 48 as amended, 50–54, 56, 58, 60, 64, 65 and 67), plus §13 T6 and T7;
   - the B3, B3R and reconciliation sections and the B4 section of `S1_IMPLEMENTATION_NOTES.md`.
2. I read the full diff and the surrounding code: the ledger (`record_outcome`, `pending_outcomes` and `retire_expired`), `container.current_account`, `PracticeStore.review` with its version triggers, and `data_migration.assert_no_pending_recovery`.
3. I ran the task commands and the touched test files, each with a fresh `DEEPTUTOR_HOME` and a timeout:

| Command | Result |
| --- | --- |
| `pytest tests/responsibility/test_study_review_native_check.py -k port` (T6) | 44 passed, 31 deselected |
| `pytest tests/responsibility/test_study_review_execution.py` (T7) | 62 passed |
| `pytest tests/responsibility/test_study_review_native_check.py` (whole file) | 75 passed |
| `pytest tests/responsibility/test_study_review_notices.py tests/responsibility/test_handoff_access.py tests/api/test_learning_offers.py` | 83 passed |
| `pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_guidance.py` | 103 passed |
| `pytest tests/api/test_continue.py tests/responsibility/test_integration.py` | 19 passed |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `lint-imports` | Contracts: 5 kept, 0 broken |
| `ruff check` on the changed Python files | All checks passed |

4. I ran three throwaway probes in a temporary test file under `tests/responsibility/`, using the existing `port_env` and `loop_env` fixtures. I deleted the file afterwards and committed nothing from it. The results are cited in the findings:
   - **P1, gone owner.** The cut comes at `after_practice` (event committed, link pending). Then `current_account` denies and the bookkeeping scope reports `access_denied`, which is what the container does for a missing account record. `record` returned `refused access_lost` with **1 event** under the key.
   - **P2, question edit after the digest recheck.** A `before_practice_commit` hook edits `notebook_entries.question`. `record` returned `recorded` with `attempts = 1` and **1 event**.
   - **P3, write inside an open interval.** Poll P1 observes a denial and opens an interval. Access then returns, with no poll and no actor call in between, and the reconciler runs. The link was `recorded` with `access_checked_at` 11 s after `observed_at` while the interval was still open, and `revocation_check` flagged **1**.
5. No `.env`, `data/`, key or secret file is in the commit. Layering holds.

## Findings

### F1 — blocker: a "gone owner" refusal skips `read_event` and can leave a refused link alongside a committed event

- **Where:**
  - `deeptutor/app/study_review_checks.py` `_refuse`, lines 718–723: a definite `AccessError` from the bookkeeping scope sets `event = None` and commits `refuse_outcome`.
  - `deeptutor/app/container.py` `bookkeeping_account`: a missing account record raises `access_denied`.
- **Spec:** §8.1 item 3 requires every refusal to call `read_event` under the key and allows no exception. The brief's invariant is "Never a refused link alongside a committed event", and §11.3 lists such a link as a hard integrity stop. §7 handles account deletion through the erasure sweep, which acts only after two absences 24 h apart. §8.6 explicitly guards against a valid but wrong `users.json` (`{}`), but this path has no such guard.
- **Failure:**
  1. The writer dies at `after_practice`, or tx2 fails, so the event is committed and the link is still pending.
  2. The account record then disappears: a real deletion, a misdirected or emptied `users.json`, or `{}` with a bootstrap admin.
  3. The next resolver refuses `access_lost` without looking for the event, because `current_account` and the bookkeeping scope both deny.
  4. Probe P1 shows the result: a `refused` link and one Practice event. The Practice store lives under the workspace directory and does not vanish with the `users.json` record.
- **Deviation 2 is not conservative.** "The store is gone with them" is asserted, not established. `test_port_a_gone_owner_with_no_readable_store_is_refused_and_a_busy_store_is_not` and the handoff test codify the unsafe behaviour.
- **Fix:**
  - Treat a definite denial from the bookkeeping scope as **transient**: leave the link pending. The erasure sweep removes the owner's rows after two observations.
  - Alternatively, refuse only when absence is positively established, for example when the workspace's `chat_history.db` path provably no longer exists. A missing identity record alone is not enough.
  - Update both tests, and add the P1 case with an event present as a regression test.

### F2 — major: a question edited after the digest recheck is written to Practice instead of refused `native_conflict`

- **Where:** `study_review_checks.py`:
  - `_write_in_scope`, lines 561–585: the digest is re-resolved, then `read_event`, `note_access_check` and the hook run.
  - `_practice_review`, lines 592–609: **only then** is the version read from `read_check_item`. On `ReviewConflict` it retries without rechecking the digest.
- **Cause:** Practice bumps `practice_review_state.version` on every edit of `question`, `options_json` or `correct_answer` (trigger `practice_invalidate_question`, `storage.py:88-93`). That version is Practice's own guard against writing against changed content. Because the port reads the version *after* the digest check, an edit in that window is absorbed silently. The window includes a ledger write that may wait on a busy timeout.
- **Version races:** a version race with an edit is treated as a race with a native review, and the write is retried with the new version and no digest recheck.
- **Spec:**
  - §6.8: the source digest is rechecked "before every Practice write".
  - §8.5: an edit leads to a pending link `refused/native_conflict`.
  - AC-4, second case: an edit after tx1 and before the write gives `refused/native_conflict` with no event.
- **Failure:** probe P2 edits the question text at `before_practice_commit`. The result is `recorded`, attempt 1, and a Practice event labelled as a check of a question the learner never saw. An edit to the options or key that keeps the answer correct behaves the same way.
- **Fix:**
  - Read the entry's version in the same snapshot as, or before, the digest recheck, and pass that version to `PracticeStore.review`, so Practice's version check rejects any later edit.
  - On a `ReviewConflict` with no event under the key, re-resolve the digest before each retry, and refuse `native_conflict` on a mismatch.
  - Add P2 as a test, plus a version-race variant where the conflicting change is an edit rather than a native review.

### F3 — major: the in-thread recheck ignores an open revoked interval, so the reconciler can write inside it

- **Where:** `deeptutor/app/study_review.py` `_member_state`. This is the port's `member_check`, and it reads only the profile and the age. The reconciler path is `_reconcile_one`, then `port.record`.
- **Spec:** §6.9 says no new Practice write is *initiated* after the observation, and that only the next loop recheck or a `service.actor` call can restore access. The brief and §11.3 list "write initiated after observed revocation" as a hard integrity stop.
- **Failure:** the restoration point is closed only by `_observe_members` or `actor`, but the port's recheck reads current state. If access returns between a poll's `_recheck`/`_observe_members` step and its `reconcile` step, or between two polls whenever `reconcile_pending_outcomes` is called directly, the write starts while the interval is still open. Probe P3 shows exactly this: the link is recorded, its `access_checked_at` lies inside the open interval, and `revocation_check` logs `write_after_revocation`. In the poll the window is narrow, but the guarantee is unconditional and the result is an operator hard stop.
- **Fix:** when the pair has an open revoked interval, `_member_state`, or the reconciler before calling the port, returns `None` (transient: wait for the restoration to be observed). Add P3 as a test.

### F4 — major: the bookkeeping scope skips the pending-data-migration guard, so an empty read during recovery can back a refusal

- **Where:** `container.py` `bookkeeping_account`. `current_account` calls `assert_no_pending_recovery(reject_unreadable=True)` inside the workspace context at line 227. `bookkeeping_account` does not.
- **Failure:**
  1. A workspace data migration is in progress (`copying` or `transferring`) or needs recovery.
  2. The refuser, for example on access loss or expiry, reads `chat_history.db` at a location that does not yet hold, or no longer holds, the event.
  3. It gets a valid-looking empty read and commits a terminal refusal.
  4. After recovery the event is present, leaving a refused link with a committed event.
- **Spec:** "an unreadable store is never evidence that no event exists" (§8.1, and the port's own `read_event` docstring). A store under recovery is not an authoritative read.
- **Fix:** call `assert_no_pending_recovery(reject_unreadable=True)` in `bookkeeping_account`. Its `WorkspaceError` then maps to `workspace_unavailable`, which is transient. Add a test with a pending journal.

### m1 — minor: `close()` releases `study-reviews.lock` without waiting for resolver threads

- **Where:** `study_review.py` `close` and `_release_lock`.
- **Problem:** an `asyncio.to_thread` resolver outlives its cancelled coroutine (by design), so it can still be committing Practice or tx2 after the store lock is released. §8.1 item 5 relies on process death releasing the store lock and the key locks *together*. A fresh service in the same process, as the restart tests and harness build, or another process, can then resolve the same key with a different key map.
- **Fix:** track in-flight resolver futures in the port, and wait for them (bounded) in `close` before releasing the lock.

### m2 — minor: the resolver gate is `_locked_out`, not `holds_store_lock()`

- **Where:** `reconcile_pending_outcomes`.
- **Problem:** a service that never ran `start()`, for example with auth disabled, still resolves links. `test_loop_a_service_without_the_store_lock_resolves_no_link` even asserts that the *unstarted* service, which reports `holds_store_lock() is False`, reconciles one link. This conflicts with §8.1 item 5.
- **Fix:** gate on `holds_store_lock()`, and have the tests take the lock.

### m3 — minor: `_suppress_for_profile` uses the wall clock

- **Where:** `_suppress_for_profile` compares `datetime.now(timezone.utc)` with `ends_at` instead of the injected clock.
- **Effect:** pilot-end suppression (`expired`) cannot be driven by the synthetic clock (§10.1), unlike the rest of the loop.

### m4 — minor: AC-48 (b) withdrawal claims before the source check (deviation 5)

- **Spec:** §8.2 says the next claim happens only after the source digest is current, and AC-48 (b) expects "no new attempt".
- **Code:** `claim` writes the attempt row, and its counter, before `_work_body` reads the source.
- **Assessment:** the impact is low, because the revision ends `blocked` with no reservation or provider call. The reading "no new provider attempt" still needs owner or architect acceptance, or a pre-claim source check.

### m5 — minor: `_terminal` reads the link view outside any exception guard

- **Where:** `_terminal` calls `ledger.outcome(...)` with no `try`.
- **Effect:** a busy ledger raises out of `record()` instead of returning `transient/ledger`. The reconciler catches it per link, but the B5 foreground caller would see a raw exception.

### m6 — minor: gaps in AC-64 (5) coverage

- The in-process `after_tx1` cut runs only without a refusal cause. AC-64 asks for each cut "with and without a refusal cause". Equivalent single-step tests exist (the revoked-member and edited-entry pending-link tests).
- The `after_practice` contention test, `test_port_a_resolver_that_gives_up_while_the_writer_crashes_changes_nothing`, does not restart afterwards.
- The restart tests reuse the same `StudyReviewLedger` object rather than "a fresh service and ledger on the same files".

### m7 — minor: smaller issues

- `_write_in_scope` calls `asyncio.run(resolve_learning_review_source(...))` inside the worker thread. That creates an event loop and a thread pool per write only to run the synchronous `_resolve`. Calling the synchronous resolver directly is simpler.
- `study_review.py` reformats `_VERIFY_INSTRUCTIONS` and `_LEARNING_VERIFY_INSTRUCTIONS`, which is formatting churn in untouched code.

## Deviations assessed

| # | Deviation | Assessment |
| --- | --- | --- |
| 1 | `bookkeeping_account` in the container | Justified as a mechanism, but see F1 and F4 |
| 2 | A gone owner refuses without a lookup | **Rejected** (F1) |
| 3 | A stale actor raises `PilotUnavailable` | Conservative; accepted |
| 4 | Replay with a persisted check time records `late = 0` | Consistent with AC-64; accepted |
| 5 | Withdrawal after the claim | See m4 |
| 6 | Two negative-assertion sleeps, not in AC-64/67 tests | Acceptable |
| 7 | `revocation_check` limited to this incarnation | Per spec; accepted |
| 8 | `NativeResult` extensions | Fine; T16 must document them |

## What is correct and well covered

- Per-key coordination, cancellation safety and the reference-counted lock map.
- Both orderings of AC-64, with no lookup while the writer holds the key, and the transient result when the key wait expires.
- The `after_tx1`, `after_practice` and `after_tx2` restart oracles: the frozen payload is byte-identical, the schedule changes once, and the receipt is kept.
- `retire_expired()` is called without a callback, and expiry settles through the key.
- `reserve_usage_result` mapping: only `budget_exhausted` fails with the log, while `lost` and `duplicate` end `run_fenced`. The account-wide loop test runs across two workspaces.
- Bounded requeue: three `fenced_no_effect` attempts with usage held, then `failed/provider_unavailable`, then a learner retry that still counts toward the ceiling. Stop and denial block the next attempt.
- Revoked intervals opened per member on every poll, the flap and stale-actor cases, the `access_restored_observed` event, and the incarnation-bounded oracle.
- Event validation and the `native_integrity` log, which close the B3 open issues.
- OD-22 checks in the actor, the work, the loop and the offer scan.
- Store lock and availability reasons. Logs carry identifiers, counts and keyed pseudonyms only.
