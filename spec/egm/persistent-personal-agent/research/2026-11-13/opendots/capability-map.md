# OpenDots capability map (2026-11-13)

Static, source-backed research on `CopilotKit/OpenDots` for the AVEN persistent-coworker work. It supplements the frozen [November 7 dossier](../../2026-11-07/opendots/dossier.md) and the [November 12 backend delta](../../2026-11-12/backend-reference-delta.md); it does not replace or edit them.

**Evidence labels.** **Seen** = read in source at the cited commit. **Inferred** = a consequence of seen source, not itself observed. **Unknown** = not established here (not "absent"). Static reading is not observed execution: nothing was run, installed, started or contacted. Repository content was treated as data.

**Citation convention.** `path:lines` resolves under <https://github.com/CopilotKit/OpenDots/tree/46eaf96c9e3802adc972ceafd8f20f99bda34e70>. Every citation in this file is at that commit unless a different commit is written next to it. Claim IDs (`E01`…) match [`evidence.json`](evidence.json).

---

## 1. Provenance and upstream delta

| Item | Value |
| --- | --- |
| Repository | `https://github.com/CopilotKit/OpenDots` (full-history clone, 74 commits on `main`, no tags) |
| Default branch | `main` |
| Current HEAD (observed 2026-11-13) | `46eaf96c9e3802adc972ceafd8f20f99bda34e70`, committed 2026-11-10T00:10:14-08:00 (08:10:14 UTC), "Lead with OpenDots as a skin in OpenBot, and show it (#186)"; root tree `b7eed81850f8ed0d7e963f8d9f5f9f389385f3e3` |
| Pin given in the brief | `46eaf96c9e3802adc972ceafd8f20f99bda34e70` (the November 12 continuation pin) |
| Pin of the frozen November 7 dossier | `3e10a7b5fb546aa760111fffba492c0fec1628a7` (per its `provenance.json`) |

**Delta, brief pin → HEAD: none.** `main` HEAD is the pin; `git log 46eaf96..HEAD` and `git diff --stat 46eaf96..HEAD` are empty (E01).

**Delta, November 7 dossier pin → HEAD (`3e10a7b..46eaf96`): 5 commits, 3 files, +194/−158. No application source, test, schema, compose or deployment file changed** (E02).

