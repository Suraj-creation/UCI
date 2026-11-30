# Cross-Agent Capability Comparison

**Research date** 2026-11-21. Status applies to the named product, supported environment and operation. The linked specs carry availability, provenance, source pin, observed UX and missing evidence. The normalized terms are in the [capability taxonomy](agent-capability-taxonomy.md), with all evidence lanes described in the [source registry](sources-and-evidence.md).

## Classification legend

| Code | Meaning |
|---|---|
| AV | Available and behavior observed in a bounded live/independent run. See the spec for whose run and what was exercised. |
| AD | Available according to official material or the documented public code path. |
| AR | Available with material plan, role, device, region or configuration restrictions. |
| EX | Beta, preview, research or development template. |
| PA | Partial experience, adjacent mechanism, or restricted implementation narrower than the row. |
| AN | Announced or planned. |
| NA | Explicitly absent or outside the product's stated scope. |
| UN | Evidence insufficient to determine availability. |

An `AV` cell indicates evidence for a named observed behavior. Some `AR` or `EX` cells also have hands-on demonstrations. The readiness assessment treats production dependencies, source-backed implementations, fixtures and live deployments independently.

## Matrix A — Commercial personal agents

| Capability | [Dots](agents/chatgpt-dots-spec.md) | [Grok Bot](agents/grok-agents-spec.md) | [Claude Duet](agents/claude-duet-spec.md) | [Gemini Tasks](agents/gemini-spark-spec.md) | [Meta Muse](agents/meta-muse-spec.md) | [MS Autopilot](agents/microsoft-scout-autopilot-spec.md) | [Perplexity](agents/perplexity-personal-computer-spec.md) |
|---|---|---|---|---|---|---|---|
| Persistent identity · A1 | AV | AD | EX | PA | AD | EX | AR |
| Cross-channel continuity · A2 | AR | AD | EX | PA | AR | EX | AR |
| Long-term memory · A3–A7 | AD | AD | EX | PA | AD | EX | EX |
| Proactive research/triage · B1 | AD | AD | EX | PA | AD | EX | PA |
| Background execution · B5 | AV | AV | EX | AD | AD | EX | AD |
| Persistent responsibility · B4 | AD | AD | PA | PA | AD | EX | PA |
| Task scheduling · B3 | AV | AV | EX | AR | AD | EX | AD |
| App/event monitoring · B2 | AR | AR | PA | AR | PA | PA | AR |
| Cloud browser · D1 | AV | AV | EX | AR | AD | EX | AR |
| Computer/terminal · D3/D6 | AD | AV | EX | AR | AD | EX | AR |
| Local-device access · D4 | AR | AR | UN | AR | AR | PA | AR |
| Human browser takeover · D2 | AV | AD | PA | AR | AD | EX | AR |
| Voice interaction · E6 | AR | AD | PA | PA | AR | UN | PA |
| Multimodal inputs · E7 | AR | AD | EX | AD | AD | EX | AD |
| Agent delegation · C1 | AD | AD | UN | UN | UN | UN | AD |
| Multi-agent coordination · C2 | PA | AD | UN | UN | UN | UN | AD |
| Distinct specialist identities · C3 | EX | AR | UN | UN | UN | EX | UN |
| Email integration · E1 | AR | AV | EX | AR | AD | EX | AD |
| Calendar integration · E2 | AR | AD | EX | AR | AD | EX | AD |
| Messaging integration · E3 | AR | AD | PA | PA | AD | EX | AR |
| Plugins and MCP · E4 | AR | AD | EX | AR | AD | EX | AR |
| Artifacts and files · F1/F2 | AD | AD | EX | AD | AD | EX | AD |
| Collaborative editing · F3 | AR | PA | PA | PA | UN | EX | PA |
| Exact approvals · G1/G2 | AR | AV | EX | AR | AR | EX | AR |
| Stop/recovery controls · G8/H1 | AD | AD | EX | AR | AR | EX | AR |
| Enterprise governance · G10 | AR | AR | AN | UN | UN | EX | AR |

## Matrix B — Self-hosted projects and runtimes

