# S1 "Verified later check": first-slice specification

| Field | Value |
| --- | --- |
| Status | **Reviewed draft — awaiting owner approval.** Nothing here authorizes implementation. Approval of this plan is OD-20 in [ARCHITECTURE.md §16](./ARCHITECTURE.md). |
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

S1 turns the delayed check of a guided review into a **native, graded, labelled Practice re-attempt** when the review came from a Practice-sourced Study Suggestion. Practice grades and schedules it; an outcome link joins the Practice event to the review and the offer. The learner can opt in to an **in-app due notice** that respects a quiet window and a daily cap of one and never moves a due date. Other reviews keep the private check, with the held-back question hidden from the result page and download until the check, plus an optional self-assessment. S1 also repairs three executor defects: the lease is never renewed (R5 G4), a restarted owner waits out old leases, and the ledger runs in DELETE journal mode (R6 M1). It unmounts `cron` for Coworker sends and learning-policy accounts and repairs cron's cancel-during-run re-arm (OD-7). It adds the student entitlement seam, switched off.

S1 adds no student access, no external delivery, no new parent state, no model call and no Mastery write.

### 1.2 Status

Reviewed draft — awaiting owner approval. Entry gate G1 (§3.1) lists the owner decisions that must be recorded before any code is written. The questions in §14 marked **blocking** must be answered first.

### 1.3 Scope

| In scope | Notes |
| --- | --- |
| Adult members of both operator pilots (`learning-offers-pilot.json` and `study-review-pilot.json`) on the T1a profile | Native auth, one worker, no reload, qualified SQLite and storage (ARCHITECTURE.md §12.5) |
| Practice-sourced reviews: practice binding | Objective items are graded by Practice. Prose items are self-rated, as in native Practice. |
| Chat- and Mastery-sourced reviews, and every review when `native_check` is off: private binding | Held-back question hidden until the check; optional self-assessment |
| Due notices with opt-in, window, daily cap, suppression reasons, shadow counts | In-app only: Inbox "Due checks" and Continue |
| Study-review ledger schema v3, WAL with `synchronous=FULL`, lease renewal, restart closure | OD-1, OD-2 |
| Practice provenance: `origin` in `outcome_json`, last-review label | OD-3 |
| Outcome-link retention of 180 days, erasure on account deletion | OD-5 |
| Cron: unmounted for Coworker sends and learning-policy accounts; re-arm repair; Coworker notice relabelled | OD-7 |
| `deeptutor/multi_user/entitlements.py`, the adapter seam, setting `learner_entitlements_enabled` (default `false`) | Negative tests only (§12) |
| Operator-only aggregate summary and outcome-link verification | Admin routes, identifiers and counts only |

### 1.4 Non-goals

Students and learning-policy accounts; teacher and guardian surfaces; Mastery-bound checks or any `record_assessment` call; standing requests and a product clock (OD-8); external delivery; the S2 fold; payer ceilings; Chat admission, model selection or adult tool changes beyond the `cron` unmount; offer evaluation changes; cross-workspace notice hints (Q11); multi-worker, PocketBase or macOS.

### 1.5 Code facts that refine the architecture summary

Found while reading the code S1 changes. Each refines an implementation detail, not the architecture; choices are listed in §14.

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
| 5 | Mon 19:20 | After the last comparison, the schedule step reads: "Your check is the original Practice question, with no hints, from Tue 07:20." Below it: "[ ] Remind me in AVEN (08:00–21:00, Europe/London) · Change hours". The learner ticks the box and selects **Schedule check**. | Guidance `scheduled`, `due_at = Mon 19:20 + 12 h`, `remind=1`, `window_json`. Notice row `deferred/quiet`, because 07:20 is before 08:00. | Study-review owner |
| 6 | Tue 08:00 (≤ one 2 s poll later) | Inbox shows **Due checks (1)**: "Check from guided review · scheduled Mon 19:20 · due since 07:20". Continue lists it first on every device, with no title, source or reference. | Notice `available`, `available_at`, `available_day='2026-11-24'`-style local date | Study-review owner (loop) |
| 7 | Tue 08:14, phone | The learner opens the check. The client acknowledges the notice. The page shows only the Practice question and its options: no hint, reveal, source link or reference. An optional one-tap "How sure are you?" (1–4). **Submit check**. | Notice `acknowledged` | Study-review owner |
| 8 | Tue 08:14 | Server runs §2.4. The page shows "Saving to Practice…", then the comparison: the learner's answer, the reference, and "Recorded in Practice: Good. Next due Fri 28 Nov." | tx1: receipt, guidance `submitted`, outcome link `pending`. Practice: one `practice_review_events` row with `origin`. tx2: outcome `recorded`, guidance `checked`. | Study-review owner, then Practice owner, then study-review owner |
| 9 | Later | The Practice question view shows "Last review: Check after guided review · no hints available · 12 h after review". | None (read) | Practice owner |

### 2.3 Variants

| Variant | Behaviour |
| --- | --- |
| **V1 Native practice before the check** | The learner reviews the same entry in Practice on Tue 07:50. On the next native sweep (at most 60 s) the notice becomes `suppressed/superseded_by_native`. The check stays available in Continue, labelled "You practised this in Practice on Tue 07:50. You can still take the check." On submission the outcome link records `preceded_by_native = 1`. |
| **V2 Prose item** | Practice cannot grade the item (`answers.py:9-19` returns `None`). **Submit check** moves to `submitted` and shows the reference with "How did you do?" (`again`, `hard`, `good`, `easy`, labelled as in Practice). The rating creates the outcome link and the Practice event with `self_report=true`. |
| **V3 Incorrect objective answer** | Rating is forced to `again` (the Practice rule at `storage.py:381-382`). The comparison reads "Recorded in Practice: Again. Next due in 10 minutes." |
| **V4 Private binding** (chat- or Mastery-sourced, or `native_check=false`) | While a check can still happen, the result page and the download omit the held-back question and show "One question is held back for your later check." After the check, the page shows the reference and offers "How did it go?": Got it, Partly, Not yet. The choice is saved once. Nothing is written to Practice. |
| **V5 Reminder off** | No notice row. The check is still listed first in Continue when due. A shadow row records when a notice would have been released. |
| **V6 `due_notices: "shadow"`** | The remind control is not shown. Every scheduled check gets a shadow row only. |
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
  API->>L: tx1 submit_check: receipt, guidance submitted, outcome pending, notice ack or suppress
  L-->>API: committed (native_request_id)
  API->>Port: record(op)
  Port->>Port: re-resolve pin digest, read current Practice version
  Port->>P: review(entry_id, native_request_id, version, rating, answer, origin)  BEGIN IMMEDIATE
  alt recorded
    P-->>Port: outcome (rating, correct, due_at)
    API->>L: tx2 record_outcome: recorded, scrub pending_answer, guidance checked
  else version race (another tab reviewed natively)
    Port->>Port: re-read version and retry, at most 2 times
  else content changed, entry deleted or payload mismatch
    API->>L: tx2 refuse_outcome(native_conflict), guidance checked
  else transient (SQLite busy, I/O)
    Note over API,L: outcome stays pending; loop reconciles every 2 s poll
  end
  API-->>UI: projection (reference, outcome state)
