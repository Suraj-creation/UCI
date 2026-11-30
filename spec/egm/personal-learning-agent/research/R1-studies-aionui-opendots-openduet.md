# R1 · Comparative study analysis, part 1: AionUi/AionCore, OpenDots, OpenDuet

Status: research input for the personal-learning-agent architecture (handoff: `research/research/aven/personal-agent-architecture-claude-handoff.md`). Read-only analysis. Date: 2026-11-25.

| Item | Value |
| --- | --- |
| AVEN code analysed | `d5c45ac9847825fe6f66d95a0bcca4561b3591bd` (`work`), code-equal to `b63d235e9a123eac245c2dc1d472c529c7dd600f` |
| Studies read end to end | `aionui/{backend,frontend}/SPEC.md`, `opendots/{backend,frontend}/SPEC.md`, `openduet/{backend,frontend}/SPEC.md` from `Backend_frontend.zip` |
| Upstream pins (from studies) | AionUi `6744099b279b991c17e31c243f0920477bd31cb6` (v2.2.2) + AionCore `47e66d0d151123e973b3fd1e77afcb5671b3f8c5` (v0.2.2); OpenDots `0d043bafc8dfc02fc722aa767aa30910759b1853`; OpenDuet `55f1ef113584e748bc2abb7c0d8d97753e9748db` (vendors OpenBot 0.2.0) |
| Status of upstreams | OpenDots and OpenDuet are both **retired** at the pinned revision in favour of "skins" on OpenBot (`opendots/backend §intro`, `openduet/backend §intro`). AionUi is live. |

## 0. Evidence legend and verification log

Evidence classes: **[code]** read in AVEN source at HEAD; **[test-run]** I ran it and saw the result; **[test-exists]** test present, not run; **[doc]** stated only in doc/spec/report; **[study-source]** study cites upstream source; **[study-source✓]** I fetched the pinned upstream file and confirmed the claim; **[study-screenshot]** screenshot/capture/harness only; **[inference]** my reasoning.

Three evidence levels are kept separate throughout: **(A) affordance** = a UI control or route exists; **(F) fixture** = a controlled/fake receiver or test asserts the behaviour; **(L) live** = observed in a deployed topology with real providers. None of the three studies gives level (L) evidence for durable recovery; their live evidence is upstream video captures of happy paths (OpenDots) or a publisher image (OpenDuet).

### Upstream fetches (9, all HTTP 200, saved to scratch, read at the cited lines)

| # | URL (raw, pinned) | What was confirmed |
| --- | --- | --- |
| U1 | `https://raw.githubusercontent.com/CopilotKit/OpenDuet/55f1ef113584e748bc2abb7c0d8d97753e9748db/openbot/server/src/work/queue.ts` | `work_items` claimed with `select … for update skip locked`; leases computed **in the database clock** ("Every time this file names a moment it names it in SQL"); `offer` = insert `onConflictDoNothing` on `(kind,key)`; `attempts < maxAttempts`; `finish`/`release` fenced by owner and `lease_until > now()`; `pg_notify` is a latency hint only ("never a delivery mechanism"). |
| U2 | `…/OpenDuet/55f1ef1…/openbot/server/src/approvals/store.ts` (L144-255) | `decide()` in one transaction: `FOR UPDATE` on request, refuse if not pending, hand-off rules, **insert `approval_rules` row for `allow_always`** (owner, bot, toolRef, effect, scope), set status, write audit event, insert `approval.resume` work item. `consume()` rechecks **action digest**, requires `approved`, and for `allow_always` re-reads the rule `FOR SHARE` (rule deleted ⇒ consume returns false), then CAS `approved→consumed`. `saveResult` writes only when `result IS NULL`. |
| U3 | `…/OpenDuet/55f1ef1…/openbot/server/src/routines/sweep.ts` (L130-480) | Offer **before** CAS clock advance, key `routineId:minuteKey(nextRunAt)`; stale stamps beyond grace advance from **now** without offering ("thirty summaries of thirty days ago" rationale); run row inserted before dispatch; a dispatch timeout leaves the run row open for the age-based reaper; lease lapse during dispatch logs `routine-fire-redelivery-possible`. |
| U4 | `…/OpenDuet/55f1ef1…/openbot/server/src/proactive/store.ts` (L370-420) | `claimDue` advances `next_run_at = now() + interval` in a conditional UPDATE (enabled and due); `recordRun` overwrites `lastStatus/lastError` on the setting row (latest snapshot, no run ledger). Confirms the study's lost-cycle window on the claim side; the separate offer in `engine.ts` was not fetched. |
| U5 | `…/OpenDuet/55f1ef1…/openbot/server/src/delivery/router.ts` (L425-470) | Outbox row found `running` ⇒ set `unknown` with "inspect provider history before retrying"; queued row re-checks `authoriseScope` else `failed` "Conversation access has been revoked."; push receipt still pending after window ⇒ `failed`; receipt can `removeDevice`. |
| U6 | `https://raw.githubusercontent.com/CopilotKit/OpenDots/0d043bafc8dfc02fc722aa767aa30910759b1853/src/server/pages.ts` (L135-203) | `createReviewed` under `BEGIN IMMEDIATE`; receipt keyed `(threadId, toolCallId)`; same receipt + different Space or draft ⇒ 409; existing receipt ⇒ return the existing page (never recreate). |
| U7 | `…/OpenDots/0d043ba…/src/server/store.ts` (L150-300) | `claim()` returns nothing when global `settings.paused` or `!researchAllowed`; expired `running` leases ⇒ `interrupted` "Worker lease expired. Review completed effects before retrying."; oldest `createdAt` first; UUID lease = run id; `finish` fenced by `owns()`; next due = finish time + interval; `fail` does not schedule the next repeat; `action(run|pause|cancel)` invalidates lease and clears `nextRunAt`. |
| U8 | `https://raw.githubusercontent.com/iOfficeAI/AionCore/47e66d0d151123e973b3fd1e77afcb5671b3f8c5/crates/aionui-cron/src/service.rs` (L50-52, L732-817, L1408-1500) | `RUN_LEASE_MS=60_000`, heartbeat 20 s, run retention 30 days; `handle_system_resume`: recoverable run ⇒ retry, else overdue ⇒ `record_missed_execution` (job-row `last_status='missed'`), tip "was not run automatically", reschedule from now, one-shot `at` jobs disabled; `run_now` spawns execution and returns `conversation_id` immediately, or the **existing** conversation when `AlreadyRunning`. |
| U9 | `…/AionCore/47e66d0…/crates/aionui-db/migrations/022_cron_execution_dedup.sql` | `cron_job_runs` `UNIQUE(job_id, scheduled_at)`, statuses `running|retrying|ok|error|skipped` (**no `missed`**), `owner_id`, `lease_until`, partial index on active runs. |

