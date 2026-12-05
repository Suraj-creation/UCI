# R5: Coworker work path and branch reconciliation

**Code analysed.** Working tree at `d28a022` (`work`). Its code matches `d5c45ac` and `b63d235e`. The commits after `b63d235e` (`d5c45ac`, `d28a022`) add handoff and research docs only. `git diff --stat d5c45ac HEAD` lists five files under `spec/egm/personal-learning-agent/research/`. **Audit base.** `e796dd104a07` (2026-11-23 11:46 +0530). **Delta.** `git log e796dd1..HEAD` has 44 commits. `git diff --stat e796dd1 b63d235` reports 138 files, +6578/−636.

**Evidence tags.**
- [code] means read in source at HEAD.
- [test-run] means I ran it here and saw the result.
- [test-exists] means a test exists but I did not run it.
- [doc] means the claim appears only in a doc.
- [inference] means my own reasoning.

**Evidence levels.** These are kept separate throughout:
- **L1 frontend affordance:** UI exists.
- **L2 controlled receiver passes:** a fixture model, fake receiver, synthetic clock, or stubbed shell passes.
- **L3 live capability:** a real provider or deployed topology works.

**Host used for runs.** Linux 6.18, CPython 3.13.18, SQLite 3.53.1, Node 22.23.5, ext4 `/dev/vda`. Every run used a fresh `DEEPTUTOR_HOME` in the scratchpad.

---

## 0. Executive summary (for the architect)

1. **Only one code path does useful work while the user is away: the private study review, with guided practice and a later private unaided check.** It is a separate SQLite ledger (`study-reviews-v1.sqlite3`) driven by an asyncio worker inside the API process (`deeptutor/app/study_review.py:344-377`). The generic responsibility parent cannot execute.
   - `execution_supported: Literal[False]` (`deeptutor/services/responsibility/models.py:195-202`).
   - `execution_policy: Literal["tracking_only"]` (`models.py:116`).
   - Every admit, resume, or revise ends in `waiting / execution_unavailable` (`deeptutor/services/responsibility/lifecycle.py:143-182, 279-281`).
   - [code]
2. **The backend changes since the audit are narrow.**
   - New: guided review (`study_review_guidance.py`, +144 lines), and `study_review_ledger.py` schema 1→2 with a `study_review_guidance` table.
   - Continue now projects guided items (`continue_targets.py`, +44).
   - A tracking-only `effect_detail` flag fix (`ledger.py`).
   - An SSE `: connected` flush (`responsibilities.py`).
   - A U2 worker recovery deadline (`workers/synthetic_u2/run.py`).
   - Cron, Partners, the turn runtime, `app/service.py`, the session store and agents are **byte-identical** to the audit base. `git diff --stat e796dd1 HEAD` over those paths is empty. [code]
3. **Every pilot and evaluation path needs the same deployment shape.** [code]
   - Native sign-in: `AUTH_ENABLED and not POCKETBASE_ENABLED and AUTH_SECRET` (`deeptutor/app/container.py:46-48`).
   - `backend_workers == 1` with no reload (`deeptutor/services/responsibility/config.py:177-178`; `owner.py:303-304`).
   - CPython 64-bit with SQLite ≥ 3.51.3 (`ledger.py:139`).
   - Local storage: Linux ext2/3/4, xfs, btrfs, f2fs or zfs, or Windows fixed NTFS. macOS refuses with `unsupported_platform` (`config.py:110-166`).
   - Accounts on the learner preset or with a learning-policy grant are denied (`container.py:118-128, 202-210`).
4. **Fixture code ships inside the product package and is imported unconditionally.**
   - `deeptutor/u2_fixture` is imported by `owner.py:21`, `u2_store.py:8-9`, `u2_config.py:7`, `config.py:388` and `effects_config.py:150`.
   - `deeptutor/testing/turn_fixture.py` sits behind an env switch in `runtime/agentic/client.py:241-244`.
   - Occurrences, memory and the guided-review clock are injected only by `tests/responsibility/evaluation_app.py` (lines 1327, 1524).
   - Separation therefore rests on runtime gates (operator files and env flags), not on package boundaries. [code]
5. **Test results here.**
   - Backend: 225 + 408 + 45 + 24 + 135 + 10 = **847 pytest passed, 0 failed**.
   - Web: **622 vitest passed** in 18 files.
   - Two synthetic reproductions confirmed the audit's cron claims (§2b, §2c). [test-run]

---

## 1. The existing work path: data model, lifecycle, owners, routes, surfaces

### 1.1 Coworker in Chat

| Aspect | Fact at HEAD | Evidence |
|---|---|---|
| What it is | A floating panel over the **same** Chat conversation. A send goes through the ordinary chat send path, and the turn runs through `TurnApplicationService` like main Chat. Before sending, the panel shows which conversation and workspace the message will reach. | Claims audit 1.1 (live on Linux; `CompanionConversation.tsx:518` → `ChatStateAdapter.tsx:4165` at audit time) [doc]; panel file `web/features/companion/CompanionConversation.tsx` [code] |
| Eligibility | Account, workspace, chat access, and an available model (`/api/settings/llm-options?companion_workspace=` in `web/features/companion/access.ts:71`). Hidden during guided review (`access.ts:329-334`, new since audit). | [code] |
| Tools mounted | The full Chat toolset applies, including the model-callable `cron` tool. On a Coworker send the cron tool can persist a scheduled job that is **not** a responsibility. | `deeptutor/tools/cron_tool.py:75-110` [code]; claims audit §3.5 (live, stub-forced) [doc] |
| New since audit | The panel shows **"Scheduled task saved"** when the turn's `tool_result` for `cron` carries a `job_id` (`CompanionConversation.tsx:272-279`; render near `:682`; commit `7d8defb`). This is an L1 affordance only. The job stays in `data/cron/jobs.sqlite3` under owner key `chat:<uid>` and outside the Responsibilities record. | [code] |
| Draft handoff | `stageResponsibilityDraft` (`web/lib/responsibility-draft`, called at `CompanionConversation.tsx:309`) carries a temporary reply reference to the form. The owner types the scope themselves. | [code] |
| Cost | Chat turns are metered by the account-scoped `llm_calls` SQLite ledger (`deeptutor/services/llm/usage_ledger.py:58`). Responsibility accounting does not cover them. | [code] |
| Cancel | Coworker cancels only the reply it started. The UI says "acknowledged", not "confirmed". | Claims audit 1.6 [doc] |

### 1.2 Responsibilities (tracking parent)

**Data model.** `deeptutor/services/responsibility/ledger.py:249-310`, one SQLite file `data/system/aven/responsibilities.sqlite3`, STRICT tables with immutability triggers. [code]

| Table | Role |
|---|---|
| `responsibilities` | Parent row. PK (account, workspace, responsibility). `UNIQUE(account_id, workspace_id, request_id)`. Carries `state`, `scope_version`, `record_version`, `control_version`, `blocker` and `profile_fingerprint`. |
| `scope_versions` | Immutable accepted scope JSON per version. |
| `command_dispositions` | The **original command receipt**. PK (account, workspace, command_id); fingerprint, expected versions, applied/rejected, `result_json`, `authority_invalidated`, `resume_authorized`. |
| `transition_history` | Append-only edges. |
| `planning_intents` / `projection_intents` | Intent markers only (`reason='execution_unavailable'`, `view_kind='canonical'`). |
| `scope_heads`, `changes` | Per-(account, workspace) change feed for SSE `/events`. |

