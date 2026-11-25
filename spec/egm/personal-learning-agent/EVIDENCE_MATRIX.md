# Evidence matrix: merged comparative-study candidates

Status: research consolidation for [ARCHITECTURE.md](./ARCHITECTURE.md). Date: 2026-11-25. This document adds no new design. It merges the two study matrices (R1 rows E1-E24, R2 rows F1-F24) into 29 consolidated candidate patterns (P1-P29), keeps every original row id so links from the architecture still resolve, and records the decision the architecture reached for each. Where the architecture is silent, the R1/R2 preliminary decision is carried and marked "preliminary".

| Item | Value |
| --- | --- |
| AVEN code analysed | `d5c45ac9847825fe6f66d95a0bcca4561b3591bd` (`work`), code-equal to `b63d235e9a123eac245c2dc1d472c529c7dd600f`. Later commits through `06cadbd` add research documents only. |
| Audit base | `e796dd104a07920a41fd212573d62e6f6730cd59` |
| Inputs | [R1](./research/R1-studies-aionui-opendots-openduet.md) §5-§8, [R2](./research/R2-studies-openfuse-superbot.md) §3-§5, §8-§9, [R7](./research/R7-completeness-critic.md) §1b S12 (the request for this merge), [ARCHITECTURE.md](./ARCHITECTURE.md) §19 and §0.2 |
| Authority for decisions | ARCHITECTURE.md. The "decision" column quotes its §19 cross-reference and the section that carries the detail. |
| Screenshots | Not re-viewed by this editor. §4 carries R2 §3 and R1 §8.3 and keeps them apart from source evidence. |

## 0. How to read this document

### 0.1 Evidence tags

| Tag | Meaning |
| --- | --- |
| [code] | Read in AVEN source at HEAD. |
| [test-run] | Ran and observed. All test runs below were made at code-equal HEAD. |
| [test-exists] | A test exists and was not run by the author of that claim. |
| [doc] | Stated only in a document, spec or report. |
| [study-source] | The comparative study cites upstream source. The upstream file was not opened by this programme. |
| [upstream-verified] | A programme investigator fetched the pinned upstream file and confirmed the claim (R1-U1..U9, R2-U1..U8, §0.3). |
| [study-screenshot] | A screenshot, capture or harness image. Establishes an affordance only. |
| [inference] | Reasoning from code or documents, not executed. |
| [decision] | A design choice of this proposal. |

### 0.2 Three evidence levels for capabilities

| Level | Name | Meaning |
| --- | --- | --- |
| L1 | Frontend affordance | A control, route or flag exists. |
| L2 | Controlled receiver or fixture | A fixture model, fake receiver, synthetic clock or stubbed shell passes. |
| L3 | Live capability | The behaviour was observed in a deployed topology with real providers. |

No row in this matrix reaches L3 for durable recovery, takeover, remote screens or external effects, on the study side or on the AVEN side. The "evidence class" column states the study-side class. The AVEN column states the AVEN level in parentheses.

### 0.3 Upstream verification index

These were fetched at the pinned revisions by R1 and R2. Their ids are namespaced here because both reports used U1..Un.

| Id | Pinned file | Confirmed |
| --- | --- | --- |
| R1-U1 | OpenDuet `openbot/server/src/work/queue.ts` @ `55f1ef1` | `select ... for update skip locked`; leases on the database clock; offer is insert `onConflictDoNothing` on `(kind,key)`; attempts capped; finish and release fenced by owner and `lease_until > now()`; `pg_notify` is a latency hint only. |
| R1-U2 | OpenDuet `approvals/store.ts` L144-255 | `decide()` in one transaction, `allow_always` inserts a rule row; `consume()` rechecks the action digest and re-reads the rule `FOR SHARE`; compare-and-set `approved` to `consumed`. |
| R1-U3 | OpenDuet `routines/sweep.ts` L130-480 | Offer before the clock compare-and-set, key `routineId:minuteKey`; stale stamps advance from now without offering; dispatch timeout leaves the run row open. |
| R1-U4 | OpenDuet `proactive/store.ts` L370-420 | `claimDue` advances `next_run_at` before the offer; `recordRun` overwrites latest status with no run ledger. |
| R1-U5 | OpenDuet `delivery/router.ts` L425-470 | Outbox row found `running` becomes `unknown`; queued row re-authorises scope. |
| R1-U6 | OpenDots `src/server/pages.ts` L135-203 @ `0d043ba` | `createReviewed` in `BEGIN IMMEDIATE`; receipt keyed `(threadId, toolCallId)`; same receipt with a different draft returns 409. |
| R1-U7 | OpenDots `src/server/store.ts` L150-300 | Expired lease becomes `interrupted`, no automatic re-execution; next due is finish time plus interval; `fail` does not schedule the next repeat. |
| R1-U8 | AionCore `crates/aionui-cron/src/service.rs` @ `47e66d0` | 60 s lease, 20 s heartbeat; resume marks missed on the job row, does not run; `run_now` returns the conversation id first. |
| R1-U9 | AionCore `022_cron_execution_dedup.sql` | `cron_job_runs UNIQUE(job_id, scheduled_at)`; statuses have no `missed`. |
| R2-U1 | OpenFuse `engine/worker.ts` @ `67580f1` | SQL compare-and-set claim, 60 s lease, heartbeat every lease/3, guard before every checkpoint; no retry cap. |
| R2-U2 | OpenFuse `actions.ts` | Review hash over input, connection, target and target version; 30 min expiry; activity row written before dispatch; `outcome_unknown` on ambiguous error. |
| R2-U3 | OpenFuse `computer.ts` | 180 s per-owner lease; receipt inserted `running` before dispatch; two-phase stop; no field records human control. |
| R2-U4 | OpenFuse `mobile/browser-tool-card.tsx` | "Take control" is a local open with no server call and no handback. |
| R2-U5 | OpenFuse `engine/service.ts` | Deterministic task id from request id; cap check and insert not atomic; notice keys `task-done:{id}`, `task-error:{id}:{attempts}`, `review:{actionId}`. |
| R2-U6 | Superbot `server/src/runner.rs` @ `652e100` | Startup turns `running` rows to `done` with an interruption bubble; process-local waiters; session pointer keyed by bot id only. |
| R2-U7 | Superbot `server/src/cron.rs` | `routine_ran()` is called before the input is inserted, with no transaction. |
| R2-U8 | Superbot `web/app.js` | `setTakeover` toggles a shield only; drafts are never hydrated from `bot.draft`. |

