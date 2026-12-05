# SPEC-RECONCILE review (fresh context)

Change reviewed: `4d83b1e806917a304fc897ff85d98c46b7c75186..4dabb0ab1d10be4d5d3f876a841d109ca9902d46` (spec only: FIRST_SLICE.md, ARCHITECTURE.md, OWNER_DECISIONS_2026-11-26.md, README.md, implementation/S1_IMPLEMENTATION_NOTES.md).
Reference: the owner's approved brief `S1_CONTINUATION_PROMPT_2026-11-26.md`. Where the brief and the spec differ, the brief wins.

**Verdict: changes required.** One blocker (AC-64/AC-67 mechanism and oracle), seven major, six minor.

## What is right

- OD-17 now reads account-wide (61,440 reserved output tokens per account across enrolled workspaces, rolling 24 h) in §8.2, F15, T4, T7, T16, §9.1/§9.3/§9.6, ARCHITECTURE §7.5/§10.5/§12.3/§16 and the owner record. Held reservations count. The refusal reason (`lost`, `duplicate`, `budget_exhausted`) is decided inside the transaction, and AC-65 is new. The phrase "two allowances" and the `(owner_id, workspace_id)` reading survive only in the historical B2 notes, which line 236 explicitly supersedes.
- OD-2 / AC-48: requeue is bounded below 3 attempts and rechecks access, source and budget. Exhaustion leaves a failure the learner can retry. A stop or a denial bars new attempts. Nothing claims the provider stopped or billed. Status copy is aligned (T14).
- D-6 numbers are exact: 7/14/21 days, 30 distinct learner–item checks, at least 5 attested adults, the "<20 % of ≥20 notices" rule, the five hard integrity stops, the stuck-operation alert and the weekly held-spend review. The canary comes before the cohort and closes X3 and AC-43. X9 is the opening record.
- AC-66 and T18 cover every brief item. The T18 test command must collect both purge and fence tests.
- §17.7 is labelled planning-only and approves nothing.
- Task Done lists cite AC-64 to AC-67 in T4, T6, T7, T8, T9, T14 and T18.

## Findings

### B1 (blocker): the writer releases the per-key lock before tx2, which fires a false hard integrity stop
FIRST_SLICE §8.1 item 2 has the writer release the key and only then run tx2. A refuser already waiting on the key (AC-64 ordering 2 requires one) takes the key between those two steps. It finds the event and records the link `late = 1` with no `access_checked_at`; the CHECK at FIRST_SLICE:342 allows that. The §9.1 `write_after_revocation` oracle (FIRST_SLICE:925) bounds a late link by the Practice event's `reviewed_at`. In the admitted-then-revoked case (AC-67 a, and AC-64 with "member removed"), `reviewed_at` is later than `observed_at`, so the oracle emits ERROR, and §9.6 turns that into a hard integrity stop for a valid admitted write.

AC-67(a) also expects the writer's `access_checked_at` to be recorded and to precede `observed_at`. AC-64 expects `late = 1` in the same race. Both cannot hold. A cancelled request can also skip tx2, because tx2 runs in the coroutine after `to_thread` returns.

**Fix:** under the key, persist `access_checked_at` on the pending link before `PracticeStore.review`, and run tx2 inside the same thread closure before releasing the key. The oracle should use the persisted `access_checked_at` for late links when it exists. Then restate AC-64 and AC-67 consistently.

### M1 (major): AC-64 step (2) says "each lookup sees no committed event"
Under the chosen design, the refuser cannot run `read_event` while the writer holds the key. It waits, and AC-64 itself expects it to be observed waiting on the key. An empty lookup can only happen in ordering (4).

**Fix:** reword step (2). The refusal path performs no lookup while the writer holds the key (assert `key_waiting`). The forced-wait-expiry variant leaves the link `pending`.

