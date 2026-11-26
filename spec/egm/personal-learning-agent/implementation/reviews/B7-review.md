# B7 review: web study-review client types and the guided check page

Reviewer: fresh-context goldfish reviewer. Product code and tests were not modified.
Range: `641ae14664129762db6db53b8e24af33aaa9e871..7880521d85124ef7c702d7cf15dd7bd41101a663`, one commit `7880521`, tasks T12 and T13.
Date: 2026-11-26.

## Verdict

**Changes required.** No blocker. Four major and five minor findings.

T12 matches §6.10. The model carries the new phases, actions, outcome, notice, check item, window, command and due-notice types. `guidedProjection` rejects unknown binding, outcome and notice states instead of guessing them. It drops `check` for a private binding and nulls `outcome`, `practised_at`, `needs_rating` and `self_assessment` in `due`. `readCommand` maps the receipt lookup to `saved`, `unavailable` or `missing` and rejects any other answer. The contracts did not need regenerating: `contracts:check` and `export_frontend_contracts.py --check` both pass.

T13 delivers most of the guided page. It sends a `command_id` on every guided command. The Practice-bound check is cue-free and uses `PracticeAnswerField`. Confidence chips carry the verbal anchors, with Skip selected. A prose check moves to the rating group. A pending link reads "Saving to Practice…" and is never shown as recorded. A refused link reads "Not recorded in Practice" with no resubmit. Recovery stores the command and never resends it automatically; it offers "Submit again" only after `receipt_missing`. A 409 is replaced by a focused heading that is announced once. The extraction of `PracticeAnswerField` changes no markup.

Four defects remain. All of them affect the pilot configuration or the approved copy rules:

