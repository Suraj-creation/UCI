# R4: Learning evidence path at HEAD

Investigator brief R4 for the personal learning agent architecture. Scope: the learning evidence path in both directions, guided review, the learner-preset and learning-policy gate, gaps, teacher surfaces, and hooks for a first slice.

- **Code analysed:** `d5c45ac9847825fe6f66d95a0bcca4561b3591bd` on `work`. The code matches `b63d235` plus handoff documents only.
- **Audit base:** `e796dd104a07920a41fd212573d62e6f6730cd59`.
- **Date:** 2026-11-25.

**Evidence tags:**

| Tag | Meaning |
| --- | --- |
| [code] | Read in source at HEAD. |
| [test-run] | I ran the test and saw the result. |
| [test-exists] | The test exists but I did not run it. |
| [doc] | Stated only in a doc, spec or report. |
| [inference] | My reasoning. |
| [synthetic-run] | I ran a scratch probe against the real module at HEAD. Nothing in the repo was changed. |

**Levels of evidence.** This file keeps three levels apart:

1. A frontend affordance exists.
2. A controlled or fixture receiver passes.
3. A live capability works in a deployed topology.

No claim below goes beyond level 2 unless it is marked [doc] and quotes a recorded qualification run.

---

## 0. What changed since the audit

`git diff --stat e796dd1..HEAD` shows the following [code]:

- **Learning store unchanged.** No file under `deeptutor/learning/`, `deeptutor/reading/` or `deeptutor/knowledge/` changed. The native Mastery and Practice evidence model is exactly what the audit studied.
- **The only learning-path change is guided review.** Commit `0224654` ("feat(coworker): guide saved reviews and schedule unaided recall") added:
  - `deeptutor/services/responsibility/study_review_guidance.py` (new, 144 lines)
  - `study_review_ledger.py` changes (+180 lines: schema v2 and a guidance table)
  - `deeptutor/api/routers/study_reviews.py` (+145 lines: `/guided` endpoints)
  - `continue_targets.py` (+44 lines: guided Continue items)
  - `web/features/study-review/GuidedReviewPage.tsx` (new)
  - `web/tests/guided-review.spec.tsx`
  - `tests/responsibility/test_study_review_guidance.py` (427 lines)
  - additions to `web/tests/e2e/offer-review.audit.ts`
- **Follow-up commits.** `e1fada9` hides the assistant during guided review. `0943628` merges Coworker with guided review.
- **Other changes are outside this slice.** They cover Coworker, Responsibilities, history and the mobile UI.

---

## 1. Inbound: learning record types

### 1.1 Native Mastery: objectives, evidence, spaced repetition

**Store** [code]

- `LearningStore` lives in SQLite at `get_path_service().get_workspace_dir()/learning/<db>`, after the V2 migration (`deeptutor/learning/storage.py:400-413`).
- It is per account **and per content workspace**. `WorkspacePathService` sends feature stores to `<content_root>/.deeptutor/data`. Memory stays account-global (`deeptutor/services/workspace/context.py:104-140`).
- Tables (`storage.py:454-582`):
  - `mastery_paths`: `path_id` primary key, `state_json` holding the whole `LearningProgress` aggregate, `revision`, `owner_session_id`
  - `mastery_interactions`
  - `mastery_events`: a revisioned event log
  - `mastery_learning_evidence`: a projection of the aggregate, keyed by `(path_id, ordinal)`
  - `mastery_topic_meta`: `status` active or archived
  - `mastery_topic_sources`: has an `available` flag
  - `mastery_path_leases`
  - `reading_progress` and `reading_activities`
- **Revision field.** `mastery_paths.revision` is compare-and-swap, and `LearningProgress.version` mirrors it (`storage.py:719-724`, `models.py:700`).
- **Evidence ordinals are not stable identities.** The projection's ordinal is "deliberately stable within the aggregate and avoids inventing a second evidence identity". A shrunk history deletes the tail (`storage.py:726-801`) [code].

**Objective identity** [code]

- `KnowledgePoint.id` is unique only within a path. Its key is `(path_id, kp_id)`.
- When a revision rewrites the outline, `assign_objective_identities` (`service.py:241-300`) keeps an id only when the fingerprint `(name.casefold(), type)` matches uniquely. In "explicit" mode it keeps a caller id only when the fingerprint is unchanged. Otherwise it mints a new id.
- No objective identity exists across paths, topics or courses. The same concept in two paths gives two unrelated objectives.

**Evidence records.** All are embedded in `LearningProgress` (`models.py:122-238, 619-688`) [code]:

| Record | Key fields | Independence / assistance | Weighting |
| --- | --- | --- | --- |
| `QuizAttempt` | `question_id`, `knowledge_point_id`, `result`, `voided`, **`independent: bool = True`**, `visual_context` | `independent = not assistance_used and not visual_context.hints_used` (`service.py:620`). `assistance_used` is set when a source page shown to the learner overlaps the question's pages (`_apply_source_assistance`, `service.py:89-111`). | Mastery level uses **only independent, non-voided** attempts: `calculate_mastery` (`service.py:522-529`) → `compute_mastery`. |
| `LearningEvidence` | `evidence_id` (often `""`), `source` (`mastery_path`, `book`, `immersive_reading`, ...), `assessment_type` (`quiz`, `qualitative`, `review`), `result`, `quality`, **`hints_used`**, `confidence`, `session_id`, `turn_id` | `hints_used = max(visual hints, int(assistance_used))` (`service.py:638-640`). A correct answer with help has quality capped at 0.6 (`service.py:641-652`). | Drives SRS: `scheduler.schedule_review(state, kp_type, evidence)`. **Assisted evidence still advances the schedule**, at reduced quality (`scheduler.py:509-521` `_resolved_quality`). |
| `RepetitionState` | `next_review_at`, `last_scheduled_at`, `stability`, `difficulty`, `lapse_count`, `review_count` | n/a | Adaptive retention scheduler. `desired_retention` is set per path, 0.7–0.99 (`models.py:201-222, 678`). |
| `ReviewTask` (in `review_queue`) | `due_at`, `priority`, `forgetting_risk`, `reason`, `evidence_source`, `evidence_id` | n/a | Rebuilt by `build_review_queue` (`scheduler.py:404-438`). `evidence_id` is copied from the **latest appended** evidence. |
| `LearnerMasteryOverride` | `knowledge_point_id`, `note` | A learner claim, "never impersonates evidence" | `mastery_source()` returns `system` or `learner` (`policy.py:140-148`). It lets the route advance but does **not** touch `repetition_states` (`service.py:2267-2302`). |
| `DeferredObjective` | `kp_id`, `note` | A learner request | Never counts as mastered. It is excluded from offers (`learning_offer_signals.py:62`). |
| `qualitative_mastery[kp]` | bool | Set by `mastery_assess` through the semantic judge | `is_assessed_mastered` for CONCEPT and DESIGN (`policy.py:82-92`). |

