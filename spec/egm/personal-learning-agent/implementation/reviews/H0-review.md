# H0 review: hardening spec reconcile

| Field | Value |
| --- | --- |
| Batch | H0, reconciling the owner's hardening brief ([S1_HARDENING_PROMPT_2026-11-27.md](../../S1_HARDENING_PROMPT_2026-11-27.md)) with the spec and acceptance tests |
| Range | `4d816cc..105ed33` (one commit, `105ed33`) |
| Reviewer | Independent goldfish reviewer with fresh context. I did not write this batch. |
| Date | 2026-11-27 |
| Verdict | **approve-with-changes.** No blockers. Three major and seven minor spec findings, listed below. Each is a spec edit that H0 can make, or that the owning batch (H2 or H3) can make before it implements. |

## Scope check

- Only four spec files changed: `FIRST_SLICE.md`, `OWNER_DECISIONS_2026-11-26.md`, `ARCHITECTURE.md` and `implementation/S1_IMPLEMENTATION_NOTES.md`. No product code, tests or contract files changed, which matches the "SPEC ONLY" obligation.
- Each of the 11 obligations appears with section-level edits.
  1. OD-5 copy disposition: §5.3 step 5, restore, §5.7, OWNER_DECISIONS, ARCHITECTURE §12.7 and §16.
  2. AC-48 (b): §8.2 new row, §8.5, §9.3, T16 text.
  3. AC-45 caption: §2.2 step 9, V2, AC-45, ARCHITECTURE §11 and §17.3.
  4. Shadow is observation: V6, §8.4, §8.6 order, §8.7, §9.4, §11.1, §11.2, AC-77.
  5. AC-68 to AC-76, each with fixture, action, oracle and test file.
  6. AC-16 and AC-57 amended; the qualifier in §9.3; AC-78.
  7. §6.2, §7 and §8.7 open and acknowledge behaviour; §9.1 codes and fields; AC-79 to AC-81.
  8. B5 m2 and the usage index in §6.3.
  9. X6 baseline in §3.2.
  10. §13.1, T19 to T23.
  11. ARCHITECTURE §17.8, marked planning only.
- No scope widening. S1 stays adult Practice-based delayed recall. Flags stay default off. §17.8 approves no later-slice decision. The deviations (Q20 to Q24) are conservative. Each is recorded in §14 and the notes.
- Facts I checked against code at `4d816cc`:
  - The refusal codes in §9.1 match every `Refused(...)` in `deeptutor_cli/study_review_cmd.py`.
  - The `copy_purged` field list matches `EVENT_FIELDS` in `deeptutor/logging/events.py:76`, and the outcome values match.
  - Suppress runs before release, both only while `enabled` (`deeptutor/app/study_review.py:647-648, 812-828`).
  - Acknowledge is called only from `DueChecks.tsx:73,98`.
  - `retry` of a withdrawn review is refused by the action route (`study_reviews.py:1235`). This backs the "no re-claim" claim.
  - `blocked/access_changed` is the existing withdrawal disposition (`study_review.py:1305-1318`).
  - `fenced` is an existing `close_basis`.
  - The receipt table has no CHECK on `action`. A `check_open:<entry>` receipt therefore needs no schema change.
  - A shadow row is one per check (`PRIMARY KEY(id, revision)`) with `would_release_at` and `would_release_day`. Q20 therefore needs no schema change.
- Stale markers: no open Practice-backup-disposition marker is left in FIRST_SLICE, OWNER_DECISIONS or NOTES. VERIFICATION_RECORD §9.5 and FINAL review gate 13 are left untouched as instructed, and NOTES flags them for T23.

## Commands and results

| Command | Result |
| --- | --- |
| `git diff --stat 4d816cc 105ed33` / `--name-only` | 4 spec files only |
| `git diff --check 4d816cc 105ed33` | clean |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | `Contracts: 5 kept, 0 broken.` |
| `git fetch origin claude/affectionate-maxwell-27vh8y; git rev-parse HEAD origin/...` | both `105ed33…` |
| `grep` for stale markers ("12 h after review", "no new attempt", "check view calls acknowledge", "confirm the paired", "decision … open") in the four files | none outside historical batch records; NOTES items annotated |
| AC numbering check over §10.3 | AC-1 … AC-81 unique, contiguous |
| Code fact checks listed above (`study_review_cmd.py`, `events.py`, `study_review.py`, `study_review_ledger.py` schema, `DueChecks.tsx`, `study_reviews.py`) | consistent with the spec text, except as noted in the findings |

No backend or web test suite was run. The batch changes no code, and the only executable gates that apply (layering) pass.

## Findings

### H0-M1 (major): `incomplete` becomes an automatic rollback trigger, and the detector fires on legitimate sequences

