# Agent Capability Taxonomy

**Research date** 2026-11-21. These 50 definitions normalize the [provider comparison](agent-ecosystem-comparison.md) and the [AVEN inventory](aven/existing-capability-inventory.md). Assess an operation in an identified product, release, client/runtime, account scope and configuration.

## Evidence classes

| Tag | Evidence |
|---|---|
| OFF | Official product documentation, announcement, design disclosure, release note or help material. |
| REPO-DOC | Maintainer-authored source documentation, including claims of observed runs. |
| CODE | Inspected implementation at a named revision. A pin identifies the reviewed source scope. |
| TEST | Inspected test definition or executed result. The spec says which, and names environment and fixture/live dependencies. |
| DEMO | A specific vendor illustration, session recording, or interactive exhibit observed during review. |
| LIVE | Product activity observed with a real accessible session and the specific operation exercised. The observer/date are named. |
| 3P | Independent reporting, a user account, or a specific benchmark. |
| 3P-S | Discovery survey signal with weak verification. |
| RESEARCH | Original paper, evaluation or standards specification. |
| INF | Explanation or proposed product/architecture implication derived from evidence. |
| GAP | Insufficient evidence for the claim or operation. |

Code, an enabled UI, test definitions, a provider's acceptance report and a real live run answer different questions. Treat a public app/client pin and a server image tag or deployed vendor model as separate version observations.

## Status classes