Not fetched, so [study-source] only: AionCore Team scheduler and executor; OpenDots voice, Slack and connections, `dot-agent.ts`; OpenDuet brief and first-day transactions, responsibilities store, task projection, computer gateway, credentials; OpenFuse `db.ts` startup marking and `model.ts` prompt rebuild; Superbot `screen.rs` and `main.rs` auth.

### 0.4 Decision key

| Value | Meaning |
| --- | --- |
| Adopt | Take the mechanism as the study has it, or AVEN already has an equal or stronger form. |
| Adapt | Take the mechanism and change its semantics. |
| Defer | Valid, but not before a named later slice or owner decision. |
| Reject | Do not use. |
| preliminary | The architecture does not decide this row. The R1/R2 preliminary decision is carried. |

Section references (§n) in the decision column are to ARCHITECTURE.md.

---

## 1. Merged candidate patterns

Products abbreviations: AU = AionUi/AionCore, OD = OpenDots, OU = OpenDuet, OF = OpenFuse, SB = Superbot. Study citations use the study file and section id as written in R1/R2 (`aionui/backend §AION-03` means the AionUi backend study).

| id | source rows | pattern | products and study § | upstream verified? | frontend journey | actual state owner | execution and failure semantics | evidence class | AVEN equivalent or gap (file:line) | decision | trade-off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | E1, E4, F12 | Occurrence identity (schedule id plus slot) written before the work and in one transaction with the queued work | AU `aionui/backend §AION-03` step 2; OU `openduet/backend §DUET-ROUTINE` ¶2; SB `superbot/backend §SB-05` and architecture "Schedule tick" (the contrasting ordering) | Yes: R1-U9, R1-U8 L50-52, R1-U3 L176-200, R2-U7 | J-A2; J-U4; SB-J4 and `routine-paused.png` | AU: SQLite `cron_job_runs`. OU: Postgres `work_items`. SB: SQLite `routines.last_run_at` | AU: duplicate timer ticks collide, remote effects unfenced. OU: a crash between offer and compare-and-set collides on the same key. SB writes `last_run` before the input row, so a crash skips the occurrence and a DST repeat can fire twice. | [upstream-verified]; upstream tests cited, not run | `n6_occurrences UNIQUE(key,slot_at)` at `deeptutor/services/responsibility/occurrence_schema.py:86` [code] (L2, fixture only: the product container passes no occurrence clock, `owner.py:405-406` [code]). Legacy cron has no occurrence identity and writes state after the run: `deeptutor/services/cron/service.py:367-399`, upsert at `:399` [code]. | **Adopt** for every scheduler; legacy cron repaired or retired (§6.2, §15.3, §19) | Legacy cron jobs need migration. N6 has no product clock until S2. |
| P2 | E2, E3 | Late and missed slots: a grace window, an explicit "missed, not run" record, advance from now | AU `aionui/backend §AION-03` table row 2; OU `openduet/backend §DUET-ROUTINE` ¶2 | Yes: R1-U8 L1408-1450, R1-U3 L160-200. R1-M1: AionCore marks `missed` on the job row only, not in the run ledger | J-A2 re-entry; J-U4 | AU: job row plus a conversation tip. OU: Postgres routine clock | No catch-up run. The schedule advances from now. | [upstream-verified] | N6 records `suppressed/grace_elapsed` in the ledger: `occurrence_store.py:1077` [code]; grace in `occurrence_policy.py:64-65` [code]. Legacy cron "run once now" after downtime: `cron/service.py:306` (comment) [code]. | **Adapt**: notices only, never learning due-ness; one coalesced Inbox count (§6.3, §19) | A missed notice is not replayed, so the learner relies on the native schedulers for due state. |
| P3 | E11 | Repeat interval measured from successful completion; failure stops the repeat | OD `opendots/backend §DOTS-02` | Yes: R1-U7 `finish` and `fail` | J-D2 | OD: local SQLite task row | Failure halts recurrence silently until requeued. | [upstream-verified] | Legacy cron recomputes next run from now regardless of status: `cron/service.py:395-399` [code, per R1]. | **Reject** for learning reminders (§6.3, §19). R1 preliminary: adapt for effectful jobs. | A failed run must never silently end a review cadence. |
| P4 | E5 | Database-clock leases with `skip locked` for a multi-replica queue | OU `openduet/backend §Physical state` | Yes: R1-U1 | none | OU: Postgres `work_items` | Clock skew cannot double-run; attempts capped. | [upstream-verified] | SQLite single writer plus fence. `deeptutor/runtime/background_leader.py` [code]; `effects_schema.py:109` (`owner_incarnation`, `fence`) and `:145-146` (`owner_fence`, `operation_id`) [code]. | **Defer** until OD-16 (§4.5, §19) | Adequate for the single-host profile. A second host reopens D03 and D06. |
| P5 | F2, E12 | Guard before every write: SQL compare-and-set claim, heartbeat, a stale worker fails its next write; revalidate authority during a run | OF `openfuse/backend §Durable execution`; OD `opendots/backend §DOTS-01` ¶3 (100 ms policy-snapshot poll) | F2: yes, R2-U1. E12: no (`dot-agent.ts` not fetched) | OF Activity task card; J-D1 | OF: SQL task row. OD: local settings | A stale worker fails its next guarded write. A call already sent can still complete. The run row and task row are separate writes. | F2 [upstream-verified]; E12 [study-source] | `responsibility/leases.py:1-7` is an in-memory `LeaseTable`; the durable fence is in the ledger [code]. Parent `control_version` and `scope_version` are pinned on preparations and approvals: `effects_schema.py:107-112, 129-136` [code, per R1]. Study-review lease is 180 s and never renewed (R5 G4) [code]. | F2 **Adopt** (guard hook, §7.4, §19). E12 **Adapt**: recheck at checkpoints and tool boundaries, not by polling (§7.4). | In-memory leases give no cross-process reclaim: acceptable in the qualified single-worker profile, a blocker for a separate worker host. |
| P6 | E6, F4 | One active run per key, enforced by the database, not by a RAM queue | OU `openduet/backend §DUET-ROUTINE` ¶3 (the duplicate-run gap); SB `superbot/backend §SB-01` steps 1-2 | Yes: R1-U3 L411-475; R2-U6 recover | J-U4; SB-J1 | OU: `routine_runs`. SB: RAM queue plus SQLite `messages.status` | OU: redelivery of a leased firing can create a second run row. SB: serial FIFO per bot, no request key, no global cap. | [upstream-verified] | `n6_one_active_run` unique index on `u2_runs`: `occurrence_schema.py:91` [code]. Effect attempts: `operation_id UNIQUE` and `idempotency_key UNIQUE`, `effects_schema.py:146` [code]. | **Adopt** as a partial unique index (§13.4, §19). Rejecting SB's shared workspace across agents is preliminary (R2 F4; consistent with R2 C1). | The constraint rejects legitimate parallelism per key by design. |
| P7 | F1, E9, F7 | Idempotent admission: client key to deterministic work id; read the receipt before deciding; command receipt written before dispatch, changed body under the same id returns 409 | OF `openfuse/backend §Durable execution`, `§Docker and optional E2B`; OD `opendots/backend §DOTS-04` and `frontend §DOTS-04` | Yes: R2-U5, R2-U3, R1-U6 L135-203 | OF-J2 step 1; OF-J4; J-D4 | OF: SQL `records`/`receipts`. OD: local SQLite `page_reviews` | Repeat returns the existing row or receipt. OF cap check and insert are not atomic. SB has no request key. A changed draft under the same receipt returns 409 and deletion never recreates the page. | [upstream-verified] | `effect_command_receipts PRIMARY KEY(scope, principal, command_id)` `effects_schema.py:219-221`; `n6_commands` with fingerprint `occurrence_schema.py:124-130`; study-review receipt re-read `deeptutor/api/routers/study_reviews.py:381-394`; `n8_commands` `computer_store.py:290-293` [code, per R1/R2]. Turn admission dedupes by client id: audit L36 [doc]. | **Adopt** (F1 persisted with the draft, §11.5; E9 §10.3, §11.5; F7 §7.5, §7.7; §19) | The client key must survive reload. Put the quota in the same transaction as the insert, unlike OF. |
| P8 | E10, F6 | Interrupted or unknown outcome: no automatic re-execution, no blind retry, the owner reconciles | OD `opendots/backend §DOTS-02` failure table; OF `openfuse/backend §Review and connector contracts` | Yes: R1-U7 L210-249, R2-U2 catch branch. The `db.ts` startup marking is [study-source] | J-D2; OF receipt UI | OD: local task and run rows. OF: SQL `actions` | OF provider-then-cache writes can record `failed` though the provider succeeded. | [upstream-verified] and [study-source] | `effect_attempts.outcome` includes `unknown`, `effect_lookups` `effects_schema.py:144-172` [code]; computer runs have `interrupted` `computer_schema.py:7`; orphan turns become `FAILED/WORKER_LOST` retryable `runtime/coordination/recovery.py:45-100` [code]; reconciliation filter `inbox_models.py:12` [code]. AVEN already adds lookup and a reconciliation Inbox beyond both studies (L2, fake receiver). | **Adopt** (§7.5, §7.7, §19). For pure tutoring turns a re-run is safe but is labelled a new attempt (R1 C1). | A lookup needs a provider query capability, declared per adapter. |
| P9 | E7, F5 | Consume-once exact approval bound to a digest, with expiry, target version and a live linked task | OU `openduet/backend §DUET-APPROVAL`; OF `openfuse/backend §Review and connector contracts` | Yes: R1-U2 L144-255; R2-U2 (hash excludes task id and title) | J-U3; OF-J2 step 4 | OU: Postgres `approval_requests`. OF: SQL `actions` | Digest mismatch refuses; replay returns the stored result; consumed with no result is `unknown`. OF dispatches inside the approval HTTP request. | [upstream-verified]; upstream two-send fixture cited, not run | `effect_actions.digest`, `effect_approvals` with expiry, intended approver, record/scope/control/permission versions and `needs_fresh_review`: `effects_schema.py:123-143` [code]. Only `message.send` and `document.update` exist, receiver is `fake_effect_receiver.py:1-7` [code]. No `target_version` or `required_principal_role` field exists at HEAD [code, grep of `effects_models.py`]. (L2 only.) | **Adopt** (already richer); add `target_version` and `required_principal_role` (§10.2, §19) | Evidence is fixture-level until a real adapter exists (S5). |
| P10 | E8 | "Allow always" standing rule keyed by owner, bot, tool, effect and scope, re-read at consume | OU `openduet/backend §DUET-APPROVAL` | Yes: R1-U2 (`FOR SHARE` re-read) | J-U3 | OU: Postgres `approval_rules` | Deleting the rule blocks pending consumption. | [upstream-verified] | None. Approvals are per action with expiry; permissions can only be revoked: trigger `effect_permissions_revoke_only`, `effects_schema.py:88` [code]. | **Reject** for minors and class audiences; owner decision for adults (§10.2, OD-9, §19; R1 C4) | Fewer prompts against consent drift. |
| P11 | F3 | Recovery re-plans from saved task state and never continues the model loop | OF `openfuse/backend §Durable execution` ¶ "For open-ended delegated work" | Partly: R2-U1 shows requeue; the prompt rebuild is [study-source] | OF task reopen | OF: task checkpoint plus run events | Fresh run id, original prompt, saved answers, 5 min watchdog. Without an explicit outcome the worker asks for follow-up. | [study-source] | Orphan turns fail `WORKER_LOST`: `recovery.py:45-70` [code]. Study review resumes at `verifying` when a draft exists: R3 §4.8 [code, synthetic-run]. | **Adopt** as `replan_from_checkpoint` (§8.4, §19) | Model work is repeated and metered per attempt. |
| P12 | F10 | Human-input wait as a process-local waiter with a timeout versus a durable `waiting_input` | SB `superbot/backend §SB-06`; OF §Durable | Yes: R2-U6 | SB-J2 | SB: RAM waiter plus SQLite card. OF: durable task state | On restart the waiter is lost and the answer becomes a new turn. Optimistic UI has no rollback. | [upstream-verified] | Turn `WAITING_INPUT` is recovered as failed: `recovery.py:49-53`; `ask_user` parks a coroutine on a process-local queue: `deeptutor/services/session/turns/executor.py:181-206` [code]. | **Reject** waiter-only semantics for unattended work; durable waiting blocker (§7.2, §19) | The attended chat path keeps its current turn semantics. |
| P13 | E21, F11 | Delegation between agents: team task board plus mailbox, or CLI peer request with watermark correlation | AU `aionui/backend §AION-04`; SB `superbot/backend §SB-04` | F11 yes: R2-U6. E21 no (Team scheduler not fetched) | J-A4; SB-J3 | AU: process locks plus team store. SB: peer and reply rows plus RAM waiters | SB: overlapping bubbles are misattributed, both lanes blocked while waiting, stop does not resolve the waiter. AU: crash replay for a mixed harness is open upstream. | E21 [study-source]; F11 [upstream-verified] | `deeptutor/services/subagent`, `task_board.py` exist, not traced [code, per R1]. `responsibility/handoff_models.py:69-83` models assignment and attempt statuses [code, per R2]. | **Adapt**: reject the watermark correlation; explicit parent-to-assignment requests in S4 (§17.5, §19). E21's first-slice deferral is R1 preliminary. | More schema in exchange for correct attribution. |
| P14 | E22, F9 | Human takeover: per-agent container with take and release, versus a client-only toggle with no ownership record | OD `opendots/backend §DOTS-03`; SB `superbot/frontend §SB-06`; OF `openfuse/frontend §Findings` "control mismatch" | F9 yes: R2-U4, R2-U8. E22 no | J-D3; SB-J2; OF-J3 | OD: supervisor plus Docker volumes. SB: RAM shield. OF: none | Agent can keep driving. Two viewers can both believe they control it. OF's "Pause and open browser" fences through the task lease only. No handback exists. | F9 [upstream-verified]; E22 [study-source] and [study-screenshot] | Server-side `owner_control`: `computer_store.py:317-320` and owner actions need `expected_revision` `:322-333` [code]. `computer_schema.py:5-7` statuses; web `features/responsibilities/ComputerSection.tsx:59-65, 571` [code]. L2, Windows AppContainer only; Linux NOT RUN (`computer_runtime.py:17-19`) [code]. | **Reject** UI-only takeover; server-side control interval (§9.4, §19; R2 C4). Persistent per-agent browser profile deferred (§9.1). | Takeover stops the agent rather than pausing it, so resuming means re-planning (P11). |
| P15 | F8, F21, F24 | Stop and control semantics: stop requested is not stop confirmed; compare-and-set task controls that clear the lease; chat Stop and task Cancel are separate | OF `openfuse/backend §Docker`, `§Durable execution`, `§Architecture and ownership`; SB (contrast: Stop response precedes exit) | F8 yes: R2-U3, R2-U6. F21 yes: R2-U5. F24 no | OF-J4; SB-J1 Stop; OF-J1 versus Activity | OF: computer lease row, SQL task. SB: process group | OF records stop intent before stopping, so a concurrently exiting command is not read as success. SB sends SIGTERM and returns before exit, with no confirmation. | F8, F21 [upstream-verified]; F24 [study-source] | `computer_models.py:24-34, 56-61` (`stopping`, `cleanup_required`, stop witnesses); `_stop` `computer_store.py:490-504`; cancel and withdraw rules `:300-312`; chat `cancel_turn` `deeptutor/app/service.py:518` [code]. | F8, F24 **Adopt** (§7.4, §7.6, §11.1, §19). F21 not listed in §19: **preliminary adopt**; §7.5 already treats a retry as a new attempt. | A third UI state ("stopping, not confirmed"); users must learn two controls, mitigated by linking a reply to its work item. |
| P16 | F20 | Isolated browser worker as a separate service with its own egress proxy, caps and persistent profiles | OF `openfuse/backend §Search and browser worker` | No | OF-J3 | OF: worker disk | Profiles survive restarts. The import mapping has a crash window. | [study-source] | `computer_runtime.py:15-30` (`sealed_fixture`, Windows AppContainer worksheet); `computer_models.py:36-53` capability names incl. `persistent_profile` and `profile_handoff` (not qualified) [code]. | **Adapt** for placement tiers P3-P4; defer persistent profiles (§9.1, §19) | A second service to operate. Persistent profiles carry learner session state across tasks, a shared-device and credential risk for minors. |
| P17 | E16, F14, E17 | Opt-in suggestions saved before shown with a source-read evidence pointer; accept creates deterministic work | OU `openduet/backend §DUET-RESEARCH`, `§DUET-TASK` ¶1; OF `openfuse/backend §What starts work`, `frontend §OF-FE-CONTEXT` | E16 partial (R1-U4, claim side). F14 partial (R2-U5). E17 no | J-U2; OF Ideas tab | OU: Postgres settings, suggestions, task row. OF: SQL `ideas` | OU: lost-cycle window and latest-status only; an accepted suggestion can exist without a queued turn. OF: concurrent accept preserved by compare-and-set. | E16 [upstream-verified] (partial); E17, F14 [study-source] | Offers carry `revision`, `evidence_id`, `evidence_at`; actions `open, snooze_hour, snooze_tomorrow, dismiss, already_know, wrong_topic, stop_kind, undo`; phases `shadow, visible, holdout`: `deeptutor/services/learning_offer_store.py:14-26` [code]; evaluation `deeptutor/app/learning_offers.py:198-248` [code]; 24 tests passed [test-run R5]. L2, live-capable, no consented cohort. Offer to review admission: `study_reviews.py:306-436` [code, per R1]. | E16, F14 **Adopt** (existing offers, §6.1, §19). E17 not listed in §19: **preliminary adapt**, create the review record and its queued work in one SQLite transaction. Rejecting the random-id cycle and OF's mailbox keyword scan is R1/R2 preliminary (R2 C2). | AVEN already exceeds both on per-revision evidence and the shadow phase. |
| P18 | E15 | Chat-open daily brief claimed server-side per channel and date | OU `openduet/backend §DUET-BRIEF` | No | J-U1 | OU: Postgres claim plus work offer | A claim is not a produced brief. No Chat open means no brief. A model fallback triages "needs action". | [study-source] and [study-screenshot] (publisher image) | `daily_reservations(phase, day, offer_id)` `learning_offer_store.py:54-57`; cap 1-3 `:79` [code, per R1]. | **Defer**; any future "today in your studies" card lists native due items only (§6.4, §19; R1 C5) | Avoids presenting a model inference as a settled assessment. |
| P19 | E18, F18 | Server-computed status with documented precedence; snapshot plus ordered-cursor re-entry | OU `openduet/backend §DUET-TASK` ¶3; SB architecture "SSE and hydration"; OF `openfuse/frontend §Findings` | F18 yes: R2-U8. E18 no | J-U2; SB-J1 reload; OF-J1, OF-J2 | OU: server projection over several tables. SB: RAM. OF: Intelligence plus two REST snapshots | SB can miss events between fetch and subscribe and ignores the draft on reload. OF has split freshness across three surfaces. | F18 [upstream-verified]; E18 [study-source] | `read_events(turn_id, after_seq)` `runtime/coordination/protocol.py:28-30`; `deeptutor/api/routers/book.py:1506-1626` [code, per R2]; `web/features/responsibilities/handoffModel.ts`, `ledger.py` projections [code, not traced]. | **Adopt** (§11.1, §11.3, §19). Reject SB's reload-on-lag. | Event retention per work item. |
| P20 | E19, F15 | Notice and outbox ledger: deterministic notice keys, reauthorise before send, a `running` row found later becomes `unknown`, no blind retry | OU `openduet/backend §DUET-DELIVERY`; OF `openfuse/backend §Notifications and memory` | Yes: R1-U5, R2-U5 | J-U3; OF bell and inbox | OU: Postgres inbox and outbox. OF: SQL `notifications` | Provider acceptance is not a final receipt. OF is at-least-once, deduplicated by key, in-app only. | [upstream-verified] | `n6_notices` (`occurrence_id UNIQUE`, `occurrence_schema.py:106`) and `n6_effect_links` to `effect_intents` [code]; `inbox_models.py:12` filters [code]. | **Adopt** (§7.9, §10.3, §19), adding a per-attempt error key so a retry can re-notify | Notice volume must respect quiet hours and interruption budgets. |
| P21 | E24 | Client-local attention cues (unread, local claim) | AU `aionui/frontend §Application surfaces`; OU `openduet/frontend §DUET-BRIEF` | No | J-A1; J-U1 | Browser storage | Two clients disagree about what is new. | [study-source] | Notices are server-side: `n6_notices.acknowledged_at` [code, per R1]. | **Reject** for anything a learner must see on another device (§6.4, §19) | None material. |
| P22 | E20, F22 | Authority for unattended and harness-run tools: a resolved smaller mode versus wholesale delegation through bypass flags | AU `aionui/backend §AION-05`; SB `superbot/backend §SB-06` | E20 no. F22 partly (prompt wording not fetched) | J-A2 | AU: job row plus runtime. SB: harness process | AU scheduled consent is not interactive consent. SB: any tool, any time, in the shared workspace. | [study-source] | `runtime/providers/authorize.py:26`, `runtime/agentic/tool_arg_guard.py`, scoped registry allowlist `scoped_registry.py:176` [code]. Legacy cron chat jobs bypass model grants, tool whitelist, learning policy and workspace: `cron/executor.py:123-196` [code, per R3 M4]. | E20 **Adapt** as `UnattendedToolProfile` (§8.5, §19). F22 **Reject** (§8.4, §19). | A learning platform with minors cannot delegate authority to a prompt. |
| P23 | F17 | Typed harness adapter contract with declared capabilities | SB `superbot/backend §SB-03`; OF `openfuse/backend §Runtime and harness interoperability` | Yes: R2-U6 (session pointer) | SB model bar | SB: `bots.session_id`. OF: Intelligence | SB: a late session event after a harness switch overwrites the pointer. OF's `agui` branch drops product tools. | [upstream-verified] and [study-source] | `runtime/agentic/loop.py:84, 178`; `runtime/agentic/usage.py:13`; `services/model_selection/runtime.py:32-46`; `scoped_registry.py:105`; `computer_runtime.py:33-34` (`missing_capabilities()` for computers) [code, per R2]. | **Adopt** a typed capability descriptor with a dispatch generation on every session pointer (§8.2, §19; §0.2 item 6) | One migration field; adapters that cannot report checkpoints are attended-only. |
| P24 | E14, F23 | Single-operator identity and channel-human to owner mapping | OD `opendots/backend §DOTS-06`, `§DOTS-01`; SB `superbot/backend §SB-01`; OF `openfuse/backend §Identity` | No | J-D1; sign-in | Process and environment | Every allowlisted human acts as one owner. No per-user scoping. | [study-source] | `deeptutor/multi_user/guardians.py:95, 161, 203`; `api/routers/multi_user.py:19-44, 110-117` [code, per R1/R2]. Scheduled Partner replay uses `sender_id="cron"` with no linked actor: `cron/executor.py:90` [code, verified]; partner-wide cron key `cron/service.py:68` [code, verified]. | **Reject** as an identity model (§5.1, §19; R1 C3). E14's secondary idea, a channel surface without approval UI routes consequential actions to the web Inbox, is carried as **preliminary adapt**; §7.1 makes channels propose-only. | Every pattern taken from these products must gain account, workspace and role keys. |
| P25 | E13 | Text and voice share one thread; voice delegates to the same turn path; durable call receipt plus summary | OD `opendots/backend §DOTS-05` | No | J-D1 | OD: Intelligence thread plus local receipt rows | Restart loses the live call but keeps the receipt. | [study-source] and [study-screenshot] (UI capture only) | `deeptutor/services/voice/*` exists; no call-receipt pattern located [inference]. Coworker voice is L1 plus vitest, not live (claims audit L63 [doc]). | Not listed in §19: **preliminary defer**. §0.2 and §10.2 require no chat or voice "yes" for approvals. | If voice tutoring proceeds, write a receipt and summary into the same session and never treat voice turns as independent evidence. |
| P26 | F16 | Personal memory with per-row provenance and explicit forget, versus agent-edited free-form files | OF `openfuse/backend §Notifications and memory`; SB `superbot/backend §SB-02` | No | OF Apps memory; SB "Give it a job" | OF: SQL rows. SB: files with no SQL link | OF forget affects later reads only. SB deletion leaves files though the UI says memory is erased (R2-M4). | [study-source] | `deeptutor/services/memory/` and N7 governed memory `memory_schema.py:18-66` [code]. R8: seven writers, six mechanisms, so "one memory write owner" holds only in N7, which cannot reach Chat. Seen-set ignores later corrections (R8 M-1); deleted sources leave derived memory (R8 M-2) [code, synthetic-run]. | **Adapt** provenance and forget; add derived-view invalidation keyed by source revision (§5.5, §15.3, §19; R2 C6) | Correction and withdrawal must propagate, which neither product does. |
| P27 | F19 | HMAC-signed short-lived media and console links verified without a session lookup | OF `openfuse/backend §Identity and HTTP contract` | No | PDF reader; browser console | Signing key in `DATA_DIR` | A revoked session leaves links valid until expiry. Console links also allow input. | [study-source] | Effects HMAC (`responsibility/effects.py`, `effects_config.py`) and signed worker protocol (`api/responsibility_worker_listener.py`) [code, grep only]. | **Adapt**: recheck the current grant when served; a link never carries input authority (§9.3, §19; R2 C3) | One extra grant lookup per media request. |
| P28 | F13 | Source or page watch fenced on a baseline, with backoff and pause after repeated failure | OF `openfuse/backend §Watch behavior and limits` | No | Goals, watch detail | OF: task checkpoint, monitor row, pages row | Downtime leaves an observation gap with no reconstruction. | [study-source] | `services/web_source/scheduler.py` leased source jobs (audit L97 [doc]). No learner-facing course-change monitor exists. | **Adapt** for course-change monitors, fenced on source revision, not page hash (§6.2, S5, §19) | Change detection must respect source withdrawal. |
| P29 | E23 | Masked sign-in as a typed wait; the secret never enters chat | OU `openduet/backend §DUET-TOOLS` ¶2 | No | Sign-in card | Credential service plus gateway | Lifetime-bounded request. | [study-source] | `computer_store` operation `fill` (`computer_schema.py:114`) [code, semantics not traced]. | **Adopt** the principle (§9.2, §19); R1 preliminary defers the feature | No first-slice need. |