- **Where:** FIRST_SLICE §9.6, row "Due check opened after availability" (line 1015); §9.3 "Incomplete evidence" (line 980); ARCHITECTURE §12 alert row (line 1271).
- **Problem:** §9.6 changes the owner-approved D-6 rule. The approved rule is "fewer than 20 % of at least 20 → shadow". §9.6 makes it "< 20 % of ≥ 20 … **or the measure is `incomplete`**" → set `due_notices: "shadow"`. On missing evidence, the brief asks for different things: "Confirm missing receipts are flagged as incomplete evidence" and "If coverage is too small or measurement is incomplete, report it clearly before G3". It asks only that reminders stay in shadow when the observation "cannot be made reliably **before** the visible phase".
- **Why it matters:** the §9.3 detector also flags legitimate sequences as incomplete:
  - A check is `due` before its notice is released, for example a due time in quiet hours. A learner opens it from Continue before `available_at`. The open action writes nothing, because `available_at` is not set yet. The learner then submits after release. The rule reads "submitted at or after `available_at` with no open receipt", so the measure is `incomplete`.
  - "Any review that could hold a notice of the window retired before the read" also counts learner-driven retirement.

  One such learner sends the whole cohort back to shadow under an unapproved trigger, and the measure may never qualify.
- **Fix:**
  - Make `incomplete` a reported state that blocks a "clear" verdict and G3. It should not by itself trip shadow; any stronger trigger needs an explicit owner decision.
  - Narrow the detector to real missing receipts. Either record a pre-release open, for example with a separate pre-release receipt, so that "no open receipt at all" is the missing case, or exclude submissions whose page was opened before release.
  - Add the straddle case (open before release, submit after) to AC-76.

### H0-M2 (major): small-cell suppression hides the D-6 rule exactly when it trips

- **Where:** FIRST_SLICE §9.3 D-6 row, "Privacy" (line 980); §6.7 summary row; AC-76 (g).
- **Problem:** "A total below 5 is suppressed as `null` … ratios are given only from at least 20 notices." The rule trips at fewer than 20 % of at least 20. For a denominator of 20 to 24, a tripping numerator is at most 4, so it is always below 5 and always suppressed. The existing route suppresses every value below 5 recursively (`_suppress_small_cells`, `study_reviews.py:781-821`).
- **Consequence:** an implementer who suppresses the numerator cannot evaluate the rule. One who also returns the ratio discloses the suppressed cell (3/22 reveals 3). The spec does not say which; the brief requires both the rule and the privacy protection.
- **Fix:**
  - Have the route return a verdict computed server-side from raw rows: `clear`, `tripped`, `insufficient` (fewer than 20) or `incomplete`.
  - State explicitly whether the ratio is withheld while the numerator is suppressed.
  - Make AC-76 (g) assert the verdict for a 22-notice window with 3 opens.

### H0-M3 (major): re-establishing an interrupted inventory update has no mechanism, and the spec cannot be implemented or tested as written

- **Where:** FIRST_SLICE §5.3 step 5 "Interrupted update" (line 443); the refusal list "a repaired entry has not yet been re-established … (`inventory_mismatch`)"; AC-73 (c).
- **Problem:** the operator writes the inventory by hand. VERIFICATION_RECORD §9.5 line 528 says "nothing writes `study-review-backups.json` today". The repair is defined as the operator setting `sha256` from the file. After that, nothing distinguishes a repaired entry from an original one: `_check_inventory` (`study_review_cmd.py:193-220`) rejects every key outside `cut_at, files, purged_at, purged_accounts, fenced_at, delete_marked_at`, and no marker is specified. The command therefore cannot know it must refuse "until such a run has succeeded".
- **Which run re-establishes is also unclear.** If it is `fence-restore` ("the current erasure set for `fence-restore`"), the restore is both the gate and the gated action.
- **Fix:**
  - Define the marker and its lifecycle. One option: `purge-copy` writes an intent field, for example `purge_pending` with the prior SHA-256, to the entry before it commits the copy, and clears it in the final atomic rewrite. Another option is an operator-set `repaired_at` that only a successful re-establishing run clears.
  - Name the command that re-establishes: a `purge-copy` re-run with the same accounts, or an explicit mode.
  - Make AC-73 (c) assert the marker transitions.

### H0-m1 (minor): AC-66 "still passes", but its fixture now needs the disposition confirmation; the record format is undefined

- **Where:** AC-73 ("AC-66 still passes"); AC-66 (c2); §5.3 "Disposition confirmed"; Q24.
- **Problem:** AC-66 (c2) restores a purged cold backup whose inventory carries a `delete` disposition, later `deleted`. Under the new rule that restore is refused with `disposition_unconfirmed` unless the operator record carries the confirmation. The operator record is strict: `_read_operator_record` accepts only `version` 1 and `erased` (`study_review_cmd.py:160-190`). The spec names the confirmation's content (cut, SHA-256, operator, date) but not its field or the version bump.
- **Fix:** state that the AC-66 (c2) fixture gains the confirmation. Define the record field, for example `disposition_confirmed: {cut_at, sha256, operator, confirmed_on}`, and the version.

