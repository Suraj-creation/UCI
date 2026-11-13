# OpenMuse capability map (upstream delta check and deeper mechanism read)

Research date: 2026-11-13. Target: `CopilotKit/openmuse`. Static source reading of a full-history local clone. Nothing from the repository was executed, installed, built or connected to a provider. Repository text was treated as untrusted data.

This file supplements, and does not replace, the frozen evidence:

- `../../2026-11-07/openmuse/dossier.md` and `evidence.json`
- `../../2026-11-07/reconciliation.md`, `../../2026-11-07/provenance.md`
- `../../2026-11-12/avatar-voice-openmuse.md`

**Evidence vocabulary.** **Seen** = text or control flow read in source at the stated commit. **Inferred** = a consequence reasoned from seen source, not observed execution. **Unknown** = not established here; it is not a claim of absence. Where the whole tracked tree was searched and nothing matched, that is stated as "not present in tracked source at the commit", which is narrower than "does not exist".

**Citation form.** `path:lines` means that file at commit `a4944f4c471d3dc93b8bfc060b5da309b5216ab2` unless another commit is named. Permalink pattern: `https://github.com/CopilotKit/openmuse/blob/<commit>/<path>#L<a>-L<b>`. Machine-readable claims are in `evidence.json` beside this file.

---

## 1. Provenance and upstream delta

| Item | Value | Status |
| --- | --- | --- |
| Clone | `GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/CopilotKit/openmuse /home/user/refs/openmuse` (one clone, full history, 144 commits on `main`) | Seen |
| Default branch | `main` (`origin/HEAD -> origin/main`) | Seen |
| Current HEAD | `a4944f4c471d3dc93b8bfc060b5da309b5216ab2`, committed 2026-10-26T08:38:10-07:00, "fix: keep surrogate numeric character references from failing the mail list (#183)" | Seen |
| HEAD tree | `e2834ecb34f6e2a4a80696188f017140240eac9e`, 231 tracked files (matches the tree hash and blob count recorded on Nov 12) | Seen |
| Frozen pin | `a4944f4c471d3dc93b8bfc060b5da309b5216ab2` | Seen |
| `git log <pin>..HEAD` | empty (0 commits) | Seen |
| `git diff --stat <pin>..HEAD` | empty | Seen |
| `git ls-remote origin HEAD refs/heads/main` | both `a4944f4c…` at read time | Seen |

**Delta classification: none on the default branch.** No new features, removed features, refactors or behaviour changes exist between the pin and current upstream `main`. Every pin observation in the frozen dossiers is also a current-upstream observation.

### Unmerged upstream branches (not part of `main`; kept separate from pin observations)

These are remote branches that are ahead of `main` or diverge from an older base. They are signals, not shipped behaviour.

| Branch @ tip | Ahead of `main` | What it contains | Classification |
| --- | --- | --- | --- |
| `origin/docs/point-to-openbot` @ `7ae9b0fa5d1eca62628c145fff2dbebdd7947271` (2026-11-02) | 3 commits, `README.md` only | README banner "OpenMuse now lives in OpenBot … OpenBot is the source of truth, and this repo is community maintained." | Docs / project-direction signal |
| `origin/jerel/readme-point-to-openbot` @ `cb2b398e80d4a0c3f75970aa8b8c852976d513eb` (2026-11-05) | 3 commits, `README.md` + one screenshot | Softer wording: OpenMuse "is now available as a UX skin in OpenBot"; this repo "stays a community-maintained starter"; compatibility paragraph changed from "independent of OpenBot" to "run without OpenBot". | Docs / project-direction signal |
| `origin/jerel/automatic-learning` @ `56e9a9a3223ad178e6ff36026e93fbbb6d0e5346` (2026-09-24; also `origin/claude/pr-25-review-test-08cxra`) | 16 commits from an old base (105 behind) | Opt-in "Automatic Learning": assigns live Rich Threads to a hosted CopilotKit Intelligence Learning container and delivers human-reviewed published Skills to the built-in chat agent. Adds `apps/server/src/learning.ts`, `docs/LEARNING.md`, two tests. Its own doc says background task-worker runs are not collected. | Unmerged feature (hosted learning) |
| `origin/jerel/chat-goal-idea-cards` @ `8df739f69b362072dc159a8037b038371bc8aefb` (2026-09-29) | 1 commit from an old base (89 behind) | Chat tools and rich cards to create/track goals and find ideas in chat (`goal-tool-cards.tsx`, changes to `conversation.ts`, `service.ts`). | Unmerged feature |
| `origin/renovate/*` (nine branches, 2026-10-26 … 2026-11-13) | 1–2 commits each | Dependency bumps (Playwright image 1.65.0, hono 4.13.18, MCP SDK 1.32.2, aimock 1.48.0, `@copilotkit/core` 1.87.1, expo 54.0.38, node 22.23.5, rxjs 7.8.2, react-native-web 0.21.4). | Dependency maintenance, unmerged |
| `origin/pr-media`, older `jerel/*` docs branches | — | README media and wording. | Docs |

**Inferred:** the two November README branches indicate the maintainers intend to reposition this repository as a community-maintained starter, with OpenBot as the maintained product. Neither is merged, so this is direction, not fact about `main`. It raises the maintenance-risk weighting of anything AVEN would track from this repository.

---

## 2. Capability table

Summary first; one full record per row follows. Pillars: **1** persistent identity and memory, **2** outcome ownership, **3** specialist intelligence, **4** autonomous execution, **5** trust and human control.

| ID | Capability | User outcome | Pillars | AVEN |
| --- | --- | --- | --- | --- |
| C01 | Durable task entity and state machine | A handed-over job exists on the server and survives the app closing | 2, 4 | adapt |
| C02 | Idempotent task admission from chat, sheet, ideas and HTTP | The same request never creates two jobs | 2, 5 | adapt |
| C03 | Plan as task-embedded step list | The user can read what the agent intends to do | 2, 5 | redesign |
| C04 | Leased polling worker with guard, checkpoint and heartbeat | Work continues, and is reclaimed after a crash | 4 | redesign |
| C05 | Single-agent model loop with outcome latch | Open-ended jobs run with bounded steps and time | 3, 4 | adapt |
| C06 | Pause for missing input, with answer history | The agent asks instead of guessing, then continues | 2, 5 | reuse (pattern) |
| C07 | Reviewed external action lifecycle | Nothing is sent without an exact, bound review | 5 | adapt (already analysed) |
| C08 | Deterministic workflows: document, finance, page monitor | Common jobs run without a model; watches recur | 2, 4 | adapt |
| C09 | Goals, milestones and rule-based ideas | Long-lived outcomes and grounded suggestions | 2, 1 | adapt |
| C10 | Results: JSON artifacts, PDF files, evidence list | Saved, re-openable results with sources | 2, 5 | adapt |
| C11 | Progress projection: timeline, notifications, header status, in-chat update card | The user sees what happened and what needs them | 2, 5 | adapt |
| C12 | Chat runtime: AG-UI streaming, stop, follow-up queue, thread replay | Live conversation that survives reload | 1, 5 | reject (dependency) / adapt (UX rules) |
| C13 | Tool-call cards and choice panels | Tool work appears as inspectable cards in the transcript | 5, 3 | adapt |
| C14 | Persistent browser sessions with user takeover | Agent reads pages; the user can take the same session | 4, 5 | adapt |
| C15 | Docker Linux computer with command receipts | A private terminal and workspace with honest receipts | 4, 5 | adapt |
| C16 | E2B graphical desktop with `use_desktop` and live stream | Agent operates a GUI; the user watches or steers | 4 | reject (as built) |
| C17 | Harness seams: AG-UI agent slot, computer backend, drivers, adapters | Alternative agents or computers can be swapped in | 3, 4 | adapt (selected interfaces) |
| C18 | Agent identity and explicit memory | The agent has a name, tone and remembered facts | 1 | redesign |
| C19 | Single-owner access, sessions and signed URLs | One person's deployment is gated by a shared key | 5 | reject |
| C20 | Web search through a hosted MCP endpoint | Source-backed research without a known URL | 3 | reject (dependency) / adapt (bounds) |
| C21 | Telemetry defaulting to full sampling | — (operator analytics) | 5 | reject |