### 1.1 Source-row to pattern index

| Study row | Pattern | | Study row | Pattern |
| --- | --- | --- | --- | --- |
| E1 | P1 | | F1 | P7 |
| E2 | P2 | | F2 | P5 |
| E3 | P2 | | F3 | P11 |
| E4 | P1 | | F4 | P6 |
| E5 | P4 | | F5 | P9 |
| E6 | P6 | | F6 | P8 |
| E7 | P9 | | F7 | P7 |
| E8 | P10 | | F8 | P15 |
| E9 | P7 | | F9 | P14 |
| E10 | P8 | | F10 | P12 |
| E11 | P3 | | F11 | P13 |
| E12 | P5 | | F12 | P1 |
| E13 | P25 | | F13 | P28 |
| E14 | P24 | | F14 | P17 |
| E15 | P18 | | F15 | P20 |
| E16 | P17 | | F16 | P26 |
| E17 | P17 | | F17 | P23 |
| E18 | P19 | | F18 | P19 |
| E19 | P20 | | F19 | P27 |
| E20 | P22 | | F20 | P16 |
| E21 | P13 | | F21 | P15 |
| E22 | P14 | | F22 | P22 |
| E23 | P29 | | F23 | P24 |
| E24 | P21 | | F24 | P15 |

### 1.2 Merge notes

