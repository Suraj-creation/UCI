# BC review: backend carry-overs from the B4 and B5 reviews (T7)

Reviewer: independent fresh-context reviewer ("goldfish").
Range: `0685296f3f0d7b15d7f42654e279d6b5e5570784..98c533adbe7653ab2a2f2d85752b176b810c0f72` on branch `claude/affectionate-maxwell-27vh8y`.
Date: 2026-11-26.

## Verdict

**Approve.** I found no blocker and no major finding. There are three minor findings and two nits, and none of them blocks the batch.

The B4 N1 fix is correct. `pending_outcomes` now pages in a total order, `(created_at, id, revision)`, after a keyed cursor. `_pending_page` advances the cursor past each full page and wraps after a short or empty page. An empty page behind a cursor re-reads from the start in the same call, so no poll is wasted. The docstring's bound, `ceil(queue / limit) + 1` polls, holds. Links age into the queue in `created_at` order, so a newly eligible link always lands after the cursor. A backward clock step could place a link before the cursor, but the next wrap still reaches it. The new test fails without the cursor: in a scratch worktree I restored the fixed oldest-first page and got `assert 4 <= 3`, "the live link starved behind the stuck ones". The three replaced sleeps now wait on real synchronization points. The m4 rebuttal is justified (see "Deviations assessed").

## Method

1. **Reading.** I read:
   - the BC brief;
   - B4-review.md (m4, N1, N2, deviation 6) and B5-review.md;
   - FIRST_SLICE.md §8.2 (the AC-48 retry rule), §8.6 (the poll order, `reconcile_pending_outcomes(limit=8)`), AC-48 and the T7 task text;
   - OD-2 in the continuation brief and in OWNER_DECISIONS_2026-11-26.md;
   - the BC section of S1_IMPLEMENTATION_NOTES.md.
2. **Code.** I read the full diff and the code around it:
   - in `study_review.py`: `poll_once`, `_run`, `reconcile_pending_outcomes`, `_reconcile_one`, `_log_pending_age`, `native_sweep` (the cursor pattern being copied), `_work`, `_heartbeat`, `_work_body`, `_finish`, `_reserve`, `start` and `close`;
   - in `study_review_ledger.py`: `pending_outcomes`, the outcome schema and partial index, `claim`, `_render` and the `retry` action, which resets `attempts`.
3. **Probes.** None was committed, and the product tree was not modified.
   - **Mutation.** A detached worktree in the scratchpad returned `_pending_page` to the fixed oldest-first page. The N1 test failed.
   - **Withdrawal.** A throwaway test reused the AC-48 (b) withdrawal setup. After the poll the revision is `blocked/access_changed` with `attempts = 2`. The attempt close bases are `["fenced_no_effect", "finished"]`, with one provider call and one reservation. This confirms deviation 1 exactly: the claim writes a second attempt row, which closes `finished` with no call and no reservation.
   - **Repeat runs.** The six new or changed tests ran five times in a row and passed every time (about 2 to 3 s per run).

## Commands and results

All backend runs used a fresh `DEEPTUTOR_HOME` and a timeout.

| Command | Result |
|---|---|
| `pytest tests/responsibility/test_study_review_execution.py test_study_review_native_check.py test_study_review_ledger.py test_study_review_notices.py tests/api/test_continue.py` | 376 passed |
| The changed tests (`stuck_links`, `cursor_in_a_total_order`, `cancel_stops_the_heartbeat`, `second_service_on_one_home`, `close_keeps_the_store_lock`, `withdrawn_source_after`), 5 runs | 6 passed on each run |
| The N1 test with the cursor removed (scratch worktree) | fails: `assert 4 <= 3` |
| `python scripts/check_architecture.py` | "Architecture boundaries: OK" |
| `lint-imports` | Contracts: 5 kept, 0 broken |
| `ruff check` on the 5 touched Python files | All checks passed |
| `ruff format --check` on the touched ledger and test files | already formatted |
| `ruff format --check deeptutor/app/study_review.py` | flags only the `_VERIFY_INSTRUCTIONS` and `_LEARNING_VERIFY_INSTRUCTIONS` blocks. These are byte-identical at the base commit, so this is not introduced by BC. |
| `ls tests/api \| grep -i study` | empty. The router tests are the `test_route_*` cases in `test_study_review_native_check.py`, which are included in the 376. |

No web files changed, so I did not run the web gate.

## Obligations

| Obligation | Status | Evidence |
|---|---|---|
| (1) B4 N1: a cursor or rotation, with a deterministic test | **Met** | `_pending_page` and the `pending_outcomes(after=...)` keyed query. `test_loop_reaches_a_live_link_behind_more_stuck_links_than_one_batch` has nine gone-account links plus one live link. The live link records on poll 2, the stuck links stay `pending` with no Practice event, poll 3 wraps to `gone[:8]`, and all the links settle once the accounts are readable. The test uses the synthetic clock and direct calls, with no sleeps. `test_pending_outcomes_pages_after_a_cursor_in_a_total_order` covers gap-free paging, the end of the queue and cursor validation. |
| (2) B4 m4: a source check before the claim, or a rebuttal | **Rebuttal recorded and accepted** | See "Deviations assessed" and m1/m2. |
| (3) Replace the two negative sleeps in `test_study_review_execution.py` | **Met** (plus a third) | Heartbeat: a wrapper sets `beat_ended` only on a normal return, and the test then asserts exactly one `stopping` renewal, which is the last one. That is stronger than the old "no change in 50 ms". Second service: `_worker is None` is asserted structurally, then the test waits for two whole `poll_once` returns of the lock holder. `close`: a `threading.Event` set inside the `port.drain` wrapper proves `close` is in its drain wait before the negative assertion. Only the positive `_until` poll helper still sleeps. |