**Lifecycle.**
- States: `proposed, accepted, planning, running, waiting, paused, completed, partially_completed, failed, cancelled` (`models.py:99-109`).
- Allowed edges: `PARENT_RELATION` (`lifecycle.py:34-51`).
- Public commands: only `admit | pause | resume | cancel | revise` (`models.py:88, 132-171`).
- Admission produces two edges, `proposed→accepted→waiting`, with blocker `execution_unavailable`, `record_version = 2`, `planning_intent = "blocked"` (`lifecycle.py:143-182`).
- Pause is allowed from `{accepted, planning, running, waiting}`. Resume is allowed only from `paused`, and leads to `waiting`.
- Revise while paused stays paused unless `resume_after_revision` is set. Revising a cancelled record requires `reopen_cancelled` (`lifecycle.py:206-243`).
- A version-guard mismatch returns `version_conflict` before any semantic decision (`lifecycle.py:191-201`).
- `planning`, `running`, `completed`, `partially_completed` and `failed` cannot be reached from any public command. [code]

**Owner.** `ResponsibilityOwner` (`owner.py:206-264`) is one dedicated thread, `responsibility-owner` (`owner.py:321-330`), with a mutation queue.
- `_open` (`owner.py:361-468`) runs `preflight`, then `qualify_storage`, then `read_profile`.
- It takes the owner lock (`_Lifetime`) and selects the store **level** from operator files:
  1. registration, then accounting, then effects;
  2. then U2, occurrences, memory, computer.
- If an occurrences binding exists without an injected clock, it raises `occurrence_clock_unavailable` (`owner.py:405-406`). [code]

**Evaluation profile.** `evaluation.json` must declare:
- `profile = "evaluation-v1"` and `storage = "qualified-local"`;
- `synthetic_uids` (the enrolled accounts);
- an evaluation window of exactly 2 h and an inspection window of exactly 30 min after it (`config.py:204-262`).

Authority binds `instance_id`, the profile fingerprint and expiry into every accepted scope (`models.py:119-130`). Responsibility tracking is therefore a **time-boxed evaluation artefact**, not a product mode. [code]

**Routes** (`deeptutor/api/routers/responsibilities.py:250-560`, prefix `/api/responsibilities/v1`) [code]:
- `GET /availability`, `POST /commands`, `GET /commands/{command_id}` (original receipt lookup)
- `GET /snapshot`, `GET /inbox`, `GET /responsibilities/{id}`
- `GET /responsibilities/{id}/planning-handoff`, `GET /responsibilities/{id}/accounting`
- `GET /events` (SSE; a `": connected\n\n"` flush was added since the audit)

**Sub-routers** [code]:
- **effects** (`responsibility_effects.py`): `GET …/effects`, `GET …/effects/{intent_id}`, `POST …/effect-commands`, `GET …/effect-commands/{command_id}`.
- **u2** (`responsibility_u2.py`): view, commands, receipt, run history, artefact download.
- **occurrences** (`responsibility_occurrences.py`): view, commands, receipt.
- **memory** (`responsibility_memory.py`): view, recall, commands, receipt.
- **computer** (`responsibility_computer.py`): view, runtime, commands, receipt, artefact.

**Web surfaces.** All under `/responsibilities` (`web/app/(workspace)/responsibilities/page.tsx`). [code]
- `ResponsibilitiesPage.tsx`: list, detail, views and routing to the study-review result and guided pages at lines 37-38 and 711-713.
- `ResponsibilityForm.tsx`, `ResponsibilityControls.tsx` and `Inbox.tsx`.
- Work tools rendered through the new `EvaluationTool.tsx` disclosure: `study`, `planning`, `usage`, `actions`, `routines`, `memory`, `computer`.
- Availability gating: `useAvailability.ts`. It maps `occurrence_clock_unavailable` to `evaluationRuntimeRequired` at line 106.

### 1.3 Worker handoff (planner, U2)

- **Transport.** A separate ASGI app on `127.0.0.1:<registered port>`. It is never mounted on the public app. HMAC signatures (`x-aven-signature`) cover a strictly increasing sequence and a challenge/hello (`deeptutor/api/responsibility_worker_listener.py:3-6, 51, 144-158, 315-330, 474-510`). The listener starts only when `owner.handoff_enabled` (`deeptutor/api/main.py:150-161`). [code]
- **Registration.** An operator file holds 1–6 workers with 64-hex secrets (`config.py:340-391`). Workers run as separate processes under `deeptutor/workers/*`. Import isolation comes from the `.importlinter` contract `worker-isolation` (`.importlinter:65-80`). [code]
- **Tables** (`ledger.py:422-520`):
  - `worker_instances`.
  - `planning_assignments`: `kind='synthetic_plan'`, `owner_mediated=1`, monotonic `fence` and `attempt_count`.
  - `planning_attempts`: one open attempt per assignment (unique index). The row pins `owner_incarnation`, `fence`, parent record and control versions. `effect_certainty='not_dispatched'`. Close bases are `worker_released | lease_expired_fenced | owner_restart | account_access_lost`.
  - `planning_checkpoints`: digest, one `plan_proposal`.
  - `worker_receipts`: PK (worker_id, command_id) with fingerprint.
  - [code]
- **Leases.** `LeaseTable` is **in memory, owner-thread only** (`leases.py:38-83`). The durable fence lives in SQLite. On restart, `close_restart_attempts(incarnation)` closes every attempt from the earlier incarnation (`ledger.py:3001`; called at `owner.py:448-451`). [code]
- **Output.** The planner proposal is stored "not adopted", and no control adopts or runs it. The U2 study ignores the responsibility text: it always compares Requests, HTTPX and `urllib.request` from `deeptutor/u2_fixture/workload.py`. [code] plus claims audit 2.5/4.7 (live) [doc]

### 1.4 Accounting and cost

- **Tables** (`ledger.py:547-690`): `accounting_binding`, `accounting_payers`, `accounting_payer_members`, `parent_allowances`, `accounting_reservations`, `accounting_legs`, `fixture_reports`, `accounting_settlements`, `accounting_late_evidence`, `accounting_overruns`. [code]
- **Domain** (`deeptutor/services/responsibility/accounting.py`):
  - `decide_claim(terms, parent, payer) -> Admit | Refuse` (`:368`), `forward_capacity` (`:385`), `settle_leg` (`:450`), `report_kind` (`:468`).
  - Units are attempts, bytes, `fixture_units` and slots. **There are no tokens and no money.** The UI shows "Pricing is unavailable for this local test" (claims audit 4.2 [doc]).
  - [code]
- **Effect-side charges.** `effect_charges` and `effect_charge_events` are event-sourced, with a trigger that enforces a matching event per revision (`effects_schema.py:173-198`). [code]
- **Study-review accounting is separate.** `study_review_usage` holds one row per (lease, stage). `reserved_output_tokens` is between 1 and 3072. Settled `output_tokens` and usage JSON are recorded (`study_review_ledger.py:116-127`). This is the only **real-token** reservation in the work path. [code]

### 1.5 Exact effects (closed test-action catalogue)

