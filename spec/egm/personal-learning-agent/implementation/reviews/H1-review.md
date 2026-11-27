# H1 review: current authority at every native write, one settlement path, AC-48 (b) blocked claim

| Field | Value |
| --- | --- |
| Batch | H1. Implements the hardening brief's "Current authority at every new native write", the first paragraph of "One settlement path and complete restore evidence", and Resolve item 2 (AC-48 (b)) |
| Range | `27d4e50..b9bd8b2` (one commit, `b9bd8b2`) |
| Reviewer | Independent goldfish reviewer with fresh context. I did not write this batch. |
| Date | 2026-11-27 |
| Verdict | **approve-with-changes.** No blockers. One major finding (the learning-policy cause across a process kill has a wrong diagnosis and is missing coverage) and four minor findings. The product guarantees the brief asks for hold in code and in tests. |

## Scope check

- Ten files changed. Three are product files: `app/study_review_checks.py`, `app/study_review.py` and `services/responsibility/study_review_ledger.py`. Five are test or fixture files. The other two are the contract (`spec/backend/api-responsibilities.md`) and the notes. There are no web, router, schema or contract-export changes. `export_frontend_contracts.py --check` passes. There are no drive-by refactors, and no secrets, `.env` or `data/` files.
- The per-request coordination owner (the per-key resolver in `resolve_sync`) is kept. So is the frozen command (`CheckOp.from_frozen(link)`). Flags and scope limits are unchanged.

## Conformance with the brief and FIRST_SLICE (§6.9 step 7, §8.1, §8.2, AC-15, AC-48 (b), AC-68 to AC-71)

| Obligation | Where | Assessment |
| --- | --- | --- |
| A final admission after the read or replay and the source validation, before every new Practice transaction, version retries included | `_practice_review` calls `_admit` at the top of every loop iteration (`study_review_checks.py:714-720`). `_fresh_item` re-reads the version and digest after each `ReviewConflict` (`:731-741`). `store.review` is called in exactly one place (`:722`). | Met. An admission cannot carry over from a rolled-back transaction. |
| Current account, workspace, pilot and source | `_authority` (`:662`) makes a fresh `current_account(write=True)` call and runs `_member_state`, which reads a fresh profile, applies the age check and returns `None` while an interval is open. The source comes from `_fresh_item`, immediately before. | Met. This matches the "after the link read and source validation" pause point in AC-68. |
| Ordered against observed revocation, with the persisted witness | The mark and the confirm run under `_intervals_mutex` and compare a per-member opened-interval count (`study_review.py:333-351`). `_observe_members` now reads `observed_at` under the same mutex (`:769-771`). The witness is persisted between the mark and the confirm. | Met. An observation before the mark denies. An observation between the mark and the confirm stops the write. A witness can never be later than an observation that lands after it, so the `observed_at < checked` oracle stays silent for admitted writes. Comparing counts instead of times removes the equal-clock blind spot. This is deviation 1, and it is justified. |
| Transient leaves the link pending; a definite denial goes through the keyed refusal path with the event read first | `_admit` returns `_Refuse("access_lost")` only from `_authority` (definite codes, or a member that is removed or age-refused). `_under_key` then calls `_refuse`, which runs `read_event` before `refuse_outcome`. Everything else returns `transient`. | Met. Deviation 2 re-decides a stopped admission from current state. It is conservative and justified. |
| Narrow gate | The mutex covers only in-memory dictionaries and the clock. Account, profile, ledger and Practice I/O run outside it. | Met. `test_loop_the_admission_gate_holds_no_mutex_across_reads_or_writes` asserts this for each kind of I/O. |
| A replay keeps the commit's witness | The replay in `_write_in_scope` makes no admission. `_commit` passes no `access_checked_at`, and `record_outcome` never overwrites a persisted value. | Met (AC-69 (c) test). |
| Remove the expiry callback; settlement stays with the port; a lock wait stays transient | `retire_expired(self)` has no callback. `_expired_pending_links` and `_valid_native_event` are removed. The loop calls `ledger.retire_expired` (`study_review.py:833-837`). `_reconcile_one` settles expired links through `port.settle`. | Met. An AST guard confirms that only `record_outcome` and `refuse_outcome` call `_settle_link`, and that only the port calls those two. |
| AC-48 (b) | The source check comes before every `_reserve` in `_work_body` (`:1284`, `:1310`, `:1326`). A definitive withdrawal (`withdrawn`, or a changed digest) closes the attempt `fenced` and the revision `blocked/access_changed` with no result. `blocked` is unclaimable, and `retry` returns 404 while the source is withdrawn. The executor summary adds four fields keyed on reservations. | Met. Stop, denial, bounded retry and OD-17 are unchanged, and their tests pass. The summary distinguishes a claim with no dispatch from a provider attempt, and settled from held reserved output tokens. Cells under 5 are suppressed like every other cell. |
| Contract updated in the same change | `api-responsibilities.md` S1 section. I re-checked the line references against `b9bd8b2` (`_write_in_scope :634`, `_authority :662`, `_admit :680`, `_practice_review :714`, `_commit :759`, `_refuse :845`, `_admission_mark :333`, `_finish :1201`, `operator_counts :2381`, `retire_expired :2977`), and they are correct. | Met, apart from minor finding m1. |