- Where one pattern carries several source rows with different decisions (P5, P14, P15, P17, P24), the decision column states each row's decision separately. Nothing was averaged.
- Rows the architecture's §19 does not list are E13 (P25), E17 (P17), F21 (P15), and the E14 owner-mapping half of P24. They carry the R1/R2 preliminary decision and are marked "preliminary" above.
- R1 E21 was "defer"; ARCHITECTURE §19 decides E21 together with F11 as "reject the correlation, explicit parent-to-assignment requests in S4". The architecture wins; R1's first-slice deferral is kept as a note in P13.
- R1 E22 was "adapt: per-run model with verified cleanup". The architecture decides it with F9 as "reject UI-only takeover, server-side control interval". Both agree on the per-run model.
- R2 §4 states AVEN tests were not run. They have since been run (§3.2). The AVEN equivalents are still tagged L2 because the passes use fixtures and stubbed models (R8 §5).

---

## 2. Counterexamples: where a reference pattern breaks under AVEN rules

Every counterexample names the AVEN rule it violates. AVEN rule sources are the handoff, the prior programme (R6 §4a) and code at HEAD.

| id | pattern and source | scenario | AVEN rule violated | evidence | disposition in ARCHITECTURE.md |
| --- | --- | --- | --- | --- | --- |
| R1 C1 | "Run again / try again" (P8: OD `action('run')`, OU "Try again") | A failed or abandoned delayed check is retried after the reference answer is visible. A retry that writes a `QuizAttempt` without `independent=False` is recorded as independent evidence. | Independent versus assisted evidence must stay distinct. Retries of assessment work are new attempts with explicit help and visibility provenance. | `QuizAttempt.independent` defaults to `True` (`deeptutor/learning/models.py:139` [code, verified at HEAD]); `independent and is_correct` counts as independently demonstrated (`learning/policy.py:110-121` [code, per R1]); guided review shows the reference in `comparison` and schedules the check 12 h later (`study_review_guidance.py:10, 122-131` [code, verified]). | Retry is a new attempt (§7.5, §7.3); native re-attempt with origin, aid and exposure provenance in S1 (§0.3) |
| R1 C2 | "Timeliness beats backlog" (P2: OU drops over 10 min late; AU marks missed) | A review falls due during a three-day absence and the slot is suppressed. If routine semantics owned review due-ness, the reminder and its queued work would be erased. | Notice timing and learning due-ness have different owners. A quiet window defers a notice but never moves a due date (§0.2 item 4). | `suppressed/grace_elapsed` `occurrence_store.py:1077` [code]; native schedulers `deeptutor/services/practice/scheduler.py`, `deeptutor/learning/scheduler.py` [code paths, contents not traced]; legacy cron "run once now" `cron/service.py:306` [code]. | P2 adapt: notices only (§6.3) |
| R1 C3 | Single-owner mapping (P24: OD Slack humans mapped to one `OWNER_ID`) | In a classroom channel a teacher and learners all write into one learner's thread. Teacher text enters the learner's evidence and memory. | Every inbound message resolves to an individual principal plus workspace before any turn. Teacher, learner and shared classroom resources stay separate. | `guardians.py:95, 161, 203`; singleton `scope(account, workspace)` `learning_offer_store.py:32-35` [code, per R1]. | Reject (§5.1); Partner cron key and actor repaired in S2 (§15.3) |
| R1 C4 | "Allow always" (P10: OU) | A minor installs "always allow sending my notes to the class". The rule outlives a later guardian or teacher policy change. | Sensitive and consequential interactions remain subject to current authorization and review (handoff product vision). No standing auto-approval for minors or audiences beyond the learner. | Per-action approvals expire and pin `permission_version` and `parent_scope_version`; revoke-only trigger `effects_schema.py:88, 129-143` [code]. | Reject for minors and class audiences; OD-9 for adults (§10.2) |
| R1 C5 | Model-triaged brief (P18: OU brief) | A model decides "you have mastered X, skip it" and the card looks like a settled assessment. | Facts, inference, activity, settled assessment and model summary stay distinguishable (handoff). | `openduet/backend §DUET-BRIEF` ¶3 [study-source]. | Defer; native due items only (§6.4) |
| R1 C6 | Per-owner suggestion dedupe (P17: OU Up next) | A hide in course A suppresses course B, or a withdrawn reading leaves queued offers. | A teacher withdrawal must invalidate queued offers that cite the source. Scopes stay per account and workspace. | Offers carry `revision` and `evidence_id` (`learning_offer_store.py:40-45`) but the store is per workspace [code + inference, per R1]. | Open question (R1 Q3); source-withdrawal invalidation §6.6 |
| R2 C1 | Shared workspace, OS user and `USER.md` across bots (P6/P26: SB) | A teacher-facing specialist and a learner's private agent share files and user facts on one host. | Private learner work, teacher work and shared classroom resources stay separate; working storage keyed by account and workspace and re-resolved at use. | `superbot/backend §SB-02` table, `§SB-06` ¶1 [study-source]; `multi_user` guardians and `age_band` [code]. | Reject shared storage; §13.3 data-ownership matrix |
| R2 C2 | Hash-approved reply by the operator (P9: OF permission-slip quick start; Ideas mailbox keyword scan) | A learner under the consent age taps Approve with a valid hash. The same keyword scan runs over a minor's mail. | The principal who may authorise an effect for a minor is the guardian or teacher, not the learner. Offers are consent-first and shadow-first. | `openfuse/backend §Document-to-reviewed-reply trace`, `§What starts work` [study-source]; `learning_offer_store.py` consent and shadow gating [code, per R2]. | `required_principal_role` added (§10.2); mailbox keyword proactivity rejected |
| R2 C3 | Signed links outliving revocation (P27: OF) | A student moves class or a guardian revokes teacher visibility. A minted link keeps working up to 15 minutes. | A teacher sees only permitted learner evidence, and revocation is effective. | `openfuse/backend §Identity and HTTP contract` [study-source, "Inferred" revocation gap]. | Adapt: grant rechecked when served (§9.3) |
| R2 C4 | Client-local takeover (P14: SB, OF) | A teacher observing and a student working in one session both believe they control it while the agent may still act. | Work counts as unaided only if the agent provably did not act. The learner's evidence record cites the control interval revision. | R2-U4, R2-U8 [upstream-verified]; `owner_control` `computer_store.py:317-320` [code]. | Reject; server-side control interval (§9.4) |
| R2 C5 | Cron ordering for spaced-review reminders (P1: SB skip, legacy AVEN repeat and re-arm) | Skip drops a due review. A repeat sends a duplicate notice during a minor's quiet hours or after consent withdrawal. | Consent withdrawal and interruption limits are policy, not cosmetic. | R2-U7 [upstream-verified]; `cron/service.py:274-286, 367-399` [code]; synthetic reproduction ([BRANCH_RECONCILIATION.md](./BRANCH_RECONCILIATION.md) row BR-E1). | Neither ordering: occurrence-keyed admission and consent recheck at dispatch (§6.2, §15.3) |
| R2 C6 | Memory forget that does not propagate (P26: OF) | A withdrawn accommodation or misconception label survives in a derived summary and affects later suggestions. | Correction and withdrawal propagate to derived views. | `openfuse/backend §Notifications and memory` [study-source]; AVEN gap: R8 M-1, M-2 [code, synthetic-run]. | Derived-view invalidation (§5.5, §15.3) |

