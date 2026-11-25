# Goldfish review: learning semantics, privacy and minors, UX and accessibility, handoff coverage

| Field | Value |
| --- | --- |
| Reviewer | Independent goldfish reviewer, fresh context, no authorship stake |
| Date | 2026-11-25 |
| Documents reviewed | [ARCHITECTURE.md](../ARCHITECTURE.md) (1771 lines), [FIRST_SLICE.md](../FIRST_SLICE.md) (1162 lines), [EVIDENCE_MATRIX.md](../EVIDENCE_MATRIX.md) (254 lines), [BRANCH_RECONCILIATION.md](../BRANCH_RECONCILIATION.md) (168 lines), all read in full |
| Code revision | `d5c45ac` on `work`; code identical to `b63d235` |
| Lens | (1) learning semantics: independent versus assisted evidence, evidence categories, whether S1 produces a trustworthy later unaided outcome; (2) age, consent, guardian and teacher access; (3) UI: narrow screen, keyboard, `aria-live`, stale actions, interrupted connectivity, saved decision versus temporary presence; (4) line-by-line coverage of the handoff |

## Verdict

**Approve with changes. The two blockers must be fixed before owner approval (OD-20).**

The architecture is unusually careful about owners, provenance and stale state. The first slice is concrete enough to build. It reuses guided review instead of duplicating it, and its reliability mechanics (receipts, deterministic native request IDs, crash cuts) are sound. Two problems break the guarantees the documents claim under this lens:

- **LEARNING-1.** S1's central learning claim does not hold by the architecture's own definition. A Practice-bound check is stored with `aid = 'none'`, which a CHECK constraint enforces, and is labelled "no hints available". During the check, the same item's reference answer and explanation are still available on the review result page, in the download and in the learner's own question notebook.
- **LEARNING-2.** The S3 access model lets a teacher see the results of a learner's private guided checks. S1 moves those results into Practice, and S3 then gives teachers Practice fields. This contradicts the documents' own rule that private learner work never becomes visible to a teacher by being moved.

Both blockers can be fixed inside the documents without a different architecture. Ten major and four minor findings follow. The coverage checklist in §3 shows that every handoff deliverable is present at least in part. Nine items are partial, and each one maps to a finding.

## 1. Method

### 1.1 What I opened

- The four documents under review, end to end.
- The handoff `research/research/aven/personal-agent-architecture-claude-handoff.md`, all 72 lines, line by line for §3.
- Research files as supporting evidence: R4 section headings and §1.1, §1.4, §6 (cross-workspace and cross-course aggregation, objective identity); R6 §4a items 15 and 16 and the UX D-2…D-16 row (D-13 "ages 16–17 and unknown age" is open); R3 section headings.
- Code at HEAD, read to verify consequential claims:
  - `deeptutor/app/study_review_learning_source.py:36-53`: the Practice pin's source passages include `"Reference answer: …"` and `"Explanation: …"`.
  - `web/features/study-review/StudyReviewResultPage.tsx:21-26, 39, 84-100`: citation buttons open a dialog that renders `citation.quote` and a link to the source conversation.
  - `deeptutor/api/routers/study_reviews.py:482-503` (`recover_command`), `:279-304` (`_disposition`), `:690-697` (the download writes citation quotes), `:704`.
  - `deeptutor/api/routers/question_notebook.py:48-59` (`NotebookEntryItem.correct_answer`) and `:442` (`GET /entries/{entry_id}`); `web/components/space/question-bank/QuestionCard.tsx:326, 402` renders the answer.
  - `deeptutor/services/practice/storage.py:334-400` (`review()`: `self_report`, replay comparison, the again rule, scheduling).
  - `deeptutor/multi_user/grants.py:23-26`: `LEARNING_AGE_BANDS = {"6-8","9-12","13-15"}`, with no 16–17 band.
  - `deeptutor/multi_user/learner_profile.py:9, 19-22`: an optional `age` field from 3 to 120.
  - `deeptutor/multi_user/guardians.py:19`: the four guardian permissions.
  - `deeptutor/app/study_review.py:98` (`adult_confirmed: Literal[True]`) and `deeptutor/app/learning_offers.py:44, 144`.
- `tests/responsibility/test_study_review_guidance.py`, test names (lines 172–396).
- The other existing review (`REVIEW-systems-correctness.md`) exists, but I did not use it, to keep this review independent.

### 1.2 What I ran

| Command | Result |
| --- | --- |
| `cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest tests/responsibility/test_study_review_guidance.py -q -p no:cacheprovider` | `13 passed in 2.36s` [test-run]. This confirms the baseline guided-review behaviour the docs build on, including `test_one_question_can_repeat_and_inactive_pilot_is_read_only`. |
| `cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest tests/api/test_practice.py -q -p no:cacheprovider` | `26 passed in 2.31s` [test-run]. This is the Practice baseline FIRST_SLICE F12 relies on. |
| `grep` over `deeptutor/` and `web/` for the evidence above | As cited per finding [code] |

