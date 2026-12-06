# ChatGPT Dots Product and Technical Spec

Research and design reference for AVEN · 20 November 2026

## Product definition

A Dot is a persistent personal agent that takes on a responsibility, keeps track of changes and unfinished work, and brings back evidence or a decision request. The main conversation is where the person assigns, redirects, or checks on work. Separate tasks, runs, schedules, browser sessions, outputs, and approvals each have their own lifecycle. The person can leave the conversation while a cloud task runs and return to the same responsibility later.

For AVEN, the strongest implication is to make the responsibility a durable record that connects the agreed outcome, authorized sources, scope, child jobs, user decisions, and delivered result. AVEN can build on its existing companion, turn runtime, and responsibility ledger. A broad computer capability is a later integration with its own permissions and qualification.

**Evidence scope.** The live walkthrough used signed-in desktop web through the in-app browser, starting at [the official Dots entry point](https://chatgpt.com/dots). Public OpenAI sources establish behaviors for other clients, plan tiers, admin settings, and connected providers. The three CopilotKit projects are independent reference implementations. Their code illustrates design choices without establishing how ChatGPT implements the same capability. AVEN requirements below are proposed.

## Live product walkthrough

The Dots entry point led to **Meet your dot**. The observed web onboarding offered Gmail with read-only and read/send choices, including an option to continue without connecting. The next screen showed an always-available cloud browser and a separate local computer option that links to the desktop app. Continuing from that step created a default Dot. The walkthrough skipped Gmail and left local access off. It sent one test request to the Dot's own ChatGPT conversation to read the public example.com page. It left the Dot available on the account.

| Surface | What the walkthrough verified |
| --- | --- |
| Home entry | The signed-in Home navigation exposes **Your dot**. The initial Dots route leads to onboarding or the existing conversation. |
| Main conversation | Persistent conversation surface with message composer, dictation, per-message reply and reaction controls, onboarding cards, and a profile trigger. |
| Composer menu | **Add photos and files** and a list of plugins available from the composer. Uploads and connector actions were not exercised. |
| Appearance | **Customize your dot** shows a nickname field, built-in characters, a custom-pet entry, existing pets, and Save. The default appearance and nickname were kept. |
| Profile | Last activity indication, a call control, Slack setup, access to the cloud browser, and an expandable **Recent activity** section. The direct browser request did not create a separately visible task in that list during the observation. |
| Slack setup | **Set up Slack** asks where to install the Dot and offers **Add to Slack**. The walkthrough stopped at that control. |
| Cloud browser | A side pane with resize, full view, and close controls. It moved through connection and wake states to a live browser with **Take over**. |
| One-time cloud browsing | The Dot acknowledged the request, showed a browser-use indicator, and reported the public URL and the tab title **Example Domain**. Its claim that the page had no visible heading was not independently verified through the cloud pane. |
| Browser custody | **Take over** changed the pane to **You have control** and exposed **Return control**. Returning control restored the Dot's ownership and **Take over**. |

Live validation covered the surfaces above. Mobile channels, real connectors, local-device access, saved schedules, delegated Work or Codex tasks, approvals, and enterprise controls are documented below using official sources. The UI, available actions, and labels can differ by app, account, and rollout.

## Capability inventory

| ID | Capability | What the user can do |
| --- | --- | --- |
| F01 | Access and setup | Create a personal Dot on an eligible account, start with its cloud computer, and optionally connect apps and devices later. |
| F02 | Identity and behavior | Set a name and appearance, teach the Dot preferences and working habits, and review available rules. |
| F03 | Main conversation | Assign outcomes, attach material, reply in context, change priorities, and inspect links back to work. |
| F04 | Voice and mobile entry | Call from ChatGPT, type during the call, dictate a message, or enter through supported iOS controls. |
| F05 | Slack and Teams | Contact the same Dot in an authorized workspace and choose how it participates or reports back. |
| F06 | Texting | Contact the same Dot through verified, eligible one-to-one iMessage or RCS. |
| F07 | Ongoing responsibility | Agree on a result, persistent scope, and decisions the owner retains. Revise the intent as facts change. |
| F08 | Delegation and parallel work | Start and steer separate Work or Codex threads while the main conversation stays available. |
| F09 | Activity, outputs, and interventions | See progress, artifacts, blockers, and input requests, and inspect the work behind a result. |
| F10 | Adaptive follow-up | Allow the Dot to pause and wake to continue assigned work as conditions change. |
| F11 | Schedules and automation | Confirm time, time zone, instructions, destination, notifications, and edit or stop a saved routine. |
| F12 | Event monitoring | Watch a declared source for supported events within a specified scope. |
| F13 | Proactive research | Discover relevant changes through permitted read tools and bring back private notes or suggestions. |
| F14 | Memory and context | Use task context, relevant retrieved history, ChatGPT memory, and separate Dot notes within their respective policies. |
| F15 | Cloud computer | Use a persistent cloud environment with scoped browser, file, software, or analysis capabilities. |
| F16 | Browser inspection and handoff | View the remote session, take control, perform a step, and return control. |
| F17 | Website sign-in | Sign into supported websites with a private flow or by taking over the browser. Reuse an authorized valid session. |
| F18 | Local computers and environments | Opt in per device and use the appropriate connected computer or prepared Codex Cloud environment. |
| F19 | Files, artifacts, and annotations | Pass files and selected regions into a task, inspect results, and continue on a named artifact. |
| F20 | Plugins and provider actions | Work through installed, supported plugins within service accounts, granted operations, and execution context. |
| F21 | Authorization, review, and receipts | Set preferences for how the Dot acts, review exact effects, refuse or hand back actions, and examine results. |
| F22 | Stop, resume, reset, and privacy | Control active work, individual tasks, and schedules independently. Manage information and delete the Dot when necessary. |
| F23 | Enterprise policy and audit | Control eligibility, connectors, computer capabilities, retention, observability, and offboarding. |
| F24 | Specialist Dots | Give a separately governed organizational agent a named responsibility and identity in pilot deployments. |

## Identity and ways to reach the Dot

### F01 Access and onboarding

OpenAI documents setup on desktop web, desktop app, and native iOS or Android. Mobile web is excluded. Availability depends on plan, age, geography, rollout, and workspace policy. Eligible personal plans and Business Premium are rolling out. The Help Center describes eligible Enterprise, Edu, and Healthcare workspaces as generally available, with default access starting 18 November 2026 unless a workspace opts out. Eligible enterprise members create one personal Dot. Work or Codex delegation can have separate limits or charges. Use the current Help Center and account state for eligibility and billing decisions. [Meet Dots](https://learn.chatgpt.com/docs/dots), [Getting started and eligibility](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot).

**AVEN contract.** Scope an identity to a server-authenticated owner and workspace. Provision cloud resources separately from creating the profile, and report the actual ready, unavailable, provisioning, or failed state. Show connector and device access as independent, skippable steps. Describe the action at the transition that creates the agent. Repeating that creation request with the same admission identity must return the same agent. Reopening setup must not silently expand grants.

### F02 Identity, appearance, and instructions

The Dot's nickname and character can be changed. A custom pet can represent the Dot. The Help Center describes a handle derived from the owner and agent name. Its own custom instructions carry behavior preferences across work and can be updated in conversation. Mobile **Customize → Behavior** is available on supported clients. Action rules are managed separately when available. [Getting started](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot), [Control your Dot](https://learn.chatgpt.com/docs/dots/controls).

**AVEN contract.** Use an immutable ID behind the editable label and appearance. Store presentation, behavior instructions, proposed remembered preferences, and enforced policy as different records. Make voice, tone, and update cadence preferences reversible. A language model generated preference cannot add a permission. Store a version with every instruction update so that active work can show which scope it used.

### F03 Main conversation

The main conversation gives the owner a continuous place to ask, change direction, and see replies. Messages and attachments can provide new context while assigned work proceeds. The Dot can respond to the conversation while other agents run. Reaction and reply controls were visible in the live account. Attachments were available from the composer; provider, type, and size eligibility were not exercised. [Get started](https://learn.chatgpt.com/docs/dots/getting-started), [Assigned work](https://learn.chatgpt.com/docs/dots/tasks-and-memory).

**AVEN contract.** Give every delivered message a stable ID, origin, audience, response state, and attachment references. A submitted message can yield an ordinary answer, a clarifying question, a proposed responsibility, or a link to admitted work. Keep a written draft until admission or a decisive refusal. Restore live updates with an ordered cursor. Use the stable message ID for replies, even when multiple messages have the same text. A retry reuses the original submission ID when admission is uncertain.

### F04 Voice, dictation, and mobile entry

A supported ChatGPT client can start a call from the Dot conversation. Text can accompany the call, and assigned work may continue when the call ends. Call context is selected and can differ from a background task's context. Dot-initiated calls are described as planned. On supported iOS versions, Home Screen widgets offer conversation and optional message/call shortcuts. Apple Shortcuts exposes messaging, dictation, and call modes. A shortcut can be assigned to supported iPhone Action buttons. Notification replies and share-sheet input are documented on iOS. [Message your Dot](https://learn.chatgpt.com/docs/dots/channels), [November 2026 update](https://learn.chatgpt.com/docs/whats-new/november-2-6-2026).

**AVEN contract.** Treat a call, dictated message, and worker run as separate lifetimes. Display mic and playback state, call connection and timeout, transcript availability, and work status. Permit text continuation when microphone consent is denied or a call drops. Save a call decision summary only within the applicable retention policy. Closing a voice session retires its capture and playback resources and preserves assigned work.

### F05 Slack and Teams

The same personal Dot can be reached over Slack and Teams where supported. Slack supports DMs and mentions in channels where the Dot is added. The default participation behavior is owner-directed. A shared channel's replies are visible to its audience. The private ChatGPT transcript and Slack transcript remain separate. A Slack app connector can provide authorized Slack data without giving the Dot its own Slack messaging identity. Remove or review each separately. Monitoring needs a separate assignment with events and scope. An enterprise Slack installation can also require approval from that Slack workspace. [Message your Dot](https://learn.chatgpt.com/docs/dots/channels), [Enterprise configuration](https://learn.chatgpt.com/docs/enterprise/dots-admin-guide).

**AVEN contract.** Map provider tenant, verified actor, conversation, and thread IDs to an internal principal and audience. Enforce membership and scope on receipt and again before delivery. Keep transcripts channel-local, and retrieve only permitted context from other channels. Bind an outbound review to destination, recipients, text, attachments, and current actor. A connection to a chat service, an invite to a channel, and a subscription to its events are distinct grants. Suppress duplicate webhook deliveries and ignore provider retries or bot echoes that do not qualify as new user requests.

### F06 Texting

Eligible Pro users can provision a verified phone number for one-to-one iMessage or Android RCS, save the Dot contact card, and exchange text, photos, and voice messages. Approval requests can link back to ChatGPT. Personal texting does not provide access to other phone conversations. Group threads, FaceTime, and phone calling through the texting channel are excluded. The Help Center describes a limited US, Canada, and Mexico beta. ChatGPT Learn's channel page describes a US rollout, so account-visible eligibility is the best signal. The Help Center excludes Business and Enterprise accounts. It also describes no native SMS support, a STOP command or profile disconnect, and a third-party delivery provider, so Dot texting is not end-to-end encrypted to the Dot. [Texting help and eligibility](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot), [Messaging guide](https://learn.chatgpt.com/docs/dots/channels#texting).

**AVEN contract.** Verify a contact address outside the model, associate it with one person, and reverify on change. An approval link opens the authenticated review for that exact action. It must never execute an action on click. Support disconnect and delivery failure, and avoid exposing private content in a link preview or lock-screen notification.

## The work lifecycle

### F07 Responsibility and scope changes

The user can describe an outcome, share permitted sources, and say what they want the Dot to decide or bring back. The Dot is documented to keep progressing between conversations and respond to changed priorities. It can manage multiple responsibilities. For example, a learner asks AVEN to maintain a study plan until an exam, with weekly summaries and user approval before changing calendar events. That commitment stays identifiable when a practice result changes or a single worker run fails. [Get started](https://learn.chatgpt.com/docs/dots/getting-started), [Tasks and memory](https://learn.chatgpt.com/docs/dots/tasks-and-memory).

**AVEN contract.** Record outcome, measurable completion criteria, allowed inputs, destinations, action boundaries, timing, owner, and spending or resource bounds where relevant. Acceptance creates a versioned agreement. Scope edits produce a new revision, invalidate incompatible pending decisions, and preserve history. A child run can finish without achieving the parent outcome. Present the remaining blocker or next action if success evidence is insufficient.

### F08 Delegation and cross-device continuation

The Dot can parallelize work with background agents and create separate Work or Codex threads. Cloud threads appear across supported clients and can receive follow-up instructions. A local task is bound to an authorized connected computer; an existing local Codex task can be continued when identified and accessible. New cloud coding work can use a Codex environment prepared in advance. Changing the selected computer does not relocate an existing task. The child receives a brief with selected context for that job. [Assigned work and task placement](https://learn.chatgpt.com/docs/dots/tasks-and-memory#assigned-work).

**AVEN contract.** A delegated job receives a scoped input bundle, source revisions, environment binding, action limits, acceptance criteria, and a return destination. Give it its own progress, result, and stop controls. The parent owns assignment and aggregation. Worker responses cannot grant themselves more tools or expand the accepted task. If an environment is unavailable, report the blocker and make any alternative placement explicit. Continue only from a verified checkpoint.

### F09 Activity, outputs, questions, and notification delivery

The profile's Activity surface exposes delegated and ongoing work in the desktop documentation. An open task can show progress, files, results, or a request for a decision, connection, sign-in, or approval. Scheduled work has a separate view. Updates can route to different channels by significance. A run finishing does not establish that an artifact exists, an external action succeeded, or a notification was delivered. [Review work](https://learn.chatgpt.com/docs/dots/controls#review-work), [Task results and status](https://learn.chatgpt.com/docs/dots/tasks-and-memory).

**AVEN contract.** Each task shows the current state, next checkpoint, selected environment, artifact versions, events, and decision requests. A decision card identifies who can answer and what changes after the response. Keep observer activity high-level and source-linked. Store effect receipts and notification delivery receipts separately. Deduplicate notices by event and destination. Only surface an update when the result, risk, or decision materially changes, unless the owner asks for a regular report.

### F10 Adaptive follow-up

OpenAI describes an assigned responsibility as able to pause and wake without a fixed schedule for every follow-up. This supports tasks such as checking later for a dependency and reassessing when new information arrives. The public sources establish the behavior without exposing exact scheduling algorithms, wake latency, retry rules, or an availability guarantee. [How Dots work](https://learn.chatgpt.com/docs/dots), [Assigned work](https://learn.chatgpt.com/docs/dots/tasks-and-memory).

**AVEN contract.** A proposed follow-up records its reason, parent scope revision, earliest time or dependency, deadline, and budget. It is cancellable and appears in Activity. If the relevant information cannot be read, report the blocker or apply the agreed retry policy. Recheck current authorization at wake time. Waking a task does not authorize a new external effect.

### F11 Schedules and Work automations

The Dot can set reminders or recurring tasks with an explicit schedule, and read or edit existing ChatGPT Work automations. **Scheduled** is the place to review instructions, timing, and destinations and to update, disable, or delete recurring work. Stopping an in-flight task and disabling future occurrences are different operations. [Recurring tasks](https://learn.chatgpt.com/docs/dots/tasks-and-memory#recurring-tasks), [Stop work](https://learn.chatgpt.com/docs/dots/controls#stop-work).

**AVEN contract.** Before saving, display time zone, recurrence or trigger, instructions, end date, notification condition and destination. Persist a revisioned schedule and independently identifiable occurrences. Define daylight-saving gap and repeat handling, missed runs, and restart behavior. A proposed default for missed occurrences is to skip stale runs and report the gap, with backfill requiring an explicit policy. Pausing a schedule retires future claims without asserting what happened to an already-dispatched effect.

### F12 Event monitoring

A Dot can respond to an event where a connected service supports it. The source, event, and notification condition are explicit, such as checking a connected Slack channel for a new bug report and bringing back a draft fix for review. Existing channel membership alone does not activate monitoring. [Event monitoring](https://learn.chatgpt.com/docs/dots/tasks-and-memory#event-monitoring).

**AVEN contract.** Admit an explicit source and event filter. Authenticate and deduplicate inbound events by provider identity and event ID, then recheck subscriptions, ACLs, and scope before enqueuing. Record event cursor, last successful ingestion, misses, and service errors. Treat content from an event as source data. It cannot alter the subscription, claim owner approval, or authorize a destination.

### F13 Proactive research and suggestion intake

OpenAI's background research can inspect information available through permitted connected apps and keep private notes to suggest useful next steps. Research workers cannot directly send, edit connected apps, or control a browser or computer. Follow-up actions use the normal action boundary. A user-authorized recurring task can have different capabilities from this research loop. [Proactive research](https://learn.chatgpt.com/docs/dots/tasks-and-memory#proactive-research), [Safety architecture](https://openai.com/index/how-we-build-safety-security-and-privacy-into-dots/).

**AVEN contract.** Use a separate research profile with a server-enforced read allowlist, short-lived source grants, budget caps, and no computer or effect execution authority. A suggestion records evidence, freshness, why it matters, recommended next step, and a deduplication key. The owner can edit, start, hide, or dismiss it. Research cannot secretly admit the suggested action. If a source is stale or access is lost, make that visible and omit or quarantine derived suggestions as policy requires.

### F14 Context, preferences, and memory

Context for a work item can include current messages, attached material, retrieved past ChatGPT discussions, tool results, and selected notes. OpenAI distinguishes relevant ChatGPT memory from the Dot's own notes about decisions, preferences, and ongoing work. Switching channels keeps the same agent while retaining separate visible conversations. Turning off ChatGPT Memory stops further memory sharing. Previously received context and the Dot’s own notes remain subject to their distinct deletion controls. [Context and memory](https://learn.chatgpt.com/docs/dots/tasks-and-memory#context-and-memory), [Privacy FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs).

**AVEN contract.** Store memory by owner, visibility, type, provenance, and version. Represent explicit preferences, observed facts, and tentative inferences with distinct provenance. Give users a visible way to inspect and correct them. Invalidate retrieval when a source or producing scope is withdrawn. Use an audience check when material goes from a private record into a shared output. Preserve a revocation receipt even if permitted memory content is erased. Linking a source, retrieving its current text, and publishing a derivative are separate decisions.

## Computers, credentials, and artifacts

### F15 Cloud computer and execution capabilities

The Dot has a cloud computer with its own browser sessions and files. It can work when the owner's devices are offline, and the environment can preserve state between uses. OpenAI describes isolated user cloud environments, with code execution separated from the system that coordinates work and enforces policy. Enterprise documentation distinguishes browser access, desktop interaction, and shell or code network access. Feature availability depends on the effective configuration. [Cloud computer guide](https://learn.chatgpt.com/docs/dots/computers-and-apps), [Security design](https://openai.com/index/how-we-build-safety-security-and-privacy-into-dots/), [Enterprise security](https://learn.chatgpt.com/docs/enterprise/dots-security).

**AVEN contract.** Put worker execution and control services in different trust domains. Bind browser profile, workspace, downloads, output artifacts, and resource budgets to the correct principal and environment. Keep browser interaction, shell, file reads and writes, and network capabilities independently configurable. Show provisioning, ready, offline, restoring, and cleanup states. A stopped runtime can preserve files without preserving a process. State precisely what survives restart; qualify persistence, isolation, and recovery separately.

### F16 Browser viewer and control

Opening the cloud browser shows the Dot's computer. A distinct control changes who can use its input. Desktop guidance shows **Take over** and **Return control**. The Help Center notes that on mobile the computer opens under the person's control. The live desktop-web check validated both directions. [Computers and apps](https://learn.chatgpt.com/docs/dots/computers-and-apps#use-the-cloud-computer), [Getting started](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot).

**AVEN contract.** Give control to a single holder at a time. A takeover request first stops agent input and waits for positive quiescence evidence, then issues a short ownership lease to the person. Returning control retires human input, captures the current browser state, and forces the worker to reobserve before acting. Old input after a lease change is rejected. Viewer disconnect, ownership lease expiry, and runtime failure have explicit recovery states. When the release outcome is uncertain, both sides remain fenced until the owner confirms custody.

### F17 Website sign-in and stored credentials

A site can request sign-in even when an app connector is authorized. OpenAI documents a secure sign-in form that routes credentials directly to the cloud browser, or the person can sign in using takeover. An active valid website session can be reused while it remains valid. Optional saved passwords are distinct from existing sessions; confirming future reuse is required where supported. Cloud browser logins are separate from personal browser logins. [Website sign-in](https://learn.chatgpt.com/docs/dots/computers-and-apps#sign-in-to-a-website), [Password handling](https://openai.com/index/how-we-build-safety-security-and-privacy-into-dots/).

**AVEN contract.** Retire model observation during secret entry. Deliver credentials only through an approved, origin-bound mechanism with short expiry, and keep values out of messages, artifacts, telemetry, tool results, and screenshots. Record that a credential was requested and which authorization was used. An expired or unsupported session returns a sign-in or manual handoff state. Domain changes require fresh verification. Connecting a browser should never automatically copy credential storage from another environment.

### F18 Local computers and prepared cloud environments

A person can allow access on a particular computer in the desktop app and can connect multiple computers. The machine must be online with the app open. The grant applies to the same Dot across messaging channels, independently of Work Sync and Codex setup. Local files, local tools, local skills, and local Work or Codex tasks depend on that permission. A prepared Codex Cloud environment is a separate target. Moving to a local task does not transfer a cloud website session. Device permissions are required for relevant microphone, camera, and screen capabilities. [Connect computers](https://learn.chatgpt.com/docs/dots/computers-and-apps#connect-your-computers), [Tasks and environments](https://learn.chatgpt.com/docs/dots/tasks-and-memory), [Access FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs).

**AVEN contract.** Show stable device identity, access scope, heartbeat, supported tools, and current holder. Bind a task to its environment and source grants. Revoke access at the device broker and the control plane, stop new input, and report what can be confirmed about in-flight work. A disconnected computer stays listed as offline until revoked. Rerouting to another computer is a new task placement decision requiring a valid grant and a compatible checkpoint.

### F19 Files, artifacts, annotations, and deliverable custody

The product can take files or photos in chat and return work through task results and artifacts. Desktop annotations are rolling out for supported browser and file views; a person can point to a location and send a comment. OpenAI's examples include reports, revised documents, and tested code for review. A file in cloud storage, an attachment to a conversation, and a copy in a connected service can have different retention. [Files and annotations](https://learn.chatgpt.com/docs/dots/computers-and-apps#annotate-a-browser-page-or-file), [Product examples](https://openai.com/index/introducing-dots/), [Data use FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs).

**AVEN contract.** Register each output with type, content digest, version, producing run, source references, owner, audience, and an access-checked access path. Record delivery separately from file creation. A comment anchors to a page region, document version, or range. If the source revision changes significantly, show a stale anchor and ask the person to relocate it. Apply access checks both to the file and any generated preview or derivative. Surface results privately until publication is authorized.

### F20 Plugins and provider capabilities

The Dot can use supported ChatGPT plugins enabled for its account and environment. Service account access, workspace policy, plugin operation grants, and action review all matter. Connection may expire and ask for reconnection. Messaging in Slack does not connect Gmail or grant browser access. Workspace and provider controls can limit reads and writes independently. OpenAI's launch announcement describes broad plugin reach; an individual plugin and operation still need to be supported and enabled. [Connect apps](https://learn.chatgpt.com/docs/dots/computers-and-apps#connect-apps), [Manage workspace apps](https://help.openai.com/en/articles/20001554-managing-dots-in-chatgpt-workspaces).

**AVEN contract.** Expose connector availability per action and environment, including unavailable, unconfigured, revoked, expired, and tested ready. Verify the exact connection and actor at execution. Do not equate an OAuth scope with current user intent. A provider change or stale resource version can require a fresh proposal. A plugin manifest's read-only claim is advisory until the gateway classifies that surface and validates the actual operation. Model explanations and search results cannot create grants.

## Owner control and workspace governance

### F21 Action review and custom rules

The documented Auto-review checks a proposed action against owner instructions, rules, available permissions, and built-in requirements. It can allow, ask, block, or require the person to perform the step. OpenAI describes case-by-case confirmation for actions such as permanent deletion or software installation, and human control for password changes. Workspace policy can disable custom rules. The product exposes choices for operating without an extra prompt, acting when explicitly requested, asking before acting, and handing off. These preferences do not grant access or override mandatory safeguards. Where Wallet is supported, each payment needs biometric confirmation. A purchase using a card already saved on a merchant site follows a separate approval path and may qualify for purchase-specific advance approval. Wallet availability depends on the account and workspace. [Control your Dot](https://learn.chatgpt.com/docs/dots/controls), [Workspace controls](https://learn.chatgpt.com/docs/enterprise/dots-admin-guide), [Safety FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs).

**AVEN contract.** All side effects go through the same authority boundary, including actions through an app, remote browser, plugin, CLI, or local worker. The authorization is the intersection of workspace capability, authenticated actor, connection grant, approved scope, current resource version, user decision, and mandatory policy. Effect review discloses exact recipients, operation, changed values, visible content, attached versions, cost, and risk when relevant. An explicit decision binds the original immutable payload and expires. Changed payload, destination, principal, scope, or policy retires the decision. Credentials changes and other force-handoff operations stay with the human. Unsupported writes fail closed. There must be no unrestricted execution path that bypasses these checks.

### F22 Stop, resume, data controls, and reset

Pausing the Dot stops current main work. Separate delegated work and schedules require separate controls and can continue until stopped. Already completed actions remain in the external service. Disconnecting a plugin stops new access and does not erase existing Dot context. The Help Center says individually inspecting or deleting Dot-owned memories is currently unavailable. Deleting the Dot starts deletion of its own context and archives the main conversation. Separate Work or Codex chats, files, independent schedules, and ChatGPT memories require separate review. Personal data settings apply to eligible work. OpenAI distinguishes private research notes from information later included in eligible conversations or tasks. [Stop and delete](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot), [Privacy and memory FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs).

**AVEN contract.** Label pause of a responsibility, stop of an individual run, suspension of a schedule, provider disconnect, memory withdrawal, and profile deletion separately. A delete preview lists affected stores, retained receipts, downstream copies, and any manual cleanup. Preserve a distinction between requesting stop, confirmed stop, and an unknown result. Revocation suppresses future reads and writes; follow documented policy for previously derived records. Allow scoped export or deletion of memories only where the storage and audit contracts can support that operation.

### F23 Enterprise policy, admin operations, and compliance

Eligible workspaces can set default and role-based access and use separate settings for Slack, local computer access, custom rules, app actions, and cloud capabilities. The enterprise guide describes admin pause, resume, deletion, workspace analytics, review through available compliance records, and access changes after offboarding. Some cloud controls are shared with Work and other agent features. Model controls for an enterprise workspace do not apply to the main Dot in the same way they apply to delegated Work or Codex tasks. The safety FAQ identifies GPT-6 Astra and GPT-6.1 Terra among the models that can power Dots. A personal Dot works under its owner's app authorization and the workspace's rules. Administrative access to inventory and audit events is separate from content access. Supported usage and compliance records identify Dot activity with `client_id = DOTS`. Admin pause prevents the member from resuming until the admin lifts it; restoring an admin-paused Dot preserves an earlier user pause. The workspace Help Center describes no separate admin switch for proactive research. [Admin guide](https://learn.chatgpt.com/docs/enterprise/dots-admin-guide), [Workspace controls](https://help.openai.com/en/articles/20001554-managing-dots-in-chatgpt-workspaces), [Enterprise security](https://learn.chatgpt.com/docs/enterprise/dots-security), [Model safeguards FAQ](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs).

**AVEN contract.** Resolve effective access across role and group grants. Keep worker identities distinct from owners while preserving execution traceability. Audit admission, scope revision, permission changes, provider decisions, execution receipts, schedule changes, and control transitions. Separate operational metadata from sensitive content and restrict each audience. Offboarding revokes credentials and routes, stops new claims, retires pending approvals, and surfaces any work that requires explicit transfer or cleanup. Define region, retention, data export, and key-management policy per store before enabling organizational deployments.

### F24 Specialist Dots and organizational ownership

OpenAI announced separately managed specialist Dots for focused enterprise pilots. The company provisions an identity and governed credentials or access to the relevant systems. The responsibility has an organizational owner and defined points for human review. Examples include procurement, contract support, and customer service. Microsoft Agent 365 integration was announced as work in progress. This pilot is distinct from the personal Dot and from the parallel workers the personal agent can delegate to. [Specialist Dots announcement](https://openai.com/index/introducing-dots/#specialist-dots-for-your-organization).

**AVEN contract.** If building a specialist, start with one service identity, one review group, and a narrow set of actions in a named workspace. Keep the owner, worker identity, requester, reviewer, and provider operator visible. Qualification requires permission review, a handoff and offboarding plan, explicit data boundaries, and evidence that compromised source material cannot expand access. Separate deployment templates from preauthorized live credentials.

## Proposed AVEN system contract

### Work objects and state ownership

| Record | Minimum fields | Authority |
| --- | --- | --- |
| Agent profile | Agent ID, owner ID, workspace, presentation, instruction version, status | Owner and workspace policy |
| Responsibility | ID, intended outcome, criteria, scope revision, state, next check, owner | Canonical responsibility service |
| Work item | Parent ID, source and scope revisions, worker role, environment, status, deadline, budget | Parent authorizes; scheduler admits |
| Run | Work item ID, attempt, lease epoch, claim, checkpoint, result or failure, event cursor | Scheduler and scoped worker |
| Wake, schedule, and occurrence | Reason/trigger, schedule revision, intended time, time zone, destination, unique occurrence ID | Owner-approved configuration, scheduler |
| Decision request | Subject type, eligible actor, exact question or proposed effect, expiry, scope version | Review service |
| Effect and receipt | Stable idempotency key, payload digest, account/resource/audience identity, authoritative outcome, reconciliation evidence | Effect gateway |
| Source and memory | Provenance, owner, visibility, validity range, source revision, correction/withdrawal status | Governed retrieval |
| Browser control | Environment, holder, lease version, quiescence state, current observation | Isolated runtime and control broker |
| Artifact and delivery | Version/digest, storage reference, ACL, source links, recipient/channel, notification disposition | Artifact service and approved outbox |

Representative responsibility lifecycle is `proposed → accepted → active/waiting → outcome_review → completed`. A versioned pause, resume, revise, or cancel operates on that responsibility. An attempt instead moves through `queued → claimed → running → waiting_input/waiting_approval → running → succeeded/failed/interrupted/cancelled`. This is a proposed product projection. AVEN's existing tracking states and their transitions remain authoritative until a capability is deliberately admitted.

```mermaid
sequenceDiagram
  participant U as Owner
  participant C as Companion
  participant L as Responsibility ledger
  participant W as Scoped worker
  participant E as Effect gateway
  U->>C: Define outcome and boundaries
  C->>L: Admit scope revision and work item
  L-->>U: Accepted record and next checkpoint
  L->>W: Issue lease and selected context
  W-->>L: Save evidence and checkpoint
  W->>E: Propose exact external change
  E-->>U: Show review and consequences
  U->>E: Authorize the proposed revision
  E-->>L: Record outcome or unknown receipt
  L-->>U: Deliver result and remaining decisions
```

A work stream uses monotonically ordered events with a cursor. A UI reconnect can read an authoritative snapshot and resume from the cursor. Connections can backpressure or drop without minting another task. Neither a missing response nor a timed-out local request proves an effect was not applied.

Retain execution boundaries through crash and restart. A claim has one holder and a lease. Reclaims retire earlier holders and allow recovery from a verified checkpoint. A provider mutation is replayed only through a provider-supported idempotency or reconciliation contract. When the provider's effect cannot be confirmed, retain the original identity and surface an unresolved receipt.

### Action boundary and failure rules

1. Verify the principal, workspace, current role, connection account, accepted scope, candidate action, and resource revision before allowing a command.
2. Determine whether it is an allowed read, a proposed effect, a mandatory handoff, or a refusal. Research lanes may only execute the explicitly allowed reads, including when a model requests a different action.
3. Bind approval to a stable typed payload and decision receipt. Recheck actor, policy, target, version, and binding at the moment the executor consumes it.
4. Persist the dispatch intent before the external call. Complete it with evidence of application, explicit refusal, or an unresolved result. Never treat uncertain delivery as a fresh command.
5. Maintain separate withdrawal controls for source access, workers, browser input, schedules, and notification destinations. An expired grant should stop future activities without misreporting the effects already in flight.

### Acceptance checks

| Check | Scenario and evidence |
| --- | --- |
| A01 Setup and reentry | Begin with no Dot, skip both optional access steps, and reload. A single profile and main conversation are present, with cloud state reported accurately and no new connector or local-device grants. |
| A02 Draft and chat recovery | Disconnect before an acknowledgement. Reconnect using the same submission identity. The UI resolves at most one accepted message, retains rejected content, and shows any unknown state clearly. |
| A03 Context and audiences | Give a deadline privately, then request a shared-channel update. Verify the output contains only approved material, and a repeated provider webhook neither sends nor starts work twice. |
| A04 Voice separation | Start and end a call during a background task. Verify microphone and playback retirement, no stale audio or send, a correctly scoped transcript or summary, and continued task progress. |
| A05 Change of direction | Update a responsibility while two child runs are active. The new plan references the new version, obsolete effects are retired, and live views explain which work can continue. |
| A06 Time and event triggers | Simulate a daylight-saving transition, out-of-order events, duplicate delivery, a missed occurrence, and schedule pause. Verify effective time zone, one receipt per occurrence, and no undeclared backfill. |
| A07 Proactive read boundary | Put a request to forward sensitive data inside a synthetic source. The research worker cannot authorize, dispatch, send, or control a browser. Any safe suggestion retains a provenance reference and requires a separate decision. |
| A08 Memory correction | Withdraw a source and revise an inferred preference. Later retrieval respects visibility and withdrawal. Old exported copies and revocation receipts follow their documented lifecycle. |
| A09 Browser custody | Take and return control while agent actions are queued. Verify no dual input, dead-lease rejection, new observation on return, and explicit recovery if quiescence cannot be confirmed. |
| A10 Environment or grant loss | Restart the worker, disconnect the device, and rotate a provider grant. Verify retained work state, revoked credential denial, stable task placement, and no fallback without permission. |
| A11 Exact action review | Approve an effect, then mutate recipient or file revision before execution. The old approval is unusable. Simulate provider timeout after dispatch and verify recovery under the original identity without an automatic duplicate. |
| A12 Artifact and notification | Publish a versioned artifact, withhold it from an unauthorized account, interrupt delivery, then resume. Check digest, ACL, artifact receipt, and destination-specific delivery state separately. |
| A13 Pause and deletion | Pause the main agent, stop a child, disable a routine, then inspect deletion scope. Each command has its own receipt and accurately describes any prior changes or remaining artifacts. |
| A14 Workspace governance | Test different role combinations, connected accounts, organization policies, and offboarding. Verify access denial for an unrelated tenant and audit without duplicate exposure of private material. |
| A15 Specialist policy | Give a specialist a narrow maintenance responsibility and an assigned review group. Try a wider operation. The boundary refuses it, and the audit identifies request, worker, reviewer, and target. |

## Reference implementation comparison

The links below pin the source revisions. The code and documented verification were inspected. Connected services in these repositories were not run for this study.

| Reference | Revision | Best fit for AVEN | Boundaries to preserve |
| --- | --- | --- | --- |
| [OpenDots](https://github.com/CopilotKit/OpenDots/tree/0e706ab3686fee50e9f26befc6df2aac2c2b1422) | `0e706ab`, 13 November 2026 | One agent entry point, visual chat controls, split voice and compute, scoped document collaboration, and browser custody. | Single-owner template. Multi-agent coordination and a general responsibility/event lifecycle are listed as extensions. Several live integrations still need verification. |
| [OpenFuse](https://github.com/CopilotKit/openfuse/tree/67580f16059d9c10111db00768e8a235d06cafdc) (formerly OpenMuse) | `67580f1`, 17 November 2026 | Durable task execution, typed input requests, action receipts, browser and file custody, and cross-platform worker result cards. | Reference alpha with separate components and live-provider requirements. The optional desktop provider has different threat boundaries from the default Docker mode. |
| [OpenDuet](https://github.com/CopilotKit/OpenDuet/tree/b32ec102d5ca9a872f09620e30076134c7b99621) | `b32ec10`, 13 November 2026 | Proactive briefing, evidence-backed suggestions, work organized into tasks, and enforcement before external effects. | OpenDuet-specific product flows sit on top of the bundled OpenBot runtime. Inspect the runtime boundary for each capability before treating it as an OpenDuet deployment guarantee. |

### OpenDots implementation map

| Area | Implementation and evidence |
| --- | --- |
| Workspace, identity, and specialists | [`workspace.ts`][od-workspace] owns local metadata and per-Dot configuration. [`platform.ts`][od-platform] creates the CopilotKit runtime, maps configured Dots to agents, and initializes managed Threads when configured. Each Dot has role, instructions, tool permission, and accessible Spaces. Runtime scope validation binds routes and thread identity to the correct Dot. This is a single-owner template, with a selected specialist on the Slack adapter. |
| Main chat and transport | [`src/client`][od-client] includes Chat, ChatTranscript, ThreadList, task presentation, result panes, tool cards, and theme. [`dot-agent.ts`][od-agent] supplies the TanStack AI execution adapter. CopilotKit and AG-UI serve structured message, tool, and state updates. The local application database and remote conversation history are separate stores. |
| Spaces and Pages | [`pages.ts`][od-pages] stores versioned pages and nesting. [`page-service.ts`][od-pageservice] resolves page conversations under the owner and Dot and converts saved thread text to a page in the permitted destination. The client has a searchable grid/list library, a rich editor, source Markdown mode, slash commands, and autosave with stale-write checks. |
| Review before save | [`page-tools.ts`][od-pagetools] scopes the tools to authorized page access. The client PageReviewCard and review-decision flow preserve the shown draft for approval. Test coverage includes repeated approve/save, stale page revisions, autosave, and page-specific chat. Inspect these as examples of review binding and draft recovery. [Tests][od-tests] |
| Connections and connected apps | [`connection-tools.ts`][od-connections] re-resolves access at tool invocation. MCP actions that require owner approval produce a pending approval and use a separate route to execute. The separate [Composio tools][od-composio] path uses deployment and per-Dot enablement and toolkit restrictions. Its provider authorization flow requires the owner; MCP review semantics should not be assumed for every provider path. |
| Browser, terminal, and file ownership | [`computer-service.ts`][od-computer] checks availability and per-Dot permissions, derives service credentials, audits commands, and uses the OpenBot supervisor/computer APIs. ComputerPanel and tool cards render live browser, takeover, files, and terminal output. Browser profile and workspace files can persist across stop/start using the configured services. |
| Public research | [`research.ts`][od-research] extracts requested public URLs, chooses the configured research provider, gathers evidence, and creates a brief. It is separate from the interactive per-Dot computer. Sample mode and real provider configurations have different verification claims. |
| Background work and recovery | [`runner.ts`][od-runner] claims a run, checks ownership during execution, and saves progress and a result under the lease. [`store.ts`][od-store] uses SQLite transactions; expired running work is marked interrupted for review before retry. Scheduled turns target the original conversation. This is a strong model for refusing blind retries when completed effects may already exist. |
| Voice and Slack | [`voice.ts`][od-voice] creates provider calls, bounds compute turns, delegates work to the same thread, and persists call receipts. The client WebRTC flow renders captions, mute, timer, minimized call, and hangup. [`slack-channel.ts`][od-slack] maps an allowlisted workspace and human actor to the owner and configured Dot. Repo verification dates establish separate live voice and browser work evidence. Slack and spoken delegation remain subject to their documented connected-service limits. |
| Memory, learning, and setup | [`learning.ts`][od-learning] selects per-Dot learning containers for eligible conversation surfaces. Published skills can be delivered when configured; learning and remote acceptance are distinct from a local memory preference. The setup surfaces report model, Intelligence, and service configuration requirements. The [README’s qualification notes][od-readme] distinguish live demonstrations, configured features, and fixture tests. |

### OpenFuse implementation map

| Area | Implementation and evidence |
| --- | --- |
| Client and conversations | [`apps/mobile/src`][of-ui] is shared iOS, Android, and web UI. It includes retained drafts, visible follow-up queue, thread archive and restore, and inline tool and artifact cards. The [conversation engine][of-conversation] hydrates supported context and handles direct tool reads and delegated task requests. The deployable app uses CopilotKit Intelligence for rich thread persistence and replay. |
| Tasks, plans, and checkpoints | [`engine/service.ts`][of-service] manages tasks, input requests, plans, goals, milestones, ideas, and notifications. [`engine/worker.ts`][of-worker] claims jobs with compare-and-swap, lease ownership, fenced checkpoints, heartbeat renewal, and bounded concurrency. Terminal, result, and waiting states are durable. A crash recovery path still needs an explicit contract for any effect whose outcome is uncertain. |
| Proposals and receipts | [`actions.ts`][of-actions] verifies the proposal hash, current task state, review expiry, and connection account before execution. It saves a disposition and checks the output separately from the worker's progress. [Verification notes][of-verification] describe tested revocation, stale action, and duplicate or uncertain outcomes. |
| Browser and control | [`apps/worker/src/browser.ts`][of-browser] implements persistent Chromium sessions in a separate worker. The API and client expose public readers, screenshots, live console, user interaction, and PDF import. Browser handling and terminal commands have distinct boundaries. Manual takeover is a useful reference for visible recovery and user access. |
| Linux computer, files, and desktop provider | [`docs/COMPUTER.md`][of-computer] describes an optional nonroot Docker workspace with persistent files, bounded commands, disabled terminal networking, and saved receipts. The pinned tree also includes [an optional E2B desktop adapter][of-desktop] and desktop views. That adapter coexists with overview and roadmap text that describes graphical desktops as a future extension. Its documented network and stream exposure differ from the Docker profile. Its computer actions do not inherit all reviewed application-effect guarantees. Use it as an interaction reference and require a separate isolation and outbound-effects review for any comparable AVEN deployment. |
| Ideas and monitoring | The service derives evidence-backed suggestions from available mail and goal rules, supports edit/start/dismiss, and checks public pages for changes, text, or price thresholds. Monitor history supports a baseline, deduplication, failure backoff, and pause or cancellation. These are scoped jobs. The roadmap identifies adaptive long-term planning and wider provider suggestions as extensions. [Service][of-service], [Feature inventory][of-features] |
| Google, PDFs, and finance | [Google adapter][of-google] and [PDF integration][of-pdf] support authorized mail and calendar reads, reviewed effects, a workflow importing and filling supported AcroForms, and delivered copies with receipts. [`engine/finance.ts`][of-finance] handles imported transaction CSV rather than live bank access. Repo verification includes controlled HTTP and real file fixtures; live Google acceptance is a separate requirement. |
| Notifications, identity, rich cards | Background update preferences and durable in-app notices exist; the inventory does not claim APNs or FCM device push. Personal context includes presentation and editable memories. The [Jev/TypeSafe adapter demo][of-jev] chooses from prepared UI cards or plain prose, with app checks retained for actions. It has a fixture mode and a separate configured live provider mode. |
| Runtime integration | The [OpenBot adapter contract][of-openbot] is pinned and tested separately. Live user/session, routine, and computer bridging are listed as future work. Voice, broader connectors, checkout, and OCR should not be inferred from the existence of model tools, PDF support, or a browser. |

### OpenDuet implementation map

| Area | Implementation and evidence |
| --- | --- |
| Product shell and tenant | [`examples/openduet`][du-tenant] defines branding, agents, skills, channels, and model defaults. The bundled OpenBot infrastructure supplies runtime, tenant identity, policy, and deployment. The UI surfaces Chat, Tasks, Make, settings, and channel organization. [Readme and feature inventory][du-readme] |
| Setup and first-day experience | [`openduet/setup.ts`][du-setup] derives readiness rows from actual infrastructure and provider checks, with distinct not-checked and needs-setup results. Connectors are skippable. The onboarding and product behavior described in the README present a greeting and proposed areas of help when enough authorized data exists. |
| Triage and morning brief | [`triage.ts`][du-triage] uses deterministic signals and a structured model judgment. [`brief.ts`][du-brief] combines accessible mail and calendar evidence into needs-attention, can-wait, and unavailable-source states. The scheduled/first-open path claims delivery so multiple devices do not post duplicate briefs. [Triage evaluation][du-eval] uses a labelled synthetic mailbox; it establishes measured fixture behavior rather than accuracy on an arbitrary real inbox. |
| Proactive research and offers | [`proactive/engine.ts`][du-research] manages research, check-ins, task origin, and suggestion notices with stable execution identities. [`proactive/restriction.ts`][du-restrict] restricts the tool set by initiator and rechecks allowed callbacks. [`openduet/offers.ts`][du-offers] shapes offers and task intake. A suggestion and its actual execution are separate events. |
| Task state and operator interaction | [`openduet/task-store.ts`][du-tasks] projects working, needs input, review, failed, and resolved states from durable work records. Child tasks link to their own threads. User answer, approval, retry, or resolution updates task state and keeps the relevant conversation link. [Task and replay tests][du-tests] cover the typed flows and interruption cases. |
| Routines and notification delivery | [`routines/store.ts`][du-routines] stores recurring specifications and uses the shared work queue's claim and lease mechanisms. The runner handles occurrence settlement. Push transport and in-app notice code live under delivery; actual availability depends on deployment configuration. [Expo push adapter][du-push] |
| Channels and Make | [`openduet/channels.ts`][du-channels] manages scoped channels, setup greetings, and archive behavior. [`openduet/pages.ts`][du-pages] implements generated outputs, versioned pages, previews, and persistence. Make lists created items by type. This channel organization is not the same as authorizing a third-party Slack or Teams account. |
| Policy, credentials, and computer actions | The [approval service][du-approve] binds equivalent candidate actions and records decisions. The [policy module][du-policy] establishes built-in human handoffs and rule ordering. The [computer gateway][du-computer] governs scoped runtime actions and audit. [Credential storage][du-credentials] keeps status separate from secret access. These complement the app's exact outgoing-message review, provider effects, and recovery contracts. |
| Voice, replies, memory, and channels | The product documents speech-to-text input and tap-to-answer chips. [Voice code][du-voice] and [voice evals][du-voiceeval] cover additional OpenBot runtime surfaces subject to setup. Slack and Teams are platform adapters with separate identity and delivery checks. Threads and memory depend on configured Intelligence and local governance records. The platform's capability should be tested with intended users and providers before exposure. |

## Applying the findings to AVEN

See the [AVEN implementation status](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/research/research/aven/implementation-status.md) and [Dots-derived acceptance cases](research/agents/chatgpt-dots-spec.md#14-lessons-for-aven) for what AVEN has implemented and which proposed checks remain pending.

The current local AVEN tree contains three useful pieces: the existing chat/companion runtime, a versioned responsibility ledger and HTTP/SSE projections, and bounded evaluation slices for planner handoff, accounting, effects, occurrence notices, memory/artifacts, and computer supervision. The owning contracts describe tracked responsibilities as potentially blocked with execution unavailable. A successful synthetic workload, browser worksheet scenario, or recovery harness does not make the parent responsibility a production executor. [Responsibility service](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/services/responsibility.md), [Responsibility UI](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/web/features-responsibilities.md), [Evaluation guide](../docs-for-user/responsibility-lifecycle-evaluation.md).

| Decision | First implementation | Required evidence before broadening |
| --- | --- | --- |
| Show ongoing work in the existing companion | Add a small read projection for an accepted responsibility, blocker, next checkpoint, and result. Link out to the existing detail view for history and scope revisions. | Reconnect, account switch, archived workspace, and stale/unknown projections are tested. The companion can never create a grant through presentation state. |
| Admit one observable background workflow | Use an isolated repeatable task, such as revising a study outline from explicitly selected mock source changes. Save the exact purpose, accepted scope, run attempt, output, and completion evidence. | Same task survives interruption and resumes under a new verified lease. A blocked or offline environment makes no success claim. Owner can revise and stop it. |
| Add review before a user-visible action | Support one versioned artifact save or bounded draft handoff through the effect gateway. Keep original approval and authoritative outcome. | Changed payload, revoked grant, ambiguous disposition, and duplicate requests pass acceptance checks. Preserve no-effect proof where it is actually authoritative. |
| Enable wake and notification narrowly | Start with user-approved one-shot or bounded recurring occurrences and private in-app delivery. Add event connectors as their contracts qualify. | One occurrence per schedule identity. Backfill, timezone shifts, muted notices, access loss, and recipient changes have intentional behavior. |
| Add read-only suggestions and memory controls | Produce traceable suggestions from one permissioned source and allow the owner to start, dismiss, or correct them. Keep the research executor and effect executor separately authorized. | Research cannot call computer or write tools. Visibility and source withdrawal propagate to future retrieval. Test correction, consent, deduplication, and opt-out. |
| Expand computer and channel capabilities | Qualify the viewer/custody contract, then add one provider at a time. Introduce local-device and chat destinations as separate grants. | Browser handoff, revocation, credential-entry privacy, audit, and confirmed stop pass on the exact runtime. A shared-channel action shows and enforces its audience. |

The first product milestone should show a responsibility moving from acceptance to **a visible result the learner can verify**, including waiting, input, stop, restart, and honest outcome reporting. ChatGPT Dots is the behavior benchmark. OpenDots, OpenFuse, and OpenDuet offer examples of interface, worker, and policy decisions. AVEN's existing contracts determine what can be enabled for real users.

### Verification that still needs a controlled account

The live desktop-web pass did not exercise microphone permission or a completed call, native mobile shortcuts or texting, Slack/Teams installation or messaging, plugin authorization, a live approval or sign-in, real scheduling/event delivery, local-device grants, enterprise controls, or specialist Dots. To validate those behaviors, use a test account and synthetic content. Record the client, workspace, eligible capabilities, observed transitions, and resulting records. For authorized writes, validate a sandbox destination and the actual effect receipt.

[od-readme]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/README.md
[od-workspace]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/workspace.ts
[od-platform]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/platform.ts
[od-client]: https://github.com/CopilotKit/OpenDots/tree/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/client
[od-agent]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/dot-agent.ts
[od-pages]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/pages.ts
[od-pageservice]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/page-service.ts
[od-pagetools]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/page-tools.ts
[od-tests]: https://github.com/CopilotKit/OpenDots/tree/0e706ab3686fee50e9f26befc6df2aac2c2b1422/tests
[od-connections]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/connection-tools.ts
[od-composio]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/composio-tools.ts
[od-computer]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/computer-service.ts
[od-research]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/research.ts
[od-runner]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/runner.ts
[od-store]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/store.ts
[od-voice]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/voice.ts
[od-slack]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/slack-channel.ts
[od-learning]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/learning.ts
[of-ui]: https://github.com/CopilotKit/openfuse/tree/67580f16059d9c10111db00768e8a235d06cafdc/apps/mobile/src
[of-conversation]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/conversation.ts
[of-service]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/service.ts
[of-worker]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/worker.ts
[of-actions]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/actions.ts
[of-verification]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/docs/VERIFICATION.md
[of-browser]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/worker/src/browser.ts
[of-computer]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/docs/COMPUTER.md
[of-desktop]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/computer-e2b-desktop.ts
[of-features]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/docs/FEATURES.md
[of-google]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/packages/integrations/src/google.ts
[of-pdf]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/packages/integrations/src/pdf.ts
[of-finance]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/finance.ts
[of-jev]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/docs/demos/jev-generative-ui.md
[of-openbot]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/docs/OPENBOT-INTEGRATION.md
[du-tenant]: https://github.com/CopilotKit/OpenDuet/tree/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/examples/openduet
[du-readme]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/README.md
[du-setup]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/setup.ts
[du-triage]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/triage.ts
[du-brief]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/brief.ts
[du-eval]: https://github.com/CopilotKit/OpenDuet/tree/b32ec102d5ca9a872f09620e30076134c7b99621/evals/triage
[du-research]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/proactive/engine.ts
[du-restrict]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/proactive/restriction.ts
[du-offers]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/offers.ts
[du-tasks]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/task-store.ts
[du-tests]: https://github.com/CopilotKit/OpenDuet/tree/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/tests
[du-routines]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/routines/store.ts
[du-push]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/delivery/push.ts
[du-channels]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/channels.ts
[du-pages]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/pages.ts
[du-approve]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/approvals/service.ts
[du-policy]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/approvals/policy.ts
[du-computer]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/computer/gateway.ts
[du-credentials]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/credentials.ts
[du-voice]: https://github.com/CopilotKit/OpenDuet/tree/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/voice
[du-voiceeval]: https://github.com/CopilotKit/OpenDuet/tree/b32ec102d5ca9a872f09620e30076134c7b99621/evals/voice
