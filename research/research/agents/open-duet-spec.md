# OpenDuet (CopilotKit) — Product and technical specification

Research date **2026-11-21**. Early self-hosted template. GitHub HEAD `b32ec102d5ca9a872f09620e30076134c7b99621` includes its own OpenBot server snapshot. **CODE** denotes inspected source, **TEST** denotes inspected tests/results without an independent run, **OFF** denotes maintainer documentation and **GAP** denotes an unqualified claim. The vendor's five-screen exhibit was visually inspected. No reviewer live session, customer inbox, calendar or push device was connected. [Tenant package][tenant] · [Release description][intro] · [Vendor screenshot][screens]

## 1. Product overview and philosophy

OpenDuet is organized around three questions. Chat answers what needs the owner’s attention. Tasks shows what the assistant proposes, what is working and what is waiting on a person. Make holds outputs the owner can revisit. A triage reason explains why an email deserves attention, and **Start** turns it into delegated work. This transition matters because a periodic read has narrower authority than a user-accepted task. [Product surfaces][screens] · [Triage][triage] · [Offer intake][offer] · [Proactive restrictions][restriction]

## 2. Capability inventory and full user journey

| Stage | User-visible experience | Server contract and limits |
|---|---|---|
| First day | Set up the model and Intelligence project, open onboarding, connect or skip Google, and read the setup checklist. The initial greeting and available sources depend on configuration. | Docker, Bun, Node, a provider key and a licensed Intelligence project are documented prerequisites. The checklist reports ready, needs setup or untested, and gives admins more detailed remediation than a member. Presence of a key alone cannot mark the provider ready. [Setup][setup] · [Operator guide][intro] |
| Return next day | The first daily Chat open after the first day displays items needing a decision, items that can wait, calendar entries and sources it could not check. In the vendor exhibit, the studio owner sees a shipment question with a reason and a **Start** action. | The browser supplies a local calendar date, validated against the server clock. A dated claim and queued work let delivery continue if the browser closes and prevent two open clients from asking for the same daily brief. Manual brief requests are separate. [Morning claim][claim] · [Brief assembly][brief] · [Vendor screenshot][screens] |
| Hand off work | Start a brief row, accept a suggested task, or create a task yourself. Active and Up next separate delegated work from offers. Open the task thread to inspect its history. | Task origin and child thread are recorded. Suggestions support open, dismissed and started states. A task’s visible status is projected from persistent work, responses and outstanding input/approval. [Offers][offer] · [Task store][task] · [Task threads][threads] |
| Supply input or decide | Tap a suggested answer or type one, inspect the proposed reply, then approve or refuse the send. Returning later exposes needs-input, failed or ready-for-review states. | A reply chip sends user text. External dispatch uses a separate approval bound to an equivalent action, with decision/recovery records. The task can be retried or marked resolved. A review-ready task alone is insufficient evidence of external delivery. [Reply chips][chips] · [Approvals][approval] · [Reply integration tests][replytest] |
| Collect and organize | Reopen Tasks for the result, follow the task thread, or open a generated document/dashboard in Make. Archive a topical channel or browse Everything. | The Make page service stores content, versions and previews. Channel organization changes which context is visible. Third-party channel connections require separate authorization. [Pages][pages] · [App channels][channels] · [Make route][make] |

## 3. Agent intelligence and reasoning

Triage first runs narrow header/category rules that can classify a message as `can_wait`. Ambiguous items go to a model with the user’s identity/context and a structured decision that includes a reason. Each records who decided it. The application avoids relying on the sender being automated as a blanket low-priority signal. The brief caps an inbox scan at 50 and reports incomplete coverage when the available evidence exceeds the cap. Missing sources remain visible. [Triage][triage] · [Brief][brief]

| Published evaluation | What it establishes |
|---|---|
| Rules only, 62 synthetic messages | 12 decided, all correctly can-wait. The remaining 50 were left for a model. Selective accuracy has a different denominator from full-inbox accuracy. [Rules results][rules] |
| GPT-5.6-terra, 60 labelled messages | 25 of 26 alerts were correct, and all 25 labelled needs-you messages were flagged. Maintainer result on this corpus. [Terra results][terra] |
| Claude Sonnet 5.5, 62 labelled messages | 27 of 27 alerts were correct, and all 27 labelled needs-you messages were flagged. The differing input size precludes a controlled head-to-head ranking. [Sonnet results][sonnet] |

## 4. Memory and personalization

