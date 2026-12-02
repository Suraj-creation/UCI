# S1 "Verified later check": first-slice specification

| Field | Value |
| --- | --- |
| Status | **Approved by the owner on 2026-11-26** (OD-20, [OWNER_DECISIONS_2026-11-26.md](./OWNER_DECISIONS_2026-11-26.md)); reconciled the same day with the owner's approved [continuation brief](./S1_CONTINUATION_PROMPT_2026-11-26.md) (OD-5 purge, account-wide OD-17, OD-2 bounded retry, D-6 pilot protocol and canary, AC-64 to AC-67). Reconciled on 2026-11-27 with the owner's approved [hardening brief](./S1_HARDENING_PROMPT_2026-11-27.md) (OD-5 copy disposition settled, AC-48 (b), AC-45 caption, shadow as observation, current authority at every new native write, one settlement path, restore from paired Practice inventory, complete verification, the D-6 "due check opened after availability" measure, AC-16, AC-57, AC-68 to AC-81, T19 to T23; [OWNER_DECISIONS](./OWNER_DECISIONS_2026-11-26.md#hardening-clarifications-2026-11-27)). Where a brief resolves an ambiguity, the brief wins, and the 2026-11-27 brief wins over older text. |
| Parent document | [ARCHITECTURE.md](./ARCHITECTURE.md) §0.3, §13.4, §14, §15, §17.3–§17.4 |
| Code analysed | `d5c45ac` (code identical to `b63d235`). Every `path:line` below is at that revision. |
| Research inputs | [R3](./research/R3-runtime-reconstruction.md), [R4](./research/R4-learning-evidence-path.md), [R5](./research/R5-coworker-work-path-and-reconciliation.md), [R6 §4–§5](./research/R6-prior-programme-decisions.md), [R8](./research/R8-gap-fill.md) |
| Date | 2026-11-25 |

Evidence tags follow ARCHITECTURE.md §1.2: [code], [test-run], [test-exists], [doc], [inference], [decision]. Capability evidence levels are **L1** (frontend affordance), **L2** (controlled receiver, fixture model, synthetic clock or fake provider passes) and **L3** (live in a deployed topology). Vocabulary is the canonical programme vocabulary of R6 §5 plus the terms defined in ARCHITECTURE.md §1.3. This document defines two terms of its own:

| Term | Definition |
| --- | --- |
| **Binding** | Which owner grades a guided review's later check. `practice`: the Practice owner grades a re-attempt of the pinned Practice entry. `private`: the existing private check, answered against a held-back generated question. Fixed when the guidance row is created. |
| **Outcome link** | One row of `study_review_check_outcomes`. It joins a review revision (and the offer it came from) to the Practice event its check produced. ARCHITECTURE.md §1.3 defines the concept; this is its S1 record. |

---

## 1. Summary, status, scope and non-goals

### 1.1 Summary

S1 turns the delayed check of a guided review into a **native, graded, labelled Practice re-attempt** when the review came from a Practice-sourced Study Suggestion. Practice grades and schedules it; an outcome link joins the Practice event to the review and the offer. The check view offers no hint or reference, but the reference stays retrievable from the review result, its download and the question notebook, so the event is recorded `aid = none_offered`, `reference_access = retrievable` and is never classified as independent (ARCHITECTURE.md §5.2, §5.4). The learner can opt in to an **in-app due notice** that respects a quiet window and a daily cap of one and never moves a due date. Other reviews keep the private check, with the held-back question hidden from the result page and download until the check, plus an optional self-assessment. S1 also repairs six executor defects: the lease is never renewed (R5 G4); a restarted owner waits out old leases; the ledger runs in DELETE journal mode (R6 M1); a provider timeout leaves the review in `stop_not_confirmed`, which no action leaves (F14); spend per review is unbounded through `retry` (F15); and nothing stops a second process from running the loop on the same store (F16). It rechecks account access per member on every poll, so a disabled account, an applied learning policy or an archived workspace is fenced like a removed member (F13). It unmounts `cron` for Coworker sends and learning-policy accounts, skips existing cron jobs of those accounts, and repairs cron's cancel-during-run re-arm (OD-7). It refuses pilot membership for a recorded age below 18 (OD-22). It adds the student entitlement seam, switched off.

S1 adds no student access, no external delivery, no new parent state, no model call and no Mastery write.

### 1.2 Status

Approved 2026-11-26 and reconciled with the continuation brief (see the header). Implemented and whole-slice reviewed at `08572e7`; release hardening follows the 2026-11-27 hardening brief (§13 T19 to T23), and fresh T17 evidence is produced on the final launch candidate after it. Four milestones stay separate: implementation pushed, exact-candidate fixture verification, the live one-adult canary (X3) and the measured D-6 pilot. Entry gate G1 (§3.1) lists the owner decisions recorded before any code was written. The §14 questions that were blocking (Q1–Q3) are answered by the architect; Q2's answer depends on OD-21.

### 1.3 Scope

| In scope | Notes |
| --- | --- |
| Adult members of both operator pilots (`learning-offers-pilot.json` and `study-review-pilot.json`) on the T1a profile | Native auth, one worker, no reload, qualified SQLite and storage (ARCHITECTURE.md §12.5) |
| Practice-sourced reviews: practice binding | Objective items are graded by Practice. Prose items are self-rated, as in native Practice. |
| Chat- and Mastery-sourced reviews, and every review when `native_check` is off: private binding | Held-back question hidden until the check; optional self-assessment |
| Due notices with opt-in, window, daily cap, suppression reasons, shadow counts | In-app only: Inbox "Due checks" and Continue |
| Study-review ledger schema v3 (in-place upgrade with pre-upgrade copy and restore fencing), WAL with `synchronous=FULL`, lease renewal, restart closure under a store lock, provider-timeout handling with bounded automatic retry, per-member access recheck, reserved-token ceiling per account across all enrolled workspaces | OD-1, OD-2, OD-17, OD-21 |
| Pilot age check: refuse a member whose `learner_profile.age` is below 18 before inspecting the work source or selecting a worker | OD-22 |
| Practice provenance: `origin` in `outcome_json`, last-review label | OD-3 |
| Outcome-link retention of 180 days, erasure on account deletion | OD-5 |
| Cron: unmounted for Coworker sends and learning-policy accounts inside `compose_enabled_tools`; existing jobs of learning-policy and learner-preset owners skipped; re-arm repair; Coworker notice relabelled | OD-7 |
| `deeptutor/multi_user/entitlements.py`, the adapter seam, setting `learner_entitlements_enabled` (default `false`) | Negative tests only (§12) |
| Operator-only aggregate summary and outcome-link verification | Admin routes, identifiers and counts only |

### 1.4 Non-goals

Students and learning-policy accounts; teacher and guardian surfaces; Mastery-bound checks or any `record_assessment` call; standing requests and a product clock (OD-8); external delivery; the S2 fold; payer ceilings; Chat admission, model selection or adult tool changes beyond the `cron` unmount; offer evaluation changes; cross-workspace notice hints (Q11); multi-worker, PocketBase or macOS.

### 1.5 Code facts that refine the architecture summary

Found while reading the code S1 changes. Each refines an implementation detail, not the architecture; choices are listed in §14. F13–F20 were found or confirmed during the independent review ([REVIEW_DISPOSITIONS.md](./REVIEW_DISPOSITIONS.md)).

| # | Fact at `d5c45ac` | Consequence in this plan |
| --- | --- | --- |
| F1 | Practice `version` increments on **every** review, not only on a content edit: `schedule()` returns `version + 1` (`services/practice/scheduler.py:59`), and `review()` refuses a mismatched version (`services/practice/storage.py:373-376`) [code]. | A check cannot pass a version captured at scheduling, because a native review before the check (AC-5) would always conflict. Staleness is decided by the review's **content digest** (question, options, key, explanation; `app/study_review_learning_source.py:37-53, 152-161`). The port reads the current version immediately before the write (§6.1, Q1). |
| F2 | The learning pin stores `{kind, resource_id, item_id, evidence_id, offer_id, offer_version, digest, source_title}`. It has no signal revision (`api/routers/study_reviews.py:217-238`) [code]. | `signal_revision` is stored as `NULL` in S1; `offer_id` and `offer_version` join the offer row (Q4). |
| F3 | No Practice history view exists. `PracticeSession.tsx` loads one question and its `state` (`web/components/learning/practice/PracticeSession.tsx:162, 200`); the router exposes no event list (`api/routers/practice.py`) [code]. | The origin label is shown as a "Last review" caption from a new `state.last_review` field (Q15). |
| F4 | The guided question split is decided when practice starts (`study_review_guidance.py:38`) and the response array is sized from it (`:56-70`) [code]. | Binding is fixed when the guidance row is created, not when the check is scheduled (Q3). |
| F5 | The pilot model is strict with `extra="forbid"` and `version: Literal[1]` (`app/study_review.py:84-86, 106-112`) [code]. | A new key is backward-incompatible for older code. Rollback below S1 code removes the new keys first (§11). |
| F6 | `claim()` re-claims an expired lease without ending the earlier attempt row (`study_review_ledger.py:669-711`) [code]. | `claim()` closes it with `close_basis='lease_expired'`. |
| F7 | `_transaction` sets `synchronous=FULL` but never sets `journal_mode` (`study_review_ledger.py:272-276`) [code]; R6 M1 observed DELETE [doc]. | WAL is set once at open, before the first transaction. |
| F8 | `compose_enabled_tools` always appends `cron` unless a built-in whitelist excludes it (`agents/_shared/tool_composition.py:264-277`). `apply_learning_policy` blanks requested tools only (`multi_user/learning_access.py:69-95`). The product chat passes `allowed_builtin_tools=None` (`services/session/turns/executor.py:976`) [code]. | Learning-policy accounts mount `cron` today [inference; verified by AC-19]. The loop pipeline suppresses it. |
| F9 | A Coworker send reaches the server as an ordinary chat turn. The payload carries no surface marker (`web/features/chat/ChatStateAdapter.tsx:4165`; `services/session/turns/request_preparer.py:203-206`) [code]. | A config key `origin_surface: "coworker"` is added. It can only remove a tool (Q14). |
| F10 | The packaged audit asserts that native Mastery and Practice records are unchanged after guided practice and recall (`web/tests/e2e/offer-review.audit.ts:151-173, 332-333, 438-439`) [test-exists]. | That audit stays valid only with `native_check=false`. A separate native-check audit is added (T15). |
| F11 | Guided actions write no `study_review_receipts` row; idempotency is the version plus last-command fingerprint (`study_review_ledger.py:595-600`) [code]. | Guided commands gain a client `command_id` and a receipt row with action `guided:<action>`. |
| F12 | Baseline in this pass: `tests/responsibility/test_study_review_guidance.py`, `tests/api/test_continue.py` and `tests/api/test_practice.py` gave 45 passed; `web/tests/guided-review.spec.tsx` and `study-review.spec.tsx` gave 23 passed; `scripts/check_architecture.py` reported `Architecture boundaries: OK` [test-run]. | These are the regression baseline for every task in §13. |
| F13 | The loop's eligible set is built from pilot members only (`app/study_review.py:355-363`), and `fence_ineligible` fences only pairs missing from it (`study_review_ledger.py:853-874`). A disabled account, an applied learning policy or an archived workspace is caught only after `claim()` inserts an attempt and increments `attempts` (`:669-711`), when `_work`'s first `current_account` recheck raises (`app/study_review.py:379-387, 484-495`) [code]. | Each poll rechecks `current_account` per listed member and removes definite denials before `fence_ineligible`, the claim and notice suppression (§8.4, §8.6). |
| F14 | A provider timeout or exception while the call is outstanding calls `finish(stop_confirmed=False)` (`app/study_review.py:436-439, 458-462, 507-513`), which fences the revision to `stop_not_confirmed` (`study_review_ledger.py:933-940`). No action (`retry`, `cancel`, `request_changes`, `_CONTROL_STATES` at `:60-73`) and no claim leaves that state [code; REVIEW-systems-correctness Probe A]. | For this no-tool, no-effect work kind a timeout closes `fenced_no_effect`, usage held, and the revision becomes `failed/provider_unavailable`, retryable (OD-2; §8.2). |
| F15 | `action('retry')` resets `attempts` to 0 (`study_review_ledger.py:1013-1018`); `request_changes` adds a revision with fresh attempts; only three open reviews per member are capped (`_MAX_OPEN`, `:34`) [code]. | An account-wide rolling 24 h reserved-token ceiling in `reserve_usage`, summed across all the account's enrolled workspaces (§8.2, OD-17 as clarified 2026-11-26). |
| F16 | `owner.study_review_ledger()` checks the configured topology but takes no lock (`services/responsibility/owner.py:292-319`); the canonical `owner.lock` is taken only when Responsibilities is not `off` (`:321-325`) [code]. | `StudyReviewService` holds a non-blocking kernel lock on `study-reviews.lock` (§8.2). |
| F17 | Two existing readers consume `practice_review_events`: Practice analytics count every event as a review (`services/practice/analytics.py:36-39`), and the notebook queue projection shows the latest event's answer and rating (`services/session/sqlite_store.py:4497-4503`) [code]. | Decided: both keep reading check events unchanged; they are the learner's own Practice reviews. The operator summary separates check events by origin (§6.5, AC-52). |
| F18 | The pinned Practice source includes "Reference answer:" and "Explanation:" passages (`app/study_review_learning_source.py:36-53`); the result page and download show the citations (`StudyReviewResultPage.tsx:98-100`; `api/routers/study_reviews.py:690-697`); `GET /api/question-notebook/entries/{id}` returns `correct_answer` (`api/routers/question_notebook.py:48-59, 442`) [code]. | Every S1 check is recorded `reference_access = 'retrievable'`; the caption says "no hints in the check", never "no hints available" or "unaided" (§5.4, AC-45). |
| F19 | Cron chat jobs build `UnifiedContext` directly and run the global turn engine, bypassing `apply_learning_policy` and model grants (`services/cron/executor.py:133-165`) [code]. | The executor skips jobs whose owner currently has a learning policy or the learner preset (status `skipped`, error `learning_policy`), T11. |
| F20 | `compose_enabled_tools` appends `cron` for every pipeline that calls it, including the question pipeline (`agents/question/pipeline.py:1607`), which does not filter afterwards; the research pipeline filters by allow-list (`agents/research/pipeline.py:2142-2146`). `get_current_user()` falls back to the local admin when no user context is bound (`multi_user/context.py:22-23`) [code]. | Suppression lives in `compose_enabled_tools`, from an explicit owner-policy argument derived from the turn's recorded owner, so a missing context fails closed (T11, AC-19). |

---

## 2. End-to-end journey

### 2.1 Actors

The only actor is an **adult pilot member** (the learner). S1 has no teacher or guardian step: no teacher model exists (R4 §7), and a guardian sees nothing of this work, as today. Owners named in the table are the **offer store** (`LearningOfferService` and `learning-offers-v1.sqlite3`), the **study-review owner** (`StudyReviewService` and `StudyReviewLedger` in `study-reviews-v1.sqlite3`), the **Practice owner** (`PracticeStore` in the workspace's `chat_history.db`) and the **web client**.

### 2.2 Main journey: Practice-sourced, objective item, reminder on

Preconditions: the member is in both pilots; `study-review-pilot.json` has `native_check: true` and `due_notices: "visible"`; the device time zone is Europe/London.

| # | Time | What the UI shows | What is persisted | Owner |
| --- | --- | --- | --- | --- |
| 1 | Mon 19:05 | Study Suggestions: "Review: derivative of ln x (Practice, due since Sunday)" with its why line. Unchanged. | `offers` row `shown` | Offer store |
| 2 | Mon 19:06 | Learner accepts. The brief is shown and admitted through `POST /api/study-reviews/offers/{offer_id}`. Unchanged. | Review item, revision 1 `queued`, admission receipt | Study-review owner |
| 3 | Mon 19:06–19:08 | "Preparing…", then Ready in Inbox and Continue. The executor renews its lease every 60 s. | Attempt row stamped with the owner incarnation; checkpoints; usage reserve and settle; `ready` | Study-review owner |
| 4 | Mon 19:10 | Learner starts guided review. The first command creates guidance with `binding='practice'`. Up to three generated questions are practice; help and reveal are recorded. | `study_review_guidance` row, version 1 onward, receipts `guided:*` | Study-review owner |
| 5 | Mon 19:20 | After the last comparison, the schedule step reads: "Your check is the original Practice question, with no hints in the check, from Tue 07:20." Below it: "[ ] Remind me in AVEN (08:00–21:00, Europe/London) · Change hours". The learner ticks the box and selects **Schedule check**. | Guidance `scheduled`, `due_at = Mon 19:20 + 12 h`, `remind=1`, `window_json`. Notice row `deferred/quiet`, because 07:20 is before 08:00. | Study-review owner |
| 6 | Tue 08:00 (≤ one 2 s poll later) | Inbox shows **Due checks (1)**: "Check from guided review · scheduled Mon 19:20 · due since 07:20". Continue lists it first on every device, with no title, source or reference. | Notice `available`, `available_at`, `available_day='2026-11-24'`-style local date | Study-review owner (loop) |
| 7 | Tue 08:14, phone | The learner selects **Open** on the Due checks row. The row acknowledges the notice (`opened`) and navigates with entry `due_checks`; the check page then records one open action (§6.2). The page shows only the Practice question (safe Practice Markdown and math under a semantic heading) and its options: no hint, reveal, source link or reference. An optional one-tap "How sure are you?" (1–4). **Submit check**. | Notice `acknowledged`; the first `check_open:due_checks` receipt of the revision (§6.2, the D-6 open measure) | Study-review owner |
| 8 | Tue 08:14 | Server runs §2.4. The page shows "Saving to Practice…", then the comparison: the learner's answer, the reference, and "Recorded in Practice: Good. Next due Fri 28 Nov." | tx1: receipt, guidance `submitted`, outcome link `pending`. Practice: one `practice_review_events` row with `origin`. tx2: outcome `recorded`, guidance `checked`. | Study-review owner, then Practice owner, then study-review owner |
| 9 | Later | The Practice question view shows "Last review: Check after guided review · no hints in the check · 12 h after scheduling", where "12 h" is the recorded `origin.delay_s` in localized units (here `delay_s` 43,512 s, about 12 h 5 min, shown as "12 h"; a check submitted 50 h after scheduling shows "2 days"); a legacy record without a usable delay shows the caption without the elapsed part (AC-45 as amended 2026-11-27). | None (read) | Practice owner |

### 2.3 Variants

| Variant | Behaviour |
| --- | --- |
| **V1 Native practice before the check** | The learner reviews the same entry in Practice on Tue 07:50. On the next native sweep (at most 60 s) the notice becomes `suppressed/superseded_by_native`. The check stays available in Continue, labelled "You practised this in Practice on Tue 07:50. You can still take the check." On submission the outcome link records `preceded_by_native = 1`. |
| **V2 Prose item** | Practice cannot grade the item (`answers.py:9-19` returns `None`). **Submit check** moves to `submitted` and shows the reference with "How did you do?" (`again`, `hard`, `good`, `easy`, labelled as in Practice). The rating creates the outcome link and the Practice event with `self_report=true`. The caption is "Self-rated check after guided review · {elapsed} after scheduling" (elapsed from the recorded `origin.delay_s`, AC-45), and the event is classified `self_report`, because the rating is given after the reference is shown (ARCHITECTURE.md §5.2). |
| **V3 Incorrect objective answer** | The port derives `again` from `check_answer` (T2 `objective_rating`); Practice re-checks the answer and refuses any other rating with `ValueError` (`storage.py:379-382`; HTTP 422 at `api/routers/practice.py:259-260`). Practice never picks the rating itself. The comparison reads "Recorded in Practice: Again. Next due in 10 minutes." |
| **V4 Private binding** (chat- or Mastery-sourced, or `native_check=false`) | While a check can still happen, the result page and the download omit the held-back question and show "One question is held back for your later check." After the check, the page shows the reference and offers "How did it go?": Got it, Partly, Not yet. The choice is saved once. Nothing is written to Practice. |
| **V5 Reminder off** | No notice row. The check is still listed first in Continue when due. A shadow row records when a notice would have been released. |
| **V6 `due_notices: "shadow"`** | The remind control is not shown. Every scheduled check gets a shadow row only. Shadow is observation: a reminder opportunity of an already opted-in check that passes while shadow is in force is recorded on its shadow row and stays unreleased after a switch to `visible`; the check itself stays reachable in Continue (§8.4, AC-77). |
| **V7 Practice unreadable at submit** | "Practice is temporarily unavailable. Your check is still due." Nothing is written. The answer stays in the field. |
| **V8 Offline after Submit** | The client keeps the command ID and the draft in `sessionStorage`. On reconnect it calls `GET /api/study-reviews/commands/{command_id}`. If the receipt exists it shows "Check saved", then reloads. It never resends automatically. |

### 2.4 Check submission sequence

This refines ARCHITECTURE.md SD-1 with the version rule of F1 and the exact boundaries.

```mermaid
sequenceDiagram
  autonumber
  participant UI as GuidedReviewPage
  participant API as study_reviews router
  participant Port as PracticeCheckPort (app)
  participant L as StudyReviewLedger
  participant P as PracticeStore
  UI->>API: POST /{id}/guided {command_id, revision, version, action: check, answer, confidence?}
  API->>API: native proof, pilot member, write window, exact revision, pin digest current
  API->>Port: check_item(workspace, pin)  (read-only)
  Port->>P: read_check_item(entry_id) mode=ro
  P-->>Port: question, type, options, key, state version, withdrawn
  Port-->>API: item, objective grade, preceded_by_native_at
  API->>L: tx1 submit_check: receipt, guidance submitted, outcome pending with the frozen payload (answer, rating, self_report, origin_json), notice ack or suppress
  L-->>API: committed (native_request_id, frozen payload)
  API->>Port: record(op built only from the outcome row)
  Note over Port,P: one asyncio.to_thread closure, holding the per-key lock of native_request_id (§8.1, AC-64)
  Port->>L: read the link: continue only while it is pending
  Port->>Port: recheck access (current_account plus pilot membership), re-resolve pin digest, read current Practice version
  Port->>L: note_access_check: persist access_checked_at on the pending link (content-free)
  Port->>P: review(entry_id, native_request_id, version, rating, answer, origin)  BEGIN IMMEDIATE
  alt recorded
    P-->>Port: outcome (rating, correct, due_at)
    Port->>L: tx2 record_outcome in the same closure, before the key is released: recorded, scrub pending_answer, guidance checked
  else version race (another tab reviewed natively)
    Port->>Port: re-read version and retry, at most 2 times
  else digest changed, entry deleted, payload mismatch, or access definitely lost
    Port->>P: read_event(native_request_id)
    alt event exists under the key
      Port->>L: tx2 record_outcome with late = 1, keeping any persisted access_checked_at (and an integrity log if the payload differs)
    else no event
      Port->>L: refuse_outcome(native_conflict or access_lost), guidance checked, committed before the key is released
    end
  else transient (SQLite busy, I/O)
    Note over API,L: outcome stays pending, and the loop reconciles every 2 s poll
  end
  API-->>UI: projection (reference, outcome state)
```

### 2.5 Narrow screens, keyboard and announcements

| Concern | Behaviour |
| --- | --- |
| 320–767 px | One column. The check view, the schedule step and the Due checks list fit at 320 px with no horizontal scroll. Option rows and every button are at least 44 × 44 px (the existing `min-h-11` pattern in `GuidedReviewPage.tsx`). The "Change hours" control opens inline, not as a side panel. Long questions wrap (`[overflow-wrap:anywhere]`, as today). Real-browser coverage at 320 px includes the guided question and earlier comparison steps with a long prompt and with math, with no horizontal overflow and controls of at least 44 px (AC-80); the `StudyReviewInboxPage` Ready-filter path of Due checks is audited with a fixture or its exclusion is recorded exactly (AC-80). |
| Question rendering | The stored guided question (practice steps, comparison and the check) renders through the existing safe Practice Markdown and math renderer, under a semantic heading that receives focus as §2.5 "Keyboard" says. Rendering adds no cue: in `due` the cue-free contract of §6.1.2 still holds (AC-81). |
| Keyboard | Every action is a button, link, radio or checkbox in tab order. In the check textarea, Ctrl or Cmd+Enter submits and Enter inserts a newline. Option groups are a `fieldset` with a `legend` (the Practice pattern at `PracticeSession.tsx:276-277`). After any submit, focus moves to the next heading: the comparison heading after a check, the rating group after a prose check, the outcome line after a rating. Escape closes the "Change hours" disclosure and returns focus to its toggle. No hover-only control. |
| Live region | One `aria-live="polite"` region on the guided page announces: "Check scheduled for {date}", "Reminder on" or "Reminders stopped", "Saving to Practice", "Recorded in Practice: {rating}, next due {date}", "Not recorded in Practice", "Check saved" (after recovery). The Inbox Due checks section announces only results of the learner's own actions ("Reminder dismissed", "Reminders stopped"), never background poll changes. No `assertive` announcements in S1. |
| Cue hiding | In `due`, the server returns no title, source title, label, href, hint or reference (existing rule at `study_reviews.py:600-609`). The client keeps its defensive scrub (`web/features/study-review/api.ts:118-130`) and extends it to `check.options` only being present for the practice binding. |
| Stale actions | A 409 refetches. The stale control is replaced by the current state, for example "This check was submitted on another device at 08:14", with the recorded result. Focus moves to that replacing message (a heading with `tabIndex=-1`), and the polite live region announces it once. |
| Confidence scale | The optional "How sure are you?" chips carry verbal anchors, not bare numbers: 1 "Guessing", 2 "Unsure", 3 "Fairly sure", 4 "Certain". They form a radio group with a visible "Skip" option selected by default. |
| Hours | The window is a per-check snapshot. The client pre-fills it from the last window this browser used (a `localStorage` convenience, wrapped in try/catch) or the 08:00–21:00 default. It is not a saved cross-device preference in S1. |

---

## 3. Entry and exit criteria

### 3.1 Entry criteria (gate G1)

| # | Precondition | Evidence that it holds |
| --- | --- | --- |
| E1–E5 | **Recorded 2026-11-26 ([OWNER_DECISIONS_2026-11-26.md](./OWNER_DECISIONS_2026-11-26.md)).** Owner decisions recorded, as ARCHITECTURE.md §16 recommends them: OD-14 (offers stay a derived per-workspace store), OD-1 (closed domain, WAL and FULL, fold in S2), OD-2 (owner-hosted model-only tier; stop confirmed as `fenced_no_effect` for timeouts and process death), OD-3 (Practice-only native check with origin, aid, reference access, exposure), OD-5 (180-day outcome links, erased with the account; copy and backup retention; keyed `owner_hash`), OD-6 (per-check opt-in in-app notice, 08:00–21:00 default, one a day per workspace), OD-17 (the S1 reserved-token ceiling value; clarified 2026-11-26 as per account across all enrolled workspaces), OD-21 (in-place v2 → v3 upgrade of the closed study-review domain, with restore fencing), OD-22 (pilot age refusal and attestation) | One owner decision record each in the programme ledger |
| E6 | **OD-7 recorded 2026-11-26; job inventory is an operator step.** OD-7 recorded: `cron` unmounted for Coworker sends and learning-policy accounts; existing jobs of learning-policy and learner-preset owners skipped; re-arm repaired; notice relabelled. Inventory of existing Coworker-created cron jobs, and of cron jobs owned by learning-policy or learner-preset accounts, taken before the switch. | Owner decision plus an inventory file kept by the operator (job ids and owner keys only) |
| E7 | **Recorded 2026-11-26.** OD-20: this plan approved; the architect's answers to Q1–Q3 (§14) recorded with it | Owner approval record |
| E8 | Baseline suites green on the build host: the R5 set (847 pytest, 622 vitest) plus F12 | Command output attached to the results record |
| E9 | A qualified Linux T1a host and a cold-backup procedure exist for `study-reviews-v1.sqlite3` and each member's `chat_history.db` (ARCHITECTURE.md §12.7), including the post-restore erasure sweep and the restore-fencing procedure of §5.3 | Operator runbook entry |
| E10 | Adult attestation (OD-22, clarified 2026-11-26): for **every** member, including one with a recorded `learner_profile.age`, the operator records how adulthood was established (method, date, attester) before listing the member with `adult_confirmed: true`. A self-editable profile age is not proof of adulthood; a recorded age below 18 is still refused by the server. | Runbook attestation log (member id, method, date, attester; no documents) |

### 3.2 Exit criteria (gate G2)

| # | Observable evidence |
| --- | --- |
| X1 | Every acceptance case in §10.3 passes at L2 on Linux, with the command output attached. |
| X2 | The packaged audit `offer-review.audit.ts` still passes with `native_check=false`, and the new `native-check.audit.ts` passes with `native_check=true` (Playwright, Linux). |
| X3 | **The one-adult consented Linux canary (§11.3 step 2):** one live provider run on the approved Linux host with one consenting, operator-attested adult in one workspace reaches `ready`, then that learner's check records its original Practice event with origin and provenance (closes claims-audit 6.2 and AC-43; `tests/responsibility/test_study_review_live.py` pattern). Native checks are on for the canary only and reminders stay in shadow. This is the only L3 claim S1 makes. |
| X4 | Rollback rehearsed on a copy: flag off; then code rollback with restore of the pre-upgrade copy through the restore-fencing procedure (§5.3, AC-49); then `verify_outcome_links` with complete coverage on a restored representative cut, with both databases in place (§6.7, AC-74). |
| X5 | Contracts updated in the same change: `spec/backend/api-responsibilities.md` (private study review section), `spec/backend/api-practice.md`, `spec/backend/api-learning-offers.md` (note on notices), `spec/web/features-responsibilities.md`, `spec/backend/multi-user.md` (entitlement seam). |
| X6 | `python scripts/check_architecture.py` prints `Architecture boundaries: OK`; `lint-imports` passes; `cd web && npm run check:fast` passes. **Baseline rule (hardening brief, 2026-11-27):** the failures reported on the S1 candidate (one stale-turn chat test in `test:node`, six `explainer-workspace-delivery` and two `handoff-effect-replay` tests in `test:unit`) are compared on the named pre-S1 base and on the candidate with matching dependencies and fixture setup; inherited failures are recorded separately from regressions, and fixture setup errors separately from both. There is no blanket waiver for a live pilot: X6 stays red until these are cleared by separately reviewable baseline fixes. Any later exception needs an explicit owner decision that names the affected paths, the risk, the scope, an expiry and an owner, supported by that comparative evidence. The German 200 % companion overflow (`companion.audit.ts:1026`, T17 D9) stays a named, separate accessibility finding, tracked apart from X2 and X6. |
| X7 | The existing turn recovery regression set passes: `tests/app/test_waiting_turn_recovery.py`, `tests/app/test_blocked_session_reclaims_itself.py`, `tests/runtime/coordination/test_journal_recovery.py` (ARCHITECTURE.md §17.6). |
| X8 | Journal-mode probe on the upgraded pilot file reports `wal`. |
| X9 | Pilot opening record (continuation brief, 2026-11-26): the owner has named the pilot operator, the qualified Linux deployment, the exact candidate revision, the enrollment dates, and the stop and restore runbook (including the T18 purge and the post-restore erasure sweep); E8–E10 evidence and the applicable G2 cases are attached for that exact candidate. |

**Order of qualification** (continuation brief, D-6). X1, X2 and X4 to X8 run first, on fresh temporary homes and seeded copies of the exact candidate (opening the new code can upgrade the store even with native checks off, so nothing real is opened before the rehearsal). X3 then closes on the one-adult canary. Only after X3 and X9 does the operator enable the measured cohort (§11.3 step 3); G2 is not met before that point. Fixture evidence (X1, X2, X4 to X8) is produced by one complete T17 run on **one exact product revision** (T23); if product code changes after that run, the candidate is requalified, and a documentation-only evidence commit may follow that names the tested product revision.

---

## 4. Owned components

### 4.1 Backend

| File | New or changed | Responsibility in S1 |
| --- | --- | --- |
| `deeptutor/services/responsibility/study_review_ledger.py` | Changed | Schema v3 and migration (§5); WAL at open; pre-upgrade copy; `fence_restored_copy` (§5.3); `renew`; `start_incarnation`; incarnation and `close_basis` on attempts, including `fenced_no_effect`; the account-wide reserved-token ceiling in `reserve_usage`, with the refusal reason decided in the same transaction (§8.2); `purge_copy` for a stopped retained copy (§5.3, T18); `retry` and `request_changes` from an expired `stop_not_confirmed`; guided command receipts; `schedule` with remind, window, notice and shadow; `submit_check`, `rate`, `self_assess`, `set_remind`; `record_outcome`, `refuse_outcome`, `pending_outcomes`; notice methods; `held_back`; `retire_expired` extension; `erase_account`; operator aggregates. The only module in the package allowed `sqlite3` besides `ledger.py` (`scripts/check_architecture.py:258-267`). |
| `deeptutor/services/responsibility/study_review_guidance.py` | Changed | `binding`; `submitted` phase; actions `rate`, `self_assess`, `remind`; question split per binding; projection fields; held-back rule |
| `deeptutor/services/responsibility/study_review_checks.py` | New, pure | `native_request_id`, `notice_id`, `Window` validation, `notice_initial_state`, `notice_release`, `objective_rating`, `origin_record`. Standard library only. No `sqlite3`, no learning or Practice imports. |
| `deeptutor/app/study_review_checks.py` | New | `PracticeCheckPort`: bindability, read-only check item, native supersession read, the Practice write with origin, error mapping, and the single per-key coordination path for every Practice write and every refusal of a link (§8.1, AC-64). Reaches Practice only through `PracticeStore`; reaches the ledger only through objects passed in. |
| `deeptutor/app/study_review.py` | Changed | Store lock `study-reviews.lock` at `start`; pilot keys `native_check`, `due_notices`; pilot age refusal (OD-22); per-member access recheck each poll; incarnation at loop start; heartbeat renewal in `_work`; provider-timeout handling (`fenced_no_effect`); loop steps (notice release, outcome reconciliation, native sweep, erasure sweep); availability reason; `verify_outcome_links`; operator summary |
| `deeptutor/app/learning_offers.py` | Changed | The pilot member check refuses a member whose `learner_profile.age` is below 18 (OD-22), foreground and in the scan. No other offer change. |
| `deeptutor_cli/study_review_cmd.py` | New | Operator commands `deeptutor study-review fence-restore <restored-copy>` and `deeptutor study-review purge-copy <copy>` (§5.3, T18). They obtain the ledger through the owner port (`owner.study_review_ledger()`) and call `fence_restored_copy` or `purge_copy`; they never import the ledger module (`check_architecture.py:268-271`). |
| `deeptutor/services/practice/storage.py` | Changed | `review(..., origin=None)` stored in `outcome_json` and compared on replay; read-only `read_check_item`, `read_native_reviews_since`, `read_first_native_review_after`, `read_event`; `state()` adds `last_review` |
| `deeptutor/services/practice/analytics.py`, `deeptutor/services/session/sqlite_store.py` (`_load_practice_for`) | Read, decided unchanged | Both read `practice_review_events` (`analytics.py:36-39`; `sqlite_store.py:4497-4503`). Check events count as reviews and may be the "last answer" shown in the notebook queue, because they are the learner's own Practice reviews (F17). AC-52 pins this. |
| `deeptutor/api/routers/study_reviews.py` | Changed | Extended guided command and view; notice routes; held-back rule in detail and download; availability reason; operator routes (admin) |
| `deeptutor/api/routers/continue_targets.py` | Changed | `submitted` guided state; notice and outcome fields; superseded label data |
| `deeptutor/multi_user/entitlements.py` | New | Values, `EntitlementStore` (SQLite), `EntitlementReader`. Read only when `learner_entitlements_enabled` is true **and** a caller passes a work kind (none does in S1). |
| `deeptutor/app/container.py` | Changed | `NativeResponsibilityAccess(entitlements=…, entitlements_enabled=…)`; optional `work_kind` keyword on `current` and `current_account`; learner branch consults the reader only with the flag on and a work kind present |
| `deeptutor/services/session/turns/request_preparer.py` | Changed | Pop and validate `config.origin_surface`; carry it as `payload["_origin_surface"]` |
| `deeptutor/services/session/turns/executor.py` | Changed | Put `origin_surface` into `UnifiedContext.metadata` at construction (`:968-985`) |
| `deeptutor/agents/_shared/tool_composition.py` | Changed | `compose_enabled_tools(…, owner_policy: OwnerToolPolicy)` with `OwnerToolPolicy(learning_policy: bool, origin_surface: str \| None)`, a required keyword; it adds `cron` to `suppressed` when `learning_policy` is true or `origin_surface == "coworker"`. A caller that cannot name the owner passes `OwnerToolPolicy.unknown()`, which suppresses `cron` (fail closed) (F20). |
| `deeptutor/agents/loop/pipeline.py`, `deeptutor/agents/question/pipeline.py` | Changed | Build `OwnerToolPolicy` from the turn's recorded owner (`UnifiedContext.metadata`, set by the executor) and pass it to `compose_enabled_tools` (`loop/pipeline.py:752-813`; `question/pipeline.py:1607`) |
| `deeptutor/services/cron/service.py`, `deeptutor/services/cron/repository.py` | Changed | `_run_job` writes post-run state only if the job row still exists (`update_if_present`) |
| `deeptutor/services/cron/executor.py` | Changed | Before a chat job runs, read the owner's current grant and record; if a learning policy or the learner preset applies, return `("skipped", "learning_policy")` without building a turn (F19) |
| `tests/responsibility/evaluation_app.py` | Changed | Crash cut `study-review-crash-cut` at `after_tx1`, `after_practice`, `after_tx2` (process kill, harness only) |

### 4.2 Web

| File | New or changed | Responsibility |
| --- | --- | --- |
| `web/features/study-review/model.ts`, `api.ts` | Changed | Types of §6.10; command IDs; notice client; defensive scrub extended |
| `web/features/study-review/GuidedReviewPage.tsx` | Changed | Schedule step with reminder and hours; check view per binding; rating; self-assessment; outcome lines; live region; `sessionStorage` command recovery |
| `web/features/study-review/StudyReviewResultPage.tsx` | Changed | Held-back notice; Start guided review unchanged |
| `web/features/study-review/DueChecks.tsx` | New | Inbox "Due checks (N)" list with Open, Not now, Stop reminders |
| `web/features/study-review/StudyReviewInbox.tsx`, `web/features/responsibilities/Inbox.tsx` | Changed | Render `DueChecks` above Ready results in both Inbox paths (`Inbox.tsx:314-318`; `StudyReviewInboxPage`) |
| `web/features/continue/ContinueCard.tsx`, `model.ts` | Changed | `submitted` state, "Saving to Practice…", superseded label |
| `web/components/learning/practice/PracticeAnswerField.tsx` | New | The choice/textarea answer block extracted from `PracticeTurn` (`PracticeSession.tsx:230-311`); used by Practice and the check view |
| `web/components/learning/practice/PracticeSession.tsx`, `web/lib/practice-api.ts` | Changed | Use `PracticeAnswerField`; "Last review" caption from `state.last_review` |
| `web/features/chat/ChatStateAdapter.tsx` | Changed | `submitCompanionText` (`:4165`) sends `config.origin_surface = "coworker"` |
| `web/features/companion/CompanionConversation.tsx` | Changed | Notice text key only (`:683-684`) |
| `web/locales/{de,en,fr,pl,uk,zh}/app.json` | Changed | New and relabelled strings |
| `web/contracts/generated/api.ts` | Regenerated | `npm run contracts:generate` |

### 4.3 Layering check

| Edge introduced | Rule | Result |
| --- | --- | --- |
| `app.study_review_checks` → `services.practice.storage`, `app.study_review_learning_source`, `services.practice.answers` | `app-adapter-direction` forbids only `api` (`.importlinter`) | Allowed |
| `app.study_review_checks` → `services.responsibility.study_review_checks` | Pure module; not a private ledger (`check_architecture.py:258-271`) | Allowed |
| `app.study_review_checks` → `services.responsibility.study_review_ledger` | "canonical ledger is private; adapters must use the owner port" (`check_architecture.py:268-271`) | **Forbidden.** The port receives the ledger object from `owner.study_review_ledger()` and never imports the module. |
| `services.responsibility.study_review_checks` → stdlib (`uuid`, `zoneinfo`, `datetime`, `json`, `hashlib`) | `responsibility-tracking-boundary`; `sqlite3` restricted to private ledgers | Allowed |
| `api.routers.study_reviews` → `app.study_review_checks` | Adapter → application | Allowed |
| `multi_user.entitlements` → `sqlite3`, `multi_user.*` | `no-api-backimports`; `check_architecture.py:236-239` forbids domain → `app` | Allowed; must not import `app` |
| `app.container` → `multi_user.entitlements` | Application → domain | Allowed |
| `agents.loop.pipeline`, `agents.question.pipeline` → `agents._shared.tool_composition` | Existing edges | Allowed |
| `services.cron.executor` → `multi_user.grants`, `multi_user.identity` | Domain → domain | Allowed |
| `deeptutor_cli.study_review_cmd` → `services.responsibility.owner` | Not a ledger import; the fence and purge logic and its `sqlite3` use live in `study_review_ledger.py` (`fence_restored_copy`, `purge_copy`), the only module besides `ledger.py` allowed `sqlite3` in the package (`check_architecture.py:258-267`) | Allowed |
| `web/features/study-review/*` → `web/components/learning/practice/PracticeAnswerField` | `feature-domain-does-not-render` applies only to `features/*/(model\|store\|transport)/` (`web/.dependency-cruiser.cjs:22-29`) | Allowed for `GuidedReviewPage.tsx`; `model.ts` and `api.ts` must not import it |
| `web/lib/practice-api.ts` | `lib-does-not-depend-on-ui` | Types only; no component import |

---

## 5. Schema changes

### 5.1 Study-review ledger, schema v3

All statements run in one migration transaction (§5.2). Names not shown are unchanged from v2 (`study_review_ledger.py:75-160`).

```sql
-- 1. Guidance, rebuilt (SQLite cannot alter CHECK constraints)
CREATE TABLE study_review_guidance_v3 (
  id TEXT NOT NULL, revision INTEGER NOT NULL,
  version INTEGER NOT NULL CHECK(version >= 1),
  binding TEXT NOT NULL DEFAULT 'private' CHECK(binding IN ('private','practice')),
  phase TEXT NOT NULL CHECK(phase IN ('question','comparison','scheduled','submitted','checked','finished')),
  position INTEGER NOT NULL CHECK(position BETWEEN 1 AND 3),
  responses TEXT NOT NULL,
  due_at REAL,
  check_answer TEXT,
  submitted_at REAL,
  self_assessment TEXT CHECK(self_assessment IN ('got_it','partly','not_yet')),
  remind INTEGER NOT NULL DEFAULT 0 CHECK(remind IN (0,1)),
  window_json TEXT,                          -- {"tz":"Europe/London","start":480,"end":1260}
  last_command TEXT NOT NULL, updated_at REAL NOT NULL,
  PRIMARY KEY(id, revision),
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((phase IN ('scheduled','submitted','checked')) = (due_at IS NOT NULL)),
  CHECK((phase IN ('submitted','checked')) = (submitted_at IS NOT NULL)),
  CHECK(binding = 'practice' OR phase != 'submitted'),
  CHECK(binding = 'practice' OR (phase = 'checked') = (check_answer IS NOT NULL)),
  CHECK(binding = 'private' OR (phase IN ('submitted','checked')) = (check_answer IS NOT NULL)),
  CHECK(self_assessment IS NULL OR (binding = 'private' AND phase = 'checked')),
  CHECK(remind = 0 OR window_json IS NOT NULL)
) STRICT;
INSERT INTO study_review_guidance_v3
  (id, revision, version, binding, phase, position, responses, due_at, check_answer,
   submitted_at, self_assessment, remind, window_json, last_command, updated_at)
SELECT id, revision, version, 'private', phase, position, responses, due_at, check_answer,
       CASE WHEN phase = 'checked' THEN updated_at END, NULL, 0, NULL, last_command, updated_at
FROM study_review_guidance;
DROP TABLE study_review_guidance;
ALTER TABLE study_review_guidance_v3 RENAME TO study_review_guidance;

-- 2. Outcome links (one per review revision)
CREATE TABLE study_review_check_outcomes (
  id TEXT NOT NULL, revision INTEGER NOT NULL,
  owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
  native_owner TEXT NOT NULL CHECK(native_owner = 'practice'),
  native_request_id TEXT NOT NULL UNIQUE CHECK(length(native_request_id) = 32),
  entry_id INTEGER NOT NULL CHECK(entry_id > 0),
  entry_version INTEGER NOT NULL CHECK(entry_version >= 0),   -- Practice version read at tx1 (audit only, F1)
  state TEXT NOT NULL CHECK(state IN ('pending','recorded','refused')),
  refusal TEXT CHECK(refusal IN ('native_conflict','native_source_unavailable','access_lost')),
  pending_answer TEXT,                       -- frozen at tx1; scrubbed when the link leaves pending
  self_report INTEGER NOT NULL CHECK(self_report IN (0,1)),
  confidence INTEGER CHECK(confidence BETWEEN 1 AND 4),
  rating TEXT NOT NULL CHECK(rating IN ('again','hard','good','easy')),  -- frozen at tx1; every write sends exactly this
  correct INTEGER CHECK(correct IN (0,1)),
  native_due_at REAL,
  origin_json TEXT NOT NULL,                 -- the complete origin record (§5.4), frozen at tx1; replays rebuild the payload from it
  aid TEXT NOT NULL DEFAULT 'none_offered' CHECK(aid = 'none_offered'),
  reference_access TEXT NOT NULL DEFAULT 'retrievable' CHECK(reference_access = 'retrievable'),
  exposure TEXT NOT NULL DEFAULT 'reviewed_reference' CHECK(exposure = 'reviewed_reference'),
  delay_seconds REAL NOT NULL CHECK(delay_seconds >= 43200),
  preceded_by_native INTEGER NOT NULL DEFAULT 0 CHECK(preceded_by_native IN (0,1)),
  access_checked_at REAL,                    -- persisted on the pending link under the key once the in-thread recheck passes, before PracticeStore.review (§8.1 item 2)
  late INTEGER NOT NULL DEFAULT 0 CHECK(late IN (0,1)),  -- recorded after a refusal path found the event under its key
  offer_id TEXT, offer_version INTEGER, signal_revision TEXT,  -- signal_revision NULL in S1 (F2)
  created_at REAL NOT NULL, recorded_at REAL, retain_until REAL NOT NULL,
  PRIMARY KEY(id, revision),
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((state = 'pending') = (pending_answer IS NOT NULL)),
  CHECK((state = 'refused') = (refusal IS NOT NULL)),
  CHECK((state = 'recorded') = (recorded_at IS NOT NULL)),
  CHECK(state != 'recorded' OR self_report = 1 OR correct IS NOT NULL),
  CHECK(self_report = 0 OR correct IS NULL),
  CHECK(state != 'recorded' OR access_checked_at IS NOT NULL OR late = 1),  -- only a late link with no persisted check (an event not written through §8.1) takes the event's reviewed_at as its bound
  CHECK(retain_until > created_at)
) STRICT;
CREATE INDEX study_review_pending_outcomes ON study_review_check_outcomes(created_at) WHERE state = 'pending';
CREATE INDEX study_review_outcome_retention ON study_review_check_outcomes(retain_until);
CREATE INDEX study_review_outcome_owner ON study_review_check_outcomes(owner_id);

-- 3. Due notices
CREATE TABLE study_review_notices (
  notice_id TEXT PRIMARY KEY CHECK(length(notice_id) = 32),
  id TEXT NOT NULL, revision INTEGER NOT NULL,
  kind TEXT NOT NULL CHECK(kind = 'check_due'),
  owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
  due_at REAL NOT NULL, window_json TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('pending','deferred','available','acknowledged','suppressed')),
  reason TEXT CHECK(reason IN ('quiet','cap','stale','superseded_by_native','superseded_by_revision','access_lost','opt_in_off','expired')),
  created_at REAL NOT NULL,
  available_at REAL, available_day TEXT, acknowledged_at REAL,
  UNIQUE(id, revision, kind),
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((state IN ('available','acknowledged')) = (available_at IS NOT NULL AND available_day IS NOT NULL)
        OR (state = 'suppressed' AND available_at IS NOT NULL AND available_day IS NOT NULL)),
  CHECK((state = 'acknowledged') = (acknowledged_at IS NOT NULL)),
  CHECK((state IN ('deferred','suppressed')) = (reason IS NOT NULL))
) STRICT;
CREATE UNIQUE INDEX study_review_notice_daily ON study_review_notices(owner_id, workspace_id, available_day)
  WHERE available_day IS NOT NULL;
CREATE INDEX study_review_open_notices ON study_review_notices(due_at)
  WHERE state IN ('pending','deferred','available');
CREATE INDEX study_review_notice_scope ON study_review_notices(owner_id, workspace_id, state);

-- 4. Shadow notices (measurement only, §9.4)
CREATE TABLE study_review_shadow_notices (
  id TEXT NOT NULL, revision INTEGER NOT NULL,
  owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL, due_at REAL NOT NULL, window_json TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('waiting','would_release','would_cap','closed')),
  would_release_at REAL, would_release_day TEXT,
  PRIMARY KEY(id, revision),
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((state IN ('would_release','would_cap')) = (would_release_at IS NOT NULL))
) STRICT;

-- 5. Erasure candidates (two observations at least 24 h apart, §8.6)
CREATE TABLE study_review_erasure_candidates (
  owner_id TEXT PRIMARY KEY,
  absent_since REAL NOT NULL
) STRICT;

-- 6. Owner incarnations and attempt closure
CREATE TABLE study_review_incarnations (
  incarnation INTEGER PRIMARY KEY CHECK(incarnation >= 1),
  started_at REAL NOT NULL
) STRICT;
ALTER TABLE study_review_attempts ADD COLUMN owner_incarnation INTEGER;
ALTER TABLE study_review_attempts ADD COLUMN close_basis TEXT
  CHECK(close_basis IN ('finished','lease_expired','owner_restart','fenced','stopped','fenced_no_effect'));

PRAGMA user_version = 3;
```

Notes on the DDL [decision]:

- Additions to the ARCHITECTURE.md §13.4 sketch are listed in Q17; each serves a behaviour the sketch already requires.
- The notice CHECK on `available_*` is widened so that an `available` notice that later becomes `suppressed` (access lost, superseded by a later revision) keeps its `available_day`. Without this, suppressing it would free the day and allow a second notice that day, breaking the cap of one.
- A notice suppressed **by the cap** never had a day: it is written `suppressed/cap` with `available_at` and `available_day` NULL. Writing the day would collide with the released notice under `study_review_notice_daily`; a reviewer's probe of the earlier DDL failed exactly so [synthetic-run, REVIEW-systems-correctness Probe B], and this pass reproduced it.
- The daily cap is per `(owner_id, workspace_id, available_day)`: notices are listed only in their own workspace (§6.2), so a per-owner cap would let a notice the learner cannot see in workspace A suppress workspace B's notice.
- `origin_json`, `rating`, `self_report` and `pending_answer` are frozen at tx1. The foreground write and the reconciler build the Practice payload only from this row, so both send identical payloads under one key and Practice's replay comparison cannot raise a false `ReviewConflict` (SYSTEMS-15 in the review). `delay_s` and `preceded_by_native` inside `origin_json` are therefore the values at tx1.
- `close_basis` cannot carry a table CHECK tying it to `ended_at` through `ALTER TABLE`. The ledger enforces it in code. Attempts ended under v2 keep `close_basis = NULL` and are reported as `legacy`.
- `deferred` is set only at creation, when `due_at` falls outside the window. A `pending` notice stays `pending` until it can be released; the release rule decides (§6.1.4). This uses only the transitions of ARCHITECTURE.md §7.3.

### 5.2 Forward migration

Run by `StudyReviewLedger.__init__` on first open by S1 code, independent of `native_check` (Q2).

1. Open a plain connection (no transaction). Read `application_id` and `user_version`. If they are `(0x41565256, 3)`, set WAL (step 7) and return.
2. Accept only `(app, 1)` with the exact v1 `_SCHEMA` set (existing rule at `:256-258`), `(app, 2)` with the exact v1 set plus the v2 `_GUIDANCE_SCHEMA`, or an empty file `(0, 0)`. Anything else raises `StudyReviewConflict("Incompatible study review store")`. The owner then reports `unavailable`, and nothing is written.
3. If the file is v1 or v2 and contains at least one row in `study_review_items`, write the pre-upgrade copy with `sqlite3.Connection.backup()` to `<file>.pre-v3-<UTC yyyymmddTHHMMSSZ>`, opened with `O_CREAT|O_EXCL`, mode `0600`, in the same qualified directory. Refuse to continue if the copy fails, if the path exists, or if it is a symlink or a Windows reparse point (same test as `owner.py:311-317`). Log `study_review.upgrade` (§9.1).
4. Open the migration connection with `PRAGMA foreign_keys=OFF` (it cannot change inside a transaction), then `BEGIN IMMEDIATE`. **Re-read `(application_id, user_version)` inside the transaction.** If another opener committed v3 in the meantime, `ROLLBACK` and continue at step 7; if the values differ from step 1 in any other way, `ROLLBACK` and restart at step 1. Step 1's read is outside the write lock and is only a fast path.
5. For v2, run §5.1 blocks 1–6. For v1, create the v3 guidance table directly under its final name, then blocks 2–6. For an empty file, run `_SCHEMA`, set `application_id`, then the v3 guidance table and blocks 2–6.
6. Run `PRAGMA foreign_key_check`. Any row aborts with a rollback. Set `user_version = 3`. `COMMIT`.
7. Outside any transaction, run `PRAGMA journal_mode=WAL` and require the result `wal`. The switch fails while another connection holds the file, so a `SQLITE_BUSY` or a result other than `wal` is retried with backoff (5 tries over about 2 s). If it still fails, the open raises `StudyReviewUnavailable("store_busy")`, which availability reports as transient (the next open retries); only a definite incompatibility raises `StudyReviewConflict` and reports `store_incompatible`. `synchronous=FULL` stays per connection (`:276`).

The migration is idempotent: a crash before `COMMIT` leaves v2 intact and a stray copy, which the operator deletes. A crash after `COMMIT` leaves v3, and the next open returns at step 1.

### 5.3 Backward migration

| Situation | Procedure | Loss |
| --- | --- | --- |
| Behaviour rollback | Set `native_check: false`, or `due_notices: "shadow"`, in the pilot file (§11). No schema change. | None |
| Code rollback below S1 | 1. Stop the process. 2. Set `enabled: false` and remove `native_check` and `due_notices` from the pilot file (F5); the old code honours `enabled`. 3. Take a cold copy of the v3 file for audit. 4. With S1 code still installed, run `deeptutor study-review fence-restore <newest .pre-v3-* copy>` (**restore fencing**, ARCHITECTURE.md §12.7): in the copy, every revision `queued`, `working` or `stopping` becomes `cancelled` with reason `rollback_fenced`; every review retired in v3 or absent from it is retired in the copy with content scrubbed; every owner erased from v3, or without a current native record in `users.json`, is erased from the copy. 5. Replace the live file with the fenced copy and delete its `-wal` and `-shm`. 6. Install and start the old code. 7. Set `enabled: true`. | Reviews admitted after the upgrade, guidance progress, notices and outcome links since the upgrade. Revisions that were open in the copy are cancelled, so the old code never re-runs work the learner cancelled after the copy was taken. Offer-store `accepted` rows that point at reviews admitted after the upgrade become dangling references; opening one returns the generic "This review is unavailable." 404. Practice events written by S1 stay in Practice, labelled by `origin`. |
| Partial: keep v3, disable all writes | Set `enabled: false`. Reads stay available until `ends_at`; pending native operations stay pending (§8). | None |

S1 ships no v3 → v2 down-migration script. A down-migration would have to drop outcome links, which OD-5 asks to keep.

**Purging an erased account from a retained copy** (OD-5 as clarified by the [continuation brief](./S1_CONTINUATION_PROMPT_2026-11-26.md), T18, AC-66). Account erasure takes priority over keeping any rollback copy or cold backup. The purge is a separate operator step from restore fencing: `deeptutor study-review purge-copy <copy> --account <owner_id>… [--operator-record <file>]` runs against a stopped copy, within the same erasure window as the live store (§5.7). It:

1. **Verifies the deployment identity source.** The identity source is resolved through the identity module (`deeptutor/multi_user/identity.py`) for the deployment home that holds the live study-review store. It consists of the stored records of `users.json`, parsed strictly as `read_current_native_record` parses them (a parse or shape error refuses), plus the configured bootstrap admin, which the module merges in memory (`_with_bootstrap_admin`, `_env_admin_record`) and never writes to the file. At least one admin must exist in that combined view. The copy must belong to that home (step 2). Every owner in the copy that is **not** named for purge must still have a current native record; any mismatch refuses the whole run. Two cases prove nothing on their own, and in both every named account needs a verified operator record (step 3), or the run is refused: the cross-check is vacuous (the copy holds no owner that is not named, as when the last member of a one-member cohort is erased), or `users.json` holds no record (`{}`, which is legitimate when the only remaining account is the bootstrap admin). An empty file is therefore accepted only together with an operator record. This keeps the existing guard against erasing a copy from the wrong home, and catches a valid-looking but wrong or empty `users.json` even for a one- or two-member cohort.
2. **Verifies the stopped copy and its backup generation.** The copy is a v1, v2 or v3 study-review file (`application_id` and `user_version` recognised), not the live file, with no hot journal and no non-empty `-wal` (a copy that is not cold is refused). Its generation must be identified, and this is also the wrong-home guard. A `<store>.pre-v3-<UTC stamp>` copy must sit beside that home's live store (real path, no symlink). A cold backup may be stored anywhere (real path, no symlink), but must be listed, with the same path and SHA-256, in that home's backup inventory `study-review-backups.json`, kept beside the live store with mode `0600`. The runbook writes one inventory entry at each cold cut: the cut time and, for each file of the coordinated recovery set (the study-review backup, its sidecars, and each paired `chat_history.db` backup with its owner and workspace), its path and SHA-256. A copy that is neither is refused (`generation_unknown`). The home's live-store lock `study-reviews.lock` must be free (the deployment's study-review process is stopped). The command takes that lock, non-blocking, for the whole run, so no process starts and no second purge or fence runs meanwhile (`store_locked`).
3. **Purges only named accounts with evidence.** Each `--account` needs authoritative deletion evidence or an entry in a verified operator record. Authoritative deletion evidence means all of the following: the identity source verified in step 1 holds no current native record for the account; that step's cross-check was not vacuous; `users.json` holds at least one record; and the live store no longer holds the account's rows. A verified operator record is a JSON file with one entry per erased account (`owner_id`, erasure date, the operator who verified the deletion in the deployment's account administration). The command checks its shape, and that each named account appears in it. A missing review row alone, or an empty identity file alone, is never evidence. The command never derives the purge set from absence.
4. **Preserves the copy's schema and creates no other copy.** It opens the copy with a direct connection, never through `StudyReviewLedger` (whose open would migrate a v1 or v2 copy and write another `.pre-v3-*` copy), and deletes the named accounts' rows across the tables the copy's version has, in one transaction with `secure_delete=ON`. It uses no `backup()`, no `VACUUM INTO` and no WAL switch. `application_id`, `user_version`, the `sqlite_master` schema text and the journal mode are the same afterwards.
5. **Inventories the recovery set.** It prints the copy, each SQLite sidecar present (`-wal`, `-shm`, `-journal`) and each paired native Practice backup of the same cut (the members' `chat_history.db` copies), each with a disposition: `purged`, `kept`, or `delete`. **Copy disposition (OD-5, settled by the owner in the hardening brief, 2026-11-27; no decision remains open):** a paired Practice backup of an erased account gets `delete`, because AVEN cannot purge a Practice backup safely; the operator deletes it within the erasure window. When that backup is **shared** (the same file is listed for another owner, or for a workspace of another owner), or when the coordinated recovery cut cannot be proved clean and usable after the removal (for example the copy cannot be read, or the purge cannot be established safely), the affected **cut is retired**: every file of that cut gets `delete`, and the entry is never accepted for a restore again. Unrelated clean cuts (entries that hold no file of the erased account and pass their own checks) are preserved unchanged. The command only classifies; it never deletes a file. The operator deletes under the runbook and then confirms the disposition (restore step "disposition confirmed" below) before any restore from that inventory. The erasure window, the 30/35-day maximum retention, the stopped-copy checks and v1/v2/v3 schema preservation are unchanged. **Inventory update:** after a successful purge of a cold backup, the command rewrites that inventory entry atomically (temporary file, `fsync`, rename) with the copy's new SHA-256, the purge date, the count of purged accounts and each file's disposition. A file marked `delete` stays listed as `delete` until the operator removes it; the next run then marks it `deleted`. When no safe purge could be established the run ends `delete_required` (exit 1), marks every file of the set `delete` and writes nothing to the copy. A pre-upgrade copy has no inventory entry, so nothing is rewritten for it. **Interrupted update (intent marker; H0 review M3):** before it commits any change to a listed cold backup (a purge here, or the fence of `fence-restore`), the command rewrites that inventory entry atomically with an intent marker `pending: {"action": "purge" | "fence", "prior_sha256": <the entry's study-review SHA-256 before the run>, "owner_ids": [<the named accounts>] (purge only), "started_at": <UTC date>}`. The final atomic rewrite of the same run (new SHA-256, dates and dispositions, or the `delete_required` rewrite) removes `pending`. A pre-upgrade copy has no inventory entry and no marker. A process death between the copy's commit and that final rewrite therefore leaves an entry that carries `pending` and a stale SHA-256. **Only a re-run of the interrupted command re-establishes it:** for `action: "purge"`, `purge-copy` of the same copy naming at least the accounts in `owner_ids`; for `action: "fence"`, `fence-restore` of the same copy. That re-run accepts the copy's SHA-256 whether or not it still equals `prior_sha256` (the commit may or may not have happened), re-identifies the copy's generation from its own `application_id` and `user_version`, re-applies its erasure set (idempotently: the named accounts for `purge-copy`, the current erasure set for `fence-restore`) and confirms that no erased account's rows remain, re-derives every disposition from the files present, and only then writes the final entry (the file's SHA-256, `pending` removed). Until that re-run has succeeded, `fence-restore` refuses an entry whose `pending` has `action: "purge"`, and `purge-copy` refuses a re-run that names fewer accounts than `owner_ids` (`inventory_mismatch`). A `fence-restore` re-run for `action: "fence"` does not gate itself: the runbook replaces the live set only after `fence-restore` has exited 0, which is after the entry is re-established. No digest is repaired by hand: an entry whose SHA-256 differs from its file **without** `pending` is unverifiable, stays refused (`inventory_mismatch`) on every run, and the operator retires that cut (AC-73).
6. **Logs counts and dispositions only** (`study_review.copy_purged`, §9.1): no learner content, and accounts as keyed `owner_hash` only.

**Restore and blocked restore.** Every restore goes through `deeptutor study-review fence-restore <copy> [--operator-record <file>]`, run with the process stopped and before `enabled: true`. A restored copy that has not passed it must not be started. The command takes two generations:

- a v1 or v2 **pre-upgrade copy**, for code rollback below S1 (the procedure in the table above);
- a v3 **cold backup**, for a restore on the same S1 code after data loss. T18 extends `fence_restored_copy`, which today accepts v1 and v2 only, to v3, with the same direct opening and the same refusals.

Location, lock and generation follow purge step 2. For both generations the command applies the same fence. Open revisions become `cancelled/rollback_fenced`. Reviews retired in, or absent from, the live store are scrubbed. **Current erasures are reapplied** across every table the copy's version has. The current erasure set is the union of three sources: owners erased from the live store (no review row there, when a live store holding reviews exists); owners without a current native record in the identity source verified as in purge step 1; and owners named in the operator record. When the live store is missing or holds no reviews (a cold restore after loss), the first source is unavailable. An operator record is then required; it may list no owners, which attests that nobody was erased since the cut. **Ownership of a cold cut comes from its paired Practice inventory files too** (hardening brief, 2026-11-27). The owners of a cold backup are the owners in the study-review copy **and** the owners named on its paired Practice inventory files (`role: "practice"`), including an owner with zero study-review rows. Each such owner is checked against the current erasure set: identity absence in the verified identity source, or a name in the operator record. The live-store absence source applies only to owners that held study-review records (a Practice-only owner has no review row to lose, so live-store absence says nothing about them). A current owner with a Practice-only backup stays eligible. An erased Practice-only owner blocks the restore without changing any file, until the operator deletes that Practice backup or retires the cut.

The command refuses, writing nothing, when it cannot establish the current erasure set or cannot verify the cut:

- the copy is from the wrong home, or the identity source fails purge step 1 (`identity_wrong_home`, `identity_unverified`);
- the operator record is required and missing, or does not verify (`erasure_set_unavailable`, `operator_record_invalid`);
- the absent-owner guard trips (more than `max(2, 10 %)` of the copy's owners absent, B2 F1) and no operator record names those owners (`absent_owner_guard`);
- for a cold backup, the cut cannot be verified: its inventory entry is missing or invalid (`generation_unknown`, `inventory_invalid`); a retained file's SHA-256 differs from the approved inventory without an intent marker, or the entry carries a `pending` purge that only a `purge-copy` re-run re-establishes (purge step 5) (`inventory_mismatch`); any paired file of the cut (the study-review backup and every retained paired `chat_history.db`) is not cold: an active SQLite reader or writer lock, a hot journal, or a non-empty `-wal` (`copy_not_cold`); the entry still lists an existing file with disposition `delete`, or the cut is retired (`recovery_set_marked_for_deletion`); the entry lists a paired Practice backup, still present, of an owner in the current erasure set, Practice-only owners included (`practice_backup_of_erased_owner`); or a file was marked `delete` and the operator has not confirmed the disposition (`disposition_unconfirmed`, below).

**Disposition confirmed.** After deleting every file a run marked `delete` (or retiring the cut), the operator confirms the disposition before any restore from that inventory: the operator record passed to `fence-restore` names the cut (`cut_at` and the study-review backup's SHA-256), the operator and the date. **Record format (H0 review m1):** the operator record gains version 2: `{"version": 2, "erased": [<entries as in version 1>], "disposition_confirmed": [{"cut_at", "sha256", "confirmed_by", "confirmed_on"}]}`, where `cut_at` and `sha256` are the entry's cut time and study-review backup SHA-256, `confirmed_by` is the operator and `confirmed_on` an ISO date not in the future. Version 1 (no `disposition_confirmed`) stays valid for every other use. `disposition_confirmed` under version 1, an unknown key or a cut listed twice is `operator_record_invalid`. The command checks that every file marked `delete` is gone (it then reads `deleted`) and that the confirmation matches the entry. Without it, a cold restore from an entry that carries any `delete` or `deleted` disposition is refused (`disposition_unconfirmed`). A cut without such dispositions needs no confirmation. **Implementation (H2):** a listed non-sidecar file that no longer exists counts as `deleted` whether or not a purge recorded it (so deleting the file directly still needs the confirmation), a sidecar is exempt (SQLite removes an empty `-shm` itself), the confirmation names the cut's study-review backup SHA-256 as the inventory lists it when the command runs (a re-run after a fence names the new one), and a retired cut is marked in its entry by `delete_marked_at` and refused (`recovery_set_marked_for_deletion`) whatever its files read.

The command reapplies erasures itself, so the restored store does not wait for the 24 h two-observation erasure sweep (§8.6) before the loop claims. For a cold backup, the runbook then replaces the live store and the paired `chat_history.db` files from the same cut only after the command has verified every retained file's digest and coldness (all paired files cold before the live set is replaced), deletes the live `-wal` and `-shm`, starts the process and runs `verify` with complete coverage (§6.7, AC-74).

If retirement marks a file for deletion, every other cut that lists the same physical file is retired in the same inventory update. This covers distinct paths to one file and different owner labels. A paired Practice file with multiple links cannot be approved for path-only deletion. The operator resolves the linked files before disposing of the affected recovery set. The inventory retains the other dispositions of dependent cuts. A fence resumed from an intent marker reports the re-established copy separately from files whose digests matched the inventory.

A current owner's paired Practice backup must exist, be cold and match its recorded digest. An unexpectedly missing kept file returns `inventory_mismatch` before the command writes anything. Disposition confirmation applies to verified removals, including an erased owner's absent Practice backup. A file marked `delete` or `deleted` must remain absent. The CLI reports listed members by their one-based position in the cut's `files` array, alongside the role, disposition and keyed owner reference. The operator resolves a position in the private inventory.

### 5.4 Practice record shape

No table change. `practice_review_events.outcome_json` gains an optional `origin` object, written only by the server-side port. The HTTP review route ignores any client-supplied `origin`: `ReviewRequest` does not declare the field (`api/routers/practice.py:72-77`), and pydantic drops unknown fields.

```json
{
  "...existing outcome keys": "...",
  "origin": {
    "schema": "aven.guided_check.v1",
    "kind": "guided_check",
    "review_id": "7c1e…",
    "revision": 1,
    "aid": "none_offered",
    "reference_access": "retrievable",
    "exposure": "reviewed_reference",
    "delay_s": 43512.4,
    "preceded_by_native": false
  }
}
```

The object is built once, at tx1, and stored verbatim in `study_review_check_outcomes.origin_json`; `delay_s` is `tx1_time - scheduled_at`. Every Practice write for the link sends exactly this object (§5.1 notes).

`PracticeStore.state(entry_id)` gains:

```json
"last_review": {"reviewed_at": 1764062040.0, "rating": "good", "self_report": false,
                "origin": {"kind": "guided_check", "aid": "none_offered",
                           "reference_access": "retrievable", "delay_s": 43512.4}} | null
```

### 5.5 Pilot profile

`study-review-pilot.json` keeps `version: 1` and gains two optional keys:

```json
{ "version": 1, "enabled": true, "starts_at": "…", "ends_at": "…", "retention_days": 30,
  "native_check": false,
  "due_notices": "shadow",
  "members": [ … ] }
```

`native_check: bool = False` and `due_notices: Literal["shadow", "visible"] = "shadow"`. `due_notices` is an addition [decision] that gives OD-6 its own lever (Q10). The service logs the SHA-256 digest of the raw file and the member count each time a changed digest is loaded (ARCHITECTURE.md §12.6).

### 5.6 Entitlement store (built in S1, used only by tests)

`data/system/learner-entitlements.sqlite3`, created only by `EntitlementStore.issue`. No S1 route, CLI or startup path creates it. The reader opens it `mode=ro` and returns `None` when the file is absent.

```sql
CREATE TABLE learner_entitlements (
  entitlement_id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
  work_kind TEXT NOT NULL CHECK(work_kind IN ('private_study_review','guided_check','study_suggestions')),
  version INTEGER NOT NULL CHECK(version >= 1),
  granted_by TEXT NOT NULL,
  grantor_role TEXT NOT NULL CHECK(grantor_role IN ('guardian','institution_admin')),
  consent_record_id TEXT NOT NULL CHECK(length(consent_record_id) > 0),
  -- no age_band column: the learning policy is the single source of the age band, read at use
  -- (ARCHITECTURE.md §5.6); ages 16-17 have no band until OD-4(a) is decided
  model_profile_id TEXT NOT NULL,
  issued_at REAL NOT NULL, expires_at REAL NOT NULL, revoked_at REAL,
  CHECK(expires_at > issued_at), CHECK(revoked_at IS NULL OR revoked_at >= issued_at),
  CHECK(granted_by != account_id)
) STRICT;
CREATE INDEX learner_entitlement_live ON learner_entitlements(account_id, workspace_id, work_kind)
  WHERE revoked_at IS NULL;
CREATE TABLE entitlement_events (
  entitlement_id TEXT NOT NULL REFERENCES learner_entitlements(entitlement_id),
  version INTEGER NOT NULL, action TEXT NOT NULL CHECK(action IN ('issue','revoke','expire','withdraw_consent','decline','pause','resume')),
  actor TEXT NOT NULL, at REAL NOT NULL,
  PRIMARY KEY(entitlement_id, version, action)
) STRICT;
```

The owner enforces one live entitlement per `(account, workspace, work_kind)` inside the issue transaction, because a partial index cannot compare with `now` (ARCHITECTURE.md §5.6).

### 5.7 Retention

| Record | Kept until | Removal |
| --- | --- | --- |
| Review items, revisions, guidance | Review expiry, at most 30 days (`app/study_review.py:111`) | `retire_expired`, unchanged, with `secure_delete` |
| Notices, shadow rows | Review expiry | Deleted by `retire_expired` with the guidance |
| Outcome link, `recorded` or `refused` | `retain_until = created_at + 180 days` (OD-5) | `retire_expired` deletes rows past `retain_until`, in batches of 16 |
| Outcome link, still `pending` at review expiry | Review expiry | Resolved per §8.1 (`read_event` first): recorded `late` if Practice holds the event, else `refused/native_source_unavailable`; `pending_answer` scrubbed; kept to `retain_until` |
| Any row of a deleted account | Up to 24 h plus one 60 s sweep after the account record disappears (two observations at least 24 h apart, §8.6) | Erasure sweep (§8.6) |
| Pre-upgrade copy | Deleted by the operator no later than 30 days after the upgrade, when every review it holds has expired. Account erasure takes priority (OD-5, confirmed 2026-11-26): when an account in it is erased, the operator runs `deeptutor study-review purge-copy` on the copy (§5.3) within the same erasure window as the live store, or deletes the copy when a safe purge cannot be established | Runbook step; counts and dispositions logged (OD-5) |
| Cold backups (ARCHITECTURE.md §12.7) | At most 35 days; erased accounts are purged from the retained study-review backup within the erasure window, as for the pre-upgrade copy; the coordinated recovery set (that backup, its sidecars and the paired Practice backups) is inventoried; an erased account's paired Practice backup is deleted; a shared backup, or a cut that cannot be proved clean and usable after the removal, retires the affected cut while unrelated clean cuts are kept (OD-5 copy disposition, settled 2026-11-27) | Runbook step: the command classifies, the operator deletes and confirms the disposition; a restore runs `fence-restore`, which reapplies current erasures before the loop claims; a wrong home, an invalid identity source, an unverified operator record or an unverifiable cut blocks the restore (§5.3, OD-5) |
| Practice events written by S1 | Practice's own retention (none today) | Learner's own record; never deleted by AVEN |

---

## 6. API changes

All study-review routes keep the existing guard: `_actor` builds the native actor proof, enters `service.actor` (pilot member, write window for writes, `access.current`, not archived), runs the handler, and re-validates after it (`api/routers/study_reviews.py:162-185`). They keep `Cache-Control: private, no-store`.

### 6.1 Guided review

#### 6.1.1 Command

`POST /api/study-reviews/{review_id}/guided`

```python
class GuidedWindow(_Request):
    tz: Annotated[str, StringConstraints(min_length=1, max_length=64)]  # must load as ZoneInfo
    start: Annotated[int, Field(ge=0, le=1439, strict=True)]  # local minute of day
    end: Annotated[int, Field(ge=1, le=1440, strict=True)]  # start < end, end - start >= 60


class StudyReviewGuidedCommand(_Request):
    command_id: UUID | None = None  # required for check, rate, self_assess, remind
    revision: int
    version: int
    action: Literal["help", "reveal", "answer", "advance", "check", "rate", "self_assess", "remind"]
    answer: str | None = None  # answer, check; <= 3000 chars, non-blank, no NUL
    confidence: Annotated[int, Field(ge=1, le=4)] | None = None  # check, practice binding
    rating: Literal["again", "hard", "good", "easy"] | None = None  # rate
    self_assessment: Literal["got_it", "partly", "not_yet"] | None = None  # self_assess
    remind: bool | None = None  # advance (when it schedules), remind
    window: GuidedWindow | None = None  # advance; remind with remind=true
```

A model validator enforces the field-per-action matrix. A field sent with an action that does not take it is a 422.

| Action | Binding | Allowed visible phase | Effect (one ledger transaction unless noted) |
| --- | --- | --- | --- |
| `help`, `reveal`, `answer` | both | `question` | Unchanged (`study_review_guidance.py:131-138`) |
| `advance` | both | `comparison` | Next question; or, after the last, schedule: `due_at = now + 43200` when `due_at < min(review expiry, pilot ends_at)` (existing rule `:122-130`), store `window_json` when a window is sent, set `remind` when `remind = true` and `due_notices = "visible"`, create the notice (`notice_initial_state`) or the shadow row; otherwise `finished` |
| `check` | private | `due` | `check_answer`, `submitted_at`, phase `checked`; notice → `acknowledged` if `available`, else `suppressed/stale` |
| `check` | practice, objective | `due` | tx1 `submit_check`, then the Practice write, then tx2 (§2.4) |
| `check` | practice, prose | `due` | `check_answer`, `submitted_at`, phase `submitted`; no outcome link yet; notice as above |
| `rate` | practice, prose | `submitted` with no outcome link | tx1 creates the outcome link `pending` with `self_report = 1` and the learner's rating; Practice write; tx2 |
| `self_assess` | private | `checked`, `self_assessment IS NULL` | Store it once |
| `remind` with `remind = true` | both | `scheduled` or `due`, `remind = 0`, `due_notices = "visible"`, and either no notice row or a notice `suppressed/opt_in_off` that was never released (`available_day IS NULL`) | `remind = 1`, `window_json`; create the notice, or reopen the suppressed one to `pending` or `deferred/quiet` (`notice_initial_state`) |
| `remind` with `remind = false` | both | `scheduled` or `due`, `remind = 1` | `remind = 0`; notice → `suppressed/opt_in_off` if not terminal |

Every accepted action increments `version`, sets `last_command`, and, when `command_id` is present, inserts a receipt `(owner, workspace, command_id, fingerprint, id, revision, 'guided:<action>', now)`. The fingerprint is `sha256` over `["guided", action, review_id, revision, version, answer, confidence, rating, self_assessment, remind, window]`. tx2 increments `version` again and sets `last_command = "native:<state>"`, so a stale tab gets a 409.

**Binding at creation.** When a command arrives with `version = 0` and no row exists, the router computes the binding and passes it to the ledger. The ledger uses it only when it inserts the row. The binding is `practice` when all of these hold: the profile has `native_check = true`; `pin.kind == "practice"`; and `PracticeCheckPort.bindable(workspace, pin)` reads the entry, finds it not withdrawn and in the same workspace, and finds the content digest equal to `pin.digest`. Otherwise it is `private`. `GET` before the row exists projects with the same prospective binding, so `total` is right.

**Question split** (`GuidedQuestions.for_binding`): private keeps today's rule (`questions[:1]` for one question, else `questions[:-1][:3]`, check = last). Practice uses `questions[:3]` as practice, and the check is the native entry.

#### 6.1.2 View

`StudyReviewGuidedView` keeps every existing field and adds:

```python
binding: Literal["private", "practice"]
check: GuidedCheckItem | None  # practice binding in due, submitted, checked
outcome: GuidedOutcome | None  # practice binding, once an outcome link exists
needs_rating: bool  # practice prose item in submitted with no link
notice: GuidedNotice | None  # the check's notice, if any
remind: bool
window: GuidedWindow | None
scheduled_at: float | None  # due_at - 43200
submitted_at: float | None
self_assessment: Literal["got_it", "partly", "not_yet"] | None
practised_at: float | None  # latest native Practice review after scheduled_at
can_remind: bool  # due_notices == "visible" (FINAL F3, V6); no remind control while false


class GuidedCheckItem(BaseModel):
    kind: Literal["objective", "prose"]
    options: dict[str, str] | None  # objective choice items only
    multi: bool  # multi_choice or multiple_select


class GuidedOutcome(BaseModel):
    state: Literal["pending", "recorded", "refused"]
    refusal: Literal["native_conflict", "native_source_unavailable", "access_lost"] | None
    rating: Literal["again", "hard", "good", "easy"]
    correct: bool | None
    self_report: bool
    recorded_at: float | None
    native_due_at: float | None
    preceded_by_native: bool


class GuidedNotice(BaseModel):
    state: Literal["pending", "deferred", "available", "acknowledged", "suppressed"]
    reason: str | None
    available_at: float | None
```

Page copy per phase follows §2.2–§2.3. Disclosure rules: in `due`, `question` is the Practice question for the practice binding and the held-back generated question for the private binding; `title`, `source_title`, `source_label`, `source_href`, `hint`, `answer` and `reference` are `null` (existing rule). `reference` is the Practice `correct_answer` (with option text for choice items) for the practice binding in `submitted` and `checked`, and the generated reference for the private binding in `checked`. `can_write` stays `profile.active()`. The client renders `question` (and the comparison's reference) as stored, through the existing safe Practice Markdown and math renderer under a semantic heading (§2.5, AC-81); rendering never adds a field the server nulled.

#### 6.1.3 Errors

| Status | Body | When |
| --- | --- | --- |
| 404 | `"This review is unavailable."` | Not a member, access denied, device credential, archived workspace (for writes and for the protected pilot review, notice and Continue reads, §6.9), review expired, withdrawn, other owner or workspace (existing generic response) |
| 409 | Existing version message | Stale `version`; reused `command_id` with a different fingerprint; action or field not allowed for the phase or binding (for example `confidence` on a private check); reminder re-enable after the notice was already released |
| 422 | Validation detail | Field matrix, blank answer, invalid window or time zone |
| 503 | `{"code": "native_source_unavailable", "message": "Practice is temporarily unavailable. Your check is still due."}` | Practice entry unreadable before tx1 (nothing written) |
| 503 | Existing `"Study review is temporarily unavailable."` | `ProfileError`, `OwnerError`, incompatible store; a `check` or `rate` in a process that does not hold `study-reviews.lock` (checked before tx1, §8.1) |
| 200 with `outcome.state = "pending"` | Projection | Practice write failed transiently after tx1 |

**Command receipt lookup.** `GET /api/study-reviews/commands/{command_id}` (existing route, `study_reviews.py:457-505`) also answers guided, notice and open receipts: `200 {"command_id", "action": "guided:<action>" | "notice:<action>" | "check_open:<entry>" | "check_open_uncounted:<entry>", "review_id", "revision", "accepted_at", "available": bool}`, where `available` is false once the review is retired, withdrawn or no longer accessible. The client shows "Check saved" when `available` is true, and "This check is no longer available" (no resubmit control) when it is false. `404 receipt_missing` means the command never committed; only then does the client offer "Not saved yet. Submit again?" with the same `command_id`. A retired review keeps its receipt rows (command id, review id, revision, action, time) until the account is erased, but not what they were computed from: retirement replaces every receipt fingerprint of the review, in the same `secure_delete` transaction, with the constant `retired` (B5 review M1: the unkeyed guided fingerprint over a short answer could otherwise be recovered by enumeration). A lookup after retirement therefore returns `404` with code `review_unavailable` rather than `receipt_missing`, and the client shows "This check is no longer available". While a source cannot be read for a moment the lookup, and the reply to a check that just committed, answer the generic `503`, never `404`.

#### 6.1.4 Notice rules (pure functions in `study_review_checks.py`)

```python
def notice_initial_state(due_at: float, window: Window) -> tuple[Literal["pending","deferred"], str | None]:
    # "deferred","quiet" when the local minute of due_at (window.tz) is outside [start, end)
def notice_release(due_at: float, window: Window, now: float,
                   day_taken: Callable[[str], bool]) -> Release | None:
    # None while now < due_at or the local minute of now is outside [start, end).
    # Otherwise day = local date of now (ISO). day_taken(day) -> ("suppressed","cap", None, None):
    # a capped notice never takes the day; else ("available", None, now, day).
    # day_taken checks (owner_id, workspace_id, day).
```

Local times use `zoneinfo.ZoneInfo(window.tz)` on the server's wall clock (the ledger's `_guided_clock`). A nonexistent local time in a DST gap is simply never matched, so the window opens at the first existing minute at or after `start`. A repeated hour can match twice; the state machine releases once.

### 6.2 Notices

| Method and path | Request | Response | Notes |
| --- | --- | --- | --- |
| `GET /api/study-reviews/notices` | — | `{"items": [DueNotice], "count": int}` | `available` notices of the current account **and workspace**, oldest `due_at` first, at most 20. Each item is re-checked: review live, source not withdrawn (a withdrawn one is suppressed `stale` on read and omitted). The daily cap is per account and workspace (§5.1 notes), so a notice listed here never competes with one the learner cannot see. |
| `POST /api/study-reviews/notices/{notice_id}/acknowledge` | `{"command_id": UUID, "reason": "opened" \| "not_now"}` | `GuidedNotice` | `available` → `acknowledged`. Repeat on `acknowledged` returns 200. Other states: 409. **Only the Due checks row calls it** (B8 deviation 3): Open sends `opened` and navigates whatever the reply; Not now sends `not_now`. The check page never acknowledges. A submitted check settles the notice in tx1 (`acknowledged` if `available`, else `suppressed/stale`, §6.1.1) with no reason. The reason is in the log only (`study_review.notice_transition`), so an acknowledgement is not the D-6 open (§9.3). |
| `POST /api/study-reviews/{review_id}/guided/open` (new, T21) | `{"command_id": UUID, "revision": int, "entry": "due_checks" \| "continue" \| "direct"}` | `{"counted": bool}` | **The open action.** The check page sends it once per navigation to a check in `due` (page mount on the guided route), after the first authorized projection for that navigation returns that phase. A retry or replacement fetch can supply the first projection if none was accepted. Later refreshes, prefetch, display of a list row, "Not now" and submission do not send it. `entry` is provenance taken from the link: `due_checks` from the Inbox Due checks row, `continue` from the Continue card, otherwise `direct`. Under `service.actor(proof, write=True)` (so a stop, a revocation, an archived workspace or a withdrawn review answers the generic 404 and records nothing), the ledger writes one receipt with action `check_open:<entry>` for the exact revision only when all hold: the guidance phase is `due` for that revision; its notice has `available_at` set (released, whatever its later state); `now >= available_at`; and no counting `check_open:` receipt of that revision exists yet. Otherwise it writes one **non-counting** receipt with action `check_open_uncounted:<entry>` for that revision and answers `counted: false` (H0 review m3): the measure never counts it, but it makes the answer replayable and shows that the check page was opened, for example before release (§9.3, incomplete evidence). A replay of the same `command_id` returns the stored first answer, whatever has changed since; a refused command (the generic 404) stores nothing, so its retry is evaluated afresh, as for every command that never committed. It changes no notice state, so a dismissal or a suppression stays intact, and it is no check engagement. No schema change: the receipt table already holds `(command_id, review_id, revision, action, created_at)` until account erasure (§9.5). |
| `POST /api/study-reviews/notices/{notice_id}/stop` | `{"command_id": UUID}` | `GuidedNotice` | Non-terminal → `suppressed/opt_in_off`; guidance `remind = 0` and `version + 1`. Repeat on `opt_in_off` returns 200. Reversible through the guided `remind` action while the notice was never released. |

```python
class DueNotice(BaseModel):
    notice_id: str  # 32 hex
    review_id: str
    revision: int
    due_at: float
    available_at: float
    href: str  # /responsibilities?study_review=…&revision=…&guided=1&dt_workspace=…
    why: dict  # {"trigger":"check_due","rule_id":"s1.check_due.v1",
    #  "scheduled_at":…, "due_at":…, "window":{tz,start,end}}
```

`why` carries no title or source, so a notice never cues the answer [decision]. Both notice POST routes write a receipt with actions `notice:acknowledge` and `notice:stop`; the open action writes `check_open:<entry>` or `check_open_uncounted:<entry>`, and the command receipt lookup (§6.1.3) answers it like any other receipt. The Due checks row appends `entry=due_checks` to `href` and the Continue card `entry=continue`; the guided page reads it once and drops it from the URL. They must be declared before `/{review_id}` in the router, as `/commands` already is (`study_reviews.py:457-505`); otherwise `/notices` is routed to the UUID path.

### 6.3 Detail and download

`GET /api/study-reviews/{id}?revision=N` gains `held_back: 0 | 1`. For the private binding, actual or prospective, the last generated question is omitted from `result.questions` while the guidance phase is not `checked` and not `finished` and the review has more than one question. `GET /{id}/download` applies the same rule and writes "One question is held back for your later check." in place of it. The practice binding hides nothing: its check is the native entry, and that entry's reference answer and explanation are pinned source passages (F18) that the result page and download cite, and that the question notebook returns at any time. Hiding them from the review alone would not make the reference unavailable, so S1 does not try: the outcome link records `exposure = 'reviewed_reference'` and `reference_access = 'retrievable'`, and nothing claims the check is unaided (ARCHITECTURE.md §5.4). **Documented limit (B5 m2, owner disposition 2026-11-27):** a learner may read a practice-prospective detail (nothing held back) before the first guided command, and that command can then bind `private` (`native_check` turned off, or Practice unreadable, AC-42), so the question read becomes the held-back private check. Private fallback self-assessments sit outside native retention and the held-back efficacy claims; an exposure schema waits until a later assessment depends on that proof. The usage-table index is likewise deferred to the next relevant schema change unless a measured qualification run shows a present problem.

**Guided page polling (FINAL F6, kept).** The guided page keeps its 5 s `useStudyReviewRead` refresh (also on focus and visibility), so a pending outcome turns recorded without a reload. Refetches after an accepted projection never send the open action (§6.2).

### 6.4 Continue

`ContinueTarget` (`api/routers/continue_targets.py:51-64`) changes:

```python
guided: Literal["in_progress", "due", "submitted"] | None = None
check_notice: Literal["pending", "deferred", "available", "acknowledged", "suppressed"] | None = (
    None
)
check_notice_reason: str | None = None
check_outcome: Literal["pending", "recorded", "refused"] | None = None
practised_at: float | None = None
```

`guided_targets` adds `g.phase = 'submitted'`. Ordering puts `due` and `submitted` before other items, then `updated_at` (`:324`). Title and source stay `null` for `due` only (existing `:215-217`). The three-item cap is unchanged.

### 6.5 Practice

| Change | Detail |
| --- | --- |
| `PracticeStore.review(…, origin: dict \| None = None)` | Stored as `outcome["origin"]`. On replay of an existing `request_id`, a different `origin` raises `ReviewConflict` in addition to today's comparisons (`storage.py:351-360`). |
| `PracticeStore.read_check_item(entry_id) -> dict \| None` | `mode=ro`. Returns `question, question_type, options_json, correct_answer, explanation, withdrawn, session_workspace, version, last_review_at`. |
| `PracticeStore.read_native_reviews_since(entry_id, since, *, exclude_origin=(review_id, revision)) -> float \| None` | `mode=ro`. `max(reviewed_at)` over events with `reviewed_at > since` whose `origin` is NULL **or belongs to a different review revision** (another revision's guided check of the same entry supersedes this one, so it is not double counted). |
| `PracticeStore.read_first_native_review_after(entry_id, after) -> dict \| None` | `mode=ro`. The first event with `reviewed_at > after` and no `origin`: `{reviewed_at, rating, correct}`. Used only by the operator summary's next native review outcome (§9.3). |
| `PracticeStore.read_event(request_id) -> dict \| None` | `mode=ro`. For reconciliation and `verify_outcome_links`. |
| `PracticeStore.state()` | Adds `last_review` (§5.4). The HTTP response model `PracticeQuestion.state: dict` already passes it through. |
| `POST /api/question-notebook/practice/questions/{id}/review` | Unchanged. Clients cannot set `origin`. |
| Existing readers of `practice_review_events` | Unchanged, by decision (F17). Practice analytics count check events as reviews (`analytics.py:36-39`); the notebook queue's `last_answer` and `last_rating` may come from a check event (`sqlite_store.py:4497-4503`). Both are the learner's own Practice activity. The origin breakdown lives in the operator summary (§9.3), not in learner analytics. |

### 6.6 Availability

`GET /api/study-reviews/availability` adds `reason: Literal["", "not_member", "auth_disabled", "unsupported_topology", "unsupported_sqlite_runtime", "unsupported_storage", "store_incompatible", "store_busy"]`. Only `""` and `"not_member"` are returned to a learner; the topology and store reasons are returned only to an admin, and to others as `"unavailable"`. The loop logs the reason once per change instead of swallowing it (`app/study_review.py:366-367`).

### 6.7 Operator routes (admin only)

Both require `require_admin` and native auth. Neither returns learner content.

| Route | Response |
| --- | --- |
| `GET /api/study-reviews/operator/summary?days=7\|30\|90` | Counts of §9.3, with any cell below 5 replaced by `null` and a `suppressed: true` flag. With `since` and `until` (UTC timestamps, both required together; T21) it also returns the D-6 open measure of §9.3 over exactly that window, computed from raw rows and suppressed only as a window total (never by summing daily cells that were suppressed), with its server-computed `verdict` (`clear`, `tripped`, `incomplete` or `insufficient`), which is never suppressed |
| `GET /api/study-reviews/operator/outcome-links/verify?limit=200[&after=<cursor>]` | `{"checked": n, "unreadable": n, "recorded_missing_in_practice": [...], "refused_but_present_in_practice": [...], "pending": n, "refused": n, "late": n, "retained": n, "next": cursor \| null, "complete": bool}`, each list item `{"review_id","revision","native_request_id"}`, read through `PracticeStore.read_event` under `current_account`. The check is bidirectional: a `recorded` link whose event is missing, and a `refused` link whose event exists, are both integrity findings. Sends nothing. **Coverage (hardening brief, T20):** a newest-links page is a bounded observation, not a verdict. The route pages over **every retained in-scope link** in a total order (`created_at, id, revision`) with an authenticated cursor scoped to the issuing service and the store file, so an older link that was pending and resolved late is covered; `retained` is the count of retained links at the start of the run and `complete` is true only when the pages read cover all of them. A link whose Practice store or event cannot be read counts in `unreadable`, never as clean. A **clean verdict** requires `complete`, `unreadable = 0` and both finding lists empty; for the canary and for a restore rehearsal on a representative cut it also requires `checked > 0`, with the study-review store and the Practice databases of the same cut both in place (AC-74). A run that is not complete reports its coverage and is never called clean. **Response (H2):** `{..., "retained", "covered", "next", "complete", "clean", "run": {"checked", "unreadable", "findings"}}` with the query `after`: the cursor carries the run's totals, so `complete` is `next` null and the covered count matches both the initial and final retained counts, and `clean` is the §6.7 verdict over the whole run (`checked > 0` included); the per-page counts and lists describe that page. An invalid `after` is a 422. Operational scans (the loop's revocation check, the next-native-review summary) stay bounded and label their coverage as `scanned` of `retained`. | Keep the restored cut unchanged while paging. Restart verification after replacing the cut or restarting the service. The scan does not prove a coherent snapshot of a changing live store.

### 6.8 Idempotency keys and revision pins

| Operation | Key | Same key, same payload | Same key, changed payload |
| --- | --- | --- | --- |
| Guided command | `(owner, workspace, command_id)` in `study_review_receipts`, plus the existing `version + 1` replay | Current projection | 409 |
| Native write | `native_request_id = uuid5(NS, f"{review_id}:{revision}:check:{guidance_version_at_tx1}").hex`, with `NS = uuid5(NAMESPACE_URL, "aven:study-review:native-check:v1")`. The payload (answer, rating, `self_report`, `origin_json`) is frozen in the link at tx1. | Practice returns the stored outcome (`storage.py:346-359`) | A payload mismatch under an existing event is an integrity defect: logged at ERROR, the link is recorded `late` against the existing event (never refused while an event exists), and nothing is retried under a new key |
| Notice | `notice_id = uuid5(NS, f"{review_id}:{revision}:check_due").hex`; `UNIQUE(id, revision, kind)` | — | — |
| Notice action | `(owner, workspace, command_id)` receipt | Current notice | 409 |

| Pin | Where held | Rechecked |
| --- | --- | --- |
| Review revision | Every route takes `revision`; ledger scopes every read and write to it | Every request |
| Source digest (content) | `pin.digest` | Every guided request (`_guide_projection`), at binding, at tx1, before every Practice write, on every Continue and notice read |
| Practice version | Read immediately before each write; stored as `entry_version` at tx1 for audit only | At write (F1) |
| Guidance version | Command `version` | tx1 |

### 6.9 Authorization and eligibility order for a check

1. `require_auth` validates the native JWT.
2. `_capture` builds the actor proof; device credentials are refused (`app/container.py:59-69`).
3. `service.actor(proof, write=True)`: profile parses; member present and not refused by the OD-22 age check (`learner_profile.age` below 18); `profile.active()`; `access.current` re-decodes the JWT, refuses `preset == "learner"` and any `learning_policy` (`:124-125`), checks role, username and workspace, and refuses an archived workspace on write. The protected pilot projections (guided review, notices, Continue targets and the check's outcome) are also refused for an archived workspace on **read** (generic 404); ordinary native Practice archive rules are unchanged (continuation brief, AC-67).
4. `_guide_projection`: exact revision live, result present, source digest current.
5. Guidance phase and binding allow the action.
6. `PracticeCheckPort.check_item` under the same scope.
7. tx1, the Practice write and tx2, all inside `service.actor(proof, write=True)`. The Practice write runs in one `asyncio.to_thread` closure under the per-key coordination path of §8.1. Immediately before a **new** native write it rechecks current authority: account (`access.current_account(owner, workspace, write=True)`), workspace (not archived, not deleted), pilot membership from a fresh profile read, and source (pin digest re-resolved); it persists `access_checked_at` on the pending link (a content-free ledger write under the key), then calls `PracticeStore.review` immediately, and runs tx2 in the same closure before releasing the key (§8.1 item 2). A denial there skips the write and resolves the link as in §8.1 (`read_event` first, under the key). A replay of an event already committed under the key is not a new write.

   **Current authority at every new native write** (hardening brief, 2026-11-27; T19). Keep the per-request coordination owner (the per-key resolver of §8.1) and the frozen command. After the read or replay of the link and the source validation, the port makes a **final admission decision** immediately before **every new Practice transaction**, including each version-conflict retry (§8.1): current account (`current_account(owner, workspace, write=True)`), workspace (not archived, not deleted), pilot membership from a fresh profile read with no open observed revoked interval for the member, and source (pin digest re-resolved against the version it will write). The decision and its persisted access witness (`note_access_check`) are ordered against observed revocation: a `revocation_observed` for the member either precedes the decision (which then denies) or follows the persisted witness (so the write was admitted first, and the §6.9 window of one Practice transaction applies); no observation may fall between the decision and the witness without stopping the write. One acceptable mechanism: take the decision time under the service's revoked-interval mutex, persist the witness with that time, then confirm under the mutex, immediately before `PracticeStore.review`, that no revocation of the member was observed after it (if one was, no write starts and the definitive case takes the keyed refusal path). The gate stays narrow: the mutex covers only in-memory decisions, never Practice reads, source resolution, ledger or Practice I/O, model calls or unrelated requests. An admission belongs to one Practice transaction: a version-conflict rollback ends it, and a retry needs a new admission and a new witness; an admission is never carried from an earlier transaction. The persisted witness of the transaction that committed stays with the link; a replay of an existing event (from `read_event`) is content-free reconciliation under the original key and never writes or replaces the witness. Transient uncertainty (an unreadable profile, `unknown` access, a busy store) leaves the link pending; a definitive denial goes through the keyed refusal path, with the existing event read first. An already-admitted transaction may finish inside the existing single-transaction guarantee.
8. `_actor` re-validates after the body. A revocation observed after the write turns the response into a 404.

**Revocation point** (ARCHITECTURE.md §1.3). A pilot-file edit, a `users.json` change, a grant file or the workspace catalog has no commit point that can be ordered against the Practice write. The revocation point is therefore the first poll or request that **observes** the change (the loop logs `study_review.revocation_observed` with the time). The guarantee is: no learner-originated ledger write and no new Practice write is *initiated* after that observation, and protected reads (review, check, notice and Continue projections) return the generic 404 from then on. A write whose in-thread access check passed before the observation is valid, even if its Practice transaction commits slightly later; the window is the duration of one Practice `BEGIN IMMEDIATE` transaction. Content-free transition bookkeeping under the owner's own scope may still proceed after the observation: fencing, notice suppression, and resolving a pending link from a Practice event already committed under its key (`read_event` reads identifiers, rating, correctness and due date only, and returns no learner content to any client).

**Restoration point.** Access can legitimately return: an operator re-adds the member to the pilot file, re-enables the account, removes the learning policy or unarchives the workspace (ARCHITECTURE.md §7.3, `blocked --> queued: retry after access returns`). The restoration point is the first loop recheck or `service.actor` call (§6.9 step 3) that finds the member passing all three revocation conditions again (listed in an active profile, not refused by the OD-22 age check, `access.current_account` passes) while that member has an open revoked interval. It logs `study_review.access_restored_observed` with the time. `service.actor` may close an interval only when its own profile read and `current_account` check **started after** that interval's `observed_at`; an actor call whose checks started earlier changes nothing (it cannot close an interval on data read before the revocation was observed). A transient (`unknown`) result neither opens nor closes an interval. **Intervals open from per-member state, not from a change of the denied set:** on every poll, a member that is denied, age-refused or no longer listed and has no open interval opens one with that cause, even when the denied set and profile digest equal the previous poll's (so a revoke → restore-by-request → revoke-again flap between two polls reopens the interval at the next poll). A member's **observed revoked interval** runs from `revocation_observed` to the next `access_restored_observed`, or is still open. The service keeps these intervals in memory, per member, under a mutex shared by the loop and request handlers (only the process holding the store lock runs either), at most 16 closed intervals per member. Both the guarantee above and the §9.1 oracle apply only inside a revoked interval; a write whose `access_checked_at` follows a restoration is valid. Because `service.actor` runs before the in-thread recheck, `restored_at` always precedes the `access_checked_at` of the first write after readmission.

The background reconciler uses `access.current_account(owner, workspace, write=True)` plus `profile.enabled` and membership, but **not** the pilot time window (§8.4), and repeats that check inside the same worker thread immediately before each Practice write, exactly as step 7.

### 6.10 Web client types

```ts
// web/features/study-review/model.ts
export const guidedReviewPhases = ['question','comparison','scheduled','due','submitted','checked','finished'] as const
export type GuidedReviewAction = 'help'|'reveal'|'answer'|'advance'|'check'|'rate'|'self_assess'|'remind'
export type GuidedWindow = { tz: string; start: number; end: number }
export type GuidedOutcome = {
  state: 'pending'|'recorded'|'refused'
  refusal: 'native_conflict'|'native_source_unavailable'|'access_lost'|null
  rating: PracticeRating; correct: boolean|null; self_report: boolean
  recorded_at: number|null; native_due_at: number|null; preceded_by_native: boolean
}
export type GuidedNotice = { state: 'pending'|'deferred'|'available'|'acknowledged'|'suppressed'; reason: string|null; available_at: number|null }
export type GuidedReview = /* existing fields */ & {
  binding: 'private'|'practice'
  check: { kind: 'objective'|'prose'; options: Record<string,string>|null; multi: boolean } | null
  outcome: GuidedOutcome|null; needs_rating: boolean; notice: GuidedNotice|null
  remind: boolean; window: GuidedWindow|null; scheduled_at: number|null; submitted_at: number|null
  self_assessment: 'got_it'|'partly'|'not_yet'|null; practised_at: number|null
}
export type GuidedCommand = {
  command_id?: string; revision: number; version: number; action: GuidedReviewAction
  answer?: string; confidence?: 1|2|3|4; rating?: PracticeRating
  self_assessment?: 'got_it'|'partly'|'not_yet'; remind?: boolean; window?: GuidedWindow
}
export type DueNotice = { notice_id: string; review_id: string; revision: number; due_at: number; available_at: number; href: string; why: Record<string, unknown> }
export type CheckOpenEntry = 'due_checks'|'continue'|'direct'                      // T21
export type CheckOpenCommand = { command_id: string; revision: number; entry: CheckOpenEntry }
```

`guidedProjection` (`api.ts:118-130`) keeps nulling cue fields in `due` and also nulls `reference`, `outcome` and `practised_at` there. `ContinueTarget` in `web/features/continue/model.ts` mirrors §6.4. `PracticeQuestion.state` in `web/lib/practice-api.ts` gains `last_review?: {...} | null`.

---

## 7. User controls

| Control | Where | Effect on records | Propagation |
| --- | --- | --- | --- |
| Remind me in AVEN | Schedule step; or the scheduled view while no notice exists | `remind = 1`, `window_json`; notice created `pending` or `deferred/quiet` | Inbox and Continue on next read from any device |
| Change hours | Schedule step disclosure (start and end hour selects; zone = device zone, shown) | `window_json` snapshot at scheduling; validated server-side | Applies to this check only |
| Stop reminders for this check | Scheduled view; Due checks row | Notice `suppressed/opt_in_off`; `remind = 0`; guidance `version + 1` | Inbox count drops; stale guided tabs get 409 and refetch. Can be turned back on from the scheduled view while the notice was never released; after release, "Remind me" is not offered again for this check. |
| Open (Due checks) | Inbox | The row calls `acknowledge` with `opened` and navigates with `entry=due_checks` whatever the reply; the check page then sends the open action once (§6.2) | Count drops; the first open after availability is counted for D-6 with entry `due_checks` |
| Open (Continue card or a direct link) | Continue; any authorized route to the guided check | Navigates; the check page sends the open action once with entry `continue` or `direct` (§6.2). No acknowledgement | Notice state unchanged; the first open after availability is counted for D-6 |
| Not now | Due checks row | Notice `acknowledged` (reason `not_now` in the receipt and log) | Count drops. No re-release; the check stays first in Continue (Q5). |
| Confidence (optional) | Check view | `confidence` on the outcome link | Shown back on the comparison; operator calibration counts only |
| Submit check | Check view | §6.1.1 | Notice acknowledged or suppressed; Continue shows "Saving to Practice…" then nothing (checked) |
| Rate (prose) | Submitted view | Outcome link created, Practice event `self_report` | Same |
| Self-assessment (private) | Checked view | `self_assessment`, once | None beyond the page |
| Existing offer and review controls | Study Suggestions; review page | Unchanged (`learning_offer_store.py:385-497`; `study_review_ledger.py:965-1038`), except that `retry` and `request_changes` are also allowed from a `stop_not_confirmed` revision once all its attempts have expired (F14). Offer consent does not cover due notices (ARCHITECTURE.md §11.2). `request_changes` gives the new revision its own guidance; the old revision's check stays available, because guided reads and actions do not require the latest revision (`study_review_ledger.py:505-570`). When a later revision of the same review schedules a check of the same entry, every open notice of an earlier revision becomes `suppressed/superseded_by_revision` in that transaction, and each revision's check counts the other's guided-check event as supersession (§6.5), so one entry yields at most one notice and measurement does not double count. **Newest revision owns the reminder, whatever the scheduling order** (hardening brief, 2026-11-27; T21, AC-78): an actionable reminder belongs only to the newest (highest-numbered) eligible practice-bound revision of the review item that has a scheduled, unsubmitted check. When an earlier revision schedules after a newer one already holds its scheduled check, the earlier revision's notice is written `suppressed/superseded_by_revision` with no day and its shadow row `closed`; an old tab's `remind: true` cannot create or reopen a superseded notice (409). A receipt replay spends no notice slot and creates no Practice event. The older revision's authorized check stays answerable, and its event is a genuine Practice event (AC-57). | Unchanged |
| Delete the Practice entry or edit its question, options or key | Practice / notebook | Review withdrawn on next read; notice `suppressed/stale`; a pending link becomes `refused/native_conflict` | Next poll or read |
| Leave the pilot (operator removes the member) | Operator | Notices `suppressed/access_lost`; pending links resolved (recorded if Practice holds the event, else `refused/access_lost`); queued reviews fenced without an attempt row | Next 2 s poll |
| Account disabled, learning policy applied, workspace archived or deleted | Admin, guardian or owner | Same as leaving the pilot, through the per-member access recheck (F13). An archived workspace also makes the pilot review, notice and Continue projections unavailable (generic 404); native Practice keeps its ordinary archive rules (AC-67) | Next 2 s poll; the next request for reads |
| Account deletion | Admin | Outcome links, notices and shadow rows of that owner erased once the record has been absent on two sweeps at least 24 h apart | Within 24 h plus 60 s |

---

## 8. Recovery and failure behaviour

### 8.1 Transaction boundaries of a check

| Crash or failure point | State left | Recovery | Learner sees |
| --- | --- | --- | --- |
| Before tx1 commits | Nothing changed | Client retries with the same `command_id` (receipt lookup first) | "Check not saved" after lookup returns 404 `receipt_missing` |
| After tx1, before the Practice write | Link `pending` with the frozen payload | Loop: rows `pending` and older than 10 s, oldest first, up to 8 per poll. In one worker thread: recheck access, re-resolve the pin, then write with the same `native_request_id` and the payload rebuilt from the row. **Before any `pending → refused` transition** (definite access denial → `access_lost`; digest mismatch or entry gone → `native_conflict`; review expiry → `native_source_unavailable`), call `read_event(native_request_id)`: if Practice holds an event under the key, record the link from that event with `late = 1` instead. | "Saving to Practice…" until tx2 |
| After the Practice write, before tx2 | Practice event exists; link `pending` | Same loop: `review()` with the same key returns the stored outcome (`storage.py:348-360`); tx2 records | Same |
| After tx2 | `recorded` | None | "Recorded in Practice" |
| Practice `ReviewConflict` on version race | No event (the transaction rolled back) | Re-read the version and the digest, then make a **new final admission** (§6.9 step 7: account, workspace, pilot membership with no open revoked interval, source) and persist a new witness before the retry; retry up to 2 times in the call; then leave `pending` for the loop. A revocation observed after the rollback stops the retry: a definitive denial resolves through the keyed refusal path (`read_event` first), a transient result leaves the link `pending` (AC-69) | "Saving to Practice…" |
| `ReviewConflict` with an existing event for this key (payload mismatch) | Event with a different payload | Cannot occur with a frozen payload; if it does, record the link from the existing event with `late = 1` and log `study_review.native_integrity` (`payload_mismatch`) at ERROR, which stops the slice (§9.6) | "Recorded in Practice" with the event's rating |
| `ValueError` (Practice re-check disagrees with the rating the port derived) | No event | Cannot occur when the digest is unchanged, since the port derives the rating with the same `check_answer`; treated as `refused/native_conflict` after `read_event` finds nothing | "Not recorded in Practice: this question changed" |
| `LookupError` (entry deleted or session deleted) | No event | `refused/native_conflict` (Q7) | Same |
| SQLite busy or I/O error in Practice | No event | Stays `pending`; retried each poll; WARNING after 60 s, ERROR (operator page) after 5 minutes | "Saving to Practice…" |
| Ledger error in tx2 | Practice event exists | Loop retries tx2 via the idempotent write | Same |
| Refusal path and an admitted writer race on one key (expiry, reconciliation, access loss or content change while the foreground writer can still commit) | Link `pending`; the writer may or may not commit | The single coordination path below: the refusal is committed only once no Practice write for that key can commit; otherwise the event wins and the link is `recorded` (`late` where a refusal cause applied) | "Saving to Practice…", then the true outcome |

**Single coordination path per native request** (design decision, brief AC-64). Every Practice write for a link and every `pending → refused` transition of that link go through one resolver in `PracticeCheckPort`, keyed by `native_request_id`. The foreground submit (§2.4), the rating of a prose check, the reconciler, the resolution of a link whose review expired, and every refusal cause (`access_lost`, `native_conflict`, `native_source_unavailable`) use it; nothing else writes Practice under a check key or refuses a link.

1. **Per-key lock.** The port keeps a process-wide map from `native_request_id` to an entry `{lock: threading.Lock, refs: int}`, guarded by one map mutex. A resolver takes the mutex, finds or creates the entry and increments `refs`, releases the mutex, and only then waits on the entry's lock. When it finishes, or its wait times out, it takes the mutex again, decrements `refs`, and removes the entry only when `refs` is 0. One key therefore never has two `Lock` objects, even when an entry is dropped and recreated concurrently. The lock is taken and released inside the single `asyncio.to_thread` closure, never by the awaiting coroutine. Cancelling the request (client disconnect, timeout) therefore cannot release the lock or skip tx2 while the thread can still commit.
2. **Writer.** Holding the key, the writer reads the link from the ledger it was given and continues only while the link is `pending`. It rechecks authority (§6.9 step 7) as the final admission of each new Practice transaction, a version-conflict retry included. When the recheck passes, it persists `access_checked_at` on the pending link (`note_access_check(id, revision, native_request_id, checked_at)`, a content-free write that changes nothing else and only applies to a `pending` link), then calls `PracticeStore.review`. If that persist fails, the writer does not write Practice (transient). After a recorded result it runs tx2 (`record_outcome`) **in the same closure, before releasing the key**. A resolver waiting on the key therefore finds the link already `recorded` and writes nothing. Only a crash, or a tx2 ledger failure, after the Practice commit leaves the link `pending` behind an event. The next resolver then records it from `read_event` (`late = 1` when a refusal cause applied), and `record_outcome` keeps the persisted `access_checked_at`: it never overwrites a persisted value with NULL.
3. **Refuser.** Holding the key, a refusal reads the link (only `pending` continues) and calls `read_event(native_request_id)` under the owner's content-free bookkeeping scope (§6.9). If Practice holds an event, the link is recorded from it (`late = 1`, keeping any persisted `access_checked_at`). Otherwise `refuse_outcome` is committed in the ledger **before the key is released**. Every later writer then finds the link `refused` under the key and writes nothing, so a terminal refusal is always backed by the guarantee that no Practice event for that key can be written afterwards.
4. **Bounded wait.** A resolver that cannot take the key within `key_wait_seconds` treats the outcome as transient: the link stays `pending` and the next poll retries. `key_wait_seconds` is a `PracticeCheckPort` constructor parameter (default 5 s), so the deterministic tests inject it without sleeping. A wait never ends in a refusal. The bound limits how long a resolver waits; correctness does not depend on it. The holder may keep the key longer than 5 s, because the Practice write connection waits up to its 30 s busy timeout (`storage.py:125`) and tx2 follows. A waiter that gives up changes nothing. A foreground request whose wait times out returns the pending projection ("Saving to Practice…").
5. **One writer process.** Only the process that holds `study-reviews.lock` (§8.2) runs the resolver. A process without the store lock answers `check` and `rate` with 503 before tx1 and never writes Practice under a check key or refuses a link. Process death releases the store lock and every key lock together, and a dead process's Practice transaction has either committed or rolled back (SQLite atomicity), so after a restart the reconciler resolves each pending link from `read_event` alone and replays the original `native_request_id` with the frozen payload.

   Graceful shutdown closes resolver admission. Its wait is bounded at 10 seconds. The owner keeps the store lock until the last admitted resolver completes. A queued request has no resolver admission until its thread starts. An executor thread dispatched before shutdown cannot use a later ownership period, and a cancelled request that never starts leaves no active resolver to drain. Before tx1, the foreground route verifies that the ownership period in which it started reading Practice is still current.
6. **Expiry goes through the resolver; one settlement path** (hardening brief, 2026-11-27; T19, AC-71). `retire_expired` takes no `native_event` callback at all: the test-only callback that could settle a pending link outside the keyed resolver is removed. Ledger expiry scrubs expired review content (guidance, notices, shadow rows) and settles no link; a pending link keeps its frozen payload only until the reconciler settles it, which scrubs `pending_answer`; each pending link of an expired review is settled by the reconciler through this path (`review_live = false`: `read_event`, then `recorded/late` or `refused/native_source_unavailable`). The evidence for AC-15 is the product loop path. A lock wait stays transient (item 4). Any successful original native write reconciles under the same identity, and a refusal makes a later write under that key impossible.

Rejected alternative: a durable tombstone table in the Practice store, checked inside `PracticeStore.review`'s transaction. It would hold across processes, but it puts study-review coordination state into the native owner's store and changes the Practice schema (§5.4 has no table change). S1's single-writer topology (T1a with one worker, `study-reviews.lock`) makes the in-process path sufficient. A later slice that allows a second writer process (S2 fold, S4 placement) must revisit this decision.

### 8.2 Executor restart and lease

| Situation | Behaviour |
| --- | --- |
| Store lock | `StudyReviewService.start` opens `study-reviews.lock` beside the store and takes a non-blocking exclusive lock (`fcntl.flock(LOCK_EX \| LOCK_NB)`, or `msvcrt.locking(LK_NBLCK)` on Windows; the `owner.lock` pattern at `owner.py:69-95`), held until `close`. If the lock is busy the service runs no loop, availability reports `unsupported_topology` to admins, and `study_review.store_locked` is logged once. A second API process on the same home therefore cannot steal live leases (F16). |
| Process start | After the lock, the first loop iteration calls `ledger.start_incarnation()` in one transaction: insert incarnation `k`; for every attempt with `ended_at IS NULL` and `owner_incarnation` NULL or `< k`: set `ended_at`, `close_basis = 'owner_restart'`. Its revision, if it still holds that lease: `working` → `queued` with `reason = 'owner_restart'`, phase `verifying` when a draft exists else `queued`, or `failed/attempts_exhausted` at 3 attempts; `stopping` → `cancelled` with `close_basis = 'fenced_no_effect'` (Q9; OD-2). Unsettled usage reservations stay unsettled, which is "held". No claim happens before the incarnation exists. |
| Provider timeout or exception while the call is outstanding (model-only path only) | `_work` no longer passes `stop_confirmed=False` for a model-only work kind. It closes the attempt with `close_basis = 'fenced_no_effect'`, leaves the stage reservation unsettled (held), and applies the retry rule below, or ends `cancelled` when a stop was requested (F14, OD-2). **Bounded automatic retry** (OD-2 as clarified 2026-11-26, AC-48): while the revision's retry cycle is below the three-attempt limit, the revision is requeued `queued/provider_unavailable`, and the next claim happens only after that poll's access recheck allows the member, the source digest is current, and the reservation fits the account's ceiling. At three attempts the revision ends `failed/provider_unavailable`, which the learner can explicitly `retry` (a new cycle, still within the ceiling). A stop request or a current denial bars any new attempt (`cancelled`, or fenced without an attempt row). A source withdrawal follows the next row. The fence only closes AVEN's ability to publish late work: usage stays held, and neither the provider's termination nor its bill is confirmed without evidence. The rule does not apply to any work kind with tools or effects. |
| Source withdrawn (AC-48 (b), settled by the owner in the hardening brief, 2026-11-27) | Once a definitive withdrawal of the pinned source is detected (the pin re-resolves as `withdrawn`, or its digest changed), AVEN makes **zero new provider dispatches and zero new token reservations** for that revision. The source check runs before any reservation (`app/study_review.py`, `_work_body`). A local claim already created by `claim()` (an attempt row and its `attempts` increment) may close, with an honest basis that says AVEN closed it without completing it: the attempt closes `fenced` (never `finished`, which reads as completed work; `fenced` does not say whether provider work happened, which shows only through the attempt's reservations, §9.3, so a withdrawal detected after a settled draft dispatch also closes `fenced`) and the revision ends `blocked` with reason `access_changed`. It publishes no result. It does not keep re-claiming the withdrawn source: `blocked` is not claimable, and the review's guided and control routes treat a withdrawn source as unavailable (§8.5), so no automatic or learner retry re-claims it while the withdrawal stands. The operator summary reports such claims separately from provider attempts (attempts with at least one reservation) and from billed or held reserved output tokens (§9.3). The stronger expectations stay separate: an observed stop ends `cancelled` with no new attempt row, and an account denial is fenced with no new attempt row. A source read that fails without a definitive withdrawal makes no provider dispatch either; its existing disposition is unchanged in S1, and it is not reported as a withdrawal. The bounded automatic retry and the account-wide 61,440 reserved output-token ceiling for eligible work are unchanged. |
| Reservation over the account ceiling | `reserve_usage_result` (and its boolean form `reserve_usage`) sums `reserved_output_tokens` of **every reservation of the `owner_id` in the deployment's store** with `reserved_at > now - 86400`, settled or not (held reservations count), whatever its workspace and whatever the account's current enrollment, so leaving and rejoining a pilot does not reset the allowance; a reservation that would exceed 61,440 reserved output tokens is refused in the same transaction (F15, OD-17 as clarified 2026-11-26). The refusal reason is decided in that transaction, in this order: `lost` (stale or fenced lease, or wrong phase), `duplicate` (a reservation of the same lease and stage exists), `budget_exhausted` (ceiling). Only `budget_exhausted` finishes `failed/budget_exhausted` (retryable after the allowance renews) and logs `study_review.budget_exhausted`; `lost` and `duplicate` end as a fence (`blocked/run_fenced`) and never count as budget refusals. Workspace-scoped data, eligibility and notices stay per workspace; attended tutoring is outside the ceiling. |
| Stage longer than 180 s | Heartbeat every 60 s calls `renew`: `renewed` extends the revision's `lease_expires_at` and the attempt's `expires_at` to `min(now + 180, review expiry)` in one transaction. A busy or I/O error from `renew` (busy timeout 0.25 s) is not a loss: the heartbeat retries at the next tick. Only a 0-row result returns `lost`. |
| `renew` returns `lost` | Set a local `lease_lost` event and cancel the stage task. `_work` catches the `CancelledError` when `lease_lost` is set and returns normally, so `_run` keeps running. Nothing further is written. The next claim closes the attempt as `lease_expired`. |
| `renew` returns `stopping` | Stop renewing; do not cancel. The existing `finish` path records `cancelled` when the call ends, or the lease lapses into `stop_not_confirmed` (`study_review_ledger.py:815-851`). |
| Re-claim of an expired lease | `claim()` ends older open attempts of that revision with `close_basis = 'lease_expired'` in the same transaction. |
| Learner-facing status copy | The result page never says that the provider stopped, finished or billed. `queued` after a timeout shows the existing "Queued"; `failed/provider_unavailable` and `failed/attempts_exhausted` show the existing `studyReview.notice.failed` ("AVEN couldn't finish this review. You can retry it from this revision."); `failed/budget_exhausted` shows a new `studyReview.notice.budget_exhausted` ("This review reached today's study-review allowance for your account. You can retry it once the allowance renews."); `cancelled` after a stop shows "Cancelled" with no claim about the provider; `stop_not_confirmed` keeps "AVEN is still holding usage for the last step." (T14) |

### 8.3 Stale client and duplicate submission

| Case | Behaviour |
| --- | --- |
| Same `command_id`, same payload | Receipt replay; current projection; no second link or Practice event |
| Same `command_id`, changed payload | 409 |
| No `command_id`, exact repeat of the last command | Existing `version + 1` replay (`:595-600`) |
| Older `version` (another tab or device submitted) | 409; the client refetches and renders "This check was submitted on another device at {submitted_at}" with the outcome |
| Two devices submit at once | tx1 serializes (`BEGIN IMMEDIATE`); the second gets 409; one link (primary key `(id, revision)`) and one Practice event |
| Offline after Submit | `sessionStorage["aven.check:"+id+":"+revision] = {command_id, answer, confidence}`; on reconnect, `GET /commands/{command_id}` (§6.1.3): 200 with `available: true` → "Check saved" and reload; 200 with `available: false`, or 404 `review_unavailable` → "This check is no longer available", no resubmit; 404 `receipt_missing` → "Not saved yet. Submit again?" with the same `command_id`. Cleared on success. Never auto-resent. |
| Notice link opened after the notice became stale | The guided route re-projects; the page shows the current phase, or "This check is no longer due" when withdrawn or expired |

### 8.4 Access loss, pilot end and operator stop

| Event | Reviews | Notices | Pending links |
| --- | --- | --- | --- |
| Member removed from the pilot file (enabled profile) | Existing `fence_ineligible`: the pair is missing from `eligible` | `suppressed/access_lost` (loop, same poll) | Resolved per §8.1: recorded `late` if Practice holds the event, else `refused/access_lost`, answer scrubbed |
| Account disabled, learner preset, learning policy, workspace deleted (definite `access_denied`) | **Before S1** these are caught only after `claim()` writes an attempt row (F13). **S1**: the per-member recheck removes the pair from `eligible` in the poll that observes the denial, so `fence_ineligible` blocks queued and working revisions without an attempt row, and the claim skips them | Same | Same |
| Transient access error (`native_source_unavailable`, `workspace_unavailable`) | Excluded from the claim for that poll; not fenced | Unchanged | Stay `pending` |
| Workspace archived | Writes refused (definite denial for `write=True`), so fenced as above. The protected pilot review, check, notice and Continue projections are unavailable (generic 404, AC-67); native Practice keeps its ordinary archive rules | `suppressed/access_lost` | Resolved per §8.1: recorded from an already committed event under the bookkeeping scope, else `refused/access_lost` |
| Pilot `ends_at` passed | Existing read-only rule; `can_write = false` | Non-terminal → `suppressed/expired` | Still reconciled while `enabled` and the member is listed (Q8) |
| Operator sets `enabled: false` (operator stop) | Existing fence | Not released, not suppressed, nothing recorded: the stop pauses the opportunity, so a still-due notice is released at the first in-window poll after `enabled: true` (FINAL F1). This holds **whatever phase is configured during the stop** (H0 review m2): no release step evaluates an opportunity that passes while `enabled` is false, so, as for a late wake-up, it belongs to the phase observed at the first in-window poll after `enabled: true` (released if that poll observes `visible`, recorded as passed in shadow if it observes `shadow`) | Stay `pending`; no Practice write |
| `due_notices: "shadow"` (shadow phase; distinct from a stop) | Unchanged; checks stay reachable in Continue | **Shadow is observation** (hardening brief, 2026-11-27; T21, AC-77). No notice is released. When a notice's release opportunity arrives under shadow (`notice_release` would release it now), the release step records it on the check's shadow row (inserted if the check has none; `would_release` or `would_cap`, with `would_release_at`, the cap evaluated as §9.4) in the same transaction and leaves the notice unreleased. After a switch to `visible`, a notice whose shadow row already settled `would_release` or `would_cap` is **never released**: a missed shadow opportunity is not replayed. Live release needs a current eligible notice (not superseded, stale, expired or opted out; opportunity not passed in shadow) of a check with per-check consent (`remind = 1`), released within the visible phase. Already released history (`available`, `acknowledged`, suppression after release) and explicit learner dispositions (`not_now`, `opt_in_off`) are preserved across every switch. The phase in force at an opportunity is the phase the release step **observes** (as the revocation point, §6.9): an opportunity no poll evaluated because the process was down belongs to the phase observed at the first in-window poll after restart (late wake-up, §8.7). The runbook switches phases while the service runs. **Accepted limit (H0 review m2):** the no-replay guarantee covers every opportunity a release step evaluated under `shadow`. An opportunity that no release step evaluated (process down, or an operator stop) has no shadow record, so a flip to `visible` made meanwhile releases it at the first in-window poll, and nothing detects such a flip. The runbook therefore changes `due_notices` only while the service runs with `enabled: true`, and changes `enabled` and `due_notices` in separate steps with at least one poll between them (AC-77 (h), (i)). | Unchanged |
| Review expiry | Existing retirement | Deleted | Resolved per §8.1 (`read_event` first): recorded `late` if Practice holds the event, else `refused/native_source_unavailable`; answer scrubbed; row kept to `retain_until` |

### 8.5 Source withdrawal and native changes

| Event | Effect |
| --- | --- |
| Practice question, options, key or explanation edited | Pin digest mismatch: review `withdrawn` on every read and write (`app/study_review.py:266-278`); guided routes 404; notice `suppressed/stale` on the next sweep or read; pending link `refused/native_conflict` |
| Entry deleted, voided, or its session deleted | Same, via `withdrawn` in `read_study_review_question` (`storage.py:295-312`) |
| Withdrawal while a review is queued or drafting | Executor: zero new provider dispatches and reservations after detection; an already-created local claim closes `fenced` and the revision `blocked/access_changed`, with no result and no re-claim (§8.2 "Source withdrawn", AC-48 (b)) |
| Learner reviews the entry in Practice after scheduling | Native sweep: notice `suppressed/superseded_by_native`; `practised_at` set; at tx1 `preceded_by_native = 1`. The digest is unchanged, so the check stays valid (F1). Other schedule changes have no effect. |

### 8.6 Loop schedule

Each 2 s poll of `StudyReviewService._run` runs, in order: incarnation (first time only); **member access recheck**: for each listed member of an active profile (at most 100), `access.current_account(owner, workspace, write=True)` and the OD-22 age check, giving `allowed` (passed), `denied` (definite `access_denied`) and `unknown` (transient); `fence_ineligible(allowed ∪ unknown)`; `retire_expired` (content only, no link settlement, §8.1 item 6); **suppress before release** (the final runtime order, FINAL F1): `suppress_notices_for_profile(allowed ∪ unknown, active, enabled)`, then `release_due_notices(batch=16)`, one transaction per notice, where an exception skips that notice, logs it and continues. Both run only while the profile exists and `enabled` is true (an operator stop releases and suppresses nothing); under `due_notices: "shadow"` the release step releases no notice and settles shadow rows only, recording any opportunity that passes in shadow (§8.4), so a member denied in a poll has its notice suppressed `access_lost` before any release and never takes the day's cap. Then `reconcile_pending_outcomes(limit=8)`; then `claim(allowed)`. Each member that is denied, age-refused or no longer listed and has no open revoked interval logs `study_review.revocation_observed` with the time, which is the revocation point; this is evaluated per member on every poll, not only when the denied set or the profile digest changes (§6.9). A change of the profile digest is still logged. A member with an open revoked interval that is now in `allowed` logs `study_review.access_restored_observed`, which closes the interval (§6.9 restoration point). Every 60 s it also runs the **native sweep** (non-terminal notices and unsubmitted scheduled checks of allowed members, batch 16, one `read_native_reviews_since` each under `current_account`) and the **erasure sweep** (distinct `owner_id` values in outcome links, notices and shadow rows, batch 32). The erasure sweep erases an owner only when `identity.read_current_native_record(owner)` returned no record on two sweeps at least 24 h apart (the first absence is stored as `absent_since` in a small `study_review_erasure_candidates` table); a `NativeIdentityStorageError` counts as no observation. If more than `max(2, 10 %)` of the distinct owners become absent in one sweep, the sweep erases nothing, logs `study_review.erasure_suspended` at ERROR, and waits for the operator, because a valid but wrong `users.json` (for example `{}` after a misdirected home) would otherwise erase every owner. Every step catches and logs its own exceptions, so one failing step does not stop the others or the claim.

### 8.7 Clock and time zone

| Case | Behaviour |
| --- | --- |
| Device clock wrong | Server time decides every due time and release. The client only formats. |
| Learner travels | The window keeps the zone captured at scheduling and the UI shows the zone name. |
| DST gap or repeat | §6.1.4. The 12 h delay is absolute seconds, so a check scheduled before a DST change is due 12 elapsed hours later. |
| Server down across a whole window (late wake-up) | Release on the first in-window poll after restart, if that poll observes `visible`, the notice is still current and its opportunity was not already recorded as passed in shadow (§8.4). If the first poll observes `shadow`, the opportunity is recorded as passed and never released later. A notice is never released outside its window. |
| Open and acknowledgement times | Server time stamps the acknowledgement (`acknowledged_at`, written only by the Due checks row's `acknowledge` or by tx1 of a submitted check) and the open action's receipt (`created_at`). The open counts for D-6 only when its server time is at or after the notice's `available_at` (§6.2). |
| Server wall clock steps backwards | `delay_seconds >= 43200` still holds, because `due` requires `now >= due_at`. Leases use the same single-host wall clock as today (T1a). |
| Midnight in the window zone | `available_day` is the local date at release. |

### 8.8 Missing dependencies and unsupported topologies

| Condition | Behaviour |
| --- | --- |
| Auth disabled (T1) | Loop never starts (`access.enabled()` false); protected routes 404; Continue 404 (`continue_targets.py:76-79`); `GET /availability` answers `200 {enabled: false}` with reason `unavailable` (`auth_disabled` for an admin), so the page can say why (B5 deviation 1, amended from "routes 404") |
| `backend_workers > 1`, reload, unsupported SQLite or storage | `owner.study_review_ledger()` raises `ProfileError`; availability reports the reason to admins; the loop logs it once per change |
| Store lock held by another process | No loop; availability `unsupported_topology` for admins; `study_review.store_locked` logged once (§8.2) |
| WAL switch busy at open | `store_busy`, transient; the next open retries (§5.2 step 7) |
| Incompatible store | Availability `store_incompatible`; nothing written |
| Disk full or SQLite error in a ledger write | Rollback; the route returns 503; the loop retries next poll |

---

## 9. Observability

### 9.1 Structured log events

Logged with `extra={"event": name, …}`. Fields are identifiers, states, counts and durations only; never answers, questions, titles, source text or model output.

| Event | Level | Fields |
| --- | --- | --- |
| `study_review.upgrade` | INFO | `copy_path`, `bytes`, `from_version`, `to_version`, `guidance_rows`, `journal_mode` |
| `study_review.profile_loaded` | INFO | `digest`, `members`, `native_check`, `due_notices` |
| `study_review.incarnation` | INFO | `incarnation`, `closed_attempts`, `requeued`, `stop_not_confirmed` |
| `study_review.attempt_closed` | INFO | `review_id`, `revision`, `lease_id`, `incarnation`, `close_basis`, `failure_class`, `stage`, `duration_ms`, `reserved_tokens`, `settled_tokens` |
| `study_review.lease_lost` | WARNING | `review_id`, `revision`, `lease_id` |
| `study_review.guidance_bound` | INFO | `review_id`, `revision`, `binding`, `reason` (`native_check_off`, `not_practice`, `entry_unreadable`, `bound`) |
| `study_review.check_scheduled` | INFO | `review_id`, `revision`, `binding`, `remind`, `due_notices` |
| `study_review.notice_transition` | INFO | `notice_id`, `from`, `to`, `reason`, `lag_s` (release time minus `max(due_at, window open)`) |
| `study_review.native_write` | INFO | `review_id`, `revision`, `native_request_id`, `result` (`recorded`, `replayed`, `refused`, `transient`), `attempt`, `duration_ms` |
| `study_review.native_pending_age` | WARNING at 60 s, ERROR at 300 s | `native_request_id`, `age_s` |
| `study_review.native_integrity` | ERROR | `native_request_id`, `kind` (`payload_mismatch`, `duplicate_event`, `refused_but_present`) |
| `study_review.revocation_observed` | INFO | `owner_hash`, `cause` (`profile_removed`, `access_denied`, `age_refused`), `observed_at` |
| `study_review.access_restored_observed` | INFO | `owner_hash`, `cause` (of the interval it closes), `observed_at` (of that revocation), `restored_at` |
| `study_review.write_after_revocation` | ERROR | `owner_hash`, `table`, `access_checked_at`, `observed_at`, `restored_at` (null while open). Emitted by the revocation oracle in tests, and by the loop when it finds a recorded link whose persisted `access_checked_at` falls inside one of the member's observed revoked intervals: later than a `revocation_observed` and not later than the next `access_restored_observed`, or with no restoration yet (§6.9). A check after a restoration is never flagged. The loop holds intervals in memory only, so it compares the links recorded since its incarnation started; cross-restart coverage comes from the test oracle, AC-3P and AC-70. Persisting authority observations across restarts, and verification by admission or settlement order, belong to the next durable storage step (S2; ARCHITECTURE.md §17.8), not S1. The persisted `access_checked_at` is used whenever it exists, `late` or not, because it was written under the key before the Practice write began (§8.1 item 2). Only a `late` link with no persisted `access_checked_at` (an event not written through the coordination path) is bounded by the Practice event's `reviewed_at`. It is a comparison of recorded times, not a check inside the write it would have to catch. |
| `study_review.store_locked` | WARNING | `lock_path` (once per start) |
| `study_review.budget_exhausted` | INFO | `owner_hash`, `reserved_24h` (reserved output tokens of the account across all its enrolled workspaces, held included). Logged only for the `budget_exhausted` reason, never for a stale lease or a duplicate reservation |
| `study_review.erased` | INFO | `owner_hash`, `rows` |
| `study_review.erasure_suspended` | ERROR | `absent_owners`, `known_owners` |
| `study_review.copy_purged` | INFO (WARNING when refused) | `outcome` (`purged`; `delete_required` when no safe purge could be established and the recovery set or cut is marked for deletion, exit 1; `refused`, exit 2), `refusal` (one of `home_unknown`, `store_locked`, `operator_record_invalid`, `inventory_invalid`, `copy_unavailable`, `copy_is_live`, `copy_not_cold`, `inventory_mismatch`, `generation_unknown`, `identity_wrong_home`, `identity_unverified`, `no_account_named`, `identity_mismatch`, `account_still_current`, `no_evidence`; `deeptutor_cli/study_review_cmd.py`), `copy_generation` (`pre_upgrade`, `cold_backup`, or null when refused before identification), `schema` (`v1`, `v2`, `v3`, or null when the copy could not be read), `accounts` (purged), `named` (accounts named on the command line), `owner_hashes` (keyed `owner_hash` of the named accounts, never the account ids), `rows`, `sidecars`, `practice_backups`, `dispositions` (counts per `purged`, `kept`, `delete`, `deleted`) (T18). A refusal logs `outcome`, `refusal`, `copy_generation`, `accounts = 0`, `named` and `rows = 0` only |
| `study_review.availability` | WARNING, once per change to a non-empty reason | `reason` (§6.6) |
| `entitlements.flag` | WARNING at startup when `learner_entitlements_enabled` is true | `enabled` |

**Managed sinks and the allow-list** (FINAL F2). `deeptutor/logging/events.py` holds `EVENT_FIELDS`, one allow-list per event above; the managed formatters (`JsonlFormatter` adds `event` and `fields`, `ConsoleFormatter` appends `key=value`) write only the listed fields of a listed event and drop every other `extra`, so content cannot leak by adding a key. A guard test requires an allow-list for every `study_review.*` and `entitlements.*` event literal in `deeptutor/` and `deeptutor_cli/`. The operator verifies on the approved host that the real managed sinks carry these fields (a gate before X3). **Copy disposition outcomes and restore refusals.** A file's disposition in the recovery-set inventory is one of `purged`, `kept`, `delete` (the operator must delete it; a retired cut has every file `delete`) and `deleted` (listed, no longer present). `fence-restore` prints counts on success and `Refused: <code>` on stderr with exit 2, writing nothing; it logs no structured event. Its codes are the shared ones above (`home_unknown`, `store_locked`, `operator_record_invalid`, `inventory_invalid`, `copy_unavailable`, `copy_is_live`, `copy_not_cold`, `inventory_mismatch`, `generation_unknown`, `identity_wrong_home`, `identity_unverified`) plus `copy_incompatible`, `erasure_set_unavailable`, `absent_owner_guard`, `copy_unsafe`, `recovery_set_marked_for_deletion`, `practice_backup_of_erased_owner`, and, from T20, `disposition_unconfirmed` (§5.3).

`owner_hash` is the first 16 hex characters of `HMAC-SHA-256(key, owner_id)`. The key is 32 random bytes in `study-review-log.key` beside the store, created with mode `0600` at first open and never logged. An unkeyed hash of a low-entropy account ID could be reversed by enumeration (OD-5).

### 9.2 Metrics

No metrics backend exists [code: no Prometheus, StatsD or OpenTelemetry import], so S1 derives metrics from the ledger (§9.3) and the logs. No dashboard is built.

### 9.3 Operator summary fields

| Group | Counts (per day in UTC, over `days`) |
| --- | --- |
| Executor | Attempts by `close_basis`; reservations unsettled (held) for ended attempts; revisions `stop_not_confirmed`. Reported separately (T19, AC-48 (b)): "claims closed without provider dispatch" (attempts with no reservation, whatever their `close_basis`; H0 review m6: the withdrawal cause cannot be told apart in S1 storage, because the ineligibility fence also closes `fenced`, a non-definitive source failure also ends `blocked/access_changed`, and the revision reason `access_changed` also covers access loss), provider attempts (attempts with at least one reservation), and billed (settled) versus held reserved output tokens |
| Guidance | Guidance rows by binding; checks scheduled; scheduled with reminder; finished without a check |
| Notices | Notices by state and reason; median and p95 release lag; `released` and `acknowledged` (FINAL F7: an acknowledgement bundles Open, Not now and a submitted check, and is keyed by creation-era rows, so it is an interaction count, **not** the D-6 open measure) |
| D-6 "due check opened after availability" (T21; only with `since` and `until`, §6.7) | **Denominator:** distinct notices first made available inside `[since, until)`, keyed by `(notice_id, available_at)`, whatever the day or phase in which the notice was created. **Numerator:** those whose exact eligible due check has a first `check_open:<entry>` receipt (§6.2) at or after `available_at`, from any entry point; reported as "due check opened after availability", because a direct arrival does not show the reminder caused it. **By entry point:** `due_checks`, `continue`, `direct`; the `due_checks` count is the figure directly attributable to the Due checks row and is reported separately. A fetch, poll, prefetch, display, a submission alone or "Not now" is never an open; dismissals and suppressions are reported with their own denominators, and later check engagement (submissions, outcomes) stays separate. **Incomplete evidence (narrowed; H0 review M1):** two counts from raw rows. `missing_receipt`: notices of the denominator whose revision was submitted at or after `available_at` with **no open receipt of either kind** (`check_open:` or `check_open_uncounted:`, §6.2) for that revision; a check page opened before release and submitted after it holds an uncounted receipt, so it is neither counted nor missing. `retired_in_window`: revisions retired by review expiry at or after `since` and before the read; each could have held one notice of the window, deleted with the review (§5.7). In S1 a review retires only by expiry (`retire_expired`) or account erasure; an erased account leaves the cohort with all its rows and is not counted. **Verdict (computed server-side from raw rows; H0 review M2):** with `A` available, `O` opened, `M` = `missing_receipt` and `R` = `retired_in_window`: `insufficient` when `A < 20`; otherwise `tripped` when `O + M + R` is below 20 % of `A + R` (the rule holds even if every incomplete item were an open); otherwise `incomplete` when `M + R > 0`; otherwise `clear`. `incomplete` and `insufficient` are reported as such before G3 and block a clear verdict and G3, but change no phase by themselves (§9.6). **Privacy:** the verdict is always returned. `A`, `O`, `M`, `R` and each entry-point count are window totals computed from raw rows; each below 5 is `null` with `suppressed: true`; when exactly one entry-point count is suppressed, the smallest other one is suppressed too, so no suppressed cell is the difference of shown ones; suppressed daily cells are never summed into a total. The share `O / A` is returned only when `A >= 20` and `O` is not suppressed; it is withheld while the numerator is suppressed, because it would reveal it. **Rule (D-6):** verdict `tripped` (fewer than 20 % of at least 20 available notices opened) → `due_notices: "shadow"` and investigate timing and delivery; low opens alone are inconclusive. If this observation cannot be made reliably before the visible phase (the open action is not proven end to end on the candidate), reminders stay in shadow. The operator reads the measure at the end of visible accrual, before the window's reviews expire |
| Eligible learner–item observations (T21; D-6 report) | **Qualifier:** an eligible learner–item observation is one per `(owner, workspace, Practice entry)`: the first link of that learner–item `recorded` inside the visible accrual window, from an objective, practice-bound check (`self_report = 0`, `correct` not null) whose entry was unchanged since the guided review (pin digest equal at tx1). Later checks of the same learner–item (another revision, AC-57) are later native activity, reported separately, never a second observation. **Excluded from the objective evidence:** changed items (digest mismatch or withdrawn, any refused link), prose self-ratings (self-reported) and private-binding self-assessments (outside native retention and the held-back efficacy claims, B5 m2). **Distinguished, not merged:** prior practice (`preceded_by_native`), intervening reviews (another revision's check or a study review of the entry between scheduling and the check), schedule changes (the Practice due date adjusted by an intervening review) and missing follow-up (no later native event within the follow-up window). The `preceded_by_native` flag is provenance, not deduplication |
| Shadow | `would_release` and `would_cap` per local day |
| Outcomes | Links by state and refusal; `late`; by rating; `correct` for objective; `self_report`; `preceded_by_native`; confidence × correct (objective only); pending older than 5 minutes; Practice events by origin (`guided_check` versus none) for pilot members, so learner analytics need no breakdown (F17) |
| Next native review outcome | Per recorded objective link: whether a first origin-free Practice event of the entry exists (`read_first_native_review_after`) with no study review of that entry admitted in between, its `correct` value, and its delay bucket (1–3 d, 3–7 d, 7–21 d after the check). Reported descriptively; the comparison with delay-matched S1-B and holdout events is the analysis plan named before G3 (ARCHITECTURE.md §12.1). **Descriptive activity aids, not G3 evidence** (hardening brief, 2026-11-27): this summary reads only the newest 200 links, and `read_first_native_review_after` is a first-later-event lookup. Before either supports G3 they need a qualified cohort query over every eligible learner–item observation of the window, or an audited analysis. The S1 subject is recall after guided review; a transfer claim needs new curriculum-matched items and a common-time assessment with its own independent evidence. |
| Integrity | Practice events per `native_request_id` greater than 1, and refused links with an event present (both from `verify`); writes after revocation (always 0, else a defect) |
| Spend | Accounts at the reserved-token ceiling (reserved output tokens per account across all enrolled workspaces, held included); attempts finished `failed/budget_exhausted`; provider timeouts (`fenced_no_effect` closures) and held reserved output tokens |

Cells below 5 are suppressed. Small-sample results are reported with counts and intervals, never as percentages from fewer than 20 events (ARCHITECTURE.md §12.1).

### 9.4 Shadow measurement

When a check is scheduled without a reminder, or with `due_notices = "shadow"`, and a window was sent, the ledger inserts a `study_review_shadow_notices` row `waiting`. The release step evaluates it with the same `notice_release` function. The cap is evaluated against real notices and shadow rows of the same owner, workspace and day, without writing to `available_day`. The row moves to `would_release` or `would_cap`, or to `closed` when the check is submitted or withdrawn first. Shadow rows never surface in any learner-facing read. **Opportunities of opted-in checks under shadow** (T21, §8.4): when `due_notices` is `shadow` and the release opportunity of a real notice (a check scheduled with `remind = 1` while `visible`) arrives, the release step writes that check's shadow row as `would_release` or `would_cap` (inserting it when absent) and the notice stays unreleased; such a settled row is the persistent record that the opportunity passed in shadow, so it survives a restart and blocks a later release. Under `visible`, a real notice's release closes its shadow row if one is still `waiting`.

### 9.5 Audit records

| Record | Where | Append-only? |
| --- | --- | --- |
| Command receipts for guided and notice actions | `study_review_receipts` | Yes; the row stays until account erasure, and retirement scrubs its fingerprint so no learner input can be derived from it (§6.1.3) |
| Outcome links | `study_review_check_outcomes` | State moves forward only: `pending` → `recorded` or `refused` |
| Practice events with `origin` | Practice `practice_review_events` | Yes (Practice owner) |
| Profile digest and member count | Log | — |
| Entitlement issue, revoke, expire | `entitlement_events` | Yes |

### 9.6 Alert thresholds (ARCHITECTURE.md §12.3)

| Signal | Threshold | Action |
| --- | --- | --- |
| More than one Practice event per `native_request_id`, a refused link with an event present, or any `native_integrity` event | > 0 | **Hard integrity stop** (D-6): set `enabled: false`; integrity defect |
| Any write initiated inside an observed revoked interval, after the revocation point and before any observed restoration (`write_after_revocation`) | > 0 | **Hard integrity stop**: set `enabled: false` |
| Wrong-scope exposure: a protected projection, notice or outcome served to another account or workspace, or to an archived workspace | Any report or finding | **Hard integrity stop**: set `enabled: false` |
| Cancelled or erased data revived by a restore (a `rollback_fenced` or erased review claimed, listed or written after a restore) | Any | **Hard integrity stop**: set `enabled: false` |
| `erasure_suspended` | Any | Operator checks `users.json` and the home path before resuming erasure |
| An account at the reserved-token ceiling on 3 days in 7 | Any | Operator review of retry patterns |
| Provider timeouts (`fenced_no_effect` closures) and held reserved output tokens | Weekly | Operator review of timeouts and held spend (D-6) |
| Due check opened after availability (the D-6 open measure of §9.3: first authorized open receipt at or after `available_at`, denominator keyed by notice and available time) | Verdict `tripped`: < 20 % of ≥ 20 notices made available in the visible window, with every incomplete item counted as an open (§9.3) | Set `due_notices: "shadow"`; investigate delivery and timing. Low opens alone are inconclusive (D-6). An acknowledgement count never stands in for this measure |
| D-6 open measure `incomplete` (missing open receipts, or revisions retired in the window before the read) or `insufficient` (fewer than 20 available notices) | Any, at the read | No automatic phase change (H0 review M1; a stronger response needs an owner decision). Reported clearly before G3; it blocks a clear verdict and G3. For `incomplete`, the operator investigates the open action's delivery and reads before the window's reviews expire |
| Checks submitted, of scheduled | < 25 % over ≥ 20 | Re-examine the 12 h delay and copy before S2 |
| Pending native operation older than 5 minutes (stuck native operation) | Any | Page the operator |
| `stop_not_confirmed` older than 24 h | Any | Operator reconciliation |

A hard integrity stop halts the affected writes with the existing operator stop control (`enabled: false`, §11.2 step 3). The operator preserves the evidence (the ledger and the affected `chat_history.db` cut, the logs, `verify` output), investigates, and records the restart decision before setting `enabled: true` (§11.3 step 4).

---

## 10. Fixtures and test plan

### 10.1 Fixtures

| Fixture | Built from | Used by |
| --- | --- | --- |
| **Synthetic clock** | `StudyReviewLedger(path, clock=…, guided_clock=…)` (`study_review_ledger.py:241-244`), with a mutable `SimpleNamespace(now=…)` as in `test_study_review_guidance.py:46-60`; the loop's poll is driven by calling the step functions directly | All ledger, notice and API tests |
| **Fake model** | The fixture model of `tests/responsibility/evaluation_app.py` and the engine stub pattern of `test_study_review_execution.py`; a `SlowEngine` whose `complete_private_study_review` awaits an `asyncio.Event` released by the test | AC-11, AC-12, AC-40, AC-41 |
| **Practice entries** | A temporary `chat_history.db` through `SQLiteSessionStore` and `initialize_practice` (`storage.py:24`), seeded with: E1 `single_choice` with options A–D and key B; E2 `short_answer` (prose); E3 `multi_choice` with key `A,B`; each a mistake due now | Native-check tests |
| **Pinned review** | A practice-sourced review published through `claim`, `checkpoint`, `finish` as in `publish()` (`test_study_review_guidance.py:36-43`), with a pin produced by `resolve_learning_review_source` for E1 or E2 | Native-check tests |
| **Adult members** | `adult` (in both pilots), `adult-holdout` (offer holdout bucket), `adult-b` (second workspace), `adult-other` (a separate account, AC-65), `admin`; for revocation: `adult-disable` (account later disabled), `adult-policy` (a learning policy later applied), `adult-archive` (workspace later archived, then deleted) | All |
| **Recorded minor on the standard preset** | Account `teen-16` with `preset = "standard"`, no learning policy, `learner_profile.age = 16`, listed in both pilot files with `adult_confirmed: true` | AC-50 |
| **Learning-policy student** | Account `learner-1` with `grants.save_grant(id, grants.learner_grant(id))` (age band 9-12), and account `learner-2` with `preset = "learner"` (pattern at `test_handoff_access.py:132-135`); both also written into both pilot files to prove the adapter barrier holds even when an operator lists them | AC-9, AC-19, AC-37 |
| **Crash points** | In-process: `StudyReviewService._crash = lambda label: None` hook called at `after_tx1` (in the coroutine, before the writer takes the key), and at `after_practice` and `after_tx2` (passed into the port and called inside its thread closure while the key is held, §8.1 item 2). Tests set it to raise `SimulatedCrash(BaseException)`. They stop the old service's loop and join its resolver threads, then build a fresh service and ledger on the same files. Process kill: `evaluation_app.py` reads `<home>/study-review-crash-cut` and calls `os._exit(97)` at the named label (pattern at `evaluation_app.py:432-500`). A second line `contend` in that file makes the app start one resolver for the same key at the label, wait until the `key_waiting` hook reports that resolver blocked on the key, and only then exit. The process therefore dies with a resolver waiting. | AC-3, AC-3P, AC-64 |
| **Time zones** | `Europe/London` (DST 2026-03-29 and 2026-10-25), `America/Sao_Paulo` (no DST), `Pacific/Chatham` (UTC+12:45) | AC-6, AC-44 |
| **Viewport** | Vitest with `window.innerWidth = 412` and 320; Playwright mobile project at 412 × 915 | AC-13 |
| **Coordination hooks** | Test-only hooks on `PracticeCheckPort` (no-op by default): `before_practice_commit` and `key_waiting`, each a `threading.Event` pair the test sets and waits on, so the foreground writer pauses after its authority recheck and its persisted `access_checked_at`, while its Practice transaction can still commit, and the test observes a resolver waiting on the key. `key_wait_seconds` is injected through the port constructor. No sleeps; the synthetic clock moves expiry. **Added for T19:** `before_final_admission` (pauses after the link read or replay and the source validation, before the final admission of a new Practice transaction) and `after_version_rollback` (pauses after a version-conflict `ReviewConflict` has rolled back and before the retry's admission), each a `threading.Event` pair; a test-only Practice fault that raises exactly one version-race `ReviewConflict` with no event under the key | AC-64, AC-67, AC-68, AC-69 |
| **Paired Practice inventory** (T20) | A v3 cold backup listed in `study-review-backups.json` with: an owner with study-review rows and a paired `chat_history.db`; a **Practice-only owner** (a paired `chat_history.db` and zero study-review rows), once current and once erased; a Practice backup **listed for two owners** (shared); a second, unrelated clean cut of the same home; a paired Practice file left with a non-empty `-wal`; a retained file whose bytes differ from its listed SHA-256; an inventory entry left stale with its `pending` marker by a process death between the copy commit and the final inventory rewrite, during `purge-copy` and during `fence-restore` (the B6 F4 cut, injected by a test hook); an entry whose SHA-256 differs from its file with no marker; an operator record at version 1, and at version 2 with the disposition confirmation of §5.3 | AC-72, AC-73 |
| **Verification cut** (T20) | A seeded home with more retained links than one verify page (`limit` + 1 or more), one of them an older link that stayed `pending` and was resolved late; the matching Practice `chat_history.db` cut; one Practice file made unreadable; a cut that fits in one page | AC-74 |
| **Phase switch** (T21) | `study-review-pilot.json` rewritten between polls (`due_notices` `visible` → `shadow` → `visible`, and `enabled` `true` → `false` → `true`) with the synthetic clock; a fresh service on the same home for the restart cases; a clock advanced across a whole window with no poll for the late wake-up | AC-77 |
| **Open receipts** (T21) | Notices created in one window and made available in the next; Due checks, Continue and direct entry links; a second signed-in client for cross-device replay; a withdrawn review and a revoked member; shadow rows; a submitted check with no open receipt; a check opened before its notice's release and submitted after it; windows of 22 available notices with 3 opens (with and without 2 missing receipts) and of 12 | AC-76 |
| **Identity sources and copies** | A seeded home with a v2 pre-upgrade copy and a v3 cold backup (stored outside the study-review directory and listed in `study-review-backups.json`) holding one and two pilot members, their sidecars and paired `chat_history.db` backups; a configured bootstrap admin; a second home with a valid but different `users.json`; an empty `{}` `users.json`; an operator erasure record | AC-66 |

### 10.2 Test commands

Backend files must run focused, with a fresh home each run:

```bash
cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && \
  timeout 300 python -m pytest <file or file::test> -q -p no:cacheprovider
cd /home/user/UCI/web && timeout 300 npx vitest run <file>
cd /home/user/UCI && python scripts/check_architecture.py && lint-imports
```

### 10.3 Acceptance cases

Domains refer to ARCHITECTURE.md: §5 identity and evidence, §6 proactivity, §7 durable orchestration, §8 harness, §11 continuity and UI, §12 evaluation and operations. Tags: **N** negative, **R** recovery, **E** eligibility, **V** revocation, **S** stale client.

| ID | Given | When | Then | Layer | Test file | Tag | Domain |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-1 | Practice-sourced review of E1, `native_check` on, reminder on | Journey steps 4–8 with the synthetic clock | Binding `practice`; notice `deferred` → `available` → `acknowledged`; exactly one Practice event with `origin`; link `recorded`, `correct = 1`, `rating = good`; guidance `checked`; `state.last_review.origin.kind = guided_check` | api | `tests/responsibility/test_study_review_native_check.py` (new) | — | §5, §7 |
| AC-2 | AC-1 state after Submit | Same `command_id` and payload is posted again | Same projection; still one event and one link | api | same | N | §7 |
| AC-3 | A due check | `SimulatedCrash` at `after_tx1`, at `after_practice`, at `after_tx2`; fresh service runs one loop step | In each case: one Practice event, one link `recorded`, guidance `checked` | api | same | R | §7 |
| AC-3P | Evaluation app on Linux with E1 | Crash cut at each label, then restart | Same oracle across processes | e2e | `tests/responsibility/test_study_review_native_crash.py` (new; drives `evaluation_app.py`) | R | §7, §12 |
| AC-4 | Scheduled check on E1 | E1's key is edited before due; separately, edited after tx1 and before the write | Guided GET 404; notice `suppressed/stale`; no Practice write. Second case: link `refused/native_conflict`, no event. | api | `test_study_review_native_check.py` | N | §5 |
| AC-5 | Scheduled check on E1 | The learner reviews E1 natively before due, then submits the check | Notice `suppressed/superseded_by_native` after one sweep; `practised_at` set; check accepted using the current version; `preceded_by_native = 1`; exactly one check event | api | same | — | §6 |
| AC-6 | `due_at` 07:20 London, window 08:00–21:00 | Clock moves to 07:59:59, then 08:00:00, then one poll | `deferred`; still `deferred`; `available` with `lag_s ≤ 2` | unit + api | `tests/responsibility/test_study_review_checks.py` (new), `tests/responsibility/test_study_review_notices.py` (new) | — | §6 |
| AC-7 | Two checks due the same local day for one owner in workspace A; and one check due that day in each of workspaces A and B | Both release | Same workspace: one `available`; the other `suppressed/cap` with `available_at` and `available_day` NULL; no `IntegrityError` on any later poll; Continue lists both. Two workspaces: one `available` notice in each | api | `test_study_review_notices.py` | — | §6 |
| AC-8 | For each cause: member removed from the pilot file, `adult-disable` disabled, `adult-policy` given a learning policy, `adult-archive` workspace archived and then deleted. For each, a review queued, a review in drafting, a check scheduled, and a link pending | The cause is applied; one poll runs | In that poll: `revocation_observed` logged; queued and working reviews fenced with **no new attempt row and no `attempts` increment**; notices `access_lost`; the pending link refused `access_lost` with answer scrubbed (no Practice event existed); every route 404. No learner-originated ledger write and no Practice write is initiated after `observed_at`, and no persisted `access_checked_at` is later than it. The content-free fencing, suppression and refusal bookkeeping of that poll is allowed (§6.9) | api | `test_study_review_native_check.py` | V | §5, §7 |
| AC-9 | `learner-1` and `learner-2` listed in both pilot files | Every study-review route, Continue, notices, and the background loop (`current_account`), with `learner_entitlements_enabled` false and then true with no entitlement | Every request 404; loop claims nothing and writes nothing for them; `test_token_free_recheck_applies_every_slice1_predicate_except_token[learner_preset, learning_policy]` still passes | api | `tests/responsibility/test_handoff_access.py` (extend), `test_study_review_native_check.py` | E | §5 |
| AC-10 | Chat-sourced review with five questions | Read detail and download before the check; complete the check; self-assess twice | Before: four questions, `held_back = 1`, download lacks Q5; after: five; first self-assessment stored, second 409 | api | `tests/responsibility/test_study_review_guidance.py` (extend) | N | §5, §11 |
| AC-11 | `SlowEngine` holds the draft call for 200 s of synthetic time | Heartbeat runs | `renew` returns `renewed` at 60 s and 120 s; `lease_expires_at` advances; no second claim; finish `ready` | api | `tests/responsibility/test_study_review_execution.py` (extend) | R | §7 |
| AC-12 | Attempt open in incarnation 1 with a draft saved and a draft reservation unsettled | New service starts | Attempt `owner_restart`; revision `queued` phase `verifying`; reservation unsettled (held); next claim stamps incarnation 2 and finishes | api | `tests/responsibility/test_study_review_ledger.py` (extend) | R | §7 |
| AC-13 | Check scheduled at desktop width | Open at 412 px and 320 px; keyboard only | No title, source, hint or reference before Submit; radios in a fieldset; Ctrl+Enter submits prose; focus moves to the comparison heading; live region text "Recorded in Practice: Good, next due …"; no horizontal scroll | web, e2e | `web/tests/guided-review.spec.tsx` (extend), `web/tests/e2e/native-check.audit.ts` (new) | — | §11 |
| AC-14 | Two clients at version n | Client A submits; client B submits with version n | B gets 409; B's refetch shows "submitted on another device at …" and the recorded result; one Practice event | api, web | `test_study_review_native_check.py`; `web/tests/guided-review.spec.tsx` | S | §11 |
| AC-15 | Recorded link, a pending link with no event, notices and shadow rows; the product loop (amended 2026-11-27: evidence on the product path, AC-71) | Clock passes review expiry and one loop step runs, then `retain_until` passes | At expiry: guidance, notices, shadow rows deleted by `retire_expired`, which settles no link; the reconciler settles the pending link through the keyed resolver (`read_event` first) as `refused/native_source_unavailable`, scrubbed; recorded keeps identifiers. At `retain_until`: links deleted. Practice events unchanged throughout. | api | `test_study_review_native_check.py` (loop and reconciler tests); `test_study_review_notices.py` (content deletion only) | — | §12, §5 |
| AC-16 | `adult-holdout` with a due Practice entry E1 (amended 2026-11-27, end to end) | Offer scans run; the member tries the offer actions and the prepare route; then reviews E1 through the ordinary Practice HTTP route | No offer is shown and no offer-derived review, guidance, notice or study-review model/token reservation occurs. The holdout-only quota tally measures counterfactual opportunities and uses no visible quota. Every offer action and the offer prepare route answer the generic denial (404). The ordinary Practice review succeeds: the native result (rating, correctness) is returned, the expected schedule update happens (Practice `version + 1`, interval and due date as `scheduler.schedule` computes them), and exactly one Practice event exists with no `origin` | api | `tests/api/test_learning_offers.py` (extend); `tests/api/test_practice.py` | — | §6, §12 |
| AC-17 | Guidance A bound `practice` and scheduled; `native_check` then set false | New guidance B starts; A's check is submitted; a pending link exists | B is `private`; A records in Practice; the pending link reconciles | api | `test_study_review_native_check.py` | R | §12 |
| AC-18 | Coworker panel send "remind me daily at 8" with `config.origin_surface = "coworker"` | Turn composes tools | `cron` not in the composed list; no cron job exists after the turn; the reply shows no "Scheduled task saved" notice | unit, web | `tests/agents/chat/test_agent_loop.py` (extend), `web/tests/companion-conversation.spec.tsx` (extend) | N | §6 |
| AC-19 | Learning-policy account turn, in the loop pipeline and in the question pipeline; and a call to `compose_enabled_tools` with `OwnerToolPolicy.unknown()` (no bound user context) | Compose tools | `cron` absent in all three. Characterization assertions record whether `write_memory` and `learning_update` mount (input to OD-11; the test name says so) | unit | `tests/agents/chat/test_agent_loop.py` (extend), `tests/agents/question/` (extend) | E | §5, §6 |
| AC-20 | Cron job whose run is in progress | The job is cancelled during the run | After the run there is no job row; the job never runs again | unit | `tests/services/cron/test_cron_service.py` (extend) | R | §6 |
| AC-21 | v1 store; v2 store with guidance rows (one `checked`, one `scheduled`); empty file | Open with S1 code; reopen | Pre-upgrade copy written (not for empty); `user_version = 3`; rows keep phases with `binding = private`, `submitted_at` set for `checked`; `foreign_key_check` empty; journal mode `wal`; reopen is a no-op | unit | `test_study_review_ledger.py` (extend); `test_study_review_guidance.py::test_existing_v1_store_migrates…` updated to expect 3 | R | §12 |
| AC-22 | Store with `user_version = 4`, or a v2 store with an altered table | Open | `StudyReviewConflict`; availability `store_incompatible` for admins; file bytes unchanged | unit | `test_study_review_ledger.py` | N | §12 |
| AC-23 | Due check; Practice DB made unreadable | Submit | 503 `native_source_unavailable`; guidance still `due`; no link; no receipt | api | `test_study_review_native_check.py` | N | §12 |
| AC-24 | Due check; Practice write raises `sqlite3.OperationalError` once | Submit, then one loop step | First response 200 with `outcome.state = pending`; after the step `recorded`; one event | api | same | R | §7 |
| AC-25 | Prose entry E2 | Check, then rate `hard`, then rate again | `submitted` with reference and `needs_rating`; link `recorded` with `self_report = 1`, `correct` null; second rate 409 | api | same | — | §5 |
| AC-26 | E1 | Submit a wrong option | Link `rating = again`, `correct = 0`; Practice event `again`; `native_due_at` about 10 minutes later | api | same | — | §5 |
| AC-27 | Available notice | Acknowledge `not_now`; separately `stop`; then `remind:true` | `acknowledged`; `suppressed/opt_in_off` with guidance `version + 1`; re-enable 409; a stale guided tab gets 409 | api | `test_study_review_notices.py` | S | §6 |
| AC-28 | `due_notices = visible`, reminder off; and `due_notices = shadow` | Schedule; advance the clock | No notice row; shadow row `would_release` with the right local day; in shadow mode the view reports `remind = false` and the command rejects `remind: true` with 409 | api | same | — | §12 |
| AC-29 | Practice HTTP route | POST a review with an extra `origin` field | Event stored without `origin` | api | `tests/api/test_practice.py` (extend) | N | §5 |
| AC-30 | An event exists for key K | `PracticeStore.review` with key K and a different `origin` | `ReviewConflict` | unit | `tests/api/test_practice.py` | N | §7 |
| AC-31 | Member in workspaces A and B; check due in A | List Continue and notices in B; POST the check with B's scope | Not listed; 404 | api | `tests/api/test_continue.py` (extend) | E | §5, §11 |
| AC-32 | Device-credential session of a member | Guided, notices, Continue | 404 | api | `test_study_review_native_check.py` | E | §5 |
| AC-33 | Auth disabled; and `backend_workers = 2` | Availability; loop start | Auth disabled: protected routes 404, availability `200 enabled:false`, and no loop; workers 2: availability `unsupported_topology` for an admin, `unavailable` for a member; one log event | api | `test_study_review_native_check.py` | N | §12 |
| AC-34 | Owner with links, notices and shadow rows | The account record is deleted; one erasure sweep | All rows of that owner gone; `study_review.erased` logged | api | `test_study_review_notices.py` | V | §5, §12 |
| AC-35 | Ledger with 3 recorded links | Admin and member call the summary | Admin: cells under 5 suppressed, no content fields; member: 403 | api | `test_study_review_native_check.py` | N | §12 |
| AC-36 | Recorded link; Practice DB restored from a cut before the write. Separately, a link forced to `refused` while its event exists | `verify` | First: listed in `recorded_missing_in_practice`. Second: listed in `refused_but_present_in_practice`. No Practice write occurs | api | same | R | §12 |
| AC-37 | Entitlement store | Self-issue; guardian without `manage_restrictions`; empty consent; expired; revoked; other workspace; other kind; adapter called with flag on, kind and live entitlement; product callers | Every issue refusal raised; reader `None` for expired, revoked, other scope; adapter allows only when a test passes `work_kind` with a live entitlement and the flag on; no product caller passes `work_kind` (static assertion over call sites) | unit | `tests/multi_user/test_entitlements.py` (new) | E | §5 |
| AC-38 | Check submitted while the network drops | Reconnect | Client calls `GET /commands/{id}`; shows "Check saved"; no second POST | web | `web/tests/guided-review.spec.tsx` | S, R | §11 |
| AC-39 | Pending link | Pilot `ends_at` passes; then `enabled: false`; then `enabled: true` | Records after `ends_at`; stays pending while disabled with no Practice write; records after re-enable | api | `test_study_review_native_check.py` | R | §12 |
| AC-40 | Stage running | `renew` forced to return `lost` | Stage task cancelled; no `finish`, checkpoint or usage write by that lease; `_run` keeps polling and claims the next item | api | `test_study_review_execution.py` | R | §7 |
| AC-41 | Stage running | Owner cancels | Heartbeat sees `stopping` and stops renewing; when the call returns, `cancelled` with `close_basis = 'stopped'`; when the call times out at 65 s, `cancelled` with `close_basis = 'fenced_no_effect'` and the stage reservation unsettled (held); `stop_not_confirmed` only if the lease lapses while the executor is still alive and has not returned (forced in the test) | api | same | R | §7 |
| AC-42 | Practice-sourced review, `native_check` on, entry withdrawn before guided practice starts | First guided command | 404 (withdrawn), no row; if the entry is merely unreadable, binding `private` with `guidance_bound.reason = entry_unreadable` | api | `test_study_review_native_check.py` | N | §5 |
| AC-43 | The one-adult consented canary (§11.3 step 2): approved Linux host, one operator-attested adult in one workspace, offers `mode: "visible"`, `native_check` on for the canary only, `due_notices: "shadow"`, live provider | Opt-in live run | Review reaches `ready`; the learner's check records its original Practice event with origin and provenance; closes X3 | live | `tests/responsibility/test_study_review_live.py` (extend, opt-in) | — | §8, §12 |
| AC-44 | Window 01:00–09:00 London on 2026-03-29; window 08:00–21:00 Chatham | Release around the gap and in a +12:45 zone | Release at the first existing in-window minute; `available_day` equals the local date | unit | `test_study_review_checks.py` | — | §6 |
| AC-45 | Practice question view of entries recorded by an objective check and by a prose check, with `origin.delay_s` of 43,512 s, 50 h and 30 days; a legacy record whose `origin` has no usable `delay_s`; each locale (amended 2026-11-27) | Open in Practice | The caption shows the **actual elapsed time from scheduling** from the persisted `origin.delay_s`, in localized units, rounded down so it never overstates (whole hours below 48 h, whole days from 48 h): objective "Check after guided review · no hints in the check · {elapsed} after scheduling" ("12 h", "2 days", "30 days"); prose "Self-rated check after guided review · {elapsed} after scheduling", identified as self-reported. A legacy record gets the neutral fallback without the elapsed part. "Check after guided review" and "no hints in the check" appear only where accurate (the objective check); no caption says "no hints available", "unaided" or a fixed "12 h"; the 12 h minimum governs eligibility only. Native answer component unchanged; `state.last_review.origin.reference_access = "retrievable"` | web, api | `web/tests/practice-workflow.spec.tsx` (extend), `tests/api/test_practice.py` | — | §11 |
| AC-46 | Inbox with one available notice | Render both Inbox paths at 320 px | "Due checks (1)" above Ready; Open, Not now, Stop reminders buttons ≥ 44 px; no title or source text | web | `web/tests/study-review-due-checks.spec.tsx` (new), `web/tests/responsibility-inbox.spec.tsx` (extend) | — | §11 |
| AC-47 | Turn recovery regression set (X7) | Run | 13 passed, as in R8 | api | X7 files | R | §7 |
| AC-48 | (a) `SlowEngine` holds the draft call past 65 s with no cancel, on attempts 1, 2 and 3 of one retry cycle; (b) after the first timeout, separately: a stop is requested, the member's access is denied, the source is withdrawn, the account's allowance is exhausted; (c) a v2-era revision already in `stop_not_confirmed` with every attempt expired | (a) Timeouts fire, each followed by one poll; then the learner posts `retry`. (b) One poll. (c) The learner posts `retry`, and separately `request_changes` | (a) Each attempt closes `fenced_no_effect` with its reservation unsettled (held); after attempts 1 and 2 the revision is `queued/provider_unavailable`, never `stop_not_confirmed`, and the next claim proceeds only after that poll's access recheck, the source check and a reservation within the ceiling; after attempt 3 it is `failed/provider_unavailable` with no automatic claim; the learner's `retry` starts a new cycle whose reservations still count toward the account ceiling. (b) Stop: `cancelled`, no new attempt. Denial: fenced with no new attempt row. Withdrawal (amended 2026-11-27): zero new provider dispatches and zero new token reservations after the withdrawal is detected; an already-created local claim may close as blocked with its honest reason (attempt `fenced`, revision `blocked/access_changed`), publishes no result, is reported separately from provider attempts and from billed or held usage in the operator summary, and later polls and a learner `retry` do not re-claim the withdrawn source. Exhausted allowance: `failed/budget_exhausted`. (c) Both actions accepted. In every case held usage stays held, no record or log says the provider stopped or billed, and the result page shows the copy of §8.2 | api | `test_study_review_execution.py`; `web/tests/study-review.spec.tsx` (copy) | R | §7 |
| AC-49 | v2 store with one review; upgrade by S1 code; then a review cancelled, an account erased and a new review admitted | Rehearse §5.3 code rollback: `fence-restore` on the pre-v3 copy, then run the v2 claim query against it | The cancelled review is `cancelled/rollback_fenced` in the copy and is never claimed; the erased owner has no rows; the new review is absent; an offer `accepted` row for it returns the generic 404 | api | `test_study_review_ledger.py` (extend) | R | §12 |
| AC-50 | `teen-16` listed in both pilot files | Every study-review route, notices, Continue, the loop, and the offer scan | No offer is evaluated or shown; every request 404; the loop logs `revocation_observed` with cause `age_refused`, claims nothing and writes nothing for it. With `learner_profile.age` removed, the member is admitted (attestation is an operator procedure, E10) | api | `test_study_review_native_check.py` | E, N | §5 |
| AC-51 | (a) Crash after the Practice write, then the clock passes review expiry before reconciliation; (b) the member is removed after the Practice write and before tx2; (c) entry content edited after the Practice write and before tx2. In (b) and (c) the writer is stopped by `SimulatedCrash` at `after_practice`, because it otherwise runs tx2 in its own closure under the key (§8.1 item 2) | One loop step on a fresh service | In each case the link is `recorded` with `late = 1` from the existing event, never `refused`, and keeps the `access_checked_at` the writer persisted; exactly one Practice event; `verify` and the revocation oracle report nothing | api | `test_study_review_native_check.py` | R, V | §7 |
| AC-52 | A recorded objective check event for E1 | Read Practice analytics, the notebook queue projection and the operator summary | Analytics count the check event as a review; the notebook queue shows the check's answer and rating as the latest; the operator summary reports it under origin `guided_check` | api | `tests/api/test_practice.py`, `test_study_review_native_check.py` | — | §12 |
| AC-53 | Two `StudyReviewService` instances on one home (simulating a second API process) | Both start; the first holds a live lease on a drafting review | The second logs `store_locked`, runs no loop, reports `unsupported_topology` to admins; the first's attempt is not closed and no second draft call is made | api | `test_study_review_execution.py` | N | §7 |
| AC-54 | One account in one workspace, synthetic clock | Four retry cycles of a review whose provider always fails | Reservations stop at 61,440 reserved output tokens in 24 h; the refused attempt finishes `failed/budget_exhausted`; after 24 h a retry reserves again | api | `test_study_review_execution.py` | N | §7, §12 |
| AC-55 | Cron jobs owned by `learner-1` (learning policy), `learner-2` (learner preset) and `adult` | Each job's run is due | Learner jobs: status `skipped`, error `learning_policy`, no turn engine call, job row kept; adult job runs | unit | `tests/services/cron/test_cron_service.py` (extend) | E | §6 |
| AC-56 | A pending link | The foreground write and the reconciler write race under one key (both threads released together) | One Practice event; no `ReviewConflict`; both payloads are byte-identical because both are built from `origin_json`; the link is recorded once | api | `test_study_review_native_check.py` | R | §7 |
| AC-57 | Revision 1 scheduled a check of E1 with a reminder; the learner uses `request_changes`; revision 2's guidance schedules a check of E1; real ledger and Practice stores (amended 2026-11-27, end to end) | Schedule; then submit two legitimate checks in a deterministic sequence (revision 2's, then revision 1's older authorized check; and separately the reverse order); replay each `command_id` | Revision 1's notice becomes `suppressed/superseded_by_revision` when revision 2 schedules. Two genuine native Practice events exist, each with its own `origin` (review revision, `delay_s`); the later submission carries the expected preceding-practice provenance (`preceded_by_native = 1`, because the earlier check's event belongs to another revision, §6.5). The D-6 report counts **one eligible learner–item observation** for E1 (the qualifier of §9.3), with the later check reported as later native activity, never a second observation; `preceded_by_native` is provenance, not deduplication. The older revision's authorized check stays answerable. Replays return the stored projection, spend no notice slot and create no event | api | `test_study_review_native_check.py` | — | §6, §12 |
| AC-58 | Outcome links for three owners | `users.json` is replaced by `{}`; separately, one owner is deleted | First: the sweep erases nothing and logs `erasure_suspended`. Second: the owner's rows remain after the first sweep and are erased by the first sweep at least 24 h later | api | `test_study_review_notices.py` | V | §5, §12 |
| AC-59 | v2 store | Two ledgers open it concurrently; separately, a reader connection is held open during the WAL switch | One migrates, the other re-reads v3 inside `BEGIN IMMEDIATE` and proceeds without error; the busy WAL switch retries, then reports `store_busy` (transient), never `store_incompatible` | unit | `test_study_review_ledger.py` | R | §12 |
| AC-60 | Stage running | `renew` raises `sqlite3.OperationalError("database is locked")` once | The heartbeat retries at the next tick; the lease is not treated as lost; the stage finishes | api | `test_study_review_execution.py` | R | §7 |
| AC-61 | Scheduled check with a reminder | Stop reminders before release, then `remind: true`; separately, stop after release, then `remind: true` | First: the notice reopens to `pending` or `deferred`. Second: 409 | api | `test_study_review_notices.py` | S | §6 |
| AC-62 | Guided page at 320 px | A 409 replaces the check control; the confidence group renders | Focus is on the replacing message and the live region announces it once; the chips read "Guessing", "Unsure", "Fairly sure", "Certain", with "Skip" selected | web | `web/tests/guided-review.spec.tsx` | S | §11 |
| AC-63 | A guided `check` receipt | Look up the command before retirement; after the review is withdrawn; after retirement | 200 with `available: true`; 200 with `available: false` and "This check is no longer available"; 404 `review_unavailable` with the same message and no resubmit control | api, web | `test_study_review_native_check.py`; `web/tests/guided-review.spec.tsx` | S, R | §11 |
| AC-64 | A practice-bound objective check on E1 with real temporary ledger and Practice stores, the synthetic clock and the coordination hooks (§10.1) | (1) Submit: tx1 commits the pending link with the original `native_request_id` and frozen payload. The foreground writer passes its authority recheck, persists `access_checked_at` and pauses at `before_practice_commit`. (2) While it is paused, start each refusal path in turn: the reconciler; the loop after the clock passes review expiry; the reconciler after a terminal-refusal cause (member removed; entry content changed). None of them performs a lookup while the writer holds the key: each is observed blocked on the key (`key_waiting`). Separately, with an injected `key_wait_seconds` that expires, the resolver returns transient. (3) Release the writer. (4) The other ordering: the refusal path takes the key first, its `read_event` finds no event (a valid empty read), it commits its refusal and releases the key; then the writer starts. (5) Cuts. In-process: `SimulatedCrash` at `after_tx1`, and at `after_practice` while a resolver contends for the key with an injected `key_wait_seconds = 0` (observed `transient`). The old service's loop is stopped and its resolver threads joined, then a fresh service and ledger on the same files run one loop step. Process kill (T15): the `evaluation_app.py` crash cut at `after_tx1`, and at `after_practice` with `contend`, so a resolver is blocked on the key when `os._exit(97)` runs; the app restarts on the same home and runs one loop step. Each cut runs with and without a refusal cause applied before the restart | Every run ends in exactly one Practice event under the original key and one matching `recorded` link, or in `refused` with no event under the key and no later write. Never a refused link alongside a committed event. Orderings (2) and (3): the writer records the link in its own closure before releasing the key (`late = 0`, `access_checked_at` persisted before the event's `reviewed_at`); each waiting resolver then finds the link `recorded` and writes nothing; with the key wait expired, the link stays `pending` until the writer records it. Ordering (4): `refused`, and the released writer finds the link refused and writes nothing. After a cut and restart: the original `native_request_id` and command receipt are recovered; no second event exists; the frozen answer, rating and `origin_json` are byte-identical (nothing recomputed); the entry's Practice `version`, interval and due date changed exactly once; after an `after_practice` cut with a refusal cause, the link is `recorded` with `late = 1` and keeps the persisted `access_checked_at`. `verify` and the §9.1 revocation oracle report nothing | api (integration), e2e (process kill) | `test_study_review_native_check.py` (new tests; no sleeps); `tests/responsibility/test_study_review_native_crash.py` (process kill) | R, V | §7 |
| AC-65 | Account `adult` enrolled in workspaces A and B (two pilot members, one account); a different account `adult-other` in its own workspace; synthetic clock | Reservations from reviews in A and B; then the clock moves past 24 h from the oldest; a held (unsettled) reservation of an ended attempt is present; separately, a stale lease and a duplicate reservation are attempted at the ceiling | A and B draw from one allowance: the reservation that would take the account's combined reserved output tokens over 61,440 is refused `budget_exhausted` in either workspace; `adult-other` is unaffected; the held reservation counts until it leaves the rolling window, after which a reservation succeeds; the stale lease is refused `lost` and the duplicate `duplicate`, neither finishing `failed/budget_exhausted` nor logging `budget_exhausted`. Loop part: the refused attempt finishes `failed/budget_exhausted` in the workspace that reserved; notices, eligibility and data stay per workspace; attended tutoring usage is not counted | unit (ledger), api (loop) | `tests/responsibility/test_study_review_ledger.py`; `test_study_review_execution.py` | N | §7, §12 |
| AC-66 | A v2 pre-upgrade copy beside the live store and a v3 cold backup listed in the home's `study-review-backups.json` (§10.1) | (a) The last pilot member's account is erased in the live deployment, leaving `users.json` as `{}` with a bootstrap admin configured, and separately with other non-pilot accounts still stored; `purge-copy --account <id> --operator-record <file>` runs, and separately without `--operator-record`. (b) With one- and two-member cohorts: the identity source resolved from a wrong home; separately, a valid-looking empty `users.json`; separately, an account named without evidence. (c) Restores from the purged copies: (c1) `fence-restore <purged v2 pre-upgrade copy>`, the code-rollback path, then the v2 claim query against the fenced copy (as in AC-49); (c2) `fence-restore <purged v3 cold backup> --operator-record <file>` with the live store removed, after the operator has deleted the erased account's Practice backup (it reads `deleted`), with the record at version 2 carrying that cut's disposition confirmation (§5.3; amended 2026-11-27, H0 review m1), then the backup replaces the live store and a fresh S1 service runs one loop step; (c3) `fence-restore` of the v3 cold backup refused: with the identity source unverifiable and no operator record; with the live store removed and no operator record; and with an inventory entry that still lists an existing file marked `delete`. (d) A copy with a non-empty `-wal`; a copy with sidecars and paired Practice backups; the store lock held | (a) Without the operator record: refused (the cross-check is vacuous), copy byte-identical. With it: the account's rows are gone; `application_id`, `user_version`, `sqlite_master` schema text and journal mode are unchanged; no new `.pre-v3-*` or other copy appears in the directory; the output and `study_review.copy_purged` carry counts and dispositions only. (b) Refused before any write; the copy is byte-identical. (c1, c2) The fence succeeds; the erased account is absent from the fenced copy before any claim, and neither the claim query nor the loop claims, lists or writes anything for it. (c3) Refused before any write; the copy is byte-identical. For the purged cold backup, the inventory entry carries the new SHA-256 and the purge date. (d) Non-empty `-wal` or held lock: refused; the inventory lists the copy, each sidecar and each paired Practice backup with a disposition (`delete` for the erased account's Practice backup) | cli, unit | `tests/cli/test_study_review_cmd.py` (new); `tests/responsibility/test_study_review_ledger.py` | V, R, N | §5, §12 |
| AC-67 | Members `adult-disable`, `adult-archive` and one removed from the pilot file, each with: an admitted check whose writer has passed its authority recheck; a pending link whose Practice event is already committed; a scheduled check with an available notice and a Continue target. A stale client at each outcome state | (a) The cause is applied and one poll observes it while the admitted writer is paused at `before_practice_commit`, then the writer is released. (b) The reconciler runs. (c) A new write is attempted after the observation: foreground resubmit with a new `command_id`, a reconciler write for a link with no event. (d) Guided GET, notices and Continue for the archived workspace. (e) Replay of each `command_id` and the stale client's refetch, before and after revocation. (f) Readmission: `adult-disable` is re-enabled and the member removed from the pilot file is listed again after their revocations were observed; each then submits a new check, once after one poll has run and once before any poll. | (a) The admitted transaction may commit. The writer records the link in its own closure (`late = 0`). Its persisted `access_checked_at` precedes `observed_at`, so the revocation oracle reports nothing even though the event's `reviewed_at` is later than `observed_at`. (b) The link is recorded from the committed event under the bookkeeping scope; no learner content is read for a client. (c) No learner-originated ledger write and no new Practice write is initiated after `observed_at`, and no `access_checked_at` later than it is persisted. The authority recheck (account, workspace, pilot membership, source) runs immediately before every new write. The content-free `refused/access_lost` bookkeeping is committed only after `read_event` finds nothing. (d) Pilot review, notice and Continue projections are unavailable (404, not listed); native Practice reads keep their ordinary archive behaviour. (e) Each response shows the link's true state (`pending`, `recorded`, `refused`) or unavailable (generic 404, or receipt `available: false`); never "recorded" for a pending link, and never a resubmit control for a committed command. (f) `access_restored_observed` is logged once per member with `restored_at` after `observed_at`, before any new write; the new checks record with `access_checked_at` later than `restored_at`; the loop and the oracle report no `write_after_revocation` and `enabled` stays `true`. The same holds when the readmitted member's request reaches `service.actor` before the next poll (the request closes the interval). (g) Flap: a member is denied at poll P1, readmitted and a request closes the interval, then revoked again before P2 with a denied set and digest equal to P1's; P2 opens a new interval and logs `revocation_observed`, and a write forced inside it is flagged. (h) Stale actor: `service.actor` reads the profile and `current_account` before P1 observes a removal, P1 opens the interval, then the actor takes the mutex; the interval stays open (no `access_restored_observed`) and the in-thread recheck refuses the write. A write whose `access_checked_at` is forced inside the still-open interval (recheck bypassed by a test hook) is flagged | api | `test_study_review_native_check.py`; `tests/api/test_continue.py` | V, S, E | §5, §11 |
| AC-68 | Hardening brief, current authority at every new native write (T19). A practice-bound objective check on E1 with real temporary ledger and Practice stores, the synthetic clock and the T19 hooks (§10.1); the foreground writer and, separately, the reconciler; causes: member removed from the pilot file, `adult-disable`, `adult-policy`, `adult-archive` | The writer pauses at `before_final_admission` (after the link read and source validation, before the final admission). The cause is applied and one poll observes it (`revocation_observed`). The original code path resumes | The writer makes no admission and starts no guided Practice write: no new `access_checked_at` is persisted, `PracticeStore.review` is not called, no Practice event exists under the key. The original command receipt row is kept in the ledger; while the revocation is observed, the member's receipt lookup answers the generic 404 or `available: false` (AC-67 (e), §6.1.3), and after readmission it answers the link's true state. The link reaches exactly one terminal disposition through the keyed refusal path (`read_event` finds nothing, then `refused/access_lost`, answer scrubbed), or stays `pending` when the result is only transient. The entry's Practice `version`, interval and due date are unchanged (no hidden scheduled mutation). Protected projections (guided view, notices, Continue, outcome) answer the generic 404 from the observation on. No provider reservation exists for an operation that never admitted. The revocation oracle and the loop report no `write_after_revocation` | api (integration) | `tests/responsibility/test_study_review_native_check.py` | V, R | §5, §7 |
| AC-69 | As AC-68, with the test-only Practice fault raising one version-race `ReviewConflict` (no event under the key) on the first transaction | (a) The writer's first transaction is admitted and rolls back on the conflict; it pauses at `after_version_rollback`; the cause is applied and one poll observes it; the writer resumes. (b) Complementary positive case: the same conflict with no revocation. (c) The positive case of AC-67 (a): a write admitted before the observation | (a) The retry makes a new final admission, which denies: no second `access_checked_at` is persisted, no further guided Practice transaction starts, no event exists; the receipt, the single terminal disposition (`refused/access_lost` after `read_event` finds nothing, or `pending` if transient), the unchanged Practice schedule and the unavailable protected projections are as in AC-68. (b) The retry is admitted again, persists a new witness and records; the link keeps the witness of the transaction that committed (`access_checked_at` precedes that event's `reviewed_at`); exactly one event. (c) The admitted transaction may commit; the writer records in its own closure (`late = 0`) and its persisted witness precedes `observed_at`, so the oracle reports nothing. A replay of the committed event under the original key writes no witness and replaces none | api (integration) | `test_study_review_native_check.py` | V, R | §5, §7 |
| AC-70 | Evaluation app on Linux (T15 harness), the crash cut with `contend`, and each revocation cause | Each cut (`after_tx1`, `after_practice`), with the cause applied and observed before the restart, and separately with access restored and observed after the restart; then one loop step on the restarted app | Every run ends with one Practice event under the original key and one matching `recorded` link, or `refused` with no event and no later write; no write is initiated inside an observed revoked interval; after a restoration the next write records with `access_checked_at` later than `restored_at`. The evidence names exactly which causes ran across a real process kill on Linux (profile removal, account disabled, learning policy, archived workspace) and which remain in-process only (T17 D6), never "all causes" | e2e (process kill) | `tests/responsibility/test_study_review_native_crash.py` | V, R | §7, §12 |
| AC-71 | Hardening brief, one settlement path (T19). The ledger, the product loop, a pending link of an expired review with and without a committed event, and the coordination hooks | (a) Inspect `StudyReviewLedger.retire_expired`; (b) the clock passes review expiry and one loop step runs; (c) the resolver's key wait expires while a writer holds the key | (a) `retire_expired` has no `native_event` parameter, and no code path outside `PracticeCheckPort` settles a link (static assertion over `deeptutor/` and `deeptutor_cli/`, and over the test-only callback removed). (b) Expiry scrubs content and settles nothing; the reconciler settles the link through the keyed resolver: `recorded/late` from the committed event, else `refused/native_source_unavailable`, scrubbed (AC-15 on the product path). (c) The wait is transient: the link stays `pending`, never refused. Any successful original write reconciles under the same identity; after a refusal no write under that key can happen | api | `test_study_review_notices.py`; `test_study_review_native_check.py` | R | §7 |
| AC-72 | Hardening brief, restore ownership from paired Practice inventory files (T20). The paired Practice inventory fixture (§10.1) | (a) `fence-restore` of the v3 cold backup whose Practice-only owner is current; (b) the same with that owner erased (identity absent, and separately named in the operator record); (c) the operator deletes that Practice backup, confirms the disposition, and re-runs; separately, the cut is retired; (d) `purge-copy` naming an owner whose Practice backup is shared; (e) the unrelated clean cut | (a) Accepted: a current Practice-only owner stays eligible; live-store absence is not applied to an owner with no study-review rows. (b) Refused `practice_backup_of_erased_owner` before any write; every file of the cut is byte-identical. (c) After the deletion and the confirmation the restore completes and the inventory reads `deleted`; a retired cut stays refused (`recovery_set_marked_for_deletion`). (d) The shared backup retires the whole affected cut (every file `delete`), never just one owner's file. (e) The unrelated clean cut keeps its entry, digests and dispositions unchanged and stays restorable | cli, unit | `tests/cli/test_study_review_cmd.py`; `tests/responsibility/test_study_review_ledger.py` | V, R, N | §5, §12 |
| AC-73 | The paired Practice inventory fixture; a wrong home; an invalid identity source; an operator record that does not verify; the stale-entry cut | (a) `fence-restore` of a cut with a retained file whose bytes differ from the inventory; (b) with a paired `chat_history.db` that is not cold; (c) the stale-entry cut: a `purge-copy` of a listed cold backup killed (test hook) after the copy's commit and before the final inventory rewrite, then `fence-restore` of that cut, then a `purge-copy` re-run naming fewer accounts than the marker, then one naming the same accounts, then `fence-restore`; separately, the same kill during `fence-restore`, then a `fence-restore` re-run; separately, an entry whose SHA-256 differs from its file with no marker; (d) of a cut with `delete`/`deleted` dispositions and no disposition confirmation; (e) from the wrong home, with an invalid identity source, with an unverified operator record | (a) `inventory_mismatch`; (b) `copy_not_cold`, checked for every retained paired file before the live set is replaced; (c) Before the copy's commit the entry carries `pending` (`action: "purge"`, `prior_sha256` equal to the listed SHA-256, `owner_ids`); after the kill it still does, with the stale SHA-256. `fence-restore` and the short re-run are refused `inventory_mismatch` and write nothing. The full re-run re-identifies the generation from the file's own `application_id` and `user_version`, finds no erased account's rows, re-derives the dispositions from the files present (the erased account's Practice backup `delete`), writes the file's SHA-256 and removes `pending`; `fence-restore` then reaches its other checks (here `recovery_set_marked_for_deletion` until that backup is deleted and the disposition confirmed). The killed `fence-restore` leaves `pending` with `action: "fence"`; its re-run exits 0 and removes it, and only then does the runbook replace the live set. The entry without a marker stays `inventory_mismatch` on every run, and no command rewrites its digest; (d) `disposition_unconfirmed`; (e) `identity_wrong_home`, `identity_unverified`, `operator_record_invalid` or `erasure_set_unavailable`. Every refusal writes nothing and leaves every file byte-identical; the 30/35-day retention, the stopped-copy checks and v1/v2/v3 schema preservation are unchanged (AC-66 still passes, its (c2) fixture carrying the version-2 disposition confirmation, §5.3) | cli, unit | `tests/cli/test_study_review_cmd.py` | V, R, N | §5, §12 |
| AC-74 | Hardening brief, complete verification coverage (T20). The verification cut fixture (§10.1) | (a) `verify` with `limit` smaller than the retained links, following `next` to the end; (b) a single page that does not reach the end; (c) a Practice file made unreadable; (d) the rehearsed representative cut restored with both databases (the study-review store and the Practice cut), run twice: once with a recorded link whose event is missing and a refused link whose event exists (findings expected), once clean | (a) `complete = true` only after every retained link was checked, including the older pending link resolved late; (b) `complete = false`, coverage reported as checked of retained, never a clean verdict; (c) counted in `unreadable`, never clean; (d) the first run lists both findings; the clean run has `checked > 0`, `unreadable = 0`, `complete = true` and both `recorded_missing_in_practice` and `refused_but_present_in_practice` empty. Operational scans label their coverage | api, cli rehearsal | `test_study_review_native_check.py`; the T23 rehearsal record | R | §12 |
| AC-75 | Hardening brief, eligible learner–item observations (T21). Recorded links of several learners and items in a visible accrual window: repeated checks of one item (AC-57), a changed item, a prose self-rating, a private self-assessment, prior native practice, an intervening study review, a Practice schedule change and an item with no follow-up | Build the D-6 report data | One eligible learner–item observation per learner–item (the §9.3 qualifier); changed items, prose self-ratings and private self-assessments are excluded from the objective evidence; prior practice, intervening reviews, schedule changes and missing follow-up are reported as distinct fields; the newest-200 summary and the first-later-event lookup are labelled descriptive and not used for the count | api | `test_study_review_native_check.py` | — | §12 |
| AC-76 | Hardening brief, the D-6 "due check opened after availability" measure (T21). The open receipts fixture (§10.1) | (a) A notice created in one window and made available in the next; (b) opened from the Due checks row, from a Continue card and by direct arrival; (c) "Not now" only; a fetch, a poll, a prefetch, a list display, and a submission without an open; (d) an open with access withdrawn and with the review withdrawn; (e) shadow rows; (f) the same check opened on two devices and the open command replayed; a pre-release open replayed after release; (g) the summary with `since`/`until` over the window, with small counts: 22 notices available and 3 opened; separately 22 available, 3 opened and 2 submitted without any open receipt; separately 12 available; (h) a check opened from Continue before its notice is released (due in quiet hours), then submitted after release | (a) Counted in the denominator of the window that holds `available_at`, keyed by `(notice_id, available_at)`, not by creation. (b) Each counts once, the first open at or after `available_at`, with entry `due_checks`, `continue` or `direct`; the Due checks count is reported separately; the notice's state is unchanged by the open. (c) None is an open; "Not now" keeps its acknowledgement; the submission without any open receipt counts in `missing_receipt`. (d) 404, nothing recorded. (e) Shadow rows never enter the denominator or numerator. (f) One counted open; the replay returns the first answer and writes nothing; the pre-release open's replay still answers `counted: false` and writes nothing. (g) Totals computed from raw rows; a total below 5 is `null`; no total is a sum of suppressed daily cells. 22 and 3: `available` 22, `opened` `null` (suppressed), no share, verdict `tripped`. 22, 3 and 2 missing: verdict `incomplete`, and the phase is unchanged. 12: verdict `insufficient`, no share. (h) The open answers `counted: false` and stores `check_open_uncounted:continue`; after release the check is neither counted nor in `missing_receipt` | api, web | `test_study_review_notices.py`; `test_study_review_native_check.py`; `web/tests/study-review-due-checks.spec.tsx`; `web/tests/guided-review.spec.tsx` | — | §6, §12 |
| AC-77 | Hardening brief, shadow is observation (T21). Opted-in checks scheduled while `visible`, the phase switch fixture (§10.1) | (a) Before the boundary: a notice's opportunity arrives under `shadow`; then `visible` is set and polls run inside the window. (b) During: `visible` is set before the opportunity arrives. (c) After: a check scheduled and released entirely in `visible`. (d) Restart: (a) with a fresh service after the switch. (e) Late wake-up: no poll across the opportunity, then the first poll observes `visible`; separately, observes `shadow`. (f) Stop: `enabled: false` across the opportunity, then `enabled: true` inside the window. (g) Released and dismissed notices across `visible` → `shadow` → `visible`. (h) Stop with shadow configured: `enabled: false` and `due_notices: "shadow"` across the opportunity, then `enabled: true` (still `shadow`) and one in-window poll, then `visible`; separately, `enabled: true` and `visible` set in one step. (i) `visible` set while the process is down across the opportunity | (a) The opportunity is recorded on the shadow row (`would_release` or `would_cap`) and the notice is never released after the switch; the check stays reachable in Continue and answerable. (b), (c) Released once, at the first in-window poll in `visible`. (d) As (a): the settled shadow row survives the restart and still blocks the release. (e) Observed `visible`: released at that poll (§8.7); observed `shadow`: recorded as passed and never released. (f) The stop pauses: released after `enabled: true` (stop and shadow differ). (g) `available`, `acknowledged` (including `not_now`) and `opt_in_off` are unchanged by any switch; no switch creates a second notice or takes a second day. (h) Stepwise: the first poll after `enabled: true` observes `shadow` and records the opportunity as passed; the notice is never released after `visible`. In one step: released at the first in-window poll (the accepted limit of §8.4; no shadow record exists). (i) As (e) observed `visible`: released at the first in-window poll after restart (the accepted limit and runbook dependency of §8.4) | api | `test_study_review_notices.py`; `test_study_review_execution.py` (loop) | R, S | §6, §12 |
| AC-78 | Hardening brief, the newest eligible revision owns the reminder (T21). Revisions 1 and 2 of one review, both practice-bound to E1, with reminders | (a) Revision 2 schedules, then revision 1 (reverse order); (b) an old tab of revision 1 posts `remind: true`; (c) both schedule commands are replayed; (d) revision 1's check is submitted | (a) Revision 1's notice is written `suppressed/superseded_by_revision` with no day and its shadow row `closed`; revision 2's notice stays the only actionable one. (b) 409; nothing created or reopened. (c) Replays return the stored projection, spend no notice slot and write no notice. (d) Accepted; one genuine Practice event; no second notice | api | `test_study_review_notices.py`; `test_study_review_native_check.py` | S | §6 |
| AC-79 | Hardening brief, copy (T22). `web/locales/de/app.json` and the other locales | (a) Read the `studyReview.notice.*` strings and the other new S1 German strings; (b) read the Coworker location and schedule copy (`companion.scheduleLocation`, `companion.scheduleSaved`) in every locale | (a) German addresses the learner in the existing informal register (du, dein), never formally (for example `studyReview.notice.failed` "Sie können …" becomes the du form); a possessive "ihr" that refers to a noun is not address; (b) every locale names the Coworker schedule a "scheduled chat job" (translated consistently with `companion.scheduleSaved`) in `companion.scheduleLocation` too, never a "scheduled task"; the existing "(not a work item)" clarification stays; `npm run i18n:check` passes | web | `web/tests/german-locale-quality.test.ts` (extend; reads every locale for (b); runs under `npm run test:node`); `npm run i18n:check` | — | §11 |
| AC-80 | Hardening brief, 320 px browser coverage (T22). The packaged native-check audit at 320 px, with a long prompt and a math prompt | Walk the reachable guided question and the earlier comparison steps; then the existing schedule, due check, outcome and caption steps; then the `StudyReviewInboxPage` Ready-filter path of Due checks | No horizontal overflow; every control at least 44 × 44 px; long prompts wrap; math renders inside the column. The Ready-filter path is audited with a suitable fixture if it is in the qualified user path; otherwise the audit records exactly where it is excluded and why. The 412 px main path still passes. The German 200 % companion finding stays tracked separately (T17 D9) | e2e | `web/tests/e2e/native-check.audit.ts` (extend); phase `native-check-browser` | — | §11 |
| AC-81 | Hardening brief, question rendering (T22). Guided questions with Markdown (emphasis, lists, code) and math, and one with raw HTML | Render the practice steps, the comparison and the check in `due`; keyboard only | The stored question renders through the safe Practice Markdown and math renderer (raw HTML is not executed); a semantic heading holds it and receives focus as §2.5 says; in `due` no title, source, hint or reference appears (the cue-free check contract) | web | `web/tests/guided-review.spec.tsx` (extend) | N | §11 |

---

## 11. Rollback plan and feature flags

### 11.1 Flags

| Flag | Location | Default | Effect | Who changes it |
| --- | --- | --- | --- | --- |
| `native_check` | `study-review-pilot.json` | `false` | New guidance rows may bind to Practice. Existing bindings complete. | Operator: first for the one-adult canary only, while the pilot file lists only the canary (§11.3 step 2); then for the measured cohort after X3 and X9 (§11.3 step 3). No per-member flag is added. |
| `due_notices` | `study-review-pilot.json` | `"shadow"` | `visible` shows the remind control and releases notices; `shadow` records shadow rows only and is observation: an opportunity that passes in shadow is recorded and never replayed after a switch back to `visible` (§8.4, AC-77). Distinct from the operator stop (`enabled: false`), which pauses | Operator: `shadow` through the canary and the 7-day consented shadow; `visible` for the 14-day accrual; back to `shadow` under the notice-open rule (§9.6, §11.3) and for the follow-up |
| `mode` (existing, offers) | `learning-offers-pilot.json` (`app/learning_offers.py`, `_OfferPilot.mode`) | — (required) | `shadow`: no suggestion is shown, so no practice-sourced review, guided check or notice can start from an offer (the only path to a practice-bound check; direct admission is chat-sourced and binds `private`); candidates are evaluated for relevance and timing only. `visible`: consenting members outside the holdout bucket see suggestions | Operator: `visible` for the canary alone (§11.3 step 2); `shadow` for the cohort's 7-day consented shadow; `visible` for the 14-day accrual; `shadow` again for the read-only follow-up (§11.3 step 3) |
| `enabled` (existing) | `study-review-pilot.json` | — | `false` stops every study-review write, including native writes; pending links wait | Operator: emergency and every hard integrity stop (§9.6) |
| `learner_entitlements_enabled` | `data/user/settings/system.json` (runtime settings) | `false` | With no caller passing a work kind, no observable effect in S1 | Not changed in S1 |
| `origin_surface` | Turn `config` from the Coworker client | absent | Removes `cron` for that turn | Client; can only subtract |

### 11.2 Rollback steps, least to most invasive

1. **Notices too distracting:** `due_notices: "shadow"`. Effect within one poll: no notice is released; existing notices stay as they are and can be acknowledged; an opportunity that passes while shadow is in force is recorded on the shadow row and is not released if `visible` returns (§8.4). Switch phases while the service runs.
2. **Stop new native bindings:** `native_check: false`. Effect on the next guided start. Already-bound checks still write to Practice, labelled, because the learner was told where the check goes when it was scheduled.
3. **Stop every write, including native writes:** `enabled: false`. Pending links wait without loss. Use this for any integrity alarm (§9.6).
4. **Code rollback below S1:** §5.3, with the pre-upgrade copy **and the restore-fencing step**; the old code starts with `enabled: false` until the fenced copy is in place. Rehearsed before the pilot (X4, AC-49).
5. **OD-7 rollback:** revert the `compose_enabled_tools` suppression, the cron executor skip and the client `origin_surface` key. Cron jobs were never deleted.

Practice events written by S1 are the learner's own answers. They stay after any rollback and keep their `origin` label (ARCHITECTURE.md §15.1).

### 11.3 Pilot enablement, canary and measurement (D-6, approved 2026-11-26)

The owner approved this protocol in the [continuation brief](./S1_CONTINUATION_PROMPT_2026-11-26.md); [OWNER_DECISIONS_2026-11-26.md](./OWNER_DECISIONS_2026-11-26.md#continuation-clarifications-2026-11-26-approved-brief) records it. Building and testing continue meanwhile. Before the cohort opens, the owner names the pilot operator, the qualified Linux deployment, the exact candidate revision, the enrollment dates and the stop and restore runbook (X9).

1. **Rehearse before real data.** Fresh temporary homes and seeded copies for the baseline, the migration, the process-kill tests and the fenced restore (and the T18 purge). Opening the new code can upgrade the store even with native checks off. Inventory the affected cron jobs (E6) before their behaviour changes. Attach E8–E10 evidence and the applicable G2 cases (X1, X2, X4 to X8) for the exact launch candidate.
2. **One scoped live canary.** After step 1, one consenting, operator-attested adult in one workspace on the approved Linux host. Both pilot files list only the canary: `learning-offers-pilot.json` with `mode: "visible"`, so the canary can accept a suggestion, and `study-review-pilot.json` with `native_check: true` and `due_notices: "shadow"`. The canary's checks are qualification evidence and do not count toward the cohort target of step 3. The existing live provider path reaches `ready`, and the learner's check records its original Practice event and provenance. This closes X3 and AC-43 and is the limited qualification step before wider G2 enablement. Adult attestation is recorded for every pilot member (E10); the known-minor refusal stays (OD-22, AC-50); a self-editable profile age is never proof of adulthood.
3. **The measured cohort, after qualification.** Both flags are set for each phase:
   - **7 days of consented shadow:** offers `mode: "shadow"` and `due_notices: "shadow"`. `native_check` is already `true`, but no suggestion is shown, so no practice-bound check starts. This week measures only shadow candidate relevance and timing, and **no check from it counts** toward the target.
   - **14 days of visible accrual:** offers `mode: "visible"` and `due_notices: "visible"`. Only checks recorded in this phase count toward the target.
   - **Up to 21 days of read-only follow-up per objective check:** offers back to `mode: "shadow"` and `due_notices: "shadow"`. The study-review pilot's `ends_at` has passed (the existing read-only rule; pending links still reconcile, Q8). Follow-up reads only later native Practice events (§9.3).

   One workspace per adult. Enrollment and measurement consent stay distinct from the per-check reminder opt-in. Target: 30 distinct learner–item native checks across at least five attested adults. If coverage is short, extend the window or report insufficient evidence before advancing (G3).
4. **Hard integrity stops.** Any duplicate Practice event, refused link with a native event present, write initiated after observed revocation, wrong-scope exposure, or cancelled or erased data revived by a restore halts the affected writes with the operator stop control (`enabled: false`; the §9.6 rows). Preserve evidence, investigate and record the restart decision. The stuck-native-operation alert stays, and timeouts and held spend are reviewed weekly (§9.6).
5. **Measure the right thing.** Report availability, actual display when observed, opens, dismissals and suppression reasons, each with its own denominator. The product targets stay: at least 50 % meaningful completion, at most 20 % dismissal and at most 10 % wrong-topic or already-known feedback, under the prior definitions ([STUDY_SUGGESTIONS_EVIDENCE.md](../persistent-personal-agent/coworker-programme/STUDY_SUGGESTIONS_EVIDENCE.md)). If fewer than 20 % of at least 20 available due notices are opened, reminders return to shadow and delivery and timing are investigated; low opens alone are inconclusive. **The open is the D-6 "due check opened after availability" measure of §9.3** (hardening brief, 2026-11-27): the denominator is distinct notices first made available in the visible accrual window, keyed by notice and available time; the numerator is the first actual authorized open of the exact eligible due check after release, from Inbox, Continue or an authorized direct route, with the entry point as provenance and the Due checks row's opens reported separately; acknowledgements, fetches, polls, prefetches, displays, a submission alone and "Not now" are not opens; missing receipts mark the measure incomplete, a reported state that blocks a clear verdict and G3 but changes no phase (§9.6); cohort reporting keeps its privacy suppression on window totals. Reminders stay in shadow if this observation cannot be made reliably before the visible phase. The offer completion and interruption measures stay as separately approved. Keep objective grades, prose self-report, adjusted Practice due dates, prior practice, exact lag, item changes and missing follow-up distinguishable. The cleanest delayed-retrieval observations are unchanged learner–item pairs with no intervening same-item practice. The report counts **eligible learner–item observations** by the §9.3 qualifier (deduplicated per learner–item; changed items, prose self-ratings and private self-assessments excluded from the objective evidence; prior practice, intervening reviews, schedule changes and missing follow-up distinguished), and treats later native activity separately. The newest-200 next-review summary and the first-later-event lookup are descriptive activity aids; supporting G3 needs a qualified cohort query or an audited analysis. Small samples and comparison arms are reported descriptively (§9.3): the prior direct Practice path is self-selected, and Practice scheduling changes the timing of later events. A novel-item transfer claim needs a separate common-time assessment design.

---

## 12. Student eligibility barrier

### 12.1 The exact gate

`NativeResponsibilityAccess.current` (foreground) and `current_account` (background) raise `AccessError("access_denied")` when the native record has `preset == "learner"` or `grants.load_grant(id)["learning_policy"] is not None` (`app/container.py:124-125, 206-207`) [code]. Every account aged 6–15 has a learning policy by construction (R4 §5). The gate runs before any pilot file is read, so listing a child in a pilot file grants nothing. Further barriers sit behind it: both pilot files require `adult_confirmed: true` per member (`app/study_review.py:98`; `app/learning_offers.py:143-144`); S1 refuses a member whose `learner_profile.age` is below 18 (OD-22), which closes the gap for a standard-preset 16–17-year-old with a recorded age; and `mastery_path` is not a grantable learning capability (`multi_user/grants.py:23-26`). Every member is admitted only on the operator's recorded attestation (E10, clarified 2026-11-26), whether or not an age is recorded. `learner_profile.age` is self-editable (`api/routers/auth.py:1579`), so the age check refuses known minors and proves nothing about adults.

### 12.2 What S1 changes

Nothing observable. S1 adds:

- `deeptutor/multi_user/entitlements.py` with the values of ARCHITECTURE.md §5.6, `EntitlementStore.issue/revoke/current` and validation: grantor is a guardian holding `manage_restrictions` over that learner, or an institution admin; `consent_record_id` non-empty; no self-issue; finite expiry; one live entitlement per `(account, workspace, work_kind)`; no stored age band. `current()` re-checks the grantor's authority at use (guardian link and `manage_restrictions`, or the admin role) and returns `None` when it is gone. The S3 rules for consent source per role, conflicts, learner narrowing and withdrawal disposition (ARCHITECTURE.md §5.6) are **not** implemented in S1; S1 only fixes the store shape so they need no migration.
- An optional keyword `work_kind: str | None = None` on `current` and `current_account`. The learner branch becomes: deny, unless `entitlements_enabled` is true **and** `work_kind` is not `None` **and** the reader returns a live entitlement for that account, workspace and kind. Every other predicate stays (native JWT, no device credential, role and username stability, workspace scope, archive on write).
- No product caller passes `work_kind` in S1. AC-37 asserts this statically. So even with the flag on, the barrier is unchanged for every route and the background loop.

### 12.3 What "authorized expansion" means

An expansion is authorized only when all of these hold: an owner decision on OD-4 (D-5, D-13, D-14) is recorded; a guardian or institution admin has issued a per-work-kind, expiring entitlement tied to a consent record; the account's age band selects a reviewed model profile; and a product caller is changed, in a reviewed slice (S3), to pass the work kind for exactly the routes that entitlement covers.

### 12.4 Consent and age evidence required

| Evidence | Required content |
| --- | --- |
| Consent record | Per grantor role (ARCHITECTURE.md §5.6): a guardian grant cites a guardian consent record (guardian linked through `guardians.json` with `manage_restrictions`, learner account, scope of work kinds and workspace, date, method, expiry, revocation route); an institution grant cites an institution consent record for a rostered learner that names the guardian's consent. A linked guardian's refusal overrides an institution grant. |
| Age | The band comes from the learning policy only (6–8, 9–12, 13–15; `multi_user/grants.py:24`). No learning policy carries 16–17, so an account aged 16–17 cannot hold an entitlement until OD-4(a) names the age source and band. Unknown age is treated as a minor on the student route. Ages 16–17 are treated as minors for any audience beyond self (OD-4). |
| Model profile and guardian report | Pinned, child-safety-reviewed profile per age band; the guardian report as defined once in ARCHITECTURE.md §13.3 (what is enabled, who granted it and until when, the learner's own narrowing, when it last ran; no learner content and no evidence) |
| Learner controls | Decline, pause and stop for each entitled work kind; they only narrow (ARCHITECTURE.md §17.4) |
| Withdrawal | Disposition per ARCHITECTURE.md §5.6: learner-private work and outcome links deleted; Practice events kept with their `origin` label |

### 12.5 Proof before broader release

| Step | Evidence | When |
| --- | --- | --- |
| 1 Seam off | AC-9 with the flag off and on, no entitlement; AC-37 static assertion | S1 (G2) |
| 2 Negative matrix | AC-37 store negatives; then the ARCHITECTURE.md §17.4 step 2 adapter matrix in `test_handoff_access.py` | Store S1; adapter S3 |
| 3 Revocation and withdrawal oracles | Revoking stops every write within one poll and every read at once; notices `access_lost`; queued work fenced without an attempt row; withdrawal leaves no study-review row of that learner and work kind | S3 |
| 4 Learner agency and guardian visibility | Decline, pause and stop tests; the learner sees what the guardian report shows; report test | S3 |
| 5 Child-safety review | Model profiles; OD-11 memory gating; `cron` unmounted (AC-19, S1) | Before S3 pilot |
| 6 Shadow, then consented pilot | Synthetic learner accounts in the evaluation harness; then one consented pilot with its own measurement window | S3 |

---

## 13. Implementation task breakdown

Rules: work test-first; never touch `.env`, `data/` or keys; run focused files only, each with `export DEEPTUTOR_HOME=$(mktemp -d)` first; keep diffs small; update the T16 contracts alongside the behaviour. A task is done only when its tests pass and `python scripts/check_architecture.py` prints OK.

**T1. Practice provenance and read helpers**
- Files: `deeptutor/services/practice/storage.py`; `tests/api/test_practice.py`.
- Do: add `origin: dict | None = None` (keyword) to `review`; store it under `outcome["origin"]` only when not `None`; in the replay branch also compare `json.loads(previous["outcome_json"]).get("origin") != origin` → `ReviewConflict`. Add `read_check_item`, `read_native_reviews_since` (with `exclude_origin`, §6.5), `read_first_native_review_after`, `read_event` as `mode=ro` connections (copy the `read_due_mistakes` connection pattern at `:227-235`). Extend `state()` with `last_review` from the newest event of the entry, exposing only `reviewed_at`, `rating`, `self_report` and `origin` reduced to `kind`, `aid`, `reference_access`, `delay_s`.
- Done: AC-29, AC-30, AC-52 (analytics and notebook part); new tests for each helper, including `read_native_reviews_since` ignoring events of the same revision's origin and counting another revision's.
- Test: `timeout 300 python -m pytest tests/api/test_practice.py -q -p no:cacheprovider`

**T2. Pure check rules**
- Files: `deeptutor/services/responsibility/study_review_checks.py` (new); `tests/responsibility/test_study_review_checks.py` (new).
- Do: `NS`, `native_request_id(review_id, revision, guidance_version) -> str`, `notice_id(review_id, revision) -> str`, `@dataclass(frozen=True) Window(tz, start, end)` with `Window.parse(dict) -> Window` raising `ValueError` on invalid zone or bounds, `notice_initial_state`, `notice_release`, `objective_rating(correct: bool) -> Literal["again","good"]`, `origin_record(review_id, revision, delay_s, preceded) -> dict` (with `aid = "none_offered"`, `reference_access = "retrievable"`; called once at tx1, and its JSON is stored as `origin_json`). Standard library only.
- Done: AC-6 (unit part), AC-44; property-style table tests for windows at 0/1440 bounds.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_checks.py -q -p no:cacheprovider`

**T3. Ledger schema v3 and migration**
- Files: `deeptutor/services/responsibility/study_review_ledger.py`; `tests/responsibility/test_study_review_ledger.py`; `tests/responsibility/test_study_review_guidance.py` (update the v1 migration test to expect `user_version == 3`).
- Do: `_SCHEMA_VERSION = 3`; keep `_SCHEMA` and the v2 `_GUIDANCE_SCHEMA` as frozen constants for recognition; add `_GUIDANCE_SCHEMA_V3` and the other §5.1 statements as constants; implement §5.2 exactly, including the pre-upgrade copy, the version re-read inside `BEGIN IMMEDIATE` and the WAL retry. The migration connection must not use `_transaction` (it needs `foreign_keys=OFF`).
- Done: AC-21, AC-22, AC-59; the full existing ledger and guidance suites pass.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_guidance.py -q -p no:cacheprovider`

**T4. Lease renewal, incarnation, attempt closure**
- Files: `study_review_ledger.py`; `tests/responsibility/test_study_review_ledger.py`.
- Do: `renew(review_id, revision, lease_id, *, lease_seconds=180) -> Literal["renewed","stopping","lost"]` (§8.2), updating the revision and the attempt in one transaction and raising on busy or I/O errors so the caller retries; `start_incarnation() -> int` (`stopping` → `cancelled`/`fenced_no_effect`); `claim(eligible, *, lease_seconds=180, incarnation)` stamps `owner_incarnation` and closes earlier open attempts of the revision with `lease_expired`; `_end_attempt` takes `close_basis` (`finished`, `stopped` when `stop_target` is set, or `fenced_no_effect`); `finish(…, stop_basis="fenced_no_effect")` closes the attempt, leaves its reservations unsettled and applies the normal retry rule instead of fencing to `stop_not_confirmed`; `reserve_usage` enforces the account-wide 24 h ceiling (sum by `owner_id` across workspaces, held reservations included) and `reserve_usage_result` reports the refusal reason (`lost`, `duplicate`, `budget_exhausted`) from the same transaction (§8.2), while `reserve_usage` stays the boolean form for callers that do not need the reason; `_CONTROL_STATES` allows `retry` and `request_changes` from `stop_not_confirmed` when no attempt of the revision has `expires_at > now`; `fence_restored_copy(restored_path) -> dict` (§5.3).
- Done: AC-12 (ledger part), AC-48 (ledger part), AC-49, AC-54 (ledger part), AC-60 (ledger part), AC-65 (ledger part); renewal unit tests for each return value; existing claim and finish tests pass.
- Test: same file.

**T5. Ledger guidance, outcomes and notices**
- Files: `study_review_guidance.py`, `study_review_ledger.py`; `tests/responsibility/test_study_review_guidance.py`, `tests/responsibility/test_study_review_notices.py` (new).
- Do, in `study_review_guidance.py`: extend `GuidanceAction` and `GuidancePhase` with the new values; `GuidedQuestions.for_binding(result, binding)`; `GuidedPractice` gains `binding`, `submitted_at`, `self_assessment`, `remind`, `window`; `apply` implements the action matrix of §6.1.1 for actions that need no outcome link; the projection follows §6.1.2.
- Do, in `study_review_ledger.py`: `guided(…, binding)` and `guided_action(…, binding, command_id, fields…)` write receipts and, when scheduling, create the notice or shadow row; `submit_check(…) -> dict` (tx1: receipt, guidance, link `pending`, notice acknowledge or suppress, returns `native_request_id` and the payload); `rate(…)` (tx1 for prose); `record_outcome(id, revision, native_request_id, rating, correct, native_due_at)` and `refuse_outcome(id, revision, native_request_id, refusal)` (tx2; both idempotent on a terminal row; both set guidance `checked` and `version + 1`); `pending_outcomes(older_than, limit)`; `list_notices(owner, workspace, limit)`; `acknowledge_notice`, `stop_notice`; `release_due_notices(batch)` (one transaction per notice; the cap check and index are per `(owner, workspace, day)`; a capped notice is written with no day); `suppress_notices(owner, workspace, reason)`; `supersede_earlier_revisions(id, revision, entry_id)` (called inside the scheduling transaction); reminder re-enable from `suppressed/opt_in_off` when never released; `open_native_targets(batch)` for the sweep; `held_back(owner, workspace, id, revision, prospective_binding) -> bool`; `erase_account(owner)`; `operator_counts(since)`; extend `retire_expired` per §5.7; extend `guided_status` and `guided_targets` with `submitted`.
- Done: AC-6, AC-7, AC-10 (ledger part), AC-15, AC-27, AC-28, AC-34, AC-57, AC-58, AC-61 at the ledger level.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_guidance.py tests/responsibility/test_study_review_notices.py -q -p no:cacheprovider`

**T6. Practice check port**
- Files: `deeptutor/app/study_review_checks.py` (new); `study_review_ledger.py` (`note_access_check`, and `record_outcome` keeping a persisted `access_checked_at`); `tests/responsibility/test_study_review_ledger.py` or `test_study_review_notices.py` for those two.
- Do: `class PracticeCheckPort` with `async bindable(workspace_id, pin) -> bool`, `async check_item(workspace_id, pin) -> CheckItem` (raises `NativeUnavailable` for unreadable, `StudySourceUnavailable("withdrawn")` for withdrawn), `async native_since(workspace_id, entry_id, since) -> float | None`, `async record(workspace_id, pin, op) -> NativeResult` with `kind in {"recorded","refused","transient"}` per §8.1. It builds the payload only from the outcome row (`pending_answer`, `rating`, `self_report`, `origin_json`). Inside one `asyncio.to_thread` closure it rechecks access (`current_account` plus pilot membership), re-resolves the pin with `resolve_learning_review_source` and compares the digest, reads the current version from `read_check_item`, persists `access_checked_at` on the pending link (`note_access_check`), calls `PracticeStore.review`, and runs tx2 before the closure releases the key. It maps a version-race `ReviewConflict` (no event under the key) to a re-read and retry (at most 2); a denial, digest mismatch, `LookupError`, `ValueError` or payload-mismatch `ReviewConflict` first calls `read_event(native_request_id)` and returns `recorded` with `late = True` when an event exists, else `refused` (`access_lost` or `native_conflict`); `sqlite3.Error` and `OSError` → transient. Context variables carry the workspace scope into the thread. It never imports `study_review_ledger`. It owns the single coordination path of §8.1 (AC-64): a per-key `threading.Lock` keyed by `native_request_id` in a map guarded by one mutex with a reference count (§8.1 item 1), taken inside the thread closure; under it the writer proceeds only while the link (read from the ledger object passed in) is `pending`, persists `access_checked_at` before the Practice write and runs tx2 before releasing the key, and every refusal reads `read_event` under the owner's content-free bookkeeping scope and commits `refuse_outcome` before releasing the key; a key wait longer than the injectable `key_wait_seconds` (default 5 s) is transient. The authority recheck (account, workspace, pilot membership, source) runs immediately before every new write; a definite denial still calls `read_event` before refusing (AC-67). It exposes the no-op test hooks of §10.1.
- Done: unit tests inside `test_study_review_native_check.py` for each mapping, using a real temporary Practice DB; AC-51, AC-56, AC-64 (port part), AC-67 (port part).
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_native_check.py -q -p no:cacheprovider -k port`

**T7. Service loop, heartbeat and pilot keys**
- Files: `deeptutor/app/study_review.py`; `deeptutor/app/learning_offers.py` (OD-22 member check only); `tests/responsibility/test_study_review_execution.py`; `tests/api/test_learning_offers.py`.
- Do: `start` takes the store lock (§8.2) before creating the loop task; `_Pilot` gains `native_check: bool = False`, `due_notices: Literal["shadow","visible"] = "shadow"`; the member check refuses a recorded `learner_profile.age < 18` (OD-22) in `actor` and in the loop; log the profile digest on change. In `_run`: incarnation once, then the §8.6 order including the per-member access recheck, `revocation_observed` and `access_restored_observed` (the in-memory revoked-interval map of §6.9, also closed by `actor`), each step in its own `try/except Exception` with a log. In `_work`, a timeout or exception while the call is outstanding finishes with `stop_basis="fenced_no_effect"` instead of `stop_confirmed=False`, with bounded automatic requeue below three attempts and a learner-retryable `failed/provider_unavailable` at exhaustion (§8.2, AC-48); the reservation goes through `reserve_usage_result` (never `reserve_usage` followed by a re-read of `reserved_tokens_24h`, which would label a lost lease `budget_exhausted` whenever the account is near the ceiling): only a `budget_exhausted` result finishes `failed/budget_exhausted` with the log, while `lost` and `duplicate` end as a fence. Call `retire_expired` without `native_event` (T19 removes the parameter, AC-71) and settle every pending link, including those of expired reviews, through the port's coordination path (§8.1 item 6); a process without the store lock runs no resolver. Split `_work` into `_work_body` (existing code) and the heartbeat wrapper of §8.2, including the `lease_lost` handling so `_run` never sees a `CancelledError` from a lost lease. Add `reconcile_pending_outcomes`, `native_sweep`, `erasure_sweep` (two observations 24 h apart, per-sweep bound), `verify_outcome_links` (bidirectional), `operator_summary` (with origin breakdown and next native review outcome), the HMAC `owner_hash` helper, and the `_crash(label)` hook (no-op by default). Report the availability reason (§6.6) instead of swallowing `ProfileError`.
- Done: AC-8 (loop part), AC-11, AC-12, AC-24 (loop part), AC-39, AC-40, AC-41, AC-48, AC-50 (loop part), AC-53, AC-54, AC-58, AC-60, AC-64 (reconciler and expiry part), AC-65 (loop part), AC-67 (loop part).
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_execution.py -q -p no:cacheprovider`

**T8. Router**
- Files: `deeptutor/api/routers/study_reviews.py`; `tests/responsibility/test_study_review_native_check.py` (new).
- Do: new command model and validators (§6.1.1); `_guide` computes the prospective binding, routes `check` and `rate` through `submit_check` or `rate`, the port, and `record_outcome`/`refuse_outcome`, calling `service._crash` at the three labels; extended view; notice routes and operator routes declared **before** `/{review_id}`; `held_back` in detail and download; availability reason. `check` and `rate` return 503 before tx1 in a process that does not hold the store lock (§8.1 item 5); the protected review, notice and outcome projections are refused for an archived workspace on read (§6.9); replies and receipt lookups report the link's true state or unavailable (AC-67).
- Done: AC-1 through AC-5, AC-8, AC-9 (route part), AC-14, AC-17, AC-23, AC-25, AC-26, AC-32, AC-33, AC-35, AC-36, AC-42, AC-50, AC-51, AC-63 (route part), AC-64 (route part), AC-67 (route part).
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_native_check.py tests/responsibility/test_study_review_guidance.py -q -p no:cacheprovider`

**T9. Continue**
- Files: `deeptutor/api/routers/continue_targets.py`; `tests/api/test_continue.py`.
- Do: §6.4 fields; include `submitted`; sort; keep the due-cue rule; list no target for an archived workspace or after observed revocation, and report the outcome's true state (AC-67).
- Done: AC-31, AC-67 (Continue part); existing `test_continue_reopens_guided_progress_and_a_due_check_without_clues` extended with notice state and the superseded label data.
- Test: `timeout 300 python -m pytest tests/api/test_continue.py -q -p no:cacheprovider`

**T10. Entitlement seam**
- Files: `deeptutor/multi_user/entitlements.py` (new); `deeptutor/app/container.py`; `tests/multi_user/test_entitlements.py` (new); `tests/responsibility/test_handoff_access.py`.
- Do: §5.6 store and §12.2 adapter change. The container reads `learner_entitlements_enabled` from system settings (default `false`) and logs `entitlements.flag` at WARNING when true. The static assertion of AC-37 greps `deeptutor/` for `work_kind=` in calls to `current(` and `current_account(` and expects none outside tests.
- Done: AC-9 (adapter part), AC-37.
- Test: `timeout 300 python -m pytest tests/multi_user/test_entitlements.py tests/responsibility/test_handoff_access.py -q -p no:cacheprovider`

**T11. Cron (OD-7)**
- Files: `deeptutor/services/session/turns/request_preparer.py` (pop `origin_surface` next to `linked_task_ids` at `:204`; accept only `"coworker"`; ignore anything else); `deeptutor/services/session/turns/executor.py` (`UnifiedContext(metadata=…)` includes `origin_surface`); `deeptutor/services/session/turns/executor.py` also records the turn owner's learning-policy flag in metadata; `deeptutor/agents/_shared/tool_composition.py` (`compose_enabled_tools` takes a required `owner_policy: OwnerToolPolicy`; `cron` is suppressed when `learning_policy` is true, `origin_surface == "coworker"`, or the policy is `unknown()`); `deeptutor/agents/loop/pipeline.py` and `deeptutor/agents/question/pipeline.py` build `OwnerToolPolicy` from the turn metadata; `deeptutor/services/cron/executor.py` (skip jobs of learning-policy or learner-preset owners with `("skipped", "learning_policy")`); `deeptutor/services/cron/repository.py` (`update_if_present(payload) -> bool`, an `UPDATE … WHERE id = ?`); `deeptutor/services/cron/service.py` (`_run_job` uses it and drops the in-memory job when it returns `False`); tests in `tests/agents/chat/test_agent_loop.py`, `tests/agents/question/` and `tests/services/cron/test_cron_service.py`.
- Done: AC-18 (server part), AC-19, AC-20, AC-55; `tests/services/cron/` all pass.
- Test: `timeout 300 python -m pytest tests/agents/chat/test_agent_loop.py tests/agents/question tests/services/cron -q -p no:cacheprovider`

**T12. Web types and contracts**
- Files: `web/features/study-review/model.ts`, `api.ts`; `web/features/continue/model.ts`; `web/lib/practice-api.ts`; `web/contracts/generated/api.ts`.
- Do: §6.10; `submitGuidedReviewAction` takes a `GuidedCommand`; add `listDueNotices`, `acknowledgeNotice`, `stopNotice`, `readCommand`; regenerate contracts.
- Done: `npm run contracts:check` and `npm run typecheck` pass.
- Test: `cd web && npm run contracts:generate && npm run contracts:check && npm run typecheck`

**T13. Guided page**
- Files: `web/features/study-review/GuidedReviewPage.tsx`; `web/components/learning/practice/PracticeAnswerField.tsx` (new, extracted without behaviour change from `PracticeSession.tsx:230-311`); `PracticeSession.tsx`; `web/tests/guided-review.spec.tsx`.
- Do: the schedule step; the check view per binding using `PracticeAnswerField` for objective items; confidence chips with verbal anchors and Skip; rating group; self-assessment; outcome lines; the live region; `sessionStorage` recovery with the receipt-lookup states of §6.1.3; focus rules including 409 replacement (§2.5); per-phase disclosure (§6.1.2); reminder re-enable control. Keep the 5 s refresh of the guided page.
- Done: AC-13 (web), AC-14 (web), AC-38, AC-62, AC-63 (web); `web/tests/practice-workflow.spec.tsx` still passes after the extraction.
- Test: `cd web && timeout 300 npx vitest run tests/guided-review.spec.tsx tests/practice-workflow.spec.tsx`

**T14. Inbox, result page, Continue card, Practice caption, Coworker label**
- Files: `web/features/study-review/DueChecks.tsx` (new), `StudyReviewInbox.tsx`, `StudyReviewResultPage.tsx`; `web/features/responsibilities/Inbox.tsx`; `web/features/continue/ContinueCard.tsx`; `PracticeSession.tsx`; `web/features/chat/ChatStateAdapter.tsx`; `web/features/companion/CompanionConversation.tsx`; the six `web/locales/*/app.json`.
- Do: Due checks section in both Inbox paths with a 30 s refresh while visible; the held-back line; Continue labels "Check due", "Saving to Practice…", "You practised this in Practice on {date}"; the Practice "Last review" caption ("no hints in the check" for objective checks, "Self-rated check after guided review" for prose; the elapsed part follows AC-45 as amended 2026-11-27, delivered by T22); `config.origin_surface = "coworker"` in `submitCompanionText`; relabel `companion.scheduleSaved` to "Saved as a scheduled chat job (not a work item)" with translations in every locale; the result-page status copy of §8.2 (new `studyReview.notice.budget_exhausted`; no copy says the provider stopped, finished or billed).
- Done: AC-18 (web), AC-45, AC-46, AC-48 (copy part); `npm run i18n:check` passes.
- Test: `cd web && timeout 300 npx vitest run tests/study-review-due-checks.spec.tsx tests/responsibility-inbox.spec.tsx tests/study-review.spec.tsx tests/companion-conversation.spec.tsx tests/practice-workflow.spec.tsx && npm run i18n:check`

**T15. Harness crash cut and packaged audits**
- Files: `tests/responsibility/evaluation_app.py` (crash cut with the `contend` option, §10.1); `tests/responsibility/test_study_review_native_crash.py` (new); `web/tests/e2e/native-check.audit.ts` (new); `web/tests/e2e/offer-review.audit.ts` (pin `native_check: false` in its pilot file).
- Do: the crash cut of §10.1; the e2e audit for journey steps 4–9 at 412 px with the synthetic clock the existing audit uses.
- Done: AC-3P; AC-64 (process-kill cuts at `after_tx1` and at `after_practice` with a resolver blocked on the key); X2.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_native_crash.py -q -p no:cacheprovider`; the Playwright audits through the project's existing audit command for `offer-review.audit.ts`.

**T16. Contracts**
- Files: `spec/backend/api-responsibilities.md` (private study review section: binding, phases, actions, notices, held-back rule, outcome links, retention, availability reason, operator routes, the OD-17 ceiling as 61,440 reserved output tokens per account across all enrolled workspaces per rolling 24 h with its refusal reasons (`reserve_usage_result`, the order `lost`, `duplicate`, `budget_exhausted`, and the operator spend count `accounts_at_ceiling`), the bounded provider-timeout retry, the per-key native coordination path, and `purge-copy`; and, as amended 2026-11-27, the AC-48 (b) withdrawal behaviour: zero new provider dispatches and reservations after detection, the already-created local claim's attempt row closing `fenced` with the revision `blocked/access_changed`, reported apart from provider attempts and held usage); `spec/backend/api-practice.md` (`origin`, `last_review`, read helpers); `spec/backend/api-learning-offers.md` (one note: offers and due notices are separate consents); `spec/web/features-responsibilities.md` (Due checks, check view, Continue labels); `spec/backend/multi-user.md` (entitlement seam, off).
- Done: each contract states the S1 behaviour and cites the code; no other spec file changes.

**T17. Final verification and rollback rehearsal**
- Do: run every file named in §10.3, the regression set of AC-47, `python scripts/check_architecture.py`, `lint-imports`, `cd web && npm run check:fast`; rehearse §11.2 steps 1–4 on a copy of a seeded home, including `fence-restore` (T18); run `fence-restore` on a restored v3 cold cut (it reapplies current erasures before the loop claims, §5.3) and then `verify`; write the results record (counts, commands, failures) for the independent implementation review.
- Done: X1, X2, X4, X6, X7, X8. X3 closes on the one-adult canary, run by the operator on the approved Linux host after these (§11.3 step 2); X9 is the owner's pilot opening record. After the 2026-11-27 hardening, T17 is re-run in full on the final candidate as T23.

**T18. Restore-fencing command**
- Files: `deeptutor_cli/study_review_cmd.py` (new); the command registration in `deeptutor_cli/__main__.py`; `deeptutor/services/responsibility/study_review_ledger.py` (`purge_copy`; `fence_restored_copy` extended to v3 cold backups); `deeptutor/multi_user/identity.py` only if a small public read helper for the stored records plus the bootstrap admin is needed; `tests/responsibility/test_study_review_ledger.py`; `tests/cli/test_study_review_cmd.py` (new).
- Do: `deeptutor study-review fence-restore <copy> [--operator-record <file>]` obtains the ledger through the owner port and calls `fence_restored_copy` (T4, extended here to v3 cold backups). It accepts a v1 or v2 pre-upgrade copy and a v3 cold backup under the location and inventory rule of §5.3 purge step 2. It reapplies the current erasure set (live store, verified identity source, operator record). It refuses while `study-reviews.lock` is held (the process must be stopped), and when it cannot establish the current erasure set (§5.3, restore and blocked restore). It prints counts only. Separately, `deeptutor study-review purge-copy <copy> --account <owner_id>… [--operator-record <file>]` (OD-5 as clarified 2026-11-26) implements §5.3 "Purging an erased account from a retained copy": it verifies the deployment identity source through the identity module, bootstrap admin included, and requires a verified operator record when the cross-check is vacuous or `users.json` holds no record (§5.3 step 1); it verifies the stopped copy and its backup generation (the pre-upgrade copy beside the live store, or a cold backup listed in `study-review-backups.json`); purges only named accounts that have authoritative deletion evidence or a verified operator record (absence of a review row, or an empty identity file, is never enough); calls the ledger's `purge_copy(copy_path, accounts)`, which opens the copy with a direct connection (never through `StudyReviewLedger`, so no migration, no WAL switch and no new `.pre-v3-*` copy) and deletes in one `secure_delete` transaction while preserving `application_id`, `user_version`, the schema text and the journal mode; prints the recovery-set inventory (copy, `-wal`/`-shm`/`-journal` sidecars, paired Practice backups) with dispositions, and rewrites a purged cold backup's inventory entry atomically; and logs `study_review.copy_purged` with counts and dispositions only. It takes the home's `study-reviews.lock` for the whole run, refuses while it is held, and keeps the wrong-home guard. Purge and restore fencing stay separate commands.
- Done: AC-49; AC-66 (including legitimate erasure of the last pilot member with an operator record, a wrong-home or wrong-but-empty identity source with one- and two-member cohorts refused, restores from the purged v2 copy and the purged v3 cold backup, the blocked cold restore, and the inventory and its update); `check_architecture.py` OK.
- Test: `timeout 300 python -m pytest tests/cli/test_study_review_cmd.py tests/responsibility/test_study_review_ledger.py -q -p no:cacheprovider -k "fence or purge"` (the selection must collect at least one purge test and one fence test).

### 13.1 Hardening tasks (owner's hardening brief, 2026-11-27)

These tasks implement the [hardening brief](./S1_HARDENING_PROMPT_2026-11-27.md) against this spec, one batch each. Scope limits stay: adult Practice-based delayed recall, the native Practice owner, no student, teacher or outbound expansion, no new execution host, flags default off. Each task keeps its contract (T16 files) in sync and passes `python scripts/check_architecture.py` and `lint-imports`.

**T19 (batch H1). Current authority at every new native write, one settlement path, the AC-48 (b) blocked claim**
- Files: `deeptutor/app/study_review_checks.py`; `deeptutor/app/study_review.py`; `deeptutor/services/responsibility/study_review_ledger.py`; `tests/responsibility/test_study_review_native_check.py`, `test_study_review_execution.py`, `test_study_review_notices.py`, `test_study_review_native_crash.py`; `tests/responsibility/evaluation_app.py` (hooks only); `spec/backend/api-responsibilities.md`.
- Do: the final admission before every new Practice transaction, version retries included, ordered against observed revocation with its persisted witness and a narrow gate (§6.9 step 7, §8.1); the T19 hooks (§10.1); remove the `retire_expired(native_event=)` callback and move the AC-15 evidence to the loop (§8.1 item 6); a withdrawn source makes no provider dispatch or reservation, closes an already-created claim `fenced` with the revision `blocked/access_changed`, and the operator summary separates such claims from provider attempts and from settled or held usage (§8.2, §9.3); revocation and recovery across the process-kill harness with the causes labelled.
- Done: AC-15 (product path), AC-48 (b as amended), AC-68, AC-69, AC-70, AC-71; AC-64 and AC-67 still pass.
- Test: `timeout 600 python -m pytest tests/responsibility/test_study_review_native_check.py tests/responsibility/test_study_review_execution.py tests/responsibility/test_study_review_notices.py tests/responsibility/test_study_review_native_crash.py -q -p no:cacheprovider`

**T20 (batch H2). Restore, backup and complete verification**
- Files: `deeptutor_cli/study_review_cmd.py`; `deeptutor/services/responsibility/study_review_ledger.py`; `deeptutor/app/study_review.py` (`verify_outcome_links`); `deeptutor/api/routers/study_reviews.py` (verify route); `tests/cli/test_study_review_cmd.py`, `tests/responsibility/test_study_review_ledger.py`, `test_study_review_native_check.py`; `spec/backend/api-responsibilities.md`; contracts regenerated if the verify response changes.
- Do: the settled OD-5 copy disposition (Practice backup `delete`; shared backup or unprovable cut retires the cut; unrelated clean cuts kept; classify only); ownership from paired Practice inventory files including Practice-only owners; digest comparison and coldness of every retained paired file before the live set is replaced; re-establishing generation and disposition after an interrupted copy and inventory update (the `pending` intent marker and the re-run that removes it); the disposition confirmation (operator record version 2) and `disposition_unconfirmed`; complete, paginated verification with `retained`, `unreadable`, `next` and `complete`, and bounded operational scans labelled with their coverage (§5.3, §6.7, §9.1).
- Done: AC-72, AC-73, AC-74; AC-49 and AC-66 still pass.
- Test: `timeout 600 python -m pytest tests/cli/test_study_review_cmd.py tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_native_check.py -q -p no:cacheprovider`

**T21 (batch H3). Reminders, the D-6 open measure, AC-16 and AC-57, shadow to visible**
- Files: `deeptutor/services/responsibility/study_review_ledger.py`; `deeptutor/app/study_review.py`; `deeptutor/api/routers/study_reviews.py` (open action, summary window); `deeptutor/api/routers/continue_targets.py` only if the Continue link carries `entry`; `web/features/study-review/api.ts`, `model.ts`, `GuidedReviewPage.tsx`, `DueChecks.tsx`; `web/features/continue/ContinueCard.tsx`; tests in `tests/responsibility/test_study_review_notices.py`, `test_study_review_native_check.py`, `test_study_review_execution.py`, `tests/api/test_learning_offers.py`, `tests/api/test_practice.py`, `web/tests/guided-review.spec.tsx`, `web/tests/study-review-due-checks.spec.tsx`; contracts regenerated; `spec/backend/api-responsibilities.md`, `spec/web/features-responsibilities.md`.
- Do: the open action and its receipt (§6.2); the D-6 "due check opened after availability" measure with `since`/`until`, entry points, the non-counting open receipt, the incomplete counts, the server-computed verdict and window-total suppression with the share withheld while its numerator is suppressed (§6.2, §6.7, §9.3); the eligible learner–item observation report (§9.3); shadow as observation with the shadow-row record of a passed opportunity, no replay after a switch, stop distinct (§8.4, §9.4); the newest eligible revision owns the reminder regardless of scheduling order (§7); AC-16 and AC-57 end to end. No schema change.
- Done: AC-16, AC-57 (both as amended), AC-75, AC-76, AC-77, AC-78; AC-6, AC-7, AC-27, AC-28, AC-61 still pass.
- Test: `timeout 600 python -m pytest tests/responsibility/test_study_review_notices.py tests/responsibility/test_study_review_native_check.py tests/responsibility/test_study_review_execution.py tests/api/test_learning_offers.py tests/api/test_practice.py -q -p no:cacheprovider`; `cd web && npx vitest run tests/guided-review.spec.tsx tests/study-review-due-checks.spec.tsx && npm run contracts:check && npm run typecheck`

**T22 (batch H4). Practice caption, Markdown question, German and Coworker copy, 320 px audits, contracts**
- Files: `web/components/learning/practice/PracticeSession.tsx` (caption); `web/features/study-review/GuidedReviewPage.tsx` (question rendering and heading); the six `web/locales/*/app.json`; `web/tests/e2e/native-check.audit.ts`; `web/tests/practice-workflow.spec.tsx`, `guided-review.spec.tsx`, `companion-conversation.spec.tsx`, `german-locale-quality.test.ts`; `spec/web/features-responsibilities.md`, `spec/backend/api-practice.md` if the caption contract changes.
- Do: the caption from the persisted `origin.delay_s` with localized units and the legacy fallback (AC-45); the guided question through the safe Practice Markdown and math renderer with a semantic heading and focus (§2.5, §6.1.2); German notices in the informal register; "scheduled chat job" in `companion.scheduleLocation`; 320 px browser coverage of the question and comparison paths with long prompts and math, and the Ready-filter path audited or its exclusion recorded (§2.5).
- Done: AC-45 (as amended), AC-79, AC-80, AC-81; AC-13, AC-46, AC-62 still pass; `npm run i18n:check`, `npm run lint`, `npm run contracts:check`, `npm run typecheck`.
- Test: `cd web && npx vitest run tests/practice-workflow.spec.tsx tests/guided-review.spec.tsx tests/companion-conversation.spec.tsx && npm run test:node && npm run i18n:check`; `cd /home/user/UCI && PW_CHROMIUM_PATH=/opt/pw-browsers/chromium python scripts/verify_responsibility_slice.py --phase native-check-browser`

**T23 (batch H6). Full T17 on one exact candidate**
- Do: T17 in full on one exact product revision after T19 to T22: every file of §10.3 in isolated homes (the full Linux acceptance matrix, the process-kill, recovered-receipt, Practice, Continue, cron, auth, backup and logging suites), the combined logging run so global test order is exercised, the AC-47 regression set, `check_architecture.py`, `lint-imports`, `export_frontend_contracts.py --check`, the web checks (`check:fast`, contracts, i18n), both packaged X2 audits and the affected legacy cross-device flow (`study-review-browser`), the T6–T8 interleavings and process-kill coverage repeated, the §11.2 rehearsal with `fence-restore` and complete `verify` on a representative cut (AC-74), the X6 baseline comparison of §3.2 with inherited failures and regressions separated, and E8 evidence. Update the verification record (including its §9.4 measurement definition and §9.5 open items, which these hardening decisions close) and name the tested product revision; if product code changes afterwards, requalify.
- Done: X1, X2, X4, X5, X7, X8 on that revision; X6 only when its baseline rule is met; every AC of §10.3 including AC-68 to AC-81; the evidence gaps listed exactly. X3 and X9 stay operator gates.

---

## 14. Questions for the architect

Questions marked **blocking** had to be answered before T3 starts. The architect answered Q1–Q3 during the review resolution (2026-11-25), and ARCHITECTURE.md now carries the same answers (§5.3, §7.5, SD-1, §13.4, §15.2). The others record a conservative choice already made in this plan; the plan stands unless the architect says otherwise. The owner still approves the whole plan under OD-20.

| # | Question | Choice made here | Blocking? |
| --- | --- | --- | --- |
| Q1 | §13.4 and §7.5 implied the pinned `entry_version` is passed to `PracticeStore.review`. Practice increments `version` on every review (F1), so that would refuse every check preceded by native practice (AC-5). Is staleness decided by the content digest, with the version read just before the write? | Yes. `entry_version` is stored for audit only. **Answered by the architect: yes**; ARCHITECTURE.md §5.3, §7.5, SD-1 and §13.4 amended. | Answered |
| Q2 | §15.2 said v2 → v3 happens "when `native_check` is first enabled", but lease renewal and restart closure (not flagged) need v3 columns. | Upgrade on first open by S1 code, with the pre-upgrade copy; behaviour flags remain the rollback levers. **Answered by the architect: yes, subject to OD-21** (S3-D2 and closed domains) and with restore fencing for code rollback (§5.3). ARCHITECTURE.md §15.2 amended. | Answered; owner decision OD-21 |
| Q3 | §17.3 resolved the binding "at scheduling", but the question split is fixed when practice starts (F4). And does `native_check=false` stop native writes for checks already bound? | Binding fixed at guidance creation. Flag-off affects new guidance only; `enabled:false` is the write stop. **Answered by the architect: yes**; ARCHITECTURE.md §15.2 amended. | Answered |
| Q4 | `signal_revision` cannot be copied from the pin (F2). Add it to new pins, or drop the column? | Column kept, `NULL` in S1; joins use `offer_id`, `offer_version`. | No |
| Q5 | "Not now" was described as "defer to the next window" (ARCHITECTURE.md now matches the choice here), but the notice state machine has no `available → deferred` transition and the cap is one a day. | "Not now" acknowledges; no re-release; Continue still lists the check first. | No |
| Q6 | SD-1 acknowledged the notice in tx2 (ARCHITECTURE.md now matches the choice here). A check submitted before release has no valid `acknowledged` state under the CHECK. | Notice handled in tx1: `available` → `acknowledged`, otherwise `suppressed/stale`. | No |
| Q7 | Which refusal applies to a deleted entry (`LookupError`) after tx1, and to a link still pending at review expiry? | `native_conflict` and `native_source_unavailable` respectively; no new enum values. | No |
| Q8 | Should a pending link reconcile after the pilot's `ends_at`? | Yes, while `enabled` and the member is listed; the answer was accepted in-window. | No |
| Q9 | At restart, a `stopping` revision's in-process call has died with the process. Is that stop confirmed? | **Revised in review**: yes, with basis `fenced_no_effect`, for this model-only work kind. The provider may still have run the call, but every write of the attempt is fenced, so the only possible effect is spend, which stays held. A local timeout is treated the same way (ARCHITECTURE.md §7.6; needs OD-2). | No |
| Q10 | The plan adds a `due_notices: shadow \| visible` pilot key and a shadow table so that OD-6 has its own lever and §12.2 shadow counts have a durable, idempotent home. Acceptable? | Added. | No |
| Q11 | §14 "learner moves workspace" showed "1 due check in Workspace A" in another workspace (ARCHITECTURE.md §14 now drops it, and the daily cap is per workspace). Pilot membership is per workspace, so the other workspace's request may not have an actor. | Deferred; notices list the current workspace only. | No |
| Q12 | §5.6 and §17.4 say the adapter branch ships behind the flag. The adapter has no work-kind argument today. | Optional `work_kind` keyword; no product caller passes it in S1, so the flag cannot open anything. | No |
| Q13 | §17.3 asks for the §12.1 measures through an operator route, but offer-side measures live in per-workspace offer stores, and the S1-B comparison arm needs offer events. | The S1 route covers ledger-held measures. Offer and comparison-arm extraction is an operator analysis outside S1 code. | No |
| Q14 | Unmounting `cron` for Coworker sends relies on a client-supplied `origin_surface` (F9). | Accepted, because the hint can only remove a tool; main Chat for adults is unchanged. | No |
| Q15 | There is no Practice history view (F3). | A "Last review" caption from `state.last_review`. | No |
| Q16 | A one-question private review checks the question already practised with its reference visible. Hide it, label it, or keep today's behaviour? | Keep it visible (`held_back = 0`); the self-assessment is still stored. | No |
| Q17 | Added columns and tables beyond §13.4: `submitted_at`, `self_report`, `native_due_at`, notice `created_at`, the shadow, incarnation and erasure-candidate tables, and the widened notice CHECK that keeps `available_day` on suppression of a released notice so the cap holds. Added in review and mirrored in the §13.4 sketch: `origin_json`, `reference_access`, `access_checked_at`, `late`, the `superseded_by_revision` reason, `fenced_no_effect`, and the per-workspace daily index. | Added. | No |
| Q18 | For objective items, the reference is shown from `submitted` (answer committed, write pending), not only after `checked`. | Shown at `submitted`. | No |
| Q19 | OD-5 erasure "on account erasure": the deletion route (`api/routers/auth.py:1887-1903`) has no hook to other stores. | A 60 s erasure sweep keyed on the missing native record, with no change to `auth.py`, erasing only after two absences at least 24 h apart and suspending when too many owners vanish at once (§8.6). An explicit deletion tombstone written by `auth.py` would be stronger; it is left for the slice that next touches account deletion. | No |
| Q20 | How is the owner's "shadow is observation" rule (hardening brief) made restart-safe without a schema change? | The release step under `shadow` records an arriving opportunity of an opted-in check on that check's existing shadow-row table (`would_release` or `would_cap`, inserted if absent), and a settled row blocks a later release (§8.4, §9.4). The phase at an opportunity is the phase the release step observes (as the revocation point). Architect's choice, H0. | No |
| Q21 | Where does the D-6 open live, given the acknowledgement reason is not stored (FINAL F7)? | A new idempotent open action writes one `check_open:<entry>` receipt per revision after release (§6.2), so no schema change is needed and receipts outlive review expiry; the denominator still needs the notices, so the operator reads the measure before the window's reviews expire. A revision retired in the window, or a submission with no open receipt of either kind, marks it incomplete, a reported state that is not a trip (H0 review M1). A non-counting open writes `check_open_uncounted:<entry>`, so its answer replays and a pre-release open is not missing evidence (H0 review m3). Architect's choice, H0. | No |
| Q22 | How does an already-created local claim close "as blocked with its honest reason" after a source withdrawal (AC-48 (b))? | The attempt closes `fenced` (an existing `close_basis`), never `finished`; the revision ends `blocked/access_changed` (the existing reason). Architect's choice, H0. | No |
| Q23 | What exact caption does AC-45 use for the elapsed time? | "{elapsed} after scheduling", from `origin.delay_s`, rounded down (hours below 48 h, days from 48 h), localized; no elapsed part for a legacy record. Architect's choice, H0, under the owner's rule. | No |
| Q24 | How does the operator "confirm the disposition before restore" (OD-5, hardening brief)? | In the operator record passed to `fence-restore`: the cut (`cut_at` and the study-review backup's SHA-256), the operator and the date; refused `disposition_unconfirmed` otherwise (§5.3). The field is `disposition_confirmed` in a version-2 operator record (H0 review m1). Architect's choice, H0. | No |
| Q25 | How is an interrupted copy and inventory update re-established before a repaired inventory is accepted (hardening brief)? | An intent marker `pending` (action, prior SHA-256, named accounts, date) written to the entry before the copy changes and removed by the run's final rewrite; only a re-run of the interrupted command re-establishes the entry, and no digest is repaired by hand (§5.3 step 5, AC-73 (c)). Architect's choice, H0 review M3. | No |
| Q26 | How does the D-6 rule survive small-cell suppression? | The summary returns a verdict computed server-side from raw rows (`clear`, `tripped`, `incomplete`, `insufficient`); the share is withheld while its numerator is suppressed (§9.3, AC-76 (g)). `incomplete` blocks a clear verdict and G3 but trips nothing by itself. Architect's choice, H0 review M1 and M2. | No |
| Q27 | What happens to a shadow opportunity that passes during an operator stop, or while the process is down and the phase is flipped? | No release step evaluates it, so it belongs to the phase observed at the first in-window poll afterwards; this is an accepted limit with a runbook dependency (change `due_notices` only while running with `enabled: true`, separately from `enabled`) (§8.4, AC-77 (h), (i)). Architect's choice, H0 review m2. | No |
