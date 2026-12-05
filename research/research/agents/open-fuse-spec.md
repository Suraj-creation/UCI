# OpenFuse (formerly OpenMuse) — Product and technical specification

Research date **2026-11-21**. Single-owner reference alpha. Public HEAD `67580f16059d9c10111db00768e8a235d06cafdc`. **CODE** is pinned implementation inspected here. **TEST** is a static test inspection. **OFF** includes attributed maintainer acceptance and scripted demonstrations. **GAP** means unqualified. No reviewer session, Docker/E2B instance or external account was started. The MIT template and the Intelligence service have separate licensing. [Project][intro] · [Maintainer verification ledger][verify]

## 1. Product overview and philosophy

OpenFuse gives a person one place to delegate work, inspect its progress, provide missing information, and authorize a specific external change. Chat, Tasks, Ideas, Goals and Computer have different jobs. A person can close chat during a task, return to a saved review, and inspect what a provider ultimately did. OpenFuse owns that state independently of the model’s response text. [Mobile workspace][workspace] · [Task service][svc] · [Action review][actions]

## 2. Capability inventory and end-to-end workflow

| Stage | What the owner sees and does | Component, dependency and outcome |
|---|---|---|
| Configure | Open the owner workspace, set personal context and connect Google if mail or calendar is needed. Choose a model provider for model-driven work. | OAuth state and account identity are bound on the server. The browser worker and Linux computer are independently configured. A local protocol fixture can drive the UI. [Google adapter][google] · [Configuration][intro] |
| Delegate a PDF reply | Open or import a supported form, ask for a completed reply and supply requested values. The task enters a waiting state if the form needs input. | The worker checkpoints the task. AcroForm handling inspects supported fields and produces a copy for review. A scanned PDF needs another workflow. [PDF integration][pdf] · [Workflow tests][worktest] |
| Inspect before sending | Return through Tasks, inspect the filled copy and the proposed outgoing action. Approve or decline the current version. | The server checks review hash, 30-minute expiry, task eligibility, current Google account and connection. A concurrent decision reuses the stored disposition. [Action service][actions] · [Action tests][atest] |
| Receive a result | A completed action has a result and activity entry. Denied, failed and outcome-unknown dispositions remain distinct. A result card can link to the artifact. | An approval records execution starting. Only the provider response settles the outcome. A loss of confirmation can yield an uncertain state. In this research outbound mail is fixture-qualified. [Action service][actions] · [Google disposition tests][gtest] · [Result UI][cards] |
| Return, change or stop | The owner can reopen the task, answer a pending question or select pause, resume, retry or cancel as appropriate. Browser takeover is available in its console. | Lease checks fence later task writes. A provider request already in flight may complete after cancellation. A stopped task requires a new decision about any uncertain side effect. [Worker][worker] · [Browser console][console] · [Verification notes][verify] |

## 3. Agent intelligence and reasoning

The chat runtime exposes direct tools and delegated task creation through CopilotKit/AG-UI. The conversation service handles supported reads and narrows calendar ranges. Missing dates or time zones prompt clarification. Model selection supports provider configuration and scripted fixtures. The worker carries explicit plans and checkpoints. Replay of a fixture issuing well-formed tool calls establishes transport and tool wiring. Live model planning quality on novel inputs remains **GAP**. [Conversation engine][chat] · [Model adapter][model] · [Verification notes][verify]

## 4. Memory and personalization

Owner-scoped `records` uses a composite owner, kind and ID key with JSON data. Identity settings and editable memories sit alongside tasks, goals, artifacts, monitors and notices. The server workspace fetches the owner’s current records. Conversation tools derive a stable ID for a saved memory from its text. Rich thread replay goes through configured Intelligence. Proprietary retrieval ranking, cross-device delete propagation, retention guarantees and independent Rich Threads acceptance remain **GAP**. [Database][db] · [Workspace service][svc] · [Conversation memory][chat] · [Rich-thread tests][rich]

## 5. Proactive intelligence

Ideas are rule-derived from source evidence in mail and goals. The person can edit, start or dismiss a suggestion. A public-page watch establishes a baseline, compares later page content or a text/price condition, and publishes an in-app notice for relevant changes. The service suppresses relative-time-only changes, fences concurrent baseline updates, deduplicates outcome replay and pauses after repeated failures. Recovery tests include a baseline that advanced before task outcome publication. There is no general adaptive planning or verified OS push delivery. [Task/monitor service][svc] · [Watch recovery tests][monitor] · [Background notification UI][notice]

## 6. Autonomous execution and recovery

