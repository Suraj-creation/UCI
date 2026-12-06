# Architecture Opportunities for AVEN

**Research date** 2026-11-21 · **Source baseline** `b16f374f78972e348d2e5270d06f994eee3b07d7`. The [implementation inventory](existing-capability-inventory.md) establishes the existing authority, storage, UI and worker boundaries. The cards below propose increments to them and tie each increment to user-visible behavior. [Native platform contracts](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/services/responsibility.md), [Current product convergence](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/coworker_convergence_2026-11-21.md).

## How the existing paths compose

```mermaid
flowchart LR
  Companion["Companion and normal conversation"] --> Review["Native scope review"]
  Review --> Owner["Responsibility owner and SQLite ledger"]
  Owner --> Views["Responsibilities · Activity · Inbox"]
  ApprovedTrigger["Qualified schedule or source event"] --> Owner
  Owner --> Attempt["Scoped worker attempt and accounting"]
  Attempt --> Candidate["Artifact or proposed effect"]
  Candidate --> Verify["Scoped verification and artifact access"]
  Candidate --> Decision["Exact effect review"]
  Decision --> Dispatch["Current authority and permitted adapter"]
  Dispatch --> Receipt["Original outcome and usage/stop evidence"]
  Verify --> Views
  Receipt --> Views
```

Companion-to-native review, the owner, worker, effect and memory paths already exist in the qualified evaluation profile. A real source trigger and adapter are proposed additions to the respective admission boundaries. Existing chat/Partner/cron entry points retain their own contracts. The normal turn engine can supply capabilities and artifact generation while the responsibility owner decides admission, resource use, action authority and completion. [Native web](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/web/features-responsibilities.md), [Worker contract](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/core-workers.md), [Turn application](../../../deeptutor/app/service.py).

## 1. One qualified dispatch boundary per external effect

**Pending — broader design.** Closed fake actions have this boundary. Qualify one real operation across eligible routes (GAP-01–02).

Build from the current exact-action store, permission versions and trusted dispatcher. Define the allowed operations for the first adapter and enumerate any equivalent MCP, browser or shell paths admitted to the same responsibility. Keep a current authority check at provider acceptance. Carry the same original operation ID through proposal, decision, dispatch and result. Transport failure after acceptance creates an unknown disposition that the owner can reconcile with original evidence. The OpenBot public gateway contract and OpenFuse revisioned approvals illustrate how the user sees state change. [AVEN effects owner](../../../deeptutor/services/responsibility/effects_owner.py), [OpenBot](../agents/openbot-runtime-spec.md), [OpenFuse](../agents/open-fuse-spec.md).

## 2. Initiator and audience as part of authority

**Pending — broader design.** Native owner and worker identities are recorded. Link live triggers, actor and audience through a provider outcome (GAP-03, GAP-23).

Populate origin from native interaction, receipt, or authenticated trigger at admission. Keep the user, linked surface, workspace, accepted parent scope, delegated worker, source event and destination audience independently queryable. A worker or provider message can supply facts but cannot grant itself a new identity or audience. The effect receipt should say what authorized it, and the Inbox should open the exact current item. [AVEN access contract](../../../deeptutor/services/responsibility/access.py), [OpenBot](../agents/openbot-runtime-spec.md), [Microsoft Autopilot](../agents/microsoft-scout-autopilot-spec.md).

## 3. Responsibility lifecycle with evidence

**Pending — broader design.** Tracking and the one-source study review are implemented. Extend evidence and closure to broader work (GAP-14, GAP-24, GAP-37).

Treat parent state, worker attempts, approval, verified result, and notice delivery as separate records with one owner and related IDs. Keep the original Companion draft while admission is uncertain. Acceptance returns the actual parent. A candidate result and an accepted outcome have distinct proof: exact files, criteria, their accepted or disputed status, and the source revision. The next blocker or checkpoint stays discoverable from the originating conversation. [AVEN Companion and lifecycle views](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/web/features-responsibilities.md), [Dots lifecycle](../agents/chatgpt-dots-spec.md).

## 4. Extend the owning worker and recovery path

**Pending — broader design.** Closed workers and private review have scoped recovery. Qualify broader work and real payer budgets (GAP-14, GAP-22).