### H0-m2 (minor): two shadow-to-visible cases are undefined

- **Where:** §8.4, AC-77.
- **Stop combined with shadow:** with both `enabled: false` and `due_notices: "shadow"` across an opportunity, the release step does not run, so no shadow row records the opportunity. If the operator later sets `visible` and `enabled: true`, that opportunity is released. That replays an opportunity that passed while shadow was configured.
- **Phase flipped while the process is down:** the guarantee rests only on the runbook rule "switch phases while the service runs", which nothing detects.
- **Fix:** define the combined case. One option: under a stop, a `shadow` setting still records the passed opportunity. Add both cases to AC-77 (or record the runbook dependency as an accepted limit in OWNER_DECISIONS).

### H0-m3 (minor): open-action idempotency contradicts "writes nothing"

- **Where:** §6.2, open action row (line 677).
- **Problem:** "Otherwise it writes nothing and answers `counted: false`. A replay of the same `command_id` returns the first answer." When the answer is `counted: false`, no receipt is stored, so a retried command after release is evaluated afresh and counts a page mount that happened before release.
- **Fix:** store a non-counting receipt (for example `check_open:none`, which the measure ignores), or state that a replay is re-evaluated, and add the case to AC-76 (f).

### H0-m4 (minor): the notes claim F6 polling is recorded in FIRST_SLICE §6.3; it is not

- **Where:** S1_IMPLEMENTATION_NOTES "H0", changed sections, "§6.3 (… F6 polling kept per T13)".
- **Problem:** FIRST_SLICE has no mention of the guided page's 5 s polling (FINAL F6). Only OWNER_DECISIONS "Carried items" records it. Obligation 8 asked for it to be kept in the spec.
- **Fix:** add one line to §6.3 or §2.5 ("the guided page keeps its 5 s `useStudyReviewRead` refresh, FINAL F6"), or correct the note.

### H0-m5 (minor): T23 Done omits X5, and two test columns are ambiguous

- **Where:** §13.1 T23 Done ("X1, X2, X4, X7, X8"); AC-15 and AC-79 test columns.
- **Problem:** T23 Done omits X5 (contracts in the same change), although H1 to H4 change `api-responsibilities.md`, `api-practice.md`, `features-responsibilities.md` and the generated contracts. The AC-15 and AC-79 test columns say "`test_study_review_execution.py` or `test_study_review_native_check.py`" and "… or a locale test", so neither names a test location.
- **Fix:** add X5 to T23 Done, and name one test file for each AC.

### H0-m6 (minor): the AC-48 (b) operator split has no deterministic key

- **Where:** §9.3 Executor row, "an attempt with no reservation, closed `fenced` after a withdrawal".
- **Problem:** the ineligibility fence (`_fence`, `study_review_ledger.py:2963`) also produces `fenced`. A non-definitive `StudySourceUnavailable` also ends `blocked/access_changed`, and under §8.2 it keeps its existing close basis. The "after a withdrawal" label therefore cannot be derived from stored fields. The revision reason `access_changed` (Q22) also merges source withdrawal with access loss in the operator view.
- **Fix:** key the split on "no reservation" whatever the close basis, and label it "claims closed without provider dispatch". Note that the withdrawal cause is not distinguishable in S1 storage.

### H0-m7 (minor): the AC-68 receipt oracle conflicts with AC-67 (e)

- **Where:** AC-68 oracle.
- **Problem:** AC-68 says "The original command receipt is kept and answers with the link's true state". For a member whose revocation was observed, AC-67 (e) and §6.1.3 allow the generic 404 or `available: false`.
- **Fix:** split the oracle. The receipt row is kept in the ledger. The revoked member's lookup answers 404 or `available: false`. After readmission it answers the true state.

## Summary

H0 reflects every brief item faithfully, with exact refusal codes and log fields. The new acceptance cases are testable and mapped to batches. Before H2 and H3 implement, fix the three major items:

- M1: `incomplete` must not be an unapproved rollback trigger, and the detector must not fire on legitimate sequences.
- M2: the rule verdict must survive small-cell suppression.
- M3: the inventory-repair marker and the command that re-establishes the entry must be defined.

The minor items can be folded into the owning batches.

## Verification

Reviewer: the H0 independent reviewer. Fix range `a3e8332..bcf8a3f` (one commit, `fix(s1): H0 review round 1`). Fixer notes: `S1_IMPLEMENTATION_NOTES.md`, "### H0 review round 1". The change is spec only: `FIRST_SLICE.md`, one row of `ARCHITECTURE.md` §12 and the notes. No product code, test or contract file changed.

