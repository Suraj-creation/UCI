# B6 review: entitlement seam, cron OD-7 repair, restore fencing and purge-copy CLI

Reviewer: fresh-context goldfish reviewer. Product code and tests were not modified.
Range: `cf7d42dc7cb2ffb9a689ef001cc1b07787a125f8..298c7a70e4b2c2b4693d8071dbaa660160c9c6fd`, one commit `298c7a7`, tasks T10, T11 and T18.
Date: 2026-11-26.

## Verdict

**Changes required.** One blocker, one major and several minor findings.

T10 and T11 match the plan. The entitlement seam stays off by default. With the flag on, learners are still refused unless a caller names a work kind, and no product caller does. `cron` is suppressed for a learning-policy owner, for the Coworker surface and when the owner policy is unknown. A cancellation during a run is no longer undone, and learner jobs are skipped with their records kept.

T18 implements the OD-5 purge as a separate command from fence-restore. It verifies the identity source, the generation and the lock. It never opens the copy through the migrating ledger and preserves the copy's schema. It inventories sidecars and paired Practice backups, and it logs counts, dispositions and keyed pseudonyms only. One path bypasses the brief's evidence requirement: when the copy cannot be read in the schema of its generation, `purge-copy` marks the whole coordinated recovery set for deletion before checking any erasure evidence (F1). That set includes the Practice backups of learners who are still current.

## Method

1. Read `S1_CONTINUATION_PROMPT_2026-11-26.md` (OD-5, OD-17, OD-2, T6-T8 case) and `FIRST_SLICE.md`. The sections read were §5.2, §5.3 (backward migration, purge steps 1-6, restore and blocked restore), §5.6, §5.7, §9.1, §10.1, the AC-9, AC-18, AC-19, AC-20, AC-37, AC-49, AC-55 and AC-66 rows, §12 and §13 T10, T11 and T18. Also read `OWNER_DECISIONS_2026-11-26.md` and the B6 section of `implementation/S1_IMPLEMENTATION_NOTES.md`.
2. Read the full diff and the surrounding code: `owner.py` `study_review_ledger()`, `app/study_review.py` `_take_lock`, the ledger schema and `erase_account`, the `identity.py` bootstrap-admin merge, `cron/service.py` `_tick` and `_run_job`, the cron chat executor, and `multi_user/context.py`.
3. Ran the task test commands, the touched test files and neighbouring suites, each in a fresh `DEEPTUTOR_HOME`. Wrote throw-away probes in the session scratchpad, not in the repository, to construct the F1, F2 and F6 interleavings.

### Commands and results

All runs used `cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && timeout … python -m pytest … -q -p no:cacheprovider`.

| Command | Result |
| --- | --- |
| T18: `tests/cli/test_study_review_cmd.py tests/responsibility/test_study_review_ledger.py -k "fence or purge"` | 51 passed, 68 deselected (collects both purge and fence tests) |
| T10 + T18 files in full: `tests/cli/test_study_review_cmd.py tests/responsibility/test_study_review_ledger.py tests/multi_user/test_entitlements.py tests/responsibility/test_handoff_access.py` | 166 passed |
| T11: `tests/agents/chat/test_agent_loop.py tests/agents/question tests/services/cron` | 223 passed |
| Touched files: `tests/app/test_turn_owner_policy_metadata.py`, `tests/capabilities/test_{ima,obsidian,setup,subagent}_capability.py`, `tests/tools/test_{kb_files,knowledge_frontier}_tool.py` | 156 passed |
| Other `_compose_enabled_tools` users: `tests/capabilities/test_mastery_loop_pipeline.py test_mastery_deferred_outline.py test_rag_consistency.py tests/agents/research tests/agents/chat/test_mastery_source_request_boundary.py test_context_budget.py test_kb_seed_context.py tests/core/test_capabilities_runtime.py tests/integration/test_prompt_cache.py` | 133 passed, 1 skipped |
| `tests/services/session/test_turn_runtime.py test_lesson_mode_scope.py test_capability_routing.py test_learning_mode.py tests/multi_user` | 491 passed |
| `tests/responsibility/test_study_review_native_check.py tests/app` | 237 passed |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | Contracts: 5 kept, 0 broken |
| Probes (scratchpad, not committed) | F1, F2 and F6 reproduced as described below |

