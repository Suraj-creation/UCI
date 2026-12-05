# OpenClaw — Personal agent gateway and runtime specification

Research date **2026-11-21**. Public GitHub commit `c98816b7d4dee0608b760884949058eb71128aff`, committed at 11:44 UTC on the research date. **CODE** means inspected pinned implementation, **TEST** means tests were read without execution, **OFF** means official documentation, **INF** means an inference and **GAP** means unqualified. No reviewer account, phone, message recipient or local Gateway was paired. The pin supersedes the February architecture survey for current behavior. [Project][intro] · [Gateway UI][ui]

## 1. Product overview and philosophy

OpenClaw runs a Gateway on a machine controlled by the operator. A user can converse through its dashboard or a configured messaging channel, and can come back to routines, session history and inspectable memory. Different agent identities can have different workspaces and routes. The Gateway admits a sender, routes work, manages scheduled jobs and delivers results. The selected agent/model reasons within the tools and context supplied to that run. Access to a channel, a node and a signed-in browser are separately authorized. [Getting started][start] · [Multi-agent routing][multi] · [Agent loop][loop] · [Pairing][pairguide]

## 2. Capability inventory and complete operator journey

| Stage | User action and visible result | Boundary and evidence |
|---|---|---|
| Onboard and reconnect | Select a provider through the setup flow and start the Gateway. The TUI or dashboard can be reopened. Installing a background Gateway service lets scheduled jobs operate while chat is closed. | An available provider and running host/Gateway are prerequisites. A configured job on an offline host cannot fire at the appointed instant. [Startup guide][start] · [Scheduler behavior][how] |
| Pair the sender | An unknown direct-message sender receives a pairing challenge on a channel using pairing mode. In Settings → Channels → DM access requests, the operator filters by channel/account, inspects the sender and approves or dismisses. | The message remains unprocessed until approved. The eight-character code expires after one hour, with three pending DM requests per channel account. DM approval is separate from command-owner assignment, group access or a node grant. **CODE, OFF**. [Pairing store][pair] · [Pairing flow][pairguide] |
| Delegate recurring work | Define a scheduled report, choose the agent, execution context and destination. The agent’s automation panel exposes scheduler state, jobs and next wake. A one-shot task or a recurring job can outlive the creating chat. | A SQLite job record stores identity, enabled state, scheduling identity, payload and state. The Gateway admits due work, honoring session availability and current authority. **CODE, OFF**. [Agent panel][panel] · [Store schema][schema] · [Execution contract][how] |
| Encounter a sensitive step | The configured policy may require an operator to approve execution on a particular host or node. The reviewer can deny or allow under the eligible scope. Browser login uses the selected browser profile. | Node execution validates a stored operator decision against the requested run binding. Applicable host, session and reviewer policy determine whether a prompt appears. Pairing alone grants no global right to run shell commands. **CODE**. [Node approval guard][nodeguard] · [Approval manager][apr] · [Permission modes][aprguide] |
| Inspect delivery | A routine can announce to a named channel, call a webhook or omit automatic delivery. The destination can receive a link back to the run/session. | The delivery contract distinguishes a confirmed remote acknowledgment, a rejection, an unknown transport outcome and intentional suppression. Required one-shot delivery that fails or stays unknown leaves the job disabled for inspection. [Delivery contract][delivery] · [One-shot lifecycle][how] · [Finalization tests][receipt] |
| Stop, close or resume | Stop an active job or disable/remove it from another turn. Return to the run and its destination after reconnect. A new run has its own authority and delivery decision. | A deferred main-session event interrupted before adoption is recorded as interrupted. An ambiguous webhook outcome is held without automatic replay. Cancelling future execution does not retract a result already sent. [Interruption mapping][interruption] · [Delivery semantics][delivery] |

## 3. Agent intelligence and reasoning

