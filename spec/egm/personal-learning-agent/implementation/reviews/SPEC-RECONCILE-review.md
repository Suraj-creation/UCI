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
