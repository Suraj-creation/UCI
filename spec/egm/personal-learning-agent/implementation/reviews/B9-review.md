# B9 review: crash harness, e2e audit and backend/web contracts (T15, T16)

Reviewer: independent goldfish review (fresh context). Range `07cf57c..0f90d4b` (one commit, `0f90d4b`). Test harness, one new Playwright audit, a stale-locator repair in the offer-review audit, the verify-script phase, contract files and the notes. No product code changed (`git diff --stat` lists no file under `deeptutor/`, `deeptutor_cli/` or `web/` outside `tests/` and `playwright.config.ts`).

## Verdict

**approve-with-changes.** No blocker. All tests named by T15 pass, the X2 pair passes in Chromium (`native-check-browser` and `offer-review-browser`), the layering checks pass, and the T16 contracts are substantively accurate. I spot-checked about 70 of their `file:line` citations against the code. The `contend` cut kills the app while a resolver is really blocked on the key: SIGKILL arrives after `key_waiting` fires, and the resolver uses the port's default 5 s wait. The oracle compares the frozen payload byte for byte and the Practice row as a whole. The mutation claim is credible.

There are two major findings and both are coverage gaps. (M1) The process-kill oracle leaves out parts of the AC-3P/AC-64 "Then" clause, including the §9.1 revocation oracle that B4 deviation 7 explicitly handed to AC-3P/T15. (M2) The B8 open issues addressed to T15 are neither done nor carried forward. There are also six minor findings. None of them breaks a spec guarantee, evidence integrity or privacy.

## Commands and results

| Command | Result |
| --- | --- |
| `DEEPTUTOR_HOME=$(mktemp -d) timeout 600 pytest tests/responsibility/test_study_review_native_crash.py -q -p no:cacheprovider` | 9 passed in 99.95 s |
| `DEEPTUTOR_HOME=$(mktemp -d) pytest tests/responsibility/test_study_review_native_check.py -q` | 159 passed (in-process AC-64/AC-67 cases, unchanged, run for regression since `evaluation_app.py` changed) |
| `DEEPTUTOR_HOME=$(mktemp -d) pytest tests/responsibility/test_integration.py tests/api/test_frontend_contract_export.py -q` | 18 passed (other `evaluation_app.py` consumers and the contract export) |
| `PW_CHROMIUM_PATH=/opt/pw-browsers/chromium python scripts/verify_responsibility_slice.py --phase native-check-browser` | exit 0; Playwright expected 1, unexpected 0 (17 s); fixture summary `engine_turns 0`, `outbound_attempts 0`, `review_stages` practice only |
| `PW_CHROMIUM_PATH=/opt/pw-browsers/chromium python scripts/verify_responsibility_slice.py --phase offer-review-browser` | exit 0; Playwright expected 1, unexpected 0 (46 s); X2 first half with `native_check` false |
| `python scripts/check_architecture.py` | "Architecture boundaries: OK" |
| `timeout 300 lint-imports` | 5 kept, 0 broken |
| `cd web && npm run typecheck` | pass |
| `cd web && npx eslint tests/e2e/native-check.audit.ts tests/e2e/offer-review.audit.ts playwright.config.ts` | clean |
| `cd web && npm run check:fast` | contracts, architecture and typecheck pass; stops at `test:node`: 1623 passed, 1 failed (the known `chat-idle-recovery` source regex from B7/B8, untouched) |
| `cd web && npm run lint` / `npm run i18n:check` | 0 errors, 52 pre-existing warnings / pass (`[i18n:parity] OK`) |

I did not run the full `test:unit` (vitest). B9 touches no vitest file, and the known `explainer-workspace-delivery`/`handoff-effect-replay` failures are recorded in B7 and B8.

## Conformance checks (no finding)

