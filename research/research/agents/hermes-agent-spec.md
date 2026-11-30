# Hermes Agent (Nous Research) | Product and implementation specification

**Reviewed 21 November 2026.** MIT-licensed, operator-hosted agent with an optional Nous-hosted subscription and tool services. The inspected default-branch commit is **aeb5a071069dbd85d85f2c8d44337f16df29d475**, dated 21 November at 07:30 UTC. Git remote HEAD and GitHub's date-bounded commits API agreed. The last published stable release returned by GitHub was **v0.23.3**, published 20 November. The following implementation findings describe the pinned tree. An installation on the stable tag may differ. [Revision](https://github.com/NousResearch/hermes-agent/commit/aeb5a071069dbd85d85f2c8d44337f16df29d475) · [Stable release](https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.3) · [License][license]

**Evidence.** **OFF** means project documentation. **CODE** links to inspected files at the revision above. **TEST executed** means a named test actually ran in this review. **TEST static** means its setup and assertions were inspected. **3P** is attributed field evidence, **INF** an interpretation and **GAP** an open question. Public docs and raw source were retrieved. The review ran the ten upstream cron-delivery unit tests on Windows/Python 3.12 with temporary SQLite and mock sends. No model session, platform bot, browser session, external credential, live send or hosted Portal account was exercised.

## 1. Product and relationship