The system can use the owner’s description, saved preferences, prior thread, and answers to check-ins. Intelligence supplies managed threads/memory and optional Automatic Learning. The proactive runner is scoped to its user. Its schema caps newly proposed memory items at ten per run. A check-in has different tool authority from the preceding research pass. There is no independent measurement here of recall, cross-device deletion or preference adaptation quality. [Managed learning][learn] · [Proactive contracts][types] · [Restriction implementation][restriction]

## 5. Proactive intelligence

Operators can configure a research focus, interval and enabled state. At this pin the schema accepts **15–1,440 minutes**, default **240**. The store advances the next due time when claiming, including when an attempt later fails. Manual research also has a 10-minute repeat guard. Research can invoke granted non-destructive connector reads and own-memory recall. Unknown effects fail closed. A subsequent check-in can present stored offers only. Each research run can save up to five offers. The check-in can show fewer. A morning brief, a research sweep and an approved outbound action are three different triggers. [Schema and caps][types] · [Claim logic][store] · [Engine][engine] · [Tool restriction][restriction]

## 6. Autonomous execution, dependencies and recovery

The bundled runtime persists routine specifications and work claims. OpenDuet adds an application-level task projection and stable task/thread identity. An accepted offer creates work. Working, needs input, ready for review, failed and resolved states derive from actual records and conversation progress. An exhausted attempt and a user’s resolved mark retain different meanings. Closing the app does not cancel server work. A local dated brief is committed with its claim and can be drained by the engine. Push uses a separate transport that requires operational setup. [Routines store][routines] · [Task projection][task] · [Task integration tests][tasktest] · [Push adapter][push]

## 7. Computer and browser capabilities

When configured, the bundled OpenBot gateway governs remote browser, workspace and shell operations under the runtime’s identity and policy. The product explains how a user takes control to handle login or second factor. The proactive research identity is refused browser, computer and arbitrary app-write tools even when the main conversational Bot has them. Computer availability reflects deployment checks. A vendor screenshot of the Tasks page gives no evidence for working desktop credentials, host access, or successful takeover in a specific installation. [Computer gateway][computer] · [Proactive restrictions][restriction] · [Product description][intro]

## 8. Integrations and communication

Gmail and Calendar use the person’s authorized connection, and Google Workspace, governed MCP connectors, Composio and public web research each need their corresponding configuration and grants. The included fake Google server supplies an invented studio account/inbox and accepts test OAuth credentials. A demonstration using it establishes fixture behavior only. Public web research can use configured providers such as Parallel, Exa or Firecrawl. Slack and Teams are bundled OpenBot channel adapters. OpenDuet’s in-app channels organize context within its product. [Google fixture][fake] · [Web research provider guide][search] · [App channel implementation][channels] · [Credits and scope][intro]

## 9. Voice and multimodal interaction

Chat’s voice button transcribes speech into a message when a server-side transcription provider is configured. Reply chips are typed selections with bounded labels. The bundled runtime also contains voice-session routes. That code alone provides insufficient evidence for a deployed, full-duplex OpenDuet call with task delegation, successful interruption and resumable audio. **GAP** for those operations and voice quality. [Product feature inventory][intro] · [Reply implementation][chips] · [Runtime voice routes][voice]

## 10. Artifacts and knowledge management

Make lists produced objects by type. The vendor exhibit visibly includes dashboards, documents and a web page with previews and filters. OpenDuet stores page content, versions and previews in the application and tests round-tripping. Task completion can link to a thread or page. Delivery into a third-party account still requires a provider outcome. General multi-user collaborative editing remains **GAP**. [Vendor exhibit][screens] · [Pages][pages] · [Round-trip tests][pagetest]

## 11. User control and safety

A person can skip a connector, dismiss an offer, answer a specific question, refuse an action, resolve a task, or disable a research setting. A typed reply and an approval of a particular outward message are different decisions. The server restricts unattended tool offers and checks remote callbacks. The bundled gateway applies policy and audit around governed operations. The administrator’s access and deployment policy determine what is possible after the person starts a task. [Restriction code][restriction] · [Approval policy][policy] · [Credential storage][creds] · [Reply approval tests][replytest]

## 12. Architecture and qualification

**Product layer.** Tenant configuration supplies identity, agents and skills. OpenDuet modules implement setup, triage, briefs, suggestions, scoped channels, task status and Make. **Bundled runtime.** Hono/CopilotKit, agent runs over AG-UI, host/auth policy, credentials, DB work queue, browser gateway and delivery. **External dependencies.** Intelligence, model, active connector accounts and optional transcription, push or research providers. The vendored server can be inspected at this revision independently of changes in the upstream OpenBot distribution. [Product tenant][tenant] · [OpenDuet server modules][modules] · [Core database schema][db] · [Application task tests][tasktest]