### 2.1 Counterexamples the studies could not produce

None of the five products models minors, guardians, teacher and learner separation, or institution-managed access (R1 §8.8). Every counterexample above is therefore derived by applying AVEN rules to a pattern, not observed in a product.

---

## 3. Study limitations and inaccessible references

### 3.1 Limitations of the studies

| # | Limitation | Source | Effect on this matrix |
| --- | --- | --- | --- |
| 1 | OpenDots and OpenDuet are retired at the pinned revisions in favour of OpenBot skins that were not studied. | R1 §8.1 | Patterns are valid as mechanisms, not as evidence of current product practice. |
| 2 | No study ran a crash, sleep, restart or lost-response scenario. AionUi states a live multi-harness run with OS suspend and a pending external effect is unverified. OpenDuet used no server or provider accounts. OpenDots built locally: 345 of 352 upstream tests passed, 7 telemetry timeouts, and the local backend readiness probe timed out. | R1 §8.2 | Recovery rows are fixture-level or code-reading evidence. No row reaches L3. |
| 3 | Screenshots are publisher or annotated captures, or fixture captures, with unknown build or viewport. | R1 §8.3; R2 §3 | They establish affordances only (§4). |
| 4 | Accessibility is source intent only. Screen reader, focus restoration, real mobile rendering and keyboard behaviour are unverified in every study. | R1 §8.4 | No accessibility row. Superbot's narrow-chat capture shows a layout failure, which is a reject for layout (§4). |
| 5 | CopilotKit Intelligence (thread persistence, replay, lock, retention) is a black box for OpenDots, OpenDuet and OpenFuse. "Text and voice share a thread" and "thread replay continues the run" lack evidence. | R1 §8.5; R2 §9 | P25 stays preliminary; no AVEN design may rely on "replay continues the run". |
| 6 | Model-quality claims (OpenDuet triage) are benchmark-bound on synthetic inputs. | R1 §8.6 | P18 is deferred. |
| 7 | Study paraphrase can hide a material detail. R1-M1: AionCore's "missed" is on the job row, not in the run ledger. | R1 §8.7 | P2 cites the upstream file, not the paraphrase. |
| 8 | Single-tenant bias: OpenDots and AionUi are single-operator or host-centric, OpenFuse and Superbot are single-operator. Only OpenDuet models multiple users. | R1 §8.8; R2 §1 | P24 reject; counterexamples derived (§2.1). |
| 9 | The Grok Bot isolation contract (one Firecracker microVM per user) is vendor documentation, not Superbot code. | R2 §1.2, §9 | Treated as [doc] for a placement option only. Not credited to Superbot. |
| 10 | The OpenFuse frontend study has no pin-matched screenshots. Its six visual records are upstream covers from the pre-rename OpenMuse revision. | R2 §9 | OpenFuse takeover, review and re-entry have no browser evidence at the pin; source traces only. |
| 11 | Studies were read as supplied (`Backend_frontend.zip`). Upstream line ranges are pinned blob URLs and only 17 files were confirmed (§0.3). | R1 §0; R2 §0 | Unfetched files keep [study-source]. |