### M2 (major): AC-64 restart uses only the in-process `SimulatedCrash`
The brief requires "the existing process-kill cuts". In-process, the crash unwinds and frees the key while the waiting resolver thread is still alive and proceeds, so the case never exercises restart recovery. The `os._exit(97)` harness (FIRST_SLICE:1001, AC-3P) is not used, and T15 (Done: AC-3P, X2) does not own any part of AC-64.

**Fix:** add process-kill cuts at `after_tx1` and `after_practice`, with a resolver waiting, to AC-64. Wire them to T15. For the in-process variant, stop and join the old service's resolver before starting the fresh service.

### M3 (major): the purge identity check refuses legitimate deployments and is vacuous for a one-member cohort
§5.3 step 1 requires `users.json` to be non-empty and to hold an admin record, and refuses the whole run otherwise, even when an operator record is given. Deployments with an env bootstrap admin keep that admin out of `users.json` (`deeptutor/multi_user/identity.py` `_env_admin_record`; `save_user` does not promote the first account). Erasing the last pilot member can therefore legitimately leave `{}`. The brief's "legitimate erasure of the last pilot member" case would then fail, while the brief says an empty file is insufficient only *alone*.

Separately, with a one-member cohort the "every unnamed owner present" cross-check is vacuous. "Authoritative deletion evidence" then reduces to absence from a non-empty file, so a wrong but valid `users.json` in the right home passes.

**Fix:** resolve the identity source through the identity module, including the env admin. When the cross-check is vacuous, or the file is empty, require a verified operator record.

### M4 (major): no restore gate for v3 cold backups, and step 1 conflicts with cold backups
"Blocked restore" names only `fence-restore`. `fence_restored_copy` accepts only v1 and v2 copies (B2 notes, T4 behaviour), so a v3 cold-backup restore has no command and no gate that reapplies current erasures before claims. The live sweep needs two observations 24 h apart. AC-66(c), "a restore from the purged copy", is ambiguous for the v3 backup.

Also, step 1 requires the copy to sit in the live home's study-review directory, while cold backups are held elsewhere. The inventory SHA-256 changes after a purge, and nothing says the inventory is updated.

**Fix:** specify the v3 restore path: a command or flag that reapplies the current erasure set from the operator record or a verified identity source before `enabled: true`, or that refuses. Define the location rule for cold backups and the inventory update after a purge. Make AC-66(c) name which copy is restored and by what.

### M5 (major): stale contradiction in ARCHITECTURE §12.7
ARCHITECTURE.md:1310 still says the pre-upgrade copy and cold backups "are deleted early when the operator erases an account that appears in them". OD-5 as clarified purges first and deletes only when a safe purge cannot be established.

**Fix:** align the sentence with FIRST_SLICE §5.3 and §5.7.

### M6 (major): AC-67(c) contradicts the bookkeeping allowance
AC-67(c) says "No ledger or Practice write is initiated after observed_at", and the same row then requires `refused/access_lost` to be committed. That refusal is a ledger write after the observation, which §6.9 and the brief allow as content-free bookkeeping.

**Fix:** "no learner-originated ledger write and no new Practice write".

### M7 (major): the D-6 "consented shadow" phase maps only to `due_notices`
The learning-offers pilot has `mode: "shadow" | "visible"` (`deeptutor/app/learning_offers.py:72`). In the prior definitions, shadow means no suggestions are shown. §11.1 and §11.3 never set the offers mode for the 7-day shadow or the 14-day accrual. `native_check` is on for the cohort from the start of step 3, so it is unclear whether checks accrue during the shadow week, and that changes the coverage denominators.

**Fix:** state both flags for each phase, and whether shadow-week checks count toward the 30.

