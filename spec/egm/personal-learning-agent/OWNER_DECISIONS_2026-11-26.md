# Owner decisions for S1, 2026-11-26

| Field | Value |
| --- | --- |
| Decided by | Project owner, in the Claude Code session that produced this package |
| Date | 2026-11-26 |
| Design revision approved | `2133336` (branch `claude/affectionate-maxwell-27vh8y`), reviewed package in this directory |
| Scope | Gate G1 for S1 "Verified later check" ([FIRST_SLICE.md §3.1](./FIRST_SLICE.md)) |
| Effect | Implementation of S1 is authorized against [FIRST_SLICE.md](./FIRST_SLICE.md). Decisions for later slices stay open. |

The owner approved the recommended defaults in [ARCHITECTURE.md §16](./ARCHITECTURE.md) for every S1 gate decision, including OD-14. That decision is marked G1 in the register but was missing from the README and the entry criteria.

## Approved for S1

| ID | Decision as approved |
| --- | --- |
| OD-20 | **Verified later check** is the first slice. FIRST_SLICE.md is approved as the implementation plan, together with the architect's answers to Q1–Q3 in its §14. Scope is the adult pilot: a Practice-based suggestion becomes a reviewed, delayed re-attempt recorded in Practice. Student access and outside delivery are deferred. |
| OD-1 | The study-review database stays a separate closed domain for S1. It uses WAL with `synchronous=FULL` and is folded into Responsibilities in S2. |
| OD-2 | The pinned, tool-free model call may run inside the API process as the owner-hosted model-only tier. On timeout or process loss, AVEN closes the attempt as `fenced_no_effect`: late writes are blocked, a retry is allowed, and uncertain provider spend stays reserved. The provider may still have processed the call. |
| OD-3 | The later check is recorded through Practice and affects the Practice review schedule. Objective items are graded by Practice. Prose self-ratings are labelled as self-reported. Every check is recorded as delayed recall after review, with `aid = none_offered` and `reference_access = retrievable`, and is never classed as independent. Mastery stays outside S1. |
| OD-5 | Answer-free outcome links are kept for 180 days. The pre-upgrade copy is kept for at most 30 days and cold backups for at most 35 days. Logs use a keyed HMAC pseudonym (`owner_hash`), and erasure is reapplied after any restore. **Account erasure takes priority over keeping the rollback copy.** See the note below. |
| OD-6 | Opt-in in-app reminder. It runs in shadow mode first (`due_notices = "shadow"`), then requires explicit opt-in per check. It is in-app only, sent between 08:00 and 21:00 local time by default, with at most one notice per account per workspace per day. |
| OD-7 | The legacy `cron` tool is unmounted for Coworker sends and for learning-policy accounts. Jobs owned by learner-preset or learning-policy accounts are skipped, and their records are kept. Eligible adult jobs keep running. The race in which a cancellation re-arms a running job is repaired. |
| OD-14 | Study Suggestions stay a derived suggestion store, separate and per workspace, outside the canonical responsibility domain. |
| OD-17 | The S1 ceiling is 61,440 reserved output tokens per pilot member per rolling 24 hours, enforced when calls are reserved. Attended tutoring is outside this ceiling. |
| OD-21 | The existing study-review database is upgraded in place from v2 to v3 on first open. A pre-upgrade copy is taken, and the restore procedure fences cancelled or erased reviews so they cannot run again. Rolling back to old code can lose reviews created after the upgrade. Practice events already written remain. |
| OD-22 | Pilot membership is refused when the recorded age is below 18. When age is missing, the operator records the method, the date and the attester before enrollment. The self-editable age field can identify a known minor but cannot verify adulthood. |

### OD-5: erasure takes priority over the rollback copy

The two specs disagreed about whether an account erasure may wait while the pre-upgrade copy is still needed for rollback. The owner kept the proposed defaults and left the choice open. This record takes the more protective reading because it matches the approved rule "reapply erasure after restore". The owner can reverse it.

- When an account is erased while a pre-upgrade copy or cold backup is retained, the operator removes that account's rows from the copy within the same erasure window as the live store (§8.6: 24 h plus one sweep), or deletes the copy. A rollback from a purged copy is still possible. It holds no data for the erased account.
- `deeptutor study-review purge-copy <copy>` (FIRST_SLICE.md T18) applies the erasure sweep to a stopped copy, removing rows of accounts that no longer exist. Every restore still re-runs the erasure sweep before the loop claims.
- No exception exists that keeps an erased account's rows for rollback.

## Not decided here (deferred to their slices)

OD-4, OD-8, OD-9, OD-10, OD-11, OD-12, OD-13, OD-15, OD-16, OD-18, OD-19, OD-23, and the platform-wide part of OD-17. The owner's message listed their proposed defaults for reference only. They are not approved.

## Still required before the pilot opens (not before the build)

- **D-6 pilot population, observation window and thresholds** ([ARCHITECTURE.md §12](./ARCHITECTURE.md)). The proposal is at least 30 native checks across five members before S2, with zero integrity violations. Not yet set by the owner.
- **Operator gates:** E8 baseline on the build host, E9 qualified Linux host and cold-backup runbook, E10 adult attestation log, and the G2 verification gates X3 (one live provider run) and X4 (rollback rehearsal). The build can proceed without these, but the pilot cannot open until they are met.