### Correctness probes (by reading the code)

- **Race between the loop and a request.** `_observe_members` takes only `_intervals_mutex`. A resolver takes its key lock and then, briefly, the mutex. Nothing takes them in the opposite order, so neither can deadlock.
- **The nested `current_account`.** `_authority` opens a second `current_account(write=True)` inside the outer scope of `_under_key`. `user_context`, `data_activity` and `workspace_context` nest safely: the real adapter passes the process-kill runs with disabled-account and archived-workspace causes.
- **A stopped admission leaves its witness.** When the confirm fails, the witness taken at the mark stays on the pending link and, after a refusal, on the refused link. It always precedes the observation, so the oracle stays silent. The next admission overwrites it, and §6.9 step 7 allows this ("no write starts").
- **`ReviewConflict` with an event under the key.** This would replace the commit's witness with the current admission's. It cannot happen while the key and the single-process store lock are held, because the event read just before would have found the event.
- **Process death and restart.** Intervals and `_opened` live in memory only, which is the documented S1 limit. The cross-restart half is covered by the persisted witness and the harness.

## Commands and results (run on `b9bd8b2`, fresh `DEEPTUTOR_HOME` each time)

| Command | Result |
| --- | --- |
| `pytest tests/responsibility/test_study_review_native_check.py test_study_review_execution.py test_study_review_notices.py test_study_review_ledger.py test_study_review_checks.py -q -p no:cacheprovider` | **449 passed** (40 s). Includes every AC-64 and AC-67 interleaving and the new AC-68, AC-69, AC-71 and AC-15 loop tests. |
| `pytest tests/responsibility/test_study_review_native_crash.py -rA` (Linux, real process kill) | **17 passed** (218 s). Every existing AC-3P and AC-64 cut, plus all 9 new AC-70 cases. This closes the notes' gap that the full file was not re-run after the learning-policy cases were removed. |
| `pytest test_study_review_guidance.py test_study_review_source.py test_study_review_learning_source.py test_study_review_live.py tests/cli/test_study_review_cmd.py tests/api/test_continue.py tests/logging` | **113 passed, 1 skipped** |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | `Contracts: 5 kept, 0 broken.` |
| `python scripts/export_frontend_contracts.py --check` | exit 0 |
| `ruff check` on the touched Python files | All checks passed |
| `ruff format --check` on the touched files | 3 files differ, all in pre-existing lines that H1 did not touch (`study_review.py` instruction constants, `evaluation_app.py:1929`, `test_study_review_native_crash.py:550`). This is not an H1 regression. |
| Web | No web file changed, so `check:fast` is not required and was not run. |

## Findings

### M1 (major): the learning-policy cause is "not expressible across a process kill" because of a fixture bug, not a harness limit

- **Files:** `tests/responsibility/test_study_review_native_crash.py` (`Run.set_learning_policy`, `revoke`, `REVOCATIONS`); notes, H1 "AC-70 causes on Linux"; contract paragraph "That harness covers ... three causes".
- **Problem:** `revoke("learning_policy")` writes `{"age_band": "adult"}` to the grant file. `grants.validate_grant` rejects that policy: `age_band` must be one of `6-8`, `9-12` or `13-15`, `locked_persona` must be `teacher`, and the capability and surface lists must not be empty. `_read_grant` turns the rejection into `GrantStorageError("... is invalid")`, and `current_account` maps that error to `AccessError("native_source_unavailable")`. That code is a transient, unknown result, never a definite denial. So the live loop correctly opened no interval. The fixture's startup also most likely failed on the same unreadable grant (exit 3). The notes and the contract record the cause as something this fixture cannot express. The real reason is that the fixture seeded an invalid policy.
- **Evidence:** `python -c "from deeptutor.multi_user import grants; grants.validate_grant(grants.normalize_grant('u1', {'learning_policy': {'age_band':'adult'}}))"` raises `learning_policy.age_band must be one of: 13-15, 6-8, 9-12`. See also `deeptutor/multi_user/grants.py:24-25`, `:270-276` and `:359-386`, and `deeptutor/app/container.py:230-243`.
- **Impact:** AC-70 names the learning policy as one of the four causes. The brief asks for each cause the fixture can express, and the batch obligations ask for any cause that cannot be expressed to be recorded. Because the policy was invalid, no test anywhere exercises the real adapter's learning-policy denial at the final admission. The in-process `[account_disabled_or_learning_policy]` case uses the fake adapter's `deny`. The wrong cause is now in the notes and the contract. The behaviour seen (an invalid grant is transient) is correct and conservative, so no product guarantee is broken.
- **Fix:** seed a valid policy in `set_learning_policy`, for example `{"age_band": "13-15", "locked_persona": "teacher", "allowed_capabilities": [...], "default_capability": ..., "allowed_surfaces": ["chat"]}` taken from an existing valid grant fixture. Then add `learning_policy` to `REVOCATIONS`. If the app still cannot start under a valid policy, record that exact reason instead. Correct the diagnosis in the notes, the contract and the H6/T23 open item. A valid policy would also make the in-process `account_disabled_or_learning_policy` id more than a label.