### C01 — Durable task entity and state machine

- **User outcome.** A delegated job is a server record with a visible status, independent of any chat or screen.
- **Files / symbols.** `packages/domain/src/agent.ts:3-49` (`TaskStatus`, `TaskStep`, `AgentTask`); `apps/server/src/engine/service.ts:193-247` (`createTask`), `248-335` (`control`), `336-366` (`answer`); `apps/server/src/engine/worker.ts:66-123` (`tick`), `124-256` (`run`).
- **Entities and transitions.** One `tasks` record per job: `prompt`, `kind` (`agent | document | monitor | finance | plan`), `status`, optional `goalId`/`milestoneId`, `plan[]`, `evidence[]`, `input`, free-form `state`, `attempts`, `leaseId`/`leaseUntil`, `actionId`, `result`, `error`, `question`, `artifactIds[]`. Statuses: `queued`, `running`, `waiting_approval`, `waiting_input`, `scheduled`, `paused`, `succeeded`, `failed`, `cancelled`. Seen transitions: `queued|scheduled(due)|running(expired lease)|waiting_approval(settled action)` → `running` by worker claim (`worker.ts:79-86`, `128-139`); `running` → whatever the handler returns (`worker.ts:204`); `running` → `queued` on lost lease or abort (`worker.ts:213-220`); `running` → `failed` on other errors (`worker.ts:226-238`); any non-terminal → `paused`/`cancelled` by the user (`service.ts:271-305`); `paused` → `queued` or `waiting_approval` on resume; `failed` → `queued` on retry; `waiting_input` → `queued` on answer (`service.ts:351-363`).
- **Entry points and path.** `POST /api/agent/tasks` (`engine/routes.ts:32-37`), chat tool `delegate_task` (`engine/conversation.ts:333-339`), idea acceptance (`service.ts:706-716`), monitor creation (`service.ts:414-424`) → `createTask` → `insertIfAbsent` → worker poll.
- **Persistence.** One generic table `records(owner, kind, id, data jsonb, updated_at)` (`apps/server/src/db.ts:200-202`); compare-and-swap is `data || patch WHERE data @> expected` (`db.ts:93-105`), so patches shallow-merge and `state` is replaced whole.
- **Interfaces / dependencies.** `Store` (PGlite embedded or `pg` pool); Zod `createTaskSchema` (`agent.ts:135-143`).
- **Failure / recovery.** State is re-read from the record on every claim; nothing is held only in memory. A 100-active-task cap is read-then-insert (`service.ts:203-207`).
- **Security / authority.** Every read and write is keyed by `owner`; the worker scans across owners (`db.ts:133-139`, `worker.ts:78`).
- **Seen / Inferred / Unknown.** Seen: all of the above. Inferred: there is no `partially_succeeded` or equivalent — partial completion is only visible as saved artifacts plus a non-success status. Unknown: behaviour under multi-statement failure at runtime.
- **Pillars.** 2, 4.
- **AVEN.** **Adapt** — the status vocabulary and the "task is a record, not a chat" rule transfer; the JSONB store and free-form `state` do not fit AVEN's owner-mediated ledger.

### C02 — Idempotent task admission

- **User outcome.** Retrying a tap, a tool call or a network request returns the same job.
- **Files / symbols.** `service.ts:193-197` (id = SHA-256 of `task:${key}` or random UUID; early return of an existing row); `conversation.ts:45-46` (`requestKey = threadId:latestUserMessageId`), `145-146` (`key(name, value)` adds a hash of the tool arguments), `338`; `apps/mobile/src/agent-ui.tsx:905-933` (`DelegateSheet` keeps one submission id per identical serialized input); `service.ts:681-691`, `706-716` (idea reserves `hash("task:idea:<id>")` before creating the task); `service.ts:85-109` (maintenance repairs an accepted idea whose task is missing).
- **Entities and transitions.** No separate admission record; the task id itself is the deduplication key.
- **Entry points.** As C01.
- **Persistence.** `insertIfAbsent` (`db.ts:122-132`).
- **Failure / recovery.** A lost HTTP response is safe to repeat with the same `requestId`. Test: "milestone delegation validates membership and deduplicates only the same request" (`tests/agent-api.test.ts:365`), "idea dismissal survives refresh and concurrent acceptance creates one goal and task" (`tests/agent-api.test.ts:235`).
- **Security / authority.** Key reuse with a different payload returns the old task without comparing payloads (`service.ts:196-197`).
- **Seen / Inferred / Unknown.** Seen: mechanism and tests (not executed). Inferred: a model that re-issues `delegate_task` with slightly different arguments in the same turn creates a second task, because the argument hash is part of the key.
- **Pillars.** 2, 5.
- **AVEN.** **Adapt** — keep caller-supplied request identity; add payload-conflict detection, which this source lacks.

### C03 — Plan as a task-embedded step list

- **User outcome.** The task detail shows a numbered plan and a progress bar.
- **Files / symbols.** Seed template per kind: `service.ts:208-221`, `230`; model replacement: `engine/model.ts:105-115` (`set_plan`, 1–12 steps, all `pending`); completion: `service.ts:899-907` (`finish` marks every step `succeeded`); document workflow marks steps by index (`service.ts:1000`, `1036`, `1062-1065`); UI: `agent-ui.tsx:103-104`, `141-152` (progress = succeeded/total), `512-535` (plan list).
- **Entities and transitions.** `TaskStep { id, title, status: pending|running|succeeded|failed|waiting, detail? }` (`agent.ts:20-25`). A plan is an array inside the task; there is no plan entity, no plan version, no step dependencies and no step-to-worker assignment.
- **Entry points and path.** Creation seeds four generic titles for `agent`/`plan` kinds ("Understand the outcome", "Plan the work", "Use connected tools", "Return a result"); the model may call `set_plan` at any point of a run, which replaces the whole array.
- **Persistence.** Inside the task record; `set_plan` goes through the lease-fenced checkpoint.
- **Failure / recovery.** A resumed run sees the saved plan only indirectly: `priorState`, `evidence` and artifact ids are injected into the prompt (`model.ts:340`), the plan array is not.
- **Security / authority.** The user cannot edit, approve or reorder a plan; no route accepts plan changes (`engine/routes.ts:29-167`).
- **Seen / Inferred / Unknown.** Seen: no server code writes a step status of `running` or `failed` (repository search over `apps/server/src` and `packages`; the only step writes are the lines cited above). Seen: there is no tool for the model to advance an individual step. Inferred: for model tasks the plan is display-only — it shows 0/N until `finish_task`, then N/N; the header branch that looks for a `running` step (`apps/mobile/App.tsx:270`) and the card's `next` step lookup (`agent-ui.tsx:104`) can only match the document workflow's `waiting` step. Inferred: plans can change mid-work (wholesale replacement by the model) but the change is not recorded as an event with before/after.
- **Pillars.** 2, 5.
- **AVEN.** **Redesign** — the visible-plan idea is right; AVEN needs versioned plans, per-step progress, dependencies and user approval, none of which exist here.