**Evidence ids** [code]

- Native Mastery quiz evidence is written by `_record_quiz_evidence` (`service.py:668-690`) **with no `evidence_id`**, so it stays `""`.
- Qualitative evidence gets `uuid5("deeptutor:qualitative:{session}:{turn}:{kp}")` only when it has a session or turn (`service.py:2896-2925`).
- Linked evidence from Book or Reading uses the assessment `attempt_id` (`assessment.py:301-397`).
- Consequence [inference]: an offer or review pin derived from native Mastery quiz evidence carries `evidence_id=""`. That pins the *objective*, not a specific attempt.

**Derived stage** [code]

`policy.learning_stage` (`policy.py:110-137`) returns one of:

- `independently_demonstrated`
- `practiced_with_help`
- `practiced_not_demonstrated`
- `partially_explained`
- `teaching_record_unverified`
- `not_yet_covered`

Only the `mastery_status` tool payload exposes it to the model (`capabilities/mastery/tools.py:854-858`). Web never renders it. A grep of `web/` finds only `mastery_source` in `components/space/learning/ModuleOutline.tsx:27-44`.

**Writers** [code]

- Mastery tutoring tools: `mastery_quiz`, `mastery_grade` and `mastery_assess`, inside a turn that holds a `mastery_path_leases` row.
- Mastery HTTP routes:
  - `/topics/{path}/objectives/{kp}/override` (learner claim)
  - `/review-settings` (desired retention)
  - `/map`
  - `/skip-question`
  - `/redo`
  - `PATCH /progress` (`api/routers/mastery_path.py:456-1268`)
- Cross-surface linked assessments through `record_assessment` → `_apply_linked_retention`. These only reach an existing objective (`_is_trusted_linkage`, `assessment.py:281-298`). Callers are Book focus-check (`api/routers/book.py:1184`), which links only when the server re-grade equals the client claim (`book.py:1148-1151`), and Immersive Reading quiz (`reading_extensions.py:435`).
- Mastery quiz and qualitative results are also mirrored to the question bank: notebook entries plus `assessment_attempts`, through `record_assessment`. The mirror is **best effort**, with a 5 s timeout and only a logged warning on failure (`capabilities/mastery/tools.py:401-409, 452-460`).

### 1.2 Practice review receipts

**Store** [code]

- `PracticeStore` in `chat_history.db` of the content workspace (`path_service.py:134-135`).
- `practice_review_state`: keyed by `entry_id` = `notebook_entries.id`, with a **`version` integer**, `due_at`, `first_wrong_at`, `review_count`, `lapses`.
- `practice_review_events`: idempotent by `request_id`, storing `rating`, `answer`, `outcome_json` (`services/practice/storage.py:25-92`).
- SQL triggers create due state when a notebook entry is wrong. `version` increments when the question, options or key change (`storage.py:58-85`).

**Writer** [code]

- `POST /api/question-notebook/practice/questions/{id}/review` → `PracticeStore.review` (`api/routers/practice.py:243-260`, `storage.py:334-432`).
- The rating is learner-chosen: `again`, `hard`, `good` or `easy`. Objective answers are re-checked, and an incorrect one forces `again`. Prose questions use `self_report=True` with no server grade.
- **Practice keeps no assisted/independent flag** and **writes nothing to Mastery**. No `record_assessment` call exists in `practice.py`.
- `/check` returns correctness without recording anything (`practice.py:237-240`).

**Objective linkage** [code]

- A Practice mistake is treated as an objective only when a matching `assessment_attempts` row exists for the same entry, path and objective (`read_due_mistakes`, `storage.py:215-255`, `verified_objective`).

### 1.3 Reading sources and positions

- `reading_progress` keys on `material_id`, with latest and furthest locator and percentage plus `updated_at`. There is **no revision or version** [code].
- `reading_activities` keys on `activity_id` and stores `material_id`, `extension_id`, `action`, `locator`, `result_type`, with no content (`storage.py:562-582`).
- Writers [code]:
  - `api/routers/reading.py:96` → `record_reading_position`, which keeps the furthest position (`storage.py:1339-1416`)
  - `reading_extensions.py:132` → `record_reading_activity`
- Reader: `GET /api/mastery-paths/reading/records` (`mastery_path.py:498-503`) [code].
- Reading quizzes reach evidence only through `record_assessment` with `source="immersive_reading"`, `assessment_type="focus_check"` (`reading_extensions.py:420-450`) [code].
- **Reading is not an offer signal** (§2b).
- Assigned material for learning accounts goes through `learning_policy.reading.material_ids` (`multi_user/learning_access.py:117-131`) [code].

### 1.4 Courses, books, tasks, journal, memory, files, knowledge

| Record | Store / owner | Identity, revision | Category | Notes |
| --- | --- | --- | --- | --- |
| Course | `services/courses.py` JSON registry per account/workspace (`atomic_write_json`) | `course_id`. No revision found. | Learner intent plus **model summary** | `instructions` are learner-authored. `agent_notes`, capped at 4000 characters, are "the assistant's own accumulating read" (`courses.py:58-61, 150, 492-502`). Resources are references only (`courses.py:1-18, 43-51`) [code]. |
| Book | `deeptutor/book` storage. Book focus-check attempts. | `book_id`, `block_id`, `submission_id` | Activity plus assessment | Links to an objective only on a verified re-grade [code]. |
| Task Board | `services/task_board.py` SQLite, account-owned with workspace projections | Card id, `board_state.revision` (`task_board.py:74, 115, 151-152`) | Explicit intent | Not read by offers. Injected into turns per audit [doc]. |
| Learning journal | `services/learning_journal` atomic JSON at `workspace_root/learning_journal/journal.json`. Under a content workspace this is workspace-local (`path_service.py:302-307`, `context.py:104-121`). | `version: int = 1` schema only. No per-record revision. | **Model summary** (mission, session note, ADR-style records) | Written by `learning_journal_tools` (model) [doc: `spec/backend/services/learning_journal.md`] |
| Memory L1–L3 | `services/memory`, file-based under the **account** memory dir (`context.py:134-135`) | ULID footnote refs | L1 activity trace. L2/L3 **model summaries** with citations. L3 `preferences` slot is written only through `write_preference`. | [doc: `spec/backend/services/memory.md`] |
| Account learner profile | `users.json` record `learner_profile` (`multi_user/learner_profile.py`) | `schema_version: 1` | **Self-reported**, or set by an admin: `age`, `grade_level`, `curriculum`, `language`, `reading_level`, `explanation_style` | Self PUT `/api/auth/profile/learner-profile` (learner preset only) or admin PUT (`api/routers/auth.py:1569-1640`) [code] |
| Path learner intake | `LearningProgress.learner_profile` (`models.py:523-580`) | None (inside the path aggregate) | Self-reported intake. `teaching_preferences` are explicit. `teaching_observations` are "never an assessment". | Path-local [code] |
| Knowledge bases / files | KB manager, file library | `kb_name`, filename. Indexing-run journal. | Source material | For learning accounts, KB reads are limited to `_LEARNER_KB_READ_ROUTES` (`auth.py:643-656`). Turn payload forces `knowledge_bases=[]`, `enable_rag=False` (`learning_access.py:69-95`) [code]. |
| Topic sources | `mastery_topic_sources`: `source_id`, `kind`, `external_id`, `available` | Created at topic create/edit. `available` is a client-supplied field (`mastery_path.py:239, 286`), also set false by `topic_generation.py:189, 233` on grounding failure. | Curriculum provenance, "not proof of factual correctness" (`models.py:89-91`) | **No automatic revocation link** from a deleted KB, book or notebook to `available=0` [inference from grep; no writer found] |