The Gateway routes inbound events by configured agent/channel/account bindings. An embedded-runner entry point separates execution, compaction, abort/drain and active-run lookup. A model/provider performs the reasoning and calls tools. A subagent spawn request resolves target configuration, depth and completion mode and can announce back. The pinned implementation has a configurable maximum spawn depth. Session locking helpers and write-order contracts exist, so an older generalization about unlocked deterministic session IDs is unreliable. End-to-end model planning accuracy and successful delegation across arbitrary providers remain **GAP**. [Route resolver][routing] · [Embedded runner][runner] · [Subagent spawn][sub] · [Session lock contract tests][locks]

## 4. Memory and personalization

| Stage | Default Memory Core behavior and boundaries |
|---|---|
| Capture | Workspace instructions, curated `MEMORY.md`/`USER.md`, dated notes/transcripts, prospective intent records and human-facing reports have different writers and injection rules. Eligible sessions can stage new material with source lineage. Recalled material is marked to prevent re-extraction. Other memory plugins own their own systems. [Memory architecture][ma] |
| Consolidate | Dreaming runs background passes with eligibility, trust and promotion rules. Review material is distinct from promoted personal context. Deterministic guards bound model judgments. This is a source-backed design, without independent evidence of personalization accuracy. [Consolidation code][dream] · [Dreaming tests][dreamtest] |
| Retrieve | The routine recall lane uses rules without a model call. The optional deeper lane can run a subagent to read/search when warranted. Curated context, scoped notes and search indexes have different costs, trust and visibility. [Recall architecture][ma] |
| Correct and forget | Operators may review/edit eligible records or preview a source-scoped forget. Memory Core uses tracked lineage, removes covered artifacts and excludes forgotten sessions from later ingestion. Original transcripts, untracked edits, copies and other plugins require separate handling. |
| Future intent | The intent tool records trigger, scope, expiry/cooldown and firing budget. A stored standing intent differs from a Markdown standing order, which describes allowed behavior and still needs a trigger. [Intent implementation][intents] · [Intent guide][ig] · [Standing-order guide][orders] |

Forget coverage and reports are inspectable in the implementation and its tests. A successful forget command is evidence for its reported scope only. [Forget implementation][forget] · [Forget tests][forgettest] · [Deletion boundary][provenance]

## 5. Proactive intelligence

The Gateway scheduler runs ordinary automation jobs, receives configured event hooks and can consult scoped standing intents. At this revision the official migration guide classifies former heartbeat monitors as automation jobs. Timing and delivery are job-level settings, and old heartbeat-specific duplicate suppression is retired. A recurring report may therefore generate repeated announcements unless its job/output contract suppresses them. Gmail event triggering is an explicit pipeline through Google Pub/Sub, an authorized watcher and Gateway hook. It depends on Google credentials, ingress and a configured reader. No source suggests every installation monitors inboxes by default. [Heartbeat migration][heartbeat] · [Standing intents][ig] · [Gmail event transport][gmail]

## 6. Autonomous execution and responsibilities

Definitions, scheduler state and run history persist in shared SQLite. The scheduler can target a session that must be idle, start isolated work, or run supported command/script payloads. A run-now request may queue behind the requesting conversation. Disabling the job before launch prevents execution. Started work settles under its run configuration. Startup catch-up, admission, run receipt and delivery have distinct phases. The finalization tests exercise lost mutation replies with a fixture database/runner. Retries and confirmed publication cannot imply exactly-once provider effects. [Scheduler contract][how] · [SQLite schema][schema] · [Scheduler state owner][actor] · [Receipt tests][receipt]

## 7. Computer and browser capabilities

The browser plugin can drive a dedicated managed Chromium profile, attach to a real signed-in Chrome profile with user configuration, or connect to a remote supported browser. Snapshot, tab and action routes are explicit. Managed and personal profiles have different credential exposure. Browser/session access differs from a paired remote node’s command authority. Sandboxing is off by default unless effective policy requires it. When enabled it applies to tool execution while the Gateway stays on its host. Generic cloud-desktop tenancy, universal interactive takeover locks and host isolation are **GAP**. [Browser profiles][browser] · [Browser tool][btool] · [Tab routes][tabs] · [Sandboxing][sandbox] · [Node approval][nodeguard]

## 8. Integrations and communication

