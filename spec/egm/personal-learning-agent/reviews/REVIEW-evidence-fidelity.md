# Goldfish review: evidence fidelity and code grounding

| Field | Value |
| --- | --- |
| Lens | Evidence fidelity and code grounding |
| Documents | `ARCHITECTURE.md`, `FIRST_SLICE.md`, `EVIDENCE_MATRIX.md`, `BRANCH_RECONCILIATION.md` (all read in full) |
| Code revision checked | Working tree at `8a58e9f`. `git diff --stat b63d235 d5c45ac -- deeptutor web deeptutor_cli tests scripts` is empty, and every commit after `d5c45ac` touches documents only, so line citations at `d5c45ac` were checked against this tree. |
| Date | 2026-11-25 |
| Verdict | **approve-with-changes** |

**Summary.** The code grounding is unusually good. I opened 41 cited `path:line` locations and ran 11 focused suites. Every test count the documents rely on reproduced exactly, and `BRANCH_RECONCILIATION.md` held up on every verdict I checked. Study-derived rows matched the SPEC text in 11 of the 12 places I checked. I found no blocker. There are two major problems:

- **EVIDENCE-1.** The documents give `fence_ineligible` a revocation scope it does not have. It fences pilot-membership changes only, not account or workspace loss. As written, the S1 revocation oracle would pass even though writes still happen after account revocation.
- **EVIDENCE-2.** `ARCHITECTURE.md` still carries the wrong Practice `version` semantics. `FIRST_SLICE.md` found and corrected this (F1, Q1), but the architecture's native-check design still depends on the wrong reading.

The remaining findings are minor: misattributed behaviour, a few evidence-level and tag inconsistencies, and citation drift.

---

## 1. Method

### 1.1 Claims opened at source (all verified unless a finding id is given)