### Minor
- m1: §8.1 item 4 says 5 s is "longer than one Practice `BEGIN IMMEDIATE` with its busy timeout". The Practice write connection uses `timeout=30` (`services/practice/storage.py:125`), so the rationale is wrong. The wait must also be injectable for the no-sleep test.
- m2: the per-key lock map needs a guard mutex and a refcount. Otherwise two `Lock` objects can exist for one key when an entry is dropped and recreated concurrently.
- m3: the §8.2 provider-timeout row opens with "finishes `failed/provider_unavailable` with retry" and then says requeued `queued/provider_unavailable`. ARCHITECTURE:605 and :1284 say "ends `failed/provider_unavailable`". Use one wording.
- m4: "across all its enrolled workspaces" could be read as *currently* enrolled. State that the sum covers every row of the `owner_id`, whatever the workspace and whatever the current enrollment (T4 already says "sum by owner_id").
- m5: §5.3 step 5 marks the `delete` disposition for paired Practice backups "owner confirmation requested". The brief already authorizes deleting the coordinated recovery set when a safe purge cannot be established, so the open question invites an unnecessary wait. In step 2, "the store lock on that file" is ambiguous: `study-reviews.lock` belongs to the live store.
- m6: implementation-notes lines 93, 117 and 140 still state the per-`(owner_id, workspace_id)` ceiling. They are superseded at line 236, but an inline "(superseded, see below)" marker would stop a skimming implementer.

## Checks run
- `git diff 4d83b1e8 4dabb0ab` (all five files)
- `grep -n -F "per member" | "(owner_id, workspace_id)" | "member ceiling" | "two allowances" | "per pilot member" | "account and workspace pair"` across the package
- `grep` for `AC-48`, `AC-6[4-7]`, `purge`, `write_after_revocation`, `access_checked_at`, `run_fenced`, `post-restore`, `SimulatedCrash`, `shadow`
- Code facts: `deeptutor/multi_user/identity.py` (`delete_user`, `_env_admin_record`, `save_user`), `deeptutor/services/practice/storage.py:125`, `deeptutor/app/learning_offers.py:72`, `deeptutor/app/study_review.py` (`run_fenced`)

## Verification

Fix range verified: `4dabb0ab1d10be4d5d3f876a841d109ca9902d46..4aa90bd075af2c706c44028dba7ef6bd11c38e79` (spec only: FIRST_SLICE.md, ARCHITECTURE.md, implementation notes, this file). The brief `S1_CONTINUATION_PROMPT_2026-11-26.md` was the reference.

**Verdict: all fourteen round-1 findings are resolved.** Two new findings follow: one major, one minor. Neither blocks implementation, but N1 should be fixed in the spec before T7 implements the loop oracle.