I wrote nothing outside `spec/egm/personal-learning-agent/reviews/`. I read no `.env`, `data/` or key files.

## 2. Findings, ordered by severity

### LEARNING-1 (blocker): a Practice-bound check is recorded as unaided while the reference stays available during the attempt

- **Doc and location.** FIRST_SLICE §6.3 "Detail and download", §5.1 (`study_review_check_outcomes.aid … CHECK(aid = 'none')`), §5.4, §2.2 row 9, AC-45. ARCHITECTURE §5.4 (second bullet), §11.2 (Practice row), §17.2, §17.3 step 8, OD-3. EVIDENCE_MATRIX §2, disposition of R1 C1.
- **Problem.** ARCHITECTURE §5.4 states the rule: "A check counts as unaided only if the server can show that no hint, reveal or reference was available between the start of the attempt and its submission." S1 then records every Practice-bound check with `aid = 'none'` (enforced by CHECK) and `exposure = 'reviewed_reference'`, and labels it in Practice as "no hints available". Yet FIRST_SLICE §6.3 says "The practice binding hides nothing", so the reference remains available throughout the check in three ways:
  1. The review result page opens source passages that contain the item's reference answer and explanation.
  2. The Markdown download contains the same quotes, and a downloaded copy persists offline.
  3. The learner's own question notebook returns `correct_answer` for the same entry at any time.

  The server therefore cannot show what the rule requires. The `exposure` field describes exposure *before* the attempt, 12 h earlier. It does not cover *availability during* the attempt, which is exactly what `aid` claims to cover. EVIDENCE_MATRIX R1 C1 cites S1 as the remedy for the "retry after the reference is visible" counterexample, so the remedy carries the hazard it is meant to remove.

  A related overclaim is in ARCHITECTURE §17.1, which says S1 closes R4's "not unaided" defect. For the private binding that is not true either: FIRST_SLICE Q16 keeps a one-question private review's check equal to the question already practised with its reference visible, and a chat-sourced review keeps its "open conversation" link (`StudyReviewResultPage.tsx:100`).