Not fetched (budget): AionCore Team scheduler, executor; OpenDots voice, Slack channel, connections; OpenDuet brief/first-day transactions, responsibilities store, task projection, computer gateway, credentials. Claims there remain **[study-source]**.

### AVEN test execution gap

`pytest` cannot collect AVEN tests in this container: `--strict-config` rejects `asyncio_default_fixture_loop_scope` because `pytest_asyncio` is not installed, and with `-o addopts=""` collection fails on `ModuleNotFoundError: httpx` (`tests/responsibility/test_occurrence_store.py`) and `fastapi` (`tests/services/cron/test_cron_service.py`, 17 errors). Recorded as an environment gap. I instead ran one synthetic probe against the importable `deeptutor.services.cron.service` (see M2).

---

## 1. AionUi / AionCore

### 1.1 Architecture summary

| Concern | Owner | Evidence |
| --- | --- | --- |
| Identity and auth | AionCore Axum routes extract current user for cron/job operations; WebUI remote entry authenticates; desktop is the operator's own machine | `aionui/backend §Processes, contracts and ownership` [study-source] |
| Durable state | One SQLite: jobs, occurrence records (`cron_job_runs`), conversation history. Files and runtime credentials live in host/runtime locations | same §; U9 [study-source✓] |
| Process state (not durable) | Live turn ownership, Tokio timers per job, Team slot locks/watchdogs | `aionui/backend §AION-03 step 1`, `§AION-04` [study-source] |
| Execution owner | The selected **harness** (built-in Aionrs or external ACP CLI) owns model and tool behaviour; the wrapper owns conversation, workspace, settings, persisted messages, live events, prompt/skill preparation. An external harness may keep its own session state, so "one local conversation ≠ entire harness session" | `aionui/backend §AION-01` [study-source] |
| Scheduling | Per-job Tokio timer; occurrence identity `(job_id, scheduled_at)`; instance-owned 60 s lease renewed every 20 s; queue-protection flag skips overlapping work, else bounded 30 s retry ×3 | `§AION-03 steps 1-3`; U8, U9 [study-source✓ for lease constants and uniqueness] |
| Recovery | Resume: recoverable run ⇒ retry; otherwise overdue ⇒ mark missed (job row), add conversation tip, advance schedule, **do not run** | `§AION-03 table`; U8 [study-source✓] |
| Failure semantics | Local occurrence row is fenced; remote tool effects are not. "Recovery alone cannot prove exactly-once effect or restore a model's execution point." Artifact write for the trigger card is separately fallible | `§AION-03 table row 3`, `step 4` [study-source] |
| Delegation | Team Mode: lead + teammate slots, task board, async mailbox; wake payload from task state + unread mail; crash ⇒ member marked failed with "crash testament". Teardown and mixed-harness crash replay **open** | `§AION-04` [study-source] |
| Files / remote | Host filesystem owns files; preview tabs are local selection state; WebUI = remote renderer of the same host; messaging channels are a separate entry with their own permissions | `aionui/frontend §AION-05` [study-source] |
| Consent in unattended runs | Cron requests can carry a resolved runtime mode for unattended execution, so interactive consent is **not** guaranteed identical for scheduled turns | `aionui/backend §AION-05` [study-source] |

Key reading: AionUi is an **application-owns-identity-and-ledger / harness-owns-execution** split. The application can prove "this occurrence was claimed once and ended with status X". It cannot prove what the harness did inside the turn. Scheduling is a durable ledger plus process timers; the timers are rebuilt from SQLite at startup.

Nuance found in upstream (U8/U9) [study-source✓]: the "missed" disposition is written to the **job row** (`last_status`), not to the `cron_job_runs` ledger, whose status CHECK has no `missed`. The occurrence ledger therefore does not hold a durable per-occurrence record of what was skipped. Auditing missed occurrences across repeated sleeps is not possible from the ledger alone.

### 1.2 Traced frontend journeys

**J-A1 · Create a recurring task via chat or form, then leave.**
1. Scheduled Tasks → "Create via chat" (prefilled prompt) or "Create manually" (name, assistant, instruction, execution mode, frequency, queue protection) (`aionui/frontend §AION-02`).
2. Save resolves agent config **before** writing the job. Saved job settings are therefore resolved inputs to every run, with some fields inherited from the conversation (`§AION-02 para 2`).
3. In the chat path, an injected cron skill tells the model to call a **conversation-scoped helper**. The helper's scope checks apply whatever the model intended (`aionui/backend §AION-02`).
- *Saved decision*: job row (schedule, mode, queue flag, resolved assistant). *Temporary presence*: dialog state and the cron preview string.
- *Re-entry / other device*: the job list and detail are refetched from the server. The **unread cron cue lives in client storage**, so two clients can disagree about what is "new" (`aionui/frontend §Application surfaces and state`).

**J-A2 · A run happens while away; return to the result.**
1. Timer fires → claim `(job_id, scheduled_at)` → resolve or create the conversation and workspace (fallback workspace created and persisted if none resolves) → hidden injected prompt + trigger artifact → harness turn → finish occurrence and next due (`aionui/backend §AION-02 diagram`, `§AION-03 steps 2-4`).
2. On return, the list shows next due and last status/error. Detail lists linked conversations; the conversation's trigger card and tool updates are the actual execution record (`aionui/frontend §AION-03`).
- *Re-entry after desktop sleep*: missed status and a "was not run automatically" tip appear (U8). *Other device*: WebUI renders the same host state. A closed host means nothing runs.
- Two views can disagree: job status (cron ledger) vs. conversation (turn history) vs. artifact (separately fallible write).

**J-A3 · Run now.**
1. Run now → backend returns a `conversation_id` **before** the turn completes, or the conversation already running (U8). The renderer navigates there (`aionui/frontend §AION-03`).
- The toast confirms acceptance only. Execution evidence is in the conversation. From the fetched code, run-now appears to be a `tokio::spawn` outside the scheduled `(job_id, scheduled_at)` claim path [inference from U8; executor not fetched].

**J-A4 · Supervise a team.**
Lead plus teammates on a shared task board and workspace. The UI shows member progress and pending permission requests. Crash re-entry and concurrent consent were **not exercised live** (`aionui/frontend §AION-04`) [study-source + README GIF only].

---

## 2. OpenDots

### 2.1 Architecture summary