Hermes puts a persistent assistant in an operator-controlled profile. A person can chat at a terminal, message a configured gateway, teach the agent a procedure and schedule it for later. Continuity has three concrete forms: a bounded profile loaded into the model’s context, historical conversations the agent can search, and named skills it can reuse. The operator chooses the inference provider, credential scope, terminal/browser environment and which endpoint receives a result. For a personal deployment the owner also bears the availability, storage and resource costs. [OFF · Architecture](https://hermes-agent.nousresearch.com/docs/developer-guide/architecture) · [OFF · First-run options][setup] · [CODE · Recall][recall]

## 2. Three user journeys

1. **First chat → reachable personal assistant.** Install Hermes and run `hermes setup`. Select Nous Portal, another provider/subscription or a custom endpoint. Verify a basic text turn, then use gateway setup to enable a channel such as Telegram or Slack. A new direct-message sender can receive a pairing code. The profile owner must authorize that sender before they gain access. Codes expire after an hour, pending requests are limited, and repeated failed attempts are rate-limited. A live gateway and platform credentials are dependencies. Verify pairing with the intended profile when the same host serves multiple agents. [OFF · Setup][setup] · [CODE · Pairing store][pair] · [CODE · Unauthorized inbound flow][gate]
2. **Teach a briefing → review what was learned.** Ask for a briefing with dated sources. Correct the format and ask Hermes to remember the preference or save a reusable skill. When write approval is enabled, inspect the staged change with `/memory pending` or the skills review commands, then approve or reject it. Reopening the profile in a new session exposes the accepted memory in the new prompt snapshot. To recover the original discussion, search past sessions. A request for yesterday’s exact source can return the stored exchange through a different path from preference recall. [OFF · Memory and review][memory] · [OFF · Skill management][skills] · [CODE · Memory store][store] · [CODE · Session search][recall]
3. **Run a daily check → return after failure.** Create a cron job with a self-contained prompt, a timezone, a reporting destination and optionally the approved skill. Test it with an immediate run. The job can suppress delivery when nothing changed. If a run produced a brief but the platform was unavailable, inspect run output and the delivery outcome separately. A claimed send with an uncertain result is withheld from automatic replay. Check the destination before manually retrying. Pause or resume the schedule without deleting history. The worker, gateway and destination have distinct availability requirements. [OFF · Cron lifecycle][cron] · [CODE · Execution][runner] · [CODE · Delivery queue][deliver] · [TEST executed · Delivery][qtest]

## 3. Agent intelligence, routing and delegation

The CLI, gateway and other entry points converge on the shared agent loop. It performs model calls, dispatches tools, handles retries and fallbacks, compresses context and runs post-turn hooks. The operator chooses the provider or model and may configure alternatives. Prompt caching and compression affect which part of the working transcript is carried forward. Delegated child runs track their own transcript/registry context, progress, timeout, routing and failure result before returning to the parent. Whether a particular model can use a tool well, or a given backend isolates a child’s files, depends on configuration. The design supports exporting trajectories for research. **GAP** covers success rates on a representative end-user workload for this commit. [CODE · Turn loop][loop] · [CODE · Child run lifecycle][child] · [OFF · Architecture](https://hermes-agent.nousresearch.com/docs/developer-guide/architecture)

## 4. Memory and personalization

| Layer | Implementation and user consequence |
|---|---|
| Always-loaded preferences and durable facts | Built-in defaults allocate 2,200 characters for MEMORY.md and 1,375 for USER.md. The system prompt gets a frozen snapshot at session initialization. The store can read current entries after a write. A new turn in an existing session and a fresh session therefore need distinct checks for visibility. Over-budget writes return consolidation context. The user or agent must choose what to retain. [CODE · Store and snapshots][store] · [TEST static · Bounds and ambiguous edits][memorytests] |
| Exact episodic evidence | SQLite FTS5 returns actual stored messages without an LLM summarizer. Search deduplicates session lineages, can browse recent sessions, hydrate context around a matching message, or read a session. Sources outside normal user history are filtered and profile scoping is tested. [CODE · Search modes and visibility][recall] · [TEST static · Search scope][searchtests] |
| Memory proposals | Requested or learned edits can be staged. A replacement/removal records its original target. If that entry changes while awaiting approval the old proposal cannot overwrite the new value. Scanning and snapshot sanitization address selected unsafe content patterns. The gate covers the memory tool. A foreground terminal or generic file tool with filesystem authority can write the files directly. [OFF · Write approval and scope][memory] · [CODE · Store guards][store] · [TEST static · Memory scans][memorytests] |
| Procedure and external memory | Skills live in named directories with instructions and optional resources. Users can inspect, invoke, update or reject proposed changes. A configured external memory provider can coexist with built-in memory. Its account, retention and retrieval properties belong to that provider. [OFF · Skills][skills] · [OFF · Memory providers](https://hermes-agent.nousresearch.com/docs/user-guide/features/memory-providers) |

## 5. Proactive intelligence

A scheduler can initiate new work and deliver a result to a named destination. A separate after-turn review can propose a memory or skill change. Gateway review notifications can be quiet, concise or detailed. Silencing the notice leaves the work enabled. The operator can separately enable write approval, constrain the review model’s tools and configure a lower-cost model for review. Cron’s silent-response convention can suppress an uneventful notification while still recording the run. These are distinct forms of proactivity with distinct controls. **GAP** covers autonomous opportunity discovery quality and relevance ranking across connected accounts without a configured workflow. [OFF · Review settings][memory] · [CODE · Background review][review] · [TEST static · Review scope][reviewtest] · [OFF · Delivery suppression][cron]

## 6. Scheduling, interruption and recovery

A profile’s job definitions are stored in cron/jobs.json. A scheduler tick admits due jobs, and each agent-backed occurrence starts a fresh agent session with its persistent profile and attached skills. A previous cron transcript is not automatically restored. The job needs a self-contained prompt because unattended execution cannot use interactive clarification. Script-backed jobs are also supported. Recursion protection disables scheduling from a normal agent-backed cron run. The owner can create, edit, pause, resume, immediately run or remove the job using the cron CLI. [CODE · Definitions][jobs] · [CODE · Tick][tick] · [CODE · Worker][runner] · [OFF · Cron operation][cron]

Occurrence identity canonicalizes aware timestamps. Restarts can recover an eligible unclaimed slot, while the missed-window policy can skip or collapse backlog according to configuration. For deliverable runs a worker can enqueue output keyed by execution ID in a profile-local SQLite database. The gateway claims a row, sends via a live adapter and records a separate outcome. An abandoned claim becomes **unknown** to avoid sending a possible duplicate. Terminal delivery rows redact stored payload data. A completed model run can thus yield a queued, confirmed, suppressed or failed delivery. A reported failure with an unknown destination outcome warrants human reconciliation. [CODE · Occurrence identity][occ] · [TEST static · Restart cases][catchtest] · [CODE · Queue][deliver] · [CODE · Outcome write-back][outcome] · [TEST executed · Delivery tests][qtest]

## 7. Computer and browser execution

The current implementation entry is **tools/browser_use_cli.py**, where browser_exec resolves a backend, prepares a session endpoint and executes the browser action. The similarly named tools/browser_tool.py is an old-updater compatibility stub. Local Chromium normally starts with a fresh profile. A configured cloud browser needs the selected provider and credentials. An opted-in authenticated profile uses a managed copy of the selected local browser profile. If a pinned profile cannot be copied the documented path can return a fresh, signed-out browser with a reason. The owner can also connect an existing browser via CDP. These routes grant substantially different access to cookies and logged-in sites. [CODE · Active browser entry][bexec] · [CODE · Compatibility stub][bstub] · [CODE · Profile handling][real] · [OFF · Backend guide][browser]

A local terminal executes with its configured host permissions. Container, SSH and hosted execution backends require their own runtimes and credentials. A per-profile home provides logical separation. Files accessible to the same operating-system account, a shared mounted directory or a selected browser can still cross that boundary. The profile-key browser regression fixture starts a fake Chromium process and checks isolation between configured homes through the real session/launcher layer. It supplies no external-site authentication, visual accuracy, or working cloud provider qualification. [OFF · Architecture](https://hermes-agent.nousresearch.com/docs/developer-guide/architecture) · [TEST static · Browser fixture][btest]

## 8. Gateway, integrations and channels

A configured gateway adapts incoming platform messages to a session and routes outputs back. The setup guide covers Telegram, Discord, Slack and other channels. The architecture also documents adapters including WhatsApp, Signal, Matrix, email and Teams, plus programmatic entry points such as ACP, API and Python. Each requires its adapter configuration and access scope. A process that stops at logout cannot sustain always-on messaging. A channel adapter provides transport while an authenticated email/calendar or business-data integration supplies actual read/write authority. **GAP** covers qualification of any specific external service on this snapshot. [OFF · Gateway architecture][gateway] · [CODE · Inbound route][inbound] · [CODE · Sender admission][gate]

A restarted gateway can recover accepted, unstarted native submissions after routing and authorization checks. A previously started submission with no confirmed result can become unknown and pause its session queue. The owner must resolve or reset that conversation before the queued work is safe to continue. A thread-scoped stop can also need to interrupt child delegations. The corresponding unit fixture uses a mock child and adapter. An actual messaging endpoint may impose further timing constraints. [OFF · Gateway recovery contract][gateway] · [TEST static · Stop and delegated work][stoptest]

## 9. Voice and multimodal

Project docs describe CLI microphone recording with Ctrl+B, speech detection, text generation and spoken output. Telegram and Discord can deliver audio alongside text, and a Discord voice channel can support listening and speaking. Input hardware, a configured inference provider, speech services and channel authorization are separate prerequisites. A Nous subscription can supply TTS through its Tool Gateway. This review inspected the voice entry point and did not run an audio capture, channel join or paid speech call. **GAP** covers voice quality, interruption latency and fidelity of transcripts on these routes. [OFF · Voice setup and channel matrix][voice] · [CODE · Voice entry][voicecode]

## 10. Artifacts and reusable skills

A skill is an inspectable procedure. Skill management validates names, paths and front matter, supports staged edits and enforces guards on writes. Users can build from prior work, select a skill in a later chat, or attach one to a recurring job. The Skills Hub adds an installation and scanning path. An optional advisory evaluator and a hard install check have different effects. Generic filesystem access remains a separate trust boundary. A cron output saved on the host can be available for inspection even when sending its summary failed. A file’s existence and its delivery receipt answer different user questions. [OFF · Skill workflow][skills] · [CODE · Skill mutation gate][skilltool] · [TEST static · Skill tests][skilltests] · [OFF · Cron run results][cron]

## 11. User control, approval and limits

- **Who may ask.** Pairing binds the platform user to the profile. Codes have one-hour expiry, pending-count limits, salted code storage and approval failure lockout. The owner can revoke an approved identity. Tests inspect revocation during an in-flight approval and pending-code invalidation. [CODE · Pairing][pair] · [TEST static · Sender lifecycle][pairtest]
- **What may be retained.** Memory and skill writes have separate optional gates, persisted pending proposals and explicit accept/reject actions. A reviewer can reject a changed target. Quiet review notices remain separate from disabling review. [CODE · Pending-write machinery][write] · [OFF · Memory][memory] · [OFF · Skill permissions][skills]
- **What runs and where.** A configured toolset, OS account, mounted workspace, remote service credential or separate profile affects access. A hosted adapter or sandbox must be qualified for the actual deployment. A restrictive chat approval does not establish a global file-access policy. [OFF · Execution architecture](https://hermes-agent.nousresearch.com/docs/developer-guide/architecture) · [OFF · Browser selection][browser]
- **What may resume.** An unclaimed scheduled occurrence and an ambiguous already-claimed outbound message have different recovery rules. The latter can lose delivery intentionally. The user needs the run output, target and failure reason to decide whether to resend. [CODE · Queue recovery][deliver] · [TEST executed · Unknown and retry behavior][qtest]

## 12. Verification record

| Subsystem | Actual evidence and limits |
|---|---|
| Model and child lifecycle | Read the turn loop, post-turn handling and child-run coordinator. Provider outputs and model performance were not exercised. [CODE · Turn][loop] · [CODE · Child][child] |
| Memory and retrieval | Read the bounded store, snapshot behavior, session search and approval machinery. Reviewed tests for overflow, ambiguous replacement, blocked content and profile search. [CODE · Store][store] · [CODE · FTS][recall] · [TEST static · Memory][memorytests] |
| Scheduler, delivery and crash behavior | **10 passed in 1.13 seconds.** Executed `python -m pytest --noconftest -q --disable-warnings tests/cron/test_delivery_queue.py` against pinned upstream sources fetched into a temporary directory outside the AVEN tree. Upstream module exercised temporary SQLite, mock sends and simulated owner death. Cases include one send, timezone ordering, queue migration, bounded retention, timeout, failure redaction and no retry after uncertain delivery. This was one module with repository-level pytest configuration excluded. This was a focused fixture run. [TEST executed · Exact file][qtest] · [CODE · Queue][deliver] |
| Gateway | Read inbound, unauthorized-sender and pairing paths. Inspected upstream tests around expiry, revocation and platform-scoped identity. No bot tokens or real senders were used. [CODE · Admission][gate] · [TEST static · Pairing][pairtest] |
| Browser and skills | Traced the active browser entry and profile selection, the skill-write gate and the related tests. Browser isolation fixture uses a fake Chromium binary. Skill tests use temporary files and exercise name/path guards. [CODE · Browser][bexec] · [TEST static · Browser][btest] · [CODE · Skills][skilltool] · [TEST static · Skills][skilltests] |

## 13. Strengths and observed friction

The user can inspect a learned instruction, reject a stale replacement and see whether an output left the machine. Limited core memory forces curation and can delay visible preference changes within an existing session. A fresh cron run also needs explicit prior state when a watch compares results across days. AIMultiple independently used a Hermes Cloud configuration for two jobs across nine weekdays. Its monitor found 24 of 47 eligible changes but listed 1,099 items, including 824 community-submitted test prompts from one site. Saved data filled the test deployment’s 25 GB disk and the researchers moved it to a larger server. The result describes their hosted configuration and model, without establishing a defect at this source revision. [3P · Workload, configuration and intervention](https://aimultiple.com/always-on-agents) · [OFF · Cron context][cron]

## 14. Implications and acceptance checks for AVEN

Build the qualification work on AVEN’s current memory and computer profiles, TurnApplicationService, responsibility workers, occurrence/effect records and /responsibilities view. [AVEN capability analysis](../aven/agent-capability-gap-analysis.md)

**AVEN status.** Each row tracks the full acceptance case. The [AVEN gap register](../aven/agent-capability-gap-analysis.md#46-build-status-by-gap) records implemented parts, their limits and supporting evidence.

| AVEN status | Existing seam | Acceptance check and reason |
| --- | ---|---|
| Pending · GAP-09, GAP-10 | Memory and profile review | Stage a preference correction, edit the target independently, then approve the stale proposal. Preserve the newer value, show both versions and require a fresh decision. Verify the result from a new Companion session and with another user’s profile present. |
| Pending · GAP-13, GAP-40 | Responsibility worker → channel effect | Execute a representative occurrence and kill the sender after the external system accepts the payload, before local acknowledgement. The ledger distinguishes generated output, pending delivery and unknown outcome. A restart cannot blindly send a duplicate. The owner can inspect the artifact and reconcile manually. |
| Pending · GAP-13, GAP-44, GAP-50 | Quiet monitoring and missed work | Trigger one unchanged day, one worker outage and one source failure. Surface a quiet success, an explicitly missed/caught-up occurrence and a failed-source result as distinct states. Keep a bounded history of what changed, including source IDs. |
| Pending · GAP-18, GAP-19, GAP-35 | Procedure reuse | Link a reviewed procedure revision to a recurring responsibility. Present the previous run’s state and current source data separately so the worker can explain a change. If a tool or grant is removed, suspend its effects, retain the artifact and show the owner what requires review. |
| Pending · GAP-06, GAP-07, GAP-08 | Computer profile selection | Revoke the configured browser profile before an authenticated task. The worker identifies the missing authorization, stays out of other profiles, and asks for the correct reconnection. Exercise this once through a real browser and provider before claiming production readiness. |

[setup]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/website/docs/getting-started/quickstart.md
[memory]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/website/docs/user-guide/features/memory.md
[skills]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/website/docs/user-guide/features/skills.md
[browser]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/website/docs/user-guide/features/browser.md
[voice]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/website/docs/user-guide/features/voice-mode.md
[cron]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/website/docs/developer-guide/cron-internals.md
[gateway]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/website/docs/developer-guide/gateway-internals.md
[loop]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/agent/conversation_loop.py
[store]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/memory_tool_store.py
[recall]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/session_search_tool.py
[review]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/agent/background_review.py
[write]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/write_approval.py
[skilltool]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/skill_manager_tool.py
[skilltests]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/tools/test_skill_manager_tool.py
[memorytests]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/tools/test_memory_tool.py
[searchtests]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/tools/test_session_search_profile_scope.py
[bexec]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/browser_use_cli.py
[btest]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/tools/test_browser_session_profile_keys.py
[bstub]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/browser_tool.py
[real]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/browser_session_real_profile.py
[pair]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/gateway/pairing.py
[pairtest]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/gateway/test_pairing.py
[inbound]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/gateway/run_inbound.py
[gate]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/gateway/run_inbound_unauthorized.py
[child]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/delegate_tool_child_run.py
[jobs]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/cron/jobs.py
[tick]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/cron/scheduler_tick.py
[runner]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/cron/scheduler.py
[deliver]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/cron/delivery_queue.py
[outcome]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/cron/delivery_outcome.py
[occ]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/cron/occurrences.py
[catchtest]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/cron/test_missed_window_catchup.py
[qtest]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/cron/test_delivery_queue.py
[stoptest]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/gateway/test_stop_ends_background_delegations.py
[reviewtest]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tests/agent/test_background_review_memory_scope.py
[voicecode]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/tools/voice_mode.py
[license]: https://github.com/NousResearch/hermes-agent/blob/aeb5a071069dbd85d85f2c8d44337f16df29d475/LICENSE
