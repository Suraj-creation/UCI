# OpenAI ChatGPT Dots — Product & Technical Specification

**Research date** 2026-11-21. Personal Dots are available on eligible accounts. Selected Plus and Business Premium accounts are in rollout, eligible US Business Standard accounts are being added, and eligible Enterprise, Edu and Healthcare workspaces moved to default access on November 18, subject to admin opt-out. Personal Pro and selected Plus access excludes the EEA, Switzerland and the UK. Role, residency, and settings can further constrain eligibility. Enterprise billing begins January 14, 2027 according to the current Help Center, with Work and Codex delegation metered separately. [Eligibility and billing](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot).

**Evidence** `OFF` official publication or docs, `LIVE` supplied November 20 signed-in desktop web walkthrough, `DEMO` vendor illustration or recording, `3P` independent report, `INF` interpretation or proposal, `GAP` unverified. This revision used official website retrieval after the in-app browser connection timed out. The signed-in observations come from the [supplied walkthrough and F01–F24 reference](../../chatgpt-dots-product-and-technical-spec.md#live-product-walkthrough).

## 1. Product overview and philosophy

A Dot is a named, persistent counterpart for ongoing work. Its main conversation is the place to assign, redirect and check in. Activity and child Work or Codex threads make delegated execution and decisions inspectable. Scheduled owns recurring work. The Dot can continue while the owner is away, and work on a connected computer remains tied to the availability of that computer. A learner could give it responsibility for an assessment plan through exam week and expect the same outcome, source scope and open decisions to survive an update from another device. The product exposes the relationship and delegated work, while a typed or exportable record for every responsibility is unverified. `OFF` / `INF` [Launch announcement](https://openai.com/index/introducing-dots/), [Product overview](https://learn.chatgpt.com/docs/dots).

## 2. Capability inventory and F01–F24 reconciliation

F01–F24 below refer to the supplied reference. Lettered IDs refer to the [capability taxonomy](../agent-capability-taxonomy.md).

| Feature | Owner interaction and trigger | Result, dependency and limit | Evidence |
|---|---|---|---|
| F01 · A1 | Open eligible desktop web/app or native mobile | Provision a personal Dot with independently skippable app and device setup. Mobile web is excluded. | `LIVE` web · `OFF` [Setup](https://learn.chatgpt.com/docs/dots/getting-started) |
| F02 · A1, A3, G1 | Open profile or give a standing instruction | Change nickname, character or pet. Set tone, check-in behavior or decision preferences. Mobile editing has its own rollout. | `LIVE` appearance · `OFF` [Behavior settings](https://learn.chatgpt.com/docs/dots/controls#set-custom-instructions) |
| F03 · A2 | Ask, attach, dictate, react or reply | Use a continuous conversation while children run. The reference saw per-message controls and an attachment/plugin composer menu. | `LIVE` [Walkthrough](../../chatgpt-dots-product-and-technical-spec.md#live-product-walkthrough) |
| F04 · E6, E7 | Call from ChatGPT, dictate, share to the Dot | Audio can accompany typed messages and assigned work. Eligible iOS widgets, Shortcuts, inline replies and share sheet support quick re-entry. Outbound calls are planned. | `OFF` [Channels](https://learn.chatgpt.com/docs/dots/channels), [November client updates](https://learn.chatgpt.com/docs/whats-new/november-2-6-2026) |
| F05 · A2, E3 | Install a workspace identity, then DM or mention | Slack supports forwarding, channel invitations and owner-directed participation by default. Teams has workspace-specific setup. Each shared audience sees its own exchange. | `LIVE` Slack entry · `OFF` [Channels](https://learn.chatgpt.com/docs/dots/channels), [Workspace controls](https://help.openai.com/en/articles/20001554-managing-dots-in-chatgpt-workspaces) |
| F06 · E3 | Verify number in Texting, save contact | Eligible personal Pro iMessage/RCS beta carries text, photos and voice notes. Review links return to ChatGPT. Help and Learn list different markets. | `OFF` [Help Center](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot), [Texting](https://learn.chatgpt.com/docs/dots/channels#texting) |
| F07 · B4 | Give outcome, scoped sources and decision limits | Track more than one commitment and revise it in conversation. The public contract does not specify a responsibility API. | `OFF` [Assigned work](https://learn.chatgpt.com/docs/dots/tasks-and-memory#assigned-work) |
| F08 · B6, C1, C2 | Delegate to Work/Codex or continue an identified host task | A child receives selected context. Cross-client cloud thread, reachable connected host, or prepared Codex environment determines where work continues. | `OFF` [Task placement](https://learn.chatgpt.com/docs/dots/tasks-and-memory#assigned-work) |
| F09 · F1, H2 | Open profile → Activity → task/request | Inspect progress, files, approvals or missing access. A short inline browse can report in chat without a separate task row. | `LIVE` profile and inline browse · `OFF` [Activity](https://learn.chatgpt.com/docs/dots/controls#review-work) |
| F10 · B8 | Assign a dependency or milestone | The Dot can choose when to wake and reconsider progress. Backoff, wake jitter, and timeout contracts are undisclosed. | `OFF` [Follow-through](https://learn.chatgpt.com/docs/dots) |
| F11 · B3 | Specify time, timezone, end, destination and notification rule | Inspect/edit/disable saved schedules. Named Work automations can be edited. Current execution and future triggers have separate stop controls. | `OFF` [Recurring work](https://learn.chatgpt.com/docs/dots/tasks-and-memory#recurring-tasks) |
| F12 · B2 | Name a supported event and authorized source | Triage a new report in a named Slack channel or similar supported event. Connecting the account is a separate step from establishing the watch. | `OFF` [Event monitoring](https://learn.chatgpt.com/docs/dots/tasks-and-memory#event-monitoring) |
| F13 · B1 | Allow discovery over connected sources | Private research can surface a relevant offer or conflict. Discovery tools are read-only. A follow-up action uses the ordinary work permissions. | `OFF` [Proactive research](https://learn.chatgpt.com/docs/dots/tasks-and-memory#proactive-research) |
| F14 · A3–A7 | Share or retrieve context, teach a preference | Current messages, retrieved chats, ChatGPT Memory, Dot notes and behavior instructions have different lifetimes and controls. Individual Dot memories lack direct item-level editing. | `OFF` [Memory](https://learn.chatgpt.com/docs/dots/tasks-and-memory#context-and-memory), [Privacy FAQ](https://help.openai.com/en/articles/20001529) |
| F15 · D1, D3, D6 | Ask for research, file or software work in Dot cloud | Browser sessions, files and installed software can persist across uses. Device can be offline. VM implementation is private. | `LIVE` cloud browser · `OFF` [Cloud computer](https://learn.chatgpt.com/docs/dots/computers-and-apps#use-the-cloud-computer) |
| F16 · D2 | Open computer, Take over, Return control | Viewing and operating are separate. The pane changes ownership and returns to the same session. Concurrency and stop internals are unverified. | `LIVE` [Custody round trip](../../chatgpt-dots-product-and-technical-spec.md#live-product-walkthrough) |
| F17 · D5 | Complete a private sign-in or take over | A website session can carry forward. Saving in Passwords is optional, and a future fill for a new sign-in requires confirmation. | `OFF` [Sign-in guide](https://learn.chatgpt.com/docs/dots/computers-and-apps) |
| F18 · D4 | On each eligible host open Computers → Allow access | Work uses local files, apps, tasks and browser subject to host settings. Keep the desktop app signed in, open and online for a local step. | `OFF` [Local computer access](https://learn.chatgpt.com/docs/enterprise/cloud-local-access) |
| F19 · F1–F3 | Attach files, open results, annotate a region or invite Dot into Space | Artifacts survive by the rules of their storage location. Desktop browser/file annotations are a separate rollout. | `OFF` [Annotations](https://learn.chatgpt.com/docs/dots/computers-and-apps#annotate-a-browser-page-or-file), [Space release](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) |
| F20 · E1, E2, E4 | Enable the app and authorize the intended account | Service account, plugin actions, workspace settings and action review all apply. Chat identity and app data grants are distinct. | `LIVE` Gmail scope choices · `OFF` [Permissions](https://learn.chatgpt.com/docs/enterprise/dots-security#control-connected-apps-and-credentials) |
| F21 · G1, G2, G4, G7 | Review an effect or configure Custom Rules | Review can allow, block, ask, or require a human step. Supported Wallet payments require biometric approval per payment. | `OFF` [Action review](https://learn.chatgpt.com/docs/dots/controls#how-action-review-works) |
| F22 · G8, G9 | Pause/resume, stop child, disable schedule, revoke or delete | Each affects a different target. Data copies, external actions and detached threads have independent lifecycles. | `OFF` [Stop work](https://learn.chatgpt.com/docs/dots/controls#stop-work), [Retention](https://help.openai.com/en/articles/20001529) |
| F23 · G7, G10 | Admin assigns roles, reviews inventory, configures capabilities | Manage connector actions, cloud computer settings, local access, audit and offboarding. Compliance reporting has a delay. | `OFF` [Admin guide](https://learn.chatgpt.com/docs/enterprise/dots-admin-guide), [Security guide](https://learn.chatgpt.com/docs/enterprise/dots-security) |
| F24 · C3 | Assign an organizational scope in a pilot | Specialist Dots preview separately managed identity, IT-provisioned hardware and systems-of-record integrations. General self-serve access is unverified. | `OFF` [Specialist preview](https://openai.com/index/introducing-dots/) |

### Full journey and recovery

1. **Discover and create.** The supplied account opened **Your dot** and saw **Meet your dot**. Gmail offered read-only or read/send. The reference skipped Gmail and did not enable its device. A separate computer explanation showed the hosted browser, then continuing created a default Dot. The profile later exposed a nickname, built-in characters, custom pets, last activity and a call control. Account eligibility and the installed workspace app govern which steps appear. `LIVE` [Signed-in observations](../../chatgpt-dots-product-and-technical-spec.md#live-product-walkthrough).
2. **Try one bounded request.** The reference asked for a browse of example.com and saw a browser-use indicator, a reported URL and the title. Recent activity did not display a separate task for the inline action. The reported heading state was unverified. This is evidence for inline activity and a hosted browser, with narrower evidence for output correctness. `LIVE` [Public browse evidence](../../chatgpt-dots-product-and-technical-spec.md#live-product-walkthrough).
3. **Give an ongoing outcome.** For example, a learner asks for an updated study checklist whenever a timetable changes, with draft-only reminders, a final date and private alerts for conflicts. The person supplies the schedule and practice outcomes, confirms which sources are available, and reviews its first checklist. If an earlier conversation contains the grading policy, link it or ask the Dot to retrieve it. Confirm the instruction, scheduled rule and permissions where each is managed. `OFF` / illustrative [Orientation guide](https://learn.chatgpt.com/training/walkthroughs/personalize-your-dot).
4. **Leave, return and redirect.** The Dot can have a work thread gather source updates and a second thread build practice materials while its owner keeps messaging the main Dot. On return, the owner selects a task in Activity and sees progress, available results or a decision. Click a cloud task from another client to steer it. A sleeping host blocks its local step. Changing the selected device leaves that task attached to the original host. `OFF` [Assigned work](https://learn.chatgpt.com/docs/dots/tasks-and-memory#assigned-work).
5. **Recover access or take over.** A sign-in request can lead to a private prompt or the computer viewer. In the reference, the pane moved through connect/wake, then **Take over** changed to **You have control** with **Return control**. If the website expires a session or blocks cloud access, the user can respond to a new sign-in request or explicitly authorize a local path where available. `LIVE` custody and wake, `OFF` [Browser and local recovery](https://learn.chatgpt.com/docs/dots/computers-and-apps).
6. **Review and deliver.** A user opens the exact decision request, checks recipient and content, then reviews the artifact or provider result. The owner needs to know whether a draft exists, a child finished, a provider accepted a change, or an alert was delivered. A quiet occurrence should still be distinguishable from missing data when reviewing the run. The latter distinction is an AVEN design requirement derived from the workflow. `OFF` / `INF` [Controls](https://learn.chatgpt.com/docs/dots/controls), [Task results](https://learn.chatgpt.com/docs/dots/tasks-and-memory).
7. **Stop and clean up.** Pause the Dot's current main task, stop a delegated thread or edit an independent schedule according to the goal. Revoke a service or device when retiring that grant. When deleting, inspect the confirmation and handle separately stored copies and third-party sessions at their source. `OFF` [Stop work](https://learn.chatgpt.com/docs/dots/controls#stop-work), [Offboarding](https://learn.chatgpt.com/docs/enterprise/dots-security).

## 3. Agent intelligence and reasoning

GPT-6 Astra powered launch. OpenAI names GPT-6.1 Terra as another powering model in the November 2–6 release. Routing, fallback and model choice per action remain private. The system card describes time budgets, reasoning effort, and simulated clock/wait tools used to study persistent execution. These explain the evaluation harness. Production planner, queue, checkpoint and recovery algorithms remain undisclosed. Deployment controls include task-specific delegation, action review and a monitor that can interrupt work. `OFF` [November release](https://learn.chatgpt.com/docs/whats-new/november-2-6-2026), [System card appendix](https://deploymentsafety.openai.com/gpt-6-astra/sec:appendix-210154), [Security guide](https://learn.chatgpt.com/docs/enterprise/dots-security).

## 4. Memory and personalization

| Context | What the owner can change and what persists |
|---|---|
| Current thread and child task | Link current material and update instructions. A child gets a scoped brief and its own conversation. |
| Retrieved chats | Ask the Dot to find an earlier decision and verify its source. A retrieved passage can omit other context. |
| ChatGPT Memory | Relevant information can pass both directions. Turning off ChatGPT Memory stops sharing. Previously received Dot context can remain. |
| Saved Dot notes | Preferences, decisions and work context can persist across channels. The UI exposes behavior instructions. Direct inspection, correction and deletion of individual Dot memories are unavailable. |
| Output and derived copies | Disconnecting a plugin ends new access through it. Separately stored files, threads and external records follow their own settings. |

OpenAI describes which context is retained, exclusion of credentials/images/screenshots from retained Dot context, and distinct training treatment for private proactive research versus findings introduced into eligible conversations or tasks. The memory storage, search ranking, write predicates and provenance schema are `GAP`. [Tasks and memory](https://learn.chatgpt.com/docs/dots/tasks-and-memory#context-and-memory), [Privacy FAQ](https://help.openai.com/en/articles/20001529).

## 5. Proactive intelligence

| Initiator | Experience and limit |
|---|---|
| Unsolicited research | A private finding or offer from permitted reads. It cannot send messages, edit apps or operate a computer in this mode. No public triage ranking, rate limits or measured interruption precision. |
| Adaptive follow-up | Wake an assigned responsibility for a dependency or next step. Reuse its scope. Timing and retries remain undisclosed. |
| Scheduled work | Run a saved instruction at the confirmed time. Check the saved intent, timezone, destination, end date and notification condition. |
| Supported app event | An explicit event in a named source starts work when the app supports it. Delivery transport, ingestion latency and dedupe remain unverified. |

`OFF` [Assigned, recurring, event and proactive work](https://learn.chatgpt.com/docs/dots/tasks-and-memory). AIMultiple recorded 18/18 scheduled runs in a nine-weekday, two-workload comparison. It also reported a revised fact-check finding and explicit disclosure of an unreadable page. This small independent test measures specific assigned work. Discovery precision and long-term reliability remain open. `3P` [Benchmark](https://aimultiple.com/always-on-agents).

## 6. Autonomous execution and responsibilities

The documented lifecycle is **assign → track or wake → delegate/act → wait for access or approval → return evidence → continue or close**. One responsibility can span multiple Work/Codex threads and independent schedules. The owner can revise the instruction or address an open decision from Activity. Reachability of a child environment and read/write access to its sources can change while the parent remains open. Public sources leave crash recovery, worker ownership, completion scoring, queue limits and identity of occurrence/run records open. `OFF` / `INF` [Tasks and controls](https://learn.chatgpt.com/docs/dots/tasks-and-memory), [Review work](https://learn.chatgpt.com/docs/dots/controls#review-work).

## 7. Computer and browser capabilities

| Plane | How it works for the owner | Trust boundary |
|---|---|---|
| Dot cloud browser and computer | Inspect via profile or request, explicitly take over, act, return. Cloud work can outlive a user's session. | Profile, filesystem and website state belong to the Dot cloud environment. The browser, desktop interaction and code network access can have separate enterprise controls. |
| Sign-in and saved authorizations | Use the site's session, privately sign in when offered, take over when needed, or optionally save a login and confirm subsequent fills. | Site credentials and browser sessions are separate from plugins. Disconnecting the plugin is not a site sign-out. Internal secret handling and revocation timing are undisclosed. |
| Connected device | Per-device desktop opt-in with applicable OS and workspace policy. Ask which computer is needed and keep it reachable. | The cloud coordinates while local commands and app/file work run on the connected host. A local fallback can open separate work and does not copy the cloud session. |
| Delegated coding or analysis | Reopen its own Work or Codex task on the original host or prepared cloud environment. | Policy and session apply to that environment. Changing the parent device selection does not move it. |

`OFF` [Computers and apps](https://learn.chatgpt.com/docs/dots/computers-and-apps), [Device boundary](https://learn.chatgpt.com/docs/enterprise/cloud-local-access). `GAP` Public personal-Dot API and full VM isolation implementation. OpenAI's developer computer-use tooling has a separate surface.

## 8. Integrations and channels

- **ChatGPT and mobile re-entry.** The durable primary conversation is in ChatGPT. The November 19 mobile update rolls a Dot tab out to selected eligible accounts. [Release notes](https://help.openai.com/en/articles/6825453-chatgpt-release-notes).
- **Slack and Teams.** Slack supports DMs, mentions in installed channels, and forwarded messages. The default is owner-directed, with audience-aware sharing. The same Dot's notes can inform channel replies, and the private ChatGPT transcript is not mirrored. Chat installation, app permission and an event watch need independent setup. Teams terms and feature access depend on the workspace. [Messaging guide](https://learn.chatgpt.com/docs/dots/channels), [Admin guide](https://learn.chatgpt.com/docs/enterprise/dots-admin-guide).
- **Texting.** Use the verified personal Pro contact with iMessage or Android RCS. Learn describes a US beta and Help lists the US, Canada and Mexico. Group chat, ordinary SMS, calls via that number and other message history are excluded. Disconnect or reply STOP. [Texting FAQ](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot).
- **Plugins and accounts.** Gmail, Drive, calendar, GitHub and other task-specific capabilities depend on install, connected account, supported action and policy. The launch figure of more than 4,000 describes the connection ecosystem. Dots have no documented standalone email address in the setup guide. [Launch](https://openai.com/index/introducing-dots/), [Setup](https://learn.chatgpt.com/docs/dots/getting-started).

## 9. Voice and multimodal

A user starts a call from the conversation or profile and can type while talking. Dictation is another message entry. Supported iOS shortcuts select message, dictation or call. Eligible Texting accepts photos and voice notes. Ending the call preserves the separate lifecycle of assigned work. Full video task behavior, cross-modal retrieval and retention of call transcripts were outside the supplied walkthrough. `OFF` [Voice and messaging](https://learn.chatgpt.com/docs/dots/channels).

## 10. Artifacts and knowledge management

A result can be a file in a thread, a child-task output, or work in an authorized Space object. On November 20 Space started rolling out to Plus. Authorized collaborators can invite a Dot into a Page or presentation, tag ChatGPT in comments and schedule supported source-backed updates. Opening a shared artifact requires both permission and eligible sign-in. The desktop annotation rollout can pass a selected browser region or selected content in supported files into the task. The item's owning surface defines retention and access. `OFF` [Space release](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Annotation guide](https://learn.chatgpt.com/docs/dots/computers-and-apps#annotate-a-browser-page-or-file), [Privacy FAQ](https://help.openai.com/en/articles/20001529).

## 11. User control and safety

Custom Rules guide whether a Dot may act, act when explicitly pre-authorized, ask, or hand off. The rule is a model-facing instruction within the service's controls. Plug-in scopes and required built-in checks still apply. A change to audience, contents, timing or task scope can require a new decision. Password changes and other sensitive operations can require the owner, and Wallet payments require per-payment biometric approval. Admins can separately govern plugins, local devices, cloud browsing and cloud computer access. The product documents Auto-review for relevant write calls and flags cross-surface coverage as an open area. `OFF` [Controls](https://learn.chatgpt.com/docs/dots/controls), [Enterprise trust and coverage](https://learn.chatgpt.com/docs/enterprise/dots-security).

Member Pause stops the main task and directs the owner to check delegated work and schedules separately. Admin pause prevents new Dot work, including its own future scheduled runs, in the enterprise security guide. Existing Work/Codex tasks and independent schedules still require review. Access revoke, deleting Dot context, deleting external copies and undoing completed effects are separate operations. Eligible admin audit and the Compliance API support inspection. Reported timing is not a stop guarantee. `OFF` [Member control](https://learn.chatgpt.com/docs/dots/controls#stop-work), [Admin offboarding](https://learn.chatgpt.com/docs/enterprise/dots-security).

## 12. Technical architecture

OpenAI documents shared Work cloud infrastructure and the per-execution policy boundary, plus the behavioral controls on assigned work. The arrows represent a conceptual trace. The actual storage, queues and service graph remain private.

```mermaid
flowchart LR
  Channel["ChatGPT / Slack / Teams / eligible texting"] --> Dot["Personal Dot conversation"]
  Dot --> Context["Task context / selected recall / Dot notes"]
  Dot --> Work["Assigned work and saved triggers"]
  Work --> Browser["Dot cloud computer and browser"]
  Work --> Child["Independent Work or Codex task"]
  Work --> Apps["Connected account and plugin action"]
  Apps --> Review["Applicable review and service checks"]
  Child --> Environment["Original authorized local or cloud environment"]
  Browser --> Custody["Inspect / take over / return"]
  Work --> Activity["Activity / decisions / results"]
```

`OFF` [Enterprise architecture boundaries](https://learn.chatgpt.com/docs/enterprise/dots-security), [System card appendix](https://deploymentsafety.openai.com/gpt-6-astra/sec:appendix-210154).

## 13. Strengths, weaknesses and limitations

- **Inspectable coordination.** Independent thread links and browser custody give the owner useful intervention paths. A terminal child state leaves separate questions about delivery, outcome verification and whether the parent still has work. [Task guide](https://learn.chatgpt.com/docs/dots/tasks-and-memory).
- **Scope drift has primary evidence.** OpenAI's Dots-harness chained-task exercise flagged moderate scope issues in 8.6% of samples with five intervening tasks and 19.7% with ten. Its scope-change exercise passed 45/49 episodes, including all 17 explicit permission-change cases. Four flagged cases involved ambiguous boundaries. Those are vendor test results under specific conditions. A production incident rate is unknown. [Chained-task evaluation](https://deploymentsafety.openai.com/gpt-6-astra/maintaining-boundaries-across-chained-tasks), [Scope-change evaluation](https://deploymentsafety.openai.com/gpt-6-astra/adapting-to-changing-scope-and-permissions).
- **Memory correction and revocation cost.** Changing a preference and removing data are different experiences. A user lacks item-level controls for Dot notes and may need to inspect several storage surfaces to remove copies. [Privacy FAQ](https://help.openai.com/en/articles/20001529).
- **Live evidence boundary.** The supplied account verified onboarding, profile/composer, a public browse, and browser custody. Live real connector writes, voice calls, mobile and team channels, scheduling, reset and admin offboarding were outside the walkthrough. [Signed-in evidence](../../chatgpt-dots-product-and-technical-spec.md#live-product-walkthrough).

## 14. Lessons for AVEN

Build from the [current AVEN capability inventory](../aven/existing-capability-inventory.md). AVEN has Companion, the responsibility ledger, an Inbox, scoped memory, evaluated effect approvals and a bounded computer profile.

**AVEN status.** Each row tracks the full acceptance case. The [AVEN gap register](../aven/agent-capability-gap-analysis.md#46-build-status-by-gap) records implemented parts, their limits and supporting evidence.

| AVEN status | Existing AVEN surface | Acceptance scenario derived from Dots |
| --- | ---|---|
| Pending · GAP-03, GAP-14 | Companion → Responsibilities | Native review records the authorized sources, audience, notification condition and outcome criteria. A lost response recovers the original responsibility and draft at the same workspace. |
| Pending · GAP-24, GAP-25, GAP-27 | Inbox, owner cuts and artifacts | Reopen from an alert to the exact decision, stale decision explanation or artifact version. Show child completion, result verification and notification delivery independently. |
| Pending · GAP-11, GAP-13, GAP-46 | Occurrence and discovery | Qualify explicit scheduling on the current occurrence owner. Run discovery with read-only grants, propose one source-linked private offer after dedupe, and measure relevance and noise before unattended promotion. |
| Pending · GAP-01, GAP-15, GAP-23 | Effect review and receipts | A changed audience, scope or content invalidates old consent. A stale channel link opens an authorized review only. A paused parent, disabled schedule and stopped child each report the corresponding effect and outstanding work. |
| Pending · GAP-06, GAP-07, GAP-08 | Computer supervision | An eligible UI takeover must visibly transfer the session and block agent actions until explicit return. Expired sign-in or unreachable host yields a scoped recovery state and preserves the task. |
| Pending · GAP-09, GAP-53 | Governed memory | A per-item correction or deletion removes stale recall at the appropriate scope. Source revocation ends new reads and identifies which stored copies still need action. |

## Sources

- [Supplied November 20 walkthrough with F01–F24](../../chatgpt-dots-product-and-technical-spec.md).
- [Launch announcement and specialist preview](https://openai.com/index/introducing-dots/), [ChatGPT Learn documentation](https://learn.chatgpt.com/docs/dots), [Current setup](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot).
- [Privacy FAQ](https://help.openai.com/en/articles/20001529), [Enterprise security](https://learn.chatgpt.com/docs/enterprise/dots-security), [System card Dots appendix](https://deploymentsafety.openai.com/gpt-6-astra/sec:appendix-210154).
- [Release history](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [AIMultiple independent study](https://aimultiple.com/always-on-agents).