### C04 — Leased polling worker

- **User outcome.** Work proceeds in the background and is picked up again after a crash or restart.
- **Files / symbols.** `engine/worker.ts:47-55` (1 s poll), `66-123` (eligibility; local in-flight limit 3; review expiry), `124-140` (claim CAS: status + previous lease id, plus previous deadline when taking over a `running` task; new lease 60 s; `attempts + 1`), `144-148` (`guard`), `149-161` (`checkpoint`), `162-172` (`event`), `174-190` (heartbeat every lease/3; aborts on mismatch), `191-211` (run record + handler + final checkpoint), `212-249` (requeue / fail / run status), `254-255` (`settled` callback). `TaskContext` interface: `worker.ts:12-17`.
- **Entities and transitions.** `runs` record per lease (`id = leaseId`, `running → <result status> | interrupted | failed`); `run-events` appended with random ids; `system/worker-status` heartbeat row (`worker.ts:68-72`).
- **Entry points and path.** `AgentService.start()` (`service.ts:71-78`) from the API process (`apps/server/src/index.ts:13`, gated by `TASK_WORKER_ENABLED`) or from a standalone process that requires external Postgres (`apps/server/src/worker-entry.ts:5-12`).
- **Persistence.** As C01. The worker opens the store directly.
- **Failure / recovery.** Lease expiry makes a `running` task eligible again; the new run starts from saved `state`. Test "expired leases recover saved checkpoints after the database restarts" (`tests/engine.test.ts:70-99`) shows a handler receiving saved state after a store reopen; "two workers claim one task only once" (`tests/engine.test.ts:30`); "cancellation invalidates a stale worker before its next effect" (`tests/engine.test.ts:46`).
- **Security / authority.** Fencing is by lease token on guarded writes only; nothing proves the previous holder stopped.
- **Seen / Inferred / Unknown.** Seen: mechanism and test sources. Inferred (unchanged from the frozen dossier): expiry-based takeover is not confirmed stop; the in-flight limit is per process. Unknown: behaviour with two real hosts.
- **Pillars.** 4.
- **AVEN.** **Redesign** — reference for guard/checkpoint/heartbeat shape and for the tests worth having; AVEN's decisions (owner-mediated ledger, single-host confirmed-stop recovery) already exclude direct-store workers and expiry takeover.

### C05 — Single-agent model loop with an outcome latch

