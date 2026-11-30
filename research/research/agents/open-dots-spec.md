# OpenDots (CopilotKit) — Product and technical specification

Research date **2026-11-21**. MIT single-owner template. The public HEAD was `0e706ab3686fee50e9f26befc6df2aac2c2b1422`. **CODE** means inspected pinned source, **TEST** means inspected test definitions without executing them, **DEMO** means visually inspected samples from CopilotKit’s recorded session, **OFF** means a maintainer statement, **INF** means an inference and **GAP** means unqualified. No independent deployment or connected account was exercised. [Repository and qualification notes][intro]

## 1. Product overview and philosophy

The owner returns to named coworkers called Dots. The durable units are a conversation with a particular Dot, an editable page in a Space, and an independently tracked task. Scout can browse a site and propose a page in the same conversation. The owner sees the actual content before committing it and can subsequently ask another question inside that page. The three objects have different ownership checks and storage lifetimes. [Workspace][workspace] · [Page service][pages] · [Task store][store]

## 2. Capability inventory and complete operator journey

| Stage | Visible interaction and trigger | What happens behind the screen |
|---|---|---|
| Set up and choose an identity | The owner configures the server’s model and Intelligence project, opens Settings, selects a Dot or defines its instructions, Space access and tool grants. Recent chats and Spaces are separate navigation destinations. | The local workspace binds conversation IDs to Dot IDs. The runtime checks that binding before forwarding a turn. A Slack workspace and listed human identities can map to this one owner. **CODE**. [Setup][setup] · [Workspace][workspace] · [Runtime scope][scope] |
| Delegate | In the recorded Scout chat the owner asks for a launch brief grounded in a website and names the destination Space. The transcript shows a browser card followed by a proposed title, goal and three milestones. | The runtime produces tool events. The client renders the proposed page as a decision with its own call identity. Browser grant and configured computer were prerequisites in that recording. **DEMO, CODE**. [Recorded flow][demo1] · [Page tools][pt] |
| Review and deliver | **Approve & save** or **Decline** appear beside the draft. Approval leads to a saved page that opens in the editor. Review recovery compares the title, content and Space for the existing decision. | An owner-authenticated request carries the thread/tool-call identity. Current Space access is checked. A repeated save resolves to the prior decision and a changed payload requires fresh review. Decline ends this proposed save. **DEMO, CODE, TEST**. [Review client][decision] · [Page service tests][ptest] |
| Continue after returning | Open the Space, edit the document, switch between document and chat, or ask the Dot about the saved page. Concurrent saves can conflict. | Server revisions give autosave a stale-write check. A page-scoped conversation binds the destination, Dot and saved document context. Maintainers report reload of the page and its Intelligence-backed conversation. **CODE, OFF**. [Page service][pages] · [Autosave tests][auto] · [Walkthrough notes][demos] |
| Change custody or stop | The computer panel exposes state and owner control. After a restart the agent needs a fresh browser snapshot. A separate task has pause/retry controls and its own progress events. | Take/release, start/stop and permission changes are audited. Losing a task lease revokes the worker. An interrupted run requires review of prior effects before retry. Stopping a computer, pausing work and ending a call each affect a different object. **CODE**. [Computer service][computer] · [Task controls][taskui] · [Runner][run] |

## 3. Agent intelligence and reasoning

CopilotKit maps configured Dot identities to an AG-UI agent. The TanStack adapter creates the model turn, supplies instructions and available tools, and streams messages and tool results. The scope guard rejects a mismatched Dot/thread pair before the run. A custom agent changes the reasoning implementation. A generated plan in chat gives no evidence of a persistent goal graph, reflection loop or independent completion check. [Platform][platform] · [Dot agent][agent] · [Scope tests][scopetest]

## 4. Memory and personalization

Workspace metadata, page versions, job state and explicit memory rows are local. The task runner reads saved memories when executing work. Managed Intelligence supplies thread history when configured. Automatic Learning selects a learning container from a verified owner and conversation binding. Channel learning additionally verifies the configured Slack Dot. This gives preference storage, replay, and learned-skill delivery three separate paths. The publisher and remote delivery require separately configured services. Ranking, retention and deletion propagation inside the hosted service remain **GAP**. [Local store][store] · [Runner][run] · [Learning selector][learning] · [Learning delivery tests][learntest]

## 5. Proactive intelligence