- **§10.1 crash cut.** `study_review_crash` reads `<home>/study-review-crash-cut`, matches the label `_crash` is called with, and calls `os._exit(97)`. `hold` parks the thread that holds the key, so the test can send a real SIGKILL. Because `reviews._crash` is replaced, the cut is reached at `after_tx1` in the router coroutine and at `after_practice`/`after_tx2` inside the port closure under the key (observed: code 97 and -9). `contend` uses `port.resolve_sync(..., settle_as="native_source_unavailable")`, which is the expiry settle path, one of AC-64's refusal paths. It waits for `key_waiting` before the cut. `contend-expired` sets `key_wait_seconds = 0` and observes `transient/key_wait`.
- **Deviation 2 (`contend` does not use `key_wait_seconds = 0`)** is justified. AC-64 (5) asks for "a resolver is blocked on the key when `os._exit(97)` runs" in the process-kill cut. `key_wait_seconds = 0` belongs to the in-process variant. The B4/B5 notes' wiring is still covered by the separate `contend-expired` case.
- **AC-64 matrix.** `after_tx1` × {none, member removed, entry changed}; `after_practice contend` × {exit, SIGKILL, SIGKILL + member removed, SIGKILL + entry changed}; `contend-expired`; `after_tx2`. After a restart the oracle asserts the following. With no cause: one event, one `recorded` link, `late = 0`. A cause after the Practice commit gives `late = 1`, and the event wins. A cause after tx1 gives `refused` (`access_lost`/`native_conflict`) with no event and an unchanged Practice version and `review_count`. In every case `access_checked_at` is kept, the nine frozen columns (including `origin_json`, `native_request_id` and `created_at`) are byte-identical, the receipts are unchanged, the whole `practice_review_state` row is unchanged across the restart after `after_practice`, and a replay of the original command returns `recorded` with no second event.
- **Fixture changes.** Moving the `advance.is_file()` test to the top of `guided_review_clock` is behaviour-preserving in scoped mode. `assert_model(COMPANION_PAIR)` equals `member.selection()` on the non-removed path, where that equality was just checked. The offer-review fixture now pins `native_check: false, due_notices: "shadow"` explicitly (T15 file list). Deviation 7, the stale "Finish guided review" locator, is a necessary repair: the offer-review audit passes again.
- **X2 audit.** Journey steps 4–9 run at 412 px with touch and Europe/London, on the same `guided-review-clock-advanced` marker as the existing audit. The audit checks that the due check is cue-free: the DOM shows no title, source, hint or reference, and the API projection is cue-free with the recall question absent. It also checks keyboard selection and submit, focus on "Check complete", the polite live text "Recorded in Practice: Good, next due…", one Practice event with `origin` (`guided_check`, `none_offered`, `retrievable`, `delay_s >= 43200`), no change on a replay, Due checks emptied, and the exact AC-45 caption with no "unaided"/"no hints available". It measures 44 px controls and the absence of horizontal scroll at 412 px, plus Due checks and the check view's answer and confidence labels at 320 px. It makes no outbound request and starts no engine turn.
- **T16 coverage of the open issues.** Every item listed for T16 in B1, B2/B3R, B3 (m3), B4, B5 (route changes, `receipt`, `practised_at`, 503 mapping, deviations 1/4/7, m2, m4), BC (attempt row, reconciler rotation) and B6 (`purge-copy`/`fence-restore` codes, record and inventory shapes, F4 manual recovery, entitlement seam, `OwnerToolPolicy`/`origin_surface`, `update_if_present`, the `learning_policy` skip) is stated, with two gaps in m3 below. The contracts state the OD-17 ceiling as 61,440 reserved output tokens per account across workspaces per rolling 24 h, the `lost` → `duplicate` → `budget_exhausted` order, and `accounts_at_ceiling` (`> 61,440 − 3,072`, grouped by `owner_id`). All three match `study_review_ledger.py:2465-2475, 2791-2842`. Only contract files (and the notes) changed under `spec/`. Web citations (`api.ts`, `GuidedSchedule.tsx`, `DueChecks.tsx`, `ContinueCard.tsx`, `StudyReviewResultPage.tsx`, `PracticeSession.tsx`, `ChatStateAdapter.tsx:4225`) all point at the named symbols.
- **Copy and privacy.** No contract or audit text says "unaided", or says that the provider stopped, finished or billed. The audit asserts the absence of "unaided". The process-kill oracle reads the two SQLite files read-only and only prints identifiers.

## Findings

### M1 (major): the process-kill oracle omits parts of AC-3P and AC-64 "Then", including the cross-restart revocation oracle that B4 delegated to T15

`tests/responsibility/test_study_review_native_crash.py:310-322, 373-406`. AC-64's Then ends "`verify` and the §9.1 revocation oracle report nothing". AC-3P is "same oracle across processes" as AC-3, which includes "guidance `checked`". B4 deviation 7 says `revocation_check` only compares links of the current incarnation, so "cross-restart coverage stays with the test oracle and AC-3P (T15)". The new tests:

- never evaluate a revocation oracle. In the `member_removed` cases, nothing checks the recorded `access_checked_at` against the moment the member was removed, and nothing checks the restarted app's log (`backend-2.log`) for `study_review.write_after_revocation`;
- never assert the guidance row (`study_review_guidance.phase = 'checked'`, which tx2 sets in the same transaction, `study_review_ledger.py:2124-2128`; it is `checked` also after a refusal);
- check `verify` with a re-implementation (`Run.verify`, two list comprehensions) instead of the operator's `verify_outcome_links`/`GET /operator/outcome-links/verify`.