The worker claims eligible jobs using compare-and-swap, including expired running leases. The default lease is 60 seconds. Heartbeat renewal runs at roughly a third of the lease. Each checkpoint verifies the lease ID and running state, and cancellation aborts the local execution signal. The database supports single-process PGlite for development and PostgreSQL for independent workers. A worker can recover a surviving review proposal after lease loss. An external action that already left the process needs independent reconciliation. [Worker][worker] · [Persistence][db] · [Lease-loss tests][lease] · [Deployment constraints][verify]

## 7. Computer and browser capabilities

| Provider | User interaction and persistence | Trust boundary |
|---|---|---|
| Playwright browser worker | Read public pages, inspect screenshots, take control through the console, download supported PDFs and reopen the same session/profile. | Separate worker owns Chromium. Maintainers report an iPhone simulator relaunch with the same browser session. Website login, autonomous booking and payment completion lack general acceptance. [Browser worker][browser] · [Maintainer checks][verify] |
| Docker computer | Start/stop, run bounded commands, view exit/output receipts, edit allowed files and move PDFs in/out of persistent `/workspace`. | Operator must configure this service. Default Docker profile is non-root and disables terminal networking. A writable workspace has a different lifetime from processes. Historical maintainer Docker smoke tests cover interruption and persistence. [Computer guide][comp] · [Verification ledger][verify] |
| Optional E2B Desktop | Selecting this provider enables a Desktop tab with a web stream or a mobile system-browser link. The owner can interact with graphical applications. Stop preserves filesystem state and ends processes. | Requires an E2B key and unique deployment ID. The stream is a bearer capability for keyboard and mouse input. Network behavior and command history differ from Docker. Application-level Google review does not mediate arbitrary GUI interactions. E2B tests were inspected statically. [Adapter][e2b] · [Desktop guide][comp] · [Provider tests][e2bt] |

The pinned vendor screenshot visibly shows a connected-computer state, Browser and Files tabs, an address field, a disabled open-session action for the empty address, and an existing page preview with an Open browser action. It establishes those controls in the pictured build. Terminal and E2B availability are separately supported by the implementation above. [Vendor mobile exhibit](https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/assets/computer.png)

## 8. Integrations and communication

The Google adapter implements OAuth and owner-bound Gmail/Calendar access. Reads include threaded mail and bounded events. Reviewed writes include replies and calendar changes, with target versions relevant for edits. The maintainer used controlled HTTP responses for scopes, OAuth races, MIME attachments, calendar ETags and time-zone cases. Live Google acceptance remains outstanding. Parallel search is optional. The OpenBot adapter is disabled by default and its contract tests confer no live identity, routine or computer bridge. CSV finance import is independent of a bank connection. [Google adapter][google] · [OpenBot contract tests][obot] · [Finance parser][fin] · [Verification ledger][verify]

## 9. Voice and multimodal interaction

Web and native clients surface PDF previews, screenshots, rich task cards and optional desktop streaming. They provide concrete ways to inspect an agent’s result. Broad OCR, live voice and image generation appear as extensions in the roadmap. Rendering a PDF preview does not qualify arbitrary document understanding. Android export checks in the cited ledger did not include installation on an Android device. [PDF integration][pdf] · [Desktop stream UI][stream] · [Roadmap][road] · [Platform verification][verify]

## 10. Artifacts and knowledge management

Generated results include task plans, comparison/report cards, form copies, financial summaries and workspace files. The thread artifact renderer maps stored results to navigable cards. A Linux file, a reviewed outgoing attachment, an application task and a managed conversation are separate records. The user should verify the right result through its corresponding link and receipt. Collaborative authoring and organizational version governance remain **GAP**. [Result components][cards] · [Task service][svc] · [Finance][fin] · [PDF][pdf]

## 11. User control and safety

Review is scoped to the proposed payload and connected account. A stale hash or changed account blocks execution. The server checks task state again after claiming the action to reduce a pause/cancel race. A deny records the decision. An approved call records `succeeded`, `failed` or `outcome_unknown`. Computer receipts report command output and exit status. Browser-control credentials require the same care as the active session. Single-owner deployment, terminal isolation, desktop access and provider-side authorization need separate qualification. [Action execution][actions] · [Computer guide][comp] · [Disposition tests][gtest]

## 12. Components and evidence