Keep the native owner as source of truth for the first real worker contract. Claim against current scope, fence the claim, checkpoint only verified steps, and return repeatable evidence. Owner replacement decides which live actions may be resumed based on stop and current authority. Existing generic turns and legacy cron can supply processing or queue events. They need explicit evidence to promote into responsibility work. Use actual payer and run-unit terms when transitioning from fixture accounting. [AVEN handoff and accounting](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/core-workers.md), [OpenFuse](../agents/open-fuse-spec.md), [Hermes delivery queue](../agents/hermes-agent-spec.md).

## 5. Governed memory at the write and retrieval boundaries

**Pending — broader design.** Closed memory review and recall are implemented. Prove cross-store provenance, copies and restore (GAP-09, GAP-53).

Use native item reviews, predecessor binding, expiry, withdrawal and scope-checked recall. Add provenance across source facts, approved memory versions, derived outputs and backups. When an underlying grant ends, immediately gate new fetches and future retrieval according to the record class. Show existing copies and whether removal is confirmed or pending. AVEN's separate general memory lane already has recall and consolidation, so any integration should preserve both scopes. [AVEN memory contract](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/services/responsibility.md#level-7-governed-memory), [Hermes](../agents/hermes-agent-spec.md), [OpenClaw](../agents/openclaw-spec.md).

## 6. Measure discovery separately from execution

**Pending — broader design.** The two-signal Study Suggestions pilot evaluates and returns offers. Collect actual relevance and timing, and qualify preparation for later (GAP-11, GAP-12, GAP-46).