## 13. Strengths and limitations

The brief says what could not be checked, caps work per run, and gives the person a reason to start a task. A user can see whether a suggestion, a task, a requested answer and a deliverable exist as distinct objects. A synthetic corpus with one persona cannot establish real-user interruption tolerance or accuracy across organizations. Provider outages, delivery timing, actual MFA handback and non-fixture Gmail sending remain untested here. [Corpus limitations][evals] · [First-open brief][brief] · [Provider fixture][fake]

**3P** A November 18 report on a separately versioned macOS desktop bundle described a repeated Start operation overwriting configuration and failing to boot the personal deployment. A separate open task-list proposal described a resolved task with an outstanding question offering the wrong row action. Neither report was reproduced here. The two cases motivate a restart preservation check at setup and an answer/resolve/reopen check in both Tasks and the child thread. [Desktop setup report](https://github.com/CopilotKit/OpenDuet/issues/110) · [Tasks list proposed fix](https://github.com/CopilotKit/OpenDuet/pull/109)

## 14. Lessons and acceptance criteria for AVEN

AVEN baseline `b16f374f78972e348d2e5270d06f994eee3b07d7`. The rows below propose qualification scenarios for its existing services.

**AVEN status.** Each row tracks the full acceptance case. The [AVEN gap register](../aven/agent-capability-gap-analysis.md#46-build-status-by-gap) records implemented parts, their limits and supporting evidence.

| AVEN status | Existing AVEN owner | Qualification to add |
| --- | ---|---|
| Pending · GAP-11, GAP-33, GAP-46 | Responsibility occurrences and inbox | Seed needs-attention/can-wait/unavailable cases. Report alert precision, recall, source coverage and unclassified items. Race two clients on the same local date and require one durable brief. [AVEN occurrences](../../../deeptutor/services/responsibility/occurrence_store.py) |
| Pending · GAP-02, GAP-04, GAP-12 | Responsibility effect dispatcher | Give a proactive reader access to source evidence, then submit an attempted write during research. Verify a refusal. Accept the suggestion as a person and require the exact reviewed action before external dispatch. [AVEN effect owner](../../../deeptutor/services/responsibility/effects_owner.py) |
| Pending · GAP-23, GAP-36 | Durable work plus Companion/Partner delivery | Reopen after a task question and answer once from a second client. Show the same task, prior evidence and final receipt through the existing detail/history surface. Aggregate unresolved sources separately from confirmed success. [AVEN ledger](../../../deeptutor/services/responsibility/ledger.py) |

[intro]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/README.md
[tenant]: https://github.com/CopilotKit/OpenDuet/tree/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/examples/openduet
[screens]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/docs/images/openduet-screens.png
[triage]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/triage.ts
[offer]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/offers.ts
[restriction]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/proactive/restriction.ts
[setup]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/setup.ts
[claim]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/channels/morning-brief.ts
[brief]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/brief.ts
[task]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/task-store.ts
[threads]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/task-threads.ts
[chips]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/replies.ts
[approval]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/approvals/service.ts
[replytest]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/tests/openduet-reply-approval.integration.test.ts
[pages]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/pages.ts
[channels]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet/channels.ts
[make]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/app/src/routes/_authed/_app/make.tsx
[rules]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/evals/triage/results-rules-only.md
[terra]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/evals/triage/results-gpt-5.6-terra.md
[sonnet]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/evals/triage/results-claude-sonnet-5-5.md
[learn]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/docs/automatic-learning.md
[types]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/proactive/types.ts
[store]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/proactive/store.ts
[engine]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/proactive/engine.ts
[routines]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/routines/store.ts
[tasktest]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/tests/openduet-tasks.integration.test.ts
[push]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/delivery/push.ts
[computer]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/computer/gateway.ts
[fake]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/scripts/fake-google/server.ts
[search]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/docs/web-research.md
[voice]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/voice/session-routes.ts
[pagetest]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/tests/openduet-page-roundtrip.test.ts
[policy]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/approvals/policy.ts
[creds]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/credentials.ts
[modules]: https://github.com/CopilotKit/OpenDuet/tree/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/openduet
[db]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/openbot/server/src/db/schema/core.ts
[evals]: https://github.com/CopilotKit/OpenDuet/blob/b32ec102d5ca9a872f09620e30076134c7b99621/evals/triage/README.md
