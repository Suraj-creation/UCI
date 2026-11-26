# B8 review: due-check inbox, result page status, Continue labels, Practice captions and i18n (T14)

Reviewer: independent goldfish review (fresh context). Range `89b2f2b..9f045fe` (one commit, `9f045fe`). Web only; no backend file changed.

## Verdict

**approve-with-changes.** T14 meets its Done list: AC-18 (web), AC-45, AC-46 (structurally) and AC-48 (copy part) are implemented and tested, `i18n:check` passes, and the B5 and B6 open issues addressed to T14 are closed (`origin_surface = "coworker"` in `submitCompanionText`, `studyReview.notice.budget_exhausted`, the `companion.scheduleSaved` relabel in all six locales). No blocker. One major finding: a failed Due-checks action gives no visible feedback. There are also four minor findings. None of them breaks a spec guarantee, evidence integrity or privacy.

## Commands and results

| Command | Result |
| --- | --- |
| `cd web && npx vitest run tests/study-review-due-checks.spec.tsx tests/responsibility-inbox.spec.tsx tests/study-review.spec.tsx tests/companion-conversation.spec.tsx tests/practice-workflow.spec.tsx tests/companion-turn.spec.tsx tests/guided-review.spec.tsx` | 7 files, 324 passed |
| `npm run typecheck` | pass |
| `npm run contracts:check` | pass |
| `npm run i18n:check` | pass |
| `npm run lint` | 0 errors, 52 warnings (pre-existing, none in a touched file) |
| `npm run check:fast` | contracts, architecture and typecheck pass; stops at `test:node`: 1623 passed, 1 failed (`chat-idle-recovery` "the loader vets the stored status…", a source-text regex that does not match the base commit's `ChatStateAdapter.tsx` either, so it is pre-existing) |
| `npx vitest run` (full `test:unit`) | 2023 passed, 8 failed: `explainer-workspace-delivery.spec.tsx` (6) and `handoff-effect-replay.spec.tsx` (2). Both were recorded in B7, and B8 touches neither file. |
| `python scripts/check_architecture.py` | "Architecture boundaries: OK" |
| `timeout 300 lint-imports` | 5 kept, 0 broken |
| `DEEPTUTOR_HOME=$(mktemp -d) pytest tests/api/test_continue.py tests/agents/chat/test_agent_loop.py -k "continue or coworker or origin_surface or cron"` | 21 passed (server half of the Continue fields and of the AC-18 suppression, as a sanity check for the web contract) |

No Playwright or packaged audit was run. The 320 px layout and the 44 px boxes are T15 (`native-check.audit.ts`), as the notes record.

## Conformance checks (no finding)

- **AC-48 copy (§8.2).** `noticeKey(status, reason)` maps `failed/budget_exhausted` to the new key. `failed` with any other reason keeps `studyReview.notice.failed`. `queued`, `cancelled`, `stopping` and `stop_not_confirmed` are unchanged. In all six locales, the new string and the existing `notice.*`/`status.*` strings say nothing about the provider stopping, finishing or billing. The test checks every English `notice.*`/`status.*` key against that pattern and renders each status with its reason.
- **AC-45.** The English captions are exactly "Check after guided review · no hints in the check · 12 h after review" and "Self-rated check after guided review · 12 h after review", each with the prefix "Last review: " (T14 calls it the "Last review" caption). No locale says "unaided" or "no hints available". The caption shows only for `origin.kind === "guided_check"`, and the server always writes `aid = none_offered`. The native answer component is unchanged.
- **AC-46.** The rows read no title, source or `href` from the response. The Open link is rebuilt from `review_id` and `revision`, and a hostile `href` is tested. Every control has `min-h-11`, which `twMerge` lets override the Button's `min-h-10`. "Due checks (N)" sits above Ready in both Inbox paths. It is absent from the commands page, from history, and without a pilot scope.
- **Archived or revoked.** `useStudyReviewRead` maps 401/403/404 to `unavailable` and a failed read to `error`. DueChecks renders nothing for either, and no stale data is kept (tested with a 404 on the next poll). `ContinueCard` already replaces its items with `[]` on any non-OK response, and the server's `_reviews` returns `[]` when `_review_actor` denies access.
- **AC-18 (web).** `invokeSendMessage(text, undefined, { origin_surface: "coworker" }, …)`: before B8, `config` was `undefined` for the companion send, so nothing is lost by passing the object. The request snapshot carries it for replay. `request_preparer.py:207` accepts only `"coworker"`. The tests cover both the Coworker start frame and an ordinary send that lacks the field.
- **Continue labels.** "Check due" chip; "Saving to Practice…" only for `check_outcome = pending`; "Not recorded in Practice." for `refused`; "You practised this in Practice on {date}…" for `due` with `practised_at`. A pending write is never shown as recorded.
- **Idempotency.** Each notice and verb reuses its command id until the action succeeds, so a retry after a lost reply is the same command (tested). Acknowledge and stop are replay-safe on the server (`acknowledged`/`opt_in_off` repeat returns 200).
- **Live region.** One `role="status"` region (polite), always mounted, announces only the learner's own results. A test with fake timers checks that a poll change is not announced.
- **Layering.** `features/continue` → `features/study-review/guidedFormat` follows the existing edge to `ReviewCards`/`model`. `architecture:check` passes.
- **Deviations 1–9.** Each is reasonable and recorded. Deviation 3 (Open acknowledges from the row) is needed because the guided view carries no notice id. Deviation 6 (a fixed "12 h") follows AC-45's literal text.

## Findings

### M1 (major): a failed or timed-out Due-checks action has no visible feedback

`web/features/study-review/DueChecks.tsx`, the `run()` catch block and the `<p role="status" className="sr-only">`.

The only failure message, "AVEN couldn't update that reminder. Nothing changed.", is written to a screen-reader-only region. A sighted learner who presses **Stop reminders** while offline sees the button re-enable and the row stay, with no explanation. They may believe the reminders are stopped, or retry blindly. After the 10 s client timeout (`controller.abort()`), the catch returns early on `controller.signal.aborted`, so even assistive technology hears nothing. The test `a failed action keeps the row, says nothing changed…` asserts only the sr-only text.

Fix: render the failure as visible text in the section (for example a small `text-destructive` line or `InlineAlert` under the heading, cleared on the next action), and keep the polite announcement. Set the same message when the local timeout fires: distinguish the timeout abort from the unmount abort, for example with a `timedOut` flag. Extend the test to assert the message is visible (not `sr-only`) and to cover the timeout.

### m1 (minor): focus is lost after Not now or Stop reminders

`DueChecks.tsx`: `disabled={busy}` on the focused button, then the row (or the whole section) is removed on success. Focus drops to `<body>`, and a keyboard user must tab from the top of the page again. The guided page moves focus deliberately (§2.5), but the Inbox section has no rule. Fix: on success, move focus to the next row's Open link, or to the section heading or Ready heading when the list empties (`tabIndex=-1`). Use `aria-disabled` rather than `disabled` while busy, so focus is not dropped mid-request.

### m2 (minor): the section disappears on every window focus

`useStudyReviewRead` calls `load(true)` on `focus`/`visibilitychange`, which sets the view to `loading`. DueChecks renders nothing while loading, so on every return to the tab the section vanishes and reappears, and Ready moves up and down. Any focus inside the section is lost. Fix: keep the last ready rows while reloading in DueChecks. For example, render from the last `ready` data until a new `ready`, `unavailable` or `error` arrives; an `unavailable` result must still clear the rows at once.

### m3 (minor): an open issue from B7 is dropped

B7 open issue 3 ("Owner or T14: Practice questions are Markdown; the guided heading shows them as text") is neither resolved nor carried into the B8 open issues. Fix: add it to the B8 open issues (owner decision or T16), so it is not lost before T17.

### m4 (minor, owner copy): the fixed "12 h after review" and the leftover "scheduled task" wording

The caption says "12 h after review" even when `origin.delay_s` is several days. The text is literal AC-45, but it is not always true. Separately, `companion.scheduleLocation` still says "The scheduled task belongs to this conversation" under the new title "Saved as a scheduled chat job (not a work item)". Both are recorded as owner questions or deviations. Fix: owner decision. "at least 12 h after review" is always true, and the body could say "scheduled chat job". No code change is required for S1 sign-off.

## Obligations for later tasks (confirmed open)

- T15: measure Due checks and the Continue chips at 320 px in Chromium (no horizontal scroll, boxes of at least 44 px).
- T16: document Due checks, the Continue labels, the Practice caption and deviations 2–6. Amend FIRST_SLICE §8.7 or the features contract so that the Due checks row, not the check view, acknowledges `opened`.
- T17: `chat-idle-recovery` (test:node), `explainer-workspace-delivery` (6) and `handoff-effect-replay` (2) still keep `check:fast` red. They are pre-existing.

## Verification

Fix range `a265427..f086005` (one commit, `f086005`; web only: `DueChecks.tsx`, `web/tests/study-review-due-checks.spec.tsx`, plus the notes file). I did not change any product code.

### M1 (major): resolved

- The visible failure line is a `failed` state rendered as `<p class="text-sm text-destructive">` under the heading, inside the section. It is cleared by `setFailed(false)` when the next action starts. The polite `role="status"` announcement is kept.
- On timeout, the local timer sets `timedOut = true` before `controller.abort()`. The catch now returns early only for `aborted && !timedOut` (unmount or scope change) or a stale scope. A timeout skips the 409 and denial refresh and takes the failure path, so both the visible line and the announcement appear. On unmount, `timedOut` stays false and nothing is reported. A scope change still returns through `isReviewScopeCurrent`.
- Tests:
  - The existing failure test now checks that the text inside the region is visible.
  - The new fake-timer test makes the POST hang until it is aborted. After 10.5 s it checks the visible line and the status text, checks that the buttons are re-enabled, and checks that the line is gone after the next press.
  - The new unmount test checks that nothing is reported after an unmount.
  - Against the old component, the timeout assertions cannot pass, because the old catch returned on `signal.aborted`.

### Minor follow-ups (checked; not blocking)

- **m1 (focus):** fixed. The buttons use `aria-disabled` while busy. `run` already ignores a press while busy, and the test checks that only one POST is sent. Focus moves to the next row's Open link, else the previous row's, else the heading. When the list empties, focus goes to a `tabIndex=-1` confirmation line. The `[settled]` effect runs after the commit that removes the row, and React sets the section refs to null when the section unmounts, so the fallback chain reaches `emptiedRef`.
- **m2 (vanishing on focus):** fixed. `rows` keeps the last `ready` data through `loading`, and clears at once on `unavailable` or `error`.
  - The render-time `setRows` settles in one extra render: `view` is a state object, so `view.data` is referentially stable.
  - Both mount sites (`StudyReviewInbox.tsx:48`, `responsibilities/Inbox.tsx:316`) key `DueChecks` by `principal:workspace`, so kept rows cannot leak across a principal or workspace change.
- **m3, m4:** carried into the B8 open issues (B7 issue 3 for Markdown questions; owner copy for "12 h" and "scheduled task"). This is acceptable, since m4 asked for no code change.

### New problems

None at blocker or major level. Two nits are noted for T15/T16 and need no action now:

- When the list empties, the confirmation is both focused (read on focus) and announced by the polite region. A screen reader may say "Reminders stopped" twice.
- If `load(true)` leaves the view in `loading` without starting a read (hidden tab, or a scope that has briefly stopped being current), the last rows stay visible until the next read. Actions on them are still guarded by `isReviewScopeCurrent`, and the server answers 404 for a revoked workspace.

### Commands and results

| Command | Result |
| --- | --- |
| `cd web && npx vitest run tests/study-review-due-checks.spec.tsx tests/responsibility-inbox.spec.tsx tests/study-review.spec.tsx tests/guided-review.spec.tsx tests/companion-conversation.spec.tsx tests/practice-workflow.spec.tsx tests/companion-turn.spec.tsx` | 7 files, 329 passed |
| `npm run check:fast` | contracts, architecture and typecheck pass. It stops at `test:node`: 1623 passed, 1 failed. The failure is the pre-existing `chat-idle-recovery` test recorded in B7 and B8. |
| `npm run lint` | 0 errors, 52 warnings (pre-existing). `npx eslint` on the two touched files: clean |
| `npm run i18n:check` | parity OK, audit strict 100% |
| `python scripts/check_architecture.py` | "Architecture boundaries: OK" |
| `timeout 300 lint-imports` | 5 kept, 0 broken |

**Verdict:** M1 is resolved. All B8 findings are resolved or carried, as agreed. B8 is approved.