---

## 2. Outbound: how each record leaves its owner

| Destination | Exact functions | Records consumed |
| --- | --- | --- |
| **(a) Chat turn context** | `TurnExecutor` (`services/session/turns/executor.py`) | **Journal:** `get_learning_journal_store().injection_markdown()` every turn except selection tutoring (`:584-589`).<br>**Memory L3:** `memory_store.read_l3_concat()` only when `memory_references` is set (`:579-580`).<br>**Learner profile:** `learner_profile.prompt_block` only for preset `learner`, framed as untrusted (`:603-610`; `learner_profile.py:38-49`).<br>**Course instructions:** `_course_conventions_block`, learner-authored (`_turn_runtime_shared.py:785-800`).<br>**Course `agent_notes`:** go into the course-study capability prompt labelled *"Your own earlier notes on this learner ... treat as evidence"* (`capabilities/course_study/capability.py:208-214`). **This frames a model summary as evidence** [code].<br>**Mastery turn:** `MasteryLoopPipeline.prepare_model_request` injects the verified lesson packet for `next_objective` (`capabilities/mastery/pipeline.py:79-216`). The `mastery_status` tool returns `next`, `map`, profile, `learning_stages` and visual requirements (`tools.py:840-870`).<br>**Learning-policy accounts:** `apply_learning_policy` blanks tools, KBs, RAG and web search (`learning_access.py:69-95`). |
| **(b) Suggestion / offer** | `LearningOfferService.evaluate_once` → `_evaluate` → `scan_signals` (`app/learning_offers.py:198-248`; `app/learning_offer_signals.py:49-148`) | Only **Mastery due `repetition_states`**, read through `LearningStore.read_due_review_snapshots` (read-only SQLite, `storage.py:1686-1742`), and **Practice due mistakes** through `PracticeStore.read_due_mistakes`. No model and no learning write [code]. Reading, journal, memory, courses, tasks and books are **not** signals. |
| **(c) Plan** | Mastery `policy.next_objective` (native route planner). Course syllabus units are planning markers. | The responsibility planner and U2 handoff **read no learning records**. A grep of `services/responsibility/` for `LearningStore` or `PracticeStore` finds nothing; only the study-review ledger names the kinds [code]. |
| **(d) Review** | `POST /api/study-reviews/offers/{offer_id}` → `_offer_pin` → `resolve_learning_review_source` (`api/routers/study_reviews.py:217-244, 368-400`; `app/study_review_learning_source.py:63-167`) | **Mastery:** objective name, plus the question, options, key and explanation only when the pinned `evidence_id` resolves to a linked `assessment_attempts` receipt (`_mastery_reference` `:63-93`).<br>**Practice:** notebook question, options, answer and explanation (`:96-113`).<br>**Chat:** selected settled messages (`study_review_source.py`). |
| **(e) Returned artifact** | Study review result: recap, 1–5 questions with answers and citations, worked example, checks. Shown in detail view and `GET /{id}/download` markdown (`study_reviews.py:664-727`). Guided projection (`study_review_guidance.py:85-110`). | Derived from the pinned source passages by a pinned model with no tools or chat history [doc audit §6; code `study_review.py:36-70` prompts]. |

---

## 3. Reverse trace: offer → owner → evidence revision → outcome → control

**Offer row** (`learning-offers-v1.sqlite3`, per content workspace, `learning_offers.py:171-175`; schema `learning_offer_store.py:31-59`) [code]:

- Stored fields: `id`, `kind`, `resource_id` (path_id or ""), `item_id` (kp_id or entry id), `revision`, `evidence_id`, `evidence_at`, `due_at`, `checked_at`, `status`, `reason`, `version`, `wake_at`.
- A `scope` row pins `(account, workspace, ddl_hash)` and is checked on every open (`learning_offer_store.py:201-229`).
- No titles or assessment text are stored. Titles are re-read live from the native source each time (`learning_offers.py:308-401`).

**Which "revision" is pinned?** [code]

- **Mastery:** `revision = sha256([task.due_at, state.last_scheduled_at])` (`learning_offer_signals.py:80`). This is a **schedule revision**, not `mastery_paths.revision`, not the objective fingerprint, and not the evidence ordinal. `evidence_id` is the latest appended evidence's id, often `""` (§1.1).
- **Practice:** `revision = sha256([effective_due_at, practice_review_state.version])` (`:109`). Evidence is `review:{review_count}` or `mistake:{first_wrong_at.hex()}`.
- Offer identity: `signal_id = sha256(account\0workspace\0kind\0resource\0item\0revision)[:32]` (`learning_offer_store.py:302-304`). A new schedule revision therefore makes a **new offer id**.

**When the evidence changes** [code]

- Any new graded review changes `last_scheduled_at` or `due_at`, so the old offer's `_current_signal` returns `None`. `_current_signal` (`learning_offers.py:404-412`) requires an exact `revision` match and, by default, an exact `evidence_id` match.
- The next scan moves the old offer to `suppressed/stale` (`learning_offer_store.py:322-325`), but only when that kind's scan was `checked`. `view()` already hides it (`learning_offers.py:351-353`).
- A renamed objective with an unchanged schedule keeps the same offer and shows the new name [inference from live title read].