No `.env`, `data/` or key files are in the diff. Web checks and the live-provider test were not run; they are outside this batch.

## Findings

### F1 (blocker): purge-copy marks the whole recovery set `delete` without erasure evidence

`deeptutor_cli/study_review_cmd.py:491-500` (`_purge_copy`) runs `StudyReviewLedger.inspect_copy` and the generation/schema check before any evidence check. On failure it returns `_unsafe(...)`. That call marks every file of the coordinated recovery set `delete`, rewrites the cold backup's inventory entry with `delete_marked_at`, and exits 1. Paired `chat_history.db` backups of learners who are still current are included. The checks that would have refused the run all come later (`:502-515`):

- `identity_mismatch`
- `account_still_current`
- `no_evidence`

**Reproduction (probe):** seed a cold backup listed in the inventory with paired Practice backups for `pilot-a` and `pilot-b`, both still current in `users.json`. Make the copy unreadable, or give it `user_version=2`, and re-list its SHA-256. Then:

- `purge-copy <cold> --account <pilot-b id>` with no operator record exits 1. `pilot-b` still has a current record, so this run should have been refused.
- `purge-copy <cold> --account nobody` also exits 1.

Each run marks the copy and both Practice backups `delete`. A following `fence-restore` is then refused (`copy_incompatible`, and `recovery_set_marked_for_deletion` while the files exist).

**Why it matters:**

- The brief (OD-5) and §5.3 step 3 require authoritative deletion evidence or a verified operator record, and §5.3 adds that "the command never derives the purge set from absence". The disposition `delete` is the OD-5 purge action for a set that cannot be purged safely. Here it is issued for an account with no evidence, and even for one that is still current.
- AC-66 (b) "an account named without evidence → refused before any write" does not hold on this path. The copy stays byte-identical, but the inventory is rewritten.
- The notes ("All refusals happen before any write") overstate the behaviour.

There is a related inconsistency. A copy whose schema does not match its generation, for example a v2 pre-upgrade file listed as a cold backup, is refused as `generation_unknown` by `fence-restore` (`:610-611`). `purge-copy` treats the same copy as unsafe and marks it for deletion.

**Fix:**

- Refuse `generation_unknown` for a schema/generation mismatch, as fence does.
- Before `_unsafe`, require for every named account that it is absent from `source.ids` and listed in a verified operator record. The cross-check cannot run when the copy's owners cannot be read, so the operator record is the only evidence available.
- Add CLI tests: an unreadable copy with a still-current account, with an unknown account, and with no operator record. Each must be refused, and the inventory must be byte-identical.

### F2 (major): fence-restore rewrites every inventory disposition to `kept`

`deeptutor_cli/study_review_cmd.py:641-645` passes `_members(copy)` straight to `_update_inventory`. `_members` builds every member with the default disposition `kept`, and `_dispose` is never called. After a successful cold-backup fence, every listed file reads `kept`:

- the purged copy, which was `purged`;
- the erased account's Practice backup, which was `delete` and has since been removed by the operator, so it should read `deleted`;
- an absent `-shm`.

**Reproduction (probe):** purge `pilot-a` from a cold backup. The inventory shows `purged`, `deleted`, `delete` and `kept`. Remove `chat_history-pilot-a.db` and run `fence-restore --operator-record`: all four entries now read `kept`.

**Why it matters:** §5.3 step 5 defines the dispositions and says a file marked `delete` "stays listed as `delete` until the operator removes it; the next run then marks it `deleted`". The inventory is the OD-5 audit record of the coordinated recovery set, and after a fence it reports an erased learner's Practice backup as a kept file.

**Fix:** in the fence path, update only the copy's SHA-256 and `fenced_at`, and keep the existing dispositions, turning `delete` into `deleted` for files that no longer exist. Add an assertion on dispositions after the fence to the c2 test.

### F3 (minor): purge reports the accounts named, not the accounts purged

The CLI reports `accounts=len(named)` (`:528`, `:534`, `:555`) in the output, the `study_review.copy_purged` event and the inventory's `purged_accounts`. `StudyReviewLedger.purge_copy` already returns `accounts`, the number of named accounts actually held in the copy, but the CLI ignores it. A purge of an account the copy never held prints "Purged 1 account(s) … 0 row(s) removed." The counts are what OD-5 asks the log to carry, so they should be exact.