Recurring work can run without an open tab. Local tasks record their interval, next execution time, status and event history. A scheduled conversation turn can return to its originating thread. Example research uses fictional results unless the relevant search configuration is supplied. Public source retrieval for a brief and interactive browsing in a Dot computer use different implementations. General event subscriptions and specialist coordination are listed as extensions. **GAP** for a live cloud schedule firing and posting a result. [Runner][run] · [Research implementation][research] · [Scheduled message contract][schedule] · [Project scope][intro]

The live research path selects Parallel for public search/source extraction, or a separate browser reader for a supplied public URL. With the reader alone, an open-ended query without a URL returns a setup/error message. **3P** A community tester using a particular DeepSeek-compatible provider reported tool results followed by an empty visible answer. The observation concerned response translation on that provider. It supports testing that a finished run includes user-visible output as well as tool events. [Research code][research] · [Provider-specific report](https://github.com/CopilotKit/OpenDots/issues/190)

## 6. Autonomous execution and recovery

SQLite stores tasks, runs, events and settings. A claim attaches a lease to a task and starts an execution record. The runner checks ownership during execution and before writing progress, enforces a timeout and releases its active controller at settlement. The store invalidates expired execution as interrupted. The user can inspect the prior event history before choosing retry, especially if the remote side may already have acted. There is no general exactly-once guarantee for arbitrary provider calls. **TEST** includes lease loss and recovery paths. [Store][store] · [Execution loop][run] · [Runner tests][runtest]

## 7. Computer and browser capabilities

Operators must enable the supervisor/computer service and grant the individual Dot browser, workspace-file or terminal access. The app keeps service credentials on the server and records the actor for a computer operation. During human control the service handles conflicts by directing the agent to wait or refresh. In the sampled vendor recording the browser view sits inside chat and the next request produces a file card, command result and filename. Maintainers separately checked file persistence after stop/start. No local-device pairing flow, arbitrary host shell or blanket inheritance of OpenBot enterprise controls is established here. [Computer setup][compdoc] · [Computer actions][computer] · [Recorded computer session][demo2]

## 8. Connections and channels

The Slack adapter checks team ID, human actor ID and the configured Dot before handing a turn to the Channels SDK. Sanitized channel failures suppress provider internals. The web page-review tool is unavailable in Slack. MCP tool access is resolved at invocation, and actions requiring owner approval produce an explicit pending review. Composio has a distinct per-Dot toolkit allowlist and account authorization path. Live Slack delivery, real provider grant revocation and downstream provider semantics require separate qualification. [Slack adapter][slack] · [Connection guide][connectdoc] · [MCP tools][mcp] · [Composio tools][composio]

## 9. Voice and multimodal interaction

The vendor recording shows a call connecting, a minimized in-chat call with mute/end controls and an ended-call indicator. Its clip has no audio. Maintainers report separate live microphone and provider checks on September 30. WebRTC carries speech while server compute can be delegated to the existing thread. Hang-up closes the provider session and persists a transcript/receipt. Spoken delegation and interruption across a running compute turn remain **GAP**. General file attachments are a roadmap item. [Call recording][demo3] · [Provider calls][voice] · [Client lifecycle][clientvoice] · [Maintainer notes][demos]

## 10. Artifacts and knowledge management

Spaces contain navigable, versioned pages. The editor supports slash commands, document/Markdown editing and autosave. The page conversation uses saved context and the workspace applies Space permissions. A computer file is a separate artifact under the Dot’s workspace and needs its own file result. A page-save receipt proves the application write, while a command result reports the computer operation. Shared multi-user editing is outside the template’s qualified scope. [Page persistence][pgstore] · [Editor][editor] · [Page conversation][pagechat] · [Walkthroughs][demos]

## 11. User control and safety

The owner can revoke grants, decline a draft, take the browser, pause a task, or end a call. A review authorizes specific content at a target and the application checks current access. A model’s summary of the page is insufficient evidence of a save. A local single-owner identity mapping is inadequate evidence for cross-tenant separation. Provider credentials, remote connection policy, and approved actions each require their own setup. [Review decision][decision] · [Computer routes][cr] · [Security notes][security]

## 12. Technical architecture and verification boundary

| Component | Interface and state | Evidence level |
|---|---|---|
| React/Vite client | App shell, transcript, task actions, document editor, result pane, voice and computer cards. Client renders server decisions and can recover the previous review. | **CODE, DEMO** [Client][client] · [Review client][decision] |
| Application server | Dot/workspace scope, model adapter, owner routes, SQLite records, lease worker and access checks. | **CODE, TEST** [Scope][scope] · [Store][store] · [Runner tests][runtest] |
| Provider boundaries | Intelligence for conversations/learning, optional public research, optional OpenBot computer, optional Slack and connected apps. | **OFF, CODE** Fenced paths and fixture assertions do not establish provider availability. [Setup][setup] · [Connection guide][connectdoc] |
| Acceptance evidence | Vendor recorded the page and computer flows with configured project/model and captured a real call UI. Published recordings are edited and unsuitable for latency or speech accuracy measurements. | **DEMO** sampled visually in this review. **LIVE** independent account, cloud schedules, live Slack and published-skill delivery remain unqualified. [Recording conditions][demos] |

## 13. Strengths and limitations

The page decision survives a return to chat and the saved object has its own editor and context. Showing browser, file and terminal evidence inside the conversation makes a computer task inspectable without opening another panel. Single-owner access, fixture research, external thread/learning services and limited connected-service acceptance constrain generalization. Cold-start latency, sustained delivery and cross-user security are unmeasured. [Review client][decision] · [Recorded computer workflow][demo2] · [Release qualifications][intro]

## 14. Lessons and acceptance criteria for AVEN

AVEN baseline `b16f374f78972e348d2e5270d06f994eee3b07d7`. The rows below propose qualification scenarios for its existing services.

**AVEN status.** Each row tracks the full acceptance case. The [AVEN gap register](../aven/agent-capability-gap-analysis.md#46-build-status-by-gap) records implemented parts, their limits and supporting evidence.

| AVEN status | Extend AVEN at its existing boundary | Acceptance scenario |
| --- | ---|---|
| Pending · GAP-01, GAP-24 | Bind an artifact review to the existing responsibility effect, content revision and destination. Render the result in Companion and in the responsibility detail. | Double-approve after refresh produces one saved artifact. Editing a pending draft or revoking destination access forces new review. The receipt opens the saved revision. [AVEN effects](../../../deeptutor/services/responsibility/effects_store.py) |
| Pending · GAP-08 | Carry explicit computer ownership through the responsibility computer profile and show the last completed action when interrupted. | Take control between snapshot and agent action. The action is refused, handback requires a fresh snapshot, and another responsibility cannot use the profile. [AVEN computer owner](../../../deeptutor/services/responsibility/computer_owner.py) |
| Pending · GAP-13, GAP-40 | Reuse occurrence state and durable turn replay for scheduled delivery back to an originating channel. | Restart after a worker claim and before delivery. The same occurrence reopens with either one confirmed result or an explicit uncertain effect. The target channel and artifact remain identifiable. [AVEN occurrences](../../../deeptutor/services/responsibility/occurrence_store.py) |

[intro]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/README.md
[setup]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/docs/SETUP.md
[workspace]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/workspace.ts
[scope]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/runtime-scope.ts
[scopetest]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/tests/runtime-scope.test.ts
[platform]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/platform.ts
[pages]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/page-service.ts
[store]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/store.ts
[run]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/runner.ts
[runtest]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/tests/runner.test.ts
[computer]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/computer-service.ts
[compdoc]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/docs/COMPUTERS.md
[cr]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/computer-routes.ts
[pt]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/page-tools.ts
[decision]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/client/page-review-decision.ts
[ptest]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/tests/page-service.test.ts
[auto]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/tests/autosave.test.ts
[taskui]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/client/TaskActions.tsx
[agent]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/dot-agent.ts
[learning]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/learning.ts
[learntest]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/tests/learning-delivery.test.ts
[research]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/research.ts
[schedule]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/shared/scheduled-message.ts
[slack]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/slack-channel.ts
[connectdoc]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/docs/CONNECTIONS.md
[mcp]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/connection-tools.ts
[composio]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/composio-tools.ts
[voice]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/voice.ts
[clientvoice]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/client/useVoice.ts
[demos]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/docs/demos/README.md
[demo1]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/docs/demos/chat-to-space.gif
[demo2]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/docs/demos/computer-chat.gif
[demo3]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/docs/demos/voice-call.gif
[pgstore]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/server/pages.ts
[editor]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/client/editor/RichEditor.tsx
[pagechat]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/client/PageConversation.tsx
[security]: https://github.com/CopilotKit/OpenDots/blob/0e706ab3686fee50e9f26befc6df2aac2c2b1422/SECURITY.md
[client]: https://github.com/CopilotKit/OpenDots/tree/0e706ab3686fee50e9f26befc6df2aac2c2b1422/src/client