| # | Claim (doc §) | Opened | Result |
| --- | --- | --- | --- |
| 1 | `ask_user` parks on a process-local queue (ARCH §0.1, §7.2; BR-D1) | `services/session/turns/executor.py:181-221` | Confirmed: `asyncio.Queue` per turn, `reply_queue.get()` |
| 2 | Lost turn → `failed/worker_lost`, retryable; WAITING_INPUT at :52, WORKER_LOST at :65 (ARCH §0.1, BR-D1) | `runtime/coordination/recovery.py:45-100` | Confirmed, line numbers exact |
| 3 | Offers start in every worker; only `access.enabled()` is checked (ARCH §0.1, BR-C2) | `app/learning_offers.py:177-179`, `_SCAN_INTERVAL = 60` at :32 | Confirmed |
| 4 | Offer phases, actions, cap 1–3, consent fencing (ARCH §0.1, §6.4; EM P17) | `services/learning_offer_store.py:14-26, 67-104, 115-128` | Confirmed |
| 5 | `signal_id` = sha256(scope, kind, resource, item, revision)[:32] (ARCH §6.2) | `learning_offer_store.py:302-304` | Confirmed |
| 6 | 180 s lease, 65 s provider timeout, 2 s poll; lease never renewed (ARCH §7.4; BR-B11; EM P5) | `app/study_review.py:31-33`; no `renew` in `study_review_ledger.py` | Confirmed |
| 7 | `unsupported_topology` swallowed by the loop (ARCH §12.5; BR-C5) | `app/study_review.py:366-367` | Confirmed |
| 8 | `claim()` re-claims an expired lease without ending the old attempt row (FS F6) | `study_review_ledger.py:669-711` | Confirmed |
| 9 | `_transaction` sets `synchronous=FULL` but no `journal_mode` (FS F7; BR-B12) | `study_review_ledger.py:272-276` | Confirmed |
| 10 | `_SCHEMA_VERSION = 2`; v1 schema recognition (BR-B7; FS §5.2) | `study_review_ledger.py:32, 251-269` | Confirmed. A v2 store currently returns early without schema recognition; FS §5.2 adds it, which is fine |
| 11 | Guided actions write no receipt; idempotency is version plus last-command fingerprint (FS F11) | `study_review_ledger.py:572-631` | Confirmed |
| 12 | Guidance split `questions[:1]` / `questions[:-1][:3]`; Q4 unused; +12 h scheduling bounded by `min(expiry, pilot end)`; due computed on read (ARCH §17.2; BR-B5/B6) | `study_review_guidance.py:38-40, 122-130, 143-144` | Confirmed |
| 13 | Check question and answer exposed on the result page and in the download (ARCH §0.1; BR-B3) | `api/routers/study_reviews.py:704-727`; `StudyReviewResultPage.tsx:95` | Confirmed |
| 14 | Learning pin fields; no signal revision (FS F2) | `study_reviews.py:217-238` | Confirmed |
| 15 | Content digest over question, options, key and explanation (FS F1) | `app/study_review_learning_source.py:36-53, 152-166` | Confirmed |
| 16 | Practice `version` increments on every review; `review()` refuses a mismatch (FS F1) | `services/practice/scheduler.py:59`; `storage.py:373-376` | Confirmed; see EVIDENCE-2 for ARCH |
| 17 | Practice replay returns the stored outcome; no Mastery write in `review()` (FS §6.5, §1.1) | `storage.py:334-431` | Confirmed |
| 18 | `ReviewRequest` declares no `origin`, so pydantic drops it (FS §5.4, AC-29) | `api/routers/practice.py:72-77` | Confirmed |
| 19 | Learner-preset and learning-policy deny, foreground and background (ARCH §0.1, §17.4; BR-A1) | `app/container.py:124-125, 206-207` | Confirmed |
| 20 | `LEARNING_CAPABILITIES = {"chat","immersive_reading"}` (ARCH §0.1; BR-A2) | `multi_user/grants.py:23` | Confirmed |
| 21 | Continue: due first, three items, cues hidden; 404 for no payload or a device credential (ARCH §0.1; BR-C3) | `api/routers/continue_targets.py:76-79, 170-243, 324-325` | Confirmed |
| 22 | `execution_supported` is the literal `False`; admit ends `waiting / execution_unavailable` (ARCH §0.1; BR-G2) | `services/responsibility/models.py:195-203`; `lifecycle.py:143-182` | Confirmed |
| 23 | Evaluation window exactly 2 h plus 30 min, `synthetic_uids` (ARCH §0.1; BR-G3) | `services/responsibility/config.py:204-262` | Confirmed |
| 24 | Occurrence clock never passed, so the owner raises (ARCH §0.1; BR-C8) | `owner.py:405-406` | Confirmed |
| 25 | Study-review store needs one worker, no reload, SQLite and storage, but not the owner mode (BR-B9; FS §8.8) | `owner.py:292-319` | Confirmed |
| 26 | Server-side `owner_control` takeover (ARCH §0.1, §9.4; EM P14) | `computer_store.py:317-333` | Confirmed |
| 27 | Coworker "Scheduled task saved" is driven by a `cron` tool result with a `job_id` (ARCH §0.1; BR-E7) | `web/features/companion/CompanionConversation.tsx:272-279, 682-686` | Confirmed |
| 28 | Cron re-arm: `cancel_job` deletes, then `_run_job` upserts (BR-E1; EM P1) | `services/cron/service.py:274-286, 367-403`; `repository.py:170-176` | Confirmed |
| 29 | Partner-wide cron owner key; `sender_id="cron"` (BR-E4/E5) | `cron/service.py:64-69`; `cron/executor.py:90` | Confirmed |
| 30 | `cron` is always-on unless a built-in whitelist excludes it; `apply_learning_policy` blanks requested tools only; product chat passes `allowed_builtin_tools=None` (FS F8; ARCH §8.5) | `agents/_shared/tool_composition.py:257-277`; `multi_user/learning_access.py:69-95`; `executor.py:976` | Confirmed; FS F8's inference is well supported |
| 31 | `_compose_enabled_tools` and the `_cron_owner` injection exist (FS §4.1, T11) | `agents/loop/pipeline.py:753-813, 1425-1455` | Confirmed |
| 32 | The Coworker send carries no surface marker (FS F9) | `web/features/chat/ChatStateAdapter.tsx:4165`; `request_preparer.py:203-206` | Confirmed |
| 33 | Layering rules cited for new modules (ARCH §8.8; FS §4.3) | `scripts/check_architecture.py:236-271`; `.importlinter` contract ids; `web/.dependency-cruiser.cjs:22-29` | Confirmed |
| 34 | `TurnEngine.complete_private_study_review`: pinned model, no tools, `max_retries=0`, `max_tokens=3072` (ARCH §6.5, §8.3) | `runtime/turn_engine.py:34-56` | Confirmed |
| 35 | `record_assessment` linked retention writes `LearningEvidence`, not a `QuizAttempt` (ARCH §5.4) | `learning/assessment.py:301-387`; `learning/policy.py:110-125` | Confirmed, with a precision issue (EVIDENCE-11) |
| 36 | `QuizAttempt.independent` defaults to `True` (ARCH §5.4; EM R1 C1) | `learning/models.py:139` | Confirmed |
| 37 | `course_study` frames `agent_notes` "as evidence" (ARCH §5.2) | `capabilities/course_study/capability.py:208-214` | Confirmed |
| 38 | N6 `UNIQUE(key, slot_at)` :86, `n6_one_active_run` :91, `max_notices_per_day` :106, grace `slot_due` (EM P1, P2, P6) | `occurrence_schema.py:80-106`; `occurrence_policy.py:62-66`; `occurrence_store.py:1076-1077` | Confirmed |
| 39 | `TurnEventJournal` referenced only by `coordination/__init__.py` and one test (BR-D3) | grep across `deeptutor/` and `tests/` | Confirmed |
| 40 | Delta: 43 commits, 141 files +6796/−636, backend and scripts 8 files +575/−43 (BR §0, §2) | `git log` / `git diff --stat e796dd1 d5c45ac` | Confirmed exactly |
| 41 | `fence_ineligible` blocks reviews when the learner loses membership, workspace or account (ARCH §6.6, §14; FS §8.4) | `study_review_ledger.py:853-874`; `app/study_review.py:344-363, 379-387, 484-495` | **Partly false**, see EVIDENCE-1 |

