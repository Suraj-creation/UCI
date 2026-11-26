# B3 review: ledger guidance, outcome links and due notices (T5)

| Field | Value |
| --- | --- |
| Range | `f35ff7c74728b51555605dacaae0aa601195e5a4..c446ad7` (one commit, `c446ad7`) |
| Files | `study_review_guidance.py`, `study_review_ledger.py`, `test_study_review_guidance.py`, `test_study_review_notices.py` (new), `S1_IMPLEMENTATION_NOTES.md` |
| Reviewer | Independent goldfish reviewer (fresh context, no product edits) |
| Verdict | **approve-with-changes**: no blocker. One major finding (an unsafe default in `retire_expired`) should be fixed before T7 wires the loop. The minor findings can be fixed in this batch or carried into T7/T8. |

## Method

1. Read FIRST_SLICE.md §5.1, §5.7, §6.1–§6.4, §6.8, §6.9, §7, §8.1–§8.7, §9.1–§9.6, §10.3 (every AC that T5 lists), §13 T5 and its neighbours T6–T9 and T18. Also read OWNER_DECISIONS_2026-11-26.md (OD-5, OD-6, OD-17, OD-22) and the B1–B3 sections of S1_IMPLEMENTATION_NOTES.md.
2. Read the full diff and the surrounding ledger code: `_transaction`, `_repeat`, `_receipt`, `_GUIDANCE_SCOPE`, `retire_expired`, `fence_restored_copy`, and the call sites in `app/study_review.py` and `api/routers/study_reviews.py`.
3. Ran a scratch probe file outside the repo (scratchpad, not committed) against a real ledger. It covered: a second device sending the same answer under a new `command_id`; a malformed `native_event`; a private later revision superseding the notice of an earlier practice revision; `stop_notice` after a submitted check; re-enabling a reminder over a shadow row.

Commands and results (each run with a fresh `DEEPTUTOR_HOME=$(mktemp -d)`):

| Command | Result |
| --- | --- |
| `timeout 300 python -m pytest tests/responsibility/test_study_review_guidance.py tests/responsibility/test_study_review_notices.py -q -p no:cacheprovider` (T5 test command) | 58 passed |
| `timeout 600 python -m pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_checks.py -q -p no:cacheprovider` | 129 passed |
| `timeout 600 python -m pytest tests/responsibility/test_study_review_execution.py tests/api/test_continue.py tests/responsibility/test_study_review_source.py tests/responsibility/test_study_review_learning_source.py tests/api/test_learning_offers.py -q -p no:cacheprovider` | 58 passed |
| `timeout 600 python -m pytest tests/api/test_session_handoff.py tests/responsibility/test_handoff_listener.py -q -p no:cacheprovider` | 29 passed |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | Contracts: 5 kept, 0 broken |
| `ruff check` / `ruff format --check` on the 4 touched code and test files | All checks passed; already formatted |
| Probe file (scratchpad) | 5 probes ran; observations are in the findings below |

Scope hygiene: the commit touches only the T5 files and the notes file. No `.env`, `data/` or key files are included. The pre-existing unstaged change to `B2-review.md` is not in the commit.

## What conforms

- Guidance module: `GuidanceAction` and `GuidancePhase` are extended. `for_binding` uses `questions[:3]` and no generated check for practice, and keeps today's rule for private. `GuidedPractice` has the new fields. `apply` covers `check` (private to `checked`, practice prose to `submitted`), `advance` with window and reminder, `self_assess` (once, private, `checked`) and `remind`. The projection adds the §6.1.2 fields. For a practice binding the ledger never returns a generated check question or reference.
- The binding is fixed when the row is created, and the prospective binding is used for `GET` before the row exists (tested).
- Receipts: `guided:<action>` uses the §6.1.1 fingerprint, replays to the current projection, and returns 409 when a `command_id` is reused with a different payload. tx2 sets `last_command = native:<state>` and bumps `version`.
- tx1 freezes the answer, rating, `self_report` and the full origin (`origin_record` called once, `delay_s = tx1 − scheduled_at`). The reconciler payload is rebuilt only from the link row. The `native_request_id` follows §6.8. `retain_until = created_at + 180 d` (OD-5). `record_outcome` and `refuse_outcome` are idempotent on a terminal link and scrub `pending_answer`.
- Notices:
  - The initial state comes from `notice_initial_state`.
  - Release runs one transaction per notice. The cap is per `(owner, workspace, day)`; a capped notice is written with no day; a suppressed released notice keeps its day.
  - Re-enable is allowed only from `suppressed/opt_in_off` with `available_day IS NULL`.
  - Shadow rows use the same release function and never surface in learner reads.
  - `notice_transition` and `check_scheduled` are logged after commit with identifiers only.