## Deviations assessed

| # | Deviation | Assessment |
|---|---|---|
| 1 | B4 m4 not changed | **Accepted as a rebuttal.** `claim` picks the candidate inside its own transaction, and the attempt row is the lease. Checking the source first would need either a peek-then-claim-this-one API, or a lease-less `queued`/expired-`working` → `blocked/access_changed` transition that also closes an expired attempt and handles a held reservation. That transition would race `claim`, `renew`, `action` and `retire_expired`, so it is a new ledger authority and not a cheap change. The visible effect is small. I confirmed no provider call and no reservation. `attempts` rises to 2, but `blocked` is only left through the learner's `retry`, which resets `attempts = 0` (ledger `action`), so the extra row never consumes the next cycle's limit. The spec text still disagrees with the code; see m2. |
| 2 | The ledger gained the additive `after` keyword | **Justified.** A rotation needs a keyed query, and a larger fixed page only moves the threshold. The call without `after` keeps its oldest-first order (but see m3). |
| 3 | The order is now `(created_at, id, revision)` | **Justified.** `(id, revision)` is the primary key, so the order is total and only ties change. |
| 4 | The third negative sleep (in `close`) was also replaced | Good, and in scope (AC-64 asks for "no sleeps"). |

## Findings

### m1 (minor): the AC-48 (b) withdrawal test does not pin the behaviour that deviation 1 documents

- **Where:** `test_a_withdrawn_source_after_a_timeout_starts_no_provider_attempt` (`tests/responsibility/test_study_review_execution.py`).
- **What:** the test asserts `blocked/access_changed`, one call and one reservation. It does not assert the attempt rows. The probe shows they are `["fenced_no_effect", "finished"]` with `attempts = 2`. Deviation 1 and the open issue ask the owner or architect to accept exactly this behaviour, and T16 to document it.
- **Effect:** a future change could break it unnoticed. For example, a withdrawal that closes `fenced_no_effect`, or a ledger change that removes the row, would contradict both the recorded decision and the T16 contract.
- **Fix:** add `assert [a["close_basis"] for a in _attempts(ledger, review["id"])] == ["fenced_no_effect", "finished"]` and `saved["attempts"] == 2`. Flip these assertions if the owner chooses the ledger transition.

### m2 (minor): FIRST_SLICE.md still says the claim follows the source check

- **Where:** FIRST_SLICE.md §8.2 ("the next claim happens only after that poll's access recheck allows the member, the source digest is current, and the reservation fits") and AC-48 (b) ("Withdrawal: no new attempt").
- **What:** the code claims first, which writes an attempt row, and then checks the source. The rebuttal is sound, and the notes route the decision to the owner or architect. Until that decision, the source of truth and the code disagree.
- **Fix:** the owner or architect either accepts the wording "no new provider attempt; the claim's attempt row closes `finished`", which is a one-line edit to §8.2 and AC-48 (b), or schedules the lease-less ledger transition. This must be settled before T16 freezes the contract and before T17.

### m3 (minor): the default cursor sentinel silently excludes `created_at < -1.0`

- **Where:** `pending_outcomes`: `after = (-1.0, "", 0) if after is None else tuple(after)`.
- **What:** with no cursor, the query still applies `created_at > -1.0 OR (...)`. Production times are epoch seconds, so nothing changes today. However, the claim that "the default is unchanged" holds only for non-negative clocks, and the ledger's clocks are injectable.
- **Fix:** add the cursor predicate only when `after` is given. Alternatively, use `float("-inf")` as the sentinel. SQLite binds that as `-Inf`, and `REAL > -Inf` is true for every finite value.

### n1 (nit): duplicate assertion

`test_a_second_service_on_one_home_takes_no_lock_runs_no_loop_and_reports_topology` asserts `second._worker is None` twice, a few lines apart. Drop the first one, or the new one.

### n2 (nit): T16 should state the reconciler's rotation

Pages after the first are no longer oldest-first. The T16 contract text for `reconcile_pending_outcomes` and `pending_outcomes(after=...)` should describe the rotation and the bound. The in-memory cursor is per process and is not persisted, so a restart begins again at the oldest link, which is harmless.

## Learning, privacy and scope checks

- **Evidence integrity.** Nothing here changes how a link is recorded or refused. The stuck links get no Practice event, and they settle only through the existing port path.
- **Privacy.** The cursor holds a review id and a timestamp in memory only, and it is never logged. `native_pending_age` still logs only the `native_request_id` and the age. A stuck link now logs ERROR once per rotation instead of every poll.
- **OD-5.** A gone account's links still wait for the erasure sweep (T18). This is recorded as an open issue.
- **OD-17.** Not touched. The withdrawal path reserves nothing.
- **OD-22.** Not touched.
- **Scope.** Two product files and three test files changed, plus the notes. There are no web changes, no secrets, no `.env` or `data/` files, and no formatting churn in untouched code. B4 N2 is untouched and recorded.

**Verdict: approve.** BC can proceed. m1 is a one-line test addition and is best done before T16. m2 needs the owner or architect decision before T16 and T17. m3, n1 and n2 can be folded into T16.