### Commands

| Command | Result |
|---|---|
| `git diff --name-only a3e8332 bcf8a3f` | The 3 spec/notes files above, nothing else |
| `git diff --check a3e8332 bcf8a3f` | Clean |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | `Contracts: 5 kept, 0 broken.` |
| `DEEPTUTOR_HOME=$(mktemp -d) timeout 600 python -m pytest tests/cli/test_study_review_cmd.py -q -p no:cacheprovider` | 34 passed (sanity only; no code changed) |

Web was not changed, so `check:fast` was not run.

### Major findings

- **H0-M1: resolved.** §9.3 and §9.6 (`FIRST_SLICE.md:982`, `:1017-1018`), §11.3 step 5 (`:1188`) and `ARCHITECTURE.md` §12 now trip `due_notices: "shadow"` only on verdict `tripped`. `incomplete` and `insufficient` are reported before G3 and block a clear verdict and G3, with no phase change. This matches the brief (lines 40 and 59) and OWNER_DECISIONS D-6 (open measure). The "stays in shadow if it cannot be observed reliably before the visible phase" clause is kept. The detector is narrowed. `missing_receipt` needs no receipt of either kind. The new `check_open_uncounted:<entry>` receipt (§6.2, `:677`) covers the straddle case, which AC-76 (h) tests. `retired_in_window` is limited to the window. The rebuttal on "reviews the learner retired" holds: live retirement only sets `retired_at` in `retire_expired` (`study_review_ledger.py:3041-3080`), and `erase_account` deletes rows (`:2363`). `tripped` adds every incomplete item as an open (`O + M + R < 20 % of A + R`). It is therefore a conservative reading of the owner's rule on a measure that may be incomplete. That choice is recorded as Q26.
- **H0-M2: resolved.** The summary returns a server-computed `verdict` (`clear`, `tripped`, `incomplete`, `insufficient`) from raw rows, and it is never suppressed (§6.7 `:735`, §9.3). The share `O / A` is withheld while `O` is suppressed, and entry-point counts get complementary suppression. I checked the arithmetic of AC-76 (g). With 22 available and 3 opened, 3 < 4.4, so the verdict is `tripped`. With 3 opened and 2 missing, 5 >= 4.4 and `M > 0`, so the verdict is `incomplete`. With 12 available, the verdict is `insufficient`. Across 20 to 24 notices the verdict reveals only whether `O < 5`, and the `null` already says that.
- **H0-M3: resolved.** §5.3 step 5 (`:443`) defines the `pending {action, prior_sha256, owner_ids, started_at}` intent marker and its lifecycle. The marker is written atomically before the copy changes and removed by the run's final rewrite, including `delete_required`. It names the re-establishing command: a `purge-copy` re-run naming at least `owner_ids`, or a `fence-restore` re-run. The re-run re-identifies the generation and re-derives dispositions before it writes the repaired entry, which satisfies brief line 32. Hand repair of a digest is removed, so the self-gating problem is gone. A `fence-restore` re-run is ordered before the runbook's replacement of the live set. The restore refusal list (`:458`) and AC-73 (c) (`:1140`) assert each marker transition, including the kill during `fence-restore` and the no-marker entry. The H2 dependency (adding `pending` to `_check_inventory`, `study_review_cmd.py:193-220`, which today rejects it) is recorded.

The minor items m1 to m7 were spot-checked: the version-2 `disposition_confirmed` record, the uncounted open, the F6 polling note, T23 Done, the executor label, AC-77 (h)/(i) and the AC-68 split are all present.

### New findings (minor; fold into H2/H3)

- **H0-V1 (minor):** §5.3 step 5 says what `fence-restore` does with a `pending` purge. It does not say what `purge-copy` does with an entry carrying `pending: {"action": "fence"}` and a stale SHA-256. An implementation could accept the stale digest or rewrite it, which would bypass "only a re-run of the interrupted command re-establishes it". Fix: state that `purge-copy` refuses such an entry (`inventory_mismatch`) until a `fence-restore` re-run has succeeded, and add the case to AC-73 (c).
- **H0-V2 (minor):** `retired_in_window` is defined as "revisions retired by review expiry", but S1 storage cannot see the cause. The copy fence (`study_review_ledger.py:3250-3266`) also sets `retired_at` on unexpired, unheld items in a restored store. A restore during the visible window would inflate `R` and turn a clear window `incomplete`. This only makes the result more conservative. Fix: state the predicate, for example `retired_at` in `[since, read)` and `expires_at <= retired_at`, or note the over-count after a restore.

### Verdict

All three major findings are resolved. There are no blockers. Two new minor items can be folded into H2 (V1) and H3 (V2).