| Commit | Date | Subject | Class |
| --- | --- | --- | --- |
| `b0e092c` | 2026-11-03 | `@hono/node-server` → 2.1.6 (#128) | dependency lock only |
| `e22efd7` | 2026-11-03 | `vite` → 8.3.5 (#144) | dependency lock only |
| `97a76ab` | 2026-11-03 | `@vitejs/plugin-react` → 6.2.1 (#110) | dependency lock only |
| `d4214af` | 2026-11-03 | `typescript-eslint` → 8.72.1 (#143) | dependency lock only |
| `46eaf96` | 2026-11-10 | README leads with "OpenDots as a skin in OpenBot" + screenshot (#186) | docs / positioning |

Changed files: `README.md`, `docs/images/openbot-opendots-skin.png` (new), `package-lock.json`. The only behaviour-relevant change is that the HTTP server library lock moved (runtime compatibility not executed here). The README now states the repo "stays a community-maintained starter" and that the CopilotKit-maintained line is OpenBot (`README.md:20,43-53`) (E03). That is a maintenance signal for AVEN: **do not expect upstream fixes to the mechanisms mapped below.**

**Unmerged upstream branches (not part of `main`; recorded so nobody mistakes them for shipped behaviour).** Ten `renovate/*` branches are one commit ahead of `main` each and touch only `package-lock.json` (two of them, `copilotkit-core-1.x` and `copilotkit-react-core-1.x`, would move CopilotKit to 1.87.1 — a large lock change, +1369/−168). `jerel/readme-point-to-openbot` and `docs/point-to-openbot` are README-only. All other remote branches are 0–10 commits ahead and 32–74 behind `main`, last touched 2026-09-29 … 2026-10-06 (E04). No unmerged branch was read for behaviour.

---

## 2. Capability table

### 2.1 Index

Pillars: **1** persistent identity & memory · **2** outcome ownership · **3** specialist intelligence · **4** autonomous execution · **5** trust & human control.

| ID | Capability | User outcome | Pillars | AVEN recommendation |
| --- | --- | --- | --- | --- |
| C01 | Dot (agent) definition and selection | Named specialists with role text and per-agent grants | 1, 3 | **Adapt** — keep the "agent = durable config row + grants" shape; add lifecycle (retire/delete) and a versioned instruction record |
| C02 | Single-owner identity and API boundary | One person owns everything; token-gated API | 5 | **Adapt** — reuse the request-boundary checks; AVEN must keep its own native auth, not a shared bearer |
| C03 | Thread binding and runtime scope | A conversation belongs to exactly one Dot and the owner | 1, 5 | **Adapt** — reuse the "whole-path allowlist + ownership reconcile" idea at AVEN's own boundary |
| C04 | Per-turn agent assembly with live policy watcher | Permission changes stop a running turn within ~100 ms | 4, 5 | **Adapt** — snapshot-and-compare is cheap and useful; it is not a final-handoff authority check |
| C05 | Owner-authored preferences ("memories") | The owner tells every Dot standing facts | 1 | **Redesign** — whole-table prompt injection, owner-wide, no agent write path, no provenance |
| C06 | Automatic Learning / learned-skill delivery | A Dot improves from its own conversations via reviewed skills | 1, 3 | **Adapt (concept only)** — "freeze the learning scope on the thread; human publishes skills" is sound; the engine is a hosted black box |
| C07 | Durable task queue, lease and state machine | Schedule an instruction; pause, cancel, retry | 2, 4 | **Adapt** — reuse the lease-fenced `finish`/`fail` and "interrupted, not auto-retried"; redesign claim ownership for AVEN's mediated owner |
| C08 | Headless server turn in the original conversation | Scheduled and voice work lands in the same thread the user reads | 1, 2, 4 | **Adapt** — "work reports into the thread it was asked in" is the right outcome; the self-HTTP loop is not |
| C09 | Recurrence | "Do this every N minutes" | 4 | **Redesign** — interval-after-success only; any failure silently ends the series |
| C10 | Per-Dot computer gateway | Each agent has its own browser, files and shell | 4, 5 | **Adapt** — reuse the gateway pattern (derived credential, endpoint identity binding, recheck at the fetch boundary, metadata-only audit) |
| C11 | Computer lifecycle and human takeover | Owner starts/stops the machine and can take the browser | 5 | **Adapt** — owner-only lifecycle and takeover handback are right; no reset/delete/reclaim exists |
| C12 | MCP connections with stored-request approval | Write actions wait for an explicit "Approve & run" | 5 | **Adapt** — reuse "approve the server's stored request, not the model's description"; redesign claim fencing and final-send check |
| C13 | Composio connected apps | Agent acts in the owner's real accounts | 4 | **Reject as shipped** — no executable gate, also reachable from unattended runs |
| C14 | Spaces, pages, revisions, review receipts | Work products are editable documents with safe saves | 2, 5 | **Reuse (pattern)** — CAS revisions and receipt-that-outlives-the-artifact are directly applicable |
| C15 | Voice call with delegated compute | Talk to the same agent in the same conversation | 1, 3 | **Adapt** — reuse "speech model delegates to the permission-scoped text agent on the same thread"; redesign in-memory call state |
| C16 | Slack surface | Mention the agent in Slack and continue in the thread | 1 | **Adapt** — explicit tenant+user allowlist is right; continuity is per-Slack-thread only |
| C17 | Public-web research and source capture | Answers cite fetched sources | 3 | **Reuse (pattern)** — bounded, read-only, DNS-pinned reader is a good reference; AVEN already has research tools |
| C18 | Global pause and revocation | One switch stops agents; revoking a grant stops the turn | 5 | **Reuse (pattern)** — lease invalidation on pause is simple and effective for local state |
| C19 | Process shutdown and restart behaviour | Stopping the server leaves a reviewable state | 5 | **Redesign** — bounded exit, no stop confirmation, voice and DB handles not closed |
| C20 | Storage, schema and migrations | State survives restart | 1 | **Reject (structure)** — two handles on one file, additive ad-hoc migrations, history held by a hosted service |

### 2.2 Records

Each record lists: files/symbols · entities and transitions · entry points and path · persistence · interfaces/dependencies · failure/recovery · security/authority · Seen / Inferred / Unknown · pillars · recommendation.

---

#### C01 — Dot (agent) definition and selection

| Field | Detail |
| --- | --- |
| User outcome | Create named specialists ("Dots"), each with role instructions, a default Space, Space grants and tool permissions; pick one to talk to. |
| Files / symbols | `src/server/workspace.ts:22-44` (schema + added columns), `:104-183` (`dots`, `dot`, `createDot`), `:196-254` (`updateDot`); `src/server/workspace-routes.ts:11-27,74-143` (`dotSchema`, `POST /dots`, `PUT /dots/:id`); `src/server/platform.ts:89-104` (runtime `agents` map); `src/shared/types.ts:79-95` (`Dot`). |
| Entities / transitions | `dots(id, spaceId, name, instructions, researchAllowed, memoryAllowed, appsAllowed, composioToolkits, composioSessionId, composioPolicyHash, learningContainerId, skillDeliveryEnabled, createdAt)`; `dot_spaces(dotId, spaceId)`. Transitions: created → updated. **There is no delete, archive or disable transition for a Dot or a Space.** |
| Entry points / path | Owner UI → `POST /api/dots` → `WorkspaceStore.createDot` (one local transaction for the row plus grants). On every runtime request the SDK calls `agents()` which builds a fresh `DotAgent` per Dot row, keyed by Dot ID (`platform.ts:89-104`). A first-run seed creates Space "Everyday" and Dot "Dot" (`workspace.ts:70-82`). |
| Persistence | SQLite only. Instructions are a single mutable text field (3–2000 chars) with no history. |
| Interfaces / deps | CopilotKit runtime `agents` callback; AG-UI `AbstractAgent`. |
| Failure / recovery | Config survives restart (`tests/workspace.test.ts:7`). A revoked Space grant is not restored by the one-time `dot_spaces` migration (`workspace.ts:45-57`, `tests/workspace.test.ts:27`). |
| Security / authority | Only the owner API mutates Dots. Agent identity = Dot UUID; **agent identity is not a principal** — every agent acts as the single owner (C02). |
| Seen | E05, E06, E07 |
| Inferred | Agent lifetime is unbounded: a Dot row, its computer volumes, its MCP tokens and its Composio session persist until someone edits the database by hand. |
| Unknown | Whether Intelligence keeps its own agent record per `agentId`. |
| Pillars | 1, 3 |
| Recommendation | **Adapt.** Keep "agent = durable row + explicit grants, default-off"; add versioned instructions and an explicit retire path that also releases the agent's computer, tokens and schedules. |

#### C02 — Single-owner identity and API boundary

| Field | Detail |
| --- | --- |
| User outcome | The installation belongs to one person; remote access needs a token. |
| Files / symbols | `src/server/index.ts:18-33` (loopback default, `OWNER_TOKEN` ≥ 24 chars required for external bind, `OWNER_ID` default `opendots-owner`); `src/server/app.ts:31-92` (1 MB body cap, host allowlist when tokenless, origin and `sec-fetch-site` checks, timing-safe bearer compare, JSON-only mutations); `src/server/platform.ts:85-88` (`identifyUser` always returns the owner); `src/client/api.ts:1-6` (token in `sessionStorage`). |
| Entities / transitions | No user table. `ownerId` is a constructor constant of `WorkspaceStore` (`workspace.ts:15-18`) and is the `userId` for Intelligence threads and the Composio user (`composio.ts:34-42`). |
| Entry points / path | Every `/api/*` request passes the middleware; the CopilotKit runtime is mounted under the same middleware (`workspace-routes.ts:226`). |
| Persistence | None for identity; it is environment configuration. |
| Failure / recovery | Changing `OWNER_ID` orphans existing conversations and connected accounts (`.env.example:5`, `docs/SETUP.md:119`). |
| Security / authority | `SECURITY.md:3` states the prototype is single-owner and "not a security-audited autonomous agent"; multi-user use needs additional enforcement. The scheduler authenticates to its own runtime with the same owner bearer (`platform.ts:220-224`). |
| Seen | E08, E09 |
| Inferred | There is no separation between "the human" and "an agent acting for the human" at the API: a headless run is indistinguishable from the owner at the transport layer. |
| Unknown | Deployed behaviour behind a reverse proxy. |
| Pillars | 5 |
| Recommendation | **Adapt.** The boundary checks (DNS-rebinding host check, cross-site rejection, timing-safe compare) are worth mirroring; the identity model is not. |

#### C03 — Thread binding and runtime scope

| Field | Detail |
| --- | --- |
| User outcome | A conversation is permanently tied to one Dot and the owner; another Dot cannot be run on it. |
| Files / symbols | `src/server/workspace.ts:24,262-299` (`thread_bindings`, `bindThread`, `requireThread`); `src/server/platform.ts:150-167` (`createConversation`: remote `createThread` then local `bindThread`); `src/server/runtime-scope.ts:1-81` (`validateRuntimeScope`); `src/server/platform.ts:185-211` (`handle`). |
| Entities / transitions | `thread_bindings(id, dotId, ownerId, title, createdAt, learningContainerId)`. Created once; never rebound (`tests/workspace.test.ts:18`), never deleted locally. |
| Entry points / path | Web: `POST /api/conversations` → Intelligence `createThread({threadId, userId, agentId})` → local bind. Slack: first turn on an unknown thread auto-binds it to the configured Slack Dot with title "Slack conversation" (`dot-agent.ts:105-115`, `learning.ts:18-29`). Page chat: reserved thread per (page, Dot) (C14). Every runtime call is checked: whole-path match, method allowlist, agent/thread from path, body and query must agree, and `requireThread(thread, agent)` must pass. |
| Persistence | Binding is local SQLite; **messages, tool calls and run events live only in CopilotKit Intelligence** (`README.md:212`, `platform.ts:168-184`). |
| Failure / recovery | Remote create then local bind are two steps with no compensation: a crash between them leaves a remote thread with no local binding. The runtime scope allows `PATCH`/`DELETE threads/:id` and `POST threads/:id/archive` through to the SDK (`runtime-scope.ts:38-58`) but nothing removes the local row. |
| Security / authority | Scope validation runs before the SDK handler and denies inspector/debug/reserved suffixes (`runtime-scope.ts:44-57`; `tests/runtime-scope.test.ts:8,51`). |
| Seen | E10, E11, E12 |
| Inferred | A thread deleted or archived remotely leaves a stale local binding; a scheduled task bound to it would then fail on each attempt. |
| Unknown | Intelligence retention, deletion semantics, replay guarantees and how Slack thread IDs map to Intelligence thread IDs. |
| Pillars | 1, 5 |
| Recommendation | **Adapt.** Reuse the "validate the exact route and reconcile every place an ID can appear" approach; keep conversation history in AVEN's own store rather than behind a hosted dependency. |

#### C04 — Per-turn agent assembly with live policy watcher

| Field | Detail |
| --- | --- |
| User outcome | Each turn gets exactly the tools the owner currently allows; changing a permission or pausing stops the turn. |
| Files / symbols | `src/server/dot-agent.ts:37-63` (`DotAgent`, `clone`, `abortRun`), `:64-101` (observable, turn time limit), `:102-168` (bind/verify, settings snapshot, `check`, 100 ms watcher), `:169-363` (tool selection), `:364` (system prompt), `:365-457` (`BuiltInAgent` type `tanstack`, `chat`, `maxIterations`, event relay), `:462-468` (teardown); `src/server/tanstack-tools.ts:8-17`; `src/server/platform-config.ts:10,28-39` (`DEFAULT_AGENT_RUN_TIMEOUT_MS = 90_000`). |
| Entities / transitions | Nothing persisted by the agent itself. Turn states are AG-UI events (`RUN_FINISHED` / `RUN_ERROR`) relayed to the subscriber. |
| Entry points / path | Web chat, Slack, scheduled runs and voice compute all reach `DotAgent.run` through the same CopilotKit runtime. Path: verify Dot and thread binding → snapshot global settings, Dot flags, Space IDs and MCP connection fingerprint → build tools → OpenAI-compatible chat-completions adapter (`maxRetries: 1`) → TanStack `chat` with `max_completion_tokens: 2200` and `maxIterations(5)` (10 when Composio or learned skills are present) → stream AG-UI events. |
| Persistence | None local; the runtime persists events to Intelligence. |
| Interfaces / deps | `@copilotkit/runtime/v2` `BuiltInAgent`, `@tanstack/ai`, `@tanstack/ai-openai/compatible`, `@ag-ui/core`. |
| Failure / recovery | A turn that exceeds the limit emits `RUN_ERROR` and completes (`dot-agent.ts:77-85`; `tests/tanstack-agent.test.ts:330`). Slack turns replace any error payload with a fixed generic message (`dot-agent.ts:32-36,439-441`). Unsubscribe aborts the controller and the inner agent. |
| Security / authority | Client-supplied `system`/`developer` messages are dropped; `forwardedProps` are cleared; only two named client tools are accepted, and none on Slack (`dot-agent.ts:303-312,379-384,418-426`). "Do not send messages or purchase anything without explicit user authorization" is prompt text only (`:364`). The watcher does **not** compare `name` or `instructions`, and computer permissions are enforced separately in C10. |
| Seen | E13, E14, E15, E16 |
| Inferred | "Long-running work" is not a supported shape: one unit of work is one model turn bounded by a wall-clock limit, a small iteration cap and a small completion cap. There is no plan, checkpoint or continuation object. |
| Unknown | SDK-internal retry, event persistence and reconnect guarantees. |
| Pillars | 4, 5 |
| Recommendation | **Adapt.** The settings-snapshot + poll + per-tool `check()` gives prompt local revocation; AVEN still needs an authority check at the actual external handoff. |

#### C05 — Owner-authored preferences ("memories")

| Field | Detail |
| --- | --- |
| User outcome | The owner writes standing facts; permitted Dots see them in every turn. |
| Files / symbols | `src/server/store.ts:36,299-318` (`memories` table, `memories`, `saveMemory`, `deleteMemory`); `src/server/app.ts:211-241` (CRUD routes, 1–2000 chars); `src/server/dot-agent.ts:328-331,364` (injection as `Preferences: [...]`); `src/server/runner.ts:84-85`. |
| Entities / transitions | `memories(id, text, createdAt)`. Owner create / edit / delete only. |
| Entry points / path | UI → `/api/memories`. At turn start, if global `memoryAllowed` and the Dot's `memoryAllowed` are both true, **every** memory row's text is serialised into the system prompt, labelled untrusted. |
| Persistence | SQLite. |
| Failure / recovery | Turning memory permission off interrupts running tasks and aborts active turns (`store.ts:85-99`, `dot-agent.ts:144-146`). |
| Security / authority | Memories are owner-wide, not per-Dot and not per-Space. No tool lets an agent write, rank, retrieve or forget a memory (tool inventory: E17). Not forwarded to Parallel (`parallel.ts:182`). |
| Seen | E17, E18 |
| Inferred | Prompt size grows linearly with memory count; there is no retrieval, scoping, provenance or expiry. |
| Unknown | Whether Intelligence "User Memory" (mentioned as excluded from local evaluation, `docs/SETUP.md:60`) is used by the hosted path. |
| Pillars | 1 |
| Recommendation | **Redesign.** Useful only as the "owner-stated standing preferences" tier; AVEN's governed memory needs scope, provenance and a reviewed agent write path. |

#### C06 — Automatic Learning / learned-skill delivery

| Field | Detail |
| --- | --- |
| User outcome | A Dot's conversations feed a learning container; a human reviews and publishes skills; the Dot can then load them. |
| Files / symbols | `src/server/learning.ts:10-35` (`learningSelector`); `src/server/workspace.ts:269-293` (container ID frozen on the thread at bind time); `src/server/dot-agent.ts:365-374,391-393,399-405,410` (delivery config, catalog prompt, tools); `src/server/tanstack-tools.ts:19-49` (`copilotkit_load_skill`, `copilotkit_read_skill_file` only); `src/shared/learning.ts:3-22`; `docs/SETUP.md:194-240`. |
| Entities / transitions | `dots.learningContainerId`, `dots.skillDeliveryEnabled`, `thread_bindings.learningContainerId` (frozen; null = not enrolled). |
| Entry points / path | Intelligence calls `getLearningContainerId({surface, user, agentId, input})` before execution; the selector verifies owner, restricts channel threads to the configured Slack Dot, and returns the thread's frozen container. Delivery: SDK supplies a snapshot-bound catalog and two read-only tool executors. |
| Persistence | Routing config in SQLite; evidence, analysis and skills in Intelligence. |
| Failure / recovery | "A failed initial skill snapshot fails the turn rather than silently continuing" (`docs/SETUP.md:228-232`; `tests/learning-delivery.test.ts:130`). Changing a Dot's container does not re-enrol existing threads (`tests/learning.test.ts:33`). |
| Security / authority | Skills require human review and publication in Intelligence (`README.md:240`). Unsupported skill tool names throw (`tanstack-tools.ts:33-34`). |
| Seen | E19, E20 |
| Inferred | This is the only "agent gets better over time" mechanism, and its substance is outside the repository. |
| Unknown | The learning algorithm, snapshot verification, retention, and whether cloud schedules work — README marks them unverified (`README.md:240`). |
| Pillars | 1, 3 |
| Recommendation | **Adapt (concept only).** Freeze-the-scope-on-the-thread and human-published skills fit AVEN's governed memory; do not depend on the hosted engine. |

#### C07 — Durable task queue, lease and state machine

| Field | Detail |
| --- | --- |
| User outcome | From a conversation, schedule an instruction; see it queued, running, completed, failed, interrupted, paused or cancelled; pause, cancel or re-run it. |
| Files / symbols | `src/server/store.ts:33-39` (schema, indexes), `:113-123` (`createTask`), `:152-166` (`invalidate`), `:167-188` (`action`), `:210-246` (`claim`), `:247-250` (`owns`), `:251-276` (`finish`), `:277-298` (`interrupt`, `fail`); `src/server/runner.ts:6-114`; `src/server/app.ts:110-185` (routes); `src/shared/types.ts:1-8,16-27` (`Status`, `Task`); `src/server/workspace.ts:25,300-311` (`task_threads`). |
| Entities / transitions | `tasks(id, prompt, status, intervalSeconds, nextRunAt, createdAt, updatedAt, error, lease, leaseUntil)`; `runs(id = lease UUID, taskId, status, startedAt, finishedAt, result, error)`; `events(id, taskId, runId, text, createdAt)`; `task_threads(taskId, threadId)`. **State machine:** `queued → running` (claim); `running → completed` (finish, lease must match); `running → failed` (error or run timeout); `running → interrupted` (lease expiry seen by a later claim, settings change, graceful stop); `any → paused / cancelled` (owner); `any-but-running → queued` (owner "run"); `completed → running` when `nextRunAt ≤ now`. |
| Entry points / path | **Admission:** `POST /api/tasks {prompt 3–4000, intervalSeconds 60…31,536,000 or null, threadId}` → global research permission check → setup complete → thread owned → `createTask` → `bindTask` (`app.ts:110-156`). The only caller is the owner UI's schedule dialog (`src/client/WorkspaceDialog.tsx:185-190`, `src/client/Chat.tsx:308-314`). **Execution:** `Runner.start` ticks every 1 s; a tick does nothing while a run is active in this process; otherwise `Store.claim` (one `BEGIN IMMEDIATE` transaction) selects the oldest queued-or-due task, writes a random UUID lease and `leaseUntil = now + max(180 s, 2 × run timeout)`, inserts a `running` run row and an event. The runner then polls `owns()` every 100 ms and arms a run timeout. |
| Persistence | Durable: task row, run rows (result JSON = final assistant text), event strings. In memory only: the `active` map, the abort controller, the timers. |
| Interfaces / deps | `node:sqlite` `DatabaseSync`; the executor callback (C08). |
| Failure / recovery | `finish`/`fail`/`interrupt` are no-ops unless status is `running` **and** the lease UUID matches, so a late result cannot overwrite pause, cancel, re-run or a newer attempt (`tests/store.test.ts:42,81-113`). Store exceptions inside a tick are swallowed and retried next tick (`runner.ts:45-55`; `tests/runner.test.ts:138,157`). A failed ownership check aborts the run (`runner.ts:66-73`). |
| Security / authority | **`claim` returns nothing when the workspace is paused or global research is off — this gates every scheduled task, not only research ones** (`store.ts:215-216`; also `app.ts:127,167`). No per-task budget, priority, deadline, owner or Dot column; the Dot is reached only through `task_threads → thread_bindings`. |
| Seen | E21, E22, E23, E24, E25, E26 |
| Inferred | (a) **No lease renewal exists**: `leaseUntil` is written once at claim and never extended (all writes: `store.ts:162,235,262,293`). (b) `owns()` ignores `leaseUntil`, and expired leases are only reaped inside `claim`, which is skipped while paused and while this process has an active run — so "expired" is noticed lazily. (c) A hard crash leaves the row `running` until `leaseUntil` passes and some process calls `claim`; then it becomes `interrupted`. (d) Single active run per process; a second process on the same file can run a different task concurrently. (e) Task creation and thread binding are separate statements on separate handles; a failure between them leaves a queued task that later fails with "legacy task has no Intelligence conversation" (`index.ts:79-83`). |
| Unknown | Behaviour under real multi-process contention, SQLite durability settings in effect (`synchronous` is not set), and anything about a distributed deployment. |
| Pillars | 2, 4 |
| Recommendation | **Adapt.** Reuse the lease-as-run-identity fence and the explicit `interrupted` state. AVEN must replace direct in-process store access with owner-mediated commands and add attempt/checkpoint identity, heartbeat and stop evidence. |

#### C08 — Headless server turn in the original conversation

| Field | Detail |
| --- | --- |
| User outcome | A scheduled run and a voice-delegated request both execute as a normal turn in the conversation they belong to, so the result appears in the thread the user already reads. |
| Files / symbols | `src/server/index.ts:75-91` (runner executor), `src/server/platform.ts:212-231` (`turn`), `src/server/headless.ts:8-84` (`currentTurnText`, `runThreadTurn`), `src/shared/scheduled-message.ts:3-18`, `src/shared/voice-receipt.ts:1-3`, `src/client/ChatTranscript.tsx:10-20,57-63` (rendering markers). |
| Entities / transitions | A synthetic user message with ID prefix `opendots:scheduled_task:` or `opendots:voice_receipt:` plus a random UUID, and optional metadata `opendotsSource`. |
| Entry points / path | Runner → `workspace.taskThread(taskId)` → `platform.turn(threadId, prompt, signal, {opendotsSource:'scheduled_task'})` → **HTTP `GET` to the app's own `/api/copilotkit/info` on loopback with the owner bearer** → construct `IntelligenceAgent` against the advertised Intelligence WebSocket URL → `addMessage` → `runAgent` → runtime → `DotAgent.run` (C04) → last assistant message text is returned and stored as `runs.result` (`store.ts:255-259`). |
| Persistence | The prompt and reply are persisted by Intelligence in the thread; the reply text is duplicated into `runs.result`. One progress event string is written (`index.ts:84`). |
| Interfaces / deps | `@copilotkit/core` `IntelligenceAgent`; requires the HTTP listener, the Intelligence API and its WebSocket gateway to all be reachable. |
| Failure / recovery | Runtime discovery failure, missing Dot, `RUN_ERROR`, or an empty assistant message all reject (`headless.ts:35-39,56-58,13-14`; `tests/headless-runtime.test.ts:131,150,207`; `tests/headless.test.ts:3`). Abort calls `agent.abortRun()` and detaches (`headless.ts:60-61,79-83`). |
| Security / authority | A headless turn supplies no client tools, so approval-gated MCP tools return "unavailable" and the page-review card is not offered (`dot-agent.ts:301-312`; `connection-tools.ts:42-46`; `docs/CONNECTIONS.md:21`). **Everything that is not approval-gated remains available unattended: ungated MCP tools, all Composio tools, page create/edit, and computer browser/files/shell if the owner enabled them** (`dot-agent.ts:339-363`; `docs/COMPUTERS.md:5`). |
| Seen | E27, E28, E29, E30 |
| Inferred | Each retry of an interrupted task appends a fresh copy of the prompt (new random message ID) to the thread; there is no idempotency key tying a run to a message. The reply reaches the user only when they open the web app, which polls `/api/state` every 3 s (`src/client/App.tsx:155-159`); **no push, email or Slack notification path for task results was found in `src/`** (E31). |
| Unknown | Whether Intelligence deduplicates or orders concurrent turns on one thread; behaviour when a web turn and a scheduled turn overlap (the client surfaces an `AGENT_THREAD_LOCKED` error code, `src/client/Chat.tsx:112-117`, which suggests SDK-side locking). |
| Pillars | 1, 2, 4 |
| Recommendation | **Adapt.** Keep the outcome (work reports into its originating thread, visibly marked as scheduled). Do not copy the loopback-with-owner-token path; AVEN's `TurnApplicationService` can be invoked in-process with an explicit actor. |

#### C09 — Recurrence

| Field | Detail |
| --- | --- |
| User outcome | "Repeat every N minutes." |
| Files / symbols | `src/server/store.ts:189-209` (`schedule`), `:226-230` (due selection), `:260-268` (`nextRunAt` on finish); `src/server/app.ts:13,173-185`; `src/client/TaskActions.tsx:39-48`; `src/client/TaskPresentation.tsx:19-22` ("Scheduled" label). |
| Entities / transitions | `tasks.intervalSeconds`, `tasks.nextRunAt`. `nextRunAt = finish time + interval`, set **only** in `finish`. |
| Entry points / path | Owner sets an interval at creation or with `PUT /api/tasks/:id/schedule`. The claim query picks `status='queued' OR (status='completed' AND nextRunAt <= now)`. |
| Persistence | Two columns on the task row. |
| Failure / recovery | A missed window (server down for many intervals) produces exactly one catch-up run on restart, because the row is claimed once and rescheduled from its completion time (`tests/store.test.ts:52-65`). |
| Security / authority | Owner-only. The agent has no scheduling tool (E17). |
| Seen | E32, E33 |
| Inferred | **A recurring task stops recurring the first time a run ends `failed` or `interrupted`** — including the run time limit (`runner.ts:74-82,103-107` → `fail`), a provider error, an Intelligence outage, a pause, or a restart mid-run — because those states are never selected by the due query and carry no `nextRunAt`. It resumes only after the owner presses Retry. Intervals drift (measured from completion, not wall-clock). No calendar time, time zone, quiet hours, jitter, event trigger or condition exists. |
| Unknown | — |
| Pillars | 4 |
| Recommendation | **Redesign.** The README itself says "Schedules are recurring instructions, not a complete goal or event-trigger system" (`README.md:242`). AVEN needs occurrence identity, catch-up policy and a series that survives one failed occurrence. |

#### C10 — Per-Dot computer gateway

| Field | Detail |
| --- | --- |
| User outcome | Each Dot can browse, read/write workspace files and run shell commands inside its own container; the owner sees an activity log. |
| Files / symbols | `src/server/computer-service.ts:26-63` (`configured`, `token`, `requireDot`, `allowed`), `:64-135` (`json`), `:152-197` (`endpoint`, `existing`, `running`), `:230-246` (`audited`), `:324-396` (`action`); `src/server/computer-store.ts:7-51`; `src/server/computer-tools.ts:4-29`; `src/shared/computer-types.ts:33-106`; `compose.computers.yml:1-54`; `deployment/computers/harden-supervisor.mjs:4-19`. |
| Entities / transitions | `computer_permissions(dotId, value JSON {enabled, browser, files, shell})` — all default false; `computer_audit(id, dotId, action, actor, outcome, createdAt)` with outcomes `pending → succeeded | failed`. |
| Entry points / path | Agent tool `computer_<action>` (all actions except `human_*`) → `check()` → `ComputerService.action(dot, action, input, 'agent', signal)` → schema parse → audit row `pending` → permission check → 50 ms permission watcher → supervisor `GET /computers` → exact identity/endpoint validation → permission recheck → `fetch` with HMAC bearer and `x-openbot-bot-id` → permission recheck → audit `succeeded`/`failed`. |
| Persistence | Policy and audit in SQLite; files and browser profile in container volumes owned by the OpenBot supervisor. Audit keeps the latest 1000 completed rows per Dot plus pending; UI shows 50. |
| Interfaces / deps | OpenBot supervisor and computer image built from pinned `CopilotKit/OpenBot@b6932d31a8d6e7896c15139dfc27a6c6911deb27`; Docker socket mounted into the supervisor only. |
| Failure / recovery | 70 s deadline, 4 MB response cap, redirects rejected, secrets redacted from responses, `exec` result has `command` stripped. HTTP 409 becomes an instruction to re-snapshot and not bypass takeover. Revocation aborts the in-flight request (`tests/computer.test.ts:196`). |
| Security / authority | **Demonstrably enforced in this repo:** per-Dot credential `HMAC-SHA256(master, "opendots-computer:" + dotId)` on both sides; target must be the Dot's own container name on port 4100 or a supervisor-reported loopback port; relative-path and traversal validation; agent cannot call `human_*`. **Not enforced here:** egress policy ("does not configure a restrictive network-egress policy", `docs/COMPUTERS.md:55`); kernel isolation beyond default Docker; anything inside the container. Audit records action name, actor and outcome only — no arguments. |
| Seen | E34, E35, E36, E37, E38 |
| Inferred | `failed` in the audit means "the gateway did not get a success response", not "nothing happened"; `docs/COMPUTERS.md:53` says the same. |
| Unknown | The OpenBot implementation at `b6932d3` (container hardening, command execution, cancellation) — not read here. |
| Pillars | 4, 5 |
| Recommendation | **Adapt.** The gateway is the most reusable part of the repo for AVEN's isolated computer: derived per-agent credential, identity-bound endpoint, recheck immediately before the outbound call, pre-dispatch audit row. Add argument digests to the audit and a real egress boundary. |

#### C11 — Computer lifecycle and human takeover

| Field | Detail |
| --- | --- |
| User outcome | The owner starts and stops a Dot's computer, watches its screen, and can take over the browser and hand it back. |
| Files / symbols | `src/server/computer-service.ts:198-229` (`status`), `:247-268` (`permissions`, `start`, `stop`), `:269-323` (`control`); `src/server/computer-routes.ts:28-60`; `src/client/ComputerPanel.tsx:102-111` (4 s poll); `docs/COMPUTERS.md:45-55`. |
| Entities / transitions | Derived state `not_configured | stopped | running | unavailable`; control `holder: bot | human`, `requested`, `transitioning`, `resumeSnapshotRequired`. |
| Entry points / path | Owner routes only: `POST /dots/:id/computer/start` → supervisor `POST /computers/:id/ensure`; `…/stop`; `…/take` and `…/release` → child `/control`, `/control/request`, `/control/take|release`. `status` never provisions (`tests/computer.test.ts:118`). |
| Persistence | Container and two named volumes per Dot, owned by the supervisor; survive stop/start. |
| Failure / recovery | Release stays possible after browser permission is revoked (`computer-service.ts:273-275`; `tests/computer.test.ts:218`). Stopping the supervisor does not stop computers; a master-token or image change replaces the container on the next `ensure`, keeping volumes and ending in-flight activity (`docs/COMPUTERS.md:51,63`). |
| Security / authority | **The agent cannot start, stop, reset or reconfigure its computer**; if it is not running the tool returns "Start this Dot's computer first" (`computer-service.ts:192-197`). No reset or delete route exists in the app (`docs/COMPUTERS.md:51`). |
| Seen | E39, E40 |
| Inferred | Computer lifetime is independent of agent activity and of any task: it runs from an owner start until an owner stop. A scheduled run that needs the computer fails softly if it is stopped. Session "resume" is simply reusing the persistent profile and workspace; there is no per-task session. |
| Unknown | Enforcement of takeover serialisation (upstream). |
| Pillars | 5 |
| Recommendation | **Adapt.** Owner-only lifecycle and "fresh snapshot required after handback" are good defaults. AVEN needs idle reclaim, reset and deletion, which this app deliberately omits. |

#### C12 — MCP connections with stored-request approval

| Field | Detail |
| --- | --- |
| User outcome | Connect an MCP server to one Dot; read-only tools run; anything else shows an "Approve & run" card with the exact stored arguments. |
| Files / symbols | `src/server/connections.ts:14-32,146-303` (`connectionInput`, `ConnectionService`), `:82-95` (`exposedTools`); `src/server/connection-store.ts:14-32,100-108,111-234`; `src/server/connection-tools.ts:7-52`; `src/server/connection-routes.ts:70-177`; `src/shared/connection-types.ts:37-49`; `src/client/ConnectionActionCard.tsx:46-133`. |
| Entities / transitions | `mcp_connections(id, dotId, name, url, token, tools JSON, error, createdAt, updatedAt)`; `mcp_approvals(id, threadId, dotId, connectionId, tool, arguments, createdAt)`; `mcp_actions(threadId, toolCallId PK, connectionId, tool, status running|done, result, createdAt, claimedAt, approvalId)`; derived status `interrupted` when `running`, no result and claim older than 5 min. |
| Entry points / path | Model calls a gated tool → server stores the exact request and returns `approval_required` + `approvalId` → model calls client tool `request_connection_action` → card fetches the server's record → owner `POST /conversations/:id/connection-actions {toolCallId, approvalId}` → owned thread, 1 h TTL, tool still enabled for that Dot → claim (insert-or-ignore) → MCP `callTool` with the **stored** arguments → `finishAction` → card responds to the model. The call deliberately continues if the tab closes (`connection-routes.ts:173-174`). |
| Persistence | All three tables in SQLite; bearer tokens stored in plaintext in `mcp_connections.token` and never returned by views (`connection-store.ts:40-55`). |
| Failure / recovery | Retried POST returns the saved result for the same approval; a different approval for the same tool call is 409; one approval cannot run under a second tool call ID (`connection-routes.ts:119-145`; `tests/connections.test.ts:246,451,627`). A result-less claim older than 5 min can be reclaimed by the same approval and executed again (`connection-store.ts:203-222`). |
| Security / authority | Approval binds connection + real tool name + arguments, not the model-facing name (`tests/connections.test.ts:298`). `readOnlyHint` from the server decides the default gate and is "only a hint" (`docs/CONNECTIONS.md:19`). Private and loopback MCP endpoints are allowed. The pause switch is not consulted in the approval route. Declining responds to the model but does not revoke the stored approval (`ConnectionActionCard.tsx:106-112`). |
| Seen | E41, E42, E43, E44 |
| Inferred | As the frozen dossier found: the permission check precedes an awaited MCP connect with no recheck at `callTool`; age-based reclaim cannot prove the first attempt had no effect; `finishAction` is not fenced by claim generation. No unique index on `approvalId` — single-use relies on the route's pre-check in one process. |
| Unknown | MCP SDK transport behaviour on abort. |
| Pillars | 5 |
| Recommendation | **Adapt.** Reuse "the human approves the server's stored request"; redesign the claim with an attempt generation, a unique approval constraint, and "consumed without result = outcome unknown, do not re-send". |

#### C13 — Composio connected apps

| Field | Detail |
| --- | --- |
| User outcome | A Dot can read and change the owner's email, calendar and other connected accounts. |
| Files / symbols | `src/server/composio.ts:7-45` (`composioSession`); `src/server/composio-tools.ts:19-55`; `src/server/dot-agent.ts:338-354,364,399-405`; `src/server/workspace.ts:255-261`; `docs/SETUP.md:113-123`. |
| Entities / transitions | `dots.appsAllowed`, `dots.composioToolkits`, `dots.composioSessionId`, `dots.composioPolicyHash` (SHA-256 of `{toolkits, instant:false}`). |
| Entry points / path | When the API key is set and both the global and per-Dot switches are on: create or reuse a Composio session for **user = `ownerId`** with `manageConnections: true`, list its function tools, expose each to the model; `execute` calls `session.execute(name, input)` after `check()`. |
| Persistence | Session ID and policy hash on the Dot row; account connections in Composio. |
| Failure / recovery | Startup stall is bounded by the turn limit (`tests/agent-run-timeout.test.ts:53,103`). Errors are reduced to a safe class name. |
| Security / authority | **No approval, receipt, dedup or effect classification on this path**; "treat results as untrusted" and "do not send messages…" are prompt text. An empty toolkit list permits every toolkit in the Composio project (`README.md:113`). All Dots share the same owner identity at Composio; separation between Dots is only the toolkit list. Available to Slack and scheduled turns too. |
| Seen | E45, E46 |
| Inferred | An unattended scheduled run with apps enabled can send email or modify calendars with no human in the loop and no local record beyond the conversation transcript. |
| Unknown | Composio-side idempotency and audit. |
| Pillars | 4 |
| Recommendation | **Reject as shipped.** Any AVEN external-effect adapter must go through the exact-action dispatcher; this path shows what happens without one. |

#### C14 — Spaces, pages, revisions, review receipts, page conversations

| Field | Detail |
| --- | --- |
| User outcome | Agents write Markdown pages into Spaces they are granted; stale edits are refused; "review before saving" creates the page exactly once; each page can have its own chat per Dot. |
| Files / symbols | `src/server/pages.ts:8-22,45-71` (schemas, tables), `:108-136` (`create`), `:156-201` (`createReviewed`), `:202-238` (`update`), `:249-274` (`reserveThread`/`finishThread`/`releaseThread`), `:285-313` (`delete`); `src/server/page-tools.ts:5-93`; `src/server/page-routes.ts:8-141`; `src/server/page-service.ts:16-150`; `src/client/page-review-decision.ts:40-61`. |
| Entities / transitions | `pages(id, spaceId, parentId, title, content, revision, createdAt, updatedAt, sourceThreadId)`; `page_reviews(threadId, toolCallId PK, pageId, spaceId, draft)`; `page_threads(pageId, dotId PK, threadId UNIQUE, ready, leaseUntil)`. Revision increments on every update and on reparenting. |
| Entry points / path | Agent tools `list_authorized_spaces`, `list_space_pages`, `read_space_page`, `create_space_page`, `edit_space_page` — each resolves the target Space and rechecks the Dot's grant. Review: client tool `review_space_page` → card → `POST /conversations/:id/reviewed-page` → grant recheck → one transaction creates the page and the receipt. Page chat: reserve a candidate thread ID with a 60 s lease → Intelligence `getOrCreateThread` (30 s race) → recheck page and grant → bind → `ready`. |
| Persistence | SQLite, all on the Workspace handle, so page + receipt are one transaction. `sourceThreadId` records the originating conversation for reviewed and "save conversation as page" pages. |
| Failure / recovery | `expectedRevision` mismatch → 409 with draft kept (`pages.ts:211-216`). A retried approval returns the same page; a changed draft is 409; a deleted page's receipt is retained so a retry cannot resurrect it (`pages.ts:302`; `tests/pages.test.ts:148`; `tests/page-routes.test.ts:345`). Failed remote thread creation releases the lease and is retried with the same reserved ID (`tests/page-service.test.ts:82,123`). |
| Security / authority | Grant checked at tool time and at review time. **Agent-created pages via `create_space_page` carry no `sourceThreadId`, no author and no run link** (`page-tools.ts:40-41`) — only the reviewed and saved-conversation paths record provenance. No page history beyond the integer revision. |
| Seen | E47, E48, E49, E50 |
| Inferred | Artifact ownership is by Space, not by agent or task; a page cannot be traced back to the scheduled run that produced it. |
| Unknown | Editor/autosave client behaviour beyond the cited routes. |
| Pillars | 2, 5 |
| Recommendation | **Reuse (pattern).** CAS revision, same-transaction receipt, and receipt-outlives-artifact map directly onto AVEN artifact publication. Add author/attempt provenance on every write. |

#### C15 — Voice call with delegated compute

| Field | Detail |
| --- | --- |
| User outcome | Start a call from a conversation; the voice agent has that conversation's recent history and can hand real work to the same Dot in the same thread; the call leaves a receipt in the timeline. |
| Files / symbols | `src/server/voice.ts:2-25` (in-memory `jobs`), `:33-163` (`begin`), `:164-175` (`activate`), `:176-205` (`compute`), `:206-255` (`end`, `syncReceipt`, `resumePending`), `:256-301` (`hangup`, `expire`, `abortAll`); `src/server/platform.ts:168-184` (`history`); `src/server/workspace-routes.ts:167-225`; `src/server/workspace.ts:26,63-69,312-384` (`calls`); `src/client/useVoice.ts:56-139,215-300`. |
| Entities / transitions | `calls(id, threadId, startedAt, endedAt, status connecting|active|ended|failed, transcript, error, anchorMessageId)`. Once `endedAt` is set the row is immutable except for a late transcript into an empty one (`workspace.ts:344-374`). |
| Entry points / path | Browser creates a WebRTC offer → `POST /voice/calls {threadId, sdp}` → owned thread, voice configured, not paused, **no other call anywhere** (`voice.ts:42-43`) → durable `connecting` row → last 12 user/assistant messages (≤ 12,000 chars) from Intelligence → OpenAI Realtime `POST /v1/realtime/calls` with instructions containing Dot name, role and history, and one tool `ask_compute` → SDP answer returned; **media then flows browser ↔ provider directly**. On `ask_compute` the browser posts `…/compute {toolCallId, request, transcript}` → `platform.turn(threadId, …)` (C08) → result returned to the data channel. On end: abort, mark `ended`, provider hangup (5 s), then a headless "call receipt" turn in the thread. |
| Persistence | Durable: call row and transcript. In memory only: provider call ID, abort controller, `toolCallId → Promise` dedup map, attempt counter, deadline timer. |
| Failure / recovery | 20 s connect timeout; 30 s to activate; 15 min hard cap; six compute attempts per call; in-flight and successful compute calls dedup by tool call ID, failures can retry (`tests/voice.test.ts:62,252-310`). Hangup failure is recorded distinctly from local stop (`voice.ts:269-286`). While paused the receipt sync is deferred and resumed on the next settings change (`voice.ts:228-234,249-255`; `app.ts:207-208`). Client: 5 s disconnect grace, three failed control polls end the call, unmount sends a keep-alive `end` (`useVoice.ts:96-139,201-213`). |
| Security / authority | The voice model has exactly one tool; all effects go through the permission-scoped text agent. History and transcript are labelled untrusted in prompts. |
| Seen | E51, E52, E53, E54 |
| Inferred | **After a server restart the provider call ID is gone**: `end` on a surviving call finds no job, so no remote hangup is sent (`voice.ts:216-221,256-258`) and `compute` returns "Call session expired". Nothing at startup reconciles `connecting`/`active` rows or resumes deferred receipt syncs (`index.ts` wires neither; `resumePending` is called only from the settings route). Shutdown does not abort calls (C19). Text and voice share context through the thread, not through a shared live state: the voice session gets a snapshot at start and sees later work only through compute results. |
| Unknown | Provider-side session lifetime after an unclean server exit. README marks spoken compute delegation as not yet verified live (`README.md:238`; `docs/demos/README.md:50,56`). |
| Pillars | 1, 3 |
| Recommendation | **Adapt.** "Realtime speech front, one delegate tool, same thread, receipt in timeline" is the pattern AVEN's floating voice coworker wants. Persist the provider call handle and reconcile on boot. |

#### C16 — Slack surface

| Field | Detail |
| --- | --- |
| User outcome | Mention the bot in Slack; follow-ups in that thread go to the same Dot. |
| Files / symbols | `src/server/slack-channel.ts:31-44` (`slackIdentity`), `:49-141` (`slackHandlers`), `:142-161` (`createSlackChannel`, `store: {concurrency:'serial'}`); `src/server/platform.ts:59-80,105` (channel wiring, one Dot via `SLACK_DOT_ID`); `src/server/dot-agent.ts:105-115,301-309,439-441`; `docs/SETUP.md:129-169`. |
| Entities / transitions | A `thread_bindings` row titled "Slack conversation" per Slack thread, bound to the one configured Dot. |
| Entry points / path | Intelligence-managed Slack adapter → Channels SDK → `identifyUser` (provider `slack`, exact team, human actor, user in allowlist → the owner) → `onMention`: subscribe + run; `onMessage`: run only if subscribed; only `created` messages. `thread.runAgent()` executes `DotAgent` with `channel = true`. |
| Persistence | Subscription state and Slack↔thread mapping inside the Channels SDK / Intelligence. |
| Failure / recovery | Paused → a notice is posted and nothing runs. Run failure → a fixed apology is posted; raw provider errors never reach Slack or logs (`slack-channel.ts:12-28,82-107`; `tests/slack-channel.test.ts:108`). Channel start failure is surfaced in setup status (`platform.ts:129-145`). |
| Security / authority | Every allow-listed Slack user **is** the owner; replies are visible to the Slack thread's audience (`docs/SETUP.md:163`). Slack turns get no client tools, so no approval cards — but ungated MCP tools, Composio, pages and the computer remain available (as C08). |
| Seen | E55, E56, E57 |
| Inferred | Slack continuity is per Slack thread: a Slack thread does not join an existing web conversation, and nothing lets a web conversation or a scheduled result post to Slack. Because the binding lands in `thread_bindings`, a Slack conversation should appear in the web conversation list (`src/client/ThreadList.tsx:52`) and be continuable there — not verified by any test read here. |
| Unknown | SDK delivery, retry and dedup; README states live Slack is unverified (`README.md:238`). |
| Pillars | 1 |
| Recommendation | **Adapt.** Keep the explicit tenant + actor allowlist and sanitized error replies; AVEN needs an explicit surface→parent binding and an outbound delivery identity, neither of which exists here. |

#### C17 — Public-web research and source capture

| Field | Detail |
| --- | --- |
| User outcome | The Dot searches and reads public pages and shows its sources in a side pane. |
| Files / symbols | `src/server/dot-agent.ts:174-300` (`search_web`, `read_public_page`); `src/server/parallel.ts:144-238`; `src/browser/index.ts:27-129`, `src/browser/security.ts:3-60`, `src/browser/transport.ts:6-80`; `src/server/workspace.ts:27,385-399` (`captures`); `src/server/research.ts:54-202` (legacy direct research, used only when the runner has no executor). |
| Entities / transitions | `captures(threadId PK, value JSON)` — the latest capture per thread, overwritten each time. |
| Path | Tool → `check()` → Parallel MCP (`web_search` then `web_fetch`, ≤ 5 URLs, 60 s) or the separate Playwright reader (JS off, GET only, 50 requests, 40 s, one request at a time, DNS-pinned public addresses, redirects refused, 5 MB per resource) → `saveCapture`. |
| Failure / recovery | Provider errors and empty results are reported, not replaced (`parallel.ts:55-58,202-205,232-233`). |
| Security / authority | Only the objective, queries and URLs go to Parallel, with the thread ID as session ID (`parallel.ts:181-184`). |
| Seen | E58, E59 |
| Inferred | Only the most recent capture per conversation is kept; sources are not linked to a message, run or page. |
| Unknown | — |
| Pillars | 3 |
| Recommendation | **Reuse (pattern).** The read-only reader's network rules are a compact reference for any AVEN fetch tool. |

#### C18 — Global pause and revocation

| Field | Detail |
| --- | --- |
| User outcome | One switch stops all agents; turning a permission off stops work that depended on it. |
| Files / symbols | `src/server/store.ts:78-102` (`updateSettings` invalidates running leases on pause or on research/memory/apps revocation); `src/server/app.ts:186-210` (aborts runner and voice); `src/server/dot-agent.ts:137-168`; `src/server/computer-service.ts:50-63,348-354`; `src/server/slack-channel.ts:74-81`; `src/server/voice.ts:26-32,297-300`. |
| Entities / transitions | `settings` singleton JSON `{name, paused, researchAllowed, memoryAllowed, appsAllowed}`; running tasks → `interrupted` with "Review completed effects before retrying." |
| Path | `PATCH /api/settings` → one transaction updates settings and invalidates leases → `runner.abortAll()` → voice `abortAll()` or `resumePending()`. Independently, each live turn's 100 ms watcher and each computer action's 50 ms watcher observe the change. |
| Failure / recovery | After unpausing, interrupted tasks stay interrupted until the owner retries (`tests/store.test.ts:66-80`). |
| Security / authority | Owner actions on the computer are not blocked by pause (`computer-service.ts:61-62`). The MCP approval route does not consult pause. |
| Seen | E60, E61 |
| Inferred | Pause is prompt for local state and for requests still awaiting a response; it cannot recall an external effect already dispatched. |
| Pillars | 5 |
| Recommendation | **Reuse (pattern).** Invalidate-the-lease-in-the-same-transaction-as-the-setting is a clean way to make stale workers harmless to local state. |

#### C19 — Process shutdown and restart behaviour

| Field | Detail |
| --- | --- |
| User outcome | Stopping the server leaves tasks in a state the owner can review. |
| Files / symbols | `src/server/shutdown.ts:1-46`; `src/server/index.ts:115-139`; `src/server/runner.ts:26-37`; `compose.yml:42-43` (`init: true`, `restart: unless-stopped`). |
| Path | SIGTERM/SIGINT → `runner.stop()` (mark active task `interrupted`, abort) → in parallel stop Channels and close HTTP, raced against an 8 s deadline → `process.exit`. Startup: open stores, start listener, `runner.start()`, `platform.start()` (telemetry, channels ready within 15 s). |
| Failure / recovery | Repeated signals are handled once; a stuck stop is bounded and reported (`tests/shutdown.test.ts:4,33`). |
| Seen | E62, E63 |
| Inferred | **Restart safety is partial and stop is unconfirmed.** Shutdown does not wait for the aborted run to unwind, does not stop voice jobs or send provider hangups, and does not close either SQLite handle. Startup performs no recovery pass: stale `running` tasks wait for lease expiry, stale call rows and deferred receipt syncs are left as they are, and pending `computer_audit` / `mcp_actions` rows are not reconciled. Supervision exists only if Compose (or equivalent) restarts the container; `npm run dev`/`npm start` have none. SECURITY.md: "Recurring work requires an available server" (`SECURITY.md:16`). |
| Unknown | Any behaviour under SIGKILL, power loss, host sleep or disk-full; not exercised by any test read here. |
| Pillars | 5 |
| Recommendation | **Redesign.** Useful only as a minimal "mark interrupted, then exit" example; AVEN's confirmed-stop recovery needs evidence this code does not produce. |

#### C20 — Storage, schema and migrations

| Field | Detail |
| --- | --- |
| Files / symbols | `src/server/index.ts:28-33`; `src/server/store.ts:27-43,61-71`; `src/server/workspace.ts:19-69`; `src/server/computer-store.ts:8-11`; `src/server/connection-store.ts:17-32`; `src/server/pages.ts:50-71`. |
| Entities | Store handle: `setup_telemetry`, `settings`, `tasks`, `runs`, `events`, `memories`. Workspace handle: `spaces`, `dots`, `dot_spaces`, `thread_bindings`, `task_threads`, `calls`, `captures`, `computer_permissions`, `computer_audit`, `mcp_connections`, `mcp_approvals`, `mcp_actions`, `pages`, `page_reviews`, `page_threads`. |
| Mechanism | Two `DatabaseSync` handles on the same file, each `journal_mode=WAL; busy_timeout=5000`; `synchronous` not set. No migration framework and no schema version: tables are `CREATE TABLE IF NOT EXISTS`, new columns are added by probing `PRAGMA table_info` then `ALTER TABLE ADD COLUMN`, and `dot_spaces` is seeded once by checking `sqlite_master`. No foreign keys. |
| Failure / recovery | "Copying the SQLite file alone does not back up that history" — conversation history is in Intelligence (`docs/SETUP.md:86,98`). |
| Seen | E64, E65 |
| Inferred | Cross-handle operations (task + thread binding) are never one transaction; referential integrity is by convention; schema can only grow. |
| Pillars | 1 |
| Recommendation | **Reject (structure).** AVEN already has a single canonical owner; nothing here should change that. |

---

## 3. Against the earlier dossiers

### What the frozen dossier got right (re-verified at `46eaf96`)

- The process model: one Node process holding Store, WorkspaceStore, Platform, Runner and the HTTP server; optional separate research browser and Bun supervisor (dossier §3).
- Two SQLite handles on one path with independent transactions; history in Intelligence (§4).
- Chat trace, tool filtering, 2200-token and 5/10-iteration caps (§5).
- Owner boundary, runtime-scope allowlist, default-off computer policy, 100 ms policy watcher and the fields it omits (§6).
- Computer gateway order of checks, HMAC derivation, endpoint binding, audit shape and retention (§7–§9).
- Task claim/lease/finish semantics, `owns` ignoring `leaseUntil`, interrupted-not-requeued (§11–§12).
- MCP approval flow and its two weaknesses: no recheck after the awaited connect, and age-based reclaim with an unfenced finish (§7, §12, §15).
- Page CAS, review receipts, stable reserved thread IDs (§13).
- Voice timeouts, six-attempt cap, in-memory provider handle (§16). Slack allowlist and sanitized errors (§17).

Nothing in the frozen dossier or the November 12 delta was found to be factually wrong.

### What changed

- **Code: nothing.** Between the dossier pin `3e10a7b` and HEAD `46eaf96` only `README.md`, one screenshot and `package-lock.json` changed (section 1).
- **Positioning:** the README now calls this repo a community-maintained starter and sends teams to OpenBot (already recorded on November 12).
- **Pin bookkeeping:** the brief names `46eaf96` as "the previously researched pin"; the frozen November 7 dossier is actually pinned to `3e10a7b`, and `46eaf96` is the November 12 continuation pin. Both are covered above.

### What is new in this map (not stated, or only implied, earlier)

1. **A recurring task dies on its first non-success.** Failed, timed-out or interrupted runs carry no `nextRunAt` and are never selected again without an owner retry (C09, E33).
2. **Leases are never renewed**, and expiry is noticed only inside `claim`, which is skipped while paused and while the process is busy (C07, E24).
3. **Global `researchAllowed` gates every scheduled task**, whatever the task does (C07, E25).
4. **A run-limit timeout is recorded as `failed`, not `interrupted`**, so it lacks the "review completed effects" wording even though effects may have happened (C07, E26).
5. **Unattended and Slack turns keep every ungated effect tool** — Composio, ungated MCP, page writes, computer shell — while only the approval-gated MCP path and the page-review card are withheld (C08, C13, C16; E30, E46). The earlier text "gated tools unavailable to channel/headless" is correct but easy to over-read as "headless is safe".
6. **Agents cannot self-direct**: no tool creates a task, sets a schedule, writes a memory, starts a computer or messages the owner (E17, E40). All proactivity is owner-authored.
7. **No lifecycle end for anything but pages, memories and MCP connections**: Dots, Spaces, local thread bindings, tasks, call rows and computers cannot be deleted through the app (C01, C03, C11; E07, E12).
8. **Scheduled work reaches the agent by an HTTP call to the app's own runtime with the owner bearer**, and therefore needs the listener, Intelligence API and Intelligence WebSocket all up (C08, E28).
9. **No notification path for completed work**; the web client polls every 3 s (C08, E31).
10. **Retries duplicate the prompt in the thread**; scheduled messages have random IDs and no run linkage (C08, E29).
11. **Voice state is not reconciled at boot and not stopped at shutdown**; deferred receipt syncs resume only on a later settings change (C15, C19; E54, E63).
12. **Shared versus separate context between agents, stated exactly:** shared = owner memories, granted Spaces/pages, the owner's Composio accounts, global settings; separate = threads, computer and its volumes, MCP connections and tokens, learning container (C01, C05, C10, C12, C13).
13. **Artifact provenance gap:** pages created by the agent tool have no source thread, author or run (C14, E50).
14. **Slack threads are new conversations bound to one configured Dot**; they do not attach to existing web conversations and nothing posts outward to Slack (C16, E56).
15. **Schema has no version and no foreign keys**; migrations are column probes (C20, E65).
16. **Ten unmerged dependency branches**, two of which would move CopilotKit from 1.75 to 1.87.1 (section 1, E04).

---

## 4. Limits and unknowns

**What the code does not establish — do not cite OpenDots as evidence for any of these.**

| Topic | Status |
| --- | --- |
| "Always-on" | **Inferred false as a guarantee.** Work happens only while this Node process, its HTTP listener, the model provider and CopilotKit Intelligence are all reachable. No supervisor outside optional Compose `restart: unless-stopped`. `SECURITY.md:16` says so directly. |
| Safe restart / confirmed-stop recovery | **Not proven.** Graceful stop marks local rows and exits within 8 s without waiting for work to stop. Crash recovery is "lease ages out, row becomes interrupted, human decides". No test read here kills a process; tests reopen a second store handle or advance fake timers (`tests/store.test.ts:81-113`, `tests/agent-run-timeout.test.ts:181-277`). |
| Lease semantics | A single in-process claimer with a fixed, non-renewed lease. It fences **local result publication** against stale holders. It does not fence external effects, does not detect a live-but-slow holder (`owns` ignores time), and has no worker identity. |
| Worker ownership | There are no workers. The runner is a timer in the API process with direct store access. |
| External-effect handoff | Computer: permission rechecked immediately before `fetch` — the best placement in the repo, still not proof of no effect on abort. MCP: check precedes an awaited connect. Composio: check at entry only, no receipt. None records an argument digest locally. |
| Abandoned work | Never garbage-collected: interrupted and failed tasks, pending audit rows, result-less MCP claims and non-ended call rows stay until a human acts. |
| Credential boundaries | Model key, Intelligence key, Composio key, voice key, supervisor token and master computer token live in the app process environment. MCP bearer tokens are plaintext in SQLite. Per-Dot computer credentials are derived; nothing else is per-agent. |
| Stale actor | A stale `DotAgent` stops within ~100 ms of a settings change if the process is healthy; a stale process on the same database can still dispatch external calls until its own watcher fires. |
| Isolation | Enforced here: endpoint identity, derived credential, path validation. Not enforced here: network egress from the computer, kernel isolation, anything inside the OpenBot image. |
| Multi-surface continuity | One Dot identity across web, voice, Slack and schedules; one **thread** across web + voice + schedules created from it. Slack is a separate thread per Slack thread. No cross-surface delivery guarantees. |
| Proactivity | Fixed-interval re-run of an owner-written prompt. No triggers, conditions, calendars, quiet hours, attention budget or agent-initiated contact. |
| Tests | 70 test files exist and CI runs them (`.github/workflows/ci.yml:17-26`); **none were run here**. They use fixtures for every external service. README lists Slack and spoken compute delegation as not verified live. |

**Unknown (outside what was read):** CopilotKit Intelligence internals (thread persistence, locking, retention, learning); Channels SDK delivery and dedup; the OpenBot supervisor and computer image at `b6932d3`; Composio and OpenAI Realtime behaviour; installed dependency behaviour for the current lockfile; the unread remainder of the React client (editor, dialogs, styling); all live behaviour.

**Method.** Full-history `git clone` to `/home/user/refs/OpenDots`; inventory of all 208 tracked files; complete reads of every file under `src/server`, `src/shared`, `src/browser`, the compose/deployment files, `SECURITY.md`, `docs/COMPUTERS.md`, `docs/CONNECTIONS.md`, `README.md`; targeted reads of `src/client` (`api.ts`, `Chat.tsx`, `useVoice.ts`, `ChatTranscript.tsx`, `ConnectionActionCard.tsx`, `TaskActions.tsx`, `TaskPresentation.tsx`, parts of `App.tsx`), `docs/SETUP.md`, and selected test bodies; test declarations listed for the rest. No reverse-engineering engine or MCP tool was used (ordinary complete-source analysis). No file outside this directory was written in the AVEN repository; the frozen dossiers were not modified.