| Capability | [OpenDots](agents/open-dots-spec.md) | [OpenFuse](agents/open-fuse-spec.md) | [OpenDuet](agents/open-duet-spec.md) | [OpenBot](agents/openbot-runtime-spec.md) | [OpenClaw](agents/openclaw-spec.md) | [Hermes](agents/hermes-agent-spec.md) |
|---|---|---|---|---|---|---|
| Persistent identity · A1 | EX | EX | EX | AR | AD | AD |
| Cross-channel continuity · A2 | PA | UN | EX | PA | AD | AD |
| Long-term memory · A3–A7 | EX | PA | EX | AD | AD | AD |
| Proactive research/triage · B1 | PA | EX | EX | AR | AR | PA |
| Background execution · B5 | EX | EX | EX | AD | AD | AD |
| Persistent responsibility · B4 | PA | EX | PA | AD | PA | PA |
| Task scheduling · B3 | EX | EX | EX | AD | AD | AD |
| App/event monitoring · B2 | PA | EX | PA | AD | AD | PA |
| Cloud browser · D1 | EX | EX | EX | AD | AD | AR |
| Computer/terminal · D3/D6 | EX | EX | EX | AD | AD | AD |
| Local-device access · D4 | UN | UN | UN | PA | AR | AR |
| Human browser takeover · D2 | PA | EX | EX | AD | PA | PA |
| Voice interaction · E6 | EX | AN | PA | PA | AD | AD |
| Multimodal inputs · E7 | PA | PA | PA | AD | AD | AD |
| Agent delegation · C1 | PA | PA | EX | AD | AD | AD |
| Multi-agent coordination · C2 | PA | UN | EX | AD | AD | AD |
| Distinct specialist identities · C3 | EX | UN | PA | AD | PA | PA |
| Email integration · E1 | UN | EX | EX | AR | AR | AR |
| Calendar integration · E2 | UN | EX | EX | AR | AR | AR |
| Messaging integration · E3 | EX | UN | EX | AD | AD | AD |
| Plugins and MCP · E4 | EX | EX | EX | AD | AD | AD |
| Artifacts and files · F1/F2 | EX | EX | EX | AD | AD | AD |
| Collaborative editing · F3 | EX | PA | EX | PA | UN | UN |
| Exact approvals · G1/G2 | EX | EX | EX | AD | AR | AR |
| Stop/recovery controls · G8/H1 | EX | EX | EX | AD | AD | AD |
| Enterprise governance · G10 | NA | NA | NA | AR | PA | UN |

## Matrix C — Additional researched agents and workspaces