`AV` available with bounded live or independent verification · `AD` officially documented availability · `AR` available with restrictions · `EX` experimental or preview · `PA` partial in the named scope · `AN` announced or planned · `NA` explicitly absent/out of scope · `UN` insufficient evidence. See [comparison legend](agent-ecosystem-comparison.md#classification-legend). The [AVEN inventory](aven/existing-capability-inventory.md) uses implementation statuses and names whether a frontend is wired to a running backend, fixture, or normal path.

## Maturity ladder

| Level | Name | Minimum evidence |
|---|---|---|
| M0 | Absent | Scoped implementation/documentation review identifies an explicitly unsupported operation. |
| M1 | Designed | Spec, schema or architectural seam without an executing path for this operation. |
| M2 | UI-only | Visible affordance with stubbed or unavailable executing path. |
| M3 | Backend-functional | Working end-to-end behavior with real or faithful-fake dependencies for the named operation. |
| M4 | Verified | Recorded operation against the dependencies required for the exact evaluated scope, with identified environment, accounts, date and revision. |
| M5 | Production-qualified | M4 plus failure and authority tests, observability, supported recovery/rollback and measured reliability for the deployed scope. |

For example, a native browser and SQLite can verify AVEN's tracking lifecycle in its declared evaluation profile. The same session's fake send yields fixture evidence for exact effect review and dispatch. A real email effect requires provider and recipient confirmation. [AVEN readiness evidence](aven/production-readiness-assessment.md).

## A. Identity, continuity, memory

| ID | Capability | Definition | Minimum evidence to claim "available" |
|---|---|---|---|
| A1 | Persistent identity | A durable named agent whose identity, instructions and state survive sessions and devices | Server-side agent identity survives restart and is reachable from at least two surfaces |
| A2 | Cross-channel continuity | Shared relevant context across app, messaging or voice with each audience preserved | Same scoped identity/task followed across two surfaces with audience checked |
| A3 | Core (profile) memory | Small, always-injected user/environment facts | Bounded write, read, edit and delete paths with a defined injection point |
| A4 | Episodic memory | Searchable record of past interactions | Index + retrieval + provenance back to source turn |
| A5 | Semantic/procedural memory | Distilled facts and reusable skills | Creation trigger, storage, retrieval, versioning/rollback |
| A6 | Memory governance | Per-item correction, deletion, provenance, scoping, write-time validation | Per-item deletion and an audit of writes |
| A7 | User model / standing intents | Evolving preferences and prospective commitments | Stored intents that fire without a new prompt |

## B. Initiative and autonomy

| ID | Capability | Definition | Minimum evidence |
|---|---|---|---|
| B1 | Proactive discovery | Agent finds items needing attention without a prompt | Trigger, ranking, suppression, delivery and measured precision |
| B2 | Event monitoring | Reacts to external events (webhook, mail arrival, page change) | Event ingestion path + dedupe + latency measurement |
| B3 | Scheduled work | Saved one-shot or recurring tasks run unattended | Persistent schedule store with missed-run handling and history |
| B4 | Persistent responsibilities | Long-lived goals with lifecycle (proposed → active → paused → done) | Ledger with states, owner, due, evidence, closure verification |
| B5 | Background execution | Work continues with all client surfaces closed | Worker outlives the session and supports resume after restart |
| B6 | Task decomposition & dependencies | Plan with ordered/parallel steps and checkpoints | Persisted plan, step status, retry/cancel |
| B7 | Completion verification | Agent checks outcome against success criteria | Explicit criteria + verification step + failure path |
| B8 | Adaptive follow-up | Nudges stalled threads, escalates, backs off | Policy for cadence and back-off, user-visible |

## C. Delegation

| ID | Capability | Definition | Minimum evidence |
|---|---|---|---|
| C1 | Sub-agent delegation | Spawns scoped workers for parallel/long subtasks | Typed task contract, depth/fan-out caps and result return |
| C2 | Multi-agent coordination | Several named agents collaborate | Routing rule, ownership, handoff, conflict handling |
| C3 | Specialist/organisational agents | Agents with their own org identity and role | Distinct identity, credentials and scoped access |

## D. Execution surfaces

| ID | Capability | Definition | Minimum evidence |
|---|---|---|---|
| D1 | Cloud browser | Agent-controlled browser with persistent profile | Session ownership, profile persistence, screenshot/snapshot |
| D2 | Human takeover | User takes and returns control | Custody states and refusal of agent actions during human control |
| D3 | Cloud computer / terminal | Shell + filesystem in an isolated environment | Isolation tech, egress policy, persistence, receipts |
| D4 | Local device access | Agent acts on the user's machine | Explicit opt-in, revocation, per-command policy |
| D5 | Credential handling | Logins/payments without exposing secrets to the model | Model-blind fill, vault and handoff for SSO or CAPTCHA |
| D6 | Code execution | Run code for analysis/artifacts | Sandbox, resource limits, output capture |

## E. Integrations and channels

| ID | Capability | Definition | Minimum evidence |
|---|---|---|---|
| E1 | Email | Read/search/draft/send with per-scope permissions | Live OAuth run, distinct read and send grants, and draft-hold capability for unattended sends |
| E2 | Calendar | Read/create/update events | Live OAuth run and verified conflict handling |
| E3 | Messaging (Slack/Teams/SMS/WhatsApp) | Bidirectional agent conversations | Live round trip per channel |
| E4 | Plugins/MCP | Third-party tool connection with permissions | Registry, per-tool permission, token isolation |
| E5 | Webhooks/APIs | Inbound/outbound programmatic access | Auth, idempotency, replay |
| E6 | Voice | Real-time voice input/output and agent-initiated calls | Latency measurement, barge-in and background continuation |
| E7 | Multimodal | Image/video/doc understanding in tasks | Task-level examples with outputs |

## F. Artifacts and knowledge

| ID | Capability | Definition | Minimum evidence |
|---|---|---|---|
| F1 | Artifact generation | Docs, sheets, decks, dashboards, reports | Stored, versioned, deliverable |
| F2 | Persistent workspace | Files and pages that outlive a task | Permissions, version history |
| F3 | Collaborative editing | Human + agent edit the same object | Conflict model and actor attribution |
| F4 | Knowledge connectors | Indexed external knowledge | Ingestion + retrieval + permission inheritance |

## G. Control, safety, governance

| ID | Capability | Definition | Minimum evidence |
|---|---|---|---|
| G1 | Action policy | Rules map action → allow/ask/deny/hand-off | Server-side enforcement and a documented default |
| G2 | Approval workflow | Human approves exact action before execution | Review presents operation, inputs, expiry and scope of ongoing approval |
| G3 | Action-boundary gateway | Single choke point for all write tools | Decision recorded before execution with verified coverage across equivalent action paths |
| G4 | Hard refusals | Actions refused regardless of consent | Non-overridable list |
| G5 | Outbound data screening | Screening before a defined outbound operation | Block/redact path |
| G6 | Egress control | Network policy on agent compute | Allowlist modes and enforced denial of metadata endpoints |
| G7 | Audit & attribution | Who/what/when/why incl. initiator kind | Original decisions, attempt and outcome history with scoped export and secret-free audit |
| G8 | Stop/pause/resume/reset | Scoped lifecycle controls with defined blast radius | Per-task and global controls with documented effects |
| G9 | Privacy controls | Deletion, retention, training opt-out | Per-item deletion and retention windows |
| G10 | Tenant governance | SSO/SCIM, admin policy, retention | Organization identity and access revocation on deprovisioning |
| G11 | Prompt-injection posture | Untrusted content cannot authorise actions | Instruction provenance and tests |

## H. Reliability and evaluation

| ID | Capability | Definition | Minimum evidence |
|---|---|---|---|
| H1 | Failure recovery | Resume after crash/interruption | Leases, idempotency, restart tests |
| H2 | Observability | Traces, metrics, run history | Per-run trace with tool calls and decisions |
| H3 | Evals | Regression suites incl. long-chain/boundary tests | Labelled sets with tracked metrics |
| H4 | Cost/usage governance | Budgets for background work | Per-agent/per-run limits visible to user |

---

## Distinctions that change product decisions

- A named conversation, a persistent responsibility, a worker attempt and an occurrence each have their own identity and lifetime. Record which one starts, stops, resumes and completes.
- A connector account, scoped tool grant, browser sign-in, chat identity and device authorization are independent controls. Show what revoking each one affects.
- An inbound event, an eligible proactive candidate, a user-visible suggestion and an admitted run are separate states. Measure precision and misses at the decision boundary the user observes.
- An approval command receipt, effective external write, cleanup witness, artifact access and notification delivery each require their own evidence. Keep unknown outcomes visible and recover by the original identity.
- Hosting, inference location, files, browser cookies, protected display and egress can have different placements. Match technical capabilities to the selected runtime.
- Memory originating in chat, policy instructions, saved facts, workflows and retained external excerpts need different correction, expiry and disclosure semantics. Test recall after changes and preserve the source.
- The reference's Dots F01–F24 are a separate feature-ID scheme with a [crosswalk in the Dots spec](agents/chatgpt-dots-spec.md#2-capability-inventory-and-f01f24-reconciliation).