- Retention: `retire_expired` deletes notices and shadow rows along with the guidance, and deletes terminal links past `retain_until` in batches of 16.
- Erasure: `erase_account` also deletes the owner's items, so the B2 restore-fence rule ("absent from the live store means erased") stays true under OD-5. FK check is clean after erasure (tested). `observe_absence` implements the two-observation, 24 h rule.
- Deviations 1–13 are disclosed and mostly conservative. Validating the field matrix to 422 is correctly left to T8. Finding M1 below covers the one deviation that is not conservative.

## Findings

### M1 (major): `retire_expired()` with no callback refuses pending links without first reading Practice

- **Where:** `deeptutor/services/responsibility/study_review_ledger.py`, `retire_expired(self, *, native_event=None)`, around line 2728.
- **What:** When `native_event` is `None`, every pending link of an expired review becomes `refused/native_source_unavailable`, and Practice is never asked whether it already holds an event under the link's key.
- **Why it matters:**
  - §8.1 says, in bold, that `read_event` comes before any `pending → refused` transition.
  - §5.7 and §8.4 say an expiring pending link is recorded `late` when Practice holds the event.
  - §9.6 treats a refused link whose event exists as an integrity defect that stops the slice (`enabled: false`).
  - The unsafe outcome is the default, and the only production caller today (`deeptutor/app/study_review.py:361`) calls `ledger.retire_expired()` with no callback. Today no code path creates links, so nothing is affected yet. Once T8 starts creating links, any ordering where T8 lands before T7, or where T7 forgets the keyword, refuses links with events (AC-51a). Example: a crash after the Practice write, then expiry, then one poll: the link is refused while the event exists.
- **Evidence:** `test_expiry_deletes_review_state_resolves_pending_links_and_keeps_recorded_ones` calls `ledger.retire_expired()` with no callback and asserts `refused/native_source_unavailable`.
- **Fix:** make the default fail-safe.
  - With `native_event=None`, leave pending links of expired reviews pending. The reconciler already receives them with `review_live = False` and resolves them through `read_event` then `refuse_outcome`. Alternatively, make `native_event` a required keyword.
  - Update the AC-15 test to pass `native_event=lambda _: None`, which is the "Practice holds no event" case.
  - Adjust deviation 7 in the notes.

### m1 (minor): one malformed `native_event` result aborts the whole retirement

- **Where:** `retire_expired`, the late branch.
- **What:** `event["rating"]` is written unvalidated. If it is missing, `KeyError` is raised; if it is outside the four ratings, the CHECK constraint raises `IntegrityError`. Either one rolls back the whole retirement transaction, and the same thing happens on every poll.
- **Why it matters:** until the bad link is fixed, no review content expires. That breaks the §5.7 limit of "review expiry, at most 30 days".
- **Evidence:** the probe returned `{"rating": "bogus", "correct": True}`. Result: `IntegrityError CHECK constraint failed: rating IN (...)`, and both items kept `retired_at = None`.
- **Fix:** validate the event shape before writing. Require `rating` in the four values, and `native_due_at` to be a number or `None`. On any failure, log it and leave that link pending, as the code already does for an ungraded objective event.

### m2 (minor): the legacy `version + 1` replay also applies when a `command_id` is present

- **Where:** `guided_action`, the branch `if version != state.version: if version + 1 == state.version and fingerprint == state.last_command: return ...`.
- **What happens:** device A submits a private (or prose) check under command `c1`. Device B, at the same version, submits the same answer under a new command `c2`. B gets 200 with the current projection and no receipt is written for `c2`.
- **Why it matters:**
  - §8.3 says "Two devices submit at once: … the second gets 409" (AC-14), and that the no-`command_id` replay is the only version-based replay.
  - B's later `GET /commands/c2` returns `receipt_missing`, so the client offers "Not saved yet. Submit again?" for a check that is in fact saved.
- **Evidence:** the probe printed `B result phase checked`, then `receipt for B: None`.
- **Scope:** objective checks are not affected, because `submit_check` has no legacy replay.
- **Fix:** apply the legacy replay only when `command_id is None`. With a `command_id`, a stale version is a 409 unless the receipt exists.

### m3 (minor): supersession ignores the binding and applies in one direction only