The cut and restart paths are the only process-boundary evidence for the revocation guarantee (brief: "Halt affected writes on any … write initiated after observed revocation"). Fix:

1. In `remove_member`, record `removed_at = time.time()`. For `member_removed` cases with a recorded link, assert `access_checked_at < removed_at`.
2. Assert that no `backend-*.log` contains `write_after_revocation`.
3. Assert the guidance phase is `checked` for every terminal link.
4. Optionally call the admin `verify` route, which needs a native admin login in the fixture, or else keep the local oracle and name it a re-implementation in the notes.

### M2 (major): the B8 open issues addressed to T15 are neither covered nor carried

`web/tests/e2e/native-check.audit.ts:224-244, 266-271`, and the B9 notes' "Open issues". B8 assigns T15 to: "`native-check.audit.ts` must measure it in Chromium (no horizontal scroll, button boxes at least 44 px) together with the Continue chips", and (B8 review round 1, m1/M1) "the audit should also check that the failure line and the empty-state confirmation fit at 320 px, and that focus lands as described". The audit:

- measures the Continue region with `fits` at neither width;
- never presses **Not now** or **Stop reminders**, so neither the empty-state confirmation line (`tabIndex=-1`, focused when the list empties) nor its focus is exercised;
- never shows the failure line;
- measures only the `/responsibilities` Inbox path (AC-46 says "both Inbox paths");
- does not measure **Submit check** at 320 px.

The B9 notes neither mention these items nor list them as open, so they are silently dropped. Fix: extend the audit with (a) `fits` on the Continue card and chip at 412 px and 320 px; (b) a second notice, or a fresh check, dismissed with **Not now**, asserting focus on the confirmation and that it fits at 320 px; (c) the failure line via a `page.route` abort of the acknowledge POST, asserting the visible text and that it fits at 320 px; (d) the Ready-filter `StudyReviewInboxPage` path at 320 px. If that is out of scope, record each item as a T17 open issue.

### m1 (minor): two restart cases assert before the restarted loop has necessarily run

`test_study_review_native_crash.py:520-543` and `:449-451`. `restart_without_wait` (the `after_tx2` case) asserts "nothing is repeated" right after `/api/evaluation-instance` answers, possibly before the first poll. The `after_tx1` refusal cases check only `proc.poll() is None` after the link turns `refused` ("however often the loop runs"). A regression that writes again on the first or second poll after a restart could race these assertions. Fix: wait for a new row in `study_review_incarnations` (written by the first poll, `study_review_ledger.py:2679-2691`) and then for at least one reconcile period, for example by aging the synthetic clock past 10 s and polling until a second incarnation-independent observable changes, before asserting.

### m2 (minor): the `contend` handshake can be satisfied by an unrelated wait, and the hold variant does not prove the resolver was still blocked at the kill

`tests/responsibility/evaluation_app.py:250-276`. `waiting` is a single process-wide `threading.Event` that is set by every `key_waiting` call and never cleared. Any earlier key contention, such as the foreground writer against the reconciler, would let `waiting.wait(30)` return before the contending resolver is blocked, and the process would die without one. In the `hold` variant, the resolver's default 5 s wait can elapse before the test's SIGKILL on a slow host. The resolver then writes `study-review-contend-result` and the process dies with no resolver waiting, yet the test still passes. Fix: call `waiting.clear()` immediately before starting the resolver, and have `key_waiting` set the event only for `op.native_request_id`. In the SIGKILL cases, assert that `study-review-contend-result` does not exist after the kill.

### m3 (minor): contract inaccuracies and placement in `spec/backend/api-responsibilities.md`