```

### 2.5 Narrow screens, keyboard and announcements

| Concern | Behaviour |
| --- | --- |
| 320–767 px | One column. The check view, the schedule step and the Due checks list fit at 320 px with no horizontal scroll. Option rows and every button are at least 44 × 44 px (the existing `min-h-11` pattern in `GuidedReviewPage.tsx`). The "Change hours" control opens inline, not as a side panel. Long questions wrap (`[overflow-wrap:anywhere]`, as today). |
| Keyboard | Every action is a button, link, radio or checkbox in tab order. In the check textarea, Ctrl or Cmd+Enter submits and Enter inserts a newline. Option groups are a `fieldset` with a `legend` (the Practice pattern at `PracticeSession.tsx:276-277`). After any submit, focus moves to the next heading: the comparison heading after a check, the rating group after a prose check, the outcome line after a rating. Escape closes the "Change hours" disclosure and returns focus to its toggle. No hover-only control. |
| Live region | One `aria-live="polite"` region on the guided page announces: "Check scheduled for {date}", "Reminder on" or "Reminders stopped", "Saving to Practice", "Recorded in Practice: {rating}, next due {date}", "Not recorded in Practice", "Check saved" (after recovery). The Inbox Due checks section announces only results of the learner's own actions ("Reminder dismissed", "Reminders stopped"), never background poll changes. No `assertive` announcements in S1. |
| Cue hiding | In `due`, the server returns no title, source title, label, href, hint or reference (existing rule at `study_reviews.py:600-609`). The client keeps its defensive scrub (`web/features/study-review/api.ts:118-130`) and extends it to `check.options` only being present for the practice binding. |
| Stale actions | A 409 refetches. The stale control is replaced by the current state, for example "This check was submitted on another device at 08:14", with the recorded result. |

---

## 3. Entry and exit criteria

### 3.1 Entry criteria (gate G1)

| # | Precondition | Evidence that it holds |
| --- | --- | --- |
| E1–E5 | Owner decisions recorded, as ARCHITECTURE.md §16 recommends them: OD-1 (closed domain, WAL and FULL, fold in S2), OD-2 (owner-hosted model-only tier), OD-3 (Practice-only native check with origin, aid, exposure), OD-5 (180-day outcome links, erased with the account), OD-6 (per-check opt-in in-app notice, 08:00–21:00 default, one a day) | One owner decision record each in the programme ledger |
| E6 | OD-7 recorded: `cron` unmounted for Coworker sends and learning-policy accounts; re-arm repaired; notice relabelled. Inventory of existing Coworker-created cron jobs taken before the switch. | Owner decision plus an inventory file kept by the operator (job ids and owner keys only) |
| E7 | OD-20: this plan approved; §14 blocking questions answered | Owner approval record |
| E8 | Baseline suites green on the build host: the R5 set (847 pytest, 622 vitest) plus F12 | Command output attached to the results record |
| E9 | A qualified Linux T1a host and a cold-backup procedure exist for `study-reviews-v1.sqlite3` and each member's `chat_history.db` (ARCHITECTURE.md §12.7) | Operator runbook entry |

### 3.2 Exit criteria (gate G2)

| # | Observable evidence |
| --- | --- |
| X1 | Every acceptance case in §10.3 passes at L2 on Linux, with the command output attached. |
| X2 | The packaged audit `offer-review.audit.ts` still passes with `native_check=false`, and the new `native-check.audit.ts` passes with `native_check=true` (Playwright, Linux). |
| X3 | One live provider run on a qualified Linux host with a real adult pilot member reaches `ready`, then a native check is recorded in Practice with origin (closes claims-audit 6.2; `tests/responsibility/test_study_review_live.py` pattern). This is the only L3 claim S1 makes. |
| X4 | Rollback rehearsed on a copy: flag off; then code rollback with restore of the pre-upgrade copy; then `verify_outcome_links` on a restored cut (§11). |
| X5 | Contracts updated in the same change: `spec/backend/api-responsibilities.md` (private study review section), `spec/backend/api-practice.md`, `spec/backend/api-learning-offers.md` (note on notices), `spec/web/features-responsibilities.md`, `spec/backend/multi-user.md` (entitlement seam). |
| X6 | `python scripts/check_architecture.py` prints `Architecture boundaries: OK`; `lint-imports` passes; `cd web && npm run check:fast` passes. |
| X7 | The existing turn recovery regression set passes: `tests/app/test_waiting_turn_recovery.py`, `tests/app/test_blocked_session_reclaims_itself.py`, `tests/runtime/coordination/test_journal_recovery.py` (ARCHITECTURE.md §17.6). |
| X8 | Journal-mode probe on the upgraded pilot file reports `wal`. |

---

## 4. Owned components

### 4.1 Backend

| File | New or changed | Responsibility in S1 |
| --- | --- | --- |
| `deeptutor/services/responsibility/study_review_ledger.py` | Changed | Schema v3 and migration (§5); WAL at open; pre-upgrade copy; `renew`; `start_incarnation`; incarnation and `close_basis` on attempts; guided command receipts; `schedule` with remind, window, notice and shadow; `submit_check`, `rate`, `self_assess`, `set_remind`; `record_outcome`, `refuse_outcome`, `pending_outcomes`; notice methods; `held_back`; `retire_expired` extension; `erase_account`; operator aggregates. The only module in the package allowed `sqlite3` besides `ledger.py` (`scripts/check_architecture.py:258-267`). |
| `deeptutor/services/responsibility/study_review_guidance.py` | Changed | `binding`; `submitted` phase; actions `rate`, `self_assess`, `remind`; question split per binding; projection fields; held-back rule |
| `deeptutor/services/responsibility/study_review_checks.py` | New, pure | `native_request_id`, `notice_id`, `Window` validation, `notice_initial_state`, `notice_release`, `objective_rating`, `origin_record`. Standard library only. No `sqlite3`, no learning or Practice imports. |
| `deeptutor/app/study_review_checks.py` | New | `PracticeCheckPort`: bindability, read-only check item, native supersession read, the Practice write with origin, error mapping. Reaches Practice only through `PracticeStore`; reaches the ledger only through objects passed in. |
| `deeptutor/app/study_review.py` | Changed | Pilot keys `native_check`, `due_notices`; incarnation at loop start; heartbeat renewal in `_work`; loop steps (notice release, outcome reconciliation, native sweep, erasure sweep); availability reason; `verify_outcome_links`; operator summary |
| `deeptutor/services/practice/storage.py` | Changed | `review(..., origin=None)` stored in `outcome_json` and compared on replay; read-only `read_check_item`, `read_native_reviews_since`, `read_event`; `state()` adds `last_review` |
| `deeptutor/api/routers/study_reviews.py` | Changed | Extended guided command and view; notice routes; held-back rule in detail and download; availability reason; operator routes (admin) |
| `deeptutor/api/routers/continue_targets.py` | Changed | `submitted` guided state; notice and outcome fields; superseded label data |
| `deeptutor/multi_user/entitlements.py` | New | Values, `EntitlementStore` (SQLite), `EntitlementReader`. Read only when `learner_entitlements_enabled` is true **and** a caller passes a work kind (none does in S1). |
| `deeptutor/app/container.py` | Changed | `NativeResponsibilityAccess(entitlements=…, entitlements_enabled=…)`; optional `work_kind` keyword on `current` and `current_account`; learner branch consults the reader only with the flag on and a work kind present |
| `deeptutor/services/session/turns/request_preparer.py` | Changed | Pop and validate `config.origin_surface`; carry it as `payload["_origin_surface"]` |
| `deeptutor/services/session/turns/executor.py` | Changed | Put `origin_surface` into `UnifiedContext.metadata` at construction (`:968-985`) |
| `deeptutor/agents/loop/pipeline.py` | Changed | `_compose_enabled_tools` (`:752-813`) suppresses `cron` when a learning policy applies or `origin_surface == "coworker"` |
| `deeptutor/services/cron/service.py`, `deeptutor/services/cron/repository.py` | Changed | `_run_job` writes post-run state only if the job row still exists (`update_if_present`) |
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
| `agents.loop.pipeline` → `multi_user.learning_access` | Domain → domain | Allowed |
| `web/features/study-review/*` → `web/components/learning/practice/PracticeAnswerField` | `feature-domain-does-not-render` applies only to `features/*/(model|store|transport)/` (`web/.dependency-cruiser.cjs:22-29`) | Allowed for `GuidedReviewPage.tsx`; `model.ts` and `api.ts` must not import it |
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
  pending_answer TEXT,
  self_report INTEGER NOT NULL CHECK(self_report IN (0,1)),
  confidence INTEGER CHECK(confidence BETWEEN 1 AND 4),
  rating TEXT NOT NULL CHECK(rating IN ('again','hard','good','easy')),
  correct INTEGER CHECK(correct IN (0,1)),
  native_due_at REAL,
  aid TEXT NOT NULL DEFAULT 'none' CHECK(aid = 'none'),
  exposure TEXT NOT NULL DEFAULT 'reviewed_reference' CHECK(exposure = 'reviewed_reference'),
  delay_seconds REAL NOT NULL CHECK(delay_seconds >= 43200),
  preceded_by_native INTEGER NOT NULL DEFAULT 0 CHECK(preceded_by_native IN (0,1)),
  offer_id TEXT, offer_version INTEGER, signal_revision TEXT,  -- signal_revision NULL in S1 (F2)
  created_at REAL NOT NULL, recorded_at REAL, retain_until REAL NOT NULL,
  PRIMARY KEY(id, revision),
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((state = 'pending') = (pending_answer IS NOT NULL)),
  CHECK((state = 'refused') = (refusal IS NOT NULL)),
  CHECK((state = 'recorded') = (recorded_at IS NOT NULL)),
  CHECK(state != 'recorded' OR self_report = 1 OR correct IS NOT NULL),
  CHECK(self_report = 0 OR correct IS NULL),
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
  reason TEXT CHECK(reason IN ('quiet','cap','stale','superseded_by_native','access_lost','opt_in_off','expired')),
  created_at REAL NOT NULL,
  available_at REAL, available_day TEXT, acknowledged_at REAL,
  UNIQUE(id, revision, kind),
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((state IN ('available','acknowledged')) = (available_at IS NOT NULL AND available_day IS NOT NULL)
        OR (state = 'suppressed' AND available_at IS NOT NULL AND available_day IS NOT NULL)),
  CHECK((state = 'acknowledged') = (acknowledged_at IS NOT NULL)),
  CHECK((state IN ('deferred','suppressed')) = (reason IS NOT NULL))
) STRICT;
CREATE UNIQUE INDEX study_review_notice_daily ON study_review_notices(owner_id, available_day)
  WHERE available_day IS NOT NULL;
CREATE INDEX study_review_open_notices ON study_review_notices(due_at)
  WHERE state IN ('pending','deferred','available');
CREATE INDEX study_review_notice_scope ON study_review_notices(owner_id, workspace_id, state);

-- 4. Shadow notices (measurement only, §9.4)
CREATE TABLE study_review_shadow_notices (
  id TEXT NOT NULL, revision INTEGER NOT NULL,
  owner_id TEXT NOT NULL, due_at REAL NOT NULL, window_json TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('waiting','would_release','would_cap','closed')),
  would_release_at REAL, would_release_day TEXT,
  PRIMARY KEY(id, revision),
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((state IN ('would_release','would_cap')) = (would_release_at IS NOT NULL))
) STRICT;

-- 5. Owner incarnations and attempt closure
CREATE TABLE study_review_incarnations (
  incarnation INTEGER PRIMARY KEY CHECK(incarnation >= 1),
  started_at REAL NOT NULL
) STRICT;
ALTER TABLE study_review_attempts ADD COLUMN owner_incarnation INTEGER;
ALTER TABLE study_review_attempts ADD COLUMN close_basis TEXT
  CHECK(close_basis IN ('finished','lease_expired','owner_restart','fenced','stopped'));

PRAGMA user_version = 3;
```

Notes on the DDL [decision]:

- Additions to the ARCHITECTURE.md §13.4 sketch are listed in Q17; each serves a behaviour the sketch already requires.
- The notice CHECK on `available_*` is widened so that an `available` notice that later becomes `suppressed` (check done elsewhere, access lost) keeps its `available_day`. Without this, suppressing it would free the day and allow a second notice that day, breaking the cap of one.
- `close_basis` cannot carry a table CHECK tying it to `ended_at` through `ALTER TABLE`. The ledger enforces it in code. Attempts ended under v2 keep `close_basis = NULL` and are reported as `legacy`.
- `deferred` is set only at creation, when `due_at` falls outside the window. A `pending` notice stays `pending` until it can be released; the release rule decides (§6.1.4). This uses only the transitions of ARCHITECTURE.md §7.3.

### 5.2 Forward migration

Run by `StudyReviewLedger.__init__` on first open by S1 code, independent of `native_check` (Q2).

1. Open a plain connection (no transaction). Read `application_id` and `user_version`. If they are `(0x41565256, 3)`, set WAL (step 7) and return.
2. Accept only `(app, 1)` with the exact v1 `_SCHEMA` set (existing rule at `:256-258`), `(app, 2)` with the exact v1 set plus the v2 `_GUIDANCE_SCHEMA`, or an empty file `(0, 0)`. Anything else raises `StudyReviewConflict("Incompatible study review store")`. The owner then reports `unavailable`, and nothing is written.
3. If the file is v1 or v2 and contains at least one row in `study_review_items`, write the pre-upgrade copy with `sqlite3.Connection.backup()` to `<file>.pre-v3-<UTC yyyymmddTHHMMSSZ>`, opened with `O_CREAT|O_EXCL`, mode `0600`, in the same qualified directory. Refuse to continue if the copy fails, if the path exists, or if it is a symlink or a Windows reparse point (same test as `owner.py:311-317`). Log `study_review.upgrade` (§9.1).
4. Open the migration connection with `PRAGMA foreign_keys=OFF` (it cannot change inside a transaction), then `BEGIN IMMEDIATE`.
5. For v2, run §5.1 blocks 1–5. For v1, create the v3 guidance table directly under its final name, then blocks 2–5. For an empty file, run `_SCHEMA`, set `application_id`, then the v3 guidance table and blocks 2–5.
6. Run `PRAGMA foreign_key_check`. Any row aborts with a rollback. Set `user_version = 3`. `COMMIT`.
7. Outside any transaction, run `PRAGMA journal_mode=WAL` and require the result `wal`. Otherwise raise `StudyReviewConflict("study_review_journal_mode")`. `synchronous=FULL` stays per connection (`:276`).