Named files and functions to extend all exist at the stated paths with the stated responsibilities: `StudyReviewLedger`, `StudyReviewService._run`/`_work`, `PracticeStore.review`/`state`/`read_due_mistakes`/`read_study_review_question`, `NativeResponsibilityAccess.current`/`current_account`, `compose_enabled_tools`, `_compose_enabled_tools`, `CronService._run_job`, `StudyReviewInboxPage`, `GuidedReviewPage.tsx`, `PracticeSession.tsx` (fieldset/legend at :276-277), `guidedProjection` (`api.ts:118-130`), and the `/commands/{command_id}` receipt route (`study_reviews.py:482`). Every test file the plan names for extension exists.

### 1.2 Tests run

Each backend run used its own home: `cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest <files> -q -p no:cacheprovider`.

| Suite | Result | Claim it checks |
| --- | --- | --- |
| `tests/responsibility/test_study_review_guidance.py` | 13 passed | EM §3.2; BR-B1, BR-L2 (8 functions, 13 cases, 444 lines) |
| `tests/api/test_continue.py` | 6 passed | ARCH §0.1 Continue "R8: 6 passed" |
| `tests/api/test_practice.py` | 26 passed | FS F12: 13 + 6 + 26 = **45**, matching the claim |
| `tests/services/cron/test_cron_service.py` | 17 passed | EM §3.2; BR-E1 |
| `tests/responsibility/test_handoff_access.py -k token_free` | 7 passed (6 deselected) | BR-A1 negative test (tagged [test-exists]; see EVIDENCE-7) |
| `tests/api/test_learning_offers.py tests/services/test_learning_offer_store.py tests/app/test_learning_offer_signals.py` | 24 passed | ARCH §0.1 "24 tests passed [test-run R5]" for Study Suggestions |
| `tests/app/test_waiting_turn_recovery.py tests/app/test_blocked_session_reclaims_itself.py tests/runtime/coordination/test_journal_recovery.py` | 13 passed | ARCH §17.6; FS X7 and AC-47 "13 passed" |
| `tests/responsibility/test_study_review_execution.py tests/responsibility/test_study_review_ledger.py` | 43 passed | Baseline for FS T3, T4 and T7 |
| `cd web && timeout 300 npx vitest run tests/guided-review.spec.tsx tests/study-review.spec.tsx` | 23 passed | FS F12 "23 passed" |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` | ARCH §8.8; EM §3.2 |
| `lint-imports` | 5 kept, 0 broken | FS X6 (the tool is installed) |

### 1.3 Study spot-checks (EVIDENCE_MATRIX rows against SPEC text)

| Row | SPEC section checked | Result |
| --- | --- | --- |
| P1 (AU) | `aionui/backend §AION-03` steps 1–2: `(job_id, scheduled_at)` unique, 60 s lease, 20 s renewal | Match |
| P1 (OU) | `openduet/backend §DUET-ROUTINE`: offer before clock CAS, key routine plus minute, over 10 min late advances | Match |
| P1 (SB) | `superbot/backend §SB-05` | Ordering matches; crash-skip and DST double-fire are labelled **Inferred** in the SPEC (EVIDENCE-8) |
| P2 | `§AION-03` "Desktop resumes": marks missed, advances without running | Match |
| P3 | `opendots/backend §DOTS-02`: repetition from successful completion; failure does not schedule the next repeat | Match |
| P6 | `§DUET-ROUTINE` "Source-backed failure window": a retried leased firing can create a different run row | Match |
| P8 | `§DOTS-02` failure table: stale leases interrupted, no automatic re-execution | Match |
| P9 | `openfuse/backend §Review and connector contracts`: hash binds data, connection, target and ETag; 30 min expiry; `outcome_unknown` | Match |
| P14 | `superbot/frontend` SB-FE-004 plus screenshot `handoff-screen-unavailable.png` (viewed: Take over enabled, "Screens are off on this server") | Match; but SB has a local "Give back" (EVIDENCE-8) |
| P18 | `§DUET-BRIEF`: claim per channel and date, model fallback triage, no Chat open means no brief | Match |
| P20 | `§DUET-DELIVERY` (running → unknown, reauthorize) and `openfuse §Notifications` (task-done key, attempt-keyed error) | Match |
| P27 | `openfuse/backend §Identity and HTTP contract`: HMAC with 15-minute expiry; console link includes input | Match |
| ARCH §4.3 quotes | `§AION-03` "cannot prove exactly-once effect or restore a model's execution point"; `opendots §Evaluation` separate commit points | Match |

**Evidence-level check.** The L1/L2/L3 vocabulary is defined once in each document and used consistently. Packaged audits and fixture passes are held at L2 (BR-J2), and screenshots at L1 or fixture L2 (EM §4). The only conflation I found is the Coworker row (EVIDENCE-6).

---

## 2. Findings (most severe first)

### EVIDENCE-1 — major — `fence_ineligible` fences only pilot-membership changes, not account or workspace loss; the S1 revocation oracle misses account-level revocation

- **Doc and location.** ARCHITECTURE.md §6.6 row "Learner loses pilot membership, workspace or account"; §14 row "The learner loses access (pilot membership removed, account disabled, workspace archived)"; §12.4 Revocation oracle; §12.3 "Any write after revocation or membership removal". FIRST_SLICE.md §8.4 row 2 ("Account disabled, learner preset, learning policy, workspace deleted … Reviews: Same [existing `fence_ineligible`]"); §8.6 loop step `suppress_notices_for_profile(members, active, enabled)`; AC-8.
- **Problem.** The documents state that losing an account or workspace fences queued and working reviews through `fence_ineligible` within one poll. The code does not do that:
  - `fence_ineligible(eligible)` blocks only revisions whose `(owner, workspace)` is missing from the profile member set. It never consults native access.
  - For a disabled account, an applied learning policy or an archived workspace, the member is still in `eligible`. `claim()` therefore inserts a new `study_review_attempts` row and increments `attempts`. Only afterwards does `_work` hit `AccessError` inside `_current → access.current_account` and finish the revision `blocked/access_changed`.
  - Queued items of such an account are not fenced at all until claimed, one at a time.
  - The S1 notice-suppression step in §8.6 also takes only profile members, so account-level loss suppresses notices only through the 60 s native sweep, if at all.
  - The result is that existing behaviour already produces ledger writes after account revocation. Yet the §12.3 threshold ("any write after revocation … > 0 → stop the slice") and the §12.4 oracle are specified only for pilot-file removal (AC-8), so the gap would pass L2 unseen.
- **Evidence.**
  - `services/responsibility/study_review_ledger.py:853-874`: the `NOT EXISTS (… json_each(eligible) …)` filter only.
  - `app/study_review.py:355-363`: `eligible` is built from `profile.members` alone; `claim(eligible, …)`.
  - `study_review_ledger.py:669-711`: `claim` checks only membership in `eligible`, then inserts the attempt.
  - `app/study_review.py:379-387`: `_current` uses `current_account`. `:484-495`: `AccessError` → `finish(state="blocked", reason="access_changed")`.
  - `app/container.py:197-233`: `current_account` denies disabled, learner-preset, learning-policy, unknown-workspace and archived-on-write accounts.
- **Recommended fix.**
  - Correct the three ARCH rows and FS §8.4 row 2 to say what actually happens: claim, then block on the first access recheck.
  - Choose one of two changes. Either add an explicit S1 step that rechecks `access.current_account(member…)` per member each poll and removes definite denials from `eligible` before `fence_ineligible`, `claim` and notice suppression. Or state that writes after an account-level revocation are expected, and narrow the §12.3 threshold accordingly.
  - Extend AC-8 and the §12.4 oracle to cover account disabled, learning policy applied, workspace archived and workspace deleted, not only pilot-file removal.

### EVIDENCE-2 — major — ARCHITECTURE.md misstates Practice `version` semantics, and its native-check design relies on the misstatement; FIRST_SLICE's correction is not carried back

- **Doc and location.** ARCHITECTURE.md §5.3 revision table (Practice entry row); §7.5 idempotency table ("Native check operation"); §7.8 SD-1 (`outcome row pending(… entry_id, entry_version)` and `review(entry_id, native_request_id, entry_version, …)`); §13.4 `entry_version INTEGER NOT NULL` with no audit-only note. FIRST_SLICE.md §1.5 F1 and §14 Q1 (blocking).
- **Problem.** ARCH §5.3 says "`version` changes when the question, options or key change (`practice/storage.py:58-85`)". That is only half the rule. The Practice scheduler also increments `version` on every review, and `review()` refuses a mismatched version.
  - ARCH's SD-1 pins `entry_version` at tx1 and replays the same payload on reconciliation. §7.5 declares a changed payload or conflict "recorded as `refused/conflict`, never retried with a new key".
  - Under the architecture as written, a native Practice review that happens between tx1 and reconciliation (or before the check, AC-5) turns a learner's accepted check into a permanent refusal.
  - FIRST_SLICE identified this (F1) and resolved it: the content digest decides staleness, and the version is read immediately before each write. But it parks the fix as a blocking architect question. ARCH, which is labelled "Reviewed draft — awaiting owner approval", still carries the contradiction an owner would approve.
- **Evidence.**
  - `services/practice/scheduler.py:59`: `"version": int(state.get("version", 0)) + 1`.
  - `services/practice/storage.py:373-376`: `if state["version"] != version: raise ReviewConflict(...)`.
  - `storage.py:58-85`: the content-edit trigger is a second increment path, not the only one.
- **Recommended fix.** Amend ARCH §5.3 (both increment paths), §7.5, SD-1 and §13.4 to match the FS F1 and Q1 resolution: the content digest decides staleness, the version is read at write time, and `entry_version` is kept for audit only. Then close Q1 instead of leaving it blocking.

### EVIDENCE-3 — minor — "Practice forces `again`" misattributes the rule; Practice refuses instead

- **Doc and location.** ARCHITECTURE.md §7.8 SD-1 note ("Practice re-checks objective answers and forces again if incorrect"); §17.3 journey step 7 ("Practice re-checks the answer: incorrect forces `again`, and correct records `good`"). FIRST_SLICE.md §2.3 V3 ("Rating is forced to `again` (the Practice rule at `storage.py:381-382`)").
- **Problem.** Practice never chooses a rating. With an incorrect objective answer and any rating other than `again`, it raises `ValueError` (the HTTP route maps that to 422). The caller must compute the rating. FS T2's `objective_rating` and FS §8.1's `ValueError` row are correct, so the plan works. But the narrative text tells an implementer the opposite, and a port that passed the learner's rating would get `refused/native_conflict`, shown as "this question changed".
- **Evidence.** `services/practice/storage.py:379-382`: `correct = None if self_report else check_answer(...)`; `if correct is False and rating != "again": raise ValueError(...)`. `api/routers/practice.py:259-260`: `ValueError` → 422.
- **Recommended fix.** Reword the three places to: "the port derives `again` or `good` from Practice's own `check_answer`; Practice re-checks and refuses a mismatched rating".

### EVIDENCE-4 — minor — Existing readers of `practice_review_events` are not accounted for

- **Doc and location.** FIRST_SLICE.md §4.1 (`storage.py` row), §6.5, §1.5 F3. ARCHITECTURE.md §11.2 Practice row ("Practice history labels a check").
- **Problem.** S1 writes guided-check events into `practice_review_events`. Two existing projections already read that table, and the plan does not mention either:
  - Practice analytics counts every event as a "review".
  - The notebook queue projection surfaces the latest event's `answer` and `rating` as `last_answer` and `last_rating`.

  A guided check would be counted and shown exactly like a native review, with no origin. The plan's only provenance surface is the new `state().last_review` caption. An implementer must decide on their own whether analytics should count check events or label them.
- **Evidence.** `services/practice/analytics.py:36-39` (`JOIN practice_review_events e`). `services/session/sqlite_store.py:4497-4503` (`last_answer`, `last_rating` subqueries). Only `storage.py` is listed as changed.
- **Recommended fix.** List both readers in FS §4.1 and §6.5 and record a decision: count with an origin breakdown, or exclude. Add an acceptance case such as "analytics after a check".

### EVIDENCE-5 — minor — The S2 blocker-widening premise cites a constraint that does not exist

- **Doc and location.** ARCHITECTURE.md §7.3 parent-mapping table ("today the CHECK allows only `execution_unavailable`, `ledger.py:293`"); §13.4 S2 sketch ("blocker CHECK widened").
- **Problem.** `ledger.py:293` is the CHECK on `planning_intents.reason`. `responsibilities.blocker` has no CHECK. The restriction lives in lifecycle code and in the `Reason` model type, so the S2 migration step targets a non-existent constraint and misses where the change really has to happen.
- **Evidence.** `services/responsibility/ledger.py:266` (`blocker TEXT,` unconstrained); `:291-293` (`planning_intents … reason TEXT NOT NULL CHECK(reason='execution_unavailable')`); `lifecycle.py:157, 271`; `models.py:209, 356`.
- **Recommended fix.** Re-cite: the blocker values are constrained in `lifecycle.py` and `models.py`. Widen those, and add a CHECK in the new level if one is wanted.

### EVIDENCE-6 — minor — The Coworker row claims L3, and BR-E7 says "cron itself is live", with no L3 evidence cited

- **Doc and location.** ARCHITECTURE.md §0.1 row "Coworker panel — L1–L3". BRANCH_RECONCILIATION.md BR-E7 evidence column ("L1 (affordance); cron itself is live").
- **Problem.** The cited evidence is `[code]` and `[synthetic-run R3 V4, R5 §2b]`, and no observation in a deployed topology is named. Showing a range up to L3 in the headline capability table conflates levels, which the programme convention (ARCH §0.1, §0.2 item 8) forbids. By contrast, the "Attended tutoring" row correctly says "L3 by deployment, not re-qualified here".
- **Evidence.** ARCH §0.1 row text; BR-E7 citations (`CompanionConversation.tsx:272-279`, `tools/cron_tool.py:75-110`, commit `7d8defb`).
- **Recommended fix.** State L1 for the panel notice and L2 (synthetic) for the cron re-arm. Either cite a deployed observation of a cron job firing, or write "live-capable, not qualified here".

### EVIDENCE-7 — minor — Stale `[test-exists]` tags where the test has been run

- **Doc and location.** BRANCH_RECONCILIATION.md BR-A1 evidence column (`test_token_free_recheck_applies_every_slice1_predicate_except_token[learner_preset/learning_policy]` [test-exists]).
- **Problem.** R7 §2.1 and ARCH §1.1 say [test-exists] is superseded wherever the test was run. This suite passed in R5's handoff runs, and I ran it again.
- **Evidence.** `pytest tests/responsibility/test_handoff_access.py -k token_free` gave 7 passed, including the `learner_preset` and `learning_policy` cases.
- **Recommended fix.** Retag as [test-run]. Keep [test-exists] only where nobody ran the test, for example the opt-in `test_study_review_live.py` in BR-B10.

### EVIDENCE-8 — minor — Two study-derived statements are stronger than the SPEC

- **Doc and location.** EVIDENCE_MATRIX.md P1 "execution and failure semantics" plus the [upstream-verified] evidence class; P14 "No handback exists".
- **Problem.**
  - **P1.** The row states Superbot's crash-skip and DST double-fire as verified facts. The Superbot backend SPEC labels both **Inferred**. R2-U7 confirmed only the call ordering (`routine_ran()` before the insert).
  - **P14.** The SPEC shows Superbot's Take over toggling to a local "Give back". OpenFuse has no handback. The unqualified "No handback exists" in a row that mixes OD, SB and OF reads as covering all three.
- **Evidence.** `studies/…/superbot/backend/SPEC.md` §SB-05 ("**Inferred.** A crash after the timestamp write and before insertion can skip that occurrence … A repeated local minute during a clock change can correspond to distinct epoch buckets"). `superbot/frontend/SPEC.md` line 60 ("Clicking Take over hides the pointer shield, changes the control to Give back … The action stays local to the UI").
- **Recommended fix.** P1: tag the SB consequences `[study-source, inferred]` and keep [upstream-verified] for the ordering only. P14: write "OF: no handback; SB: a UI-only Give back with no server record".

### EVIDENCE-9 — minor — Barrier and age-band statements are incomplete

- **Doc and location.** ARCHITECTURE.md §17.4 ("a student expansion needs only the adapter barrier opened"). ARCHITECTURE.md §5.6 and FIRST_SLICE.md §5.6 (`age_band` includes `'16-17'`). FIRST_SLICE.md §12.4 ("Age band from the learning policy").
- **Problem.**
  - Both pilot schemas also require `adult_confirmed: Literal[True]` per member. FS §12.1 lists this, but ARCH §17.4 says the adapter is the only barrier.
  - The entitlement `age_band` allows `16-17`, but learning policies only carry `6-8`, `9-12` and `13-15`, so FS §12.4 names a source that cannot produce `16-17`. Guardian links also require a `learner`-preset account. An implementer must invent the 16–17 provenance.
- **Evidence.** `app/study_review.py:98`; `app/learning_offers.py:143-144`; `multi_user/grants.py:24` (`LEARNING_AGE_BANDS = {"6-8", "9-12", "13-15"}`); `multi_user/guardians.py:89-91`.
- **Recommended fix.** Add the pilot-schema barrier to ARCH §17.4. Either drop `16-17` from the S1 DDL or name where that band is recorded (an OD-4 sub-question).

### EVIDENCE-10 — minor — The `pinned_completion` adapter is declared `cancel: confirmed`, but the code has no cancel path

- **Doc and location.** ARCHITECTURE.md §8.3 (`pinned_completion` … "cancel `confirmed` via `known_ended`"); §7.6 item 2.
- **Problem.** An owner cancel moves the revision to `stopping`. The in-flight provider call is not cancelled: the worker waits for it to return or for the 65 s `asyncio.timeout`.
  - `known_ended` is set to `True` only when the call returns.
  - On a timeout or any exception it stays `False`, and `finish(stop_confirmed=known_ended)` records the stop as unconfirmed.
  - Nothing confirms that "the HTTP client confirmed the connection closed".

  In the §8.2 vocabulary this is `requested_only` with completion observed. FS Q9 (restart does not confirm a stop) already reasons this way.
- **Evidence.** `app/study_review.py:395-399` (`asyncio.timeout(_PROVIDER_SECONDS)`); `:437-439, 458-462` (`known_ended` toggles around the await); `:484-512` (`stop_confirmed=known_ended`).
- **Recommended fix.** Declare `cancel: requested_only` for `pinned_completion`, or define `confirmed` as "the call returned before the lease lapsed" and drop the HTTP-close wording.

### EVIDENCE-11 — minor — Imprecise stage claim for linked retention evidence

- **Doc and location.** ARCHITECTURE.md §5.4, third bullet ("`learning_stage` reports at most `practiced_not_demonstrated`").
- **Problem.** With `hints_used=True`, linked evidence yields `practiced_with_help`. The policy ranks that above `practiced_not_demonstrated`.
  - The claim is safe today only because `_apply_linked_retention` maps every source to `assessment_type` `quiz` or `review`.
  - `learning_stage` returns `independently_demonstrated` for evidence with `assessment_type == "qualitative"`, a correct result and no hints.
  - The section does not name that dependency, which is what an S2 writer (OD-18) must preserve.
- **Evidence.** `learning/policy.py:116-123`; `learning/assessment.py:327` (`assessment_type="quiz" if … else "review"`).
- **Recommended fix.** Say "at most `practiced_with_help`, and never `independently_demonstrated`, because linked evidence is written as `quiz` or `review`, never `qualitative` (`assessment.py:327`)", and add that as an OD-18 conformance check.

### EVIDENCE-12 — minor — Citation drift

- **Doc and location.**
  - ARCHITECTURE.md §17.1 S1-B row.
  - ARCHITECTURE.md §0.1 Computer row and EVIDENCE_MATRIX.md P14.
  - ARCHITECTURE.md §7.4 Fencing row.
  - FIRST_SLICE.md §10.1 Practice entries row.
- **Problem.**
  1. "The offer's `open` action returns the native href (`learning_offer_store.py:385-497`)": the store's `act()` returns a status. The href is built in `app/learning_offers.py:276-281` (`learning_source_href`, :415).
  2. "Linux NOT RUN (`computer_runtime.py:17-19`)": those lines define a Windows-only runtime identity. The NOT RUN statement comes from IS:150, so the tag should be [doc] for that half.
  3. `_active` is cited at `:715-722`; it is at `study_review_ledger.py:713-721`.
  4. `initialize_practice (storage.py:26)` is at `:24`.
- **Evidence.** As listed.
- **Recommended fix.** Re-cite.

---

## 3. What held up (for the record)

- **BRANCH_RECONCILIATION.md.** Every verdict I checked (A1–A3, B2–B12, C2, C3, C5, C8, D1, D3, D4, E1, E4–E7, F1, G1–G4, K1, L1, L2) matches the code at the cited lines, as do the commit and diff statistics.
- **Test counts.** Every count the documents use as a baseline reproduced exactly: 45, 23, 24, 13, 13, 17, 6 and "Architecture boundaries: OK".
- **FIRST_SLICE.md §1.5.** F1–F11 are accurate code facts. F1, F6, F7 and F11 are real defects or traps that the architecture had missed.
- **Study rows.** Eleven of the twelve spot-checks match the SPEC text. The P1 SB and P14 qualifications are in EVIDENCE-8.