### m1 (minor): the meaning of `fenced` in the docstring and contract does not match deviation 3

- **Files:** `study_review_ledger.py` (`finish` docstring: "`fenced` for a claim closed before any provider work because the source was withdrawn"); `api-responsibilities.md` AC-48 (b) paragraph; FIRST_SLICE §8.2 ("an honest basis that says no provider work happened").
- **Problem:** Deviation 3 closes as `fenced` every definitive withdrawal, including one detected at the verification-stage or final `_pinned_source`, after a draft dispatch whose reservation was settled. The executor split is still honest, because that attempt counts as a provider attempt through its reservation. But the docstring and contract say `fenced` means no provider work took place. The ineligibility fence also writes `fenced` mid-work.
- **Fix:** say that `fenced` means AVEN closed the claim without completing it, and that provider work is shown only by reservations (`provider_attempts`). Bring the §8.2 wording into line at the next spec edit (H6 at the latest).

### m2 (minor): AC-69 (a) does not cover the reconciler variant or the age-refusal cause

- **File:** `tests/responsibility/test_study_review_native_check.py` (`test_route_a_revocation_after_the_first_version_rollback_stops_the_retry`).
- **Problem:** AC-69 is defined "as AC-68", and AC-68 runs the foreground writer and, separately, the reconciler. The AC-69 (a) test runs only the foreground route, with three causes (removed, denied, archived). There is no loop or reconciler variant, and no `age_refused` case. The code path is shared, so the risk is low, but the acceptance row is not fully covered.
- **Fix:** add a loop variant with `after_version_rollback` and `key_wait_seconds = 0`, as in the AC-68 loop test, and add `_age_refuse` to the parameters.

### m3 (minor): AC-70 case (3) proves "after the restoration" through the synthetic-clock gate, not through the admission

- **File:** `test_access_restored_after_a_restart_lets_the_original_write_follow_the_restoration`.
- **Problem:** The link is kept younger than the reconciler's minimum (`-3600`) until `restored = time.time()` has been taken. Only then does the clock move to `+30`. So no write can be attempted inside the interval, and `access_checked_at > restored` follows from the test's own gating whatever the admission does. The "no write inside an observed interval" half of AC-70 across a restart rests on case (1), the refusal, which is acceptable. Case (3) adds little beyond showing that one write records after re-listing.
- **Fix:** compare against the logged `access_restored_observed.restored_at` and assert that no witness was persisted while the interval was open, or state in the docstring that case (3) checks only the order after restoration and that case (1) carries the interval guarantee.

### m4 (minor): the coverage that rejected malformed native events at expiry now rests on the port alone

- **Files:** `test_study_review_notices.py`, where the parametrized `test_a_malformed_native_event_leaves_its_link_pending...` was removed. The product-path replacement covers only `{"rating": "bogus"}`.
- **Problem:** The removed cases (a non-numeric or infinite `native_due_at`, a non-dict event) are now rejected only by `PracticeCheckPort.event_view` (`study_review_checks.py:388-405`). `record_outcome` checks the type of `native_due_at` but accepts `inf`. No product guarantee is broken, because the port rejects every malformed event, but the expiry-path regression net is thinner.
- **Fix:** parametrize `test_loop_an_expired_link_stays_pending_while_its_event_cannot_be_read` with an infinite and a string `due_at` event, or point to the existing `event_view` unit tests in the notes.

## Deviations