| Capability | [Poke](agents/additional-agent-specs.md#poke--a-personal-assistant-inside-messaging) | [Manus Cue](agents/additional-agent-specs.md#manus-cue--agents-with-their-own-communication-and-spending-identities) | [Instinct](agents/additional-agent-specs.md#instinct--personal-and-group-agents-over-text-and-calls) | [Genii](agents/additional-agent-specs.md#genii--hosted-messaging-product-and-open-community-edition) | [Buzz](agents/additional-agent-specs.md#buzz-by-block--a-workspace-shared-by-humans-and-agents) |
|---|---|---|---|---|---|
| Persistent identity · A1 | AD | EX | EX | EX | AR |
| Cross-channel continuity · A2 | AD | EX | EX | EX | PA |
| Long-term memory · A3–A7 | PA | UN | PA | EX | PA |
| Proactive research/triage · B1 | PA | UN | PA | EX | UN |
| Background execution · B5 | AD | EX | PA | EX | PA |
| Persistent responsibility · B4 | PA | PA | UN | PA | PA |
| Task scheduling · B3 | AD | UN | UN | EX | PA |
| App/event monitoring · B2 | AD | UN | PA | EX | PA |
| Cloud browser · D1 | UN | EX | EX | EX | UN |
| Computer/terminal · D3/D6 | UN | EX | EX | EX | PA |
| Local-device access · D4 | UN | UN | UN | UN | PA |
| Human browser takeover · D2 | UN | UN | UN | UN | UN |
| Voice interaction · E6 | PA | EX | EX | EX | PA |
| Multimodal inputs · E7 | PA | EX | EX | EX | PA |
| Agent delegation · C1 | PA | EX | UN | EX | AD |
| Multi-agent coordination · C2 | UN | EX | EX | EX | AD |
| Distinct specialist identities · C3 | UN | EX | EX | EX | AD |
| Email integration · E1 | AD | EX | EX | EX | UN |
| Calendar integration · E2 | AD | UN | EX | EX | UN |
| Messaging integration · E3 | AD | EX | EX | EX | AD |
| Plugins and MCP · E4 | AD | UN | PA | EX | AD |
| Artifacts and files · F1/F2 | PA | EX | PA | EX | AD |
| Collaborative editing · F3 | UN | UN | UN | UN | PA |
| Exact approvals · G1/G2 | UN | EX | EX | EX | AD |
| Stop/recovery controls · G8/H1 | PA | UN | UN | EX | AD |
| Enterprise governance · G10 | UN | UN | UN | UN | PA |

### Boundary notes for reading the matrices

- **Dots.** The supplied account directly observed creation, navigation, a public page and custody. Scheduling evidence is a separate independent test. Event monitoring is officially documented for supported apps. Personal plan, workspace controls, texting beta and specialist pilots have different access paths. [Dots](agents/chatgpt-dots-spec.md).
- **Grok.** Bot 1.0 is the persistent product. Consumer Grok Automations handle scheduled or Gmail-triggered fresh tasks. Bot routines, main Bot initiative, group/team behavior and the developer multi-agent API have distinct rules. The latter establishes no consumer Bot routing guarantee. [Grok](agents/grok-agents-spec.md).
- **Duet.** US invitation and plan gates stay in the matrix despite external observations. Chat channels, Tasks for open decisions, Make for editable output and owner completion each give different evidence. Cowork scheduling and the Managed Agents API have their own scope. [Duet](agents/claude-duet-spec.md), [Adjacent Anthropic surfaces](agents/additional-agent-specs.md#anthropic-cowork-and-managed-agents--recurring-sessions-and-developer-infrastructure).
- **Gemini.** Former Spark is now Task mode. Plan determines max active schedules, email/world triggers and time options. Local Chrome browsing with a user grant and remote browser/desktop control have different display and fallback semantics. Local Chrome is the narrow device capability behind its AR cell. [Gemini](agents/gemini-spark-spec.md).
- **Muse, Autopilot and Perplexity.** Muse exposes a Mac bridge, governed browser/access controls and mutable memory files. Frontier Public Autopilot is tenant-gated and provides managed work identity and policy. Its documented device Edge path has narrower scope than local files and desktop apps. Perplexity's cloud Computer, Personal desktop host, and Local/Hybrid/Portable inference have different runtime and capability gates. Brain is a research preview. [Muse](agents/meta-muse-spec.md), [Autopilot](agents/microsoft-scout-autopilot-spec.md), [Perplexity](agents/perplexity-personal-computer-spec.md).
- **CopilotKit apps.** Experimental app surfaces have scoped paths in the pins. OpenDots' recordings show specific Page/browser/voice flows. OpenFuse has different Docker, Playwright and E2B evidence. OpenDuet uses a fake Google default and labeled proactive tests. OpenBot now exposes goals, scheduled/event routines and check-in offers. The public frontend pin does not pin its deployed server image digest. [OpenDots](agents/open-dots-spec.md), [OpenFuse](agents/open-fuse-spec.md), [OpenDuet](agents/open-duet-spec.md), [OpenBot](agents/openbot-runtime-spec.md).
- **OpenClaw and Hermes.** Interfaces and host/tool access are set by the operator. OpenClaw now uses shared SQLite automation state. Sender admission and device-node pairing are distinct. Hermes' current scope separates the run result and notification delivery, with a targeted fixture test of the SQLite delivery queue. [OpenClaw](agents/openclaw-spec.md), [Hermes](agents/hermes-agent-spec.md).
- **Supplemental agents.** Cue and Instinct's invited flows have specific account/access limits. Genii's hosted launch and Community Edition are independently scoped. Buzz is a team relay workspace with selectable agent harnesses, so tools and local file access depend on the attached runtime. Its platform huddles give the partial voice status. [Additional specifications](agents/additional-agent-specs.md).

### Adjacent surfaces

| Surface | Qualified comparison dimension | Gap for a personal agent |
|---|---|---|
| Apple Siri AI beta | Supported OS/device plus iCloud conversation continuity and screen/camera context in the staged rollout. | Generic background responsibility, connected event scheduler and isolated browser are unverified. [Siri AI](agents/additional-agent-specs.md#apple-siri-ai--an-os-integrated-assistant-in-beta) |
| Claude Cowork | Independent scheduled sessions, cloud continuations and enabled connectors with regional/admin gates. | A periodic Cowork session has its own lifecycle. Duet owns personal proactive follow-through. [Cowork](agents/additional-agent-specs.md#anthropic-cowork-and-managed-agents--recurring-sessions-and-developer-infrastructure) |
| Claude Managed Agents | Developer session events, steering, sandbox and tool configuration. | User memory, responsibility intake, approval and delivery depend on the integrating application. [Managed Agents](agents/additional-agent-specs.md#anthropic-cowork-and-managed-agents--recurring-sessions-and-developer-infrastructure) |
| Google Antigravity and other developer harnesses | Tool execution, development-environment policy, subagents and skills. | Consumer entitlements, background initiative and destination approvals require product evidence. [Developer references](agents/additional-agent-specs.md#google-antigravity-gemini-spark-and-adjacent-coding-tools) |

## Capability approaches worth studying

| Capability | Reference and the design decision it demonstrates | Verification boundary |
|---|---|---|
| Persistent identity and cross-channel return | Dots uses a single owner relationship with channel-local transcripts plus shared context. Autopilot ties a work agent to a separately governed identity. | Check audience and linked principal independently. [Dots](agents/chatgpt-dots-spec.md), [Autopilot](agents/microsoft-scout-autopilot-spec.md) |
| Memory write and retrieval | Hermes profile files with bounded injection and database search. OpenClaw supports source-backed retrieval and explicit operator configuration. | Optional Hermes approval applies to the memory tool path. Derived copies and direct filesystem access need their own policy. [Hermes](agents/hermes-agent-spec.md), [OpenClaw](agents/openclaw-spec.md) |
| Inspectable memory and graph | Muse surfaces editable memory files. Perplexity Brain lets an eligible user inspect more structured source-linked context. | Brain is preview, and neither evidence path proves complete erasure of all derivatives. [Muse](agents/meta-muse-spec.md), [Perplexity](agents/perplexity-personal-computer-spec.md) |
| Proactivity and relevant interrupts | OpenDuet publishes labeled fixture results for a constrained read-only check-in. Duet offers cadence and topic settings. Grok initiative uses a primary-Bot offer. | Fixture scores are not real user interrupt precision. Measure false interruptions, quiet runs and misses. [OpenDuet](agents/open-duet-spec.md), [Duet](agents/claude-duet-spec.md), [Grok](agents/grok-agents-spec.md) |
| Scheduled and event-bound work | Tasks makes plan-specific triggers and skipped-run behavior explicit. OpenClaw keeps schedule, queue and runs visible. | Schedules, event delivery and proactive relevance are different outcomes. [Gemini](agents/gemini-spark-spec.md), [OpenClaw](agents/openclaw-spec.md) |
| Durable obligations and background recovery | Dots uses linked Work/Codex tasks. OpenFuse exposes scope, checkpoints, approval and uncertain state. Hermes's delivery queue distinguishes failed and unknown. | Each scope has different restart and stop support. A worker completion is separate from an external effect or delivery. [Dots](agents/chatgpt-dots-spec.md), [OpenFuse](agents/open-fuse-spec.md), [Hermes](agents/hermes-agent-spec.md) |
| Hosted vs local execution | Perplexity exposes host-linked, cloud, Hybrid, Local and Portable placement with device and app constraints. Dots and Muse have separate host grants. | Verify whether inference, file access, browser sign-in and control each stay within the selected boundary. [Perplexity](agents/perplexity-personal-computer-spec.md), [Dots](agents/chatgpt-dots-spec.md), [Muse](agents/meta-muse-spec.md) |
| Browser custody and credential handling | Dots' explicit take/return and model-blind private sign-in option. Perplexity uses separate cloud takeover and saved-login review. | Validate action fencing and expired session. Saved credential and browser cookies have separate revocation. [Dots](agents/chatgpt-dots-spec.md), [Perplexity](agents/perplexity-personal-computer-spec.md) |
| Voice and multimodal continuity | Dots has call plus text, Muse has interruptible voice and avatars, and Cue or Instinct can receive dedicated phone input under their access rules. | Measure mic/call lifetimes independently from an ongoing assigned task, and verify safe audience and the transcript policy. [Dots](agents/chatgpt-dots-spec.md), [Muse](agents/meta-muse-spec.md), [Additional agents](agents/additional-agent-specs.md) |
| Delegation and distinct identity | OpenBot documents typed, capped delegation. Dots exposes the child thread and original environment. Buzz demonstrates actor-signed thread handoff. | Coordinator behavior, downstream grants and return delivery need evidence. An agent acting in a channel is not a tenant identity by itself. [OpenBot](agents/openbot-runtime-spec.md), [Dots](agents/chatgpt-dots-spec.md), [Buzz](agents/additional-agent-specs.md#buzz-by-block--a-workspace-shared-by-humans-and-agents) |
| Email, calendar and connector consent | Grok scopes draft/send by initiator and distinguishes Gmail triggers, incoming data and Bot routines. Dots separates service grants from messaging identity. Poke Recipes expose the required connected integration. | Validate the intended account and specific read/write operation with live receipts. [Grok](agents/grok-agents-spec.md), [Dots](agents/chatgpt-dots-spec.md), [Poke](agents/additional-agent-specs.md#poke--a-personal-assistant-inside-messaging) |
| Artifacts and collaboration | Duet separates Tasks and editable Make output. Dots can be invited into Space, and OpenDots uses page-scoped chat and approvals. | Opening, editing and sharing an artifact each need the correct scope and version. [Duet](agents/claude-duet-spec.md), [Dots](agents/chatgpt-dots-spec.md), [OpenDots](agents/open-dots-spec.md) |
| Exact approval and no silent resend | OpenFuse and OpenBot disclose action and revision concepts. Dots layers Automatic Review, service permission and custom rules. Duet can defer a decision while other work proceeds. | Evidence for a dispatcher differs from the model's interpretation. Expired or changed decisions need a new scope check. [OpenFuse](agents/open-fuse-spec.md), [OpenBot](agents/openbot-runtime-spec.md), [Duet](agents/claude-duet-spec.md), [Dots](agents/chatgpt-dots-spec.md) |
| Enterprise governance and egress | Autopilot documents work identity, retention controls and limited DLP/eDiscovery preview. Muse has Sentinel-mediated egress. Grok Enterprise documents monitoring and retention. | Validate exact environment, product maturity, audit lag and every revocation path. [Autopilot](agents/microsoft-scout-autopilot-spec.md), [Muse](agents/meta-muse-spec.md), [Grok](agents/grok-agents-spec.md) |
| Usage accounting and evidence | OpenFuse labels live, fixture and unrun by operation. Grok, Duet and Perplexity document runtime budgets and user-visible limits. | Track empty-run cost, exhaustion and unknown liability by scope as features become unattended. [OpenFuse](agents/open-fuse-spec.md), [Grok](agents/grok-agents-spec.md), [Duet](agents/claude-duet-spec.md), [Perplexity](agents/perplexity-personal-computer-spec.md) |

## What the comparative test actually measured

AIMultiple ran two scheduled jobs each weekday on Dots, Grok Bot, Claude Duet and Hermes. Dots and Grok ran all 18 scheduled jobs in the reported period. Their watch recall was 21/47 and 22/47 on the test's preliminary item set. Duet reported 12/47 and Hermes 24/47, with Hermes producing many more listed candidates and longer report latency in that setup. This supports a narrow finding about those jobs, dates, models and source access. Task chain completion, proactive interruption quality and incident rates remain open. [AIMultiple benchmark](https://aimultiple.com/always-on-agents).

## What this changes for AVEN

[AVEN implementation status](aven/implementation-status.md) tracks which applications of this research are done or pending on `work`.

The strongest useful comparison is the return path after the user leaves, with one scope, source provenance, trustworthy partial/blocked status, exact decisions and a verifiable result. AVEN already has the native tracking, effective controls and fixture evidence to support this direction. The main work is a named real workload and delivery path with production qualification. [AVEN inventory](aven/existing-capability-inventory.md), [Gap analysis](aven/agent-capability-gap-analysis.md), [Roadmap](aven/recommended-capability-roadmap.md).