- **Evidence.**
  - `deeptutor/app/study_review_learning_source.py:36-53`: `_reference_passages` appends `"Reference answer: …"` and `"Explanation: …"` to the pinned passages.
  - `web/features/study-review/StudyReviewResultPage.tsx:98-99` renders `citation.quote`.
  - `deeptutor/api/routers/study_reviews.py:690-697`: the download writes `"{label} {number}: {quote}"`.
  - `deeptutor/api/routers/question_notebook.py:48-59, 442`: `GET /entries/{entry_id}` returns `correct_answer`, rendered at `QuestionCard.tsx:402`.
  - FIRST_SLICE §6.3: "The practice binding hides nothing: its check is the native entry, and that question's reference is part of the pinned source".
  - FIRST_SLICE §5.4 `"aid": "none"`; FIRST_SLICE Q16; BRANCH_RECONCILIATION BR-B3 (the same defect, verdict refuted, for today's private check).
- **Recommended fix.**
  1. **Mandatory: honest semantics.** Replace the single `aid = 'none'` value with values that separate what the check view offered from what the server can verify, for example `aid ∈ {none_offered}` together with `reference_access ∈ {retrievable, withheld}`. Record `retrievable` for every S1 check. Change the Practice caption and AC-45 to "Check after guided review · no hints offered in the check · 12 h after review". Restate OD-3 so it no longer calls the attempt "unaided".
  2. **Recommended: strengthen the check.** While a Practice-bound check is `scheduled` or `due`, apply the held-back rule to the Practice binding as well. The result page and download would omit the passages that contain the item's reference and explanation, and the generated answers that restate it. Add an acceptance case for this. Notebook access cannot be closed without changing the native owner, so `reference_access` stays `retrievable` even with this change.
  3. Correct the ARCHITECTURE §17.1 and §17.2 claims for the private binding, and label one-question private checks "repeat of a practised question".

### LEARNING-2 (blocker): S3 lets teachers see results of a learner's private guided checks, which S1 moves into Practice

- **Doc and location.** ARCHITECTURE §13.3 (matrix rows "Private learner evidence" and "Private learner work", plus the closing rule), OD-10, OD-3, §17.5 S3 row; FIRST_SLICE §5.4 (`last_review` with `origin`).
- **Problem.** The matrix gives a teacher **no** access to private learner work: offers, study reviews, guided progress and outcome links. It gives a teacher "R for permitted fields of rostered students" on Mastery and Practice evidence. OD-10 lists those permitted fields as "stage, due counts, **last check result**".

  S1 writes the result of a private, learner-initiated guided check into Practice, and Practice `state()` exposes `last_review.origin.kind = guided_check` with its delay. Under S3, a teacher therefore learns that the student ran a private AVEN study review, when it ran and how the check went. That is exactly what the closing rule of §13.3 forbids: "private learner work never becomes visible to a teacher by being moved: it is *shared* only through an explicit exact action". The guardian `view_reports` summary row has the same leak. OD-3's stated consequence ("The learner sees the event, labelled, in Practice history") does not mention that S3 makes the event visible to others. The learner consented to a private review and to an in-app reminder, not to a teacher-visible record.
- **Evidence.** ARCHITECTURE §13.3 rows 1–2 and the closing rule; OD-10 (`last check result`); FIRST_SLICE §5.4, `state()` → `last_review` with `origin` (`kind`, `aid`, `delay_s`); §6.5.
- **Recommended fix.**
  - Define the teacher and guardian projections over Practice to exclude events that carry an `origin`, and the scheduling effects of those events. Alternatively, require an explicit learner share (an exact action) before they become visible.
  - Remove "last check result" from OD-10 or define it as native-only.
  - Add a case to the S3 scenario F cross-user denial matrix: "teacher of a rostered student cannot observe any field derived from a guided-check event".
  - Record this consequence in OD-3 so the product owner approves it knowingly.

### LEARNING-3 (major): S1's "adult" eligibility rests on an operator boolean, and 16–17-year-old or unknown-age standard accounts pass every check

- **Doc and location.** FIRST_SLICE §1.3, §2.1, §12.1; ARCHITECTURE §0.3, §17.4, OD-4; BRANCH_RECONCILIATION BR-A3.
- **Problem.** S1 is scoped to "adult pilot members", but nothing on the server establishes adulthood:
  - The adapter barrier denies only `preset == "learner"` or a `learning_policy`.
  - Learning policies exist only for age bands 6–8, 9–12 and 13–15.
  - The only other gate is the operator-typed `adult_confirmed: true`.

  A 16–17-year-old, or an account of unknown age, on a `standard` preset and listed by an operator, receives native Practice writes, due notices and model-generated reviews. OD-4 says "Unknown age is treated as a minor", but S1 treats unknown age as adult. D-13 ("ages 16–17 and unknown age") is still open (R6 UX row). S1 also widens what such an account receives compared with today, because it adds native writes and notices.
- **Evidence.** `deeptutor/multi_user/grants.py:24` (`LEARNING_AGE_BANDS = {"6-8","9-12","13-15"}`); `deeptutor/app/study_review.py:98`; `deeptutor/app/learning_offers.py:44, 144`; `deeptutor/multi_user/learner_profile.py:19-22` (an `age` field the design never consults); BR-A3 "No age check or guardian-consent record links to membership"; R6 line 84 (D-13 open).
- **Recommended fix.**
  - Add D-13 (at least the pilot-scoped part) to the G1 entry criteria.
  - In S1, refuse membership server-side when `learner_profile.age < 18`, or when the account appears as the learner side of any `guardians.json` relationship.
  - Record the operator attestation procedure in E9.
  - Add a negative acceptance case: a standard-preset account with a profile age of 16, listed with `adult_confirmed`, is refused.

### LEARNING-4 (major): the entitlement and consent model is under-specified, and the student expansion is not provably reversible

- **Doc and location.** ARCHITECTURE §5.6, §17.4; FIRST_SLICE §5.6, §12.2–§12.5, T10, AC-37.
- **Problem.** The seam is well fenced while it is off. The model it prepares, however, leaves design decisions to the implementer, and it cannot show that an expansion is reversible:
  - **(a) Whose consent.** `grantor_role` may be `institution_admin`, but `consent_record_id` is "the guardian consent record", and the FIRST_SLICE §12.4 consent record requires a guardian identity. Nothing says whose consent applies when an institution grants, or what happens when the guardian and the institution disagree.
  - **(b) Grantor loses authority.** Validation happens only at issue. An entitlement stays live after the grantor loses the guardian relationship or `manage_restrictions`. No rule re-checks the grantor at use, and no test covers it.
  - **(c) Age band.** `age_band` is copied into the entitlement with no precedence over `learning_policy.age_band`. The `16-17` band cannot be represented in grants at all, so accounts aged 16–17 have no learning policy and are not behind the barrier the entitlement is meant to open.
  - **(d) Reversibility.** The revocation oracle proves that writes stop. It does not say what happens to records created under the entitlement when consent is withdrawn: reviews (up to 30 days), outcome links (180 days, OD-5) and Practice events ("never deleted by AVEN", FIRST_SLICE §5.7).
  - **(e) Negative matrix gaps.** It omits three cases: a teacher cannot issue; a guardian of a different learner cannot issue; an entitlement whose grantor's guardian link is removed is denied.
- **Evidence.** ARCHITECTURE §5.6 (the `Entitlement` fields, including the `consent_record_id` comment "the guardian consent record"); FIRST_SLICE §12.2 (issue-time validation only), §12.4, §5.7 (Practice events row); `grants.py:24`; `guardians.py:19`.
- **Recommended fix.**
  - Specify the consent source per grantor role, and the conflict rule.
  - Re-check grantor authority on every `EntitlementReader.current` call, or revoke on any guardian or role change.
  - Make the learning policy the single source of the age band.
  - Specify what consent withdrawal does to data, separately from what revocation does to new work: delete or retain outcome links and reviews, and label or keep Practice events. Add an oracle for it.
  - Extend the negative matrix with the three missing cases.

### LEARNING-5 (major): learner agency for minors is not designed

- **Doc and location.** ARCHITECTURE §13.3 (student column "Policies, entitlements, consent records: R what applies to self"), §11.1, §17.4; FIRST_SLICE §12. Handoff line 21: "preserve agency for the learner within those boundaries".
- **Problem.** Every control in the student path belongs to the guardian or institution: issue, revoke, report. The design gives a student no way to decline, pause or stop a work kind a guardian enabled, and no way to see what the guardian report shows about them. The eight questions in §11.1 do not include "who allowed this, and can I turn it off?".
- **Evidence.** The ARCHITECTURE §13.3 student column, and §17.4 steps 1–6, which contain no learner control. The only learner controls in FIRST_SLICE §7 are for adult members.
- **Recommended fix.**
  - Define student-held controls that can only narrow a grant, never widen it: decline, pause, or stop reminders per work kind.
  - Let the student see the guardian report.
  - Add a ninth §11.1 question, "Who allowed this?", rendered from the entitlement and consent record.
  - Add an S3 acceptance case: a student pause stops new work under a live entitlement, and the student cannot widen it.

### LEARNING-6 (major): retention and "later unaided performance" are not measurable as defined

- **Doc and location.** ARCHITECTURE §12.1 ("Later unaided performance", "Retention"), §13.1 (`later_native_review → measured`), §17.1 (S1-B comparison arm); FIRST_SLICE §9.3, Q13.
- **Problem.** §12.1 defines later unaided performance as "the next native Practice review of the same entry after the check, recorded by the Practice owner without AVEN involvement". Neither "unaided" nor "without AVEN involvement" can be established:
  1. The notebook shows the answer at any time (LEARNING-1).
  2. After a check rated `good` reschedules the entry, the next due date can itself produce a new offer (offers scan Practice due mistakes). The "next native review" can therefore follow another AVEN review of the same entry.
  3. The S1-B arm (learners who choose "Open in Practice") is self-selected, and holdout members get no checks, so their outcomes are at different delays and are not comparable.
  4. FIRST_SLICE's operator summary computes none of this (Q13 defers offer-side and comparison-arm measures).
- **Evidence.** ARCHITECTURE §12.1, §13.1; FIRST_SLICE §9.3 (the Outcomes group has no next-native-review measure), Q13; R4 §2 row (b) (offers read Practice due mistakes); `practice/storage.py:378-400` (scheduling on every review).
- **Recommended fix.**
  - Rename the measure "next native review outcome".
  - Define it precisely: the first `origin IS NULL` Practice event for the entry after the check, excluding cases where any study review of that entry was admitted in between.
  - Report it delay-matched against holdout and open-in-Practice cohorts, descriptively only.
  - Either add it to the operator summary or name the analysis plan that produces it before G3.

### LEARNING-7 (major): the learner view would classify exposure-primed check events as settled assessment

- **Doc and location.** ARCHITECTURE §5.2 (precedence item 3, "Practice re-checked objective answers"), §5.3 (Practice revision row), §5.4.
- **Problem.** The learner view's category rules do not consult the Practice event's `origin`. An S1 objective check is a delayed retrieval of the exact item reviewed 12 h earlier, with the reference retrievable (LEARNING-1). It would enter the S2 learner view, and the S3 teacher and guardian projections, as `settled_assessment`, which is the same category as an independent Practice re-check. Prose check ratings are given *after* the reference is shown (FIRST_SLICE V2). They are correctly flagged `self_report` in Practice, but the §11.2 and AC-45 caption "no hints available" is applied to them too.
- **Evidence.** ARCHITECTURE §5.2 item 3; FIRST_SLICE §2.3 V2, §5.4 (`last_review.origin`), AC-45.
- **Recommended fix.**
  - Add an origin-keyed category rule: `origin.kind = guided_check` and objective maps to a qualified category, for example `settled_assessment` with qualifier `delayed_retrieval_after_review`, or `activity`. It is never "independent".
  - Prose check ratings map to `self_report`.
  - Add a conformance test on `LearnerViewReader.read`.
  - Use a distinct caption for prose checks.

### LEARNING-8 (major): S2 Mastery-bound checks leave the item source and the grader unspecified

- **Doc and location.** ARCHITECTURE OD-18, §5.4 (third bullet), §17.5 S2 row.
- **Problem.** OD-18 routes "a Mastery objective check" through `record_assessment` with trusted linkage, which writes `LearningEvidence` and reschedules the objective. A Mastery-sourced review pins the objective name and only optionally an evidence question (`_mastery_reference`). In the common case, the only check item available is model-generated, and the only grader is the learner or a model. The design does not forbid model-generated or model-graded items from reaching `record_assessment`, which would let model content reschedule settled Mastery state. BR-B13 already shows that SRS consumes assisted evidence.
- **Evidence.** ARCHITECTURE OD-18; `deeptutor/app/study_review_learning_source.py:62-91` (the objective passage and the optional linked question); BRANCH_RECONCILIATION BR-B13.
- **Recommended fix.** Make OD-18 require a native item with deterministic grading: trusted linkage to a native question ID, graded by `check_answer`. Forbid generated or model-graded items from calling `record_assessment`. Objectives without such an item keep the private binding. Add a negative conformance test.

### LEARNING-9 (major): ARCHITECTURE and FIRST_SLICE disagree on a required first-release behaviour and on the first-slice decision, and three blocking questions are still open

- **Doc and location.** ARCHITECTURE §14 ("The learner moves workspace"), §6.4, §7.5, §13.4, §17.3, SD-1; FIRST_SLICE §1.4, §5.1 (`study_review_notice_daily`), §6.2, §14 (Q1, Q3, Q5, Q6, Q11). Handoff lines 66 and 72.
- **Problem.**
  - ARCHITECTURE §14 promises "Inbox shows '1 due check in Workspace A', with a link that switches workspace" and a new test. FIRST_SLICE defers that (Q11, §1.4), and `GET /notices` lists only the current workspace.
  - The daily cap is a unique index on `(owner_id, available_day)` across workspaces. A notice released in workspace A therefore suppresses workspace B's notice as `cap`, while B's Inbox shows nothing. The learner gets no notice for B and no hint that A has one.
  - ARCHITECTURE still passes `entry_version` to Practice (§7.5, SD-1) and binds the check "at scheduling" (§17.3). It also describes "Not now" as "defer to the next window" (§6.4) and acknowledges the notice in tx2 (SD-1). FIRST_SLICE contradicts all four (Q1, Q3, Q5, Q6).
  - FIRST_SLICE marks Q1–Q3 **blocking** and unanswered. The handoff's "present a clear decision on the first slice and its acceptance evidence" is therefore only partly met.
- **Evidence.** ARCHITECTURE §14 row 3; FIRST_SLICE §5.1 (`CREATE UNIQUE INDEX study_review_notice_daily ON study_review_notices(owner_id, available_day)`), §6.2 (`GET /notices`: "current account **and workspace**"), §14 Q1–Q3 ("Blocking? Yes").
- **Recommended fix.**
  - Fold the FIRST_SLICE answers into ARCHITECTURE §6.4, §7.5, §13.4, §17.3 and SD-1.
  - Correct the §14 workspace row to S1's actual behaviour.
  - Either make the cap per `(owner, workspace)` or ship a cross-workspace count with no content.
  - Get the architect's answers to Q1–Q3 recorded before OD-20.

### LEARNING-10 (major): the data-ownership matrix has no age, consent or sensitivity dimension

- **Doc and location.** ARCHITECTURE §13.3; FIRST_SLICE §12.4; ARCHITECTURE §17.4 step 4. Handoff line 21: "Account for age and consent policy in eligibility and data access".
- **Problem.**
  - **(a) Accommodations.** A teacher may read "accommodations relevant to class work". Accommodations are disability- or health-adjacent, and no consent or minimisation rule applies to them.
  - **(b) Adult learners.** Teacher read access to "permitted fields of rostered students" applies to adult learners in a class too, with no consent rule.
  - **(c) Guardian report.** The guardian row "R summary" of private learner evidence conflicts with "a guardian report … with no learner content" (FIRST_SLICE §12.4; ARCHITECTURE §17.4 step 4).
  - **(d) Institution admin.** "R aggregates and audit" on work records implies per-learner audit reads, with no small-cell rule for institution admins. Only the operator summary suppresses cells under 5.
  - **(e) Live sessions.** No row covers live session watch (S6): who may watch a minor's browser session.
  - **(f) Ages 16–17.** OD-4's 16–17 rule covers only "audience beyond self" for actions, not data access.
- **Evidence.** The ARCHITECTURE §13.3 rows and legend; FIRST_SLICE §12.4 (the "Model profile and guardian report" row).
- **Recommended fix.**
  - Add an age band × role × record-class rule, with consent provenance per cell, for minors, ages 16–17 and adults in institutions.
  - Make accommodations teacher-visible only with an explicit learner or guardian share.
  - Reconcile the guardian report definition.
  - State a disclosure rule (small-cell suppression) for institution aggregates.
  - Add a live-session-watch row.

### LEARNING-11 (major): cross-workspace and cross-course aggregation, and objective identity, are asserted as a seam with no interface

- **Doc and location.** ARCHITECTURE §2.3 (offer store row: "Cross-workspace aggregation through the learner view"), §5.3 (`LearnerViewReader.read(account_id, workspace_id, purpose)` and the objective fingerprint row), OD-14. Handoff line 43.
- **Problem.** The handoff asks the design to clarify gaps in cross-workspace and cross-course aggregation and in topic and objective identity. R4 found that none exists ("No objective identity exists across paths, topics or courses"). The architecture names the learner view as the place for aggregation, but its only reader is single-workspace, and its objective identity is per path `(name.casefold(), type)`. It does not decide whether aggregation is supported, for which purposes, under what consent, or how the same concept in two courses is joined. An implementer would have to decide all of this.
- **Evidence.** ARCHITECTURE §5.3 code sketch (line 382: one `workspace_id` argument); R4 §1.1 (line 73), §6 "Cross-workspace / cross-course aggregation" (lines 379–384).
- **Recommended fix.** Either state explicitly that aggregation is unsupported through slice N, and record that as an owner decision, or define `read_many(account_id, workspace_ids, purpose)` with a purpose allow-list and consent. In both cases, state the objective-identity policy across paths and courses.

### LEARNING-12 (major): Coworker journeys do not show the entitlement and data scope, and one handoff example is not mapped

- **Doc and location.** ARCHITECTURE §11.1, §17.5 (S4–S6 user outcomes). Handoff line 23.
- **Problem.** The handoff requires "Maps from the research must become AVEN learning journeys, with the learner's task, entitlement and data scope visible". §11.1 shows the workspace, but not the grant or entitlement under which work runs, or the data scope a specialist or browser session may reach. The S4–S6 outcomes do not say what the learner sees about scope. The handoff example "organizing an authorized workspace" does not appear in any slice. "Preparing a draft note" maps only loosely to the S2 "save to notebook".
- **Evidence.** ARCHITECTURE §11.1 (eight questions, none about entitlement or scope); §17.5 table.
- **Recommended fix.** Add "Under which permission, and what can it read?" to §11.1, rendered from the authority envelope or entitlement and the egress allow-list. Map the workspace-organisation example to S4 or S6, with its scope and approvals.

### LEARNING-13 (minor): UI gaps in stale-action focus, the confidence scale, reminder reversibility, the hours preference and offline recovery

- **Doc and location.** FIRST_SLICE §2.5, §2.2 row 7, §7, §8.3; ARCHITECTURE §6.4, §11.5.
- **Problem.**
  - **(a) Focus.** When a 409 replaces the stale control, the design does not say where focus goes or what is announced. A keyboard or screen-reader user loses their place.
  - **(b) Confidence.** The "How sure are you? 1–4" chips have no verbal anchors or accessible names.
  - **(c) Reminders.** "Stop reminders for this check" cannot be re-enabled (409), whereas offers have `undo`. An accidental tap is permanent.
  - **(d) Hours.** The hours window is set per check, using the device zone (FIRST_SLICE §7). ARCHITECTURE §6.4 describes a learner-level window. Whether the window is a saved preference or temporary is ambiguous.
  - **(e) Offline recovery.** It depends on `GET /commands/{id}`, which today projects the review through `_disposition` and `live_revisions`. Its response for `guided:*` and `notice:*` receipts is unspecified, and after retirement it returns 404, which the client renders as "Not saved yet. Submit again?".
- **Evidence.** `deeptutor/api/routers/study_reviews.py:482-503, 279-304`; FIRST_SLICE §7 (the stop row: "Cannot be re-enabled"), §8.3 (the offline row).
- **Recommended fix.**
  - Specify focus on the replacement status heading, plus a polite announcement.
  - Label the confidence scale ("Guessing" … "Certain").
  - Allow re-enabling a reminder while the check is `scheduled`.
  - Decide whether the window is a saved per-learner preference, with a per-check override.
  - Specify the recovery response for guided and notice receipts, with a distinct "review no longer available" state.

### LEARNING-14 (minor): the control-interval rule for unaided evidence is necessary but not sufficient

- **Doc and location.** ARCHITECTURE §9.4 (closing paragraph); EVIDENCE_MATRIX §2, R2 C4.
- **Problem.** "Learning evidence from that interval counts as unaided only if the agent provably did not act, which the interval establishes." The interval proves only that the agent did not act. A human in control of a browser or desktop session has the web and the session's materials available. As written, the sentence reads as if the interval established unaided evidence.
- **Evidence.** ARCHITECTURE §9.4 last paragraph.
- **Recommended fix.** State that the interval is a precondition, and that unaided status additionally needs the attempt surface's own aid and reference controls (§5.4).

### LEARNING-15 (minor): the erasure scope leaves out pre-upgrade copies and backups, and the log pseudonym is guessable

- **Doc and location.** FIRST_SLICE §5.2 step 3, §5.7, §8.6, §9.1 (`owner_hash`); ARCHITECTURE §12.7, OD-5.
- **Problem.** The 60 s erasure sweep covers live rows only. The `.pre-v3-*` copy (kept up to 30 days) and the weekly cold copies of `study-reviews-v1.sqlite3` and `chat_history.db` keep a deleted account's records, and nothing says a restore re-applies erasure. `owner_hash` is the first 16 hex characters of an unkeyed SHA-256 of a low-entropy account ID, so it is linkable and guessable.
- **Evidence.** FIRST_SLICE §5.7 (rows "Any row of a deleted account" and "Pre-upgrade copy"); §9.1, closing line.
- **Recommended fix.** State the retention of copies and backups in OD-5. Re-run the erasure sweep after any restore. Use a keyed HMAC for `owner_hash`.

### LEARNING-16 (minor): domain 2 does not show invalidation of queued standing-request work

- **Doc and location.** ARCHITECTURE §6.6. Handoff line 54: "Show how a source change or later learning outcome invalidates previously queued work."
- **Problem.** The §6.6 table covers offers, reviews and checks, but not queued standing-request occurrences (S2). The design does not say what happens to a queued occurrence when the learner has already practised natively, or when the source is withdrawn, before the occurrence runs.
- **Evidence.** ARCHITECTURE §6.6: no standing-request column; §6.2 row "Standing request slot (S2)".
- **Recommended fix.** Add a standing-request column, for example: the precondition is rechecked at admission, `suppressed/superseded_by_native` or `suppressed/stale` is recorded, and no model is consumed.

## 3. Handoff coverage checklist

Status: **P** present, **Pa** partial, **M** missing. Every Pa or M row maps to a finding.

| Handoff line | Deliverable | Status | Where | Finding |
| --- | --- | --- | --- | --- |
| 7 | Pin the handoff commit and the analysed code revision | P | ARCHITECTURE header; EVIDENCE_MATRIX and BRANCH_RECONCILIATION headers | |
| 13 | Compare b63d235 with the audit base | P | BRANCH_RECONCILIATION §2 | |
| 15 | Reconcile audit, branch, pilot and closed-evaluation mismatches | P | BRANCH_RECONCILIATION §1 (A–L) | |
| 15 | Recheck the learner-preset and learning-policy gate | P | BR-A1–A3; ARCHITECTURE §17.4; FIRST_SLICE §12.1 | LEARNING-3 (adult side) |
| 15 | Recheck the guided-review outcome write path | P | BR-B2; ARCHITECTURE §17.2 | |
| 15 | Which deployment topologies run the pilots | P | BR-C1–C10; ARCHITECTURE §12.5 | |
| 15 | Keep affordance, controlled receiver and live capability distinct | P | ARCHITECTURE §0.1 (L1–L3); EVIDENCE_MATRIX §0.2 | |
| 21 | Student: resume, review a due misconception, later unaided attempt | Pa | ARCHITECTURE §17.3 and FIRST_SLICE §2 (the "unaided" claim fails) | LEARNING-1, LEARNING-6 |
| 21 | Independent learner: source-linked brief or course monitor, return from another device | P (later slices) | ARCHITECTURE §17.5 S4 and S5 | |
| 21 | Teacher: differentiated activities, chooses what to share, sees only permitted evidence | Pa | ARCHITECTURE §10.3 Example 1, OD-10, §13.3 | LEARNING-2, LEARNING-10 |
| 21 | Private learner work, teacher work, shared resources, institution access explicit | P | ARCHITECTURE §13.3 | LEARNING-2 |
| 21 | Age and consent in eligibility **and data access** | Pa | ARCHITECTURE §5.6, §17.4, OD-4 (eligibility only) | LEARNING-3, LEARNING-4, LEARNING-10 |
| 21 | Preserve learner agency within those boundaries | Pa | Adult controls only (FIRST_SLICE §7) | LEARNING-5 |
| 23 | Delegate to a specialist, remote worker, inspect, take over, return, stop, reopen | P | ARCHITECTURE §9.4, §17.5 S4–S6 | |
| 23 | Journeys show task, entitlement and data scope; the examples are mapped | Pa | ARCHITECTURE §11.1; "organize an authorized workspace" is unmapped | LEARNING-12 |
| 23 | Sensitive actions keep their own authorization and review | P | ARCHITECTURE §10.2 | |
| 27 | Read every study, Superbot with its layers, the screenshots, upstream references, gaps | P | R1, R2; EVIDENCE_MATRIX §0.3, §3.3, §4 (the matrix editor relies on R2's screenshot viewing) | |
| 37 | Evidence matrix with section, upstream, journey, owner, semantics, AVEN gap, decision, trade-off | P | EVIDENCE_MATRIX §1 (P1–P29) | |
| 37 | At least one counterexample | P | EVIDENCE_MATRIX §2 (12 counterexamples) | LEARNING-1 (R1 C1's remedy) |
| 41 | Reconstruct startup, auth, workspace, admission, model, tools, leases, journals, branching, replay, orphan recovery, shutdown | P (in research) | R3 §1–§4; summarised in ARCHITECTURE §0.1 and §2.1 | |
| 41 | Name the source and durability of every state used | P | ARCHITECTURE §2.1, §5.1, §13.4 | |
| 43 | Learning evidence path in both directions | P | R4 §1–§3; ARCHITECTURE §5 | |
| 43 | Gaps: cross-workspace and cross-course aggregation, topic and objective identity | Pa | ARCHITECTURE §2.3, §5.3 | LEARNING-11 |
| 43 | Gaps: stale evidence, source withdrawal, teacher assignments, self-reported preferences | P | ARCHITECTURE §5.2, §5.3, §5.5, §6.6 | |
| 43 | Keep facts, inference, activity, settled assessment and model summary distinct | Pa | ARCHITECTURE §5.2–§5.4 (check events are misclassified) | LEARNING-7 |
| 45 | Map the work path; check the replay, cron, Partner, projection and fixture claims | P | R5; BR-D, BR-E, BR-F, BR-J | |
| 49 | Two or three designs, six criteria, recommendation, conditions that change it | P | ARCHITECTURE §4 | |
| 49 | Minimum durable boundaries now, and seams | P | ARCHITECTURE §2.3 | |
| 53 | Domain 1: identity, context, learner evidence | P | ARCHITECTURE §5 | LEARNING-7, LEARNING-11 |
| 54 | Domain 2: proactivity | Pa | ARCHITECTURE §6 (no queued standing-request invalidation) | LEARNING-16 |
| 55 | Domain 3: orchestration, sequence diagrams, transactions | P | ARCHITECTURE §7 | |
| 56 | Domain 4: harness | P | ARCHITECTURE §8 | |
| 57 | Domain 5: placement, enrollment, takeover, cleanup | P | ARCHITECTURE §9 | LEARNING-14 |
| 58 | Domain 6: read, draft, stage, apply; three worked examples; verification table | P | ARCHITECTURE §10 | |
| 59 | Domain 7: journeys, surface map, narrow screen, keyboard, status, stale actions, connectivity, saved versus temporary | P | ARCHITECTURE §11; FIRST_SLICE §2.5 | LEARNING-13 |
| 60 | Domain 8: measures, shadow, thresholds, SLOs and oracles, profiles, monitoring, rollback, backup, gates | P | ARCHITECTURE §12 | LEARNING-6, LEARNING-15 |
| 64 | Primary proposal linking the matrix, reconciliation, implementation plan and acceptance cases; opening | P | ARCHITECTURE header and §0; FIRST_SLICE §10, §13 | |
| 66 | Current and target system maps | P | ARCHITECTURE §2.1, §2.2 | |
| 66 | Lifecycle of an initiative and of an exact action | P | ARCHITECTURE §13.1, §13.2 | |
| 66 | Account, workspace and data-ownership matrix | P | ARCHITECTURE §13.3 | LEARNING-2, LEARNING-10 |
| 66 | Work, attempt and receipt schema sketch with constraints | P | ARCHITECTURE §13.4; FIRST_SLICE §5 | |
| 66 | Six first-release behaviours | Pa | ARCHITECTURE §14 (the workspace row contradicts FIRST_SLICE) | LEARNING-9 |
| 66 | Migration and rollback for turns, memory, jobs and user data | P | ARCHITECTURE §15; FIRST_SLICE §5.3, §11 | |
| 66 | Decisions needing product, privacy, security, platform or teacher owners, with evidence | P | ARCHITECTURE §16 (OD-1–OD-20) | |
| 68 | First slice: journey, entry and exit, components, schema and API, controls, observability, fixtures, negative and recovery tests, rollback | P | FIRST_SLICE §2–§13 | |
| 68 | Compare native signal → later unaided outcome with the alternatives | P | ARCHITECTURE §17.1 | LEARNING-1 |
| 68 | Recheck what guided review already delivers | P | ARCHITECTURE §17.2 | |
| 68 | One student barrier and a proof of authorized expansion | Pa | ARCHITECTURE §17.4; FIRST_SLICE §12 (consent, revocation and data disposition under-specified) | LEARNING-4 |
| 70 | Later slices: dependency, outcome, authority, burden, proof; reach to host, connectors, specialist, browser, takeover, cross-device | P | ARCHITECTURE §17.5 | LEARNING-8 (S2) |
| 70 | Attended tutoring stays usable | P | ARCHITECTURE §15.1, §17.6 | |
| 70 | Legacy behaviour: repair, adapter or retire, with switch evidence | P | ARCHITECTURE §15.3 | |
| 72 | Clear decision on the first slice and its acceptance evidence | Pa | FIRST_SLICE §14 (Q1–Q3 blocking and open) | LEARNING-9 |
| 72 | Exact revisions and verification evidence | P | Document headers; EVIDENCE_MATRIX §3.2 | |

No deliverable is entirely missing.

## 4. What holds up under this lens

These are listed so that the fixes do not disturb them.

- Model-generated questions never become native evidence in S1. The check item is the native entry, and generated questions are practice only.
- Prose checks are flagged `self_report` in Practice.
- `read_native_reviews_since` excludes origin-bearing events, so supersession is not self-referential.
- Notices carry no title or source cue, and offer consent is kept separate from notice consent.
- The entitlement seam is provably inert in S1: no product caller passes `work_kind`, and AC-37's static assertion checks this.
- Learner content is excluded from logs, and operator aggregates suppress small cells.
- The narrow-screen, keyboard and live-region specifications are concrete and testable (AC-13, AC-46).