1. **Mark and confirm compare an opened-interval count, and `observed_at` is read under the mutex.** Justified. It is strictly stronger than comparing times.
2. **A stopped admission is decided again.** Justified. It never refuses a link that a later legitimate write could record, and it starts no write.
3. **Every definitive withdrawal closes `fenced`.** Acceptable. `finished` would be less honest. The documentation does not match yet (m1).
4. **The executor split is keyed on reservations.** Justified, and it matches §9.3 and H0 m6. The summary does not claim to know the cause.
5. **The fixture prints INFO records from the study-review logger.** Acceptable and test-only. The format is `%(levelname)s %(message)s`, so no `extra` fields and no learner content are printed.
6. **The learning policy is not covered across a process kill.** Not justified as written. See M1.

## Open issues carried

- M1 must be fixed or re-recorded before the T23 evidence is cited.
- The notes' H6/T23 item "re-run the full process-kill file" is partly answered by this review's run on `b9bd8b2` (17 passed). It still has to be repeated on the final candidate.
- Durable authority observations across restarts stay deferred to S2, as documented.

## Verification

Reviewer re-check of the fix commit `b03bc74` (range `708f811..b03bc74`) against the findings above. No product code, tests or spec were changed during this check.

### M1: resolved

- I confirmed the corrected diagnosis myself. `grants.validate_grant` rejects `{"age_band": "adult"}` with "learning_policy.age_band must be one of: 13-15, 6-8, 9-12". It accepts the new `LEARNING_POLICY` (`age_band 13-15`, `locked_persona teacher`, `allowed_capabilities ["chat"]`, `default_capability chat`, `allowed_surfaces ["chat"]`); normalisation only fills in `reading` defaults. With a readable grant, `current_account` (`deeptutor/app/container.py:229-234`) raises `access_denied` for a non-null `learning_policy` while entitlements are off. That is a definite denial, not the transient `native_source_unavailable`.
- `test_study_review_native_crash.py` now seeds `LEARNING_POLICY`, and `restore("learning_policy")` sets the policy back to `None`. `learning_policy` appears in `REVOCATIONS` and in the after-tx1 parametrize list, which also asserts `study_review.revocation_observed`. Case (1) asserts `refused/access_lost` with no event, so a transient read could not make it pass. Case (2) asserts a late `recorded` with the witness before the cause. All three AC-70 cases therefore exercise the real adapter's policy denial across a real process kill. The app starts under the valid policy.
- The diagnosis is now correct in the module docstring, in the AC-70 row and paragraph of the H1 notes, in the struck-through open item, in the H6/T23 item (four causes on Linux; OD-22 age refusal in-process only), and in `spec/backend/api-responsibilities.md`. The contract now has four causes and says that an invalid policy is a transient `GrantStorageError`.

### Minor findings

- **m1, resolved.** The `finish` docstring, the AC-48 (b) contract paragraph and FIRST_SLICE §8.2 now say that `fenced` means AVEN closed the claim without completing it, and that provider work shows only through reservations. The only product-code diff in the round is this docstring.
- **m2, resolved.** A reconciler variant was added (`after_version_rollback` pause, `key_wait_seconds = 0`, one conflict). It asserts a single witness, a single Practice transaction and `refused/access_lost` with the first witness. Both AC-69 (a) tests now run `[removed, denied, archived, age_refused]`.
- **m3, resolved.** I accept the documented scope: the case (3) docstring says it checks only the order after restoration, and that case (1) carries the interval guarantee. The new real assertion that `access_checked_at is None` while the cause holds is correct.
- **m4, resolved.** The expiry test is parametrized on the product path with nine shapes: unreadable, bogus rating, no outcome, outcome not a dict, string, infinite and NaN `due_at`, string `correct`, and event not a dict.

### New problems

None found. The test changes are limited to the fixture and test files, and the spec edits are limited to the paragraphs the findings named. No web file changed.

### Gates run (fresh `DEEPTUTOR_HOME` each run)

- `pytest tests/responsibility/test_study_review_native_crash.py -rA` (Linux, real process kill): **20 passed** in 266 s, including `[learning_policy]` for after-tx1, live-loop-late and restored-after-restart.
- `pytest test_study_review_native_check.py test_study_review_execution.py test_study_review_notices.py test_study_review_ledger.py test_study_review_checks.py`: **461 passed**.
- `python scripts/check_architecture.py`: `Architecture boundaries: OK`. `timeout 300 lint-imports`: `Contracts: 5 kept, 0 broken.`
- Web `check:fast` was not run, because no web file changed.

**Verdict:** all findings are resolved, and H1 is approved. The H6/T23 re-run of the full process-kill file on the final candidate is still open, as the notes record.