The migration is idempotent: a crash before `COMMIT` leaves v2 intact and a stray copy, which the operator deletes. A crash after `COMMIT` leaves v3, and the next open returns at step 1.

### 5.3 Backward migration

| Situation | Procedure | Loss |
| --- | --- | --- |
| Behaviour rollback | Set `native_check: false`, or `due_notices: "shadow"`, in the pilot file (§11). No schema change. | None |
| Code rollback below S1 | Stop the process. Remove `native_check` and `due_notices` from the pilot file (F5). Take a cold copy of the v3 file for audit. Replace the live file with the newest `.pre-v3-*` copy and delete its `-wal` and `-shm`. Start the old code. | Reviews admitted after the upgrade, guidance progress, notices and outcome links since the upgrade. Practice events written by S1 stay in Practice, labelled by `origin`. |
| Partial: keep v3, disable all writes | Set `enabled: false`. Reads stay available until `ends_at`; pending native operations stay pending (§8). | None |

S1 ships no v3 → v2 down-migration script. A down-migration would have to drop outcome links, which OD-5 asks to keep.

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
    "aid": "none",
    "exposure": "reviewed_reference",
    "delay_s": 43512.4,
    "preceded_by_native": false
  }
}
```

`PracticeStore.state(entry_id)` gains:

```json
"last_review": {"reviewed_at": 1764062040.0, "rating": "good", "self_report": false,
                "origin": {"kind": "guided_check", "aid": "none", "delay_s": 43512.4}} | null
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
  age_band TEXT NOT NULL CHECK(age_band IN ('6-8','9-12','13-15','16-17')),
  model_profile_id TEXT NOT NULL,
  issued_at REAL NOT NULL, expires_at REAL NOT NULL, revoked_at REAL,
  CHECK(expires_at > issued_at), CHECK(revoked_at IS NULL OR revoked_at >= issued_at),
  CHECK(granted_by != account_id)
) STRICT;
CREATE INDEX learner_entitlement_live ON learner_entitlements(account_id, workspace_id, work_kind)
  WHERE revoked_at IS NULL;
