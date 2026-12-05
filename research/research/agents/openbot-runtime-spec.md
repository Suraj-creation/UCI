# OpenBot (CopilotKit) — Runtime and platform specification

Research date **2026-11-21**. Public source HEAD `aa72929777244b4e13b7d500b6aa89482448d51e`. **CODE** identifies public application/shared source or an API contract, **TEST** identifies inspected static tests, **OFF** identifies a maintainer assertion about the deployment, **INF** identifies an inference and **GAP** identifies unverified behavior. The public snapshot supplies frontends, shared contracts and deployment wiring. Server, computer and supervisor run from published images. On main the configured backend tag moves with builds. A frontend SHA therefore does not identify the binary used by a particular deployment. No installation, account or image was run here. [Distribution][intro] · [Image selection][images] · [Compose][compose]

## 1. Product overview and editions

OpenBot combines a user-facing personal assistant with a deployment platform for organizations. Desktop starts a local single-person edition with one computer and a seeded Personal Assistant. It uses Docker and a free local Intelligence license. A team deployment adds identity, membership, grants and admin controls. CopilotKit publishes separate business/hosted availability information. The open application template is MIT. CopilotKit Intelligence is separately licensed and can be deployed locally. OpenDuet vendors a particular server snapshot, OpenDots calls selected computer services, and OpenFuse has an optional adapter. Each downstream application requires separate integration evidence. [Edition guide][personal] · [Licensing and distribution][intro]

## 2. Capability inventory and operator journey

| Stage | Screen, interaction and outcome | Boundary and evidence |
|---|---|---|
| Establish identity | Desktop setup selects a provider/harness and provisions one local assistant. In a team deployment a signed-in person selects a Bot, opens Setup and chooses apps within grants. | Personal has no sign-in and shares one computer. Team uses a separately configured identity/organization. A fresh installation’s starter and an existing installation’s Bots are treated differently. **OFF** [Personal setup][personal] · [Bot grants API][grant] |
| Describe recurring work | From Routines or the clock next to chat, choose Bot, instruction, whether to act or only tell, trigger, optional completion condition and delivery conversation. | Client compiles the form into a timed routine, a goal with optional schedule/subscription, a goal to run now, or a check-in. The merged list reads all three kinds. **CODE** [Plan compiler][plan] · [Merged list][merged] |
| Establish authority | The Bot may ask a person, propose an approval, or need a login. The person can decide, refuse, answer a question or take browser control. | Person-scoped endpoints distinguish approval decisions from question responses. Shared outcomes distinguish a refusal, a pending duplicate, human completion and uncertain execution. **CODE** [Approvals API][apiapr] · [Shared outcomes][out] |
| Leave and return | Open a Bot’s Routines page to see runs or its Computer page to return to a help request. Handback returns a new snapshot and asks the Bot to continue. | The client retains request/tool-call IDs in tab session storage, excludes page content/typed credentials and tracks whether the original waiting call already consumed the answer. The rejoin test uses a stubbed fetch service. **CODE, TEST** [Handoff implementation][hand] · [Rejoin test][handtest] |
| Deliver or stop | Routine output goes to its configured conversation. A terminal handoff failure should be announced. Pausing/disabling a routine changes future work. A failed schedule attachment needs an actionable explanation. | If the server definitively refuses the attached schedule, the mutation attempts cleanup and then pause if cleanup fails. An ambiguous response keeps the goal and asks the person to inspect whether the schedule was created. The implementation is more specific than the routine guide’s simplified account. **CODE, OFF** [Mutation and recovery][mut] · [Routine behavior][routine] · [Handoff protocol][arch] |

## 3. Agent intelligence and delegation

Agents communicate via AG-UI. A deployment can run a built-in Bot or an external framework, including examples for LangGraph, Pydantic AI and others. Model/tool selection belongs to the configured agent. The platform supplies tool discovery, grants and governed execution. The architecture guide describes skill-based narrowing as a visibility optimization with fallback to the granted catalog. Large catalogs defer many app tools behind search. The documented typed handoff includes target, task, constraints and success criteria, with depth and fan-out caps. A receiving Bot runs in a scratch thread and the deployment records its answer under that Bot’s identity in the original conversation. **OFF** for execution ordering inside published images. [Reference architecture][arch] · [Framework example][agentex] · [Returned handoff UI][handui]

## 4. Memory and personalization

Personal Assistant identity/instructions and durable conversation history exist in personal mode. The personal edition explicitly omits the Memory feature. Where entitled, the team UI lists memories for `me`, edits and deletes them, browses source tools and starts a source sync. Memory records distinguish who formed a fact, including Intelligence. The documented backend holds provenance, review and source visibility separately from Intelligence content. Enterprise retrieval ranking and deletion propagation across backup copies remain **GAP**. [Personal feature limits][personal] · [Memory client][mem] · [Memory API][memapi] · [Backend description][arch]

## 5. Proactive intelligence and goals

