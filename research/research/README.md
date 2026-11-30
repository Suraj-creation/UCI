# Persistent Personal-Agent Research for AVEN

**Research date** 2026-11-21 · **AVEN source** `b16f374f78972e348d2e5270d06f994eee3b07d7`.

This research package maps what personal agents can do, how a person sets up and controls each workflow, and what AVEN can build on. The existing provider files carry the journeys, technical evidence, constraints and acceptance scenarios together. Poke, Cue, Instinct, Genii, Buzz and adjacent platforms remain in the existing supplementary file.

For the current `work` branch, start with [AVEN implementation status](aven/implementation-status.md). The inventory, gap register, roadmap and UX spec show checked and pending work. Each provider spec links its AVEN acceptance cases to the gap register.

## Findings

- **Agent UX depends on what the person returns to.** Dots and Claude Duet keep a persistent relationship while work and decisions have separate places to return. Dots exposes child Work/Codex threads and computer custody. Duet separates pending decisions in Tasks, editable outputs in Make, and owner-confirmed completion. [Dots](agents/chatgpt-dots-spec.md), [Duet](agents/claude-duet-spec.md).
- **The provider surfaces have changed.** Gemini Spark is now Task mode. Microsoft Scout became Autopilot under Frontier Public. Grok Bot reached 1.0 alongside separate consumer Automations and developer multi-agent tooling. Perplexity offers cloud, device-linked, and hardware-dependent local execution. [Gemini Tasks](agents/gemini-spark-spec.md), [Autopilot](agents/microsoft-scout-autopilot-spec.md), [Grok](agents/grok-agents-spec.md), [Perplexity](agents/perplexity-personal-computer-spec.md).
- **The technical evidence varies by operation.** Eight public source bases were pinned. The specs identify real source paths, static tests, vendor demos, fixtures and narrow executed checks. OpenBot's public client/API and separately delivered backend images have different version evidence. Hermes' delivery tests verify uncertain-versus-retried notification behavior in temporary SQLite. [Source registry](sources-and-evidence.md#pinned-public-source).
- **AVEN already has the authority and recovery foundation.** Coworker, scoped drafts, the responsibility ledger, exact approval, original-operation reconciliation, governed memory, and bounded computer supervision are present. Some paths have packaged browser evidence with native HTTP and SQLite. The responsibility profile defaults to off, and the worker, effect and browser qualifications are specific to their evaluated scopes. [Inventory](aven/existing-capability-inventory.md), [Readiness](aven/production-readiness-assessment.md).
- **AVEN has a first private study-review pilot, browser Continue and scoped Study Suggestions.** The current implementation and evidence cover one conversation per review and two suggestion inputs. Real suggestion usefulness, wider workloads and production rollout remain pending. [Roadmap](aven/recommended-capability-roadmap.md).

## Provider specifications

| Product | What to read it for |
|---|---|
| [ChatGPT Dots](agents/chatgpt-dots-spec.md) | F01–F24 crosswalk, supplied signed-in onboarding and browser takeover, delegated task lifecycle and current permissions. |
| [Grok Agents](agents/grok-agents-spec.md) | Bot 1.0, initiative, routines, consumer Automations, team/meeting control, Vault, API and approval expiry. |
| [Claude Duet](agents/claude-duet-spec.md) | Invite-to-first-brief journey, Tasks and Make, background review and merchant/payment lifecycle. |
| [Gemini Spark / Tasks](agents/gemini-spark-spec.md) | November Task transition, editing, local and remote execution, scheduled triggers, email input and capacity. |
| [Meta Muse](agents/meta-muse-spec.md) | Commerce approvals and memory files, voice, dedicated email, Spaces, compute boundaries and egress. |
| [Microsoft Autopilot / Scout](agents/microsoft-scout-autopilot-spec.md) | Enterprise rollout, recurring work, first-run controls, scoped agent identity, audits and offboarding. |
| [Perplexity Computer](agents/perplexity-personal-computer-spec.md) | Cloud Desktop, Personal Computer, local and hybrid inference, Portable, Automations and Brain. |
| [OpenDots](agents/open-dots-spec.md) | Named coworker UX, page-scoped collaboration, source evidence and recorded demos. |
| [OpenFuse](agents/open-fuse-spec.md) | Plan revisions, approvals, checkpoint recovery, uncertain effects and runtime-specific verification. |
| [OpenDuet](agents/open-duet-spec.md) | Task and Make UX, read-only proactive triage, offers, controlled mail and published evaluation. |
| [OpenBot](agents/openbot-runtime-spec.md) | Product, runtime and API boundaries, authenticated goals, routines, approval and supervisor evidence. |
| [OpenClaw](agents/openclaw-spec.md) | Operator onboarding, sender/node pairing, current SQLite schedules, memory and delivery. |
| [Hermes Agent](agents/hermes-agent-spec.md) | Source trace of profile memory, retrieval, skills, cron, browser and SQLite delivery verification. |
| [Additional agents and adjacent products](agents/additional-agent-specs.md) | Poke, Manus Cue, Instinct, hosted and community Genii, Buzz, Siri AI, Claude Cowork/Managed Agents and Antigravity. |

## Comparison and application to AVEN

| Document | Purpose |
|---|---|
| [Capability taxonomy](agent-capability-taxonomy.md) | 50 definitions, evidence tags and maturity boundaries. |
| [Cross-agent comparison](agent-ecosystem-comparison.md) | Common capability matrices, status caveats and operation-specific design patterns. |
| [Sources and evidence](sources-and-evidence.md) | Decisive official sources, public pins, verification methods and unresolved conflicts. |
| [Next-generation capabilities](next-generation-capabilities.md) | Published research and proposed AVEN experiments on proactive quality, trustworthy execution, memory and handoff. |
| [Existing AVEN inventory](aven/existing-capability-inventory.md) | Source and UX paths, verified fixtures and open production requirements across the 50 capabilities. |
| [Gap analysis](aven/agent-capability-gap-analysis.md) | Traced current behavior, learning and artifact seams, 41-row provider comparison, GAP-01–53 and the limiting rules. |
| [Architecture opportunities](aven/architecture-opportunities.md) | How to compose the existing native owner, workers, effects, scopes, artifacts and notifications. |
| [Recommended roadmap](aven/recommended-capability-roadmap.md) | Build order (My Agents safety fix, study review, shadow then visible offers, research and formats, CLI delegation, cohorts) with architecture options and acceptance. |
| [Coworker product and UX spec](aven/coworker-product-and-ux-spec.md) | Proposed experiences for cross-device continuity, study reviews, proactive learning help, contextual research, one result in many formats and CLI delegation, ready for visual design. |
| [Production readiness](aven/production-readiness-assessment.md) | Fresh Windows verification, historical packaged results and the failure catalogue. |

## Evidence boundary

Public websites, documentation, vendor recordings and pinned source were the research inputs. The current in-app browser connection timed out. Signed-in Dots findings come from the supplied November 20 walkthrough. Other closed-product conclusions use publicly accessible or attributed observations. The specs identify which connected services, plans and state transitions still need a controlled account.

The fresh local AVEN HTTP phase passed 39 tests. The adjacent application and service selection passed 440 with four skipped. The broader responsibility sweep passed 930 with eight failures and 29 skips. Its failures involved two Windows symlink privilege cases and six planner-worker cases involving Windows sockets or POSIX-only operations. The [readiness record](aven/production-readiness-assessment.md#current-verification-at-the-checkout) specifies the selections and applicable boundaries.

The [original Dots reference](../chatgpt-dots-product-and-technical-spec.md) remains the source of the historical walkthrough. The [updated Dots specification](agents/chatgpt-dots-spec.md#2-capability-inventory-and-f01f24-reconciliation) reconciles its feature IDs with current official material.