- `_MAX_ATTEMPTS = 3` is cited as `app/study_review.py:65`, but it is `services/responsibility/study_review_ledger.py:65`. Line 65 of `study_review.py` is prompt text.
- "a `confidence` on a private or prose check … is 409 (`:1117`)": router line 1117 is `_guide_source`; the 409 is at `api/routers/study_reviews.py:1055`.
- "(`PracticeCheckPort.practised_at`, `:326`)" sits in a paragraph whose bare `:N` otherwise means the router. It is `app/study_review_checks.py:326`.
- The poll order is given as "… notice release, expiry, reconciliation …", but `poll_once` runs `fence_ineligible`, `retire` (expiry), `release`, `suppress`, `reconcile`, then the 60 s sweeps (native, erasure, `revocation_check`), then `claim` (`app/study_review.py:640-660`).
- The study-review route table at the top of the file (lines 11-28) was not updated. It lacks `GET /notices`, `POST /notices/{id}/acknowledge`, `POST /notices/{id}/stop`, `GET /operator/summary` and `GET /operator/outcome-links/verify`, and its `POST /{id}/guided` row still says "schedule a later private check".
- The new `### S1 verified later check` section was inserted directly above the `| Method | Path under /api/responsibilities/v1 |` table. That table and the Responsibility v1 transport paragraphs below it now read as part of the S1 section.
- B5 deviation 5 (a **private** check is not 503 without the store lock; a practice prose `check` is) is not stated explicitly, although B5 asked T16 to document it.

Fix: correct the four citations and the order, add the five routes to the table and fix the guided row, move the S1 section after the v1 transport paragraphs (or give the v1 table its own heading), and add the deviation-5 sentence.

### m4 (minor): two carry-overs dropped from the open issues

The B6 open issue and B6 F8 ask for the FIRST_SLICE.md §9.1 `study_review.copy_purged` row to gain the extra refusal codes, the `delete_required` outcome and the `named` field. T16 may not edit FIRST_SLICE.md, so the contract states them, which is correct. But B9's open issues list only §8.7 and §8.2/AC-48(b) as plan edits still owed. B6 deviation 12 ("(c2) a full service step over the replaced store belongs to T15/T17 rehearsal") is not mentioned either. Fix: add both to the B9 open issues for T17 or the owner.

### m5 (minor): smaller X2 audit gaps

`native-check.audit.ts:195-215, 263-275`.

- Journey step 5's default label "Remind me in AVEN (08:00–21:00, Europe/London)" could be asserted before "Change hours" is used. Deviation 5 is acceptable for the release time, not for the label.
- Step 8's comparison is said to show "the learner's answer, the reference"; the audit asserts only "Your answer was correct." and not the reference text (`B. Oxygen`).
- After **Open**, the notice's `acknowledged` state is not read (AC-1's third state). The later count of 0 could come from submit-side settlement instead.

All three are one-line assertions.

### m6 (minor): the web contract claims more 320 px coverage than the audit has

`spec/web/features-responsibilities.md:113` says "the page fits 412 and 320 px with no horizontal scroll (audit `tests/e2e/native-check.audit.ts`)". At 320 px the audit measures only the due check's answer and confidence labels and the Due checks controls. The schedule step, the outcome page and the Practice caption are measured at 412 px only. Either narrow the sentence or add the 320 px passes, which can go together with M2.

## Deviations

1. **Two kill methods: `os._exit(97)` and SIGKILL.** Justified. The spec says `os._exit(97)` and the brief says SIGKILL, and both are exercised with a resolver blocked on the key.
2. **`contend` keeps the default key wait.** Justified (see above).
3. **Refusal causes limited to member removed and entry changed.** Justified: these are the two causes AC-64 names. The other causes are covered in process.
4. **Unscoped synthetic clock in the native-check fixture.** Justified. It is fixture-only, and the offer-review fixture keeps the scoped shift.
5. **Whole-day reminder window.** Acceptable for release timing; see m5 for the label.
6. **Journey steps 1–3 run over the API.** Acceptable: X2 is steps 4–9, and the offer-review audit covers steps 1–3 in the UI.
7. **offer-review locator repair.** Justified and necessary.
8. **OD-7 contract placement in the cron, shared-agents and session-turns contracts.** Justified: those are contract files.
9. **`check:fast` not run in full.** I ran it. It stops only at the pre-existing `chat-idle-recovery` failure, and lint and i18n pass separately.

## Verification

Fix range `5de4730..7f8d5d0`; the fixer's notes are under "### B9 review round 1" in `S1_IMPLEMENTATION_NOTES.md`. The range changes no product code. It changes the harness (`tests/responsibility/evaluation_app.py`, `test_study_review_native_crash.py`), the audit (`web/tests/e2e/native-check.audit.ts`), two contract files and the notes.

### M1: resolved