The product unifies schedules, goals and proactive check-ins visually. A scheduled activity with completion criteria can create a goal plus a routine that runs it. An event-triggered goal records a source/event subscription. The form offers GitHub, Slack and connector event sources. A notification-only check-in has its own interval and focus. A goal’s attached schedule appears as one of its start conditions in the list. Source-specific delivery still requires a configured, authorized event source. An initiator in the audit contract identifies whether a person, routine, responsibility, memory, deployment or handoff started work. **CODE** for form and API semantics, **OFF** for the running backend’s event ingestion. [Plan compiler][plan] · [Routine forms][form] · [Merged records][merged] · [Backend authority model][arch]

## 6. Autonomous execution and recovery

The current routine guide specifies a **server-process sweep**. A PostgreSQL advisory-lock holder discovers due work every 30 seconds. Replicas check leadership every five seconds and each can claim five work items at a time. The due-minute key protects against duplicate enqueue. A 15-minute minimum cadence, 20 enabled routines per person and automatic disable after ten consecutive failures bound recurring work. The old standalone worker service is a compatibility entry. Queue/lease SQL and deployed code were not visible in this upstream snapshot. A real multi-replica failover and delivery replay remain **GAP**. [Scheduler guide][routine] · [Compose definition][compose] · [Client routine tests][rtest]

A separately pinned server implementation is available inside OpenDuet. Its routine sweep renews a shared-queue lease before dispatch and distinguishes finishing a deleted/disabled occurrence from releasing retryable work. Its gateway and memory store show how a related distribution implements server-held policy and source visibility. These paths establish the vendored build only. [Vendored routine sweep](https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/routines/sweep.ts) · [Vendored computer gateway](https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/computer/gateway.ts) · [Vendored memory store](https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/memory/store.ts)

## 7. Computer, browser and local-device boundaries

Personal mode runs a shared computer. Team placement can choose per-person and isolated-Bot computers with a supervisor. The guide describes per-computer credentials, browser profile/workspace persistence, owner takeover and a policy proxy. A restrictive deployment must also enforce network-level egress, as the proxy alone cannot constrain all process traffic. Supervisor access is a privileged infrastructure boundary. The client’s handoff logic sends the resumed Bot a fresh snapshot and records the human’s participation. Teacher/Recorder, computer shell and local shared-folder access are separate surfaces. Host-folder permissions are independently scoped. [Placement and policy][arch] · [Computer API][capi] · [Handoff return][hand] · [Personal computer/recording][personal]

## 8. Connections and communication

The API distinguishes connection catalog/readiness, account authorization, Bot grant and app permission. The architecture describes personal OAuth and approved shared team applications. A revoked or owner-only grant can affect one actor while other actors still see the application in the catalog. Team sign-in integrations include Google/Microsoft and configurable enterprise identity, with documented SCIM administration. Slack/Teams, web and mobile availability depend on the deployment/distribution. A validated knowledge declaration for Drive/OneDrive has no consumer in the documented backend. Connector or channel labels alone cannot establish live tenant access. [Connections API][connections] · [App contract][apps] · [Identity and connector architecture][arch] · [Distribution][intro]

## 9. Voice and multimodal

Desktop’s **Teach a Bot** captures a sequence in the owner’s browser with Record/Stop controls. The personal-edition guide describes local macOS/Windows speech recognition for recording narration. The public frontend includes dictation recording code. These are concrete interaction modes separate from a continuous full-duplex voice companion. Local language support and provider-dependent conversational voice quality remain unqualified. [Personal recorder guide][personal] · [Recorder UI][rec] · [Dictation module][dict]

## 10. Artifacts, receipts and audit

Workspaces hold computer files. Conversations hold visible tool results and attributed handoff answers. The organization audit endpoint supports filtered events and exports. The guide limits CSV exports to the newest 5,000 rows, exposes truncation, redacts payloads and records the export itself. Activity in a conversation is a user-facing projection and cannot by itself prove a remote write. A file receipt, human-completed step and failed forward need different outcome labels. [Audit API][audit] · [Documented export behavior][arch] · [Person-facing outcomes][out]

## 11. User control and governance

The documented server gateway resolves a target from a server-held subject, checks enterprise controls and CEL deny-before-allow rules, records an authorization decision and forwards an allowed action. Held actions are recorded when decided. A failed forward creates another event. Enterprise settings snapshots fail closed if unavailable. The stock computer action policy permits all unless replaced, and dry-run lets requests through. Distinct application approval preferences can still apply. The guide also identifies `allowed_groups` as declarative and unenforced by that field. Only the shipped policy/edition and actual deployment test can establish the enforcement guarantee. [Architecture][arch] · [Approvals guide][approvals] · [Public OpenAPI][apiapr]

## 12. Technical architecture and evidence boundary