- **Where:** `_supersede_earlier_revisions` is called on every scheduling, whatever the binding.
- **What happens:** suppose revision 1 is practice-bound with a reminder (its check is the native entry). Then `native_check` is turned off, so revision 2 is private (AC-17), and revision 2 schedules a check of a generated question. Revision 1's notice becomes `suppressed/superseded_by_revision`, even though revision 2 does not check the same entry. The learner is left with no notice for revision 1's native check.
- **Spec:** §7 limits this rule to "a later revision … schedules a check **of the same entry**". The rationale ("each revision's check counts the other's guided-check event") applies only to practice bindings.
- **Second gap:** an earlier revision that schedules after a later one does not suppress the later one's notice. One entry can then hold two open notices. The daily cap still limits releases to one a day.
- **Evidence:** probe output: `rev1 notice suppressed superseded_by_revision` after a private revision 2 scheduled without a reminder.
- **Fix:** supersede only when both the scheduling revision and the earlier revision are `practice`-bound. Then either cover the reverse order the same way, or record the choice in the notes for T16.

### m4 (minor): `stop_notice` on a terminal notice still changes guidance and returns 200

- **Where:** `stop_notice`.
- **What happens:** for an `acknowledged` notice (for example, after the check was submitted) or one suppressed for a reason other than `opt_in_off`, the call still sets `remind = 0`, bumps the guidance version of a `submitted`/`checked` row, and returns 200 with the notice unchanged.
- **Why it matters:**
  - §6.2 defines `stop` only for non-terminal notices and the `opt_in_off` repeat; acknowledge treats other states as 409.
  - The version bump can turn the learner's pending `rate` on the guided page into a 409.
- **Evidence:** probe: after a prose `check`, the notice was `acknowledged`; `stop_notice` returned `acknowledged`; guidance went from version 3 to 4 and `remind` from `True` to `False` while still `submitted`.
- **Fix:** raise `StudyReviewConflict` unless the notice is open (`pending`, `deferred`, `available`) or already `suppressed/opt_in_off`. Change guidance only together with the notice transition.

### m5 (minor): release candidates can be crowded out

- **Where:** `release_due_notices`.
- **What:** each poll takes the oldest `batch * 4` (64) `pending`/`deferred` notices by `due_at`, with no window filter.
- **What can happen:** with more than 64 overdue notices outside their windows (members in a night-time zone), notices that are inside their windows in other zones are never considered until the first group's morning. That conflicts with §8.7's "release on the first in-window poll". The shadow selection has the same shape.
- **Fix:** page through the candidates (keyset on `(due_at, notice_id)`) until `batch` releases are made or the due set is exhausted, with a bound on the number of transactions per poll.

### m6 (minor): `suppress_ineligible_notices` leaves shadow rows open

- **Where:** `suppress_ineligible_notices`.
- **What:** `suppress_notices` closes the member's waiting shadow rows, but `suppress_ineligible_notices` does not.
- **Why it matters:** shadow rows of members who lost access keep turning into `would_release`/`would_cap`. That inflates the §9.3 shadow counts used for the OD-6 decision. §9.4 also says shadow rows evaluate "the same" rules as real notices.
- **Fix:** close the waiting shadow rows of the same ineligible members in the same transaction.

### m7 (minor): non-late `record_outcome` does not cross-check the grade

- **Where:** `record_outcome`.
- **What:** a non-late call checks `rating == frozen rating`, but not that `correct` agrees with it for an objective link. A link can therefore be recorded with `rating = good` and `correct = 0`, which corrupts the operator's "correct for objective" and confidence × correct counts.
- **Fix:** for a non-late objective link, require `objective_rating(correct) == row["rating"]`, or raise `StudyReviewConflict`.

### m8 (minor): test gaps

1. `test_a_stopped_released_notice_keeps_its_day_so_the_cap_still_holds` checks that the suppressed notice keeps `available_day`. It never releases a second notice on the same local day to show it is capped; the test moves to the next day instead.
2. There is no test that one failing notice in `release_due_notices` is logged and skipped while the others still release (§8.6, a T5 requirement).
3. There is no test asserting that the `study_review.notice_transition` and `study_review.check_scheduled` log records carry only the §9.1 fields (identifiers and states, no answer or window-free content).
4. AC-15 is only exercised through the unsafe no-callback path (see M1).

## Deviations assessment