| Finding | Status | Evidence |
| --- | --- | --- |
| B1 | Resolved | §8.1 items 1–2: the lock is taken and released inside the single `to_thread` closure, so cancelling the request cannot skip tx2. `access_checked_at` is persisted under the key before `PracticeStore.review` (`note_access_check`, content-free, applies only to a `pending` link), and tx2 runs before the key is released. `record_outcome` never overwrites a persisted value with NULL. The schema comment, the CHECK at line 342, the sequence diagram, §6.9 step 7 and §9.1 `write_after_revocation` all use the persisted value whenever it exists, `late` or not. AC-51, AC-64 and AC-67(a) now agree: the writer records the link with `late = 0` in its own closure, and a crash at `after_practice` gives `late = 1` with the persisted check kept. |
| M1 | Resolved | AC-64 (2): no refusal path performs a lookup while the writer holds the key. Each is observed in `key_waiting`, and an injected expiring wait returns transient. The valid empty read moved to ordering (4). |
| M2 | Resolved | §10.1 crash points add the `contend` line, so the process dies with a resolver blocked on the key. AC-64 (5) covers process kill at `after_tx1` and at `after_practice` with `contend`. T15 Done owns them. The in-process variant stops the old loop and joins its resolver threads before starting the fresh service. |
| M3 | Resolved | §5.3 step 1 resolves the identity source through the identity module with the bootstrap admin merged in. An operator record is required when the cross-check is vacuous or `users.json` is `{}`. Step 3's authoritative evidence excludes both cases. AC-66 (a) and (b) test both cohort sizes. |
| M4 | Resolved | "Restore and blocked restore" covers v1/v2 pre-upgrade copies and v3 cold backups. The current erasure set is the union of the live store, the verified identity source and the operator record. An operator record is required when the live store is missing or empty, and the explicit refusals are listed. Location rule: the pre-upgrade copy sits beside the live store, and a cold backup may be anywhere but must be listed in `study-review-backups.json`. The inventory is rewritten atomically after a purge. AC-66 (c1)–(c3) name the copy and the command. T18 is updated. |
| M5 | Resolved | ARCHITECTURE §12.7 (Backup) now says purge within the erasure window, delete when a safe purge cannot be established, and block a restore that cannot reapply erasures. |
| M6 | Resolved | AC-67 (c), AC-8 (FIRST_SLICE and ARCHITECTURE §17) and ARCHITECTURE §12.4 now say "no learner-originated ledger write and no new Practice write". |
| M7 | Resolved | §11.1 adds the offers `mode` row, and §11.3 step 3 sets both flags for each phase. Shadow-week checks do not count. Code check: `review_source` raises `LearningOffersUnavailable` unless the phase is `visible` (`deeptutor/app/learning_offers.py:307-311`), and practice/mastery reviews start only through `/offers/{offer_id}`, so the claim that no practice-bound check starts in shadow holds. |
| m1, m2, m4, m5, m6 | Resolved | §8.1 items 1 and 4 (refcounted map with a guard mutex; injectable `key_wait_seconds`, which bounds liveness only); §8.2 ceiling row ("whatever its workspace and whatever the account's current enrollment"); §5.3 steps 2 and 5; superseded markers at notes lines 93, 117 and 140. |
| m3 | Resolved, one leftover (N2) | §8.2, ARCHITECTURE §7.3, §12.4, §12.6 and both repair tables are aligned. The FIRST_SLICE F14 row was missed. |

### New findings

- **N1 (major): the production `write_after_revocation` oracle has no way to observe that access was restored.** §9.1 has the loop emit ERROR for any recorded link whose persisted `access_checked_at` is later than the member's *last* `revocation_observed`, and §9.6 makes that a hard integrity stop. A member who is legitimately readmitted, for example re-added to the pilot file after an operator edit, or whose account is re-enabled ("blocked --> queued: retry after access returns", ARCHITECTURE §7.3), then has every new valid check flagged, and the pilot halts. The B1 fix rewrote this row but kept "last revocation_observed" as the only bound. **Fix:** have the loop log an `access_restored_observed` (or equivalent) event when a member previously observed `denied` passes the recheck again. The oracle then flags only an `access_checked_at` that falls inside an observed revoked interval, from `revocation_observed` to the next restoration. Add a readmission case to AC-8 or AC-67.
- **N2 (minor): FIRST_SLICE F14 (line 71) still says a timeout makes the revision "`failed/provider_unavailable`, retryable".** That contradicts the bounded requeue in §8.2 and AC-48. **Fix:** use the m3 wording: `queued/provider_unavailable` below three attempts, then `failed/provider_unavailable` (learner-retryable) at the third.

### Checks run
- `git diff --stat` and `git diff --word-diff` over the fix range for the three spec files.
- Read the current FIRST_SLICE §5.3, §6.9 step 7, §8.1, §8.2, §9.1, §10.1, AC-8, AC-48, AC-51, AC-64 to AC-67, §11.1, §11.3, T15 and T18, and ARCHITECTURE §7.3 and §12.4 to §12.7.
- `grep` for `provider_unavailable`, `access_checked_at`, `write_after_revocation`, `revocation_observed` and the superseded markers in the notes.
- Code facts: `deeptutor/app/learning_offers.py` (`phase`, `review_source`) and `deeptutor/api/routers/study_reviews.py` (`_offer_pin`, admission routes).
- No tests were run: the range changes no code.

## Verification

