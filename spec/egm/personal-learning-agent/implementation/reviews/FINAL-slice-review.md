# S1 whole-slice review: "Verified later check"

Reviewer: independent principal engineer, fresh context. I wrote none of this code. Scope: everything since `1e6881c` up to `f9292b7` ("docs(s1): T17 verification record"): 113 files, about 26,600 lines added. I read the code itself: the router, port, service loop, ledger, CLI, container adapter, Practice store, Continue, the web guided page, Due checks and the Practice caption. I also read the plan (FIRST_SLICE.md), the owner's continuation brief, OWNER_DECISIONS, the implementation notes (B4 to B9, BC), every batch review and the T17 record. I changed no product code or tests. One probe test lived only in my scratchpad and was not committed.

## Verdict

**Not yet ready to hand to the operator. The fixes needed are small and none of them touch the core.** The core of the slice is sound, and I found no defect in the parts that carry the integrity guarantees:

- One coordination path per native request (AC-64), across foreground, reconciler, expiry, refusal and restart.
- Revocation intervals and archived workspaces (AC-67).
- The account-wide OD-17 ceiling.
- OD-2 bounded retry.
- OD-5 purge and fence.
- Evidence labelling.
- Default-off flags.
- Layering.

I could not produce a duplicate Practice event, a refused link beside a committed event, or a write after an observed revocation.

The whole-slice view did find two cross-batch defects that the per-batch reviews could not see:

- **F1.** The operator stop (`enabled: false`) does not stop due notices from being released. I reproduced this.
- **F2.** None of the §9.1 structured log fields reach AVEN's own log sinks. I reproduced this too.

Three items from earlier work also stay open and block a fixture-complete handover:

- **F3, G-B7-1 / V6.** The reminder control is shown under `shadow`, which is the canary's setting.
- **F4, D8.** The older cross-device audit fails. I reproduced it.
- **T17 D1 to D4.** X6 is red, AC-16 and AC-57 are partial, and the spec text is unreconciled.

After F1 and F4 are fixed and re-run, and D1 to D4 are closed or waived by the owner, I would hand the slice to the operator for the rehearsal half of G2 (X1, X2, X4 to X8). F2 and F3 must be closed before the canary (X3).

## What I ran (fresh `DEEPTUTOR_HOME`, `-p no:cacheprovider`, timeouts)

| Command | Result |
| --- | --- |
| `pytest` of 14 files together: `tests/responsibility/test_study_review_{native_check,ledger,notices,execution,checks,guidance}.py tests/responsibility/test_handoff_access.py tests/cli/test_study_review_cmd.py tests/multi_user/test_entitlements.py tests/api/test_{practice,continue,learning_offers}.py tests/services/cron/test_cron_service.py tests/app/test_turn_owner_policy_metadata.py` | 622 passed, **1 failed**: `test_notice_and_schedule_logs_carry_identifiers_and_states_only`. It fails only in a combined session (F9). Run alone, `test_study_review_notices.py` has 57 passed |
| `pytest tests/responsibility/test_study_review_native_crash.py` with the X7 set, `test_frontend_contract_export.py`, `test_handoff_compat.py`, `test_integration.py` and `tests/agents/question/test_pipeline.py` | 96 passed (147 s; the process-kill cuts are real `os._exit`/SIGKILL) |
| `pytest tests/agents/chat/test_agent_loop.py`, the four `tests/capabilities/*` files and two `tests/tools/*` files touched by S1 | 271 passed (attended tutoring and tool composition) |
| `python scripts/check_architecture.py`; `timeout 300 lint-imports`; `python scripts/export_frontend_contracts.py --check` | OK; 5 kept, 0 broken; exit 0 |
| `cd web && npx vitest run` with the 8 S1 spec files (guided-review, practice-workflow, due-checks, responsibility-inbox, study-review, companion-conversation, companion-turn, guided-api) | 336 passed |
| `npm run typecheck`, `contracts:check`, `i18n:check`, `architecture:check` | all pass |
| `npm run test:node` | 1623 pass, 1 fail (`chat-idle-recovery`, pre-existing, T17 D1) |
| `PW_CHROMIUM_PATH=/opt/pw-browsers/chromium python scripts/verify_responsibility_slice.py --phase native-check-browser` | exit 0; expected 1, unexpected 0 (26.1 s) |
| same, `--phase study-review-browser` | **fails** at `study-review.audit.ts:130` (`reason: ""` added by B5): T17 D8 reproduced |
| Scratch probe (not committed) using the `loop_env` fixture: schedule with reminder, then `enabled: false` (or `due_notices: "shadow"`), move the clock into the window, one `poll_once()` | notice `deferred -> available` in both cases (F1) |
| Scratch probe: AVEN's `JsonlFormatter`/`ConsoleFormatter` with `ContextFilter` on a `study_review.write_after_revocation` record with `extra` | output has the event name only, with no field (F2) |