**Source withdrawn** [code]

Mastery signals disappear when any of these holds:

- the path is archived (`topic_meta.status != active`)
- an objective's `topic_source_ids` is not a subset of the available topic sources
- the objective is deferred
- **any interaction is active or a `pending_question` is set on the path.** The whole path is excluded from `read_due_review_snapshots`; see the `NOT EXISTS ... mastery_interactions` clause (`storage.py:1700-1714`). A learner mid-question therefore sees that path's suggestions marked stale [inference].

Practice signals disappear when:

- the entry is resolved or voided
- the session is deleted

For a saved review, `projection_source` returns `None` when the re-resolved digest differs, and the review projects as `status:"withdrawn"`, `result:null` (`app/study_review.py:266-310`).

**Learner controls on the offer** [code] (`learning_offer_store.py:385-497`):

| Action | Effect | Scope |
| --- | --- | --- |
| `open` | `opened`; held forever for that signal id; returns the Mastery or Practice href | That signal |
| `snooze_hour`, `snooze_tomorrow` | `snoozed` with `wake_at` | That signal |
| `dismiss` | `dismissed`; held forever for that signal id (`_held` `:438-453`) | That signal. A new schedule revision produces a new offer. |
| `already_know` | `corrected` for **14 days** | Across revisions of the same `(kind, resource, item)` (`_correction` `:456-462`) |
| `wrong_topic` | `corrected` | Until evidence arrives that is genuinely newer (different `evidence_id` and later `evidence_at`) |
| `stop_kind` | Removes the source kind from preferences | Preferences |
| `undo` | Back to `proposed` | That signal |

**None of these writes to Mastery or Practice** [code; spec `api-learning-offers.md` agrees].

- `already_know` does not create a `LearnerMasteryOverride`.
- In the other direction, a Mastery override does not suppress offers, because `_mastery_signals` filters only `deferred_objectives` (`learning_offer_signals.py:57-64`).
- The two "I know this" claims live in two stores and are not reconciled [code + inference].

**Offer → review** [code]

- `_offer_pin` calls `offers.review_source` twice and resolves the learning source in between. That method is documented as "without changing its disposition" (`learning_offers.py:283-306`).
- The resulting pin is `{kind, resource_id, item_id, evidence_id, offer_id, offer_version, digest, source_title}` (`study_reviews.py:217-244`).
- The digest covers `[learning-review-v1, user.id, workspace, kind, resource, item, evidence_id] + passages` (`study_review_learning_source.py:152-161`).
- **The offer stays `available` after a review is admitted.** It is not consumed. Test `test_prepare_review_pins_the_exact_offer_without_consuming_it` [test-exists].
- Re-grading Practice later does not withdraw the review, because passages exclude schedule state. The e2e audit asserts this: "Schedule changes leave the pin intact" (`web/tests/e2e/offer-review.audit.ts:467-474`) [test-exists].
- Deleting the notebook entry withdraws it (`:476-488`) [test-exists].

**Outcome** [code]

- The trace ends at `study_review_guidance` rows (§4).
- No record links an offer, review or guided check back to a native Mastery or Practice outcome. Nothing records "this intervention preceded this later graded attempt."
- The `offer_id` and `offer_version` inside the review `source` JSON are the only link, and the ledger erases them at retention expiry (`retire_expired` blanks `source='{}'`, `study_review_ledger.py:876-907`).

---

## 4. Guided review end to end, and its outcome write path

**UI entry** [code]

1. A saved review result page shows **Start guided review** when `canWrite && result.questions.length > 0` (`web/features/study-review/StudyReviewResultPage.tsx:257`).
2. This links to `/responsibilities?study_review=<id>&revision=N&guided=1`, which mounts `GuidedReviewPage` (`web/features/responsibilities/ResponsibilitiesPage.tsx:708-711`).
3. Continue projects `guided: "in_progress" | "due"` items (`continue_targets.py:200-217`). Due checks sort first (`:324`). Titles and source titles are nulled for due checks (`:215-217`).

**HTTP** [code]

- `GET /api/study-reviews/{id}/guided?revision=N` and `POST` with `{revision, version, action, answer?}`.
- Actions are `help`, `reveal`, `answer`, `advance`, `check` (`study_reviews.py:117-157, 614-635`).
- `_guide` re-projects the exact revision and source before and after the ledger call. In the `due` phase it nulls title, source title, label and href (`:580-611`).
- `can_write = profile.active()`.

**State machine** (`study_review_guidance.py:21-144`) [code]

- **Question selection:** if the review has one question, practice uses it and the check repeats it. Otherwise practice uses `questions[:-1][:3]` and the check is the **last** question. With five questions, Q4 is never used (`:38-40`).
- **`question` phase:**
  - `help` → `used_help = True` and the worked example is shown as a hint.
  - `reveal` → `used_help = True`, answer `None`, moves to `comparison`.
  - `answer` → records the text and moves to `comparison`.
- **`comparison` → `advance`:** goes to the next question. After the last one it goes to `scheduled` with `due_at = now + 12 h`, but only if that is before `min(review expires_at, pilot ends_at)`. Otherwise it goes to `finished` with **no check** (`:122-130`).
- **`scheduled` → visible `due`** when `due_at <= now` (`:143-144`).
- **`check`:** stores `check_answer` and moves to `checked`. The projection then shows the reference.

**The outcome write path** [code + synthetic-run]

- `StudyReviewLedger.guided_action` (`study_review_ledger.py:572-631`) does one UPSERT into **`study_review_guidance`** in the deployment-level `study-reviews-v1.sqlite3`. The owner resolves this file under `qualify_storage(home)` and requires one worker, no reload and an admissible SQLite version (`owner.py:292-319`).
- Columns (`:145-157`): `(id, revision, version, phase, position, responses JSON[{answer, used_help, hint_requested}], due_at, check_answer, last_command, updated_at)`.
- Idempotency: the expected `version` plus a replay of the last command fingerprint. There is **no `study_review_receipts` row** for guided actions.
- **Nothing is graded.** The check answer is stored as free text. No correctness, self-rating or confidence is captured. `assisted` in the projection counts practice questions only, and the check carries no help flag.
- **Nothing reaches Mastery or Practice.** No import of `LearningService`, `PracticeStore.review` or `record_assessment` exists in `study_review_guidance.py`, `study_review_ledger.py` or the `_guide` handler.
- The e2e audit compares native Mastery and Practice records before and after guided practice and recall and expects them unchanged (`offer-review.audit.ts:151-173, 332-333, 438-439`) [test-exists]. Its qualification on Windows and Linux is recorded in `coworker-implementation-plan.md:168-174` [doc].
- **The outcome is ephemeral.** `retire_expired` runs `DELETE FROM study_review_guidance WHERE id=?` with `secure_delete` at review expiry (`:886-889`). Retention is `retention_days ≤ 30` (`app/study_review.py:111`).