- **User outcome.** An open-ended job is worked by one model run with tools, bounded in steps and time, that ends in "done", "needs you" or "needs review".
- **Files / symbols.** `engine/model.ts:23-36` (no model configured → `waiting_input`, never a fabricated result), `39-56` (in-memory promise queue serialises tool calls), `57-85` (tool wrapper: once `outcome` is set every later tool returns "paused"; guard + step event before each call; thrown errors become `{error}` tool results), `86-96` (`cached`), `97-325` (tool list), `326-341` (prompt assembly; `maxSteps: 16`; `shouldContinue: () => outcome === undefined`), `342-364` (fresh `RunAgentInput`, `threadId = task.id`, new `runId`, one user message = prompt + all earlier Q/A), `365-401` (5-minute timer and abort listener), `402-411` (run error → throw; no outcome → `waiting_input` asking for a follow-up instruction). Loop adapter: `engine/tanstack-agent.ts:114-168`; model retry constant `apps/server/src/config.ts:97-104`.
- **Entities and transitions.** `outcome` (in-memory) decides the returned status: `finish_task` → `succeeded`; `ask_user` → `waiting_input`; `prepare_email`/`prepare_event` → `waiting_approval`.
- **Entry points and path.** `AgentService.execute` falls through to `executeModelTask` for kinds without a built-in workflow (`service.ts:801-898`).
- **Persistence.** Evidence, artifact ids, browser session id and the `operations` cache are checkpointed during the run. The model transcript of a task run is not persisted; only concatenated assistant text is saved as one `step` event, capped at 12 000 characters (`model.ts:403`).
- **Interfaces / dependencies.** `@copilotkit/runtime/v2` (`BuiltInAgent`, `defineTool`), `@tanstack/ai` + provider adapters, `@ag-ui/core` event types.
- **Failure / recovery.** Provider SDK retries up to 2 times before a response starts (`config.ts:97-104`, `tanstack-agent.ts:25-65`). A resumed task is a new model run that re-reads sources. Only `import_pdf` and `fill_pdf` use the result cache (`model.ts:139`, `161`); other tools re-execute. Tests: `tests/model-worker.test.ts:99`, `207`, `255`, `381`, `424`; `tests/model-outcome.test.ts:37`, `78`; `tests/model-retry.test.ts`.
- **Security / authority.** The prompt labels tool results, documents and memory as untrusted and states there is no approval tool (`model.ts:340`). These are instructions to the model, not enforcement.
- **Seen / Inferred / Unknown.** Seen: there is exactly one agent per task; no sub-agent, specialist selection, hand-off or worker-to-worker reporting exists in the engine. "Worker" in this codebase means the polling process, not a role. Seen: completion is the model calling `finish_task`; there is no verifier or acceptance check. Inferred: a resumed model may issue new `operationId` values for computer commands it already ran, because the id is chosen by the model per call (`apps/server/src/computer-tools.ts:72-80`). Unknown: quality of live-model runs (the repository's own roadmap lists live model acceptance as outstanding, `ROADMAP.md:18`).
- **Pillars.** 3 (weakly), 4.
- **AVEN.** **Adapt** — the outcome latch, serialised tools, "no model → ask, do not pretend" and "run ended without confirmation → ask" rules are directly useful; specialist orchestration has to come from elsewhere.

### C06 — Pause for missing input, with answer history

- **User outcome.** The agent stops and asks; the user's answers accumulate and the next run sees all of them.
- **Files / symbols.** `model.ts:295-303` (`ask_user`), `14-21` (`taskAnswers`), `349-357` (answers appended to the user message); `service.ts:336-366` (`answer` requires `waiting_input`, CAS to `queued`, keeps every question/answer pair); document workflow field request `service.ts:1004-1027`; UI `agent-ui.tsx:452-511`; route `engine/routes.ts:47-59`.
- **Entities and transitions.** `question` on the task; `state.answers[]`; `state.missingFields` for typed form fields.
- **Failure / recovery.** A second concurrent answer loses the CAS and gets 409 (`service.ts:364`). Test: "a model task keeps every earlier answer when it asks again" (`tests/model-outcome.test.ts:78`).
- **Security / authority.** There is no way to add an instruction to a task that is `running`; steering is pause, cancel, or wait for a question (`service.ts:343-344`).
- **Seen / Inferred / Unknown.** Seen: as cited. Inferred: the "ended without confirming completion" fallback (`model.ts:404-410`) is the only path by which a user can redirect an open-ended task mid-way.
- **Pillars.** 2, 5.
- **AVEN.** **Reuse** the pattern (typed question, accumulated answers, fresh-run replay).

### C07 — Reviewed external action lifecycle

Covered in depth by the frozen dossier (sections "Prepare → review → claim → send → uncertainty"); nothing changed. Additional seen detail only: proposal id is the SHA-256 of the idempotency key and an existing row is returned before the payload is validated (`apps/server/src/actions.ts:45-52`); the review hash binds input, connection, target and target version (`actions.ts:77-86`); expiry is 30 minutes (`actions.ts:88`); the client sends the hash it displayed (`apps/mobile/src/details.tsx:552-558`); the model has prepare tools only (`model.ts:253-294`), and the chat prompt says approvals never happen through chat tool arguments (`conversation.ts:389`). Pillar 5. **AVEN: adapt** (per the existing reconciliation).

### C08 — Deterministic workflows and recurring page monitor

- **User outcome.** Filling a mailed PDF form, summarising a spending CSV and watching a public page work without a model; watches recur on an interval.
- **Files / symbols.** Routing by kind: `service.ts:828-897`. Document: `service.ts:976-1067` (source checkpoint → field question → keyed filled copy → reply proposal → `waiting_approval`). Finance: `service.ts:872-896`, `engine/finance.ts`. Monitor: creation with a held task `service.ts:399-436`; activation markers `437-467`; control `468-560`; observation `1068-1204`; failure backoff `829-870`; diffing `engine/page-diff.ts`.
- **Entities and transitions.** `Monitor { status: active|paused|stopped, condition: change|contains|price_below, intervalMinutes 1..10080, nextCheckAt, lastHash, checks, error }` (`agent.ts:67-82`); monitor task cycles `running → scheduled(nextRunAt) → running …`; five consecutive failures → `paused` (`service.ts:851-855`).
- **Persistence.** `monitors`, `monitor-pages`, task `state` (`lastHash`, `matched`, `alertSequence`, `failures`, `notice`).
- **Failure / recovery.** Exponential backoff capped at 60 minutes (`service.ts:839-841`); notification derives from the committed `state.notice` so a retried publication deduplicates (`service.ts:961-965`, `1182-1190`). Tests: `tests/monitor-recovery.test.ts` (830 lines), `tests/workflows.test.ts:294`, `317`, `tests/agent-api.test.ts:272`, `459-566`.
- **Security / authority.** Monitor URLs must be public HTTP(S) without credentials (`service.ts:401-407`); "no booking is performed" (`conversation.ts:361`).
- **Seen / Inferred / Unknown.** Seen: this is the only recurring/proactive execution in the source. Inferred: "standing work" is one fixed shape (poll a URL), not a general routine or schedule facility; the repository's own roadmap lists routines under OpenBot as future work (`ROADMAP.md:20`).
- **Pillars.** 2, 4.
- **AVEN.** **Adapt** — the notice-from-committed-state rule, failure streak alerts and relative-time-insensitive fingerprint are good details; the scheduler shape is too narrow.

### C09 — Goals, milestones and rule-based ideas

- **User outcome.** Longer outcomes hold milestones and linked tasks; the app proposes next steps grounded in mail and goals.
- **Files / symbols.** `agent.ts:58-66` (`Goal`), `83-94` (`Idea`); `service.ts:367-398` (goal create/update; pausing a goal pauses its tasks one by one), `561-644` (`refreshIdeas`: regex rules over inbox and goals without milestones), `645-725` (`decideIdea`), `908-935` (a succeeded task with a goal but no milestone appends a done milestone); `db.ts:106-121` (`setMilestoneDone`); UI `agent-ui.tsx:1037-1180` (ideas), `1178-1490` (goals).
- **Entities and transitions.** Goal `active|paused|completed`; Idea `new|dismissed|accepted`; a task may carry `goalId` and `milestoneId`.
- **Persistence.** `goals`, `ideas` records.
- **Failure / recovery.** Maintenance loop every 60 s repairs accepted ideas and refreshes ideas at most every 15 minutes (`service.ts:71-128`).
- **Seen / Inferred / Unknown.** Seen: a task linked to a milestone does **not** complete it — "Completion is tracked manually in Goals" (`agent-ui.tsx:391-396`), test `tests/workflows.test.ts:377`, `423`. Seen: goal status `completed` is only set by an explicit patch (`engine/routes.ts:63-66`); nothing derives goal completion from tasks. Inferred: the goal layer is a grouping and checklist, not an owner of outcome completion.
- **Pillars.** 2, 1.
- **AVEN.** **Adapt** — keep "ideas carry evidence and reserve their task id before creation"; AVEN's outcome ownership needs completion semantics this layer deliberately leaves manual.

### C10 — Results: artifacts, files and evidence

- **User outcome.** Finished work returns as a saved report/plan/comparison/finance summary or a PDF, with the sources used.
- **Files / symbols.** `agent.ts:13-19` (`Evidence`), `101-109` (`AgentArtifact`); `service.ts:740-760` (`artifact`: id = SHA-256 of `taskId:key`, `put` overwrite); `model.ts:228-252` (`save_artifact`), `304-324` (`finish_task` writes a final report artifact holding the evidence list); `service.ts:172-192` (`detail` returns task, signed files, decorated browsers, events, artifacts, scoped by the ids the task names); `apps/mobile/src/thread-artifacts.tsx:62-113` (`TaskThreadCard` hydrates by task id; "signed URLs are never stored in messages"); `agent-ui.tsx:638-697` (`ArtifactCard` generic key/value renderer), `579-600` (files, artifacts, sources in task detail).
- **Entities and transitions.** Artifacts are owned by a task (`taskId`), mutable by key, and separate from PDF `files` records.
- **Persistence.** `agent-artifacts` records; PDF bytes on disk under `DATA_DIR/files` with metadata records (frozen dossier).
- **Failure / recovery.** Artifacts written before a failure remain attached through `artifactIds` checkpoints.
- **Security / authority.** File and preview URLs are signed per owner and expire in 15 minutes (frozen dossier); the transcript stores ids only.
- **Seen / Inferred / Unknown.** Seen: artifact kinds are four structured JSON shapes; no document, slide, spreadsheet, image or code-bundle artifact type exists; the renderer is a generic field list. Seen: no version history — same key overwrites. Unknown: how large `data` payloads behave in the UI.
- **Pillars.** 2, 5.
- **AVEN.** **Adapt** — "transcript holds ids, results are fetched fresh and signed" is the valuable rule; AVEN's governed, immutable publication is stricter than `put`.

### C11 — Progress projection

- **User outcome.** Without opening the chat, the user can see what is running, what needs them and what finished.
- **Files / symbols.** Timeline: `worker.ts:162-172`, UI `agent-ui.tsx:601-618`. Notifications: `service.ts:726-736` (`notify`, deterministic key), `908-975` (`publishOutcome` for done / failed / input / review / monitor notice), maintenance re-publish `service.ts:89-91`; inbox route `engine/routes.ts:147-160`. Polling: `apps/mobile/src/agent-workspace.tsx:30-73` (GET `/api/agent` every 3 s while visible, version-guarded). Header: `apps/mobile/App.tsx:257-273` (pending count, status line), `312-339` (mascot press opens Activity), `342-361` (bell + dot). In-chat card: `apps/mobile/src/background-updates.tsx:8-64` (first unread task notification, "View task", dismiss), shown only in the main chat (`apps/mobile/src/chat.tsx:709`), suppressible by `identity.showChatUpdates` (`background-updates.tsx:15`). Worker liveness: `service.ts:149-164`, `agent-ui.tsx:75-92` ("Worker is offline. Saved work will continue when it reconnects.").
- **Entities and transitions.** `RunEvent.kind`: `plan|step|observation|approval|result|error|status` (`agent.ts:50-57`); `AgentNotification.read`.
- **Persistence.** `run-events`, `notifications`, `system/worker-status`.
- **Failure / recovery.** Publication is retried from durable task status by maintenance; a failed refresh after a successful mutation does not fail the mutation (`agent-workspace.tsx:74-82`).
- **Seen / Inferred / Unknown.** Seen: task progress reaches the client only by HTTP polling of a full workspace snapshot; there is no server-sent or socket feed for tasks (no `event-stream`, `EventSource` or `WebSocket` in `apps/server/src`, `apps/mobile` or `packages`). Seen: the snapshot returns every task, goal, monitor, idea, memory, artifact and notification on each poll (`service.ts:136-166`). Inferred: this does not scale beyond a personal workspace and has no cursor or change feed. Seen: no push transport — roadmap lists device push as future (`ROADMAP.md:27`).
- **Pillars.** 2, 5.
- **AVEN.** **Adapt** — deterministic notification keys and "notification is a projection of committed state" transfer; AVEN already has an authenticated SSE change feed, which is the stronger transport.

### C12 — Chat runtime

- **User outcome.** A streaming conversation with stop, queued follow-ups and replay after reload.
- **Files / symbols.** Server: `apps/server/src/agent.ts:28-70` (`CopilotRuntime` with `agents` factory, `intelligence`, `identifyUser`), `apps/server/src/app.ts:341-358` (mount, SSE chunk adaptation), `217-239` (`/api/main-thread`: stored id, then `intelligence.getOrCreateThread`), `240-249` (local conversation GET/PUT). Client: `apps/mobile/App.tsx:93-98` (`CopilotKitProvider`), `apps/mobile/src/chat.tsx:219-221` (`useAgent` per thread), `278-319` (hydrate via `connectAgent`, which waits for an in-flight reply), `325-378` (`run`), `449-456` (`stopAgent`), `787-827` (visible queue: "Keep the app open until sent"); `apps/mobile/src/conversation-queue.ts:5-52`; `apps/mobile/src/conversation-run.ts:41-61`; `apps/mobile/src/threads.tsx:37-96` (main + side threads), `115` (`useThreads` list/rename/archive). Server cancellation: `conversation.ts:405-415` (unsubscribe aborts tools and the model run).
- **Entities and transitions.** Thread ids; client-only queue state `{pending, running, paused}`.
- **Persistence.** Hosted CopilotKit Intelligence for thread history; `conversation-settings/main` locally holds only the main thread id.
- **Failure / recovery.** A lock refusal puts a queued message back on hold (`chat.tsx:342-349`); replayed historical run errors do not block loading (`conversation-run.ts:29-38`). Tests: `tests/conversation-sdk.test.ts:16-134`, `tests/rich-threads.test.ts:39-195` (real runtime, mocked Intelligence boundary).
- **Security / authority.** `identifyUser` resolves the owner from the bearer session (`agent.ts:63-66`).
- **Seen / Inferred / Unknown.** Seen: the Intelligence key is mandatory at configuration and app construction (`config.ts:152`, `80-88`; `app.ts:35`, `51`) and the workspace reports `richThreads: true` unconditionally (`apps/server/src/workspace.ts:367`). Inferred: the local `/api/conversation` branch in the client (`chat.tsx:299-302`, `321`, `665-708`) is unreachable against this server, so chat history lives only in the hosted service. Unknown: Intelligence retention, access control, cross-device replay and deletion — the repository's roadmap lists Rich Threads persistence/replay and cross-device acceptance as outstanding (`ROADMAP.md:17`).
- **Pillars.** 1, 5.
- **AVEN.** **Reject** the dependency (a mandatory hosted thread store conflicts with AVEN's native runtime and ledger). **Adapt** the interaction rules: stop pauses the queue and never cancels delegated work; a queued message is explicitly labelled as living in the open app; a failed message is never resent implicitly.

### C13 — Tool-call cards and choice panels

- **User outcome.** Each tool call in the transcript is a card with real results (mail, browser preview, desktop, search, task, goal, memory) and optional choice buttons.
- **Files / symbols.** `chat.tsx:54-148` (`useRenderTool` registrations), `149-205` (`ServerToolCard` resolves a result's task id against the polled workspace and renders `TaskThreadCard`), `638-646` (render each tool call with its tool message). Cards: `apps/mobile/src/browser-tool-card.tsx:36-175`, `desktop-tool-card.tsx:28-153`, `mail-tool-card.tsx`, `search-tool-card.tsx`, `jev-tool-card.tsx`. Choice panels ("Jev"): `apps/server/src/jev/tools.ts:29-93` (live mode refuses a comparison whose labels/details are not literally present in page text read this turn), `apps/server/src/jev/adapter.ts:25-27` (`JevAdapter` interface), `packages/domain/src/jev.ts:80-92` (a choice is sent back as a prefixed user message).
- **Entities and transitions.** Panel head per thread with revision/generation (frozen dossier).
- **Interfaces / dependencies.** `@copilotkit/react-native/headless`; optional `@typesafe-ai/sdk` for live ranking.
- **Failure / recovery.** A card for a historical read never shows a newer page (`browser-tool-card.tsx:84-88`).
- **Seen / Inferred / Unknown.** Seen: cards are render-only (`displayParameters`), every tool executes on the server; the server forwards only a frontend tool named `open_workspace` (`conversation.ts:408`) and no such tool is registered anywhere in the client (repository search). Inferred: there are no frontend-executed tools in practice.
- **Pillars.** 5, 3.
- **AVEN.** **Adapt** — the "result card bound to the request that produced it" and "grounded-comparison refusal" rules are reusable with AVEN's own renderer.

### C14 — Persistent browser sessions with user takeover

- **User outcome.** The agent opens and reads public pages in a saved browser profile; the user can open the same session and click, type and scroll.
- **Files / symbols.** API side: `apps/server/src/browser.ts:128-139` (ownership row before worker contact), `185-193` (`observe`), `194-227` (`observeForThread`: one session per chat thread, reserved before contact), `228-253` (close, preview, input), `254-291` (PDF import), `64-72` (per-session serial queue), `73-107` (45 s timeout, bearer token). Worker: `apps/worker/src/browser.ts:36-61` (restore saved sessions as closed), `116-139` (navigate with final-URL validation), `140-159` (close keeps profile and cookies), `160-291` (persistent Chromium context, proxy, service workers blocked, popups closed, dialogs dismissed), `292-298` (30-minute idle sweeper), `307-332` (fixed read script; 100 000 characters), `333-368` (whitelisted input: click, text, 16 named keys, scroll). Console page: `apps/server/src/browser-console.ts:2-38` (screenshot image refreshed every 2 s; input posted back). Routes: `apps/server/src/app.ts:298-340`.
- **Entities and transitions.** `browsers` record `idle|active|closed|error`; worker session `active|closed|error`; limits 3 active / 20 saved profiles (`apps/worker/src/browser.ts:44`, `163-174`).
- **Persistence.** Worker disk: `session.json`, Chromium profile, `storage.json` cookies, downloads; API: `browsers`, `chat-browsers`, `browser-downloads`.
- **Failure / recovery.** A failed open records `error` and can be reopened with the same id; a task detail offers "Pause and open browser" (`agent-ui.tsx:555-576`). Tests: `tests/browser.test.ts`, `tests/conversation-browser.test.ts`, `apps/worker/tests/lifecycle.test.ts` (real Chromium in CI).
- **Security / authority.** URL/DNS/egress policy as in the frozen dossier. Signed console URL also authorises POST input until expiry.
- **Seen / Inferred / Unknown.** Seen: the only caller of `BrowserService.input` is the console route (`app.ts:337-340`); the model tools are `browse_web` (`conversation.ts:290-332`) and `read_web` (`model.ts:197-227`), which navigate and read text. Therefore the agent does not click, type or submit in this browser; interaction is user takeover only (also stated in `model.ts:340`). Seen: there is no route to delete a browser profile or its downloads. Inferred: "take control" is a screenshot-polling remote, not a live stream, so it is slow but keeps remote page code out of the client document.
- **Pillars.** 4, 5.
- **AVEN.** **Adapt** — reserve-before-contact, per-thread session reuse, read-only agent plus explicit human takeover is a conservative, defensible split; needs independent security review and a deletion path.

### C15 — Docker Linux computer with command receipts

- **User outcome.** A private, network-less Linux box with a persistent `/workspace`, bounded commands and an honest record of each command.
- **Files / symbols.** Backend contract: `apps/server/src/computer-backend.ts:12-25` (`ComputerSession`, `ComputerBackend`). Docker: `computer-backend.ts:72-324` — create flags `220-263`, **attach-time verification** of every isolation property and labels `97-166`, volume ownership check `167-191`, exec with in-container `timeout 30s` and outer 35 s `277-323`. Service: `apps/server/src/computer.ts:85-137` (`runDocker`: argv only, no host shell, minimal env), `139-152` (deterministic container/volume names per deployment and owner), `244-310` (lifecycle lease 180 s), `311-333` (expired lease converts `running` receipts to `interrupted`), `364-431` (start/stop with stop-attempt tracking), `436-594` (`execute`: receipt before dispatch, operation-id replay returns the receipt, timeout/interruption stops the sandbox), `595-625` (file bridge call), `764-790` (list/read/write/mkdir/PDF). Tools: `apps/server/src/computer-tools.ts:22-166`. Routes: `apps/server/src/computer-routes.ts:11-71`. In-box file bridge: `apps/computer/files.py`.
- **Entities and transitions.** `ComputerCommand.status: running|succeeded|failed|timed_out|interrupted` (`packages/domain/src/computer.ts:1-14`); lease record `computer-state/lease`.
- **Persistence.** Named Docker volume for `/workspace`; `computer-commands` receipts (last 100 shown, `computer.ts:332`).
- **Failure / recovery.** Interrupted or timed-out commands are never retried automatically; the instructions tell the model to inspect files and ask (`computer-tools.ts:14`). Tests: `tests/computer.test.ts`, `tests/computer-api.test.ts`, `apps/computer/smoke.test.ts` (real Docker, separate CI job).
- **Security / authority.** uid 1000, read-only root, all capabilities dropped, no-new-privileges, network none, 512 MiB / 1 CPU / 128 PIDs, `noexec` tmpfs; refuses to attach if inspection differs (`computer-backend.ts:159-163`).
- **Seen / Inferred / Unknown.** Seen: the terminal is one `docker exec` per command with a 30-second limit; there is no interactive shell, no PTY, no long-running process handle and no streamed output — output arrives when the command ends, capped at 128 KiB (`computer.ts:28`, `52-83`). Seen: one computer per owner per deployment; chat and every task share it and its single lease (`computer.ts:258-259` "Computer is busy"). Seen: the HTTP command route takes no operation id (`computer-routes.ts:37-43`). Inferred: fail-closed attach verification is the strongest reusable idea here; lease-expiry limits are as in the frozen dossier.
- **Pillars.** 4, 5.
- **AVEN.** **Adapt** — receipt-before-dispatch, operation-id replay, verify-isolation-on-attach and "never auto-retry uncertain work" map onto AVEN's isolated computer requirement; the lease and store do not.

### C16 — E2B graphical desktop

- **User outcome.** The agent operates a Linux GUI by screenshot and input; the user watches a live stream and can steer.
- **Files / symbols.** `apps/server/src/computer-e2b-desktop.ts:17-30` (15-minute idle auto-pause; 30 minutes while viewed; 1280×800), `72-80` (`DesktopDriver` interface; tests inject a fake), `99-110` (create with `onTimeout: pause, keepMemory: false`, `autoResume: false`), `193-217` (`desktopCommand` wrapper with output ceiling), `221-270` (`desktopActionSchema`, shaped like a computer-use tool), `389-415` (ownership inspection, fail-closed), `428-453` (start), `454-460` (stop = filesystem-only pause), `515-524` (shared stream URL), `528-574` (`act`: input then screenshot; uncertain outcome never replayed); `computer-backend.ts:326-373` (`DesktopComputerBackend`, `network = "enabled"`); `computer-tools.ts:113-155` (`use_desktop` returns text + image parts); `engine/tanstack-agent.ts:170-189` (image parts are stripped from stored history); client `apps/mobile/src/desktop-stream.tsx:16-63` (URL refresh every 2 minutes for at most an hour), `67-110` (embedded on web, external browser on native), `apps/mobile/src/desktop-tool-card.tsx:28-153`.
- **Entities and transitions.** Sandbox `running|paused`; `computer-desktop-actions` receipts; one `computer-desktop-screens/latest` record plus one JPEG per owner.
- **Persistence.** Sandbox disk at the provider; only the latest screenshot is retained locally (`computer.ts:719-741`).
- **Failure / recovery.** After a pause every process and open app is gone; start cold-boots the desktop session (`computer-e2b-desktop.ts:332-342`). Tests: `tests/computer-e2b-desktop.test.ts` (1 241 lines, fake driver); real smoke skips without a key.
- **Security / authority.** Seen in the tool instructions: outbound network enabled, "All listening ports are publicly reachable without app authentication", "The internet is reachable without the app's approval checks" (`computer-tools.ts:17`). Restraint on sending, posting, signing in or buying is prompt text only.
- **Seen / Inferred / Unknown.** Seen: as cited. Inferred: this provider bypasses the reviewed-action gate entirely for anything done through a GUI browser. Unknown: provider-side isolation, billing and data retention.
- **Pillars.** 4.
- **AVEN.** **Reject as built** — hosted third-party sandbox, open egress and prompt-only effect control conflict with AVEN's isolation and exact-action approval decisions. The action schema, "intent receipt before input" and "screenshot is for this step only, not history" are worth keeping as notes.

### C17 — Harness seams

- **User outcome.** (Operator) the chat agent or the computer can be replaced without rewriting the app.
- **Where the contract lives, seen.**
  - **Chat agent slot.** `apps/server/src/agent.ts:37-57`: the runtime's `agents` factory returns one agent named `default`, which is either the built-in `ConversationAgent` or an `@ag-ui/client` `HttpAgent` pointed at `AGENT_URL` with an optional bearer token when `AGENT_BACKEND=agui` (`config.ts:109-113`, `150-151`). The contract is AG-UI: `run(RunAgentInput) → Observable<BaseEvent>` (`conversation.ts:29-43`).
  - **Model adapter.** `engine/tanstack-agent.ts:25-65` maps `provider/model` strings to OpenAI, Anthropic or Gemini adapters; `114-168` wraps a CopilotKit `BuiltInAgent`.
  - **Task execution.** `engine/worker.ts:12-22` (`TaskContext`, `TaskHandler`) is harness-neutral: any handler receiving `{signal, guard, checkpoint, event}` and returning a task patch can run. `executeModelTask` is the only model-backed handler and always uses the built-in agent (`model.ts:335`).
  - **Computer.** `computer-backend.ts:12-25` (`ComputerBackend`/`ComputerSession`), with two implementations; `computer-e2b-desktop.ts:58-80` (`DesktopBox`/`DesktopDriver`).
  - **Choice ranking.** `jev/adapter.ts:25-27`.
  - **OpenBot.** `packages/backends/src/openbot.ts:11-14` (`OpenBotTransport`), `104-316` (`OpenBotAdapter`: probe, channel creation, computer status/snapshot/navigate, human-control handover; mutation failures flagged `outcomeUnknown`).
- **Seen / Inferred / Unknown.**
  - Seen: with `AGENT_BACKEND=agui` only the **interactive chat** is replaced. The external agent receives none of the server tools (`delegate_task`, mail, calendar, browser, computer are defined inside `ConversationAgent`, `conversation.ts:149-380`), and background tasks still run the built-in model loop. The repository's own doc says "remote AG-UI backends must supply their own equivalent tools" (`docs/RICH-THREADS.md:38`).
  - Seen: `OpenBotAdapter` is not imported by any server or client file; the workspace hard-codes `openbot` as `unconfigured` and `openbotConfigured: false` (`apps/server/src/workspace.ts:356-366`). It is exercised only by `tests/openbot.test.ts` (13 contract tests against a fake transport).
  - Seen: frontend-specific parts are the CopilotKit React Native hooks (`useAgent`, `useRenderTool`, `useThreads`, `connectAgent`, `stopAgent`) and Expo components; backend-specific parts are the task engine, services and stores.
  - Inferred: genuinely reusable across harnesses are (a) the AG-UI event contract at the chat boundary, (b) `TaskContext` as a harness-neutral execution envelope, (c) `ComputerBackend`. There is no harness-neutral **tool** contract: tools are CopilotKit `defineTool` objects built in closures over services, so a second harness would have to re-register them.
  - Unknown: whether an external AG-UI agent works end to end with Intelligence threads in this app; no test covers `AGENT_BACKEND=agui`.
- **Pillars.** 3, 4.
- **AVEN.** **Adapt** selected interfaces: the `TaskContext` shape (cancellation signal, guard, checkpoint, event) and the backend/session split for computers. Do not adopt CopilotKit runtime or the OpenBot adapter.

### C18 — Agent identity and explicit memory

- **User outcome.** The agent has an editable name, tone and avatar colour, and a list of remembered facts the user can edit or forget.
- **Files / symbols.** `agent.ts:95-100` (`AgentMemory`), `118-123` (`AgentIdentity`); `engine/routes.ts:99-146` (memory create/update/forget, identity update); `conversation.ts:365-379` (`remember_fact`, source "User confirmed in chat"); `model.ts:326-340` (identity and **all** memories injected into the task prompt as data); `service.ts:129-135` (default identity); UI `agent-ui.tsx:1721-1939` (Apps screen, memory rows).
- **Persistence.** `memories`, `agent-settings/identity` records.
- **Seen / Inferred / Unknown.** Seen: memory is a flat list of text + source + date; no retrieval, ranking, scoping, expiry, provenance beyond a free-text source, or conflict handling. Seen: the interactive chat prompt is a fixed string that begins "You are OpenMuse" and does not include the stored identity or memories (`conversation.ts:388-403`); only delegated task runs receive them. Seen: `remember_fact` writes without a confirmation step beyond the tool description. Seen: "forget" deletes the row (`db.ts:158-164`) — the only user-facing deletion of retained content in the API. Inferred: identity is cosmetic for chat; "shared memory across side chats" (`threads.tsx:280-282`) holds for delegated tasks, not for chat replies. Unknown: whether hosted threads retain remembered text after a memory is forgotten.
- **Pillars.** 1.
- **AVEN.** **Redesign** — far below AVEN's governed memory requirement; the edit/forget affordances are the only reusable part.

### C19 — Single-owner access and signed URLs

Unchanged from the frozen dossier. Seen detail: every session maps to the literal owner `local-user` with a 24-hour bearer token (`apps/server/src/auth.ts:15-30`); the client keeps the token only in React state (`apps/mobile/App.tsx:70`), so a reload signs in again (silently in sample mode, by re-entering the key in live mode). Pillar 5. **AVEN: reject** (AVEN has native accounts).

### C20 — Web search through a hosted MCP endpoint

- **Files / symbols.** `apps/server/src/search.ts:33-169`: fixed endpoint `https://search.parallel.ai/mcp` (`:65`), 45 s deadline, 1 MiB response cap, at most 10 results and 30 000 excerpt characters, anonymous stable session id per conversation; enabled unless `WEB_SEARCH_ENABLED=false` (`config.ts:159`). Used by chat (`conversation.ts:266-289`) and tasks (`model.ts:174-196`, which also appends evidence).
- **Seen / Inferred / Unknown.** Seen: queries and objectives leave the deployment by default. Unknown: service terms and retention.
- **Pillars.** 3. **AVEN: reject** the dependency; **adapt** the bounding and truncation reporting.

### C21 — Telemetry

Seen: `COPILOTKIT_TELEMETRY_SAMPLE_RATE` is defaulted to `"1"` before runtime import unless already set (`config.ts:26-28`); the runtime is tagged and identifies the local owner (`agent.ts:61-66`); opt-outs are documented in `docs/TELEMETRY.md:39`. Unknown: transmitted fields. Pillar 5. **AVEN: reject.**

---

## 3. What the earlier dossiers got right, what changed, what is new

### Still right (re-verified against the clone)

- Store model, CAS semantics, absence of application transactions; task claim/guard/checkpoint/heartbeat; reviewed-action claim and uncertainty handling; API-boot recovery of `executing` actions; Docker hardening versus network-enabled E2B; computer lease limits; browser egress policy; single `local-user` owner; 3-second visibility-gated polling; notifications as projections.
- Nov 12 conclusion that the client has a shared **header mascot**, not a floating voice coworker.

### What changed upstream

- **Nothing on `main`.** HEAD equals the pin. The Nov 12 statement "no source delta" still holds on 2026-11-13.
- New since the frozen documents were written: two unmerged README branches (2 and 5 November) that describe this repository as community maintained with OpenBot as the maintained product (section 1). Unmerged; direction only.

### Corrections and refinements to the frozen text

| # | Frozen statement | What source shows | Kind |
| --- | --- | --- | --- |
| R1 | Nov 12 calls hosted Intelligence Rich Threads "optional" | The Intelligence key is required to read config and to construct the app (`config.ts:152`, `80-88`; `app.ts:35`), and `richThreads` is hard-coded `true` (`workspace.ts:367`). Older repository docs (`CHANGELOG.md:8`) say "optional"; the code does not. | Correction |
| R2 | Nov 7: "Local conversation persistence also exists as a separate records row" | The routes exist (`app.ts:240-249`) but the shipped client reaches them only when `richThreads` is false, which this server never reports. Inferred: dead path; chat history is hosted only. | Refinement |
| R3 | Nov 12: header status derives from "running plan step" | The branch exists (`App.tsx:270`) but no server code ever sets a step to `running`; while a task runs, the header shows the task title. | Refinement |
| R4 | Nov 12: voice "Unknown/not established … in searched client/server source" | A case-insensitive search of every tracked text file for speech, microphone, `getUserMedia`, audio, TTS/STT, voice, realtime, `expo-av`/`expo-speech`/`expo-audio`, push tokens, APNs/FCM returned no source hit. Voice and device push are not present in tracked source at `a4944f4`; they are roadmap items (`ROADMAP.md:27`). | Strengthened |
| R5 | Nov 7 describes the browser as a capability for tasks | The agent only navigates and reads; all click/type/scroll input comes from the user console (`app.ts:337-340` is the sole caller of `BrowserService.input`). | Refinement |
| R6 | Nov 7 lists "plan" among task state without qualification | For model tasks the plan is replace-only and display-only (C03). | Refinement |

No frozen finding was found to be wrong about a mechanism; R1 is the only statement that reads as incorrect, and it concerns a label ("optional"), not behaviour.

### New in this map (thin or absent before)

- Plan mechanics and the missing per-step progress (C03); absence of sub-agents, specialist selection and task dependencies (C05).
- How a user can and cannot steer running work (C06).
- Goal/milestone completion being manual by design (C09).
- Terminal shape: per-command exec, no interactive session or streamed output; one shared computer and lease for chat and all tasks (C15).
- E2B lifecycle: idle pause discards processes; stream keep-alive bounds (C16).
- Harness seam inventory, and that `AGENT_BACKEND=agui` replaces chat only and hands the external agent no tools (C17).
- Chat identity/memory gap: stored identity and memories reach task runs, not chat replies (C18).
- Unmerged Automatic Learning branch as the only place hosted "learning" appears (section 1).

---

## 4. Limits and unknowns

### Verified limits (seen)

| Question | Finding |
| --- | --- |
| Floating coworker? | No. `Mascot` is a static image over a coloured circle (`apps/mobile/src/ui.tsx:402-436`), rendered inside the fixed header and the sign-in/loading screens (`App.tsx:110`, `194`, `322`). No drag, gesture, overlay, minimise/expand or always-on-top code exists; the only `Modal` is the generic sheet (`ui.tsx:263`). The header is part of one screen layout, so it stays visible across sections but is not a floating element. |
| Voice? | None in tracked source at `a4944f4` (R4). No microphone, speech-to-text, text-to-speech, audio playback or realtime transport. |
| Push / proactive reach? | In-app inbox and an in-chat card only; polling stops when the app is hidden (`agent-workspace.tsx:45-51`). |
| Hosted memory / "Intelligence"? | Implemented: thread provisioning (`app.ts:227-231`), runtime thread storage and client thread list/rename/archive via the SDK. Implied but absent on `main`: any learning, memory or personalisation in the hosted service. Hosted learned-skill delivery exists only on an unmerged branch and, by its own doc, excludes background task runs. |
| Computer confinement | Docker: enforced by flags and re-verified on attach. E2B: open egress and publicly reachable ports; restraint is prompt text. File-bridge path checks do not confine shell commands (frozen dossier). |
| Cross-device continuity | Server-owned records are visible to any client holding the access key, because all sessions are the same owner. The main thread id is stored server side. Queued follow-ups, drafts and the bearer token live only in the open app (`chat.tsx:787-791`, `apps/mobile/src/computer-drafts.tsx:23`, `App.tsx:70`). Hosted cross-device replay is listed by the repository as not yet accepted (`ROADMAP.md:17`). |
| Retained-copy deletion | Only memories (`engine/routes.ts:121-125`), sessions and cached calendar events can be deleted through the API. No route deletes tasks, run events, artifacts, PDFs, notifications, browser profiles/downloads or command receipts. Threads can be archived, not deleted, from the client (`threads.tsx:246-259`). The roadmap lists "retention/export controls" as future (`ROADMAP.md:30`). |
| Durable progress vs host availability | Task **state** is durable; task **progress** requires the API (or standalone worker) process to be running. Default deployment runs the worker inside the API process with embedded PGlite (`index.ts:7-13`, `render.yaml:29`); the client shows "Worker is offline" when the heartbeat is older than 15 s (`service.ts:159-162`). An E2B desktop pauses after 15 idle minutes and loses running processes. The repository states "The server host must remain running" (`docs/VERIFICATION.md:30`). |
| Live chat vs durable task in the UI | Separation is by construction: a delegated task appears in chat as a card that is re-fetched by task id (`thread-artifacts.tsx:62-113`), the header status is computed from tasks, stop affects only the reply and queue (`chat.tsx:449-456`), the queue is labelled as app-local (`chat.tsx:789-791`), and the chat prompt forbids claiming completion before server status confirms it (`conversation.ts:389`). The last item is an instruction to the model, not enforcement. |

### Unknown (not established by this static read)

- Any runtime behaviour: nothing was executed. Test sources were read, not run; CI status was not queried.
- CopilotKit Intelligence: storage location, retention, deletion, access model, cross-device replay, and what telemetry transmits.
- Live-model task quality and whether `finish_task` self-reporting is reliable; the repository lists live model acceptance as outstanding.
- Whether `AGENT_BACKEND=agui` works end to end (no test found).
- E2B and Parallel service behaviour, terms and data handling.
- Native iOS/Android behaviour (export scripts only; no installed-app evidence).
- Transitive dependency licences and vulnerabilities; binary/media assets were not inspected.
- Whether the unmerged README branches will merge, and what the "OpenMuse skin in OpenBot" contains — that lives in a different repository and was out of scope.

### Reading coverage

Read in full for this map: `packages/domain/src/{agent,computer,jev}.ts`; `apps/server/src/engine/{service,worker,model,conversation,tanstack-agent,routes}.ts`; `apps/server/src/{agent,app,config,db,index,worker-entry,browser,browser-console,computer,computer-backend,computer-e2b-desktop,computer-tools,computer-routes,search}.ts`; `apps/worker/src/browser.ts`; `packages/backends/src/openbot.ts`; `apps/mobile/App.tsx`; `apps/mobile/src/{chat,threads,agent-workspace,background-updates,conversation-queue,conversation-run,thread-artifacts,workspace,api,computer-drafts,desktop-stream,desktop-tool-card}.tsx/.ts`; `ROADMAP.md`, `docs/{FEATURES,EXPERIENCE,RICH-THREADS,OPENBOT-INTEGRATION,VERIFICATION}.md`. Read in part: `apps/mobile/src/{agent-ui,ui,computer,browser-tool-card,details}.tsx`, `apps/server/src/{actions,auth,workspace}.ts`, `apps/server/src/jev/{adapter,tools}.ts`, `tests/engine.test.ts`. Test files were inventoried by test name only unless cited with a range. Not read: `apps/server/src/demo/*`, `apps/server/src/jev/service.ts` body (covered by the frozen dossier), `packages/integrations/*`, `apps/worker/src/{downloads,network,proxy,server}.ts`, most of `screens.tsx`, `details.tsx` and `computer-workspace.tsx`, and most test bodies.