| # | Assessment |
| --- | --- |
| 1 (`rate` only through `rate()`; a practice `check` in `guided_action` is the prose path) | Acceptable. The ledger cannot tell objective from prose. A misrouted objective item would still be labelled `self_report = 1`, so it cannot pass as graded evidence. T8 must route correctly. |
| 2 (prose confidence fingerprinted, not stored) | Acceptable. Calibration counts are objective only (§9.3). |
| 3, 4 (field matrix raises `ValueError`; `due_notices` keyword defaults to shadow) | Conservative. T8 must map field-matrix errors to 422. |
| 5 (supersede without `entry_id`) | Acceptable for practice-practice. See m3 for the binding gap. |
| 6 (`pending_outcomes` age semantics, `review_live`) | Fine. |
| 7 (`retire_expired` without a callback refuses) | **Not conservative**; see M1. The callback mechanism itself is sound: it runs before the transaction, and an error leaves the link pending. |
| 8 (a late `record_outcome` takes the event's rating, NULL `access_checked_at`) | Matches the §5.1 CHECK and §8.1. |
| 9 (`known_owners` includes item owners; `erase_account` deletes all review rows) | Justified by OD-5 and §5.7 ("any row of a deleted account") and required by the B2 F1 restore fence. |
| 10–13 | Reasonable splits with T7 and T8, all recorded in the notes. |

## Carry-forward for T7/T8

T7 must:

- pass `native_event` to `retire_expired` (and should not rely on the default even after the M1 fix);
- validate `read_event` results before passing them in (m1);
- log `native_integrity` when a late rating differs from the frozen rating.

T8 must:

- send no legacy replay for commands that carry a `command_id` (or rely on the m2 fix);
- treat `replayed: True` as "write nothing";
- map `StudyReviewUnavailable` (B2 F4).

## Verification

| Field | Value |
| --- | --- |
| Fix range | `c446ad7..1a459ee` (one commit, `1a459ee`) |
| Files | `study_review_ledger.py`, `test_study_review_notices.py`, `S1_IMPLEMENTATION_NOTES.md` (B3 review round 1) |
| Verdict | **M1 resolved.** No new blocker or major problem found. The minor findings m1–m8 are also addressed. |

### M1: resolved

- `retire_expired` now calls `_expired_pending_links()` only when `native_event is not None`. With no callback, `resolutions` stays empty, so no link moves `pending → refused` without a Practice read first (§8.1, AC-51a).
- Review content still expires: guidance, notices and shadow rows are deleted, and items and revisions are scrubbed. Pending links are kept, because the outcome DELETE only removes `state != 'pending'`. `pending_outcomes` returns them with `review_live = False` (the join on `retired_at`), so the reconciler can call `read_event` and then `refuse_outcome` (§5.7, §8.4).
- The only production caller, `deeptutor/app/study_review.py:361`, still calls `retire_expired()` without a callback. That call is now fail-safe. T7 must still pass `native_event` to meet the AC-15 timing (resolve at expiry). The notes say so.
- Tests:
  - The AC-15 test now passes `native_event=lambda _: None`.
  - `test_expiry_without_a_native_callback_never_refuses_a_pending_link` asserts that the link stays `pending` with no refusal, that guidance is deleted, and that `review_live` is `False`. This test would fail on `c446ad7`.
- Deviation 7 in the notes is amended.

### Minor findings (checked, not required)

- **m1:** `_valid_native_event` runs before the transaction, and a malformed event leaves its link pending. The parametrised test covers 5 shapes and confirms that content still retires.
- **m2:** the legacy replay is now gated on `command_id is None`. The second-device test asserts a 409 and no receipt.
- **m3:** supersession is now practice-only on both sides, through an `EXISTS` on `study_review_guidance.binding`. The reverse order is recorded for T16.
- **m4:** `stop_notice` raises a conflict unless the notice is open or already `suppressed/opt_in_off`. Guidance changes only together with the notice transition.
- **m5:** both selections use keyset paging with a bound of 8 read transactions each. The crowd-out test is added. The cursor parameter order in both queries matches their placeholders.
- **m6:** `suppress_ineligible_notices` closes the waiting shadow rows of ineligible members. Unlike the notice selection, this UPDATE is not capped at `_MAX_LIST`. That is harmless: it is one statement inside the transaction.
- **m7:** a non-late objective `record_outcome` requires `objective_rating(correct) == frozen rating`.
- **m8:** the 4 test gaps are covered: the same-day cap, the logged-and-skipped release failure, the §9.1 log fields, and AC-15 with a callback.

### New problems

None found:

- The diff is limited to the ledger, its notice tests and the notes. No `.env`, `data/` or key files are included.
- The pre-existing unstaged `B2-review.md` change is not in the commit.

### Commands

Each pytest run used a fresh `DEEPTUTOR_HOME=$(mktemp -d)`.

| Command | Result |
| --- | --- |
| `timeout 300 python -m pytest tests/responsibility/test_study_review_guidance.py tests/responsibility/test_study_review_notices.py -q -p no:cacheprovider` | 73 passed |
| `timeout 600 python -m pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_checks.py tests/responsibility/test_study_review_execution.py -q -p no:cacheprovider` | 155 passed |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | Contracts: 5 kept, 0 broken |
| `ruff check` / `ruff format --check` on the 2 touched code files | All checks passed; already formatted |