- **Catalogue.** Only `message.send` and `document.update` exist (`effects_models.py:88, 96, 252`). The receiver is `fake_effect_receiver.py`, a "fixed, local test receiver" with no network (`fake_effect_receiver.py:1-7`). [code]
- **Chain of tables** (`effects_schema.py:73-230`):
  1. `effect_permissions` → `effect_intents`, with status `queued … admitted | invalidated | rejected | cancelled`, monotonic `generation` and `fence`.
  2. `effect_intent_versions`, which hold the canonical JSON and digest.
  3. `effect_preparations`, with one open preparation per intent and a pinned worker, fence and parent versions.
  4. `effect_actions`, one per intent generation.
  5. `effect_approvals`, with status `pending | approved | rejected | consumed | invalidated | needs_fresh_review` and a surface pinned to `native-responsibility-http-v1`. They are bound to parent record, scope, control and permission versions, and have an `expires_at`. Only one live approval per action is allowed.
  6. `effect_attempts`: `operation_id UNIQUE` and `idempotency_key UNIQUE` (set to the same UUID at admission, `effects_store.py:1660-1710`). Outcome is `unknown | succeeded | failed | conflicted`, with separate `usage_state` and `stop_state`.
  7. `effect_lookups`, with one pending lookup per attempt.
  8. `effect_evidence`, `effect_audit` and `effect_command_receipts`.
  - [code]
- **Restart.** `EffectsStore.restart()` (`effects_store.py:1178-1190`) does three things:
  - closes open preparations with basis `owner_restart`;
  - moves every `approved` approval to `needs_fresh_review`;
  - completes pending lookups **without inventing zero usage**.
  - [code]
- **Dispatcher.** `TrustedDispatcher` (`effects_dispatcher.py:66-143`) is the single dispatch boundary for this catalogue. Chat tools, MCP, Partners and shell **do not** pass through it. [code] (Inventory G3 states the same [doc].)

### 1.6 Private study review, guided review and later check (the live-capable pilot)

- **Gate.**
  - Operator file `data/system/aven/study-review-pilot.json` (`study_review.py:106-126, 192-219`): version 1, `enabled`, `starts_at`/`ends_at`, `retention_days` (1–30), and up to 100 members of the form `{account_id, workspace_id, adult_confirmed: Literal[True], profile_id, model_id}`.
  - "Adult" means the operator asserted it. There is no age check.
  - `actor()` re-enters `NativeResponsibilityAccess.current` (`study_review.py:221-229`).
  - [code]
- **Independence from the responsibility mode.** `owner.study_review_ledger()` does **not** check `responsibility_lifecycle.mode`. It checks only topology (workers = 1, no reload), the SQLite runtime and `qualify_storage` (`owner.py:292-319`). The pilot can therefore run while Responsibilities is `off`. [code]
- **Worker.**
  - `StudyReviewService._run` polls every 2 s (`study_review.py:31-33, 344-377`). It calls `fence_ineligible(eligible)`, then `retire_expired()`, then `claim(eligible, lease_seconds=180)`.
  - `_work` (`:407-514`):
    1. Under current access, read the pin and compare its digest. Raise `ReviewSourceChanged` on mismatch.
    2. Checkpoint the `drafting` phase and reserve usage for the draft.
    3. `engine.complete_private_study_review` runs the pinned model with no tools, no history and `max_retries=0` (`runtime/turn_engine.py:34-56`). The timeout is 65 s.
    4. Settle usage, then validate citations against the pinned passages.
    5. Checkpoint the draft and move to `verifying`.
    6. Recheck the source, reserve usage, run the verification call and settle usage.
    7. Recheck the source and finish as `ready` or `partial`.
  - Errors map to these outcomes:
    - Access errors → `blocked/access_changed`.
    - Validation errors → `failed/verification_failed`, retryable when the call is known to have ended.
    - Other errors → `failed/provider_unavailable`, retry allowed.
  - `stop_confirmed` follows whether a provider call might still be in flight (`known_ended`).
  - [code]
- **Ledger** (`study_review_ledger.py:75-178`, `_SCHEMA_VERSION = 2`; it was 1 at e796dd1):
  - `study_review_items`: owner, workspace, session, source pin JSON, criteria, model, expiry, `retired_at` (a retired row is scrubbed by CHECK).
  - `study_review_revisions`: status is one of `queued, working, ready, partial, failed, blocked, stopping, stop_not_confirmed, cancelled, completed, accepted_partial`; phase is one of `queued, reading, drafting, verifying, verified`; `attempts` is 0..3; `lease_id` and `lease_expires_at`; `stop_target`; `draft` and `result`.
  - `study_review_attempts` (per lease), `study_review_usage`, and `study_review_receipts`. Receipts have PK (owner, workspace, command_id) with fingerprint, so an exact retry returns the original.
  - **New:** `study_review_guidance`, with PK (id, revision), monotonic `version`, phase `question | comparison | scheduled | checked | finished`, `responses`, `due_at`, `check_answer` and `last_command`.
  - [code]
- **Guided review semantics** (`study_review_guidance.py`):
  - **Question split.** Practice uses the first N−1 questions (at most 3). The last question is held back as the check. A one-question brief repeats that question.
  - **Help tracking.** `help` and `reveal` mark `used_help`.
  - **Scheduling.** After the last comparison, `advance` schedules the check at `now + 12 h` (`_CHECK_DELAY_SECONDS`, line 10). If that time would pass the earlier of retention expiry and pilot end, the phase becomes `finished` and no check is scheduled (`:116-125`).
  - **Due state.** "Due" is computed at read time (`visible_phase`, `:139-140`). **No scheduler, wake or notification exists.** The learner sees the check only when Continue, the result page or the guided page is read. [code]
  - **Retries.** An exact retry with `version + 1 == state.version` and the same fingerprint returns the stored projection (`study_review_ledger.py:595-600`). [code]
  - **No native assessment.** The check answer stays in the review ledger. The router imports nothing from `deeptutor.learning` or `deeptutor.services.practice`. `study_review_learning_source.py` only reads `LearningStore` and `PracticeStore`. [code]
- **Routes** (`deeptutor/api/routers/study_reviews.py`, prefix `/api/study-reviews`):
  - `GET /availability`, `GET /source`, `POST /preview`
  - `GET|POST /offers/{offer_id}` (:344, :369)
  - `POST ""` (admit, :404), `GET ""`, `GET /commands`, `GET /commands/{command_id}`
  - `GET /{review_id}` (exact revision plus optional custody), `GET|POST /{review_id}/guided` (:615, :627; new)
  - `POST /{review_id}/action` (`complete | accept_partial | request_changes | cancel | retry`, :100), `GET /{review_id}/download`
  - Every handler goes through `_actor`, which re-validates **after** the handler body (`:162-173`). Every handler sets private cache headers.
  - [code]
- **Web.** `web/features/study-review/`: `ChatStudyReview`, `ReviewDialog`, `OfferReviewBrief`, `StudyReviewInbox` (shown as "Ready" in Inbox, `Inbox.tsx:316`), `StudyReviewResultPage`, and the new `GuidedReviewPage.tsx` (+184). [code]

### 1.7 Study Suggestions (offer store)

- **Gate.** `data/system/aven/learning-offers-pilot.json`.
  - `mode` is `shadow | visible`. In the visible phase, `holdout_percent` (default 20) is applied per member by a hash percentile.
  - All members must be `adult_confirmed` (`deeptutor/app/learning_offers.py:39-71, 131-153`).
  - [code]
- **Store.** A workspace-local `learning-offers-v1.sqlite3` with tables `scope`, `preferences`, `offers`, `events`, `source_checks` and `daily_reservations` (`deeptutor/services/learning_offer_store.py:32-54`). [code]
- **Worker.** A 60-second scan in each API process (`learning_offers.py:32, 177-248`). For each member it enters `access.current_account`. It calls `scan_signals(kind)` on native Mastery and Practice readers (`learning_offer_signals.py`), marks entries stale, and calls `store.evaluate`. No model is involved.
  - **Unlike study review, this gate has no topology check.** It requires only `access.enabled()`. [code]
- **Routes.** `/api/learning-offers`: `GET ""`, `PUT /preferences`, `POST /{offer_id}/action` (`api/routers/learning_offers.py:22-67`). [code]