- **(1) Revocation oracle across the restart.** `remove_member` records `removed_at`. For the case where the member is removed while the process is dead and the link is recorded late (`sigkill-member_removed`), `assert_one_event_one_link` asserts `access_checked_at < removed_at`, so the assertion is not vacuous there. The same test already asserts that `access_checked_at` is never overwritten. `assert_no_revocation_flag` reads every `backend-{n}.log` and requires one log per incarnation. I checked how the ERROR reaches those logs. `evaluation_app.py` does not import `deeptutor/api/main.py`, so `configure_logging` never runs. Its uvicorn server keeps the default `LOGGING_CONFIG`, which configures only the `uvicorn*` loggers. In a fresh process that imports the same routers, the root logger has no handlers. There, `study_review.write_after_revocation` at ERROR goes to stderr through `logging.lastResort`, and an INFO line does not. The harness redirects stderr into the backend log, so a flag would be seen. The in-memory `revocation_check` skips links checked before its incarnation started (`app/study_review.py`), so the `removed_at` comparison is the correct cross-restart half. The flag has no positive control in the crash harness; the notes say so, and the in-process test still covers it.
- **(2) Guidance `checked`.** `assert_terminal` reads `study_review_guidance.phase` for the review and revision. Both oracles require `checked`, for recorded and for refused links. A missing row returns `None` and fails the assertion, so it cannot pass vacuously.
- **(3) `verify`.** The docstring now labels it a local re-implementation of `verify_outcome_links` with the same two rules. The reason given (the fixture exposes no admin session) is the option my fix allowed.

### M2: resolved

- **Continue:** the Start later check link is measured with `fits` at 412 and 320 px. The Check due chip and the Continue region are checked to sit inside the viewport with no horizontal scroll.
- **Failure line:** the acknowledge POST is aborted with `page.route`. The audit then asserts the exact failure text, that the row remains, and that the line and the Due checks controls fit at 320 px.
- **Empty-state confirmations:** Not now and Stop reminders are both pressed with a stubbed 200 response, so the server keeps the notice for the real Open in step 7. The audit asserts that the confirmation line is visible and focused, that the section is gone, and that the line fits at 320 px. The stub body `{state: 'acknowledged'}` passes `noticeAction`'s state check (`features/study-review/api.ts:180-184`). Afterwards the audit asserts that the server count is still 1.
- **Submit check** is now in the 320 px pass.
- **Ready-filter path:** this is carried forward as a T17 open issue, with the reason (the fixture uses a qualified store). The audit asserts that the Ready link is absent, so a fixture change will be noticed. My fix allowed this ("Otherwise, record each item as a T17 open issue"). The fixer's partial rebuttal holds: the path cannot be reached from this fixture.

### Minor findings

I spot-checked m2 to m6. Each is applied as the notes describe:
- **m2:** the contend handshake fires only on the contending request's own key, and the `after_practice` cases assert that no contend result exists.
- **m3:** the citations in `spec/backend/api-responsibilities.md` match the code. `_MAX_ATTEMPTS` is at `services/responsibility/study_review_ledger.py:65`, and the router lines are `:1018` and `:1055`. The contract's loop order matches `poll_once`. The routes table now includes the notices and operator routes.
- **m4:** the B9 open issues now include the B6 carry-overs.
- **m5:** the three assertions were added.
- **m6:** the 320 px sentence in `spec/web/features-responsibilities.md` matches what the audit measures.

The notes give the file as `study_review_ledger.py:65` without its directory. The file is under `deeptutor/services/responsibility/`, not `deeptutor/app/`. This is cosmetic and not a finding.

### New problems

None found at blocker or major severity. One note: the Not now and Stop reminders paths use a stubbed server response. The server side of `/notices/{id}/acknowledge` with `not_now` and of `/stop` is therefore not exercised in the browser. This is recorded in the T17 open issue, and the backend tests cover it.

### Runs (this verification)

- `pytest tests/responsibility/test_study_review_native_crash.py tests/responsibility/test_study_review_live.py` (fresh `DEEPTUTOR_HOME`): 9 passed, 1 skipped (120 s).
- `PW_CHROMIUM_PATH=/opt/pw-browsers/chromium python scripts/verify_responsibility_slice.py --phase native-check-browser`: exit 0, Playwright 1 expected, 0 unexpected, 0 flaky. This used `--retries=0` with `CI` unset, so the config's `on-first-retry` trace never runs.
- `python scripts/check_architecture.py`: "Architecture boundaries: OK". `lint-imports`: 5 kept, 0 broken.
- `npm run check:fast`: `contracts:check`, `architecture:check` and `typecheck` pass. It then stops at the known B7 `test:node` failure (`chat-idle-recovery.test.js`, "the loader vets the stored status…"), which involves no touched file. `eslint tests/e2e/native-check.audit.ts` and `npm run i18n:check` pass on their own.

**Result: M1 and M2 are resolved, and no new blocker or major problem was found.**