Synthetic probe [synthetic-run], `scratchpad/r4_probe/guided_probe.py`, imports the real ledger with a temp database and a controlled clock:

- **Sequence:** help+answer Q1, answer Q2, reveal Q3, advance, then after 12 h+1 s submit a wrong check answer.
- **Projection:** `phase=checked, question=Q5, answer='wrong answer', reference=A5, answered=2, assisted=2`.
- **Row deltas:** `{'study_review_guidance': 1}`. No other table changed.
- **Stored responses:** `[{"answer":"x","hint_requested":true,"used_help":true},{"answer":"y",...,"used_help":false},{"answer":null,...,"used_help":true}]`.
- **After retention expiry:** 0 guidance rows.
- **Pilot ending within 1 h:** phase `finished`, `due_at=None`, so no check is scheduled.

**Does the check count as independent or unaided evidence?**

- No native store counts it [code].
- Even as a private signal, it is **not verified to be unaided** [code + inference]:
  1. The result page lists every question, the held-back check question included, with click-to-reveal answers (`StudyReviewResultPage.tsx:29-39, 95`). The download includes answers too. Nothing records whether the learner revealed it.
  2. With a one-question brief, the check repeats the question whose reference the learner already saw in `comparison` 12 h earlier.
  3. The questions are model-generated from the pinned source. They are not native Mastery items, so a check cannot be mapped to an objective's grade semantics.

The spec calls the result "private self-comparison evidence" (`spec/backend/api-responsibilities.md:47`). The learner sees their answer next to the reference, but no self-judgment is stored.

**What guided review already covers, so a slice should not duplicate it** [code]:

- exact-revision guided practice
- recording help and reveal
- a delayed check in the 12 h window, cross-device and versioned
- a Continue projection that hides cues
- re-checking source withdrawal on every read and write
- a phone-first UI with focus management
- a read-only mode once the pilot is inactive
- web unit spec `web/tests/guided-review.spec.tsx` [test-exists]
- backend `tests/responsibility/test_study_review_guidance.py` (8 tests) [test-exists]

---

## 5. The learner-preset and learning-policy gate

**Where it lives** [code]

- `deeptutor/multi_user/grants.py:197-219`, `learner_grant`, sets the default policy:
  - `age_band:"9-12"`
  - `locked_persona:"teacher"`
  - `allowed_capabilities:["chat","immersive_reading"]`
  - `allowed_surfaces:["chat","reading"]`
  - `reading:{allow_upload:false, material_ids:[], extensions:[]}`
  - no tools, MCP, CLI apps or exec
- Validation (`grants.py:23-26, 360-385`):
  - `LEARNING_CAPABILITIES = {"chat","immersive_reading"}`
  - `LEARNING_AGE_BANDS = {"6-8","9-12","13-15"}`
  - `LEARNING_SURFACES = {"books","chat","reading"}`
- `multi_user/learning_access.py:15-160` resolves the policy (preset `learner` falls back to `learner_grant`) and provides:
  - `apply_learning_policy` (turn payload)
  - `assert_learning_surface` (HTTP, through `require_learning_surface`, `api/routers/auth.py:743-776`)
  - `assert_learning_material`
  - `allowed_reading_extensions`

**What it gates** [code]

- **Turn capability:** `request_preparer.py:397-403` raises when the capability is not allowed. The **Mastery tutoring capability `mastery_path`** (`capabilities/mastery/capability.py:59`) **cannot be granted**, because it is not in `LEARNING_CAPABILITIES`.
- **HTTP surfaces:**
  - `/api/mastery-paths`, `/api/question-notebook` (Practice), `/api/continue` and `/api/task-board` map to `chat`.
  - `/api/reading` and `/api/courses` map to `reading`.
  - `/api/books` maps to `books`.
  - Everything else is denied (`auth.py:680-726`).
- **Reading extensions:** default `[]`. No quiz, so no Reading focus-check evidence.
- **Turn tools, KB, RAG and web search:** forced off.

**Who is eligible for which tier, and how a student gets there** [code]:

| Tier | How | Gate |
| --- | --- | --- |
| Learning account (child) | Admin sets preset `learner`, or a guardian with `manage_restrictions` PUTs `/api/multi-user/learners/{id}/restrictions`. That seeds `learner_grant` and flips the preset (`api/routers/multi_user.py:658-748`). | Age bands 6–15 only. A guardian can change `age_band`, `allowed_surfaces`, `allow_upload` and `extensions`, but **not `allowed_capabilities`** (payload `:109-129`). |
| Study Suggestions pilot | Operator JSON `data/system/aven/learning-offers-pilot.json` with a member `(account_id, workspace_id, adult_confirmed:true)` (`app/learning_offers.py:39-152`) | `adult_confirmed` must be true for all members (`:144`). The phase is shadow, holdout or visible by hash (`:61-71`). |
| Private Study Review / guided review | Operator JSON `study-review-pilot.json` with a member `adult_confirmed: Literal[True]`, `profile_id`, `model_id` (`app/study_review.py:95-125`) | Writes require `profile.active()`. Reads continue read-only after the pilot ends. |
| Both pilots | `NativeResponsibilityAccess.current`, `current_account` (`app/container.py:76-148, 190-213`) | **Denies `preset == "learner"` or any non-null `learning_policy`** (`:124-125, 206-207`). Also requires `AUTH_ENABLED and not POCKETBASE_ENABLED and AUTH_SECRET` (`:44-47`) and rejects device credentials (`dcid`, `dcs`). |

**Defaults** [code]

- Offer preferences start disabled, revision 0, both sources, 00:00–24:00 UTC, all weekdays, cap 2 (`learning_offer_store.py:67-104`).
- A visible phase needs fresh visible consent. Shadow consent alone does not enable visible (`_preferences`, `:115-128`).

**Student eligibility barriers** (concrete, [code]):