Shadow one authorized signal stream and produce source-linked candidate suggestions. Observe duplicate and stale items, owner-relevant discoveries, interruption precision, missed items and the cost of a quiet run. Start with offers the owner can accept, edit, dismiss or postpone. The accepted offer goes through native review. The research/advice tools carry read-only scope while canonical acceptance stays in the ledger. [AVEN occurrence policy](../../../deeptutor/services/responsibility/occurrence_policy.py), [OpenDuet](../agents/open-duet-spec.md), [Next-generation findings](../next-generation-capabilities.md#1-proactivity-as-a-distinct-measurable-skill).

## 7. One occurrence identity across clock and event wakeups

**Pending — broader design.** Closed occurrences and ordinary cron exist. Qualify one real event or schedule with delivery (GAP-13).

Preserve the existing cron executor for its consumers and route any new responsibility schedule or compatible source event through native occurrence admission. Capture the input's immutable identity or revision, timezone, grace window, duplicate rule, mute/quiet condition, and current permission. Show last attempted and last successfully evaluated inputs separately. A suppressed notification and a missed job should each have an auditable reason. [AVEN occurrence store](../../../deeptutor/services/responsibility/occurrence_store.py), [Grok](../agents/grok-agents-spec.md), [Gemini Tasks](../agents/gemini-spark-spec.md), [OpenClaw](../agents/openclaw-spec.md).

## 8. Unattended outbound becomes a reviewable draft

**Pending — broader design.** Closed drafts and review exist. Add real delivery and independent decision notices (GAP-04, GAP-25).

Reuse the approval and reconciliation owner for a governed external message. Preserve the recipient, body, attachments and live authorization across retries. A resolved action and a delivered notice need separate evidence. Bind notices to a specific action and approval revision so handling one open decision leaves other requests intact. This addresses the independent decision notice gap in the convergence record. [Native Inbox](../../../web/features/responsibilities/Inbox.tsx), [Grok Bot](../agents/grok-agents-spec.md), [Claude Duet](../agents/claude-duet-spec.md).

## 9. Combine controls at their correct scope

**Pending — broader design.** The evaluation enforces its operation catalogue and the worksheet scopes its environment. Qualify the first real provider end to end (GAP-05, GAP-07).

The registered action catalogue can enforce whole-operation refusals regardless of preference. Provider-facing validation can screen sensitive delivery based on the currently authorized audience, and runtime network policy controls where compute may send traffic. Each check should expose a reason and appropriate user remediation without publishing private body content. Owner approval, provider ACL and computer egress are separately testable. [AVEN effects](../../../deeptutor/services/responsibility/effects.py), [Claude Duet](../agents/claude-duet-spec.md), [Meta Muse](../agents/meta-muse-spec.md), [Autopilot](../agents/microsoft-scout-autopilot-spec.md).

## 10. Qualify the execution environment by capability

**Pending — broader design.** The Windows worksheet is qualified in its closed scope. General display, terminal, browser custody and recovery are open (GAP-06–08).

Use the worksheet qualification and stop witnesses as the template for testing a broader runtime on the selected infrastructure. Report display ownership, file scope, network access, browser session, terminal capability and real stop separately. Establish quotas, cleanup, exact job re-identification and staged resource release. Mixed local/cloud experiences illustrate why placement must be visible before the task uses its files, network or account. [AVEN computer runtime](../../../deeptutor/services/responsibility/computer_runtime.py), [Current Scenario C gate](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/production_gap_audit_2026-11-20.md), [Perplexity](../agents/perplexity-personal-computer-spec.md).

## 11. Extend human takeover with confirmed control

**Pending — broader design.** The pinned worksheet proves stop and scoped owner controls. Qualified general takeover and handback are open (GAP-08, GAP-15).

Model requested, stopping, owner-held, returned and uncertain using existing supervisor and owner state. Agent actions during the hold are ineligible. A takeover command receipt and proof of custody have independent status. If isolation, stop or cleanup cannot be proved, show the original job and named recovery action while holding input. [AVEN computer store](../../../deeptutor/services/responsibility/computer_store.py), [OpenBot](../agents/openbot-runtime-spec.md), [Dots](../agents/chatgpt-dots-spec.md).

## 12. Type delegation by accepted contribution

**Pending — broader design.** Adapters and fixture handoff exist. Qualify a specialist contribution that inherits scope and limits (GAP-17, GAP-31).

Current subagent adapters and fixture specialists provide attachment points. Pass one child a selected source scope, maximum use, deadline, result schema and versioned acceptance conditions. The parent handles aggregation and uncertainty. Calls over network protocols should carry the same semantics before exposing new tool or data authority. The owner can inspect the child and continue talking to Companion, then verify the resulting contribution and its source. [AVEN subagent registry](../../../deeptutor/services/subagent/registry.py), [Worker protocol](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/core-workers.md), [OpenBot](../agents/openbot-runtime-spec.md), [Dots](../agents/chatgpt-dots-spec.md).

## 13. Owner-reviewed, versioned workflow skills

**Pending — broader design.** Skill storage exists. Add reviewed promotion, versioning and regression replay (GAP-18).

Build on the AVEN skill service. A suggested skill needs a current version, supported input and permissions, known ambiguity/failure cases and an example that can be replayed cheaply. Show what changed and provide rollback before enabling it for scheduling. Skill code or memory content may guide execution within the current policy. [AVEN skills](../../../deeptutor/services/skill/service.py), [Hermes](../agents/hermes-agent-spec.md), [Grok Bot](../agents/grok-agents-spec.md).

## 14. Evidence at the operation level

**Pending — broader design.** Scoped evidence exists for the named fixtures and pilots. Extend the record with each released operation (GAP-20).

Keep capability support tied to precise version, provider, profile, entitlement, test shape and limitation. A user needs accurate labels such as schedule saved, waiting on connection, updated artifact, draft, approved, issued, recipient confirmed, unknown and resumed. The testing ledger should report the corresponding experiment and uncertainty. [Readiness assessment](production-readiness-assessment.md), [OpenFuse](../agents/open-fuse-spec.md), [November convergence](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/coworker_convergence_2026-11-21.md).

## One combined workflow

The learner gives Companion responsibility for a source-scoped study plan through an exam. The owner reviews the precise outcome, allows one source and private acknowledgments, then accepts it. The first authorized occurrence reads a changed timetable and produces a versioned checklist. The native view shows the changed source, the output revision and whether the learner should act. If a recipient or permission changes, the same parent retains the result and opens the appropriate current decision. If the worker stops during a provider operation, the exact original remains in reconciliation. This exercises purpose, permissions, autonomy, evidence and return without introducing a second orchestration authority. [Roadmap milestones](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/research/research/aven/recommended-capability-roadmap.md).