**Fix:** report `result["accounts"]`, and optionally keep a separate `named` count.

### F4 (minor): a crash between the copy commit and the inventory rewrite leaves no recovery path

`purge_copy` commits the deletion and then `_update_inventory` (`:523`) rewrites the SHA-256. A process death in between leaves an entry whose SHA-256 no longer matches the purged copy. Every later `purge-copy` and `fence-restore` is then refused (`inventory_mismatch`). The same window exists in the fence path. This fails safe, because the restore is blocked, but no tool or runbook step recovers from it.

**Fix:** document the manual recovery in the T16/T17 runbook. Alternatively, record a pending marker or the expected new digest in the entry before the commit, so the next run can recognise the state.

### F5 (minor): the executor records `learning_policy` from the ambient user context

`deeptutor/services/session/turns/executor.py:67-74, :1026` computes `current_learning_policy()`, which reads `get_current_user()`. That function falls back to the local admin when no context is bound (F20), so an unbound turn is recorded as `learning_policy: False`, which allows `cron`. FIRST_SLICE F20 asks for the policy to be derived "from the turn's recorded owner, so a missing context fails closed". Every product path reviewed binds the user (the WebSocket and the cron runner's `user_context`), so this is not exploitable today, but the executor-level check fails open.

**Fix:** use `get_current_user_or_none()` and record `True` (unknown) when it is `None`. Add a unit test.

### F6 (minor): a job cancelled during another job's run still runs once in the same tick

`deeptutor/services/cron/service.py:364` iterates a snapshot (`list(self._jobs.values())`). In the probe, job `a` cancels job `b` from inside its own run, and `b` still runs in the same tick. The probe printed `RAN ['a', 'b']`. The behaviour predates this batch, but the OD-7 cancel repair (AC-20, "the job never runs again") is meant to close it.

**Fix:** before each `_run_job`, skip the job if `job.id not in self._jobs`, or re-read the row. Add a test.

### F7 (minor): a transient owner lookup failure permanently disarms an adult's one-shot job

`deeptutor/services/cron/executor.py` `_owner_has_learning_policy` treats any exception as "has a learning policy". `_run_job` then sets a one-shot's `next_run_at_ms = None` and keeps it as `learning_policy`, and the start-up drop exempts it. A transient read error on `grants` or `users.json` therefore turns an adult's one-shot reminder into a dormant row that never runs, labelled with a reason that is not true. Failing closed is right. Making it permanent, under a misleading label, is not.

**Fix:** use a distinct error such as `owner_unverified` that leaves the one-shot due, so it is retried on the next tick.

### F8 (minor): log field name and deferred evidence

- `entitlements.flag` logs the field `learner_entitlements_enabled` (`deeptutor/app/container.py:376`). §9.1 names it `enabled`. Align one with the other in T16.
- Deviation 12: the "fresh S1 service runs one loop step" part of AC-66 (c2) is asserted only at the ledger level (`claim`, `known_owners`). This is acceptable for B6, but T15/T17 must close it on the real service.
- The §9.1 `copy_purged` row still needs the extra refusal codes and the `delete_required` outcome (T16, already listed as an open issue).

## Deviations

| Deviation | Assessment |
| --- | --- |
| 1. fence-restore does not use the owner port | Justified. The port opens the live store through the migrating ledger, which could create or migrate it. |
| 2. Registration in `deeptutor_cli/main.py` | Justified. That is where every command registers. |
| 3. Store directory resolved without `qualify_storage` | Justified, with symlink checks kept. |
| 4. Extra refusals | Conservative and acceptable. |
| 5. Extra refusal codes | Conservative and acceptable. |
| 6. Pseudonym key read, never created | Conservative and acceptable. |
| 7. Empty sidecar reported `deleted` | Acceptable. SQLite removes an empty `-wal`/`-shm` on close. |
| 8. `deleted` for any listed file that disappeared | Acceptable. |
| 9. Skipped one-shot learner job keeps its row | Acceptable, but see F7. |
| 10. Partner turn composes `cron` as an ordinary owner | Acceptable. |
| 11. AC-9 flag-on case asserted at the real adapter | Acceptable. The adapter is the single gate. |
| 12. AC-66 (c2) loop step at ledger level | Acceptable for B6; see F8. |
| 13. `runtime_settings.py` outside T10's file list | Necessary; the normaliser drops unknown keys. |
| Test edits to pass `owner_policy` | Mechanical, and correct now that the argument is required. |
| Mastery composition test supplies `learning_policy=False` | Mechanical and correct. |
| Ledger test for v3 copies updated | Correct now that fence accepts v3. |

The `_unsafe` ordering in F1 is the one place where a conservative intent produces behaviour the spec forbids.

## Verified as correct

- **T18 ledger.** `purge_copy` and `fence_copy`:
  - open the copy with a direct connection, never through `StudyReviewLedger`;
  - use `secure_delete` in one transaction, with an FK check and rollback;
  - checkpoint a WAL copy with `TRUNCATE`, not by switching the journal mode;
  - leave `application_id`, `user_version`, schema text and journal mode unchanged;
  - erase across every table of the copy's version;
  - close v3 open attempts with `close_basis='fenced'`.

  The read-only inspectors use `immutable=1` or `mode=ro` and create no file.
- **T18 CLI.**
  - Locking: both commands take `study-reviews.lock` with `flock`, matching `StudyReviewService._take_lock`.
  - Copy checks: a pre-upgrade copy must sit beside the live store, a cold backup must be listed in a 0600 inventory with a matching SHA-256, and symlinks and non-cold copies are refused.
  - Identity: the identity source must belong to the home, parse strictly and hold an admin, bootstrap admin included.
  - Evidence: an empty file or a vacuous cross-check requires the operator record, and a wrong-home or wrong-but-empty source with one- and two-member cohorts is refused. The absent-owner guard also covers identity-absent owners.
  - Cold restore: blocked when the inventory entry is missing, when an existing file is marked `delete`, or when an erased owner's Practice backup still exists.
  - Inventory rewrite: atomic (temporary file, fsync, rename, directory fsync).
  - Logging: counts and `owner_hash` only. Tests assert that no raw id or title appears.
- **T10.**
  - The flag is strictly `is True` and defaults to `False`.
  - The adapter applies the learner branch only after the other predicates, and an unreadable store is a denial.
  - `EntitlementStore` covers self-issue, consent, expiry, grantor re-check at use, one live entitlement per scope, a `mode=ro` reader that never creates the file, and no age band.
  - The AC-37 AST scan finds no product caller that passes `work_kind`.
- **T11.**
  - `origin_surface` is accepted only as `"coworker"`, and a top-level `_origin_surface` is overwritten.
  - `compose_enabled_tools` requires `owner_policy` and suppresses `cron` from every branch.
  - The research pipeline uses `unknown()`, and `from_metadata` fails closed.
  - `update_if_present` returns `False` for a deleted row.
  - Learner jobs are skipped with no turn-engine call and their rows kept.

## Verification

Reviewer: the same independent reviewer. Product code and tests were not modified.
Fix range: `9998878676b154427596e3003b641771b365801a..e02d7bac571a7199c039848d99fd025177697557` (one commit, `e02d7ba`). Fixer notes: "### B6 review round 1" in `implementation/S1_IMPLEMENTATION_NOTES.md`.
Date: 2026-11-26.

### Verdict

**F1 and F2 resolved.** One new minor finding (N1), introduced by the F5 fix; it does not block B6.

### F1 (blocker): resolved

`_purge_copy` (`deeptutor_cli/study_review_cmd.py:509-523`) no longer writes anything before evidence is checked.

- A copy whose schema can be read but does not match its generation is now refused as `generation_unknown`, the same code and rule as `fence-restore`. Nothing is marked.
- A copy that cannot be read at all reaches `_unsafe` only when every named account is absent from `source.ids` (otherwise `account_still_current`) and is listed in the verified operator record (otherwise `no_evidence`). `_read_operator_record` validates the record strictly (`owner_id`, `erased_on` not in the future, `verified_by`). Marking the whole coordinated recovery set `delete` once that evidence exists matches OD-5 ("delete the copy or coordinated recovery set if a safe purge cannot be established").
- The later `_unsafe` path (the purge itself fails) still runs only after the full evidence checks.

New tests: `test_an_unreadable_copy_is_not_marked_for_deletion_without_deletion_evidence[current_account, unknown_account]` covers a still-current account with and without a record and an unknown account with no record. Each run is refused with exit 2, and the inventory is byte-identical, with no `delete_marked_at`. The copy and the Practice backups are unchanged. `test_an_unreadable_copy_is_marked_for_deletion_with_a_verified_record_of_an_erased_account` covers the positive case, and `test_a_copy_whose_schema_does_not_match_its_generation_is_refused_not_deleted` covers a v3 file in the pre-upgrade place.

Re-ran the original probe in the scratchpad: a cold backup with `user_version=2`, re-listed, with `pilot-a` and `pilot-b` current.

| Run | Result |
| --- | --- |
| `--account <pilot-b>`, no record | `Refused: account_still_current` |
| `--account nobody`, no record | `Refused: no_evidence` |

The inventory was byte-identical after both runs.

Extra probes on an unreadable copy all returned the stated code with the inventory byte-identical:

| Run | Result |
| --- | --- |
| Erased `pilot-a` with a record, plus current `pilot-c` | `account_still_current` |
| Erased `pilot-a` with a record, plus `nobody` not in the record | `no_evidence` |
| Erased `pilot-a` with no record | `no_evidence` |

### F2 (major): resolved

The fence path now calls `_carry_dispositions` before `_update_inventory` (`:667-674`). Recorded dispositions are kept. A listed non-copy file that no longer exists reads `deleted`. Only the copy's SHA-256 and `fenced_at` change. A member still marked `delete` while it exists cannot reach this point, because `_check_recovery_set` refuses first.

The AC-66 (c2) test now asserts `purged` for the copy, `deleted` for the removed Practice backup of `pilot-a`, and `kept` for `pilot-b`.

Probes:

- Purge, then remove `pilot-a`'s backup, then fence twice. Both fences gave `{copy: purged, -shm: deleted, pilot-a: deleted, pilot-b: kept}`, so a re-run keeps the record unchanged.
- A cold backup that was never purged, fenced with an empty record: every file that still exists stays `kept`.

### Other fixes (F3-F8)

These were checked for regressions only.

- F3: the counts are consistent. The refusal log now carries `accounts=0, named=N`.
- F6: the `_tick` membership check is correct.
- F7: `owner_unverified` re-arms a one-shot 60 s later and survives start-up.
- F8: the field rename is done.
- F4: documented as a runbook step. That is acceptable for a minor finding.
- F5 introduced N1, below.

### New finding

**N1 (minor): the F5 fix removes `cron` from CLI chat turns for the local admin.**

`_owner_has_learning_policy` (`deeptutor/services/session/turns/executor.py:67-78`) now records `learning_policy: True` whenever no user is bound. The web paths bind one: `_install_current_user` binds `local_admin_user()` when auth is off. The CLI path does not. `deeptutor_cli/common.py` `run_turn_and_render` and the `deeptutor chat` REPL call `DeepTutorApp.start_turn` without `set_current_user`/`user_context`, and the REPL explicitly starts the cron service (`deeptutor_cli/chat.py:92-99`) so that CLI turns can use it.

Probe with no bound user: `_owner_has_learning_policy()` returns `True` while `current_learning_policy()` returns `None`. Every CLI turn is therefore recorded as a learning-policy owner, and `OwnerToolPolicy.cron_allowed` drops `cron`. Before the fix the CLI admin had it.

This fails closed, so it is safe, but it is an unintended loss of an existing admin feature. My F5 note was wrong to say every product path binds the user.

**Fix:** bind the local admin (`user_context(local_admin_user())`) at the CLI turn entry points (`run_turn_and_render` and the chat REPL), or in `DeepTutorApp` when no user is bound and the process is the single-user CLI. Keep the executor's fail-closed default. Add a CLI-level test that a CLI turn records `learning_policy: False` for the local admin. The fix can land with T12 or T16.

### Checks

All test runs used `cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && timeout … python -m pytest … -q -p no:cacheprovider`.

| Command | Result |
| --- | --- |
| `tests/cli/test_study_review_cmd.py tests/responsibility/test_study_review_ledger.py tests/multi_user/test_entitlements.py tests/responsibility/test_handoff_access.py tests/services/cron tests/app/test_turn_owner_policy_metadata.py` | 225 passed |
| `tests/agents/chat/test_agent_loop.py tests/agents/question/test_pipeline.py tests/responsibility/test_study_review_native_check.py` | 334 passed |
| Scratchpad probes (F1, F2, mixed-evidence and re-fence cases; not committed) | all passed as described |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | Contracts: 5 kept, 0 broken |