1. **Access adapter.** Any account under the learning policy, which is every account aged 6–15 by construction, is denied by `container.py:124-125` and `:206-207` before either pilot is consulted. An operator cannot enroll a child even by editing the pilot JSON. The barrier is enforced in the foreground and in the background evaluator (`current_account`). Tested by `tests/responsibility/test_handoff_access.py::test_token_free_recheck_applies_every_slice1_predicate_except_token[learner_preset|learning_policy]` [test-exists].
2. **No native signal.** A learning-policy student **cannot run Mastery tutoring turns**, because `mastery_path` is not grantable (`grants.py:23, 376-381`). By default they also have no Reading quiz extension. So they generate almost no native Mastery evidence, which is the input a "qualified native signal" slice needs. Only Book focus-check (if `books` is granted) and Practice reviews of existing notebook entries remain [inference from the gate tables].
3. **Adult assertion.** The pilot's `adult_confirmed` is an operator-typed boolean. It is not derived from `learner_profile.age` or any consent record. No consent, guardian-consent or age verification record links to pilot membership [code].
4. **Topology.** The pilots need native JWT auth (not PocketBase) and a single non-reloading worker for the review ledger (`owner.py:302-305`) [code].

**Proving an authorized expansion** [inference]: an expansion would need an entitlement record, keyed by account, workspace, age band and guardian consent, that the access adapter reads instead of a blanket deny. It would also need a grantable Mastery capability inside `LEARNING_CAPABILITIES`. Negative tests must show that a learner-policy account stays denied without the entitlement, that revoking the entitlement fences background evaluation (as `fence_ineligible` does for reviews, `study_review_ledger.py:853-874`), and that guardian revocation removes visibility.

---

## 6. Gaps and record classification

**Cross-workspace / cross-course aggregation** [code]

- Mastery, Practice, offers and journal are content-workspace-local. Memory is account-global.
- Aggregation exists only for **Practice summary, queue and analytics** (`all_workspaces=true`, `practice.py:104-125, 136-158, 185-212`) and dashboard learning indexes. All go through `read_workspace_indexes`, which runs the reader in each workspace context and lists failing ones as `unavailable` (`services/workspace/navigation.py:20-45`).
- No cross-workspace Mastery or objective aggregation exists. Offers are evaluated per enrolled `(account, workspace)` pair.
- Courses only *reference* paths (`courses.py:43-51`). `build_course_state` reads per-path summaries (`courses_state.py:115-140, 343-417`) and does not merge evidence.

**Topic vs objective identity** [code]

- Objectives are path-local, and fingerprints match within a path only (§1.1).
- Practice entries link to `(mastery_path_id, knowledge_point_id)` only through an assessment receipt.
- Offer de-duplication (`duplicate_objective`) applies only when a Practice signal's verified objective equals a Mastery signal in the same scan (`learning_offer_store.py:465-478`).
- Reading materials, books and KB files have their own ids and no objective mapping.

**Stale evidence** [code]

- Offers re-check live and hide on revision or evidence mismatch.
- Reviews pin a digest. A changed passage or objective name makes the review `withdrawn`.
- A changed schedule does **not**, so a saved review can outlive the evidence it was derived from [inference].
- Reading progress has no revision, so a reader cannot tell a stale position from a fresh one apart from `updated_at`.
- The journal, memory L2/L3 and course `agent_notes` are summaries with no source revision pin.

**Source withdrawal** [code]

- **Covered:** archived paths, topic-source `available=0`, voided or deleted notebook entries, deleted sessions, workspace archive (`scope.archived`), and `assessment_attempts.voided` (`practice/storage.py:290-312`).
- **Not covered [inference]:** deleting a KB, book or notebook does not, as far as I found, flip `mastery_topic_sources.available`. Revoking a learner's assigned material (`learning_policy.reading.material_ids`) does not reach Mastery topic sources or review pins.

**Teacher assignments**

- **None exist** [code]. "Assignment" appears only in guardian material assignment, which sets read-only book permission from the admin-approved catalogue (`multi_user.py:567-633`), and in `learning_policy.reading.material_ids` (admin or guardian).
- There is no assignment record with due date, audience, version or outcome.

**Self-reported preferences and accommodations** [code]

- Account `learner_profile` (self or admin), path `LearnerProfile` intake, `teaching_preferences` (explicit), course `instructions`, memory `preferences` slot, offer preferences (timing, cap, sources).
- **No accommodations field exists** beyond `reading_level` and `explanation_style`. A search for "accommodation" in `deeptutor/` finds nothing [code, grep].
- None of these is read by the offer evaluator except offer preferences.

### Learning record inventory table

Category key: F = fact (stated or observed), I = inference (system-derived), A = activity, S = settled assessment, M = model summary. Paths: T = turn, O = offer, P = plan, R = review, X = artifact.