| Concern | Owner | Evidence |
| --- | --- | --- |
| Identity | **Single operator**: one stable `OWNER_ID`. Loopback by default; external bind requires an owner token of 24 or more characters; API guard (1 MB body, origin check, JSON for mutations) before runtime; runtime maps authorized traffic to the owner. "Treat this as an operator boundary for a template." | `opendots/backend §DOTS-01` [study-source] |
| Durable state (local) | SQLite `Store`: tasks, run attempts, activity events, settings, explicit memories. `WorkspaceStore`: spaces, Dots, thread/task bindings, call receipts, latest evidence capture per conversation. Pages and integrations create their own tables in the same DB. WAL, 5 s busy timeout, `BEGIN IMMEDIATE` | `§System boundaries` [study-source]; U6, U7 [study-source✓] |
| Durable state (remote) | CopilotKit **Intelligence** owns threads/history/realtime. The app creates the remote thread **then** writes the local binding (orphan window) | `§System boundaries`, `§DOTS-01 para 2` [study-source] |
| Execution | In-process runner (1 s scan, **one active attempt per process**), `DotAgent` over CopilotKit BuiltInAgent; 90 s default deadline; 5-iteration loop (10 with app tools); policy snapshot rechecked every 100 ms with abort on invalidation | `§DOTS-01 para 3`, `§DOTS-02` [study-source] |
| Scheduling | Interval only (60 s to 1 year); next due = **successful completion** + interval; failure stops repetition; no cron/wall-clock | `§DOTS-02`; U7 [study-source✓] |
| Recovery | Expired lease ⇒ `interrupted` with "Review completed effects before retrying"; **no automatic re-execution**; owner requeues explicitly; a run gets a new run id and new user message id | `§DOTS-02 failure table`; U7 [study-source✓] |
| Computer | Separate supervisor owns Docker; one container per Dot; workspace and browser profile persist in volumes; start/stop and take/release control; actor, capability, pause/control and authorization checks; local audit rows | `§DOTS-03` [study-source] |
| Review and effects | Reviewed page: transactional page + receipt keyed `(threadId, toolCallId)`; MCP connections default-denied; approval-required calls store pending args; action store claims `(threadId, toolCallId)` once; 5-minute claimed run ⇒ interrupted | `§DOTS-04`; U6 [study-source✓ for pages] |
| Voice | WebRTC to OpenAI Realtime through the server; active calls **in memory** (one per process, 30 s activation, 15 min max); a voice tool call delegates to the same `Platform.turn` on the same thread; hangup writes a durable receipt + summary into the thread | `§DOTS-05` [study-source] |
| Slack | Managed channel → one configured Dot; allowlisted Slack humans **mapped to the deployment owner**; serial concurrency; web-only approval tools excluded | `§DOTS-06` [study-source] |

**Who owns status, work and delivery?** Status for a scheduled task = local SQLite run row (U7). Work = Intelligence turn (remote) + side effects (provider). Delivery = the turn itself appears in the thread with a "Scheduled" marker. The activity entry stores only the final assistant text "from the current turn" with an **empty source array** (`§DOTS-02 para 2`). The four commit points are separate: task definition, local run attempt, Intelligence turn, tool side effect (`§Evaluation`). The study's own verdict is that full recovery needs both the activity ledger and the conversation.

### 2.2 Traced frontend journeys