### 1.8 Continue (native tracking across devices)

- **Store.** `continue.sqlite3` sits under the chat workspace root and holds a `resume_places` table (`deeptutor/services/session/resume_places.py:25-62`; `continue_targets.py:82-83`). [code]
- **Projection.** `GET /api/continue` (behind `require_learning_surface`, `continue_targets.py:24`) merges three sources:
  1. conversations from kept places, rechecked against the session store and branch;
  2. reviews, as bookmarks plus `ledger.guided_targets()`, exposing `guided: in_progress | due` (`:170-243`);
  3. responsibility work, meaning decisions and non-terminal records (`:246-300`).
  - Due checks sort first. The list returns at most 3 items (`:324-325`). [code]
- **Privacy guard.** Any of the following returns 404 (`_privacy`, `:76-79`):
  - `payload is None`, which is **auth disabled** (`require_auth` returns `None`, `api/routers/auth.py:473-476`);
  - a device-credential session;
  - an archived workspace.
  - **Continue therefore does not work in single-user local mode or on paired public devices.** [code]

### 1.9 Other evaluation work tools (fixture only)

| Tool | Store | Real runtime? | Evidence |
|---|---|---|---|
| Synthetic occurrences (routines and notices) | `n6_*` tables, with `UNIQUE(key, slot_at)` and one active U2 run (`occurrence_schema.py:80-100`) | **No.** It needs an injected `occurrence_clock`. The product container never passes one (`container.py:293-302`, no `occurrence_clock`). | [code] |
| Governed memory | `n7_*` (`memory_schema.py`) | **No.** Its bindings require the occurrences level, so it carries the same clock dependency (`owner.py:401-406`). | [code] |
| Computer worksheet | `n8_*`; runs in `agent` or `owner` mode; statuses include `stopping` and `cleanup_required` (`computer_schema.py:50-70`) | **Windows AppContainer only** (`computer_runtime.py:17-19`). Linux reported NOT RUN, exit 2. | [code]; implementation-status L150 [doc] |

---

## 2. Verdicts on specific claims

### (a) Turn replay vs suspended execution: **CONFIRMED** (unchanged since the audit)

- **Mechanism.**
  - `ask_user` publishes a `waiting_input` transition, then awaits an **in-process** `asyncio.Queue` (`deeptutor/services/session/turns/executor.py:181-206`).
  - Recovery turns an expired QUEUED, RUNNING or WAITING_INPUT turn into FAILED with `WORKER_LOST, retryable=True`. The message is "regenerate to retry" (`runtime/coordination/recovery.py:45-100`).
  - The journal can replay events and restore the question card. **It cannot resume the coroutine, model call or tool call.**
  - [code]
- **Tests.** `tests/app/test_multiworker_turn_reply_after_queue_drop.py::test_reply_accepted_after_local_queue_dropped_is_never_delivered` and four tests in `tests/app/test_waiting_turn_recovery.py` **passed** (inside the 45-pass run). [test-run]
- **Implication.** Durable work must use **checkpointed stages**, as the study-review ledger does with `draft`, phase and usage. It must not park a turn. [inference]

### (b) Cron rearming after cancellation: **CONFIRMED and reproduced**

- `_run_job` keeps the in-memory `job` while it awaits `on_job`. Afterwards it calls `repository.upsert(asdict(job))` for recurring jobs (`deeptutor/services/cron/service.py:367-403`). The upsert is `INSERT … ON CONFLICT(id) DO UPDATE` (`repository.py:172-175`). A `cancel_job` that runs mid-execution deletes the row (`:274-286`), and the upsert then re-inserts it. [code]
- **Reproduction.** Script `scratchpad/r5/cron_rearm.py` used a temp SQLite store, a `CronService` and an `every` job forced due, with `on_job` blocked:

  ```text
  {'cancel_returned': True, 'rows_after_cancel': 0,
   'rows_after_run_completion': 1, 'fresh_reader_sees_job': True}
  ```

  [test-run synthetic]
- **Related gaps.**
  - Schedule advancement is written *after* execution. A crash between the effect and the write therefore repeats the job. [code]
  - Expired one-shots are dropped at start (`:301-319`). [code]
  - `tests/services/cron/*` passed, but none covers cancel-during-run. [test-run]

### (c) Shared Partner behaviour across users: **CONFIRMED** (three facets)

1. **The cron owner key is partner-wide.** `CronOwner.key` returns `partner:{partner_id}` for any channel or chat (`cron/service.py:64-69`). The cron tool lists and cancels by `owner.key` (`tools/cron_tool.py:92, 102`). Synthetic run `scratchpad/r5/partner_key.py`:

   ```text
   {'alice_key': 'partner:p1', 'bob_key': 'partner:p1',
    'bob_lists': ['alice reminder'], 'bob_cancels_alice': True}
   ```

   [test-run synthetic]. Chat keys are `chat:{user_id}`, which is account-wide across workspaces. [code]