| Record | Store | Owner (writer) | Identity | Revision | Provenance fields | Category | Enters | Citation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mastery path aggregate | `mastery_paths.state_json` (workspace SQLite) | LearningService, Mastery tools/HTTP | `path_id` | `revision` (CAS) | `owner_session_id`, events | container | T, P, O, R | `storage.py:454-461` |
| Objective (KnowledgePoint) | inside aggregate | `mastery_build` / `revise` / topic edit | `(path_id, kp_id)` + `(name, type)` fingerprint | path revision | `topic_source_ids` | F (curriculum) | T, O, R | `models.py:80-95`; `service.py:241-300` |
| QuizAttempt | inside aggregate | `mastery_grade` | `question_id` + order | path revision | `independent`, `voided`, `visual_context` | S | T (stages) | `models.py:122-146` |
| LearningEvidence | aggregate + `mastery_learning_evidence` projection | Mastery tools; linked Book/Reading | `evidence_id` (often "") / ordinal | path revision | `source`, `session_id`, `turn_id`, `hints_used`, `confidence` | S | O (`evidence_id`), R (pin) | `models.py:172-198`; `assessment.py:301-397` |
| RepetitionState / ReviewTask | inside aggregate | scheduler | `kp_id` | `last_scheduled_at` | `evidence_source`, `evidence_id` | I | O (revision hash) | `scheduler.py:404-438` |
| learning_stage | computed | `policy.py` | `kp_id` | none | n/a | I | T (`mastery_status` tool only) | `policy.py:110-137` |
| LearnerMasteryOverride | inside aggregate | learner HTTP | `kp_id` | path revision | `note`, `created_at` | F (claim) | T (`mastery_source`) | `service.py:2267-2302` |
| DeferredObjective | inside aggregate | learner/tutor | `kp_id` | path revision | `note` | F (request) | O (exclusion) | `models.py:487-494` |
| TeachingObservation | inside aggregate | tutor tool | `kp_id` | path revision | `basis` (`learner_report`, `tentative`) | M / F | T | `models.py:508-520` |
| Path LearnerProfile | inside aggregate | intake (learner via tutor) | path | path revision | `updated_at` | F (self-report) | T | `models.py:523-580` |
| Topic source | `mastery_topic_sources` | topic create/edit | `source_id` | none | `kind`, `external_id`, `available` | F (provenance) | O, R (availability) | `storage.py:547-560` |
| Notebook entry / assessment attempt | `chat_history.db` | `record_assessment` (Mastery mirror, Book, Reading, deep_question, import) | `entry_id`; `attempt_id` | `result`; `voided` | `origin_type`, `origin_ref`, `turn_id`, `source`, `linked_applied` | S / A | O, R | `assessment.py:426+`; `practice/storage.py:257-321` |
| Practice review state/events | `practice_review_state` / `_events` | learner (Practice UI) | `entry_id` / `request_id` | `version` | `rating`, `self_report`, `answer` | S (objective re-check) / F (self-report) | O (revision hash) | `practice/storage.py:25-92, 334-432` |
| Reading progress | `reading_progress` | Reading UI | `material_id` | none (`updated_at`) | locator | A | none outbound | `storage.py:562-571, 1339-1416` |
| Reading activity | `reading_activities` | Reading extensions | `activity_id` | none | `extension_id`, `action`, `locator` | A | none | `storage.py:573-582` |
| Learning journal | `learning_journal/journal.json` (workspace) | model tool | singleton | schema `version` | `updated_at` | M | T (every turn) | `executor.py:584-589` |
| Memory L1 trace | account `memory/trace` | surfaces | ULID | append-only | surface | A | T (via L3) | spec `services/memory.md` |
| Memory L2/L3 | account `memory/L2`, `L3` | LLM consolidator; `write_preference` | slot/line id | meta | footnote refs | M (preferences slot F) | T (only with `memory_references`) | `executor.py:579-580` |
| Course instructions / agent_notes | courses registry | learner / model | `course_id` | none found | none | F / M | T | `courses.py:58-61, 150`; `course_study/capability.py:198-214` |
| Account learner_profile | `users.json` | learner self / admin | `user_id` | `schema_version` | `log_usage` audit | F (self-report) | T (learner preset) | `auth.py:1569-1640`; `executor.py:603-610` |
| Learning policy grant | grants JSON | admin / guardian | `user_id` | receipt on preset flip | audit log | F (policy) | gate | `grants.py:197-219` |
| Offer | `learning-offers-v1.sqlite3` (workspace) | evaluator, learner actions | `signal_id` | `version` + source `revision` | `evidence_id`, `evidence_at`, events | I + F (disposition) | O → R | `learning_offer_store.py:31-59` |
| Offer preferences | same, `preferences` row | learner | singleton | `revision` | `visible_consent` | F (consent) | O | `learning_offer_store.py:67-140` |
| Study review item/revision | `study-reviews-v1.sqlite3` (deployment) | learner admit; worker | `(id, revision)` | `latest_revision`, attempts, leases | `source` pin JSON (`digest`, `offer_id`/`version`) | M (generated artifact) | R, X, Continue | `study_review_ledger.py:74-134` |
| Guided progress / check | `study_review_guidance` | learner | `(id, revision)` | `version` | `responses[used_help, hint_requested]`, `check_answer`, `last_command` | A (ungraded) | Continue only | `study_review_ledger.py:145-157, 572-631` |
| Continue place | `continue.sqlite3` (chat workspace root) | learner "keep place" | `(kind, object_id, revision)` | `kept_at` | section | A | Continue | `continue_targets.py:82-83, 328-371` |

---

## 7. Teacher surfaces today

- **Role.** `Role = Literal["admin","teacher","student","user"]` (`multi_user/models.py:9-16`). "Only 'admin' elevates" (`:13-15`). I found no authorization branch on `"teacher"` or `"student"` in `multi_user/` or the auth routers [code]. "teacher" otherwise appears only as the **locked persona** voice (`grants.py:25, 208`) and in the GrantEditor persona option (`web/features/multi-user/components/GrantEditor.tsx:482, 524`).
- **Guardian relationships.** These are the closest supervisor model (`multi_user/guardians.py:17-20`). Admins grant permissions `assign_materials`, `manage_restrictions`, `view_reports` and `reset_credentials`. Revocation fields and an audit log exist (`api/routers/multi_user.py:384-748`) [code].
- **The guardian report shows no learner evidence.** `GET /learners/{id}/guardian-report` returns account status, book permission, assigned materials and grant counts. It returns **no** Mastery, Practice, Reading or offer data (`multi_user.py:491-534`) [code].
- **Missing:** teacher-owned classes, rosters, assignments, shared classroom resources, differentiated activity authoring, or any route that reads another account's learning records. The guardian report and admin endpoints are the only cross-account reads [code, grep].

---

## Tests run and environment gaps

Environment: Python 3.13.18 and pytest 9.1.1. Missing: `fastapi`, `httpx`, `pytest-asyncio` and `web/node_modules`. The default `pyproject` addopts `--strict-config` fail on `asyncio_default_fixture_loop_scope`. I ran tests with `-c /dev/null --rootdir . --import-mode=importlib --noconftest -p no:cacheprovider`.

| Suite | Result |
| --- | --- |
| `tests/responsibility/test_study_review_ledger.py` | **17 passed** [test-run] |
| `tests/services/test_learning_offer_store.py` (incl. `test_wrong_topic_stays_muted_until_new_native_evidence`, `test_holdout_and_consent_revision_fence`) | **9 passed** [test-run] |
| `deeptutor/learning/tests/test_policy.py` | **26 passed** [test-run] |
| `deeptutor/learning/tests/test_scheduler.py` | **43 passed** [test-run] |
| `deeptutor/learning/tests/test_guided_mastery_updates.py` (incl. `test_graduated_retry_does_not_weaken_later_independent_review`) | **25 passed** [test-run] |
| `deeptutor/learning/tests/test_read_snapshots.py` | **2 passed** [test-run] |
| `tests/responsibility/test_study_review_guidance.py` | Not run: collection error, `No module named 'fastapi'` |
| `tests/api/test_learning_offers.py`, `tests/api/test_continue.py`, `tests/api/test_practice.py` | Not run: `fastapi` missing |
| `tests/app/test_learning_offer_signals.py`, `tests/responsibility/test_study_review_learning_source.py`, `deeptutor/learning/tests/test_assessment.py` | Not run: `httpx` missing |
| `web/tests/guided-review.spec.tsx`, `study-review-offers.spec.tsx`, `learning-offers.spec.tsx` | Not run: no `node_modules` / vitest |
| Synthetic guided probe | Ran; see §4 [synthetic-run] |