### 3.2 Test-environment statement (supersedes R1-R4, R6)

R1, R2, R3, R4 and R6 state that AVEN tests could not run because `httpx`, `fastapi` and `pytest-asyncio` were missing, and tagged AVEN equivalents [test-exists]. That is stale (R7 §2.1). The environment now runs the tests:

| Run | Result | By |
| --- | --- | --- |
| Backend focused suites (study review, effects, accounting, ledger, owner, handoff, U2, occurrences, continue, cron, learning offers, HTTP, web-source) | 847 passed, 0 failed | [test-run] R5 §Gaps and risks "Test runs" |
| Web vitest | 622 passed in 18 files | [test-run] R5 |
| Turn recovery, cron, Continue, offer pin, withdrawal, edit fencing, memory | 117 passed, 0 failed | [test-run] R8 §5 |
| `tests/services/cron/test_cron_service.py` | 17 passed | [test-run] this editor, 2026-11-25 |
| `tests/responsibility/test_study_review_guidance.py` | 13 passed | [test-run] this editor |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` | [test-run] this editor |

These passes are L2 (in-process stores, fixture clock, stubbed models). They re-tag the AVEN-side claims in this matrix from [test-exists] to [test-run] where the file was run, and do not change any study-side evidence class.

### 3.3 Inaccessible or unverified references

| Reference | Why not verified | Rows affected |
| --- | --- | --- |
| AionCore Team scheduler, executor | Not fetched | P13 (E21), P22 (E20) |
| OpenDots `dot-agent.ts`, voice, Slack, connections | Not fetched | P5 (E12), P24 (E14), P25 (E13) |
| OpenDuet brief, first-day, task projection, responsibilities, computer gateway, credentials, `proactive/engine.ts` | Not fetched | P17 (E17), P18 (E15), P19 (E18), P29 (E23) |
| OpenFuse `db.ts` startup marking, `model.ts` prompt rebuild, monitor service | Not fetched | P8 (F6 startup half), P11 (F3), P28 (F13) |
| Superbot `screen.rs`, `main.rs` auth | Not fetched | P14, P24 |
| CopilotKit Intelligence service | Closed service; study treats it as unknown | P5, P25 |
| Physical devices, screen readers, real Linux harness for Superbot captures | Not available to the studies | §4 |
| OpenBot skins that replaced OpenDots and OpenDuet | Not studied | All OD and OU rows |

---

## 4. Screenshot observations

This section is separated from source evidence on purpose. It carries R2 §3 (five Superbot fixture captures) and R1 §8.3 and the journey notes for the upstream captures. This editor did not re-view the images. A screenshot establishes at most an L1 affordance, or L2 client-rendering evidence when it comes from a fixture harness. None proves that a harness ran, a tool executed, a screen existed or a process stopped.

### 4.1 Superbot fixture captures (R2 §3)

All five are same-origin loopback fixture captures with synthetic HTTP and SSE, headless Chrome 158 on Windows, no Linux harness, no SQLite and no display streaming.

| Capture (id) | What it shows | What it proves | What it does not prove | Related patterns |
| --- | --- | --- | --- | --- |
| `chat-working.png` (SB-FE-001) | 1440x900 dark shell. A saved bot bubble, a draft bubble, an animated status row "Reading: sample files" with inline **Stop**, a model bar, **Screen** and **Share** in the header. | L2: the client renders an SSE `draft` and `status` overlay separately from durable rows and shows Stop only while the bot works. | That "Reading" reflects a real tool call; that Stop terminates anything (the response precedes exit); which bubble is durable (the draft disappears on reload, SB-FE-006); queue state (no queued marker). **Share has no action code**, so it is L1 only. | P15, P19 |
| `handoff-screen-unavailable.png` (SB-FE-004) | Split view. A handoff card with **Open screen**, "Done" and "I can't right now"; a right panel "Assistant's screen" with **Take over** and a black stream area reading "Screens are off on this server." | L2: the card renders the persisted handoff shape; Open screen issues the GET; the client shows the server's 404 message. | Anything about a remote session. "Unavailable" is the screens-disabled 404, not a host failure (503) or a lost stream. **Take over stays enabled with no stream**, so the control is not gated on availability. A working screen would not prove exclusive control (Take over is local, R2-U8; SB-FE-007 found a hidden overlay intercepting pointer events). | P12, P14 |
| `narrow-chat.png` (SB-FE-005) | 390x844 with touch emulation. The sidebar fills the viewport. Screen, Share and a clipped label overlap. A 10 px sliver of chat remains. Document width 761 px. | There is no responsive breakpoint (source finding). The chat is unusable on a phone. | Native mobile or assistive-technology behaviour. | none: a reject for layout. Reminder that a right-side Details pane (400 px) and Screen pane (420 px minimum) need a narrow-screen design in AVEN's responsive web app. |
| `new-bot-form.png` (SB-FE-002) | "Create New Bot" modal: name, a 12-shape grid, an 11-colour palette, "Runs on [Claude Code]". | L2: creation captures only appearance, a name and a harness; focus starts on the name; Escape closes. | That the bot was persisted. The form has no fields for job, memory, workspace, permissions, budget or schedule; the agent edits `MEMORY.md` without confirmation. The overlay has no dialog role or focus trap. | P26 |
| `routine-paused.png` (SB-FE-003) | Details panel, Activity tab. "Daily workspace check" with the raw cron `0 9 * * 1-5` and a toggle off. "Bot's computer: Asleep." | L2: Pause sends `PATCH /api/routines/study-routine {enabled:false}` and the control becomes Resume. | That future fires stop (the scheduler reads `enabled` on its next 15 s scan, not exercised); that queued inputs are retracted (they are not); the timezone (server-local, not shown). "Asleep" derives from the bot's `working` flag, not screen state, so it does not prove a computer exists. | P1 |

### 4.2 Upstream and publisher captures (R1)

| Capture | What it shows | What it supports | Limit | Related patterns |
| --- | --- | --- | --- | --- |
| AION-CAP-01 | A PRD image with red annotation | An affordance only | Unknown build and viewport | P2 |
| DOTS-CAP-01 (29 Sep 2026) | A tool card labelled **Finished** while the turn is still running and Stop is still offered | A tool-level "Finished" does not mean the turn ended | Upstream capture before the retirement commit, idle time trimmed | P15 |
| DOTS-CAP-02 (30 Sep 2026) | A muted voice call | L1 for the UI only | Same | P25 |
| DUET-FE-001 | A blurred publisher composite of the brief on a fictional inbox | An affordance only | No device or build provenance | P18 |

### 4.3 What the captures do not show for any pattern

No capture shows a recovery after a crash, an ownership change of a screen, or an approval consumed. Those statements rest on source evidence in §1.