**J-D1 · One conversation across text, voice and Slack (the handoff's required trace).**
1. *Text*: open chat from rail/Dot/Space → `Chat` mounts with a thread id → send stages the message and clears the draft → CopilotKit run. Header shows idle/working/paused. Stop is available during the turn. Re-entry reconnects to saved messages (`opendots/frontend §DOTS-01`, `§Navigation…` table).
2. *Voice*: header call button → `useVoice` → `POST /api/voice/calls` with thread id, SDP and transcript anchor. A spoken compute request is forwarded by the browser to the server, which calls `Platform.turn` **on the same thread and Dot**. Minimize keeps the session. Hangup writes a transcript receipt and summarizes confirmed decisions into the same thread (`frontend §DOTS-05`, `backend §DOTS-05`).
3. *Slack*: mention the channel Dot → subscribed thread → `thread.runAgent()` on the **channel Dot**. Pause ⇒ recovery cue. Web approval cards are unavailable here (`frontend §DOTS-06`, `backend §DOTS-06`).
- *Continuity verdict*: text and voice demonstrably share one Intelligence thread [study-source]. Slack shares the **Dot**, and therefore policy, memory and tools. The study states that this is stronger evidence than any claim that a Slack thread **is** the web thread (`backend §DOTS-06`). Thread identity across surfaces comes from recorded bindings, not from a single "living thread".
- *Saved vs temporary*: call receipt and summary are saved. Live call state, timers and delegated-call promises are memory-only, so a restart loses the call but keeps the receipt (`backend §DOTS-05 para 2`). The muted-call screenshot is (L)-level for the UI only (`frontend §DOTS-CAP-02`, capture 30 Sep 2026) [study-screenshot].

**J-D2 · Schedule work from a conversation and inspect Activity.**
1. Clock icon → natural-language prompt + interval (default 1 day) → `POST /api/tasks` → 201 `queued` (`frontend §DOTS-02`).
2. Activity polls every 3 s: runs, results, timestamped events. Controls: run again, pause, cancel, edit interval. The scheduled user prompt appears in the thread labelled **Scheduled**.
- *Saved*: task row, run rows, events. *Temporary*: dialog, polling cursor.
- *Re-entry after failure*: the task stays inspectable until the user re-runs it. Activity holds the saved text; the conversation holds tool outputs. "These surfaces answer different questions when the scheduled result is incomplete" (`frontend §DOTS-02 para 2`).

**J-D3 · Watch and take over the Dot's computer.**
Inline computer tool cards (`useRenderTool`) → side panel with browser, files and terminal per permissions → start, take control, release. Polling shows transfer progress and errors (`frontend §DOTS-03`). The upstream capture shows a tool card labelled **Finished** while the turn is still running, with Stop still offered (`§DOTS-CAP-01`) [study-screenshot]. A tool-level "Finished" therefore does not mean the turn has ended.

**J-D4 · Approve a reviewed page after a dropped response.**
Review card (`useHumanInTheLoop`) **fetches any existing receipt first**, then offers approve or decline. On reconnect it reconciles to the committed receipt, including when the page was later deleted (`frontend §DOTS-04`; U6 [study-source✓]). Pages then use optimistic revisions with dirty/saving/saved/error/conflict autosave states.

---

## 3. OpenDuet (with vendored OpenBot 0.2.0)

### 3.1 Architecture summary

| Concern | Owner | Evidence |
| --- | --- | --- |
| Identity | Hono actor and admitted role from session authority/Better Auth; local eval uses a fixed dev actor with config guards; runtime separately derives verified Intelligence user and Bot authorization projection; **background jobs re-resolve the stored owner's current role and Bot scope**; worker bearer authenticates the dispatcher while the routine row supplies the owner | `openduet/backend §DUET-RUNTIME para 3` [study-source] |
| Durable state | **PostgreSQL** owns identities, access, channel mappings, Bot profiles, workflow decisions, work queue, user-facing projections. **Intelligence** owns transcripts and run coordination (thread lease). Deployment-tagged thread ids are a namespace check, not access control | `§DUET-RUNTIME para 2`, `§Physical state` [study-source] |
| Execution | Built-in CopilotKit agent by default; optional remote AG-UI/Mastra harness with signed tool-callback authority that re-applies restrictions and grants; headless runner takes a renewable Intelligence thread lease, sanitizes incomplete tool exchanges, recognizes a typed **waiting** event | `§DUET-RUNTIME paras 4-5` [study-source] |
| Work queue | `work_items (kind,key)` with DB-clock leases, attempt caps, `skip locked`; offers idempotent while the row is retained | `§Physical state`; U1 [study-source✓] |
| Proactivity, 4 distinct domains | (1) Chat-open brief/first-day claims; (2) routines (cron + tz, 15 min floor, cap per owner); (3) opt-in Up next research (per person/Bot/conversation); (4) responsibilities with provider triggers | `§DUET-BRIEF`, `§DUET-ROUTINE`, `§DUET-RESEARCH`, `§DUET-EVENT` [study-source] |
| Approvals | Concrete candidate with owner, Bot, tool, effect, scope, **digest**, continuation; layered policy; one-time confirmation of displayed target and body for sends; duplicate pending/recent-deny suppression; consume-once; unknown outcome when consumed without a result | `§DUET-APPROVAL`; U2 [study-source✓] |
| Delivery | Inbox/outbox ledgers separate from the conversation, with dedupe keys; reauthorize scope before send; `running` found later ⇒ `unknown`; provider acceptance ≠ final receipt | `§DUET-DELIVERY`; U5 [study-source✓] |
| Credentials/computer | Masked sign-in request as a typed wait; credential value never enters chat; separate tables for saved and temporary; write-only views | `§DUET-TOOLS para 2` [study-source] |
| Memory | Person-scoped review and confirmed memory in Postgres, optionally mirrored to Intelligence with digest + external id and later reconciled | `§DUET-TOOLS para 3` [study-source] |

### 3.2 Persistence, scope, recovery and effective revocation: which evidence supports what

| Mechanism | Persistence | Scope check at execution | Recovery | Effective revocation | Evidence |
| --- | --- | --- | --- | --- | --- |
| Daily brief claim | Claim + work offer in **one transaction** per channel/date; stable ids from channel + claim token | Re-resolves scope at drain | Work offers survive HTTP disconnect; failed-brief recovery logic | Not evidenced beyond scope re-resolution | `§DUET-BRIEF` [study-source] |
| Routine | `routines`, `routine_runs`; offer key `routineId:minute` before CAS | Dispatch rechecks grace + enabled; runner rechecks channel + Bot | Lost response ⇒ open run row closed by reaper by age; **retry of a leased firing can create a different run row** | Disable/delete stops future offers; 10 consecutive failures auto-disable | `§DUET-ROUTINE`; U3 [study-source✓] |
| Up next research | `proactive_settings` (latest snapshot), `proactive_suggestions` | Run rechecks enabled + owner/Bot scope; read-only connector calls dynamically classified; suggestions must carry **source-read evidence** | **Lost-cycle window**: clock advanced before a random-id offer; no run ledger | Pause/remove setting; hides dedupe future suggestions | `§DUET-RESEARCH`; U4 [study-source✓ claim side] |
| Responsibility event | Event + run + queue inserted in one transaction; unique event identity is the intake fence | Dispatcher rechecks active responsibility + Bot | Recovered started work can be settled **failed instead of rerun** | Responsibility paused/completed; trigger binding inactive | `§DUET-EVENT` [study-source] |
| Approval | Request, rules, decision + resume offer in one transaction | Continuation validates scope, target, digest; governed adapter rechecks connector consent and grants | Stored result replayable; consumed + no result ⇒ **outcome unknown** | `allow_always` rule re-read at consume, so deleting the rule blocks pending consumption | U2 [study-source✓] |
| Delivery | Inbox/outbox with dedupe keys | `authoriseScope` before send; device/binding ownership; SMS opt-out | `running` ⇒ `unknown`, **no blind retry** | Scope revoked ⇒ `failed` "Conversation access has been revoked."; invalid push device removed | U5 [study-source✓] |

### 3.3 Traced frontend journeys

**J-U1 · Daily brief on opening Chat (the "living thread").**
1. `OngoingChat` derives the browser's local date and posts a brief claim for this Bot. A local-storage claim is only a cross-tab optimization; **the server decides the account-wide winner**. Typing first suppresses auto-initiation (`openduet/frontend §DUET-BRIEF para 2`).
2. The brief arrives as a card: needs-you, can-wait, calendar, unavailable sources. A row's **Start** opens work attached to its source (`same`).
- *No fixed clock*: no Chat open means no brief, and a claimed turn can finish after the tab closes (`backend §DUET-BRIEF para 2`).
- *Other device*: concurrent claims across devices converge on the same channel and date (`backend §DUET-BRIEF para 1`) [study-source].
- *"Living thread" caveat*: the README calls Everything one thread, but source creates a **separate channel and thread mapping per named topic** (`backend §DUET-TOOLS para 4`). The ongoing Chat is a channel, not the whole history.

**J-U2 · Opt in to Up next, start a suggestion, follow it to review.**
1. Tasks → Up next → opt in to research (setting). The UI polls faster while looking and shows progress or errors (`frontend §DUET-RESEARCH…`).
2. A suggestion card offers explicit **Start** and **Hide** buttons as well as gestures. Start switches the suggestion `open→started`, creates the task and its mapped conversation in a transaction, **then** separately offers the turn (`backend §DUET-TASK para 1`).
3. Active groups the work as Working, Ready for review, Needs input, Failed or Resolved. An unstarted task looks "working" for up to a minute, then shows it never started (`backend §DUET-TASK para 3`).
4. Check off = durable review marker, **separate from cancelling** a running turn.
- *Saved*: suggestion state, task row, review marker, approval and question records. *Temporary*: optimistic completion feedback (rolled back on failure), Up next view choice (local), the seven-day client-side visibility window for resolved rows (display only, not deletion).

**J-U3 · Approve an exact send and see what happened.**
1. The card derives recipient, action and body from the request record, with policy reason, expandable full body, and one-time vs always-allow options (`frontend §DUET-APPROVAL`).
2. The decision updates the inbox and invalidates task queries. Decision, execution result and assistant continuation arrive **separately**. The study warns that confusing these "would make a persisted approval appear equivalent to 'Sent'" (`frontend §DUET-APPROVAL para 2`).
- *Re-entry*: the same owner-scoped request appears in Chat inline, beside the tool step, in the Tasks inbox and on the approvals page. All four render one record.

**J-U4 · Routine management and an ambiguous dispatch.**
Routines list: instruction, schedule, destination, latest run, history, enable/pause, Run now, confirmed delete, worker-health warning. Run now = API acceptance. If dispatch was ambiguous or activity mirroring failed, history and conversation preview can disagree temporarily or permanently (`frontend §DUET-ROUTINE…`).

---

## 4. Cross-product synthesis

| Question | AionUi/AionCore | OpenDots | OpenDuet |
| --- | --- | --- | --- |
| Who admits scheduled work | Cron service claim on `(job_id, scheduled_at)` | In-process `Store.claim` (single process) | Worker offers `routine.fire` keyed per minute; API admits on `202` |
| Occurrence identity | `(job_id, scheduled_at)` | None per occurrence: a task row + a run row per attempt | `routineId:minute`; brief = channel+date+claim token; research = random id (gap) |
| Missed/late policy | Mark missed (job row), tip, do not run | Overdue completed recurring task becomes eligible on startup (catch-up once) | >10 min late ⇒ advance from now, no work |
| Lease clock | Instance-owned, 60 s / 20 s heartbeat | App clock, max(180 s, 2×timeout), checked every 100 ms | **Database clock** (U1) |
| Uncertain effects | Acknowledged, not handled | Interrupted, no auto re-run, owner inspects | `unknown` states for consumed approvals and running deliveries; no blind retry |
| Status source of truth | Job + occurrence rows; conversation shows execution | Task/run rows; conversation shows tool detail | Server **projection** that joins task, queue, approvals, questions and replies, with explicit precedence |
| Delivery | Conversation only (+ channels) | Conversation + Slack/voice receipts | Outbox ledger + bound channels + native push; web stays durable |
| Multi-user | Per-account cron routes; desktop/host-centric | **Single owner** | Multi-user with roles, Bot membership, per-owner scoping |

The strongest reusable ideas are OpenDuet's DB-clock work queue, consume-once approvals with digest, and `unknown` delivery states; OpenDots' receipt-first review card; and AionCore's honest "missed, not run" re-entry tip. The weakest are OpenDots' single owner, OpenDuet's random-id research cycle, and every product's lack of end-to-end effect receipts for harness-internal tool calls.

---

## 5. Evidence matrix

Decision key: **adopt** (take as is), **adapt** (take the mechanism, change semantics), **defer**, **reject**. AVEN mappings were located with Grep at HEAD and are **[code]** unless marked.

| id | Pattern | Study § | Upstream verified? | Frontend journey | Actual state owner | Execution & failure semantics | Evidence class | AVEN equivalent or gap | Decision + trade-off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | Occurrence ledger unique on (schedule id, slot) with lease | aionui/backend §AION-03 step 2 | yes, U9 + U8 L50-52 | J-A2 | App SQLite `cron_job_runs` | Duplicate timer ticks collide; remote effects unfenced | study-source✓ (F upstream tests cited, not run) | **Exists**: `n6_occurrences UNIQUE(account,workspace,responsibility,slot_at)` `deeptutor/services/responsibility/occurrence_schema.py:80-90`; legacy cron has **none** (`deeptutor/services/cron/service.py:367-403` keeps `run_history` JSON only) | **Adopt** (already native in N6). Route all learner proactivity through N6, not legacy cron. Cost: legacy cron users need migration. |
| E2 | Record missed occurrences explicitly and tell the user "not run automatically" | aionui/backend §AION-03 table row 2 | yes, U8 L1408-1450 | J-A2 re-entry | Job row (not ledger) + conversation tip | No catch-up execution; schedule advances | study-source✓ | **Partial**: N6 records `suppressed` with reason `grace_elapsed` (`occurrence_store.py:1077`), stronger than AionCore because it is in the ledger. Legacy cron instead "runs once now" on start (`cron/service.py:305-307`) | **Adapt**: keep N6's ledgered suppression and add a learner-visible notice. Do not copy AionCore's job-row-only marking. |
| E3 | Grace window: late occurrences advance from now without work | openduet/backend §DUET-ROUTINE para 2 | yes, U3 L160-200 | J-U4 | Postgres routine clock | Timeliness beats backlog replay | study-source✓ | **Exists**: `slot_due` grace in `occurrence_policy.py:64-65`; `occurrence_store.py:839` | **Adapt**: apply to **notices only**. Learning due-ness must not be dropped (see C2). |
| E4 | Offer-before-advance with a deterministic key | openduet/backend §DUET-ROUTINE para 2 | yes, U3 L176-200 | — | `work_items` | Crash between offer and CAS collides on the same key | study-source✓ | N6 inserts the occurrence row under `UNIQUE(slot_at)`, so the key is equivalent; legacy cron has no key | **Adopt** as an invariant test for any new scheduler. |
| E5 | DB-clock leases + `skip locked` multi-replica queue | openduet/backend §Physical state | yes, U1 L1-40, L280-470 | — | Postgres | Clock skew cannot double-run; attempts capped | study-source✓ | AVEN is SQLite-centric with a leased "background leader" (`deeptutor/runtime/background_leader.py`) and fenced owner incarnations (`effects_schema.py:144-146` `owner_incarnation`, `owner_fence`) | **Defer**: SQLite single-writer + fence is adequate for the first slice. Revisit for multi-host. Use DB time where SQLite allows. |
| E6 | Ambiguous dispatch timeout leaves run open; possible duplicate run row on redelivery | openduet/backend §DUET-ROUTINE para 3 | yes, U3 L411-475 (`routine-fire-redelivery-possible`) | J-U4 | `routine_runs` | Two run rows possible per firing | study-source✓ | N6 enforces `n6_one_active_run` (`occurrence_schema.py:91`); effects have `effect_attempts` `UNIQUE(intent_id)` + `idempotency_key` (`effects_schema.py:144-146`) | **Reject the gap**: keep AVEN's stable occurrence→run mapping. Test: dropped-response fixture. |
| E7 | Consume-once approval bound to action digest, with `unknown` when consumed and no result | openduet/backend §DUET-APPROVAL | yes, U2 L144-255 | J-U3 | Postgres `approval_requests` | Digest mismatch refuses; replay returns stored result | study-source✓ (F: upstream two-send fixture cited, not run) | **Exists, richer**: `effect_actions.digest`, `effect_approvals` (expiry, intended approver, record/scope/control/permission versions, `needs_fresh_review`) `effects_schema.py:123-143`; `effect_attempts.outcome='unknown'` and `effect_lookups` `:144-172` | **Adopt** semantics (already present). Gap: only fixture receivers (`fake_effect_receiver.py`); permitted operations limited to `message.send`/`document.update` (`effects_schema.py:79`). Level F only. |
| E8 | "Allow always" installs a standing rule (owner, Bot, tool, effect, scope), re-read at consume | openduet/backend §DUET-APPROVAL | yes, U2 (`approvalRules` insert, `FOR SHARE` reread) | J-U3 | Postgres `approval_rules` | Deleting the rule revokes pending consumption | study-source✓ | **None**: AVEN approvals are per action with expiry; permissions can only be revoked, never re-widened (`effects_schema.py:88` `effect_permissions_revoke_only`) | **Reject for minors and classroom audiences; defer for adults** (see C4). Fewer prompts vs. consent drift. |
| E9 | Review card loads existing receipt **before** accepting a decision; page + receipt in one tx keyed (thread, toolCall) | opendots/backend §DOTS-04, frontend §DOTS-04 | yes, U6 L135-203 | J-D4 | Local SQLite `page_reviews` | Same request returns the same page; changed draft ⇒ 409; deletion never recreates | study-source✓ | **Partial**: `effect_command_receipts PRIMARY KEY(scope, principal, command_id)` (`effects_schema.py:219-221`); `n6_commands` with fingerprint (`occurrence_schema.py:124-130`). Study-review admission re-reads receipts (`deeptutor/api/routers/study_reviews.py:381-394`) | **Adopt** the UI rule "read receipt first, then decide" for saving a learner study artifact. Cheap and closes the lost-response gap. |
| E10 | Expired lease ⇒ `interrupted` + "review completed effects before retrying"; explicit requeue with new ids | opendots/backend §DOTS-02 failure table | yes, U7 L210-249 | J-D2 | Local SQLite tasks/runs | No automatic re-execution | study-source✓ (F: upstream `tests/store.test.ts`) | Effects: `stop_state`/`outcome` unknown; computer runs have `interrupted` (`computer_schema.py:7`); turns: journal + orphan recovery (`deeptutor/runtime/coordination/recovery.py`) | **Adopt** for effectful work. **Adapt** for pure tutoring turns, where re-run is safe but must be labelled as a new attempt (C1). |
| E11 | Repeat interval measured from **successful completion**; failure stops repeating | opendots/backend §DOTS-02 | yes, U7 `finish`/`fail` | J-D2 | Local task row | Failure halts recurrence silently until requeued | study-source✓ | Legacy cron recomputes from now regardless of status (`cron/service.py:395-399`) | **Reject** for learning reminders, because a failure should not silently end a review cadence. **Adapt** for effectful jobs. |
| E12 | Policy snapshot polled during a run; abort on invalidation (100 ms) | opendots/backend §DOTS-01 para 3 | no, `dot-agent.ts` not fetched (budget) | J-D1 | Local settings | Mid-turn revocation stops the run | study-source | AVEN parent `control_version`/`scope_version` pinned on preparations and approvals (`effects_schema.py:107-112`, `:129-136`) | **Adapt**: check revocation at harness checkpoints and tool boundaries, not by polling. |
| E13 | Text and voice share one thread; voice compute delegates to the same turn path; durable call receipt + summary, live call in memory | opendots/backend §DOTS-05 | no (budget) | J-D1 | Intelligence thread + local receipt rows | Restart loses the live call, keeps the receipt; summary sync failure visible | study-source + study-screenshot (L UI capture) | `deeptutor/services/voice/*` exists; no call-receipt pattern located by quick grep [inference] | **Defer**: if voice tutoring proceeds, write receipt + summary into the same session and never treat voice turns as independent evidence. |
| E14 | Slack: allowlisted humans mapped to the single owner; channel Dot without web approval tools | opendots/backend §DOTS-06 | no (budget) | J-D1 | Managed channel + Dot | Serial; pause notice; sanitized errors | study-source | Partners (`deeptutor/partners/channels`); audit notes legacy scheduled Partner replay uses a synthetic sender (`backend-architecture-current-state…md` §cron, line 101) [doc] | **Reject** owner mapping (C3). **Adapt** "channel surface lacks approval UI ⇒ consequential actions must route to the web inbox". |
| E15 | Chat-open daily brief: server-side claim per channel+date, converges across devices | openduet/backend §DUET-BRIEF | no (budget) | J-U1 | Postgres claim + work offer | Claim acknowledged ≠ brief produced; no Chat open ⇒ no brief | study-source + study-screenshot (publisher image) | Study Suggestions daily reservations `daily_reservations(phase, day, offer_id)` (`learning_offer_store.py:54-57`), daily cap 1-3 (`:79`) | **Adapt**: a "today in your studies" card claimed on open, built **only** from settled native evidence (Mastery/Practice due items). No model triage of inbox. |
| E16 | Opt-in background research producing **saved** suggestions with required source-read evidence; dedupe against current and recently hidden | openduet/backend §DUET-RESEARCH | partial, U4 (claim side) | J-U2 | Postgres settings + suggestions | Lost cycle possible; latest-status only | study-source✓ (partial) | **Exists, scoped**: `learning_offer_store.py` offers carry `revision`, `evidence_id`, `evidence_at`; actions `dismiss/already_know/wrong_topic/stop_kind/snooze/undo` (`:16-25`); phases `shadow/visible/holdout` (`:15`); quiet window + tz (`:66-95`) | **Adopt** "saved before shown, with evidence pointer". AVEN already exceeds OpenDuet on per-revision evidence and shadow phase. **Reject** the random-id cycle: key each check by (workspace, signal, evidence revision). |
| E17 | Suggestion → task: task + mapped conversation in one tx; turn offer separate; projection reveals "never started" after 1 min | openduet/backend §DUET-TASK | no (budget) | J-U2 | Postgres task row + queue | Task can exist without a queued turn; projection detects it | study-source | Offer→review admission: `deeptutor/app/learning_offers.py` + `api/routers/study_reviews.py:306-436` (`_queue`, receipt re-read) | **Adapt**: create the review record and its queued work in **one** SQLite transaction and avoid the projection workaround. |
| E18 | Server-side status **projection** with explicit precedence (needs input > working > resolved > failed > ready for review) | openduet/backend §DUET-TASK para 3 | no (budget) | J-U2 | Server projection over several tables | UI never infers status locally | study-source | `ledger.py` (4.7k lines) projections; `web/features/responsibilities/handoffModel.ts` [code, not traced] | **Adopt** a single server-computed learner-facing status per item, with a documented precedence. |
| E19 | Outbox ledger: reauthorize before send, `running` ⇒ `unknown`, no blind retry; provider acceptance ≠ receipt | openduet/backend §DUET-DELIVERY | yes, U5 L425-470 | J-U3 | Postgres inbox/outbox | Duplicates avoided at the cost of manual reconciliation | study-source✓ | `n6_notices` (`deferred/available/acknowledged/suppressed`, max 1-3/day) + `n6_effect_links` → `effect_intents` (`occurrence_schema.py:105-122`) | **Adopt** for any external reminder channel. In-app notices need no provider reconciliation. |
| E20 | Unattended runs carry a resolved runtime/permission mode different from interactive | aionui/backend §AION-05 | no (budget) | J-A2 | Job row + runtime | Scheduled consent ≠ interactive consent | study-source | AVEN responsibility layer is import-isolated from provider/tool deps (`.importlinter`, per audit) [doc] | **Adapt**: make the unattended tool set an explicit, smaller capability profile (read and propose only) shown to the learner. |
| E21 | Team delegation via task board + mailbox wake, per-slot locks, crash testament | aionui/backend §AION-04 | no (budget) | J-A4 | Process locks + team store | Crash replay for mixed harness open | study-source + README GIF | `deeptutor/services/subagent`, `task_board.py` exist (not traced) | **Defer**: no learner value in the first slice; the crash semantics are unproven upstream. |
| E22 | Per-Dot computer container with persisted browser profile; take/release control; audit rows | opendots/backend §DOTS-03 | no (budget) | J-D3 | Supervisor + Docker volumes + local audit | Takeover is an explicit state; profile persists across runs | study-source + study-screenshot | **Exists**: `computer_schema.py:5-7` statuses incl. `owner_control`, `cleanup_required`; ops `start/takeover/cancel/withdraw/fill/generate` (`:114`); `computer_store.py:317-323`; web `features/responsibilities/ComputerSection.tsx` | **Adapt**: AVEN's per-run model with verified cleanup is preferable to a persistent per-agent profile for minors (shared-device and credential risk). |
| E23 | Masked sign-in request as a typed wait; secret never in chat | openduet/backend §DUET-TOOLS para 2 | no (budget) | (sign-in card) | Credential service + gateway | Lifetime-bounded request | study-source | `computer_store` op `fill` (`computer_schema.py:114`) [code, semantics not traced] | **Adopt** the principle; defer the feature (no first-slice need). |
| E24 | Client-local attention cues (unread, local claim) | aionui/frontend §Application surfaces; openduet/frontend §DUET-BRIEF | no | J-A1, J-U1 | Browser storage | Cross-device disagreement | study-source | AVEN notices are server-side (`n6_notices.acknowledged_at`) | **Reject** client-only attention state for anything a learner must see on another device. |

---

## 6. Counterexamples: where a reference pattern breaks under AVEN semantics

**C1 · Generic "run again / try again" corrupts independent-evidence semantics.** OpenDots requeues a fresh attempt after failure (U7 `action('run')`), and OpenDuet offers "Try again" with its own queue identity (`openduet/frontend §DUET-TASK checkpoint table`). AVEN's mastery stage treats any `independent and is_correct` attempt as `independently_demonstrated` (`deeptutor/learning/policy.py:110-121`) [code], and `QuizAttempt.independent` **defaults to `True`** (`deeptutor/learning/models.py:139`) [code]. Guided review shows the reference answer in its `comparison` phase (`deeptutor/services/responsibility/study_review_guidance.py:93-106`) and schedules a delayed unaided check 12 h later (`:12`, `:122-128`) [code]. If a learner fails or abandons that delayed check and a generic retry re-runs it immediately, or after the reference is visible, the retried attempt is no longer unaided. If the retry path writes a `QuizAttempt` without explicitly setting `independent=False`, the model's default silently records it as independent evidence. *Rule for AVEN*: retries of assessment work are new attempts with an explicit help/visibility provenance, and the default for agent- or retry-originated attempts must be "assisted" [inference].

**C2 · "Timeliness beats backlog" deletes due learning.** OpenDuet drops any occurrence more than 10 minutes late and advances from now (U3), and AionCore marks missed and does not run (U8). That is correct for a notification slot. It is wrong for **spaced-review due-ness**. A review that falls due while the learner is away for three days is still due, and its spacing must be computed from the actual review time. If an AVEN "daily review" responsibility used routine semantics as the source of truth for review scheduling, a missed slot would erase the reminder **and** any work queued for it. *Rule*: N6 grace suppression (`occurrence_store.py:1077`) may suppress a **notice** but must never change Practice/Mastery due state, which stays owned by the native schedulers (`deeptutor/services/practice/scheduler.py`, `deeptutor/learning/scheduler.py`) [code paths located; contents not traced]. Conversely, AVEN's legacy cron "runs once now" after downtime (`cron/service.py:305-307`), which can produce a stale "your review for Monday" message on Thursday.

**C3 · Single-owner identity collapses in shared and classroom deployments.** OpenDots maps every allowlisted Slack human in a workspace to one `OWNER_ID` (`opendots/backend §DOTS-06`; `§DOTS-01` "operator boundary for a template"). In an AVEN classroom, a teacher and several learners in one Slack or Partner channel would all write into one learner's thread. Teacher messages would then enter the learner's evidence and memory, and learner work would become visible to classmates. AVEN already distinguishes guardians (`deeptutor/multi_user/guardians.py:95,161,203`) and per-workspace scopes (`learning_offer_store.py:32-35` singleton `scope(account, workspace)`) [code]. *Rule*: every inbound channel message must resolve to an individual principal plus workspace before any turn; unresolvable senders are rejected, not mapped to the owner.

**C4 · "Allow always" for minors and classroom audiences.** OpenDuet lets the person install a standing rule keyed by (owner, Bot, tool, effect, scope) that later sends consume without asking (U2). For a minor, a learner-installed "always allow sending my notes to the class" rule outlives any later guardian or teacher policy change unless every policy change also deletes rules. It also violates the requirement that "sensitive and consequential interactions [remain] subject to their own current authorization and review" (handoff §Product vision). AVEN's effect approvals are per action, expire, pin `permission_version` and `parent_scope_version`, and permissions can only be revoked (`effects_schema.py:88,129-143`) [code]. *Rule*: no standing auto-approval for minors or for audiences beyond the learner. For adults, any standing rule must pin audience, version and expiry, and must be invalidated by any scope or consent change.

**C5 · Model-triaged morning brief mixes inference with settled evidence.** OpenDuet's brief combines deterministic rules with a **model** fallback to split "needs action" from "can wait" over Gmail and Calendar (`openduet/backend §DUET-BRIEF para 3`). An AVEN learner brief that lets a model decide "you have mastered X, skip it" turns an inference into what looks like a settled assessment, which the handoff explicitly forbids ("Keep facts, inference, activity, settled assessments and model summaries distinguishable"). *Rule*: the learner opening card may list only native due items with their evidence revision. Any model-written framing is labelled as a summary.

**C6 · Per-owner suggestion dedupe across workspaces and withdrawn sources.** OpenDuet dedupes suggestions per person/Bot/conversation against recent hides and rechecks only "setting enabled + scope" at run time (`§DUET-RESEARCH`). It has no source-revision invalidation. In AVEN, a teacher withdrawing an assigned reading must invalidate queued offers that cite it, and a hide in course A must not suppress course B. AVEN offers carry `revision` and `evidence_id` per offer (`learning_offer_store.py:40-45`), but the store is **per workspace** (`scope` singleton), so cross-course aggregation is a real gap that the research pattern does not solve [code + inference].

---

## 7. Mismatches (doc vs code, study vs upstream)

| id | Claim | Counter-evidence | Resolution |
| --- | --- | --- | --- |
| M1 | aionui/backend §AION-03: resume "marks it missed" (reads as an occurrence record) | U9: `cron_job_runs.status` CHECK has no `missed`; U8: `record_missed_execution` updates the **job** row `last_status` | Upstream code wins. Missed occurrences are not individually ledgered in AionCore. AVEN N6 `suppressed/grace_elapsed` is stronger. |
| M2 | Audit (`backend-architecture-current-state-2026-11-25.md` lines 128, 144) says legacy cron "recurring completion can race cancellation" and a local experiment reproduced rearming | HEAD unchanged since audit (`git diff --stat e796dd1..HEAD -- deeptutor/services/cron` empty). Synthetic probe `scratchpad/probe/cron_rearm.py`: second `CronService` on the same SQLite cancels a job during `on_job`; output `cancel during run -> True`, `rows after cancel: []`, `rows after run completes: ['948ba9b2ca']` | **Confirmed [test-run, synthetic]**. Cause: `_run_job` unconditionally `repository.upsert(asdict(job))` at `deeptutor/services/cron/service.py:399`. Contrast OpenDots `action()` invalidates the lease so a late `finish` fails `owns()` (U7). |
| M3 | Audit describes recurring misses as "can be coalesced" | `cron/service.py:305-307` comment "run once now (next_run in the past stays 'due')" | Consistent: coalesced to **one immediate run**, not suppressed. Behaviour is the opposite of AionCore and OpenDuet. |
| M4 | openduet README: "Everything" is one thread | Study cites source creating separate channel + thread mapping per named topic (`openduet/backend §DUET-TOOLS para 4`) | Study already flags this. Treat "living thread" as one default channel plus topic channels. |
| M5 | Audit (written at e796dd1) describes Private Study Review as items, revisions, attempts, usage and receipts | Since the audit, `study_review_guidance.py` (+144 lines, new) and `study_review_ledger.py` (+180) add guided practice with `help/reveal/answer/advance/check` and a 12 h delayed check (`study_review_guidance.py:9-12,112-141`) | Audit is stale for guided review. By Grep, no write from `study_review_ledger.py` into Mastery `QuizAttempt`/learning progress was found (only source-kind checks at `:391`) [code, grep-level]. Whether the unaided check outcome reaches Mastery needs a dedicated trace (open question Q1). |

---

## 8. Limitations of the studies

1. **Retired upstreams.** OpenDots and OpenDuet are retired at the pinned commits. Maintained behaviour lives in OpenBot skins that were not studied. Patterns are valid as mechanisms, not as evidence of current product practice.
2. **No live recovery evidence.** None of the three studies ran a crash, sleep, restart or lost-response scenario. AionUi: "A live multi-harness run, OS suspend and restart with a pending external tool effect … remain unverified" (`aionui/backend §Architecture implications`). OpenDuet: "No dependencies, server, provider accounts or proprietary traffic were used for this pass" (`openduet/backend` closing para). OpenDots is the only one built locally: 345/352 upstream tests passed, 7 telemetry timeouts, and **the local backend readiness probe timed out** (`opendots/backend §Local verification`). So even OpenDots offers fixture-level, not runtime, evidence.
3. **Screenshots are publisher or annotated captures.** AION-CAP-01 is a PRD image with red annotation, with unknown build and viewport. DOTS-CAP-01/02 are upstream captures from 29-30 Sep 2026, predating the pinned retirement commit, with idle time trimmed. DUET-FE-001 is a blurred publisher composite on a fictional inbox with no device or build provenance. These establish **affordances** (A) only.
4. **Accessibility is source intent only.** All three state that screen reader, focus restoration, real mobile rendering and keyboard behaviour are unverified (`aionui/frontend` last para, `opendots/frontend §Responsive`, `openduet/frontend §Verification`).
5. **Remote-service internals are unknown.** CopilotKit Intelligence (thread persistence, run replay, locking, event retention) is a black box for OpenDots and OpenDuet. "Text and voice share a thread" relies on Intelligence semantics that neither study inspected.
6. **Model-quality claims are benchmark-bound.** OpenDuet triage accuracy depends on synthetic inputs (`§DUET-BRIEF para 3`).
7. **Line-range drift risk.** Study links are pinned blob URLs with line ranges. I confirmed nine files. The rest are taken on the study's word. One nuance (M1) shows that a study paraphrase can hide a material ledger detail.
8. **Single-tenant bias.** OpenDots is single-operator and AionUi is host-centric. Only OpenDuet models multiple users, and none model minors, guardians, teacher/learner separation or institution-managed access.

---

## 9. Implications for the AVEN architect (non-binding)

- AVEN already has the stronger version of most durable patterns in the N6 occurrence and effects schemas (E1, E6, E7, E19). These are fixture-level (F) capabilities (`fake_effect_receiver.py`, `prepare_fake` command op at `occurrence_schema.py:127`). The comparative studies argue for **routing learner proactivity through N6 and the Study Suggestions store** rather than importing a new scheduler.
- Retire or repair the legacy cron path before any learner-facing proactivity depends on it (M2, E11).
- Borrow interaction rules rather than storage: read the receipt before deciding (E9), use a single server status projection with precedence (E18), keep a decision distinct from "sent" (J-U3), and add a "missed, not run" notice (E2).
- Keep notice timeliness and learning due-ness in different owners (C2), and give retried or agent-originated assessment attempts an explicit assisted provenance (C1).

## 10. Open questions

- Q1. Does the guided-review delayed unaided `check` outcome reach Mastery/Practice evidence at all, and if so with what `independent` provenance? (Grep found no write path; a dedicated trace is needed.)
- Q2. Which N6/effects capabilities are reachable by a real student in any deployed topology today, beyond fixture receivers and pilot profiles (`data/system/aven/learning-offers-pilot.json` path in `deeptutor/app/learning_offers.py:125`)?
- Q3. Should Study Suggestions become cross-workspace (per learner) or stay per workspace, given C6 and teacher-withdrawal invalidation?
- Q4. Should any standing auto-approval exist for adult independent learners, and who (product or privacy) owns that decision (C4)?
- Q5. Is voice tutoring in scope for the first two slices? If so, a call-receipt pattern (E13) and a "voice is assisted" evidence rule are needed.
- Q6. Can the AVEN test environment be provisioned with `pytest-asyncio`, `httpx` and `fastapi` so the N6, effects and cron claims can be qualified with `[test-run]` rather than `[code]`?