No test I found asserts the strings `independently_demonstrated` or `practiced_with_help` from `learning_stage` (grep of `deeptutor/learning/tests` and `tests/`). Assistance semantics are covered in `test_visual_learning_workflow.py::test_assistance_immediate_repeat_and_delayed_independence_are_distinct` and `::test_help_after_question_is_assisted_and_deferral_never_claims_mastery` [test-exists].

---

## Mismatches vs audit and docs

Code at HEAD wins.

1. **Audit §8 step 4 and §8 closing.** The audit says "a completed review by itself supplies no recorded evidence that the learner later solved a new problem independently" (audit at e796dd1, lines 120-122).
   - At HEAD, guided review now schedules and records a later private check (`study_review_guidance.py:122-130`; `study_review_ledger.py:572-631`).
   - The claim still holds for **native** evidence, because the check is ungraded, private and deleted at expiry.
   - The audit is outdated in saying no later check exists. The check exists, but it is not independent evidence (§4).
2. **Audit §8 step 4.** "Continue ... use saved identities" does not mention guided items. HEAD adds guided `in_progress` and `due` projections, priority ordering and cue suppression (`continue_targets.py:200-243, 324`) [code].
3. **`spec/backend/api-responsibilities.md:47`.** "A completed check records private self-comparison evidence." The code stores only `check_answer`. It records no learner self-judgment, correctness or help flag on the check (`study_review_guidance.py:120-121`). The learner sees the comparison, but nothing about the comparison is persisted. The wording overstates what is recorded.
4. **`coworker-implementation-plan.md:160`.** "When it opens, send the question without hints, source links, answer-bearing titles or reference answers."
   - The guided `due` endpoint complies (`study_reviews.py:602-609`; `study_review_guidance.py:88-106`).
   - But the same review's result detail and download still expose the held-back check question and its answer (`study_reviews.py:704-727`; `StudyReviewResultPage.tsx:29-39, 95`). For one-question briefs, the check repeats a question the learner already compared against the reference.
   - "Unaided" is therefore not enforced. I record this as a mismatch with the plan's intent, not its letter.
5. **Audit §5 (Mastery row).** "The service ... distinguishes independent checks." This is true for mastery *level* (`service.py:522-529`). But SRS also consumes assisted evidence, with quality ≤ 0.6 (`service.py:641-652`; `scheduler.py:509-521`). So an assisted correct answer still pushes `next_review_at` out and can remove a due offer. The audit does not say this. It is a nuance, not a contradiction.
6. **`spec/backend/api-learning-offers.md`.** The spec says candidate keys include the "native schedule revision". The code matches. The spec's "Current evidence is checked separately" holds for active items, `review_source` and `act`. History rows come from `store.history()`, which does not select `offers.evidence_id` (`learning_offer_store.py:273-283`). `_view` therefore re-checks history titles by revision only (`exact_evidence="evidence_id" in row.keys()`, `learning_offers.py:333-335`). A history title can show after the evidence changed at the same schedule revision. This is minor and not a contradiction.
7. **Audit §7 "Student rollout has an explicit access gap".** Confirmed at HEAD (`container.py:124-125, 206-207`). The audit does not mention the deeper barrier: `mastery_path` is not a grantable learning capability (`grants.py:23, 376-381`), so learning-policy students cannot produce native Mastery evidence even if the adapter were opened.

---

## Candidate first-slice hooks

Aim: qualified native signal → later unaided outcome.

**Reuse as is** [code]:

| Seam | Location | Why reuse |
| --- | --- | --- |
| Signal reader (no model, read-only, scoped) | `app/learning_offer_signals.py:find_signal` / `scan_signals`; `LearningStore.read_due_review_snapshots` (`storage.py:1686-1742`); `PracticeStore.read_due_mistakes` | Already qualified, bounded and read-only. Emits `(kind, resource, item, revision, evidence_id, evidence_at, objective)`. |
| Offer lifecycle with consent, quiet hours, cap, corrections, undo, holdout/shadow | `services/learning_offer_store.py`; `app/learning_offers.py` | Gives shadow measurement and holdout for free (`_OfferPilot.phase`). |
| Exact pin and withdrawal | `app/study_review_learning_source.py:_resolve` (digest), `StudyReviewService.projection_source` | A source re-check on every read and write already exists. |
| Fenced owner ledger with versioned learner state | `StudyReviewLedger.guided_action` (version + last-command replay), `retire_expired`, `fence_ineligible` | Pattern for an outcome-link row. |
| **Native graded outcome writer** | `LearningService.grade_and_record` / `_apply_grade` (`service.py:531-666`), **`record_assessment` → `_apply_linked_retention`** (`assessment.py:301-397`) with an explicit `mastery_path_id`/`knowledge_point_id`, `hints_used=0`, unique `attempt_id`; `PracticeStore.review` | The **only** existing path that turns a check into objective-level SRS evidence that `learning_stage` can classify. The linked path is idempotent by `attempt_id` and replays out-of-order evidence. |
| Continue projection | `continue_targets.py:_reviews` (guided due first, cues hidden) | The return path for a delayed check. |
| Independence semantics | `QuizAttempt.independent`, `LearningEvidence.hints_used`, `_apply_source_assistance` | Defines "unaided" natively. |

**What guided review already gives, not to rebuild:** the guided UI, the 12 h delay scheduling, cross-device versioning, cue suppression in the due projection and Continue, help and reveal capture, and source-withdrawal enforcement.

**What a slice would need to add** [inference]:

1. An **outcome link** record: `(offer_id, offer_version, signal revision, review id/revision?) → native attempt_id`, owner- and workspace-scoped, retained beyond the 30-day review retention or deliberately expiring.
2. A **native-item check** graded by an existing owner. One option is a Practice re-attempt of the pinned `entry_id` with no `/check` or reveal. Another is a Mastery check question with `assistance_used=False`. Either avoids the model-generated, already-exposed check question.
3. Hiding the held-back question in the result and download, or choosing the check from native items.
4. An explicit `exposure` flag recorded when a review result's answers are revealed.
5. Reconciling offer `already_know` with `LearnerMasteryOverride`.
6. For students: an entitlement that the access adapter reads, and `mastery_path` in `LEARNING_CAPABILITIES`, both behind a guardian-consent record.

**Non-duplication warning.** Do not build a second delayed-check scheduler or a second guided UI. Extend `study_review_guidance` with an optional native-check binding, or let the check phase hand off to the Practice or Mastery owner through `learning_source_href`, then link the resulting `attempt_id`.