- A prose check recovered after a lost reply cannot be rated until the page is reloaded (F1).
- The schedule step never sends hours when the reminder is off, so the server never writes the shadow rows that V5 and §9.4 measure (F2).
- With `due_notices: "shadow"` (the canary's setting), ticking the reminder box makes scheduling fail with a false "This review changed" message (F3).
- The private binding still says "Unaided check" and "Submit unaided response", against the S1 decision that no check is called unaided (F4).

## Method

1. Read the owner's continuation brief and `OWNER_DECISIONS_2026-11-26.md`. In `FIRST_SLICE.md` I read §2.2-§2.5 (journey, variants V1-V8, narrow screens and announcements), §4.2, §6.1.1-§6.1.3, §6.2, §6.3, §6.10, §7, §8.3, §8.7, §9.4 and §13 T12-T14. I also read the AC-10, AC-13, AC-14, AC-25, AC-28, AC-38, AC-61, AC-62, AC-63 and AC-67 rows, and ARCHITECTURE.md §5.4 and §17 on "unaided". From `S1_IMPLEMENTATION_NOTES.md` I read the B4, B5, B6, BC and B7 sections, including their open issues.
2. Read the full diff and the code around it: the backend `StudyReviewGuidedCommand` validator, `GuidanceState.apply` (the reminder in shadow mode), `guided_action` and `_open_shadow`, `recover_command` and `_check_receipt`, Practice `_last_review`, `shared/storage`, `InlineAlert` and the i18n init (`keySeparator: false`).
3. Ran the task tests, the full web gate and the Python boundary checks. Ran four throw-away probe tests against the real page component. Each was a temporary copy of the `guided-review.spec.tsx` harness; I ran it once and deleted it, and the working tree was clean afterwards. The probes confirmed F1, F2, F3 and F6.

### Commands and results

| Command | Result |
| --- | --- |
| `cd web && npx vitest run tests/guided-review.spec.tsx tests/study-review-guided-api.spec.ts tests/practice-workflow.spec.tsx` | 3 files, 37 passed |
| `cd web && npm run check:fast` | Exit 1, at `test:node`: 1623 of 1624 pass. The one failure is `chat-idle-recovery` ("the loader vets the stored status…"), a source-text regex over `ChatStateAdapter.tsx`. The batch touches neither that file nor the test. `contracts:check`, `architecture:check` and `typecheck` passed before it. |
| `cd web && npm run test:unit` (the rest of the chain, run separately) | 244 files: 1983 passed, 8 failed. The failures are `explainer-workspace-delivery.spec.tsx` (6) and `handoff-effect-replay.spec.tsx` (2). The explainer mock of `@/lib/recovery-principal` lacks `recoveryPrincipalSnapshot`, which `GuidedReviewPage.tsx`, `ChatComposer.tsx` and `useAvailability.ts` already imported on `641ae14`. Both failures predate this batch. |
| `cd web && npm run lint` | 0 errors, 52 warnings; none in the files this batch touched |
| `cd web && npm run i18n:check` | Exit 0 (parity and audit) |
| `python scripts/export_frontend_contracts.py --check` | Exit 0 |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | Contracts: 5 kept, 0 broken |
| Probes (temporary, deleted) | F1: after a lost reply to a prose `check` whose receipt says `saved`, the page is in `submitted` and the "How did you do?" group is absent. F2: `advance` without a reminder posts `{action, command_id, revision, version}` with no `window`. F3: `advance` with the box ticked gets a 409 and the page shows "This review changed. Check the current question before submitting." (and not "Reminders are not available"). F6: a 401 on the receipt lookup shows "This check is no longer available." and clears the stored command. |

The diff contains no `.env`, `data/` or key files, and it changes no backend file. I did not run the Python suites because no backend code changed. I did not launch a 320 px or 412 px browser run (see "Not a finding").

## Findings

### F1 (major): a recovered prose check cannot be rated without a reload

`GuidedReviewPage.tsx:108` sets `const formLocked = recovery !== null`, and `:393` renders the rating group only when `!formLocked`. Recovery state is scoped to the whole review revision (`useScoped(targetKey, …)`, `:68`), not to the phase. Take a Practice prose check whose reply is lost. The lookup answers `saved` (`:158-162`), `recovery` stays `{kind: 'saved'}`, and the refresh moves the page to `submitted` with `needs_rating: true`. The rating group is never rendered. The learner sees the reference and "Check saved", but cannot rate until a full reload clears the in-memory recovery state. Until then no outcome link or Practice event can be created. The probe reproduces this. No test covers recovery of a prose check; every AC-38/AC-63 test uses an objective item.

Fix: lock only the controls of the command being recovered. For example, clear `recovery` (or ignore it for locking) once the refreshed view's phase or version differs from the recovered command's, or once `found.state === 'saved'` has been followed by a refresh. Add a test: prose `check`, lost reply, receipt `saved`, then the rating group appears and `rate` posts.

### F2 (major): no window is sent when the reminder is off, so no shadow row is ever written

`GuidedSchedule.tsx:189-192` calls `onSchedule(null)` when the box is unticked, and `GuidedReviewPage.tsx:406` then posts `advance` with no `window`. The ledger writes a shadow row only `elif state.window is not None` (`study_review_ledger.py`, the scheduling branch of `guided_action` → `_open_shadow`). FIRST_SLICE.md §9.4 says a shadow row is inserted "when a check is scheduled without a reminder, or with `due_notices = "shadow"`, and a window was sent". V5 says "A shadow row records when a notice would have been released". §2.5 makes the window a per-check snapshot pre-filled from the last-used or default hours. The backend validator accepts `window` on `advance` without `remind` (`study_reviews.py:192`). From the web client, every reminder-off check (V5) and every check scheduled under `due_notices: "shadow"` (V6) therefore produces no shadow row. The §9.4 shadow measurement and the D-6 reminder-timing evidence would be empty. The probe confirms the body. The scheduling test asserts the window only for the reminder-on case.

Fix: always send `window: {tz, start, end}` with the scheduling `advance` (the remembered hours or 08:00-21:00 in the device zone), and add `remind: true` only when the box is ticked. Add a test asserting that a reminder-off schedule posts a window.

### F3 (major): in shadow mode the reminder box makes scheduling fail with a false message

The schedule step always shows "Remind me in AVEN" (deviation 4). With `due_notices: "shadow"`, which is the setting for the canary (§11.3 step 2, AC-43) and the follow-up, `GuidanceState.apply` raises `StudyReviewConflict("Reminders are not enabled")` on `advance` with `remind = true` (`study_review_guidance.py:180-181`; AC-28 pins this 409). `fail()` maps every 409 on a non-`remind` action to `'changed'` (`GuidedReviewPage.tsx:259-262`), so the learner reads "This review changed. Check the current question before submitting." Nothing changed. The check is not scheduled until the learner guesses to untick the box. Deviation 4 says a refusal is shown as "Reminders are not available for this check", but that mapping exists only for the `remind` action, not for `advance`. V6 ("the remind control is not shown") remains open for the owner or T16 (open issue 2). The misleading failure on the scheduling path, however, is a T13 defect and can be fixed now.

Fix, at minimum: map a 409 on an `advance` that carried `remind: true` to the reminder error ("Reminders are not available for this check"), and either untick the box or retry the schedule without the reminder (sending the window, per F2). Add a test. The V6 field (`can_remind` or similar in the guided view) must land before the canary, because the canary runs with reminders in shadow and would otherwise show a control that cannot work. Record it as a pre-canary gate, not just an open issue.

### F4 (major): the private binding still calls the check "unaided"

The private `due` title is `studyReview.guided.check` = "Unaided check" ("Wissenscheck ohne Hilfe", "独立作答检查") and the button is `studyReview.guided.submit` = "Submit unaided response" (`GuidedReviewPage.tsx:107, 368`). The scheduled view of both bindings says "Return through Continue for one question to answer without help" (`comeBack`). ARCHITECTURE.md §5.4 (line 419) records the decision: "Every S1 check is therefore … labelled 'no hints in the check', never 'unaided' [decision]". §17 (lines 1625 and 1684) says of the private check: "It is **not** made unaided". Its known exposures include a one-question review whose check is the question already practised (FIRST_SLICE Q16) and the source-conversation link on the result page. Deviation 5 justifies keeping the word with "§2.3 V4 expect[s]" it, but V4 contains no such wording. Only pre-existing tests assert it. T13 rewrote this view per binding, so this was the place to align it.

Fix: give the private binding non-claiming copy, for example "Later check" and "Submit check", in all six locales. Reword `comeBack` (for example "Return through Continue for your later check."). Update the pre-existing assertions.

### F5 (minor): "One question … is held back" is false for a one-question private review

`studyReview.guided.schedulePrivate` reads "One question from this review is held back for your later check, from {when}." For a private review with one question, the check is that same question (§6.1.1 question split: `questions[:1]`; §6.3: `held_back` only when "the review has more than one question"). Nothing is held back, yet the schedule test asserts exactly this sentence with `total: 1`. Fix: use the held-back sentence only when `total > 1`, and otherwise say the check repeats the question after a delay.

### F6 (minor): a 401 or 403 on the receipt lookup is reported as "no longer available" and the stored command is dropped

`lookup` treats 401, 403 and 404 alike (`GuidedReviewPage.tsx:172-175`). It calls `forgetPendingCheck` and shows "This check is no longer available." The requests use `skipAuthRedirect: true`, so an expired session reaches this branch and tells the learner something false about the check. After signing in again, the original `command_id` can no longer be looked up. No double write follows: a new command meets the version check. The obligation, though, was truthful states. `fail()` also swallows a 401 or 403 on a native `check` with no message (`:266-267`). Fix: show "could not confirm" (`unconfirmed`) and keep the stored command for 401 and 403. Keep "gone" for a 404.

### F7 (minor): "Submit again" can be offered for a check that another command already settled

On load, `readPendingCheck` (`:189-194`) looks up the stored command whatever the current view says. Suppose the stored check never committed (`receipt_missing`) and the review was meanwhile checked from another tab or device. The page shows the recorded outcome next to "Not saved yet. Submit again?". The resubmit can only 409, so nothing is written twice and AC-67 (e) is formally met, but the page offers an action that cannot succeed beside a result that contradicts it. Fix: offer `missing` only while the view still accepts that action (`due` for `check`, `submitted` with `needs_rating` for `rate`) and `state.version === pending.version`. Otherwise forget the record silently.

### F8 (minor): the stale message can attribute this device's own submission to "another device"

`setStale(true)` runs on a 409 for `rate` as well as for `check` (`:259-261`). `staleVisible` then prints "This check was submitted on another device at {submitted_at}". Take a prose check submitted on this device and rated on another; this device's rating gets the 409. The submission time shown is this device's own, so the sentence is false. Fix: set `stale` only for a 409 on `check`. For `rate`, use a message such as "This check was rated on another device", or the plain `changed` message.

### F9 (minor): the schedule preview uses the device clock and always promises a check

`ScheduleStep` computes "from {when}" as `Date.now()/1000 + 43200` (`GuidedSchedule.tsx:172`). §8.7 says server time decides every due time and the client only formats. The step also promises a check even when the server will `finish` instead, because `now + 12 h` is past the review expiry or the pilot `ends_at` (§6.1.1). With a skewed device clock or a near expiry, the preview is wrong. After scheduling, the scheduled view shows the server's `due_at`, so the impact is limited to the preview. Fix: word the preview as "about 12 hours from now", or have the view supply the prospective due time and whether scheduling is possible.

## Deviations

| # | Assessment |
| --- | --- |
| 1 Helper files | Accepted. The split is cosmetic and keeps the page readable. |
| 2 Scoped storage key and extra fields | Accepted. Scoping by principal is stricter than the spec, and `action`, `version` and `rating` are needed for an identical resend. |
| 3 Recovery only for `check` and `rate` | Accepted. Every command still carries an id, and the other actions keep the refetch path. |
| 4 Reminder control always shown | Partly accepted. The missing view field is a real spec gap. The claim that a refusal reads "Reminders are not available" is wrong for `advance` (F3), and F2 is an independent defect. |
| 5 "Unaided" kept for the private binding | Not accepted (F4). |
| 6 Confidence only on objective Practice items | Accepted. It matches B5 m6. |
| 7 Question as plain text | Accepted for S1 as open issue 3. Practice Markdown or LaTeX shows its source in the heading. |
| 8 "Good" in the outcome and "Mastered" on the button | Accepted (AC-13 wording; V2 says "labelled as in Practice"). |
| 9 German informal imperatives, including six keys outside study review | Accepted. The test is all-or-nothing, and I checked the changes: wording only, meaning unchanged. |
| 10 No hand edit to `ContinueTarget` | Accepted. It reads the generated schema, which already holds the §6.4 fields. |
| 11 `held_back` and `reason` not rendered | Accepted. Both belong to T14. |
| 12 `role="alert"` removed | Accepted. A warning `InlineAlert` is `role="status"`, so errors are still announced politely. |
| 13 A generic 404 on lookup shows "gone" | Accepted for 404. Not for 401 or 403 (F6). |
| 14 `pending.ts` through `withSessionStorage` | Accepted. It closes the B5 `architecture-contracts` item. |

## Obligations from earlier batches

| Obligation | Status |
| --- | --- |
| `command_id` on every guided command (B5 dev. 1, m4) | Done. Tests assert a UUID on every command and three distinct ids in one run. |
| Consume `check`, `outcome`, `notice`, `reference`, `practised_at`, `held_back`, `reason` | `check`, `outcome`, `reference` and `practised_at` (scheduled view) are rendered. `notice` drives the re-enable rule. `held_back` and `reason` are typed or returned only (T14). |
| `GET /commands/{id}` with `available` and `review_unavailable` (§6.1.3) | Done, with tests for `available: true`, `available: false`, `review_unavailable`, `receipt_missing` and a failing lookup. See F6 for 401 and 403. |
| Regenerate contracts | No diff to generate. Both contract checks pass. |
| Truthful pending, recorded, refused or unavailable states; no resubmit for a committed command (AC-67 e) | Met for pending, refused, saved and gone. See F1, F7 and F8 for the edges. |
| `submitCompanionText` `origin_surface` | Correctly left to B8 (T14). |

## Not a finding

- AC-13 and AC-62 at 320 px and 412 px, the no-horizontal-scroll check and the keyboard-only flow are not exercised in a browser. The e2e file `native-check.audit.ts` belongs to T15 (X2) and is listed as open issue 1. Structurally the targets use `min-h-11`, the option rows reach 44 px through `p-3`, and the groups are fieldsets with legends.
- The `check:fast` and `test:unit` failures predate this batch (see the commands table) and are tracked for T17.

## Required before approval

F1, F2 and F3 (code and tests), and F4 (copy in six locales and the existing assertions). The minor findings can be fixed in the same pass or carried to T14 with a note. Record the V6 view field as a gate before the canary.

## Verification

Fix commit `cd743d9` (base `be04c8a`), checked by the same reviewer against the code, the server rules and the notes section "B7 review round 1". No product code was changed during verification.

| Finding | Result | Evidence |
| --- | --- | --- |
| F1 (prose check not ratable after a recovered lost reply) | Resolved | Each `Recovery` now carries the version its command was sent against. `formLocked` holds only while `state.version` equals that version, so the refresh after a `saved` lookup (the server bumps `version` on every command, `study_review_ledger.py:1225`) frees the rating group. While the view is still at the sent version (checking, unconfirmed, missing) the form stays locked, so a blind resend is still impossible. Test `rates a prose check after its lost reply is recovered, without a reload (F1)` covers prose check, lost reply, `available: true`, the rating group, and a single `rate` at `version: 6` with one lookup. |
| F2 (no shadow row from the web client) | Resolved | `ScheduleStep` always hands up `{ remind, window }`, and the page sends `window` on every scheduling `advance`, adding `remind: true` only when ticked. The router accepts a window on `advance` without `remind` (`study_reviews.py:192` only rejects `remind` without a window). `guidance.apply` stores it (`study_review_guidance.py:186`), and the ledger then opens the shadow row (`study_review_ledger.py:1237`). The window is the remembered hours or 08:00-21:00, with an invalid unticked edit falling back to the default, so it never 422s. Test `sends the reminder hours with a schedule that has no reminder…` asserts the exact body with no `remind`. `ScheduledView` now seeds its re-enable hours from the stored window, which is consistent. |
| F3 (refused reminder read as "This review changed") | Resolved | A 409 on `advance` with `remind: true` sets `remindSchedule` ("Nothing was scheduled. Reminders may not be available…") and bumps a refusal counter that unticks the box. The next press sends `advance` with the window and no `remind`. The counter is read from the render that sent the command, which is always the latest render after a press. Test `unticks a refused reminder…` asserts both posts and that the "changed" text is absent. The V6 view field is now release gate G-B7-1 (owner, T16/T17, before any canary with `due_notices = "shadow"`), as required. |
| F4 ("Unaided check" on the private binding) | Resolved | `studyReview.guided.check` is "Later check" and the private submit reuses `submitCheck` ("Submit check"). `studyReview.guided.submit` is removed, `comeBack` no longer says "without help", and `continue.guided.check`/`title` changed too. All six locales were checked: no guided or continue-guided value says unaided or without help, and no `{{when}}` remains. `i18n:check` passes (parity OK, strict locales at 100%). The two pre-existing assertions and the three `offer-review.audit.ts` strings were updated (the audit was not run, since it needs the packaged browser harness). The only remaining "unaided" in web is in audit step names, variable names and screenshot file names, which are not UI copy. |

The minor findings F5-F9 were also fixed, each with a test. They were read but not re-verified in depth.

### New findings

- **N1 (minor), `GuidedReviewPage.tsx` `fail()`:** the `remindSchedule` error is kept for the whole revision (only a new `send` clears it). The same 409 also answers a real version conflict. If another device has already scheduled the check, the refresh shows "Later check scheduled", and under it the alert still says "…Schedule it without a reminder.", with no schedule button on the page. Fix: show `remindSchedule` only while the refreshed view is still at `comparison` on the last question (otherwise show `changed` or nothing), or clear it when `state.version` moves. Can go to T14.
- **N2 (minor, notes):** the F3 note says G-B7-1 "supersedes open issue 2 below", but open issue 2 is above it. The B6/B7 open-issue list still states issue 2 without saying it is superseded, so a T16 reader could treat the gate as optional. Fix: mark open issue 2 itself as superseded by release gate G-B7-1.

### Commands

| Command | Result |
| --- | --- |
| `npx vitest run tests/guided-review.spec.tsx tests/study-review-guided-api.spec.ts tests/practice-workflow.spec.tsx` | 45 passed |
| `npm run typecheck`, `contracts:check`, `i18n:check` | pass |
| `npm run lint` | 0 errors (52 warnings, pre-existing) |
| `npm run check:fast` | stops at `test:node` on the pre-existing `chat-idle-recovery` failure (open issue 7) |
| `npm run test:unit` | 1991 passed, 8 failed: the same `explainer-workspace-delivery` (6) and `handoff-effect-replay` (2) failures as the base |
| `pytest tests/responsibility/test_study_review_notices.py tests/responsibility/test_study_review_ledger.py` (fresh home) | 147 passed |
| `python scripts/check_architecture.py` | Architecture boundaries: OK |
| `lint-imports` | 5 kept, 0 broken |

### Verdict

F1, F2, F3 and F4 are resolved. There are no blocker or major findings left, and the two new findings are minor. B7 can be approved, subject to release gate G-B7-1 before any shadow canary.