The working tree was clean after every run.

## Cross-batch checks with no finding

- **Router, port, loop and ledger.** The router does tx1 under `_write` = `actor(write=True)` and has no await before the commit. It answers 503 without the store lock, calls `_crash("after_tx1")`, then `port.record`. The port takes the key in its worker thread, re-reads the link, rebuilds the payload from the row only (`CheckOp.from_frozen(link)`), rechecks the account, membership and digest (version first, then digest), persists `access_checked_at`, writes, and commits tx2 under the key. Refusal paths read the event under the key in the bookkeeping scope before `refuse_outcome`, and any `AccessError` there is transient. The reconciler uses `record` for a live review and `settle` for an expired one. `retire_expired()` is called with no callback. **AC-64 holds for every product entry point.** The one exception is the dead ledger callback in F5.
- **AC-67.** `actor` refuses an archived scope. `_observe_actor` closes an interval only when the actor's checks started after `observed_at`. `_member_state` returns unknown while an interval is open, so the reconciler waits for the restoration to be observed. The bookkeeping scope carries no authority. Continue, notices and guided all go through `_actor`, so an archived workspace gets a 404. Real `NativeResponsibilityAccess.current` yields a scope with `.archived`, matching the fake used in the route tests. With `write=True` it denies an archived workspace, so the reconciler refuses `access_lost` after the event lookup.
- **OD-17.** `_reserved_tokens` sums by `owner_id` across workspaces with `reserved_at > now - 86400`, counting held reservations. Retirement keeps `study_review_items` rows (`retired_at`), so retired reviews still count. The check order is `lost`, then `duplicate`, then `budget_exhausted`, in one transaction. Only usage from this store is metered, so attended tutoring stays outside the ceiling.
- **OD-2.** Requeue happens below three attempts, followed by `failed/provider_unavailable`, then a learner `retry` in a new cycle. A stop or a denial bars a new attempt. The copy speaks only of AVEN's own state (`studyReview.notice.*`). The BC deviation 1 attempt row is pinned by assertions (T17 D4(1) is still open).
- **OD-5.** `purge-copy` implements "authoritative deletion evidence" exactly as §5.3 step 3 defines it: identity absence, a non-vacuous cross-check, a non-empty `users.json` and no live rows. Otherwise it needs the operator record. It opens copies directly and never through the migrating ledger, takes the store lock, and refuses before any write. `fence-restore` reapplies identity-absent and operator-named owners and blocks while a listed `delete` file, or the paired Practice backup of an erased owner, still exists. The erasure sweep keeps the two-observation rule and the 10 % suspension.
- **Evidence semantics.** `origin_record` is built once at tx1 with `aid = none_offered`, `reference_access = retrievable`, `exposure = reviewed_reference` and `delay_s`, and the schema enforces it with `CHECK` constraints. Objective ratings come from `check_answer` only (`objective_rating`, never above `good`), and Practice re-checks them. A prose rating is `self_report = true`, given after the reference is shown. The HTTP Practice route drops a client `origin` (AC-29, read). The caption never says "unaided" (but see F8). `preceded_by_native` is computed at tx1 from strict Practice reads.
- **Privacy and scope.** The §9.1 fields are identifiers, states and counts, and `owner_hash` is keyed. In `due`, the guided view and Continue null the title, source and reference, and the client scrubs them again. Notices and checks stay inside their workspace (AC-31, read). Operator routes are admin-only and suppress small cells.
- **Flags.** `native_check` defaults to `False` and `due_notices` to `"shadow"`. `learner_entitlements_enabled` must be `is True` and logs `entitlements.flag`. No product caller passes `work_kind`. `origin_surface` can only subtract `cron`.
- **Earlier clients.** The guided projection defaults the new fields. The availability `reason` is additive. A practice `check`/`rate` without `command_id` is 422, which affects only a pre-S1 client talking to a native-check pilot.