Round 2. Fix range verified: `c40e13a5a108dc6ae71377019f3723fb3b1ee4b8..43ccf2961b5bc5fedc5ef726770b9c0e4b8b49bf` (spec only: FIRST_SLICE.md, ARCHITECTURE.md §1.3 glossary row, implementation notes). The brief `S1_CONTINUATION_PROMPT_2026-11-26.md` was the reference. It requires blocking new work after an *observed* revocation and does not make a revocation permanent, so a restoration point is consistent with it.

**Verdict: N1 is resolved in FIRST_SLICE.** One new major finding and one minor leftover follow, and N2 from round 1 is still open. None of them blocks starting T7, but N3 should be fixed in the spec text before T7 builds the interval map.

| Finding | Status | Evidence |
| --- | --- | --- |
| N1 | Resolved (one leftover in ARCHITECTURE, N4) | §6.9 adds the restoration point: the first loop recheck or `service.actor` call that finds a member with an open revoked interval passing all three conditions logs `study_review.access_restored_observed`. `unknown` neither opens nor closes an interval. §8.6 has the loop close the interval. The §9.1 event table adds the event and bounds `write_after_revocation` by the interval (after `revocation_observed`, not after the next restoration), and the §9.6 stop row agrees. AC-67 (f) covers readmission after a poll and before any poll, expects `enabled` to stay `true`, and still flags a forced in-interval write. The T7 text and the ARCHITECTURE §1.3 glossary row are updated. The ordering claim holds: `actor` (step 3) runs before the in-thread recheck (step 7), so `restored_at` precedes the first post-readmission `access_checked_at`. |

### New findings

- **N3 (major): intervals open on a set delta but can now close per request, so a re-revocation can go unrecorded.** §8.6 logs `revocation_observed` only on "a change of the denied set or of the profile digest" against the previous poll, while §6.9 now lets `service.actor` close an interval between polls. Two sequences leave a member revoked with no open interval. (1) Genuine flap: the member is denied at poll P1; an operator restores access and a request closes the interval; the operator revokes again before poll P2. P2's denied set (or digest) equals P1's, so nothing reopens the interval. (2) Stale check: a request reads the profile and `current_account` before P1 observes the removal, then takes the interval mutex after P1 opened the interval and closes it on stale data. The in-thread recheck still blocks the write. But §6.9 now says the guarantee and the oracle "apply only inside a revoked interval", so in both cases the stated guarantee and the hard integrity stop no longer cover a revocation that is in effect. Before this change, intervals were never closed, so the gap did not exist. **Fix:** open intervals from per-member state rather than a set delta: every poll, a member who is denied, age-refused or no longer listed and has no open interval opens one (cause as today). Let `actor` record a restoration only when its own profile read and `current_account` check started after the open interval's `observed_at`; otherwise it changes nothing. Add both sequences to AC-67 (f).
- **N4 (minor): the ARCHITECTURE stop criterion still uses the old bound.** ARCHITECTURE line 1268 (stop the slice) flags "a ledger write or a Practice write whose access check (`access_checked_at`) is later than the first observation", which a readmitted member trips. Only the §1.3 glossary row was updated. **Fix:** reword the row to "inside an observed revoked interval (§1.3)", matching FIRST_SLICE §9.6.
- **N2 (minor, carried from round 1, still open):** the third cell of the FIRST_SLICE F14 row (line 71) still reads "`failed/provider_unavailable`, retryable". The round-2 notes do not mention it. **Fix:** as in round 1, `queued/provider_unavailable` below three attempts, then `failed/provider_unavailable` (learner-retryable) at the third.

### Checks run
- `git diff --stat` and `git diff --word-diff` over the fix range.
- Read FIRST_SLICE §6.9 (steps 3, 7, revocation and restoration points), §8.6 loop order, the §9.1 event rows, the §9.6 stop row, AC-8, AC-67 and the T7 text, and the new notes section.
- `grep` for `revocation_observed`, `restoration`, `revoked interval`, `write_after_revocation`, `denied set` and `profile_removed` in FIRST_SLICE, and for `revocation` and `first observation` in ARCHITECTURE (§1.3, §6 revocation row, the stop table, §12.4).
- No tests were run: the range changes no code.