2. **The scheduled Partner replay loses its actor.** `_execute_partner_job` builds `InboundMessage(sender_id="cron", …)` (`cron/executor.py:77-95`). `PartnerRuntime._identify` attaches an actor only for a linked sender (`partners/runtime.py:268-284`). So `_store_for` falls back to the **shared, un-attributed partner store** unless `"cron"` happens to be linked (`partners/interaction.py:89-101`). Group messages are deliberately un-attributed. [code] (The effect on a specific linked user's thread is [inference].)
3. **Lazy start is guarded by a process-local lock.** `_ensure_running_partner` uses `_get_start_lock(partner_id)` (`api/routers/partners.py:183-200`). In a multi-worker deployment this is not a singleton guarantee. [code] (The race itself is [inference]; not reproduced.)

### (d) Guarded browser projections: **CONFIRMED, with a qualification on what "guarded" means**

There are three distinct guard layers. Only the first is authoritative.

| Layer | What is guarded | By whom | Evidence |
|---|---|---|---|
| Server projection guards (authoritative) | Every responsibility, review, offer and Continue read and write re-enters native access. `NativeResponsibilityAccess.current` re-decodes the native JWT. It rejects device credentials, a role or username drift, the learner preset, a learning policy, a scope mismatch and an archived workspace on write (`container.py:81-149`). Study-review handlers re-validate **after** the body (`study_reviews.py:162-173`). Custody and retention checks withhold derived content when the source is withdrawn (`_exact_detail`, `:515`). Continue keeps only `live_revisions` (`continue_targets.py:311-322`). | Backend (`NativeResponsibilityAccess`, `StudyReviewService.actor`, `LearningOfferService._actor`) | [code]; `test_review_projection_keeps_an_exact_revision_and_hides_a_revocation` passed [test-run] |
| Client presentation gates | `useAvailability` (`web/features/responsibilities/useAvailability.ts:38-164`), `useCompanionAccess` (`access.ts:299`), `CapabilityGate` and `RequireCapability`. Writes are held while a current cut is unverified. The stale-confirmation dialog now offers a reload (`ResponsibilityControls.tsx:111-121`, new since audit). | Browser. **Not authority:** these only hide or disable. | [code]; 622 vitest passed [test-run] |
| Browser-audit request guards (evidence harness) | Packaged audits abort every off-origin request and WebSocket. They **stub shell reads with fixture JSON**: settings, sessions, courses, mastery, reading, and `/api/study-reviews/availability → {enabled:false}` with header `x-evaluation-fixture: disabled-shell` (`web/tests/e2e/responsibility-accounting.audit.ts:119-150`). The backend under audit is `tests/responsibility/evaluation_app.py`. | Test harness | [code] |

**Qualification.** A passing browser audit is **L2 evidence**: real native owner HTTP and SQLite, with a fixture model, synthetic clock, stubbed shell reads, fake receiver and synthetic accounts. It is not L3. [inference from code]

### (e) Separation of pilot and fixture capabilities from live capabilities: **QUALIFIED**

The separation is **runtime-gated, not structurally isolated**.
- **Fixture modules in the product package.** `deeptutor/u2_fixture/{workload,corpus,identity}.py` ship in the product package. They are imported at module load by `owner.py:21`, `u2_store.py:8-9` and `u2_config.py:7`, and lazily by `config.py:388` and `effects_config.py:150`. No `.importlinter` contract forbids `deeptutor.services.responsibility` from importing `deeptutor.u2_fixture` (`.importlinter:39-63`). [code]
- **Deterministic model fixture.** `deeptutor/testing/turn_fixture.py` is reachable from the production LLM client factory (`runtime/agentic/client.py:241-244`) and `title_service.py:78`. It is guarded by `DEEPTUTOR_TURN_E2E_FIXTURE=1`, a `DEEPTUTOR_HOME` inside temp, and a loopback-only bind (`turn_fixture.py:1-13`; `run_server.py:86`; `launcher.py:1571`). [code]
- **Evaluation-only injection.** The occurrence clock, guided-review clock and study-review model are injected only by `tests/responsibility/evaluation_app.py`: `:1327`, `:1524`, and `:1444-1447` (which monkeypatches `TurnEngine.complete_private_study_review`). [code]
- **Real against fake, by capability:**
  - **Live-capable:** the study review, guided review and Study Suggestions use real providers and native readers.
  - **Fixture-only:** the planner, U2, effects receiver, occurrences, memory and computer.
  - All of them share the same responsibility owner and ledger directory. [code]
- **Risk.** A misconfigured operator file can enable fixture work tools on a real server for real accounts listed as `synthetic_uids`. Mitigations: the 2 h window, the explicit `synthetic_uids` list, and the store-level pin. [inference]

### (f) Deployment topologies that can run the current pilots: **NARROW**

| Topology | Study review / guided | Study Suggestions | Responsibilities tracking | Effects / U2 / planner | Occurrences / memory | Computer | Continue |
|---|---|---|---|---|---|---|---|
| Auth disabled (single-user local, default) | No (`access.enabled()` false, `study_review.py:333-335`) | No | No (`native_auth_required`) | No | No | No | **No** (404, `continue_targets.py:76-79`) |
| Native auth, SQLite, 1 worker, no reload, Linux ext4 or Windows NTFS | **Yes** (plus pilot file and adult members) | Yes | Yes, inside the 2 h + 30 min window | Yes, with operator files and separately started workers | **No**: product container has no clock (`owner.py:405`) | Windows only, qualified build | Yes |
| Native auth + PocketBase | No (`enabled()` requires `not POCKETBASE_ENABLED`, `container.py:46-48`) | No | No | No | No | No | Partly (conversations only) [inference] |
| Native auth, `backend_workers > 1` + Redis | No (`unsupported_topology`, `owner.py:303-304`; the error is swallowed by the worker loop at `study_review.py:367-368`) | **Runs in every process.** There is no topology gate, so scans duplicate; SQLite serialises them [inference] | No | No | No | No | Partly |
| macOS host | No (`unsupported_platform`, `config.py:165-166`) | Yes (no storage qualification) [inference] | No | No | No | No | Yes |
| Docker on a Linux host with a bind-mounted `./data` on ext4 | Plausible (mountinfo resolves the host fs) [inference] | Yes | Yes | Yes | No | No | Yes |
| Docker Desktop (virtiofs or grpcfuse bind) or overlay root | No (fs not in the allow-list) [inference] | Yes | No | No | No | No | Yes |
| `tests/responsibility/evaluation_app.py serve` (harness) | Yes, with a fixture model | Yes | Yes | Yes | **Yes** (only here) | Windows | Yes |

**Supporting facts.**
- Default `backend_workers: 1` and `responsibility_lifecycle: off` (`deeptutor/services/config/runtime_settings.py:24-25`).
- `backend_workers > 1` requires Redis (`runtime/coordination/settings.py:54-57`).
- The Docker image passes `--workers ${BACKEND_WORKERS:-1}` (`Dockerfile:280, 303`).
- Learner-preset and policy-granted accounts are excluded in **every** row (`container.py:124-125, 206-207`).
- [code]

---

## 3. Reconciliation: audit (e796dd1) and status docs against HEAD

Abbreviations:
- **AUD**: the backend audit `research/research/aven/backend-architecture-current-state-2026-11-25.md`, cited by line in its source file.
- **IS**: `implementation-status.md`.
- **CAP**: `aven-coworker-implemented-capabilities.md`.
- **CA**: claims audit `spec/egm/persistent-personal-agent/implementation/coworker_personal_agent_claims_audit_2026-11-24.md`.
- **INV**: `existing-capability-inventory.md`.
- **PRA**: `production-readiness-assessment.md`.
- **Level**: L1 frontend affordance, L2 controlled receiver passes, L3 live capability.

| # | Claim | Source | Status at e796dd1 | Status at HEAD | Level at HEAD | Citation (HEAD) |
|---|---|---|---|---|---|---|
| 1 | A private study review produces only a review, with no later independent check | AUD §8 step 4 and closing paragraph (L61-63) | True | **Changed.** Guided practice plus a 12 h private unaided check exists, stored in the review ledger and not in native Mastery or Practice | L2 (fixture clock and model; Windows and Linux packaged runs [doc]); 444-line test file passed [test-run] | `study_review_guidance.py:10,116-131`; `study_review_ledger.py:145-157, 572-631`; `tests/responsibility/test_study_review_guidance.py` |
| 2 | Study review ledger schema (items, revisions, attempts, usage, receipts) | AUD §7 (L52 link `#L69`) | Schema v1 | **Changed.** v2 adds `study_review_guidance`; tested v1→v2 upgrade (IS plan, "migration from schema 1") | L2 | `study_review_ledger.py:32, 75-157, 241-270` |
| 3 | Continue reads session, review and work references | AUD §5 (L22), §8 (L61) | True | **Extended.** Projects `guided: in_progress / due`, sorts due first, returns at most 3 | L2 | `continue_targets.py:65, 170-243, 324`; `tests/api/test_continue.py::test_continue_reopens_guided_progress_and_a_due_check_without_clues` passed |
| 4 | Continue is "Verified" for browser chat and private review | IS L18 | — (IS is later than the audit) | **Qualified.** Continue returns 404 when auth is disabled, for device credentials and for archived workspaces | L2 | `continue_targets.py:76-79`; `auth.py:473-476` |
| 5 | Turn `ask_user` parks a live coroutine; replay restores the card, not the waiter | AUD §2 (L27-29) | True | **Unchanged** | L2 (tests) | `executor.py:181-206`; `test_reply_accepted_after_local_queue_dropped_is_never_delivered` passed |
| 6 | Recurring cron completion can race cancellation (rearm) | AUD §6 (L36), §9 (L69), §10 (L85) | True (audit reproduced it locally) | **Unchanged; reproduced here** | L2 (synthetic) | `cron/service.py:274-286, 367-403` |
| 7 | Cron owner key is account-wide (Chat) and partner-wide (Partner) | AUD §6 (L42) | True | **Unchanged; reproduced here** | L2 (synthetic) | `cron/service.py:64-69`; `cron_tool.py:92,102` |
| 8 | A Coworker send creates no scheduled assignment | CA 1.13 / C2 (contradicted) | Contradicted (cron tool) | **Contradicted, now surfaced.** The panel shows "Scheduled task saved" when the cron tool returns a `job_id`. The job is still not governed as a responsibility. | L1 (affordance) | `CompanionConversation.tsx:272-279`; commit `7d8defb` |
| 9 | Responsibility lifecycle defaults off; needs native auth, one worker, no reload, qualified SQLite and storage | AUD §7 (L48) | True | **Unchanged** | L2 | `runtime_settings.py:25`; `config.py:110-183`; `container.py:46-48` |
| 10 | The production container does not supply the occurrence clock | AUD §7 (L48) | True, but undocumented in the user guide (CA C4 / P4) | **Unchanged in code**; now documented in the user guide, and the UI reason `evaluationRuntimeRequired` is mapped | L2 (fixture only) | `owner.py:405-406`; `container.py:293-302`; `useAvailability.ts:106`; `docs-for-user/responsibility-lifecycle-evaluation.md` (§"Which runtime to use") |
| 11 | Accepted responsibilities wait; there is no executor | AUD §7 (L46); CA 3.1 | True | **Unchanged** | L1+L2 (tracking only) | `models.py:116,195-202`; `lifecycle.py:143-182` |
| 12 | Pilots deny learner-preset and learning-policy accounts (student gap) | AUD §7 (L54) | True | **Unchanged** | — | `container.py:118-128, 202-210` |
| 13 | Exact effect-detail read with `include_review_expiry` against a tracking-only store returns 503 instead of 404 | IS L132 (receipt `a8da56e`) | **Defect present** (`7afb9c4` is an ancestor of e796dd1) | **Fixed** (`SQLiteLedger.effect_detail` accepts the flag) | L2 | `ledger.py:4408-4420`; `git diff e796dd1 HEAD -- deeptutor/services/responsibility/ledger.py` |
| 14 | Stale pause/cancel confirmation offers no reload | CA P9 | True | **Fixed.** A conflict alert has a Refresh action; there is a `controlNoLongerAvailable` notice | L1 (+ vitest) | `ResponsibilityControls.tsx:111-121` |
| 15 | Two listener tests use a double that lacks `learning_offers` (test debt) | CA P8 | Failing | **Fixed.** `test_handoff_listener.py` passes | L2 | `tests/responsibility/test_handoff_listener.py` (135-pass run) |
| 16 | Responsibilities SSE stalls behind buffering proxies | — (`127ae90`) | Possible stall | **Changed.** An idle stream flushes `": connected"` | L2 | `api/routers/responsibilities.py` (`/events`); commit `127ae90` |
| 17 | The private study review reaches a usable result (live) | IS L19-21; plan Step 5 ("one live model run") | Windows live run [doc] | **Not verified live on Linux** (CA 6.2: `stop_not_confirmed`, OperationalError, inconclusive). Linux packaged replays pass with the **fixture model**. | L2; L3 only per a doc-only Windows run | `study_review.py:407-514`; `test_study_review_live.py` (opt-in, not run) [test-exists] |
| 18 | Test routines and reviewed memory are Work tools an owner can use | CAP §8-9 (L108-126) | Fixture only | **Unchanged.** They cannot open on the product server; CAP still presents them without that caveat (the product-state doc adds it) | L2 (fixture only) | `owner.py:401-406`; `evaluation_app.py:1327` |
| 19 | Usage panel uses five labels (Used / In use now / Uncertain / Set aside / Remaining) | CAP §5 (L80) | Level-3 only (CA C3) | **Unchanged.** Labels depend on level; CAP not corrected | L1 | `web/features/responsibilities/AccountingSection.tsx:60-68` |
| 20 | Inbox has Decisions, Results and Needs reconciliation; Ready and Offers | CAP §4; CA 3.6 / C6 | 3 filters; "Ready" relabels Results | **Unchanged.** Backend filter literal also has `acknowledged`; "Ready" means `StudyReviewInbox` | L1 | `inbox_models.py:12`; `Inbox.tsx:300,316` |
| 21 | The computer worksheet is a supervised capability | CAP §10; INV D2 "V" | Windows AppContainer only | **Unchanged.** Linux reported NOT RUN (exit 2) | L2 (Windows sealed fixture) | `computer_runtime.py:17-19`; IS L150 [doc] |
| 22 | Study Suggestions and private review are absent from the capability inventory (B1 = "D", no discovery mechanism) | INV L50; PRA L31 | Stale (the offer pilot `d372af2` predates the audit) | **Contradicted.** A shadow/holdout adult pilot exists in code; cohort evidence is still absent | L2 (code + tests); L3 absent | `learning_offers.py:39-71, 191-248`; IS L40, L158 |
| 23 | Coworker is shown during guided review | — | Shown | **Changed.** Coworker is hidden on `/responsibilities?study_review…&guided=1` | L1 | `access.ts:329-334` (commit `e1fada9`) |
| 24 | U2 worker recovery after a replacement registers | — | Bound only by old holder interruption | **Changed.** A separate `recovery_deadline` | L2 | `deeptutor/workers/synthetic_u2/run.py` (+3); `tests/responsibility/test_u2_worker.py` (+35) passed |
| 25 | Planning handoff phone audit fails at 412 px | IS L120-127 | Failing (stale locator) | **Fixed** in the audit only; no product change | L2 | `web/tests/e2e/planning-handoff.audit.ts` |
| 26 | `accounting-browser` fails at base (request allowlist) | IS L111, L113-119 | Failing | **Fixed.** The shell stub covers `/api/study-reviews/availability` | L2 (stubbed shell) | `responsibility-accounting.audit.ts:144` |
| 27 | A web-source lease-renewal test fails (200 ms lease) | AUD §10 (L85) | Failed on Windows | **Passed here** (10/10 on Linux). Timing-sensitive, not fixed | L2 | `tests/services/web_source/test_sync_scheduler.py` (10 passed) |
| 28 | Lazy Partner start is a process-local singleton gap | AUD §6 (L42) | True | **Unchanged** | code only | `api/routers/partners.py:183-200` |
| 29 | Audit code links into `study_reviews.py`, `study_review_ledger.py` and `continue_targets.py` | AUD L40, L52, L60-61 | Correct at e796dd1 | **Line drift.** Offer admission #L306→369; exact detail #L453→515; download #L574→705; ledger `claim` #L510→669; `_SCHEMA` #L69→75; `_reviews` #L169→170; `_work` #L216→246 | n/a | `git show e796dd1:<path>` and HEAD grep |
| 30 | Linux evaluation was "source-reviewed, not run" | User guide (CA C11) | Stated | **Corrected.** The guide now links the Nov 24 Linux walkthrough; levels 1–5 were run on Linux (CA) | L2 | `docs-for-user/responsibility-lifecycle-evaluation.md` (diff since e796dd1) |

---

## 4. Evidence level per Coworker capability (HEAD)

| Capability | L1 frontend affordance | L2 controlled receiver passes | L3 live capability | Notes |
|---|---|---|---|---|
| Coworker chat panel (shared Chat) | Yes | Yes (deterministic engine leaf in `evaluation_app.py` `COMPANION_REPLY`; vitest `companion-*.spec` passed) | **Partly**: real Chat turns run with a real model in any deployment; CA 1.1 is live with a stub model | The send path is ordinary Chat. |
| Coworker voice | Yes | vitest (60 s cap) | Not verified (no speech provider; CA 1.8) | |
| Scheduled-task notice | Yes (new) | vitest only | Cron itself is live on the server; the notice is unverified live | Governance gap (§2b, §2c). |
| Responsibility tracking (admit, pause, resume, revise, cancel, receipts, SSE) | Yes | Yes (`test_lifecycle`, `test_http`, `test_stream`, `test_integration` passed; CA live on Linux env C) | **Evaluation-window only.** Synthetic UIDs, 2 h window; not a product mode | `config.py:204-262` |
| Inbox (decisions, results, reconciliation) | Yes | Yes (fixture effects and notices) | No (no real effects or notices) | |
| Planner handoff | Yes (read-only) | Yes (synthetic planner, HMAC loopback) | No (`kind='synthetic_plan'`) | `ledger.py:457-470` |
| Accounting / usage | Yes | Yes (fixture units) | **No real tokens or money** | `accounting.py` |
| Exact effects (`message.send`, `document.update`) | Yes | Yes (fake receiver; `test_effects_*` passed) | **No** (no provider adapter) | `fake_effect_receiver.py:1-7` |
| U2 offline study | Yes | Yes | No (fixed corpus; ignores scope) | |
| Synthetic occurrences / notices | Yes | Yes, **only in `evaluation_app.py`** | **Cannot start on the product server** | `owner.py:405` |
| Governed memory | Yes | Yes, fixture only | Cannot start on the product server | Separate from Chat memory |
| Computer worksheet / takeover | Yes | Windows AppContainer (doc); Linux NOT RUN | No | |
| Private study review (chat or offer source) | Yes | Yes (fixture model; Win and Linux packaged [doc]; 225 study/lifecycle tests passed [test-run]) | **Live-capable by design** (real pinned provider). One live run is doc-only on Windows; inconclusive on Linux (CA 6.2) | Needs the pilot file and an adult member |
| Guided review + 12 h unaided check | Yes | Yes (fixture clock `GUIDED_REVIEW_CLOCK`; Win and Linux packaged [doc]; tests passed) | Live-capable: no model call. The clock is wall time in product. **No live cohort.** | No notification at due time |
| Study Suggestions | Yes | Yes (24 store, signal and API tests passed; packaged audits [doc]) | Live-capable (native readers, no model). **No consented cohort data** (IS L158) | Shadow and holdout exist |
| Continue | Yes | Yes (`test_continue` passed) | Native-auth deployments only | 404 with auth disabled |
| My Agents shared-server guard | Yes | Yes (doc: 143 Windows cases) | Guard active wherever `AUTH_ENABLED` | `services/subagent/base.py:33-35` |

---

## 5. Reusable seams for durable work (exact names)

| Concern | Seam to reuse | Location | Notes and limits |
|---|---|---|---|
| **Work admission (parent)** | `decide_transition(current, current_scope, command, authority=)`, a pure function | `lifecycle.py:117-294` | Pure and I/O-free; version guard first. Extend with a typed `execution_policy` beyond `tracking_only` and a reviewed `Execute` path. |
| Admission idempotency | `command_fingerprint`, `admission_fingerprint`; `command_dispositions` PK (account, workspace, command_id); `responsibilities UNIQUE(account, workspace, request_id)` | `lifecycle.py:107-114`; `ledger.py:261-283` | Same ID with the same fingerprint returns the original; a conflict is rejected. |
| Authority at use time | `NativeAccess.current / current_approval / current_account`, implemented by `NativeResponsibilityAccess` | `access.py:26-37`; `container.py:42-230` | `current_account` is the **background** variant (no browser token), used by workers and scans. This is where the learner-preset barrier lives, and the natural entitlement seam. |
| Single mutation owner | `ResponsibilityOwner` thread plus `_submit` / `_submit_worker` queues | `owner.py:206-330, 984-1060` | One writer per store; fits a single process only. |
| **Attempts and leases (durable)** | `planning_attempts` (one open per assignment, pinned fence and incarnation, close bases); `LeaseTable` (in memory); `close_restart_attempts(incarnation)` | `ledger.py:473-494, 3001`; `leases.py:38-83` | The lease clock is not durable. Restart fences everything. Good for a single host. |
| Attempts, lighter variant | `StudyReviewLedger.claim / checkpoint / reserve_usage / settle_usage / finish / fence_ineligible / retire_expired` | `study_review_ledger.py:669-965` | Lease of 180 s, never renewed. At most 3 attempts. Phase checkpoint plus saved draft allow resume after the draft without repeating the model call. **The best template for the first learner slice.** |
| Checkpoints | `planning_checkpoints` (digest, seq, a single proposal); `study_review_revisions.draft` | `ledger.py:496-503`; `study_review_ledger.py:88-108` | |
| **Receipts** | `command_dispositions`; `worker_receipts` PK (worker_id, command_id); `effect_command_receipts`; `study_review_receipts`; `n6_commands`, `n7_commands`, `n8_commands` | `ledger.py:273-283, 505-515`; `effects_schema.py:219`; `study_review_ledger.py:128-135` | Every store uses the same original-command-ID pattern. Recovery is via `GET …/commands/{id}`. |
| **Effects** | `effect_intents → effect_intent_versions → effect_preparations → effect_actions → effect_approvals → effect_attempts → effect_lookups/evidence`; `EffectsOwner`; `TrustedDispatcher`; `EffectsStore.restart()` | `effects_schema.py:73-230`; `effects_owner.py`; `effects_dispatcher.py:66-143`; `effects_store.py:1178-1190, 1626-1720, 1756, 1913` | `effect_attempts.operation_id` and `idempotency_key` are both UNIQUE. `outcome`, `usage_state` and `stop_state` record `unknown` separately. The approval surface is pinned to `native-responsibility-http-v1`, and only one live approval per action is allowed. Restart moves approved approvals to `needs_fresh_review`. **No provider adapter exists.** |
| Idempotency keys | `effect_attempts.idempotency_key` (= operation_id); `study_review_guidance.last_command` fingerprint with `version + 1` replay; `n6_occurrences UNIQUE(key, slot_at)`, `UNIQUE(key, occurrence_id)` | `effects_store.py:~1660-1710`; `study_review_ledger.py:595-600`; `occurrence_schema.py:80-90` | The occurrence slot key is the existing **occurrence identity** seam. |
| **Cost accounting** | `decide_claim`, `forward_capacity`, `settle_leg`; `accounting_reservations/legs/settlements/late_evidence/overruns`; `effect_charges` + `effect_charge_events`; `study_review_usage` (real output-token reservation); `llm_calls` (interactive) | `accounting.py:368-479`; `ledger.py:547-690`; `effects_schema.py:173-198`; `study_review_ledger.py:116-127`; `services/llm/usage_ledger.py:58` | Three disjoint meters, with no common payer, run or parent. Only `study_review_usage` holds real tokens. |
| Worker transport | 127.0.0.1 HMAC listener; `worker-isolation` import contract | `responsibility_worker_listener.py`; `.importlinter:65-80` | Loopback only: no remote worker or enrolment. |
| Projection and continuity | `ResumePlaces` (`continue.sqlite3`); `/api/continue`; `_exact_detail` custody | `resume_places.py:25-62`; `continue_targets.py`; `study_reviews.py:515` | The canonical "reopen the exact revision" mechanism. |
| Change feed | `changes`, `scope_heads`; `StreamRegistry`; SSE `/events` | `ledger.py:299-303, 1771`; `responsibility/stream.py` | Per (account, workspace); no global learner event stream. |
| Proactive candidate | `LearningOfferService.evaluate_once`, `scan_signals`, `LearningOfferStore.evaluate`, `daily_reservations` | `learning_offers.py:198-248`; `learning_offer_store.py:32-54` | Local, no model, with shadow and holdout. The source-revision staleness check is `_current_signal` (`:404`). |

---

## Mismatches (doc against code; code at HEAD wins)

1. **CAP §8-9 (`aven-coworker-implemented-capabilities.md` L108-126)** presents routines and governed memory as Work tools. **Code:** the product container never injects `occurrence_clock`, so these bindings raise `occurrence_clock_unavailable` and the owner fails to open (`owner.py:405-406`; `container.py:293-302`). The product-state doc and user guide state this correctly. CAP does not.
2. **CAP §5 (L80)** lists five usage labels. **Code:** these are the level-3 set only (`AccountingSection.tsx:60-68`). Levels ≥ 4 use the Allowance set (CA C3).
3. **INV (L50) B1 = "D"** and **PRA (L31) "Proactive discovery D"** have no mention of Study Suggestions or Private Study Review (0 matches in the inventory). **Code:** the adult shadow/holdout offer pilot and the review pilot exist (`learning_offers.py:39-71`; `study_review.py:106-126`). Both docs are pinned to `b16f374` and stale.
4. **AUD §8 (L61-63)**: "A completed review by itself supplies no recorded evidence that the learner later solved a new problem independently." **HEAD** records a private unaided check response 12 h later (`study_review_guidance.py:10, 126-131`). It remains outside native Mastery and Practice, and the check question was generated from the same source, so it is weaker than a native independent assessment. The claim holds for **native** evidence and is outdated for **any** evidence.
5. **IS L18 "Continue … Verified"** does not state that Continue requires native auth. **Code:** it returns 404 when `payload is None` or a device credential is used (`continue_targets.py:76-79`).
6. **Plan L16 "one live model run" / IS L19-21** imply a live study-review result. **CA 6.2** marks it NOT VERIFIED on Linux. All Linux replays used the fixture model (plan "Linux replay, 2026-11-23"). Treat L3 as doc-only on Windows.
7. **AUD links** for `study_reviews.py`, `study_review_ledger.py` and `continue_targets.py` point at e796dd1 lines that have drifted (see §3 row 29). The links are pinned, so this is not an error, but anyone reading HEAD must re-resolve them.
8. **CAP §1 / CA C2**: "no scheduled assignment from that send" is contradicted by code. Cron is always mounted in Chat (`tool_composition.py:269-275` per CA). HEAD now shows the notice (`CompanionConversation.tsx:272-279`).
9. **AUD §7 (L52)** says Private Study Review is "a distinct live pilot on top of the owner". **Code:** it does not depend on the owner's *mode*. It uses only the owner's topology and storage qualification (`owner.py:292-319`), so it runs with Responsibilities `off`. "On top of the owner" overstates the coupling.
10. **Handoff brief** pins the analysis to `d5c45ac`. **The checkout is `d28a022`**, which adds research docs only (`git diff --stat d5c45ac HEAD`: five files under `spec/egm/personal-learning-agent/research/`). No code mismatch.

---

## Gaps and risks

**Execution and durability**
- **G1. No parent execution.** `execution_supported` is a literal `False`, and no public command reaches `planning` or `running`. Any durable learner work must add an admission path. The study-review ledger, not the parent ledger, is today's only executing template. [code]
- **G2. No due-time wake.** The guided check has no scheduler or notification. "Due" is computed on read. A learner who never reopens Continue never sees it. Cron is the only wall-clock scheduler, and it carries the rearm defect (§2b) and no authority model. [code]
- **G3. Single-process assumption everywhere.** The owner thread, in-memory `LeaseTable`, in-process study-review worker, 127.0.0.1 worker listener and process-local partner start lock all assume one process. Multi-worker plus Redis silently disables the review pilot: the `ProfileError` is swallowed at `study_review.py:367-368`. Meanwhile Study Suggestions scans run in every process. [code]
- **G4. The study-review lease is not renewed** (fixed 180 s). The bound is 2 × 65 s provider calls plus reads. A slow source read or SQLite contention can let a second claim start while the first call is in flight. The attempt cap of 3 and `stop_not_confirmed` limit the damage. Duplicate provider spend is possible. [inference from `study_review_ledger.py:669-713`; `study_review.py:31-32`]

**Access and eligibility**
- **G5. Student eligibility barrier.** `preset == "learner"` or `learning_policy is not None` gives `access_denied` in both the foreground and background checks (`container.py:124-125, 206-207`). Pilot membership is "adult" by operator assertion only (`study_review.py:98`). [code]

**Fixture separation and evidence**
- **G6. Fixture code in the product package.** `u2_fixture` is imported by production modules with no import-linter fence. `turn_fixture` can replace the LLM client by env var. The separation depends on operators. [code]
- **G7. Browser audits stub shell reads.** "Packaged browser passes" are L2 evidence and do not show that the shell plus the pilot work against real settings, sessions and courses. [code: `responsibility-accounting.audit.ts:136-150`]

**Accounting and governance**
- **G8. Three disjoint cost meters** (`llm_calls`, responsibility fixture units and effect charges, `study_review_usage` tokens). There is no payer, run or parent roll-up and no money. [code]
- **G9. Chat-created schedules bypass governance.** They are partner- or account-wide keyed, carry no workspace in the key, and replay without an actor for Partners. The new UI notice is the only control. [code]
- **G10. Evaluation window design.** The fixed 2 h + 30 min window and `synthetic_uids` make the responsibility ledger unusable as a durable store for real users without a new profile type. [code]

**Deployment**
- **G11. Deployment matrix.** PocketBase, macOS, Docker Desktop bind mounts, auth-disabled local mode and multi-worker setups cannot run the review pilot. Linux Docker with a bind-mounted ext4 volume is plausible but **unverified**. [inference]

**Environment notes for this run**
- **G12.** I did not run any live-provider test (`test_study_review_live.py`), Playwright packaged audit, Windows computer test or PocketBase path. Responsibility pytest needs `DEEPTUTOR_HOME` set **before** pytest starts and `--confcutdir=tests/responsibility` (`tests/responsibility/conftest.py:1-27`). The first attempt without it errored at setup, which was harness use, not a product defect. [test-run]

**Test runs (this session, all on HEAD)**

| Command (abridged) | Result |
|---|---|
| `DEEPTUTOR_HOME=… pytest tests/responsibility/test_study_review_{guidance,ledger,execution,learning_source,source}.py test_lifecycle.py test_access.py test_occurrence_policy.py --require-qualified-storage --confcutdir=tests/responsibility` | **225 passed** (7.0 s) |
| `… test_effects_{domain,ledger,owner}.py test_accounting_{domain,ledger,owner}.py test_ledger.py test_owner.py test_handoff_{ledger,domain}.py test_u2_worker.py test_occurrence_store.py` | **408 passed** (21 s) |
| `… tests/api/test_continue.py tests/app/test_multiworker_turn_reply_after_queue_drop.py tests/app/test_waiting_turn_recovery.py tests/services/cron` | **45 passed** |
| `… tests/services/test_learning_offer_store.py tests/app/test_learning_offer_signals.py tests/api/test_learning_offers.py` | **24 passed** |
| `… tests/responsibility/test_{http,effects_http,occurrences_http,memory_http,u2_http,integration,stream,handoff_listener}.py` | **135 passed** (124 s) |
| `… tests/services/web_source/test_sync_scheduler.py` | **10 passed** |
| `web: npx vitest run` with 19 specs listed: `companion-*`, `guided-review`, `learning-offers`, `responsibilities-page`, `responsibility-*`, `study-review*` | **18 files, 622 tests passed** |
| `scratchpad/r5/cron_rearm.py` | Cancel during run, then the job is re-inserted (rearm confirmed) |
| `scratchpad/r5/partner_key.py` | A second partner chat lists and cancels the first chat's job |