CREATE TABLE entitlement_events (
  entitlement_id TEXT NOT NULL REFERENCES learner_entitlements(entitlement_id),
  version INTEGER NOT NULL, action TEXT NOT NULL CHECK(action IN ('issue','revoke','expire')),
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
| Outcome link, still `pending` at review expiry | Review expiry | Moved to `refused/native_source_unavailable` with `pending_answer` scrubbed, then kept to `retain_until` |
| Any row of a deleted account | Up to 60 s after the account record disappears | Erasure sweep (§8.6) |
| Pre-upgrade copy | Deleted by the operator no later than 30 days after the upgrade, when every review it holds has expired | Runbook step; logged |
| Practice events written by S1 | Practice's own retention (none today) | Learner's own record; never deleted by AVEN |

---

## 6. API changes

All study-review routes keep the existing guard: `_actor` builds the native actor proof, enters `service.actor` (pilot member, write window for writes, `access.current`, not archived), runs the handler, and re-validates after it (`api/routers/study_reviews.py:162-185`). They keep `Cache-Control: private, no-store`.

### 6.1 Guided review

#### 6.1.1 Command

`POST /api/study-reviews/{review_id}/guided`

```python
class GuidedWindow(_Request):
    tz: Annotated[str, StringConstraints(min_length=1, max_length=64)]   # must load as ZoneInfo
    start: Annotated[int, Field(ge=0, le=1439, strict=True)]              # local minute of day
    end: Annotated[int, Field(ge=1, le=1440, strict=True)]                # start < end, end - start >= 60

class StudyReviewGuidedCommand(_Request):
    command_id: UUID | None = None          # required for check, rate, self_assess, remind
    revision: int
    version: int
    action: Literal["help","reveal","answer","advance","check","rate","self_assess","remind"]
    answer: str | None = None               # answer, check; <= 3000 chars, non-blank, no NUL
    confidence: Annotated[int, Field(ge=1, le=4)] | None = None          # check, practice binding
    rating: Literal["again","hard","good","easy"] | None = None          # rate
    self_assessment: Literal["got_it","partly","not_yet"] | None = None  # self_assess
    remind: bool | None = None              # advance (when it schedules), remind
    window: GuidedWindow | None = None      # advance; remind with remind=true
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
| `remind` with `remind = true` | both | `scheduled` or `due`, `remind = 0`, no notice row, `due_notices = "visible"` | `remind = 1`, `window_json`, create the notice |
| `remind` with `remind = false` | both | `scheduled` or `due`, `remind = 1` | `remind = 0`; notice → `suppressed/opt_in_off` if not terminal |

Every accepted action increments `version`, sets `last_command`, and, when `command_id` is present, inserts a receipt `(owner, workspace, command_id, fingerprint, id, revision, 'guided:<action>', now)`. The fingerprint is `sha256` over `["guided", action, review_id, revision, version, answer, confidence, rating, self_assessment, remind, window]`. tx2 increments `version` again and sets `last_command = "native:<state>"`, so a stale tab gets a 409.

**Binding at creation.** When a command arrives with `version = 0` and no row exists, the router computes the binding and passes it to the ledger. The ledger uses it only when it inserts the row. The binding is `practice` when all of these hold: the profile has `native_check = true`; `pin.kind == "practice"`; and `PracticeCheckPort.bindable(workspace, pin)` reads the entry, finds it not withdrawn and in the same workspace, and finds the content digest equal to `pin.digest`. Otherwise it is `private`. `GET` before the row exists projects with the same prospective binding, so `total` is right.

**Question split** (`GuidedQuestions.for_binding`): private keeps today's rule (`questions[:1]` for one question, else `questions[:-1][:3]`, check = last). Practice uses `questions[:3]` as practice, and the check is the native entry.

#### 6.1.2 View

`StudyReviewGuidedView` keeps every existing field and adds:

```python
binding: Literal["private","practice"]
check: GuidedCheckItem | None          # practice binding in due, submitted, checked
outcome: GuidedOutcome | None          # practice binding, once an outcome link exists
needs_rating: bool                      # practice prose item in submitted with no link
notice: GuidedNotice | None             # the check's notice, if any
remind: bool
window: GuidedWindow | None
scheduled_at: float | None              # due_at - 43200
submitted_at: float | None
self_assessment: Literal["got_it","partly","not_yet"] | None
practised_at: float | None              # latest native Practice review after scheduled_at

class GuidedCheckItem(BaseModel):
    kind: Literal["objective","prose"]
    options: dict[str, str] | None        # objective choice items only
    multi: bool                           # multi_choice or multiple_select
class GuidedOutcome(BaseModel):
    state: Literal["pending","recorded","refused"]
    refusal: Literal["native_conflict","native_source_unavailable","access_lost"] | None
    rating: Literal["again","hard","good","easy"]
    correct: bool | None
    self_report: bool
    recorded_at: float | None
    native_due_at: float | None
    preceded_by_native: bool
class GuidedNotice(BaseModel):
    state: Literal["pending","deferred","available","acknowledged","suppressed"]
    reason: str | None
    available_at: float | None
```

Page copy per phase follows §2.2–§2.3. Disclosure rules: in `due`, `question` is the Practice question for the practice binding and the held-back generated question for the private binding; `title`, `source_title`, `source_label`, `source_href`, `hint`, `answer` and `reference` are `null` (existing rule). `reference` is the Practice `correct_answer` (with option text for choice items) for the practice binding in `submitted` and `checked`, and the generated reference for the private binding in `checked`. `can_write` stays `profile.active()`.

#### 6.1.3 Errors

| Status | Body | When |
| --- | --- | --- |
| 404 | `"This review is unavailable."` | Not a member, access denied, device credential, archived workspace on write, review expired, withdrawn, other owner or workspace (existing generic response) |
| 409 | Existing version message | Stale `version`; reused `command_id` with a different fingerprint; action or field not allowed for the phase or binding (for example `confidence` on a private check); reminder re-enable after stop |
| 422 | Validation detail | Field matrix, blank answer, invalid window or time zone |
| 503 | `{"code": "native_source_unavailable", "message": "Practice is temporarily unavailable. Your check is still due."}` | Practice entry unreadable before tx1 (nothing written) |
| 503 | Existing `"Study review is temporarily unavailable."` | `ProfileError`, `OwnerError`, incompatible store |
| 200 with `outcome.state = "pending"` | Projection | Practice write failed transiently after tx1 |

#### 6.1.4 Notice rules (pure functions in `study_review_checks.py`)

```python
def notice_initial_state(due_at: float, window: Window) -> tuple[Literal["pending","deferred"], str | None]:
    # "deferred","quiet" when the local minute of due_at (window.tz) is outside [start, end)
def notice_release(due_at: float, window: Window, now: float,
                   day_taken: Callable[[str], bool]) -> Release | None:
    # None while now < due_at or the local minute of now is outside [start, end).
    # Otherwise day = local date of now (ISO). day_taken(day) -> ("suppressed","cap", now, day);
    # else ("available", None, now, day).
```

Local times use `zoneinfo.ZoneInfo(window.tz)` on the server's wall clock (the ledger's `_guided_clock`). A nonexistent local time in a DST gap is simply never matched, so the window opens at the first existing minute at or after `start`. A repeated hour can match twice; the state machine releases once.

### 6.2 Notices

| Method and path | Request | Response | Notes |
| --- | --- | --- | --- |
| `GET /api/study-reviews/notices` | — | `{"items": [DueNotice], "count": int}` | `available` notices of the current account **and workspace**, oldest `due_at` first, at most 20. Each item is re-checked: review live, revision current, source not withdrawn (a withdrawn one is suppressed `stale` on read and omitted). |
| `POST /api/study-reviews/notices/{notice_id}/acknowledge` | `{"command_id": UUID, "reason": "opened" \| "not_now"}` | `GuidedNotice` | `available` → `acknowledged`. Repeat on `acknowledged` returns 200. Other states: 409. |
| `POST /api/study-reviews/notices/{notice_id}/stop` | `{"command_id": UUID}` | `GuidedNotice` | Non-terminal → `suppressed/opt_in_off`; guidance `remind = 0` and `version + 1`. Repeat on `opt_in_off` returns 200. |

```python
class DueNotice(BaseModel):
    notice_id: str                 # 32 hex
    review_id: str; revision: int
    due_at: float; available_at: float
    href: str                      # /responsibilities?study_review=…&revision=…&guided=1&dt_workspace=…
    why: dict                      # {"trigger":"check_due","rule_id":"s1.check_due.v1",
                                   #  "scheduled_at":…, "due_at":…, "window":{tz,start,end}}
```

`why` carries no title or source, so a notice never cues the answer [decision]. Both POST routes write a receipt with actions `notice:acknowledge` and `notice:stop`. They must be declared before `/{review_id}` in the router, as `/commands` already is (`study_reviews.py:457-505`); otherwise `/notices` is routed to the UUID path.

### 6.3 Detail and download

`GET /api/study-reviews/{id}?revision=N` gains `held_back: 0 | 1`. For the private binding, actual or prospective, the last generated question is omitted from `result.questions` while the guidance phase is not `checked` and not `finished` and the review has more than one question. `GET /{id}/download` applies the same rule and writes "One question is held back for your later check." in place of it. The practice binding hides nothing: its check is the native entry, and that question's reference is part of the pinned source the review was built from, which the outcome link records as `exposure = 'reviewed_reference'`.

### 6.4 Continue

`ContinueTarget` (`api/routers/continue_targets.py:51-64`) changes:

```python
guided: Literal["in_progress", "due", "submitted"] | None = None
check_notice: Literal["pending","deferred","available","acknowledged","suppressed"] | None = None
check_notice_reason: str | None = None
check_outcome: Literal["pending","recorded","refused"] | None = None
practised_at: float | None = None
```

`guided_targets` adds `g.phase = 'submitted'`. Ordering puts `due` and `submitted` before other items, then `updated_at` (`:324`). Title and source stay `null` for `due` only (existing `:215-217`). The three-item cap is unchanged.

### 6.5 Practice

| Change | Detail |
| --- | --- |
| `PracticeStore.review(…, origin: dict \| None = None)` | Stored as `outcome["origin"]`. On replay of an existing `request_id`, a different `origin` raises `ReviewConflict` in addition to today's comparisons (`storage.py:351-360`). |
| `PracticeStore.read_check_item(entry_id) -> dict \| None` | `mode=ro`. Returns `question, question_type, options_json, correct_answer, explanation, withdrawn, session_workspace, version, last_review_at`. |
| `PracticeStore.read_native_reviews_since(entry_id, since) -> float \| None` | `mode=ro`. `max(reviewed_at)` over events with `reviewed_at > since` and `json_extract(outcome_json,'$.origin') IS NULL`. |
| `PracticeStore.read_event(request_id) -> dict \| None` | `mode=ro`. For reconciliation and `verify_outcome_links`. |
| `PracticeStore.state()` | Adds `last_review` (§5.4). The HTTP response model `PracticeQuestion.state: dict` already passes it through. |
| `POST /api/question-notebook/practice/questions/{id}/review` | Unchanged. Clients cannot set `origin`. |

### 6.6 Availability

`GET /api/study-reviews/availability` adds `reason: Literal["", "not_member", "auth_disabled", "unsupported_topology", "unsupported_sqlite_runtime", "unsupported_storage", "store_incompatible"]`. Only `""` and `"not_member"` are returned to a learner; the topology and store reasons are returned only to an admin, and to others as `"unavailable"`. The loop logs the reason once per change instead of swallowing it (`app/study_review.py:366-367`).

### 6.7 Operator routes (admin only)

Both require `require_admin` and native auth. Neither returns learner content.

| Route | Response |
| --- | --- |
| `GET /api/study-reviews/operator/summary?days=7\|30\|90` | Counts of §9.3, with any cell below 5 replaced by `null` and a `suppressed: true` flag |
| `GET /api/study-reviews/operator/outcome-links/verify?limit=200` | `{"checked": n, "recorded_missing_in_practice": [{"review_id","revision","native_request_id"}], "pending": n, "refused": n}` read through `PracticeStore.read_event` under `current_account`. Sends nothing. |

### 6.8 Idempotency keys and revision pins

| Operation | Key | Same key, same payload | Same key, changed payload |
| --- | --- | --- | --- |
| Guided command | `(owner, workspace, command_id)` in `study_review_receipts`, plus the existing `version + 1` replay | Current projection | 409 |
| Native write | `native_request_id = uuid5(NS, f"{review_id}:{revision}:check:{guidance_version_at_tx1}").hex`, with `NS = uuid5(NAMESPACE_URL, "aven:study-review:native-check:v1")` | Practice returns the stored outcome (`storage.py:348-360`) | `ReviewConflict`: `refused/native_conflict` and an integrity log event; never retried under a new key |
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
3. `service.actor(proof, write=True)`: profile parses; member present; `profile.active()`; `access.current` re-decodes the JWT, refuses `preset == "learner"` and any `learning_policy` (`:124-125`), checks role, username and workspace, and refuses an archived workspace on write.
4. `_guide_projection`: exact revision live, result present, source digest current.
5. Guidance phase and binding allow the action.
6. `PracticeCheckPort.check_item` under the same scope.
7. tx1, the Practice write and tx2, all inside `service.actor(proof, write=True)`.
8. `_actor` re-validates after the body. A revocation committed during steps 6–7 turns the response into a 404. A Practice write that completed before the revocation commit is valid ("no writes after removal").

The background reconciler uses `access.current_account(owner, workspace, write=True)` plus `profile.enabled` and membership, but **not** the pilot time window (§8.4).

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
```

`guidedProjection` (`api.ts:118-130`) keeps nulling cue fields in `due` and also nulls `reference`, `outcome` and `practised_at` there. `ContinueTarget` in `web/features/continue/model.ts` mirrors §6.4. `PracticeQuestion.state` in `web/lib/practice-api.ts` gains `last_review?: {...} | null`.

---

## 7. User controls

| Control | Where | Effect on records | Propagation |
| --- | --- | --- | --- |
| Remind me in AVEN | Schedule step; or the scheduled view while no notice exists | `remind = 1`, `window_json`; notice created `pending` or `deferred/quiet` | Inbox and Continue on next read from any device |
| Change hours | Schedule step disclosure (start and end hour selects; zone = device zone, shown) | `window_json` snapshot at scheduling; validated server-side | Applies to this check only |
| Stop reminders for this check | Scheduled view; Due checks row | Notice `suppressed/opt_in_off`; `remind = 0`; guidance `version + 1` | Inbox count drops; stale guided tabs get 409 and refetch. Cannot be re-enabled for this check (409). |
| Open (Due checks) | Inbox | Navigates; the check view calls `acknowledge` with `opened` | Count drops |
| Not now | Due checks row | Notice `acknowledged` (reason `not_now` in the receipt and log) | Count drops. No re-release; the check stays first in Continue (Q5). |
| Confidence (optional) | Check view | `confidence` on the outcome link | Shown back on the comparison; operator calibration counts only |
| Submit check | Check view | §6.1.1 | Notice acknowledged or suppressed; Continue shows "Saving to Practice…" then nothing (checked) |
| Rate (prose) | Submitted view | Outcome link created, Practice event `self_report` | Same |
| Self-assessment (private) | Checked view | `self_assessment`, once | None beyond the page |
| Existing offer and review controls | Study Suggestions; review page | Unchanged (`learning_offer_store.py:385-497`; `study_review_ledger.py:965-1038`). Offer consent does not cover due notices (ARCHITECTURE.md §11.2). `request_changes` gives the new revision its own guidance; the old revision's check stays valid. | Unchanged |
| Delete the Practice entry or edit its question, options or key | Practice / notebook | Review withdrawn on next read; notice `suppressed/stale`; a pending link becomes `refused/native_conflict` | Next poll or read |
| Leave the pilot (operator removes the member) | Operator | Notices `suppressed/access_lost`; pending links `refused/access_lost`; queued reviews fenced | Next 2 s poll |
| Account deletion | Admin | Outcome links, notices and shadow rows of that owner erased | Within 60 s |

---

## 8. Recovery and failure behaviour

### 8.1 Transaction boundaries of a check

| Crash or failure point | State left | Recovery | Learner sees |
| --- | --- | --- | --- |
| Before tx1 commits | Nothing changed | Client retries with the same `command_id` (receipt lookup first) | "Check not saved" after lookup returns 404 `receipt_missing` |
| After tx1, before the Practice write | Link `pending` with answer | Loop: rows `pending` and older than 10 s, oldest first, up to 8 per poll. Re-resolve the pin; definite access denial → `refused/access_lost`; digest mismatch or entry gone → `refused/native_conflict`; else write with the same `native_request_id` and payload. | "Saving to Practice…" until tx2 |
| After the Practice write, before tx2 | Practice event exists; link `pending` | Same loop: `review()` with the same key returns the stored outcome (`storage.py:348-360`); tx2 records | Same |
| After tx2 | `recorded` | None | "Recorded in Practice" |
| Practice `ReviewConflict` on version race | No event | Re-read version, retry up to 2 times in the call; then leave `pending` for the loop | "Saving to Practice…" |
| `ReviewConflict` with an existing event for this key (payload mismatch) | Event with different payload | `refused/native_conflict`; log `study_review.native_integrity` at ERROR | "Not recorded in Practice: this question changed" |
| `ValueError` (incorrect answer with a success rating) | No event | Cannot occur when the digest is unchanged; treated as `refused/native_conflict` | Same |
| `LookupError` (entry deleted or session deleted) | No event | `refused/native_conflict` (Q7) | Same |
| SQLite busy or I/O error in Practice | No event | Stays `pending`; retried each poll; WARNING after 60 s, ERROR (operator page) after 5 minutes | "Saving to Practice…" |
| Ledger error in tx2 | Practice event exists | Loop retries tx2 via the idempotent write | Same |

### 8.2 Executor restart and lease

| Situation | Behaviour |
| --- | --- |
| Process start | The first loop iteration calls `ledger.start_incarnation()` in one transaction: insert incarnation `k`; for every attempt with `ended_at IS NULL` and `owner_incarnation` NULL or `< k`: set `ended_at`, `close_basis = 'owner_restart'`. Its revision, if it still holds that lease: `working` → `queued` with `reason = 'owner_restart'`, phase `verifying` when a draft exists else `queued`, or `failed/attempts_exhausted` at 3 attempts; `stopping` → `stop_not_confirmed` (Q9). Unsettled usage reservations stay unsettled, which is "held". No claim happens before the incarnation exists. |
| Stage longer than 180 s | Heartbeat every 60 s calls `renew`: `renewed` extends `lease_expires_at` and the attempt's `expires_at` to `min(now + 180, review expiry)`. |
| `renew` returns `lost` | Set a local `lease_lost` event and cancel the stage task. `_work` catches the `CancelledError` when `lease_lost` is set and returns normally, so `_run` keeps running. Nothing further is written. The next claim closes the attempt as `lease_expired`. |
| `renew` returns `stopping` | Stop renewing; do not cancel. The existing `finish` path records `cancelled` when the call ends, or the lease lapses into `stop_not_confirmed` (`study_review_ledger.py:815-851`). |
| Re-claim of an expired lease | `claim()` ends older open attempts of that revision with `close_basis = 'lease_expired'` in the same transaction. |

### 8.3 Stale client and duplicate submission

| Case | Behaviour |
| --- | --- |
| Same `command_id`, same payload | Receipt replay; current projection; no second link or Practice event |
| Same `command_id`, changed payload | 409 |
| No `command_id`, exact repeat of the last command | Existing `version + 1` replay (`:595-600`) |
| Older `version` (another tab or device submitted) | 409; the client refetches and renders "This check was submitted on another device at {submitted_at}" with the outcome |
| Two devices submit at once | tx1 serializes (`BEGIN IMMEDIATE`); the second gets 409; one link (primary key `(id, revision)`) and one Practice event |
| Offline after Submit | `sessionStorage["aven.check:"+id+":"+revision] = {command_id, answer, confidence}`; on reconnect, `GET /commands/{command_id}`: 200 → "Check saved" and reload; 404 → "Not saved yet. Submit again?" with the same `command_id`. Cleared on success. Never auto-resent. |
| Notice link opened after the notice became stale | The guided route re-projects; the page shows the current phase, or "This check is no longer due" when withdrawn or expired |

### 8.4 Access loss, pilot end and operator stop

| Event | Reviews | Notices | Pending links |
| --- | --- | --- | --- |
| Member removed from the pilot file (enabled profile) | Existing `fence_ineligible` | `suppressed/access_lost` (loop, same poll) | `refused/access_lost`, answer scrubbed |
| Account disabled, learner preset, learning policy, workspace deleted (definite `access_denied`) | Same | Same | Same |
| Transient access error (`native_source_unavailable`, `workspace_unavailable`) | Retry next poll | Unchanged | Stay `pending` |
| Workspace archived | Writes refused; reads continue where allowed | `suppressed/access_lost` | `refused/access_lost` |
| Pilot `ends_at` passed | Existing read-only rule; `can_write = false` | Non-terminal → `suppressed/expired` | Still reconciled while `enabled` and the member is listed (Q8) |
| Operator sets `enabled: false` | Existing fence | Not released, not suppressed | Stay `pending`; no Practice write |
| Review expiry | Existing retirement | Deleted | `refused/native_source_unavailable`, answer scrubbed; row kept to `retain_until` |

### 8.5 Source withdrawal and native changes

| Event | Effect |
| --- | --- |
| Practice question, options, key or explanation edited | Pin digest mismatch: review `withdrawn` on every read and write (`app/study_review.py:266-278`); guided routes 404; notice `suppressed/stale` on the next sweep or read; pending link `refused/native_conflict` |
| Entry deleted, voided, or its session deleted | Same, via `withdrawn` in `read_study_review_question` (`storage.py:295-312`) |
| Learner reviews the entry in Practice after scheduling | Native sweep: notice `suppressed/superseded_by_native`; `practised_at` set; at tx1 `preceded_by_native = 1`. The digest is unchanged, so the check stays valid (F1). Other schedule changes have no effect. |

### 8.6 Loop schedule

Each 2 s poll of `StudyReviewService._run` runs, in order: incarnation (first time only), `fence_ineligible`, `retire_expired` (extended), `release_due_notices(batch=16)`, `suppress_notices_for_profile(members, active, enabled)`, `reconcile_pending_outcomes(limit=8)`, then the claim. Every 60 s it also runs the **native sweep** (non-terminal notices and unsubmitted scheduled checks of eligible members, batch 16, one `read_native_reviews_since` each under `current_account`) and the **erasure sweep** (distinct `owner_id` values in outcome links, notices and shadow rows, batch 32; `identity.read_current_native_record(owner)` returning no record → `ledger.erase_account(owner)`). Every step catches and logs its own exceptions, so one failing step does not stop the others or the claim.

### 8.7 Clock and time zone

| Case | Behaviour |
| --- | --- |
| Device clock wrong | Server time decides every due time and release. The client only formats. |
| Learner travels | The window keeps the zone captured at scheduling and the UI shows the zone name. |
| DST gap or repeat | §6.1.4. The 12 h delay is absolute seconds, so a check scheduled before a DST change is due 12 elapsed hours later. |
| Server down across a whole window | Release on the first in-window poll after restart. A notice is never released outside its window. |
| Server wall clock steps backwards | `delay_seconds >= 43200` still holds, because `due` requires `now >= due_at`. Leases use the same single-host wall clock as today (T1a). |
| Midnight in the window zone | `available_day` is the local date at release. |

### 8.8 Missing dependencies and unsupported topologies

| Condition | Behaviour |
| --- | --- |
| Auth disabled (T1) | Loop never starts (`access.enabled()` false); routes 404; Continue 404 (`continue_targets.py:76-79`) |
| `backend_workers > 1`, reload, unsupported SQLite or storage | `owner.study_review_ledger()` raises `ProfileError`; availability reports the reason to admins; the loop logs it once per change |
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
| `study_review.native_integrity` | ERROR | `native_request_id`, `kind` (`payload_mismatch`, `duplicate_event`) |
| `study_review.write_after_revocation` | ERROR | `owner_hash`, `table` (emitted by the revocation oracle in tests and by a defensive check in `record_outcome`) |
| `study_review.erased` | INFO | `owner_hash`, `rows` |
| `entitlements.flag` | WARNING at startup when `learner_entitlements_enabled` is true | `enabled` |

`owner_hash` is the first 16 hex characters of `sha256(owner_id)`.

### 9.2 Metrics

No metrics backend exists [code: no Prometheus, StatsD or OpenTelemetry import], so S1 derives metrics from the ledger (§9.3) and the logs. No dashboard is built.

### 9.3 Operator summary fields

| Group | Counts (per day in UTC, over `days`) |
| --- | --- |
| Executor | Attempts by `close_basis`; reservations unsettled (held) for ended attempts; revisions `stop_not_confirmed` |
| Guidance | Guidance rows by binding; checks scheduled; scheduled with reminder; finished without a check |
| Notices | Notices by state and reason; median and p95 release lag |
| Shadow | `would_release` and `would_cap` per local day |
| Outcomes | Links by state and refusal; by rating; `correct` for objective; `self_report`; `preceded_by_native`; confidence × correct (objective only); pending older than 5 minutes |
| Integrity | Practice events per `native_request_id` greater than 1 (from `verify`); writes after revocation (always 0, else a defect) |

Cells below 5 are suppressed. Small-sample results are reported with counts and intervals, never as percentages from fewer than 20 events (ARCHITECTURE.md §12.1).

### 9.4 Shadow measurement

When a check is scheduled without a reminder, or with `due_notices = "shadow"`, and a window was sent, the ledger inserts a `study_review_shadow_notices` row `waiting`. The release step evaluates it with the same `notice_release` function. The cap is evaluated against real notices and shadow rows of the same owner and day, without writing to `available_day`. The row moves to `would_release` or `would_cap`, or to `closed` when the check is submitted or withdrawn first. Shadow rows never surface in any learner-facing read.

### 9.5 Audit records

| Record | Where | Append-only? |
| --- | --- | --- |
| Command receipts for guided and notice actions | `study_review_receipts` | Yes; removed only with the review at retirement (existing behaviour) |
| Outcome links | `study_review_check_outcomes` | State moves forward only: `pending` → `recorded` or `refused` |
| Practice events with `origin` | Practice `practice_review_events` | Yes (Practice owner) |
| Profile digest and member count | Log | — |
| Entitlement issue, revoke, expire | `entitlement_events` | Yes |

### 9.6 Alert thresholds (ARCHITECTURE.md §12.3)

| Signal | Threshold | Action |
| --- | --- | --- |
| More than one Practice event per `native_request_id`, or any `native_integrity` event | > 0 | Set `enabled: false`; integrity defect |
| Any write after revocation | > 0 | Set `enabled: false` |
| Notices acknowledged with `opened` | < 20 % over ≥ 20 notices | Set `due_notices: "shadow"`; review copy |
| Checks submitted, of scheduled | < 25 % over ≥ 20 | Re-examine the 12 h delay and copy before S2 |
| Pending native operation older than 5 minutes | Any | Page the operator |
| `stop_not_confirmed` older than 24 h | Any | Operator reconciliation |

---

## 10. Fixtures and test plan

### 10.1 Fixtures

| Fixture | Built from | Used by |
| --- | --- | --- |
| **Synthetic clock** | `StudyReviewLedger(path, clock=…, guided_clock=…)` (`study_review_ledger.py:241-244`), with a mutable `SimpleNamespace(now=…)` as in `test_study_review_guidance.py:46-60`; the loop's poll is driven by calling the step functions directly | All ledger, notice and API tests |
| **Fake model** | The fixture model of `tests/responsibility/evaluation_app.py` and the engine stub pattern of `test_study_review_execution.py`; a `SlowEngine` whose `complete_private_study_review` awaits an `asyncio.Event` released by the test | AC-11, AC-12, AC-40, AC-41 |
| **Practice entries** | A temporary `chat_history.db` through `SQLiteSessionStore` and `initialize_practice` (`storage.py:26`), seeded with: E1 `single_choice` with options A–D and key B; E2 `short_answer` (prose); E3 `multi_choice` with key `A,B`; each a mistake due now | Native-check tests |
| **Pinned review** | A practice-sourced review published through `claim`, `checkpoint`, `finish` as in `publish()` (`test_study_review_guidance.py:36-43`), with a pin produced by `resolve_learning_review_source` for E1 or E2 | Native-check tests |
| **Adult members** | `adult` (in both pilots), `adult-holdout` (offer holdout bucket), `adult-b` (second workspace), `admin` | All |
| **Learning-policy student** | Account `learner-1` with `grants.save_grant(id, grants.learner_grant(id))` (age band 9-12), and account `learner-2` with `preset = "learner"` (pattern at `test_handoff_access.py:132-135`); both also written into both pilot files to prove the adapter barrier holds even when an operator lists them | AC-9, AC-19, AC-37 |
| **Crash points** | In-process: `StudyReviewService._crash = lambda label: None` hook called at `after_tx1`, `after_practice`, `after_tx2`; tests set it to raise `SimulatedCrash(BaseException)`, then build a fresh service and ledger on the same files. Process kill: `evaluation_app.py` reads `<home>/study-review-crash-cut` and calls `os._exit(97)` at the named label (pattern at `evaluation_app.py:432-500`). | AC-3, AC-3P |
| **Time zones** | `Europe/London` (DST 2026-03-29 and 2026-10-25), `America/Sao_Paulo` (no DST), `Pacific/Chatham` (UTC+12:45) | AC-6, AC-44 |
| **Viewport** | Vitest with `window.innerWidth = 412` and 320; Playwright mobile project at 412 × 915 | AC-13 |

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
| AC-7 | Two checks due the same local day for one owner | Both release | One `available`; the other `suppressed/cap` with the same `available_day`; Continue lists both | api | `test_study_review_notices.py` | — | §6 |
| AC-8 | Member with a review in drafting, a check scheduled, and a link pending | Member removed from the pilot file | Within one poll: review fenced; notices `access_lost`; link `refused/access_lost` with answer scrubbed; no Practice event; all routes 404 | api | `test_study_review_native_check.py` | V | §5, §7 |
| AC-9 | `learner-1` and `learner-2` listed in both pilot files | Every study-review route, Continue, notices, and the background loop (`current_account`), with `learner_entitlements_enabled` false and then true with no entitlement | Every request 404; loop claims nothing and writes nothing for them; `test_token_free_recheck_applies_every_slice1_predicate_except_token[learner_preset, learning_policy]` still passes | api | `tests/responsibility/test_handoff_access.py` (extend), `test_study_review_native_check.py` | E | §5 |
| AC-10 | Chat-sourced review with five questions | Read detail and download before the check; complete the check; self-assess twice | Before: four questions, `held_back = 1`, download lacks Q5; after: five; first self-assessment stored, second 409 | api | `tests/responsibility/test_study_review_guidance.py` (extend) | N | §5, §11 |
| AC-11 | `SlowEngine` holds the draft call for 200 s of synthetic time | Heartbeat runs | `renew` returns `renewed` at 60 s and 120 s; `lease_expires_at` advances; no second claim; finish `ready` | api | `tests/responsibility/test_study_review_execution.py` (extend) | R | §7 |
| AC-12 | Attempt open in incarnation 1 with a draft saved and a draft reservation unsettled | New service starts | Attempt `owner_restart`; revision `queued` phase `verifying`; reservation unsettled (held); next claim stamps incarnation 2 and finishes | api | `tests/responsibility/test_study_review_ledger.py` (extend) | R | §7 |
| AC-13 | Check scheduled at desktop width | Open at 412 px and 320 px; keyboard only | No title, source, hint or reference before Submit; radios in a fieldset; Ctrl+Enter submits prose; focus moves to the comparison heading; live region text "Recorded in Practice: Good, next due …"; no horizontal scroll | web, e2e | `web/tests/guided-review.spec.tsx` (extend), `web/tests/e2e/native-check.audit.ts` (new) | — | §11 |
| AC-14 | Two clients at version n | Client A submits; client B submits with version n | B gets 409; B's refetch shows "submitted on another device at …" and the recorded result; one Practice event | api, web | `test_study_review_native_check.py`; `web/tests/guided-review.spec.tsx` | S | §11 |
| AC-15 | Recorded link, a pending link, notices and shadow rows | Clock passes review expiry, then `retain_until` | At expiry: guidance, notices, shadow rows deleted; pending → `refused/native_source_unavailable`, scrubbed; recorded keeps identifiers. At `retain_until`: links deleted. Practice events unchanged throughout. | api | `test_study_review_notices.py` | — | §12, §5 |
| AC-16 | `adult-holdout` | Offer scans run | No offers shown, so no reviews, guidance or notices from offers; native Practice reviews by the member are untouched | api | `tests/api/test_learning_offers.py` (extend) | — | §6, §12 |
| AC-17 | Guidance A bound `practice` and scheduled; `native_check` then set false | New guidance B starts; A's check is submitted; a pending link exists | B is `private`; A records in Practice; the pending link reconciles | api | `test_study_review_native_check.py` | R | §12 |
| AC-18 | Coworker panel send "remind me daily at 8" with `config.origin_surface = "coworker"` | Turn composes tools | `cron` not in the composed list; no cron job exists after the turn; the reply shows no "Scheduled task saved" notice | unit, web | `tests/agents/chat/test_agent_loop.py` (extend), `web/tests/companion-conversation.spec.tsx` (extend) | N | §6 |
| AC-19 | Learning-policy account turn | Compose tools | `cron` absent. Characterization assertions record whether `write_memory` and `learning_update` mount (input to OD-11; the test name says so) | unit | `tests/agents/chat/test_agent_loop.py` (extend) | E | §5, §6 |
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
| AC-33 | Auth disabled; and `backend_workers = 2` | Availability; loop start | Auth disabled: 404 and no loop; workers 2: availability `unsupported_topology` for an admin, `unavailable` for a member; one log event | api | `test_study_review_native_check.py` | N | §12 |
| AC-34 | Owner with links, notices and shadow rows | The account record is deleted; one erasure sweep | All rows of that owner gone; `study_review.erased` logged | api | `test_study_review_notices.py` | V | §5, §12 |
| AC-35 | Ledger with 3 recorded links | Admin and member call the summary | Admin: cells under 5 suppressed, no content fields; member: 403 | api | `test_study_review_native_check.py` | N | §12 |
| AC-36 | Recorded link; Practice DB restored from a cut before the write | `verify` | Link listed in `recorded_missing_in_practice`; no Practice write occurs | api | same | R | §12 |
| AC-37 | Entitlement store | Self-issue; guardian without `manage_restrictions`; empty consent; expired; revoked; other workspace; other kind; adapter called with flag on, kind and live entitlement; product callers | Every issue refusal raised; reader `None` for expired, revoked, other scope; adapter allows only when a test passes `work_kind` with a live entitlement and the flag on; no product caller passes `work_kind` (static assertion over call sites) | unit | `tests/multi_user/test_entitlements.py` (new) | E | §5 |
| AC-38 | Check submitted while the network drops | Reconnect | Client calls `GET /commands/{id}`; shows "Check saved"; no second POST | web | `web/tests/guided-review.spec.tsx` | S, R | §11 |
| AC-39 | Pending link | Pilot `ends_at` passes; then `enabled: false`; then `enabled: true` | Records after `ends_at`; stays pending while disabled with no Practice write; records after re-enable | api | `test_study_review_native_check.py` | R | §12 |
| AC-40 | Stage running | `renew` forced to return `lost` | Stage task cancelled; no `finish`, checkpoint or usage write by that lease; `_run` keeps polling and claims the next item | api | `test_study_review_execution.py` | R | §7 |
| AC-41 | Stage running | Owner cancels | Heartbeat sees `stopping` and stops renewing; when the call returns, `cancelled`; if the lease lapses first, `stop_not_confirmed` | api | same | R | §7 |
| AC-42 | Practice-sourced review, `native_check` on, entry withdrawn before guided practice starts | First guided command | 404 (withdrawn), no row; if the entry is merely unreadable, binding `private` with `guidance_bound.reason = entry_unreadable` | api | `test_study_review_native_check.py` | N | §5 |
| AC-43 | Qualified Linux host, real pilot member, live provider | Opt-in live run | Review reaches `ready`; a native check records with origin | live | `tests/responsibility/test_study_review_live.py` (extend, opt-in) | — | §8, §12 |
| AC-44 | Window 01:00–09:00 London on 2026-03-29; window 08:00–21:00 Chatham | Release around the gap and in a +12:45 zone | Release at the first existing in-window minute; `available_day` equals the local date | unit | `test_study_review_checks.py` | — | §6 |
| AC-45 | Practice question view of an entry recorded by a check | Open in Practice | Caption "Check after guided review · no hints available · 12 h after review"; native answer component unchanged | web | `web/tests/practice-workflow.spec.tsx` (extend) | — | §11 |
| AC-46 | Inbox with one available notice | Render both Inbox paths at 320 px | "Due checks (1)" above Ready; Open, Not now, Stop reminders buttons ≥ 44 px; no title or source text | web | `web/tests/study-review-due-checks.spec.tsx` (new), `web/tests/responsibility-inbox.spec.tsx` (extend) | — | §11 |
| AC-47 | Turn recovery regression set (X7) | Run | 13 passed, as in R8 | api | X7 files | R | §7 |

---

## 11. Rollback plan and feature flags

### 11.1 Flags

| Flag | Location | Default | Effect | Who changes it |
| --- | --- | --- | --- | --- |
| `native_check` | `study-review-pilot.json` | `false` | New guidance rows may bind to Practice. Existing bindings complete. | Operator, after G2 |
| `due_notices` | `study-review-pilot.json` | `"shadow"` | `visible` shows the remind control and releases notices; `shadow` records shadow rows only | Operator, after OD-6 and the shadow review |
| `enabled` (existing) | `study-review-pilot.json` | — | `false` stops every study-review write, including native writes; pending links wait | Operator, emergency |
| `learner_entitlements_enabled` | `data/user/settings/system.json` (runtime settings) | `false` | With no caller passing a work kind, no observable effect in S1 | Not changed in S1 |
| `origin_surface` | Turn `config` from the Coworker client | absent | Removes `cron` for that turn | Client; can only subtract |

### 11.2 Rollback steps, least to most invasive

1. **Notices too distracting:** `due_notices: "shadow"`. Effect within one poll: no new notices; existing notices stay as they are and can be acknowledged.
2. **Stop new native bindings:** `native_check: false`. Effect on the next guided start. Already-bound checks still write to Practice, labelled, because the learner was told where the check goes when it was scheduled.
3. **Stop every write, including native writes:** `enabled: false`. Pending links wait without loss. Use this for any integrity alarm (§9.6).
4. **Code rollback below S1:** §5.3, with the pre-upgrade copy. Rehearsed before the pilot (X4).
5. **OD-7 rollback:** revert the pipeline suppression and the client `origin_surface` key. Cron jobs were never deleted.

Practice events written by S1 are the learner's own answers. They stay after any rollback and keep their `origin` label (ARCHITECTURE.md §15.1).

---

## 12. Student eligibility barrier

### 12.1 The exact gate

`NativeResponsibilityAccess.current` (foreground) and `current_account` (background) raise `AccessError("access_denied")` when the native record has `preset == "learner"` or `grants.load_grant(id)["learning_policy"] is not None` (`app/container.py:124-125, 206-207`) [code]. Every account aged 6–15 has a learning policy by construction (R4 §5). The gate runs before any pilot file is read, so listing a child in a pilot file grants nothing. Two further barriers sit behind it: both pilot files require `adult_confirmed: true` per member (`app/study_review.py:98`; `app/learning_offers.py:144`), and `mastery_path` is not a grantable learning capability (`multi_user/grants.py:23-26`).

### 12.2 What S1 changes

Nothing observable. S1 adds:

- `deeptutor/multi_user/entitlements.py` with the values of ARCHITECTURE.md §5.6, `EntitlementStore.issue/revoke/current` and validation: grantor is a guardian holding `manage_restrictions` over that learner, or an institution admin; `consent_record_id` non-empty; no self-issue; finite expiry; one live entitlement per `(account, workspace, work_kind)`.
- An optional keyword `work_kind: str | None = None` on `current` and `current_account`. The learner branch becomes: deny, unless `entitlements_enabled` is true **and** `work_kind` is not `None` **and** the reader returns a live entitlement for that account, workspace and kind. Every other predicate stays (native JWT, no device credential, role and username stability, workspace scope, archive on write).
- No product caller passes `work_kind` in S1. AC-37 asserts this statically. So even with the flag on, the barrier is unchanged for every route and the background loop.

### 12.3 What "authorized expansion" means

An expansion is authorized only when all of these hold: an owner decision on OD-4 (D-5, D-13, D-14) is recorded; a guardian or institution admin has issued a per-work-kind, expiring entitlement tied to a consent record; the account's age band selects a reviewed model profile; and a product caller is changed, in a reviewed slice (S3), to pass the work kind for exactly the routes that entitlement covers.

### 12.4 Consent and age evidence required

| Evidence | Required content |
| --- | --- |
| Consent record | Guardian identity (linked through `guardians.json`), learner account, scope (work kinds, workspace), date, method, expiry, revocation route |
| Age | Age band from the learning policy. Unknown age is treated as a minor. Ages 16–17 are treated as minors for any audience beyond self (OD-4). |
| Model profile and guardian report | Pinned, child-safety-reviewed profile per age band; a guardian report of what is enabled and when it last ran, with no learner content |

### 12.5 Proof before broader release

| Step | Evidence | When |
| --- | --- | --- |
| 1 Seam off | AC-9 with the flag off and on, no entitlement; AC-37 static assertion | S1 (G2) |
| 2 Negative matrix | AC-37 store negatives; then the ARCHITECTURE.md §17.4 step 2 adapter matrix in `test_handoff_access.py` | Store S1; adapter S3 |
| 3 Revocation oracle | Revoking stops every write within one poll and every read at once; notices `access_lost`; queued work fenced | S3 |
| 4 Guardian visibility | Report test | S3 |
| 5 Child-safety review | Model profiles; OD-11 memory gating; `cron` unmounted (AC-19, S1) | Before S3 pilot |
| 6 Shadow, then consented pilot | Synthetic learner accounts in the evaluation harness; then one consented pilot with its own measurement window | S3 |

---

## 13. Implementation task breakdown

Rules: work test-first; never touch `.env`, `data/` or keys; run focused files only, each with `export DEEPTUTOR_HOME=$(mktemp -d)` first; keep diffs small; update the T16 contracts alongside the behaviour. A task is done only when its tests pass and `python scripts/check_architecture.py` prints OK.

**T1. Practice provenance and read helpers**
- Files: `deeptutor/services/practice/storage.py`; `tests/api/test_practice.py`.
- Do: add `origin: dict | None = None` (keyword) to `review`; store it under `outcome["origin"]` only when not `None`; in the replay branch also compare `json.loads(previous["outcome_json"]).get("origin") != origin` → `ReviewConflict`. Add `read_check_item`, `read_native_reviews_since`, `read_event` as `mode=ro` connections (copy the `read_due_mistakes` connection pattern at `:227-235`). Extend `state()` with `last_review` from the newest event of the entry, exposing only `reviewed_at`, `rating`, `self_report` and `origin` reduced to `kind`, `aid`, `delay_s`.
- Done: AC-29, AC-30; new tests for each helper, including `read_native_reviews_since` ignoring events with an origin.
- Test: `timeout 300 python -m pytest tests/api/test_practice.py -q -p no:cacheprovider`

**T2. Pure check rules**
- Files: `deeptutor/services/responsibility/study_review_checks.py` (new); `tests/responsibility/test_study_review_checks.py` (new).
- Do: `NS`, `native_request_id(review_id, revision, guidance_version) -> str`, `notice_id(review_id, revision) -> str`, `@dataclass(frozen=True) Window(tz, start, end)` with `Window.parse(dict) -> Window` raising `ValueError` on invalid zone or bounds, `notice_initial_state`, `notice_release`, `objective_rating(correct: bool) -> Literal["again","good"]`, `origin_record(review_id, revision, delay_s, preceded) -> dict`. Standard library only.
- Done: AC-6 (unit part), AC-44; property-style table tests for windows at 0/1440 bounds.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_checks.py -q -p no:cacheprovider`

**T3. Ledger schema v3 and migration**
- Files: `deeptutor/services/responsibility/study_review_ledger.py`; `tests/responsibility/test_study_review_ledger.py`; `tests/responsibility/test_study_review_guidance.py` (update the v1 migration test to expect `user_version == 3`).
- Do: `_SCHEMA_VERSION = 3`; keep `_SCHEMA` and the v2 `_GUIDANCE_SCHEMA` as frozen constants for recognition; add `_GUIDANCE_SCHEMA_V3` and the other §5.1 statements as constants; implement §5.2 exactly, including the pre-upgrade copy and WAL. The migration connection must not use `_transaction` (it needs `foreign_keys=OFF`).
- Done: AC-21, AC-22; the full existing ledger and guidance suites pass.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_guidance.py -q -p no:cacheprovider`

**T4. Lease renewal, incarnation, attempt closure**
- Files: `study_review_ledger.py`; `tests/responsibility/test_study_review_ledger.py`.
- Do: `renew(review_id, revision, lease_id, *, lease_seconds=180) -> Literal["renewed","stopping","lost"]` (§8.2); `start_incarnation() -> int`; `claim(eligible, *, lease_seconds=180, incarnation)` stamps `owner_incarnation` and closes earlier open attempts of the revision with `lease_expired`; `_end_attempt` takes `close_basis` (`finished`, or `stopped` when `stop_target` is set).
- Done: AC-12 (ledger part); renewal unit tests for each return value; existing claim and finish tests pass.
- Test: same file.

**T5. Ledger guidance, outcomes and notices**
- Files: `study_review_guidance.py`, `study_review_ledger.py`; `tests/responsibility/test_study_review_guidance.py`, `tests/responsibility/test_study_review_notices.py` (new).
- Do, in `study_review_guidance.py`: extend `GuidanceAction` and `GuidancePhase` with the new values; `GuidedQuestions.for_binding(result, binding)`; `GuidedPractice` gains `binding`, `submitted_at`, `self_assessment`, `remind`, `window`; `apply` implements the action matrix of §6.1.1 for actions that need no outcome link; the projection follows §6.1.2.
- Do, in `study_review_ledger.py`: `guided(…, binding)` and `guided_action(…, binding, command_id, fields…)` write receipts and, when scheduling, create the notice or shadow row; `submit_check(…) -> dict` (tx1: receipt, guidance, link `pending`, notice acknowledge or suppress, returns `native_request_id` and the payload); `rate(…)` (tx1 for prose); `record_outcome(id, revision, native_request_id, rating, correct, native_due_at)` and `refuse_outcome(id, revision, native_request_id, refusal)` (tx2; both idempotent on a terminal row; both set guidance `checked` and `version + 1`); `pending_outcomes(older_than, limit)`; `list_notices(owner, workspace, limit)`; `acknowledge_notice`, `stop_notice`; `release_due_notices(batch)`; `suppress_notices(owner, workspace, reason)`; `open_native_targets(batch)` for the sweep; `held_back(owner, workspace, id, revision, prospective_binding) -> bool`; `erase_account(owner)`; `operator_counts(since)`; extend `retire_expired` per §5.7; extend `guided_status` and `guided_targets` with `submitted`.
- Done: AC-6, AC-7, AC-10 (ledger part), AC-15, AC-27, AC-28, AC-34 at the ledger level.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_guidance.py tests/responsibility/test_study_review_notices.py -q -p no:cacheprovider`

**T6. Practice check port**
- Files: `deeptutor/app/study_review_checks.py` (new).
- Do: `class PracticeCheckPort` with `async bindable(workspace_id, pin) -> bool`, `async check_item(workspace_id, pin) -> CheckItem` (raises `NativeUnavailable` for unreadable, `StudySourceUnavailable("withdrawn")` for withdrawn), `async native_since(workspace_id, entry_id, since) -> float | None`, `async record(workspace_id, pin, op) -> NativeResult` with `kind in {"recorded","refused","transient"}` per §8.1. It re-resolves the pin with `resolve_learning_review_source` and compares the digest before every write; it reads the current version from `read_check_item`; it maps `ReviewConflict` (event exists → refused; else retry ≤ 2), `LookupError` and `ValueError` → refused `native_conflict`, `sqlite3.Error` and `OSError` → transient. All `PracticeStore` calls run in `asyncio.to_thread` so context variables carry the workspace scope. It never imports `study_review_ledger`.
- Done: unit tests inside `test_study_review_native_check.py` for each mapping, using a real temporary Practice DB.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_native_check.py -q -p no:cacheprovider -k port`

**T7. Service loop, heartbeat and pilot keys**
- Files: `deeptutor/app/study_review.py`; `tests/responsibility/test_study_review_execution.py`.
- Do: `_Pilot` gains `native_check: bool = False`, `due_notices: Literal["shadow","visible"] = "shadow"`; log the profile digest on change. In `_run`: incarnation once, then the §8.6 order, each step in its own `try/except Exception` with a log. Split `_work` into `_work_body` (existing code) and the heartbeat wrapper of §8.2, including the `lease_lost` handling so `_run` never sees a `CancelledError` from a lost lease. Add `reconcile_pending_outcomes`, `native_sweep`, `erasure_sweep`, `verify_outcome_links`, `operator_summary`, and the `_crash(label)` hook (no-op by default). Report the availability reason (§6.6) instead of swallowing `ProfileError`.
- Done: AC-11, AC-12, AC-24 (loop part), AC-39, AC-40, AC-41.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_execution.py -q -p no:cacheprovider`

**T8. Router**
- Files: `deeptutor/api/routers/study_reviews.py`; `tests/responsibility/test_study_review_native_check.py` (new).
- Do: new command model and validators (§6.1.1); `_guide` computes the prospective binding, routes `check` and `rate` through `submit_check` or `rate`, the port, and `record_outcome`/`refuse_outcome`, calling `service._crash` at the three labels; extended view; notice routes and operator routes declared **before** `/{review_id}`; `held_back` in detail and download; availability reason.
- Done: AC-1 through AC-5, AC-8, AC-9 (route part), AC-14, AC-17, AC-23, AC-25, AC-26, AC-32, AC-33, AC-35, AC-36, AC-42.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_native_check.py tests/responsibility/test_study_review_guidance.py -q -p no:cacheprovider`

**T9. Continue**
- Files: `deeptutor/api/routers/continue_targets.py`; `tests/api/test_continue.py`.
- Do: §6.4 fields; include `submitted`; sort; keep the due-cue rule.
- Done: AC-31; existing `test_continue_reopens_guided_progress_and_a_due_check_without_clues` extended with notice state and the superseded label data.
- Test: `timeout 300 python -m pytest tests/api/test_continue.py -q -p no:cacheprovider`

**T10. Entitlement seam**
- Files: `deeptutor/multi_user/entitlements.py` (new); `deeptutor/app/container.py`; `tests/multi_user/test_entitlements.py` (new); `tests/responsibility/test_handoff_access.py`.
- Do: §5.6 store and §12.2 adapter change. The container reads `learner_entitlements_enabled` from system settings (default `false`) and logs `entitlements.flag` at WARNING when true. The static assertion of AC-37 greps `deeptutor/` for `work_kind=` in calls to `current(` and `current_account(` and expects none outside tests.
- Done: AC-9 (adapter part), AC-37.
- Test: `timeout 300 python -m pytest tests/multi_user/test_entitlements.py tests/responsibility/test_handoff_access.py -q -p no:cacheprovider`

**T11. Cron (OD-7)**
- Files: `deeptutor/services/session/turns/request_preparer.py` (pop `origin_surface` next to `linked_task_ids` at `:204`; accept only `"coworker"`; ignore anything else); `deeptutor/services/session/turns/executor.py` (`UnifiedContext(metadata=…)` includes `origin_surface`); `deeptutor/agents/loop/pipeline.py` (`suppressed` gains `"cron"` when `current_learning_policy() is not None` or the metadata says `coworker`); `deeptutor/services/cron/repository.py` (`update_if_present(payload) -> bool`, an `UPDATE … WHERE id = ?`); `deeptutor/services/cron/service.py` (`_run_job` uses it and drops the in-memory job when it returns `False`); tests in `tests/agents/chat/test_agent_loop.py` and `tests/services/cron/test_cron_service.py`.
- Done: AC-18 (server part), AC-19, AC-20; `tests/services/cron/` all pass.
- Test: `timeout 300 python -m pytest tests/agents/chat/test_agent_loop.py tests/services/cron -q -p no:cacheprovider`

**T12. Web types and contracts**
- Files: `web/features/study-review/model.ts`, `api.ts`; `web/features/continue/model.ts`; `web/lib/practice-api.ts`; `web/contracts/generated/api.ts`.
- Do: §6.10; `submitGuidedReviewAction` takes a `GuidedCommand`; add `listDueNotices`, `acknowledgeNotice`, `stopNotice`, `readCommand`; regenerate contracts.
- Done: `npm run contracts:check` and `npm run typecheck` pass.
- Test: `cd web && npm run contracts:generate && npm run contracts:check && npm run typecheck`

**T13. Guided page**
- Files: `web/features/study-review/GuidedReviewPage.tsx`; `web/components/learning/practice/PracticeAnswerField.tsx` (new, extracted without behaviour change from `PracticeSession.tsx:230-311`); `PracticeSession.tsx`; `web/tests/guided-review.spec.tsx`.
- Do: the schedule step; the check view per binding using `PracticeAnswerField` for objective items; confidence chips; rating group; self-assessment; outcome lines; the live region; `sessionStorage` recovery (§8.3); focus rules (§2.5); per-phase disclosure (§6.1.2). Keep the 5 s refresh of the guided page.
- Done: AC-13 (web), AC-14 (web), AC-38; `web/tests/practice-workflow.spec.tsx` still passes after the extraction.
- Test: `cd web && timeout 300 npx vitest run tests/guided-review.spec.tsx tests/practice-workflow.spec.tsx`

**T14. Inbox, result page, Continue card, Practice caption, Coworker label**
- Files: `web/features/study-review/DueChecks.tsx` (new), `StudyReviewInbox.tsx`, `StudyReviewResultPage.tsx`; `web/features/responsibilities/Inbox.tsx`; `web/features/continue/ContinueCard.tsx`; `PracticeSession.tsx`; `web/features/chat/ChatStateAdapter.tsx`; `web/features/companion/CompanionConversation.tsx`; the six `web/locales/*/app.json`.
- Do: Due checks section in both Inbox paths with a 30 s refresh while visible; the held-back line; Continue labels "Check due", "Saving to Practice…", "You practised this in Practice on {date}"; the Practice "Last review" caption; `config.origin_surface = "coworker"` in `submitCompanionText`; relabel `companion.scheduleSaved` to "Saved as a scheduled chat job (not a work item)" with translations in every locale.
- Done: AC-18 (web), AC-45, AC-46; `npm run i18n:check` passes.
- Test: `cd web && timeout 300 npx vitest run tests/study-review-due-checks.spec.tsx tests/responsibility-inbox.spec.tsx tests/study-review.spec.tsx tests/companion-conversation.spec.tsx tests/practice-workflow.spec.tsx && npm run i18n:check`

**T15. Harness crash cut and packaged audits**
- Files: `tests/responsibility/evaluation_app.py`; `tests/responsibility/test_study_review_native_crash.py` (new); `web/tests/e2e/native-check.audit.ts` (new); `web/tests/e2e/offer-review.audit.ts` (pin `native_check: false` in its pilot file).
- Do: the crash cut of §10.1; the e2e audit for journey steps 4–9 at 412 px with the synthetic clock the existing audit uses.
- Done: AC-3P; X2.
- Test: `timeout 300 python -m pytest tests/responsibility/test_study_review_native_crash.py -q -p no:cacheprovider`; the Playwright audits through the project's existing audit command for `offer-review.audit.ts`.

**T16. Contracts**
- Files: `spec/backend/api-responsibilities.md` (private study review section: binding, phases, actions, notices, held-back rule, outcome links, retention, availability reason, operator routes); `spec/backend/api-practice.md` (`origin`, `last_review`, read helpers); `spec/backend/api-learning-offers.md` (one note: offers and due notices are separate consents); `spec/web/features-responsibilities.md` (Due checks, check view, Continue labels); `spec/backend/multi-user.md` (entitlement seam, off).
- Done: each contract states the S1 behaviour and cites the code; no other spec file changes.

**T17. Final verification and rollback rehearsal**
- Do: run every file named in §10.3, the regression set of AC-47, `python scripts/check_architecture.py`, `lint-imports`, `cd web && npm run check:fast`; rehearse §11.2 steps 1–4 on a copy of a seeded home; run `verify` on a restored cut; write the results record (counts, commands, failures) for the independent implementation review.
- Done: X1, X2, X4, X6, X7, X8. X3 (live run) is performed by the operator on the qualified host.

---

## 14. Questions for the architect

Questions marked **blocking** must be answered before T3 starts. The others record a conservative choice already made in this plan; the plan stands unless the architect says otherwise.

| # | Question | Choice made here | Blocking? |
| --- | --- | --- | --- |
| Q1 | §13.4 and §7.5 imply the pinned `entry_version` is passed to `PracticeStore.review`. Practice increments `version` on every review (F1), so that would refuse every check preceded by native practice (AC-5). Is staleness decided by the content digest, with the version read just before the write? | Yes. `entry_version` is stored for audit only. | **Yes** |
| Q2 | §15.2 says v2 → v3 happens "when `native_check` is first enabled", but lease renewal and restart closure (not flagged) need v3 columns. | Upgrade on first open by S1 code, with the pre-upgrade copy; behaviour flags remain the rollback levers. | **Yes** |
| Q3 | §17.3 resolves the binding "at scheduling", but the question split is fixed when practice starts (F4). And does `native_check=false` stop native writes for checks already bound? | Binding fixed at guidance creation. Flag-off affects new guidance only; `enabled:false` is the write stop. | **Yes** |
| Q4 | `signal_revision` cannot be copied from the pin (F2). Add it to new pins, or drop the column? | Column kept, `NULL` in S1; joins use `offer_id`, `offer_version`. | No |
| Q5 | "Not now" is described as "defer to the next window", but the notice state machine has no `available → deferred` transition and the cap is one a day. | "Not now" acknowledges; no re-release; Continue still lists the check first. | No |
| Q6 | SD-1 acknowledges the notice in tx2. A check submitted before release has no valid `acknowledged` state under the CHECK. | Notice handled in tx1: `available` → `acknowledged`, otherwise `suppressed/stale`. | No |
| Q7 | Which refusal applies to a deleted entry (`LookupError`) after tx1, and to a link still pending at review expiry? | `native_conflict` and `native_source_unavailable` respectively; no new enum values. | No |
| Q8 | Should a pending link reconcile after the pilot's `ends_at`? | Yes, while `enabled` and the member is listed; the answer was accepted in-window. | No |
| Q9 | At restart, a `stopping` revision's in-process call has died with the process. Is that stop confirmed? | No: `stop_not_confirmed`, reason `owner_restart`, because the provider may still have run it. | No |
| Q10 | The plan adds a `due_notices: shadow \| visible` pilot key and a shadow table so that OD-6 has its own lever and §12.2 shadow counts have a durable, idempotent home. Acceptable? | Added. | No |
| Q11 | §14 "learner moves workspace" shows "1 due check in Workspace A" in another workspace. Pilot membership is per workspace, so the other workspace's request may not have an actor. | Deferred; notices list the current workspace only. | No |
| Q12 | §5.6 and §17.4 say the adapter branch ships behind the flag. The adapter has no work-kind argument today. | Optional `work_kind` keyword; no product caller passes it in S1, so the flag cannot open anything. | No |
| Q13 | §17.3 asks for the §12.1 measures through an operator route, but offer-side measures live in per-workspace offer stores, and the S1-B comparison arm needs offer events. | The S1 route covers ledger-held measures. Offer and comparison-arm extraction is an operator analysis outside S1 code. | No |
| Q14 | Unmounting `cron` for Coworker sends relies on a client-supplied `origin_surface` (F9). | Accepted, because the hint can only remove a tool; main Chat for adults is unchanged. | No |
| Q15 | There is no Practice history view (F3). | A "Last review" caption from `state.last_review`. | No |
| Q16 | A one-question private review checks the question already practised with its reference visible. Hide it, label it, or keep today's behaviour? | Keep it visible (`held_back = 0`); the self-assessment is still stored. | No |
| Q17 | Added columns and tables beyond §13.4: `submitted_at`, `self_report`, `native_due_at`, notice `created_at`, the shadow and incarnation tables, and the widened notice CHECK that keeps `available_day` on suppression so the cap holds. | Added. | No |
| Q18 | For objective items, the reference is shown from `submitted` (answer committed, write pending), not only after `checked`. | Shown at `submitted`. | No |
| Q19 | OD-5 erasure "on account erasure": the deletion route (`api/routers/auth.py:1887-1903`) has no hook to other stores. | A 60 s erasure sweep keyed on the missing native record, with no change to `auth.py`. | No |