| Layer | Ownership and verification |
|---|---|
| Expo client | Shared iOS, Android and web UI. Chat retains drafts and follow-ups, threads can be archived/restored, Tasks exposes waits and review, and Computer has dedicated views. **CODE**, iPhone simulator and web **OFF**. [Threads][threads] · [Conversation queue][cq] · [Verification notes][verify] |
| Hono application + worker | Owner routes, policies and review, task plan/state, monitors and in-app inbox. PostgreSQL or local PGlite stores records. Separate browser worker owns browser profiles. **CODE, TEST**. [Database][db] · [Worker][worker] · [Monitor tests][monitor] |
| Provider and demo boundary | Maintainers used a scripted model-protocol fixture with a real model/tool loop and Chromium. Older container smoke runs, generated mobile bundles and real Google acceptance each cover different things. The ledger’s historical suite totals refer to reported verification sessions. **OFF**, no test run in this study. [Demo setup][dem] · [Verification ledger][verify] |

## 13. Strengths and limitations

OpenFuse makes an uncertain external result inspectable and distinguishes losing a worker from losing a provider response. Its monitor tests capture a subtle failure where a moved baseline could hide a real change. The separate browser, default Docker computer and optional desktop complicate capability reporting because they make different promises. Outcome verification still depends on provider behavior, continuous hosting and the owner’s credentials. [Action result][actions] · [Monitor recovery][monitor] · [Computer provider comparison][comp]

**3P** An Android contributor reported a failed streaming response when a successful, buffered HTTP response skipped intermediate client ready states. The proposed patch was open on November 21. This gives a concrete Android acceptance case beyond checking that an Expo bundle builds. It does not establish fix availability on the pinned release. [Android streaming proposal](https://github.com/CopilotKit/openfuse/pull/228)

## 14. Lessons and acceptance criteria for AVEN

AVEN baseline `b16f374f78972e348d2e5270d06f994eee3b07d7`. The rows below propose qualification scenarios for its existing services.

**AVEN status.** Each row tracks the full acceptance case. The [AVEN gap register](../aven/agent-capability-gap-analysis.md#46-build-status-by-gap) records implemented parts, their limits and supporting evidence.

| AVEN status | Existing AVEN owner | Qualification to add |
| --- | ---|---|
| Pending · GAP-01, GAP-02, GAP-19 | Responsibility effect dispatcher and review UI | Revoke/replace a connected account or change reviewed content before dispatch. Require a fresh decision, persist one disposition and reconcile an ambiguous send before retry. [AVEN effect dispatcher](../../../deeptutor/services/responsibility/effects_dispatcher.py) |
| Pending · GAP-13, GAP-40, GAP-50 | Occurrence ledger and responsibility inbox | Crash after computing a changed page baseline and before recording delivery. The same source change must produce one durable, reopenable notice. A harmless relative-time update should stay quiet. [AVEN occurrence store](../../../deeptutor/services/responsibility/occurrence_store.py) |
| Pending · GAP-07, GAP-08, GAP-15 | Existing computer profile, ownership and sandbox contracts | For each enabled provider, verify stop/restart persistence, session ownership, command limits and which route actually controls external writes. Show the active provider and last confirmed result in the existing responsibility detail. [AVEN computer runtime](../../../deeptutor/services/responsibility/computer_runtime.py) |

[intro]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/README.md
[workspace]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/mobile/src/workspace.tsx
[svc]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/service.ts
[actions]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/actions.ts
[google]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/packages/integrations/src/google.ts
[pdf]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/packages/integrations/src/pdf.ts
[worktest]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/tests/workflows.test.ts
[atest]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/tests/actions.test.ts
[gtest]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/tests/google-disposition.test.ts
[cards]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/mobile/src/thread-artifacts.tsx
[worker]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/worker.ts
[console]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/mobile/src/BrowserConsole.web.tsx
[verify]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/docs/VERIFICATION.md
[chat]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/conversation.ts
[model]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/tanstack-agent.ts
[db]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/db.ts
[rich]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/tests/rich-threads.test.ts
[notice]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/mobile/src/background-updates.tsx
[monitor]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/tests/monitor-recovery.test.ts
[lease]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/tests/prepare-lease-loss.test.ts
[browser]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/worker/src/browser.ts
[comp]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/docs/COMPUTER.md
[e2b]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/computer-e2b-desktop.ts
[e2bt]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/tests/computer-e2b-desktop.test.ts
[obot]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/tests/openbot.test.ts
[fin]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/server/src/engine/finance.ts
[stream]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/mobile/src/desktop-stream.tsx
[road]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/ROADMAP.md
[threads]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/mobile/src/threads.tsx
[cq]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/apps/mobile/src/conversation-queue.ts
[dem]: https://github.com/CopilotKit/openfuse/blob/67580f16059d9c10111db00768e8a235d06cafdc/docs/DEMO.md