## Findings

### F1 (major): the operator stop and the shadow lever do not stop notice release

`StudyReviewService.poll_once` (`deeptutor/app/study_review.py`, the `release` step) calls `ledger.release_due_notices` on every poll whenever a profile or the store file exists. It ignores `profile.enabled`, `profile.active()` and `due_notices`, and `StudyReviewLedger.release_due_notices` / `_release_one` read no profile. My probe showed a deferred notice going to `available` after `enabled: false` and after `due_notices: "shadow"`. The learner then sees it in Due checks, because the read actor still admits a listed member, but cannot submit it (the write actor refuses). There are two more paths of the same kind:

- `GET /notices` writes `suppress_notices(..., "stale")` under a read actor, so it also writes during a stop.
- `release` runs before `suppress` in the same poll, so the notice of a member denied in that poll can be released (taking the day's cap and counting in the "available" denominator) and then suppressed.

This contradicts FIRST_SLICE.md §8.4 (`enabled: false`: notices "Not released, not suppressed") and §11.2 step 3 ("Stop every write"). The `enabled: false` control is the stop used for every hard integrity stop in D-6.

The §11.2 step 1 text ("existing notices stay as they are") and the notice-open rule ("reminders return to shadow") also suggest that `shadow` should not release already-deferred notices. The owner should confirm that reading.

No AC case covers notices under a stop: AC-39 covers pending links only.

**Fix:** release only when `profile and profile.enabled` (and, if the owner confirms, only when `due_notices == "visible"`). Run `release` after `suppress`. Skip the stale write in `GET /notices` unless the profile is active. Add loop tests for both levers.

### F2 (major): §9.1 structured fields never reach AVEN's logs

Every S1 event logs its fields through `extra=` (§9.1 says "Logged with `extra={"event": name, …}`"). AVEN's configured formatters (`deeptutor/logging/formatters.py`: `JsonlFormatter` and `ConsoleFormatter`) emit only the timestamp, level, logger, message and `context` (the seven `LOG_CONTEXT_FIELDS`). The message is the bare event name, so in the deployment `write_after_revocation`, `native_integrity`, `native_pending_age`, `erasure_suspended`, `budget_exhausted`, `erased` and `copy_purged` arrive with no `owner_hash`, key, age, cause, counts or dispositions. The T17 rehearsal shows this for the CLI: stderr has `INFO deeptutor_cli.study_review_cmd - study_review.copy_purged` with no counts, and the counts appear only on stdout.

Every test asserts through `caplog` record attributes, so none can see the gap. Alerts that key on the event name and level still fire. The investigation evidence the D-6 hard stops require ("preserve evidence, investigate") and the OD-5 "log counts and disposition" are not in the log.

**Fix:** have the managed formatters add an allow-listed set of `extra` keys when `record.event` is set. Use an allow-list per event (the §9.1 columns), never "all extras", so content can never leak. Add one test through `configure_logging` with a captured stream. This is a gate before the canary.

### F3 (major, carried: G-B7-1, now a spec non-conformance): the reminder control is shown under `due_notices: "shadow"`

FIRST_SLICE.md §2.3 V6 says "The remind control is not shown" under shadow. `GuidedSchedule.tsx` always renders it, the server refuses a ticked reminder with 409, and the page unticks the box and asks the learner to schedule again. The canary (§11.3 step 2) and the 7-day consented shadow both run with `shadow`. The T17 coverage table marks the journey cases as passing, but V6 is not met as specified.

**Fix:** add `can_remind` (or `due_notices`) to `StudyReviewGuidedView` and hide the control when reminders are unavailable. Alternatively, the owner records acceptance of the visible-but-recoverable refusal for the canary. This is a gate before X3.

### F4 (major, carried: D8, reproduced): the earlier slice's cross-device browser acceptance is unverified on this candidate

`web/tests/e2e/study-review.audit.ts:130` expects availability to equal `{enabled: true, can_prepare: true}`. The server now adds `reason: ""`. The audit stops there, so the Continue restore across signed-in browsers and the Coworker panel journey (attended surfaces this slice changed: Continue, `ChatStateAdapter`, `origin_surface`) never run on this candidate. This is the only browser evidence that earlier clients and attended flows are still compatible.

**Fix:** change the assertion to `toMatchObject` or include `reason: ""`, then re-run `--phase study-review-browser` (and `--phase companion-browser`) before handover.

### F5 (minor): a second resolution path survives in the ledger, and the AC-15 evidence cites it

`StudyReviewLedger.retire_expired(*, native_event=None)` can still settle pending links outside the per-key path (refuse when the callback returns `None`). No product code passes it (`grep native_event=` finds only `test_study_review_notices.py`), but it is a latent AC-64 bypass. T17's AC-15 row cites `test_expiry_deletes_review_state_resolves_pending_links_and_keeps_recorded_ones`, which exercises exactly this callback. The product path is covered by `test_loop_an_expired_review_with_no_event_is_refused_source_unavailable_and_scrubbed` and `test_loop_expiry_passes_no_callback_so_an_expired_link_stays_pending_for_the_resolver`, which pass.

**Fix:** re-cite AC-15 to the loop tests. Remove the parameter, or make it raise outside tests, and move those ledger tests to the reconciler path.

### F6 (minor): the guided page never refreshes a pending outcome

When the foreground write returns `transient`, the link stays `pending` and the page shows "Saving to Practice…". The reconciler records it within about 10 to 12 s, but `GuidedReviewPage` has no poll for `outcome.state === 'pending'` (it only looks up stored commands). The learner sees "Saving…" until a reload. The page is truthful (it never claims recorded) but stale, and §2.4 says "then the true outcome".

**Fix:** a bounded refetch every 2 to 5 s while the outcome is pending.

### F7 (minor): the notice "opens" metric can under-count

`opened` is recorded only by the Due checks row (B8 deviation 3). Opening the check from Continue or a link, then submitting, acknowledges the notice with no reason (`_settle_notice_on_check`). The D-6 rule ("fewer than 20 % of at least 20 available notices opened → back to shadow") could trip on delivery that actually worked.

**Fix:** before the visible-accrual phase, define the operator summary's open numerator: `acknowledged` for any reason, or `opened` plus checked. Alternatively, give the guided view the notice id so the check view can acknowledge `opened`, as §8.7 says. Record the choice in the D-6 measurement definitions.

### F8 (minor, carried): the Practice caption states "12 h after review" whatever the real delay

`practice.lastReview.*` is fixed text, but `origin.delay_s` is the real lag. A check taken two days late is captioned "12 h after review" on the learner's own evidence record.

**Fix:** "at least 12 h after review", or the hours from `delay_s`. This needs the owner's copy decision, which is already open.

### F9 (minor): one test depends on run order

`test_notice_and_schedule_logs_carry_identifiers_and_states_only` fails when its file runs in one session with the other S1 files: a `ContextFilter` installed by another module adds `log_context` to records. It passes alone, and T17 ran files in groups, so the failure was not seen.

**Fix:** ignore the framework attributes (`log_context`) in the allow-list comparison.

### F10 (nit): the revocation oracle and `verify` scan only the newest 200 links

`revocation_check` and `verify_outcome_links` read `outcome_links(200)` ordered by `created_at DESC`. A long-pending link reconciled late, whose `created_at` falls outside the newest 200, is not compared. This is harmless at pilot scale (target 30 checks) but should be noted in the runbook ("verify with `limit=1000`").

## Is the T17 coverage table truthful? (spot check)

I read the cited tests for AC-1, AC-2, AC-15, AC-25, AC-26, AC-29, AC-31, AC-49 (route), AC-63, AC-64 (loop expiry, both orderings), AC-65 (ledger) and AC-67 (archived, route and Continue). They assert what the table says, with three qualifications:

- AC-15's citation is the bypass path (F5). Product-path tests exist.
- AC-67's archived-workspace route rows use the fake access object. The real adapter's archive predicate is the same predicate, which I read, but no route test drives it with the real adapter. This is the same limit as T17 D7.
- The journey rows (AC-1, AC-13) do not cover V6 (F3).

T17's two partial verdicts (AC-16, AC-57) are accurate. Its D1 (test:node) and D8 reproduce exactly. I found no case marked pass whose cited test fails or asserts something else.

## Release gates

**Before handing the candidate to the operator (fixture gates X1, X2, X6, all on one re-tagged candidate):**

1. Fix F1 and add its tests (notice release gated on `enabled`, the shadow decision, release after suppress, no stale write during a stop).
2. Fix F4 and re-run `study-review-browser` (and the X2 pair) on the new candidate.
3. Close T17 D2 (an end-to-end AC-57 test, or the architect restates "one primary") and D3 (assert that Practice is untouched for the holdout), or have the owner accept both as partial.
4. Close T17 D4: the owner decides "no new provider attempt" for AC-48 (b) or schedules the ledger transition, and the §9.1 `copy_purged` row and the §8.7 acknowledge text are edited.
5. Close T17 D1: fix the three pre-existing web suites, or have the owner record an X6 waiver naming them.
6. Re-cite AC-15 (F5) and fix F9 so a single combined pytest run is green.
7. Re-run every row of T17 §4 and §5 on the new candidate revision. Any product change after `a80342c` invalidates the earlier rows.

**Before the canary (X3):**

8. Fix F2 so the §9.1 fields reach the configured log sink (allow-listed), and verify it on the approved host.
9. Resolve G-B7-1 / V6 (F3): hide the reminder control under shadow, or have the owner record acceptance.
10. Operator gates, unchanged from T17 §9:
    - E8 baseline on the build host.
    - E9: the qualified Linux host and the cold-backup runbook, including the manual inventory, `purge-copy` within the erasure window, `fence-restore` after every restore, and the B6 F4 manual inventory recovery.
    - E10: adult attestation for every member.
    - E6: the cron inventory before OD-7 changes behaviour.
    - X4 repeated on the real host.
    - X8: the journal-mode probe on the pilot file.
    - The canary itself (one attested adult, native checks on, reminders in shadow, live provider reaches `ready`, original Practice event and provenance recorded).

**Before the measured cohort (§11.3 step 3, after X3 and X9):**

11. X9, the pilot opening record: operator, deployment, exact revision, dates, and the stop and restore runbook.
12. Define the open metric (F7) and decide the caption wording (F8) before visible accrual.
13. The remaining owner items from T17 §9.5: the paired Practice backup disposition, B5 m2 (exposure flag or accepted limit), B3 m3, the German register and `companion.scheduleLocation`.

The evidence classes stay separate as T17 kept them. Everything above is implementation status or fixture evidence. Nothing here stands in for the live canary or the measured pilot.

## Verification

Fix commit `a92819f` (range `5fda35f..a92819f`). Scope: the four major findings F1 to F4. Run on that tree with a fresh `DEEPTUTOR_HOME` and `-p no:cacheprovider`.

### Findings

- **F1: resolved.** `poll_once` now runs `suppress` and then `release`. `_release_for_profile` does nothing when there is no profile or `enabled` is false. Under `due_notices: "shadow"` it calls `release_due_notices(..., notices=False)`, which skips the notice loop and still settles shadow rows. This matches §8.4 ("not released, not suppressed"), §11.2 step 1 ("existing notices stay as they are") and the §11 lever table ("`shadow` records shadow rows only"). `GET /notices` writes the `stale` suppression only when `profile.enabled`. `service.actor` never yields a `None` profile, so the attribute read is safe. The product has one caller of `release_due_notices`. The four new tests assert:
  - a stop leaves a due notice `deferred`, and re-enabling releases it;
  - shadow keeps the deferred notice and settles a shadow row to `would_release`;
  - a member denied in the poll ends `suppressed/access_lost` with no `available_day`;
  - the route makes no stale write during a stop.

  The fixer took the stricter shadow reading, so deferred notices are not released. That fits the spec text, and the one-line switch is documented for the owner.
- **F2: resolved.** `deeptutor/logging/events.py` holds a per-event allow-list that covers every §9.1 row, plus fields the code really logs (`outcome`, `schema`, `named`, `owner_hashes`, `dispositions`, and `reason` on `availability`). I checked the `copy_purged` extras in `deeptutor_cli/study_review_cmd.py`: they are counts, codes and keyed hashes, with no account IDs. `JsonlFormatter` adds `event` and `fields`, and `ConsoleFormatter` appends `key=value`. Unlisted events and keys are dropped. Three tests cover this:
  - `test_managed_sinks_carry_the_allow_listed_fields_of_a_structured_event` goes through `configure_logging` with a captured console stream and the JSONL file. It shows that a non-listed `answer` extra is not written.
  - A guard test requires an allow-list for every `study_review.*` and `entitlements.*` event literal.

  Verification on the approved host is still an operator item (release gate 8).
- **F3: resolved (G-B7-1 closed in code).** `StudyReviewGuidedView.can_remind = profile.due_notices == "visible"`. The web projection reads a missing field as `false`. `ScheduleStep` renders no checkbox or hours when `remindable` is false and never sends `remind` then. `ScheduledView.canRemind` also requires `can_remind`. The contracts are regenerated (`contracts:check` passes). The new vitest V6 case asserts that there is no checkbox, that the POST carries no `remind`, and that the scheduled view offers no re-enable.
- **F4: resolved.** Line 130 uses `toMatchObject`. The second stale assertion, at line 270, now expects four "Show answer" buttons. This is correct under AC-10, because the last question is held back from a private result. My re-run of `PW_CHROMIUM_PATH=/opt/pw-browsers/chromium python scripts/verify_responsibility_slice.py --phase study-review-browser` passed: Playwright `expected 1, unexpected 0, flaky 0`, 37.7 s, exit 0. I did not re-run `companion-browser`. The fixer records its failure at `companion.audit.ts:1026` (German, 200 % zoom) as reproducing on the pre-S1 commit `1e6881c` (record D9). I accept that as an owner item, not an S1 regression.

The minor findings were outside this verification's scope. I spot-checked one: the F6 rebuttal is correct, because `GuidedReviewPage` calls `useStudyReviewRead(..., 5_000)`, which polls.

### Commands

- `pytest tests/logging tests/responsibility/test_study_review_notices.py tests/responsibility/test_study_review_native_check.py tests/responsibility/test_study_review_execution.py`: 314 passed.
- `pytest` on `test_study_review_checks.py`, `_guidance.py`, `_ledger.py`, `_source.py` and `_learning_source.py`: 188 passed.
- `python scripts/check_architecture.py`: "Architecture boundaries: OK".
- `lint-imports`: 5 kept, 0 broken.
- Web: `npx vitest run tests/guided-review.spec.tsx tests/study-review-guided-api.spec.ts`: 39 passed.
- `npm run check:fast`: contracts, architecture and typecheck pass. `test:node` fails 1 (the known `chat-idle-recovery`, D1). `test:unit` fails 8 (`explainer-workspace-delivery` 6 and `handoff-effect-replay` 2, the known D1 set); 2030 pass. `lint` gives 0 errors and `i18n:check` passes.
- `study-review-browser` passes, as above.

### New observations (minor, not blocking)

- **N1:** no backend test asserts the server value of `can_remind` for `visible` against `shadow`. Only web fixtures carry it. A one-line route assertion would pin V6 at the API.
- **N2:** `ConsoleFormatter` writes string values unquoted, so a value containing a space, such as `copy_path`, is ambiguous on the console line. The JSONL sink is exact, so this is cosmetic.

### Verdict

F1 to F4 are resolved. Release gates 1, 2, 8 (in code) and 9 are met on this candidate. The remaining gates are unchanged.