Per-channel plugins supply transports and delivery operations. Slack supports Socket Mode, HTTP request URLs and a managed relay configuration with separate app scopes. Telegram has distinct access, thread/session and media settings. Microsoft Teams routing has a dedicated test. A sender allowed in one direct channel has no implied access to every channel, group or node. Third-party app operations need installed plugins/skills and a configured credential. A calendar fixture only supports claims about the tested inputs. Gmail event ingestion, a Slack thread reply and an IMAP trigger are separate deployment choices. [Slack][slack] · [Telegram][telegram] · [Teams routing tests][teams] · [Gmail][gmail]

## 9. Voice and multimodal interaction

Native Talk supports spoken turns and audio replies with configured components. While a Gateway prepares an agent after startup, the documented client can retain the pending utterance identity and allow cancellation. Other uncertain request outcomes have different retry behavior. Watch dictation through an iPhone and a realtime Watch Talk path have different dependencies. Channel media capabilities depend on the adapter/model. No microphone, phone pair, speech provider, latency benchmark or cross-device continuity test was exercised here. [Talk lifecycle][talk] · [Telegram media][media] · [Node capabilities][nodes]

## 10. Artifacts and knowledge management

Agent workspaces hold inspectable files and skills. Memory records, run receipts and destination transcripts have separate owners. An announced result can be committed under the destination conversation after channel confirmation and tagged with job/run identity. An operator can inspect the associated run/session when an appropriate public Control UI origin is configured. File path, rendered payload and confirmed delivery each prove different facts. Published skills extend the tool surface and depend on trusted installation and effective tool policy. [Delivery contract][delivery] · [Skill system][skills] · [Memory tiers][ma]

## 11. User control and safety

DM sender permission, node pairing, provider credentials, browser profile access, tool policy, sandbox settings and exec approval are distinct. The stricter combination of applicable host approval settings and tool configuration ordinarily constrains execution. Explicit full-permission/elevated modes have documented exceptions. A bound operator approval can be consumed once, denied or resolved under a qualifying standing grant. The authenticated initiating profile and session membership scope who may review. For human handoff the product-specific check is which node/profile has control and which operation was authorized. This review did not establish a system-wide browser take/release protocol. [Gateway security][security] · [Approval policy][aprguide] · [Approval manager][apr] · [Node request matching][nodeguard]

## 12. Technical architecture and verification

| Component | Pinned interface or owner | Verification scope |
|---|---|---|
| Gateway/control UI | Authenticated control APIs, chat history and route resolver, scheduler panel and per-agent selection. | **CODE**, no dashboard login or message dispatch. [Chat methods][chat] · [Routing][routing] · [Scheduler UI][panel] |
| Schedule/worker state | SQLite job projection, worker-based scheduler state, receipt finalization and interruption mapping. | **CODE, TEST** static only. No restart/ack-loss scenario executed in this review. [Schema][schema] · [State owner][actor] · [Finalization tests][receipt] |
| Agent extensions | Embedded model runtime, bounded child agents, browser plugin, node execution and memory extensions. | **CODE, OFF**. Presence of source gives neither an enabled deployment feature nor a production SLA. [Runner][runner] · [Subagents][sub] · [Browser][btool] · [Memory][ma] |

## 13. Strengths and limitations

OpenClaw connects sender admission, recurring work and destination-aware delivery while keeping those identities inspectable. The memory lifecycle specifies how material becomes eligible and what a deletion can cover. Configuration breadth also makes blanket comparisons misleading. Sandbox defaults, channel configuration and browser custody can change exposure substantially. Working provider accounts, isolation under multiple users, webhook availability and user tolerance for recurring notifications remain qualification work. [Security guide][security] · [Sandbox guide][sandbox] · [Provenance limits][provenance] · [Delivery semantics][delivery]