| Component | Inspectable implementation | What remains deployment evidence |
|---|---|---|
| Web, mobile and desktop | Routes for Bots, Routines, Needs You, controls and audit. Shared outcome language, frontend query/mutation code, published OpenAPI models and mocked UI tests. [Application routes][routes] · [Plan tests][rtest] · [Handoff tests][handtest] | A contract and mocked response cannot establish provider dispatch, enforcement, device pairing or persistent delivery. |
| Backend and computer images | Main checkout identifies a moving registry tag. Published deployment manifest configures the separate processes. [Image reference][images] · [Compose][compose] | Internal current SQL, live policy implementation and image digest per installation require further verification. A downstream OpenDuet server pin is a separate implementation witness. |
| Storage and orchestration | Official architecture assigns governance, grants, credentials, work queue and audit to PostgreSQL. Intelligence owns managed conversations and eligible memory. Handoffs and routine firing are background work. [Architecture][arch] · [Schedules contract][schedapi] | Database failover, external idempotency and production scale remain **GAP**. |

## 13. Strengths and limitations

The same user-facing routine composer can represent several distinct execution models while preserving when work starts, what it can do, when it ends and where results will land. Shared refusal language prevents a declined action from masquerading as a system failure. Public frontend and API contracts are unusually inspectable, while current server assurance depends on separate distribution/edition evidence. Service ownership, per-person memory availability, default policy, shared-computer placement and licensed components all materially change the user's experience. [Routines][routine] · [Outcome mapping][out] · [Editions][personal] · [Backend delivery][images]

**OFF, proposed** A collaborator opened an experimental November 21 change that would let an eligible Bot use a person's Windows computer, with its live screen in chat. The proposal was open when reviewed. A Windows installer for the personal edition and this proposed remote-desktop provider are different capabilities. The current snapshot establishes the former. [Windows product proposal](https://github.com/CopilotKit/OpenBot/pull/1984) · [Released application distribution][intro]

## 14. Lessons and acceptance criteria for AVEN

AVEN baseline `b16f374f78972e348d2e5270d06f994eee3b07d7`. The rows below propose qualification scenarios for its existing services.

**AVEN status.** Each row tracks the full acceptance case. The [AVEN gap register](../aven/agent-capability-gap-analysis.md#46-build-status-by-gap) records implemented parts, their limits and supporting evidence.

| AVEN status | Existing AVEN boundary | Acceptance scenario |
| --- | ---|---|
| Pending · GAP-13, GAP-14, GAP-35 | Responsibility creation/lifecycle | Derive scheduling, outcome and destination from one draft. Induce failure while attaching a trigger and verify the ledger exposes either a complete creation or an actionable paused/rolled-back result. A retry must not duplicate the underlying responsibility. [AVEN lifecycle](../../../deeptutor/services/responsibility/lifecycle.py) |
| Pending · GAP-08, GAP-15, GAP-23 | Effects, handoff and computer ownership | Distinguish “declined by owner”, “done by owner”, “failed to forward” and “outcome unknown”. Leave during human control and return. Reuse one request and issue exactly one continuation after custody returns. [AVEN handoff](../../../deeptutor/services/responsibility/handoff.py) · [Computer owner](../../../deeptutor/services/responsibility/computer_owner.py) |
| Pending · GAP-03, GAP-13, GAP-40 | Occurrences and audit | Attribute a scheduled effect to its initiating occurrence and effective owner. After a worker restart, display one receipt or explicit uncertainty in the existing responsibility detail. Preserve the current SQLite ledger while qualifying this scenario. [AVEN occurrences](../../../deeptutor/services/responsibility/occurrence_store.py) · [Effects](../../../deeptutor/services/responsibility/effects_store.py) |

[intro]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/README.md
[images]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/backend-images.env
[compose]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/docker-compose.yml
[personal]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/docs/personal-edition.md
[grant]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/api/openapi/bot-grants.yaml
[plan]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/lib/routines/plan.ts
[merged]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/lib/routines/merged.ts
[apiapr]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/api/openapi/approvals.yaml
[out]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/shared/approval-outcomes.ts
[hand]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/lib/computers/handoff.ts
[handtest]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/tests/computer-handoff-rejoin.test.ts
[mut]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/lib/routines/mutations.ts
[routine]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/docs/routines.md
[arch]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/docs/architecture.md
[agentex]: https://github.com/CopilotKit/OpenBot/tree/aa72929777244b4e13b7d500b6aa89482448d51e/agent-langgraph-agui
[handui]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/lib/copilot/handoff-tool.tsx
[mem]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/lib/memory.ts
[memapi]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/api/openapi/memory.yaml
[form]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/lib/routines/form.ts
[rtest]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/tests/routine-plan-mutation.test.ts
[capi]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/api/openapi/computers.yaml
[connections]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/api/openapi/connections.yaml
[apps]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/api/openapi/apps.yaml
[rec]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/components/browser/recording.tsx
[dict]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/lib/dictation/recording.ts
[audit]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/api/openapi/audit-events.yaml
[approvals]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/docs/approvals.md
[routes]: https://github.com/CopilotKit/OpenBot/tree/aa72929777244b4e13b7d500b6aa89482448d51e/app/src/routes/_authed
[schedapi]: https://github.com/CopilotKit/OpenBot/blob/aa72929777244b4e13b7d500b6aa89482448d51e/api/openapi/schedules.yaml