**3P** A contributor described a Slack/Telegram long-message split that could break a link or mention at the message boundary. The proposed fix was open when reviewed. A transport acknowledgment can therefore be true even when the user’s link to the result is unusable. A delivery acceptance case should reopen the final rendered link in the target channel. [Channel formatting report and proposed fix](https://github.com/openclaw/openclaw/pull/203066)

## 14. Lessons and acceptance criteria for AVEN

AVEN baseline `b16f374f78972e348d2e5270d06f994eee3b07d7`. The rows below propose qualification scenarios for its existing services.

**AVEN status.** Each row tracks the full acceptance case. The [AVEN gap register](../aven/agent-capability-gap-analysis.md#46-build-status-by-gap) records implemented parts, their limits and supporting evidence.

| AVEN status | Existing AVEN owner | Acceptance scenario |
| --- | ---|---|
| Pending · GAP-09, GAP-41, GAP-53 | Responsibility memory store | Create two derived facts from one source, preview forget, revoke that source, rerun ingestion, and report retained transcript/artifact copies separately. Both intended removals must remain removed. [AVEN memory](../../../deeptutor/services/responsibility/memory_store.py) |
| Pending · GAP-13, GAP-23, GAP-40 | Occurrence and effects ledger with Companion/Partner delivery | Lose the provider acknowledgment after dispatch. Preserve the occurrence, distinguish unknown delivery from confirmed failure, and offer inspection before any retry. A confirmed result must reconnect to its target channel and original responsibility. [AVEN effects](../../../deeptutor/services/responsibility/effects_dispatcher.py) · [Occurrences](../../../deeptutor/services/responsibility/occurrence_store.py) |
| Pending · GAP-06, GAP-19, GAP-21 | Existing computer ownership and Partner identity | Pair a sender on one account, request a different profile’s device and verify denied access. Grant one scoped action, revoke it before use, and verify the old request cannot dispatch. [AVEN computer ownership](../../../deeptutor/services/responsibility/computer_owner.py) |

[intro]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/README.md
[ui]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/web/control-ui.md
[start]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/start/getting-started.md
[multi]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/concepts/multi-agent.md
[loop]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/concepts/agent-loop.md
[pairguide]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/channels/pairing.md
[how]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/automation/cron-jobs/how-it-works.md
[pair]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/pairing/pairing-store.ts
[panel]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/ui/src/pages/agents/panel-cron.tsx
[schema]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/cron/store/schema.ts
[nodeguard]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/gateway/node-invoke-system-run-approval.ts
[apr]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/gateway/exec-approval-manager.ts
[aprguide]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/tools/exec-approvals.md
[delivery]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/automation/cron-jobs/delivery.md
[receipt]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/cron/service/timer-outcome-finalization.receipts.test.ts
[interruption]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/cron/service/timer-job-runner.interruption.ts
[routing]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/routing/resolve-route.ts
[runner]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/agents/embedded-agent-runner.ts
[sub]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/agents/subagents/spawn/subagent-spawn.ts
[locks]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/plugin-sdk/session-write-lock-runtime.test.ts
[ma]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/concepts/memory-architecture.md
[dream]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/extensions/memory-core/src/dreaming-consolidation.ts
[dreamtest]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/extensions/memory-core/src/dreaming-consolidation.test.ts
[intents]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/extensions/memory-core/src/standing-intents-tool.ts
[ig]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/concepts/standing-intents.md
[orders]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/automation/standing-orders.md
[forget]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/extensions/memory-core/src/memory-forget.ts
[forgettest]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/extensions/memory-core/src/memory-forget.test.ts
[provenance]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/concepts/memory-provenance.md
[heartbeat]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/gateway/heartbeat.md
[gmail]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/automation/cron-jobs/gmail.md
[actor]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/cron/store/scheduler-actor.worker.ts
[browser]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/tools/browser.md
[btool]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/extensions/browser/src/browser-tool.ts
[tabs]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/extensions/browser/src/browser/routes/tabs.ts
[sandbox]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/gateway/sandboxing.md
[slack]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/channels/slack.md
[telegram]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/channels/telegram.md
[teams]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/routing/resolve-route.msteams.test.ts
[talk]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/nodes/talk.md
[media]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/channels/telegram/media.md
[nodes]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/nodes/index.md
[skills]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/tools/skills.md
[security]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/docs/gateway/security/index.md
[chat]: https://github.com/openclaw/openclaw/blob/c98816b7d4dee0608b760884949058eb71128aff/src/gateway/server-methods/chat.ts
